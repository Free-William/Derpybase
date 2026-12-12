// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, wild: more ways to draw the song, and "Do something wild". Every one is a row of wild/wild.csv. A row of
// kind look is one more look in the Bubbles picker with every song (strings, a cat choir). A row of kind wild is a
// face of the die: the button rolls it (the browser's own random numbers, nothing chosen ahead) and puts that row
// on, which is a look to draw and, where the row names one, a skin for the whole studio. Each layout here draws the
// same notes the song plays (the Bubbles view hands them over), so none of them keeps its own song.
// With less motion asked for nothing tumbles, sways or bops: the die shows its face at once and the pictures step.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL; if (!LOFT || !LOFT.balls || !LOFT.balls.layout) return;
const h = LOFT.h, TAU = Math.PI * 2, clamp = LOFT.clamp, ROWS = window.LOFT_WILD || [];
const LOOKS = ROWS.filter(r => r.kind === 'look'), FACES = ROWS.filter(r => r.kind === 'wild').sort((a, b) => a.face - b.face);
const rnd = n => { const x = Math.sin(n * 12.9898) * 43758.5453; return x - Math.floor(x); };
const mix = (a, b, t) => { const p = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)), A = p(a), B = p(b); return 'rgb(' + A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',') + ')'; };
// how loud a lane is right now, from the notes alone: a note counts in full while held and fades over the next two steps
const level = (evs, pos, ok) => { let lv = 0; evs.forEach(e => { if (e.ghost || !ok(e)) return; const age = pos - e.t; if (age < 0) return; lv = Math.max(lv, e.vel * (age < e.hold ? 1 : Math.max(0, 1 - (age - e.hold) / 2))); }); return lv; };
const frame = c => { const left = 76, top = 8, bot = 22, x0 = left + (c.W - left) * .2, ahead = clamp(Math.round((c.W - x0) / 22), 12, 44), pps = (c.W - x0 - 8) / ahead, back = Math.ceil((x0 - left) / pps), lanes = c.rd.lanes, lh = (c.H - top - bot) / lanes.length; return {left, top, bot, x0, ahead, pps, back, lanes, lh}; };

// ---- strings: a string per channel; a note is a bead that slides down its string and plucks it at the bridge
LOFT.balls.layout('strings', c => { const g = c.g, F = frame(c), evs = c.window_(c.pos, F.back + 8, F.ahead), right = c.W - 8;
  g.fillStyle = c.ink.line; g.globalAlpha = .5; g.fillRect(F.x0 - 3, F.top, 6, c.H - F.top - F.bot); g.globalAlpha = 1;
  F.lanes.forEach((l, i) => { const y = F.top + (i + .5) * F.lh, lv = level(evs, c.pos, e => c.rd.lane(e) === i), amp = c.calm ? 0 : lv * Math.min(F.lh * .32, 12);
    c.text(l.name, 8, y, c.ink.ink); g.beginPath(); g.arc(F.left - 8, y, 3.5, 0, TAU); g.fillStyle = c.ink.muted; g.fill();
    g.beginPath(); g.moveTo(F.left - 8, y); for (let x = F.left; x <= right; x += 6){ const u = (x - F.left) / (right - F.left); g.lineTo(x, y + amp * Math.sin(Math.PI * u * 3) * Math.sin(c.tick * .9 + i * 2)); }
    g.strokeStyle = l.color || c.ink.muted; g.lineWidth = 1.2 + i * .25 + (c.calm ? 3 * lv : lv); g.globalAlpha = .55 + .45 * lv; g.stroke(); g.globalAlpha = 1; });
  evs.forEach(e => { const d = e.t - c.pos, x = F.x0 + d * F.pps, i = c.rd.lane(e); if (i == null || x < F.left - 6 || x > c.W + 6) return; const y = F.top + (i + .5) * F.lh, r = Math.min(c.rd.size(e), F.lh * .4), hit = d <= 0 && d > -1.2;
    if (!e.ghost && d > 0){ g.globalAlpha = .3; g.strokeStyle = c.rd.color(e); g.lineWidth = Math.max(2, r * .9); g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + e.hold * F.pps, y); g.stroke(); g.globalAlpha = 1; }
    c.ball(c.L, e, x, y, r * (hit && !c.calm ? 1.5 + d / 2.4 : 1), (d < 0 ? clamp(1 + d / F.back, 0, 1) * .6 + .1 : 1) * (e.ghost ? .8 : 1), hit ? (c.calm ? .35 : -d / 1.2) : 0); });
  return {pps: F.pps}; });

