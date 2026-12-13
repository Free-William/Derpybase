// SPDX-License-Identifier: Apache-2.0
// Records the same Build session in one work style with fixed timing, so six takes can be tiled into one synced clip
// (gallery_rig.sh). Every take does the same things to the same data: rest on a field, add Age band from that field's
// own menu, add Claims (settled), take one step back, rest on a bar and open the bar's menu. Each does them with the pieces its style grows: the codex, a dealt card,
// the action bar's Undo slot, the drawer's story line, or the page's own buttons where a style grows none of those.
// Run: CHROME=/usr/bin/google-chrome QUERY=style=storyteller TAG=storyteller LABEL="Storybook" node record_rig_gallery.js
const path = require('path');
const {open} = require('./capture');
(async () => {
  const tag = process.env.TAG || 'studio', label = process.env.LABEL || 'Studio as it ships', sub = process.env.SUB || '';
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptlevel=off#build';
  const cap = await open(url, {name: 'rig-' + tag, W: 1280, H: 800, settle: 1800});
  const p = cap.page;
  await p.evaluate(([label, sub]) => {
    const w = document.getElementById('welcome'); w && w.remove();
    try { ['derpy-lean', 'derpy-locks', 'derpy-aim'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
    switchTab('build'); window.scrollTo(0, 0);
    // every take starts from the same view: paid amount by payer, as bars
    state.vals = ['paid']; state.rows = ['payer']; state.viz = 'bars'; renderAll(); HIST.stack = HIST.stack.slice(HIST.i); HIST.i = 0;
    const c = document.createElement('div'); c.id = 'reccap'; c.textContent = label; if (sub){ const s = document.createElement('small'); s.textContent = sub; s.style.cssText = 'display:block;font:600 17px/1.25 system-ui,sans-serif;opacity:.9;margin-top:2px'; c.appendChild(s); }
    c.style.cssText = 'position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99999;background:rgba(18,18,30,.92);color:#fff;font:700 28px/1.2 system-ui,sans-serif;padding:6px 20px 7px;border-radius:14px;text-align:center;box-shadow:0 8px 24px rgba(0,0,0,.3);pointer-events:none';
    document.body.appendChild(c);
  }, [label, sub]);
  const has = k => p.evaluate(k => !!(window.FORMS.rig && FORMS.rig.pieces().some(x => x.piece === k)), k);
  const FIELD = '#tree .obj[data-id="age_band"]';
  const step = async (ms, fn) => { const t = Date.now(); try { await fn(); } catch (e) { console.log(tag, 'step', e.message, e.stack.split('\n')[1]); } const left = ms - (Date.now() - t); if (left > 0) await cap.wait(left); else console.log(tag, 'step over by', -left, 'ms', fn.toString().slice(0, 60).replace(/\s+/g, ' ')); };
  // point at a menu item by its words and press it, the way this style's menu is used: a wheel or a fan is pointed at
  // (the wedge or card under the pointer takes focus), a palette is typed into, a list or tiles are pressed
  const spot = re => p.evaluate(re => { const L = [...document.querySelectorAll('#ctxmenu [data-mi]')].filter(b => b.getClientRects().length && !b.hidden); const b = L.find(b => new RegExp(re, 'i').test(b.textContent)); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, form: document.getElementById('ctxmenu').dataset.fmForm}; }, re);
  async function choose(re, typed, press){
    const at = await spot(re); if (!at) { console.log(tag, 'no item', re); return; }
    if (at.form === 'palette' && typed){ for (const ch of typed){ await p.keyboard.type(ch); await cap.wait(110); } await cap.wait(500); if (press) await p.keyboard.press('Enter'); return; }
    await cap.move(at.x, at.y, at.form === 'list' || at.form === 'tiles' ? 520 : 680); await cap.wait(press ? 650 : 1100);
    if (press){ const again = await spot(re) || at; await cap.move(again.x, again.y, 80); await p.mouse.down(); await cap.wait(60); await p.mouse.up(); }
  }
  await cap.move(640, 420, 30);
  await cap.start(); await cap.wait(700);
  // 1. rest on a field in the list: this style's hover answers (a card, a margin note, a heads-up lock, a spotlight,
  //    an inspector, a bubble), wherever the style keeps the list
  await step(2600, () => cap.glide(FIELD, {ms: 650}));
  // 2. the same field's own menu, in this style's menu form: add Age band
  await step(1300, async () => { const b = await cap.glide(FIELD, {ms: 250}); await p.mouse.click(b.x + b.width * .4, b.y + b.height / 2, {button: 'right'}); });
  await step(3000, () => choose('Add to', 'add', true));
  await step(400, async () => { await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); });
  // 3. add Claims (settled): from the codex, from a dealt card, or from the sentence's own + button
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
  // 4. one step back: the action bar's Undo slot, the drawer's story, or the page's own undo
  const hot = await has('hotbar'), drawer = await has('drawer');
  await step(5700, async () => {
    if (hot){ await cap.click('#rg-hotbar [data-rgslot="1"]', {ms: 700}); }
    else if (drawer){ await cap.click('#rg-drawer [data-rgtab]', {ms: 550}); await cap.wait(600); const prev = await p.$('#rg-drawer .rg-dl.now + .rg-dl'); if (prev) await cap.click(prev, {ms: 450}); await cap.wait(600); await cap.click('#rg-drawer [data-rgsize]', {ms: 350}); }
    else { await cap.click('#undo', {ms: 700}); }
  });
  // 5. across the sentence: frames, depth, reticles and wiring react to the pointer
  await step(1700, () => cap.glide('#buildpane .shelf[data-shelf="rows"] .chip[data-id="payer"]', {ms: 650}));
  // 6. down to the chart: rest on a bar, then the bar's own menu, pointed at but not pressed
  let bar = null;
  await step(2500, async () => { await p.evaluate(() => { const v = document.getElementById('vizbox'); v && v.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }); await cap.wait(500); const r = await p.$$('#vizbox rect.dv-bar'); const e = r[r.length - 1] || r[0]; if (e){ bar = await e.boundingBox(); if (bar) await cap.move(bar.x + bar.width / 2, bar.y + Math.min(bar.height / 2, 30), 650); } });
  await step(3600, async () => { if (!bar) return; await p.mouse.click(bar.x + bar.width / 2, bar.y + Math.min(bar.height / 2, 30), {button: 'right'}); await cap.wait(500); await choose('Keep only', 'keep', false); });
  await step(500, async () => { await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); });
  await step(700, () => p.evaluate(() => { const c = document.querySelector('.pane.center'); c && c.scrollTo({top: 0, behavior: 'smooth'}); }));
  // 7. the outline's own line for Payer opens its field page where a style has an outline; elsewhere the chip's menu
  await step(2600, async () => {
    if (await has('outline')) await cap.click('#rg-outline [data-rgid="payer"]', {ms: 700});
    else { const b = await cap.glide('#buildpane .shelves .chip[data-id="payer"]', {ms: 700}); await p.mouse.click(b.x + 12, b.y + b.height / 2, {button: 'right'}); }
  });
  await step(600, () => p.keyboard.press('Escape'));
  // 8. the point of the clip: this room is only a handful of cells in one row. The card lists the cells of this style's
  //    row in feel/work_styles.csv that differ from Studio's own row, read from the page's rows, not typed here
  await step(4600, () => p.evaluate(style => {
    const R = window.FEEL_ROWS.work_styles, base = R.find(r => r.style === 'studio'), me = R.find(r => r.style === style) || base;
    const skip = new Set(['style', 'name', 'suits']), diff = Object.keys(base).filter(k => !skip.has(k) && me[k] !== base[k]);
    const c = document.createElement('div'); c.id = 'recrows';
    c.style.cssText = 'position:fixed;left:50%;top:54%;transform:translate(-50%,-50%);z-index:99998;width:min(1080px,92vw);background:rgba(14,14,24,.96);color:#f4f4fa;border:3px solid #fff;border-radius:16px;box-shadow:0 0 0 100vmax rgba(0,0,0,.45),0 30px 80px rgba(0,0,0,.7);padding:22px 30px;font:600 25px/1.35 ui-monospace,SFMono-Regular,Menlo,monospace;pointer-events:none;opacity:0;transition:opacity .35s';
    c.innerHTML = `<div style="font:700 30px/1.2 system-ui,sans-serif;margin-bottom:12px">${diff.length ? `${diff.length} cells in one row` : 'The row every room starts from'}<span style="display:block;font:500 21px/1.3 system-ui,sans-serif;opacity:.75;margin-top:4px">feel/work_styles.csv · ${FORMS.esc(style)} ${diff.length ? 'vs studio' : ''}</span></div>`
      + `<div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 36px">${(diff.length ? diff : ['menu', 'hover', 'lift', 'deck', 'shell', 'rig']).map(k => `<div><span style="color:#9fa0c0">${FORMS.esc(k)}</span> ${diff.length ? `<s style="opacity:.55">${FORMS.esc(base[k])}</s> → ` : ''}<b style="color:#ffd23f">${FORMS.esc(me[k])}</b></div>`).join('')}</div>`
      + `<div style="font:500 21px/1.3 system-ui,sans-serif;opacity:.8;margin-top:14px">Same data, same answer. No code changed.</div>`;
    document.body.appendChild(c); requestAnimationFrame(() => { c.style.opacity = '1'; });
  }, tag));
  await cap.stop(1400);
})();
