import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import report


def fixture(deck="pilot"):
    tasks = json.loads((report.ROOT / f"{deck}.json").read_text(encoding="utf-8"))
    return [
        dict(task_id=task["id"], arm=arm, repeat=1, status="ok",
             correct=(arm == "B"), seconds=10 if arm == "A" else 7)
        for i, task in enumerate(tasks) for arm in ("BA" if i % 2 else "AB")
    ]


class ReportTests(unittest.TestCase):
    def test_export_full_and_partial(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            for deck, rows in (("pilot", fixture()), ("tasks", fixture("tasks")[:6])):
                with self.subTest(deck=deck):
                    source = directory / "runs.json"
                    source.write_text(json.dumps(rows), encoding="utf-8")
                    output = directory / "out" / deck
                    summary = report.generate(source, deck, output)
                    md = (output / "report.md").read_text(encoding="utf-8")
                    self.assertEqual(summary, json.loads(
                        (output / "summary.json").read_text(encoding="utf-8")))
                    self.assertEqual(summary["both_supported"], deck == "pilot")
                    self.assertIn("complete" if deck == "pilot" else "partial", md)
                    self.assertIn("| BA | 10 | fail | 7 | pass |", md)
                    svg = ElementTree.parse(output / "chart.svg")
                    self.assertIn(rows[0]["task_id"], list(svg.getroot().itertext()))
                    self.assertIn("](chart.svg)", md)

    def test_pilot_results(self):
        rows = json.loads((report.ROOT / "results/pilot-runs.json").read_text(encoding="utf-8"))
        result = report.analyze(rows, "pilot")
        self.assertAlmostEqual(result["a_median"], 4.5395)
        self.assertAlmostEqual(result["b_median"], 5.0955)
        self.assertLess(result["time_reduction"], 0)
        self.assertEqual(result["error_reduction"], 0)
        self.assertIsNone(result["error_ci"])
        self.assertFalse(result["both_supported"])

    def test_partial_or_error_suppresses_claims(self):
        rows = fixture()
        self.assertFalse(report.analyze(rows[:-2], "pilot")["both_supported"])
        rows[0]["status"] = "timeout"
        result = report.analyze(rows, "pilot")
        self.assertEqual(result["errors"], 1)
        self.assertFalse(result["both_supported"])
        self.assertIn("Inconclusive", report.markdown(rows, result))

    def test_sparse_and_zero_baselines(self):
        rows = fixture()
        for row in rows:
            row["correct"] = True
        result = report.analyze(rows, "pilot")
        self.assertIn("Undefined", result["error_assessment"])
        rows[0]["correct"] = False
        result = report.analyze(rows, "pilot")
        self.assertEqual(result["error_reduction"], 1)
        self.assertIn("Uncertain", result["error_assessment"])
        self.assertFalse(result["both_supported"])

    def test_rejects_wrong_order_incomplete_and_invalid_rows(self):
        rows = fixture()
        cases = [[], rows[:1], rows[2:], rows[::-1], rows + rows, fixture("tasks")[:2]]
        for kw in [dict(repeat=2), dict(seconds=-1), dict(extra="secret"),
                   dict(correct=True, status="timeout"), dict(status="unknown")]:
            cases.append([dict(rows[0], **kw)] + rows[1:])
        for case in cases:
            with self.assertRaises(ValueError):
                report.analyze(case, "pilot")


if __name__ == "__main__":
    unittest.main()