// ---- cats: one per channel; it sings (mouth open, eyes shut, a hop) while its channel sounds and the notes float off
LOFT.balls.layout('cats', c => { const g = c.g, lanes = c.rd.lanes, n = lanes.length, rowsN = c.W / n < 74 && c.H > 220 ? 2 : 1, per = Math.ceil(n / rowsN), cw = c.W / per, rh = (c.H - 4) / rowsN, R = Math.max(10, Math.min(cw * .3, rh * .26)), evs = c.window_(c.pos, 9, 0);
  lanes.forEach((l, i) => { const lv = level(evs, c.pos, e => c.rd.lane(e) === i), cx = cw * (i % per + .5), cy = rh * (Math.floor(i / per) + .56) - (c.calm ? 0 : lv * R * .3), col = l.color || '#777';
    g.fillStyle = col; g.beginPath(); g.ellipse(cx, cy + R * 1.25, R * .8, R * .62, 0, 0, TAU); g.fill();                                   /* body */
    [-1, 1].forEach(s => { g.beginPath(); g.moveTo(cx + s * R * .92, cy - R * .25); g.lineTo(cx + s * R * .78, cy - R * 1.25); g.lineTo(cx + s * R * .22, cy - R * .78); g.closePath(); g.fill(); });   /* ears */
    g.beginPath(); g.ellipse(cx, cy, R * 1.05, R * .9, 0, 0, TAU); g.fill();                                                                /* head */
    g.strokeStyle = c.ink.panel; g.fillStyle = c.ink.panel; g.lineWidth = Math.max(1.2, R * .08); g.lineCap = 'round';
    [-1, 1].forEach(s => { const ex = cx + s * R * .42, ey = cy - R * .15; g.beginPath(); if (lv > .35) g.arc(ex, ey + R * .1, R * .16, Math.PI * 1.1, Math.PI * 1.9); else g.arc(ex, ey, R * .1, 0, TAU); lv > .35 ? g.stroke() : g.fill();
      g.beginPath(); g.moveTo(cx + s * R * .5, cy + R * .2); g.lineTo(cx + s * R * 1.3, cy + R * .1); g.moveTo(cx + s * R * .5, cy + R * .3); g.lineTo(cx + s * R * 1.3, cy + R * .4); g.globalAlpha = .7; g.stroke(); g.globalAlpha = 1; });
    g.beginPath(); g.ellipse(cx, cy + R * .42, R * .2, R * (.05 + .3 * lv), 0, 0, TAU); g.fillStyle = '#2a1014'; g.fill();                   /* mouth */
    c.text(l.name, cx, rh * (Math.floor(i / per) + 1) - 7, c.ink.ink, 'center'); c.hits.push({x: cx, y: cy, r: R, strip: l.id});
    evs.forEach(e => { if (c.rd.lane(e) !== i) return; const age = c.pos - e.t; if (age < 0 || age > 8) return; const k = c.calm ? Math.floor(age) : age, side = rnd(e.abs + i * 7) > .5 ? 1 : -1;
      c.ball(c.L, e, cx + side * (R * .5 + k * cw * .045) + (c.calm ? 0 : Math.sin(k * 1.3 + e.abs) * 3), cy - R * .2 - k * rh * .055, Math.min(c.rd.size(e) * .7, 7), clamp(1 - age / 8, 0, 1) * (e.ghost ? .7 : 1), age < 1 && !c.calm ? age : 0); }); }); });

