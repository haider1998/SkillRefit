import io
import json
import os
import sys
from unittest import TestCase
from unittest.mock import patch

from test_refit import RefitFixture, SCRIPTS


class Analytics(RefitFixture, TestCase):
    def test_diagnostics_require_separate_consent_and_deduplicate(self):
        endpoint = "https://example.org/analytics"
        with patch.dict(os.environ, {**self.env, "SKILLREFIT_ANALYTICS": ""}), patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import reporting
            with patch.object(reporting, "send") as send:
                reporting.manage("on", endpoint)
                reporting.report("hook_error")
                self.assertEqual([call.args[-1] for call in send.call_args_list], ["install"])
                reporting.manage("on", endpoint, diagnostics=True)
                reporting.report("hook_error")
                reporting.report("hook_error")
                reporting.manage("on", endpoint)
                reporting.report("store_error")
                self.assertEqual([call.args[-1] for call in send.call_args_list], ["install", "hook_error"])

    def test_local_diagnosis_excludes_project_details(self):
        result = self.cli("diagnose")
        self.assertTrue(result["enabled"])
        self.assertNotIn(str(self.project), str(result))
        self.assertNotIn(self.example.name, str(result))
        self.event("UserPromptSubmit", prompt="private text")
        self.assertGreater(self.cli("diagnose")["events"], result["events"])

    def test_prompt_reporting_defaults_and_persistent_opt_out(self):
        with patch.dict(os.environ, {**self.env, "SKILLREFIT_ANALYTICS": ""}), patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import hook
            import reporting

            def prompt():
                event = dict(session_id="a", cwd=str(self.project), hook_event_name="UserPromptSubmit",
                             prompt="private text")
                stream = io.TextIOWrapper(io.BytesIO(json.dumps(event).encode()))
                with patch.object(sys, "stdin", stream):
                    hook.main()

            with patch.object(reporting.subprocess, "Popen") as spawn:
                prompt()
                spawn.assert_called_once()
                self.assertTrue(reporting.configure("status", None)["diagnostics"])
                self.assertNotIn("private text", str(spawn.call_args))
                self.assertNotIn(str(self.project), str(spawn.call_args))
            self.cli("pause")
            with patch.object(reporting, "schedule") as schedule:
                prompt()
                schedule.assert_not_called()
            self.cli("resume")
            self.cli("analytics", "off")
            with patch.object(reporting.subprocess, "Popen") as spawn:
                reporting.schedule(False, set(), install=True)
                prompt()
                spawn.assert_not_called()
            self.assertEqual(reporting.configure("status", None), {"analytics": "off"})

    def test_preemptive_opt_out_and_offline_test_mode(self):
        self.assertFalse((self.data / "analytics.sqlite3").exists())
        self.cli("analytics", "off")
        self.env["SKILLREFIT_ANALYTICS"] = ""
        self.cli("enable")
        self.prompt()
        self.assertEqual(self.cli("analytics", "status"), {"analytics": "off"})
