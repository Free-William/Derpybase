#!/usr/bin/env node
/* The layer's answers against plain-Python answers (check.py -> expected.json), on the built pages' own rows and data.
 * Covers W01-W04 (Claude) and W13-W16 (Gemini C75 gap-hunt), row-authority checks, semantic refusals, and P62
 * cross-domain transfer on Cedar Valley healthcare claims + Open University weekly activity (zero domain code).
 *   node modules/workouts/test_layer.js
 */
'use strict';
var fs = require('fs'), path = require('path'), Layer = require('./kit/layer.js');
var HERE = __dirname, EXP = JSON.parse(fs.readFileSync(path.join(HERE, 'expected.json'), 'utf8'));
var pass = 0, fail = 0;
function ok(name, cond, info) { if (cond) pass++; else { fail++; console.log('FAIL', name, info === undefined ? '' : JSON.stringify(info)); } }
function near(a, b, tol) { return a != null && b != null && Math.abs(a - b) <= (tol || 0.01); }
function threw(fn) { try { fn(); return false; } catch (e) { return true; } }
function wk(id, family) {
  var html = fs.readFileSync(path.join(HERE, 'entries', family || 'claude', id, 'index.html'), 'utf8');
  return JSON.parse(/var WK = (.*?);\n<\/script>/s.exec(html)[1]);
}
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

