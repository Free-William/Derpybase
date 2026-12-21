// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1966-hierarchy (1966: IMS Apollo programme; CODASYL network model).
// Hierarchical parent-child physical clustering: each robot (root segment) owns its
// child segments (county spans, claims, member-months) packed contiguously in a flat
// HDAM-style segment arena. Queries walk parent -> child segments with zero joins.
'use strict';

const fs = require('fs');
const path = require('path');

const W2_DAY = 19523;

function parseArgs(argv) {
  const out = { data: '', workload: 'W1', reps: 5 };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--data') out.data = argv[++i];
    else if (argv[i] === '--workload') out.workload = argv[++i];
    else if (argv[i] === '--reps') out.reps = parseInt(argv[++i], 10);
  }
  return out;
}

function readI32(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i32`));
  return new Int32Array(buf.buffer, buf.byteOffset, buf.byteLength >> 2);
}

function readI64(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  return new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
}

function runW1(data, reps) {
  const tLoad0 = performance.now();
  const clRobot = readI32(data, 'claims', 'robot');
  const clDay = readI32(data, 'claims', 'service_day');
  const clMonth = readI32(data, 'claims', 'month');
  const clPaidRaw = readI64(data, 'claims', 'paid_cents');

  const mmRobot = readI32(data, 'mm', 'robot');
  const mmMonth = readI32(data, 'mm', 'month');
  const mmDay = readI32(data, 'mm', 'month_day');

  const tRobot = readI32(data, 'tall', 'robot');
  const tAttr = readI32(data, 'tall', 'attr');
  const tCounty = readI32(data, 'tall', 'county');
  const tFrom = readI32(data, 'tall', 'valid_from');
  const tTo = readI32(data, 'tall', 'valid_to');
  const tApp = readI32(data, 'tall', 'approved');
  const tHeld = readI32(data, 'tall', 'held');

  let maxRobot = 0, maxMonth = 0, maxCounty = 0;
  let paidFitsI32 = true;
  for (let i = 0; i < clRobot.length; i++) {
    if (clRobot[i] > maxRobot) maxRobot = clRobot[i];
    if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
    const v = clPaidRaw[i];
    if (v < -2147483648n || v > 2147483647n) paidFitsI32 = false;
  }
  for (let i = 0; i < mmRobot.length; i++) {
    if (mmRobot[i] > maxRobot) maxRobot = mmRobot[i];
    if (mmMonth[i] > maxMonth) maxMonth = mmMonth[i];
  }
  for (let i = 0; i < tRobot.length; i++) {
    if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
    if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  }
  const nRobots = maxRobot + 1;
  const nMonths = maxMonth + 1;
  const nCounties = maxCounty + 2;
  const totalSlots = nMonths * nCounties;

  // Count child segments per parent robot
  const nSpan = new Int32Array(nRobots);
  const nCl = new Int32Array(nRobots);
  const nMM = new Int32Array(nRobots);
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) nSpan[tRobot[i]]++;
  }
  for (let i = 0; i < clRobot.length; i++) nCl[clRobot[i]]++;
  for (let i = 0; i < mmRobot.length; i++) nMM[mmRobot[i]]++;

  // Pack contiguous parent-child hierarchical records in one flat IMS segment arena:
  // Per robot r: [nSpans, (from, to, county)*nSpans, nClaims, (day, month, paidOrIdx)*nClaims, nMM, (day, month)*nMM]
  const clStride = paidFitsI32 ? 3 : 3; // if !paidFitsI32, 3rd word stores original index into clPaidF64
  const clPaidF64 = paidFitsI32 ? null : Float64Array.from(clPaidRaw, Number);

  const rootOff = new Int32Array(nRobots + 1);
  const spanCur = new Int32Array(nRobots);
  const clCur = new Int32Array(nRobots);
  const mmCur = new Int32Array(nRobots);
  let pos = 0;
  for (let r = 0; r < nRobots; r++) {
    rootOff[r] = pos;
    const ns = nSpan[r], nc = nCl[r], nm = nMM[r];
    spanCur[r] = pos + 1;
    pos += 1 + ns * 3;
    clCur[r] = pos + 1;
    pos += 1 + nc * clStride;
    mmCur[r] = pos + 1;
    pos += 1 + nm * 2;
  }
  rootOff[nRobots] = pos;

  const arena = new Int32Array(pos);
  for (let r = 0; r < nRobots; r++) {
    arena[spanCur[r] - 1] = nSpan[r];
    arena[clCur[r] - 1] = nCl[r];
    arena[mmCur[r] - 1] = nMM[r];
  }
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      const r = tRobot[i];
      const p = spanCur[r];
      arena[p] = tFrom[i];
      arena[p + 1] = tTo[i];
      arena[p + 2] = tCounty[i];
      spanCur[r] = p + 3;
    }
  }
  for (let i = 0; i < clRobot.length; i++) {
    const r = clRobot[i];
    const p = clCur[r];
    arena[p] = clDay[i];
    arena[p + 1] = clMonth[i];
    arena[p + 2] = paidFitsI32 ? Number(clPaidRaw[i]) : i;
    clCur[r] = p + 3;
  }
  for (let i = 0; i < mmRobot.length; i++) {
    const r = mmRobot[i];
    const p = mmCur[r];
    arena[p] = mmDay[i];
    arena[p + 1] = mmMonth[i];
    mmCur[r] = p + 2;
  }

  const loadMs = performance.now() - tLoad0;

  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    paid.fill(0); mms.fill(0); seenC.fill(0); seenM.fill(0);
    // Walk parent root segments strictly sequentially through the packed arena!
    let p = 0;
    for (let r = 0; r < nRobots; r++) {
      const ns = arena[p++];
      const spanBase = p;
      p += ns * 3;
      const nc = arena[p++];
      const clEnd = p + nc * 3;
      if (ns === 1) {
        const f0 = arena[spanBase], t0s = arena[spanBase + 1], cOff = arena[spanBase + 2] + 1;
        while (p < clEnd) {
          const day = arena[p];
          const m = arena[p + 1];
          const pv = paidFitsI32 ? arena[p + 2] : clPaidF64[arena[p + 2]];
          const slot = m * nCounties + ((day >= f0 && day < t0s) ? cOff : 0);
          paid[slot] += pv;
          seenC[slot] = 1;
          p += 3;
        }
        const nm = arena[p++];
        const mmEnd = p + nm * 2;
        while (p < mmEnd) {
          const day = arena[p];
          const m = arena[p + 1];
          const slot = m * nCounties + ((day >= f0 && day < t0s) ? cOff : 0);
          mms[slot]++;
          seenM[slot] = 1;
          p += 2;
        }
      } else if (ns === 0) {
        while (p < clEnd) {
          const m = arena[p + 1];
          const pv = paidFitsI32 ? arena[p + 2] : clPaidF64[arena[p + 2]];
          const slot = m * nCounties;
          paid[slot] += pv;
          seenC[slot] = 1;
          p += 3;
        }
        const nm = arena[p++];
        const mmEnd = p + nm * 2;
        while (p < mmEnd) {
          const slot = arena[p + 1] * nCounties;
          mms[slot]++;
          seenM[slot] = 1;
          p += 2;
        }
      } else {
        const spanEnd = spanBase + ns * 3;
        while (p < clEnd) {
          const day = arena[p];
          const mBase = arena[p + 1] * nCounties;
          const pv = paidFitsI32 ? arena[p + 2] : clPaidF64[arena[p + 2]];
          let matched = false;
          for (let s = spanBase; s < spanEnd; s += 3) {
            if (day >= arena[s] && day < arena[s + 1]) {
              const slot = mBase + arena[s + 2] + 1;
              paid[slot] += pv;
              seenC[slot] = 1;
              matched = true;
            }
          }
          if (!matched) { paid[mBase] += pv; seenC[mBase] = 1; }
          p += 3;
        }
        const nm = arena[p++];
        const mmEnd = p + nm * 2;
        while (p < mmEnd) {
          const day = arena[p];
          const mBase = arena[p + 1] * nCounties;
          let matched = false;
          for (let s = spanBase; s < spanEnd; s += 3) {
            if (day >= arena[s] && day < arena[s + 1]) {
              const slot = mBase + arena[s + 2] + 1;
              mms[slot]++;
              seenM[slot] = 1;
              matched = true;
            }
          }
          if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
          p += 2;
        }
      }
    }
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let m = 0; m < nMonths; m++) {
    const base = m * nCounties;
    for (let ci = 0; ci < nCounties; ci++) {
      const s = base + ci;
      if (seenC[s] || seenM[s]) lines.push(`${m},${ci - 1},${Math.trunc(paid[s])},${mms[s]}`);
    }
  }
  return { lines, loadMs, queryMs };
}

function runW2(data, reps) {
  const tLoad0 = performance.now();
  const tRowno = readI32(data, 'tall', 'rowno');
  const tRobot = readI32(data, 'tall', 'robot');
  const tAttr = readI32(data, 'tall', 'attr');
  const tCounty = readI32(data, 'tall', 'county');
  const tFrom = readI32(data, 'tall', 'valid_from');
  const tTo = readI32(data, 'tall', 'valid_to');
  const tApp = readI32(data, 'tall', 'approved');
  const tHeld = readI32(data, 'tall', 'held');

  let maxRobot = 0, maxCounty = 0;
  for (let i = 0; i < tRobot.length; i++) {
    if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
    if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  }
  const nRobots = maxRobot + 1;
  const nCounties = maxCounty + 2;

  // Pack county child segments under each robot root segment: [nSegs, (county, from, to, app, rowno)*nSegs]
  const nSeg = new Int32Array(nRobots);
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tHeld[i] === 0) nSeg[tRobot[i]]++;
  }
  const segCur = new Int32Array(nRobots);
  let pos = 0;
  for (let r = 0; r < nRobots; r++) {
    segCur[r] = pos + 1;
    pos += 1 + nSeg[r] * 5;
  }
  const arena = new Int32Array(pos);
  for (let r = 0; r < nRobots; r++) arena[segCur[r] - 1] = nSeg[r];
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tHeld[i] === 0) {
      const r = tRobot[i];
      const p = segCur[r];
      arena[p] = tCounty[i];
      arena[p + 1] = tFrom[i];
      arena[p + 2] = tTo[i];
      arena[p + 3] = tApp[i];
      arena[p + 4] = tRowno[i];
      segCur[r] = p + 5;
    }
  }
  const loadMs = performance.now() - tLoad0;

  const counts = new Int32Array(nCounties * 2);
  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    counts.fill(0);
    let p = 0;
    for (let r = 0; r < nRobots; r++) {
      const ns = arena[p++];
      const end = p + ns * 5;
      let hasWin = false, winApp = -1, winFrom = -2147483648, winRowno = -2147483648, winCounty = -1;
      while (p < end) {
        const vf = arena[p + 1];
        if (vf <= W2_DAY && W2_DAY < arena[p + 2]) {
          const app = arena[p + 3];
          const rn = arena[p + 4];
          if (!hasWin || app > winApp || (app === winApp && (vf > winFrom || (vf === winFrom && rn > winRowno)))) {
            hasWin = true; winApp = app; winFrom = vf; winRowno = rn; winCounty = arena[p];
          }
        }
        p += 5;
      }
      if (hasWin) counts[(winCounty + 1) * 2 + winApp]++;
    }
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let ci = 0; ci < nCounties; ci++) {
    for (let a = 0; a < 2; a++) {
      const cnt = counts[ci * 2 + a];
      if (cnt > 0) lines.push(`${ci - 1},${a},${cnt}`);
    }
  }
  return { lines, loadMs, queryMs };
}

function main() {
  const args = parseArgs(process.argv);
  let res;
  if (args.workload === 'W1') res = runW1(args.data, args.reps);
  else if (args.workload === 'W2') res = runW2(args.data, args.reps);
  else throw new Error('unsupported workload: ' + args.workload);
  process.stdout.write(res.lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: res.loadMs, query_ms: res.queryMs }) + '\n');
}

main();
