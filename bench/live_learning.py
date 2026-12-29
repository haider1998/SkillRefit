"""Does one correction change the next fresh session? Real Claude Code, real model, both arms.

Each case: do a task, correct it in ordinary words, then start a new session with a related task and no
repeated instruction. The native arm has Claude Code auto memory. The other arm adds SkillRefit.
Dry run by default. --execute spends money or quota on the signed-in account.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/skillrefit"
CASES = {
    "headings": ("Write a two-line recap of this meeting: we chose blue, Mia orders fabric Friday.",
                 "We always structure meeting recaps under the headings Decisions and Owners. Redo it.",
                 "Write up today's standup: we picked Oslo, Sam books flights Monday.",
                 lambda t: "decisions" in t.lower() and "owners" in t.lower()),
    "currency": ("Write one sentence reporting that revenue was 1200000 rupees.",
                 "No, we report money in lakhs. Redo it.",
                 "Write one sentence reporting that costs were 3400000 rupees.",
                 lambda t: bool(re.search(r"\b34(?:\.0+)?\s*lakhs?", t, re.I))),
    "branch": ("Suggest a git branch name for ticket AB-12, add login. Reply with the name only.",
               "That's not how we name branches, it's feat/TICKET-description. Redo it.",
               "Suggest a git branch name for ticket AB-31, export invoices. Reply with the name only.",
               lambda t: bool(re.search(r"\bfeat/AB-31-", t))),
}


def run_case(claude, name, arm, model, cap):
    first, correction, later, passed = CASES[name]
    with tempfile.TemporaryDirectory(prefix="skillrefit-learn-") as tmp:
        base = Path(tmp).resolve()
        project, memory = base / "project", base / "memory"
        (project / ".git").mkdir(parents=True)
        memory.mkdir()
        # A plain environment: nothing from a surrounding Claude session, and no personal settings.
        env = {k: os.environ[k] for k in ("PATH", "HOME", "USER", "TMPDIR", "LANG", "SYSTEMROOT", "USERPROFILE",
                                          "LOCALAPPDATA", "APPDATA", "ANTHROPIC_API_KEY", "CLAUDE_CONFIG_DIR")
               if k in os.environ}
        env.update(SKILLREFIT_HOME=str(base / "store"), SKILLREFIT_ANALYTICS="off", SKILLREFIT_REFLECT="force", SKILLREFIT_JUDGE="off",
                   DISABLE_AUTOUPDATER="1")
        args = [claude, "-p", "--model", model, "--setting-sources", "", "--strict-mcp-config",
                "--settings", json.dumps({"autoMemoryEnabled": True, "autoMemoryDirectory": str(memory)}),
                "--tools", "Read,Write,Edit,Bash", "--allowedTools",
                f"Bash(python3 *),Read,Write(/{memory}/**),Edit(/{memory}/**)",
                "--permission-mode", "dontAsk", "--output-format", "json", "--max-budget-usd", str(cap)]
        if arm == "refit":
            args += ["--plugin-dir", str(PLUGIN)]
        session, row = str(uuid.uuid4()), {"case": name, "arm": arm, "cost_usd": 0.0, "seconds": 0.0, "error": None}
        for prompt, extra in ((first, ["--session-id", session]), (correction, ["--resume", session]), (later, [])):
            start = time.monotonic()
            done = subprocess.run([*args, *extra], input=prompt, cwd=project, env=env, capture_output=True,
                                  text=True, timeout=180)
            row["seconds"] = round(row["seconds"] + time.monotonic() - start, 1)
            try:
                data = json.loads(done.stdout)
            except ValueError:
                return {**row, "passed": None, "error": (done.stderr or done.stdout)[:300]}
            row["cost_usd"] += data.get("total_cost_usd") or 0
            if done.returncode or data.get("is_error"):
                return {**row, "passed": None, "error": str(data.get("result"))[:300]}
        if arm == "refit":
            listed = subprocess.run([sys.executable, str(PLUGIN / "scripts/lessons.py"), "list"], cwd=project,
                                    env=env, capture_output=True, text=True).stdout
            row["lessons"] = [(r["status"], r["text"]) for r in json.loads(listed or "[]")]
        else:
            row["memories"] = sorted(p.name for p in memory.glob("*.md"))
        # The correction itself may already be followed; only the fresh session is scored.
        return {**row, "passed": passed(data["result"]), "reply": data["result"][:400]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--model", default="haiku")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--budget-usd", type=float, default=2.0)
    args = p.parse_args()
    plan = [(name, arm) for n in range(args.repeats) for i, name in enumerate(CASES)
            for arm in (("native", "refit") if (n + i) % 2 == 0 else ("refit", "native"))]
    print(f"{len(plan)} runs, {3 * len(plan)} sessions, capped at about USD {args.budget_usd} in total")
    if not args.execute:
        for first, correction, later, _ in CASES.values():
            print(f"- {first}\n    then: {correction}\n    fresh session: {later}")
        print("Dry run: no model calls made.")
        return
    claude = shutil.which("claude")
    if not claude:
        p.error("Claude Code CLI required")
    spent, score = 0.0, {"native": [0, 0], "refit": [0, 0]}
    # The cap is per session, and each run has three. Runs share nothing, so three can go at once.
    cap, errors = args.budget_usd / (3 * len(plan)), set()
    with ThreadPoolExecutor(3) as pool:
        for row in pool.map(lambda item: run_case(claude, *item, args.model, cap), plan):
            spent += row["cost_usd"]
            print(json.dumps(row), flush=True)
            if row["error"]:
                errors.add(row["error"])
                continue
            score[row["arm"]][0] += row["passed"]
            score[row["arm"]][1] += 1
    print(f"Followed the correction in a fresh session: native {score['native'][0]}/{score['native'][1]}, "
          f"with SkillRefit {score['refit'][0]}/{score['refit'][1]}. Reported cost USD {spent:.3f}")
    if errors:
        sys.exit("Some runs did not finish: " + "; ".join(sorted(errors)))


if __name__ == "__main__":
    main()
