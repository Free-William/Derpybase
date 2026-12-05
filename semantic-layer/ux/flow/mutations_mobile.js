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
  // two rules keep the board in the screen (the phone media query and the narrow-tab container query): break both
  ['the energy board grows to its widest drawing', ".fl-layers .fl-lmain{grid-template-columns:minmax(0,1fr)}.fl-layers .fl-lmain>div{min-width:0}", ".fl-layers .fl-lmain{grid-template-columns:1fr}",
   "@container (max-width:900px){.fl-layers .fl-lmain{grid-template-columns:minmax(0,1fr)}", "@container (max-width:900px){.fl-layers .fl-lmain{grid-template-columns:1fr}"],
  ['the layered drawing shrinks to the screen again', ".lx-stage>.lx-svg{min-width:640px}", ".lx-stage>.lx-svg{}"],
  ['the plant drawing shrinks to the screen again', ".lp-stage .lp-svg{min-width:900px}", ".lp-stage .lp-svg{}"],
  ['the layered drawing cannot scroll sideways', ".lx-stage{overflow-x:auto;-webkit-overflow-scrolling:touch}", ".lx-stage{}"],
  ['the views stack in rows again, pushing the chart down', ".fl-modes{display:grid;grid-auto-flow:column;grid-template-columns:none;grid-auto-columns:132px;overflow-x:auto;gap:6px;padding-bottom:4px;scroll-snap-type:x proximity}.fl-modes>.fl-mode{grid-row:1;scroll-snap-align:start}.fl-modes>.fl-sent{grid-row:2;grid-column:1/span 7;position:sticky;left:0;width:calc(100vw - 60px)}", ""],
  ['the care chart has no swipe cue', ".fl-canvas::before{content:'⇆ swipe the chart';", ".fl-canvas::before{content:none;"],
  ['phone buttons go back to 29 px', ".fl-wrap button,.fl-layers button,.fl-layers .lx-ctl button{min-height:40px;height:auto}", ".fl-wrap button,.fl-layers button,.fl-layers .lx-ctl button{}"],
  ['the deck lets the front year slide out of view', "if (r.left < d.left || r.right > d.right) dk.scrollLeft +=", "if (false) dk.scrollLeft +="],
  ['the layered chart has no swipe cue', ".lx-stage::before,.lp-stage::before{content:'⇆ swipe the chart';", ".lx-stage::before,.lp-stage::before{content:none;"],
  ['the plant board keeps the years\' lede', "const want = plant ? PLEDE : V.ledeL;", "const want = V.ledeL;"],
  ['the years\' lede never comes back', "if (V.ledeL == null) V.ledeL = lede.innerHTML;", "if (V.ledeL == null) V.ledeL = PLEDE;"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(); let missing = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mobmut-'));
for (const [name, ...pairs] of M) {
  let out = src, bad = 0;
  for (let i = 0; i < pairs.length; i += 2) {
    const k = src.split(pairs[i]).length - 1;
    if (k !== 1) { console.log(k ? 'AMBIGUOUS anchor for mutation:' : 'MISSING anchor for mutation:', name); bad = 1; break; }
    out = out.replace(pairs[i], pairs[i + 1]);
  }
  if (bad) { missing++; continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, out);
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_mobile.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('phone mutations', M.length));
process.exit(T.ok(M.length) && !missing ? 0 : 1);
