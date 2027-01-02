// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Mutation check for core/recipe_rows.js: each break must make test_recipe_rows.js fail. `node mutations_recipes.js`.
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const SRC = fs.readFileSync(path.join(__dirname, 'core', 'recipe_rows.js'), 'utf8');
const M = [
  ['aggregate wrapper kept', "return (m ? m[2] : t)", "return (t)"],
  ['host well ignored', "const out = Object.assign({}, given)", "const out = {}"],
  ['missing roles drawn anyway', "if (missing.length) return {data: null", "if (false) return {data: null"],
  ['absent roles not named', "if (absent.length) notes.push", "if (false) notes.push"],
  ['claim-id note dropped', "if (!roles.claim) notes.push", "if (false) notes.push"],
  ['month gaps skipped', "const months = monthsBetween(ms[0], ms[ms.length - 1]);", "const months = [...new Set(ms)];"],
  ['month-only note dropped', "if (noDay) notes.push", "if (false) notes.push"],
  ['undated rows guessed as January', 'const w = when(r[roles.service_date]);', "const w = when(r[roles.service_date]) || {month: '2024-01', day: 1};"],
  ['blank paid silent', "if (unpaid) notes.push", "if (false) notes.push"],
  ['fourth payer drawn', "if (dict.payer.length > 3) return", "if (false) return"],
  ['long span drawn', "if (months.length > (o.maxMonths || 60)) return", "if (false) return"],
  ['partial not held', "'held', 'partial']", "'held']"],
  ['known payer colour overwritten', "if (!K.PCOL[p]) K.PCOL[p]", "K.PCOL[p]"],
  ['dict order not first-seen', "if (i == null) { i = dict[k].length;", "if (i == null) { i = 0;"],
];
const {verdict, why, baseline} = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'mut_verdict.js'));
const f = path.join(os.tmpdir(), `recipe_mut_${process.pid}.js`);
const runOn = text => {
  fs.writeFileSync(f, text);
  try {
    return spawnSync('node', [path.join(__dirname, 'test_recipe_rows.js')], {env: Object.assign({}, process.env, {RECIPE_JS: f}), encoding: 'utf8', timeout: 120000});
  } finally { fs.unlinkSync(f); }
};
const no = baseline(runOn(SRC));
if (no) { console.log('BASELINE', no); process.exit(2); }
let notCaught = 0, stale = 0;
for (const [name, from, to] of M) {
  if (!SRC.includes(from)) { console.log('STALE', name); stale++; continue; }
  const r = runOn(SRC.replace(from, to)), v = verdict(r);
  console.log(v === 'caught' ? 'caught  ' : v === 'survived' ? 'SURVIVED' : v.toUpperCase().padEnd(8), name, v === 'caught' ? '' : why(r));
  if (v !== 'caught') notCaught++;
}
console.log(`${M.length - notCaught - stale}/${M.length} mutations caught`);
process.exit(notCaught || stale ? 1 : 0);
