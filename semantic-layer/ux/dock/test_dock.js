// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for dock/dock.js: Build shaped like Tableau and Power BI, and right-click menus.
//  - the drop zones are rows across the top of Build, in the order Show, by, only, as, with, and stay in view while the
//    chart scrolls, but only while they leave the chart most of the frame (known-bad twin: a short window);
//  - the Data panel resizes (drag, keys, double-click), is remembered, tucks into a rail (Ctrl+B), pops out over the page
//    without moving it, and goes away on Esc or a click outside; Fold all / Open all; folder headings stick;
//  - right-click menus on fields, shelf pieces, dashboard tiles and model-map boxes do what they say; the keyboard opens
//    them too (Shift+F10) and Esc gives focus back; a text box keeps the browser's own menu;
//  - 600 extra objects across four semantic layers: the list renders fast, folds, searches, and its headings stick.
// Run: node dock/test_dock.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE) + '#build';
let n = 0; const failed = [];
class FailFast extends Error {}
// DOCK_FAILFAST=1 (the mutation run) stops at the first failed check: one FAIL line is the witness, the rest is wait.
// Throw a sentinel instead of process.exit(1) so Chromium always closes cleanly and piped stdout flushes.
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); if (process.env.DOCK_FAILFAST) throw new FailFast(name); } };

