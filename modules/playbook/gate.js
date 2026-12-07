// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Playbook's gate: one engine for the page, the build and the tests. build.py runs this same file with node.
//
//   Playbook.index(T)          frames by clock, player and tick; the pitch; who carries the ball
//   Playbook.problems(T)       every problem rules.csv finds in the rows, as {rule, severity, text, clock, player, tick}
//   Playbook.check(T, ops)     what a batch of row changes would add: {after, added, held}; the "frozen" rules read the
//                              batch itself (a clock whose rows were recorded, not planned, keeps them)
//   Playbook.apply(T, ops)     the rows after the batch (a copy; T is not touched)
//   Playbook.shift(T, clock, player, from, to, dx, dy)   the batch that moves one player's run, eased in and out
//   Playbook.brush(T, clock, player, tick, dx, dy)       the batch for a drag at one tick, feathered over 4 ticks
//   Playbook.passes(T, I, clock)  every pass the carriers rows describe: {from, to, release, receive}
//   Playbook.control(I, clock, tick, step)  nearest-player pitch control: {cells, cols, rows, share}
//   Playbook.posAt(I, clock, player, tick)   a position between two frames (tick may be fractional)
//
// Two clocks: "tick" is match time (both clocks share it); clocks.csv says when each clock's rows were recorded.
(function(root){
'use strict';
const say = (msg, v) => String(msg).replace(/\{(\w+)\}/g, (x, k) => (v[k] != null ? v[k] : x));
const r1 = v => Math.round(v * 10) / 10;
const key = f => f.clock + '|' + f.tick + '|' + f.player;

function index(T){
  const pitch = {}; (T.pitch || []).forEach(r => { pitch[r.key] = +r.value; });
  const players = {}; (T.players || []).forEach(p => { players[p.player] = p; });
  const teams = {}; (T.teams || []).forEach(t => { teams[t.team] = t; });
  const clocks = {}; (T.clocks || []).forEach(c => { clocks[c.clock] = c; });
  const at = {}, ticks = {};
  (T.frames || []).forEach(f => {
    const c = (at[f.clock] = at[f.clock] || {}), p = (c[f.player] = c[f.player] || {});
    p[+f.tick] = {x: +f.x, y: +f.y};
    ticks[f.clock] = Math.max(ticks[f.clock] == null ? -1 : ticks[f.clock], +f.tick);
  });
  const carrier = {}; (T.carriers || []).forEach(c => { (carrier[c.clock] = carrier[c.clock] || {})[+c.tick] = c.carrier; });
  return {pitch, players, teams, clocks, at, ticks, carrier, L: pitch.length || 105, W: pitch.width || 68,
          dt: pitch.tick_seconds || 0.5};
}
const nameOf = (I, p) => (I.players[p] ? (I.teams[I.players[p].team] || {}).name + ' ' + I.players[p].number +
  ' (' + I.players[p].role + ')' : p);
const clockName = (I, c) => (I.clocks[c] ? I.clocks[c].name : c);

function segDist(px, py, ax, ay, bx, by){
  const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
  const u = L2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / L2)) : 0;
  return Math.hypot(px - ax - u * dx, py - ay - u * dy);
}

function passes(T, I, clock){
  I = I || index(T);
  const car = I.carrier[clock] || {}, out = [];
  let last = null, lastT = -1;
  for (let t = 0; t <= (I.ticks[clock] || 0); t++){
    const c = car[t];
    if (c && c !== last){ if (last) out.push({from: last, to: c, release: lastT, receive: t}); last = c; }
    if (c) lastT = t;
  }
  return out;
}

// where a player is at a tick that may fall between two frames (playback runs between ticks)
function posAt(I, clock, p, t){
  const ts = (I.at[clock] || {})[p]; if (!ts) return null;
  const a = Math.floor(t), b = Math.ceil(t), A = ts[a], B = ts[b];
  if (!A || !B || a === b) return A || B || null;
  const u = t - a; return {x: A.x + (B.x - A.x) * u, y: A.y + (B.y - A.y) * u};
}

