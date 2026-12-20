# Flows: flow charts built from nodes (`core.js`, `flow.js`, `flow.css`)

DERPYBase Studio's **Flows** tab draws where members go between care settings. A person edits one thing, the nodes, and snaps fields onto them. Each field changes what the same rows are drawn as:

| Fields on the board | Drawn as | What the new field adds |
|---|---|---|
| nodes | **Map** | where each node sits, as you placed it |
| nodes + weight | **Bubbles** | each node as big as its members, visits or paid |
| nodes + links | **Network** | who moves where, one link per kind of move |
| nodes + links + weight | **Sankey** | the links become bands as wide as the weight |
| ... + visit order | **Alluvial** | each member's 1st, 2nd, 3rd visit in its own column, so loops unroll |
| nodes + member (+ service date) | **Dots** | one dot per member at their latest claim; with a date, they move |
| nodes + a clock (+ colour, size, tiles, finale) | **Journeys** | every member a dot on their own path on a clock, coloured and sized by a field, with KPI tiles and a finale |

![The Flows tab: one set of rows becomes a map, bubbles, a Sankey, an alluvial chart and moving dots as fields are snapped on, then two nodes are merged by dragging](../../../docs/images/flows.gif)

Every view morphs into the next, so it reads as one chart. The seven mode buttons are shortcuts: each sets the smallest board that draws that view and keeps the node piece and weight you chose. `FlowCore.mode(board)` is the whole grammar, in eight lines.

## The rows underneath

The flow reads the settled claim chains Studio already has (`factRows('claim_event')` at the chosen cutoff). Nothing new is computed for it:

- A **visit** is a run of a member's consecutive claims, by service date, at one node. A **move** is the step to their next visit at a different node.
- Void claims are not visits (R-UTIL-VOID). Claims with no member key can't be followed. Both are counted and named in "How this is drawn".
- Same-day claims at two nodes run in care order (office, outpatient, ED, observation, stay, skilled nursing), never by claim number.
- **Members** counts distinct members at a node or on a move. **Visits** counts visits at a node and moves on a link. **Paid** is the settled paid of the claims in the visits at a node; a band carries the paid of the visit it reaches, so paid isn't conserved through a node, and the Sankey's caption says so.
- A Sankey node is as tall as what flows through it (the larger of in and out). Its label gives both numbers: "36 moving · 147 in all". A move back to an earlier column (a return) flows into a hollow "↺ Back to" copy of its node on the right, so every band reads left to right. Visit order unrolls them.
- The alluvial stops at the last column that still holds 3 members and 5% of them, and says how many members go further.
- A dot sits where its member was last seen. The store records claims, not where people are between them. A dot travels to its next node over the 6 days before that claim (never more than half the gap).
- 111 of the 152 members never leave their first node. "Only members who moved" leaves them out and says so.

## Journeys: the patient-journey dot flow, built from the board

