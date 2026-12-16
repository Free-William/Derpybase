/* DERPYBase Studio suite: the tool on its own, built from rows (rows.js). Demos live in gallery.html.
   SUITE.draw(svg, dsId, vizId, enc, opts) is shared by the suite and the gallery thumbnails. */
(function () {
  'use strict';
  var R = window.SUITE_ROWS, D = {};
  Object.keys(window.SUITE_DATA).forEach(function (k) { var t = window.SUITE_DATA[k]; D[k] = t.rows.map(function (r) { var o = {}; t.cols.forEach(function (c, i) { o[c] = r[i]; }); return o; }); });
  var NS = 'http://www.w3.org/2000/svg';
  var byId = function (t, id) { return R[t].filter(function (r) { return r.id === id; })[0]; };
  var fieldsOf = function (ds) { return R.fields.filter(function (f) { return f.dataset === ds; }); };
  var fieldOf = function (ds, name) { return fieldsOf(ds).filter(function (f) { return f.field === name; })[0]; };
  var uniq = function (a) { var s = {}, o = []; a.forEach(function (v) { if (!s[v]) { s[v] = 1; o.push(v); } }); return o; };
  var fmt = function (v, fieldObj, ds, viewFmt) {
    if (window.SUITE_SEM && typeof v === 'number') {
      var sp = SUITE_SEM.fieldFormat(ds || (fieldObj && fieldObj.dataset), fieldObj && fieldObj.field, viewFmt);
      return SUITE_SEM.formatNumber(v, sp);
    }
    if (typeof v !== 'number') return String(v);
    var a = Math.abs(v);
    if (a >= 1e9) return (v / 1e9).toFixed(1) + 'B'; if (a >= 1e6) return (v / 1e6).toFixed(1) + 'M';
    if (a >= 1e4) return (v / 1e3).toFixed(0) + 'k'; if (a >= 100) return Math.round(v).toLocaleString();
    return (Math.round(v * 100) / 100).toString();
  };
  var disp = function (ds, fieldName, raw) {
    return window.SUITE_SEM ? SUITE_SEM.aliasOf(ds, fieldName, raw) : raw;
  };
  function el(tag, attrs, parent, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function palette(look, role) {
    var p = R.palettes.filter(function (r) { return r.look === look && r.role === role; })[0] || R.palettes[0];
    return p.colors.split('|');
  }
  function lerpColor(stops, t) {
    t = Math.max(0, Math.min(1, t)); var seg = (stops.length - 1) * t, i = Math.min(stops.length - 2, Math.floor(seg)), f = seg - i;
    var a = hex(stops[i]), b = hex(stops[i + 1]);
    return 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(a[k] + (b[k] - a[k]) * f); }).join(',') + ')';
  }
  function hex(h) { h = h.replace('#', ''); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }

  /* ---- fitting: a view fits when every required slot finds a field of an allowed kind (viz.csv slots) ---- */
  function slotsOf(viz) {
    return viz.slots.split(';').map(function (s) {
      var p = s.split(':'), opt = /\?$/.test(p[1]), many = /\+$/.test(p[1]);
      return { slot: p[0], kinds: p[1].replace(/[?+]$/, '').split('|'), opt: opt, many: many };
    });
  }
  function fit(ds, vizId, given) {
    var viz = byId('viz', vizId), fs = fieldsOf(ds), used = {}, enc = {};
    given = given || {};
    for (var k in given) { if (given[k] === '-') enc[k] = '-'; else if (fieldOf(ds, given[k])) { enc[k] = given[k]; used[given[k]] = 1; } }
    var ok = true;
    slotsOf(viz).forEach(function (s) {
      if (enc[s.slot]) return;
      var cand = fs.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0 && !used[f.field]; }).sort(function (a, b) { return s.kinds.indexOf(a.kind) - s.kinds.indexOf(b.kind); });
      if (s.many) { if (cand.length) { enc[s.slot] = cand.map(function (f) { return f.field; }).join(','); cand.forEach(function (f) { used[f.field] = 1; }); } else ok = false; return; }
      if (cand.length) { enc[s.slot] = cand[0].field; used[cand[0].field] = 1; } else if (!s.opt) ok = false;
    });
    return ok ? enc : null;
  }
  function fits(ds) {
    var best = (byId('datasets', ds).best_for || '').split('|');
    return R.viz.filter(function (v) { return fit(ds, v.id); })
      .sort(function (a, b) { var ia = best.indexOf(a.id), ib = best.indexOf(b.id); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
  }

  /* ---- data helpers ---- */
  function agg(rows, keys, m, fn) {
    var g = {}, order = [];
    rows.forEach(function (r) {
      var k = keys.map(function (x) { return r[x]; }).join('\u0001');
      if (!g[k]) { g[k] = { key: keys.map(function (x) { return r[x]; }), vals: [], s: 0, n: 0, rows: [] }; order.push(k); }
      g[k].vals.push(r[m]);
      if (typeof r[m] === 'number') { g[k].s += r[m]; g[k].n++; }
      g[k].rows.push(r);
    });
    return order.map(function (k) {
      var o = g[k];
      o.v = window.SUITE_SEM ? SUITE_SEM.aggValues(o.vals, fn) : (fn === 'mean' ? (o.n ? o.s / o.n : 0) : o.s);
      return o;
    });
  }
  function times(rows, t) { return uniq(rows.map(function (r) { return r[t]; })).sort(function (a, b) { return typeof a === 'number' ? a - b : (a < b ? -1 : a > b ? 1 : 0); }); }
  /* a time axis: numbers on a linear scale, text (dates, months) by position */
  function tscale(ts, rng) { if (typeof ts[0] === 'number') return scale(ext(ts), rng); var s = scale([0, Math.max(1, ts.length - 1)], rng), f = function (v) { return s(ts.indexOf(v)); }; f.ticks = function () { return []; }; return f; }
  function tticks(ts) { var n = ts.length, step = Math.max(1, Math.ceil(n / 10)); return ts.filter(function (_, i) { return i % step === 0; }); }
  function scale(dom, rng, kind) {
    var d0 = dom[0], d1 = dom[1], f;
    if (kind === 'log') { d0 = Math.log10(Math.max(d0, 1e-9)); d1 = Math.log10(Math.max(d1, 1e-9)); f = function (v) { return Math.log10(Math.max(v, 1e-9)); }; }
    else if (kind === 'sqrt') { d0 = Math.sqrt(Math.max(0, d0)); d1 = Math.sqrt(d1); f = Math.sqrt; }
    else f = function (v) { return v; };
    var s = function (v) { return rng[0] + (f(v) - d0) / ((d1 - d0) || 1) * (rng[1] - rng[0]); };
    s.ticks = function (n) {
      if (kind === 'log') { var o = []; for (var e = Math.floor(d0); e <= Math.ceil(d1); e++) { var v = Math.pow(10, e); if (v >= dom[0] * .99 && v <= dom[1] * 1.01) o.push(v); } return o; }
      var span = dom[1] - dom[0], step = Math.pow(10, Math.floor(Math.log10(span / n || 1))), err = span / n / step;
      step *= err >= 7.5 ? 10 : err >= 3 ? 5 : err >= 1.5 ? 2 : 1;
      var out = []; for (var t = Math.ceil(dom[0] / step) * step; t <= dom[1] + 1e-9; t += step) out.push(Math.round(t * 1e6) / 1e6); return out;
    };
    return s;
  }
  function ext(vals, zero) { var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals); if (zero) lo = Math.min(0, lo); if (lo === hi) hi = lo + 1; return [lo, hi]; }

  /* ---- marks carry their own description, so hover and keyboard can say what each is ---- */
  function mark(node, ctx, info) { node.setAttribute('class', (node.getAttribute('class') || '') + ' mk'); node.__info = info; node.setAttribute('tabindex', ctx.mini ? -1 : 0); node.setAttribute('aria-label', info.say); node.style.setProperty('--i', Math.min(ctx.k++, 60)); return node; }
  function axes(g, ctx, x, y, xl, yl, xs, ys) {
    if (ctx.mini) return;
    var a = el('g', { class: 'ax' }, g), fc = ctx.fmtCfg || {}, showGrid = fc.grid !== false;
    var yFmt = function (t) { return ctx.tcSuffix ? fmt(t) + ctx.tcSuffix : fmt(t, ctx.yField, ctx.ds, fc.numFmt); };
    var xFmt = function (t) { return typeof t === 'number' ? fmt(t, ctx.xField, ctx.ds, fc.xNumFmt) : String(disp(ctx.ds, ctx.xField && ctx.xField.field, t)); };
    (ys || []).forEach(function (t) { if (showGrid) el('line', { x1: ctx.L, x2: ctx.W - ctx.Rm, y1: y(t), y2: y(t), class: 'grid' }, a); el('text', { x: ctx.L - 6, y: y(t) + 4, 'text-anchor': 'end' }, a, yFmt(t)); });
    (xs || []).forEach(function (t) { el('text', { x: x(t), y: ctx.H - ctx.B + 16, 'text-anchor': 'middle' }, a, xFmt(t)); });
    el('text', { x: ctx.W - ctx.Rm, y: ctx.H - 6, 'text-anchor': 'end', class: 'axl' }, a, fc.xTitle || xl);
    el('text', { x: 8, y: ctx.T - 10, class: 'axl' }, a, fc.yTitle || (yl + (ctx.tcLabel ? ' · ' + ctx.tcLabel : '')));
  }
  function catColor(c, ct, j) {
    var cc = c.fmtCfg && c.fmtCfg.catColors;
    if (cc && ct != null && cc[String(ct)]) return cc[String(ct)];
    return c.cat[j % c.cat.length];
  }
  function yDomain(vals, zero, c) {
    var d = ext(vals, zero), fc = c.fmtCfg || {};
    if (fc.yMin !== '' && fc.yMin != null && !isNaN(+fc.yMin)) d[0] = +fc.yMin;
    if (fc.yMax !== '' && fc.yMax != null && !isNaN(+fc.yMax)) d[1] = +fc.yMax;
    if (d[0] >= d[1]) d[1] = d[0] + 1;
    return d;
  }
  function lab(ds, f) { var d = fieldOf(ds, f); return d ? d.label + (d.unit ? ' (' + d.unit + ')' : '') : f; }

  var draw = {};
  draw.bar = function (g, c) {
    var e = c.enc, dim = e.x, m = e.y, fn = c.fx(m).agg, col = e.color;
    var so = c.sort || 'big', sBy = c.sortBy, sDir = c.sortDir || 'desc';
    var tot = agg(c.rows, [dim], m, fn);
    if (sBy && sBy !== m && fieldOf(c.ds, sBy)) {
      var aux = {}; agg(c.rows, [dim], sBy, (fieldOf(c.ds, sBy) || {}).agg || 'sum').forEach(function (q) { aux[q.key[0]] = q.v; });
      tot.sort(function (a, b) { return sDir === 'asc' ? (aux[a.key[0]] || 0) - (aux[b.key[0]] || 0) : (aux[b.key[0]] || 0) - (aux[a.key[0]] || 0); });
    } else if (c.fx(dim).kind === 'time') {
      tot.sort(function (a, b) { return a.key[0] < b.key[0] ? -1 : a.key[0] > b.key[0] ? 1 : 0; });
    } else if (so === 'name') {
      tot.sort(function (a, b) { return String(disp(c.ds, dim, a.key[0])).localeCompare(String(disp(c.ds, dim, b.key[0]))); });
      if (sDir === 'desc') tot.reverse();
    } else {
      tot.sort(function (a, b) { return so === 'small' ? a.v - b.v : b.v - a.v; });
    }
    tot = tot.slice(0, 30);
    if (c.tableCalc && c.tableCalc !== 'none' && window.SUITE_SEM) tot = SUITE_SEM.applyTableCalc(tot, c.tableCalc);
    var keys = tot.map(function (t) { return t.key[0]; }), cats = col ? uniq(c.rows.map(function (r) { return r[col]; })) : [null];
    var useTC = c.tableCalc && c.tableCalc !== 'none';
    var gm = (!useTC && col && fn === 'mean') ? agg(c.rows, [dim, col], m, fn).map(function (t) { return t.v; }) : tot.map(function (t) { return t.v; });
    var bw = (c.W - c.L - c.Rm) / Math.max(1, keys.length), y = scale(yDomain(gm, true, c), [c.H - c.B, c.T], (c.fmtCfg && c.fmtCfg.yScale) || undefined);
    c.xField = c.fx(dim); c.yField = c.fx(m);
    axes(g, c, function (k) { return c.L + bw * (keys.indexOf(k) + .5); }, y, lab(c.ds, dim), lab(c.ds, m), keys.length <= 14 ? keys : [], y.ticks(5));
    keys.forEach(function (k, i) {
      var dk = disp(c.ds, dim, k), base = 0;
      if (useTC) {
        var tv = tot[i].v, y0 = y(0), y1 = y(tv), fv = fmt(tv) + (c.tcSuffix || '');
        mark(el('rect', { x: c.L + bw * i + bw * .12, width: bw * .76, y: Math.min(y0, y1), height: Math.max(1, Math.abs(y0 - y1)), fill: catColor(c, k, 0), class: 'grow' }, g), c,
          { say: dk + ': ' + fv + ' (' + c.tcLabel + ')', filt: [dim, k], rows: tot[i].rows, v: tv, m: m });
        return;
      }
      cats.forEach(function (ct, j) {
        var rs = c.rows.filter(function (r) { return r[dim] === k && (ct === null || r[col] === ct); });
        if (!rs.length) return;
        var v = agg(rs, [dim], m, fn)[0].v, grouped = col && fn === 'mean', gw = bw * .76 / cats.length;
        var y0 = y(grouped ? 0 : base), y1 = y(grouped ? v : base + v); if (!grouped) base += v;
        var dct = ct !== null ? disp(c.ds, col, ct) : null;
        mark(el('rect', { x: c.L + bw * i + bw * .12 + (grouped ? gw * j : 0), width: Math.max(1, grouped ? gw - 1 : bw * .76), y: Math.min(y0, y1), height: Math.max(1, Math.abs(y0 - y1)), fill: catColor(c, ct, j), class: 'grow' }, g), c,
          { say: dk + (dct !== null ? ', ' + dct : '') + ': ' + fmt(v, c.fx(m), c.ds, c.fmtCfg && c.fmtCfg.numFmt), filt: [dim, k], rows: rs, v: v, m: m });
      });
    });
  };
  function series(c) {
    var e = c.enc, t = e.x, m = e.y, col = e.color, fn = c.fx(m).agg;
    var cats = col ? uniq(c.rows.map(function (r) { return r[col]; })) : ['All'], s_ts = times(c.rows, t);
    if (cats.length > 12) cats = agg(c.rows, [col], m, 'sum').sort(function (a, b) { return b.v - a.v; }).slice(0, 12).map(function (a) { return a.key[0]; });
    return { t: t, m: m, col: col, ts: s_ts, cats: cats, pts: cats.map(function (ct) {
      var rs = col ? c.rows.filter(function (r) { return r[col] === ct; }) : c.rows;
      return agg(rs, [t], m, fn).sort(function (a, b) { return s_ts.indexOf(a.key[0]) - s_ts.indexOf(b.key[0]); });
    }) };
  }
  draw.line = function (g, c) {
    var s = series(c);
    if (c.tableCalc && c.tableCalc !== 'none' && window.SUITE_SEM) s.pts = s.pts.map(function (ps) { return SUITE_SEM.applyTableCalc(ps, c.tableCalc); });
    var all = [].concat.apply([], s.pts).map(function (p) { return p.v; });
    var x = tscale(s.ts, [c.L, c.W - c.Rm]), y = scale(yDomain(all, c.fx(s.m).agg === 'sum' && !(c.tableCalc && /diff/.test(c.tableCalc)), c), [c.H - c.B, c.T], (c.fmtCfg && c.fmtCfg.yScale) || undefined);
    c.xField = c.fx(s.t); c.yField = c.fx(s.m);
    axes(g, c, x, y, lab(c.ds, s.t), lab(c.ds, s.m), tticks(s.ts), y.ticks(5));
    s.pts.forEach(function (ps, j) {
      if (!ps.length) return;
      var d = ps.map(function (p, i) { return (i ? 'L' : 'M') + x(p.key[0]).toFixed(1) + ',' + y(p.v).toFixed(1); }).join('');
      var dcat = s.col ? disp(c.ds, s.col, s.cats[j]) : s.cats[j];
      var fVal = function (v) { return c.tcSuffix ? fmt(v) + c.tcSuffix : fmt(v, c.fx(s.m), c.ds, c.fmtCfg && c.fmtCfg.numFmt); };
      mark(el('path', { d: d, fill: 'none', stroke: catColor(c, s.cats[j], j), 'stroke-width': c.mini ? 1.6 : 2.6, class: 'draw', 'stroke-linejoin': 'round' }, g), c,
        { say: dcat + ': ' + fVal(ps[0].v) + ' to ' + fVal(ps[ps.length - 1].v), filt: s.col ? [s.col, s.cats[j]] : null, rows: [], v: ps[ps.length - 1].v, m: s.m });
      if (!c.mini && s.cats.length <= 8) el('text', { x: x(ps[ps.length - 1].key[0]) + 6, y: y(ps[ps.length - 1].v) + 4, fill: catColor(c, s.cats[j], j), class: 'endl' }, g, dcat);
    });
  };
  draw.area = function (g, c) {
    var s = series(c), stack = s.ts.map(function () { return 0; }), tops = [];
    s.pts.forEach(function (ps) { var byT = {}; ps.forEach(function (p) { byT[p.key[0]] = p.v; }); tops.push(s.ts.map(function (t, i) { var lo = stack[i]; stack[i] += byT[t] || 0; return [lo, stack[i]]; })); });
    var x = tscale(s.ts, [c.L, c.W - c.Rm]), y = scale([0, Math.max.apply(null, stack)], [c.H - c.B, c.T]);
    axes(g, c, x, y, lab(c.ds, s.t), lab(c.ds, s.m), tticks(s.ts), y.ticks(5));
    tops.forEach(function (band, j) {
      var up = band.map(function (b, i) { return x(s.ts[i]).toFixed(1) + ',' + y(b[1]).toFixed(1); }), dn = band.map(function (b, i) { return x(s.ts[i]).toFixed(1) + ',' + y(b[0]).toFixed(1); }).reverse();
      mark(el('path', { d: 'M' + up.join('L') + 'L' + dn.join('L') + 'Z', fill: c.cat[j % c.cat.length], 'fill-opacity': .85, class: 'fade' }, g), c,
        { say: s.cats[j] + ': ' + fmt(band[band.length - 1][1] - band[band.length - 1][0]) + ' in ' + s.ts[s.ts.length - 1], filt: [s.col, s.cats[j]], rows: [] });
    });
  };
  draw.small = function (g, c) {
    var s = series(c), n = s.cats.length, cols = Math.ceil(Math.sqrt(n * (c.W / c.H))), rowsN = Math.ceil(n / cols);
    var cw = (c.W - c.L / 2) / cols, ch = (c.H - c.T) / rowsN, all = [].concat.apply([], s.pts).map(function (p) { return p.v; }), yd = ext(all, false);
    s.pts.forEach(function (ps, j) {
      var ox = c.L / 2 + (j % cols) * cw, oy = c.T + Math.floor(j / cols) * ch;
      var x = tscale(s.ts, [ox + 8, ox + cw - 10]), y = scale(yd, [oy + ch - 18, oy + 16]);
      el('rect', { x: ox + 2, y: oy + 2, width: cw - 6, height: ch - 6, class: 'cell' }, g);
      if (!c.mini) el('text', { x: ox + 10, y: oy + 14, class: 'endl', fill: c.cat[j % c.cat.length] }, g, s.cats[j]);
      var d = ps.map(function (p, i) { return (i ? 'L' : 'M') + x(p.key[0]).toFixed(1) + ',' + y(p.v).toFixed(1); }).join('');
      mark(el('path', { d: d, fill: 'none', stroke: c.cat[j % c.cat.length], 'stroke-width': c.mini ? 1.2 : 2.2, class: 'draw' }, g), c,
        { say: s.cats[j] + ': ' + fmt(ps[0].v) + ' to ' + fmt(ps[ps.length - 1].v), filt: [s.col, s.cats[j]], rows: [] });
    });
  };
  draw.heat = function (g, c) {
    var e = c.enc, xs = uniq(c.rows.map(function (r) { return r[e.x]; })).sort(function (a, b) { return a < b ? -1 : 1; }), ys = uniq(c.rows.map(function (r) { return r[e.y]; })).sort(function (a, b) { return a < b ? -1 : a > b ? 1 : 0; });
    if (xs.length > 60) xs = xs.slice(-60);
    if (ys.length > 30) { var top = agg(c.rows, [e.y], e.color, 'sum').sort(function (a, b) { return b.v - a.v; }).slice(0, 30).map(function (a) { return a.key[0]; }); ys = ys.filter(function (v) { return top.indexOf(v) >= 0; }); }
    var cells = agg(c.rows.filter(function (r) { return xs.indexOf(r[e.x]) >= 0 && ys.indexOf(r[e.y]) >= 0; }), [e.x, e.y], e.color, c.fx(e.color).agg), d = ext(cells.map(function (q) { return q.v; }));
    var L = c.mini ? 4 : c.L + 40, cw = (c.W - L - c.Rm) / xs.length, ch = (c.H - c.T - c.B) / ys.length;
    if (!c.mini) {
      ys.forEach(function (v, i) { el('text', { x: L - 6, y: c.T + ch * (i + .5) + 4, 'text-anchor': 'end', class: 'ax' }, g, v); });
      xs.forEach(function (v, i) { if (xs.length <= 14 || i % Math.ceil(xs.length / 10) === 0) el('text', { x: L + cw * (i + .5), y: c.H - c.B + 16, 'text-anchor': 'middle', class: 'ax' }, g, v); });
      el('text', { x: c.W - c.Rm, y: c.H - 6, 'text-anchor': 'end', class: 'axl' }, g, lab(c.ds, e.x) + '  ·  colour: ' + lab(c.ds, e.color));
    }
    cells.forEach(function (q) {
      var i = xs.indexOf(q.key[0]), j = ys.indexOf(q.key[1]);
      mark(el('rect', { x: L + cw * i + 1, y: c.T + ch * j + 1, width: Math.max(.5, cw - 2), height: Math.max(.5, ch - 2), rx: c.mini ? 1 : 3, fill: lerpColor(c.seq, (q.v - d[0]) / (d[1] - d[0])), class: 'fade' }, g), c,
        { say: q.key[0] + ' × ' + q.key[1] + ': ' + fmt(q.v), filt: [e.y, q.key[1]], rows: q.rows, v: q.v, m: e.color });
    });
  };
  function dots(g, c, withSize) {
    var e = c.enc, rows = c.rows.filter(function (r) { return typeof r[e.x] === 'number' && typeof r[e.y] === 'number'; });
    var fx = c.fx(e.x), fy = c.fx(e.y), x = scale(ext(rows.map(function (r) { return r[e.x]; }), false), [c.L, c.W - c.Rm], fx.scale), y = scale(ext(rows.map(function (r) { return r[e.y]; }), false), [c.H - c.B, c.T], fy.scale);
    var sz = withSize ? scale([0, Math.max.apply(null, c.allRows.map(function (r) { return r[e.size] || 0; }))], [c.mini ? 1 : 2, c.mini ? 9 : 38], 'sqrt') : null;
    var cats = e.color ? uniq(c.allRows.map(function (r) { return r[e.color]; })) : [];
    axes(g, c, x, y, lab(c.ds, e.x), lab(c.ds, e.y), x.ticks(6), y.ticks(5));
    rows.slice().sort(function (a, b) { return withSize ? b[e.size] - a[e.size] : 0; }).forEach(function (r) {
      var id = e.detail ? r[e.detail] : '';
      mark(el('circle', { cx: x(r[e.x]), cy: y(r[e.y]), r: withSize ? sz(r[e.size]) : (c.mini ? 1.6 : 4.5), fill: e.color ? c.cat[cats.indexOf(r[e.color]) % c.cat.length] : c.cat[0], 'fill-opacity': withSize ? .72 : .8, class: 'pop', 'data-k': id }, g), c,
        { say: (id ? id + ': ' : '') + lab(c.ds, e.x) + ' ' + fmt(r[e.x]) + ', ' + lab(c.ds, e.y) + ' ' + fmt(r[e.y]) + (withSize ? ', ' + lab(c.ds, e.size) + ' ' + fmt(r[e.size]) : ''), filt: e.color ? [e.color, r[e.color]] : (e.detail ? [e.detail, r[e.detail]] : null), rows: [r], v: r[e.y], m: e.y });
    });
    if (!c.mini && e.color) legend(g, c, cats);
  }
  function legend(g, c, cats) {
    var lg = el('g', { class: 'legend' }, g), x = c.L + 4;
    cats.slice(0, 10).forEach(function (ct, j) { el('circle', { cx: x + 5, cy: c.T - 26, r: 5, fill: c.cat[j % c.cat.length] }, lg); var t = el('text', { x: x + 14, y: c.T - 22 }, lg, ct); x += 24 + String(ct).length * 7; });
  }
  draw.scatter = function (g, c) { dots(g, c, false); };
  draw.bubble = function (g, c) { dots(g, c, true); };
  draw.strip = function (g, c) {
    var e = c.enc, groups = uniq(c.rows.map(function (r) { return r[e.y]; })), x = scale(ext(c.rows.map(function (r) { return r[e.x]; })), [c.L + 60, c.W - c.Rm], c.fx(e.x).scale);
    var bh = (c.H - c.T - c.B) / groups.length;
    axes(g, c, x, scale([0, 1], [0, 0]), lab(c.ds, e.x), '', x.ticks(6), []);
    groups.forEach(function (gr, j) {
      var cy = c.T + bh * (j + .5);
      if (!c.mini) el('text', { x: c.L + 52, y: cy + 4, 'text-anchor': 'end', class: 'ax' }, g, gr);
      var inG = c.rows.filter(function (r) { return r[e.y] === gr; }), every = Math.ceil(inG.length / (c.mini ? 200 : 1500));
      inG.filter(function (_, i) { return i % every === 0; }).forEach(function (r, i) {
        var jit = ((i * 2654435761) % 1000 / 1000 - .5) * bh * .6;
        mark(el('circle', { cx: x(r[e.x]), cy: cy + jit, r: c.mini ? 1.3 : 3.6, fill: c.cat[j % c.cat.length], 'fill-opacity': .7, class: 'pop' }, g), c,
          { say: (e.detail ? r[e.detail] + ': ' : '') + gr + ', ' + fmt(r[e.x]), filt: [e.y, gr], rows: [r], v: r[e.x], m: e.x });
      });
    });
  };
  draw.sankey = function (g, c) {
    var e = c.enc, links = agg(c.rows, [e.from, e.to], e.y, 'sum').filter(function (l) { return l.v > 0; });
    var col = {}, changed = true; links.forEach(function (l) { col[l.key[0]] = col[l.key[0]] || 0; col[l.key[1]] = col[l.key[1]] || 0; });
    for (var it = 0; it < 10 && changed; it++) { changed = false; links.forEach(function (l) { if (col[l.key[1]] <= col[l.key[0]]) { col[l.key[1]] = col[l.key[0]] + 1; changed = true; } }); }
    var nodes = Object.keys(col), ncol = Math.max.apply(null, nodes.map(function (n) { return col[n]; })) + 1;
    var size = {}; nodes.forEach(function (n) { var i = 0, o = 0; links.forEach(function (l) { if (l.key[1] === n) i += l.v; if (l.key[0] === n) o += l.v; }); size[n] = Math.max(i, o); });
    var colTot = []; nodes.forEach(function (n) { colTot[col[n]] = (colTot[col[n]] || 0) + size[n]; });
    var pad = c.mini ? 2 : 8, H = c.H - c.T - c.B, k = Math.min.apply(null, colTot.map(function (t, i) { var cnt = nodes.filter(function (n) { return col[n] === i; }).length; return (H - pad * (cnt - 1)) / t; }));
    var nw = c.mini ? 4 : 12, L = c.mini ? 4 : c.L + 30, xs = function (i) { return L + i * (c.W - L - c.Rm - (c.mini ? 4 : 90) - nw) / Math.max(1, ncol - 1); };
    var pos = {}, cy = []; nodes.sort(function (a, b) { return size[b] - size[a]; }).forEach(function (n) { var i = col[n]; cy[i] = cy[i] || c.T; pos[n] = { x: xs(i), y: cy[i], h: size[n] * k, oi: 0, oo: 0 }; cy[i] += size[n] * k + pad; });
    links.sort(function (a, b) { return pos[a.key[1]].y - pos[b.key[1]].y; }).forEach(function (l, j) {
      var a = pos[l.key[0]], b = pos[l.key[1]], w = l.v * k, y0 = a.y + a.oo + w / 2, y1 = b.y + b.oi + w / 2; a.oo += w; b.oi += w;
      var x0 = a.x + nw, x1 = b.x, mx = (x0 + x1) / 2;
      mark(el('path', { d: 'M' + x0 + ',' + y0 + 'C' + mx + ',' + y0 + ' ' + mx + ',' + y1 + ' ' + x1 + ',' + y1, fill: 'none', stroke: c.cat[nodes.indexOf(l.key[0]) % c.cat.length], 'stroke-opacity': .45, 'stroke-width': Math.max(1, w), class: 'flowband' }, g), c,
        { say: l.key[0] + ' → ' + l.key[1] + ': ' + fmt(l.v) + ' ' + (c.fx(e.y).unit || ''), filt: [e.from, l.key[0]], rows: l.rows, v: l.v, m: e.y });
    });
    nodes.forEach(function (n) {
      var p = pos[n];
      mark(el('rect', { x: p.x, y: p.y, width: nw, height: Math.max(1, p.h), rx: c.mini ? 0 : 3, fill: c.cat[nodes.indexOf(n) % c.cat.length], class: 'fade' }, g), c, { say: n + ': ' + fmt(size[n]), filt: null, rows: [] });
      if (!c.mini) el('text', { x: col[n] === ncol - 1 ? p.x + nw + 6 : p.x + nw + 6, y: p.y + p.h / 2 + 4, class: 'endl' }, g, n);
    });
  };
  function hier(c) {
    var lv = c.enc.levels.split(','), m = c.enc.y, root = { name: byId('datasets', c.ds).title, v: 0, kids: {}, depth: 0 };
    c.rows.forEach(function (r) { var n = root; n.v += r[m]; lv.forEach(function (f, d) { var k = r[f]; if (d > 0 && k === r[lv[d - 1]]) return; n.kids[k] = n.kids[k] || { name: k, v: 0, kids: {}, depth: d + 1, top: d === 0 ? k : n.top, field: f }; n = n.kids[k]; n.v += r[m]; }); });
    (function arr(n) { n.list = Object.keys(n.kids).map(function (k) { return n.kids[k]; }).sort(function (a, b) { return b.v - a.v; }); n.list.forEach(arr); })(root);
    /* colour by the first level that splits: while one branch holds over 70%, step into it (Theria is 99.9% of mammals) */
    var cd = 1, n0 = root; while (n0.list.length && n0.list[0].v > .7 * n0.v && n0.list[0].list.length) { n0 = n0.list[0]; cd++; }
    (function tag(n, top) { n.list.forEach(function (it) { var t = it.depth === cd ? it.name : top; it.top = t || it.name; tag(it, t); }); })(root, null);
    root.tops = n0.list.map(function (n) { return n.name; });
    return root;
  }
  function tcol(c, tops, it) { var i = tops.indexOf(it.top); return i < 0 ? '#8a8fa3' : c.cat[i % c.cat.length]; }   /* trunk above the split stays grey */
  draw.treemap = function (g, c) {
    var root = hier(c), tops = root.tops;
    (function lay(n, x, y, w, h) {
      var items = n.list; if (!items.length) return;
      var tot = n.v, horiz = w >= h, off = 0;
      items.forEach(function (it) {   /* slice-and-dice by depth; readable and steady between datasets */
        var f = it.v / tot, rx = horiz ? x + off * w : x, ry = horiz ? y : y + off * h, rw = horiz ? w * f : w, rh = horiz ? h : h * f; off += f;
        var col = tcol(c, tops, it), inset = c.mini ? .5 : (it.list.length ? 2 : 1);
        if (!it.list.length || rw * rh < 40) {
          mark(el('rect', { x: rx + inset, y: ry + inset, width: Math.max(0, rw - 2 * inset), height: Math.max(0, rh - 2 * inset), fill: col, 'fill-opacity': .45 + .18 * it.depth, rx: c.mini ? 0 : 3, class: 'fade' }, g), c,
            { say: it.name + ': ' + fmt(it.v) + ' (' + (100 * it.v / root.v).toFixed(1) + '% of all)', filt: [it.field, it.name], rows: [], v: it.v, m: c.enc.y, hier: true });
          if (!c.mini && rw > 30 && rh > 18) { var cap = Math.floor((rw - 10) / 6.6), nm = String(it.name); el('text', { x: rx + 6, y: ry + 15, class: 'tml' }, g, nm.length > cap ? nm.slice(0, Math.max(1, cap - 1)) + '…' : nm); }
        } else lay(it, rx + inset, ry + (c.mini || it.depth > 1 ? inset : 14), rw - 2 * inset, rh - (c.mini || it.depth > 1 ? 2 * inset : 16));
        if (!c.mini && it.depth === 1 && rw > 24) { var hcap = Math.floor((rw - 8) / 6.4), hn = it.name + ' · ' + fmt(it.v); el('text', { x: rx + 6, y: ry + 11, class: 'tmh' }, g, hn.length > hcap ? hn.slice(0, Math.max(1, hcap - 1)) + '…' : hn); }
      });
    })(root, c.mini ? 2 : c.L, c.T, (c.W - (c.mini ? 4 : c.L + c.Rm)), c.H - c.T - c.B);
  };
  draw.sunburst = function (g, c) {
    var root = hier(c), tops = root.tops, cx = c.W / 2, cy = (c.H + c.T - c.B) / 2, R0 = Math.min(c.W, c.H - c.T - c.B) / 2 - (c.mini ? 2 : 10), ring = R0 / 4;
    function arc(a0, a1, r0, r1) {
      var big = a1 - a0 > Math.PI ? 1 : 0, p = function (a, r) { return (cx + r * Math.sin(a)).toFixed(1) + ',' + (cy - r * Math.cos(a)).toFixed(1); };
      return 'M' + p(a0, r1) + 'A' + r1 + ',' + r1 + ' 0 ' + big + ' 1 ' + p(a1, r1) + 'L' + p(a1, r0) + 'A' + r0 + ',' + r0 + ' 0 ' + big + ' 0 ' + p(a0, r0) + 'Z';
    }
    el('circle', { cx: cx, cy: cy, r: ring - 2, class: 'hub' }, g);
    if (!c.mini) el('text', { x: cx, y: cy + 5, 'text-anchor': 'middle', class: 'hubl' }, g, fmt(root.v));
    (function go(n, a0, a1) {
      if (!(n.v > 0)) return;   /* a branch that adds up to nothing has no angle to share out */
      var a = a0; n.list.forEach(function (it) {
        var a2 = a + (a1 - a0) * it.v / n.v;
        mark(el('path', { d: arc(a, Math.max(a, a2 - .004), ring * it.depth, ring * (it.depth + 1) - 1.5), fill: tcol(c, tops, it), 'fill-opacity': 1 - .2 * (it.depth - 1), class: 'fade' }, g), c,
          { say: it.name + ': ' + fmt(it.v) + ' (' + (100 * it.v / root.v).toFixed(1) + '%)', filt: [it.field, it.name], rows: [], v: it.v, m: c.enc.y, hier: true });
        if (!c.mini && (a2 - a) * ring * (it.depth + .5) > 46 && it.depth < 3) { var mid = (a + a2) / 2, rr = ring * (it.depth + .5); el('text', { x: cx + rr * Math.sin(mid), y: cy - rr * Math.cos(mid) + 4, 'text-anchor': 'middle', class: 'tml' }, g, it.name); }
        go(it, a, a2); a = a2;
      });
    })(root, 0, Math.PI * 2);
  };
  draw.tree = function (g, c) {
    var root = hier(c), rows = []; (function walk(n) { n.list.forEach(function (it) { rows.push(it); walk(it); }); })(root);
    rows = rows.slice(0, c.mini ? 14 : 40);
    var rh = (c.H - c.T - c.B) / rows.length, x = scale([1, root.v], [c.L + 230, c.W - c.Rm - 60], 'log'), tops = root.tops;
    if (c.mini) x = scale([1, root.v], [c.W * .45, c.W - 4], 'log');
    rows.forEach(function (it, i) {
      var y = c.T + rh * i, col = tcol(c, tops, it), x0 = c.mini ? c.W * .45 : c.L + 230;
      if (!c.mini) el('text', { x: c.L + 12 * it.depth, y: y + rh * .7, class: it.depth === 1 ? 'tmh' : 'ax' }, g, (it.list.length ? '▾ ' : '· ') + it.name);
      mark(el('rect', { x: x0, y: y + rh * .18, width: Math.max(1, x(it.v) - x0), height: rh * .64, fill: col, 'fill-opacity': 1 - .22 * (it.depth - 1), rx: c.mini ? 0 : 2, class: 'growx' }, g), c,
        { say: it.name + ': ' + fmt(it.v) + ' (log scale)', filt: [it.field, it.name], rows: [], v: it.v, m: c.enc.y, hier: true });
      if (!c.mini) el('text', { x: x(it.v) + 6, y: y + rh * .7, class: 'ax' }, g, fmt(it.v));
    });
  };
  draw.table = function (g, c) {
    var e = c.enc, fn = c.fx(e.y).agg, to = c.tableOpts || {};
    var breakBy = to.breakBy && to.breakBy !== e.x && fieldOf(c.ds, to.breakBy) ? to.breakBy : '';
    var showSub = !!breakBy && to.subtotals !== false, showGrand = to.grandTotal !== false && (!!breakBy || !!to.grandTotal);
    var rowsList = [];
    if (breakBy) {
      var groups = uniq(c.rows.map(function (r) { return r[breakBy]; })).sort();
      var maxRows = c.mini ? 10 : 30;
      var perGrp = Math.max(2, Math.floor((maxRows - groups.length * (showSub ? 2 : 1) - (showGrand ? 1 : 0)) / Math.max(1, groups.length)));
      groups.forEach(function (gr) {
        var subRows = c.rows.filter(function (r) { return r[breakBy] === gr; });
        var items = agg(subRows, [e.x], e.y, fn).sort(function (p, q) { return q.v - p.v; }).slice(0, perGrp);
        if (c.tableCalc && c.tableCalc !== 'none' && window.SUITE_SEM) items = SUITE_SEM.applyTableCalc(items, c.tableCalc);
        rowsList.push({ type: 'section', label: disp(c.ds, breakBy, gr), count: subRows.length });
        items.forEach(function (it) { rowsList.push({ type: 'data', it: it, breakVal: gr }); });
        if (showSub) {
          var sv = window.SUITE_SEM ? SUITE_SEM.aggValues(subRows.map(function (r) { return r[e.y]; }), fn) : items.reduce(function (a, b) { return a + b.v; }, 0);
          rowsList.push({ type: 'subtotal', label: 'Subtotal · ' + disp(c.ds, breakBy, gr), v: sv });
        }
      });
      if (showGrand) {
        var gv = window.SUITE_SEM ? SUITE_SEM.aggValues(c.rows.map(function (r) { return r[e.y]; }), fn) : 0;
        rowsList.push({ type: 'grand', label: 'Grand Total', v: gv });
      }
    } else {
      var a = agg(c.rows, [e.x], e.y, fn);
      if (c.sort === 'small') a.sort(function (p, q) { return p.v - q.v; });
      else if (c.sort === 'name') a.sort(function (p, q) { return String(disp(c.ds, e.x, p.key[0])).localeCompare(String(disp(c.ds, e.x, q.key[0]))); });
      else a.sort(function (p, q) { return q.v - p.v; });
      a = a.slice(0, c.mini ? 8 : 24);
      if (c.tableCalc && c.tableCalc !== 'none' && window.SUITE_SEM) a = SUITE_SEM.applyTableCalc(a, c.tableCalc);
      rowsList = a.map(function (it) { return { type: 'data', it: it }; });
      if (to.grandTotal) {
        var gv2 = window.SUITE_SEM ? SUITE_SEM.aggValues(c.rows.map(function (r) { return r[e.y]; }), fn) : a.reduce(function (s, q) { return s + q.v; }, 0);
        rowsList.push({ type: 'grand', label: 'Grand Total', v: gv2 });
      }
    }
    var rh = (c.H - c.T - c.B) / Math.max(rowsList.length, 1);
    var dataVals = rowsList.filter(function (x) { return x.type === 'data'; }).map(function (x) { return Math.abs(x.it.v); });
    var mx = Math.max.apply(null, [1].concat(dataVals));
    var fNum = function (v) { return c.tcSuffix ? fmt(v) + c.tcSuffix : fmt(v, c.fx(e.y), c.ds, c.fmtCfg && c.fmtCfg.numFmt); };
    if (!c.mini) {
      el('text', { x: c.L, y: c.T - 8, class: 'axl' }, g, (breakBy ? lab(c.ds, breakBy) + ' › ' : '') + lab(c.ds, e.x));
      el('text', { x: c.W - c.Rm, y: c.T - 8, 'text-anchor': 'end', class: 'axl' }, g, lab(c.ds, e.y) + (c.tcLabel ? ' · ' + c.tcLabel : ''));
    }
    rowsList.forEach(function (row, i) {
      var y = c.T + i * rh;
      if (row.type === 'section') {
        el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: 'tbl-sec' }, g);
        if (!c.mini) el('text', { x: c.L + 6, y: y + rh * .68, class: 'tbl-secl' }, g, '▸ ' + row.label + ' (' + row.count + ' rows)');
        return;
      }
      if (row.type === 'subtotal' || row.type === 'grand') {
        el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: row.type === 'grand' ? 'tbl-grand' : 'tbl-sub' }, g);
        if (!c.mini) {
          el('text', { x: c.L + (row.type === 'grand' ? 6 : 14), y: y + rh * .68, class: 'tbl-totl' }, g, row.label);
          el('text', { x: c.W - c.Rm - 6, y: y + rh * .68, 'text-anchor': 'end', class: 'num tbl-totl' }, g, fNum(row.v));
        }
        return;
      }
      var q = row.it, dk = disp(c.ds, e.x, q.key[0]);
      el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: i % 2 ? 'zebra' : 'zebra0' }, g);
      var barW = Math.max(1, (c.W - c.L - c.Rm) * .35 * Math.abs(q.v) / mx);
      mark(el('rect', { x: c.W - c.Rm - barW, y: y + rh * .25, width: barW, height: Math.max(2, rh * .5), fill: c.cat[0], 'fill-opacity': .35, class: 'growx' }, g), c, { say: dk + ': ' + fNum(q.v), filt: [e.x, q.key[0]], rows: q.rows, v: q.v, m: e.y });
      if (!c.mini) { el('text', { x: c.L + (breakBy ? 18 : 8), y: y + rh * .66, class: 'ax' }, g, dk); el('text', { x: c.W - c.Rm - 6, y: y + rh * .66, 'text-anchor': 'end', class: 'num' }, g, fNum(q.v)); }
    });
  };

  draw.dotmap = function (g, c) {
    var e = c.enc, xf = e.x, yf = e.y; if (/lat/i.test(xf)) { xf = e.y; yf = e.x; }
    var keys = [xf, yf].concat(e.color ? [e.color] : []), pts = agg(c.rows, keys, e.size || xf, e.size ? c.fx(e.size).agg : 'mean');
    var geoLL = /lon/i.test(xf), xd = ext(pts.map(function (p) { return p.key[0]; })), yd = ext(pts.map(function (p) { return p.key[1]; }));
    var w = c.W - c.L - c.Rm, hh = c.H - c.T - c.B, k = Math.min(w / (xd[1] - xd[0]), hh / (yd[1] - yd[0])), ox = c.L + (w - k * (xd[1] - xd[0])) / 2, oy = c.T + (hh - k * (yd[1] - yd[0])) / 2;
    var X = function (v) { return ox + (v - xd[0]) * k; }, Y = geoLL || /lat/i.test(yf) ? function (v) { return oy + (yd[1] - v) * k; } : function (v) { return oy + (v - yd[0]) * k; };
    var sz = e.size ? scale([0, Math.max.apply(null, pts.map(function (p) { return p.v; }))], [c.mini ? 1 : 2, c.mini ? 7 : 30], 'sqrt') : function () { return c.mini ? 1.5 : 4; };
    var cats = e.color ? uniq(pts.map(function (p) { return p.key[2]; })) : [];
    el('rect', { x: ox, y: oy, width: k * (xd[1] - xd[0]), height: k * (yd[1] - yd[0]), class: 'cell', rx: 6 }, g);
    pts.sort(function (a, b) { return b.v - a.v; }).forEach(function (p) {
      var who = p.rows[0][e.detail] || (fieldsOf(c.ds).filter(function (f) { return f.kind === 'dim'; })[0] || {}).field;
      var name = e.detail ? p.rows[0][e.detail] : (who && p.rows[0][who]) || '';
      mark(el('circle', { cx: X(p.key[0]), cy: Y(p.key[1]), r: sz(p.v), fill: e.color ? c.cat[cats.indexOf(p.key[2]) % c.cat.length] : c.cat[0], 'fill-opacity': .7, class: 'pop' }, g), c,
        { say: name + (e.size ? ': ' + lab(c.ds, e.size) + ' ' + fmt(p.v) : ''), filt: e.color ? [e.color, p.key[2]] : null, rows: p.rows, v: p.v, m: e.size });
    });
    if (!c.mini && e.color) legend(g, c, cats);
  };

  /* views whose x is not time get a year: the latest, or the one the scrubber holds */
  function needsYear(ds, vizId, enc) {
    var t = fieldsOf(ds).filter(function (f) { return f.kind === 'time'; })[0];
    if (!t) return null;
    for (var k in enc) if (enc[k] === t.field) return null;
    if (vizId === 'tree' || vizId === 'treemap' || vizId === 'sunburst') return null;
    if (typeof (D[ds][0] || {})[t.field] !== 'number') return null;   /* dates: show them all, no scrubber */
    return t.field;
  }

  function render(svg, ds, vizId, enc, opts) {
    opts = opts || {};
    enc = fit(ds, vizId, enc) || fit(ds, 'table');
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var W = opts.W || svg.clientWidth || 800, H = opts.H || svg.clientHeight || 500;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    var all = D[ds] || [], rows = window.SUITE_SEM ? SUITE_SEM.applyAllFilters(ds, all, opts.filters || []) : all;
    if (!window.SUITE_SEM) (opts.filters || []).forEach(function (f) { rows = rows.filter(function (r) { return r[f[0]] === f[1]; }); });
    var tf = opts.pagesField || needsYear(ds, vizId, enc), yr = null;
    if (tf && all.length && all[0][tf] !== undefined) {
      var ts = times(all, tf);
      yr = opts.year != null && ts.indexOf(opts.year) >= 0 ? opts.year : ts[ts.length - 1];
      rows = rows.filter(function (r) { return r[tf] === yr; });
    }
    var mini = !!opts.mini, look = opts.look || 'desk';
    var fc = opts.fmtCfg || {}, palName = (fc.palette && fc.palette !== 'auto') ? fc.palette : look;
    var tcRow = opts.tableCalc && opts.tableCalc !== 'none' ? (R.table_calcs || []).filter(function (t) { return t.id === opts.tableCalc; })[0] : null;
    var clean = {}; for (var q in enc) if (enc[q] !== '-') clean[q] = enc[q];
    var pd = opts.pad, c = { ds: ds, enc: clean, rows: rows, allRows: all, W: W, H: H, mini: mini, k: 0, L: pd != null ? pd : mini ? 6 : 64, Rm: pd != null ? pd : mini ? 6 : 28, T: pd != null ? pd : mini ? 6 : 56, B: pd != null ? pd : mini ? 6 : 40,
      sort: opts.sort, sortBy: opts.sortBy, sortDir: opts.sortDir, tableCalc: opts.tableCalc, tcLabel: tcRow ? tcRow.short : '', tcSuffix: tcRow ? tcRow.suffix : '',
      fmtCfg: fc, tableOpts: opts.tableOpts, cat: palette(palName, 'cat'), seq: palette(palName, 'seq'), fx: function (f) { return fieldOf(ds, f) || {}; } };
    var g = el('g', { class: 'plot v-' + vizId }, svg);
    if (!rows.length) { el('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No rows left: clear a filter'); return { enc: enc, year: yr, timeField: tf, rows: [] }; }
    draw[vizId](g, c);
    return { enc: enc, year: yr, timeField: tf, rows: rows };
  }

  /* anything made of rows can be drawn by the same engine: a menu's options, a dataset's connections (Will, 2026-12-16) */
  function adopt(id, title, fields, rows) {
    R.fields = R.fields.filter(function (f) { return f.dataset !== id; }).concat(fields.map(function (f) { return Object.assign({ dataset: id, about: '', unit: '', synthetic: '0', source_field: '' }, f); }));
    R.datasets = R.datasets.filter(function (d) { return d.id !== id; }); R.datasets.push({ id: id, title: title, kind: 'view', hidden: '1', best_for: '' }); D[id] = rows;
  }
  window.SUITE = { R: R, D: D, adopt: adopt, render: render, fit: fit, fits: fits, fieldsOf: fieldsOf, fieldOf: fieldOf, byId: byId, times: times, fmt: fmt, disp: disp, slotsOf: slotsOf, agg: agg };
})();
