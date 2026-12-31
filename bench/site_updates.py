"""Write site/updates.json: the date and size of every skill update that skill_history.py replays.

Clones the public repositories into a temporary folder (no account, no model calls). Skill texts are not stored,
because their licenses differ. --check compares the result with the saved file.
"""
from concurrent.futures import ThreadPoolExecutor
from difflib import ndiff
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from skill_history import HOLDOUT, SKILLS, UNTIL

OUTPUT = Path(__file__).resolve().parents[1] / "site/updates.json"


def updates(job):
    folder, repo, name = job
    path, last, found = f"skills/{name}/SKILL.md", None, []

    def git(*args):
        return subprocess.run(["git", "-C", folder, *args], capture_output=True)

    log = git("log", "--reverse", "--format=%H %cs", "--until=" + UNTIL, "--", path).stdout.decode()
    for commit, day in map(str.split, log.splitlines()):
        shown = git("show", f"{commit}:{path}")
        text = shown.stdout.decode("utf-8", "replace")
        if shown.returncode or text == last:  # Moved, removed or unchanged here.
            continue
        if last is not None:
            lines = sum(line[0] in "+-" for line in ndiff(last.splitlines(), text.splitlines()))
            found.append([day, lines])
        last = text
    return {"skill": name, "repo": repo, "updates": found}


def main():
    repos = sorted({repo for part in (SKILLS, HOLDOUT) for repo in part})
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
        folders = {repo: f"{tmp}/{i}" for i, repo in enumerate(repos)}
        list(pool.map(lambda repo: subprocess.run(
            ["git", "clone", "-q", "--bare", "--single-branch", f"https://github.com/{repo}", folders[repo]],
            check=True), repos))
        jobs = [(folders[repo], repo, name) for part in (SKILLS, HOLDOUT) for repo, names in part.items() for name in names]
        found = sorted(pool.map(updates, jobs), key=lambda row: (-len(row["updates"]), row["skill"]))
    text = "[\n" + ",\n".join(json.dumps(row, separators=(",", ":")) for row in found) + "\n]\n"
    if "--check" in sys.argv and OUTPUT.read_text(encoding="utf-8") != text:
        raise SystemExit("site/updates.json differs from the published history")
    OUTPUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(found)} skills, {sum(len(row['updates']) for row in found)} updates")


if __name__ == "__main__":
    main()
