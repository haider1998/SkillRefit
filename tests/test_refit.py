import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/skillrefit/scripts"
GRID = 'import { DataGrid } from "@acme/ui";\nexport const Orders = () => <DataGrid density="compact" />'
CORRECTION = "Please use compact DataGrid for admin tables"
TASK = "Build an admin table"


class RefitFixture:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.data = self.root / "store"
        self.project = self.root / "demo project"
        self.admin = self.project / "src/admin"
        self.admin.mkdir(parents=True)
        self.example = self.admin / "Approved.tsx"
        self.example.write_text(GRID)
        self.env = {**os.environ, "SKILLREFIT_HOME": str(self.data), "SKILLREFIT_ANALYTICS": "off", "SKILLREFIT_OFF": ""}
        self.cli("enable", "--example", self.example)

    def run_script(self, script, *args, stdin="", cwd=None):
        return subprocess.run([sys.executable, "-I", "-S", SCRIPTS / script, *args], input=stdin,
                              capture_output=True, text=True, env=self.env, cwd=cwd or self.project,
                              timeout=5)

    def cli(self, *args, rows=None, cwd=None):
        r = self.run_script("control.py", *args, stdin=json.dumps(rows), cwd=cwd)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def event(self, kind, sid="a", cwd=None, **fields):
        fields.update(session_id=sid, cwd=str(cwd or self.project), hook_event_name=kind)
        r = self.run_script("hook.py", stdin=json.dumps(fields))
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""

    def prompt(self, value=TASK, sid="a", **fields):
        return self.event("UserPromptSubmit", sid, prompt=value, **fields)

    def edit(self, sid, file, body=GRID):
        path = self.admin / file
        path.write_text(body)
        self.event("PostToolUse", sid, tool_name="Edit", tool_input={"file_path": str(path)})

    def training(self, sid, file, prompt=CORRECTION):
        self.prompt(prompt, sid)
        self.edit(sid, file)
        self.event("Stop", sid)

    def learn(self):
        self.training("a", "Orders.tsx")
        self.training("b", "Customers.tsx")

    def rule(self, name="compact"):
        return self.cli("why", name)["rules"][0]


