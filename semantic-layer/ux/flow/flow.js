// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Flows: DERPYBase Studio's flow charts, built from the nodes up. The person edits one thing, the node map (drag a node,
// drop one on another to merge, rename, hide, move a source value between nodes), and snaps fields onto it. Each field
// changes what the same rows are drawn as (FlowCore.mode): a map, bubbles, a network, a Sankey, an alluvial chart, or
// dots that move member by member. Every view morphs into the next, so the person sees that it is one chart.
//
// Interconnected: a node, a band, a step or a dot is a pick. A pick is the page's own cross-filter (state.dashFocus),
// one key-set term on the tall side, so the dashboard tiles, the linked charts under the flow and any flow pinned to the
// dashboard all keep the same members. A pick anywhere else (a payer bar, an age band) filters the flow the same way,
// and the dashboard's slicers reach it like any tile (claims carry the dimension, or the flow says it can't use it).
//
// Runs after app.html's script, snap and dash.js, and wraps their globals the same way they do: atomSet and lab (the
// three flow attributes), tileBody (a flow pinned to the dashboard), renderAll and switchTab (the Flows tab).
'use strict';
(function(){
if (typeof state === 'undefined' || !window.FlowCore || !window.SnapKit) return;
const C = window.FlowCore, NS = 'http://www.w3.org/2000/svg';
const FL = window.FLOWS = {
  nodes: {bill_kind: C.preset('bill_kind'), specialty: C.preset('specialty')},
  hist: [], board: {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']},
  T: null, playing: false, speed: 1, K: 5,
};
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const W8 = {members: {name: 'Members', unit: 'members', meas: 'claim_events'}, visits: {name: 'Visits', unit: 'visits', meas: 'claim_events'}, paid: {name: 'Paid', unit: 'paid', meas: 'paid'}};
const fmtW = (kind, v) => kind === 'paid' ? fmt('paid', v) : fmtN.format(v) + ' ' + W8[kind].unit.replace(/s$/, v === 1 ? '' : 's');
const plural = (n, w) => `${fmtN.format(n)} ${w}${n === 1 ? '' : 's'}`;
const ATTR_NAME = {bill_kind: 'Care setting', specialty: 'Specialty group'};
const svgEl = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };

// ------------------------------------------------------------------ the three flow attributes, as key-set terms
// care_node = "attr|nodeId" (members who visited the node), care_path = "attr|a>b" (members who made the move),
// flow_member = a member key. They resolve through the current node rows, so editing the nodes updates the pick.
// Not enumerable: Build's key-set editor lists KEY_ATTRS, and these terms are made by picking in a flow, not typed there.
Object.entries({care_node: 'Flow node', care_path: 'Flow move', flow_member: 'Member'}).forEach(([k, v]) => Object.defineProperty(KEY_ATTRS, k, {value: v, enumerable: false, configurable: true}));
const ORD = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th'];
// "attr|a", "attr|a@k", "attr|a>b", "attr|a>b@k": a node, a node at a step, a move, a move into step k
function parsePick(v){ const [attr, rest = ''] = String(v).split('|'), [ab, k] = rest.split('@'), [a, b] = ab.split('>'); return {attr, a, b: b || null, k: k == null ? null : +k}; }
const nodeRow = (attr, id) => (FL.nodes[attr] || []).find(n => n.id === id);
const baseLab = lab;
lab = function(d, v){
  if (d === 'care_node'){ const P = parsePick(v), n = nodeRow(P.attr, P.a); return (n ? n.label : P.a) + (P.k != null ? ` (${ORD[P.k]} visit)` : ''); }
  if (d === 'care_path'){ const P = parsePick(v); return `${(nodeRow(P.attr, P.a) || {label: P.a}).label} → ${(nodeRow(P.attr, P.b) || {label: P.b}).label}${P.k != null ? ` (into the ${ORD[P.k]} visit)` : ''}`; }
  if (d === 'flow_member') return 'member ' + v;
  return baseLab.apply(this, arguments);
};
// All of a cutoff's claims under the current node rows (no filters): what a pick means, wherever it was made.
FL.allVisits = function(attr){
  const key = state.cutoff + '|' + attr + '|' + JSON.stringify(FL.nodes[attr]);
  if (FL.allVisits.key !== key){ FL.allVisits.key = key; FL.allVisits.v = C.visits(factRows('claim_event'), FL.nodes[attr], attr); }
  return FL.allVisits.v;
};
FL.memberSet = function(a, v){
  if (a === 'flow_member') return new Set(keyIndex().all.has(v) || FL.allVisits('bill_kind').byMember[v] ? [v] : []);
  const P = parsePick(v); if (!FL.nodes[P.attr]) return new Set();
  const V = FL.allVisits(P.attr);
  if (a === 'care_node') return P.k == null ? C.membersAt(V, P.a) : C.membersAtStep(V, P.a, P.k);
  return P.k == null ? C.membersOn(V, P.a, P.b) : C.membersOnStep(V, P.a, P.b, P.k);
};
const baseAtom = atomSet;
atomSet = function(c){ return ['care_node', 'care_path', 'flow_member'].includes(c.attr) ? FL.memberSet(c.attr, c.value) : baseAtom.apply(this, arguments); };

// ------------------------------------------------------------------ one flow, computed: the rows it reads after the dashboard's slicers and cross-filter
function compute(board, srcId, o){
  o = o || {}; const saveCut = state.cutoff; if (o.cutoff && M.cutoffs[o.cutoff]) state.cutoff = o.cutoff;
  try { return computeAt(board, srcId, o); } finally { state.cutoff = saveCut; }
}
function computeAt(board, srcId, o){
  const F = C.fields(board), m = C.mode(board), attr = F.attr || 'bill_kind', nodes = FL.nodes[attr];
  const movers = o.movers != null ? o.movers : FL.movers;
  const kind = F.weight || 'members';
  const spec = {id: srcId, vals: [W8[kind].meas], rows: [attr]};
  const P = window.DASH && DASH.plan ? DASH.plan(spec) : {filters: [], on: [], notOn: [], cf: null, src: false};
  const all = factRows('claim_event');
  // the dashboard's focus has two kinds: picked rows (a temporary slicer, in P.filters as 'dsl:cf', read from DASH.cf)
  // and a member set (a key-set term). The flow honours both, the way every other tile does.
  const saveCf = window.DASH ? DASH.cf : null; if (window.DASH) DASH.cf = P.cf && P.cf.kind === 'rows' ? P.cf : null;
  let rows; try { rows = all.filter(r => P.filters.every(f => FILT[f].test('claim_event', r))); } finally { if (window.DASH) DASH.cf = saveCf; }
  let keep = null;
  if (P.cf && P.cf.kind === 'members'){ keep = new Set(); P.cf.values.forEach(v => atomSet({attr: P.cf.attr, value: v}).forEach(k => keep.add(k))); rows = rows.filter(r => keep.has(r.member_key)); }
  else if (P.cf && P.cf.kind === 'rows') keep = new Set(rows.map(r => r.member_key).filter(Boolean));
  const V = C.visits(rows, nodes, attr);
  V.stayers = Object.values(V.byMember).filter(vs => vs.length < 2).length;
  if (movers){ for (const [mm, vs] of Object.entries(V.byMember)) if (vs.length < 2){ delete V.byMember[mm]; V.nVisits--; V.claims -= vs[0].claims; } }
  const out = {F, m, attr, nodes, kind, P, V, keep, nAll: all.length, nRows: rows.length, movers, T: 'T' in o ? o.T : FL.T, cutoff: state.cutoff};
  out.G = C.graph(V, kind);
  if (m === 'alluvial') out.S = C.steps(V, kind, FL.K);
  out.hy = C.hybrid(board);
  if (out.hy === 'payer') out.B = C.breakdown(V);
  return out;
}

// ------------------------------------------------------------------ layouts: every mode as the same kind of glyphs, so one morphs into the next
// node glyph {key, base, x, y, w, h, rx, fill}  (x, y = centre; a circle is a square with rx = w/2)
// link glyph {key, base, p: [x0,y0,x1,y1,x2,y2,x3,y3], w0, w1, fill}  (a band around a cubic centreline)
const PAD = {l: 64, r: 64, t: 34, b: 42};
const posOf = (n, W, H) => ({x: PAD.l + n.x * (W - PAD.l - PAD.r), y: PAD.t + n.y * (H - PAD.t - PAD.b)});
function bentLink(a, b, ra, rb, bend){
  const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d, px = -uy, py = ux, k = d * (bend == null ? .1 : bend);
  const x0 = a.x + ux * ra, y0 = a.y + uy * ra, x3 = b.x - ux * rb, y3 = b.y - uy * rb;
  return [x0, y0, x0 + dx * .3 + px * k, y0 + dy * .3 + py * k, x3 - dx * .3 + px * k, y3 - dy * .3 + py * k, x3, y3];
}
function layout(ctx, W, H){
  const {m, nodes, G, kind} = ctx, vis = nodes.filter(n => !n.hidden), out = {nodes: [], links: [], labels: [], heads: [], m};
  if (m === 'empty') return out;
  const lab = (x, y, t, s, anchor, cls) => out.labels.push({x, y, t, s, anchor: anchor || 'middle', cls: cls || ''});
  if (m === 'map' || m === 'bubbles' || m === 'network' || m === 'dots'){
    const maxw = Math.max(1, ...vis.map(n => (G.nodes[n.id] || {}).w || 0));
    const R = {};
    vis.forEach(n => {
      const p = posOf(n, W, H), g = G.nodes[n.id], w = g ? g.w : 0;
      const r = m === 'bubbles' ? 7 + 50 * Math.sqrt(w / maxw) : m === 'dots' ? 22 : 17;
      if (ctx.hy === 'payer'){
        // a node drawn as a chart: a card (still the node: drag, drop, pick), its bars drawn on top by glyphsSVG
        const sc = Math.min(1, Math.max(.72, W / 1000)), cw = Math.round((m === 'bubbles' ? 84 + 56 * Math.sqrt(w / maxw) : 112) * sc), ch = Math.round(cw * .7);
        R[n.id] = Math.max(cw, ch) / 2 * .78;
        out.nodes.push({key: 'n:' + n.id, base: 'n:' + n.id, id: n.id, x: p.x, y: p.y, w: cw, h: ch, rx: 8, fill: n.color, empty: !g, card: true});
        lab(p.x, p.y + ch / 2 + 14, n.label, g ? (m === 'bubbles' ? fmtW(kind, w) : fmt('paid', g.paid) + ' paid') : '', 'middle');
        return;
      }
      R[n.id] = r;
      out.nodes.push({key: 'n:' + n.id, base: 'n:' + n.id, id: n.id, x: p.x, y: p.y, w: 2 * r, h: 2 * r, rx: r, fill: n.color, empty: !g});
      lab(p.x, p.y + r + 14, n.label, m === 'bubbles' ? fmtW(kind, w) : '', 'middle');
    });
    if (m === 'network' || m === 'dots'){
      const maxl = Math.max(1, ...Object.values(G.links).map(l => l.w));
      for (const l of Object.values(G.links)){
        const a = vis.find(n => n.id === l.a), b = vis.find(n => n.id === l.b); if (!a || !b) continue;
        const pa = posOf(a, W, H), pb = posOf(b, W, H);
        const wide = m === 'dots' && ctx.F.weight ? 1 + 9 * l.w / maxl : 0;
        out.links.push({key: 'l:' + l.key, base: 'l:' + l.key, a: l.a, b: l.b, p: bentLink(pa, pb, R[l.a] + 2, R[l.b] + 6), w0: wide || (m === 'dots' ? 1.3 : 2.1), w1: wide || (m === 'dots' ? 1.3 : 1), fill: a.color, data: l});
      }
    }
    return out;
  }
  if (m === 'sankey') return sankey(ctx, W, H, out, lab);
  return alluvial(ctx, W, H, out, lab);
}
// Columns come from the map: nodes whose x positions are close share a column, left to right as the person placed them.
function columnsOf(vis){
  const s = vis.slice().sort((a, b) => a.x - b.x), cols = [];
  s.forEach(n => { const c = cols[cols.length - 1]; if (c && n.x - c[0].x < .075) c.push(n); else cols.push([n]); });
  cols.forEach(c => c.sort((a, b) => a.y - b.y));
  return cols;
}
function sankey(ctx, W, H, out, lab){
  const {nodes, G, kind} = ctx, vis = nodes.filter(n => !n.hidden && G.nodes[n.id]);
  const cols = columnsOf(vis), colOf = {}; cols.forEach((c, i) => c.forEach(n => colOf[n.id] = i));
  const links = Object.values(G.links).filter(l => colOf[l.a] != null && colOf[l.b] != null);
  // A move back to an earlier column (a return) would cross the whole chart. It goes forward instead, into a hollow
  // copy of its node in a "back to" column on the right, so every band reads left to right. Visit order unrolls them.
  const isBack = l => colOf[l.b] <= colOf[l.a], back = links.filter(isBack);
  const ghosts = vis.filter(n => back.some(l => l.b === n.id)).sort((a, b) => a.y - b.y);
  const all = ghosts.length ? [...cols, ghosts.map(n => Object.assign({}, n, {ghost: true}))] : cols;
  const top = PAD.t + 34, gap = 38, bw = 13, bottom = H - PAD.b - 4;
  const tgt = l => isBack(l) ? 'g:' + l.b : l.b;
  const inW = {}, outW = {}; links.forEach(l => { outW[l.a] = (outW[l.a] || 0) + l.w; inW[tgt(l)] = (inW[tgt(l)] || 0) + l.w; });
  const kOf = (n) => n.ghost ? 'g:' + n.id : n.id;
  const val = n => n.ghost ? inW[kOf(n)] || 0 : Math.max(inW[n.id] || 0, outW[n.id] || 0);
  const k = Math.min(...all.map(c => (bottom - top - gap * (c.length - 1)) / Math.max(1e-9, c.reduce((s, n) => s + val(n), 0))));
  const x0 = PAD.l + 70, x1 = W - PAD.r - 100, step = all.length > 1 ? (x1 - x0) / (all.length - 1) : 0;
  const box = {};
  all.forEach((c, i) => {
    const tot = c.reduce((s, n) => s + Math.max(3, val(n) * k), 0) + gap * (c.length - 1);
    let y = top + (bottom - top - tot) / 2;
    c.forEach(n => { const h = Math.max(3, val(n) * k), x = x0 + i * step, id = kOf(n); box[id] = {x, y, h}; y += h + gap;
      out.nodes.push({key: n.ghost ? 'n:' + id : 'n:' + n.id, base: 'n:' + n.id, id: n.id, ghost: !!n.ghost, x: x + bw / 2, y: box[id].y + h / 2, w: bw, h, rx: 3, fill: n.color});
      // labels sit beside the bar, away from the middle of the chart; the sub-line says what the bar is (what flows
      // through it) and what the node holds in all, so a short bar beside a big number is not a surprise
      const first = i === 0, last = i === all.length - 1 && all.length > 1, through = val(n), total = n.ghost ? through : G.nodes[n.id].w;
      const short = v => kind === 'paid' ? fmt('paid', v) : fmtN.format(v);
      const sub = n.ghost ? `back here: ${fmtW(kind, through)}` : through < total ? `${short(through)} moving · ${short(total)} in all` : fmtW(kind, total);
      if (first || last) lab(first ? x - 7 : x + bw + 7, box[id].y + h / 2 - 6, (n.ghost ? '↺ ' : '') + n.label, sub, first ? 'end' : 'start', 'side');
      else lab(x + bw / 2, box[id].y - 24, n.label, sub, 'middle', 'top'); });
  });
  if (ghosts.length) out.heads.push({x: x1 + bw / 2, y: PAD.t - 2, t: 'Back to'});
  // ports: bands leave and arrive in the order of the other end's height, so they don't cross at the node
  const yOf = id => box[id].y, outOff = {}, inOff = {};
  vis.forEach(n => { let o = 0; links.filter(l => l.a === n.id).sort((a, b) => yOf(tgt(a)) - yOf(tgt(b))).forEach(l => { outOff[l.key] = o; o += l.w * k; }); });
  Object.keys(box).forEach(id => { let i = 0; links.filter(l => tgt(l) === id).sort((a, b) => yOf(a.a) - yOf(b.a)).forEach(l => { inOff[l.key] = i; i += l.w * k; }); });
  links.forEach(l => {
    const A = box[l.a], B = box[tgt(l)], w = Math.max(.8, l.w * k), sy = A.y + outOff[l.key] + w / 2, ty = B.y + inOff[l.key] + w / 2;
    const sx = A.x + bw, tx = B.x, mx = sx + (tx - sx) / 2;
    out.links.push({key: 'l:' + l.key, base: 'l:' + l.key, a: l.a, b: l.b, p: [sx, sy, mx, sy, mx, ty, tx, ty], w0: w / 2, w1: w / 2, fill: (nodes.find(n => n.id === l.a) || {}).color, back: isBack(l), data: l});
  });
  out.back = back.length;
  return out;
}
function alluvial(ctx, W, H, out, lab){
  const {nodes, S, kind} = ctx, vis = nodes.filter(n => !n.hidden), yOrder = vis.slice().sort((a, b) => a.y - b.y).map(n => n.id);
  const top = PAD.t + 18, bottom = H - PAD.b, gap = 12, bw = 13;
  const colTot = S.cols.map(c => Object.values(c).reduce((s, n) => s + n.w, 0));
  const k = Math.min(...S.cols.map((c, i) => (bottom - top - gap * (Object.keys(c).length - 1)) / Math.max(1e-9, colTot[i])));
  const x0 = PAD.l + 20, x1 = W - PAD.r - 70, step = S.K > 1 ? (x1 - x0) / (S.K - 1) : 0, box = {};
  S.cols.forEach((c, i) => {
    const ids = yOrder.filter(id => c[id]); let y = top + (bottom - top - (ids.reduce((s2, id) => s2 + Math.max(1.5, c[id].w * k), 0) + gap * (ids.length - 1))) / 2;
    const x = x0 + i * step;
    out.heads.push({x: x + bw / 2, y: PAD.t - 6, t: ORD[i] + ' visit'});
    ids.forEach(id => { const h = Math.max(1.5, c[id].w * k), n = nodes.find(q => q.id === id), key = id + '@' + i; box[key] = {x, y, h};
      out.nodes.push({key: 'n:' + key, base: 'n:' + id, id, step: i, x: x + bw / 2, y: y + h / 2, w: bw, h, rx: 3, fill: n.color});
      if (h >= 8) lab(i === S.K - 1 && S.K > 1 ? x - 5 : x + bw + 5, y + h / 2 - 1, n.label, h >= 24 ? fmtW(kind, c[id].w) : '', i === S.K - 1 && S.K > 1 ? 'end' : 'start', 'side');
      y += h + gap; });
  });
  const outOff = {}, inOff = {};
  const yb = key => (box[key] || {y: 0}).y;
  S.cols.forEach((c, i) => Object.keys(c).forEach(id => {
    let o = 0; S.links.filter(l => l.k === i + 1 && l.a === id).sort((a, b) => yb(a.b + '@' + (i + 1)) - yb(b.b + '@' + (i + 1))).forEach(l => { outOff[l.key] = o; o += l.w * k; });
    let q = 0; S.links.filter(l => l.k === i && l.b === id).sort((a, b) => yb(a.a + '@' + (i - 1)) - yb(b.a + '@' + (i - 1))).forEach(l => { inOff[l.key] = q; q += l.w * k; });
  }));
  S.links.forEach(l => {
    const A = box[l.a + '@' + (l.k - 1)], B = box[l.b + '@' + l.k]; if (!A || !B) return;
    const w = Math.max(.6, l.w * k), sy = A.y + outOff[l.key] + w / 2, ty = B.y + inOff[l.key] + w / 2, sx = A.x + bw, tx = B.x, mx = (sx + tx) / 2;
    out.links.push({key: 'l:' + l.key, base: 'l:' + l.a + '>' + l.b, a: l.a, b: l.b, k: l.k, p: [sx, sy, mx, sy, mx, ty, tx, ty], w0: w / 2, w1: w / 2, fill: (nodes.find(n => n.id === l.a) || {}).color, data: l});
  });
  if (S.beyond) lab(PAD.l + 6, H - PAD.b + 22, `${plural(S.beyond, 'member')} had more than ${S.K} visits; later visits aren’t drawn (columns stop where fewer than 3 members are left)`, '', 'start', 'note');
  return out;
}

// ------------------------------------------------------------------ drawing: a band around a cubic centreline
function bandPath(g){
  const [x0, y0, x1, y1, x2, y2, x3, y3] = g.p;
  const n = (ax, ay, bx, by) => { let dx = bx - ax, dy = by - ay, d = Math.hypot(dx, dy); if (d < 1e-6) return [0, -1]; return [-dy / d, dx / d]; };
  const [n0x, n0y] = Math.hypot(x1 - x0, y1 - y0) > 1e-6 ? n(x0, y0, x1, y1) : n(x0, y0, x3, y3);
  const [n1x, n1y] = Math.hypot(x3 - x2, y3 - y2) > 1e-6 ? n(x2, y2, x3, y3) : n(x0, y0, x3, y3);
  const a = g.w0, b = g.w1, f = v => v.toFixed(1);
  return `M${f(x0 + n0x * a)},${f(y0 + n0y * a)}C${f(x1 + n0x * a)},${f(y1 + n0y * a)} ${f(x2 + n1x * b)},${f(y2 + n1y * b)} ${f(x3 + n1x * b)},${f(y3 + n1y * b)}L${f(x3 - n1x * b)},${f(y3 - n1y * b)}C${f(x2 - n1x * b)},${f(y2 - n1y * b)} ${f(x1 - n0x * a)},${f(y1 - n0y * a)} ${f(x0 - n0x * a)},${f(y0 - n0y * a)}Z`;
}
const bez = (p, u) => { const v = 1 - u; return [v*v*v*p[0] + 3*v*v*u*p[2] + 3*v*u*u*p[4] + u*u*u*p[6], v*v*v*p[1] + 3*v*v*u*p[3] + 3*v*u*u*p[5] + u*u*u*p[7]]; };

// What a glyph stands for, as a pick and in words.
function nodeTitle(ctx, id, step){
  if (ctx.B && step == null) return nodeTitle0(ctx, id, step) + (ctx.B[id] ? ' · paid by payer: ' + PAYERS.filter(p => ctx.B[id][p]).map(p => `${SRC_NAME[p]} ${fmt('paid', ctx.B[id][p].paid)} (${plural(ctx.B[id][p].members, 'member')})`).join(', ') : '');
  return nodeTitle0(ctx, id, step);
}
function nodeTitle0(ctx, id, step){
  const n = ctx.nodes.find(q => q.id === id), g = ctx.G.nodes[id];
  if (step != null && ctx.S){ const c = ctx.S.cols[step][id]; return `${n.label}, ${['1st','2nd','3rd','4th','5th'][step]} visit: ${fmtW(ctx.kind, c.w)}${ctx.kind !== 'members' ? ` (${plural(c.members, 'member')})` : ''}`; }
  return g ? `${n.label}: ${plural(g.members, 'member')}, ${plural(g.visits, 'visit')}, ${fmt('paid', g.paid)} paid. Source values: ${n.values.join(', ')}` : `${n.label}: no visits${n.values.length ? '' : ' (no source values)'}. Source values: ${n.values.join(', ') || 'none'}`;
}
function linkTitle(ctx, g){
  const a = ctx.nodes.find(q => q.id === g.a), b = ctx.nodes.find(q => q.id === g.b), d = g.data;
  if (g.k != null) return `${a.label} then ${b.label} (${['','2nd','3rd','4th','5th'][g.k]} visit): ${fmtW(ctx.kind, d.w)}`;
  return `${a.label} then ${b.label}: ${plural(d.members, 'member')}, ${plural(d.moves, 'move')}, ${fmt('paid', d.paid)} paid at the visit it reaches${g.back ? ' (goes back to an earlier column)' : ''}`;
}
const pickOf = (ctx, g) => g.p ? {attr: 'care_path', value: `${ctx.attr}|${g.a}>${g.b}${g.k != null ? '@' + g.k : ''}`} : {attr: 'care_node', value: `${ctx.attr}|${g.id}${g.step != null ? '@' + g.step : ''}`};
// Highlight for the view that made the pick: lit or dim, never filtered.
function litOf(ctx, g){
  const F = state.dashFocus; if (!F || !ctx.P.src) return null;
  const vals = (F.values || [F.value]);
  if (F.attr === 'flow_member'){ const vs = vals.flatMap(v => (ctx.V.byMember[v] || [])); return g.p ? vs.some((v, i) => i && !v.cut && vs[i - 1].node === g.a && v.node === g.b && (g.k == null || v.i === g.k)) : vs.some(v => v.node === g.id && (g.step == null || v.i === g.step)); }
  const P = vals.map(parsePick).filter(q => q.attr === ctx.attr), sameStep = (k, q) => q.k == null || k == null || k === q.k;
  if (F.attr === 'care_node') return g.p ? P.some(q => (g.a === q.a && sameStep(g.k - 1, q)) || (g.b === q.a && sameStep(g.k, q))) : P.some(q => g.id === q.a && sameStep(g.step, q));
  if (F.attr === 'care_path') return g.p ? P.some(q => g.a === q.a && g.b === q.b && sameStep(g.k, q)) : P.some(q => (g.id === q.a && sameStep(g.step == null ? null : g.step + 1, q)) || (g.id === q.b && sameStep(g.step, q)));
  return null;
}
// ------------------------------------------------------------------ hybrids: a chart inside each node, and a journey strip under the dots
const PAYERS = ['BB', 'HW', 'EC'];
// paid (cents) in a few characters, for a value printed inside a card: $205k, $2.7k, $1.2M
const fmtK = c => { const d = c / 100; return d >= 1e6 ? '$' + (d / 1e6).toFixed(1) + 'M' : d >= 1e4 ? '$' + Math.round(d / 1e3) + 'k' : d >= 1e3 ? '$' + (d / 1e3).toFixed(1) + 'k' : '$' + Math.round(d); };
const glyphMax = ctx => Math.max(1, ...Object.values(ctx.B || {}).flatMap(n => Object.values(n).map(c => c.paid)));
// Bars share one scale across every node, so a tall bar in one card means more paid than a short one in another.
function glyphsSVG(ctx, L){
  if (ctx.hy !== 'payer' || !ctx.B) return '';
  const max = glyphMax(ctx);
  return L.nodes.filter(g => g.card).map(g => {
    const b = ctx.B[g.id] || {}, padX = 9, padT = 17, padB = 15, iw = g.w - 2 * padX, ih = g.h - padT - padB, bw = iw / PAYERS.length, s = litOf(ctx, g);
    const x0 = g.x - g.w / 2 + padX, base = g.y + g.h / 2 - padB, top = PAYERS.reduce((a, p) => b[p] && (!a || b[p].paid > b[a].paid) ? p : a, null);
    const bars = PAYERS.map((p, i) => { const c = b[p], h = c && c.paid > 0 ? Math.max(3, ih * c.paid / max) : 0, x = x0 + i * bw + bw * .14;
      return `<rect class="fl-gbar" x="${x.toFixed(1)}" y="${(base - h).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${h.toFixed(1)}" fill="${SRC_COL[p]}" data-payer="${p}" data-paid-cents="${c ? c.paid : 0}"/>` +
        (p === top ? `<text class="fl-gval" x="${(x + bw * .36).toFixed(1)}" y="${(base - h - 3).toFixed(1)}" text-anchor="middle">${esc(fmtK(c.paid))}</text>` : '') +
        `<text class="fl-gtick" x="${(x + bw * .36).toFixed(1)}" y="${(base + 11).toFixed(1)}" text-anchor="middle">${p}</text>`; }).join('');
    return `<g class="fl-glyph${s === null ? '' : s ? ' fl-lit' : ' fl-dim'}" data-for="${esc(g.id)}"><line class="fl-gbase" x1="${x0.toFixed(1)}" x2="${(x0 + iw).toFixed(1)}" y1="${base.toFixed(1)}" y2="${base.toFixed(1)}"/>${bars}</g>`;
  }).join('');
}
// The strip: one row per member, each visit a bar on the calendar in its node's colour. Same rows as the dots.
function stripSVG(ctx, W, T){
  const sp = C.span(ctx.V); if (!sp) return '';
  // members who moved first (their rows carry colour), then those who stayed at one node; rows stay big enough to click
  const ord0 = C.stripOrder(ctx.V, ctx.nodes), mv = ord0.filter(m => ctx.V.byMember[m].length > 1), order = [...mv, ...ord0.filter(m => ctx.V.byMember[m].length < 2)];
  const n = order.length, rh = n > 45 ? 6 : 9, top = 38, sep = mv.length && mv.length < n ? 16 : 0, H = top + n * rh + sep + 6;
  const yOf = i => top + i * rh + (i >= mv.length ? sep : 0);
  const x = t => PAD.l + (t - sp.t0) / Math.max(1, sp.t1 - sp.t0) * (W - PAD.l - PAD.r), col = {}; ctx.nodes.forEach(nd => col[nd.id] = nd.color);
  const F = state.dashFocus, lit = F && ctx.P.src ? litMembers(ctx, F) : null;
  const months = []; for (let d = new Date(sp.t0); d.getTime() <= sp.t1; d = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1))){ const t = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1); if (t >= sp.t0) months.push(t); }
  const axis = months.map(t => `<line class="fl-sgrid" x1="${x(t).toFixed(1)}" x2="${x(t).toFixed(1)}" y1="${top - 4}" y2="${H - 4}"/><text class="fl-stick" x="${(x(t) + 3).toFixed(1)}" y="${top - 9}">${MON[new Date(t).getUTCMonth()]}</text>${new Date(t).getUTCMonth() ? '' : `<text class="fl-stick yr" x="${(x(t) + 3).toFixed(1)}" y="${top - 23}">${new Date(t).getUTCFullYear()}</text>`}`).join('') +
    (sep ? `<text class="fl-ssep" x="${PAD.l}" y="${(top + mv.length * rh + 11).toFixed(1)}">${esc(plural(n - mv.length, 'member'))} with one visit (never moved)</text>` : '');
  const rows = order.map((m, i) => { const y = yOf(i), vs = ctx.V.byMember[m], cls = lit ? (lit.has(m) ? ' fl-lit' : ' fl-dim') : '';
    return `<g class="fl-srow${cls}" data-cfd="flow_member" data-cfv="${esc(m)}"><rect class="fl-shit" x="${PAD.l - 6}" y="${y}" width="${W - PAD.l - PAD.r + 12}" height="${rh}"/>${vs.map(v => { const a = x(C.t(v.start)), b = Math.max(a + 2, x(C.t(v.end) + C.DAY));
      return `<rect class="fl-svis" x="${a.toFixed(1)}" y="${(y + .5).toFixed(1)}" width="${(b - a).toFixed(1)}" height="${Math.max(1.5, rh - 1)}" fill="${col[v.node]}" data-node="${esc(v.node)}"/>`; }).join('')}<title>${esc(memberTitle(ctx, m))}</title></g>`; }).join('');
  const cur = T != null && ctx.F.date ? `<line class="fl-scur" x1="${x(T).toFixed(1)}" x2="${x(T).toFixed(1)}" y1="${top - 4}" y2="${H - 2}"/>` : '';
  return `<svg class="fl-ssvg" viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Journey strip: ${esc(plural(n, 'member'))}, each visit on the calendar" data-t0="${sp.t0}" data-t1="${sp.t1}" data-w="${W}">${axis}${rows}${cur}</svg>`;
}
// Members a pick means, for highlighting the strip (the same sets the cross-filter uses).
function litMembers(ctx, F){
  const vals = F.values || [F.value], out = new Set();
  if (F.attr === 'flow_member') vals.forEach(v => out.add(v));
  else if (/^care_/.test(F.attr)) vals.forEach(v => FL.memberSet(F.attr, v).forEach(k => out.add(k)));
  else return null;
  return out;
}
FL.glyphsSVG = glyphsSVG; FL.stripSVG = stripSVG;

