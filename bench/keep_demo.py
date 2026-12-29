"""One sentence, another project, an updated skill. Real hooks, temporary folders, no account needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HOOK = Path(__file__).resolve().parents[1] / "plugins/skillrefit/scripts/lessons.py"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = {**os.environ, "SKILLREFIT_HOME": str(root / "store"), "SKILLREFIT_ANALYTICS": "off",
               "HOME": str(root), "USERPROFILE": str(root), "CLAUDE_CONFIG_DIR": str(root / "config")}
        skill = root / "config/skills/frontend-design/SKILL.md"
        skill.parent.mkdir(parents=True)
        for name in ("shop", "blog"):
            (root / name / ".git").mkdir(parents=True)

        def event(project, session, kind, **data):
            out = subprocess.run([sys.executable, "-I", "-S", str(HOOK), "hook"], text=True, check=True, env=env,
                                 capture_output=True, input=json.dumps(dict(
                                     cwd=str(root / project), session_id=session, hook_event_name=kind, **data))).stdout
            return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

        def run_skill(project, session):
            event(project, session, "SessionStart", source="startup")
            event(project, session, "UserPromptSubmit", prompt="Build a pricing page with buttons.")
            return event(project, session, "PreToolUse", tool_name="Skill", tool_input={"skill": "frontend-design"})

        skill.write_text("Build clean pages.\n", encoding="utf-8")
        run_skill("shop", "1")
        print('shop   The design skill runs. You: "From now on, use rounded buttons."')
        event("shop", "1", "UserPromptSubmit", prompt="From now on, use rounded buttons.")
        skill.write_text("Build clean pages.\nUse square buttons.\n", encoding="utf-8")
        print('       The skill updates. It now says "Use square buttons."')
        told = run_skill("blog", "2")
        print("blog   Claude is told:", told.split("] ", 1)[-1])
        skill.write_text("Build clean pages.\nUse rounded buttons.\n", encoding="utf-8")
        quiet = run_skill("blog", "3")
        print("       The skill adopts your rule. SkillRefit adds:", quiet or "nothing")
        if "rounded" not in told or "square" not in told or quiet:
            sys.exit("Unexpected result")


if __name__ == "__main__":
    main()
