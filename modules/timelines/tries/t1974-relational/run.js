// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1974-relational (1974: System R; Ingres; SQLite today).
// A miniature NSM row store with a real B+ tree on (robot, attr, valid_from, rowno)
// and a rule-based query planner read directly from rows (planner_rules.csv).
'use strict';

const fs = require('fs');
const path = require('path');

const W2_DAY = 19523;
const B_ORDER = 64; // B+ tree branching factor (leaf & internal node capacity)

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

function loadPlannerRules() {
  const txt = fs.readFileSync(path.join(__dirname, 'planner_rules.csv'), 'utf8');
  const lines = txt.trim().split(/\r?\n/);
  const hdr = lines[0].split(',');
  const rules = [];
  for (let i = 1; i < lines.length; i++) {
    const parts = lines[i].split(',');
    const row = {};
    for (let j = 0; j < hdr.length; j++) row[hdr[j]] = parts[j];
    rules.push(row);
  }
  return rules;
}

function choosePlan(rules, workload) {
  const matches = rules.filter(r => r.workload === workload);
  if (!matches.length) throw new Error('no planner rule for ' + workload);
  matches.sort((a, b) => Number(a.est_cost) - Number(b.est_cost));
  return matches[0];
}

// Genuine B+ tree on composite key (robot, attr, valid_from, rowno) stored in packed leaf pages
// with internal separator levels for O(log_B N) descent.
class TallBTree {
  constructor(tRowno, tRobot, tAttr, tCounty, tFrom, tTo, tApp, tHeld) {
    const n = tRobot.length;
    // Build sorted key order on (robot, attr, valid_from, rowno) via counting sort by robot
    // then tiny per-robot insertion sort on (attr, valid_from, rowno)
    let maxRobot = 0, maxCounty = 0;
    for (let i = 0; i < n; i++) {
      if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
      if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
    this.maxRobot = maxRobot;
    this.maxCounty = maxCounty;

    const cnt = new Int32Array(maxRobot + 1);
    for (let i = 0; i < n; i++) cnt[tRobot[i]]++;
    const off = new Int32Array(maxRobot + 2);
    for (let r = 0; r <= maxRobot; r++) off[r + 1] = off[r] + cnt[r];
    const cur = off.slice(0, maxRobot + 1);
    const ord = new Int32Array(n);
    for (let i = 0; i < n; i++) ord[cur[tRobot[i]]++] = i;

    // Sort within each robot by (attr, valid_from, rowno)
    for (let r = 0; r <= maxRobot; r++) {
      const s = off[r], e = off[r + 1];
      for (let i = s + 1; i < e; i++) {
        const idx = ord[i];
        const a = tAttr[idx], vf = tFrom[idx], rn = tRowno[idx];
        let j = i - 1;
        while (j >= s) {
          const jIdx = ord[j];
          const ja = tAttr[jIdx];
          if (ja < a || (ja === a && (tFrom[jIdx] < vf || (tFrom[jIdx] === vf && tRowno[jIdx] <= rn)))) break;
          ord[j + 1] = jIdx;
          j--;
        }
        ord[j + 1] = idx;
      }
    }

    // Pack NSM row-oriented leaf records: 8 i32 fields per row
    // [robot, attr, valid_from, valid_to, county, approved, held, rowno]
    this.n = n;
    this.rows = new Int32Array(n * 8);
    for (let i = 0; i < n; i++) {
      const src = ord[i];
      const base = i * 8;
      this.rows[base] = tRobot[src];
      this.rows[base + 1] = tAttr[src];
      this.rows[base + 2] = tFrom[src];
      this.rows[base + 3] = tTo[src];
      this.rows[base + 4] = tCounty[src];
      this.rows[base + 5] = tApp[src];
      this.rows[base + 6] = tHeld[src];
      this.rows[base + 7] = tRowno[src];
    }

    // Build internal B+ tree levels bottom-up over leaves of size B_ORDER
    // Each internal level stores first-entry composite key (robot, attr) of each child block
    const nLeaves = Math.max(1, Math.ceil(n / B_ORDER));
    this.levels = [];
    let childCount = nLeaves;
    let levelRobots = new Int32Array(nLeaves);
    let levelAttrs = new Int32Array(nLeaves);
    for (let b = 0; b < nLeaves; b++) {
      const idx = b * B_ORDER * 8;
      levelRobots[b] = this.rows[idx];
      levelAttrs[b] = this.rows[idx + 1];
    }
    this.levels.push({ count: nLeaves, robots: levelRobots, attrs: levelAttrs });

    while (childCount > B_ORDER) {
      const parentCount = Math.ceil(childCount / B_ORDER);
      const pRobots = new Int32Array(parentCount);
      const pAttrs = new Int32Array(parentCount);
      for (let b = 0; b < parentCount; b++) {
        const c = b * B_ORDER;
        pRobots[b] = levelRobots[c];
        pAttrs[b] = levelAttrs[c];
      }
      this.levels.push({ count: parentCount, robots: pRobots, attrs: pAttrs });
      levelRobots = pRobots;
      levelAttrs = pAttrs;
      childCount = parentCount;
    }
  }

  // O(log_B N) B+ tree descent to the first leaf entry >= (robot, attr=0)
  lowerBoundRobotAttr0(robot) {
    let node = 0;
    for (let lv = this.levels.length - 1; lv >= 0; lv--) {
      const { count, robots, attrs } = this.levels[lv];
      const start = node * B_ORDER;
      const end = start + B_ORDER < count ? start + B_ORDER : count;
      // Binary search within B-tree node (fanout 64)
      let lo = start, hi = end;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        const mr = robots[mid];
        if (mr < robot || (mr === robot && attrs[mid] < 0)) lo = mid + 1;
        else hi = mid;
      }
      // Step back one child if possible because key may start in previous child block
      node = lo > start ? lo - 1 : start;
    }
    // Binary search within leaf page [node*B_ORDER .. min((node+1)*B_ORDER, n))
    let lo = node * B_ORDER;
    let hi = lo + B_ORDER < this.n ? lo + B_ORDER : this.n;
    const rows = this.rows;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      const mr = rows[mid * 8];
      if (mr < robot) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  }
}

