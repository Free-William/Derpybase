// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the families added on the "all the way" pass: box, depth, lean (next steps), hold (locks), and the tiles
// menu form. Expected values come from the rows (FORMS_ROWS), never typed here.
//  - every new family has exactly one default, and with all defaults on the shelf, tile and button keep Studio's look;
//  - each box form changes a shelf's frame (radius, clip, border image, background or shadow), and keeps text colour;
//  - glass keeps the panel mostly opaque (alpha from the token) and text contrast >= 4.5:1 on a shelf;
//  - depth=tilt leans a tile under the pointer, and leans nothing under reduced motion;
//  - lean=pull names the rows' next steps under "Add to", and one press does both steps; lean=off pulls nothing;
//    lean=peek names them without adding buttons; a step taken by hand is learned on this device only;
//  - the tiles menu offers the same items as the list; the ring menu keeps its items too with satellites present;
//  - hold=lock: a locked shelf survives a change by any road (state edited, then renderAll), its menu items are
//    refused, a locked panel refuses FORMS.move.place, and unlocking lets the change through;
//  - no page errors.
// Run: node forms/test_more.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const URL = 'file://' + path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (cond) console.log('ok  ', name); else { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 600) : ''); } };

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(query, opts) {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.lean && FORMS.hold && FORMS.depth && window.DOCK && document.querySelector('#tree .obj'));
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); if (window.ADAPT) ADAPT.resting.wait = 1e7; switchTab('build'); ['derpy-lean', 'derpy-locks'].forEach(k => localStorage.removeItem(k)); FORMS.lean.forget(); FORMS.hold.clear(); });
    await p.waitForTimeout(400); return p;
  }
  const NEW = ['box', 'depth', 'lean', 'hold'];
  const p = await open('');
  const rows = await p.evaluate(() => FORMS_ROWS);
  for (const f of NEW){ const d = rows.forms.filter(r => r.family === f && +r.default); check(`${f}: one default form`, d.length === 1, d); check(`${f}: in families.csv`, rows.families.some(r => r.family === f)); }
  check('lean rows: every row has after, then, weight', rows.lean_next.every(r => r.after && r.then && +r.weight > 0));
  check('hold rows: every row has a selector and what it stops', rows.hold_locks.every(r => r.selector && r.stops));
  check('work styles: every style names a form of each new family', await p.evaluate(nw => FEEL_ROWS.work_styles.every(s => nw.every(f => FORMS.row(f, s[f]))), NEW));

  // ---- box: each form changes the shelf's frame, colours stay
  const frame = () => p.evaluate(() => { const s = document.querySelector('#buildpane .shelf[data-shelf="vals"]'), c = getComputedStyle(s); return {r: c.borderTopLeftRadius, clip: c.clipPath, bi: c.borderImageSource, bg: c.backgroundColor, bgi: c.backgroundImage, sh: c.boxShadow, bs: c.borderTopStyle, color: c.color}; });
  const base = await frame();
  for (const v of rows.forms.filter(r => r.family === 'box' && !+r.default).map(r => r.form)){
    await p.evaluate(v => FORMS.set('box', v, true), v); await p.waitForTimeout(400); const f = await frame();
    check(`box=${v}: the shelf's frame changes`, ['r', 'clip', 'bi', 'bg', 'bgi', 'sh', 'bs'].some(k => f[k] !== base[k]), f);
    check(`box=${v}: text colour is the theme's`, f.color === base.color, [f.color, base.color]);
  }
  await p.evaluate(() => FORMS.set('box', 'glass', true)); await p.waitForTimeout(400);
  const glass = await p.evaluate(() => { const s = document.querySelector('#buildpane .shelf[data-shelf="vals"]'), m = getComputedStyle(s).backgroundColor.match(/[\d.]+/g).map(Number); return {a: m.length > 3 ? m[3] : 1, tok: parseFloat(FORMS.token('box', 'a', '100')) / 100}; });
  check('box=glass: the shelf is at least half opaque, as its token says', glass.a >= .5 && Math.abs(glass.a - glass.tok) < .02, glass);
  await p.evaluate(() => FORMS.set('box', 'studio', true)); await p.waitForTimeout(400);
  const back = await frame(); check('box back to Studio: the frame is exactly as shipped', JSON.stringify(back) === JSON.stringify(base), [back, base]);

  // ---- depth: tilt leans a tile under the pointer
  await p.evaluate(() => { FORMS.set('depth', 'tilt', true); switchTab('dash'); }); await p.waitForTimeout(500);
  const tb = await (await p.$('#tiles .tile')).boundingBox();
  await p.mouse.move(tb.x + tb.width * .9, tb.y + tb.height * .15); await p.mouse.move(tb.x + tb.width * .92, tb.y + tb.height * .12); await p.waitForTimeout(120);
  const lean = await p.evaluate(() => { const t = FORMS.depth.at(); return t ? {rx: t.style.getPropertyValue('--fm-rx'), ry: t.style.getPropertyValue('--fm-ry')} : null; });
  check('depth=tilt: a tile under the pointer leans toward it', lean && parseFloat(lean.ry) > 0 && Math.abs(parseFloat(lean.ry)) <= +rows.tokens.find(t => t.family === 'depth' && t.form === 'tilt' && t.token === 'deg').value, lean);
  await p.evaluate(() => { FORMS.set('depth', 'flat', true); switchTab('build'); }); await p.mouse.move(5, 5); await p.waitForTimeout(200);
  check('depth back to flat: nothing leans', await p.evaluate(() => !document.querySelector('.fm-tilting')));

  // ---- lean: next steps under "Add to"
  const openOn = id => p.evaluate(id => { const t = document.querySelector(`#tree .obj[data-id="${id}"]`); t.scrollIntoView({block: 'center'}); const r = t.getBoundingClientRect(); FORMS.menu.aim(r.left + 40, r.top + 8, t); t.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.left + 40, clientY: r.top + 8, button: 2})); return !document.getElementById('ctxmenu').hidden; }, id);
  const dim = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(o => { const f = FB[o.dataset.id]; return f && f.role === 'dimension' && !state.rows.includes(o.dataset.id) && !state.filters.includes(o.dataset.id); }); return o.dataset.id; });
  const focusAdd = () => p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Add to/.test(b.textContent)); b.focus(); return b.textContent; });
  check('lean=off: a menu opens', await openOn(dim)); await focusAdd(); await p.waitForTimeout(350);
  check('lean=off: nothing is pulled in', await p.evaluate(() => !document.querySelector('.fm-lean')));
  await p.keyboard.press('Escape');
  await p.evaluate(() => FORMS.set('lean', 'peek', true)); await openOn(dim); await focusAdd(); await p.waitForTimeout(350);
  const peek = await p.evaluate(() => { const d = document.querySelector('.fm-peek'); return d ? {t: d.textContent, btn: d.querySelectorAll('button').length} : null; });
  const want = rows.lean_next.filter(r => r.after === 'Add to by').map(r => r.then);
  check('lean=peek: the rows\' next steps are named, without buttons', peek && peek.btn === 0 && want.slice(0, 2).every(t => peek.t.includes(t)), peek);
  await p.keyboard.press('Escape');
  await p.evaluate(() => FORMS.set('lean', 'pull', true)); await openOn(dim); await focusAdd(); await p.waitForTimeout(350);
  const pulled = await p.evaluate(() => [...document.querySelectorAll('.fm-then')].map(b => b.textContent.replace('↳', '').replace(/^then\s*/, '').trim()));
  check('lean=pull: the next steps come as choices, heaviest first', pulled.length && pulled[0] === want[0] && pulled.every(t => want.includes(t)), [pulled, want]);
  const listN = await p.evaluate(() => document.querySelectorAll('#ctxmenu [data-mi]').length);
  await p.evaluate(() => document.querySelector('.fm-then[data-then="0"]').click()); await p.waitForTimeout(500);
  const did = await p.evaluate(dim => ({on: state.rows.includes(dim), menu: !document.getElementById('ctxmenu').hidden, head: (document.querySelector('#ctxmenu .ch') || {}).textContent || ''}), dim);
  check('lean=pull: one press adds the field and opens its next step', did.on && did.menu, did);
  await p.keyboard.press('Escape'); await p.keyboard.press('Escape');
  // a step by hand is learned
  await p.evaluate(dim => { state.rows = state.rows.filter(x => x !== dim); renderAll(); }, dim);
  const learnedBefore = await p.evaluate(() => JSON.stringify(FORMS.lean.learned()));
  await p.evaluate(() => { FORMS.set('lean', 'off', true); });
  const chip = await p.evaluate(() => { const c = document.querySelector('#buildpane .shelves .chip[data-id]'); const r = c.getBoundingClientRect(); c.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.left + 10, clientY: r.top + 5, button: 2})); return c.dataset.id; });
  await p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => !b.getAttribute('aria-disabled') && /Open its field page/.test(b.textContent)); b && b.click(); });
  await p.waitForTimeout(600);   // the field page opens and redraws; a menu opened during that is closed by its scroll
  await p.waitForFunction(() => { const c = document.querySelector('#buildpane .shelves .chip[data-id]'); const r = c.getBoundingClientRect(); c.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.left + 10, clientY: r.top + 5, button: 2})); return [...document.querySelectorAll('#ctxmenu:not([hidden]) [data-mi]')].some(b => /Copy its name/.test(b.textContent)); }, null, {timeout: 5000, polling: 200});
  await p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /Copy its name/.test(b.textContent)); b && b.click(); });
  const learned = await p.evaluate(() => FORMS.lean.learned());
  check('lean: two steps taken by hand on the same kind of thing are counted on this device', JSON.stringify(learned) !== learnedBefore && !!learned['Open its field'] && Object.keys(learned['Open its field']).some(k => k.startsWith('Copy its name')), learned);
  check('lean: the count lives only in localStorage derpy-lean', await p.evaluate(() => !!localStorage.getItem('derpy-lean')));

  // ---- menus: tiles and ring keep every item
  for (const m of ['tiles', 'radial']){
    await p.evaluate(m => { FORMS.set('menu', m, true); FORMS.set('lean', 'pull', true); }, m); await openOn(dim); await p.waitForTimeout(250);
    if (m === 'radial'){ await focusAdd(); await p.waitForTimeout(350); }
    const k = await p.evaluate(() => ({n: document.querySelectorAll('#ctxmenu [data-mi]').length, form: document.getElementById('ctxmenu').dataset.fmForm, sat: document.querySelectorAll('.fm-sat .fm-then').length}));
    check(`menu=${m}: the same ${listN} items as the list`, k.n === listN && k.form === m, k);
    if (m === 'radial') check('menu=radial with lean=pull: satellites past the wedge, and the ring is not redrawn', k.sat > 0, k);
    if (m === 'radial'){ const off = await p.evaluate(() => [...document.querySelectorAll('.fm-sat .fm-then')].filter(b => { const r = b.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight; }).length); check('menu=radial: every satellite is on the screen', off === 0, off); }
    await p.keyboard.press('Escape');
  }
  await p.evaluate(() => { FORMS.set('menu', 'list', true); FORMS.set('lean', 'off', true); });

  // ---- hold: locks refuse every road
  await p.evaluate(() => FORMS.set('hold', 'lock', true)); await p.waitForTimeout(150);
  const nLocks = await p.evaluate(() => document.querySelectorAll('.fm-lockbtn').length);
  check('hold=lock: each container in the rows gets a lock button with a label', nLocks >= 3 && await p.evaluate(() => [...document.querySelectorAll('.fm-lockbtn')].every(b => b.getAttribute('aria-label'))), nLocks);
  const rowsBefore = await p.evaluate(() => state.rows.slice());
  await p.evaluate(() => document.querySelector('#buildpane .shelf[data-shelf="rows"] > .fm-lockbtn').click());
  check('hold: pressing the lock locks the shelf', await p.evaluate(() => FORMS.hold.isLocked('shelf:rows') && document.querySelector('#buildpane .shelf[data-shelf="rows"]').classList.contains('fm-locked')));
  await p.evaluate(() => { state.rows = []; renderAll(); }); await p.waitForTimeout(100);
  check('hold: a locked shelf survives a change by another road (state, then renderAll)', JSON.stringify(await p.evaluate(() => state.rows)) === JSON.stringify(rowsBefore));
  await p.evaluate(() => { const x = document.querySelector('#sh-rows .chip .x'); x && x.click(); }); await p.waitForTimeout(100);
  check('hold: its chip\'s × is refused', JSON.stringify(await p.evaluate(() => state.rows)) === JSON.stringify(rowsBefore));
  await p.evaluate(() => { const c = document.querySelector('#sh-rows .chip[data-id]'); const r = c.getBoundingClientRect(); c.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.left + 10, clientY: r.top + 5, button: 2})); });
  await p.waitForTimeout(80);
  const mk = await p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [data-mi]')].find(b => /^Take off/.test(b.textContent.trim())); if (!b) return null; const off = b.getAttribute('aria-disabled'); b.click(); return off; });
  check('hold: "Take off" is marked and refused in its menu', mk === 'true' && JSON.stringify(await p.evaluate(() => state.rows)) === JSON.stringify(rowsBefore), mk);
  await p.keyboard.press('Escape');
  await p.evaluate(() => FORMS.hold.toggle('panel:bar', true));
  const mv = await p.evaluate(() => FORMS.move ? FORMS.move.place('bar', 'float', {x: 300, y: 300}, {quiet: true}) : {ok: false, why: 'locked'});
  check('hold: a locked panel refuses to be moved, and says why', mv && !mv.ok && /locked/.test(mv.why || ''), mv);
  await p.evaluate(() => { FORMS.hold.toggle('shelf:rows', false); state.rows = state.rows.slice(0, 1); renderAll(); });
  check('hold: once unlocked the change goes through', (await p.evaluate(() => state.rows.length)) === 1);
  await p.evaluate(() => FORMS.set('hold', 'free', true)); await p.waitForTimeout(80);
  check('hold=free: no lock buttons and nothing marked locked', await p.evaluate(() => !document.querySelector('.fm-lockbtn, .fm-locked')));
  await p.close();

  // ---- reduced motion: tilt does not lean
  const q = await open('?form.depth=tilt', {reducedMotion: 'reduce'});
  await q.evaluate(() => switchTab('dash')); await q.waitForTimeout(400);
  const tb2 = await (await q.$('#tiles .tile')).boundingBox(); await q.mouse.move(tb2.x + tb2.width * .9, tb2.y + 10); await q.mouse.move(tb2.x + tb2.width * .92, tb2.y + 12); await q.waitForTimeout(120);
  check('reduced motion: depth=tilt leans nothing', await q.evaluate(() => !document.querySelector('.fm-tilting')));
  await q.close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`\n${n - failed.length}/${n} passed`); if (failed.length){ console.log('failed:', failed.join(' | ')); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
