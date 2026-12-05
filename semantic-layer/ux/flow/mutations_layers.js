// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Break one rule of the layered flows at a time and check that test_layers.js fails. layers.js and layers_tab.js are
// embedded in studio.html verbatim, so each change is made in a copy of the page and, for layers.js, in a copy of the
// file too (the node checks read the file). A mutation the tests miss is a check that can't fail.
// Run: node mutations_layers.js [path/to/studio.html]
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const page = fs.readFileSync(PAGE, 'utf8'), lj = fs.readFileSync(path.join(__dirname, 'layers.js'), 'utf8');
const M = [
  ['each year gets its own scale', 'const G = M.byYear[y], k = Fr.k,', 'const G = M.byYear[y], k = Fr.k * (1 + (y % 3) * .05),'],
  ['node slots move with the year', 'nodes[n.id] = {id: n.id, x: s.x, y: s.y0, h:', 'nodes[n.id] = {id: n.id, x: s.x, y: s.y0 + (y % 2) * 3, h:'],
  ['bands arrive in any order', 'L.filter(l => l.b === n.id).sort((a, b) => Fr.slot[a.a].y0 - Fr.slot[b.a].y0)', 'L.filter(l => l.b === n.id)'],
  ['the deck tint is reversed', 'fill = tint ? (d > 0 ? DIV.up : d < 0 ? DIV.down', 'fill = tint ? (d < 0 ? DIV.up : d > 0 ? DIV.down'],
  ['the front card is tinted too', 'tint = cues.tint && !front;', 'tint = cues.tint;'],
  ['ghosts after the front year are not dotted', 'fut = j > yi, ref', 'fut = j < yi, ref'],
  ['the front year is drawn as its own ghost', "      if (yy === y) return;\n      // each other year", "      // each other year"],
  ['a ratio badge is off by one', "t.ratio >= 2 ? t.ratio.toFixed(1) + '×'", "t.ratio >= 2 ? (t.ratio - 1).toFixed(1) + '×'"],
  ['nothing ever reads as about the same', "dir = Math.abs(pct) < .03 ? 'flat'", "dir = Math.abs(pct) < 0 ? 'flat'"],
  ['steady counts any step', 'steady: n > 1 ? Math.max(up, down) / (n - 1) : 1', 'steady: 1'],
  ['Year fits without bands', "if ((rail === 'layer' || rail === 'loop') && !(on(st, 'links') && on(st, 'weight'))){", 'if (false){'],
  ['a cue fits without layers', "if (rail === 'cues' && YEAR_CUES.includes(id) && !on(st, 'layer')) return {ok: false", 'if (false) return {ok: false'],
  ['taking Year off keeps the cues', "  if (!on(st, 'layer')) st.cues = (st.cues || []).filter(c => !YEAR_CUES.includes(c));\n", ''],
  ['links + Year make layers without a weight', "if (bands && kindOf(b) === 'energy' && on(b, 'layer')) return 'layered';", "if (on(b, 'links') && kindOf(b) === 'energy' && on(b, 'layer')) return 'layered';"],
  ['a recipe cue needs no layers', "if (!pl && !b.layer.length) return {why: 'A cue shows", "if (false) return {why: 'A cue shows"],
  ['what grew does not pulse', 'grew.forEach(k => { const p = svg.querySelector', '[].forEach(k => { const p = svg.querySelector'],
  ['every mover makes a sound', 'big = moved.slice(0, 4)', 'big = moved.slice(0, 40)'],
  ['a step makes no morph sound', "if (F && F.play) F.play('morph', {el: wrap});", ''],
  ['focus is lost on every redraw', 'if (had){ const t = onCard ?', 'if (false){ const t = onCard ?'],
  ['arrow keys do nothing', "if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){", 'if (false){'],
  ['a deck card does not bring its year forward', "else if (c.dataset.year){ K.stop(); K.select(+c.dataset.year, 'click'); }", ''],
  ['an energy recipe goes to the care board', "if (!(recipe && recipe.nodes && (recipe.nodes.by === 'energy' || recipe.nodes.by === 'sectors' && SECT || recipe.nodes.by === 'plant' && LP && PLANT))) return baseApply.apply(this, [recipe]);", 'return baseApply.apply(this, [recipe]);'],
  ['a refused recipe is applied anyway', "const r = L.fromRecipe(recipe); if (!r.board) return r;", "const r = L.fromRecipe(recipe); if (!r.board) r.board = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: [], cues: ['c_trend']};"],
  ['labels wait for the glide to end', "    labelsTo(y);\n", ''],
  ['the line over the chart compares with the front year itself', 'const r = refYear(M, y), i = M.years.indexOf(y)', 'const r = y, i = M.years.indexOf(y)'],
  ['the header keeps saying Invented data on the real board', "set(e.isIntersecting && e.intersectionRatio > .25 && state.tab === 'flows')", 'set(false)'],
  ['the AI box sends energy asks to the care board', "    if (has(q, FLOW_ENERGY) && !has(q, FLOW_SKIP)) return energyPlan(ask, q);\n", ''],
  ['the announcement names no change', "say(`${y} in front. Biggest change from ${from}: ${top} quads.`);", 'say(`${y} in front.`);'],
  ['the board opens on Table 1.3 again', "const FULL = {nodes: [SECT ? 'n_sectors' : 'n_energy'],", "const FULL = {nodes: ['n_energy'],"],
  ['the sector nodes draw the Table 1.3 rows', "const dataOf = b => L.sourceOf(b) === 'sectors' && SECT ? SECT : DATA;", 'const dataOf = b => DATA;'],
  ['the AI box always draws energy by source', "|| root.FLOW_SECTORS === undefined;", '|| true;'],
];
const {why, tally} = require('../mut_verdict.js');   // caught only on a failing check: non-zero exit AND a FAIL line
const T = tally(), missed = [];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'layersmut-'));
for (const [name, from, to] of M){
  const k = page.split(from).length - 1, inL = lj.includes(from);
  if (k !== 1){ console.log(`SKIP ${name}: the snippet occurs ${k} times in the page`); missed.push(name + ' (snippet)'); continue; }
  const f = path.join(tmp, 'studio.html'), lf = path.join(tmp, 'layers.js');
  fs.writeFileSync(f, page.replace(from, to)); fs.writeFileSync(lf, inL ? lj.replace(from, to) : lj);
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_layers.js'), f, lf], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(`${v === 'caught' ? 'caught' : v === 'survived' ? 'MISSED' : 'NOT CAUGHT (' + v + ')'}  ${name}  (${why(r)})`);
}
fs.rmSync(tmp, {recursive: true, force: true});
console.log(T.line('mutations', M.length) + (missed.length ? `; skipped: ${missed.join('; ')}` : ''));
process.exit(T.ok(M.length) && !missed.length ? 0 : 1);