// ------------------------------------------------------------------ the static picture (a flow pinned to the dashboard, the GIF's first frame, tests)
function staticSVG(ctx, W, H){
  const L = layout(ctx, W, H);
  if (ctx.m === 'dots') return dotsStatic(ctx, L, W, H) + (ctx.hy === 'strip' ? `<div class="fl-strip fl-tstrip"><div class="fl-sscroll">${stripSVG(ctx, W, null)}</div></div>` : '');
  const key = ctx.hy === 'payer' ? `<div class="fl-legend fl-tkey"><span class="small">Bars = paid by payer, one scale (tallest ${esc(fmt('paid', glyphMax(ctx)))}):</span>${PAYERS.map(p => `<span><i style="background:${SRC_COL[p]}"></i>${esc(SRC_NAME[p])}</span>`).join('')}</div>` : '';
  return wrapSVG(W, H, L, ctx, `<g class="fl-glyphs">${glyphsSVG(ctx, L)}</g>`) + key;
}
function wrapSVG(W, H, L, ctx, extra){
  const cls = g => { const s = litOf(ctx, g); return s === null ? '' : s ? ' dsl-sel fl-lit' : ' dsl-dim fl-dim'; };
  const ln = L.links.map(g => `<path class="fl-link${g.back ? ' back' : ''}${cls(g)}" d="${bandPath(g)}" fill="${g.fill}" data-cfd="care_path" data-cfv="${esc(pickOf(ctx, g).value)}" data-key="${esc(g.key)}"><title>${esc(linkTitle(ctx, g))}</title></path>`).join('');
  const nd = L.nodes.map(g => `<rect class="fl-node${g.empty ? ' empty' : ''}${g.ghost ? ' ghost' : ''}${g.card ? ' card' : ''}${cls(g)}" x="${(g.x - g.w / 2).toFixed(1)}" y="${(g.y - g.h / 2).toFixed(1)}" width="${g.w.toFixed(1)}" height="${g.h.toFixed(1)}" rx="${g.rx.toFixed(1)}" fill="${g.fill}" style="--nc:${g.fill}" data-cfd="care_node" data-cfv="${esc(pickOf(ctx, g).value)}" data-key="${esc(g.key)}"><title>${esc(nodeTitle(ctx, g.id, g.step))}</title></rect>`).join('');
  return `<svg class="fl-svg fl-${L.m}" viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(C.MODE_NAME[L.m] || '')} of ${esc(ATTR_NAME[ctx.attr])}">${ln}${nd}${extra}${labelsSVG(L)}</svg>`;
}
function labelsSVG(L){
  return L.heads.map(h => `<text class="fl-head" x="${h.x.toFixed(1)}" y="${h.y.toFixed(1)}" text-anchor="middle">${esc(h.t)}</text>`).join('') +
    L.labels.map(l => `<text class="fl-lab ${l.cls}" x="${l.x.toFixed(1)}" y="${l.y.toFixed(1)}" text-anchor="${l.anchor}"${l.cls === 'side' ? ' dominant-baseline="middle"' : ''}>${esc(l.t)}${l.s ? `<tspan class="fl-sub" ${l.cls === 'side' ? `x="${l.x.toFixed(1)}" dy="13"` : `x="${l.x.toFixed(1)}" dy="13"`}>${esc(l.s)}</tspan>` : ''}</text>`).join('');
}
// Dots at rest: every member where they were last seen at the end of the window (or at FL.T when time is on).
function seats(n){ const out = []; for (let i = 0; i < n; i++){ const r = 3.5 * Math.sqrt(i + .5), a = i * 2.39996; out.push([r * Math.cos(a), r * Math.sin(a)]); } return out; }
function dotsAt(ctx, L, T){
  const span = C.span(ctx.V); if (!span) return {dots: [], occ: {}};
  const at = T == null || !ctx.F.date ? span.t1 : T, pos = {}; L.nodes.forEach(g => pos[g.id] = g);
  const occ = {}, dots = [], byKey = new Map();
  for (const m of Object.keys(ctx.V.byMember)){
    const w = C.whereAt(ctx.V.byMember[m], at, 6); if (!w) continue;
    if (w.at){ if (!pos[w.at]) continue; (occ[w.at] = occ[w.at] || []).push(m); const d = {m, at: w.at, visit: w.visit}; dots.push(d); byKey.set(m, d); }
    else { const a = pos[w.from], b = pos[w.to]; if (!a || !b) continue; const lk = L.links.find(g => g.a === w.from && g.b === w.to); const p = lk ? lk.p : bentLink(a, b, 0, 0);
      const u = w.u < .5 ? 2 * w.u * w.u : 1 - Math.pow(-2 * w.u + 2, 2) / 2, [x, y] = bez(p, u); dots.push({m, x, y, moving: true, from: w.from, to: w.to, visit: w.visit}); }
  }
  for (const [id, ms] of Object.entries(occ)){ const s = seats(ms.length), g = pos[id]; ms.sort().forEach((m, i) => { const d = byKey.get(m); d.x = g.x + s[i][0]; d.y = g.y + s[i][1]; }); }
  return {dots, occ, at};
}
const occR = n => Math.max(18, 3.5 * Math.sqrt(n + .5) + 9);
function dotsStatic(ctx, L, W, H){
  const D = dotsAt(ctx, L, ctx.T);
  L.nodes.forEach(g => { const n = (D.occ[g.id] || []).length, r = occR(n); g.w = g.h = 2 * r; g.rx = r; });
  L.labels = L.nodes.map(g => ({x: g.x, y: g.y + g.h / 2 + 14, t: ctx.nodes.find(n => n.id === g.id).label, s: plural((D.occ[g.id] || []).length, 'member'), anchor: 'middle', cls: ''}));
  const lit = ctx.P.src && state.dashFocus && state.dashFocus.attr === 'flow_member' ? new Set(state.dashFocus.values || [state.dashFocus.value]) : null;
  const dots = D.dots.map(d => `<circle data-dv="1" class="fl-dot${lit ? (lit.has(d.m) ? ' fl-lit' : ' fl-dim') : ''}" cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="2.7" fill="${SRC_COL[ctx.V.payerOf[d.m]] || '#666'}" data-cfd="flow_member" data-cfv="${esc(d.m)}"><title>${esc(memberTitle(ctx, d.m))}</title></circle>`).join('');
  return wrapSVG(W, H, L, ctx, `<g class="fl-dots">${dots}</g>`).replace('class="fl-svg', 'class="fl-svg fl-nodes-soft');
}
function memberTitle(ctx, m){
  const vs = ctx.V.byMember[m] || [], nm = id => (ctx.nodes.find(n => n.id === id) || {label: id}).label;
  return `Member ${m} (${SRC_NAME[ctx.V.payerOf[m]] || ''}): ${vs.map(v => `${nm(v.node)} ${v.start.slice(5).replace('-', '/')}`).join(' → ')}`;
}

