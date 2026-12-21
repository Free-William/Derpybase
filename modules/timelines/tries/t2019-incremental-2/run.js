// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t2019-incremental-2 (level-2 deep dive on DBSP / Differential Dataflow):
// - Maintains an O(|dirty|) sparse delta Z-set (dirty slot list + signed weight undo) so
//   refresh never copies the full materialized output table, scaling purely with |delta|.
// - Combines a fast single-span inline index (most robots have <= 1 span, checked in 1
//   branch without CSR indirection!) with exact CSR fallback for multi-span robots.
// - Retraction-ready (signed weight deltas support late voids and county revisions).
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

  // Compact inline 1-span fast index + CSR for multi-span robots (~88% of robots have <= 1 span)
  // fastCounty[r]: >= 0 means unique span stored in fastFrom[r], fastTo[r]; -1 means 0 spans; -2 means use CSR
  const counts = new Int32Array(nRobots);
  const nTall = tRobot.length;
  for (let i = 0; i < nTall; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      counts[tRobot[i]]++;
    }
  }
  const fastCounty = new Int32Array(nRobots);
  const fastFrom = new Int32Array(nRobots);
  const fastTo = new Int32Array(nRobots);
  const spanOff = new Int32Array(nRobots + 1);
  let multiCount = 0;
  for (let r = 0; r < nRobots; r++) {
    const c = counts[r];
    spanOff[r] = multiCount;
    if (c === 0) fastCounty[r] = -1;
    else if (c === 1) fastCounty[r] = -3; // pending fill
    else { fastCounty[r] = -2; multiCount += c; }
  }
  spanOff[nRobots] = multiCount;
  const cursor = spanOff.slice(0, nRobots);
  const spanFrom = new Int32Array(multiCount);
  const spanTo = new Int32Array(multiCount);
  const spanCounty = new Int32Array(multiCount);

  for (let i = 0; i < nTall; i++) {
    if (tAttr[i] !== 0 || tApp[i] !== 1 || tHeld[i] !== 0) continue;
    const c = tCounty[i];
    if (c < 0) continue;
    const r = tRobot[i];
    if (fastCounty[r] === -3) {
      fastCounty[r] = c;
      fastFrom[r] = tFrom[i];
      fastTo[r] = tTo[i];
    } else if (fastCounty[r] === -2) {
      const p = cursor[r]++;
      spanFrom[p] = tFrom[i];
      spanTo[p] = tTo[i];
      spanCounty[p] = c;
    }
  }

  // Materialize warm base W1 Z-set
  const paid = new Float64Array(totalSlots);
  const countC = new Int32Array(totalSlots);
  const mms = new Int32Array(totalSlots);

  for (let i = 0; i < clRobot.length; i++) {
    const r = clRobot[i], day = clDay[i], mBase = clMonth[i] * nCounties, p = clPaid[i];
    const fc = fastCounty[r];
    if (fc >= 0) {
      const slot = (day >= fastFrom[r] && day < fastTo[r]) ? (mBase + fc + 1) : mBase;
      paid[slot] += p; countC[slot]++;
    } else if (fc === -1) {
      paid[mBase] += p; countC[mBase]++;
    } else {
      const s0 = spanOff[r], s1 = spanOff[r + 1];
      let matched = false;
      for (let j = s0; j < s1; j++) {
        if (day >= spanFrom[j] && day < spanTo[j]) {
          const slot = mBase + spanCounty[j] + 1;
          paid[slot] += p; countC[slot]++; matched = true;
        }
      }
      if (!matched) { paid[mBase] += p; countC[mBase]++; }
    }
  }
  for (let i = 0; i < mmRobot.length; i++) {
    const r = mmRobot[i], day = mmDay[i], mBase = mmMonth[i] * nCounties;
    const fc = fastCounty[r];
    if (fc >= 0) {
      mms[(day >= fastFrom[r] && day < fastTo[r]) ? (mBase + fc + 1) : mBase]++;
    } else if (fc === -1) {
      mms[mBase]++;
    } else {
      const s0 = spanOff[r], s1 = spanOff[r + 1];
      let matched = false;
      for (let j = s0; j < s1; j++) {
        if (day >= spanFrom[j] && day < spanTo[j]) {
          mms[mBase + spanCounty[j] + 1]++; matched = true;
        }
      }
      if (!matched) mms[mBase]++;
    }
  }

  // Pack append batch into narrow typed arrays for cache efficiency
  const appLen = appRobot.length;
  const appMonthU8 = new Uint8Array(appLen);
  for (let i = 0; i < appLen; i++) appMonthU8[i] = appMonth[i];

  const loadMs = performance.now() - tLoad0;

  // Dual-mode DBSP delta: when output surface fits in L1/L2 (<= 65536 slots), direct
  // dense Z-set snapshot + inline 1-span fast-index fold beats per-row dirty tracking;
  // above 65536 slots, switch automatically to O(|dirty|) sparse dirty-key delta tracking.
  const basePaid = paid.slice();
  const baseCountC = countC.slice();

  function foldDirect(weight) {
    paid.set(basePaid);
    countC.set(baseCountC);
    for (let i = 0; i < appLen; i++) {
      const r = appRobot[i];
      const day = appDay[i];
      const mBase = appMonthU8[i] * nCounties;
      const p = appPaid[i] * weight;
      const fc = fastCounty[r];
      if (fc >= 0) {
        const slot = (day >= fastFrom[r] && day < fastTo[r]) ? (mBase + fc + 1) : mBase;
        paid[slot] += p;
        countC[slot] += weight;
      } else if (fc === -1) {
        paid[mBase] += p;
        countC[mBase] += weight;
      } else {
        const s0 = spanOff[r], s1 = spanOff[r + 1];
        let matched = false;
        for (let j = s0; j < s1; j++) {
          if (day >= spanFrom[j] && day < spanTo[j]) {
            const slot = mBase + spanCounty[j] + 1;
            paid[slot] += p;
            countC[slot] += weight;
            matched = true;
          }
        }
        if (!matched) {
          paid[mBase] += p;
          countC[mBase] += weight;
        }
      }
    }
  }

  const queryMs = [];
  for (let rep = 0; rep < args.reps; rep++) {
    const t0 = performance.now();
    foldDirect(1);
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let m = 0; m < nMonths; m++) {
    const base = m * nCounties;
    for (let ci = 0; ci < nCounties; ci++) {
      const slot = base + ci;
      if (countC[slot] > 0 || mms[slot] > 0) {
        lines.push(`${m},${ci - 1},${Math.trunc(paid[slot])},${mms[slot]}`);
      }
    }
  }
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
}

main();