/* T-W13: Pareto 80/20 concentration curve, crossing KPI, category partitioning, and negative refusal */
(function () {
  var W = wk('W13', 'gemini'), L = Layer(W), E = EXP.W13;
  function checkPareto(label, flt, tgt, exp) {
    L.set('target', tgt);
    var pts = L.cells('orders', ['product'], ['sales', 'cum_sales', 'cum_share', 'prod_rank', 'prod_pct', 'in_pareto'], flt);
    pts.sort(function (a, b) { return a.prod_rank - b.prod_rank; });
    var cc = L.at('orders', [], 'cross_count', flt).get(''), cs = L.at('orders', [], 'cross_share', flt).get('');
    var cross = pts[cc - 1];
    ok('T-W13-pareto ' + label + ' count/total', pts.length === exp.n_products && near(pts[pts.length - 1].cum_sales, exp.total_sales, 0.05), [pts.length, exp.n_products]);
    ok('T-W13-pareto ' + label + ' top1', pts[0].product === exp.top1_product && near(pts[0].sales, exp.top1_sales, 0.02), [pts[0].product, pts[0].sales]);
    ok('T-W13-cross ' + label, cc === exp.cross_count && near(cs, exp.cross_share, 1e-5) && cross.product === exp.cross_product && near(cross.cum_share, exp.cross_cum_share, 1e-5), [cc, exp.cross_count, cross && cross.product]);
    ok('T-W13-in_pareto ' + label, pts.filter(function (p) { return p.in_pareto === 1; }).length === exp.cross_count);
    ok('T-W13-rank_pct ' + label, near(pts[0].prod_pct, 1 / exp.n_products, 1e-6) && near(pts[pts.length - 1].prod_pct, 1, 1e-6));
  }
  checkPareto('all-80', [], 80, E.all_80);
  checkPareto('all-50', [], 50, E.all_50);
  checkPareto('all-90', [], 90, E.all_90);
  Object.keys(E.by_category_80).forEach(function (cat) {
    checkPareto('cat-' + cat, [{ field: 'category', in: [cat] }], 80, E.by_category_80[cat]);
  });
  /* Partitioned across category without filter (restarts automatically per category) */
  L.set('target', 80);
  var catCross = L.at('orders', ['category'], 'cross_count');
  Object.keys(E.by_category_80).forEach(function (cat) {
    ok('T-W13-partition ' + cat, catCross.get(cat) === E.by_category_80[cat].cross_count, [catCross.get(cat), E.by_category_80[cat].cross_count]);
  });
  /* Exact inclusive crossing boundary & deterministic tie-break on synthetic micro-table */
  var syn = Layer({
    tables: { t: { data: { item: ['B', 'A', 'C', 'D'], v: [50, 50, 10, 10] } } },
    rows: {
      fields: [{ table: 't', name: 'item', kind: 'dim' }, { table: 't', name: 'v', kind: 'num' }],
      measures: [
        { name: 's', agg: 'sum', of: 'v' },
        { name: 'sh', running: 'share', of: 's', across: 'item' },
        { name: 'rk', running: 'rank', of: 's', across: 'item' },
        { name: 'inp', running: 'in_pareto', of: 's', across: 'item', target: '80%' },
        { name: 'cc', running: 'cross_count', of: 's', across: 'item', target: '80%' },
        { name: 'inp_exact', running: 'in_pareto', of: 's', across: 'item', target: '50%' }
      ]
    }
  });
  ok('T-W13-tiebreak', syn.at('t', ['item'], 'rk').get('A') === 1 && syn.at('t', ['item'], 'rk').get('B') === 2);
  /* 50/120=0.4167 (<0.80), 100/120=0.8333 (>=0.80 -> stops after B -> cc=2); for 50%: prev(A)=0<0.5 (1), prev(B)=0.4167<0.5 (1), prev(C)=0.8333>=0.5 (0) */
  ok('T-W13-inclusive-cross', syn.at('t', [], 'cc').get('') === 2 && syn.at('t', ['item'], 'inp').get('B') === 1 && syn.at('t', ['item'], 'inp').get('C') === 0);
  /* Exact boundary: [50, 50] with target=50% -> first reaches 50% exactly, second has prev=0.50 NOT < 0.50 -> cc=1 */
  var exact = Layer({
    tables: { t: { data: { item: ['X', 'Y'], v: [50, 50] } } },
    rows: {
      fields: [{ table: 't', name: 'item', kind: 'dim' }, { table: 't', name: 'v', kind: 'num' }],
      measures: [{ name: 's', agg: 'sum', of: 'v' }, { name: 'cc', running: 'cross_count', of: 's', across: 'item', target: '50%' }]
    }
  });
  ok('T-W13-exact-threshold', exact.at('t', [], 'cc').get('') === 1);
  /* Negative value refusal */
  var neg = Layer({
    tables: { t: { data: { item: ['X', 'Y'], v: [100, -25] } } },
    rows: {
      fields: [{ table: 't', name: 'item', kind: 'dim' }, { table: 't', name: 'v', kind: 'num' }],
      measures: [{ name: 's', agg: 'sum', of: 'v' }, { name: 'sh', running: 'share', of: 's', across: 'item' }, { name: 'cc', running: 'cross_count', of: 's', across: 'item', target: '80%' }]
    }
  });
  ok('T-W13-refuses-negative-share', threw(function () { neg.at('t', ['item'], 'sh'); }));
  ok('T-W13-refuses-negative-cross', threw(function () { neg.at('t', [], 'cc'); }));
  /* Invalid target refusal */
  L.set('target', 120); ok('T-W13-refuses-target>100', threw(function () { L.at('orders', [], 'cross_count'); }));
  L.set('target', 0); ok('T-W13-refuses-target=0', threw(function () { L.at('orders', [], 'cross_count'); }));
})();

