# C05 · Three reversible tile controls

Run `node probe.cjs` in this folder with Playwright, Chromium and Python 3 available. For a manual trial run `python3 build.py > trial.html` here and open trial.html. Append #baseline for the existing controls. Use a fresh browser profile because the real lock module remembers locks.

The harness loads Studio's hold.js and arrange.js plus their CSV rows from master 2a14f93f. It supplies a small renderer, four tile headings, 160 synthetic measure pairs across Finance and Care (320 fields total), and a status region. No production files change. The comparison covers these modules only. It does not establish that features are absent elsewhere in Studio.

| Task | Existing controls | Candidate | Why keep testing |
|---|---|---|---|
| Finance 160 → Care 160 → Finance 160 | Unscored | Enter twice | Focus returns even when matching tiles are far apart in the order. Test ambiguous keys before integration. |
| Hide locked tiles then restore | Unscored | Two presses | The actual lock set survives. A hidden counterpart is reported. Compacting the grid costs spatial context. |
| Preview first tile in second position and cancel | Drag plus Escape works. Enter, Right, Escape changes in-memory order then restores it. | Enter, Escape leaves order unchanged throughout. Apply separately verified. | Keep pointer drag. Try the staged order on the existing keyboard grip before adding a permanent button. |

Chromium at 1280 × 800, reduced motion, zero window scroll events. Actions start at the relevant control with one lock already set for isolation. Counts exclude test setup, locating controls and the extra hidden-counterpart check. The preview is a two-column schematic, limited to the next position with the filter off. Its button refuses a locked destination. Existing grips retain Studio behavior. No disk persistence, field browsing, usability floor or product parity claim.

Prediction was 0/3 vs 3/3. Observed one confirmed incumbent pass and two unknowns vs three candidate passes. A third family should judge. Compare Into the Breach for preview before commitment and Factorio for tracing related objects. Check focus, muted feedback and legibility in the full app before adoption. This fixture has no sound. See principles.csv for tradeoffs and forks.csv for the isolated modules/forks log excerpt.
