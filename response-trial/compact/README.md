# Compact prompt trial

[Open the standalone tool](compare.html) locally in a browser. It includes the questions, grading keys and tokenizer. The comparison does not make network requests. It never changes model settings.

## Measured input savings

| Across 50 questions | Original | Compact | Reduction |
|---|---:|---:|---:|
| Entire visible input | 3,756 | 1,924 | 48.8% |
| Question text alone | 2,706 | 1,574 | 41.8% |
| Formatting instructions including separators | 1,050 | 350 | 66.7% |

Version 3 spends nine additional tokens across three questions to clarify desk names, ranking by store and which entries form a window. [Version 2](audit-v2.csv) added “Verify all constraints.” before the output instruction at four tokens per question compared with [version 1](audit-v1.csv). The accuracy effect is unknown. This is an input audit of 50 hand-edited examples. See [audit.csv](audit.csv) for every pair. Prompt A specifies a final line with a prefix and permits explanation. The compact version asks for just the value using “Answer only.” or “Integer only.”. The question-only comparison excludes these instructions. The shorter format trades away explanations and may change correctness.

Counts use tiktoken 0.14.0 with the public o200k_base vocabulary. They exclude replies, hidden reasoning, chat framing, shared context and system instructions. The actual tokenizer and model serving a ChatGPT session may differ. The browser and Python implementations agreed on the 100 benchmark inputs. For pasted replies the browser count is an estimate, particularly for unusual Unicode.

## Targets still requiring evidence

The new prompts have no live model results. The numbers in the parent results directory are for an earlier comparison with different prompts. No specific model version was available in that signed-out trial. The earlier median of 3.489 seconds gives an illustrative 2× speed threshold of 1.7445 seconds. Test against a contemporaneous baseline instead of relying on this older time.

1. Use fresh chats with the same model and settings. Time from sending to the finished reply. Use the indicated alternating order and paste full replies. Export before closing or refreshing. The tool only exports pairs with both times and replies. Record any timeout separately and flag a missing pair. Do not claim a speedup from incomplete measurements.
2. For an equal set of tasks divide the baseline median by the compact median. Compare the total visible input plus visible output tokens separately. Hidden tokens are unavailable.
3. Compare correct counts and list introduced errors. A possible proxy for “2× smarter” is at most half as many failures on matched tasks. This proxy does not measure general intelligence. It needs a nonzero baseline error count.
4. Even 50 perfect answers cannot establish 99.99% reliability. This [sequential protocol](VALIDATION.md) requires at least 49,548 independent correct first attempts with zero errors for the first frozen candidate. Repeating these questions is insufficient.

## Rewriting a new question

Use the same information and answer format in both versions. List the initial state, operations in order, exclusions, units, bounds, tie rules and output constraints. Remove narrative filler and repeated instructions. Keep each relevant condition explicit and preserve ambiguity-free labels. Never evaluate intermediate steps, reveal a key or narrow the possible answers. Keep original wording wherever shortening changes meaning. Append “Verify all constraints. Answer only.” or use “Integer only.” in place of “Answer only.” when the original specifically asks for an integer. Have a reviewer compare the two prompts without looking at the solution.

These are editing instructions for development. Before validation, freeze a reproducible procedure and define the workload and review process. Include preparation time and costs separately if the intended use involves rewriting on demand. The speed comparison here measures send to completed response.

## Rebuild and verify

Use Python 3.10+ from this directory. The builder reads the two parent JSON decks. The tokenizer may need to download its public vocabulary once. No OpenAI API key is used.

```sh
python -m pip install tiktoken==0.14.0 playwright
python -m playwright install chromium
python build_compact.py
python check.py
```

The generated HTML embeds the o200k_base vocabulary and a browser-adapted tokenizer pattern. See [license](LICENSE-tiktoken.txt).

## Token efficiency and errors

Run `python compact/efficiency.py compact-scores.json` from the project root on a downloaded comparison. It checks input counts against the matching audit, lists mistakes fixed and introduced, and divides all visible tokens spent by the number of correct replies. If no answers were correct that ratio is undefined. Missing or timed-out attempts need a separate record and prevent a full comparison. The first stage requires 50/50 correct, at most half as many errors with a nonzero baseline, at least 30% fewer visible tokens and a median time ratio of at least 2. Stage 2 raises the speed ratio to 4 and limits errors to one-quarter of baseline. Both stages keep the other targets. See [independent validation](VALIDATION.md) for the 99.99% target. These descriptive results do not verify reliability or hidden usage.

## Manual recording with resume

Install tiktoken 0.14.0, then run `python compact/manual.py` from the project root. The tokenizer may download its public vocabulary on first use. Submit each displayed prompt yourself in a fresh chat. Record only synthetic replies. The recorder keeps times, model labels, status and numeric scores outside the repository under trial-checkpoints, with a separate token audit for each version. Enter q at the model prompt to pause. Run the same command to resume. Stop at service limits. No response text is saved. Formatting flags detect missing baseline prefixes and extra compact lines or prefixes. Inspect other mismatches independently. Timing includes manual reaction delays. After every complete pair the recorder runs the offline check directly. A pause between arms leaves that pair pending and retains the first attempt.

## Decision

The recorder and browser use the same version fingerprint. Run [the combined verifier](VALIDATION.md#check-all-four-goals-together) on private files. It requires a complete development screen and fresh independent evidence for all four goals. The browser cannot establish total token usage. Software tests with synthetic values check the decision logic only.


## Scheduled checks

Run `python3 compact/monitor.py` from the project root, once per check. The monitor makes no network calls and needs only Python 3.10 or newer. It can be called directly or by a recurring task. It never opens ChatGPT, collects replies or starts another scheduled task.

Use one private directory for the current version. The preferred location is `../trial-checkpoints/<version>/`, where the recorder saves `first-attempts.jsonl` and its matching `audit.csv`. A browser export named `compact-scores.json` is also supported. Keep only one development source in the study directory. For verification add `protocol.json`, `holdout.jsonl` and `review.json` as specified in the [validation protocol](VALIDATION.md). The monitor also accepts a single study in `../trial-checkpoints/` or a development export with its matching files in the workspace root. It refuses to combine locations.

Each invocation atomically updates the private `last-check.json` under the version directory with a UTC timestamp, counts and stage status. No raw messages or answer keys go into this record. Input and verifier fingerprints let the monitor skip unchanged waiting data. If a record conflicts with another export, preserve the original attempt and investigate the files. Do not discard failures.

- `waiting` means that the check worked and the evidence is insufficient. Stage 2 stays locked while stage 1 is unverified.
- `invalid` means the check found a problem reading or validating the evidence. The monitor exits with code 2.
- `review_pass` means both stages passed the numerical and supplied review checks. Verify authenticity and provenance against the actual trial history before reporting.

The monitor returns code 0 when it ran normally, including when it is waiting. Only `compact/verify.py` with the actual evidence files uses code 0 to signal a joint performance pass. A successful check on an empty directory creates no measurements.
