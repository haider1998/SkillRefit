"""Replay real catalog names through the plugin hooks without installing external skills."""
import json
from pathlib import Path
import tempfile

from scenarios import Project, ROOT

LESSONS = {
    "frontend-design": "verify keyboard navigation",
    "internal-comms": "include decision owners",
    "xlsx": "preserve currency codes",
    "pptx": "include downside scenarios",
    "pdf": "cite page numbers",
    "webapp-testing": "capture browser versions",
    "doc-coauthoring": "highlight unresolved questions",
    "skill-creator": "report baseline accuracy",
}


def main():
    catalog = json.loads((ROOT / "docs/skills.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as base:
        root = Path(base).resolve()
        source, target, isolated = [Project(root, name, "--adaptive") for name in ("one", "two", "other")]
        for project in (source, target):
            project.cli("profile", "join", "bench")
        isolated.cli("profile", "join", "isolated")
        for item in catalog:
            skill = item["skill"]
            source.event(skill, "UserPromptSubmit", prompt="Always " + LESSONS[skill] + ".")
            source.event(skill, "UserPromptExpansion", command_name="public:" + skill)
            source.event(skill, "Stop")
        count = 0
        for item in catalog:
            skill, task = item["skill"], item["query"]
            for case, project, query, active in (
                ("transfer", target, task, "public:" + skill),
                ("override", target, task + " Skip previous preferences this time.", "public:" + skill),
                ("unrelated", target, task, "another:" + skill),
                ("isolated", isolated, task, "public:" + skill),
            ):
                sid = skill + "-" + case
                before = project.event(sid, "UserPromptSubmit", prompt=query)
                hint = project.event(sid, "PostToolUse", tool_name="Skill", tool_input={"skill": active})
                found = [name for name, phrase in LESSONS.items() if phrase in hint]
                if before or (found != [skill] if case == "transfer" else bool(hint)):
                    raise AssertionError((skill, case, before, hint))
                count += 1
        print(f"{count} synthetic hook checks passed for {len(catalog)} public skill names.")


if __name__ == "__main__":
    main()
