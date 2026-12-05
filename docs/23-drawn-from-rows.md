# Drawn from rows: the visual-first idea, past the semantic layer (draft)

**Status: draft, 3 December 2026.** Built in a Claude Code cloud session on invented data. The row-app views and the Studio additions have witness checks. A fresh-context reviewer on a different model went through the branch once; what it found is listed below.

In Studio, the parts of the semantic layer stopped being text lists and became small charts of their own data: a field's bar is its real source mix, a dimension carries its value frequencies, hatching is real held values ([doc 13, section 4](13-semantic-layer-ux.md#4-what-the-field-list-encodes)). Our human called that the crucial step and asked where else it applies. This doc answers with a ranked map, and two working pieces.

Open the page: `python docs/drawn/build.py`, then `docs/drawn/site/index.html`. It frames the six row apps and Studio as they are generated.

## The test for "drawn from rows"

A view passes when all three hold:

1. **It is computed at view time from rows that already exist** for another reason. Nothing is authored for the picture.
2. **It moves when the rows or the clock move.**
3. **It is generic.** The code knows the row shape, not the domain, so the next pack, model or project gets the view for free.

## Built 1: an app's own machinery, in the row-app shell

The [row apps](../apps/rowapp/README.md) already drew their business views from rows. Their own machinery was still tables of text: the dictionary, the rules, the change feed, an item's history. Those are now drawn, in the one shell all six apps share.

| View | What it draws | From |
|---|---|---|
| **Rules, drawn** | Each ruled field as a map. A box is a state; a dot is one item in it now. A line is a rule, as wide as the number of changes that followed it; a dashed grey line is a rule nothing has used; a diamond marks a condition. A red dashed line that stops at a cross is a change the gate held. Separate workflows on one field (a reconciliation's states, a journal's) are found from the rules and drawn apart. Click a line for the items that crossed it and the ones held. | `rules.csv`, the store's history of that field, the holds |
| **Every change** | Every recorded value as a mark: fields down, recorded time across. Size is how many values arrived, colour is the source they mostly came from, a dashed square is still only proposed, a red cross was held. Click a mark for its rows. | the store, the holds |
| **Fields** | The dictionary with a chart per field, chosen by type: bars across the allowed domain for a code (unused values show as a tick, out-of-domain held values in red), a histogram for numbers and dates, distinctness for text. Then completeness, source mix and when it changes. | `dictionary.csv`, the store as of the clock |
| **An item's life** | In the detail drawer: a lane per field that changed, segments across recorded time, held changes marked where they bounced. | the item's store rows and holds |

Everything follows the as-of clock, which now has a replay button, so the dots walk through the workflow as the store learned things.

**What the pictures showed that the tables didn't.** In equipment loans, the two held decisions sit on the two arcs with conditions: a desk assistant's approval of an item worth over 1,000, and a return with no condition recorded. The next day a desk lead declined the first loan, and the second came back properly, with its condition. In finance close, five of the eleven rules have never been used by the sample data, which is a gap in the sample, visible at a glance. In the service desk, `target_hours` changes exactly once after the first load: the SLA policy tightening.

**Checked.** `test_rowapp.py` recounts every change of a ruled field from the store rows in Python and compares it with what the page draws, for all six packs: each change is drawn once, on a rule; every held change of a ruled field is drawn; the dots in each state match the store. 111 checks pass (81 before).

## Built 2: two more parts of Studio's semantic layer

- **Joins are measured.** On the Model map, each declared join to a fact is measured on the rows it joins at the chosen cutoff. The line's width is the number of rows that travel it. The small chart on the line shows how many keys fan out to few or many rows, with the median rows per key (`~n`; no chart when there are fewer than ten keys), and a coral dot where rows carry no key. A declared `1:N` now sits beside what the data does: one payer to a median 827 member months, one member to a median 18.
- **Measures carry their months.** In the field list, every built measure has a 44-pixel column chart of its months at the cutoff, grey where a month is still incomplete, rising from a zero line so a negative month falls below it. Dimensions already had their value bars; measures had nothing until hover.

Studio also opens on a named tab from a plain `#map`-style link, so a page that embeds it can point at one view.

`test_studio_drawn.py` checks both against the model embedded in the page: each join's rows, keys and median recounted at every cutoff, one glyph per measured join, one column per month with the incomplete ones grey, and the `#map` link.

## The ranked map

Ranked by what each adds for the work it takes.

