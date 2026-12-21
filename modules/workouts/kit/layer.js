/* layer.js: a semantic layer that reads rows, with the row kinds that replace Tableau's workarounds.
 *
 * Every rule a page needs is a row (fields.csv, measures.csv, controls.csv, sort.csv, layers.csv). This file only
 * knows how to read those row kinds:
 *   fields   kind time + bin        a date cut to a period, no DATETRUNC calc
 *            kind slot + start/end/step/cycle
 *                                  one row counts in every slot it overlaps (replaces a densification table)
 *            kind nearest|distance + target
 *                                  the nearest row of another table and the distance to it (replaces MAKEPOINT,
 *                                  DISTANCE and a cross join)
 *            kind band + of + edges   a number cut into named bands
 *            fill                  value for slots the data doesn't have (replaces ZN(LOOKUP()) / Show Missing)
 *   measures agg + of + where      the plain aggregate
 *            adjust                "lt 5000 * 10": a per-mark rule (the challenge's Sales (Modified))
 *            then + across (+ keep) a measure of a measure: work it out per `across` too, keep the top N if asked,
 *                                  then roll it up (replaces FIXED LOD and table calcs, AVG(SUM()) included)
 *            op + a + b            ratio, compare or subtract two measures at the same grain
 *            scale                 multiply (the "times 2" of a threshold)
 *   {name} anywhere in a row is the value of the control `name` (controls.csv), so a control sets a model value
 *   directly (replaces parameter + parameter action).
 */
