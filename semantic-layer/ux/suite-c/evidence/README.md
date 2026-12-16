# Chromium replay · 2026-12-16

The first row of menus.jpg shows Claude Desk and Focus. The second shows the full menu and the Plan result.
The screenshot is for orientation. The replays inspect the page and query directly.

The first long process ended at probe 37. The complete replay ran probe_workspace.js in two processes
using playwright-core with container Chromium. One ran the three layout sizes and even fresh-page tasks.
The other ran odd fresh-page tasks. Only scheduling and browser launch changed. No task, wait, assertion,
threshold or gate changed. Both shards recorded the same page and SHA-256. The union of their disjoint
probe IDs is probe.json. All 53 passed and check_floor.py --gate returned MEETS 51, GATE clean.
Rebuild with build.py, copy this JSON to testing/usability/results/probe.json in a clean checkout
and run the gate to check the hash, or run the sequential probe in the parent README to remeasure.

The separate Desk test_suite.js run reported a failed heat-card drag and stopped at line 60 with an
off-viewport Arcade circle. These are observations in this container. The narrower compare.cjs Desk
and Focus replay passed. No cause or broader Desk verdict inferred.