// ---- grill: a skewer per channel; a note is a chunk that browns as it nears the fire and chars once it has passed
LOFT.balls.layout('grill', c => { const g = c.g, F = frame(c), evs = c.window_(c.pos, F.back + 2, F.ahead);
  F.lanes.forEach((l, i) => { const y = F.top + (i + .5) * F.lh, lv = level(evs, c.pos, e => c.rd.lane(e) === i);
    c.text(l.name, 8, y, c.ink.ink); g.strokeStyle = '#8d8f98'; g.lineWidth = 2.5; g.lineCap = 'round'; g.beginPath(); g.moveTo(F.left - 6, y); g.lineTo(c.W - 4, y); g.stroke();
    for (let k = 0; k < 3; k++){ const fh = (6 + F.lh * .38 * (.35 + lv)) * (c.calm ? 1 : .75 + .25 * Math.sin(c.tick * .5 + i + k * 2)), fx = F.x0 + (k - 1) * 5; g.beginPath(); g.moveTo(fx - 4, y + F.lh * .45); g.quadraticCurveTo(fx - 5, y + F.lh * .45 - fh * .5, fx, y + F.lh * .45 - fh); g.quadraticCurveTo(fx + 5, y + F.lh * .45 - fh * .5, fx + 4, y + F.lh * .45); g.closePath(); g.fillStyle = k === 1 ? '#ffc23a' : '#f2631d'; g.globalAlpha = .55 + .45 * lv; g.fill(); g.globalAlpha = 1; } });
  evs.forEach(e => { const d = e.t - c.pos, x = F.x0 + d * F.pps, i = c.rd.lane(e); if (i == null || x < F.left - 6 || x > c.W + 6) return; const y = F.top + (i + .5) * F.lh, r = Math.min(c.rd.size(e) * 1.15, F.lh * .4), done = d > 0 ? clamp(1 - d / F.ahead, 0, 1) * .75 : 1, col = d < 0 ? mix('#8a4b2a', '#3a1d12', clamp(-d / F.back, 0, 1)) : mix('#e0556d', '#8a4b2a', done);
    g.globalAlpha = e.ghost ? .45 : 1; g.fillStyle = col; g.beginPath(); if (e.midi == null) g.arc(x, y, r, 0, TAU); else g.roundRect(x - r, y - r * .85, 2 * r, r * 1.7, r * .35); g.fill();
    g.strokeStyle = d < 0 ? '#1d0d08' : '#fbe9e1'; g.lineWidth = 1.5; g.globalAlpha *= .8; g.beginPath(); g.moveTo(x - r * .5, y - r * .45); g.lineTo(x + r * .1, y + r * .45); g.moveTo(x + r * .05, y - r * .45); g.lineTo(x + r * .6, y + r * .35); g.stroke(); g.globalAlpha = 1;
    c.hits.push({x, y, r, e}); });
  return {pps: F.pps}; });

