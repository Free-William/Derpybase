// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the Flows tab on a phone: each mutation breaks one rule in a copy of studio.html and
// test_mobile.js must fail on it. A mutation that survives means a rule has no witness.
// Run: node flow/mutations_mobile.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the title row stays side by side on a phone', ".fl-top{flex-direction:column;gap:8px}", ".fl-top{gap:8px}"],
  ['the care drawing shrinks to the screen again', ".fl-canvas>.fl-svg{min-width:620px}", ".fl-canvas>.fl-svg{}"],
  ['the care drawing cannot scroll sideways', ".fl-canvas{overflow-x:auto;-webkit-overflow-scrolling:touch}", ".fl-canvas{}"],
  ['the energy board grows to its widest drawing', ".fl-layers .fl-lmain{grid-template-columns:minmax(0,1fr)}.fl-layers .fl-lmain>div{min-width:0}", ".fl-layers .fl-lmain{grid-template-columns:1fr}"],
  ['the layered drawing shrinks to the screen again', ".lx-stage>.lx-svg{min-width:640px}", ".lx-stage>.lx-svg{}"],
  ['the plant drawing shrinks to the screen again', ".lp-stage .lp-svg{min-width:900px}", ".lp-stage .lp-svg{}"],
  ['the layered drawing cannot scroll sideways', ".lx-stage{overflow-x:auto;-webkit-overflow-scrolling:touch}", ".lx-stage{}"],
  ['the plant board keeps the years\' lede', "const want = plant ? PLEDE : V.ledeL;", "const want = V.ledeL;"],
  ['the years\' lede never comes back', "if (V.ledeL == null) V.ledeL = lede.innerHTML;", "if (V.ledeL == null) V.ledeL = PLEDE;"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(); let missing = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mobmut-'));
for (const [name, a, b] of M) {
  const k = src.split(a).length - 1;
  if (k !== 1) { console.log(k ? 'AMBIGUOUS anchor for mutation:' : 'MISSING anchor for mutation:', name); missing++; continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_mobile.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('phone mutations', M.length));
process.exit(T.ok(M.length) && !missing ? 0 : 1);
