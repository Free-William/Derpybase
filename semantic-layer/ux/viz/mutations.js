// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the chart engine: each mutation breaks one rule in viz.js on purpose, and test_viz.js must fail
// on it. A mutation that survives means a rule has no witness. Run: node mutations.js   (exits non-zero if any survive
// or a mutation no longer applies).
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const SRC = fs.readFileSync(path.join(__dirname, 'viz.js'), 'utf8');
const M = [
  ['no-result drawn as zero', "c.st[m] = c.v[m] == null ? 'none'", "c.st[m] = c.v[m] == null ? 'zero'"],
  ['hollow marker becomes a bar', "if (!hasVal(st)) { g += noneMark(i, s, j, c, m, xk); return; }", "if (!hasVal(st)) { c.v[m] = 0; }"],
  ['line skips the no-result marker', "if (p.v == null) { if (!mini) g += `<circle", "if (p.v == null) { if (false) g += `<circle"],
  ['negatives clamp to zero', "if (stacked) { if (v >= 0) { y0 = y(pos); pos += v; y1 = y(pos); } else { y0 = y(neg); neg += v; y1 = y(neg); } }", "if (stacked) { y0 = y(pos); pos += Math.max(0, v); y1 = y(pos); }"],
  ['no hatched cap for partial', "if (st === 'partial') { const capY", "if (false) { const capY"],
  ['confirmed zero not drawn', "if (v === 0) { g += `<rect x=\"${r1(x)}\" y=\"${r1(baseY - 1)}\"", "if (v === 0) { return; g += `<rect x=\"${r1(x)}\" y=\"${r1(baseY - 1)}\""],
  ['ratios stack', "const additive = (F, m) => { const f = fld(F, m); return f.additive !== false && !f.ratio; };", "const additive = (F, m) => true;"],
  ['area allows negatives', "if (negIn(F, R.y)) return 'has negative values; stacked areas would hide them. Use a line';", ""],
  ['treemap allows negatives', "if (negIn(F, R.y)) return 'has negative values, and an area can\\'t be negative. Use bars, which draw them below the axis';", ""],
  ['running total allows balances', "if (op === 'running' && f.semiAdditive) return", "if (false) return"],
  ['pop needs no order', "if ((op === 'running' || op === 'pop' || op === 'pop_pct') && !(along && (isTime(F, along) || fld(F, along).order)))", "if (false)"],
  ['unknown shapes drawn', "if (!mark) return {refused: `Unknown view", "if (!mark) return {html: '', refused: null && `Unknown view"],
  ['running total forgets held', "if (x.bst[m] === 'partial') carry = true;", ""],
  ['running total drops carried months', "else if (started) { x.v[m] = run; x.st[m] = 'ok';", "else if (false) { x.v[m] = run; x.st[m] = 'ok';"],
  ['pop ignores incomplete months', "const imm = !mature(F, along, xv) || !mature(F, along, pv.kv[along]);", "const imm = false;"],
  ['pop compares against no-result', "if (!pv || !hasVal(pv.bst[m]) || !hasVal(x.bst[m]))", "if (!pv)"],
  ['share of partial not flagged', "else if (anyPartial[key] && x.st[m] !== 'partial') { x.st[m] = 'partial';", "else if (false) { x.st[m] = 'partial';"],
  ['top N drops ties', "keep = new Set(ranked.filter(([, v], i) => i < n || v === cut)", "keep = new Set(ranked.filter(([, v], i) => i < n)"],
  ['ratios summed into Other', "if (additive(F, m)) F.cells.filter(c => !keep.has", "if (true) F.cells.filter(c => !keep.has"],
  ['multi-valued not marked', "dims.forEach(d => { if (multi[d]) fields[d].multivalued = true; });", ""],
  ['missing attribute dropped', "const vs = a[d] && a[d].length ? [...new Set(a[d])] : ['(not recorded)'];", "const vs = a[d] && a[d].length ? [...new Set(a[d])] : [];"],
  ['averages include incomplete periods', "(!xd || mature(F, xd, c.kv[xd]))).map(c => c.v[m]).sort", "true).map(c => c.v[m]).sort"],
  ['marks lose their label', "role=\"graphics-symbol\" aria-label=\"${esc(mk.aria || mk.lines.join(', '))}\"", "role=\"graphics-symbol\""],
  ['summary forgets holds', "if (st.partial) s += ` ${st.partial} partial because chains are held.`;", ""],
  ['CSV writes no-result as 0', "hasVal(c.st[m]) ? +(+c.v[m]).toFixed(6) : ''", "+(+(c.v[m] || 0)).toFixed(6)"],
  ['CSV drops held count', "c.st[m], c.held[m] || 0,", "c.st[m], 0,"],
  ['GEXF drops state', "<attvalue for=\"n2\" value=\"${x(n.state || 'ok')}\"/>", "<attvalue for=\"n2\" value=\"ok\"/>"],
  ['GEXF does not escape', "const x = s => esc(s);\n    return `<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gexf", "const x = s => s;\n    return `<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gexf"],
  ['squarify loses area', "if (w >= h) { const cw = s / h;", "if (w >= h) { const cw = s / h * .9;"],
  ['KPI compares the filling period', "const done = xs.filter(v => mature(F, td, v))", "const done = xs.filter(v => true)"],
  ['several measures: only the first drawn', "mv = multiM ? R.y : [R.y[0]];", "mv = [R.y[0]];"],
];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'viz-mut-'));
let caught = 0; const survived = [], stale = [];
M.forEach(([name, from, to], i) => {
  if (!SRC.includes(from)) { stale.push(name); return; }
  const f = path.join(tmp, `viz-${i}.js`); fs.writeFileSync(f, SRC.replace(from, to));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_viz.js')], {env: Object.assign({}, process.env, {VIZ_JS: f}), encoding: 'utf8'});
  if (r.status !== 0) caught++; else survived.push(name);
});
fs.rmSync(tmp, {recursive: true, force: true});
console.log(`${caught}/${M.length} mutations caught` + (survived.length ? `; survived: ${survived.join('; ')}` : '') + (stale.length ? `; no longer apply: ${stale.join('; ')}` : ''));
process.exit(survived.length || stale.length ? 1 : 0);
