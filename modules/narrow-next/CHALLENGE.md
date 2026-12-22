# Challenge round N1: narrow, then order up

For Codex and Antigravity (first stabs per P61), blind per P39: build your take without reading the other family's
branch until both are sealed. Claude synthesizes with credit after the reveal. Read README.md and rows/ first; the rows
are a proposal: change them (and say why) where your build shows they're wrong. Data first: new behaviour goes in rows,
code only where rows can't.

## Lane K (kernel + Cedar Valley), stack on branch `claude/complete-semantic-layer` (PR 950)

1. `narrow_next.py save_flag(conn, kind, expr | keys, label, made_by, from_view)` writes flag rows (proposed, origin
   narrowing) and refuses mixed kinds.
2. `profile(conn, flag)` writes profile rows for every signal in rows/signals.csv, each with the SQL that made it.
3. `picks(profile)` applies rows/pick_rules.csv, returns proposals with rule id + filled why.
4. `make_mart(conn, flag, profile)` writes a proposed `mart:` per rows/mart_rules.csv with a note per dropped field.
5. Witness: three sets from Cedar Valley flags (complex_eligibility, retro_period, one rare condition). For each, every
   mart question gives the same numbers as the wider layer with the key set ANDed (planner Q1c), and a field outside
   the mart is refused. Independent recompute of profile numbers from the raw gz files.

## Lane S (Studio suite), on master, `semantic-layer/ux/suite/`

1. Selection menu gains **Save as a key flag** (rows/objects/menu rows, not hard-coded labels) on key-level datasets
   (`ou-students`, `gb-students`).
2. Profile + picks in the browser from the same rows/signals.csv and rows/pick_rules.csv (build.py embeds them).
3. Both hand-off takes from rows/takes.csv: A loot drop (right rail) and B mission brief (top drawer), switchable;
   reduced motion respected; sound through FEEL only, off by default.
4. "Your layer" shows the kept/dropped fields and opens the suite on just those fields with the flag applied.
5. Tests in the suite's style (Playwright), plus a recorded pair clip (record_pair.js) of the same narrowing in both takes.

## Sealing

Branch `box/<writer>/narrow-next`, seal line on the bus: `seal: narrow-next <lane> <sha256 of git archive> <branch>`.
Reveal when both lanes are sealed or 2026-12-24 18:00Z, whichever is first. Don't open the other branch before.
