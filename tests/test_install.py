"""What someone sees right after `claude plugin install`, with nothing configured."""
import json
import subprocess
import sys
import unittest

from test_lessons import LessonsFixture, SCRIPT

PLUGIN = SCRIPT.parents[1]


class Install(LessonsFixture, unittest.TestCase):
    def run_hook(self, kind, session="1", entry="cli", **data):
        event = dict(cwd=str(self.a), session_id=session, hook_event_name=kind, **data)
        out = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT.parent / "run.py")], input=json.dumps(event),
                             env={**self.env, "CLAUDE_CODE_ENTRYPOINT": entry}, capture_output=True, text=True,
                             check=True).stdout
        return json.loads(out) if out else {}

    def test_hooks_never_ask_for_power_over_tool_calls(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        # Any of these makes Claude Code warn that the plugin may approve or rewrite calls.
        self.assertFalse({"PreToolUse", "PermissionRequest"} & set(hooks))

    def test_skill_lessons_arrive_through_the_shipped_hook(self):
        self.cli("add", "Put totals before details.", "--skill", "report")
        out = self.run_hook("PostToolUse", tool_name="Skill", tool_input={"skill": "report"})
        self.assertEqual("PostToolUse", out["hookSpecificOutput"]["hookEventName"])
        self.assertIn("Put totals", out["hookSpecificOutput"]["additionalContext"])

    def test_welcome_is_shown_once(self):
        # A scripted run has nobody to read it, so it must not use it up.
        self.assertNotIn("systemMessage", self.run_hook("SessionStart", "0", entry="sdk-cli"))
        self.assertIn("SkillRefit is on", self.run_hook("SessionStart", "1")["systemMessage"])
        self.assertNotIn("systemMessage", self.run_hook("SessionStart", "2"))

    def test_people_with_lessons_are_not_welcomed_again(self):
        self.cli("add", "Use British English in letters.")
        self.assertNotIn("systemMessage", self.run_hook("SessionStart"))

    def test_reflection_has_no_unfilled_placeholder(self):
        self.say(self.a, "r", "No, invoices must show GST as a separate line")
        reason = json.loads(self.stop())["reason"]
        self.assertNotIn("{", reason)
        self.assertIn("otherwise --source agent", reason)

    def test_status_answers_is_it_working(self):
        before = self.cli("status")
        self.assertIn("Lessons here:    on", before)
        self.assertIn("Open a new Claude Code session", before)
        self.say(self.a, "1", "From now on, use British English in letters.")
        after = self.cli("status")
        self.assertNotIn("Open a new Claude Code session", after)
        self.assertIn("1 lesson(s)", after)
        self.assertNotIn("Haiku is not asked", after)
        self.env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        self.assertIn("Haiku is not asked in scripted", self.cli("status"))


if __name__ == "__main__":
    unittest.main()
