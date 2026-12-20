// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowView: the Flows drawing on its own. Rows and node rows in, a picture out: map, bubbles, network, Sankey (returns
// into "back to" copies), alluvial, dots at a date, and the two hybrids (nodes as charts of paid by payer, a journey
// strip under the dots). It reads FlowCore and nothing of Studio's: formats, payer colours, the focus and what a pick
// means come in through an environment (ctx.E), so the Flows tab and a Tableau or Power BI plugin draw the same picture.
// No innerHTML: FlowView.draw mounts its markup through DOMParser (Power BI's certification lint rejects innerHTML).
'use strict';
(function(root){
const C = root.FlowCore;
const NF = new Intl.NumberFormat('en-US');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const plural = (n, w) => `${NF.format(n)} ${w}${n === 1 ? '' : 's'}`;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ORD = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th'];
const ATTR_NAME = {bill_kind: 'Care setting', specialty: 'Specialty group'};
const W8 = {members: {name: 'Members', unit: 'members', meas: 'claim_events'}, visits: {name: 'Visits', unit: 'visits', meas: 'claim_events'}, paid: {name: 'Paid', unit: 'paid', meas: 'paid'}};
function parsePick(v){ const [attr, rest = ''] = String(v).split('|'), [ab, k] = rest.split('@'), [a, b] = ab.split('>'); return {attr, a, b: b || null, k: k == null ? null : +k}; }
// The environment: what a host supplies. Defaults draw a plain picture with no focus.
const DEFAULT = {
  money: c => '$' + NF.format(Math.round(c / 100)),
  payers: ['BB', 'HW', 'EC'],
  payerColor: p => ({BB: '#0072B2', HW: '#009E73', EC: '#D08C00'}[p] || '#777'),
  payerName: p => p,
  focus: () => null,                 // a member-set focus {attr, values} the picture highlights (lit / dim)
  memberSet: (attr, v, ctx) => memberSetOf(ctx, attr, v),
};
let E = DEFAULT;
const fmtW = (kind, v) => kind === 'paid' ? E.money(v) : NF.format(v) + ' ' + W8[kind].unit.replace(/s$/, v === 1 ? '' : 's');
// what a pick means, from the flow's own visits (a host without Studio's key sets uses this)
function memberSetOf(ctx, attr, v){
  const V = ctx.Vall || ctx.V;
  if (attr === 'flow_member') return new Set(V.byMember[v] ? [v] : []);
  const P = parsePick(v);
  if (attr === 'care_node') return P.k == null ? C.membersAt(V, P.a) : C.membersAtStep(V, P.a, P.k);
  return P.k == null ? C.membersOn(V, P.a, P.b) : C.membersOnStep(V, P.a, P.b, P.k);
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
        lab(p.x, p.y + ch / 2 + 14, n.label, g ? (m === 'bubbles' ? fmtW(kind, w) : E.money(g.paid) + ' paid') : '', 'middle');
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
      const short = v => kind === 'paid' ? E.money(v) : NF.format(v);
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
  if (ctx.B && step == null) return nodeTitle0(ctx, id, step) + (ctx.B[id] ? ' · paid by payer: ' + E.payers.filter(p => ctx.B[id][p]).map(p => `${E.payerName(p)} ${E.money(ctx.B[id][p].paid)} (${plural(ctx.B[id][p].members, 'member')})`).join(', ') : '');
  return nodeTitle0(ctx, id, step);
}
function nodeTitle0(ctx, id, step){
  const n = ctx.nodes.find(q => q.id === id), g = ctx.G.nodes[id];
  if (step != null && ctx.S){ const c = ctx.S.cols[step][id]; return `${n.label}, ${['1st','2nd','3rd','4th','5th'][step]} visit: ${fmtW(ctx.kind, c.w)}${ctx.kind !== 'members' ? ` (${plural(c.members, 'member')})` : ''}`; }
  return g ? `${n.label}: ${plural(g.members, 'member')}, ${plural(g.visits, 'visit')}, ${E.money(g.paid)} paid. Source values: ${n.values.join(', ')}` : `${n.label}: no visits${n.values.length ? '' : ' (no source values)'}. Source values: ${n.values.join(', ') || 'none'}`;
}
function linkTitle(ctx, g){
  const a = ctx.nodes.find(q => q.id === g.a), b = ctx.nodes.find(q => q.id === g.b), d = g.data;
  if (g.k != null) return `${a.label} then ${b.label} (${['','2nd','3rd','4th','5th'][g.k]} visit): ${fmtW(ctx.kind, d.w)}`;
  return `${a.label} then ${b.label}: ${plural(d.members, 'member')}, ${plural(d.moves, 'move')}, ${E.money(d.paid)} paid at the visit it reaches${g.back ? ' (goes back to an earlier column)' : ''}`;
}
const pickOf = (ctx, g) => g.p ? {attr: 'care_path', value: `${ctx.attr}|${g.a}>${g.b}${g.k != null ? '@' + g.k : ''}`} : {attr: 'care_node', value: `${ctx.attr}|${g.id}${g.step != null ? '@' + g.step : ''}`};
// Highlight for the view that made the pick: lit or dim, never filtered.
function litOf(ctx, g){
  const F = E.focus(); if (!F || !ctx.src) return null;
  const vals = (F.values || [F.value]);
  if (F.attr === 'flow_member'){ const vs = vals.flatMap(v => (ctx.V.byMember[v] || [])); return g.p ? vs.some((v, i) => i && !v.cut && vs[i - 1].node === g.a && v.node === g.b && (g.k == null || v.i === g.k)) : vs.some(v => v.node === g.id && (g.step == null || v.i === g.step)); }
  const P = vals.map(parsePick).filter(q => q.attr === ctx.attr), sameStep = (k, q) => q.k == null || k == null || k === q.k;
  if (F.attr === 'care_node') return g.p ? P.some(q => (g.a === q.a && sameStep(g.k - 1, q)) || (g.b === q.a && sameStep(g.k, q))) : P.some(q => g.id === q.a && sameStep(g.step, q));
  if (F.attr === 'care_path') return g.p ? P.some(q => g.a === q.a && g.b === q.b && sameStep(g.k, q)) : P.some(q => (g.id === q.a && sameStep(g.step == null ? null : g.step + 1, q)) || (g.id === q.b && sameStep(g.step, q)));
  return null;
}
// ------------------------------------------------------------------ hybrids: a chart inside each node, and a journey strip under the dots
// paid (cents) in a few characters, for a value printed inside a card: $205k, $2.7k, $1.2M
const fmtK = c => { const d = c / 100; return d >= 1e6 ? '$' + (d / 1e6).toFixed(1) + 'M' : d >= 1e4 ? '$' + Math.round(d / 1e3) + 'k' : d >= 1e3 ? '$' + (d / 1e3).toFixed(1) + 'k' : '$' + Math.round(d); };
const glyphMax = ctx => Math.max(1, ...Object.values(ctx.B || {}).flatMap(n => Object.values(n).map(c => c.paid)));
// Bars share one scale across every node, so a tall bar in one card means more paid than a short one in another.
function glyphsSVG(ctx, L){
  if (ctx.hy !== 'payer' || !ctx.B) return '';
  const max = glyphMax(ctx);
  return L.nodes.filter(g => g.card).map(g => {
    const b = ctx.B[g.id] || {}, padX = 9, padT = 17, padB = 15, iw = g.w - 2 * padX, ih = g.h - padT - padB, bw = iw / E.payers.length, s = litOf(ctx, g);
    const x0 = g.x - g.w / 2 + padX, base = g.y + g.h / 2 - padB, top = E.payers.reduce((a, p) => b[p] && (!a || b[p].paid > b[a].paid) ? p : a, null);
    const bars = E.payers.map((p, i) => { const c = b[p], h = c && c.paid > 0 ? Math.max(3, ih * c.paid / max) : 0, x = x0 + i * bw + bw * .14;
      return `<rect class="fl-gbar" x="${x.toFixed(1)}" y="${(base - h).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${h.toFixed(1)}" fill="${E.payerColor(p)}" data-payer="${p}" data-paid-cents="${c ? c.paid : 0}"/>` +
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
  const F = E.focus(), lit = F && ctx.src ? litMembers(ctx, F) : null;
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
  else if (/^care_/.test(F.attr)) vals.forEach(v => E.memberSet(F.attr, v, ctx).forEach(k => out.add(k)));
  else return null;
  return out;
}

// ------------------------------------------------------------------ the static picture (a flow pinned to the dashboard, the GIF's first frame, tests)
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
// Dots at rest: every member where they were last seen at the end of the window (or at ctx.T when time is on).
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
  const lit = ctx.src && E.focus() && E.focus().attr === 'flow_member' ? new Set(E.focus().values || [E.focus().value]) : null;
  const dots = D.dots.map(d => `<circle data-dv="1" class="fl-dot${lit ? (lit.has(d.m) ? ' fl-lit' : ' fl-dim') : ''}" cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="2.7" fill="${E.payerColor(ctx.V.payerOf[d.m]) || '#666'}" data-cfd="flow_member" data-cfv="${esc(d.m)}"><title>${esc(memberTitle(ctx, d.m))}</title></circle>`).join('');
  return wrapSVG(W, H, L, ctx, `<g class="fl-dots">${dots}</g>`).replace('class="fl-svg', 'class="fl-svg fl-nodes-soft');
}
function memberTitle(ctx, m){
  const vs = ctx.V.byMember[m] || [], nm = id => (ctx.nodes.find(n => n.id === id) || {label: id}).label;
  return `Member ${m} (${E.payerName(ctx.V.payerOf[m]) || ''}): ${vs.map(v => `${nm(v.node)} ${v.start.slice(5).replace('-', '/')}`).join(' → ')}`;
}


// ------------------------------------------------------------------ the public face
// Every entry point draws under its ctx's environment (synchronous, so a host's formats never leak into another's).
const under = f => function(ctx, ...rest){ const save = E; E = Object.assign({}, DEFAULT, (ctx && ctx.E) || {}); try { return f.call(this, ctx, ...rest); } finally { E = save; } };
// One flow from rows: the grammar's pieces, ready to lay out. rows are claim grain {member_key, svc, <attr>, paid, payer, status}.
function compute(rows, nodeRows, board, o){
  o = o || {};
  // A journeys board (clock, colour, size: the host's dots on each member's own path) draws here as its still frame: the
  // dots at date T, coloured by payer. The moving, coloured-and-sized journeys are the Studio tab's (journeys/dotflow.js).
  const F0 = C.fields(board), jr = C.mode(board) === 'journeys', F = jr ? Object.assign({}, F0, {member: true, date: true}) : F0, m = jr ? 'dots' : C.mode(board);
  const attr = F.attr === 'triage' ? 'bill_kind' : F.attr || 'bill_kind', kind = F.weight || 'members';
  const V = C.visits(rows, nodeRows, attr), Vall = V;
  V.stayers = Object.values(V.byMember).filter(vs => vs.length < 2).length;
  if (o.movers){ for (const [mm, vs] of Object.entries(V.byMember)) if (vs.length < 2){ delete V.byMember[mm]; V.nVisits--; V.claims -= vs[0].claims; } }
  const ctx = {F, m, attr, nodes: nodeRows, kind, V, Vall, T: o.T == null ? null : o.T, src: !!o.src, E: o.E || {}, P: {src: !!o.src}};
  ctx.G = C.graph(V, kind);
  if (m === 'alluvial') ctx.S = C.steps(V, kind, o.K || 5);
  ctx.hy = C.hybrid(board);
  if (ctx.hy === 'payer') ctx.B = C.breakdown(V);
  return ctx;
}
// A DOMParser mount: SVG markup under an svg-namespaced wrapper, HTML under a body; nodes imported, never innerHTML.
function mount(el, markup){
  while (el.firstChild) el.removeChild(el.firstChild);
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>${markup}</body></html>`, 'text/html');
  [...doc.body.childNodes].forEach(n => el.appendChild(el.ownerDocument.importNode(n, true)));
}
// draw(el, rows, nodeRows, board, {width, height, T, movers, pick, onPick, payers, money, focus})
//   payers: {code: {name, color}}; money: cents -> text; focus: {attr, values} to highlight; onPick({attr, value, members})
function draw(el, rows, nodeRows, board, o){
  o = o || {};
  const W = o.width || el.clientWidth || 900, H = o.height || Math.round(W * .56);
  const pay = o.payers || null, env = {};
  if (pay){ env.payers = Object.keys(pay); env.payerColor = p => (pay[p] || {}).color || '#777'; env.payerName = p => (pay[p] || {}).name || p; }
  if (o.money) env.money = o.money;
  if (o.focus) env.focus = () => o.focus;
  const ctx = compute(rows, nodeRows, board, {T: o.T, movers: o.movers, K: o.K, src: !!o.focus, E: env});
  mount(el, `<div class="fl-view">${under(staticSVG)(ctx, W, H)}</div>`);
  if (typeof window !== 'undefined' && window.DERPY_MARKS) window.DERPY_MARKS.draw(el.querySelector('.fl-svg'), o.look);
  if (o.onPick && !el.__flPick){ el.__flPick = true; el.addEventListener('click', e => { const t = e.target.closest && e.target.closest('[data-cfd]'); if (!t || !el.__flCtx) return;
    const attr = t.dataset.cfd, value = t.dataset.cfv; el.__flOnPick({attr, value, members: [...memberSetOf(el.__flCtx, attr, value)].sort(), additive: e.ctrlKey || e.metaKey}); }); }
  el.__flCtx = ctx; el.__flOnPick = o.onPick;
  return {mode: C.mode(board), hybrid: ctx.hy, members: Object.keys(ctx.V.byMember).length, visits: ctx.V.nVisits, moves: ctx.V.nMoves, span: C.span(ctx.V)};
}
function staticSVG(ctx, W, H){
  const L = layout(ctx, W, H);
  if (ctx.m === 'dots') return dotsStatic(ctx, L, W, H) + (ctx.hy === 'strip' ? `<div class="fl-strip fl-tstrip"><div class="fl-sscroll">${stripSVG(ctx, W, ctx.T)}</div></div>` : '');
  const key = ctx.hy === 'payer' ? `<div class="fl-legend fl-tkey"><span class="small">Bars = paid by payer, one scale (tallest ${esc(E.money(glyphMax(ctx)))}):</span>${E.payers.map(p => `<span><i style="background:${E.payerColor(p)}"></i>${esc(E.payerName(p))}</span>`).join('')}</div>` : '';
  return wrapSVG(W, H, L, ctx, `<g class="fl-glyphs">${glyphsSVG(ctx, L)}</g>`) + key;
}
root.FlowView = {
  draw, compute, mount, parsePick, PAD, posOf, bentLink, bandPath, bez, seats, occR, pickOf, esc, plural, MON, ORD, ATTR_NAME, W8, fmtK, DEFAULT,
  layout: under(layout), staticSVG: under(staticSVG), glyphsSVG: under(glyphsSVG), stripSVG: under(stripSVG), dotsAt: under(dotsAt), labelsSVG,
  nodeTitle: under(nodeTitle), linkTitle: under(linkTitle), memberTitle: under(memberTitle), litOf: under(litOf), litMembers: under(litMembers), glyphMax,
  fmtW: (ctx, kind, v) => under(() => fmtW(kind, v))(ctx),
};
})(typeof window !== 'undefined' ? window : globalThis);
