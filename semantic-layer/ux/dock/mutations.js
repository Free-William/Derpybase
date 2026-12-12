// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one dock rule at a time in a copy of the built page and runs test_dock.js on it. Every mutation must be caught
// (a FAIL line and a non-zero exit, see mut_verdict.js); one that survives means the tests don't guard that rule.
// Each anchor must occur exactly once in studio.html, so a break lands where it is meant to.
// Run: node dock/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const ALL = [
  // [name, find, replace]
  ['the drop zones lose their strips', 'grid-template-areas:"vals vals vals vals" "rows rows rows rows" "filt as with plate";', 'grid-template-areas:"vals rows filt as" "with plate . .";'],
  ['the drop zones stick even when they would take most of the frame', 'sh.offsetHeight > 0 && sh.offsetHeight <= pane.clientHeight * .45;', 'sh.offsetHeight > 0;'],
  ['the drop zones never stick', "  sh.classList.toggle('dstick', ok);", "  sh.classList.toggle('dstick', false);"],
  ['the panel width is not saved', '  if (!quiet) store.set(KW, String(D.w));', ''],
  ['the grip ignores the arrow keys', "if (e.key === 'ArrowRight' || e.key === 'ArrowLeft'){ e.preventDefault(); setW(", "if (false){ e.preventDefault(); setW("],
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
  // the parity floor (Will, 12-05): what Tableau and Power BI do, never deeper
  ['the example layers never load', 'if (!off) load(true);', ''],
  ['the layer switcher switches nothing', "o.classList.toggle('dlay', !inLayer(id));", "o.classList.toggle('dlay', false);"],
  ['F2 does nothing', "if (e.key !== 'F2') return;", 'return;'],
  ['Hide hides nothing', "o.classList.toggle('dhid', D.hid.has(id));", "o.classList.toggle('dhid', false);"],
  ['New calculation leaves the field out', "$('#expr').value = MEAS[id] ? `SUM(${ref})`", "$('#expr').value = MEAS[id] ? `SUM()`"],
  ['a folder is made but nothing moves', 'PATHS[id] = [[top, name]]; FOLD[id] = name;', 'FOLD[id] = name;'],
  ['a group puts nothing together', 'return S.has(String(v)) ? g.name : v;', 'return v;'],
  ['the average is a sum', "if (AGG[id]==='avg' && sums[id])", 'if (false)'],
  ['a ratio\'s parts get averaged with the measure', 'const RS = (Q, a) => (Q.rsums && Q.rsums[a]) || Q.sums[a] || {};', 'const RS = (Q, a) => Q.sums[a] || {};'],
  ['the table fallback becomes its own undo step', "if (state.viz !== v0 && typeof HIST !== 'undefined'", "if (false && typeof HIST !== 'undefined'"],
  ['Sort cycles nowhere', "const nx = ({'': 'desc', desc: 'asc', asc: ''})", "const nx = ({'': '', desc: '', asc: ''})"],
  ['a time axis gets sorted anyway', "if (!Q || !SORT_VIEWS(Q, state.viz)) return toast('A time axis", "if (!Q) return toast('A time axis"],
  ['the Swap button is rebuilt on every redraw', "const vbtn = (k, attr, title, text, on) => { let b = VB[k]; if (!b){", "const vbtn = (k, attr, title, text, on) => { let b = null; if (!b){"],
  ['a ratio offers an aggregation it can\'t have', "  if (m && m.ratio) return {head: `<b>${esc(nameOf(id))}</b> · aggregation`, items: [{ic: '⊘', t: 'A ratio of sums: it has no other aggregation'", "  if (false) return {head: `<b>${esc(nameOf(id))}</b> · aggregation`, items: [{ic: '⊘', t: 'A ratio of sums: it has no other aggregation'"],
  ['the number format never changes', 'if (!m.fmt0) m.fmt0 = m.fmt; m.fmt = k;', 'if (!m.fmt0) m.fmt0 = m.fmt;'],
  ['a filter control keeps nothing', 'vals.has(v) ? vals.delete(v) : vals.add(v);', ''],
  ['Keep only filters nothing', 'rows = rows.filter(r => S.has(String(D[1](r))) === !!v.keep);', ''],
  ['Exclude keeps instead', 'pairs.forEach(([d, v]) => state.vfil.push({d, vals: [String(v)], keep}));', 'pairs.forEach(([d, v]) => state.vfil.push({d, vals: [String(v)], keep: true}));'],
  ['a value filter has no pill', "const nx = sh.querySelector(':scope > .snapnext'); nx ? sh.insertBefore(c, nx) : sh.appendChild(c);", ''],
  ['drill down is never offered', "if (kids.length) it.push({ic: '⤓'", "if (false) it.push({ic: '⤓'"],
  ['the tooltip line is dropped', 'if (T.note) m.lines.push(T.note);', ''],
  ['Swap swaps nothing', '[state.rows[0], state.rows[1]] = [state.rows[1], state.rows[0]]; renderAll();', 'renderAll();'],
  ['Esc leaves full screen on', "if (e.key === 'Escape' && body.classList.contains('dfull') && menu.el.hidden", "if (false && body.classList.contains('dfull') && menu.el.hidden"],
  ['a new sheet keeps the old pieces', "Object.assign(specNow(), {rows: [], vals: [], filters: [], vfil: [],", 'Object.assign(specNow(), {vfil: [],'],
  ['Duplicate makes an empty sheet', "const spec = base ? JSON.parse(JSON.stringify(base.spec)) :", 'const spec = false ? 0 :'],
  ['Ctrl+S saves nothing', 'store.set(KS, JSON.stringify({v: 1, sheets: WB.sheets', '(String({v: 1, sheets: WB.sheets'],
  ['a saved workbook is not opened again', "  if (o && o.v === 1 && Array.isArray(o.sheets) && o.sheets.length){", '  if (false){'],
  ['Aggregation hides behind a submenu again', "if (MEAS[id] && on === 'vals'){ const am = aggMenu(id); am.items.forEach(", "if (MEAS[id] && on === 'vals'){ const am = {items: []}; am.items.forEach("],
  ['the zones\' scroll padding follows you to other tabs', "switchTab = function(){ const r = baseTab.apply(this, arguments); stick(); return r; };", "switchTab = function(){ return baseTab.apply(this, arguments); };"],
  ['a layer chip browses nothing', "D.layer = b.dataset.dlayer; store.set(KL, D.layer); renderTree();", "store.set(KL, D.layer); renderTree();"],
  ['New calculation needs the menu again', "if (e.target.closest('[data-dcalc]')) return blankCalc();", ''],
  ['a command leaves its menu open', '  closeMenu(false); it.run();\n});', '  it.run();\n});'],
];
// DOCK_MUT=words runs only the mutations whose name has those words (for working on one check)
const M = ALL.filter(m => !process.env.DOCK_MUT || m[0].includes(process.env.DOCK_MUT));
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dockmut-'));
const WORKERS = Math.max(1, Math.min(+(process.env.DOCK_WORKERS || 0) || Math.min(3, os.cpus().length || 1), M.length || 1));
const killTree = c => {
  try {
    if (process.platform !== 'win32' && c.pid) process.kill(-c.pid, 'SIGKILL');
    else c.kill('SIGKILL');
  } catch (e) { try { c.kill('SIGKILL'); } catch (_) {} }
};
// up to three at a time (or DOCK_WORKERS), each test run stops at its first failed check (DOCK_FAILFAST) and closes its browser cleanly
const run = (f) => new Promise(res => {
  const c = spawn(process.execPath, [path.join(__dirname, 'test_dock.js'), f], {
    env: Object.assign({}, process.env, {DOCK_FAILFAST: '1'}),
    detached: process.platform !== 'win32',
  });
  let stdout = '', stderr = '', done = false;
  c.stdout.on('data', d => stdout += d);
  c.stderr.on('data', d => stderr += d);
  const t = setTimeout(() => { if (!done){ done = true; killTree(c); res({status: null, stdout, stderr, error: {code: 'ETIMEDOUT'}}); } }, 300000);
  c.on('error', err => { if (!done){ done = true; clearTimeout(t); res({status: 2, stdout, stderr: stderr + String(err), error: err}); } });
  c.on('close', code => { if (!done){ done = true; clearTimeout(t); res({status: code, stdout, stderr}); } });
});
const jobs = [];
M.forEach(([name, a, b], i) => {
  const hits = src.split(a).length - 1;
  if (hits !== 1) { broken.push(name); console.log(`MISSING or repeated anchor (${hits} hits) for mutation:`, name); return; }
  jobs.push([name, a, b, i]);
});
(async () => {
  let k = 0; const res = new Array(jobs.length);
  try {
    await Promise.all(Array.from({length: WORKERS}, async () => {
      while (k < jobs.length){
        const j = k++, [, a, b, i] = jobs[j];
        // write each mutated copy only while its worker runs, keeping /tmp usage to WORKERS * studio.html (~25 MB instead of ~426 MB)
        const f = path.join(dir, `studio-${i}.html`);
        fs.writeFileSync(f, src.replace(a, () => b));
        try { res[j] = await run(f); } finally { fs.rmSync(f, {force: true}); }
      }
    }));
  } finally {
    fs.rmSync(dir, {recursive: true, force: true});
  }
  jobs.forEach(([name], j) => { const r = res[j], v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r)); });
  console.log(T.line('dock mutations', M.length));
  process.exitCode = T.ok(M.length) && !broken.length ? 0 : 1;
})();
