// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, balls: the song as balls travelling a timeline, an alternative to the track lanes. Every ball is one
// note the song plays (LOFT.notesAt, the same pure reading the engine plays from), so nothing here keeps its own song.
// Each way of drawing is a row of the balls table: a layout (stream, orbit, fall, clock, bubbles) and what carries the
// channel and the note (lane_by, color_by, shape_by, size_by, y_by, trail). The picker is drawn from those rows, so a
// new row that recombines the encodings is a new look with no code. Studio's own dot piece (journeys/dotflow.js) was
// looked at first and does not travel here (finding F25), so the drawing is the studio's own canvas.
// With less motion asked for nothing travels or bounces: the picture is still and steps with the playhead.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL; if (!LOFT) return;
const h = LOFT.h, KEY = 'groovy-loft-balls', TAU = Math.PI * 2, clamp = LOFT.clamp;
const LAYOUTS = ['stream', 'orbit', 'fall', 'clock', 'bubbles'], NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const T = t => LOFT.all(t, {});

// ---- pure: the balls of one step, from the rows alone. Played notes come from LOFT.notesAt; a note whose chance did
// not come up this time is a ghost (drawn hollow, never counted as played).
const cache = new Map(); LOFT.on('change', () => cache.clear());
function eventsAt(abs){ if (cache.has(abs)) return cache.get(abs); const sd = LOFT.stepDur() || .15, bar = Math.floor(abs / 16) + 1, out = [], clip = {}, pat = {};
  T('clips').forEach(c => clip[c.clip] = c); T('patterns').forEach(p => pat[p.pattern] = p);
  const stepOf = c => (abs - (c.bar - 1) * 16) % +(pat[c.pattern] || {steps: 16}).steps;
  LOFT.notesAt(abs).forEach((n, i, arr) => { const c = clip[n.clip] || {}, k = arr.slice(0, i).filter(m => m.channel === n.channel && m.pitch === n.pitch && m.clip === n.clip).length;
    out.push({abs, t: abs + n.at / sd, channel: n.channel, clip: n.clip, pattern: c.pattern, step: c.clip ? stepOf(c) : abs % 16, midi: n.midi, pitch: n.pitch, vel: n.vel, hold: Math.max(.25, n.hold / sd), k, ghost: false}); });
  T('clips').forEach(c => { if (c.mute === '1' || bar < +c.bar || bar >= +c.bar + +c.bars || !pat[c.pattern]) return; const st = stepOf(c);
    T('notes').forEach(n => { if (n.pattern !== c.pattern || n.channel !== c.track || +n.step !== st || !(+n.chance < 1)) return; if (out.some(e => !e.ghost && e.channel === n.channel && e.pitch === n.pitch && e.clip === c.clip)) return;
      out.push({abs, t: abs, channel: n.channel, clip: c.clip, pattern: c.pattern, step: st, midi: LOFT.midi(n.pitch), pitch: n.pitch, vel: +n.velocity, hold: Math.max(.25, +n.gate), k: 0, ghost: true}); }); });
  cache.set(abs, out); return out; }
// A look can also come from outside the song (LOFT.balls.add): it is offered with every song, after the song's own. A layout can too (LOFT.balls.layout).
const EXTRA = [], EXT = {};
const looks = () => { const own = T('balls'); return own.concat(EXTRA.filter(x => !own.some(b => b.look === x.look))).filter(b => LAYOUTS.includes(b.layout)).sort((a, b) => a.order - b.order); };

// ---- what a look's columns mean (pure): the lanes, and a ball's lane, colour, shape and size
function lanesFor(look){ const tracks = T('tracks').slice().sort((a, b) => a.order - b.order), ch = c => LOFT.find('channels', {channel: c}) || {}, by = look.lane_by;
  if (by === 'channel') return tracks.map(t => ({id: t.track, name: ch(t.track).name || t.track, color: ch(t.track).color}));
  if (by === 'group'){ const seen = []; tracks.forEach(t => { if (!seen.includes(t.group)) seen.push(t.group); }); return seen.map(g => { const s = LOFT.find('strips', {strip: g}) || {}; return {id: g, name: s.name || g, color: s.color}; }); }
  if (by === 'kind'){ const seen = []; tracks.forEach(t => { const k = ch(t.track).kind; if (k && !seen.includes(k)) seen.push(k); }); return seen.map(k => ({id: k, name: k[0].toUpperCase() + k.slice(1), color: (T('channels').find(c => c.kind === k) || {}).color})); }
  return [{id: '*', name: 'Song', color: null}]; }
