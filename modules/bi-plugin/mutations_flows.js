// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Mutation check for the flow cards: each break, made in the built Tableau extension (recipes/tableau/dist), must make
// test_flows.js fail. Run after `python3 build.py tableau-hybrids`: `node mutations_flows.js`.
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const DIST = path.join(__dirname, 'recipes', 'tableau', 'dist');
const M = [
  ['flow_rows.js', 'paid left in dollars', 'Math.round(+r[roles.paid] * 100)', 'Math.round(+r[roles.paid])'],
  ['flow_rows.js', 'void kept as a visit', 'status: st, chain', "status: 'settled', chain"],
  ['flow_rows.js', 'void note dropped', 'if (voided) notes.push', 'if (false) notes.push'],
  ['flow_rows.js', 'claim id lost', "chain: chain != null ? chain : 'row' + i", "chain: 'row' + i"],
  ['flow_rows.js', 'no setting drawn anyway', "if (!attr) return {rows: null", "if (false) return {rows: null"],
  ['flow_rows.js', 'specialty used over bill kind', "roles.bill_kind ? 'bill_kind' : roles.specialty", "roles.specialty ? 'specialty' : roles.bill_kind"],
  ['flow_rows.js', 'payer card drawn as a plain network', "if (card.as) b.as", "if (false) b.as"],
  ['hybrids_view.js', 'payer colours by first-seen order', 'known.includes(p) ? FV.DEFAULT.payerColor(p)', 'false ? 0'],
  ['hybrids_main.js', 'pick selects nothing', 'if (!f || !p) return;', 'return;'],
  ['hybrids_main.js', 'members sent as text', 'native.has(m) ? native.get(m) : m', 'm'],
  ['hybrids_view.js', 'ctrl-click replaces', 'if (!(p.additive && p.attr === pickAttr))', 'if (true)'],
  ['hybrids_view.js', 'ctrl-click never takes back', 'else if (picked.has(p.value)) picked.delete(p.value);', ''],
  ['hybrids_view.js', 'empty click keeps the pick', 'if (!picked.size) return; picked.clear();', 'return;'],
  ['hybrids_view.js', 'pick not lit', "focus: picked.size ? {attr: pickAttr, values: [...picked.keys()]} : null", 'focus: null'],
  ['flow_rows.js', 'blank setting becomes a node', 'if (isNull(v)) { if (role === attr) noNode++; return null; }', ''],
  ['flow_rows.js', 'claim lines counted as claims', 'if (chain != null && byChain.has(chain))', 'if (false)'],
];
const {verdict, why, baseline} = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'mut_verdict.js'));
const run = () => spawnSync('node', [path.join(__dirname, 'test_flows.js')], {env: Object.assign({}, process.env, {FLOWS_HOST: 'tableau', FLOW_ROWS_JS: path.join(DIST, 'flow_rows.js')}), encoding: 'utf8', timeout: 300000});
const no = baseline(run());
if (no) { console.log('BASELINE', no); process.exit(2); }
let survived = 0, stale = 0;
for (const [file, name, from, to] of M) {
  const f = path.join(DIST, file), src = fs.readFileSync(f, 'utf8');
  if (!src.includes(from)) { console.log('STALE', name); stale++; continue; }
  fs.writeFileSync(f, src.replace(from, to));
  try {
    const r = run(), v = verdict(r);
    if (v !== 'caught') { console.log(v, name, why(r)); survived++; } else console.log('caught  ', name);
  } finally { fs.writeFileSync(f, src); }
}
console.log(`${M.length - survived - stale}/${M.length} mutations caught`);
process.exit(survived || stale ? 1 : 0);
