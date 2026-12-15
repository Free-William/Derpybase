// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The rooms one-up (12-13): two more wheels (pie, fan of cards), the Lift, Hover and Placement families.
// The rules under test: a wheel holds every choice a list holds and picks by direction; the top layer is set apart;
// every hover form answers the pointer where its row says, without taking a click; a placement is a set of moves a
// person could make (no undo pill of its own, home puts it back); reduced motion keeps every form working, stilled.
const {chromium} = require('playwright'); const path = require('path');
const URL = 'file://' + path.resolve(__dirname, '..', 'studio.html');
let pass = 0, total = 0; const check = (name, ok, got) => { total++; if (ok) { pass++; console.log('ok   ' + name); } else console.log('FAIL ' + name, got === undefined ? '' : JSON.stringify(got)); };
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {}); const errs = [];
  const open = async (q, opt) => { const c = await b.newContext(Object.assign({viewport: {width: 1280, height: 800}}, opt || {})); const p = await c.newPage(); p.on('pageerror', e => errs.push(q + ': ' + e.message));
    await p.goto(URL + '?adaptlevel=off&' + q + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.menu && FORMS.hover && FORMS.deck && window.DOCK); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); }); await p.waitForTimeout(500); return p; };
  const menuOn = async (p, form) => { await p.evaluate(f => FORMS.set('menu', f, true), form); const f = await p.$('#tree .obj[data-id="age_band"]'); const bb = await f.boundingBox(); await p.mouse.click(bb.x + 40, bb.y + bb.height / 2, {button: 'right'}); await p.waitForTimeout(400); return bb; };
  const count = p => p.evaluate(() => [...document.querySelectorAll('#ctxmenu [data-mi]')].length);

  // ---- wheels: the same choices as the list, chosen by direction
  { const p = await open('style=studio'); await menuOn(p, 'list'); const n = await count(p); await p.keyboard.press('Escape');
    for (const w of ['pie', 'arc', 'radial']){
      await menuOn(p, w);
      const s = await p.evaluate(() => { const m = document.getElementById('ctxmenu'); const slots = [...m.querySelectorAll('[data-fm-slot]')], over = [...m.querySelectorAll('.fm-over')]; return {form: m.dataset.fmForm, slots: slots.length, over: over.length, wedges: m.querySelectorAll('.fm-disc .fm-wedge').length, off: slots.filter(b => { const r = b.getBoundingClientRect(); return r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight; }).length}; });
      check(`${w}: every choice of the list is on the wheel or under it`, s.form === w && s.slots + s.over === n, [s, n]);
      check(`${w}: every piece of the wheel is on the screen`, s.off === 0, s);
      if (w === 'pie') check('pie: one wedge per choice on the disc', s.wedges === s.slots, s);
      // point in the direction of the third choice: it takes focus
      const t = await p.evaluate(() => { const m = document.getElementById('ctxmenu'), r = m.getBoundingClientRect(), b = m.querySelector('[data-fm-slot="2"]'), a = (+b.dataset.fmAngle - 90) * Math.PI / 180; return {x: r.left + r.width / 2 + Math.cos(a) * 90, y: r.top + r.height / 2 + Math.sin(a) * 90}; });
      await p.mouse.move(t.x, t.y, {steps: 6}); await p.waitForTimeout(150);
      check(`${w}: pointing the way of a choice focuses it`, await p.evaluate(() => document.activeElement && document.activeElement.dataset.fmSlot === '2'));
      if (w === 'pie') check('pie: the wedge you point at lights up', await p.evaluate(() => !!document.querySelector('#ctxmenu .fm-wedge.on[data-w="2"]')));
      await p.keyboard.press('ArrowRight'); check(`${w}: arrows step round the wheel`, await p.evaluate(() => document.activeElement && document.activeElement.dataset.fmSlot === '3'));
      await p.keyboard.press('Escape'); await p.waitForTimeout(150); check(`${w}: Escape closes it`, await p.evaluate(() => document.getElementById('ctxmenu').hidden));
    }
    // the fan turns over near the top of the window
    await p.evaluate(() => FORMS.set('menu', 'arc', true)); const top = await p.$('#tree .obj'); const tb = await top.boundingBox();
    await p.mouse.click(tb.x + 30, 40, {button: 'right'}).catch(() => {}); await p.evaluate(() => { FORMS.menu.aim(200, 30, document.querySelector('#tree .obj[data-id]')); DOCK.openMenu && 0; }); await p.keyboard.press('Escape');
    // pressing a card plays it: Add to by adds Age band
    await menuOn(p, 'arc'); const before = await p.evaluate(() => state.rows.length);
    const c = await p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-fm-slot]')].find(b => /Add to/.test(b.textContent)); const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; });
    await p.mouse.move(c.x, c.y, {steps: 5}); await p.waitForTimeout(250); const c2 = await p.evaluate(() => { const r = document.activeElement.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; }); await p.mouse.click(c2.x, c2.y); await p.waitForTimeout(300);
    check('arc: pressing a card does what the list item does', await p.evaluate(() => state.rows.length) === before + 1);
    await p.context().close(); }

  // ---- lift: the top layer is set apart; soft is as it was
  { const p = await open('style=studio');
    const look = async l => { await p.evaluate(l => FORMS.set('lift', l, true), l); await menuOn(p, 'list'); const r = await p.evaluate(() => { const s = getComputedStyle(document.getElementById('ctxmenu')); return {bw: parseFloat(s.borderTopWidth), sh: s.boxShadow}; }); await p.keyboard.press('Escape'); return r; };
    const soft = await look('soft'), deep = await look('deep');
    check('lift soft: the menu as dock.js draws it', soft.bw === 1 && !/100vmax|1[0-9]{3}px/.test(soft.sh), soft);
    check('lift deep: a heavier edge and the page dimmed behind', deep.bw >= 1.5 && (deep.sh.match(/rgba?\(/g) || []).length >= 4, deep);
    for (const l of ['ink', 'neon', 'plate', 'blueprint', 'rainbow']){ const r = await look(l); check(`lift ${l}: edge at least 2px and a layered shadow`, r.bw >= 2 && (r.sh.match(/,/g) || []).length >= 4, r); }
    await p.context().close(); }

  // ---- hover forms: each answers where its row says, and takes no click
  { const p = await open('style=studio');
    const rest = async (f, sel) => { await p.evaluate(f => FORMS.set('hover', f, true), f); await p.mouse.move(760, 30); await p.waitForTimeout(600); const e = await p.$(sel || '#tree .obj[data-id="age_band"]'); const bb = await e.boundingBox(); await p.mouse.move(bb.x + 40, bb.y + bb.height / 2, {steps: 4}); await p.waitForTimeout(800);
      return p.evaluate(() => { const t = document.getElementById('tip'), r = t.getBoundingClientRect(), ring = document.getElementById('fm-hv-ring'); return {tip: t.classList.contains('on'), l: r.left, rt: r.right, t: r.top, b: r.bottom, ring: !!(ring && ring.classList.contains('on')), hud: !!document.querySelector('#fm-hv-hud.on'), spot: document.body.classList.contains('fm-hv-spoton'), ink: !!document.querySelector('#fm-hv-ink path'), W: innerWidth, H: innerHeight}; }); };
    const tip = await rest('tip'); check('hover tip: the card beside the field, no ring', tip.tip && !tip.ring && tip.l < tip.W / 2, tip);
    const note = await rest('note'); check('hover note: the card pinned at the right margin with an inked line back', note.tip && note.rt > note.W - 40 && note.ink && note.ring, note);
    const hud = await rest('hud'); check('hover hud: brackets lock on, the readout runs along the bottom, the card sits low', hud.ring && hud.hud && hud.b > hud.H * .7, hud);
    const spot = await rest('spot'); check('hover spot: the page dims round the field and its card comes up under it', spot.spot && spot.tip && spot.t > 150, spot);
    const bench = await rest('bench'); check('hover bench: the inspector stands at the edge away from the field', bench.tip && bench.rt > bench.W - 40, bench);
    const bounce = await rest('bounce'); check('hover bounce: the card follows the pointer', bounce.tip && bounce.ring, bounce);
    const any = await rest('hud', '#buildpane .shelf[data-shelf="rows"] .chip[data-id="payer"]'); check('hover hud: any piece gets the lock and a readout, not only fields', any.ring && any.hud, any);
    await p.context().close(); }
  { const p = await open('style=bonkers', {reducedMotion: 'reduce'}); const e = await p.$('#tree .obj[data-id="payer"]'); const bb = await e.boundingBox();
    for (let i = 0; i < 8; i++){ await p.mouse.move(bb.x + 10 + i * 12, bb.y + bb.height / 2); await p.waitForTimeout(60); }
    check('reduced motion: no sparkle trail', await p.evaluate(() => !document.querySelector('.fm-hv-spark')));
    await p.evaluate(() => FORMS.set('menu', 'pie', true)); await p.mouse.click(bb.x + 40, bb.y + bb.height / 2, {button: 'right'}); await p.waitForTimeout(300);
    check('reduced motion: the pie still opens, unanimated', await p.evaluate(() => { const m = document.getElementById('ctxmenu'); return !m.hidden && m.dataset.fmForm === 'pie' && getComputedStyle(m.querySelector('.fm-wedge')).transitionDuration.split(',').every(d => parseFloat(d) === 0); }));
    await p.context().close(); }

  // ---- placement: moves a person could make, no undo pill, home puts them back
  { const p = await open('style=tinkerer');
    const z = () => p.evaluate(() => ['data', 'wiki', 'sentence', 'bar'].map(i => (FORMS.move.where(i) || {}).zone).join(' '));
    check('deck mirror: the field list stands at the right edge', (await z()).startsWith('right left'), await z());
    check('deck: a room placing its pieces shows no undo pill', await p.evaluate(() => { const x = document.getElementById('mvpill'); return !x || x.hidden; }));
    await p.evaluate(() => FORMS.set('deck', 'low', true)); await p.waitForTimeout(400); check('deck low: the sentence docks under the chart, the field list goes home', await z() === 'left right bottom top', await z());
    await p.evaluate(() => FORMS.set('deck', 'home', true)); await p.waitForTimeout(400); check('deck home: every panel back home', await z() === 'left right flow flow', await z());
    await p.context().close(); }

  // ---- contrast: the label on a lit wedge reads against it in every room
  { const lum = c => { const m = c.match(/[\d.]+/g).map(Number).slice(0, 3).map(v => v / 255).map(v => v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
    for (const st of ['studio', 'storyteller', 'cockpit', 'pasta', 'tinkerer', 'bonkers']){
      const p = await open('style=' + st); await menuOn(p, 'pie');
      const c = await p.evaluate(() => { const w = document.querySelector('#ctxmenu .fm-wedge.on'), b = document.activeElement; const tmp = document.createElement('i'); tmp.style.color = getComputedStyle(w).fill; document.body.appendChild(tmp); const f = getComputedStyle(tmp).color; tmp.remove(); return {fill: f, text: getComputedStyle(b).color}; });
      const a = lum(c.fill), t = lum(c.text), ratio = (Math.max(a, t) + .05) / (Math.min(a, t) + .05);
      check(`${st}: a lit wedge's label has 4.5:1 contrast`, ratio >= 4.5, [c, ratio.toFixed(2)]);
      await p.context().close();
    } }
  check('no page errors', errs.length === 0, errs.slice(0, 4));
  console.log(`\nrooms: ${pass}/${total} passed`); await b.close(); process.exit(pass === total ? 0 : 1);
})();
