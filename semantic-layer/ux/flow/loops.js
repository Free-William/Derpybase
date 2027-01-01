// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowLoops: an energy-flow Sankey that can loop. A process runs left to right along one line (wood, drying,
// gasification, methanation, CO2 removal, gas); every step can lose heat as a side stream that rises off the line, and
// a hub (the steam network) collects recovered heat and sends heat and electricity back to earlier steps. A flow that
// goes back is drawn as a loop under the line, so the hub is one node. With loops off, a plain Sankey cannot go back,
// so the hub is split in two: one copy collecting on the right, one copy supplying on the left (the same trick the care
// flows use for returns), and the board says so.
//
// Bands are colored by what they carry (wood, gas, heat, electricity), are as wide as the energy they carry on one
// scale, and every step's energy in equals its energy out within the published rounding: balance(M) says by how much.
// Rows are {from, to, mj, carrier}; nothing here knows about wood except the node table it is handed.
// The pure part (model, balance, layout) runs in node; the drawing makes markup strings and mounts them with DOMParser
// (no innerHTML), like FlowLayers and FlowView, so the BI plugins can take it.
(function(root){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const fm = v => (Math.round(v * 1000) % 10 ? v.toFixed(3) : v.toFixed(2)) + ' MJ', fv = v => fm(v).replace(' MJ', '');

// ------------------------------------------------------------------ the model
// loops: true keeps the hub as one node; false splits it into a collecting copy (right) and a supplying copy (left).
function model(data, o){
  o = o || {};
  const loops = o.loops !== false, nodes = [], links = [];
  const hubs = data.nodes.filter(n => n.kind === 'hub').map(n => n.id);
  for (const n of data.nodes){
    if (n.kind === 'hub' && !loops){
      nodes.push(Object.assign({}, n, {id: n.id + '@in', base: n.id, label: n.label + ' (collects)', kind: 'hubsink', col: 5, lane: 'hubsink'}));
      nodes.push(Object.assign({}, n, {id: n.id + '@out', base: n.id, label: n.label + ' (supplies)', kind: 'hubsrc', col: 0, lane: 'hubsrc'}));
    } else nodes.push(Object.assign({base: n.id}, n));
  }
  data.links.forEach((l, i) => {
    let a = l.from, b = l.to;
    if (!loops){ if (hubs.includes(a)) a += '@out'; if (hubs.includes(b)) b += '@in'; }
    links.push({key: l.from + '>' + l.to + ':' + l.carrier, i, a, b, from: l.from, to: l.to, w: l.mj, carrier: l.carrier});
  });
  const byId = {}; nodes.forEach(n => { byId[n.id] = n; n.ins = []; n.outs = []; });
  links.forEach(l => { byId[l.a].outs.push(l); byId[l.b].ins.push(l); });
  nodes.forEach(n => { n.in = n.ins.reduce((s, l) => s + l.w, 0); n.out = n.outs.reduce((s, l) => s + l.w, 0); n.w = Math.max(n.in, n.out); });
  const back = links.filter(l => byId[l.b].col <= byId[l.a].col && byId[l.b].kind !== 'loss');
  return {data, loops, nodes, links, byId, node: id => byId[id], back, carriers: data.carriers};
}
// Each step and hub: in, out and the gap (published figures are rounded, so a small gap is the rounding, not a leak).
function balance(M){
  return M.nodes.filter(n => n.kind === 'step' || n.kind === 'hub').map(n => ({id: n.id, label: n.label, in: n.in, out: n.out, gap: n.out - n.in}));
}
// What comes out of the line at the end, what is recovered, what is lost: the plant's story in one sentence.
function story(M){
  const src = M.nodes.filter(n => n.kind === 'source').reduce((s, n) => s + n.out, 0);
  const prod = M.nodes.filter(n => n.kind === 'product').reduce((s, n) => s + n.in, 0);
  const lost = M.nodes.filter(n => n.kind === 'loss').reduce((s, n) => s + n.in, 0);
  const exits = M.nodes.filter(n => n.kind === 'exit').reduce((s, n) => s + n.in, 0);
  const hubIn = M.links.filter(l => l.to === 'steam' || (M.byId[l.b].base === 'steam' && M.byId[l.b].kind !== 'hubsrc')).reduce((s, l) => s + l.w, 0);
  const backIn = M.data.links.filter(l => M.data.nodes.find(n => n.id === l.from).kind === 'hub' && M.data.nodes.find(n => n.id === l.to).kind === 'step').reduce((s, l) => s + l.mj, 0);
  return {src, prod, lost, exits, hubIn, backIn, eff: prod / src,
    text: `${Math.round(prod / src * 100)}% of the wood's energy leaves as gas. The steam network recovers ${fm(hubIn)} of heat and sends ${fm(backIn)} back into the steps; ${fm(lost)} is lost.`};
}

// ------------------------------------------------------------------ the layout
// Columns 0–5 across; the main line near the top; side losses rise to the top margin. With loops, the hub is a bar under
// the line: recovered heat drops into its top, and what it sends out leaves its bottom, runs along a lane of its own and
// rises into the step it feeds. The nearest target takes the shallowest lane and the outermost port, and a deeper lane
// rises farther out and enters higher, so no two lanes cross. Without loops, the hub's supplying copy starts on the
// left and its collecting copy ends on the right, with the same lanes.
function layout(M, W, H, o){
  o = o || {};
  const left = o.left || 200, right = o.right || 170, top = o.top || 78, bw = 14, hubT = 20;
  const X = c => left + c * (W - left - right) / 5;
  const mainMax = Math.max(...M.nodes.filter(n => n.lane === 'main').map(n => n.w));
  const k = o.k || (H * .27) / mainMax;
  const yMain = top + 18, mainBot = yMain + mainMax * k;
  const G = {}, at = (n, g) => G[n.id] = Object.assign({id: n.id, w: n.w, h: n.w * k}, g);
  const hubN = M.nodes.find(n => n.kind === 'hub');
  const yHub = mainBot + Math.max(96, H * .2), gap = 8;
  const hubLen = hubN ? Math.max(hubN.in * k + (hubN.ins.length - 1) * gap, hubN.out * k + (hubN.outs.length - 1) * gap) : 0;
  for (const n of M.nodes){
    if (n.kind === 'step') at(n, {x: X(n.col) - bw / 2, y: yMain, bar: true});
    else if (n.kind === 'hub') at(n, {x: X(n.col) - hubLen / 2, y: yHub, h: hubT, len: hubLen, bar: true, hub: true});
    else if (n.kind === 'source') at(n, {x: X(0) - 40, y: yMain});
    else if (n.kind === 'hubsrc') at(n, {x: X(0) - 40, y: mainBot + 70});
    else if (n.kind === 'product') at(n, {x: X(5), y: yMain});
    else if (n.kind === 'loss') at(n, {x: X(n.col), y: top - 26, h: 0});
    else at(n, {x: X(5), y: 0});   // exits and the collecting copy: placed on their lanes below
  }
  const route = {}, W8 = l => Math.max(3, l.w * k);
  const tx = l => { const t = M.byId[l.b]; return t.kind === 'step' ? G[t.id].x : 1e6; };
  // the lanes: links from the hub (or its supplying copy) to the steps and exits
  const laneLinks = M.links.filter(l => { const a = M.byId[l.a]; return a.kind === 'hub' || a.kind === 'hubsrc'; });
  const lane = {}, port = {};
  if (hubN && M.loops){
    const g = G[hubN.id], cx = g.x + g.len / 2, base = g.y + hubT + 18;
    const L1 = laneLinks.filter(l => tx(l) < cx).sort((a, b) => tx(b) - tx(a)), R1 = laneLinks.filter(l => tx(l) >= cx).sort((a, b) => tx(a) - tx(b) || b.w - a.w);
    let px = g.x;
    [...L1, ...R1.slice().reverse()].forEach(l => { port[l.key] = px + W8(l) / 2; px += l.w * k + gap; });
    [L1, R1].forEach(S => { let acc = 0; S.forEach(l => { lane[l.key] = base + acc + 14 + W8(l) / 2; acc += W8(l) + 16; }); });
  } else {
    const src = M.nodes.find(n => n.kind === 'hubsrc');
    if (src){ let y = G[src.id].y; laneLinks.slice().sort((a, b) => tx(a) - tx(b) || b.w - a.w).forEach(l => { lane[l.key] = y + W8(l) / 2; y += W8(l) + 14; }); G[src.id].h = y - G[src.id].y; }
  }
  // exits sit on their lanes; the collecting copy sits under everything
  M.nodes.filter(n => n.kind === 'exit').forEach(n => { const l = n.ins[0]; G[n.id].y = l && lane[l.key] != null ? lane[l.key] - W8(l) / 2 : mainBot + 30; });
  const sink = M.nodes.find(n => n.kind === 'hubsink');
  if (sink){ const low = Math.max(...Object.values(G).map(g => g.y + g.h)); G[sink.id].y = low + 30; }
  // ports on the steps: outs leave the right edge (losses, the line, then down); ins enter the left edge (the line,
  // then the lanes, deepest first)
  const outO = {}, inO = {};
  const kindRank = t => t.kind === 'loss' ? 0 : t.lane === 'main' ? 1 : 2;
  for (const n of M.nodes){
    let o1 = 0; n.outs.slice().sort((a, b) => kindRank(M.byId[a.b]) - kindRank(M.byId[b.b]) || G[a.b].x - G[b.b].x).forEach(l => { outO[l.key] = o1; o1 += l.w * k; });
    const ik = l => lane[l.key] == null ? [0, M.byId[l.a].col] : [1, -lane[l.key]];
    let i1 = 0; n.ins.slice().sort((a, b) => { const p = ik(a), q = ik(b); return p[0] - q[0] || p[1] - q[1]; }).forEach(l => { inO[l.key] = i1; i1 += l.w * k; });
  }
  // the collecting copy: ins stacked so the band that drops farthest left lies lowest
  if (sink){ let y = G[sink.id].y; sink.ins.slice().sort((a, b) => G[b.a].x - G[a.a].x).forEach(l => { inO[l.key] = y - G[sink.id].y; y += W8(l) + 6; }); G[sink.id].h = y - G[sink.id].y; }
  // where a lane rises into its step: the shallowest closest in
  const rise = {};
  M.nodes.forEach(n => { let acc = 0; n.ins.filter(l => lane[l.key] != null).sort((a, b) => lane[a.key] - lane[b.key]).forEach(l => { rise[l.key] = G[n.id].x - 12 - acc - W8(l) / 2; acc += W8(l) + 5; }); });
  // the hub's top ports, left to right by where the heat comes from
  if (hubN && M.loops){ const g = G[hubN.id]; let px = g.x; hubN.ins.slice().sort((a, b) => G[a.a].x - G[b.a].x).forEach((l, i) => { port[l.key + '^'] = px + W8(l) / 2; px += l.w * k + gap; }); }
  const bands = M.links.map((l, i) => {
    const A = G[l.a], B = G[l.b], tb = M.byId[l.b], sb = M.byId[l.a], w = W8(l);
    const x0 = A.bar ? A.x + bw : A.x, y0 = A.y + (outO[l.key] || 0) + w / 2;
    let pts, end = 'none';
    if (tb.kind === 'loss'){ pts = [[x0, y0], [B.x, y0], [B.x, B.y]]; end = 'up'; }
    else if (tb.kind === 'hub'){
      const px = port[l.key + '^'], ht = B.y;
      pts = px > x0 + 14 ? [[x0, y0], [px, y0], [px, ht]] : [[x0, y0], [x0 + 16 + (outO[l.key] - (sb.outs.filter(x => kindRank(M.byId[x.b]) < 2).reduce((s, x) => s + x.w * k, 0))), y0], [x0 + 16, ht - 22], [px, ht - 22], [px, ht]];
      if (pts.length === 5) pts[2][0] = pts[1][0], pts[3][1] = pts[2][1];
    } else if (lane[l.key] != null){
      const ly = lane[l.key], toExit = tb.kind === 'exit', xin = B.x, yin = B.y + (inO[l.key] || 0) + w / 2;
      const start = sb.kind === 'hub' ? [[port[l.key], A.y + hubT], [port[l.key], ly]] : [[x0, ly]];
      pts = toExit ? [...start, [X(5), ly]] : [...start, [rise[l.key], ly], [rise[l.key], yin], [xin - 9, yin]];
      end = toExit ? 'right' : 'in';
    } else if (tb.kind === 'hubsink'){
      const ys = B.y + inO[l.key] + w / 2, xd = x0 + 18 + (outO[l.key] - sb.outs.filter(x => kindRank(M.byId[x.b]) < 2).reduce((s, x) => s + x.w * k, 0));
      pts = [[x0, y0], [xd, y0], [xd, ys], [X(5), ys]]; end = 'right';
    } else {
      const x1 = B.x, y1 = B.y + (inO[l.key] || 0) + w / 2;
      pts = Math.abs(y1 - y0) < .5 ? [[x0, y0], [x1, y1]] : [[x0, y0], [(x0 + x1) / 2, y0], [(x0 + x1) / 2, y1], [x1, y1]];
      if (tb.kind === 'product') end = 'right';
    }
    return {key: l.key, a: l.a, b: l.b, from: l.from, to: l.to, w: l.w, sw: w, carrier: l.carrier, back: !!(M.loops && sb.kind === 'hub' && tb.kind === 'step' && tb.col <= sb.col), lane: lane[l.key] != null, pts, end};
  });
  const bottom = Math.max(...bands.map(b => Math.max(...b.pts.map(p => p[1]))), ...Object.values(G).map(g => g.y + g.h));
  return {W, H: Math.max(H, bottom + 40), k, bw, hubT, X, G, bands, yMain, yHub, top};
}
// A polyline with rounded corners, drawn as a thick stroke: a band can turn down, run back and come up again.
function roundPath(pts, r){
  const f = v => v.toFixed(1); let d = `M${f(pts[0][0])},${f(pts[0][1])}`;
  for (let i = 1; i < pts.length - 1; i++){
    const [px, py] = pts[i - 1], [cx, cy] = pts[i], [nx, ny] = pts[i + 1];
    const l1 = Math.hypot(cx - px, cy - py), l2 = Math.hypot(nx - cx, ny - cy), rr = Math.min(r, l1 / 2, l2 / 2);
    const ax = cx + (px - cx) / (l1 || 1) * rr, ay = cy + (py - cy) / (l1 || 1) * rr, bx = cx + (nx - cx) / (l2 || 1) * rr, by = cy + (ny - cy) / (l2 || 1) * rr;
    d += `L${f(ax)},${f(ay)}Q${f(cx)},${f(cy)} ${f(bx)},${f(by)}`;
  }
  const z = pts[pts.length - 1]; return d + `L${f(z[0])},${f(z[1])}`;
}
function arrow(b){
  const z = b.pts[b.pts.length - 1], h = b.sw / 2 + 4, L = Math.max(7, Math.min(14, b.sw * .6)), f = v => v.toFixed(1);
  if (b.end === 'in'){ const h2 = b.sw / 2 + 3; return `M${f(z[0])},${f(z[1] - h2)}L${f(z[0] + 9)},${f(z[1])}L${f(z[0])},${f(z[1] + h2)}Z`; }
  if (b.end === 'up') return `M${f(z[0] - h)},${f(z[1])}L${f(z[0])},${f(z[1] - L)}L${f(z[0] + h)},${f(z[1])}Z`;
  return `M${f(z[0])},${f(z[1] - h)}L${f(z[0] + L)},${f(z[1])}L${f(z[0])},${f(z[1] + h)}Z`;
}

// ------------------------------------------------------------------ drawing
// cues: {flow: moving dashes along every band, balance: in = out under every step}
function stageSVG(M, P, cues, o){
  o = o || {};
  const mark = o.mark || 'band';
  if (mark !== 'band') P = Object.assign({}, P, {bands: mark === 'none' ? [] : P.bands.map(b => Object.assign({}, b, {sw: 2}))});
  if (mark !== 'band') cues = {flow: false, balance: false};
  const C = M.carriers, out = [], st = story(M), bal = {}; balance(M).forEach(b => bal[b.id] = b);
  const bandTitle = b => `${C[b.carrier].label}: ${M.node(b.a).label} → ${M.node(b.b).label}, ${fm(b.w)}${b.back ? ' (goes back: a loop)' : ''}`;
  out.push('<g class="lp-bands">' + P.bands.map(b => `<path class="lp-band${b.back ? ' back' : ''}" d="${roundPath(b.pts, Math.max(8, b.sw / 2 + 6))}" stroke="${C[b.carrier].color}" stroke-width="${b.sw.toFixed(1)}" data-key="${esc(b.key)}" data-a="${esc(b.a)}" data-b="${esc(b.b)}" data-c="${b.carrier}"><title>${esc(bandTitle(b))}</title></path>` +
    (b.end !== 'none' ? `<path class="lp-arrow" d="${arrow(b)}" fill="${C[b.carrier].color}" data-key="${esc(b.key)}" data-a="${esc(b.a)}" data-b="${esc(b.b)}"/>` : '')).join('') + '</g>');
  if (cues.flow) out.push('<g class="lp-flow" aria-hidden="true">' + P.bands.map(b => `<path class="lp-dash" d="${roundPath(b.pts, Math.max(8, b.sw / 2 + 6))}" stroke-width="${Math.min(3, Math.max(1, b.sw * .3)).toFixed(1)}" data-key="${esc(b.key)}" style="animation-duration:${(1.6 + 1.2 / Math.max(.15, Math.sqrt(b.w))).toFixed(2)}s"/>`).join('') + '</g>');
  // steps and the hub: a box per step, focusable; the label under it, its balance under that when the cue is on
  out.push('<g class="lp-nodes">' + M.nodes.filter(n => P.G[n.id].bar).map(n => { const g = P.G[n.id], b = bal[n.id];
    const say = `${n.label}: in ${fm(n.in)}, out ${fm(n.out)}${b && Math.abs(b.gap) > 1e-9 ? ` (published rounding: ${b.gap > 0 ? '+' : '−'}${fm(Math.abs(b.gap))})` : ''}`;
    return `<g class="lp-node ${n.kind}" data-node="${esc(n.id)}" tabindex="0" role="button" aria-label="${esc(say)}">${g.hub ? `<rect x="${(g.x - 6).toFixed(1)}" y="${g.y.toFixed(1)}" width="${(g.len + 12).toFixed(1)}" height="${P.hubT}" rx="3"/>` : `<rect x="${g.x.toFixed(1)}" y="${(g.y - 6).toFixed(1)}" width="${P.bw}" height="${(g.h + 12).toFixed(1)}" rx="3"/>`}<title>${esc(say)}</title></g>`; }).join('') + '</g>');
  const lab = []; P.lastLab = null;
  for (const n of M.nodes.slice().sort((a, b) => P.G[a.id].y - P.G[b.id].y)){
    const g = P.G[n.id];
    if (g.bar){
      const b = bal[n.id], hx = g.x + g.len + 14, lx = g.hub ? hx : g.x + P.bw / 2, ly = g.hub ? g.y + 10 : g.y - (cues.balance ? 28 : 14), anc = g.hub ? 'start' : 'middle';
      lab.push(`<text class="lp-lab" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="${anc}">${esc(n.label)}</text>`);
      if (cues.balance && b){ const ok = Math.abs(b.gap) <= .0151;
        lab.push(`<text class="lp-bal${ok ? ' ok' : ' bad'}" x="${lx.toFixed(1)}" y="${(ly + 14).toFixed(1)}" text-anchor="${anc}">in ${fm(b.in).replace(' MJ', '')} = out ${fm(b.out).replace(' MJ', '')} ${ok ? '✓' : '✗'}</text>`); }
    } else if (n.kind === 'source' || n.kind === 'hubsrc'){
      lab.push(`<text class="lp-lab" x="${(g.x - 8).toFixed(1)}" y="${(g.y + Math.max(8, g.h / 2) + 4).toFixed(1)}" text-anchor="end">${esc(n.label)}<tspan class="lp-val" x="${(g.x - 8).toFixed(1)}" dy="14">${esc(fm(n.out))}</tspan></text>`);
    } else if (n.kind === 'loss'){
      lab.push(`<text class="lp-lab loss" x="${g.x.toFixed(1)}" y="${(g.y - 18).toFixed(1)}" text-anchor="middle">${esc(n.label)}<tspan class="lp-val" x="${g.x.toFixed(1)}" dy="13">${esc(fm(n.in))} heat</tspan></text>`);
    } else {
      const x = g.x + 18; if (n.kind === 'exit' || n.kind === 'hubsink'){ g.ly = Math.max(g.y + Math.max(8, g.h / 2) - 1, (P.lastLab || -1e9) + 30); P.lastLab = g.ly; }
      lab.push(`<text class="lp-lab" x="${x.toFixed(1)}" y="${(g.ly != null ? g.ly : g.y + Math.max(8, g.h / 2) - 1).toFixed(1)}">${esc(n.label)}<tspan class="lp-val" x="${x.toFixed(1)}" dy="14">${esc(fm(n.in))}</tspan></text>`);
    }
  }
  // labels must not sit on another band or a box (a value may sit on its own band, haloed): every band run and box is a
  // rectangle to keep clear of, and a label that lands on one tries nearby spots (the other side of a drop, a step
  // along its run) before it gives up
  const keep = [], box = (x, y, anc, t, fs) => { const w = t.length * (fs || 11) * .56, x0 = anc === 'end' ? x - w : anc === 'middle' ? x - w / 2 : x; return [x0 - 2, y - (fs || 11) * .8, x0 + w + 2, y + 3]; };
  const hit = (r, s) => Math.max(0, Math.min(r[2], s[2]) - Math.max(r[0], s[0])) * Math.max(0, Math.min(r[3], s[3]) - Math.max(r[1], s[1]));
  const clash = (r, skip) => keep.reduce((a, k) => a + (k.own === skip ? 0 : hit(r, k.r)), 0);
  if (mark === 'band'){
    for (const b of P.bands) for (let i = 1; i < b.pts.length; i++){ const [ax, ay] = b.pts[i - 1], [bx, by] = b.pts[i], h = b.sw / 2 + 1;
      keep.push({own: b.key, r: [Math.min(ax, bx) - h, Math.min(ay, by) - h, Math.max(ax, bx) + h, Math.max(ay, by) + h]}); }
    for (const n of M.nodes){ const g = P.G[n.id]; if (!g.bar) continue;
      keep.push({own: n.id, r: g.hub ? [g.x - 6, g.y, g.x + g.len + 6, g.y + P.hubT] : [g.x, g.y - 6, g.x + P.bw, g.y + g.h + 6]}); }
  }
  const place = (x, y, anc, t, own, flip) => {
    const tries = [[0, 0, anc]];
    for (const d of [8, 16, 24, 32, 44]) tries.push([0, -d, anc], [0, d, anc]);
    if (flip) for (const d of [0, -12, 12, -24, 24]) tries.push([flip.dx, d, flip.anc]);
    for (const d of [30, 60]) tries.push([-d, 0, anc], [d, 0, anc]);
    let best = null;
    for (const [dx, dy, a] of tries){ const r = box(x + dx, y + dy, a, t), c = clash(r, own); if (!best || c < best.c) best = {x: x + dx, y: y + dy, a, r, c}; if (!c) break; }
    keep.push({own: 'label', r: best.r}); return best;
  };
  // the band values: inside a wide band on the line; beside the last run of a lane or a drop into the hub
  for (const b of mark === 'band' ? P.bands : []){
    const tb = M.node(b.b), sb = M.node(b.a);
    if (tb.kind === 'loss' || tb.kind === 'product' || tb.kind === 'exit' || tb.kind === 'hubsink') continue;
    const t = `${M.carriers[b.carrier].label} ${fv(b.w)}`, inside = b.sw >= 15, n = b.pts.length;
    let x, y, anc = 'middle';
    if (tb.kind === 'hub'){ const p = b.pts[n - 2], q = b.pts[n - 1]; x = q[0] - b.sw / 2 - 4; y = (p[1] + q[1]) / 2 + 4; anc = 'end'; }
    else if (b.lane && M.loops){ const p = b.pts[1], q = b.pts[2]; x = (p[0] + q[0]) / 2; y = p[1] - b.sw / 2 - 4; }
    else if (b.lane){ const p = b.pts[0], q = b.pts[1]; x = Math.max(p[0] + 60, q[0] - 70); y = p[1] - b.sw / 2 - 3; }
    else if (n === 2){ x = sb.kind === 'source' ? b.pts[0][0] * .35 + b.pts[1][0] * .65 : (b.pts[0][0] + b.pts[1][0]) / 2; y = b.pts[0][1] + (inside ? 4 : -(b.sw / 2) - 4); }
    else { const p = b.pts[n - 2], q = b.pts[n - 1]; x = (p[0] + q[0]) / 2; y = q[1] + (inside ? 4 : -(b.sw / 2) - 4); }
    if (!(inside && !b.lane && tb.kind !== 'hub')){ const pl = place(x, y, anc, t, b.key, tb.kind === 'hub' ? {dx: b.sw + 8, anc: 'start'} : null); x = pl.x; y = pl.y; anc = pl.a; }
    lab.push(`<text class="lp-bv" x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${anc}" data-key="${esc(b.key)}">${esc(t)}</text>`);
  }
  // what the loop is, said on the chart: inside the widest loop with loops, a banner without
  if (mark === 'band'){
    const big = P.bands.filter(b => b.back).sort((a, b) => b.w - a.w)[0];
    if (M.loops && big){ const xl = big.pts[3][0], xr = big.pts[1][0], y0 = (P.yMain + P.G[M.nodes.find(n => n.kind === 'hub').id].y) / 2 + 34;
      // the note sits inside the widest loop, clear of the bands and the values: three lines, about 150 px wide
      let cx = (xl + xr) / 2 - 40, yy, best = null;
      // when the loop is too tight for it, it moves out to the left of the lanes, still level with the loop
      const minX = Math.min(...P.bands.filter(b => b.back).flatMap(b => b.pts.map(q => q[0]))), spots = [];
      for (const dx of [0, -20, -40, 20, -60]) for (const dy of [0, 12, -12, 24]) spots.push([cx + dx, y0 + dy]);
      if (minX - 170 > 0) for (const dy of [0, 24, 48]) spots.push([minX - 92, y0 + dy]);
      for (const [sx, sy] of spots){ const r = [sx - 76, sy - 12, sx + 76, sy + 32], c = clash(r); if (!best || c < best.c) best = {c, x: sx, y: sy}; if (!c) break; }
      cx = best.x; yy = best.y;
      lab.push(`<text class="lp-call" x="${cx.toFixed(1)}" y="${yy.toFixed(1)}" text-anchor="middle">↺ Loop<tspan x="${cx.toFixed(1)}" dy="15">recovered heat goes back</tspan><tspan x="${cx.toFixed(1)}" dy="14">to drying and gasification</tspan></text>`); }
    if (!M.loops) lab.push(`<text class="lp-call" x="16" y="${(P.top - 44).toFixed(1)}" text-anchor="start">No loops: the steam network is drawn twice</text>`);
  }
  out.push(`<g class="lp-labels">${lab.join('')}</g>`);
  return `<svg class="lp-svg${M.loops ? ' loops' : ' unrolled'}" viewBox="0 0 ${P.W} ${P.H.toFixed(0)}" width="100%" role="img" aria-label="${esc(M.data.title)}. ${esc(st.text)}">${out.join('')}</svg>`;
}
function legendHTML(M, cues, mark){
  const C = M.carriers, parts = [`<span>${Object.keys(C).map(c => `<i class="sw" style="background:${C[c].color}"></i>${esc(C[c].label)}`).join(' &nbsp;')} · width = MJ per MJ of wood</span>`];
  if (mark && mark !== 'band') return `<p class="lp-legend">${parts[0]}<span>${mark === 'none' ? 'the nodes alone: snap in Flows into to join them' : 'links as lines: snap in MJ and they become bands as wide as the energy they carry'}</span></p>`;
  const more = [M.loops ? 'a band that dips under the line and comes back up is a loop' : 'no loops: a plain Sankey only runs forward', cues.flow ? 'dashes run the way the energy goes' : '', cues.balance ? '✓ = energy in equals energy out (published rounding)' : ''].filter(Boolean);
  return `<p class="lp-legend">${parts[0]}<span>${more.join(' · ')}</span></p>`;
}
function mountMarkup(el, markup){
  while (el.firstChild) el.removeChild(el.firstChild);
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>${markup}</body></html>`, 'text/html');
  [...doc.body.childNodes].forEach(n => el.appendChild(el.ownerDocument.importNode(n, true)));
}
const reduced = () => !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches) || !!(root.FEEL && root.FEEL.on && !root.FEEL.on('tile_pulse', null));

// view(el, data, {loops, cues: {flow, balance}, width, height}) -> controller
function view(el, data, o){
  o = o || {};
  const C = {data, loops: o.loops !== false, mark: o.mark || 'band', cues: Object.assign({flow: true, balance: true}, o.cues || {}), focus: null};
  function render(grow){
    const doc = el.ownerDocument, act = doc && doc.activeElement, had = act && el.contains(act) && act.dataset && act.dataset.node;
    const W = Math.max(960, Math.round(o.width || el.clientWidth || 1000)), H = o.height || Math.round(Math.min(520, Math.max(420, W * .46)));
    const M = model(data, {loops: C.loops}), P = layout(M, W, H), st = story(M);
    C.M = M; C.P = P; C.story = st;
    mountMarkup(el, `<div class="lp-wrap" aria-label="Energy flows through a wood-to-gas plant. Tab to a step to read its balance."><div class="lx-top"><div class="lx-title"><b>Wood to gas</b> <span>energy through one plant, per MJ of wood</span></div><p class="lx-say">${esc(st.text)}</p></div>` +
      `<div class="lx-stage lp-stage">${stageSVG(M, P, C.cues, {mark: C.mark})}</div>${legendHTML(M, C.mark === 'band' ? C.cues : {}, C.mark)}` +
      `<p class="lx-src">Source: ${/^https?:\/\//i.test(String(data.source_url || '').trim()) ? `<a href="${esc(String(data.source_url).trim())}" target="_blank" rel="noopener">${esc(data.source)}</a>` : esc(data.source)}. ${esc(data.note)}</p><div class="dsl-sr" aria-live="polite"></div></div>`);
    if (had){ const t = el.querySelector(`.lp-node[data-node="${had}"]`); if (t){ t.focus({preventScroll: true}); light(had); } }
    if (grow && !reduced()) drawIn();
    return C;
  }
  // a fresh drawing pours in: each band draws from its source, column by column
  function drawIn(){
    const P = C.P; el.querySelectorAll('.lp-band').forEach(p => { if (!p.getTotalLength) return; const len = p.getTotalLength(), b = P.bands.find(x => x.key === p.dataset.key), c = C.M.node(b.a).col;
      p.style.strokeDasharray = len; p.style.strokeDashoffset = len; p.style.transition = 'none';
      p.getBoundingClientRect();
      p.style.transition = `stroke-dashoffset .7s ease-out ${(c * .16 + (b.back ? .25 : 0)).toFixed(2)}s`; p.style.strokeDashoffset = '0';
      p.addEventListener('transitionend', () => { p.style.strokeDasharray = ''; p.style.strokeDashoffset = ''; p.style.transition = ''; }, {once: true}); });
    const F = root.FEEL; if (F && F.play) F.play('morph', {el: el.querySelector('.lp-wrap')});
  }
  function say(t){ const l = el.querySelector('.dsl-sr'); if (l){ l.textContent = ''; setTimeout(() => { l.textContent = String(t); }, 30); } C.said = t; }
  // a step in focus lights its bands (in and out) and dims the rest; the live region reads its balance
  function light(id){
    C.focus = id || null;
    const wrap = el.querySelector('.lp-wrap'); if (!wrap) return;
    wrap.classList.toggle('lp-lit', !!id);
    el.querySelectorAll('.lp-band,.lp-arrow,.lp-bv').forEach(p => { const b = C.P.bands.find(x => x.key === p.dataset.key); p.classList.toggle('on', !!id && !!b && (b.a === id || b.b === id)); });
    el.querySelectorAll('.lp-node').forEach(g => g.classList.toggle('on', g.dataset.node === id));
    if (id){ const n = C.M.node(id); say(`${n.label}: in ${fm(n.in)}, out ${fm(n.out)}. ${n.ins.map(l => `${C.M.carriers[l.carrier].label} ${fm(l.w)} from ${C.M.node(l.a).label}`).join(', ')}; ${n.outs.map(l => `${C.M.carriers[l.carrier].label} ${fm(l.w)} to ${C.M.node(l.b).label}`).join(', ')}.`);
      const F = root.FEEL, g = el.querySelector(`.lp-node[data-node="${id}"]`); if (F && F.play && g) F.play('note', {el: g, i: Math.min(4, Math.round(n.col)), delay: 0}); }
  }
  if (!el.__lp){
    el.__lp = true;
    const pick = e => { const g = e.target.closest && e.target.closest('.lp-node'); return g && g.dataset.node; };
    el.addEventListener('focusin', e => { const id = pick(e); if (id && el.__lpC) el.__lpC.light(id); });
    el.addEventListener('focusout', e => { if (el.__lpC && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest('.lp-node'))) el.__lpC.light(null); });
    el.addEventListener('mouseover', e => { const id = pick(e); if (id && el.__lpC && el.__lpC.focus !== id) el.__lpC.light(id); });
    el.addEventListener('mouseleave', () => { if (el.__lpC && !(el.ownerDocument.activeElement && el.contains(el.ownerDocument.activeElement))) el.__lpC.light(null); });
    el.addEventListener('keydown', e => { const K = el.__lpC; if (!K || !(e.key === 'ArrowLeft' || e.key === 'ArrowRight')) return; const id = pick(e); if (!id) return;
      const steps = [...el.querySelectorAll('.lp-node')].sort((a, b) => K.M.node(a.dataset.node).col - K.M.node(b.dataset.node).col);
      const i = steps.findIndex(g => g.dataset.node === id), j = Math.max(0, Math.min(steps.length - 1, i + (e.key === 'ArrowLeft' ? -1 : 1)));
      e.preventDefault(); steps[j].focus(); });
  }
  Object.assign(C, {render, light, set: s => { const was = C.loops + C.mark; C.loops = s.loops !== false; C.mark = s.mark || 'band'; C.cues = Object.assign({flow: false, balance: false}, s.cues || {}); return render(was !== C.loops + C.mark || !!s.grow); }});
  el.__lpC = C;
  render(!!o.grow);
  return C;
}

const FlowLoops = {model, balance, story, layout, roundPath, stageSVG, legendHTML, view, fm};
if (typeof module !== 'undefined' && module.exports) module.exports = FlowLoops;
root.FlowLoops = FlowLoops;
})(typeof window !== 'undefined' ? window : globalThis);