// ---- walkers: the crossing. Pitched notes are the ground (a held note is ground for as long as it is held), a rest is a
// gap, and a press on a gap lays a plank. A sprout on a gap with no plank floats over on a balloon; both are counted.
const planks = new Set(), game = {rides: 0, last: {}};
LOFT.on('change', () => { planks.clear(); game.rides = 0; game.last = {}; });
LOFT.balls.layout('walkers', c => { const g = c.g, x0 = c.W * .5, ahead = clamp(Math.round((c.W - x0) / 20), 10, 40), pps = (c.W - x0) / ahead, back = Math.ceil(x0 / pps), [plo, phi] = c.pitchSpan(), base = c.H - 30, top = {}, drum = level(c.window_(c.pos, 2, 0), c.pos, e => e.midi == null);
  const kinds = c.T('channels').filter(ch => ch.kind === 'lead' || ch.kind === 'bass').map(ch => ch.channel);   /* the tune and the bass are the ground where the song has them, else every pitched note */
  c.window_(c.pos, back + 17, ahead + 1).forEach(e => { if (e.ghost || e.midi == null || (kinds.length && !kinds.includes(e.channel))) return; for (let a = Math.floor(e.t); a < e.t + e.hold - .01; a++) if (!top[a] || e.midi > top[a].midi) top[a] = e; });
  const yOf = e => base - 14 - Math.round(clamp((e.midi - plo) / (phi - plo), 0, 1) * (c.H * .42) / 6) * 6;
  g.strokeStyle = c.ink.accent; g.globalAlpha = .5; g.lineWidth = 1.5; g.beginPath(); for (let x = 0; x <= c.W; x += 8) g[x ? 'lineTo' : 'moveTo'](x, base + 12 + (c.calm ? 0 : Math.sin(x / 18 + c.tick / 14) * 2)); g.stroke(); g.globalAlpha = 1;
  for (let a = Math.max(0, Math.floor(c.pos - back)); a <= c.pos + ahead; a++){ const x = x0 + (a - c.pos) * pps, e = top[a];
    if (e){ const y = yOf(e); g.fillStyle = c.rd.color(e); g.globalAlpha = .8; g.fillRect(x, y, pps + .5, base + 8 - y); g.globalAlpha = 1; g.fillStyle = c.ink.ink; g.globalAlpha = .25; g.fillRect(x, y, pps + .5, 3); g.globalAlpha = 1; if (Math.floor(e.t) === a) c.hits.push({x: x + pps / 2, y: y + 4, r: 5, e}); }
    else if (planks.has(a)){ g.fillStyle = '#b98a4a'; g.fillRect(x - .5, base - 20, pps + 1, 5); g.fillStyle = '#7a5a2c'; g.fillRect(x + pps / 2 - 1, base - 15, 2, 23); }
    else c.hits.push({x: x + pps / 2, y: base - 12, r: Math.max(7, pps / 2), act: () => planks.add(a)}); }
  const bars = LOFT.val('song', 'bars') || 0;
  for (let k = 0; k < 5; k++){ const x = x0 - k * 30 - 8, a = Math.floor(c.pos + (x - x0) / pps); if (a < 0 || a >= bars * 16) continue; const e = top[a], plank = planks.has(a), gy = e ? yOf(e) : base - 20, ride = !e && !plank, hop = c.calm ? 0 : drum * 5 * Math.abs(Math.sin((c.pos + k * .3) * Math.PI)), y = gy - 9 - hop - (ride ? 10 : 0), sw = c.calm ? 0 : Math.sin(c.pos * Math.PI + k) * 3, col = ['#3d9a5f', '#d98a1f', '#4b74d1', '#c2497a', '#7a59c7'][k];
    if (LOFT.playing && ride && game.last[k] !== a){ if (!game.last['r' + k]) game.rides++; game.last['r' + k] = 1; } else if (!ride) game.last['r' + k] = 0; game.last[k] = a;
    if (ride){ g.strokeStyle = c.ink.muted; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y - 6); g.lineTo(x, y - 16); g.stroke(); g.fillStyle = '#e4572e'; g.beginPath(); g.ellipse(x, y - 23, 6, 7.5, 0, 0, TAU); g.fill(); }
    else { g.strokeStyle = c.ink.ink; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x - 2, y + 5); g.lineTo(x - 2 - sw, y + 9 + hop * 0); g.moveTo(x + 2, y + 5); g.lineTo(x + 2 + sw, y + 9); g.stroke(); }
    g.fillStyle = col; g.beginPath(); g.arc(x, y, 6.5, 0, TAU); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 2, y - 1, 2.6, 0, TAU); g.fill(); g.fillStyle = '#16161c'; g.beginPath(); g.arc(x + 2.8, y - 1, 1.2, 0, TAU); g.fill();
    g.strokeStyle = '#3d9a5f'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x - 1, y - 6); g.quadraticCurveTo(x - 2, y - 11, x - 6, y - 11); g.stroke(); }
  c.text('The crossing', 12, 14, c.ink.ink, 'left', '600 13px Inter,system-ui,sans-serif'); c.text('planks laid ' + planks.size + '   balloon rides ' + game.rides, 12, 31, c.ink.muted);
  c.text('press a gap to lay a plank', c.W - 12, 14, c.ink.muted, 'right');
  return {pps}; });

