// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Break one rule of the Flows tab at a time, in a copy of the built studio.html, and check that test_flow.js fails
// (or, for a rule in core.js, that test_core.js fails on the same change).
// A mutation that passes the tests is a check that can't fail, so it counts against the suite.
// Run: node mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8'), core = fs.readFileSync(path.join(__dirname, 'core.js'), 'utf8');
const M = [
  ["a visit's paid goes to its first claim's payer", "for (const [p, paid] of Object.entries(v.pp)){", "for (const [p, paid] of [[v.payer, v.paid]]){"],
  ['each card has its own bar scale', "h = c && c.paid > 0 ? Math.max(3, ih * c.paid / max) : 0", "h = c && c.paid > 0 ? Math.max(3, ih * c.paid / Math.max(...PAYERS.map(q => b[q] ? b[q].paid : 1))) : 0"],
  ['bars are not scaled at all', "const max = glyphMax(ctx);\n  return L.nodes", "const max = 1;\n  return L.nodes"],
  ['a chart is allowed inside a Sankey node', "if (id === 'g_payer' && (m0 === 'sankey' || m0 === 'alluvial')) return {ok: false", "if (false) return {ok: false"],
  ['a snap that leaves a hybrid without its host keeps it', "if (ev.type === 'snap' || ev.type === 'fix'){ const was", "if (false){ const was"],
  ['the strip drops members with one visit', "return `<g class=\"fl-srow${cls}\"", "if (vs.length < 2) return ''; return `<g class=\"fl-srow${cls}\""],
  ['a strip row is not a member pick', "strip.addEventListener('click', e => { const r = e.target.closest('[data-cfd]'); if (r) FL.pick(", "strip.addEventListener('click', e => { const r = null; if (r) FL.pick("],
  ['the strip ignores node picks', "else if (/^care_/.test(F.attr)) vals.forEach(v => E.memberSet(F.attr, v, ctx).forEach(k => out.add(k)));", "else if (/^care_/.test(F.attr)) return null;"],
  ['the strip date line stands still', "el.querySelector('.fl-asof').textContent = lab; stripCursor();", "el.querySelector('.fl-asof').textContent = lab;"],
  ['void claims become visits', "if (r.status === 'void'){ out.dropped.void++; continue; }", 'if (false){}'],
  ['every claim is its own visit', 'if (last && last.node === c.n)', 'if (false && last && last.node === c.n)'],
  ['a hidden node joins the visits either side of it', "if (c.n === null){ cut = vs.length > 0; continue; }", 'if (c.n === null){ continue; }'],
  ['same-day claims ordered by claim number', 'a.rank - b.rank || String(a.r.chain)', 'String(a.r.chain)'],
  ['a pinned flow follows the page cutoff', "if (o.cutoff && M.cutoffs[o.cutoff]) state.cutoff = o.cutoff;", ''],
  ['an alluvial pick means anyone who ever visited', "if (a === 'care_node') return P.k == null ? C.membersAt(V, P.a) : C.membersAtStep(V, P.a, P.k);", "if (a === 'care_node') return C.membersAt(V, P.a);"],
  ['undo keeps a pick on a node that is gone', "if (state.dashFocus && /^(care_)/.test(state.dashFocus.attr)) pruneFocus(); draw(true);", 'draw(true);'],
  ['old shapes are left behind on fast switches', "(this.pending || []).forEach(k => {", "[].forEach(k => {"],
  ['paused dots keep redrawing', "if (!FL.playing && moved < .05 && !snap && VIEW.settle++ > 30){ VIEW.loop = 0; return; }", ''],
  ['members weight counts visits', "  return new Set(list.map(v => v.member)).size;\n}\nfunction graph", '  return list.length;\n}\nfunction graph'],
  ['links alone draw a Sankey', "if (F.links && F.weight) return 'sankey';", "if (F.links) return 'sankey';"],
  ['a picked mark elsewhere does not filter the flow', "if (window.DASH) DASH.cf = P.cf && P.cf.kind === 'rows' ? P.cf : null;", ''],
  ['a member set from the dashboard does not filter the flow', "if (P.cf && P.cf.kind === 'members'){ keep = new Set();", "if (false){ keep = new Set();"],
  ['a node in a pinned flow is not a member set', "const f = memberFocus(attr, next, t.id); DASH.focusMembers(", "const f = memberFocus(attr, next, t.id); (() => {})("],
  ['flow picks are not key-set terms', "return ['care_node', 'care_path', 'flow_member'].includes(c.attr) ? FL.memberSet(c.attr, c.value) : baseAtom.apply(this, arguments);", 'return baseAtom.apply(this, arguments);'],
  ['a band pick ignores where the move came from', 'if (!vs[i].cut && vs[i - 1].node === a && vs[i].node === b){ s.add(m); break; }', 'if (vs[i].node === b){ s.add(m); break; }'],
  ['returns cross the chart instead of a "back to" copy', 'const isBack = l => colOf[l.b] <= colOf[l.a], back = links.filter(isBack);', 'const isBack = l => false, back = links.filter(isBack);'],
  ['dropping a node on another does not merge', 'if (D.over){ const into', 'if (false){ const into'],
  ['hidden nodes keep their claims', 'if (n.hidden){ out.dropped.hidden++;', 'if (false){ out.dropped.hidden++;'],
  ['Ctrl-click replaces instead of adding', 'let next = add ? (cur.includes(value)', 'let next = false ? (cur.includes(value)'],
  ['Esc does nothing', 'if (FL.clear()) e.stopPropagation();', ''],
  ['slicers do not reach the flow', "rows = all.filter(r => P.filters.every(f => FILT[f].test('claim_event', r)));", 'rows = all.slice();'],
  ['the source flow does not highlight its pick', 'const F = E.focus(); if (!F || !ctx.src) return null;', 'const F = E.focus(); if (true) return null;'],
  ['visit order without links is allowed', "if (id === 'o_visit' && !(st.links || []).length) return {ok: false", 'if (false) return {ok: false'],
  ['taking links out leaves visit order on', 'if (!(st.links || []).length) st.order = [];', ''],
  ['dots sit at the first claim, not the latest', 'let i = 0; while (i + 1 < vs.length && t(vs[i + 1].start) <= T) i++;', 'let i = 0;'],
  ['band widths are not proportional', 'w = Math.max(.8, l.w * k), sy = A.y + outOff[l.key]', 'w = Math.max(.8, Math.sqrt(l.w) * k), sy = A.y + outOff[l.key]'],
  ['Edit on a pinned flow opens Build', "if (!t || t.special !== 'flow') return;", 'return;'],
  ['arrow keys do not move a node', "if (t.dataset.node && /^Arrow/.test(e.key) && draggable()){", 'if (false){'],
  ['members who moved keeps everyone', 'if (movers){ for (const [mm, vs]', 'if (false){ for (const [mm, vs]'],
  ['a slicer the claims lack is applied anyway', "if (r.ok){ out.filters.push(fid(s.dim));", "if (true){ out.filters.push(fid(s.dim));"],
  // Journeys
  ['a colour the data source lacks is accepted on the board', "if ((rail === 'colour' || rail === 'sizeby') && !S[rail === 'colour' ? 'colour' : 'size'].includes(word)){", 'if (false){'],
  ['links are accepted on a journeys board', "if (jOn && PLAIN.includes(rail)) return {ok: false", 'if (false) return {ok: false'],
  ['a colour is accepted with no clock on the board', "if (rail !== 'clock' && !jOn) return {ok: false", 'if (false) return {ok: false'],
  ['swapping the nodes keeps a colour the new source lacks', "if (F.colour && !S.colour.includes(F.colour)){", 'if (false){'],
  ['triage zones without a clock draw a map', "(nodes === 'n_triage' ? 'aligned' : null)", 'null'],
  ['a recipe may colour claims by acuity', "if (!S.colour.includes(color)) return {why:", 'if (false) return {why:'],
  ['a piece change mounts a fresh engine', "if (!VIEW.jv || VIEW.jv.sig !== sig){", 'if (true){'],
  ['KPI tiles stay on when the piece is off (triage)', "  if (!F.kpis) cfg.kpis = () => [];\n  if (!F.finale){ cfg.finale = null; if", "  if (false) cfg.kpis = () => [];\n  if (!F.finale){ cfg.finale = null; if"],
  ['the claims finale stays off when asked for', "if (!F.finale){ cfg.finale = null; }\n  else {", "if (true){ cfg.finale = null; }\n  else {"],
  ['a choice on the engine’s side panel never reaches the board', "setTimeout(() => journeyToBoard(), 0);", "setTimeout(() => {}, 0);"],
  ['journeys ignore reduced motion', "playing: !(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches),", "playing: true,"],
  ['a journey can be pinned', "if (m === 'journeys'){ toast('Journeys play on the Flows tab.", "if (false){ toast('Journeys play on the Flows tab."],
  ['another mode keeps the triage zones', "n = F.nodes && F.nodes !== 'n_triage' ? F.nodes : 'n_setting'", "n = F.nodes || 'n_setting'"],
  ['leaving journeys leaves the engine running', "if (VIEW.jv){ VIEW.jv.ctl.destroy(); VIEW.jv = null; }\n  const w = VIEW.host", "if (false){ VIEW.jv.ctl.destroy(); VIEW.jv = null; }\n  const w = VIEW.host"],
  ['paid so far counts half of each visit', "paid.push([a, cum]); cum += v.paid / 100;", "paid.push([a, cum]); cum += v.paid / 200;"],
  ['a journey’s path skips its first visit', "path.push([v.node, a]); here.push([a, v.node]);", "if (i) path.push([v.node, a]); here.push([a, v.node]);"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally(), missed = [];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'flowmut-'));