function control(I, clock, tick, step){
  step = step || 1;
  const cols = Math.ceil(I.L / step), rows = Math.ceil(I.W / step), cells = new Uint8Array(cols * rows);
  const pts = [];
  Object.keys(I.at[clock] || {}).forEach(p => {
    const pl = I.players[p], f = posAt(I, clock, p, tick);
    if (pl && f) pts.push([f.x, f.y, pl.team === (I.order || order(I))[0] ? 1 : 2]);
  });
  let mine = 0;
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++){
    const x = (i + 0.5) * step, y = (j + 0.5) * step;
    let best = 1e9, who = 0;
    for (const q of pts){ const d = (q[0] - x) * (q[0] - x) + (q[1] - y) * (q[1] - y); if (d < best){ best = d; who = q[2]; } }
    cells[j * cols + i] = who; if (who === 1) mine++;
  }
  return {cells, cols, rows, step, share: cells.length ? mine / cells.length : 0};
}
const order = I => { I.order = Object.keys(I.teams); return I.order; };

// ---- the readers: one per kind of rule ----
const KIND = {
  ref(rule, T, I, out){
    (T.frames || []).forEach(f => { if (f.player !== 'ball' && !I.players[f.player])
      out(rule, {clock: f.clock, player: f.player, tick: f.tick}); });
  },
  bounds(rule, T, I, out){
    const m = +rule.param || 0;
    Object.entries(I.at).forEach(([c, ps]) => Object.entries(ps).forEach(([p, ts]) => {
      if (p === 'ball') return;
      Object.entries(ts).forEach(([t, f]) => {
        const off = Math.max(-f.x, f.x - I.L, -f.y, f.y - I.W);
        if (off > m) out(rule, {clock: c, player: p, tick: +t, off: r1(off)});
      });
    }));
  },
  speed(rule, T, I, out){
    const top = +rule.param || 11;
    Object.entries(I.at).forEach(([c, ps]) => Object.entries(ps).forEach(([p, ts]) => {
      if (p === 'ball') return;
      for (let t = 1; t <= (I.ticks[c] || 0); t++){
        const a = ts[t - 1], b = ts[t]; if (!a || !b) continue;
        const m = Math.hypot(b.x - a.x, b.y - a.y), mps = m / I.dt;
        if (mps > top + 1e-9) out(rule, {clock: c, player: p, tick: t, from: t - 1, m: r1(m), mps: r1(mps)});
      }
    }));
  },
  complete(rule, T, I, out){
    Object.keys(I.at).forEach(c => Object.keys(I.players).forEach(p => {
      for (let t = 0; t <= (I.ticks[c] || 0); t++) if (!((I.at[c][p] || {})[t])) out(rule, {clock: c, player: p, tick: t});
    }));
  },
  near(rule, T, I, out){
    const lim = +rule.param || 2;
    Object.entries(I.carrier).forEach(([c, byT]) => Object.entries(byT).forEach(([t, p]) => {
      if (!p) return;
      const a = (I.at[c][p] || {})[t], b = (I.at[c].ball || {})[t]; if (!a || !b) return;
      const m = Math.hypot(a.x - b.x, a.y - b.y);
      if (m > lim) out(rule, {clock: c, player: p, tick: +t, m: r1(m)});
    }));
  },
  lane(rule, T, I, out){
    const lim = +rule.param || 2;
    Object.keys(I.carrier).forEach(c => passes(T, I, c).forEach(ps => {
      const A = (I.at[c][ps.from] || {})[ps.release], B = (I.at[c][ps.to] || {})[ps.receive];
      const team = (I.players[ps.from] || {}).team; if (!A || !B) return;
      let best = null;
      // a defender standing on the receiver is marking him, not cutting the lane: stop 2 m short of the receiver
      const len = Math.hypot(B.x - A.x, B.y - A.y), k = len > 2 ? (len - 2) / len : 0;
      const E = {x: A.x + (B.x - A.x) * k, y: A.y + (B.y - A.y) * k};
      for (let t = ps.release; t < ps.receive; t++){
        const u = ps.receive > ps.release ? (t - ps.release) / (ps.receive - ps.release) : 1;
        Object.entries(I.at[c]).forEach(([p, ts]) => {
          const pl = I.players[p]; if (!pl || pl.team === team || !ts[t]) return;
          // only the stretch of the lane the ball has not yet passed counts
          const bx = A.x + (B.x - A.x) * u, by = A.y + (B.y - A.y) * u;
          if (u > k) return;
          const d = segDist(ts[t].x, ts[t].y, bx, by, E.x, E.y);
          if (d < lim && (!best || d < best.d)) best = {d, p, t};
        });
      }
      if (best) out(rule, {clock: c, player: ps.from, tick: ps.release, from: nameOf(I, ps.from), to: nameOf(I, ps.to),
        by: nameOf(I, best.p), m: r1(best.d), blocker: best.p});
    }));
  },
  frozen(){ /* reads batches, not rows: see check() */ },
};

