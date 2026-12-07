// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Playbook: one attacking move on two clocks. Tuesday's chalkboard plan and Sunday's tracking are both rows of
// frames.csv (clock, tick, player, x, y); "tick" is match time, which both clocks share, and clocks.csv says when each
// clock's rows were recorded. The pitch shows either clock, or both: the match in colour, the plan as chalk ghosts
// with a line from each player to where Tuesday wanted them. Pitch control is the nearest-player split of the grass.
// Every change is a batch of frames rows; Playbook.check runs rules.csv over it before it reaches the rows, and a held
// batch leaves the rows as they were. While you drag, the gate checks the change you would make.
// Sound is Studio's own (feel.js, off until turned on); less motion (FEEL.calm) stops the move playing by itself.
'use strict';
(function(){
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const G = window.Playbook, COLS = window.PB_COLS, NS = 'http://www.w3.org/2000/svg';
const R = JSON.parse(JSON.stringify(window.PB_ROWS));
const S = {gate: true, tick: 0, view: 'both', playing: false, sel: null, nudge: [0, 0], drag: null, preview: null,
           batches: [], held: null, n: 0, control: true, trails: true};
const P = window.PB = {R, S, stats: {kicks: 0, frames: 0}};
let I = G.index(R), probs = G.problems(R, I);
const say = t => { P.lastSaid = t; if (FEEL.announce) FEEL.announce(t); };
const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (parent) parent.appendChild(e); return e; };
const h = (tag, attrs, text) => { const e = document.createElement(tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (text != null) e.textContent = text; return e; };
const stamp = () => new Date().toISOString().slice(0, 19).replace('T', ' ');
const TEAMS = () => R.teams;
const teamOf = p => (I.players[p] || {}).team, colorOf = p => (I.teams[teamOf(p)] || {color: '#888'}).color;
const nameOf = p => G.nameOf(I, p);
const short = p => I.players[p] ? (I.teams[teamOf(p)].name.slice(0, 1) + I.players[p].number) : p;
const VIEWS = {plan: 'Tuesday chalkboard', actual: 'Sunday tracking', both: 'Both clocks'};
const editClock = () => S.view === 'actual' ? 'actual' : 'plan';
const pos = (clock, p, t) => ((I.at[clock] || {})[p] || {})[t];
const at = (clock, p) => G.posAt(I, clock, p, S.ft == null ? S.tick : S.ft);   // where the playhead is, between ticks while playing
const maxTick = () => Math.max(I.ticks.plan || 0, I.ticks.actual || 0);
const reindex = () => { I = G.index(R); probs = G.problems(R, I); };

// ------------------------------------------------------------------ rows: propose, admit or hold
const csvCell = v => /[",\n]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : v;
const csvLine = (t, r) => t + ',' + COLS[t].map(c => csvCell(r[c])).join(',');
const opLines = ops => ops.flatMap(o => [o.old ? '− ' + csvLine(o.table, o.old) : null, o.row ? '+ ' + csvLine(o.table, o.row) : null].filter(Boolean));
function propose(ops, label, opts){
  if (!ops.length){ FEEL.play('bonk'); say('That changes no rows.'); return null; }
  const c = G.check(R, ops), held = c.held.length && S.gate;
  const b = {id: ++S.n, at: stamp(), label, ops, status: held ? 'held' : 'admitted', problems: c.held.concat(c.added.filter(p => p.severity !== 'hold')).map(p => p.text),
             holds: c.held.length, undo: !!(opts && opts.undo)};
  S.batches.push(b);
  if (held){
    S.held = {problems: c.held, ops, rows: c.rows}; FEEL.play('refuse'); showHold(b);
    say(`Held: ${c.held[0].text}${c.held.length > 1 ? ` (and ${c.held.length - 1} more)` : ''}. The rows are unchanged.`);
  } else {
    R.frames = c.rows.frames; reindex(); S.held = null; hideHold();
    if (!(opts && opts.quiet)) FEEL.play(c.held.length ? 'bonk' : 'snap');
    say(c.held.length ? `Gate off, so it went in: ${c.held[0].text}.` : `${label}: ${ops.length} frame row${ops.length === 1 ? '' : 's'} rewritten${c.added.length ? `; noticed: ${c.added[0].text}` : ', every rule still holds'}.`);
    const who = (ops[0].row || ops[0].old).player; pulseAt(who);
  }
  S.nudge = [0, 0]; setPreview(); renderAll(); return b;
}
P.propose = propose;
function setPreview(player, dx, dy){
  const pv = $('.pb-preview');
  if (!player || (!dx && !dy)){ S.preview = null; pv.textContent = ''; pv.className = 'pb-preview'; return; }
  const clock = editClock(), ops = G.brush(R, clock, player, S.tick, dx, dy), c = G.check(R, ops);
  S.preview = {player, clock, ops, check: c, dx, dy, tick: S.tick};
  const bad = c.held.length > 0; pv.className = 'pb-preview ' + (bad ? 'bad' : 'good');
  pv.textContent = bad ? `Would be held: ${c.held[0].text}${c.held.length > 1 ? ` (+${c.held.length - 1} more)` : ''}`
    : `${nameOf(player)} moved ${Math.round(Math.hypot(dx, dy) * 10) / 10} m around ${secs(S.tick)}: passes every rule${c.added.length ? ` (noticed: ${c.added[0].text})` : ''}.`;
}
const secs = t => (t * I.dt).toFixed(1) + ' s';

// ------------------------------------------------------------------ the pitch
const svg = $('.pb-pitch');
let ctlCanvas = null;
function drawPitch(){
  const L = I.L, W = I.W, chalk = S.view === 'plan';
  svg.classList.toggle('chalk', chalk);
  svg.textContent = '';
  el('title', {id: 'pb-ptitle'}, svg).textContent = `The pitch at ${secs(S.tick)}, ${VIEWS[S.view]}; ${I.teams[R.teams[0].team].name} attack to the right`;
  const defs = el('defs', {}, svg), mk = el('marker', {id: 'pb-arrow', viewBox: '0 0 10 10', refX: 8, refY: 5, markerWidth: 4, markerHeight: 4, orient: 'auto-start-reverse'}, defs);
  el('path', {d: 'M0,0 L10,5 L0,10 z', fill: '#fff'}, mk);
  el('rect', {class: 'grass', x: -4, y: -4, width: L + 8, height: W + 8, rx: 2}, svg);
  if (!chalk) for (let i = 0; i < 10; i += 2) el('rect', {class: 'stripe', x: i * L / 10, y: 0, width: L / 10, height: W}, svg);
  // pitch control: the nearest-player split, from the clock on show (the match when both)
  if (S.control){
    const clock = S.view === 'plan' ? 'plan' : 'actual', ctl = G.control(I, clock, S.ft == null ? S.tick : S.ft, 0.5);
    ctlCanvas = ctlCanvas || document.createElement('canvas'); ctlCanvas.width = ctl.cols; ctlCanvas.height = ctl.rows;
    const g = ctlCanvas.getContext('2d'), img = g.createImageData(ctl.cols, ctl.rows);
    const rgb = R.teams.map(t => [1, 3, 5].map(i => parseInt(t.color.slice(i, i + 2), 16)));
    for (let i = 0; i < ctl.cells.length; i++){ const c = rgb[ctl.cells[i] - 1]; if (!c) continue; img.data.set([c[0], c[1], c[2], 255], i * 4); }
    g.putImageData(img, 0, 0);
    el('image', {class: 'ctl', href: ctlCanvas.toDataURL(), x: 0, y: 0, width: L, height: W, preserveAspectRatio: 'none'}, svg);
    // the frontier: cells whose neighbour belongs to the other team, drawn crisp over the soft wash
    const edge = g.createImageData(ctl.cols, ctl.rows), C = ctl.cols;
    for (let j = 0; j < ctl.rows; j++) for (let i = 0; i < C; i++){ const k = j * C + i, v = ctl.cells[k];
      if ((i + 1 < C && ctl.cells[k + 1] !== v) || (j + 1 < ctl.rows && ctl.cells[k + C] !== v)) edge.data.set([255, 255, 255, 150], k * 4); }
    g.putImageData(edge, 0, 0);
    el('image', {class: 'ctledge', href: ctlCanvas.toDataURL(), x: 0, y: 0, width: L, height: W, preserveAspectRatio: 'none'}, svg);
    S.share = ctl.share;
  }
  // markings
  const ln = (d) => el('path', {class: 'line', d}, svg);
  ln(`M0,0H${L}V${W}H0Z M${L / 2},0V${W}`);
  el('circle', {class: 'line', cx: L / 2, cy: W / 2, r: 9.15}, svg);
  [0, L].forEach(x0 => { const s = x0 ? -1 : 1;
    ln(`M${x0},${W / 2 - 20.16}h${s * 16.5}v40.32h${-s * 16.5} M${x0},${W / 2 - 9.16}h${s * 5.5}v18.32h${-s * 5.5}`);
    el('path', {class: 'line', d: `M${x0 + s * 16.5},${W / 2 - 7.3} A9.15,9.15 0 0 ${x0 ? 0 : 1} ${x0 + s * 16.5},${W / 2 + 7.3}`}, svg);
    el('circle', {cx: x0 + s * 11, cy: W / 2, r: .3, fill: 'rgba(255,255,255,.85)'}, svg); });
  const t = S.tick;
  // trails
  if (S.trails){
    const clocks = S.view === 'both' ? ['plan', 'actual'] : [S.view];
    clocks.forEach(clock => Object.keys(I.players).forEach(p => {
      const ts = (I.at[clock] || {})[p]; if (!ts) return; const pts = [];
      for (let k = 0; k <= t; k++) if (ts[k]) pts.push(ts[k].x.toFixed(2) + ',' + ts[k].y.toFixed(2));
      const hd = at(clock, p); if (hd && S.ft != null) pts.push(hd.x.toFixed(2) + ',' + hd.y.toFixed(2));
      if (pts.length < 2) return;
      const attackers = teamOf(p) === R.teams[0].team;
      el('polyline', {class: 'trail ' + clock + (attackers || S.sel === p ? '' : ' dim'), points: pts.join(' '),
        stroke: chalk || clock === 'plan' ? '#f1f1e8' : colorOf(p)}, svg);
    }));
  }
  // the ball's pass, if one is in the air
  const clockShown = S.view === 'plan' ? 'plan' : 'actual';
  const ps = G.passes(R, I, clockShown).find(x => t > x.release && t < x.receive);
  if (ps){ const a = pos(clockShown, ps.from, ps.release), b = pos(clockShown, ps.to, ps.receive);
    if (a && b) el('line', {class: 'passline', x1: a.x, y1: a.y, x2: b.x, y2: b.y}, svg); }
  // lane flags for this pass
  probs.filter(x => x.rule && x.blocker && x.clock === clockShown && ps && x.tick === ps.release).forEach(x => {
    const a = pos(clockShown, ps.from, ps.release), b = pos(clockShown, ps.to, ps.receive), q = pos(clockShown, x.blocker, t);
    if (a && b) el('line', {class: 'lane', x1: a.x, y1: a.y, x2: b.x, y2: b.y}, svg);
    if (q) el('circle', {class: 'blocker', cx: q.x, cy: q.y, r: 2.6}, svg);
  });
  // drift lines and chalk ghosts (both)
  if (S.view === 'both') Object.keys(I.players).forEach(p => {
    const a = at('actual', p), q = at('plan', p); if (!a || !q) return;
    if (Math.hypot(a.x - q.x, a.y - q.y) > .6) el('line', {class: 'drift', x1: q.x, y1: q.y, x2: a.x, y2: a.y}, svg);
    el('circle', {class: 'ghost', cx: q.x, cy: q.y, r: 1.25}, svg);
  });
  // a held batch keeps its picture: where the rows would have put the player, with ✕ at each broken frame
  const hv = S.preview ? {rows: S.preview.check.rows, held: S.preview.check.held, player: S.preview.player, clock: S.preview.clock, bad: S.preview.check.held.length > 0}
    : S.held ? {rows: S.held.rows, held: S.held.problems, player: (S.held.ops[0].row || {}).player, clock: (S.held.ops[0].row || {}).clock, bad: true} : null;
  if (hv && hv.player){
    const J = G.index(hv.rows), ts = (J.at[hv.clock] || {})[hv.player] || {}, pts = [];
    for (let k = 0; k <= maxTick(); k++) if (ts[k]) pts.push(ts[k].x.toFixed(2) + ',' + ts[k].y.toFixed(2));
    el('polyline', {class: 'pv ' + (hv.bad ? 'bad' : 'good'), points: pts.join(' ')}, svg);
    if (ts[t]) el('circle', {class: 'pvdot ' + (hv.bad ? 'bad' : 'good'), cx: ts[t].x, cy: ts[t].y, r: 1.1}, svg);
    hv.held.slice(0, 12).forEach(x => { const f = ts[x.tick]; if (!f) return;
      el('path', {class: 'x', d: `M${f.x - .9},${f.y - .9}l1.8,1.8m0,-1.8l-1.8,1.8`}, svg); });
  }
  // the players on show
  const shown = S.view === 'plan' ? 'plan' : 'actual';
  Object.keys(I.players).forEach(p => {
    const f = at(shown, p); if (!f) return;
    const g = el('g', {class: 'pl' + (S.sel === p ? ' sel' : ''), 'data-p': p, transform: `translate(${f.x.toFixed(2)},${f.y.toFixed(2)})`}, svg);
    el('title', {}, g).textContent = `${nameOf(p)}, ${VIEWS[shown]}`;
    if (S.sel === p) el('circle', {class: 'ring', r: 2.3}, g);
    if (chalk){
      if (teamOf(p) === R.teams[0].team) el('path', {class: 'chalkmark', d: 'M-1.1,-1.1L1.1,1.1M1.1,-1.1L-1.1,1.1'}, g);
      else el('circle', {class: 'chalkmark o', r: 1.15}, g);
      el('circle', {r: 1.9, fill: 'transparent'}, g);
      el('text', {class: 'chalktext', y: 3}, g).textContent = I.players[p].number;
    } else {
      el('circle', {class: 'body', r: 1.55, fill: colorOf(p)}, g);
      el('text', {}, g).textContent = I.players[p].number;
    }
  });
  const ball = at(shown, 'ball');
  if (ball) el('circle', {class: 'ball', cx: ball.x, cy: ball.y, r: .65}, svg);
  pulses.forEach(q => { const f = at(shown, q); if (f) el('circle', {class: 'pulse', cx: f.x, cy: f.y, r: 1.2}, svg); }); pulses = [];
  P.stats.frames++;
}
let pulses = [];
function pulseAt(p){ if (!FEEL.calm()) pulses.push(p); }

function renderShare(){
  const w = $('.pb-share'); w.textContent = '';
  if (!S.control){ return; }
  const [a, b] = R.teams, clocks = S.view === 'both' ? ['plan', 'actual'] : [S.view];
  clocks.forEach(c => { const sh = c === (S.view === 'plan' ? 'plan' : 'actual') && S.share != null ? S.share : G.control(I, c, S.tick, 1).share;
    const sp = h('span', {}, `${I.clocks[c].name}: ${a.name} reach ${Math.round(sh * 100)}% of the pitch first`);
    const bar = h('span', {class: 'bar', style: `--c1:${a.color};--c2:${b.color}`}), i = h('i', {style: `width:${(sh * 100).toFixed(1)}%`});
    bar.append(i); sp.append(bar); w.append(sp); });
}

// ------------------------------------------------------------------ side panels
function renderMove(){
  const s = $('[data-mplayer]');
  if (!s.options.length) Object.keys(I.players).forEach(p => s.append(h('option', {value: p}, nameOf(p))));
  if (S.sel) s.value = S.sel;
  $('[data-mout]').textContent = `${S.nudge[0] >= 0 ? '+' : ''}${S.nudge[0]}, ${S.nudge[1] >= 0 ? '+' : ''}${S.nudge[1]} m`;
  $('[data-act=propose]').disabled = !S.preview;
}
function renderProps(){ const w = $('.pb-props'); w.textContent = '';
  R.proposals.forEach(p => { const b = h('button', {type: 'button', 'data-prop': p.batch}, p.label);
    b.append(h('small', {class: 'pb-clk'}, ` (${I.clocks[p.clock].name})`)); w.append(b); }); }
function showHold(b){ const hc = $('.pb-holdcard'); hc.hidden = false; hc.textContent = '';
  const ul = h('ul'); b.problems.filter((x, i) => i < 5).forEach(x => ul.append(h('li', {}, x)));
  hc.append(h('h3', {}, `Held by the gate: ${b.label}`), ul, h('p', {style: 'margin:6px 0 0'}, `The rows are unchanged. The amber path on the pitch is where this batch would have put ${nameOf((b.ops[0].row || b.ops[0].old).player)}; each ✕ is a frame that breaks a rule.`));
  hc.classList.remove('pb-shake'); void hc.offsetWidth; if (!FEEL.calm()) hc.classList.add('pb-shake'); }
function hideHold(){ $('.pb-holdcard').hidden = true; }
function renderOpen(){ const o = $('.pb-open'), open = probs.filter(x => x.severity === 'hold'); o.hidden = !open.length; if (!open.length) return; o.textContent = '';
  const ul = h('ul'); open.slice(0, 5).forEach(x => ul.append(h('li', {}, x.text)));
  o.append(h('b', {}, `${open.length} rule${open.length === 1 ? '' : 's'} broken in the rows right now (the gate was off):`), ul); }
function renderFlags(){ const ul = $('.pb-flags'); ul.textContent = '';
  const fl = probs.filter(x => x.severity === 'flag');
  if (!fl.length){ ul.append(h('li', {}, 'Nothing: every pass lane is open and every carrier has the ball.')); return; }
  fl.forEach(x => { const li = h('li'), b = h('button', {type: 'button', 'data-flag': x.clock + '|' + x.tick}, x.text); li.append(b); ul.append(li); }); }
function renderDrift(){
  const w = $('.pb-driftlist'); w.textContent = '';
  const N = maxTick(), rows = Object.keys(I.players).map(p => {
    const d = []; for (let k = 0; k <= N; k++){ const a = pos('actual', p, k), q = pos('plan', p, k); d.push(a && q ? Math.hypot(a.x - q.x, a.y - q.y) : 0); }
    return {p, d, now: d[S.tick] || 0, peak: Math.max(...d)}; }).sort((a, b) => b.peak - a.peak);
  const top = Math.max(4, ...rows.map(r => r.peak));
  rows.filter(r => r.peak >= 0.5 || r.p === S.sel).slice(0, 12).forEach(r => {
    const b = h('button', {type: 'button', role: 'listitem', 'data-sel': r.p, class: S.sel === r.p ? 'sel' : '', title: `${nameOf(r.p)}: up to ${r.peak.toFixed(1)} m from the plan`});
    const lab = h('span'); const dot = h('i', {style: `--c:${colorOf(r.p)}`}); lab.append(dot, document.createTextNode(`${short(r.p)} ${I.players[r.p].role}`));
    const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', `0 0 ${N} 22`); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('aria-hidden', 'true');
    const y = v => 21 - v / top * 19, pts = r.d.map((v, k) => `${k},${y(v).toFixed(2)}`).join(' ');
    el('polygon', {class: 'area', points: `0,21 ${pts} ${N},21`, fill: colorOf(r.p)}, s);
    el('polyline', {class: 'sp', points: pts, stroke: colorOf(r.p), 'vector-effect': 'non-scaling-stroke'}, s);
    el('line', {class: 'now', x1: S.tick, x2: S.tick, y1: 0, y2: 22, 'vector-effect': 'non-scaling-stroke'}, s);
    b.append(lab, s, h('span', {class: 'm'}, r.now.toFixed(1) + ' m')); w.append(b); });
}
function renderLedger(){ const ol = $('.pb-batches'); ol.textContent = '';
  S.batches.slice().reverse().slice(0, 60).forEach((b, i) => { const li = h('li'); if (i === 0 && !b.seen){ li.className = 'new'; b.seen = 1; }
    li.append(document.createTextNode(`#${b.id} · written ${b.at}`), h('span', {class: 'st ' + (b.status === 'held' ? 'held' : 'ok')}, b.status), document.createTextNode(b.label));
    const ls = opLines(b.ops); li.append(h('code', {}, ls.slice(0, 6).join('\n') + (ls.length > 6 ? `\n… ${ls.length - 6} more` : '') + (b.problems.length ? '\n! ' + b.problems[0] : '')));
    ol.append(li); });
  if (!S.batches.length) ol.append(h('li', {}, 'Nothing yet: both clocks are the rows as shipped. A change here is stamped with the time it was written, which is neither of the match clocks.')); }
function renderHead(){
  $('[data-clock]').textContent = secs(S.tick); $('[data-tick]').value = S.tick; $('[data-tick]').max = maxTick();
  $('[data-tick]').setAttribute('aria-valuetext', `${secs(S.tick)} of ${secs(maxTick())}`);
  $$('[data-view]').forEach(b => b.setAttribute('aria-checked', String(b.dataset.view === S.view)));
  $('[data-viewname]').textContent = VIEWS[S.view];
  $('[data-viewabout]').textContent = S.view === 'both' ? `the match in colour, ${I.clocks.plan.name.toLowerCase()} as chalk rings; a yellow dash joins each player to where Tuesday wanted them`
    : `${I.clocks[S.view].about}, recorded ${I.clocks[S.view].recorded_at.replace('T', ' ')}`;
}
function renderFrame(){ drawPitch(); renderShare(); renderHead(); $$('.pb-driftlist line.now').forEach(l => { l.setAttribute('x1', S.tick); l.setAttribute('x2', S.tick); }); }
function renderAll(){ drawPitch(); renderShare(); renderHead(); renderMove(); renderOpen(); renderFlags(); renderDrift(); renderLedger(); }
P.renderAll = renderAll;

// ------------------------------------------------------------------ drag a player
function svgPt(e){ const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(svg.getScreenCTM().inverse()); return [q.x, q.y]; }
svg.addEventListener('pointerdown', e => { const g = e.target.closest('g.pl'); S.held = null; hideHold();
  if (!g){ return; }
  if (S.playing) play(false);
  const [x, y] = svgPt(e); S.sel = g.dataset.p; S.drag = {x0: x, y0: y, dx: 0, dy: 0}; S.nudge = [0, 0];
  svg.setPointerCapture && svg.setPointerCapture(e.pointerId); FEEL.play('tap'); renderAll(); });
svg.addEventListener('pointermove', e => { if (!S.drag) return;
  const [x, y] = svgPt(e), dx = Math.round((x - S.drag.x0) * 2) / 2, dy = Math.round((y - S.drag.y0) * 2) / 2;
  if (dx === S.drag.dx && dy === S.drag.dy) return;
  S.drag.dx = dx; S.drag.dy = dy; const wasBad = S.preview && S.preview.check.held.length;
  setPreview(S.sel, dx, dy); const bad = S.preview && S.preview.check.held.length;
  if (bad && !wasBad) FEEL.play('bonk'); else FEEL.play('tick');
  drawPitch(); renderMove(); });
function endDrag(){ if (!S.drag) return; const d = S.drag; S.drag = null;
  if (S.preview && (d.dx || d.dy)){ const pv = S.preview; propose(pv.ops, `${nameOf(pv.player)} moved ${Math.round(Math.hypot(pv.dx, pv.dy) * 10) / 10} m around ${secs(pv.tick)} (${I.clocks[pv.clock].name})`); }
  else { setPreview(); renderAll(); } }
svg.addEventListener('pointerup', endDrag); svg.addEventListener('pointercancel', endDrag);
svg.addEventListener('keydown', e => {
  const k = e.key, step = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[k];
  if (step && S.sel){ e.preventDefault(); nudge(step); return; }
  if (k === 'Enter' && S.preview){ e.preventDefault(); $('[data-act=propose]').click(); return; }
  if (k === ' '){ e.preventDefault(); play(!S.playing); return; }
  if (k === '[' || k === ']'){ e.preventDefault(); seek(S.tick + (k === ']' ? 1 : -1)); } });
function nudge(st){ if (!S.sel) S.sel = $('[data-mplayer]').value; S.nudge = [S.nudge[0] + st[0], S.nudge[1] + st[1]];
  setPreview(S.sel, S.nudge[0], S.nudge[1]); FEEL.play(S.preview && S.preview.check.held.length ? 'bonk' : 'tick'); drawPitch(); renderMove(); }

// ------------------------------------------------------------------ the match clock
let raf = 0, last = 0, acc = 0;
function seek(t){ const n = Math.max(0, Math.min(maxTick(), t)); if (n === S.tick) return; const was = S.tick; S.tick = n; sounds(was, n); renderFrame(); }
function sounds(was, now){
  if (now !== was + 1) return;
  const c = S.view === 'plan' ? 'plan' : 'actual';
  G.passes(R, I, c).forEach(ps => { if (ps.release === now){ if (FEEL.note('clack', {}, .4)) P.stats.kicks++; }
    if (ps.receive === now) FEEL.note('clk', {i: 3}, .3); });
  if (probs.some(x => x.severity === 'flag' && x.blocker && x.clock === c && x.tick === now)) FEEL.play('bonk');
}
function play(on){
  S.playing = on; if (!on) S.ft = null; const b = $('[data-act=play]'); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '❚❚ Pause' : '▶ Play the move';
  cancelAnimationFrame(raf); if (!on) return;
  if (S.tick >= maxTick()) S.tick = 0; FEEL.play('start'); last = performance.now(); acc = 0;
  const step = now => { acc += now - last; last = now;
    const per = I.dt * 1000;
    while (acc >= per){ acc -= per; S.ft = null; seek(S.tick + 1); }
    S.ft = S.tick < maxTick() ? S.tick + acc / per : null; drawPitch();
    if (S.tick >= maxTick()){ S.ft = null; play(false); renderFrame(); FEEL.play('done'); renderDrift(); say(`The move has played: ${I.clocks[S.view === 'plan' ? 'plan' : 'actual'].name}.`); return; }
    raf = requestAnimationFrame(step); };
  raf = requestAnimationFrame(step);
}
P.play = play; P.seek = seek;

// ------------------------------------------------------------------ controls
document.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.prop){ const p = R.proposals.find(x => x.batch === b.dataset.prop); S.sel = p.player;
    propose(G.shift(R, p.clock, p.player, p.from_tick, p.to_tick, p.dx, p.dy), p.label); return; }
  if (b.dataset.nudge){ nudge(b.dataset.nudge.split(',').map(Number)); return; }
  if (b.dataset.view){ S.view = b.dataset.view; S.preview = null; S.held = null; hideHold(); S.nudge = [0, 0]; setPreview(); FEEL.play('tab'); renderAll();
    say(`${VIEWS[S.view]}.`); return; }
  if (b.dataset.flag){ const [c, t] = b.dataset.flag.split('|'); S.view = c; if (S.playing) play(false); S.tick = Math.min(maxTick(), +t + 1); FEEL.play('wave'); renderAll(); say(b.textContent); return; }
  if (b.dataset.sel){ S.sel = S.sel === b.dataset.sel ? null : b.dataset.sel; FEEL.play('tap'); renderAll(); return; }
  const a = b.dataset.act;
  if (a === 'play') play(!S.playing);
  if (a === 'propose' && S.preview){ const pv = S.preview; propose(pv.ops, `${nameOf(pv.player)} moved ${Math.round(Math.hypot(pv.dx, pv.dy) * 10) / 10} m around ${secs(pv.tick)} (${I.clocks[pv.clock].name})`); }
  if (a === 'undo') undo();
  if (a === 'download') download(); });
