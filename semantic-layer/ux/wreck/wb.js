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
    // who is on a claim: facilities.csv kinds, specialties.csv weights (rows for one condition group add to the '*' rows)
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
    // CMS-HCC V28 risk score, all from rows/hcc_*.csv (hcc_rows.py): HCC index = order of the aged disease rows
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
    const base = E.wb_mark();
    const W = { E, mem, V, ND, NS, NG, NC, PPC, NPROV, sIdx, dIdx, groups, base, packRGB, rgb, days: P[0], kinds, spec, specRow, hcc };
    // what wb_who(c) said about claim c: facility key, specialty, roster slot, doctor key, facility kind
    W.who = c => { E.wb_who(c); const o = V(Uint32Array, E.wb_whoptr(), 8); return { fac: o[0], spec: o[1], k: o[2], doc: o[3], kind: o[4] }; };
    // risk score of robot p for calendar year yr (0 = 2016): total, parts and which HCCs; null when not scored (under 18)
    W.raf = (p, yr) => {
      const t = E.wb_raf(p, yr); if (t < 0) return null;
      const d = V(Float32Array, E.wb_rafd(), 8), m = V(Uint32Array, E.wb_rafm(), 4);
      const bits = x => hcc.hccs.filter((_, i) => (x >>> i) & 1);
      return { total: t, demo: d[0], disease: d[1], inter: d[2], count: d[3], n: d[4], seg: hcc.segs[d[5]], age: d[6], coded: bits(m[0]), paid: bits(m[1]), trumped: bits(m[0] & ~m[1]), inters: hcc.inters.filter((_, i) => (m[2] >>> i) & 1) };
    };
    W.unDoc = d => ({ fac: Math.floor(d / 256), spec: Math.floor(d / 8) % 32, k: d % 8 });
    W.unFac = f => ({ kind: Math.floor(f / (NC * PPC)), cty: Math.floor(f / PPC) % NC, slot: f % PPC });

    // two passes: count every robot's lines, size the columns once, then fill; yields between chunks for a progress bar
    W.generate = async function (robots, seed, onProgress, chunk) {
      chunk = chunk || 25000;
      E.wb_release(base);
      const t0 = now(); let ncl = 0;
      for (let p = 0; p < robots; p += chunk) { ncl += E.wb_count(p, Math.min(robots, p + chunk), seed); if (onProgress) await onProgress('count', p + chunk, robots, ncl); }
      const t1 = now();
      if (!E.wb_begin(robots, ncl, seed)) throw new Error('not enough memory in this tab for ' + robots.toLocaleString() + ' robots');
      let at = 0;
      for (let p = 0; p < robots; p += chunk) { at = E.wb_fill(p, Math.min(robots, p + chunk), at); if (onProgress) await onProgress('fill', p + chunk, robots, at); }
      if (at !== ncl) throw new Error('fill wrote ' + at + ' lines, count said ' + ncl);
      const t2 = now(); E.wb_transpose(); const t3 = now();
      W.np = robots; W.ncl = ncl; W.seed = seed;
      W.timing = { count: t1 - t0, fill: t2 - t1, transpose: t3 - t2, total: t3 - t0 };
      return W;
    };
    W.col = (k, T, n) => V(T, E.wb_col(k), n);
    W.cols = function () {
      const n = W.ncl, np = W.np;
      return {
        pat: W.col(0, Uint32Array, n), day: W.col(1, Uint16Array, n), dx1: W.col(2, Uint8Array, n), dx2: W.col(3, Uint8Array, n),
        dx3: W.col(4, Uint8Array, n), set: W.col(5, Uint8Array, n), prov: W.col(6, Uint16Array, n), paid: W.col(7, Float32Array, n),
        los: W.col(8, Uint8Array, n), flag: W.col(9, Uint8Array, n),
        first: W.col(10, Uint32Array, np + 1), pn: W.col(11, Uint16Array, np), age: W.col(12, Uint8Array, np), sex: W.col(13, Uint8Array, np),
        cty: W.col(14, Uint8Array, np), start: W.col(15, Uint16Array, np), end: W.col(16, Uint16Array, np), dead: W.col(17, Uint16Array, np),
        ppaid: W.col(18, Float32Array, np), y: W.col(19, BigUint64Array, np), k: W.col(20, BigUint64Array, np), h: W.col(21, BigUint64Array, np),
        a: W.col(22, BigUint64Array, np), m1: W.col(23, BigUint64Array, np), cond: W.col(24, Uint8Array, np * 6), onset: W.col(25, Uint16Array, np * 6),
        attr: W.col(35, Uint32Array, np), astep: W.col(36, Uint8Array, np)
      };
    };
    W.outU = n => V(Uint32Array, E.wb_outu(), n);
    W.outF = n => V(Float32Array, E.wb_outf(), n);
    // filter terms [{dx, want}] -> counts {yes, no, unknown, held}
    W.filter = function (terms) {
      const p = E.wb_alloc(2 * 64 + 16), d = V(Uint8Array, p, 64), w = V(Uint8Array, p + 64, 64);
      terms.forEach((t, i) => { d[i] = t.dx; w[i] = t.want ? 1 : 0; });
      E.wb_filter(terms.length, p, p + 64);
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
