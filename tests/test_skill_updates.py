"""Lessons must survive skill updates, get rechecked, and hand edits must not vanish."""
from contextlib import closing
import json
import sqlite3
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
        return self.hook(self.a, session, "PostToolUse", tool_name="Skill", tool_input={"skill": "p:report"})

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

    def test_a_differently_worded_line_about_the_same_thing_is_quoted(self):
        self.install("1.0.0", BODY)
        self.say(self.a, "1", "From now on, save design specs in docs/decisions.")
        self.use("1")
        self.install("2.0.0", BODY + "- **Write design doc** and save it to `docs/superpowers/specs/`\n"
                                     "- Check the design for contrast.\n")
        out = self.use("2")
        self.assertIn("closest line in the skill:", out)
        self.assertIn("docs/superpowers/specs", out)
        self.assertNotIn("contrast", out)
        # The header only says when to use a skill, so it is never quoted.
        self.install("3.0.0", "---\nname: report\ndescription: Save design specs, docs and decisions.\n---\nWrite.\n")
        out = self.use("3")
        self.assertIn("docs/decisions", out)
        self.assertNotIn("closest line", out)

    def uses(self):
        with closing(sqlite3.connect(self.root / "data/lessons/lessons.db")) as db:
            return db.execute("SELECT sum(uses) FROM lessons").fetchone()[0]

    def test_the_users_lesson_outranks_the_skill_that_runs(self):
        self.install("1.0.0", BODY)
        self.say(self.a, "1", "From now on, put the customer name above the invoice total, because the accountant sorts the printed pages by hand.")
        self.assertIn("follow these lessons, not the skill", self.use("1") + self.use("2"))
        # A lesson with a long reason is still matched to the short line that disagrees.
        self.install("2.0.0", BODY + "- Put the customer name below the total.\n- Print pages in colour.\n")
        out = self.use("3")
        self.assertIn("Put the customer name below the total.", out)
        self.assertNotIn("colour", out)
        self.assertIn("the current request and project rules take priority", out)
        # Listed for the message, then again for the skill: one session, one reuse.
        before = self.uses()
        self.say(self.a, "4", "Put the customer name on the invoice total page")
        self.assertIn("accountant", self.use("4"))
        self.assertEqual(before + 1, self.uses())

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


RULE = "Put totals before details."
COVERS = BODY + RULE + "\n"


