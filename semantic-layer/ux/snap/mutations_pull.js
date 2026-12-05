// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one rule of the pull lines and the tall-side drawer at a time in a copy of the built page, and runs
// test_pull.js on it. Every mutation must be caught.
// Run: node mutations_links.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the dictionary\'s "avoid with" loses to a sheet', "PAIRS.forEach(r => { if (r.kind==='avoid_with' && (r.from===id || r.to===id)) delete S[r.from===id ? r.to : r.from]; });", ""],
  ['partners are suggested whether they fit or not', "(on.has(s.id) || partnerFits(id, s.id))", "true"],
  ['"needs" weighs no more than "use with"', "const w = r.kind==='needs' ? 3 : 2;", "const w = 2;"],
  ['pinned sheets teach nothing', "const out = (state.dash || []).map(", "const out = [].map("],
  ['no cap on lines', ".slice(0, PULL.max);", ";"],
  ['lines stay after the piece is let go', "  const id = PULL.on; ptr = null; clearPull();", "  const id = PULL.on; ptr = null;"],
  ['no lines for a piece added without a drag', "if (added.length===1 && !SNAP.busy && !SNAP.drag && SNAP.on && !HIST.restoring) requestAnimationFrame(() => afterSnap(added[0]));", ""],
  ['ghosts land in the wrong rail', "const rail = $(`.shelf[data-shelf=\"${SNAP.home(a.id)}\"] .chips`);", "const rail = $(`.shelf[data-shelf=\"filters\"] .chips`);"],
  ['lines during the replay', "clearPull(); clearTimeout(PULL.keep); if (!SNAP.on || SNAP.busy) return;", "clearPull(); clearTimeout(PULL.keep); if (!SNAP.on) return;"],
  ['"only these" narrows by the wrong attribute', "{op: same ? 'OR' : 'AND', attr:d.tallonly, value:d.v}", "{op: same ? 'OR' : 'AND', attr:'payer', value:d.v}"],
  ['the drawer drops keyboard focus', "if (keepFocus){ const f = $(keepFocus); f && f.focus(); }", "if (keepFocus){ }"],   // keeps the else branch valid: an empty replacement was a syntax error, caught only as a crash
  ['roll-ups flattened in the drawer', "+ (KIDS[a] || []).map(k => row(k, depth + 1)).join('');", "+ (KIDS[a] || []).map(k => row(k, depth)).join('');"],
  ['a cancelled drag still throws lines', "if (id && PULL.dropped && onBoard().has(id))", "if (id && onBoard().has(id))"],
  ['a piece that won\'t fit still pulls', "if (!PULL.fromBoard && !SNAP.fit(id).ok){ clearPull(); return; }", ""],
  ['partners ignore the board\'s "avoid with"', "PAIRS.forEach(r => { if (r.kind==='avoid_with'){ if (on.has(r.from)) delete S[r.to]; if (on.has(r.to)) delete S[r.from]; } });", ""],
  ['a second value intersects', "op: same ? 'OR' : 'AND'", "op: 'AND'"],
  ['undo throws pull lines', "SNAP.on && !HIST.restoring)", "SNAP.on)"],
  ['Member ranked by coverage, not spread', "if (SP[a] && SP[a].x >= 1.2)", "if (false)"],
  ['the drawer\'s wrap drops Member\'s focus', "else if (act && act!==document.activeElement", "else if (false && act"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pullmut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); process.exitCode = 1; continue; }
  const f = path.join(dir, 'm.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_pull.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('pull mutations', M.length));
if (!T.ok(M.length)) process.exitCode = 1;