function reader(look){ const tracks = T('tracks').slice().sort((a, b) => a.order - b.order), order = {}, chan = {}, group = {}, kinds = [];
  tracks.forEach((t, i) => { order[t.track] = i; group[t.track] = t.group; }); T('channels').forEach(c => { chan[c.channel] = c; if (!kinds.includes(c.kind)) kinds.push(c.kind); });
  const strip = {}; T('strips').forEach(s => strip[s.strip] = s); const lanes = lanesFor(look), laneIx = {}; lanes.forEach((l, i) => laneIx[l.id] = i);
  const kindColor = k => (T('channels').find(c => c.kind === k) || {}).color || '#777';
  return {lanes, order, chan, n: tracks.length,
    lane: e => look.lane_by === 'channel' ? laneIx[e.channel] : look.lane_by === 'group' ? laneIx[group[e.channel]] : look.lane_by === 'kind' ? laneIx[(chan[e.channel] || {}).kind] : 0,
    color: e => look.color_by === 'group' ? (strip[group[e.channel]] || {}).color || '#777' : look.color_by === 'kind' ? kindColor((chan[e.channel] || {}).kind) : look.color_by === 'pitch' ? (e.midi == null ? '#8a8a94' : 'hsl(' + (e.midi % 12) * 30 + ' 68% 48%)') : look.color_by === 'velocity' ? 'hsl(' + Math.round(225 - clamp((e.vel - .3) / .65, 0, 1) * 215) + ' 72% 48%)' : (chan[e.channel] || {}).color || '#777',
    shape: e => look.shape_by === 'channel' ? (order[e.channel] || 0) % 8 : look.shape_by === 'kind' ? Math.max(0, kinds.indexOf((chan[e.channel] || {}).kind)) % 8 : 0,
    size: e => look.size_by === 'velocity' ? 3.5 + 7 * e.vel : look.size_by === 'gate' ? 3.5 + Math.min(8, e.hold * 1.3) : 6}; }

// ---- drawing: one shape, eight forms (so shape can carry the channel), hollow and dashed for a ghost
function shape(g, i, x, y, r, fill, ghost){ g.beginPath();
  if (i === 1) g.rect(x - r * .88, y - r * .88, r * 1.76, r * 1.76);
  else if (i === 2){ g.moveTo(x, y - r * 1.15); g.lineTo(x + r * 1.1, y + r * .85); g.lineTo(x - r * 1.1, y + r * .85); g.closePath(); }
  else if (i === 3){ g.moveTo(x, y - r * 1.25); g.lineTo(x + r * 1.05, y); g.lineTo(x, y + r * 1.25); g.lineTo(x - r * 1.05, y); g.closePath(); }
  else if (i === 4){ for (let k = 0; k < 6; k++){ const a = k * TAU / 6; g[k ? 'lineTo' : 'moveTo'](x + Math.cos(a) * r * 1.1, y + Math.sin(a) * r * 1.1); } g.closePath(); }
  else if (i === 5){ for (let k = 0; k < 10; k++){ const a = -Math.PI / 2 + k * TAU / 10, q = k % 2 ? r * .55 : r * 1.3; g[k ? 'lineTo' : 'moveTo'](x + Math.cos(a) * q, y + Math.sin(a) * q); } g.closePath(); }
  else if (i === 6){ const a = r * .42, b = r * 1.15; g.moveTo(x - a, y - b); g.lineTo(x + a, y - b); g.lineTo(x + a, y - a); g.lineTo(x + b, y - a); g.lineTo(x + b, y + a); g.lineTo(x + a, y + a); g.lineTo(x + a, y + b); g.lineTo(x - a, y + b); g.lineTo(x - a, y + a); g.lineTo(x - b, y + a); g.lineTo(x - b, y - a); g.lineTo(x - a, y - a); g.closePath(); }
  else if (i === 7){ g.moveTo(x, y - r * 1.3); g.bezierCurveTo(x + r * 1.5, y + r * .2, x + r * .7, y + r * 1.2, x, y + r * 1.2); g.bezierCurveTo(x - r * .7, y + r * 1.2, x - r * 1.5, y + r * .2, x, y - r * 1.3); }
  else g.arc(x, y, r, 0, TAU);
  if (ghost){ g.setLineDash([3, 3]); g.lineWidth = 1.5; g.strokeStyle = fill; g.stroke(); g.setLineDash([]); } else { g.fillStyle = fill; g.fill(); } }
const ease = t => t < 0 ? 0 : t > 1 ? 1 : 1 - (1 - t) * (1 - t);

