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

  // timings
  const time = (fn, reps) => { fn(); const t = performance.now(); for (let i = 0; i < reps; i++) fn(); return (performance.now() - t) / reps; };
  W.filter([]); E.wb_selmode(4);
  const tm = {
    robots: NP, lines: W.ncl, make_ms: Math.round(gen), memory_mb: Math.round(W.mem.buffer.byteLength / 1e6),
    filter_ms: +time(() => W.filter([{ dx: W.dIdx.chf, want: true }, { dx: W.dIdx.t2d, want: false }]), 20).toFixed(3),
    dxmap_ms: +time(() => { W.filter([]); E.wb_selmode(4); E.wb_dxmap(D); }, 5).toFixed(2),
    brush_ms: +time(() => E.wb_brush(1, 3, 60, 80, 3, 4.2, 255), 3).toFixed(1),
    links_ms: +time(() => E.wb_links(0, 3649, 30, 2400, 1), 3).toFixed(1)
  };
  E.wb_fb(1200, 700); const pp = E.wb_alloc(4096); new Uint32Array(W.mem.buffer, pp, 1024).fill(0xff8899aa);
  tm.terrain_ms = +time(() => E.wb_terrain(1, 3, 0, 105, 1, 5.6, 0, 255, pp, pp + 512, 1, 1), 3).toFixed(1);
  E.wb_jsample(D, 8000, 1); E.wb_fb(1000, 700);
  tm.journey_frame_ms = +time(() => E.wb_jframe(30, pp, pp + 1024, pp + 2048, pp + 2560, pp + 3072, 0, 0.16, 2, 4, 0xFFFFFFFF), 10).toFixed(2);
  console.log(JSON.stringify(tm));
  if (runsAt > 0) fs.writeFileSync(process.argv[runsAt + 1], JSON.stringify({ when: new Date().toISOString(), node: process.version, ...tm }, null, 1) + '\n');
  console.log(fails ? fails + ' of ' + checks + ' checks failed' : 'all ' + checks + ' checks pass');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
