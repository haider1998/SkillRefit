"""Lessons must survive skill updates, get rechecked, and hand edits must not vanish."""
import json
import unittest

from test_lessons import LessonsFixture

BODY = "---\nname: report\ndescription: r\n---\nWrite a short report.\n"


class SkillUpdates(LessonsFixture, unittest.TestCase):
    def install(self, version, body):
        config = self.root / "config"
        folder = config / "plugins/cache/mk/p" / version
        (folder / "skills/report").mkdir(parents=True, exist_ok=True)
        (folder / "skills/report/SKILL.md").write_text(body)
        (config / "plugins/installed_plugins.json").write_text(json.dumps(
            {"version": 2, "plugins": {"p@mk": [{"scope": "user", "installPath": str(folder), "version": version}]}}))
        return folder / "skills/report/SKILL.md"

    def setUp(self):
        super().setUp()
        self.env["CLAUDE_CONFIG_DIR"] = str(self.root / "config")
        self.env["HOME"] = self.env["USERPROFILE"] = str(self.root / "home")

    def use(self, session):
        return self.hook(self.a, session, "PreToolUse", tool_name="Skill", tool_input={"skill": "p:report"})

    def test_update_keeps_lesson_flags_it_and_review_resolves_it(self):
        self.cli("autonomy", "ask")
        path = self.install("1.0.0", BODY)
        ident = self.cli("add", "Put totals before details.", "--skill", "report").split()[1]
        self.assertNotIn("changed", self.hook(self.a, "1", "SessionStart"))
        self.assertEqual(BODY, path.read_text())
        self.install("1.1.0", BODY + "Put totals before details.\n")
        out = self.use("2")
        self.assertIn("Put totals", out)
        self.assertIn("was updated", out)
        review = self.cli("review", "p:report")
        self.assertIn("mentions most of this", review)
        self.assertIn("+Put totals before details.", review)
        self.cli("review-result", ident, "keep")
        self.assertNotIn("was updated", self.use("3"))
        self.cli("review-result", ident, "covered")
        self.assertNotIn("Put totals", self.use("4"))

    def test_hand_edit_dropped_by_an_update_is_rescued_as_pending(self):
        self.cli("autonomy", "ask")
        path = self.install("1.0.0", BODY)
        self.hook(self.a, "1", "SessionStart")
        path.write_text(BODY + "- Always include the fiscal quarter in the title.\n")
        self.hook(self.a, "2", "SessionStart")
        self.install("2.0.0", BODY.replace("short", "detailed"))
        self.assertIn("dropped 1 line", self.hook(self.a, "3", "SessionStart"))
        rows = self.lessons()
        self.assertEqual([("pending", "p:report")], [(r["status"], r["skill"]) for r in rows])

    def test_automatic_mode_keeps_a_dropped_hand_edit_working(self):
        path = self.install("1.0.0", BODY)
        self.hook(self.a, "1", "SessionStart")
        path.write_text(BODY + "- Always include the fiscal quarter in the title.\n")
        self.hook(self.a, "2", "SessionStart")
        self.install("2.0.0", BODY)
        self.assertIn("kept them", self.hook(self.a, "3", "SessionStart"))
        self.assertIn("fiscal quarter", self.use("4"))

    def test_update_needs_no_action_from_the_user(self):
        self.install("1.0.0", BODY)
        self.say(self.a, "1", "From now on, use rounded buttons.")
        self.use("1")
        # The new version disagrees: the user's rule still arrives, with the clash named.
        self.install("2.0.0", BODY + "- Use square buttons.\n")
        out = self.use("2")
        self.assertIn("rounded", out)
        self.assertIn('the skill says "Use square buttons."', out)
        self.assertNotIn("review", out)
        # The skill adopts the rule: no reminder. It drops the rule again: the reminder is back.
        self.install("3.0.0", BODY + "- Use rounded buttons.\n")
        self.assertNotIn("rounded", self.use("3"))
        self.install("4.0.0", BODY)
        self.assertIn("rounded", self.use("4"))

    def test_clash_is_named_even_if_the_session_already_listed_the_lesson(self):
        self.install("1.0.0", BODY)
        self.say(self.a, "1", "From now on, use rounded buttons.")
        self.use("1")
        self.install("2.0.0", BODY + "- Use square buttons.\n")
        self.assertIn("rounded", self.hook(self.b, "2", "SessionStart"))
        self.assertIn("the skill says", self.use("2"))
        self.assertEqual("", self.use("2"))

    def test_hand_edit_can_be_adopted_and_removed_skill_keeps_lessons(self):
        folder = self.a / ".claude/skills/notes"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(BODY)
        self.cli("skills")
        (folder / "SKILL.md").write_text(BODY + "Use ISO dates in every heading.\n")
        self.assertIn("Saved 1", self.cli("adopt", "notes"))
        self.cli("approve", self.lessons()[0]["id"])
        (folder / "SKILL.md").unlink()
        self.assertIn("lessons are kept", self.cli("skills"))


if __name__ == "__main__":
    unittest.main()