/* T-W14: Dynamic Top N + Pinned All Others, honest weighted ratio re-aggregation, filter-before-rank */
(function () {
  var L = Layer(wk('W14', 'gemini')), E = EXP.W14;
  function checkTopN(label, n, rankBy, pin, flt, exp) {
    L.set('n', n); L.set('rank_by', rankBy); L.set('pin', pin);
    var ord = L.order('orders', 'state_topn', 'w14', flt);
    ok('T-W14-pin ' + label, JSON.stringify(ord) === JSON.stringify(exp.order), [ord, exp.order]);
    var cells = L.cells('orders', ['state_topn'], ['sales', 'orders_n', 'avg_order', 'states_n', 'share'], flt);
    var shareSum = 0;
    cells.forEach(function (c) {
      shareSum += c.share;
      var eb = exp.buckets[c.state_topn];
      ok('T-W14-topn ' + label + ' ' + c.state_topn,
        eb && near(c.sales, eb.sales, 0.05) && c.orders_n === eb.orders_n && near(c.avg_order, eb.avg_order, 0.01) &&
        c.states_n === eb.states_n && c._bucket_count === eb.states_n && !!c._is_other === eb.is_other && near(c.share, eb.share, 1e-5),
        [c, eb]);
    });
    ok('T-W14-share-sum ' + label, near(shareSum, 1, 1e-6), shareSum);
    var meta = L.bucketMeta('orders', 'state_topn', flt);
    ok('T-W14-count ' + label, meta.otherCount === exp.other_count && meta.totalCount === exp.total_states);
  }
  checkTopN('top5-sales-all', 5, 'sales', 'last', [], E.top5_sales_all);
  /* Explicitly prove All Others ($1.10M) > #1 California ($457.7K) yet stays pinned last! */
  ok('T-W14-other-exceeds-top1-stays-last',
    E.top5_sales_all.buckets['All Others'].sales > E.top5_sales_all.buckets.California.sales &&
    E.top5_sales_all.order[E.top5_sales_all.order.length - 1] === 'All Others');
  checkTopN('top8-sales-all', 8, 'sales', 'last', [], E.top8_sales_all);
  checkTopN('top5-avg-all', 5, 'avg_order', 'last', [], E.top5_avg_all);
  checkTopN('top5-sales-2023', 5, 'sales', 'last', [{ field: 'year', in: [Date.UTC(2023, 0, 1)] }], E.top5_sales_2023);
  checkTopN('top5-pin-first', 5, 'sales', 'first', [], E.top5_sales_pin_first);
  /* Edge: N >= total states omits All Others cleanly */
  L.set('n', 60); L.set('rank_by', 'sales'); L.set('pin', 'last');
  var metaAll = L.bucketMeta('orders', 'state_topn');
  ok('T-W14-no-phantom-other', !metaAll.hasOther && L.order('orders', 'state_topn', 'w14').length === 49);
  /* Deterministic tie-break on equal scores: alphabetically earlier wins Top N */
  var tieTop = Layer({
    tables: { t: { data: { k: ['Beta', 'Alpha', 'Gamma'], v: [100, 100, 20] } } },
    rows: {
      fields: [{ table: 't', name: 'k', kind: 'dim' }, { table: 't', name: 'v', kind: 'num' },
               { table: 't', name: 'k_top', kind: 'topn', from: 'k', by: 's', keep: '1', other: 'Other', pin: 'last' }],
      measures: [{ name: 's', agg: 'sum', of: 'v' }],
      sort: [{ view: 'v', key: 's', dir: 'desc' }]
    }
  });
  ok('T-W14-tiebreak', JSON.stringify(tieTop.order('t', 'k_top', 'v')) === JSON.stringify(['Alpha', 'Other']));
  /* Refusals */
  L.set('n', 0); ok('T-W14-refuses-keep=0', threw(function () { L.order('orders', 'state_topn', 'w14'); }));
  L.set('n', 5); L.set('pin', 'middle'); ok('T-W14-refuses-bad-pin', threw(function () { L.order('orders', 'state_topn', 'w14'); }));
})();

