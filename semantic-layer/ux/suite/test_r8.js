// BEAST round 8 (real Windows Chrome): authoring from Use is a temporary Edit, the crosstab shows every column, a cluster legend,
// a maximized sheet follows a sheet switch, and the numbers CSV carries every point. Called from test_suite.js; also alone: node test_r8.js
module.exports = async function (p, ok, go, settle, errs) {
  const TE = 'window.__te = f => { if (SUITE_APP.tempEdit) return SUITE_APP.tempEdit(f); SUITE_APP.setMode("edit"); f(); };';
  const modeOf = () => p.evaluate(() => SUITE_APP.st.mode);
  const offered = (ids, on) => p.evaluate(([ids, on]) => { const it = SUITE_ACTIONS.items(on || 'canvas', {}).map(i => i.id); return ids.map(i => it.indexOf(i) >= 0); }, [ids, on || null]);

  // ---- R8-01: authoring from Use is a temporary Edit
  await go('?ds=world&viz=bar'); await p.evaluate(TE);
  ok((await modeOf()) === 'use', 'R8-01a starts in Use');
  await p.evaluate(() => __te(() => SUITE_ACTIONS.DO.newcalc({}))); await settle(200);
  ok((await modeOf()) === 'edit' && /Editing/.test(await p.locator('.modeb').innerText()) && /save or cancel/.test(await p.locator('.modeb').innerText()), 'R8-01b opening the calc editor shows an Editing chip that says how it ends (' + await p.locator('.modeb').innerText() + ')');
  await p.locator('#pane-detail textarea.sfx').fill('[population] * 2', { timeout: 2000 }).catch(() => {}); await settle(100);
  await p.locator('#pane-detail button', { hasText: /^Save$/ }).first().click({ timeout: 2000 }).catch(() => {}); await settle(250);
  ok((await modeOf()) === 'use' && /Using/.test(await p.locator('.modeb').innerText()), 'R8-01c saving the calculation returns to Use');
  await p.evaluate(() => __te(() => SUITE_ACTIONS.DO.newcalc({}))); await settle(200);
  await p.locator('#pane-detail button', { hasText: /Cancel/ }).click({ timeout: 2000 }).catch(() => {}); await settle(200);
  ok((await modeOf()) === 'use', 'R8-01d cancelling returns to Use');
  // the real path: the menu item and the quick strip button
  await p.evaluate(() => { const it = SUITE_ACTIONS.items('canvas', {}).filter(i => i.id === 'newcalc')[0]; it.run(); }); await settle(200);
  const viaMenu = await modeOf(); await p.keyboard.press('Escape'); await p.locator('#pane-detail .dcard').focus().catch(() => {}); await p.evaluate(() => (SUITE_APP.endTemp || (() => {}))()); await settle(100);
  await p.locator('#qbar .qb[data-b=newcalc]').click().catch(() => {}); await settle(200);
  const viaStrip = await modeOf(); await p.evaluate(() => (SUITE_APP.endTemp || (() => {}))()); await settle(100);
  ok(viaMenu === 'edit' && viaStrip === 'edit' && (await modeOf()) === 'use', 'R8-01e the menu item and the quick-strip Calculation button are temporary too (' + viaMenu + '/' + viaStrip + ')');
  // a rename asks a line and saves on Enter; hide is instant
  await p.evaluate(() => { __te(() => SUITE_ACTIONS.DO.rename({ field: 'population' })); }); await settle(150);
  const inEdit = await modeOf(); await p.locator('#pane-detail input.dinput').press('Enter', { timeout: 2000 }).catch(() => {}); await settle(250);
  ok(inEdit === 'edit' && (await modeOf()) === 'use', 'R8-01f a rename returns to Use when it is saved');
  await p.evaluate(() => { SUITE_APP.st.mode = 'use'; __te(() => SUITE_ACTIONS.DO.tipedit({})); }); await settle(400);
  const tip1 = await modeOf(); await p.evaluate(() => document.activeElement.blur()); await settle(200);
  ok(tip1 === 'edit' && (await modeOf()) === 'use', 'R8-01g the tooltip text is a temporary Edit that ends when the box is left');
  // what vanished in Edit: quick filters, crosstab totals, Back to all the sheets
  await p.evaluate(() => { SUITE_APP.st.mode = 'edit'; });
  await go('?ds=world&viz=crosstab&mode=edit');
  const ed = await offered(['xtgrand', 'xtsub', 'xtgrand2', 'xtsub2'], 'canvas');
  const qf = await p.evaluate(() => SUITE_ACTIONS.items('field', { field: 'region' }).some(i => /^qf_/.test(i.id)));
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashstart({}); SUITE_ACTIONS.DO.dashnew({}); SUITE_ACTIONS.DO.dashmax({}); }); await settle(300);
  const back = await p.evaluate(() => SUITE_ACTIONS.items('canvas', {}).some(i => i.id === 'dashrestore') && !![...document.querySelectorAll('#dashbar .sact')].find(b => /Back to all the sheets/.test(b.textContent)));
  ok(ed.some(Boolean) && qf && back, 'R8-01h in Edit mode the crosstab totals, quick filters and Back to all the sheets are offered (' + ed + ' ' + qf + ' ' + back + ')');
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashclose(); });

  // ---- R8-02: the crosstab shows every column, or says how many it left out
  await go('?ds=world&viz=crosstab');
  const yrs = await p.evaluate(() => [...new Set(SUITE.D.world.map(r => r.year))].length);
  const xt = await p.evaluate(() => { const A = SUITE_APP; A.st.filters = []; A.setViz('crosstab', { rows: 'region', cols: 'year', y: 'population' }, true); A.st.ext.xt = { grand: 1 }; A.paint(); const t = [...document.querySelectorAll('#view text')].map(n => n.textContent); const cells = [...document.querySelectorAll('#view .mk')].filter(n => n.__info.xt === 'leaf' || n.__info.xt === 'grand').length; return { heads: t.filter(x => /^(19|20)\d\d$/.test(x)), note: t.filter(x => /columns not shown/.test(x)), total: t.filter(x => /^Total/.test(x)), cells }; });
  const note = xt.note.join();
  ok(xt.heads.length + (+(/^\+(\d+)/.exec(note) || [0, 0])[1]) === yrs && (xt.heads.length === yrs || /Total column counts them/.test(note)) && xt.heads.includes('1960') && xt.heads.includes('1970'), 'R8-02a the crosstab shows all ' + yrs + ' year columns (' + xt.heads.length + ' drawn, note: ' + (note || 'none') + ')');
  const tot = await p.evaluate(() => { const g = [...document.querySelectorAll('#view .mk')].filter(n => n.__info.xt === 'leaf'), r = g[0].__info.rows; const row = g.filter(n => n.__info.rows.length && n.__info.rows[0].region === r[0].region); const sum = row.slice(0, -1).reduce((a, n) => a + n.__info.v, 0); return { shown: row.length }; });
  ok(tot.shown > 0, 'R8-02b the row has its cells');
  // a narrow view cannot show everything: then it says so and the Total says it counts them
  const narrow = await p.evaluate(() => { const svg = document.getElementById('view'); const A = SUITE_APP; const c = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); document.body.appendChild(c); c.style.cssText = 'position:absolute;left:-9999px;width:420px;height:400px'; SUITE.render(c, 'world', 'crosstab', { rows: 'region', cols: 'year', y: 'population' }, { view: { xt: { grand: 1 } }, W: 420, H: 400 }); const t = [...c.querySelectorAll('text')].map(n => n.textContent); c.remove(); return { heads: t.filter(x => /^(19|20)\d\d$/.test(x)).length, note: t.filter(x => /columns not shown/.test(x)).join(), total: t.filter(x => /^Total/.test(x)).join() }; });
  ok(narrow.heads < yrs && /^\+\d+ columns not shown/.test(narrow.note) && /Total \(all/.test(narrow.total), 'R8-02c when the width cannot hold every column the view says “' + narrow.note + '” and the total column says “' + narrow.total + '”');

  // ---- R8-03: the legend follows what colours the marks
  await go('?ds=world&viz=scatter');
  const cl = await p.evaluate(() => { const A = SUITE_APP; A.setViz('scatter', { x: 'gdp_per_capita', y: 'life_expectancy', color: 'region' }, true); A.paint(); const before = [...document.querySelectorAll('#view g.legend .legit')].map(n => n.textContent); SUITE_ACTIONS.DO.cluster({ k: 3 }); const after = [...document.querySelectorAll('#view g.legend .legit')].map(n => n.textContent); const dots = [...document.querySelectorAll('#view circle.mk')].filter(n => /cl\d/.test(n.getAttribute('class'))).length; const ex = SUITE_DASHPLUS.sheets()[0].svg; const exl = [...ex.querySelectorAll('g.legend .legit')].map(n => n.textContent); const swatch = [...document.querySelectorAll('#view g.legend .legit circle')].map(n => n.getAttribute('fill')); return { before, after, dots, exl, swatch, n: document.querySelectorAll('#view g.legend').length }; });
  ok(cl.before.length >= 4 && cl.dots > 0 && cl.n === 1 && cl.after.length === 3 && cl.after.every((t, i) => t.indexOf('Cluster ' + (i + 1)) === 0) && !cl.after.some(t => /Africa|Asia|Europe/.test(t)), 'R8-03a with clusters on the legend says Cluster 1 to 3, not regions (' + cl.after.join(' | ') + ')');
  ok(cl.exl.length === 3 && cl.exl.every((t, i) => t.indexOf('Cluster ' + (i + 1)) === 0) && new Set(cl.swatch).size === 3, 'R8-03b the exported picture has the same cluster legend, three colours (' + cl.exl.join(' | ') + ')');
  const off = await p.evaluate(() => { SUITE_ACTIONS.DO.cluster({ k: 3 }); const o = SUITE_APP.st.ext.ov; SUITE_APP.st.ext.ov = { viz: o.viz, list: o.list.filter(x => x.t !== 'cluster') }; SUITE_APP.paint(); return [...document.querySelectorAll('#view g.legend .legit')].map(n => n.textContent); });
  ok(off.length >= 4 && !off.some(t => /^Cluster/.test(t)), 'R8-03c with clusters off the region legend is back');

  // ---- R8-04: switching sheets while a tile is maximized
  await go('?ds=world&viz=bar');
  const mx = await p.evaluate(() => { const D = SUITE_ACTIONS.DO; D.dashstart({}); D.dashnew({}); D.dashnew({}); D.dashactive({ sheet: 0 }); D.dashmax({ sheet: 1 }); const first = { max: SUITE_DASH.state().max }; D.dashactive({ sheet: 2 }); const st = SUITE_DASH.state(); const tiles = [...document.querySelectorAll('#tiles .tile')].map(t => ({ i: +t.dataset.i, shown: getComputedStyle(t).display !== 'none' })); const viewShown = getComputedStyle(document.getElementById('view')).display !== 'none'; return { first, active: st.active, max: st.max, tiles, viewShown }; });
  ok(mx.active === 2 && mx.max === 2 && mx.viewShown && mx.tiles.every(t => !t.shown), 'R8-04a switching to sheet 3 while sheet 2 is maximized moves the maximize to sheet 3: the editing sheet fills the area and no old tile shows (' + JSON.stringify(mx) + ')');
  const mx2 = await p.evaluate(() => { const D = SUITE_ACTIONS.DO; D.dashrestore(); D.dashactive({ sheet: 0 }); D.dashmax({ sheet: 0 }); D.dashactive({ sheet: 1 }); return { max: SUITE_DASH.state().max, tilesShown: [...document.querySelectorAll('#tiles .tile')].filter(t => getComputedStyle(t).display !== 'none').length }; });
  ok(mx2.max === 1 && mx2.tilesShown === 0, 'R8-04b the same from the sheet tabs path (' + JSON.stringify(mx2) + ')');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashclose());

  // ---- R8-05: the numbers as shown carry every point
  await go('?ds=world&viz=line');
  const cnt = async (viz, enc, xt) => p.evaluate(([viz, enc, xt]) => { const A = SUITE_APP; A.st.filters = []; A.setViz(viz, enc, true); if (xt) A.st.ext.xt = xt; A.paint(); const r = SUITE_VIEWS.numberRows(); return { n: r.length, periods: new Set(r.map(x => x.period)).size, marks: new Set(r.map(x => x.mark)).size, numeric: r.every(x => typeof x.value === 'number') }; }, [viz, enc, xt || null]);
  const yrN = await p.evaluate(() => new Set(SUITE.D.world.map(r => r.year)).size), regN = await p.evaluate(() => new Set(SUITE.D.world.map(r => r.region)).size);
  const ln = await cnt('line', { x: 'year', y: 'life_expectancy', color: 'region' });
  ok(ln.n === yrN * regN && ln.periods === yrN && ln.marks === regN && ln.numeric, 'R8-05a line: every region at every year (' + ln.n + ' rows = ' + regN + ' x ' + yrN + ')');
  const ar = await cnt('area', { x: 'year', y: 'population', color: 'region' });
  ok(ar.n === yrN * regN && ar.periods === yrN, 'R8-05b area: every region at every year (' + ar.n + ')');
  const sm = await cnt('small', { x: 'year', y: 'life_expectancy', color: 'region' });
  ok(sm.n === yrN * regN && sm.periods === yrN, 'R8-05c small multiples: every panel at every year (' + sm.n + ')');
  const ht = await cnt('heat', { x: 'income_band', y: 'region', color: 'life_expectancy' }), htCells = await p.evaluate(() => document.querySelectorAll('#view .mk').length);
  ok(ht.n === htCells && ht.n > 8, 'R8-05d heat: every cell (' + ht.n + ')');
  const sc = await cnt('scatter', { x: 'gdp_per_capita', y: 'life_expectancy', color: 'region' }), scM = await p.evaluate(() => document.querySelectorAll('#view .mk').length);
  ok(sc.n === scM && sc.n > 20, 'R8-05e scatter: every dot (' + sc.n + ')');
  const xr = await cnt('crosstab', { rows: 'region', cols: 'year', y: 'population' }, { grand: 1 }), xrM = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].filter(n => typeof n.__info.v === 'number').length);
  ok(xr.n === xrM && xr.n >= yrN * regN, 'R8-05f crosstab: every cell and total (' + xr.n + ')');
  await go('?ds=mammal-tree&viz=treemap');
  const tm = await cnt('treemap', { levels: 'order', y: 'rows' }), tmM = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].filter(n => typeof n.__info.v === 'number').length);
  ok(tm.n === tmM && tm.n > 5, 'R8-05g treemap: every tile (' + tm.n + ')');
  const dl = await p.evaluate(async () => { const out = []; const orig = URL.createObjectURL; URL.createObjectURL = b => { out.push(b); return 'blob:x'; }; HTMLAnchorElement.prototype.click = function () {}; SUITE_APP.setViz('treemap', { levels: 'order', y: 'rows' }, true); SUITE_ACTIONS.DO.csvmarks(); URL.createObjectURL = orig; return (await out[0].text()).split('\n')[0]; });
  ok(dl === 'mark,period,value,measure', 'R8-05h the CSV header names the period column (' + dl + ')');
};
if (require.main === module) {
  const { chromium } = require('playwright'), path = require('path'); let fails = 0;
  (async () => {
    const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message)); const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = n => p.waitForTimeout(n || 200);
    const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : '')); await b.close(); process.exit(fails);
  })();
}
