// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1956-address (1956: IBM 305 RAMAC direct access; hashing).
// Dense robot ids are array positions: build a [nRobots x nMonths] byte plane of the
// as-of county once at load time (with exact-span fallback for any mid-month change or
// overlap), turning the W1/W4 as-of join into a single O(1) array lookup per row.
'use strict';

const fs = require('fs');
const path = require('path');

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

function readI64AsF64(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  const bi = new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
  const n = bi.length;
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) out[i] = Number(bi[i]);
  return out;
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

  let appRobot = null, appDay = null, appMonth = null, appPaid = null;
  if (args.workload === 'W4') {
    appRobot = readI32(args.data, 'claims_append', 'robot');
    appDay = readI32(args.data, 'claims_append', 'service_day');
    appMonth = readI32(args.data, 'claims_append', 'month');
    appPaid = readI64AsF64(args.data, 'claims_append', 'paid_cents');
  }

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
  const nCounties = maxCounty + 2; // slot 0 = county -1, slot c+1 = county c
  const monthStarts = buildMonthStarts(nMonths);

  // Direct-addressed RAMAC plane: plane[robot * nMonths + month]
  //   -1 = no approved unheld county; 0..maxCounty = unique constant county for whole month;
  //   -2 = mid-month boundary or overlapping spans (fall back to exact per-robot span list).
  const PlaneArr = maxCounty <= 126 ? Int8Array : Int16Array;
  const plane = new PlaneArr(nRobots * nMonths);
  plane.fill(-1);

  // First pass: populate plane and detect any fallback robots (mid-month or overlap)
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
    // Binary search first month whose end > vf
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
  if (fallbackRobots !== null) {
    for (let i = 0; i < nTall; i++) {
      if (tAttr[i] !== 0 || tApp[i] !== 1 || tHeld[i] !== 0 || tCounty[i] < 0) continue;
      const list = fallbackRobots.get(tRobot[i]);
      if (list !== undefined) list.push(tFrom[i], tTo[i], tCounty[i]);
    }
  }

  const loadMs = performance.now() - tLoad0;

  const totalSlots = nMonths * nCounties;
  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);

  function accumClaims(rArr, dArr, mArr, pArr) {
    const n = rArr.length;
    for (let i = 0; i < n; i++) {
      const r = rArr[i];
      const m = mArr[i];
      const c = plane[r * nMonths + m];
      if (c >= -1) {
        const slot = m * nCounties + (c + 1);
        paid[slot] += pArr[i];
        seenC[slot] = 1;
      } else {
        const day = dArr[i];
        const spans = fallbackRobots.get(r);
        let matched = false;
        for (let j = 0; j < spans.length; j += 3) {
          if (day >= spans[j] && day < spans[j + 1]) {
            const slot = m * nCounties + (spans[j + 2] + 1);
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

  function accumMM() {
    const n = mmRobot.length;
    for (let i = 0; i < n; i++) {
      const r = mmRobot[i];
      const m = mmMonth[i];
      const c = plane[r * nMonths + m];
      if (c >= -1) {
        const slot = m * nCounties + (c + 1);
        mms[slot]++;
        seenM[slot] = 1;
      } else {
        const day = mmDay[i];
        const spans = fallbackRobots.get(r);
        let matched = false;
        for (let j = 0; j < spans.length; j += 3) {
          if (day >= spans[j] && day < spans[j + 1]) {
            const slot = m * nCounties + (spans[j + 2] + 1);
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

  const queryMs = [];
  for (let rep = 0; rep < args.reps; rep++) {
    const t0 = performance.now();
    paid.fill(0);
    mms.fill(0);
    seenC.fill(0);
    seenM.fill(0);
    accumClaims(clRobot, clDay, clMonth, clPaid);
    if (args.workload === 'W4') {
      accumClaims(appRobot, appDay, appMonth, appPaid);
    }
    accumMM();
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let m = 0; m < nMonths; m++) {
    const base = m * nCounties;
    for (let ci = 0; ci < nCounties; ci++) {
      const slot = base + ci;
      if (seenC[slot] || seenM[slot]) {
        lines.push(`${m},${ci - 1},${Math.trunc(paid[slot])},${mms[slot]}`);
      }
    }
  }
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs }) + '\n');
}

main();
