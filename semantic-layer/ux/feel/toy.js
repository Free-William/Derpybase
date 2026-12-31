// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The music toy: a step mixer whose music is rows. toy_notes.csv says which player hits which pad at which step and
// how hard; toy_pads.csv says what each pad is (its player, its instrument, its pitch, where it sits on the map);
// toy_patterns.csv names each beat with its tempo and length. Nothing here is the health plan's data.
//
// The same rows are drawn two ways. As a mixer: a step grid per pad, with a mute and a level per player, a tempo and
// a choice of beat. As a flow: FlowCore (the Flows tab's own grammar) reads a note as "a player is at a pad at a
// step", so pads are nodes, a player's moves between pads are links as wide as how often they happen, and each player
// is a dot that travels to its next pad and sounds it on arrival. Editing a cell edits a row, and both redraw.
(function(){
'use strict';
const FEEL = window.FEEL, R = window.FEEL_ROWS || {}, FC = window.FlowCore;
if (!FEEL || !FC || !(R.toy_pads || []).length || !(R.toy_patterns || []).length) return;
const $ = (s, el) => (el || document).querySelector(s), $$ = (s, el) => [...(el || document).querySelectorAll(s)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const PADS = R.toy_pads.map((r, i) => ({pad: r.pad, player: r.player, label: r.label, voice: r.voice, hz: +r.hz, x: +r.x, y: +r.y, i}));
const PAD = {}; PADS.forEach(p => { PAD[p.pad] = p; });
const PLAYERS = [...new Set(PADS.map(p => p.player))];
const COL = ['#4b3fd1', '#b3470a', '#2f6b5a', '#a3327e']; // one per player, each 4.5:1 or better on white
const colOf = pl => COL[PLAYERS.indexOf(pl) % COL.length];
const PATS = R.toy_patterns.map(r => ({id: r.pattern, name: r.name, bpm: +r.bpm, steps: +r.steps}));
const shipped = id => (R.toy_notes || []).filter(r => r.pattern === id).map(r => ({player: r.player, pad: r.pad, step: +r.step, velocity: +r.velocity}));
const T = FEEL.toy = {open: false, playing: false, pattern: PATS[0].id, bpm: PATS[0].bpm, rows: {}, step: -1, stepAt: 0, mute: {}, level: {}, fired: 0, pads: PADS, players: PLAYERS, patterns: PATS};
PATS.forEach(p => { T.rows[p.id] = shipped(p.id); }); PLAYERS.forEach(p => { T.mute[p] = false; T.level[p] = .8; });
const pat = () => PATS.find(p => p.id === T.pattern), rows = () => T.rows[T.pattern];
const stepMs = () => 60000 / T.bpm / 4;

// ------------------------------------------------------------------ the rows as a flow (FlowCore: an entity is at a node at a time, with a weight)
const day = k => new Date(Date.UTC(2000, 0, 1 + k)).toISOString().slice(0, 10); // FlowCore's clock is days: step k is day k
function flow(){
  const nodes = PADS.map(p => ({id: p.pad, label: p.label, values: [p.pad]}));
  const claims = rows().map((r, i) => ({status: 'note', member_key: r.player, pad: r.pad, svc: day(r.step), paid: r.velocity, payer: r.player, chain: 'n' + String(i).padStart(4, '0')}));
  const V = FC.visits(claims, nodes, 'pad'), G = FC.graph(V, 'visits'), links = Object.values(G.links).map(l => Object.assign({}, l));
  // a beat repeats, so each player's last pad leads back to its first: the one link FlowCore can't know about
  for (const vs of Object.values(V.byMember)){ const a = vs[vs.length - 1].node, b = vs[0].node; if (a === b) continue; const k = a + '>' + b, had = links.find(l => l.key === k); if (had) had.w++; else links.push({key: k, a, b, w: 1, loop: true}); }
  const hits = {}; rows().forEach(r => { hits[r.pad] = (hits[r.pad] || 0) + 1; });
  return {V, links, hits};
}
T.flow = flow;
// where a player's dot is at step phase f (0 <= f < steps): at its latest pad, travelling to the next over the step before it sounds
function whereAt(V, player, f, steps){
  const vs = V.byMember[player]; if (!vs || !vs.length) return null;
  const t0 = FC.t(day(0)), w = FC.whereAt(vs, t0 + f * FC.DAY, 1), first = vs[0], last = vs[vs.length - 1], s0 = (FC.t(first.start) - t0) / FC.DAY;
  if (w && w.to) return w;
  if (w && w.visit !== last) return w;
  // before the first note of the bar, or after the last: the player is coming round from its last pad to its first
  const arrive = f < s0 ? s0 : s0 + steps, u = f - (arrive - 1);
  return u > 0 && first.node !== last.node ? {from: last.node, to: first.node, u} : {at: last.node};
}
T.whereAt = (player, f) => whereAt(flow().V, player, f, pat().steps);

// ------------------------------------------------------------------ the panel
const W = 640, H = 380, px = p => 40 + p.x * (W - 80), py = p => 30 + p.y * (H - 70);
const S = (n, a) => { const e = document.createElementNS('http://www.w3.org/2000/svg', n); for (const k in a) e.setAttribute(k, a[k]); return e; };
let host = null, F = null, cells = [], inerted = [];
function build(){
  host = document.createElement('section'); host.id = 'feeltoy'; host.hidden = true; host.setAttribute('aria-label', 'Music toy: a step mixer made of rows');
  host.innerHTML = `<div class="toy-bar"><h2>Music toy</h2><span class="toy-sub">Every beat is rows of notes: a player hits a pad at a step. The same rows are the mixer and the flow.</span>
    <label>Beat <select data-toypat>${PATS.map(p => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join('')}</select></label>
    <button type="button" class="toy-play" data-toyplay aria-pressed="false">▶ Play</button>
    <label>Tempo <input type="number" data-toybpm min="50" max="180" step="1" inputmode="numeric"> <small>bpm</small></label>
    <button type="button" data-toyclear title="Take every note out of this beat">Clear</button><button type="button" data-toyreset title="Put this beat back to the rows it shipped with">Reset</button>
    <button type="button" class="toy-x" data-toyclose aria-label="Close the music toy">Close ✕</button></div>
    <p class="toy-quiet" hidden>Sound is off, so this plays silently. <button type="button" data-toysound>Turn sound on</button></p>
    <div class="toy-main"><figure class="toy-flow"><figcaption>As a flow: a pad is a node, a move between two pads is a link, each player is a dot. <span data-toycount></span></figcaption><svg viewBox="0 0 ${W} ${H}" role="group" aria-label="The beat as a flow between pads"><g class="toy-links"></g><g class="toy-nodes"></g><g class="toy-dots" aria-hidden="true"></g></svg></figure>
    <div class="toy-mix" role="group" aria-label="The beat as a step mixer"></div></div>
    <details class="toy-rows"><summary></summary><div class="toy-table"></div></details>`;
  document.body.appendChild(host);
  host.addEventListener('click', e => { const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.toyplay != null) T.playing ? stop() : start();
    else if (t.dataset.toyclose != null) close();
    else if (t.dataset.toyclear != null){ T.rows[T.pattern] = []; redraw(); say('Cleared: this beat has no notes.'); }
    else if (t.dataset.toyreset != null){ T.rows[T.pattern] = shipped(T.pattern); T.bpm = pat().bpm; redraw(); say('Back to the rows this beat shipped with.'); }
    else if (t.dataset.toysound != null){ FEEL.setSound(true); paint(); }
    else if (t.dataset.step != null) toggle(t.dataset.pad, +t.dataset.step);
    else if (t.dataset.toyhit) hit(t.dataset.toyhit); });
  host.addEventListener('change', e => { const t = e.target;
    if (t.matches('[data-toypat]')){ T.pattern = t.value; T.bpm = pat().bpm; if (T.playing) T.nextStep %= pat().steps; redraw(); say(`Beat: ${pat().name}, ${rows().length} notes at ${T.bpm} beats a minute.`); }
    else if (t.matches('[data-toybpm]')){ T.bpm = Math.max(50, Math.min(180, Math.round(+t.value) || pat().bpm)); t.value = T.bpm; }
    else if (t.matches('[data-toymute]')){ T.mute[t.dataset.toymute] = t.checked; paintMix(); say(t.dataset.toymute + (t.checked ? ' muted.' : ' playing.')); } });
  host.addEventListener('input', e => { const t = e.target; if (t.matches('[data-toylevel]')) T.level[t.dataset.toylevel] = +t.value / 100; });
  host.addEventListener('keydown', e => { if (e.key === 'Escape'){ e.stopPropagation(); close(); }
    const n = e.target.closest && e.target.closest('.toy-node'); if (n && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); hit(n.dataset.pad); } });
  $('svg', host).addEventListener('click', e => { const n = e.target.closest('.toy-node'); if (n) hit(n.dataset.pad); });
}
const say = t => FEEL.announce && FEEL.announce(t);
function hit(pad){ const p = PAD[pad]; FEEL.note(p.voice, {f: p.hz}, .7 * T.level[p.player]); ring(pad); }
function toggle(pad, step){
  const p = PAD[pad], had = rows().some(r => r.pad === pad && r.step === step);
  // one note per player per step: a player can only be at one pad at a time, which is what makes it a flow
  T.rows[T.pattern] = rows().filter(r => !(r.player === p.player && r.step === step));
  if (!had){ T.rows[T.pattern].push({player: p.player, pad, step, velocity: .7}); hit(pad); }
  T.rows[T.pattern].sort((a, b) => a.step - b.step || PAD[a.pad].i - PAD[b.pad].i);
  redraw(); say(`${p.label}, step ${step + 1}: ${had ? 'note removed' : 'note added'}. ${rows().length} notes.`);
}
T.toggle = toggle;
function redraw(){ F = flow(); paint(); drawFlow(); drawMix(); drawRows(); placeDots(); }
function paint(){
  $('[data-toypat]', host).value = T.pattern; $('[data-toybpm]', host).value = T.bpm;
  const b = $('[data-toyplay]', host); b.setAttribute('aria-pressed', T.playing ? 'true' : 'false'); b.textContent = T.playing ? '■ Stop' : '▶ Play';
  $('.toy-quiet', host).hidden = !!FEEL.sound;
}
function drawFlow(){
  const gl = $('.toy-links', host), gn = $('.toy-nodes', host), gd = $('.toy-dots', host); gl.textContent = ''; gn.textContent = ''; gd.textContent = '';
  F.links.forEach(l => { const a = PAD[l.a], b = PAD[l.b], x1 = px(a), y1 = py(a), x2 = px(b), y2 = py(b), dx = x2 - x1, dy = y2 - y1, n = Math.hypot(dx, dy) || 1, k = Math.min(34, n * .22);
    const p = S('path', {d: `M${x1.toFixed(1)},${y1.toFixed(1)} Q${((x1 + x2) / 2 - dy / n * k).toFixed(1)},${((y1 + y2) / 2 + dx / n * k).toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`, class: 'toy-link' + (l.loop ? ' loop' : ''), stroke: colOf(a.player), 'stroke-width': (1.5 + l.w * 2.2).toFixed(1)});
    p.dataset.key = l.key; p.dataset.w = l.w; const t = S('title', {}); t.textContent = `${a.label} to ${b.label}: ${l.w} move${l.w === 1 ? '' : 's'} a bar (${a.player})`; p.appendChild(t); gl.appendChild(p); });
  PADS.forEach(p => { const n = F.hits[p.pad] || 0, g = S('g', {class: 'toy-node' + (n ? '' : ' idle'), transform: `translate(${px(p).toFixed(1)},${py(p).toFixed(1)})`, tabindex: '0', role: 'button', 'aria-label': `${p.player} ${p.label}: ${n} note${n === 1 ? '' : 's'} in this beat. Press to hear it.`});
    g.dataset.pad = p.pad; g.dataset.hits = n; g.appendChild(S('circle', {r: (11 + 3.2 * Math.sqrt(n)).toFixed(1), fill: colOf(p.player)}));
    const t = S('text', {y: (11 + 3.2 * Math.sqrt(n) + 13).toFixed(1), 'text-anchor': 'middle'}); t.textContent = p.label; g.appendChild(t); gn.appendChild(g); });
  PLAYERS.forEach(pl => { const c = S('circle', {r: 6.5, class: 'toy-dot', fill: colOf(pl)}); c.dataset.player = pl; c.style.display = 'none'; gd.appendChild(c); });
  $('[data-toycount]', host).textContent = `${rows().length} notes, ${F.links.length} links.`;
}
function drawMix(){
  const n = pat().steps, on = {}; rows().forEach(r => { on[r.pad + '@' + r.step] = r.velocity; });
  $('.toy-mix', host).innerHTML = PLAYERS.map(pl => `<div class="toy-ch" data-player="${esc(pl)}" style="--pc:${colOf(pl)}"><div class="toy-strip"><b><i></i>${esc(pl)}</b><label><input type="checkbox" data-toymute="${esc(pl)}"${T.mute[pl] ? ' checked' : ''}> Mute</label><label>Level <input type="range" min="0" max="100" value="${Math.round(T.level[pl] * 100)}" data-toylevel="${esc(pl)}" aria-label="${esc(pl)} level"></label></div>${
    PADS.filter(p => p.player === pl).map(p => `<div class="toy-row"><button type="button" class="toy-pad" data-toyhit="${esc(p.pad)}" title="Hear this pad">${esc(p.label)}</button>${
      Array.from({length: n}, (_, k) => `<button type="button" class="toy-cell${k % 4 === 0 ? ' beat' : ''}" data-pad="${esc(p.pad)}" data-step="${k}" aria-pressed="${on[p.pad + '@' + k] ? 'true' : 'false'}" aria-label="${esc(p.label)}, step ${k + 1}"></button>`).join('')}</div>`).join('')}</div>`).join('');
  cells = Array.from({length: n}, (_, k) => $$(`.toy-cell[data-step="${k}"]`, host)); paintMix(); markStep(T.playing ? T.step : -1);
}
function paintMix(){ $$('.toy-ch', host).forEach(c => c.classList.toggle('muted', !!T.mute[c.dataset.player])); }
function drawRows(){
  $('.toy-rows summary', host).textContent = `The rows: ${rows().length} notes in "${pat().name}" (player, pad, step, velocity)`;
  $('.toy-table', host).innerHTML = `<table><thead><tr><th>player</th><th>pad</th><th>step</th><th>velocity</th></tr></thead><tbody>${rows().map(r => `<tr><td>${esc(r.player)}</td><td>${esc(r.pad)}</td><td>${r.step}</td><td>${r.velocity}</td></tr>`).join('')}</tbody></table>`;
}
function markStep(k){ $$('.toy-cell.now', host).forEach(c => c.classList.remove('now')); if (k >= 0 && cells[k]) cells[k].forEach(c => c.classList.add('now')); }
function ring(pad){ const g = $(`.toy-node[data-pad="${pad}"]`, host); if (!g) return; g.classList.add('ring'); clearTimeout(g.__t); g.__t = setTimeout(() => g.classList.remove('ring'), 170); }
function placeDots(){
  if (!host || !F) return; const on = T.playing && T.step >= 0, n = pat().steps;
  let f = on ? T.step + Math.min(.999, (performance.now() - T.stepAt) / stepMs()) : 0; if (FEEL.calm()) f = Math.floor(f); // less motion: a dot is at its pad, it doesn't travel
  $$('.toy-dot', host).forEach(c => { const w = on && !T.mute[c.dataset.player] ? whereAt(F.V, c.dataset.player, f, n) : null; if (!w){ c.style.display = 'none'; return; }
    let x, y; if (w.to){ const a = PAD[w.from], b = PAD[w.to], u = w.u * w.u * (3 - 2 * w.u); x = px(a) + (px(b) - px(a)) * u; y = py(a) + (py(b) - py(a)) * u; } else { x = px(PAD[w.at]); y = py(PAD[w.at]); }
    c.style.display = ''; c.setAttribute('cx', x.toFixed(1)); c.setAttribute('cy', y.toFixed(1)); c.dataset.at = w.to ? '' : w.at; });
}

// ------------------------------------------------------------------ the clock: each step's rows are scheduled a little ahead, so the timing is the audio clock's
let timer = 0, raf = 0;
function fire(step, inMs){
  const at = T.nextAt;
  rows().forEach(r => { if (r.step !== step || T.mute[r.player]) return; const p = PAD[r.pad]; FEEL.note(p.voice, {f: p.hz}, r.velocity * T.level[r.player], inMs / 1000); T.fired++; });
  setTimeout(() => { if (!T.playing) return; T.step = step; T.stepAt = at; markStep(step); rows().forEach(r => { if (r.step === step && !T.mute[r.player]) ring(r.pad); }); }, inMs);
}
function tick(){ const now = performance.now(); const q = $('.toy-quiet', host); if (q.hidden !== !!FEEL.sound) q.hidden = !!FEEL.sound; if (now - T.nextAt > 400) T.nextAt = now + 20; // the tab was asleep: start again from now
  while (T.nextAt - now < 120){ fire(T.nextStep, Math.max(0, T.nextAt - now)); T.nextStep = (T.nextStep + 1) % pat().steps; T.nextAt += stepMs(); } }
function frame(){ if (!T.playing) return; placeDots(); raf = requestAnimationFrame(frame); }
function start(){ if (T.playing) return; T.playing = true; T.step = -1; T.nextStep = 0; T.nextAt = performance.now() + 80; timer = setInterval(tick, 25); tick(); raf = requestAnimationFrame(frame); paint(); say(`Playing ${pat().name}.`); }
function stop(){ if (!T.playing) return; T.playing = false; clearInterval(timer); cancelAnimationFrame(raf); T.step = -1; markStep(-1); placeDots(); paint(); say('Stopped.'); }
T.start = start; T.stop = stop;

// ------------------------------------------------------------------ opening and closing
function fit(){ const h = $('header'); host.style.top = (h ? Math.max(0, Math.round(h.getBoundingClientRect().bottom)) : 0) + 'px'; }
function open(){
  if (!host) build(); if (T.open) return; T.open = true; host.hidden = false; fit(); redraw();
  // everything but the header (its Sound and Feel buttons still work) and this layer's own pieces goes inert
  const keep = []; for (let h = $('header'); h && h !== document.body; h = h.parentElement) keep.push(h);
  inerted = (keep.length ? keep : [host]).flatMap(k => [...(k.parentElement || document.body).children]).filter(el => el !== host && !keep.includes(el) && !/^feel/.test(el.id) && !/^(SCRIPT|STYLE|LINK)$/.test(el.tagName) && !el.inert); inerted.forEach(el => { el.inert = true; });
  document.body.classList.add('feel-toy-open'); btn(); $('[data-toyplay]', host).focus(); say('Music toy open. Play starts the beat; each cell is a note.');
}
function close(){ if (!T.open) return; stop(); T.open = false; host.hidden = true; inerted.forEach(el => { el.inert = false; }); inerted = []; document.body.classList.remove('feel-toy-open'); btn(); const b = $('#feeltoybtn'); if (b && b.offsetParent) b.focus(); }
FEEL.toyOpen = open; FEEL.toyClose = close;
window.addEventListener('resize', () => { if (T.open) fit(); });
function btn(){ let b = $('#feeltoybtn'); const g = $('#feelctl'); if (!b){ if (!g) return void setTimeout(btn, 200);
    b = document.createElement('button'); b.type = 'button'; b.id = 'feeltoybtn'; b.className = 'feel-btn'; b.innerHTML = '<span aria-hidden="true">♫</span><span class="lb">Mixer</span>'; b.addEventListener('click', () => T.open ? close() : open()); g.appendChild(b); }
  b.setAttribute('aria-pressed', T.open ? 'true' : 'false'); b.setAttribute('aria-label', T.open ? 'Close the music toy' : 'Open the music toy'); b.title = 'The music toy: a step mixer made of rows'; }
btn();
})();