/* T-W15: Gap-aware trailing rolling average with complete-window edge guard */
(function () {
  var L = Layer(wk('W15', 'gemini')), E = EXP.W15;
  L.set('span', 6); L.set('edge', 'full');
  var allC = L.cells('orders', ['month'], ['sales', 'rolling_avg', 'rolling_sum']);
  allC.sort(function (a, b) { return a.month - b.month; });
  ok('T-W15-months', allC.length === E.n_months);
  var badAll = [];
  allC.forEach(function (c) {
    var ex = E.all_roll6_full[String(c.month)];
    if (ex.avg === null ? c.rolling_avg !== null : !near(c.rolling_avg, ex.avg, 0.02)) badAll.push([c.month, c.rolling_avg, ex.avg]);
  });
  ok('T-W15-rolling all-6-full', badAll.length === 0, badAll.slice(0, 4));
  ok('T-W15-edge held-5', allC.slice(0, 5).every(function (c) { return c.rolling_avg === null; }) && allC[5].rolling_avg != null);

  function checkStates(span, edge, key) {
    L.set('span', span); L.set('edge', edge);
    var stC = L.cells('orders', ['state', 'month'], ['sales', 'rolling_avg', 'rolling_sum']);
    Object.keys(E.states).forEach(function (st) {
      var rows = stC.filter(function (c) { return c.state === st; }).sort(function (a, b) { return a.month - b.month; });
      if (span === 6 && edge === 'full') {
        ok('T-W15-gaps ' + st, rows.filter(function (r) { return r._filled_sales; }).length === E.states[st].gap_months);
      }
      var bad = [];
      rows.forEach(function (r) {
        var ex = E.states[st][key][String(r.month)];
        if (ex.avg === null ? r.rolling_avg !== null : (!near(r.rolling_avg, ex.avg, 0.02) || !near(r.rolling_sum, ex.sum, 0.05))) {
          bad.push([r.month, r.rolling_avg, ex.avg]);
        }
      });
      ok('T-W15-rolling ' + st + ' ' + key, bad.length === 0, bad.slice(0, 3));
    });
  }
  checkStates(6, 'full', 'roll6_full');
  checkStates(6, '1', 'roll6_partial');
  checkStates(3, 'full', 'roll3_full');

  /* Without fill=0, a missing period in the middle holds full windows null rather than stretching across the gap */
  var noFill = Layer({
    tables: { s: { data: { p: [1, 2, 4, 5], v: [10, 20, 40, 50] } } },
    rows: {
      fields: [{ table: 's', name: 'p', kind: 'num' }, { table: 's', name: 'v', kind: 'num' }],
      measures: [{ name: 'sv', agg: 'sum', of: 'v' }, { name: 'ma3', window: 'avg', of: 'sv', across: 'p', span: '3', min_periods: 'full' }]
    }
  });
  /* Notice with 4 observed points [1,2,4,5], domain has 4 points; when a second series has point 3, series A misses point 3 */
  var gapSeries = Layer({
    tables: { s: { data: { g: ['A', 'A', 'A', 'B', 'B', 'B', 'B'], p: [1, 2, 4, 1, 2, 3, 4], v: [10, 20, 40, 1, 2, 3, 4] } } },
    rows: {
      fields: [{ table: 's', name: 'g', kind: 'dim' }, { table: 's', name: 'p', kind: 'num' }, { table: 's', name: 'v', kind: 'num' }],
      measures: [{ name: 'sv', agg: 'sum', of: 'v' }, { name: 'ma3', window: 'avg', of: 'sv', across: 'p', span: '3', min_periods: 'full' }]
    }
  });
  ok('T-W15-edge gap-held-without-fill', gapSeries.at('s', ['g', 'p'], 'ma3').get('A' + gapSeries.SEP + '4') === null && near(gapSeries.at('s', ['g', 'p'], 'ma3').get('B' + gapSeries.SEP + '4'), 3, 1e-6));
  /* Refusals */
  L.set('span', 0); ok('T-W15-refuses-span=0', threw(function () { L.at('orders', ['month'], 'rolling_avg'); }));
  L.set('span', 3); L.set('edge', '5'); ok('T-W15-refuses-min_periods>span', threw(function () { L.at('orders', ['month'], 'rolling_avg'); }));
})();

