# Compact prompt trial

[Open the standalone tool](compare.html) locally in a browser. It includes the questions, grading keys and tokenizer. The comparison does not make network requests. It never changes model settings.

## Measured input savings

| Across 50 questions | Original | Compact | Reduction |
|---|---:|---:|---:|
| Entire visible input | 3,756 | 1,915 | 49.0% |
| Question text alone | 2,706 | 1,565 | 42.2% |
| Formatting instructions including separators | 1,050 | 350 | 66.7% |

Version 2 adds “Verify all constraints.” before the output instruction. This costs four tokens per question compared with [version 1](audit-v1.csv). The accuracy effect is unknown. This is an input audit of 50 hand-edited examples. See [audit.csv](audit.csv) for every pair. Prompt A specifies a final line with a prefix and permits explanation. The compact version asks for just the value using “Answer only.” or “Integer only.”. The question-only comparison excludes these instructions. The shorter format trades away explanations and may change correctness.

Counts use tiktoken 0.14.0 with the public o200k_base vocabulary. They exclude replies, hidden reasoning, chat framing, shared context and system instructions. The actual tokenizer and model serving a ChatGPT session may differ. The browser and Python implementations agreed on the 100 benchmark inputs. For pasted replies the browser count is an estimate, particularly for unusual Unicode.

## Targets still requiring evidence

The new prompts have no live model results. The numbers in the parent results directory are for an earlier comparison with different prompts. No specific model version was available in that signed-out trial. The earlier median of 3.489 seconds gives an illustrative 3× speed threshold of 1.163 seconds. Test against a contemporaneous baseline instead of relying on this older time.

1. Use fresh chats with the same model and settings. Time from sending to the finished reply. Use the indicated alternating order and paste full replies. Export before closing or refreshing. The tool only exports pairs with both times and replies. Record any timeout separately and flag a missing pair. Do not claim a speedup from incomplete measurements.
2. For an equal set of tasks divide the baseline median by the compact median. Compare the total visible input plus visible output tokens separately. Hidden tokens are unavailable.
3. Compare correct counts and list introduced errors. A possible proxy for “3× smarter” is at most a third as many failures on matched tasks. This proxy does not measure general intelligence. It needs a nonzero baseline error count.
4. Even 50 perfect answers cannot establish 99.99% reliability. With zero failures, the exact one-sided 95% lower bound is 0.05 raised to the power 1/n. Reaching 0.9999 requires 29,956 independent, representative successes with a fixed test size. Repeating these questions is insufficient.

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

Run `python compact/efficiency.py compact-scores.json` from the project root on a downloaded comparison. It checks input counts against the matching audit, lists mistakes fixed and introduced, and divides all visible tokens spent by the number of correct replies. If no answers were correct that ratio is undefined. Missing or timed-out attempts need a separate record and prevent a full comparison. The sample requires 50/50 correct, at most one-third as many errors with a nonzero baseline, at least 20% fewer visible tokens (50% stretch goal) and a median time ratio of at least 3. See [independent validation](VALIDATION.md) for the 99.99% target. These descriptive results do not verify reliability or hidden usage.

## Manual recording with resume

Install tiktoken 0.14.0, then run `python compact/manual.py` from the project root. The tokenizer may download its public vocabulary on first use. Submit each displayed prompt yourself in a fresh chat. Record only synthetic replies. The recorder keeps times, model labels, status and numeric scores outside the repository under trial-checkpoints, with a separate token audit for each version. Enter q at the model prompt to pause. Run the same command to resume. Stop at service limits. No response text is saved. Formatting flags detect missing baseline prefixes and extra compact lines or prefixes. Inspect other mismatches independently. Timing includes manual reaction delays.
