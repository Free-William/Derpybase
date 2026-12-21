// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1951-tape (1951: UNIVAC I sort-merge; IBM punched-card tabulators).
// Keep every table sorted on entity key (robot); every question is one sequential
// merge or tabulator pass over sorted tape runs, with zero indexes or hash tables.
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

function readI64AsF64(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  const bi = new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
  const out = new Float64Array(bi.length);
  for (let i = 0; i < bi.length; i++) out[i] = Number(bi[i]);
  return out;
}

function isSorted(arr) {
  for (let i = 1; i < arr.length; i++) {
    if (arr[i] < arr[i - 1]) return false;
  }
  return true;
}

// Punched-card counting sort (stable) on dense non-negative integer key `robot`
function countingSortOrder(keys) {
  const n = keys.length;
  let maxK = 0;
  for (let i = 0; i < n; i++) if (keys[i] > maxK) maxK = keys[i];
  const counts = new Int32Array(maxK + 1);
  for (let i = 0; i < n; i++) counts[keys[i]]++;
  let sum = 0;
  for (let k = 0; k <= maxK; k++) {
    const c = counts[k];
    counts[k] = sum;
    sum += c;
  }
  const order = new Int32Array(n);
  for (let i = 0; i < n; i++) order[counts[keys[i]]++] = i;
  return order;
}

function permuteI32(src, order) {
  const n = order.length;
  const dst = new Int32Array(n);
  for (let i = 0; i < n; i++) dst[i] = src[order[i]];
  return dst;
}

function permuteF64(src, order) {
  const n = order.length;
  const dst = new Float64Array(n);
  for (let i = 0; i < n; i++) dst[i] = src[order[i]];
  return dst;
}

