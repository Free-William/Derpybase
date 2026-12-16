// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// C27 mid-task continuity mutation harness (rows first: continuity/mutations.csv).
// Breaks one continuity rule at a time in a temporary copy of studio.html and runs test_continuity.js on it.
// Every mutation must be caught with a FAIL line and non-zero exit (see ../mut_verdict.js).
// Each anchor must occur exactly once in studio.html.
//
// Run: node semantic-layer/ux/forms/mutations_continuity.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const {why, tally} = require('../mut_verdict.js');

function readCSV(file) {
  const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') { q = true; }
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); cell = '';
      if (row.some(x => x !== '')) rows.push(row);
      row = [];
    } else cell += c;
  }
  if (cell !== '' || row.length) { row.push(cell); if (row.some(x => x !== '')) rows.push(row); }
  const head = rows.shift() || [];
  return rows.map(r => Object.fromEntries(head.map((k, idx) => [k.trim(), (r[idx] || '').trim()])));
}

const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const ALL = readCSV(path.join(__dirname, 'continuity', 'mutations.csv'));
const M = ALL.filter(m => !process.env.CONT_MUT || m.id.includes(process.env.CONT_MUT) || m.name.includes(process.env.CONT_MUT));

const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'contmut-'));

const run = (file, filterCase) => new Promise(res => {
  const args = [path.join(__dirname, 'test_continuity.js'), file, '--fail-fast', '--quiet'];
  if (filterCase) args.push('--case', filterCase);
  const c = spawn(process.execPath, args, {env: Object.assign({}, process.env)});
  let stdout = '', stderr = '', done = false;
  c.stdout.on('data', d => stdout += d);
  c.stderr.on('data', d => stderr += d);
  const t = setTimeout(() => {
    if (!done) { done = true; c.kill('SIGKILL'); res({status: null, stdout, stderr, error: {code: 'ETIMEDOUT'}}); }
  }, 120000);
  c.on('close', code => {
    if (!done) { done = true; clearTimeout(t); res({status: code, stdout, stderr}); }
  });
});

const jobs = [];
M.forEach((m, i) => {
  const hits = src.split(m.anchor).length - 1;
  if (hits !== 1) {
    broken.push(`${m.id}:${m.name}`);
    console.log(`MISSING or repeated anchor (${hits} hits) for mutation ${m.id}:`, m.name);
    return;
  }
  const f = path.join(dir, `studio-${i}.html`);
  fs.writeFileSync(f, src.replace(m.anchor, () => m.replacement));
  jobs.push([m, f]);
});

(async () => {
  let k = 0;
  const res = new Array(jobs.length);
  await Promise.all([0, 1, 2].map(async () => {
    while (k < jobs.length) {
      const j = k++;
      res[j] = await run(jobs[j][1], jobs[j][0].filter_case);
    }
  }));
  jobs.forEach(([m], j) => {
    const r = res[j], v = T.add(`${m.id} ${m.name}`, r);
    console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), m.id, m.name, '·', why(r));
  });
  fs.rmSync(dir, {recursive: true, force: true});
  console.log(T.line('continuity mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
