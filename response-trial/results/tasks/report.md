# ChatGPT response trial

Main deck · 27 of 40 pairs · partial

**The data do not establish both 30% targets.** A uses the standard prompt. B adds a request to check constraints and return only the final line.

| Measure | A · Baseline | B · Concise | Reduction | 95% interval | Assessment |
|---|---:|---:|---:|---|---|
| Median elapsed time | 3.3890 s | 3.4930 s | -3.1% | -38.1% to 2.7% | Inconclusive |
| Failed answers | 2/27 | 0/27 | 100.0% | unavailable | Inconclusive |

B took 3.1% more time at the median. A scored 25/27 correct (92.6%). B scored 27/27 (100.0%).
The time target was a median of 2.37230 s or less. Positive reductions favor B. Negative reductions mean B performed worse.

This is a partial run. Complete the deck before assessing either target. The failure interval is unavailable because too many resamples had zero baseline failures.

![Elapsed times and grading outcomes by question](chart.svg)

## Paired observations

| Task | Order | A seconds | A grade | B seconds | B grade |
|---|---|---:|---|---:|---|
| poster-packs | AB | 2.215 | pass | 4.026 | pass |
| gallery-line | BA | 5.881 | pass | 8.285 | pass |
| odd-reverse | AB | 2.885 | pass | 3.985 | pass |
| desk-transfer | BA | 2.89 | fail | 4.002 | pass |
| leap-crossing | AB | 3.658 | pass | 2.269 | pass |
| queue-rotations | BA | 4.08 | pass | 3.431 | pass |
| team-pairs | AB | 2.296 | pass | 3.361 | pass |
| trimmed-median | BA | 2.227 | pass | 3.447 | pass |
| invoice-cents | AB | 3.176 | pass | 4.066 | pass |
| label-truth | BA | 4.073 | pass | 4.508 | pass |
| stable-uniques | AB | 2.874 | pass | 3.563 | pass |
| signed-version | BA | 2.766 | pass | 2.254 | pass |
| offset-date | AB | 2.849 | pass | 2.228 | pass |
| modular-update | BA | 3.389 | pass | 3.429 | pass |
| separated-ones | AB | 3.489 | pass | 3.392 | pass |
| sales-ties | BA | 3.5 | pass | 4.079 | pass |
| tank-shift | AB | 6.57 | pass | 3.378 | pass |
| circular-seats | BA | 7.701 | pass | 5.229 | pass |
| rotate-slice | AB | 4.739 | pass | 5.299 | pass |
| parcel-policy | BA | 2.305 | pass | 3.493 | pass |
| open-days | AB | 3.541 | pass | 4.048 | pass |
| directed-distance | BA | 3.48 | pass | 3.445 | pass |
| blocked-point | AB | 2.612 | pass | 4.086 | pass |
| window-start | BA | 4.055 | pass | 3.464 | pass |
| tiered-charge | AB | 2.813 | pass | 3.353 | pass |
| card-digits | BA | 4.128 | pass | 4.09 | pass |
| run-encoding | AB | 2.755 | fail | 3.368 | pass |

## Interpretation

- Each question has one run per prompt. The first prompt alternates by task. The export supplies elapsed times and grades. It cannot verify model identity, timing conditions or the original responses.
- Success requires the expected value on the final line in the specified format. Failures include wrong answers, format errors, timeouts and request errors. Every elapsed time counts.
- Both targets use (A − B) / A, applied separately to median time and failure counts. The latter is a narrow task score. It cannot measure general intelligence.
- The marginal 95% percentile intervals resample paired tasks 5,000 times with seed 1701. The failure interval requires nonzero baseline failures in at least 97.5% of draws and uses those draws only.
- A target receives support here only for a complete deck without request errors or timeouts, with an estimate and lower interval bound of at least 30%. The intervals are exploratory. They do not establish performance on new tasks, models or sessions.

[Machine-readable summary](summary.json)
