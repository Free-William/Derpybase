# The whole architecture in one picture: the hourglass

**Status:** built from one kernel run, on `master`; 12 bridge tests pass and the counts were reproduced on 2026-12-02. Written by a Claude session on 2026-12-02 in a Claude Code cloud container and checked by two fresh-context reviewers; not reviewed by another model family. It reads the kernel run and Studio model behind the staging and curation page ([doc 16](16-studio-the-whole-road.md)).

The project owner asked for one big picture of the whole architecture that a regular person could follow: intake as the first funnel, the ETL fanning out, one source of truth, then the semantic layers. This is that picture, as a looping animation and an interactive page: [`semantic-layer/ux/architecture.html`](../semantic-layer/ux/architecture.html).

![The DERPYBase hourglass: funnel, burst, gate, store, fan out, bloom](images/architecture-hourglass.gif)

A 1120×630 video of the same loop: [`images/architecture-hourglass.mp4`](images/architecture-hourglass.mp4).

## The shape

Most intake, curation and ETL diagrams are a line of boxes from left to right. DERPYBase's shape is different: the stream gets narrow where everything has to agree and wide where variety is fine.

| Step | Width | What happens | Where the number comes from |
|---|---|---|---|
| **Files arrive** | wide | Three insurers send 45 files, plus the member crosswalk: 46 files, 2,204 rows, each in its own format | `pipeline.json` (kernel run) |
| **Funnel** | narrows | Every column is mapped to one of 40 dictionary keys, by name, never by position | `pipeline.json` |
| **Burst** | wide | Each row becomes about ten tall facts (2,204 rows end as 21,712 admitted facts; 9.85 per row on average), each with its file and row | `pipeline.json` |
| **Gate** | narrowest | 26 of 27 loads admitted. 13 values held for a person (10 by the kernel's gate, 3 by the adapter at staging). East Calder's eligibility file is refused whole, then re-sent after rule D-PIPE-01 | `pipeline.json` |
| **Store** | narrow | One tall table: 21,897 rows (21,712 facts plus 185 dictionary rows) | `pipeline.json` |
| **Fan out** | wide | Copies shaped for speed: tall rows by month (785 settled claim chains), a materialized member-month table (2,646 rows), payer × month totals (54 cells), a star, a held view (4 chains), and a wide view that isn't built | Studio's model in `studio.html` |
| **Bloom** | widest | Two semantic layers: Finance (23 fields) and Care (10 fields), with 5 shared fields striped in both colours. A proposed output gate checks questions before people, Power BI, Tableau and AI agents get answers | Studio's model and `app.html`'s `LAYER_IDS` |

That's two fan-outs with a pinch between them: wide on the way in, one truth in the middle, wide on the way out.

**One correction to how the request described it.** The optimized table shapes (star, wide, rollups) come *after* the single source of truth in DERPYBase, not before it: they're spin-offs generated from the store (C4, doc 12 section 3). The fan-out before the store is the burst of rows into facts. So the shape is "funnel, burst, gate, store, fan out, bloom".

## What's real and what's design

The picture shows the architecture as designed. The numbers come from two drafts, and the page draws a dashed seam where they meet:

- **Left of the seam:** one real run of the reference kernel (`kernel/derpybase_mini.py`) on the frozen stage-A inputs, made by `pipeline_bridge.py`. It doesn't fold claim chains, settle amounts or apply precedence, so it is not the flagship build.
- **Right of the seam:** Studio's prototype model. `build_store.py` computes it from the same input files, not from the store on the left. In the design every surface is generated from the store with a coverage contract (doc 12 section 3) and a planner picks one behind an output gate (doc 12 section 4); neither is built. Studio's planner today is a fixed set of rules, and it never routes to the star (the star exists in `kernel/semantic_layer.py`, on Heronwood rows).
- The Power BI and Tableau export files have been opened in Power BI Desktop 2.160 and Tableau Desktop 2026.2 and 2026.3, with every value checked matching (doc 14). The AI agent in Studio is scripted.
- Of the 38 Studio fields, 3 Care fields are not built (stays, nights, SNF days), one Finance field is exploration only and one is deprecated. The hover cards say so.
- Joints 2 to 9 of intake as generated views are designed, not built in the kernel. `HOLD-UNPARSED-DATE` is a proposed hold code.
- The dots show the flow, not one dot per fact. The 13 dots that drop into the held tray are the exception: one per held value.

Every recording carries a one-line notice saying this.

## The page

Eight steps, 36 seconds, looping. Each step has a short plain-words caption at the top and a soft light on the part of the shape it talks about. The silhouette is drawn faintly from the start and traces itself in the last step.

- **Hover** any part for a card with its numbers and the team's terms. **← →** move between steps; the step bar jumps.
- **Team words** swaps the labels for the team's vocabulary (adapter, intake, surfaces S1–S4, C3/C7/C8, output gate Q1–Q9) and shows the row counts on each surface.
- **Phones** get a vertical hourglass: files at the top, people at the bottom.
- `?t=12` opens paused at a moment; `?rec=1` hides the controls for recording.

![The last step: the outline traces itself](images/architecture-hourglass-shape.png)

## How it's built

[`architecture_bridge.py`](../semantic-layer/ux/architecture_bridge.py) reads `pipeline.json`, Studio's embedded model in `studio.html` and `LAYER_IDS` in `app.html`, and writes the counts into `architecture_app.html` to make `architecture.html`. The template types no count of its own. The picture is plain canvas drawing, positioned along one flow axis so the same code draws landscape and portrait. The particles are seeded, so the page can draw any moment exactly; that's how the GIF is recorded frame by frame (`record/record_architecture.js`, then `record/architecture_to_gif.sh`).

[`test_architecture_bridge.py`](../semantic-layer/ux/test_architecture_bridge.py) recomputes every count a second way from the two sources, checks that the template types no counts, that the held dots equal the held values, that the built page is current, and (with Playwright) that every step draws without errors in landscape and portrait.

## What the two fresh-context reviews changed

Per the project owner's independence policy, two separate sessions with no shared context reviewed the first draft: one for a layperson's clarity, one for architectural accuracy.

**Accuracy** (recomputed every count; all matched):
- The first draft implied the right half was generated from the left half's store, and the recordings carried no draft notice. Now there's a dashed seam labelled "one real run · prototype", a notice line in every recording, "draft" in the header, and the surface threads are described as design.
- Added the output gate (proposed), which doc 12 makes central and the first draft left out.
- Fixed overclaims in the hover cards: `local.sem.layer` is a list in Studio's page, not rows yet; Studio's planner has no coverage contracts; the BI exports haven't been opened; the agent is scripted; field counts now say how many are built.
- Relabelled the funnel as the adapter and the burst as intake's tall rows (unpivot, joint 1), which matches spec sections 1 and 7, and fixed team-word slips (surfaces are S1–S4, not S0–S4; the gate cites C3 too; spec 4.2 is not intake).
- Separated the held view's 4 settlement holds from the gate's 13, and said that the 54 rollup cells are counted, not a written table.

**Clarity:**
- Captions cut to 12 to 16 words each, short enough to read in the time they're on screen. Codes like D-PIPE-01 and MM/DD/YYYY became "Rule added: read East Calder dates as month/day/year" in plain words.
- The last step now says why the shape matters: narrow where it must agree, wide where it can vary. The outline is visible from the start.
- The bloom step got more time (6 s), and the first two steps less.
- Surface labels are plain phrases (by month, ready-made table, totals, still waiting) unless Team words is on; PMPM is gone from the default view; "who is who" is now "member list".
- Labels have a halo so the moving dots don't hide them, and the caption fades with the picture at the end of the loop.

## Open

- **AH-1** Should the README get this GIF near the top, as the one-picture answer to "what is DERPYBase"? (Not done: waiting on the project owner.)
- **AH-2** When surfaces are generated from the kernel's store for real, the seam can go and the right half can read the same run. Until then the two-draft split stays visible.
- **AH-3** The GIF is 4.4 MB at 960 px, 8 fps, 64 colours. A shorter cut (steps 1, 4, 5 and 8) would be under 2 MB if the README needs it lighter.

---

# How it works: the tall table

The hourglass shows the shape. The project owner asked for the missing link inside it: how everything stacks up in intake, how rows gain the tags that carry them through the journey, how that defines the single tall table, and how that table makes everything after it possible. This part tells that story three ways, on one page: [`semantic-layer/ux/tall_table.html`](../semantic-layer/ux/tall_table.html) (tabs, or `?scene=tower|bags|cards`).

All three follow the same real row: row `BBH-000001` of Bluebonnet's `bb_claims_header_2024Q1.csv`, 24 columns about claim 1761 version 1, which becomes 18 tall rows. Every row, count and value is read from one run of the reference kernel by [`tall_table_bridge.py`](../semantic-layer/ux/tall_table_bridge.py); the template types none of its own.

## 1. The tower (recommended)

![The tower: one row tips over, gains tags, lands in the tall table, and reports read one column each](images/tall-table-tower.gif)

One spreadsheet row tips over into tall rows (which claim, which word, what value), with renamed columns turning into the dictionary's words. Every file stacks up the same way into intake. Three of the hero's rows then collect their tags: at the door, *from BB · batch CLM-BB-2024Q1* and *true from 2024-01-21* (the service date); at the gate, a check against the dictionary row (dashed, because the row doesn't keep it), then *approved* and *learned 2024-04-05*. Odd values wait for a person. Then the tags fly into the columns of the one tall table, and each report lights up the one column it reads: back to a wide table (about + word + value), what did we know then (learned), approved only (approved?), trace a number home (from, then the gate's record), what each word means (the dictionary rows become the 41-page wiki). Video: [`images/tall-table-tower.mp4`](images/tall-table-tower.mp4).

## 2. Baggage tags

![Baggage tags: unpacked bags get tags at security and ride one carousel; reports read the tags](images/tall-table-bags.gif)

A file is a packed trunk. Unpacked, each fact gets its own bag, a name tag in the dictionary's words and a batch tag. Security checks every bag against the rulebook and stamps it *approved* and *learned*. Everything rides one carousel, including the rulebook's pages and the links between claims. Nobody opens a bag and no bag leaves the belt: each report reads one tag. Video: [`images/tall-table-bags.mp4`](images/tall-table-bags.mp4).

## 3. Index cards in one drawer

![Index cards: a ledger line copied onto cards, stamped at the desk, filed in one drawer, laid out four ways](images/tall-table-cards.gif)

A ledger line is copied onto cards, one fact per card, every card with the same layout. Each is checked against its rule card at the desk and stamped. They're filed in one long drawer (rule cards and link cards too), and every report is a way of laying the same cards out: a table, a timeline, one pile per word, a trail home. Video: [`images/tall-table-cards.mp4`](images/tall-table-cards.mp4).

## The numbers (all from the kernel run)

| | rows |
|---|---|
| Intake (tall rows, same shape) | 22,388: 21,463 facts, 740 links, 185 dictionary rows |
| Admitted to the tall table | 21,897 |
| Refused: East Calder's first eligibility file, re-sent and then admitted | 441 |
| Repeats of facts already known | 40 |
| Held for a person at the gate | 10 (plus 3 held by the adapter before intake) |
| The tall table by kind | claim versions 14,472 · claim lines 5,293 · members 1,207 · links 740 · dictionary 185 |
| Approval | 21,893 approved · 4 proposed (one link guessed by rule R-REBILL-LINK) |
| Claim versions known by 2025-01-10 / 2025-07-10 / 2025-10-10 | 463 / 745 / 804 |

## What's real and what's design

- Real: the hero row, its 18 tall rows and their tags, the holds, the guessed link, every count. It's the reference kernel, not the flagship build: no chain folding, settlement or precedence.
- A row's *from* tag is its batch. Tracing a value to its file row goes through the gate's outcome record, not a tag on the row.
- A blank with a declared meaning is stored as no value; the meaning lives in the dictionary row. The gate's type check is a check, not a kept tag.
- The reports are views a reader can make from the tags. No semantic layer reads this store yet (that's Studio's separate draft, on the right of the hourglass's seam).
- The little coloured lines in piles and drawers show the flow, not one per row.

## What the two fresh-context reviews changed

**Accuracy** (recomputed the counts; all matched): the source tag said the file row and is now the batch, with the trace going through the gate record; "arrived" and "received" became "learned" (the store's `learned_at`); "true from" now says it's the service date; the blank is shown as no value with the meaning in the dictionary, and checks are dashed, not kept; team piles and the Studio line are gone (no layer reads this store), replaced by one pile per dictionary word; the hand-typed views list is gone; the intake caption now shows the accounting (admitted + refused + repeats + held = intake); "claims" became "claim versions" and "sort by" became "keep only stamps up to the date"; bags stay on the belt; "nothing is guessed" is gone (a rule's guess stays proposed); hold reasons say "value not allowed" and "two answers in one batch".

**Clarity** (ranked tower, cards, bags): the tower's tags now visibly fly into the table's columns, and each report visibly pulls rows from its one column with a "uses: …" label; plain headers (about, word, value, from, true from, learned, approved?) and "claim 1761 v1" instead of ids; the tags step got more time and a shorter caption; overlaps fixed (security drawn behind the bags, card stamps moved off the values).

## Open

- **TT-1** Decided (the project owner, 2026-12-02): the tower leads. Bags and cards stay on the page as alternate tabs.
- **TT-2** Decided (the project owner, 2026-12-02): the tower replaces the hourglass as the lead "how it works" visual; the README restructure will place it. Ready-to-drop snippet:

```markdown
![How DERPYBase works: one tall table](docs/images/tall-table-tower.gif)
```
