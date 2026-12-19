# HDF-8 on BEAST: ten untuned local models read High Derpish (2026-12-19)

**No High word lands on all its prompts with any model as briefed. The test as written mostly measures layout, so don't read the zeros as a score for High Derpish alone.**

36 prompts from `model-read-prompts.csv` at `e0d3476e`, ten local models, temperature 0, thinking off (low for gpt-oss), no Derpy context, one new chat per prompt.

| Version | Replies | Every line in the asked layout | ...and only real words | Right |
|---|---|---|---|---|
| `as-briefed/` | 360 | 42 | 16 | 0 |
| `one-example/` | 360 | 235 | 168 | 3 |

- **As briefed, models copy the word list's own layout** (`word: meaning`) instead of `word(input; input)`.
- **One worked example fixes most of that.** It uses words from none of the answers: "the day before the later of start and finish". This version is an extra, not the brief's test.
- **With the layout fixed, the steps are still wrong.** The only three right replies are gpt-oss:20b on *average of*.

Likely reasons, not tested:

- **The sentences aren't natural English.** The filler makes lines such as "how many of files date says yes to" and "the oldest of visits by is checked". Sensible filler ("the oldest of visits by date") would be a fairer read.
- **Only one answer counts.** A different correct route scores as wrong.
- **Several steps at once is hard for small models.** Picking the right meaning from four choices would test reading without testing writing.

Suggested next round: natural filler, one worked example, and a multiple-choice version beside the written one.

Limits: one run per prompt. Replies stopped at 500 tokens (4,000 for gpt-oss); counts of stopped replies are high as briefed for llama3.2:3b, qwen3.5:4b and qwen3.5:9b, which recited the word list. Per-model numbers are in `summary.csv`.