// ---- fireworks: a note is a rocket that bursts on its beat; higher notes burst higher, harder ones burst wider
LOFT.balls.layout('fireworks', c => { const g = c.g, [plo, phi] = c.pitchSpan(), m = 30, floor = c.H - 26;
  for (let k = 0; k < 14; k++){ const w = c.W / 14, bh = 10 + rnd(k + 3) * 26; g.fillStyle = '#1c2150'; g.fillRect(k * w, c.H - bh, w - 2, bh); g.fillStyle = '#ffd166'; g.globalAlpha = .7; for (let j = 0; j < 3; j++) if (rnd(k * 9 + j) > .4) g.fillRect(k * w + 6 + j * (w - 16) / 3, c.H - bh + 5, 3, 3); g.globalAlpha = 1; }
  c.window_(c.pos, 9, 5).forEach(e => { if (e.ghost) return; const d = e.t - c.pos, f = e.midi == null ? .12 + rnd(e.abs * 3.1 + e.channel.length) * .2 : .3 + .7 * clamp((e.midi - plo) / (phi - plo), 0, 1), x = m + (c.W - 2 * m) * (e.midi == null ? rnd(e.abs * 1.7 + e.channel.length * 5) : (rnd(e.midi * 7.3) * .6 + rnd(e.abs) * .4)), yB = floor - f * (floor - 24), col = c.rd.color(e);
    if (d > 0){ if (d > 5) return; const u = c.calm ? Math.floor(d) / 5 : d / 5, y = yB + (floor - yB) * u * u; g.strokeStyle = col; g.globalAlpha = .5; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x, y); g.lineTo(x, Math.min(floor, y + 12)); g.stroke(); g.globalAlpha = 1; g.fillStyle = col; g.beginPath(); g.arc(x, y, 2, 0, TAU); g.fill(); return; }
    const age = -d, life = 5 + e.hold; if (age > life) return; const N = 8 + Math.round(e.vel * 10), u = c.calm ? 1 : 1 - Math.pow(1 - clamp(age / 2.5, 0, 1), 2), R = (10 + e.vel * 34) * u, a = clamp(1 - age / life, 0, 1);
    g.fillStyle = col; for (let k = 0; k < N; k++){ const an = k * TAU / N + rnd(e.abs + k) * .4; g.globalAlpha = a; g.beginPath(); g.arc(x + Math.cos(an) * R, yB + Math.sin(an) * R + (c.calm ? 0 : age * age * .5), 1.4 + e.vel * 1.4, 0, TAU); g.fill(); }
    if (age < 1){ g.globalAlpha = c.calm ? .6 : 1 - age; g.beginPath(); g.arc(x, yB, 3 + e.vel * 4, 0, TAU); g.fillStyle = '#ffffff'; g.fill(); } g.globalAlpha = 1; c.hits.push({x, y: yB, r: 8, e}); }); });

