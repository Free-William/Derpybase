// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Checks the WebAssembly engine against plain JavaScript references, on the same rows the page uses.
//   node test_engine.js [robots] [--runs out.json]      (run python build.py first: it writes out/engine.wasm and out/rows.json)
'use strict';
const fs = require('fs'), path = require('path');
const WB = require('./wb.js');
const HERE = __dirname;
const robots = +(process.argv.find(a => /^\d+$/.test(a)) || 60000);
const runsAt = process.argv.indexOf('--runs');
let fails = 0, checks = 0;
const ok = (c, msg) => { checks++; if (!c) { fails++; console.log('FAIL', msg); } };
const eq = (a, b, msg) => ok(a === b, msg + ': ' + a + ' vs ' + b);

(async () => {
  const R = JSON.parse(fs.readFileSync(path.join(HERE, 'out', 'rows.json'), 'utf8'));
  const bytes = fs.readFileSync(path.join(HERE, 'out', 'engine.wasm'));
  const W = await WB.boot(bytes, R), E = W.E, ND = W.ND, NS = W.NS;
  const t0 = performance.now(); await W.generate(robots, 20261219); const gen = performance.now() - t0;
  // column views go stale when the engine's memory grows (the tab answers allocate), so re-make them when it does
  let cols = W.cols(), buf = W.mem.buffer;
  const C = new Proxy({}, { get: (_, k) => { if (buf !== W.mem.buffer) { cols = W.cols(); buf = W.mem.buffer; } return cols[k]; } });
  const NP = W.np;
  const HELD = 63, P = Object.fromEntries(R.params.map(r => [r.name, r.value]));

  // 1. a robot re-made alone has the same lines as in the store (the id + seed decide everything)
  for (const p of [0, 1, 7, NP >> 1, NP - 1]) eq(E.wb_count(p, p + 1, 20261219), C.pn[p], 're-made robot ' + p + ' line count');
  let sorted = true; for (let p = 0; p < NP && sorted; p++) for (let c = C.first[p] + 1; c < C.first[p + 1]; c++) if (C.day[c] < C.day[c - 1]) { sorted = false; break; }
  ok(sorted, 'each robot\'s lines are in day order');
  eq(C.first[NP], W.ncl, 'offsets end at the line count');

  // 2. the planes follow rows/planes.csv (PR 541's derive rules) and its gate (yes and approved inside known, held outside)
  const knownNo = +P.known_no_after_days, apprN = +P.approve_after_claims, apprNo = +P.approve_no_after_days;
  const all = ND === 64 ? (1n << 64n) - 1n : (1n << BigInt(ND)) - 1n;
  let planeBad = 0, gateBad = 0;
  for (let p = 0; p < NP; p += Math.max(1, Math.floor(NP / 20000))) {
    const cnt = new Array(ND).fill(0); let seenHeld = 0n;
    for (let c = C.first[p]; c < C.first[p + 1]; c++) {
      const ds = [C.dx1[c], C.dx2[c], C.dx3[c]].filter(d => d < ND);
      if (C.flag[c] & HELD) { for (const d of ds) seenHeld |= 1n << BigInt(d); continue; }
      for (const d of ds) cnt[d]++;
    }
    let y = 0n, ya = 0n; cnt.forEach((n, d) => { if (n) { y |= 1n << BigInt(d); if (n >= apprN) ya |= 1n << BigInt(d); } });
    const end = C.dead[p] !== 0xFFFF && C.dead[p] < C.end[p] ? C.dead[p] : C.end[p], span = end - C.start[p] + 1;
    const held = seenHeld & ~y; let known = y, appr = ya;
    if (span >= knownNo) { known = all & ~held; if (span >= apprNo) appr = ya | (all & ~y & ~held); }
    if (y !== C.y[p] || known !== C.k[p] || held !== C.h[p] || appr !== C.a[p]) planeBad++;
    if ((C.y[p] & ~C.k[p]) || (C.a[p] & ~C.k[p]) || (C.h[p] & C.k[p])) gateBad++;
  }
  eq(planeBad, 0, 'robots whose planes differ from a recompute from their lines');
  eq(gateBad, 0, 'robots breaking the plane gate (G4 yes in known, G5 approved in known, G6 held outside known)');

  // 3. the filter: Kleene both/not from Derpish lowering.csv, against a per-robot reference
  const rnd = (() => { let s = 7; return n => { s = (s * 1103515245 + 12345) >>> 0; return s % n; }; })();
  let filterBad = 0;
  for (let q = 0; q < 40; q++) {
    const terms = Array.from({ length: 1 + rnd(3) }, () => ({ dx: rnd(ND), want: rnd(2) === 1 }));
    const got = W.filter(terms), ref = { yes: 0, no: 0, unknown: 0, held: 0 };
    for (let p = 0; p < NP; p++) {
      let y = 1, k = 1, h = 0;
      for (const t of terms) {
        const b = BigInt(t.dx), fy = Number((C.y[p] >> b) & 1n), fk = Number((C.k[p] >> b) & 1n), fh = Number((C.h[p] >> b) & 1n);
        const y2 = t.want ? fy : (1 - fy) & fk, k2 = fk, h2 = fh;
        const kk = (k & k2) | (k & (1 - y)) | (k2 & (1 - y2));
        y = y & k & y2 & k2; h = (h | h2) & (1 - kk); k = kk;
      }
      if (y && k) ref.yes++; else if (k) ref.no++; else if (h) ref.held++; else ref.unknown++;
    }
    if (got.yes !== ref.yes || got.no !== ref.no || got.unknown !== ref.unknown || got.held !== ref.held) { filterBad++; if (filterBad < 3) console.log(' filter', JSON.stringify(terms), got, ref); }
  }
  eq(filterBad, 0, 'filters (of 40) whose yes / no / don\'t know / held counts differ from the reference');
  const f1 = W.filter([{ dx: W.dIdx.chf, want: true }]);
  eq(f1.yes + f1.no + f1.unknown + f1.held, NP, 'the four answers add up to every robot');
  ok(f1.unknown > 0, 'don\'t know is a real answer here (' + f1.unknown + ' robots)');

  // 4. the diagnosis map: cohort size and co-occurrence against a scan
  W.filter([]); E.wb_selmode(4);
  const D = W.dIdx.chf, cohort = E.wb_dxmap(D), u = Array.from(W.outU(257 + ND * ND));
  let rc = 0, rT2 = 0, rEdge = 0; const T2 = W.dIdx.t2d, CKD = W.dIdx.ckd;
  for (let p = 0; p < NP; p++) {
    let prim = false; for (let c = C.first[p]; c < C.first[p + 1]; c++) if (!(C.flag[c] & HELD) && C.dx1[c] === D) { prim = true; break; }
    if (!prim) continue; rc++;
    const t2 = (C.y[p] >> BigInt(T2)) & 1n, ck = (C.y[p] >> BigInt(CKD)) & 1n;
    if (t2) rT2++; if (t2 && ck) rEdge++;
  }
  eq(cohort, rc, 'heart-failure cohort size');
  eq(u[1 + T2], rT2, 'cohort robots with diabetes (yes plane)');
  eq(u[257 + Math.min(T2, CKD) * ND + Math.max(T2, CKD)], rEdge, 'cohort robots with diabetes AND kidney disease (edge)');

  // 5. a brush: lines, paid and an exact distinct-robot count (bit plane popcount) against a Set
  E.wb_brush(1, 3, 60, 80, 3, 4.2, 255);
  const bu = W.outU(2), bp = W.outF(1)[0];
  let n = 0, paid = 0; const seen = new Set();
  for (let c = 0; c < W.ncl; c++) {
    if (C.flag[c] & HELD) continue; const p = C.pat[c], age = C.age[p] + (C.day[c] - C.start[p]) / 365, lp = new Float32Array([C.paid[c] > 1 ? Math.round(Math.log10(C.paid[c]) * 8000) / 8000 : 0])[0];
    if (age < 60 || age > 80 || lp < 3 || lp > 4.2) continue; n++; paid += C.paid[c]; seen.add(p);
  }
  ok(Math.abs(bu[0] - n) <= Math.max(2, n * 0.0005), 'brush lines ' + bu[0] + ' vs ' + n + ' (edge lines may round differently)');
  ok(Math.abs(bu[1] - seen.size) <= Math.max(2, seen.size * 0.0005), 'brush distinct robots ' + bu[1] + ' vs ' + seen.size);
  ok(Math.abs(bp - paid) / Math.max(1, paid) < 0.001, 'brush paid ' + bp.toFixed(0) + ' vs ' + paid.toFixed(0));

  // 6. links: every counted move matches a scan
  const e = E.wb_links(0, 3649, 30, 2400, 1), links = W.outU(2)[1];
  let rl = 0; const clinic = W.sIdx.clinic;
  for (let p = 0; p < NP; p++) { let last = -1; for (let c = C.first[p]; c < C.first[p + 1]; c++) { if (C.flag[c] & HELD) continue; if (last >= 0 && C.prov[last] !== C.prov[c] && C.day[c] - C.day[last] <= 30 + C.los[last] && !(C.set[last] === clinic && C.set[c] === clinic)) rl++; last = c; } }
  eq(links, rl, 'provider moves counted');
  ok(e > 0, 'some links drawn');

  // 7. every buster row shows up, and held lines never reach a robot's paid total
  const fl = new Array(8).fill(0); for (let c = 0; c < W.ncl; c++) for (let b = 0; b < 6; b++) if (C.flag[c] >> b & 1) fl[b]++;
  for (const b of R.busters) ok(fl[+b.bit] > 0, 'buster ' + b.id + ' (' + b.label + ') planted: ' + fl[+b.bit]);
  let paidBad = 0; for (let p = 0; p < NP; p += 97) { let s = 0; for (let c = C.first[p]; c < C.first[p + 1]; c++) if (!(C.flag[c] & HELD)) s += C.paid[c]; if (Math.abs(s - C.ppaid[p]) > Math.max(0.5, Math.abs(s) * 1e-5)) paidBad++; }
  eq(paidBad, 0, 'robots whose paid total includes a held line');
  let lateBad = 0; for (let c = 0; c < W.ncl; c++) { const p = C.pat[c]; if (C.dead[p] !== 0xFFFF && C.day[c] > C.dead[p] && !(C.flag[c] & HELD)) lateBad++; }
  eq(lateBad, 0, 'kept lines after a robot died');
  let covidEarly = 0; for (let c = 0; c < W.ncl; c++) if (C.dx1[c] === W.dIdx.covid && C.day[c] < 1530 && !(C.flag[c] & HELD)) covidEarly++;
  eq(covidEarly, 0, 'COVID-19 lines before 2020-03-10');

  // 8. the plane logic in the wasm came from Derpish's rows (build.py writes ops_gen.h; nothing hand-written)
  const hdr = fs.readFileSync(path.join(HERE, 'out', 'ops_gen.h'), 'utf8');
  ok(/Generated by build\.py from modules\/derpish\/rows\/lowering\.csv/.test(hdr) && /OP_BOTH_K/.test(hdr), 'ops_gen.h is generated from lowering.csv');
  ok(!/\(k & k2\) \| \(k & ~y\)/.test(fs.readFileSync(path.join(HERE, 'engine.c'), 'utf8')), 'engine.c does not spell the both() formula itself');

  // 9. who is on a claim: facility, specialty and doctor come from the rows; attribution follows rows/attribution.csv
  const kinds = R.facilities, specRows = R.specialties, look = +P.attribution_lookback_days;
  let whoBad = 0, hospBad = 0, specBad = 0;
  const hosp = ['ed', 'inpatient', 'icu', 'surgery'].map(x => W.sIdx[x]);
  for (let c = 0; c < W.ncl; c += Math.max(1, Math.floor(W.ncl / 30000))) {
    const w = W.who(c), w2 = W.who(c), st = R.settings[C.set[c]];
    if (!st.facility) { if (w.kind !== 255) whoBad++; continue; }
    if (w.doc !== w2.doc || W.unDoc(w.doc).fac !== w.fac || W.unDoc(w.doc).spec !== w.spec || w.k >= +kinds[w.kind].roster || kinds[w.kind].kind !== st.facility) whoBad++;
    if (hosp.includes(C.set[c]) && kinds[w.kind].kind !== 'hospital') hospBad++;
    const g = R.groups[R.dx.findIndex((_, i) => i === C.dx1[c]) >= 0 ? W.groups.indexOf(R.dx[C.dx1[c]].group) : 0].group;
    if (!specRows.some(r => r.setting === st.setting && (r.group === '*' || r.group === g) && r.specialty === W.spec[w.spec] && +r.weight > 0)) specBad++;
  }
  eq(whoBad, 0, 'claims whose facility, specialty or doctor key disagree with the rows or each other');
  eq(hospBad, 0, 'ER, hospital stay, ICU or surgery lines not at a hospital');
  eq(specBad, 0, 'claims with a specialty specialties.csv does not offer for that place and condition group');
  let attrBad = 0, attributed = 0, step1 = 0;
  for (let p = 0; p < NP; p += Math.max(1, Math.floor(NP / 6000))) {
    const end = C.dead[p] !== 0xFFFF && C.dead[p] < C.end[p] ? C.dead[p] : C.end[p];
    let best = 0xFFFFFFFF, step = 0;
    for (const st of [1, 2]) {
      if (best !== 0xFFFFFFFF) break;
      const m = new Map();
      for (let c = C.first[p]; c < C.first[p + 1]; c++) {
        if (C.set[c] !== W.sIdx.clinic || (C.flag[c] & HELD) || C.day[c] < end - look || C.day[c] > end) continue;
        const w = W.who(c); if (st === 1 && !+W.specRow[w.spec].primary) continue;
        const e = m.get(w.doc) || { n: 0, last: -1 }; e.n++; e.last = c; m.set(w.doc, e);
      }
      let bn = 0, bl = -1; for (const [d, e] of m) if (e.n > bn || (e.n === bn && e.last > bl)) { bn = e.n; bl = e.last; best = d; step = st; }
    }
    if (best !== C.attr[p] || step !== C.astep[p]) attrBad++;
    if (C.attr[p] !== 0xFFFFFFFF) attributed++; if (C.astep[p] === 1) step1++;
  }
  eq(attrBad, 0, 'robots whose attributed doctor differs from a recompute by rows/attribution.csv');
  ok(attributed > 0 && step1 > attributed / 2, 'most attributed robots get a primary care doctor (' + step1 + ' of ' + attributed + ')');
  E.wb_panel(C.attr[0] === 0xFFFFFFFF ? C.attr[1] : C.attr[0]);
  { const k = C.attr[0] === 0xFFFFFFFF ? C.attr[1] : C.attr[0]; let n = 0; for (let p = 0; p < NP; p++) if (C.attr[p] === k) n++; eq(new Uint32Array(W.mem.buffer, (E.wb_whoptr()) >>> 0, 8)[5], n, 'a doctor\'s panel size against a scan'); }

  // 10. the character sheet: stats against a recompute, population histograms add up, robots-like-this are nearest first
  const sc = R.sheet_stats.map(r => +r.scale);
  let statBad = 0;
  for (const p of [3, 11, NP >> 2, NP >> 1, NP - 2]) {
    const o = Array.from(new Float32Array(W.mem.buffer, (E.wb_rstat(p)) >>> 0, 7));
    const end = C.dead[p] !== 0xFFFF && C.dead[p] < C.end[p] ? C.dead[p] : C.end[p], yrs = Math.max(0.25, (end - C.start[p] + 1) / 365.25);
    let er = 0, beds = 0, paid = 0; const pv = new Set();
    for (let c = C.first[p]; c < C.first[p + 1]; c++) { if (C.flag[c] & HELD) continue; paid += C.paid[c]; if (C.set[c] === W.sIdx.ed) er++; if (+R.settings[C.set[c]].bed) beds += C.los[c]; pv.add(C.prov[c]); }
    const ap = C.a[p] & C.y[p]; let nap = 0; for (let x = ap; x; x &= x - 1n) nap++;
    if (o[0] !== nap || Math.abs(o[3] - er / yrs) > 1e-3 || o[2] !== beds || Math.abs(o[4] - paid / yrs) > 0.02 * (1 + paid / yrs) || o[5] !== pv.size) statBad++;
  }
  eq(statBad, 0, 'robots whose sheet stats differ from a recompute');
  W.filter([]); E.wb_selmode(4); const coh = E.wb_dxmap(D); E.wb_popstats(D);
  { const u = W.outU(3584); let bad = 0; for (let s = 0; s < 6; s++) { let a = 0, b = 0; for (let i = 0; i < 256; i++) { a += u[s * 256 + i]; b += u[1792 + s * 256 + i]; } if (a !== NP || b !== coh) bad++; } eq(bad, 0, 'sheet histograms that do not add up to everyone / the cohort');
    let a = 0, scored = 0; for (let i = 0; i < 256; i++) a += u[6 * 256 + i]; for (let p = 0; p < NP; p++) if (new Float32Array(W.mem.buffer, E.wb_rstat(p) >>> 0, 7)[6] >= 0) scored++;
    eq(a, scored, 'risk-score histogram counts every scored patient (children are left out)'); }

  // 12. the HCC risk score: a plain JavaScript recompute straight from rows/hcc_*.csv (no engine tables), every 50th patient x year
  const HF = R.hcc_factors, f = (sg, kind, k, k2) => { const r = HF.find(x => x.segment === sg && x.kind === kind && x.key === k && (k2 == null || x.key2 === k2)); return r ? +r.coefficient : 0; };
  const dxToHcc = Object.fromEntries(R.hcc_codes.filter(r => r.hcc).map(r => [R.dx.findIndex(d => d.dx === r.dx), r.hcc]));
  const refRaf = (p, yr) => {
    const d0 = Math.round(yr * 365.25), d1 = Math.round((yr + 1) * 365.25) - 1, age = C.age[p] + Math.floor((d1 + 1 - C.start[p]) / 365.25);
    const endd = C.dead[p] !== 0xFFFF && C.dead[p] < C.end[p] ? C.dead[p] : C.end[p];
    if (age < 18 || d1 < C.start[p] || d0 > endd) return null;
    const got = new Set();
    for (let c = C.first[p]; c < C.first[p + 1]; c++) { if (C.day[c] < d0 || C.day[c] > d1 || (C.flag[c] & HELD) || !+R.settings[C.set[c]].risk_ok) continue; for (const d of [C.dx1[c], C.dx2[c], C.dx3[c]]) if (dxToHcc[d]) got.add(dxToHcc[d]); }
    const keep = new Set([...got].filter(h => !R.hcc_hier.some(r => r.excludes === h && got.has(r.hcc))));
    const sg = age >= 65 ? 'aged' : 'disabled', band = [...new Set(HF.filter(r => r.kind === 'demo').map(r => r.key2))].filter(b => age >= +(b.startsWith('>=') ? b.slice(2) : b.split('-')[0])).pop();
    let t = f(sg, 'demo', C.sex[p] ? 'Female' : 'Male', band);
    for (const h of keep) t += f(sg, 'disease', h);
    for (const r of HF.filter(r => r.segment === sg && r.kind === 'inter')) if (keep.has(r.key) && keep.has(r.key2)) t += +r.coefficient;
    const n = keep.size; t += n >= 10 ? f(sg, 'count', '>=10') : f(sg, 'count', String(n));
    return { t, trumped: got.size - keep.size };
  };
  let rafBad = 0, rafN = 0, trumpSeen = 0, kids = 0, hi = 0;
  for (let p = 0; p < NP; p += 50) for (let yr = 0; yr < 10; yr++) {
    const ref = refRaf(p, yr), got = E.wb_raf(p, yr); rafN++;
    if (ref == null) { kids++; if (got !== -1) rafBad++; continue; }
    if (Math.abs(got - ref.t) > 1e-4) { rafBad++; if (rafBad < 3) console.log(' raf', p, yr, got, ref); }
    trumpSeen += ref.trumped > 0; hi = Math.max(hi, ref.t);
  }
  eq(rafBad, 0, 'risk scores that differ from the plain recompute (' + rafN + ' patient-years)');
  ok(trumpSeen > 0 && kids > 0, 'the sample holds hierarchy trumps (' + trumpSeen + ') and unscored children (' + kids + ')');
  const rafMax = +hi.toFixed(3);
  { const p = NP >> 1, n = E.wb_twins(p, 8), ids = Array.from(W.outU(n)), ds = Array.from(W.outF(n));
    let bad = ids.includes(p) ? 1 : 0; for (let i = 1; i < n; i++) if (ds[i] < ds[i - 1]) bad++;
    const dist = q => { let x = C.y[q] ^ C.y[p], b = 0; for (; x; x &= x - 1n) b++; return b * 4 + Math.abs(C.age[q] - C.age[p]) * 0.2 + (C.sex[q] !== C.sex[p] ? 0.5 : 0) + (C.cty[q] !== C.cty[p] ? 1 : 0); };
    ids.forEach((q, i) => { if (Math.abs(dist(q) - ds[i]) > 1e-3) bad++; });
    let better = 0; for (let q = 0; q < NP; q += 7) if (q !== p && !ids.includes(q) && dist(q) < ds[n - 1] - 1e-3) better++;
    eq(bad + better, 0, 'robots-like-this list (nearest first, no self, nothing nearer left out)'); }

  // 11. the journey: every robot has one seat, nobody shares one, and trips add up to where everyone is now
  { const pp2 = E.wb_alloc(8192) >>> 0, F = new Float32Array(W.mem.buffer, (pp2) >>> 0, 2048);
    for (let n = 0; n < NS + 2; n++) { F[n * 2] = 100 + 60 * n; F[n * 2 + 1] = 300; F[256 + n] = 90; }
    const MN = 18, before = 30;
    const jnodes = n => { const b = new Uint8Array(W.mem.buffer, E.wb_jdots() >>> 0, n * 24); return Array.from({ length: n }, (_, i) => b[i * 24 + 16]); };
    const JNn = E.wb_jsample(D, 6000, 1); E.wb_fb(1200, 600);
    let bad = 0, flown = 0;
    const conserve = (t) => {
      const cnt = W.outU(MN), tr = new Uint32Array(W.mem.buffer, (E.wb_trips()) >>> 0, MN * MN), ids = new Uint32Array(W.mem.buffer, (E.wb_jsample_ptr()) >>> 0, JNn), an = new Uint16Array(W.mem.buffer, (E.wb_janchor_ptr()) >>> 0, JNn);
      const start = new Array(MN).fill(0);
      for (let i = 0; i < JNn; i++) { const p = ids[i], d = an[i] - before; start[C.dead[p] !== 0xFFFF && d >= C.dead[p] ? NS : (d < C.start[p] || d > C.end[p]) ? NS + 1 : -1] += 0; }
      let sum = 0; for (let n = 0; n < MN; n++) sum += cnt[n]; if (sum !== JNn) bad++;
      for (let n = 0; n < MN; n++) { let io = 0; for (let m = 0; m < MN; m++) if (m !== n) io += tr[m * MN + n] - tr[n * MN + m]; start[n] = cnt[n] - io; }
      return start;
    };
    E.wb_jframe(0.3, 40, 1, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 0, 1.5, 4, 0xFFFFFFFF, 0.02, 10);
    const s0 = conserve(40);
    const nodes = jnodes(JNn), xs0 = Array.from(new Float32Array(W.mem.buffer, (E.wb_jx()) >>> 0, JNn));
    const seen = new Set(); for (let i = 0; i < JNn; i++) { const k = nodes[i] + ':' + xs0[i].toFixed(2) + ':' + new Float32Array(W.mem.buffer, (E.wb_jy()) >>> 0, JNn)[i].toFixed(2); if (seen.has(k)) bad++; seen.add(k); }
    for (let f = 1; f <= 60; f++) E.wb_jframe(0.3 + f * 0.001, 40 + f * 2, 0, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 0, 1.5, 4, 0xFFFFFFFF, 0.02, 10);
    const s1 = conserve(160);
    for (let n = 0; n < MN; n++) if (s0[n] !== s1[n]) bad++;
    const xs1 = new Float32Array(W.mem.buffer, (E.wb_jx()) >>> 0, JNn); for (let i = 0; i < JNn; i++) if (xs1[i] !== xs0[i]) flown++;
    const ext = new Float32Array(W.mem.buffer, (E.wb_ext()) >>> 0, MN); for (let n = 0; n < NS + 2; n++) if (!(ext[n] >= 10 && ext[n] < 90 + 30)) bad++;
    eq(bad, 0, 'journey seats, bubble sizes and trip counts (where everyone started is the same after 60 frames of moves)');
    ok(flown > 0, 'robots moved between frames (' + flown + ')');
    // the calendar clock: every robot on the same day; trips from before they joined still add up
    E.wb_jcal(1); bad = 0;
    E.wb_jframe(0.2, 700, 1, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 0, 1.5, 4, 0xFFFFFFFF, 0.02, 10);
    const ids2 = new Uint32Array(W.mem.buffer, (E.wb_jsample_ptr()) >>> 0, JNn), nd2 = jnodes(JNn);
    let whereBad = 0; for (let i = 0; i < JNn; i += 7) { const p = ids2[i]; if (C.dead[p] !== 0xFFFF && 700 >= C.dead[p]) { if (nd2[i] !== NS) whereBad++; } else if (700 < C.start[p] || 700 > C.end[p]) { if (nd2[i] !== NS + 1) whereBad++; } }
    const c0 = conserve(700);
    for (let f = 1; f <= 40; f++) E.wb_jframe(0.2 + f * 0.001, 700 + f * 3, 0, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 0, 1.5, 4, 0xFFFFFFFF, 0.02, 10);
    const c1 = conserve(820); for (let n = 0; n < MN; n++) if (c0[n] !== c1[n]) bad++;
    eq(bad + whereBad, 0, 'calendar clock: patients sit where the calendar day says, and trips still add up');
    // the engine only looks at a dot again on its next event day: after a long run of event-only frames (the graphics-card
    // path) every dot still sits where a plain scan of its claims says it is, and the CPU path agrees record for record
    const whereRef = (p, day) => {
      if (C.dead[p] !== 0xFFFF && day >= C.dead[p]) return NS; if (day < C.start[p] || day > C.end[p]) return NS + 1;
      let at = W.sIdx.home, back = 0;
      for (let c = C.first[p + 1] - 1; c >= C.first[p] && back < 6; c--) { if (C.day[c] > day) continue; back++; if (C.flag[c] & HELD) continue; if (day < C.day[c] + (C.los[c] || 1) && at === W.sIdx.home) at = C.set[c]; if (day - C.day[c] > 90) break; }
      return at;
    };
    const run = gpu => { E.wb_jsample(D, 6000, 1); E.wb_jframe(0.1, 400, 1, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 1, 1.5, 4, 0xFFFFFFFF, 0.02, 10, gpu);
      for (let f = 1; f <= 300; f++) E.wb_jframe(0.1 + f * 0.001, 400 + f * 4, 0, before, pp2, pp2 + 1024, pp2 + 2048, pp2 + 2560, pp2 + 3072, 1, 1.5, 4, 0xFFFFFFFF, 0.02, 10, gpu);
      return Array.from(new Uint8Array(W.mem.buffer, E.wb_jdots() >>> 0, JNn * 24)); };
    const g1 = run(1), g0 = run(0); let recBad = 0; for (let i = 0; i < g1.length; i++) if (g1[i] !== g0[i]) { recBad++; }
    const ndF = jnodes(JNn), ids3 = new Uint32Array(W.mem.buffer, (E.wb_jsample_ptr()) >>> 0, JNn); let evBad = 0;
    for (let i = 0; i < JNn; i++) if (ndF[i] !== whereRef(ids3[i], 1600)) evBad++;
    eq(evBad + recBad, 0, 'event-only frames: every dot where its claims say after 300 frames (1,200 days), and the graphics-card and CPU paths hold the same records');
    // positions: the C function the CPU path draws with = a plain JavaScript copy of the vertex shader's maths
    { E.wb_jpos(0.3005); const jx = new Float32Array(W.mem.buffer, E.wb_jx() >>> 0, JNn), jy = new Float32Array(W.mem.buffer, E.wb_jy() >>> 0, JNn);
      const sp = new Float32Array(W.mem.buffer, E.wb_jsp() >>> 0, MN), cen = new Float32Array(W.mem.buffer, E.wb_jcen() >>> 0, MN * 2);
      const dv = new DataView(W.mem.buffer, E.wb_jdots() >>> 0, JNn * 24); let posBad = 0, moving = 0;
      for (let i = 0; i < JNn; i++) {
        const fx = dv.getFloat32(i * 24, true), fy = dv.getFloat32(i * 24 + 4, true), fu = dv.getFloat32(i * 24 + 8, true), seat = dv.getFloat32(i * 24 + 12, true), nd = dv.getUint8(i * 24 + 16), fr = dv.getUint8(i * 24 + 17);
        const shaderPos = WB.dotPos(0.3005, 0.02, fx, fy, fu, seat, nd, fr, sp, cen); if (fu > -1 && 0.3005 - fu < 0.02) moving++;
        { const e = Math.max(Math.abs(shaderPos[0] - jx[i]), Math.abs(shaderPos[1] - jy[i])); if (e > 0.05) { posBad++; if (posBad < 4) console.log(' pos', i, seat, fu, fr, e); } }
      }
      eq(posBad, 0, 'dot positions: engine = the shader\'s maths (' + moving + ' dots mid-move)'); }
    E.wb_jcal(0); }
  // everyone, and a big sample: the cap is the cohort, not a fixed 40,000
  W.filter([]); E.wb_selmode(4);
  { const n = E.wb_jsample(255, 5000000, 0); ok(n > NP * 0.9 && n <= NP, 'everyone as dots: ' + n + ' of ' + NP + ' (those with a kept claim)'); }

  // timings
  const time = (fn, reps) => { fn(); const t = performance.now(); for (let i = 0; i < reps; i++) fn(); return (performance.now() - t) / reps; };
  W.filter([]); E.wb_selmode(4);
  // 9. the tall attributes (rows/tall.csv): every measure against a plain JavaScript reading of the row's rule
  {
    const tallV = slot => new Uint16Array(W.mem.buffer, E.wb_tallv(slot) >>> 0, NP);
    R.tall.forEach((t, slot) => {
      const k = +t.kind, mask = t.places ? t.places.split(' ').reduce((m, pl) => m | (1 << W.sIdx[pl]), 0) >>> 0 : 0xFFFF;
      E.wb_tall(slot, k, mask);
      const tv = tallV(slot); let bad = 0, n = 0;
      for (let p = 0; p < NP; p += Math.max(1, Math.floor(NP / 3000))) {
        n++; let v;
        if (k === 5) { let x = C.y[p], c = 0; while (x) { c += Number(x & 1n); x >>= 1n; } v = c; }
        else if (k === 6) v = C.age[p]; else if (k === 7) v = C.cty[p]; else if (k === 8) v = C.sex[p];
        else {
          const days = [], provs = new Set(), sets = new Set();
          for (let c = C.first[p]; c < C.first[p + 1]; c++) { if (C.flag[c]) continue; if (!((mask >>> C.set[c]) & 1)) continue; days.push(C.day[c]); provs.add(C.prov[c]); sets.add(C.set[c]); }
          const ud = [...new Set(days)];
          if (k === 0) { const per = {}; for (const d of ud) { const y = Math.floor(d * 4 / 1461); per[y] = (per[y] || 0) + 1; } v = Math.max(0, ...Object.values(per)); }
          else if (k === 1) v = ud.length; else if (k === 2) v = provs.size; else if (k === 4) v = sets.size;
          else { v = 0; for (let i = 1; i < days.length; i++) v = Math.max(v, days[i] - days[i - 1]); }
        }
        if (tv[p] !== Math.min(65535, v)) bad++;
      }
      eq(bad, 0, 'tall ' + t.attr + ' follows its rule on ' + n + ' patients');
    });
    // marks AND together, every side narrows by them, histograms add up, the board pass and the patient lister agree
    const slot = a => R.tall.findIndex(t => t.attr === a), sv = slot('t.patient.visits_yr'), se = slot('t.patient.ed_days');
    W.filter([]); E.wb_selmode(4);
    E.wb_tall_mark(sv, 2, 2, 1); const nm = E.wb_tall_mark(se, 1, 65535, 0) >>> 0;
    const tv0 = tallV(sv), tv1 = tallV(se), chf = BigInt(W.dIdx.chf);
    let ref = 0, ref2 = 0, lines = 0, paid = 0;
    for (let p = 0; p < NP; p++) if (tv0[p] === 2 && tv1[p] >= 1) {
      ref++;
      if ((C.y[p] >> chf) & 1n) { ref2++; for (let c = C.first[p]; c < C.first[p + 1]; c++) if (!C.flag[c]) { lines++; paid += C.paid[c]; } }
    }
    eq(nm, ref, 'two visits in the busiest year AND an ER visit: marks');
    ok(ref > 0 && ref2 > 0, 'the tall test cohort is not empty (' + ref + ', ' + ref2 + ' with heart failure)');
    E.wb_tall_use(1); E.wb_sidecounts(); eq(W.outU(5)[4], ref, 'the everyone side narrows to the marks');
    W.filter([{ dx: W.dIdx.chf, want: true }]); E.wb_selmode(0); E.wb_sidecounts(); eq(W.outU(5)[0], ref2, 'the yes side AND the marks');
    E.wb_tall_hist(sv, 25, 1); { const u = W.outU(50); let a = 0, b = 0; for (let i = 0; i < 25; i++) { a += u[i]; b += u[25 + i]; } eq(a, NP, 'histogram covers everyone'); eq(b, ref2, 'histogram of the selection'); }
    E.wb_board(); { const F = W.outF(512); eq(F[496], ref2, 'board pass: patients'); eq(F[497], lines, 'board pass: kept claim lines'); ok(Math.abs(F[498] - paid) <= Math.max(1, paid * 1e-4), 'board pass: paid ' + F[498] + ' vs ' + paid); }
    { const n = E.wb_selpat(0, 8000) >>> 0, ids = Array.from(W.outU(n)); eq(n, Math.min(ref2, 8000), 'patient lister count'); ok(ids.every(p => tv0[p] === 2 && tv1[p] >= 1 && ((C.y[p] >> chf) & 1n)), 'patient lister returns only selected patients'); }
    E.wb_dxcounts(); { const u = W.outU(ND); ok(u[W.dIdx.chf] <= ref2, 'condition counts respect the tall filter'); }
    E.wb_tall_use(0); W.filter([]); E.wb_selmode(4);
  }

  const tm = {
    robots: NP, lines: W.ncl, make_ms: Math.round(gen), memory_mb: Math.round(W.mem.buffer.byteLength / 1e6),
    filter_ms: +time(() => W.filter([{ dx: W.dIdx.chf, want: true }, { dx: W.dIdx.t2d, want: false }]), 20).toFixed(3),
    dxmap_ms: +time(() => { W.filter([]); E.wb_selmode(4); E.wb_dxmap(D); }, 5).toFixed(2),
    brush_ms: +time(() => E.wb_brush(1, 3, 60, 80, 3, 4.2, 255), 3).toFixed(1),
    links_ms: +time(() => E.wb_links(0, 3649, 30, 2400, 1), 3).toFixed(1)
  };
  E.wb_fb(1200, 700); const pp = E.wb_alloc(4096) >>> 0; new Uint32Array(W.mem.buffer, (pp) >>> 0, 1024).fill(0xff8899aa);
  tm.terrain_ms = +time(() => E.wb_terrain(1, 3, 0, 105, 1, 5.6, 0, 255, pp, pp + 512, 1, 1), 3).toFixed(1);
  E.wb_jsample(D, 8000, 1); E.wb_fb(1000, 700);
  { const F = new Float32Array(W.mem.buffer, (pp) >>> 0, 1024); for (let n = 0; n < 18; n++) { F[n * 2] = 80 + 50 * n; F[n * 2 + 1] = 350; F[256 + n] = 80; } }
  E.wb_jframe(0.2, 30, 1, 30, pp, pp + 1024, pp + 2048, pp + 2560, pp + 3072, 0, 2, 4, 0xFFFFFFFF, 0.018, 10);
  let ju = 0.2; tm.journey_frame_ms = +time(() => { ju += 0.0004; E.wb_jframe(ju, 30 + (ju - 0.2) * 3000, 0, 30, pp, pp + 1024, pp + 2048, pp + 2560, pp + 3072, 0, 2, 4, 0xFFFFFFFF, 0.018, 10); }, 10).toFixed(2);
  tm.popstats_ms = +time(() => E.wb_popstats(D), 2).toFixed(1);
  tm.twins_ms = +time(() => E.wb_twins(5, 8), 3).toFixed(1);
  tm.raf_max = rafMax;
  console.log(JSON.stringify(tm));
  if (runsAt > 0) fs.writeFileSync(process.argv[runsAt + 1], JSON.stringify({ when: new Date().toISOString(), node: process.version, ...tm }, null, 1) + '\n');
  console.log(fails ? fails + ' of ' + checks + ' checks failed' : 'all ' + checks + ' checks pass');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
