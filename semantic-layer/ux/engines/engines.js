/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   One engine room for Studio and Enterprise. It finds out what this device and host can do (rows/caps.csv), picks
   the best engine for each job (rows/engines.csv, rows/tiers.csv, rows/policy.csv), checks a fast engine against
   the row-object engine the first time it answers, and falls back with a reason when anything is refused.
   Data first: which engines exist, what they need, their order and every threshold are rows. This file holds only
   the probes, the two JavaScript engines and the glue to the WebAssembly one (engines.c).
   Works in a page (window.DERPY_ENGINES) and in node (module.exports) for the tests. */
(function (root) {
  'use strict';
  var ROWS = root.DERPY_ENGINE_ROWS || {}, WASM = root.DERPY_ENGINE_WASM || {};
  var IX = typeof Symbol === 'function' ? Symbol('derpy.row') : '__derpy_row';
  var now = function () { return (root.performance && root.performance.now) ? root.performance.now() : Date.now(); };
  var pol = function (id, d) { var r = (ROWS.policy || []).filter(function (x) { return x.id === id; })[0]; return r ? (isNaN(+r.value) ? r.value : +r.value) : d; };
  var E = { caps: {}, tier: null, log: [], held: {}, picks: {}, race: null, ready: null, rows: ROWS };

  /* ---------------------------------------------------------------- remembered picks and races (nothing leaves the browser) */
  function load() { try { var s = JSON.parse(root.localStorage.getItem(pol('store_key', 'derpy.engines')) || '{}'); E.picks = s.picks || {}; E.race = s.race || null; } catch (e) { /* private mode or node */ } }
  function save() { try { root.localStorage.setItem(pol('store_key', 'derpy.engines'), JSON.stringify({ picks: E.picks, race: E.race })); } catch (e) { /* ignore */ } }

  /* ---------------------------------------------------------------- probes: each id in rows/caps.csv names one */
  function b64(s) { if (typeof atob === 'function') { var bin = atob(s), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; } return new Uint8Array(Buffer.from(s, 'base64')); }
  /* the smallest SIMD module: one function that returns a v128 constant's lane. Validating it asks the host the real question */
  var SIMD_PROBE = new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11]);
  var PROBES = {
    wasm: function () { try { return typeof WebAssembly === 'object' && WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0])) && !!new WebAssembly.Module(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0])); } catch (e) { E.why.wasm = String(e && e.message || e); return false; } },
    wasm_simd: function () { try { return typeof WebAssembly === 'object' && WebAssembly.validate(SIMD_PROBE); } catch (e) { return false; } },
    webgl2: function () { try { var d = root.document; if (!d) return false; var c = d.createElement('canvas'), g = c.getContext('webgl2'); if (!g) return false; E.gpuName = gpuName(g); return true; } catch (e) { return false; } },
    webgpu: function () { return !!(root.navigator && root.navigator.gpu); },   /* the adapter is asked for in detect(), async */
    software_gl: function () { return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(E.gpuName || ''); },
    workers: function () { return typeof root.Worker === 'function'; },
    threads: function () { return typeof SharedArrayBuffer === 'function' && !!root.crossOriginIsolated; },
    cores: function () { return (root.navigator && root.navigator.hardwareConcurrency) || 2; },
    memory_gb: function () { return (root.navigator && root.navigator.deviceMemory) || 4; },
    reduce_motion: function () { try { return !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { return false; } }
  };
  E.why = {};
  function gpuName(g) { try { var x = g.getExtension('WEBGL_debug_renderer_info'); return String(x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER)); } catch (e) { return ''; } }

  function pickTier() {
    var m = E.caps.memory_gb, c = E.caps.cores, t = (ROWS.tiers || []).filter(function (r) { return m >= +r.min_memory_gb && c >= +r.min_cores; });
    return t[t.length - 1] || (ROWS.tiers || [])[0] || { tier: 'laptop', max_rows: 1000000, max_dots: 1000000, label: 'Laptop' };
  }

  /* Sync probes first, so a page can draw at once; then the async ones (the WebGPU adapter, the WebAssembly modules). */
  E.detect = function (opts) {
    opts = opts || {};
    load();
    (ROWS.caps || []).forEach(function (c) { var f = PROBES[c.probe]; E.caps[c.id] = f ? f() : false; });
    if (opts.deny) opts.deny.forEach(function (id) { E.caps[id] = false; E.why[id] = 'turned off for this page'; });   /* tests and hosts that know better */
    E.tier = pickTier();
    E.ready = Promise.all([wasmUp(), gpuUp(opts)]).then(function () { E.tier = pickTier(); emit('ready'); return E; });
    return E;
  };
  function gpuUp(opts) {
    if (!E.caps.webgpu || (opts.deny || []).indexOf('webgpu') >= 0) { E.caps.webgpu = false; return Promise.resolve(); }
    return root.navigator.gpu.requestAdapter().then(function (a) {
      if (!a) { E.caps.webgpu = false; E.why.webgpu = 'no adapter'; return; }
      E.adapter = a; var info = a.info || {};
      E.gpuName = E.gpuName || [info.vendor, info.architecture, info.description].filter(Boolean).join(' ');
      if (info.isFallbackAdapter || /swiftshader/i.test(E.gpuName)) E.caps.software_gl = true;
      return a.requestDevice().then(function (d) { E.device = d; }, function (e) { E.caps.webgpu = false; E.why.webgpu = String(e.message || e); });
    }, function (e) { E.caps.webgpu = false; E.why.webgpu = String(e && e.message || e); });
  }
  function wasmUp() {
    var tries = [];
    if (E.caps.wasm && E.caps.wasm_simd && WASM.simd) tries.push(['wasm_simd', WASM.simd]);
    if (E.caps.wasm && WASM.plain) tries.push(['wasm', WASM.plain]);
    E.mods = {};
    return tries.reduce(function (p, t) {
      return p.then(function () {
        return WebAssembly.instantiate(b64(t[1]), {}).then(function (r) { E.mods[t[0]] = r.instance.exports; },
          function (e) { E.caps[t[0]] = false; E.why[t[0]] = 'the host refused it: ' + String(e && e.message || e); });
      });
    }, Promise.resolve());
  }

  /* ---------------------------------------------------------------- choosing */
  function needsMet(r) { return !r.needs || r.needs.split('|').every(function (c) { return !!E.caps[c]; }); }
  function usable(r) { return needsMet(r) && !E.held[r.job + ':' + r.engine] && (r.job === 'draw' || r.engine.indexOf('wasm') < 0 || E.mods && E.mods[r.engine]); }
  E.engines = function (job) { return (ROWS.engines || []).filter(function (r) { return r.job === job; }).sort(function (a, b) { return a.rank - b.rank; }); };
  /* the engine for a job at size n: the person's pick, else the race winner (policy prefer=measured), else the first by rank whose needs are met */
  E.choose = function (job, n) {
    var all = E.engines(job), base = all[all.length - 1], fit = all.filter(function (r) { return usable(r) && (n || 0) >= +r.min_n; });
    if (!fit.length) return base;
    var by = function (e) { return fit.filter(function (r) { return r.engine === e; })[0]; };
    if (E.picks[job] && by(E.picks[job])) return by(E.picks[job]);   /* a pick holds wherever that engine pays (its min_n) */
    if (pol('prefer', 'measured') === 'measured' && E.race && E.race[job] && by(E.race[job].winner)) return by(E.race[job].winner);
    return fit[0];
  };
  E.why_pick = function (job, n) {
    var r = E.choose(job, n), all = E.engines(job);
    if (E.picks[job] && E.picks[job] === r.engine) return 'your pick';
    if (E.race && E.race[job] && E.race[job].winner === r.engine) return 'fastest on this device in the last race (' + E.race[job].ms[r.engine].toFixed(1) + ' ms)';
    if (r === all[all.length - 1] && n < +((all.filter(usable)[0] || {}).min_n || 0)) return 'small enough that the plain engine is best';
    var skipped = all.filter(function (x) { return x.rank < r.rank; }).map(function (x) { return x.label + ' (' + (E.held[job + ':' + x.engine] || (needsMet(x) ? 'not loaded' : 'needs ' + x.needs.split('|').filter(function (c) { return !E.caps[c]; }).join(', '))) + ')'; });
    return skipped.length ? 'best available; skipped ' + skipped.join('; ') : 'the best engine, and this device has what it needs';
  };
  E.pick = function (job, engine) { if (engine) E.picks[job] = engine; else delete E.picks[job]; save(); emit('pick'); };
  E.hold = function (job, engine, why) { E.held[job + ':' + engine] = why; record(job, engine, 0, 0, false, why); emit('hold'); };

  var subs = [];
  E.on = function (f) { subs.push(f); };
  function emit(what) { subs.forEach(function (f) { try { f(what, E); } catch (e) { /* a listener's bug is its own */ } }); }
  function record(job, engine, n, ms, ok, note) { E.log.push({ t: Date.now(), job: job, engine: engine, n: n, ms: ms, ok: ok, note: note || '' }); if (E.log.length > 200) E.log.shift(); emit('log'); }

  /* ---------------------------------------------------------------- tables: columns built once per base array */
  /* A base array of row objects becomes a table: each row is stamped with its index, each field becomes a lane on first use
     (keys: text -> small numbers by first appearance, as String(v) with null and undefined as '', exactly the row engine's
     text key; values: numbers as doubles, anything else NaN). Lanes are spot-checked against the rows on every use. */
  var TABLES = [], KEEP = 4;
  function table(rows) {
    for (var i = 0; i < rows.length; i++) if (!rows[i] || typeof rows[i] !== 'object') return null;
    var t = { id: TABLES.length, rows: rows, n: rows.length, keys: {}, vals: {}, wasm: {} };
    for (i = 0; i < rows.length; i++) Object.defineProperty(rows[i], IX, { value: t.id * 0x100000000 + i, enumerable: false, configurable: true });
    TABLES.push(t);
    /* only the newest few tables keep their lanes; WebAssembly memory starts again so old lanes don't pile up */
    TABLES.forEach(function (x, j) { if (x && j < TABLES.length - KEEP) TABLES[j] = null; if (x) x.wasm = {}; });
    Object.keys(E.mods || {}).forEach(function (k) { E.mods[k].reset(); });
    return t;
  }
  /* the table these rows belong to; rows from a bigger array seen later (a whole dataset after a filtered part of it)
     make a new table, so the whole set is the base and every part of it is a selection */
  function tableOf(rows, fresh) {
    var a = rows[0] && rows[0][IX], t = a === undefined ? null : TABLES[Math.floor(a / 0x100000000)];
    if (!fresh && t && t.rows.length === t.n && rows.length <= t.n) return t;
    return table(rows);
  }
  function keyLane(t, f) {
    if (t.keys[f]) return t.keys[f];
    var n = t.n, lane = new Uint32Array(n), dict = new Map(), vals = [];
    for (var i = 0; i < n; i++) { var v = t.rows[i][f], s = v == null ? '' : String(v), k = dict.get(s); if (k === undefined) { k = vals.length; dict.set(s, k); vals.push(s); } lane[i] = k; }
    return (t.keys[f] = { lane: lane, card: vals.length, dict: dict });
  }
  function valLane(t, f) {
    if (t.vals[f]) return t.vals[f];
    var n = t.n, lane = new Float64Array(n), nan = false;
    for (var i = 0; i < n; i++) { var v = t.rows[i][f]; if (typeof v === 'number') { if (v !== v) nan = true; lane[i] = v; } else lane[i] = NaN; }
    return (t.vals[f] = { lane: lane, nan: nan });
  }
  /* rows edited in place since the lanes were made? 32 evenly spaced rows are compared; a difference rebuilds the lane */
  function spot(t, f, kind) {
    var L = kind === 'k' ? t.keys[f] : t.vals[f]; if (!L) return;
    var step = Math.max(1, Math.floor(t.n / 32));
    for (var i = 0; i < t.n; i += step) {
      var v = t.rows[i][f];
      if (kind === 'k') { var s = v == null ? '' : String(v); if (L.dict.get(s) !== L.lane[i]) { delete t.keys[f]; delete t.wasm['k' + f]; return; } }
      else { var d = typeof v === 'number' ? v : NaN; if (!(d === L.lane[i] || (d !== d && L.lane[i] !== L.lane[i]))) { delete t.vals[f]; delete t.wasm['v' + f]; return; } }
    }
  }

  /* the selection: which base rows the caller passed, as a bit plane. Rows out of base order, from another table or
     repeated make the fast path decline (null), and the row engine answers */
  function selOf(t, rows) {
    if (rows === t.rows) return { sel: null, count: t.n };
    var w = new Uint32Array((t.n + 31) >>> 5), last = -1, base = t.id * 0x100000000;
    for (var j = 0; j < rows.length; j++) { var x = rows[j] && rows[j][IX]; if (x === undefined) return null; var i = x - base; if (i <= last || i >= t.n) return null; last = i; w[i >>> 5] |= 1 << (i & 31); }
    return { sel: w, count: rows.length };
  }

  /* ---------------------------------------------------------------- the two typed-array engines: columns (JS) and wasm */
  function groupJS(t, keyL, val, sel) {
    var n = t.n, key = keyL.lane, gid = new Uint32Array(n), map = new Uint32Array(keyL.card), first = [], G = 0;
    for (var i = 0; i < n; i++) {
      if (sel && !((sel[i >>> 5] >>> (i & 31)) & 1)) { gid[i] = 0xFFFFFFFF; continue; }
      var g = map[key[i]]; if (!g) { g = ++G; map[key[i]] = g; first.push(i); } gid[i] = g - 1;
    }
    var sum = new Float64Array(G), num = new Uint32Array(G), rc = new Uint32Array(G);
    for (i = 0; i < n; i++) { var q = gid[i]; if (q === 0xFFFFFFFF) continue; rc[q]++; if (val) { var v = val[i]; if (v === v) { sum[q] += v; num[q]++; } } }
    return { G: G, gid: gid, first: first, sum: sum, num: num, rows: rc };
  }
  function lanePtr(t, X, k, arr) {   /* copies a lane into wasm memory once per table and field */
    if (t.wasm[k] && t.wasm[k].X === X && t.wasm[k].len === arr.length) return t.wasm[k].p;
    var p = X.alloc(arr.byteLength); if (!p) throw new Error('WebAssembly memory refused ' + arr.byteLength + ' bytes');
    new arr.constructor(X.memory.buffer, p, arr.length).set(arr); t.wasm[k] = { X: X, p: p, len: arr.length }; return p;
  }
  function groupWasm(X, t, kname, keyL, vname, val, sel) {
    var n = t.n;
    var kp = lanePtr(t, X, 'k' + kname, keyL.lane), vp = val ? lanePtr(t, X, 'v' + vname, val) : 0;
    var top = X.alloc(0), sp = 0;
    if (sel) { sp = X.alloc(sel.byteLength); new Uint32Array(X.memory.buffer, sp, sel.length).set(sel); }
    var mp = X.alloc(keyL.card * 4); new Uint32Array(X.memory.buffer, mp, keyL.card).fill(0);
    var gp = X.alloc(n * 4), fp = X.alloc(Math.min(n, keyL.card) * 4 + 4);
    if (!mp || !gp || !fp) throw new Error('WebAssembly memory refused the scratch lanes');
    var G = X.densify(n, kp, sp, mp, gp, fp);
    var sum = X.alloc(G * 8), num = X.alloc(G * 4), rc = X.alloc(G * 4), mn = X.alloc(G * 8), mx = X.alloc(G * 8);
    X.tally(n, gp, vp, G, sum, num, rc, mn, mx);
    var B = X.memory.buffer, out = { G: G, gid: new Uint32Array(B, gp, n).slice(), first: Array.prototype.slice.call(new Uint32Array(B, fp, G)),
      sum: new Float64Array(B, sum, G).slice(), num: new Uint32Array(B, num, G).slice(), rows: new Uint32Array(B, rc, G).slice() };
    rewind(X, top);
    return out;
  }
  /* scratch goes back after each answer; the lanes made before it stay */
  function rewind(X, to) { X.release(to); }

  /* a combined key for two or more fields: lanes combined pairwise (wasm combine, or JS), refused past policy max_combo */
  function comboLane(t, fields) {
    var name = fields.join('\u0001'); if (t.keys[name]) return t.keys[name];
    var L = keyLane(t, fields[0]), lane = L.lane, card = L.card;
    for (var j = 1; j < fields.length; j++) {
      var M = keyLane(t, fields[j]); if (card * M.card > pol('max_combo', 16777216)) return null;
      var out = new Uint32Array(t.n); for (var i = 0; i < t.n; i++) out[i] = lane[i] * M.card + M.lane[i];
      lane = out; card = card * M.card;
    }
    return (t.keys[name] = { lane: lane, card: card, dict: null, combo: fields });
  }

  /* ---------------------------------------------------------------- the tally job, as Studio's agg() asks it */
  /* E.group(rows, keys, m) -> null (the caller's row engine answers) or groups shaped like Studio's agg():
     [{key, s, n, rows (filled on first read, for every group at once), first}] in order of first appearance. */
  E.group = function (rows, keys, m, opts) {
    opts = opts || {};
    var eng = opts.engine ? E.engines('tally').filter(function (r) { return r.engine === opts.engine; })[0] : E.choose('tally', rows.length);
    if (!eng || eng.engine === 'rows' || !rows.length || !keys.length) return null;
    var t0 = now(), t = tableOf(rows); if (!t) return null;
    var S = selOf(t, rows); if (!S && t.rows !== rows) { t = tableOf(rows, true); S = t && selOf(t, rows); } if (!S) return null;
    keys.forEach(function (k) { spot(t, k, 'k'); }); if (m) spot(t, m, 'v');
    var KL = keys.length === 1 ? keyLane(t, keys[0]) : comboLane(t, keys); if (!KL) return null;
    var V = m ? valLane(t, m) : null; if (V && V.nan) return null;   /* a real NaN value: the row engine adds it as JavaScript does */
    var res;
    try {
      if (eng.engine === 'columns') res = groupJS(t, KL, V && V.lane, S.sel);
      else { var X = E.mods && E.mods[eng.engine]; if (!X) return null; res = groupWasm(X, t, keys.join('\u0001'), KL, m, V && V.lane, S.sel); }
    } catch (e) { E.hold('tally', eng.engine, String(e.message || e)); return null; }
    var out = shape(t, keys, res);
    record('tally', eng.engine, S.count, now() - t0, true, keys.join(' × ') + (m ? ' · ' + m : ''));
    out.engine = eng.engine;
    return out;
  };
  function shape(t, keys, res) {
    var groups = new Array(res.G), filled = false;
    function fill() {   /* the rows behind each group, made once, for every group, the first time any group's rows are read */
      if (filled) return; filled = true; var lists = groups.map(function () { return []; });
      for (var i = 0; i < t.n; i++) { var q = res.gid[i]; if (q !== 0xFFFFFFFF) lists[q].push(t.rows[i]); }
      groups.forEach(function (g, j) { Object.defineProperty(g, 'rows', { value: lists[j], writable: true, enumerable: true, configurable: true }); });
    }
    for (var g = 0; g < res.G; g++) {
      var r0 = t.rows[res.first[g]], o = { key: keys.map(function (x) { return r0[x]; }), s: res.sum[g], n: res.num[g], count: res.rows[g], first: res.first[g] };
      Object.defineProperty(o, 'rows', { get: function () { fill(); return this.rows; }, set: function (v) { Object.defineProperty(this, 'rows', { value: v, writable: true, enumerable: true, configurable: true }); }, enumerable: true, configurable: true });
      groups[g] = o;
    }
    return groups;
  }

  /* The check: a fast engine's groups against the row engine's, every key, every sum to the last bit, every count.
     Returns '' when they agree, or the first difference. */
  E.compare = function (fast, ref) {
    if (fast.length !== ref.length) return 'group count ' + fast.length + ' vs ' + ref.length;
    for (var i = 0; i < ref.length; i++) {
      var a = fast[i], b = ref[i];
      if (a.key.join('\u0001') !== b.key.join('\u0001')) return 'group ' + i + ' key ' + a.key + ' vs ' + b.key;
      if (!Object.is(a.s, b.s)) return 'group ' + b.key + ' sum ' + a.s + ' vs ' + b.s;
      if (a.n !== b.n) return 'group ' + b.key + ' count ' + a.n + ' vs ' + b.n;
      if (a.count !== undefined && b.rows && a.count !== b.rows.length) return 'group ' + b.key + ' rows ' + a.count + ' vs ' + b.rows.length;
    }
    return '';
  };
  E.verified = {};
  /* Wraps a page's own row engine: E.wrap(agg) -> agg that takes the fast path when it can, checks it on first use per
     dataset and engine (policy verify_first_use), and holds the engine on any difference. fn and the caller's reducer
     stay the caller's: this only replaces the grouping and adding up. */
  E.wrapGroup = function (refGroup) {
    return function (rows, keys, m) {
      var fast = E.group(rows, keys, m);
      if (!fast) return refGroup(rows, keys, m);
      var tid = rows[0] && rows[0][IX] !== undefined ? Math.floor(rows[0][IX] / 0x100000000) : -1, vk = fast.engine + ':' + tid;
      if (pol('verify_every', 0) || (pol('verify_first_use', 1) && !E.verified[vk])) {
        var ref = refGroup(rows, keys, m), diff = E.compare(fast, ref);
        if (diff) { E.hold('tally', fast.engine, 'answered differently from the row engine: ' + diff); return ref; }
        E.verified[vk] = 1; record('tally', fast.engine, rows.length, 0, true, 'checked against the row engine: every group matched');
      }
      return fast;
    };
  };

  /* ---------------------------------------------------------------- races: time every usable engine on the same rows */
  E.raceTally = function (rows, keys, m, refGroup) {
    var reps = pol('race_repeats', 5), res = { job: 'tally', n: rows.length, ms: {}, ok: {}, winner: null };
    E.engines('tally').forEach(function (r) {
      if (!usable(r)) return;
      var times = [], out = null, ref = null;
      for (var k = 0; k < reps; k++) {
        var t0 = now();
        out = r.engine === 'rows' ? refGroup(rows, keys, m) : E.group(rows, keys, m, { engine: r.engine });
        if (out && r.engine !== 'rows') out.forEach(function () {});
        times.push(now() - t0);
      }
      if (!out) return;
      if (r.engine !== 'rows') { ref = refGroup(rows, keys, m); var d = E.compare(out, ref); res.ok[r.engine] = !d; if (d) { E.hold('tally', r.engine, d); return; } } else res.ok.rows = true;
      times.sort(function (a, b) { return a - b; }); res.ms[r.engine] = times[Math.floor(times.length / 2)];
    });
    var best = Object.keys(res.ms).filter(function (e) { return res.ok[e]; }).sort(function (a, b) { return res.ms[a] - res.ms[b]; })[0];
    res.winner = best; E.race = E.race || {}; E.race.tally = res; save(); emit('race'); return res;
  };

  /* ---------------------------------------------------------------- the draw job: many dots on one canvas */
  /* E.dots(canvas, {x, y, color (Uint8 per dot, index into palette), palette ['#rrggbb'], r (px), alpha, x0,x1,y0,y1, engine})
     -> {engine, ms, ready (a promise of the canvas with the picture in it), pick(px,py) -> dot index or -1}. Every engine
     draws the same dots; density paints counts. sync: true asks for the picture at once (WebGPU's comes later, so WebGL 2 or density stands in). */
  function hex(c) { var m = /^#?([0-9a-f]{6})$/i.exec(c || '') || [0, '4477aa']; var v = parseInt(m[1], 16); return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; }
  E.dots = function (cv, o) {
    var eng = o.engine ? E.engines('draw').filter(function (r) { return r.engine === o.engine; })[0] : E.choose('draw', o.x.length), t0 = now(), out;
    if (o.sync && eng.engine === 'webgpu') eng = E.engines('draw').filter(function (r) { return r.engine !== 'webgpu' && (r.engine === 'density' || usable(r)); })[0];   /* a caller that needs the picture now: WebGPU answers later */
    var dpr = root.devicePixelRatio || 1, W = cv.width = Math.round(cv.clientWidth * dpr) || cv.width, H = cv.height = Math.round(cv.clientHeight * dpr) || cv.height;
    try {
      if (eng.engine === 'webgl2') out = drawGL(cv, o, W, H, dpr);
      else if (eng.engine === 'webgpu') out = drawGPU(cv, o, W, H, dpr);
      else out = drawDensity(cv, o, W, H);
    } catch (e) { E.hold('draw', eng.engine, String(e.message || e)); return E.dots(cv, Object.assign({}, o, { engine: E.choose('draw', o.x.length).engine })); }
    if (out && out.ready) out.ready = out.ready.catch(function (e) { E.hold('draw', eng.engine, 'the picture could not be read back: ' + String(e && e.message || e)); throw e; });
    if (!out) return E.dots(cv, Object.assign({}, o, { engine: 'density' }));
    out.engine = eng.engine; out.ms = now() - t0; out.pick = picker(o, W, H, dpr); if (!out.ready) out.ready = Promise.resolve(cv);
    record('draw', eng.engine, o.x.length, out.ms, true, o.note || '');
    return out;
  };
  /* A picture of the dots as a data URL, with the fallback built in: if the GPU path fails now or when its picture is
     read back, that engine is held and the next one draws, down to density, which always works.
     -> {first: the first E.dots answer (engine, ms, pick), url: a promise of the PNG data URL, engine: a promise of who drew it} */
  E.picture = function (o, cssW, cssH) {
    var dpr = root.devicePixelRatio || 1, mk = function () { var c = root.document.createElement('canvas'); c.width = Math.round(cssW * dpr); c.height = Math.round(cssH * dpr); return c; };
    var first = E.dots(mk(), o), who = first.engine;
    var url = first.ready.then(function (c) { return c.toDataURL('image/png'); }, function () {
      var again = E.dots(mk(), Object.assign({}, o, { engine: E.choose('draw', o.x.length).engine })); who = again.engine; first.pick = again.pick;
      return again.ready.then(function (c) { return c.toDataURL('image/png'); }, function () { var d = E.dots(mk(), Object.assign({}, o, { engine: 'density' })); who = 'density'; return d.ready.then(function (c) { return c.toDataURL('image/png'); }); });
    });
    return { first: first, url: url, engine: url.then(function () { return who; }) };
  };
  function picker(o, W, H, dpr) {   /* hover: a coarse grid of the dots, built on first use; nearest dot within 8 px */
    var grid = null, C = 16;
    return function (px, py) {
      if (!grid) { grid = new Map(); for (var i = 0; i < o.x.length; i++) { var X = sx(o, o.x[i], W) / dpr, Y = sy(o, o.y[i], H) / dpr; if (X !== X || Y !== Y) continue; var k = Math.floor(X / C) + ',' + Math.floor(Y / C), a = grid.get(k); if (a) a.push(i); else grid.set(k, [i]); } }
      var best = -1, bd = 64, cx = Math.floor(px / C), cy = Math.floor(py / C);
      for (var gx = cx - 1; gx <= cx + 1; gx++) for (var gy = cy - 1; gy <= cy + 1; gy++) (grid.get(gx + ',' + gy) || []).forEach(function (i) { var dx = sx(o, o.x[i], W) / dpr - px, dy = sy(o, o.y[i], H) / dpr - py, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = i; } });
      return best;
    };
  }
  function sx(o, v, W) { return (v - o.x0) / ((o.x1 - o.x0) || 1) * (W - 2 * (o.pad || 0) * (root.devicePixelRatio || 1)) + (o.pad || 0) * (root.devicePixelRatio || 1); }
  function sy(o, v, H) { return (o.y1 - v) / ((o.y1 - o.y0) || 1) * (H - 2 * (o.pad || 0) * (root.devicePixelRatio || 1)) + (o.pad || 0) * (root.devicePixelRatio || 1); }
  function packed(o) {   /* one interleaved array: x, y in clip space and the palette index, made once per draw */
    var n = o.x.length, a = new Float32Array(n * 3), px = (o.pad || 0) / Math.max(1, o.cssW || 1) * 2, py = (o.pad || 0) / Math.max(1, o.cssH || 1) * 2;
    for (var i = 0; i < n; i++) { a[i * 3] = -1 + px + (o.x[i] - o.x0) / ((o.x1 - o.x0) || 1) * (2 - 2 * px); a[i * 3 + 1] = -1 + py + (o.y[i] - o.y0) / ((o.y1 - o.y0) || 1) * (2 - 2 * py); a[i * 3 + 2] = o.color ? o.color[i] : 0; }
    return a;
  }
  function drawGL(cv, o, W, H, dpr) {
    var g = cv.getContext('webgl2', { premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true }); if (!g) return null;
    o.cssW = W / dpr; o.cssH = H / dpr;
    var vs = '#version 300 es\nin vec3 p;uniform float r;uniform vec3 pal[8];out vec3 c;void main(){gl_Position=vec4(p.xy,0.,1.);gl_PointSize=r;c=pal[int(p.z)%8];}',
      fs = '#version 300 es\nprecision mediump float;in vec3 c;uniform float a;out vec4 o;void main(){vec2 d=gl_PointCoord*2.-1.;float q=dot(d,d);if(q>1.)discard;float e=a*(1.-smoothstep(.55,1.,q));o=vec4(c*e,e);}';
    var pr = g.createProgram(); [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]].forEach(function (s) { var sh = g.createShader(s[0]); g.shaderSource(sh, s[1]); g.compileShader(sh); if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(sh)); g.attachShader(pr, sh); });
    g.linkProgram(pr); if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(pr)); g.useProgram(pr);
    var buf = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, buf); g.bufferData(g.ARRAY_BUFFER, packed(o), g.STATIC_DRAW);
    var loc = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, 3, g.FLOAT, false, 0, 0);
    var pal = []; for (var i = 0; i < 8; i++) pal.push.apply(pal, hex((o.palette || [])[i % Math.max(1, (o.palette || []).length)]));
    g.uniform3fv(g.getUniformLocation(pr, 'pal'), pal); g.uniform1f(g.getUniformLocation(pr, 'r'), (o.r || 3) * 2 * dpr); g.uniform1f(g.getUniformLocation(pr, 'a'), o.alpha || 0.7);
    g.viewport(0, 0, W, H); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
    g.drawArrays(g.POINTS, 0, o.x.length); g.finish();
    return { gl: g };
  }
  /* WebGPU draws into its own texture, which is copied back into the canvas as pixels (a WebGPU canvas is blank once
     its frame is presented, so a picture of it must be read back). The answer comes later: out.ready. */
  function drawGPU(cv, o, W, H, dpr) {
    var dev = E.device; if (!dev) return null;
    o.cssW = W / dpr; o.cssH = H / dpr;
    var fmt = 'rgba8unorm', tex = dev.createTexture({ size: [W, H], format: fmt, usage: 16 | 1 });   /* RENDER_ATTACHMENT | COPY_SRC */
    var code = 'struct U{pal:array<vec4f,8>,r:vec2f,a:f32,_p:f32};@group(0)@binding(0)var<uniform> u:U;' +
      'struct O{@builtin(position)p:vec4f,@location(0)q:vec2f,@location(1)c:vec3f};' +
      '@vertex fn vs(@builtin(vertex_index)v:u32,@location(0)d:vec3f)->O{var k=array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),vec2f(-1,1),vec2f(1,-1),vec2f(1,1));var o:O;let q=k[v];o.p=vec4f(d.xy+q*u.r,0,1);o.q=q;o.c=u.pal[u32(d.z)%8u].rgb;return o;}' +
      '@fragment fn fs(i:O)->@location(0)vec4f{let q=dot(i.q,i.q);if(q>1.){discard;}let e=u.a*(1.-smoothstep(.55,1.,q));return vec4f(i.c*e,e);}';
    var mod = dev.createShaderModule({ code: code }), data = packed(o);
    var vb = dev.createBuffer({ size: Math.max(16, data.byteLength), usage: 32 | 8 }); dev.queue.writeBuffer(vb, 0, data);   /* VERTEX | COPY_DST */
    var U = new Float32Array(36); for (var i = 0; i < 8; i++) { var c = hex((o.palette || [])[i % Math.max(1, (o.palette || []).length)]); U.set([c[0], c[1], c[2], 1], i * 4); }
    U[32] = (o.r || 3) * 2 / W * dpr; U[33] = (o.r || 3) * 2 / H * dpr; U[34] = o.alpha || 0.7;
    var ub = dev.createBuffer({ size: U.byteLength, usage: 64 | 8 }); dev.queue.writeBuffer(ub, 0, U);   /* UNIFORM | COPY_DST */
    var blend = { color: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' }, alpha: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' } };
    var pipe = dev.createRenderPipeline({ layout: 'auto', vertex: { module: mod, entryPoint: 'vs', buffers: [{ arrayStride: 12, stepMode: 'instance', attributes: [{ shaderLocation: 0, offset: 0, format: 'float32x3' }] }] },
      fragment: { module: mod, entryPoint: 'fs', targets: [{ format: fmt, blend: blend }] }, primitive: { topology: 'triangle-list' } });
    var bg = dev.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: ub } }] });
    var row = Math.ceil(W * 4 / 256) * 256, rb = dev.createBuffer({ size: row * H, usage: 1 | 8 });   /* MAP_READ | COPY_DST */
    var enc = dev.createCommandEncoder(), pass = enc.beginRenderPass({ colorAttachments: [{ view: tex.createView(), loadOp: 'clear', storeOp: 'store', clearValue: { r: 0, g: 0, b: 0, a: 0 } }] });
    pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.setVertexBuffer(0, vb); pass.draw(6, o.x.length); pass.end();
    enc.copyTextureToBuffer({ texture: tex }, { buffer: rb, bytesPerRow: row }, [W, H]); dev.queue.submit([enc.finish()]);
    var ready = rb.mapAsync(1).then(function () {   /* MapMode.READ; premultiplied in, straight alpha out */
      var src = new Uint8Array(rb.getMappedRange()), g = cv.getContext('2d'), img = g.createImageData(W, H), d = img.data;
      for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) { var s = y * row + x * 4, t = (y * W + x) * 4, al = src[s + 3]; if (!al) continue; d[t] = Math.min(255, src[s] * 255 / al); d[t + 1] = Math.min(255, src[s + 1] * 255 / al); d[t + 2] = Math.min(255, src[s + 2] * 255 / al); d[t + 3] = al; }
      g.putImageData(img, 0, 0); rb.unmap(); [tex, vb, ub, rb].forEach(function (x) { x.destroy(); }); return cv;
    });
    return { gpu: true, ready: ready };
  }
  function drawDensity(cv, o, W, H) {
    var g = cv.getContext('2d'), n = o.x.length;
    if (n <= 20000) {   /* few enough to draw as soft dots */
      g.clearRect(0, 0, W, H); g.globalAlpha = o.alpha || 0.7; var dpr = root.devicePixelRatio || 1, r = (o.r || 3) * dpr;
      for (var i = 0; i < n; i++) { g.fillStyle = (o.palette || ['#4477aa'])[(o.color ? o.color[i] : 0) % Math.max(1, (o.palette || []).length)]; g.beginPath(); g.arc(sx(o, o.x[i], W), sy(o, o.y[i], H), r, 0, 6.283); g.fill(); }
      g.globalAlpha = 1; return { canvas: true };
    }
    var cells = new Uint32Array(W * H), X = E.mods && (E.mods.wasm_simd || E.mods.wasm), pad = (o.pad || 0) * (root.devicePixelRatio || 1);
    var x0 = o.x0 - pad / ((W - 2 * pad) || 1) * (o.x1 - o.x0), x1 = o.x1 + pad / ((W - 2 * pad) || 1) * (o.x1 - o.x0), y0 = o.y0 - pad / ((H - 2 * pad) || 1) * (o.y1 - o.y0), y1 = o.y1 + pad / ((H - 2 * pad) || 1) * (o.y1 - o.y0);
    if (X) {
      var top = X.alloc(0), xp = X.alloc(n * 8), yp = X.alloc(n * 8), cp = X.alloc(W * H * 4);
      if (xp && yp && cp) {
        new Float64Array(X.memory.buffer, xp, n).set(o.x); new Float64Array(X.memory.buffer, yp, n).set(o.y);
        X.bin2d(n, xp, yp, 0, x0, x1, y0, y1, W, H, cp, 0); cells.set(new Uint32Array(X.memory.buffer, cp, W * H));
      }
      rewind(X, top);
    } else for (var j = 0; j < n; j++) { var cx = Math.floor((o.x[j] - x0) / ((x1 - x0) || 1) * W), cy = Math.floor((y1 - o.y[j]) / ((y1 - y0) || 1) * H); if (cx === W) cx--; if (cy === H) cy--; if (cx >= 0 && cy >= 0 && cx < W && cy < H) cells[cy * W + cx]++; }
    var max = 1; for (var k = 0; k < cells.length; k++) if (cells[k] > max) max = cells[k];
    var img = g.createImageData(W, H), c = hex((o.palette || ['#4477aa'])[0]), lm = Math.log(1 + max);
    for (k = 0; k < cells.length; k++) { if (!cells[k]) continue; var a = 0.25 + 0.75 * Math.log(1 + cells[k]) / lm; img.data[k * 4] = c[0] * 255; img.data[k * 4 + 1] = c[1] * 255; img.data[k * 4 + 2] = c[2] * 255; img.data[k * 4 + 3] = a * 255; }
    g.putImageData(img, 0, 0); return { canvas: true, max: max };
  }

  /* ---------------------------------------------------------------- bit planes */
  E.planes = {
    and: function (a, b) { return op('plane_and', a, b, function (x, y) { return x & y; }); },
    andNot: function (a, b) { return op('plane_andnot', a, b, function (x, y) { return x & ~y; }); },
    or: function (a, b) { return op('plane_or', a, b, function (x, y) { return x | y; }); },
    count: function (a) { var X = wasmFor('planes'); if (X) { var top = X.alloc(0), p = X.alloc(a.byteLength); new Uint32Array(X.memory.buffer, p, a.length).set(a); var c = X.popcount(a.length, p); rewind(X, top); return c; } var s = 0; for (var i = 0; i < a.length; i++) { var v = a[i] - ((a[i] >>> 1) & 0x55555555); v = (v & 0x33333333) + ((v >>> 2) & 0x33333333); s += (((v + (v >>> 4)) & 0xF0F0F0F) * 0x1010101) >>> 24; } return s; }
  };
  function wasmFor(job) { var r = E.choose(job, 1e9); return r && E.mods && E.mods[r.engine]; }
  function op(fn, a, b, js) {
    var X = wasmFor('planes'), n = a.length, out = new Uint32Array(n);
    if (X) { var top = X.alloc(0), pa = X.alloc(n * 4), pb = X.alloc(n * 4), po = X.alloc(n * 4); new Uint32Array(X.memory.buffer, pa, n).set(a); new Uint32Array(X.memory.buffer, pb, n).set(b); X[fn](n, pa, pb, po); out.set(new Uint32Array(X.memory.buffer, po, n)); rewind(X, top); return out; }
    for (var i = 0; i < n; i++) out[i] = js(a[i], b[i]) >>> 0; return out;
  }

  /* ---------------------------------------------------------------- what the panel shows */
  E.summary = function () {
    return ['tally', 'draw', 'planes'].map(function (job) {
      var big = job === 'draw' ? 1e6 : 1e6, r = E.choose(job, big);
      return { job: job, engine: r.engine, label: r.label, why: E.why_pick(job, big), options: E.engines(job).map(function (x) { return { engine: x.engine, label: x.label, what: x.what, source: x.source, ok: usable(x), why: E.held[job + ':' + x.engine] || (needsMet(x) ? '' : 'needs ' + x.needs.split('|').filter(function (c) { return !E.caps[c]; }).join(', ')), picked: E.picks[job] === x.engine }; }) };
    });
  };
  E.maxRows = function () { return +(E.tier && E.tier.max_rows) || 100000; };
  E.maxDots = function () { return +(E.tier && E.tier.max_dots) || 100000; };
  E.IX = IX;

  root.DERPY_ENGINES = E;
  if (root.document) E.detect();   /* a page finds out at once; node tests call detect() themselves */
  if (typeof module === 'object' && module.exports) module.exports = E;
})(typeof window !== 'undefined' ? window : globalThis);