for (const [name, from, to] of M){
  const k = src.split(from).length - 1;
  if (k !== 1){ console.log(`SKIP ${name}: the snippet occurs ${k} times`); missed.push(name + ' (snippet)'); continue; }
  const f = path.join(tmp, 'studio.html'); fs.writeFileSync(f, src.replace(from, to));
  let r = spawnSync(process.execPath, [path.join(__dirname, 'test_flow.js'), f], {encoding: 'utf8', timeout: 300000});
  // a rule that lives in core.js is also checked by test_core.js on the store (node, no browser)
  if (verdict(r) !== 'caught' && core.includes(from)){ const cf = path.join(tmp, 'core.js'); fs.writeFileSync(cf, core.replace(from, to)); r = spawnSync(process.execPath, [path.join(__dirname, 'test_core.js')], {encoding: 'utf8', env: Object.assign({}, process.env, {FLOW_CORE: cf})}); }
  const v = T.add(name, r);
  console.log(`${v === 'caught' ? 'caught' : v === 'survived' ? 'MISSED' : 'NOT CAUGHT (' + v + ')'}  ${name}  (${why(r)})`);
}
fs.rmSync(tmp, {recursive: true, force: true});
console.log(T.line('mutations', M.length) + (missed.length ? `; skipped: ${missed.join('; ')}` : ''));
process.exit(T.ok(M.length) && !missed.length ? 0 : 1);
