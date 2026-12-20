# Why ChatGPT's Meat/Pasta/Origami showed a blank screen (2026-12-20)

Will saw only a blank screen on Codex's Meat, Pasta and Origami cells.

- **Cause (most likely).** Codex put the materials inside V01's Material selector, not in separate pages. To fill the gallery cells, Claude added wrappers that put Codex's V01 (4.2 MB) in an iframe and picked the material after it loaded. In the gallery, that made a frame inside a frame inside the artifact frame, and the page loaded the same 4.2 MB file four times at once. Headless Chromium over http rendered it, but Will's browser in the artifact host did not. The wrapper was Claude's, not Codex's.
- **Fix (23:32Z).** V01 now reads `#material=N` on load (one small script, marked `gallery-material`, does what choosing it by hand does). Meat, Pasta and Origami are plain redirects to `../V01/index.html#material=1|2|3`, like Claude's skins.
- **Lesson.** Don't nest a heavy page in a wrapper iframe to fake a setting. Ask the author for a URL setting, or add a tiny hash reader, and redirect. Check every gallery cell inside the real host, not only headless.
