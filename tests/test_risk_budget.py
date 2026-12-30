"""Regressions for risk budget."""

import json
import unittest
from pathlib import Path

from calibribbonkit import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="risk_budget"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class RiskBudgetTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("risk_budget.report"))
        self.assertEqual(data, example())

    def test_risk_can_recover_below_an_infeasible_score(self):
        got = analyze(example(), ROOT)
        self.assertEqual(
            got["details"]["operating_point"],
            {"threshold": 0.75, "coverage": 0.8, "retained": 4, "risk": 0.25},
        )
        self.assertTrue(got["ok"])

    def test_ties_and_empty_sets_do_not_create_a_solution(self):
        data = example()
        data["records"] = [{"confidence": 0.7, "correct": y} for y in [True, False]]
        data["retention_target"] = {"min_coverage": 0, "max_risk": 0}
        result = analyze(data, ROOT)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["details"]["operating_point"])
        data["records"].reverse()
        self.assertEqual(result, analyze(data, ROOT))

    def test_target_and_ece_are_both_required(self):
        data = dict(example(), thresholds=[1, 0, 1], max_ece=0)
        got = analyze(data, ROOT)
        self.assertTrue(got["summary"]["target_met"])
        self.assertFalse(got["ok"])
        self.assertEqual([x["retained"] for x in got["details"]["selective_risk"]], [5, 0])

    def test_malformed_target(self):
        for goal in [
            None,
            {},
            {"max_risk": True, "min_coverage": 0},
            {"max_risk": 0.4, "min_coverage": 1.2},
        ]:
            with self.assertRaises(ValueError):
                analyze(dict(example(), retention_target=goal), ROOT)
        with self.assertRaises(ValueError):
            analyze(dict(example(), thresholds=""), ROOT)

    def test_brier_and_bin_means_are_stable_across_record_order(self):
        data = dict(example(), bins=1)
        first = analyze(data, ROOT)
        for _ in range(len(data["records"])):
            data["records"].append(data["records"].pop(0))
            self.assertEqual(analyze(data, ROOT), first)
        self.assertEqual(first["summary"]["brier"], 0.21999999999999997)
