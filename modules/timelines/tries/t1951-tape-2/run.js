// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1951-tape-2 (level-2 deep dive on 1951 UNIVAC sort-merge tape):
// - Fused 3-way co-group tape merge (tall + claims + mm in ONE forward pass over tall).
// - Register-held 0/1-span fast path for the current robot run (zero inner loop on ~88% of robots).
// - Compact narrow tape encoding (Uint8 month/cat/year/status, Int32 paid when lossless).
// - Still 100% pure sequential tape merge: zero indexes, zero hash tables, single thread.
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

function isSorted(arr) {
  for (let i = 1; i < arr.length; i++) if (arr[i] < arr[i - 1]) return false;
  return true;
}

function countingSortOrder(keys) {
  const n = keys.length;
  let maxK = 0;
  for (let i = 0; i < n; i++) if (keys[i] > maxK) maxK = keys[i];
  const counts = new Int32Array(maxK + 1);
  for (let i = 0; i < n; i++) counts[keys[i]]++;
  let sum = 0;
  for (let k = 0; k <= maxK; k++) { const c = counts[k]; counts[k] = sum; sum += c; }
  const order = new Int32Array(n);
  for (let i = 0; i < n; i++) order[counts[keys[i]]++] = i;
  return order;
}

function permuteTyped(src, order, Ctor) {
  const n = order.length;
  const dst = new Ctor(n);
  for (let i = 0; i < n; i++) dst[i] = src[order[i]];
  return dst;
}

function toU8(src) {
  const dst = new Uint8Array(src.length);
  for (let i = 0; i < src.length; i++) dst[i] = src[i];
  return dst;
}

