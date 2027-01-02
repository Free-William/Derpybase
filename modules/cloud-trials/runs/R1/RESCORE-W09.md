# W09 replay of R1

2026-12-25 · profile: enthusiast-unified (DERPY) · Antigravity · CPU replay of stored replies, no model calls.

Across the 25 primary files, **1249/1378 → 1248/1378**. Only Opus Explain `e18` changed (`26/30 → 25/30`). Every other recorded `savant-explain`, `savant-tiles`, and `derpish-pip` file scores identically to `rows/results.csv`.

## Why Opus `e18` changed

`e18` (`column:fct_claim.claim_count`) sets `role=measure`, `summarize=sum`, `caption="Claim count"` (note `confidence 1.00; word table: claim->claim count->count`). Opus wrote:

> `fct_claim.claim_count is proposed as a shown measure in the Claims folder, captioned "Claim count" and summed. The measure role is only 0.70 confident, so confirm it really is a count to add up.`

Before W09 (PR 1126), `faithful.check` exempted any domain word that appeared anywhere in any row's `note` text (`re.search(r"\b%s\b" % w, notes)`), which let `"count"` pass because the caption note contained `count->count`. W09 removed that blanket note-word bypass because it allowed contradictory rewrites such as `"amount is a dimension."` whenever a note mentioned `"dimension"`.

With multi-word captions (`Claim count`) and non-predicative rationale phrases (`copy of the calendar key`, `link to the calendar key`) scoped explicitly, Haiku (`30/30`), Sonnet (`28/30`), Gemini (`23/30`), ChatGPT (`29/30`), and Codex (`29/30`) all keep their exact recorded scores. Opus `e18` uses bare single-word `"a count"` outside any caption, quoted span, identifier, or rationale cue, so the tightened check flags `value word count (rows say summarize sum)` — a known lexical scope boundary of the automatic check, analogous to C51's Codex `e26` rescore.

| Reply file (`savant-explain`) | Before (C51) | After (W09) |
|---|---:|---:|
| `chatgpt-savant-explain.jsonl` | 29/30 | 29/30 |
| `codex-savant-explain.jsonl` | 29/30 | 29/30 |
| `gemini-savant-explain.jsonl` | 23/30 | 23/30 |
| `haiku-savant-explain.jsonl` | 30/30 | 30/30 |
| `opus-savant-explain.jsonl` | 26/30 | 25/30 |
| `sonnet-savant-explain.jsonl` | 28/30 | 28/30 |

## 2027-01-02 · PR 287 replay after the Audit 3 checker changes

Replaying the same 180 saved rewrites with `python modules/determinism/template_explain.py --write` keeps 174 instead of 164. ChatGPT e07 calls the column a key and mentions its “dimension table”. The checker now distinguishes that phrase from a column role. Possessive apostrophes previously created spurious quoted claims in Gemini e13, e17, e20, e23, e27, e28, e29 and Sonnet e23, e26. Matching quote pairs clears those nine rejections. Each of these three families now keeps 30 of 30. Codex, Haiku, Opus and all default rows are unchanged. Six rewrites still fall back to templates, and all 180 served outputs pass the check. The earlier R1 score above remains a historical result.
