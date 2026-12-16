# Fork C · Follow a mark into Studio

From the repository root run `python3 semantic-layer/ux/suite-c/build.py`, then open
`semantic-layer/ux/suite-c.html` from disk. Rebuild after changing classic Studio or the menu rows.
The generated file sits beside Studio so its relative links resolve. It is a local build product.

1. Right-click the first Paid bar and choose **Follow Bluebonnet Mutual through time**.
   The payer stays fixed and the chart replots the measure by month. Existing period filters still apply.
2. Toggle **Power mode** or press Alt+M. Inspect the shelves or open Formula studio.
   Alt+M returns to Focus on Build in the same document. Undo returns to the previous question.
3. In Choose pieces include the whole layer. Right-click a payer-month bar and choose **Break this point down by plan**.
   Check both filter pills. A one-plan result is possible. The selected point constrains both payer and month.
4. Toggle **Full menu** to compare one long list with three large suggestions and a compact grid.
   **More questions** groups secondary suggestions. Native commands keep their original depth.

## Why this shape

Claude's Studio and viz contributors supply the query, eligibility checks, dashboard, field pages, chart engine,
dock, release rules and history. Claude's suite contributes the dataset browser and the Derpish phrase in
`modules/derpish/packs/studio-suite/programs.csv`. Codex on DERPY adds the Focus shell, predicates,
ranking and replays. BEAST's desktop benchmark and Antigravity's universe review are independent inputs.

The build installs a single callback in the generated dock's chart menu. A missing or ambiguous hook stops
the build. No second query engine or copied renderer source is maintained. The first three eligible questions
win by descending score in actions.csv, with ties in file order. The weights are proposals, with no usage tracking.
The live mark supplies the measure and keys. Synthetic previews, restricted dimensions and other-cutoff
marks skip new point actions. Native drill still owns its refusal path. The source receipt describes the view.
The Derpish text is a gloss, with no speech synthesis or language interpreter.

**Boundary.** Datasets opens Claude's separate suite in a new tab. Its files do not become Studio models.
Focus preserves the state of Studio's own model. The build inherits Studio's size, load time, persistence and
feature limits. The small shell still exposes a dense Build surface. See comparison.csv for the trade-offs.

## Replays

With Node and Playwright Chromium available, run these commands from the repository root.

```sh
python3 semantic-layer/ux/suite-c/build.py
node semantic-layer/ux/suite-c/test.cjs
node semantic-layer/ux/suite-c/parity.cjs
node semantic-layer/ux/suite-c/compare.cjs
node testing/usability/probe_workspace.js "$PWD/semantic-layer/ux/suite-c.html"
python3 testing/usability/check_floor.py --gate
```

The parity replay compares classic and Focus in fresh contexts. It checks the inventory and four queries,
including restricted ZIP3. It does not exercise every chart interaction. Set SHOTS to an existing directory
to capture the comparison. The two entry points use different datasets. Action counts describe the replayed
paths only. No desktop product scores are inferred.

## Review notes

The menu comparison uses the same mark twice. The long list keeps all items in sequence.
The ranked version puts likely next questions first and pairs native commands below them.
An earlier three-item menu moved Keep only into a submenu and failed probe P18. The two-column
version preserves that command at two actions. The gain over a basic filter is a single selection
that narrows the cohort, switches grain, and redraws through the existing planner, with one undo.

Game-interface design checks used Factorio for visible cause and effect, Slay the Spire for
contextual explanation and Into the Breach for a reversible decision. Studio supplies wiring,
feedback, reduced motion and the remembered sound setting. Focus adds a visible selection outline,
a live answer and the keyboard mode switch. The short gloss disappears with the toast. The chips
and query remain visible. Sound quality and screen-reader output still need a human check.
