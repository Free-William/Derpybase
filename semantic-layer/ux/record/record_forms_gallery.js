// SPDX-License-Identifier: Apache-2.0
// Records the same Build session in one interface setup, with fixed timing, so several takes can be tiled side by
// side into one synced gallery clip (gallery_forms.sh): the same field, the same menu step, the same next step, the
// same undo and the same hover, while the menus, frames, depth and layout differ. The setup is the query string
// (QUERY="style=cockpit" or "form.menu=tiles&form.box=curved"); TAG names the take and LABEL is its corner caption.
// Run: CHROME=/usr/bin/google-chrome QUERY=style=cockpit TAG=cockpit LABEL="Cockpit" node record_forms_gallery.js
const path = require('path');
const {open} = require('./capture');
(async () => {
  const tag = process.env.TAG || 'studio', label = process.env.LABEL || 'Studio as it ships';
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptlevel=off#build';
  const cap = await open(url, {name: 'gallery-' + tag, W: 1280, H: 800, settle: 1800});
  const p = cap.page;
  await p.evaluate(label => {
    const w = document.getElementById('welcome'); w && w.remove();
    try { ['derpy-lean', 'derpy-locks'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
    switchTab('build'); window.scrollTo(0, 0);
    const c = document.createElement('div'); c.id = 'reccap'; c.textContent = label;
    c.style.cssText = 'position:fixed;right:14px;bottom:14px;z-index:99999;background:rgba(18,18,30,.9);color:#fff;font:700 26px/1.2 system-ui,sans-serif;padding:10px 20px;border-radius:14px;box-shadow:0 8px 24px rgba(0,0,0,.3);pointer-events:none';
    document.body.appendChild(c);
  }, label);
  const FIELD = '#tree .obj[data-id="age_band"]';
  // every step takes the same time in every take, whatever the form does
  const step = async (ms, fn) => { const t = Date.now(); try { await fn(); } catch (e) { console.log(tag, 'step', e.message); } const left = ms - (Date.now() - t); if (left > 0) await cap.wait(left); };
  await cap.move(700, 500, 30);
  await cap.start(); await cap.wait(1200);
  // 1. right-click a field: the menu in this setup's form
  await step(2600, async () => { const b = await cap.glide(FIELD, {ms: 600}); await p.mouse.click(b.x + b.width * .4, b.y + b.height / 2, {button: 'right'}); });
  // 2. rest on "Add to by": its next steps come in where the setup pulls them in
  await step(2000, () => p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Add to/.test(b.textContent)); b && b.focus(); }));
  // 3. press: with next steps on, one press adds it and opens its values; otherwise it is added
  await step(2600, () => p.evaluate(() => { const t = document.querySelector('#ctxmenu .fm-then[data-then="0"]'); if (t) t.click(); else { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Add to/.test(b.textContent)); b && b.click(); } }));
  await step(600, async () => { await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); });
  // 4. undo: the view is back
  await step(1600, () => p.evaluate(() => { if (HIST.i > 0) restore(-1); }));
  // 5. hover across the shelves and the chart: depth and frames react
  await step(1400, () => cap.glide('#buildpane .shelf[data-shelf="vals"]', {dx: 160, ms: 700}));
  await step(1400, () => cap.glide('#buildpane .shelf[data-shelf="rows"]', {dx: 520, ms: 700}));
  await step(1400, async () => { await cap.move(820, 620, 700); });
  // 6. right-click a mark in the chart: the same menu form on the chart
  await step(2600, async () => { const v = await p.$('#vizbox svg rect, #vizbox svg path'); const b = v ? await v.boundingBox() : {x: 700, y: 600, width: 4, height: 4}; await cap.move(b.x + b.width / 2, b.y + b.height / 2, 500); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2, {button: 'right'}); });
  await step(800, () => p.keyboard.press('Escape'));
  await cap.stop(1200);
})();