LOFT.view('balls', body => { body.classList.add('bl-body');
  const picker = h('div.bl-looks', {role: 'radiogroup', 'aria-label': 'How to draw the song'}), about = h('p.bl-about.lf-hint'), stage = h('div.bl-stage'), legend = h('div.bl-legend', {'aria-label': 'What the balls stand for'}), empty = h('p.bl-empty.lf-hint', {hidden: true});
  const cv = h('canvas.bl-cv', {tabindex: 0, role: 'img', 'aria-label': 'The song as balls'}), g = cv.getContext('2d');
  const grow = h('button.bl-grow', {type: 'button', 'aria-pressed': 'false', title: 'Give the picture more room', onclick: () => { const big = !body.classList.contains('bl-big'); body.classList.toggle('bl-big', big); grow.setAttribute('aria-pressed', String(big)); grow.textContent = big ? 'Smaller' : 'Bigger'; FEEL.play('tab'); lastStep = -1; requestAnimationFrame(() => draw()); }}, 'Bigger');
  body.appendChild(h('div.bl-bar', {}, picker, about, grow)); stage.appendChild(cv); stage.appendChild(empty); body.appendChild(stage); body.appendChild(legend);
  let cur = null, rd = null, W = 0, H = 0, hits = [], ink = {}, tick = 0, lastStep = -1, lastKey = '', cursor = null, levels = {}, forced = null, drag = null;
  try { cur = localStorage.getItem(KEY); } catch (e) {}
  let worn = null;   /* a look put on from outside (LOFT.balls.wear): drawn in place of the picked one until it is taken off */
  const look = () => { if (worn) return worn; const ls = looks(); return ls.find(l => l.look === cur) || ls[0] || null; };
  const css = () => { const s = getComputedStyle(body), v = (n, d) => (s.getPropertyValue(n) || '').trim() || d; ink = {ink: v('--f-ink', '#1c1c21'), muted: v('--f-muted', '#6b6b74'), line: v('--f-line', '#e4e2dc'), panel: v('--f-panel', '#ffffff'), accent: v('--f-accent', '#4b3fd1')}; };
  function size(){ const r = stage.getBoundingClientRect(), d = window.devicePixelRatio || 1, w = Math.max(0, Math.floor(r.width)), hh = Math.max(0, Math.floor(r.height)); if (!w || !hh) return false; if (w !== W || hh !== H){ W = w; H = hh; cv.width = Math.round(W * d); cv.height = Math.round(H * d); cv.style.width = W + 'px'; cv.style.height = H + 'px'; } g.setTransform(d, 0, 0, d, 0, 0); return true; }
  function pick(id, quiet){ cur = id; worn = null; try { localStorage.setItem(KEY, id); } catch (e) {} if (!quiet) FEEL.play('tab'); paint(); }
  function paint(){ const ls = looks(), L = look(); rd = L ? reader(L) : null; cache.clear();
    while (picker.firstChild) picker.removeChild(picker.firstChild);
    ls.forEach(l => picker.appendChild(h('button', {type: 'button', role: 'radio', 'aria-checked': String(!!L && l.look === L.look), 'data-look': l.look, title: l.about, onclick: () => pick(l.look)}, l.title)));
    about.textContent = L ? L.about : '';
    const none = !ls.length ? 'No looks yet. Each look is a row of the balls table: add one and it appears here.' : !T('clips').length || !T('notes').length ? 'Nothing to roll yet. When the song has clips, every note it plays becomes a ball here.' : '';
    empty.textContent = none; empty.hidden = !none; cv.hidden = !!none; legend.hidden = !!none || (L && L.layout === 'bubbles');
    while (legend.firstChild) legend.removeChild(legend.firstChild);
    if (L && !none){ const items = L.layout === 'bubbles' ? [] : (L.color_by === 'channel' || L.shape_by === 'channel' || L.lane_by === 'channel') ? lanesFor({lane_by: 'channel'}) : L.lane_by !== 'none' ? rd.lanes : [];
      items.forEach(it => legend.appendChild(h('button.bl-key', {type: 'button', title: 'Select ' + it.name, onclick: () => { if (LOFT.find('tracks', {track: it.id})) LOFT.select('track', it.id); }}, h('i', {style: {background: it.color || 'var(--f-muted)'}}), it.name)));
      if (L.layout !== 'bubbles') legend.appendChild(h('span.bl-how', {text: [L.color_by !== 'channel' && 'colour is ' + L.color_by, L.shape_by !== 'none' && 'shape is ' + L.shape_by, L.size_by !== 'none' && 'size is ' + L.size_by, L.layout === 'stream' && 'height is ' + L.y_by, 'hollow is a chance that did not come up'].filter(Boolean).join(' · ')})); }
    lastStep = -1; draw(); }

  // ---- the layouts. Each pushes what it drew to hits ({x, y, r, e} for a ball, {x, y, r, strip} for a bubble)
  const text = (s, x, y, c, al, f) => { g.fillStyle = c || ink.muted; g.font = f || '11px Inter,system-ui,sans-serif'; g.textAlign = al || 'left'; g.textBaseline = 'middle'; g.fillText(s, x, y); };
  const window_ = (pos, back, ahead) => { const out = []; for (let a = Math.max(0, Math.floor(pos - back)); a <= Math.floor(pos + ahead); a++) eventsAt(a).forEach(e => out.push(e)); return out; };
  const pitchSpan = () => { let lo = 127, hi = 0; T('channels').forEach(c => { const a = LOFT.midi(c.low), b = LOFT.midi(c.high); if (a != null && b != null){ lo = Math.min(lo, a); hi = Math.max(hi, b); } }); return lo < hi ? [lo, hi] : [36, 84]; };
  function ball(L, e, x, y, r, alpha, lit){ g.globalAlpha = alpha; const c = rd.color(e);
    if (lit > 0){ g.beginPath(); g.arc(x, y, r + 3 + lit * 9, 0, TAU); g.strokeStyle = c; g.lineWidth = 1.5; g.globalAlpha = alpha * (1 - lit) * .8; g.stroke(); g.globalAlpha = alpha; }
    shape(g, rd.shape(e), x, y, r, c, e.ghost); if (cursor && cursor.abs === e.abs && cursor.channel === e.channel && cursor.pitch === e.pitch && cursor.k === e.k){ g.beginPath(); g.arc(x, y, r + 4, 0, TAU); g.strokeStyle = ink.ink; g.lineWidth = 2; g.stroke(); }
    g.globalAlpha = 1; hits.push({x, y, r, e}); }
  function stream(L, pos, calm){ const lanes = rd.lanes, left = 76, top = 8, bot = 22, x0 = left + (W - left) * .2, ahead = clamp(Math.round((W - x0) / 22), 12, 44), pps = (W - x0 - 8) / ahead, back = Math.ceil((x0 - left) / pps), lh = (H - top - bot) / lanes.length, [plo, phi] = pitchSpan(), bars = LOFT.val('song', 'bars') || 0;
    lanes.forEach((l, i) => { const y = top + i * lh; if (i % 2){ g.fillStyle = ink.line; g.globalAlpha = .28; g.fillRect(left, y, W - left, lh); g.globalAlpha = 1; } if (lanes.length > 1) text(l.name, 8, y + lh / 2, ink.ink); });
    for (let a = Math.ceil(pos - back); a <= pos + ahead; a++){ if (a < 0 || a % 4) continue; const x = x0 + (a - pos) * pps, isBar = a % 16 === 0; g.strokeStyle = ink.line; g.globalAlpha = isBar ? 1 : .5; g.lineWidth = isBar ? 1.5 : 1; g.beginPath(); g.moveTo(x, top); g.lineTo(x, H - bot); g.stroke(); g.globalAlpha = 1; if (isBar && a / 16 < bars) text('bar ' + (a / 16 + 1), x + 4, H - bot + 11); }
    g.strokeStyle = ink.accent; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, top - 2); g.lineTo(x0, H - bot + 2); g.stroke();
    const drums = T('channels').filter(c => c.kind === 'drum').map(c => c.channel);
    window_(pos, back + 1, ahead).forEach(e => { const d = e.t - pos, x = x0 + d * pps; if (x < left - 6 || x > W + 6) return; const i = rd.lane(e); if (i == null) return; const yT = top + i * lh, r = Math.min(rd.size(e), lh * .42), floor = yT + lh - 4; let y;
      if (L.y_by === 'pitch'){ const pad = Math.min(10, lh * .2); if (e.midi == null){ const di = Math.max(0, drums.indexOf(e.channel)), band = lanes.length > 1 ? .15 + .7 * di / Math.max(1, drums.length - 1) : .12 + .2 * di / Math.max(1, drums.length - 1); y = yT + lh - pad - band * (lh - 2 * pad) * (lanes.length > 1 ? 1 : .9); } else { const f = clamp((e.midi - plo) / (phi - plo), 0, 1), base = lanes.length > 1 ? 0 : .38; y = yT + lh - pad - (base + f * (1 - base)) * (lh - 2 * pad); } }
      else if (L.y_by === 'velocity'){ const pad = Math.min(10, lh * .2); y = yT + lh - pad - e.vel * (lh - 2 * pad); }
      else y = floor - r - (calm || d < 0 ? 0 : Math.min(lh * .5, 22) * Math.abs(Math.sin(Math.PI * d / 2)));
      const gone = d < 0 ? clamp(1 + d / back, 0, 1) : 1, alpha = (d < 0 ? .25 + .45 * gone : 1) * (e.ghost ? .8 : 1), lit = calm ? (d <= 0 && d > -1 ? .35 : 0) : d <= 0 && d > -1.2 ? -d / 1.2 : 0, grow = calm ? 1 : d <= 0 && d > -1.2 ? 1 + .55 * (1 + d / 1.2) * (1 + d / 1.2) : 1;
      if (L.trail === 'gate' && !e.ghost){ g.globalAlpha = alpha * .3; g.strokeStyle = rd.color(e); g.lineWidth = Math.max(2, r * .9); g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + e.hold * pps, y); g.stroke(); }
      else if (L.trail === 'comet' && !e.ghost){ g.globalAlpha = alpha * .28; g.fillStyle = rd.color(e); g.beginPath(); g.moveTo(x, y - r * .8); g.lineTo(x + 2.6 * pps, y); g.lineTo(x, y + r * .8); g.closePath(); g.fill(); }
      ball(L, e, x, y, r * grow, alpha, d <= 0 ? lit : 0); });
    return {pps}; }
  function orbit(L, pos, calm){ const lanes = rd.lanes, cx = W / 2, cy = H / 2, R1 = Math.max(30, Math.min(W, H) / 2 - 12), R0 = Math.max(16, R1 * .26), ring = i => lanes.length > 1 ? R0 + (R1 - R0) * i / (lanes.length - 1) : (R0 + R1) / 2, ang = t => -Math.PI / 2 + TAU * ((t % 16 + 16) % 16) / 16;
    lanes.forEach((l, i) => { g.beginPath(); g.arc(cx, cy, ring(i), 0, TAU); g.strokeStyle = l.color || ink.line; g.globalAlpha = l.color ? .28 : 1; g.lineWidth = 1; g.stroke(); g.globalAlpha = 1; });
    for (let k = 0; k < 16; k++){ const a = ang(k), q = k % 4 ? 4 : 8; g.strokeStyle = ink.muted; g.lineWidth = k % 4 ? 1 : 2; g.beginPath(); g.moveTo(cx + Math.cos(a) * (R1 + 2), cy + Math.sin(a) * (R1 + 2)); g.lineTo(cx + Math.cos(a) * (R1 + 2 + q), cy + Math.sin(a) * (R1 + 2 + q)); g.stroke(); }
    const a0 = ang(pos); g.strokeStyle = ink.accent; g.lineWidth = 2; g.beginPath(); g.moveTo(cx + Math.cos(a0) * (R0 - 8), cy + Math.sin(a0) * (R0 - 8)); g.lineTo(cx + Math.cos(a0) * (R1 + 8), cy + Math.sin(a0) * (R1 + 8)); g.stroke();
    text('bar', cx, cy - 9, ink.muted, 'center'); text(String(Math.floor(pos / 16) + 1), cx, cy + 5, ink.ink, 'center', '700 15px Inter,system-ui,sans-serif');
    const [plo, phi] = pitchSpan(), band = lanes.length > 1 ? (R1 - R0) / (lanes.length - 1) : R1 - R0;
    window_(pos, 3, 13).forEach(e => { const d = e.t - pos; if (d < -2.5 || d > 13.5) return; const i = rd.lane(e); if (i == null) return; let rr = ring(i); if (L.y_by === 'pitch' && e.midi != null) rr += (clamp((e.midi - plo) / (phi - plo), 0, 1) - .5) * band * .7;
      const a = ang(e.t), r = Math.min(rd.size(e), 9), alpha = (d < 0 ? clamp(1 + d / 2.5, 0, 1) * .7 : d > 10 ? clamp((13.5 - d) / 3.5, 0, 1) : 1) * (e.ghost ? .8 : 1), lit = calm ? (d <= 0 && d > -1 ? .35 : 0) : d <= 0 && d > -1.4 ? -d / 1.4 : 0;
      if (L.trail !== 'none' && !e.ghost){ g.globalAlpha = alpha * .3; g.strokeStyle = rd.color(e); g.lineWidth = Math.max(2, r * .8); g.lineCap = 'round'; g.beginPath(); g.arc(cx, cy, rr, a, a + TAU * Math.min(e.hold, 12) / 16); g.stroke(); }
      ball(L, e, cx + Math.cos(a) * rr, cy + Math.sin(a) * rr, r * (calm || d > 0 || d < -1.4 ? 1 : 1 + .5 * (1 + d / 1.4)), alpha, d <= 0 ? lit : 0); }); }
  // fall: the mixer as a board. A ball drops from its channel along the main route, strip by strip, to the master; a smaller one takes each send
  function fall(L, pos, calm){ const strips = T('strips'), by = {}; strips.forEach(s => by[s.strip] = {s, kids: []}); const main = {}, sends = {}; T('routes').forEach(r => { if (r.kind === 'main') main[r.from] = r.to; else (sends[r.from] = sends[r.from] || []).push(r); });
    const depth = id => { let d = 0, at = id; const seen = new Set(); while (main[at] && !seen.has(at)){ seen.add(at); at = main[at]; d++; } return d; };
    const chans = T('tracks').slice().sort((a, b) => a.order - b.order).map(t => t.track).filter(c => by[c]); if (!chans.length){ text('The balls fall through the mixer. There is no mixer yet.', W / 2, H / 2, ink.muted, 'center'); return; }
    const maxD = Math.max(1, ...chans.map(depth)), P = {}, top = 26, bot = H - 26, yOf = d => bot - (bot - top) * d / maxD, side = 64;
    chans.forEach((c, i) => { P[c] = {x: side + (W - 2 * side) * (chans.length > 1 ? i / (chans.length - 1) : .5), y: top}; });
    const others = strips.filter(s => !P[s.strip]).sort((a, b) => depth(b.strip) - depth(a.strip)); others.forEach(s => { const id = s.strip, kids = Object.keys(main).filter(k => main[k] === id && P[k]); const d = depth(id);
      P[id] = s.kind === 'send' ? null : {x: kids.length ? kids.reduce((t, k) => t + P[k].x, 0) / kids.length : W / 2, y: s.kind === 'master' ? bot : yOf(d)}; });
    const sendsS = strips.filter(s => s.kind === 'send'); sendsS.forEach((s, i) => { P[s.strip] = {x: i % 2 ? W - 46 : 46, y: yOf(Math.max(1, depth(s.strip))) - (i > 1 ? 30 : 0)}; });
    const HOP = 2, glow = {};
    Object.keys(main).forEach(a => { const p = P[a], q = P[main[a]]; if (!p || !q) return; g.strokeStyle = ink.line; g.lineWidth = 1; g.beginPath(); g.moveTo(p.x, p.y); g.bezierCurveTo(p.x, (p.y + q.y) / 2, q.x, (p.y + q.y) / 2, q.x, q.y); g.stroke(); });
    Object.keys(sends).forEach(a => sends[a].forEach(r => { const p = P[a], q = P[r.to]; if (!p || !q) return; g.strokeStyle = ink.line; g.globalAlpha = .6; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(p.x, p.y); g.bezierCurveTo(p.x, (p.y + q.y) / 2, q.x, (p.y + q.y) / 2, q.x, q.y); g.stroke(); g.setLineDash([]); g.globalAlpha = 1; }));
    const along = (p, q, f) => { const m = (p.y + q.y) / 2, u = 1 - f, x = u * u * u * p.x + 3 * u * u * f * p.x + 3 * u * f * f * q.x + f * f * f * q.x, y = u * u * u * p.y + 3 * u * u * f * m + 3 * u * f * f * m + f * f * f * q.y; return {x, y}; };
    window_(pos, HOP * (maxD + 1) + 2, 0).forEach(e => { if (e.ghost || !P[e.channel]) return; const age = pos - e.t; if (age < 0) return; const path = [e.channel]; let at = e.channel; while (main[at] && path.length < 8){ at = main[at]; path.push(at); }
      const go = (nodes, r, alpha) => { const seg = Math.floor(age / HOP), f = calm ? 0 : (age / HOP - seg); if (seg >= nodes.length - 1){ const end = P[nodes[nodes.length - 1]], over = age - (nodes.length - 1) * HOP; if (end && over < 1){ glow[nodes[nodes.length - 1]] = Math.max(glow[nodes[nodes.length - 1]] || 0, 1 - over); if (calm) ball(L, e, end.x, end.y - 12, r, alpha, 0); } return; }
        const p = P[nodes[seg]], q = P[nodes[seg + 1]]; if (!p || !q) return; if (f < .25 && seg) glow[nodes[seg]] = Math.max(glow[nodes[seg]] || 0, 1 - f * 4); const at2 = along(p, q, f * f * (3 - 2 * f) * .5 + f * f * .5); ball(L, e, at2.x, at2.y + (calm ? 12 : 0), r, alpha, seg === 0 && age < 1 && !calm ? age : 0); };
      go(path, Math.min(rd.size(e), 9), 1); (sends[e.channel] || []).forEach(s => { if (P[s.to]) { const before = hits.length; go([e.channel, s.to, main[s.to] || s.to], Math.max(2.5, rd.size(e) * .45), clamp(+s.amount * 2.2, .2, .8)); hits.length = before; } }); });
    strips.forEach(s => { const p = P[s.strip]; if (!p) return; const gl = glow[s.strip] || 0, isC = s.kind === 'channel', w = isC ? 6 : s.kind === 'master' ? 46 : 30; g.fillStyle = s.color || ink.muted; g.globalAlpha = .55 + .45 * gl; g.beginPath(); if (isC) g.arc(p.x, p.y, 4 + 3 * gl, 0, TAU); else g.roundRect(p.x - w - 3 * gl, p.y - 5 - 2 * gl, 2 * (w + 3 * gl), 10 + 4 * gl, 5); g.fill(); g.globalAlpha = 1;
      text(s.name, p.x, isC ? p.y - 14 : p.y + 16, ink.ink, 'center', (isC ? '10px' : '11px') + ' Inter,system-ui,sans-serif'); hits.push({x: p.x, y: p.y, r: isC ? 8 : 14, strip: s.strip}); }); }
  // clock: the twelve pitch classes round a face. A sounding note lights its hour, further out the higher its octave; the drums pulse in the middle
  function clock(L, pos, calm){ const cx = W / 2, cy = H / 2, R1 = Math.max(30, Math.min(W, H) / 2 - 20), R0 = R1 * .3, on = [];
    for (let k = 0; k < 12; k++){ const a = -Math.PI / 2 + k * TAU / 12; text(NAMES[k], cx + Math.cos(a) * (R1 + 11), cy + Math.sin(a) * (R1 + 11), ink.ink, 'center'); g.strokeStyle = ink.line; g.lineWidth = 1; g.beginPath(); g.moveTo(cx + Math.cos(a) * R0, cy + Math.sin(a) * R0); g.lineTo(cx + Math.cos(a) * R1, cy + Math.sin(a) * R1); g.stroke(); }
    g.beginPath(); g.arc(cx, cy, R1, 0, TAU); g.stroke(); g.beginPath(); g.arc(cx, cy, R0, 0, TAU); g.stroke();
    const drums = T('channels').filter(c => c.kind === 'drum').map(c => c.channel), evs = window_(pos, 17, 0), pcs = new Set();
    evs.forEach(e => { const age = pos - e.t; if (age < 0 || e.ghost) return;
      if (e.midi == null){ if (age > 1.5) return; const i = Math.max(0, drums.indexOf(e.channel)), rr = 5 + (R0 - 10) * (i + 1) / (drums.length + 1) + (calm ? 0 : age * 4); g.beginPath(); g.arc(cx, cy, rr, 0, TAU); g.strokeStyle = rd.color(e); g.lineWidth = 1 + 3 * e.vel; g.globalAlpha = calm ? .8 : clamp(1 - age / 1.5, 0, 1); g.stroke(); g.globalAlpha = 1; hits.push({x: cx, y: cy - rr, r: 5, e}); return; }
      const sounding = age < Math.max(1, e.hold), a = -Math.PI / 2 + (e.midi % 12) * TAU / 12, oct = clamp((e.midi - 24) / 72, 0, 1); let rr = R0 + 8 + (R1 - R0 - 16) * oct, alpha = 1;
      if (!sounding){ if (L.trail === 'none' || calm) return; const f = clamp((age - e.hold) / 14, 0, 1); rr = R0 + (rr - R0) * (1 - f); alpha = .5 * (1 - f); } else { on.push({a, rr, e}); pcs.add(e.midi % 12); }
      ball(L, e, cx + Math.cos(a + (sounding ? 0 : .5 * clamp((age - e.hold) / 14, 0, 1))) * rr, cy + Math.sin(a + (sounding ? 0 : .5 * clamp((age - e.hold) / 14, 0, 1))) * rr, Math.min(rd.size(e), 9) * (sounding && !calm && age < 1 ? 1.5 - .5 * age : 1), alpha, sounding && age < 1 && !calm ? age : 0); });
    const poly = [...pcs].sort((a, b) => a - b); if (poly.length > 1){ g.beginPath(); poly.forEach((k, i) => { const a = -Math.PI / 2 + k * TAU / 12; g[i ? 'lineTo' : 'moveTo'](cx + Math.cos(a) * R0, cy + Math.sin(a) * R0); }); g.closePath(); g.fillStyle = ink.accent; g.globalAlpha = .16; g.fill(); g.globalAlpha = .7; g.strokeStyle = ink.accent; g.lineWidth = 1.5; g.stroke(); g.globalAlpha = 1; }
    text('sounding now', 12, 14, ink.muted); text(poly.length ? poly.map(k => NAMES[k]).join('  ') : 'rest', 12, 31, ink.ink, 'left', '600 14px Inter,system-ui,sans-serif'); }
  // bubbles: one per mixer strip, as big as it is loud right now (the live meter when sound is on, else what the rows say is sounding)
  function bubbles(L, pos, calm){ const strips = T('strips').slice().sort((a, b) => a.order - b.order); if (!strips.length) return; const main = {}, snd = {}; T('routes').forEach(r => { if (r.kind === 'main') main[r.from] = r.to; else (snd[r.from] = snd[r.from] || []).push(r); });
    const want = {}; strips.forEach(s => want[s.strip] = 0); const live = FEEL.sound && LOFT.playing;
    if (live) strips.forEach(s => { const m = LOFT.meter(s.kind === 'master' ? '*' : s.strip); want[s.strip] = m ? clamp(Math.sqrt(m.rms) * 1.9, 0, 1) : 0; });
    else window_(pos, 8, 0).forEach(e => { const age = pos - e.t; if (age < 0 || e.ghost || want[e.channel] == null) return; const v = e.vel * (age < e.hold ? 1 : Math.max(0, 1 - (age - e.hold) / 2)) * +(LOFT.find('strips', {strip: e.channel}) || {level: 1}).level; let at = e.channel, n = 0; while (at != null && want[at] != null && n++ < 8){ want[at] = Math.min(1, want[at] + v * (n > 1 ? .45 : 1)); at = main[at]; } (snd[e.channel] || []).forEach(r => { if (want[r.to] != null) want[r.to] = Math.min(1, want[r.to] + v * +r.amount * 1.4); }); });
    const rows = ['channel', 'group', 'send', 'master'].map(k => strips.filter(s => s.kind === k)), tiers = [rows[0], rows[1].concat(rows[2]), rows[3]].filter(r => r.length), th = H / tiers.length;
    tiers.forEach((row, ti) => { const cw = W / row.length, rMax = Math.max(8, Math.min(cw, th) / 2 - 12); row.forEach((s, i) => { const prev = levels[s.strip] || 0, to = want[s.strip], lv = calm ? to : prev + (to - prev) * (to > prev ? .5 : .12); levels[s.strip] = lv;
      const x = cw * (i + .5), y = th * (ti + .5) - 5 + (calm ? 0 : Math.sin(tick / 40 + i * 1.7 + ti) * 2), r = 5 + (rMax - 5) * lv, col = s.color || ink.muted;
      g.beginPath(); g.arc(x, y, rMax, 0, TAU); g.strokeStyle = ink.line; g.lineWidth = 1; g.stroke();
      const gr = g.createRadialGradient(x - r * .3, y - r * .35, r * .1, x, y, r); gr.addColorStop(0, '#ffffff'); gr.addColorStop(.25, col); gr.addColorStop(1, col); g.globalAlpha = .35 + .6 * lv; g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.globalAlpha = 1;
      if (to > prev + .12 && !calm){ g.beginPath(); g.arc(x, y, r + 5, 0, TAU); g.strokeStyle = col; g.lineWidth = 1.5; g.globalAlpha = .7; g.stroke(); g.globalAlpha = 1; }
      text(s.name, x, th * (ti + 1) - 8, ink.ink, 'center', '11px Inter,system-ui,sans-serif'); hits.push({x, y, r: rMax, strip: s.strip, level: lv}); }); }); }
  const DRAW = {stream, orbit, fall, clock, bubbles};
  let sc = null;
  function draw(at){ const L = look(); if (!L || cv.hidden || !size()) return false; if (!rd) rd = reader(L); if (tick++ % 40 === 0 || !ink.ink) css(); const calm = LOFT.calm(), raw = at != null ? at : forced != null ? forced : LOFT.pos(), pos = calm ? Math.floor(raw) : raw;
    hits = []; g.clearRect(0, 0, W, H); sc = (DRAW[L.layout] ? DRAW[L.layout](L, pos, calm) : EXT[L.layout]({g, W, H, L, pos, calm, rd, ink, text, window_, ball, hits, tick, pitchSpan, T, eventsAt})) || null;
    const st = Math.floor(pos); if (st !== lastStep || L.look !== lastKey){ lastStep = st; lastKey = L.look; const now = eventsAt(st).filter(e => !e.ghost), names = [...new Set(now.map(e => (rd.chan[e.channel] || {}).name || e.channel))];
      cv.setAttribute('aria-label', L.title + '. Bar ' + (Math.floor(st / 16) + 1) + ' of ' + (LOFT.val('song', 'bars') || 0) + ', step ' + (st % 16 + 1) + '. ' + (now.length ? now.length + (now.length === 1 ? ' note: ' : ' notes: ') + names.join(', ') : 'No notes on this step') + '. Arrow keys step through the balls.'); }
    return true; }
  LOFT.on('frame', d => { if (cv.offsetParent === null) return; if (LOFT.calm() && !d.on && Math.floor(d.pos) === lastStep && look() && look().look === lastKey && forced == null) return; draw(); });

  // ---- pointing: the row behind a ball; pressing selects its track and clip; dragging the stream scrubs the song
  const near = (x, y) => { let best = null, bd = 1e9; hits.forEach(hh => { const d = Math.hypot(hh.x - x, hh.y - y) - hh.r; if (d < 7 && d < bd){ bd = d; best = hh; } }); return best; };
  function lensOf(hh){ if (!hh) return LOFT.lens(null); if (hh.act || (!hh.e && !hh.strip)) return LOFT.lens(null); if (hh.strip){ const s = LOFT.find('strips', {strip: hh.strip}); if (s) LOFT.lens({table: 'strips', key: 'strip=' + s.strip, col: 'level', value: s.level, note: s.kind}); return; }
    const e = hh.e, n = LOFT.find('notes', e.pitch ? {pattern: e.pattern, channel: e.channel, step: e.step, pitch: e.pitch} : {pattern: e.pattern, channel: e.channel, step: e.step});
    LOFT.lens({table: 'notes', key: 'pattern=' + e.pattern + ' · channel=' + e.channel + ' · step=' + e.step + (e.pitch ? ' · pitch=' + e.pitch : ''), col: 'velocity', value: n ? n.velocity : e.vel.toFixed(2), note: 'bar ' + (Math.floor(e.abs / 16) + 1) + (e.ghost ? ', did not play this time (chance ' + (n ? n.chance : '') + ')' : e.k ? ', repeat ' + (e.k + 1) : '')}); }
  function choose(hh){ if (!hh) return; if (hh.act){ hh.act(); FEEL.play('tap'); return draw(); } if (!hh.e && !hh.strip) return; if (hh.strip){ LOFT.select('strip', hh.strip); FEEL.play('tap'); return lensOf(hh); } const e = hh.e; cursor = e; if (LOFT.find('tracks', {track: e.channel})) LOFT.select('track', e.channel); LOFT.select('clip', e.clip); FEEL.play('tap'); lensOf(hh);
    LOFT.say(((rd.chan[e.channel] || {}).name || e.channel) + (e.pitch ? ' ' + e.pitch : '') + ', bar ' + (Math.floor(e.abs / 16) + 1) + ', step ' + (e.abs % 16 + 1)); draw(); }
  const xy = ev => { const r = cv.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  cv.addEventListener('pointermove', ev => { const [x, y] = xy(ev); if (drag){ const dx = x - drag.x; if (Math.abs(dx) > 4) drag.moved = true; if (drag.moved && sc && sc.pps){ const bars = LOFT.val('song', 'bars') || 1; LOFT.seek(clamp(Math.round(drag.pos - dx / sc.pps), 0, bars * 16 - 1)); } return; } const hh = near(x, y); cv.style.cursor = hh ? 'pointer' : sc && sc.pps ? 'ew-resize' : 'default'; lensOf(hh); });
  cv.addEventListener('pointerdown', ev => { const [x] = xy(ev); drag = {x, pos: LOFT.pos(), moved: false}; try { cv.setPointerCapture(ev.pointerId); } catch (e) {} });
  cv.addEventListener('pointerup', ev => { const [x, y] = xy(ev), was = drag; drag = null; if (was && !was.moved) choose(near(x, y)); });
  cv.addEventListener('pointerleave', () => { if (!drag) LOFT.lens(null); });
  cv.addEventListener('keydown', ev => { if (ev.key !== 'ArrowRight' && ev.key !== 'ArrowLeft' && ev.key !== 'Enter') return; const list = hits.filter(hh => hh.e).sort((a, b) => a.e.t - b.e.t || a.y - b.y); if (!list.length) return; ev.preventDefault();
    let i = cursor ? list.findIndex(hh => hh.e.abs === cursor.abs && hh.e.channel === cursor.channel && hh.e.pitch === cursor.pitch && hh.e.k === cursor.k) : -1;
    if (ev.key === 'Enter'){ if (i >= 0) choose(list[i]); return; } if (i < 0) i = ev.key === 'ArrowRight' ? Math.max(0, list.findIndex(hh => hh.e.t >= LOFT.pos())) : list.length - 1; else i = clamp(i + (ev.key === 'ArrowRight' ? 1 : -1), 0, list.length - 1);
    cursor = list[i].e; lensOf(list[i]); const e = cursor; LOFT.say(((rd.chan[e.channel] || {}).name || e.channel) + (e.pitch ? ' ' + e.pitch : '') + ', bar ' + (Math.floor(e.abs / 16) + 1) + ', step ' + (e.abs % 16 + 1) + (e.ghost ? ', did not play' : '')); draw(); });
  picker.addEventListener('keydown', ev => { const bs = [...picker.querySelectorAll('button')], i = bs.indexOf(document.activeElement); if (i < 0) return; const j = ev.key === 'ArrowRight' ? (i + 1) % bs.length : ev.key === 'ArrowLeft' ? (i - 1 + bs.length) % bs.length : -1; if (j >= 0){ ev.preventDefault(); bs[j].click(); picker.querySelectorAll('button')[j].focus(); } });

  paint(); LOFT.on('change', paint); LOFT.on('resize', () => draw()); LOFT.on('seek', () => { lastStep = -1; draw(); });
  LOFT.balls = Object.assign(LOFT.balls || {}, {wear: row => { worn = row || null; ink = {}; paint(); }, wearing: () => worn, draw: at => { forced = at == null ? null : at; lastStep = -1; return draw(at); }, pick, hits: () => hits.slice(),
    drawnAt: abs => hits.filter(hh => hh.e && !hh.e.ghost && hh.e.abs === abs).length, press: i => choose(hits.filter(hh => hh.e)[i])});
  Object.defineProperty(LOFT.balls, 'look', {configurable: true, get: () => { const L = look(); return L ? L.look : null; }});   /* a getter copied by Object.assign would freeze at its first value */
  return {show: () => { lastStep = -1; requestAnimationFrame(() => draw()); }}; });
LOFT.balls = Object.assign(LOFT.balls || {}, {eventsAt, looks, lanesFor, LAYOUTS, shape,
  layout: (name, fn) => { EXT[name] = fn; if (!LAYOUTS.includes(name)) LAYOUTS.push(name); },
  add: row => { if (!EXTRA.some(x => x.look === row.look)) EXTRA.push(row); }});
})();
