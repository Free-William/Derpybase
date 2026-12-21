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
  check('a partial cell gets one ⏸ badge, and no hatching or hollow fill of its own', (r.html.match(/class="dv-badge/g) || []).length === 1 && !/dv-cap/.test(r.html) && !/fill="#fff"[^>]*data-dv="${ci}"/.test(r.html));
  const none = marksOf(r).findIndex(m => m.k === 'b'), nc = circles(r.html).find(x => x.i === none), y0 = /<line [^>]*y1="([\d.]+)"[^>]*class="dv-zero"/.exec(r.html);
  check('a no-result ring sits in the strip under the plot, never on the zero line', nc && y0 && Math.abs(+/cy="([\d.]+)"/.exec(nc.tag)[1] - +y0[1]) > 4);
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
  check('a line over an unordered dimension is refused (it would draw a trend between categories)', /no order/.test(DV.render(DV.frame(Object.assign({}, F, {dims: ['payer'], cells: F.cells.filter(c => c.kv.month === '2024-01')})), {mark: 'line', y: ['paid'], x: 'payer'}).refused || ''));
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
  // a figure over several months (no Month on rows) is 'partial' when the frame says a month in its scope is immature
  const G = Object.assign({}, F, {periodOf: (c, own) => own === 'yes' ? 'partial' : own});
  const gl = DV.csv(G, {y: ['paid']}).trim().split('\n');
  check('CSV: a frame can say a period is partial; its own incomplete period still reads no', gl[1].endsWith(',partial') && gl[3].endsWith(',no'), gl.slice(0, 4));
  check('known-bad: without the frame\'s word the same cell reads yes', lines[1].endsWith(',yes'));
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

// 13. review fixes, each with its known-bad case
{
  const F = frame(), at = (G, k) => G.cells.find(c => c.k === k);
  // combo draws one bar and one point per step, so a second dimension would silently drop all but its first member
  check('combo refuses a colour dimension instead of dropping series', /remove Payer/.test(DV.render(F, {mark: 'combo', y: ['paid', 'pmpm'], x: 'month', color: 'payer'}).refused || ''));
  // a running total is cumulative: tiles or steps of it count the same money again
  const run = DV.calc(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', calc: {op: 'running'}});
  check('treemap refuses a running total', /running total/.test(DV.render(run, {mark: 'treemap', y: ['paid']}).refused || ''));
  check('waterfall refuses a running total', /running total/.test(DV.render(DV.frame(Object.assign({}, run, {dims: ['month'], cells: run.cells.filter(c => c.kv.payer === 'B')})), {mark: 'waterfall', y: ['paid']}).refused || ''));
  // percent of total refuses a multi-valued dimension anywhere on a nested axis
  const tall = DV.fromTall([{entity: 1, attr: 'lang', value: 'en'}, {entity: 1, attr: 'lang', value: 'fr'}, {entity: 2, attr: 'addr.city', value: 'O'}], {dims: ['addr.city', 'lang'], measure: {id: 'people', name: 'People'}});
  check('percent of total refuses a multi-valued dimension inside a nested axis', /multi-valued/.test(DV.render(tall, {mark: 'bar', x: ['addr.city', 'lang'], y: ['people'], calc: {op: 'pct_total'}}).refused || ''));
  // top N never drops periods off a time axis
  const tn = DV.topN(F, {mark: 'bar', y: ['paid'], x: 'month', topN: 1});
  check('top N leaves an ordered axis alone and says why', tn.cells.length === F.cells.length && /ordered axis/.test(tn.topNote));
  // Other: additive measures are summed, ratios are left as no result; Other is not a drillable member
  const cells = ['p', 'q', 'r'].map((x, i) => ({k: x, kv: {prov: x}, v: {paid: [50, 40, 5][i], pmpm: [5, 4, 1][i]}}));
  const P = DV.frame({fields: {prov: {name: 'Provider', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}, pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false}}, dims: ['prov'], meas: ['paid', 'pmpm'], cells});
  const T = DV.topN(P, {mark: 'bar', y: ['paid', 'pmpm'], topN: 2}), oth = T.cells.find(c => c.other);
  check('Other sums the additive measure and leaves the ratio as no result', oth && oth.v.paid === 5 && oth.v.pmpm == null && oth.st.pmpm === 'none');
  check('Other has no drill key', oth && oth.k == null);
  // averages on stacked bars average the stacks, not the segments
  const st = DV.render(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', ref: [{type: 'avg'}]});
  check('average on stacked bars uses stack totals ($17 and $0 → $8.50)', /Average \(complete periods\): \$9|\$8\.5/.test(st.html) && !/Average \(complete periods\): \$6/.test(st.html));
  // a click drills even where tiles add cross-filter attributes
  check('wire: a click drills whether or not the mark is a cross-filter target', !/data-cfd\]'\)\) h\.onDrill/.test(require('fs').readFileSync(process.env.VIZ_JS || path.join(__dirname, 'viz.js'), 'utf8')));
  // per-cell incomplete (belief over time) reaches the CSV and the table
  const B = frame(); B.cells.find(c => c.k === 'd').inc = true;
  const bl = DV.csv(B, {y: ['paid']}).trim().split('\n').find(l => l.startsWith('2024-01,B'));
  check('CSV marks a cell flagged incomplete as not complete', bl && bl.endsWith(',no'));
  check('table marks a cell flagged incomplete', DV.render(B, {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}).table.split('<tr').some(r => /2024-01<\/t[dh]><td>B</.test(r) && /incomplete period/.test(r)));
  // CSV: text a spreadsheet would run as a formula is neutralised; a negative number is still a number
  const inj = DV.frame({fields: {who: {name: 'Who', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}}, dims: ['who'], meas: ['paid'], cells: [{k: 'x', kv: {who: '=HYPERLINK("x")'}, v: {paid: -3}}, {k: 'y', kv: {who: 'a\rb'}, v: {paid: 1}}]});
  const ic = DV.csv(inj, {y: ['paid']});
  check('CSV neutralises a leading = and keeps negatives numeric', /^"'=HYPERLINK/m.test(ic) && /,-3,/.test(ic));
  check('CSV quotes a carriage return', /"a\rb"/.test(ic));
  // waterfall total says when steps are held
  const W = DV.frame(Object.assign({}, F, {dims: ['month'], cells: F.cells.filter(c => c.kv.payer === 'A').map(c => Object.assign({}, c, {kv: {month: c.kv.month}}))}));
  const wr = DV.render(W, {mark: 'waterfall', y: ['paid']}, {});
  check('waterfall total names its held and no-result steps', !wr.refused ? marksOf(wr).some(m => m.k === '__tot' && m.lines.some(l => /partial/.test(l)) && m.lines.some(l => /no eligible result/.test(l))) : /negative/.test(wr.refused));
}
// 14. new calculations: year to date, rolling windows, same period last year
{
  const months = []; for (let y = 2023; y <= 2024; y++) for (let mo = 1; mo <= 12; mo++) months.push(`${y}-${String(mo).padStart(2, '0')}`);
  const cells = months.map((mo, i) => ({k: mo, kv: {month: mo}, v: {paid: i === 0 || i === 5 ? null : 10, pmpm: 2}, st: i === 14 ? {paid: 'partial'} : {}, held: i === 14 ? {paid: 1} : {}}));
  const F = DV.frame({fields: {month: {name: 'Month', kind: 'dim', time: 'valid', order: months}, paid: {name: 'Paid', kind: 'measure', additive: true}, pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false}},
    dims: ['month'], meas: ['paid', 'pmpm'], cells, maturity: (d, v) => v === '2024-12' ? 'incomplete' : null});
  const at = (G, k) => G.cells.find(c => c.k === k), S = op => ({mark: 'line', y: ['paid'], x: 'month', calc: {op}});
  const ytd = DV.calc(F, S('ytd'));
  check('year to date restarts each year', at(ytd, '2024-01').v.paid === 10 && at(ytd, '2023-12').v.paid === 100 && at(ytd, '2023-01').st.paid === 'none');
  check('year to date skips a no-result month without counting it as 0 or dropping the total', at(ytd, '2023-06').v.paid === 40);
  check('year to date after a held month is partial', at(ytd, '2024-03').st.paid === 'partial' && at(ytd, '2024-02').st.paid === 'ok');
  const r12 = DV.calc(F, S('rolling12'));
  check('rolling 12 needs 12 periods', at(r12, '2023-11').st.paid === 'none' && at(r12, '2023-12').v.paid === 100);
  check('rolling 12 is marked cumulative, so treemaps and waterfalls refuse it', r12.fields.paid.cumulative === true);
  const r3 = DV.calc(F, S('rolling3'));
  check('rolling 3 that includes the filling month is flagged', at(r3, '2024-12').v.paid === 30);
  const sp = DV.calc(F, S('sply'));
  check('same period last year: the first year has none', at(sp, '2023-04').st.paid === 'none');
  check('same period last year: against a no-result month is no result', at(sp, '2024-06').st.paid === 'none');
  check('same period last year: a comparison with the filling month is immature', at(sp, '2024-12').st.paid === 'immature' && at(sp, '2024-12').v.paid === 0);
  check('year to date refuses a ratio', /Year to date refused/.test(DV.render(F, {mark: 'line', y: ['pmpm'], x: 'month', calc: {op: 'ytd'}}).refused || ''));
  const semi = DV.frame(Object.assign({}, F, {fields: Object.assign({}, F.fields, {paid: Object.assign({}, F.fields.paid, {semiAdditive: true})})}));
  check('rolling 12 refuses a balance', /balance/.test(DV.render(semi, {mark: 'line', y: ['paid'], x: 'month', calc: {op: 'rolling12'}}).refused || ''));
}
{ // the ghost keeps only the members top N kept
  const cells = ['p', 'q', 'r'].map((x, i) => ({k: x, kv: {prov: x}, v: {paid: [50, 40, 5][i]}}));
  const P = DV.frame({fields: {prov: {name: 'Provider', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}}, dims: ['prov'], meas: ['paid'], cells});
  const G = DV.frame(Object.assign({}, P, {cells: cells.map(c => Object.assign({}, c, {v: {paid: c.k === 'r' ? 900 : c.v.paid}}))}));
  const r = DV.render(P, {mark: 'bar', y: ['paid'], x: 'prov', topN: 2}, {ghost: G, ghostName: 'then'});
  const ticks = [...r.html.matchAll(/class="dv-t dv-ax"[^>]*>([\d.,]+)</g)].map(m => +m[1].replace(/,/g, ''));
  check('a ghost at a prior cutoff is cut to the same top N (a dropped member does not stretch the axis)', !r.refused && ticks.length && Math.max(...ticks) < 200);
}
{ // text colour survives the stylesheet: it is set in style, not as an attribute the .dv-t rule would override
  const F = frame(); F.cells.find(c => c.k === 'a').v.paid = 1000;
  const r = DV.render(F, {mark: 'heat', y: ['paid']}, {width: 900});
  check('the darkest heat cell writes its value in white', /class="dv-t dv-cellv" style="fill:#fff"/.test(r.html));
  const e = DV.render(frame(), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}, {color: (d, v) => v === 'A' ? '#123456' : '#654321'});
  check('end labels keep their series colour', /style="[^"]*fill:#(123456|654321)[^"]*" class="dv-t dv-end"/.test(e.html) || /class="dv-t dv-end[^"]*"[^>]*/.test(e.html) && /fill:#123456/.test(e.html));
}
{ // an animated badge keeps its place (a CSS transform on the positioned element would move it to the corner)
  const r = DV.render(frame(), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}, {anim: true, replay: true});
  check('animated badges are positioned by a wrapper, not by the animated element', /<g transform="translate\([\d.]+,[\d.]+\)" pointer-events="none"><g class="dv-badge dv-in"/.test(r.html) && !/class="dv-badge dv-in"[^>]*transform=/.test(r.html));
}
// 16. the target setting: Advanced, Tableau native, Power BI native
{
  const F = frame(), lv = (k, id, t) => DV.native(k, id, t).level;
  check('every engine mark has a native-support entry for both tools', Object.keys(DV.MARKS).every(id => DV.NATIVE.view[id] && ['native', 'extension', 'drawn'].includes(DV.NATIVE.view[id].tableau) && ['native', 'extension', 'drawn'].includes(DV.NATIVE.view[id].powerbi)));
  check('every calculation has a native-support entry', Object.keys(DV.CALCS).every(id => DV.NATIVE.calc[id]));
  check('every entry says what data it needs', ['view', 'calc', 'feature'].every(k => Object.values(DV.NATIVE[k]).every(e => Array.isArray(e.needs) && e.needs.length && e.note.tableau && e.note.powerbi)));
  // pinned: every entry's level in each tool (t = Tableau, p = Power BI; n native, e extension, d drawn). A change here is a
  // claim about the tools, so it has to be made in this table on purpose.
  const PIN = {
    view: 'table:nn line:nn area:nn bar:nn combo:nn point:nn heat:nn kpi:nn box:ne hist:nn treemap:nn span:ne waterfall:en pie:en tree:dd sankey:ee graph:dd ' +
      'crosstab:nn map:ee waffle:de marimekko:de geo_layers:ne belief:ee',
    calc: 'pct_total:nn running:nn pop:nn pop_pct:nn sply:nn ytd:nn rolling3:nn rolling12:nn rank:nn',
    feature: 'ref_avg:nn ref_median:nn ref_target:nn ref_iqr:nd ghost:dd nest:nn facet:nn top_n:ee labels:nn replay:dd suppress:dd slicer:nn ' +
      'slicer_range:nn cross_filter:nn cross_highlight:nn slicer_reach:dd flow_map:nn flow_bubbles:nn flow_network:dd flow_sankey:ee flow_alluvial:ee ' +
      'flow_dots:dd flow_journeys:dd flow_nodes:dd flow_hy_payer:dd flow_hy_strip:ne spotlight:dd rank_color:dd spatial_ops:nd direct_bind:dd states:dd',
  };
  const L = {native: 'n', extension: 'e', drawn: 'd'};
  for (const k of ['view', 'calc', 'feature']) {
    const want = PIN[k].trim().split(/\s+/), have = Object.entries(DV.NATIVE[k]).map(([id, e]) => `${id}:${L[e.tableau] || '?'}${L[e.powerbi] || '?'}`);
    const diff = have.filter(x => !want.includes(x)).concat(want.filter(x => !have.includes(x)).map(x => 'missing ' + x));
    check(`native table (${k}) matches the pinned levels for both tools${diff.length ? ': ' + diff.join(', ') : ''}`, !diff.length);
  }
  check('every native entry has a plain-words label, never its id', ['view', 'calc', 'feature'].every(k => Object.entries(DV.NATIVE[k]).every(([id, e]) => e.label && e.label !== id && DV.NATIVE_LABELS[id] === e.label)));
  check('known facts: Power BI box plots are extension-only, Sankey is an extension in both, the network is drawn', lv('view', 'box', 'powerbi') === 'extension' && lv('view', 'box', 'tableau') === 'native' && lv('view', 'sankey', 'tableau') === 'extension' && lv('view', 'graph', 'powerbi') === 'drawn');
  const tall = DV.frame(Object.assign({}, F, {dims: ['payer'], cells: [{k: 'A', kv: {payer: 'A'}, v: {paid: 5, pmpm: 1}}, {k: 'B', kv: {payer: 'B'}, v: {paid: -2, pmpm: 1}}], rowsOf: () => [1, 2, 3, 4, 5, 6]}));
  const pbi = Object.fromEntries(DV.options(tall, {y: ['paid']}, {target: 'powerbi'}).map(o => [o.id, o])), tab = Object.fromEntries(DV.options(tall, {y: ['paid']}, {target: 'tableau'}).map(o => [o.id, o])), adv = Object.fromEntries(DV.options(tall, {y: ['paid']}).map(o => [o.id, o]));
  check('Power BI native greys the box plot and says why; Tableau native and Advanced allow it', !pbi.box.ok && /isn't built into Power BI/.test(pbi.box.why) && tab.box.ok === adv.box.ok && adv.box.ok);
  check('a native mode never allows a view the data itself refuses', !pbi.treemap.ok && /negative/.test(pbi.treemap.why));
  check('render refuses a non-native reference band in Power BI mode, and draws it in Advanced', /middle-half band isn't built into Power BI/i.test(DV.render(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false, ref: [{type: 'iqr'}]}, {target: 'powerbi'}).refused || '') && !DV.render(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false, ref: [{type: 'iqr'}]}).refused);
  const G = frame(); const gh = DV.render(F, {mark: 'line', y: ['paid'], x: 'month', color: 'payer'}, {target: 'tableau', ghost: G, ghostName: 'then'});
  check('native modes drop the prior-cutoff ghost (only DERPYBase draws it)', !gh.refused && !/dv-ghostline/.test(gh.html));
  const st = DV.render(F, {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false}, {target: 'powerbi'});
  check('result states are shown in every mode', /class="dv-badge/.test(st.html) && /class="dv-none/.test(st.html));
  const rows = [{payer: 'A', month: '2024-01', paid: 10, s: 'partial', h: 2}, {payer: 'B', month: '2024-01', paid: '', s: null}];
  const R = DV.fromRows(rows, {dims: ['payer', 'month'], meas: ['paid'], stateCol: 's', heldCol: 'h'});
  check('fromRows: a blank value is no result, not zero, and states and holds come through', R.cells[1].st.paid === 'none' && R.cells[1].v.paid == null && R.cells[0].st.paid === 'partial' && R.cells[0].held.paid === 2);
  const W = DV.fromRows([{p: 'A', paid: 0, s: 'confirmed zero'}, {p: 'B', paid: null, s: 'no eligible result'}, {p: 'C', paid: 3, s: 'Confirmed'}], {dims: ['p'], meas: ['paid'], stateCol: 's'});
  check('fromRows reads the state words the BI measures return', W.cells.map(c => c.st.paid).join() === 'zero,none,ok');
  check('the engine builds no HTML strings for the DOM (Power BI visual lint: no innerHTML/outerHTML)', !/\.(inner|outer)HTML\s*=/.test(require('fs').readFileSync(process.env.VIZ_JS || path.join(__dirname, 'viz.js'), 'utf8')));
  check('fromRows frames render', !DV.render(R, {mark: 'bar', y: ['paid'], x: 'payer'}).refused);
}
// 17. crosstab: totals by meaning, every state shown, multi-valued and suppressed totals refused, a keyboard grid
{
  DV.GEO = DV.GEO || require(path.join(__dirname, 'vendor', 'geo-new-england.js'));
  const F = frame(); F.fields.pmpm.scale = 1;
  // PMPM cells carry numerator and denominator; the 2024-02 A cell has member months but no claims
  F.cells.find(c => c.k === 'b').parts = {pmpm: [null, 4]};
  F.cells.find(c => c.k === 'c').parts = {pmpm: [-5, 5]}; F.cells.find(c => c.k === 'c').v.pmpm = -1;
  F.cells.find(c => c.k === 'd').parts = {pmpm: [7, 1]}; F.cells.find(c => c.k === 'd').v.pmpm = 7;
  F.cells.find(c => c.k === 'e').parts = {pmpm: [0, 2]};
  F.cells.find(c => c.k === 'f').parts = {pmpm: [4, 2]};
  const r = DV.render(F, {mark: 'crosstab', y: ['paid', 'pmpm'], cols: ['payer']}), X = r.xt;
  check('crosstab: renders as a grid', !r.refused && /role="grid"/.test(r.html));
  const colA = X.colE.find(c => c.assign.payer === 'A'), colT = X.colE.find(c => c.kind === 'grand');
  const tot = X.get(X.grand, colT, 'pmpm'), cellRatios = F.cells.filter(c => DV.hasVal(c.st.pmpm)).map(c => c.v.pmpm);
  check('crosstab: the PMPM total is sum(numerators) / sum(denominators) (16 / 19)', Math.abs(tot.v - 16 / 19) < 1e-9);
  check('crosstab: known-bad, the PMPM total is not the sum of the cell ratios', Math.abs(tot.v - cellRatios.reduce((a, b) => a + b, 0)) > 1e-6);
  check('crosstab: known-bad, nor their mean', Math.abs(tot.v - cellRatios.reduce((a, b) => a + b, 0) / cellRatios.length) > 1e-6);
  check('crosstab: a no-result cell\'s denominator still counts in the ratio total (A: 5 / 14)', Math.abs(X.get(X.grand, colA, 'pmpm').v - 5 / 14) < 1e-9);
  check('crosstab: an additive total sums the cells that have a value (A: 10 − 5)', X.get(X.grand, colA, 'paid').v === 5);
  check('crosstab: a total over a held cell is partial', X.get(X.grand, colA, 'paid').st === 'partial');
  const rowB = X.rowE.find(x => x.assign.month === '2024-02');
  check('crosstab: the no-result cell stays no result, not 0', X.get(rowB, colA, 'paid').st === 'none' && X.get(rowB, colA, 'paid').v == null);
  const tr = r.html.split('<tr').find(t => /data-xr="r1"/.test(t)) || '';
  check('crosstab: the no-result cell is written "no result", never 0', /2024-02/.test(tr) && /<span class="dv-xn">no result<\/span>/.test(tr) && !/>\$?0<\/td>[\s\S]*dv-xn/.test(tr.split('</th>')[1].split('</td>')[0] + '</td>'));
  check('crosstab: confirmed zero is written as 0', /<td [^>]*class="dv-xc st-zero[^"]*"[^>]*>\$0<\/td>/.test(r.html));
  check('crosstab: a partial cell carries the ⏸ badge; an incomplete period is hatched', /class="dv-xc st-partial[^"]*"[^>]*>[^<]*<svg class="dv-xb"/.test(r.html) && /dv-xinc/.test(r.html));
  check('crosstab: a combination with no fact is no result, not 0', (() => { const G = DV.frame(Object.assign({}, F, {cells: F.cells.filter(c => c.k !== 'e')})); const Y = DV.crosstab(G, {y: ['paid'], cols: ['payer']}); return Y.get(Y.rowE.find(x => x.assign.month === '2024-02'), Y.colE.find(c => c.assign.payer === 'B'), 'paid').st === 'none'; })());
  const noParts = frame(); noParts.fields.pmpm.scale = 1;
  const np = DV.crosstab(noParts, {y: ['pmpm'], cols: ['payer']});
  check('crosstab: a ratio total with a cell lacking numerator and denominator is refused, never averaged', np.get(np.grand, np.colE.find(c => c.kind === 'grand'), 'pmpm').st === 'refused' && /never a sum or an average/.test(np.get(np.grand, np.colE.find(c => c.kind === 'grand'), 'pmpm').why));
  // nested rows: a stepped tree, each group row carrying its subtotal
  const N = DV.crosstab(F, {y: ['paid'], cols: []});
  check('crosstab: nested rows get a subtotal row per group, then the grand total', N.rowE.filter(x => x.kind === 'sub').length === 3 && N.rowE[N.rowE.length - 1].kind === 'grand' && N.get(N.rowE.find(x => x.kind === 'sub' && x.value === '2024-01'), N.colE[0], 'paid').v === 17);
  // sorting: whole groups move, the grand total stays last, no-result rows sink
  const ord = DV.xtOrder(X, {col: colT.id, m: 'paid', dir: 'desc'}), lab = id => (X.rowE.find(x => x.id === id).assign.month || 'G');
  check('crosstab: sorting by a column orders rows by it and keeps the total last', ord.map(lab).join() === '2024-01,2024-02,2024-03,G');
  check('crosstab: sorting ascending reverses it', DV.xtOrder(X, {col: colT.id, m: 'paid', dir: 'asc'}).map(lab).join() === '2024-03,2024-02,2024-01,G');
  // the keyboard grid: one tab stop, labelled cells, sortable headers
  check('crosstab: one tab stop, every cell labelled, headers sortable', (r.html.match(/tabindex="0"/g) || []).length === 1 && (r.html.match(/role="gridcell"/g) || []).length === X.rowE.length * X.colE.length * 2 && /role="gridcell"[^>]*aria-label="[^"]+"/.test(r.html) && /data-xs="[^"]+" aria-sort="none"/.test(r.html));
  // multi-valued: totals across it would double count, so they are refused with the reason
  const tall = DV.fromTall([{entity: 1, attr: 'lang', value: 'en'}, {entity: 1, attr: 'lang', value: 'fr'}, {entity: 2, attr: 'lang', value: 'en'}, {entity: 1, attr: 'city', value: 'O'}, {entity: 2, attr: 'city', value: 'P'}], {dims: ['lang', 'city'], measure: {id: 'people', name: 'People'}});
  const T = DV.crosstab(tall, {y: ['people'], cols: ['city']}), tg = T.get(T.grand, T.colE.find(c => c.kind === 'grand'), 'people');
  check('crosstab: a total across a multi-valued dimension is refused with the reason', tg.st === 'refused' && /multi-valued/.test(tg.why));
  check('crosstab: known-bad, it would have counted 3 people for 2', T.grand && tall.cells.reduce((a, c) => a + c.v.people, 0) === 3 && tall.meta.entities === 2);
  check('crosstab: a total across a single-valued dimension of it is still drawn', T.get(T.rowE.find(x => x.value === 'en'), T.colE.find(c => c.kind === 'grand'), 'people').v === 2);
  check('crosstab: the refusal is written under the table', /total[s]? not shown: [^<]*multi-valued/.test(DV.render(tall, {mark: 'crosstab', y: ['people'], cols: ['city']}).html));
  const wide = DV.frame({fields: {d: {name: 'Day', kind: 'dim'}, p: {name: 'Plan', kind: 'dim'}, a: {name: 'A', kind: 'measure'}, b: {name: 'B', kind: 'measure'}, c: {name: 'C', kind: 'measure'}}, dims: ['p', 'd'], meas: ['a', 'b', 'c'], cells: Array.from({length: 30}, (x, i) => ({k: 'k' + i, kv: {p: 'P', d: 'd' + i}, v: {a: 1, b: 2, c: 3}}))});
  check('crosstab: too many columns is refused with a way out', /would need 93 columns; put Day on rows/.test(DV.render(wide, {mark: 'crosstab', cols: ['d']}).refused || '') && !DV.render(wide, {mark: 'crosstab', cols: []}).refused);
}
// 18. restricted dimensions: small-cell suppression, totals that can't leak, and the map's own refusals
{
  const zf = (rows, o = {}) => DV.frame({fields: {z: Object.assign({name: 'ZIP3', kind: 'dim', geo: 'zip3', restricted: true, suppress: {k: 11, unit: 'members'}}, o.z || {}), mm: {name: 'Member months', kind: 'measure', additive: true}, pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false, scale: 1}},
    dims: ['z'], meas: ['mm', 'pmpm'], cells: rows.map(([z, v, p]) => ({k: z, kv: {z}, v: {mm: v, pmpm: v / 10}, parts: {pmpm: [v, 10]}, pop: p}))});
  const Z = zf([['011', 160, 16], ['012', 330, 33], ['010', 50, 5], ['021', 200, 20], ['017', 180, 18]]);
  const S1 = DV.suppress(Z, {complementary: false}), at = (G, z) => G.cells.find(c => c.kv.z === z);
  check('suppression: an area under k members is suppressed, with no value, parts or member count', at(S1, '010').st.mm === 'suppressed' && at(S1, '010').v.mm == null && !at(S1, '010').parts.pmpm && at(S1, '010').pop == null);
  check('suppression: known-bad, an area at k or more is shown', at(S1, '011').st.mm === 'ok' && at(S1, '011').v.mm === 160);
  check('suppression: a suppressed area can\'t be drilled', at(S1, '010').k == null);
  const csv = DV.csv(S1, {y: ['mm', 'pmpm']});
  check('suppression: the CSV leaves it blank with its state, numerator and denominator too', /^010,,suppressed,0,,suppressed,0,,,yes$/m.test(csv));
  const xt = DV.render(Z, {mark: 'crosstab', y: ['mm']}), xg = xt.xt.get(xt.xt.grand, xt.xt.colE[0], 'mm');
  check('suppression: a crosstab total containing a suppressed cell is withheld with the reason', xg.st === 'refused' && /suppressed/.test(xg.why) && /suppressed<\/span>/.test(xt.html));
  // one rule for the Table, the Crosstab and the Map: the map suppresses the same small areas and withholds its total
  // ("All areas") whenever an area is suppressed, so neither one area nor the hidden block can be had by subtraction
  const m = DV.render(Z, {mark: 'map', y: ['mm']}, {width: 900, height: 420});
  const sup = m.frame.cells.filter(c => c.st.mm === 'suppressed');
  const shownTotal = G => { const t = G.marks.find(k => /^All areas/.test(k.lines[0])); return t ? +t.lines[0].split(': ').pop().replace(/[^\d.-]/g, '') : null; };
  check('map: an area under k members is suppressed, as in the crosstab', sup.length === 1 && at(m.frame, '010').sup === 'primary' && !m.refused);
  check('map: with a suppressed area the total is withheld with the reason, never printed', shownTotal(m) === null && /All areas/.test(m.html) && /withheld/.test(m.html) && /subtraction/.test(m.html) && !/>920</.test(m.html), m.html.match(/All areas.{0,300}/));
  check('map: the note says the total is withheld', /total of all areas is withheld/.test(m.note || m.html));
  // known-bad: the old rule (complementary suppression, then a total) still gives the hidden block away by subtraction
  const C = DV.suppress(Z, {complementary: true}), ct = DV.aggregate(C, C.cells, ['z'], 'mm');
  const block = ct.v - C.cells.filter(c => DV.hasVal(c.st.mm)).reduce((a, c) => a + c.v.mm, 0);
  check('known-bad: complementary suppression with a shown total gives the hidden block\'s sum by subtraction', ct.st === 'ok' && ct.v === 920 && block === C.cells.filter(c => c.st.mm === 'suppressed').reduce((a, c) => a + c.__orig.v.mm, 0) && block === 210, {ct, block});
  check('suppress (complementary, kept for callers that need it): hides one more area when a single small one would leak', C.suppression.complementary === 1 && at(C, '011').sup === 'complementary' && C.suppression.protected);
  check('suppress (complementary): two small areas that together reach k need no more hiding', DV.suppress(zf([['011', 160, 16], ['012', 330, 33], ['010', 50, 5], ['013', 60, 6]]), {complementary: true}).suppression.complementary === 0);
  check('map: suppressed areas are drawn distinctly, never as zero or a shade', /<polygon [^>]*fill="#eceae4"/.test(m.html) && />&lt;11</.test(m.html) && !m.marks.some(k => /ZIP3 010|^010/.test(k.lines[0]) && /: 0$/.test(k.lines[1])));
  check('map: no tile can be drilled (the dimension is restricted)', m.marks.every(k => k.k == null));
  check('map: an area with no member is a hollow tile that says so', m.marks.some(k => /no member in this area|no eligible result/.test(k.lines.join(' ')) ) && /stroke-dasharray="2 2"/.test(m.html));
  const clean = DV.render(zf([['011', 160, 16], ['012', 330, 33]]), {mark: 'map', y: ['mm']}, {width: 900});
  check('map: with nothing suppressed the total is shown, and it is the full total', shownTotal(clean) === 490 && />490</.test(clean.html));
  const lone = DV.render(zf([['010', 50, 5]]), {mark: 'map', y: ['mm']}, {width: 900});
  check('map: a lone small area is suppressed and the total withheld with the reason', /withheld/.test(lone.html) && lone.frame.cells[0].st.mm === 'suppressed');
  // what the map refuses
  const F = frame();
  check('map: refuses a non-geographic dimension with the reason', /Payer is not a geographic dimension/.test(DV.render(DV.frame(Object.assign({}, F, {dims: ['payer'], cells: F.cells.filter(c => c.kv.month === '2024-01')})), {mark: 'map', y: ['paid']}).refused || ''));
  check('map: refuses a restricted area without member counts (it couldn\'t suppress)', /member count/.test(DV.render(DV.frame(Object.assign({}, Z, {cells: Z.cells.map(c => Object.assign({}, c, {pop: undefined}))})), {mark: 'map', y: ['mm']}).refused || ''));
  check('map: refuses a restricted dimension with no small-cell rule', /no small-cell rule/.test(DV.render(zf([['011', 160, 16]], {z: {suppress: null}}), {mark: 'map', y: ['mm']}).refused || ''));
  check('every other view refuses a restricted dimension', ['bar', 'treemap', 'heat', 'line'].every(mk => /restricted/.test(DV.render(Z, {mark: mk, y: ['mm']}).refused || '')));
  check('a calculation over a restricted dimension is refused', /restricted/.test(DV.render(Z, {mark: 'crosstab', y: ['mm'], calc: {op: 'pct_total'}}).refused || ''));
  const opt = Object.fromEntries(DV.options(Z, {y: ['mm']}).map(o => [o.id, o]));
  check('options: the map is offered and suggested for a geographic dimension', opt.map.ok && DV.suggest(Z, {y: ['mm']}) === 'map');
  check('native table: the crosstab is native in both tools; the ZIP3 map needs an extra shape file in both, with notes that say how', DV.NATIVE.view.crosstab.tableau === 'native' && DV.NATIVE.view.crosstab.powerbi === 'native' && DV.NATIVE.view.map.tableau === 'extension' && DV.NATIVE.view.map.powerbi === 'extension' && /preview/.test(DV.NATIVE.view.map.note.powerbi) && /spatial file/.test(DV.NATIVE.view.map.note.tableau));
}
// 19. exports in display units: money stored in cents leaves in dollars to the cent, with the unit in the header;
// a ratio's numerator and denominator in the same units; members by display name with the code beside; spoken parts in words
{
  const cents = v => '$' + (v / 100).toFixed(2), C = {div: 100, dp: 2, unit: 'USD'};
  const U = DV.frame({fields: {payer: {name: 'Payer', kind: 'dim', label: v => ({BB: 'Bluebonnet Mutual', HW: 'Hollow Wren'})[v] || v},
      paid: {name: 'Paid', kind: 'measure', additive: true, fmt: cents, exp: C}, mm: {name: 'Member months', kind: 'measure', additive: true, fmt: v => String(v), exp: {dp: 0, unit: 'member months'}},
      pmpm: {name: 'PMPM', kind: 'measure', ratio: true, additive: false, scale: 1, fmt: cents, exp: {div: 100, dp: 2, unit: 'USD per member month'},
        partsOf: [{name: 'Paid', exp: C, fmt: cents}, {name: 'Member months', exp: {dp: 0}, fmt: v => String(v)}]}},
    dims: ['payer'], meas: ['paid', 'mm', 'pmpm'],
    cells: [{k: 'bb', kv: {payer: 'BB'}, v: {paid: 665110, mm: 65, pmpm: 665110 / 65}, parts: {pmpm: [665110, 65]}}, {k: 'hw', kv: {payer: 'HW'}, v: {paid: 1856960, mm: 4444, pmpm: 1856960 / 4444}, parts: {pmpm: [1856960, 4444]}}]});
  const lines = DV.csv(U, {y: ['paid', 'mm', 'pmpm']}).trim().split('\n'), head = lines[0], bb = lines.find(l => l.startsWith('Bluebonnet')) || lines.find(l => /(^|,)BB,/.test(l)) || '';
  const cols = head.match(/("[^"]*"|[^,]+)/g), row = bb.split(','), at = re => row[cols.findIndex(c => re.test(c))];
  check('CSV: money leaves in dollars to the cent, never cents', at(/^"Paid, USD"$/) === '6651.10');
  check('CSV: known-bad, a PMPM 100 times too big is caught', +at(/^"PMPM, USD per member month"$/) === 102.32 && +at(/^"PMPM, USD per member month"$/) !== 10232.46);
  check('CSV: the PMPM equals numerator over denominator in the written units', Math.abs(+at(/numerator/) / +at(/denominator/) - +at(/^"PMPM, USD/)) < .005 && at(/numerator/) === '6651.10' && at(/denominator/) === '65');
  check('CSV: counts leave as integers with their unit', at(/^"Member months, member months"$/) === '65');
  check('CSV: members leave by name with the code beside them', /^Payer,Payer code,/.test(head) && bb.startsWith('Bluebonnet Mutual,BB,'));
  const r = DV.render(U, {mark: 'crosstab', y: ['pmpm']});
  check('spoken parts are in words and display units, never cents run into a formatted value', /Paid \$18569\.60 ÷ Member months 4444/.test(r.html) && !/1856960/.test(r.html));
  check('the crosstab total speaks its summed parts in display units', /Paid \$25220\.70 ÷ Member months 4509: numerators/.test(r.html) && !/2522070/.test(r.html));
  const P = DV.calc(U, {mark: 'bar', x: 'payer', y: ['paid'], calc: {op: 'pct_total'}});
  check('CSV: a percent of total leaves as a percent, not divided as money', /"Paid · % of total, percent"/.test(DV.csv(P, {y: ['paid']})) && /,26\.37,/.test(DV.csv(P, {y: ['paid']})));
}
// 20. a shared denominator (an all-member denominator, not split by a dimension it doesn't carry) counts once in a total
{
  const S = DV.frame({fields: {sp: {name: 'Specialty', kind: 'dim'}, c: {name: 'PMPM contribution', kind: 'measure', ratio: true, additive: false, scale: 1}},
    dims: ['sp'], meas: ['c'], cells: [['A', 300], ['B', 500], ['C', 200]].map(([sp, paid]) => ({k: sp, kv: {sp}, v: {c: paid / 100}, parts: {c: [paid, 100, '', '', 'all']}}))});
  const r = DV.render(S, {mark: 'crosstab', y: ['c']}), g = r.xt.get(r.xt.grand, r.xt.colE[0], 'c');
  check('a shared denominator is counted once: the contributions add up to the overall ratio (known-bad: divided by 3 x 100)', Math.abs(g.v - 10) < 1e-9 && Math.abs(g.v - 1000 / 300) > 1);
}
// 21. incomplete periods are marked on every view that draws them (frame(): 2024-03 is still filling)
{
  const bar = DV.render(frame(), {mark: 'bar', y: ['paid'], x: 'month', color: 'payer', stack: false});
  const hatchId = (/<pattern id="(h[^"]+)"/.exec(bar.html) || [])[1];
  check('bar: the incomplete period gets a hatched band behind it', hatchId && (bar.html.match(/<rect [^>]*fill="url\(#h[^"]*\)"[^>]*class="dv-inc"/g) || []).length === 1);
  check('bar: the band is labelled as still filling', /incomplete · still filling/.test(bar.html));
  const incMarks = marksOf(bar).map((m, i) => [m, i]).filter(([m]) => m.k === 'f').map(([, i]) => i);
  const hatched = [...bar.html.matchAll(/<rect [^>]*fill="url\(#h[^"]*\)" pointer-events="none"\/>/g)].length;
  check('bar: each bar in an incomplete period is hatched over and faded', incMarks.length === 1 && hatched >= 1 && rects(bar.html).some(x => x.i === incMarks[0] && /fill-opacity="\.5"/.test(x.tag)));
  const settled = marksOf(bar).findIndex(m => m.k === 'd');
  check('bar: a settled bar is not faded (known-bad: every bar faded)', settled >= 0 && rects(bar.html).some(x => x.i === settled && !/fill-opacity/.test(x.tag)));
  const ln = DV.render(frame(), {mark: 'line', y: ['paid'], x: 'month', color: 'payer'});
  const segs = [...ln.html.matchAll(/<line [^>]*class="dv-seg[^"]*" data-series="B"\/>/g)].map(m => m[0]);
  check('line: the segment into an incomplete period is dashed, the settled one solid', segs.length === 2 && !/stroke-dasharray/.test(segs[0]) && /stroke-dasharray="5 4"/.test(segs[1]));
  // a rolling window that reaches back over an incomplete period is flagged, not passed off as settled
  const months = ['2024-01', '2024-02', '2024-03', '2024-04', '2024-05', '2024-06'];
  const R = DV.frame({fields: {month: {name: 'Month', kind: 'dim', time: 'valid', order: months}, paid: {name: 'Paid', kind: 'measure', additive: true}},
    dims: ['month'], meas: ['paid'], cells: months.map(mo => ({k: mo, kv: {month: mo}, v: {paid: 10}})), maturity: (d, v) => v === '2024-03' ? 'incomplete' : null});
  const r3 = DV.calc(R, {mark: 'line', y: ['paid'], x: 'month', calc: {op: 'rolling3'}}), at = k => r3.cells.find(c => c.k === k);
  check('rolling 3: a window that includes an incomplete period is immature and says so', at('2024-04').st.paid === 'immature' && /includes an incomplete period/.test(at('2024-04').note || ''));
  check('rolling 3: a window clear of it is settled (known-bad: every window flagged)', at('2024-06').st.paid === 'ok' && at('2024-05').st.paid === 'immature');
  // scatter: a partial point says so in its tooltip
  const sc = DV.render(frame(), {mark: 'point', y: ['paid', 'pmpm']}), sp = marksOf(sc).find(m => m.k === 'c');
  check('scatter: a partial point says "partial" in its tooltip', sp && sp.lines.some(l => /partial: held chains not counted/.test(l)));
}
// 15. compact axis numbers
check('compact numbers read like a BI axis', DV.compact(1500, '$') === '$1.5K' && DV.compact(80000) === '80K' && DV.compact(-2500000, '$') === '−$2.5M' && DV.compact(0) === '0');

// 16. spans, a fixed axis, and marks that say how they can be worked (the Loft's findings F01, F05 and F02)
{
  const rows = [{lane: 'Kick', id: 'c1', what: 'Intro', from: 1, to: 5}, {lane: 'Kick', id: 'c2', what: 'Groove', from: 5, to: 13}, {lane: 'Hat', id: 'c3', what: 'Intro', from: 1, to: 5}];
  const F = DV.fromRows(rows, {dims: ['lane', 'id', 'what'], meas: ['from', 'to'], fields: {lane: {name: 'Track', order: ['Hat', 'Kick']}, from: {name: 'From bar'}, to: {name: 'To bar'}}});
  const S = {mark: 'span', x: 'lane', color: 'what', y: ['from', 'to']}, r = DV.render(F, S, {});
  const rects = [...r.html.matchAll(/<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)"[^>]*data-dv="(\d+)"/g)].map(m => ({x: +m[1], y: +m[2], w: +m[3], i: +m[4]}));
  check('span: one mark per row, drawn from plain rows', !r.refused && r.marks.length === 3 && rects.length === 3);
  check('span: a span\'s width is its length on a shared axis', Math.abs(rects[1].w / rects[0].w - 2) < .05 && Math.abs(rects[1].x - (rects[0].x + rects[0].w)) < .2 && rects[0].x === rects[2].x);
  check('span: lanes follow the declared order (Hat above Kick)', rects[2].y < rects[0].y && rects[0].y === rects[1].y);
  check('span: each mark names its lane, its start and its end', /Kick/.test(r.marks[0].lines[0]) && r.marks[0].lines[1] === 'From bar: 1' && r.marks[0].lines[2] === 'To bar: 5');
  check('span: refused in words with one measure', /two measures: where each span starts and where it ends/.test(DV.render(F, Object.assign({}, S, {y: ['from']}), {}).refused || ''));
  check('span: refused in words with no lane dimension', /dimension for the lanes/.test(DV.render(DV.fromRows([{from: 1, to: 2}], {dims: [], meas: ['from', 'to']}), {mark: 'span', y: ['from', 'to']}, {}).refused || ''));
  check('span: a span that ends before it starts is refused, not drawn backwards', /ends before it starts/.test(DV.render(DV.fromRows([{lane: 'a', from: 5, to: 2}], {dims: ['lane'], meas: ['from', 'to']}), {mark: 'span', x: 'lane', y: ['from', 'to']}, {}).refused || ''));
  check('span: rows with no start or end are refused, never drawn at zero', /no row with both a start and an end/.test(DV.render(DV.fromRows([{lane: 'a', from: '', to: ''}], {dims: ['lane'], meas: ['from', 'to']}), {mark: 'span', x: 'lane', y: ['from', 'to']}, {}).refused || ''));
  check('span: the picker offers it with its reason like any other mark', DV.options(F, S).some(o => o.id === 'span' && o.ok) && DV.options(F, {x: 'lane', y: ['from']}).some(o => o.id === 'span' && !o.ok && /two measures/.test(o.why || o.reason || JSON.stringify(o))));
  const fx = DV.render(F, Object.assign({}, S, {domain: {x: [1, 33]}}), {});
  check('fixed axis: a span chart keeps the range it is given', fx.marks[0].edit.scale.lo === 1 && fx.marks[0].edit.scale.hi === 33 && r.marks[0].edit.scale.hi < 33);
  const B = DV.fromRows([{s: 'a', v: .5}, {s: 'b', v: .8}], {dims: ['s'], meas: ['v']});
  const free = DV.render(B, {mark: 'bar', x: 's', y: ['v']}, {}), pin = DV.render(B, {mark: 'bar', x: 's', y: ['v'], domain: {y: [0, 2]}}, {});
  const hOf = res => +/<rect[^>]*height="([\d.]+)"[^>]*data-dv="0"/.exec(res.html)[1];
  check('fixed axis: bars are drawn against the range given, not the data\'s own', pin.marks[0].edit.scale.hi === 2 && free.marks[0].edit.scale.hi < 2 && Math.abs(hOf(free) / hOf(pin) - 2 / free.marks[0].edit.scale.hi) < .05);
  check('fixed axis: a range that is not two rising numbers is refused in words', /fixed y axis needs two numbers, the lower first/.test(DV.render(B, {mark: 'bar', x: 's', y: ['v'], domain: {y: [2, 0]}}, {}).refused || '') && /fixed x axis/.test(DV.render(F, Object.assign({}, S, {domain: {x: ['a', 3]}}), {}).refused || ''));
  check('workable marks: a plain bar says which measure it changes and on what scale', free.marks[0].edit && free.marks[0].edit.type === 'bar' && free.marks[0].edit.m === 'v' && free.marks[0].edit.cell.kv.s === 'a');
  const St = DV.fromRows([{s: 'a', g: 'x', v: 1}, {s: 'a', g: 'y', v: 2}], {dims: ['s', 'g'], meas: ['v']});
  check('workable marks: a stacked bar is not offered for dragging (its top is not its value)', DV.render(St, {mark: 'bar', x: 's', color: 'g', y: ['v']}, {}).marks.every(m => !m.edit));
  check('workable marks: a span says its two measures', r.marks[1].edit.type === 'span' && r.marks[1].edit.ms.join() === 'from,to' && r.marks[1].edit.cell.kv.id === 'c2');
  const bar = frame => DV.render(frame, {mark: 'bar', x: 's', y: ['v']}, {}).marks;
  const grouped = DV.fromTall(['one', 'two'].map(entity => ({entity, attr: 's', value: 'a'})),
    {dims: ['s'], measure: {id: 'v'}});
  check('aggregate bar stays readable and explains why it cannot edit a member', bar(grouped).length === 1 &&
    !bar(grouped)[0].edit && bar(grouped)[0].lines.some(x => /single source row/.test(x)));
  const repeated = DV.fromTall([{entity: 1, attr: 's', value: 'a'}, {entity: 1, attr: 'amount', value: 4},
    {entity: 1, attr: 'amount', value: 6}], {dims: ['s'], measure: {id: 'v', attr: 'amount'}});
  check('one entity with two contributing facts is still an aggregate', repeated.cells[0].v.v === 10 && !bar(repeated)[0].edit);
  const duplicate = DV.fromRows([{s: 'a', v: 1}, {s: 'a', v: 2}], {dims: ['s'], meas: ['v']});
  check('duplicate keys cannot select the first row for editing', bar(duplicate).length && bar(duplicate).every(m => !m.edit));
  F.cells[0].n.to = 2;
  const spans = DV.render(F, S, {}).marks;
  check('a many-row end locks the whole span and leaves its neighbour editable', !spans[0].edit && spans[1].edit);
  check('editable and mount do nothing, quietly, where there is no page', DV.editable(null, r) === null && DV.mount(null, F, S) === null);
}

// 17. workouts engine fixes: waffle (H-SCAFFOLD), spotlight & rank color (H-PAGES, H-RANKCOLOR),
//     layered geo map & spatial primitives (H-MARKLAYERS, H-SPATIALCALC), and Marimekko (H-RUNNINGSUM, H-TABLECALCONLY)
{
  // W09 waffle: zero scaffold rows needed, honest rounding diagnostics, semantic refusals
  const WF = DV.fromRows([
    {seg: 'Consumer', sales: 1161401.34, ratio: 0.12},
    {seg: 'Corporate', sales: 706146.37, ratio: 0.13},
    {seg: 'Home Office', sales: 429653.15, ratio: 0.14},
  ], {dims: ['seg'], meas: ['sales', 'ratio'], fields: {seg: {name: 'Segment'}, sales: {name: 'Sales', additive: true, fmt: usd}, ratio: {name: 'Profit Ratio', ratio: true, additive: false}}});
  const wr = DV.render(WF, {mark: 'waffle', x: 'seg', y: ['sales'], waffle: {grid: 10, mode: 'multiples', rounding: 'exact'}, noTooltips: true});
  check('waffle: draws all 3 segments directly without a 100-row scaffold table', !wr.refused && wr.marks.length === 3 && /dv-waffle-panel/.test(wr.html));
  check('waffle: exposes independent rounding sum (101%) vs Hamilton 100% diagnostics', wr.waffleDiag && wr.waffleDiag.sumIndependent === 101 && wr.waffleDiag.sumHamilton === 100);
  check('waffle: fractional sub-cell clipPath rendered for exact 50.56% proportion', /<clipPath id="wf/.test(wr.html));
  check('waffle: propagates noTooltips flag cleanly', wr.noTooltips === true);
  check('waffle: refuses a ratio measure with semantic reason', /ratio of sums/.test(DV.render(WF, {mark: 'waffle', x: 'seg', y: ['ratio']}).refused || ''));
  const WNeg = DV.fromRows([{seg: 'A', sales: 50}, {seg: 'B', sales: -10}], {dims: ['seg'], meas: ['sales']});
  check('waffle: refuses negative values', /negative/.test(DV.render(WNeg, {mark: 'waffle', x: 'seg', y: ['sales']}).refused || ''));
  check('waffle: mosaic mode allocates exactly 100 Hamilton cells', (() => { const m = DV.render(WF, {mark: 'waffle', x: 'seg', y: ['sales'], waffle: {grid: 10, mode: 'mosaic', rounding: 'hamilton'}}); return !m.refused && m.waffleDiag.sumHamilton === 100; })());

  // W10 spotlight & colorBy: rank
  const SF = DV.fromRows([
    {cat: 'Furniture', sub: 'Chairs', sales: 85079},
    {cat: 'Technology', sub: 'Phones', sales: 79178},
    {cat: 'Furniture', sub: 'Tables', sales: 60835},
    {cat: 'Office Supplies', sub: 'Storage', sales: 58846},
    {cat: 'Technology', sub: 'Machines', sales: 55907},
    {cat: 'Technology', sub: 'Copiers', sales: 49599},
  ], {dims: ['cat', 'sub'], meas: ['sales'], fields: {cat: {name: 'Category'}, sub: {name: 'Sub-Category'}, sales: {name: 'Sales', fmt: usd}}});
  const cyc = DV.spotlightCycle(SF, {dim: 'cat', measure: 'sales', order: 'desc'});
  check('spotlightCycle: orders categories descending by total sales (Technology #1, Furniture #2, Office Supplies #3)', cyc.length === 3 && cyc[0].value === 'Technology' && cyc[1].value === 'Furniture' && cyc[2].value === 'Office Supplies');
  const sp = DV.render(SF, {mark: 'bar', orientation: 'horizontal', x: 'sub', color: 'cat', y: ['sales'], sort: 'desc', colorBy: 'rank', rankPalette: ['#111111', '#222222', '#333333'], spotlight: {dim: 'cat', active: 'Technology', dimOpacity: 0.2}});
  check('spotlight: keeps all 6 bars intact while marking active vs dimmed classes', !sp.refused && sp.marks.length === 6 && /dv-spot-on/.test(sp.html) && /dv-spot-dim/.test(sp.html) && /fill-opacity="0\.2"/.test(sp.html));
  check('rank color: assigns rank-1 palette colour to top-ranked category without a RANK() calc', /fill="#111111"/.test(sp.html) && /fill="#222222"/.test(sp.html) && /fill="#333333"/.test(sp.html));

  // W11 spatial primitives & geo_layers
  const bosLga = DV.spatial.haversine(42.3643, -71.0052, 40.7772, -73.8726, 'mi');
  check('spatial.haversine: BOS to LGA is ~184.5 miles', Math.abs(bosLga - 184.5) < 1.5);
  const ring = DV.spatial.bufferRing(33.6407, -84.4277, 500, 'mi', 36);
  check('spatial.bufferRing: generates closed geodesic ring at ~500 miles', ring.length === 37 && Math.abs(DV.spatial.haversine(33.6407, -84.4277, ring[0][1], ring[0][0], 'mi') - 500) < 0.5);
  const arc = DV.spatial.greatCircle(42.3643, -71.0052, 33.9425, -118.408, 16);
  check('spatial.greatCircle: curves northward over mid-continent vs linear midpoint', arc.length === 17 && arc[8][1] > (42.3643 + 33.9425) / 2 + 1.5);
  const GF = DV.fromRows([
    {dest: 'LGA', dest_city: 'New York', dest_lat: 40.7772, dest_lon: -73.8726, airlines: 3},
    {dest: 'LAX', dest_city: 'Los Angeles', dest_lat: 33.9425, dest_lon: -118.408, airlines: 4},
  ], {dims: ['dest', 'dest_city'], meas: ['dest_lat', 'dest_lon', 'airlines']});
  const gr = DV.render(GF, {mark: 'geo_layers', geo: {origin: {code: 'BOS', label: 'Boston', lat: 42.3643, lon: -71.0052}, radius: 300, unit: 'mi'}});
  check('geo_layers: filters destinations strictly within buffer radius (1 in, 1 out)', !gr.refused && gr.geoCounts.inBuffer === 1 && gr.geoCounts.outBuffer === 1);
  check('geo_layers: draws all four map layers (buffer, route, destination, origin)', /dv-gl-buffer/.test(gr.html) && /dv-gl-routes/.test(gr.html) && /dv-gl-dests/.test(gr.html) && /dv-gl-origin/.test(gr.html));
  check('geo_layers: refuses negative buffer radius', /non-negative/.test(DV.render(GF, {mark: 'geo_layers', geo: {origin: {code: 'BOS', lat: 42.36, lon: -71.0}, radius: -50}}).refused || ''));
  check('geo_layers: refuses unknown layer kind', /unknown map layer kind/.test(DV.render(GF, {mark: 'geo_layers', geo: {origin: {code: 'BOS', lat: 42.36, lon: -71.0}, radius: 500}, layers: [{id: 'x', kind: 'heatmap3d'}]}).refused || ''));

  // W12 Marimekko: variable-width stacked bars without RUNNING_SUM / WINDOW_SUM
  const MF = DV.fromRows([
    {job: 'Entry', gender: 'Female', pct: 0.46, col_w: 0.53},
    {job: 'Entry', gender: 'Male', pct: 0.54, col_w: 0.53},
    {job: 'Manager', gender: 'Female', pct: 0.37, col_w: 0.28},
    {job: 'Manager', gender: 'Male', pct: 0.63, col_w: 0.28},
    {job: 'C-Suit', gender: 'Female', pct: 0.19, col_w: 0.01},
    {job: 'C-Suit', gender: 'Male', pct: 0.81, col_w: 0.01},
  ], {dims: ['job', 'gender'], meas: ['pct', 'col_w'], fields: {
    job: {name: 'Job Type', order: ['Entry', 'Manager', 'C-Suit']},
    gender: {name: 'Gender', order: ['Female', 'Male']},
    pct: {name: 'Gender Share', partOfWhole: true, additive: false},
    col_w: {name: 'Workforce Share', partOfWhole: true, additive: false},
  }});
  const mr = DV.render(MF, {mark: 'marimekko', x: 'job', color: 'gender', y: ['pct'], widthMeasure: 'col_w', marimekko: {parityLine: 0.5, pipelineLens: true}});
  check('marimekko: renders all 6 variable-width stacked cells with 50% parity line', !mr.refused && mr.marks.length === 6 && /50% parity/.test(mr.html));
  check('marimekko: computes normalized column widths summing to 1.0', mr.mekkoCols && Math.abs(mr.mekkoCols.reduce((a, c) => a + c.widthNorm, 0) - 1) < 1e-9);
  check('marimekko: refuses a plain non-partOfWhole ratio measure', /ratio of sums/.test(DV.render(frame(), {mark: 'marimekko', x: 'month', color: 'payer', y: ['pmpm']}).refused || ''));
  check('marimekko: refuses negative values', /negative/.test(DV.render(frame(), {mark: 'marimekko', x: 'month', color: 'payer', y: ['paid']}).refused || ''));
}

console.log(`${n} checks, ${failed.length} failed`);
process.exit(failed.length || !n ? 1 : 0);
