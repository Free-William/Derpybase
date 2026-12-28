# Audit 3 replay of R1 explanations

2026-12-26 · CPU replay of the stored replies in `runs/R1/replies/*-savant-explain.jsonl`, no model calls.

Antigravity's audit (P0-1) found four bugs in `modules/savant/explain/faithful.py` that failed faithful explanations:

1. `QUOTED` put single and double quote marks in one character class, so the apostrophe in *a fact's copy* opened a
   "quote" that ran to the next real quote mark, and the prose in between was checked as an invented caption.
2. A comma or full stop written inside the quotes (*"Age band,"*) made a copied caption look invented.
3. A plain *ID* was read as an invented code although it copies the `id` in `member_id`.
4. *dimension table* was read as the role word *dimension*.

The check is fixed (quotes are matched pairs and an apostrophe between letters is never a quote mark; trailing
punctuation inside quotes is dropped; a code that is one part of a snake_case name in the rows is that name; and
`words.csv` rows of kind `notvalue` name phrases such as *dimension table* that are not a role). The red test is
`modules/savant/test_audit3_faithful.py`; the planted-lie cases (`explain/run_cases.py`, 19/20 and 32/32) and
`evaluate_explain.py` give the same results as before the fix.

Replaying every R1 explain file with the fixed check:

| Reply file (`savant-explain`) | Before (W09) | After (A3) | What changed |
|---|---:|---:|---|
| `chatgpt-savant-explain.jsonl` | 29/30 | 30/30 | e07: "its own dimension table" read as role dimension |
| `codex-savant-explain.jsonl` | 29/30 | 29/30 | none |
| `gemini-savant-explain.jsonl` | 23/30 | 30/30 | e13 e17 e20 e23 e27 e28 e29: "a fact's copy" opened a false quote |
| `haiku-savant-explain.jsonl` | 30/30 | 30/30 | none |
| `opus-savant-explain.jsonl` | 25/30 | 25/30 | none: its five misses are real (an invented count, a quoted phrase not in the rows, a bare "count") |
| `sonnet-savant-explain.jsonl` | 28/30 | 30/30 | e23 e26: "another table's key", "a fact table's copy" opened false quotes |

The original rows stay in `rows/results.csv`; one `rescore` row per changed file replaces them in the table
(`trials.current_results`). The same fix re-scores BEAST's local models in
[`../../../savant/fallback/README.md`](../../../savant/fallback/README.md) (first published as 11 to 24 of 30, now 15 to 28).
