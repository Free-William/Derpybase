/* DERPYBase Studio suite: the tool on its own, built from rows (rows.js). Demos live in gallery.html.
   SUITE.draw(svg, dsId, vizId, enc, opts) is shared by the suite and the gallery thumbnails. */
(function () {
  'use strict';
  var R = window.SUITE_ROWS, D = {};
  window.SUITE_DATA = window.SUITE_DATA || {};
  function hydrate(k, t) {
    if (window.SUITE_SECURITY && SUITE_SECURITY.apply) SUITE_SECURITY.apply(k, t);
    window.SUITE_DATA[k] = t;
    D[k] = t.rows.map(function (r) { var o = {}; t.cols.forEach(function (c, i) { o[c] = r[i]; }); return o; });
    return D[k];
  }
  Object.keys(window.SUITE_DATA).forEach(function (k) { hydrate(k, window.SUITE_DATA[k]); });

  /* ---- lazy data & holds loader: paths come from each dataset object's observed data_chunk / holds_chunk rows ---- */
  var pending = {}, resolvers = {}, pendingHolds = {}, holdsResolvers = {}, holdsLoaded = {};
  function objAttr(id, attr) { var O = window.SUITE_OBJ; return O && O.X ? O.X.one('dataset:' + id, attr) : ''; }
  function chunkOf(id) { return objAttr(id, 'data_chunk'); }
  function holdsChunkOf(id) { return objAttr(id, 'holds_chunk'); }
  function chunkBytesOf(id) { return +objAttr(id, 'data_bytes') || 0; }
  function isLoaded(id) { return !id || !!D[id] || !chunkOf(id); }
  function relatedOf(id) {
    var out = [], seen = {};
    function add(x) { if (!x || seen[x]) return; if (byId('datasets', x) || D[x]) { seen[x] = 1; out.push(x); } }
    add(id);
    (R.sources || []).forEach(function (s) {
      var ts = String(s.tables || '').split('|').filter(Boolean);
      if (ts.indexOf(id) >= 0) ts.forEach(add);
    });
    var rels = window.SUITE_SEM ? SUITE_SEM.model('relations', id) : R.relations || [];
    rels.forEach(function (rel) {
      if (rel.left === id) add(rel.right);
      else if (rel.right === id) add(rel.left);
    });
    return out;
  }
  function expandIds(ids, only) {
    var list = Array.isArray(ids) ? ids : [ids], out = [], seen = {};
    list.forEach(function (id) {
      if (!id) return;
      (only ? [id] : relatedOf(id)).forEach(function (x) { if (!seen[x]) { seen[x] = 1; out.push(x); } });
    });
    return out;
  }
  function ready(ids, only) { return expandIds(ids, only).every(isLoaded); }
  function loadScript(src, onError) {
    var s = document.createElement('script');
    s.src = src; s.async = true;
    s.onload = function () { if (s.parentNode) s.parentNode.removeChild(s); };
    s.onerror = function () { if (s.parentNode) s.parentNode.removeChild(s); onError(new Error('failed to load ' + src)); };
    (document.head || document.documentElement).appendChild(s);
  }
  window.SUITE_LOAD_DATA = function (id, table) {
    var rows = hydrate(id, table);
    var res = resolvers[id]; delete resolvers[id]; delete pending[id];
    if (res) res.resolve(rows);
  };
  window.SUITE_LOAD_HOLDS = function (id, list) {
    R.holds = (R.holds || []).filter(function (x) { return x.dataset !== id; }).concat(list || []);
    holdsLoaded[id] = true;
    var res = holdsResolvers[id]; delete holdsResolvers[id]; delete pendingHolds[id];
    if (res) res.resolve(list || []);
  };
  function loadOne(id) {
    if (isLoaded(id)) return Promise.resolve(D[id] || []);
    if (pending[id]) return pending[id];
    var src = chunkOf(id);
    if (!src) return Promise.resolve(D[id] || []);
    pending[id] = new Promise(function (resolve, reject) {
      resolvers[id] = { resolve: resolve, reject: reject };
      loadScript(src, function (err) { delete resolvers[id]; delete pending[id]; reject(err); });
    });
    return pending[id];
  }
  function load(ids, opts) {
    var list = expandIds(ids, opts && opts.only);
    if (list.every(isLoaded)) return Promise.resolve(list);
    return Promise.all(list.map(loadOne)).then(function () { return list; });
  }
  function prefetch(id) { if (id && !ready(id)) load(id).catch(function () { }); }
  function loadAll() { return Promise.all(R.datasets.map(function (d) { return loadOne(d.id); })); }
  function loadHolds(id) {
    if (!id || holdsLoaded[id]) return Promise.resolve((R.holds || []).filter(function (x) { return x.dataset === id; }));
    var src = holdsChunkOf(id);
    if (!src) { holdsLoaded[id] = true; return Promise.resolve((R.holds || []).filter(function (x) { return x.dataset === id; })); }
    if (pendingHolds[id]) return pendingHolds[id];
    pendingHolds[id] = new Promise(function (resolve, reject) {
      holdsResolvers[id] = { resolve: resolve, reject: reject };
      loadScript(src, function (err) { delete holdsResolvers[id]; delete pendingHolds[id]; reject(err); });
    });
    return pendingHolds[id];
  }
  function loaded() { return R.datasets.filter(function (d) { return !!D[d.id] && !!chunkOf(d.id); }).map(function (d) { return d.id; }); }
  function lazyStats() {
    var ship = R.datasets.filter(function (d) { return !!chunkOf(d.id); });
    var on = ship.filter(function (d) { return !!D[d.id]; });
    return { loaded: on.map(function (d) { return d.id; }), total: ship.length,
      loadedBytes: on.reduce(function (s, d) { return s + chunkBytesOf(d.id); }, 0),
      totalBytes: ship.reduce(function (s, d) { return s + chunkBytesOf(d.id); }, 0),
      holdsLoaded: Object.keys(holdsLoaded).filter(function (k) { return !!holdsChunkOf(k); }) };
  }
  var NS = 'http://www.w3.org/2000/svg';
  var hooks = { aggs: {}, fmtOf: null };   /* the semantic layer (semantic.js) adds aggregations and number formats from rows */
  var byId = function (t, id) { return R[t].filter(function (r) { return r.id === id; })[0]; };
  var rule = function (k, d) { var r = (R.rules || []).filter(function (x) { return x.rule === k; })[0]; return r ? r.value : d; };   /* rows/rules.csv: one lookup for every module */
  /* a dataset's fields are what it contains (rel:in read backwards, SUITE_OBJ.follow); fields that are not shipped
     objects (your own file's, or a person's own calculations) still come by their dataset column */
  var dict = function () { return Object.create(null); };
  var isNum = function (v) { return typeof v === 'number' && isFinite(v); };
  var cmpVal = function (a, b) { return typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), undefined, { numeric: true }); };
  function isAdditiveAgg(fn) {
    if (!fn || String(fn).indexOf('calc:') === 0) return false;
    var r = (R.aggregations || []).filter(function (x) { return x.id === fn; })[0];
    return r && r.additive !== undefined ? r.additive === '1' : (fn === 'sum' || fn === 'count');
  }
  var fieldsOf = function (ds) {
    var O = window.SUITE_OBJ, has = dict();
    if (O) O.follow('dataset:' + ds, 'contains').forEach(function (e) { has[e] = 1; });
    return R.fields.filter(function (f) { return f._e ? !!has[f._e] : f.dataset === ds; });
  };
  var fieldOf = function (ds, name) { return fieldsOf(ds).filter(function (f) { return f.field === name; })[0]; };
  var uniq = function (a) { var s = dict(), o = []; a.forEach(function (v) { var k = (v === null ? 'null' : typeof v) + '\u0001' + String(v); if (!s[k]) { s[k] = 1; o.push(v); } }); return o; };
  var fmt0 = function (v) {
    if (typeof v !== 'number') return String(v);
    var a = Math.abs(v);
    if (a >= 1e9) return (v / 1e9).toFixed(1) + 'B'; if (a >= 1e6) return (v / 1e6).toFixed(1) + 'M';
    if (a >= 1e4) return (v / 1e3).toFixed(0) + 'k'; if (a >= 100) return Math.round(v).toLocaleString();
    return (Math.round(v * 100) / 100).toString();
  };
  var fmtPlain = function (v) { if (typeof v === 'number' && window.SUITE_FMT) { var q = window.SUITE_FMT(v, true); if (q != null) return q; } return fmt0(v); };
  var fmt = function (v) { if (typeof v === 'number' && window.SUITE_FMT) { var q = window.SUITE_FMT(v); if (q != null) return q; } return fmt0(v); };   /* views.js: the person's number format (rows/formats.csv) */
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
  function fit(ds, vizId, given, opts) {
    var viz = byId('viz', vizId), fs = fieldsOf(ds), used = {}, enc = {};
    var slots = slotsOf(viz);
    given = given || {};
    for (var k in given) {
      var slot = slots.find(function (s) { return s.slot === k; });
      if (!slot) continue; // a different view's shelves cannot reserve fields
      if (given[k] === '-' && slot.opt) { enc[k] = '-'; continue; }
      var gp = String(given[k]).split(',');
      if ((!slot.many && gp.length > 1) || !gp.every(function (x) {
        var f = fieldOf(ds, x);
        return f && slot.kinds.indexOf(f.kind) >= 0;
      })) {
        // Saved shelves can be stale after switching views. Narrow needs an exact match.
        if (opts && opts.strict) return null;
        continue;
      }
      enc[k] = given[k];
      gp.forEach(function (x) { used[x] = 1; });
    }
    if (viz.grains) { var gk = ((R.grains || []).filter(function (g) { return g.dataset === ds; })[0] || {}).grain_kind; if (gk && viz.grains.split('|').indexOf(gk) < 0) return null; }   /* objects.csv viz grains: e.g. network only at pair grain */
    var ok = true;
    slots.forEach(function (s) {
      if (enc[s.slot]) return;
      var cand = fs.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0 && !used[f.field]; }).sort(function (a, b) { return s.kinds.indexOf(a.kind) - s.kinds.indexOf(b.kind); });
      if (s.slot === 'color' && D[ds] && s.kinds.indexOf('measure') < 0) { var cm = +rule('colour_auto_max') || 12; cand = cand.filter(function (f) { return distinctN(ds, f.field) <= cm; }); }   /* an automatic colour fills itself only with a field a legend can name (rules.csv colour_auto_max) */
      if (s.many) { if (cand.length) { enc[s.slot] = cand.map(function (f) { return f.field; }).join(','); cand.forEach(function (f) { used[f.field] = 1; }); } else ok = false; return; }
      if (cand.length) { enc[s.slot] = cand[0].field; used[cand[0].field] = 1; } else if (!s.opt) ok = false;
    });
    return ok ? enc : null;
  }
  var dn = dict();
  function distinctN(ds, f) { var rev = (window.SUITE && window.SUITE.rev) || 0, k = rev + '\u0001' + ds + '\u0001' + f; if (dn[k] == null) { var o = dict(), n = 0; (D[ds] || []).forEach(function (r) { var v = r[f]; if (!o[v]) { o[v] = 1; n++; } }); dn[k] = n; } return dn[k]; }
  function fits(ds) {
    var best = (byId('datasets', ds).best_for || '').split('|');
    return R.viz.filter(function (v) { return fit(ds, v.id); })
      .sort(function (a, b) { var ia = best.indexOf(a.id), ib = best.indexOf(b.id); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
  }

  /* ---- data helpers ---- */
  /* the row engine: one object per row, a text key per group. It is the reference every faster engine is checked against */
  function groupRows(rows, keys, m) {
    var g = dict(), order = [];
    rows.forEach(function (r) {
      var k = keys.map(function (x) { return r[x]; }).join('\u0001');
      if (!g[k]) { g[k] = { key: keys.map(function (x) { return r[x]; }), s: 0, n: 0, rows: [] }; order.push(k); }
      if (isNum(r[m])) { g[k].s += r[m]; g[k].n++; } g[k].rows.push(r);
    });
    return order.map(function (k) { return g[k]; });
  }
  /* ../engines: on big rows the grouping and adding up runs in WebAssembly (or typed arrays), checked against groupRows
     the first time on each dataset; anything it can't do exactly, groupRows answers (rows/engines.csv, policy.csv) */
  var group = window.DERPY_ENGINES ? window.DERPY_ENGINES.wrapGroup(groupRows) : groupRows;
  function agg(rows, keys, m, fn) {
    /* o.empty: a group with no values at all has no mean or sum (drums have no pitch). It stays 0 for the views that stack or
       total, and the line, table and filters leave it out, as Tableau skips a null */
    return group(rows, keys, m).map(function (o) { var x = hooks.aggs[fn], raw = x ? x(o.rows, m) : null; o.v = x ? (raw == null ? 0 : raw) : fn === 'mean' ? (o.n ? o.s / o.n : 0) : o.s; o.empty = x ? raw == null : !o.n; return o; });
  }
  /* R7-01: rankings and flows add a measure up, except an aggregate calculation, which is only ever worked out over a group's rows */
  function addUp(fn) { return String(fn).indexOf('calc:') === 0 ? fn : 'sum'; }
  function hasTime(v) { return v != null && v !== ''; }
  function times(rows, t) { return uniq(rows.map(function (r) { return r[t]; }).filter(hasTime)).sort(function (a, b) { return typeof a === 'number' ? a - b : (a < b ? -1 : a > b ? 1 : 0); }); }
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
  /* Math.min and Math.max of a list, with their exact answers (NaN if any value isn't a number, [Infinity, -Infinity] when empty), as a loop:
     Math.min.apply runs out of stack past ~120k values, and a file of a million rows is ordinary now (../engines tiers) */
  function minmax(vals) { var lo = Infinity, hi = -Infinity; for (var i = 0; i < vals.length; i++) { var v = +vals[i]; if (v !== v) return [NaN, NaN]; if (v < lo) lo = v; if (v > hi) hi = v; } return [lo, hi]; }
  function ext(vals, zero) { var mm = minmax(vals), lo = mm[0], hi = mm[1]; if (zero) lo = Math.min(0, lo); if (lo === hi) hi = lo + 1; return [lo, hi]; }

  /* ---- marks carry their own description, so hover and keyboard can say what each is ---- */
  function mark(node, ctx, info) { node.setAttribute('class', (node.getAttribute('class') || '') + ' mk'); node.__info = info; node.setAttribute('tabindex', ctx.mini ? -1 : 0); node.setAttribute('aria-label', info.say); node.style.setProperty('--i', Math.min(ctx.k++, 60)); return node; }
  /* r6 text fitting (exports draw text at 18 px, so the old character-count guesses were too small). A width is measured in the svg's own font; a detached or
     unlaid-out svg answers 0, and a per-character estimate stands in. clip cuts with an ellipsis, wrap breaks at spaces into tspans (at most `lines`), spreadY pushes
     labels that sit on one another apart vertically (line ends, flow sources). */
  function tw(t, est) { var w = 0; try { w = t.getComputedTextLength(); } catch (e) { /* not laid out */ } return w > 0 ? w : String(t.textContent).length * (est || 7); }
  function clip(t, maxw) { var s0 = String(t.textContent); if (s0.length * 12 < maxw || tw(t) <= maxw) return t; t.setAttribute('data-full', s0); for (var n = s0.length - 1; n > 1; n--) { t.textContent = s0.slice(0, n) + '…'; if (tw(t) <= maxw) break; } return t; }
  function wrap(t, maxw, lines, lh) {
    var s0 = String(t.textContent); if (tw(t) <= maxw) return t; var words = s0.split(/\s+/), out = [], cur = '';
    words.forEach(function (w) { var tryl = cur ? cur + ' ' + w : w; t.textContent = tryl; if (cur && tw(t) > maxw) { out.push(cur); cur = w; } else cur = tryl; }); out.push(cur);
    if (out.length > lines) { out = out.slice(0, lines - 1).concat([out.slice(lines - 1).join(' ')]); }
    var x = t.getAttribute('x'); t.textContent = '';
    out.forEach(function (ln, i) {
      var ts = document.createElementNS('http://www.w3.org/2000/svg', 'tspan'); ts.setAttribute('x', x); if (i) ts.setAttribute('dy', lh || '1.1em'); ts.textContent = ln; t.appendChild(ts);
      for (var n = ln.length - 1; n > 1 && tw(ts) > maxw; n--) ts.textContent = ln.slice(0, n) + '\u2026';   /* one word too long for the width: cut it */
    });
    t.setAttribute('data-full', s0); return t;
  }
  function spreadY(ts, lh, lo, hi) {   /* ts: text elements with a y attribute (a wrapped one is several lines tall); pushed apart so no two touch, kept between lo and hi */
    var a = ts.map(function (t) { return { t: t, y: +t.getAttribute('y'), h: lh * Math.max(1, t.querySelectorAll('tspan').length) }; }).sort(function (p, q) { return p.y - q.y; }), i;
    for (i = 1; i < a.length; i++) if (a[i].y < a[i - 1].y + a[i - 1].h) a[i].y = a[i - 1].y + a[i - 1].h;
    if (a.length && a[a.length - 1].y + a[a.length - 1].h - lh > hi) { a[a.length - 1].y = hi - a[a.length - 1].h + lh; for (i = a.length - 2; i >= 0; i--) if (a[i].y + a[i].h > a[i + 1].y) a[i].y = a[i + 1].y - a[i].h; }
    a.forEach(function (o) { o.t.setAttribute('y', Math.max(lo, o.y)); [].slice.call(o.t.querySelectorAll('tspan')).forEach(function (ts) { ts.removeAttribute('y'); }); });
  }
  /* a row of column or tick labels, one per cell `sp` pixels apart: each wraps onto up to two lines inside its cell, and any that still touch a neighbour are thinned
     (every second, third... one stays) so a header row never prints one label over another */
  function fitRow(ts, sp) {
    ts = ts.filter(function (t) { return t.parentNode; }); if (ts.length < 2) return;
    ts.forEach(function (t) { wrap(t, Math.max(30, sp - 8), 2, '1em'); });
    var box = function (t) { try { return t.getBBox(); } catch (e) { return { x: 0, width: 0 }; } }, hit = function (a, b) { var p = box(a), q = box(b); return p.x < q.x + q.width + 4 && q.x < p.x + p.width + 4; };
    for (var step = 1; step < ts.length; step++) {
      var kept = ts.filter(function (t, i) { return i % step === 0; }), bad = false; for (var i = 1; i < kept.length; i++) if (hit(kept[i - 1], kept[i])) { bad = true; break; }
      if (!bad) { ts.forEach(function (t) { if (kept.indexOf(t) < 0) t.remove(); }); return; }
    }
  }
  function axes(g, ctx, x, y, xl, yl, xs, ys) {
    if (ctx.mini) return;
    var a = el('g', { class: 'ax' }, g);
    (ys || []).forEach(function (t) { el('line', { x1: ctx.L, x2: ctx.W - ctx.Rm, y1: y(t), y2: y(t), class: 'grid' }, a); el('text', { x: ctx.L - 6, y: y(t) + 4, 'text-anchor': 'end' }, a, (ctx.fy || fmt)(t)); });
    var xts = (xs || []).map(function (t) { return el('text', { x: x(t), y: ctx.H - ctx.B + (ctx.big ? 22 : 16), 'text-anchor': 'middle' }, a, (ctx.fxx || fmt)(t)); });
    if (ctx.big && xts.length > 1) fitRow(xts, Math.min.apply(null, (xs || []).slice(1).map(function (t, i) { return Math.abs(x(t) - x(xs[i])); })));   /* r6: exports only; the screen's own labels have room */
    el('text', { x: ctx.W - ctx.Rm, y: ctx.H - 6, 'text-anchor': 'end', class: 'axl' }, a, xl);
    el('text', { x: 8, y: ctx.T - (ctx.big ? 18 : 10), class: 'axl' }, a, yl);
  }
  function lab(ds, f) { var d = fieldOf(ds, f); return d ? d.label + (d.unit ? ' (' + d.unit + ')' : '') : f; }

  /* view options from views.js (table calculation, axis range, colour list); each is a tiny hook, the drawing stays here */
  function rng(c, d) { d = d.slice(); if (c.axis) { if (c.axis.min != null) d[0] = c.axis.min; if (c.axis.max != null) d[1] = c.axis.max; if (d[0] === d[1]) d[1] = d[0] + 1; } return d; }
  function ylab(c, m) { return (c.calc ? c.calc.label + ' of ' : '') + lab(c.ds, m); }
  /* JD-VW06: by name either way, or by any field either way: a measure by its total per bar, anything else by its first value per bar */
  function sortBars(c, tot, dim, so) {
    var nm = function (a, b) { return String(a.key[0]).localeCompare(String(b.key[0]), undefined, { numeric: true }); };
    if (so === 'name') return tot.sort(nm);
    if (so === 'namedesc') return tot.sort(function (a, b) { return nm(b, a); });
    var by = /^by:/.test(so) ? so.split(':') : null; if (!by || !fieldOf(c.ds, by[1])) return tot;
    var sf = by[1], dir = by[2] === 'desc' ? -1 : 1, sv = dict();
    if (fieldOf(c.ds, sf).kind === 'measure') agg(c.rows, [dim], sf, c.fx(sf).agg).forEach(function (t) { if (!t.empty) sv[t.key[0]] = t.v; });
    else c.rows.forEach(function (r) { var k = r[dim], v = r[sf]; if (v == null || v === '') return; if (!(k in sv) || String(v).localeCompare(String(sv[k]), undefined, { numeric: true }) < 0) sv[k] = v; });
    var cv = function (x, y) { if (x == null) return y == null ? 0 : 1; if (y == null) return -1; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true })) * dir; };
    return tot.sort(function (a, b) { return cv(sv[a.key[0]], sv[b.key[0]]) || nm(a, b); });
  }
  function sortGroups(c, tot, dim, so) {
    if (c.fx(dim).kind === 'time') return tot.sort(function (a, b) { return cmpVal(a.key[0], b.key[0]); });
    if (so === 'small') return tot.sort(function (a, b) { return a.v - b.v; });
    if (so === 'big' || !so) return tot.sort(function (a, b) { return b.v - a.v; });
    return sortBars(c, tot, dim, so);
  }
  var draw = {};
  draw.bar = function (g, c) {
    var e = c.enc, dim = e.x, m = e.y, fn = c.fx(m).agg, col = e.color;
    var so = c.sort || 'big', allTot = agg(c.rows, [dim], m, fn).filter(function (t) { return !t.empty; });
    sortGroups(c, allTot, dim, so);
    if (c.calc) { col = null; c.calc.run(allTot); }   /* table calcs (pct, rank, running...) compute over all non-empty bars before top-30 truncation */
    var tot = allTot.slice(0, 30);
    var keys = tot.map(function (t) { return t.key[0]; }), cats = col ? uniq(c.rows.map(function (r) { return r[col]; })) : [null];
    var grouped = !!(col && !isAdditiveAgg(fn)), gm;
    if (grouped) {
      var kset = dict(); keys.forEach(function (k) { kset[k] = 1; });
      gm = agg(c.rows.filter(function (r) { return !!kset[r[dim]]; }), [dim, col], m, fn).filter(function (t) { return !t.empty; }).map(function (t) { return t.v; });
    } else if (col) {
      var pos = dict(), neg = dict(), kset2 = dict(); keys.forEach(function (k) { kset2[k] = 1; pos[k] = 0; neg[k] = 0; });
      agg(c.rows.filter(function (r) { return !!kset2[r[dim]]; }), [dim, col], m, fn).forEach(function (t) { if (t.empty) return; if (t.v >= 0) pos[t.key[0]] += t.v; else neg[t.key[0]] += t.v; });
      gm = []; keys.forEach(function (k) { gm.push(pos[k], neg[k]); });
    } else gm = tot.map(function (t) { return t.v; }).concat(c.calc ? [0] : []);
    if (!gm.length) gm = [0];
    var bw = (c.W - c.L - c.Rm) / Math.max(1, keys.length), y = scale(rng(c, ext(gm, true)), [c.H - c.B, c.T]);
    c.catList = col ? cats : null;
    axes(g, c, function (k) { return c.L + bw * (keys.indexOf(k) + .5); }, y, lab(c.ds, dim), ylab(c, m), keys.length <= 14 ? keys : [], y.ticks(5));
    keys.forEach(function (k, i) {
      var posBase = 0, negBase = 0;
      cats.forEach(function (ct, j) {
        var rs = c.rows.filter(function (r) { return r[dim] === k && (!col || r[col] === ct); });
        if (!rs.length) return;
        var seg = c.calc ? tot[i] : agg(rs, [dim], m, fn)[0];
        if (!c.calc && seg.empty) return;
        var v = seg.v, gw = bw * .76 / cats.length;
        var y0, y1;
        if (grouped) { y0 = y(0); y1 = y(v); }
        else if (v >= 0) { y0 = y(posBase); y1 = y(posBase + v); posBase += v; }
        else { y0 = y(negBase); y1 = y(negBase + v); negBase += v; }
        mark(el('rect', { x: c.L + bw * i + bw * .12 + (grouped ? gw * j : 0), width: grouped ? Math.max(.5, gw - 1) : bw * .76, y: Math.min(y0, y1), height: Math.abs(y0 - y1), fill: c.cat[j % c.cat.length], class: 'grow' }, g), c,
          { say: k + (col ? ', ' + (ct === '' || ct == null ? '(blank)' : ct) : '') + ': ' + c.fy(v), filt: [dim, k], rows: rs, v: v, m: m, cat: col ? ct : undefined });
      });
    });
  };
  function series(c, calc) {
    var e = c.enc, t = e.x, m = e.y, col = e.color, fn = c.fx(m).agg;
    // Use the axis population for both the legend and the plotted points.
    var dated = c.rows.filter(function (r) { return hasTime(r[t]); });
    var cats = col ? uniq(dated.map(function (r) { return r[col]; })) : ['All'], s_ts = times(dated, t);
    if (cats.length > 12) cats = agg(dated, [col], m, addUp(fn)).sort(function (a, b) { return b.v - a.v; }).slice(0, 12).map(function (a) { return a.key[0]; });
    c.catList = col ? cats : null;
    return { t: t, m: m, col: col, ts: s_ts, cats: cats, pts: cats.map(function (ct) {
      var rs = col ? dated.filter(function (r) { return r[col] === ct; }) : dated;
      var ps = agg(rs, [t], m, fn).filter(function (p) { return !p.empty; }).sort(function (a, b) { return s_ts.indexOf(a.key[0]) - s_ts.indexOf(b.key[0]); });   /* a time with no values is left out, not drawn as 0 */
      if (calc && c.calc) c.calc.run(ps);
      return ps;
    }) };
  }
  draw.line = function (g, c) {
    var s = series(c, true), all = [].concat.apply([], s.pts).map(function (p) { return p.v; });
    if (!all.length) { el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No values for ' + lab(c.ds, s.m)); return; }
    var x = tscale(s.ts, [c.L, c.W - c.Rm]), y = scale(rng(c, ext(all, c.fx(s.m).agg === 'sum' && !c.calc)), [c.H - c.B, c.T]);
    axes(g, c, x, y, lab(c.ds, s.t), ylab(c, s.m), tticks(s.ts), y.ticks(5)); var ends = [];
    s.pts.forEach(function (ps, j) {
      if (!ps.length) return;
      var d = ps.map(function (p, i) { return (i ? 'L' : 'M') + x(p.key[0]).toFixed(1) + ',' + y(p.v).toFixed(1); }).join('');
      mark(el('path', { d: d, fill: 'none', stroke: c.cat[j % c.cat.length], 'stroke-width': c.mini ? 1.6 : 2.6, class: 'draw', 'stroke-linejoin': 'round' }, g), c,
        { say: s.cats[j] + ': ' + c.fy(ps[0].v) + ' to ' + c.fy(ps[ps.length - 1].v), filt: s.col ? [s.col, s.cats[j]] : null, rows: [], v: ps[ps.length - 1].v, m: s.m, cat: s.col ? s.cats[j] : undefined,
          pts: ps.map(function (p) { return { x: x(p.key[0]), y: y(p.v), v: p.v, k: p.key[0] }; }) });   /* R7-05: the points, so value labels can be written on a line */
      if (!c.mini && s.cats.length <= 8) { var et = el('text', { x: x(ps[ps.length - 1].key[0]) + 6, y: y(ps[ps.length - 1].v) + 4, fill: c.cat[j % c.cat.length], class: 'endl' }, g, s.cats[j]); ends.push(et); if (c.big) wrap(et, Math.max(c.Rm - 12, 120), 2, '1em'); }   /* r6: long names wrap in the right margin */
    });
    if (ends.length > 1) spreadY(ends, c.big ? 20 : 14, c.T, c.H - c.B);   /* r6: two lines that finish close together keep their names apart */
  };
  draw.area = function (g, c) {
    var s = series(c);
    if (!s.ts.length) { el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No values for ' + lab(c.ds, s.m)); return; }
    var stack = s.ts.map(function () { return 0; }), tops = [];
    s.pts.forEach(function (ps) { var byT = dict(); ps.forEach(function (p) { byT[p.key[0]] = p.v; }); tops.push(s.ts.map(function (t, i) { var lo = stack[i]; stack[i] += byT[t] || 0; return [lo, stack[i]]; })); });
    var x = tscale(s.ts, [c.L, c.W - c.Rm]), y = scale([0, Math.max.apply(null, stack)], [c.H - c.B, c.T]);
    axes(g, c, x, y, lab(c.ds, s.t), lab(c.ds, s.m), tticks(s.ts), y.ticks(5));
    tops.forEach(function (band, j) {
      var up = band.map(function (b, i) { return x(s.ts[i]).toFixed(1) + ',' + y(b[1]).toFixed(1); }), dn = band.map(function (b, i) { return x(s.ts[i]).toFixed(1) + ',' + y(b[0]).toFixed(1); }).reverse();
      mark(el('path', { d: 'M' + up.join('L') + 'L' + dn.join('L') + 'Z', fill: c.cat[j % c.cat.length], 'fill-opacity': .9, class: c.mini ? 'fade' : 'fade areaband' }, g), c,
        { say: s.cats[j] + ': ' + c.fy(band[band.length - 1][1] - band[band.length - 1][0]) + ' in ' + s.ts[s.ts.length - 1], filt: [s.col, s.cats[j]], rows: [], v: band[band.length - 1][1] - band[band.length - 1][0], m: s.m, cat: s.cats[j], series: band.map(function (b, i) { return { k: s.ts[i], v: b[1] - b[0] }; }) });   /* R8-05: every period, for the numbers export */
    });
  };
  draw.small = function (g, c) {
    var s = series(c, true), n = s.cats.length, cols = Math.ceil(Math.sqrt(n * (c.W / c.H))), rowsN = Math.ceil(n / cols);
    var cw = (c.W - c.L / 2) / cols, ch = (c.H - c.T) / rowsN, all = [].concat.apply([], s.pts).map(function (p) { return p.v; });
    if (!all.length) { el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No values for ' + lab(c.ds, s.m)); return; }
    var yd = ext(all, false);
    s.pts.forEach(function (ps, j) {
      var ox = c.L / 2 + (j % cols) * cw, oy = c.T + Math.floor(j / cols) * ch;
      var x = tscale(s.ts, [ox + 8, ox + cw - 10]), y = scale(yd, [oy + ch - 18, oy + 16]);
      el('rect', { x: ox + 2, y: oy + 2, width: cw - 6, height: ch - 6, class: 'cell' }, g);
      if (!c.mini) el('text', { x: ox + 10, y: oy + 14, class: 'endl', fill: c.cat[j % c.cat.length] }, g, s.cats[j]);
      if (!ps.length) return;
      var d = ps.map(function (p, i) { return (i ? 'L' : 'M') + x(p.key[0]).toFixed(1) + ',' + y(p.v).toFixed(1); }).join('');
      mark(el('path', { d: d, fill: 'none', stroke: c.cat[j % c.cat.length], 'stroke-width': c.mini ? 1.2 : 2.2, class: 'draw' }, g), c,
        { say: s.cats[j] + ': ' + c.fy(ps[0].v) + ' to ' + c.fy(ps[ps.length - 1].v), filt: [s.col, s.cats[j]], rows: [], v: ps[ps.length - 1].v, m: s.m, cat: s.cats[j], pts: ps.map(function (p) { return { x: x(p.key[0]), y: y(p.v), v: p.v, k: p.key[0] }; }) });
    });
  };
  draw.heat = function (g, c) {
    var e = c.enc, xs = uniq(c.rows.map(function (r) { return r[e.x]; })).sort(function (a, b) { return a < b ? -1 : 1; }), ys = uniq(c.rows.map(function (r) { return r[e.y]; })).sort(function (a, b) { return a < b ? -1 : a > b ? 1 : 0; });
    if (xs.length > 60) xs = xs.slice(-60);
    if (ys.length > 30) { var top = agg(c.rows, [e.y], e.color, addUp(c.fx(e.color).agg)).sort(function (a, b) { return b.v - a.v; }).slice(0, 30).map(function (a) { return a.key[0]; }); ys = ys.filter(function (v) { return top.indexOf(v) >= 0; }); }
    var cells = agg(c.rows.filter(function (r) { return xs.indexOf(r[e.x]) >= 0 && ys.indexOf(r[e.y]) >= 0; }), [e.x, e.y], e.color, c.fx(e.color).agg), d = ext(cells.map(function (q) { return q.v; }));
    c.seqRange = d; c.fy2 = c.ff(e.color);
    var L = c.mini ? 4 : c.L + 40, cw = (c.W - L - c.Rm) / xs.length, ch = (c.H - c.T - c.B) / ys.length;
    if (!c.mini) {
      ys.forEach(function (v, i) { el('text', { x: L - 6, y: c.T + ch * (i + .5) + 4, 'text-anchor': 'end', class: 'ax' }, g, v); });
      var hx = []; xs.forEach(function (v, i) { if (xs.length <= 14 || i % Math.ceil(xs.length / 10) === 0) hx.push(el('text', { x: L + cw * (i + .5), y: c.H - c.B + (c.big ? 22 : 16), 'text-anchor': 'middle', class: 'ax' }, g, v)); });
      if (c.big) fitRow(hx, cw * Math.max(1, xs.length <= 14 ? 1 : Math.ceil(xs.length / 10)));   /* r6: long category names wrap inside their column in exports */
      el('text', { x: c.W - c.Rm, y: c.H - 6, 'text-anchor': 'end', class: 'axl' }, g, lab(c.ds, e.x) + '  ·  colour: ' + lab(c.ds, e.color));
    }
    cells.forEach(function (q) {
      var i = xs.indexOf(q.key[0]), j = ys.indexOf(q.key[1]);
      mark(el('rect', { x: L + cw * i + 1, y: c.T + ch * j + 1, width: Math.max(.5, cw - 2), height: Math.max(.5, ch - 2), rx: c.mini ? 1 : 3, fill: lerpColor(c.seq, (q.v - d[0]) / (d[1] - d[0])), class: 'fade' }, g), c,
        { say: q.key[0] + ' × ' + q.key[1] + ': ' + c.ff(e.color)(q.v), filt: [e.y, q.key[1]], rows: q.rows, v: q.v, m: e.color });
    });
  };
  function dots(g, c, withSize) {
    var e = c.enc, rows = c.rows.filter(function (r) { return typeof r[e.x] === 'number' && typeof r[e.y] === 'number'; });
    if (window.SUITE_BIGDOTS && SUITE_BIGDOTS.wants(rows.length)) return SUITE_BIGDOTS.draw(g, c, rows, withSize);   /* ../engines: GPU or density dots past rows/engines.csv draw min_n, thumbnails too */
    var sz = withSize ? scale([0, minmax(c.allRows.map(function (r) { return r[e.size] || 0; }))[1]], [c.mini ? 1 : 2, c.mini ? 9 : 38], 'sqrt') : null;
    /* the biggest bubble stays inside the plot: drawn at the edge, it covered the axis numbers (the contrast test, gpu-marks r2) */
    var pad = withSize ? Math.min(sz(minmax(rows.map(function (r) { return r[e.size] || 0; }))[1]), (c.W - c.L - c.Rm) / 6, (c.H - c.T - c.B) / 6) : 0;
    var fx = c.fx(e.x), fy = c.fx(e.y), x = scale(ext(rows.map(function (r) { return r[e.x]; }), false), [c.L + pad, c.W - c.Rm - pad], fx.scale), y = scale(rng(c, ext(rows.map(function (r) { return r[e.y]; }), false)), [c.H - c.B - pad, c.T + pad], fy.scale);
    var cats = e.color ? uniq(c.allRows.map(function (r) { return r[e.color]; })) : [];
    axes(g, c, x, y, lab(c.ds, e.x), lab(c.ds, e.y), x.ticks(6), y.ticks(5));
    rows.slice().sort(function (a, b) { return withSize ? b[e.size] - a[e.size] : 0; }).forEach(function (r) {
      var id = e.detail ? r[e.detail] : '';
      mark(el('circle', { cx: x(r[e.x]), cy: y(r[e.y]), r: withSize ? sz(r[e.size]) : (c.mini ? 1.6 : 4.5), fill: e.color ? c.cat[cats.indexOf(r[e.color]) % c.cat.length] : c.cat[0], 'fill-opacity': .8, class: 'pop', 'data-k': id }, g), c,
        { say: (id ? id + ': ' : '') + lab(c.ds, e.x) + ' ' + c.fxx(r[e.x]) + ', ' + lab(c.ds, e.y) + ' ' + c.fy(r[e.y]) + (withSize ? ', ' + lab(c.ds, e.size) + ' ' + c.ff(e.size)(r[e.size]) : ''), filt: e.color ? [e.color, r[e.color]] : (e.detail ? [e.detail, r[e.detail]] : null), rows: [r], v: r[e.y], m: e.y, cat: e.color ? r[e.color] : undefined });
    });
    c.catList = e.color ? cats : null;
    if (!c.mini && e.color) legend(g, c, cats);
  }
  function legend(g, c, cats) {   /* r6: its own row above the plot (the y-axis title sits below it), each entry as wide as its measured text, and "+N more" when the row is full */
    var lg = el('g', { class: 'legend' }, g), x = c.L + 4, y = c.T - (c.big ? 44 : 30), lim = c.W - c.Rm - (c.big ? 70 : 0), n = 0, full = false;
    cats.slice(0, 10).forEach(function (ct, j) {
      if (full) return; var it = el('g', { class: 'legit', 'data-cat': String(ct), tabindex: c.mini ? -1 : 0, role: 'button', 'aria-label': 'Highlight ' + ct }, lg), dot = el('circle', { cx: x + 5, cy: y - 4, r: 5, fill: c.cat[j % c.cat.length] }, it), t = el('text', { x: x + 14, y: y }, it, ct === '' || ct == null ? '(blank)' : ct), w = tw(t, 7);   /* a blank category still says what it is */
      if (n && x + 14 + w > lim) { it.remove(); full = true; return; } x += 24 + w; n++;
      it.__cat = ct; it.addEventListener('click', function (e) { e.stopPropagation(); legendPick(g, ct, it); }); it.addEventListener('pointerdown', function (e) { e.stopPropagation(); }); it.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); legendPick(g, ct, it); } });   /* R7-07: a legend entry highlights its marks */
    });
    if (n < cats.length) el('text', { x: x + 4, y: y, class: 'axl' }, lg, '+' + (cats.length - n) + ' more');
  }
  /* R7-07: clicking a legend entry lights that category's marks and dims the rest; clicking it again (or another view) clears it */
  function legendPick(g, ct, it) {
    var on = it.classList.contains('on'), svg = g.ownerSVGElement || g; [].slice.call(svg.querySelectorAll('.legit')).forEach(function (x) { x.classList.remove('on'); });
    [].slice.call(svg.querySelectorAll('.mk')).forEach(function (n) { var k = n.__info && n.__info.cat; n.classList.toggle('dim', !on && k !== undefined && String(k) !== String(ct)); n.classList.toggle('lit2', !on && k !== undefined && String(k) === String(ct)); });
    if (!on) it.classList.add('on');
  }
  /* R7-07: every view with a colour field gets the legend row (scatter and bubble drew theirs already); a colour measure (heat) gets low to high */
  function legendFor(g, c, vizId) {
    if (c.mini || g.querySelector('g.legend')) return;
    if (c.catList && c.catList.length > 1) return legend(g, c, c.catList);
    if (vizId === 'heat' && c.seqRange) { var lg = el('g', { class: 'legend seqleg' }, g), x = c.L + 4, y = c.T - (c.big ? 44 : 30), t0 = el('text', { x: x, y: y }, lg, c.fy2(c.seqRange[0])), w0 = tw(t0, 7);
      for (var i = 0; i < 5; i++) el('rect', { x: x + w0 + 8 + i * 16, y: y - 11, width: 16, height: 12, fill: lerpColor(c.seq, i / 4) }, lg);
      el('text', { x: x + w0 + 8 + 5 * 16 + 6, y: y }, lg, c.fy2(c.seqRange[1]) + '  ' + lab(c.ds, c.enc.color)); }
  }
  draw.scatter = function (g, c) { dots(g, c, false); };
  draw.bubble = function (g, c) { dots(g, c, true); };
  draw.strip = function (g, c) {
    var e = c.enc, rows = c.rows.filter(function (r) { return typeof r[e.x] === 'number'; });
    if (!rows.length) { el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No values for ' + lab(c.ds, e.x)); return; }
    var groups = uniq(rows.map(function (r) { return r[e.y]; })), x = scale(ext(rows.map(function (r) { return r[e.x]; })), [c.L + 60, c.W - c.Rm], c.fx(e.x).scale);
    var bh = (c.H - c.T - c.B) / groups.length;
    axes(g, c, x, scale([0, 1], [0, 0]), lab(c.ds, e.x), '', x.ticks(6), []);
    groups.forEach(function (gr, j) {
      var cy = c.T + bh * (j + .5);
      if (!c.mini && (bh >= (c.big ? 21 : 13) || j % Math.ceil((c.big ? 21 : 13) / bh) === 0)) el('text', { x: c.L + 52, y: cy + 4, 'text-anchor': 'end', class: 'ax' }, g, gr);   /* r6: with more groups than lines of text, every few are named */
      var inG = rows.filter(function (r) { return r[e.y] === gr; }), every = Math.ceil(inG.length / (c.mini ? 200 : 1500));
      inG.filter(function (_, i) { return i % every === 0; }).forEach(function (r, i) {
        var jit = ((i * 2654435761) % 1000 / 1000 - .5) * bh * .6;
        mark(el('circle', { cx: x(r[e.x]), cy: cy + jit, r: c.mini ? 1.3 : 3.6, fill: c.cat[j % c.cat.length], 'fill-opacity': .7, class: 'pop' }, g), c,
          { say: (e.detail ? r[e.detail] + ': ' : '') + gr + ', ' + c.fxx(r[e.x]), filt: [e.y, gr], rows: [r], v: r[e.x], m: e.x });
      });
    });
  };
  draw.sankey = function (g, c) {
    var e = c.enc, links = agg(c.rows, [e.from, e.to], e.y, addUp(c.fx(e.y).agg)).filter(function (l) { return l.v > 0; });
    var col = dict(), changed = true; links.forEach(function (l) { col[l.key[0]] = col[l.key[0]] || 0; col[l.key[1]] = col[l.key[1]] || 0; });
    for (var it = 0; it < 10 && changed; it++) { changed = false; links.forEach(function (l) { if (col[l.key[1]] <= col[l.key[0]]) { col[l.key[1]] = col[l.key[0]] + 1; changed = true; } }); }
    var nodes = Object.keys(col), ncol = Math.max.apply(null, nodes.map(function (n) { return col[n]; })) + 1;
    var size = dict(); nodes.forEach(function (n) { var i = 0, o = 0; links.forEach(function (l) { if (l.key[1] === n) i += l.v; if (l.key[0] === n) o += l.v; }); size[n] = Math.max(i, o); });
    var colTot = []; for (var ci = 0; ci < ncol; ci++) colTot[ci] = 0; nodes.forEach(function (n) { colTot[col[n]] += size[n]; });   /* every column counted, even one a loop between from and to left empty (AG-06: holes made NaN) */
    var maxN = Math.max.apply(null, colTot.map(function (t, i) { return nodes.filter(function (n) { return col[n] === i; }).length; })), H = c.H - c.T - c.B, pad = Math.min(c.mini ? 2 : 8, H * .3 / Math.max(1, maxN - 1)), k =   /* r6: a column of hundreds of nodes shrinks its gaps instead of running off the picture */ Math.min.apply(null, colTot.map(function (t, i) { var cnt = nodes.filter(function (n) { return col[n] === i; }).length; return t > 0 ? (H - pad * (Math.max(1, cnt) - 1)) / t : Infinity; }).concat([H]));
    var nw = c.mini ? 4 : 12, L = c.mini ? 4 : c.L + 30, xs = function (i) { return L + i * (c.W - L - c.Rm - (c.mini ? 4 : 90) - nw) / Math.max(1, ncol - 1); };
    var pos = dict(), cy = []; nodes.sort(function (a, b) { return size[b] - size[a]; }).forEach(function (n) { var i = col[n]; cy[i] = cy[i] || c.T; pos[n] = { x: xs(i), y: cy[i], h: size[n] * k, oi: 0, oo: 0 }; cy[i] += size[n] * k + pad; });
    function subCubic(x0, y0, x1, y1, x2, y2, x3, y3, t0, t1) {
      function sp(ax, ay, bx, by, cx, cy, dx, dy, t) {
        var abx = ax + (bx - ax) * t, aby = ay + (by - ay) * t, bcx = bx + (cx - bx) * t, bcy = by + (cy - by) * t, cdx = cx + (dx - cx) * t, cdy = cy + (dy - cy) * t;
        var abcx = abx + (bcx - abx) * t, abcy = aby + (bcy - aby) * t, bcdx = bcx + (cdx - bcx) * t, bcdy = bcy + (cdy - bcy) * t;
        var px = abcx + (bcdx - abcx) * t, py = abcy + (bcdy - abcy) * t;
        return [[ax, ay, abx, aby, abcx, abcy, px, py], [px, py, bcdx, bcdy, cdx, cdy, dx, dy]];
      }
      var r = sp(x0, y0, x1, y1, x2, y2, x3, y3, t0)[1];
      var s = sp(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], (t1 - t0) / (1 - t0))[0];
      return 'M' + s[0].toFixed(1) + ',' + s[1].toFixed(1) + 'C' + s[2].toFixed(1) + ',' + s[3].toFixed(1) + ' ' + s[4].toFixed(1) + ',' + s[5].toFixed(1) + ' ' + s[6].toFixed(1) + ',' + s[7].toFixed(1);
    }
    var drawn = links.sort(function (a, b) { return pos[a.key[1]].y - pos[b.key[1]].y; }).map(function (l, j) {
      var a = pos[l.key[0]], b = pos[l.key[1]], w = l.v * k, y0 = a.y + a.oo + w / 2, y1 = b.y + b.oi + w / 2; a.oo += w; b.oi += w;
      var x0 = a.x + nw, x1 = b.x, mx = (x0 + x1) / 2, sw = Math.max(1, w);
      return { l: l, j: j, x0: x0, x1: x1, mx: mx, y0: y0, y1: y1, sw: sw, d: 'M' + x0 + ',' + y0 + 'C' + mx + ',' + y0 + ' ' + mx + ',' + y1 + ' ' + x1 + ',' + y1 };
    });
    /* paint widest ribbons first and thinnest last so a wider ribbon's casing never buries a thin flow */
    drawn.sort(function (a, b) { return (b.sw - a.sw) || (a.j - b.j); });
    drawn.forEach(function (r, idx) {
      if (!c.mini) {
        var t0 = 0, t1 = 1;
        for (var q = 0; q < idx; q++) {
          var prev = drawn[q];
          if (prev.sw < 4 && (r.y0 - prev.y0) * (r.y1 - prev.y1) >= 0) {
            if (prev.l.key[0] === r.l.key[0] && Math.abs(r.y0 - prev.y0) < (r.sw + prev.sw) / 2 + 2.5) t0 = 0.06;
            if (prev.l.key[1] === r.l.key[1] && Math.abs(r.y1 - prev.y1) < (r.sw + prev.sw) / 2 + 2.5) t1 = 0.94;
          }
        }
        var cd = (t0 > 0 || t1 < 1) ? subCubic(r.x0, r.y0, r.mx, r.y0, r.mx, r.y1, r.x1, r.y1, t0, t1) : r.d;
        el('path', { d: cd, fill: 'none', 'stroke-width': r.sw + 4.2, class: 'flowcase' }, g);
      }
      mark(el('path', { d: r.d, fill: 'none', stroke: c.cat[nodes.indexOf(r.l.key[0]) % c.cat.length], 'stroke-opacity': .45, 'stroke-width': r.sw, class: 'flowband' }, g), c,
        { say: r.l.key[0] + ' → ' + r.l.key[1] + ': ' + c.fy(r.l.v) + ' ' + (c.fx(e.y).unit || ''), filt: [e.from, r.l.key[0]], rows: r.l.rows, v: r.l.v, m: e.y });
    });
    var cl = [];
    nodes.forEach(function (n) {
      var p = pos[n];
      mark(el('rect', { x: p.x, y: p.y, width: nw, height: Math.max(1, p.h), rx: c.mini ? 0 : 3, fill: c.cat[nodes.indexOf(n) % c.cat.length], class: 'fade' }, g), c, { say: n + ': ' + fmt(size[n]), filt: null, rows: [] });
      if (!c.mini) { var nt = el('text', { x: p.x + nw + 6, y: p.y + p.h / 2 + 4, class: 'endl' }, g, n); (cl[col[n]] = cl[col[n]] || []).push(nt); }
    });
    cl.forEach(function (ts) { var lh = c.big ? 21 : 14, k = Math.max(1, Math.floor((c.H - c.T - c.B) / lh)); ts.slice(k).forEach(function (t) { t.remove(); }); ts = ts.slice(0, k); if (ts.length > 1) spreadY(ts, lh, c.T, c.H - c.B); });   /* more nodes than lines: the biggest are named */   /* r6: small nodes sit closer than a line of text: their names are spread apart, one column at a time */
  };
  /* Network: one node per value at either end, one line per pair. Nodes size by the measure (or how many links they
     have), colour by the colour field's first value at that node. The layout is a seeded force pass, kept per
     dataset + ends + rows so a hover never moves anything. Ten thousand pairs is the cap (rules: the busiest kept). */
  var netCache = {};
  function netLayout(key, nodes, links, W, H, iters) {
    if (netCache[key]) return netCache[key];
    var n = nodes.length, px = new Float64Array(n), py = new Float64Array(n), vx = new Float64Array(n), vy = new Float64Array(n);
    for (var i = 0; i < n; i++) { var a = i * 2.399963, r = Math.sqrt((i + .5) / n); px[i] = W / 2 + Math.cos(a) * r * W * .45; py[i] = H / 2 + Math.sin(a) * r * H * .45; }   /* golden-angle start: the same picture every time */
    var area = W * H, k = Math.sqrt(area / Math.max(1, n)) * .9, cell = k * 2;
    for (var it = 0; it < iters; it++) {
      var temp = (1 - it / iters) * k * 1.2, grid = {};
      for (i = 0; i < n; i++) { vx[i] = 0; vy[i] = 0; var gk = Math.floor(px[i] / cell) + ',' + Math.floor(py[i] / cell); (grid[gk] = grid[gk] || []).push(i); }
      for (i = 0; i < n; i++) {   /* push apart only within the neighbouring cells: near-linear at a few thousand nodes */
        var gx = Math.floor(px[i] / cell), gy = Math.floor(py[i] / cell);
        for (var dx = -1; dx <= 1; dx++) for (var dy = -1; dy <= 1; dy++) {
          var cl = grid[(gx + dx) + ',' + (gy + dy)]; if (!cl) continue;
          for (var q = 0; q < cl.length; q++) { var j = cl[q]; if (j === i) continue; var ddx = px[i] - px[j], ddy = py[i] - py[j], d2 = ddx * ddx + ddy * ddy + .01; if (d2 > cell * cell) continue; var f = k * k / d2; vx[i] += ddx * f; vy[i] += ddy * f; }
        }
        vx[i] += (W / 2 - px[i]) * .02 * k / 10; vy[i] += (H / 2 - py[i]) * .02 * k / 10;   /* a light pull to the middle keeps islands on the page */
      }
      links.forEach(function (l) { var a = l.a, b = l.b, ddx = px[a] - px[b], ddy = py[a] - py[b], d = Math.sqrt(ddx * ddx + ddy * ddy) + .01, f = d * d / k / d; vx[a] -= ddx * f; vy[a] -= ddy * f; vx[b] += ddx * f; vy[b] += ddy * f; });
      for (i = 0; i < n; i++) { var dl = Math.sqrt(vx[i] * vx[i] + vy[i] * vy[i]) + 1e-9, st = Math.min(dl, temp); px[i] += vx[i] / dl * st; py[i] += vy[i] / dl * st; }
    }
    var mm = [minmax(px), minmax(py)], out = [];
    for (i = 0; i < n; i++) out.push([(px[i] - mm[0][0]) / ((mm[0][1] - mm[0][0]) || 1), (py[i] - mm[1][0]) / ((mm[1][1] - mm[1][0]) || 1)]);
    return (netCache[key] = out);
  }
  draw.network = function (g, c) {
    var e = c.enc, m = e.size, isMean = !!(m && c.fx(m).agg === 'mean'), fn = m ? (isMean ? 'mean' : addUp(c.fx(m).agg)) : null, col = e.color;
    var pairs = agg(c.rows, [e.from, e.to], m || e.from, m ? fn : 'count').filter(function (l) { return l.key[0] !== '' && l.key[1] !== '' && l.key[0] != null && l.key[1] != null; });
    if (!pairs.length) { el('text', { x: c.W / 2, y: c.H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No pairs to link'); return; }
    var seen = dict(), links = [], idx = dict(), names = [], deg = [], wt = [], colOf = dict();
    function node(nm) { if (!(nm in idx)) { idx[nm] = names.length; names.push(nm); deg.push(0); wt.push(0); } return idx[nm]; }
    pairs.forEach(function (p) {
      var a = node(p.key[0]), b = node(p.key[1]), k2 = a < b ? a + '|' + b : b + '|' + a;
      deg[a]++; wt[a] += m ? p.v : 1;
      if (col) p.rows.forEach(function (r) { var v = r[col], nm = p.key[0]; colOf[nm] = !(nm in colOf) || colOf[nm] === v ? v : null; });   /* a node takes the colour only if all its own rows agree, the reverse rows of a pair included */
      if (seen[k2]) { seen[k2].both = true; seen[k2].rows = seen[k2].rows.concat(p.rows); if (m && Math.abs(seen[k2].v - p.v) > 1e-6) seen[k2].asym = true; return; }   /* a pair listed both ways (borders, relatives) is one line; keep both rows and flag directed values */
      seen[k2] = { a: a, b: b, v: m ? p.v : p.rows.length, rows: p.rows.slice(), key: p.key, cv: col ? p.rows[0][col] : undefined }; links.push(seen[k2]);
    });
    if (isMean) names.forEach(function (_, i) { if (deg[i] > 0) wt[i] = wt[i] / deg[i]; });   /* a mean measure (life gap, income ratio) averages across a node's own links rather than summing */
    if (col) links.forEach(function (l) { var nm = names[l.b]; if (deg[l.b] > 0) return; if (!(nm in colOf)) colOf[nm] = l.cv; else if (colOf[nm] !== l.cv) colOf[nm] = null; });   /* only a node with no rows of its own borrows its links' colour */
    names.forEach(function (nm, i) { if (!deg[i]) { var ls = links.filter(function (l) { return l.a === i || l.b === i; }); wt[i] = ls.reduce(function (s, l) { return s + (m ? l.v : 1); }, 0) / (isMean && ls.length ? ls.length : 1); } });
    var cats = col ? uniq(links.map(function (l) { return l.cv; }).concat(Object.keys(colOf).map(function (k) { return colOf[k]; })).filter(function (v) { return v != null && v !== ''; })) : [];
    c.catList = col && cats.length > 1 ? cats : null;
    var key = [c.ds, e.from, e.to, c.mini ? 'm' : 'f', names.length, links.length, names[0], names[names.length - 1]].join('~');
    var L0 = c.mini ? 4 : c.L * .4 + 10, T0 = c.mini ? 4 : c.T + 8, W = c.W - L0 - (c.mini ? 4 : c.Rm + 10), H = c.H - T0 - (c.mini ? 4 : c.B * .5 + 8);
    var pos = netLayout(key, names, links, 1000, 1000 * H / Math.max(1, W), c.mini ? 80 : 260);
    var X = function (i) { return L0 + pos[i][0] * W; }, Y = function (i) { return T0 + pos[i][1] * H; };
    var wmax = Math.max(1e-9, minmax(wt)[1]), rmax = c.mini ? 3 : Math.max(5, Math.min(18, 900 / Math.sqrt(names.length + 1) / 4));
    var rad = function (i) { return (c.mini ? .8 : 2.2) + Math.sqrt(Math.max(0, wt[i]) / wmax) * rmax; };   /* a measure below zero (a gap either way) draws the smallest dot */
    var ink = function (v) { return v == null || v === '' ? '#8a8fa3' : c.cat[cats.indexOf(v) % c.cat.length]; };
    var ccol = function (i) { return col ? ink(colOf[names[i]]) : c.cat[0]; };
    var lg = el('g', { class: 'netlinks' }, g);
    links.forEach(function (l) {
      var x0 = X(l.a), y0 = Y(l.a), x1 = X(l.b), y1 = Y(l.b), mx = (x0 + x1) / 2 + (y1 - y0) * .12, my = (y0 + y1) / 2 - (x1 - x0) * .12;
      mark(el('path', { d: 'M' + x0.toFixed(1) + ',' + y0.toFixed(1) + 'Q' + mx.toFixed(1) + ',' + my.toFixed(1) + ' ' + x1.toFixed(1) + ',' + y1.toFixed(1), fill: 'none', stroke: col ? ink(l.cv) : c.cat[0], 'stroke-opacity': c.mini ? .35 : .4, 'stroke-width': c.mini ? .6 : 1.2, class: 'netlink' }, lg), c,
        { say: names[l.a] + (l.both && !l.asym ? ' ↔ ' : ' → ') + names[l.b] + (m ? ': ' + c.fy(l.v) : ''), filt: [e.from, names[l.a]], rows: l.rows, v: l.v, m: m || e.from }).__ends = [l.a, l.b];
    });
    var order = names.map(function (_, i) { return i; }).sort(function (a, b) { return wt[a] - wt[b]; });   /* big nodes on top */
    order.forEach(function (i) {
      var linked = links.filter(function (l) { return l.a === i || l.b === i; }).length;
      var nd = mark(el('circle', { cx: X(i).toFixed(1), cy: Y(i).toFixed(1), r: rad(i).toFixed(1), fill: ccol(i), stroke: 'var(--bg, #fff)', 'stroke-width': c.mini ? .4 : 1.2, class: 'pop netnode' }, g), c,
        { say: names[i] + ': ' + linked + ' link' + (linked === 1 ? '' : 's') + (m ? ', ' + c.fy(wt[i]) : '') + (col && colOf[names[i]] != null ? ' (' + colOf[names[i]] + ')' : ''),
          filt: [deg[i] > 0 ? e.from : e.to, names[i]], rows: c.rows.filter(function (r) { return r[e.from] === names[i] || r[e.to] === names[i]; }), v: wt[i], m: m || e.from, cat: col && colOf[names[i]] != null ? colOf[names[i]] : undefined });
      nd.__net = { i: i, name: names[i] };
    });
    if (!c.mini) {   /* the busiest names are written; the rest say themselves on hover */
      var room = Math.max(6, Math.floor(c.W * c.H / 26000)), named = order.slice().reverse().slice(0, room), lab = el('g', { class: 'netlabels' }, g);
      named.forEach(function (i) { el('text', { x: (X(i) + rad(i) + 3).toFixed(1), y: (Y(i) + 4).toFixed(1), class: 'endl netl' }, lab, String(names[i]).length > 26 ? String(names[i]).slice(0, 25) + '…' : names[i]); });
      var lightNode = function (ev) {   /* fade the lines: everything but the hovered or focused node's own links dims (Will's mind-map idea) */
        var t = ev.target; if (!t.__net) return; var me = t.__net.i;
        g.classList.add('netfocus');
        lg.querySelectorAll('.netlink').forEach(function (p) { var en = p.__ends || []; p.classList.toggle('on', en[0] === me || en[1] === me); });   /* by the node itself, never by its name inside another name (Sudan, South Sudan) */
      };
      var clearNode = function (ev) { if (ev.target.__net) g.classList.remove('netfocus'); };
      g.addEventListener('pointerover', lightNode); g.addEventListener('focusin', lightNode);
      g.addEventListener('pointerout', clearNode); g.addEventListener('focusout', clearNode);
    }
  };
  /* R7-01: each node keeps its rows; v (the area) is the leaves' totals added up, val is the measure's own total at the node's grain
     (an aggregate calculation or an average is worked out over the node's rows, never added up row by row) */
  function hier(c) {
    var lv = c.enc.levels.split(','), m = c.enc.y, fn = c.fx(m).agg, root = { name: byId('datasets', c.ds).title, v: 0, kids: dict(), depth: 0, rows: [] };
    c.rows.forEach(function (r) { var n = root; n.rows.push(r); lv.forEach(function (f, d) { var k = r[f]; if (d > 0 && k === r[lv[d - 1]]) return; n.kids[k] = n.kids[k] || { name: k, v: 0, kids: dict(), depth: d + 1, top: d === 0 ? k : n.top, field: f, rows: [] }; n = n.kids[k]; n.rows.push(r); }); });
    (function val(n) { var ks = Object.keys(n.kids); n.val = n.rows.length ? agg(n.rows, [], m, fn)[0].v : 0; ks.forEach(function (k) { val(n.kids[k]); }); n.v = ks.length ? ks.reduce(function (a, k) { return a + n.kids[k].v; }, 0) : n.val; })(root);
    root.add = isAdditiveAgg(fn);   /* a share of all only for a measure that adds up (rows/aggregations.csv) */
    (function arr(n) { n.list = Object.keys(n.kids).map(function (k) { return n.kids[k]; }).sort(function (a, b) { return b.v - a.v; }); n.list.forEach(arr); })(root);
    /* colour by the first level that splits: while one branch holds over 70%, step into it (Theria is 99.9% of mammals) */
    var cd = 1, n0 = root; while (n0.list.length && n0.list[0].v > .7 * n0.v && n0.list[0].list.length) { n0 = n0.list[0]; cd++; }
    (function tag(n, top) { n.list.forEach(function (it) { var t = it.depth === cd ? it.name : top; it.top = t || it.name; tag(it, t); }); })(root, null);
    root.tops = n0.list.map(function (n) { return n.name; });
    return root;
  }
  function same(a, b) { return Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b)); }
  function tcol(c, tops, it) { var i = tops.indexOf(it.top); return i < 0 ? '#8a8fa3' : c.cat[i % c.cat.length]; }   /* trunk above the split stays grey */
  draw.treemap = function (g, c) {
    var root = hier(c), tops = root.tops, hb = c.big ? 22 : 14;   /* hb: the band a first-level name takes above its children */
    (function lay(n, x, y, w, h) {
      var items = n.list.filter(function (it) { return it.v > 0; }); if (!items.length) return;
      var tot = items.reduce(function (a, it) { return a + it.v; }, 0), horiz = w >= h, off = 0;
      if (!(tot > 0)) return;
      items.forEach(function (it) {   /* slice-and-dice by depth; readable and steady between datasets */
        var f = it.v / tot, rx = horiz ? x + off * w : x, ry = horiz ? y : y + off * h, rw = horiz ? w * f : w, rh = horiz ? h : h * f; off += f;
        var col = tcol(c, tops, it), inset = c.mini ? .5 : (it.list.length ? 2 : 1);
        if (!it.list.length || rw * rh < 40) {
          mark(el('rect', { x: rx + inset, y: ry + inset, width: Math.max(0, rw - 2 * inset), height: Math.max(0, rh - 2 * inset), fill: col, 'fill-opacity': .45 + .18 * it.depth, rx: c.mini ? 0 : 3, class: 'fade' }, g), c,
            { say: it.name + ': ' + c.fy(it.val) + (root.add && same(it.val, it.v) ? ' (' + (100 * it.v / root.v).toFixed(1) + '% of all)' : ''), filt: [it.field, it.name], rows: [], v: it.val, m: c.enc.y, hier: it.list.length > 0 });
          if (!c.mini && rw > 30 && rh > (c.big ? 24 : 18)) clip(el('text', { x: rx + 6, y: ry + (c.big ? 19 : 15), class: 'tml' }, g, String(it.name)), rw - 10);   /* r6: cut by measured width, not a character count */
        } else lay(it, rx + inset, ry + (c.mini || it.depth > 1 ? inset : hb), rw - 2 * inset, rh - (c.mini || it.depth > 1 ? 2 * inset : hb + 2));
        if (!c.mini && it.depth === 1 && rw > 24) clip(el('text', { x: rx + 6, y: ry + (c.big ? 17 : 11), class: 'tmh' }, g, it.name + ' · ' + c.fy(it.val)), rw - 8);
      });
    })(root, c.mini ? 2 : c.L, c.T, (c.W - (c.mini ? 4 : c.L + c.Rm)), c.H - c.T - c.B);
  };
  draw.sunburst = function (g, c) {
    var root = hier(c), tops = root.tops, cx = c.W / 2, cy = (c.H + c.T - c.B) / 2, R0 = Math.min(c.W, c.H - c.T - c.B) / 2 - (c.mini ? 2 : 10), ring = R0 / 4;
    function arc(a0, a1, r0, r1) {
      var big = a1 - a0 > Math.PI ? 1 : 0, p = function (a, r) { return (cx + r * Math.sin(a)).toFixed(1) + ',' + (cy - r * Math.cos(a)).toFixed(1); };
      return 'M' + p(a0, r1) + 'A' + r1 + ',' + r1 + ' 0 ' + big + ' 1 ' + p(a1, r1) + 'L' + p(a1, r0) + 'A' + r0 + ',' + r0 + ' 0 ' + big + ' 0 ' + p(a0, r0) + 'Z';
    }
    el('circle', { cx: cx, cy: cy, r: ring - 2, class: 'hub' }, g); var labs = [];
    if (!c.mini) el('text', { x: cx, y: cy + 5, 'text-anchor': 'middle', class: 'hubl' }, g, fmt(root.val));
    (function go(n, a0, a1) {
      if (!(n.v > 0)) return;   /* a branch that adds up to nothing has no angle to share out */
      var a = a0; n.list.forEach(function (it) {
        var a2 = a + (a1 - a0) * it.v / n.v;
        mark(el('path', { d: arc(a, Math.max(a, a2 - .004), ring * it.depth, ring * (it.depth + 1) - 1.5), fill: tcol(c, tops, it), 'fill-opacity': 1 - .2 * (it.depth - 1), class: 'fade' }, g), c,
          { say: it.name + ': ' + c.fy(it.val) + (root.add && same(it.val, it.v) ? ' (' + (100 * it.v / root.v).toFixed(1) + '%)' : ''), filt: [it.field, it.name], rows: [], v: it.val, m: c.enc.y, hier: it.list.length > 0 });
        if (!c.mini && (a2 - a) * ring * (it.depth + .5) > (c.big ? 60 : 46) && it.depth < 3) labs.push({ it: it, mid: (a + a2) / 2, rr: ring * (it.depth + .5), room: (a2 - a) * ring * (it.depth + .5) - 6 });
        go(it, a, a2); a = a2;
      });
    })(root, 0, Math.PI * 2);
    /* r6: names are drawn after every arc (a later ring used to paint over the end of an earlier label), dark with a light halo so they read on any ring, and cut to the arc's own width */
    labs.forEach(function (q) { clip(el('text', { x: cx + q.rr * Math.sin(q.mid), y: cy - q.rr * Math.cos(q.mid) + 4, 'text-anchor': 'middle', class: 'sbl' }, g, q.it.name), q.room); });
  };
  draw.tree = function (g, c) {
    var root = hier(c), all = []; (function walk(n) { n.list.forEach(function (it) { all.push(it); walk(it); }); })(root);
    /* R7-04: an export shows the same rows as the screen (40): when 18 px rows do not fit one column they take two, and whatever is
       left out is said in a visible "+N more" line, on screen and in every export */
    var want = c.mini ? 14 : 40, lh = c.big ? 22 : 16, avail = c.H - c.T - c.B, foot = !c.mini && all.length > want ? lh : 0;
    var perCol = c.big ? Math.max(8, Math.floor((avail - foot) / lh)) : want, ncol = c.big && Math.min(want, all.length) > perCol ? 2 : 1;
    var rows = all.slice(0, Math.min(want, perCol * ncol)), more = all.length - rows.length; foot = !c.mini && more > 0 ? lh : 0;
    var per = Math.ceil(rows.length / ncol), rh = (avail - foot) / per, cw = (c.W - c.L - c.Rm) / ncol, tops = root.tops;
    rows.forEach(function (it, i) {
      var k = Math.floor(i / per), cx0 = c.L + k * cw, y = c.T + rh * (i % per), col = tcol(c, tops, it), x0 = c.mini ? c.W * .45 : cx0 + (ncol > 1 ? cw * .48 : 230);
      var x = c.mini ? scale([1, root.v], [c.W * .45, c.W - 4], 'log') : scale([1, root.v], [x0, cx0 + cw - (ncol > 1 ? 80 : 60)], 'log');
      if (!c.mini) clip(el('text', { x: cx0 + 12 * it.depth, y: y + rh * .7, class: it.depth === 1 ? 'tmh' : 'ax' }, g, (it.list.length ? '▾ ' : '· ') + it.name), x0 - cx0 - 12 * it.depth - 10);
      mark(el('rect', { x: x0, y: y + rh * .18, width: Math.max(1, Math.max(x0, x(it.v)) - x0), height: rh * .64, fill: col, 'fill-opacity': 1 - .22 * (it.depth - 1), rx: c.mini ? 0 : 2, class: 'growx' }, g), c,
        { say: it.name + ': ' + fmt(it.val) + ' (log scale)', filt: [it.field, it.name], rows: [], v: it.val, m: c.enc.y, hier: it.list.length > 0 });
      if (!c.mini) el('text', { x: Math.max(x0, x(it.v)) + 6, y: y + rh * .7, class: 'ax' }, g, fmt(it.val));   /* a zero sits at the start of its bar, not off to the left */
    });
    if (foot) el('text', { x: c.L + 12, y: c.T + avail - lh * .3, class: 'axl tmore' }, g, '+' + more.toLocaleString() + ' more not shown (' + rows.length + ' of ' + all.length.toLocaleString() + ')');
  };
  draw.table = function (g, c) {
    var e = c.enc, all = agg(c.rows, [e.x], e.y, c.fx(e.y).agg).filter(function (q) { return !q.empty; }).sort(function (p, q) { return q.v - p.v; });
    if (c.calc) c.calc.run(all);
    var a = all.slice(0, c.mini ? 8 : 24);
    var rh = (c.H - c.T - c.B) / Math.max(a.length, 1), mx = Math.max.apply(null, a.map(function (q) { return Math.abs(q.v); })) || 1;
    if (!c.mini) { el('text', { x: c.L, y: c.T - 8, class: 'axl' }, g, lab(c.ds, e.x)); el('text', { x: c.W - c.Rm, y: c.T - 8, 'text-anchor': 'end', class: 'axl' }, g, ylab(c, e.y)); }
    a.forEach(function (q, i) {
      var y = c.T + i * rh, bw = (c.W - c.L - c.Rm) * .35 * Math.abs(q.v) / mx;
      el('rect', { x: c.L, y: y, width: c.W - c.L - c.Rm, height: rh - 1, class: i % 2 ? 'zebra' : 'zebra0' }, g);
      mark(el('rect', { x: c.W - c.Rm - bw, y: y + rh * .25, width: bw, height: rh * .5, fill: c.cat[0], 'fill-opacity': .35, class: 'growx' }, g), c, { say: q.key[0] + ': ' + c.fy(q.v), filt: [e.x, q.key[0]], rows: q.rows, v: q.v, m: e.y });
      if (!c.mini) { el('text', { x: c.L + 8, y: y + rh * .66, class: 'ax' }, g, q.key[0]); el('text', { x: c.W - c.Rm - 6, y: y + rh * .66, 'text-anchor': 'end', class: 'num' }, g, c.fy(q.v)); }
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
    c.catList = e.color ? cats : null;   /* R7-07: its legend */
    el('rect', { x: ox, y: oy, width: k * (xd[1] - xd[0]), height: k * (yd[1] - yd[0]), class: 'cell', rx: 6 }, g);
    pts.sort(function (a, b) { return b.v - a.v; }).forEach(function (p) {
      var who = p.rows[0][e.detail] || (fieldsOf(c.ds).filter(function (f) { return f.kind === 'dim'; })[0] || {}).field;
      var name = e.detail ? p.rows[0][e.detail] : (who && p.rows[0][who]) || '';
      mark(el('circle', { cx: X(p.key[0]), cy: Y(p.key[1]), r: sz(p.v), fill: e.color ? c.cat[cats.indexOf(p.key[2]) % c.cat.length] : c.cat[0], 'fill-opacity': .7, class: 'pop' }, g), c,
        { say: name + (e.size ? ': ' + lab(c.ds, e.size) + ' ' + c.ff(e.size)(p.v) : ''), filt: e.color ? [e.color, p.key[2]] : null, rows: p.rows, v: p.v, m: e.size, cat: e.color ? p.key[2] : undefined });
    });
    if (!c.mini && e.color) legend(g, c, cats);
  };

  /* views whose x is not time get a year: the latest, or the one the scrubber holds */
  function needsYear(ds, vizId, enc) {
    var gk = ((R.grains || []).filter(function (g) { return g.dataset === ds; })[0] || {}).grain_kind;
    if (gk && rule('no_scrub_grains', 'tall').split('|').indexOf(gk) >= 0) return null;   /* tall snapshot tables (wd-facts, gw-facts) carry metadata years, not a time-series grain */
    var t = fieldsOf(ds).filter(function (f) { return f.kind === 'time'; })[0];
    if (!t) return null;
    for (var k in enc) if (enc[k] === t.field) return null;
    if (vizId === 'tree' || vizId === 'treemap' || vizId === 'sunburst') return null;
    if (!D[ds] || typeof (D[ds][0] || {})[t.field] !== 'number') return null;   /* dates: show them all, no scrubber */
    return t.field;
  }

  /* R7-06: the rows a view shows before it groups them (its one-value filters and its year): filters.js ranks Top N inside them */
  function scopeOf(ds, vizId, enc, filters, year) {
    if (!D[ds]) return null;
    var e = fit(ds, vizId, enc) || fit(ds, 'table') || {}, tf = needsYear(ds, vizId, e), yr = null;
    if (tf) { var ts = times(D[ds], tf); yr = year != null && ts.indexOf(year) >= 0 ? year : ts[ts.length - 1]; }
    var fs = filters || []; if (!fs.length && !tf) return null;
    return function (r) { return (!tf || r[tf] === yr) && fs.every(function (f) { return r[f[0]] === f[1]; }); };
  }
  function render(svg, ds, vizId, enc, opts) {
    opts = opts || {};
    enc = fit(ds, vizId, enc) || fit(ds, 'table');
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var W = opts.W || svg.clientWidth || 800, H = opts.H || svg.clientHeight || 500;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    var all = D[ds];
    if (!all) { var lg = el('g', { class: 'plot v-loading' }, svg); el('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle', class: 'axl' }, lg, opts.mini ? '…' : 'Loading ' + ((byId('datasets', ds) || {}).title || ds) + '…'); return { enc: enc || {}, year: null, timeField: null, rows: [], loading: true }; }
    var rows = all, tf = needsYear(ds, vizId, enc), yr = null;
    (opts.filters || []).forEach(function (f) { rows = rows.filter(function (r) { return r[f[0]] === f[1]; }); });
    if (tf) { var ts = times(all, tf); yr = opts.year != null && ts.indexOf(opts.year) >= 0 ? opts.year : ts[ts.length - 1]; rows = rows.filter(function (r) { return r[tf] === yr; }); }
    var mini = !!opts.mini, look = opts.look || 'desk';
    var clean = {}; for (var q in enc) if (enc[q] !== '-') clean[q] = enc[q];
    var pd = opts.pad, c = { ds: ds, enc: clean, rows: rows, allRows: all, W: W, H: H, mini: mini, k: 0, L: opts.L != null ? opts.L : pd != null ? pd : mini ? 6 : 64, Rm: opts.Rm != null ? opts.Rm : pd != null ? pd : mini ? 6 : 28,   /* opts.L and opts.Rm: exports widen the margins until no label clips */ T: opts.T != null ? opts.T : pd != null ? pd : mini ? 6 : 56, B: opts.B != null ? opts.B : pd != null ? pd : mini ? 6 : 40, big: !!opts.big,   /* big: an export, drawn at 18 px text */
      sort: opts.sort, cat: (opts.view && opts.view.cat) || palette(look, 'cat'), seq: palette(look, 'seq'), fx: function (f) { var o = fieldOf(ds, f) || {}, a = opts.agg && opts.agg[f]; return a && o.kind === 'measure' && String(o.agg).indexOf('calc:') !== 0 ? Object.assign({}, o, { agg: a }) : o; },   /* r3: opts.agg is this view's own aggregation per measure; the model's default (field.agg) is the fallback */
      ff: function (f) { var own = hooks.fmtOf && f && hooks.fmtOf(ds, f); return own ? function (v) { var q = typeof v === 'number' && window.SUITE_FMT ? window.SUITE_FMT(v, true) : null; return q != null ? q : own(v); } : fmtPlain; } };   /* uncalculated measure formatting: person's chosen format (views.js) or measure's own (semantic.js), never table-calc units */
    if (opts.view) for (var vk in opts.view) if (vk !== 'cat') c[vk] = opts.view[vk];   /* views.js: calc, axis, xt (crosstab options) */
    var baseFy = c.ff(clean.y);
    c.fy = function (v) {
      if (typeof v === 'number' && c.calc) {
        if (c.calc.unit === 'pct') return v.toFixed(1) + '%';
        if (c.calc.unit === 'rank') return '#' + Math.round(v);
      }
      return baseFy(v);
    };
    c.fxx = (hooks.fmtOf && clean.x && hooks.fmtOf(ds, clean.x)) || ((fieldOf(ds, clean.x) || {}).kind === 'time' ? String : fmt0);   /* a year is a name on the time line: 1960, never 1,960 */
    var g = el('g', { class: 'plot v-' + vizId }, svg);
    if (!rows.length) { el('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle', class: 'axl' }, g, 'No rows left: clear a filter'); return { enc: enc, year: yr, timeField: tf }; }
    var pv = hooks.vagg; hooks.vagg = opts.agg || {}; try { draw[vizId](g, c); legendFor(g, c, vizId); } finally { hooks.vagg = pv; }   /* hooks.vagg: what S.aggOf answers while this view draws (and, for the live view, until the next draw) */
    /* rules.csv animate_max_marks: thumbnails and big views draw still (thousands of entrance animations froze the page) */
    svg.classList.toggle('still', mini || c.k > +rule('animate_max_marks', 400));
    return { enc: enc, year: yr, timeField: tf, rows: rows, cats: c.catList || null };
  }

  /* anything made of rows can be drawn by the same engine: a menu's options, a dataset's connections (Will, 2026-12-16) */
  function adopt(id, title, fields, rows) {
    R.fields = R.fields.filter(function (f) { return f.dataset !== id; }).concat(fields.map(function (f) { return Object.assign({ dataset: id, about: '', unit: '', synthetic: '0', source_field: '' }, f); }));
    R.datasets = R.datasets.filter(function (d) { return d.id !== id; }); R.datasets.push({ id: id, title: title, kind: 'view', hidden: '1', best_for: '' }); D[id] = rows;
  }
  /* how a measure adds up in the view on screen: the view's own choice, else the model's default (r3) */
  var aggOf = function (ds, f) { var o = fieldOf(ds, f) || {}, a = hooks.vagg && hooks.vagg[f]; return a && o.kind === 'measure' && String(o.agg).indexOf('calc:') !== 0 ? a : o.agg; };
  /* R7-01: a measure whose marks can be added up (rows/aggregations.csv additive=1); averages, medians, min/max, countd and aggregate calculations cannot */
  var additive = function (ds, f) { return isAdditiveAgg(aggOf(ds, f)); };
  window.SUITE = { scopeOf: scopeOf, additive: additive, aggOf: aggOf, draw: draw, kit: { dict: dict, isNum: isNum, cmpVal: cmpVal, isAdditiveAgg: isAdditiveAgg, fmtPlain: fmtPlain, sortGroups: sortGroups, ylab: ylab, minmax: minmax, legend: legend, groupRows: groupRows, addUp: addUp, fitRow: fitRow, tw: tw, clip: clip, wrap: wrap, spreadY: spreadY, agg: agg, uniq: uniq, times: times, tscale: tscale, tticks: tticks, scale: scale, ext: ext, el: el, mark: mark, axes: axes, lab: lab, lerpColor: lerpColor, rng: rng }, R: R, D: D, hooks: hooks, adopt: adopt, render: render, fit: fit, fits: fits, fieldsOf: fieldsOf, fieldOf: fieldOf, rule: rule, byId: byId, times: times, fmt: fmt, slotsOf: slotsOf, load: load, loadAll: loadAll, loadHolds: loadHolds, prefetch: prefetch, isLoaded: isLoaded, ready: ready, relatedOf: relatedOf, loaded: loaded, lazyStats: lazyStats };
})();
