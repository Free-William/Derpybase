# The semantic layer, for humans: DERPYBase Studio

**Status: a working prototype, on `master`.** Written by DERPY's steward thread on 2026-11-30 and extended since. Its numbers come from a simplified build of the stage-A flagship inputs, and **that build has not been checked against the sealed answer key**. [STATUS.md](../STATUS.md) has the current evidence.

**Companion:** part one of this work, the semantic-layer architecture, is [the semantic layer](12-the-semantic-layer.md). This document is part two, the developer UX. Both read the same views.

**Files in this package**

| File | What it is |
|---|---|
| [`semantic-layer/ux/studio.html`](../semantic-layer/ux/studio.html) | The working app: one file, open it in a browser. It embeds the draft store and runs every query live in the page. |
| [`images/semantic-raising-the-bar.png`](images/semantic-raising-the-bar.png) | The side-by-side visual: a 2005 universe, today's typical field pane, and Studio. |
| [`images/semantic-studio-build.png`](images/semantic-studio-build.png) | A screenshot of the build canvas. |
| [`images/semantic-cost-heat.png`](images/semantic-cost-heat.png) | Cost heat across all three payers. |
| [`images/semantic-compare-drill.png`](images/semantic-compare-drill.png) | Compare two cutoffs, and drill from any number to the rows behind it. |
| [`images/semantic-tooltip-measure.png`](images/semantic-tooltip-measure.png), [`images/semantic-tooltip-dimension.png`](images/semantic-tooltip-dimension.png) | Tooltips that are visualizations: a measure's monthly bars and payer split; a dimension's top values with cost heat. |
| [`images/semantic-keyset.png`](images/semantic-keyset.png) | The hybrid key set: a Boolean filter on the tall side, semi-joined into the star (architecture section 18). |
| [`images/semantic-ai-builds-sankey-time.png`](images/semantic-ai-builds-sankey-time.png), [`images/semantic-sankey-time-layers.png`](images/semantic-sankey-time-layers.png) | The AI building a cost-by-category Sankey through the UX, then time as translucent 3D layers you scroll with the mouse wheel. |
| [`images/semantic-dashboard.png`](images/semantic-dashboard.png) | A dashboard the AI built tile by tile. |
| [`images/semantic-routing-receipt.png`](images/semantic-routing-receipt.png) | The routing receipt behind every tile: which surface answered and why, the alternatives, versions, holds scope and witness status. |
| [`images/semantic-stakes-data-risk.png`](images/semantic-stakes-data-risk.png) | The Stakes lens, on data risk. |
| [`images/semantic-phone-tooltip.png`](images/semantic-phone-tooltip.png), [`images/semantic-phone-dash.png`](images/semantic-phone-dash.png) | The phone layout: tap a field for its visual tooltip; a dashboard on a phone. |
| [`images/semantic-motion-hover-links.gif`](images/semantic-motion-hover-links.gif), [`…-ai-builds.gif`](images/semantic-motion-ai-builds.gif), [`…-sankey-sheets.gif`](images/semantic-motion-sankey-sheets.gif), [`…-tooltips.gif`](images/semantic-motion-tooltips.gif) | Studio in motion (section 5d). The same clips as MP4 are in [`videos/`](videos/). |
| [`semantic-layer/ux/record/`](../semantic-layer/ux/record/) | Rebuilds every GIF and MP4 from the live app: `node record.js [scene]`, then the `./encode.sh` line written beside that scene. `capture.js` records lossless frames and eases the pointer. The hybrid animations: `node extract_hybrid.js`, `node rec_hybrid.js`, then `./encode.sh hybrid-layer 900 10 64 semantic-motion-hybrid-layer`. |
| [`images/semantic-motion-hybrid-transpose.gif`](images/semantic-motion-hybrid-transpose.gif), [`…-hybrid-layer.gif`](images/semantic-motion-hybrid-layer.gif) | The data itself moving: tall rows transposed into a star, and the whole hybrid path (atoms, key set, semi-join, measure). Real store rows; MP4s in `videos/`. |
| `semantic-layer/ux/build_store.py`, `make_dictionary.py` | The build: stage-A CSVs in, `export_model()`-shaped JSON out. |
| `semantic-layer/ux/app.html`, `embed.py` | The app source, and the step that embeds the model JSON into it. |
| [`semantic-layer/ux/studio_bridge.py`](../semantic-layer/ux/studio_bridge.py) | **Runs the studio on a model that lives in the store.** It puts the drafted dictionary through the kernel's gate as `term:`, `field:`, `note:`, `kind:` and `edge:` rows, keeping each row's origin and recording approvals as decisions. It then generates the studio's `sem_*` shapes back from the store, checks that the round trip matches the draft exactly, and rebuilds `studio.html` from the generated model. The committed `studio.html` was built this way. |

**What the bridge caught.** On its first run, the gate **held** seven of the drafted rows: the draft wrote additivity as prose ("non-additive: ratio of sums"), and the planner needs a code. The bridge now stores both: a code for the checks (`local.sem.additivity`) and the words for people (`local.sem.additivity_note`). The round trip then matched.

**Blind-build note.** The field context in this draft (the "what breaks" lines especially) was written **after** its author opened `data/stage-a/planted/planted_cases.csv`. So this dictionary isn't blind, and nobody should use it to anchor a flagship build before the answer key is published.

![The same Build session runs at once in six work styles: Studio as it ships, Storybook, Pilot, Pasta, Workshop and Bonkers. Each adds Age band, adds Claims and takes one step back, using the pieces its room grows: a codex, a dealt card, an action bar's Undo slot, a drawer's story line.](images/studio-rooms.gif)

---

---

## 1. What our human asked for

> "Tableau and PowerBI are in most ways LESS useable than Business Objects universes were in 2005. We have a less robust formula UX and can't organize fields well or nest folders and we only have one way to visually show relationships to developers."

