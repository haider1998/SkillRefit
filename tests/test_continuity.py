"""Fresh hook processes over persistent project state, with unrelated-session controls."""
import unittest

from test_refit import RefitFixture

ASK = "For meeting recaps use headings Decisions, Next Steps and Owners."
ANSWER = "## Decisions\nBlue\n## Next Steps\nOrder samples\n## Owners\nSam"
QUERY = "Prepare the minutes of the meeting."
SKILL = "studio:review"


class Continuity(RefitFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.cli("enable", "--adaptive", "--learn-brief")

    def teach(self, text=ASK, sid="a", reply=ANSWER, skill=None):
        self.prompt(text, sid)
        if skill:
            self.skill(sid, skill)
        self.event("Stop", sid, last_assistant_message=reply)

    def skill(self, sid, name=SKILL, kind="PostToolUse"):
        return self.event(kind, sid, tool_name="Skill", tool_input={"skill": name})

    def failed_command(self, sid="a", error="Exit code 1\nfailed", command="check --example", **extra):
        return self.event("PostToolUseFailure", sid, tool_name="Bash", error=error,
                          tool_input={"command": command}, **extra)

    def test_explicit_once(self):
        self.teach("From now on, " + ASK)
        rule, = self.cli("status")["rules"]
        self.assertEqual((rule["state"], rule["support"]), ("trial", 1))
        self.assertIn("Owners", self.prompt(QUERY, "fresh"))
        self.assertFalse(self.prompt("Prepare meeting notes as plain text.", "other"))
        self.assertFalse(self.prompt("Calculate the minutes until the next meeting.", "unrelated"))

    def test_brief_synonyms(self):
        self.teach("I prefer concise final replies.", reply="OK")
        self.teach("Keep your completion report succinct.", "b", reply="OK")
        self.assertIn("brief", self.prompt("Fix the bug", "other"))

    def test_once_within_session_only(self):
        self.teach()
        self.assertFalse(self.prompt(QUERY, "other"))
        self.assertIn("Owners", self.prompt(QUERY))
        self.event("Stop", last_assistant_message=ANSWER)
        self.assertFalse(self.prompt("Draft meeting notes."))
        self.assertEqual(self.cli("status")["rules"][0]["support"], 1)

    def test_ordinary_skill_correction_follows_skill(self):
        self.teach(skill=SKILL)
        self.assertFalse(self.prompt(QUERY, "fresh"))
        self.assertFalse(self.skill("fresh", "studio:draw", "PreToolUse"))
        self.assertIn("Owners", self.skill("fresh", SKILL, "PreToolUse"))
        self.assertFalse(self.skill("fresh"))
        self.assertFalse(self.prompt("Draft a launch review.", "other"))
        self.assertFalse(self.skill("other"))

    def test_paraphrases(self):
        self.teach()
        self.teach("Please organize the meeting minutes under Decisions, Next Steps, Owners.", "b")
        self.assertIn("Owners", self.prompt("Give me the team sync summary.", "next"))
        self.assertEqual(len(self.cli("status")["rules"]), 1)

    def test_open_vocabulary_scope_pair(self):
        self.teach(ASK.replace("meeting recaps", "loom inspections"), skill=SKILL)
        self.teach(ASK.replace("meeting recaps", "weaving checks"), "b", skill=SKILL)
        self.assertIn("Owners", self.prompt("Give me weaving checks", "new"))
        self.assertIn("Owners", self.prompt("Get a loom inspection", "new2"))
        self.assertFalse(self.prompt("Weaving inspection", "new3"))
        self.assertEqual(self.cli("stats")["learned_aliases"], 1)

    def test_no_trial_from_untrusted_or_missing_outcomes(self):
        for i, text in enumerate(("Just this time always " + ASK, "Example: always " + ASK,
                                  "Never " + ASK, "Someone said: always " + ASK)):
            self.teach(text, str(i))
        self.teach("From now on, " + ASK, "wrong", reply="OK")
        self.assertFalse(self.prompt(QUERY, "control"))

    def test_repeated_failure_once_each_turn(self):
        self.prompt("Check files")
        self.assertFalse(self.failed_command(tool_use_id="1"))
        self.assertFalse(self.failed_command(tool_use_id="1"))
        self.assertIn("twice", self.failed_command(tool_use_id="2"))
        self.assertFalse(self.failed_command(tool_use_id="3"))
        self.event("Stop")
        self.prompt("Check again")
        self.assertFalse(self.failed_command())
        self.assertNotIn(b"check --example", next(self.data.glob("*.sqlite3")).read_bytes())

    def test_failure_scope(self):
        self.prompt("Check files")
        for reason in ["network timeout", "permission denied", "credentials", "cancelled"]:
            for _ in range(2):
                self.assertFalse(self.failed_command(error="Exit code 1\n" + reason))
        self.assertFalse(self.failed_command(agent_id="x"))
        self.assertFalse(self.failed_command(agent_id="y"))
        self.assertFalse(self.failed_command())
        self.assertIn("twice", self.failed_command(agent_id="x"))
        self.assertFalse(self.cli("status")["rules"])

    def test_manager_recovery_without_instruction(self):
        (self.project / "package.json").write_text('{"packageManager":"pnpm@10.0.0"}')
        self.prompt("Check the latest fix.")
        self.assertIn("pnpm", self.failed_command(command="npm test"))
        self.event("PostToolUse", tool_name="Bash", tool_input={"command":"pnpm test"})
        self.event("Stop")
        self.assertIn("pnpm", self.prompt("Run the tests", "fresh"))
        self.assertFalse(self.prompt("Run npm test", "override"))
        self.assertFalse(self.prompt("Draft a release summary", "other"))
        self.assertEqual(self.rule("pnpm")["support"], 1)
        # A previously successful recovery should not outlive the manifest.
        (self.project / "package.json").write_text('{"packageManager":"npm@10.0.0"}')
        self.assertFalse(self.prompt("Run the tests", "changed"))
        self.assertEqual(self.rule("pnpm")["state"], "held")

    def recovery(self, second=None, mismatch=False, stop="Stop", skill=SKILL):
        path = self.project / "example-file.txt"
        path.write_text("original")
        self.prompt("Fix a typo.")
        self.skill("a", skill)
        if second:
            self.skill("a", second)
        data = dict(file_path=str(path), old_string="missing", new_string="corrected")
        hint = self.event("PostToolUseFailure", tool_name="Edit", tool_input=data,
                          error="String to replace not found. Confidential contents.")
        if not mismatch:
            path.write_text("corrected")
        data["old_string"] = "original"
        self.event("PostToolUse", tool_name="Edit", tool_input=data)
        self.event(stop)
        return hint

    def test_saved_repair_exact_skill_and_undo(self):
        self.assertIn("Re-read", self.recovery())
        self.event("SessionStart", "b")
        self.prompt("Update the guide.", "b")
        self.assertFalse(self.skill("b", "studio:other", "PreToolUse"))
        self.assertIn("previous edit", self.skill("b", SKILL, "PreToolUse"))
        self.assertFalse(self.skill("b"))
        rule, = self.cli("status")["rules"]
        self.assertEqual(rule["linked_plugins"], 1)
        self.cli("undo", rule["name"])
        self.prompt("Try again", "c")
        self.assertFalse(self.skill("c"))
        self.cli("forget", rule["name"])
        self.assertFalse(self.cli("status")["rules"])
        raw = next(self.data.glob("*.sqlite3")).read_bytes()
        for marker in (b"example-file.txt", b"Confidential contents", b"corrected", SKILL.encode()):
            self.assertNotIn(marker, raw)

    def test_repair_expires_and_supports_bare_skill(self):
        self.recovery(skill="frontend-design")
        for sid in ("b","c","d"):
            self.prompt("Fix a typo.", sid)
            hint = self.event("UserPromptExpansion", sid, command_name="frontend-design")
            self.assertEqual(bool(hint), sid != "d")
        self.assertEqual(self.cli("status")["rules"][0]["state"], "held")

    def test_no_durable_recovery_on_ambiguity(self):
        for kwargs in ({"mismatch":True}, {"second":"studio:other"}, {"stop":"StopFailure"}):
            self.recovery(**kwargs)
            self.assertFalse(self.cli("status")["rules"])

    def test_review_mode(self):
        self.cli("mode", "review")
        self.assertFalse(self.recovery())
        self.teach("From now on, " + ASK, "b", skill=SKILL)
        self.assertFalse(self.prompt(QUERY, "c"))
        self.assertFalse(self.skill("c"))
        self.assertTrue(all(r["state"] == "candidate" for r in self.cli("status")["rules"]))

    def test_clear_follow_up_correction_once(self):
        self.prompt("Draft a meeting recap")
        self.event("Stop", last_assistant_message="Prose.")
        self.teach("Actually, use headings Decisions, Next Steps and Owners.")
        self.assertIn("Owners", self.prompt("Give me meeting minutes", "fresh"))
        self.assertEqual(self.cli("stats")["correction_trials"], 1)

    def test_wrong_folder_recovery_requires_matching_filename(self):
        for name in ("other.txt", "sample.txt"):
            self.prompt("Check the title", name)
            self.skill(name)
            self.event("PostToolUseFailure", name, tool_name="Read", error="File does not exist",
                       tool_input={"file_path": str(self.project / "wrong/sample.txt")})
            path = self.project / name
            path.write_text("new title")
            self.event("PostToolUse", name, tool_name="Edit",
                       tool_input=dict(file_path=str(path), old_string="title", new_string="new title"))
            self.event("Stop", name)
            self.assertEqual(bool(self.cli("status")["rules"]), name == "sample.txt")
        self.prompt("Write a summary without editing.", "no")
        self.assertFalse(self.skill("no"))
        self.prompt("Fix typos", "yes")
        self.assertIn("different folder", self.skill("yes"))
