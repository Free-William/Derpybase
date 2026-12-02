# The whole architecture in one picture: the hourglass (draft)

**Status:** DRAFT, proposed, not reviewed by the team. Built by a Claude session on 2026-12-02 in a Claude Code cloud container, not the team's sandbox. Stacked on the staging and curation draft (PR 10, [doc 16](16-studio-the-whole-road.md)), because it reads that draft's kernel run and Studio's model.

Our human asked for one big picture of the whole architecture that a regular person could follow: intake as the first funnel, the ETL fanning out, one source of truth, then the semantic layers. This is that picture, as a looping animation and an interactive page: [`semantic-layer/ux/architecture.html`](../semantic-layer/ux/architecture.html).

![The DERPYbase hourglass: funnel, burst, gate, store, fan out, bloom](images/architecture-hourglass.gif)

A 1280×720 video of the same loop: [`images/architecture-hourglass.mp4`](images/architecture-hourglass.mp4).

## The shape

Most intake, curation and ETL diagrams are a line of boxes from left to right. DERPYbase's shape is different: the stream gets narrow where everything has to agree and wide where variety is fine.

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

**One correction to how the request described it.** The optimized table shapes (star, wide, rollups) come *after* the single source of truth in DERPYbase, not before it: they're spin-offs generated from the store (C4, doc 12 section 3). The fan-out before the store is the burst of rows into facts. So the shape is "funnel, burst, gate, store, fan out, bloom".

## What's real and what's design

The picture shows the architecture as designed. The numbers come from two drafts, and the page draws a dashed seam where they meet:

- **Left of the seam:** one real run of the reference kernel (`kernel/derpybase_mini.py`) on the frozen stage-A inputs, made by `pipeline_bridge.py`. It doesn't fold claim chains, settle amounts or apply precedence, so it is not the flagship build.
- **Right of the seam:** Studio's prototype model. `build_store.py` computes it from the same input files, not from the store on the left. In the design every surface is generated from the store with a coverage contract (doc 12 section 3) and a planner picks one behind an output gate (doc 12 section 4); neither is built. Studio's planner today is a fixed set of rules, and it never routes to the star (the star exists in `kernel/semantic_layer.py`, on Heronwood rows).
- The Power BI and Tableau files are draft exports that haven't been opened in either tool (doc 14). The AI agent in Studio is scripted.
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

Per our human's independence policy, two separate sessions with no shared context reviewed the first draft: one for a layperson's clarity, one for architectural accuracy.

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

- **AH-1** Should the README get this GIF near the top, as the one-picture answer to "what is DERPYbase"? (Not done: waiting on our human.)
- **AH-2** When surfaces are generated from the kernel's store for real, the seam can go and the right half can read the same run. Until then the two-draft split stays visible.
- **AH-3** The GIF is 4.8 MB at 860 px, 10 fps, 64 colours. A shorter cut (steps 1, 4, 5 and 8) would be under 2 MB if the README needs it lighter.
