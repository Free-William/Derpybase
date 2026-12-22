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
 *            kind anchor + from + by (+ anchor_op=min|max)
 *                                  per-entity first/last value stamped onto every row (replaces FIXED cohort LOD)
 *            kind elapsed + start + end (+ unit=quarter|month|year|day|number)
 *                                  integer period offset from an anchor (replaces DATEDIFF cohort age)
 *            kind topn + from + by + keep (+ other, pin=last|first)
 *                                  dynamic Top N members + pinned "All Others" bucket re-aggregated from raw rows
 *                                  under active filters (replaces Top-N Set, Combined Set, +0/1 sort pill, COUNTD hack)
 *            fill (+ fill_until)   value for slots the data doesn't have; fill_until=observed stops cohort fill at
 *                                  each cohort's real maturity horizon so future periods are never zero-filled
 *   measures agg + of + where      the plain aggregate
 *            adjust                "lt 5000 * 10": a per-mark rule (the challenge's Sales (Modified))
 *            then + across (+ keep) a measure of a measure: work it out per `across` too, keep the top N or pin `at`
 *                                  a specific across value (e.g. age=0 cohort denominator), then roll it up
 *            running + of + across (+ target)
 *                                  sorted Pareto cumulative metrics (sum, share, rank, rank_pct, in_pareto,
 *                                  cross_count, cross_share); refuses negative values for Pareto share/crossing
 *            window + of + across + span (+ min_periods=full|<int>)
 *                                  gap-aware trailing rolling window (avg, sum, min, max) with edge-completeness guard
 *            op + a + b            ratio, compare or subtract two measures at the same grain
 *            scale                 multiply (the "times 2" of a threshold)
 *   {name} anywhere in a row is the value of the control `name` (controls.csv), so a control sets a model value
 *   directly (replaces parameter + parameter action).
 */
(function (root) {
  'use strict';
  var SEP = '\u0001';
  var RUNNING_OPS = { sum: 1, share: 1, rank: 1, rank_pct: 1, in_pareto: 1, cross_count: 1, cross_share: 1 };
  var NONNEG_RUNNING = { share: 1, in_pareto: 1, cross_count: 1, cross_share: 1 };
  var WINDOW_OPS = { avg: 1, sum: 1, min: 1, max: 1 };
  var ELAPSED_UNITS = { quarter: 1, month: 1, year: 1, day: 1, number: 1 };

  function Layer(WK) {
    var R = WK.rows, T = {}, P = {}, memo = {}, derived = {}, topnMemo = {};
    Object.keys(WK.tables).forEach(function (n) { T[n] = WK.tables[n]; });
    (R.controls || []).forEach(function (c) { P[c.id] = c.kind === 'number' ? +c.default : c.default; });

    function fieldRow(t, f) { return (R.fields || []).filter(function (r) { return r.table === t && r.name === f; })[0]; }
    function measureRow(m) { return (R.measures || []).filter(function (r) { return r.name === m; })[0]; }
    function sub(s) { return String(s == null ? '' : s).replace(/\{(\w+)\}/g, function (_, k) { return P[k] == null ? '' : P[k]; }); }
    function len(t) { var d = T[t].data, k = Object.keys(d)[0]; return k ? d[k].length : 0; }
    function fKey(filters) { return JSON.stringify(filters || []) + '|' + JSON.stringify(P); }

    /* ---- dynamic Top-N + "All Others" plan (depends on active filters and controls) ---- */
    function topnPlan(t, f, filters) {
      var fr = fieldRow(t, f);
      if (!fr || fr.kind !== 'topn') return null;
      var pk = t + '|' + f + '|' + fKey(filters);
      if (topnMemo[pk]) return topnMemo[pk];
      var byM = sub(fr.by), keepRaw = sub(fr.keep), nKeep = +keepRaw;
      if (!byM) throw new Error('topn field ' + f + ' requires `by` measure');
      if (!Number.isInteger(nKeep) || nKeep < 1) throw new Error('topn field ' + f + ' requires integer keep >= 1, got ' + keepRaw);
      var pin = sub(fr.pin || 'last') || 'last';
      if (pin !== 'last' && pin !== 'first') throw new Error('topn field ' + f + ' bad pin: ' + pin);
      var otherLabel = sub(fr.other || 'All Others') || 'All Others';
      var scores = at(t, [fr.from], byM, filters), entries = [];
      scores.forEach(function (v, k) { entries.push([k, v]); });
      entries.sort(function (a, b) {
        var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];
        if (bv !== av) return bv - av;
        return String(a[0]).localeCompare(String(b[0]));
      });
      var top = entries.slice(0, nKeep), rest = entries.slice(nKeep), map = new Map();
      top.forEach(function (e) { map.set(String(e[0]), String(e[0])); });
      if (rest.length) rest.forEach(function (e) { map.set(String(e[0]), otherLabel); });
      var plan = {
        from: fr.from, by: byM, keep: nKeep, otherLabel: otherLabel, pin: pin,
        top: top, rest: rest, map: map, hasOther: rest.length > 0,
        otherCount: rest.length, totalCount: entries.length
      };
      topnMemo[pk] = plan;
      return plan;
    }

    function bucketCol(t, f, filters) {
      var fr = fieldRow(t, f);
      if (!fr || fr.kind !== 'topn') return col(t, f);
      var plan = topnPlan(t, f, filters), src = col(t, fr.from), n = src.length, out = new Array(n);
      for (var i = 0; i < n; i++) {
        var mapped = plan.map.get(String(src[i]));
        out[i] = mapped === undefined ? String(src[i]) : mapped;
      }
      return out;
    }

    /* ---- per-row field values (raw columns or derived from rows) ---- */
    function col(t, f) {
      var key = t + '.' + f;
      if (derived[key]) return derived[key];
      var fr = fieldRow(t, f), d = T[t].data, n = len(t), out = new Array(n), i;
      if (!fr) { if (!d[f]) throw new Error('No field ' + f + ' in ' + t); return d[f]; }
      if (fr.kind === 'topn') return bucketCol(t, f);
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
      else if (fr.kind === 'anchor') {
        var aop = fr.anchor_op || 'min';
        if (aop !== 'min' && aop !== 'max') throw new Error('Bad anchor_op: ' + aop);
        if (!fr.by) throw new Error('anchor field ' + f + ' requires `by`');
        var byc = col(t, fr.by), bestBy = new Map();
        for (i = 0; i < n; i++) {
          var v2 = src[i]; if (v2 == null) continue;
          var bk = String(byc[i]);
          if (!bestBy.has(bk)) bestBy.set(bk, v2);
          else {
            var cur = bestBy.get(bk);
            var better = typeof v2 === 'number' && typeof cur === 'number'
              ? (aop === 'min' ? v2 < cur : v2 > cur)
              : (aop === 'min' ? String(v2) < String(cur) : String(v2) > String(cur));
            if (better) bestBy.set(bk, v2);
          }
        }
        for (i = 0; i < n; i++) { var v3 = bestBy.get(String(byc[i])); out[i] = v3 === undefined ? null : v3; }
      }
      else if (fr.kind === 'elapsed') {
        var unit = fr.unit || 'number';
        if (!ELAPSED_UNITS[unit]) throw new Error('Bad elapsed unit: ' + unit);
        var sc = col(t, fr.start), ec = col(t, fr.end);
        for (i = 0; i < n; i++) out[i] = elapsedVal(sc[i], ec[i], unit);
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

    function applyOp(op, va, vb) {
      if (op === 'ratio') return vb ? va / vb : null;
      if (op === 'minus') return va == null ? null : va - (vb || 0);
      if (op === 'gt') return va != null && vb != null && va > vb ? 1 : 0;
      if (op === 'ge') return va != null && vb != null && va >= vb ? 1 : 0;
      if (op === 'lt') return va != null && vb != null && va < vb ? 1 : 0;
      if (op === 'and') return va && vb ? 1 : 0;
      throw new Error('Bad op: ' + op);
    }

    function parseTarget(raw) {
      var s = sub(raw == null || raw === '' ? '80%' : raw).trim();
      var v = s.slice(-1) === '%' ? parseFloat(s.slice(0, -1)) / 100 : +s;
      if (!(v > 0 && v <= 1)) throw new Error('Pareto target must be in (0, 1] or (0%, 100%], got ' + s);
      return v;
    }

    /* ---- a measure at a grain: Map(key -> value) ---- */
    function at(t, dims, m, filters) {
      var mk = t + '|' + dims.join(',') + '|' + m + '|' + fKey(filters);
      if (memo[mk]) return memo[mk];
      var mr = measureRow(m); if (!mr) throw new Error('No measure ' + m);
      var out = new Map(), i;
      if (mr.op) {
        var A = at(t, dims, mr.a, filters), B = at(t, dims, mr.b, filters);
        A.forEach(function (va, k) { out.set(k, applyOp(mr.op, va, B.get(k))); });
      } else if (mr.running) {
        if (!RUNNING_OPS[mr.running]) throw new Error('Bad running op: ' + mr.running);
        var rAcross = sub(mr.across), rAx = dims.indexOf(rAcross);
        var isSummary = mr.running === 'cross_count' || mr.running === 'cross_share';
        if (!isSummary && rAx < 0) throw new Error('running measure ' + m + ' requires ' + rAcross + ' in dims');
        var tgt = parseTarget(mr.target);
        var partDims = dims.filter(function (d) { return d !== rAcross; });
        var innerDims = partDims.concat([rAcross]);
        var rInner = at(t, innerDims, mr.of, filters), rGroups = new Map();
        rInner.forEach(function (v, k) {
          var parts = k.split(SEP), ent = parts.pop(), pk = parts.join(SEP);
          if (!rGroups.has(pk)) rGroups.set(pk, []);
          rGroups.get(pk).push([ent, v]);
        });
        rGroups.forEach(function (list, pk) {
          list.sort(function (a, b) {
            var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];
            if (bv !== av) return bv - av;
            return String(a[0]).localeCompare(String(b[0]));
          });
          var total = 0;
          for (i = 0; i < list.length; i++) {
            var lv = list[i][1];
            if (NONNEG_RUNNING[mr.running] && lv != null && lv < 0) {
              throw new Error('Pareto measure ' + m + ' refuses negative value (' + lv + ') for ' + list[i][0]);
            }
            total += lv || 0;
          }
          var cum = 0, cnt = list.length, cc = 0, perEnt = [];
          for (i = 0; i < cnt; i++) {
            var prevShare = total > 0 ? cum / total : null;
            cum += (list[i][1] || 0);
            var cumShare = total > 0 ? cum / total : null;
            var inP = total > 0 && prevShare < tgt ? 1 : 0;
            if (inP) cc++;
            perEnt.push({ ent: list[i][0], sum: cum, share: cumShare, rank: i + 1, rank_pct: cnt ? (i + 1) / cnt : null, in_pareto: inP });
          }
          var summaryVal = mr.running === 'cross_count' ? cc : (cnt && total > 0 ? cc / cnt : null);
          if (isSummary && rAx < 0) {
            out.set(pk, summaryVal);
          } else {
            var pParts = partDims.length ? pk.split(SEP) : [];
            perEnt.forEach(function (e) {
              var full = pParts.slice(); full.splice(rAx, 0, e.ent);
              out.set(full.join(SEP), isSummary ? summaryVal : e[mr.running]);
            });
          }
        });
      } else if (mr.window) {
        if (!WINDOW_OPS[mr.window]) throw new Error('Bad window op: ' + mr.window);
        var wAcross = sub(mr.across), wAx = dims.indexOf(wAcross);
        if (wAx < 0) throw new Error('window measure ' + m + ' requires ' + wAcross + ' in dims');
        var spanRaw = sub(mr.span), span = +spanRaw;
        if (!Number.isInteger(span) || span < 1) throw new Error('window measure ' + m + ' requires integer span >= 1, got ' + spanRaw);
        var mpRaw = sub(mr.min_periods || 'full').trim();
        var minP = !mpRaw || mpRaw === 'full' ? span : +mpRaw;
        if (!Number.isInteger(minP) || minP < 1 || minP > span) throw new Error('window measure ' + m + ' bad min_periods: ' + mpRaw);
        var wDom = domain(t, wAcross, filters), wFill = fillOf(t, wAcross, mr.of);
        var wPartDims = dims.filter(function (d) { return d !== wAcross; });
        var wInner = at(t, dims, mr.of, filters), wGroups = new Map();
        wInner.forEach(function (v, k) {
          var parts = k.split(SEP), av = parts.splice(wAx, 1)[0], pk = parts.join(SEP);
          if (!wGroups.has(pk)) wGroups.set(pk, new Map());
          wGroups.get(pk).set(av, v);
        });
        wGroups.forEach(function (byA, pk) {
          var pParts = wPartDims.length ? pk.split(SEP) : [];
          for (i = 0; i < wDom.length; i++) {
            var dk = String(wDom[i]);
            if (wFill == null && !byA.has(dk)) continue;
            var vals = [];
            for (var j = Math.max(0, i - span + 1); j <= i; j++) {
              var jk = String(wDom[j]), vv = byA.has(jk) ? byA.get(jk) : wFill;
              if (vv != null) vals.push(vv);
            }
            var res = vals.length < minP ? null : AGG[mr.window](vals);
            var full = pParts.slice(); full.splice(wAx, 0, dk);
            out.set(full.join(SEP), res);
          }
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
        var keepN = mr.then !== 'at' && mr.keep ? +sub(mr.keep).replace(/top\s*/, '') : 0;
        groups.forEach(function (list, g) {
          if (keepN) list = list.slice().sort(function (x, y) { return y[1] - x[1]; }).slice(0, keepN);
          var v;
          if (mr.then === 'at') {
            var wantAt = String(sub(mr.keep));
            var hitAt = list.filter(function (p) { return String(p[0]) === wantAt; })[0];
            v = hitAt ? hitAt[1] : null;
          } else if (mr.then === 'last' || mr.then === 'first') {
            var dom = domain(t, across, filters), want = mr.then === 'last' ? dom[dom.length - 1] : dom[0];
            var hit = list.filter(function (p) { return String(p[0]) === String(want); })[0];
            v = hit ? hit[1] : fillOf(t, across, mr.of);
          } else v = AGG[mr.then](list.map(function (p) { return p[1]; }));
          out.set(g, v);
        });
      } else {   /* plain aggregate, grouped on dims (slot dims fan out; topn dims remap dynamically) */
        var ok = keepRows(t, filters, mr.where), cols = dims.map(function (d) { return bucketCol(t, d, filters); }), vals = mr.of ? col(t, mr.of) : null;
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

    /* ---- maturity horizon for an elapsed field with fill_until=observed ---- */
    function maturity(t, ageField, filters) {
      var fr = fieldRow(t, ageField);
      if (!fr || fr.kind !== 'elapsed') throw new Error('maturity requires elapsed field: ' + ageField);
      var ok = keepRows(t, filters), endCol = col(t, fr.end), startCol = col(t, fr.start);
      var maxEnd = null, starts = new Set(), i;
      for (i = 0; i < ok.length; i++) if (ok[i]) {
        if (endCol[i] != null && (maxEnd == null || endCol[i] > maxEnd)) maxEnd = endCol[i];
        if (startCol[i] != null) starts.add(startCol[i]);
      }
      var out = new Map();
      starts.forEach(function (sv) { out.set(String(sv), maxEnd == null ? 0 : elapsedVal(sv, maxEnd, fr.unit || 'number')); });
      return out;
    }

    function domain(t, f, filters) {
      var fr = fieldRow(t, f);
      if (fr && fr.kind === 'topn') {
        var plan = topnPlan(t, f, filters);
        var list = plan.top.map(function (e) { return e[0]; });
        if (plan.hasOther) { if (plan.pin === 'first') list.unshift(plan.otherLabel); else list.push(plan.otherLabel); }
        return list;
      }
      var ok = keepRows(t, filters), c = col(t, f), s = new Set(), i;
      for (i = 0; i < c.length; i++) if (ok[i]) (Array.isArray(c[i]) ? c[i] : [c[i]]).forEach(function (v) { if (v != null) s.add(v); });
      var a = Array.from(s);
      if (fr && fr.order) { var o = fr.order.split('|'); a.sort(function (x, y) { return o.indexOf(String(x)) - o.indexOf(String(y)); }); }
      else a.sort(function (x, y) { return typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y)); });
      if (fr && fr.kind === 'slot' && fr.cycle === 'day') { var all = []; for (var v = 0; v < 864e5; v += +fr.step * 60000) all.push(v); return all; }
      if (fr && fr.kind === 'elapsed' && fr.fill !== undefined && fr.fill !== '' && a.length) {
        var hi = a[a.length - 1], full = [];
        for (var e2 = 0; e2 <= hi; e2++) full.push(e2);
        return full;
      }
      return a;
    }

    /* ---- cells: one object per mark, with fill (and maturity boundary) for the dims whose field row says so ---- */
    function cells(t, dims, measures, filters) {
      var maps = measures.map(function (m) { return at(t, dims, m, filters); });
      var keys = new Set(); maps.forEach(function (mp) { mp.forEach(function (_, k) { keys.add(k); }); });
      var fillDims = dims.map(function (d) { var fr = fieldRow(t, d); return fr && fr.fill !== undefined && fr.fill !== ''; });
      if (fillDims.some(Boolean)) {
        var doms = dims.map(function (d, i) { return fillDims[i] ? domain(t, d, filters) : null; }), seen = new Map();
        var mats = dims.map(function (d, i) {
          var fr = fieldRow(t, d);
          if (!fillDims[i] || !fr || fr.kind !== 'elapsed' || sub(fr.fill_until || '') !== 'observed') return null;
          return { map: maturity(t, d, filters), startIdx: dims.indexOf(fr.start) };
        });
        keys.forEach(function (k) { var p = k.split(SEP), g = p.filter(function (_, i) { return !fillDims[i]; }).join(SEP); if (!seen.has(g)) seen.set(g, p); });
        seen.forEach(function (p) {
          var combos = [[]];
          dims.forEach(function (d, i) {
            var vs;
            if (fillDims[i]) {
              vs = doms[i];
              if (mats[i] && mats[i].startIdx >= 0) {
                var lim = mats[i].map.get(String(p[mats[i].startIdx]));
                if (lim != null) vs = vs.filter(function (v) { return +v <= lim; });
              }
            } else vs = [p[i]];
            var nc = [];
            combos.forEach(function (c) { vs.forEach(function (v) { nc.push(c.concat([String(v)])); }); });
            combos = nc;
          });
          combos.forEach(function (c) { keys.add(c.join(SEP)); });
        });
      }
      var topnIdx = -1, topnP = null;
      dims.forEach(function (d, i) { var fr = fieldRow(t, d); if (fr && fr.kind === 'topn') { topnIdx = i; topnP = topnPlan(t, d, filters); } });
      var out = [];
      keys.forEach(function (k) {
        var p = k.split(SEP), o = { _key: k };
        dims.forEach(function (d, i) { var v = p[i]; o[d] = isNaN(+v) || v === '' ? v : +v; });
        if (topnP) {
          var isO = topnP.hasOther && String(p[topnIdx]) === topnP.otherLabel;
          o._is_other = isO;
          o._bucket_count = isO ? topnP.otherCount : 1;
        }
        function resolveMeasure(m, mp) {
          var v = mp ? mp.get(k) : undefined;
          var mr = measureRow(m);
          if (v !== undefined) return { v: v, filled: false };
          if (mr && mr.window) return { v: null, filled: false };
          var ax = mr && mr.then ? dims.indexOf(sub(mr.across)) : -1;
          if (ax >= 0) {   /* a filled mark still belongs to its group: hand it the group's value, never the fill */
            var pp = p.slice(); pp.splice(ax, 1);
            return { v: at(t, dims.filter(function (_, i) { return i !== ax; }), m, filters).get(pp.join(SEP)), filled: false };
          }
          if (mr && mr.op) {
            var ra = resolveMeasure(mr.a, at(t, dims, mr.a, filters));
            var rb = resolveMeasure(mr.b, at(t, dims, mr.b, filters));
            return { v: applyOp(mr.op, ra.v, rb.v), filled: false };
          }
          var f = dims.map(function (d) { return fillOf(t, d, m); }).filter(function (x) { return x != null; })[0];
          return { v: f == null ? null : f, filled: f != null };
        }
        measures.forEach(function (m, i) {
          var r = resolveMeasure(m, maps[i]);
          if (r.filled) o['_filled_' + m] = true;
          o[m] = r.v;
        });
        out.push(o);
      });
      return out;
    }

    /* ---- ordered sort keys (sort.csv), honoring topn pin=last|first ---- */
    function order(t, dim, view, filters) {
      var keys = (R.sort || []).filter(function (s) { return s.view === view && (!s.when || sub(s.when.split('=')[1]) === String(P[s.when.split('=')[0]])); });
      var dom = domain(t, dim, filters), vals = keys.map(function (k) { return at(t, [dim], sub(k.key), filters); });
      var fr = fieldRow(t, dim), plan = fr && fr.kind === 'topn' ? topnPlan(t, dim, filters) : null;
      return dom.slice().sort(function (x, y) {
        if (plan && plan.hasOther) {
          var xo = String(x) === plan.otherLabel, yo = String(y) === plan.otherLabel;
          if (xo !== yo) return plan.pin === 'first' ? (xo ? -1 : 1) : (xo ? 1 : -1);
        }
        for (var i = 0; i < keys.length; i++) {
          var a = vals[i].get(String(x)), b = vals[i].get(String(y)); a = a == null ? -Infinity : a; b = b == null ? -Infinity : b;
          if (a !== b) return keys[i].dir === 'asc' ? a - b : b - a;
        }
        return String(x).localeCompare(String(y));
      });
    }

    return {
      P: P, R: R, T: T, SEP: SEP, col: col, at: at, cells: cells, domain: domain, order: order, keepRows: keepRows, sub: sub,
      maturity: maturity, bucketMeta: function (t, dim, filters) { return topnPlan(t, dim, filters); },
      set: function (k, v) { P[k] = v; memo = {}; topnMemo = {}; },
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
  function elapsedVal(a, b, unit) {
    if (a == null || b == null) return null;
    if (unit === 'number') return Number(b) - Number(a);
    var da = new Date(a), db = new Date(b);
    if (unit === 'year') return db.getUTCFullYear() - da.getUTCFullYear();
    if (unit === 'month') return (db.getUTCFullYear() - da.getUTCFullYear()) * 12 + (db.getUTCMonth() - da.getUTCMonth());
    if (unit === 'quarter') return (db.getUTCFullYear() - da.getUTCFullYear()) * 4 + (Math.floor(db.getUTCMonth() / 3) - Math.floor(da.getUTCMonth() / 3));
    if (unit === 'day') return Math.round((db.getTime() - da.getTime()) / 864e5);
    throw new Error('Bad elapsed unit: ' + unit);
  }
  function metres(lon1, lat1, lon2, lat2) {
    var r = Math.PI / 180, a = Math.sin((lat2 - lat1) * r / 2), b = Math.sin((lon2 - lon1) * r / 2);
    return 2 * 6371008.8 * Math.asin(Math.sqrt(a * a + Math.cos(lat1 * r) * Math.cos(lat2 * r) * b * b));
  }

  root.Layer = Layer; root.Layer.metres = metres; root.Layer.cut = cut; root.Layer.elapsedVal = elapsedVal;
  if (typeof module !== 'undefined') module.exports = Layer;
})(typeof window !== 'undefined' ? window : globalThis);
