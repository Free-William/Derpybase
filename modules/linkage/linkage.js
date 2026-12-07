// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Linkage: machines whose joints and bars are rows. The crank turns, the solver (gate.js) places every joint from its
// bars, and the traced point draws its path. Dragging a joint rewrites its row; the gate turns the crank all the way
// round with the new rows before it lets the change in, so a machine that would lock is held, not built.
// Sound is Studio's own (feel.js, off until turned on); less motion (FEEL.calm) stops the crank turning by itself.
'use strict';
(function(){
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const K = window.Linkage, COLS = window.LINK_COLS, NS = 'http://www.w3.org/2000/svg';
const R = JSON.parse(JSON.stringify(window.LINK_ROWS));
const S = {id: R.linkages[R.linkages.length - 1].linkage, deg: 0, playing: false, gate: true, batches: [], n: 0, drag: null, preview: null, held: null, cy: null, jam: null, ground: 0};
const L = window.LINK = {R, S, stats: {frames: 0, turns: 0, sounds: 0}};
const say = t => { L.lastSaid = t; if (FEEL.announce) FEEL.announce(t); };
const LK = () => R.linkages.find(l => l.linkage === S.id);
const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (parent) parent.appendChild(e); return e; };
const now = () => new Date().toTimeString().slice(0, 8);
const r2 = v => String(Math.round(v * 100) / 100);

// ------------------------------------------------------------------ rows: propose, check (a whole turn), admit or hold
const keyOf = {joints: ['linkage', 'joint'], bars: ['linkage', 'a', 'b'], cranks: ['linkage', 'center'], points: ['linkage', 'joint']};
const same = (t, a, b) => keyOf[t].every(k => a[k] === b[k]);
function apply(T, ops){ const out = Object.assign({}, T); new Set(ops.map(o => o.table)).forEach(t => { out[t] = T[t].slice(); });
  ops.forEach(o => { const rows = out[o.table];
    if (o.op === 'add') rows.push(Object.assign({}, o.row));
    else if (o.op === 'remove'){ const i = rows.findIndex(r => same(o.table, r, o.row)); if (i >= 0) rows.splice(i, 1); }
    else { const i = rows.findIndex(r => same(o.table, r, o.old)); if (i >= 0) rows[i] = Object.assign({}, o.row); } }); return out; }
const holdsOf = T => K.problems(T).filter(p => p.severity === 'hold');
const csvLine = (t, r) => t + ',' + COLS[t].map(c => /[",\n]/.test(String(r[c])) ? '"' + String(r[c]).replace(/"/g, '""') + '"' : r[c]).join(',');
const opLines = ops => ops.flatMap(o => o.op === 'add' ? ['+ ' + csvLine(o.table, o.row)] : o.op === 'remove' ? ['− ' + csvLine(o.table, o.row)] : ['− ' + csvLine(o.table, o.old), '+ ' + csvLine(o.table, o.row)]);
function check(ops){ const before = new Set(holdsOf(R).map(p => p.text)), next = apply(R, ops); return {next, fresh: holdsOf(next).filter(p => !before.has(p.text))}; }
function propose(ops, label, opts){
  if (!ops.length) return null; const {next, fresh} = check(ops), held = fresh.length && S.gate;
  const b = {id: ++S.n, at: now(), label, ops, status: held ? 'held' : 'admitted', problems: fresh.map(p => p.text), undo: !!(opts && opts.undo)}; S.batches.push(b);
  if (held){ S.held = {fresh, next}; FEEL.play('refuse'); showHold(b); say(`Held: ${fresh[0].text}. The machine is unchanged.`); }
  else { Object.keys(next).forEach(t => { R[t] = next[t]; }); S.held = null; hideHold(); recycle();
    if (!(opts && opts.quiet)) FEEL.play(fresh.length ? 'bonk' : 'snap');
    say(fresh.length ? `Gate off, so it went in: ${fresh[0].text}.` : `${label}. It still turns all the way round.`); }
  S.preview = null; renderAll(); return b;
}
L.propose = propose;
function recycle(){ S.cy = K.cycle(R, S.id, 360); S.jam = S.cy.lock; L.cy = S.cy; }

// ------------------------------------------------------------------ view: fit the machine (and its path) in the stage
const svg = $('.lk-stage'); let V = null;
function fit(){
  const cy = S.cy, ps = cy.poses.flatMap(p => Object.values(p)).concat(Object.values(cy.model.J).map(j => j.rest));
  const xs = ps.map(p => p[0]), ys = ps.map(p => p[1]), w = 800, h = 500, pad = 50;
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), walk = +LK().walkers > 0;
  const sp = walk ? (x1 - x0) * .62 : 0, k = Math.min((w - pad * 2) / Math.max(1, (x1 - x0) + sp * 2), (h - pad * 2) / Math.max(1, y1 - y0));
  V = {k, w, h, ox: w / 2 - (x0 + x1) / 2 * k, oy: h / 2 - (y0 + y1) / 2 * k, ymax: y1, sp};
}
const sx = p => V.ox + p[0] * V.k, sy = p => V.oy + p[1] * V.k;
const toRows = (X, Y) => [(X - V.ox) / V.k, (Y - V.oy) / V.k];

function pose(deg){ const cy = S.cy, n = cy.poses.length; if (!n) return null; let i = ((Math.round(deg) % 360) + 360) % 360; if (i >= n) i = n - 1; return cy.poses[i]; }
function drawMachine(g, P, M, o){
  o = o || {}; const w = Math.max(3, Math.min(9, V.k * 3));
  M.bars.forEach(b => { if (P[b.a] && P[b.b]) el('line', {class: 'bar' + (o.hi && (o.hi === b.a || o.hi === b.b) ? ' hi' : ''), x1: sx(P[b.a]), y1: sy(P[b.a]), x2: sx(P[b.b]), y2: sy(P[b.b]), 'stroke-width': w, opacity: o.alpha || 1}, g); });
  (R.points || []).filter(p => p.linkage === S.id).forEach(p => { if (P[p.from] && P[p.joint]) el('line', {class: 'bar', x1: sx(P[p.from]), y1: sy(P[p.from]), x2: sx(P[p.joint]), y2: sy(P[p.joint]), 'stroke-width': w * .8, opacity: o.alpha || 1}, g); });
  if (o.joints === false) return;
  Object.values(M.J).forEach(j => { const p = P[j.id]; if (!p) return;
    if (j.kind === 'ground'){ el('path', {class: 'gnd', d: `M${sx(p)},${sy(p)} l-9,14 h18 z`, opacity: o.alpha || 1}, g); }
    const c = el('circle', {class: 'joint' + (S.drag && S.drag.joint === j.id ? ' drag' : ''), cx: sx(p), cy: sy(p), r: j.kind === 'point' ? 6 : 7, 'data-joint': j.id, tabindex: -1}, g);
    if (o.label){ const t = el('text', {class: 'lbl', x: sx(p) + 10, y: sy(p) - 9}, g); t.textContent = j.id; c.setAttribute('aria-label', `joint ${j.id}`); } });
}
function draw(){
  if (!S.cy) recycle(); fit(); const M = S.cy.model, lk = LK(), walk = +lk.walkers || 0; svg.setAttribute('viewBox', `0 0 ${V.w} ${V.h}`); svg.textContent = '';
  // the traced point's whole path, then a short bright trail behind it
  const path = S.cy.path; if (path.length > 1) el('polyline', {class: 'path', points: path.map(p => sx(p) + ',' + sy(p)).join(' ')}, svg);
  if (walk){ // the ground under the feet, sliding back as the feet push
    const gy = sy([0, V.ymax]) + 3; el('line', {class: 'ground', x1: 0, x2: V.w, y1: gy, y2: gy, 'stroke-dashoffset': S.ground}, svg); }
  const g = el('g', {}, svg);
  // a walker: two more legs on the same crank shaft, a third of a turn apart, one in front and one behind
  if (walk && !S.drag){ const M2 = M, gr = Object.values(M.J).filter(j => j.kind === 'ground').map(j => j.rest);
    [[-1, 120], [1, 240]].forEach(([side, ph]) => { const P = pose(S.deg + ph); if (!P) return; const sh = {}; Object.entries(P).forEach(([k, p]) => { sh[k] = [p[0] + side * V.sp, p[1]]; }); drawMachine(g, sh, M2, {alpha: .5, joints: false}); });
    if (gr.length){ const xs2 = gr.map(p => p[0]), y = Math.min(...gr.map(p => p[1])) - 6 / V.k; el('line', {class: 'bar', x1: sx([Math.min(...xs2) - V.sp, y]), y1: sy([0, y]), x2: sx([Math.max(...xs2) + V.sp, y]), y2: sy([0, y]), 'stroke-width': Math.max(4, V.k * 5), opacity: .35}, g); } }
  const P = S.drag && S.drag.restPose ? S.drag.restPose : pose(S.deg);
  if (M.crank && P){ const c = M.J[M.crank.center].rest, r = Math.hypot(M.J[M.crank.joint].rest[0] - c[0], M.J[M.crank.joint].rest[1] - c[1]); el('circle', {class: 'crank', cx: sx(c), cy: sy(c), r: r * V.k}, svg); }
  const tr = []; for (let k = 0; k < 40; k += 2){ const q = pose(S.deg - k); if (q && q[lk.trace]) tr.push(q[lk.trace]); }
  if (tr.length > 1 && !FEEL.calm()) el('polyline', {class: 'trail', points: tr.map(p => sx(p) + ',' + sy(p)).join(' '), opacity: .7}, svg);
  if (P) drawMachine(svg, P, M, {label: true});
  // a held or previewed change: the machine as it would be, in red, at the angle it locks (or at rest)
  const ghost = S.preview || (S.held ? {next: S.held.next, fresh: S.held.fresh} : null);
  if (ghost){ const gc = K.cycle(ghost.next, S.id, 360), gm = gc.model, at = gc.lock ? gc.poses[gc.poses.length - 1] : K.solve(gm, 0, null).P;
    if (at) gm.bars.forEach(b => { if (at[b.a] && at[b.b]) el('line', {class: 'ghost', x1: sx(at[b.a]), y1: sy(at[b.a]), x2: sx(at[b.b]), y2: sy(at[b.b]), 'stroke-width': 3, stroke: gc.lock || ghost.fresh.length ? '#b3261e' : '#2f8f4e'}, svg); });
    if (gc.lock && at && at[gc.lock.joint]) el('circle', {class: 'jam', cx: sx(at[gc.lock.joint]), cy: sy(at[gc.lock.joint]), r: 6}, svg); }
  if (S.jam && P){ const j = P[S.jam.joint] || null; if (j) el('circle', {class: 'jam', cx: sx(j), cy: sy(j), r: 7}, svg); }
  $('[data-deg]').textContent = Math.round(((S.deg % 360) + 360) % 360) + '°'; L.stats.frames++;
}

// ------------------------------------------------------------------ side panel
function renderChips(){ const w = $('.lk-chips'); w.textContent = ''; R.linkages.forEach(l => { const b = document.createElement('button'); b.type = 'button'; b.className = 'lk-chip'; b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', l.linkage === S.id); b.tabIndex = l.linkage === S.id ? 0 : -1; b.dataset.lk = l.linkage; b.textContent = l.name; w.append(b); });
  $('[data-name]').textContent = LK().name; $('[data-about]').textContent = LK().about; }
function renderRows(){
  const tb = $('.lk-joints tbody'); tb.textContent = '';
  R.joints.filter(j => j.linkage === S.id).forEach(j => { const tr = document.createElement('tr'); const td = t => { const c = document.createElement('td'); c.textContent = t; tr.append(c); return c; };
    td(j.joint); td(j.kind); ['x', 'y'].forEach(k => { const c = document.createElement('td'), i = document.createElement('input'); i.type = 'number'; i.step = '1'; i.value = j[k]; i.dataset.j = j.joint; i.dataset.k = k; i.setAttribute('aria-label', `joint ${j.joint} ${k}`); i.disabled = j.kind === 'point'; c.append(i); tr.append(c); }); tb.append(tr); });
  const bw = $('.lk-bars'); bw.textContent = ''; (S.cy ? S.cy.model.bars : []).forEach(b => { const s = document.createElement('span'); s.textContent = `${b.a}–${b.b} ${b.len.toFixed(1)}`; bw.append(s); });
}
const BREAKS = {
  fourbar: [['Pull the rocker\'s pivot away', () => moveOps('o2', 60, 0)], ['Take away a bar', () => [{op: 'remove', table: 'bars', row: {linkage: 'fourbar', a: 'b', b: 'p'}}]]],
  lambda: [['Shorten the rocker', () => moveOps('d', -18, -25)], ['Take away a bar', () => [{op: 'remove', table: 'bars', row: {linkage: 'lambda', a: 'b', b: 'd'}}]]],
  leg: [['Stretch the crank', () => moveOps('c', 26, 0)], ['Take away a bar', () => [{op: 'remove', table: 'bars', row: {linkage: 'leg', a: 'g', b: 'h'}}]]],
};
function moveOps(joint, dx, dy){ const j = R.joints.find(x => x.linkage === S.id && x.joint === joint); return [{op: 'replace', table: 'joints', old: j, row: Object.assign({}, j, {x: r2(+j.x + dx), y: r2(+j.y + dy)})}]; }
function renderBreaks(){ const w = $('.lk-breaks'); w.textContent = ''; (BREAKS[S.id] || []).forEach(([label], i) => { const b = document.createElement('button'); b.type = 'button'; b.dataset.brk = i; b.textContent = label; w.append(b); }); }
function showHold(b){ const h = $('.lk-holdcard'); h.hidden = false; h.textContent = ''; const t = document.createElement('h3'); t.textContent = `Held by the gate: ${b.label}`; const ul = document.createElement('ul');
  b.problems.slice(0, 4).forEach(p => { const li = document.createElement('li'); li.textContent = p; ul.append(li); }); const n = document.createElement('p'); n.style.margin = '6px 0 0'; n.textContent = 'The machine is unchanged. The red ghost shows it where it would stop.';
  h.append(t, ul, n); h.classList.remove('lk-shake'); void h.offsetWidth; if (!FEEL.calm()) h.classList.add('lk-shake'); }
function hideHold(){ $('.lk-holdcard').hidden = true; }
function renderOpen(){ const o = $('.lk-open'), open = holdsOf(R); o.hidden = !open.length; if (!open.length) return; o.textContent = ''; const b = document.createElement('b'); b.textContent = `${open.length} check${open.length === 1 ? '' : 's'} broken in the rows right now (the gate was off):`; const ul = document.createElement('ul');
  open.slice(0, 4).forEach(x => { const li = document.createElement('li'); li.textContent = x.text; ul.append(li); }); o.append(b, ul); }
function renderLedger(){ const ol = $('.lk-batches'); ol.textContent = '';
  S.batches.slice().reverse().slice(0, 60).forEach((b, i) => { const li = document.createElement('li'); if (i === 0 && !b.seen){ li.className = 'new'; b.seen = 1; }
    const st = document.createElement('span'); st.className = 'st ' + (b.status === 'held' ? 'held' : 'ok'); st.textContent = b.status; li.append(document.createTextNode(`#${b.id} · ${b.at}`), st, document.createTextNode(b.label));
    const code = document.createElement('code'); code.textContent = opLines(b.ops).join('\n') + (b.problems.length ? '\n! ' + b.problems[0] : ''); li.append(code); ol.append(li); });
  if (!S.batches.length){ const li = document.createElement('li'); li.textContent = 'Nothing yet: the machines are the rows as shipped.'; ol.append(li); } }
function renderAll(){ if (!S.cy || S.cy.model.id !== S.id) recycle(); renderChips(); renderRows(); renderBreaks(); renderOpen(); renderLedger(); draw(); }

// ------------------------------------------------------------------ drag a joint (at rest), preview a whole turn
function svgPt(e){ const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(svg.getScreenCTM().inverse()); return [q.x, q.y]; }
function preview(joint, x, y){ const j = R.joints.find(r => r.linkage === S.id && r.joint === joint); const ops = [{op: 'replace', table: 'joints', old: j, row: Object.assign({}, j, {x: r2(x), y: r2(y)})}];
  const {next, fresh} = check(ops); S.preview = {ops, next, fresh, joint}; const p = $('.lk-preview'); p.className = 'lk-preview ' + (fresh.length ? 'bad' : 'good');
  p.textContent = fresh.length ? `Would be held: ${fresh[0].text}` : `Joint ${joint} at (${Math.round(x)}, ${Math.round(y)}): it still turns all the way round.`; }
svg.addEventListener('pointerdown', e => { const c = e.target.closest('[data-joint]'); if (!c) return; const j = c.dataset.joint, kind = S.cy.model.J[j].kind; if (kind === 'point'){ FEEL.play('bonk'); say('That joint sits on its bar; move the bar\'s ends instead.'); return; }
  e.preventDefault(); svg.setPointerCapture && svg.setPointerCapture(e.pointerId); const was = S.playing; play(false); S.deg = 0;
  S.drag = {joint: j, was, restPose: K.solve(S.cy.model, 0, null).P}; FEEL.play('tap'); draw(); });
svg.addEventListener('pointermove', e => { if (!S.drag) return; const [X, Y] = svgPt(e), [x, y] = toRows(X, Y); preview(S.drag.joint, x, y);
  S.drag.restPose = Object.assign({}, S.drag.restPose, {[S.drag.joint]: [x, y]}); const now2 = performance.now(); if (!S.drag.t || now2 - S.drag.t > 90){ FEEL.play('tick'); S.drag.t = now2; } draw(); });
window.addEventListener('pointerup', () => { if (!S.drag) return; const d = S.drag; S.drag = null; const pv = S.preview;
  if (pv && pv.ops[0].row.x !== pv.ops[0].old.x || pv && pv.ops[0].row.y !== pv.ops[0].old.y) propose(pv.ops, `Move joint ${d.joint} to (${Math.round(+pv.ops[0].row.x)}, ${Math.round(+pv.ops[0].row.y)})`);
  S.preview = null; $('.lk-preview').textContent = ''; $('.lk-preview').className = 'lk-preview'; renderAll(); if (d.was) play(true); });

// ------------------------------------------------------------------ the crank
let raf = 0, last = 0;
function play(on){
  cancelAnimationFrame(raf); S.playing = !!on; const b = $('[data-act=play]'); b.setAttribute('aria-pressed', S.playing); b.textContent = S.playing ? '■ Stop' : '▶ Turn the crank'; if (!S.playing) return;
  last = performance.now(); S.dir = 1;
  const step = t => { const dt = (t - last) / 1000; last = t; const rpm = +$('[data-speed]').value, d = dt * rpm * 6 * S.dir, before = S.deg; S.deg += d;
    if (S.jam){ // a machine that locks can only rock between rest and where it locks
      if (S.deg >= S.jam.deg - 1){ S.deg = S.jam.deg - 1; S.dir = -1; if (FEEL.play('bonk')) L.stats.sounds++; } if (S.deg <= 0){ S.deg = 0; S.dir = 1; } }
    else { if (Math.floor(S.deg / 360) !== Math.floor(before / 360)){ L.stats.turns++; if (FEEL.note('clk', {i: 2}, .4)) L.stats.sounds++; }
      const lk = LK(), P0 = pose(before), P1 = pose(S.deg); if (+lk.walkers && P0 && P1 && P1[lk.trace] && P1[lk.trace][1] > V.ymax - (V.ymax - Math.min(...S.cy.path.map(p => p[1]))) * .12) S.ground += (P1[lk.trace][0] - P0[lk.trace][0]) * V.k; }
    draw(); raf = requestAnimationFrame(step); };
  raf = requestAnimationFrame(step);
}
L.play = play;

// ------------------------------------------------------------------ controls
document.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.lk){ if (b.dataset.lk === S.id) return; S.id = b.dataset.lk; S.deg = 0; S.held = null; hideHold(); recycle(); FEEL.play('tab'); renderAll(); $(`[data-lk="${S.id}"]`).focus(); say(`${LK().name}: ${LK().about}.`); return; }
  if (b.dataset.brk != null){ const [label, ops] = BREAKS[S.id][+b.dataset.brk]; propose(ops(), label); return; }
  const a = b.dataset.act; if (a === 'play') play(!S.playing); if (a === 'undo') undo(); if (a === 'download') download(); });
document.addEventListener('change', e => { const t = e.target;
  if (t.matches('[data-j]')){ const j = R.joints.find(r => r.linkage === S.id && r.joint === t.dataset.j); if (!j || !isFinite(+t.value)) return; propose([{op: 'replace', table: 'joints', old: j, row: Object.assign({}, j, {[t.dataset.k]: r2(+t.value)})}], `Set joint ${j.joint} ${t.dataset.k} to ${r2(+t.value)}`); }
  if (t.matches('[data-gate]')){ S.gate = t.checked; FEEL.play('toggle', {on: S.gate}); $('.lk-gate b').textContent = S.gate ? 'Gate on' : 'Gate off'; say(S.gate ? 'Gate on.' : 'Gate off: a machine that locks will be built anyway.'); renderAll(); } });
$('[data-speed]').addEventListener('input', e => { $('[data-speedout]').textContent = e.target.value + ' rpm'; });
document.addEventListener('keydown', e => { const g = e.target.closest && e.target.closest('[role=radiogroup]'); if (g && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)){ e.preventDefault(); const bs = $$('[role=radio]', g), i = bs.indexOf(e.target); bs[(i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1) + bs.length) % bs.length].click(); }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey){ e.preventDefault(); undo(); } });
function undo(){ const b = S.batches.slice().reverse().find(x => x.status === 'admitted' && !x.undone); if (!b){ FEEL.play('bonk'); say('Nothing to undo.'); return; }
  const inv = b.ops.slice().reverse().map(o => o.op === 'add' ? {op: 'remove', table: o.table, row: o.row} : o.op === 'remove' ? {op: 'add', table: o.table, row: o.row} : {op: 'replace', table: o.table, old: o.row, row: o.old});
  const g = S.gate; S.gate = false; const u = propose(inv, `Undo #${b.id} (the opposite rows)`, {undo: true, quiet: true}); S.gate = g; b.undone = true; if (u) u.undone = true; FEEL.play('unsnap'); }
function download(){ const lines = []; Object.keys(COLS).forEach(t => { lines.push('# ' + t, COLS[t].join(',')); R[t].forEach(r => lines.push(csvLine(t, r).slice(t.length + 1))); lines.push(''); });
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([lines.join('\n')], {type: 'text/csv'})); a.download = 'linkage-rows.csv'; document.body.append(a); a.click(); a.remove(); FEEL.play('done'); say('Downloaded every table as CSV rows.'); L.lastDownload = lines.join('\n'); }
window.addEventListener('resize', () => { clearTimeout(L.rz); L.rz = setTimeout(draw, 120); });

recycle(); renderAll();
if (!FEEL.calm()) setTimeout(() => play(true), 400);
})();
