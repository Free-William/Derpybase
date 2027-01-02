/* More views for the suite, drawn by the same engine as the rest (SUITE.draw, SUITE.kit): a combined chart with two value
   axes (bars and a line), and a crosstab with subtotals, a grand total and sections. Which fields they take is a row in
   rows/viz.csv; the options (subtotals, totals, sections, synchronised axes) are rows in rows/behaviors.csv that set
   st.ext.xt and st.ext.dual, which render() hands to c.xt / c.dual. Loaded before app.js so a saved link can open them. */
(function () {
  'use strict';
  var S = window.SUITE, K = S.kit, draw = S.draw, fmt = S.fmt;
  var cmp = function (a, b) { return typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b)); };

  /* ---- combined chart: bars on the left axis, a line on its own right axis (Tableau's dual axis; BO's combined chart) ---- */
  draw.combo = function (g, c) {
    var e = c.enc, dim = e.x, m1 = e.y, m2 = e.y2, so = c.sort || 'big';
    var a1 = K.agg(c.rows, [dim], m1, c.fx(m1).agg).filter(function (q) { return !q.empty; }), a2 = K.agg(c.rows, [dim], m2, c.fx(m2).agg), byKey = K.dict();
    a2.forEach(function (q) { if (!q.empty) byKey[q.key[0]] = q; });
    K.sortGroups(c, a1, dim, so);
    if (c.calc) c.calc.run(a1);
    a1 = a1.slice(0, 24);
    if (!a1.length) { K.el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No values for ' + K.lab(c.ds, m1)); c.catList = null; return; }
    var keys = a1.map(function (q) { return q.key[0]; }), v2 = keys.filter(function (k) { return !!byKey[k]; }).map(function (k) { return byKey[k].v; });
    var Rm = c.mini ? c.Rm : 62, bw = (c.W - c.L - Rm) / Math.max(1, keys.length), fm2 = c.ff ? c.ff(m2) : K.fmtPlain;
    var d1 = K.rng(c, K.ext(a1.map(function (q) { return q.v; }), true)), d2 = K.ext(v2.length ? v2 : [0, 1], true);
    if (c.dual && c.dual.sync) { d1 = d2 = [Math.min(d1[0], d2[0]), Math.max(d1[1], d2[1])]; }
    var y = K.scale(d1, [c.H - c.B, c.T]), y2 = K.scale(d2, [c.H - c.B, c.T]), X = function (i) { return c.L + bw * (i + .5); };
    K.axes(g, c, function (k) { return X(keys.indexOf(k)); }, y, K.lab(c.ds, dim), K.ylab(c, m1), keys.length <= 14 ? keys : [], y.ticks(5));
    if (!c.mini) {
      var ax = K.el('g', { class: 'ax axr' }, g);
      y2.ticks(5).forEach(function (t) { K.el('text', { x: c.W - Rm + 8, y: y2(t) + 4, 'text-anchor': 'start', class: 'axr2' }, ax, fm2(t)); });
      K.el('text', { x: c.W - 6, y: c.T - 10, 'text-anchor': 'end', class: 'axl axr2' }, ax, K.lab(c.ds, m2) + ' →');
    }
    keys.forEach(function (k, i) {
      var q = a1[i], y0 = y(0), y1 = y(q.v);
      K.mark(K.el('rect', { x: c.L + bw * i + bw * .14, width: bw * .72, y: Math.min(y0, y1), height: Math.abs(y0 - y1), fill: c.cat[0], 'fill-opacity': .85, class: 'grow' }, g), c,
        { say: k + ': ' + c.fy(q.v) + ' ' + K.lab(c.ds, m1) + (byKey[k] ? ', ' + fm2(byKey[k].v) + ' ' + K.lab(c.ds, m2) : ''), filt: [dim, k], rows: q.rows, v: q.v, m: m1 });
    });
    var d = keys.map(function (k, i) { return byKey[k] ? [X(i), y2(byKey[k].v)] : null; }).filter(Boolean).map(function (pt, i) { return (i ? 'L' : 'M') + pt[0].toFixed(1) + ',' + pt[1].toFixed(1); }).join('');
    if (d) K.el('path', { d: d, fill: 'none', stroke: c.cat[1 % c.cat.length], 'stroke-width': c.mini ? 1.4 : 2.6, 'stroke-linejoin': 'round', class: 'draw comboline', 'pointer-events': 'none' }, g);
    keys.forEach(function (k, i) {
      var q = byKey[k]; if (!q) return;
      K.mark(K.el('circle', { cx: X(i), cy: y2(q.v), r: c.mini ? 1.6 : 4.5, fill: c.cat[1 % c.cat.length], stroke: 'var(--bg)', 'stroke-width': 1.5, class: 'pop' }, g), c,
        { say: k + ': ' + fm2(q.v) + ' ' + K.lab(c.ds, m2), filt: [dim, k], rows: q.rows, v: q.v, m: m2, uncalced: true });
    });
    c.catList = null;
  };

  /* ---- crosstab: rows nest up to three fields; optional column field; subtotals, grand totals and sections are options ---- */
  draw.crosstab = function (g, c) {
    var e = c.enc, rf = String(e.rows).split(',').filter(Boolean).slice(0, 3), m = e.y, fn = c.fx(m).agg, cf = e.cols && e.cols !== '-' ? e.cols : null, o = c.xt || {};
    var one = function (rs) { if (!rs.length) return null; var q = K.agg(rs, [], m, fn)[0]; return q.empty ? null : q.v; };
    var cols = [], hiddenCols = 0;
    if (cf) {
      cols = K.uniq(c.rows.map(function (r) { return r[cf]; })).sort(cmp);
      /* R8-02: every column is shown while each can have a readable width; past that, a note says how many are not shown and the Total column says it counts them */
      var room = Math.max(10, Math.floor((c.W - c.L - c.Rm - Math.min(250, (c.W - c.L - c.Rm) * .32)) / (c.mini ? 5 : 40)));
      if (cols.length > room) { hiddenCols = cols.length - room; cols = c.fx(cf).kind === 'time' ? cols.slice(-room) : K.agg(c.rows, [cf], m, K.addUp(fn)).sort(function (p, q) { return q.v - p.v; }).slice(0, room).map(function (q) { return q.key[0]; }).sort(cmp); }
    }
    function group(rs, depth) {
      if (depth >= rf.length) return [];
      var f = rf[depth], by = K.dict(), order = [];
      rs.forEach(function (r) { var k = r[f]; if (!by[k]) { by[k] = []; order.push(k); } by[k].push(r); });
      var out = order.sort(cmp).map(function (k) { return { name: k, field: f, depth: depth, rows: by[k], kids: group(by[k], depth + 1) }; });
      /* JD-VW11: rank and top K inside each group of the field above (Business Objects' ranking on a block; the per-section limit with
         totals that still count the hidden rows is from Codex on BEAST, PR 398) */
      if (depth === rf.length - 1 && depth > 0 && (o.rank || o.topk)) {
        out.forEach(function (n) { n.v = one(n.rows); }); out.sort(function (a, b) { return (b.v == null ? -Infinity : b.v) - (a.v == null ? -Infinity : a.v); });
        var rk = 0, prev = null; out.forEach(function (n, i) { if (n.v !== prev) rk = i + 1; prev = n.v; n.rank = rk; });
        if (o.topk && out.length > o.topk) { var hid = out.slice(o.topk); out = out.slice(0, o.topk); out.hidden = hid.length; out.hiddenRows = hid.reduce(function (a, n) { return a + n.rows.length; }, 0); }
      }
      return out;
    }
    var tree = group(c.rows, 0), lines = [], sections = o.sec && rf.length > 1;
    (function walk(nodes, path) {
      nodes.forEach(function (n) {
        var p = path.concat([n.name]);
        if (!n.kids.length) { lines.push({ t: 'leaf', n: n, path: p }); return; }
        lines.push({ t: n.depth === 0 && sections ? 'section' : 'head', n: n, path: p });
        walk(n.kids, p);
        if (n.kids.hidden) lines.push({ t: 'more', n: { name: n.kids.hidden + ' more in ' + n.name + ' (' + n.kids.hiddenRows + ' rows, still in its subtotal)', field: n.field, rows: [], depth: n.depth + 1 }, path: p });
        if (o.sub) lines.push({ t: 'sub', n: n, path: p });
      });
    })(tree, []);
    if (o.grand) lines.push({ t: 'grand', n: { name: 'Grand total', field: rf[0], rows: c.rows }, path: ['Grand total'] });
    var rh = c.mini ? 3 : 21, top = c.T + (c.mini ? 0 : 6), avail = Math.max(2, Math.floor((c.H - top - c.B) / rh)), cut = 0;
    if (lines.length > avail) { var gt = o.grand ? lines.pop() : null; cut = lines.length - (avail - 1 - (gt ? 1 : 0)); lines = lines.slice(0, avail - 1 - (gt ? 1 : 0)); if (gt) lines.push(gt); }
    var lw = c.mini ? (c.W - c.L - c.Rm) * .25 : Math.min(250, (c.W - c.L - c.Rm) * .32), ncol = Math.max(1, cols.length) + (o.grand && cf ? 1 : 0), cw = (c.W - c.L - c.Rm - lw) / ncol;
    var vals = [];
    lines.forEach(function (ln) { if (ln.t === 'leaf') (cf ? cols : [null]).forEach(function (cv) { var v = one(!cf ? ln.n.rows : ln.n.rows.filter(function (r) { return r[cf] === cv; })); if (v != null) vals.push(v); }); });
    var d = K.ext(vals.length ? vals : [0, 1]);
    if (!c.mini) {
      /* r6: the row-field title has its own line above the column headers (it used to run under the first year columns); the headers wrap or thin inside their cells */
      K.clip(K.el('text', { x: c.L + 4, y: top - (c.big ? 28 : 22), class: 'axl' }, g, rf.map(function (f) { return K.lab(c.ds, f); }).join(' › ') + ' · ' + K.lab(c.ds, m)), c.W - c.L - c.Rm - 8);
      var hd = (cols.length ? cols : [m]).map(function (cv, j) { return K.el('text', { x: c.L + lw + cw * (j + 1) - 6, y: top - 6, 'text-anchor': 'end', class: 'axl' }, g, cols.length ? String(cv) : ''); });
      if (o.grand && cf) hd.push(K.el('text', { x: c.L + lw + cw * ncol - 6, y: top - 6, 'text-anchor': 'end', class: 'axl' }, g, hiddenCols ? 'Total (all ' + (cols.length + hiddenCols) + ')' : 'Total'));
      if (c.big && hd.length > 1) K.fitRow(hd, cw);
    }
    lines.forEach(function (ln, i) {
      var y = top + i * rh, bold = ln.t !== 'leaf' && ln.t !== 'more', label = ln.t === 'sub' ? 'Subtotal ' + ln.n.name : ln.t === 'leaf' && o.rank && ln.n.rank ? '#' + ln.n.rank + '  ' + ln.n.name : ln.n.name;
      if (ln.t === 'more') { if (!c.mini) K.el('text', { x: c.L + 6 + 14 * ln.n.depth, y: y + rh * .7, class: 'axl xtmore' }, g, '… ' + label); return; }
      if (ln.t === 'section') { K.el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: 'xtsec' }, g); if (i && !c.mini) K.el('line', { x1: c.L, x2: c.W - c.Rm, y1: y - .5, y2: y - .5, class: 'xtbreak' }, g); }
      else if (bold) K.el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: ln.t === 'grand' ? 'xtgrand' : 'xtsub' }, g);
      else if (i % 2) K.el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: 'zebra' }, g);
      if (!c.mini) { var lx = c.L + 6 + 14 * (ln.t === 'grand' ? 0 : ln.n.depth); K.clip(K.el('text', { x: lx, y: y + rh * .7, class: bold ? 'xtb' : 'ax' }, g, String(label)), c.L + lw - lx - 6); }   /* r6: cut to the label column by measured width */
      var cells = (cf ? cols : [null]).map(function (cv) { return !cf ? ln.n.rows : ln.n.rows.filter(function (r) { return r[cf] === cv; }); });
      if (o.grand && cf) cells.push(ln.n.rows);
      if (ln.t === 'head' || ln.t === 'section') { if (ln.t === 'section' && !c.mini) K.el('text', { x: c.W - c.Rm - 6, y: y + rh * .7, 'text-anchor': 'end', class: 'xtb' }, g, fmt(one(ln.n.rows)) + ' · ' + ln.n.rows.length + ' rows'); return; }
      cells.forEach(function (rs, j) {
        var v = one(rs); if (v == null) return;
        var x = c.L + lw + cw * j, tint = ln.t === 'leaf' && j < Math.max(1, cols.length);
        var cell = K.el('rect', { x: x + 1, y: y + 1, width: Math.max(.5, cw - 2), height: Math.max(.5, rh - 2), fill: tint ? K.lerpColor(c.seq, (v - d[0]) / (d[1] - d[0])) : 'transparent', 'fill-opacity': tint ? .55 : 1, class: 'fade' }, g);
        var cv = cols[j], where = ln.path.join(' › ') + (cf && j < cols.length ? ' × ' + (cv == null || cv === '' ? '(blank)' : cv) : o.grand && cf && j === cols.length ? ' × all' : '');
        K.mark(cell, c, { say: where + ': ' + fmt(v), filt: ln.t === 'grand' ? null : [ln.n.field, ln.n.name], rows: rs, v: v, m: m, xt: ln.t });
        if (!c.mini) K.el('text', { x: x + cw - 6, y: y + rh * .7, 'text-anchor': 'end', class: 'num' + (bold ? ' xtb' : ''), 'pointer-events': 'none' }, g, fmt(v));
      });
    });
    if (hiddenCols && !c.mini) K.el('text', { x: c.W - c.Rm - 6, y: c.H - c.B + 16, 'text-anchor': 'end', class: 'axl xtmore' }, g, '+' + hiddenCols + ' columns not shown' + (o.grand ? '; the Total column counts them' : ''));
    if (cut > 0 && !c.mini) K.el('text', { x: c.L + 6, y: c.H - c.B + 16, class: 'axl' }, g, '… ' + cut + ' more rows. Filter, keep a top N, or download the rows for all of them.');
    c.catList = null;
  };
})();
