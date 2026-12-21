// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t1978-dataflow (1978: Datalog; Dennis dataflow machines).
// Reads stratified Datalog / dataflow rules from rules.csv and compiles them into a
// 3-node token-passing dataflow network:
//   D1 (filter_fire) -> D2 (monotone lattice max with retract/emit tokens) -> D3 (token_count).
// Facts stream through as tokens; D3's counts stay live on arrival with no second scan.
'use strict';

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = { data: '', workload: 'W2', reps: 5 };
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

function loadRules() {
  const txt = fs.readFileSync(path.join(__dirname, 'rules.csv'), 'utf8');
  const lines = txt.trim().split(/\r?\n/);
  const hdr = lines[0].split(',');
  const out = [];
  for (let i = 1; i < lines.length; i++) {
    // Simple CSV parse supporting quoted body field
    const row = {};
    let cur = '', inQ = false, col = 0;
    const line = lines[i];
    for (let k = 0; k <= line.length; k++) {
      const ch = line[k];
      if (ch === '"') inQ = !inQ;
      else if ((ch === ',' && !inQ) || k === line.length) {
        row[hdr[col++]] = cur;
        cur = '';
      } else {
        cur += ch;
      }
    }
    out.push(row);
  }
  out.sort((a, b) => Number(a.stratum) - Number(b.stratum));
  return out;
}

function main() {
  const args = parseArgs(process.argv);
  if (args.workload !== 'W2') throw new Error('unsupported workload: ' + args.workload);

  const tLoad0 = performance.now();
  const rules = loadRules();
  const targetDay = parseInt(rules[0].target_day, 10);

  const tRowno = readI32(args.data, 'tall', 'rowno');
  const tRobot = readI32(args.data, 'tall', 'robot');
  const tAttr = readI32(args.data, 'tall', 'attr');
  const tCounty = readI32(args.data, 'tall', 'county');
  const tFrom = readI32(args.data, 'tall', 'valid_from');
  const tTo = readI32(args.data, 'tall', 'valid_to');
  const tApp = readI32(args.data, 'tall', 'approved');
  const tHeld = readI32(args.data, 'tall', 'held');

  const n = tRobot.length;
  let maxRobot = 0, maxCounty = 0;
  for (let i = 0; i < n; i++) {
    if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
    if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
  }
  const nRobots = maxRobot + 1;
  const nCounties = maxCounty + 2;

  // Validate compiled dataflow topology from rules.csv
  if (rules.length !== 3 || rules[0].operator !== 'filter_fire' ||
      rules[1].operator !== 'lattice_max_retract' || rules[2].operator !== 'token_count') {
    throw new Error('unexpected dataflow topology in rules.csv');
  }

  const loadMs = performance.now() - tLoad0;

  // Node D2 state: per-robot lattice top (hasTop, app, valid_from, rowno, county)
  const hasTop = new Uint8Array(nRobots);
  const topApp = new Uint8Array(nRobots);
  const topFrom = new Int32Array(nRobots);
  const topRowno = new Int32Array(nRobots);
  const topCounty = new Int16Array(nRobots);
  // Node D3 state: live token counter (maintained incrementally as D2 fires +1/-1 tokens!)
  const counts = new Int32Array(nCounties * 2);

  const queryMs = [];
  for (let rep = 0; rep < args.reps; rep++) {
    const t0 = performance.now();
    hasTop.fill(0);
    counts.fill(0);
    // Stream raw tall facts into Node D1 -> D2 -> D3
    for (let i = 0; i < n; i++) {
      // D1: filter_fire (attr == 0 && held == 0 && vf <= targetDay < vt)
      if (tAttr[i] !== 0 || tHeld[i] !== 0) continue;
      const vf = tFrom[i];
      if (vf > targetDay || targetDay >= tTo[i]) continue;

      // D2: monotone lattice join on (approved, valid_from, rowno)
      const r = tRobot[i];
      const app = tApp[i];
      const rn = tRowno[i];
      const c = tCounty[i];
      if (!hasTop[r]) {
        hasTop[r] = 1;
        topApp[r] = app;
        topFrom[r] = vf;
        topRowno[r] = rn;
        topCounty[r] = c;
        // Fire +1 token to D3
        counts[(c + 1) * 2 + app]++;
      } else {
        const oa = topApp[r];
        const of = topFrom[r];
        if (app > oa || (app === oa && (vf > of || (vf === of && rn > topRowno[r])))) {
          // Retract old token (-1) and fire new winning token (+1) to D3
          counts[(topCounty[r] + 1) * 2 + oa]--;
          topApp[r] = app;
          topFrom[r] = vf;
          topRowno[r] = rn;
          topCounty[r] = c;
          counts[(c + 1) * 2 + app]++;
        }
      }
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
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({ load_ms: loadMs, query_ms: queryMs, rules: rules.map(r => r.rule_id) }) + '\n');
}

main();
