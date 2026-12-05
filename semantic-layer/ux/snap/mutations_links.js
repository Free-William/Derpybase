// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one rule of the parameter pieces and hierarchy stacks at a time in a copy of the built page, and runs
// test_links.js on it. Every mutation must be caught.
// Run: node mutations_links.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the linked filter reads a baked value, not the parameter', "test:(fact, r) => isP(r)}", "test:(fact, r) => r.payer==='HW'}"],
  ['popping a value out forgets the baked value', "state.params = {...state.params, [p]: PARAMS[p].baked[from]};", "state.params = {...state.params, [p]: 'BB'};"],
  ['the linked calculation ignores the pick', "f:r => isP(r) ? MEAS.paid.f(r) : 0", "f:r => MEAS.paid.f(r)"],
  ['a pick is not an undo step', "snapKeys.push('params', 'links')", "void 0"],
  ['taking the parameter out strands its pieces', "state.vals = state.vals.filter(x => !gone.includes(x)); state.filters = state.filters.filter(x => !gone.includes(x));", ""],
  ['the dashboard has no control for its pinned sheets', "if (!host || !used.length) return;", "return;"],
  ['the replay drops parameters', "save: () => state.links.slice(), clear: () => { state.links = []; }, restore: l => { state.links = l; },\n  play: async (l, {wait, stopped}) => { for (const p of l){", "save: () => state.links.slice(), clear: () => { state.links = []; }, restore: l => { state.links = l; },\n  play: async (l, {wait, stopped}) => { for (const p of []){"],
  ['stacks ignore the declared roll-ups', "while (j + 1 < chips.length && parentOf(chips[j+1].dataset.id)===chips[j].dataset.id) j++;", ""],
  ['a locked level can still be drilled into', "if (!F.ok){ addToCanvas(kid); return; }", ""],
  ['proposed roll-ups look approved', "prop = H.approval && H.approval!=='approved';", "prop = false;"],
  ['each level shows its parent\'s sockets', "return Object.keys(DIM[id] || {});", "return Object.keys(DIM[parentOf(id)] || DIM[id] || {});"],
  ['native Power BI claims a parameter it doesn\'t have', "lab = t==='powerbi' ? 'Slicer on a disconnected table' : 'Parameter'", "lab = 'Parameter'"],
  ['a parameter can be taken out from under its pinned sheets', "  if (pins){ toast(", "  if (false){ toast("],
  ['a pick drops keyboard focus', "if (LK.focus){ const f = $(LK.focus); LK.focus = null; if (f){ f.focus(); } }", "if (LK.focus){ LK.focus = null; }"],
  ['a pick lands in the middle of the replay', "if (SNAP.busy){ renderAll(); toast('The replay", "if (false){ renderAll(); toast('The replay"],
  ['a linked piece can sit on the board without its parameter', "if (need.length) state.links = [...state.links, ...new Set(need)];", ""],
  ['a wire goes missing', "consumers(p).forEach(id => {", "consumers(p).slice(1).forEach(id => {"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'linkmut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_links.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('link mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
