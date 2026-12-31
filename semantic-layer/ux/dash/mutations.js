// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one dashboard rule at a time in a copy of the built page and runs test_dash.js on it. Every mutation must be
// caught (the test must fail); a mutation that survives means the tests don't guard that rule.
// Run: node mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['a slicer is silently ignored by table tiles (no badge)', "if (r.ok){ out.filters.push(fid(s.dim));", "if (r.ok){ if (spec.viz !== 'table') out.filters.push(fid(s.dim));"],
  ['a slicer is applied to a tile it only half reaches', 'return {ok: facts.length > 0 && !miss.length, miss,', 'return {ok: facts.length > 0 && miss.length < facts.length, miss,'],
  ['a tile that can\'t use the slicer shows no badge', 'P.notOn.forEach(x => b.push(', '[].forEach(x => b.push('],
  ['cross-filter leaves the source tile undimmed', "if (s === null) return; x.classList.toggle('dsl-sel', s); x.classList.toggle('dsl-dim', !s);", "if (s === null) return; x.classList.toggle('dsl-sel', s);"],
  ['the source tile filters itself', "if (f && f.kind === 'rows'){\n    if (f.src != null && spec.id === f.src) out.src = true;", "if (f && f.kind === 'rows'){\n    if (false) out.src = true;"],
  ['Ctrl-click replaces instead of adding', 'if (add && mine) next =', 'if (false) next ='],
  ['two picked marks intersect instead of widening with OR', 'return !C || C.picks.some(p =>', 'return !C || C.picks.every(p =>'],
  ['Esc does not clear the cross-filter', 'if (DS.clear()){', 'if (false){'],
  ['Esc clears but drops the keyboard to the page', '      back && back.focus();\n    }\n    return;', '    }\n    return;'],
  ['a tile left with no rows draws its empty shape', 'if (Q && !Q.rows.length && (P.on.length || P.cf)){', 'if (false){'],
  ['the month range drops its first month', "String(v) >= s.lo && String(v) <= s.hi", "String(v) > s.lo && String(v) <= s.hi"],
  ['the live region stays silent', 'setTimeout(() => { l.textContent = t; }, 30); DS.said = t;', 'setTimeout(() => {}, 30); DS.said = t;'],   // DS.said keeps the anchor on the dashboard's own say() (the watch panel has the same line)
  ['donut slices carry the wrong member (render order ignored)', ".map((r, i) => ({k: r.kv[0], v: Math.max(0, r.v), i})).sort((a, b) => b.v - a.v); let j = 0;", ".map((r, i) => ({k: r.kv[0], v: Math.max(0, r.v), i})); let j = 0;"],
  ['Space in the value list does nothing', "(t === L && (e.key === ' ' || e.key === 'Enter'))", "(t === L && e.key === 'Enter')"],
  ['the receipt doesn\'t name the dashboard filters', "return rows.length ? h.replace('</dl>',", "return false ? h.replace('</dl>',"],
  ['a slicer leaks into the Build tab', 'try { return fn(); } finally { Object.assign(state, save); state.preview = pv; [DS.cf, DS.now, DS.ks] = prev; }', 'try { return fn(); } finally { Object.assign(state, save); state.preview = pv; [DS.cf, DS.now, DS.ks] = prev; state.filters = [...state.filters, ...P.filters]; }'],
  ['a table cell click bypasses the shared cross-filter (old single-value handler)', "e.stopImmediatePropagation(); e.preventDefault();\n  DS.pick(", "if (m.matches('td')) return; e.stopImmediatePropagation(); e.preventDefault();\n  DS.pick("],
  ['Enter on a focused cell does nothing', "if (!m || !cfAble(m.dataset.cfd)) return;\n    e.preventDefault(); e.stopPropagation();", "return;\n    e.preventDefault(); e.stopPropagation();"],
  ['the icicle\'s children aren\'t lit with their parent', 'if (sh.every(d => String(kv[d]) === p[d])) return true;', 'if (sh.every(d => String(kv[d]) === p[d]) && Object.keys(kv).length === sh.length) return true;'],
  // a tile is either fully filtered or untouched (review findings 3, 4 and 7)
  ['a Plan slicer leaves the unfiltered held count and partial flags beside filtered claims', 'if (P && P.held.length){ Q.heldWithheld =', 'if (false){ Q.heldWithheld ='],
  ['the held-count badge is missing under a slicer held chains don\'t carry', "if (P.held.length) b.push(badge('part',", "if (false) b.push(badge('part',"],
  // the click is a temporary slicer on all of the mark's dimensions, with the slicer reach rule
  ['the cross-filter is applied to a tile its dimensions only half reach', 'if (bad.length) out.cfNot =', 'if (false) out.cfNot ='],
  ['a click filters by the colour dimension only (the month of a bar ignored)', 'return [p, o[p], o]; };', 'return [p, o[p], {[p]: o[p]}]; };'],
  ['the dimensions of one mark widen with OR instead of AND', 'C.picks.some(p => Object.keys(p).every(d =>', 'C.picks.some(p => Object.keys(p).some(d =>'],
  ['the click falls back to the member-level key set (people who ever had the value)', 'every(d => String(DIM[d][fact][1](r)) === p[d])); }};', 'every(d => atomSet({attr: d, value: p[d]}).has(r.member_key))); }};'],
  // a member set from the Flows tab or DASH.focusMembers stays member-level
  ['a member-set focus is applied row by row instead of as a key-set term', 'const b = baseEval.apply(this, arguments), K = DS.ks; if (!K) return b;', 'const b = baseEval.apply(this, arguments), K = null; if (!K) return b;'],
  ['a member set is applied to part of a tile that reads intake rows', 'if (!facts.length || miss.length) out.cfNot =', 'if (!facts.length) out.cfNot ='],
  ['a tile with no measure gets "don\'t carry it" with an empty list', "const notWhy = x => x.none ? 'it has no measure to filter' :", "const notWhy = x => false ? '' :"],
  ['slicer activity reads the Build tab\'s cutoff, not the tile\'s', 'if (!DS.active(s, cut)) continue;', 'if (!DS.active(s, state.cutoff)) continue;'],
  // the calm first screen and the 11px label floor (test_dash.js sections 9 and 10)
  ['the provenance line is always shown', "box-shadow:0 6px 18px rgba(0,0,0,.08);white-space:normal;flex-wrap:wrap;row-gap:2px;line-height:18px;overflow:visible;opacity:0;", "box-shadow:0 6px 18px rgba(0,0,0,.08);white-space:normal;flex-wrap:wrap;row-gap:2px;line-height:18px;overflow:visible;opacity:1;"],
  ['the provenance line drops out of the tab order', ".tile:not(:hover):not(:focus-within)>.meta.dsl-meta{pointer-events:none}", ".tile:not(:hover):not(:focus-within)>.meta.dsl-meta{display:none}"],
  ['the filter badges hide until hover too', ".tile:not(:hover):not(:focus-within) .dsl-badge.part{display:none}", ".tile:not(:hover):not(:focus-within) .dsl-badge{display:none}"],
  ['chart labels shrink with their box', "if (!svg.clientWidth || svg.closest('[hidden]')) return;", "return;"],
  ['donut legend numbers in a fixed grey', '.pie-leg b{flex:none;font-weight:400;color:var(--muted);', '.pie-leg b{flex:none;font-weight:400;color:#555;'],
  ['the ring subtitle in a fixed grey', '.pie-wrap .pie-sub{fill:var(--muted)}', '.pie-wrap .pie-sub{fill:#777}'],
  ['the donut legend capped at 12', '  const leg = items.map((it, j) =>', '  const leg = items.slice(0, 12).map((it, j) =>'],
  ['a donut legend name is dropped', '<li><i style="background:${colorFor(D.dims[0], it.k, j)}"></i><span>', '<li><i style="background:${colorFor(D.dims[0], it.k, j)}"></i><span hidden>'],
  ['every small chart label is hidden', "      if (fits){ kept.push(r); delete t.dataset.fitDrop; }", "      if (false){ kept.push(r); delete t.dataset.fitDrop; }"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dashmut-'));
for (const [name, a, b] of M) {
  const at = src.indexOf(a);
  if (at < 0 || src.indexOf(a, at + 1) >= 0) { console.log(at < 0 ? 'MISSING anchor for mutation:' : 'AMBIGUOUS anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_dash.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('dashboard mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
