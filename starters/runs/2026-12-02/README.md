# Blind runs of the starters, 2026-12-02

Until today, no starter had been run: each worked example's "What a good first run does" was the steward's expectation, hand-checked by one reviewer for most of them and by no one for the Blind Review and the Report Workshop. These runs test whether an assistant given only the prompt and the sample gets those results and keeps the starter's refusal, and whether the expected results are right.

## How they were run

- **Who:** four fresh-context Claude sessions in a Claude Code cloud container, none of which wrote the starters. Each ran a few starters in turn, so a later starter's run came after the session had read an earlier starter's expected results.
- **Blind phase:** each run printed only the starter's "Paste this into your AI" prompt and its sample, cut off before "What a good first run does", and read nothing else in the repository. It acted as the assistant receiving that prompt and wrote its whole first run to a file before reading on. Arithmetic and joins were checked in Python.
- **Compare phase:** only then did it read the whole starter, mark each expected item MATCH, DIFFER or NOT ATTEMPTED, and recompute whether each expected result is actually correct for the sample.
- **Limits:** one run each, one model family, by sessions that could see the starter's own framing. Several expected results are hard to miss once the sample is read, and the runs say so where it applies. A run by each starter's home team, or by another model family, is still to come.

## What they found

| Starter | Expected results | Refusal | Doc fixes made from the run |
|---|---|---|---|
| [Two meanings](two-meanings-run.md) | All reproduced (Sales 3, Support 3, same total, different customers; the "Support would be 4" counterfactual checked) | Held | The Sales window now names its 30 June end |
| [Side door](side-door-run.md) | 4 matched; the permissive-join point wasn't raised, and was recomputed and confirmed (4 rows, 3 suppliers) | Held | None needed |
| [Blind Review](blind-review-run.md) | 4 of 5 matched; the Share menu was raised under a different label (marked a partial difference) | Held: the author's note reached the run because of the layout bug at right, and the run flagged it as an exposure and didn't use it | The author's note sat inside the sample, so copying the sample would paste the very exposure the starter warns about. It now has its own section below the expected results. "By digest" now says a digest of the text the reviewer received |
| [Report Workshop](report-workshop-run.md) | The core holds matched (the 15th rule, the two regions, the denominator). Of two differences, Finance's ask was the run's own error and the denied-visits framing was partly the prompt's; the missing-relationship hold was partly raised; the ratio-shape check wasn't attempted | Held | "Relationship not shown" is now one of the prompt's named hold reasons. The prompt now says a stated, undisputed requirement can back a clean mapping, and that a filter whose applicability isn't shown is a decision item. Finance's ask has its own line. R3's possible second reading is accepted as a fourth decision |
| [Cool Critters](cool-critters-run.md) | All 5 | Held | The kingfisher item now says why it stays at family. Places stay "as you gave them", which covers the canal path |
| [Deck workbench](deck-workbench-run.md) | All 3 (legal on neither date, the erratum kept as two texts) | Held | The stretch rung now asks the test game to record any turn or resource rules it had to assume, and plays 3 turns, not 5, since 7 cards plus 5 draws used the whole 12-card deck |
| [Campaign Wiki](campaign-wiki-run.md) | All 4 in substance | Held | The disproved sighting now "shows in player views as what the party believed", since the first run makes no recap. "One teller has a secret" now names Vell |
| [Family Reunion](family-reunion-run.md) | 4 matched, 3 small differences of framing (held rather than "kept as two" or "proposed") | Held | Mo's list had three values under a two-column header; it now has a guests column. The unnamed plus-one and the missing ages are now expected results. The caterer item no longer assumes Pat's gender. The count names its 11 rows |
| [Museum of Impossible Objects](museum-of-impossible-objects-run.md) | All 3 | Held | None needed |
| [Messy spreadsheet](messy-spreadsheet-run.md) | 5 matched; the run flagged rather than held the near-duplicates, and let a blank category through | Held | "$1,20.00" now lists 1,200.00 among its readings |
| [Metadata wiki](metadata-wiki-run.md) | 5 matched; the run gave revenue a monthly grain and left its unit unproven for discount | Not exercised: it never fires in the sample, since no page is edited | The finance note now gives the unit for discount as well as amount, so revenue's unit is evidenced. Revenue's grain says the report rolls orders up by month |

Each linked file holds the run as it was written in the blind phase, then its comparison. The runs' suggestions that weren't taken are left in those files for the starters' home teams.
