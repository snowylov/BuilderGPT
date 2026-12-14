"""Build a local report for a paired JSON export from trial.html."""
import argparse
import json
import math
from html import escape
from pathlib import Path

from stats import BOOTSTRAP_DRAWS, BOOTSTRAP_SEED, summarize

ROOT = Path(__file__).resolve().parent
TARGET = 0.30
FIELDS = {"task_id", "arm", "repeat", "seconds", "correct", "status"}


def verdict(estimate, interval, complete, errors):
    if estimate is None:
        return "Undefined with zero baseline failures"
    if errors or not complete:
        return "Inconclusive"
    if estimate < TARGET:
        return "Below target in this sample"
    if interval is None or interval[0] < TARGET:
        return "Uncertain despite point estimate"
    return "Supported on this deck"


def analyze(rows, deck):
    if deck not in ("pilot", "tasks"):
        raise ValueError("Choose pilot or tasks")
    tasks = json.loads((ROOT / f"{deck}.json").read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows or len(rows) % 2 or len(rows) > 2 * len(tasks):
        raise ValueError("Expected one or more complete pairs within the selected deck")
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError(f"Unexpected fields in row {i + 1}")
        expected = (tasks[i // 2]["id"], "ABBA"[i % 4], 1)
        if (row["task_id"], row["arm"], row["repeat"]) != expected:
            raise ValueError(f"Row {i + 1} does not match deck order or repeat number")
        if row["status"] != "ok" and row["correct"]:
            raise ValueError(f"Row {i + 1} marks a timeout or error as correct")

    stats = summarize(rows)
    complete = stats["n_pairs"] == len(tasks)
    stats.update(deck=deck, deck_size=len(tasks), complete=complete, target=TARGET,
                 bootstrap_draws=BOOTSTRAP_DRAWS, bootstrap_seed=BOOTSTRAP_SEED)
    for metric in ("time", "error"):
        stats[metric + "_assessment"] = verdict(
            stats[metric + "_reduction"], stats[metric + "_ci"], complete, stats["errors"])
    stats["both_supported"] = all(
        stats[m + "_assessment"] == "Supported on this deck" for m in ("time", "error"))
    return stats


def pairs(rows):
    for i in range(0, len(rows), 2):
        yield sorted(rows[i:i + 2], key=lambda r: r["arm"])


def grade(row):
    if row["status"] != "ok":
        return row["status"]
    return "pass" if row["correct"] else "fail"


def pct(x):
    return "undefined" if x is None else f"{x:.1%}"


def ci(bounds):
    return "unavailable" if bounds is None else f"{pct(bounds[0])} to {pct(bounds[1])}"


def coverage(s):
    label = "Pilot" if s["deck"] == "pilot" else "Main"
    status = "complete" if s["complete"] else "partial"
    return f"{label} deck · {s['n_pairs']} of {s['deck_size']} pairs · {status}"


def markdown(rows, s):
    n = s["n_pairs"]
    conclusion = ("Both targets have support on this deck." if s["both_supported"] else
                  "The data do not establish both 30% targets.")
    a, b = s["a_failures"], s["b_failures"]
    goals = f"{s['a_median'] * (1-TARGET):.5f} s"
    delta = s["time_reduction"]
    change = (f"B took {pct(abs(delta))} {'less' if delta > 0 else 'more'} time at the median."
              if delta else "The median response times were equal.")
    limits = []
    if not s["complete"]:
        limits.append("This is a partial run. Complete the deck before assessing either target.")
    if s["errors"]:
        limits.append(f"{s['errors']} request errors or timeouts make target comparisons inconclusive.")
    if a == 0:
        limits.append("A had zero failures, so relative failure reduction is undefined.")
    if n < 2:
        limits.append("One pair is insufficient for bootstrap intervals.")
    elif s["error_ci"] is None:
        limits.append("The failure interval is unavailable because too many resamples had zero baseline failures.")
    rule = " ".join(limits)
    result = f"""# ChatGPT response trial

{coverage(s)}

**{conclusion}** A uses the standard prompt. B adds a request to check constraints and return only the final line.

| Measure | A · Baseline | B · Concise | Reduction | 95% interval | Assessment |
|---|---:|---:|---:|---|---|
| Median elapsed time | {s['a_median']:.4f} s | {s['b_median']:.4f} s | {pct(s['time_reduction'])} | {ci(s['time_ci'])} | {s['time_assessment']} |
| Failed answers | {a}/{n} | {b}/{n} | {pct(s['error_reduction'])} | {ci(s['error_ci'])} | {s['error_assessment']} |

{change} A scored {n-a}/{n} correct ({(n-a)/n:.1%}). B scored {n-b}/{n} ({(n-b)/n:.1%}).
The time target was a median of {goals} or less. Positive reductions favor B. Negative reductions mean B performed worse.

{rule}

![Elapsed times and grading outcomes by question](chart.svg)

## Paired observations

| Task | Order | A seconds | A grade | B seconds | B grade |
|---|---|---:|---|---:|---|
"""
    for i, (x, y) in enumerate(pairs(rows)):
        order = "BA" if i % 2 else "AB"
        result += (f"| {x['task_id']} | {order} | {x['seconds']} | {grade(x)} | "
                   f"{y['seconds']} | {grade(y)} |\n")
    result += f"""
## Interpretation

- Each question has one run per prompt. The first prompt alternates by task. The export supplies elapsed times and grades. It cannot verify model identity, timing conditions or the original responses.
- Success requires the expected value on the final line in the specified format. Failures include wrong answers, format errors, timeouts and request errors. Every elapsed time counts.
- Both targets use (A − B) / A, applied separately to median time and failure counts. The latter is a narrow task score. It cannot measure general intelligence.
- The marginal 95% percentile intervals resample paired tasks {BOOTSTRAP_DRAWS:,} times with seed {BOOTSTRAP_SEED}. The failure interval requires nonzero baseline failures in at least 97.5% of draws and uses those draws only.
- A target receives support here only for a complete deck without request errors or timeouts, with an estimate and lower interval bound of at least 30%. The intervals are exploratory. They do not establish performance on new tasks, models or sessions.

[Machine-readable summary](summary.json)
"""
    return result.replace("\n\n\n\n", "\n\n")


def chart(rows, s):
    """Paired dot plot with distinct marker shapes and explicit text grades."""
    n = s["n_pairs"]
    height = 230 + 50 * n
    ink, muted, green, blue = "#143d37", "#47615b", "#087966", "#3556ad"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 {height}" '
        f'width="1060" height="{height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Elapsed seconds and correctness by task</title>',
        f'<desc id="desc">{coverage(s)}. Circles show A. Squares show B. Shorter times lie to the left.</desc>',
        '<rect width="100%" height="100%" rx="16" fill="#fbfcf8"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def text(x, y, label, size=16, color=ink, bold=False, anchor="start"):
        weight = 700 if bold else 400
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                   f'font-size="{size}" font-weight="{weight}">{escape(str(label))}</text>')

    def dot(x, y, arm):
        if arm == "A":
            out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{green}"/>')
        else:
            out.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="1" fill="{blue}"/>')

    text(32, 40, "Elapsed time and correctness", 27, bold=True)
    text(32, 69, coverage(s), 16, muted)
    for arm, x, title, color in [("A", 710, "Baseline", green), ("B", 880, "Concise", blue)]:
        dot(x, 35, arm)
        text(x+14, 41, f"{arm} · {title}", 17, color, True)
        text(x+14, 68, f"{n - s[arm.lower() + '_failures']}/{n} correct", 15, muted)
    text(32, 122, "Question", 15, muted, True)
    text(250, 102, "Elapsed seconds  ·  lower is faster", 15, muted, True)
    text(712, 122, "A   Time / grade", 15, green, True)
    text(882, 122, "B   Time / grade", 15, blue, True)
    end = 140 + 50*n
    step = max(row["seconds"] for row in rows) / 5
    scale = 10 ** math.floor(math.log10(step))
    maximum = math.ceil(step / scale * 2) * scale * 2.5
    for i in range(n):
        if i % 2 == 0:
            out.append(f'<rect x="15" y="{140+50*i}" width="1030" height="50" fill="#edf3ee"/>')
    for i in range(6):
        x = 250 + i*82
        text(x, 128, f"{maximum*(i/5):.3g}", 14, muted, anchor="middle")
        out.append(f'<path d="M{x} 140 V{end}" stroke="#d4dfd7"/>')
    for i, pair in enumerate(pairs(rows)):
        y = 165 + 50*i
        text(32, y+6, pair[0]["task_id"], 16)
        a, b = (round(250 + 410*(row["seconds"]/maximum), 2) for row in pair)
        out.append(f'<path d="M{a} {y-7} L{b} {y+7}" stroke="#8ba89f" stroke-width="2"/>')
        dot(a, y-7, "A")
        dot(b, y+7, "B")
        for row, x in zip(pair, (774, 944)):
            text(x, y+6, f"{row['seconds']:.3f}", 15, anchor="end")
            text(x+12, y+6, grade(row), 15, green if row["correct"] else "#ab3b16", True)
    text(32, end+35, "Median time", 16, bold=True)
    text(250, end+35, "B reaches the time target at 70% of A or less.", 15, muted)
    text(712, end+35, f"{s['a_median']:.4f} s", 16, green, True)
    text(882, end+35, f"{s['b_median']:.4f} s", 16, blue, True)
    text(32, end+66, "Each line joins the two runs for one question. Grades use exact final answers.", 15, muted)
    return "\n".join(out + ["</g>", "</svg>", ""])


def generate(source, deck, out):
    rows = json.loads(source.read_text(encoding="utf-8"))
    s = analyze(rows, deck)
    outputs = {
        "summary.json": json.dumps(s, indent=2, allow_nan=False) + "\n",
        "report.md": markdown(rows, s),
        "chart.svg": chart(rows, s),
    }
    if source.resolve() in [(out / name).resolve() for name in outputs]:
        raise ValueError("Input would be overwritten by report output")
    out.mkdir(parents=True, exist_ok=True)
    for name, body in outputs.items():
        (out / name).write_text(body, encoding="utf-8")
    return s


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Paired JSON from trial.html")
    parser.add_argument("--deck", choices=["pilot", "tasks"], default="pilot")
    parser.add_argument("--out", type=Path, required=True, help="Directory for Markdown, SVG and JSON")
    args = parser.parse_args()
    try:
        summary = generate(args.source, args.deck, args.out)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(coverage(summary))
    print("Time:", summary["time_assessment"])
    print("Failures:", summary["error_assessment"])
    print("Report:", args.out / "report.md")
