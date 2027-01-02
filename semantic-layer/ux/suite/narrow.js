/* Narrow, then order up (Lane S, Studio suite):
   1. Save a narrowed selection on a key-level dataset (key_kind in rows/objects.csv) as a named key flag (proposed, origin=narrowing).
   2. Profile the set against everyone in the browser from rows/signals.csv (embedded by build.py).
   3. Order up fitting views from rows/pick_rules.csv (no rule fires on a constant field; small-number stop < min_keys).
   4. Build a proposed custom layer ("Your layer") from rows/mart_rules.csv with kept & dropped reasons, and open Studio on just those fields with the flag applied.
   5. Present both hand-off takes from rows/takes.csv: Take A (loot drop right rail) and Take B (mission brief top drawer with flow lines), switchable, reduced-motion aware, sound via FEEL only (off by default). */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN;
  var NS = 'http://www.w3.org/2000/svg', $ = function (q, r) { return (r || document).querySelector(q); };
  var store = {
    get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };

  function nnRows() { return R.narrow_next || { signals: [], pick_rules: [], mart_rules: [], takes: [], steps: [] }; }
  function keyKind(ds) {
    var O = window.SUITE_OBJ;
    return O && O.X ? (O.X.one('dataset:' + ds, 'key_kind') || '') : '';
  }
  function weightOf(r, hasRowsCol) {
    if (!hasRowsCol) return 1;
    var n = Number(r && r.rows);
    return isFinite(n) && n > 0 ? n : 1;
  }
  function hasCountRows(ds) {
    return S.fieldsOf(ds).some(function (f) { return f.field === 'rows' && f.kind === 'measure'; });
  }
  function flabel(ds, f) {
    var fo = S.fieldOf(ds, f);
    return fo ? (ds === st.ds ? F.label(fo) : fo.label) : f;
  }
  function slug(s) { return String(s || 'flag').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'flag'; }
  function isFilled(v) { return v !== '' && v !== null && v !== undefined; }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  function pct(x) { return Math.round(x * 100) + '%'; }
  function fmtN(x) { return typeof x === 'number' && isFinite(x) ? (Math.abs(x) >= 100 ? Math.round(x).toLocaleString() : (Math.round(x * 100) / 100).toString()) : String(x); }
  function play(cue) { if (window.FEEL && window.FEEL.sound) window.FEEL.play(cue, { force: false }); }

  /* ---- thresholds come from modules/narrow-next/rows/limits.csv, shared with the kernel lane (narrow_next.py) ---- */
  function LIM(name, fallback) {
    var r = (nnRows().limits || []).filter(function (x) { return x.name === name; })[0];
    var v = r ? parseFloat(r.value) : NaN;
    return isFinite(v) ? v : fallback;
  }
  function parseMinKeys() { return LIM('min_keys', 11); }

  /* ---- weighted quantile / median / IQR ---- */
  function weightedQuantile(pairs, q) {
    if (!pairs.length) return null;
    pairs.sort(function (a, b) { return a[0] - b[0]; });
    var tot = pairs.reduce(function (s, p) { return s + p[1]; }, 0);
    if (!tot) return null;
    var target = q * tot, acc = 0;
    for (var i = 0; i < pairs.length; i++) {
      acc += pairs[i][1];
      if (acc >= target) return pairs[i][0];
    }
    return pairs[pairs.length - 1][0];
  }
  function statsMeasure(rows, f, hasW) {
    var ps = [];
    rows.forEach(function (r) { if (num(r[f])) ps.push([r[f], weightOf(r, hasW)]); });
    if (!ps.length) return { n: 0, med: null, q1: null, q3: null, iqr: 0 };
    var med = weightedQuantile(ps.slice(), 0.5), q1 = weightedQuantile(ps.slice(), 0.25), q3 = weightedQuantile(ps.slice(), 0.75);
    return { n: ps.reduce(function (s, p) { return s + p[1]; }, 0), med: med, q1: q1, q3: q3, iqr: Math.abs((q3 || 0) - (q1 || 0)) };
  }

  /* ---- saved key flags store ---- */
  function flagsKey(ds) { return 'suite.flags.' + (ds || st.ds); }
  function flagsOf(ds) { return store.get(flagsKey(ds || st.ds)) || []; }
  function saveFlagRecord(ds, rec) {
    var list = flagsOf(ds).filter(function (x) { return x.flag !== rec.flag; });
    list.unshift(rec);
    store.set(flagsKey(ds), list.slice(0, 30));
    return rec;
  }

  /* ---- take state (A: loot drop right rail, B: mission brief top drawer) ---- */
  var qs = new URLSearchParams(location.search);
  var take = (qs.get('take') || store.get('suite.narrow.take') || 'A').toUpperCase();
  if (take !== 'A' && take !== 'B') take = 'A';
  var ui = { open: false, folded: false, tab: 'brief', flag: null, prof: null, picks: [], mart: null, showLayerA: false, activePick: -1 };

  function setTake(t, quiet) {
    t = String(t || '').toUpperCase() === 'B' ? 'B' : 'A';
    take = t;
    store.set('suite.narrow.take', take);
    if (ui.open && ui.flag) renderHandoff(true);
    if (!quiet) {
      var tr = nnRows().takes.filter(function (x) { return x.take === take; })[0];
      A.toast('Narrowing hand-off: Take ' + take + ' · ' + (take === 'A' ? 'Loot drop (right rail)' : 'Mission brief (top drawer)') + (tr ? ' — ' + tr.how_it_feels : ''));
    }
    return take;
  }

  /* ---- canonical flag membership: one definition shared by profile, mini previews, openPick and openLayer ---- */
  function sortedUniqueNums(arr) {
    var seen = {}, out = [];
    (arr || []).forEach(function (v) {
      var n = Number(v);
      if (isFinite(n) && n >= 0 && Math.floor(n) === n && !seen[n]) { seen[n] = 1; out.push(n); }
    });
    return out.sort(function (a, b) { return a - b; });
  }
  function predicateIndices(all, filter) {
    if (!filter || !all || !all.length) return [];
    var out = [];
    if (filter.length === 2) {
      for (var i = 0; i < all.length; i++) if (all[i][filter[0]] === filter[1]) out.push(i);
      return out;
    }
    if (filter[0] === 'rid') {
      return sortedUniqueNums(filter[2]).filter(function (idx) { return idx < all.length; });
    }
    if (window.SUITE_FILTERS) {
      var kept = SUITE_FILTERS.apply(all, [filter]);
      var idxSet = {};
      kept.forEach(function (r) { var idx = all.indexOf(r); if (idx >= 0) idxSet[idx] = 1; });
      return Object.keys(idxSet).map(Number).sort(function (a, b) { return a - b; });
    }
    return [];
  }
  function sameIndices(a, b) {
    if (!a || !b || a.length !== b.length) return false;
    for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
    return true;
  }
  function membershipFilter(ds, flag) {
    if (!flag) return null;
    var all = S.D[ds] || [];
    if (flag.keys && flag.keys.length) {
      var want = sortedUniqueNums(flag.keys).filter(function (idx) { return idx < all.length; });
      if (flag.filter && flag.filter[0] !== 'rid' && sameIndices(want, predicateIndices(all, flag.filter))) {
        return flag.filter;
      }
      return ['rid', '', want];
    }
    return flag.filter || null;
  }

  /* ---- Step 1-2: build & save a key flag from a selection or single mark ---- */
  function extractSelection(c) {
    var ds = st.ds, kk = keyKind(ds);
    if (!kk) return { error: 'Save as a key flag needs a key-level dataset (such as ou-students or gb-students).' };
    var all = S.D[ds] || [], base = (A.last && A.last().rows) || all, seen = [], rows = [];
    var members = c && c.kind === 'marks' ? c.members : c && c.info ? [{ filt: c.info.filt, rows: c.info.rows, say: c.info.say }] : [];
    if (!members.length) return { error: 'Pick at least one mark first.' };
    var kinds = members.map(function (m) { return m.keyKind || kk; }).filter(function (x, i, a) { return a.indexOf(x) === i; });
    if (kinds.length > 1) return { error: 'Refused: selection mixes two key kinds (' + kinds.join(', ') + ').' };
    members.forEach(function (m) {
      var rs = m.rows && m.rows.length ? m.rows : (m.filt ? base.filter(function (r) { return r[m.filt[0]] === m.filt[1]; }) : []);
      rs.forEach(function (r) { var idx = all.indexOf(r); if (idx >= 0 && seen.indexOf(idx) < 0) { seen.push(idx); rows.push(r); } });
    });
    if (!rows.length) return { error: 'No rows found behind the selected marks.' };
    seen = sortedUniqueNums(seen);
    rows = seen.map(function (idx) { return all[idx]; });
    var commonField = members.every(function (m) { return m.filt && m.filt[0] === members[0].filt[0]; }) ? members[0].filt[0] : null;
    var vals = commonField ? members.map(function (m) { return m.filt[1]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }) : [];
    var predExpr = '', predFilter = null, narrowFields = [], fixedFields = [];
    if (commonField && vals.length === 1) {
      predExpr = commonField + ' = ' + JSON.stringify(vals[0]);
      predFilter = [commonField, vals[0]];
      narrowFields = [commonField];
      fixedFields = [commonField];
    } else if (commonField && vals.length > 1) {
      predExpr = commonField + ' in (' + vals.map(function (v) { return JSON.stringify(v); }).join(', ') + ')';
      predFilter = ['in', commonField, vals.slice()];
      narrowFields = [commonField];
    } else {
      narrowFields = members.map(function (m) { return m.filt && m.filt[0]; }).filter(function (x, i, a) { return x && a.indexOf(x) === i; });
    }
    /* the view's own filters are part of the narrowing: a mark picked under "grade = 9" is 79 students, not the 320 its
       one value would reopen as once the grade filter is cleared (Codex BEAST, post-merge finding on PR 994) */
    var ctx = (st.filters || []).filter(function (f) { return f && f[0] !== 'rid' && f[0] !== 'grp'; });
    var ctxText = ctx.map(function (f) {
      if (f.length === 2) return f[0] + ' = ' + JSON.stringify(f[1]);
      if (f[0] === 'in' || f[0] === 'nin') return f[1] + (f[0] === 'nin' ? ' not in (' : ' in (') + (f[2] || []).map(function (v) { return JSON.stringify(v); }).join(', ') + ')';
      return JSON.stringify(f);
    });
    ctx.forEach(function (f) {
      var field = f.length === 2 ? f[0] : f[1];
      if (!field) return;
      if (narrowFields.indexOf(field) < 0) narrowFields.push(field);
      if ((f.length === 2 || (f[0] === 'in' && (f[2] || []).length === 1)) &&
          fixedFields.indexOf(field) < 0) fixedFields.push(field);
    });
    /* Step 2 check: re-running filter against full dataset must return the exact saved keys; otherwise bind exact rid snapshot
       (Antigravity, narrow-next-ghost); either way the view filters are spelled into the expression */
    var predExact = predFilter && sameIndices(seen, predicateIndices(all, predFilter));
    var filter = predExact ? predFilter : ['rid', '', seen.slice()];
    var expr = predExact
      ? predExpr
      : (predExpr ? (predExpr + ' · snapshot (' + seen.length + ' rows)') : ('keys(' + seen.length + ' rows)'));
    if (ctxText.length) expr = expr + ' and ' + ctxText.join(' and ');
    var hasW = hasCountRows(ds);
    var keyCount = rows.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0);
    var allKeys = all.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0);
    var defLabel = commonField
      ? (vals.length <= 2 ? vals.join(' + ') : flabel(ds, commonField) + ' (' + vals.length + ' picked)')
      : (members.length + ' picked ' + kk + 's');
    return {
      ds: ds, kind: kk, expr: expr, filter: filter, keys: seen, rows: rows,
      key_count: keyCount, all_keys: allKeys, row_count: rows.length,
      narrow_fields: narrowFields, fixed_fields: fixedFields, default_label: defLabel, view_filters: ctx
    };
  }

  function rowsForFlag(ds, flag) {
    var all = S.D[ds] || [];
    var flt = membershipFilter(ds, flag);
    if (!flt) return [];
    if (flt[0] === 'rid') return flt[2].map(function (i) { return all[i]; }).filter(Boolean);
    if (flt.length === 2) return all.filter(function (r) { return r[flt[0]] === flt[1]; });
    if (window.SUITE_FILTERS) return SUITE_FILTERS.apply(all, [flt]);
    return [];
  }

  /* ---- Step 3: Profile the set against everyone (rows/signals.csv) ---- */
  function periodIndex(value, unit) {
    var date = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(value);
    if (!date) return Number(value);
    if (date[3] && !/^month/i.test(unit)) return Date.UTC(+date[1], +date[2] - 1, +date[3]) / 86400000;
    return +date[1] * 12 + +date[2];
  }

  function concentration(counts) {
    var weights = Object.values(counts), total = weights.reduce(function (a, b) { return a + b; }, 0);
    return weights.reduce(function (a, n) { return a + Math.pow(n / total, 2); }, 0);
  }

  function profile(ds, flag) {
    var all = S.D[ds] || [], set = rowsForFlag(ds, flag), hasW = hasCountRows(ds);
    var fs = S.fieldsOf(ds), minKeys = parseMinKeys();
    var setN = set.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0);
    var allN = all.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0) || 1;
    var rid = 0, nextId = function () { return 'prof:' + (++rid); };
    var fieldStats = {}, signals = [];

    /* Per-field coverage & distinct stats (used by both signals and mart_rules) */
    fs.forEach(function (f) {
      var fn = f.field, covS = 0, covA = 0, eligible = 0, valsS = {}, valsA = {};
      set.forEach(function (r) {
        var w = weightOf(r, hasW), v = r[fn];
        if (f.kind === 'measure' ? num(v) : isFilled(v)) eligible += w;
        if (isFilled(v)) { covS += w; valsS[String(v)] = (valsS[String(v)] || 0) + w; }
      });
      all.forEach(function (r) {
        var w = weightOf(r, hasW), v = r[fn];
        if (isFilled(v)) { covA += w; valsA[String(v)] = (valsA[String(v)] || 0) + w; }
      });
      var distinctS = Object.keys(valsS).length, distinctA = Object.keys(valsA).length;
      fieldStats[fn] = {
        field: fn, label: flabel(ds, fn), kind: f.kind,
        filled_keys: eligible, coverage_in_set: setN ? covS / setN : 0, coverage_all: covA / allN,
        distinct_in_set: distinctS, distinct_all: distinctA,
        vals_set: valsS, vals_all: valsA,
        constant: distinctS <= 1,
        row_id: nextId(),
        how_js: 'coverage(set.' + fn + ') = ' + pct(setN ? covS / setN : 0) + ', distinct = ' + distinctS
      };
    });

    /* Small-number rule (size signal): stop before lifts when keys < min_keys */
    if (setN < minKeys) {
      signals.push({
        row_id: nextId(), signal: 'size', field: '', label: 'Set size',
        n: Math.round(setN), min_keys: minKeys, score: 100,
        how_js: 'sum(weight(set)) = ' + Math.round(setN) + ' < ' + minKeys
      });
      return { ds: ds, flag: flag.flag, set_keys: setN, all_keys: allN, min_keys: minKeys, small_stop: true, fields: fieldStats, signals: signals };
    }

    var fixed = {}; (flag.fixed_fields || []).forEach(function (x) { fixed[x] = 1; });
    // Keep coverage for the mart, but every signal (including pairs and levels)
    // must use only fields with enough contributing keys.
    fs = fs.filter(function (f) { return fieldStats[f.field].filled_keys >= minKeys; });
    var spanMin = LIM('span', 3);
    var shiftHi = LIM('shift_high', 1.5);
    var shiftLo = LIM('shift_low', 0.67);
    var overLiftMin = LIM('lift', 2);
    var goneShareMin = LIM('gone', 0.05);
    var iqrMin = LIM('iqr', 0.5);
    var pairLiftMin = LIM('lift', 2);
    var hierMin = LIM('levels', 2);

    /* time_span & time_shift */
    fs.filter(function (f) { return f.kind === 'time' && !fieldStats[f.field].constant; }).forEach(function (f) {
      var tsSet = S.times(set, f.field), tsAll = S.times(all, f.field);
      var periods = new Set(tsSet.filter(isFilled).map(function (v) { return periodIndex(v, f.unit); }).filter(Number.isFinite));
      var first = Infinity, last = -Infinity;
      periods.forEach(function (v) { first = Math.min(first, v); last = Math.max(last, v); });
      var span = last - first;
      if (periods.size >= LIM('periods', 3) && span >= spanMin) {
        signals.push({
          row_id: nextId(), signal: 'time_span', field: f.field, label: flabel(ds, f.field),
          span: span, periods: periods.size, grain: (f.unit || 'period').toLowerCase(), score: span,
          how_js: 'periods(set.' + f.field + ') = ' + periods.size + ', span = ' + span
        });
      }
      if (tsAll.length >= 2) {
        var cut = tsAll[Math.floor((tsAll.length * 2) / 3)];
        var sLast = set.reduce(function (a, r) { return a + (r[f.field] >= cut ? weightOf(r, hasW) : 0); }, 0) / setN;
        var aLast = all.reduce(function (a, r) { return a + (r[f.field] >= cut ? weightOf(r, hasW) : 0); }, 0) / allN;
        var lift = aLast > 0 ? sLast / aLast : 0;
        if (aLast > 0 && (lift >= shiftHi || lift <= shiftLo)) {
          signals.push({
            row_id: nextId(), signal: 'time_shift', field: f.field, label: flabel(ds, f.field),
            share_set: pct(sLast), share_all: pct(aLast), lift: +lift.toFixed(2), score: Math.abs(Math.log(lift || Number.EPSILON)),
            how_js: 'last_third_share(set.' + f.field + ') / all = ' + pct(sLast) + ' / ' + pct(aLast)
          });
        }
      }
    });

    /* over_value & gone_value on non-fixed dims/labels/levels */
    var dimFields = fs.filter(function (f) { return ['dim', 'label', 'level'].indexOf(f.kind) >= 0 && !fixed[f.field]; });
    dimFields.forEach(function (f) {
      var stF = fieldStats[f.field];
      var bestOver = null, bestGone = null;
      if (!stF.constant) {
        Object.keys(stF.vals_set).forEach(function (v) {
          var wS = stF.vals_set[v], wA = stF.vals_all[v] || 0;
          if (wS < minKeys || !wA) return;
          var sS = wS / setN, sA = wA / allN, lift = sS / sA;
          if (lift >= overLiftMin && (!bestOver || lift > bestOver.lift)) {
            bestOver = { value: v, lift: +lift.toFixed(2), share_set: pct(sS), share_all: pct(sA), keys: Math.round(wS) };
          }
        });
        if (bestOver) {
          signals.push(Object.assign({
            row_id: nextId(), signal: 'over_value', field: f.field, label: flabel(ds, f.field), score: bestOver.lift,
            how_js: 'share(set.' + f.field + '==' + JSON.stringify(bestOver.value) + ') / all = ' + bestOver.share_set + ' / ' + bestOver.share_all + ' (' + bestOver.lift + 'x)'
          }, bestOver));
        }
      }
      Object.keys(stF.vals_all).forEach(function (v) {
        var wS = stF.vals_set[v] || 0, sA = stF.vals_all[v] / allN;
        if (wS === 0 && sA >= goneShareMin && (!bestGone || sA > bestGone.raw_share)) {
          bestGone = { value: v, share_all: pct(sA), raw_share: sA };
        }
      });
      if (bestGone && !stF.constant) {
        signals.push({
          row_id: nextId(), signal: 'gone_value', field: f.field, label: flabel(ds, f.field),
          value: bestGone.value, share_all: bestGone.share_all, score: bestGone.raw_share * 10,
          how_js: 'all_share(' + f.field + '==' + JSON.stringify(bestGone.value) + ') = ' + bestGone.share_all + ', set = 0'
        });
      }
    });

    /* measure_shift */
    fs.filter(function (f) { return f.kind === 'measure' && f.field !== 'rows' && !fieldStats[f.field].constant; }).forEach(function (f) {
      var sS = statsMeasure(set, f.field, hasW), sA = statsMeasure(all, f.field, hasW);
      if (sS.med == null || sA.med == null || !sA.iqr) return;
      var z = Math.abs(sS.med - sA.med) / sA.iqr;
      if (z >= iqrMin) {
        signals.push({
          row_id: nextId(), signal: 'measure_shift', field: f.field, label: flabel(ds, f.field),
          measure: flabel(ds, f.field), set_med: fmtN(sS.med), all_med: fmtN(sA.med), iqr_shift: +z.toFixed(2), score: z,
          how_js: '|med(set.' + f.field + ') - med(all)| / iqr(all) = |' + fmtN(sS.med) + ' - ' + fmtN(sA.med) + '| / ' + fmtN(sA.iqr) + ' = ' + z.toFixed(2)
        });
      }
    });

    /* rare_field: filled >= 50% in set and <= 20% in everyone */
    fs.forEach(function (f) {
      var stF = fieldStats[f.field];
      if (!stF.constant && stF.coverage_in_set >= LIM('common', 0.5) && stF.coverage_all <= LIM('sparse', 0.2)) {
        signals.push({
          row_id: nextId(), signal: 'rare_field', field: f.field, label: flabel(ds, f.field),
          cov_set: pct(stF.coverage_in_set), cov_all: pct(stF.coverage_all), score: stF.coverage_in_set / Math.max(0.01, stF.coverage_all),
          how_js: 'filled(set.' + f.field + ') = ' + pct(stF.coverage_in_set) + ' vs all = ' + pct(stF.coverage_all)
        });
      }
    });

    /* geo_spread */
    fs.filter(function (f) { return f.kind === 'geo' && !fieldStats[f.field].constant; }).forEach(function (f) {
      var stF = fieldStats[f.field], ratio = stF.distinct_all ? stF.distinct_in_set / stF.distinct_all : 1;
      var hhi = concentration(stF.vals_set), baseline = concentration(stF.vals_all);
      if (ratio <= LIM('spread', 0.3) || hhi / baseline >= LIM('geo_hhi_lift', 1.25)) {
        var top3 = Object.keys(stF.vals_set).sort(function (a, b) { return stF.vals_set[b] - stF.vals_set[a]; }).slice(0, 3);
        var share = top3.reduce(function (a, k) { return a + stF.vals_set[k]; }, 0) / (setN * stF.coverage_in_set);
        signals.push({
          row_id: nextId(), signal: 'geo_spread', field: f.field, label: flabel(ds, f.field),
          n_places: top3.length, share: pct(share), hhi: +hhi.toFixed(2), baseline: baseline, score: hhi / baseline,
          how_js: 'distinct_ratio(' + f.field + ') = ' + ratio.toFixed(2) + ', HHI = ' + hhi.toFixed(2) + ', overall = ' + baseline.toFixed(2)
        });
      }
    });

    /* Compare each supported joint cell with both marginals on complete pairs. */
    var pairDims = dimFields.filter(function (f) { return !fieldStats[f.field].constant; }).slice(0, 6);
    var bestPair = null;
    for (var i = 0; i < pairDims.length; i++) {
      for (var j = i + 1; j < pairDims.length; j++) {
        var fa = pairDims[i].field, fb = pairDims[j].field, cs = {}, ca = {};
        function tally(rows, cells) {
          var m = {a: new Map(), b: new Map(), total: 0};
          rows.forEach(function (r) {
            if (!isFilled(r[fa]) || !isFilled(r[fb])) return;
            var w = weightOf(r, hasW), key = JSON.stringify([r[fa], r[fb]]);
            cells[key] = (cells[key] || 0) + w;
            m.a.set(r[fa], (m.a.get(r[fa]) || 0) + w);
            m.b.set(r[fb], (m.b.get(r[fb]) || 0) + w);
            m.total += w;
          });
          return m;
        }
        var sub = tally(set, cs), pop = tally(all, ca);
        if (sub.a.size < 2 || sub.b.size < 2) continue;
        Object.keys(cs).forEach(function (k) {
          if (cs[k] < minKeys) return;
          var p = JSON.parse(k), scale = pop.total / sub.total, lift = cs[k] / ca[k] * scale;
          var marginal = Math.max(sub.a.get(p[0]) / pop.a.get(p[0]), sub.b.get(p[1]) / pop.b.get(p[1])) * scale;
          if (lift >= pairLiftMin && lift >= LIM('pair_synergy', 1.25) * marginal && (!bestPair || lift > bestPair.lift)) {
            bestPair = { fieldA: fa, fieldB: fb, a: p[0], b: p[1], lift: lift };
          }
        });
      }
    }
    if (bestPair) {
      signals.push({
        row_id: nextId(), signal: 'pairs', field: bestPair.fieldA, field2: bestPair.fieldB,
        label: flabel(ds, bestPair.fieldA) + ' × ' + flabel(ds, bestPair.fieldB),
        a: bestPair.a, b: bestPair.b, lift: +bestPair.lift.toFixed(2), score: bestPair.lift,
        how_js: 'joint_lift(' + bestPair.fieldA + '=' + bestPair.a + ', ' + bestPair.fieldB + '=' + bestPair.b + ') = ' + bestPair.lift + 'x'
      });
    }

    /* hierarchy */
    var levels = fs.filter(function (f) { return f.kind === 'level' && !fieldStats[f.field].constant; });
    if (levels.length >= hierMin) {
      signals.push({
        row_id: nextId(), signal: 'hierarchy', field: levels[0].field, levels: levels.map(function (l) { return l.field; }),
        label: levels.map(function (l) { return flabel(ds, l.field); }).join(' → '), n: levels.length, score: levels.length,
        how_js: 'level_fields_present = ' + levels.length
      });
    }

    /* twin fields (Grade and Grade number) give the same numbers: keep the first, mark the twin, so picks don't repeat
       themselves (synthesis finding on lane S) */
    var seenSig = {};
    signals = signals.filter(function (sg) {
      if (sg.signal === 'size') return true;
      var k = JSON.stringify([sg.signal, sg.value, sg.share_set, sg.share_all, sg.lift, sg.keys,
        sg.n, sg.set_med, sg.all_med, sg.iqr, sg.cov_set, sg.cov_all, sg.span, sg.grain,
        sg.n_places, sg.share, sg.hhi, sg.a, sg.b, sg.levels]);
      if (seenSig[k]) { (seenSig[k].twins = seenSig[k].twins || []).push(sg.field); return false; }
      seenSig[k] = sg; return true;
    });
    return { ds: ds, flag: flag.flag, set_keys: setN, all_keys: allN, min_keys: minKeys, small_stop: false, fields: fieldStats, signals: signals };
  }

  /* ---- Step 4: Pick views from rows/pick_rules.csv ---- */
  function fillWhy(tpl, sig, ds) {
    return String(tpl || '')
      .replace(/\{span\}/g, sig.span != null ? sig.span : '')
      .replace(/\{grain\}/g, sig.grain || 'period')
      .replace(/\{share_set\}/g, sig.share_set || '')
      .replace(/\{share_all\}/g, sig.share_all || '')
      .replace(/\{value\}/g, sig.value != null ? sig.value : '')
      .replace(/\{lift\}/g, sig.lift != null ? sig.lift : '')
      .replace(/\{measure\}/g, sig.measure || flabel(ds, sig.field))
      .replace(/\{set_med\}/g, sig.set_med != null ? sig.set_med : '')
      .replace(/\{all_med\}/g, sig.all_med != null ? sig.all_med : '')
      .replace(/\{field\}/g, flabel(ds, sig.field))
      .replace(/\{cov_set\}/g, sig.cov_set || '')
      .replace(/\{cov_all\}/g, sig.cov_all || '')
      .replace(/\{n_places\}/g, sig.n_places != null ? sig.n_places : '')
      .replace(/\{share\}/g, sig.share || '')
      .replace(/\{a\}/g, sig.a || '')
      .replace(/\{b\}/g, sig.b || '')
      .replace(/\{n\}/g, sig.n != null ? sig.n : '');
  }

  function buildEnc(ds, vizId, sig, prof) {
    var fs = S.fieldsOf(ds);
    var firstMeasure = (fs.filter(function (f) { return f.kind === 'measure' && f.field === 'rows'; })[0] || fs.find(function (f) { return f.kind === 'measure' && S.additive(ds, f.field); }) || fs.find(function (f) { return f.kind === 'measure'; }) || {}).field;
    var dims = fs.filter(function (f) { return f.kind === 'dim' && prof.fields[f.field] && !prof.fields[f.field].constant; });
    var firstDim = (dims.find(function (f) { return prof.fields[f.field].distinct_all <= (+S.rule('colour_auto_max') || 12); }) || dims[0] || {}).field;
    var want = {};
    if (sig.signal === 'size') {
      if (firstDim) want.x = firstDim;
      if (firstMeasure) want.y = firstMeasure;
    } else if (sig.signal === 'time_span' || sig.signal === 'time_shift') {
      want.x = sig.field;
      if (firstMeasure) want.y = firstMeasure;
    } else if (sig.signal === 'over_value' || sig.signal === 'gone_value' || sig.signal === 'rare_field') {
      want.x = sig.field;
      if (firstMeasure) want.y = firstMeasure;
    } else if (sig.signal === 'measure_shift') {
      want.x = sig.field;
      if (firstDim) want.y = firstDim;
    } else if (sig.signal === 'pairs') {
      want.x = sig.field;
      want.y = sig.field2;
      if (firstMeasure) want.color = firstMeasure;
    } else if (sig.signal === 'hierarchy') {
      want.levels = (sig.levels || []).join(',');
      if (firstMeasure) want.y = firstMeasure;
    } else if (sig.signal === 'geo_spread') {
      want.x = sig.field;
      if (firstMeasure) want.size = firstMeasure;
    }
    var enc = S.fit(ds, vizId, want, {strict:true});
    if (enc) return { viz: vizId, enc: enc };
    /* Fallback to a fitting viz in the same family or bar/table */
    var fam = (R.families || []).filter(function (x) { return x.views.split('|').indexOf(vizId) >= 0; })[0];
    var cands = (fam ? fam.views.split('|') : []).concat(['bar', 'table']);
    for (var i = 0; i < cands.length; i++) {
      var fresh = {};
      if (cands[i] === 'bar' || cands[i] === 'table') {
        var field = S.fieldOf(ds, sig.field);
        fresh.x = field && (field.kind === 'dim' || field.kind === 'time') ? sig.field : firstDim;
        fresh.y = sig.signal === 'measure_shift' ? sig.field : firstMeasure;
        if (!fresh.x) delete fresh.x;
        if (!fresh.y) delete fresh.y;
      } else {
        S.slotsOf(S.byId('viz', cands[i])).forEach(function (slot) {
          if (want[slot.slot]) fresh[slot.slot] = want[slot.slot];
        });
      }
      var e2 = S.fit(ds, cands[i], fresh, {strict:true});
      if (e2) return { viz: cands[i], enc: e2 };
    }
    return { viz: 'table', enc: S.fit(ds, 'table', {}) || {} };
  }

  function picks(ds, prof) {
    var rules = nnRows().pick_rules;
    var out = [], seen = {};
    rules.forEach(function (rule) {
      var matching = prof.signals.filter(function (s) { return s.signal === rule.when_signal; })
        .sort(function (a, b) { return (b.score || 0) - (a.score || 0); });
      matching.slice(0, 2).forEach(function (sig) {
        /* steps.csv known_bad: refuse any pick rule whose target field is constant in the set (except size P0) */
        if (sig.signal !== 'size' && sig.field && prof.fields[sig.field] && prof.fields[sig.field].constant) return;
        var built = buildEnc(ds, rule.viz, sig, prof);
        var key = built.viz + '|' + JSON.stringify(built.enc);
        if (seen[key]) return;
        seen[key] = 1;
        var vz = S.byId('viz', built.viz) || { id: built.viz, title: built.viz, glyph: '◔' };
        out.push({
          rule: rule.rule, signal: sig.signal, family: rule.family,
          viz: built.viz, viz_title: vz.title, viz_glyph: vz.glyph,
          slots: rule.slots || '', sig: sig,
          enc: built.enc, rank: (+rule.rank_base || 50) + Math.min(20, +(sig.score || 0)),
          why: fillWhy(rule.why_template, sig, ds),
          field: sig.field, field2: sig.field2 || '', value: sig.value,
          profile_ids: [sig.row_id], how_js: sig.how_js
        });
      });
    });
    out.sort(function (a, b) { return b.rank - a.rank; });
    /* Guarantee at least one fallback table pick if no strong signal crossed threshold */
    if (!out.length) {
      var p0 = rules.filter(function (r) { return r.rule === 'P0'; })[0] || { rule: 'P0', family: 'ranking', viz: 'table', slots: 'rows of the set' };
      var enc0 = S.fit(ds, 'table', {}) || {};
      out.push({
        rule: p0.rule, signal: 'size', family: p0.family, viz: 'table', viz_title: 'Table', viz_glyph: '▦',
        slots: p0.slots || 'rows of the set', sig: { signal: 'size', n: Math.round(prof.set_keys) },
        enc: enc0, rank: 40,
        why: Math.round(prof.set_keys) + ' keys match this flag with no big shift from everyone; inspect their rows here',
        field: '', profile_ids: [], how_js: 'fallback_table'
      });
    }
    return out.slice(0, 5);
  }

  /* ---- Step 5: Build custom semantic layer ("Your layer") from rows/mart_rules.csv ---- */
  function makeMart(ds, flag, prof) {
    var rules = {}; nnRows().mart_rules.forEach(function (r) { rules[r.rule] = r; });
    var fired = {}; prof.signals.forEach(function (s) { if (s.field) fired[s.field] = s; if (s.field2) fired[s.field2] = s; });
    var fixed = {}; (flag.fixed_fields || []).forEach(function (x) { fixed[x] = 1; });
    var narrow = {}; (flag.narrow_fields || []).forEach(function (x) { narrow[x] = 1; });
    var tables = window.SUITE_SECURITY && SUITE_SECURITY.report && SUITE_SECURITY.report.tables;
    var hidden = (tables && tables[ds] && tables[ds].hidden) || [];
    var kept = [], dropped = [], restrictedCount = hidden.length;

    // The rights report includes fields already removed from the catalog.
    // Skip any still present before applying additional per-field restrictions.
    S.fieldsOf(ds).filter(function (f) { return hidden.indexOf(f.field) < 0; }).forEach(function (f) {
      var fn = f.field, stF = prof.fields[fn] || { coverage_in_set: 0, distinct_in_set: 0, constant: true, row_id: '' };
      var base = { field: fn, label: flabel(ds, fn), kind: f.kind, coverage: pct(stF.coverage_in_set), distinct: stF.distinct_in_set, row_id: stF.row_id };
      /* Rights precede required fields, even when the narrowing fixes their values. */
      if (window.SUITE_SECURITY && SUITE_SECURITY.isRestricted && SUITE_SECURITY.isRestricted(ds, fn)) {
        restrictedCount++;
        return;
      }
      if (f.kind === 'time' || fn === 'rows' || f.kind === 'key') {
        kept.push(Object.assign(base, { rule: 'M2', why: (rules.M2 && rules.M2.why_text) || 'Every question needs it' }));
        return;
      }
      if (fixed[fn]) {
        dropped.push(Object.assign(base, { rule: 'M8', why: (rules.M8 && rules.M8.why_text) || 'Already decided by the narrowing' }));
        return;
      }
      if (stF.coverage_in_set < LIM('empty', 0.05)) {
        dropped.push(Object.assign(base, { rule: 'M5', why: (rules.M5 && rules.M5.why_text) || 'Almost nobody in the set has it' }));
        return;
      }
      if (stF.constant) {
        dropped.push(Object.assign(base, { rule: 'M4', why: (rules.M4 && rules.M4.why_text) || 'Constant inside the set' }));
        return;
      }
      /* Keep rules: M1 signal fired, M2 key/time/count, M7 used in narrowing, M3 measure >= 50% */
      if (fired[fn]) {
        kept.push(Object.assign(base, { rule: 'M1', why: (rules.M1 && rules.M1.why_text) || 'Signal fired in profile' }));
      } else if (f.kind === 'label') {
        kept.push(Object.assign(base, { rule: 'M2', why: (rules.M2 && rules.M2.why_text) || 'Every question needs it' }));
      } else if (narrow[fn]) {
        kept.push(Object.assign(base, { rule: 'M7', why: (rules.M7 && rules.M7.why_text) || 'Used in the narrowing' }));
      } else if (f.kind === 'measure' && stF.coverage_in_set >= LIM('measure', 0.5)) {
        kept.push(Object.assign(base, { rule: 'M3', why: (rules.M3 && rules.M3.why_text) || 'Measure filled in the set' }));
      } else {
        dropped.push(Object.assign(base, { rule: 'M9', why: (rules.M9 && rules.M9.why_text) || 'No distinguishing signal or required role in this view' }));
      }
    });
    if (restrictedCount > 0) {
      dropped.push({ field: '', label: restrictedCount + ' field' + (restrictedCount === 1 ? '' : 's') + ' withheld', kind: '', rule: 'M6', why: (rules.M6 && rules.M6.why_text) || 'Left out for rights' });
    }
    return {
      mart_id: 'mart:' + ds + '_' + flag.flag,
      approval: 'proposed',
      scope_flag: flag.flag,
      scope_kind: flag.kind,
      kept: kept,
      dropped: dropped
    };
  }

  /* ---- apply flag filter & open view / custom layer ---- */
  function applyFlagFilter(flag) {
    var f = membershipFilter(st.ds, flag);
    if (!f) return;
    /* Scope the view to the saved flag's exact membership (no stale pre-reopen filters widening or emptying it). */
    st.filters = [f];
  }

  function openPick(pick, idx) {
    if (!ui.flag || !pick) return;
    ui.activePick = idx;
    play('snap');
    A.push();
    applyFlagFilter(ui.flag);
    st.viz = pick.viz;
    st.enc = Object.assign({}, pick.enc);
    if (window.SUITE_SELECT) SUITE_SELECT.clear();
    A.paint('Opened ' + pick.viz_title + ' (' + pick.rule + ') on flag “' + ui.flag.label + '”');
    renderHandoff(false);
  }

  function openLayer(flag, mart, pick) {
    if (!flag || !mart) return;
    play('snap');
    A.push();
    applyFlagFilter(flag);
    st.ext = st.ext || {};
    st.ext.mart = {
      id: mart.mart_id,
      flag: flag.flag,
      label: flag.label,
      ds: st.ds,
      kept: mart.kept.map(function (x) { return x.field; }),
      dropped: mart.dropped.map(function (x) { return { field: x.field, label: x.label, rule: x.rule, why: x.why }; })
    };
    if (pick && S.fit(st.ds, pick.viz, pick.enc)) {
      st.viz = pick.viz;
      st.enc = Object.assign({}, pick.enc);
    }
    if (window.SUITE_SELECT) SUITE_SELECT.clear();
    closeHandoff();
    A.setTab('fields');
    A.openPanel();
    A.paint('Your layer “' + flag.label + '”: ' + mart.kept.length + ' fields kept, ' + mart.dropped.length + ' dropped');
  }

  function exitLayer() {
    if (!(st.ext && st.ext.mart)) return;
    play('unsnap');
    A.push();
    delete st.ext.mart;
    A.paint('Exited custom layer · showing all fields');
  }

  /* ---- hook for app.js buildPanel: restrict Fields pane to kept fields when Your layer is active ---- */
  function filterGroups(fl, groups) {
    var m = st.ext && st.ext.mart;
    if (!m || m.ds !== st.ds) return groups;
    var allow = {}; m.kept.forEach(function (f) { allow[f] = 1; });
    var bar = h('div', 'nn-mart-bar', null, fl);
    var top = h('div', 'nn-mart-top', null, bar);
    h('b', null, '✦ Your layer: ' + m.label, top);
    h('span', 'nn-badge prop', 'proposed', top);
    h('div', 'nn-mart-meta', m.kept.length + ' kept · ' + m.dropped.length + ' dropped · scoped to flag', bar);
    var btns = h('div', 'nn-mart-btns', null, bar);
    var bOpen = h('button', 'nn-btn', 'Inspect hand-off', btns);
    bOpen.onclick = function () { reopenFlag(m.flag); };
    var bExit = h('button', 'nn-btn', 'Exit layer', btns);
    bExit.onclick = exitLayer;
    return groups.map(function (g) {
      return [g[0], g[1].filter(function (f) { return !!allow[f.field]; })];
    }).filter(function (g) { return g[1].length > 0; });
  }

  /* ---- DOM helpers for Take A (loot drop right rail) and Take B (mission brief top drawer) ---- */
  function ensureShell() {
    var rail = $('#narrow-rail');
    if (!rail) { rail = h('aside', null, null, document.body); rail.id = 'narrow-rail'; rail.setAttribute('aria-label', 'Loot drop: ordered next views'); rail.hidden = true; }
    var brief = $('#narrow-brief');
    if (!brief) { brief = h('section', null, null, document.body); brief.id = 'narrow-brief'; brief.setAttribute('aria-label', 'Mission brief: narrowing debrief'); brief.hidden = true; }
    var pins = $('#narrow-pins');
    if (!pins) { pins = document.createElementNS(NS, 'svg'); pins.id = 'narrow-pins'; pins.setAttribute('aria-hidden', 'true'); pins.hidden = true; document.body.appendChild(pins); }
    return { rail: rail, brief: brief, pins: pins };
  }

  function takeSwitchEl() {
    var sw = h('div', 'nn-take-sw', null, null);
    sw.setAttribute('role', 'group'); sw.setAttribute('aria-label', 'Hand-off take');
    [['A', 'A · Loot drop'], ['B', 'B · Mission brief']].forEach(function (pair) {
      var b = h('button', null, pair[1], sw);
      b.type = 'button'; b.dataset.take = pair[0];
      b.setAttribute('aria-pressed', take === pair[0] ? 'true' : 'false');
      b.onclick = function () { play('tap'); setTake(pair[0]); };
    });
    return sw;
  }

  /* ---- Row-driven ghost/lift comparison mini charts (reads pick_rules.csv slots) ---- */
  function svgEl(tag, attrs, parent, text) {
    var e = document.createElementNS(NS, tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { e.setAttribute(k, String(attrs[k])); });
    if (text != null) e.textContent = String(text);
    if (parent) parent.appendChild(e);
    return e;
  }
  function clipText(s, maxLen) {
    var str = String(s == null ? '' : s);
    return str.length > maxLen ? str.slice(0, maxLen - 1) + '…' : str;
  }
  function compareModeFor(pick) {
    var sig = pick && pick.signal || '', sl = String((pick && pick.slots) || '').toLowerCase();
    if (sig === 'size' || sl.indexOf('rows of the set') >= 0) return 'set-table';
    if (sig === 'over_value' || (sl.indexOf('x=lift') >= 0 && sl.indexOf('ghost') >= 0)) return 'lift-bar';
    if (sig === 'gone_value' || sl.indexOf('missing from the set') >= 0) return 'gone-bar';
    if (sig === 'time_span') return 'ghost-line';
    if (sig === 'time_shift') return 'ghost-area';
    if (sig === 'measure_shift') return 'ghost-strip';
    if (sig === 'rare_field') return 'ghost-rare';
    if (sig === 'geo_spread') return 'ghost-geo';
    if (sig === 'pairs' || sl.indexOf('color=lift') >= 0) return 'lift-heat';
    if (sig === 'hierarchy') return 'ghost-hierarchy';
    return 'set-table';
  }

  function drawMiniHeader(sv, leftText, legItems) {
    svgEl('text', { x: 8, y: 11, class: 'nn-m-hdr' }, sv, clipText(leftText, 28));
    var rx = 272;
    (legItems || []).slice().reverse().forEach(function (it) {
      var tw = it.label.length * 5.2 + 12;
      rx -= tw;
      if (it.kind === 'set') {
        svgEl('rect', { x: rx, y: 4.5, width: 7, height: 7, rx: 1.5, class: 'nn-set' }, sv);
      } else if (it.kind === 'ghost') {
        svgEl('rect', { x: rx, y: 4.5, width: 7, height: 7, rx: 1.5, class: 'nn-ghost' }, sv);
      } else if (it.kind === 'line-set') {
        svgEl('line', { x1: rx, x2: rx + 8, y1: 8, y2: 8, class: 'nn-set-line' }, sv);
      } else if (it.kind === 'line-ghost') {
        svgEl('line', { x1: rx, x2: rx + 8, y1: 8, y2: 8, class: 'nn-ghost-line' }, sv);
      } else if (it.kind === 'zero') {
        svgEl('circle', { cx: rx + 3.5, cy: 8, r: 3, class: 'nn-zero-dot' }, sv);
      }
      svgEl('text', { x: rx + 10, y: 11, class: 'nn-m-leg' }, sv, it.label);
      rx -= 4;
    });
  }

  function renderComparisonMini(sv, ds, pick, flag, prof) {
    var mode = compareModeFor(pick);
    var W = 280, H = 96;
    sv.innerHTML = '';
    sv.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    sv.setAttribute('data-compare', mode);
    sv.setAttribute('aria-label', pick.viz_title + ' comparison: ' + pick.why);
    if (mode === 'set-table') {
      var savedD = S.D[ds];
      S.D[ds] = rowsForFlag(ds, flag);
      try { S.render(sv, ds, pick.viz, pick.enc, { mini: true, W: W, H: H, look: st.look, filters: [] }); }
      catch (e) { /* keep card usable */ }
      finally { S.D[ds] = savedD; }
      return mode;
    }

    var all = S.D[ds] || [], set = rowsForFlag(ds, flag), hasW = hasCountRows(ds);
    var setN = prof.set_keys || 1, allN = prof.all_keys || 1;
    var stF = pick.field && prof.fields ? prof.fields[pick.field] : null;

    if (mode === 'lift-bar' && stF) {
      var minKeys = parseMinKeys();
      var vals = Object.keys(stF.vals_all).map(function (v) {
        var wS = stF.vals_set[v] || 0, wA = stF.vals_all[v] || 0;
        var sS = wS / setN, sA = wA / allN;
        return { v: v, wS: wS, wA: wA, sS: sS, sA: sA, lift: sA > 0 ? sS / sA : 0 };
      });
      var lifted = vals.filter(function (d) { return d.wS >= minKeys && d.lift > 1; })
        .sort(function (a, b) {
          if (a.v === String(pick.value)) return -1;
          if (b.v === String(pick.value)) return 1;
          return b.lift - a.lift || b.wS - a.wS;
        });
      var contrast = vals.filter(function (d) { return d.lift < 1 && d.sA >= LIM('gone', 0.05); })
        .sort(function (a, b) { return b.sA - a.sA; });
      var chosen = lifted.slice(0, contrast.length ? 3 : 4);
      if (contrast.length && chosen.length < 4) chosen.push(contrast[0]);
      if (!chosen.length) chosen = vals.sort(function (a, b) { return b.lift - a.lift; }).slice(0, 4);

      var maxLift = Math.max(2.2, Math.max.apply(null, chosen.map(function (d) { return d.lift; })) * 1.12);
      var xL = 78, xR = 238, yT = 18, rowH = 17.5;
      var xOf = function (L) { return xL + (Math.min(L, maxLift) / maxLift) * (xR - xL); };
      var x1 = xOf(1);
      drawMiniHeader(sv, flabel(ds, pick.field) + ' · lift', [
        { kind: 'set', label: 'Set' },
        { kind: 'ghost', label: '1× All' }
      ]);
      svgEl('line', { x1: x1.toFixed(1), x2: x1.toFixed(1), y1: yT - 2, y2: yT + chosen.length * rowH, class: 'nn-ref' }, sv);
      svgEl('text', { x: x1.toFixed(1), y: H - 2, 'text-anchor': 'middle', class: 'nn-m-tick' }, sv, '1×');
      chosen.forEach(function (d, i) {
        var y = yT + i * rowH, isPeak = d.v === String(pick.value);
        svgEl('text', { x: xL - 5, y: y + 10.5, 'text-anchor': 'end', class: 'nn-m-lbl' + (isPeak ? ' peak' : '') }, sv, clipText(d.v, 12));
        /* Ghost 1x baseline bar (everyone's reference) + subtle ghost share under-bar */
        var gBase = svgEl('rect', { x: xL, y: y + 2, width: Math.max(1, x1 - xL).toFixed(1), height: 9, rx: 2, class: 'nn-ghost' }, sv);
        svgEl('title', null, gBase, d.v + ': everyone ' + pct(d.sA) + ' (1× baseline)');
        var gShareW = Math.max(1, d.sA * (xR - xL));
        svgEl('rect', { x: xL, y: y + 12.2, width: gShareW.toFixed(1), height: 2.2, rx: 1, class: 'nn-ghost-share' }, sv);
        if (d.lift > 0) {
          var bw = Math.max(2, xOf(d.lift) - xL);
          var bar = svgEl('rect', {
            x: xL, y: y + 3, width: bw.toFixed(1), height: 7, rx: 2,
            class: 'nn-set' + (d.lift < 1 ? ' low' : '') + (isPeak ? ' peak' : '')
          }, sv);
          svgEl('title', null, bar, d.v + ': ' + pct(d.sS) + ' of set vs ' + pct(d.sA) + ' of everyone (' + d.lift.toFixed(2) + '× lift)');
        } else {
          var z = svgEl('circle', { cx: xL + 2, cy: y + 6.5, r: 2.6, class: 'nn-zero-dot' }, sv);
          svgEl('title', null, z, d.v + ': 0% of set vs ' + pct(d.sA) + ' of everyone (0×)');
        }
        svgEl('text', { x: W - 6, y: y + 10, 'text-anchor': 'end', class: 'nn-m-val' + (isPeak ? ' peak' : '') }, sv,
          (d.lift >= 100 ? Math.round(d.lift) : d.lift.toFixed(1)) + '×');
      });
      return mode;
    }

    if (mode === 'gone-bar' && stF) {
      var gone = Object.keys(stF.vals_all).filter(function (v) { return !(stF.vals_set[v] > 0); }).map(function (v) {
        return { v: v, sA: (stF.vals_all[v] || 0) / allN };
      }).sort(function (a, b) {
        if (a.v === String(pick.value)) return -1;
        if (b.v === String(pick.value)) return 1;
        return b.sA - a.sA;
      }).slice(0, 4);
      var maxS = Math.max(0.1, Math.max.apply(null, gone.map(function (d) { return d.sA; }).concat([0.1])) * 1.15);
      var xL2 = 82, xR2 = 228, yT2 = 19, rowH2 = 18;
      drawMiniHeader(sv, flabel(ds, pick.field) + ' · absent', [
        { kind: 'zero', label: '0% Set' },
        { kind: 'ghost', label: 'All' }
      ]);
      svgEl('line', { x1: xL2, x2: xL2, y1: yT2 - 2, y2: yT2 + gone.length * rowH2, class: 'nn-ref' }, sv);
      gone.forEach(function (d, i) {
        var y = yT2 + i * rowH2, isPeak = d.v === String(pick.value);
        svgEl('text', { x: xL2 - 5, y: y + 11, 'text-anchor': 'end', class: 'nn-m-lbl' + (isPeak ? ' peak' : '') }, sv, clipText(d.v, 13));
        var gw = Math.max(3, (d.sA / maxS) * (xR2 - xL2));
        var gb = svgEl('rect', { x: xL2, y: y + 2.5, width: gw.toFixed(1), height: 9.5, rx: 2, class: 'nn-ghost nn-gone-ghost' }, sv);
        svgEl('title', null, gb, d.v + ': ' + pct(d.sA) + ' of everyone, 0% of set');
        svgEl('circle', { cx: xL2, cy: y + 7.2, r: 3, class: 'nn-zero-dot' }, sv);
        svgEl('text', { x: W - 6, y: y + 10.5, 'text-anchor': 'end', class: 'nn-m-val' + (isPeak ? ' peak' : '') }, sv, pct(d.sA) + ' · 0');
      });
      return mode;
    }

    if (mode === 'ghost-line' || mode === 'ghost-area') {
      var tf = pick.field, tsAll = S.times(all, tf);
      if (tsAll.length >= 2) {
        var m = (mode === 'ghost-line' && pick.enc && pick.enc.y) ? pick.enc.y : 'rows';
        var isMean = m !== 'rows' && S.aggOf(ds, m) === 'mean';
        var byAll = {}, bySet = {};
        tsAll.forEach(function (t) { byAll[t] = { sum: 0, n: 0 }; bySet[t] = { sum: 0, n: 0 }; });
        function accum(rowsArr, map) {
          rowsArr.forEach(function (r) {
            var t = r[tf]; if (!(t in map)) return;
            var w = weightOf(r, hasW);
            var val = m === 'rows' ? w : (num(r[m]) ? r[m] * (isMean ? w : 1) : 0);
            map[t].sum += val; map[t].n += w;
          });
        }
        accum(all, byAll); accum(set, bySet);
        var totA = tsAll.reduce(function (a, t) { return a + byAll[t].sum; }, 0) || 1;
        var totS = tsAll.reduce(function (a, t) { return a + bySet[t].sum; }, 0) || 1;
        var ysA = tsAll.map(function (t) { return isMean ? (byAll[t].n ? byAll[t].sum / byAll[t].n : 0) : byAll[t].sum / totA; });
        var ysS = tsAll.map(function (t) { return isMean ? (bySet[t].n ? bySet[t].sum / bySet[t].n : 0) : bySet[t].sum / totS; });
        var yMax = Math.max.apply(null, ysA.concat(ysS).concat([0.01])) * 1.12;
        var xL3 = 14, xR3 = 266, yT3 = 20, yB3 = 80;
        var xAt = function (i) { return xL3 + (i / (tsAll.length - 1)) * (xR3 - xL3); };
        var yAt = function (v) { return yB3 - (v / yMax) * (yB3 - yT3); };

        drawMiniHeader(sv, mode === 'ghost-area'
          ? ('Last ⅓: ' + (pick.sig && pick.sig.share_set || '') + ' vs ' + (pick.sig && pick.sig.share_all || ''))
          : (flabel(ds, tf) + (isMean ? ' · mean' : ' · share')), [
          { kind: 'line-set', label: 'Set' },
          { kind: 'line-ghost', label: 'All' }
        ]);
        if (mode === 'ghost-area') {
          var cutIdx = Math.floor((tsAll.length * 2) / 3);
          var cx = xAt(cutIdx);
          svgEl('rect', { x: cx.toFixed(1), y: yT3 - 2, width: Math.max(4, xR3 - cx).toFixed(1), height: yB3 - yT3 + 2, class: 'nn-band' }, sv);
          svgEl('line', { x1: cx.toFixed(1), x2: cx.toFixed(1), y1: yT3 - 2, y2: yB3, class: 'nn-ref' }, sv);
        }
        var ptsA = tsAll.map(function (t, i) { return xAt(i).toFixed(1) + ',' + yAt(ysA[i]).toFixed(1); });
        var ptsS = tsAll.map(function (t, i) { return xAt(i).toFixed(1) + ',' + yAt(ysS[i]).toFixed(1); });
        if (mode === 'ghost-area') {
          svgEl('path', { d: 'M' + xL3 + ',' + yB3 + ' L' + ptsA.join(' L') + ' L' + xR3 + ',' + yB3 + ' Z', class: 'nn-ghost nn-ghost-area' }, sv);
          svgEl('path', { d: 'M' + xL3 + ',' + yB3 + ' L' + ptsS.join(' L') + ' L' + xR3 + ',' + yB3 + ' Z', class: 'nn-set nn-set-area' }, sv);
        }
        var gPath = svgEl('path', { d: 'M' + ptsA.join(' L'), class: 'nn-ghost-line' }, sv);
        svgEl('title', null, gPath, 'Everyone across ' + tsAll.length + ' periods');
        var sPath = svgEl('path', { d: 'M' + ptsS.join(' L'), class: 'nn-set-line' }, sv);
        svgEl('title', null, sPath, 'Set across ' + tsAll.length + ' periods');
        if (tsAll.length <= 16) {
          tsAll.forEach(function (t, i) {
            if (bySet[t].n > 0) {
              var dot = svgEl('circle', { cx: xAt(i).toFixed(1), cy: yAt(ysS[i]).toFixed(1), r: 2.3, class: 'nn-set' }, sv);
              svgEl('title', null, dot, t + ': Set ' + (isMean ? fmtN(ysS[i]) : pct(ysS[i])) + ' vs All ' + (isMean ? fmtN(ysA[i]) : pct(ysA[i])));
            }
          });
        }
        svgEl('text', { x: xL3, y: H - 3, class: 'nn-m-tick' }, sv, String(tsAll[0]));
        svgEl('text', { x: xR3, y: H - 3, 'text-anchor': 'end', class: 'nn-m-tick' }, sv, String(tsAll[tsAll.length - 1]));
        return mode;
      }
    }

    if (mode === 'ghost-strip' && pick.field) {
      var mf = pick.field, sA = statsMeasure(all, mf, hasW), sS = statsMeasure(set, mf, hasW);
      var allNums = all.map(function (r) { return r[mf]; }).filter(num);
      var setNums = set.map(function (r) { return r[mf]; }).filter(num);
      if (allNums.length && setNums.length) {
        var lo = allNums[0], hi = allNums[0];
        for (var li = 1; li < allNums.length; li++) { if (allNums[li] < lo) lo = allNums[li]; if (allNums[li] > hi) hi = allNums[li]; }
        if (hi <= lo) { lo -= 1; hi += 1; }
        var xL4 = 34, xR4 = 266;
        var xM = function (v) { return xL4 + ((v - lo) / (hi - lo)) * (xR4 - xL4); };
        drawMiniHeader(sv, clipText(flabel(ds, mf), 22) + ' · median', [
          { kind: 'set', label: 'Set' },
          { kind: 'ghost', label: 'All' }
        ]);
        var yAll = 35, ySet = 63;
        svgEl('text', { x: xL4 - 5, y: yAll + 3, 'text-anchor': 'end', class: 'nn-m-lbl' }, sv, 'All');
        svgEl('text', { x: xL4 - 5, y: ySet + 3, 'text-anchor': 'end', class: 'nn-m-lbl peak' }, sv, 'Set');
        svgEl('line', { x1: xL4, x2: xR4, y1: yAll, y2: yAll, class: 'nn-track' }, sv);
        svgEl('line', { x1: xL4, x2: xR4, y1: ySet, y2: ySet, class: 'nn-track' }, sv);
        /* Ghost everyone IQR + sampled dots + median reference line */
        var gaBox = svgEl('rect', { x: xM(sA.q1).toFixed(1), y: yAll - 6, width: Math.max(3, xM(sA.q3) - xM(sA.q1)).toFixed(1), height: 12, rx: 3, class: 'nn-ghost' }, sv);
        svgEl('title', null, gaBox, 'Everyone IQR: ' + fmtN(sA.q1) + '–' + fmtN(sA.q3) + ', median ' + fmtN(sA.med));
        var stepA = Math.max(1, Math.floor(allNums.length / 36));
        for (var ai = 0; ai < allNums.length; ai += stepA) {
          svgEl('circle', { cx: xM(allNums[ai]).toFixed(1), cy: (yAll + ((ai % 3) - 1) * 3).toFixed(1), r: 1.8, class: 'nn-ghost-dot' }, sv);
        }
        var xMedA = xM(sA.med), xMedS = xM(sS.med);
        svgEl('line', { x1: xMedA.toFixed(1), x2: xMedA.toFixed(1), y1: yAll - 10, y2: ySet + 10, class: 'nn-ref' }, sv);
        /* Set IQR + sampled dots + bold median tick + shift connector */
        var gsBox = svgEl('rect', { x: xM(sS.q1).toFixed(1), y: ySet - 6, width: Math.max(3, xM(sS.q3) - xM(sS.q1)).toFixed(1), height: 12, rx: 3, class: 'nn-set nn-iqr-set' }, sv);
        svgEl('title', null, gsBox, 'Set IQR: ' + fmtN(sS.q1) + '–' + fmtN(sS.q3) + ', median ' + fmtN(sS.med));
        var stepS = Math.max(1, Math.floor(setNums.length / 36));
        for (var si = 0; si < setNums.length; si += stepS) {
          svgEl('circle', { cx: xM(setNums[si]).toFixed(1), cy: (ySet + ((si % 3) - 1) * 3).toFixed(1), r: 2, class: 'nn-set' }, sv);
        }
        svgEl('line', { x1: xMedS.toFixed(1), x2: xMedS.toFixed(1), y1: ySet - 10, y2: ySet + 10, class: 'nn-set-med' }, sv);
        svgEl('line', { x1: xMedA.toFixed(1), x2: xMedS.toFixed(1), y1: (yAll + ySet) / 2, y2: (yAll + ySet) / 2, class: 'nn-shift' }, sv);
        svgEl('text', { x: xL4, y: H - 3, class: 'nn-m-tick' }, sv, fmtN(lo));
        svgEl('text', { x: xR4, y: H - 3, 'text-anchor': 'end', class: 'nn-m-tick' }, sv, fmtN(hi));
        return mode;
      }
    }

    if (mode === 'ghost-rare' && stF) {
      var xL5 = 78, xR5 = 236;
      drawMiniHeader(sv, flabel(ds, pick.field) + ' · coverage', [
        { kind: 'set', label: 'Set' },
        { kind: 'ghost', label: 'All' }
      ]);
      /* Coverage comparison bar (set vs all) */
      svgEl('text', { x: xL5 - 5, y: 27, 'text-anchor': 'end', class: 'nn-m-lbl peak' }, sv, 'Filled %');
      svgEl('rect', { x: xL5, y: 18, width: (xR5 - xL5), height: 11, rx: 2, class: 'nn-track-box' }, sv);
      svgEl('rect', { x: xL5, y: 18, width: Math.max(2, stF.coverage_all * (xR5 - xL5)).toFixed(1), height: 11, rx: 2, class: 'nn-ghost' }, sv);
      var covBar = svgEl('rect', { x: xL5, y: 20, width: Math.max(2, stF.coverage_in_set * (xR5 - xL5)).toFixed(1), height: 7, rx: 1.5, class: 'nn-set' }, sv);
      svgEl('title', null, covBar, 'Filled in ' + pct(stF.coverage_in_set) + ' of set vs ' + pct(stF.coverage_all) + ' of everyone');
      svgEl('text', { x: W - 6, y: 27, 'text-anchor': 'end', class: 'nn-m-val peak' }, sv, pct(stF.coverage_in_set) + '/' + pct(stF.coverage_all));
      /* Top 3 values inside the rare field */
      var topVals = Object.keys(stF.vals_set).map(function (v) {
        return { v: v, sS: stF.vals_set[v] / setN, sA: (stF.vals_all[v] || 0) / allN };
      }).sort(function (a, b) { return b.sS - a.sS; }).slice(0, 3);
      var mxR = Math.max(0.1, Math.max.apply(null, topVals.map(function (d) { return Math.max(d.sS, d.sA); }).concat([0.1])) * 1.12);
      topVals.forEach(function (d, i) {
        var y = 37 + i * 18;
        svgEl('text', { x: xL5 - 5, y: y + 10, 'text-anchor': 'end', class: 'nn-m-lbl' }, sv, clipText(d.v, 12));
        svgEl('rect', { x: xL5, y: y + 1.5, width: Math.max(1.5, (d.sA / mxR) * (xR5 - xL5)).toFixed(1), height: 10, rx: 2, class: 'nn-ghost' }, sv);
        var b = svgEl('rect', { x: xL5, y: y + 3, width: Math.max(2, (d.sS / mxR) * (xR5 - xL5)).toFixed(1), height: 7, rx: 1.5, class: 'nn-set' }, sv);
        svgEl('title', null, b, d.v + ': ' + pct(d.sS) + ' of set vs ' + pct(d.sA) + ' of everyone');
        svgEl('text', { x: W - 6, y: y + 10, 'text-anchor': 'end', class: 'nn-m-val' }, sv, pct(d.sS));
      });
      return mode;
    }

    if ((mode === 'ghost-geo' || mode === 'ghost-hierarchy') && stF) {
      var topG = Object.keys(stF.vals_set).map(function (v) {
        return { v: v, sS: stF.vals_set[v] / setN, sA: (stF.vals_all[v] || 0) / allN };
      }).sort(function (a, b) { return b.sS - a.sS; }).slice(0, 4);
      var mxG = Math.max(0.1, Math.max.apply(null, topG.map(function (d) { return Math.max(d.sS, d.sA); }).concat([0.1])) * 1.12);
      var xL6 = 80, xR6 = 236, yT6 = 19, rowH6 = 18;
      drawMiniHeader(sv, flabel(ds, pick.field) + (mode === 'ghost-geo' ? ' · share' : ' · levels'), [
        { kind: 'set', label: 'Set' },
        { kind: 'ghost', label: 'All' }
      ]);
      topG.forEach(function (d, i) {
        var y = yT6 + i * rowH6;
        svgEl('text', { x: xL6 - 5, y: y + 10.5, 'text-anchor': 'end', class: 'nn-m-lbl' + (i === 0 ? ' peak' : '') }, sv, clipText(d.v, 12));
        svgEl('rect', { x: xL6, y: y + 2, width: Math.max(2, (d.sA / mxG) * (xR6 - xL6)).toFixed(1), height: 10, rx: 2, class: 'nn-ghost' }, sv);
        var b = svgEl('rect', { x: xL6, y: y + 3.5, width: Math.max(2, (d.sS / mxG) * (xR6 - xL6)).toFixed(1), height: 7, rx: 1.5, class: 'nn-set' }, sv);
        svgEl('title', null, b, d.v + ': ' + pct(d.sS) + ' of set vs ' + pct(d.sA) + ' of everyone');
        svgEl('text', { x: W - 6, y: y + 10.5, 'text-anchor': 'end', class: 'nn-m-val' }, sv, pct(d.sS) + '/' + pct(d.sA));
      });
      return mode;
    }

    if (mode === 'lift-heat' && pick.field && pick.field2) {
      var fa = pick.field, fb = pick.field2, stA = prof.fields[fa], stB = prof.fields[fb];
      if (stA && stB) {
        var sigA = String((pick.sig && pick.sig.a) || ''), sigB = String((pick.sig && pick.sig.b) || '');
        function topKeys(map, must) {
          var ks = Object.keys(map).sort(function (x, y) { return map[y] - map[x]; });
          var res = must ? [must] : [];
          ks.forEach(function (k) { if (res.indexOf(k) < 0) res.push(k); });
          return res;
        }
        var cols = topKeys(stA.vals_all, sigA).slice(0, 4);
        var rowsK = topKeys(stB.vals_all, sigB).slice(0, 3);
        var cs = {}, ca = {};
        set.forEach(function (r) { if (isFilled(r[fa]) && isFilled(r[fb])) { var k = r[fa] + '\u0001' + r[fb]; cs[k] = (cs[k] || 0) + weightOf(r, hasW); } });
        all.forEach(function (r) { if (isFilled(r[fa]) && isFilled(r[fb])) { var k = r[fa] + '\u0001' + r[fb]; ca[k] = (ca[k] || 0) + weightOf(r, hasW); } });
        var maxHL = 2;
        rowsK.forEach(function (b) {
          cols.forEach(function (a) {
            var k = a + '\u0001' + b, wA = ca[k] || 0, wS = cs[k] || 0;
            if (wA > 0 && wS > 0) { var l = (wS / setN) / (wA / allN); if (l > maxHL) maxHL = l; }
          });
        });
        drawMiniHeader(sv, flabel(ds, fa) + ' × ' + flabel(ds, fb), [
          { kind: 'set', label: 'Lift' },
          { kind: 'ghost', label: '0×' }
        ]);
        var xL7 = 68, yT7 = 18, cw = (W - xL7 - 8) / cols.length, ch = 19;
        rowsK.forEach(function (b, ri) {
          var y = yT7 + ri * ch;
          svgEl('text', { x: xL7 - 4, y: y + 12, 'text-anchor': 'end', class: 'nn-m-lbl' + (b === sigB ? ' peak' : '') }, sv, clipText(b, 10));
          cols.forEach(function (a, ci) {
            var x = xL7 + ci * cw, k = a + '\u0001' + b, wS = cs[k] || 0, wA = ca[k] || 0;
            var lift = wA > 0 ? (wS / setN) / (wA / allN) : 0;
            var isPeak = a === sigA && b === sigB;
            var cell;
            if (wS === 0) {
              cell = svgEl('rect', { x: (x + 1.5).toFixed(1), y: (y + 1.5).toFixed(1), width: Math.max(4, cw - 3).toFixed(1), height: ch - 3, rx: 3, class: 'nn-ghost nn-heat-zero' }, sv);
            } else {
              var op = lift <= 1 ? 0.16 : Math.min(0.95, 0.25 + 0.7 * ((lift - 1) / Math.max(1, maxHL - 1)));
              cell = svgEl('rect', {
                x: (x + 1.5).toFixed(1), y: (y + 1.5).toFixed(1), width: Math.max(4, cw - 3).toFixed(1), height: ch - 3, rx: 3,
                class: 'nn-set nn-heat-cell' + (isPeak ? ' peak' : ''), 'fill-opacity': op.toFixed(2)
              }, sv);
            }
            svgEl('title', null, cell, a + ' × ' + b + ': ' + pct(wS / setN) + ' set vs ' + pct(wA / allN) + ' all (' + lift.toFixed(2) + '×)');
            if (isPeak || lift >= 1.5) {
              svgEl('text', { x: (x + cw / 2).toFixed(1), y: (y + 12).toFixed(1), 'text-anchor': 'middle', class: 'nn-m-cell' + (lift > maxHL * 0.55 ? ' inv' : '') }, sv,
                lift.toFixed(1) + '×');
            }
          });
        });
        cols.forEach(function (a, ci) {
          svgEl('text', { x: (xL7 + ci * cw + cw / 2).toFixed(1), y: H - 3, 'text-anchor': 'middle', class: 'nn-m-tick' }, sv, clipText(a, 8));
        });
        return mode;
      }
    }

    /* Fallback to suite mini render on exact set membership */
    var savedFallback = S.D[ds];
    S.D[ds] = set;
    try { S.render(sv, ds, pick.viz, pick.enc, { mini: true, W: W, H: H, look: st.look, filters: [] }); }
    catch (e) { /* keep card usable */ }
    finally { S.D[ds] = savedFallback; }
    return 'set-table';
  }

  function renderMiniCard(pick, idx, parent, fanDeg) {
    var card = h('button', 'nn-card' + (ui.activePick === idx ? ' picked' : ''), null, parent);
    card.type = 'button'; card.dataset.rule = pick.rule; card.dataset.viz = pick.viz;
    if (fanDeg != null) {
      card.style.setProperty('--fan', fanDeg + 'deg');
      card.style.setProperty('--delay', (idx * 65) + 'ms');
    }
    var top = h('div', 'nn-card-top', null, card);
    var left = h('span', null, null, top);
    h('span', 'nn-badge', pick.rule, left);
    h('b', null, ' ' + pick.viz_glyph + ' ' + pick.viz_title, left);
    if (pick.profile_ids && pick.profile_ids[0]) h('span', 'nn-rid', pick.profile_ids[0], top);
    var sv = document.createElementNS(NS, 'svg');
    sv.setAttribute('class', 'nn-mini');
    card.appendChild(sv);
    var cmpMode = renderComparisonMini(sv, st.ds, pick, ui.flag, ui.prof);
    card.dataset.compare = cmpMode;
    h('p', 'nn-why', pick.why, card);
    card.onclick = function () { openPick(pick, idx); };
    return card;
  }

  function drawFlowLines() {
    var pins = $('#narrow-pins');
    if (!pins) return;
    pins.innerHTML = '';
    if (!ui.open || take !== 'B' || ui.tab !== 'brief') { pins.hidden = true; return; }
    var objs = [].slice.call(document.querySelectorAll('#narrow-brief .nn-obj'));
    var mks = [].slice.call(document.querySelectorAll('#view .mk'));
    if (!objs.length || !mks.length) { pins.hidden = true; return; }
    /* every objective is a fact about the narrowed set, so its pin lands on the set's own marks, never on others */
    var all = S.D[st.ds] || [], base = (A.last && A.last().rows) || all;
    var keySet = {};
    rowsForFlag(st.ds, ui.flag).forEach(function (r) { var idx = all.indexOf(r); if (idx >= 0) keySet[idx] = 1; });
    var inSet = mks.filter(function (m) {
      var info = m.__info;
      if (!info) return false;
      var rs = info.rows && info.rows.length ? info.rows : (info.filt ? base.filter(function (r) { return r[info.filt[0]] === info.filt[1]; }) : []);
      return rs.some(function (r) { return !!keySet[all.indexOf(r)]; });
    });
    if (!inSet.length) inSet = mks.filter(function (m) { return m.classList.contains('sel') || m.classList.contains('kept'); });
    if (!inSet.length) { pins.hidden = true; return; }
    pins.hidden = false;
    pins.setAttribute('viewBox', '0 0 ' + window.innerWidth + ' ' + window.innerHeight);
    objs.slice(0, 4).forEach(function (el, i) {
      var target = inSet[i % inSet.length];
      var a = el.getBoundingClientRect(), b = target.getBoundingClientRect();
      if (!a.width || !b.width) return;
      var x1 = a.left + a.width / 2, y1 = a.bottom, x2 = b.left + b.width / 2, y2 = b.top + b.height / 2;
      var my = (y1 + y2) / 2;
      var path = document.createElementNS(NS, 'path');
      path.setAttribute('class', 'nn-flow');
      path.setAttribute('d', 'M' + x1.toFixed(1) + ',' + y1.toFixed(1) + ' C' + x1.toFixed(1) + ',' + my.toFixed(1) + ' ' + x2.toFixed(1) + ',' + my.toFixed(1) + ' ' + x2.toFixed(1) + ',' + y2.toFixed(1));
      pins.appendChild(path);
      var c = document.createElementNS(NS, 'circle');
      c.setAttribute('class', 'nn-pin'); c.setAttribute('cx', x2.toFixed(1)); c.setAttribute('cy', y2.toFixed(1)); c.setAttribute('r', '4');
      pins.appendChild(c);
    });
  }

  function renderHandoff(withChime) {
    var sh = ensureShell(), flag = ui.flag, prof = ui.prof, mart = ui.mart;
    if (!ui.open || !flag || !prof) {
      sh.rail.hidden = true; sh.brief.hidden = true; sh.pins.hidden = true;
      return;
    }
    var share = Math.round((prof.set_keys / (prof.all_keys || 1)) * 100);
    if (take === 'A') {
      sh.brief.hidden = true; sh.pins.hidden = true;
      sh.rail.hidden = false; sh.rail.classList.toggle('folded', !!ui.folded);
      sh.rail.innerHTML = '';
      var hd = h('div', 'nn-rail-head', null, sh.rail);
      if (ui.folded) {
        var un = h('button', 'nn-btn pri', '✦ Loot drop (' + ui.picks.length + ')', hd);
        un.onclick = function () { ui.folded = false; play('open'); renderHandoff(false); };
        return;
      }
      var titleBox = h('div', null, null, hd);
      h('h2', null, '✦ Loot drop · ' + flag.label, titleBox);
      var controls = h('div', null, null, hd);
      controls.style.display = 'flex'; controls.style.alignItems = 'center'; controls.style.gap = '4px';
      controls.appendChild(takeSwitchEl());
      var foldB = h('button', 'nn-x', '▸', controls); foldB.title = 'Fold to a right-edge tab'; foldB.onclick = function () { ui.folded = true; renderHandoff(false); };
      var closeB = h('button', 'nn-x', '✕', controls); closeB.setAttribute('aria-label', 'Close hand-off'); closeB.onclick = closeHandoff;

      var meta = h('div', 'nn-rail-meta', null, sh.rail);
      h('div', null, Math.round(prof.set_keys).toLocaleString() + ' ' + flag.kind + 's (' + share + '% of ' + Math.round(prof.all_keys).toLocaleString() + ') · ' + flag.origin + ' · ' + flag.approval, meta);
      h('div', 'nn-expr', flag.expr, meta);

      var body = h('div', 'nn-rail-body', null, sh.rail);
      var hand = h('div', 'nn-loot-hand', null, body);
      var mid = (ui.picks.length - 1) / 2;
      ui.picks.forEach(function (pk, i) { renderMiniCard(pk, i, hand, (i - mid) * 1.4); });

      var foot = h('div', 'nn-rail-foot', null, sh.rail);
      var sum = h('div', 'nn-layer-summary', null, foot);
      var sTxt = h('span', null, null, sum);
      h('b', null, 'Your layer: ', sTxt);
      h('span', null, mart.kept.length + ' kept, ' + mart.dropped.length + ' dropped', sTxt);
      var detB = h('button', 'nn-btn', ui.showLayerA ? 'Hide fields' : 'Fields', sum);
      detB.onclick = function () { ui.showLayerA = !ui.showLayerA; renderHandoff(false); };
      if (ui.showLayerA) {
        var ll = h('div', 'nn-layer-list', null, foot);
        mart.kept.forEach(function (f) { var r = h('div', 'nn-layer-row', null, ll); h('span', 'nn-badge keep', f.rule, r); h('span', 'nn-fname', f.label, r); h('span', 'nn-fwhy', f.why, r); });
        mart.dropped.forEach(function (f) { var r = h('div', 'nn-layer-row', null, ll); h('span', 'nn-badge drop', f.rule, r); h('span', 'nn-fname', f.label, r); h('span', 'nn-fwhy', f.why, r); });
      }
      var openL = h('button', 'nn-btn pri', 'Open your layer (' + mart.kept.length + ' fields)', foot);
      openL.onclick = function () { openLayer(flag, mart, ui.picks[0]); };
      if (withChime) play('open');
    } else {
      sh.rail.hidden = true;
      sh.brief.hidden = false;
      sh.brief.innerHTML = '';
      var bhd = h('div', 'nn-brief-head', null, sh.brief);
      var bt = h('div', 'nn-brief-title', null, bhd);
      h('h2', null, 'Mission brief · ' + flag.label, bt);
      h('span', 'nn-badge prop', Math.round(prof.set_keys).toLocaleString() + ' ' + flag.kind + 's (' + share + '%)', bt);
      h('span', 'nn-badge', flag.origin + ' · ' + flag.approval, bt);

      var tabs = h('div', 'nn-brief-tabs', null, bhd);
      tabs.setAttribute('role', 'tablist');
      [['brief', 'Briefing (' + prof.signals.length + ')'], ['quests', 'Next quests (' + ui.picks.length + ')'], ['layer', 'Your layer (' + mart.kept.length + '/' + (mart.kept.length + mart.dropped.length) + ')']].forEach(function (t) {
        var tb = h('button', null, t[1], tabs);
        tb.type = 'button'; tb.dataset.btab = t[0]; tb.setAttribute('role', 'tab');
        tb.setAttribute('aria-selected', ui.tab === t[0] ? 'true' : 'false');
        tb.onclick = function () { ui.tab = t[0]; play('tap'); renderHandoff(false); };
      });
      var rightC = h('div', null, null, bhd);
      rightC.style.display = 'flex'; rightC.style.alignItems = 'center'; rightC.style.gap = '6px';
      rightC.appendChild(takeSwitchEl());
      var bx = h('button', 'nn-x', '✕', rightC); bx.setAttribute('aria-label', 'Close mission brief'); bx.onclick = closeHandoff;

      var bbody = h('div', 'nn-brief-body', null, sh.brief);
      if (ui.tab === 'brief') {
        var list = h('div', 'nn-obj-list', null, bbody);
        if (!prof.signals.length) {
          h('p', null, 'No sharp shift crossed the profile thresholds on this subset. Switch to Next quests or Your layer to explore.', list);
        } else {
          prof.signals.forEach(function (sig) {
            var card = h('div', 'nn-obj', null, list);
            card.dataset.signal = sig.signal;
            var oh = h('div', 'nn-obj-head', null, card);
            var rl = h('span', null, null, oh);
            h('span', 'nn-badge', sig.signal, rl);
            h('span', 'nn-rid', sig.row_id, rl);
            h('b', null, sig.label || sig.field || 'Set', oh);
            var pk = ui.picks.filter(function (p) { return p.profile_ids && p.profile_ids.indexOf(sig.row_id) >= 0; })[0];
            var rule = nnRows().pick_rules.filter(function (r) { return r.when_signal === sig.signal; })[0];
            var whyText = pk ? pk.why : (rule ? fillWhy(rule.why_template, sig, st.ds) : sig.how_js);
            card.title = sig.how_js;
            h('div', null, whyText, card);
            if (pk) card.onclick = function () { openPick(pk, ui.picks.indexOf(pk)); };
          });
        }
      } else if (ui.tab === 'quests') {
        var qg = h('div', 'nn-quests', null, bbody);
        ui.picks.forEach(function (pk, i) { renderMiniCard(pk, i, qg, null); });
      } else {
        var cols = h('div', 'nn-layer-cols', null, bbody);
        var ck = h('div', 'nn-layer-col', null, cols);
        var hkk = h('h3', null, 'Kept in your layer', ck); h('span', 'nn-badge keep', mart.kept.length, hkk);
        mart.kept.forEach(function (f) {
          var r = h('div', 'nn-layer-row', null, ck);
          h('span', 'nn-badge keep', f.rule, r);
          h('span', 'nn-fname', f.label, r);
          h('span', 'nn-fwhy', f.why + ' (' + f.coverage + ' filled)', r);
          if (f.row_id) h('span', 'nn-rid', f.row_id, r);
        });
        var cd = h('div', 'nn-layer-col', null, cols);
        var hdd = h('h3', null, 'Dropped (with reasons)', cd); h('span', 'nn-badge drop', mart.dropped.length, hdd);
        mart.dropped.forEach(function (f) {
          var r = h('div', 'nn-layer-row', null, cd);
          h('span', 'nn-badge drop', f.rule, r);
          h('span', 'nn-fname', f.label, r);
          h('span', 'nn-fwhy', f.why, r);
          if (f.row_id) h('span', 'nn-rid', f.row_id, r);
        });
        var actRow = h('div', 'nn-layer-actions', null, bbody);
        h('span', 'nn-expr', 'Mart: ' + mart.mart_id + ' · scope: ' + flag.expr, actRow);
        var ol = h('button', 'nn-btn pri', 'Open your layer in Studio (' + mart.kept.length + ' fields)', actRow);
        ol.onclick = function () { openLayer(flag, mart, ui.picks[0]); };
      }
      if (withChime) play('open');
      setTimeout(drawFlowLines, 30);
    }
  }

  function closeHandoff() {
    ui.open = false; ui.folded = false;
    renderHandoff(false);
  }

  function activateFlag(rec) {
    ui.flag = rec;
    ui.prof = profile(st.ds, rec);
    ui.picks = picks(st.ds, ui.prof);
    ui.mart = makeMart(st.ds, rec, ui.prof);
    ui.open = true; ui.folded = false; ui.activePick = -1;
    st.ext = st.ext || {};
    st.ext.narrow = { flag: rec.flag, take: take };
    renderHandoff(true);
    return { flag: rec, profile: ui.prof, picks: ui.picks, mart: ui.mart };
  }

  function saveAndOpen(sel, label) {
    var who = 'local'; try { who = localStorage.getItem('suite.user') || 'local'; } catch (e) {}
    var rec = saveFlagRecord(sel.ds, {
      flag: slug(label),
      label: label,
      kind: sel.kind,
      expr: sel.expr,
      filter: sel.filter,
      keys: sel.keys,
      key_count: sel.key_count,
      all_keys: sel.all_keys,
      row_count: sel.row_count,
      narrow_fields: sel.narrow_fields,
      fixed_fields: sel.fixed_fields,
      view_filters: sel.view_filters,
      origin: 'narrowing',
      made_by: who,
      made_at: new Date().toISOString(),
      from_view: st.viz,
      approval: 'proposed'
    });
    A.toast('Saved key flag “' + rec.label + '” (' + Math.round(rec.key_count).toLocaleString() + ' ' + rec.kind + 's)');
    return activateFlag(rec);
  }

  function reopenFlag(flagId) {
    var list = flagsOf(st.ds);
    var rec = flagId ? list.filter(function (x) { return x.flag === flagId; })[0] : list[0];
    if (!rec) { A.toast('No saved key flag on this dataset yet. Select marks and pick “Save as a key flag…”.'); return null; }
    return activateFlag(rec);
  }

  function runSave(c, directLabel) {
    var sel = extractSelection(c);
    if (sel.error) { play('refuse'); A.toast(sel.error); return null; }
    if (typeof directLabel === 'string' && directLabel.trim()) {
      return saveAndOpen(sel, directLabel.trim());
    }
    AC.askText(
      'Save as a key flag (' + Math.round(sel.key_count).toLocaleString() + ' ' + sel.kind + 's)',
      'Origin: narrowing · approval: proposed. Expression: ' + sel.expr,
      sel.default_label,
      function (name) { if (name && name.trim()) saveAndOpen(sel, name.trim()); }
    );
    return sel;
  }

  /* ---- register WHEN & DO handlers on SUITE_ACTIONS (driven by rows/objects.csv & rows/menu.csv) ---- */
  WHEN.keylevel = function () { return !!keyKind(st.ds); };
  WHEN.hasflag = function () { return flagsOf(st.ds).length > 0; };
  DO.selflag = function (c) { return runSave(c); };
  DO.markflag = function (c) { return runSave(c); };
  DO.narrowopen = function () { return reopenFlag(); };
  DO.narrowtake = function () { return setTake(take === 'A' ? 'B' : 'A'); };

  function afterPaint() {
    var m = st.ext && st.ext.mart;
    if (m && m.ds === st.ds) {
      [].slice.call(document.querySelectorAll('#pane-fields details.srel, #pane-fields .ssec')).forEach(function (el) { el.remove(); });
    }
    if (ui.open && ui.flag && st.ds !== ui.flag.ds && ui.flag.ds) { closeHandoff(); return; }
    if (ui.open && take === 'B' && ui.tab === 'brief') setTimeout(drawFlowLines, 40);
  }

  window.addEventListener('resize', function () { if (ui.open && take === 'B') drawFlowLines(); });

  window.SUITE_NARROW = {
    keyKind: keyKind,
    flags: flagsOf,
    profile: profile,
    picks: picks,
    makeMart: makeMart,
    saveFromSelection: function (label) {
      var c = window.SUITE_SELECT && SUITE_SELECT.ctx ? SUITE_SELECT.ctx() : null;
      if (!c && window.SUITE_SELECT && SUITE_SELECT.marks().length === 1) {
        var m = SUITE_SELECT.marks()[0];
        c = { kind: 'marks', members: [m], n: 1 };
      }
      return runSave(c, label || (c && extractSelection(c).default_label) || 'Narrowed set');
    },
    saveFromMark: function (info, label) { return runSave({ info: info }, label || undefined); },
    openPick: openPick,
    openLayer: function () { return ui.flag && ui.mart ? openLayer(ui.flag, ui.mart, ui.picks[0]) : null; },
    exitLayer: exitLayer,
    reopen: reopenFlag,
    close: closeHandoff,
    take: function () { return take; },
    setTake: setTake,
    state: function () { return ui; },
    filterGroups: filterGroups,
    afterPaint: afterPaint,
    membershipFilter: membershipFilter,
    rowsForFlag: rowsForFlag,
    compareModeFor: compareModeFor
  };
})();
