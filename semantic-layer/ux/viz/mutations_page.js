// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the built page's planner and exports: each mutation breaks one rule in a copy of studio.html and
// test_studio_page.js must fail on it. A mutation that survives means a rule has no witness.
// Run: node mutations_page.js [path/to/studio.html]   (exits non-zero if any survive or a mutation no longer applies)
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the AI box drops a year silently', "q = q.replace(/ ((?:19|20)\\d{2})(?= )/g, (x, y) => { years.push(y); return ' ·'; });", "q = q.replace(/ ((?:19|20)\\d{2})(?= )/g, ' ·');"],
  ['the AI box ignores predefined filters named by their members', "const MP = agMemberPhrases(); MP.filt.forEach(x => phrases.push(x));", "const MP = agMemberPhrases();"],
  ['the AI box reads "top 5" and does nothing', "  t.topN = W.top.n;\n}", "}"],
  ['the AI box swallows a scripted-only word', "W.intent.forEach(w => notes.push(", "[].forEach(w => notes.push("],
  ['the step log calls every bar chart stacked', "  if (t.rows.length < 2) return 'bars';", "  return 'stacked bars';"],
  ['the page exports money in cents', "fmt: v => fmt(m, v), exp: expOf(m),", "fmt: v => fmt(m, v), exp: undefined,"],
  ['every tile says fallback for result states again', "rows.push(['Result states', 'native', Q.held.length ? 'fallback' : 'native',", "rows.push(['Result states', 'fallback', 'fallback',"],
  ['the tile receipt calls a cross-fact ratio native in Tableau', "else if (nf > 1) rows.push([nm, 'native', 'blocked',", "else if (nf > 1) rows.push([nm, 'native', 'native',"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally(); let missing = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pagemut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); missing++; continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_studio_page.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('page mutations', M.length));
process.exit(T.ok(M.length) && !missing ? 0 : 1);
