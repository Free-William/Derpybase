// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Loads engine.wasm and hands it the rows. Used by the page and by test_engine.js (node), so both run one path.
(function (root) {
  'use strict';
  const num = v => +v;
  function rgb(hex) { const h = hex.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
  function packRGB(hex) { const [r, g, b] = rgb(hex); return (r | (g << 8) | (b << 16) | (255 << 24)) >>> 0; }

  async function boot(bytes, R) {
    const { instance } = await WebAssembly.instantiate(bytes, {});
    const E = instance.exports, mem = E.memory;
    const V = (T, ptr, n) => new T(mem.buffer, ptr >>> 0, n);   // pointers past 2 GB come back from wasm as negative i32
    const dx = R.dx, st = R.settings, groups = R.groups.map(g => g.group), cty = R.counties, ages = R.ages;
    const ND = dx.length, NS = st.length, NG = groups.length, NC = cty.length, PPC = 6;
    const sIdx = Object.fromEntries(st.map((s, i) => [s.setting, i])), dIdx = Object.fromEntries(dx.map((d, i) => [d.dx, i]));
    const NPROV = E.wb_dims(ND, NS, NG, NC, PPC, ages.length, sIdx.home, sIdx.clinic);
    if (!NPROV) throw new Error('rows are bigger than the engine allows (64 conditions, 16 places, 16 groups, 32 counties)');
    const put = (k, arr) => { const a = V(Float32Array, E.wb_cfgf(k), arr.length); a.set(arr); };
    put(0, dx.map(d => num(d.weight))); put(1, dx.map(d => num(d.age))); put(2, dx.map(d => num(d.spread)));
    put(3, dx.map(d => num(d.chronic))); put(16, dx.map(d => num(d.winter || 0))); put(17, dx.map(d => num(d.from_day || 0)));
    V(Uint8Array, E.wb_cfgb(0), ND).set(dx.map(d => groups.indexOf(d.group)));
    const cIdx = Object.fromEntries(cty.map((c, i) => [c.county, i]));
    V(Uint8Array, E.wb_cfgb(1), cty.length).set(cty.map(c => { const h = cIdx[c.hub || c.county]; if (h == null) throw new Error('county hub is not a county: ' + c.hub); return h; }));
    const cm = new Float32Array(64 * 64).fill(1);
    for (const r of R.comorbid) { const a = dIdx[r.a], b = dIdx[r.b]; if (a == null || b == null) throw new Error('comorbid row names an unknown condition: ' + r.a + ' ' + r.b); cm[a * 64 + b] = cm[b * 64 + a] = num(r.lift); }
    put(4, cm);
    const tr = new Float32Array(16 * 16 * 16);
    for (let g = 0; g < NG; g++) for (const r of R.transitions) {
      if (r.group && r.group !== groups[g]) continue;
      const a = sIdx[r.from], b = sIdx[r.to]; if (a == null || b == null) throw new Error('transition names an unknown place: ' + r.from + ' ' + r.to);
      tr[(g * 16 + a) * 16 + b] += num(r.weight);
    }
    put(5, tr);
    put(6, st.map(s => num(s.cost))); put(7, st.map(s => num(s.los))); put(8, st.map(s => num(s.los_var)));
    put(9, st.map(s => num(s.death))); put(15, st.map(s => num(s.daily))); put(18, st.map(s => num(s.regional || 0)));
    put(10, cty.map(c => num(c.weight)));
    put(11, ages.map(a => num(a.weight))); put(12, ages.map(a => num(a.lo))); put(13, ages.map(a => num(a.hi)));
    const P = new Float32Array(32);
    for (const r of R.params) {
      let v = r.value;
      if (/^dx:/.test(v)) v = dIdx[v.slice(3)]; else if (/^setting:/.test(v)) v = sIdx[v.slice(8)];
      if (v == null || isNaN(+v)) throw new Error('param ' + r.name + ' has no value');
      P[+r.idx] = +v;
    }
    put(14, P);
    const kinds = R.facilities.map(k => k.kind), kIdx = Object.fromEntries(kinds.map((k, i) => [k, i]));
    if (kinds.length > 16) throw new Error('more than 16 facility kinds');
    V(Uint8Array, E.wb_cfgb(2), NS).set(st.map(s => { if (!s.facility) return 255; const k = kIdx[s.facility]; if (k == null) throw new Error('setting ' + s.setting + ' names an unknown facility kind ' + s.facility); return k; }));
    V(Uint8Array, E.wb_cfgb(3), kinds.length).set(R.facilities.map(k => num(k.per_county)));
    V(Uint8Array, E.wb_cfgb(4), kinds.length).set(R.facilities.map(k => Math.min(6, num(k.hub_count))));
    V(Uint8Array, E.wb_cfgb(5), kinds.length).set(R.facilities.map(k => Math.min(8, num(k.roster))));
    V(Uint8Array, E.wb_cfgb(7), NS).set(st.map(s => num(s.bed || 0)));
    const spec = [...new Set(R.specialties.map(r => r.specialty))];
    if (spec.length > 32) throw new Error('more than 32 specialties');
    const specRow = spec.map(n => R.specialties.find(r => r.specialty === n));
    V(Uint8Array, E.wb_cfgb(6), spec.length).set(specRow.map(r => num(r.primary)));
    const sw = new Float32Array(16 * 16 * 32);
    for (const r of R.specialties) {
      const si = sIdx[r.setting]; if (si == null) throw new Error('specialty row names an unknown setting: ' + r.setting);
      const gs = r.group === '*' ? groups.map((_, g) => g) : [groups.indexOf(r.group)];
      if (gs[0] < 0) throw new Error('specialty row names an unknown group: ' + r.group);
      for (const g of gs) sw[(si * 16 + g) * 32 + spec.indexOf(r.specialty)] += num(r.weight);
    }
    put(19, sw);
    if (sIdx.ed != null) E.wb_seted(sIdx.ed);
    V(Float32Array, E.wb_sscale(), R.sheet_stats.length).set(R.sheet_stats.map(r => num(r.scale)));
    // CMS-HCC V28 risk score
    const HF = R.hcc_factors, hccs = HF.filter(r => r.segment === 'aged' && r.kind === 'disease').map(r => r.key);
    const hIdx = Object.fromEntries(hccs.map((h, i) => [h, i])), segs = ['aged', 'disabled'];
    const bands = [...new Set(HF.filter(r => r.kind === 'demo').map(r => r.key2))], inters = HF.filter(r => r.segment === 'disabled' && r.kind === 'inter');
    if (hccs.length > 32 || inters.length > 32 || bands.length > 16) throw new Error('more HCCs, interactions or age bands than the engine holds');
    const hf = V(Float32Array, E.wb_hccf(), 512), hu = V(Uint32Array, E.wb_hccu(), 64); hf.fill(0); hu.fill(0);
    for (const r of HF) {
      const sg = segs.indexOf(r.segment), v = num(r.coefficient); if (sg < 0) throw new Error('hcc factor segment unknown: ' + r.segment);
      if (r.kind === 'disease') hf[sg * 32 + hIdx[r.key]] = v;
      else if (r.kind === 'inter') { const i = inters.findIndex(x => x.key === r.key && x.key2 === r.key2); if (i < 0) throw new Error('aged interaction missing from disabled list: ' + r.label); hf[64 + sg * 32 + i] = v; }
      else if (r.kind === 'count') { const n = parseInt(r.key.replace('>=', ''), 10); for (let k = n; k < (r.key.startsWith('>=') ? 16 : n + 1); k++) hf[128 + sg * 16 + k] = v; }
      else if (r.kind === 'demo') hf[176 + sg * 32 + (r.key === 'Female' ? 0 : 16) + bands.indexOf(r.key2)] = v;
    }
    bands.forEach((b, i) => { hf[160 + i] = b.startsWith('>=') ? num(b.slice(2)) : num(b.split('-')[0]); });
    inters.forEach((r, i) => { hu[32 + i] = hIdx[r.key] | (hIdx[r.key2] << 8); });
    for (const r of R.hcc_hier) { const a = hIdx[r.hcc], b = hIdx[r.excludes]; if (a == null || b == null) throw new Error('hierarchy names an HCC not used: ' + r.hcc + '>' + r.excludes); hu[a] |= 1 << b; }
    const dxH = new Uint8Array(ND).fill(255);
    for (const r of R.hcc_codes) { const d = dIdx[r.dx]; if (d == null) throw new Error('hcc code row names an unknown condition: ' + r.dx); if (r.hcc) { if (hIdx[r.hcc] == null) throw new Error('HCC ' + r.hcc + ' has no factors'); dxH[d] = hIdx[r.hcc]; } }
    V(Uint8Array, E.wb_cfgb(8), ND).set(dxH);
    V(Uint8Array, E.wb_cfgb(9), NS).set(st.map(s => num(s.risk_ok)));
    E.wb_hccdims(hccs.length, inters.length, bands.length);
    const hcc = { hccs, hIdx, bands, inters, segs, codes: Object.fromEntries(R.hcc_codes.map(r => [r.dx, r])), dis: hccs.map(h => HF.find(r => r.kind === 'disease' && r.key === h)) };
    const filterPtr = E.wb_alloc(2 * 64 + 16) >>> 0;
    const base = E.wb_mark();
    const provSet = new Uint8Array(NPROV);
    for (let v = 0; v < NPROV; v++) provSet[v] = Math.floor(v / (NC * PPC));
    const allMask = ND === 64 ? (1n << 64n) - 1n : (1n << BigInt(ND)) - 1n;

    const W = { E, mem, V, ND, NS, NG, NC, PPC, NPROV, sIdx, dIdx, groups, base, packRGB, rgb, days: P[0], kinds, spec, specRow, hcc };
    W.who = c => { E.wb_who(c); const o = V(Uint32Array, E.wb_whoptr(), 8); return { fac: o[0], spec: o[1], k: o[2], doc: o[3], kind: o[4] }; };
    W.raf = (p, yr) => {
      const t = E.wb_raf(p, yr); if (t < 0) return null;
      const d = V(Float32Array, E.wb_rafd(), 8), m = V(Uint32Array, E.wb_rafm(), 4);
      const bits = x => hcc.hccs.filter((_, i) => (x >>> i) & 1);
      return { total: t, demo: d[0], disease: d[1], inter: d[2], count: d[3], n: d[4], seg: hcc.segs[d[5]], age: d[6], coded: bits(m[0]), paid: bits(m[1]), trumped: bits(m[0] & ~m[1]), inters: hcc.inters.filter((_, i) => (m[2] >>> i) & 1) };
    };
    W.unDoc = d => ({ fac: Math.floor(d / 256), spec: Math.floor(d / 8) % 32, k: d % 8 });
    W.unFac = f => ({ kind: Math.floor(f / (NC * PPC)), cty: Math.floor(f / PPC) % NC, slot: f % PPC });

    // single-pass generation: allocates patient/plane arrays once, then streams claims into 65,536-claim SoA blocks
    W.generate = async function (robots, seed, onProgress, chunk) {
      chunk = chunk || 24576;
      E.wb_release(base);
      const t0 = now();
      if (!E.wb_begin(robots, 0, seed)) throw new Error('not enough memory in this tab for ' + robots.toLocaleString() + ' patients');
      let at = 0;
      for (let p = 0; p < robots; p += chunk) {
        at = E.wb_fill(p, Math.min(robots, p + chunk), at) >>> 0;
        if (at === 0xFFFFFFFF) throw new Error('not enough memory in this tab for ' + robots.toLocaleString() + ' patients');
        if (onProgress) await onProgress('fill', p + chunk, robots, at);
      }
      const t1 = now();
      E.wb_transpose();
      const t2 = now();
      W.np = robots; W.ncl = at; W.seed = seed;
      W.timing = { count: 0, fill: t1 - t0, transpose: t2 - t1, total: t2 - t0 };
      return W;
    };

    const _f32 = new Float32Array(1), _u32 = new Uint32Array(_f32.buffer);
    const unpack10b = (hi, plo) => {
      const top = hi >>> 25, re = (top >>> 1) & 31;
      if (!re) return 0;
      _u32[0] = (((top & 64) << 25) | ((re + 120) << 23) | ((top & 1) << 22) | (plo << 6)) >>> 0;
      return _f32[0];
    };

    W.col = (k, T, n) => V(T, E.wb_col(k), n);
    W.cols = function () {
      const n = W.ncl, np = W.np;
      const first = W.col(10, Uint32Array, np + 1);
      const info0 = W.col(12, Uint32Array, np);
      const info1 = W.col(13, Uint32Array, np);
      const ppaid = W.col(18, Float32Array, np);
      const y = W.col(19, BigUint64Array, np);
      const attr = W.col(35, Uint32Array, np);
      const cbase = E.wb_cbase() >>> 0;
      const bstride = E.wb_bstride() >>> 0;
      const cmode = E.wb_cmode() >>> 0;
      const U32 = new Uint32Array(mem.buffer);
      const F32 = cmode === 12 ? new Float32Array(mem.buffer) : null;
      const cb4 = cbase / 4, bs4 = bstride / 4;
      const loAt = c => U32[cb4 + (c >>> 16) * bs4 + (c & 65535)];
      const hiAt = c => U32[cb4 + (c >>> 16) * bs4 + 65536 + (c & 65535)];
      const paidAt = cmode === 10
        ? c => { const off = c & 65535, w = U32[cb4 + (c >>> 16) * bs4 + 131072 + (off >>> 1)]; return unpack10b(hiAt(c), (off & 1) ? (w >>> 16) : (w & 0xFFFF)); }
        : c => F32[cb4 + (c >>> 16) * bs4 + 131072 + (c & 65535)];
      const mkArr = (len, fn) => new Proxy({ length: len }, {
        get(t, k) {
          if (k === 'length') return len;
          if (typeof k === 'string') { const i = +k; if (i >= 0 && i < len) return fn(i); }
          return t[k];
        }
      });
      // O(1) sequential + O(log NP) random lookup for claim -> patient
      let lp = 0;
      const patAt = c => {
        if (c >= first[lp] && c < first[lp + 1]) return lp;
        if (lp + 1 < np && c >= first[lp + 1] && c < first[lp + 2]) return ++lp;
        let lo = 0, hi = np;
        while (lo + 1 < hi) { const mid = (lo + hi) >>> 1; if (first[mid] <= c) lo = mid; else hi = mid; }
        return (lp = lo);
      };
      // 1-patient cache for rare reconstructed planes (h, a, and k when has_held=1)
      let plP = -1, plK = 0n, plH = 0n, plA = 0n;
      const loadPl = p => {
        if (plP === p) return;
        E.wb_pplanes(p);
        const o = new Uint32Array(mem.buffer, E.wb_pplanes_ptr() >>> 0, 8);
        plK = BigInt(o[2]) | (BigInt(o[3]) << 32n);
        plH = BigInt(o[4]) | (BigInt(o[5]) << 32n);
        plA = BigInt(o[6]) | (BigInt(o[7]) << 32n);
        plP = p;
      };
      return {
        pat: mkArr(n, patAt),
        day: mkArr(n, c => loAt(c) & 0xFFF),
        dx1: mkArr(n, c => loAt(c) >>> 26),
        dx2: mkArr(n, c => { const v = (hiAt(c) >>> 11) & 0x7F; return v >= 64 ? 255 : v; }),
        dx3: mkArr(n, c => { const v = (hiAt(c) >>> 18) & 0x7F; return v >= 64 ? 255 : v; }),
        set: mkArr(n, c => provSet[hiAt(c) & 0x7FF]),
        prov: mkArr(n, c => hiAt(c) & 0x7FF),
        paid: mkArr(n, paidAt),
        los: mkArr(n, c => (loAt(c) >>> 18) & 0xFF),
        flag: mkArr(n, c => (loAt(c) >>> 12) & 0x3F),
        first,
        pn: mkArr(np, p => first[p + 1] - first[p]),
        age: mkArr(np, p => (info0[p] >>> 24) & 0x7F),
        sex: mkArr(np, p => info0[p] >>> 31),
        cty: mkArr(np, p => (info1[p] >>> 13) & 0x1F),
        start: mkArr(np, p => info0[p] & 0xFFF),
        end: mkArr(np, p => (info0[p] >>> 12) & 0xFFF),
        dead: mkArr(np, p => { const v = info1[p] & 0x1FFF; return v === 4096 ? 0xFFFF : v; }),
        ppaid, y,
        k: mkArr(np, p => {
          const i1 = info1[p];
          if (!((i1 >>> 27) & 1)) return y[p];
          if (!((i1 >>> 26) & 1)) return allMask;
          loadPl(p); return plK;
        }),
        h: mkArr(np, p => {
          if (!((info1[p] >>> 26) & 1)) return 0n;
          loadPl(p); return plH;
        }),
        a: mkArr(np, p => { loadPl(p); return plA; }),
        attr,
        astep: mkArr(np, p => (info1[p] >>> 18) & 3)
      };
    };
    W.outU = n => V(Uint32Array, E.wb_outu(), n);
    W.outF = n => V(Float32Array, E.wb_outf(), n);
    W.filter = function (terms) {
      const d = V(Uint8Array, filterPtr, 64), w = V(Uint8Array, filterPtr + 64, 64);
      terms.forEach((t, i) => { d[i] = t.dx; w[i] = t.want ? 1 : 0; });
      E.wb_filter(terms.length, filterPtr, filterPtr + 64);
      const u = W.outU(4); return { yes: u[0], no: u[1], unknown: u[2], held: u[3] };
    };
    return W;
  }
  const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());
  // a journey dot's position: engine.c dotpos() and the vertex shader in wreck.js (DOT_VS) are this function line for
  // line; the engine test checks the engine against it
  function dotPos(u, transit, fx, fy, fu, seat, nd, from, sp, cen) {
    const rad = sp[nd] * Math.sqrt(seat + 0.5), hi = Math.floor(seat / 1024), f = hi * 0.13319552 + (seat - hi * 1024) * 0.38196601, ang = 6.2831853 * (f - Math.floor(f));
    const tx = cen[nd * 2] + rad * Math.cos(ang), ty = cen[nd * 2 + 1] + rad * Math.sin(ang), dur = from === 255 ? transit * 0.5 : transit;
    if (fu < -1 || u < fu || u - fu >= dur) return [tx, ty];
    let s = (u - fu) / dur; s = s < 0.5 ? 2 * s * s : 1 - (-2 * s + 2) * (-2 * s + 2) / 2;
    let cx, cy;
    if (from === 255) { cx = (fx + tx) / 2; cy = (fy + ty) / 2; }
    else {
      const ax = cen[from * 2], ay = cen[from * 2 + 1], bx = cen[nd * 2], by = cen[nd * 2 + 1], dx = bx - ax, dy = by - ay, bend = (Math.sqrt(dx * dx + dy * dy) + 1e-3) * 0.3;
      cx = (ax + bx) / 2; cy = (ay + by) / 2;
      if (Math.abs(dx) < 0.35 * Math.abs(dy)) cx += (dy > 0 ? 1 : -1) * bend * 0.7;
      else if (bx < ax) cy = Math.max(ay, by) + bend;
      else cy = Math.min(ay, by) - bend * 0.55;
    }
    const m = 1 - s;
    return [m * m * fx + 2 * m * s * cx + s * s * tx, m * m * fy + 2 * m * s * cy + s * s * ty];
  }
  const api = { boot, packRGB, rgb, dotPos };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.WB = api;
})(typeof window !== 'undefined' ? window : globalThis);
