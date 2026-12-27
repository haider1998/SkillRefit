"""Demonstrate learning across chats with real hook processes and synthetic events."""
from pathlib import Path
import tempfile

from scenarios import Project


def main():
    with tempfile.TemporaryDirectory() as tmp:
        p = Project(Path(tmp).resolve(), "studio", "--adaptive")
        print("1. One ongoing preference, different wording in the next chat")
        p.teach("From now on, for meeting recaps use headings Decisions, Next Steps and Owners. Draft a recap. We chose blue. Maya will order fabric by Friday.",
                ["## Decisions\nBlue\n## Next Steps\nOrder fabric\n## Owners\nMaya"])
        p.check("Draft meeting minutes. We chose Friday. Sam will book a room.", "Owners", "new")
        p.check("Draft a meeting recap in plain text this time.", None, "override")

        print("2. The agent corrects a file location without a user correction")
        active = dict(tool_name="Skill", tool_input={"skill": "studio:copyedit"})
        p.event("work", "UserPromptSubmit", prompt="Fix the title.")
        p.event("work", "PostToolUse", **active)
        p.event("work", "PostToolUseFailure", tool_name="Read", error="File does not exist",
                tool_input={"file_path": str(p.path / "old/notes.md")})
        target = p.path / "notes.md"
        target.write_text("New title")
        p.event("work", "PostToolUse", tool_name="Edit",
                tool_input={"file_path": str(target), "old_string": "Old title", "new_string": "New title"})
        p.event("work", "Stop")
        p.event("fresh", "SessionStart")
        p.check("Update the intro.", None, "fresh")
        hint = p.event("fresh", "PreToolUse", **active)
        print("  Same skill in a new session ->", hint)
        if "different folder" not in hint:
            raise AssertionError("Expected a scoped file location hint")
        p.check("Fix typos.", None, "other")
        if p.event("other", "PreToolUse", tool_name="Skill", tool_input={"skill": "studio:design"}):
            raise AssertionError("Hint leaked into another skill")
        print("  Different skill -> No reminder")


if __name__ == "__main__":
    main()
