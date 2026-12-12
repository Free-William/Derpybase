// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one arrange or mark-keyboard rule at a time in a copy of the built page and runs test_arrange.js on it.
// Every mutation must be caught (the test must fail).
// Run: node mutations_arrange.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['every mark is its own tab stop (no roving)', "m.setAttribute('tabindex', k === a ? '0' : '-1'); m.dataset.dmv = k;", "m.setAttribute('tabindex', '0'); m.dataset.dmv = k;"],
  ['the chart svg stays a second tab stop', `if (s.querySelector('[data-dmv]')) s.setAttribute('tabindex', '-1');`, `if (false) s.setAttribute('tabindex', '-1');`],
  ['arrows move a class, not focus', "m.focus({preventScroll: true}); if (m.scrollIntoView)", "if (m.scrollIntoView)"],
  ['End stops one short of the last mark', "act === 'last' ? n - 1 :", "act === 'last' ? n - 2 :"],
  ['a focused mark shows no tooltip', "try { m.dispatchEvent(new MouseEvent('mousemove',", "try { if (0) m.dispatchEvent(new MouseEvent('mousemove',"],
  ['focus comes back to the first bar of the same payer, not the picked one', "(cfk && !isTd && el.querySelector(`[data-cfk=\"${CSS.escape(cfk)}\"]`)) ||", ""],
  ['a tiny press counts as a drag', "< (T.threshold || 5)) return; if (!startDrag", "< 0) return; if (!startDrag"],
  ['Escape during a drag keeps the move', "if (D && D.on && e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); endDrag(D, true); }", "if (D && D.on && e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); endDrag(D, false); }"],
  ['a drop is never committed to the dashboard', "if (!cancel && j !== D.i) DM.moveTo(D.i, j);", ""],
  ['Escape while carried leaves it where it was carried to', "if (act === 'cancel'){ drop(true); return; }", "if (act === 'cancel'){ drop(false); return; }"],
  ['up and down move one place, not a row', "to === '+row' ? i + cols()", "to === '+row' ? i + 1"],
  ['moving past the first place wraps instead of refusing', "return j < 0 || j >= n || j === i ? null : j;", "return j === i ? null : (j + n) % n;"],
  ['a locked tile moves anyway', "const locked = i => { const el = tileEl(i); return !!(el && el.classList.contains('fm-locked')); };", "const locked = i => false;"],
  ['the menu never disables an impossible move', "return {ic: m.icon, t: m.label, off: j == null,", "return {ic: m.icon, t: m.label, off: false,"],
  ['Ctrl K offers moves that can’t happen', "R.moves.filter(m => m.command === '1' && target(i, m.id) != null)", "R.moves.filter(m => m.command === '1')"],
  ['less motion still slides the tiles', "function slide(before, skip){\n  if (calm() || !before) return;", "function slide(before, skip){\n  if (!before) return;"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'arrmut-'));
for (const [name, a, b] of M) {
  const at = src.indexOf(a);
  if (at < 0 || src.indexOf(a, at + 1) >= 0) { console.log(at < 0 ? 'MISSING anchor for mutation:' : 'AMBIGUOUS anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_arrange.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('arrange mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