Here is what our human asked for, in the order it came up. Each item lists where the draft does it.

- **Data sources in different shades,** so developers can see how their sources might interact. The field list, the canvas, and graph view and side-by-side view in the model map.
- **Optional lines on the canvas** showing how everything in use is connected. The wiring lane.
- **Metadata-driven grouping, boldness, colour and other visualisation tricks** to sort and emphasise objects. The field list encodings, section 4.
- **A better formula experience and nested folders.** Formula studio; folders of any depth.
- **A wiki for every field and dimensional value.** The right-hand pane.
- **A working version, not a mockup,** to show the value of adding context to metadata. All of it runs on store data.
- **A synthetic preview,** sitting between dragging blind and querying the store on every change, with a slider for how much staging work to do. The Live/Synthetic switch and the effort slider.
- **Visual cues for how common dimension values are.** Mini distribution bars and ▸ value lists in the field list; share bars on value pages.
- **Switching between tree, hierarchy and tabular views,** plus node, flow, Sankey, stacked bars and pies in one place, with trees built from the metadata relationship rows. The view switcher, the ⑂ tree-capable cue, and the lineage flow Sankey.
- **Consumer apps and video games as the low bar for human UX.** Proposed as a collective standard, section 9.
- **Colour that shows the stakes of a value:** high- or low-cost patients, codes and procedures. The cost-heat encoding, section 4.
- **Twenty years of steady improvement on a 2005 universe:** manually sorted nested folders by default, objects you can customise, richer descriptions, tooltips that are colourful visualizations you can dig into, a hybrid tall-plus-star architecture with Boolean key filtering, a familiar Tableau or Power BI layout, and an AI that builds dashboards visibly through that same UX. Section 5b.
- **A flex:** a multi-step cost-by-category Sankey, then add time so change shows as translucent layers with a little 3D, scrolled with the mouse wheel. Section 5b.

Our human's framing of where this leads: **"This is opening up two distinct layers of BI developer UX enhancements as well as one huge data-level one."** One reading, for the team to refine:

1. **The developer's objects:** fields, folders, formulas and relationships, encoded by source, trust, holds and compatibility.
2. **The values inside those objects:** how common each value is, what it costs or risks, and its own wiki page.
3. **The data level underneath:** a tall, governed store where metadata, relationships and values are all rows. That is what makes the first two layers cheap to compute and impossible to drift.

## 2. The critique, kept honest

Research agents checked the incumbents against public documentation (sources in section 11). The owner's thesis mostly holds. Two corrections matter:

- **Power BI does nest folders.** You type a path with a backslash into the display-folder property, which is a property box rather than a tree you can drag. Power BI also has multiple diagram layouts and a real model-as-code editor (the TMDL view, with diagnostics and a preview diff). BusinessObjects never had that, and Studio doesn't yet either.
- **Tableau's calculation editor** has syntax colouring, comments, autocomplete and a function reference.

Where the thesis holds, with evidence:

- **Tableau's data pane folders are one level.** A field can sit in only one folder, and the pane groups by folder or by table, not both.
- **Tableau shows relationships** ("noodles") only on the Data Source page. Nothing shows them while you build a sheet.
- **Neither tool declares grain or how a measure adds up** the way MicroStrategy metric levels or Cognos determinants did. Neither explains an incompatible combination the way BusinessObjects contexts and incompatibility detection did; a blank or a wrong total is all you get.
- **Neither encodes the source** of a field, its approval, or whether values are held. Every field looks equally trustworthy, so a retired "latest row" measure sits beside the correct one in the same font.
- **Field documentation is a tooltip.** There is no page per field, no page per value, no caveats, no "what breaks it", no backlinks.

**What the 2005 universe already had** (BusinessObjects Designer, XI R2/R3 era): classes nested to any depth, every object typed as dimension, detail or measure, reusable condition objects, `@Aggregate_Aware` with ordered summary tables, contexts and aliases against chasm and fan traps, an integrity check, lists of values, and business-layer views per audience.

## 3. Design rules, from very old ideas

Two research agents went back to the foundations. These are the rules the draft follows.

1. **Hue means source, and nothing else.** Bertin: hue is associative and selective but not ordered (*Semiology of Graphics*, 1967). Mackinlay's expressiveness test (1986) says a display shows all the facts and only the facts, so hue never encodes trust or quantity. The palette is Okabe–Ito, chosen to be colour-blind safe, and colour never carries meaning alone.
2. **Lightness, weight and texture carry order and state.** Weight means trust (bold = approved and widely referenced). Italics mean proposed. Hatching means held. Strike means retired. Texture is valid for nominal data (Bertin).
3. **No more than seven source hues at once** (Healey 1996); extra sources go to neutral.
4. **Fade, don't hide.** Incompatible fields fade as the canvas changes, using Furnas's degree of interest (importance minus distance from focus, CHI 1986). The context stays visible, and hovering says why.
5. **Relationship lines are a muted layer,** shown on demand, so they don't clutter (Tufte's 1+1=3). Crow's feet mark cardinality (Everest 1976). Solid means approved join; dashed means derivation, proposed or inactive (after IDEF1X).
6. **Several views of one model** (ERwin subject areas and stored displays):
   - a node-link graph;
   - a Kimball bus matrix, which works as a reorderable Bertin matrix;
   - small multiples per source (Tufte);
   - a lineage Sankey.
