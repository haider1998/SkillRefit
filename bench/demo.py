"""Offline demo. All files and project decisions live in a disposable directory."""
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
        env = {**os.environ, "SKILLREFIT_HOME": str(project.parent / "store"), "SKILLREFIT_ANALYTICS": "off", "SKILLREFIT_OFF": ""}

        def run(command, payload=None):
            proc = subprocess.run(command, input=json.dumps(payload), cwd=project, env=env,
                                  stdout=subprocess.PIPE, text=True, check=True)
            return json.loads(proc.stdout or "{}")

        def event(sid, kind, **extra):
            result = run([sys.executable, "-I", "-S", HOOK],
                         dict(cwd=str(project), session_id=sid, hook_event_name=kind, **extra))
            return result.get("hookSpecificOutput", {}).get("additionalContext", "")

        cli = [sys.executable, "-I", "-S", BASE / "skillrefit.py"]
        run([*cli, "enable", "--adaptive"])
        print("You prefer meeting recaps with three headings: Decisions, Next Steps, Owners.")
        for session, decision, action, owner in [
            ("Study group", "Meet on Friday", "Book a room", "Sam"),
            ("Design review", "Choose the blue sample", "Order fabric", "Alex"),
        ]:
            event(session, "UserPromptSubmit",
                  prompt="For meeting recaps use headings Decisions, Next Steps and Owners.")
            event(session, "Stop", last_assistant_message=(
                f"## Decisions\n{decision}\n## Next Steps\n{action}\n## Owners\n{owner}"))
            rule, = run([*cli, "status"])["rules"]
            print(f"{session}: {rule['support']} matching session(s), {rule['state']}.")
        reminder = event("team", "UserPromptSubmit", prompt="Draft our team meeting recap.")
        assert "Next Steps" in reminder
        print("Next meeting:", reminder)
        assert not event("exception", "UserPromptSubmit", prompt="Write this meeting recap as plain text.")
        assert not event("other", "UserPromptSubmit", prompt="Draft a birthday invitation.")
        print("Plain text request or birthday invitation: no reminder.")
        run([*cli, "undo", rule["name"]])
        assert not event("after", "UserPromptSubmit", prompt="Write a meeting recap.")
        print("After undo: no reminder.")


if __name__ == "__main__":
    main()
