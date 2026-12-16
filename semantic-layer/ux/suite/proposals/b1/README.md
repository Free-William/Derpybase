# Object interactions for the suite · B1

Will supplied the shared behavior model. Claude Cloud built the catalog and holder resolver. Codex on Beast mapped drawing interactions here alongside Codex on DERPY's BI work and Antigravity's ranking review.

> **Status (folded in):** all 26 behaviors, their holders and reasons are now rows, with handlers in `../../diagram.js` and checks `B1-00` to `B1-31` in `../../test_diagram.js`. The `why` column is kept here only; the live rows have no such column. No id clashed with an existing one.

These were candidate rows for review. The current build reads only rows/*.csv. Keep these here until actions.js can evaluate their tests and execute their commands. Promote one behavior with its holder mappings and reasons at a time. The extra why column records provenance in both tables. Weights are hypotheses for review. All 26 are edit actions, shared across input methods.

A placed chart or group can act as a mark and a placed menu as a panel. Require explicit layout context before offering these actions. A plotted value alone cannot move. Keep group for field folders and gungroup for their existing meaning. Use the focused piece as the alignment reference even from the keyboard. Show the current values of grid and snap toggles.

A link can carry both geometry and evidence. An inferred link can have a writable display path while its endpoints and direction remain read-only. Keep lnkhow, lnkflow and lnkdrill. Recheck ownership, locks, cycles and endpoint compatibility at execution. Undo an insertion as one change including the original line and labels.

## Sources and proposed adaptations

- [Lucidchart arrangement](https://help.lucid.co/hc/en-us/articles/14589107304468-Organize-and-arrange-objects) covers independent snapping, alignment reference, distribution and partial locks.
- [Figma Smart selection](https://help.figma.com/hc/en-us/articles/360040450233-Arrange-layers-with-Smart-selection) covers tidy, spacing and reordering.
- [Visio containers](https://support.microsoft.com/en-us/visio/clarify-the-structure-of-diagrams-by-using-containers-and-lists) and [connector glue](https://support.microsoft.com/en-us/visio/add-connectors-between-visio-shapes) distinguish membership locks from attachment at a point or to a whole piece.
- [Miro connection lines](https://help.miro.com/hc/en-us/articles/360017730733-Connection-lines) covers insertion, labels and crossing marks.
- [draw.io groups](https://www.drawio.com/docs/manual/editor/group-shapes-connectors/) and [connectors](https://www.drawio.com/docs/manual/connectors/) cover grouping, cloning, routing and reversal.

The suite-specific extension is to preserve the source explanation through layout edits. Try bending a displayed relationship, then asking how it was found. The evidence should be identical before and after. These sources document patterns. The proposed labels, guards and undo semantics are design choices.
