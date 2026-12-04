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
  ['the plate never shows a lock', "const st = !need.length ? 'idle' : miss.length ? 'clash' : state.rows.some(d => DIM[d]) ? 'lock' : 'need';", "const st = !need.length ? 'idle' : miss.length ? 'clash' : 'need';"],
  ['Stop doesn\'t stop the replay', "if (SNAP.busy){ SNAP.stop = true; return; }", "if (SNAP.busy){ return; }"],
  ['a clashing board offers no fix on the plate', "${p.st==='clash' ? `<button class=\"snapfix\"", "${false ? `<button class=\"snapfix\""],
  ['the piece swallows its x button\'s keys', "if (!c || !SNAP.on || e.target!==c) return;", 'if (!c || !SNAP.on) return;'],
  ['reading order left as the old shelves', 'if (on){ board.insertBefore(v, board.firstChild);', 'if (false){'],
  ['the replay records every piece in undo', "HIST.restoring = true; // the replay", "HIST.restoring = false; // the replay"],
  ['the refusal offers no all-member denominator', 'const ad = allDenSwap(id, F);', 'const ad = null;'],
  ['the all-member denominator is split by specialty after all', "for (const k of keys.keys()) allDen[k] = g[denKey(k)] ?? null;", "for (const k of keys.keys()) allDen[k] = (g[denKey(k)] ?? 0) / 4;"],
  ['the receipt drops the denominator scope', "${Q.denNote ? `<dt>Denominator</dt>", "${false ? `<dt>Denominator</dt>"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'snapmut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_snap.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('snap mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