document.addEventListener('change', e => { const t = e.target;
  if (t.matches('[data-mplayer]')){ S.sel = t.value; S.nudge = [0, 0]; setPreview(); FEEL.play('tap'); renderAll(); }
  if (t.matches('[data-control]')){ S.control = t.checked; FEEL.play('toggle', {on: t.checked}); renderAll(); }
  if (t.matches('[data-trails]')){ S.trails = t.checked; FEEL.play('toggle', {on: t.checked}); renderAll(); }
  if (t.matches('[data-gate]')){ S.gate = t.checked; FEEL.play('toggle', {on: S.gate}); $('.pb-gate b').textContent = S.gate ? 'Gate on' : 'Gate off';
    say(S.gate ? 'Gate on: a change that breaks a rule is held.' : 'Gate off: every change goes straight into the rows, broken or not.'); renderAll(); } });
$('[data-tick]').addEventListener('input', e => { if (S.playing) play(false); const was = S.tick; S.tick = +e.target.value; if (S.tick !== was) FEEL.play('tick'); S.preview = null; setPreview(); renderFrame(); renderDrift(); });
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey){ e.preventDefault(); undo(); } });
function undo(){ const b = S.batches.slice().reverse().find(x => x.status === 'admitted' && !x.undone); if (!b){ FEEL.play('bonk'); say('Nothing to undo.'); return; }
  const g = S.gate; S.gate = false; const u = propose(G.invert(b.ops), `Undo #${b.id} (the opposite rows)`, {undo: true, quiet: true}); S.gate = g;
  b.undone = true; if (u) u.undone = true; FEEL.play('unsnap'); }
function download(){ const lines = []; Object.keys(COLS).forEach(t => { lines.push('# ' + t, COLS[t].join(',')); R[t].forEach(r => lines.push(COLS[t].map(c => csvCell(r[c])).join(','))); lines.push(''); });
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([lines.join('\n')], {type: 'text/csv'})); a.download = 'playbook-rows.csv'; document.body.append(a); a.click(); a.remove();
  FEEL.play('done'); say('Downloaded every table as CSV rows.'); P.lastDownload = lines.join('\n'); }

renderProps(); renderAll();
// first open: the move plays once on both clocks (unless less motion is on), then stops
if (!FEEL.calm()) setTimeout(() => play(true), 500); else { S.tick = 23; renderAll(); }
})();
