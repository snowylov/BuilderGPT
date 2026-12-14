"""Paired estimates of latency and failure reductions for a two-arm trial."""

import math
import random
from statistics import median, quantiles


BOOTSTRAP_DRAWS = 5000
BOOTSTRAP_SEED = 1701
_FIELDS = {"task_id", "arm", "repeat", "seconds", "correct", "status"}


def _group_pairs(rows):
    """Group by task ID, keeping all paired repeats in each task's cluster."""
    pairs = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not _FIELDS.issubset(row):
            raise ValueError(f"Row {index} must be a dict containing {sorted(_FIELDS)}")
        task, repeat, arm = row["task_id"], row["repeat"], row["arm"]
        if not isinstance(task, str) or not task.strip() or type(repeat) is not int:
            raise ValueError(f"Row {index} needs a nonempty task_id and integer repeat")
        if arm not in ("A", "B") or row["status"] not in ("ok", "timeout", "error"):
            raise ValueError(f"Row {index} has invalid arm or status")
        if type(row["correct"]) is not bool:
            raise ValueError(f"Row {index} needs boolean correct")
        seconds = row["seconds"]
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError(f"Row {index} needs positive finite seconds")
        pair = pairs.setdefault((task, repeat), {})
        if arm in pair:
            raise ValueError(f"Duplicate arm {arm} for {task!r} repeat {repeat}")
        pair[arm] = row

    if not pairs:
        raise ValueError("At least one complete pair is required")
    clusters = {}
    for (task, repeat), pair in sorted(pairs.items()):
        if len(pair) != 2:
            raise ValueError(f"Incomplete pair for {task!r} repeat {repeat}")
        a, b = pair["A"], pair["B"]
        clusters.setdefault(task, []).append((
            a["seconds"], b["seconds"],
            a["status"] != "ok" or not a["correct"],
            b["status"] != "ok" or not b["correct"],
        ))
    return list(clusters.values())


def _estimate(clusters):
    a_times, b_times, a_failed, b_failed = zip(*(p for group in clusters for p in group))
    a, b = median(a_times), median(b_times)
    fa, fb = sum(a_failed), sum(b_failed)
    return {
        "n_pairs": len(a_times),
        "a_median": a,
        "b_median": b,
        "a_failures": fa,
        "b_failures": fb,
        "time_reduction": (a - b) / a,
        "error_reduction": (fa - fb) / fa if fa else None,
    }


def _interval(samples):
    # Suppress the interval if the undefined mass exceeds a whole 2.5% tail.
    if len(samples) < BOOTSTRAP_DRAWS * 0.975:
        return None
    cuts = quantiles(samples, n=40, method="inclusive")
    return [cuts[0], cuts[-1]]


def summarize(rows):
    """Compute pooled, run-weighted point estimates and marginal 95% intervals.

    Positive fractions indicate improvement over A. Every non-ok request
    counts as a failure and its recorded elapsed time is retained. A zero
    baseline failure rate makes relative error reduction undefined.

    Resample whole tasks, retaining both arms and every repeat. With fewer
    than two tasks no intervals are reported. The error interval uses draws
    with nonzero baseline failures, provided at least 97.5% qualify.
    """
    rows = list(rows)
    clusters = _group_pairs(rows)
    n = len(clusters)
    result = _estimate(clusters)
    result.update(n_tasks=n, errors=sum(r["status"] != "ok" for r in rows),
                  time_ci=None, error_ci=None)
    if n < 2:
        return result

    rng = random.Random(BOOTSTRAP_SEED)
    times, errors = [], []
    for _ in range(BOOTSTRAP_DRAWS):
        draw = _estimate(rng.choices(clusters, k=n))
        times.append(draw["time_reduction"])
        if draw["error_reduction"] is not None:
            errors.append(draw["error_reduction"])
    result.update(time_ci=_interval(times), error_ci=_interval(errors))
    return result
