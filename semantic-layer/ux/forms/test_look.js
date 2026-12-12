// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the look forms: shape (forms/shape.css), fields (fields.js/css) and drill (drill.js/css), the rows in
// forms/tokens.csv and the page they act on. Expected numbers are read from the rows (FORMS_ROWS.tokens), never typed here.
//  - each shape form sets a button's, a shelf's and a tree row's radius, border, height and case as its rows say;
//  - no control is under 24px tall in any shape, and no button's words are cut off;
//  - colours are the theme's own: the same buttons keep their text and fill colours in every shape;
//  - fields=name hides the marks from the eye (and leaves them for assistive tech) and the rows get shorter;
//  - fields=card writes the meaning for the rows in view only, and a card still drags, double-clicks and right-clicks;
//  - drill=glance opens nothing locked and cannot be entered; More opens the whole card; drill=deep shows the rule and rows;
//  - every family back at its default gives the same computed styles and boxes (within 1px); reduced motion stops the eases;
//  - no page errors.
// Run: node forms/test_look.js [path/to/studio.html]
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
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.drill && FORMS.fields && window.DOCK && window.ADAPT && document.querySelector('#tree .obj'));
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(500);
    return p;
  }
  const TOK = (p, family, form) => p.evaluate(([f, v]) => Object.fromEntries(FORMS.tokens(f, v).map(t => [t.token, t.value])), [family, form]);
  const px = v => parseFloat(v);

  // what to measure: a plain button, a shelf and a tree row, and the styles each shape rules over
  const SAMPLE = () => {
    const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    const btn = [...document.querySelectorAll('button.chipbtn')].filter(e => !e.closest('.treehead, #pickhead')).find(vis);   // the Data panel's head keeps compact controls in every shape, so the field list keeps its share of the window
    const shelf = [...document.querySelectorAll('.shelf')].find(vis);
    const row = [...document.querySelectorAll('#tree .obj[data-id]')].find(vis);
    const pick = (e, k) => { const c = getComputedStyle(e); return {r: c.borderTopLeftRadius, b: c.borderTopWidth, h: c.minHeight, case: c.textTransform, ls: c.letterSpacing, w: c.fontWeight, color: c.color, bg: c.backgroundColor}; };
    return {btn: btn && pick(btn), shelf: shelf && pick(shelf), row: row && pick(row), have: !!(btn && shelf && row)};
  };

  // ---------------------------------------------------------------- 1. shape: each form changes the silhouette as its rows say
  let p = await open();
  const base = await p.evaluate(SAMPLE);
  check('the sample has a button, a shelf and a tree row', base.have, base);
  const shapes = await p.evaluate(() => FORMS.of('shape').map(r => r.form));
  check('shape has studio, pill, block and line', ['studio', 'pill', 'block', 'line'].every(s => shapes.includes(s)), shapes);
  const seen = {};
  for (const f of shapes.filter(s => s !== 'studio')) {
    const q = await open('?form.shape=' + f), T = await TOK(q, 'shape', f), S = await q.evaluate(SAMPLE); seen[f] = S;
    check(`shape ${f}: the form is on the body and its tokens are set`, await q.evaluate(f => document.body.dataset.fmShape === f && getComputedStyle(document.body).getPropertyValue('--fm-shape-r').trim() !== '', f));
    check(`shape ${f}: a button's radius, border, height and case follow the rows`, S.btn.r === T.r && S.btn.b === T.b && px(S.btn.h) === px(T.t) && S.btn.case === T.case, {S: S.btn, T});
    check(`shape ${f}: a shelf's radius, border, height and case follow the rows`, S.shelf.r === T.rs && S.shelf.b === T.b && px(S.shelf.h) === px(T.t) && S.shelf.case === T.case, {S: S.shelf, T});
    check(`shape ${f}: a tree row's radius, height and case follow the rows`, S.row.r === T.r && px(S.row.h) === px(T.rowh) && S.row.case === T.case, {S: S.row, T});
    check(`shape ${f}: the weight follows the rows`, S.btn.w === T.w, {w: S.btn.w, T: T.w});
    check(`shape ${f}: text and fill colours of the sample are the theme's own`, S.btn.color === base.btn.color && S.btn.bg === base.btn.bg && S.shelf.bg === base.shelf.bg && S.row.color === base.row.color, {base: base.btn, now: S.btn});
    // no control under 24px
    const small = await q.evaluate(() => [...document.querySelectorAll('button, select, input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=hidden]):not([type=file]), [role=tab], .chip, .vpiece')].filter(e => { if (e.closest('[hidden]')) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 23.5; }).map(e => e.tagName + '.' + String(e.className).slice(0, 24) + ' ' + Math.round(e.getBoundingClientRect().height)));
    check(`shape ${f}: no control is under 24px tall`, small.length === 0, small.slice(0, 8));
    // no button's words are cut off
    const cut = await q.evaluate(() => [...document.querySelectorAll('button, [role=tab], .chip, .vpiece')].filter(e => { if (e.closest('[hidden]')) return false; const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.right < 0 || r.left > innerWidth) return false; const c = getComputedStyle(e); if (e.scrollWidth > e.clientWidth + 1) return true;
      const rg = document.createRange(); rg.selectNodeContents(e); const t = rg.getBoundingClientRect(); return t.width > 0 && t.right > r.right - parseFloat(c.paddingRight) * 0 + 1.5 && c.overflow !== 'visible'; }).map(e => (e.textContent || '').trim().slice(0, 24)));
    check(`shape ${f}: no button's text is clipped`, cut.length === 0, cut.slice(0, 8));
    const lay = await q.evaluate(() => ({doc: document.documentElement.scrollWidth - document.documentElement.clientWidth, left: document.querySelector('aside.pane.left').scrollWidth - document.querySelector('aside.pane.left').clientWidth}));
    check(`shape ${f}: the page does not grow sideways`, lay.doc <= 1 && lay.left <= 1, lay);
    if (f === 'block') {
      const reduced = await open('?form.shape=block', {reducedMotion: 'reduce'});
      check('shape block: reduced motion stops the eases and the lift', await reduced.evaluate(() => { const e = document.querySelector('button.chipbtn'); const c = getComputedStyle(e); return parseFloat(c.transitionDuration) === 0; }));
      await reduced.context().close();
    }
    await q.context().close();
  }
  check('the three shapes differ in outline: radius, border and height are not all the same between any two', (() => { const k = s => JSON.stringify([s.btn.r, s.btn.b, s.btn.h, s.shelf.r]); return new Set(Object.values(seen).map(k)).size === 3; })(), Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, v.btn])));
  check('studio shape is Studio: no shape rule applies', await p.evaluate(() => document.body.dataset.fmShape === 'studio' && getComputedStyle(document.body).getPropertyValue('--fm-shape-r').trim() === ''));

  // ---------------------------------------------------------------- 2. fields
  const FIT = () => { const pr = document.querySelector('aside.pane.left').getBoundingClientRect(); return [...document.querySelectorAll('#tree .obj[data-id]')].filter(e => { const r = e.getBoundingClientRect(); return e.offsetParent && r.top >= pr.top && r.bottom <= pr.bottom; }).length; };
  const rich = await p.evaluate(() => [...document.querySelectorAll('#tree .obj[data-id]')].filter(e => e.offsetParent).map(e => [e.dataset.id, Math.round(e.getBoundingClientRect().height)]));
  const richFit = await p.evaluate(FIT);
  const nameP = await open('?form.fields=name'), NT = await TOK(nameP, 'fields', 'name');
  const nm = await nameP.evaluate(() => {
    const rows = [...document.querySelectorAll('#tree .obj[data-id]')].filter(e => e.offsetParent), small = e => { const r = e.getBoundingClientRect(); return r.width <= 2 && r.height <= 2; };
    const marks = rows.flatMap(r => [...r.querySelectorAll('.sb, .spark, .distr, .use, .lyr')]);
    return {heights: rows.map(r => [r.dataset.id, Math.round(r.getBoundingClientRect().height)]), marks: marks.length, hidden: marks.filter(small).length, inDom: rows.every(r => r.querySelector('.nm')), vtog: [...document.querySelectorAll('#tree .vtog')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 6).length, vtogAll: document.querySelectorAll('#tree .vtog').length, fit: (() => { const pr = document.querySelector('aside.pane.left').getBoundingClientRect(); return [...document.querySelectorAll('#tree .obj[data-id]')].filter(e => { const r = e.getBoundingClientRect(); return e.offsetParent && r.top >= pr.top && r.bottom <= pr.bottom; }).length; })(), labelled: !!document.querySelector('#tree .obj .spark title, #tree .obj .distr[title]')};
  });
  const avg = a => a.reduce((s, x) => s + x[1], 0) / a.length;
  check('fields=name: the marks (stripe, dots, sparklines, usage bars) take no room', nm.marks > 0 && nm.hidden === nm.marks, nm);
  check('fields=name: the marks stay in the page for tooltips and assistive tech', nm.labelled && nm.inDom);
  check('fields=name: the values toggle (a command) is still on every row that had one', nm.vtog === nm.vtogAll && nm.vtogAll > 0, nm);
  check('fields=name: rows are shorter than the marks form and none is taller', avg(nm.heights) < avg(rich) - 1 && Math.max(...nm.heights.map(x => x[1])) <= Math.max(...rich.map(x => x[1])) && Math.max(...nm.heights.map(x => x[1])) <= px(NT.rowh) + 1, {name: avg(nm.heights), rich: avg(rich), NT});
  check('fields=name: more fields fit in the same pane', nm.fit > richFit, [nm.fit, richFit]);
  await nameP.context().close();

  const cardP = await open('?form.fields=card');
  const cd = await cardP.evaluate(() => {
    const inView = e => { const r = e.getBoundingClientRect(), pr = document.querySelector('aside.pane.left').getBoundingClientRect(); return r.bottom > pr.top && r.top < pr.bottom && r.height > 0; };
    const rows = [...document.querySelectorAll('#tree .obj[data-id]')], vis = rows.filter(inView), all = rows.length;
    return {all, vis: vis.length, filled: vis.filter(r => r.querySelector('.fc-mean') && r.querySelector('.fc-mean').textContent.trim()).length, bad: vis.filter(r => { const f = FB[r.dataset.id], t = (r.querySelector('.fc-mean') || {}).textContent || ''; const w = String(f.description || f.meaning || '').replace(/\s+/g, ' ').trim().split(' ').slice(0, 3).join(' '); return w && !t.startsWith(w.replace(/…$/, '')); }).map(r => r.dataset.id), types: vis.filter(r => r.querySelector('.fc-type')).length, from: vis.filter(r => r.querySelector('.fc-src')).length, st: vis.filter(r => r.querySelector('.fc-st')).length, totalFilled: document.querySelectorAll('#tree .fm-fc').length};
  });
  check('fields=card: every field in view shows its meaning, type, source and status', cd.vis > 3 && cd.filled === cd.vis && cd.types === cd.vis && cd.from === cd.vis && cd.st === cd.vis, cd);
  check('fields=card: the meaning is the dictionary\'s own words', cd.bad.length === 0, cd.bad);
  check('fields=card: text is written for rows near the screen only (lazy)', cd.all > cd.vis ? cd.totalFilled < cd.all : true, cd);
  { // a row far down the list, scrolled to: it must stay where it landed while the cards around it get their text
    await p.evaluate(() => FORMS.set('fields', 'card')); await p.waitForTimeout(300);
    const land = await p.evaluate(async () => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].pop(); o.scrollIntoView({block: 'center'}); const y0 = o.getBoundingClientRect().top, h0 = o.getBoundingClientRect().height; const T = document.getElementById('tree'), s0 = [T.scrollTop, T.scrollHeight, T.clientHeight, document.body.dataset.fmShape, T.querySelectorAll('.obj[data-id]').length]; await new Promise(r => setTimeout(r, 400)); const r = o.getBoundingClientRect(), t = document.getElementById('tree').getBoundingClientRect(); const out = {s0, s1: [T.scrollTop, T.scrollHeight, T.clientHeight], y0, y1: r.top, h0, h1: r.height, inList: r.top >= t.top && r.bottom <= t.bottom + 1, filled: !!o.querySelector('.fm-fc')}; document.getElementById('tree').scrollTop = 0; return out; });
    check('fields=card: the list does not shift under the pointer after a scroll (a card has its full height before its text is written)', Math.abs(land.y1 - land.y0) < 1 && Math.abs(land.h1 - land.h0) < 1 && land.inList && land.filled, land);
    await p.waitForTimeout(150);
    const corner = await p.evaluate(async () => { FORMS.set('shape', 'pill'); await new Promise(r => setTimeout(r, 250)); const o = document.querySelector('#tree .obj[data-id]'), r = o.getBoundingClientRect(); const hit = (dx, dy) => { const e = document.elementFromPoint(r.left + dx, r.top + dy); return !!e && o.contains(e); }; const out = {tl: hit(12, 8), bl: hit(12, r.height - 8), tr: hit(r.width - 12, 8), radius: getComputedStyle(o).borderTopLeftRadius}; FORMS.set('shape', 'studio'); return out; });
    check('fields=card with the pill shape: a card keeps its corners (a press 12 px in from a corner lands on the card)', corner.tl && corner.bl && corner.tr, corner);
    await p.waitForTimeout(250); }
  // scrolling the tree fills the rows that come into view
  const scrolled = await cardP.evaluate(async () => { const sc = document.querySelector('#tree').closest('.treebody') || document.querySelector('#tree'); const before = document.querySelectorAll('#tree .fm-fc').length; sc.scrollTop = sc.scrollHeight; await new Promise(r => setTimeout(r, 500)); const rows = [...document.querySelectorAll('#tree .obj[data-id]')], last = rows[rows.length - 1]; sc.scrollTop = 0; return {before, after: document.querySelectorAll('#tree .fm-fc').length, last: !!last.querySelector('.fm-fc')}; });
  check('fields=card: rows that scroll into view get their text', scrolled.after > scrolled.before && scrolled.last, scrolled);
  await cardP.waitForTimeout(300);
  // the same element still drags, double-clicks and has its menu
  check('fields=card: a card is the same draggable element a row was', await cardP.evaluate(() => { const r = document.querySelector('#tree .obj[data-id]'); return r.draggable === true && r.tabIndex === 0 && !!r.querySelector('.nm'); }));
  const spec = () => cardP.evaluate(() => JSON.stringify([state.rows, state.vals, state.filters]));
  const s0 = await spec();
  await cardP.evaluate(() => { const row = document.querySelector('#tree .obj[data-id="age_band"]'); row.scrollIntoView({block: 'center'}); });
  await cardP.waitForTimeout(200);
  await cardP.dblclick('#tree .obj[data-id="age_band"]'); await cardP.waitForTimeout(400);
  const s1 = await spec();
  check('fields=card: double-clicking a card adds the field to the canvas', s1 !== s0, [s0.slice(0, 80), s1.slice(0, 80)]);
  const dragP = await open('?form.fields=card'), dspec = () => dragP.evaluate(() => JSON.stringify([state.rows, state.vals, state.filters]));
  const d0 = await dspec();
  await dragP.evaluate(() => { document.querySelector('#tree .obj[data-id="age_band"]').scrollIntoView({block: 'center'}); });
  await dragP.waitForTimeout(200);
  await dragP.evaluate(() => { const a = document.querySelector('#tree .obj[data-id="age_band"]'), sh = document.querySelector('.shelf[data-shelf="rows"]'); const dt = new DataTransfer(), r = sh.getBoundingClientRect(); a.dispatchEvent(new DragEvent('dragstart', {bubbles: true, dataTransfer: dt})); sh.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: dt, clientX: r.right - 8, clientY: r.top + r.height / 2})); sh.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: dt, clientX: r.right - 8, clientY: r.top + r.height / 2})); a.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt})); });
  await dragP.waitForTimeout(400);
  const d1 = await dspec();
  check('fields=card: dropping a card on a shelf adds the field', d1 !== d0, [d0.slice(0, 80), d1.slice(0, 80)]);
  await dragP.context().close();
  await cardP.evaluate(() => document.querySelector('#tree .obj[data-id="payer"]').scrollIntoView({block: 'center'})); await cardP.waitForTimeout(200);
  await cardP.click('#tree .obj[data-id="payer"]', {button: 'right', position: {x: 40, y: 10}}); await cardP.waitForTimeout(250);
  const menu = await cardP.evaluate(() => { const m = document.getElementById('ctxmenu'); return m && !m.hidden ? m.querySelectorAll('button[role^="menuitem"]').length : 0; });
  check('fields=card: right-clicking a card opens the same menu', menu > 2, menu);
  await cardP.keyboard.press('Escape');
  await cardP.context().close();

  // ---------------------------------------------------------------- 3. drill
  const hoverRow = async (q, id) => { await q.evaluate(id => document.querySelector(`#tree .obj[data-id="${id}"]`).scrollIntoView({block: 'center'}), id); await q.waitForTimeout(150); await q.hover(`#tree .obj[data-id="${id}"]`); await q.waitForTimeout(650); };
  const tipOf = q => q.evaluate(() => { const t = document.getElementById('tip'); return {on: t.classList.contains('on'), form: t.dataset.fmDrill || '', text: t.innerText, acts: t.querySelectorAll('[data-ta]').length, more: !!t.querySelector('[data-fm-more]'), pe: getComputedStyle(t).pointerEvents, rule: !!t.querySelector('.fm-rule'), rows: t.querySelectorAll('.fm-rows tr').length, lockedCards: document.querySelectorAll('#adpeek.adlocked').length, rect: (r => [r.left, r.top, r.width, r.height])(t.getBoundingClientRect())}; });
  const gl = await open('?form.drill=glance'), GT = await TOK(gl, 'drill', 'glance');
  check('drill=glance: its rows say depth 0 and no lock', px(GT.depth) === 0 && px(GT.lock) === 0, GT);
  await hoverRow(gl, 'pmpm'); let t = await tipOf(gl);
  check('drill=glance: hover shows the name and one line', t.on && t.form === 'glance' && /PMPM/.test(t.text) && t.text.split('\n').filter(Boolean).length <= 5, t.text);
  check('drill=glance: nothing opens by itself: no chips, no actions, no rule', t.acts === 0 && !t.rule && t.lockedCards === 0, t);
  check('drill=glance: an explicit More is there and the card cannot be entered', t.more && t.pe === 'none', t);
  await gl.mouse.move(t.rect[0] + 20, t.rect[1] + 20); await gl.waitForTimeout(450);
  check('drill=glance: pointing at the card does not hold it open', !(await tipOf(gl)).on);
  await hoverRow(gl, 'pmpm');
  await gl.click('#tip [data-fm-more]'); await gl.waitForTimeout(200);
  t = await tipOf(gl);
  check('drill=glance: More opens the whole card', t.form === 'card' && t.acts >= 2 && t.text.length > 250, {form: t.form, acts: t.acts, len: t.text.length});
  await gl.keyboard.press('Escape'); await gl.mouse.move(900, 300); await gl.waitForTimeout(300); await gl.evaluate(() => { const r = document.querySelector('#tree .obj[data-id="payer"]'); r.focus(); }); await gl.waitForTimeout(300);
  t = await tipOf(gl);
  check('drill=glance: a row reached by keyboard speaks the same glance', t.on && t.form === 'glance' && t.more, t);
  await gl.keyboard.press('?'); await gl.waitForTimeout(200);
  check('drill=glance: ? on the row is the keyboard way to More', (await tipOf(gl)).form === 'card');
  // a tool's card in a glance: the page's own locking card does not open by itself
  const pin = page => page.evaluate(() => { for (const t of ADAPT.ROWS.tools) { const r = ADAPT.propose({changes: [{op: 'pin', tool: t.tool}], reason: 'look test'}, 'you'); if (r.ok) return t.tool; } return null; });
  await gl.evaluate(() => { TIP.over = false; document.getElementById('tip').classList.remove('on'); document.activeElement && document.activeElement.blur(); }); await gl.mouse.move(900, 500);
  const pinned = await pin(gl); await gl.waitForTimeout(400);
  const tool = await gl.evaluate(() => { const a = document.querySelector('#adstrip .adcopy[data-adcopy]'); return a ? a.dataset.adcopy : null; });
  if (tool) {
    await gl.hover(`#adstrip [data-adcopy="${tool}"]`); await gl.waitForTimeout(1300);
    const k = await gl.evaluate(() => ({peek: ADAPT.canvas.peeked(), glance: !!document.querySelector('.fm-tg:not([hidden])')}));
    check('drill=glance: a tool shows a small card and the locking card stays shut', k.glance && !k.peek, k);
  } else check('drill=glance: a tool can be put on the strip to try its card', false, {pinned});
  await gl.context().close();

  const dp = await open('?form.drill=deep'), DT = await TOK(dp, 'drill', 'deep');
  await hoverRow(dp, 'pmpm'); t = await tipOf(dp);
  check('drill=deep: a measure\'s card opens down to its rule', t.on && t.form === 'deep' && t.rule && /RATIO_OF_SUMS/.test(t.text), t.text.slice(0, 200));
  check('drill=deep: and to its rows, as many as the row says', t.rows >= 2 && t.rows <= px(DT.rows) + 1, {rows: t.rows, DT});
  await dp.keyboard.press('Escape'); await hoverRow(dp, 'payer'); t = await tipOf(dp);
  check('drill=deep: a dimension\'s card shows its rule and its most common values', t.rule && /most common values/i.test(t.text) && t.rows >= 2, t.text.slice(-250));
  check('drill=deep: the card is still the page\'s card: the actions are all there', t.acts >= 3, t.acts);
  // a tool's card opens to the chips the row names, and no deeper than the card's own levels
  const pt = await pin(dp); await dp.waitForTimeout(300);
  const deepTool = await dp.evaluate(async tool => { ADAPT.canvas.peek(tool, null, true); await new Promise(r => setTimeout(r, 120)); const lv = [...document.querySelectorAll('#adpeek .adpk')].map(s => s.querySelector('h6').textContent.trim().slice(0, 20)); ADAPT.canvas.closePeek(); return {tool, levels: lv, open: FORMS.token('drill', 'open', '')}; }, pt);
  check('drill=deep: a tool\'s card opens down the chips named in the row, and no further than they go', deepTool.levels.length >= 2 && deepTool.levels.length <= 1 + String(deepTool.open).split('>').length && /why/i.test(deepTool.levels[1]), deepTool);
  const cardOnly = await open('?form.drill=card'); const pc = await pin(cardOnly); await cardOnly.waitForTimeout(300);
  const cardTool = await cardOnly.evaluate(async tool => { ADAPT.canvas.peek(tool, null, true); await new Promise(r => setTimeout(r, 120)); const lv = document.querySelectorAll('#adpeek .adpk').length; ADAPT.canvas.closePeek(); return lv; }, pc);
  check('drill=card: a tool\'s card opens at its first level as before', cardTool === 1, cardTool);
  await cardOnly.context().close();
  await dp.context().close();

  // ---------------------------------------------------------------- 4. back to the defaults restores the page
  const pp = await open();
  const boxes = () => pp.evaluate(() => {
    document.querySelector('#tree').closest('.treebody') && (document.querySelector('#tree').closest('.treebody').scrollTop = 0); window.scrollTo(0, 0);
    const sel = ['header button', '#tabs button', 'button.chipbtn', '.shelf', '.shelf .chip', '.vpiece', '#tree .obj[data-id]', '#tree .fh', 'aside.pane.left input', 'select'], out = [];
    for (const s of sel) [...document.querySelectorAll(s)].filter(e => e.offsetParent).slice(0, 12).forEach((e, i) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); out.push([s + '#' + i, Math.round(r.left * 10) / 10, Math.round(r.top * 10) / 10, Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10, c.borderTopLeftRadius, c.borderTopWidth, c.minHeight, c.textTransform, c.letterSpacing, c.fontWeight]); });
    return out;
  });
  const before = await boxes();
  const fams = await pp.evaluate(() => Object.fromEntries(Object.keys(FORMS.FAM).map(f => [f, FORMS.of(f).map(r => r.form)])));
  for (const [fam, forms] of Object.entries(fams)) for (const form of forms) { await pp.evaluate(([a, v]) => FORMS.set(a, v, true), [fam, form]); await pp.waitForTimeout(120); }
  await pp.evaluate(() => FORMS.reset()); await pp.waitForTimeout(500);
  const after = await boxes();
  const diffs = []; before.forEach((a, i) => { const c = after[i]; if (!c || a[0] !== c[0]) { diffs.push(['missing', a[0]]); return; } for (let k = 1; k <= 4; k++) if (Math.abs(a[k] - c[k]) > 1) diffs.push([a[0], k, a[k], c[k]]); for (let k = 5; k < a.length; k++) if (a[k] !== c[k]) diffs.push([a[0], k, a[k], c[k]]); });
  check('every family back at its default restores the sample\'s boxes and styles within 1px', before.length > 30 && after.length === before.length && diffs.length === 0, {n: before.length, a: after.length, diffs: diffs.slice(0, 8)});
  check('after the reset no form leftovers remain: no card text, no drill state', await pp.evaluate(() => !document.querySelector('#tree .fm-fc') && !document.getElementById('tip').dataset.fmDrill));
  const defs = await pp.evaluate(() => Object.keys(FORMS.FAM).every(f => FORMS.get(f) === FORMS.def(f)));
  check('every family reports its default form', defs);
  await pp.context().close();

  check('no page errors', errs.length === 0, errs.slice(0, 5));
  await b.close();
  console.log(`\n${n - failed.length}/${n} passed`);
  if (failed.length) { console.log('FAILED: ' + failed.join(' | ')); process.exit(1); }
})().catch(e => { console.log('FAIL: crashed', e); process.exit(1); });
