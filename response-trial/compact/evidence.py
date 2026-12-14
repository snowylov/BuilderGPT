"""Anytime checks for matched pairs from one frozen, independently sampled workload."""
from math import exp, floor, log, log1p, sqrt
from statistics import median

if __package__:
    from .accuracy import check
else:
    from accuracy import check


def log_mixture(differences):
    """Log of the average of fixed betting products. Each difference must be >= -1."""
    bets = (.01, .05, .1, .25, .5, .75, .9)
    scores = [0.] * len(bets)
    for d in differences:
        if d < -1:
            raise ValueError("Difference exceeds the prespecified downside bound")
        for i, bet in enumerate(bets):
            scores[i] += log1p(bet * d)
    high = max(scores)
    return high + log(sum(exp(score - high) for score in scores) / len(scores))


def median_bounds(a, b, alpha):
    """Lower A and upper B median bounds with spending across both tails and every n."""
    n = len(a)
    epsilon = sqrt(log(2 * n * (n + 1) / alpha) / (2 * n))
    rank = floor(n * (.5 - epsilon))
    if rank < 1:
        return None, None
    return sorted(a)[rank - 1], sorted(b)[-rank]


def evaluate(pairs, candidate, token_bound=None):
    """Compute numerical checks only. Caller validates provenance and record types."""
    n = len(pairs)
    alpha = .05 / (candidate * (candidate + 1))
    threshold = log(1 / alpha)
    a, b = zip(*pairs)
    ea, eb = (sum(not row['correct'] for row in arm) for arm in (a, b))
    reliability = check(candidate, n, eb)
    ta, tb = ([r['seconds'] for r in arm] for arm in (a, b))
    low, high = median_bounds(ta, tb, alpha)
    speed = median(ta) / median(tb)
    complete = all(r.get('total_tokens') is not None for arm in (a, b) for r in arm)
    visible = []
    for arm, misses in ((a, ea), (b, eb)):
        inputs = sum(r['input'] for r in arm)
        outputs = sum(r['output'] for r in arm)
        visible.append(dict(input=inputs, output=outputs, combined=inputs+outputs,
                            tokens_per_correct=(inputs+outputs)/(n-misses) if n>misses else None))
    totals = [sum(r['total_tokens'] for r in arm) for arm in (a, b)] if complete else None
    tokens = None
    if complete and token_bound:
        tokens = log_mixture((7*x['total_tokens'] - 10*y['total_tokens']) / (10*token_bound)
                             for x, y in pairs)

    def stage(factor, error_key):
        # Dividing by the factor keeps the worst possible paired loss at -1.
        errors = log_mixture(((not x['correct']) - factor * (not y['correct'])) / factor
                             for x, y in pairs)
        return {
            'observed': {
                'accuracy': 10000*eb <= n,
                error_key: factor*eb <= ea if ea else None,
                'speed': speed >= factor,
                'token_savings': 10*totals[1] <= 7*totals[0] if complete else None,
            },
            'evidence_checks': {
                'accuracy': reliability['accuracy_boundary_met'],
                error_key: errors >= threshold if ea else None,
                'speed': low > factor*high if low is not None else None,
                'token_savings': tokens >= threshold if tokens is not None else None,
            },
            'log_error_evidence': errors,
        }

    return dict(visible=visible, visible_savings=1-visible[1]['combined']/visible[0]['combined'],
                pairs=n, accuracy_test=reliability, errors=[ea, eb],
                errors_fixed=sum(not x['correct'] and y['correct'] for x, y in pairs),
                errors_introduced=sum(x['correct'] and not y['correct'] for x, y in pairs),
                format_mismatches=[sum(r['format_mismatch'] for r in arm) for arm in (a,b)],
                request_failures=sum(r['status'] != 'ok' for arm in (a,b) for r in arm),
                median_seconds=[median(ta), median(tb)], speed_ratio=speed,
                median_bounds=[low, high], total_tokens=totals,
                total_savings=1-totals[1]/totals[0] if complete else None,
                total_tokens_per_correct=[t/(n-e) if n>e else None
                                          for t,e in zip(totals,(ea,eb))] if complete else None,
                log_token_evidence=tokens, log_boundary=threshold,
                **stage(2, 'half_errors'), stage2=stage(4, 'quarter_errors'))
