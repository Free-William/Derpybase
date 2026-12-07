// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Railway: a train graph (stations down the side at their real distances, time across) drawn from the timetable's
// rows, with the line below showing each train where its rows put it. Every change is a batch of stops rows; RailGate
// checks it against rules.csv before it reaches the timetable, and a held batch leaves the timetable as it was.
// While you drag, the gate checks the change you would make, so you see a hold before you commit it.
// Sound is Studio's own (feel.js, off until turned on); less motion (FEEL.calm) stops the clock running by itself.
'use strict';
(function(){
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const G = window.RailGate, COLS = window.RAIL_COLS, NS = 'http://www.w3.org/2000/svg';
const R = JSON.parse(JSON.stringify(window.RAIL_ROWS));
const S = {gate: true, t: 360, playing: false, sel: null, dm: 0, drag: null, preview: null, batches: [], was: null, held: null, n: 0};
const L = window.RAIL = {R, S, stats: {chimes: 0, frames: 0}};
const say = t => { L.lastSaid = t; if (FEEL.announce) FEEL.announce(t); };
const mins = G.mins, hm = G.hm;
const TR = id => R.trains.find(t => t.train === id), SV = id => R.services.find(s => s.service === id), ST = id => R.stations.find(s => s.station === id);
const colorOf = id => (SV((TR(id) || {}).service) || {color: '#888'}).color;
const stopsOf = (id, stops) => (stops || R.stops).filter(s => s.train === id).sort((a, b) => +a.seq - +b.seq);
const now = () => new Date().toTimeString().slice(0, 8);
const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (parent) parent.appendChild(e); return e; };

// ------------------------------------------------------------------ rows: shift, propose, admit or hold
function shiftOps(train, seq, field, m, stops){
  const ops = []; if (!m) return ops;
  stopsOf(train, stops).forEach(s => { const q = +s.seq; if (q < seq) return; const row = Object.assign({}, s);
    if (q > seq || field === 'arrive') row.arrive = hm(mins(s.arrive) + m);
    row.depart = hm(mins(s.depart) + m);
    if (q === seq && field === 'depart' && m > 0) row.stops = '1'; // a train held at a station calls there
    ops.push({op: 'replace', table: 'stops', old: s, row}); });
  return ops;
}
function apply(T, ops){ const out = Object.assign({}, T); new Set(ops.map(o => o.table)).forEach(t => { out[t] = T[t].slice(); });
  ops.forEach(o => { const rows = out[o.table], i = rows.findIndex(r => r.train === o.old.train && r.seq === o.old.seq); if (i >= 0) rows[i] = Object.assign({}, o.row); }); return out; }
const holdsOf = T => G.problems(T).filter(p => p.severity === 'hold');
const csvLine = (t, r) => t + ',' + COLS[t].map(c => /[",\n]/.test(String(r[c])) ? '"' + String(r[c]).replace(/"/g, '""') + '"' : r[c]).join(',');
const opLines = ops => ops.flatMap(o => ['− ' + csvLine(o.table, o.old), '+ ' + csvLine(o.table, o.row)]);
function check(ops){ const before = new Set(holdsOf(R).map(p => p.text)), next = apply(R, ops), all = holdsOf(next); return {next, fresh: all.filter(p => !before.has(p.text))}; }

function propose(ops, label, opts){
  if (!ops.length) return null;
  const {next, fresh} = check(ops), held = fresh.length && S.gate;
  const b = {id: ++S.n, at: now(), label, ops, status: held ? 'held' : 'admitted', problems: fresh.map(p => p.text), undo: !!(opts && opts.undo)};
  S.batches.push(b);
  if (held){ S.held = {problems: fresh, t: performance.now(), next, trains: [...new Set(ops.map(o => o.old.train))]}; FEEL.play('refuse'); showHold(b);
    say(`Held: ${fresh[0].text}${fresh.length > 1 ? ` (and ${fresh.length - 1} more)` : ''}. The timetable is unchanged.`); }
  else { const trains = [...new Set(ops.map(o => o.old.train))]; S.was = {trains, points: trains.map(id => [id, pts(stopsOf(id))]), id: b.id};
    R.stops = next.stops; S.held = fresh.length ? {problems: fresh, t: performance.now()} : null; hideHold();
    if (!(opts && opts.quiet)) FEEL.play(fresh.length ? 'bonk' : 'snap');
    say(fresh.length ? `Gate off, so it went in: ${fresh[0].text}.` : `${label}: ${ops.length} stop row${ops.length === 1 ? '' : 's'} rewritten, every rule still holds.`); }
  S.preview = null; renderAll(); return b;
}
L.propose = propose; L.shiftOps = shiftOps;

// ------------------------------------------------------------------ scales
const svg = $('.rl-marey'), map = $('.rl-map');
const W = 1000, H = 470, PL = 150, PR = 18, PT = 24, PB = 30;
const kmMax = () => Math.max(...R.stations.map(s => +s.km));
let T0 = 360, T1 = 600;
function span(){ const ts = R.stops.flatMap(s => [mins(s.arrive), mins(s.depart)]); T0 = Math.floor(Math.min(...ts) / 30) * 30; T1 = Math.ceil(Math.max(...ts) / 30) * 30; }
const X = t => PL + (t - T0) / (T1 - T0) * (W - PL - PR), Y = km => PT + km / kmMax() * (H - PT - PB);
const tOf = x => T0 + (x - PL) / (W - PL - PR) * (T1 - T0);
function pts(ss){ const out = []; ss.forEach(s => { const y = Y(+ST(s.station).km); out.push([X(mins(s.arrive)), y]); if (s.depart !== s.arrive) out.push([X(mins(s.depart)), y]); }); return out; }
const ptStr = p => p.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
function where(id, t, stops){ const ss = stopsOf(id, stops); if (!ss.length) return null; const first = mins(ss[0].arrive), last = mins(ss[ss.length - 1].arrive); if (t < first || t > last) return null;
  for (let i = 0; i < ss.length; i++){ const a = mins(ss[i].arrive), d = mins(ss[i].depart), k = +ST(ss[i].station).km;
    if (t >= a && t <= d) return {km: k, at: ss[i].station, moving: false};
    if (i + 1 < ss.length){ const a2 = mins(ss[i + 1].arrive), k2 = +ST(ss[i + 1].station).km; if (t > d && t < a2) return {km: k + (k2 - k) * (t - d) / (a2 - d), moving: true}; } }
  return null; }

// ------------------------------------------------------------------ the train graph
function drawMarey(){
  span(); svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.textContent = '';
  const tt = el('title', {id: 'rl-mtitle'}, svg); tt.textContent = `Train graph: ${R.trains.length} trains between ${R.stations[0].name} and ${R.stations[R.stations.length - 1].name}, ${hm(T0)} to ${hm(T1)}`;
  const defs = el('defs', {}, svg), pat = el('pattern', {id: 'rl-hatch', width: 7, height: 7, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)'}, defs);
  el('rect', {width: 7, height: 7, fill: 'rgba(201,138,0,.07)'}, pat); el('line', {x1: 0, y1: 0, x2: 0, y2: 7, stroke: 'rgba(201,138,0,.28)', 'stroke-width': 2}, pat);
  R.segments.filter(s => s.tracks === '1').forEach(s => { const a = Y(+ST(s.from).km), b = Y(+ST(s.to).km); el('rect', {class: 'single', x: PL, y: Math.min(a, b), width: W - PL - PR, height: Math.abs(b - a)}, svg);
    const tx = el('text', {x: W - PR - 4, y: (a + b) / 2 + 4, 'text-anchor': 'end', class: 'tk'}, svg); tx.textContent = 'single track'; });
  for (let t = T0; t <= T1; t += 10){ el('line', {class: 'grid', x1: X(t), x2: X(t), y1: PT - 6, y2: H - PB, 'stroke-opacity': t % 30 ? .45 : 1}, svg);
    if (t % 30 === 0){ const tx = el('text', {x: X(t), y: H - PB + 16, 'text-anchor': 'middle', class: 'tk'}, svg); tx.textContent = hm(t); } }
  R.stations.forEach(s => { const y = Y(+s.km); el('line', {class: 'grid', x1: PL, x2: W - PR, y1: y, y2: y}, svg);
    const tx = el('text', {x: PL - 8, y: y + 4, 'text-anchor': 'end'}, svg); tx.textContent = s.name; const k = el('text', {x: 4, y: y + 4, class: 'tk'}, svg); k.textContent = s.km + ' km'; });
  // what we believed before the last change
  if (S.was) S.was.points.forEach(([id, p]) => el('polyline', {class: 'was', points: ptStr(p), stroke: colorOf(id)}, svg));
  const dimmed = S.held && performance.now() - S.held.t < 4000 ? new Set(S.held.problems.flatMap(p => p.trains)) : null;
  R.trains.forEach(t => { const g = el('g', {class: 't' + (S.sel && S.sel.train === t.train ? ' sel' : '') + (dimmed && !dimmed.has(t.train) ? ' dim' : ''), 'data-train': t.train}, svg), p = pts(stopsOf(t.train));
    el('polyline', {class: 'train', points: ptStr(p), stroke: colorOf(t.train)}, g); el('polyline', {class: 'hitline', points: ptStr(p)}, g);
    const lab = el('text', {x: p[0][0] + 4, y: p[0][1] + (t.direction === 'down' ? -5 : -7), class: 'tl', fill: colorOf(t.train)}, g); lab.textContent = t.train; });
  // the change being dragged or set up: the gate's answer before it is made
  if (S.preview){ const pv = S.preview, bad = pv.fresh.length; S.preview.trains.forEach(id => el('polyline', {class: 'ghost', points: ptStr(pts(stopsOf(id, pv.next.stops))), stroke: bad ? '#c98a00' : colorOf(id)}, svg));
    marks(pv.fresh, pv.next.stops); }
  if (S.held && !S.preview){ if (S.held.next) S.held.trains.forEach(id => el('polyline', {class: 'ghost', points: ptStr(pts(stopsOf(id, S.held.next.stops))), stroke: '#c98a00'}, svg)); marks(S.held.problems, R.stops); }
  // now
  el('line', {class: 'now', x1: X(S.t), x2: X(S.t), y1: PT - 10, y2: H - PB}, svg);
  R.trains.forEach(t => { const w = where(t.train, S.t); if (w) el('circle', {class: 'dot', cx: X(S.t), cy: Y(w.km), r: 5, fill: colorOf(t.train)}, svg); });
  if (S.sel){ const s = stopsOf(S.sel.train).find(x => +x.seq === S.sel.seq); if (s) el('circle', {class: 'xring', cx: X(mins(s.depart)), cy: Y(+ST(s.station).km), r: 8}, svg); }
}
function marks(probs, stops){ probs.forEach(p => { if (p.at == null) return; const x = X(p.at);
  const y = p.station ? Y(+ST(p.station).km) : p.from && p.to ? (Y(+ST(p.from).km) + Y(+ST(p.to).km)) / 2 : null; if (y == null) return;
  el('circle', {class: 'xring', cx: x, cy: y, r: 11}, svg); el('line', {class: 'x', x1: x - 5, y1: y - 5, x2: x + 5, y2: y + 5}, svg); el('line', {class: 'x', x1: x - 5, y1: y + 5, x2: x + 5, y2: y - 5}, svg); }); }

// ------------------------------------------------------------------ the line, now
function drawMap(){
  const w = 1000, h = 112, l = 36, r = 36, y0 = 40, xk = km => l + km / kmMax() * (w - l - r); map.setAttribute('viewBox', `0 0 ${w} ${h}`); map.textContent = '';
  R.segments.forEach(s => { const a = xk(+ST(s.from).km), b = xk(+ST(s.to).km);
    if (s.tracks === '2'){ el('line', {class: 'rail', x1: a, x2: b, y1: y0 - 7, y2: y0 - 7}, map); el('line', {class: 'rail', x1: a, x2: b, y1: y0 + 7, y2: y0 + 7}, map); }
    else { el('line', {class: 'rail', x1: a, x2: b, y1: y0, y2: y0}, map); el('line', {x1: a, x2: b, y1: y0, y2: y0, stroke: 'rgba(201,138,0,.35)', 'stroke-width': 8}, map); } });
  R.stations.forEach(s => { const x = xk(+s.km); el('rect', {x: x - 5, y: y0 - 14, width: 10, height: 28, rx: 3, fill: 'var(--f-panel,#fff)', stroke: 'var(--f-ink2,#45454d)', 'stroke-width': 1.5}, map);
    const tx = el('text', {x, y: y0 + 34 + (R.stations.indexOf(s) % 2) * 13, 'text-anchor': 'middle'}, map); tx.textContent = s.name; });
  R.trains.forEach(t => { const p = where(t.train, S.t); if (!p) return; const seg = segAt(p.km), single = seg && seg.tracks === '1' && p.moving;
    const yy = single ? y0 : y0 + (t.direction === 'down' ? 7 : -7), x = xk(p.km), g = el('g', {class: 'tr'}, map);
    el('rect', {x: x - 15, y: yy - 8 + (single ? 0 : t.direction === 'down' ? 8 : -8), width: 30, height: 15, rx: 7, fill: colorOf(t.train), stroke: '#fff', 'stroke-width': 1.5}, g);
    const tx = el('text', {x, y: yy + 3.5 + (single ? 0 : t.direction === 'down' ? 8 : -8), 'text-anchor': 'middle'}, g); tx.textContent = t.train; });
  $('[data-clock]').textContent = hm(S.t); $('[data-clock2]').textContent = hm(S.t);
}
function segAt(km){ return R.segments.find(s => { const a = +ST(s.from).km, b = +ST(s.to).km; return km > Math.min(a, b) && km < Math.max(a, b); }); }

// ------------------------------------------------------------------ side panel: delay controls, ready-made changes, hold card, ledger
function renderLegend(){ const lg = $('.rl-legend'); lg.textContent = ''; R.services.forEach(s => { const sp = document.createElement('span'), i = document.createElement('i'); i.style.setProperty('--c', s.color); sp.append(i, document.createTextNode(`${s.name} (up to ${s.max_kmh} km/h)`)); lg.append(sp); }); }
function renderDelay(){
  const ts = $('[data-dtrain]'), ss = $('[data-dstop]'); const cur = S.sel || {train: R.trains[0].train, seq: 1};
  ts.textContent = ''; R.trains.forEach(t => { const o = document.createElement('option'); o.value = t.train; o.textContent = t.name; o.selected = t.train === cur.train; ts.append(o); });
  ss.textContent = ''; stopsOf(cur.train).forEach(s => { const o = document.createElement('option'); o.value = s.seq; o.textContent = `${ST(s.station).name} (leaves ${s.depart})`; o.selected = +s.seq === cur.seq; ss.append(o); });
  $('[data-dminout]').textContent = (S.dm >= 0 ? '+' : '−') + Math.abs(S.dm) + ' min'; $('[data-act=propose]').disabled = !S.dm;
}
function renderProps(){ const w = $('.rl-props'); w.textContent = ''; R.proposals.forEach(p => { const b = document.createElement('button'); b.type = 'button'; b.dataset.prop = p.batch; b.textContent = p.label; w.append(b); }); }
function setPreview(train, seq, field, m){
  if (!m){ S.preview = null; $('.rl-preview').textContent = ''; $('.rl-preview').className = 'rl-preview'; return; }
  const ops = shiftOps(train, seq, field, m), {next, fresh} = check(ops); S.preview = {ops, next, fresh, trains: [train], train, seq, field, m};
  const p = $('.rl-preview'); p.className = 'rl-preview ' + (fresh.length ? 'bad' : 'good');
  p.textContent = fresh.length ? `Would be held: ${fresh[0].text}${fresh.length > 1 ? ` (+${fresh.length - 1} more)` : ''}` : `${TR(train).name} ${m > 0 ? 'held' : 'sooner'} ${Math.abs(m)} min: passes every rule.`;
}
function showHold(b){ const h = $('.rl-holdcard'); h.hidden = false; h.textContent = '';
  const t = document.createElement('h3'); t.textContent = `Held by the gate: ${b.label}`; const ul = document.createElement('ul');
  b.problems.slice(0, 5).forEach(p => { const li = document.createElement('li'); li.textContent = p; ul.append(li); });
  const n = document.createElement('p'); n.style.margin = '6px 0 0'; n.textContent = 'The timetable is unchanged. The ✕ on the graph marks where it would go wrong.';
  h.append(t, ul, n); h.classList.remove('rl-shake'); void h.offsetWidth; if (!FEEL.calm()) h.classList.add('rl-shake'); }
function hideHold(){ $('.rl-holdcard').hidden = true; }
function renderOpen(){ const o = $('.rl-open'), open = holdsOf(R); o.hidden = !open.length; if (!open.length) return; o.textContent = '';
  const b = document.createElement('b'); b.textContent = `${open.length} rule${open.length === 1 ? '' : 's'} broken in the timetable right now (the gate was off):`; const ul = document.createElement('ul');
  open.slice(0, 5).forEach(x => { const li = document.createElement('li'); li.textContent = x.text; ul.append(li); }); o.append(b, ul); }
function renderLedger(){ const ol = $('.rl-batches'); ol.textContent = '';
  S.batches.slice().reverse().slice(0, 60).forEach((b, i) => { const li = document.createElement('li'); if (i === 0 && !b.seen){ li.className = 'new'; b.seen = 1; }
    const st = document.createElement('span'); st.className = 'st ' + (b.status === 'held' ? 'held' : 'ok'); st.textContent = b.status;
    li.append(document.createTextNode(`#${b.id} · reached the desk ${b.at}`), st, document.createTextNode(b.label));
    const ls = opLines(b.ops), code = document.createElement('code'); code.textContent = ls.slice(0, 6).join('\n') + (ls.length > 6 ? `\n… ${ls.length - 6} more` : '') + (b.problems.length ? '\n! ' + b.problems[0] : '');
    li.append(code); ol.append(li); });
  if (!S.batches.length){ const li = document.createElement('li'); li.textContent = 'Nothing yet: the timetable is the rows as shipped.'; ol.append(li); } }
function renderAll(){ drawMarey(); drawMap(); renderDelay(); renderOpen(); renderLedger(); }

// ------------------------------------------------------------------ drag a line: hold or advance a train at a station
const tip = $('.rl-tip');
function svgPt(e){ const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(svg.getScreenCTM().inverse()); return [q.x, q.y]; }
function nearestStop(id, x, y){ let best = null; stopsOf(id).forEach(s => { const sy = Y(+ST(s.station).km), sx = X(mins(s.depart)), d = Math.hypot(sx - x, (sy - y) * 1.5); if (!best || d < best.d) best = {d, s}; }); return best && best.s; }
svg.addEventListener('pointerdown', e => { const g = e.target.closest('g.t'); if (!g) return; e.preventDefault(); const [x, y] = svgPt(e), s = nearestStop(g.dataset.train, x, y); if (!s) return;
  svg.setPointerCapture && svg.setPointerCapture(e.pointerId); S.sel = {train: s.train, seq: +s.seq}; S.dm = 0; S.drag = {x0: x, last: 0}; S.held = null; hideHold(); FEEL.play('tap'); renderAll(); });
svg.addEventListener('pointermove', e => { const [x, y] = svgPt(e);
  if (S.drag){ const m = Math.round(tOf(x) - tOf(S.drag.x0)); if (m !== S.drag.last){ S.drag.last = m; S.dm = m; setPreview(S.sel.train, S.sel.seq, 'depart', m); FEEL.play('tick'); drawMarey(); renderDelay(); } tip.hidden = true; return; }
  const g = e.target.closest('g.t'); if (!g){ tip.hidden = true; return; } const s = nearestStop(g.dataset.train, x, y), t = TR(g.dataset.train);
  tip.hidden = false; tip.textContent = `${t.name}: ${s.stops === '1' ? 'calls at' : 'passes'} ${ST(s.station).name}${s.arrive !== s.depart ? `, ${s.arrive}–${s.depart}` : ` at ${s.depart}`}. Drag sideways to hold it there or send it sooner.`;
  const wr = $('.rl-svgwrap').getBoundingClientRect(); tip.style.left = Math.min(wr.width - 330, e.clientX - wr.left + 14) + 'px'; tip.style.top = (e.clientY - wr.top + 14) + 'px'; });
svg.addEventListener('pointerleave', () => { tip.hidden = true; });
window.addEventListener('pointerup', () => { if (!S.drag) return; S.drag = null; const pv = S.preview;
  if (pv && pv.m) propose(pv.ops, `${TR(pv.train).name} ${pv.m > 0 ? 'held' : 'sooner'} ${Math.abs(pv.m)} min at ${ST(stopsOf(pv.train).find(s => +s.seq === pv.seq).station).name}`);
  S.dm = 0; S.preview = null; $('.rl-preview').textContent = ''; renderAll(); });
// click on empty graph: set the clock there
svg.addEventListener('click', e => { if (e.target.closest('g.t')) return; const [x] = svgPt(e); if (x < PL) return; S.t = Math.max(T0, Math.min(T1, Math.round(tOf(x)))); FEEL.play('tick'); drawMarey(); drawMap(); });

// ------------------------------------------------------------------ the clock
let raf = 0, lastF = 0;
function play(on){
  cancelAnimationFrame(raf); S.playing = !!on; const b = $('[data-act=play]'); b.setAttribute('aria-pressed', S.playing); b.textContent = S.playing ? '■ Stop' : '▶ Run the morning';
  if (!S.playing) return; if (S.t >= T1) S.t = T0; lastF = performance.now(); FEEL.play('start');
  const step = t => { const dt = (t - lastF) / 1000; lastF = t; const was = S.t; S.t = Math.min(T1, S.t + dt * +$('[data-speed]').value); L.stats.frames++;
    R.stops.forEach(s => { if (s.stops !== '1') return; const d = mins(s.depart); if (d > was && d <= S.t){ const sv = (TR(s.train) || {}).service; if (FEEL.note('chime', {f: sv === 'express' ? 783.99 : sv === 'local' ? 587.33 : 392}, .35)) L.stats.chimes++; } });
    drawMarey(); drawMap(); if (S.t >= T1){ play(false); FEEL.play('done'); say('The morning has run.'); return; } raf = requestAnimationFrame(step); };
  raf = requestAnimationFrame(step);
}
L.play = play;

// ------------------------------------------------------------------ controls
document.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.prop){ const p = R.proposals.find(x => x.batch === b.dataset.prop); S.sel = {train: p.train, seq: +p.seq}; propose(shiftOps(p.train, +p.seq, p.field, +p.minutes), p.label); return; }
  if (b.dataset.dmin){ S.dm += +b.dataset.dmin; FEEL.play('tick'); const c = S.sel || {train: $('[data-dtrain]').value, seq: +$('[data-dstop]').value}; S.sel = c; setPreview(c.train, c.seq, 'depart', S.dm); renderDelay(); drawMarey(); return; }
  const a = b.dataset.act;
  if (a === 'play') play(!S.playing);
  if (a === 'propose' && S.preview){ const pv = S.preview; propose(pv.ops, `${TR(pv.train).name} ${pv.m > 0 ? 'held' : 'sooner'} ${Math.abs(pv.m)} min at ${ST(stopsOf(pv.train).find(s => +s.seq === pv.seq).station).name}`); S.dm = 0; renderDelay(); }
  if (a === 'undo') undo();
  if (a === 'download') download(); });
document.addEventListener('change', e => { const t = e.target;
  if (t.matches('[data-dtrain]')){ S.sel = {train: t.value, seq: 1}; S.dm = 0; setPreview(); FEEL.play('tap'); renderAll(); }
  if (t.matches('[data-dstop]')){ S.sel = {train: $('[data-dtrain]').value, seq: +t.value}; S.dm = 0; setPreview(); FEEL.play('tap'); renderAll(); }
  if (t.matches('[data-gate]')){ S.gate = t.checked; FEEL.play('toggle', {on: S.gate}); $('.rl-gate b').textContent = S.gate ? 'Gate on' : 'Gate off'; say(S.gate ? 'Gate on: a change that breaks a rule is held.' : 'Gate off: every change goes straight into the timetable, broken or not.'); renderAll(); } });
$('[data-speed]').addEventListener('input', e => { $('[data-speedout]').textContent = e.target.value + ' min/s'; });
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey){ e.preventDefault(); undo(); } });
function undo(){ const b = S.batches.slice().reverse().find(x => x.status === 'admitted' && !x.undone); if (!b){ FEEL.play('bonk'); say('Nothing to undo.'); return; }
  const inv = b.ops.slice().reverse().map(o => ({op: 'replace', table: o.table, old: o.row, row: o.old})); const g = S.gate; S.gate = false;
  const u = propose(inv, `Undo #${b.id} (the opposite rows)`, {undo: true, quiet: true}); S.gate = g; b.undone = true; if (u) u.undone = true; FEEL.play('unsnap'); }
function download(){ const lines = []; Object.keys(COLS).forEach(t => { lines.push('# ' + t, COLS[t].join(',')); R[t].forEach(r => lines.push(csvLine(t, r).slice(t.length + 1))); lines.push(''); });
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([lines.join('\n')], {type: 'text/csv'})); a.download = 'railway-rows.csv'; document.body.append(a); a.click(); a.remove(); FEEL.play('done'); say('Downloaded every table as CSV rows.'); L.lastDownload = lines.join('\n'); }
window.addEventListener('resize', () => { clearTimeout(L.rz); L.rz = setTimeout(renderAll, 120); });

renderLegend(); renderProps(); span(); S.t = T0; renderAll();
// first open: the morning runs once (unless less motion is on), then stops
if (!FEEL.calm()) setTimeout(() => play(true), 500); else { S.t = T0 + 70; renderAll(); }
})();