The patient-journey page (`journeys/`, the README's dot flow) is the **Journeys** mode. It is the DotFlow engine (`journeys/dotflow.js`) configured by pieces on four more rails of the board, so each piece redraws and the whole thing is a recipe:

| Rail | Pieces | Meaning |
|---|---|---|
| nodes (the zones) | Care setting, Specialty group, **ER triage zones** | the places. Triage zones are `PRESETS.triage`, the 15 zones of `journeys.json`, in the same node-row shape |
| on a clock | From first contact, Calendar week | every member's own clock starts at their first contact (first claim, in claims), or everyone on real dates, so daily rhythms show |
| coloured by | Status now, Acuity (ESI), Way in, Payer, Where now | triage: status, acuity, way in, payer. Claims: payer, where they are now |
| sized by | Same size, Cost so far, Visits so far | triage: same or cost. Claims: same, paid so far, visits so far |
| showing | KPI tiles, Finale | headline numbers that follow the clock; at the end of the clock a card (calendar week: heat strips of arrivals and crowding; first contact: how each way in went; claims: visits by setting and period) |

- **Two data sources.** Triage zones read the synthetic scenario (`journeys.json`, 1,414 patients and a lead-in week), a second source with no claim rows. Care settings and specialty groups read Studio's own visits (`FlowCore.journeyItems(visits)`), so the same pieces build a journey on the claims: zones are the node rows (edit, merge or hide them and the journey remounts), a member is "not yet seen" until their first claim, and a dot sits where the member was last seen. The dashboard's slicers reach claims journeys like any other mode.
- **Pieces redraw in place.** Colour, size and clock go to the running engine (`ctl.set`), so the dots keep playing. Taking KPI tiles or the finale off, a node edit, a cutoff or a slicer mounts a fresh engine. A choice made on the engine's own side panel moves the board's piece too.
- **Refusals with fixes.** A colour or size the source lacks (acuity on claims, visits on triage): fixes offer the source's own field or the other source. Links, weights, visit order, dots and hybrids on a journeys board: the fix takes the journey off. A colour, size or tile with no clock: the fix snaps in a clock. A recipe that mixes them is refused the same way. Swapping the nodes to a source that lacks a colour takes it off and says so.
- **Prompt.** `FlowCore.wordsFor(mode)` lists a mode's recipe words with the phrases that ask for them (no argument: all). `FlowCore.recipeFromWords(text)` is a small reference matcher over those phrases; "patients moving through ER triage over a week, coloured by acuity" becomes `{nodes: {by: 'triage'}, draw: {mark: 'journey'}, window: {by: 'week'}, encode: {color: 'esi'}}`, which `FLOWS.apply` draws. The new words are `draw.mark: 'journey'`, `nodes.by: 'triage'`, `window.by: 'first_contact' | 'week'`, `encode: {color, size}` and `with: [{chart: 'kpis'}, {chart: 'heat', join: 'finale'}]` (in `RECIPE_NEEDS`).
- **Not pinned.** A journey is a moving picture with its own clock, so Pin to dashboard says so and pins nothing. `FlowView` (view.js) draws a journeys board as its still frame, the dots at the date, coloured by payer; the coloured-and-sized moving version is the Studio tab's.
- **Reduced motion.** The engine starts paused under `prefers-reduced-motion` (the Flows tab shows a frame with people in it); transitions in the engine's panels are off.
- `journeys/triage.js` and `dotflow.js` are unchanged except that the engine honours reduced motion. The glue is `flow/journeys.js` (`FlowJourneys.triage`, `FlowJourneys.claims`).

## Hybrids: a second chart on the same rows

The **drawn with** rail takes one hybrid piece. Each draws a second chart from the same visits, so the two can't disagree:

| Piece | Fits | Draws |
|---|---|---|
| **Paid by payer** | map, bubbles, network | each node as a card holding a bar chart of paid by payer at that node. Every card uses one scale, so bars compare across cards. Each card prints its tallest bar, and the legend gives the tallest bar anywhere. |
| **Journey strip** | dots | one row per member under the canvas, movers first. Each visit is a bar on the calendar in its node's colour. A dashed line follows the dots' clock. |

![The two hybrids: a chart inside a Sankey node is refused and the fix draws a network of charts, then the dots get a journey strip](../../../docs/images/flow-hybrids.gif)

- A card is still the node. You can drag it, drop it on another node to merge, or pick it. A payer bar in the linked charts redraws every card from exactly those members' claims.
- A visit whose claims carry more than one payer gives each payer its own claims' paid (`FlowCore.breakdown`). The bars add up to the node's paid.
- A strip row is a member pick, the same `flow_member` term as a dot. Hovering a row enlarges its dot, and hovering a dot highlights its row. A node or band pick lights the rows of exactly the members it means.
- Refusals come with fixes:
  - a chart inside a Sankey or alluvial node: a Sankey or alluvial node is a bar as tall as its flow, so the fixes offer a network or bubbles of charts;
  - charts inside dots, which crowd the node: the fix offers the strip;
  - a strip with no members: the fix snaps in Member and Service date.
- A board change that leaves a hybrid without a mode it fits takes the hybrid off and says so in the note. That covers snapping on a weight and a mode button alike.
- A pinned flow keeps its hybrid. A pinned card tile gets its own payer legend, and a pinned strip scrolls inside the tile.

## Nodes are rows a person edits

The node map is one row per source value (`source_field, source_value, node, x, y, hidden`). You can download it as CSV from the node rows panel. Two starting sets ship: **Care setting** (from Bill kind; ED and ED-PROF are one node, and so on) and **Specialty group** (from the billing provider's specialty). Both are just rows.

- **Drag** a node to move it. Left to right is also the Sankey's column order, and top to bottom is the stacking order. Arrow keys move a focused node (Shift moves it further).
- **Drop** a node on another to merge them. Moves between them fold away, because they become one visit.
- **Split** a merged node, **rename** it, **hide** it, or move one source value to another node or to a node of its own.
- A hidden node's claims are left out. It is also a break: the visits on either side of it are not joined by a move that didn't happen.
- **Undo node edit** steps back. **Reset nodes** restores the starting set.

Every flow on the page, including flows pinned to the dashboard, reads the same node rows. Editing a node updates all of them.

## Interconnected: a pick is the dashboard's cross-filter

A node, a band, a step, or a dot is a pick. A pick is a member set on the dashboard's focus (`DASH.focusMembers`, a key-set term on the tall side), so every chart that reads it keeps the same members:

- `care_node = "bill_kind|ed"`: members who visited Emergency. `"bill_kind|ed@2"`: members whose 3rd visit was there (an alluvial pick).
- `care_path = "bill_kind|office>ed"`: members whose next visit after the office was Emergency. `@k` is a move into the (k+1)-th visit.
- `flow_member = "P054"`: one member (a dot).

They resolve through the current node rows (`atomSet` is wrapped). They are not offered in Build's key-set editor, because you make them by picking.

- **Linked charts** under the flow (paid by payer, PMPM by age band, paid by month) are the page's own tiles. A pick in the flow filters them. A click on one of their bars is a picked mark, as on the dashboard: the flow keeps only those claims. The source chart highlights its pick and isn't filtered by it.
- **Pin to dashboard** adds the flow as a tile. Its nodes and bands cross-filter the other tiles, and their bars and slicers filter it. A slicer on a dimension claims don't carry, such as Coverage overlap, is refused with a badge, never half applied. A pinned flow keeps the cutoff and the "who" setting it was pinned with. **Edit** opens it in Flows.
- Ctrl-click (⌘-click) adds to a pick. Esc or **Clear** resets it.

## Against Tableau and Power BI

These are the `DViz.NATIVE` `flow_*` entries. The comparison table and the target setting both read them.

| View | Tableau | Power BI |
|---|---|---|
| Map, Bubbles | built in (circle marks on position fields) | built in (scatter with a size field) |
| Network | drawn by DERPYBase (no node-link layout) | drawn by DERPYBase (no network visual) |
| Sankey | add-on (Sankey viz extension; returns aren't drawn) | add-on (AppSource custom visual) |
| Alluvial | add-on (multi-level Sankey extension, steps prepared first) | add-on (AppSource custom visual) |
| Dots | drawn (the Pages shelf steps marks through time, but marks don't travel along links) | drawn (the play axis animates a scatter, but points don't travel along links) |
| Editing nodes on the chart | drawn (groups merge values in the data pane, not by dragging on the chart) | drawn (groups live in the field list) |
| Nodes as charts (hybrid) | drawn (Viz in Tooltip shows a chart on hover, not inside a mark) | drawn (no visual draws a chart inside each node) |
| Journey strip (hybrid) | built in as a Gantt bar chart; linking rows to travelling dots is drawn | add-on (Gantt custom visual); linking rows to dots is drawn |

With the target set to Tableau native or Power BI native, each mode button shows its level, and the note says what the tool would need.

## Layered flows: one Sankey per year, real US energy

The board opens on the **US energy flow**: sources into electric power and straight into the four end-use sectors (residential, commercial, industrial, transportation), electric power into the sectors and the electricity losses, one layer per year, 2015–2025. The rows come from EIA's Monthly Energy Review Tables 2.2–2.6 and 7.6: `energy/build_sectors.py --raw DIR` checks each download's sha256 against its manifest, keeps the annual rows it uses in `energy/eia-mer-sectors-annual.csv` (hashes in `eia-mer-sectors-manifest.csv`), and writes `energy/sectors_rows.json`. The build stops unless every sector's fuels plus electricity plus losses equal EIA's Total Energy for it, and the electric power sector's fuels plus net imports equal its sales plus losses (154 checks). Each source summed across power and the sectors matches Table 1.3 within 0.03 quads (coal coke, supplemental gas). The **US energy** piece (by source and group, Table 1.3, below) is still a chip away.

![The layered board snaps itself together, then the years play from 2015 to 2025](../../../docs/images/flow-layers.gif)

A second board in the Flows tab (open `studio.html#layers`) draws real data: US primary energy consumption from the
US Energy Information Administration's Monthly Energy Review, Table 1.3, for 2015 to 2025. Sources (solar, wind,
hydro, geothermal, biomass, nuclear, natural gas, coal, petroleum) flow into EIA's three groups (renewables, nuclear,
fossil fuels), and the groups flow into the US total. `energy/build_energy.py` reads the archived EIA CSV (its sha256 is
checked), writes `energy/energy_rows.json` as flow rows `{year, from, to, quads, msn}`, and fails unless the
renewable sources add to EIA's renewables total and every year's bands add to EIA's total. One band is a remainder (the
total minus everything drawn), which EIA's footnotes say is net imports of electricity and coal coke. The data is a US
government work and in the public domain. The 2025 figures are EIA's first annual numbers and may be revised.

