// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one rule of Move (forms/move.js, forms/move.css) at a time in a copy of the built page and runs test_move.js
// on it. Every mutation must be caught (a FAIL line and a non-zero exit, see mut_verdict.js); one that survives means
// the checks don't guard that rule. Each anchor must occur exactly once in studio.html.
// Run: node forms/mutations_move.js [path/to/studio.html]     (about eight minutes; four copies of the suite at a time)
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const ALL = [
  ['a panel may go to a zone that does not accept it', "if (!m.zones.includes(zone)) return {ok: false, why: `${m.title} cannot go to", "if (false) return {ok: false, why: `${m.title} cannot go to"],
  ['nothing is saved', "try { rows.length ? localStorage.setItem(KEY, JSON.stringify({v: 1, rows})) : localStorage.removeItem(KEY); } catch (e) {}", ""],
  ['?move=off still reads the saved rows', "if (!OFF){\n  let saved = null;", "if (true){\n  let saved = null;"],
  ['?move=off still lets place() move a panel', "  if (OFF) return {ok: false, why: 'Move is off (?move=off): every panel stays home'};\n", ""],
  ['a saved row the rows do not allow is obeyed', "if (m && m.zones.includes(r.zone)) at[r.id] =", "if (m) at[r.id] ="],
  ['undo does nothing', "const changed = restoreRows(u.rows); paintUndo(); play('unsnap');", "const changed = []; paintUndo(); play('unsnap');"],
  ['Ctrl+Z in Arrange also reaches the page\'s undo', "e.preventDefault(); e.stopImmediatePropagation(); undo(); if (!S.arrange) pill.hidden = true;", "undo(); if (!S.arrange) pill.hidden = true;"],
  ['Ctrl+Z is taken from the page outside Arrange', "if (!UNDO.length || !(S.arrange || !pill.hidden)) return;", "if (!UNDO.length) return;"],
  ['a run of nudges is many moves', "if (tag && last && last.tag === tag){ paintUndo(); return; }", ""],
  ['a mark is left on a panel that went home', "function unplace(e){ delete e.dataset.mvz; delete e.dataset.mvflow;", "function unplace(e){ delete e.dataset.mvz;"],
  ['the page keeps the room of a dock that is gone', "moved = setVar(body, k, any && v ? v : null) || moved;", "moved = (v ? setVar(body, k, v) : false) || moved;"],
  ['the "no" shakes', "@keyframes mvnope{0%{outline:2px solid #b42318;outline-offset:2px;opacity:.55}", "@keyframes mvnope{0%{outline:2px solid #b42318;outline-offset:2px;opacity:.55;transform:translateX(-6px)}"],
  ['a drop outside every zone floats anyway', "&& !!fr && inside(p, {x: fr.x0, y: fr.y0, w: fr.x1 - fr.x0, h: fr.y1 - fr.y0});", "&& !!fr;"],
  ['an edge panel dropped anywhere is not refused', "  flyBack(d, done); refuse(d.id, `${M[d.id].title} stays where it was", "  flyBack(d, done); void (`${M[d.id].title} stays where it was"],
  ['floating panels do not snap', "for (const c of list) if (Math.abs(c - v) <= s && (b == null", "for (const c of list) if (false && (b == null"],
  ['floating panels ignore the grid', "sx == null ? Math.round(x / g) * g : sx", "sx == null ? x : sx"],
  ['floating panels ignore each other', "if (o.id === id || at[o.id].zone !== 'float') continue; const e = elOf(o.id);", "if (true) continue; const e = elOf(o.id);"],
  ['a floating panel may leave the page', "a.x = Math.round(clamp(a.x == null ? fr.x0 + 40 : a.x, fr.x0 + m0, Math.max(fr.x0 + m0, fr.x1 - w - m0)));", "a.x = Math.round(a.x == null ? fr.x0 + 40 : a.x);"],
  ['reduced motion still animates the settle', "  if (calm()){ flash(e, 'mvsteady', tune('steady_ms', 1400)); return; }\n", ""],
  ['reduced motion still tilts the ghost', "${!calm() && !t ? ' rotate(-1.2deg)' : ''}", "${!t ? ' rotate(-1.2deg)' : ''}"],
  ['the ghost can be carried out of the window', "const vx = clamp(gx, 4, Math.max(4, innerWidth - d.gh.offsetWidth - 4)), vy = clamp(gy, 4, Math.max(4, innerHeight - d.gh.offsetHeight - 4));", "const vx = gx, vy = gy;"],
  ['the settle is not eased', "easing: 'cubic-bezier(.2,.9,.25,1.12)'});", "easing: 'linear'});"],
  ['the ghost ignores its opacity row', "gh.style.opacity = clamp(+tune('ghost_opacity', .92) || .92, .2, 1);", "gh.style.opacity = 1;"],
  ['the ghost keeps the ids of the panel it copies', "c.removeAttribute('id'); c.querySelectorAll('[id]').forEach(x => x.removeAttribute('id'));", ""],
  ['the lit zone does not pulse', "background:color-mix(in srgb,var(--accent,#4b3fd1) 12%,transparent);animation:mvzone 1.1s ease-in-out infinite}", "background:color-mix(in srgb,var(--accent,#4b3fd1) 12%,transparent)}"],
  ['no landing preview', "+ (lr ? `<div class=\"mvland${", "+ (false ? `<div class=\"mvland${"],
  ['nothing is announced', "say.h = setTimeout(() => { live.textContent = t; }, 40);", "say.h = 0;"],
  ['the page gives a dock no room', "body.mvon.mvb .main>.pane.center{margin-top:var(--mvt,0px);margin-bottom:var(--mvb,0px);padding-left:var(--mvl,0px);padding-right:var(--mvr,0px)}", "body.mvon.mvb .main>.pane.center{}"],
  ['the Data panel at the right keeps the left column\'s width', "body.mvb[data-mvdata=\"right\"]:not([data-mvwiki]) .main{grid-template-columns:minmax(0,1fr) var(--mvwk) var(--dockcol,310px)}", "body.mvb[data-mvdata=\"right\"]:not([data-mvwiki]) .main{}"],
  ['the Tools bar at the left is given no room', "body.mvb.addock[data-mvtoolbar=\"left\"] .app{padding-right:0;padding-left:320px}", "body.mvb.addock[data-mvtoolbar=\"left\"] .app{}"],
  ['docks are cut to equal shares, however little each needs', "give = share(need, Math.max(60 * tb.length, H * tune('dock_share', .45)));", "give = need.map(() => Math.max(60, H * tune('dock_share', .45) / tb.length));"],
  ['a docked panel spills over the page under it', "box-sizing:border-box!important;overflow:auto!important;z-index:35!important;", "box-sizing:border-box!important;z-index:35!important;"],
  ['a column beside the chart stays when the page has no room for it', "if ((z === BL || z === BR) && !sides) z = 'flow';", ""],
  ['a second column may squeeze the chart', "return fr.x1 - fr.x0 - tune('side_min', 200) * (both ? 2 : 1) >= tune('main_min', 520);", "return true;"],
  ['panels stay moved on other tabs', "typeof state !== 'undefined' && state.tab === 'build' && innerWidth >= tune('min_width', 1000)", "typeof state !== 'undefined' && innerWidth >= tune('min_width', 1000)"],
  ['Escape drops instead of cancelling', "ev.preventDefault(); ev.stopPropagation(); S.kb ? kbCancel() : arrange(false); return; }", "ev.preventDefault(); ev.stopPropagation(); S.kb ? kbDrop() : arrange(false); return; }"],
  ['an arrow moves the panel at once, with nothing to cancel', "k.zone = n; kbShow(); play('tick');", "k.zone = n; kbShow(); play('tick'); kbDrop(); if (1) return true;"],
  ['focus leaving a carried panel leaves it carried', "document.activeElement.dataset.mvgrip === k.id)) kbCancel(); }, 0));", "document.activeElement.dataset.mvgrip === k.id)) void 0; }, 0));"],
  ['a controller\'s arrows are not given to a carried panel', "if (r.modal === 'arrows') L.unshift(r);", "if (r.modal === 'arrows') void 0;"],
  ['a controller\'s focus falls under the outlines', "else if (r.modal) L.splice(L.reduce((k, x, i) => x.modal ? i + 1 : k, 0), 0, r);", "else if (r.modal) void 0;"],
  ['no Undo button after a move outside Arrange', "pill.querySelector('.mvpillt').textContent = S.said || 'Panel moved.'; pill.hidden = false;", "pill.querySelector('.mvpillt').textContent = S.said || 'Panel moved.';"],
  ['grip text keeps white on a light accent (dark themes)', "background:var(--accent,#4b3fd1);color:var(--f-on-accent,#fff);font:inherit;font-size:11.5px;font-weight:600;line-height:1;cursor:grab;", "background:var(--accent,#4b3fd1);color:#fff;font:inherit;font-size:11.5px;font-weight:600;line-height:1;cursor:grab;"],
  ['Alt+M does nothing', "e.preventDefault(); arrange(null, true); return; }", "e.preventDefault(); return; }"],
  ['the grip does not answer a hover', ".mvgrip:hover{transform:translateY(-1px);box-shadow:0 5px 12px rgba(20,20,40,.3)}", ".mvgrip:hover{}"],
];
// MOVE_MUT=words runs only the mutations whose name has those words (for working on one check)
const M = ALL.filter(m => !process.env.MOVE_MUT || m[0].includes(process.env.MOVE_MUT));
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'movemut-'));
const run = f => new Promise(res => { const c = spawn(process.execPath, [path.join(__dirname, 'test_move.js'), f], {env: Object.assign({}, process.env, {MOVE_FAILFAST: '1', MOVE_QUIET: '1'})});
  let stdout = '', stderr = '', done = false; c.stdout.on('data', d => stdout += d); c.stderr.on('data', d => stderr += d);
  const t = setTimeout(() => { if (!done){ done = true; c.kill('SIGKILL'); res({status: null, stdout, stderr, error: {code: 'ETIMEDOUT'}}); } }, 400000);
  c.on('close', code => { if (!done){ done = true; clearTimeout(t); res({status: code, stdout, stderr}); } }); });
const jobs = [];
M.forEach(([name, a, b], i) => {
  const hits = src.split(a).length - 1;
  if (hits !== 1) { broken.push(name); console.log(`MISSING or repeated anchor (${hits} hits) for mutation:`, name); return; }
  jobs.push([name, path.join(dir, `studio-${i}.html`), a, b]);
});
(async () => {
  let k = 0; const res = new Array(jobs.length);
  await Promise.all([0, 1, 2, 3].map(async () => {
    // Keep only one copy of the full Studio page per active worker.
    while (k < jobs.length){
      const j = k++, [, f, a, b] = jobs[j];
      fs.writeFileSync(f, src.replace(a, () => b));
      try { res[j] = await run(f); }
      finally { fs.unlinkSync(f); }
    }
  }));
  jobs.forEach(([name], j) => { const r = res[j], v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r)); });
  fs.rmSync(dir, {recursive: true, force: true});
  console.log(T.line('move mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
