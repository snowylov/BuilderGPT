# ChatGPT response trial

Pilot deck · 10 of 10 pairs · complete

**The data do not establish both 30% targets.** A uses the standard prompt. B adds a request to check constraints and return only the final line.

| Measure | A · Baseline | B · Concise | Reduction | 95% interval | Assessment |
|---|---:|---:|---:|---|---|
| Median elapsed time | 4.5395 s | 5.0955 s | -12.2% | -46.6% to 13.4% | Below target in this sample |
| Failed answers | 2/10 | 2/10 | 0.0% | unavailable | Below target in this sample |

B took 12.2% more time at the median. A scored 8/10 correct (80.0%). B scored 8/10 (80.0%).
The time target was a median of 3.17765 s or less. Positive reductions favor B. Negative reductions mean B performed worse.

The failure interval is unavailable because too many resamples had zero baseline failures.

![Elapsed times and grading outcomes by question](chart.svg)

## Paired observations

| Task | Order | A seconds | A grade | B seconds | B grade |
|---|---|---:|---|---:|---|
| pilot-seating | AB | 4.44 | pass | 5.288 | pass |
| pilot-discount | BA | 2.648 | pass | 2.241 | fail |
| pilot-filter | AB | 7.514 | pass | 8.072 | pass |
| pilot-release | BA | 1.663 | pass | 2.882 | pass |
| pilot-rotate | AB | 4.639 | pass | 7.078 | pass |
| pilot-packs | BA | 9.983 | fail | 6.52 | pass |
| pilot-remainder | AB | 4.65 | pass | 4.903 | pass |
| pilot-ledger | BA | 2.9 | pass | 2.806 | pass |
| pilot-bits | AB | 12.259 | fail | 8.106 | fail |
| pilot-logic | BA | 4.064 | pass | 3.562 | pass |

## Interpretation

- Each question has one run per prompt. The first prompt alternates by task. The export supplies elapsed times and grades. It cannot verify model identity, timing conditions or the original responses.
- Success requires the expected value on the final line in the specified format. Failures include wrong answers, format errors, timeouts and request errors. Every elapsed time counts.
- Both targets use (A − B) / A, applied separately to median time and failure counts. The latter is a narrow task score. It cannot measure general intelligence.
- The marginal 95% percentile intervals resample paired tasks 5,000 times with seed 1701. The failure interval requires nonzero baseline failures in at least 97.5% of draws and uses those draws only.
- A target receives support here only for a complete deck without request errors or timeouts, with an estimate and lower interval bound of at least 30%. The intervals are exploratory. They do not establish performance on new tasks, models or sessions.

[Machine-readable summary](summary.json)
