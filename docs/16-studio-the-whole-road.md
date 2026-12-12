# Studio, the whole road

**Status:** built, on `master`; the page runs on one real kernel run and its 13 bridge tests pass. Written by a Claude session on 2026-11-30 in a Claude Code cloud container, each change checked by fresh-context reviewers; not reviewed by another model family. It builds on the Studio round trip ([doc 14](14-studio-bi-roundtrip.md)) and the semantic layer ([docs 12](12-the-semantic-layer.md) and [13](13-semantic-layer-ux.md)).

Studio set a visual bar for the semantic layer: source shading, trust as type styling, nested folders, chart tooltips, frequency and cost heat, routing receipts, held, partial and confirmed-0 cell states, trees, Sankeys, time layers and a visible builder. The project owner asked for the same bar on the rest of the pipeline. This draft is that: [`semantic-layer/ux/pipeline.html`](../semantic-layer/ux/pipeline.html), six tabs over one real run of the reference kernel (seven since the second draft added Curate).

![The road, replayed from the gate's receipts](images/pipeline-replay.png)

## Staging and curation, in motion (second draft, 2026-12-01)

The project owner asked for the same quality at the two ends of the middle: the **staging** step where files arrive, and the **curation** in between, where someone decides what a strange code or a blank means. Both are now tabs built from the same parts as Studio: wires in the two layer colours, Studio's AI pointer, and the time-layered Sankey that settles into sheets.

![Staging: hover a column to light its wire, then the AI proposes a mapping for a drifted column](images/pipeline-motion-staging-map.gif)

**Staging** (the tab that was "Intake"). Each loaded file opens on a mapping canvas: source columns on the left, dictionary keys on the right, one wire per mapping in the key's layer colour (Finance, Care; a dashed second colour on the keys both layers share, and the member crosswalk striped as the join between them). Each column shows the shape of its values (MM/DD/YYYY, ISO date, $ amount, code) and a frequency strip. Hover a column and its wire draws in, with what its commonest values become at intake and what the gate did with that key in that batch. On Bluebonnet's 2025Q1 claim lines, where `paid_amt` became `paid_amount`, **Watch the AI map the new column** plays a scripted demo: the pointer finds the new column, shows the evidence (the names are 67% alike by letter pairs, both columns are 100% amounts, the quartiles are close, and position is never used), then draws the wire and writes a proposed mapping row. **Drop a CSV** (or **Try a made-up payer file**, generated in the page) profiles a file in the browser and suggests a key for each column, with a confidence, from the column's name, the shape of its values and, for coded keys, how many values fit the domain. Nothing is staged and nothing leaves the page.

![Curate: the AI works the hold queue, choice by choice, and writes proposals for a person to sign](images/pipeline-motion-curate-ai.gif)

**Curate** (new). Every stage-A hold waits on a choice: add `U` to the sex domain, read East Calder's `Approved` as `Approve`, add Bluebonnet's `SUSP-RVW`, pad four-digit ZIPs, declare what a blank aid category means. Two more choices show the other direction: withdraw D-PIPE-01 (every East Calder unit is then refused) and a strict approval policy (every data row waits for a person). Each is a card with a toggle. Turn on any mix and the page re-runs all 22,203 staged values through **its own copy of the gate**, then shows what moved: tiles with deltas (units refused, values held, rows approved and proposed, person-months covered), a time-layered Sankey with one layer per choice in the order they were made, a source column → intake → dictionary → gate chain with a bar per value coloured by outcome (new domain codes light up), the hold queue with released holds struck through and the choice that released them, and a decision row per choice for a person to sign. **Watch the AI work the hold queue** is a scripted demo: the pointer reads each hold, opens its chain, flips the card that releases it and adds the proposal. It cannot record or approve anything.

![One layer per curation choice; scroll through the steps after a click, and at rest they settle into sheets](images/pipeline-motion-curate-sheets.gif)

**Why the page's gate can be trusted.** The bridge runs the real kernel once per single choice and once with all five fixes, and embeds the results. On load, the page compares its own gate with each of those runs: admitted or refused per unit, values admitted and held per unit, holds by code, approved and proposed rows. The badge says how many agree (9 of 9 on this build). A witness test also runs the page's gate in node against three mixes the page never showed the kernel. Mixes outside those runs are labelled as such.

| Choice | Kind | What the real kernel did on stage A |
|---|---|---|
| Add U to the sex domain | dictionary row | releases 1 HOLD-UNKNOWN-CODE |
| Read East Calder 'Approved' as 'Approve' | intake transform, raw kept | releases 1 HOLD-UNKNOWN-CODE |
| Add SUSP-RVW to Bluebonnet's line statuses | dictionary row | releases 1 HOLD-UNKNOWN-CODE |
| Pad four-digit ZIPs | intake transform, raw kept | releases 3 HOLD-CONFLICT (01090 and 1090 now agree) |
| Declare a blank aid category | dictionary row (blank_meaning) | releases 4 HOLD-BLANK; the spans are admitted with a declared blank |
| All five together | | 0 holds |
| Withdraw D-PIPE-01 | intake (no declared format) | refuses 7 more East Calder units |
| Strict approval policy | policy | 0 data rows approved; 21,712 proposed |

![Drop a file and get suggested mappings](images/pipeline-motion-drop-a-file.gif)

Choices for the team: **PV-6** the canvas assigns keys to the Finance and Care layers by a list in the page (money, membership and coverage to Finance; claims, lines and codes to Care); should that be rows in the dictionary, like Studio's `local.sem.layer`? **PV-7** the dropped-file suggestions use name likeness, value shape and domain fit only; is that the right floor before a planner is involved (spec 18.12 says choosing an abstraction is always available, never required)? **PV-8** the curation proposals are decision rows to copy; should the page hand them to the decision desk directly?

**What the two fresh-context reviews changed.** A UX review and a correctness review (separate sessions with no shared context; the correctness one compared the page's gate with the kernel row by row on twelve mixes) found:
- a name clash that broke the Store tab's believed() badge (fixed);
- a first-draft bug where Bluebonnet coverage spans with unparseable start dates were admitted as open-ended (now held at intake, see PV-2; store rows went from 21,900 to 21,897);
- withdrawing D-PIPE-01 also loosened Bluebonnet's date format (now East Calder only);
- a repeated source row counted twice by the page (now exported once, as the kernel stages it);
- several sentences that said more than the rows record: the blank aid category covers only empty and blank-space values, not NULL, N/A or UNK; adding U or SUSP-RVW to a domain records the code, not a meaning; the drift card's cause.

The summary counts matched the kernel on every mix the reviewer tried. On the UX side, the choice cards are now keyboard switches, canvas chips take focus, the first screen explains its baseline, and the AI run ends in a plain "proposals ready" state. Open from the UX review: a floating tooltip beside a hovered chip, and larger labels in the time-layered Sankey, which is Studio's own component and would change there first.

**Speed.** The bridge now creates an index on the kernel's store table and turns on case-sensitive LIKE before each run (every entity it writes is lower case). That takes a full run from about 40 seconds to 1.5. A witness test runs once without either change and compares every store row.

## What it shows, and where the numbers come from

[`pipeline_bridge.py`](../semantic-layer/ux/pipeline_bridge.py) feeds the frozen stage-A inputs (claim headers, claim lines and eligibility for three payers, plus the member crosswalk) through `kernel/derpybase_mini.py`'s real `stage()` and `admit()`, in the order `load_manifest.csv` says they were learned. The page shows what the kernel recorded: 27 admission attempts (26 admitted, 1 refused), 21,897 store rows, 185 link rows and 10 holds at the gate, plus 3 values held at intake (below). It doesn't fold claim chains, settle amounts or apply precedence, so it is **not the flagship build** and its counts are not answers. It never opens `data/stage-a/planted/`.

| Tab | What you see | Studio pieces it reuses |
|---|---|---|
| **The road** | Six stage cards with live counts and minis, a timeline of loads against the report cutoffs, and a replay that steps through the recorded receipts (the refused unit flashes red, then the decision that fixed it). A pitch for Studio as the semantic layer, with a comparison table. | stage cards in Studio's card style, the dark agent log, flying chips |
| **Staging** (was Intake) | Every input file in nested folders by payer and kind, with source shading and row bars. Per file: each source column, the dictionary key it maps to, blank rate (grey when the blank has a declared meaning, heat when it doesn't), distinct values and a frequency strip. Schema drift is flagged: Bluebonnet's lines rename `paid_amt` to `paid_amount` from 2025Q1. | folder tree, role badges, frequency cues, `heatCol`, warnings |
| **Gate** | Every attempt as a card with its outcome bar; the numbered receipt for any attempt; a Sankey of payer → kind of load → outcome; a time-layered Sankey of the claims loads; the hold queue with what would release each hold. | `vizSankey`, `vizSankey3D`, `s3dLayout`, `s3dStep`, receipt grid, held row hatching |
| **Store** | Two clocks: claim versions believed at each report cutoff against the eventual total, with immature months hatched (R-LAG-90); a runout triangle (service month × load); lineage from a source row through its converted cells, the gate receipt, the store rows (valid time per row), the links and the views that use it. A badge checks that the page's counts equal the kernel's own `believed()` at all three cutoffs. | KPI tiles, `heatCol`, entity nodes and wires, trust styling |
| **Views** | Five generated documents, each regenerated in the page with a receipt (data revision, entities read, holds in scope, digest): a coverage calendar (person × month, coloured by payer, split when two payers cover a month), a member roster, claims runout, the hold queue and the kernel's own `wiki_pages()` dictionary. Downloadable. | cell states (held, partial, no eligible result, confirmed 0), result tables, tiles |
| **Wiki** | A page per dictionary key (values, payer shares, holds, the history of its definition rows, the kernel's Markdown) and per person (members linked across payers, coverage strip, claim versions). Visual tooltips on every key. | the field page layout, the tooltip card, folder tree |

**Reuse, not copies.** `pipeline.html` is built from `pipeline_app.html` plus Studio's own stylesheet and eight of its functions, read from `app.html` at build time (`studio_function()` in the bridge). Change Studio's look and the pipeline page follows on the next build. A witness test checks that the page doesn't carry its own copy of the Sankey.

## What the real run turned up

These came from the kernel and the data, not from a script written to produce them:

1. **A real refusal.** East Calder prints dates as MM/DD/YYYY. Staged before that format was declared, its eligibility unit was refused whole: 99 reasons, no store rows, no holds, only the receipt (C7). A recorded rule (`D-PIPE-01`, quoting docs/04 and F-A6) declared the format, and the data came back as a new batch, because a retry may not change staged input.
2. **Two meanings, two keys.** Bluebonnet and East Calder send totals per claim version; Heronwood sends deltas. Under one key the gate would refuse the second meaning (C8), so the dictionary has `paid_total` and `paid_delta`, and the wiki says why they must never be added.
3. **Holds with the kernel's codes:** `sex = U` outside its domain; a line status `SUSP-RVW` and an `Approved` where the domain says `Approve`; blank aid categories (status_domains lists five kinds of blank, and this draft declares none of them); and one East Calder member whose ZIP arrives as both `01090` and `1090` in one batch, held as a conflict rather than picked.
4. **Schema drift** mid-stream in Bluebonnet's lines, handled by naming both spellings in the mapping, never by column position.
5. **One proposed link.** An East Calder rebill with no `related_icn` matched exactly one voided original under F-A3's signature, so it got a *proposed* edge (origin inferred). Nobody approved it; it stays proposed and shows in italics.

## Choices the team should check

- **PV-1** The dictionary is a draft by this session (`pipeline draft (stage-A intake)`) and is approved by a named demo policy, not a person. Should the bridge leave it proposed and route it through the decision desk instead?
- **PV-2** A malformed date or amount at intake is held by the adapter (`HOLD-MONEY-FORMAT`; for dates a proposed `HOLD-UNPARSED-DATE`, since no stage-A code covers it). The kernel refuses a wrongly typed value rather than holding it, while F-A6 says malformed money holds. Three fire on stage A since the second draft: Bluebonnet coverage spans whose start is not YYYY-MM-DD (`01/01/2024`, `1/1/24`, `03/04/2024`) are now held at intake instead of being admitted with an open start, as the first draft did. The gap is real: should the kernel gain a typed hold?
- **PV-3** Claim versions are separate entities linked by `replaces`, `adjusts`, `voids` and `rebills` edges, so the store has no supersession on this data. Is that the shape the flagship build will use?
- **PV-4** The page embeds every store row (about 2 MB). Fine for stage A; a bigger store would need the page to read a slice.
- **PV-5** Heronwood's exclusive span ends are made inclusive at intake (one day earlier). Check against the precedence decisions before reuse.

## How it relates to the other drafts

- **PR 1 and PR 2:** this branch adds a "The whole road ↗" link to Studio's header and lets `studio.html#trip` open the Power BI · Tableau tab; nothing else in their files changed. `studio.html` was patched with the same two edits rather than rebuilt, so the diff carries no new timestamps.
- **PR 4 (the project as rows):** no overlap. This branch doesn't touch STATUS.md or any generated `<!--gen:-->` span; the README gains a new section above "Try this in a minute".
- **Numbering:** doc 15 was taken twice when this was written (Pinwheel Bench and the campaign Studio), so this is 16. The duplicates were renumbered on 2026-12-03: the campaign Studio is now doc 25.

## Run it

```
cd semantic-layer/ux
python pipeline_bridge.py            # about 15 seconds (nine kernel runs); writes pipeline.json (summary) and pipeline.html
python -m unittest test_pipeline_bridge   # about a minute; one test runs the plain kernel, and one needs node
cd record && node record_pipeline.js && ./encode.sh staging-map 900 10 96 pipeline-motion-staging-map   # the clips (Playwright, ffmpeg); each scene's encode line is beside it in the script
```

Python 3.9+, standard library only. The page works offline from the file.
