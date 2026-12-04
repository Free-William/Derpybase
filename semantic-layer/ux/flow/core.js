// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowCore: one grammar for flow charts, with no DOM. A person edits the nodes; each field they add changes what the
// same rows are drawn as:
//   nodes                        -> a map of the nodes
//   nodes + weight               -> bubbles (each node sized by the weight)
//   nodes + links                -> a network (who moves where)
//   nodes + links + weight       -> a Sankey (the links become bands)
//   ... + order (visit order)    -> an alluvial chart (one column per step)
//   nodes + member (+ date)      -> dots: each member a dot at their last node (and, with a date, moving over time)
// The rows underneath never change: an entity (a member) is at a node (a care setting) at a time (a service date),
// with a weight (a claim's paid amount). Node rows say which source values make up each node.
//
// Everything here is a pure function of (claim rows, node rows, pieces), so the same code runs in the page, in the
// dashboard tile and in node tests. Nothing invents a value: a member with no claims has no visits, a void claim is not
// a visit, and a dot between two claims is drawn where its member was last seen, because that is all the store knows.
(function(root){
'use strict';

// ------------------------------------------------------------------ node presets (each is just a starting set of node rows)
// x and y are 0..1 on the map. Left to right is also the Sankey's column order; top to bottom is the stacking order.
const PRESETS = {
  bill_kind: {label: 'Care setting', nodes: [
    {id: 'office', label: 'Office', values: ['OFFICE'], x: .07, y: .30, color: '#4b3fd1'},
    {id: 'outpt', label: 'Outpatient', values: ['OUTPT'], x: .26, y: .74, color: '#2a86c7'},
    {id: 'ed', label: 'Emergency', values: ['ED', 'ED-PROF'], x: .45, y: .22, color: '#d55e00'},
    {id: 'obs', label: 'Observation', values: ['OBS'], x: .58, y: .60, color: '#b65c9b'},
    {id: 'inpt', label: 'Hospital stay', values: ['INPT', 'INPT-PROF'], x: .74, y: .30, color: '#7a4fb0'},
    {id: 'snf', label: 'Skilled nursing', values: ['SNF', 'SNF-PROF'], x: .93, y: .66, color: '#3d7d6a'},
  ]},
  specialty: {label: 'Specialty group', nodes: [
    {id: 'primary', label: 'Primary care', values: ['Family medicine'], x: .07, y: .34, color: '#4b3fd1'},
    {id: 'behav', label: 'Behavioral health', values: ['Psychiatry'], x: .22, y: .78, color: '#2a86c7'},
    {id: 'dialysis', label: 'Dialysis', values: ['Outpatient dialysis'], x: .36, y: .56, color: '#8a6d12'},
    {id: 'spec', label: 'Specialists', values: ['Orthopedics', 'Obstetrics', 'Cardiology', 'Clinical laboratory'], x: .38, y: .14, color: '#b65c9b'},
    {id: 'emerg', label: 'Emergency', values: ['Emergency medicine'], x: .56, y: .30, color: '#d55e00'},
    {id: 'hosp', label: 'Hospital', values: ['Acute care hospital', 'Hospitalist', 'Neonatology'], x: .76, y: .40, color: '#7a4fb0'},
    {id: 'snf', label: 'Skilled nursing', values: ['Skilled nursing facility'], x: .93, y: .70, color: '#3d7d6a'},
  ]},
};
const clone = o => JSON.parse(JSON.stringify(o));
const preset = attr => clone(PRESETS[attr].nodes).map(n => Object.assign({hidden: false}, n));
// Same-day claims at two nodes: order them the way care runs (office before the ED, the ED before a stay, a stay
// before skilled nursing), never by claim number, which means nothing clinically.
const RANK = {OFFICE: 1, OUTPT: 2, ED: 3, 'ED-PROF': 3, OBS: 4, INPT: 5, 'INPT-PROF': 5, SNF: 6, 'SNF-PROF': 6,
  'Family medicine': 1, Psychiatry: 1, 'Outpatient dialysis': 2, Orthopedics: 2, Obstetrics: 2, Cardiology: 2, 'Clinical laboratory': 2,
  'Emergency medicine': 3, 'Acute care hospital': 5, Hospitalist: 5, Neonatology: 5, 'Skilled nursing facility': 6};
const valueOf = (attr, r) => attr === 'bill_kind' ? r.bill_kind : attr === 'specialty' ? r.specialty : r[attr];

// ------------------------------------------------------------------ the pieces and the grammar
// Pieces live on five rails (the snap board's sentence): nodes, links, weight, order, follow.
const MODES = ['map', 'bubbles', 'network', 'sankey', 'alluvial', 'dots'];
const MODE_NAME = {map: 'Map', bubbles: 'Bubbles', network: 'Network', sankey: 'Sankey', alluvial: 'Alluvial', dots: 'Dots'};
function fields(board){
  const b = board || {}, has = r => (b[r] || []).length > 0;
  const nodes = (b.nodes || [])[0] || null;
  return {nodes, attr: nodes === 'n_specialty' ? 'specialty' : nodes ? 'bill_kind' : null,
    links: has('links'), weight: ((b.weight || [])[0] || '').replace('w_', '') || null, order: has('order'),
    member: (b.follow || []).includes('f_member'), date: (b.follow || []).includes('f_date'),
    as: ((b.as || [])[0] || '').replace('g_', '') || null};
}
// Hybrids: the "drawn as" field puts a second chart on the same rows. 'payer' draws each node as a small chart of paid
// by payer (map, bubbles, network); 'strip' puts every member's visits on a calendar strip under the dots. A hybrid is
// legal only where its host draws nodes as places or members as dots: hybridOK says which, so the board can refuse.
const HYBRID_NAME = {payer: 'Nodes as charts', strip: 'Dots + journey strip'};
function hybridOK(as, m){ return as === 'payer' ? ['map', 'bubbles', 'network'].includes(m) : as === 'strip' ? m === 'dots' : true; }
function hybrid(board){ const F = fields(board), m = mode(board); return F.as && hybridOK(F.as, m) ? F.as : null; }
// Paid, visits and members at each node, split by payer: what a node drawn as a chart shows. Sums to graph()'s node paid.
function breakdown(V){
  const out = {};
  for (const vs of Object.values(V.byMember)) for (const v of vs){
    // a visit's claims can carry more than one payer (coverage changed mid-run): each payer gets its own claims' paid
    const n = out[v.node] = out[v.node] || {};
    for (const [p, paid] of Object.entries(v.pp)){ const c = n[p] = n[p] || {paid: 0, visits: 0, members: new Set()}; c.paid += paid; c.visits++; c.members.add(v.member); }
  }
  for (const n of Object.values(out)) for (const c of Object.values(n)) c.members = c.members.size;
  return out;
}
// Strip order: members grouped by the node of their first visit (top to bottom as the map has them), then by first date.
function stripOrder(V, nodes){
  const y = {}; nodes.forEach(n => y[n.id] = n.y);
  return Object.keys(V.byMember).sort((a, b) => { const A = V.byMember[a][0], B = V.byMember[b][0];
    return (y[A.node] - y[B.node]) || (A.start < B.start ? -1 : A.start > B.start ? 1 : 0) || (a < b ? -1 : 1); });
}
function mode(board){
  const F = fields(board);
  if (!F.nodes) return 'empty';
  if (F.member) return 'dots';
  if (F.order && F.links) return 'alluvial';
  if (F.links && F.weight) return 'sankey';
  if (F.links) return 'network';
  if (F.weight) return 'bubbles';
  return 'map';
}
// The smallest board that draws a mode, keeping the node piece and weight the person already chose.
function recipe(m, board){
  const F = fields(board), n = F.nodes || 'n_setting', w = 'w_' + (F.weight || 'members');
  const r = {map: {nodes: [n]}, bubbles: {nodes: [n], weight: [w]}, network: {nodes: [n], links: ['l_next']},
    sankey: {nodes: [n], links: ['l_next'], weight: [w]}, alluvial: {nodes: [n], links: ['l_next'], weight: [w], order: ['o_visit']},
    dots: {nodes: [n], links: ['l_next'], follow: ['f_member', 'f_date']}}[m];
  // a hybrid that still fits the new mode stays on
  if (F.as && hybridOK(F.as, m)) r.as = ['g_' + F.as];
  return r;
}

// ------------------------------------------------------------------ rows -> visits -> moves
// A visit is a run of a member's consecutive claims (by service date) at one node. Moving between nodes is a move.
// Void claims are not utilization (R-UTIL-VOID), so they are not visits; claims with no member key can't be followed.
function visits(rows, nodes, attr){
  const nodeOf = {}, out = {byMember: {}, nVisits: 0, nMoves: 0, dropped: {void: 0, unmatched: 0, hidden: 0, unmapped: 0}, claims: 0, payerOf: {}};
  nodes.forEach(n => n.values.forEach(v => nodeOf[v] = n));
  const per = {};
  for (const r of rows){
    if (r.status === 'void'){ out.dropped.void++; continue; }
    if (!r.member_key){ out.dropped.unmatched++; continue; }
    const n = nodeOf[valueOf(attr, r)];
    if (!n){ out.dropped.unmapped++; continue; }
    if (n.hidden){ out.dropped.hidden++; (per[r.member_key] = per[r.member_key] || []).push({r, n: null, rank: 0}); continue; }
    (per[r.member_key] = per[r.member_key] || []).push({r, n: n.id, rank: RANK[valueOf(attr, r)] || 9});
  }
  for (const m of Object.keys(per).sort()){
    const cs = per[m].sort((a, b) => a.r.svc < b.r.svc ? -1 : a.r.svc > b.r.svc ? 1 : a.rank - b.rank || String(a.r.chain).localeCompare(String(b.r.chain)));
    const vs = []; let cut = false;
    for (const c of cs){
      // a claim at a hidden node is a break: the visits either side of it are not joined by a move that didn't happen
      if (c.n === null){ cut = vs.length > 0; continue; }
      const last = cut ? null : vs[vs.length - 1];
      if (last && last.node === c.n){ last.end = c.r.svc; last.claims++; last.paid += c.r.paid || 0; last.pp[c.r.payer] = (last.pp[c.r.payer] || 0) + (c.r.paid || 0); last.chains.push(c.r.chain); }
      else { vs.push({member: m, node: c.n, start: c.r.svc, end: c.r.svc, claims: 1, paid: c.r.paid || 0, pp: {[c.r.payer]: c.r.paid || 0}, payer: c.r.payer, chains: [c.r.chain], cut: cut || undefined}); cut = false; }
      out.claims++;
    }
    if (!vs.length) continue;
    vs.forEach((v, i) => v.i = i);
    out.byMember[m] = vs; out.nVisits += vs.length; out.nMoves += vs.filter((v, i) => i && !v.cut).length;
    out.payerOf[m] = vs[0].payer;
  }
  return out;
}
// One weight for nodes and links, defined once so every chart agrees:
//   members: distinct members who visited the node / made the move
//   visits:  visits at the node / moves along the link
//   paid:    settled paid of the claims in those visits (a link carries the paid of the visit it arrives at)
function weigh(kind, list){
  if (kind === 'paid') return list.reduce((s, v) => s + v.paid, 0);
  if (kind === 'visits') return list.length;
  return new Set(list.map(v => v.member)).size;
}
function graph(V, kind){
  const nodes = {}, links = {};
  for (const vs of Object.values(V.byMember)){
    vs.forEach((v, i) => {
      (nodes[v.node] = nodes[v.node] || []).push(v);
      if (i && !v.cut) { const k = vs[i - 1].node + '>' + v.node; (links[k] = links[k] || []).push(v); }
    });
  }
  const N = {}, L = {};
  for (const [id, list] of Object.entries(nodes)) N[id] = {id, w: weigh(kind || 'members', list), members: new Set(list.map(v => v.member)).size, visits: list.length, paid: weigh('paid', list)};
  for (const [k, list] of Object.entries(links)){ const [a, b] = k.split('>'); L[k] = {key: k, a, b, w: weigh(kind || 'members', list), members: new Set(list.map(v => v.member)).size, moves: list.length, paid: weigh('paid', list)}; }
  return {nodes: N, links: L};
}
// Visit order: column k holds every member's k-th visit; a link joins a member's k-th and (k+1)-th visits.
function steps(V, kind, K){
  const cols = [], links = {};
  let longest = 0, beyond = 0;
  for (const vs of Object.values(V.byMember)){ longest = Math.max(longest, vs.length); if (vs.length > K) beyond++; }
  // a column where fewer than 3 members (and under 5%) remain is noise: stop before it, and say how many go further
  const N = Object.keys(V.byMember).length, reach = k => Object.values(V.byMember).filter(vs => vs.length > k).length;
  let n = Math.min(K, longest); while (n > 2 && reach(n - 1) < Math.max(3, .05 * N)) n--;
  beyond = Object.values(V.byMember).filter(vs => vs.length > n).length;
  for (let k = 0; k < n; k++) cols.push({});
  for (const vs of Object.values(V.byMember)){
    vs.slice(0, n).forEach((v, k) => {
      (cols[k][v.node] = cols[k][v.node] || []).push(v);
      if (k && !v.cut) { const key = vs[k - 1].node + '>' + v.node + '@' + k; (links[key] = links[key] || []).push(v); }
    });
  }
  return {K: n, beyond, longest,
    cols: cols.map(c => Object.fromEntries(Object.entries(c).map(([id, list]) => [id, {id, w: weigh(kind || 'members', list), members: new Set(list.map(v => v.member)).size}]))),
    links: Object.entries(links).map(([key, list]) => { const [ab, k] = key.split('@'), [a, b] = ab.split('>'); return {key, a, b, k: +k, w: weigh(kind || 'members', list), members: new Set(list.map(v => v.member)).size}; })};
}
// Members behind a node, a move, or a node at a step: the key set a pick cross-filters by.
function membersAt(V, nodeId){ const s = new Set(); for (const [m, vs] of Object.entries(V.byMember)) if (vs.some(v => v.node === nodeId)) s.add(m); return s; }
function membersOn(V, a, b){ const s = new Set(); for (const [m, vs] of Object.entries(V.byMember)) for (let i = 1; i < vs.length; i++) if (!vs[i].cut && vs[i - 1].node === a && vs[i].node === b){ s.add(m); break; } return s; }
// Members whose k-th visit (0-based) is at a node, or whose k-th and (k+1)-th visits are a move: an alluvial pick.
function membersAtStep(V, nodeId, k){ const s = new Set(); for (const [m, vs] of Object.entries(V.byMember)) if (vs[k] && vs[k].node === nodeId) s.add(m); return s; }
function membersOnStep(V, a, b, k){ const s = new Set(); for (const [m, vs] of Object.entries(V.byMember)) if (vs[k] && !vs[k].cut && vs[k - 1].node === a && vs[k].node === b) s.add(m); return s; }

// ------------------------------------------------------------------ time: where each member is on a given day
const DAY = 86400000;
const t = s => Date.parse(s + 'T00:00:00Z');
// Position of one member at time T: before their first claim they aren't drawn; after it they sit at the node of their
// latest visit, and travel to the next node over the `travel` days before its first claim (never longer than half the gap).
function whereAt(vs, T, travel){
  if (!vs.length || T < t(vs[0].start)) return null;
  let i = 0; while (i + 1 < vs.length && t(vs[i + 1].start) <= T) i++;
  const nx = vs[i + 1];
  if (nx){
    const arrive = t(nx.start), gap = arrive - t(vs[i].end), go = Math.min(travel * DAY, Math.max(DAY, gap / 2));
    if (T > arrive - go) return {from: vs[i].node, to: nx.node, u: (T - (arrive - go)) / go, visit: vs[i]};
  }
  return {at: vs[i].node, visit: vs[i], seen: vs[i].end};
}
function span(V){
  let lo = null, hi = null;
  for (const vs of Object.values(V.byMember)) for (const v of vs){ if (!lo || v.start < lo) lo = v.start; if (!hi || v.end > hi) hi = v.end; }
  return lo ? {lo, hi, t0: t(lo), t1: t(hi)} : null;
}

// ------------------------------------------------------------------ node edits (each returns new rows; the old rows are kept by the caller for undo)
function merge(nodes, fromId, intoId){
  if (fromId === intoId) return nodes;
  const a = nodes.find(n => n.id === fromId), b = nodes.find(n => n.id === intoId); if (!a || !b) return nodes;
  return nodes.filter(n => n.id !== fromId).map(n => n.id === intoId ? Object.assign({}, n, {label: b.label + ' + ' + a.label, values: [...b.values, ...a.values], merged: [...(b.merged || [b.label]), a.label]}) : n);
}
function split(nodes, id, attr){
  const n = nodes.find(x => x.id === id); if (!n || n.values.length < 2) return nodes;
  const base = PRESETS[attr].nodes;
  const parts = n.values.map((v, i) => {
    const home = base.find(b => b.values.includes(v));
    return {id: i ? n.id + '-' + Math.abs(hash(v)).toString(36) : n.id, label: home && home.values.length === 1 ? home.label : prettify(v),
      values: [v], x: Math.min(.97, Math.max(.03, n.x + (i - (n.values.length - 1) / 2) * .07)), y: Math.min(.95, Math.max(.05, n.y + (i % 2 ? .1 : -.02))), color: home ? home.color : n.color, hidden: false};
  });
  const out = []; nodes.forEach(x => x.id === id ? out.push(...parts) : out.push(x)); return out;
}
const prettify = v => ({OFFICE: 'Office', OUTPT: 'Outpatient', ED: 'Emergency (facility)', 'ED-PROF': 'Emergency (professional)', OBS: 'Observation', INPT: 'Hospital (facility)', 'INPT-PROF': 'Hospital (professional)', SNF: 'Skilled nursing (facility)', 'SNF-PROF': 'Skilled nursing (professional)'})[v] || v;
function moveValue(nodes, value, toId){
  const src = nodes.find(n => n.values.includes(value)); if (!src) return nodes;
  let out = nodes.map(n => n.id === src.id ? Object.assign({}, n, {values: n.values.filter(v => v !== value)}) : n);
  if (toId === '*own*'){ out.push({id: 'v' + Math.abs(hash(value)).toString(36), label: prettify(value), values: [value], x: Math.min(.97, src.x + .06), y: Math.min(.95, src.y + .12), color: src.color, hidden: false}); }
  else out = out.map(n => n.id === toId ? Object.assign({}, n, {values: [...n.values, value]}) : n);
  return out.filter(n => n.values.length);
}
function hash(s){ let h = 2166136261; for (let i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h | 0; }
// The node rows as a CSV a person can keep: one row per source value.
function toCSV(nodes, attr){
  const q = s => /[",\n]/.test(String(s)) ? '"' + String(s).replace(/"/g, '""') + '"' : String(s);
  return ['source_field,source_value,node,x,y,hidden', ...nodes.flatMap(n => n.values.map(v => [attr, v, n.label, n.x.toFixed(3), n.y.toFixed(3), n.hidden ? 1 : 0].map(q).join(',')))].join('\n') + '\n';
}

// ------------------------------------------------------------------ recipes: a flow in the gallery's shared recipe format
// (semantic-layer/ux/hybrids/README.md: nodes, links, place, draw, size, with, window). New words the format lacks are
// listed in RECIPE_NEEDS: links.seq 'next', order 'visit', place.layout 'map' | 'columns', with.join 'inside'.
const SIZE_OF = {members: 'patients', visits: 'claims', paid: 'paid'}, WEIGHT_OF = {patients: 'members', claims: 'visits', paid: 'paid'};
const RECIPE_NEEDS = ["links.seq: 'next' (a member's next visit at another node)", "order: 'visit' (columns by visit number)", "place.layout: 'map' (the node rows' x, y) and 'columns' (Sankey, alluvial)", "with.join: 'inside' (a chart drawn inside each node)"];
function toRecipe(board){
  const F = fields(board), m = mode(board); if (m === 'empty') return null;
  const r = {nodes: {by: F.attr === 'specialty' ? 'specialty' : 'kind'}, links: F.links ? {via: 'member', seq: 'next'} : null,
    place: {layout: m === 'sankey' || m === 'alluvial' ? 'columns' : 'map'},
    draw: {mark: m === 'dots' ? 'unit' : m === 'sankey' || m === 'alluvial' ? 'band' : F.as === 'payer' && hybridOK('payer', m) ? 'card' : 'dot'}};
  if (F.weight) r.size = SIZE_OF[F.weight];
  if (F.order && F.links) r.order = 'visit';
  if (F.member && F.date) r.window = {by: 'day'};
  const hy = hybrid(board);
  if (hy === 'payer') r.with = [{chart: 'bars', by: 'payer', of: 'paid', join: 'inside'}];
  if (hy === 'strip') r.with = [{chart: 'strip', join: 'path'}];
  return r;
}
// The board a recipe asks for, or {why, fix} when the Flows grammar can't draw it (fix: one change that makes it fit).
function fromRecipe(r){
  if (!r || !r.nodes) return {why: 'A flow starts from nodes: say what they are (nodes.by).', fix: {path: 'nodes.by', value: 'kind'}};
  const by = r.nodes.by; if (by !== 'kind' && by !== 'specialty') return {why: `Flows have node rows for care setting (kind) and specialty, not ${by}.`, fix: {path: 'nodes.by', value: 'kind'}};
  const b = {nodes: [by === 'specialty' ? 'n_specialty' : 'n_setting'], links: [], weight: [], order: [], follow: [], as: []};
  const mark = (r.draw || {}).mark || 'dot';
  if (r.links){ if (r.links.via !== 'member') return {why: 'Flow links follow a member from one visit to the next.', fix: {path: 'links.via', value: 'member'}}; b.links = ['l_next']; }
  if (r.size){ const w = WEIGHT_OF[r.size]; if (!w) return {why: `A flow can be sized by patients, claims or paid, not ${r.size}.`, fix: {path: 'size', value: 'patients'}}; b.weight = ['w_' + w]; }
  if (mark === 'band' && !r.links) return {why: 'Bands are links drawn as wide as their weight; there are no links.', fix: {path: 'links', value: {via: 'member', seq: 'next'}}};
  if (mark === 'band' && !b.weight.length) b.weight = ['w_members'];
  if (r.order === 'visit'){ if (!r.links) return {why: 'Visit order needs links to join one visit to the next.', fix: {path: 'links', value: {via: 'member', seq: 'next'}}}; b.order = ['o_visit']; if (!b.weight.length) b.weight = ['w_members']; }
  if (mark === 'unit'){ if (b.order.length) return {why: 'Dots follow the calendar; visit order lines members up by visit number. Pick one.', fix: {path: 'order', value: null}}; b.follow = r.window ? ['f_member', 'f_date'] : ['f_member']; b.weight = []; }
  for (const w of r.with || []){
    if (w.chart === 'bars' && w.by === 'payer'){ b.as = ['g_payer']; if (!hybridOK('payer', mode(b))) return {why: 'A chart fits inside a node that is a place (map, bubbles, network), not a flow bar or a crowd of dots.', fix: {path: 'draw.mark', value: 'card'}}; }
    else if (w.chart === 'strip'){ b.as = ['g_strip']; if (!hybridOK('strip', mode(b))) return {why: 'The journey strip has a row per member, so it goes with the dots.', fix: {path: 'draw.mark', value: 'unit'}}; }
    else return {why: `Flows draw bars by payer inside nodes, or a journey strip; not ${w.chart}${w.by ? ' by ' + w.by : ''}.`, fix: {path: 'with', value: []}};
  }
  if (mark === 'card' && !b.as.length){ b.as = ['g_payer']; if (b.links.length && b.weight.length) b.weight = []; }
  return {board: b};
}

const FlowCore = {toRecipe, fromRecipe, RECIPE_NEEDS, HYBRID_NAME, hybridOK, hybrid, breakdown, stripOrder, RANK, membersAtStep, membersOnStep, PRESETS, preset, MODES, MODE_NAME, fields, mode, recipe, visits, graph, steps, membersAt, membersOn, whereAt, span, merge, split, moveValue, toCSV, valueOf, prettify, DAY, t};
if (typeof module !== 'undefined' && module.exports) module.exports = FlowCore;
root.FlowCore = FlowCore;
})(typeof window !== 'undefined' ? window : globalThis);
