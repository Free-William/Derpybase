// SPDX-License-Identifier: Apache-2.0
// Records the same Build session in one work style with fixed timing, so six takes can be tiled into one synced clip
// (gallery_rig.sh). Every take does the same three things to the same data: add Age band from a field's own menu,
// add Claims (settled), take one step back. Each does them with the pieces its style grows: the codex, a dealt card,
// the action bar's Undo slot, the drawer's story line, or the page's own buttons where a style grows none of those.
// Run: CHROME=/usr/bin/google-chrome QUERY=style=storyteller TAG=storyteller LABEL="Storybook" node record_rig_gallery.js
const path = require('path');
const {open} = require('./capture');
(async () => {
  const tag = process.env.TAG || 'studio', label = process.env.LABEL || 'Studio as it ships';
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptlevel=off#build';
  const cap = await open(url, {name: 'rig-' + tag, W: 1280, H: 800, settle: 1800});
  const p = cap.page;
  await p.evaluate(label => {
    const w = document.getElementById('welcome'); w && w.remove();
    try { ['derpy-lean', 'derpy-locks', 'derpy-aim'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
    switchTab('build'); window.scrollTo(0, 0);
    // every take starts from the same view: paid amount by payer, as bars
    state.vals = ['paid']; state.rows = ['payer']; state.viz = 'bars'; renderAll(); HIST.stack = HIST.stack.slice(HIST.i); HIST.i = 0;
    const c = document.createElement('div'); c.id = 'reccap'; c.textContent = label;
    c.style.cssText = 'position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99999;background:rgba(18,18,30,.92);color:#fff;font:700 28px/1.2 system-ui,sans-serif;padding:8px 22px;border-radius:14px;box-shadow:0 8px 24px rgba(0,0,0,.3);pointer-events:none';
    document.body.appendChild(c);
  }, label);
  const has = k => p.evaluate(k => !!(window.FORMS.rig && FORMS.rig.pieces().some(x => x.piece === k)), k);
  const FIELD = '#tree .obj[data-id="age_band"]';
  const step = async (ms, fn) => { const t = Date.now(); try { await fn(); } catch (e) { console.log(tag, 'step', e.message, e.stack.split('\n')[1]); } const left = ms - (Date.now() - t); if (left > 0) await cap.wait(left); else console.log(tag, 'step over by', -left, 'ms', fn.toString().slice(0, 60).replace(/\s+/g, ' ')); };
  await cap.move(700, 500, 30);
  await cap.start(); await cap.wait(1000);
  // 1. a field's own menu, in this style's menu form: add Age band
  await step(2400, async () => { const b = await cap.glide(FIELD, {ms: 600}); await p.mouse.click(b.x + b.width * .4, b.y + b.height / 2, {button: 'right'}); });
  await step(1600, () => p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Add to/.test(b.textContent)); b && b.focus(); }));
  await step(1800, () => p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Add to/.test(b.textContent)); b && b.click(); }));
  await step(500, async () => { await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); });
  // 2. add Claims (settled): from the codex, from a dealt card, or from the sentence's own + button
  const codex = await has('codex'), hand = await has('hand');
  await step(5200, async () => {
    if (codex){
      await cap.click('#rg-codexbtn', {ms: 450}); await cap.wait(600);
      const add = await p.$('#rg-codex [data-rgadd="claim_events"]') || await p.$('#rg-codex [data-rgadd]:not([disabled])');
      if (add){ await cap.click(add, {ms: 550}); } await cap.wait(700);
      await cap.click('#rg-codex [data-rgclose]', {ms: 400});
    } else if (hand){
      const i = await p.evaluate(() => { const d = FORMS.rig.deal(); const j = d.findIndex(c => c.id === 'claim_events'); return j < 0 ? 0 : j; });
      const card = await p.$(`#rg-hand [data-rgplay="${i}"]`);
      const b = await card.boundingBox(); await cap.move(b.x + b.width / 2, b.y + 30, 700); await cap.wait(700);
      const b2 = await card.boundingBox(); await cap.move(b2.x + b2.width / 2, b2.y + 50, 200); await cap.wait(300);
      await p.mouse.down(); await cap.wait(60); await p.mouse.up();
    } else {
      const ok = await p.evaluate(() => { const b = [...document.querySelectorAll('#buildpane [data-snapadd]')].find(x => x.dataset.snapadd === 'claim_events' && x.getClientRects().length) || [...document.querySelectorAll('#buildpane [data-snapadd]')].find(x => x.getClientRects().length); if (b) b.id = 'rec-plus'; return !!b; }); if (ok) await cap.click('#rec-plus', {ms: 700});
    }
  });
  // 3. one step back: the action bar's Undo slot, the drawer's story, or the page's own undo
  const hot = await has('hotbar'), drawer = await has('drawer');
  await step(5400, async () => {
    if (hot){ await cap.click('#rg-hotbar [data-rgslot="1"]', {ms: 700}); }
    else if (drawer){ await cap.click('#rg-drawer [data-rgtab]', {ms: 550}); await cap.wait(600); const prev = await p.$('#rg-drawer .rg-dl.now + .rg-dl'); if (prev) await cap.click(prev, {ms: 450}); await cap.wait(600); await cap.click('#rg-drawer [data-rgsize]', {ms: 350}); }
    else { await cap.click('#undo', {ms: 700}); }
  });
  // 4. hover across the sentence and the chart: frames, depth and wiring react
  await step(1600, () => cap.glide('#buildpane .shelf[data-shelf="vals"]', {dx: 160, ms: 700}));
  await step(1600, () => cap.glide('#buildpane .shelf[data-shelf="rows"]', {dx: 420, ms: 700}));
  // 5. down to the chart: rest on a bar
  await step(2600, async () => { await p.evaluate(() => { const v = document.getElementById('vizbox'); v && v.scrollIntoView({block: 'center', behavior: 'smooth'}); }); await cap.wait(900); const r = await p.$('#vizbox rect.dv-bar'); if (r){ const b = await r.boundingBox(); if (b) await cap.move(b.x + b.width / 2, b.y + Math.min(b.height / 2, 20), 700); } });
  await step(900, () => p.evaluate(() => { const c = document.querySelector('.pane.center'); c && c.scrollTo({top: 0, behavior: 'smooth'}); }));
  // 6. the outline's own line for Payer opens its field page where a style has an outline; elsewhere the chip's menu
  await step(2600, async () => {
    if (await has('outline')) await cap.click('#rg-outline [data-rgid="payer"]', {ms: 700});
    else { const b = await cap.glide('#buildpane .shelves .chip[data-id="payer"]', {ms: 700}); await p.mouse.click(b.x + 12, b.y + b.height / 2, {button: 'right'}); }
  });
  await step(600, () => p.keyboard.press('Escape'));
  await cap.stop(1400);
})();
