"""Run every example in both films through the real SkillRefit hooks: said once in one project, given back in another."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "plugins/skillrefit/scripts/lessons.py"
EXAMPLES = [   # skill, what you say on Monday, what you ask for on Friday, words Claude must be given
    ("frontend-design", "From now on, start in Figma.", "Build a pricing page.", "start in Figma"),
    ("frontend-design", "From now on, use our green.", "Build a pricing page.", "use our green"),
    ("frontend-design", "Remember: three plans, not four.", "Build a pricing page.", "three plans"),
    ("xlsx", "From now on, put totals at the top.", "Make the Q4 budget.", "totals at the top"),
    ("docx", "From now on, use British English.", "Write the launch letter.", "British English"),
    ("pptx", "From now on, keep slides to three bullets.", "Make the board deck.", "three bullets"),
    ("scaffold", "From now on, use pnpm, not npm.", "Set up the new app.", "pnpm"),
]

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    env = {**os.environ, "SKILLREFIT_HOME": str(root / "store"), "SKILLREFIT_ANALYTICS": "off", "SKILLREFIT_JUDGE": "off", "HOME": str(root),
           "USERPROFILE": str(root), "CLAUDE_CONFIG_DIR": str(root / "config")}
    for project in ("monday", "friday"):
        (root / project / ".git").mkdir(parents=True)

    def event(project, session, kind, **data):
        out = subprocess.run([sys.executable, "-I", "-S", str(HOOK), "hook"], text=True, check=True, env=env, capture_output=True,
                             input=json.dumps(dict(cwd=str(root / project), session_id=session, hook_event_name=kind, **data))).stdout
        return json.loads(out).get("hookSpecificOutput", {}).get("additionalContext", "") if out else ""

    def work(project, session, skill, ask):
        told = event(project, session, "SessionStart", source="startup") + event(project, session, "UserPromptSubmit", prompt=ask)
        return told + event(project, session, "PostToolUse", tool_name="Skill", tool_input={"skill": skill})

    for skill, *_ in EXAMPLES:
        path = root / "config/skills" / skill / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"Version one of {skill}.\n", encoding="utf-8")
    for i, (skill, say, ask, _) in enumerate(EXAMPLES):
        work("monday", f"m{i}", skill, ask)
        event("monday", f"m{i}", "UserPromptSubmit", prompt=say)
    bad = 0
    for version in ("before", "after"):   # after: every skill has updated
        if version == "after":
            for skill, *_ in EXAMPLES:
                (root / "config/skills" / skill / "SKILL.md").write_text(f"Version two of {skill}. New steps.\n", encoding="utf-8")
        for i, (skill, say, ask, words) in enumerate(EXAMPLES):
            ok = words in work("friday", f"{version}{i}", skill, ask)
            bad += not ok
            print("PASS" if ok else "FAIL", f"{version} the update, {skill}: {ask} -> {words}")
sys.exit(bool(bad))
