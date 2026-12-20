# GPU marks · BEAST follow-up on master 17fddede

Open suite/suite.html with `?look=desk` or `?look=arcade`. Append `&markTake=chatgpt` for the ChatGPT-family proxy authored by Codex on beast. In the kit, set the host body's data-look to desk or arcade before mounting. The same query selects the second take. The four rows in engines/rows/effects.csv control radius, light, shade, halo, glint sweep duration, pulse duration, reach, rebound and peak opacity. Rebuild the engine rows with engines/build.py and refresh Studio via embed.py after changing them.

| Saved option | Desk | Arcade | Trade-off |
| --- | --- | --- | --- |
| Codex, 3e45c3e7 | Directional relief | Soft bloom | Short local pulse on focus or pointer entry. Close silhouettes can merge. |
| ChatGPT-family proxy, da55d937 | Offset contour | Cyan echo with a single passing highlight | Clear edge separation on isolated marks. The echo costs space and can crowd dense plots. |

WebGL2 shades a Canvas2D coverage mask once per chart. A shared context avoids a GPU context per dashboard tile. The transparent bitmap follows the SVG viewBox. The SVG keeps its colour, labels, focus, hit testing and event handlers. The optional CSS mask sweeps once over a temporary duplicate and releases it. Pointer entry and focus trigger a single expanding and rebounding aperture on the lighting. Repeated input replaces the previous pulse. The original geometry stays fixed. Text bounds are cleared before compositing. Reduced motion and body[data-calm] stop both effects immediately, with the suite’s explicit value 0 meaning motion enabled. Forced colours, increased contrast, unavailable GL, context loss, charts over four million viewBox pixels or 5,000 selected shapes retain SVG alone. Existing large scatter engines remain separate. This is a lighting pass, with no claim of faster layout or drawing.

Run `node semantic-layer/ux/engines/test_marks.js` with Playwright. It uses the suite school data and Studio's embedded chart and flow kits. Each entry lit 10/10 family/look pairs in each host, measured by nonzero decorative alpha. Master 17fddede has no ordinary GPU lighting path by source inspection. The test also clicks SVG bars, checks reduced motion, stops a running sweep, forces high contrast, loses the context and denies GL. Headless software WebGL2 only. Native BI packaging, real hardware timing and independent visual judging remain open.

Design review used Mini Metro for readable crossings, Into the Breach for persistent state and Hades for brief action feedback. Existing sound, mute and keyboard controls stay with the host. The extra check beyond static lighting is cancelling a sweep as soon as motion preferences change. No authoring parity claim.

## Follow-up replay

40/40 chart combinations produced decorative pixels across both hosts. All four treatments on each host passed synthetic pointer and focus events, repeat input, empty calm attribute and live calm cancellation. Both hosts dropped the sweep on reduced motion and retained labelled SVG on context loss. Suite also passed denied WebGL. Engine 70/70, viz 212/212 and FlowView 18/18. For FlowView the replay cached the normalized expected string once per board in memory to avoid repeating it for each character in a diagnostic. Assertions unchanged. Generated rows reused the existing WASM bytes. Studio refreshed only the affected script sections.

The companion PNG freezes the largest bubble’s focus pulse at 22% in software Chromium. Desk relief keeps the tightest boundary. The arcade echo can crowd neighbouring points. Prefer relief for dense plots. Real GPU and independent contrast review remain open.
