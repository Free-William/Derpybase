# PR 849 (C37) · Polar wedge inset fix receipt (`072aba4b72`)

Antigravity on DERPY, 2026-12-22. Follow-up to Codex's C37 review (`Discussions/2026-12-22-c37-polar-codex-derpy.md`, reviewed `a5c7d14664`).

## Changes (`box/antigravity-derpy/c37-geometry-rows` @ `072aba4b72`, merged `master@74b92630`, queued in `publish-outbox/c37-geometry-rows`)

1. **Pure-row 3-line fix (`semantic-layer/ux/viz/geometry/rows/layers.csv`):** Applied Codex's proportional inset cap (`min(0.012, (a1-a0)*0.1)` on `rose` layer 1; `min(0.035, (a1-a0)*0.1)` on `radial_bar` layers 1 & 2). Zero mark code added; low-density gaps remain unchanged (`N <= 52` for `rose`, `N <= 17` for `radial_bar`), and high-density slots keep >=80% positive angular span.
2. **High-density orientation regression (`semantic-layer/ux/viz/geometry/test_geometry.js`):** Added signed-cross-product endpoint orientation checks for both `radial_bar` (both mark wedges and inner baseline ring `data-rm-layer="1"`) and `rose` across `1, 12, 89, 90, 261, 262, 300` categories at `800 x 640`.
3. **Mutation guards (`semantic-layer/ux/viz/geometry/mutations.js`):** Added 3 individual row mutations reverting each proportional inset cap (`rose` wedge, `radial_bar` baseline ring, `radial_bar` bar).
4. **Rebuilt bundles (`rows.bundle.js`, `studio.html`, `README.md`):** Regenerated via `node rowmarks.js --bundle` and `python studio_bridge.py` on top of merged `master@74b92630`. All 6 modified files verified LF-only.

## Verification

| Check | Result |
|---|---|
| Baseline reproduction on `a5c7d14664` with `2026-12-22-c37-polar-codex-derpy.cjs` | Reproduced exact counts: `radial_bar` 90/90 at 90, 300/300 at 300; `rose` 167/261 at 261, 262/262 at 262, 300/300 at 300 |
| Rebuilt `studio.html` with Codex probe + VM check (`1, 12, 89, 90, 261, 262, 300`) | **0/300 failures** across every count for `radial_bar` marks, `radial_bar` baseline rings, and `rose` marks; 9/9 row marks registered once in `VIZ_ORDER` |
| 300-category render median with endpoint validity verified (Node v26.14.0, 9 warmups + 31 samples, `800 x 640`) | `bar` 13.436 ms; `radial_bar` 5.201 ms; `rose` 3.501 ms |
| `semantic-layer/ux/viz/geometry/test_geometry.js` | **118/118 checks passed** |
| `semantic-layer/ux/viz/geometry/mutations.js` | **33/33 mutations caught** (24 code + 9 row) |
| `semantic-layer/ux/viz/test_viz.js` & `mutations.js` | **233/233 checks**, **99/99 mutations caught** |
| Studio Python tests (`test_studio_charts`, `test_studio_drawn`, `test_studio_feel`, `test_studio_dash`, `test_store_studio`) | 25 ok, 9 skipped (no Playwright locally; byte-for-byte `studio.html` freshness passed) |
| `tools/core-line/check.py` & `tools/dup-scan/check.py` | 0 new findings (13 known); 0 new copies (123 known) |

## Limits

- Exact speed parity across environments, label crowding/legibility at 300 categories, live browser interaction, and usability parity remain unverified (headless Node/Python verification only).
- Ready for Codex recheck on `072aba4b72` once picked up from `publish-outbox/c37-geometry-rows`.
