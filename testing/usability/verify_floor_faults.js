// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Fork B (C22): self-falsifying parity floor verifier.
// Reads floor_faults.csv (one single-anchor fault per new floor probe), injects each fault into a temporary copy of
// studio.html, runs ONLY that probe via probe_workspace.js (PROBE_ONLY=<probe>), and requires the probe to flip from
// PASS to FAIL. Any surviving fault means the floor check is vacuous and cannot be trusted.
//
// Run: node testing/usability/verify_floor_faults.js [path/to/studio.html] [out.json]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const ROOT = path.join(__dirname, '..', '..');
const PAGE = process.argv[2] || path.join(ROOT, 'semantic-layer', 'ux', 'studio.html');
const OUT = process.argv[3] || path.join(__dirname, 'results', 'faults.json');
const CSV = path.join(__dirname, 'floor_faults.csv');

function parseCsv(text) {
  const rows = []; let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (ch === '"') q = false;
      else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') { row.push(cell); cell = ''; }
    else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
    else if (ch !== '\r') cell += ch;
  }
  if (cell.length || row.length) { row.push(cell); rows.push(row); }
  const head = rows.shift();
  return rows.filter(r => r.some(x => x.trim())).map(r => Object.fromEntries(head.map((h, i) => [h, r[i] || ''])));
}

const faults = parseCsv(fs.readFileSync(CSV, 'utf8'));
const src = fs.readFileSync(PAGE, 'utf8');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'floor-faults-'));
const report = {page: path.relative(ROOT, PAGE), when: new Date().toISOString(), total: faults.length, caught: 0, missed: 0, results: []};

for (let i = 0; i < faults.length; i++) {
  const f = faults[i];
  const hits = src.split(f.find).length - 1;
  if (hits !== 1) {
    console.log(`BROKEN  ${f.probe}  anchor hits=${hits} (${f.fault_name})`);
    report.missed++;
    report.results.push({...f, status: 'anchor_error', hits});
    continue;
  }
  const modPage = path.join(dir, `fault-${i}.html`);
  const outJson = path.join(dir, `fault-${i}.json`);
  fs.writeFileSync(modPage, src.replace(f.find, () => f.replace), 'utf8');
  const r = spawnSync(process.execPath, [path.join(__dirname, 'probe_workspace.js'), modPage, outJson], {
    env: Object.assign({}, process.env, {PROBE_ONLY: f.probe}),
    encoding: 'utf8',
    timeout: 90000,
  });
  let probePass = null, detail = null;
  if (fs.existsSync(outJson)) {
    const j = JSON.parse(fs.readFileSync(outJson, 'utf8'));
    if (j.probes && j.probes[f.probe]) {
      probePass = !!j.probes[f.probe].pass;
      detail = j.probes[f.probe].detail[0] || null;
    }
  }
  const caught = probePass === false;
  if (caught) report.caught++; else report.missed++;
  console.log(`${caught ? 'CAUGHT' : 'MISSED'}  ${f.probe} (${f.row})  ${f.fault_name}  detail=${JSON.stringify(detail)}`);
  report.results.push({probe: f.probe, row: f.row, fault_name: f.fault_name, caught, probe_pass: probePass, detail, exit: r.status});
}

fs.rmSync(dir, {recursive: true, force: true});
fs.mkdirSync(path.dirname(OUT), {recursive: true});
fs.writeFileSync(OUT, JSON.stringify(report, null, 1) + '\n');
console.log(`\nfloor fault verification: ${report.caught}/${report.total} faults caught (${report.missed} missed). Written ${path.relative(process.cwd(), OUT)}`);
process.exit(report.caught === report.total && report.total > 0 ? 0 : 1);
