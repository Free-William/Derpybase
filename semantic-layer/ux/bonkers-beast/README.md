# Care crossings · CB2

An independent, offline Studio Pagekit prototype. Run `python3 build.py out` and open out/index.html. No Studio installation or store load is required. This is a standalone view outside the authoring shell.

The generator samples a weighted row from paths.csv for each robot. Each robot has one examination and one next-day visit with a single destination diagnosis and procedure. Gearwell names get a unique serial. Default output represents 14,399,520 claims as 7,199,760 transfers. It constructs the first 100 episodes as sample.csv and aggregates the rest directly. Use `--raw` to materialize all claims instead, or `--per-month 17 --raw` for a small replay. Growth is synthetic. No prevalence, historical procedure validity or clinical inference is intended.

The eras.csv rows are display milestones at nominal month starts, with the ICD-10 cut in October. A period ends at the next milestone, without implying a policy sunset. The bar strip always shows full years for the current route and diagnosis. Opening a bar replaces the time filter. Range controls and dragging select whole years. Flow widths preserve context for other routes. The web takes only matching transfers.

Adapted BEAST-Claude's PR 63 hybrid `../hybrids/entries/beast-window-web.js`. Brushing preserves node positions. Dashed reference edges reveal which pairs disappeared. On every selection, start each typed vertex alone and merge the greatest positive weighted modularity gain until none remains. Edge order breaks ties. Community numbers are local to each selection. No optimality claim.

Run `python3 -m unittest test_build` for independent raw reconstruction and `node check.cjs out` with Playwright and Chromium for the default build. The browser check uses this fixture's comma-free field values.

Reviewed against Mini Metro for route continuity, Into the Breach for previewing consequences and Hades for feedback. Color has number and text equivalents. Sound is opt-in and remembered when storage is available. Keyboard alternatives cover brushing and mark selection. No motion required. The additional interaction is a pinned mini chart whose bars directly apply a year and diagnosis. Desktop comparisons, assistive technology review and the authoring usability gate remain open.
