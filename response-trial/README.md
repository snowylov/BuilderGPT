# Response Trial

## Current experiment · Accuracy and token use

[Download the offline comparison](compact/compare.html) using **Download raw file**. Version 3 clarifies three questions and asks ChatGPT to check all constraints before returning just the answer. Across 50 questions the input count fell from 3,756 to 1,924 tokens (48.8%). Live accuracy, speed and total token savings are unverified.

The verifier checks these targets in order for the same candidate and matched trials. Both stages remain unverified.

| Target | Stage 1 | Stage 2 |
|---|---:|---:|
| Median response time relative to baseline | ≤ ½ (2× speed) | ≤ ¼ (4× speed) |
| Errors relative to a nonzero baseline | ≤ ½ | ≤ ¼ |
| Independent accuracy | ≥ 99.99% | ≥ 99.99% |
| Reduction in total tokens | ≥ 30% | ≥ 30% |

The browser measures visible text only. [Run and score a comparison](compact/README.md) · [Reliability protocol](compact/VALIDATION.md) · [Token audit](compact/audit.csv)

Run `python3 compact/monitor.py` for a [local check](compact/README.md#scheduled-checks). It works without a web request and records when it last checked for evidence. The separate decision command `python3 compact/verify.py` with private evidence exits successfully only after both stages pass. No new ChatGPT scores are included. [Current and previous goals](VERIFICATION.md) · [Evidence file format](compact/VALIDATION.md#check-all-four-goals-together)

## Earlier experiment · Different prompts and goals

**Asking ChatGPT to check constraints and give only the final line did not deliver the two 30% gains we tested.** Across 37 paired questions, the concise prompt made two fewer mistakes but took slightly longer at the median.

This standalone experiment compares two ways of asking the same questions in ChatGPT. It runs independently of BuilderGPT. No API key or installation is required for the browser tool.

## Live results

Signed-out ChatGPT web, 14 December 2026 UTC. Each row compares the same questions in fresh chats with alternating order. A specifies a final answer format. B adds “Check the constraints before answering. Give only the final line.”

| Set | Pairs | A median | B median | B time change | A correct | B correct |
|---|---:|---:|---:|---:|---:|---:|
| [Pilot](results/pilot/report.md) | 10/10 | 4.540 s | 5.096 s | 12.2% longer | 8/10 | 8/10 |
| [Follow-up](results/tasks/report.md) | 27/40 | 3.389 s | 3.493 s | 3.1% longer | 25/27 | 27/27 |
| All measured questions | 37/50 | 3.489 s | 3.563 s | 2.1% longer | 33/37 | 35/37 |

The signed-out message limit stopped the follow-up after question 27. The last 13 questions have no measurements. The combined row pools individual observations for context. It gives more weight to the easier follow-up set.

- **Time.** The combined median needed to fall to 2.442 seconds. The observed difference was 0.074 seconds in the other direction. The exploratory 95% interval for time reduction spans −27.5% to +12.2%.
- **Accuracy.** Four failures became two, a 50% relative decrease and a 5.4 percentage point increase in accuracy. With so few failures the interval for relative error reduction is very wide, from −100% to +100%. The sample cannot establish a reliable 30% error reduction or a change in intelligence.
- **Where the prompts disagreed.** B corrected A on the four-number combinations, folder swap and run-length encoding questions. A was right where B missed the discount calculation. Both missed the 11-bit string count.

[Study design](METHOD.md) · [Pilot data](results/pilot-runs.json) · [Follow-up data](results/tasks-runs.json) · [Pooled estimates](results/pooled.json)

![Pilot timings and grades](results/pilot/chart.svg)

## Run a trial

1. Download [trial.html](trial.html) using GitHub’s **Download raw file** button. Open the saved file in a browser next to ChatGPT. The HTML contains both question sets and runs offline.
2. Pick a question set and copy the displayed prompt. Start the timer as you send it in a fresh chat. Stop when the reply finishes. Paste the reply and save the run. Repeat with the next displayed prompt. Keep the device, model and time limit consistent.
3. Download the paired JSON. Only complete pairs are exported. The tool keeps scores and times in local browser storage when available. It does not save the pasted replies or contact any service.

To continue the partial follow-up, choose **Full trial** in an empty set, expand **Resume from a paired JSON file** and load [tasks-runs.json](results/tasks-runs.json). The next question is 28. Document any change of session or timing method. Start a separate replication if you want a consistent new sample.

## Reproduce the published analysis

Run these commands from the response-trial folder with Python 3.10 or later. The analysis, build and unit tests use only the standard library.

```sh
python -m unittest discover -s tests
python build.py
python report.py results/pilot-runs.json --deck pilot --out results/pilot
python report.py results/tasks-runs.json --deck tasks --out results/tasks
python pooled.py
```

For another export, replace the input path and use a new output directory. Each report includes Markdown, a chart and JSON. For an optional browser check with synthetic fixtures, install Python Playwright and Chromium, then run `python browser_check.py`. The browser check does not send any ChatGPT requests.

The ratings in the public data are observed pass/fail outcomes. The statistics can be recomputed exactly from the recorded times and scores. Fresh ChatGPT replies and network timing will vary.
