#!/usr/bin/env node
/* The layer's answers against plain-Python answers (check.py -> expected.json), on the built pages' own rows and data.
 * Also: every hack a Claude workout lists has a fix row; every fix row names a known hack; bad rows are refused.
 *   node modules/workouts/test_layer.js
 */
'use strict';
var fs = require('fs'), path = require('path'), Layer = require('./kit/layer.js');
var HERE = __dirname, EXP = JSON.parse(fs.readFileSync(path.join(HERE, 'expected.json'), 'utf8'));
var pass = 0, fail = 0;
function ok(name, cond, info) { if (cond) pass++; else { fail++; console.log('FAIL', name, info === undefined ? '' : JSON.stringify(info)); } }
function near(a, b, tol) { return Math.abs(a - b) <= (tol || 0.01); }
function wk(id) { var html = fs.readFileSync(path.join(HERE, 'entries/claude', id, 'index.html'), 'utf8'); return JSON.parse(/var WK = (.*?);\n<\/script>/s.exec(html)[1]); }
function csv(p) {
  var t = fs.readFileSync(p, 'utf8').replace(/\r/g, ''), rows = [], row = [], f = '', q = false;
  for (var i = 0; i < t.length; i++) { var c = t[i]; if (q) { if (c === '"' && t[i + 1] === '"') { f += '"'; i++; } else if (c === '"') q = false; else f += c; } else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; } else f += c; }
  if (f || row.length) { row.push(f); rows.push(row); }
  var head = rows.shift(); return rows.filter(function (r) { return r.length > 1; }).map(function (r) { var o = {}; head.forEach(function (h, i) { o[h] = r[i]; }); return o; });
}

/* T-W01: threshold (measure of a measure), sort keys, fill */
(function () {
  var L = Layer(wk('W01')), E = EXP.W01, thr = L.at('orders', ['state'], 'threshold'), u = L.at('orders', ['state'], 'urgent'), c = L.at('orders', ['state'], 'above_count');
  Object.keys(E.states).forEach(function (s) {
    ok('T-W01-threshold ' + s, near(thr.get(s), E.states[s].threshold, 0.02), [thr.get(s), E.states[s].threshold]);
    ok('T-W01-urgent ' + s, u.get(s) === E.states[s].urgent && c.get(s) === E.states[s].above_count, [s, u.get(s), c.get(s), E.states[s]]);
  });
  ok('T-W01-sort', JSON.stringify(L.order('orders', 'state', 'w01')) === JSON.stringify(E.order));
  var cells = L.cells('orders', ['state', 'quarter'], ['sales_mod', 'threshold']);
  ok('T-W01-fill count', cells.filter(function (x) { return x._filled_sales_mod; }).length === E.filled, E.filled);
  ok('T-W01-fill keeps threshold', cells.every(function (x) { return x.threshold > 0; }));
  ok('T-W01-fill zero', cells.filter(function (x) { return x._filled_sales_mod; }).every(function (x) { return x.sales_mod === 0; }));
})();

/* T-W02: one visit counts in every slot it overlaps */
(function () {
  var L = Layer(wk('W02')), E = EXP.W02;
  L.set('quarter', E.quarter);
  var w = L.at('visits', ['slot'], 'waiting'), bad = [];
  Object.keys(E.by_slot_minutes).forEach(function (m) { if (w.get(String(+m * 60000)) !== E.by_slot_minutes[m]) bad.push([m, w.get(String(+m * 60000)), E.by_slot_minutes[m]]); });
  ok('T-W02-slots', bad.length === 0, bad.slice(0, 5));
  ok('T-W02-busiest', L.at('visits', [], 'busiest').get('') === E.busiest);
  ok('T-W02-48 slots', L.domain('visits', 'slot').length === 48);
})();

/* T-W03: nearest pump and distance as field kinds */
(function () {
  var L = Layer(wk('W03')), E = EXP.W03, n = L.at('deaths', ['nearest_pump'], 'deaths_n'), a = L.at('deaths', ['nearest_pump'], 'avg_dist');
  Object.keys(E.deaths_nearest).forEach(function (p) { ok('T-W03-nearest ' + p, n.get(p) === E.deaths_nearest[p] && near(a.get(p), E.avg_dist[p], 0.05), [p, n.get(p), a.get(p)]); });
  ok('T-W03-avg', near(L.at('deaths', [], 'avg_dist').get(''), E.avg_all, 0.05));
  L.set('buffer', 100); ok('T-W03-buffer', L.at('deaths', [], 'in_buffer').get('') === E.within_100);
})();

/* T-W04: top N inside each group, and the sort that the control picks */
(function () {
  var L = Layer(wk('W04')), E = EXP.W04;
  L.set('n', 5);
  var t = L.at('orders', ['sub_category'], 'topn_sales'), s = L.at('orders', ['sub_category'], 'topn_share');
  Object.keys(E.subs).forEach(function (k) { ok('T-W04-topn ' + k, near(t.get(k), E.subs[k].top5, 0.05) && near(s.get(k), E.subs[k].share5, 1e-5), [k, t.get(k), E.subs[k]]); });
  L.set('sort', 'share'); ok('T-W04-sort share', JSON.stringify(L.order('orders', 'sub_category', 'w04')) === JSON.stringify(E.order_share));
  L.set('sort', 'total'); var o = L.order('orders', 'sub_category', 'w04'), sv = L.at('orders', ['sub_category'], 'sales');
  ok('T-W04-sort total', o.every(function (k, i) { return !i || sv.get(o[i - 1]) >= sv.get(k); }));
  L.set('n', 1); ok('T-W04-n follows control', L.at('orders', ['sub_category'], 'topn_sales').get('Chairs') < t.get('Chairs'));
})();

/* Rows: every hack a Claude workout lists is answered by a fix row; fix rows name known hacks; known-bad rows are refused */
(function () {
  var hacks = {}; csv(path.join(HERE, 'rows/hacks.csv')).forEach(function (r) { hacks[r.id] = 1; });
  csv(path.join(HERE, 'rows/workouts.csv')).filter(function (w) { return w.family === 'claude'; }).forEach(function (w) {
    var fx = csv(path.join(HERE, 'entries/claude', w.id, 'rows/fixes.csv'));
    w.tableau_hacks.split('|').forEach(function (hk) { ok('fix row for ' + w.id + ' ' + hk, fx.some(function (f) { return f.hack === hk && f.workout === w.id && f.studio_fix; })); });
    fx.forEach(function (f) { ok('known hack ' + f.hack, !!hacks[f.hack]); });
  });
  var W = wk('W01'), L = Layer(W);
  var threw = function (fn) { try { fn(); return false; } catch (e) { return true; } };
  ok('refuses unknown measure', threw(function () { L.at('orders', ['state'], 'no_such'); }));
  W.rows.measures.push({ name: 'bad_where', agg: 'sum', of: 'sales', where: 'sales ~ 3' });
  ok('refuses a where it cannot read', threw(function () { Layer(W).at('orders', ['state'], 'bad_where'); }));
  ok('refuses unknown field', threw(function () { L.col('orders', 'nope'); }));
})();

console.log(pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