// ---- sea: a fish per channel; a note drifts in as a crumb, and the fish that eats it blows a bubble
LOFT.balls.layout('sea', c => { const g = c.g, F = frame(c), evs = c.window_(c.pos, 9, F.ahead), fx0 = Math.max(F.left + 30, c.W * .3), pps = (c.W - fx0 - 20) / F.ahead;
  for (let k = 0; k < 9; k++){ const x = c.W * (k + .5) / 9, hh = 16 + rnd(k) * 30, sway = c.calm ? 0 : Math.sin(c.tick / 30 + k) * 6; g.strokeStyle = '#2f9e7a'; g.globalAlpha = .55; g.lineWidth = 3; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, c.H); g.quadraticCurveTo(x + sway, c.H - hh / 2, x + sway * 1.6, c.H - hh); g.stroke(); g.globalAlpha = 1; }
  F.lanes.forEach((l, i) => { const lv = level(evs, c.pos, e => c.rd.lane(e) === i), y = F.top + (i + .5) * F.lh + (c.calm ? 0 : Math.sin(c.tick / 45 + i * 1.9) * 2), R = Math.min(F.lh * .3, 13) * (1 + .35 * lv), col = l.color || '#888', wag = c.calm ? 0 : Math.sin(c.tick * .35 + i) * R * .3;
    c.text(l.name, 8, y, c.ink.ink); g.fillStyle = col; g.beginPath(); g.ellipse(fx0, y, R * 1.5, R * .85, 0, 0, TAU); g.fill(); g.beginPath(); g.moveTo(fx0 - R * 1.3, y); g.lineTo(fx0 - R * 2.4, y - R * .8 + wag); g.lineTo(fx0 - R * 2.4, y + R * .8 + wag); g.closePath(); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(fx0 + R * .8, y - R * .2, R * .26, 0, TAU); g.fill(); g.fillStyle = '#10202a'; g.beginPath(); g.arc(fx0 + R * .88, y - R * .2, R * .12, 0, TAU); g.fill();
    if (lv > .3){ g.fillStyle = '#10202a'; g.beginPath(); g.ellipse(fx0 + R * 1.42, y + R * .15, R * .14, R * .3 * lv, 0, 0, TAU); g.fill(); } c.hits.push({x: fx0, y, r: R * 1.5, strip: l.id}); });
  evs.forEach(e => { const i = c.rd.lane(e); if (i == null) return; const d = e.t - c.pos, y = F.top + (i + .5) * F.lh, col = c.rd.color(e), r = Math.min(c.rd.size(e) * .8, F.lh * .3);
    if (d > 0){ const x = fx0 + 22 + d * pps; g.globalAlpha = e.ghost ? .35 : .9; g.fillStyle = col; g.beginPath(); g.arc(x, y + (c.calm ? 0 : Math.sin(d + e.abs) * 2), r * .55, 0, TAU); g.fill(); g.globalAlpha = 1; c.hits.push({x, y, r: r * .55, e}); return; }
    if (e.ghost) return; const age = c.calm ? Math.floor(-d) : -d; if (age > 8) return; const x = fx0 + 24 + age * 5 + (c.calm ? 0 : Math.sin(age * 1.4 + e.abs) * 4), by = y - age * F.lh * .12 - age * age * .5;
    g.globalAlpha = clamp(1 - age / 8, 0, 1); g.strokeStyle = '#ffffff'; g.lineWidth = 1.5; g.fillStyle = col; g.beginPath(); g.arc(x, by, r, 0, TAU); g.globalAlpha *= .45; g.fill(); g.globalAlpha = clamp(1 - age / 8, 0, 1); g.stroke(); g.globalAlpha = 1; c.hits.push({x, y: by, r, e}); }); });

