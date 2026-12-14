"""Offline boundary tests for the two development screens."""

import csv
from pathlib import Path
import unittest

from compact.efficiency import summarize


def observations(baseline_errors=4, compact_errors=0, compact_seconds=2):
    """Synthetic complete pairs at exactly 30% visible-token savings."""
    rows = []
    audit = Path(__file__).resolve().parents[1] / "compact" / "audit.csv"
    with audit.open(encoding="utf8") as stream:
        for index, task in enumerate(csv.DictReader(stream)):
            if task["task_id"] == "TOTAL":
                continue
            for arm, total, errors, seconds in (
                ("baseline", 200, baseline_errors, 8),
                ("compact", 140, compact_errors, compact_seconds),
            ):
                inputs = int(task[arm + "_input"])
                rows.append(dict(task_id=task["task_id"], variant=arm, input=inputs,
                                 output=total - inputs, seconds=seconds, correct=index >= errors))
    return rows


class EfficiencyStagesTests(unittest.TestCase):
    def test_exact_fourfold_speed_and_token_boundary(self):
        result = summarize(observations())
        self.assertTrue(result["all_sample_goals_met"])
        self.assertEqual(result["stage2_sample_goals"], {
            "accuracy_sample_only": True,
            "quarter_errors": True,
            "visible_token_target": True,
            "speed_target": True,
        })
        self.assertIs(result["all_stage2_sample_goals_met"], True)
        self.assertFalse(result["reliability_verified"])

    def test_stage_one_speed_remains_independent(self):
        for seconds in (4, 2.001):
            with self.subTest(seconds=seconds):
                result = summarize(observations(compact_seconds=seconds))
                self.assertTrue(result["all_sample_goals_met"])
                self.assertFalse(result["stage2_sample_goals"]["speed_target"])
                self.assertIs(result["all_stage2_sample_goals_met"], False)

    def test_quarter_error_boundary_does_not_override_accuracy(self):
        for errors, meets_quarter in ((4, True), (3, False)):
            with self.subTest(baseline_errors=errors):
                result = summarize(observations(baseline_errors=errors, compact_errors=1))
                self.assertTrue(result["sample_goals"]["half_as_many_errors"])
                goals = result["stage2_sample_goals"]
                self.assertIs(goals["quarter_errors"], meets_quarter)
                self.assertFalse(goals["accuracy_sample_only"])
                self.assertFalse(result["all_stage2_sample_goals_met"])

    def test_undefined_reductions_cannot_pass(self):
        for rows, metric in (
            (observations(baseline_errors=0), "quarter_errors"),
            (observations(compact_seconds=None), "speed_target"),
        ):
            with self.subTest(metric=metric):
                result = summarize(rows)
                self.assertIsNone(result["stage2_sample_goals"][metric])
                self.assertIs(result["all_stage2_sample_goals_met"], False)

    def test_one_extra_token_fails_both_targets(self):
        rows = observations()
        rows[-1]["output"] += 1
        result = summarize(rows)
        for key in ("sample_goals", "stage2_sample_goals"):
            self.assertFalse(result[key]["visible_token_target"])
        self.assertFalse(result["all_stage2_sample_goals_met"])

    def test_invalid_development_run_cannot_pass_even_with_strong_metrics(self):
        failed = observations()
        failed[0]["status"] = "timeout"  # A baseline answer already marked incorrect.
        for rows in (failed, observations()[:-2]):
            with self.subTest(pairs=len(rows) // 2):
                result = summarize(rows)
                self.assertTrue(all(result["stage2_sample_goals"].values()))
                self.assertFalse(result["all_sample_goals_met"])
                self.assertIs(result["all_stage2_sample_goals_met"], False)
