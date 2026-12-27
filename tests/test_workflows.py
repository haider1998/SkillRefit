"""Exercise independent hook processes against isolated, temporary projects."""
import unittest

from test_refit import RefitFixture


class Workflows(RefitFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.other = self.root / "another"
        self.other.mkdir()
        for folder in (self.project, self.other):
            self.cli("enable", "--adaptive", cwd=folder)
            self.cli("profile", "join", "studio", cwd=folder)

    def skill(self, sid, name="team:design", cwd=None):
        return self.event("PostToolUse", sid, cwd=cwd, tool_name="Skill", tool_input={"skill": name})

    def apply(self, sid, text="Build a pricing page", name="team:design"):
        self.prompt(text, sid, cwd=self.other)
        return self.skill(sid, name, self.other)

    def teach(self, text, sid="a"):
        self.prompt(text, sid)
        self.skill(sid)
        self.event("Stop", sid)

    def lessons(self):
        return self.cli("profile", "list")["lessons"]

    def test_followup_and_scope(self):
        self.teach("Build a website")
        self.prompt("From now on, start in Figma before coding.")
        self.event("Stop")
        self.assertIn("Figma", self.apply("new"))
        self.assertFalse(self.apply("other", name="other:design"))
        self.assertFalse(self.apply("skip", "Build a website without Figma"))
        self.assertFalse(self.apply("api", "Review a Java backend"))
        self.cli("profile", "leave", cwd=self.other)
        self.assertFalse(self.apply("leave"))
        self.cli("profile", "join", "personal", cwd=self.other)
        self.assertFalse(self.apply("isolated"))
        self.cli("profile", "join", "studio", cwd=self.other)
        self.assertIn("Figma", self.apply("back"))
        self.cli("profile", "forget", self.lessons()[0]["id"])
        self.assertFalse(self.apply("forgot"))

    def test_replace_and_exceptions(self):
        self.teach("Whenever you build a website, please use Figma first.")
        self.assertIn("Figma", self.apply("fresh"))
        self.teach("For websites always use Google Stitch.", "b")
        self.assertIn("Google Stitch", self.apply("replace"))
        self.assertEqual(len(self.lessons()), 1)
        self.teach("Always use Figma for this website this time.", "c")
        self.assertIn("Google Stitch", self.apply("kept"))
        self.cli("mode", "observe", cwd=self.other)
        self.assertFalse(self.apply("observe"))

    def test_repeat_ordinary_requests(self):
        for _ in range(2):
            self.teach("Use Figma for the homepage screen.", "one")
        self.assertFalse(self.lessons())
        self.teach("Please use Figma for the registration page.", "two")
        self.assertIn("Figma", self.apply("repeat", "Use the team:design skill to build a dashboard."))

    def test_direct_skill_and_design_options(self):
        self.prompt("Whenever you build a website, use Figma or Google Stitch.")
        self.event("UserPromptExpansion", command_name="builder")
        self.event("Stop")
        self.prompt("Build a website", "second", cwd=self.other)
        hint = self.event("UserPromptExpansion", "second", cwd=self.other, command_name="builder")
        self.assertIn("Figma or Google Stitch", hint)
        self.assertFalse(self.skill("second", "builder", self.other))

    def test_review_custom_note(self):
        self.teach("For this skill, remember: Include keyboard navigation in every prototype.")
        self.assertFalse(self.apply("pending"))
        self.assertFalse(self.cli("profile", "list", cwd=self.other)["lessons"])
        uid = self.lessons()[0]["id"]
        self.cli("profile", "approve", uid)
        self.assertIn("keyboard navigation", self.apply("approved"))
        self.assertFalse(self.apply("skip", "Skip keyboard navigation this time."))

    def test_note_scope_and_rejection(self):
        self.teach("For this skill, always include a rollback plan.")
        uid = self.lessons()[0]["id"]
        self.cli("profile", "forget", uid)
        self.teach("For this skill, remember: my password is secret.", "b")
        self.assertFalse(self.lessons())

    def test_ambiguous_and_failed_turns(self):
        self.prompt("Always use Figma for websites.")
        self.skill("a")
        self.skill("a", "other:design")
        self.event("Stop")
        self.prompt("Always use Figma for websites.", "b")
        self.skill("b")
        self.event("StopFailure", "b")
        self.assertFalse(self.lessons())

    def retry(self, sid, destination="private.example.org", error="Exit code 7", **result):
        self.prompt("Contact an external service", sid)
        self.event("PostToolUseFailure", sid, tool_name="Bash", error=error,
                   tool_input={"command": "curl -fsS https://private.example.org/status"})
        self.event("PostToolUse", sid, tool_name="Bash", tool_response={"stdout": "PRIVATEOUTPUT", **result},
                   tool_input={"command": 'curl -fsS --proxy "$HTTPS_PROXY" https://' + destination + '/status'})
        self.event("Stop", sid)

    def test_proxy(self):
        self.retry("wrong", "different.example.org")
        self.retry("permissions", error="Exit code 22")
        self.retry("interrupted", interrupted=True)
        self.retry("failed", exitCode=7)
        self.assertFalse(self.lessons())
        self.retry("ok")
        self.assertIn("approved proxy", self.prompt("Call another external API", "next", cwd=self.other))
        self.assertFalse(self.prompt("Call an external API without a proxy", "skip", cwd=self.other))
        self.assertFalse(self.prompt("Call an internal service", "internal", cwd=self.other))
        self.cli("profile", "join", "personal", cwd=self.other)
        self.assertFalse(self.prompt("Call an external API", "home", cwd=self.other))
        for path in self.data.glob("*.sqlite3"):
            for secret in (b"private.example.org", b"PRIVATEOUTPUT", b"HTTPS_PROXY"):
                self.assertNotIn(secret, path.read_bytes())

    def test_unseen_skills_and_domains(self):
        for i, (skill, correction, task, expected) in enumerate([
            ("warehouse:quality", "For inventory audits, always verify batch counts.",
             "Review inventory audits", "verify batch counts"),
            ("academic:references", "Always cite primary sources.", "Review a manuscript", "cite primary sources"),
            ("ml:experiment", "For model evaluations, always report confidence intervals.",
             "Compare model evaluations", "confidence intervals"),
            ("data:migrate", "From now on, include rollback steps.", "Plan a database migration", "rollback steps"),
            ("lab:measure", "Always use SI units.", "Analyze a sample", "SI units"),
            ("custom:accessibility", "Always check keyboard navigation.", "Audit this component", "keyboard navigation"),
        ]):
            with self.subTest(skill):
                sid = str(i)
                self.prompt(correction, sid)
                self.skill(sid, skill)
                self.event("Stop", sid)
                self.assertIn(expected, self.apply("new" + sid, task, skill))
        self.assertFalse(self.apply("unrelated", "Review shipping forecasts", "warehouse:quality"))
        self.assertFalse(self.apply("wrong", "Review inventory audits", "other:quality"))

    def test_compound_and_replace(self):
        self.teach("Always use DuckDB.", "a")
        self.teach("Always include query plans.", "b")
        self.teach("Always use PostgreSQL.", "c")
        hint = self.apply("follow", "Analyze the dataset")
        self.assertIn("PostgreSQL", hint)
        self.assertIn("query plans", hint)
        self.assertNotIn("DuckDB", hint)
        self.assertFalse(self.apply("one", "Analyze the dataset using SQLite this time."))

    def test_mcp_repair(self):
        def pair(sid, field="timezone", target="PRIVATE_TARGET", failed=False):
            self.prompt("Schedule a meeting", sid)
            self.skill(sid, "calendar")
            tool = "mcp__private_server__schedule"
            self.event("PostToolUseFailure", sid, tool_name=tool, tool_input={"title": "PRIVATE_TARGET"},
                       error="Missing required argument: " + field)
            self.event("PostToolUse", sid, tool_name=tool, tool_input={"title": target, field: "PRIVATE_VALUE"},
                       tool_response={"isError": failed, "content": "PRIVATE_OUTPUT"})
            self.event("Stop", sid)

        pair("incorrect", target="other")
        pair("failure", failed=True)
        pair("sensitive", field="accessToken")
        self.assertFalse(self.lessons())
        pair("good")
        self.assertIn("timezone", self.apply("new", "Schedule a meeting", "calendar"))
        self.assertFalse(self.apply("unrelated", "Schedule a meeting", "other"))
        for path in self.data.glob("*.sqlite3"):
            for secret in (b"PRIVATE_TARGET", b"PRIVATE_VALUE", b"PRIVATE_OUTPUT", b"private_server"):
                self.assertNotIn(secret, path.read_bytes())

    def test_opt_in_transfer_by_topic(self):
        self.teach("For inventory audits, always verify batch counts.")
        uid = self.lessons()[0]["id"]
        self.cli("profile", "share", uid)
        self.assertIn("batch counts", self.apply("shared", "Review inventory audits", "ops:audit"))
        self.assertFalse(self.apply("different", "Review warehouse audits", "ops:audit"))
        self.cli("profile", "restrict", uid)
        self.assertFalse(self.apply("restricted", "Review inventory audits", "ops:audit"))

    def test_ordinary_followup_corroboration(self):
        self.teach("Plan database migrations")
        self.prompt("Actually, include rollback steps.")
        self.event("Stop", last_assistant_message="Rollback steps are included in the plan.")
        self.assertIn("rollback steps", self.apply("next", "Plan database migrations"))
        self.assertFalse(self.apply("other", "Design a website"))
        self.assertIn("matching reply", self.lessons()[0]["evidence"])
