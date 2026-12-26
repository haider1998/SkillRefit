"""Exercise the portable launcher and interpreter binding with paths containing spaces."""
import json
import unittest
from pathlib import Path
import subprocess
import sys

from test_refit import RefitFixture, SCRIPTS

ROOT = SCRIPTS.parents[2]
sys.path.insert(0, str(ROOT))
from skillrefit import bind_python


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
        result = subprocess.run([hook["command"], *args], input=json.dumps(data), **options)
        self.assertIn("brief", result.stdout)
