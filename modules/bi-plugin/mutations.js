// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the plugin core: each mutation breaks one rule in core/plugin_core.js on purpose, and
// test_plugin.js must fail on it. A survivor means a rule has no witness. Run: node mutations.js (exits non-zero if any
// survive or no longer apply).
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const SRC = fs.readFileSync(path.join(__dirname, 'core', 'plugin_core.js'), 'utf8');
const M = [
  ['no-result state keeps the tool\'s value', "if (st === 'none') v = null;", ''],
  ['confirmed zero with a blank stays blank', "if (st === 'zero' && v == null) v = 0;", ''],
  ['confirmed blank kept as confirmed', "if ((st === 'ok' || st === 'partial') && v == null) st = 'none';", ''],
  ['unknown word read as confirmed', "if (!st) { st = 'unknown';", "if (!st) { st = 'ok';"],
  ['unknown word not reported', "if (unknownWords.size) notes.push", "if (false) notes.push"],
  ['missing state field not reported', "if (missing.length) notes.push", "if (false) notes.push"],
  ['repeated axis value not reported', "if (dup) notes.push", "if (false) notes.push"],
  ['blank read as zero', "const num = v => isNull(v) ? null :", "const num = v => isNull(v) ? 0 :"],
  ['Tableau %null% read as a value', "v === '%null%' ||", ''],
  ['aggregate prefix not stripped', "return m ? m[2] :", "return m ? m[0] :"],
  ['held count dropped', "if (hc && num(r[hc])) o.held[id] = num(r[hc]);", ''],
  ['months not sorted', "if (time) xs.sort();", ''],
  ['ratio treated as additive', "additive: !/rate|ratio|per |pmpm|average|avg|%/i.test(v)", "additive: true"],
  ['no prompt without a measure', "if (!m.x || !y.length) return {frame: null", "if (false) return {frame: null"],
  ['Power BI roles ignored', "y: role('y'), currency}", "y: [], currency}"],
  ['Tableau bare-name match removed', "|| cols.find(c => P.bare(c) === P.bare(name))", ''],
  ['line over time becomes bars', "mark: prefer || (time ? 'line' : 'bar')", "mark: prefer || 'bar'"],
  ['targets include native items', "if (n.level !== 'native') out.push", "out.push"],
];
let survived = 0, stale = 0;
for (const [name, from, to] of M) {
  if (!SRC.includes(from)) { console.log('STALE', name); stale++; continue; }
  const f = path.join(os.tmpdir(), `plugin_mut_${process.pid}.js`);
  fs.writeFileSync(f, SRC.replace(from, to));
  const r = spawnSync('node', [path.join(__dirname, 'test_plugin.js')], {env: Object.assign({}, process.env, {PLUGIN_JS: f}), encoding: 'utf8'});
  if (r.status === 0) { console.log('SURVIVED', name); survived++; } else console.log('caught  ', name);
  fs.unlinkSync(f);
}
console.log(`${M.length - survived - stale}/${M.length} mutations caught`);
process.exit(survived || stale ? 1 : 0);
