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
  ['duplicate keys pick a row', "ctx.editKeys.get(c.k) !== editRule.keys", "false"],
  ['span ignores its last measure', "measures.every(m =>", "measures.slice(0, 1).every(m =>"],
  ['one entity hides multiple contributing facts', "c.rowCount += m.attr ? (a[m.attr] || []).length : 1", "c.rowCount += 1"],
  ['no-result drawn as zero', "c.st[m] = c.v[m] == null ? 'none'", "c.st[m] = c.v[m] == null ? 'zero'"],
  ['hollow marker becomes a bar', "if (!hasVal(st)) { g += noneMark(i, s, j, c, m, xk); return; }", "if (!hasVal(st)) { c.v[m] = 0; }"],
  ['line skips the no-result marker', "if (p.v == null) { if (!mini) g += `<circle", "if (p.v == null) { if (false) g += `<circle"],
  ['negatives clamp to zero', "if (stacked) { if (v >= 0) { y0 = y(pos); pos += v; y1 = y(pos); } else { y0 = y(neg); neg += v; y1 = y(neg); }", "if (stacked) { { y0 = y(pos); pos += Math.max(0, v); y1 = y(pos); }"],
  ['no badge for partial', "if (st === 'partial' && !mini) partials.push(", "if (false) partials.push("],
  ['no-result ring back on the zero line', "const noneY = Y1 + (mini ? 0 : 7);", "const noneY = baseY;"],
  ['combo drops series silently', "if (R.color || R.extra.length || R.facet) return `draws one bar", "if (false) return `draws one bar"],
  ['treemap takes a running total', "if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; tiles", "if (false) return `tiles"],
  ['waterfall takes a running total', "if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; a waterfall", "if (false) return `a waterfall"],
  ['running total not marked cumulative', "derived: op, cumulative: true});\n        if (op === 'pop')", "derived: op});\n        if (op === 'pop')"],
  ['percent of total misses nested multi-valued', "const onAxis = [...(Array.isArray(R.x) ? R.x : [R.x]), R.color]", "const onAxis = [Array.isArray(R.x) ? null : R.x, R.color]"],
  ['top N drops periods', "if (isTime(F, d) || fld(F, d).order) return Object.assign({}, F, {topNote", "if (false) return Object.assign({}, F, {topNote"],
  ['ratio summed into a mixed Other', "if (!additive(F, mm)) { o.v[mm] = null; o.st[mm] = 'none';", "if (false) { o.v[mm] = null; o.st[mm] = 'none';"],
  ['Other gets a drill key', "const o = other.get(k) || {k: null,", "const o = other.get(k) || {k: '__other' + k,"],
  ['averages use stack segments', "if (isStacked(F, R, m)) { const xs", "if (false) { const xs"],
  ['click skips cross-filter marks', "if (mk && mk.k != null) h.onDrill(mk.k, mk.m); }", "if (mk && mk.k != null && !e.target.closest('[data-cfd]')) h.onDrill(mk.k, mk.m); }"],
  ['CSV ignores per-cell incomplete', "F.dims.every(d => mature(F, d, c.kv[d])) && !c.inc ? 'yes' : 'no'", "F.dims.every(d => mature(F, d, c.kv[d])) ? 'yes' : 'no'"],
  ['table ignores per-cell incomplete', "ds.some(d => !mature(F, d, c.kv[d])) || c.inc ?", "ds.some(d => !mature(F, d, c.kv[d])) ?"],
  ['CSV writes storage units (cents)', "const x = +v * (e.mul || 1) / (e.div || 1);", "const x = +v * (e.mul || 1);"],
  ['CSV writes member codes, not names', "return meta.lab ? meta.lab(d, v) : f.label ? f.label(v) : v; };", "return v; };"],
  ['crosstab speaks raw cents for a ratio total', "lines.push(`= ${partTxt(F, m, 0, g.parts[0])} ÷ ${partTxt(F, m, 1, g.parts[1])}:", "lines.push(`= ${g.parts[0]} ÷ ${g.parts[1]}:"],
  ['percent of total keeps the money unit', "unit: '%', exp: {mul: 100, dp: 2, unit: 'percent'}, derived: op});", "unit: '%', derived: op});"],
  ['a shared denominator is summed once per cell', "if (p[1] != null && !(p[4] != null && denSeen.has(p[4]))) {", "if (p[1] != null) {"],
  ['CSV runs formulas', "if (/^[=+\\-@\\t\\r]/.test(s)", "if (false"],
  ['waterfall total hides held steps', ".concat(heldSteps.length ? [`⏸ partial:", ".concat(false ? [`⏸ partial:"],
  ['year to date never restarts', "xs.slice(0, i + 1).filter(v => yearOf(v) === yearOf(xv))", "xs.slice(0, i + 1)"],
  ['window counts no-result as zero', "vals = cs.filter(c => hasVal(c.bst[m]));\n            if (!vals.length)", "vals = cs;\n            if (false)"],
  ['window forgets held', "x.st[m] = held ? 'partial' : x.v[m] === 0 ? 'zero' : 'ok';", "x.st[m] = x.v[m] === 0 ? 'zero' : 'ok';"],
  ['rolling ignores short windows', "if (op !== 'ytd' && i < N - 1) {", "if (false) {"],
  ['same period last year ignores incomplete', "if (imm) { x.st[m] = 'immature'; x.note = 'compares an incomplete period (R-LAG-90)'; }", "if (false) {}"],
  ['ghost keeps members top N dropped', "if (ctx.ghost && F.topKeep) {", "if (false) {"],
  ['native mode allows anything', "DV.allowed = (kind, id, target) => !target || target === 'advanced' || DV.native(kind, id, target).level === 'native';", "DV.allowed = () => true;"],
  ['options ignore the target', "if (!why && !DV.allowed('view', m.id, o.target)) why", "if (false) why"],
  ['native mode keeps the ghost', "if (ctx.ghost && !DV.allowed('feature', 'ghost', tg)) ctx.ghost = null;", ""],
  ['fromRows reads blank as zero', "v[m] = x == null || x === '' || Number.isNaN(+x) ? null : +x;", "v[m] = +x || 0;"],
  ['line over categories', "if (!isTime(F, R.x) && !fld(F, R.x).order) return `${nameOf(F, R.x)} has no order", "if (false) return `${nameOf(F, R.x)} has no order"],
  ['windows sum ratios', "if (['ytd', 'rolling3', 'rolling12'].includes(op) && (!additive(F, m) || f.semiAdditive)) return", "if (false) return"],
  ['confirmed zero not drawn', "if (v === 0) { g += `<rect x=\"${r1(x)}\" y=\"${r1(baseY - 1)}\"", "if (v === 0) { return; g += `<rect x=\"${r1(x)}\" y=\"${r1(baseY - 1)}\""],
  ['ratios stack', "const additive = (F, m) => { const f = fld(F, m); return f.additive !== false && !f.ratio; };", "const additive = (F, m) => true;"],
  ['area allows negatives', "if (negIn(F, R.y)) return 'has negative values; stacked areas would hide them. Use a line';", ""],
  ['treemap allows negatives', "if (negIn(F, R.y)) return 'has negative values, and an area can\\'t be negative. Use bars, which draw them below the axis';", ""],
  ['running total allows balances', "if (op === 'running' && f.semiAdditive) return", "if (false) return"],
  ['pop needs no order', "if (['running', 'pop', 'pop_pct', 'ytd', 'rolling3', 'rolling12', 'sply'].includes(op) && !(along && (isTime(F, along) || fld(F, along).order)))", "if (false)"],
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
  ['averages include incomplete periods', "(!xd || mature(F, xd, c.kv[xd])) && !c.inc);", "true);"],
  ['marks lose their label', "role=\"graphics-symbol\" aria-label=\"${esc(mk.aria || mk.lines.join(', '))}\"", "role=\"graphics-symbol\""],
  ['summary forgets holds', "if (st.partial) s += ` ${st.partial} partial because chains are held.`;", ""],
  ['CSV writes no-result as 0', "hasVal(c.st[m]) ? expV(fld(F, m).exp, c.v[m]) : ''", "expV(fld(F, m).exp, c.v[m] || 0)"],
  ['CSV drops held count', "c.st[m], c.held[m] || 0,", "c.st[m], 0,"],
  ['GEXF drops state', "<attvalue for=\"n2\" value=\"${x(n.state || 'ok')}\"/>", "<attvalue for=\"n2\" value=\"ok\"/>"],
  ['GEXF does not escape', "const x = s => esc(s);\n    return `<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gexf", "const x = s => s;\n    return `<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gexf"],
  ['squarify loses area', "if (w >= h) { const cw = s / h;", "if (w >= h) { const cw = s / h * .9;"],
  ['KPI compares the filling period', "const done = xs.filter(v => mature(F, td, v))", "const done = xs.filter(v => true)"],
  ['several measures: only the first drawn', "mv = multiM ? R.y : [R.y[0]];", "mv = [R.y[0]];"],
  // crosstab and map (each rule has its witness in test_viz.js sections 17 and 18)
  ['ratio total summed', "return Object.assign(out, {v: k * A / B, parts: [A, B]", "return Object.assign(out, {v: src.filter(c => hasVal(c.st[m])).reduce((a, c) => a + c.v[m], 0), parts: [A, B]"],
  ['ratio total averaged', "return Object.assign(out, {v: k * A / B, parts: [A, B]", "return Object.assign(out, {v: src.filter(c => hasVal(c.st[m])).reduce((a, c, i, l) => a + c.v[m] / l.length, 0), parts: [A, B]"],
  ['ratio total skips a cell without parts', "if (!p) { if (hasVal(c.st[m])) return no(", "if (!p) { if (false) return no("],
  ['crosstab absent cell is zero', "{v: null, st: 'none', held: 0, inc: false, absent: true}", "{v: 0, st: 'zero', held: 0, inc: false, absent: true}"],
  ['crosstab no-result written as 0', "st === 'none' ? '<span class=\"dv-xn\">no result</span>'", "st === 'none' ? '0'"],
  ['crosstab total forgets held', "return Object.assign(out, {v, st: partial ? 'partial' : v === 0 ? 'zero' : 'ok'});", "return Object.assign(out, {v, st: v === 0 ? 'zero' : 'ok'});"],
  ['crosstab partial loses its badge', "${st === 'partial' ? BADGE_IN : ''}", ""],
  ['multi-valued totals allowed', "if (mv) return no(", "if (false) return no("],
  ['crosstab sort ignores direction', "const sg = sort.dir === 'asc' ? 1 : -1;", "const sg = 1;"],
  ['small cells shown', "if ((valued(c) || pop(c) > 0) && pop(c) < k) prim.add(i);", "if (false) prim.add(i);"],
  ['suppressed cell keeps its parts', "{v: {}, st: {}, held: {}, parts: {}, n: {}, pop: null,", "{v: {}, st: {}, held: {}, n: {}, pop: null,"],
  ['suppressed cell drillable', "sup: kind, supK: k, k: null}", "sup: kind, supK: k}"],
  ['no complementary suppression', "while ((prim.size + comp.size < 2 || sum() < k) && cand.length) comp.add(cand.shift());", ""],
  ['totals leak suppressed cells', "if (sup.length && !(F.suppression && F.suppression.protected)) return no(", "if (false) return no("],
  ['suppressed tile looks like a value', "else if (st === 'suppressed') { fill = '#eceae4';", "else if (st === 'suppressed') { fill = seqP(0);"],
  ['map takes any dimension', "if (!geoIn(F).length) return", "if (false) return"],
  ['map drills a restricted area', "k: c && !restricted ? c.k : null, m, cls: 'dv-tile'", "k: c ? c.k : null, m, cls: 'dv-tile'"],
  ['map suppresses without member counts', "c.pop == null)) return `${nameOf(F, d)} is restricted, and this source", "false)) return `${nameOf(F, d)} is restricted, and this source"],
  ['restricted read by any view', "if (rdims.length && S.mark !== 'crosstab' && S.mark !== 'map') return", "if (false) return"],
  // incomplete periods and partial points (each has a check in test_viz.js section 21)
  ['incomplete band not hatched', "if (incIdx.length) {", "if (false) {"],
  ['bar: no hatch on incomplete or immature', "if (inc || st === 'immature') g += `<rect", "if (false) g += `<rect"],
  ['line: not dashed through incomplete', "const inc = !mature(F, xd, JSON.parse(b.xk)[xs.length - 1]) || b.st === 'immature' || (b.c && b.c.inc);", "const inc = false;"],
  ['rolling window over an incomplete period not flagged', "else if (inc) { x.st[m] = 'immature'; x.note = 'the window includes an incomplete period'; }", "else if (false) {}"],
  ['scatter tooltip drops partial', ".concat(partial ? ['⏸ partial: held chains not counted'] : [])", ""],
  // the native-support table is pinned level by level
  ['NATIVE: hierarchy blocks claimed native', "tree: N('drawn', 'drawn'", "tree: N('native', 'native'"],
  ['NATIVE: result states claimed native', "states: N('drawn', 'drawn'", "states: N('native', 'native'"],
  ['the map prints its total over hidden areas again (complementary rule)', "if (rdims.length) F = DV.suppress(F, {complementary: false});", "if (rdims.length) F = DV.suppress(F, {complementary: S.mark === 'map'});"],
  ['CSV says every period is complete', "return (F.periodOf && F.periodOf(c, own)) || own; };", "return 'yes'; };"],
  // workouts fixes (section 17)
  ['waffle accepts ratios', "if (!additive(F, R.y[0])) return why.ratioStack(F, R.y[0]);\n    if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; waffle", "if (false) return why.ratioStack(F, R.y[0]);\n    if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; waffle"],
  ['waffle accepts negatives', "if (negIn(F, R.y)) return 'has negative values, and a part-to-whole waffle cannot draw negative proportions. Use bars instead';", ""],
  ['geo_layers skips buffer filter', "if (dist <= radius + 1e-9) inBuf.push(rec); else outBuf.push(rec);", "inBuf.push(rec);"],
  ['geo_layers allows negative radius', "if (g.radius != null && (!isFinite(+g.radius) || +g.radius < 0)) return", "if (false) return"],
  ['marimekko allows negative values', "if (negIn(F, wm === m ? [m] : [m, wm])) return 'has negative values, and variable-width areas cannot be negative. Use bars instead';", ""],
];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'viz-mut-'));
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally(), stale = [];
M.forEach(([name, from, to], i) => {
  if (!SRC.includes(from)) { stale.push(name); return; }
  const f = path.join(tmp, `viz-${i}.js`); fs.writeFileSync(f, SRC.replace(from, to));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_viz.js')], {env: Object.assign({}, process.env, {VIZ_JS: f}), encoding: 'utf8'});
  const v = T.add(name, r); if (v !== 'caught') console.log(v.toUpperCase().padEnd(8), name, why(r));
});
fs.rmSync(tmp, {recursive: true, force: true});
console.log(T.line('mutations', M.length) + (stale.length ? `; no longer apply: ${stale.join('; ')}` : ''));
process.exit(T.ok(M.length) && !stale.length ? 0 : 1);
