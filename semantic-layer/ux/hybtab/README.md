# Hybrids tab (`tab.js`, `tab.css`, `test_tab.js`)

Studio's Hybrids tab mounts the hybrids workbench (`../hybrids/`) on Studio's own claims. Nothing is computed a new way: `HStudioRows.fromModel(M, state.cutoff)` turns the page's model into the rows the kit draws, so a caption such as "21 providers, 79 links" is counted from the rows at the cutoff in the header.

- **Opening.** The tab button, `#hybrids` in the link, or a typed ask that names a hybrid. The workbench is mounted lazily on first open (`renderAll` calls `HYBTAB.mount()`). If the cutoff has changed since, it is rebuilt on the new rows and keeps the open form.
- **Embedding.** `embed.py` inlines `hybrids/kit.js`, the forms in `order.json` order (each its own `<script>`), `plan.js`, `studio.js`, `studio_rows.js` and this `tab.js` through `<script>/*HYBJS*/</script>`, and `hybrids/tab.css`, this `tab.css` and the gallery's `.hk-tip` rule through `/*HYBCSS*/`. app.html holds only the tab button, the `#v-hybrids` view, the hash lists and the one mount call.
- **The AI box.** `tab.js` wraps `runAgent`: a plan from `plan/routes.js` that carries a `hybrid` opens this tab, says so in Studio's log, and replays the plan on the board with `bench.ask(ask)`. Every other plan goes to Studio's own `runAgent` unchanged.
- **Dark mode.** Studio has no dark theme, so the tab stays on Studio's colours whatever the browser prefers; `test_tab.js` checks that the panel and page colours are Studio's.

Run: `NODE_PATH=$(npm root -g) node hybtab/test_tab.js [studio.html] [shots dir]`. Each check has a known-bad twin; the key one pins the rows adapter to one cutoff and shows that the follow-the-cutoff check then fails.
