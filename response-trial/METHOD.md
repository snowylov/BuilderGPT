# Study design and limitations

## Question

Can a short prompt change cut both median completion time and the number of incorrect final answers by at least 30% on the same tasks? A 10-second median would need to fall to 7 seconds. Ten errors would need to fall to seven. No speed–accuracy tradeoff counts as meeting both targets.

## Procedure

- The live run used the signed-out ChatGPT web app in a cloud Chrome session on 2026-12-14 UTC. The exact model, routing, hidden settings and server load were unavailable. No API key was used.
- After one unrelated scheduling warm-up, the pilot used ten questions in [pilot.json](pilot.json). The follow-up used a separate set of 40 in [tasks.json](tasks.json) across eight categories. The questions and keys were fixed before measurement. Report the two sets separately because they have different difficulty mixes.
- Each task had two fresh chats, one per prompt. A went first on odd-numbered questions. B went first on even ones. Only the synthetic question and prompt instructions were given to ChatGPT. No answer key, prior answer or user data was supplied.
- A appends two newlines and the following instruction to the question.

```text
End your response with a plain text line in the format FINAL: value. No Markdown on that line.
```

- B uses the same suffix with this extra line immediately before it.

```text
Check the constraints before answering. Give only the final line.
```

- The browser operator timed from issuing Enter to seeing the **Copy response** button on each new reply. The 60-second wait limit was the same for both prompts. Measurements include UI, network, rendering and automation overhead. They exclude preparing the input, clearing chats and grading. The stopwatch in the offline tool also includes human timing error.
- The operator compared the final visible line after `FINAL:` to the expected value, trimming surrounding whitespace and preserving case. No retry for an incorrect answer. Formatting errors count as wrong. Only task ID, arm, repeat, elapsed seconds, status and pass/fail are retained. This supports recomputing statistics without publishing conversations. Grades cannot be independently reconstructed from those records alone.
- This is a test of combined instructions. It cannot separate the effect of checking constraints from the effect of brevity. A can itself return only one line. No attempt was made to measure explanation quality, knowledge breadth or general intelligence.

## Analysis

Both reductions use (A − B) / A. Compare the median of each arm over the same questions, including wrong answers. The error measure compares failure counts over equal denominators. A zero baseline failure count leaves the relative change undefined. Timeouts and request errors count as failures and preclude a positive conclusion.

The exploratory 95% percentile intervals use 5,000 paired bootstrap samples with seed 1701. Each draw resamples entire questions, with both prompts kept together. The error interval is suppressed when more than 2.5% of draws have no baseline errors. These are separate intervals for each measure. They do not capture shared session effects or future model changes.

This convenience sample contains one observation per prompt per question. Replicate on new tasks, different days and independently selected sessions before making deployment decisions. The exercise did not change ChatGPT itself.
