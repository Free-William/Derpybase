# Making High Derpish read like a person (fork tongue-butler-natural)

Will, 2026-12-21: nested butler lines read clunky ("that are whether ... equals ..."); explore thoroughly how to make
them natural. The fallback is fine (small LLMs translate it), so this only touches how High Derpish is *said*. No word
changes: the words are frozen at PR 611 f0b15816 for the 4B training set.

Input: the 952 steps the f7 writers produced (plans/, the blind freeze measurement, PR 613 runs/f7/full-a..c).

| fork | what it does | "whether" mid-line | "that are whether" | "recorded for" | "reverse of" | words per line |
|---|---|---|---|---|---|---|
| base | voices.csv butler lines filled in as they are | 437 | 335 | 117 | 46 | 14.7 |
| A | frames.csv: a test inside keep/either/both is said as a clause ("where the status is crash"); a field inside it is just its name; a yes-or-no step on its own is a question; not goes inside ("is not") | 22 | 0 | 0 | 5 | 13.1 |
| B | A, and an inner value over other calls becomes its own sentence ("Let A be ...") | 24 | 0 | 0 | 5 | 12.6 |

Example (rattle check, f7cb011):
- base: "Only those of step 2 that are whether the step 2 recorded for rattle result equals failed."
- A: "Those of step 2 where the rattle result is failed."

Clunk counts are not meaning. Next, blind: another family reads base / A / B back to English without the ask and
a judge scores meaning kept against the sealed elements (HDF-8). Fork C (a small local model smooths the A line, kept
only when its read-back matches) runs on the boxes. Everything said is rows (voices.csv + frames.csv); render.py only walks the plan.

    python3 render.py stats | show NODE ... | write   (rendered.csv: every plan in every fork)

## Result (blind re-judge after render fixes, Gemini via Antigravity, PR 820; read-back Codex BEAST, PR 804)

| fork | meaning kept of 1,200 |
|---|---|
| base (today's butler lines) | 1,105 (92.1%) |
| A clause frames | 1,061 (88.4%) |
| B A + flat sentences | 1,051 (87.6%) |

Natural wording costs 3-4 points of meaning, so the precise butler lines stay (fork choice keep-base). People who want
smoother English get it from a small LLM over the precise line, which is Will's stated fallback (2026-12-21). A and B
stay here as saved options; C (a small model smoothing A, kept only when it reads back the same) is still to run.
