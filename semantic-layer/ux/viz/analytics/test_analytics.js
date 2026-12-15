// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for the analytics pane (analytics.js + rows). Run `node test_analytics.js`; exits non-zero on any
// failure or if none ran. Each check has a known-bad case it must catch (spec 15.1). mutations.js breaks it on purpose.
'use strict';
const path = require('path');
const DV = require(process.env.VIZ_JS || path.join(__dirname, '..', 'viz.js'));
const A = require(process.env.ANA_JS || path.join(__dirname, 'analytics.js'));
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const near = (a, b, t = 1e-6) => Math.abs(a - b) <= t * Math.max(1, Math.abs(b));

// a monthly frame: one or two payers, the last month still filling
const months = Array.from({length: 12}, (_, i) => `2024-${String(i + 1).padStart(2, '0')}`);
function frame(vals, o = {}) {
  const cells = [];
  Object.entries(vals).forEach(([payer, vs]) => vs.forEach((v, i) => cells.push({k: payer + i, kv: {month: months[i], payer}, v: {paid: v}, st: v == null ? {paid: 'none'} : {}})));
  return DV.frame(Object.assign({fields: {month: {name: 'Month', kind: 'dim', time: 'valid', order: months}, payer: {name: 'Payer', kind: 'dim'}, paid: {name: 'Paid', kind: 'measure', additive: true}},
    dims: ['month', 'payer'], meas: ['paid'], cells, maturity: (d, v) => o.incomplete && d === 'month' && v === months[vals[Object.keys(vals)[0]].length - 1] ? 'incomplete' : null}, o.frame || {}));
}
const one = vs => { const F = frame({A: vs}); F.dims = ['month']; return F; };
const titles = html => [...html.matchAll(/data-ana="([a-z_0-9]+)"[^>]*>(?:<title>([^<]*)<\/title>)?/g)].map(m => ({id: m[1], t: m[2] || ''}));

// 1. rows load, and bad rows are refused when they load (not when a chart is drawn)
check('rows: eight methods installed', A.order.length === 8);
check('rows: every method became a target-setting feature', A.order.every(id => DV.NATIVE.feature['ana_' + id]));
const fs = require('fs'), src = A.readDir(path.join(__dirname, 'rows'));
const bad = f => { const r = A.install(Object.assign({}, src, f)); A.install(src); return r; };
check('rows: an unknown method is refused', !bad({methods: src.methods.replace('trend_linear,trend,Linear trend,Trend,ols,', 'trend_linear,trend,Linear trend,Trend,magic,')}).ok);
check('rows: a forecast method under the trend kind is refused', !bad({methods: src.methods.replace(',trend,Linear trend,Trend,ols,', ',trend,Linear trend,Trend,holt,')}).ok);
check('rows: a missing sentence is refused', !bad({words: src.words.replace(/^few,.*$/m, '')}).ok);
check('rows: min_points below 2 is refused', !bad({methods: src.methods.replace('degree=1,3,line', 'degree=1,1,line')}).ok);
check('rows: a degree-3 trend is refused', !bad({methods: src.methods.replace('degree=2,4', 'degree=3,4')}).ok);

// 2. least squares: an exact line is recovered, with R² 1, and the slope's p-value is tiny
const f = A.ols([1, 2, 3, 4, 5], [3, 5, 7, 9, 11], 1);
check('ols: slope 2, intercept 1', near(f.beta[1], 2) && near(f.beta[0], 1));
check('ols: R² is 1 on an exact line', near(f.r2, 1));
const noisy = A.ols([1, 2, 3, 4, 5, 6, 7, 8], [5, 3, 6, 2, 7, 3, 5, 4], 1);
check('ols: a flat noisy series has a large p-value', noisy.p > .5);
check('t CDF: t=2.0 with 10 df is 0.9633', near(A.tCdf(2, 10), 0.96331, 1e-4));
check('z: 95% is 1.96', near(A.zOf(.95), 1.95996, 1e-4));