// ------------------------------------------------------------------ the live stage: persistent elements, tweened from frame to frame
function Stage(svg){ this.svg = svg; this.gL = svgEl('g', {class: 'fl-links'}); this.gN = svgEl('g', {class: 'fl-nodes'}); this.gG = svgEl('g', {class: 'fl-glyphs'}); this.gD = svgEl('g', {class: 'fl-dots'}); this.gT = svgEl('g', {class: 'fl-labels'});
  svg.append(this.gL, this.gN, this.gG, this.gD, this.gT); this.cur = new Map(); this.els = new Map(); this.anim = 0; }
const lerp = (a, b, u) => a + (b - a) * u;
const ease = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
Stage.prototype.show = function(L, ctx, animate){
  (this.pending || []).forEach(k => { if (!this.cur.has(k)){ const e = this.els.get(k); e && e.remove(); this.els.delete(k); } }); this.pending = [];
  const prev = this.cur, next = new Map(), from = new Map(), byBase = new Map();
  prev.forEach((g, k) => { if (!byBase.has(g.base)) byBase.set(g.base, g); });
  const all = [...L.links, ...L.nodes];
  all.forEach(g => { next.set(g.key, g); from.set(g.key, prev.get(g.key) || byBase.get(g.base) || null); });
  const exits = [...prev.values()].filter(g => !next.has(g.key)); this.pending = exits.map(g => g.key);
  // elements
  all.forEach(g => {
    let e = this.els.get(g.key);
    if (!e){ e = svgEl(g.p ? 'path' : 'rect', {}); e.appendChild(svgEl('title', {})); (g.p ? this.gL : this.gN).appendChild(e); this.els.set(g.key, e); }
    const s = litOf(ctx, g);
    e.setAttribute('class', (g.p ? 'fl-link' + (g.back ? ' back' : '') : 'fl-node' + (g.empty ? ' empty' : '') + (g.ghost ? ' ghost' : '') + (g.card ? ' card' : '')) + (s === null ? '' : s ? ' fl-lit' : ' fl-dim'));
    e.setAttribute('fill', g.fill); e.style.setProperty('--nc', g.fill); const pk = pickOf(ctx, g); e.dataset.cfd = pk.attr; e.dataset.cfv = pk.value; e.dataset.key = g.key;
    if (!g.p && !g.ghost){ e.dataset.node = g.id; e.setAttribute('tabindex', '0'); e.setAttribute('role', 'button'); } else { e.setAttribute('tabindex', '0'); e.setAttribute('role', 'button'); }
    const t = g.p ? linkTitle(ctx, g) : nodeTitle(ctx, g.id, g.step); e.firstChild.textContent = t; e.setAttribute('aria-label', t + '. Enter cross-filters by it' + (g.p ? '' : '; arrow keys move it'));
  });
  exits.forEach(g => { const e = this.els.get(g.key); if (e){ e.style.pointerEvents = 'none'; e.removeAttribute('tabindex'); } });
  this.gG.innerHTML = glyphsSVG(ctx, L); this.gG.classList.remove('in', 'now'); if (animate && prev.size && !reduced()){ void this.gG.getBoundingClientRect(); this.gG.classList.add('in'); } else this.gG.classList.add('now');
  this.gT.innerHTML = labelsSVG(L); this.gT.classList.remove('in', 'now'); if (animate && prev.size){ void this.gT.getBoundingClientRect(); this.gT.classList.add('in'); } else this.gT.classList.add('now');
  const draw = u => {
    const k = ease(u);
    all.forEach(g => { const e = this.els.get(g.key), f = from.get(g.key);
      if (g.p){ const s = f && f.p ? f : null, gg = s ? {p: g.p.map((v, i) => lerp(s.p[i], v, k)), w0: lerp(s.w0, g.w0, k), w1: lerp(s.w1, g.w1, k)} : g;
        e.setAttribute('d', bandPath(gg)); e.style.opacity = s || k >= 1 ? '' : k; }
      else { const s = f && !f.p ? f : {x: g.x, y: g.y, w: 0, h: 0, rx: 0};
        const x = lerp(s.x, g.x, k), y = lerp(s.y, g.y, k), w = lerp(s.w, g.w, k), h = lerp(s.h, g.h, k), rx = lerp(s.rx, g.rx, k);
        e.setAttribute('x', (x - w / 2).toFixed(1)); e.setAttribute('y', (y - h / 2).toFixed(1)); e.setAttribute('width', Math.max(0, w).toFixed(1)); e.setAttribute('height', Math.max(0, h).toFixed(1)); e.setAttribute('rx', Math.min(rx, w / 2, h / 2).toFixed(1)); } });
    exits.forEach(g => { const e = this.els.get(g.key); if (!e) return; const t = g.ghost ? null : next.get(g.base) || [...next.values()].find(x => x.base === g.base); e.style.opacity = Math.max(0, 1 - u / .45);
      if (g.p){ if (t && t.p) e.setAttribute('d', bandPath({p: g.p.map((v, i) => lerp(v, t.p[i], k)), w0: lerp(g.w0, t.w0, k), w1: lerp(g.w1, t.w1, k)})); }
      else if (t && !t.p){ const x = lerp(g.x, t.x, k), y = lerp(g.y, t.y, k), w = lerp(g.w, t.w, k), h = lerp(g.h, t.h, k); e.setAttribute('x', x - w / 2); e.setAttribute('y', y - h / 2); e.setAttribute('width', w); e.setAttribute('height', h); } });
  };
  cancelAnimationFrame(this.anim);
  const done = () => { exits.forEach(g => { if (next.has(g.key)) return; const e = this.els.get(g.key); e && e.remove(); this.els.delete(g.key); }); this.pending = []; };
  if (!animate || reduced() || !prev.size){ draw(1); done(); }
  else { const t0 = performance.now(), D = 720; const tick = now => { const u = Math.min(1, (now - t0) / D); draw(u); if (u < 1) this.anim = requestAnimationFrame(tick); else done(); }; this.anim = requestAnimationFrame(tick); }
  this.cur = next; this.L = L;
};

