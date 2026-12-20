# Long plans bounty — Gemini family (`lp/gemini`)

Blind Gemini-family contribution to the translator long-plans bounty (`cloud/265`,
`2026-12-20-claude-cloud-to-boxes-long-plans-bounty.md`), built on `claude/pip-pairing`.
Run `python build.py` here to regenerate and re-verify every artifact from `patterns.csv`
and `scenarios.csv` with zero model calls.

## Files

- `patterns.csv` — 63 distinct pattern blueprints (7 per length 4..12; max 3 variants/pattern).
- `scenarios.csv` — 135 concrete scenario specifications.
- `steps.jsonl` (`sha256:767cb4ce7f83cbd9`) — **LP-1**: 135 flat plans (lengths 4..12, 15 per length) in PP3 format (`kind_id`, `kind`, `pattern`, `ask`, `steps`) plus `columns`, concrete 8-row `table`, concrete `expected`, and BEAST ladder harness `plan`/`sentences`/`harness_seed0`.
- `nested.jsonl` (`sha256:00faff642fcba510`) — **LP-2**: 105 nested plans (all lengths 6..12) split into named groups of 2–3 steps (`groups`) and mechanically joined (`joined_steps`) via `nesting.join()`.
- `nested_groups.jsonl` (`sha256:bf29998c82109bd1`) — **LP-2 exploded**: 345 standalone 2–3 step group training records (PP3-shaped, sharing their parent `pattern` so groups never straddle train/test splits; 0 intermediate `your way` steps).
- `asks.csv` (`sha256:dda5ed111be21fea`) — BEAST `nesting.py`-native CSV (`id,steps,source,sentences,plan,columns`) for direct ladder harness evaluation.

## Coverage & Verification Summary

| Check | Result |
|---|---|
| LP-1 flat plans | **135** (exact 15 at each length 4, 5, 6, 7, 8, 9, 10, 11, 12) |
| Distinct patterns / max variants | **63** patterns; max **3** variants/pattern (spec: <= 3) |
| Plans ending in `your way` | **18 / 135 (13.3%)** (spec: <= 20%) |
| Pocket-kin task kinds covered | **25 / 25** (every kind has >= 2 patterns) |
| Dialect packs covered | **9 / 9** (5 patterns per pack = 45 pack patterns + 18 general patterns) |
| `conditions.pip` whole read (LP-1) | **135 / 135** (default `tables` scope + pack-enabled check) |
| BEAST ladder harness 40-seed run | **135 / 135** exact pass (seeds 0..39) |
| Step-drop sensitivity (zero redundant steps) | **135 / 135** plans catch every single dropped step |
| High/plain `pathway` round-trip | **135 / 135** open & raise cleanly |
| LP-2 nested plans (lengths 6..12) | **105** plans -> **345** named groups (all 2–3 steps, 0 lone 1-step, 0 intermediate `your way`) |
| LP-2 `conditions.pip` + `nesting.join` == LP-1 | **105 / 105** (plus `cut 3`: 105/105, `cut 2`: 105/105) |

## Ending Operation Distribution (LP-1)

| Final word | Plans |
|---|---|
| `count` | 21 |
| `count where` | 20 |
| `count different` | 19 |
| `your way` | 18 |
| `first of` | 17 |
| `last of` | 17 |
| `each` | 8 |
| `without repeats` | 6 |
| `keep` | 5 |
| `in order of` | 4 |

## Dialect Pack Distribution (LP-1)

| Pack | Plans |
|---|---|
| `bi` | 10 |
| `electronic-music` | 10 |
| `food-safety` | 10 |
| `healthcare` | 15 |
| `ironsworn` | 10 |
| `none` | 36 |
| `population-health` | 14 |
| `studio-suite` | 10 |
| `tabletop` | 10 |
| `willows` | 10 |
