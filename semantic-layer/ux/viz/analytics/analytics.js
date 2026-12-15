// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The analytics pane, as rows: trend lines, forecast, anomalies and clusters (Tableau's and Power BI's analytics
// panes set the bar). What each one is called, which views take it, how many complete periods it needs, its
// parameters, what each tool calls it, whether each tool draws it natively, and every sentence it says (tips and
// refusals) are rows in analytics/rows. What stays code is the arithmetic: least squares, Holt's smoothing and its
// prediction band, robust deviations and k-means with a silhouette.
//
// The engine's habits carry over: only complete periods with a value are fitted (incomplete periods and cells with
// no eligible result are left out and said to be), a forecast is drawn dashed beside the data and never added into
// a total, and every refusal says why in words.
//
// Runs in node (module.exports, reads the CSVs) and in the browser after viz.js (reads window.DV_ANALYTICS_ROWS,
// which Studio's build writes from the CSVs).
(function (root) {
  'use strict';
  const DV = root.DViz || (typeof module !== 'undefined' && typeof require === 'function' ? require(process.env.VIZ_JS || require('path').join(__dirname, '..', 'viz.js')) : null);
  if (!DV) throw new Error('analytics.js needs viz.js loaded first');
  const A = {methods: {}, words: {}, order: []};

  // ------------------------------------------------------------------ rows
  A.csv = function (text) {
    const out = []; let row = [], f = '', q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) { if (ch === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += ch; continue; }
      if (ch === '"') q = true; else if (ch === ',') { row.push(f); f = ''; } else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(f); f = ''; if (row.some(x => x !== '')) out.push(row); row = []; } else f += ch;
    }
    if (f !== '' || row.length) { row.push(f); if (row.some(x => x !== '')) out.push(row); }
    const head = out.shift() || [];
    return out.map(r => Object.fromEntries(head.map((h, i) => [h, r[i] == null ? '' : r[i]])));
  };
  const KINDS = ['trend', 'forecast', 'anomaly', 'cluster'];
  const METHODS = {ols: 'trend', ols_log_y: 'trend', ols_log_x: 'trend', ols_log_xy: 'trend', holt: 'forecast', mad_residual: 'anomaly', kmeans: 'cluster'};
  const SUPPORT = ['native', 'extension', 'drawn'];
  A.install = function (src) {
    const errors = [], methods = {}, words = {}, order = [];
    A.csv(src.words).forEach(r => { words[r.key] = r.text; });
    A.csv(src.methods).forEach(r => {
      const id = r.id;
      if (!/^[a-z][a-z0-9_]*$/.test(id || '')) return errors.push(`methods: bad id ${JSON.stringify(id)}`);
      if (!KINDS.includes(r.kind)) return errors.push(`${id}: unknown kind ${r.kind}`);
      if (METHODS[r.method] !== r.kind) return errors.push(`${id}: method ${r.method} is not a ${r.kind} method`);
      if (!SUPPORT.includes(r.native_tableau) || !SUPPORT.includes(r.native_powerbi)) return errors.push(`${id}: native_tableau and native_powerbi are native, extension or drawn`);
      const n = parseInt(r.min_points, 10); if (!(n >= 2)) return errors.push(`${id}: min_points must be 2 or more`);
      const params = {};
      for (const kv of (r.params || '').split(';').filter(Boolean)) { const [k, v] = kv.split('='); if (!k || v == null) { errors.push(`${id}: params are key=value;key=value`); return; } params[k.trim()] = isFinite(+v) ? +v : v.trim(); }
      if (r.kind === 'trend' && ![1, 2].includes(params.degree)) return errors.push(`${id}: a trend's degree is 1 or 2`);
      if (r.kind === 'forecast' && !(params.horizon >= 1 && params.level > 0 && params.level < 1 && params.step > 0 && params.step < 1)) return errors.push(`${id}: a forecast needs horizon, a level between 0 and 1, and a step`);
      if (r.kind === 'anomaly' && !(params.k > 0)) return errors.push(`${id}: anomalies need k above zero`);
      if (r.kind === 'cluster' && !(params.kmax >= 2 && (params.k === 'auto' || params.k >= 2))) return errors.push(`${id}: clusters need k (auto or 2 or more) and kmax`);
      methods[id] = Object.assign({}, r, {min: n, params, views: (r.views || '').split('|').filter(Boolean)}); order.push(id);
    });
    const formats = {}, forder = [];
    if (src.formats) A.csv(src.formats).forEach(r => {
      const id = r.id; if (!/^[a-z][a-z0-9_]*$/.test(id || '')) return errors.push(`formats: bad id ${JSON.stringify(id)}`);
      if (!['bar', 'icon', 'rule'].includes(r.kind)) return errors.push(`${id}: a format's kind is bar, icon or rule`);
      if (!SUPPORT.includes(r.native_tableau) || !SUPPORT.includes(r.native_powerbi)) return errors.push(`${id}: native_tableau and native_powerbi are native, extension or drawn`);
      const params = {}; (r.params || '').split(';').filter(Boolean).forEach(kv => { const [k, v] = kv.split('='); params[k.trim()] = (v || '').includes('|') ? v.split('|') : v; });
      if (r.kind === 'icon') { const cuts = (params.cuts || []).map(Number), ic = params.icons || []; if (!(cuts.length >= 1 && ic.length === cuts.length + 1 && cuts.every((c, i) => c > 0 && c < 1 && (!i || c > cuts[i - 1])))) return errors.push(`${id}: icons need rising cuts between 0 and 1 and one more icon than cuts`); params.cuts = cuts; }
      if (r.kind === 'rule' && !['gt', 'lt'].includes(params.op)) return errors.push(`${id}: a rule's op is gt or lt`);
      formats[id] = Object.assign({}, r, {params}); forder.push(id);
    });
    ['few', 'not_view', 'no_order', 'no_time', 'nonpositive', 'rank', 'names', 'flat', 'trend_tip', 'forecast_tip', 'anomaly_tip', 'cluster_tip', 'cluster_legend'].forEach(k => { if (!words[k]) errors.push(`words: ${k} is missing`); });
    if (errors.length) return {ok: false, errors};
    A.methods = methods; A.words = words; A.order = order;
    A.formats = formats; A.forder = forder;
    forder.forEach(id => { const m = formats[id]; DV.NATIVE.feature['fmt_' + id] = {tableau: m.native_tableau, powerbi: m.native_powerbi, needs: ['rows'], note: {tableau: m.tableau, powerbi: m.powerbi}};
      if (DV.NATIVE_LABELS) DV.NATIVE_LABELS['fmt_' + id] = m.label; });
    // each method is a feature the target setting knows (DV.NATIVE), so a native mode refuses what its tool can't draw
    DV.NATIVE.feature = DV.NATIVE.feature || {};
    order.forEach(id => { const m = methods[id]; DV.NATIVE.feature['ana_' + id] = {tableau: m.native_tableau, powerbi: m.native_powerbi, needs: ['rows'], note: {tableau: m.tableau, powerbi: m.powerbi}};
      if (DV.NATIVE_LABELS) DV.NATIVE_LABELS['ana_' + id] = m.label; });
    return {ok: true, errors: []};
  };
  A.say = function (key, o = {}) { return (A.words[key] || key).replace(/\{(\w+)\}/g, (_, k) => o[k] == null ? '' : String(o[k])); };
  A.for = function (view) { return A.order.map(id => A.methods[id]).filter(m => m.views.includes(view)); };

  // ------------------------------------------------------------------ arithmetic
  // least squares by normal equations (degree 1 or 2), on xs and ys
  function ols(xs, ys, deg) {
    const n = xs.length, k = deg + 1, X = xs.map(x => Array.from({length: k}, (_, j) => Math.pow(x, j)));
    const XtX = Array.from({length: k}, (_, a) => Array.from({length: k}, (_, b) => X.reduce((s, r) => s + r[a] * r[b], 0)));
    const Xty = Array.from({length: k}, (_, a) => X.reduce((s, r, i) => s + r[a] * ys[i], 0));
    const beta = solve(XtX, Xty); if (!beta) return null;
    const fit = x => beta.reduce((s, b, j) => s + b * Math.pow(x, j), 0);
    const my = ys.reduce((a, b) => a + b, 0) / n, sst = ys.reduce((s, y) => s + (y - my) ** 2, 0), sse = ys.reduce((s, y, i) => s + (y - fit(xs[i])) ** 2, 0);
    let p = null;
    if (deg === 1 && n > 2) { const mx = xs.reduce((a, b) => a + b, 0) / n, sxx = xs.reduce((s, x) => s + (x - mx) ** 2, 0), se = Math.sqrt(sse / (n - 2) / sxx);
      p = se > 0 ? 2 * (1 - tCdf(Math.abs(beta[1] / se), n - 2)) : 0; }
    return {beta, fit, r2: sst > 0 ? 1 - sse / sst : 1, p, sse, n};
  }
  function solve(M, v) { // Gaussian elimination with partial pivoting
    const n = v.length, a = M.map((r, i) => r.concat([v[i]]));
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(a[r][c]) > Math.abs(a[p][c])) p = r;
      if (Math.abs(a[p][c]) < 1e-12) return null; [a[c], a[p]] = [a[p], a[c]];
      for (let r = 0; r < n; r++) if (r !== c) { const f = a[r][c] / a[c][c]; for (let j = c; j <= n; j++) a[r][j] -= f * a[c][j]; } }
    return a.map((r, i) => r[n] / r[i]);
  }
  // Student's t CDF through the regularized incomplete beta function (Numerical Recipes' continued fraction)
  function lgamma(x) { const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    let y = x, t = x + 5.5; t -= (x + .5) * Math.log(t); let s = 1.000000000190015; for (const c of g) s += c / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
  function betacf(a, b, x) { let qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap; if (Math.abs(d) < 1e-30) d = 1e-30; d = 1 / d; let h = d;
    for (let m = 1; m <= 200; m++) { const m2 = 2 * m; let aa = m * (b - m) * x / ((qam + m2) * (a + m2)); d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)); d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d; const del = d * c; h *= del; if (Math.abs(del - 1) < 3e-12) break; }
    return h; }
  function ibeta(a, b, x) { if (x <= 0) return 0; if (x >= 1) return 1; const bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x));
    return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b; }
  function tCdf(t, df) { const x = df / (df + t * t), p = .5 * ibeta(df / 2, .5, x); return t >= 0 ? 1 - p : p; }
  function zOf(level) { // inverse normal (Acklam), for the band's width
    const p = 1 - (1 - level) / 2, a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239],
      b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572], c = [-7.784894002430293e-3, -.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783], d = [7.784695709041462e-3, .3224671290700398, 2.445134137142996, 3.754408661907416];
    if (p > .97575) { const q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    const q = p - .5, r = q * q; return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
  // Holt's linear exponential smoothing; alpha and beta by grid search on one-step-ahead squared error
  function holt(ys, step) {
    let best = null;
    for (let al = step; al < 1 - 1e-9; al += step) for (let be = step; be < 1 - 1e-9; be += step) {
      let l = ys[0], b = ys[1] - ys[0], sse = 0;
      for (let t = 1; t < ys.length; t++) { const f = l + b, e = ys[t] - f; sse += e * e; const l2 = al * ys[t] + (1 - al) * (l + b); b = be * (l2 - l) + (1 - be) * b; l = l2; }
      if (!best || sse < best.sse - 1e-12) best = {alpha: +al.toFixed(4), beta: +be.toFixed(4), sse, l, b};
    }
    best.sigma = Math.sqrt(best.sse / Math.max(1, ys.length - 3));
    return best;
  }
  A.holt = holt; A.ols = ols; A.tCdf = tCdf; A.zOf = zOf;
  const median = a => { const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  // the period after a value, for the forecast's axis: 2024-03 -> 2024-04, 2024 -> 2025, 2024-Q4 -> 2025-Q1, 7 -> 8
  A.nextName = function (v) {
    const s = String(v); let m;
    if ((m = /^(\d{4})-(\d{2})$/.exec(s))) { let y = +m[1], mo = +m[2] + 1; if (mo > 12) { mo = 1; y++; } return `${y}-${String(mo).padStart(2, '0')}`; }
    if ((m = /^(\d{4})-Q([1-4])$/.exec(s))) { let y = +m[1], q = +m[2] + 1; if (q > 4) { q = 1; y++; } return `${y}-Q${q}`; }
    if ((m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s))) { const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + 1)); return d.toISOString().slice(0, 10); }
    if (/^-?\d+$/.test(s)) return String(+s + 1);
    return null;
  };

  // ------------------------------------------------------------------ overlays for a cartesian panel
  // p: {F, view, xd, xs, xkeys, series, valueAt(i, s) -> {v, ok, inc} , stacked, m}; returns {overlays, notes, extra}
  A.overlays = function (specs, p) {
    const H = DV._h, out = {overlays: [], notes: [], extra: 0, futures: []};
    const label = H.nameOf(p.F, p.xd);
    specs.forEach(sp => {
      const M = A.methods[sp.type]; if (!M || M.kind === 'cluster') return;
      const say = (k, o = {}) => out.notes.push(A.say(k, Object.assign({label: M.label}, o)));
      if (!M.views.includes(p.view)) return say('not_view', {views: M.views.join(', ')});
      if (H.fld(p.F, p.m).rank) return say('rank');
      if (p.nested) return say('no_order', {x: label});
      if (M.x_needs === 'time' && !H.isTime(p.F, p.xd)) return say('no_time', {x: label});
      if (M.x_needs && !H.isTime(p.F, p.xd) && !H.fld(p.F, p.xd).order) return say('no_order', {x: label});
      const groups = p.stacked ? [null] : p.series;
      groups.forEach((s, j) => {
        const pts = [];
        p.xkeys.forEach((xk, i) => { const c = p.stacked ? p.totalAt(i) : p.valueAt(i, s); if (c && c.ok && !c.inc) pts.push({i, v: c.v}); });
        if (pts.length < M.min) return say('few', {n: M.min, have: pts.length});
        const ys = pts.map(q => q.v);
        if (Math.max(...ys) - Math.min(...ys) < 1e-12) return say('flat');
        const name = s == null ? '' : ' · ' + p.lab(s);
        if (M.kind === 'trend') {
          let xs = pts.map(q => q.i + 1), yt = ys, back = y => y;
          if (M.method === 'ols_log_y' || M.method === 'ols_log_xy') { const bad = pts.find(q => !(q.v > 0)); if (bad) return say('nonpositive', {x_at: p.lab0(p.xkeys[bad.i]), value: H.fmtOf(p.F, p.m, bad.v)}); yt = ys.map(Math.log); back = Math.exp; }
          if (M.method === 'ols_log_x' || M.method === 'ols_log_xy') xs = xs.map(Math.log);
          const f = ols(xs, yt, M.params.degree); if (!f) return say('flat');
          const xf = i => M.method === 'ols_log_x' || M.method === 'ols_log_xy' ? Math.log(i + 1) : i + 1;
          const path = []; for (let i = pts[0].i; i <= pts[pts.length - 1].i; i += .25) path.push({i, v: back(f.fit(xf(i)))});
          path.push({i: pts[pts.length - 1].i, v: back(f.fit(xf(pts[pts.length - 1].i)))});
          const b = f.beta.map(x => +x.toPrecision(3));
          const formula = M.method === 'ols' && M.params.degree === 1 ? `value = ${b[1]} × period + ${b[0]}` : M.method === 'ols' ? `value = ${b[2]} × period² + ${b[1]} × period + ${b[0]}`
            : M.method === 'ols_log_y' ? `value = e^(${b[1]} × period + ${b[0]})` : M.method === 'ols_log_xy' ? `value = ${+Math.exp(f.beta[0]).toPrecision(3)} × period^${b[1]}` : `value = ${b[1]} × ln(period) + ${b[0]}`;
          const pv = f.p == null ? 'p-value not computed for a curve' : f.p < .0001 ? 'p < 0.0001' : `p = ${f.p.toFixed(4)}`;
          out.overlays.push({kind: 'trend', id: M.id, series: s, j, path, r2: f.r2, p: f.p, beta: f.beta, label: M.label + name,
            tip: A.say('trend_tip', {label: M.label + name, formula, r2: f.r2.toFixed(3), pv, n: pts.length})});
        } else if (M.kind === 'forecast') {
          // a gap inside the fitted run is refused: Holt reads equally spaced periods
          const run = pts.slice(); for (let q = 1; q < run.length; q++) if (run[q].i !== run[q - 1].i + 1) return say('few', {n: M.min, have: `${run.length} with gaps`});
          const h = holt(ys, M.params.step), z = zOf(M.params.level), last = run[run.length - 1].i;
          const names = []; let nm = JSON.parse(p.xkeys[last]).slice(-1)[0];
          // forecast from the last complete period: incomplete periods after it are drawn as data, and the forecast covers them too
          const after = p.xkeys.length - 1 - last, hor = Math.max(M.params.horizon, after + 1);
          for (let k = 1; k <= hor; k++) { nm = k <= after ? JSON.parse(p.xkeys[last + k]).slice(-1)[0] : A.nextName(nm); if (nm == null) return say('names', {last: p.lab0(p.xkeys[p.xkeys.length - 1])}); names.push(nm); }
          const path = [{i: last, v: ys[ys.length - 1]}], band = [{i: last, lo: ys[ys.length - 1], hi: ys[ys.length - 1]}];
          for (let k = 1; k <= hor; k++) {
            let vsum = 1; for (let jj = 1; jj < k; jj++) vsum += (h.alpha * (1 + jj * h.beta)) ** 2;
            const v = h.l + k * h.b, w = z * h.sigma * Math.sqrt(vsum);
            path.push({i: last + k, v, name: names[k - 1]}); band.push({i: last + k, lo: v - w, hi: v + w});
          }
          out.extra = Math.max(out.extra, hor - after);
          out.futures = names.slice(after);
          out.overlays.push({kind: 'forecast', id: M.id, series: s, j, path, band, alpha: h.alpha, beta: h.beta, label: M.label + name,
            tips: path.slice(1).map((q, k) => A.say('forecast_tip', {x: q.name, value: H.fmtOf(p.F, p.m, q.v), lo: H.fmtOf(p.F, p.m, band[k + 1].lo), hi: H.fmtOf(p.F, p.m, band[k + 1].hi), alpha: h.alpha, beta: h.beta}))});
        } else if (M.kind === 'anomaly') {
          const f = ols(pts.map(q => q.i + 1), ys, 1); if (!f) return say('flat');
          const res = pts.map(q => q.v - f.fit(q.i + 1)), med = median(res), mad = median(res.map(r => Math.abs(r - med))) * 1.4826;
          if (!(mad > 0)) return;
          const at = []; pts.forEach((q, k) => { const dev = (res[k] - med) / mad; if (Math.abs(dev) > M.params.k) at.push({i: q.i, v: q.v, dev,
            tip: A.say('anomaly_tip', {value: H.fmtOf(p.F, p.m, q.v), dev: Math.abs(dev).toFixed(1), side: dev > 0 ? 'above' : 'below'})}); });
          out.overlays.push({kind: 'anomaly', id: M.id, series: s, j, at, label: M.label + name});
        }
      });
    });
    return out;
  };

  // ------------------------------------------------------------------ conditional formatting for the crosstab
  // rules: [{type: format id, value?, m?}] (a rule names its measure, in storage units); range: [lo, hi] of the measure's leaf cells. Returns {bg, fg, pre, bar} for one
  // cell, or null. A cell with no value, and any total, is never formatted (a total is a different kind of number).
  A.formatCell = function (rules, v, ok, leaf, range, m) {
    if (!ok || !leaf || !rules || !rules.length) return null;
    const o = {};
    rules.forEach(r => { const f = A.formats[r.type]; if (!f) return; const [lo, hi] = range, span = hi - lo;
      if (f.kind === 'bar') { const top = Math.max(Math.abs(lo), Math.abs(hi)) || 1; o.bar = {w: Math.min(1, Math.abs(v) / top), neg: v < 0, colour: f.params.colour}; }
      if (f.kind === 'icon') { const p = span > 0 ? (v - lo) / span : .5; let k = 0; while (k < f.params.cuts.length && p >= f.params.cuts[k]) k++; o.pre = f.params.icons[k]; o.icon = (f.params.names || [])[k] || ''; }
      if (f.kind === 'rule' && (r.m == null || r.m === m) && r.value != null && r.value !== '' && isFinite(+r.value) && (f.params.op === 'gt' ? v > +r.value : v < +r.value)) { o.bg = f.params.colour; o.fg = f.params.text; o.rule = f.label + ' ' + r.value; } });
    return Object.keys(o).length ? o : null;
  };

  // ------------------------------------------------------------------ clusters on a scatter
  function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  function kmeans(P, k, rand, iters = 100) {
    const C = [P[Math.floor(rand() * P.length)].slice()];
    while (C.length < k) { const d2 = P.map(p => Math.min(...C.map(c => (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2))), tot = d2.reduce((a, b) => a + b, 0);
      let r = rand() * tot, i = 0; while (i < P.length - 1 && (r -= d2[i]) > 0) i++; C.push(P[i].slice()); }
    let lab = new Array(P.length).fill(0);
    for (let it = 0; it < iters; it++) {
      const nl = P.map(p => { let b = 0, bd = Infinity; C.forEach((c, j) => { const d = (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2; if (d < bd - 1e-15) { bd = d; b = j; } }); return b; });
      const moved = nl.some((l, i) => l !== lab[i]); lab = nl;
      C.forEach((c, j) => { const mem = P.filter((_, i) => lab[i] === j); if (mem.length) { c[0] = mem.reduce((s, p) => s + p[0], 0) / mem.length; c[1] = mem.reduce((s, p) => s + p[1], 0) / mem.length; } });
      if (!moved && it) break;
    }
    const wss = P.reduce((s, p, i) => s + (p[0] - C[lab[i]][0]) ** 2 + (p[1] - C[lab[i]][1]) ** 2, 0);
    return {lab, C, wss};
  }
  function silhouette(P, lab, k) {
    if (k < 2) return 0; let tot = 0;
    P.forEach((p, i) => { const d = j => { const mem = P.filter((_, q) => lab[q] === j && q !== i); return mem.length ? mem.reduce((s, o) => s + Math.hypot(p[0] - o[0], p[1] - o[1]), 0) / mem.length : 0; };
      const a = d(lab[i]); let b = Infinity; for (let j = 0; j < k; j++) if (j !== lab[i] && P.some((_, q) => lab[q] === j)) b = Math.min(b, d(j));
      const own = P.filter((_, q) => lab[q] === lab[i]).length; tot += own <= 1 || !isFinite(b) ? 0 : (b - a) / Math.max(a, b); });
    return tot / P.length;
  }
  // cells: the plotted cells; mx, my: the two measures. Returns {refused} or {k, sil, of: Map(cell.k -> cluster), centres, legend}
  A.cluster = function (F, cells, mx, my, want) {
    const M = A.order.map(id => A.methods[id]).find(m => m.kind === 'cluster'); if (!M) return {refused: 'No cluster rows are installed.'};
    const H = DV._h, ok = cells.filter(c => DV.hasVal(c.st[mx]) && DV.hasVal(c.st[my]));
    if (ok.length < M.min) return {refused: A.say('few', {label: M.label, n: M.min, have: ok.length})};
    const sd = a => { const m = a.reduce((x, y) => x + y, 0) / a.length; return {m, s: Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length) || 1}; };
    const zx = sd(ok.map(c => c.v[mx])), zy = sd(ok.map(c => c.v[my]));
    const P = ok.map(c => [(c.v[mx] - zx.m) / zx.s, (c.v[my] - zy.m) / zy.s]);
    const ks = want && +want >= 2 ? [+want] : M.params.k === 'auto' ? Array.from({length: Math.min(M.params.kmax, ok.length - 1) - 1}, (_, i) => i + 2) : [M.params.k];
    let best = null;
    ks.forEach(k => { const rand = rng(M.params.seed * 1000 + k); let b = null;
      for (let r = 0; r < (M.params.restarts || 1); r++) { const res = kmeans(P, k, rand); if (!b || res.wss < b.wss - 1e-12) b = res; }
      const sil = silhouette(P, b.lab, k); if (!best || sil > best.sil + 1e-9) best = Object.assign(b, {k, sil}); });
    // order clusters by centre (lowest x first) so the same rows always give the same names
    const ord = best.C.map((c, j) => j).sort((a, b) => best.C[a][0] - best.C[b][0] || best.C[a][1] - best.C[b][1]), rank = new Map(ord.map((j, r) => [j, r]));
    const of = new Map(ok.map((c, i) => [c.k, rank.get(best.lab[i])]));
    const centres = ord.map(j => ({x: best.C[j][0] * zx.s + zx.m, y: best.C[j][1] * zy.s + zy.m}));
    return {k: best.k, sil: best.sil, of, centres, legend: A.say('cluster_legend', {k: best.k, sil: best.sil.toFixed(2)}),
      tip: (c) => { const j = of.get(c.k); return j == null ? '' : A.say('cluster_tip', {c: j + 1, k: best.k, sil: best.sil.toFixed(2), cx: H.fmtOf(F, mx, centres[j].x), cy: H.fmtOf(F, my, centres[j].y)}); }};
  };

  // ------------------------------------------------------------------ the default rows
  A.FILES = ['methods', 'words', 'formats'];
  A.readDir = function (dir) { const fs = require('fs'), path = require('path'); const o = {}; A.FILES.forEach(f => { o[f] = fs.readFileSync(path.join(dir, f + '.csv'), 'utf8'); }); return o; };
  DV.analytics = A;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = A;
    const res = A.install(A.readDir(require('path').join(__dirname, 'rows'))); if (!res.ok) throw new Error('analytics rows refused:\n' + res.errors.join('\n'));
  } else if (root.DV_ANALYTICS_ROWS) {
    const res = A.install(root.DV_ANALYTICS_ROWS); if (!res.ok) { A.errors = res.errors; console.error('analytics rows refused:\n' + res.errors.join('\n')); }
  }
})(typeof window !== 'undefined' ? window : globalThis);
