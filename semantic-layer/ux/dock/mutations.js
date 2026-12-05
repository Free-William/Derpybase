// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one dock rule at a time in a copy of the built page and runs test_dock.js on it. Every mutation must be caught
// (a FAIL line and a non-zero exit, see mut_verdict.js); one that survives means the tests don't guard that rule.
// Each anchor must occur exactly once in studio.html, so a break lands where it is meant to.
// Run: node dock/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  // [name, find, replace]
  ['the drop zones wrap side by side again', 'body.snap #buildpane>.shelves{flex-direction:column;flex-wrap:nowrap;', 'body.snap #buildpane>.shelves{flex-wrap:wrap;'],
  ['the drop zones stick even when they would take most of the frame', 'sh.offsetHeight > 0 && sh.offsetHeight <= pane.clientHeight * .45;', 'sh.offsetHeight > 0;'],
  ['the drop zones never stick', "  sh.classList.toggle('dstick', ok);", "  sh.classList.toggle('dstick', false);"],
  ['the panel width is not saved', '  if (!quiet) store.set(KW, String(D.w));', ''],
  ['the grip ignores the arrow keys', "if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){ e.preventDefault(); setW(", "if (false){ e.preventDefault(); setW("],
  ['Ctrl+B does nothing', "(e.key === 'b' || e.key === 'B')){ e.preventDefault(); tuck(", "(e.key === 'never')){ e.preventDefault(); tuck("],
  ['popping the panel out shoves the page aside', 'body.dtuck.dpop .main>.center{grid-column:2}', 'body.dtuck.dpop .main>.center{}'],
  ['a click on the page leaves the popped panel open', "if (left.contains(e.target) || e.target.closest('.ctxmenu, #cmdk, .tip, #tip')) return;\n  pop(false);", "if (left.contains(e.target) || e.target.closest('.ctxmenu, #cmdk, .tip, #tip')) return;"],
  ['Fold all folds nothing', "  keys.forEach(k => { if (open) delete state.open[k]; else state.open[k] = false; });", "  keys.forEach(k => { if (open) delete state.open[k]; });"],
  ['folder headings scroll away', '.treebody .folder>.fh{position:sticky;', '.treebody .folder>.fh{position:static;'],
  ['the hover card stays on top of a menu', "{ const tp = $('#tip'); tp && tp.classList.remove('on'); }", ''],
  ['Esc does not give focus back', 'if (back && t && document.contains(t) && t.focus) t.focus();', ''],
  ['a text box loses the browser\'s own menu', "if (e.target.closest('input, textarea, select, .ctxmenu')) return;", "if (e.target.closest('.ctxmenu')) return;"],
  ['a menu at the corner runs off screen', "menu.el.style.left = Math.max(4, Math.min(x, vw - r.width - 4)) + 'px';", "menu.el.style.left = x + 'px';"],
  ['a keyboard menu opens where the pointer last was', 'if (kb){ const r = e.target.getBoundingClientRect();', 'if (false){ const r = e.target.getBoundingClientRect();'],
  ['Move earlier moves nothing', '[a[i], a[j]] = [a[j], a[i]]; renderAll();', 'renderAll();'],
  ['Add puts the field on the wrong shelf', "const targetShelf = f => f.role === 'measure' ? 'vals' : f.role === 'filter' ? 'filters' : 'rows';", "const targetShelf = f => 'vals';"],
  ['the menu lets the arrow keys fall through', "if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); const n = L.length;", "if (false){ e.preventDefault(); const n = L.length;"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dockmut-'));
for (const [name, a, b] of M) {
  const hits = src.split(a).length - 1;
  if (hits !== 1) { broken.push(name); console.log(`MISSING or repeated anchor (${hits} hits) for mutation:`, name); continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, () => b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_dock.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('dock mutations', M.length));
process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
