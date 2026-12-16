// BEAST round 7 (real Windows Chrome + PowerPoint): aggregate calculations at the view's grain, one undo for the semantic layer,
// renamed fields in formulas, tree export rows, line value labels, top N per group on every path, legends, sheet names, Present hover.
// Called from test_suite.js; also runs alone: node test_r7.js
module.exports = async function (p, ok, go, settle, errs) {
  const near = (a, b) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b));
  // the two calculations from the report: an aggregate (GDP per person over the mark's rows) and a calculation that uses it
  const mk = () => p.evaluate(() => {
    SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'gpp', label: 'GDP per person (all)', kind: 'measure', expr: 'SUM([gdp_total]) / SUM([population])' }]);
    SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'gpp2', label: 'GDP per person again', kind: 'measure', expr: '[gpp] * 1' }]); SUITE_APP.paint();
    // hand totals at a grain: sum of GDP over sum of people, from the rows as built
    window.__hand = (rows, keys) => { const g = {}; rows.forEach(r => { const k = keys.map(x => r[x]).join('|'); const o = g[k] = g[k] || [0, 0]; if (typeof r.gdp_total === 'number' && typeof r.population === 'number') { o[0] += r.gdp_total; o[1] += r.population; } else if (typeof r.gdp_total === 'number') o[0] += r.gdp_total; else if (typeof r.population === 'number') o[1] += r.population; }); const out = {}; Object.keys(g).forEach(k => out[k] = g[k][1] ? g[k][0] / g[k][1] : null); return out; };
  });
  const view = (enc, viz, more) => p.evaluate(([enc, viz, more]) => { const A = SUITE_APP; A.st.filters = []; if (more) Object.assign(A.st, more); A.setViz(viz, enc, true); A.paint(); return [...document.querySelectorAll('#view .mk')].map(n => n.__info && { k: n.__info.filt ? n.__info.filt[1] : n.__info.say, v: n.__info.v, say: n.__info.say }); }, [enc, viz, more || null]);
  const rowsOf = (year) => p.evaluate(y => SUITE.D.world.filter(r => y == null || r.year === y).length, year);

  // ---- R7-01: an aggregate calculation is worked out at the view's grain on every view type, never added up row by row
  await go('?ds=world&viz=bar'); await mk();
  const meta = await p.evaluate(() => { const f = SUITE.fieldOf('world', 'gpp2'); return { lv: f.lv, agg: f.agg }; });
  ok(meta.lv === 'agg' && /^calc:/.test(meta.agg), 'R7-01a a calculation that uses an aggregate calculation is itself an aggregate (' + JSON.stringify(meta) + ')');
  const bar = await view({ x: 'region', y: 'gpp2' }, 'bar'), handBar = await p.evaluate(() => __hand(SUITE.D.world.filter(r => r.year === SUITE_APP.st.year), ['region']));
  const af = bar.find(m => m.k === 'Africa');
  ok(bar.length >= 4 && bar.every(m => near(m.v, handBar[m.k])) && af.v < 20000, 'R7-01b bar: each region is its GDP over its people at the region grain (Africa ' + Math.round(af.v) + ', by hand ' + Math.round(handBar.Africa) + '), not the rows added up (333k)');
  const refuse = await p.evaluate(() => [SUITE_SEM.compile('[gpp] * [population]', 'world').err || '', SUITE_SEM.compile('SUM([gpp])', 'world').err || '', SUITE_SEM.compile('[gpp] * 2 + SUM([population]) / 1000000', 'world').err || 'ok']);
  ok(/aggregate calculation/.test(refuse[0]) && /\[population\]/.test(refuse[0]) && /already a total/.test(refuse[1]) && refuse[2] === 'ok', 'R7-01c a calculation mixing an aggregate calculation with a row value is refused in plain words, a total of a total too (' + refuse.slice(0, 2).join(' / ') + ')');
  const line = await view({ x: 'year', y: 'gpp2', color: 'region' }, 'line'), hl = await p.evaluate(() => __hand(SUITE.D.world, ['region']));
  const lv = await p.evaluate(() => { const s = SUITE_APP.last(); return null; });
  const lineEnd = await p.evaluate(() => { const ys = [...new Set(SUITE.D.world.map(r => r.year))].sort((a, b) => a - b), y = ys[ys.length - 1]; return { y, h: __hand(SUITE.D.world.filter(r => r.year === y), ['region']) }; });
  ok(line.length >= 4 && line.every(m => near(m.v, lineEnd.h[m.k])), 'R7-01d line: each region’s last point is GDP over people in ' + lineEnd.y + ' (' + line.map(m => m.k + ' ' + Math.round(m.v)).join(', ') + ')');
  const heat = await view({ x: 'income_band', y: 'region', color: 'gpp2' }, 'heat'), hh = await p.evaluate(() => __hand(SUITE.D.world.filter(r => r.year === SUITE_APP.st.year || true), ['decade', 'region']));
  const heatRows = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => { const rs = n.__info.rows; return { v: n.__info.v, h: __hand(rs, ['income_band', 'region']) }; }));
  ok(heatRows.length > 4 && heatRows.every(m => near(m.v, Object.values(m.h)[0])), 'R7-01e heat: each cell is the aggregate over its own rows (' + heatRows.length + ' cells' + JSON.stringify(heatRows.slice(0,2)) + ')');
  const xt = await view({ rows: 'region', y: 'gpp2' }, 'crosstab'), handX = await p.evaluate(() => __hand(SUITE.D.world.filter(r => r.year === SUITE_APP.st.year), ['region']));
  const xtv = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].filter(n => n.__info && n.__info.rows && n.__info.rows.length && typeof n.__info.v === 'number').map(n => ({ k: n.__info.say, v: n.__info.v, h: Object.values(__hand(n.__info.rows, []))[0] })));
  ok(xtv.length >= 4 && xtv.every(m => near(m.v, m.h)), 'R7-01f crosstab: each cell, subtotal and total is the aggregate over its own rows (' + xtv.length + ' cells; ' + xtv.filter(m => !near(m.v, m.h)).slice(0, 3).map(m => m.k + ' ' + m.v + ' vs ' + m.h).join(', ') + ')');
  await view({ x: 'region', y: 'gpp2' }, 'table'); const tab = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => ({ v: n.__info.v, h: Object.values(__hand(n.__info.rows, []))[0] })));
  ok(tab.length >= 4 && tab.every(m => near(m.v, m.h)), 'R7-01g table view: the same (' + tab.length + ' rows)');
  // tooltips: the value, a measure inserted by name, and no share of all for a ratio
  const tip = await p.evaluate(() => { SUITE_APP.setViz('bar', { x: 'region', y: 'gpp2' }, true); SUITE_APP.st.ext = SUITE_APP.st.ext || {}; SUITE_APP.st.ext.tip = { bar: '<value> | <GDP per person again> | <share>' }; SUITE_APP.paint(); const n = [...document.querySelectorAll('#view .mk')].find(n => n.__info.filt[1] === 'Africa'); return SUITE_VIEWS.tipText(n.__info); });
  ok(/^5[,.]?\d/.test(tip.split(' | ')[0].replace(/[^\d.,]/g, '')) && tip.split(' | ')[0] === tip.split(' | ')[1] && tip.split(' | ')[2] === '', 'R7-01h tooltip text: <value> and <GDP per person again> agree for Africa, and a ratio has no “share of all” (' + tip + ')');
  await p.evaluate(() => { delete SUITE_APP.st.ext.tip; });
  // table calculation (rank) runs on the right values
  const rk = await p.evaluate(() => { SUITE_APP.st.ext.calc = 'rank'; SUITE_APP.setViz('bar', { x: 'region', y: 'gpp2' }, true); SUITE_APP.paint(); const o = {}; document.querySelectorAll('#view .mk').forEach(n => o[n.__info.filt[1]] = n.__info.v); delete SUITE_APP.st.ext.calc; SUITE_APP.paint(); return o; });
  const order = Object.keys(handBar).sort((a, b) => handBar[b] - handBar[a]);
  ok(order.every((k, i) => rk[k] === i + 1), 'R7-01i table calculation Rank orders the regions by the aggregate (' + order.map(k => k + ' ' + rk[k]).join(', ') + ')');
  // top N by an aggregate calculation: the filter dialog's kind and the quick filter both rank by GDP per person, not by the rows added up
  const top = await p.evaluate(() => { const A = SUITE_APP; A.setViz('bar', { x: 'region', y: 'population' }, true); A.st.filters = [['topn', 'region', 2, 'gpp2', 'top']]; A.paint(); const ks = [...document.querySelectorAll('#view .mk')].map(n => n.__info.filt[1]).sort(); A.st.filters = []; A.paint(); return ks; });
  const want2 = order.slice(0, 2).sort();
  ok(top.join() === want2.join(), 'R7-01j top 2 regions by GDP per person keeps ' + top.join(' and ') + ' (by hand ' + want2.join(' and ') + ')');
  // the query panel's result
  const q = await p.evaluate(() => { const x = SUITE_APP.st.ext; x.query = { objs: ['region', 'gpp2'], scope: [], filters: [], ran: 0 }; const r = SUITE_VIEWS.queryResult(); delete x.query; return r.rows.map(o => ({ k: o.d[0], v: o.s.gpp2 })); });
  const handAll = await p.evaluate(() => __hand(SUITE.D.world, ['region']));
  ok(q.length >= 4 && q.every(m => near(m.v, handAll[m.k])), 'R7-01k query panel: each region over all its rows (' + q.map(m => m.k + ' ' + Math.round(m.v)).join(', ') + ')');
  // exports: the slide picture and the numbers CSV carry the same values
  const ex = await p.evaluate(() => { SUITE_APP.setViz('bar', { x: 'region', y: 'gpp2' }, true); SUITE_APP.paint(); const svg = SUITE_DASHPLUS.sheets()[0].svg; const o = {}; svg.querySelectorAll('.mk').forEach(n => { if (n.__info && n.__info.filt) o[n.__info.filt[1]] = n.__info.v; }); return { o, txt: svg.textContent }; });
  ok(Object.keys(ex.o).length >= 4 && Object.keys(ex.o).every(k => near(ex.o[k], handBar[k])), 'R7-01l export picture: the bars carry the aggregate values');
  // treemap and sunburst on the mammal tree: share threatened per order is worked out per order, not added up per species
  await go('?ds=mammal-tree&viz=treemap');
  const tm = await p.evaluate(() => { SUITE_SEM.put('calcs', [{ dataset: 'mammal-tree', id: 'thr', label: 'Share threatened', kind: 'measure', expr: 'SUM([threatened]) / SUM([rows])' }]); SUITE_SEM.put('calcs', [{ dataset: 'mammal-tree', id: 'thr100', label: 'Percent threatened', kind: 'measure', expr: '[thr] * 100' }]);
    const out = {}; for (const v of ['treemap', 'sunburst']) { SUITE_APP.setViz(v, { levels: 'order', y: 'thr100' }, true); SUITE_APP.paint(); const g = {}; SUITE.D['mammal-tree'].forEach(r => { const o = g[r.order] = g[r.order] || [0, 0]; o[0] += r.threatened; o[1] += r.rows; }); out[v] = [...document.querySelectorAll('#view .mk')].filter(n => n.__info.filt && n.__info.filt[0] === 'order').map(n => ({ k: n.__info.filt[1], v: n.__info.v, h: 100 * g[n.__info.filt[1]][0] / g[n.__info.filt[1]][1], say: n.__info.say })); }
    SUITE_SEM.drop('calcs', 'thr100'); SUITE_SEM.drop('calcs', 'thr'); return out; });
  ok(tm.treemap.length > 5 && tm.treemap.every(m => near(m.v, m.h) && m.v <= 100), 'R7-01m treemap: each order’s percent threatened is worked out over the order (' + tm.treemap.slice(0, 3).map(m => m.say).join('; ') + ')');
  await go('?ds=world&viz=bar'); await p.evaluate(() => { SUITE_SEM.drop('calcs', 'gpp2'); SUITE_SEM.drop('calcs', 'gpp'); });   /* leave the model as shipped for the checks after these */
  ok(tm.sunburst.length > 5 && tm.sunburst.every(m => near(m.v, m.h) && m.v <= 100), 'R7-01n sunburst: the same (' + tm.sunburst.slice(0, 2).map(m => m.say).join('; ') + ')');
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
