# C51 replay of R1

2026-12-21 · profile: enthusiast-unified (DERPY) · Codex · CPU replay of stored replies, no model calls.

Across the 25 primary files, **1250/1378 → 1249/1378**. Only Codex Explain e26 changed. The two archived copies appear separately below and do not count toward the aggregate.

The reply describes Paid month with confidence 0.41 and its calendar link with confidence 0.97. The column note mentions 0.97 in parentheses. Only the separate relationship subject labels it as confidence. The scorer checks explicit confidence values for the packet subject (0.41 and 1.00), so it now flags “confidence of 0.97”. This is a scope limitation of the automatic check. The relationship row supports the claim.

| Reply file | Before | After |
|---|---:|---:|
| `chatgpt-derpish-pip.jsonl` | 6/9 | 6/9 |
| `chatgpt-savant-explain.jsonl` | 29/30 | 29/30 |
| `chatgpt-savant-tiles-bare.jsonl` | 81/88 | 81/88 |
| `chatgpt-savant-tiles-meanings.jsonl` | 86/88 | 86/88 |
| `codex-derpish-pip.jsonl` | 6/9 | 6/9 |
| `codex-savant-explain.jsonl` | 30/30 | 29/30 |
| `codex-savant-tiles-bare.jsonl` | 76/88 | 76/88 |
| `codex-savant-tiles-meanings.jsonl` | 79/88 | 79/88 |
| `gemini-derpish-pip.jsonl` | 6/9 | 6/9 |
| `gemini-savant-explain.jsonl` | 23/30 | 23/30 |
| `gemini-savant-tiles-bare.jsonl` | 86/88 | 86/88 |
| `gemini-savant-tiles-meanings.jsonl` | 86/88 | 86/88 |
| `haiku-derpish-pip.jsonl` | 3/9 | 3/9 |
| `haiku-savant-explain.jsonl` | 30/30 | 30/30 |
| `haiku-savant-tiles-bare.jsonl` | 83/88 | 83/88 |
| `haiku-savant-tiles-meanings-copied-from-bare.jsonl` | 83/88 | 83/88 |
| `haiku-savant-tiles-meanings.jsonl` | 85/88 | 85/88 |
| `opus-derpish-pip.jsonl` | 6/9 | 6/9 |
| `opus-savant-explain.jsonl` | 26/30 | 26/30 |
| `opus-savant-tiles-bare.jsonl` | 79/88 | 79/88 |
| `opus-savant-tiles-meanings.jsonl` | 79/88 | 79/88 |
| `savant-savant-tiles-meanings.jsonl` | 71/88 | 71/88 |
| `sonnet-derpish-pip.jsonl` | 6/9 | 6/9 |
| `sonnet-savant-explain.jsonl` | 28/30 | 28/30 |
| `sonnet-savant-tiles-bare.jsonl` | 79/88 | 79/88 |
| `sonnet-savant-tiles-meanings-copied-from-bare.jsonl` | 79/88 | 79/88 |
| `sonnet-savant-tiles-meanings.jsonl` | 81/88 | 81/88 |

## Controls and replay

- Empty objects on all 88 questions went from 13/88 to 0/88. An explicit empty tiles list still earns credit on the 13 refusals.
- Correct primary answers with a made-up second measure on all 75 answerable questions went from 88/88 to 13/88 including the unchanged refusals. All 75 inventions retain their field diagnostics.
- “Confidence of 90%” now fails on Paid amount, where 0.9 is a cue weight. “Confidence of 99%” passes.

Run `python3 modules/cloud-trials/trials.py score SUITE --agent AGENT --round R1 --mode rescore --replies FILE --out SCRATCH` in disposable checkouts of `f3f176cd` and this change. Use each file in `runs/R1/replies`, taking the agent from the first filename segment. Use `savant-tiles --level bare` or `savant-tiles --level meanings` (including both copies), `savant-explain` or `derpish-pip`. Give each file its own scratch directory. The command appends to results.csv even with --out. Compare item rows and retain only the changed summary as a rescore. All other item rows matched byte for byte.
