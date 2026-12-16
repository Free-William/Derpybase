// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one restricted-field rule at a time in a copy of the built page (the paths app.html draws outside the chart
// engine) and runs test_restricted.js on it. Every mutation must be caught; one that survives means a rule has no witness.
// Run: node mutations_restricted.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  // review finding 1: table views read ZIP3 with no suppression
  ['the Build table shows small cells', 'const sc = supCell(Q, r.k); if (sc) return', 'const sc = null; if (sc) return'],
  ['the Build table shows a total that holds suppressed cells', 'if (totWhy) return `<td class="n na"', 'if (false) return `<td class="n na"'],
  ['the Build table masks ZIP3 labels again, unlike the Crosstab and the Map', 'if (restricted(d)) return `<td class="rx" title="Restricted: shown as the Crosstab and the Map show it; small cells are suppressed">${esc(v)}</td>`;', "if (restricted(d)) return '<td>•••</td>';"],
  ['the map prints its total over suppressed areas (the old complementary rule)', "if (rdims.length) F = DV.suppress(F, {complementary: false});", "if (rdims.length) F = DV.suppress(F, {complementary: S.mark === 'map'});"],
  ['a tile\'s table shows small cells', 'const sc = supCell(Q, r.k); return `<td>', 'const sc = null; return `<td>'],
  ['the drill opens a ZIP3 cell\'s member rows', "if (rd){ $('#wiki').innerHTML", "if (false){ $('#wiki').innerHTML"],
  // review finding 2: held counts that a suppressed cell could be worked out from
  ['the query never withholds the held count', "if (claimMeas.length){ Q.heldWithheld = 'small cells are suppressed';", 'if (false){'],
  ['the receipt lines give the held count anyway', 'const heldLine = (Q, n) => Q.heldWithheld ?', 'const heldLine = (Q, n) => false ?'],
  ['the routing receipt gives the held count anyway', "<dt>Holds scope</dt><dd>${Q.heldWithheld ?", '<dt>Holds scope</dt><dd>${false ?'],
  ['the tile meta gives the held count anyway', 'const held = Q.heldWithheld ? ` · ⏸ held count withheld', 'const held = false ? ` · ⏸ held count withheld'],   // the tile's own meta line (a later caption line starts the same way)
  ['the table footer lists held codes with counts anyway', 'Q.held.length && Q.heldWithheld ? `Held chains at', 'false ? `Held chains at'],
  ['the steps give the suppressed cell\'s row and member counts', "steps.forEach((x, i) => { steps[i] = x.replace(/^(\\w+): (\\d+) rows, \\d+ after filters/", "steps.forEach((x, i) => { steps[i] = x.replace(/^NEVER/"],
  // the key set's member counts: a small key set's size would be a suppressed cell's size
  ['the key set prints member counts under 11', "function kCount(n){ return n > 0 && n < SUPPRESS_K ?", "function kCount(n){ return false ?"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'restrmut-'));
for (const [name, a, b] of M) {
  const at = src.indexOf(a);
  if (at < 0 || src.indexOf(a, at + 1) >= 0) { console.log(at < 0 ? 'MISSING anchor for mutation:' : 'AMBIGUOUS anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_restricted.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('restricted-field mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
