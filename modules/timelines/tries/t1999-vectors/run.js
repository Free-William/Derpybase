// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1999-vectors (1999: MonetDB/X100; DuckDB today).
// Vectorized execution in 1,024-value cache-resident chunks (selection vectors +
// vectorized probe + vectorized scatter-aggregate) across a persistent SharedArrayBuffer
// worker pool with Atomics barrier synchronization.
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { Worker, isMainThread, workerData } = require('worker_threads');

const VEC = 1024;

function runWorkerW1(cfg, wid) {
  const {
    nWorkers, nCounties, totalSlots, clLen, mmLen, paidIsI32,
    sabFastCounty, sabFastFrom, sabFastTo, sabSpanOff, sabSpanFrom, sabSpanTo, sabSpanCounty,
    sabClRobot, sabClDay, sabClMonth, sabClPaid,
    sabMmRobot, sabMmDay, sabMmMonth,
    sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM,
  } = cfg;

  const fastCounty = new Int32Array(sabFastCounty);
  const fastFrom = new Int32Array(sabFastFrom);
  const fastTo = new Int32Array(sabFastTo);
  const spanOff = new Int32Array(sabSpanOff);
  const spanFrom = new Int32Array(sabSpanFrom);
  const spanTo = new Int32Array(sabSpanTo);
  const spanCounty = new Int16Array(sabSpanCounty);

  const clRobot = new Int32Array(sabClRobot);
  const clDay = new Int32Array(sabClDay);
  const clMonth = new Uint8Array(sabClMonth);
  const clPaid = paidIsI32 ? new Int32Array(sabClPaid) : new Float64Array(sabClPaid);

  const mmRobot = new Int32Array(sabMmRobot);
  const mmDay = new Int32Array(sabMmDay);
  const mmMonth = new Uint8Array(sabMmMonth);

  const paid = new Float64Array(sabOutPaid, wid * totalSlots * 8, totalSlots);
  const mms = new Int32Array(sabOutMM, wid * totalSlots * 4, totalSlots);
  const seenC = new Uint8Array(sabOutSeenC, wid * totalSlots, totalSlots);
  const seenM = new Uint8Array(sabOutSeenM, wid * totalSlots, totalSlots);
  paid.fill(0); mms.fill(0); seenC.fill(0); seenM.fill(0);

  // L1-resident 1,024-value vector buffers
  const vecSlot = new Int32Array(VEC);
  const vecMultiIdx = new Int32Array(VEC);

  const clStart = Math.floor((clLen * wid) / nWorkers);
  const clEnd = Math.floor((clLen * (wid + 1)) / nWorkers);
  for (let base = clStart; base < clEnd; base += VEC) {
    const len = base + VEC <= clEnd ? VEC : (clEnd - base);
    let nMulti = 0;
    // Vector operator 1: probe as-of county + encode group slot
    for (let k = 0; k < len; k++) {
      const idx = base + k;
      const r = clRobot[idx];
      const fc = fastCounty[r];
      if (fc >= 0) {
        const day = clDay[idx];
        vecSlot[k] = clMonth[idx] * nCounties + ((day >= fastFrom[r] && day < fastTo[r]) ? (fc + 1) : 0);
      } else if (fc === -1) {
        vecSlot[k] = clMonth[idx] * nCounties;
      } else {
        vecSlot[k] = -1;
        vecMultiIdx[nMulti++] = idx;
      }
    }
    // Vector operator 2: scatter-add fast lanes
    for (let k = 0; k < len; k++) {
      const slot = vecSlot[k];
      if (slot >= 0) {
        paid[slot] += clPaid[base + k];
        seenC[slot] = 1;
      }
    }
    // Vector operator 3: exact multi-span lane (handles arbitrary spans & overlaps)
    for (let j = 0; j < nMulti; j++) {
      const idx = vecMultiIdx[j];
      const r = clRobot[idx];
      const day = clDay[idx];
      const mBase = clMonth[idx] * nCounties;
      const p = clPaid[idx];
      const s0 = spanOff[r], s1 = spanOff[r + 1];
      let matched = false;
      for (let s = s0; s < s1; s++) {
        if (day >= spanFrom[s] && day < spanTo[s]) {
          const slot = mBase + spanCounty[s] + 1;
          paid[slot] += p;
          seenC[slot] = 1;
          matched = true;
        }
      }
      if (!matched) { paid[mBase] += p; seenC[mBase] = 1; }
    }
  }

  const mmStart = Math.floor((mmLen * wid) / nWorkers);
  const mmEnd = Math.floor((mmLen * (wid + 1)) / nWorkers);
  for (let base = mmStart; base < mmEnd; base += VEC) {
    const len = base + VEC <= mmEnd ? VEC : (mmEnd - base);
    let nMulti = 0;
    for (let k = 0; k < len; k++) {
      const idx = base + k;
      const r = mmRobot[idx];
      const fc = fastCounty[r];
      if (fc >= 0) {
        const day = mmDay[idx];
        vecSlot[k] = mmMonth[idx] * nCounties + ((day >= fastFrom[r] && day < fastTo[r]) ? (fc + 1) : 0);
      } else if (fc === -1) {
        vecSlot[k] = mmMonth[idx] * nCounties;
      } else {
        vecSlot[k] = -1;
        vecMultiIdx[nMulti++] = idx;
      }
    }
    for (let k = 0; k < len; k++) {
      const slot = vecSlot[k];
      if (slot >= 0) {
        mms[slot]++;
        seenM[slot] = 1;
      }
    }
    for (let j = 0; j < nMulti; j++) {
      const idx = vecMultiIdx[j];
      const r = mmRobot[idx];
      const day = mmDay[idx];
      const mBase = mmMonth[idx] * nCounties;
      const s0 = spanOff[r], s1 = spanOff[r + 1];
      let matched = false;
      for (let s = s0; s < s1; s++) {
        if (day >= spanFrom[s] && day < spanTo[s]) {
          const slot = mBase + spanCounty[s] + 1;
          mms[slot]++;
          seenM[slot] = 1;
          matched = true;
        }
      }
      if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
    }
  }
}

