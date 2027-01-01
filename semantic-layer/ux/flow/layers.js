// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowLayers: a layered Sankey. The same flow, one layer per period, stacked; the layer in front is drawn in full and
// every layer behind it still shows how the flow is changing:
//   ghost years   the other years' bands and bars as outlines on the same frame (solid before the front year, dotted
//                 after it, fainter the farther away), so a growing band sits inside its future rings and a shrinking
//                 one inside its past rings
//   trend badges  each node's eleven values as a sparkline (the front year marked) and its change over the range
//   change tint   the deck of layers under the chart: every year's card tints its bands blue where that year had more
//                 than the front year and red where it had less, so the drift reads across the deck at a glance
//   pulses        stepping to a year flashes the bands that grew and fades the ones that shrank (not under less motion)
// One scale for every layer and node slots that never move, so a width is comparable across years.
//
// Rows are flow rows {year, from, to, quads}: nothing here knows about energy except the node table it is handed.
// The pure part (model, trend, frame, layoutYear, mode, recipes) runs in node; the drawing makes markup strings and
// mounts them with DOMParser (no innerHTML), so the BI plugins can take it like FlowView.
(function(root){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const fq = v => (v >= 10 ? v.toFixed(1) : v.toFixed(2));
const fmtQ = v => fq(v) + ' quads';

// ------------------------------------------------------------------ the model: one graph per year, and every series
function model(data){
  const years = data.years.slice(), nodes = data.nodes.map(n => Object.assign({}, n)), byYear = {};
  years.forEach(y => byYear[y] = {links: {}, nodes: {}});
  for (const r of data.rows){
    const G = byYear[r.year]; if (!G) continue;
    const key = r.from + '>' + r.to; G.links[key] = {key, a: r.from, b: r.to, w: r.quads, msn: r.msn};
    const A = G.nodes[r.from] = G.nodes[r.from] || {id: r.from, in: 0, out: 0}, B = G.nodes[r.to] = G.nodes[r.to] || {id: r.to, in: 0, out: 0};
    A.out += r.quads; B.in += r.quads;
  }
  years.forEach(y => Object.values(byYear[y].nodes).forEach(n => n.w = Math.max(n.in, n.out)));
  const linkKeys = [...new Set(data.rows.map(r => r.from + '>' + r.to))];
  const series = {}, nodeSeries = {};
  linkKeys.forEach(k => series[k] = years.map(y => (byYear[y].links[k] || {w: 0}).w));
  nodes.forEach(n => nodeSeries[n.id] = years.map(y => (byYear[y].nodes[n.id] || {w: 0}).w));
  return {data, years, nodes, byYear, linkKeys, series, nodeSeries, node: id => nodes.find(n => n.id === id)};
}
// The change across a series: first to last, how steady (the share of year-on-year steps going the main way), slope.
function trend(s){
  const n = s.length, f = s[0], l = s[n - 1]; let up = 0, down = 0;
  for (let i = 1; i < n; i++){ if (s[i] > s[i - 1]) up++; else if (s[i] < s[i - 1]) down++; }
  const xm = (n - 1) / 2, ym = s.reduce((a, b) => a + b, 0) / n; let num = 0, den = 0;
  s.forEach((v, i) => { num += (i - xm) * (v - ym); den += (i - xm) * (i - xm); });
  const pct = f ? (l - f) / f : (l ? Infinity : 0), dir = Math.abs(pct) < .03 ? 'flat' : pct > 0 ? 'up' : 'down';
  return {first: f, last: l, pct, ratio: f ? l / f : null, slope: den ? num / den : 0, steady: n > 1 ? Math.max(up, down) / (n - 1) : 1, up, down, dir};
}
// A badge in words and a glyph, so direction is never colour alone.
// The year the cues compare against: the first year, or the last one when the first is in front.
const refYear = (M, y) => y === M.years[0] ? M.years[M.years.length - 1] : M.years[0];
// The biggest movers between the front year and the reference year, in words (the line over the chart), earlier → later.
function movers(M, y, k){
  const r = refYear(M, y), i = M.years.indexOf(y), j = M.years.indexOf(r);
  const list = M.nodes.filter(n => n.col === 0 && n.id !== 'imports').map(n => { const lo = Math.min(i, j), hi = Math.max(i, j), a = M.nodeSeries[n.id][lo], b = M.nodeSeries[n.id][hi]; return {id: n.id, label: n.label, a, b, lr: a > .05 && b > .05 ? Math.log(b / a) : 0}; })
    .filter(x => Math.abs(x.lr) > Math.log(1.03)).sort((p, q) => Math.abs(q.lr) - Math.abs(p.lr)).slice(0, k || 4);
  const word = x => { const t = x.b / x.a; return t >= 2 ? t.toFixed(1) + '×' : (t >= 1 ? '+' : '−') + Math.round(Math.abs(t - 1) * 100) + '%'; };
  return {ref: r, list, text: (y === M.years[0] ? `From ${y} to ${r}: ` : `Since ${r}: `) + list.map(x => `${x.label} ${word(x)}`).join(', ') + '.'};
}
function badge(t){
  if (t.dir === 'flat') return {glyph: '≈', text: 'flat', cls: 'flat'};
  if (t.dir === 'up') return {glyph: '▲', text: t.ratio >= 2 ? t.ratio.toFixed(1) + '×' : '+' + Math.round(t.pct * 100) + '%', cls: 'up'};
  return {glyph: '▼', text: '−' + Math.round(-t.pct * 100) + '%', cls: 'down'};
}
// Change of one value against the front year's: what a deck card's tint encodes.
function delta(w, w0){ const d = w0 > 1e-9 ? (w - w0) / w0 : (w > 1e-9 ? 1 : 0); return Math.abs(d) < .03 ? 0 : d; }

// ------------------------------------------------------------------ the frame: one scale and fixed node slots for every layer
// A node's slot is as tall as its biggest year (or tall enough for its label), so bars grow down from a fixed top and
// a band's width is comparable across layers. k (px per quad) is the largest scale at which every column fits.
function frame(M, W, H, o){
  o = o || {};
  const top = o.top == null ? 34 : o.top, bottom = H - (o.bottom == null ? 22 : o.bottom), gap = o.gap == null ? 6 : o.gap, minSlot = o.minSlot == null ? 27 : o.minSlot, bw = o.bw || 14;
  const cols = [0, 1, 2].map(c => M.nodes.filter(n => n.col === c)), max = {};
  M.nodes.forEach(n => max[n.id] = Math.max(0, ...M.nodeSeries[n.id]));
  let k = Infinity;
  for (const c of cols){
    if (!c.length) continue;
    const avail = bottom - top - gap * (c.length - 1); let kk = avail / Math.max(1e-9, c.reduce((s, n) => s + max[n.id], 0));
    for (let it = 0; it < 6; it++){ const big = c.filter(n => max[n.id] * kk >= minSlot), small = c.length - big.length, sum = big.reduce((s, n) => s + max[n.id], 0); if (sum) kk = (avail - small * minSlot) / sum; }
    k = Math.min(k, kk);
  }
  const X = o.X || [Math.round(W * .2), Math.round(W * .5), Math.round(W * .78)], slot = {};
  cols.forEach((c, ci) => {
    const hs = c.map(n => Math.max(minSlot, max[n.id] * k)), tot = hs.reduce((a, b) => a + b, 0) + gap * (c.length - 1);
    let y = top + Math.max(0, (bottom - top - tot) / 2);
    c.forEach((n, i) => { slot[n.id] = {x: X[ci], y0: y, hs: hs[i], max: max[n.id]}; y += hs[i] + gap; });
  });
  return {W, H, k, bw, slot, X, top, bottom};
}
// One year on the frame: bars from the top of their slot, bands leaving and arriving in the order of the other end.
function layoutYear(M, Fr, y){
  const G = M.byYear[y], k = Fr.k, bw = Fr.bw, nodes = {}, links = [];
  for (const n of M.nodes){ const s = Fr.slot[n.id], g = G.nodes[n.id], w = g ? g.w : 0; nodes[n.id] = {id: n.id, x: s.x, y: s.y0, h: w > 0 ? Math.max(1.5, w * k) : 0, w}; }
  const L = Object.values(G.links).filter(l => Fr.slot[l.a] && Fr.slot[l.b]), outO = {}, inO = {};
  M.nodes.forEach(n => {
    let o = 0; L.filter(l => l.a === n.id).sort((a, b) => Fr.slot[a.b].y0 - Fr.slot[b.b].y0).forEach(l => { outO[l.key] = o; o += l.w * k; });
    let i = 0; L.filter(l => l.b === n.id).sort((a, b) => Fr.slot[a.a].y0 - Fr.slot[b.a].y0).forEach(l => { inO[l.key] = i; i += l.w * k; });
  });
  for (const l of L){
    const A = nodes[l.a], B = nodes[l.b], w = Math.max(.6, l.w * k), sy = A.y + outO[l.key] + w / 2, ty = B.y + inO[l.key] + w / 2;
    const sx = A.x + bw, tx = B.x, mx = sx + (tx - sx) / 2;
    links.push({key: l.key, a: l.a, b: l.b, w: l.w, hw: w / 2, p: [sx, sy, mx, sy, mx, ty, tx, ty]});
  }
  return {year: y, nodes, links};
}
function bandPath(p, hw){
  const f = v => v.toFixed(1), [x0, y0, x1, y1, x2, y2, x3, y3] = p;
  return `M${f(x0)},${f(y0 - hw)}C${f(x1)},${f(y1 - hw)} ${f(x2)},${f(y2 - hw)} ${f(x3)},${f(y3 - hw)}L${f(x3)},${f(y3 + hw)}C${f(x2)},${f(y2 + hw)} ${f(x1)},${f(y1 + hw)} ${f(x0)},${f(y0 + hw)}Z`;
}
// Geometry between two layouts (a step from one year to the next): bands and bars move, nothing pops.
function tween(A, B, u){
  const e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2, mix = (a, b) => a + (b - a) * e, links = [], nodes = {};
  const byA = {}; A.links.forEach(l => byA[l.key] = l);
  for (const l of B.links){ const a = byA[l.key] || Object.assign({}, l, {hw: 0}); links.push(Object.assign({}, l, {hw: mix(a.hw, l.hw), p: l.p.map((v, i) => mix(a.p[i], v))})); }
  for (const id of Object.keys(B.nodes)){ const a = A.nodes[id] || B.nodes[id], b = B.nodes[id]; nodes[id] = Object.assign({}, b, {y: mix(a.y, b.y), h: mix(a.h, b.h)}); }
  return {year: B.year, nodes, links};
}

// ------------------------------------------------------------------ the grammar: pieces on the layers board
// Draw [nodes] linked by [flows into] sized by [quads | MJ] layered by [year] looped by [loops back] with cues [...]
// Two node sets share the board: US energy (eleven years, no flow goes back) and a wood-to-gas plant (one design point,
// where the steam network sends heat back to earlier steps). Each takes its own weight and its own cues; swapping the
// nodes swaps them (after() does it), and a piece that belongs to the other set is refused with the swap as its fix.
const PIECES = {
  n_energy: {label: 'US energy', rail: 'nodes', teeth: ['node'], tip: 'Nodes: Coal, Natural gas, Solar … then Fossil fuels, Nuclear, Renewables, then the US total (EIA Table 1.3)'},
  n_sectors: {label: 'US energy flow', rail: 'nodes', teeth: ['node'], tip: 'Nodes: Coal, Natural gas, Solar … then Electric power, then Residential, Commercial, Industrial, Transportation and the electricity losses (EIA Tables 2.2–2.6)'},
  n_plant: {label: 'Wood-to-gas plant', rail: 'nodes', teeth: ['node'], tip: 'Nodes: wood, drying, gasification, methanation, CO2 removal, gas; the steam network; losses and exits (PSI/EPFL published figures)'},
  l_flow: {label: 'Flows into', rail: 'links', teeth: ['node'], tip: 'Links: each flow row joins its from node to its to node'},
  w_quads: {label: 'Quads', rail: 'weight', teeth: ['node'], tip: 'Weight: quadrillion Btu (US energy); links become bands as wide as the energy they carry'},
  w_mj: {label: 'MJ', rail: 'weight', teeth: ['node'], tip: 'Weight: megajoules per MJ of wood (the plant); links become bands as wide as the energy they carry'},
  t_year: {label: 'Year', rail: 'layer', teeth: ['node', 'link'], tip: 'Layers: one Sankey per year, 2015–2025, stacked; the front one drawn in full (US energy)'},
  r_loop: {label: 'Loops back', rail: 'loop', teeth: ['node', 'link'], tip: 'Flows that go back to an earlier step (the steam network’s recovered heat) run under the line as loops, so the hub is drawn once'},
  c_ghost: {label: 'Ghost years', rail: 'cues', teeth: ['layer'], tip: 'Cue: the other years as outlines behind the front one'},
  c_trend: {label: 'Trend badges', rail: 'cues', teeth: ['layer'], tip: 'Cue: a sparkline and the change since the first year on every node'},
  c_tint: {label: 'Change tint', rail: 'cues', teeth: ['layer'], tip: 'Cue: the deck of years tinted teal (more than the front year) or orange (less)'},
  c_flow: {label: 'Moving flow', rail: 'cues', teeth: ['node', 'link'], tip: 'Cue: dashes run along every band the way the energy goes (the plant; off under less motion)'},
  c_balance: {label: 'Balance check', rail: 'cues', teeth: ['node', 'link'], tip: 'Cue: under every step, energy in = energy out (the plant, within the published rounding)'},
};
const MODES = ['nodes', 'network', 'sankey', 'layered', 'loop'];
const MODE_NAME = {empty: 'Empty board', nodes: 'Nodes', network: 'Network', sankey: 'Sankey', layered: 'Layered Sankey', loop: 'Sankey with loops'};
const PLANT_CUES = ['c_flow', 'c_balance'], YEAR_CUES = ['c_ghost', 'c_trend', 'c_tint'];
const on = (b, r) => ((b || {})[r] || []).length > 0;
const sourceOf = b => { const n = ((b || {}).nodes || [])[0]; return n === 'n_plant' ? 'plant' : n === 'n_sectors' ? 'sectors' : 'energy'; };
const kindOf = b => sourceOf(b) === 'plant' ? 'plant' : 'energy';
function mode(b){
  if (!on(b, 'nodes')) return 'empty';
  const bands = on(b, 'links') && on(b, 'weight');
  if (bands && sourceOf(b) === 'plant' && on(b, 'loop')) return 'loop';
  if (bands && kindOf(b) === 'energy' && on(b, 'layer')) return 'layered';
  if (bands) return 'sankey';
  if (on(b, 'links')) return 'network';
  return 'nodes';
}
const cuesOf = b => { const m = mode(b), has = c => ((b || {}).cues || []).includes(c), pl = sourceOf(b) === 'plant' && (m === 'loop' || m === 'sankey');
  return {ghost: m === 'layered' && has('c_ghost'), trend: m === 'layered' && has('c_trend'), tint: m === 'layered' && has('c_tint'), flow: pl && has('c_flow'), balance: pl && has('c_balance')}; };
const SWAP = {plant: s => { s.nodes = ['n_plant']; if (on(s, 'weight')) s.weight = ['w_mj']; s.layer = []; s.cues = (s.cues || []).filter(c => PLANT_CUES.includes(c)); },
  energy: s => { if (s.nodes[0] !== 'n_sectors') s.nodes = ['n_energy']; if (on(s, 'weight')) s.weight = ['w_quads']; s.loop = []; s.cues = (s.cues || []).filter(c => YEAR_CUES.includes(c)); }};
// Whether a piece fits, and if not, why and the one change that makes it fit (the board shows both).
function fit(id, rail, st){
  const P = PIECES[id], src = kindOf(st), bands = s => { s.links = ['l_flow']; s.weight = [s.nodes[0] === 'n_plant' ? 'w_mj' : 'w_quads']; };
  if (rail === 'nodes'){
    if (!on(st, 'nodes') || st.nodes[0] === id) return {ok: true, forecast: 'draws the nodes in their columns'};
    if (id !== 'n_plant' && st.nodes[0] !== 'n_plant') return {ok: true, forecast: id === 'n_sectors' ? 'swaps to the US energy flow: sources into electric power and the four sectors, with the losses' : 'swaps to US primary energy by source and group'};
    return {ok: true, forecast: id === 'n_plant' ? 'swaps to the plant: Quads becomes MJ, and Year and its cues come off (one design point, no years)' : 'swaps to US energy: MJ becomes Quads, and Loops back and the plant cues come off (no flow goes back)'};
  }
  if (!on(st, 'nodes')){ const want = id === 'r_loop' || id === 'w_mj' || PLANT_CUES.includes(id) ? 'n_plant' : 'n_energy', nm = PIECES[want].label;
    return {ok: false, plain: `Every flow starts from nodes. Snap in ${nm} first.`, why: `${P.label} attaches to nodes, and the board has none.`, clashes: [],
      fixes: [{label: `Snap in ${nm}, then ${P.label}`, apply: s => { s.nodes = [want]; if (rail !== 'links' && rail !== 'weight') bands(s); if (rail === 'cues' && want === 'n_energy') s.layer = ['t_year']; if (rail === 'cues' && want === 'n_plant') s.loop = ['r_loop']; s[rail] = rail === 'cues' ? [id] : [id]; }}]};
  }
  // a piece of the other node set: the fix swaps the nodes, which swaps the weight and the cues with them
  const theirs = id === 'w_mj' || id === 'r_loop' || PLANT_CUES.includes(id) ? 'plant' : id === 'w_quads' || id === 't_year' || YEAR_CUES.includes(id) ? 'energy' : null;
  if (theirs && theirs !== src){
    const why = theirs === 'plant' ? (id === 'w_mj' ? 'US energy is measured in quads.' : id === 'r_loop' ? 'In US energy by source no flow goes back: every source flows into its group, every group into the total.' : `${P.label} belongs to the plant.`)
      : (id === 'w_quads' ? 'The plant is measured in MJ per MJ of wood.' : 'The plant figures are one design point: there are no years to layer.');
    return {ok: false, plain: `${why} ${theirs === 'plant' ? 'The wood-to-gas plant has' : 'US energy has'} ${P.label}.`, why: `${P.label} is for ${theirs === 'plant' ? 'the plant' : 'US energy'}`, clashes: [],
      fixes: [{label: `Swap to ${theirs === 'plant' ? 'the wood-to-gas plant' : 'US energy'}, then ${P.label}`, apply: s => { SWAP[theirs](s); if (rail !== 'weight' && rail !== 'links') bands(s); if (rail === 'cues' && theirs === 'energy') s.layer = ['t_year']; if (rail === 'cues' && theirs === 'plant') s.loop = ['r_loop']; s[rail] = rail === 'cues' ? [...new Set([...(s.cues || []), id])] : [id]; }}]};
  }
  if ((rail === 'layer' || rail === 'loop') && !(on(st, 'links') && on(st, 'weight'))){ const what = rail === 'layer' ? 'A layer is a whole Sankey for one year' : 'A loop is a band that goes back';
    return {ok: false, plain: `${what}, so the board needs bands first: links to join the nodes and a weight to make them wide.`, why: `${P.label} needs links and a weight`, clashes: [],
      fixes: [{label: `Snap in Flows into and ${src === 'plant' ? 'MJ' : 'Quads'}, then ${P.label}`, apply: s => { bands(s); s[rail] = [id]; }}]}; }
  if (rail === 'cues' && YEAR_CUES.includes(id) && !on(st, 'layer')) return {ok: false, plain: `${P.label} shows how the other years differ from the one in front, and there is only one year until the board is layered. Snap in Year.`, why: 'a cue needs layers', clashes: [],
    fixes: [{label: `Snap in Year and ${P.label}`, apply: s => { bands(s); s.layer = ['t_year']; s.cues = [...new Set([...(s.cues || []), id])]; }}]};
  if (rail === 'cues' && PLANT_CUES.includes(id) && !(on(st, 'links') && on(st, 'weight'))) return {ok: false, plain: `${P.label} is drawn on the bands, and there are none yet: snap in Flows into and MJ.`, why: 'a plant cue needs bands', clashes: [],
    fixes: [{label: `Snap in Flows into, MJ and ${P.label}`, apply: s => { bands(s); s.cues = [...new Set([...(s.cues || []), id])]; }}]};
  const next = Object.assign({}, st, {[rail]: rail === 'cues' ? [...new Set([...(st.cues || []), id])] : [id]}), m2 = mode(next);
  return {ok: true, forecast: rail === 'cues' ? `adds ${P.label.toLowerCase()}` : m2 === 'layered' ? 'draws a layered Sankey: one layer per year' : m2 === 'loop' ? 'draws the steam network once, its heat looping back under the line' : `draws a ${MODE_NAME[m2].toLowerCase()}`};
}
// Taking a piece out takes out what depends on it; swapping the nodes swaps what belongs to them.
function after(st){
  if (!on(st, 'nodes')){ ['links', 'weight', 'layer', 'loop', 'cues'].forEach(r => st[r] = []); return; }
  SWAP[kindOf(st)](st);
  if (!(on(st, 'links') && on(st, 'weight'))){ st.layer = []; st.loop = []; st.cues = (st.cues || []).filter(() => false); }
  if (!on(st, 'layer')) st.cues = (st.cues || []).filter(c => !YEAR_CUES.includes(c));
}
// Recipes in the gallery's shared format (semantic-layer/ux/hybrids/README.md), with the words it lacks listed.
const RECIPE_NEEDS = ["nodes.by: 'energy' (EIA sources, groups and the total as node rows), 'sectors' (EIA sources, electric power, the four sectors and the losses) or 'plant' (the wood-to-gas plant's steps, hub, losses and exits)", "links.via: 'flow' (a flow row's from and to)", "size: 'quads' or 'MJ'", "layers: {by: 'year'} (one Sankey per year, stacked)", "loops: true (flows that go back drawn as loops)", "cues: ['ghost', 'trend', 'tint'] (how the layers behind show change) or ['flow', 'balance'] (the plant)"];
const CUE_ID = {ghost: 'c_ghost', trend: 'c_trend', tint: 'c_tint', flow: 'c_flow', balance: 'c_balance'};
function toRecipe(b){
  const m = mode(b); if (m === 'empty') return null;
  const pl = sourceOf(b) === 'plant';
  const r = {nodes: {by: sourceOf(b)}, links: on(b, 'links') ? {via: 'flow'} : null, place: {layout: 'columns'}, draw: {mark: m === 'sankey' || m === 'layered' || m === 'loop' ? 'band' : m === 'network' ? 'line' : 'bar'}};
  if (on(b, 'weight')) r.size = pl ? 'MJ' : 'quads';
  if (m === 'layered'){ r.layers = {by: 'year'}; r.cues = Object.keys(CUE_ID).filter(c => (b.cues || []).includes(CUE_ID[c])); }
  if (pl && (m === 'loop' || m === 'sankey')){ if (m === 'loop') r.loops = true; const c = Object.keys(CUE_ID).filter(c => (b.cues || []).includes(CUE_ID[c])); if (c.length) r.cues = c; }
  return r;
}
function fromRecipe(r){
  if (!r || !r.nodes || !['energy', 'sectors', 'plant'].includes(r.nodes.by)) return {why: 'Layered flows have node rows for US energy (EIA, by source or by sector) and for a wood-to-gas plant.', fix: {path: 'nodes.by', value: 'sectors'}};
  const pl = r.nodes.by === 'plant', unit = pl ? 'MJ' : 'quads';
  const b = {nodes: [pl ? 'n_plant' : r.nodes.by === 'sectors' ? 'n_sectors' : 'n_energy'], links: [], weight: [], layer: [], loop: [], cues: []}, mark = (r.draw || {}).mark;
  if (r.links){ if (r.links.via !== 'flow') return {why: pl ? 'Plant links are flow rows: from a step to the next, to a loss, to the steam network or back.' : 'Energy links are flow rows: from a source into its group, from a group into the total.', fix: {path: 'links.via', value: 'flow'}}; b.links = ['l_flow']; }
  if (r.size){ if (String(r.size).toLowerCase() !== unit.toLowerCase()) return {why: pl ? `The plant is sized in MJ per MJ of wood, not ${r.size}.` : `Energy is sized in quads (quadrillion Btu), not ${r.size}.`, fix: {path: 'size', value: unit}}; b.weight = [pl ? 'w_mj' : 'w_quads']; }
  if ((mark === 'band' || r.layers || r.loops) && !r.links) return {why: 'Bands are links drawn as wide as their weight; there are no links.', fix: {path: 'links', value: {via: 'flow'}}};
  if ((mark === 'band' || r.loops) && !b.weight.length) b.weight = [pl ? 'w_mj' : 'w_quads'];
  if (r.layers){
    if (pl) return {why: 'The plant figures are one design point: there are no years to layer. US energy has eleven.', fix: {path: 'nodes.by', value: 'energy'}};
    if (r.layers.by !== 'year') return {why: `The EIA rows are annual: layers go by year, not ${r.layers.by}.`, fix: {path: 'layers.by', value: 'year'}}; b.weight = ['w_quads']; b.layer = ['t_year']; }
  if (r.loops){ if (!pl) return {why: 'In US energy by source no flow goes back, so there is nothing to loop. The wood-to-gas plant loops its steam heat.', fix: {path: 'nodes.by', value: 'plant'}}; b.loop = ['r_loop']; }
  for (const c of r.cues || []){
    if (!CUE_ID[c]) return {why: `The cues are ghost, trend and tint (US energy) or flow and balance (the plant), not ${c}.`, fix: {path: 'cues', value: pl ? ['flow', 'balance'] : ['ghost', 'trend', 'tint']}};
    if (pl && !PLANT_CUES.includes(CUE_ID[c])) return {why: `${PIECES[CUE_ID[c]].label} compares years, and the plant has one design point.`, fix: {path: 'cues', value: ['flow', 'balance']}};
    if (!pl && PLANT_CUES.includes(CUE_ID[c])) return {why: `${PIECES[CUE_ID[c]].label} belongs to the plant.`, fix: {path: 'cues', value: ['ghost', 'trend', 'tint']}};
    if (!pl && !b.layer.length) return {why: 'A cue shows how the other layers differ from the front one, so it needs layers.', fix: {path: 'layers', value: {by: 'year'}}};
    if (pl && !b.weight.length) return {why: `${PIECES[CUE_ID[c]].label} is drawn on bands; size them in MJ.`, fix: {path: 'size', value: 'MJ'}};
    b.cues.push(CUE_ID[c]);
  }
  return {board: b};
}

// ------------------------------------------------------------------ drawing
// change has its own pair, teal for more and orange for less, used by no fuel, so a tint never reads as a category
const DIV = {up: '#0e9f9a', down: '#ef6c00', flat: '#aab0b8'};
function spark(s, x, y, w, h, at){
  const lo = Math.min(...s), hi = Math.max(...s), sx = i => x + i * w / (s.length - 1), sy = v => y + h - (hi > lo ? (v - lo) / (hi - lo) : .5) * h;
  return `<g class="lx-spark"><path d="${s.map((v, i) => (i ? 'L' : 'M') + sx(i).toFixed(1) + ',' + sy(v).toFixed(1)).join('')}"/><circle cx="${sx(at).toFixed(1)}" cy="${sy(s[at]).toFixed(1)}" r="2.4"/></g>`;
}
function linkTitle(M, l, y){
  const a = M.node(l.a), b = M.node(l.b), s = M.series[l.key], t = trend(s), bd = badge(t);
  return `${a.label} → ${b.label}, ${y}: ${fmtQ(l.w)}. ${M.years[0]}–${M.years[M.years.length - 1]}: ${fq(t.first)} → ${fq(t.last)} (${bd.glyph} ${bd.text})${l.key.startsWith('imports') ? '. ' + a.note : ''}`;
}
function nodeTitle(M, id, y){
  const n = M.node(id), s = M.nodeSeries[id], i = M.years.indexOf(y), t = trend(s), bd = badge(t);
  return `${n.label}, ${y}: ${fmtQ(s[i])}. ${M.years.map((yy, j) => yy + ' ' + fq(s[j])).join(' · ')}. Change ${M.years[0]}–${M.years[M.years.length - 1]}: ${bd.glyph} ${bd.text}${n.note ? '. ' + n.note : ''}`;
}
// The stage: the front layer, the cues for the layers behind, and the labels. m is the board's mode.
function stageSVG(M, Fr, y, m, cues, o){
  o = o || {};
  const yi = M.years.indexOf(y), Ly = layoutYear(M, Fr, y), col = id => M.node(id).color, out = [];
  out.push(`<text class="lx-yearmark" x="${Fr.W - 18}" y="${Fr.H - 18}" text-anchor="end" aria-hidden="true">${m === 'layered' ? y : ''}</text>`);
  if (cues.ghost){
    const g = [];
    M.years.forEach((yy, j) => {
      if (yy === y) return;
      // each other year is a faint fill (they pile up where years agree, so the spread of a band is the change) and an
      // outline; the reference year (the first, or the last when the first is in front) gets a stronger outline
      const L = layoutYear(M, Fr, yy), d = Math.abs(j - yi), op = Math.max(.2, .75 - d * .06), fut = j > yi, ref = yy === refYear(M, y);
      L.links.forEach(l => g.push(`<path class="lx-ghost${fut ? ' fut' : ''}${ref ? ' ref' : ''}" d="${bandPath(l.p, l.hw)}" fill="${col(l.a)}" stroke="${col(l.a)}" stroke-opacity="${(ref ? .95 : op).toFixed(2)}" data-year="${yy}"/>`));
      Object.values(L.nodes).forEach(n => n.h && g.push(`<rect class="lx-ghost${fut ? ' fut' : ''}" x="${n.x}" y="${n.y.toFixed(1)}" width="${Fr.bw}" height="${n.h.toFixed(1)}" stroke="${col(n.id)}" stroke-opacity="${op.toFixed(2)}"/>`));
    });
    out.push(`<g class="lx-ghosts" aria-hidden="true">${g.join('')}</g>`);
  }
  if (m !== 'nodes'){
    out.push('<g class="lx-links">' + Ly.links.map(l => m === 'network'
      ? `<path class="lx-line" d="M${l.p[0].toFixed(1)},${(Ly.nodes[l.a].y + 8).toFixed(1)}C${l.p[2].toFixed(1)},${(Ly.nodes[l.a].y + 8).toFixed(1)} ${l.p[4].toFixed(1)},${(Ly.nodes[l.b].y + 8).toFixed(1)} ${l.p[6].toFixed(1)},${(Ly.nodes[l.b].y + 8).toFixed(1)}" stroke="${col(l.a)}" data-key="${esc(l.key)}"><title>${esc(M.node(l.a).label + ' → ' + M.node(l.b).label)}</title></path>`
      : `<path class="lx-band" d="${bandPath(l.p, l.hw)}" fill="${col(l.a)}" data-key="${esc(l.key)}" tabindex="-1"><title>${esc(linkTitle(M, l, y))}</title></path>`).join('') + '</g>');
  }
  out.push('<g class="lx-nodes">' + M.nodes.map(n => { const g = Ly.nodes[n.id], h = m === 'nodes' || m === 'network' ? 16 : g.h;
    return h ? `<rect class="lx-node" x="${g.x}" y="${g.y.toFixed(1)}" width="${Fr.bw}" height="${h.toFixed(1)}" rx="2" fill="${n.color}" data-node="${esc(n.id)}"><title>${esc(nodeTitle(M, n.id, y))}</title></rect>` : ''; }).join('') + '</g>');
  // labels: sources on the left, groups beside their bar, the total on the right; value in quads; badge + sparkline
  const lab = [];
  M.nodes.forEach(n => {
    const g = Ly.nodes[n.id], s = Fr.slot[n.id], left = n.col === 0, x = left ? g.x - 8 : g.x + Fr.bw + 8, cy = s.y0 + Math.min(12, Math.max(9, (m === 'sankey' || m === 'layered' ? g.h : 16) / 2));
    const val = m === 'sankey' || m === 'layered' ? fmtQ(g.w) : '';
    lab.push(`<text class="lx-lab${left ? ' l' : ''}" x="${x}" y="${cy.toFixed(1)}" text-anchor="${left ? 'end' : 'start'}">${esc(n.label)}${val ? `<tspan class="lx-val" x="${x}" dy="13">${esc(val)}</tspan>` : ''}</text>`);
    if (cues.trend && val){
      // the badge and sparkline sit on the value line, beyond the value: left of it for sources, right of it otherwise
      const bd = badge(trend(M.nodeSeries[n.id])), vy = cy + 13, sw = 38, vw = 64;
      const sx = left ? x - vw - sw - 4 : x + vw + 4, tx = left ? sx - 6 : n.col === 1 ? x + vw + 8 : sx + sw + 6;
      const mid = n.col === 1;   // the groups sit among the bands: a badge, no sparkline
      lab.push(`<g class="lx-badge ${bd.cls}">${mid ? '' : spark(M.nodeSeries[n.id], sx, vy - 9, sw, 10, yi)}<text x="${tx}" y="${vy.toFixed(1)}" text-anchor="${left ? 'end' : 'start'}"><tspan class="g" fill="${DIV[bd.cls]}">${bd.glyph}</tspan> ${esc(bd.text)}</text></g>`);
    }
  });
  out.push(`<g class="lx-labels">${lab.join('')}</g>`);
  const heads = M.data.heads || ['Sources', 'Groups', 'Total'];
  out.push(heads.map((h, i) => `<text class="lx-head" x="${Fr.X[i] + Fr.bw / 2}" y="16" text-anchor="middle">${h}</text>`).join(''));
  return `<svg class="lx-svg lx-${m}" viewBox="0 0 ${Fr.W} ${Fr.H}" width="100%" role="img" aria-label="${esc(MODE_NAME[m])} of ${esc(M.data.short || 'US primary energy')}${m === 'layered' ? ', ' + y + ' in front' : ''}">${out.join('')}</svg>`;
}
// The deck: every layer as a card. Behind the front year, a card's bands are tinted by change against it.
function deckHTML(M, y, cues){
  const Fr = frame(M, 132, 76, {top: 4, bottom: 4, gap: 2, minSlot: 2, bw: 4, X: [14, 62, 110]}), F0 = M.byYear[y];
  return `<div class="lx-deck" role="listbox" aria-label="Layers: one per year" aria-orientation="horizontal">${M.years.map(yy => {
    const L = layoutYear(M, Fr, yy), front = yy === y;
    const bands = L.links.map(l => { const d = delta(l.w, (F0.links[l.key] || {w: 0}).w), tint = cues.tint && !front;
      const fill = tint ? (d > 0 ? DIV.up : d < 0 ? DIV.down : DIV.flat) : M.node(l.a).color, op = tint ? (d ? .35 + .6 * Math.min(1, Math.abs(d) / .5) : .35) : .55;
      return `<path d="${bandPath(l.p, Math.max(.6, l.hw))}" fill="${fill}" fill-opacity="${op.toFixed(2)}"/>`; }).join('');
    const bars = Object.values(L.nodes).map(n => n.h ? `<rect x="${n.x}" y="${n.y.toFixed(1)}" width="4" height="${Math.max(1, n.h).toFixed(1)}" fill="${M.node(n.id).color}"/>` : '').join('');
    const tot = (M.byYear[yy].nodes.total || {w: 0}).w;
    return `<button type="button" class="lx-card${front ? ' on' : ''}" role="option" aria-selected="${front}" data-year="${yy}" title="${yy}: ${fmtQ(tot)} in all${cues.tint && !front ? ` · tint = change against ${y}` : ''}"><svg viewBox="0 0 132 76" aria-hidden="true">${bands}${bars}</svg><b>${yy}</b></button>`;
  }).join('')}</div>`;
}
function legendHTML(M, y, m, cues){
  if (m !== 'layered') return `<p class="lx-legend">${m === 'sankey' ? `One year (${y}). Snap in <b>Year</b> to stack every year as a layer.` : m === 'empty' ? 'Snap in US energy to start.' : 'Snap in a weight and the links become bands.'}</p>`;
  const fy = `<b class="lx-fy">${y}</b>`, r = refYear(M, y);
  const parts = [`<span>${fy} in front: bands as wide as the energy they carry, one scale for every year (1 quad = 10¹⁵ Btu)</span>`];
  if (cues.ghost) parts.push(`<span><i class="sw ghost"></i>shadows and outlines = the other years (dotted after the front year); <i class="sw ghost ref"></i><b class="lx-ry">${r}</b> outlined bold</span>`);
  if (cues.trend) parts.push(`<span><b style="color:${DIV.up}">▲</b> grew · <b style="color:${DIV.down}">▼</b> shrank · ≈ flat (within 3%), ${M.years[0]} to ${M.years[M.years.length - 1]}; the sparkline's dot is the year in front</span>`);
  if (cues.tint) parts.push(`<span>Deck: <i class="sw" style="background:${DIV.up}"></i>more than ${fy} · <i class="sw" style="background:${DIV.down}"></i>less · <i class="sw" style="background:${DIV.flat}"></i>within 3%</span>`);
  return `<p class="lx-legend">${parts.join('')}</p>`;
}
function mountMarkup(el, markup){
  while (el.firstChild) el.removeChild(el.firstChild);
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>${markup}</body></html>`, 'text/html');
  [...doc.body.childNodes].forEach(n => el.appendChild(el.ownerDocument.importNode(n, true)));
}
const reduced = () => !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches) || !!(root.FEEL && root.FEEL.on && !root.FEEL.on('tile_pulse', null));

// view(el, data, {board, year, width, height, onYear}) -> controller. Draws into el; the caller keeps the board.
function view(el, data, o){
  o = o || {};
  const M = model(data), C = {M, year: o.year || M.years[M.years.length - 1], board: o.board || {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], cues: ['c_ghost', 'c_trend', 'c_tint']}, playing: false, timer: 0, raf: 0};
  const size = () => { const W = Math.max(640, Math.round(o.width || el.clientWidth || 960)); return {W, H: o.height || Math.round(Math.min(560, Math.max(460, W * .5)))}; };
  function render(){
    // a redraw replaces the markup: keep keyboard focus where it was (the wrap, or the card in front)
    const doc = el.ownerDocument, act = doc && doc.activeElement, had = act && el.contains(act), onCard = had && act.closest('.lx-card'), onBtn = had && act.dataset && act.dataset.lx;
    const {W, H} = size(), m = mode(C.board), cues = cuesOf(C.board);
    C.Fr = frame(M, W, H, {X: [Math.round(W * (cues.trend ? .27 : .2)), Math.round(W * .55), Math.round(W * (cues.trend ? .79 : .8))]});
    if (m !== 'layered') C.year = M.years[M.years.length - 1];
    const head = `<div class="lx-top"><div class="lx-title"><b>${esc(data.short || 'US primary energy')}</b> <span>${esc(data.sub || 'by source')}, ${m === 'layered' ? `${M.years[0]}–${M.years[M.years.length - 1]}, one layer per year` : C.year}</span></div>` +
      (m === 'layered' ? `<p class="lx-say" aria-hidden="true">${esc(movers(M, C.year).text)}</p>` : '') + (m === 'layered' ? `<div class="lx-ctl"><button type="button" data-lx="prev" aria-label="Earlier year">◀</button><button type="button" data-lx="play" aria-pressed="${C.playing}">${C.playing ? '❚❚ Pause' : '▶ Play the years'}</button><button type="button" data-lx="next" aria-label="Later year">▶</button></div>` : '') + '</div>';
    mountMarkup(el, `<div class="lx-wrap" tabindex="0" aria-label="Layered flows. Left and right arrows change the year in front.">${head}<div class="lx-stage">${m === 'empty' ? '' : stageSVG(M, C.Fr, C.year, m, cues)}</div>${legendHTML(M, C.year, m, cues)}${m === 'layered' ? deckHTML(M, C.year, cues) : ''}<p class="lx-src">Source: ${/^https?:\/\//i.test(String(data.source_url || '').trim()) ? `<a href="${esc(String(data.source_url).trim())}" target="_blank" rel="noopener">${esc(data.source)}</a>` : esc(data.source)}. ${esc(data.licence.split(' (')[0])}. ${esc(data.note)}${data.heads ? '' : ' Net imports = the total minus the sources drawn (EIA footnotes: electricity and coal coke).'}</p><div class="dsl-sr" aria-live="polite"></div></div>`);
    C.m = m; C.cues = cues; C.L = m === 'empty' ? null : layoutYear(M, C.Fr, C.year);
    if (had){ const t = onCard ? el.querySelector('.lx-card.on') : onBtn ? el.querySelector(`[data-lx="${onBtn}"]`) : el.querySelector('.lx-wrap'); if (t) t.focus({preventScroll: true}); }
    deckToFront();
  }
  // on a narrow screen the deck scrolls: keep the front year's card in view (the deck only, never the page)
  function deckToFront(){
    const dk = el.querySelector('.lx-deck'), oc = dk && dk.querySelector('.lx-card.on');
    if (oc && dk.scrollWidth > dk.clientWidth + 1){ const r = oc.getBoundingClientRect(), d = dk.getBoundingClientRect(); if (r.left < d.left || r.right > d.right) dk.scrollLeft += (r.left + r.width / 2) - (d.left + d.width / 2); }
  }
  function say(t){ const l = el.querySelector('.dsl-sr'); if (l){ l.textContent = ''; setTimeout(() => (l.textContent = t), 30); } C.said = t; }
  // Step to a year: the bands glide from the old layout to the new; then the cues redraw for the new front year.
  function select(y, why){
    if (C.m !== 'layered' || !M.byYear[y] || y === C.year) return C;
    const A = C.L, from = C.year; C.year = y;
    const B = layoutYear(M, C.Fr, y), F0 = M.byYear[from], F1 = M.byYear[y];
    const moved = Object.values(F1.links).map(l => ({key: l.key, d: l.w - (F0.links[l.key] || {w: 0}).w})).filter(x => Math.abs(x.d) > 1e-6).sort((a, b) => Math.abs(b.d) - Math.abs(a.d));
    const grew = moved.filter(x => x.d > 0).map(x => x.key), shrank = moved.filter(x => x.d < 0).map(x => x.key);
    const big = moved.slice(0, 4), top = big[0] ? `${M.node(big[0].key.split('>')[0]).label} ${big[0].d > 0 ? '+' : '−'}${fq(Math.abs(big[0].d))}` : 'no change';
    say(`${y} in front. Biggest change from ${from}: ${top} quads.`);
    labelsTo(y);
    const done = () => { cancelAnimationFrame(C.raf); C.raf = 0; render(); pulse(grew, shrank, big); if (o.onYear) o.onYear(y, why); };
    if (reduced() || !A){ done(); return C; }
    const svg = el.querySelector('.lx-svg');   // the ghosts stay up while the front layer glides: they are the cue
    const paths = {}; svg && svg.querySelectorAll('.lx-band').forEach(p => paths[p.dataset.key] = p);
    const bars = {}; svg && svg.querySelectorAll('.lx-node').forEach(r => bars[r.dataset.node] = r);
    const t0 = performance.now(), dur = 520;
    const step = now => { const u = Math.min(1, (now - t0) / dur), T = tween(A, B, u);
      T.links.forEach(l => paths[l.key] && paths[l.key].setAttribute('d', bandPath(l.p, l.hw)));
      Object.values(T.nodes).forEach(n => { const r = bars[n.id]; if (r){ r.setAttribute('y', n.y.toFixed(1)); r.setAttribute('height', Math.max(0, n.h).toFixed(1)); } });
      if (u < 1) C.raf = requestAnimationFrame(step); else done(); };
    cancelAnimationFrame(C.raf); C.raf = requestAnimationFrame(step);
    return C;
  }
  // every label that names the front year changes the moment the step starts, so the caption, the deck and the watermark agree
  function labelsTo(y){
    el.querySelectorAll('.lx-card').forEach(c => { const on = +c.dataset.year === y; c.classList.toggle('on', on); c.setAttribute('aria-selected', String(on)); });
    el.querySelectorAll('.lx-fy').forEach(b => b.textContent = y);
    deckToFront();
    el.querySelectorAll('.lx-ry').forEach(b => b.textContent = refYear(M, y));
    const s1 = el.querySelector('.lx-say'); if (s1) s1.textContent = movers(M, y).text;
    const ym = el.querySelector('.lx-yearmark'); if (ym) ym.textContent = y;
  }
  // grew: a brief glow; shrank: a brief fade. The biggest movers also sound, through the game-feel layer if it is there.
  function pulse(grew, shrank, big){
    const svg = el.querySelector('.lx-svg'); if (!svg) return;
    const F = root.FEEL, wrap = el.querySelector('.lx-wrap');
    if (F && F.play) F.play('morph', {el: wrap});
    big.forEach((x, i) => { const p = svg.querySelector(`.lx-band[data-key="${x.key}"]`); if (F && F.play && p) F.play(x.d > 0 ? 'note' : 'drop', {el: p, i, delay: i * .06}); });
    if (reduced()) return;
    grew.forEach(k => { const p = svg.querySelector(`.lx-band[data-key="${k}"]`); p && p.classList.add('lx-grew'); });
    shrank.forEach(k => { const p = svg.querySelector(`.lx-band[data-key="${k}"]`); p && p.classList.add('lx-shrank'); });
  }
  function play(){
    if (C.m !== 'layered') return C;
    if (C.playing){ stop(); return C; }
    C.playing = true; if (C.year === M.years[M.years.length - 1]) { C.year = M.years[0]; render(); }
    const tick = () => { const i = M.years.indexOf(C.year); if (i >= M.years.length - 1){ stop(); return; } select(M.years[i + 1], 'play'); C.timer = setTimeout(tick, reduced() ? 900 : 1300); };
    render(); C.timer = setTimeout(tick, 500); return C;
  }
  function stop(){ clearTimeout(C.timer); C.timer = 0; if (C.playing){ C.playing = false; render(); } return C; }
  const stepBy = d => { const i = M.years.indexOf(C.year), j = Math.max(0, Math.min(M.years.length - 1, i + d)); stop(); select(M.years[j], 'key'); };
  if (!el.__lx){
    el.__lx = true;
    el.addEventListener('click', e => { const c = e.target.closest && e.target.closest('[data-year],[data-lx]'); if (!c || !el.__lxC) return; const K = el.__lxC;
      if (c.dataset.lx === 'play') K.play(); else if (c.dataset.lx === 'prev') K.stepBy(-1); else if (c.dataset.lx === 'next') K.stepBy(1); else if (c.dataset.year){ K.stop(); K.select(+c.dataset.year, 'click'); } });
    el.addEventListener('keydown', e => { const K = el.__lxC; if (!K || K.m !== 'layered') return;
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){ e.preventDefault(); K.stepBy(e.key === 'ArrowLeft' ? -1 : 1); }
      else if (e.key === 'Home' || e.key === 'End'){ e.preventDefault(); K.stop(); K.select(K.M.years[e.key === 'Home' ? 0 : K.M.years.length - 1], 'key'); }
      else if (e.key === ' ' && e.target.closest('.lx-wrap') && !e.target.closest('button')){ e.preventDefault(); K.play(); } });
  }
  Object.assign(C, {render, select, play, stop, stepBy, setBoard: b => { stop(); C.board = JSON.parse(JSON.stringify(b)); render(); return C; }, recipe: () => toRecipe(C.board)});
  el.__lxC = C;
  render();
  return C;
}

const FlowLayers = {model, trend, badge, movers, refYear, delta, frame, layoutYear, bandPath, tween, PIECES, MODES, MODE_NAME, mode, sourceOf, kindOf, cuesOf, fit, after, toRecipe, fromRecipe, RECIPE_NEEDS, stageSVG, deckHTML, legendHTML, view, fmtQ, DIV};
if (typeof module !== 'undefined' && module.exports) module.exports = FlowLayers;
root.FlowLayers = FlowLayers;
})(typeof window !== 'undefined' ? window : globalThis);
