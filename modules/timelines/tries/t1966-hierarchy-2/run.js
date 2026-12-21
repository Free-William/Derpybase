// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1966-hierarchy-2 (level-2 deep dive on 1966 Apollo IMS hierarchical segments):
// Parent-partitioned parallel IMS arena: 16 SharedArrayBuffer workers each walk a
// contiguous range of parent robot root segments [rStart..rEnd) in one flat packed arena.
// Zero joins, zero cross-table lookups, zero month-boundary assumptions.
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { Worker, isMainThread, workerData } = require('worker_threads');

const W2_DAY = 19523;

function runWorkerW1(cfg, wid) {
  const { nWorkers, nRobots, nCounties, totalSlots, paidFitsI32, sabArena, sabRootOff, sabClPaidF64,
    sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM } = cfg;
  const arena = new Int32Array(sabArena);
  const rootOff = new Int32Array(sabRootOff);
  const clPaidF64 = paidFitsI32 ? null : new Float64Array(sabClPaidF64);

  const paid = new Float64Array(sabOutPaid, wid * totalSlots * 8, totalSlots);
  const mms = new Int32Array(sabOutMM, wid * totalSlots * 4, totalSlots);
  const seenC = new Uint8Array(sabOutSeenC, wid * totalSlots, totalSlots);
  const seenM = new Uint8Array(sabOutSeenM, wid * totalSlots, totalSlots);
  paid.fill(0); mms.fill(0); seenC.fill(0); seenM.fill(0);

  const rStart = Math.floor((nRobots * wid) / nWorkers);
  const rEnd = Math.floor((nRobots * (wid + 1)) / nWorkers);
  let p = rootOff[rStart];

  for (let r = rStart; r < rEnd; r++) {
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
        const slot = arena[p + 1] * nCounties;
        paid[slot] += paidFitsI32 ? arena[p + 2] : clPaidF64[arena[p + 2]];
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
            paid[slot] += pv; seenC[slot] = 1; matched = true;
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
            mms[slot]++; seenM[slot] = 1; matched = true;
          }
        }
        if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
        p += 2;
      }
    }
  }
}

