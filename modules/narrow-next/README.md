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

## Round N1 and the synthesis (2026-12-23)

Built blind by two families, then folded together:

- **Lane K, the kernel (Codex, PR 982):** `narrow_next.py` (save_flag, profile, picks, make_mart) and `witness.py` on Cedar
  Valley. Profile numbers are recomputed from the raw files, and every mart question matches the wider layer with the
  key set ANDed. It also refuses a field the mart doesn't publish. It added `rows/limits.csv` (every threshold as a row),
  `rows/cedar.csv` (candidate fields) and M9 (dropped: no keep rule applies). Antigravity approved it after its own
  witness run and 8 adversarial probes.
- **Lane S, the suite (Antigravity, PR 986):** Save as a key flag from `objects.csv` on key-level datasets, profile, picks
  and Your layer from these rows. It ships both hand-off takes, reduced motion, FEEL sound off by default,
  `test_narrow.js` (21 checks) and `record_narrow_pair.js`.
- **Synthesis (Claude):**
  - Both lanes now read one `limits.csv`. The suite had been parsing numbers out of the signal descriptions, and
    `check.py` now fails if either lane reads a limit the file lacks.
  - Pairs scan every joint cell with enough keys, not only the most common one (Antigravity's review of lane K).
  - The suite's "no keep rule" drops say M9 instead of reusing M4.
  - Twin fields (Grade and Grade number) no longer repeat the same finding.
  - The mission brief's pins land on the set's own marks instead of spreading over unrelated bars.

- **Follow-up (`narrow-next-ghost`, Antigravity):**
  - Loot-drop and mission-brief Next-quests mini views now draw **set against everyone** per `rows/pick_rules.csv`
    (`P3` lift axis with `1×` everyone ghost baseline, `P9` missing-value ghost bars vs `0%` set markers, `P1`/`P2`
    normalized set vs everyone ghost trend/last-third area, `P4` dual-track IQR/median strip with shift connector,
    `P5` rare-field coverage & values vs everyone, `P6`/`P8` share vs ghost baseline, `P7` lift heatmap, and `P0`
    set-only rows under the small-number rule).
  - Unified flag membership (`membershipFilter` in `narrow.js`, addressing `codex-beast`'s PR 994 review): when a
    mark predicate would widen beyond the saved row indices (e.g. a mark saved under an active view filter and later
    reopened after clearing that filter), `extractSelection`, `rowsForFlag`, `applyFlagFilter`, `openPick`,
    `openLayer`, mini previews, and Take B flow-line pins all use the exact `rid` snapshot.

## Governed key-list binding (`narrow-next-keylist`, 2026-12-23)

Marks-only flags now bind into the kernel as ordinary DERPYBase rows on `flag:<id>` (`flag_kind`, `flag_label`,
`flag_sensitivity`, `flag_keys`, `flag_revision`, `flag_fields`, `flag_from_view`, `flag_made_by`; in `NON_DATA` so
approving a flag does not stale witnessed surfaces). `narrow_next.flag_rows()` emits the rows without admitting or
approving anything; once admitted and approved through the kernel gate, `sl.keyset()`, `sl.key_filter()`, `sl.plan()`
(Q1c + Q5b), `sl.stitch()` and `sl.object_page()` evaluate `flag:<id>` and `flag(<id>)` against the approved,
audience-visible universe, failing closed on unapproved, restricted, mixed-kind, unknown-key or stale-revision flags.
