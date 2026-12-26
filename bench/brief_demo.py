"""Replay the website's short-summary example with real hooks and synthetic replies."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
HOOK = BASE / "plugins/skillrefit/scripts/hook.py"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp).resolve() / "example"
        project.mkdir()
        env = dict(os.environ, SKILLREFIT_HOME=str(project.parent / "store"), SKILLREFIT_ANALYTICS="off", SKILLREFIT_OFF="")

        def run(command, payload=None):
            return subprocess.run(command, cwd=project, env=env, check=True, text=True,
                                  input=json.dumps(payload), stdout=subprocess.PIPE).stdout

        def event(session, kind, **fields):
            data = dict(cwd=str(project), session_id=session, hook_event_name=kind, **fields)
            output = run([sys.executable, "-I", "-S", HOOK], data)
            return json.loads(output or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")

        run([sys.executable, BASE / "skillrefit.py", "enable", "--learn-brief"])
        for session, reply in [("one", "Fixed the broken link. Tests passed."),
                               ("two", "Updated the checkout button. Tests passed.")]:
            event(session, "UserPromptSubmit", prompt="Please keep the final summary brief.")
            event(session, "Stop", last_assistant_message=reply)
            rule = json.loads(run([sys.executable, BASE / "skillrefit.py", "why", "brief"]))["rules"][0]
            print(f"Session {session}: {rule['state']}.")

        reminder = event("routine", "UserPromptSubmit", prompt="Fix the login button.")
        assert "brief" in reminder
        print("Routine task:", reminder)
        exception = event("detail", "UserPromptSubmit", prompt="Explain the login fix in detail.")
        assert not exception
        print("Detailed explanation: no reminder.")


if __name__ == "__main__":
    main()
