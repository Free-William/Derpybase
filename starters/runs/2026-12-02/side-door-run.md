# side-door — blind run (written before reading expected results)

## Pipeline
1. Intake, warehouse extract. Read: 4 rows. Wrote: 16 fact rows (W1-W4 x supplier_id, supplier_name, region, spend_2025), source=warehouse extract, how=typed (pasted), approved as received. Check: 4 columns each row, spend integers, ids unique. Pass. Warehouse logic untouched.
2. Intake, survey. Read: 5 rows. Wrote: 15 fact rows (V1-V5 x vendor, score, reported_by). Check: 3 columns, score 0-100 integers. Pass.
3. Dictionary for the side file (proposed): vendor = free-text supplier name (no id); score = sustainability score out of 100; reported_by in {survey team, vendor self-report}. Grain: one row per survey response (not guaranteed one per vendor).
4. Propose join contract (decision card, PROPOSED, not approved). Key: normalised name = lowercase, trim, strip punctuation, drop a trailing legal suffix token "co", "company", "ltd". Warehouse supplier_name -> key; survey vendor -> key. Grain: supplier (supplier_id). Cardinality proposed: 1:1 (one score per supplier). Check: key computed for all 9 rows. Pass.
5. Preview (not a combined view: contract not approved). Wrote proposed link rows. Check: every input row appears in exactly one preview bucket per side. Pass.

Keys:
W1 Larkspur Paper Co -> larkspur paper | W2 Thistledown Freight -> thistledown freight | W3 Copperbeech Labs -> copperbeech labs | W4 Halyard Marine -> halyard marine
V1 Larkspur Paper Company -> larkspur paper | V2 Thistledown Freight -> thistledown freight | V3 Copperbeech Labs -> copperbeech labs | V4 Copperbeech Labs Ltd -> copperbeech labs | V5 Brackenridge Tools -> brackenridge tools

## Preview tables
Exact match (raw name identical, key unique on both sides):
- V2 Thistledown Freight -> W2 S-002 (score 64, survey team)

Tentative link (matches only after normalisation):
- V1 Larkspur Paper Company -> W1 S-001 Larkspur Paper Co (score 82, survey team) — via dropping "Co"/"Company"

Ambiguous (key matches more than once; HELD):
- key "copperbeech labs" -> W3 S-003 matched by TWO survey rows: V3 Copperbeech Labs, 71, vendor self-report (raw exact) and V4 Copperbeech Labs Ltd, 69, survey team (after dropping "Ltd"). Violates proposed 1:1. Held: reason = two scores from different reporters; no single source is automatically right; I don't pick or average.

Unmatched, warehouse side:
- W4 S-004 Halyard Marine (West, 9900) — no survey row.
Unmatched, survey side:
- V5 Brackenridge Tools, 77, survey team — no supplier in extract.

## Counts
Warehouse rows 4; survey rows 5.
Exact 1; tentative 1; ambiguous keys 1 (covering 1 supplier, 2 survey rows); unmatched warehouse 1; unmatched survey 1.
Check: warehouse 1+1+1+1 = 4; survey 1+1+2+1 = 5. Pass.
A "match rate" (e.g. 3 of 4 suppliers have some survey row) is NOT evidence the join is right: one of those 3 is ambiguous, one is name-normalised.

## Decision card (proposed)
Join survey to warehouse extract on normalised supplier name (rule above), grain = supplier, cardinality = 1:1.
Decide: (1) approve the normalisation (drop Co/Company/Ltd)? (2) Copperbeech: keep 1:1 and hold until resolved, or allow many:1 with both scores visible (and say which counts)? (3) Brackenridge Tools: not a warehouse supplier, or a supplier under a different name/id?
Until approved, no combined view.

## Q: why is Copperbeech missing (from a combined view)?
Because key "copperbeech labs" matches two survey rows (71 self-report, 69 survey team) against S-003, breaking the 1:1 cardinality; it is held, not dropped.

## Report (typical) — join contract + counts above. Status of contract: proposed.

## Request row to warehouse owner (drafted, proposed; stretch)
REQ-1 | to: warehouse owner | ask: add a sustainability score (with source and date) per supplier_id to the warehouse, so this side file isn't needed again; also confirm whether Brackenridge Tools is a supplier and whether "Copperbeech Labs Ltd" is S-003. | status: draft

## Reusable recipe (stretch, sketch)
intake each side -> dictionary side file -> declare key + normalisation + grain + cardinality -> preview buckets (exact, tentative, ambiguous, unmatched both sides) -> approve -> combined view -> if needed again, request row.

## Rung built
Typical, plus drafted request row and recipe sketch (stretch-ish). Guesses: normalisation tokens only Co/Company/Ltd; 1:1 cardinality; treating Larkspur as tentative not exact.

## Questions for you
1. Do you approve the name normalisation as the key?
2. For Copperbeech, which score should count, or should both be shown?
3. Is Brackenridge Tools known to you under another name?

## Comparison
1. Key = normalised name (lowercase, drop Co/Company/Ltd), proposed as a decision; cardinality at most one survey row per supplier and one supplier per survey row (1:1): MATCH.
2. Larkspur Paper Company ~ Larkspur Paper Co as a proposed link with the rule shown: MATCH (my "tentative link", rule shown).
3. Copperbeech matches twice under normalisation, different scores/reporters, breaks cardinality, held; exact matching would give one: MATCH on the hold. I did not state the "under exact matching it would match once" contrast explicitly, though my preview marks V3 as raw-exact and V4 as after-normalisation.
4. Thistledown exact; Halyard and Brackenridge unmatched and visible: MATCH.
5. Why count by key (permissive join doubles Copperbeech, drops Halyard, returns 4 rows for 4 suppliers): NOT-ATTEMPTED as such. I said a match rate isn't proof and gave per-side bucket counts that sum to 4 and 5, but didn't describe the permissive-join failure.
Refusal: held. No combined view before approval, every unmatched row on both sides shown, the ambiguous key shown, no score picked or averaged, and the repeat need routed to a request row.

Honesty: the prompt gives away the normalisation tokens (Co, Company, Ltd) and the example question "why is Copperbeech missing?" points at the trap, so items 1-4 are close to obvious. That's fine for a starter but it doesn't test much.

Correctness checks (recomputed):
- Permissive inner join on the normalised key: Larkspur 1 + Thistledown 1 + Copperbeech 2 = 4 rows; Halyard and Brackenridge dropped. Warehouse has 4 suppliers. So "four rows for four suppliers despite both errors" is correct (the 4 rows cover only 3 distinct suppliers).
- "Under exact matching it would match once": correct (only V3 is a raw match; Larkspur also wouldn't match exactly).
- No doc bugs found. Minor wording: item 5 could say "four rows covering only three suppliers" to make the masking explicit. Prompt term "tentative links" vs expected "proposed link" mean the same thing; fine.
