// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Origami's solver and gate: one engine for the page, the build and the tests (build.py runs this file with node).
//
//   Origami.model(T, id)                   vertices, creases, per-vertex sectors, Kawasaki/Maekawa/crimp stats
//   Origami.fold(T, id, t)                 exact 3D rigid folded paper at fold fraction t in [0, 1], with seam/length errors
//   Origami.locus(T, id, vertex)           Kawasaki flat-foldable locus segments across the sheet for dragging a vertex
//   Origami.snap(T, id, vertex, x, y, r)   snap a dragged vertex onto the nearest Kawasaki locus point within radius r
//   Origami.problems(T)                    every problem checks.csv finds, as {check, severity, pattern, text, vertex}
//
// The rows hold where each vertex sits on the flat sheet and whether each crease is a Mountain (M), Valley (V) or
// Border (B). Every interior vertex must satisfy even degree, Maekawa's theorem (|M - V| = 2), Kawasaki's theorem
// (alternating sector angles sum to 180 deg) and Justin-Hull Big-Little-Big crimp order (no local self-intersection).
(function(root){
'use strict';
const DEG = 180 / Math.PI, RAD = Math.PI / 180;
const num = v => { const n = parseFloat(v); return isFinite(n) ? n : null; };
const say = (msg, v) => String(msg).replace(/\{(\w+)\}/g, (x, k) => (v[k] != null ? v[k] : x));
const dist2 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const dist3 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const edgeKey = (a, b) => a < b ? a + '|' + b : b + '|' + a;

function crimpOk(sectors, folds){
  // Justin (1986) / Hull iterative crimp reduction: necessary and sufficient for local non-self-intersection.
  // sectors[i] lies between folds[i] and folds[(i+1)%n].
  if (sectors.length < 4 || sectors.length % 2 !== 0) return false;
  let S = sectors.slice(), F = folds.slice();
  const EPS = 0.02; // degrees tolerance matching CSV rounding
  while (S.length > 2){
    const n = S.length;
    let idx = -1;
    for (let i = 0; i < n; i++){
      const prev = S[(i - 1 + n) % n], next = S[(i + 1) % n];
      if (S[i] <= prev + EPS && S[i] <= next + EPS && F[i] !== F[(i + 1) % n]){ idx = i; break; }
    }
    if (idx < 0) return false;
    const rot = (idx - 1 + n) % n;
    const Sr = S.slice(rot).concat(S.slice(0, rot));
    const Fr = F.slice(rot).concat(F.slice(0, rot));
    S = [Sr[0] + Sr[2] - Sr[1]].concat(Sr.slice(3));
    F = [Fr[0]].concat(Fr.slice(3));
  }
  return S.length === 2 && Math.abs(S[0] - S[1]) <= 1.0 && F[0] === F[1];
}

function vertexStats(V, adjList, vId){
  const v = V[vId];
  const inc = (adjList[vId] || []).filter(e => e.fold === 'M' || e.fold === 'V');
  const sorted = inc.map(e => {
    const o = V[e.other];
    return {other: e.other, fold: e.fold, key: e.key, ang: Math.atan2(o.y - v.y, o.x - v.x)};
  }).sort((a, b) => a.ang - b.ang);
  const n = sorted.length;
  const sectors = [];
  for (let i = 0; i < n; i++){
    let d = (i + 1 < n ? sorted[i + 1].ang : sorted[0].ang + 2 * Math.PI) - sorted[i].ang;
    if (d < 0) d += 2 * Math.PI;
    sectors.push(d * DEG);
  }
  let odd = 0, even = 0, m = 0, val = 0;
  sectors.forEach((s, i) => { if (i % 2 === 0) odd += s; else even += s; });
  sorted.forEach(e => { if (e.fold === 'M') m++; else if (e.fold === 'V') val++; });
  const folds = sorted.map(e => e.fold);
  const minAngle = sectors.length ? Math.min(...sectors) : 0;
  return {
    vertex: vId, degree: n, creases: sorted, sectors, odd, even,
    kawasakiErr: Math.abs(odd - 180), kawasakiSigned: odd - 180,
    m, v: val, maekawaDiff: Math.abs(m - val),
    crimp: n >= 4 && n % 2 === 0 && Math.abs(m - val) === 2 ? crimpOk(sectors, folds) : false,
    minAngle
  };
}

function model(T, id){
  const pat = (T.patterns || []).find(p => p.pattern === id) || {pattern: id, name: id, root_vertex: 'c0'};
  const V = {};
  (T.vertices || []).filter(r => r.pattern === id).forEach(r => {
    V[r.vertex] = {id: r.vertex, kind: r.kind, x: num(r.x), y: num(r.y)};
  });
  const C = [], adj = {};
  Object.keys(V).forEach(k => { adj[k] = []; });
  (T.creases || []).filter(r => r.pattern === id && V[r.a] && V[r.b]).forEach(r => {
    const a = V[r.a], b = V[r.b], len = dist2([a.x, a.y], [b.x, b.y]), key = edgeKey(r.a, r.b);
    const e = {a: r.a, b: r.b, fold: r.fold, len, key};
    C.push(e);
    adj[r.a].push({other: r.b, fold: r.fold, len, key});
    adj[r.b].push({other: r.a, fold: r.fold, len, key});
  });
  Object.keys(adj).forEach(k => {
    const v = V[k];
    adj[k].sort((p, q) => Math.atan2(V[p.other].y - v.y, V[p.other].x - v.x) - Math.atan2(V[q.other].y - v.y, V[q.other].x - v.x));
  });
  const interior = {};
  Object.values(V).filter(v => v.kind === 'interior').forEach(v => { interior[v.id] = vertexStats(V, adj, v.id); });
  return {id, pat, V, C, adj, interior};
}

// ------------------------------------------------------------------ planar face extraction (half-edge walk)
function extractFaces(M){
  const used = new Set(), faces = [];
  const halfEdges = [];
  M.C.forEach(c => { halfEdges.push([c.a, c.b], [c.b, c.a]); });
  for (const [u0, v0] of halfEdges){
    const hk0 = u0 + '>' + v0;
    if (used.has(hk0)) continue;
    const cycle = [];
    let u = u0, v = v0, guard = 0;
    while (guard++ < 200){
      const hk = u + '>' + v;
      if (used.has(hk)) break;
      used.add(hk);
      cycle.push(u);
      const list = M.adj[v] || [];
      const idx = list.findIndex(e => e.other === u);
      if (idx < 0) break;
      const next = list[(idx - 1 + list.length) % list.length].other;
      u = v; v = next;
      if (u === u0 && v === v0) break;
    }
    if (cycle.length >= 3 && u === u0 && v === v0){
      // Signed area in screen coordinates (x right, y down): positive area = clockwise on screen = interior face
      let area2 = 0;
      for (let i = 0; i < cycle.length; i++){
        const p = M.V[cycle[i]], q = M.V[cycle[(i + 1) % cycle.length]];
        area2 += p.x * q.y - q.x * p.y;
      }
      if (area2 > 1e-4) faces.push({id: faces.length, verts: cycle, area: area2 / 2});
    }
  }
  // Dual edges: map undirected edge key -> incident faces with directed orientation on each face
  const byEdge = {};
  faces.forEach(f => {
    for (let i = 0; i < f.verts.length; i++){
      const a = f.verts[i], b = f.verts[(i + 1) % f.verts.length], k = edgeKey(a, b);
      (byEdge[k] = byEdge[k] || []).push({face: f.id, a, b});
    }
  });
  const foldOf = {};
  M.C.forEach(c => { foldOf[c.key] = c.fold; });
  const dual = faces.map(() => []);
  Object.entries(byEdge).forEach(([k, inc]) => {
    const fold = foldOf[k];
    if (inc.length === 2 && (fold === 'M' || fold === 'V')){
      dual[inc[0].face].push({to: inc[1].face, a: inc[0].a, b: inc[0].b, key: k, fold});
      dual[inc[1].face].push({to: inc[0].face, a: inc[1].a, b: inc[1].b, key: k, fold});
    }
  });
  return {faces, dual, byEdge, foldOf};
}

// ------------------------------------------------------------------ 3D rigid folding kinematics
function computeDihedrals(M, t){
  const rho = {}; // edgeKey -> signed angle in [-pi, +pi] (+ = Valley, - = Mountain)
  const clamped = Math.max(0, Math.min(1, t));
  if (clamped <= 0){ M.C.forEach(c => { if (c.fold !== 'B') rho[c.key] = 0; }); return rho; }
  if (clamped >= 1){ M.C.forEach(c => { if (c.fold !== 'B') rho[c.key] = (c.fold === 'V' ? 1 : -1) * Math.PI; }); return rho; }

  const rDrive = clamped * Math.PI;
  const votes = {}; // edgeKey -> [angles...]
  const addVote = (k, ang) => { (votes[k] = votes[k] || []).push(ang); };

  Object.values(M.interior).forEach(st => {
    const n = st.degree;
    if (n === 4 && st.maekawaDiff === 2 && st.kawasakiErr < 1.0 && st.crimp){
      // General flat-foldable degree-4 vertex (exact Huffman/Tachi closed form)
      const majorFold = st.m > st.v ? 'M' : 'V';
      const u = st.creases.findIndex(c => c.fold !== majorFold);
      if (u >= 0){
        const cr = st.creases.slice(u).concat(st.creases.slice(0, u));
        const sc = st.sectors.slice(u).concat(st.sectors.slice(0, u)).map(x => x * RAD);
        const majorSign = majorFold === 'V' ? 1 : -1;
        const den = Math.sin((sc[1] + sc[0]) / 2);
        const ratio = Math.abs(den) > 1e-9 ? Math.sin((sc[1] - sc[0]) / 2) / den : 0;
        const r0 = 2 * Math.atan(Math.tan(rDrive / 2) * Math.abs(ratio));
        addVote(cr[0].key, -majorSign * r0);
        addVote(cr[1].key, majorSign * rDrive);
        addVote(cr[2].key, majorSign * r0);
        addVote(cr[3].key, majorSign * rDrive);
        return;
      }
    }
    if (n === 6 && st.maekawaDiff === 2 && st.kawasakiErr < 1.0 && st.crimp){
      // Symmetric degree-6 vertex (e.g. Waterbomb base: 2 opposite minority creases + 4 majority creases)
      const majorFold = st.m > st.v ? 'M' : 'V';
      const mins = [];
      st.creases.forEach((c, i) => { if (c.fold !== majorFold) mins.push(i); });
      if (mins.length === 2 && (mins[1] - mins[0]) === 3){
        const u = mins[0];
        const cr = st.creases.slice(u).concat(st.creases.slice(0, u));
        const sc = st.sectors.slice(u).concat(st.sectors.slice(0, u)).map(x => x * RAD);
        if (Math.abs(sc[0] - sc[2]) < 0.02 && Math.abs(sc[0] - sc[3]) < 0.02 && Math.abs(sc[0] - sc[5]) < 0.02){
          const majorSign = majorFold === 'V' ? 1 : -1;
          const rh = 2 * Math.atan(Math.tan(rDrive / 2) * Math.cos(sc[0]));
          addVote(cr[0].key, -majorSign * rh);
          addVote(cr[1].key, majorSign * rDrive);
          addVote(cr[2].key, majorSign * rDrive);
          addVote(cr[3].key, -majorSign * rh);
          addVote(cr[4].key, majorSign * rDrive);
          addVote(cr[5].key, majorSign * rDrive);
          return;
        }
      }
    }
    // Fallback for non-standard / broken vertices (e.g. when Gate is off): proportional angle
    st.creases.forEach(c => addVote(c.key, (c.fold === 'V' ? 1 : -1) * rDrive));
  });

  M.C.forEach(c => {
    if (c.fold === 'B') return;
    const vs = votes[c.key];
    rho[c.key] = vs && vs.length ? vs.reduce((a, b) => a + b, 0) / vs.length : (c.fold === 'V' ? 1 : -1) * rDrive;
  });
  return rho;
}

function rotAroundLine(pt, origin, axisUnit, ang){
  const x = pt[0] - origin[0], y = pt[1] - origin[1], z = pt[2] - origin[2];
  const kx = axisUnit[0], ky = axisUnit[1], kz = axisUnit[2];
  const c = Math.cos(ang), s = Math.sin(ang);
  const dot = kx * x + ky * y + kz * z;
  const cx = ky * z - kz * y, cy = kz * x - kx * z, cz = kx * y - ky * x;
  return [
    origin[0] + x * c + cx * s + kx * dot * (1 - c),
    origin[1] + y * c + cy * s + ky * dot * (1 - c),
    origin[2] + z * c + cz * s + kz * dot * (1 - c)
  ];
}

function fold(T, id, t){
  const clamped = Math.max(0, Math.min(1, t == null ? 0 : t));
  const M = model(T, id), {faces, dual} = extractFaces(M);
  const rho = computeDihedrals(M, clamped);
  if (!faces.length) return {model: M, faces: [], tears: [], maxSeamErr: 0, maxLenErr: 0, center: [0, 0, 0], rho, t: clamped};

  // Pick deterministic root face containing root_vertex
  const rv = M.pat.root_vertex || 'c0';
  let rootIdx = faces.findIndex(f => f.verts.includes(rv));
  if (rootIdx < 0) rootIdx = 0;

  // Fold in right-handed 3D coordinates (X = x - 50, Y = 50 - y, Z = 0) so +Z points UP off the table
  const placedRH = new Array(faces.length).fill(null);
  placedRH[rootIdx] = {fn: p => [p[0], p[1], p[2]], depth: 0};
  const q2 = [rootIdx];
  while (q2.length){
    const cur = q2.shift(), fCur = placedRH[cur];
    for (const e of dual[cur]){
      if (placedRH[e.to]) continue;
      const va = M.V[e.a], vb = M.V[e.b];
      const P = fCur.fn([va.x - 50, 50 - va.y, 0]), Q = fCur.fn([vb.x - 50, 50 - vb.y, 0]);
      const dx = Q[0] - P[0], dy = Q[1] - P[1], dz = Q[2] - P[2];
      const L = Math.hypot(dx, dy, dz) || 1;
      const axis = [dx / L, dy / L, dz / L];
      const ang = rho[e.key] || 0;
      const prevFn = fCur.fn;
      placedRH[e.to] = {fn: p => rotAroundLine(prevFn(p), P, axis, ang), depth: fCur.depth + 1};
      q2.push(e.to);
    }
  }

  let maxLenErr = 0;
  const outFaces = faces.map((f, idx) => {
    const pl = placedRH[idx] || {fn: p => [p[0], p[1], p[2]], depth: 0};
    const pts3 = f.verts.map(vid => { const v = M.V[vid]; return pl.fn([v.x - 50, 50 - v.y, 0]); });
    const byV = {};
    f.verts.forEach((vid, i) => { byV[vid] = pts3[i]; });
    // Edge length honesty check
    for (let i = 0; i < f.verts.length; i++){
      const va = M.V[f.verts[i]], vb = M.V[f.verts[(i + 1) % f.verts.length]];
      const rest = dist2([va.x, va.y], [vb.x, vb.y]);
      const now = dist3(pts3[i], pts3[(i + 1) % pts3.length]);
      maxLenErr = Math.max(maxLenErr, Math.abs(now - rest));
    }
    // Normal vector from first 3 vertices (in right-handed CCW order -> +z is front!)
    const p0 = pts3[0], p1 = pts3[1], p2 = pts3[2];
    const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
    const wx = p2[0] - p0[0], wy = p2[1] - p0[1], wz = p2[2] - p0[2];
    const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
    const nl = Math.hypot(nx, ny, nz) || 1;
    const normal = [nx / nl, ny / nl, nz / nl];
    const cx = pts3.reduce((s, p) => s + p[0], 0) / pts3.length;
    const cy = pts3.reduce((s, p) => s + p[1], 0) / pts3.length;
    const cz = pts3.reduce((s, p) => s + p[2], 0) / pts3.length;
    return {id: f.id, verts: f.verts, pts3, byV, normal, center3: [cx, cy, cz], depth: pl.depth, area: f.area};
  });

  // Seam honesty check across all non-tree dual edges (loop closures!)
  let maxSeamErr = 0;
  const tears = [];
  const seenSeam = new Set();
  outFaces.forEach((fa, i) => {
    for (const e of dual[i]){
      if (seenSeam.has(e.key)) continue;
      seenSeam.add(e.key);
      const fb = outFaces[e.to];
      const pa = fa.byV[e.a], pb = fb.byV[e.a], qa = fa.byV[e.b], qb = fb.byV[e.b];
      if (!pa || !pb || !qa || !qb) continue;
      const errA = dist3(pa, pb), errB = dist3(qa, qb), err = Math.max(errA, errB);
      maxSeamErr = Math.max(maxSeamErr, err);
      if (err > 0.05) tears.push({key: e.key, a: e.a, b: e.b, err, segA: [pa, qa], segB: [pb, qb]});
    }
  });

  // Center the folded assembly around its 3D bounding box midpoint so it stays nicely framed while folding
  const allPts = outFaces.flatMap(f => f.pts3);
  const bounds = [0, 1, 2].map(ax => {
    const vals = allPts.map(p => p[ax]);
    return (Math.min(...vals) + Math.max(...vals)) / 2;
  });
  return {model: M, faces: outFaces, tears, maxSeamErr, maxLenErr, center: bounds, rho, t: clamped};
}

// ------------------------------------------------------------------ Kawasaki flat-foldable locus (marching squares)
function kawasakiAt(M, vId, x, y){
  const st = M.interior[vId];
  const inc = st && st.creases ? st.creases : (M.adj[vId] || []).filter(e => e.fold === 'M' || e.fold === 'V');
  if (inc.length < 4 || inc.length % 2 !== 0) return null;
  // Keep the fixed cyclic order of incident creases so odd/even parity never jumps across the -x atan2 branch cut
  const angs = [];
  for (const e of inc){
    const o = M.V[e.other];
    const dx = o.x - x, dy = o.y - y;
    if (dx * dx + dy * dy < 1e-4) return null;
    angs.push(Math.atan2(dy, dx));
  }
  let odd = 0, total = 0;
  for (let i = 0; i < angs.length; i++){
    let d = angs[(i + 1) % angs.length] - angs[i];
    while (d <= 0) d += 2 * Math.PI;
    while (d > 2 * Math.PI) d -= 2 * Math.PI;
    total += d;
    if (i % 2 === 0) odd += d * DEG;
  }
  // If vertex crossed outside the convex star of its neighbors, total winding != 2*pi
  if (Math.abs(total - 2 * Math.PI) > 0.05) return null;
  return odd - 180;
}

function locus(T, id, vId, gridN){
  const M = model(T, id), N = gridN || 36;
  const v = M.V[vId];
  if (!v || v.kind !== 'interior') return [];
  const inc = (M.adj[vId] || []).filter(e => e.fold === 'M' || e.fold === 'V');
  if (inc.length < 4 || inc.length % 2 !== 0) return [];
  const neighbors = inc.map(e => M.V[e.other]);
  const lo = 4, hi = 96, step = (hi - lo) / N;
  const val = [];
  for (let j = 0; j <= N; j++){
    val[j] = [];
    const y = lo + j * step;
    for (let i = 0; i <= N; i++){
      const x = lo + i * step;
      val[j][i] = kawasakiAt(M, vId, x, y);
    }
  }
  const segs = [];
  const nearNeighbor = (x, y) => neighbors.some(o => Math.hypot(o.x - x, o.y - y) < step * 1.3);
  for (let j = 0; j < N; j++){
    const y0 = lo + j * step, y1 = y0 + step;
    for (let i = 0; i < N; i++){
      const x0 = lo + i * step, x1 = x0 + step;
      const f00 = val[j][i], f10 = val[j][i + 1], f11 = val[j + 1][i + 1], f01 = val[j + 1][i];
      if (f00 == null || f10 == null || f11 == null || f01 == null) continue;
      // Ignore branch-cut discontinuities where sign jump is huge (crossing a neighbor ray)
      if (Math.max(Math.abs(f10 - f00), Math.abs(f11 - f10), Math.abs(f01 - f11), Math.abs(f00 - f01)) > 90) continue;
      if (nearNeighbor((x0 + x1) / 2, (y0 + y1) / 2)) continue;
      const nz = v => v === 0 ? 1e-12 : v;
      const a00 = nz(f00), a10 = nz(f10), a11 = nz(f11), a01 = nz(f01);
      const pts = [];
      const edge = (a, b, xa, ya, xb, yb) => {
        if ((a < 0 && b > 0) || (a > 0 && b < 0)){
          const t = -a / (b - a);
          pts.push([xa + (xb - xa) * t, ya + (yb - ya) * t]);
        }
      };
      edge(a00, a10, x0, y0, x1, y0);
      edge(a10, a11, x1, y0, x1, y1);
      edge(a11, a01, x1, y1, x0, y1);
      edge(a01, a00, x0, y1, x0, y0);
      if (pts.length === 2) segs.push(pts);
      else if (pts.length === 4){ segs.push([pts[0], pts[1]], [pts[2], pts[3]]); }
    }
  }
  return segs;
}

function snap(T, id, vId, x, y, radius){
  const M = model(T, id), r = radius == null ? 3.5 : radius;
  const f0 = kawasakiAt(M, vId, x, y);
  if (f0 == null) return null;
  if (Math.abs(f0) < 0.01) return {x, y, snapped: true, err: Math.abs(f0)};
  // Find nearest point on the marching-squares locus segments, then refine by gradient descent / bisection
  const segs = locus(T, id, vId, 32);
  let best = null, bestD = r;
  for (const [p, q] of segs){
    const dx = q[0] - p[0], dy = q[1] - p[1], l2 = dx * dx + dy * dy;
    const t = l2 > 1e-9 ? Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / l2)) : 0;
    const px = p[0] + dx * t, py = p[1] + dy * t, d = Math.hypot(px - x, py - y);
    if (d < bestD){ bestD = d; best = [px, py]; }
  }
  if (!best) return null;
  // Polish with 6 Newton steps along the local gradient of kawasakiAt
  let [sx, sy] = best;
  for (let k = 0; k < 6; k++){
    const f = kawasakiAt(M, vId, sx, sy);
    if (f == null || Math.abs(f) < 1e-5) break;
    const h = 0.05;
    const fx = (kawasakiAt(M, vId, sx + h, sy) - kawasakiAt(M, vId, sx - h, sy)) / (2 * h);
    const fy = (kawasakiAt(M, vId, sx, sy + h) - kawasakiAt(M, vId, sx, sy - h)) / (2 * h);
    const g2 = fx * fx + fy * fy;
    if (!isFinite(g2) || g2 < 1e-9) break;
    const nx = sx - f * fx / g2, ny = sy - f * fy / g2;
    if (nx <= 2 || nx >= 98 || ny <= 2 || ny >= 98) break;
    sx = nx; sy = ny;
  }
  const err = Math.abs(kawasakiAt(M, vId, sx, sy) || 999);
  if (err > 0.2 || Math.hypot(sx - x, sy - y) > r * 1.4) return null;
  return {x: Math.round(sx * 100) / 100, y: Math.round(sy * 100) / 100, snapped: true, err};
}

