// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1985-columns (1985: DSM Copeland & Khoshafian; Sybase IQ; MonetDB).
// Decomposed Storage Model: split tall by attr into narrow per-attribute BATs
// (shedding 63.5% of tall rows immediately), with MonetDB-style dense-OID positional
// offsets per robot and late materialization of columns per query.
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

function readPaidCompact(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  const bi = new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
  const n = bi.length;
  let fitsI32 = true;
  for (let i = 0; i < n; i++) {
    const v = bi[i];
    if (v < -2147483648n || v > 2147483647n) { fitsI32 = false; break; }
  }
  if (fitsI32) {
    const out = new Int32Array(n);
    for (let i = 0; i < n; i++) out[i] = Number(bi[i]);
    return out;
  }
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) out[i] = Number(bi[i]);
  return out;
}

// Decompose tall by attr=0 into narrow aligned column BATs (discarding attr=1,2)
function loadCountyBAT(dir) {
  const tAttr = readI32(dir, 'tall', 'attr');
  const tRobot = readI32(dir, 'tall', 'robot');
  const tCounty = readI32(dir, 'tall', 'county');
  const tFrom = readI32(dir, 'tall', 'valid_from');
  const tTo = readI32(dir, 'tall', 'valid_to');
  const tApp = readI32(dir, 'tall', 'approved');
  const tHeld = readI32(dir, 'tall', 'held');
  const tRowno = readI32(dir, 'tall', 'rowno');

  let n0 = 0, maxRobot = 0, maxCounty = 0;
  for (let i = 0; i < tAttr.length; i++) {
    if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
    if (tAttr[i] === 0) {
      n0++;
      if (tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
  }
  const robot = new Int32Array(n0);
  const county = new Int16Array(n0);
  const validFrom = new Int32Array(n0);
  const validTo = new Int32Array(n0);
  const approved = new Uint8Array(n0);
  const held = new Uint8Array(n0);
  const rowno = new Int32Array(n0);
  for (let i = 0, p = 0; i < tAttr.length; i++) {
    if (tAttr[i] === 0) {
      robot[p] = tRobot[i];
      county[p] = tCounty[i];
      validFrom[p] = tFrom[i];
      validTo[p] = tTo[i];
      approved[p] = tApp[i];
      held[p] = tHeld[i];
      rowno[p] = tRowno[i];
      p++;
    }
  }
  return { n0, maxRobot, maxCounty, robot, county, validFrom, validTo, approved, held, rowno };
}

function runW1(data, reps) {
  const tLoad0 = performance.now();
  const bat = loadCountyBAT(data);

  // Late-materialized narrow fact columns for W1 only
  const clRobot = readI32(data, 'claims', 'robot');
  const clDay = readI32(data, 'claims', 'service_day');
  const clMonthRaw = readI32(data, 'claims', 'month');
  const clPaid = readPaidCompact(data, 'claims', 'paid_cents');

  const mmRobot = readI32(data, 'mm', 'robot');
  const mmMonthRaw = readI32(data, 'mm', 'month');
  const mmDay = readI32(data, 'mm', 'month_day');

  let maxRobot = bat.maxRobot, maxMonth = 0;
  const clMonth = new Uint8Array(clMonthRaw.length);
  for (let i = 0; i < clRobot.length; i++) {
    if (clRobot[i] > maxRobot) maxRobot = clRobot[i];
    const m = clMonthRaw[i];
    if (m > maxMonth) maxMonth = m;
    clMonth[i] = m;
  }
  const mmMonth = new Uint8Array(mmMonthRaw.length);
  for (let i = 0; i < mmRobot.length; i++) {
    if (mmRobot[i] > maxRobot) maxRobot = mmRobot[i];
    const m = mmMonthRaw[i];
    if (m > maxMonth) maxMonth = m;
    mmMonth[i] = m;
  }
  const nRobots = maxRobot + 1;
  const nMonths = maxMonth + 1;
  const nCounties = bat.maxCounty + 2;
  const totalSlots = nMonths * nCounties;

  // Build MonetDB-style dense-OID positional BAT over approved, unheld county spans
  const counts = new Int32Array(nRobots);
  let kCount = 0;
  for (let i = 0; i < bat.n0; i++) {
    if (bat.approved[i] === 1 && bat.held[i] === 0 && bat.county[i] >= 0) {
      counts[bat.robot[i]]++;
      kCount++;
    }
  }
  const off = new Int32Array(nRobots + 1);
  for (let r = 0; r < nRobots; r++) off[r + 1] = off[r] + counts[r];
  const cur = off.slice(0, nRobots);
  const kFrom = new Int32Array(kCount);
  const kTo = new Int32Array(kCount);
  const kCounty = new Int16Array(kCount);
  for (let i = 0; i < bat.n0; i++) {
    if (bat.approved[i] === 1 && bat.held[i] === 0 && bat.county[i] >= 0) {
      const p = cur[bat.robot[i]]++;
      kFrom[p] = bat.validFrom[i];
      kTo[p] = bat.validTo[i];
      kCounty[p] = bat.county[i];
    }
  }

  const loadMs = performance.now() - tLoad0;

  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);
  const nC = clRobot.length, nM = mmRobot.length;

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    paid.fill(0); mms.fill(0); seenC.fill(0); seenM.fill(0);
    for (let i = 0; i < nC; i++) {
      const r = clRobot[i];
      const day = clDay[i];
      const mBase = clMonth[i] * nCounties;
      const p = clPaid[i];
      const s0 = off[r], s1 = off[r + 1];
      let matched = false;
      for (let j = s0; j < s1; j++) {
        if (day >= kFrom[j] && day < kTo[j]) {
          const slot = mBase + kCounty[j] + 1;
          paid[slot] += p;
          seenC[slot] = 1;
          matched = true;
        }
      }
      if (!matched) { paid[mBase] += p; seenC[mBase] = 1; }
    }
    for (let i = 0; i < nM; i++) {
      const r = mmRobot[i];
      const day = mmDay[i];
      const mBase = mmMonth[i] * nCounties;
      const s0 = off[r], s1 = off[r + 1];
      let matched = false;
      for (let j = s0; j < s1; j++) {
        if (day >= kFrom[j] && day < kTo[j]) {
          const slot = mBase + kCounty[j] + 1;
          mms[slot]++;
          seenM[slot] = 1;
          matched = true;
        }
      }
      if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
    }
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
  return { lines, loadMs, queryMs };
}

function runW2(data, reps) {
  const tLoad0 = performance.now();
  const bat = loadCountyBAT(data);
  const nRobots = bat.maxRobot + 1;
  const nCounties = bat.maxCounty + 2;
  const loadMs = performance.now() - tLoad0;

  // DSM columnar scan on decomposed county BAT only (114,911 rows vs 314,911 tall rows)
  const hasWin = new Uint8Array(nRobots);
  const winApp = new Uint8Array(nRobots);
  const winFrom = new Int32Array(nRobots);
  const winRowno = new Int32Array(nRobots);
  const winCounty = new Int16Array(nRobots);
  const counts = new Int32Array(nCounties * 2);

  const { n0, robot, county, validFrom, validTo, approved, held, rowno } = bat;
  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    hasWin.fill(0);
    counts.fill(0);
    for (let i = 0; i < n0; i++) {
      if (held[i] !== 0) continue;
      const vf = validFrom[i];
      if (vf > W2_DAY || W2_DAY >= validTo[i]) continue;
      const r = robot[i];
      const app = approved[i];
      const rn = rowno[i];
      if (!hasWin[r] || app > winApp[r] ||
          (app === winApp[r] && (vf > winFrom[r] || (vf === winFrom[r] && rn > winRowno[r])))) {
        hasWin[r] = 1;
        winApp[r] = app;
        winFrom[r] = vf;
        winRowno[r] = rn;
        winCounty[r] = county[i];
      }
    }
    for (let r = 0; r < nRobots; r++) {
      if (hasWin[r]) counts[(winCounty[r] + 1) * 2 + winApp[r]]++;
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

function runW3(data, reps) {
  const tLoad0 = performance.now();
  // Decomposed narrow columns with late materialization: read only status, category, year, paid_cents
  const statusRaw = readI32(data, 'claims', 'status');
  const catRaw = readI32(data, 'claims', 'category');
  const yearRaw = readI32(data, 'claims', 'year');
  const paid = readPaidCompact(data, 'claims', 'paid_cents');

  const n = statusRaw.length;
  let minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
  const status = new Uint8Array(n);
  const cat = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    status[i] = statusRaw[i];
    const c = catRaw[i];
    cat[i] = c;
    if (c > maxCat) maxCat = c;
    const y = yearRaw[i];
    if (y < minYear) minYear = y;
    if (y > maxYear) maxYear = y;
  }
  const nYears = maxYear - minYear + 1;
  const nCats = maxCat + 1;
  const yearOff = new Uint8Array(n);
  for (let i = 0; i < n; i++) yearOff[i] = yearRaw[i] - minYear;
  const loadMs = performance.now() - tLoad0;

  // Classic MonetDB late-materialized BAT pipeline: filter status -> OID positions -> gather & agg
  const sums = new Float64Array(nCats * nYears);
  const cnts = new Int32Array(nCats * nYears);
  const sel = new Int32Array(4096); // cache-resident OID chunk for late materialization

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    sums.fill(0);
    cnts.fill(0);
    for (let base = 0; base < n; base += 4096) {
      const end = base + 4096 < n ? base + 4096 : n;
      let k = 0;
      for (let i = base; i < end; i++) {
        if (status[i] !== 1) sel[k++] = i;
      }
      for (let j = 0; j < k; j++) {
        const idx = sel[j];
        const slot = cat[idx] * nYears + yearOff[idx];
        sums[slot] += paid[idx];
        cnts[slot]++;
      }
    }
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let c = 0; c < nCats; c++) {
    for (let y = 0; y < nYears; y++) {
      const slot = c * nYears + y;
      if (cnts[slot] > 0) lines.push(`${c},${y + minYear},${Math.trunc(sums[slot])},${cnts[slot]}`);
    }
  }
  return { lines, loadMs, queryMs };
}

function main() {
  const args = parseArgs(process.argv);
  let res;
  if (args.workload === 'W1') res = runW1(args.data, args.reps);
  else if (args.workload === 'W2') res = runW2(args.data, args.reps);
  else if (args.workload === 'W3') res = runW3(args.data, args.reps);
  else throw new Error('unsupported workload: ' + args.workload);
  process.stdout.write(res.lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: res.loadMs, query_ms: res.queryMs }) + '\n');
}

main();
