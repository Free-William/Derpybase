// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one snap rule at a time in a copy of the built page and runs test_snap.js on it. Every mutation must be caught
// (the test must fail); a mutation that survives means the tests don't guard that rule.
// Run: node mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['every piece fits (no refusals)', "  const missing = {};\n  if (sh==='vals' && MEAS[id]){", "  const missing = {}; return {ok:true};\n  if (sh==='vals' && MEAS[id]){"],
  ['dimension teeth drawn by hand, not from DIM', 'return Object.keys(DIM[id] || {});', "return ['member_month','claim_event','claim_held','intake'];"],
  ['the refusal offers no swap', 'if (F.clashes) acts.push(`<button class="go" data-snapswap', 'if (false) acts.push(`<button class="go" data-snapswap'],
  ['the replay loses the chart', "if (saved.viz!=='table'){", 'if (false){'],
  ['Delete does nothing', "if (e.key==='Delete' || e.key==='Backspace'){", "if (false){"],
  ['double-click skips the fit check', 'if (!SNAP.on) return baseAdd(id);', 'return baseAdd(id);'],
  ['a drop lands at the end, not where it was dropped', "arr.splice(idx==null ? arr.length : Math.min(idx, arr.length), 0, id);", 'arr.push(id);'],
  ['the plate never shows a lock', "const st = !need.length ? 'idle' : miss.length ? 'clash' : state.rows.length ? 'lock' : 'need';", "const st = !need.length ? 'idle' : miss.length ? 'clash' : 'need';"],
];
let caught = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'snapmut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_snap.js'), f], {encoding: 'utf8', timeout: 300000});
  const ok = r.status !== 0; caught += ok;
  console.log(ok ? 'caught  ' : 'SURVIVED', name, ok ? '' : r.stdout.slice(-300));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(`${caught}/${M.length} snap mutations caught`);
if (caught !== M.length) process.exitCode = 1;
