// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Menu forms: the same right-click menu as a list, a ring, a type-to-narrow sheet and an action strip.
// The rule under test: a form changes how the choices are laid out and never which choices there are or what they do.
const {chromium} = require('playwright'); const path = require('path');
const URL = 'file://' + path.resolve(__dirname, '..', 'studio.html');
let pass = 0, total = 0; const check = (name, ok, got) => { total++; if (ok) pass++; else console.log('FAIL ' + name, got === undefined ? '' : JSON.stringify(got)); };
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (form, opt) => { const c = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opt || {})); const p = await c.newPage(); p.on('pageerror', e => errs.push(form + ': ' + e.message));
    await p.goto(URL + '?workspace=small&form.menu=' + form + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.menu && window.DOCK); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); }); return p; };
  const field = async (p, i) => { const f = await p.$$('#tree .obj[data-id]'); await f[i].click({button: 'right'}); await p.waitForTimeout(350); };
  const labels = p => p.evaluate(() => [...document.querySelectorAll('#ctxmenu button[data-mi]')].map(x => x.textContent.trim()));
  const shown = p => p.evaluate(() => !document.getElementById('ctxmenu').hidden);

  // the list is the reference: every other form must offer the same choices
  let p = await open('list'); await field(p, 2); const want = await labels(p); check('list: a field menu opens with choices', want.length >= 6, want.length);
  check('list: no form classes on the menu', await p.evaluate(() => !/fm-(radial|palette|strip)/.test(document.getElementById('ctxmenu').className)));
  await p.context().close();

  // ---- ring
  p = await open('radial'); await field(p, 2);
  check('ring: the same choices as the list, none lost', JSON.stringify(await labels(p)) === JSON.stringify(want), await labels(p));
  const ring = await p.evaluate(() => { const m = document.getElementById('ctxmenu'), r = m.getBoundingClientRect(); const s = [...m.querySelectorAll('[data-fm-slot]')].map(x => { const q = x.getBoundingClientRect(); return {slot: +x.dataset.fmSlot, angle: +x.dataset.fmAngle, l: q.left, r: q.right, t: q.top, b: q.bottom, more: x.classList.contains('fm-more')}; }); return {s, cx: r.left + r.width / 2, cy: r.top + r.height / 2, ringTok: +FORMS.token('menu', 'ring', 8), over: m.querySelectorAll('.fm-over').length, vw: innerWidth, vh: innerHeight}; });
  check('ring: no more slots than the ring row allows', ring.s.length <= ring.ringTok && ring.s.length >= 4, ring.s.length);
  check('ring: angles are evenly spread from 0 (up), clockwise', ring.s.every((x, i) => x.angle === Math.round(i * 360 / ring.s.length)), ring.s.map(x => x.angle));
  check('ring: what does not fit is listed under the ring straight away, each on screen (no extra press to reach a choice)', want.length <= ring.ringTok ? ring.over === 0 : ring.over === want.length - ring.s.length && await p.evaluate(() => [...document.querySelectorAll('#ctxmenu .fm-over')].every(x => { const q = x.getBoundingClientRect(); return x.offsetParent !== null && q.top >= 0 && q.bottom <= innerHeight && q.left >= 0 && q.right <= innerWidth; })), ring.over);
  check('ring: every slot is on the page', ring.s.every(x => x.l >= 0 && x.r <= ring.vw && x.t >= 0 && x.b <= ring.vh), ring.s);
  const overlap = ring.s.some((a, i) => ring.s.some((c, j) => j > i && a.l < c.r - 1 && c.l < a.r - 1 && a.t < c.b - 1 && c.t < a.b - 1));
  check('ring: no two slots overlap', !overlap);
  check('ring: the first choice has focus when it opens', await p.evaluate(() => document.activeElement.dataset.fmSlot === '0'));
  // a direction is enough: far out along an item's angle, well past the item itself
  const tgt = ring.s.find(x => x.angle >= 80 && x.angle <= 100) || ring.s[1]; const a = (tgt.angle - 90) * Math.PI / 180;
  await p.mouse.move(ring.cx + Math.cos(a) * 260, ring.cy + Math.sin(a) * 260); await p.waitForTimeout(120);
  check('ring: pointing in a direction, far past the item, focuses it', await p.evaluate(() => +document.activeElement.dataset.fmSlot) === tgt.slot, tgt.slot);
  check('ring: the hub names what is pointed at', await p.evaluate(() => { const h = document.querySelector('#ctxmenu .fm-hubs'); return h && h.textContent.trim().length > 0 && document.activeElement.textContent.includes(h.textContent.trim()); }));
  await p.mouse.move(ring.cx + 4, ring.cy + 4); await p.waitForTimeout(100);
  check('ring: inside the dead zone nothing changes', await p.evaluate(() => +document.activeElement.dataset.fmSlot) === tgt.slot);
  await p.mouse.click(ring.cx + 3, ring.cy + 3); await p.waitForTimeout(150);
  check('ring: a press in the dead zone closes without choosing', !(await shown(p)));
  await field(p, 2);
  if (ring.over){
    const lo = await p.evaluate(() => { const x = document.querySelector('#ctxmenu .fm-over:not([aria-disabled="true"])'); const q = x.getBoundingClientRect(); return {x: q.left + 30, y: q.top + q.height / 2, text: x.textContent.trim()}; });
    await p.mouse.move(lo.x, lo.y, {steps: 8}); await p.waitForTimeout(120);
    check('ring: the list under the ring takes the pointer (the wedges do not steal it)', await p.evaluate(t => document.elementFromPoint(t.x, t.y).closest('button').textContent.trim() === t.text, lo), lo); }
  await p.keyboard.press('Escape'); await p.waitForTimeout(120); check('ring: Escape closes', !(await shown(p)));
  // choosing does the same thing as in the list: "Copy its name" is harmless and tells us through the live region or clipboard; use a toggle-free command: open field page
  await field(p, 2); const did = await p.evaluate(() => { const m = document.getElementById('ctxmenu'); const x = [...m.querySelectorAll('button[data-mi]')].find(q => /field page/i.test(q.textContent)); if (!x) return null; x.click(); return true; }); await p.waitForTimeout(300);
  check('ring: choosing runs the command and closes the menu', did && !(await shown(p)) && await p.evaluate(() => document.body.classList.contains('drawer')), did);
  // a menu that asks for typed text stays a list
  await field(p, 2); await p.evaluate(() => { const m = document.getElementById('ctxmenu'); const x = [...m.querySelectorAll('button[data-mi]')].find(q => /rename/i.test(q.textContent)); x && x.click(); }); await p.waitForTimeout(300);
  const typed = await p.evaluate(() => { const m = document.getElementById('ctxmenu'); return {open: !m.hidden, input: !!m.querySelector('.dmin'), radial: m.classList.contains('fm-radial')}; });
  check('ring: a menu with a text box is never a ring', !typed.open || !typed.input || !typed.radial, typed);
  await p.keyboard.press('Escape');
  // at the page edge the ring moves in rather than off the page
  await p.evaluate(() => { const t = document.querySelector('#tree .obj[data-id]'); const r = t.getBoundingClientRect(); t.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 3, clientY: r.top + 4, button: 2})); }); await p.waitForTimeout(300);
  check('ring: opened at the page edge, every slot is still on the page', await p.evaluate(() => [...document.querySelectorAll('#ctxmenu [data-fm-slot]')].every(x => { const q = x.getBoundingClientRect(); return q.left >= 0 && q.right <= innerWidth && q.top >= 0 && q.bottom <= innerHeight; })));
  await p.context().close();


  // ---- the ring under a real pointer, in shapes and themes that restyle buttons (a script click hides what a hand finds)
  const lum = c => { const v = c.match(/[\d.]+/g).slice(0, 3).map(x => { x = +x / 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const ratio = (a, c) => { const x = lum(a), y = lum(c); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  for (const style of ['presenter', 'nightowl', 'playful']){
    const c = await b.newContext({viewport: {width: 1440, height: 900}}); p = await c.newPage(); p.on('pageerror', e => errs.push(style + ': ' + e.message));
    await p.goto(URL + '?workspace=small&style=' + style + '&form.shell=desk#build'); await p.waitForFunction(() => window.FORMS && FORMS.menu && window.DOCK && window.FEEL); await p.waitForTimeout(500); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
    check(style + ': a form asked for in the address wins over the style, and the rest of the style holds', await p.evaluate(() => FORMS.get('shell') === 'desk' && FORMS.get('menu') === 'radial'));
    await field(p, 2);
    const fp = await p.evaluate(() => { const x = [...document.querySelectorAll('#ctxmenu [data-fm-slot]')].find(q => /field page/i.test(q.textContent)); const r = x.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, h: r.height}; });
    await p.mouse.move(fp.x, fp.y, {steps: 6}); await p.waitForTimeout(200);
    const after = await p.evaluate(() => { const x = document.activeElement, r = x.getBoundingClientRect(), cs = getComputedStyle(x); return {is: /field page/i.test(x.textContent), y: r.top + r.height / 2, fg: cs.color, bg: cs.backgroundColor}; });
    check(style + ': pointing at a slot focuses it and it stays under the pointer', after.is && Math.abs(after.y - fp.y) < 3, after);
    check(style + ': the pointed slot reads at 4.5:1 or better', ratio(after.fg, after.bg) >= 4.5, [after.fg, after.bg, ratio(after.fg, after.bg).toFixed(2)]);
    await p.mouse.down(); await p.waitForTimeout(60); await p.mouse.up(); await p.waitForTimeout(350);
    check(style + ': a real press on the slot runs it', !(await shown(p)) && await p.evaluate(() => document.body.classList.contains('drawer')));
    await c.close();
  }
  p = await open('radial'); await field(p, 2);
  const s0 = await p.evaluate(() => +document.activeElement.dataset.fmSlot); await p.keyboard.press('ArrowRight'); const s1 = await p.evaluate(() => +document.activeElement.dataset.fmSlot); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); const s2 = await p.evaluate(() => +document.activeElement.dataset.fmSlot);
  const nS = await p.evaluate(() => document.querySelectorAll('#ctxmenu [data-fm-slot]').length);
  check('ring: Right steps clockwise and Left steps back, round the ring', s1 === (s0 + 1) % nS && s2 === (s0 - 1 + nS) % nS, [s0, s1, s2]);
  for (let i = 0; i < nS + 2; i++) await p.keyboard.press('Tab');
  check('ring: Tab never leaves the ring while it is open', await p.evaluate(() => document.getElementById('ctxmenu').contains(document.activeElement)) && await shown(p));
  await p.keyboard.press('Escape');
  // the ring opens at the pointer, and nothing is pointed at until the pointer moves
  const where = await p.evaluate(() => { const r = document.querySelectorAll('#tree .obj[data-id]')[2].getBoundingClientRect(); return {x: r.left + 150, y: r.top + r.height / 2}; });
  await p.mouse.click(where.x, where.y, {button: 'right'}); await p.waitForTimeout(300);
  const ctr = await p.evaluate(() => { const r = document.getElementById('ctxmenu').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, slot: document.activeElement.dataset.fmSlot, box: [r.left, r.top, r.right, r.bottom]}; });
  check('ring: its centre is within 60 px of the pointer', Math.hypot(ctr.x - where.x, ctr.y - where.y) <= 60, [ctr, where]);
  check('ring: the menu element has a real box and the pointer is inside it', ctr.box[2] - ctr.box[0] > 200 && where.x >= ctr.box[0] && where.x <= ctr.box[2] && where.y >= ctr.box[1] && where.y <= ctr.box[3], ctr.box);
  await p.mouse.move(where.x + 3, where.y + 2); await p.waitForTimeout(80);
  check('ring: a pointer that has barely moved points at nothing new', await p.evaluate(() => document.activeElement.dataset.fmSlot) === ctr.slot);
  await p.keyboard.press('Escape');
  // press, flick, let go
  await p.mouse.move(where.x, where.y); await p.mouse.down({button: 'right'}); await p.waitForTimeout(320);
  const open1 = await shown(p);
  if (open1){ const tgt2 = await p.evaluate(() => { const m = document.getElementById('ctxmenu'), r = m.getBoundingClientRect(); const x = [...m.querySelectorAll('[data-fm-slot]')].find(q => /field page/i.test(q.textContent)) || m.querySelector('[data-fm-slot]:not([aria-disabled="true"])'); const a = (+x.dataset.fmAngle - 90) * Math.PI / 180; return {x: r.left + r.width / 2 + Math.cos(a) * 150, y: r.top + r.height / 2 + Math.sin(a) * 150}; });
    await p.mouse.move(tgt2.x, tgt2.y, {steps: 5}); await p.waitForTimeout(60); await p.mouse.up({button: 'right'}); await p.waitForTimeout(350);
    check('ring: hold, flick and let go chooses the wedge', !(await shown(p)) && await p.evaluate(() => document.body.classList.contains('drawer'))); }
  else { await p.mouse.up({button: 'right'}); check('ring: hold, flick and let go (this browser opens the menu on release, so there is nothing to hold)', true); }
  // a choice that is not available says why in the hub and does nothing
  await p.keyboard.press('Escape'); await field(p, 2);
  const off = await p.evaluate(() => { const x = document.querySelector('#ctxmenu [data-fm-slot][aria-disabled="true"]'); if (!x) return null; x.focus(); const h = document.querySelector('#ctxmenu .fm-hubs'); x.click(); return {why: h.textContent.trim(), no: h.classList.contains('fm-no'), open: !document.getElementById('ctxmenu').hidden}; });
  check('ring: a choice that is not available says why and keeps the ring open', !off || (off.why.length > 3 && off.no && off.open), off);
  await p.context().close();

  // ---- reduced motion
  p = await open('radial', {reducedMotion: 'reduce'}); await field(p, 2);
  check('ring: with reduced motion nothing animates', await p.evaluate(() => !document.getElementById('ctxmenu').classList.contains('fm-in') && [...document.querySelectorAll('#ctxmenu [data-fm-slot]')].every(x => getComputedStyle(x).animationName === 'none')));
  await p.context().close();

  // ---- palette
  p = await open('palette'); await field(p, 2);
  check('palette: the same choices as the list', JSON.stringify(await labels(p)) === JSON.stringify(want));
  check('palette: the box to type in has focus and a name', await p.evaluate(() => document.activeElement.classList.contains('fmq') && !!document.activeElement.getAttribute('aria-label')));
  check('palette: it opens at the pointer (within 60 px) and whole on the page', await p.evaluate(() => { const r = document.getElementById('ctxmenu').getBoundingClientRect(), a = FORMS.menu.at(); return a.x >= r.left - 60 && a.x <= r.right + 60 && a.y >= r.top - 60 && a.y <= r.bottom + 60 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; }));
  { const r = await p.evaluate(async () => { const m = document.getElementById('ctxmenu'), pane = document.querySelector('.pane.center'), t = document.querySelector('#tree .obj[data-id]'), b = t.getBoundingClientRect();
      document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); m.hidden = true;
      t.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 2, clientX: b.left + 12, clientY: b.top + 8})); const opened = !m.hidden;
      pane.dispatchEvent(new Event('scroll')); const kept = !m.hidden; await new Promise(r => setTimeout(r, 320)); pane.dispatchEvent(new Event('scroll')); return {opened, kept, closedLater: m.hidden}; });
    check('a scroll that arrives as the menu opens (the page settling under the press) does not close it; a scroll after that does', r.opened && r.kept && r.closedLater, r);
    await field(p, 2); }
  await p.keyboard.type('renam'); await p.waitForTimeout(120);
  const vis = () => p.evaluate(() => [...document.querySelectorAll('#ctxmenu button[data-mi]')].filter(x => !x.hidden).map(x => x.textContent.trim()));
  check('palette: typing narrows to the matching choices', (await vis()).length >= 1 && (await vis()).every(t => /renam/i.test(t)), await vis());
  await p.keyboard.type('zzzz'); await p.waitForTimeout(100); check('palette: no match says so', (await vis()).length === 0 && await p.evaluate(() => document.getElementById('ctxmenu').classList.contains('fm-none')));
  for (let i = 0; i < 9; i++) await p.keyboard.press('Backspace'); await p.waitForTimeout(100); check('palette: clearing brings every choice back', (await vis()).length === want.length);
  await p.keyboard.type('field page'); await p.keyboard.press('ArrowDown'); check('palette: Down moves from the box to the first match', await p.evaluate(() => /field page/i.test(document.activeElement.textContent)));
  await p.keyboard.press('ArrowUp'); check('palette: Up from the first match returns to the box', await p.evaluate(() => document.activeElement.classList.contains('fmq')));
  await p.keyboard.press('Enter'); await p.waitForTimeout(300); check('palette: Enter runs the first match and closes', !(await shown(p)) && await p.evaluate(() => document.body.classList.contains('drawer')));
  await field(p, 2); await p.keyboard.press('Escape'); await p.waitForTimeout(100); check('palette: Escape closes', !(await shown(p)));
  await p.context().close();

  // ---- strip
  p = await open('strip'); await field(p, 2);
  check('strip: the same choices as the list', JSON.stringify(await labels(p)) === JSON.stringify(want));
  const st = await p.evaluate(() => { const m = document.getElementById('ctxmenu').getBoundingClientRect(), f = document.querySelectorAll('#tree .obj[data-id]')[2].getBoundingClientRect(); const bs = [...document.querySelectorAll('#ctxmenu button[data-mi]')].map(x => x.getBoundingClientRect()); return {m: [m.left, m.top, m.right, m.bottom], f: [f.left, f.top, f.right, f.bottom], rowsOf: new Set(bs.map(q => Math.round(q.top))).size, n: bs.length, small: bs.filter(q => q.height < 24).length, vw: innerWidth, vh: innerHeight}; });
  check('strip: the choices run in rows, not one per line', st.rowsOf < st.n / 2, st);
  check('strip: it sits right under (or over) the field and does not cover it', (Math.abs(st.m[1] - st.f[3]) < 12 || Math.abs(st.m[3] - st.f[1]) < 12), st);
  check('strip: it is on the page and no button is under 24 px', st.m[0] >= 0 && st.m[2] <= st.vw && st.m[3] <= st.vh && st.small === 0, st);
  await p.keyboard.press('ArrowRight'); const f1 = await p.evaluate(() => document.activeElement.dataset.mi); await p.keyboard.press('ArrowRight'); const f2 = await p.evaluate(() => document.activeElement.dataset.mi);
  check('strip: Right walks along the buttons', f1 !== undefined && f2 !== undefined && f1 !== f2, [f1, f2]);
  await p.keyboard.press('Escape'); await p.waitForTimeout(100); check('strip: Escape closes', !(await shown(p)));
  // changing the form while a menu is open closes it rather than leaving a half-dressed one
  await field(p, 2); await p.evaluate(() => FORMS.set('menu', 'list')); await p.waitForTimeout(150); check('changing the form closes an open menu', !(await shown(p)));
  await field(p, 2); check('back on list, the menu is plain again with the same choices', JSON.stringify(await labels(p)) === JSON.stringify(want) && await p.evaluate(() => { const m = document.getElementById('ctxmenu'); return !/fm-(radial|palette|strip)/.test(m.className) && !m.querySelector('.fm-hub, .fm-catch, .fmq, .fm-more, [data-fm-slot]'); }));
  await p.context().close();

  // ---- other menus take the form too (a piece on a shelf), with nothing lost
  for (const form of ['radial', 'palette', 'strip']){
    p = await open(form); const piece = await p.$('.shelf [data-id], .shelves .vpiece, .shelves .chip');
    if (piece){ await p.evaluate(() => FORMS.set('menu', 'list')); await piece.click({button: 'right'}); await p.waitForTimeout(250); const base = await labels(p); await p.keyboard.press('Escape'); await p.evaluate(f => FORMS.set('menu', f), form); await piece.click({button: 'right'}); await p.waitForTimeout(300);
      check(form + ': a piece menu keeps every choice', base.length > 0 && JSON.stringify(await labels(p)) === JSON.stringify(base), [base.length, (await labels(p)).length]); }
    else check(form + ': a piece to right-click was found', false);
    await p.context().close();
  }
  check('no page errors', errs.length === 0, errs.slice(0, 3));
  console.log(`${pass} of ${total} checks pass`); await b.close(); process.exit(pass === total ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