// One WebGL context for the whole dashboard. Only light is copied to the chart.
// SVG owns the ink, accessibility, hover targets and all data coordinates.
(function (root) {
  'use strict';
  const E = root.DERPY_ENGINES;
  if (!E || !root.document || !root.matchMedia) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const contrast = matchMedia('(forced-colors: active), (prefers-contrast: more)');
  const pending = new WeakMap();
  const selector = [
    'rect.grow.mk', 'path.draw', '.v-area path.fade.mk', 'circle.pop.mk',
    '.flowband', '.v-sankey rect.mk', 'rect.dv-bar', 'line.dv-seg',
    'path.dv-area', 'circle.dv-pt:not(.dv-pt-h)'
  ].join(',');
  let gpu;
  function clear() {
    document.querySelectorAll('foreignObject.mark-light').forEach(n => n.remove());
  }
  contrast.addEventListener?.('change', clear);
  reduced.addEventListener?.('change', clear);
  const still = svg => reduced.matches || svg.closest('[data-calm]:not([data-calm="0"]),.still');
  function stop(mask) {
    mask.getAnimations?.().forEach(a => a.cancel());
    mask.style.maskImage = mask.style.maskSize = '';
  }
  function observeCalm() {
    new MutationObserver(() => {
      if (still(document.body)) document.querySelectorAll('.mark-light canvas').forEach(stop);
    }).observe(document.body,{attributes:true,attributeFilter:['data-calm']});
  }
  if (document.body) observeCalm();
  else document.addEventListener('DOMContentLoaded',observeCalm,{once:true});

  // After inspection, bring the light back without moving any data.
  function restore(event) {
    const svg = event.target.closest?.(selector)?.ownerSVGElement;
    if (!svg || still(svg)) return;
    const mask = svg.querySelector('.mark-light canvas');
    if (!mask?.animate) return;
    const row = E.rows.effects.find(r => r.take === mask.parentNode.dataset.take);
    if (!+row?.return_ms) return;
    stop(mask);
    mask.animate([{opacity:0},{opacity:1},{opacity:+row.dip},{opacity:1}],
      {duration:+row.return_ms,easing:'ease-out'});
  }
  document.addEventListener('pointerout',restore);
  document.addEventListener('focusout',restore);
  function setup() {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2', {antialias:false, premultipliedAlpha:false});
    if (!gl) return null;
    canvas.addEventListener('webglcontextlost', () => { gpu = null; clear(); });
    const program = gl.createProgram();
    function attach(type, src) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    attach(gl.VERTEX_SHADER, `#version 300 es
      void main(){
        vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
        gl_Position = vec4(2.*p-1.,0.,1.);
      }`);
    attach(gl.FRAGMENT_SHADER, `#version 300 es
      precision highp float;
      uniform sampler2D ink;
      uniform vec4 light;
      uniform vec3 tint;
      uniform float radius, contour;
      out vec4 color;
      void main(){
        vec2 px = 1./vec2(textureSize(ink,0));
        vec2 uv = gl_FragCoord.xy*px;
        uv.y = 1.-uv.y;
        vec4 mask = texture(ink,uv);
        float a = mask.a;
        float upper = texture(ink,uv-px*1.5).a;
        float lower = texture(ink,uv+px*1.5).a;
        float level = log2(radius);
        vec2 d = px*radius*.45;
        float mist = .25*(textureLod(ink,uv+d,level).a + textureLod(ink,uv-d,level).a
          + textureLod(ink,uv+vec2(d.x,-d.y),level).a + textureLod(ink,uv+vec2(-d.x,d.y),level).a);
        float band = contour*a*(1.-smoothstep(.0,.16,abs(mist-.76)));
        float shine = a*((1.-upper)*light.x + mask.r*light.w);
        float shade = a*(1.-lower)*light.y;
        float halo = (1.-a)*mist*light.z;
        float alpha = shine+shade+halo+band;
        color = vec4((vec3(shine)+tint*(halo+band))/max(.001,alpha),min(alpha,.58));
      }`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const u = name => gl.getUniformLocation(program, name);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    for (const axis of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
      gl.texParameteri(gl.TEXTURE_2D, axis, gl.CLAMP_TO_EDGE);
    return (mask, row) => {
      const w = mask.width, h = mask.height;
      if (canvas.width !== w) canvas.width = w;
      if (canvas.height !== h) canvas.height = h;
      gl.viewport(0,0,w,h);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,mask);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.uniform4f(u('light'), +row.rim,+row.shadow,+row.glow,+row.specular);
      gl.uniform1f(u('radius'), +row.radius);
      gl.uniform1f(u('contour'), +row.contour);
      gl.uniform3fv(u('tint'), row.tint.slice(1).match(/../g).map(v => parseInt(v,16)/255));
      gl.drawArrays(gl.TRIANGLES,0,3);
      if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('WebGL draw failed');
      const ctx = mask.getContext('2d');
      ctx.resetTransform();
      ctx.globalCompositeOperation = 'copy';
      ctx.drawImage(canvas,0,0);
    };
  }

  // Black carries coverage. Red records the specular spot on each bubble.
  function paint(svg, nodes, row) {
    const box = svg.viewBox.baseVal;
    const mask = document.createElement('canvas');
    const w = Math.ceil(box.width), h = Math.ceil(box.height);
    if (!w || !h || w*h > +row.pixels || Math.max(w,h)>4096) return;
    mask.width = w; mask.height = h;
    const c = mask.getContext('2d');
    const inverse = svg.getScreenCTM().inverse();
    for (const n of nodes) {
      if (n.hasAttribute('stroke-dasharray') || n.matches('[fill="#fff"],[fill="none"]:is(rect,circle)')) continue;
      const s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility !== 'visible' || +s.opacity < .5) continue;
      c.setTransform(inverse.multiply(n.getScreenCTM()));
      c.fillStyle = 'black';
      const num = name => +n.getAttribute(name);
      if (n.localName === 'circle') {
        const x=num('cx'), y=num('cy'), r=num('r');
        if (!r) continue;
        const spot = c.createRadialGradient(x-r*.3,y-r*.35,0,x-r*.3,y-r*.35,r*.85);
        spot.addColorStop(0,'red'); spot.addColorStop(1,'black');
        c.fillStyle = spot;
        c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fill();
      } else if (n.localName === 'rect') {
        c.fillRect(num('x'),num('y'),num('width'),num('height'));
      } else {
        const path = new Path2D(n.localName === 'line'
          ? 'M'+num('x1')+' '+num('y1')+'L'+num('x2')+' '+num('y2') : n.getAttribute('d'));
        if (n.localName === 'path' && s.fill !== 'none') c.fill(path);
        else { c.lineWidth = parseFloat(s.strokeWidth); c.stroke(path); }
      }
    }
    if (gpu === undefined) gpu = setup();
    if (!gpu) return;
    gpu(mask,row);
    // Punch out text after shading so the blur cannot bleed back into labels.
    const pad = +row.label_pad;
    for (const text of svg.querySelectorAll('text')) {
      const b = text.getBBox();
      c.setTransform(inverse.multiply(text.getScreenCTM()));
      c.clearRect(b.x-pad,b.y-pad,b.width+2*pad,b.height+2*pad);
    }
    const layer = document.createElementNS(svg.namespaceURI,'foreignObject');
    layer.setAttribute('class','mark-light');
    layer.setAttribute('aria-hidden','true');
    layer.setAttribute('width',w); layer.setAttribute('height',h);
    layer.dataset.take = row.take;
    layer.style.pointerEvents = mask.style.pointerEvents = 'none';
    mask.style.display = 'block';
    layer.append(mask);
    svg.append(layer);
    if (+row.trail_ms && !still(svg) && mask.animate) {
      mask.style.maskImage = 'linear-gradient(105deg,#0009 25%,black 46%,#0002 49%,#0009 52%)';
      mask.style.maskSize = '300% 100%';
      mask.animate([{maskPosition:'100% 0'},{maskPosition:'0% 0'}],{duration:+row.trail_ms,iterations:1});
    }
  }
  E.lightMarks = function (svg, look, take) {
    if (!svg || !svg.querySelectorAll || !root.requestAnimationFrame) return;
    svg.querySelectorAll('.mark-light').forEach(n => n.remove());
    const ticket = {};
    pending.set(svg,ticket);
    const current = () => pending.get(svg) === ticket && svg.isConnected && !contrast.matches;
    requestAnimationFrame(async () => {
      try {
        if (!current() || svg.querySelector('.dv-bigdots') || E.picks.draw === 'svg') return;
        const theme = look || svg.closest('[data-look]')?.dataset.look || 'desk';
        const choice = take || svg.closest('[data-mark-light]')?.dataset.markLight;
        const row = E.rows.effects?.find(r => r.look === theme && (choice ? r.take === choice : r.default === '1'));
        if (!row) return;
        const nodes = [...svg.querySelectorAll(selector)];
        if (!nodes.length || nodes.length > +row.limit) return;
        // Wait for the actual entry transforms, including staggered bars.
        const entry = (svg.getAnimations?.({subtree:true}) || []).filter(a =>
          a.effect.getComputedTiming().endTime < Infinity && a.playState === 'running');
        if (entry.length) await Promise.all(entry.map(a => a.finished));
        if (current() && nodes[0].isConnected) paint(svg,nodes,row);
      } catch (err) {
        if (current()) {
          svg.querySelectorAll('.mark-light').forEach(n => n.remove());
          E.markLightError = err.message;
        }
      }
    });
  };
})(typeof window !== 'undefined' ? window : globalThis);
