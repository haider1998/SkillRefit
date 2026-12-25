"""Offline demo. All files and project decisions live in a disposable directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
HOOK = BASE / "plugins/skillrefit/scripts/hook.py"
COMPONENT = """import { DataGrid } from '@demo/ui'
export default () => <DataGrid density="compact" />"""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp).resolve() / "example"
        admin = project / "admin"
        admin.mkdir(parents=True)
        env = {**os.environ, "SKILLREFIT_HOME": tmp + "/store", "SKILLREFIT_OFF": ""}

        def run(command, payload=None):
            proc = subprocess.run(command, input=json.dumps(payload), cwd=project, env=env,
                                  capture_output=True, text=True, check=True)
            return json.loads(proc.stdout or "{}")

        def event(sid, kind, **extra):
            result = run([sys.executable, "-I", "-S", HOOK],
                         dict(cwd=str(project), session_id=sid, hook_event_name=kind, **extra))
            return result.get("hookSpecificOutput", {}).get("additionalContext", "")

        sample = admin / "Approved.tsx"
        sample.write_text(COMPONENT)
        run([BASE / "skillrefit", "enable", "--example", sample])
        print("1  Registered a trusted compact table in a temporary project.")
        for i, page in enumerate(["Orders", "Customers"], start=2):
            event(page, "UserPromptSubmit", prompt="Please use compact DataGrid for admin tables")
            for skill in ["frontend:design", "components:table", "browser:verify"]:
                event(page, "PostToolUse", tool_name="Skill", tool_input={"skill": skill})
            file = admin / (page + ".tsx")
            file.write_text(COMPONENT)
            event(page, "PostToolUse", tool_name="Write", tool_input={"file_path": str(file)})
            event(page, "Stop")
            state = run([BASE / "skillrefit", "why", "compact"])["rules"][0]
            print(f"{i}  {page}: {state['support']} verified example(s), {state['state']}.")
        reminder = event("Inventory", "UserPromptSubmit", prompt="Build an admin inventory table")
        print("4  New admin task:", reminder or "No reminder")
        assert reminder.count("compact") == 1 and reminder.count("DataGrid") == 1
        assert not event("Marketing", "UserPromptSubmit", prompt="Build a marketing page")
        print("5  Marketing task: no reminder.")
        run([BASE / "skillrefit", "undo", "compact"])
        remaining = event("Accounts", "UserPromptSubmit", prompt="Build another admin table")
        assert "compact" not in remaining and "DataGrid" in remaining
        print("6  After undoing density:", remaining)


if __name__ == "__main__":
    main()
