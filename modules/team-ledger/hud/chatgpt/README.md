# ChatGPT · Team ledger HUD

Open [index.html](index.html) offline. The sample comes from PR 883. Search filters the task matrix. Usage always covers the entire period. Select a task for its ordered record, or a member for their tasks. The right panel folds away. Change looks without losing the query or the selected task.

| Look | Daily usage | Role shares | Renderer | Screenshot |
| --- | --- | --- | --- | --- |
| Slipstream | Slanted bars | Slanted bands | SVG, no GPU | [View](track.png) |
| Highland | Ridge line | Diamonds | SVG, no GPU | [View](ridge.png) |
| Bit Party | Ten rounded levels | Tiles | SVG, no GPU | [View](blocks.png) |
| Night Watch | Clockwise spokes from noon | Rings | SVG, no GPU | [View](orbit.png) |

Each series scales to its own peak. Tokens and seconds have different units. The first and last dates bracket the observed days. Hover a daily mark for raw values. The levels round to the nearest tenth of peak, so small days may look empty. The accessible chart label gives every value. Role shares count contributions. Each row names the roles and counts for assistive technology. The detail trail lists every event with its source.

## Studio reuse

Load semantic-layer/ux/feel/instruments.js with a container that provides currentColor and --line. StudioInstruments.history(parent, samples, mode, label) takes ordered {label,value} observations. StudioInstruments.badge(parent, parts, mode) takes positive {value,color} shares. Both append SVG and require no ledger globals. Modes are track, ridge, blocks and orbit. The adapter supplies data and selection through optional hooks in ledger.js. The original page retains its original renderer.

## Checks

With playwright-core on the Node search path and CHROME pointing to Chromium, run `node check.cjs` here. It rewrites all four screenshots. The check disables GPU acceleration, requests reduced motion, exercises keyboard selection, panel folding, member drill-through, search, empty results, remembered audio, a narrow viewport and the original page.

Gamer check against Forza Horizon 5 for immediate selection feedback, Into the Breach for readable state and Mini Metro for tracing connections. The selected row stays marked while its dated trail is open. Changing looks keeps the selection. Sound starts off and can be muted. Reduced motion removes card movement. This is a viewing prototype. No authoring parity claim.