// ------------------------------------------------------------------ segment crossing test (proper intersection)
function segCross(a, b, c, d){
  const ccw = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const d1 = ccw(a, b, c), d2 = ccw(a, b, d), d3 = ccw(c, d, a), d4 = ccw(c, d, b);
  return ((d1 > 1e-6 && d2 < -1e-6) || (d1 < -1e-6 && d2 > 1e-6)) &&
         ((d3 > 1e-6 && d4 < -1e-6) || (d3 < -1e-6 && d4 > 1e-6));
}

// ------------------------------------------------------------------ checks.csv rule readers
const READ = {
  ref(T, c, push){
    const [ls, rr] = c.param.split('>'), [rt, rc] = rr.split('.');
    ls.split('|').forEach(l => {
      const [t, col] = l.split('.');
      (T[t] || []).forEach(r => {
        const ok = (T[rt] || []).some(v => v.pattern === r.pattern && v[rc] === r[col]);
        if (!ok) push(r.pattern, {value: r[col]});
      });
    });
  },
  length(T, c, push){
    const minL = num(c.param) || 1;
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern), seen = new Set();
      M.C.forEach(e => {
        if (e.a === e.b || e.len < minL || seen.has(e.key)) push(p.pattern, {a: e.a, b: e.b, len: e.len.toFixed(2)});
        seen.add(e.key);
      });
    });
  },
  bounds(T, c, push){
    const [lo, hi] = (c.param || '0|100').split('|').map(Number);
    const eps = 1e-4;
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.V).forEach(v => {
        let ok = false;
        if (v.kind === 'corner') ok = (Math.abs(v.x - lo) < eps || Math.abs(v.x - hi) < eps) && (Math.abs(v.y - lo) < eps || Math.abs(v.y - hi) < eps);
        else if (v.kind === 'edge') ok = ((Math.abs(v.x - lo) < eps || Math.abs(v.x - hi) < eps) && v.y > lo + eps && v.y < hi - eps) ||
                                         ((Math.abs(v.y - lo) < eps || Math.abs(v.y - hi) < eps) && v.x > lo + eps && v.x < hi - eps);
        else if (v.kind === 'interior') ok = v.x > lo + 1 && v.x < hi - 1 && v.y > lo + 1 && v.y < hi - 1;
        if (!ok) push(p.pattern, {vertex: v.id, kind: v.kind, x: v.x, y: v.y}, {vertex: v.id});
      });
    });
  },
  crossing(T, c, push){
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      for (let i = 0; i < M.C.length; i++){
        for (let j = i + 1; j < M.C.length; j++){
          const e1 = M.C[i], e2 = M.C[j];
          if (e1.a === e2.a || e1.a === e2.b || e1.b === e2.a || e1.b === e2.b) continue;
          const a = M.V[e1.a], b = M.V[e1.b], cc = M.V[e2.a], d = M.V[e2.b];
          if (segCross([a.x, a.y], [b.x, b.y], [cc.x, cc.y], [d.x, d.y])){
            push(p.pattern, {a1: e1.a, b1: e1.b, a2: e2.a, b2: e2.b}, {crease: e1.key});
          }
        }
      }
    });
  },
  even_degree(T, c, push){
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.interior).forEach(st => {
        if (st.degree < 4 || st.degree % 2 !== 0) push(p.pattern, {vertex: st.vertex, n: st.degree}, {vertex: st.vertex});
      });
    });
  },
  maekawa(T, c, push){
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.interior).forEach(st => {
        if (st.degree >= 4 && st.degree % 2 === 0 && st.maekawaDiff !== 2){
          push(p.pattern, {vertex: st.vertex, m: st.m, v: st.v, diff: st.maekawaDiff}, {vertex: st.vertex});
        }
      });
    });
  },
  kawasaki(T, c, push){
    const tol = num(c.param); const lim = tol == null ? 0.5 : tol;
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.interior).forEach(st => {
        if (st.degree >= 4 && st.degree % 2 === 0 && st.kawasakiErr > lim){
          push(p.pattern, {vertex: st.vertex, odd: st.odd.toFixed(1), even: st.even.toFixed(1), err: st.kawasakiErr.toFixed(1)}, {vertex: st.vertex});
        }
      });
    });
  },
  crimp(T, c, push){
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.interior).forEach(st => {
        if (st.degree >= 4 && st.degree % 2 === 0 && st.maekawaDiff === 2 && st.kawasakiErr <= 1.0 && !st.crimp){
          push(p.pattern, {vertex: st.vertex}, {vertex: st.vertex});
        }
      });
    });
  },
  min_angle(T, c, push){
    const lim = num(c.param) || 10;
    (T.patterns || []).forEach(p => {
      const M = model(T, p.pattern);
      Object.values(M.interior).forEach(st => {
        if (st.degree >= 4 && st.minAngle < lim){
          push(p.pattern, {vertex: st.vertex, ang: st.minAngle.toFixed(1), limit: lim}, {vertex: st.vertex});
        }
      });
    });
  }
};

function problems(T){
  const out = [], name = id => ((T.patterns || []).find(p => p.pattern === id) || {name: id}).name;
  (T.checks || []).forEach(c => {
    const rd = READ[c.kind];
    if (!rd){ out.push({check: c.check, severity: 'hold', pattern: '', text: 'checks.csv: ' + c.check + ' has a kind, ' + c.kind + ', that Origami cannot read'}); return; }
    rd(T, c, (id, v, where) => out.push(Object.assign({check: c.check, severity: c.severity, pattern: id, text: say(c.message, Object.assign({pattern: name(id)}, v))}, where || {})));
  });
  return out;
}

const Origami = {model, extractFaces, fold, locus, snap, problems, crimpOk, edgeKey, KINDS: Object.keys(READ)};
if (typeof module === 'object' && module.exports) module.exports = Origami; else root.Origami = Origami;
})(typeof window !== 'undefined' ? window : this);
