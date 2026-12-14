# Testing a 99.99% accuracy target

The 50 public tasks and all questions used during prompt tuning are development examples. Their results never count toward the reliability test. The previous 29,956 figure is for a single predetermined test with no errors and no repeated attempts. This project allows continued testing and multiple candidates, so it needs a different rule.

## Before collecting evidence

1. Define the target population, sampling procedure, difficulty mix and scoring rules before drawing any validation items. Keep the workload comparable to the benchmark. Make questions independently scorable with an independent reference solution. Exclude overlapping, repeated or trivially relabeled cases. Verify the generator separately. The claim only covers this defined population and service configuration.
2. Freeze a general prompt transformation, its version, deployment conditions and pass criteria before drawing fresh questions. A hand-edited lookup table for known questions is insufficient. Assign a permanent number k starting at 1 for the first validation candidate. A change informed by validation requires a new number, new data and a new log. Never reset the numbering to improve the odds.
3. Use one first attempt per new question per arm. Alternate baseline and candidate order. Keep elapsed times and all scored outcomes, including wrong answers. Predefine handling of missing replies, outages, format errors and timeouts. Never drop unfavorable outcomes. Suspend at service limits. Log interruptions, model changes, and any risk to independence. No unsent test counts as an observation.
4. Keep an append-only local record of trials and checkpoints. Exclude answer keys from prompts. Do not record private conversations or identifying data. Keep historical attempts separate. The statistical script uses counts only and cannot validate task provenance or independence.

## Sequential check

Run `python compact/accuracy.py --candidate 1 --trials 0 --errors 0` from the project root, replacing counts with actual cumulative held-out observations for the frozen candidate. No network or API is used by the calculator. A planning estimate of future perfect answers is not evidence.

Let p0 = 0.0001 be the failure-rate threshold. For each alternative q in {0, 0.000025, 0.00005, 0.000075, 0.00009}, compute the likelihood ratio

    (q / p0)^errors × ((1 − q) / (1 − p0))^(trials − errors).

Average the five ratios, taking 0^0 as 1. Compare the log of the average to log(20 k (k+1)). This is a one-sided sequential test. Under independent representative sampling with failure probability at least p0 under the null, the mixture is a nonnegative supermartingale starting at 1. Ville's inequality bounds the probability of ever crossing the threshold by 0.05 / (k (k+1)). Summing over k bounds false accuracy claims across validation attempts by 5%. This also works under a conditional null where the failure probability given the past is at least p0 on every trial.

With k=1 the first possible crossing is 49,548 trials with no mistakes, or 85,735 trials with one mistake if no prior crossing occurred. Tests of different candidates cannot be pooled. Repeated question templates, model drift, unrepresentative samples and selective reporting can invalidate the interpretation.

The accuracy check does not test other targets. Separately compare paired median time, failure counts and visible input plus response tokens for the same version. Report the speed and token ratios as observations with uncertainty, not as statistically verified by this test. The ChatGPT interface cannot establish hidden token usage. Fewer failures on a defined workload do not establish greater general intelligence.

## Check all four goals together

Run from the project root with Python 3.10 or later. Keep evidence in a private directory outside the public project. These commands read local files only. They do not call ChatGPT. Use only permitted manual collection and stop at service limits. Never use an answer key in a prompt.

```sh
python compact/verify.py
python compact/verify.py --development ../trial-checkpoints/compact-scores.json
python compact/verify.py --development ../trial-checkpoints/compact-scores.json \
  --protocol ../trial-checkpoints/protocol.json \
  --holdout ../trial-checkpoints/holdout.jsonl \
  --review ../trial-checkpoints/review.json
```

Exit 1 means the joint claim is blocked. Exit 2 means invalid evidence or a read error. Exit 0 requires a complete development screen, independent review and all four observed and statistical checks for both stages on the same held-out sample. A bare command reports missing evidence and the current deck fingerprint. No explicit file means no evidence for that step. Check the files against the private trial log before sharing aggregate results. Never publish a raw report containing question identifiers.

### Private file formats

