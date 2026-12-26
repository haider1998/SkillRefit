"""Offline checks for the paired pilot. Never start Claude or fetch public files."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))
try:
    import popular
finally:
    sys.path.pop(0)


class PilotTests(unittest.TestCase):
    def test_recap(self):
        for i in range(4):
            prompt, _, answer, _ = popular.task(None, 0, i)
            if i:
                self.assertNotIn("Next Steps", prompt)
            self.assertTrue(popular.correct(None, 0, i, answer))
            self.assertFalse(popular.correct(None, 0, i, answer.replace("fabric", "paper")))
            self.assertFalse(popular.correct(None, 0, i, "## Extra\n" + answer))

    def test_archive_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("ui", "archive"):
                (root / folder).mkdir()
                (root / folder / "checkout.html").write_text(popular.markup("Order"))
            self.assertFalse(popular.correct(root, 1, 3, "Done"))
            (root / "ui/checkout.html").write_text(popular.markup("Pay"))
            self.assertTrue(popular.correct(root, 1, 3, "Done"))

    def test_tool_failures(self):
        def pair(uid, name, data, error):
            return [dict(message=dict(content=[dict(type="tool_use", name=name, input=data, id=uid)])),
                    dict(message=dict(content=[dict(type="tool_result", tool_use_id=uid, is_error=error)]))]
        history = set()
        read = pair("1", "Read", {"file_path": "wrong"}, True)
        skill = {"skill": "pilot:internal-comms"}
        first = popular.metrics(pair("0", "Skill", skill, False) + read +
                                pair("2", "Read", {"file_path": "wrong"}, True), "internal-comms", history)
        self.assertTrue(first["skill_used"])
        self.assertEqual((first["failures"], first["same_session_retries"], first["prior_session_failures"]),
                         (2, 1, 0))
        second = popular.metrics(read + pair("3", "Skill", skill, True), "internal-comms", history)
        self.assertFalse(second["skill_used"])
        self.assertEqual(second["prior_session_failures"], 1)
