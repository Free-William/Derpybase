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
  ['Power BI summarized companion names not found', "|| find(unsummarized(m) + ' state'), h", ", h"],
  ['two fields that could be one companion used silently', "(comp.ambiguous || []).forEach(", "[].forEach("],
  ['summarized name beats the exact companion', "const s = find(P.bare(m) + ' state') || find(unsummarized(m) + ' state')", "const s = find(unsummarized(m) + ' state') || find(P.bare(m) + ' state')"],
  ['missing state field not reported', "if (missing.length) notes.push", "if (false) notes.push"],
  ['repeated axis value not reported', "if (dup) notes.push", "if (false) notes.push"],
  ['blank read as zero', "if (isNull(v) || typeof v === 'boolean') return null;", "if (isNull(v)) return 0;"],
  ['whitespace not blank', "(v.trim() === '' || v === '%null%')", "(v === '' || v === '%null%')"],
  ['infinity is a number', "return Number.isFinite(x) ? x : null;", "return isNaN(x) ? null : x;"],
  ['dates keyed as raw text', "v instanceof Date ? (isNaN(v) ? '(null)' : iso(v)) : String(v)", "String(v)"],
  ['first-of-month dates not read as months', "return v instanceof Date && monthly && k !== '(null)' ? k.slice(0, 7) : k;", "return k;"],
  ['any 4 digits read as a year', "(m.xTime && YEAR.test(v))", "YEAR.test(v)"],
  ['null member sorts first on time', "xs.splice(xs.indexOf('(null)'), 1); xs.push('(null)');", ""],
  ['second measure dropped silently', "if (m.color && y.length > 1) notes.push", "if (false) notes.push"],
  ['truncated data not reported', "if (m.truncated) notes.push", "if (false) notes.push"],
  ['duplicate rows last-wins', "if (prev && (prev[id] !== v || prev.st[id] !== o.st[id])) {", "if (false) {"],
  ['mixed states reported as an unknown word', "if (word === '*') mixed = true; else if (word)", "if (word)"],
  ['Power BI duplicate captions collapse', "while (used[nm]) nm =", "while (false) nm ="],
  ['Power BI date axis not time', "xc.type && (xc.type.dateTime ||", "xc.type && (false ||"],
  ['Tableau date column not time', "m.xTime = !!(xc && /date/i.test(xc.dataType || ''));", "m.xTime = false;"],
  ['calculation name stripped like an aggregate', "return m && balanced(m[2]) ? m[2] : t;", "return m ? m[2] : t;"],
  ['Tableau %null% read as a value', " || v === '%null%')", ")"],
  ['aggregate prefix not stripped', "return m && balanced(m[2]) ? m[2] : t;", "return t;"],
  ['held count dropped', "if (hc && num(r[hc])) o.held[id] = num(r[hc]);", ''],
  ['months not sorted', "if (time) { xs.sort();", "if (time) {"],
  ['ratio treated as additive', "additive: !/rate|ratio|per |pmpm|average|avg|%/i.test(v)", "additive: true"],
  ['no prompt without a measure', "if (!m.x || !y.length) return {frame: null", "if (false) return {frame: null"],
  ['Power BI roles ignored', "y: role('y'), currency,", "y: [], currency,"],
  ['Tableau bare-name match removed', "|| cols.find(c => P.bare(c) === P.bare(name))", ''],
  ['line over time becomes bars', "mark: prefer || (time ? 'line' : 'bar')", "mark: prefer || 'bar'"],
  ['targets include native items', "if (n.level !== 'native') out.push", "out.push"],
];
// Judged by mut_verdict.js: a FAIL line and a non-zero exit is a catch; a crash (the mutated core throws before a
// check runs) or a timeout is not. The unmutated core runs first through the same path and must pass (audit 3,
// Antigravity P1-15c: any non-zero exit used to count as caught).
const {verdict, why, baseline} = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'mut_verdict.js'));
const f = path.join(os.tmpdir(), `plugin_mut_${process.pid}.js`);
const runOn = text => {
  fs.writeFileSync(f, text);
  try {
    return spawnSync('node', [path.join(__dirname, 'test_plugin.js')], {env: Object.assign({}, process.env, {PLUGIN_JS: f}), encoding: 'utf8', timeout: 120000});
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