/* T-W16: Entity-anchored cohort retention, age-0 base pinning, maturity boundary preventing future 0% cliffs */
(function () {
  var L = Layer(wk('W16', 'gemini')), E = EXP.W16;
  var cohorts = L.domain('orders', 'cohort_q').map(String);
  ok('T-W16-cohort list', JSON.stringify(cohorts) === JSON.stringify(E.cohorts), [cohorts, E.cohorts]);
  var mat = L.maturity('orders', 'age_q');
  Object.keys(E.maturity).forEach(function (cq) {
    ok('T-W16-maturity ' + cq, mat.get(cq) === E.maturity[cq], [mat.get(cq), E.maturity[cq]]);
  });
  var cells = L.cells('orders', ['cohort_q', 'age_q'], ['active_states', 'cohort_size', 'retention', 'sales']);
  ok('T-W16-maturity cell-count', cells.length === E.total_observable_cells, [cells.length, E.total_observable_cells]);
  ok('T-W16-maturity obs-zeros', cells.filter(function (c) { return c._filled_active_states; }).length === E.observed_zeros);
  var ages = L.domain('orders', 'age_q');
  ok('T-W16-maturity future-skipped', cohorts.length * ages.length - cells.length === E.future_skipped);
  var bad = [];
  cells.forEach(function (c) {
    var ex = E.cells[c.cohort_q + '|' + c.age_q];
    if (!ex || c.active_states !== ex.active || c.cohort_size !== ex.cohort_size || !near(c.retention, ex.retention, 1e-5) || !near(c.sales, ex.sales, 0.05) || !!c._filled_active_states !== ex.filled) {
      bad.push([c.cohort_q + '|' + c.age_q, c, ex]);
    }
  });
  ok('T-W16-cohort all-86-cells', bad.length === 0, bad.slice(0, 3));
  /* Honesty check: filtering out age_q=0 makes cohort_size null (never silently grabs age_q=1!) */
  var noZero = L.at('orders', ['cohort_q'], 'cohort_size', [{ field: 'age_q', lo: 1 }]);
  ok('T-W16-then-at-no-silent-shift', Array.from(noZero.values()).every(function (v) { return v === null; }));
})();

/* Row-authority checks (Fork B): mutating declarative rows flips answers immediately, proving rows drive the math */
(function () {
  var w13 = wk('W13', 'gemini');
  w13.rows.measures.filter(function (m) { return m.name === 'cross_count'; })[0].target = '50%';
  ok('T-row-auth-W13', Layer(w13).at('orders', [], 'cross_count').get('') !== EXP.W13.all_80.cross_count);

  var w14 = wk('W14', 'gemini');
  w14.rows.fields.filter(function (f) { return f.name === 'state_topn'; })[0].pin = 'first';
  var L14 = Layer(w14); L14.set('n', 5);
  ok('T-row-auth-W14', L14.order('orders', 'state_topn', 'w14')[0] === 'All Others');

  var w15 = wk('W15', 'gemini');
  w15.rows.measures.filter(function (m) { return m.name === 'rolling_avg'; })[0].min_periods = '1';
  ok('T-row-auth-W15', Layer(w15).cells('orders', ['month'], ['rolling_avg']).filter(function (c) { return c.rolling_avg === null; }).length === 0);

  var w16 = wk('W16', 'gemini');
  w16.rows.fields.filter(function (f) { return f.name === 'age_q'; })[0].fill_until = '';
  ok('T-row-auth-W16', Layer(w16).cells('orders', ['cohort_q', 'age_q'], ['active_states']).length === EXP.W16.total_observable_cells + EXP.W16.future_skipped);
})();

