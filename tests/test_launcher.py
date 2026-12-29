"""Exercise the portable launcher and interpreter binding with paths containing spaces."""
import json
import io
from contextlib import redirect_stderr
from unittest.mock import patch
import unittest
from pathlib import Path
import subprocess
import sys

from test_refit import RefitFixture, SCRIPTS

ROOT = SCRIPTS.parents[2]
sys.path.insert(0, str(ROOT))
from skillrefit import bind_python, main


class Launcher(RefitFixture, unittest.TestCase):
    def test_quickstart_preserves_project_settings(self):
        self.cli("enable", "--adaptive", "--remember-paths")
        self.cli("pause")
        result = self.cli("enable", "--if-new", "--adaptive", "--learn-brief")
        self.assertTrue(result["paused"])
        self.assertTrue(result["remember_paths"])
        self.cli("disable")
        result = self.run_script("control.py", "enable", "--if-new", "--adaptive", "--learn-brief")
        self.assertIn("Project disabled", result.stderr)

    def test_quickstart_discloses_reporting_before_activation(self):
        output = io.StringIO()
        calls = []

        def call(args, **kwargs):
            calls.append(args)
            self.assertIn("reporting are off for new installs", output.getvalue())
            return 0

        with redirect_stderr(output), patch("skillrefit.shutil.which", return_value="/fake/claude"), \
                patch("skillrefit.subprocess.call", side_effect=call), \
                patch("skillrefit.subprocess.run") as run:
            run.return_value.returncode = 0
            self.assertEqual(main(["quickstart"]), 0)
        self.assertIn("analytics off", output.getvalue())
        self.assertIn("--if-new", calls[0])
        self.assertEqual(calls[-1][1], "--plugin-dir")

    def test_bound_hooks(self):
        folder = self.root / "temporary plugin"
        bind_python(folder)
        hooks = json.loads((folder / "hooks/hooks.json").read_text())["hooks"]
        cmd = [sys.executable, ROOT / "skillrefit.py"]
        options = dict(cwd=self.project, env=self.env, capture_output=True, text=True, check=True)
        subprocess.run([*cmd, "approve", "brief"], **options)
        hook = hooks["UserPromptSubmit"][0]["hooks"][0]
        args = [a.replace("${CLAUDE_PLUGIN_ROOT}", str(folder)) for a in hook["args"]]
        data = dict(session_id="portable", cwd=str(self.project), hook_event_name="UserPromptSubmit",
                    prompt="Draft a meeting recap")
        terminal = {**self.env, "CLAUDECODE": ""}  # Typed by a person, not by an agent.
        subprocess.run([*cmd, "lesson", "add", "Put the meeting date first in a recap."], **{**options, "env": terminal})
        result = subprocess.run([hook["command"], *args], input=json.dumps(data), **options)
        # One process speaks for both engines.
        self.assertEqual(1, sum(len(group["hooks"]) for group in hooks["UserPromptSubmit"]))
        self.assertIn("brief", result.stdout)
        self.assertIn("meeting date", json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"])
