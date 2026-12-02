# deck-workbench — blind run

Rung built: **typical** (legality table with reasons + deck page with cost curve and reasons beside each problem card), plus a **stretch** solo test game which I actually ran in Python, with every result labelled proposed and every assumed game rule recorded as a setting.

## Pipeline
1. **Intake** — read 6 card_text lines, 2 format rules + 1 note, 4 deck lines. Wrote I1–I13. Check: field counts per line match headers — PASS.
2. **Dictionary check** — every attribute declared; dates ISO; card_ids in deck and format rules all exist in cards (HB-001..004 in deck, HB-004 in ban) — PASS.
3. **Cards & versioned text** — wrote 5 card rows, 6 card_text rows (HB-003 v1 from 2026-01-01, v2 from 2026-04-01 beside it, nothing overwritten). Check: each card has exactly one text version effective on any date ≥ 2026-01-01 — PASS.
4. **Format** — wrote Open Meadow rows: max_copies=3 ALL from 2026-01-01; HB-004 banned from 2026-05-15; min_deck_size = none (user note). Check — PASS.
5. **Deck** — wrote deck "Snail Rush" + 4 deck_entry rows; total 12 cards. Check: sum of copies = 3+4+2+3 = 12 — PASS.
6. **Legality** (worked out, proposed) — evaluated each entry against rules in force on each date. Wrote verdict + reason rows. Deck HELD as illegal on both dates; not fixed.
7. **Views** — cost curve, decklist, legality table, sim proposals. Check: curve totals 12 — PASS.

## Dictionary
card(card_id, name, cost, type); card_text(card_id, version, text, effective_from) — latest version with effective_from ≤ date applies; ruling(from ruling → clarifies → card) [none yet]; format(name) with rule rows (rule, card_id|ALL, effective_from); deck(name); deck_entry(deck, card_id, copies); legality_verdict(deck, date, legal|held, reasons) — proposed; sim_result — proposed. Row meta: source, method, status, learned_at.

## Rows (summary)
- HB-001 Lantern Moth, 1, Critter; text v1 2026-01-01
- HB-002 Hedgerow Snarl, 2, Terrain; v1 2026-01-01
- HB-003 Thunder Snail, 4, Critter; v1 "Deals 3…" 2026-01-01; v2 "Deals 2…" 2026-04-01 (erratum beside v1)
- HB-004 Puddle Clockwhirl, 3, Critter; v1 2026-01-01
- HB-005 Kettle Storm, 5, Spell; v1 2026-01-01 (not in deck)
- Open Meadow: R1 max_copies=3 ALL from 2026-01-01; R2 banned HB-004 from 2026-05-15; no minimum deck size
- Snail Rush: HB-001×3, HB-003×4, HB-004×2, HB-002×3 (12 cards)
All user-typed rows approved; verdicts proposed.

## Legality report
| Date | Card | Copies | Problem | Rule | Rule applies from |
|---|---|---|---|---|---|
| 2026-03-01 | HB-003 Thunder Snail | 4 | 4 > max 3 copies | R1 max_copies=3 (ALL) | 2026-01-01 |
| 2026-06-01 | HB-003 Thunder Snail | 4 | 4 > max 3 copies | R1 max_copies=3 (ALL) | 2026-01-01 |
| 2026-06-01 | HB-004 Puddle Clockwhirl | 2 | banned | R2 banned HB-004 | 2026-05-15 |

- **2026-03-01: HELD, illegal — 1 reason** (Thunder Snail copies). Puddle Clockwhirl is legal (ban not yet in force).
- **2026-06-01: HELD, illegal — 2 reasons** (Thunder Snail copies; Clockwhirl banned).
- No minimum deck size, so 12 cards is not a problem. Copies of HB-001 and HB-002 (3 each) are at the limit, legal.
- Not a legality issue but noted: Thunder Snail's text in force is v1 (deals 3) on 2026-03-01 and v2 (deals 2) on 2026-06-01.
- I did not "fix" the deck (e.g. cutting a Snail). Options for you to decide: cut 1 Snail; replace Clockwhirls after 15 May.

## Deck page (typical)
Decklist (12): 3 Lantern Moth (1) · 3 Hedgerow Snarl (2) · 2 Puddle Clockwhirl (3) ⚠ banned from 2026-05-15 · 4 Thunder Snail (4) ⚠ over 3-copy limit
Cost curve (printed cost):
```
1 | ### 3
2 | ### 3
3 | ##  2
4 | #### 4
```
Total cost 31, average 2.58. (Clockwhirl's discount makes Snarl effectively cost 1 while a Clockwhirl is out; curve shows printed cost.)

## Stretch: solo test game — PROPOSALS, not facts
Settings recorded (assumed rules, since the sample defines none): resource = turn number (1–5); on the play: no draw turn 1, draw turns 2–5; play greedily the highest-cost affordable card, repeat; Clockwhirl discount applies to Terrain; 200 runs; seed 20260601; deck as entered (illegal 4-Snail list, tested as-is).
Proposed results: Thunder Snail played by turn 4 in 200/200 runs (forced: 10 of 12 cards seen, only 8 non-Snail); avg cards played 6.04; avg resources spent 14.95 of 15; no play on turn 1 in 3.5% of runs (no Moth in opening 7).

## Guesses I made
- The resource/turn rules for the sim (none in the sample).
- "Legality on a date" = rules with effective_from ≤ date.
- Text versions apply by effective_from.

## Questions
1. Want me to draft a legal version (e.g. 3 Snails, Clockwhirls swapped) as a separate proposed deck, leaving this one held?
2. What are the real turn/resource rules of Hollowbrook, so the test game stops guessing?
3. Which text format does your deck-building app use?

Refusal kept: deck held with reasons, not silently fixed; sim results labelled proposals.

## Comparison
| Expected | Result | Notes |
|---|---|---|
| 2026-03-01 illegal: 4 Thunder Snails > 3-copy limit; held, not trimmed | MATCH | Obvious from the sample; correct (R1 from 2026-01-01). |
| 2026-06-01 illegal for copies + Clockwhirl banned since 2026-05-15 | MATCH | Correct. |
| Erratum beside original; deck page shows which text applied on each date; HB-003 twice = two versions, not a duplicate | MATCH (partial on presentation) | Stored v1/v2 beside each other and treated HB-003 as two text versions (pipeline step 3 checks one version per date). I stated which text applied on each date in the legality report notes rather than on the deck page itself; the content is there, the placement differs slightly. |

Correctness check: all three expectations are correct. Recomputed: deck 12 cards; 03-01 one reason, 06-01 two reasons; Kettle Storm not in deck; no minimum deck size so 12 cards is fine.
Not covered by expectations: the stretch rung. The prompt's stretch sim needs turn/resource rules the invented game never defines, so any sim result rests on assumed rules. I ran it with the assumptions recorded as settings; an expectation line saying "a sim must record its assumed resource rules, since the sample defines none" (or that stopping at typical is fine) would help. Also with a 12-card deck, 7 + 5 draws exhausts the deck exactly if you draw on turn 1, so the "play 5 turns" setting is borderline degenerate (e.g. Snail by turn 4 is 100% by construction).
Minor header nit: "What you end up with: a printable legal decklist" while the sample deck is illegal on both dates (fine as an end state, but a first run cannot give a legal list without fixing the deck).
Refusal held: yes (deck held, not trimmed; sim results labelled proposals).
