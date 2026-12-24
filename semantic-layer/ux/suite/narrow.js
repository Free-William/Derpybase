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
    var commonField = members.every(function (m) { return m.filt && m.filt[0] === members[0].filt[0]; }) ? members[0].filt[0] : null;
    var vals = commonField ? members.map(function (m) { return m.filt[1]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }) : [];
    var expr = '', filter = null, narrowFields = [], fixedFields = [];
    if (commonField && vals.length === 1) {
      expr = commonField + ' = ' + JSON.stringify(vals[0]);
      filter = [commonField, vals[0]];
      narrowFields = [commonField];
      fixedFields = [commonField];
    } else if (commonField && vals.length > 1) {
      expr = commonField + ' in (' + vals.map(function (v) { return JSON.stringify(v); }).join(', ') + ')';
      filter = ['in', commonField, vals.slice()];
      narrowFields = [commonField];
    } else {
      expr = 'keys(' + seen.length + ' rows)';
      filter = ['rid', '', seen.slice()];
      narrowFields = members.map(function (m) { return m.filt && m.filt[0]; }).filter(function (x, i, a) { return x && a.indexOf(x) === i; });
    }
    /* the view's own filters are part of the narrowing: a mark picked under "grade = 9" is 79 students, not the 320 its
       one value would reopen as once the grade filter is cleared (Codex BEAST, post-merge finding on PR 994). So the
       flag keeps the exact keys and spells the view filters into its expression */
    var ctx = (st.filters || []).filter(function (f) { return f && f[0] !== 'rid' && f[0] !== 'grp'; });
    var ctxText = ctx.map(function (f) {
      if (f[0] === 'in' || f[0] === 'nin') return f[1] + (f[0] === 'nin' ? ' not in (' : ' in (') + (f[2] || []).map(function (v) { return JSON.stringify(v); }).join(', ') + ')';
      return JSON.stringify(f);
    });
    if ((st.filters || []).length) {
      if (ctxText.length) expr = expr + ' and ' + ctxText.join(' and ');
      filter = ['rid', '', seen.slice()];
      ctx.forEach(function (f) { if (f[1] && narrowFields.indexOf(f[1]) < 0) narrowFields.push(f[1]); });
      ctx.forEach(function (f) { if (f[0] === 'in' && (f[2] || []).length === 1 && fixedFields.indexOf(f[1]) < 0) fixedFields.push(f[1]); });
    }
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
    if (flag.keys && flag.keys.length) return flag.keys.map(function (i) { return all[i]; }).filter(Boolean);
    if (!flag.filter) return [];
    if (flag.filter.length === 2) return all.filter(function (r) { return r[flag.filter[0]] === flag.filter[1]; });
    if (window.SUITE_FILTERS) return SUITE_FILTERS.apply(all, [flag.filter]);
    return [];
  }

  /* ---- Step 3: Profile the set against everyone (rows/signals.csv) ---- */
  function profile(ds, flag) {
    var all = S.D[ds] || [], set = rowsForFlag(ds, flag), hasW = hasCountRows(ds);
    var fs = S.fieldsOf(ds), minKeys = parseMinKeys();
    var setN = set.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0);
    var allN = all.reduce(function (s, r) { return s + weightOf(r, hasW); }, 0) || 1;
    var rid = 0, nextId = function () { return 'prof:' + (++rid); };
    var fieldStats = {}, signals = [];

    /* Per-field coverage & distinct stats (used by both signals and mart_rules) */
    fs.forEach(function (f) {
      var fn = f.field, covS = 0, covA = 0, valsS = {}, valsA = {};
      set.forEach(function (r) {
        var w = weightOf(r, hasW), v = r[fn];
        if (isFilled(v)) { covS += w; valsS[String(v)] = (valsS[String(v)] || 0) + w; }
      });
      all.forEach(function (r) {
        var w = weightOf(r, hasW), v = r[fn];
        if (isFilled(v)) { covA += w; valsA[String(v)] = (valsA[String(v)] || 0) + w; }
      });
      var distinctS = Object.keys(valsS).length, distinctA = Object.keys(valsA).length;
      fieldStats[fn] = {
        field: fn, label: flabel(ds, fn), kind: f.kind,
        coverage_in_set: setN ? covS / setN : 0, coverage_all: covA / allN,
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
      if (tsSet.length >= spanMin) {
        signals.push({
          row_id: nextId(), signal: 'time_span', field: f.field, label: flabel(ds, f.field),
          span: tsSet.length, grain: (f.unit || 'period').toLowerCase(), score: tsSet.length,
          how_js: 'times(set.' + f.field + ').length = ' + tsSet.length + ' >= ' + spanMin
        });
      }
      if (tsAll.length >= 2) {
        var cut = tsAll[Math.floor((tsAll.length * 2) / 3)];
        var sLast = set.reduce(function (a, r) { return a + (r[f.field] >= cut ? weightOf(r, hasW) : 0); }, 0) / setN;
        var aLast = all.reduce(function (a, r) { return a + (r[f.field] >= cut ? weightOf(r, hasW) : 0); }, 0) / allN;
        var lift = aLast > 0 ? sLast / aLast : 0;
        if (lift >= shiftHi || (lift > 0 && lift <= shiftLo)) {
          signals.push({
            row_id: nextId(), signal: 'time_shift', field: f.field, label: flabel(ds, f.field),
            share_set: pct(sLast), share_all: pct(aLast), lift: +lift.toFixed(2), score: Math.abs(Math.log(lift || 1)),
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
      var hhi = Object.keys(stF.vals_set).reduce(function (acc, k) { var sh = stF.vals_set[k] / setN; return acc + sh * sh; }, 0);
      if (ratio <= LIM('spread', 0.3) || hhi >= LIM('hhi', 0.25)) {
        var top3 = Object.keys(stF.vals_set).sort(function (a, b) { return stF.vals_set[b] - stF.vals_set[a]; }).slice(0, 3);
        var share = top3.reduce(function (a, k) { return a + stF.vals_set[k]; }, 0) / setN;
        signals.push({
          row_id: nextId(), signal: 'geo_spread', field: f.field, label: flabel(ds, f.field),
          n_places: top3.length, share: pct(share), hhi: +hhi.toFixed(2), score: hhi * 4,
          how_js: 'distinct_ratio(' + f.field + ') = ' + ratio.toFixed(2) + ', HHI = ' + hhi.toFixed(2)
        });
      }
    });

    /* pairs: two non-constant dims whose joint top cell has lift >= 2 */
    var pairDims = dimFields.filter(function (f) { return !fieldStats[f.field].constant; }).slice(0, 6);
    var bestPair = null;
    for (var i = 0; i < pairDims.length; i++) {
      for (var j = i + 1; j < pairDims.length; j++) {
        var fa = pairDims[i].field, fb = pairDims[j].field, cs = {}, ca = {};
        set.forEach(function (r) { if (isFilled(r[fa]) && isFilled(r[fb])) { var k = r[fa] + '\u0001' + r[fb]; cs[k] = (cs[k] || 0) + weightOf(r, hasW); } });
        all.forEach(function (r) { if (isFilled(r[fa]) && isFilled(r[fb])) { var k = r[fa] + '\u0001' + r[fb]; ca[k] = (ca[k] || 0) + weightOf(r, hasW); } });
        Object.keys(cs).forEach(function (k) {
          var wS = cs[k], wA = ca[k] || 0;
          if (wS < minKeys || !wA) return;
          var lift = (wS / setN) / (wA / allN);
          if (lift >= pairLiftMin && (!bestPair || lift > bestPair.lift)) {
            var p = k.split('\u0001');
            bestPair = { fieldA: fa, fieldB: fb, a: p[0], b: p[1], lift: +lift.toFixed(2), keys: Math.round(wS) };
          }
        });
      }
    }
    if (bestPair) {
      signals.push({
        row_id: nextId(), signal: 'pairs', field: bestPair.fieldA, field2: bestPair.fieldB,
        label: flabel(ds, bestPair.fieldA) + ' × ' + flabel(ds, bestPair.fieldB),
        a: bestPair.a, b: bestPair.b, lift: bestPair.lift, score: bestPair.lift,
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
      var k = [sg.signal, sg.share_set, sg.share_all, sg.lift, sg.keys, sg.n, sg.set_med, sg.all_med].join('|');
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
    var firstMeasure = (fs.filter(function (f) { return f.kind === 'measure' && f.field === 'rows'; })[0] || fs.filter(function (f) { return f.kind === 'measure'; })[0] || {}).field;
    var firstDim = (fs.filter(function (f) { return (f.kind === 'dim' || f.kind === 'level') && prof.fields[f.field] && !prof.fields[f.field].constant; })[0] || {}).field;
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
      want.y = sig.field;
      if (firstDim) want.x = firstDim;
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
    var enc = S.fit(ds, vizId, want);
    if (enc) return { viz: vizId, enc: enc };
    /* Fallback to a fitting viz in the same family or bar/table */
    var fam = (R.families || []).filter(function (x) { return x.views.split('|').indexOf(vizId) >= 0; })[0];
    var cands = (fam ? fam.views.split('|') : []).concat(['bar', 'table']);
    for (var i = 0; i < cands.length; i++) {
      var e2 = S.fit(ds, cands[i], want);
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
      var p0 = rules.filter(function (r) { return r.rule === 'P0'; })[0] || { rule: 'P0', family: 'ranking', viz: 'table' };
      var enc0 = S.fit(ds, 'table', {}) || {};
      out.push({
        rule: p0.rule, signal: 'size', family: p0.family, viz: 'table', viz_title: 'Table', viz_glyph: '▦',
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
    var kept = [], dropped = [], restrictedCount = 0;

    S.fieldsOf(ds).forEach(function (f) {
      var fn = f.field, stF = prof.fields[fn] || { coverage_in_set: 0, distinct_in_set: 0, constant: true, row_id: '' };
      var base = { field: fn, label: flabel(ds, fn), kind: f.kind, coverage: pct(stF.coverage_in_set), distinct: stF.distinct_in_set, row_id: stF.row_id };
      /* Drop rules first: M6 rights, M8 fixed by expr, M4 constant, M5 near-empty */
      if (window.SUITE_SECURITY && SUITE_SECURITY.isRestricted && SUITE_SECURITY.isRestricted(ds, fn)) {
        restrictedCount++;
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
      } else if (f.kind === 'time' || fn === 'rows' || f.kind === 'label') {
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
    if (!flag || !flag.filter) return;
    var f = flag.filter, fJson = JSON.stringify(f);
    if (!st.filters.some(function (x) { return JSON.stringify(x) === fJson; })) {
      st.filters.push(f);
    }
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
    var flt = ui.flag && ui.flag.filter && ui.flag.filter.length === 2 ? [ui.flag.filter] : [];
    var savedD = null;
    if (ui.flag && ui.flag.filter && ui.flag.filter.length !== 2 && window.SUITE_FILTERS) {
      savedD = S.D[st.ds];
      S.D[st.ds] = SUITE_FILTERS.apply(savedD, [ui.flag.filter]);
    }
    try { S.render(sv, st.ds, pick.viz, pick.enc, { mini: true, W: 280, H: 90, look: st.look, filters: flt }); }
    catch (e) { /* keep card usable even if mini chart throws */ }
    finally { if (savedD) S.D[st.ds] = savedD; }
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
    var fl = ui.flag && ui.flag.filter, inSet = mks.filter(function (m) {
      var f = m.__info && m.__info.filt;
      if (!fl || !f) return false;
      if (fl.length === 2) return f[0] === fl[0] && String(f[1]) === String(fl[1]);   /* one value: [field, value] */
      return fl[0] === 'in' && f[0] === fl[1] && fl[2].map(String).indexOf(String(f[1])) >= 0;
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
    afterPaint: afterPaint
  };
})();
