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

  // ---- R7-02: Ctrl+Z and Ctrl+Y undo and redo every edit of the semantic layer, on the same stack as the view
  await go('?ds=world&viz=bar&mode=edit');
  const key = async k => { await p.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur()); await p.keyboard.press(k); await settle(150); };
  const has = (t, id) => p.evaluate(([t, id]) => SUITE_SEM.model(t).some(r => (r.id || r.hierarchy || r.value) === id), [t, id]);
  { // a bin and a calculation made through their own cards
    await p.evaluate(() => { const cc = SUITE_SEM.binCard(null, 'population'); cc.nm.value = 'People bins'; [...cc.querySelectorAll('button')].find(b => b.textContent === 'Save').click(); });
    const made = await p.evaluate(() => SUITE_SEM.model('bins').some(b => b.label === 'People bins'));
    await key('Control+z'); const gone = await p.evaluate(() => !SUITE_SEM.model('bins').some(b => b.label === 'People bins') && !SUITE.fieldOf('world', 'people_bins'));
    await key('Control+y'); const back = await p.evaluate(() => SUITE_SEM.model('bins').some(b => b.label === 'People bins'));
    await key('Control+z');
    ok(made && gone && back, 'R7-02a a bin made with its card goes with Ctrl+Z and comes back with Ctrl+Y (' + [made, gone, back] + ')');
    await p.evaluate(() => { const cc = SUITE_SEM.calcEditor(null); const ta = cc.querySelector('textarea'); ta.value = '[population] / 1000'; ta.dispatchEvent(new Event('input')); const nm = cc.querySelector('input'); nm.value = 'Thousands of people'; nm.dispatchEvent(new Event('input')); [...cc.querySelectorAll('button')].find(b => b.textContent === 'Save').click(); });
    const cm = await p.evaluate(() => SUITE_SEM.model('calcs').some(c => c.expr === '[population] / 1000'));
    await key('Control+z'); const cg = await p.evaluate(() => !SUITE_SEM.model('calcs').some(c => c.expr === '[population] / 1000'));
    ok(cm && cg, 'R7-02b a calculation saved from the editor goes with Ctrl+Z (' + [cm, cg] + ')');
  }
  { // every other kind of object, each one undo step
    const kinds = [
      ['groups', 'g7', () => SUITE_SEM.put('groups', [{ dataset: 'world', id: 'g7', label: 'G7 test', field: 'region', group: 'North', values: 'Europe|Americas', other: '' }])],
      ['sets', 's7', () => SUITE_SEM.put('sets', [{ dataset: 'world', id: 's7', label: 'S7 test', field: 'country', members: 'Japan|Chile', top: '', by: '', condition: '', combine: '', about: '' }])],
      ['params', 'p7', () => SUITE_SEM.put('params', [{ dataset: 'world', id: 'p7', label: 'P7 test', type: 'number', value: '3', min: '1', max: '9', step: '1', lov: '', about: '' }])],
      ['aliases', 'Africa', () => SUITE_SEM.put('aliases', [{ dataset: 'world', field: 'region', value: 'Africa', alias: 'Afrique' }])],
      ['hierarchies', 'h7', () => SUITE_SEM.put('hierarchies', [{ dataset: 'world', hierarchy: 'h7', label: 'H7 test', levels: 'income_band|country' }])],
      ['relations', 'r7', () => SUITE_SEM.put('relations', [{ id: 'r7', left: 'world', right: 'co2-map', keys: 'country=name', cardinality: 'many to many', about: '' }])]];
    const res = [];
    for (const [t, id, fn] of kinds) { await p.evaluate(fn); await p.evaluate(() => SUITE_APP.paint()); const a = await has(t, id); await key('Control+z'); const b = await has(t, id); await key('Control+y'); const c = await has(t, id); await key('Control+z'); res.push(t + ':' + (a && !b && c ? 'ok' : [a, b, c].join('/'))); }
    ok(res.every(r => /:ok$/.test(r)), 'R7-02c groups, sets, parameters, aliases, hierarchies and relationships each undo and redo (' + res.join(' ') + ')');
    await p.evaluate(() => { const C = SUITE_FIELDS.custom(); C.names.population = 'Headcount'; SUITE_FIELDS.save(C); SUITE_APP.paint(); });
    const rn = await p.evaluate(() => SUITE_FIELDS.label(SUITE.fieldOf('world', 'population'))); await key('Control+z');
    const rn2 = await p.evaluate(() => SUITE_FIELDS.label(SUITE.fieldOf('world', 'population')));
    ok(rn === 'Headcount' && rn2 !== 'Headcount', 'R7-02d a rename undoes (' + rn + ' → ' + rn2 + ')');
    await p.evaluate(() => { SUITE_ACTIONS.DO.swap ? 0 : 0; SUITE_APP.push(); SUITE_APP.st.sort = 'small'; SUITE_APP.paint(); SUITE_SEM.put('bins', [{ dataset: 'world', id: 'b7', label: 'B7', field: 'population', size: '1000000', about: '' }]); });
    const before = await p.evaluate(() => SUITE_APP.undoDepth()[0]); await key('Control+z');
    const one = await p.evaluate(() => !SUITE_SEM.model('bins').some(b => b.id === 'b7') && SUITE_APP.st.sort !== 'small');
    ok(one, 'R7-02e a view change and a model edit made in one action are one undo step (stack ' + before + ')');
  }
  { // signing in reloads the page with the person's rows; Ctrl+Z signs back out
    await p.evaluate(() => SUITE_SECURITY.signIn('kofi')); await p.waitForLoadState('load'); await settle(500);
    const inn = await p.evaluate(() => SUITE_SECURITY.restricted() && SUITE.D.world.every(r => r.region === 'Africa'));
    await key('Control+z'); await p.waitForLoadState('load'); await settle(600);
    const out = await p.evaluate(() => !SUITE_SECURITY.restricted() && SUITE.D.world.some(r => r.region !== 'Africa'));
    ok(inn && out, 'R7-02f signing in as Kofi is undone by Ctrl+Z (' + [inn, out] + ')');
    await p.evaluate(() => localStorage.removeItem('suite.user'));
  }

  // ---- R7-03: after a rename, formulas take the new name (and still the source name), autocomplete offers it, and formulas read with it
  await go('?ds=world&viz=bar&mode=edit');
  { const r = await p.evaluate(() => { const C = SUITE_FIELDS.custom(); C.names.gdp_total = 'Economy size'; SUITE_FIELDS.save(C); SUITE_APP.paint();
      const out = { neu: SUITE_SEM.compile('SUM([Economy size]) / SUM([population])', 'world'), src: SUITE_SEM.compile('SUM([gdp_total])', 'world'), old: SUITE_SEM.compile('SUM([GDP (whole country)])', 'world') };
      const cc = SUITE_SEM.calcEditor(null), ta = cc.ta; ta.value = '[Econ'; ta.selectionStart = ta.selectionEnd = ta.value.length; ta.dispatchEvent(new Event('input')); out.ac = [...cc.querySelectorAll('.sacit b')].map(b => b.textContent);
      ta.value = 'SUM([Economy size]) / 1000'; ta.dispatchEvent(new Event('input')); cc.querySelector('input').value = 'Economy in thousands'; cc.save(false);
      out.stored = SUITE_SEM.model('calcs').find(c => c.label === 'Economy in thousands').expr; out.fieldOk = !!SUITE.fieldOf('world', SUITE_SEM.model('calcs').find(c => c.label === 'Economy in thousands').id).lv;
      const row = SUITE_SEM.model('calcs').find(c => c.id === 'gdp_total' || c.label === 'GDP (whole country)'); const ed = SUITE_SEM.calcEditor(SUITE_SEM.model('calcs').find(c => c.label === 'Economy in thousands')); out.shown = ed.ta.value;
      out.chip = (document.querySelector('.chip[data-field="' + SUITE_SEM.model('calcs').find(c => c.label === 'Economy in thousands').id + '"] .sem') || {}).title || '';
      return { neu: !out.neu.err, src: !out.src.err, old: !out.old.err, ac: out.ac, stored: out.stored, shown: out.shown, fieldOk: out.fieldOk }; });
    ok(r.neu && r.src && r.old, 'R7-03a formulas accept the new display name [Economy size], the stored source name [gdp_total] and the model label');
    ok(r.ac.includes('Economy size'), 'R7-03b autocomplete offers the new name (' + r.ac.join(', ') + ')');
    ok(r.stored === 'SUM([GDP (whole country)]) / 1000' && r.shown === 'SUM([Economy size]) / 1000' && r.fieldOk, 'R7-03c a saved formula keeps the model label underneath (' + r.stored + ') and reads with the new name (' + r.shown + ')');
    await p.evaluate(() => { const C = SUITE_FIELDS.custom(); delete C.names.gdp_total; SUITE_FIELDS.save(C); SUITE_SEM.model('calcs').filter(c => c.label === 'Economy in thousands').forEach(c => SUITE_SEM.drop('calcs', c.id)); SUITE_APP.paint(); });
  }

  // ---- R7-04: the tree list exports the rows the screen shows (two columns when 18 px rows don't fit one) and says "+N more" visibly
  await go('?ds=mammal-tree&viz=tree');
  { const r = await p.evaluate(() => { const v = [...document.querySelectorAll('#view .mk')].map(n => n.__info.say.split(':')[0]), vm = (document.querySelector('#view .tmore') || {}).textContent || '';
      const svg = SUITE_DASHPLUS.sheets()[0].svg, e = [...svg.querySelectorAll('.mk')].map(n => n.__info ? n.__info.say.split(':')[0] : ''), em = (svg.querySelector('.tmore') || {}).textContent || '';
      const vb = svg.viewBox.baseVal, t = svg.querySelector('.tmore'), bb = t && t.getBBox(); return { v: v.length, e: e.length, same: v.join() === e.join(), vm, em, inside: bb && bb.y + bb.height <= vb.y + vb.height && bb.x >= vb.x }; });
    ok(r.v === 40 && r.e === r.v && r.same, 'R7-04a the exported tree holds the same ' + r.e + ' rows as the screen (' + r.v + ')');
    ok(/^\+[\d,]+ more not shown/.test(r.vm) && r.em === r.vm && r.inside, 'R7-04b the rows left out are said on screen and in the export: “' + r.em + '”');
  }

  // ---- R7-05: value labels on a line chart are drawn (each line's last point first, then the others where they fit), on screen, tiles and exports
  await go('?ds=world&viz=line');
  { await p.evaluate(() => { SUITE_ACTIONS.DO.labels({}); });
    const lap = `(svg) => { const ts = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim()).map(t => ({ ov: t.classList.contains('ovval'), b: t.getBBox(), s: t.textContent })); const v = ts.filter(t => t.ov); let bad = 0; v.forEach(a => ts.forEach(b => { if (a === b) return; const ox = Math.min(a.b.x + a.b.width, b.b.x + b.b.width) - Math.max(a.b.x, b.b.x), oy = Math.min(a.b.y + a.b.height, b.b.y + b.b.height) - Math.max(a.b.y, b.b.y); if (ox > 1 && oy > 1) bad++; })); return { n: v.length, bad, ends: [...svg.querySelectorAll('path.mk')].filter(n => n.__info && n.__info.pts).map(n => { const P = n.__info.pts[n.__info.pts.length - 1]; return v.some(t => Math.abs(t.b.x + t.b.width / 2 - P.x) < 40 && Math.abs(t.b.y - P.y) < 30); }) }; }`;
    const scr = await p.evaluate(`(${lap})(document.querySelector('#view'))`);
    ok(scr.n >= 12 && scr.bad === 0 && scr.ends.filter(Boolean).length >= 3, 'R7-05a on screen a line chart shows its values (' + scr.n + ' labels, ' + scr.ends.filter(Boolean).length + ' of ' + scr.ends.length + ' line ends labelled, ' + scr.bad + ' overlaps)');
    const ex = await p.evaluate(`(${lap})(SUITE_DASHPLUS.sheets()[0].svg)`);
    ok(ex.n >= 12 && ex.bad === 0 && ex.ends.filter(Boolean).length >= 3, 'R7-05b the exported picture too, at export text size (' + ex.n + ' labels, ' + ex.bad + ' overlaps)');
    await p.evaluate(() => { SUITE_ACTIONS.DO.dashstart({}); SUITE_ACTIONS.DO.dashnew({}); }); await settle(400);
    const tile = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile svg')].map(s => s.querySelectorAll('g.ov .ovval').length));
    ok(tile.length === 1 && tile[0] > 0, 'R7-05c the line sheet as a dashboard tile keeps its value labels (' + tile.join(',') + ')');
  }

  // ---- R7-06: Top N in each group works on every path and ranks what the view shows (its year), by the view's own measure
  await go('?ds=world&viz=table');
  { const hand = await p.evaluate(() => { const y = 2020, by = {}; SUITE.D.world.filter(r => r.year === y && typeof r.life_expectancy === 'number').forEach(r => (by[r.region] = by[r.region] || []).push(r)); const out = []; Object.values(by).forEach(rs => rs.sort((a, b) => b.life_expectancy - a.life_expectancy).slice(0, 2).forEach(r => out.push(r.country))); return out.sort(); });
    const wait = n => new Promise(r => setTimeout(r, n));
    const dlg = await p.evaluate(async () => { const A = SUITE_APP; A.st.filters = []; A.st.year = 2020; A.setViz('table', { x: 'country', y: 'life_expectancy' }, true); A.paint();
      SUITE_ACTIONS.DO.fdialog({ field: 'country' }); await new Promise(r => setTimeout(r, 80)); [...document.querySelectorAll('#fdlg .dtab')].find(b => b.textContent === 'Top').click(); await new Promise(r => setTimeout(r, 50));
      const by = document.querySelector('#fdlg .dbody select:not(.tper)~select') || [...document.querySelectorAll('#fdlg .dbody select')][1]; const measure = by ? by.value : '';
      const tn = document.querySelector('#fdlg .dbody input[type=number]'); tn.value = 2; tn.dispatchEvent(new Event('input')); const tp = document.querySelector('#fdlg .tper'); const opts = [...tp.options].map(o => o.textContent); tp.value = 'region'; tp.dispatchEvent(new Event('change'));
      [...document.querySelectorAll('#fdlg .dfoot button')].find(b => b.textContent === 'OK').click(); await new Promise(r => setTimeout(r, 80));
      return { measure, opts, f: JSON.stringify(A.st.filters), shown: [...document.querySelectorAll('#view .mk')].map(n => n.__info.filt[1]).sort() }; });
    ok(dlg.measure === 'life_expectancy' && dlg.shown.join() === hand.join(), 'R7-06a filter dialog Top tab: Top 2 countries by the view’s measure in each region are the top two of the year on screen (' + dlg.shown.join(', ') + '; by hand ' + hand.join(', ') + ')');
    ok(dlg.opts.includes('in each Year'), 'R7-06b “in each” offers the time field too');
    const qf = await p.evaluate(async () => { const A = SUITE_APP; A.st.filters = []; A.paint(); SUITE_ACTIONS.DO.qfadd({ field: 'country', bid: SUITE.R.quickfilters.find(q => q.id === 'topn').behavior }); await new Promise(r => setTimeout(r, 80));
      const def = JSON.stringify(A.st.filters); const q = document.querySelector('#qfs .qcard[data-k=topn]'); const per = q.querySelector('.qper'); per.value = 'region'; per.dispatchEvent(new Event('change')); const n = q.querySelector('input[type=number]'); n.value = 2; n.dispatchEvent(new Event('change')); await new Promise(r => setTimeout(r, 80));
      return { def, shown: [...document.querySelectorAll('#view .mk')].map(n => n.__info.filt[1]).sort() }; });
    ok(/"life_expectancy"/.test(qf.def) && qf.shown.join() === hand.join(), 'R7-06c quick filter Top N: starts by the view’s measure (' + qf.def + ') and in each region keeps the same two per region');
    const tile = await p.evaluate(async () => { SUITE_ACTIONS.DO.dashstart({}); SUITE_ACTIONS.DO.dashnew({}); await new Promise(r => setTimeout(r, 300)); const t = document.querySelector('#tiles .tile svg'); const tl = t ? [...t.querySelectorAll('.mk')].map(n => n.__info.filt[1]).sort() : []; const sl = [...SUITE_DASHPLUS.sheets()[0].svg.querySelectorAll('.mk')].map(n => n.__info.filt[1]).sort(); return { tl, sl }; });
    ok(tile.tl.join() === hand.join() && tile.sl.join() === hand.join(), 'R7-06d a dashboard tile and its exported slide keep the same top two per region');
    await go('?ds=world&viz=crosstab');
    const xt = await p.evaluate(() => { const A = SUITE_APP; A.st.filters = []; A.setViz('crosstab', { rows: 'region,country', y: 'population', cols: '-' }, true); A.st.ext.xt = { topk: 1 }; A.paint(); const t = [...document.querySelectorAll('#view text')].map(t => t.textContent); return { offered: SUITE_ACTIONS.WHEN.xtnest({}), t }; });
    const top1 = await p.evaluate(() => { const by = {}; SUITE.D.world.forEach(r => { const o = by[r.region] = by[r.region] || {}; o[r.country] = (o[r.country] || 0) + (r.population || 0); }); return Object.values(by).map(o => Object.keys(o).sort((a, b) => o[b] - o[a])[0]).sort(); });
    ok(xt.offered && top1.every(c => xt.t.includes(c)) && xt.t.filter(t => /more in /.test(t)).length === 4, 'R7-06e crosstab Region › Country with top 1 in each group shows ' + top1.join(', ') + ' and says what it hides');
  }

  // ---- R7-07: a colour legend on every view with a colour field (screen and exports), clickable; rename a sheet; values on hover in Present
  await go('?ds=world&viz=line');
  { const lg = await p.evaluate(() => { const out = {}; for (const [v, enc] of [['line', { x: 'year', y: 'life_expectancy', color: 'region' }], ['bar', { x: 'income_band', y: 'population', color: 'region' }], ['area', { x: 'year', y: 'population', color: 'region' }], ['heat', { x: 'decade', y: 'region', color: 'life_expectancy' }], ['scatter', { x: 'gdp_per_person', y: 'life_expectancy', color: 'region' }]]) {
        SUITE_APP.setViz(v, enc, true); SUITE_APP.paint(); const ex = SUITE_DASHPLUS.sheets()[0].svg; out[v] = [document.querySelectorAll('#view g.legend').length, ex.querySelectorAll('g.legend').length, [...document.querySelectorAll('#view g.legend text')].map(t => t.textContent).join('/')]; }
      return out; });
    ok(Object.values(lg).every(x => x[0] === 1 && x[1] === 1), 'R7-07a line, bar, area, heat and scatter with a colour field each show one legend on screen and in the export (' + Object.keys(lg).map(k => k + ': ' + lg[k][2]).join('; ') + ')');
    await p.evaluate(() => { SUITE_APP.setViz('line', { x: 'year', y: 'life_expectancy', color: 'region' }, true); SUITE_APP.paint(); });
    await p.locator('#view .legit', { hasText: 'Africa' }).click(); await settle(100);
    const hl = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => n.__info.cat + ':' + (n.classList.contains('dim') ? 'dim' : 'lit')));
    await p.locator('#view .legit', { hasText: 'Africa' }).click(); await settle(100);
    const off = await p.evaluate(() => document.querySelectorAll('#view .mk.dim').length);
    ok(hl.filter(x => /:lit$/.test(x)).join() === 'Africa:lit' && hl.length === 4 && off === 0, 'R7-07b clicking Africa in the legend highlights its line and dims the others; a second click clears it (' + hl.join(' ') + ')');
    // rename a sheet by double-clicking its tab
    await p.evaluate(() => { SUITE_ACTIONS.DO.dashstart({}); SUITE_ACTIONS.DO.dashnew({}); }); await settle(300);
    await p.locator('#sheettabs .stab').first().dblclick(); await settle(150);
    await p.keyboard.press('Control+a'); await p.keyboard.type('Life by region'); await p.keyboard.press('Enter'); await settle(250);
    await p.evaluate(() => document.activeElement && document.activeElement.blur()); await p.locator('#sheettabs .stab').nth(1).click(); await settle(250);   /* sheet 2 active: sheet 1 is a tile */
    const nm = await p.evaluate(() => ({ tab: document.querySelector('#sheettabs .stab').textContent, tile: (document.querySelector('#tiles .tile header .tt') || {}).textContent || '', slide: SUITE_DASHPLUS.sheets()[0].title, offered: SUITE_ACTIONS.items('canvas', {}).some(i => i.id === 'dashrename' || i.bid === 'dashrename' || /Rename this sheet/.test(i.label)) }));
    ok(/Life by region/.test(nm.tab) && /Life by region/.test(nm.tile) && nm.slide === 'Life by region', 'R7-07c double-clicking a sheet tab renames the sheet: tab, tile and the exported slide title use it (' + nm.tab + ' | ' + nm.tile + ' | ' + nm.slide + ')');
    ok(nm.offered, 'R7-07d “Rename this sheet” is a behavior in the canvas menu (rows/behaviors.csv dashrename)');
    await p.evaluate(() => document.activeElement && document.activeElement.blur()); await p.keyboard.press('Control+z'); await p.keyboard.press('Control+z'); await settle(200);   /* the switch to sheet 2, then the name */
    ok(!/Life by region/.test(await p.locator('#sheettabs .stab').first().textContent()), 'R7-07e undo takes the sheet’s name back');
    // Present: the value of the mark under the pointer
    await p.evaluate(() => SUITE_ACTIONS.DO.dashpresent()); await settle(400);
    const box = await p.evaluate(() => { const n = document.querySelector('#present svg .mk'), P = n.__info.pts[3], q = new DOMPoint(P.x, P.y).matrixTransform(n.getScreenCTM()); return { x: q.x, y: q.y, say: n.__info.say }; });   /* a point on the first line */
    await p.mouse.move(box.x - 3, box.y); await p.mouse.move(box.x, box.y); await settle(100);
    const tip = await p.evaluate(() => { const t = document.querySelector('#present .ptip'); return t && !t.hidden ? t.textContent : ''; });
    ok(tip.length > 0 && /\d/.test(tip), 'R7-07f hovering a mark while presenting shows its value (“' + tip + '”)');
    await p.keyboard.press('Escape'); await settle(200);
  }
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