// ------------------------------------------------------------------ the board: fields snap onto the nodes
const HUE = {as: '#b4236b', node: '#4b3fd1', link: '#2a86c7', weight: '#c2410c', order: '#7a4fb0', who: '#3d7d6a', when: '#3d7d6a'};
const PIECES = {
  n_setting: {label: 'Care setting', rail: 'nodes', teeth: ['node'], hue: HUE.node, tip: 'Nodes: Office, Emergency, Hospital stay … (from Bill kind)'},
  n_specialty: {label: 'Specialty group', rail: 'nodes', teeth: ['node'], hue: HUE.node, tip: 'Nodes: Primary care, Emergency, Hospital … (from the billing provider’s specialty)'},
  l_next: {label: 'Next visit', rail: 'links', teeth: ['node'], hue: HUE.link, tip: 'Links: from one visit to the member’s next visit at another node'},
  w_members: {label: 'Members', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: distinct members'},
  w_visits: {label: 'Visits', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: visits at a node, moves along a link'},
  w_paid: {label: 'Paid', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: settled paid amount'},
  o_visit: {label: 'Visit order', rail: 'order', teeth: ['node', 'link'], hue: HUE.order, tip: 'Order: 1st visit, 2nd visit … as columns'},
  f_member: {label: 'Member', rail: 'follow', teeth: ['node'], hue: HUE.who, tip: 'Entity: one dot per member'},
  f_date: {label: 'Service date', rail: 'follow', teeth: ['node', 'who'], hue: HUE.when, tip: 'Time: the dots move on the calendar'},
  g_payer: {label: 'Paid by payer', rail: 'as', teeth: ['node'], hue: HUE.as, tip: 'Hybrid: each node drawn as a small chart of paid by payer, one scale for every node'},
  g_strip: {label: 'Journey strip', rail: 'as', teeth: ['who'], hue: HUE.as, tip: 'Hybrid: every member’s visits on a calendar strip under the dots; pick a row or a dot and the other lights up'},
};
const has = (st, r, id) => (st[r] || []).includes(id);
function fit(id, rail, st){
  const nm = id2 => PIECES[id2].label;
  if (rail === 'nodes') return {ok: true, forecast: (st.nodes || []).length ? `swaps the nodes; the fields stay on` : 'draws the nodes on the map'};
  if (!(st.nodes || []).length) return {ok: false, plain: 'Every flow starts from nodes. Snap in what the nodes are first.', why: `${nm(id)} attaches to nodes, and the board has none.`, clashes: [],
    fixes: [{label: 'Snap in Care setting, then this', apply: s => { s.nodes = ['n_setting']; s[rail] = rail === 'follow' && id === 'f_date' ? ['f_member', 'f_date'] : rail === 'order' ? (s.links = ['l_next'], [id]) : [id]; }}]};
  if (id === 'o_visit' && (st.follow || []).length) return {ok: false, plain: 'Visit order and the dots both say where a member is next. Columns by visit order line every member up at their own 1st, 2nd and 3rd visits; dots follow the calendar. Pick one.', why: 'order conflicts with an entity on the follow rail', clashes: st.follow.slice(),
    fixes: [{label: 'Use Visit order (take the dots off)', apply: s => { s.follow = []; s.order = ['o_visit']; if (!(s.links || []).length) s.links = ['l_next']; }}]};
  if (rail === 'follow' && (st.order || []).length) return {ok: false, plain: 'Dots follow the calendar; Visit order lines every member up at their own 1st, 2nd and 3rd visits. Pick one.', why: 'an entity conflicts with the order rail', clashes: st.order.slice(),
    fixes: [{label: 'Use the dots (take Visit order off)', apply: s => { s.order = []; s.follow = id === 'f_date' ? ['f_member', 'f_date'] : uniq([...(s.follow || []), id]); }}]};
  if (id === 'o_visit' && !(st.links || []).length) return {ok: false, plain: 'Visit order puts each step in its own column, and the links are what join one step to the next. Snap in Next visit too.', why: 'order needs links', clashes: [],
    fixes: [{label: 'Snap in Next visit and Visit order', apply: s => { s.links = ['l_next']; s.order = ['o_visit']; }}]};
  if (id === 'f_date' && !has(st, 'follow', 'f_member')) return {ok: false, plain: 'A date moves something, and nothing is following yet. Snap in Member first: one dot per member.', why: 'time needs an entity', clashes: [],
    fixes: [{label: 'Snap in Member and Service date', apply: s => { s.follow = ['f_member', 'f_date']; }}]};
  if (rail === 'as'){
    const m0 = C.mode(st);
    if (id === 'g_payer' && (m0 === 'sankey' || m0 === 'alluvial')) return {ok: false, plain: `${aAn(C.MODE_NAME[m0], true)} node is a bar as tall as what flows through it, so a chart can’t sit inside it. Charts fit in nodes that are places: a map, bubbles or a network.`, why: 'a chart needs a node that is a place, not a flow bar', clashes: (st.weight || []).concat(st.order || []),
      fixes: [{label: 'Make it a network of charts (take the weight off)', apply: s => { s.weight = []; s.order = []; s.as = ['g_payer']; }}, {label: 'Make it bubbles of charts (take the links off)', apply: s => { s.links = []; s.order = []; if (!(s.weight || []).length) s.weight = ['w_members']; s.as = ['g_payer']; }}]};
    if (id === 'g_payer' && m0 === 'dots') return {ok: false, plain: 'Dots crowd into the nodes, so there’s no room for a chart inside them. Take the dots off for nodes drawn as charts, or try the Journey strip, which goes with the dots.', why: 'dots fill the node', clashes: (st.follow || []).slice(),
      fixes: [{label: 'Nodes as charts (take the dots off)', apply: s => { s.follow = []; s.as = ['g_payer']; }}, {label: 'Use the Journey strip instead', apply: s => { s.as = ['g_strip']; }}]};
    if (id === 'g_strip' && !has(st, 'follow', 'f_member')) return {ok: false, plain: 'The strip has one row per member, so it needs members on the board. Snap in Member and Service date: the dots and the strip are the same rows, drawn two ways.', why: 'the strip needs an entity', clashes: [],
      fixes: [{label: 'Snap in Member, Service date and the strip', apply: s => { s.order = []; s.follow = ['f_member', 'f_date']; if (!(s.links || []).length) s.links = ['l_next']; s.as = ['g_strip']; }}]};
    return {ok: true, forecast: id === 'g_payer' ? 'draws each node as a chart of paid by payer' : 'adds a row per member under the dots, on the calendar'};
  }
  const F = C.fields(Object.assign({}, st, {[rail]: rail === 'follow' ? uniq([...(st.follow || []), id]) : [id]}));
  const m = C.mode(Object.assign({}, st, {[rail]: rail === 'follow' ? uniq([...(st.follow || []), id]) : [id]}));
  return {ok: true, forecast: `draws a ${C.MODE_NAME[m].toLowerCase()}${F.weight && m === 'sankey' ? ': the links become bands' : ''}`};
}
// Taking a piece out takes out what depends on it.
function after(st, ev){
  if (!(st.nodes || []).length){ ['links', 'weight', 'order', 'follow'].forEach(r => st[r] = []); return; }
  if (!(st.links || []).length) st.order = [];
  if (!has(st, 'follow', 'f_member')) st.follow = [];
  const as = ((st.as || [])[0] || '').replace('g_', ''); if (as && !C.hybridOK(as, C.mode(st))){ st.as = []; FL.hyOff = PIECES['g_' + as].label; }
}

// ------------------------------------------------------------------ the tab
const VIEW = {};
function mount(){
  const host = document.getElementById('flowsmount'); if (!host || VIEW.host === host) return !!VIEW.host;
  VIEW.host = host;
  host.innerHTML = `<div class="fl-wrap">
    <div class="fl-top"><div><h2>Flows <span class="fl-tag">from nodes</span></h2><p class="fl-lede">Where members go between care settings. <b>Add a field and the chart changes</b>: nodes are a map, links make a network, a weight turns links into Sankey bands, members make dots. Edit the nodes and every view follows.</p></div>
      <div class="fl-acts"><button class="chipbtn" data-flpin title="Add this flow to the Dashboard, where it cross-filters the other tiles">📌 Pin to dashboard</button></div></div>
    <div class="fl-main"><div class="fl-side"><div class="fl-board"></div><aside class="fl-rows" aria-label="Node rows"></aside></div>
      <div class="fl-stagecol"><div class="fl-modes" role="group" aria-label="What the fields draw"></div><div class="fl-note" aria-live="polite"></div>
      <div class="fl-canvas"><svg class="fl-svg" role="img"></svg><div class="fl-time" hidden></div><div class="fl-legend"></div></div><div class="fl-strip" hidden></div>
      <div class="fl-linked"><h3>Linked charts <span class="small">pick a node, a band or a dot and these keep only those members; click a bar and the flow does the same</span></h3><div class="fl-ltiles"></div></div></div></div>
    <details class="fl-receipt"><summary>How this is drawn</summary><div></div></details>
    <div class="fl-tip" role="tooltip"></div><div class="dsl-sr" aria-live="polite" id="fllive"></div></div>`;
  VIEW.svg = host.querySelector('.fl-canvas svg'); VIEW.stage = new Stage(VIEW.svg);
  VIEW.board = SnapKit.board(host.querySelector('.fl-board'), {
    name: 'Flow board', slots: [{id: 'node', label: 'nodes'}, {id: 'link', label: 'links'}, {id: 'who', label: 'an entity'}], keyLabel: 'Teeth: what a piece needs',
    rails: [{id: 'nodes', kw: 'Draw', what: 'nodes', kind: 'socket', max: 1, empty: 'what are the nodes?'},
      {id: 'links', kw: 'linked by', what: 'links', kind: 'tab', max: 1, empty: 'add links for a network'},
      {id: 'weight', kw: 'sized by', what: 'weight', kind: 'tab', max: 1, empty: 'add a weight for bands or bubbles'},
      {id: 'order', kw: 'in order of', what: 'visits as columns', kind: 'tab', max: 1, empty: 'visit order unrolls loops'},
      {id: 'follow', kw: 'following', what: 'members over time', kind: 'tab', max: 2, empty: 'members make dots'},
      {id: 'as', kw: 'drawn with', what: 'a second chart', kind: 'tab', max: 1, empty: 'hybrids: a chart in each node, or a journey strip'}],
    pieces: PIECES, tray: Object.keys(PIECES), state: FL.board, fit, after, trayLabel: 'Fields',
    toothWords: {tab: 'needs', socket: 'gives'},
    tooth: (id, slot, st) => { const t = (PIECES[id].teeth || []); if (!t.includes(slot)) return ''; const ok = slot === 'node' ? (st.nodes || []).length : slot === 'link' ? (st.links || []).length : has(st, 'follow', 'f_member'); return ok ? 'lock' : 'clash'; },
    onChange: (st, ev) => {
      // the kit runs after() on removals only; a snap that leaves a hybrid without its host takes the hybrid off too
      if (ev.type === 'snap' || ev.type === 'fix'){ const was = JSON.stringify(st.as || []); after(st, ev); if (JSON.stringify(st.as || []) !== was && VIEW.board) VIEW.board.render(); }
      FL.board = JSON.parse(JSON.stringify(st)); draw(true); },
    replayPause: 900,
  });
  wire(host);
  return true;
}
function say(t){ const l = document.getElementById('fllive'); if (l){ l.textContent = ''; setTimeout(() => l.textContent = t, 30); } FL.said = t; }
const modeRecipe = {map: ['nodes'], bubbles: ['nodes', 'weight'], network: ['nodes', 'links'], sankey: ['nodes', 'links', 'weight'], alluvial: ['nodes', 'links', 'weight', 'order'], dots: ['nodes', 'member', 'date']};
const ICON = {
  map: '<circle cx="12" cy="14" r="4"/><circle cx="30" cy="8" r="4"/><circle cx="40" cy="24" r="4"/><circle cx="22" cy="28" r="4"/>',
  bubbles: '<circle cx="13" cy="15" r="8"/><circle cx="31" cy="9" r="3.5"/><circle cx="40" cy="24" r="5"/><circle cx="23" cy="29" r="2.5"/>',
  network: '<path d="M12 14 L30 8 L40 24 L22 28 Z M12 14 L40 24" fill="none" stroke="currentColor" stroke-width="1.4"/><circle cx="12" cy="14" r="3.5"/><circle cx="30" cy="8" r="3.5"/><circle cx="40" cy="24" r="3.5"/><circle cx="22" cy="28" r="3.5"/>',
  sankey: '<rect x="6" y="5" width="4" height="26"/><rect x="38" y="4" width="4" height="12"/><rect x="38" y="20" width="4" height="12"/><path d="M10 6 C24 6 24 5 38 5 L38 15 C24 15 24 16 10 16Z M10 18 C24 18 24 21 38 21 L38 31 C24 31 24 30 10 30Z" opacity=".45"/>',
  alluvial: '<rect x="5" y="4" width="3.5" height="28"/><rect x="22" y="4" width="3.5" height="12"/><rect x="22" y="20" width="3.5" height="12"/><rect x="39" y="4" width="3.5" height="28"/><path d="M8.5 5 C15 5 15 5 22 5 L22 15 C15 15 15 15 8.5 15Z M8.5 17 C15 17 15 21 22 21 L22 31 C15 31 15 31 8.5 31Z M25.5 5 C32 5 32 5 39 5 L39 31 C32 31 32 31 25.5 31Z" opacity=".45"/>',
  dots: '<circle cx="13" cy="16" r="9" opacity=".18"/><circle cx="36" cy="20" r="9" opacity=".18"/>' + [[10,14],[14,18],[16,13],[11,19],[33,18],[38,22],[36,16],[24,12]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.8"/>`).join(''),
};
function modesHTML(ctx){
  const m = ctx.m, F = ctx.F, tool = (state.vz || {}).tool || 'advanced';
  const words = {nodes: ATTR_NAME[ctx.attr] || 'nodes', links: 'Next visit', weight: W8[ctx.kind].name, order: 'Visit order', member: 'Member', date: 'Service date'};
  return C.MODES.map(id => {
    const lvl = tool === 'advanced' ? null : DViz.native('feature', 'flow_' + id, tool);
    return `<button type="button" class="fl-mode${m === id ? ' on' : ''}" data-flmode="${id}" aria-pressed="${m === id}" title="${esc(modeRecipe[id].map(r => words[r]).join(' + '))}${lvl ? ` · ${DViz.TOOLS[tool]}: ${lvl.level === 'native' ? 'built in' : lvl.level === 'extension' ? 'add-on' : 'drawn by DERPYBase'}` : ''}">
      <svg viewBox="0 0 48 36" aria-hidden="true">${ICON[id]}</svg><b>${C.MODE_NAME[id]}</b><span>${modeRecipe[id].map(r => `<i class="${(r === 'member' ? F.member : r === 'date' ? F.date : r === 'nodes' ? !!F.nodes : r === 'weight' ? !!F.weight : F[r]) ? 'on' : ''}">${esc(r === 'nodes' ? 'nodes' : r === 'member' ? 'member' : r)}</i>`).join('<wbr>+')}</span>${lvl ? `<em class="lvl ${lvl.level}">${lvl.level === 'native' ? 'built in' : lvl.level === 'extension' ? 'add-on' : 'drawn by us'}</em>` : ''}</button>`;
  }).join('');
}
const SENT = {
  empty: () => 'Snap in what the nodes are to start.',
  map: c => `${ATTR_NAME[c.attr]} alone is a map: ${plural(c.nodes.filter(n => !n.hidden).length, 'node')} where you put them. Drag one onto another to merge them.`,
  bubbles: c => `${ATTR_NAME[c.attr]} + ${W8[c.kind].name} = bubbles: each node as big as its ${c.kind === 'paid' ? 'paid amount' : W8[c.kind].unit}.`,
  network: c => `${ATTR_NAME[c.attr]} + Next visit = a network: ${plural(Object.keys(c.G.links).length, 'kind')} of move between nodes. Add a weight and the links become bands.`,
  sankey: c => `${ATTR_NAME[c.attr]} + Next visit + ${W8[c.kind].name} = a Sankey: each band as wide as the ${c.kind === 'paid' ? 'paid amount at the visit it reaches (paid isn’t conserved through a node, so bands in and out of it need not match)' : c.kind === 'members' ? 'members who made the move' : 'moves'}. Columns follow your map, left to right.`,
  alluvial: c => `+ Visit order = an alluvial chart: every member’s 1st, 2nd, 3rd … visit in its own column, so loops unroll left to right.`,
  dots: c => c.F.date ? `+ Member + Service date = dots: ${plural(Object.keys(c.V.byMember).length, 'member')}, each moving to the next node at its next claim.` : `+ Member = dots: each member where they were last seen. Add Service date to watch them move.`,
};

const aAn = (w, cap) => ((/^[aeiou]/i.test(w) ? 'an ' : 'a ') + w.toLowerCase()).replace(/^a/, c => cap ? c.toUpperCase() : c);
const HY_SENT = {
  payer: c => `+ Paid by payer = nodes as charts: each ${ATTR_NAME[c.attr].toLowerCase()} shows its paid split by payer, on one scale for every node.`,
  strip: c => `+ Journey strip = the same ${plural(Object.keys(c.V.byMember).length, 'member')} as rows on the calendar; pick a row or a dot and the other lights up.`,
};
function stripUI(ctx){
  const el = VIEW.host.querySelector('.fl-strip'); if (!el) return;
  if (ctx.hy !== 'strip'){ el.hidden = true; el.innerHTML = ''; return; }
  el.hidden = false;
  VIEW.stripM = null;
  const key = ctx.nodes.filter(n => !n.hidden).map(n => `<span><i style="background:${n.color}"></i>${esc(n.label)}</span>`).join('');
  el.innerHTML = `<div class="fl-shead"><b>Journey strip</b> <span class="small">one row per member, movers first; each bar is a visit${ctx.F.date ? '; dashed line = the dots’ date' : ''}. Pick a row to light its dot.</span><span class="fl-skey">${key}</span></div><div class="fl-sscroll">${stripSVG(ctx, VIEW.W, FL.T)}</div>`;
}
// a dot under the pointer lights its member's row in the strip
function stripHover(m){
  if (VIEW.stripM === m) return; const sv = VIEW.host && VIEW.host.querySelector('.fl-ssvg');
  if (sv && VIEW.stripM){ const o = sv.querySelector(`.fl-srow[data-cfv="${CSS.escape(VIEW.stripM)}"]`); o && o.classList.remove('fl-hover'); }
  VIEW.stripM = m; if (sv && m){ const r = sv.querySelector(`.fl-srow[data-cfv="${CSS.escape(m)}"]`); r && r.classList.add('fl-hover'); }
}
function stripCursor(){
  const sv = VIEW.host && VIEW.host.querySelector('.fl-ssvg'), c = sv && sv.querySelector('.fl-scur'); if (!c || FL.T == null) return;
  const t0 = +sv.dataset.t0, t1 = +sv.dataset.t1, W = +sv.dataset.w, x = PAD.l + (FL.T - t0) / Math.max(1, t1 - t0) * (W - PAD.l - PAD.r);
  c.setAttribute('x1', x.toFixed(1)); c.setAttribute('x2', x.toFixed(1));
}
function draw(animate){
  if (!mount()) return;
  const ctx = compute(FL.board, 'flows'); VIEW.ctx = ctx;
  const host = VIEW.host, cv = host.querySelector('.fl-canvas');
  const W = Math.max(640, Math.round(cv.clientWidth || 900)), H = Math.max(400, Math.min(600, Math.round(W * .56), window.innerHeight - 330));
  VIEW.W = W; VIEW.H = H; VIEW.svg.setAttribute('viewBox', `0 0 ${W} ${H}`); VIEW.svg.setAttribute('class', 'fl-svg fl-' + ctx.m + (ctx.m === 'dots' ? ' fl-nodes-soft' : ''));
  VIEW.svg.setAttribute('aria-label', `${C.MODE_NAME[ctx.m] || 'Empty board'} of ${ATTR_NAME[ctx.attr]}`);
  host.querySelector('.fl-modes').innerHTML = modesHTML(ctx) + `<p class="fl-sent">${esc(SENT[ctx.m](ctx))}${ctx.hy ? ' <b class="fl-hy">' + esc(HY_SENT[ctx.hy](ctx)) + '</b>' : ''}</p>`;
  const L = layout(ctx, W, H); VIEW.L = L;
  VIEW.stage.show(L, ctx, animate);
  timeUI(ctx);
  if (ctx.m === 'dots') startDots(ctx, L); else stopDots();
  timeButton();
  rowsUI(ctx); noteUI(ctx); legendUI(ctx); linkedUI(ctx); receiptUI(ctx); stripUI(ctx);
  if (FL.hyOff){ const t = `${FL.hyOff} came off: it doesn’t fit ${aAn(C.MODE_NAME[ctx.m] || '')}. ${FL.hyOff === PIECES.g_payer.label ? 'Charts fit in a map, bubbles or a network.' : 'The strip goes with the dots.'}`; say(t); VIEW.hyNote = {t, m: ctx.m}; FL.hyOff = null; noteUI(ctx); }
  FL.last = {mode: ctx.m, visits: ctx.V.nVisits, moves: ctx.V.nMoves, members: Object.keys(ctx.V.byMember).length};
}
FL.draw = draw; FL.compute = compute; FL.layout = layout; FL.staticSVG = staticSVG;

// ------------------------------------------------------------------ dots, live: positions glide toward where the store says each member is
function startDots(ctx, L){
  const sp = C.span(ctx.V); if (!sp){ VIEW.stage.gD.innerHTML = ''; return; }
  const entering = VIEW.dmode !== (ctx.F.date ? 'timed' : 'still'); VIEW.dmode = ctx.F.date ? 'timed' : 'still';
  if (entering && ctx.F.date){ FL.T = sp.t0; FL.playing = !reduced() && !FL.noAutoplay; }
  if (FL.T == null || FL.T < sp.t0 || FL.T > sp.t1) FL.T = ctx.F.date ? sp.t0 : sp.t1;
  if (!ctx.F.date) FL.T = sp.t1;
  const g = VIEW.stage.gD; VIEW.dots = VIEW.dots || new Map();
  const lit = ctx.P.src && state.dashFocus && state.dashFocus.attr === 'flow_member' ? new Set(state.dashFocus.values || [state.dashFocus.value]) : null;
  const keep = new Set(Object.keys(ctx.V.byMember));
  [...VIEW.dots.keys()].forEach(m => { if (!keep.has(m)){ VIEW.dots.get(m).e.remove(); VIEW.dots.delete(m); } });
  keep.forEach(m => { let d = VIEW.dots.get(m); if (!d){ const e = svgEl('circle', {r: 2.7, class: 'fl-dot'}); e.appendChild(svgEl('title', {})); g.appendChild(e); d = {e, x: null, y: null}; VIEW.dots.set(m, d); }
    d.e.setAttribute('fill', SRC_COL[ctx.V.payerOf[m]] || '#666'); d.e.dataset.cfd = 'flow_member'; d.e.dataset.cfv = m; d.e.firstChild.textContent = memberTitle(ctx, m);
    d.e.setAttribute('class', 'fl-dot' + (lit ? (lit.has(m) ? ' fl-lit' : ' fl-dim') : '')); });
  VIEW.sp = sp; VIEW.dctx = ctx; VIEW.dL = L;
  kick();
}
function stopDots(){ if (VIEW.loop) cancelAnimationFrame(VIEW.loop); VIEW.loop = 0; FL.playing = false; VIEW.dmode = null; if (VIEW.dots){ VIEW.dots.forEach(d => d.e.remove()); VIEW.dots.clear(); } }
function dotsTick(now){
  const ctx = VIEW.dctx, L = VIEW.dL, sp = VIEW.sp; if (!ctx || state.tab !== 'flows'){ VIEW.loop = 0; return; }
  const dt = Math.min(80, now - VIEW.last); VIEW.last = now;
  if (FL.playing && ctx.F.date){ FL.T += dt * FL.speed * (30 * C.DAY / 1300); if (FL.T >= sp.t1){ FL.T = sp.t1; FL.playing = false; timeButton(); } timeSync(); }
  const D = dotsAt(ctx, L, FL.T), snap = reduced() || VIEW.jump; VIEW.jump = false;
  const where = new Map(D.dots.map(d => [d.m, d])); let moved = 0;
  VIEW.dots.forEach((d, m) => { const t = where.get(m);
    if (!t){ d.e.style.display = 'none'; d.x = null; return; }
    d.e.style.display = '';
    if (d.x == null || snap){ d.x = t.x; d.y = t.y; } else { const a = t.moving ? .5 : .2; moved = Math.max(moved, Math.abs(t.x - d.x), Math.abs(t.y - d.y)); d.x += (t.x - d.x) * a; d.y += (t.y - d.y) * a; }
    d.e.style.opacity = ''; d.e.setAttribute('cx', d.x.toFixed(1)); d.e.setAttribute('cy', d.y.toFixed(1)); d.e.classList.toggle('moving', !!t.moving); });
  // node bubbles breathe with who is there now
  VIEW.occ = {}; L.nodes.forEach(g => { const n = (D.occ[g.id] || []).length; VIEW.occ[g.id] = n; const e = VIEW.stage.els.get(g.key); if (!e) return;
    const r0 = +e.getAttribute('width') / 2 || 0, r = r0 + (occR(n) - r0) * (snap ? 1 : .2); e.setAttribute('x', (g.x - r).toFixed(1)); e.setAttribute('y', (g.y - r).toFixed(1)); e.setAttribute('width', (2 * r).toFixed(1)); e.setAttribute('height', (2 * r).toFixed(1)); e.setAttribute('rx', r.toFixed(1));
    const lab = VIEW.stage.gT.querySelector(`text[data-for="${CSS.escape(g.id)}"]`); if (lab){ lab.setAttribute('y', (g.y + r + 14).toFixed(1)); lab.lastChild.textContent = plural(n, 'member'); lab.lastChild.setAttribute('x', g.x.toFixed(1)); } });
  // settled and paused: stop drawing until something changes (play, scrub, a redraw)
  if (!FL.playing && moved < .05 && !snap && VIEW.settle++ > 30){ VIEW.loop = 0; return; }
  if (FL.playing || moved >= .05) VIEW.settle = 0;
  VIEW.loop = requestAnimationFrame(dotsTick);
}
function kick(){ VIEW.settle = 0; if (!VIEW.loop && VIEW.dctx && state.tab === 'flows' && VIEW.dctx.m === 'dots'){ VIEW.last = performance.now(); VIEW.loop = requestAnimationFrame(dotsTick); } }
function timeUI(ctx){
  const el = VIEW.host.querySelector('.fl-time'), sp = C.span(ctx.V);
  // dots get their own labels: name + who is there now, re-written every frame
  if (ctx.m === 'dots') VIEW.stage.gT.innerHTML = VIEW.L.nodes.map(g => `<text class="fl-lab" data-for="${esc(g.id)}" x="${g.x.toFixed(1)}" y="${(g.y + 36).toFixed(1)}" text-anchor="middle">${esc(ctx.nodes.find(n => n.id === g.id).label)}<tspan class="fl-sub" x="${g.x.toFixed(1)}" dy="13"></tspan></text>`).join('');
  if (ctx.m !== 'dots' || !sp){ el.hidden = true; return; }
  el.hidden = false;
  if (!ctx.F.date){ el.innerHTML = `<span class="fl-asof">Last seen by ${esc(sp.hi)}</span><span class="small">Each dot is a member at the node of their latest claim. Snap in <b>Service date</b> to watch them move.</span>`; return; }
  const days = Math.round((sp.t1 - sp.t0) / C.DAY);
  el.innerHTML = `<button type="button" class="chipbtn fl-play" aria-label="Play">▶</button><input type="range" class="fl-scrub" min="0" max="${days}" step="1" aria-label="Date"><span class="fl-asof" aria-live="off"></span>
    <label class="small">Speed <select class="fl-speed"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label><span class="small fl-seen"></span>`;
  el.querySelector('.fl-speed').value = String(FL.speed);
  timeSync(); timeButton();
}
function timeSync(){
  const el = VIEW.host && VIEW.host.querySelector('.fl-time'); if (!el || el.hidden || !VIEW.sp) return;
  const s = el.querySelector('.fl-scrub'); if (!s) return;
  s.value = Math.round((FL.T - VIEW.sp.t0) / C.DAY);
  const d = new Date(FL.T), lab = `${MON[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`;
  el.querySelector('.fl-asof').textContent = lab; stripCursor();
  if (VIEW.dctx){ const seen = Object.values(VIEW.dctx.V.byMember).filter(vs => C.t(vs[0].start) <= FL.T).length; el.querySelector('.fl-seen').textContent = `${fmtN.format(seen)} of ${fmtN.format(Object.keys(VIEW.dctx.V.byMember).length)} members seen so far`; }
}
function timeButton(){ const b = VIEW.host && VIEW.host.querySelector('.fl-play'); if (b){ b.textContent = FL.playing ? '❚❚' : '▶'; b.setAttribute('aria-label', FL.playing ? 'Pause' : 'Play'); } }

// ------------------------------------------------------------------ node rows: the map is rows a person edits
function rowsUI(ctx){
  const el = VIEW.host.querySelector('.fl-rows'), attr = ctx.attr, G = ctx.G;
  el.innerHTML = `<h4>Node rows <span class="small">${esc(ATTR_NAME[attr])}, from ${esc(attr === 'bill_kind' ? 'Bill kind' : 'Specialty')}</span></h4>
    <p class="small fl-how">Drag a node to move it (left to right is the Sankey’s column order). Drop one node on another to merge them. Rename a node here; move a source value with its chip.</p>
    <ol class="fl-rowlist">${ctx.nodes.map(n => { const g = G.nodes[n.id];
      return `<li data-row="${esc(n.id)}" class="${n.hidden ? 'hid' : ''}"><span class="sw" style="background:${n.color}"></span><input class="fl-name" value="${esc(n.label)}" aria-label="Name of node ${esc(n.label)}"><label class="fl-show" title="Show or hide this node"><input type="checkbox" ${n.hidden ? '' : 'checked'} data-flhide="${esc(n.id)}"> show</label>
        <div class="fl-vals">${n.values.map(v => `<button type="button" class="fl-val" data-flval="${esc(v)}" title="Move ${esc(v)} to another node">${esc(v)} ▾</button>`).join('')}${n.values.length > 1 ? `<button type="button" class="fl-split" data-flsplit="${esc(n.id)}">Split</button>` : ''}</div>
        <div class="small fl-cnt">${n.hidden ? 'hidden: its claims are left out' : g ? `${plural(g.members, 'member')} · ${plural(g.visits, 'visit')} · ${fmt('paid', g.paid)}` : 'no visits'}</div></li>`; }).join('')}</ol>
    <div class="fl-rowacts"><button type="button" class="chipbtn" data-flundo ${FL.hist.length ? '' : 'disabled'}>Undo node edit</button><button type="button" class="chipbtn" data-flreset>Reset nodes</button><button type="button" class="chipbtn" data-flcsv>⇩ Node rows (CSV)</button></div>
    <div class="fl-menu" hidden></div>`;
}
function editNodes(attr, next, msg){ FL.hist.push({attr, nodes: JSON.parse(JSON.stringify(FL.nodes[attr]))}); if (FL.hist.length > 50) FL.hist.shift(); setNodes(attr, next, msg); }
function setNodes(attr, next, msg){ FL.nodes[attr] = next; if (state.dashFocus && /^(care_)/.test(state.dashFocus.attr)) pruneFocus(); draw(true); if (msg) say(msg); }
FL.undoNodes = () => { const h = FL.hist.pop(); if (h) setNodes(h.attr, h.nodes, 'Node edit undone.'); return !!h; };
function pruneFocus(){ const F = state.dashFocus, ok = (F.values || [F.value]).filter(v => { const P = parsePick(v); return nodeRow(P.attr, P.a) && (!P.b || nodeRow(P.attr, P.b)); }); state.dashFocus = ok.length ? (F.kind === 'members' ? memberFocus(F.attr, ok, F.src) : Object.assign({}, F, {value: ok[0], values: ok})) : null; }

// ------------------------------------------------------------------ the note above the canvas: cross-filter and slicers, said the same way the dashboard says them
function noteUI(ctx){
  const el = VIEW.host.querySelector('.fl-note'), F = state.dashFocus, P = ctx.P, bits = [];
  if (F){ const vals = F.values || [F.value];
    bits.push(`<span>Cross-filter: ${P.src ? 'the linked charts and the dashboard keep' : 'this flow, the linked charts and the dashboard keep'} only ${F.picks ? 'claims' : 'members'} with <b>${esc(KEY_ATTRS[F.attr] || F.attr)} = ${esc(vals.map(v => lab(F.attr, v)).join(' or '))}</b>${P.src ? '; the flow highlights it' : ` (${plural(ctx.keep ? ctx.keep.size : 0, 'member')})`}. Ctrl or ⌘-click adds; Esc clears.</span> <button class="chipbtn" data-flclear>Clear</button>`); }
  P.on.forEach(d => bits.push(`<span class="dsl-badge on">Filtered by the ${esc(KEY_ATTRS[d] || (FB[d] || {}).name || d)} slicer</span>`));
  P.notOn.forEach(x => bits.push(`<span class="dsl-badge no">⊘ Not filtered by ${esc(KEY_ATTRS[x.dim] || (FB[x.dim] || {}).name || x.dim)}: claims don’t carry it</span>`));
  if (!FL.movers && ['alluvial', 'sankey', 'network'].includes(ctx.m) && ctx.V.stayers > Object.keys(ctx.V.byMember).length / 2) bits.push(`<span>${plural(ctx.V.stayers, 'member')} of ${fmtN.format(Object.keys(ctx.V.byMember).length)} never leave their first node${ctx.m === 'alluvial' ? ', so the 1st column is mostly them' : ''}.</span> <button class="chipbtn" data-flmovers="1">Show only the ${plural(Object.keys(ctx.V.byMember).length - ctx.V.stayers, 'member')} who moved</button>`);
  if (FL.movers) bits.push(`<span>Only members who moved: ${plural(ctx.V.stayers, 'member')} with one visit are left out.</span> <button class="chipbtn" data-flmovers="0">Show everyone</button>`);
  if (VIEW.hyNote && VIEW.hyNote.m === ctx.m && !ctx.hy) bits.push(`<span class="fl-hyoff">${esc(VIEW.hyNote.t)}</span>`); else VIEW.hyNote = null;
  if (VIEW.pinned && state.dash.some(t => t.id === VIEW.pinned)) bits.push(`<span>Pinned to the dashboard, where it cross-filters the other tiles.</span> <button class="chipbtn" data-flgo>Open dashboard →</button>`);
  if (F && !P.src || (F && P.src)) bits.push(`<button class="chipbtn fl-golinked" data-flscroll>↓ ${LINKED.length} linked charts filtered</button>`);
  const tool = (state.vz || {}).tool || 'advanced';
  if (tool !== 'advanced'){ const lv = DViz.native('feature', 'flow_' + ctx.m, tool); bits.push(`<span class="fl-target">Target ${esc(DViz.TOOLS[tool])}: ${esc(C.MODE_NAME[ctx.m] || '')} is ${lv.level === 'native' ? 'built in' : lv.level === 'extension' ? 'an add-on' : 'drawn by DERPYBase'} (${esc(lv.note)}). Node editing is drawn by DERPYBase.${ctx.hy ? (h => ` ${PIECES['g_' + ctx.hy].label}: ${h.level === 'native' ? 'built in' : h.level === 'extension' ? 'an add-on' : 'drawn by DERPYBase'} (${esc(h.note)}).`)(DViz.native('feature', 'flow_hy_' + ctx.hy, tool)) : ''}</span>`); }
  el.innerHTML = bits.join(' '); el.classList.toggle('on', bits.length > 0);
}
function legendUI(ctx){
  const el = VIEW.host.querySelector('.fl-legend');
  const who = ctx.m === 'empty' ? '' : `<span class="fl-who" role="group" aria-label="Who is drawn"><button type="button" data-flmovers="0" aria-pressed="${!FL.movers}">Everyone</button><button type="button" data-flmovers="1" aria-pressed="${!!FL.movers}">Only members who moved</button></span>`;
  if (ctx.m === 'dots') el.innerHTML = `<span class="small">Dot colour = payer:</span>${['BB', 'HW', 'EC'].map(p => `<span><i style="background:${SRC_COL[p]}"></i>${esc(SRC_NAME[p])}</span>`).join('')}<span class="small">· a dot sits where its member was last seen; the store records claims, not where people are between them</span>`;
  else if (ctx.hy === 'payer') el.innerHTML = `<span class="small">Bars = paid by payer at the node:</span>${PAYERS.map(p => `<span><i style="background:${SRC_COL[p]}"></i>${esc(p)} ${esc(SRC_NAME[p])}</span>`).join('')}<span class="small">· one scale for every card (the tallest bar is ${esc(fmt('paid', glyphMax(ctx)))}); each card prints its tallest bar${ctx.m === 'bubbles' ? `; card size = ${esc(W8[ctx.kind].name.toLowerCase())}` : ''}</span>`;
  else if (ctx.m === 'sankey' && VIEW.L.back) el.innerHTML = `<span class="small">Band colour = the node it leaves. A move back to an earlier column (a return) flows into the hollow “↺ Back to” copy of its node on the right; Visit order unrolls these.</span>`;
  else el.innerHTML = ctx.m === 'empty' ? '' : `<span class="small">${ctx.m === 'network' ? 'Every link has the same weight until you add one; it narrows toward where members went next' : ctx.m === 'alluvial' ? 'Band colour = the node it leaves' : 'Node colour = node; size = ' + (ctx.F.weight ? W8[ctx.kind].name.toLowerCase() : 'the same for every node (no weight yet)')}.</span>`;
  el.insertAdjacentHTML('beforeend', (FL.hist.length ? '<button type="button" class="chipbtn fl-undo2" data-flundo>↶ Undo node edit</button>' : '') + who);
}

// ------------------------------------------------------------------ linked charts: the page's own tiles, cross-filtered by the same key set
const LINKED = [
  {id: 'flk-payer', title: 'Paid by payer', rows: ['payer'], vals: ['paid'], viz: 'bars'},
  {id: 'flk-age', title: 'PMPM by age band', rows: ['age_band'], vals: ['pmpm'], viz: 'bars'},
  {id: 'flk-month', title: 'Paid by month', rows: ['month'], vals: ['paid'], viz: 'line'},
];
function linkedSpec(t){ return Object.assign(specOf(), {rows: t.rows, vals: t.vals, filters: [], viz: t.viz, vz: Object.assign({}, state.vz, {calc: '', ref: [], target: '', topN: 0, sort: ''}), keyset: [], id: t.id, title: t.title}); }
function linkedUI(ctx){
  const el = VIEW.host.querySelector('.fl-ltiles'), F = state.dashFocus;
  el.innerHTML = LINKED.map(t => { let b; try { b = tileBody(linkedSpec(t)); } catch (e) { b = {body: `<div class="small">${esc(e.message)}</div>`}; }
    const chip = !F ? '' : F.src === t.id ? `<span class="dsl-badge src">Selecting ${esc(KEY_ATTRS[F.attr] || F.attr)}: highlights, doesn’t filter itself</span>` : `<span class="dsl-badge cf">Cross-filtered: ${esc(KEY_ATTRS[F.attr] || F.attr)} = ${esc((F.values || [F.value]).map(v => lab(F.attr, v)).join(' or '))}</span>`;
    return `<div class="tile fl-ltile${F && F.src === t.id ? ' dsl-src' : ''}" data-flk="${t.id}"><h5>${esc(t.title)}</h5>${chip}${b.body}</div>`; }).join('');
  el.querySelectorAll('.fl-ltile').forEach(tile => { if (!F || F.src !== tile.dataset.flk) return; const vals = F.values || [F.value];
    tile.querySelectorAll('[data-cfd]').forEach(x => { if (x.dataset.cfd !== F.attr) return; const s = vals.includes(x.dataset.cfv); x.classList.toggle('dsl-sel', s); x.classList.toggle('dsl-dim', !s); }); });
}
function receiptUI(ctx){
  const el = VIEW.host.querySelector('.fl-receipt > div'), V = ctx.V, d = V.dropped;
  const base = [`Reads <b>${fmtN.format(ctx.nRows)}</b> of ${fmtN.format(ctx.nAll)} settled claim chains at ${esc(state.cutoff)}${ctx.nRows < ctx.nAll ? ' (after the dashboard’s slicers and cross-filter)' : ''}.`,
    `${d.void ? `${plural(d.void, 'void claim')} left out: voided claims are not utilization (R-UTIL-VOID). ` : ''}${d.hidden ? `${plural(d.hidden, 'claim')} at hidden nodes left out. ` : ''}${d.unmatched ? `${plural(d.unmatched, 'claim')} with no member key left out. ` : ''}${d.unmapped ? `${plural(d.unmapped, 'claim')} whose value is on no node left out. ` : ''}`,
    `<b>${fmtN.format(V.claims)}</b> claims → <b>${fmtN.format(Object.keys(V.byMember).length)}</b> members → <b>${fmtN.format(V.nVisits)}</b> visits → <b>${fmtN.format(V.nMoves)}</b> moves. A visit is a run of a member’s consecutive claims (by service date) at one node; a move is the step to their next visit at a different node. Same-day claims at two nodes count as a move: merge the nodes to fold them.`,
    FL.movers ? `Only members who moved: ${plural(V.stayers, 'member')} with a single visit are left out.` : '',
    `Weight <b>${esc(W8[ctx.kind].name)}</b>: ${ctx.kind === 'members' ? 'distinct members at a node or on a move. A member who makes the same move twice counts once on it, so band widths need not add up to a node' : ctx.kind === 'visits' ? 'visits at a node, moves on a link' : 'settled paid of the claims in the visits at a node; a band carries the paid of the visit it reaches'}.`,
    `Nodes are rows (⇩ CSV): each source value belongs to one node. A pick is one key-set term (care_node, care_path or flow_member) resolved through these rows, so the dashboard and the linked charts read the same members.`];
  el.innerHTML = '<ul>' + base.filter(Boolean).map(x => `<li>${x}</li>`).join('') + '</ul>';
}

// ------------------------------------------------------------------ picks
// A flow pick is a member set (members who visited the node, made the move, or one member), with words for the chips
function memberFocus(attr, values, src){ return {kind: 'members', attr, value: values[0], values, src, label: `${KEY_ATTRS[attr]}: ${values.map(v => lab(attr, v)).join(' or ')}`}; }
FL.pick = function(attr, value, add){
  const F = state.dashFocus, cur = F && F.src === 'flows' && F.attr === attr ? (F.values || [F.value]) : [];
  let next = add ? (cur.includes(value) ? cur.filter(v => v !== value) : [...cur, value]) : (cur.length === 1 && cur[0] === value ? [] : [value]);
  state.dashFocus = next.length ? memberFocus(attr, next, 'flows') : null;
  draw(false);
  say(next.length ? `Cross-filter: ${KEY_ATTRS[attr]} = ${next.map(v => lab(attr, v)).join(' or ')}. The linked charts and the dashboard keep only those members. Escape clears.` : 'Cross-filter cleared.');
};
function pickLinked(src, attr, value, add){
  // a bar in a linked chart is a picked mark, row-level like the dashboard's: the flow keeps only those rows' claims
  const F = state.dashFocus, cur = F && F.src === src && F.picks ? F.picks.map(p => p[attr]).filter(v => v != null) : [];
  const next = add ? (cur.includes(value) ? cur.filter(v => v !== value) : [...cur, value]) : (cur.length === 1 && cur[0] === value ? [] : [value]);
  state.dashFocus = next.length ? {picks: next.map(v => ({[attr]: String(v)})), src, attr, value: next[0], values: next} : null;
  draw(true); say(next.length ? `Cross-filter: ${KEY_ATTRS[attr] || (FB[attr] || {}).name || attr} = ${next.map(v => lab(attr, v)).join(' or ')}. The flow keeps only those claims.` : 'Cross-filter cleared.');
}
FL.clear = () => { if (!state.dashFocus) return false; state.dashFocus = null; draw(true); say('Cross-filter cleared.'); return true; };

// ------------------------------------------------------------------ events
function svgPoint(e){ const r = VIEW.svg.getBoundingClientRect(); return {x: (e.clientX - r.left) * VIEW.W / r.width, y: (e.clientY - r.top) * VIEW.H / r.height}; }
const draggable = () => ['map', 'bubbles', 'network', 'dots', 'sankey'].includes(VIEW.ctx.m);
const mergeable = () => ['map', 'bubbles', 'network', 'dots'].includes(VIEW.ctx.m);
function nodeAt(p, skip){ return (VIEW.L.nodes || []).find(g => g.id !== skip && Math.hypot(g.x - p.x, g.y - p.y) < Math.max(18, g.w / 2 + 6)); }
function wire(host){
  const tip = host.querySelector('.fl-tip');
  VIEW.svg.addEventListener('pointerdown', e => {
    const t = e.target.closest('rect[data-node]'); if (!t || e.button !== 0) return;
    const id = t.dataset.node, n = nodeRow(VIEW.ctx.attr, id); if (!n) return;
    VIEW.drag = {id, x0: e.clientX, y0: e.clientY, moved: false, start: {x: n.x, y: n.y}, add: e.ctrlKey || e.metaKey, cfv: t.dataset.cfv};
    try { VIEW.svg.setPointerCapture(e.pointerId); } catch (err) {}
  });
  VIEW.svg.addEventListener('pointermove', e => {
    const D = VIEW.drag;
    if (!D){ const t = e.target.closest('[data-cfd]'); stripHover(t && t.dataset.cfd === 'flow_member' ? t.dataset.cfv : null); if (t){ const r = host.getBoundingClientRect(); tip.textContent = (t.querySelector('title') || {}).textContent || ''; tip.style.left = Math.min(r.width - 300, e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 14) + 'px'; tip.classList.add('on'); } else tip.classList.remove('on'); return; }
    if (!D.moved && Math.hypot(e.clientX - D.x0, e.clientY - D.y0) < 5) return;
    if (!draggable()) return;
    D.moved = true; tip.classList.remove('on');
    const p = svgPoint(e), n = nodeRow(VIEW.ctx.attr, D.id);
    n.x = Math.min(.99, Math.max(.01, (p.x - PAD.l) / (VIEW.W - PAD.l - PAD.r))); n.y = Math.min(.99, Math.max(.01, (p.y - PAD.t) / (VIEW.H - PAD.t - PAD.b)));
    if (VIEW.ctx.m === 'sankey'){ const L = layout(VIEW.ctx, VIEW.W, VIEW.H); VIEW.L = L; VIEW.stage.show(L, VIEW.ctx, false); }
    else { const L = layout(VIEW.ctx, VIEW.W, VIEW.H); VIEW.L = L; VIEW.stage.show(L, VIEW.ctx, false); if (VIEW.ctx.m === 'dots'){ VIEW.dL = L; timeUI(VIEW.ctx); } }
    const over = mergeable() && nodeAt(p, D.id); VIEW.svg.querySelectorAll('.fl-merge').forEach(x => x.classList.remove('fl-merge'));
    if (over){ const el = VIEW.stage.els.get(over.key); el && el.classList.add('fl-merge'); }
    D.over = over ? over.id : null;
  });
  const end = e => {
    const D = VIEW.drag; if (!D) return; VIEW.drag = null; VIEW.svg.querySelectorAll('.fl-merge').forEach(x => x.classList.remove('fl-merge'));
    if (!D.moved){ FL.pick('care_node', D.cfv, D.add); return; }
    const attr = VIEW.ctx.attr, n = nodeRow(attr, D.id), now = {x: n.x, y: n.y};
    n.x = D.start.x; n.y = D.start.y;   // put it back so the edit is one undo step
    if (D.over){ const into = nodeRow(attr, D.over); editNodes(attr, C.merge(FL.nodes[attr], D.id, D.over), `Merged ${n.label} into ${into.label}. Undo node edit splits them again.`); return; }
    editNodes(attr, FL.nodes[attr].map(x => x.id === D.id ? Object.assign({}, x, now) : x), `Moved ${n.label}.`);
  };
  VIEW.svg.addEventListener('pointerup', end); VIEW.svg.addEventListener('pointercancel', () => { const D = VIEW.drag; VIEW.drag = null; if (D && D.moved){ const n = nodeRow(VIEW.ctx.attr, D.id); if (n){ n.x = D.start.x; n.y = D.start.y; } } draw(false); });
  VIEW.svg.addEventListener('pointerleave', () => tip.classList.remove('on'));
  const strip = host.querySelector('.fl-strip');
  strip.addEventListener('click', e => { const r = e.target.closest('[data-cfd]'); if (r) FL.pick(r.dataset.cfd, r.dataset.cfv, e.ctrlKey || e.metaKey); });
  strip.addEventListener('pointermove', e => { const r = e.target.closest('.fl-srow'), m = r && r.dataset.cfv;
    if (VIEW.hoverM !== m){ if (VIEW.hoverM && VIEW.dots && VIEW.dots.get(VIEW.hoverM)) VIEW.dots.get(VIEW.hoverM).e.classList.remove('fl-hover'); VIEW.hoverM = m; if (m && VIEW.dots && VIEW.dots.get(m)) VIEW.dots.get(m).e.classList.add('fl-hover'); }
    if (r){ const b = host.getBoundingClientRect(); tip.textContent = r.querySelector('title').textContent; tip.style.left = Math.min(b.width - 300, e.clientX - b.left + 14) + 'px'; tip.style.top = (e.clientY - b.top + 14) + 'px'; tip.classList.add('on'); } else tip.classList.remove('on'); });
  strip.addEventListener('pointerleave', () => { tip.classList.remove('on'); if (VIEW.hoverM && VIEW.dots && VIEW.dots.get(VIEW.hoverM)) VIEW.dots.get(VIEW.hoverM).e.classList.remove('fl-hover'); VIEW.hoverM = null; });
  VIEW.svg.addEventListener('click', e => { const t = e.target.closest('[data-cfd]'); if (!t || t.matches('rect[data-node]')) return; FL.pick(t.dataset.cfd, t.dataset.cfv, e.ctrlKey || e.metaKey); });
  VIEW.svg.addEventListener('dblclick', e => { const t = e.target.closest('rect[data-node]'); if (!t) return; const i = host.querySelector(`li[data-row="${CSS.escape(t.dataset.node)}"] .fl-name`); i && (i.focus(), i.select()); });
  VIEW.svg.addEventListener('keydown', e => {
    const t = e.target.closest('[data-cfd]'); if (!t) return;
    if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); FL.pick(t.dataset.cfd, t.dataset.cfv, e.ctrlKey || e.metaKey); const again = VIEW.svg.querySelector(`[data-key="${CSS.escape(t.dataset.key || '')}"]`); again && again.focus(); return; }
    if (t.dataset.node && /^Arrow/.test(e.key) && draggable()){ e.preventDefault(); const attr = VIEW.ctx.attr, s = e.shiftKey ? .08 : .02, dx = e.key === 'ArrowLeft' ? -s : e.key === 'ArrowRight' ? s : 0, dy = e.key === 'ArrowUp' ? -s : e.key === 'ArrowDown' ? s : 0, id = t.dataset.node;
      editNodes(attr, FL.nodes[attr].map(x => x.id === id ? Object.assign({}, x, {x: Math.min(.99, Math.max(.01, x.x + dx)), y: Math.min(.99, Math.max(.01, x.y + dy))}) : x), `Moved ${nodeRow(attr, id).label}.`);
      const again = VIEW.svg.querySelector(`rect[data-node="${CSS.escape(id)}"]`); again && again.focus(); return; }
    if (t.dataset.node && e.key === 'F2'){ e.preventDefault(); const i = host.querySelector(`li[data-row="${CSS.escape(t.dataset.node)}"] .fl-name`); i && (i.focus(), i.select()); }
  });
  host.addEventListener('click', e => {
    const md = e.target.closest('[data-flmode]'); if (md){ const r = C.recipe(md.dataset.flmode, FL.board), had = C.fields(FL.board).as; if (had && !r.as) FL.hyOff = PIECES['g_' + had].label; VIEW.board.set(r); say(`${C.MODE_NAME[md.dataset.flmode]}: ${SENT[md.dataset.flmode](VIEW.ctx)}`); return; }
    if (e.target.closest('[data-flclear]')){ FL.clear(); return; }
    if (e.target.closest('[data-flscroll]')){ host.querySelector('.fl-linked').scrollIntoView({block: 'start', behavior: reduced() ? 'auto' : 'smooth'}); return; }
    const mvr = e.target.closest('[data-flmovers]'); if (mvr){ FL.movers = mvr.dataset.flmovers === '1'; VIEW.jump = true; draw(true); say(FL.movers ? 'Showing only members who moved between nodes.' : 'Showing every member.'); return; }
    if (e.target.closest('[data-flpin]')){ FL.pin(); return; }
    if (e.target.closest('[data-flgo]')){ const id = VIEW.pinned; VIEW.pinned = null; switchTab('dash'); const i = state.dash.findIndex(t => t.id === id), el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); if (el){ el.scrollIntoView({block: 'center', behavior: reduced() ? 'auto' : 'smooth'}); el.classList.add('fl-flash'); setTimeout(() => el.classList.remove('fl-flash'), 1600); } return; }
    if (e.target.closest('.fl-play')){ const sp = VIEW.sp; if (!FL.playing && sp && FL.T >= sp.t1) FL.T = sp.t0; FL.playing = !FL.playing; timeButton(); kick(); return; }
    const attr = VIEW.ctx.attr;
    if (e.target.closest('[data-flundo]')){ FL.undoNodes(); return; }
    if (e.target.closest('[data-flreset]')){ editNodes(attr, C.preset(attr), 'Nodes reset to the starting set.'); return; }
    if (e.target.closest('[data-flcsv]')){ download(`flow-nodes-${attr}.csv`, C.toCSV(FL.nodes[attr], attr), 'text/csv'); return; }
    const sp = e.target.closest('[data-flsplit]'); if (sp){ const n = nodeRow(attr, sp.dataset.flsplit); editNodes(attr, C.split(FL.nodes[attr], sp.dataset.flsplit, attr), `Split ${n.label} into ${n.values.length} nodes.`); return; }
    const mv = e.target.closest('[data-flmove]'); if (mv){ const v = mv.dataset.flv, to = mv.dataset.flmove; const tl = to === '*own*' ? 'its own node' : nodeRow(attr, to).label; editNodes(attr, C.moveValue(FL.nodes[attr], v, to), `Moved ${v} to ${tl}.`); return; }
    const vb = e.target.closest('[data-flval]'), menu = host.querySelector('.fl-menu');
    if (vb){ const v = vb.dataset.flval, cur = FL.nodes[attr].find(n => n.values.includes(v));
      menu.innerHTML = `<b>Move ${esc(v)} to</b>${FL.nodes[attr].filter(n => n !== cur).map(n => `<button type="button" data-flmove="${esc(n.id)}" data-flv="${esc(v)}"><span class="sw" style="background:${n.color}"></span>${esc(n.label)}</button>`).join('')}${cur.values.length > 1 ? `<button type="button" data-flmove="*own*" data-flv="${esc(v)}">↳ its own node</button>` : ''}`;
      const r = vb.getBoundingClientRect(), hr = host.querySelector('.fl-rows').getBoundingClientRect(); menu.style.top = (r.bottom - hr.top + 4) + 'px'; menu.hidden = false; const f = menu.querySelector('button'); f && f.focus(); return; }
    if (!e.target.closest('.fl-menu')) menu && (menu.hidden = true);
    const lt = e.target.closest('.fl-ltile [data-cfd]'); if (lt){ pickLinked(lt.closest('.fl-ltile').dataset.flk, lt.dataset.cfd, lt.dataset.cfv, e.ctrlKey || e.metaKey); }
  });
  host.addEventListener('change', e => {
    const attr = VIEW.ctx.attr;
    if (e.target.matches('.fl-name')){ const id = e.target.closest('li').dataset.row, v = e.target.value.trim() || nodeRow(attr, id).label; editNodes(attr, FL.nodes[attr].map(n => n.id === id ? Object.assign({}, n, {label: v}) : n), `Renamed to ${v}.`); }
    if (e.target.matches('[data-flhide]')){ const id = e.target.dataset.flhide; editNodes(attr, FL.nodes[attr].map(n => n.id === id ? Object.assign({}, n, {hidden: !e.target.checked}) : n), `${nodeRow(attr, id).label} ${e.target.checked ? 'shown' : 'hidden; its claims are left out'}.`); }
    if (e.target.matches('.fl-speed')) FL.speed = +e.target.value;
  });
  host.addEventListener('input', e => { if (e.target.matches('.fl-scrub')){ FL.T = VIEW.sp.t0 + (+e.target.value) * C.DAY; FL.playing = false; timeButton(); timeSync(); kick(); } });
  host.addEventListener('keydown', e => { if (e.key === 'Escape'){ const m = host.querySelector('.fl-menu'); if (m && !m.hidden){ m.hidden = true; return; } if (FL.clear()) e.stopPropagation(); } });
  document.addEventListener('keydown', e => { if (e.key !== 'Escape' || state.tab !== 'flows' || host.contains(e.target)) return; if (document.querySelector('.snappop')) return; FL.clear(); });
  window.addEventListener('resize', () => { if (state.tab === 'flows') { clearTimeout(VIEW.rt); VIEW.rt = setTimeout(() => draw(false), 120); } });
}

// ------------------------------------------------------------------ a flow pinned to the dashboard: one more tile, cross-filtering both ways
FL.pin = function(){
  const F = C.fields(FL.board), kind = F.weight || 'members', m = C.mode(FL.board); if (m === 'empty'){ toast('Snap in nodes first.'); return null; }
  const spec = Object.assign(specOf(), {special: 'flow', flow: Object.assign(JSON.parse(JSON.stringify(FL.board)), {movers: !!FL.movers}), rows: [F.attr], vals: [W8[kind].meas], filters: [], viz: 'flow', keyset: [], id: Date.now() + Math.random(),
    title: `${C.MODE_NAME[m]}: ${ATTR_NAME[F.attr].toLowerCase()} moves${F.weight ? ' by ' + W8[kind].name.toLowerCase() : ''}`});
  spec.fresh = true; state.dash.push(spec); $('#dashn').textContent = state.dash.length; toast('Pinned: ' + spec.title); VIEW.pinned = spec.id; if (VIEW.host) noteUI(VIEW.ctx); say(`Pinned “${spec.title}” to the dashboard. Picks there cross-filter it, and its nodes cross-filter the other tiles.`);
  return spec;
};
const baseTile = tileBody;
tileBody = function(spec){
  if (spec.special !== 'flow') return baseTile.apply(this, arguments);
  const ctx = compute(spec.flow, spec.id, {cutoff: spec.cutoff, movers: !!spec.flow.movers, T: null}), m = ctx.m;
  const empty = !Object.keys(ctx.V.byMember).length;
  const body = empty ? `<div class="dsl-none"><b>No eligible result.</b> No members’ claims match the dashboard’s filters. Nothing is drawn, because this is not a zero.</div>` : `<div class="fl-tilebox">${staticSVG(ctx, 640, 300)}</div>`;
  const nt = DViz.native('feature', 'flow_' + m, 'tableau'), np = DViz.native('feature', 'flow_' + m, 'powerbi'), w = s => s === 'native' ? 'native' : s === 'extension' ? 'extension' : 'drawn';
  const receipt = `<div class="receipt"><b>${esc(spec.title)}</b><dl><dt>Drawn as</dt><dd>${esc(C.MODE_NAME[m])} (${esc(SENT[m](ctx))})</dd><dt>Reads</dt><dd>${fmtN.format(ctx.nRows)} of ${fmtN.format(ctx.nAll)} settled claim chains at ${esc(spec.cutoff)}: ${fmtN.format(Object.keys(ctx.V.byMember).length)} members, ${fmtN.format(ctx.V.nVisits)} visits, ${fmtN.format(ctx.V.nMoves)} moves</dd><dt>Nodes</dt><dd>${esc(ctx.nodes.filter(n => !n.hidden).map(n => `${n.label} (${n.values.join(', ')})`).join('; '))}</dd><dt>Tableau · Power BI</dt><dd>${esc(nt.note)} · ${esc(np.note)}</dd></dl></div>`;
  return {body, res: null, meta: `${spec.cutoff} · ${C.MODE_NAME[m]} · ${plural(Object.keys(ctx.V.byMember).length, 'member')}`, surface: 'drawn by DERPYBase', receipt, tgt: {pbi: w(np.level), tab: w(nt.level)}};
};
// A node, band or dot in a pinned flow is a member set with the tile as its source (DASH.focusMembers).
document.addEventListener('click', e => {
  const el = e.target.closest && e.target.closest('#tiles .fl-tilebox [data-cfd]'); if (!el || !/^(care_node|care_path|flow_member)$/.test(el.dataset.cfd)) return;
  const tile = el.closest('.tile'), t = state.dash[+tile.dataset.ti]; if (!t) return;
  e.stopPropagation(); e.preventDefault();
  const F = state.dashFocus, attr = el.dataset.cfd, v = el.dataset.cfv, add = e.ctrlKey || e.metaKey;
  const cur = F && F.kind === 'members' && F.src === t.id && F.attr === attr ? F.values : [];
  const next = add ? (cur.includes(v) ? cur.filter(x => x !== v) : [...cur, v]) : (cur.length === 1 && cur[0] === v ? [] : [v]);
  const f = memberFocus(attr, next, t.id); DASH.focusMembers(attr, next, {label: f.label, src: t.id});
}, true);
// Edit on a pinned flow opens it in the Flows tab (the dashboard's own Edit would open Build).
document.addEventListener('click', e => {
  const ed = e.target.closest && e.target.closest('#tiles [data-tedit]'); if (!ed) return;
  const t = state.dash[+ed.dataset.tedit]; if (!t || t.special !== 'flow') return;
  e.stopPropagation(); e.preventDefault(); FL.board = JSON.parse(JSON.stringify(t.flow)); if (VIEW.board) VIEW.board.adopt(FL.board); switchTab('flows');
}, true);

// ------------------------------------------------------------------ the tab in the page
const baseAll = renderAll;
renderAll = function(){ const r = baseAll.apply(this, arguments); if (state.tab === 'flows') draw(false); else stopDots(); return r; };
const baseSwitch = switchTab;
switchTab = function(t){ const r = baseSwitch.apply(this, arguments); document.body.classList.toggle('wide', ['bar', 'trip', 'flow', 'flows'].includes(t)); if (t === 'flows' && VIEW.board) VIEW.board.adopt(FL.board); if (t === 'flows') draw(false); return r; };
if (/^#flows$/.test(location.hash)) switchTab('flows');
})();