The sentence on the board reads: **Draw** US energy · **linked by** Flows into · **sized by** Quads · **layered by** Year ·
**with cues** Ghost years, Trend badges, Change tint. Each piece adds one thing: the nodes alone, a network, a Sankey for
one year, then a layer per year. Year is refused until there are bands, and a cue is refused until there are layers.
Each refusal comes with a fix, and taking Year off takes the cues with it.

The year in front is drawn in full. The layers behind it show the change on the same frame. Every layer uses one scale
and node slots that never move, so widths can be compared across years.
- **Ghost years**: every other year's bands as a faint shadow and an outline, dotted after the front year, with the
  first year outlined bold. Where the years agree the shadows pile up; where a band has moved they spread out.
- **Trend badges**: each node's eleven values as a sparkline, with a dot for the year in front, and its change over the
  range as ▲ 7.3× / ▼ −44% / ≈ flat. The direction is a glyph as well as a colour.
- **Change tint**: the deck of year cards under the chart. Behind the front year, each card tints its bands teal where
  that year had more than the front year and orange where it had less. Teal and orange are used by no fuel.
- A line over the chart names the biggest movers for the year in front ("Since 2015: Solar 7.3×, Wind 2.4×, Coal −44%,
  Natural gas +23%.").
- A step between years glides the bands and briefly pulses what grew and what shrank (not under reduced motion or Less
  motion). With the game-feel layer, it plays `FEEL.play('morph')` and `note`/`drop` for the four biggest movers.

Deck cards, ◀ ▶, ▶ Play the years, and ← → Home End (focus stays put through every redraw) change the year in front.
`FlowLayers` (layers.js) is portable like FlowView: no innerHTML, no `arguments`, no Studio globals.

**Prompt hook.** `FLOWS.apply({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues:
['ghost', 'trend', 'tint']})` builds the board through the board, so the build can be undone and replayed. A recipe that
can't be drawn returns `{why, fix}` and leaves the board alone. `FLOWS.layersRecipe()` reads the board back. The new
words the shared recipe format lacks are in `FlowLayers.RECIPE_NEEDS`.

**Not yet:** the EIA sector tables (2.2 to 2.6: electricity, homes, businesses, industry, transport) would give the full
source → electricity → sector → useful/lost picture. eia.gov is blocked from the cloud box that built this, so those
tables are being fetched separately. Layering the care flows by quarter is also not done yet: their quarterly moves are 1
to 7 per link, too few to show a steady drift.

## Energy flow with loops: a wood-to-gas plant

![Energy flow with loops](../../../docs/images/flow-loops.gif)

The same board draws a second set of nodes: a wood-to-synthetic-natural-gas plant, from the published PSI/EPFL energy-flow diagram (`energy/wood_to_gas.json`, per MJ of wood). Wood runs along one line through drying, gasification, methanation and CO2 removal; heat lost at each step rises off the line; the steam network under the line collects recovered heat and sends heat and electricity back to earlier steps, and out to district heating and the grid.

- **Loops back** draws the steam network once, with the flows that go back running under the line as loops. The lanes are stacked so the nearest target takes the shallowest lane and a deeper lane rises farther out, so no two lanes cross.
- Without Loops back the board draws a plain Sankey, which can only run forward, so the steam network shows twice: collecting on the right and supplying on the left.
- **Moving flow** runs dashes along every band in the direction the energy goes (off under less motion). **Balance check** shows energy in = energy out under every step; every step balances within the published rounding (0.01 MJ, electricity 0.005), and a step that doesn't shows ✗.
- Bands are coloured by what they carry (wood, gas, heat, electricity) and are on one scale. Tab to a step: its bands light up and its balance is read out. ← and → move along the line.
- Swapping the nodes swaps what belongs to them. The plant takes MJ, Loops back, Moving flow and Balance check. US energy takes Quads, Year and the three year cues. A piece from the other set is refused, and its fix does the swap.
- The prompt hook takes `{nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'MJ', loops: true, cues: ['flow', 'balance']}`. In the AI box, an ask about loops, steam, gasification or heat recovery goes to this board ("without loops" draws the plain Sankey).
- `loops.js` (`FlowLoops`) is portable like FlowLayers: pure model, balance and layout functions, and markup strings mounted with DOMParser.

## How it hooks in

`core.js` is pure: rows and node rows go in, and visits, moves, steps, member sets and positions come out. It runs in the page and in node. `flow.js` is the tab. Like `dash.js`, it runs after the page script and wraps globals instead of editing them: `atomSet` and `lab` (the three flow attributes), `tileBody` (a pinned flow), and `renderAll` and `switchTab` (the tab). The board is a `SnapKit` board (`snap/kit.js`), so its pieces, teeth, refusals with fixes, undo and "Snap it together" replay match the rest of Studio. Refusals: Visit order needs links, a date needs a member, and visit order and dots both set the order, so the board offers a choice between them. Taking a piece out takes out what depends on it. `embed.py` puts `kit.css` + `flow.css` and `kit.js` + `core.js` + `flow.js` into `studio.html`.

## FlowView: the same drawing outside Studio

`view.js` (`window.FlowView`) is the drawing on its own. It takes rows and node rows and gives back a picture. It reads FlowCore and nothing of Studio's: formats, payer names and colours, the focus and what a pick means all come in through an environment. The Flows tab passes Studio's environment, and a Tableau extension or Power BI visual passes its own. Both draw the same picture: `test_view.js` checks it byte for byte.

```js
FlowView.draw(el, rows, FlowCore.preset('bill_kind'), board, {
  width: 900, height: 500, T: Date.UTC(2024, 9, 1),         // T: the dots' date
  money: cents => '$' + Math.round(cents / 100),
  payers: {BB: {name: 'Bluebonnet Mutual', color: '#0072B2'}},
  focus: {attr: 'care_node', values: ['bill_kind|ed']},       // optional highlight
  onPick: ({attr, value, members}) => { /* the host's selection */ },
});
```

- `rows` are claims at claim grain: `{member_key, svc: 'YYYY-MM-DD', bill_kind (or specialty), paid (cents), payer, status}`.
- `onPick` gets the member keys the pick means. Picks are a node (`care_node`), a band (`care_path`) or a dot (`flow_member`), the same members Studio's key-set term means.
- It mounts through DOMParser and assigns no `innerHTML`, because Power BI's certification lint rejects it.
- v1 draws still frames. To play the dots, redraw with a new `T`.

**Recipes.** `FlowCore.toRecipe(board)` and `FlowCore.fromRecipe(recipe)` write a flow in the hybrids gallery's shared recipe format (`../hybrids/README.md`):
- `nodes.by` is `kind` or `specialty`.
- `links` is `{via: 'member', seq: 'next'}`.
- `order: 'visit'` gives the alluvial.
- `place.layout` is `map` or `columns`.
- `draw.mark` is `dot`, `band`, `unit` or `card`.
- `size` is `patients`, `claims` or `paid`.
- `with` is `[{chart: 'bars', by: 'payer', join: 'inside'}]` or `[{chart: 'strip', join: 'path'}]`.
- `window: {by: 'day'}` turns on the service date.

In Studio, `FLOWS.apply(recipe)` is the prompt hook. It draws a recipe through the board, so the result can be undone and replayed, and returns `{board, mode, hybrid}` or `{why, fix}`. `FLOWS.recipe()` reads the current flow back as a recipe. `fromRecipe` refuses what the grammar can't draw with `{why, fix}`, the same shape as the gallery's `fits()`. The words the format lacked are listed in `FlowCore.RECIPE_NEEDS`.

## Tests

- `test_loops.js` (37 checks: the published figures balance, one scale, loops and lanes that never cross, unrolling, the grammar and recipes, the board in Studio, keyboard, sound hook) and `mutations_loops.js` (23/23 caught).
- `test_layers.js` (50 checks: rows against the EIA CSV, one scale, cues against the data, board, prompt hook, keyboard, pulses, sound hook) and `mutations_layers.js` (26/26 caught).

- `node test_core.js`: 96 checks on the real draft store, in node, each with a known-bad case. They cover:
  - void claims;
  - runs folding into visits;
  - weights summing across nodes and links;
  - members on a move, recomputed by a different route;
  - the mode table and the recipes;
  - merge, split, move and hide, including no invented moves across a hidden node;
  - care-order ties;
  - where a member is on a given day;
  - the hybrids: payer bars equal the store's paid for each node and payer, the strip order, and which modes each hybrid fits;
  - recipes: 88 boards round-trip through `toRecipe` and `fromRecipe`; unfit recipes are refused with fixes that fit;
  - journeys: the triage preset is the zones the scenario visits; a clock makes journeys; every journeys board the sources can draw round-trips (with the new words); unfit journeys recipes are refused with fixes that fit; `wordsFor` and the "ER triage over a week, coloured by acuity" ask; claims as journey items (a path entry per visit, paid and visits accruing to the store's totals, calendar starts).
- `node test_flow.js`: 112 checks in Chromium on the built page. They cover:
  - every mode;
  - bands equal to the core's moves, and returns flowing into exactly their "back to" copies;
  - band widths proportional to the weight;
  - a node pick in the flow filtering the linked "paid by payer" chart: the result equals Build with the same key-set term, and equals the sums over the store rows for those members;
  - a payer bar filtering the flow to exactly that payer's claims (row-level, the way the dashboard's marks filter), and a member set from `DASH.focusMembers` filtering it to exactly those members;
  - a pinned flow cross-filtering both ways, honouring a Payer slicer and refusing a Coverage overlap slicer with a badge;
  - drag-to-merge and undo, move, rename, hide and move-a-value;
  - refusals and their fixes;
  - dots against the claim rows;
  - the keyboard, Esc, the Power BI target and the Specialty nodes;
  - the hybrids: refusals and fixes, card bars summing to node paid on one scale, a payer pick redrawing the cards, pinned charts, hybrids coming off with a note, strip rows and bars equal to members and visits, strip picks both ways, the date line;
  - journeys: `FLOWS.apply` of a triage recipe (15 zones, 2,772 items, the pieces as engine state, recipe read back), a piece change redrawing the same engine in place, the first-contact clock (1,414 patients), the tiles and finale as pieces on both sources, the engine's side panel moving the board, reduced motion paused, leaving unmounting the engine, claims journeys (one dot per member, paid and visits equal the store's, last node), node hiding, refusals and their fixes (acuity on claims, links on a journey, a colour with no clock, a swap that drops a colour), and Pin refused;
  - fixes from the reviews: alluvial step picks, undo dropping a stale pick, Esc from anywhere, the pinned cutoff, no leftover shapes after fast switches, and paused dots going idle.