(function (root) {
  'use strict';
  var SEP = '\u0001';

  function Layer(WK) {
    var R = WK.rows, T = {}, P = {}, memo = {}, derived = {};
    Object.keys(WK.tables).forEach(function (n) { T[n] = WK.tables[n]; });
    (R.controls || []).forEach(function (c) { P[c.id] = c.kind === 'number' ? +c.default : c.default; });

    function fieldRow(t, f) { return (R.fields || []).filter(function (r) { return r.table === t && r.name === f; })[0]; }
    function measureRow(m) { return (R.measures || []).filter(function (r) { return r.name === m; })[0]; }
    function sub(s) { return String(s == null ? '' : s).replace(/\{(\w+)\}/g, function (_, k) { return P[k] == null ? '' : P[k]; }); }
    function len(t) { var d = T[t].data, k = Object.keys(d)[0]; return k ? d[k].length : 0; }

    /* ---- per-row field values (raw columns or derived from rows) ---- */
    function col(t, f) {
      var key = t + '.' + f;
      if (derived[key]) return derived[key];
      var fr = fieldRow(t, f), d = T[t].data, n = len(t), out = new Array(n), i;
      if (!fr) { if (!d[f]) throw new Error('No field ' + f + ' in ' + t); return d[f]; }
      var src = fr.from && fr.from.indexOf('|') < 0 ? col(t, fr.from) : d[f];
      if (fr.kind === 'time' && fr.bin) for (i = 0; i < n; i++) out[i] = cut(src[i], fr.bin);
      else if (fr.kind === 'slot') {   /* list of slot starts this row covers */
        var s = col(t, fr.start), e = col(t, fr.end), step = +fr.step * 60000, cyc = fr.cycle === 'day' ? 864e5 : 0;
        for (i = 0; i < n; i++) {
          var a = Math.floor(s[i] / step) * step, z = e[i], ks = [];
          if (!(z > s[i])) z = s[i] + 1;   /* a zero-length wait still counts in its own slot */
          for (var v = a; v < z; v += step) ks.push(cyc ? ((v % cyc) + cyc) % cyc : v);
          out[i] = ks;
        }
      }
      else if (fr.kind === 'nearest' || fr.kind === 'distance') {
        var from = fr.from.split('|'), to = fr.target_cols.split('|'), tg = T[fr.target].data, lon = col(t, from[0]), lat = col(t, from[1]);
        var tlon = tg[to[0]], tlat = tg[to[1]], tkey = tg[fr.target_key];
        for (i = 0; i < n; i++) {
          var best = -1, bd = Infinity;
          for (var j = 0; j < tlon.length; j++) { var dd = metres(lon[i], lat[i], tlon[j], tlat[j]); if (dd < bd) { bd = dd; best = j; } }
          out[i] = fr.kind === 'nearest' ? tkey[best] : bd;
        }
      }
      else if (fr.kind === 'band') {
        var edges = fr.edges.split('|').map(Number), names = fr.names.split('|');
        for (i = 0; i < n; i++) { var b = 0; while (b < edges.length && src[i] >= edges[b]) b++; out[i] = names[b]; }
      }
      else if (fr.kind === 'num' && fr.scale) for (i = 0; i < n; i++) out[i] = src[i] * +fr.scale;
      else out = src;
      derived[key] = out;
      return out;
    }

    /* ---- filters: [{field, in:[...]}|{field, lo, hi}] plus row `where` text ---- */
    function keepRows(t, filters, where) {
      var n = len(t), ok = new Uint8Array(n).fill(1), fs = (filters || []).slice();
      if (where) sub(where).split(' and ').forEach(function (w) {
        var m = /^\s*(\w+)\s*(<=|>=|=|<|>|!=| in )\s*(.+?)\s*$/.exec(w); if (!m) throw new Error('Bad where: ' + w);
        fs.push({ field: m[1], op: m[2].trim(), val: m[3] });
      });
      fs.forEach(function (f) {
        var c = col(t, f.field), i;
        for (i = 0; i < n; i++) if (ok[i]) {
          var v = c[i], pass;
          if (f.in) pass = f.in.indexOf(v) >= 0 || f.in.indexOf(String(v)) >= 0;
          else if (f.op) {
            var w = f.op === 'in' ? f.val.split('|') : isNaN(+f.val) ? f.val : +f.val;
            pass = f.op === '=' ? String(v) === String(w) : f.op === '!=' ? String(v) !== String(w) : f.op === 'in' ? w.indexOf(String(v)) >= 0 :
              f.op === '<' ? v < w : f.op === '>' ? v > w : f.op === '<=' ? v <= w : v >= w;
          } else pass = (f.lo == null || v >= f.lo) && (f.hi == null || v <= f.hi);
          if (!pass) ok[i] = 0;
        }
      });
      return ok;
    }

    var AGG = {
      sum: function (a) { var s = 0; a.forEach(function (v) { s += +v || 0; }); return s; },
      count: function (a) { return a.length; },
      countd: function (a) { return new Set(a).size; },
      avg: function (a) { return a.length ? AGG.sum(a) / a.length : null; },
      min: function (a) { return a.length ? Math.min.apply(null, a) : null; },
      max: function (a) { return a.length ? Math.max.apply(null, a) : null; },
      any: function (a) { return a.some(Boolean) ? 1 : 0; }
    };

    /* ---- a measure at a grain: Map(key -> value) ---- */
    function at(t, dims, m, filters) {
      var mk = t + '|' + dims.join(',') + '|' + m + '|' + JSON.stringify(filters || []) + '|' + JSON.stringify(P);
      if (memo[mk]) return memo[mk];
      var mr = measureRow(m); if (!mr) throw new Error('No measure ' + m);
      var out = new Map(), i;
      if (mr.op) {
        var A = at(t, dims, mr.a, filters), B = at(t, dims, mr.b, filters);
        A.forEach(function (va, k) {
          var vb = B.get(k), v;
          if (mr.op === 'ratio') v = vb ? va / vb : null;
          else if (mr.op === 'minus') v = va - (vb || 0);
          else if (mr.op === 'gt') v = va > vb ? 1 : 0;
          else if (mr.op === 'ge') v = va >= vb ? 1 : 0;
          else if (mr.op === 'lt') v = va < vb ? 1 : 0;
          else if (mr.op === 'and') v = va && vb ? 1 : 0;
          out.set(k, v);
        });
      } else if (mr.then && dims.indexOf(sub(mr.across)) >= 0) {   /* asked at a grain that holds `across`: work it out without it, then hand each mark its group's value */
        var ax = dims.indexOf(sub(mr.across)), less = dims.filter(function (_, i) { return i !== ax; }), up = at(t, less, m, filters);
        at(t, dims, mr.of, filters).forEach(function (_, k) { var p = k.split(SEP); p.splice(ax, 1); out.set(k, up.get(p.join(SEP))); });
        memo[mk] = out; return out;   /* `up` already carries adjust and scale */
      } else if (mr.then) {   /* the measure of a measure */
        var across = sub(mr.across), inner = at(t, dims.concat([across]), mr.of, filters), groups = new Map();
        inner.forEach(function (v, k) {
          var parts = k.split(SEP), last = parts.pop(), g = parts.join(SEP);
          if (!groups.has(g)) groups.set(g, []);
          groups.get(g).push([last, v]);
        });
        var keepN = mr.keep ? +sub(mr.keep).replace(/top\s*/, '') : 0;
        groups.forEach(function (list, g) {
          if (keepN) list = list.slice().sort(function (x, y) { return y[1] - x[1]; }).slice(0, keepN);
          var v;
          if (mr.then === 'last' || mr.then === 'first') {
            var dom = domain(t, across, filters), want = mr.then === 'last' ? dom[dom.length - 1] : dom[0];
            var hit = list.filter(function (p) { return String(p[0]) === String(want); })[0];
            v = hit ? hit[1] : fillOf(t, across, mr.of);
          } else v = AGG[mr.then](list.map(function (p) { return p[1]; }));
          out.set(g, v);
        });
      } else {   /* plain aggregate, grouped on dims (slot dims fan out) */
        var ok = keepRows(t, filters, mr.where), cols = dims.map(function (d) { return col(t, d); }), vals = mr.of ? col(t, mr.of) : null;
        var bag = new Map(), n = len(t);
        for (i = 0; i < n; i++) if (ok[i]) {
          var keys = [''];
          cols.forEach(function (c, di) { var v = c[i], vs = Array.isArray(v) ? v : [v], nk = []; keys.forEach(function (k) { vs.forEach(function (x) { nk.push(di ? k + SEP + x : String(x)); }); }); keys = nk; });
          keys.forEach(function (k) { if (!bag.has(k)) bag.set(k, []); bag.get(k).push(vals ? vals[i] : 1); });
        }
        bag.forEach(function (a, k) { out.set(k, AGG[mr.agg || 'sum'](a)); });
      }
      if (mr.adjust) {   /* "lt 5000 * 10" */
        var q = sub(mr.adjust).split(/\s+/), cmp = q[0], lim = +q[1], op = q[2], by = +q[3];
        out.forEach(function (v, k) { if (v != null && (cmp === 'lt' ? v < lim : cmp === 'gt' ? v > lim : false)) out.set(k, op === '*' ? v * by : v + by); });
      }
      if (mr.scale) { var s = +sub(mr.scale); out.forEach(function (v, k) { if (v != null) out.set(k, v * s); }); }
      memo[mk] = out;
      return out;
    }

    function fillOf(t, d, m) { var fr = fieldRow(t, d); return fr && fr.fill !== undefined && fr.fill !== '' ? +fr.fill : null; }

    function domain(t, f, filters) {
      var ok = keepRows(t, filters), c = col(t, f), s = new Set(), i;
      for (i = 0; i < c.length; i++) if (ok[i]) (Array.isArray(c[i]) ? c[i] : [c[i]]).forEach(function (v) { s.add(v); });
      var fr = fieldRow(t, f), a = Array.from(s);
      if (fr && fr.order) { var o = fr.order.split('|'); a.sort(function (x, y) { return o.indexOf(String(x)) - o.indexOf(String(y)); }); }
      else a.sort(function (x, y) { return typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y)); });
      if (fr && fr.kind === 'slot' && fr.cycle === 'day') { var all = []; for (var v = 0; v < 864e5; v += +fr.step * 60000) all.push(v); return all; }
      return a;
    }

    /* ---- cells: one object per mark, with fill for the dims whose field row says so ---- */
    function cells(t, dims, measures, filters) {
      var maps = measures.map(function (m) { return at(t, dims, m, filters); });
      var keys = new Set(); maps[0].forEach(function (_, k) { keys.add(k); });
      var fillDims = dims.map(function (d) { var fr = fieldRow(t, d); return fr && fr.fill !== undefined && fr.fill !== ''; });
      if (fillDims.some(Boolean)) {
        var doms = dims.map(function (d, i) { return fillDims[i] ? domain(t, d, filters) : null; }), seen = new Map();
        keys.forEach(function (k) { var p = k.split(SEP), g = p.filter(function (_, i) { return !fillDims[i]; }).join(SEP); if (!seen.has(g)) seen.set(g, p); });
        seen.forEach(function (p) {
          var combos = [[]];
          dims.forEach(function (d, i) { var vs = fillDims[i] ? doms[i] : [p[i]], nc = []; combos.forEach(function (c) { vs.forEach(function (v) { nc.push(c.concat([String(v)])); }); }); combos = nc; });
          combos.forEach(function (c) { keys.add(c.join(SEP)); });
        });
      }
      var out = [];
      keys.forEach(function (k) {
        var p = k.split(SEP), o = { _key: k };
        dims.forEach(function (d, i) { var v = p[i]; o[d] = isNaN(+v) || v === '' ? v : +v; });
        measures.forEach(function (m, i) {
          var v = maps[i].get(k);
          var mr = measureRow(m), ax = mr && mr.then ? dims.indexOf(sub(mr.across)) : -1;
          if (v == null && ax >= 0) {   /* a filled mark still belongs to its group: hand it the group's value, never the fill */
            var pp = p.slice(); pp.splice(ax, 1); v = at(t, dims.filter(function (_, i) { return i !== ax; }), m, filters).get(pp.join(SEP));
          }
          if (v == null) { var f = dims.map(function (d) { return fillOf(t, d, m); }).filter(function (x) { return x != null; })[0]; v = f == null ? null : f; o['_filled_' + m] = v != null; }
          o[m] = v;
        });
        out.push(o);
      });
      return out;
    }

    /* ---- ordered sort keys (sort.csv) ---- */
    function order(t, dim, view, filters) {
      var keys = (R.sort || []).filter(function (s) { return s.view === view && (!s.when || sub(s.when.split('=')[1]) === String(P[s.when.split('=')[0]])); });
      var dom = domain(t, dim, filters), vals = keys.map(function (k) { return at(t, [dim], k.key, filters); });
      return dom.slice().sort(function (x, y) {
        for (var i = 0; i < keys.length; i++) {
          var a = vals[i].get(String(x)), b = vals[i].get(String(y)); a = a == null ? -Infinity : a; b = b == null ? -Infinity : b;
          if (a !== b) return keys[i].dir === 'asc' ? a - b : b - a;
        }
        return String(x).localeCompare(String(y));
      });
    }

    return {
      P: P, R: R, T: T, SEP: SEP, col: col, at: at, cells: cells, domain: domain, order: order, keepRows: keepRows, sub: sub,
      set: function (k, v) { P[k] = v; memo = {}; },
      field: fieldRow, measure: measureRow,
      rows: function (kind, view) { return (R[kind] || []).filter(function (r) { return !view || r.view === view || r.workout === view; }); }
    };
  }

  function cut(ms, bin) {
    if (ms == null) return null;
    var d = new Date(ms), y = d.getUTCFullYear(), m = d.getUTCMonth();
    if (bin === 'quarter') return Date.UTC(y, m - m % 3, 1);
    if (bin === 'month') return Date.UTC(y, m, 1);
    if (bin === 'year') return Date.UTC(y, 0, 1);
    if (bin === 'day') return Date.UTC(y, m, d.getUTCDate());
    return ms;
  }
  function metres(lon1, lat1, lon2, lat2) {
    var r = Math.PI / 180, a = Math.sin((lat2 - lat1) * r / 2), b = Math.sin((lon2 - lon1) * r / 2);
    return 2 * 6371008.8 * Math.asin(Math.sqrt(a * a + Math.cos(lat1 * r) * Math.cos(lat2 * r) * b * b));
  }

  root.Layer = Layer; root.Layer.metres = metres; root.Layer.cut = cut;
  if (typeof module !== 'undefined') module.exports = Layer;
})(typeof window !== 'undefined' ? window : globalThis);