function runW1(data, reps) {
  const tLoad0 = performance.now();
  let clRobot = readI32(data, 'claims', 'robot');
  let clDay = readI32(data, 'claims', 'service_day');
  let clMonth = readI32(data, 'claims', 'month');
  let clPaid = readI64AsF64(data, 'claims', 'paid_cents');

  let mmRobot = readI32(data, 'mm', 'robot');
  let mmMonth = readI32(data, 'mm', 'month');
  let mmDay = readI32(data, 'mm', 'month_day');

  let tRobot = readI32(data, 'tall', 'robot');
  let tAttr = readI32(data, 'tall', 'attr');
  let tCounty = readI32(data, 'tall', 'county');
  let tFrom = readI32(data, 'tall', 'valid_from');
  let tTo = readI32(data, 'tall', 'valid_to');
  let tApp = readI32(data, 'tall', 'approved');
  let tHeld = readI32(data, 'tall', 'held');

  // Sort tapes on entity key `robot` (card sorter pass; no indexes built)
  if (!isSorted(clRobot)) {
    const ord = countingSortOrder(clRobot);
    clRobot = permuteI32(clRobot, ord);
    clDay = permuteI32(clDay, ord);
    clMonth = permuteI32(clMonth, ord);
    clPaid = permuteF64(clPaid, ord);
  }
  if (!isSorted(mmRobot)) {
    const ord = countingSortOrder(mmRobot);
    mmRobot = permuteI32(mmRobot, ord);
    mmMonth = permuteI32(mmMonth, ord);
    mmDay = permuteI32(mmDay, ord);
  }
  if (!isSorted(tRobot)) {
    const ord = countingSortOrder(tRobot);
    tRobot = permuteI32(tRobot, ord);
    tAttr = permuteI32(tAttr, ord);
    tCounty = permuteI32(tCounty, ord);
    tFrom = permuteI32(tFrom, ord);
    tTo = permuteI32(tTo, ord);
    tApp = permuteI32(tApp, ord);
    tHeld = permuteI32(tHeld, ord);
  }

  let maxMonth = 0, maxCounty = 0;
  for (let i = 0; i < clMonth.length; i++) if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
  for (let i = 0; i < mmMonth.length; i++) if (mmMonth[i] > maxMonth) maxMonth = mmMonth[i];
  for (let i = 0; i < tCounty.length; i++) if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  const nMonths = maxMonth + 1;
  const nCounties = maxCounty + 2;
  const totalSlots = nMonths * nCounties;

  const loadMs = performance.now() - tLoad0;

  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);

  // Tiny scratch buffer for the current robot's county spans on tape
  let spanFrom = new Int32Array(16);
  let spanTo = new Int32Array(16);
  let spanCounty = new Int32Array(16);

  function mergeTape(fRobot, fDay, fMonth, fPaid, isClaims) {
    const nF = fRobot.length;
    const nT = tRobot.length;
    let fi = 0, ti = 0;
    while (fi < nF) {
      const r = fRobot[fi];
      while (ti < nT && tRobot[ti] < r) ti++;
      let nSpans = 0;
      while (ti < nT && tRobot[ti] === r) {
        if (tAttr[ti] === 0 && tApp[ti] === 1 && tHeld[ti] === 0 && tCounty[ti] >= 0) {
          if (nSpans === spanFrom.length) {
            const next = nSpans * 2;
            const nf = new Int32Array(next); nf.set(spanFrom); spanFrom = nf;
            const nt = new Int32Array(next); nt.set(spanTo); spanTo = nt;
            const nc = new Int32Array(next); nc.set(spanCounty); spanCounty = nc;
          }
          spanFrom[nSpans] = tFrom[ti];
          spanTo[nSpans] = tTo[ti];
          spanCounty[nSpans] = tCounty[ti];
          nSpans++;
        }
        ti++;
      }
      if (isClaims) {
        while (fi < nF && fRobot[fi] === r) {
          const day = fDay[fi];
          const mBase = fMonth[fi] * nCounties;
          const p = fPaid[fi];
          let matched = false;
          for (let s = 0; s < nSpans; s++) {
            if (day >= spanFrom[s] && day < spanTo[s]) {
              const slot = mBase + spanCounty[s] + 1;
              paid[slot] += p;
              seenC[slot] = 1;
              matched = true;
            }
          }
          if (!matched) {
            paid[mBase] += p;
            seenC[mBase] = 1;
          }
          fi++;
        }
      } else {
        while (fi < nF && fRobot[fi] === r) {
          const day = fDay[fi];
          const mBase = fMonth[fi] * nCounties;
          let matched = false;
          for (let s = 0; s < nSpans; s++) {
            if (day >= spanFrom[s] && day < spanTo[s]) {
              const slot = mBase + spanCounty[s] + 1;
              mms[slot]++;
              seenM[slot] = 1;
              matched = true;
            }
          }
          if (!matched) {
            mms[mBase]++;
            seenM[mBase] = 1;
          }
          fi++;
        }
      }
    }
  }

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    paid.fill(0);
    mms.fill(0);
    seenC.fill(0);
    seenM.fill(0);
    mergeTape(clRobot, clDay, clMonth, clPaid, true);
    mergeTape(mmRobot, mmDay, mmMonth, null, false);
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
  let tRowno = readI32(data, 'tall', 'rowno');
  let tRobot = readI32(data, 'tall', 'robot');
  let tAttr = readI32(data, 'tall', 'attr');
  let tCounty = readI32(data, 'tall', 'county');
  let tFrom = readI32(data, 'tall', 'valid_from');
  let tTo = readI32(data, 'tall', 'valid_to');
  let tApp = readI32(data, 'tall', 'approved');
  let tHeld = readI32(data, 'tall', 'held');

  if (!isSorted(tRobot)) {
    const ord = countingSortOrder(tRobot);
    tRowno = permuteI32(tRowno, ord);
    tRobot = permuteI32(tRobot, ord);
    tAttr = permuteI32(tAttr, ord);
    tCounty = permuteI32(tCounty, ord);
    tFrom = permuteI32(tFrom, ord);
    tTo = permuteI32(tTo, ord);
    tApp = permuteI32(tApp, ord);
    tHeld = permuteI32(tHeld, ord);
  }
  let maxCounty = 0;
  for (let i = 0; i < tCounty.length; i++) if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  const nCounties = maxCounty + 2;
  const loadMs = performance.now() - tLoad0;

  // Single sequential pass over sorted tall tape: zero robot-keyed lookup table!
  const counts = new Int32Array(nCounties * 2);
  const nT = tRobot.length;
  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    counts.fill(0);
    let curRobot = -1;
    let hasWin = false;
    let winApp = -1, winFrom = -2147483648, winRowno = -2147483648, winCounty = -1;
    for (let i = 0; i < nT; i++) {
      const r = tRobot[i];
      if (r !== curRobot) {
        if (hasWin) counts[(winCounty + 1) * 2 + winApp]++;
        curRobot = r;
        hasWin = false;
      }
      if (tAttr[i] !== 0 || tHeld[i] !== 0) continue;
      const vf = tFrom[i];
      if (vf > W2_DAY || W2_DAY >= tTo[i]) continue;
      const app = tApp[i];
      const rn = tRowno[i];
      if (!hasWin || app > winApp || (app === winApp && (vf > winFrom || (vf === winFrom && rn > winRowno)))) {
        hasWin = true;
        winApp = app;
        winFrom = vf;
        winRowno = rn;
        winCounty = tCounty[i];
      }
    }
    if (hasWin) counts[(winCounty + 1) * 2 + winApp]++;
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
  const cat = readI32(data, 'claims', 'category');
  const year = readI32(data, 'claims', 'year');
  const status = readI32(data, 'claims', 'status');
  const paid = readI64AsF64(data, 'claims', 'paid_cents');
  const loadMs = performance.now() - tLoad0;

  let minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
  for (let i = 0; i < year.length; i++) {
    if (year[i] < minYear) minYear = year[i];
    if (year[i] > maxYear) maxYear = year[i];
    if (cat[i] > maxCat) maxCat = cat[i];
  }
  const nYears = maxYear - minYear + 1;
  const nCats = maxCat + 1;
  const sums = new Float64Array(nCats * nYears);
  const cnts = new Int32Array(nCats * nYears);
  const n = cat.length;

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    sums.fill(0);
    cnts.fill(0);
    for (let i = 0; i < n; i++) {
      if (status[i] === 1) continue;
      const slot = cat[i] * nYears + (year[i] - minYear);
      sums[slot] += paid[i];
      cnts[slot]++;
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