- **Development** accepts the browser's JSON export or the manual recorder's `first-attempts.jsonl`. Use the current deck only. Its fingerprint covers questions, answers, token counts and tokenizer data. Both arms of all 50 tasks must be present, with 50 correct compact answers, a positive baseline error count, at least 2× median speed and at least 30% fewer visible tokens. The second screen raises the speed ratio to 4 and requires at most one-quarter as many errors with the same other conditions. An incomplete pair is invalid. Request failures prevent a joint pass.
- **Protocol** is a JSON object frozen and time-stamped before any validation draw. Record `candidate` as the permanent positive integer k and `version` as the deck fingerprint. Provide nonempty strings for `population`, `sampling`, `procedure`, `conditions` and `scoring` detailing the plan above. Document the actual total-token measurement method in `total_token_source` and a known hard upper bound per request in `token_upper_bound` as a positive integer. The bound must apply to both arms of every possible draw. Never infer it from the observed maximum. Omit these fields when unavailable. The combined decision will remain blocked.
- **Holdout** is an append-only JSON Lines file of completed pairs in original order. Bind each pair to the frozen file with `protocol_sha256` (lowercase SHA-256 of its exact bytes). Record `index` starting at 1 with no gaps, unique nonpublic `task_id`, `order` (`AB` at odd indices and `BA` at even ones), and `prompt_sha256` (SHA-256 of the full baseline prompt stripped at both ends and encoded in UTF-8). A means baseline. Include `baseline` and `compact` objects on each line.
- **Both arms** require positive numeric `seconds`, boolean `correct` and `format_mismatch`, `status` of `ok`, `timeout` or `error`, and integer `input` and `output` counts for visible text. Zero output is allowed on a failed request. Mark every format mismatch and request failure wrong. Include positive integer `total_tokens` per arm only if independently measured, including nonvisible usage. Never substitute visible estimates. Keep the original attempt log, timestamps, order, any shown model and incomplete pairs separately. Any pending or skipped attempts preclude sign-off.
- **Review** is a separate JSON object completed after independent review of the original records. Include the lowercase SHA-256 hashes of the three exact files as `development_sha256`, `protocol_sha256` and `holdout_sha256`. Record true or false for `frozen_before_sampling`, `independent_representative`, `complete_first_attempts`, `matched_conditions` and `actual_totals_verified`. Every item must be true. An appended observation needs a new review. File hashes bind a review to specific bytes. They cannot prove provenance, identify semantic duplicates, detect all omissions, authenticate a reviewer or turn fixtures into live results.

### Joint statistical decision for stage 1

Let A be baseline and B compact. Each arm summary lists A first. Use independent representative pairs with stable marginal distributions and no order or carryover effects. Alternation alone cannot remove drift. A violation invalidates the review. The following checks supplement the accuracy test above.

1. **Errors.** For each pair compute d = (A wrong − 2 × B wrong) / 2, with wrong equal to 0 or 1. Require positive baseline errors. This tests the ratio of population error rates.
2. **Total usage.** Set d = (0.7 × A total − B total) / U for the prespecified token bound U. This tests a reduction in mean total usage. Missing counts or an unavailable bound prevent verification. Exceeding U invalidates the test. Keep the observation and never clip it.
3. **Evidence for each of these differences.** For each fixed λ in 0.01, 0.05, 0.1, 0.25, 0.5, 0.75 and 0.9, multiply (1 + λd) across pairs. Average the seven products. Under the corresponding null of nonpositive mean difference, d ≥ −1 and the average is a nonnegative supermartingale starting at 1. Require the average to reach 1/α where α = 0.05 / (k(k+1)).
4. **Speed.** Compare marginal medians. At n pairs use rank j = floor(n × (0.5 − sqrt(log(2n(n+1)/α)/(2n)))). Require j ≥ 1 and the j-th smallest A time to exceed twice the j-th largest B time. One-sided Hoeffding bounds spend α/(2n(n+1)) per tail per look. Summing over both tails and all n gives at most α.
5. **Decision.** Check all four targets together at the current cumulative look. Under a false joint claim, at least one component null is true. Passing every check requires crossing that true null's boundary. The chance of ever doing so is at most α for this candidate and at most 5% summed over all candidates under the stated conditions. This intersection–union argument supports only the joint claim. Individual numbers are descriptive diagnostics. Report the sample size, procedure, limits, failures and uncertainty. Do not infer improvement across other populations or changes to the hosted model.

### Fixed order for stage 2

Prespecify both stages before collecting validation evidence. Use the same candidate number, observations, independent review and stopping rules. Stage 1 tests 2× speed and at most half as many errors. Stage 2 tests 4× speed and at most one-quarter as many errors. Both require at least 99.99% accuracy and at least 30% fewer actual total tokens. The development and held-out reports display diagnostic comparisons even while the decision is locked.

In stage 2, change the error difference to d = (A wrong − 4 × B wrong) / 4. Its lower bound remains −1, so the same mixture applies. For speed require the lower A median bound to exceed four times the upper B median bound. Equality of the observed sample ratio meets the descriptive threshold but cannot establish the statistical speed claim by itself.

The verifier checks stage 1 first. A failure keeps `stage2_status` locked. A stage 1 pass with insufficient evidence for stage 2 yields `pending`. Only two passes on the same snapshot give `joint_pass` true. Under this fixed sequence a false claim requires crossing the first false stage's boundary. Its probability is bounded by α for candidate k, including repeated looks. The original bound summed over candidates still applies. Do not select stages after seeing data. If tuning resumes, assign the next permanent k, obtain new independent observations and repeat both stages. Never carry a pass across versions.