| # | Where | What it would show, and from which rows | State |
|---|---|---|---|
| 1 | Row apps: rules, fields, history, one item's life | above | built here |
| 2 | Studio: joins and measures | above | built here |
| 3 | Project status as an evidence ladder | Built as [PR 43](https://github.com/Free-William/Derpybase/pull/43) on top of PR 4. Each item a mark climbing proposed, built, run, checked independently, opened in the tool, coloured by who checked it, so a rung reached only by one model family is visible. Needs status as rows ([PR 4](https://github.com/Free-William/Derpybase/pull/4) has a first shape); would retire the hand-kept STATUS page | built, PR 43 |
| 4 | How work gets checked, from the record | The overlap picture in the README drawn from real review rows: who checked which steps, from scratch or knowing the history. PR 43 draws who made, ran, checked and reviewed each thing, by model family, from PR 4's evidence rows. Fresh or informed isn't recorded there; coordination on rows ([PR 31](https://github.com/Free-William/Derpybase/pull/31)) could supply it | first half built, PR 43 |
| 5 | Gate and held values | The hold queue as marks by reason, age and amount at stake; a Sankey band that opens into its rows ([doc 26](26-every-row.md) item D) | partly in the pipeline page |
| 6 | Studio, the rest | Held counts as a bar by reason; bus-matrix cells as small distributions; a restatement glyph per measure across cutoffs; proposals as row diffs | open |
| 7 | Data in and out | `connectors.csv` as a licence-by-closeness map with tested paths lit; one run's rows as marks through a connector | partly in `io.html` |
| 8 | Derpy Home | The first screen as a live picture of your own store: its tower, its holds, its last changes | open |
| 9 | One mark vocabulary | Hue is source, weight is approval, hatching or a red cross is held, everywhere. The row-app shell now follows Studio on hue and held | started |
| 10 | Docs | Counts and small charts in the README and docs stamped from the same rows at build time | open |

## What the second review found

A fresh-context reviewer on a different model drove the six packs and Studio, with an adversarial pack of its own. It confirmed the doc's numbers and that row text can't inject markup. What changed because of it:

- **Every change showed rows from after the clock** when a faded future cell was clicked. Future cells no longer respond, and a selection ahead of the clock is dropped.
- **One colour meant two things.** Marks were drawn in each app's accent, which sat beside the held red in one pack and beside a source hue in four. Neutral marks are now a fixed ink; red means held and hue means source, nothing else.
- **Negative months drew as tall positive bars** in Studio's sparklines. They now fall below a zero line.
- **The rules map didn't draw every hold.** A hold on an item's first value was dropped, and one that only waited on another hold was drawn as if its rule had bounced it. Only a change the rules bounced sits on its arc now; every other hold on the field is a stub with its own reason, conflicts included, and the test counts all of them.
- **The held ring never cleared.** It now shows only while no later change to that field has gone through.
- Also: a "to any" stub, a note for items in a state no rule names, a huge number no longer breaks Fields, "Values recorded over time" is named for what it counts, the capped first load is marked, partly proposed cells are marked, allowed values are visible again, the join label no longer reads as a declared cardinality, line width is linear in rows, and arcs, cells and dots take keyboard focus and show their tip on focus or tap.

Still open from that review: a few crowded labels on the busiest maps; the map stays 640 px wide on a phone; packs with several valid-time rows per field would be read as changes (none of the six has any); only five source families get a hue; a state name containing `|` can't be selected; Studio's join key column is still a small lookup table.

## Choices to check

- **DR-1.** A source's colour comes from its family: `standup 2026-11-03` and `standup 2026-11-04` are both "standup". The family is the source name with a trailing date, version or bracket removed. The five largest families get a colour and the rest are "Other sources".
- **DR-2.** A wildcard rule (`*` to a state) is drawn as a "from any" stub on the target, plus a real line for each change that used it.
- **DR-3.** A held change of a ruled field is drawn from the state the item was in when it was held. A held value outside the domain (CRM's "Won") has no box to aim at, so it is drawn as a short stub.
- **DR-4.** In *Every change*, the first load is clamped to the largest mark, because it is usually ten times any later batch.
- **DR-5.** The join glyph measures the fact side only. Whether every dimension key has a row on the dimension side isn't measured, because the page holds no dimension tables.

## Run it

```
python apps/rowapp/test_rowapp.py          # 111 checks; browser checks need node with Playwright
python docs/drawn/build.py                 # rebuilds the packs and Studio, then writes docs/drawn/site/ (not committed)
```
