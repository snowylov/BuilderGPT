"""Sequential accuracy check for one frozen candidate, using held-out counts only."""
import argparse
import json
from math import exp, log, log1p

# Failure probabilities for the null boundary and five fixed alternatives.
LIMIT = 0.0001
ALTERNATIVES = (0.0, 0.000025, 0.00005, 0.000075, 0.00009)


def evidence(candidate, trials, errors):
    """Return log mixture evidence and its boundary. No fitting to the data."""
    if any(type(x) is not int for x in (candidate, trials, errors)):
        raise ValueError("Use integer counts and candidate numbers.")
    if candidate < 1 or not 0 <= errors <= trials:
        raise ValueError("Require candidate >= 1 and 0 <= errors <= trials.")
    terms = []
    for q in ALTERNATIVES:
        if q == 0 and errors:
            continue  # Zero likelihood, still included in the denominator.
        term = (trials - errors) * (log1p(-q) - log1p(-LIMIT))
        if errors:
            term += errors * log(q / LIMIT)
        terms.append(term)
    peak = max(terms)
    score = peak + log(sum(exp(t - peak) for t in terms) / len(ALTERNATIVES))
    boundary = log(20 * candidate * (candidate + 1))
    return score, boundary


def check(candidate, trials, errors):
    score, boundary = evidence(candidate, trials, errors)
    # Planning figure only, assuming no additional errors.
    lo, hi = trials, max(1, trials)
    while evidence(candidate, hi, errors)[0] < boundary:
        hi *= 2
    while lo < hi:
        mid = (lo + hi) // 2
        if evidence(candidate, mid, errors)[0] >= boundary:
            hi = mid
        else:
            lo = mid + 1
    return dict(candidate=candidate, trials=trials, errors=errors,
                observed_accuracy=(trials-errors)/trials if trials else None,
                log_evidence=score, log_boundary=boundary,
                accuracy_boundary_met=score >= boundary,
                additional_perfect_trials_needed=lo - trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("candidate", "trials", "errors"):
        parser.add_argument("--" + field, type=int, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.candidate, args.trials, args.errors), indent=2))
    except ValueError as e:
        parser.error(str(e))