function problems(T, I){
  I = I || index(T);
  const found = [];
  (T.rules || []).forEach(rule => {
    const k = KIND[rule.kind]; if (!k) return;
    k(rule, T, I, (r, v) => {
      v.name = nameOf(I, v.player); v.clockname = clockName(I, v.clock); v.param = r.param;
      found.push(Object.assign({rule: r.rule, severity: r.severity, text: say(r.message, v)}, v));
    });
  });
  return found;
}

function apply(T, ops){
  const U = Object.assign({}, T, {frames: T.frames.slice()});
  const pos = {}; U.frames.forEach((f, i) => { pos[key(f)] = i; });
  ops.forEach(o => {
    if (o.table !== 'frames') return;
    if (o.op === 'replace'){ const i = pos[key(o.old)]; if (i != null) U.frames[i] = o.row; }
    else if (o.op === 'add'){ pos[key(o.row)] = U.frames.length; U.frames.push(o.row); }
    else if (o.op === 'remove'){ const i = pos[key(o.old)]; if (i != null){ U.frames.splice(i, 1);
      Object.keys(pos).forEach(k => { if (pos[k] > i) pos[k]--; }); delete pos[key(o.old)]; } }
  });
  return U;
}
const sig = p => p.rule + '|' + p.text;
function check(T, ops){
  const I0 = index(T), before = new Set(problems(T, I0).map(sig));
  const U = apply(T, ops), I = index(U), after = problems(U, I);
  const added = after.filter(p => !before.has(sig(p)));
  (T.rules || []).filter(r => r.kind === 'frozen').forEach(r => {
    const locked = String(r.param).split('|');
    const seen = {};
    ops.forEach(o => { const f = o.row || o.old; if (f && locked.indexOf(f.clock) >= 0 && !seen[f.clock + f.player]){
      seen[f.clock + f.player] = 1;
      const v = {clock: f.clock, player: f.player, tick: +f.tick, name: nameOf(I0, f.player),
        clockname: clockName(I0, f.clock), recorded: (I0.clocks[f.clock] || {}).recorded_at || '?'};
      added.push(Object.assign({rule: r.rule, severity: r.severity, text: say(r.message, v)}, v));
    }});
  });
  return {after, added, held: added.filter(p => p.severity === 'hold'), rows: U};
}

const ease = u => u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u);
function moveOps(T, clock, player, weight, dx, dy){
  const ops = [];
  T.frames.forEach(f => {
    if (f.clock !== clock || f.player !== player) return;
    const w = weight(+f.tick); if (!w) return;
    const row = Object.assign({}, f, {x: String(r2(+f.x + dx * w)), y: String(r2(+f.y + dy * w))});
    if (row.x !== f.x || row.y !== f.y) ops.push({op: 'replace', table: 'frames', old: f, row});
  });
  return ops;
}
const r2 = v => Math.round(v * 100) / 100;
function shift(T, clock, player, a, b, dx, dy){
  a = +a; b = +b;
  return moveOps(T, clock, player, t => t >= a && t <= b ? 1 : t < a ? ease(1 - (a - t) / 4) : ease(1 - (t - b) / 4), +dx, +dy);
}
function brush(T, clock, player, tick, dx, dy){
  return moveOps(T, clock, player, t => ease(1 - Math.abs(t - tick) / 5), dx, dy);
}
function invert(ops){ return ops.slice().reverse().map(o => o.op === 'replace' ? {op: 'replace', table: o.table, old: o.row, row: o.old}
  : o.op === 'add' ? {op: 'remove', table: o.table, old: o.row} : {op: 'add', table: o.table, row: o.old}); }

const api = {index, posAt, problems, check, apply, shift, brush, invert, passes, control, nameOf, clockName, say};
if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Playbook = api;
})(typeof window !== 'undefined' ? window : this);
