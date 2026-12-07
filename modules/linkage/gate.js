// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Linkage's solver and gate: one engine for the page, the build and the tests (build.py runs this file with node).
//
//   Linkage.solve(T, id, deg, prev)   every joint's place when the crank has turned deg degrees, or {lock: joint}
//   Linkage.cycle(T, id, steps)       a whole turn: poses, the traced point's path, and where it locks or flips
//   Linkage.problems(T)               every problem checks.csv finds, as {check, severity, linkage, text, deg, joint}
//
// The rows hold where each joint sits at rest; a bar's length is the distance between its joints at rest, so moving a
// joint's row changes the bars it touches. A free joint is placed from two bars to joints already placed (two circles
// meet in two points; the one nearer where the joint was a moment ago wins, so the machine moves continuously).
(function(root){
'use strict';
const num = v => { const n = parseFloat(v); return isFinite(n) ? n : null; };
const say = (msg, v) => String(msg).replace(/\{(\w+)\}/g, (x, k) => (v[k] != null ? v[k] : x));
const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);

function model(T, id){
  const J = {}; (T.joints || []).filter(j => j.linkage === id).forEach(j => { J[j.joint] = {id: j.joint, kind: j.kind, rest: [num(j.x), num(j.y)]}; });
  const bars = (T.bars || []).filter(b => b.linkage === id && J[b.a] && J[b.b]).map(b => ({a: b.a, b: b.b, len: dist(J[b.a].rest, J[b.b].rest)}));
  const cr = (T.cranks || []).filter(c => c.linkage === id), pts = (T.points || []).filter(p => p.linkage === id);
  // solve order: grounds, the crank joint, then each free joint once two of its bars reach placed joints, points last
  const order = [], placed = new Set(Object.values(J).filter(j => j.kind === 'ground').map(j => j.id)), how = {};
  if (cr[0] && J[cr[0].joint]) placed.add(cr[0].joint);
  let grew = true;
  while (grew){ grew = false;
    Object.values(J).forEach(j => { if (placed.has(j.id) || j.kind !== 'free') return;
      const via = bars.filter(b => (b.a === j.id && placed.has(b.b)) || (b.b === j.id && placed.has(b.a))).map(b => ({other: b.a === j.id ? b.b : b.a, len: b.len}));
      if (via.length >= 2){ placed.add(j.id); order.push(j.id); how[j.id] = via; grew = true; } });
    pts.forEach(p => { if (!placed.has(p.joint) && placed.has(p.from) && placed.has(p.to)){ placed.add(p.joint); order.push(p.joint); how[p.joint] = {point: p}; grew = true; } }); }
  return {id, J, bars, crank: cr[0] || null, cranks: cr, order, how, unplaced: Object.values(J).filter(j => !placed.has(j.id)).map(j => j.id)};
}

function meet(p0, r0, p1, r1){ const dx = p1[0] - p0[0], dy = p1[1] - p0[1], d = Math.hypot(dx, dy); if (d < 1e-9 || d > r0 + r1 + 1e-6 || d < Math.abs(r0 - r1) - 1e-6) return null;
  const a = (r0 * r0 - r1 * r1 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, r0 * r0 - a * a)), mx = p0[0] + a * dx / d, my = p0[1] + a * dy / d;
  return [[mx + h * dy / d, my - h * dx / d], [mx - h * dy / d, my + h * dx / d], h]; }

function solve(M, deg, prev){
  const P = {}, c = M.crank; if (!c) return {lock: '(no crank)'};
  Object.values(M.J).forEach(j => { if (j.kind === 'ground') P[j.id] = j.rest; });
  const ctr = M.J[c.center].rest, r = dist(ctr, M.J[c.joint].rest), a0 = Math.atan2(M.J[c.joint].rest[1] - ctr[1], M.J[c.joint].rest[0] - ctr[0]), a = a0 + (c.dir === '-1' ? -1 : 1) * deg * Math.PI / 180;
  P[c.joint] = [ctr[0] + r * Math.cos(a), ctr[1] + r * Math.sin(a)];
  let flip = null;
  for (const id of M.order){ const h = M.how[id];
    if (h.point){ const f = P[h.point.from], t = P[h.point.to], k = num(h.point.t); P[id] = [f[0] + (t[0] - f[0]) * k, f[1] + (t[1] - f[1]) * k]; continue; }
    const [u, v] = h, s = meet(P[u.other], u.len, P[v.other], v.len); if (!s) return {lock: id, P};
    const was = (prev && prev[id]) || M.J[id].rest, pick = dist(s[0], was) <= dist(s[1], was) ? s[0] : s[1];
    if (prev && prev[id] && dist(pick, was) > Math.max(u.len, v.len) * .5) flip = flip || id;
    P[id] = pick;
    // extra bars on the same joint must still fit (over-constrained machines lock)
    for (const x of h.slice(2)) if (Math.abs(dist(P[x.other], pick) - x.len) > Math.max(.5, x.len * .01)) return {lock: id, P}; }
  return {P, flip};
}