function runW1(data, reps, plan) {
  const tLoad0 = performance.now();
  const clRobot = readI32(data, 'claims', 'robot');
  const clDay = readI32(data, 'claims', 'service_day');
  const clMonth = readI32(data, 'claims', 'month');
  const clPaidRaw = readI64(data, 'claims', 'paid_cents');

  const mmRobot = readI32(data, 'mm', 'robot');
  const mmMonth = readI32(data, 'mm', 'month');
  const mmDay = readI32(data, 'mm', 'month_day');

  const btree = new TallBTree(
    readI32(data, 'tall', 'rowno'),
    readI32(data, 'tall', 'robot'),
    readI32(data, 'tall', 'attr'),
    readI32(data, 'tall', 'county'),
    readI32(data, 'tall', 'valid_from'),
    readI32(data, 'tall', 'valid_to'),
    readI32(data, 'tall', 'approved'),
    readI32(data, 'tall', 'held')
  );

  // Pack claims and mm as NSM row-oriented tuples
  const nC = clRobot.length, nM = mmRobot.length;
  let paidFitsI32 = true, maxMonth = 0;
  for (let i = 0; i < nC; i++) {
    if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
    const v = clPaidRaw[i];
    if (v < -2147483648n || v > 2147483647n) paidFitsI32 = false;
  }
  for (let i = 0; i < nM; i++) if (mmMonth[i] > maxMonth) maxMonth = mmMonth[i];

  // NSM claims rows: [robot, service_day, month, paidOrIdx]
  const clRows = new Int32Array(nC * 4);
  const clPaidF64 = paidFitsI32 ? null : new Float64Array(nC);
  for (let i = 0; i < nC; i++) {
    const b = i * 4;
    clRows[b] = clRobot[i];
    clRows[b + 1] = clDay[i];
    clRows[b + 2] = clMonth[i];
    if (paidFitsI32) clRows[b + 3] = Number(clPaidRaw[i]);
    else { clRows[b + 3] = i; clPaidF64[i] = Number(clPaidRaw[i]); }
  }
  // NSM mm rows: [robot, month_day, month]
  const mmRows = new Int32Array(nM * 3);
  for (let i = 0; i < nM; i++) {
    const b = i * 3;
    mmRows[b] = mmRobot[i];
    mmRows[b + 1] = mmDay[i];
    mmRows[b + 2] = mmMonth[i];
  }

  const nMonths = maxMonth + 1;
  const nCounties = btree.maxCounty + 2;
  const totalSlots = nMonths * nCounties;
  const loadMs = performance.now() - tLoad0;

  if (plan.join_op !== 'index_nested_loop') throw new Error('unexpected plan: ' + plan.join_op);

  const paid = new Float64Array(totalSlots);
  const mms = new Int32Array(totalSlots);
  const seenC = new Uint8Array(totalSlots);
  const seenM = new Uint8Array(totalSlots);
  const tRows = btree.rows;
  const tN = btree.n;

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    paid.fill(0); mms.fill(0); seenC.fill(0); seenM.fill(0);

    // Index Nested-Loop Join: claims -> B+ tree probe on (robot, attr=0)
    for (let i = 0, len = nC * 4; i < len; i += 4) {
      const r = clRows[i];
      const day = clRows[i + 1];
      const mBase = clRows[i + 2] * nCounties;
      const p = paidFitsI32 ? clRows[i + 3] : clPaidF64[clRows[i + 3]];
      let pos = btree.lowerBoundRobotAttr0(r);
      let matched = false;
      while (pos < tN) {
        const tb = pos * 8;
        if (tRows[tb] !== r || tRows[tb + 1] !== 0) break;
        const vf = tRows[tb + 2];
        if (vf > day) break; // B+ tree sorted by valid_from: early stop!
        if (day < tRows[tb + 3] && tRows[tb + 5] === 1 && tRows[tb + 6] === 0 && tRows[tb + 4] >= 0) {
          const slot = mBase + tRows[tb + 4] + 1;
          paid[slot] += p;
          seenC[slot] = 1;
          matched = true;
        }
        pos++;
      }
      if (!matched) { paid[mBase] += p; seenC[mBase] = 1; }
    }

    // Index Nested-Loop Join: mm -> B+ tree probe on (robot, attr=0)
    for (let i = 0, len = nM * 3; i < len; i += 3) {
      const r = mmRows[i];
      const day = mmRows[i + 1];
      const mBase = mmRows[i + 2] * nCounties;
      let pos = btree.lowerBoundRobotAttr0(r);
      let matched = false;
      while (pos < tN) {
        const tb = pos * 8;
        if (tRows[tb] !== r || tRows[tb + 1] !== 0) break;
        const vf = tRows[tb + 2];
        if (vf > day) break;
        if (day < tRows[tb + 3] && tRows[tb + 5] === 1 && tRows[tb + 6] === 0 && tRows[tb + 4] >= 0) {
          const slot = mBase + tRows[tb + 4] + 1;
          mms[slot]++;
          seenM[slot] = 1;
          matched = true;
        }
        pos++;
      }
      if (!matched) { mms[mBase]++; seenM[mBase] = 1; }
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

function runW2(data, reps, plan) {
  const tLoad0 = performance.now();
  const btree = new TallBTree(
    readI32(data, 'tall', 'rowno'),
    readI32(data, 'tall', 'robot'),
    readI32(data, 'tall', 'attr'),
    readI32(data, 'tall', 'county'),
    readI32(data, 'tall', 'valid_from'),
    readI32(data, 'tall', 'valid_to'),
    readI32(data, 'tall', 'approved'),
    readI32(data, 'tall', 'held')
  );
  const nCounties = btree.maxCounty + 2;
  const loadMs = performance.now() - tLoad0;

  if (plan.access_path !== 'btree_leaf_scan') throw new Error('unexpected plan: ' + plan.access_path);

  const counts = new Int32Array(nCounties * 2);
  const tRows = btree.rows;
  const tLen = btree.n * 8;

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    counts.fill(0);
    let curRobot = -1, hasWin = false;
    let winApp = -1, winFrom = -2147483648, winRowno = -2147483648, winCounty = -1;
    for (let tb = 0; tb < tLen; tb += 8) {
      const r = tRows[tb];
      if (r !== curRobot) {
        if (hasWin) counts[(winCounty + 1) * 2 + winApp]++;
        curRobot = r;
        hasWin = false;
      }
      if (tRows[tb + 1] !== 0 || tRows[tb + 6] !== 0) continue;
      const vf = tRows[tb + 2];
      if (vf > W2_DAY || W2_DAY >= tRows[tb + 3]) continue;
      const app = tRows[tb + 5];
      const rn = tRows[tb + 7];
      if (!hasWin || app > winApp || (app === winApp && (vf > winFrom || (vf === winFrom && rn > winRowno)))) {
        hasWin = true; winApp = app; winFrom = vf; winRowno = rn; winCounty = tRows[tb + 4];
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

function runW3(data, reps, plan) {
  const tLoad0 = performance.now();
  // Pack claims as a full 7-column NSM row store: [robot, service_day, month, paidOrIdx, category, status, year]
  const robot = readI32(data, 'claims', 'robot');
  const day = readI32(data, 'claims', 'service_day');
  const month = readI32(data, 'claims', 'month');
  const paidRaw = readI64(data, 'claims', 'paid_cents');
  const cat = readI32(data, 'claims', 'category');
  const status = readI32(data, 'claims', 'status');
  const year = readI32(data, 'claims', 'year');

  const n = robot.length;
  let paidFitsI32 = true, minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
  for (let i = 0; i < n; i++) {
    const v = paidRaw[i];
    if (v < -2147483648n || v > 2147483647n) paidFitsI32 = false;
    if (year[i] < minYear) minYear = year[i];
    if (year[i] > maxYear) maxYear = year[i];
    if (cat[i] > maxCat) maxCat = cat[i];
  }
  const rows = new Int32Array(n * 7);
  const paidF64 = paidFitsI32 ? null : new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const b = i * 7;
    rows[b] = robot[i];
    rows[b + 1] = day[i];
    rows[b + 2] = month[i];
    if (paidFitsI32) rows[b + 3] = Number(paidRaw[i]);
    else { rows[b + 3] = i; paidF64[i] = Number(paidRaw[i]); }
    rows[b + 4] = cat[i];
    rows[b + 5] = status[i];
    rows[b + 6] = year[i];
  }
  const nYears = maxYear - minYear + 1;
  const nCats = maxCat + 1;
  const loadMs = performance.now() - tLoad0;

  if (plan.access_path !== 'seq_row_scan') throw new Error('unexpected plan: ' + plan.access_path);

  const sums = new Float64Array(nCats * nYears);
  const cnts = new Int32Array(nCats * nYears);
  const totalLen = n * 7;

  const queryMs = [];
  for (let rep = 0; rep < reps; rep++) {
    const t0 = performance.now();
    sums.fill(0); cnts.fill(0);
    // Authentic NSM row-store sequential scan (reads full 28-byte rows)
    for (let b = 0; b < totalLen; b += 7) {
      if (rows[b + 5] === 1) continue;
      const slot = rows[b + 4] * nYears + (rows[b + 6] - minYear);
      sums[slot] += paidFitsI32 ? rows[b + 3] : paidF64[rows[b + 3]];
      cnts[slot]++;
    }
    queryMs.push(performance.now() - t0);
  }

  const lines = [];
  for (let c = 0; c < nCats; c++) {
    for (let y = 0; y < nYears; y++) {
      const s = c * nYears + y;
      if (cnts[s] > 0) lines.push(`${c},${y + minYear},${Math.trunc(sums[s])},${cnts[s]}`);
    }
  }
  return { lines, loadMs, queryMs };
}

function main() {
  const args = parseArgs(process.argv);
  const rules = loadPlannerRules();
  const plan = choosePlan(rules, args.workload);
  let res;
  if (args.workload === 'W1') res = runW1(args.data, args.reps, plan);
  else if (args.workload === 'W2') res = runW2(args.data, args.reps, plan);
  else if (args.workload === 'W3') res = runW3(args.data, args.reps, plan);
  else throw new Error('unsupported workload: ' + args.workload);
  process.stdout.write(res.lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: res.loadMs, query_ms: res.queryMs, plan: plan.rule_id }) + '\n');
}

main();
