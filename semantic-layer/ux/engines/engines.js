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
  var E = { caps: {}, tier: null, log: [], held: {}, picks: {}, race: null, ready: null, rows: ROWS, card: { mode: '', row: null, aside: {} } };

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
    load(); loadCard(opts);
    (ROWS.caps || []).forEach(function (c) { var f = PROBES[c.probe]; E.caps[c.id] = f ? f() : false; });
    if (opts.deny) opts.deny.forEach(function (id) { E.caps[id] = false; E.why[id] = 'turned off for this page'; });   /* tests and hosts that know better */
    E.tier = pickTier();
    E.ready = Promise.all([wasmUp(), gpuUp(opts)]).then(function () { E.tier = pickTier(); emit('ready'); return E; });
    return E;
  };
  function gpuUp(opts) {
    if (!E.caps.webgpu || (opts.deny || []).indexOf('webgpu') >= 0) { E.caps.webgpu = false; return Promise.resolve(); }
    var pp = E.card.row && E.card.row.power_preference;
    return root.navigator.gpu.requestAdapter(pp ? { powerPreference: pp } : undefined).then(function (a) {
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
  function needsMet(r) { return !r.needs || r.needs.split('|').every(function (c) { return !!E.caps[c] && !E.card.aside[c]; }); }
  /* what an engine lacks here, in words: a missing capability, or one set aside because another program has the card */
  function lacks(r) { return 'needs ' + r.needs.split('|').filter(function (c) { return !E.caps[c] || E.card.aside[c]; }).map(function (c) { return E.card.aside[c] && E.caps[c] ? c + ' (set aside: ' + E.card.row.label + ')' : c; }).join(', '); }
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
    var skipped = all.filter(function (x) { return x.rank < r.rank; }).map(function (x) { return x.label + ' (' + (E.held[job + ':' + x.engine] || (needsMet(x) ? 'not loaded' : lacks(x))) + ')'; });
    return skipped.length ? 'best available; skipped ' + skipped.join('; ') : 'the best engine, and this device has what it needs';
  };
  E.pick = function (job, engine) { if (engine) E.picks[job] = engine; else delete E.picks[job]; save(); emit('pick'); };
  /* ---------------------------------------------------------------- sharing the video card (modules/gpu-share)
     rows/share.csv says, per mode, which GPU capabilities Studio sets aside, which GPU the browser is asked for and
     whether marks get GPU light. modules/gpu-share/gpushare.py picks the mode from the machine (?card=MODE), or the
     person picks it in the panel. Answers never change: the CPU engines are checked against the row engine as always. */
  function cardRowFor(mode) { return (ROWS.share || []).filter(function (r) { return r.mode === mode; })[0] || null; }
  function loadCard(opts) {
    var explicit = opts && opts.card, fromUrl = null, saved = null;
    try { if (!explicit && root.location && root.location.search) fromUrl = new URLSearchParams(root.location.search).get('card'); } catch (e) { /* node */ }
    try { saved = root.localStorage.getItem(pol('card_key', 'derpy.card')); } catch (e) { /* private mode or node */ }
    var m = explicit || fromUrl;
    if (m) {
      if (cardRowFor(m)) { E.share(m, { quiet: true }); return; }
      record('card', 'share', 0, 0, false, 'ignored unknown card mode: ' + m);
    }
    if (saved && cardRowFor(saved)) E.share(saved, { quiet: true });
  }
  E.share = function (mode, o) {
    o = o || {}; var r = cardRowFor(mode);
    E.card = { mode: r ? r.mode : '', row: r, aside: {} };
    if (r) (r.set_aside || '').split('|').filter(Boolean).forEach(function (c) { E.card.aside[c] = true; });
    if (E.card.aside.webgl2 || (r && r.gpu_light === 'off')) {
      FX_LIVE.slice().forEach(function (svg) { if (E.marks && E.marks.detach) E.marks.detach(svg); if (svg && svg.dataset) svg.dataset.gpuMarks = 'fallback'; });
    }
    try { if (r) root.localStorage.setItem(pol('card_key', 'derpy.card'), r.mode); else root.localStorage.removeItem(pol('card_key', 'derpy.card')); } catch (e) { /* ignore */ }
    if (!o.quiet) emit('card');
    return E.card;
  };
  E.shareModes = function () { return (ROWS.share || []).slice(); };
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
  /* ---------------------------------------------------------------- GPU effects: row-driven from rows/effects.csv */
  E.isCalm = function () {
    try {
      var d = root.document;
      if (d && d.body && d.body.dataset && d.body.dataset.calm === '1') return true;
      if (root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
    } catch (e) { /* node */ }
    return !!E.caps.reduce_motion;
  };
  E.look = function () {
    try { var d = root.document; if (d && d.body && d.body.dataset && d.body.dataset.look) return d.body.dataset.look; } catch (e) { /* node */ }
    return 'desk';
  };
  /* One spring step, cut into 4 ms pieces: a slow (software) frame then feels the same as a fast one, and a
     stiff, well-damped spring cannot lose its whole kick in a single 50 ms step. Same maths as build.py settle_ms. */
  function springStep(o, xk, vk, target, k, c, dt, lo, hi) {
    var n = Math.max(1, Math.ceil(dt / 0.004)), h = dt / n, x = o[xk], v = o[vk];
    for (var i = 0; i < n; i++) { v += (-k * (x - target) - c * v) * h; x += v * h; }
    o[xk] = Math.max(lo, Math.min(hi, x)); o[vk] = v;
  }
  E.springStep = springStep; /* exposed so a test can hold the 4 ms pieces to account */
  var FX_NUMS = ['bloom', 'depth', 'bevel', 'glass_alpha', 'pulse_hz', 'pulse_amp', 'trail_speed', 'trail_len', 'hover_swell', 'rebound_stiff', 'rebound_damp', 'press_dip', 'rebound_kick', 'wake_decay', 'cursor_sheen', 'focus_ring', 'series_sympathy', 'neighbor_kick', 'align_guide', 'pulse_stagger'];
  E.effect = function (look, mark) {
    var lk = look || E.look(), mk = mark || 'bar', list = ROWS.effects || [];
    var row = list.filter(function (r) { return r.look === lk && r.mark === mk; })[0] ||
      list.filter(function (r) { return r.look === 'desk' && r.mark === mk; })[0] || list[0];
    var out = row ? Object.assign({}, row) : { look: lk, mark: mk, treatment: 'plain', bloom: 0, depth: 0, bevel: 0, glass_alpha: 0, pulse_hz: 0, pulse_amp: 0, trail_speed: 0, trail_len: 0, hover_swell: 1, rebound_stiff: 200, rebound_damp: 22, calm_mode: 'off', press_dip: 0.96, rebound_kick: 3, wake_decay: 5, cursor_sheen: 0.3, focus_ring: 0.6, series_sympathy: 0.18, neighbor_kick: 0.15, align_guide: 0.18, pulse_stagger: 0 };
    FX_NUMS.forEach(function (k) { out[k] = +out[k] || 0; });
    if (out.hover_swell < 1) out.hover_swell = 1;
    /* People who ask for less transparency get solid light: no see-through glaze (guard G12) */
    try { if (root.matchMedia && root.matchMedia('(prefers-reduced-transparency: reduce)').matches) out.glass_alpha = 0; } catch (e) { /* node */ }
    if (out.press_dip < 0.85 || out.press_dip > 1) out.press_dip = 0.96;
    return out;
  };
  function parseColor(str) {
    if (!str || str === 'none' || str === 'transparent') return null;
    if (str.charAt(0) === '#') {
      var h = str.slice(1);
      if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
      if (/^[0-9a-f]{6}$/i.test(h)) return hex(h);
    }
    var m = /rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)/i.exec(str);
    if (m) return [+m[1] / 255, +m[2] / 255, +m[3] / 255];
    return null;
  }

  function drawGL(cv, o, W, H, dpr) {
    var g = cv.getContext('webgl2', { premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true }); if (!g) return null;
    o.cssW = W / dpr; o.cssH = H / dpr;
    var fx = E.effect(o.look || E.look(), 'bigdots'), calm = o.calm != null ? !!o.calm : E.isCalm();
    var bloom = calm && fx.calm_mode === 'off' ? 0 : fx.bloom, bevel = calm && fx.calm_mode === 'off' ? 0 : fx.bevel;
    var vs = '#version 300 es\nin vec3 p;uniform float r;uniform vec3 pal[8];out vec3 c;void main(){gl_Position=vec4(p.xy,0.,1.);gl_PointSize=r;c=pal[int(p.z)%8];}',
      fs = '#version 300 es\nprecision mediump float;in vec3 c;uniform float a;uniform float u_bl;uniform float u_bv;out vec4 o;void main(){vec2 d=gl_PointCoord*2.-1.;float q=dot(d,d);if(q>1.)discard;float core=1.-smoothstep(.45,1.,q);float halo=exp(-q*2.6)*u_bl*.45;float spec=exp(-dot(d+vec2(.28,.28),d+vec2(.28,.28))*8.)*u_bv*.55;float e=min(1.,a*core+halo*a);vec3 col=min(vec3(1.),c+vec3(spec+halo*.35));o=vec4(col*e,e);}';
    var pr = g.createProgram(); [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]].forEach(function (s) { var sh = g.createShader(s[0]); g.shaderSource(sh, s[1]); g.compileShader(sh); if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(sh)); g.attachShader(pr, sh); });
    g.linkProgram(pr); if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(pr)); g.useProgram(pr);
    var buf = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, buf); g.bufferData(g.ARRAY_BUFFER, packed(o), g.STATIC_DRAW);
    var loc = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, 3, g.FLOAT, false, 0, 0);
    var pal = []; for (var i = 0; i < 8; i++) pal.push.apply(pal, hex((o.palette || [])[i % Math.max(1, (o.palette || []).length)]));
    g.uniform3fv(g.getUniformLocation(pr, 'pal'), pal); g.uniform1f(g.getUniformLocation(pr, 'r'), (o.r || 3) * 2 * dpr); g.uniform1f(g.getUniformLocation(pr, 'a'), o.alpha || 0.7);
    g.uniform1f(g.getUniformLocation(pr, 'u_bl'), bloom); g.uniform1f(g.getUniformLocation(pr, 'u_bv'), bevel);
    g.viewport(0, 0, W, H); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
    g.drawArrays(g.POINTS, 0, o.x.length); g.finish();
    return { gl: g, treatment: fx.treatment };
  }
  /* WebGPU draws into its own texture, which is copied back into the canvas as pixels (a WebGPU canvas is blank once
     its frame is presented, so a picture of it must be read back). The answer comes later: out.ready. */
  function drawGPU(cv, o, W, H, dpr) {
    var dev = E.device; if (!dev) return null;
    o.cssW = W / dpr; o.cssH = H / dpr;
    var fx = E.effect(o.look || E.look(), 'bigdots'), calm = o.calm != null ? !!o.calm : E.isCalm();
    var bloom = calm && fx.calm_mode === 'off' ? 0 : fx.bloom, bevel = calm && fx.calm_mode === 'off' ? 0 : fx.bevel;
    var fmt = 'rgba8unorm', tex = dev.createTexture({ size: [W, H], format: fmt, usage: 16 | 1 });   /* RENDER_ATTACHMENT | COPY_SRC */
    var code = 'struct U{pal:array<vec4f,8>,r:vec2f,a:f32,bl:f32,bv:f32,_p1:f32,_p2:f32,_p3:f32};@group(0)@binding(0)var<uniform> u:U;' +
      'struct O{@builtin(position)p:vec4f,@location(0)q:vec2f,@location(1)c:vec3f};' +
      '@vertex fn vs(@builtin(vertex_index)v:u32,@location(0)d:vec3f)->O{var k=array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),vec2f(-1,1),vec2f(1,-1),vec2f(1,1));var o:O;let q=k[v];o.p=vec4f(d.xy+q*u.r,0,1);o.q=q;o.c=u.pal[u32(d.z)%8u].rgb;return o;}' +
      '@fragment fn fs(i:O)->@location(0)vec4f{let q=dot(i.q,i.q);if(q>1.){discard;}let core=1.-smoothstep(.45,1.,q);let halo=exp(-q*2.6)*u.bl*.45;let sp=i.q+vec2f(.28,-.28);let spec=exp(-dot(sp,sp)*8.)*u.bv*.55;let e=min(1.,u.a*core+halo*u.a);let col=min(vec3f(1.),i.c+vec3f(spec+halo*.35));return vec4f(col*e,e);}';
    var mod = dev.createShaderModule({ code: code }), data = packed(o);
    var vb = dev.createBuffer({ size: Math.max(16, data.byteLength), usage: 32 | 8 }); dev.queue.writeBuffer(vb, 0, data);   /* VERTEX | COPY_DST */
    var U = new Float32Array(40); for (var i = 0; i < 8; i++) { var c = hex((o.palette || [])[i % Math.max(1, (o.palette || []).length)]); U.set([c[0], c[1], c[2], 1], i * 4); }
    U[32] = (o.r || 3) * 2 / W * dpr; U[33] = (o.r || 3) * 2 / H * dpr; U[34] = o.alpha || 0.7; U[35] = bloom; U[36] = bevel;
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
    return { gpu: true, ready: ready, treatment: fx.treatment };
  }

  /* ---------------------------------------------------------------- GPU MarkFX layer for ordinary marks (bars, lines, areas, bubbles, flows) */
  /* Renders soft glows, elevation depth, top bevels, translucent layers, travelling trails, hover spring swell and click
     rebounds from rows/effects.csv in one WebGL 2 canvas aligned to the SVG. SVG marks stay intact on top/clickable.
     If WebGL 2 is absent or fails, cleans up silently and falls back to the plain SVG picture. */
  var MARKS_VS = '#version 300 es\n' +
    'in vec2 a_pos;\n' +
    'uniform vec2 u_res;\n' +
    'uniform vec4 u_box;\n' +
    'out vec2 v_px;\n' +
    'void main(){vec2 p=u_box.xy+a_pos*u_box.zw;v_px=p;vec2 clip=vec2(p.x/u_res.x*2.-1.,1.-p.y/u_res.y*2.);gl_Position=vec4(clip,0.,1.);}';
  var MARKS_FS = '#version 300 es\n' +
    'precision highp float;\n' +
    'in vec2 v_px;\n' +
    'uniform int u_kind;\n' +        /* 0=bar, 1=seg(line/flow), 2=bubble, 3=area, 4=ripple, 5=focus frame, 6=alignment sightline */
    'uniform int u_arcade;\n' +
    'uniform vec4 u_geo;\n' +
    'uniform vec4 u_extra;\n' +
    'uniform vec3 u_col;\n' +
    'uniform vec4 u_fx;\n' +         /* (bloom, depth, bevel, glass_alpha) */
    'uniform vec4 u_anim;\n' +       /* (time, pulse_hz, pulse_amp, trail_speed) */
    'uniform vec4 u_inter;\n' +      /* (trail_len, swell, foc, rprog) */
    'uniform vec4 u_inter2;\n' +     /* (press, wake, sympathy, phaseOffset) */
    'uniform vec4 u_cursor;\n' +     /* (cursorX, cursorY, cursorSheen, cursorU) */
    'uniform vec4 u_impulse;\n' +    /* (impU0, impDist, impAmp, pressDip) */
    'out vec4 o;\n' +
    'float sdBox(vec2 p, vec2 b, float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}\n' +
    'vec2 sdSeg(vec2 p, vec2 a, vec2 b){vec2 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/max(1e-4,dot(ba,ba)),0.,1.);return vec2(length(pa-ba*h),h);}\n' +
    'void main(){\n' +
    '  float bloom=u_fx.x, depth=u_fx.y, bevel=u_fx.z, glass=u_fx.w;\n' +
    '  float t=u_anim.x, phz=u_anim.y, pamp=u_anim.z, tspd=u_anim.w;\n' +
    '  float tlen=max(.04,u_inter.x), swell=u_inter.y, foc=u_inter.z, rprog=u_inter.w;\n' +
    '  float press=clamp(u_inter2.x,0.,1.), wake=clamp(u_inter2.y,0.,1.), symp=clamp(u_inter2.z,0.,.6), phOff=u_inter2.w;\n' +
    '  float cSheen=clamp(u_cursor.z,0.,1.), cU=u_cursor.w;\n' +
    '  float impU0=u_impulse.x, impDist=u_impulse.y, impAmp=clamp(u_impulse.z,0.,1.), pressDip=max(.85,u_impulse.w);\n' +
    '  float pulse=1.+sin(t*6.28318*phz+phOff)*pamp;\n' +
    '  float energy=max(max(0.,foc), wake*.65);\n' +
    '  float scaleEff=clamp(mix(1.,swell,clamp(foc,-.25,1.45))*mix(1.,pressDip,press),.85,1.25);\n' +
    '  vec3 outC=vec3(0.); float outA=0.;\n' +
    '  if(u_kind==0){\n' +
    '    vec2 cen=u_geo.xy+u_geo.zw*.5; vec2 halfS=vec2(u_geo.z*.5*scaleEff, u_geo.w*.5);\n' +   /* a bar's length is its value: swell and dip act across it only */
    '    float d=sdBox(v_px-cen, halfS, min(u_extra.x+1.5, min(halfS.x,halfS.y)));\n' +
    '    float dEff=depth*(1.-press*.55)*(1.+energy*.35);\n' +
    '    if(u_arcade==0 && dEff>0. && d>0.){\n' +
    '      float ds=sdBox(v_px-(cen+vec2(dEff*.45,dEff*.65)), halfS, 2.);\n' +
    '      float sh=exp(-max(ds,0.)/max(1.5,dEff*.65))*smoothstep(dEff*3.6,0.,max(ds,0.))*.20*(1.+energy*.45-press*.25);\n' +
    '      outC=vec3(.07,.10,.16)*sh; outA=sh;\n' +
    '    }\n' +
    '    float outerF=energy+symp*.75+press*.35;\n' +
    '    if(d>0. && (bloom>0. || outerF>0.01)){\n' +
    '      float spread=max(3., (bloom*15.+energy*10.5+symp*6.-press*2.5)*pulse);\n' +
    '      float g=exp(-d/spread)*smoothstep(spread*2.6,0.,d)*(bloom*.38+energy*.34+symp*.26+press*.18)*pulse;\n' +
    '      vec3 gc=u_arcade==1 ? mix(u_col,vec3(1.),.22+press*.18) : u_col;\n' +
    '      outC+=gc*g; outA=max(outA,g);\n' +
    '    }\n' +
    '    if(d<=0.){\n' +
    '      float topN=clamp((v_px.y-(cen.y-halfS.y))/max(1.,halfS.y*2.),0.,1.);\n' +
    '      float rim=smoothstep(-3.5,0.,d)*(bevel*(u_arcade==1?.42:.28)*(1.-topN*.65)+symp*(u_arcade==1?.42:.30)+press*(u_arcade==1?.44:.30));\n' +
    '      float topBar=exp(-max(0.,v_px.y-(cen.y-halfS.y))/2.2)*bevel*(u_arcade==1?.68:.44)*(1.+energy*.28-press*.20);\n' +
    '      float glz=(1.-topN)*glass*(u_arcade==1?.32:.18)*pulse;\n' +
    '      float cGlint=0.;\n' +
    '      if(cSheen>0.005){\n' +
    '        float cRad=max(18.,min(halfS.x,halfS.y)*1.45);\n' +
    '        vec2 cd=v_px-u_cursor.xy;\n' +
    '        cGlint=exp(-dot(cd,cd)/(cRad*cRad))*cSheen*(u_arcade==1?.38:.26);\n' +
    '        cGlint+=exp(-pow((v_px.x-u_cursor.x)/max(14.,halfS.x*.7),2.))*topBar*cSheen*.55;\n' +
    '      }\n' +
    '      float hi=clamp(rim+topBar+glz+energy*.15+wake*.10+cGlint,0.,.78);\n' +
    '      vec3 hc=mix(u_col, vec3(1.), u_arcade==1?.62:.82);\n' +
    '      outC+=hc*hi; outA=max(outA,hi);\n' +
    '    }\n' +
    '  } else if(u_kind==1){\n' +
    '    vec2 ba=u_geo.zw-u_geo.xy; float len=max(1e-4,length(ba)); vec2 dir=ba/len; vec2 pa=v_px-u_geo.xy;\n' +
    '    float proj=dot(pa,dir); float h=clamp(proj/len,0.,1.);\n' +
    '    float isFlow=u_extra.w;\n' +
    '    if(isFlow>0.5 && (proj<-0.5 || proj>len+0.5)) discard;\n' +
    '    float dist=isFlow>0.5 ? abs(pa.x*dir.y-pa.y*dir.x) : length(pa-ba*h);\n' +
    '    float u=mix(u_extra.y,u_extra.z,h);\n' +
    '    float hw=max(1.2, u_extra.x*.5)*scaleEff;\n' +
    '    float edge=max(0., dist-hw);\n' +
    '    float dEff=depth*(1.-press*.5);\n' +
    '    if(u_arcade==0 && dEff>0. && edge>0. && isFlow<0.5){\n' +
    '      vec2 sh2=sdSeg(v_px-vec2(0.,dEff*.85), u_geo.xy, u_geo.zw);\n' +
    '      float sd=exp(-max(0.,sh2.x-hw)/max(1.4,dEff*.7))*.15;\n' +
    '      outC=vec3(.07,.10,.16)*sd; outA=sd;\n' +
    '    }\n' +
    '    float bead=(cU>=0. && cSheen>0.005) ? exp(-pow((u-cU)/(isFlow>0.5?.055:.038),2.))*cSheen*(u_arcade==1?.72:.46) : 0.;\n' +
    '    float dImp=abs(abs(u-impU0)-impDist);\n' +
    '    float impWave=impAmp>0.005 ? exp(-pow(dImp/.055,2.))*impAmp*(u_arcade==1?.82:.52) : 0.;\n' +
    '    float sig=max(bead, impWave);\n' +
    '    float spread=max(2.5, (bloom*(isFlow>0.5?9.:14.)+energy*8.+symp*5.+sig*6.)*pulse);\n' +
    '    float caseMask=isFlow>0.5 ? smoothstep(hw+2.1, hw+3.5, dist) : 1.;\n' +
    '    float glow=exp(-edge/spread)*(bloom*(isFlow>0.5?.20:.44)+energy*.30+symp*.22+press*.18+sig*.32)*pulse*caseMask;\n' +
    '    float core=isFlow>0.5 ? smoothstep(hw+.2, max(0.,hw-1.2), dist) : smoothstep(hw+1.0, max(0.,hw-1.0), dist);\n' +
    '    float phase=fract(u-t*tspd);\n' +
    '    float wave=tspd>0. ? exp(-pow(min(phase,1.-phase)/tlen,2.)) : 0.;\n' +
    '    float edgeRim=isFlow>0.5 ? exp(-abs(dist-hw*.88)/1.8)*(bevel*.36+energy*.24+symp*.18+press*.22) : 0.;\n' +
    '    float sheen=core*(bevel*(isFlow>0.5?.12:.2) + glass*.18 + wave*(u_arcade==1?(isFlow>0.5?.48:.5):(isFlow>0.5?.26:.34)) + energy*.22 + wake*.12 + symp*.16 + press*.20 + sig*.65 + edgeRim);\n' +
    '    float a=clamp(glow+sheen,0.,isFlow>0.5?(.52+sig*.26):(.78+sig*.16));\n' +
    /* Light lifts a line toward white on Arcade's night card, toward deeper ink on Desk's light one: never toward the card (the contrast test) */
    '    vec3 lc=mix(u_col, u_arcade==1 ? vec3(1.) : u_col*.62, clamp(wave*.35+bevel*.1+sig*.45,0.,.65));\n' +
    '    outC+=lc*a; outA=max(outA,a);\n' +
    '  } else if(u_kind==2){\n' +
    '    vec2 cen=u_geo.xy; float r=max(2.5,u_geo.z)*scaleEff;\n' +
    '    float d=length(v_px-cen)-r;\n' +
    '    float dEff=depth*(1.-press*.55)*(1.+energy*.35);\n' +
    '    if(u_arcade==0 && dEff>0. && d>0.){\n' +
    '      float ds=length(v_px-(cen+vec2(dEff*.35,dEff*.6)))-r;\n' +
    '      float sh=exp(-max(ds,0.)/max(1.4,dEff*.55))*smoothstep(dEff*3.6,0.,max(ds,0.))*.22*(1.+energy*.4-press*.25);\n' +
    '      outC=vec3(.07,.10,.16)*sh; outA=sh;\n' +
    '    }\n' +
    '    if(d>0.){\n' +
    '      float maxR=max(10.,(bloom*22.+energy*12.+symp*8.-press*3.)*pulse);\n' +
    '      float halo=exp(-d/(maxR*.38))*smoothstep(maxR,0.,d)*(bloom*.46+energy*.36+symp*.28+press*.22)*pulse;\n' +
    '      float ring=energy>0.02 ? exp(-pow((d-3.5)/1.4,2.))*energy*.65 : 0.;\n' +
    '      float sRing=symp>0.02 ? exp(-pow((d-2.4)/1.2,2.))*symp*.48 : 0.;\n' +
    '      vec3 hc=mix(u_col,vec3(1.),.28+press*.18);\n' +
    '      outC+=hc*(halo+ring+sRing); outA=max(outA,halo+ring+sRing);\n' +
    '    } else {\n' +
    '      vec2 n=(v_px-cen)/r;\n' +
    '      vec2 spBase=vec2(.32,.34);\n' +
    '      if(cSheen>0.005){\n' +
    '        vec2 toCur=clamp((u_cursor.xy-cen)/max(1.,r),-.65,.65);\n' +
    '        spBase=mix(spBase,-toCur*.55,clamp(cSheen*.9,0.,.85));\n' +
    '      }\n' +
    '      float spec=exp(-dot(n+spBase,n+spBase)*5.5)*bevel*(u_arcade==1?.72:.54)*(1.+cSheen*.35);\n' +
    '      float rim=smoothstep(-.32,0.,d/r)*(glass*(u_arcade==1?.42:.24)+symp*.38+press*.44);\n' +
    '      float hi=clamp(spec+rim+energy*.18+wake*.10,0.,.80);\n' +
    '      if(u_arcade==1){ outC+=mix(u_col,vec3(1.),.78)*hi; outA=max(outA,hi); }\n' +
    /* Desk sits on a light card: white light over a whole small lens took it under 3:1 (the contrast test). So Desk
       keeps the highlight a small spot, fading out on small dots. (Deepening the lens with its own colour was tried:
       it tinted overlapping bubbles with their neighbour's hue, which test_gpu_marks refuses.) */
    '      else { float h2=min(hi,.42)*smoothstep(3.,10.,r); outC+=mix(u_col,vec3(1.),.7)*h2; outA=max(outA,h2); }\n' +
    '    }\n' +
    '  } else if(u_kind==3){\n' +
    '    float x0=min(u_geo.x,u_geo.z), x1=max(u_geo.x,u_geo.z);\n' +
    '    if(v_px.x<x0-1. || v_px.x>x1+1.) discard;\n' +
    '    float frac=clamp((v_px.x-u_geo.x)/max(1e-4,u_geo.z-u_geo.x),0.,1.);\n' +
    '    float topY=mix(u_geo.y,u_geo.w,frac), baseY=u_extra.x;\n' +
    '    float h=max(1., baseY-topY);\n' +
    '    vec2 sh=sdSeg(v_px, u_geo.xy, u_geo.zw);\n' +
    '    float cCrest=cSheen>0.005 ? exp(-pow((v_px.x-u_cursor.x)/36.,2.))*exp(-sh.x/6.)*cSheen*(u_arcade==1?.52:.32) : 0.;\n' +
    '    float crest=exp(-sh.x/max(2.2,(bloom*10.+3.+energy*4.)*pulse))*(bevel*.42+bloom*.30+energy*.26+symp*.18+press*.22)+cCrest;\n' +
    '    float inside=(v_px.y>=topY && v_px.y<=baseY) ? 1. : 0.;\n' +
    '    float grad=inside * pow(1.-clamp((v_px.y-topY)/h,0.,1.), 1.5) * (glass + energy*.12 + wake*.08) * (u_arcade==1?.45:.24) * pulse;\n' +
    '    float a=clamp(crest+grad,0.,.68);\n' +
    '    vec3 ac=mix(u_col, vec3(1.), crest>grad ? .42 : .12);\n' +
    '    outC+=ac*a; outA=a;\n' +
    '  } else if(u_kind==4){\n' +
    '    float mode=u_extra.x;\n' +
    '    float r=mode>1.5 ? mix(u_geo.w, u_geo.z, rprog) : mix(u_geo.z, u_geo.w, rprog);\n' +
    '    float d=abs(length(v_px-u_geo.xy)-r);\n' +
    '    float w2=mode>0.5 && mode<1.5 ? 6.5 : 3.2;\n' +
    '    float amp=mode>1.5 ? (1.-rprog)*(u_arcade==1?.55:.36) : (mode>0.5 ? (1.-rprog)*(u_arcade==1?.44:.24) : (1.-rprog)*(u_arcade==1?.82:.52));\n' +
    '    float ring=exp(-d*d/w2)*amp;\n' +
    '    vec3 rc=u_arcade==1 ? mix(u_col,vec3(1.),.48) : mix(u_col,vec3(.08,.14,.24),.28);\n' +
    '    outC=rc*ring; outA=ring;\n' +
    '  } else if(u_kind==5){\n' +
    '    float sub=u_extra.x, fStr=u_extra.y, calmF=u_extra.z, dpr=max(1.,u_extra.w);\n' +
    '    if(sub<0.5){\n' +
    '      vec2 cen=u_geo.xy+u_geo.zw*.5; vec2 halfS=u_geo.zw*.5+vec2(4.5*dpr);\n' +
    '      vec2 p=v_px-cen; vec2 ap=abs(p);\n' +
    '      float d=sdBox(p, halfS, 3.*dpr);\n' +
    '      float arm=min(13.*dpr, min(halfS.x,halfS.y)*.55);\n' +
    '      float corner=(ap.x>halfS.x-arm || ap.y>halfS.y-arm) ? 1. : 0.;\n' +
    '      float stroke=exp(-d*d/(1.9*dpr*dpr));\n' +
    '      float sweep=calmF<0.5 ? (.68+.32*sin(atan(p.y,p.x)-t*2.8)) : 1.;\n' +
    '      float a=u_arcade==1 ? (stroke*(.42+.58*corner)*sweep + exp(-abs(d)/(6.*dpr))*.24)*fStr : stroke*corner*fStr;\n' +
    '      vec3 fc=u_arcade==1 ? mix(u_col,vec3(1.),.68) : mix(u_col,vec3(.08,.14,.24),.48);\n' +
    '      outC=fc*a; outA=clamp(a,0.,.92);\n' +
    '    } else if(sub<1.5){\n' +
    '      vec2 p=v_px-u_geo.xy; float dist=length(p); float ang=atan(p.y,p.x);\n' +
    '      float r1=max(4.,u_geo.z)+4.5*dpr, r2=r1+4.*dpr;\n' +
    '      float ring1=exp(-pow((dist-r1)/(1.35*dpr),2.));\n' +
    '      float ring2=exp(-pow((dist-r2)/(1.1*dpr),2.));\n' +
    '      float ticks=pow(max(abs(cos(ang)),abs(sin(ang))),16.);\n' +
    '      float orb=calmF<0.5 ? (.55+.45*cos(ang-t*3.0)) : 1.;\n' +
    '      float a=u_arcade==1 ? (ring1*(.65+.35*orb) + ring2*.42*orb)*fStr : (ring1*.92 + ring2*(.28+.55*ticks))*fStr;\n' +
    '      vec3 fc=u_arcade==1 ? mix(u_col,vec3(1.),.72) : mix(u_col,vec3(.08,.14,.24),.48);\n' +
    '      outC=fc*a; outA=clamp(a,0.,.92);\n' +
    '    } else {\n' +
    '      vec2 p=v_px-u_geo.xy; float dist=length(p); float r1=6.5*dpr;\n' +
    '      float ring=exp(-pow((dist-r1)/(1.4*dpr),2.)) + exp(-dist*dist/(10.*dpr*dpr))*.45;\n' +
    '      float a=ring*fStr*(u_arcade==1?1.:.85);\n' +
    '      vec3 fc=u_arcade==1 ? mix(u_col,vec3(1.),.72) : mix(u_col,vec3(.08,.14,.24),.45);\n' +
    '      outC=fc*a; outA=clamp(a,0.,.9);\n' +
    '    }\n' +
    '  } else if(u_kind==6){\n' +
    '    vec2 sg=sdSeg(v_px, u_geo.xy, u_geo.zw);\n' +
    '    float gAlpha=u_extra.z, dpr=max(1.,u_extra.w);\n' +
    '    float ends=smoothstep(0.,.07,sg.y)*smoothstep(1.,.93,sg.y);\n' +
    '    float nearA=.42+.58*exp(-length(v_px-u_extra.xy)/(260.*dpr));\n' +
    '    float dash=u_arcade==1 ? 1. : (.30+.70*smoothstep(-.2,.2,sin(length(v_px-u_geo.xy)/(3.4*dpr))));\n' +
    '    float line=exp(-sg.x*sg.x/(1.15*dpr*dpr));\n' +
    '    float a=line*ends*nearA*dash*gAlpha;\n' +
    '    vec3 gc=u_arcade==1 ? mix(u_col,vec3(1.),.52) : mix(u_col,vec3(.12,.18,.28),.52);\n' +
    '    outC=gc*a; outA=clamp(a,0.,.65);\n' +
    '  } else if(u_kind==7){\n' +   /* knockout: a bubble drawn on top of another clears the light beneath its own disc */
    '    float a=1.-smoothstep(-.8,.8,length(v_px-u_geo.xy)-u_geo.z);\n' +
    '    outC=vec3(a); outA=a;\n' +
    '  } else if(u_kind==8){\n' +   /* knockout: an upper flow ribbon clears lower ribbons light across its core + casing */
    '    vec2 ba=u_geo.zw-u_geo.xy; float len=max(1e-4,length(ba)); vec2 dir=ba/len; vec2 pa=v_px-u_geo.xy;\n' +
    '    float proj=dot(pa,dir); if(proj<-1.5 || proj>len+1.5) discard;\n' +
    '    float dist=abs(pa.x*dir.y-pa.y*dir.x);\n' +
    '    float hw=u_extra.x*.5;\n' +
    '    float a=1.-smoothstep(hw-.6, hw+.6, dist);\n' +
    '    if(a<0.004) discard;\n' +
    '    outC=vec3(a); outA=a;\n' +
    '  }\n' +
    '  if(outA<0.004) discard;\n' +
    '  o=vec4(min(vec3(1.),outC), clamp(outA,0.,1.));\n' +
    '}';

  function samplePath(dStr) {
    var segs = [], nums = dStr.match(/[MLCZmlcz]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g);
    if (!nums) return { pts: [], isArea: false, isFlow: false };
    var i = 0, cmd = '', cx = 0, cy = 0, sx0 = 0, sy0 = 0, pts = [], isFlow = false, closed = false;
    function f() { return parseFloat(nums[i++]); }
    while (i < nums.length) {
      if (/^[A-Za-z]$/.test(nums[i])) cmd = nums[i++];
      if (cmd === 'M') { cx = f(); cy = f(); sx0 = cx; sy0 = cy; pts.push([cx, cy]); cmd = 'L'; }
      else if (cmd === 'L') { cx = f(); cy = f(); pts.push([cx, cy]); }
      else if (cmd === 'C') {
        isFlow = true;
        var x1 = f(), y1 = f(), x2 = f(), y2 = f(), x3 = f(), y3 = f(), x0 = cx, y0 = cy;
        for (var s = 1; s <= 12; s++) {
          var t = s / 12, mt = 1 - t;
          var px = mt * mt * mt * x0 + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t * t * t * x3;
          var py = mt * mt * mt * y0 + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t * t * t * y3;
          pts.push([px, py]);
        }
        cx = x3; cy = y3;
      } else if (cmd === 'Z' || cmd === 'z') { closed = true; cx = sx0; cy = sy0; }
      else i++;
    }
    return { pts: pts, isArea: closed && !isFlow && pts.length >= 4, isFlow: isFlow };
  }

  function extractMarks(svg) {
    var items = [];
    if (!svg || !svg.querySelectorAll) return items;
    if (svg.querySelector('image.bigdots, image.dv-bigdots')) return items;   /* big scatters draw via E.dots/E.picture */
    var cs = root.getComputedStyle;
    function colorOf(el, prop) {
      var raw = el.getAttribute(prop);
      var c = parseColor(raw);
      if (!c && cs) { try { c = parseColor(cs(el)[prop]); } catch (e) { /* ignore */ } }
      return c || [0.35, 0.56, 0.85];
    }
    var rects = svg.querySelectorAll('rect.mk.grow, rect.dv-bar');
    for (var i = 0; i < rects.length && items.length < 240; i++) {
      var r = rects[i], x = +r.getAttribute('x'), y = +r.getAttribute('y'), w = +r.getAttribute('width'), h = +r.getAttribute('height');
      if (!(w > 0.5 && h > 0.5)) continue;
      items.push({ el: r, mark: 'bar', kind: 0, geo: [x, y, w, h], extra: [+r.getAttribute('rx') || 0, 0, 0, 0], col: colorOf(r, 'fill'), cx: x + w * 0.5, cy: y + h * 0.5, rad: Math.max(w, h) * 0.5 });
    }
    var circs = svg.querySelectorAll('circle.mk.pop, circle.dv-pt');
    for (i = 0; i < circs.length && items.length < 360; i++) {
      var c = circs[i], cx = +c.getAttribute('cx'), cy = +c.getAttribute('cy'), rad = +c.getAttribute('r');
      if (!(rad > 0.5) || c.classList.contains('dv-pt-h')) continue;
      items.push({ el: c, mark: 'bubble', kind: 2, geo: [cx, cy, rad, 0], extra: [0, 0, 0, 0], col: colorOf(c, 'fill'), cx: cx, cy: cy, rad: rad });
    }
    var lines = svg.querySelectorAll('path.mk.draw, path.comboline, path.mk.flowband, line.dv-seg');
    for (i = 0; i < lines.length && items.length < 480; i++) {
      var ln = lines[i], isFlow = ln.classList.contains('flowband');
      var sw = +(ln.getAttribute('stroke-width') || 2.4), col = colorOf(ln, 'stroke');
      if (ln.tagName.toLowerCase() === 'line') {
        var x1 = +ln.getAttribute('x1'), y1 = +ln.getAttribute('y1'), x2 = +ln.getAttribute('x2'), y2 = +ln.getAttribute('y2');
        items.push({ el: ln, mark: 'line', kind: 1, geo: [x1, y1, x2, y2], extra: [sw, 0, 1, 0], col: col, cx: (x1 + x2) * 0.5, cy: (y1 + y2) * 0.5, rad: Math.max(8, sw) });
      } else {
        var sp = samplePath(ln.getAttribute('d') || '');
        if (sp.pts.length >= 2) {
          var mk = isFlow || sp.isFlow ? 'flow' : 'line', nSeg = sp.pts.length - 1;
          for (var s = 0; s < nSeg && items.length < 620; s++) {
            var a = sp.pts[s], b = sp.pts[s + 1];
            items.push({ el: ln, mark: mk, kind: 1, geo: [a[0], a[1], b[0], b[1]], extra: [sw, s / nSeg, (s + 1) / nSeg, mk === 'flow' ? 1 : 0], col: col, cx: (a[0] + b[0]) * 0.5, cy: (a[1] + b[1]) * 0.5, rad: Math.max(10, sw * 0.6) });
          }
        }
      }
    }
    var areas = svg.querySelectorAll('path.mk.fade, path.dv-area');
    for (i = 0; i < areas.length && items.length < 700; i++) {
      var ar = areas[i], spA = samplePath(ar.getAttribute('d') || '');
      if (spA.isArea && spA.pts.length >= 4) {
        var half = Math.floor(spA.pts.length / 2), colA = colorOf(ar, 'fill');
        var baseY = spA.pts[spA.pts.length - 1][1];
        for (var k = 0; k < half - 1 && items.length < 760; k++) {
          var p0 = spA.pts[k], p1 = spA.pts[k + 1], bY = Math.max(baseY, spA.pts[spA.pts.length - 1 - k][1]);
          items.push({ el: ar, mark: 'area', kind: 3, geo: [p0[0], p0[1], p1[0], p1[1]], extra: [bY, 0, 0, 0], col: colA, cx: (p0[0] + p1[0]) * 0.5, cy: (p0[1] + p1[1]) * 0.5, rad: 18 });
        }
      }
    }
    return items;
  }

  /* One WebGL 2 context lights every chart on the page (Codex BEAST + DERPY takes): browsers keep only about 16 live
     contexts, so a dashboard of tiles with a context each would lose the oldest. Each chart gets a plain 2D canvas and
     the shared context's picture is copied into it, then the chart's text is cut back out. */
  var FX = null, FX_LIVE = [];
  function fxGL() {
    if (FX) return FX;
    var cv = root.document.createElement('canvas');
    var gl = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: true, preserveDrawingBuffer: true });
    if (!gl) return null;
    var pr = gl.createProgram();
    [[gl.VERTEX_SHADER, MARKS_VS], [gl.FRAGMENT_SHADER, MARKS_FS]].forEach(function (pair) {
      var sh = gl.createShader(pair[0]); gl.shaderSource(sh, pair[1]); gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh) || 'shader compile');
      gl.attachShader(pr, sh);
    });
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr) || 'program link');
    var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 0, 1, 1, 0, 1, 1]), gl.STATIC_DRAW);
    var u = {}; ['u_res', 'u_box', 'u_kind', 'u_arcade', 'u_geo', 'u_extra', 'u_col', 'u_fx', 'u_anim', 'u_inter', 'u_inter2', 'u_cursor', 'u_impulse'].forEach(function (n) { u[n] = gl.getUniformLocation(pr, n); });
    cv.addEventListener('webglcontextlost', function (ev) {
      ev.preventDefault(); E.hold('marks', 'webgl2', 'webgl context lost'); FX = null;
      FX_LIVE.slice().forEach(function (svg) { E.marks.detach(svg); svg.dataset.gpuMarks = 'fallback'; });
    });
    FX = { cv: cv, gl: gl, pr: pr, buf: buf, loc: gl.getAttribLocation(pr, 'a_pos'), u: u };
    return FX;
  }
  function fxPolicy(id, d) { var r = (ROWS.policy || []).filter(function (x) { return x.id === id; })[0]; return r ? +r.value : d; }
  /* People who ask the system for forced colours or more contrast get the plain SVG: light and glow are decoration. */
  E.marksContrast = function () {
    try { return !!(root.matchMedia && (root.matchMedia('(forced-colors: active)').matches || root.matchMedia('(prefers-contrast: more)').matches)); } catch (e) { return false; }
  };

  E.marks = function (svg, opts) {
    opts = opts || {};
    var d = root.document;
    if (!d || !svg || !svg.parentNode) return { ok: false, fallback: true, reason: 'no svg' };
    var prev = svg.__derpyGpuMarks;
    if (E.held['marks:webgl2'] || !E.caps.webgl2 || E.card.aside.webgl2 || (E.card.row && E.card.row.gpu_light === 'off')) {
      if (prev) E.marks.detach(svg);
      svg.dataset.gpuMarks = 'fallback';
      return { ok: false, fallback: true, reason: E.held['marks:webgl2'] || (!E.caps.webgl2 ? 'no webgl2' : 'the video card is set aside: ' + (E.card.row ? E.card.row.label : 'video card mode')) };
    }
    if (E.marksContrast()) {
      if (prev) E.marks.detach(svg);
      svg.dataset.gpuMarks = 'contrast';
      return { ok: false, fallback: true, reason: 'forced colours or more contrast: plain SVG' };
    }
    var items = extractMarks(svg);
    if (items.length > fxPolicy('marks_max_items', 760)) items = items.slice(0, fxPolicy('marks_max_items', 760));
    if (!items.length) {
      if (prev) E.marks.detach(svg);
      svg.dataset.gpuMarks = 'none';
      return { ok: true, count: 0 };
    }
    var st = prev;
    try {
      if (!st || !st.cv || !st.cv.parentNode) {
        var parent = svg.parentNode;
        if (root.getComputedStyle && root.getComputedStyle(parent).position === 'static') parent.style.position = 'relative';
        var cv = d.createElement('canvas');
        cv.className = 'derpy-gpu-marks';
        cv.setAttribute('aria-hidden', 'true');
        cv.style.cssText = 'position:absolute;pointer-events:none;z-index:2;left:0;top:0;';
        parent.appendChild(cv);
        var F = fxGL();
        if (!F) { cv.remove(); E.hold('marks', 'webgl2', 'webgl2 context unavailable'); svg.dataset.gpuMarks = 'fallback'; return { ok: false, fallback: true, reason: 'webgl2 context unavailable' }; }
        st = {
          svg: svg, cv: cv, ctx: cv.getContext('2d'), items: [], byEl: new Map(), mstate: new Map(),
          look: 'desk', raf: 0, animating: false, hovered: null, focused: null, pressed: null, pressHit: null,
          legendCat: null, spring: 0, vel: 0, ripples: [], impulses: [], nudges: [], fired: { releases: 0, ripples: 0, impulses: 0 }, distinctColors: 1,
          plot: { x0: 0, y0: 0, x1: 800, y1: 500 }, t0: now(), lastT: now(), frames: 0,
          obs: null, mq: null, listeners: [], visible: true
        };
        FX_LIVE.push(svg);
        function getMS(el) {
          var m = st.mstate.get(el);
          if (!m) {
            m = { hover: 0, hoverVel: 0, press: 0, pressVel: 0, nudge: 0, nudgeVel: 0, wake: 0, sympathy: 0, focus: 0, cursorX: -1e4, cursorY: -1e4, cursorU: -1, hasCursor: false };
            st.mstate.set(el, m);
          }
          return m;
        }
        function svgCoords(ev) {
          if (!ev || typeof ev.clientX !== 'number' || !st.map) return null;
          var sr = svg.getBoundingClientRect();
          if (!(sr.width > 0 && sr.height > 0)) return null;
          var M = st.map;
          var fx = (ev.clientX - sr.left) * M.dpr, fy = (ev.clientY - sr.top) * M.dpr;
          return { x: (fx - M.ox) / M.sc + M.vx, y: (fy - M.oy) / M.sc + M.vy };
        }
        function projectCurveU(el, px, py) {
          var segs = st.byEl.get(el);
          if (!segs || !segs.length) return 0.5;
          var bestD = Infinity, bestU = 0.5;
          for (var i = 0; i < segs.length; i++) {
            var it = segs[i];
            if (it.kind !== 1) continue;
            var ax = it.geo[0], ay = it.geo[1], bx = it.geo[2], by = it.geo[3];
            var dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
            var h = l2 > 1e-4 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
            var qx = ax + dx * h - px, qy = ay + dy * h - py, d2 = qx * qx + qy * qy;
            if (d2 < bestD) { bestD = d2; bestU = it.extra[1] + (it.extra[2] - it.extra[1]) * h; }
          }
          return bestU;
        }
        function seriesKey(el, it) {
          if (el && el.__info && el.__info.cat !== undefined && el.__info.cat !== null) return 'cat:' + String(el.__info.cat);
          var ds = el && el.getAttribute && el.getAttribute('data-series');
          if (ds) return 'ser:' + ds;
          if (st.distinctColors >= 2 && it && it.col) return 'col:' + Math.round(it.col[0] * 255) + ',' + Math.round(it.col[1] * 255) + ',' + Math.round(it.col[2] * 255);
          return null;
        }
        function firstItemOf(el) { var arr = st.byEl.get(el); return arr && arr[0] ? arr[0] : null; }
        function startPress(t, ev) {
          if (!t || !svg.contains(t)) return;
          var found = firstItemOf(t);
          if (!found) return;
          st.pressed = t;
          st.pressId = ev && ev.pointerId != null ? ev.pointerId : null;
          var pt = svgCoords(ev);
          var cx = pt ? pt.x : found.cx, cy = pt ? pt.y : found.cy;
          var u = found.kind === 1 ? (pt ? projectCurveU(t, pt.x, pt.y) : 0.5) : 0.5;
          st.pressHit = { cx: cx, cy: cy, u: u, item: found };
          if (!E.isCalm()) {
            var ms = getMS(t);
            ms.pressVel += 14;
            if (pt) { ms.cursorX = pt.x; ms.cursorY = pt.y; ms.hasCursor = true; if (found.kind === 1) ms.cursorU = u; }
          }
          st.wake();
        }
        function endPress(cancel, ev) {
          var t = st.pressed;
          if (!t) return;
          if (ev && ev.pointerId != null && st.pressId != null && ev.pointerId !== st.pressId) return;   /* another finger or pen lifting */
          var hit = st.pressHit, upPt = svgCoords(ev);
          if (hit && upPt && ev && ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]') === t) { hit.cx = upPt.x; hit.cy = upPt.y; }   /* the light returns where the press let go */
          st.pressed = null;
          st.pressHit = null; st.pressId = null;
          if (!cancel && !E.isCalm() && hit && hit.item) {
            var found = hit.item, fx = E.effect(st.look, found.mark), arcade = st.look === 'arcade';
            var ms = getMS(t), tNow = now();
            ms.hoverVel += fx.rebound_kick;
            ms.wake = Math.max(ms.wake, 1.0);
            st.fired.releases++; st.fired.ripples++;   /* counted, so a test on a slow machine can see a release whose light has already faded */
            st.ripples.push({ cx: hit.cx, cy: hit.cy, r0: Math.max(4, found.rad * 0.4), r1: Math.max(30, found.rad * 2.1), col: found.col, start: tNow, dur: arcade ? 480 : 340, mode: 0 });
            if (arcade) {
              st.fired.ripples++; st.ripples.push({ cx: hit.cx, cy: hit.cy, r0: Math.max(6, found.rad * 0.55), r1: Math.max(42, found.rad * 2.75), col: found.col, start: tNow + 85, dur: 540, mode: 1 });
            }
            if (found.kind === 1) {
              st.fired.impulses++; st.impulses.push({ el: t, u0: hit.u, start: tNow, dur: arcade ? 620 : 420 });
            }
            if (fx.neighbor_kick > 0.005) {
              var cands = [];
              st.byEl.forEach(function (arr, otherEl) {
                if (otherEl === t || !arr.length) return;
                var o = arr[0];
                if (o.mark !== found.mark) return;
                var dx = o.cx - found.cx, dy = o.cy - found.cy, dist = Math.sqrt(dx * dx + dy * dy);
                if (dist > 1 && dist < 260) cands.push({ el: otherEl, dist: dist });
              });
              cands.sort(function (a, b) { return a.dist - b.dist; });
              cands.slice(0, 2).forEach(function (nb) {
                var delay = 22 + Math.min(36, nb.dist * 0.16);
                var falloff = 1 / (1 + nb.dist / 150);
                st.nudges.push({ el: nb.el, at: tNow + delay, kick: (fx.rebound_kick + 3.0) * fx.neighbor_kick * 1.8 * falloff });
              });
            }
          }
          st.wake();
        }
        if (typeof IntersectionObserver === 'function') {
          st.io = new IntersectionObserver(function (es) { var v = es[es.length - 1].isIntersecting; if (v !== st.visible) { st.visible = v; if (v) st.wake(); } });
          st.io.observe(svg);
        }
        /* A chart that changes size (a window resize, a card that gains a neighbour) is lit again at its new size. */
        if (typeof ResizeObserver === 'function') { st.ro = new ResizeObserver(function () { if (st.wake) st.wake(); }); st.ro.observe(svg); }
        /* Marks grow in and labels fade in after the chart is drawn, and a host may add text later: draw again once they
           settle (one frame for however many marks finish together). */
        var soon = function () { if (st.soon) return; st.soon = true; (root.requestAnimationFrame || setTimeout)(function () { st.soon = false; if (svg.__derpyGpuMarks === st && st.wake) { st.texts = Array.prototype.slice.call(svg.querySelectorAll('text')); st.wake(); } }); };
        svg.addEventListener('animationend', soon); svg.addEventListener('transitionend', soon);
        st.listeners.push([svg, 'animationend', soon], [svg, 'transitionend', soon]);
        if (typeof MutationObserver === 'function') { st.mo = new MutationObserver(soon); st.mo.observe(svg, { childList: true, subtree: true }); }
        var onVis = function () { if (!d.hidden) st.wake(); };
        d.addEventListener('visibilitychange', onVis); st.listeners.push([d, 'visibilitychange', onVis]);
        function onEnter(ev) {
          var leg = ev.target && ev.target.closest && ev.target.closest('.legit');
          if (leg && svg.contains(leg)) { st.legendCat = leg.getAttribute('data-cat'); st.wake(); return; }
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && svg.contains(t)) {
            st.hovered = t;
            var ms = getMS(t), pt = svgCoords(ev), found = firstItemOf(t);
            if (!E.isCalm()) ms.wake = Math.max(ms.wake, 0.85);
            if (pt) { ms.cursorX = pt.x; ms.cursorY = pt.y; ms.hasCursor = true; if (found && found.kind === 1) ms.cursorU = projectCurveU(t, pt.x, pt.y); }
            st.wake();
          }
        }
        function onMove(ev) {
          if (!st.hovered) return;
          var pt = svgCoords(ev); if (!pt) return;
          var ms = getMS(st.hovered), found = firstItemOf(st.hovered);
          ms.cursorX = pt.x; ms.cursorY = pt.y; ms.hasCursor = true;
          if (found && found.kind === 1) ms.cursorU = projectCurveU(st.hovered, pt.x, pt.y);
          if (!st.animating) st.wake();
        }
        function onLeave(ev) {
          var leg = ev.target && ev.target.closest && ev.target.closest('.legit');
          if (leg && st.legendCat === leg.getAttribute('data-cat')) { st.legendCat = null; st.wake(); return; }
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && st.hovered === t) {
            var ms = getMS(t);
            ms.hasCursor = false;
            if (!E.isCalm()) ms.wake = Math.max(ms.wake, Math.min(1, Math.max(ms.hover, 0.72)));
            st.hovered = null;
            st.wake();
          }
        }
        function onSvgLeave() {
          if (st.hovered) { var ms = getMS(st.hovered); ms.hasCursor = false; if (!E.isCalm()) ms.wake = Math.max(ms.wake, Math.min(1, Math.max(ms.hover, 0.72))); st.hovered = null; }
          st.legendCat = null;
          st.wake();
        }
        function onFocusIn(ev) {
          var leg = ev.target && ev.target.closest && ev.target.closest('.legit');
          if (leg && svg.contains(leg)) { st.legendCat = leg.getAttribute('data-cat'); st.wake(); return; }
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && svg.contains(t)) { st.focused = t; st.wake(); }
        }
        function onFocusOut(ev) {
          var leg = ev.target && ev.target.closest && ev.target.closest('.legit');
          if (leg && st.legendCat === leg.getAttribute('data-cat')) { st.legendCat = null; st.wake(); return; }
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && st.focused === t) { st.focused = null; st.wake(); }
        }
        function onDown(ev) {
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && svg.contains(t)) startPress(t, ev);
        }
        function onUp(ev) { endPress(false, ev); }
        function onCancel(ev) { endPress(true, ev); }
        function onKeyDown(ev) {
          if (ev.repeat || (ev.key !== 'Enter' && ev.key !== ' ')) return;
          var t = ev.target && ev.target.closest && ev.target.closest('.mk, [data-dv]');
          if (t && svg.contains(t)) startPress(t, null);
        }
        function onKeyUp(ev) {
          if (ev.key !== 'Enter' && ev.key !== ' ') return;
          if (st.pressed) endPress(false);
        }
        svg.addEventListener('pointerover', onEnter, true); svg.addEventListener('pointermove', onMove, true);
        svg.addEventListener('pointerout', onLeave, true); svg.addEventListener('pointerleave', onSvgLeave);
        svg.addEventListener('focusin', onFocusIn, true); svg.addEventListener('focusout', onFocusOut, true);
        svg.addEventListener('pointerdown', onDown, true);
        svg.addEventListener('keydown', onKeyDown, true);
        root.addEventListener('keyup', onKeyUp, true);
        root.addEventListener('pointerup', onUp, true); root.addEventListener('pointercancel', onCancel, true);
        st.listeners.push(
          [svg, 'pointerover', onEnter], [svg, 'pointermove', onMove], [svg, 'pointerout', onLeave], [svg, 'pointerleave', onSvgLeave],
          [svg, 'focusin', onFocusIn], [svg, 'focusout', onFocusOut], [svg, 'pointerdown', onDown],
          [svg, 'keydown', onKeyDown], [root, 'keyup', onKeyUp],
          [root, 'pointerup', onUp], [root, 'pointercancel', onCancel]
        );
        if (typeof MutationObserver === 'function' && d.body) {
          st.obs = new MutationObserver(function () { if (!st.pin) st.look = E.look(); st.syncMode(); });
          st.obs.observe(d.body, { attributes: true, attributeFilter: ['data-calm', 'data-look'] });
        }
        if (root.matchMedia) {
          st.mq = root.matchMedia('(prefers-reduced-motion: reduce)');
          var mqH = function () { st.syncMode(); };
          if (st.mq.addEventListener) st.mq.addEventListener('change', mqH);
          st.mqH = mqH;
          st.mqc = ['(forced-colors: active)', '(prefers-contrast: more)'].map(function (q) { return root.matchMedia(q); });
          st.mqcH = function () { if (E.marksContrast()) { E.marks.detach(svg); svg.dataset.gpuMarks = 'contrast'; } };
          st.mqc.forEach(function (m) { if (m.addEventListener) m.addEventListener('change', st.mqcH); });
        }
        svg.__derpyGpuMarks = st;
      }
      st.items = items;
      st.byEl = new Map();
      var colSet = {}, px0 = Infinity, py0 = Infinity, px1 = -Infinity, py1 = -Infinity;
      items.forEach(function (it, idx) {
        it.idx = idx;
        var arr = st.byEl.get(it.el);
        if (!arr) { arr = []; st.byEl.set(it.el, arr); }
        arr.push(it);
        if (it.col) colSet[Math.round(it.col[0] * 255) + ',' + Math.round(it.col[1] * 255) + ',' + Math.round(it.col[2] * 255)] = 1;
        if (it.kind === 0) {
          px0 = Math.min(px0, it.geo[0]); py0 = Math.min(py0, it.geo[1]);
          px1 = Math.max(px1, it.geo[0] + it.geo[2]); py1 = Math.max(py1, it.geo[1] + it.geo[3]);
        } else if (it.kind === 2) {
          px0 = Math.min(px0, it.geo[0] - it.geo[2]); py0 = Math.min(py0, it.geo[1] - it.geo[2]);
          px1 = Math.max(px1, it.geo[0] + it.geo[2]); py1 = Math.max(py1, it.geo[1] + it.geo[2]);
        } else {
          px0 = Math.min(px0, it.geo[0], it.geo[2]); py0 = Math.min(py0, it.geo[1], it.geo[3]);
          px1 = Math.max(px1, it.geo[0], it.geo[2]); py1 = Math.max(py1, it.geo[1], it.geo[3]);
        }
      });
      st.distinctColors = Math.max(1, Object.keys(colSet).length);
      if (st.hovered && !st.byEl.has(st.hovered)) st.hovered = null;
      if (st.focused && !st.byEl.has(st.focused)) st.focused = null;
      if (st.pressed && !st.byEl.has(st.pressed)) { st.pressed = null; st.pressHit = null; }
      st.mstate.forEach(function (_, k) { if (!st.byEl.has(k)) st.mstate.delete(k); });
      st.plot = isFinite(px0) ? { x0: px0 - 16, y0: py0 - 12, x1: px1 + 16, y1: py1 + 12 } : { x0: 40, y0: 40, x1: 760, y1: 440 };
      st.look = opts.look || E.look();
      st.pin = !!opts.pin;   /* a card that shows one look whatever the page's look is (mark-lights.html) */
      st.host = opts.host || 'suite';
      /* Text stays exactly as the chart drew it: its boxes (in the chart's own units) are cut out of the light. */
      st.texts = Array.prototype.slice.call(svg.querySelectorAll('text'));   /* measured on screen every frame: labels move, fade in and carry transforms */

      function syncLayout() {
        var sr = svg.getBoundingClientRect(), prRect = st.cv.parentNode.getBoundingClientRect();
        var cssW = Math.max(1, Math.round(sr.width || svg.clientWidth || 800)), cssH = Math.max(1, Math.round(sr.height || svg.clientHeight || 500));
        st.cv.style.left = (sr.left - prRect.left) + 'px';
        st.cv.style.top = (sr.top - prRect.top) + 'px';
        st.cv.style.width = cssW + 'px';
        st.cv.style.height = cssH + 'px';
        st.cv.style.mixBlendMode = st.look === 'arcade' ? 'screen' : 'normal';
        var dpr = root.devicePixelRatio || 1, W = Math.round(cssW * dpr), H = Math.round(cssH * dpr);
        if (st.cv.width !== W || st.cv.height !== H) { st.cv.width = W; st.cv.height = H; }
        if (FX.cv.width !== W || FX.cv.height !== H) { FX.cv.width = W; FX.cv.height = H; }
        var vb = svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width ? svg.viewBox.baseVal : { x: 0, y: 0, width: cssW, height: cssH };
        var sc = Math.min(cssW / vb.width, cssH / vb.height);
        st.map = { vx: vb.x, vy: vb.y, sc: sc * dpr, ox: (cssW - vb.width * sc) * 0.5 * dpr, oy: (cssH - vb.height * sc) * 0.5 * dpr, W: W, H: H, dpr: dpr };
      }

      function tooBig() { var r = svg.getBoundingClientRect(), dpr = root.devicePixelRatio || 1; return r.width * r.height * dpr * dpr > fxPolicy('marks_max_pixels', 4000000); }
      function drawFrame(ts) {
        if (!FX || !svg.__derpyGpuMarks) return;
        if (!svg.isConnected || !st.cv.parentNode) { E.marks.detach(svg); return; }   /* the host redrew the chart and threw this one away */
        if (tooBig()) { E.marks.detach(svg); svg.dataset.gpuMarks = 'too-large'; return; }
        syncLayout();
        var gl = FX.gl, M = st.map, calm = E.isCalm(), arcade = st.look === 'arcade' ? 1 : 0;
        var dt = Math.min(0.05, Math.max(0.001, (ts - st.lastT) / 1000));
        st.lastT = ts;
        var fxByMark = {};
        ['bar', 'line', 'area', 'bubble', 'flow'].forEach(function (k) { fxByMark[k] = E.effect(st.look, k); });
        var anyActive = false, anyMotion = false;
        st.items.forEach(function (it) {
          var f = fxByMark[it.mark];
          if (!calm || f.calm_mode === 'static') anyActive = true;
          if (!calm && (f.pulse_hz > 0 || f.trail_speed > 0)) anyMotion = true;
        });
        gl.viewport(0, 0, M.W, M.H);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        if (calm && !anyActive && !st.focused && !st.pressed) {
          st.animating = false;
          st.vel = 0; st.spring = 0; st.ripples.length = 0; st.impulses.length = 0; st.nudges.length = 0;
          st.mstate.forEach(function (m) { m.hover = 0; m.hoverVel = 0; m.press = 0; m.pressVel = 0; m.nudge = 0; m.nudgeVel = 0; m.wake = 0; m.sympathy = 0; m.focus = 0; });
          svg.dataset.gpuMarks = 'calm-off';
          st.cv.dataset.look = st.look;
          st.cv.dataset.mode = 'calm-off';
          st.ctx.clearRect(0, 0, M.W, M.H);
          return;
        }

        /* Deliver scheduled neighbour sympathetic micro-rebounds */
        if (calm) {
          st.ripples.length = 0; st.impulses.length = 0; st.nudges.length = 0;
        } else if (st.nudges.length) {
          var keepN = [];
          for (var ni = 0; ni < st.nudges.length; ni++) {
            var nd = st.nudges[ni];
            if (ts >= nd.at) {
              var nms = st.mstate.get(nd.el);
              if (!nms) { nms = { hover: 0, hoverVel: 0, press: 0, pressVel: 0, nudge: 0, nudgeVel: 0, wake: 0, sympathy: 0, focus: 0, cursorX: -1e4, cursorY: -1e4, cursorU: -1, hasCursor: false }; st.mstate.set(nd.el, nms); }
              nms.nudgeVel += nd.kick;
            } else keepN.push(nd);
          }
          st.nudges = keepN;
        }

        /* Determine active series sympathy key (from hovered mark or hovered/focused legend item) */
        var symKey = null;
        if (st.legendCat !== null && st.legendCat !== undefined) symKey = 'cat:' + String(st.legendCat);
        else if (st.hovered) {
          var hArr = st.byEl.get(st.hovered);
          if (hArr && hArr[0]) symKey = (function (el, it) {
            if (el.__info && el.__info.cat !== undefined && el.__info.cat !== null) return 'cat:' + String(el.__info.cat);
            var ds = el.getAttribute && el.getAttribute('data-series');
            if (ds) return 'ser:' + ds;
            if (st.distinctColors >= 2 && it.col) return 'col:' + Math.round(it.col[0] * 255) + ',' + Math.round(it.col[1] * 255) + ',' + Math.round(it.col[2] * 255);
            return null;
          })(st.hovered, hArr[0]);
        }

        /* Step independent per-mark springs (hover, wake, press detent, sympathetic nudge, series whisper, focus) */
        var springMoving = false, maxVel = 0, activeSpring = 0, maxPress = 0, maxWake = 0, maxSymp = 0, maxNudge = 0;
        st.byEl.forEach(function (arr, el) {
          var it0 = arr[0], f = fxByMark[it0.mark];
          var isH = st.hovered === el, isF = st.focused === el, isP = st.pressed === el;
          var elSymKey = null;
          if (symKey) {
            if (el.__info && el.__info.cat !== undefined && el.__info.cat !== null) elSymKey = 'cat:' + String(el.__info.cat);
            else if (el.getAttribute && el.getAttribute('data-series')) elSymKey = 'ser:' + el.getAttribute('data-series');
            else if (st.distinctColors >= 2 && it0.col) elSymKey = 'col:' + Math.round(it0.col[0] * 255) + ',' + Math.round(it0.col[1] * 255) + ',' + Math.round(it0.col[2] * 255);
          }
          var isSym = !isH && !!symKey && elSymKey === symKey;
          var ms = st.mstate.get(el);
          if (!ms && !isH && !isF && !isP && !isSym) return;
          if (!ms) {
            ms = { hover: 0, hoverVel: 0, press: 0, pressVel: 0, nudge: 0, nudgeVel: 0, wake: 0, sympathy: 0, focus: 0, cursorX: -1e4, cursorY: -1e4, cursorU: -1, hasCursor: false };
            st.mstate.set(el, ms);
          }
          var hTarget = isH ? 1 : 0, fTarget = isF ? 1 : 0, pTarget = isP ? 1 : 0, sTarget = isSym ? f.series_sympathy : 0;
          if (calm) {
            ms.hover = hTarget; ms.hoverVel = 0;
            ms.press = pTarget; ms.pressVel = 0;
            ms.nudge = 0; ms.nudgeVel = 0;
            ms.wake = 0;
            ms.sympathy = sTarget;
            ms.focus = fTarget;
          } else {
            springStep(ms, 'hover', 'hoverVel', hTarget, f.rebound_stiff, f.rebound_damp, dt, -0.12, 1.45);
            if (Math.abs(ms.hover - hTarget) < 0.002 && Math.abs(ms.hoverVel) < 0.015) { ms.hover = hTarget; ms.hoverVel = 0; }

            springStep(ms, 'press', 'pressVel', pTarget, 340, 28, dt, 0, 1.15);
            if (Math.abs(ms.press - pTarget) < 0.002 && Math.abs(ms.pressVel) < 0.015) { ms.press = pTarget; ms.pressVel = 0; }

            springStep(ms, 'nudge', 'nudgeVel', 0, f.rebound_stiff * 0.85, f.rebound_damp * 0.85, dt, -0.35, 0.65);
            if (Math.abs(ms.nudge) < 0.002 && Math.abs(ms.nudgeVel) < 0.015) { ms.nudge = 0; ms.nudgeVel = 0; }

            if (isH) ms.wake = Math.max(ms.wake, Math.min(1, ms.hover));
            else if (ms.wake > 0.004) ms.wake *= Math.exp(-Math.max(0.5, f.wake_decay) * dt);
            else ms.wake = 0;

            ms.sympathy += (sTarget - ms.sympathy) * Math.min(1, dt * 14);
            if (Math.abs(ms.sympathy - sTarget) < 0.002) ms.sympathy = sTarget;

            ms.focus += (fTarget - ms.focus) * Math.min(1, dt * 16);
            if (Math.abs(ms.focus - fTarget) < 0.002) ms.focus = fTarget;

            if (Math.abs(ms.hover - hTarget) > 0.004 || Math.abs(ms.hoverVel) > 0.02 ||
                Math.abs(ms.press - pTarget) > 0.004 || Math.abs(ms.pressVel) > 0.02 ||
                Math.abs(ms.nudge) > 0.004 || Math.abs(ms.nudgeVel) > 0.02 ||
                ms.wake > 0.008 || Math.abs(ms.sympathy - sTarget) > 0.004 || Math.abs(ms.focus - fTarget) > 0.004) {
              springMoving = true;
            }
          }
          maxVel = Math.max(maxVel, Math.abs(ms.hoverVel), Math.abs(ms.pressVel), Math.abs(ms.nudgeVel));
          if (isH || isF) activeSpring = Math.max(activeSpring, ms.hover, ms.focus);
          maxPress = Math.max(maxPress, ms.press);
          maxWake = Math.max(maxWake, ms.wake);
          maxSymp = Math.max(maxSymp, ms.sympathy);
          maxNudge = Math.max(maxNudge, Math.abs(ms.nudge));
        });
        st.vel = calm ? 0 : maxVel;
        st.spring = activeSpring;

        /* Collect active curve impulse packets (line & flow bidirectional light packets) */
        var impByEl = new Map();
        if (!calm && st.impulses.length) {
          var liveImp = [];
          for (var ii = 0; ii < st.impulses.length; ii++) {
            var im = st.impulses[ii], ip = (ts - im.start) / im.dur;
            if (ip >= 1) continue;
            liveImp.push(im);
            impByEl.set(im.el, { u0: im.u0, dist: ip * 1.15, amp: Math.max(0, 1 - ip) });
          }
          st.impulses = liveImp;
        }

        gl.useProgram(FX.pr);
        gl.bindBuffer(gl.ARRAY_BUFFER, FX.buf);
        gl.enableVertexAttribArray(FX.loc);
        gl.vertexAttribPointer(FX.loc, 2, gl.FLOAT, false, 0, 0);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.uniform2f(FX.u.u_res, M.W, M.H);
        gl.uniform1i(FX.u.u_arcade, arcade);
        var elapsed = calm ? 0 : (ts - st.t0) / 1000;
        var mx = function (x) { return (x - M.vx) * M.sc + M.ox; }, my = function (y) { return (y - M.vy) * M.sc + M.oy; };

        /* Pass 0: Optional optical alignment sightline behind marks & labels (when hovering or focusing in live mode) */
        var guideEl = !calm ? (st.hovered || st.focused) : null, guideAlphaOut = 0;
        if (guideEl) {
          var gArr = st.byEl.get(guideEl), gMs = st.mstate.get(guideEl);
          if (gArr && gArr[0] && gMs) {
            var gIt = gArr[0], gFx = fxByMark[gIt.mark];
            var gVis = Math.max(Math.min(1, Math.max(0, gMs.hover)), gMs.focus * 0.9);
            if (gFx.align_guide > 0.005 && gVis > 0.02 && gIt.mark !== 'flow') {
              guideAlphaOut = gFx.align_guide * gVis;
              var gxL = mx(st.plot.x0), gxR = mx(st.plot.x1), gyT = my(st.plot.y0), gyB = my(st.plot.y1);
              var ancX = mx(gIt.cx), ancY = my(gIt.kind === 0 ? gIt.geo[1] : (gMs.hasCursor && gIt.kind !== 2 ? gMs.cursorY : gIt.cy));
              gl.blendEquation(gl.FUNC_ADD);
              gl.uniform1i(FX.u.u_kind, 6);
              gl.uniform3f(FX.u.u_col, gIt.col[0], gIt.col[1], gIt.col[2]);
              gl.uniform4f(FX.u.u_fx, 0, 0, 0, 0);
              gl.uniform4f(FX.u.u_anim, elapsed, 0, 0, 0);
              gl.uniform4f(FX.u.u_inter, 0, 1, 0, 0);
              gl.uniform4f(FX.u.u_inter2, 0, 0, 0, 0);
              gl.uniform4f(FX.u.u_cursor, -1e4, -1e4, 0, -1);
              gl.uniform4f(FX.u.u_impulse, 0, 0, 0, 1);
              /* Horizontal sightline across plot */
              gl.uniform4f(FX.u.u_box, gxL, ancY - 5 * M.dpr, Math.max(4, gxR - gxL), 10 * M.dpr);
              gl.uniform4f(FX.u.u_geo, gxL, ancY, gxR, ancY);
              gl.uniform4f(FX.u.u_extra, ancX, ancY, guideAlphaOut, M.dpr);
              gl.drawArrays(gl.TRIANGLES, 0, 6);
              /* Bubbles also get a faint vertical crosshair rule */
              if (gIt.kind === 2) {
                gl.uniform4f(FX.u.u_box, ancX - 5 * M.dpr, gyT, 10 * M.dpr, Math.max(4, gyB - gyT));
                gl.uniform4f(FX.u.u_geo, ancX, gyT, ancX, gyB);
                gl.uniform4f(FX.u.u_extra, ancX, ancY, guideAlphaOut * 0.85, M.dpr);
                gl.drawArrays(gl.TRIANGLES, 0, 6);
              }
            }
          }
        }

        /* Pass 1: Marks (bars, lines/flows, bubbles, areas) with per-mark springs, wake, press detent, cursor sheen, sympathy, impulses */
        for (var i = 0; i < st.items.length; i++) {
          var it = st.items[i], f = fxByMark[it.mark];
          /* Keep a stationary pressed rim even when decorative light is off. */
          if (calm && f.calm_mode === 'off' && it.el !== st.pressed) continue;
          var ms = st.mstate.get(it.el);
          var foc = ms ? (ms.hover + ms.nudge) : 0;
          var press = ms ? ms.press : 0;
          var wake = ms ? ms.wake : 0;
          var symp = ms ? (ms.sympathy + Math.abs(ms.nudge) * 0.45) : 0;
          var phOff = calm ? 0 : (it.idx * f.pulse_stagger);
          var hasCur = !calm && ms && ms.hasCursor && (ms.hover > 0.05 || press > 0.05);
          var curX = hasCur ? mx(ms.cursorX) : -1e4, curY = hasCur ? my(ms.cursorY) : -1e4;
          var curSheen = hasCur ? f.cursor_sheen * Math.min(1, Math.max(ms.hover, press)) : 0;
          var curU = (hasCur && it.kind === 1) ? ms.cursorU : -1;
          var imp = impByEl.get(it.el);
          var pad = Math.max(24, (f.bloom * 44 + f.depth * 4.5 + (foc > 0.02 || wake > 0.02 || symp > 0.02 ? 20 : 0)) * M.dpr);
          var gx0, gy0, gw, gh, geo, extra;
          if (it.kind === 0) {
            gx0 = mx(it.geo[0]); gy0 = my(it.geo[1]); gw = it.geo[2] * M.sc; gh = it.geo[3] * M.sc;
            geo = [gx0, gy0, gw, gh]; extra = [it.extra[0] * M.sc, 0, 0, 0];
            gl.uniform4f(FX.u.u_box, gx0 - pad, gy0 - pad, gw + pad * 2, gh + pad * 2);
          } else if (it.kind === 1) {
            var x1 = mx(it.geo[0]), y1 = my(it.geo[1]), x2 = mx(it.geo[2]), y2 = my(it.geo[3]), sw = it.extra[0] * M.sc;
            geo = [x1, y1, x2, y2]; extra = [sw, it.extra[1], it.extra[2], it.extra[3]];
            var bx = Math.min(x1, x2) - sw - pad, by = Math.min(y1, y2) - sw - pad;
            gl.uniform4f(FX.u.u_box, bx, by, Math.abs(x2 - x1) + (sw + pad) * 2, Math.abs(y2 - y1) + (sw + pad) * 2);
          } else if (it.kind === 2) {
            var cx = mx(it.geo[0]), cy = my(it.geo[1]), rr = it.geo[2] * M.sc;
            geo = [cx, cy, rr, 0]; extra = [0, 0, 0, 0];
            gl.uniform4f(FX.u.u_box, cx - rr - pad, cy - rr - pad, (rr + pad) * 2, (rr + pad) * 2);
          } else {
            var ax1 = mx(it.geo[0]), ay1 = my(it.geo[1]), ax2 = mx(it.geo[2]), ay2 = my(it.geo[3]), ab = my(it.extra[0]);
            geo = [ax1, ay1, ax2, ay2]; extra = [ab, 0, 0, 0];
            var abx = Math.min(ax1, ax2) - 4, aby = Math.min(ay1, ay2) - pad;
            gl.uniform4f(FX.u.u_box, abx, aby, Math.abs(ax2 - ax1) + 8, Math.max(10, ab - aby + 4));
          }
          if (it.kind === 1 && it.mark === 'flow' && (i === 0 || st.items[i - 1].el !== it.el)) {
            /* An upper flow ribbon clears lower ribbons' light beneath its core + casing before lighting itself so crossings stay >=3:1. */
            var casePad = fxPolicy('marks_flow_case', 4.2);
            gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.ZERO, gl.ONE_MINUS_SRC_ALPHA);
            gl.uniform1i(FX.u.u_kind, 8);
            for (var fi = i; fi < st.items.length && st.items[fi].el === it.el; fi++) {
              var fit = st.items[fi];
              var fx1 = mx(fit.geo[0]), fy1 = my(fit.geo[1]), fx2 = mx(fit.geo[2]), fy2 = my(fit.geo[3]);
              var fcw = (fit.extra[0] + casePad) * M.sc, fpad = fcw + 4 * M.dpr;
              gl.uniform4f(FX.u.u_box, Math.min(fx1, fx2) - fpad, Math.min(fy1, fy2) - fpad, Math.abs(fx2 - fx1) + fpad * 2, Math.abs(fy2 - fy1) + fpad * 2);
              gl.uniform4f(FX.u.u_geo, fx1, fy1, fx2, fy2);
              gl.uniform4f(FX.u.u_extra, fcw, 0, 0, 0);
              gl.drawArrays(gl.TRIANGLES, 0, 6);
            }
            gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
            gl.uniform4f(FX.u.u_box, bx, by, Math.abs(x2 - x1) + (sw + pad) * 2, Math.abs(y2 - y1) + (sw + pad) * 2);
          }
          if (it.kind === 2) {
            /* A bubble the SVG draws on top of another must not sit under that one's light (the contrast test found
               small dots washed out inside big bubbles): clear the light under its own disc, then light it. */
            gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.ZERO, gl.ONE_MINUS_SRC_ALPHA);
            gl.uniform1i(FX.u.u_kind, 7); gl.uniform4f(FX.u.u_geo, geo[0], geo[1], geo[2], 0);
            gl.drawArrays(gl.TRIANGLES, 0, 6);
            gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
          }
          gl.blendEquation(it.kind === 1 || it.kind === 3 ? gl.MAX : gl.FUNC_ADD);
          gl.uniform1i(FX.u.u_kind, it.kind);
          gl.uniform4f(FX.u.u_geo, geo[0], geo[1], geo[2], geo[3]);
          gl.uniform4f(FX.u.u_extra, extra[0], extra[1], extra[2], extra[3]);
          gl.uniform3f(FX.u.u_col, it.col[0], it.col[1], it.col[2]);
          gl.uniform4f(FX.u.u_fx, f.bloom, f.depth * M.dpr, f.bevel, f.glass_alpha);
          gl.uniform4f(FX.u.u_anim, elapsed, calm ? 0 : f.pulse_hz, calm ? 0 : f.pulse_amp, calm ? 0 : f.trail_speed);
          gl.uniform4f(FX.u.u_inter, f.trail_len, calm ? 1 : f.hover_swell, foc, 0);
          gl.uniform4f(FX.u.u_inter2, press, wake, symp, phOff);
          gl.uniform4f(FX.u.u_cursor, curX, curY, curSheen, curU);
          gl.uniform4f(FX.u.u_impulse, imp ? imp.u0 : 0, imp ? imp.dist : 0, imp ? imp.amp : 0, calm ? 1 : f.press_dip);
          gl.drawArrays(gl.TRIANGLES, 0, 6);
        }

        /* Pass 2: Dedicated Keyboard Focus Frame (distinct from mouse hover, works even while hovering another mark) */
        if (st.focused) {
          var fArr = st.byEl.get(st.focused), fMs = st.mstate.get(st.focused);
          if (fArr && fArr[0] && fMs && fMs.focus > 0.02) {
            var fIt = fArr[0], fFx = fxByMark[fIt.mark];
            if (fFx.focus_ring > 0.01) {   /* under Calm too, drawn still: focus is a meaning, not decoration (guard G05) */
              var fStr = fFx.focus_ring * fMs.focus;
              gl.blendEquation(gl.FUNC_ADD);
              gl.uniform1i(FX.u.u_kind, 5);
              gl.uniform3f(FX.u.u_col, fIt.col[0], fIt.col[1], fIt.col[2]);
              gl.uniform4f(FX.u.u_fx, 0, 0, 0, 0);
              gl.uniform4f(FX.u.u_anim, elapsed, 0, 0, 0);
              gl.uniform4f(FX.u.u_inter, 0, 1, 0, 0);
              gl.uniform4f(FX.u.u_inter2, 0, 0, 0, 0);
              gl.uniform4f(FX.u.u_cursor, -1e4, -1e4, 0, -1);
              gl.uniform4f(FX.u.u_impulse, 0, 0, 0, 1);
              if (fIt.kind === 0) {
                var fx0 = mx(fIt.geo[0]), fy0 = my(fIt.geo[1]), fw = fIt.geo[2] * M.sc, fh = fIt.geo[3] * M.sc, fp = 16 * M.dpr;
                gl.uniform4f(FX.u.u_box, fx0 - fp, fy0 - fp, fw + fp * 2, fh + fp * 2);
                gl.uniform4f(FX.u.u_geo, fx0, fy0, fw, fh);
                gl.uniform4f(FX.u.u_extra, 0, fStr, calm ? 1 : 0, M.dpr);
                gl.drawArrays(gl.TRIANGLES, 0, 6);
              } else if (fIt.kind === 2) {
                var fcx = mx(fIt.geo[0]), fcy = my(fIt.geo[1]), fr = fIt.geo[2] * M.sc, fcp = 18 * M.dpr;
                gl.uniform4f(FX.u.u_box, fcx - fr - fcp, fcy - fr - fcp, (fr + fcp) * 2, (fr + fcp) * 2);
                gl.uniform4f(FX.u.u_geo, fcx, fcy, fr, 0);
                gl.uniform4f(FX.u.u_extra, 1, fStr, calm ? 1 : 0, M.dpr);
                gl.drawArrays(gl.TRIANGLES, 0, 6);
              } else {
                var firstSeg = fArr[0], lastSeg = fArr[fArr.length - 1], bp = 16 * M.dpr;
                [[mx(firstSeg.geo[0]), my(firstSeg.geo[1])], [mx(lastSeg.geo[2]), my(lastSeg.geo[3])]].forEach(function (pt) {
                  gl.uniform4f(FX.u.u_box, pt[0] - bp, pt[1] - bp, bp * 2, bp * 2);
                  gl.uniform4f(FX.u.u_geo, pt[0], pt[1], 0, 0);
                  gl.uniform4f(FX.u.u_extra, 2, fStr, calm ? 1 : 0, M.dpr);
                  gl.drawArrays(gl.TRIANGLES, 0, 6);
                });
              }
            }
          }
        }

        /* Pass 3: Pointer-originated primary, harmonic-echo, and press-charge ripples */
        if (!calm && st.ripples.length) {
          var liveR = [];
          for (i = 0; i < st.ripples.length; i++) {
            var rp = st.ripples[i], prog = (ts - rp.start) / rp.dur;
            if (prog >= 1) continue;
            liveR.push(rp);
            if (prog < 0) continue;   /* delayed harmonic echo not started yet */
            var rcx = mx(rp.cx), rcy = my(rp.cy), r0 = rp.r0 * M.sc, r1 = Math.min(rp.r1 * M.sc, r0 + 40 * M.dpr); // G09 limits travel in CSS pixels after viewBox scaling
            var rpad = r1 + 14 * M.dpr;
            gl.blendEquation(gl.FUNC_ADD);
            gl.uniform1i(FX.u.u_kind, 4);
            gl.uniform4f(FX.u.u_box, rcx - rpad, rcy - rpad, rpad * 2, rpad * 2);
            gl.uniform4f(FX.u.u_geo, rcx, rcy, r0, r1);
            gl.uniform4f(FX.u.u_extra, rp.mode || 0, 0, 0, 0);
            gl.uniform3f(FX.u.u_col, rp.col[0], rp.col[1], rp.col[2]);
            gl.uniform4f(FX.u.u_fx, 0, 0, 0, 0);
            gl.uniform4f(FX.u.u_anim, elapsed, 0, 0, 0);
            gl.uniform4f(FX.u.u_inter, 0, 1, 0, prog);
            gl.uniform4f(FX.u.u_inter2, 0, 0, 0, 0);
            gl.uniform4f(FX.u.u_cursor, -1e4, -1e4, 0, -1);
            gl.uniform4f(FX.u.u_impulse, 0, 0, 0, 1);
            gl.drawArrays(gl.TRIANGLES, 0, 6);
          }
          st.ripples = liveR;
        }
        gl.blendEquation(gl.FUNC_ADD);
        var c2 = st.ctx;
        c2.globalCompositeOperation = 'copy'; c2.drawImage(FX.cv, 0, 0);
        c2.globalCompositeOperation = 'destination-out';
        var pad = fxPolicy('marks_label_pad', 2);
        /* rounded, with a soft edge, so a cut under a label reads as a quiet plate rather than a hole */
        c2.shadowColor = '#000'; c2.shadowBlur = 3 * M.dpr;
        var sr0 = svg.getBoundingClientRect();
        st.texts.forEach(function (t) {
          if (!t.isConnected) return;
          var b = t.getBoundingClientRect(); if (!(b.width > 0 && b.height > 0)) return;
          var rx = (b.left - sr0.left - pad) * M.dpr, ry = (b.top - sr0.top - pad) * M.dpr, rw = (b.width + pad * 2) * M.dpr, rh = (b.height + pad * 2) * M.dpr;
          c2.beginPath(); if (c2.roundRect) c2.roundRect(rx, ry, rw, rh, Math.min(rh / 2, 4 * M.dpr)); else c2.rect(rx, ry, rw, rh); c2.fill();
        });
        c2.shadowBlur = 0;
        var seamCut = fxPolicy('marks_seam_cut', 2.6);
        if (seamCut > 0) {
          c2.beginPath();
          for (i = 0; i < st.items.length; i++) {
            var ait = st.items[i];
            if (ait.kind !== 3) continue;
            c2.moveTo(mx(ait.geo[0]), my(ait.geo[1]));
            c2.lineTo(mx(ait.geo[2]), my(ait.geo[3]));
          }
          c2.lineWidth = seamCut * M.dpr; c2.lineCap = 'round'; c2.lineJoin = 'round';
          c2.stroke();
        }
        c2.globalCompositeOperation = 'source-over';
        st.frames++;
        st.lastGuideAlpha = guideAlphaOut;
        st.lastMetrics = { maxPress: maxPress, maxWake: maxWake, maxSymp: maxSymp, maxNudge: maxNudge };
        svg.dataset.gpuMarks = calm ? 'calm-static' : (st.look + '-webgl2');
        st.cv.dataset.look = st.look;
        st.cv.dataset.mode = calm ? 'calm-static' : 'live';
        var vr = svg.getBoundingClientRect(), vw = root.innerWidth || 1e9, vh = root.innerHeight || 1e9;
        st.visible = vr.bottom > 0 && vr.right > 0 && vr.top < vh && vr.left < vw;   /* asked every frame; the observer only wakes a chart that comes back */
        var focusOrb = !calm && arcade && !!st.focused;
        var keepRunning = !calm && st.visible && !d.hidden && (anyMotion || springMoving || focusOrb || st.ripples.length > 0 || st.impulses.length > 0 || st.nudges.length > 0);
        if (keepRunning && typeof root.requestAnimationFrame === 'function') {
          st.animating = true;
          st.raf = root.requestAnimationFrame(drawFrame);
        } else {
          st.animating = false;
          st.raf = 0;
        }
      }

      st.wake = function () {
        if (st.raf) { root.cancelAnimationFrame(st.raf); st.raf = 0; }
        drawFrame(now());
      };
      st.syncMode = function () {
        if (st.raf) { root.cancelAnimationFrame(st.raf); st.raf = 0; }
        st.animating = false;
        drawFrame(now());
      };
      st.inspect = function () {
        var wakes = 0, symps = 0, nudged = 0, maxH = 0, maxP = 0, maxW = 0, maxS = 0, maxN = 0;
        st.mstate.forEach(function (m) {
          if (m.wake > 0.02) wakes++;
          if (m.sympathy > 0.02) symps++;
          if (Math.abs(m.nudge) > 0.01) nudged++;
          if (m.hover > maxH) maxH = m.hover;
          if (m.press > maxP) maxP = m.press;
          if (m.wake > maxW) maxW = m.wake;
          if (m.sympathy > maxS) maxS = m.sympathy;
          if (Math.abs(m.nudge) > maxN) maxN = Math.abs(m.nudge);
        });
        return {
          look: st.look, calm: E.isCalm(), animating: st.animating, mode: svg.dataset.gpuMarks || '',
          hovered: !!st.hovered, focused: !!st.focused, pressed: !!st.pressed, legendCat: st.legendCat,
          ripples: st.ripples.length, impulses: st.impulses.length, pendingNudges: st.nudges.length, firedReleases: st.fired.releases, firedRipples: st.fired.ripples, firedImpulses: st.fired.impulses,
          wakes: wakes, symps: symps, nudged: nudged,
          maxHover: +maxH.toFixed(3), maxPress: +maxP.toFixed(3), maxWake: +maxW.toFixed(3),
          maxSympathy: +maxS.toFixed(3), maxNudge: +maxN.toFixed(3),
          guideAlpha: +(st.lastGuideAlpha || 0).toFixed(3)
        };
      };
      st.syncMode();
      return { ok: true, count: items.length, look: st.look, canvas: st.cv, state: st };
    } catch (e) {
      E.hold('marks', 'webgl2', String(e && e.message || e));
      E.marks.detach(svg);
      svg.dataset.gpuMarks = 'fallback';
      return { ok: false, fallback: true, reason: String(e && e.message || e) };
    }
  };
  E.marks.detach = function (svg) {
    var st = svg && svg.__derpyGpuMarks;
    if (!st) return;
    if (st.raf && root.cancelAnimationFrame) root.cancelAnimationFrame(st.raf);
    if (st.obs) st.obs.disconnect();
    if (st.mq && st.mqH && st.mq.removeEventListener) st.mq.removeEventListener('change', st.mqH);
    (st.mqc || []).forEach(function (m) { if (m.removeEventListener) m.removeEventListener('change', st.mqcH); });
    if (st.io) st.io.disconnect();
    if (st.ro) st.ro.disconnect();
    if (st.mo) st.mo.disconnect();
    var at = FX_LIVE.indexOf(svg); if (at >= 0) FX_LIVE.splice(at, 1);
    (st.listeners || []).forEach(function (l) { l[0].removeEventListener(l[1], l[2], true); l[0].removeEventListener(l[1], l[2]); });
    if (st.cv && st.cv.parentNode) st.cv.parentNode.removeChild(st.cv);
    delete svg.__derpyGpuMarks;
  };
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
      return { job: job, engine: r.engine, label: r.label, why: E.why_pick(job, big), options: E.engines(job).map(function (x) { return { engine: x.engine, label: x.label, what: x.what, source: x.source, ok: usable(x), why: E.held[job + ':' + x.engine] || (needsMet(x) ? '' : lacks(x)), picked: E.picks[job] === x.engine }; }) };
    });
  };
  E.maxRows = function () { return +(E.tier && E.tier.max_rows) || 100000; };
  E.maxDots = function () { return +(E.tier && E.tier.max_dots) || 100000; };
  E.IX = IX;

  root.DERPY_ENGINES = E;
  if (root.document) E.detect();   /* a page finds out at once; node tests call detect() themselves */
  if (typeof module === 'object' && module.exports) module.exports = E;
})(typeof window !== 'undefined' ? window : globalThis);