function runWorkerW2(cfg, wid) {
  const { nWorkers, nRobots, nCounties, sabArena, sabRootOff, sabOutCnts } = cfg;
  const arena = new Int32Array(sabArena);
  const rootOff = new Int32Array(sabRootOff);
  const stride = nCounties * 2;
  const counts = new Int32Array(sabOutCnts, wid * stride * 4, stride);
  counts.fill(0);

  const rStart = Math.floor((nRobots * wid) / nWorkers);
  const rEnd = Math.floor((nRobots * (wid + 1)) / nWorkers);
  let p = rootOff[rStart];

  for (let r = rStart; r < rEnd; r++) {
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
}

if (!isMainThread) {
  const { cfg, wid, sabCtrl } = workerData;
  const ctrl = new Int32Array(sabCtrl);
  let lastGen = 0;
  Atomics.add(ctrl, 2, 1);
  while (true) {
    Atomics.wait(ctrl, 0, lastGen);
    const gen = Atomics.load(ctrl, 0);
    if (gen < 0) break;
    lastGen = gen;
    if (cfg.workload === 'W1') runWorkerW1(cfg, wid);
    else runWorkerW2(cfg, wid);
    Atomics.add(ctrl, 1, 1);
  }
  process.exit(0);
}

function parseArgs(argv) {
  const out = { data: '', workload: 'W1', reps: 5, threads: 0 };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--data') out.data = argv[++i];
    else if (argv[i] === '--workload') out.workload = argv[++i];
    else if (argv[i] === '--reps') out.reps = parseInt(argv[++i], 10);
    else if (argv[i] === '--threads') out.threads = parseInt(argv[++i], 10);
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

function main() {
  const args = parseArgs(process.argv);
  const avail = typeof os.availableParallelism === 'function' ? os.availableParallelism() : os.cpus().length;
  const nWorkers = args.threads > 0 ? args.threads : Math.min(16, Math.max(1, avail >= 8 ? (avail >> 1) : avail));
  const tLoad0 = performance.now();

  if (args.workload === 'W1') {
    const clRobot = readI32(args.data, 'claims', 'robot');
    const clDay = readI32(args.data, 'claims', 'service_day');
    const clMonth = readI32(args.data, 'claims', 'month');
    const clPaidRaw = readI64(args.data, 'claims', 'paid_cents');

    const mmRobot = readI32(args.data, 'mm', 'robot');
    const mmMonth = readI32(args.data, 'mm', 'month');
    const mmDay = readI32(args.data, 'mm', 'month_day');

    const tRobot = readI32(args.data, 'tall', 'robot');
    const tAttr = readI32(args.data, 'tall', 'attr');
    const tCounty = readI32(args.data, 'tall', 'county');
    const tFrom = readI32(args.data, 'tall', 'valid_from');
    const tTo = readI32(args.data, 'tall', 'valid_to');
    const tApp = readI32(args.data, 'tall', 'approved');
    const tHeld = readI32(args.data, 'tall', 'held');

    let maxRobot = 0, maxMonth = 0, maxCounty = 0, paidFitsI32 = true;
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

    const nSpan = new Int32Array(nRobots);
    const nCl = new Int32Array(nRobots);
    const nMM = new Int32Array(nRobots);
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) nSpan[tRobot[i]]++;
    }
    for (let i = 0; i < clRobot.length; i++) nCl[clRobot[i]]++;
    for (let i = 0; i < mmRobot.length; i++) nMM[mmRobot[i]]++;

    const sabRootOff = new SharedArrayBuffer((nRobots + 1) * 4);
    const rootOff = new Int32Array(sabRootOff);
    const spanCur = new Int32Array(nRobots);
    const clCur = new Int32Array(nRobots);
    const mmCur = new Int32Array(nRobots);
    let pos = 0;
    for (let r = 0; r < nRobots; r++) {
      rootOff[r] = pos;
      spanCur[r] = pos + 1; pos += 1 + nSpan[r] * 3;
      clCur[r] = pos + 1; pos += 1 + nCl[r] * 3;
      mmCur[r] = pos + 1; pos += 1 + nMM[r] * 2;
    }
    rootOff[nRobots] = pos;

    const sabArena = new SharedArrayBuffer(pos * 4);
    const arena = new Int32Array(sabArena);
    for (let r = 0; r < nRobots; r++) {
      arena[spanCur[r] - 1] = nSpan[r];
      arena[clCur[r] - 1] = nCl[r];
      arena[mmCur[r] - 1] = nMM[r];
    }
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
        const r = tRobot[i], p = spanCur[r];
        arena[p] = tFrom[i]; arena[p + 1] = tTo[i]; arena[p + 2] = tCounty[i];
        spanCur[r] = p + 3;
      }
    }
    let sabClPaidF64 = null;
    if (!paidFitsI32) {
      sabClPaidF64 = new SharedArrayBuffer(clPaidRaw.length * 8);
      const dst = new Float64Array(sabClPaidF64);
      for (let i = 0; i < clPaidRaw.length; i++) dst[i] = Number(clPaidRaw[i]);
    }
    for (let i = 0; i < clRobot.length; i++) {
      const r = clRobot[i], p = clCur[r];
      arena[p] = clDay[i]; arena[p + 1] = clMonth[i]; arena[p + 2] = paidFitsI32 ? Number(clPaidRaw[i]) : i;
      clCur[r] = p + 3;
    }
    for (let i = 0; i < mmRobot.length; i++) {
      const r = mmRobot[i], p = mmCur[r];
      arena[p] = mmDay[i]; arena[p + 1] = mmMonth[i];
      mmCur[r] = p + 2;
    }

    const sabOutPaid = new SharedArrayBuffer(nWorkers * totalSlots * 8);
    const sabOutMM = new SharedArrayBuffer(nWorkers * totalSlots * 4);
    const sabOutSeenC = new SharedArrayBuffer(nWorkers * totalSlots);
    const sabOutSeenM = new SharedArrayBuffer(nWorkers * totalSlots);

    const cfg = {
      workload: 'W1', nWorkers, nRobots, nCounties, totalSlots, paidFitsI32,
      sabArena, sabRootOff, sabClPaidF64, sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM,
    };
    const sabCtrl = new SharedArrayBuffer(16);
    const ctrl = new Int32Array(sabCtrl);
    for (let w = 1; w < nWorkers; w++) new Worker(__filename, { workerData: { cfg, wid: w, sabCtrl } });
    while (Atomics.load(ctrl, 2) < nWorkers - 1) {}
    const loadMs = performance.now() - tLoad0;

    const allPaid = new Float64Array(sabOutPaid);
    const allMM = new Int32Array(sabOutMM);
    const allSeenC = new Uint8Array(sabOutSeenC);
    const allSeenM = new Uint8Array(sabOutSeenM);
    const fPaid = new Float64Array(totalSlots);
    const fMM = new Int32Array(totalSlots);
    const fSeenC = new Uint8Array(totalSlots);
    const fSeenM = new Uint8Array(totalSlots);

    const queryMs = [];
    for (let rep = 0; rep < args.reps; rep++) {
      const t0 = performance.now();
      Atomics.store(ctrl, 1, 0);
      Atomics.store(ctrl, 0, rep + 1);
      Atomics.notify(ctrl, 0, nWorkers - 1);
      runWorkerW1(cfg, 0);
      while (Atomics.load(ctrl, 1) < nWorkers - 1) {}
      fPaid.set(allPaid.subarray(0, totalSlots));
      fMM.set(allMM.subarray(0, totalSlots));
      fSeenC.set(allSeenC.subarray(0, totalSlots));
      fSeenM.set(allSeenM.subarray(0, totalSlots));
      for (let w = 1; w < nWorkers; w++) {
        const off = w * totalSlots;
        for (let s = 0; s < totalSlots; s++) {
          fPaid[s] += allPaid[off + s];
          fMM[s] += allMM[off + s];
          fSeenC[s] |= allSeenC[off + s];
          fSeenM[s] |= allSeenM[off + s];
        }
      }
      queryMs.push(performance.now() - t0);
    }
    Atomics.store(ctrl, 0, -1);
    Atomics.notify(ctrl, 0, nWorkers - 1);

    const lines = [];
    for (let m = 0; m < nMonths; m++) {
      const base = m * nCounties;
      for (let ci = 0; ci < nCounties; ci++) {
        const s = base + ci;
        if (fSeenC[s] || fSeenM[s]) lines.push(`${m},${ci - 1},${Math.trunc(fPaid[s])},${fMM[s]}`);
      }
    }
    process.stdout.write(lines.join('\n') + '\n');
    process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
    return;
  }

  if (args.workload === 'W2') {
    const tRowno = readI32(args.data, 'tall', 'rowno');
    const tRobot = readI32(args.data, 'tall', 'robot');
    const tAttr = readI32(args.data, 'tall', 'attr');
    const tCounty = readI32(args.data, 'tall', 'county');
    const tFrom = readI32(args.data, 'tall', 'valid_from');
    const tTo = readI32(args.data, 'tall', 'valid_to');
    const tApp = readI32(args.data, 'tall', 'approved');
    const tHeld = readI32(args.data, 'tall', 'held');

    let maxRobot = 0, maxCounty = 0;
    for (let i = 0; i < tRobot.length; i++) {
      if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
      if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
    const nRobots = maxRobot + 1;
    const nCounties = maxCounty + 2;
    const nSeg = new Int32Array(nRobots);
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tHeld[i] === 0) nSeg[tRobot[i]]++;
    }
    const sabRootOff = new SharedArrayBuffer((nRobots + 1) * 4);
    const rootOff = new Int32Array(sabRootOff);
    const segCur = new Int32Array(nRobots);
    let pos = 0;
    for (let r = 0; r < nRobots; r++) {
      rootOff[r] = pos;
      segCur[r] = pos + 1;
      pos += 1 + nSeg[r] * 5;
    }
    rootOff[nRobots] = pos;
    const sabArena = new SharedArrayBuffer(pos * 4);
    const arena = new Int32Array(sabArena);
    for (let r = 0; r < nRobots; r++) arena[segCur[r] - 1] = nSeg[r];
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tHeld[i] === 0) {
        const r = tRobot[i], p = segCur[r];
        arena[p] = tCounty[i]; arena[p + 1] = tFrom[i]; arena[p + 2] = tTo[i];
        arena[p + 3] = tApp[i]; arena[p + 4] = tRowno[i];
        segCur[r] = p + 5;
      }
    }
    const stride = nCounties * 2;
    const sabOutCnts = new SharedArrayBuffer(nWorkers * stride * 4);
    const cfg = { workload: 'W2', nWorkers, nRobots, nCounties, sabArena, sabRootOff, sabOutCnts };
    const sabCtrl = new SharedArrayBuffer(16);
    const ctrl = new Int32Array(sabCtrl);
    for (let w = 1; w < nWorkers; w++) new Worker(__filename, { workerData: { cfg, wid: w, sabCtrl } });
    while (Atomics.load(ctrl, 2) < nWorkers - 1) {}
    const loadMs = performance.now() - tLoad0;

    const allCnts = new Int32Array(sabOutCnts);
    const fCnts = new Int32Array(stride);
    const queryMs = [];
    for (let rep = 0; rep < args.reps; rep++) {
      const t0 = performance.now();
      Atomics.store(ctrl, 1, 0);
      Atomics.store(ctrl, 0, rep + 1);
      Atomics.notify(ctrl, 0, nWorkers - 1);
      runWorkerW2(cfg, 0);
      while (Atomics.load(ctrl, 1) < nWorkers - 1) {}
      fCnts.fill(0);
      for (let w = 0; w < nWorkers; w++) {
        const off = w * stride;
        for (let s = 0; s < stride; s++) fCnts[s] += allCnts[off + s];
      }
      queryMs.push(performance.now() - t0);
    }
    Atomics.store(ctrl, 0, -1);
    Atomics.notify(ctrl, 0, nWorkers - 1);

    const lines = [];
    for (let ci = 0; ci < nCounties; ci++) {
      for (let a = 0; a < 2; a++) {
        const cnt = fCnts[ci * 2 + a];
        if (cnt > 0) lines.push(`${ci - 1},${a},${cnt}`);
      }
    }
    process.stdout.write(lines.join('\n') + '\n');
    process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
    return;
  }
  throw new Error('unsupported workload: ' + args.workload);
}

main();
