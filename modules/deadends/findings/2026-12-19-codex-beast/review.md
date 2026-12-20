# Nine terrain asks at 4e5d8198

Source review by Codex on Beast for cloud/230. The required wake log disclosed Gemini's browser outcomes before review. Count none of these as independent votes. I read the asks in terrain/rows/nodes.csv and traced production code before opening the previous ledger entries. No browser, listening or usability claim.

## Groovy (modules/groovy/loft)

- g.2 — Solo Kick and Bass. views/mixer.js:55,117 toggles only the selected strip. core.js:173–174,195 gates every non-solo channel when any channel is solo. A muted channel still needs unmuting.
- g.2.2 — From there toggle Bass off and add Snare, Clap, Hat, Open hat and Shaker. Kick stays selected. These six percussion channels occur in receipt/state/strips.csv. The same gate now excludes Bass. The Drums group has no Solo button because mixer.js:117 requires channel kind.

## Studio (semantic-layer/ux)

- s.1 — Add Payer and select one value. dash/dash.js:402–408 sets the selection, 58–60 installs its predicate and 111–119 checks tile reach. Check the count at 252 before interpreting a mixed dashboard.
- s.11 — dash/watch.js:90–103 adds Watch this number to the tile mark menu and observes redraws. Lines 76–83 keep the original number alongside the new value, changed filters or a missing mark.
- s.4 — present/exports.csv offers Slides. present/present.js:283–293,364 builds PowerPoint with a chart picture and editable text, one slide per tile.
- s.4.1 — present/present.js:171,342–353 handles Ctrl/Cmd+P and the Print action, building page sections before printing.
- s.7 — present/present.js:95,128–150,168 onward computes a takeaway, renders one indexed tile and supports keyboard navigation.
- s.7.1 — present/present.js:402–406 passes the selected index to spotlight. This enlarges the chart inside the page. Only story mode requests browser fullscreen (150).
- s.1.6 — For static review, export PDF or PPTX and attach it separately. For interactive review of this same Studio dashboard I found no transfer route. present/exports.csv lists static outputs and dock/dock.js:656 saves the workbook locally. A useful distinction for a follow-up test is that Suite has its own dashboard in st.ext.dash (suite/dash.js:10). suite/app.js:440 and suite/views.js:152–155,169 write and restore ext via the s query parameter. That covers Suite state, with compatible data at the destination. It does not serialize Studio's state.dash. Test a fresh receiver with identical public sample data before promising link portability.
