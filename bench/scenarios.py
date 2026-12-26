"""Reproduce four website scenarios with synthetic events and the real local hooks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "plugins/skillrefit/scripts/hook.py"


class Project:
    def __init__(self, directory, name, *options):
        self.path = directory / name
        self.path.mkdir()
        self.env = dict(os.environ, SKILLREFIT_HOME=str(directory / "store"), SKILLREFIT_ANALYTICS="off", SKILLREFIT_OFF="")
        self.cli("enable", *options)

    def run(self, script, *args, payload=None):
        result = subprocess.run(
            [sys.executable, "-I", "-S", script, *args], cwd=self.path, env=self.env,
            input=json.dumps(payload), text=True, capture_output=True, check=True,
        )
        return json.loads(result.stdout or "{}")

    def cli(self, *args, payload=None):
        return self.run(ROOT / "skillrefit.py", *args, payload=payload)

    def event(self, sid, kind, **fields):
        data = dict(session_id=sid, cwd=str(self.path), hook_event_name=kind, **fields)
        result = self.run(HOOK, payload=data)
        return result.get("hookSpecificOutput", {}).get("additionalContext", "")

    def teach(self, request, replies):
        for sid, reply in enumerate(replies):
            self.event(str(sid), "UserPromptSubmit", prompt=request)
            self.event(str(sid), "Stop", last_assistant_message=reply)

    def check(self, prompt, expected, sid="next", model=None):
        if model:
            self.event(sid, "SessionStart", model=model)
        reminder = self.event(sid, "UserPromptSubmit", prompt=prompt)
        print(f"  {prompt} -> {reminder or 'No reminder'}")
        if not (expected in reminder if expected else not reminder):
            raise AssertionError(f"Expected {expected!r}, received {reminder!r}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        print("1. Habits · meeting recaps")
        notes = Project(root, "notes", "--adaptive")
        notes.teach("For meeting recaps use headings Decisions, Next Steps and Owners.", [
            "## Decisions\nMeet Friday\n## Next Steps\nBook a room\n## Owners\nSam",
            "## Decisions\nUse blue\n## Next Steps\nOrder fabric\n## Owners\nAlex",
        ])
        notes.check("Draft our team meeting recap.", "Next Steps")
        notes.check("Write this meeting recap as plain text.", None, "exception")

        print("2. Installed skills · expense CSV")
        expenses = Project(root, "expenses", "--adaptive")
        expenses.teach("For travel expenses use CSV columns Date, Vendor, Amount.", [
            "Date,Vendor,Amount\n2026-05-01,Metro,12", "Date,Vendor,Amount\n2026-05-02,Cafe,8",
        ])
        expenses.check("Prepare travel expenses.", "Vendor")
        expenses.check("Prepare travel expenses as plain text.", None, "exception")

        print("3. Models · short handoffs (synthetic comparison scores)")
        reports = Project(root, "handoffs")
        reports.cli("approve", "brief")
        task = "Fix the login button."
        reports.check(task, "brief", "before", "model-b")
        scores = [dict(case=case, kind=kind, base=True, advice=True)
                  for case, kind in [("login", "positive"), ("link", "positive"),
                                     ("detail", "exception")]] * 2
        reports.cli("evaluate", "brief", "--model", "model-b", payload=scores)
        reports.check(task, None, "after", "model-b")
        reports.check(task, "brief", "other", "model-a")

        print("4. Projects · package manager")
        app = Project(root, "app")
        manifest = app.path / "package.json"
        manifest.write_text('{"packageManager":"pnpm@10.1.0"}', encoding="utf-8")
        app.teach("Please use pnpm to install dependencies", ["", ""])
        app.check("Install dependencies.", "pnpm")
        manifest.write_text('{"packageManager":"npm@10.0.0"}', encoding="utf-8")
        app.check("Install dependencies.", None, "changed")


if __name__ == "__main__":
    main()
