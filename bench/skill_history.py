"""Replay the published history of popular skills. What happens to your own rule when the skill changes?

Clones the public repositories into a temporary folder (no account, no model calls). The rules are authored
examples. Skill texts are not stored here because their licenses differ. --cache FILE keeps a local copy.
--holdout uses skills and rules that the comparison was not developed on. --verbose prints every quoted line.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/skillrefit/scripts"))
UNTIL, POSITIONS = "2026-12-29T00:00:00Z", 20
SKILLS = {
    "anthropics/skills": {
        "frontend-design": ["Design in Figma first and ask for approval before writing code.",
                            "Use our BrandButton component instead of a plain button."],
        "docx": ["Use Calibri 11 for body text.", "Start every report with an executive summary."],
        "xlsx": ["Show currency in lakhs with two decimals.", "Put assumptions on a separate sheet."],
        "pptx": ["Use the company template for every deck.", "Add speaker notes to every slide."],
        "pdf": ["Use pdfplumber for tables, not camelot.", "Download fonts through the corporate proxy."],
        "mcp-builder": ["Write MCP servers in Python, not TypeScript.", "Read API tokens from Vault."],
        "skill-creator": ["Save new skills in the team repository folder.",
                          "Skip the browser viewer and print results in the terminal."],
        "claude-api": ["Use Claude Haiku for batch jobs.", "Route requests through our Bedrock gateway."],
        "webapp-testing": [], "doc-coauthoring": [], "internal-comms": []},
    "obra/superpowers": {
        "brainstorming": ["Save design specs in docs/decisions.", "Ask all clarifying questions in one message."],
        "test-driven-development": ["Use pytest for tests, not unittest.", "Skip tests for throwaway prototypes."],
        "systematic-debugging": ["Check the proxy settings first when a network call fails.",
                                 "Stop and ask me after two failed fixes."],
        "writing-plans": ["Save implementation plans in docs/decisions.",
                          "Start commit messages with the ticket number."]},
    "vercel-labs/agent-skills": {
        "react-best-practices": ["Use SWR for data fetching, not React Query.", "Never use barrel imports."],
        "web-design-guidelines": ["Use the local copy of the guidelines, never fetch them from the network.",
                                  "Check color contrast against WCAG AA."]},
}

# Rules written before looking at these histories, and scored after the filter was fixed.
HOLDOUT = {
    "obra/superpowers": {
        "executing-plans": ["Run the linter after every task.", "Pause for my review after each phase."],
        "subagent-driven-development": ["Use at most two subagents at once.", "Use Sonnet for reviewer subagents."],
        "using-git-worktrees": ["Create worktrees outside the repository.", "Install packages through our internal mirror."],
        "requesting-code-review": ["Ask for a security review on payment code.", "Keep review comments short."],
        "receiving-code-review": ["Reply to every review comment in the thread.", "Never thank the reviewer."],
        "finishing-a-development-branch": ["Squash commits before opening a pull request.", "Never merge to main locally."],
        "verification-before-completion": ["Run the type checker before saying it is done.", "Show the test output."],
        "writing-skills": ["Write skills in British English.", "Keep each skill under 200 lines."]},
    "vercel-labs/agent-skills": {
        "composition-patterns": ["Prefer hooks over render props.", "Name context providers with a Provider suffix."],
        "react-native-skills": ["Use FlashList for long lists.", "Use Expo Router for navigation."]},
}


def histories(job):
    """Every published text of the chosen skills in one repository, oldest first."""
    repo, names = job
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "-q", "--bare", "--single-branch", f"https://github.com/{repo}", tmp], check=True)

        def git(*args):
            return subprocess.run(["git", "-C", tmp, *args], capture_output=True)

        found = {}
        for name in names:
            path, texts = f"skills/{name}/SKILL.md", []
            for commit in git("log", "--reverse", "--format=%H", "--until=" + UNTIL, "--", path).stdout.decode().split():
                shown = git("show", f"{commit}:{path}")
                text = shown.stdout.decode("utf-8", "replace")
                if shown.returncode == 0 and (not texts or texts[-1] != text):  # Else moved or removed here.
                    texts.append(text)
            found[name] = texts
    return found


def merge_conflicts(job):
    """A fork with one added line, merged with the update by git. Averaged over evenly spread positions."""
    old, new = job
    lines, conflicts = old.splitlines(), 0
    with tempfile.TemporaryDirectory() as tmp:
        base, mine, theirs = (Path(tmp) / n for n in ("base", "mine", "theirs"))
        base.write_text(old, encoding="utf-8")
        theirs.write_text(new, encoding="utf-8")
        for i in range(POSITIONS):
            at = round((i + 0.5) * len(lines) / POSITIONS)
            mine.write_text("\n".join([*lines[:at], "- Our own team rule.", *lines[at:]]) + "\n", encoding="utf-8")
            conflicts += subprocess.run(["git", "merge-file", "-p", "-q", mine, base, theirs],
                                        capture_output=True).returncode != 0
    return conflicts / POSITIONS


def replay(name, texts, rules):
    """Install each version in turn. Answer every recheck with 'keep' and report which updates asked."""
    import lessons
    import skills
    asked = []
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(SKILLREFIT_HOME=tmp + "/store", CLAUDE_CONFIG_DIR=tmp + "/none", HOME=tmp)
        project, path = tmp + "/project", Path(tmp) / f"project/.claude/skills/{name}/SKILL.md"
        path.parent.mkdir(parents=True)
        db = lessons.connect()
        ids = {lessons.add(db, rule, skill=name): rule for rule in rules}
        for version, text in enumerate(texts):
            path.write_text(text, encoding="utf-8")
            skills.sync(db, project, lessons.add)
            for ident in skills.standing(db, project)[1]:
                asked.append((version, ids[ident]))
                skills.answer(db, project, ident, name, "keep")
        db.close()
    return asked


def compare(texts, rules):
    """What Claude is told by default after each update: which skill line is quoted beside each rule."""
    from lessons import against_skill
    rows, quoted, stated = [{"id": rule, "text": rule} for rule in rules], {}, 0
    for text in texts[1:]:
        kept, notes = against_skill(rows, text)
        stated += len(rows) - len(kept)
        for rule, note in notes.items():
            key = rule, note.split('"', 1)[1].rsplit('"', 1)[0]
            quoted[key] = quoted.get(key, 0) + 1
    return quoted, stated


def main():
    chosen = HOLDOUT if "--holdout" in sys.argv else SKILLS
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    with ThreadPoolExecutor(4) as pool:
        if cache and cache.is_file():
            found = json.loads(cache.read_text(encoding="utf-8"))
        else:
            found = {name: texts for part in pool.map(histories, chosen.items()) for name, texts in part.items()}
            if cache:
                cache.write_text(json.dumps(found), encoding="utf-8")
        jobs = [pair for texts in found.values() for pair in zip(texts, texts[1:])]
        conflict = list(pool.map(merge_conflicts, jobs))
    rules = {name: rules for names in chosen.values() for name, rules in names.items()}
    pairs = sum(len(rules[name]) * (len(texts) - 1) for name, texts in found.items())
    asked = {name: replay(name, texts, rules[name]) for name, texts in found.items()}
    total = sum(map(len, asked.values()))
    print(f"Skills whose SKILL.md changed: {sum(len(t) > 1 for t in found.values())}/{len(found)}, {len(jobs)} updates")
    print(f"Editing the installed file: {len(jobs)}/{len(jobs)} updates replace it")
    print(f"Forking and merging: {len(jobs)} merges, {sum(conflict) / len(jobs):.0%} chance of a conflict on average")
    told = {name: compare(texts, rules[name]) for name, texts in found.items()}
    lines = sum(sum(quoted.values()) for quoted, _ in told.values())
    print(f"SkillRefit, automatic (default): 0/{pairs} questions to the user. Claude is shown the skill's line on "
          f"the same subject {lines}/{pairs} times, and the rule is dropped as already stated "
          f"{sum(stated for _, stated in told.values())}/{pairs} times")
    print(f"SkillRefit, ask mode: {total}/{pairs} rechecks (one rule, one update)")
    if "--verbose" in sys.argv:
        for name, rows in asked.items():
            print(f"{name:26} updates={len(found[name]) - 1:3} rechecks={len(rows)}/{len(rules[name]) * (len(found[name]) - 1)}")
            for (rule, line), count in told[name][0].items():
                print(f"    {count:3}x {rule}\n         {line}")


if __name__ == "__main__":
    main()
