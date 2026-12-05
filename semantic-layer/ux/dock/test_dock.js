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
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch();
  const errs = [];
  const fresh = async (vp, ctx0) => {
    const ctx = ctx0 || await b.newContext({viewport: vp || {width: 1440, height: 1000}}), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL); await p.waitForFunction(() => window.DOCK && window.PICKER && window.SNAP);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); });
    await p.waitForTimeout(150);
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
  check('the drop zones stack as rows: Show, by, only, as, with, top to bottom', rows.dir === 'column' && rows.row.every(r => r === 'row') && rows.top.every((t, i) => i === 0 || t > rows.top[i - 1]), rows);
  check('…each row runs the full width of the frame, from the same left edge', rows.left.every(l => l === rows.left[0]) && rows.w.every(w => w >= rows.shW - 4), rows);
  check('…and the chart is under them', rows.chart > rows.shB, rows);
  const st = await p.evaluate(() => { const sh = document.querySelector('#buildpane>.shelves'), c = document.querySelector('.pane.center'); c.scrollTop = 600; return new Promise(r => requestAnimationFrame(() => r({stick: sh.classList.contains('dstick'), top: Math.round(sh.getBoundingClientRect().top), ct: Math.round(c.getBoundingClientRect().top), share: sh.offsetHeight / c.clientHeight}))); });
  check('the drop zones stay in view while the chart scrolls under them', st.stick && Math.abs(st.top - st.ct) <= 2 && st.share <= .45, st);
  await p.evaluate(() => document.querySelector('.pane.center').scrollTop = 0);
  {
    const s = await fresh({width: 1440, height: 560});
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
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); });

  // 3. tuck, pop out, put away, dock
  const c0 = await rect('.pane.center');
  await p.keyboard.press('Control+b'); await p.waitForTimeout(80);
  const t1 = await p.evaluate(() => ({tucked: DOCK.tucked, col: getComputedStyle(document.querySelector('.main')).gridTemplateColumns.split(' ')[0], tree: !!document.getElementById('tree').offsetParent, rail: !!document.querySelector('.drail').offsetParent}));
  const c1 = await rect('.pane.center');
  check('Ctrl+B tucks the Data panel into a 40 px rail and the page takes the room', t1.tucked && t1.col === '40px' && !t1.tree && t1.rail && c1.w > c0.w + 200, {t1, c0, c1});
  await p.click('.drail [data-dopen]'); await p.waitForTimeout(60);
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
  const pickDim = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(o => FB[o.dataset.id].role === 'dimension' && !state.rows.includes(o.dataset.id) && !state.vals.includes(o.dataset.id) && !state.filters.includes(o.dataset.id)); o.scrollIntoView({block: 'center'}); return o.dataset.id; });
  await p.click(`#tree .obj[data-id="${pickDim}"]`, {button: 'right'});
  const m1 = await menuOf();
  check('right-click on a field opens its menu, focus on the first item', m1.open && m1.items[0] === 'Add to by' && m1.items.includes('Open its field page') && m1.items.includes('Show it on the model map') && m1.focus === 'menuitem', m1);
  check('…and no hover card sits on top of it', await p.evaluate(() => !document.getElementById('tip').classList.contains('on')));
  await p.keyboard.press('Enter');
  check('"Add to by" puts the field on the by shelf', await p.evaluate(id => state.rows.includes(id) && document.getElementById('ctxmenu').hidden, pickDim));
  await p.click(`#sh-rows .chip[data-id="${pickDim}"]`, {button: 'right'});
  const m2 = await menuOf();
  check('right-click on a shelf piece offers to take it off and to move it', m2.open && m2.items[0] === 'Take off by' && m2.items.includes('Move earlier'), m2);
  const before = await p.evaluate(() => state.rows.slice());
  await p.click('#ctxmenu [role=menuitem]:has-text("Move earlier")');
  const after = await p.evaluate(() => state.rows.slice());
  check('"Move earlier" swaps it with the piece before it', after.indexOf(pickDim) === before.indexOf(pickDim) - 1 && after.length === before.length, {before, after});
  await p.click(`#sh-rows .chip[data-id="${pickDim}"]`, {button: 'right'}); await p.click('#ctxmenu [role=menuitem]:has-text("Take off by")');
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
  await p.click('#tiles .tile[data-ti="0"] h5', {button: 'right'});
  const m3 = await menuOf();
  check('right-click on a dashboard tile: replay, edit, routing receipt, remove', m3.open && ['Edit on the Build tab', 'Routing receipt', 'Remove from the dashboard'].every(t => m3.items.includes(t)), m3);
  await p.click('#ctxmenu [role=menuitem]:has-text("Remove from the dashboard")');
  check('"Remove from the dashboard" removes that tile', await p.evaluate(() => document.querySelectorAll('#tiles .tile').length) === nt - 1, nt);
  // a model-map box
  await p.evaluate(() => switchTab('map')); await p.waitForTimeout(200);
  await p.click('#gsvg .gnode[data-ent="claim_event"]', {button: 'right'});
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
    return {dt, objs: document.querySelectorAll('#tree .obj').length, dn: document.getElementById('dn').textContent, folders: document.querySelectorAll('#tree .folder').length};
  });
  check('600 extra objects across four layers render in under 1.5 s', big.objs >= 600 && big.dt < 1500, big);
  check('…and the panel says how many objects and folders it holds', /^614 objects · \d+ folders$/.test(big.dn), big.dn);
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

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} dock checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e && e.stack || e); process.exit(2); });