function runWorkerW3(cfg, wid) {
  const { nWorkers, n, nYears, totalSlots, paidIsI32, sabStatus, sabCat, sabYearOff, sabPaid, sabOutSums, sabOutCnts } = cfg;
  const status = new Uint8Array(sabStatus);
  const cat = new Uint8Array(sabCat);
  const yearOff = new Uint8Array(sabYearOff);
  const paid = paidIsI32 ? new Int32Array(sabPaid) : new Float64Array(sabPaid);

  const sums = new Float64Array(sabOutSums, wid * totalSlots * 8, totalSlots);
  const cnts = new Int32Array(sabOutCnts, wid * totalSlots * 4, totalSlots);
  sums.fill(0); cnts.fill(0);

  // L1-resident 1,024-value selection vector + key vector
  const sel = new Int32Array(VEC);
  const keys = new Uint16Array(VEC);

  const start = Math.floor((n * wid) / nWorkers);
  const end = Math.floor((n * (wid + 1)) / nWorkers);
  for (let base = start; base < end; base += VEC) {
    const lim = base + VEC <= end ? base + VEC : end;
    let k = 0;
    // Vector operator 1: filter status != 1 into selection vector
    for (let i = base; i < lim; i++) {
      if (status[i] !== 1) sel[k++] = i;
    }
    // Vector operator 2: compute group keys
    for (let j = 0; j < k; j++) {
      const idx = sel[j];
      keys[j] = cat[idx] * nYears + yearOff[idx];
    }
    // Vector operator 3: scatter-aggregate
    for (let j = 0; j < k; j++) {
      const slot = keys[j];
      sums[slot] += paid[sel[j]];
      cnts[slot]++;
    }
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
    else runWorkerW3(cfg, wid);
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

function toSABCopy(typedArr) {
  const sab = new SharedArrayBuffer(typedArr.byteLength);
  new Uint8Array(sab).set(new Uint8Array(typedArr.buffer, typedArr.byteOffset, typedArr.byteLength));
  return sab;
}

function packU8SAB(src, sub) {
  const n = src.length;
  const sab = new SharedArrayBuffer(n);
  const dst = new Uint8Array(sab);
  if (sub) { for (let i = 0; i < n; i++) dst[i] = src[i] - sub; }
  else { for (let i = 0; i < n; i++) dst[i] = src[i]; }
  return sab;
}

function packPaidSAB(bi) {
  const n = bi.length;
  let fitsI32 = true;
  for (let i = 0; i < n; i++) {
    const v = bi[i];
    if (v < -2147483648n || v > 2147483647n) { fitsI32 = false; break; }
  }
  if (fitsI32) {
    const sab = new SharedArrayBuffer(n * 4);
    const dst = new Int32Array(sab);
    for (let i = 0; i < n; i++) dst[i] = Number(bi[i]);
    return { sab, isI32: true };
  }
  const sab = new SharedArrayBuffer(n * 8);
  const dst = new Float64Array(sab);
  for (let i = 0; i < n; i++) dst[i] = Number(bi[i]);
  return { sab, isI32: false };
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
    const clPaid = readI64(args.data, 'claims', 'paid_cents');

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

    let maxRobot = 0, maxMonth = 0, maxCounty = 0;
    for (let i = 0; i < clRobot.length; i++) {
      if (clRobot[i] > maxRobot) maxRobot = clRobot[i];
      if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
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

    const counts = new Int32Array(nRobots);
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) counts[tRobot[i]]++;
    }
    const sabFastCounty = new SharedArrayBuffer(nRobots * 4);
    const sabFastFrom = new SharedArrayBuffer(nRobots * 4);
    const sabFastTo = new SharedArrayBuffer(nRobots * 4);
    const sabSpanOff = new SharedArrayBuffer((nRobots + 1) * 4);
    const fastCounty = new Int32Array(sabFastCounty);
    const fastFrom = new Int32Array(sabFastFrom);
    const fastTo = new Int32Array(sabFastTo);
    const spanOff = new Int32Array(sabSpanOff);
    let multiCount = 0;
    for (let r = 0; r < nRobots; r++) {
      const c = counts[r];
      spanOff[r] = multiCount;
      if (c === 0) fastCounty[r] = -1;
      else if (c === 1) fastCounty[r] = -3;
      else { fastCounty[r] = -2; multiCount += c; }
    }
    spanOff[nRobots] = multiCount;
    const cur = spanOff.slice(0, nRobots);
    const sabSpanFrom = new SharedArrayBuffer(Math.max(4, multiCount * 4));
    const sabSpanTo = new SharedArrayBuffer(Math.max(4, multiCount * 4));
    const sabSpanCounty = new SharedArrayBuffer(Math.max(2, multiCount * 2));
    const spanFrom = new Int32Array(sabSpanFrom);
    const spanTo = new Int32Array(sabSpanTo);
    const spanCounty = new Int16Array(sabSpanCounty);

    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] !== 0 || tApp[i] !== 1 || tHeld[i] !== 0 || tCounty[i] < 0) continue;
      const r = tRobot[i];
      if (fastCounty[r] === -3) {
        fastCounty[r] = tCounty[i]; fastFrom[r] = tFrom[i]; fastTo[r] = tTo[i];
      } else if (fastCounty[r] === -2) {
        const p = cur[r]++;
        spanFrom[p] = tFrom[i]; spanTo[p] = tTo[i]; spanCounty[p] = tCounty[i];
      }
    }

    const paidPack = packPaidSAB(clPaid);
    const sabOutPaid = new SharedArrayBuffer(nWorkers * totalSlots * 8);
    const sabOutMM = new SharedArrayBuffer(nWorkers * totalSlots * 4);
    const sabOutSeenC = new SharedArrayBuffer(nWorkers * totalSlots);
    const sabOutSeenM = new SharedArrayBuffer(nWorkers * totalSlots);

    const cfg = {
      workload: 'W1', nWorkers, nCounties, totalSlots,
      clLen: clRobot.length, mmLen: mmRobot.length, paidIsI32: paidPack.isI32,
      sabFastCounty, sabFastFrom, sabFastTo, sabSpanOff, sabSpanFrom, sabSpanTo, sabSpanCounty,
      sabClRobot: toSABCopy(clRobot), sabClDay: toSABCopy(clDay), sabClMonth: packU8SAB(clMonth, 0), sabClPaid: paidPack.sab,
      sabMmRobot: toSABCopy(mmRobot), sabMmDay: toSABCopy(mmDay), sabMmMonth: packU8SAB(mmMonth, 0),
      sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM,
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

  if (args.workload === 'W3') {
    const status = readI32(args.data, 'claims', 'status');
    const cat = readI32(args.data, 'claims', 'category');
    const year = readI32(args.data, 'claims', 'year');
    const paid = readI64(args.data, 'claims', 'paid_cents');
    const n = status.length;
    let minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
    for (let i = 0; i < n; i++) {
      if (year[i] < minYear) minYear = year[i];
      if (year[i] > maxYear) maxYear = year[i];
      if (cat[i] > maxCat) maxCat = cat[i];
    }
    const nYears = maxYear - minYear + 1;
    const nCats = maxCat + 1;
    const totalSlots = nCats * nYears;

    const paidPack = packPaidSAB(paid);
    const sabOutSums = new SharedArrayBuffer(nWorkers * totalSlots * 8);
    const sabOutCnts = new SharedArrayBuffer(nWorkers * totalSlots * 4);
    const cfg = {
      workload: 'W3', nWorkers, n, nYears, totalSlots, paidIsI32: paidPack.isI32,
      sabStatus: packU8SAB(status, 0), sabCat: packU8SAB(cat, 0), sabYearOff: packU8SAB(year, minYear),
      sabPaid: paidPack.sab, sabOutSums, sabOutCnts,
    };

    const sabCtrl = new SharedArrayBuffer(16);
    const ctrl = new Int32Array(sabCtrl);
    for (let w = 1; w < nWorkers; w++) new Worker(__filename, { workerData: { cfg, wid: w, sabCtrl } });
    while (Atomics.load(ctrl, 2) < nWorkers - 1) {}
    const loadMs = performance.now() - tLoad0;

    const allSums = new Float64Array(sabOutSums);
    const allCnts = new Int32Array(sabOutCnts);
    const fSums = new Float64Array(totalSlots);
    const fCnts = new Int32Array(totalSlots);

    const queryMs = [];
    for (let rep = 0; rep < args.reps; rep++) {
      const t0 = performance.now();
      Atomics.store(ctrl, 1, 0);
      Atomics.store(ctrl, 0, rep + 1);
      Atomics.notify(ctrl, 0, nWorkers - 1);
      runWorkerW3(cfg, 0);
      while (Atomics.load(ctrl, 1) < nWorkers - 1) {}
      fSums.fill(0); fCnts.fill(0);
      for (let w = 0; w < nWorkers; w++) {
        const off = w * totalSlots;
        for (let s = 0; s < totalSlots; s++) {
          fSums[s] += allSums[off + s];
          fCnts[s] += allCnts[off + s];
        }
      }
      queryMs.push(performance.now() - t0);
    }
    Atomics.store(ctrl, 0, -1);
    Atomics.notify(ctrl, 0, nWorkers - 1);

    const lines = [];
    for (let c = 0; c < nCats; c++) {
      for (let y = 0; y < nYears; y++) {
        const s = c * nYears + y;
        if (fCnts[s] > 0) lines.push(`${c},${y + minYear},${Math.trunc(fSums[s])},${fCnts[s]}`);
      }
    }
    process.stdout.write(lines.join('\n') + '\n');
    process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
    return;
  }
  throw new Error('unsupported workload: ' + args.workload);
}

main();