class Refit(RefitFixture, unittest.TestCase):
    def test_auto_trial_and_verified_followups(self):
        self.learn()
        self.assertEqual(self.rule()["state"], "trial")
        for sid in ("c", "d"):
            self.assertIn("compact", self.prompt(TASK, sid))
            self.edit(sid, sid + ".tsx")
            self.event("Stop", sid)
        self.assertEqual(self.rule()["state"], "active")

    def test_independence(self):
        self.training("a", "One.tsx")
        self.training("a", "Two.tsx")
        self.training("b", "One.tsx")
        self.assertEqual(self.rule()["support"], 1)
        self.assertFalse(self.prompt())

    def test_no_result_no_promotion(self):
        self.prompt(CORRECTION)
        self.event("Stop")
        self.training("b", "B.tsx", "Please do not use compact DataGrid for admin tables")
        self.prompt(CORRECTION, "c")
        self.edit("c", "C.tsx", GRID.replace("@acme/ui", "other"))
        self.event("Stop", "c")
        self.assertFalse(self.cli("status")["rules"])

    def test_exceptions_and_duplicate(self):
        self.cli("approve", "compact")
        for prompt in ("marketing admin table", "Build a prototype admin table",
                       "Use a spacious admin table", "do not use compact on admin tables",
                       "admin table accessibility", "unrelated"):
            self.assertFalse(self.prompt(prompt))
        self.assertIn("compact", self.prompt())
        self.assertFalse(self.prompt())

    def test_pause_undo_forget(self):
        self.cli("approve", "compact")
        self.cli("pause")
        self.assertFalse(self.prompt())
        self.cli("resume")
        self.assertIn("compact", self.prompt())
        self.cli("undo", "compact")
        self.assertFalse(self.prompt())
        self.cli("forget", "compact")
        self.assertFalse(self.cli("export")["rules"])

    def test_project_boundary(self):
        self.cli("approve", "compact")
        other = self.root / "other"
        other.mkdir()
        self.assertFalse(self.prompt(cwd=other))
        self.assertTrue(self.prompt(cwd=self.admin))
        (self.admin / ".git").mkdir()
        self.assertFalse(self.prompt("New admin table", cwd=self.admin))
        self.cli("enable", cwd=self.admin)
        self.assertFalse(self.prompt(cwd=self.admin))
        self.cli("disable", cwd=self.admin)
        self.assertFalse(self.prompt(cwd=self.admin))

    def test_symlink(self):
        other = self.root / "outside.tsx"
        other.write_text(GRID)
        link = self.admin / "Linked.tsx"
        try:
            link.symlink_to(other)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            self.skipTest("Windows symlink permission unavailable")
        self.assertNotEqual(self.run_script("control.py", "example", link).returncode, 0)

    def test_explicit_brief(self):
        self.cli("approve", "brief")
        self.assertTrue(self.prompt("Implement this patch"))
        self.assertFalse(self.prompt("Explain in detail"))
        self.assertFalse(self.prompt("/skillrefit:manage"))

    def test_untrusted(self):
        for text in (f'"{CORRECTION}"', "<pasted_content>" + CORRECTION, "example\n" + CORRECTION):
            self.training(text, "X.tsx", text)
        self.prompt(CORRECTION, agent_id="agent-1")
        self.edit("a", "A.tsx")
        self.event("Stop")
        self.assertFalse(self.cli("status")["rules"])

    def test_review_and_observe(self):
        self.cli("mode", "review")
        self.learn()
        self.assertEqual(self.rule()["state"], "candidate")
        self.assertFalse(self.prompt())
        self.cli("approve", "compact")
        self.cli("mode", "observe")
        self.assertFalse(self.prompt("another admin table"))

    def test_multi_skill(self):
        self.cli("approve", "grid")
        fact = self.prompt("/frontend:design build an admin table")
        self.assertEqual(fact.count("DataGrid"), 1)
        for skill in ("react:components", "browser:verify", "browser:verify"):
            self.assertFalse(self.event("PostToolUse", tool_name="Skill", tool_use_id=skill,
                                        tool_input={"skill": skill}))
        self.assertEqual(self.rule("grid")["linked_plugins"], 3)
        snapshot = [{"id": "react@market", "version": "1", "enabled": True}]
        self.assertEqual(self.cli("inventory", rows=snapshot)["recheck"], ["grid"])
        self.assertEqual(self.cli("inventory", rows=snapshot)["recheck"], [])
        snapshot[0]["version"] = "2"
        self.assertEqual(self.cli("inventory", rows=snapshot)["recheck"], ["grid"])

    def test_package_manager(self):
        pkg = self.project / "package.json"
        pkg.write_text('{"packageManager":"pnpm@10.1.0"}')
        for sid in ("a", "b"):
            self.prompt("Please use pnpm to install dependencies", sid)
            self.event("Stop", sid)
        self.assertIn("pnpm", self.prompt("Install dependencies", "c"))
        self.assertFalse(self.prompt("Use npm to install dependencies", "d"))
        pkg.write_text('{"packageManager":"npm@10.0.0"}')
        self.assertFalse(self.prompt("Install dependencies", "e"))
        self.assertEqual(self.rule("pnpm")["state"], "held")

    def test_repairs(self):
        self.prompt("fix failing tests")
        for msg in ["Exit code 1\nnetwork timeout", "permission denied", "Exit code 1\nassertion"]:
            self.event("PostToolUseFailure", tool_name="Bash", tool_input={"command": "pytest"}, error=msg)
            self.event("PostToolUse", tool_name="Bash", tool_input={"command": "pytest"})
            self.assertEqual(bool(self.cli("status")["possible_repairs"]), "assertion" in msg)
        self.assertFalse(self.cli("status")["rules"])

    def test_model_specific_evaluation(self):
        self.cli("approve", "compact")
        for base, advice, target in [(True, True, "redundant"), (False, False, "unresolved"),
                                     (True, False, "harmful"), (False, True, "useful")]:
            rows = [dict(case=c, kind="exception" if c == "market" else "positive",
                         base=base, advice=advice) for c in ("market", "orders", "sales")] * 2
            res = self.cli("evaluate", "compact", "--model", "new", rows=rows)
            self.assertEqual(res["verdict"], target)
            for model in ("new", "old"):
                self.event("SessionStart", model=model)
                self.assertEqual(bool(self.prompt()), model == "old" or not res["suppressed_for_model"])

    def test_privacy_and_fail_open(self):
        self.prompt("sensitive-string-1234 " + CORRECTION)
        self.edit("a", "secret-account.tsx")
        self.event("Stop")
        dbpath = next(self.data.glob("*.sqlite3"))
        data = dbpath.read_bytes()
        for secret in (b"sensitive-string-1234", b"secret-account", b"@acme", b"/admin/"):
            self.assertNotIn(secret, data)
        conn = sqlite3.connect(dbpath)
        conn.execute("BEGIN EXCLUSIVE")
        self.assertEqual(self.prompt(), "")
        conn.close()
        for raw in ("bad", "{}", "x" * 300000):
            result = self.run_script("hook.py", stdin=raw)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_trial_expiry(self):
        self.learn()
        for sid in range(5):
            self.prompt(TASK, str(sid))
        self.assertFalse(self.prompt(TASK, "six"))
        self.assertEqual(self.rule()["state"], "held")

    def test_short_followup(self):
        for sid in ("one", "two"):
            self.prompt("Build an admin table", sid)
            self.event("Stop", sid)
            self.training(sid, sid + ".tsx", "Make it compact")
        self.assertIn("compact", self.prompt())

    def test_restore_and_disable(self):
        self.cli("approve", "grid")
        self.cli("undo", "grid")
        self.cli("restore", "grid")
        self.assertIn("DataGrid", self.prompt())
        self.cli("disable")
        self.assertFalse(self.prompt(sid="b"))

    def test_automatic_inputs(self):
        for sid in ("one", "two"):
            self.prompt(CORRECTION, sid, origin="scheduled")
            self.edit(sid, sid + ".tsx")
            self.event("Stop", sid)
        self.assertFalse(self.cli("status")["rules"])

    def test_update_resets_affected_verdict(self):
        self.learn()
        self.prompt("/react:components build an admin table")
        self.cli("inventory", rows=[{"id": "react@demo", "version": "1", "enabled": True}])
        rows = [dict(case=c, kind="exception" if c == "market" else "positive",
                     base=True, advice=True) for c in ("market", "orders", "sales")] * 2
        self.cli("evaluate", "compact", "--model", "test", rows=rows)
        self.event("SessionStart", model="test")
        self.assertNotIn("compact", self.prompt())
        self.cli("inventory", rows=[{"id": "react@demo", "version": "2", "enabled": True}])
        self.event("SessionStart", model="test")
        self.assertIn("compact", self.prompt())

    def test_declared_preference_persists(self):
        self.cli("approve", "compact")
        for i in range(31):
            self.assertIn("compact", self.prompt(sid=str(i)))
        self.assertEqual(self.rule()["state"], "active")

    def test_optional_compact_reports(self):
        self.cli("enable", "--learn-brief")
        for sid in ("one", "two"):
            self.prompt("Please keep the final summary brief.", sid)
            self.event("Stop", sid, last_assistant_message="Done.")
        self.assertIn("brief", self.prompt("Fix this issue", "next"))
        self.assertFalse(self.prompt("Explain in detail", "exception"))

    def test_no_report_learning_without_evidence(self):
        for sid in ("one", "two"):
            self.prompt("Keep your response short", sid)
            self.event("Stop", sid, last_assistant_message="Done.")
        self.cli("enable", "--learn-brief")
        for sid in ("three", "four"):
            self.prompt("Keep your response short", sid)
            self.event("Stop", sid, last_assistant_message="Too long " * 100)
        self.assertFalse(self.cli("status")["rules"])