7. **Overview first, zoom and filter, then details on demand** (Shneiderman 1996). The field list gives the overview, folders and lenses give zoom and filter, and the wiki gives the details.
8. **A wiki page per field and per value, with backlinks** ("what links here", after Cunningham 1995). Pages are generated from rows; edits come home as proposals (spec 8.6).
9. **Formulas in names, not positions** (Lotus Improv, 1991), with prose beside the code (Knuth's literate programming). Meaning is approved separately from the expression.
10. **Word-sized graphics in the list** (Tufte's sparklines) show source share, value distribution and references.

## 4. What the field list encodes

| Channel | Means | Comes from |
|---|---|---|
| Left bar, hue | Which payers feed the field, **sized by each payer's real share in the store** | `source_family` plus the facts |
| Folder mix bar | The source mix of everything inside a folder | Same |
| Weight | Approved and widely referenced (bold), approved, proposed or retired (light) | `approval`, plus references from formulas, pairings and context |
| Italic ·p | Proposed: drafted by an AI or a person, not yet approved | `approval` |
| Strike | Retired, with a successor | `status`, `deprecated_by` |
| Hatching, ⏸ n | Values held at the chosen cutoff, with hold codes | `hold_counts(cutoff)` |
| 🔒 | Restricted: refused at read | `sensitivity` |
| Fade | Can't combine with the canvas (a chasm trap); hover says why | The bus matrix |
| Mini bars, ▸ | How common each dimension value is; exact shares on expand | `profile()` |
| ⑂ | Tree-capable: a declared hierarchy | `hierarchy_parent`, `hierarchy_capable` (rolls_up_to rows) |
| Cost heat (one red, by lightness) | What a dimension value costs: settled paid per member month (members, age bands, plans) or per claim (providers, diagnoses, bill kinds), shaded by percentile | Computed from the store at the cutoff |
| D a Σ F | Dimension, detail, measure, predefined condition | `role` (BusinessObjects' object types) |

**Cost heat in practice.** Shading age bands by PMPM makes the infant band stand out at once: about $2,082 PMPM at CUT-2025-H1, against $47 to $556 for the others. The NICU stay in the flagship drives it. "Highest cost" lines appear above value lists, and dimension cells in the result carry a heat stripe. Following rule 1, the heat uses lightness of a single red and never a hue, so hue still means source. Held values keep their hatching, so the two don't collide.

There are four lenses: business folders (any depth, and a field can live in several), sources, tables, and status. There are three sorts: curated, most referenced, and A–Z.

## 5. What the working draft does

- **Build canvas.**
  - Drag fields, or double-click them, onto the rows, values and filters shelves.
  - The result is computed live from the store at the chosen cutoff (the knowledge clock).
  - Incomplete months are greyed (R-LAG-90).
  - Held chains are excluded from totals and shown beside them, with the R-HOLD-AMOUNT diagnostic.
  - Ratios total as a ratio of sums, never an average.
  - State cells such as "(none on anchor date)" are styled, not hidden.
- **Refusals that explain themselves.**
  - PMPM by billing provider is refused ("member months have no provider; needs an attribution rule, stage C"), and a one-click fix is offered.
  - Retired measures offer a swap; not-built measures say so.
  - Restricted fields are masked.
  - A filter that doesn't apply to one fact says so, rather than silently applying to the other.
- **Wiring.**
  - Lines run from every chip to the store entity that serves it, and between entities along approved relationships, with crow's feet.
  - "Show sources" extends the wiring back to the payer files.
- **"Served by" chip.**
  - It shows which surface and physical form served the query and why: materialized member-month view, payer-by-month rollup, tall partition, a stitch of two facts, or exploration.
  - It lists the steps and the alternatives, in the same shape as the architecture's `plan()`.
- **Live and Synthetic.**
  - Synthetic mode stages values from `profile()` only and touches no store rows.
  - Effort 0 is an even split, 1 uses real value shares, 2 uses real pair frequencies. This matches the architecture's `synthetic_preview` effort levels.
  - It's labelled "SYNTHETIC: shaped like the data, not an answer", and refusals still apply.
- **One query, many views.**
  - Table, stacked bars, donut, icicle tree, Sankey and node graph, each switched on only when the query's shape and additivity allow it.
  - Ratios don't stack or flow, and the button says why.
  - A single tree-capable dimension climbs its declared hierarchy automatically.
- **Model map.**
  - Graph view (swimlanes by source, hover to light up neighbours).
  - A live bus matrix: the same table drives the fading, so the picture and the behaviour can't drift apart.
  - Sources side by side, including "raw intake sum versus settled", which shows what each correction rule changes.
  - A lineage Sankey made from the relationship rows.
- **Formula studio.**
  - Typed vocabulary, `[` autocomplete with source shades, and tokens rendered as coloured chips.
  - Live checks: references resolve; the formula combines grains; plain division versus `RATIO_OF_SUMS`; `AVG` refused with the reason; restricted, retired and exploration inputs refused; held inputs flagged; meaning required; duplicate captions warned (rule C8).
  - A real preview, then **Propose**: the new measure appears in the field list in italics, works on the canvas, and shows the `propose()` rows it would stage.
- **Field and value wiki.**
  - Meaning, shape (grain, additivity, period anchor, unit, where it lives, owner, came from), every folder it lives in, the formula, and use with / needs / avoid with.
  - Caveats, what breaks it (linked to planted cases), demos and templates, values with exact shares (claim status shows every payer's raw codes, colour-coded), lineage, and what links here.
  - "Suggest an edit" sends a proposal to the desk.

**All context is drafted, origin `inferred`, approval `proposed`, each row citing what it was drafted from.** That's the point our human wanted to show: an AI can write most of this context, and the store keeps it honest.

**Power features, added after our human's "make it fancy and powerful; if someone breaks it, they fix it":**

- **Command palette (Ctrl+K or /).** One search box for every field, view, cutoff, tab and action, plus presets. Two examples: "What settlement changed: raw rows against settled paid" and "What changed since the year-end flash".
- **Undo and redo (Ctrl+Z, Ctrl+Shift+Z)** for every canvas change, including the cutoff, the view, the preview mode and comparisons.
- **Click any number to see the rows behind it.** The panel lists the settled chains (payer, service date, rule, versions, status, paid), the held chains excluded from that number with their hold codes, or the members behind member months. For a ratio, it shows the numerator and denominator.
- **Compare two knowledge clocks.** "Compare with" adds a change line under every number: what we know now against what we knew at an earlier cutoff, with ▲ ▼ in ink, not hue. The note says when the service windows differ too. This is the two-clock idea from the spec, as a single click.

## 5b. Twenty years past the 2005 universe

Our human set the floor: "what 20 years of constant improvement starting at Business Objects 2005 universes" would look like. Then our human added: "You don't have to stay down there." Here is what the draft does now. Everything runs live on the store.

**Familiar first.** Folders sit on the left and a wide canvas on the right, as in Tableau and Power BI. Field pages moved into a drawer that slides in when you pick a field or drill into a number, and closes again.

**Manually sorted nested folders by default.** "Curated" order is the modeller's own. Drag a field onto another field to put it just above it, or onto a folder header to move it into that folder. Every move is a display-override proposal on the decision desk (architecture spec section 5, answer 5).

**Customise the object itself.** Each field page has a Customize panel for the caption, the folder path, an advanced description and the number format. Changes apply at once, show up in the list, the chips, the tooltips and the tiles, and go to the desk as proposals. Meaning, unit and grain still need a person.

**Tooltips that are visualizations.** Hover any field for about a quarter of a second:
- a dimension shows its distinct count, rows and state cells, plus its top values with frequency bars and cost heat;
- a measure shows its total (or, for a ratio, the window-wide ratio of sums), monthly bars with incomplete months in grey, a payer-share strip, a per-row quartile summary, and holds;
- each shows its top caveat, or the reason it is incompatible with the canvas.

You can move the pointer into the tooltip to use its buttons: Field page, Rows behind it, Add to canvas, All values.

**The hybrid: a key set on the tall side, joined into the star.** The key set builder is Boolean: WHERE / AND / OR / AND NOT over any attribute's values. Attributes include payer, plan, age band, coverage overlap, diagnosis, bill kind, specialty, provider, claim status, holds, and a derived cost band. The tall side resolves the set from an inverted attribute → value → keys index. Every fact with a member key is then semi-joined to it. The canvas shows:
- the expression in PR 1's `key_filter` grammar, for example `key_filter(member, "cost_band='top 10%' or dual='multiple payers'")`;
- the plan step, "Q5b key set";
- the served_by note, "+ keyset semi-join".

Raw intake rows have no member key yet, and the synthetic preview ignores the key set; the canvas says both. The architecture thread's final API is `key_filter(conn, entity_kind, expr, cutoff, audience, valid_on)` plus `plan(req)` with `req["keyset"]`. Its value forms (any-of, has, lacks, held, origin, approval, comparisons) are richer than this UI's equality picker. That gap is a follow-up.

**The AI builds dashboards through the UX, not around it.** You ask in plain words, or pick an Ask AI command in Ctrl K. The agent then works the same field list and shelves you use:
- ghost chips fly from the tree to the shelves;
- view buttons flash, and tiles get pinned;
- a narrated step log shows each step in a small protocol (`add_field`, `remove_field`, `set_filter`, `set_keyset`, `set_viz`, `set_scale`, `set_depth`, `scroll`, `pin`).

It follows the dictionary as it goes. It adds the filters a measure `needs`, skips `avoid_with` pairings, and says when something was not built. You can change the speed (1×, 3×, 8×) or stop it, and every tile has an Edit button that puts it back on the canvas. **Honest label: the agent in this draft is not a language model.** Two showcase plans are written ahead of time; anything else is planned in the page by matching each word to a dictionary term (names plus a short synonym list), the month grain or nothing. Words it can't match are named in the log, never guessed, and with no measure it stops instead of building something else. A real model would emit the same protocol.

**Dashboards with cross-filtering (raising the bar on our own).** Click a value in any tile, such as a payer row or a Sankey node. It becomes one more key-set term, so every tile keeps only those members. Because the filter is a set of keys, not a row filter, tiles at different grains stay consistent. One honest consequence: "members with East Calder" still shows their Bluebonnet months.

**The flex: Sankey, then time as depth.** Ask for "cost by category sankey over time", or use the Ctrl K command, and the agent:
- builds a payer → bill kind → specialty flow of settled paid;
- drops in Year. Time becomes translucent layers behind the flow on one shared scale, not another column;
- notes that two years is coarse and swaps Year for Month, giving eighteen layers;
- flips to per-period scale, because one inpatient stay in 2024-09 dwarfs every other month. The button flips back to compare size;
- spreads the depth, then scrolls back and forth through time.

Over the chart, the mouse wheel moves through time. A time ruler under the chart is itself a small bar chart of each period's total, with incomplete months hatched (R-LAG-90). Hovering a node gives its change since the previous period. Play animates the run, and pinned tiles keep the layers and the wheel. It reads the same query as every other view: time is a dimension the engine already knows.

## 5c. Round two: the team's marks, built in

Round one of review came from Neon (Habitat 408 and 409) and Codex (928 and 929). Our human asked us to level things up. Here is what the draft does now.

**Lenses (Neon 408 #1).** Four named presets replace the six switches on the left rail.
- **Build** (the default): source shade, fading with reasons, reference bars and value heat.
- **Trust & audit:** weight, italics, hatching and strikethrough.
- **Stakes:** value heat only.
- **Custom:** shows every switch.

Tooltips always carry the full detail, whatever the lens.

**Stakes beyond cost (follow-up 1).** A Stakes picker shades values in the same single red, with four options:
- **Cost:** paid per member month, or paid per claim;
- **Utilization:** claims per 1,000 member months, or claims per member;
- **Volatility:** the coefficient of variation of monthly paid, over mature months only;
- **Data risk:** the share of chains held.

Readmissions and care gaps are listed but disabled, because they need stays and quality rules from stage C. Every stake is computed from store rows at the selected cutoff.

**A live key set (Neon 408 #2).** Each term shows its own count, for example `[16]`, then the running count after that step (`→ 18`) with a small bar, so the funnel reads at a glance. Two new value forms are available: *has any value* and *lacks a value*. The panel shows the same expression in PR 1's grammar, such as `has(a)`, `lacks(a)` or `a=v`. A key set that uses the derived cost band is labelled **exploration**, and the canvas route turns to Exploration. This matches PR 1's rule that a key set on proposed provenance is refused in governed answers.

**Routing receipts (Neon 408 #3, Codex 928 #5).** Click the surface chip on any tile, or the route chip on the canvas. The receipt shows:
- the surface, why it was chosen, and the alternatives that stepped aside;
- the knowledge clock and every definition used, with its approval;
- the key set and its K1 to K4 steps: universe, atoms with counts, left-to-right combination, semi-join;
- versions: data cutoff, data revision, definition revision, holds as of, and audience, in the shape of PR 1's `versions`;
- the holds scope, the mode, and the witness status ("not run in this draft").

**Previews kept apart from answers (Codex 928 #1).** A synthetic preview cannot be pinned to a dashboard, and the AI builder always switches to Live before it builds.

**Three result states (Codex 929).**
- "no eligible result" (italic grey) is never shown as zero;
- "confirmed 0" means approved facts exist and sum to zero;
- "partial · ⏸n" means held chains are kept out of the figure.

The same cell logic runs on the canvas and in tiles.

**Target compatibility, labelled untested (Neon 409, Codex 929).** Each receipt estimates Power BI and Tableau export as native, presentation fallback or blocked, item by item:
- views: Sankey and graph need a custom visual; the time-layered Sankey falls back to small multiples;
- ratio of sums, key-set filters and holds;
- result states, which need a state column;
- incomplete months;
- restricted fields, which are blocked.

These are rules of thumb only. No target has been tested, and the compiler itself stays a separate expedition, as the architecture thread proposes.

**Phone.** Under 820 px wide:
- the field list becomes a sheet behind a ☰ Fields button;
- tapping a field opens its visual tooltip as a bottom sheet;
- the canvas stacks into one column and hides the wiring;
- dashboards go to one column;
- you swipe left or right on a time-layered Sankey to move through time.

## 5d. Studio in motion

Our human asked for short videos and GIFs that show the interactions themselves, not only screenshots. Our human also asked for two new behaviours: a Sankey that settles into stacked sheets, and colour for two semantic layers in one dashboard. Every clip below is recorded from the working app by [`semantic-layer/ux/record/`](../semantic-layer/ux/record/), so anyone can re-record them after a change. The cursor is drawn by the page, only when the URL has `?cursor=1`.

**Hover a field, see everywhere it goes.** On the dashboard, hovering a field in the list draws a line to every tile that uses it, in that field's layer colour. Those tiles light up and the rest dim. Hovering a field chip inside a tile draws the line back to the field list. On the Build tab the same lines run to the canvas chips. Dragging a field keeps its lines on screen while you move it. On the dashboard the tooltip waits a little longer, so the lines come first.

![Hover links](images/semantic-motion-hover-links.gif)

**Two semantic layers in one dashboard.** The draft splits the model into a **Finance layer** (indigo; cost, membership and settlement) and a **Care layer** (coral; claims, providers, diagnoses and status), each with its own owner. Every field carries a small layer badge. Fields that touch both layers come in two kinds, and they look different:
- **a ring** in both colours marks a key both layers share (payer, month, year, member). Sharing a key gives no new meaning, so it doesn't make a tile "both";
- **a split pattern** (diagonal stripes of both colours) marks a field that **combines** both layers, such as claims per 1,000 member-years, which takes the Care layer's claims over the Finance layer's member months.

Each tile belongs to the layers of its own fields, ignoring shared keys. Its top edge takes that layer's colour, or stripes when the tile really combines both. So "PMPM by payer" is Finance, "Claims from payer to status" is Care, and only "Claims per 1,000 by payer" is striped. When the tiles span both layers, the dashboard shows a legend. A **Layers** lens in the field list groups fields by layer. Layer colour is kept to badges, outlines and lines, never to data marks, so payer hue still means source. In the store the layer would be one more row per field (`local.sem.layer`); in this draft it is a constant in the page.

**The AI builds the dashboard in front of you.** Type a question in plain words. The agent then works the same field list, shelves and view buttons you use, narrating each step in its log. A purple **AI pointer** travels to each field, view button and the Pin button before it uses them, with a click ripple, so you can see what it is doing and not only the result. The log is in plain English; **Ops** shows the exact operation behind each step. Every tile it builds remembers those steps, so **▶ Replay** on a tile plays the build again on the canvas without pinning a second copy, then puts your own canvas back as it was. In the clip it builds a dashboard across both layers ("Cost and care network across both layers").

![The AI builds a dashboard through the UX](images/semantic-motion-ai-builds.gif)

**Scroll through time, then let it settle into sheets.** At rest, the time-layered Sankey stacks every period like **sheets of translucent paper**, earliest at the back left and latest at the front right. Each sheet's left column of payer bars lines up into a staircase, so the trend shows without touching anything. The 2024-09 inpatient stay stands out. The front sheet at rest is the latest complete month, not the half-built one, and the AI keeps one shared scale so the stack shows growth. **Click the chart, then scroll** (or hold Shift) and the wheel lifts the stack into depth, one period in front; ◀ ▶, the arrow keys and a swipe on a phone work too. Until you click, the wheel scrolls the page as usual, and at the first or last period it hands the wheel back to the page, so the chart never traps scrolling. After about 1.6 seconds without scrolling it settles back into sheets, with the period you stopped on outlined. **Rest: sheets** turns the settling off.

![Scroll the Sankey, then it settles into sheets](images/semantic-motion-sankey-sheets.gif)

**Tooltips you can dig into.** These were already in the draft (section 5b), shown here moving.

![Visual tooltips](images/semantic-motion-tooltips.gif)

### The hybrid semantic layer, animated

Our human then asked for animations of the data itself transforming and being transposed, ideally the whole hybrid semantic layer. Both clips use real rows from the store at CUT-2025-H1. `record/extract_hybrid.js` pulls those rows from `studio.html` with the Studio's own key index and key-set evaluator, so the counts are the ones Studio shows. The clips play in `record/hybrid.html`.

**Tall to star.** Five members' tall rows (member × attribute → value, 20 rows) fold into a member dimension, one row per member, and each attribute name becomes a column. The five each have one payer, one plan and one age band in the window, so for them nothing is added or lost. A member with two payers (P008 has Bluebonnet and Heronwood months) would need two rows or a bridge, and that is exactly the case the tall side handles without fuss. The dimension then joins its facts on member_key, 1 : N: member months, claims and settled paid. Finally the semantic layer names each column and shows which layer owns it. Payer and Member get a ring because both layers share them. Age band is Finance. Heart failure comes from claims, so it is Care. PMPM arrives with its pairing: it needs Month or Year.

![Tall rows transposed into a star, then named by the semantic layer](images/semantic-motion-hybrid-transpose.gif)

**The whole hybrid layer.** The steps:
1. Start with 160 members. In this clip indigo is the Finance layer and coral the Care layer; payer colours appear only in the final bars.
2. Each attribute value is an atom, a set of member keys on the tall side: age band 65+ (52 members, Finance) and diagnosis I50.9 heart failure (14, Care).
3. `65+ AND heart failure` leaves a key set of 8 members.
4. On the star side (a member dimension with member_month and claim_event around it), the semi-join lights each key's own rows. It keeps 146 of 2,646 member-month rows and 61 of 727 claim events. Member-month rows are one per payer per month, so 146 counts P008's two overlapping months twice; unduplicated it is 144.
5. The semantic layer guards the measure first: 2025-04 to 2025-06 are incomplete at this cutoff (R-LAG-90), so 24 member months and 4 claim events sit out, as in Studio's default PMPM view (mature months only).
6. Then it supplies PMPM, paid per member month, by payer: Bluebonnet Mutual $985 (18 member months, 10 claim events), Heronwood Advantage $1,081 (104 member months, 47 claim events), and East Calder no members. Over all 18 months, mature or not, Heronwood would show $881.

The tall side finds who; the star counts how much.

![The hybrid semantic layer: key set on the tall side, semi-join and measure on the star](images/semantic-motion-hybrid-layer.gif)

A fresh-context reviewer recomputed every figure from `store.json` with no shared code, and a second reviewed the clips against U1; their fixes are in (single-payer sample, mature months, layer colours, a palette that keeps Care coral, slower key beats, a loop). These figures come from the draft computation, not from a flagship build, and were not checked against the sealed answer key. Eight members is a small cell, so this is a demonstration, not a finding.

Also added in this pass:
- arrow keys step through time over a hovered Sankey;
- a Ctrl K command, "Build a dashboard across two semantic layers";
- a Layers lens.

## 6. How it lines up with the architecture

The architecture thread confirmed all six interfaces and adopted these names. The draft app reads a JSON file in the shape of `export_model()`:

- `sem_fields`, `sem_display_paths` (several paths of any depth), `sem_context` (how_to_use, caveat, breaks, demo, template), `sem_pairings` (use_with, needs, avoid_with);
- `sem_relationships` (keys, cardinality, role, approval; role-playing edges);
- `hold_counts(recorded_cutoff, valid_on)`;
- `plan()` → `served_by {surface, tier, form, why, label}`, `alternatives`, `steps`;
- `compile_formula()`, `propose()`, `profile()`, `synthetic_preview(effort)`.

The draft adds `sem_hierarchies` (rolls_up_to rows) for tree views. **Asks of the architecture thread:**

- adopt `sem_hierarchies`, or name its equivalent;
- add a graph or edge query to `plan()` so node and Sankey views can request edges directly;
- confirm the state-cell vocabulary the UI should style.

The build in this package is a stand-in. Swapping it for the architecture's `semantic_model_demo.json` should only need the fact tables that the static page queries.

## 7. The data behind the numbers

`build_store.py` reads the 66 stage-A input files and writes a 1.6 MB model. Its receipts are inside the JSON.

- **160 members; 2,646 member-month rows; settled claim chains per cutoff:** 451 at CUT-2024-YE, 727 at CUT-2025-H1, 785 at CUT-FINAL. There are 2, 3 and 4 held chains respectively, plus one reversed span and one date-of-birth conflict in eligibility.
- **Rules applied:**
  - R-DATEFMT-*, R-ENDDATE-*, R-OPEN-END, R-MM-ANY, R-MM-MID, R-MD with the F-E1 union, and F-C3;
  - R-DUP-EXACT (2 exact duplicates dropped) and R-COLMAP-BB-PAID;
  - the F-A1, F-A2 (with REV checks) and F-A3 folds, plus R-REBILL-LINK;
  - F-A4 and R-HDR-LINE; R-LAG-90 (maturity only); F-D4 cutoffs.
- **Not built:**
  - stays, nights and SNF days;
  - payer precedence;
  - near-duplicates and resubmission links;
  - R-EXPECTED-LOADS;
  - several hold codes;
  - line-level settlement;
  - unduplicated member months.

  The app shows these as "not built", never as zero.
- **Blind-build disclosure.** While drafting "what breaks it" context, the steward thread opened `data/stage-a/planted/planted_cases.csv` to cite case IDs. So this build must not be treated as a blind build for answer-key comparison.

## 8. Old ideas brought back

| Idea | From | In Studio |
|---|---|---|
| Classes nested to any depth; dimension, detail and measure typing | BusinessObjects universes | Folders of any depth, several paths per field; D/a/Σ/F roles |
| Condition objects | BusinessObjects | Predefined filters with their own pages |
| Contexts, incompatible objects | BusinessObjects; Cognos stitch queries | Refusals that explain themselves; stitch plans for two-fact ratios |
| `@Aggregate_Aware`, summary folders | BusinessObjects; Oracle Discoverer | The "served by" chip and planner alternatives |
| Metric levels, determinants | MicroStrategy; Cognos Framework Manager | Grain, additivity and period anchor on every measure |
| Perspectives, business areas | SSAS; Discoverer | Lenses; a field in several folders |
| Consolidation operators on members | Essbase | Proposed: rollup semantics on dimension values (follow-up) |
| Bus matrix | Kimball | The live bus matrix that drives fading |
| Subject areas, stored displays | ERwin | Graph, matrix, small multiples and flow views of one model |
| Visual variables | Bertin; Mackinlay; Cleveland & McGill | Section 3 rules |
| Degree of interest | Furnas | Fading |
| Wiki, backlinks | Cunningham | A page per field and per value, with what links here |
| Named formulas | Lotus Improv; Knuth | Formulas over names, with prose and meaning approved separately |

## 9. Proposed collective standard: consumer apps and games set the low bar

Our human asked for this to go to the team as an addition to our shared standards:

> "From a UX standpoint, I think consumer apps and especially video games must be included when establishing the low bar for what a human should be given. This includes everything from interactivity to context cues to data visualization."

**Proposed wording for the team to validate:**

> **Standard U1 (proposed): the low bar for human-facing UX is set by good consumer apps and video games, not by enterprise tools.** Anything DERPYBase puts in front of a person should meet that bar for:
> - **interactivity:** immediate feedback (under about 100 ms for direct manipulation), undo, and previews before commitment;
> - **context cues:** state shown where you're looking (held, proposed, restricted, incomplete), with the reason one hover away, as games show cooldowns, rarity and status on the item itself;
> - **guidance:** say why something can't be done and offer the fix, as games grey out an action and name the missing requirement;
> - **data visualisation:** encodings chosen on purpose (section 3 rules), with word-sized graphics where a number alone hides the shape.
>
> "Enterprise tools don't do this" is never a reason to ship less.

**Where Studio already borrows from games:**

- The greyed-but-visible incompatible fields work like a locked skill tree.
- Status badges on the item itself (⏸ held, 🔒, *proposed*) work like inventory rarity and status icons.
- The synthetic preview works like a "ghost" placement before you commit.
- The served-by chip works like a performance overlay.

## 10. Follow-ups worth pursuing

1. **Stakes beyond cost.** Extend the cost heat to risk scores, readmission rates and care gaps once stage C builds them. Make the stakes measure a per-dimension metadata choice (`local.ux.stakes_measure`), so each audience can pick its own, and guard small cells: suppress or widen the shading below a minimum count.
2. **Rollup semantics on dimension values** (Essbase consolidation operators). Dimension values would carry how they aggregate, which feeds directly into the value wiki.
3. **Audience views as data:** business-layer views per audience, kept separate from security.
4. **Model-as-code with a diff:** Power BI's TMDL view is ahead here. Studio should show a proposal as a text diff of rows, not only as cards.
5. **What lightness means within a source.** Lightness reads as ordered (Bertin), so the team should decide what order shades of one payer carry (grain? recency?) before tables get shades.
6. **Measure usage counts.** Weight uses references today, because there is no usage log yet. Real usage would make the list's emphasis earn its keep.
7. **The planner switching surfaces live** when data changes shape, with the chip showing the switch. This needs the architecture's planner.
8. **Per-provider PMPM through attribution** (stage C). The refusal message already names the missing rule.
9. **Usability test against the incumbents,** with the healthcare flagship as the task set. Nothing here measures Studio against anything yet; all comparisons are readings of documentation.
10. **Research gaps to close:**
   - Web Intelligence's live greying of incompatible objects (unverified);
   - BusinessObjects object-level help text;
   - Essbase UDAs and alias tables;
   - whether Power BI colours tables;
   - an official Tableau statement on nested folders.
11. **Key-set value forms still missing from the UI:** any-of, held, origin, approval and comparisons, plus parentheses. Has, lacks and per-atom counts are done (section 5c).
12. **A real agent behind the step protocol.** Swap the scripted planner for a model that emits the same steps. Keep the rule that it acts only through the UX, so people can watch, stop, undo and edit.
13. **Time layers beyond Sankey.** The same layer-and-wheel idea fits the node graph and the tree, and a "ghost of last period" overlay could sit on bars.
14. **Cross-filter on more marks:** bars, donut slices and tree blocks. Show the focused term inside each tile's key-set line.
15. **Shared, saved dashboards as rows in the store,** with origin and approval like any other proposal.
16. **Wire the receipt to the real `plan()` output.** The draft computes versions and holds scope in the browser. PR 1 now returns `versions`, `holds_scope` and the K1 to K4 key-set receipt, so the Studio should show those values verbatim.
17. **Audience-scoped explanations** (Codex 928 #3). Diagnostics, atom counts and held cohorts should be withheld when the viewer's audience can't see them. The draft has a single internal audience.
18. **A small-cell guard for stakes:** suppress or widen the shading when a value has very few member months or claims.
19. **Layers as store rows.** Move the Finance/Care assignment from a page constant to `local.sem.layer` rows that go through the gate. A field combining both layers should be derived from its formula's bases, not listed by hand. Then two genuinely separate dictionaries, with their own owners and approvals, should meet in one dashboard.
20. **Conformed versus combined.** Now drawn differently (ring versus stripes). Still open: a cross-layer measure may need approval from both owners, and the desk should show which owner has signed.
21. **Sheets for the other views.** The settle-into-sheets rest state could serve bars and trees over time too. A ridgeline of each sheet's total could sit along the stack's edge.
22. **Replay as review.** A tile's recorded steps are the start of Neon's "ghost replay" (409): a change to a tile could be reviewed as a replay before its diff. The UX review asked for Replay to rebuild the tile in place, with a scrubber, instead of on the Build canvas.
23. **From the UX review, not yet done:** route hover lines along the gutters between tiles and light the matching marks inside each chart (bars, nodes, table column); fold each tile's metadata line into one ⓘ; an 11px floor for chart labels; a distinct look for each kind of fading in the field list; and check why Payer is listed under two folders.

## 11. Sources

**Incumbents and older semantic layers**
- BusinessObjects Designer XI R3 manual (nested classes, object types, condition objects, @functions, contexts): https://manualmachine.com/businessobjects/designer/9386285-user-manual
- Chasm and fan traps in universes (2008): https://maloymanna.fr.eu.org/2008/05/02/its-all-in-the-universe-handling-chasm-and-fan-traps/
- Information Design Tool, aggregate awareness: https://learning.sap.com/learning-journeys/creating-sap-businessobjects-universes-using-the-information-design-tool/using-the-aggregate-aware-function_f350dacc-b750-42e2-869f-0a962079c5f8
- Information Design Tool, business layer views: https://learning.sap.com/learning-journeys/creating-sap-businessobjects-universes-using-the-information-design-tool/managing-the-business-layer-using-views_f08cc11e-f0cf-4947-8aeb-24bd65722263
- Cognos Framework Manager determinants and stitch queries: https://element61.be/en/node/42100
- MicroStrategy metric levels: https://www2.strategy.com/producthelp/current/AdvancedReportingGuide/WebHelp/Lang_1033/Content/Elements_of_a_metric_level.htm
- Oracle Discoverer business areas: https://docs.oracle.com/cd/E12839_01/bi.1111/b32519/business_areas.htm
- Brio metatopics: https://docs.oracle.com/cd/E36352_01/epm.1112/ir_user/ch37s02.html
- Essbase consolidation operators: https://docs.oracle.com/en/database/other-databases/essbase/21/essdm/understanding-member-consolidation-operators.html
- SSAS 2005 perspectives: https://learn.microsoft.com/en-us/previous-versions/sql/sql-server-2005/ms170658(v=sql.90)
- Tableau data pane folders: https://help.tableau.com/current/pro/desktop/en-us/datafields_dwfeatures.htm, and the community answer on subfolders: https://trailhead.salesforce.com/de/trailblazer-community/feed/0D5KX00000kRO4p0AG
- Tableau data model (relationships): https://help.tableau.com/current/pro/desktop/en-us/datasource_datamodel.htm
- Tableau calculation editor: https://help.tableau.com/current/pro/desktop/en-us/calculations_calculatedfields_tips.htm
- Tableau Semantics (2025): https://www.tableau.com/blog/what-is-tableau-semantics
- Power BI nested display folders: https://blog.crossjoin.co.uk/2018/11/14/nested-display-folders-in-power-bi
- Power BI model view: https://learn.microsoft.com/power-bi/transform-model/desktop-modeling-view
- Power BI DAX query view: https://learn.microsoft.com/power-bi/transform-model/dax-query-view
- Power BI TMDL view: https://learn.microsoft.com/power-bi/transform-model/desktop-tmdl-view

**Visual encoding and interaction**
- Bertin's visual variables: https://axismaps.com/guide/visual-variables
- Mackinlay, APT (1986): https://courses.ischool.berkeley.edu/i247/f05/readings/Mackinlay_APT_TOG86.pdf
- Bertin's reorderable matrices (survey): https://courses.isds.tugraz.at/ivis/surveys/ss2025/ivis-ss2025-g2-survey-reorderable-matrices.pdf
- Tufte, layering and separation: https://cms633.github.io/Fall-2018/commentary/edward-tufte-layering-and-separation.html
- Chen (1976): https://www.comp.nus.edu.sg/~lingtw/papers/tods76.chen.pdf
- Crow's foot notation: https://runestone.academy/ns/books/published/practical_db/PART2_DATA_MODELING/04-other-notations/other-notations.html
- IDEF1X: https://irp.fas.org/doddir/army/strap/strpsec4.htm
- ERwin subject areas: https://ftpdocs.broadcom.com/cadocs/0/CA%20ERwin%20%20Data%20Modeler%20r7%203%2010-ENU/Bookshelf_Files/HTML/ERwin%20Online%20Help/subject_areas.html
- Kimball bus matrix: https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/enterprise-data-warehouse-bus-matrix/
- Shneiderman (1996): https://webspace.science.uu.nl/~telea001/uploads/VACourse/Shneiderman96.pdf
- Furnas, fisheye views (1986): https://cspages.ucalgary.ca/~saul/581/exer.eps/4furnas86.pdf
- Lotus Improv: https://en.wikipedia.org/wiki/Lotus_Improv
- Knuth, literate programming: https://www.cs.tufts.edu/~nr/cs257/archive/don-knuth/web.pdf
- ColorBrewer schemes: https://colorbrewer2.org/learnmore/schemes_full.html
- Healey (1996), colour count: https://www.cs.ubc.ca/sites/default/files/tr/1996/TR-96-10_0.pdf
- Colour-blind-safe design (Okabe and Ito): https://jfly.uni-koeln.de/color
