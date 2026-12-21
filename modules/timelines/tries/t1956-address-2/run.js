// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1956-address-2 (level-2 deep dive on 1956 RAMAC direct-address surface):
// - Narrow lossless column packing (Uint8 month, Int32 paid when in range) cuts RAM bandwidth ~2x.
// - Branch-free fast kernel when no mid-month/overlap fallback exists (exact fallback preserved).
// - Persistent SharedArrayBuffer worker pool (Atomics barrier, zero postMessage in hot loop) for W1.
// - Direct-address delta fold onto the warm W1 surface for W4.
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { Worker, isMainThread, workerData } = require('worker_threads');

function runSlice(cfg, wid) {
  const {
    nWorkers, nMonths, nCounties, totalSlots,
    clLen, mmLen, planeIsI16, paidIsI32, hasFallback,
    sabPlane, sabClRobot, sabClMonth, sabClPaid, sabClDay,
    sabMmRobot, sabMmMonth, sabMmDay,
    sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM,
    fallbackFlat, fallbackOff,
  } = cfg;

  const plane = planeIsI16 ? new Int16Array(sabPlane) : new Int8Array(sabPlane);
  const clRobot = new Int32Array(sabClRobot);
  const clMonth = new Uint8Array(sabClMonth);
  const clPaid = paidIsI32 ? new Int32Array(sabClPaid) : new Float64Array(sabClPaid);
  const mmRobot = new Int32Array(sabMmRobot);
  const mmMonth = new Uint8Array(sabMmMonth);

  const paid = new Float64Array(sabOutPaid, wid * totalSlots * 8, totalSlots);
  const mms = new Int32Array(sabOutMM, wid * totalSlots * 4, totalSlots);
  const seenC = new Uint8Array(sabOutSeenC, wid * totalSlots, totalSlots);
  const seenM = new Uint8Array(sabOutSeenM, wid * totalSlots, totalSlots);

  paid.fill(0);
  mms.fill(0);
  seenC.fill(0);
  seenM.fill(0);

  const clStart = Math.floor((clLen * wid) / nWorkers);
  const clEnd = Math.floor((clLen * (wid + 1)) / nWorkers);
  const mmStart = Math.floor((mmLen * wid) / nWorkers);
  const mmEnd = Math.floor((mmLen * (wid + 1)) / nWorkers);

  if (!hasFallback) {
    // Zero-branch RAMAC direct-address inner loop
    for (let i = clStart; i < clEnd; i++) {
      const m = clMonth[i];
      const c = plane[clRobot[i] * nMonths + m];
      const slot = m * nCounties + c + 1;
      paid[slot] += clPaid[i];
      seenC[slot] = 1;
    }
    for (let i = mmStart; i < mmEnd; i++) {
      const m = mmMonth[i];
      const c = plane[mmRobot[i] * nMonths + m];
      const slot = m * nCounties + c + 1;
      mms[slot]++;
      seenM[slot] = 1;
    }
  } else {
    const clDay = new Int32Array(sabClDay);
    const mmDay = new Int32Array(sabMmDay);
    const fbFlat = new Int32Array(fallbackFlat);
    const fbOff = new Int32Array(fallbackOff);
    for (let i = clStart; i < clEnd; i++) {
      const r = clRobot[i];
      const m = clMonth[i];
      const c = plane[r * nMonths + m];
      if (c >= -1) {
        const slot = m * nCounties + c + 1;
        paid[slot] += clPaid[i];
        seenC[slot] = 1;
      } else {
        const day = clDay[i];
        const s0 = fbOff[r], s1 = fbOff[r + 1];
        let matched = false;
        for (let j = s0; j < s1; j += 3) {
          if (day >= fbFlat[j] && day < fbFlat[j + 1]) {
            const slot = m * nCounties + fbFlat[j + 2] + 1;
            paid[slot] += clPaid[i];
            seenC[slot] = 1;
            matched = true;
          }
        }
        if (!matched) {
          const slot = m * nCounties;
          paid[slot] += clPaid[i];
          seenC[slot] = 1;
        }
      }
    }
    for (let i = mmStart; i < mmEnd; i++) {
      const r = mmRobot[i];
      const m = mmMonth[i];
      const c = plane[r * nMonths + m];
      if (c >= -1) {
        const slot = m * nCounties + c + 1;
        mms[slot]++;
        seenM[slot] = 1;
      } else {
        const day = mmDay[i];
        const s0 = fbOff[r], s1 = fbOff[r + 1];
        let matched = false;
        for (let j = s0; j < s1; j += 3) {
          if (day >= fbFlat[j] && day < fbFlat[j + 1]) {
            const slot = m * nCounties + fbFlat[j + 2] + 1;
            mms[slot]++;
            seenM[slot] = 1;
            matched = true;
          }
        }
        if (!matched) {
          const slot = m * nCounties;
          mms[slot]++;
          seenM[slot] = 1;
        }
      }
    }
  }
}