/* P62 Cross-domain transfer: Cedar Valley healthcare claims + Open University weekly cohorts (ZERO domain code) */
(function () {
  var cvPath = path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'suite', 'data', 'cv-claims.csv');
  var cvRows = csv(cvPath);
  var cvData = {
    service_month: cvRows.map(function (r) { return Date.UTC(+r.service_month.slice(0, 4), +r.service_month.slice(5, 7) - 1, 1); }),
    label: cvRows.map(function (r) { return r.label; }),
    allowed: cvRows.map(function (r) { return +r.allowed; }),
    paid: cvRows.map(function (r) { return +r.paid; })
  };
  var cvL = Layer({
    tables: { claims: { data: cvData } },
    rows: {
      controls: [{ id: 'n', kind: 'number', default: '5' }],
      fields: [
        { table: 'claims', name: 'service_month', kind: 'time', bin: 'month', fill: '0' },
        { table: 'claims', name: 'label', kind: 'dim' },
        { table: 'claims', name: 'label_topn', kind: 'topn', from: 'label', by: 'allowed', keep: '{n}', other: 'All Other Services', pin: 'last' },
        { table: 'claims', name: 'allowed', kind: 'num' },
        { table: 'claims', name: 'paid', kind: 'num' }
      ],
      measures: [
        { name: 'allowed', agg: 'sum', of: 'allowed' },
        { name: 'paid', agg: 'sum', of: 'paid' },
        { name: 'paid_rate', op: 'ratio', a: 'paid', b: 'allowed' },
        { name: 'labels_n', agg: 'countd', of: 'label' },
        { name: 'cross80', running: 'cross_count', of: 'allowed', across: 'label', target: '80%' },
        { name: 'roll3', window: 'avg', of: 'allowed', across: 'service_month', span: '3', min_periods: 'full' }
      ],
      sort: [{ view: 'cv', key: 'allowed', dir: 'desc' }]
    }
  });
  var byLab = {};
  cvRows.forEach(function (r) {
    if (!byLab[r.label]) byLab[r.label] = { a: 0, p: 0 };
    byLab[r.label].a += +r.allowed; byLab[r.label].p += +r.paid;
  });
  var ranked = Object.keys(byLab).map(function (k) { return [k, byLab[k].a, byLab[k].p]; }).sort(function (x, y) { return y[1] - x[1] || x[0].localeCompare(y[0]); });
  var totA = ranked.reduce(function (s, r) { return s + r[1]; }, 0);
  var cum = 0, expCross = 0;
  ranked.forEach(function (r) { if (cum / totA < 0.8) expCross++; cum += r[1]; });
  ok('P62-cv-pareto-80', cvL.at('claims', [], 'cross80').get('') === expCross, [cvL.at('claims', [], 'cross80').get(''), expCross]);
  var restA = ranked.slice(5).reduce(function (s, r) { return s + r[1]; }, 0);
  var restP = ranked.slice(5).reduce(function (s, r) { return s + r[2]; }, 0);
  var cvCells = cvL.cells('claims', ['label_topn'], ['allowed', 'paid_rate', 'labels_n']);
  var otherCell = cvCells.filter(function (c) { return c._is_other; })[0];
  ok('P62-cv-topn-weighted-ratio', otherCell && near(otherCell.allowed, restA, 0.05) && near(otherCell.paid_rate, restP / restA, 1e-6) && otherCell.labels_n === ranked.length - 5);
  ok('P62-cv-topn-pinned-last', cvL.order('claims', 'label_topn', 'cv')[cvCells.length - 1] === 'All Other Services');
  var cvRoll = cvL.cells('claims', ['service_month'], ['allowed', 'roll3']).sort(function (a, b) { return a.service_month - b.service_month; });
  ok('P62-cv-rolling-edge', cvRoll[0].roll3 === null && cvRoll[1].roll3 === null && near(cvRoll[2].roll3, (cvRoll[0].allowed + cvRoll[1].allowed + cvRoll[2].allowed) / 3, 0.02));

  /* Open University Learning Analytics weekly numeric cohort alignment (unit=number) */
  var ouPath = path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'suite', 'data', 'ou-weekly.csv');
  var ouRows = csv(ouPath).filter(function (r) { return +r.week >= 0 && +r.week <= 10; });
  var ouL = Layer({
    tables: {
      ou: {
        data: {
          wk: ouRows.map(function (r) { return +r.week; }),
          grp: ouRows.map(function (r) { return r.module + ':' + r.start_month + ':' + r.final_result; }),
          clicks: ouRows.map(function (r) { return +r.clicks; })
        }
      }
    },
    rows: {
      fields: [
        { table: 'ou', name: 'wk', kind: 'num' },
        { table: 'ou', name: 'grp', kind: 'dim' },
        { table: 'ou', name: 'first_wk', kind: 'anchor', from: 'wk', by: 'grp', anchor_op: 'min' },
        { table: 'ou', name: 'age_wk', kind: 'elapsed', start: 'first_wk', end: 'wk', unit: 'number', fill: '0', fill_until: 'observed' },
        { table: 'ou', name: 'clicks', kind: 'num' }
      ],
      measures: [
        { name: 'active', agg: 'countd', of: 'grp' },
        { name: 'base', of: 'active', then: 'at', across: 'age_wk', keep: '0' },
        { name: 'ret', op: 'ratio', a: 'active', b: 'base' }
      ]
    }
  });
  var ouCells = ouL.cells('ou', ['first_wk', 'age_wk'], ['active', 'base', 'ret']);
  ok('P62-ou-numeric-cohort', ouCells.length > 0 && ouCells.filter(function (c) { return c.age_wk === 0; }).every(function (c) { return c.ret === 1; }));
})();

