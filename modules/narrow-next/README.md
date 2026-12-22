# Narrow, then order up

You dig around a view until you've narrowed to a set of people, providers or events. The next step should come to you:
a few views that fit *that set* (not the whole dataset), and a small semantic layer of its own for the questions you'll
ask next. This module is the map and the rows for that step. It is data first: the narrowing becomes a key flag, the set's
context becomes profile rows, the picks come from rule rows, and the layer is a `mart:` scoped to the flag.

Status: **proposed** (map + rows + checks). The first builds are box-agent jobs ([CHALLENGE.md](CHALLENGE.md)).

## What already exists (rows/pieces.csv)

Most of it. The pieces were built for other asks and never joined up:

| Piece | Gives us | Missing for this |
|---|---|---|
| "Narrow, then explore" workbook (draft PR 102) | tall-side narrowing, key set pane with receipt, star dashboard on the keys, lift list | set never saved; same dashboard for every set |
| Key sets (spec §19, `keyset()`, `key_filter()`) | Boolean attribute filter semi-joined on the fact key, governed vs exploration | nothing turns a selection of marks into an expression |
| Key flags (Cedar Valley `flags.csv`, PR 414) | named key sets as rows | written by hand only |
| Marts as rows (draft PR 950) | `mart:` rows, planner Q1c refuses outside fields, ANDs the scope flag | written by hand only |
| `trace()` / `object_page()` (PR 950) | explains a value and any object | no flag page |
| Suite selection (`select.js`) | lasso/box select, Keep only, Group, Show rows | Keep only is a throwaway view filter |
| Suite fitting (`families.csv`, viz rows) | every view a dataset can make | doesn't rank by how a subset differs |
| HUD kit (draft PR 892) | theme layers, loadouts, HUD vocab | no hand-off moment |

## The flow (rows/steps.csv)

1. **Narrow** in any view (marks) or on the tall side (expression).
2. **Save as a key flag**: flag rows with origin `narrowing`, who, when, from which view, approval `proposed`.
3. **Profile the set** against everyone (rows/signals.csv): time span and shift, over-represented values, measure
   shift, rare fields the set has and everyone else mostly lacks, geographic clustering, pairs, hierarchy, and a
   small-number stop.
4. **Pick views** (rows/pick_rules.csv): each signal that fires proposes a view from the suite's own families with a
   why line filled with the numbers ("Non Refund is 2.7x as common in the set as overall").
5. **Hand over a layer** (rows/mart_rules.csv): a proposed `mart:` scoped to the flag, keeping fields that make the set
   different or that every question needs, dropping constants and near-empty fields, each drop with its reason.
6. **Explain**: one page per flag and mart, every number with a row id under it.

## Two takes on the hand-off (rows/takes.csv)

Per the paired-demo rule, two heavily varied UX takes, both game-HUD framed, both keeping the view visible:

- **A, loot drop**: a fanned hand of 3 to 5 live mini-view cards slides in from the right rail.
- **B, mission brief**: a half-height drawer from the top menu: objectives (signals with numbers) pinned to the view
  with flow lines, next quests (views), and a "your layer" tab of kept and dropped fields.

## Checks

`python modules/narrow-next/check.py`: every pick rule names a real signal and a real suite viz and has numbers in its
why line; every signal picks something; every step has a known-bad input and names a real piece; the two takes differ.