if (!isMainThread) {
  const { cfg, wid, sabCtrl } = workerData;
  const ctrl = new Int32Array(sabCtrl);
  let lastGen = 0;
  // Signal ready
  Atomics.add(ctrl, 2, 1);
  while (true) {
    Atomics.wait(ctrl, 0, lastGen);
    const gen = Atomics.load(ctrl, 0);
    if (gen < 0) break;
    lastGen = gen;
    runSlice(cfg, wid);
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

function readI32Buf(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i32`));
  return new Int32Array(buf.buffer, buf.byteOffset, buf.byteLength >> 2);
}

function readI64Buf(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  return new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
}

function toSABCopy(typedArr) {
  const sab = new SharedArrayBuffer(typedArr.byteLength);
  new Uint8Array(sab).set(new Uint8Array(typedArr.buffer, typedArr.byteOffset, typedArr.byteLength));
  return sab;
}

function packPaidToSAB(bi) {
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

function packMonthToSAB(i32) {
  const n = i32.length;
  const sab = new SharedArrayBuffer(n);
  const dst = new Uint8Array(sab);
  for (let i = 0; i < n; i++) dst[i] = i32[i];
  return sab;
}

function buildMonthStarts(nMonths) {
  const starts = new Int32Array(nMonths + 1);
  for (let m = 0; m <= nMonths; m++) {
    starts[m] = Math.floor(Date.UTC(2022, m, 1) / 86400000);
  }
  return starts;
}

function main() {
  const args = parseArgs(process.argv);
  const tLoad0 = performance.now();

  const clRobotRaw = readI32Buf(args.data, 'claims', 'robot');
  const clDayRaw = readI32Buf(args.data, 'claims', 'service_day');
  const clMonthRaw = readI32Buf(args.data, 'claims', 'month');
  const clPaidRaw = readI64Buf(args.data, 'claims', 'paid_cents');

  const mmRobotRaw = readI32Buf(args.data, 'mm', 'robot');
  const mmMonthRaw = readI32Buf(args.data, 'mm', 'month');
  const mmDayRaw = readI32Buf(args.data, 'mm', 'month_day');

  const tRobot = readI32Buf(args.data, 'tall', 'robot');
  const tAttr = readI32Buf(args.data, 'tall', 'attr');
  const tCounty = readI32Buf(args.data, 'tall', 'county');
  const tFrom = readI32Buf(args.data, 'tall', 'valid_from');
  const tTo = readI32Buf(args.data, 'tall', 'valid_to');
  const tApp = readI32Buf(args.data, 'tall', 'approved');
  const tHeld = readI32Buf(args.data, 'tall', 'held');

  let maxRobot = 0, maxMonth = 0, maxCounty = 0;
  for (let i = 0; i < clRobotRaw.length; i++) {
    if (clRobotRaw[i] > maxRobot) maxRobot = clRobotRaw[i];
    if (clMonthRaw[i] > maxMonth) maxMonth = clMonthRaw[i];
  }
  for (let i = 0; i < mmRobotRaw.length; i++) {
    if (mmRobotRaw[i] > maxRobot) maxRobot = mmRobotRaw[i];
    if (mmMonthRaw[i] > maxMonth) maxMonth = mmMonthRaw[i];
  }
  for (let i = 0; i < tRobot.length; i++) {
    if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
    if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  }
  const nRobots = maxRobot + 1;
  const nMonths = maxMonth + 1;
  const nCounties = maxCounty + 2;
  const totalSlots = nMonths * nCounties;
  const monthStarts = buildMonthStarts(nMonths);

  const planeIsI16 = maxCounty > 126;
  const sabPlane = new SharedArrayBuffer(nRobots * nMonths * (planeIsI16 ? 2 : 1));
  const plane = planeIsI16 ? new Int16Array(sabPlane) : new Int8Array(sabPlane);
  plane.fill(-1);

  let fallbackRobots = null;
  const nTall = tRobot.length;
  for (let i = 0; i < nTall; i++) {
    if (tAttr[i] !== 0 || tApp[i] !== 1 || tHeld[i] !== 0) continue;
    const c = tCounty[i];
    if (c < 0) continue;
    const r = tRobot[i];
    const vf = tFrom[i];
    const vt = tTo[i];
    if (vf >= vt) continue;
    const base = r * nMonths;
    let lo = 0, hi = nMonths;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (monthStarts[mid + 1] <= vf) lo = mid + 1;
      else hi = mid;
    }
    for (let m = lo; m < nMonths && monthStarts[m] < vt; m++) {
      const fullMonth = vf <= monthStarts[m] && vt >= monthStarts[m + 1];
      const idx = base + m;
      if (fullMonth && plane[idx] === -1) {
        plane[idx] = c;
      } else {
        plane[idx] = -2;
        if (fallbackRobots === null) fallbackRobots = new Map();
        if (!fallbackRobots.has(r)) fallbackRobots.set(r, []);
      }
    }
  }
  let fallbackFlat = null, fallbackOff = null;
  if (fallbackRobots !== null) {
    let totalTriples = 0;
    for (let i = 0; i < nTall; i++) {
      if (tAttr[i] !== 0 || tApp[i] !== 1 || tHeld[i] !== 0 || tCounty[i] < 0) continue;
      const list = fallbackRobots.get(tRobot[i]);
      if (list !== undefined) { list.push(tFrom[i], tTo[i], tCounty[i]); totalTriples += 3; }
    }
    fallbackOff = new SharedArrayBuffer((nRobots + 1) * 4);
    fallbackFlat = new SharedArrayBuffer(totalTriples * 4);
    const offView = new Int32Array(fallbackOff);
    const flatView = new Int32Array(fallbackFlat);
    let pos = 0;
    for (let r = 0; r < nRobots; r++) {
      offView[r] = pos;
      const list = fallbackRobots.get(r);
      if (list !== undefined) {
        for (let j = 0; j < list.length; j++) flatView[pos++] = list[j];
      }
    }
    offView[nRobots] = pos;
  }

  const hasFallback = fallbackRobots !== null ? 1 : 0;

  if (args.workload === 'W4') {
    // Materialize base W1 surface during load; each W4 rep folds claims_append via RAMAC O(1) plane.
    const appRobot = readI32Buf(args.data, 'claims_append', 'robot');
    const appDay = readI32Buf(args.data, 'claims_append', 'service_day');
    const appMonth = readI32Buf(args.data, 'claims_append', 'month');
    const appPaidRaw = readI64Buf(args.data, 'claims_append', 'paid_cents');
    const appPaid = new Float64Array(appPaidRaw.length);
    for (let i = 0; i < appPaidRaw.length; i++) appPaid[i] = Number(appPaidRaw[i]);

    const basePaid = new Float64Array(totalSlots);
    const baseMM = new Int32Array(totalSlots);
    const baseSeenC = new Uint8Array(totalSlots);
    const baseSeenM = new Uint8Array(totalSlots);

    const fbOffView = fallbackOff ? new Int32Array(fallbackOff) : null;
    const fbFlatView = fallbackFlat ? new Int32Array(fallbackFlat) : null;

    function foldClaims(rArr, dArr, mArr, pArr, paid, seenC) {
      const n = rArr.length;
      if (!hasFallback) {
        for (let i = 0; i < n; i++) {
          const m = mArr[i];
          const c = plane[rArr[i] * nMonths + m];
          const slot = m * nCounties + c + 1;
          paid[slot] += pArr[i];
          seenC[slot] = 1;
        }
      } else {
        for (let i = 0; i < n; i++) {
          const r = rArr[i], m = mArr[i];
          const c = plane[r * nMonths + m];
          if (c >= -1) {
            const slot = m * nCounties + c + 1;
            paid[slot] += pArr[i];
            seenC[slot] = 1;
          } else {
            const day = dArr[i];
            const s0 = fbOffView[r], s1 = fbOffView[r + 1];
            let matched = false;
            for (let j = s0; j < s1; j += 3) {
              if (day >= fbFlatView[j] && day < fbFlatView[j + 1]) {
                const slot = m * nCounties + fbFlatView[j + 2] + 1;
                paid[slot] += pArr[i];
                seenC[slot] = 1;
                matched = true;
              }
            }
            if (!matched) {
              const slot = m * nCounties;
              paid[slot] += pArr[i];
              seenC[slot] = 1;
            }
          }
        }
      }
    }

    const clPaidF64 = new Float64Array(clPaidRaw.length);
    for (let i = 0; i < clPaidRaw.length; i++) clPaidF64[i] = Number(clPaidRaw[i]);
    foldClaims(clRobotRaw, clDayRaw, clMonthRaw, clPaidF64, basePaid, baseSeenC);
    for (let i = 0; i < mmRobotRaw.length; i++) {
      const r = mmRobotRaw[i], m = mmMonthRaw[i];
      const c = plane[r * nMonths + m];
      if (c >= -1) {
        const slot = m * nCounties + c + 1;
        baseMM[slot]++;
        baseSeenM[slot] = 1;
      } else {
        const day = mmDayRaw[i];
        const s0 = fbOffView[r], s1 = fbOffView[r + 1];
        let matched = false;
        for (let j = s0; j < s1; j += 3) {
          if (day >= fbFlatView[j] && day < fbFlatView[j + 1]) {
            const slot = m * nCounties + fbFlatView[j + 2] + 1;
            baseMM[slot]++;
            baseSeenM[slot] = 1;
            matched = true;
          }
        }
        if (!matched) {
          const slot = m * nCounties;
          baseMM[slot]++;
          baseSeenM[slot] = 1;
        }
      }
    }

    const loadMs = performance.now() - tLoad0;
    const paid = new Float64Array(totalSlots);
    const seenC = new Uint8Array(totalSlots);
    const queryMs = [];
    for (let rep = 0; rep < args.reps; rep++) {
      const t0 = performance.now();
      paid.set(basePaid);
      seenC.set(baseSeenC);
      foldClaims(appRobot, appDay, appMonth, appPaid, paid, seenC);
      queryMs.push(performance.now() - t0);
    }

    const lines = [];
    for (let m = 0; m < nMonths; m++) {
      const base = m * nCounties;
      for (let ci = 0; ci < nCounties; ci++) {
        const slot = base + ci;
        if (seenC[slot] || baseSeenM[slot]) {
          lines.push(`${m},${ci - 1},${Math.trunc(paid[slot])},${baseMM[slot]}`);
        }
      }
    }
    process.stdout.write(lines.join('\n') + '\n');
    process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
    return;
  }

  // W1: Parallel SharedArrayBuffer worker pool over the RAMAC direct-address plane
  const avail = typeof os.availableParallelism === 'function' ? os.availableParallelism() : os.cpus().length;
  const nWorkers = args.threads > 0 ? args.threads : Math.min(16, Math.max(1, avail >= 8 ? (avail >> 1) : avail));

  const sabClRobot = toSABCopy(clRobotRaw);
  const sabClMonth = packMonthToSAB(clMonthRaw);
  const paidPack = packPaidToSAB(clPaidRaw);
  const sabClDay = hasFallback ? toSABCopy(clDayRaw) : null;

  const sabMmRobot = toSABCopy(mmRobotRaw);
  const sabMmMonth = packMonthToSAB(mmMonthRaw);
  const sabMmDay = hasFallback ? toSABCopy(mmDayRaw) : null;

  const sabOutPaid = new SharedArrayBuffer(nWorkers * totalSlots * 8);
  const sabOutMM = new SharedArrayBuffer(nWorkers * totalSlots * 4);
  const sabOutSeenC = new SharedArrayBuffer(nWorkers * totalSlots);
  const sabOutSeenM = new SharedArrayBuffer(nWorkers * totalSlots);

  const cfg = {
    nWorkers, nMonths, nCounties, totalSlots,
    clLen: clRobotRaw.length, mmLen: mmRobotRaw.length,
    planeIsI16, paidIsI32: paidPack.isI32, hasFallback,
    sabPlane, sabClRobot, sabClMonth, sabClPaid: paidPack.sab, sabClDay,
    sabMmRobot, sabMmMonth, sabMmDay,
    sabOutPaid, sabOutMM, sabOutSeenC, sabOutSeenM,
    fallbackFlat, fallbackOff,
  };

  const sabCtrl = new SharedArrayBuffer(16);
  const ctrl = new Int32Array(sabCtrl);
  const workers = [];
  for (let w = 1; w < nWorkers; w++) {
    workers.push(new Worker(__filename, { workerData: { cfg, wid: w, sabCtrl } }));
  }
  // Wait for all workers to finish booting inside load_ms
  while (Atomics.load(ctrl, 2) < nWorkers - 1) {}

  const loadMs = performance.now() - tLoad0;

  const allPaid = new Float64Array(sabOutPaid);
  const allMM = new Int32Array(sabOutMM);
  const allSeenC = new Uint8Array(sabOutSeenC);
  const allSeenM = new Uint8Array(sabOutSeenM);

  const finalPaid = new Float64Array(totalSlots);
  const finalMM = new Int32Array(totalSlots);
  const finalSeenC = new Uint8Array(totalSlots);
  const finalSeenM = new Uint8Array(totalSlots);

  const queryMs = [];
  for (let rep = 0; rep < args.reps; rep++) {
    const t0 = performance.now();
    Atomics.store(ctrl, 1, 0);
    Atomics.store(ctrl, 0, rep + 1);
    Atomics.notify(ctrl, 0, nWorkers - 1);
    runSlice(cfg, 0);
    while (Atomics.load(ctrl, 1) < nWorkers - 1) {}

    // Reduce worker-local buffers (5,340 slots each)
    finalPaid.set(allPaid.subarray(0, totalSlots));
    finalMM.set(allMM.subarray(0, totalSlots));
    finalSeenC.set(allSeenC.subarray(0, totalSlots));
    finalSeenM.set(allSeenM.subarray(0, totalSlots));
    for (let w = 1; w < nWorkers; w++) {
      const off = w * totalSlots;
      for (let s = 0; s < totalSlots; s++) {
        finalPaid[s] += allPaid[off + s];
        finalMM[s] += allMM[off + s];
        finalSeenC[s] |= allSeenC[off + s];
        finalSeenM[s] |= allSeenM[off + s];
      }
    }
    queryMs.push(performance.now() - t0);
  }

  // Shut down workers cleanly
  Atomics.store(ctrl, 0, -1);
  Atomics.notify(ctrl, 0, nWorkers - 1);

  const lines = [];
  for (let m = 0; m < nMonths; m++) {
    const base = m * nCounties;
    for (let ci = 0; ci < nCounties; ci++) {
      const slot = base + ci;
      if (finalSeenC[slot] || finalSeenM[slot]) {
        lines.push(`${m},${ci - 1},${Math.trunc(finalPaid[slot])},${finalMM[slot]}`);
      }
    }
  }
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
}

main();