// 3. trend lines on a chart: drawn, fitted only on complete periods, tip says R² and p
const up = [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 5];
let r = DV.render(frame({A: up}, {incomplete: true}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_linear'}]});
let ts = titles(r.html).filter(t => t.id === 'trend_linear');
check('trend: drawn', ts.length === 1);
check('trend: the incomplete last month is left out of the fit (R² 1 on the rest)', /R² 1\.000/.test(ts[0] && ts[0].t || ''));
check('trend: the tip names 11 complete periods', /11 complete periods/.test(ts[0] && ts[0].t || ''));
r = DV.render(frame({A: [10, 12, null, 16, 18, 20]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_linear'}]});
check('trend: a no-result cell is skipped, not fitted as zero', /R² 1\.000/.test((titles(r.html)[0] || {}).t || ''));
r = DV.render(frame({A: [10, 12, 14, 16], B: [5, 4, 3, 2]}, {frame: {}}), {mark: 'line', x: 'month', color: 'payer', y: ['paid'], ref: [{type: 'trend_linear'}]});
check('trend: one line per series on an unstacked chart', titles(r.html).filter(t => t.id === 'trend_linear').length === 2);
r = DV.render(frame({A: [1, 2]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_linear'}]});
check('trend: too few periods is refused in words', /needs at least 3 complete periods/.test(r.html) && !titles(r.html).length);
r = DV.render(frame({A: [4, -2, 6, 8]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_exp'}]});
check('trend: exponential refuses a negative value and names it', /needs every value above zero/.test(r.html) && !titles(r.html).length);
r = DV.render(frame({A: [2, 4, 8, 16, 32]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_exp'}]});
check('trend: exponential fits a doubling series exactly', /R² 1\.000/.test((titles(r.html)[0] || {}).t || ''));
r = DV.render(frame({A: [3, 12, 27, 48, 75]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_power'}]});
check('trend: power fits 3 × period² exactly', /R² 1\.000/.test((titles(r.html)[0] || {}).t || '') && /3 × period\^2\b/.test((titles(r.html)[0] || {}).t || ''));
const Fp = frame({A: [10, 20, 30]}); Fp.fields.payer.order = undefined;
r = DV.render(frame({A: [3, 4, 5, 6]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_poly2'}]});
check('trend: the curve is drawn and its tip says no p-value', /p-value not computed/.test((titles(r.html)[0] || {}).t || ''));

// 4. forecast: Holt continues a straight line, the band widens, future periods are named, totals untouched
const line = [100, 110, 120, 130, 140, 150, 160, 170];
r = DV.render(frame({A: line}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
const fcTips = titles(r.html).filter(t => t.id === 'forecast' && t.t.startsWith('Forecast for'));
check('forecast: three periods ahead', fcTips.length === 3);
check('forecast: continues the line (2024-09 is 180)', /Forecast for 2024-09: 180\b/.test(fcTips[0] && fcTips[0].t || ''));
check('forecast: future periods are named on the axis', /2024-11<\/text>/.test(r.html));
const h = A.holt([10, 14, 9, 15, 11, 16, 12, 17], .05), band = k => { let s = 1; for (let j = 1; j < k; j++) s += (h.alpha * (1 + j * h.beta)) ** 2; return Math.sqrt(s); };
check('forecast: the band widens with the horizon', band(3) > band(2) && band(2) > band(1));
check('forecast: the frame\'s cells are unchanged (never added into a total)', r.frame.cells.length === 8 && r.frame.cells.every((c, i) => c.v.paid === line[i]));
r = DV.render(frame({A: line.concat([20])}, {incomplete: true}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
check('forecast: starts from the last complete period and covers the incomplete one', /Forecast for 2024-09: 180\b/.test(r.html));
r = DV.render(frame({A: [1, 2, 3, 4, 5]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
check('forecast: five periods is refused (needs six)', /needs at least 6 complete periods/.test(r.html));
const Fn = DV.frame({fields: {p: {name: 'Provider', kind: 'dim', order: ['a', 'b', 'c', 'd', 'e', 'f']}, paid: {name: 'Paid', kind: 'measure'}}, dims: ['p'], meas: ['paid'],
  cells: 'abcdef'.split('').map((p, i) => ({k: p, kv: {p}, v: {paid: i + 1}}))});
r = DV.render(Fn, {mark: 'line', x: 'p', y: ['paid'], ref: [{type: 'forecast'}]});
check('forecast: refused on an axis that is not time', /needs a time axis/.test(r.html));
r = DV.render(frame({A: [1, 2, null, 4, 5, 6, 7]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
check('forecast: a gap in the run is refused, not smoothed over', /with gaps/.test(r.html));
check('names: the period after 2024-12 is 2025-01; 2024-Q4 then 2025-Q1', A.nextName('2024-12') === '2025-01' && A.nextName('2024-Q4') === '2025-Q1' && A.nextName('2024-02-28') === '2024-02-29');

// the band, read off the chart: 95% (1.96 sigma) one period ahead, wider each period after
const zig = [10, 14, 9, 15, 11, 16, 12, 17, 13, 18];
const Fz = frame({A: zig}); Fz.fields.paid.fmt = v => v.toFixed(4);
r = DV.render(Fz, {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
const bands = [...r.html.matchAll(/95% band ([-\d.]+) to ([-\d.]+)/g)].map(m => +m[2] - +m[1]);
const hz = A.holt(zig, .05);
check('forecast: one period ahead the band is 1.96 sigma each side', bands.length === 3 && near(bands[0], 2 * 1.95996 * hz.sigma, 1e-3));
check('forecast: the band is wider each period ahead', bands[1] > bands[0] && bands[2] > bands[1]);
r = DV.render(frame({A: line.concat([20])}, {incomplete: true}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]});
check('forecast: the incomplete month is named once on the axis, not again as a future period', (r.html.match(/>2024-09<\/text>/g) || []).length === 1);
check('forecast: future periods sit inside the chart', [...r.html.matchAll(/<text x="([\d.]+)"[^>]*class="dv-t dv-ax dv-fcax"/g)].every(m => +m[1] < 800) && /dv-fcax/.test(r.html));

// 5. anomalies: one spike is flagged, a clean line has none, an incomplete period is never flagged
const spike = [10, 11, 12, 13, 60, 15, 16, 17, 18, 19];
r = DV.render(frame({A: spike}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'anomaly'}]});
let an = titles(r.html).filter(t => t.id === 'anomaly');
check('anomaly: the spike is flagged', an.length === 1 && /Anomaly: 60 is/.test(an[0].t) && /above/.test(an[0].t));
r = DV.render(frame({A: [10, 11, 12, 13, 14, 15, 16, 17]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'anomaly'}]});
check('anomaly: a clean line has none', titles(r.html).filter(t => t.id === 'anomaly').length === 0);
r = DV.render(frame({A: [10, 11, 12, 13, 14, 15, 16, 2]}, {incomplete: true}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'anomaly'}]});
check('anomaly: a low incomplete month is not an anomaly', titles(r.html).filter(t => t.id === 'anomaly').length === 0);

// 6. clusters on a scatter: two clear groups are found, deterministically, with centres
const pts = [[1, 1], [1.2, .9], [.8, 1.1], [1.1, 1.2], [9, 9], [9.2, 8.8], [8.9, 9.1], [9.1, 9.3]];
const Fs = DV.frame({fields: {who: {name: 'Who', kind: 'dim'}, a: {name: 'A', kind: 'measure'}, b: {name: 'B', kind: 'measure'}}, dims: ['who'], meas: ['a', 'b'],
  cells: pts.map((p, i) => ({k: 'p' + i, kv: {who: 'p' + i}, v: {a: p[0], b: p[1]}}))});
const cl = A.cluster(Fs, Fs.cells, 'a', 'b');
check('cluster: two groups found by silhouette', cl.k === 2 && cl.sil > .8);
check('cluster: the low group is cluster 1', cl.of.get('p0') === 0 && cl.of.get('p4') === 1);
check('cluster: same rows, same answer', JSON.stringify([...A.cluster(Fs, Fs.cells, 'a', 'b').of]) === JSON.stringify([...cl.of]));
r = DV.render(Fs, {mark: 'point', y: ['a', 'b'], cluster: true});
check('cluster: drawn with two centres and a legend', (r.html.match(/dv-centre/g) || []).length === 2 && /2 clusters by k-means/.test(r.html));
check('cluster: a point\'s tip names its cluster', /Cluster 1 of 2/.test(r.html));
check('cluster: too few points is refused in words', /needs at least 6/.test(A.cluster(Fs, Fs.cells.slice(0, 4), 'a', 'b').refused || ''));
const three = [[1, 1], [1.1, .9], [.9, 1.1], [5, 5], [5.1, 4.9], [4.9, 5.1], [9, 1], [9.1, .9], [8.9, 1.1]];
const F3 = DV.frame({fields: {who: {name: 'Who', kind: 'dim'}, a: {name: 'A', kind: 'measure'}, b: {name: 'B', kind: 'measure'}}, dims: ['who'], meas: ['a', 'b'],
  cells: three.map((p, i) => ({k: 'q' + i, kv: {who: 'q' + i}, v: {a: p[0], b: p[1]}})).reverse()});
check('cluster: three groups are found when there are three', A.cluster(F3, F3.cells, 'a', 'b').k === 3);
check('cluster: names follow position (lowest A is cluster 1), whatever the row order', A.cluster(F3, F3.cells, 'a', 'b').of.get('q0') === 0 && A.cluster(F3, F3.cells, 'a', 'b').of.get('q8') === 2);
check('cluster: a person can ask for three', A.cluster(Fs, Fs.cells, 'a', 'b', 3).k === 3);

// 7. the target setting: Power BI native refuses an exponential trend; Tableau native refuses anomalies
r = DV.render(frame({A: [2, 4, 8, 16]}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'trend_exp'}]}, {target: 'powerbi'});
check('native: Power BI mode refuses an exponential trend', !!r.refused);
r = DV.render(frame({A: spike}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'anomaly'}]}, {target: 'tableau'});
check('native: Tableau mode refuses the anomaly mark', !!r.refused);
r = DV.render(frame({A: line}), {mark: 'line', x: 'month', y: ['paid'], ref: [{type: 'forecast'}]}, {target: 'tableau'});
check('native: Tableau mode draws a forecast', !r.refused);
r = DV.render(frame({A: line}), {mark: 'treemap', y: ['paid'], ref: [{type: 'trend_linear'}]});
check('views: a treemap with a trend still draws, and the trend is not on it', !r.refused && !titles(r.html || '').length);

// 8. conditional formatting in the crosstab: rows load, bars, icons and rules; no-value cells and totals never formatted
check('formats: four rows installed and known to the target setting', A.forder.length === 4 && A.forder.every(id => DV.NATIVE.feature['fmt_' + id]));
check('formats: icons with cuts that fall are refused', !bad({formats: src.formats.replace('cuts=0.333|0.667', 'cuts=0.667|0.333')}).ok);
check('formats: a rule with an unknown op is refused', !bad({formats: src.formats.replace('op=gt;', 'op=eq;')}).ok);
const Fx = frame({A: [10, 20, 30, null], B: [40, 50, 60, 5]});
const xt = fmt => DV.render(Fx, {mark: 'crosstab', fmt}).html;
let h2 = xt([{type: 'bars'}]);
check('bars: one bar per leaf cell with a value (7), none on totals or the no-result cell', (h2.match(/class="dv-xbar/g) || []).length === 7);
check('bars: the largest cell has the full bar', /width:100%/.test(h2));
check('bars: drawn from zero (10 of 60 is a sixth, not the bottom of the range)', /width:16\.7%/.test(h2));
h2 = xt([{type: 'icons'}]);
check('icons: top third gets ▲, bottom third ▼', /▲<\/span>60/.test(h2) && /▼<\/span>5\b/.test(h2));
check('icons: a cell with no value gets no icon', !/dv-xicon[^<]*<\/span><span class="dv-xn"/.test(h2));
h2 = xt([{type: 'above', value: 35}]);
check('above 35: three cells shaded green and named in their tips', (h2.match(/background-color:#d6f2e3/g) || []).length === 3 && /highlighted: Highlight above a value 35/.test(h2));
h2 = xt([{type: 'below', value: 15}]);
check('below 15: the no-result cell is not treated as zero', (h2.match(/background-color:#fbe0dc/g) || []).length === 2);
const Fx2 = DV.frame({fields: {month: {name: 'Month', kind: 'dim', time: 'valid', order: months}, paid: {name: 'Paid', kind: 'measure', additive: true}, cost: {name: 'Cost', kind: 'measure', additive: true}},
  dims: ['month'], meas: ['paid', 'cost'], cells: [10, 20, 30, 40].map((v, i) => ({k: 'x' + i, kv: {month: months[i]}, v: {paid: v, cost: 100}}))});
h2 = DV.render(Fx2, {mark: 'crosstab', fmt: [{type: 'above', value: 35, m: 'paid'}]}).html;
check('a rule shades only its own measure', (h2.match(/background-color:#d6f2e3/g) || []).length === 1);
h2 = xt([{type: 'above', value: ''}]);
check('above with no number: nothing shaded', !/#d6f2e3/.test(h2));
check('formatCell: never a total', A.formatCell([{type: 'bars'}], 5, true, false, [0, 10]) === null);

console.log(`${n - failed.length}/${n} analytics checks pass`);
if (failed.length || !n) process.exit(1);
