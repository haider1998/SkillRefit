"""Validate the paid pilot scorer and paired analysis without inference."""
import importlib.util
from pathlib import Path
import sys
import unittest

SPEC = importlib.util.spec_from_file_location("live_outcomes", Path(__file__).resolve().parents[1] / "bench/live_outcomes.py")
pilot = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = pilot
SPEC.loader.exec_module(pilot)


class LiveOutcomes(unittest.TestCase):
    def test_scoring_rejects_format_only_and_wrong_facts(self):
        examples = [
            ("## Decisions\nBlue\n## Next Steps\nOrder fabric Friday\n## Owners\nMia", "## Decisions\n## Next Steps\n## Owners"),
            ("Date,Vendor,Amount\n2026-12-15,Metro,40.00", "Date,Vendor,Amount\n2026-12-15,Metro,400"),
            ('{"depot":"Lima","parcel":"B","route":"rail"}', '{"depot":"Lima","parcel":"C","route":"rail"}'),
            ("pnpm test", "npm test"),
            ("ui/checkout.html", "archive/checkout.html"),
            ("We chose blue and Mia will order fabric Friday.", "A meeting happened.")]
        for case, (correct, wrong) in zip(pilot.CASES, examples, strict=True):
            with self.subTest(case=case.name):
                self.assertTrue(pilot.score(case, correct))
                self.assertFalse(pilot.score(case, wrong))

    def test_balanced_sequence(self):
        plan = list(pilot.sequence(5))
        self.assertEqual(len(plan), 60)
        self.assertEqual(sum(arm == "native" for _, _, arm in plan[::2]), 15)

    def test_selected_case_sequence(self):
        cases = (pilot.CASES[0], pilot.CASES[-1])
        plan = list(pilot.sequence(2, cases))
        self.assertEqual(len(plan), 8)
        self.assertEqual({case.name for _, case, _ in plan}, {"meeting", "exception"})
        self.assertEqual([arm for _, _, arm in plan[::2]], ["native", "refit", "refit", "native"])

    def test_summary_excludes_unpaired_calls_and_keeps_failures(self):
        def row(case, arm, success, error=False, cost=0.01):
            return dict(repeat=0, case=case, arm=arm, success=success, error=error,
                        cost_usd=cost, elapsed_s=1)
        result = pilot.summarize([row("meeting", "native", False, True),
                                  row("meeting", "refit", True), row("expense", "native", True)])
        self.assertEqual(result["complete_pairs"], 1)
        self.assertEqual(result["incomplete_pairs"], 1)
        self.assertEqual(result["errors"], 1)
        self.assertEqual(result["refit_only_successes"], 1)
        self.assertEqual(result["native"]["successes"], 0)
        self.assertEqual(result["refit"]["successes"], 1)
        self.assertEqual(result["native"]["cost_usd"], 0.01)
        self.assertEqual(result["all_calls_reported_cost_usd"], 0.03)
        self.assertEqual(result["by_case"]["expense"]["incomplete_pairs"], 1)
        self.assertEqual(result["by_case"]["meeting"]["refit_successes"], 1)
        with self.assertRaises(ValueError):
            pilot.summarize([row("meeting", "native", False), row("meeting", "native", True)])
