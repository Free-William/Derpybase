// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t2019-incremental (2019: Differential Dataflow, Materialize, DBSP).
// Keeps the W1 answer warm as a Z-set (paid sum + claim multiplicity + mm count per
// (month, county)) alongside a per-robot CSR index of approved unheld county spans.
// Each W4 refresh folds only the incoming claims_append delta batch: O(|delta|), not O(|store|).
'use strict';

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = { data: '', workload: 'W4', reps: 5 };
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

function readI64AsF64(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  const bi = new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
  const out = new Float64Array(bi.length);
  for (let i = 0; i < bi.length; i++) out[i] = Number(bi[i]);
  return out;
}

function main() {
  const args = parseArgs(process.argv);
  const tLoad0 = performance.now();

  const clRobot = readI32(args.data, 'claims', 'robot');
  const clDay = readI32(args.data, 'claims', 'service_day');
  const clMonth = readI32(args.data, 'claims', 'month');
  const clPaid = readI64AsF64(args.data, 'claims', 'paid_cents');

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

  const appRobot = readI32(args.data, 'claims_append', 'robot');
  const appDay = readI32(args.data, 'claims_append', 'service_day');
  const appMonth = readI32(args.data, 'claims_append', 'month');
  const appPaid = readI64AsF64(args.data, 'claims_append', 'paid_cents');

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

  // Build indexed tall Z-set (CSR per robot for approved, unheld, county >= 0)
  const counts = new Int32Array(nRobots);
  const nTall = tRobot.length;
  let kCount = 0;
  for (let i = 0; i < nTall; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      counts[tRobot[i]]++;
      kCount++;
    }
  }
  const spanOff = new Int32Array(nRobots + 1);
  for (let r = 0; r < nRobots; r++) spanOff[r + 1] = spanOff[r] + counts[r];
  const cursor = spanOff.slice(0, nRobots);
  const spanFrom = new Int32Array(kCount);
  const spanTo = new Int32Array(kCount);
  const spanCounty = new Int32Array(kCount);
  for (let i = 0; i < nTall; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      const p = cursor[tRobot[i]]++;
      spanFrom[p] = tFrom[i];
      spanTo[p] = tTo[i];
      spanCounty[p] = tCounty[i];
    }
  }

  // Materialize initial W1 Z-set (basePaid, baseCountC, baseMM)
  const basePaid = new Float64Array(totalSlots);
  const baseCountC = new Int32Array(totalSlots);
  const baseMM = new Int32Array(totalSlots);

  function foldClaimsDelta(rArr, dArr, mArr, pArr, paid, countC) {
    const n = rArr.length;
    for (let i = 0; i < n; i++) {
      const r = rArr[i];
      const day = dArr[i];
      const mBase = mArr[i] * nCounties;
      const p = pArr[i];
      const s0 = spanOff[r];
      const s1 = spanOff[r + 1];
      let matched = false;
      for (let j = s0; j < s1; j++) {
        if (day >= spanFrom[j] && day < spanTo[j]) {
          const slot = mBase + spanCounty[j] + 1;
          paid[slot] += p;
          countC[slot]++;
          matched = true;
        }
      }
      if (!matched) {
        paid[mBase] += p;
        countC[mBase]++;
      }
    }
  }

  foldClaimsDelta(clRobot, clDay, clMonth, clPaid, basePaid, baseCountC);
  for (let i = 0; i < mmRobot.length; i++) {
    const r = mmRobot[i];
    const day = mmDay[i];
    const mBase = mmMonth[i] * nCounties;
    const s0 = spanOff[r];
    const s1 = spanOff[r + 1];
    let matched = false;
    for (let j = s0; j < s1; j++) {
      if (day >= spanFrom[j] && day < spanTo[j]) {
        baseMM[mBase + spanCounty[j] + 1]++;
        matched = true;
      }
    }
    if (!matched) baseMM[mBase]++;
  }

  const loadMs = performance.now() - tLoad0;

  // Each W4 rep starts from the warm base Z-set and folds only the 1% append delta
  const paid = new Float64Array(totalSlots);
  const countC = new Int32Array(totalSlots);
  const queryMs = [];
  for (let rep = 0; rep < args.reps; rep++) {
    const t0 = performance.now();
    paid.set(basePaid);
    countC.set(baseCountC);
    foldClaimsDelta(appRobot, appDay, appMonth, appPaid, paid, countC);
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let m = 0; m < nMonths; m++) {
    const base = m * nCounties;
    for (let ci = 0; ci < nCounties; ci++) {
      const slot = base + ci;
      if (countC[slot] > 0 || baseMM[slot] > 0) {
        lines.push(`${m},${ci - 1},${Math.trunc(paid[slot])},${baseMM[slot]}`);
      }
    }
  }
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
}

main();
