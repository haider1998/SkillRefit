"""What is a lesson and what is just today's job, and which skills a lesson belongs to."""
from contextlib import closing
import json
import sqlite3
import subprocess
import sys
import unittest

from test_lessons import SCRIPT, LessonsFixture

JOB = "Build a pricing page for Acme with a $49 plan."


class WhatToLearnTest(LessonsFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.env["SKILLREFIT_REFLECT"] = "force"

    def skill(self, session, *names, typed=False):
        out = ""
        for name in names:
            out = (self.hook(self.a, session, "UserPromptExpansion", command_name=name) if typed else
                   self.hook(self.a, session, "PostToolUse", tool_name="Skill", tool_input={"skill": name}))
        return out

    def end(self, session):
        event = dict(cwd=str(self.a), session_id=session, hook_event_name="Stop")
        out = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT), "hook"], input=json.dumps(event),
                             env=self.env, capture_output=True, text=True, check=True).stdout
        return json.loads(out)["reason"] if out else ""

    def test_only_the_standing_part_is_saved(self):
        rule = "From now on start every page in Figma."
        for number, (prompt, saved) in enumerate((
            (f"{rule} {JOB}", rule),
            (f"{JOB} {rule}", rule),
            (f"/design {rule} {JOB}", rule),
            (f"/design /sheets {rule}\n{JOB}", rule),
            (f"{rule} Never skip the mobile frame. {JOB}", f"{rule} Never skip the mobile frame."),
            (f"From now on use short names, e.g. pay or cart. {JOB}", "From now on use short names, e.g. pay or cart."),
            (f"From now on:\n- start in Figma\n- show me two options\n{JOB}",
             "From now on: - start in Figma - show me two options"),
            ("Remember: invoices need a PO number. Totals go last.", "invoices need a PO number. Totals go last."),
        )):
            with self.subTest(prompt):
                self.say(self.a, f"s{number}", prompt)
                self.assertEqual([row["text"] for row in self.lessons()], [saved])
                self.cli("forget", self.lessons()[0]["id"])

    def test_a_job_given_to_a_skill_is_not_a_lesson(self):
        self.say(self.a, "s", f"/design {JOB}")
        self.skill("s", "design", typed=True)
        self.assertEqual(self.end("s"), "")
        self.assertEqual(self.lessons(), [])

    def test_the_kind_of_job_recalls_a_lesson_but_a_client_name_does_not(self):
        self.say(self.a, "s", "Build a website for Acme Foods. From now on start in Figma.")
        self.assertEqual(self.say(self.b, "t", "Email Acme Foods about lunch"), "")
        self.assertIn("Figma", self.say(self.b, "u", "Create a landing page website"))
        with closing(sqlite3.connect(self.root / "data/lessons/lessons.db")) as db:
            self.assertNotIn("foods", str(db.execute("SELECT * FROM lessons").fetchone()).lower())

    def test_a_limit_after_the_instruction_still_counts(self):
        self.say(self.a, "s", "From now on start in Figma. Just for today.")
        self.assertEqual(self.lessons(), [])

    def test_skills_of_one_message_share_the_lesson(self):
        self.say(self.a, "s", "Make a page and a sheet. From now on put totals at the bottom.")
        self.skill("s", "design", "sheets")
        self.assertEqual(self.lessons()[0]["skill"], "design,sheets")
        for number, name in enumerate(("design", "sheets")):
            self.assertIn("put totals", self.skill(f"n{number}", name))
        self.assertEqual(self.skill("n3", "email"), "")

    def test_a_later_message_links_to_the_skills_last_used(self):
        self.say(self.a, "s", "Make a sheet")
        self.skill("s", "sheets")
        self.say(self.a, "s", "Now a page")
        self.skill("s", "design")
        self.say(self.a, "s", "From now on start in Figma.")
        self.assertEqual(self.lessons()[0]["skill"], "design")

    def test_saying_it_again_with_another_skill_adds_a_link(self):
        for session, name in (("s", "design"), ("t", "slides")):
            self.say(self.a, session, "From now on use the brand font.")
            self.skill(session, name)
        self.assertEqual([row["skill"] for row in self.lessons()], ["design,slides"])

    def test_claude_can_link_several_skills_and_export_keeps_them(self):
        self.cli("add", "Use the brand font", "--skill", "design,slides", "--project")
        self.assertIn("brand font", self.skill("s", "slides"))
        self.assertIn("brand font", self.cli("review", "design"))
        self.cli("export", str(self.root / "team.json"))
        self.assertEqual(json.loads((self.root / "team.json").read_text())[0]["skill"], "design,slides")
        self.cli("forget", self.lessons()[0]["id"])
        self.assertEqual(self.skill("t", "slides"), "")

    def test_withdrawn_limited_and_secret_instructions_are_not_saved(self):
        for text in ("From now on use Comic Sans. No wait, forget that.", "From now on use the old logo. Only until Friday.",
                     "From now on use the API key sk-test-4f9a8b7c6d5e4f3a2b1c for uploads"):
            self.say(self.a, "s", text)
            self.assertEqual(self.lessons(), [], text)

    def test_a_cloud_session_says_its_disk_is_temporary(self):
        self.assertNotIn("temporary", self.say(self.a, "s", "From now on start in Figma."))
        self.env["CLAUDE_CODE_REMOTE"] = "true"
        self.assertIn("temporary cloud computer", self.say(self.a, "s", "From now on use the brand font."))


if __name__ == "__main__":
    unittest.main()