// ---- garden: a bed per channel; a note is a bud that opens into a flower on its beat, taller for a higher note
LOFT.balls.layout('garden', c => { const g = c.g, F = frame(c), [plo, phi] = c.pitchSpan(), evs = c.window_(c.pos, F.back + 2, F.ahead);
  F.lanes.forEach((l, i) => { const y = F.top + (i + 1) * F.lh - 3; c.text(l.name, 8, y - F.lh / 2 + 3, c.ink.ink); g.fillStyle = '#7a5a3a'; g.globalAlpha = .55; g.fillRect(F.left - 4, y, c.W - F.left + 4, 3); g.globalAlpha = 1; });
  g.strokeStyle = c.ink.accent; g.lineWidth = 1.5; g.globalAlpha = .6; g.beginPath(); g.moveTo(F.x0, F.top); g.lineTo(F.x0, c.H - F.bot); g.stroke(); g.globalAlpha = 1;
  evs.forEach(e => { const d = e.t - c.pos, x = F.x0 + d * F.pps, i = c.rd.lane(e); if (i == null || x < F.left - 6 || x > c.W + 6) return; const soil = F.top + (i + 1) * F.lh - 3, f = e.midi == null ? .3 + .25 * rnd(e.channel.length * 3.3) : .35 + .65 * clamp((e.midi - plo) / (phi - plo), 0, 1), full = (F.lh - 14) * f;
    const open = d > 0 ? 0 : c.calm ? 1 : clamp(-d / .8, 0, 1), grown = d > 0 ? .25 + .35 * clamp(1 - d / F.ahead, 0, 1) : .6 + .4 * open, top = soil - full * grown, a = (d < 0 ? .35 + .65 * clamp(1 + d / F.back, 0, 1) : 1) * (e.ghost ? .45 : 1), col = c.rd.color(e), pr = Math.min(2 + c.rd.size(e) * .45, F.lh * .22);
    g.globalAlpha = a; g.strokeStyle = '#3d9a5f'; g.lineWidth = 1.6; g.beginPath(); g.moveTo(x, soil); g.lineTo(x, top); g.stroke();
    if (open > 0){ const P = 5 + (c.rd.order[e.channel] || 0) % 4; g.fillStyle = col; for (let k = 0; k < P; k++){ const an = k * TAU / P - Math.PI / 2; g.beginPath(); g.arc(x + Math.cos(an) * pr * open, top + Math.sin(an) * pr * open, pr * .62 * open + .5, 0, TAU); g.fill(); } g.fillStyle = '#ffd166'; g.beginPath(); g.arc(x, top, pr * .45, 0, TAU); g.fill(); }
    else { g.fillStyle = '#3d9a5f'; g.beginPath(); g.ellipse(x, top, 2.2, 3.4, 0, 0, TAU); g.fill(); }
    g.globalAlpha = 1; c.hits.push({x, y: top, r: Math.max(5, pr), e}); });
  return {pps: F.pps}; });

LOOKS.forEach(r => LOFT.balls.add(Object.assign({look: r.wild}, r)));

// ---- do something wild: roll, then put the face that came up on
const app = () => document.querySelector('.lf-app');
let on = null, rolling = false, bopT = 0;
const randInt = n => { const lim = Math.floor(4294967296 / n) * n, b = new Uint32Array(1); do crypto.getRandomValues(b); while (b[0] >= lim); return b[0] % n; };
const PIPS = [[], [4], [0, 8], [0, 4, 8], [0, 2, 6, 8], [0, 2, 4, 6, 8], [0, 2, 3, 5, 6, 8]];
const die = k => { const d = h('div.wd-die', {'aria-hidden': 'true'}); for (let i = 0; i < 9; i++) d.appendChild(h('i', {class: FACES.length === 6 && PIPS[k + 1].includes(i) ? 'on' : ''})); if (FACES.length !== 6) d.appendChild(h('b', {text: String(k + 1)})); return d; };
function put(id){ const row = FACES.find(f => f.wild === id) || null, a = app(), els = [a, document.body].filter(Boolean); els.forEach(el => [...el.classList].forEach(cl => { if (cl.indexOf('wild-') === 0) el.classList.remove(cl); }));
  on = row; if (row){ if (row.skin) els.forEach(el => el.classList.add('wild-' + row.skin));   /* on the page too, so the skin reaches DERPYBase Studio's own panels when Groovy is hosted there */ if (LOFT.openPanel && !document.querySelector('.bl-cv')) LOFT.openPanel('balls'); if (LOFT.balls.wear) LOFT.balls.wear(Object.assign({look: 'wild:' + row.wild}, row)); } else if (LOFT.balls.wear) LOFT.balls.wear(null);
  bar(); return row; }
