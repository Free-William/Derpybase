# Studio, the whole road (draft)

**Status:** DRAFT, proposed, not reviewed. Built by a Claude session on 2026-11-30 in a Claude Code cloud container, not the team's sandbox. Stacked on the Studio round trip draft ([doc 14](14-studio-bi-roundtrip.md)), which is stacked on the semantic layer draft ([docs 12](12-the-semantic-layer.md) and [13](13-semantic-layer-ux.md)).

Studio set a visual bar for the semantic layer: source shading, trust as type styling, nested folders, chart tooltips, frequency and cost heat, routing receipts, held, partial and confirmed-0 cell states, trees, Sankeys, time layers and a visible builder. Our human asked for the same bar on the rest of the pipeline. This draft is that: [`semantic-layer/ux/pipeline.html`](../semantic-layer/ux/pipeline.html), six tabs over one real run of the reference kernel.

![The road, replayed from the gate's receipts](images/pipeline-replay.png)

## What it shows, and where the numbers come from

[`pipeline_bridge.py`](../semantic-layer/ux/pipeline_bridge.py) feeds the frozen stage-A inputs (claim headers, claim lines and eligibility for three payers, plus the member crosswalk) through `kernel/derpybase_mini.py`'s real `stage()` and `admit()`, in the order `load_manifest.csv` says they were learned. The page shows what the kernel recorded: 27 admission attempts (26 admitted, 1 refused), 21,900 store rows, 185 link rows and 10 holds. It doesn't fold claim chains, settle amounts or apply precedence, so it is **not the flagship build** and its counts are not answers. It never opens `data/stage-a/planted/`.

| Tab | What you see | Studio pieces it reuses |
|---|---|---|
| **The road** | Six stage cards with live counts and minis, a timeline of loads against the report cutoffs, and a replay that steps through the recorded receipts (the refused unit flashes red, then the decision that fixed it). A pitch for Studio as the semantic layer, with a comparison table. | stage cards in Studio's card style, the dark agent log, flying chips |
| **Intake** | Every input file in nested folders by payer and kind, with source shading and row bars. Per file: each source column, the dictionary key it maps to, blank rate (grey when the blank has a declared meaning, heat when it doesn't), distinct values and a frequency strip. Schema drift is flagged: Bluebonnet's lines rename `paid_amt` to `paid_amount` from 2025Q1. | folder tree, role badges, frequency cues, `heatCol`, warnings |
| **Gate** | Every attempt as a card with its outcome bar; the numbered receipt for any attempt; a Sankey of payer → kind of load → outcome; a time-layered Sankey of the claims loads; the hold queue with what would release each hold. | `vizSankey`, `vizSankey3D`, `s3dLayout`, `s3dStep`, receipt grid, held row hatching |
| **Store** | Two clocks: claim versions believed at each report cutoff against the eventual total, with immature months hatched (R-LAG-90); a runout triangle (service month × load); lineage from a source row through its converted cells, the gate receipt, the store rows (valid time per row), the links and the views that use it. A badge checks that the page's counts equal the kernel's own `believed()` at all three cutoffs. | KPI tiles, `heatCol`, entity nodes and wires, trust styling |
| **Views** | Five generated documents, each regenerated in the page with a receipt (data revision, entities read, holds in scope, digest): a coverage calendar (person × month, coloured by payer, split when two payers cover a month), a member roster, claims runout, the hold queue and the kernel's own `wiki_pages()` dictionary. Downloadable. | cell states (held, partial, no eligible result, confirmed 0), result tables, tiles |
| **Wiki** | A page per dictionary key (values, payer shares, holds, the history of its definition rows, the kernel's Markdown) and per person (members linked across payers, coverage strip, claim versions). Visual tooltips on every key. | the field page layout, the tooltip card, folder tree |

**Reuse, not copies.** `pipeline.html` is built from `pipeline_app.html` plus Studio's own stylesheet and eight of its functions, read from `app.html` at build time (`studio_function()` in the bridge). Change Studio's look and the pipeline page follows on the next build. A witness test checks that the page doesn't carry its own copy of the Sankey.

## What the real run turned up

These came from the kernel and the data, not from a script written to produce them:

1. **A real refusal.** East Calder prints dates as MM/DD/YYYY. Staged before that format was declared, its eligibility unit was refused whole: 50 reasons, no store rows, no holds, only the receipt (C7). A recorded rule (`D-PIPE-01`, quoting docs/04 and F-A6) declared the format, and the data came back as a new batch, because a retry may not change staged input.
2. **Two meanings, two keys.** Bluebonnet and East Calder send totals per claim version; Heronwood sends deltas. Under one key the gate would refuse the second meaning (C8), so the dictionary has `paid_total` and `paid_delta`, and the wiki says why they must never be added.
3. **Holds with the kernel's codes:** `sex = U` outside its domain; a line status `SUSP-RVW` and an `Approved` where the domain says `Approve`; blank aid categories (status_domains lists five kinds of blank, and this draft declares none of them); and one East Calder member whose ZIP arrives as both `01090` and `1090` in one batch, held as a conflict rather than picked.
4. **Schema drift** mid-stream in Bluebonnet's lines, handled by naming both spellings in the mapping, never by column position.
5. **One proposed link.** An East Calder rebill with no `related_icn` matched exactly one voided original under F-A3's signature, so it got a *proposed* edge (origin inferred). Nobody approved it; it stays proposed and shows in italics.

## Choices the team should check

- **PV-1** The dictionary is a draft by this session (`pipeline draft (stage-A intake)`) and is approved by a named demo policy, not a person. Should the bridge leave it proposed and route it through the decision desk instead?
- **PV-2** A malformed date or amount at intake is held by the adapter (`HOLD-MONEY-FORMAT`; for dates a proposed `HOLD-UNPARSED-DATE`, since no stage-A code covers it). The kernel refuses a wrongly typed value rather than holding it, while F-A6 says malformed money holds. None fired on stage A, but the gap is real: should the kernel gain a typed hold?
- **PV-3** Claim versions are separate entities linked by `replaces`, `adjusts`, `voids` and `rebills` edges, so the store has no supersession on this data. Is that the shape the flagship build will use?
- **PV-4** The page embeds every store row (about 2 MB). Fine for stage A; a bigger store would need the page to read a slice.
- **PV-5** Heronwood's exclusive span ends are made inclusive at intake (one day earlier). Check against the precedence decisions before reuse.

## How it relates to the other drafts

- **PR 1 and PR 2:** this branch adds a "The whole road ↗" link to Studio's header and lets `studio.html#trip` open the Power BI · Tableau tab; nothing else in their files changed. `studio.html` was patched with the same two edits rather than rebuilt, so the diff carries no new timestamps.
- **PR 4 (the project as rows):** no overlap. This branch doesn't touch STATUS.md or any generated `<!--gen:-->` span; the README gains a new section above "Try this in a minute".
- **Numbering:** docs 15 is taken twice already (Pinwheel Bench and the campaign Studio), so this is 16.

## Run it

```
cd semantic-layer/ux
python pipeline_bridge.py            # about 30 seconds; writes pipeline.json (summary) and pipeline.html
python -m unittest test_pipeline_bridge
```

Python 3.9+, standard library only. The page works offline from the file.
