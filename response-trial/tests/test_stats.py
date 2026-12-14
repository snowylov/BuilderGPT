import unittest

from stats import summarize


def pair(task="one", repeat=0, a=10, b=7, correct_a=False, correct_b=True):
    return [
        dict(task_id=task, repeat=repeat, arm=arm, seconds=t, correct=ok, status="ok")
        for arm, t, ok in [("A", a, correct_a), ("B", b, correct_b)]
    ]


class TrialStatsTests(unittest.TestCase):
    def test_exact_target_and_deterministic_order(self):
        rows = []
        for i in range(20):
            rows.extend(pair(str(i), correct_a=i >= 10, correct_b=i >= 7))
        result = summarize(rows)
        self.assertEqual(result, summarize(reversed(rows)))
        self.assertEqual(result["n_pairs"], 20)
        self.assertEqual(result["n_tasks"], 20)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(result["a_failures"], 10)
        self.assertEqual(result["b_failures"], 7)
        self.assertEqual(result["time_reduction"], 0.30)
        self.assertEqual(result["error_reduction"], 0.30)
        self.assertEqual(result["time_ci"], [0.30, 0.30])
        self.assertLess(result["error_ci"][0], 0.30)
        self.assertGreater(result["error_ci"][1], 0.30)

    def test_errors_are_failures_and_keep_their_elapsed_time(self):
        rows = pair(correct_a=True) + pair(repeat=1, a=30, b=15, correct_b=False)
        rows[0]["status"] = "error"
        rows[1]["status"] = "timeout"
        result = summarize(rows)
        self.assertEqual(result["a_median"], 20)
        self.assertEqual(result["b_median"], 11)
        self.assertEqual(result["errors"], 2)
        self.assertEqual(result["a_failures"], 2)
        self.assertEqual(result["b_failures"], 2)
        self.assertEqual(result["error_reduction"], 0)
        self.assertIsNone(result["time_ci"])
        self.assertIsNone(result["error_ci"])

    def test_bootstrap_keeps_repeats_together(self):
        # Individual repeats vary, but both whole tasks have identical effects.
        rows = (pair("x", 0, 2, 5) + pair("x", 1, 18, 9, correct_b=False)
                + pair("y", 0, 4, 2) + pair("y", 1, 16, 12, correct_b=False))
        result = summarize(rows)
        self.assertEqual(result["n_pairs"], 4)
        self.assertEqual(result["n_tasks"], 2)
        self.assertEqual(result["time_ci"], [0.30, 0.30])
        self.assertEqual(result["error_ci"], [0.5, 0.5])

    def test_regression_and_sparse_baseline(self):
        result = summarize(pair(a=4, b=6, correct_b=False)
                           + pair("two", a=4, b=6, correct_a=True, correct_b=False))
        self.assertEqual(result["time_reduction"], -0.5)
        self.assertEqual(result["error_reduction"], -1)
        self.assertIsNone(result["error_ci"])

    def test_zero_baseline_has_no_relative_result(self):
        result = summarize(pair(correct_a=True) + pair("two", correct_a=True))
        self.assertIsNone(result["error_reduction"])
        self.assertIsNone(result["error_ci"])

    def test_rejects_malformed_pairs(self):
        for rows in [[], [None], [{}], pair()[:1], pair() + pair(),
                     pair()[:1] + pair(repeat=1)[1:]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(rows)

    def test_rejects_malformed_rows(self):
        for key, values in {
            "seconds": [0, -1, True, float("inf"), float("nan"), "1"],
            "task_id": ["", "  ", None],
            "repeat": [True, 1.1, "1"],
            "correct": [0, None, "true"],
            "status": ["OK", None],
            "arm": ["C", None],
        }.items():
            for value in values:
                rows = pair()
                rows[0][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    summarize(rows)
