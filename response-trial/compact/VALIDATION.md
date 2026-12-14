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