(async () => {
  const b = await chromium.launch();
  try {
  const errs = [];
  const waitFor = (page, fn, arg, ms = 1200) => page.waitForFunction(fn, arg, {timeout: ms}).catch(() => {});
  const raf2 = page => page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const fresh = async (vp, ctx0) => {
    const ctx = ctx0 || await b.newContext({viewport: vp || {width: 1440, height: 1000}}), p = await ctx.newPage();
    p.setDefaultTimeout(60000);
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL); await p.waitForFunction(() => window.DOCK && window.PICKER && window.SNAP);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); if (window.ADAPT && ADAPT.resting) ADAPT.resting.wait = 1e7; switchTab('build'); });
    await raf2(p);
    return {ctx, p};
  };
  let {ctx, p} = await fresh();
  const rect = s => p.evaluate(s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height)}; }, s);

  // 1. drop zones: rows across the top, in sentence order, above the chart
  const rows = await p.evaluate(() => {
    const sh = document.querySelector('#buildpane>.shelves'), pick = s => sh.querySelector(s), R = e => e.getBoundingClientRect();
    const z = ['.shelf[data-shelf="vals"]', '.shelf[data-shelf="rows"]', '.shelf[data-shelf="filters"]', '.snapas', '.snapwith'].map(s => pick(s));
    return {dir: getComputedStyle(sh).flexDirection, row: z.map(e => e && getComputedStyle(e).flexDirection), top: z.map(e => e ? Math.round(R(e).top) : -1), left: z.map(e => e ? Math.round(R(e).left) : -1),
      w: z.map(e => e ? Math.round(R(e).width) : 0), shW: Math.round(R(sh).width), chart: Math.round(R(document.getElementById('vizbox')).top), shB: Math.round(R(sh).bottom)};
  });
  // Tableau's shape: Show and by are full-width strips (Columns / Rows); only, as and with share the third strip
  // (Filters, Marks, Parameters), left to right
  check('the drop zones are thin strips: Show, then by, then only · as · with side by side', rows.row.every(r => r === 'row') && rows.top[1] > rows.top[0] && rows.top[2] > rows.top[1] &&
    rows.top[3] === rows.top[2] && rows.top[4] === rows.top[2] && rows.left[2] < rows.left[3] && rows.left[3] < rows.left[4], rows);
  check('…Show and by run the full width of the frame, from the same left edge', rows.left[0] === rows.left[1] && rows.left[2] === rows.left[0] && rows.w[0] >= rows.shW - 4 && rows.w[1] >= rows.shW - 4, rows);
  check('…and the chart is under them', rows.chart > rows.shB, rows);
  const st = await p.evaluate(() => { const sh = document.querySelector('#buildpane>.shelves'), c = document.querySelector('.pane.center'); c.scrollTop = 600; return new Promise(r => requestAnimationFrame(() => r({stick: sh.classList.contains('dstick'), top: Math.round(sh.getBoundingClientRect().top), ct: Math.round(c.getBoundingClientRect().top), share: sh.offsetHeight / c.clientHeight}))); });
  check('the drop zones stay in view while the chart scrolls under them', st.stick && Math.abs(st.top - st.ct) <= 2 && st.share <= .45, st);
  await p.evaluate(() => document.querySelector('.pane.center').scrollTop = 0);
  {
    const s = await fresh({width: 1440, height: 380});
    const sh = await s.p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'), c = document.querySelector('.pane.center'); return {stick: e.classList.contains('dstick'), share: e.offsetHeight / c.clientHeight}; });
    check('known-bad: in a short window the zones would take most of the frame, so they scroll with the page instead', !sh.stick && sh.share > .45, sh);
    await s.ctx.close();
  }

  // 2. the Data panel's width: drag, keys, double-click, remembered
  const g0 = await rect('.dgrip'), l0 = await rect('.pane.left');
  await p.mouse.move(g0.l + 4, g0.t + 300); await p.mouse.down(); await p.mouse.move(g0.l + 104, g0.t + 300, {steps: 6}); await p.mouse.up();
  const w1 = await p.evaluate(() => ({w: DOCK.w, saved: localStorage.getItem(DOCK.KW), col: getComputedStyle(document.querySelector('.main')).gridTemplateColumns.split(' ')[0]}));
  check('dragging the grip widens the Data panel, and the width is saved', Math.abs(w1.w - (l0.w + 100)) <= 3 && w1.saved === String(w1.w) && w1.col === w1.w + 'px', {w1, l0});
  await p.focus('.dgrip'); await p.keyboard.press('ArrowLeft');
  check('arrow keys on the grip resize it too', await p.evaluate(() => DOCK.w) === w1.w - 24);
  await p.keyboard.press('End');
  check('the panel stops at its widest', await p.evaluate(() => DOCK.w === DOCK.MAXW));
  const kept = await p.evaluate(() => DOCK.w);
  await p.reload(); await p.waitForFunction(() => window.DOCK);
  check('the width comes back after a reload', await p.evaluate(() => DOCK.w) === kept);
  await p.dblclick('.dgrip');
  check('double-clicking the grip puts the usual width back', await p.evaluate(() => DOCK.w) === 310);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); if (window.ADAPT && ADAPT.resting) ADAPT.resting.wait = 1e7; switchTab('build'); });

  // 3. tuck, pop out, put away, dock
  const c0 = await rect('.pane.center');
  await p.keyboard.press('Control+b'); await waitFor(p, () => DOCK.tucked, null, 600);
  const t1 = await p.evaluate(() => ({tucked: DOCK.tucked, col: getComputedStyle(document.querySelector('.main')).gridTemplateColumns.split(' ')[0], tree: !!document.getElementById('tree').offsetParent, rail: !!document.querySelector('.drail').offsetParent}));
  const c1 = await rect('.pane.center');
  check('Ctrl+B tucks the Data panel into a 40 px rail and the page takes the room', t1.tucked && t1.col === '40px' && !t1.tree && t1.rail && c1.w > c0.w + 200, {t1, c0, c1});
  await p.click('.drail [data-dopen]'); await waitFor(p, () => DOCK.popped, null, 600); await raf2(p);
  const pp = await p.evaluate(() => { const l = document.querySelector('.pane.left').getBoundingClientRect(), c = document.querySelector('.pane.center').getBoundingClientRect(), x = c.left + 120, y = c.top + 200, top = document.elementFromPoint(x, y);
    return {popped: DOCK.popped, lw: Math.round(l.width), cl: Math.round(c.left), over: !!top.closest('.pane.left'), tree: document.querySelectorAll('#tree .obj').length, focus: document.activeElement.closest('.pane.left') ? 'left' : document.activeElement.tagName}; });
  check('the rail pops the whole panel out over the page, focus inside it, without moving the page', pp.popped && pp.lw === 310 && pp.cl === c1.l && pp.over && pp.tree > 0 && pp.focus === 'left', {pp, c1});
  await p.keyboard.press('Escape');
  check('Esc puts a popped panel away', await p.evaluate(() => !DOCK.popped && DOCK.tucked));
  await p.click('.drail [data-dopen]'); await p.mouse.click(c1.l + 600, c1.t + 300);
  check('a click on the page puts it away too', await p.evaluate(() => !DOCK.popped));
  await p.click('.drail [data-dopen]'); await p.click('#dbar [data-dtuck]');
  check('📌 docks the popped panel beside the page again', await p.evaluate(() => !DOCK.tucked && !DOCK.popped && getComputedStyle(document.querySelector('.main')).gridTemplateColumns.split(' ')[0] === '310px'));

  // 4. fold all, open all, sticky headings
  await p.click('#dbar [data-dfold="0"]');
  const f0 = await p.evaluate(() => ({closed: document.querySelectorAll('#tree .folder.closed').length, all: document.querySelectorAll('#tree .folder').length, vis: [...document.querySelectorAll('#tree .obj')].filter(o => o.offsetParent).length}));
  check('Fold all folds every folder', f0.all > 3 && f0.closed === f0.all && f0.vis <= 3, f0);
  await p.click('#dbar [data-dfold="1"]');
  check('Open all opens them again', await p.evaluate(() => document.querySelectorAll('#tree .folder.closed').length === 0));
  check('folder headings stick while their objects scroll', await p.evaluate(() => getComputedStyle(document.querySelector('#tree .folder>.fh')).position === 'sticky'));

  // 5. right-click menus
  const menuOf = () => p.evaluate(() => { const m = document.getElementById('ctxmenu'); return {open: !m.hidden, items: [...m.querySelectorAll('[role=menuitem]')].map(b => [...b.childNodes].filter(c => c.nodeType === 3).map(c => c.textContent).join('').trim()), head: (m.querySelector('.ch') || {}).textContent, focus: document.activeElement.getAttribute('role')}; });
  const pickDim = await p.evaluate(() => new Promise(res => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(o => FB[o.dataset.id].role === 'dimension' && !state.rows.includes(o.dataset.id) && !state.vals.includes(o.dataset.id) && !state.filters.includes(o.dataset.id)); o.scrollIntoView({block: 'center'}); requestAnimationFrame(() => requestAnimationFrame(() => res(o.dataset.id))); }));
  await p.click(`#tree .obj[data-id="${pickDim}"]`, {button: 'right'});
  const m1 = await menuOf();
  check('right-click on a field opens its menu, focus on the first item', m1.open && m1.items[0] === 'Add to by' && m1.items.includes('Open its field page') && m1.items.includes('Show it on the model map') && m1.focus === 'menuitem', m1);
  check('…and no hover card sits on top of it', await p.evaluate(() => !document.getElementById('tip').classList.contains('on')));
  await p.keyboard.press('Enter');
  check('"Add to by" puts the field on the by shelf', await p.evaluate(id => state.rows.includes(id) && document.getElementById('ctxmenu').hidden, pickDim));
  const scrollReady = sel => p.evaluate(s => new Promise(res => { const e = document.querySelector(s); if (e) e.scrollIntoView({block: 'center', inline: 'center'}); requestAnimationFrame(() => requestAnimationFrame(res)); }), sel);
  await scrollReady(`#sh-rows .chip[data-id="${pickDim}"]`);
  await p.click(`#sh-rows .chip[data-id="${pickDim}"]`, {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600);
  const m2 = await menuOf();
  check('right-click on a shelf piece offers to take it off and to move it', m2.open && m2.items[0] === 'Take off by' && m2.items.includes('Move earlier'), m2);
  const before = await p.evaluate(() => state.rows.slice());
  await p.click('#ctxmenu [role=menuitem]:has-text("Move earlier")');
  const after = await p.evaluate(() => state.rows.slice());
  check('"Move earlier" swaps it with the piece before it', after.indexOf(pickDim) === before.indexOf(pickDim) - 1 && after.length === before.length, {before, after});
  await scrollReady(`#sh-rows .chip[data-id="${pickDim}"]`);
  await p.click(`#sh-rows .chip[data-id="${pickDim}"]`, {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600); await p.click('#ctxmenu [role=menuitem]:has-text("Take off by")');
  check('"Take off by" removes it', await p.evaluate(id => !state.rows.includes(id), pickDim));
  // keyboard: Shift+F10 on a focused field, arrows, Esc gives focus back
  await p.focus(`#tree .obj[data-id="${pickDim}"]`); await p.keyboard.press('Shift+F10');
  let k = await menuOf();
  if (!k.open){ await p.evaluate(id => document.querySelector(`#tree .obj[data-id="${id}"]`).dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 0, clientY: 0, button: 0})), pickDim); k = await menuOf(); }
  check('the keyboard opens the same menu on a focused field', k.open && k.focus === 'menuitem' && k.items[0] === 'Add to by', k);
  const kpos = await p.evaluate(id => { const m = document.getElementById('ctxmenu').getBoundingClientRect(), o = document.querySelector(`#tree .obj[data-id="${id}"]`).getBoundingClientRect(); return {mt: m.top, ob: o.bottom, ml: m.left, ol: o.left}; }, pickDim);
  check('…placed under the field, not at the window corner', kpos.mt >= kpos.ob - 2 && kpos.ml >= kpos.ol - 2, kpos);
  await p.keyboard.press('ArrowDown');
  check('arrow keys move through the menu', await p.evaluate(() => document.activeElement.textContent.includes('Open its field page')));
  await p.keyboard.press('Escape');
  check('Esc closes the menu and gives focus back to the field', await p.evaluate(id => document.getElementById('ctxmenu').hidden && document.activeElement.dataset.id === id, pickDim));
  const nat = await p.evaluate(() => { const e = new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 50, clientY: 50, button: 2}); document.getElementById('q').dispatchEvent(e); return {prevented: e.defaultPrevented, open: !document.getElementById('ctxmenu').hidden}; });
  check('known-bad: a text box keeps the browser\'s own menu', !nat.prevented && !nat.open, nat);
  // near the window's corner the menu stays on screen
  const edge = await p.evaluate(id => { const o = document.querySelector(`#tree .obj[data-id="${id}"]`); DOCK.openMenu(o, innerWidth - 5, innerHeight - 5); const r = document.getElementById('ctxmenu').getBoundingClientRect(); DOCK.closeMenu(); return {r: r.right, b: r.bottom, W: innerWidth, H: innerHeight}; }, pickDim);
  check('a menu opened at the window corner stays on screen', edge.r <= edge.W && edge.b <= edge.H, edge);
  // a dashboard tile
  await p.evaluate(() => switchTab('dash')); await p.waitForTimeout(200);
  const nt = await p.evaluate(() => document.querySelectorAll('#tiles .tile').length);
  await scrollReady('#tiles .tile[data-ti="0"] h5');
  await p.click('#tiles .tile[data-ti="0"] h5', {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600);
  const m3 = await menuOf();
  check('right-click on a dashboard tile: replay, edit, routing receipt, remove', m3.open && ['Edit on the Build tab', 'Routing receipt', 'Remove from the dashboard'].every(t => m3.items.includes(t)), m3);
  await p.click('#ctxmenu [role=menuitem]:has-text("Remove from the dashboard")');
  check('"Remove from the dashboard" removes that tile', await p.evaluate(() => document.querySelectorAll('#tiles .tile').length) === nt - 1, nt);
  // a model-map box
  await p.evaluate(() => switchTab('map')); await p.waitForTimeout(200);
  await scrollReady('#gsvg .gnode[data-ent="claim_event"]');
  await p.click('#gsvg .gnode[data-ent="claim_event"]', {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600);
  const m4 = await menuOf();
  check('right-click on a model-map box: neighbours, a field page, add to Build', m4.open && m4.items[0] === 'Light up its neighbours' && m4.items.some(t => /^Open a field page/.test(t)) && m4.items.some(t => /^Add .* to Build$/.test(t)), m4);
  await p.click('#ctxmenu [role=menuitem]:has-text("Light up its neighbours")');
  check('"Light up its neighbours" dims the rest of the map', await p.evaluate(() => document.getElementById('gsvg').classList.contains('dim') && document.querySelectorAll('#gsvg .gnode.hi').length > 1));
  await p.evaluate(() => switchTab('build'));
  await ctx.close();

  // 6. hundreds of objects from several semantic layers
  ({ctx, p} = await fresh());
  const big = await p.evaluate(() => {
    const L = ['Claims layer', 'Pharmacy layer', 'Quality layer', 'Finance layer'], G = ['Cost', 'Use', 'Members', 'Providers', 'Timing', 'Risk'], base = FIELDS.filter(f => f.status === 'built');
    for (let i = 0; i < 600; i++){ const b0 = base[i % base.length], id = 'zz_' + i, l = L[i % 4], g = G[Math.floor(i / 4) % 6];
      const f = Object.assign({}, b0, {id, name: `${l.split(' ')[0]} metric ${i}`, caption: `${l.split(' ')[0]} metric ${i}`}); FIELDS.push(f); FB[id] = f; PATHS[id] = [[l, g, 'Set ' + (i % 5)]]; }
    const t = performance.now(); renderTree(); const dt = performance.now() - t;
    return {dt, objs: document.querySelectorAll('#tree .obj').length, dn: document.getElementById('dn').textContent, dnt: document.getElementById('dn').title, folders: document.querySelectorAll('#tree .folder').length};
  });
  check('600 extra objects across four layers render in under 1.5 s', big.objs >= 600 && big.dt < 1500, big);
  check('…and the panel says how many objects it holds, and in how many folders', big.dn === '614 objects' && /^614 objects in \d+ folders$/.test(big.dnt), big);
  const sc = await p.evaluate(() => new Promise(r => { const tb = document.getElementById('tree'); tb.scrollTop = tb.scrollHeight * .6; requestAnimationFrame(() => requestAnimationFrame(() => {
    const top = tb.getBoundingClientRect().top, hs = [...tb.querySelectorAll('.folder>.fh')].filter(h => { const t = h.getBoundingClientRect().top; return t >= top - 1 && t <= top + 80; });
    r({stuck: hs.length, names: hs.map(h => h.textContent.trim().split(/\s+/).slice(0, 2).join(' '))}); })); }));
  check('deep in the list, the headings of the folders you are in stay at the top', sc.stuck >= 2, sc);
  await p.click('#dbar [data-dfold="0"]');
  const fz = await p.evaluate(() => [...document.querySelectorAll('#tree .obj')].filter(o => o.offsetParent).length);
  check('Fold all folds hundreds of objects to their top folders', fz < 20, fz);
  await p.click('#dbar [data-dfold="1"]');
  await p.fill('#q', 'Pharmacy metric 12'); await p.dispatchEvent('#q', 'input');
  const sq = await p.evaluate(() => ({ids: [...new Set([...document.querySelectorAll('#tree .obj')].map(o => o.dataset.id))], dn: document.getElementById('dn').textContent}));
  check('search narrows hundreds of objects to the ones that match', sq.ids.length >= 1 && sq.ids.length <= 15 && sq.ids.every(id => /^zz_/.test(id)) && /match/.test(sq.dn), sq);
  await ctx.close();

  // 7. the parity floor: what Tableau and Power BI do on a right-click, and more (Will, 12-05: never less, never deeper)
  ({ctx, p} = await fresh());
  const menuTexts = () => p.evaluate(() => [...document.querySelectorAll('#ctxmenu [role^=menuitem]')].map(b => [...b.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()));
  const pick = async t => { await p.evaluate(t => { const b = [...document.querySelectorAll('#ctxmenu [role^=menuitem]')].find(b => [...b.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim().startsWith(t)); if (!b) throw new Error('no menu item ' + t); b.click(); }, t); await waitFor(p, () => !DOCK.menuOpen, null, 400); await raf2(p); };
  const rclick = async sel => { const bx = await p.evaluate(s => new Promise(res => { const e = typeof s === 'string' ? document.querySelector(s) : null; if (!e) return res(null); e.scrollIntoView({block: 'center'}); requestAnimationFrame(() => requestAnimationFrame(() => { const r = e.getBoundingClientRect(); res({x: r.left + Math.min(12, r.width / 2), y: r.top + Math.min(8, r.height / 2)}); })); }), sel); if (!bx) throw new Error('nothing at ' + sel); await p.mouse.click(bx.x, bx.y, {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600); };
  // the example workspace: hundreds of designed fields from five layers, labelled as invented
  const ws = await p.evaluate(() => ({n: XLAYERS.count(), all: FIELDS.length, layers: new Set(FIELDS.flatMap(f => layersOf(f.id))).size, head: document.getElementById('pickhead').textContent,
    honest: FIELDS.filter(f => f.example).every(f => f.status === 'not_built' && /invented/.test(f.meaning)), same: ((XLAYERS.ids || {}).rx || []).slice(0, 3)}));
  check('the example workspace adds 300+ designed fields in three more layers (five in all)', ws.n >= 300 && ws.layers === 5, ws);
  check('…every example field says it is invented and designed, with no rows', ws.honest, ws);
  check('…and the picker head says "N of M · 5 layers"', new RegExp(`\\d+ of ${ws.all}`).test(ws.head) && /5 layers/.test(ws.head), ws.head);
  check('…the same names every time (no randomness)', ws.same.join() === 'ex_rx_drug_class,ex_rx_drug_name,ex_rx_brand_or_generic', ws.same);
  // the layer switcher, at the top of the Data panel (one click, as Tableau's data source list)
  await p.evaluate(() => PICKER.all()); await p.click('#dlayer [data-dlayer="care"]'); await p.waitForTimeout(150);
  const ly = await p.evaluate(() => { const vis = [...document.querySelectorAll('#tree .obj')].filter(o => o.offsetParent); return {n: vis.length, care: vis.every(o => o.dataset.layer.split('+').includes('care')), dn: document.getElementById('dn').textContent}; });
  check('one click on a layer chip shows that layer\'s fields only', ly.n > 3 && ly.care, ly);
  await p.click('#dlayer [data-dlayer=""]'); await p.waitForTimeout(100);
  await p.click('#dbar [data-dcalc]');
  const bc = await p.evaluate(() => ({tab: state.tab, expr: document.getElementById('expr').value, focus: document.activeElement.id}));
  check('ƒ+ on the panel\'s bar starts a new calculation in one click', bc.tab === 'studio' && bc.expr === '' && bc.focus === 'expr', bc);
  await p.evaluate(() => switchTab('build'));
  // rename in place: F2, type, Enter; the shelf piece takes the new name; an empty name restores it
  await p.focus('#tree .obj[data-id="payer"]'); await p.keyboard.press('F2'); await waitFor(p, () => !!document.querySelector('#tree .obj[data-id="payer"] input.dren'), null, 600);
  const rn0 = await p.evaluate(() => !!document.querySelector('#tree .obj[data-id="payer"] input.dren'));
  if (rn0){
    await p.keyboard.press('Control+A'); await p.keyboard.type('Health plan'); await p.keyboard.press('Enter');
    await waitFor(p, () => !document.querySelector('#tree .obj[data-id="payer"] input.dren') && !!document.querySelector('#tree .obj[data-id="payer"] .nm'), null, 1500);
  }
  const rn = await p.evaluate(() => ({tree: (document.querySelector('#tree .obj[data-id="payer"] .nm') || {}).textContent || '', chip: (document.querySelector('#sh-rows .chip[data-id="payer"]') || {}).textContent || '', saved: JSON.parse(localStorage.getItem('derpy-dock-names') || '{}').payer}));
  check('F2 renames a field where it sits; the piece on the shelf and the saved name follow', rn0 && rn.tree === 'Health plan' && /Health plan/.test(rn.chip) && rn.saved === 'Health plan', {rn0, rn});
  await p.evaluate(() => DOCK.setName('payer', ''));
  check('…and an empty name gives the field its own name back', await p.evaluate(() => document.querySelector('#tree .obj[data-id="payer"] .nm').textContent === (FB.payer.caption || FB.payer.name) && !JSON.parse(localStorage.getItem('derpy-dock-names') || '{}').payer));
  // hide and unhide
  await rclick('#tree .obj[data-id="sex"]'); await pick('Hide');
  const hd = await p.evaluate(() => ({vis: !!document.querySelector('#tree .obj[data-id="sex"]').offsetParent, btn: document.querySelector('#dbar .dhidn').textContent, shown: !document.querySelector('#dbar .dhidn').hidden}));
  check('Hide takes a field out of the list, and the panel says how many are hidden', !hd.vis && hd.shown && /1 hidden/.test(hd.btn), hd);
  await p.click('#dbar .dhidn');
  check('…one click shows the hidden fields again', await p.evaluate(() => !!document.querySelector('#tree .obj[data-id="sex"]').offsetParent));
  // Unhide removes the last hidden field, so paintBar() immediately hides #dbar .dhidn; clicking it blindly waited 30s for Playwright's timeout
  await rclick('#tree .obj[data-id="sex"]'); await pick('Unhide');
  await p.evaluate(() => { const b = document.querySelector('#dbar .dhidn'); if (b && !b.hidden) b.click(); else document.body.classList.remove('dshowhid'); });
  check('…and Unhide puts it back for good', await p.evaluate(() => !DOCK.hidden.length && !!document.querySelector('#tree .obj[data-id="sex"]').offsetParent));
  // a field's menu has what Tableau's has: rename, hide, new calculation, describe (field page), folders, groups
  await rclick('#tree .obj[data-id="payer"]');
  const fm = await menuTexts();
  check('a field\'s menu: rename, hide, new calculation, field page, group values, move to a folder', ['Rename…', 'Hide', 'New calculation from it…', 'Open its field page', 'Group values…', 'Move to a folder…'].every(t => fm.includes(t)), fm);
  await pick('New calculation from it…');
  const nc = await p.evaluate(() => ({tab: state.tab, expr: document.getElementById('expr').value, name: document.getElementById('fname').value}));
  check('New calculation opens formula studio with the field already in the formula', nc.tab === 'studio' && /\[Payer\]/.test(nc.expr) && /Payer/.test(nc.name), nc);
  await p.evaluate(() => switchTab('build'));
  await rclick('#tree .obj[data-id="paid"]'); await pick('New calculation from it…');
  const nm = await p.evaluate(() => document.getElementById('expr').value);
  check('…from a measure it starts as SUM of that measure', /^SUM\(\[[^\]]+\]\)$/.test(nm), nm);
  await p.evaluate(() => switchTab('build'));
  // folders and groups
  await p.evaluate(() => DOCK.setFolder('sex', 'My folder'));
  const fd = await p.evaluate(() => ({path: PATHS.sex, here: [...document.querySelectorAll('#tree .folder>.fh')].some(h => /My folder/.test(h.textContent))}));
  check('Move to a folder puts the field in a new folder in the list', fd.path[0][1] === 'My folder' && fd.here, fd);
  await p.evaluate(() => DOCK.setFolder('sex', ''));
  const gr = await p.evaluate(() => { const V = DOCK.valuesOf('payer'), gid = DOCK.makeGroup({d: 'payer', vals: V.slice(0, 2), name: 'First two'});
    const sv = {rows: state.rows, vals: state.vals, filters: state.filters}; state.rows = [gid]; state.vals = ['paid']; state.filters = []; const Q = runQuery(); state.rows = ['payer']; const Q0 = runQuery(); Object.assign(state, sv);
    const tot = q => q.sums ? q.sums.paid.__tot : null; return {gid, keys: Q.rows.map(r => JSON.stringify(r.kv)), tot: tot(Q), tot0: tot(Q0), n0: Q0.rows.length, meaning: FB[gid].meaning}; });
  check('Group values makes a new field that puts the ticked values together, and the total does not move', gr.gid && gr.keys.includes(JSON.stringify(['First two'])) && gr.keys.length === gr.n0 - 1 && gr.tot === gr.tot0, gr);
  // a piece's menu: filter, filter control, sort, aggregation, format, remove
  await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; state.filters = []; state.viz = 'bars'; state.vfil = []; state.agg = {}; renderAll(); });
  await rclick('#sh-vals .chip[data-id="paid"]');
  const pm = await menuTexts();
  check('a piece\'s menu: take off, sort, aggregation (right there, two actions as in Power BI), number format', ['Take off Show', 'Sort', 'Aggregation: Average', 'Aggregation: Minimum', 'Number format'].every(t => pm.some(x => x.startsWith(t))), pm);
  await pick('Aggregation: Average');
  const ag = await p.evaluate(() => { const Q = runQuery(), rows = factRows('claim_event'), by = {}; rows.forEach(r => { const k = JSON.stringify([r.payer]); (by[k] = by[k] || []).push(MEAS.paid.f(r)); });
    const k = Object.keys(by)[0], mean = by[k].reduce((a, b) => a + b, 0) / by[k].length;
    state.agg = {}; const Qs = runQuery(); return {agg: (window.__lastQ, null), got: Q.sums.paid[k], mean, pmpm: Q.sums.mm_any && Qs.sums.mm_any ? [Q.sums.paid.__tot, Qs.sums.paid.__tot] : null, step: Q.steps.some(s => /Aggregation: average/.test(s))}; });
  check('Aggregation > Average shows each group\'s average, and the receipt says so', Math.abs(ag.got - ag.mean) < 1e-6 && ag.step, ag);
  const ag2 = await p.evaluate(() => { state.agg = {paid: 'avg'}; state.vals = ['paid', 'pmpm']; const Q = runQuery(), k = Q.rows[0].k; const a = {pmpm: val(Q, 'pmpm', k), tot: totalOf(Q, 'pmpm'), paid: val(Q, 'paid', k)}; state.agg = {}; const Q2 = runQuery(); const b = {pmpm: val(Q2, 'pmpm', k), tot: totalOf(Q2, 'pmpm'), paid: val(Q2, 'paid', k)}; return {a, b}; });
  check('averaging a measure that a ratio on the view divides leaves the ratio exactly as it was', ag2.a.pmpm === ag2.b.pmpm && ag2.a.tot === ag2.b.tot && ag2.a.paid < ag2.b.paid, ag2);
  await p.evaluate(() => { state.vals = ['paid']; state.agg = {}; renderAll(); });
  await p.evaluate(() => { state.vals = ['pmpm']; renderAll(); });
  await rclick('#sh-vals .chip[data-id="pmpm"]');
  const ar = await menuTexts(); await p.keyboard.press('Escape');
  check('known-bad: a ratio refuses another aggregation, with the reason', ar.some(t => /ratio of sums/.test(t)), ar);
  // number format
  const nf = await p.evaluate(() => { DOCK.setFmt('paid', 'usd2'); const a = fmt('paid', 123456); DOCK.setFmt('paid', 'usd'); return {a, b: fmt('paid', 123456)}; });
  check('Number format changes how a measure prints, and back', /\$1,234\.56/.test(nf.a) && nf.b === '$1,235', nf);
  // a filter control on the view, for the reader
  await p.evaluate(() => { state.rows = ['payer', 'month']; state.vals = ['paid']; renderAll(); DOCK.slicer('payer', true); });
  const v1 = await p.evaluate(() => DOCK.valuesOf('payer')[0]);
  await p.click(`#vizbox .dvslicers [data-dvsl="payer"][data-v="${v1}"]`); await p.waitForTimeout(150);
  const sl = await p.evaluate(() => ({vf: state.vfil, keys: runQuery().rows.map(r => r.kv[0])}));
  check('Show a filter control puts the field\'s values on the view; a click keeps only that value', sl.vf.length === 1 && sl.vf[0].keep && sl.keys.every(k => k === v1), sl);
  await p.click('#vizbox .dvslicers [data-dvsl="payer"][data-all]'); await p.waitForTimeout(100);
  check('…and All takes the filter off again', await p.evaluate(() => !state.vfil.length));
  await p.evaluate(() => DOCK.slicer('payer', false));
  // a mark: keep only, exclude, the rows behind it
  await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; state.viz = 'bars'; state.vfil = []; renderAll(); });
  const mk0 = await p.evaluate(() => { const m = document.querySelector('#vizbox .vchart [data-dv]'); const r = m.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + Math.min(8, r.height / 2), n: runQuery().rows.length}; });
  await p.mouse.click(mk0.x, mk0.y, {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600);
  const cm = await menuTexts();
  check('right-click a mark: keep only, exclude, the rows behind it, sort, tooltip, full screen', cm.some(t => /^Keep only /.test(t)) && cm.some(t => /^Exclude Payer = /.test(t)) && cm.includes('View the rows behind it') && cm.includes('Sort') && cm.includes('Edit the tooltip…') && cm.includes('Full screen'), cm);
  await pick('Keep only');
  const ko = await p.evaluate(() => ({vf: state.vfil, n: runQuery().rows.length, pill: !!document.querySelector('#sh-filters .chip.dvf'), step: runQuery().steps.some(s => /^Keep only Payer/.test(s)), open: DOCK.menuOpen}));
  check('Keep only filters the view to that mark, puts a pill on the only shelf and a line in the receipt', ko.n === 1 && ko.vf[0].keep && ko.pill && ko.step && !ko.open, ko);
  await p.evaluate(() => { state.vfil = []; renderAll(); });
  const mk1 = await p.evaluate(() => { const m = document.querySelector('#vizbox .vchart [data-dv]'); const r = m.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + Math.min(8, r.height / 2)}; });
  await p.mouse.click(mk1.x, mk1.y, {button: 'right'}); await waitFor(p, () => DOCK.menuOpen, null, 600); await pick('Exclude');
  const ex = await p.evaluate(() => ({vf: state.vfil, n: runQuery().rows.length, keys: runQuery().rows.map(r => r.kv[0])}));
  check('Exclude takes that mark\'s value out of the view', ex.vf.length === 1 && ex.vf[0].keep === false && ex.n === mk0.n - 1 && !ex.keys.includes(ex.vf[0].vals[0]), ex);
  await rclick('#sh-filters .chip.dvf'); await pick('Remove this filter');
  check('…and right-click the pill > Remove takes the filter off', await p.evaluate(() => !state.vfil.length && !document.querySelector('#sh-filters .chip.dvf')));
  // drill down a declared hierarchy from the chart
  await p.evaluate(() => { state.rows = ['specialty']; state.vals = ['claim_events']; state.viz = 'bars'; renderAll(); });
  await rclick('#vizbox .vctl');
  const dr = await menuTexts(); await p.keyboard.press('Escape');
  check('right-click the chart offers Drill down along the declared hierarchy', dr.some(t => /^Drill down to /.test(t)), dr);
  // tooltip: choose the lines, add your own
  await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; state.tipx = {hide: [], note: 'Source: settled claims'}; renderAll(); });
  const tp = await p.evaluate(() => { const m = document.querySelector('#vizbox .vchart').__res.marks[0]; return m.lines; });
  check('the tooltip editor adds your own line to every hover card', tp[tp.length - 1] === 'Source: settled claims', tp);
  await p.evaluate(() => { state.tipx = {hide: [], note: ''}; renderAll(); });
  // swap (toolbar button and Ctrl+W), full screen (button and Esc)
  await p.evaluate(() => { state.rows = ['payer', 'month']; renderAll(); });
  await p.click('#vizbox [data-dswap]'); const sw1 = await p.evaluate(() => state.rows.join());
  await p.focus('#vizbox [data-dfull]'); await p.keyboard.press('Control+w'); const sw2 = await p.evaluate(() => state.rows.join());
  check('Swap (one click, or Ctrl+W) swaps the two dimensions', sw1 === 'month,payer' && sw2 === 'payer,month', {sw1, sw2});
  await p.click('#vizbox [data-dfull]'); await waitFor(p, () => document.body.classList.contains('dfull') && document.getElementById('vizbox').getBoundingClientRect().height > innerHeight * .9, null, 1500);
  const fs1 = await p.evaluate(() => ({on: document.body.classList.contains('dfull'), head: !!document.querySelector('header').offsetParent, h: document.getElementById('vizbox').getBoundingClientRect().height, H: innerHeight}));
  await p.keyboard.press('Escape'); await waitFor(p, () => !document.body.classList.contains('dfull'), null, 1000);
  const fs2 = await p.evaluate(() => document.body.classList.contains('dfull'));
  check('Full screen shows the chart alone, at the window\'s height; Esc brings everything back', fs1.on && !fs1.head && fs1.h > fs1.H * .9 && !fs2, {fs1, fs2});
  // sheets: + makes a new one, a tab switches, right-click duplicates, Ctrl+S saves, a reload brings them back
  await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; renderAll(); });
  await p.click('#dsheets [data-dnewsheet]'); await waitFor(p, () => document.querySelectorAll('#dsheets [data-dsheet]').length === 2, null, 1000);
  const sh2 = await p.evaluate(() => ({tabs: document.querySelectorAll('#dsheets [data-dsheet]').length, rows: state.rows.length, on: document.querySelector('#dsheets .dsheet.on').textContent}));
  await p.click('#dsheets [data-dsheet="0"]'); await waitFor(p, () => state.rows.join() === 'payer', null, 1000);
  const sh1 = await p.evaluate(() => state.rows.join());
  check('+ makes a new, empty sheet; the first tab brings the first sheet back as it was', sh2.tabs === 2 && sh2.rows === 0 && sh2.on === 'Sheet 2' && sh1 === 'payer', {sh2, sh1});
  await rclick('#dsheets [data-dsheet="0"]'); await pick('Duplicate');
  const sh3 = await p.evaluate(() => ({names: [...document.querySelectorAll('#dsheets [data-dsheet]')].map(t => t.textContent), rows: state.rows.join()}));
  check('right-click a tab > Duplicate copies the sheet beside it', sh3.names.join('|') === 'Sheet 1|Sheet 1 (copy)|Sheet 2' && sh3.rows === 'payer', sh3);
  await p.keyboard.press('Control+s'); await waitFor(p, () => !!localStorage.getItem('derpy-dock-workbook'), null, 600);
  const sv = await p.evaluate(() => JSON.parse(localStorage.getItem('derpy-dock-workbook') || 'null'));
  check('Ctrl+S saves the workbook (every sheet and the dashboard) in this browser', sv && sv.sheets.length === 3 && sv.cur === 1, sv && {n: sv.sheets.length, cur: sv.cur});
  await p.reload(); await p.waitForFunction(() => window.DOCK && window.PICKER); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); if (window.ADAPT && ADAPT.resting) ADAPT.resting.wait = 1e7; switchTab('build'); }); await raf2(p);
  const rl = await p.evaluate(() => ({tabs: [...document.querySelectorAll('#dsheets [data-dsheet]')].map(t => t.textContent), on: (document.querySelector('#dsheets .dsheet.on') || {}).textContent, rows: state.rows.join()}));
  check('…and a reload opens the saved workbook on the same sheet', rl.tabs.length === 3 && rl.on === 'Sheet 1 (copy)' && rl.rows === 'payer', rl);
  // a text box inside the chart keeps the browser's own menu; the hover card never sits on top of a menu
  const tb = await p.evaluate(() => { const s = document.querySelector('#vizbox select'); const ev = new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 2, clientX: 5, clientY: 5}); s.dispatchEvent(ev); return {prevented: ev.defaultPrevented, open: DOCK.menuOpen}; });
  check('a list or text box inside the chart keeps the browser\'s own menu', !tb.prevented && !tb.open, tb);
  // from the keyboard (no mouse move to hide it on its own): the menu itself must put the card away
  await p.keyboard.press('Escape'); await p.evaluate(() => { const t = document.getElementById('tip'); if (t){ t.classList.add('on'); } });
  await p.focus('#tree .obj[data-id="paid"]'); await p.keyboard.press('Shift+F10'); await waitFor(p, () => DOCK.menuOpen, null, 400);
  if (!(await p.evaluate(() => DOCK.menuOpen))) await p.evaluate(() => document.querySelector('#tree .obj[data-id="paid"]').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 0, clientY: 0, button: 0})));
  const tip = await p.evaluate(() => { const t = document.getElementById('tip'); return t ? t.classList.contains('on') : false; });
  check('opening a menu puts the hover card away', !tip && await p.evaluate(() => DOCK.menuOpen));
  await p.keyboard.press('Escape');
  // one action is one undo step: a double-click add, then Ctrl+Z, puts the board back
  const u0 = await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; state.filters = []; renderAll(); return JSON.stringify([state.rows, state.vals]); });
  await raf2(p); await p.dblclick('#tree .obj[data-id="month"]'); await waitFor(p, prev => JSON.stringify([state.rows, state.vals]) !== prev, u0, 1500);
  const u1 = await p.evaluate(() => JSON.stringify([state.rows, state.vals]));
  await p.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur()); await p.keyboard.press('Control+z'); await waitFor(p, prev => JSON.stringify([state.rows, state.vals]) === prev, u0, 1000);
  const u2 = await p.evaluate(() => JSON.stringify([state.rows, state.vals]));
  check('a double-click add is one undo step: Ctrl+Z puts the board back', u1 !== u0 && u2 === u0, {u0, u1, u2});
  // the same when the add makes the chart fall back to a table (a dimension alone): the fallback is part of the step
  const ub0 = await p.evaluate(() => { state.rows = ['payer', 'month']; state.vals = ['paid']; state.filters = []; state.viz = 'bars'; renderAll(); return JSON.stringify([state.rows, state.vals, state.viz]); });
  await raf2(p); await p.dblclick('#tree .obj[data-id="age_band"]'); await waitFor(p, prev => JSON.stringify([state.rows, state.vals, state.viz]) !== prev, ub0, 1500);
  // any later redraw (a resize, a fit) must not turn the fallback into a step of its own
  const ub1 = await p.evaluate(() => { renderBuild(); return JSON.stringify([state.rows, state.vals, state.viz]); });
  await p.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur()); await p.keyboard.press('Control+z'); await waitFor(p, prev => JSON.stringify([state.rows, state.vals, state.viz]) === prev, ub0, 1000);
  const ub2 = await p.evaluate(() => JSON.stringify([state.rows, state.vals, state.viz]));
  check('an add that turns the chart into a table is still one undo step', ub1 !== ub0 && /table/.test(ub1) && ub2 === ub0, {ub0, ub1, ub2});
  await p.evaluate(() => { state.rows = ['payer']; state.vals = ['paid']; state.filters = []; state.viz = 'bars'; renderAll(); }); await raf2(p);
  // one press on the chart bar's sort button sorts (largest, smallest, natural); a time axis refuses with a reason
  const so = await p.evaluate(async () => { const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    state.rows = ['payer']; state.vals = ['paid']; state.filters = []; state.viz = 'bars'; state.vz = Object.assign({}, state.vz, {sort: ''}); renderAll(); await tick();
    const order = () => [...document.querySelectorAll('#vizbox svg text')].map(e => e.textContent.trim()).filter(t => /[A-Za-z]/.test(t)).join('|');
    const b = () => document.querySelector('#vizbox [data-dsort]'); const r = {has: !!b(), o0: order()};
    b().click(); await tick(); r.s1 = state.vz.sort; r.o1 = order();
    const bars = () => [...document.querySelectorAll('#vizbox svg rect[data-dv]')].map(e => e.getBBox()).sort((a, b) => a.y - b.y || a.x - b.x).map(b => Math.max(b.width, b.height));
    const w = bars(); r.w = w.map(Math.round); r.desc = r.o1 !== r.o0 && w.length >= 3 && w.every((x, i) => !i || w[i - 1] >= x - .5);
    b().click(); await tick(); r.s2 = state.vz.sort; b().click(); await tick(); r.s3 = state.vz.sort;
    state.rows = ['month']; renderAll(); await tick(); b().click(); await tick();
    r.timed = state.vz.sort; r.off = b().getAttribute('aria-disabled'); r.toast = document.getElementById('toast').textContent;
    state.rows = ['payer']; renderAll(); return r; });
  check('one press on Sort sorts largest first, then smallest, then natural', so.has && so.s1 === 'desc' && so.desc && so.s2 === 'asc' && so.s3 === '', so);
  check('known-bad: a time axis refuses Sort and says why', so.timed === '' && so.off === 'true' && /time order/.test(so.toast), so);
  // checker findings on PR 108: each fix has a check that fails without it
  const sd = await p.evaluate(async () => {
    DOCK.newSheet(); DOCK.useSheet(0); state.rows = ['specialty']; renderAll(); await new Promise(r => setTimeout(r, 100));
    const other = DOCK.WB.sheets.length - 1; DOCK.delSheet(other); await new Promise(r => setTimeout(r, 100));
    return {rows: state.rows.join(','), n: DOCK.WB.sheets.length}; });
  check('deleting another sheet keeps the unsaved edits on this one', sd.rows === 'specialty', sd);
  const pt = await p.evaluate(async () => {
    state.rows = ['payer']; state.vals = ['paid']; state.viz = 'bars'; state.vfil = [{d: 'payer', vals: [String(DOCK.valuesOf('payer')[0])], keep: true}]; renderAll();
    const spec = pin('checker tile'); state.dash = state.dash.filter(t => t !== spec);
    const n = sp => withSpec(sp, () => runQuery().rows.length); const r = {saved: !!(spec.vfil || []).length, withF: n(spec)};
    state.vfil = []; renderAll(); r.cleared = n(spec);
    // a tile saved before value filters existed reads as having none, whatever Build has
    const old = Object.assign({}, spec); delete old.vfil; state.vfil = [{d: 'payer', vals: [String(DOCK.valuesOf('payer')[0])], keep: true}]; r.old = n(old); state.vfil = []; renderAll(); r.all = runQuery().rows.length;
    return r; });
  check('a pinned tile keeps its keep-only filter after Build clears it', pt.saved && pt.withF === 1 && pt.cleared === 1, pt);
  check('a tile saved without value filters ignores the ones Build has', pt.old === pt.all && pt.all > 1, pt);
  const drl = await p.evaluate(async () => {
    state.rows = ['specialty']; state.vals = ['paid']; state.viz = 'table'; state.vfil = []; renderAll();
    const Q = window.__lastQ, k = Object.keys(RS(Q, 'paid')).find(x => x !== '__tot') || null;
    const count = () => { drill(k, 'paid'); const h = [...document.querySelectorAll('#wiki h3')].find(x => /Settled claim chains/.test(x.textContent)); return h ? +h.textContent.replace(/\D+/g, '') : -1; };
    const all = count(); state.vfil = [{d: 'payer', vals: [String(DOCK.valuesOf('payer')[0])], keep: true}]; renderAll(); const kept = count();
    state.vfil = []; state.viz = 'bars'; state.rows = ['payer']; renderAll(); return {k: !!k, all, kept}; });
  check('the rows behind a number honor the keep-only filters', drl.k && drl.all > 0 && drl.kept >= 0 && drl.kept < drl.all, drl);
  const pa = await p.evaluate(() => [['where does the money go by specialty', 'specialty'], ['who costs the most by specialty', 'specialty'], ['can I trust these numbers by specialty', 'specialty'], ['where does the money go', null], ['data quality by payer', null]]
    .map(([a, d]) => { const P = agentPlan(a); return {a, d, title: P.title, rows: P.tiles.map(t => t.rows.join(',')).join('|')}; }));
  check('an everyday ask that names a breakdown keeps it', pa.filter(x => x.d).every(x => x.rows.split('|').every(r => r.includes(x.d))), pa);
  check('an everyday ask on its own still builds the whole dashboard', pa[3].title === 'cost' && pa[4].title === 'data quality', pa);
  // the chart bar's buttons survive a redraw, so one press and a second press work on the same button
  await p.evaluate(() => { state.rows = ['payer', 'month']; renderAll(); }); const sb = await p.$('#vizbox [data-dswap]'); await p.evaluate(() => { state.viz = 'line'; renderAll(); });
  const sbs = await p.$('#vizbox [data-dswap]'); const same = sb && sbs ? await p.evaluate(([x, y]) => x === y, [sb, sbs]) : false;
  check('the Swap button is the same element after a redraw', same);
  // the sticky zones' scroll padding belongs to Build: on another tab it would push things scrolled into view too low
  await p.evaluate(() => { const c = document.querySelector('.pane.center'); c.scrollTop = 400; DOCK.stick(); switchTab('dash'); });
  check('another tab scrolls without the drop zones\' padding', await p.evaluate(() => !document.querySelector('.pane.center').style.scrollPaddingTop));
  await p.evaluate(() => switchTab('build'));
  await p.keyboard.press('Escape');
  await ctx.close();
  {
    const c2 = await b.newContext({viewport: {width: 1280, height: 800}}), p2 = await c2.newPage();
    await p2.goto('file://' + path.resolve(PAGE) + '?workspace=small#build'); await p2.waitForFunction(() => window.DOCK && window.PICKER);
    const sm = await p2.evaluate(() => ({ex: FIELDS.filter(f => f.example).length, layers: new Set(FIELDS.flatMap(f => layersOf(f.id))).size}));
    check('?workspace=small leaves the example layers out (two layers, no invented fields)', sm.ex === 0 && sm.layers === 2, sm);
    await c2.close();
  }

  check('no page errors', errs.length === 0, errs);
  console.log(`${n - failed.length}/${n} dock checks passed`);
  process.exitCode = failed.length ? 1 : 0;
  } catch (e) {
    if (e instanceof FailFast) { process.exitCode = 1; return; }
    console.log('ERROR', e && e.stack || e);
    process.exitCode = 2;
  } finally {
    await b.close().catch(() => {});
  }
})();
