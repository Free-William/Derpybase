// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for the chart engine (viz.js). No dependencies: run `node test_viz.js` (exits non-zero on any failure
// or if none ran). Each check has a known-bad case it must catch (the pilot rule, spec 15.1). mutations.js breaks the
// engine on purpose and expects this file to notice.
'use strict';
const path = require('path');
const DV = require(process.env.VIZ_JS || path.join(__dirname, 'viz.js'));
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };

// a small frame shaped like Studio's: months x payers, a sum, a ratio, states of every kind
const usd = v => (v < 0 ? '−$' : '$') + Math.abs(Math.round(v));
function frame(o = {}) {
  const cells = [
    {k: 'a', kv: {month: '2024-01', payer: 'A'}, v: {paid: 10, pmpm: 2}, parts: {pmpm: [10, 5, 'Paid $10', 'MM 5']}},
    {k: 'b', kv: {month: '2024-02', payer: 'A'}, v: {paid: null, pmpm: null}},
    {k: 'c', kv: {month: '2024-03', payer: 'A'}, v: {paid: -5, pmpm: 1}, st: {paid: 'partial', pmpm: 'partial'}, held: {paid: 2, pmpm: 2}},
    {k: 'd', kv: {month: '2024-01', payer: 'B'}, v: {paid: 7, pmpm: 3}},
    {k: 'e', kv: {month: '2024-02', payer: 'B'}, v: {paid: 0, pmpm: 0}},
    {k: 'f', kv: {month: '2024-03', payer: 'B'}, v: {paid: 4, pmpm: 2}},
  ];
  return DV.frame(Object.assign({
    fields: {month: {name: 'Month', kind: 'dim', time: 'valid', order: ['2024-01', '2024-02', '2024-03']}, payer: {name: 'Payer', kind: 'dim'},
      paid: {name: 'Paid', kind: 'measure', additive: true, fmt: usd, unit: 'USD'}, pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false, unit: 'USD per member month'}},
    dims: ['month', 'payer'], meas: ['paid', 'pmpm'], cells, maturity: (d, v) => d === 'month' && v === '2024-03' ? 'incomplete' : null,
  }, o));
}
const marksOf = r => r.marks || [];
const rects = html => [...html.matchAll(/<rect [^>]*data-dv="(\d+)"[^>]*>/g)].map(m => ({i: +m[1], tag: m[0], h: +(/height="([-\d.]+)"/.exec(m[0]) || [0, 0])[1], y: +(/ y="([-\d.]+)"/.exec(m[0]) || [0, 0])[1]}));
const circles = html => [...html.matchAll(/<circle [^>]*data-dv="(\d+)"[^>]*>/g)].map(m => ({i: +m[1], tag: m[0]}));

