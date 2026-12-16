# Crossing · C-suite blind prototype

Open index.html locally. The Gallery offers live examples for each compatible chart and dataset. Open workspace resumes the editor. Selecting a gallery card starts that example afresh. Switching sources inside the editor remembers each question for this session. The top edge, Menu button and Alt+M reach the appearance controls. Escape closes them. Paper uses selectors above the plot. Signal puts direct chart buttons below it.

Try Night trains → Fields → search Target → drag onto Layer 2. The destination previews the filtered sum before release. For keyboard use, activate Layer 2, type Target, Tab and Enter. Choose Summit, then Alt+M, Tab, Enter to recover Paper. Expect 2,088 actual and 2,070 target tickets. The table under the plot gives exact values and reasons for missing charts. Undo covers edits within the current dataset.

## Data and replay

All observations are synthetic. Edit rows/datasets.csv (dataset,label,about), rows/fields.csv (dataset,field,kind,label,unit,about) and data/ID.csv together. Use ISO dates, finite numeric measures, and at least one grouping field. Geo, parent and label act as categories. No geography or hierarchy is inferred. Fields aggregate by sum. Avoid pairing unlike units on one scale. Views and theme settings live in rows. The six renderers are fixed. Run python3 build.py to produce one offline index.html. Invalid or missing source values stop the build. No store access.

Run python3 verify.py on the shipped fixtures. Its optional --build overwrites the synthetic fixture catalog. Run node test.cjs with Playwright and Chromium available. Set SHOTS to an existing directory for screenshots. See evidence/ for both layouts, the gallery, keyboard recovery and narrow touch recovery.

## Review notes

At 1440×900 in both themes, from the open chart, adding field 304 took three pointer actions (open Fields, fill search, drag), zero scrolls, one panel level. The automated replay checked the viewport scroll offset, field list scroll offset, chart bounds, marks, June crossing, totals, undo, keyboard edits, rejection of a dimension drop, recovery, source swaps and mute persistence. At 390×844 it exercised touch recovery with reduced motion. No independent timing study. The repository floor probe targets Studio Build and has no matching probe.json for this prototype. No parity claim.

Into the Breach informed the pre-drop total and undo. Mini Metro informed the explicit field → layer connection, though there is no continuous connector during a drag. Hades informed the visible selected layer, high contrast focus and feedback with sound off. Dense group labels thin out, and on phones fields stack below the chart. Native touch dragging and screen reader operation still need independent review.

Gallery research and source links are in the BEAST helper handoff dated December 16. Sales comparisons informed the ledger and two-series chart. The zero and tie poll tests marks that rankings can conceal. The parcel twin deliberately catches stale unit and value caches.