class ScopedReviews(LessonsFixture, unittest.TestCase):
    """A review answer belongs to one project and one skill text."""

    def setUp(self):
        super().setUp()
        self.env["CLAUDE_CONFIG_DIR"] = str(self.root / "config")
        self.env["HOME"] = self.env["USERPROFILE"] = str(self.root / "home")
        self.count = 0
        self.cli("autonomy", "ask")
        for project in (self.a, self.b):
            self.write(project, BODY)
        self.ident = self.cli("add", RULE, "--skill", "report").split()[1]
        for project in (self.a, self.b):
            self.assertIn(RULE, self.use(project))

    def write(self, project, body):
        path = project / ".claude/skills/report/SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def event(self, project, kind, **data):
        self.count += 1
        return self.hook(project, f"s{self.count}", kind, **data)

    def use(self, project):
        return self.event(project, "PostToolUse", tool_name="Skill", tool_input={"skill": "report"})

    def cover(self, project):
        self.write(project, COVERS)
        self.assertIn("was updated", self.use(project))
        self.cli("review-result", self.ident, "covered", cwd=project)
        self.assertNotIn(RULE, self.use(project))

    def test_covered_is_silent_everywhere_in_its_project_only(self):
        self.cover(self.a)
        ask = {"prompt": "Put the totals before the details in the report"}
        self.assertNotIn(RULE, self.event(self.a, "SessionStart"))
        self.assertNotIn(RULE, self.event(self.a, "UserPromptSubmit", **ask))
        self.assertIn(RULE, self.event(self.b, "SessionStart"))
        self.assertIn(RULE, self.event(self.b, "UserPromptSubmit", **ask))
        out = self.use(self.b)
        self.assertIn(RULE, out)
        self.assertNotIn("was updated", out)

    def test_rollback_restores_and_upgrading_again_stays_quiet(self):
        self.cover(self.a)
        self.write(self.a, BODY)
        out = self.use(self.a)
        self.assertIn(RULE, out)
        self.assertNotIn("was updated", out)
        self.write(self.a, COVERS)
        self.assertNotIn(RULE, self.use(self.a))

    def test_a_further_update_asks_again(self):
        self.cover(self.a)
        self.write(self.a, BODY + "Never put totals first.\n")
        out = self.use(self.a)
        self.assertIn(RULE, out)
        self.assertIn("was updated", out)

    def test_unrelated_updates_do_not_ask_or_undo_an_answer(self):
        self.write(self.b, BODY + "Write it in French.\n")
        out = self.use(self.b)
        self.assertIn(RULE, out)
        self.assertNotIn("was updated", out)
        self.cover(self.a)
        self.write(self.a, COVERS + "Write it in French.\n")
        self.assertNotIn(RULE, self.use(self.a))
        self.write(self.a, BODY + "Write it in French.\n")
        self.assertIn(RULE, self.use(self.a))

    def test_large_skill_is_tracked(self):
        self.write(self.b, BODY + "x" * 120000 + "\nPut totals last, after details.\n")
        self.assertIn("was updated", self.use(self.b))

    def test_other_project_reviews_the_same_update_itself(self):
        self.cover(self.a)
        self.write(self.b, COVERS)
        out = self.use(self.b)
        self.assertIn(RULE, out)
        self.assertIn("was updated", out)

    def test_keep_does_not_flag_a_project_on_the_older_text(self):
        self.write(self.a, COVERS)
        self.use(self.a)
        self.cli("review-result", self.ident, "keep", cwd=self.a)
        self.assertNotIn("was updated", self.use(self.a))
        self.assertNotIn("was updated", self.use(self.b))
        self.write(self.b, COVERS)
        self.assertNotIn("was updated", self.use(self.b))

    def test_update_in_one_project_is_not_announced_in_another(self):
        self.write(self.a, COVERS)
        self.use(self.a)
        out = self.event(self.b, "UserPromptSubmit", prompt="Put the totals before the details in the report")
        self.assertIn(RULE, out)
        self.assertNotIn("changed since", out)

    def test_removed_skill_no_longer_covers_the_lesson(self):
        self.cover(self.a)
        (self.a / ".claude/skills/report/SKILL.md").unlink()
        self.assertIn(RULE, self.event(self.a, "SessionStart"))

    def test_approve_keep_or_repeating_it_undo_covered(self):
        undo = (lambda: self.cli("approve", self.ident, cwd=self.a),
                lambda: self.cli("review-result", self.ident, "keep", cwd=self.a),
                lambda: self.cli("add", RULE, "--skill", "report", cwd=self.a))
        for step in undo:
            self.cover(self.a)
            step()
            self.assertIn(RULE, self.use(self.a))
            self.write(self.a, BODY)
            self.use(self.a)
            self.cli("forget", self.ident)
            self.cli("add", RULE, "--skill", "report")
            self.use(self.a)

    def test_forgetting_clears_old_answers(self):
        self.cover(self.a)
        self.cli("forget", self.ident)
        self.cli("add", RULE, "--skill", "report")
        self.assertIn(RULE, self.use(self.a))

    def test_rollback_never_revives_a_lesson_on_hold(self):
        self.cover(self.a)
        for _ in range(2):
            self.cli("feedback", self.ident, "harmed")
        self.write(self.a, BODY)
        self.assertNotIn(RULE, self.use(self.a))
        self.assertNotIn(RULE, self.use(self.b))

    def test_list_and_review_explain_a_quiet_lesson(self):
        self.cover(self.a)
        listed = {p: json.loads(self.cli("list", cwd=p))[0] for p in (self.a, self.b)}
        self.assertEqual(("active", "covered"), (listed[self.a]["status"], listed[self.a]["here"]))
        self.assertEqual("", listed[self.b]["here"])
        self.assertIn("COVERED", self.cli("review", "report", cwd=self.a))

    def test_answer_needs_the_skill_in_this_project(self):
        elsewhere = self.root / "elsewhere"
        (elsewhere / ".git").mkdir(parents=True)
        with self.assertRaises(Exception):
            self.cli("review-result", self.ident, "covered", cwd=elsewhere)
        self.assertIn(RULE, self.use(self.a))

    def test_lessons_retired_by_older_versions_stay_off_until_approved(self):
        with closing(sqlite3.connect(self.store_file())) as db, db:
            db.execute("UPDATE lessons SET status='retired'")
        self.assertNotIn(RULE, self.use(self.b))
        self.assertIn("retired", self.cli("review", "report", cwd=self.b))
        self.cli("approve", self.ident, cwd=self.b)
        self.assertIn(RULE, self.use(self.b))

    def store_file(self):
        return next(self.root.rglob("lessons.db"))


if __name__ == "__main__":
    unittest.main()