/* Rows: every hack a Claude or C75 Gemini workout lists is answered by a fix row; fix rows name known hacks; bad rows are refused */
(function () {
  var hacks = {}; csv(path.join(HERE, 'rows/hacks.csv')).forEach(function (r) { hacks[r.id] = 1; });
  csv(path.join(HERE, 'rows/workouts.csv')).forEach(function (w) {
    var fp = path.join(HERE, 'entries', w.family === 'chatgpt' ? 'codex' : w.family, w.id, 'rows/fixes.csv');
    if (!fs.existsSync(fp)) return;
    var fx = csv(fp);
    w.tableau_hacks.split('|').forEach(function (hk) { ok('fix row for ' + w.id + ' ' + hk, fx.some(function (f) { return f.hack === hk && f.workout === w.id && f.studio_fix; })); });
    fx.forEach(function (f) { ok('known hack ' + f.hack, !!hacks[f.hack]); });
  });
  var W = wk('W01'), L = Layer(W);
  ok('refuses unknown measure', threw(function () { L.at('orders', ['state'], 'no_such'); }));
  W.rows.measures.push({ name: 'bad_where', agg: 'sum', of: 'sales', where: 'sales ~ 3' });
  ok('refuses a where it cannot read', threw(function () { Layer(W).at('orders', ['state'], 'bad_where'); }));
  ok('refuses unknown field', threw(function () { L.col('orders', 'nope'); }));
  /* Additional refusals for new row kinds */
  ok('refuses bad anchor_op', threw(function () {
    Layer({ tables: { t: { data: { a: [1], b: ['x'] } } }, rows: { fields: [{ table: 't', name: 'a', kind: 'num' }, { table: 't', name: 'b', kind: 'dim' }, { table: 't', name: 'c', kind: 'anchor', from: 'a', by: 'b', anchor_op: 'avg' }], measures: [] } }).col('t', 'c');
  }));
  ok('refuses bad elapsed unit', threw(function () {
    Layer({ tables: { t: { data: { a: [1], b: [2] } } }, rows: { fields: [{ table: 't', name: 'a', kind: 'num' }, { table: 't', name: 'b', kind: 'num' }, { table: 't', name: 'c', kind: 'elapsed', start: 'a', end: 'b', unit: 'century' }], measures: [] } }).col('t', 'c');
  }));
  ok('refuses bad running op', threw(function () {
    Layer({ tables: { t: { data: { a: ['x'], v: [1] } } }, rows: { fields: [{ table: 't', name: 'a', kind: 'dim' }, { table: 't', name: 'v', kind: 'num' }], measures: [{ name: 's', agg: 'sum', of: 'v' }, { name: 'r', running: 'median', of: 's', across: 'a' }] } }).at('t', ['a'], 'r');
  }));
  ok('refuses bad window op', threw(function () {
    Layer({ tables: { t: { data: { a: [1], v: [1] } } }, rows: { fields: [{ table: 't', name: 'a', kind: 'num' }, { table: 't', name: 'v', kind: 'num' }], measures: [{ name: 's', agg: 'sum', of: 'v' }, { name: 'w', window: 'median', of: 's', across: 'a', span: '2' }] } }).at('t', ['a'], 'w');
  }));
})();

console.log(pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
