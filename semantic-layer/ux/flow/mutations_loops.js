// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Break one rule of the energy flow with loops at a time and check that test_loops.js fails. loops.js, layers.js and
// layers_tab.js are embedded in studio.html verbatim, so each change is made in a copy of the page and, for the two
// library files, in a copy of the file too (the node checks read them). A mutation the tests miss is a check that can't fail.
// Run: node mutations_loops.js [path/to/studio.html]
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const page = fs.readFileSync(PAGE, 'utf8'), lp = fs.readFileSync(path.join(__dirname, 'loops.js'), 'utf8'), lj = fs.readFileSync(path.join(__dirname, 'layers.js'), 'utf8');
const M = [
  ['heat bands get a scale of their own', 'const route = {}, W8 = l => Math.max(1.5, l.w * k);', "const route = {}, W8 = l => Math.max(1.5, l.w * k * (l.carrier === 'heat' ? 1.2 : 1));"],
  ['the lanes stack in the wrong order', 'lane[l.key] = base + acc + 14 + W8(l) / 2; acc += W8(l) + 16;', 'lane[l.key] = base + 60 - acc + W8(l) / 2; acc += W8(l) + 16;'],
  ['losses leave from the bottom of a step', "const kindRank = t => t.kind === 'loss' ? 0 : t.lane === 'main' ? 1 : 2;", "const kindRank = t => t.kind === 'loss' ? 3 : t.lane === 'main' ? 1 : 2;"],
  ['nothing is marked as going back', "back: !!(M.loops && sb.kind === 'hub'", "back: !!(false && sb.kind === 'hub'"],
  ['the balance check never fails a step', "if (cues.balance && b){ const ok = Math.abs(b.gap) <= .0151;", "if (cues.balance && b){ const ok = true;"],
  ['the balance cue is ignored', "if (cues.balance && b){ const ok", "if (false && b){ const ok"],
  ['without loops the hub is still one node', "if (n.kind === 'hub' && !loops){", "if (n.kind === 'hub' && false){"],
  ['a focused step lights nothing', "wrap.classList.toggle('lp-lit', !!id);", "wrap.classList.toggle('lp-lit', false);"],
  ['a focused step makes no sound', "if (F && F.play && g) F.play('note',", "if (false) F.play('note',"],
  ['arrow keys go the wrong way', "i + (e.key === 'ArrowLeft' ? -1 : 1)", "i + (e.key === 'ArrowLeft' ? 1 : -1)"],
  ['focus is lost on every redraw', "if (had){ const t = el.querySelector(`.lp-node", "if (false){ const t = el.querySelector(`.lp-node"],
  ['the story counts losses as product', "const prod = M.nodes.filter(n => n.kind === 'product')", "const prod = M.nodes.filter(n => n.kind === 'product' || n.kind === 'loss')"],
  ['Loops back makes a loop on US energy too', "if (bands && sourceOf(b) === 'plant' && on(b, 'loop')) return 'loop';", "if (bands && on(b, 'loop')) return 'loop';"],
  ['swapping the nodes keeps the other set\'s pieces', '  SWAP[sourceOf(st)](st);\n', ''],
  ['Year fits the plant', "  if (theirs && theirs !== src){", "  if (theirs && theirs !== src && id !== 't_year'){"],
  ['a plant cue fits without bands', "if (rail === 'cues' && PLANT_CUES.includes(id) && !(on(st, 'links') && on(st, 'weight'))) return {ok: false", 'if (false) return {ok: false'],
  ['a plant recipe takes years', "    if (pl) return {why: 'The plant figures are one design point", "    if (false) return {why: 'The plant figures are one design point"],
  ['an energy recipe takes loops', "if (r.loops){ if (!pl) return", "if (r.loops){ if (false) return"],
  ['the plant board shows the layered stage', 'ls.hidden = plant; ps.hidden = !plant;', 'ls.hidden = false; ps.hidden = !plant;'],
  ['the pill says EIA on the plant board', "pill.textContent = !real ? orig.t : pl ? 'Published figures · PSI/EPFL' : 'Real data · US EIA';", "pill.textContent = !real ? orig.t : 'Real data · US EIA';"],
  ['a plant recipe goes to the care board', "recipe.nodes.by === 'plant' && LP && PLANT)))", "recipe.nodes.by === 'plantx' && LP && PLANT)))"],
  ['the AI box ignores loops', "has(q, FLOW_LOOPY) && (has(q, FLOW_ENERGY)", "has(q, /^$/) && (has(q, FLOW_ENERGY)"],
  ['the AI box always loops', "const unroll = has(q, /\\b(no loops?|without loops?|unroll\\w*|plain sankey)\\b/);", 'const unroll = false;'],
];
const {why, tally} = require('../mut_verdict.js');   // caught only on a failing check: non-zero exit AND a FAIL line
const T = tally(), missed = [];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'loopsmut-'));
for (const [name, from, to] of M){
  const k = page.split(from).length - 1;
  if (k !== 1){ console.log(`SKIP ${name}: the snippet occurs ${k} times in the page`); missed.push(name + ' (snippet)'); continue; }
  const f = path.join(tmp, 'studio.html'), pf = path.join(tmp, 'loops.js'), lf = path.join(tmp, 'layers.js');
  fs.writeFileSync(f, page.replace(from, to)); fs.writeFileSync(pf, lp.includes(from) ? lp.replace(from, to) : lp); fs.writeFileSync(lf, lj.includes(from) ? lj.replace(from, to) : lj);
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_loops.js'), f, pf, lf], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(`${v === 'caught' ? 'caught' : v === 'survived' ? 'MISSED' : 'NOT CAUGHT (' + v + ')'}  ${name}  (${why(r)})`);
}
fs.rmSync(tmp, {recursive: true, force: true});
console.log(T.line('loop mutations', M.length) + (missed.length ? `; skipped: ${missed.join('; ')}` : ''));
process.exit(T.ok(M.length) && !missed.length ? 0 : 1);
