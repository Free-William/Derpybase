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
  ['cross-filter leaves the source tile undimmed', "x.classList.toggle('dsl-dim', !s);", ''],
  ['the source tile filters itself', 'if (F.src != null && spec.id === F.src) out.src = true;', 'if (false) out.src = true;'],
  ['Ctrl-click replaces instead of adding', 'if (add && F && F.attr === attr) next =', 'if (false) next ='],
  ['two picked values intersect instead of widening with OR', 'C.values.forEach(v => atomSet({attr: C.attr, value: v}).forEach(k => U.add(k)));', 'C.values.slice(0, 1).forEach(v => atomSet({attr: C.attr, value: v}).forEach(k => U.add(k)));'],
  ['Esc does not clear the cross-filter', 'if (DS.clear()) e.preventDefault();', 'if (false) e.preventDefault();'],
  ['a tile left with no rows draws its empty shape', 'if (Q && !Q.rows.length && (P.on.length || P.cf)){', 'if (false){'],
  ['the month range drops its first month', "String(v) >= s.lo && String(v) <= s.hi", "String(v) > s.lo && String(v) <= s.hi"],
  ['the live region stays silent', 'setTimeout(() => { l.textContent = t; }, 30);', 'setTimeout(() => {}, 30);'],
  ['donut slices carry the wrong member (render order ignored)', ".map((r, i) => ({k: r.kv[0], v: Math.max(0, r.v), i})).sort((a, b) => b.v - a.v); let j = 0;", ".map((r, i) => ({k: r.kv[0], v: Math.max(0, r.v), i})); let j = 0;"],
  ['Space in the value list does nothing', "(t === L && (e.key === ' ' || e.key === 'Enter'))", "(t === L && e.key === 'Enter')"],
  ['the receipt doesn\'t name the dashboard filters', "return rows.length ? h.replace('</dl>',", "return false ? h.replace('</dl>',"],
  ['a slicer leaks into the Build tab', 'try { return fn(); } finally { Object.assign(state, save); state.preview = pv; [DS.cf, DS.now] = prev; }', 'try { return fn(); } finally { Object.assign(state, save); state.preview = pv; [DS.cf, DS.now] = prev; state.filters = [...state.filters, ...P.filters]; }'],
  ['a table cell click bypasses the shared cross-filter (old single-value handler)', "e.stopImmediatePropagation(); e.preventDefault();\n  DS.pick(", "if (m.matches('td')) return; e.stopImmediatePropagation(); e.preventDefault();\n  DS.pick("],
  ['Enter on a focused cell does nothing', "if (!m || !cfAble(m.dataset.cfd)) return;\n    e.preventDefault(); e.stopPropagation();", "return;\n    e.preventDefault(); e.stopPropagation();"],
  ['the icicle\'s children aren\'t lit with their parent', 'if (hit) return vals.includes(String(hit[1])); }', '}'],
  // a tile is either fully filtered or untouched (review findings 3, 4 and 7)
  ['a Plan slicer leaves the unfiltered held count and partial flags beside filtered claims', 'if (P && P.held.length){ Q.heldWithheld =', 'if (false){ Q.heldWithheld ='],
  ['the held-count badge is missing under a slicer held chains don\'t carry', 'if (P.held.length) b.push(`<span class="dsl-badge part"', 'if (false) b.push(`<span class="dsl-badge part"'],
  ['the cross-filter is applied to part of a tile that reads intake rows', 'if (!out.cfMiss.length) out.cf = {attr: F.attr, values};', 'out.cf = {attr: F.attr, values};'],
  ['a tile with no measure gets "don\'t carry it" with an empty list', "const notWhy = x => x.none ? 'it has no measure to filter' :", "const notWhy = x => false ? '' :"],
  ['slicer activity reads the Build tab\'s cutoff, not the tile\'s', 'if (!DS.active(s, cut)) continue;', 'if (!DS.active(s, state.cutoff)) continue;'],
];
let caught = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dashmut-'));
for (const [name, a, b] of M) {
  const at = src.indexOf(a);
  if (at < 0 || src.indexOf(a, at + 1) >= 0) { console.log(at < 0 ? 'MISSING anchor for mutation:' : 'AMBIGUOUS anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_dash.js'), f], {encoding: 'utf8', timeout: 300000});
  const ok = r.status !== 0; caught += ok;
  console.log(ok ? 'caught  ' : 'SURVIVED', name, ok ? (r.stdout.split('\n').find(l => /^FAIL|^ERROR/.test(l)) || '').slice(0, 110) : r.stdout.slice(-300));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(`${caught}/${M.length} dashboard mutations caught`);
if (caught !== M.length) process.exitCode = 1;
