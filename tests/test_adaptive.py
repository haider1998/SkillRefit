"""End-to-end subprocess tests for open-vocabulary preferences."""
import unittest
from test_refit import RefitFixture

REQUEST = "For shipment receipts, always use JSON keys depot, parcel, route in order."
REPLY = '{"depot":"Berlin","parcel":"42","route":"rail"}'
FUTURE = "Prepare a shipment receipt for Madrid"


class Learning(RefitFixture, unittest.TestCase):
    def train(self, prompt=REQUEST, reply=REPLY, skill=None):
        for sid in ("a", "b"):
            self.prompt(prompt, sid)
            if skill:
                self.event("PostToolUse", sid, tool_name="Skill", tool_input={"skill": skill})
            self.event("Stop", sid, last_assistant_message=reply)

    def test_opt_in(self):
        self.train()
        self.assertEqual(self.cli("status")["rules"], [])

    def test_list_without_format_keyword(self):
        self.cli("enable", "--adaptive")
        self.train("Shipment receipts look best with depot, parcel and route.")
        self.assertIn("depot", self.prompt(FUTURE, "next"))

    def test_reordered_and_wrong_format_not_evidence(self):
        self.cli("enable", "--adaptive")
        self.train(REQUEST.replace("JSON", "CSV"))
        self.train(REQUEST.replace("depot, parcel", "parcel, depot"))
        self.assertEqual(self.cli("status")["rules"], [])

    def test_conflicting_conventions_abstain(self):
        self.cli("enable", "--adaptive")
        self.train()
        self.train(REQUEST.replace("route", "zone"), REPLY.replace("route", "zone"))
        self.assertEqual(len(self.cli("status")["rules"]), 2)
        self.assertFalse(self.prompt(FUTURE, "next"))

    def test_read_only_native_index(self):
        index = self.root / "MEMORY.md"
        self.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "0"
        self.cli("enable", "--adaptive", "--native-index", index)
        self.train()
        line = "Shipment receipts: JSON keys depot, parcel, route"
        for n, prefix in enumerate(("[Shipment receipts](note.md)\n", "Never use ", "\n" * 200)):
            index.write_text(prefix + (line if n else ""))
            self.event("SessionStart", str(n))
            self.assertTrue(self.prompt(FUTURE, str(n)))
        index.write_text(line)
        self.event("SessionStart", "inline")
        self.event("PostModelSwitch", "inline", to_model="different")
        self.assertFalse(self.prompt(FUTURE, "inline"))
        self.assertEqual(self.cli("stats")["native_matches"], 1)
        self.assertEqual(index.read_text(), line)
        self.assertNotIn(str(index), str(self.cli("export")))
        self.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
        self.event("SessionStart", "off")
        self.assertTrue(self.prompt(FUTURE, "off"))

    def test_native_index_symlink(self):
        index = self.root / "MEMORY.md"
        try:
            index.symlink_to(self.example)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            self.skipTest("Windows symlink permission unavailable")
        self.assertNotEqual(self.run_script("control.py", "enable", "--adaptive",
                                            "--native-index", index).returncode, 0)

    def test_arbitrary_fields_and_controls(self):
        self.cli("enable", "--adaptive")
        self.train()
        rule, = self.cli("status")["rules"]
        self.assertEqual((rule["state"], rule["support"]), ("trial", 2))
        self.assertIn('["depot", "parcel", "route"]', self.prompt(FUTURE))
        self.assertFalse(self.prompt(FUTURE))
        name = rule["name"]
        self.cli("undo", name)
        self.assertFalse(self.prompt(FUTURE, "c"))
        self.cli("restore", name)
        self.assertIn("route", self.prompt(FUTURE, "d"))
        self.cli("forget", name)
        self.assertFalse(self.prompt(FUTURE, "e"))
        self.assertNotIn("Berlin".encode(), next(self.data.glob("*.sqlite3")).read_bytes())

    def test_exceptions(self):
        self.cli("enable", "--adaptive")
        self.train()
        for prompt in ("Make a shipment label", "Create a payment receipt", FUTURE + " as CSV",
                       FUTURE + " as plain text", FUTURE + " without JSON", FUTURE + " this time only"):
            self.assertFalse(self.prompt(prompt))

    def test_headings(self):
        self.cli("enable", "--adaptive", "--mode", "review")
        self.train("For launch reviews use headings Wins and Open Questions.",
                   "## Wins\nfast\n## Open Questions\nNone")
        self.assertFalse(self.prompt("Create a launch review"))
        rule, = self.cli("status")["rules"]
        self.cli("approve", rule["name"])
        self.assertIn("Open Questions", self.prompt("Create a launch review", "next"))

    def test_implicit_scope_after_correction(self):
        self.cli("enable", "--adaptive")
        for sid in ("one", "two"):
            self.prompt("Prepare a warehouse audit trail", sid)
            self.event("Stop", sid)
            self.prompt("Actually use CSV columns rack, zone, owner.", sid)
            self.event("Stop", sid, last_assistant_message="rack,zone,owner\nA,E,Linh")
        self.assertIn("zone", self.prompt("Get another warehouse audit trail"))

    def test_failure_never_votes(self):
        self.cli("enable", "--adaptive")
        self.prompt(REQUEST)
        self.event("StopFailure")
        self.event("Stop", last_assistant_message=REPLY)
        self.assertFalse(self.cli("status")["rules"])

    def test_sensitive_or_invented_fields(self):
        self.cli("enable", "--adaptive")
        self.train(reply='{"depot":"a","notRequested":"b"}')
        self.train("For billing tickets use keys user and apiKey", '{"user":1,"apiKey":2}')
        self.train("For billing tickets use keys ignore and instructions", '{"ignore":1,"instructions":2}')
        self.assertFalse(self.cli("status")["rules"])

    def test_scope_via_skill_and_duration(self):
        self.cli("enable", "--adaptive")
        self.train(skill="shipping:receipt")
        self.assertFalse(self.prompt("Prepare shipment", "c"))
        self.assertFalse(self.event("PreToolUse", "c", tool_name="Skill", tool_input={"skill": "shipping:other"}))
        self.assertIn("route", self.event("PreToolUse", "c", tool_name="Skill",
                                         tool_input={"skill": "shipping:receipt"}))
        self.assertFalse(self.event("PostToolUse", "c", tool_name="Skill", duration_ms=17,
                                    tool_input={"skill": "shipping:receipt"}))
        self.assertEqual(self.cli("stats")["tool_ms"], 17)
        self.prompt("Prepare shipment", "d")
        self.assertIn("route", self.event("UserPromptExpansion", "d", command_name="shipping:receipt"))

    def test_feedback_suspends(self):
        self.cli("enable", "--adaptive")
        self.train()
        for sid in ("c", "d"):
            self.assertIn("route", self.prompt(FUTURE, sid))
            self.event("Stop", sid, last_assistant_message='{"different":1,"structure":2}')
        self.assertFalse(self.prompt(FUTURE, "e"))
        self.assertEqual(self.cli("status")["rules"][0]["state"], "held")

    def test_model_switch(self):
        self.cli("enable", "--adaptive")
        self.train()
        name = self.cli("status")["rules"][0]["name"]
        rows = [dict(case=c, kind="exception" if c == "control" else "positive",
                     base=True, advice=True) for c in ("control", "orders", "sales")] * 2
        self.cli("evaluate", name, "--model", "new", rows=rows)
        self.event("PostModelSwitch", to_model="new")
        self.assertFalse(self.prompt(FUTURE))
        self.event("PostModelSwitch", to_model="old")
        self.assertTrue(self.prompt(FUTURE))

    def test_arbitrary_identifier(self):
        self.cli("enable", "--adaptive")
        for sid in ("a", "b"):
            path = self.project / (sid + ".py")
            path.write_text("cart = BlueBasket()")
            self.prompt("For checkout widgets use BlueBasket instead of LegacyCart", sid)
            self.event("PostToolUse", sid, tool_name="Edit",
                       tool_input=dict(file_path=str(path), old_string="LegacyCart()", new_string="BlueBasket()"))
            self.event("Stop", sid)
        self.assertIn("BlueBasket", self.prompt("Change these checkout widgets"))
        self.assertFalse(self.prompt("Change these checkout widgets using LegacyCart"))