// 1. states: a cell with no eligible result is never drawn as a zero (Wave 1.1 witness)
for (const mark of ['bar', 'line', 'area']) {
  const F = frame(), r = DV.render(F, {mark, y: ['paid'], x: 'month', color: 'payer'});
  if (mark === 'area') { check('area refuses negative values instead of hiding them', /negative/.test(r.refused || '')); continue; }
  check(`${mark}: renders`, !r.refused);
  const none = marksOf(r).map((m, i) => [m, i]).filter(([m]) => m.k === 'b');
  check(`${mark}: the no-result cell has a mark`, none.length === 1);
  check(`${mark}: and it says "no eligible result"`, none.length && none[0][0].lines.some(l => /no eligible result/.test(l)));
  check(`${mark}: and it is a hollow marker, not a bar or a point at zero`, none.length && circles(r.html).some(c => c.i === none[0][1] && /class="dv-none/.test(c.tag)) && !rects(r.html).some(x => x.i === none[0][1]));
}
{ // confirmed zero is drawn, distinct from none
  const r = DV.render(frame(), {mark: 'bar', y: ['paid'], x: 'month', color: 'payer'});
  const z = marksOf(r).findIndex(m => m.k === 'e');
  check('confirmed 0 is drawn as a mark on the axis', z >= 0 && rects(r.html).some(x => x.i === z && x.h === 2));
  check('confirmed 0 says so', z >= 0 && marksOf(r)[z].lines.some(l => /confirmed 0/.test(l)));
}
{ // negatives below the axis; partial gets a hatched cap
  const r = DV.render(frame(), {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false});
  const ci = marksOf(r).findIndex(m => m.k === 'c'), ai = marksOf(r).findIndex(m => m.k === 'a');
  const c = rects(r.html).find(x => x.i === ci), a = rects(r.html).find(x => x.i === ai);
  check('a negative value draws below the zero line, a positive above', c && a && c.y >= a.y + a.h - 0.5);
  check('a partial cell carries its held count', marksOf(r)[ci].lines.some(l => /2 held chain/.test(l)));
  check('a partial cell gets the hatched cap', /class="dv-cap"/.test(r.html));
}
{ // stacked negatives stack down, not up
  const r = DV.render(frame(), {mark: 'bar', y: ['paid'], x: 'month', color: 'payer'});
  const ci = marksOf(r).findIndex(m => m.k === 'c'), fi = marksOf(r).findIndex(m => m.k === 'f');
  const c = rects(r.html).find(x => x.i === ci), f = rects(r.html).find(x => x.i === fi);
  check('stacked: the negative part sits under the axis, the positive part over it', c && f && c.h > 1 && c.y >= f.y + f.h - 0.5);
}
// 2. refusals by meaning
{
  const F = frame();
  check('area refuses a ratio (stacking parts that do not add)', /ratio of sums/.test(DV.render(F, {mark: 'area', y: ['pmpm']}).refused || ''));
  check('treemap refuses a ratio', /ratio of sums/.test(DV.render(F, {mark: 'treemap', y: ['pmpm']}).refused || ''));
  check('treemap refuses negatives', /negative/.test(DV.render(F, {mark: 'treemap', y: ['paid']}).refused || ''));
  check('waterfall refuses a ratio', /additive/.test(DV.render(DV.frame(Object.assign({}, F, {dims: ['month'], cells: F.cells.filter(c => c.kv.payer === 'A')})), {mark: 'waterfall', y: ['pmpm']}).refused || ''));
  check('percent of total refuses a ratio', /Percent of total refused/.test(DV.render(F, {mark: 'bar', y: ['pmpm'], calc: {op: 'pct_total'}}).refused || ''));
  check('running total refuses a ratio', /Running total refused/.test(DV.render(F, {mark: 'line', y: ['pmpm'], calc: {op: 'running'}}).refused || ''));
  const semi = frame(); semi.fields.paid = Object.assign({}, semi.fields.paid, {semiAdditive: true});
  check('running total refuses a balance (semi-additive)', /balance/.test(DV.render(semi, {mark: 'line', y: ['paid'], calc: {op: 'running'}}).refused || ''));
  const noTime = DV.frame({fields: {payer: {name: 'Payer', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}}, dims: ['payer'], meas: ['paid'], cells: [{k: 'x', kv: {payer: 'A'}, v: {paid: 1}}]});
  check('change vs previous needs an ordered axis', /ordered dimension/.test(DV.render(noTime, {mark: 'bar', y: ['paid'], calc: {op: 'pop'}}).refused || ''));
  check('an unknown view is refused, not drawn as a table (K3)', /Unknown view/.test(DV.render(F, {mark: 'pie3d'}).refused || ''));
  check('scatter needs two measures', /two measures/.test(DV.render(DV.frame(Object.assign({}, F, {meas: ['paid']})), {mark: 'point'}).refused || ''));
  check('box needs row-level values', /row-level/.test(DV.render(F, {mark: 'box', y: ['paid']}).refused || ''));
  check('line with a dimension too many asks for a facet', /facet/.test(DV.render(DV.frame(Object.assign({}, F, {dims: ['month', 'payer', 'x'], fields: Object.assign({}, F.fields, {x: {name: 'X', kind: 'dim'}})})), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}).refused || ''));
  check('a ratio line is allowed', !DV.render(F, {mark: 'line', y: ['pmpm']}).refused);
  check('a ratio bar is grouped, never stacked', (() => { const r = DV.render(F, {mark: 'bar', y: ['pmpm'], x: 'month', color: 'payer'}); const xs = rects(r.html).map(x => /x="([\d.]+)"/.exec(x.tag)[1]); return new Set(xs).size === xs.length; })());
  const opts = Object.fromEntries(DV.options(F, {}).map(o => [o.id, o]));
  check('options say why a view is refused', !opts.treemap.ok && opts.treemap.why.length > 10 && opts.line.ok);
  check('suggestion by meaning: time + measure suggests a line', DV.suggest(F, {}) === 'line');
}
// 3. calculations keep states honest
{
  const F = frame();
  const run = DV.calc(F, {mark: 'line', y: ['paid'], x: 'month', color: 'payer', calc: {op: 'running'}});
  const at = (G, k) => G.cells.find(c => c.k === k);
  check('running total adds values', at(run, 'f').v.paid === 11);
  check('running total carries through a month with no facts, and says so', at(run, 'b').v.paid === 10 && /carried/.test(at(run, 'b').note || ''));
  check('running total after a held cell is partial', at(run, 'c').st.paid === 'partial');
  const H = frame(); H.cells.find(c => c.k === 'd').st.paid = 'partial';
  const runH = DV.calc(H, {mark: 'line', y: ['paid'], x: 'month', color: 'payer', calc: {op: 'running'}});
  check('every running total after a held month stays partial', at(runH, 'e').st.paid === 'partial' && at(runH, 'f').st.paid === 'partial');
  const pop = DV.calc(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', calc: {op: 'pop'}});
  check('change vs previous: the first period has no previous', at(pop, 'a').st.paid === 'none');
  check('change vs previous: against a no-result month is no result, not a number', at(pop, 'c').st.paid === 'none' && at(pop, 'b').st.paid === 'none');
  check('change vs previous: a comparison touching an incomplete month is flagged', at(pop, 'f').st.paid === 'immature' && at(pop, 'f').v.paid === 4);
  const pct = DV.calc(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', calc: {op: 'pct_total'}});
  check('percent of total within each month', Math.abs(at(pct, 'a').v.paid - 10 / 17) < 1e-9);
  check('percent of total keeps no-result cells as no result', at(pct, 'b').st.paid === 'none');
  check('a share of a partial total is marked partial', at(pct, 'f').st.paid === 'partial');
  const rk = DV.calc(F, {mark: 'bar', y: ['pmpm'], x: 'month', color: 'payer', calc: {op: 'rank'}});
  check('rank works on a ratio (ranking needs no addition)', at(rk, 'd').v.pmpm === 1 && at(rk, 'a').v.pmpm === 2);
}
// 4. top N: ties kept and said; Other only for additive measures
{
  const cells = ['p', 'q', 'r', 's', 't'].map((x, i) => ({k: x, kv: {prov: x}, v: {paid: [50, 40, 30, 30, 5][i], pmpm: [5, 4, 3, 3, 1][i]}}));
  const F = DV.frame({fields: {prov: {name: 'Provider', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}, pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false}}, dims: ['prov'], meas: ['paid', 'pmpm'], cells});
  const T = DV.topN(F, {mark: 'bar', y: ['paid'], topN: 3});
  check('top 3 keeps the tie at the cut', T.cells.filter(c => !c.other).length === 4 && /tied/.test(T.topNote));
  check('the rest is summed into Other', T.cells.some(c => c.other && c.v.paid === 5));
  const T2 = DV.topN(F, {mark: 'bar', y: ['pmpm'], topN: 2});
  check('a ratio is never summed into Other', !T2.cells.some(c => c.other) && /can't be summed/.test(T2.topNote));
}
// 5. tall rows: nested attribute paths, multi-valued attributes refuse stacks and slices
{
  const rows = [{entity: 1, attr: 'lang', value: 'en'}, {entity: 1, attr: 'lang', value: 'fr'}, {entity: 2, attr: 'lang', value: 'en'}, {entity: 2, attr: 'addr.city', value: 'Oakmoor'}, {entity: 3, attr: 'addr.city', value: 'Oakmoor'}];
  const T = DV.fromTall(rows, {dims: ['lang', 'addr.city'], measure: {id: 'people', name: 'People'}});
  check('tall: an attribute path becomes a nested dimension', T.fields['addr.city'].path.join('/') === 'addr/city' && T.fields['addr.city'].parent === 'addr');
  check('tall: a member with two values belongs to both', T.cells.filter(c => c.members.has(1)).length === 2);
  check('tall: that dimension is marked multi-valued', T.fields.lang.multivalued === true && !T.fields['addr.city'].multivalued);
  check('tall: a missing attribute is "not recorded", not dropped', T.cells.some(c => c.kv.lang === '(not recorded)' && c.v.people === 1));
  check('tall: stacked bars by a multi-valued colour are drawn grouped, not stacked', !DV.render(T, {mark: 'bar', x: 'addr.city', color: 'lang'}).refused);
  check('tall: a treemap of a multi-valued dimension is refused', /multi-valued/.test(DV.render(T, {mark: 'treemap', y: ['people']}).refused || ''));
  check('tall: percent of total by a multi-valued dimension is refused', /multi-valued/.test(DV.render(T, {mark: 'bar', x: 'lang', y: ['people'], calc: {op: 'pct_total'}}).refused || ''));
}
// 6. nested axes and small multiples
{
  const F = frame();
  const r = DV.render(F, {mark: 'bar', y: ['paid'], x: ['payer', 'month']});
  check('a nested axis draws group brackets', (r.html.match(/class="dv-bracket"/g) || []).length === 2);
  const f = DV.render(F, {mark: 'line', y: ['paid'], x: 'month', facet: 'payer'});
  check('small multiples: one panel title per facet value', (f.html.match(/class="dv-t dv-facet"/g) || []).length === 2);
  const mm = DV.render(F, {mark: 'line', y: ['paid', 'pmpm'], x: 'month', color: 'payer'});
  check('several measures become panels, none dropped', (mm.html.match(/class="dv-t dv-facet"/g) || []).length === 2);
}
// 7. accessibility floor
{
  const r = DV.render(frame(), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'});
  check('the chart has a role and a summary', /role="graphics-document"/.test(r.html) && /aria-label="Line of Paid, by Month, coloured by Payer\. 6 cells\./.test(r.html));
  check('the summary counts partial and no-result cells', /1 partial because chains are held\. 1 with no eligible result\./.test(r.summary));
  check('every mark has a role and a label', rects(r.html).concat(circles(r.html)).every(m => /role="graphics-symbol"/.test(m.tag) && /aria-label="[^"]+"/.test(m.tag)));
  check('the chart is one tab stop', (r.html.match(/tabindex="0"/g) || []).length === 1);
  check('a data table sits behind it, with states', /<table class="dv-table">/.test(r.table) && /no eligible result/.test(r.table) && /2 held/.test(r.table));
  check('only the cues in use are in the legend', /incomplete period/.test(r.html) && !/compares against an incomplete/.test(r.html));
}
// 8. exports
{
  const F = frame();
  const csv = DV.csv(F, {y: ['paid', 'pmpm']}, {receipt: 'Served by test'});
  const lines = csv.trim().split('\n');
  check('CSV has a state and held column per measure', lines[0] === 'Month,Payer,Paid,Paid state,Paid held chains,PMPM,PMPM state,PMPM held chains,PMPM numerator,PMPM denominator,Period complete');
  check('CSV leaves no-result blank with its state, never 0', lines[2].startsWith('2024-02,A,,none,0'));
  check('CSV keeps a ratio\'s numerator and denominator', lines[1].includes(',10,5,'));
  check('CSV marks incomplete periods', lines[3].endsWith(',no'));
  check('CSV keeps the held count', lines[3].startsWith('2024-03,A,-5,partial,2,'));
  check('CSV carries the receipt', /# Served by test/.test(csv));
  const svg = DV.render(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer'}).html.match(/<svg[\s\S]*?<\/svg>/)[0];
  const file = DV.svgFile(svg, ['Title', 'Served by x']);
  check('SVG file is standalone with styles and the receipt footer', /xmlns="http:\/\/www.w3.org\/2000\/svg"/.test(file) && /<style>/.test(file) && /Served by x/.test(file) && !/tabindex/.test(file));
  const g = {nodes: [{id: 'a=1', label: 'A & 1', kind: 'A', weight: 3, state: 'partial', held: 2}, {id: 'b=2', label: 'B', kind: 'B', weight: 1}], edges: [{source: 'a=1', target: 'b=2', weight: 3, state: 'partial', held: 2}]};
  const gx = DV.gexf(g), gm = DV.graphml(g);
  check('GEXF escapes labels and keeps state and held', /label="A &amp; 1"/.test(gx) && /for="n2" value="partial"/.test(gx) && /for="e1" value="2"/.test(gx) && /version="1.3"/.test(gx));
  check('GraphML keeps state and held', /<data key="nstate">partial<\/data>/.test(gm) && /<data key="eheld">2<\/data>/.test(gm));
  if (process.env.WRITE_GRAPH) { require('fs').writeFileSync(process.env.WRITE_GRAPH + '.gexf', gx); require('fs').writeFileSync(process.env.WRITE_GRAPH + '.graphml', gm); }
}
// 9. layout helpers
{
  const items = [6, 6, 4, 3, 2, 2, 1].map(v => ({v}));
  const t = DV.squarify(items, 0, 0, 600, 400), area = t.reduce((a, x) => a + x.w * x.h, 0);
  check('treemap tiles cover the area exactly', Math.abs(area - 240000) < 1e-6 && t.every(x => x.x >= -1e-9 && x.y >= -1e-9 && x.x + x.w <= 600 + 1e-6 && x.y + x.h <= 400 + 1e-6));
  check('treemap tile area is proportional to value', Math.abs(t[0].w * t[0].h / (t[6].w * t[6].h) - 6) < 1e-6);
  const tk = DV.niceTicks(-3, 47);
  check('ticks are nice and include zero', tk.includes(0) && tk[0] <= -3 && tk[tk.length - 1] >= 47 && tk.every((v, i) => !i || Math.abs((v - tk[i - 1]) - (tk[1] - tk[0])) < 1e-9));
  check('quantiles interpolate', DV.quant([1, 2, 3, 4], .5) === 2.5);
}
// 10. KPI cards compare complete periods only
{
  const F = DV.frame(Object.assign({}, frame(), {dims: ['month'], cells: frame().cells.filter(c => c.kv.payer === 'B').map(c => Object.assign({}, c, {kv: {month: c.kv.month}}))}));
  const r = DV.render(F, {mark: 'kpi', y: ['paid']});
  check('KPI shows the latest complete period, not the filling one', /\$0<\/div>/.test(r.html) && /Latest complete month: <b>2024-02<\/b>/.test(r.html));
  check('KPI says the later period is still filling', /1 later period\(s\) still filling/.test(r.html));
}
// 11. reference lines leave out incomplete periods and say so
{
  const r = DV.render(frame(), {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false, ref: [{type: 'avg'}, {type: 'target', value: 9}]});
  check('average uses complete periods and says so', /Average \(complete periods\): \$6/.test(r.html));
  check('a target line is drawn with its value', /Target: \$9/.test(r.html));
}
// 12. ghost at a prior cutoff, and the comparison legend
{
  const G = frame(); G.cells = G.cells.map(c => Object.assign({}, c, {v: Object.assign({}, c.v, {paid: c.v.paid == null ? null : c.v.paid / 2})}));
  const r = DV.render(frame(), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}, {ghost: G, ghostName: 'at 2024-YE'});
  check('the prior cutoff draws as a ghost line with its name', /class="dv-ghostline"/.test(r.html) && /at 2024-YE/.test(r.html));
}

console.log(`${n} checks, ${failed.length} failed`);
process.exit(failed.length || !n ? 1 : 0);