- `node test_view.js`: 18 checks. It loads core.js and view.js on a blank page with no Studio. It checks that every mode and both hybrids draw byte for byte what Studio draws, that picks return exactly the members Studio means, and that view.js assigns no innerHTML and reads no Studio global.
- `node mutations.js`: breaks one rule at a time in a copy of the page (or of `core.js`) and checks that a test fails. All 56 are caught (16 are the journeys' pieces, refusals, data and teardown).
- `record/record_flows.js` records `docs/images/flows.gif` (`./encode.sh flows 960 12 160`). `record/record_hybrids.js` records `docs/images/flow-hybrids.gif` (`./encode.sh hybrids 960 12 160`, then copy `out/hybrids.gif`).

## Reviews

Three fresh-context Claude reviews ran on 2026-12-04: a code review (Sonnet), a design and UX review at a high visual bar (Opus), and a first-time user with no source (Haiku).

**Fixed:**
- A pinned flow read the page's cutoff, not its own.
- Fast mode switches left half-faded shapes behind.
- Undo kept a pick on a node that no longer existed.
- An alluvial pick meant "ever visited" instead of the members drawn at that step.
- A hidden node invented moves across itself.
- Same-day ties were broken by claim number.
- Paused dots kept redrawing.
- Esc only worked inside the tab.
- A pinned tile depended on the tab's "who" and clock.
- A cancelled drag left a node displaced.
- Split ids could collide.
- Sankey bars and labels didn't say what the bar was.
- Labels sat on bands.
- Morph frames left ghost boxes.
- The plain-words lede and rail captions were missing.
- The linked charts sat below the node rows with no cue, and had no "Cross-filtered" chip.
- The Play button didn't change while playing.
- Unseen dots sat at the corner.
- Pin didn't link to the dashboard.
- The note pushed the canvas down.
- The mode buttons changed width.

**Review of the hybrids** (Sonnet, fresh context) found no wrong numbers and 12 visual or UX problems, all fixed:
- unreadable small bars, now with printed values, a 3 px minimum and larger cards;
- a 3 px strip dominated by people who never moved, now 6 px rows with movers first and a labelled block for those who stayed;
- no year on the strip axis;
- a hybrid dropping silently on a mode switch;
- pinned tiles with no legend, crowded cards and a tall strip;
- "A Alluvial";
- a bubbles fix that drew a map;
- card size unexplained in bubbles;
- `data-paid` in cents, now named `data-paid-cents`;
- a stale hover after a redraw;
- the strip header length.

**Still open:**
- Dots are picked by mouse only (a roving keyboard focus over 152 dots is not built).
- The phone layout puts the canvas first, but the board is still long.
- The linked charts don't draw the unfiltered totals as ghost bars.
- The Sankey's paid weight isn't conserved through a node (said in the caption, not redesigned).

### Preview a merge

In **Flows → Node rows**, choose two visible nodes and select **Show me a pair**.
The preview asks whether a visit belonged to the first node. It shows one visit
from each node and how the merged node would label both. Visit numbers are
relative to each member. The examples can come from different members.
The move count covers the current selection before regrouping, including all
direct moves between the two nodes in either direction. A hidden visit breaks
the path. No identifiers are displayed.

**Keep separate** preserves the distinction. **Merge nodes** applies the
existing grouping and **Undo node edit** restores it. Direct drag still merges
immediately. Run `node test_pair.js` here to compare the preview with fresh
grouping on synthetic sequences and the embedded draft.
