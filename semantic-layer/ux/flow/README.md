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

![The Flows tab: one set of rows becomes a map, bubbles, a Sankey, an alluvial chart and moving dots as fields are snapped on, then two nodes are merged by dragging](../../../docs/images/flows.gif)

Every view morphs into the next, so it reads as one chart. The six mode buttons are shortcuts: each sets the smallest board that draws that view and keeps the node piece and weight you chose. `FlowCore.mode(board)` is the whole grammar, in eight lines.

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

With the target set to Tableau native or Power BI native, each mode button shows its level, and the note says what the tool would need.

## How it hooks in

`core.js` is pure: rows and node rows go in, and visits, moves, steps, member sets and positions come out. It runs in the page and in node. `flow.js` is the tab. Like `dash.js`, it runs after the page script and wraps globals instead of editing them: `atomSet` and `lab` (the three flow attributes), `tileBody` (a pinned flow), and `renderAll` and `switchTab` (the tab). The board is a `SnapKit` board (`snap/kit.js`), so its pieces, teeth, refusals with fixes, undo and "Snap it together" replay match the rest of Studio. Refusals: Visit order needs links, a date needs a member, and visit order and dots both set the order, so the board offers a choice between them. Taking a piece out takes out what depends on it. `embed.py` puts `kit.css` + `flow.css` and `kit.js` + `core.js` + `flow.js` into `studio.html`.

## Tests

- `node test_core.js`: 54 checks on the real draft store, in node, each with a known-bad case. They cover:
  - void claims;
  - runs folding into visits;
  - weights summing across nodes and links;
  - members on a move, recomputed by a different route;
  - the mode table and the recipes;
  - merge, split, move and hide, including no invented moves across a hidden node;
  - care-order ties;
  - where a member is on a given day.
- `node test_flow.js`: 65 checks in Chromium on the built page. They cover:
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
  - fixes from the reviews: alluvial step picks, undo dropping a stale pick, Esc from anywhere, the pinned cutoff, no leftover shapes after fast switches, and paused dots going idle.
- `node mutations.js`: breaks one rule at a time in a copy of the page (or of `core.js`) and checks that a test fails. All 31 are caught.
- `record/record_flows.js` records `docs/images/flows.gif` (`./encode.sh flows 960 12 160`).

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

**Still open:**
- Dots are picked by mouse only (a roving keyboard focus over 152 dots is not built).
- The phone layout puts the canvas first, but the board is still long.
- The linked charts don't draw the unfiltered totals as ghost bars.
- The Sankey's paid weight isn't conserved through a node (said in the caption, not redesigned).
