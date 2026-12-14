"""Pool the published measurements as a descriptive cross-deck comparison."""
import json
from pathlib import Path

from report import analyze
from stats import summarize

RESULTS = Path(__file__).resolve().parent / "results"


def pooled():
    rows = []
    for deck in ("pilot", "tasks"):
        data = json.loads((RESULTS / f"{deck}-runs.json").read_text(encoding="utf-8"))
        analyze(data, deck)
        rows.extend(data)
    return summarize(rows)


if __name__ == "__main__":
    (RESULTS / "pooled.json").write_text(
        json.dumps(pooled(), indent=2, allow_nan=False) + "\n", encoding="utf-8")
