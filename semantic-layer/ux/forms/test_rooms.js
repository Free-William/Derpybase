// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The rooms one-up (12-13): two more wheels (pie, fan of cards), the Lift, Hover and Placement families.
// The rules under test: a wheel holds every choice a list holds and picks by direction; the top layer is set apart;
// every hover form answers the pointer where its row says, without taking a click; a placement is a set of moves a
// person could make (no undo pill of its own, home puts it back); reduced motion keeps every form working, stilled.
const {chromium} = require('playwright'); const path = require('path'); const fs = require('fs');
const PAGE_PATH = path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
const URL = 'file://' + PAGE_PATH;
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

  // ---- C33 + B41 regressions: one check per defect
  const parseRGB = s => {
    if (!s) return null;
    let m = String(s).match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/i);
    if (m) return {r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4]};
    m = String(s).match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\s*\)/i);
    if (m) return {r: +m[1] * 255, g: +m[2] * 255, b: +m[3] * 255, a: m[4] === undefined ? 1 : +m[4]};
    return null;
  };
  const contrastOf = (fgStr, bgStr, opacity = 1) => {
    const fg0 = parseRGB(fgStr), bg = parseRGB(bgStr); if (!fg0 || !bg) return null;
    const a = fg0.a * opacity, fg = {r: fg0.r * a + bg.r * (1 - a), g: fg0.g * a + bg.g * (1 - a), b: fg0.b * a + bg.b * (1 - a)};
    const L = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
    const l1 = L(fg), l2 = L(bg); return +((Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05)).toFixed(2);
  };
  const overlapArea = (a, b) => !a || !b ? 0 : Math.round(Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)));

  // D1 + B41: style-only URLs and style+form.* URLs must never pollute localStorage or mirror default studio.html
  {
    const readStore = p => p.evaluate(() => ({style: localStorage.getItem('derpy-style'), move: localStorage.getItem('derpy-move'), forms: localStorage.getItem('derpy-forms'), feel: localStorage.getItem('derpy-feel'), adapt: localStorage.getItem('derpy-adapt')}));
    // style-only URL (B41: without any form.* override that would previously mask forms.js persistence)
    const c1 = await b.newContext({viewport: {width: 1280, height: 800}}); const p1 = await c1.newPage(); p1.on('pageerror', e => errs.push('D1-style-only: ' + e.message));
    await p1.goto(URL + '?style=tinkerer#build'); await p1.waitForFunction(() => window.FORMS && FORMS.deck && FORMS.move && window.FEEL); await p1.waitForTimeout(500);
    const s1 = await readStore(p1);
    check('D1/B41: ?style=tinkerer (style-only URL) writes no localStorage', Object.values(s1).every(v => v === null), s1);
    await p1.goto(URL + '#build'); await p1.waitForFunction(() => window.FORMS && FORMS.deck && FORMS.move && window.FEEL); await p1.waitForTimeout(500);
    const defAfter = await p1.evaluate(() => ({deck: FORMS.get('deck'), theme: FEEL.theme, dataZone: (FORMS.move.where('data') || {}).zone, mvdata: document.body.dataset.mvdata || null}));
    check('D1: plain studio.html after ?style=tinkerer stays unmirrored Studio default', defAfter.deck === 'home' && defAfter.theme === 'studio' && defAfter.dataZone === 'left' && defAfter.mvdata === null, defAfter);
    await c1.close();
    // B41: style + valid form.hover override & style + invalid form.hover override
    for (const [label, qs, wantHover] of [['valid form.hover override', '?style=tinkerer&form.hover=note#build', 'note'], ['invalid form.hover override', '?style=tinkerer&form.hover=bogus#build', 'bench']]){
      const c2 = await b.newContext({viewport: {width: 1280, height: 800}}); const p2 = await c2.newPage(); p2.on('pageerror', e => errs.push('B41: ' + e.message));
      await p2.goto(URL + qs); await p2.waitForFunction(() => window.FORMS && FORMS.deck && FORMS.move && window.FEEL); await p2.waitForTimeout(450);
      const st = await readStore(p2), hv = await p2.evaluate(() => FORMS.get('hover'));
      check(`B41: ?style=tinkerer with ${label} writes no localStorage and resolves hover=${wantHover}`, Object.values(st).every(v => v === null) && hv === wantHover, {st, hv});
      await c2.close();
    }
    // pre-existing saved settings survive a ?style=tinkerer preview untouched
    const c3 = await b.newContext({viewport: {width: 1280, height: 800}}); const p3 = await c3.newPage(); p3.on('pageerror', e => errs.push('D1-preserve: ' + e.message));
    await p3.goto(URL + '#build'); await p3.waitForFunction(() => window.FORMS && FORMS.move && window.FEEL && window.ADAPT);
    await p3.evaluate(() => { FEEL.setTheme('paper'); FORMS.set('menu', 'tiles', true); FORMS.move.place('sentence', 'top', 0, {quiet: true}); ADAPT.setWorkspace('classic', true); });
    const before = await readStore(p3);
    await p3.goto(URL + '?style=tinkerer#build'); await p3.waitForFunction(() => window.FORMS && FORMS.deck && FORMS.move && window.FEEL); await p3.waitForTimeout(500);
    const after = await readStore(p3);
    check('D1: ?style=tinkerer leaves pre-existing saved localStorage intact', JSON.stringify(before) === JSON.stringify(after), {before, after});
    await c3.close();
  }

  // M1, M2, M3: arc overflow on-screen, top-edge arcdown bounds, away-from-fan cone guard
  {
    const p = await open('style=studio'); await p.evaluate(() => FORMS.set('menu', 'arc', true));
    const m1 = await p.evaluate(async () => {
      const wait = ms => new Promise(r => setTimeout(r, ms));
      let best = null, maxOver = 0;
      for (const o of [...document.querySelectorAll('#tree .obj[data-id], #buildpane .shelf .chip[data-id]')].slice(0, 24)){
        const r = o.getBoundingClientRect(); if (!r.width || r.top < 120 || r.bottom > innerHeight - 40) continue;
        const cy = Math.max(420, Math.min(innerHeight - 60, r.top + 8));
        FORMS.menu.aim(r.left + 80, cy, o); o.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 2, clientX: r.left + 80, clientY: cy}));
        await wait(60); const m = document.getElementById('ctxmenu'), over = [...m.querySelectorAll('.fm-over')];
        if (over.length > maxOver){ maxOver = over.length; best = {over: over.length, off: over.filter(b => { const q = b.getBoundingClientRect(); return q.top < 0 || q.bottom > innerHeight || q.left < 0 || q.right > innerWidth; }).length}; }
        DOCK.closeMenu && DOCK.closeMenu(true); await wait(20);
      }
      return best;
    });
    check('M1: arc overflow (.fm-over) items stay on screen', !!(m1 && m1.over > 0 && m1.off === 0), m1);
    const m2 = await p.evaluate(async () => {
      const o = document.querySelector('#tree .obj[data-id]');
      FORMS.menu.aim(140, 40, o); o.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 2, clientX: 140, clientY: 40}));
      await new Promise(r => setTimeout(r, 80));
      const m = document.getElementById('ctxmenu'), hub = m.querySelector('.fm-hub').getBoundingClientRect();
      const off = el => { const q = el.getBoundingClientRect(); return q.top < 0 || q.bottom > innerHeight || q.left < 0 || q.right > innerWidth; };
      return {arcdown: m.classList.contains('fm-arcdown'), offHub: off(m.querySelector('.fm-hub')), offSlots: [...m.querySelectorAll('[data-fm-slot]')].filter(off).length, offOver: [...m.querySelectorAll('.fm-over')].filter(off).length, hubTop: Math.round(hub.top)};
    });
    check('M2: arc near top edge keeps hub, cards and overflow on screen', m2.arcdown && !m2.offHub && m2.offSlots === 0 && m2.offOver === 0, m2);
    await p.keyboard.press('Escape'); await menuOn(p, 'arc');
    const m3 = await p.evaluate(() => { const m = document.getElementById('ctxmenu'), r = m.getBoundingClientRect(); const hit = FORMS.menu.point(r.left + r.width / 2, r.top + r.height / 2 + 140); return hit ? hit.dataset.fmSlot : null; });
    check('M3: arc point() returns null when pointing straight down away from fan', m3 === null, m3);
    await p.context().close();
  }

  // M4: pie disabled focused wedge contrast >= 4.5:1 across all 6 rooms
  {
    const ratios = [];
    for (const st of ['studio', 'storyteller', 'cockpit', 'pasta', 'tinkerer', 'bonkers']){
      const p = await open('style=' + st); await p.evaluate(() => FORMS.set('menu', 'pie', true));
      const probe = await p.evaluate(async () => {
        const wait = ms => new Promise(r => setTimeout(r, ms));
        for (const el of [...document.querySelectorAll('#tree .obj[data-id], #buildpane .shelf .chip[data-id]')].slice(0, 24)){
          const r = el.getBoundingClientRect(); if (!r.width || r.top < 100 || r.bottom > innerHeight - 100) continue;
          FORMS.menu.aim(r.left + 40, r.top + r.height / 2, el); el.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 2, clientX: r.left + 40, clientY: r.top + r.height / 2}));
          await wait(300); const dis = document.querySelector('#ctxmenu [data-fm-slot][aria-disabled="true"]');
          if (dis){ dis.focus(); await wait(200); const w = document.querySelector('#ctxmenu .fm-wedge.on'); const tmp = document.createElement('i'); tmp.style.color = getComputedStyle(w).fill; document.body.appendChild(tmp); const fill = getComputedStyle(tmp).color; tmp.remove(); const cs = getComputedStyle(dis); return {off: w.classList.contains('off'), fill, color: cs.color, opacity: parseFloat(cs.opacity)}; }
          DOCK.closeMenu && DOCK.closeMenu(true); await wait(20);
        }
        return null;
      });
      if (probe) ratios.push({st, off: probe.off, cr: contrastOf(probe.color, probe.fill, probe.opacity)});
      await p.context().close();
    }
    check('M4: pie disabled focused wedge keeps >= 4.5:1 contrast in all 6 rooms', ratios.length === 6 && ratios.every(r => r.off && r.cr >= 4.5), ratios);
  }

  // M5 & M6: lean=pull satellites survive pointer travel on pie & radial, and pie defines --fm-menu-radius
  {
    let tested = 0, survived = 0, pieRadOk = false;
    for (const [st, menuForm] of [['cockpit', 'pie'], ['bonkers', 'radial']]){
      const p = await open('style=' + st);
      const dim = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(x => { const f = FB[x.dataset.id], r = x.getBoundingClientRect(); return f && f.role === 'dimension' && !state.rows.includes(x.dataset.id) && !state.filters.includes(x.dataset.id) && r.top > 180 && r.bottom < innerHeight - 180; }); return o ? o.dataset.id : null; });
      if (dim){
        const el = await p.$(`#tree .obj[data-id="${dim}"]`), bb = await el.boundingBox();
        await p.mouse.click(bb.x + 60, bb.y + bb.height / 2, {button: 'right'}); await p.waitForTimeout(300);
        await p.evaluate(() => { const btn = [...document.querySelectorAll('#ctxmenu [data-fm-slot]')].find(x => /Add to by/i.test(x.textContent)); btn && btn.focus(); }); await p.waitForTimeout(350);
        const info = await p.evaluate(() => {
          const m = document.getElementById('ctxmenu'), a = document.activeElement, ar = a ? a.getBoundingClientRect() : null, mr = m.getBoundingClientRect();
          const cx = mr.left + mr.width / 2, cy = mr.top + mr.height / 2;
          const sats = [...m.querySelectorAll('.fm-sat .fm-then')].map(s => { const r = s.getBoundingClientRect(); return {t: s.textContent.trim(), x: r.left + r.width / 2, y: r.top + r.height / 2, d: Math.round(Math.hypot(r.left + r.width / 2 - cx, r.top + r.height / 2 - cy))}; });
          return {slot: a ? a.dataset.fmSlot : null, sx: ar ? ar.left + ar.width / 2 : 0, sy: ar ? ar.top + ar.height / 2 : 0, sats, rad: getComputedStyle(m).getPropertyValue('--fm-menu-radius').trim(), outer: +FORMS.token('menu', 'outer', 0)};
        });
        if (menuForm === 'pie') pieRadOk = info.rad !== '' && info.sats.length > 0 && Math.min(...info.sats.map(s => s.d)) > info.outer + 24;
        for (const sat of info.sats.slice(0, 1)){
          tested++; await p.mouse.move(info.sx, info.sy);
          await p.evaluate(sl => { const btn = document.querySelector(`#ctxmenu [data-fm-slot="${sl}"]`); btn && btn.focus(); }, info.slot); await p.waitForTimeout(260);
          await p.mouse.move(sat.x, sat.y, {steps: 10}); await p.waitForTimeout(220);
          if (await p.evaluate(txt => [...document.querySelectorAll('#ctxmenu .fm-sat .fm-then')].some(s => s.textContent.trim() === txt), sat.t)) survived++;
        }
      }
      await p.context().close();
    }
    check('M5: lean=pull satellites survive pointermove on pie and radial', tested === 2 && survived === 2, {tested, survived});
    check('M6: pie defines --fm-menu-radius and places satellites outside the disc', pieRadOk);
  }

  // L1, L2, L3: lift scrim/glow/border survive box=bevel/notch/sketch and depth=block in real rooms
  {
    const liftRoom = async (st, menu) => {
      const p = await open('style=' + st); await menuOn(p, menu);
      const r = await p.evaluate(() => { const cs = getComputedStyle(document.getElementById('ctxmenu')); return {scrim: /1[0-9]{3}px|100vmax|9999px/.test(cs.boxShadow), clip: cs.clipPath, bi: cs.borderImageSource}; });
      await p.context().close(); return r;
    };
    const l1 = await liftRoom('tinkerer', 'tiles'), l2 = await liftRoom('cockpit', 'list'), l3s = await liftRoom('storyteller', 'list'), l3b = await liftRoom('bonkers', 'list');
    check('L1: tinkerer (box=bevel + depth=block + lift=blueprint) keeps lift scrim', l1.scrim, l1);
    check('L2: cockpit (box=notch + depth=block + lift=neon) keeps lift scrim without clip-path', l2.scrim && l2.clip === 'none', l2);
    check('L3: storyteller and bonkers (box=sketch + lift=ink/rainbow) clear sketch border-image on lifted menus', l3s.bi === 'none' && l3b.bi === 'none', {l3s, l3b});
  }

  // H1-H8: hover forms in mirrored/dark rooms, contextmenu/Escape/tab dismissal, bounce reachability, bench cleanup, keyboard focus
  {
    // H1: storyteller mirrored deck flips hover=note to left margin
    const p1 = await open('style=storyteller'); await p1.mouse.move(600, 30); await p1.waitForTimeout(250);
    const e1 = await p1.$('#tree .obj[data-id="age_band"]'), b1 = await e1.boundingBox();
    await p1.mouse.move(b1.x + 40, b1.y + b1.height / 2, {steps: 4}); await p1.waitForTimeout(800);
    const h1 = await p1.evaluate(() => {
      const tip = document.getElementById('tip'), tree = document.getElementById('tree'), out = document.getElementById('rg-outline'), path = document.querySelector('#fm-hv-ink path');
      const d = path ? path.getAttribute('d') : '', m0 = d.match(/^M([\d.-]+)/), m1 = d.match(/,\s*([\d.-]+)\s+[\d.-]+$/);
      return {on: tip.classList.contains('on'), left: document.body.classList.contains('fm-hv-noteleft'), tr: tip.getBoundingClientRect().toJSON(), treer: tree.getBoundingClientRect().toJSON(), outr: out && !out.hidden ? out.getBoundingClientRect().toJSON() : null, x0: m0 ? +m0[1] : null, x1: m1 ? +m1[1] : null};
    });
    check('H1: storyteller (deck=mirror + hover=note) flips note left with 0 tree/outline overlap and forward ink line', h1.on && h1.left && overlapArea(h1.tr, h1.treer) === 0 && overlapArea(h1.tr, h1.outr) === 0 && h1.x0 > h1.x1, h1);
    await p1.context().close();

    // H2: hover=note dark theme contrast + H7 keyboard focus + H8 tab switch cleanup
    const p2 = await open('style=cockpit');
    await p2.mouse.move(2, 2); await p2.waitForTimeout(150);
    await p2.evaluate(() => document.querySelector('#tree .obj[data-id="age_band"]').focus()); await p2.waitForTimeout(300);
    const h7 = await p2.evaluate(() => ({ring: !!(document.getElementById('fm-hv-ring') && document.getElementById('fm-hv-ring').classList.contains('on')), hud: !!document.querySelector('#fm-hv-hud.on')}));
    check('H7: hover=hud activates on keyboard focus without pointer', h7.ring && h7.hud, h7);
    const ch = await p2.$('#buildpane .shelf .chip[data-id]');
    if (ch){ const cbb = await ch.boundingBox(); await p2.mouse.move(cbb.x + 15, cbb.y + 10, {steps: 3}); await p2.waitForTimeout(350); await p2.click('#tabs button[data-tab="dash"]'); await p2.waitForTimeout(250); }
    const h8 = await p2.evaluate(() => ({ring: !!(document.getElementById('fm-hv-ring') && document.getElementById('fm-hv-ring').classList.contains('on')), hud: !!document.querySelector('#fm-hv-hud.on')}));
    check('H8: switching tab clears stale hover=hud overlay', !h8.ring && !h8.hud, h8);
    await p2.evaluate(() => { switchTab('build'); FORMS.set('hover', 'note', true); }); await p2.waitForTimeout(250);
    const e2 = await p2.$('#tree .obj[data-id="age_band"]'), b2 = await e2.boundingBox();
    await p2.mouse.move(b2.x + 40, b2.y + b2.height / 2, {steps: 4}); await p2.waitForTimeout(800);
    const h2 = await p2.evaluate(() => {
      const tip = document.getElementById('tip'), path = document.querySelector('#fm-hv-ink path');
      const cols = [...tip.querySelectorAll('*')].filter(x => x.textContent.trim() && x.offsetParent).slice(0, 12).map(x => getComputedStyle(x).color);
      return {on: tip.classList.contains('on'), bodyBg: getComputedStyle(document.body).backgroundColor, tipBg: getComputedStyle(tip).backgroundColor, ink: path ? getComputedStyle(path).stroke : null, cols};
    });
    const inkCR = contrastOf(h2.ink, h2.bodyBg), minTxt = Math.min(...h2.cols.map(c => contrastOf(c, h2.tipBg)).filter(Boolean));
    check('H2: hover=note on dark theme keeps ink >= 3:1 and note text >= 4.5:1', h2.on && inkCR >= 3 && minTxt >= 4.5, {inkCR, minTxt});
    await p2.context().close();

    // H3: hover=spot clears on contextmenu even when pointer does not leave the target
    const p3 = await open('style=pasta');
    await p3.evaluate(() => { const f = document.querySelector('#tree .obj[data-id="age_band"]'); FORMS.hover.show(f); f.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 0, clientX: 0, clientY: 0})); }); await p3.waitForTimeout(200);
    const h3 = await p3.evaluate(() => ({open: !document.getElementById('ctxmenu').hidden, spot: document.body.classList.contains('fm-hv-spoton'), ring: !!(document.getElementById('fm-hv-ring') && document.getElementById('fm-hv-ring').classList.contains('on'))}));
    check('H3: hover=spot clears scrim when context menu opens', h3.open && !h3.spot && !h3.ring, h3);
    await p3.context().close();

    // H4: WCAG 1.4.13 Escape dismisses every non-tip hover form
    const p4 = await open('style=studio'); const stuck = [];
    for (const hv of ['note', 'hud', 'spot', 'bench', 'bounce']){
      await p4.evaluate(f => FORMS.set('hover', f, true), hv); await p4.mouse.move(700, 30); await p4.waitForTimeout(120);
      const e4 = await p4.$('#tree .obj[data-id="age_band"]'), b4 = await e4.boundingBox();
      await p4.mouse.move(b4.x + 40, b4.y + b4.height / 2, {steps: 4}); await p4.waitForTimeout(700);
      await p4.keyboard.press('Escape'); await p4.waitForTimeout(120);
      const left = await p4.evaluate(() => !!(document.querySelector('#fm-hv-ring.on, #fm-hv-hud.on, #fm-hv-bench.on, #fm-hv-bubble.on, #fm-hv-ink path, #tip.on') || document.body.classList.contains('fm-hv-spoton')));
      if (left) stuck.push(hv);
    }
    check('H4: Escape dismisses hover overlays across note/hud/spot/bench/bounce', stuck.length === 0, stuck);
    await p4.context().close();

    // H5: bonkers hover=bounce #tip stays reachable by pointer
    const p5 = await open('style=bonkers'); const e5 = await p5.$('#tree .obj[data-id="age_band"]'), b5 = await e5.boundingBox();
    await p5.mouse.move(b5.x + 40, b5.y + b5.height / 2, {steps: 4}); await p5.waitForTimeout(800);
    const t0 = await p5.evaluate(() => { const t = document.getElementById('tip'); return {on: t.classList.contains('on'), r: t.getBoundingClientRect().toJSON()}; });
    let hitTip = false;
    if (t0.on){ await p5.mouse.move(t0.r.left + 30, t0.r.top + 30, {steps: 8}); await p5.waitForTimeout(120);
      hitTip = await p5.evaluate(({x, y}) => { const t = document.getElementById('tip'), at = document.elementFromPoint(x, y); return !!(t && at && t.contains(at)); }, {x: t0.r.left + 30, y: t0.r.top + 30}); }
    check('H5: bonkers (hover=bounce) keeps #tip reachable instead of chasing away', t0.on && hitTip, {t0, hitTip});
    await p5.context().close();

    // H6: hover=bench clears stale fm-hv-benchleft on switch and avoids dual inspector overlap
    const p6 = await open('style=tinkerer'); const e6 = await p6.$('#tree .obj[data-id="age_band"]'), b6 = await e6.boundingBox();
    await p6.mouse.move(b6.x + 40, b6.y + b6.height / 2, {steps: 4}); await p6.waitForTimeout(700);
    const staleLeft = await p6.evaluate(() => { FORMS.set('hover', 'tip', true); return document.body.classList.contains('fm-hv-benchleft'); });
    await p6.evaluate(() => FORMS.set('hover', 'bench', true));
    await p6.mouse.move(b6.x + 40, b6.y + b6.height / 2, {steps: 3}); await p6.waitForTimeout(700);
    const btn6 = await p6.$('#fmopen'), bb6 = await btn6.boundingBox();
    await p6.mouse.move(bb6.x + 10, bb6.y + 10, {steps: 2}); await p6.waitForTimeout(250);
    const dual = await p6.evaluate(() => { const t = document.getElementById('tip'), bn = document.getElementById('fm-hv-bench'); return {ton: !!(t && t.classList.contains('on')), bon: !!(bn && bn.classList.contains('on'))}; });
    check('H6: hover=bench clears fm-hv-benchleft on form switch and hides #tip when non-field inspector opens', !staleLeft && !(dual.ton && dual.bon), {staleLeft, dual});
    await p6.context().close();
  }

  // D2-D7 & X1: layout collisions, room-switch lock ordering, hold.js quote escaping, in-app feel-calm
  {
    // D2: tinkerer left hotbar clears chart & shelves
    const pt = await open('style=tinkerer');
    const d2 = await pt.evaluate(() => { const r = el => el && !el.hidden ? el.getBoundingClientRect().toJSON() : null; return {hb: r(document.getElementById('rg-hotbar')), vb: r(document.getElementById('vizbox')), sh: r(document.querySelector('#buildpane > .shelves'))}; });
    check('D2: tinkerer left hotbar does not overlap chart or shelves', d2.hb && overlapArea(d2.hb, d2.vb) === 0 && overlapArea(d2.hb, d2.sh) === 0, d2);
    await pt.context().close();

    // D3, D4, X1: bonkers dealt hand above bottom shelves, mirrored rainbow rivers, in-app FEEL.setLess(true)
    const pb = await open('style=bonkers');
    const d34 = await pb.evaluate(() => {
      const sh = document.querySelector('#buildpane > .shelves').getBoundingClientRect().toJSON();
      const cards = [...document.querySelectorAll('#rg-hand .rg-card')].map(c => c.getBoundingClientRect().toJSON());
      const filt = document.getElementById('sh-filters') || document.getElementById('sh-rows'), fr = filt.getBoundingClientRect();
      const hit = document.elementFromPoint(fr.left + fr.width / 2, fr.top + fr.height / 2);
      const tr = document.getElementById('tree').getBoundingClientRect();
      const x0s = [...document.querySelectorAll('#rg-wires path.rg-river')].map(x => +(x.getAttribute('d') || '').replace(/^M([\d.-]+).*/, '$1')).filter(n => !isNaN(n));
      return {sh, cards, blocked: !!(hit && hit.closest && hit.closest('#rg-hand')), wrongEdge: x0s.filter(x => x > tr.left + tr.width * .5).length, rivers: x0s.length};
    });
    check('D3: bonkers dealt hand does not overlap or block bottom-docked shelves', d34.cards.reduce((s, r) => s + overlapArea(r, d34.sh), 0) === 0 && !d34.blocked, d34);
    check('D4: bonkers rainbow rivers anchor to left edge of mirrored tree', d34.rivers > 0 && d34.wrongEdge === 0, d34);
    await pb.evaluate(() => FEEL.setLess(true)); await pb.waitForTimeout(150); await menuOn(pb, 'pie');
    const x1 = await pb.evaluate(() => { const w = document.querySelector('#ctxmenu .fm-wedge'), s = document.querySelector('#buildpane .shelf'); return {calm: document.body.classList.contains('feel-calm'), w0: getComputedStyle(w).transitionDuration.split(',').every(d => parseFloat(d) === 0), s0: getComputedStyle(s).transitionDuration.split(',').every(d => parseFloat(d) === 0)}; });
    check('X1: in-app FEEL.setLess(true) stills pie wedge and depth=tilt shelf transitions', x1.calm && x1.w0 && x1.s0, x1);
    await pb.context().close();

    // D5, D6, D7: cockpit at 1440x900, locked panel:bar room-switch, hold.js CSS.escape on quoted tile title
    const pc = await open('style=cockpit', {viewport: {width: 1440, height: 900}});
    const d5 = await pc.evaluate(() => {
      const out = document.getElementById('rg-outline'), ad = document.getElementById('adbar'), vb = document.getElementById('vizbox'), bar = document.querySelector('#buildpane > .bar');
      return {outr: out && !out.hidden ? out.getBoundingClientRect().toJSON() : null, adr: ad && ad.getClientRects().length ? ad.getBoundingClientRect().toJSON() : null, vizW: Math.round(vb.getBoundingClientRect().width), side: !!(bar && bar.dataset.mvz === 'beside-right')};
    });
    check('D5: cockpit at 1440x900 keeps deck=side, chart >= 400px, and 0 outline/adbar overlap', d5.side && d5.vizW >= 400 && overlapArea(d5.outr, d5.adr) === 0, d5);
    const d6 = await pc.evaluate(async () => {
      FORMS.hold.toggle('panel:bar', true); FEEL.setStyle('studio'); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      FEEL.setStyle('cockpit'); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      return {zone: (FORMS.move.where('bar') || {}).zone, locked: FORMS.hold.locked('bar')};
    });
    check('D6: cockpit places locked panel:bar into beside-right before re-locking on room return', d6.zone === 'beside-right' && d6.locked, d6);
    const d7 = await pc.evaluate(() => {
      if (!state.dash || !state.dash.length) return {threw: false, kept: true};
      state.dash[0].title = 'Q1 "Net" Spend'; switchTab('dash'); FORMS.hold.paint();
      const key = 'tile:Q1 "Net" Spend'; FORMS.hold.toggle(key, true);
      try { state.dash.shift(); renderDash(); return {threw: false, kept: state.dash.some(t => t.title === 'Q1 "Net" Spend')}; } catch (e) { return {threw: true, err: e.message}; }
    });
    const d7Esc = fs.readFileSync(PAGE_PATH, 'utf8').includes('[data-fm-lockkey="${CSS.escape(k)}"]');
    check('D7: hold.js escapes quoted lock keys with CSS.escape and guards quoted tile titles', !d7.threw && d7.kept && d7Esc, {d7, d7Esc});
    await pc.context().close();
  }
  check('no page errors', errs.length === 0, errs.slice(0, 4));
  console.log(`\nrooms: ${pass}/${total} passed`); await b.close(); process.exit(pass === total ? 0 : 1);
})();
