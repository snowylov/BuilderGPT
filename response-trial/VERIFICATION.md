# Performance verification

**Current status — awaiting paired observations.** Version 3 clarifies the folder swap, store ranking and moving window tasks. The 50 rewritten inputs have been counted and all reference keys checked. No live results for any compact version are included. The earlier 37 pairs used a different prompt strategy. Their times and grades cannot be combined with the newer input counts to claim success.

| Metric | Current requirement | Evidence | Earlier requirements |
|---|---|---|---|
| Accuracy | 99.99% on independent tasks | Unverified. Earlier variant scored 35/37 (94.59%). | No version has passed the independent reliability check. |
| Errors | At most half the baseline count | Earlier sample went from 4 to 2. This meets the point target only. | Earlier 30% reduction reached in sample. Two-thirds reduction missed. |
| Speed | At most half the baseline median time | Earlier median rose from 3.489 to 3.563 seconds. Speed ratio was 0.979×. | Both 30% less time and 3× speed missed. |
| Tokens | At least 30% fewer | Version 3 input fell from 3,756 to 1,924 (48.8%). No paired output or internal counts. | Version 1 saved 54.3% on inputs. Version 2 saved 49.0%. Version 3 exceeds 20% and falls short of 50% on inputs. Total savings remain unknown for all three. |

## Second stage

The table above describes stage 1. Stage 2 is locked until stage 1 passes. Stage 2 requires a median completion time of at most one-quarter of baseline and at most one-quarter as many errors, with a positive baseline error count. Accuracy and total-token targets stay the same. The earlier 37 observations miss both 4× targets and cannot qualify for either stage.

## What the historical data show

The pilot had two failures per arm in ten pairs. The partial follow-up had two baseline failures and zero variant failures in 27 pairs. The original message limit interrupted collection. Pooling these 37 pairs gives an exploratory 95% error-reduction interval of −100% to +100%. The observed improvement is too uncertain to establish dependable error reduction.

## How to check a new version

1. Run the [manual comparison](compact/README.md) and keep first attempts, including errors. Use the matching prompt version, token audit and fresh chats throughout.
2. Run `python compact/efficiency.py compact-scores.json` for the browser export. Check completion, errors introduced and fixed, tokens per correct answer, median time ratio and historical thresholds. An error-free baseline leaves relative error reduction undefined. All 50 pairs and zero request failures are required for the combined development screen.
3. Follow [the independent validation protocol](compact/VALIDATION.md). A perfect development score cannot verify 99.99% accuracy. The first frozen candidate would need at least 49,548 independent correct answers without failures under the sequential rule. Actual total token usage requires a separate trustworthy measurement.
4. Run [the joint verification command](compact/VALIDATION.md#check-all-four-goals-together) with matching evidence. Missing data, a failed check or an outdated review prevent a pass. A stage 1 pass alone leaves the task open. The public project includes no private records. A bare `python compact/verify.py` reports the missing evidence.

[Historical results](results/pooled.json) · [Input audit v1](compact/audit-v1.csv) · [Input audit v2](compact/audit-v2.csv) · [Input audit v3](compact/audit.csv)