function cycle(T, id, steps){
  const M = model(T, id), n = steps || 360, poses = [], L = (T.linkages || []).find(l => l.linkage === id) || {}; let prev = null, lock = null, flip = null;
  for (let i = 0; i <= n; i++){ const deg = i * 360 / n, s = solve(M, deg, prev); if (s.lock){ lock = {deg: Math.round(deg), joint: s.lock}; break; } if (s.flip && !flip) flip = {deg: Math.round(deg), joint: s.flip}; poses.push(s.P); prev = s.P; }
  return {model: M, poses, lock, flip, path: poses.map(p => p[L.trace]).filter(Boolean)};
}

const READ = {
  ref(T, c, push){ const [ls, rr] = c.param.split('>'), [rt, rc] = rr.split('.');
    ls.split('|').forEach(l => { const [t, col] = l.split('.'); (T[t] || []).forEach(r => { const ok = (T[rt] || []).some(j => j.linkage === r.linkage && j[rc] === r[col]); if (!ok) push(r.linkage, {value: r[col]}); }); }); },
  crank(T, c, push){ (T.linkages || []).forEach(l => { const M = model(T, l.linkage), cr = M.cranks, ok = cr.length === 1 && M.J[cr[0].center] && M.J[cr[0].center].kind === 'ground' && M.J[cr[0].joint] && M.J[cr[0].joint].kind === 'crank';
    if (!ok) push(l.linkage, {n: cr.length}); }); },
  length(T, c, push){ (T.linkages || []).forEach(l => model(T, l.linkage).bars.forEach(b => { if (b.len < num(c.param)) push(l.linkage, {a: b.a, b: b.b, len: b.len.toFixed(2)}); })); },
  determined(T, c, push){ (T.linkages || []).forEach(l => { const M = model(T, l.linkage);
    M.unplaced.forEach(j => push(l.linkage, {joint: j, n: M.bars.filter(b => b.a === j || b.b === j).length}, {joint: j}));
    M.order.forEach(j => { const h = M.how[j]; if (Array.isArray(h) && h.length !== 2) push(l.linkage, {joint: j, n: h.length}, {joint: j}); }); }); },
  turns(T, c, push){ (T.linkages || []).forEach(l => { const M = model(T, l.linkage); if (M.unplaced.length || !M.crank) return; const cy = cycle(T, l.linkage, +c.param || 360); if (cy.lock) push(l.linkage, cy.lock, cy.lock); }); },
  flips(T, c, push){ (T.linkages || []).forEach(l => { const M = model(T, l.linkage); if (M.unplaced.length || !M.crank) return; const cy = cycle(T, l.linkage, 360); if (cy.flip && !cy.lock) push(l.linkage, cy.flip, cy.flip); }); },
};
function problems(T){
  const out = [], name = id => ((T.linkages || []).find(l => l.linkage === id) || {name: id}).name;
  (T.checks || []).forEach(c => { const rd = READ[c.kind];
    if (!rd){ out.push({check: c.check, severity: 'hold', linkage: '', text: 'checks.csv: ' + c.check + ' has a kind, ' + c.kind + ', that Linkage cannot read'}); return; }
    rd(T, c, (id, v, where) => out.push(Object.assign({check: c.check, severity: c.severity, linkage: id, text: say(c.message, Object.assign({linkage: name(id)}, v))}, where || {}))); });
  return out;
}
const Linkage = {model, solve, cycle, problems, KINDS: Object.keys(READ)};
if (typeof module === 'object' && module.exports) module.exports = Linkage; else root.Linkage = Linkage;
})(typeof window !== 'undefined' ? window : this);