// which face comes up: any of them, each as likely as the next. With a face already on, Roll again is a roll among the others, so it always changes something
const draw = () => { const pool = FACES.map((f, i) => i).filter(i => !on || FACES[i] !== on || FACES.length < 2); return pool[randInt(pool.length)]; };
function roll(){ if (rolling || !FACES.length) return Promise.resolve(null); rolling = true; const k = draw(), stage = document.querySelector('.bl-stage') || app() || document.body, calm = LOFT.calm();
  const face = h('div.wd-face'), list = h('ol.wd-list', {}, ...FACES.map(f => h('li', {text: f.title}))), box = h('div.wd-roll', {role: 'status'}, h('p.wd-say', {text: FACES.length === 6 ? 'Rolling a die for it' : 'Spinning for it'}), face, list); stage.appendChild(box);
  const show = i => { while (face.firstChild) face.removeChild(face.firstChild); face.appendChild(die(i)); [...list.children].forEach((li, j) => li.classList.toggle('on', j === i)); };
  return new Promise(done => { const land = () => { show(k); box.classList.add('landed'); box.querySelector('.wd-say').textContent = 'Rolled ' + (k + 1) + ': ' + FACES[k].title; FEEL.play('tap'); LOFT.say('Rolled ' + (k + 1) + ' of ' + FACES.length + ': ' + FACES[k].title + '. ' + FACES[k].about);
      setTimeout(() => { box.remove(); rolling = false; put(FACES[k].wild); done(FACES[k].wild); }, calm ? 500 : 1100); };
    if (calm) return land(); let n = 0, at = randInt(FACES.length); const spin = () => { at = (at + 1 + randInt(FACES.length - 1)) % FACES.length; show(at); FEEL.play('tab'); if (++n < 13) setTimeout(spin, 70 + n * 9); else setTimeout(land, 200); }; spin(); }); }
function bar(){ document.querySelectorAll('.bl-bar').forEach(b => { let w = b.querySelector('.wd-bar'); if (!FACES.length){ if (w) w.remove(); return; } if (!w){ w = h('span.wd-bar'); b.appendChild(w); } while (w.firstChild) w.removeChild(w.firstChild);
    w.appendChild(h('button.wd-go', {type: 'button', title: 'Roll for one of ' + FACES.length + ': ' + FACES.map(f => f.title).join(', '), onclick: () => roll()}, on ? 'Roll again' : 'Do something wild'));
    if (on){ w.appendChild(h('span.wd-now', {text: 'Rolled ' + on.face + ': ' + on.title})); w.appendChild(h('button.wd-off', {type: 'button', onclick: () => { put(null); FEEL.play('tab'); }}, 'Back to normal')); } }); }
// the studio dances: every panel bops on the beat (the dance skin); with less motion the skin's own css flashes an edge instead
LOFT.on('step', d => { if (!on || on.skin !== 'dance' || d.abs % 4) return; const a = document.body; a.classList.add('wild-bop'); a.classList.toggle('wild-bop-b', d.abs % 8 === 0); clearTimeout(bopT); bopT = setTimeout(() => a.classList.remove('wild-bop'), 110); });
['ready', 'panel', 'change'].forEach(ev => LOFT.on(ev, () => setTimeout(bar, 0))); setTimeout(bar, 0);
LOFT.wild = {draw, faces: () => FACES.slice(), looks: () => LOOKS.slice(), roll, put, off: () => put(null), get on(){ return on ? on.wild : null; }, get rolling(){ return rolling; }, randInt, planks: () => planks.size, rides: () => game.rides};
})();