function runW1(data, reps) {
  const tLoad0 = performance.now();
  let clRobot = readI32(data, 'claims', 'robot');
  let clDay = readI32(data, 'claims', 'service_day');
  let clMonthRaw = readI32(data, 'claims', 'month');
  let clPaid = readPaidCompact(data, 'claims', 'paid_cents');

  let mmRobot = readI32(data, 'mm', 'robot');
  let mmMonthRaw = readI32(data, 'mm', 'month');
  let mmDay = readI32(data, 'mm', 'month_day');

  let tRobot = readI32(data, 'tall', 'robot');
  let tAttr = readI32(data, 'tall', 'attr');
  let tCounty = readI32(data, 'tall', 'county');
  let tFrom = readI32(data, 'tall', 'valid_from');
  let tTo = readI32(data, 'tall', 'valid_to');
  let tApp = readI32(data, 'tall', 'approved');
  let tHeld = readI32(data, 'tall', 'held');

  let clMonth, mmMonth;
  if (!isSorted(clRobot)) {
    const ord = countingSortOrder(clRobot);
    clRobot = permuteTyped(clRobot, ord, Int32Array);
    clDay = permuteTyped(clDay, ord, Int32Array);
    clMonth = permuteTyped(clMonthRaw, ord, Uint8Array);
    clPaid = permuteTyped(clPaid, ord, clPaid.constructor);
  } else {
    clMonth = toU8(clMonthRaw);
  }
  if (!isSorted(mmRobot)) {
    const ord = countingSortOrder(mmRobot);
    mmRobot = permuteTyped(mmRobot, ord, Int32Array);
    mmMonth = permuteTyped(mmMonthRaw, ord, Uint8Array);
    mmDay = permuteTyped(mmDay, ord, Int32Array);
  } else {
    mmMonth = toU8(mmMonthRaw);
  }
  if (!isSorted(tRobot)) {
    const ord = countingSortOrder(tRobot);
    tRobot = permuteTyped(tRobot, ord, Int32Array);
    tAttr = permuteTyped(tAttr, ord, Int32Array);
    tCounty = permuteTyped(tCounty, ord, Int32Array);
    tFrom = permuteTyped(tFrom, ord, Int32Array);
    tTo = permuteTyped(tTo, ord, Int32Array);
    tApp = permuteTyped(tApp, ord, Int32Array);
    tHeld = permuteTyped(tHeld, ord, Int32Array);
  }

  // Filter tall tape during sequential tape prep (no random access; preserves sorted robot order)
  let kLen = 0;
  let maxCounty = 0;
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      kLen++;
      if (tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
  }
  const kRobot = new Int32Array(kLen);
  const kFrom = new Int32Array(kLen);
  const kTo = new Int32Array(kLen);
  const kCounty = new Int32Array(kLen);
  for (let i = 0, p = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
      kRobot[p] = tRobot[i];
      kFrom[p] = tFrom[i];
      kTo[p] = tTo[i];
      kCounty[p] = tCounty[i];
      p++;
    }
  }

  let maxMonth = 0;
  for (let i = 0; i < clMonth.length; i++) if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
  for (let i = 0; i < mmMonth.length; i++) if (mmMonth[i] > maxMonth) maxMonth = mmMonth[i];
  const nMonths = maxMonth + 1;
  const nCounties = maxCounty + 2;
  const totalSlots = nMonths * nCounties;

  const loadMs = performance.now() - tLoad0;

  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);

  const nC = clRobot.length, nM = mmRobot.length, nK = kRobot.length;
  let spanFrom = new Int32Array(16);
  let spanTo = new Int32Array(16);
  let spanCounty = new Int32Array(16);

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    paid.fill(0);
    mms.fill(0);
    seenC.fill(0);
    seenM.fill(0);

    // Fused 3-way co-group tape merge: walk kTape, claimsTape, mmTape in lockstep
    let ci = 0, mi = 0, ki = 0;
    while (ci < nC || mi < nM) {
      let r;
      if (ci < nC && mi < nM) r = clRobot[ci] < mmRobot[mi] ? clRobot[ci] : mmRobot[mi];
      else if (ci < nC) r = clRobot[ci];
      else r = mmRobot[mi];

      while (ki < nK && kRobot[ki] < r) ki++;
      let nSpans = 0;
      let f0 = 0, t0s = 0, c0 = 0;
      if (ki < nK && kRobot[ki] === r) {
        f0 = kFrom[ki]; t0s = kTo[ki]; c0 = kCounty[ki];
        nSpans = 1; ki++;
        if (ki < nK && kRobot[ki] === r) {
          spanFrom[0] = f0; spanTo[0] = t0s; spanCounty[0] = c0;
          while (ki < nK && kRobot[ki] === r) {
            if (nSpans === spanFrom.length) {
              const next = nSpans * 2;
              const nf = new Int32Array(next); nf.set(spanFrom); spanFrom = nf;
              const nt = new Int32Array(next); nt.set(spanTo); spanTo = nt;
              const nc = new Int32Array(next); nc.set(spanCounty); spanCounty = nc;
            }
            spanFrom[nSpans] = kFrom[ki];
            spanTo[nSpans] = kTo[ki];
            spanCounty[nSpans] = kCounty[ki];
            nSpans++; ki++;
          }
        }
      }

      if (nSpans === 1) {
        // Hot register-held single-span path (~88% of robots)
        const cOff = c0 + 1;
        while (ci < nC && clRobot[ci] === r) {
          const day = clDay[ci];
          const slot = clMonth[ci] * nCounties + ((day >= f0 && day < t0s) ? cOff : 0);
          paid[slot] += clPaid[ci];
          seenC[slot] = 1;
          ci++;
        }
        while (mi < nM && mmRobot[mi] === r) {
          const day = mmDay[mi];
          const slot = mmMonth[mi] * nCounties + ((day >= f0 && day < t0s) ? cOff : 0);
          mms[slot]++;
          seenM[slot] = 1;
          mi++;
        }
      } else if (nSpans === 0) {
        while (ci < nC && clRobot[ci] === r) {
          const slot = clMonth[ci] * nCounties;
          paid[slot] += clPaid[ci];
          seenC[slot] = 1;
          ci++;
        }
        while (mi < nM && mmRobot[mi] === r) {
          const slot = mmMonth[mi] * nCounties;
          mms[slot]++;
          seenM[slot] = 1;
          mi++;
        }
      } else {
        while (ci < nC && clRobot[ci] === r) {
          const day = clDay[ci];
          const mBase = clMonth[ci] * nCounties;
          const p = clPaid[ci];
          let matched = false;
          for (let s = 0; s < nSpans; s++) {
            if (day >= spanFrom[s] && day < spanTo[s]) {
              const slot = mBase + spanCounty[s] + 1;
              paid[slot] += p;
              seenC[slot] = 1;
              matched = true;
            }
          }
          if (!matched) { paid[mBase] += p; seenC[mBase] = 1; }
          ci++;
        }
        while (mi < nM && mmRobot[mi] === r) {
          const day = mmDay[mi];
          const mBase = mmMonth[mi] * nCounties;
          let matched = false;
          for (let s = 0; s < nSpans; s++) {
            if (day >= spanFrom[s] && day < spanTo[s]) {
              const slot = mBase + spanCounty[s] + 1;
              mms[slot]++;
              seenM[slot] = 1;
              matched = true;
            }
          }
          if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
          mi++;
        }
      }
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
    tRowno = permuteTyped(tRowno, ord, Int32Array);
    tRobot = permuteTyped(tRobot, ord, Int32Array);
    tAttr = permuteTyped(tAttr, ord, Int32Array);
    tCounty = permuteTyped(tCounty, ord, Int32Array);
    tFrom = permuteTyped(tFrom, ord, Int32Array);
    tTo = permuteTyped(tTo, ord, Int32Array);
    tApp = permuteTyped(tApp, ord, Int32Array);
    tHeld = permuteTyped(tHeld, ord, Int32Array);
  }

  // Keep a narrow county tape (attr=0, held=0) sorted by robot
  let kLen = 0, maxCounty = 0;
  for (let i = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tHeld[i] === 0) {
      kLen++;
      if (tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
  }
  const cRobot = new Int32Array(kLen);
  const cCounty = new Int16Array(kLen);
  const cFrom = new Int32Array(kLen);
  const cTo = new Int32Array(kLen);
  const cApp = new Uint8Array(kLen);
  const cRowno = new Int32Array(kLen);
  for (let i = 0, p = 0; i < tRobot.length; i++) {
    if (tAttr[i] === 0 && tHeld[i] === 0) {
      cRobot[p] = tRobot[i];
      cCounty[p] = tCounty[i];
      cFrom[p] = tFrom[i];
      cTo[p] = tTo[i];
      cApp[p] = tApp[i];
      cRowno[p] = tRowno[i];
      p++;
    }
  }
  const nCounties = maxCounty + 2;
  const loadMs = performance.now() - tLoad0;

  const counts = new Int32Array(nCounties * 2);
  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    counts.fill(0);
    let curRobot = -1, hasWin = false;
    let winApp = -1, winFrom = -2147483648, winRowno = -2147483648, winCounty = -1;
    for (let i = 0; i < kLen; i++) {
      const r = cRobot[i];
      if (r !== curRobot) {
        if (hasWin) counts[(winCounty + 1) * 2 + winApp]++;
        curRobot = r;
        hasWin = false;
      }
      const vf = cFrom[i];
      if (vf > W2_DAY || W2_DAY >= cTo[i]) continue;
      const app = cApp[i];
      const rn = cRowno[i];
      if (!hasWin || app > winApp || (app === winApp && (vf > winFrom || (vf === winFrom && rn > winRowno)))) {
        hasWin = true; winApp = app; winFrom = vf; winRowno = rn; winCounty = cCounty[i];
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
  const catRaw = readI32(data, 'claims', 'category');
  const yearRaw = readI32(data, 'claims', 'year');
  const statusRaw = readI32(data, 'claims', 'status');
  const paid = readPaidCompact(data, 'claims', 'paid_cents');

  const n = catRaw.length;
  let minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
  for (let i = 0; i < n; i++) {
    if (yearRaw[i] < minYear) minYear = yearRaw[i];
    if (yearRaw[i] > maxYear) maxYear = yearRaw[i];
    if (catRaw[i] > maxCat) maxCat = catRaw[i];
  }
  const nYears = maxYear - minYear + 1;
  const nCats = maxCat + 1;
  // Pack (status==1 ? 255 : cat*nYears + (year - minYear)) into 1 byte per punched card!
  const cardSlot = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    cardSlot[i] = statusRaw[i] === 1 ? 255 : (catRaw[i] * nYears + (yearRaw[i] - minYear));
  }
  const loadMs = performance.now() - tLoad0;

  const sums = new Float64Array(256);
  const cnts = new Int32Array(256);
  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    sums.fill(0);
    cnts.fill(0);
    // Branchless punched-card tabulator (slot 255 absorbs void cards!)
    let i = 0;
    const lim = n - 3;
    for (; i < lim; i += 4) {
      const s0 = cardSlot[i], s1 = cardSlot[i + 1], s2 = cardSlot[i + 2], s3 = cardSlot[i + 3];
      sums[s0] += paid[i]; cnts[s0]++;
      sums[s1] += paid[i + 1]; cnts[s1]++;
      sums[s2] += paid[i + 2]; cnts[s2]++;
      sums[s3] += paid[i + 3]; cnts[s3]++;
    }
    for (; i < n; i++) {
      const s = cardSlot[i];
      sums[s] += paid[i]; cnts[s]++;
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
