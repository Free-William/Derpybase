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
  // ER triage zones: where the synthetic journeys data (journeys/journeys.json) puts a patient. Same node-row shape, so a
  // zone can be dragged, merged or hidden like a care setting. Positions are triage.js's map, as fractions of its 1000 x 560.
  triage: {label: 'ER triage zones', source: 'journeys', nodes: [
    {id: 'home', label: 'Home', values: ['home'], x: 0.088, y: 0.536, color: '#8a8a80', group: 'community'},
    {id: 'amb', label: 'Ambulance', values: ['amb'], x: 0.238, y: 0.193, color: '#6b5fd6', group: 'ways'},
    {id: 'walk', label: 'Walk-in', values: ['walk'], x: 0.238, y: 0.379, color: '#6b5fd6', group: 'ways'},
    {id: 'uc', label: 'Urgent care', values: ['uc'], x: 0.238, y: 0.616, color: '#6b5fd6', group: 'ways'},
    {id: 'clinic', label: 'Clinic appointment', values: ['clinic'], x: 0.238, y: 0.839, color: '#6b5fd6', group: 'ways'},
    {id: 'door', label: 'Door and triage', values: ['door'], x: 0.362, y: 0.357, color: '#d9583a', group: 'er'},
    {id: 'wait', label: 'Waiting room', values: ['wait'], x: 0.420, y: 0.723, color: '#d9583a', group: 'er'},
    {id: 'treat', label: 'Treatment bays', values: ['treat'], x: 0.512, y: 0.396, color: '#d9583a', group: 'er'},
    {id: 'tests', label: 'Imaging and labs', values: ['tests'], x: 0.592, y: 0.171, color: '#d9583a', group: 'er'},
    {id: 'board', label: 'Boarding', values: ['board'], x: 0.596, y: 0.732, color: '#d9583a', group: 'er'},
    {id: 'icu', label: 'ICU', values: ['icu'], x: 0.732, y: 0.221, color: '#4b3fd1', group: 'hosp'},
    {id: 'ward', label: 'Ward', values: ['ward'], x: 0.732, y: 0.491, color: '#4b3fd1', group: 'hosp'},
    {id: 'obs', label: 'Observation', values: ['obs'], x: 0.732, y: 0.812, color: '#4b3fd1', group: 'hosp'},
    {id: 'xfer', label: 'Another hospital', values: ['xfer'], x: 0.905, y: 0.211, color: '#a08a3a', group: 'lower'},
    {id: 'snf', label: 'Nursing facility', values: ['snf'], x: 0.905, y: 0.589, color: '#a08a3a', group: 'lower'},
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
// Pieces live on rails (the snap board's sentence): nodes, links, weight, order, follow, as, and the journeys rails
// clock, colour, sizeby, show (see JOURNEY below).
const MODES = ['map', 'bubbles', 'network', 'sankey', 'alluvial', 'dots', 'journeys'];
const MODE_NAME = {map: 'Map', bubbles: 'Bubbles', network: 'Network', sankey: 'Sankey', alluvial: 'Alluvial', dots: 'Dots', journeys: 'Journeys'};
// Journeys: every member a dot that follows their own path through the nodes on a clock, coloured and sized by a field,
// with KPI tiles and a finale. Each piece is a word of the board: the clock (aligned: each member's own clock starts at
// their first contact; week: the calendar, so daily rhythms show), colour by, size by, KPIs on or off, and the finale.
// Two data sources: 'triage' is the synthetic journeys scenario (journeys/journeys.json, zones = ER triage zones) and
// 'claims' is Studio's own visits, where the zones are care settings. SUPPORT says which fields each source carries.
const JOURNEY = {
  clock: {c_aligned: 'aligned', c_week: 'week'},
  colour: {k_status: 'status', k_esi: 'esi', k_channel: 'channel', k_payer: 'payer', k_here: 'here'},
  size: {s_none: 'none', s_cost: 'cost', s_visits: 'visits'},
  show: {p_kpis: 'kpis', x_finale: 'finale'},
  SUPPORT: {triage: {colour: ['status', 'esi', 'channel', 'payer'], size: ['none', 'cost']}, claims: {colour: ['payer', 'here'], size: ['none', 'cost', 'visits']}},
  DEFAULT: {triage: {colour: 'status', size: 'cost'}, claims: {colour: 'payer', size: 'cost'}},
};
const jPiece = (rail, word) => Object.keys(JOURNEY[rail]).find(k => JOURNEY[rail][k] === word);
const journeySource = board => ((board || {}).nodes || [])[0] === 'n_triage' ? 'triage' : 'claims';
function fields(board){
  const b = board || {}, has = r => (b[r] || []).length > 0;
  const nodes = (b.nodes || [])[0] || null, one = r => ((b[r] || [])[0] || '');
  const show = (b.show || []).map(p => JOURNEY.show[p]);
  // triage zones only ever draw journeys, so they carry the first-contact clock even if none is snapped
  const clock = JOURNEY.clock[one('clock')] || (nodes === 'n_triage' ? 'aligned' : null);
  return {nodes, attr: nodes === 'n_triage' ? 'triage' : nodes === 'n_specialty' ? 'specialty' : nodes ? 'bill_kind' : null,
    clock, colour: JOURNEY.colour[one('colour')] || null, sizeby: JOURNEY.size[one('sizeby')] || null, kpis: show.includes('kpis'), finale: show.includes('finale'),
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
  if (F.clock) return 'journeys';
  if (F.member) return 'dots';
  if (F.order && F.links) return 'alluvial';
  if (F.links && F.weight) return 'sankey';
  if (F.links) return 'network';
  if (F.weight) return 'bubbles';
  return 'map';
}
// The smallest board that draws a mode, keeping the node piece and weight the person already chose.
function journeyRecipe(board){
  const F = fields(board), src = journeySource(board), n = F.nodes || 'n_setting', S = JOURNEY.SUPPORT[src], D = JOURNEY.DEFAULT[src];
  const colour = F.colour && S.colour.includes(F.colour) ? F.colour : D.colour, size = F.sizeby && S.size.includes(F.sizeby) ? F.sizeby : D.size;
  const shown = ((board || {}).show || []).slice();
  return {nodes: [n], clock: [jPiece('clock', F.clock || 'aligned')], colour: [jPiece('colour', colour)], sizeby: [jPiece('size', size)],
    show: shown.length ? shown : ['p_kpis', 'x_finale']};
}
function recipe(m, board){
  // the triage zones only draw journeys, so any other mode starts from the care settings
  const F = fields(board), n = F.nodes && F.nodes !== 'n_triage' ? F.nodes : 'n_setting', w = 'w_' + (F.weight || 'members');
  const r = {map: {nodes: [n]}, bubbles: {nodes: [n], weight: [w]}, network: {nodes: [n], links: ['l_next']},
    sankey: {nodes: [n], links: ['l_next'], weight: [w]}, alluvial: {nodes: [n], links: ['l_next'], weight: [w], order: ['o_visit']},
    dots: {nodes: [n], links: ['l_next'], follow: ['f_member', 'f_date']},
    // journeys keep the node piece, and the clock, colour, size and panels the person already chose when they fit its source
    journeys: journeyRecipe(board)}[m];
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

// ------------------------------------------------------------------ journeys: the visits as DotFlow items
// One item per member: a path of [node, minutes since their first visit], with 'unseen' before it (the store records
// claims, not where people are before their first), and two linear series that accrue across each visit (paid so far in
// dollars, visits so far) plus a step series of where they are. `start` is the member's first visit on the shared calendar,
// in minutes from the first claim in view, so the calendar clock can put every member back on real time.
function journeyItems(V, payerName){
  const sp = span(V); if (!sp) return {items: [], span: null, horizon: 0, wallHorizon: 0};
  const MIN = 60000, items = []; let horizon = 0;
  for (const m of Object.keys(V.byMember).sort()){
    const vs = V.byMember[m], t0 = t(vs[0].start), at = d => (t(d) - t0) / MIN;
    const path = [['unseen', -60]], paid = [[-60, 0]], seen = [[-60, 0]], here = [[-60, 'unseen']];
    let cum = 0, nv = 0;
    vs.forEach((v, i) => {
      const a = at(v.start), nx = vs[i + 1], b = Math.max(a, Math.min(at(v.end) + 1440, nx ? at(nx.start) : Infinity));
      path.push([v.node, a]); here.push([a, v.node]);
      paid.push([a, cum]); cum += v.paid / 100; paid.push([b, cum]);
      seen.push([a, nv]); nv++; seen.push([b, nv]);
    });
    const end = paid[paid.length - 1][0]; horizon = Math.max(horizon, end);
    items.push({id: m, start: (t0 - sp.t0) / MIN, path, a: {payer: V.payerOf[m], visits: vs.length, moves: vs.filter((v, i) => i && !v.cut).length, first: vs[0].node, paid_total: cum, claims: vs.reduce((s, v) => s + v.claims, 0)},
      s: {allowed: paid, visits: seen, here}});
  }
  return {items, span: sp, horizon: Math.ceil(horizon + 1440), wallHorizon: Math.ceil((sp.t1 - sp.t0) / MIN + 1440)};
}

// ------------------------------------------------------------------ node edits (each returns new rows; the old rows are kept by the caller for undo)
// Project only the node column. A hidden visit breaks adjacency even when both
// neighbours would have the same node. Never return member or claim identifiers.
// Both IDs must refer to visible nodes in the map used to build V.
function mergePreview(V, from, into){
  if (!V || !V.byMember || from === into) return null;
  const examples = new Map(), positions = new Map();
  let common = null;
  let lost = 0;
  for (const visits of Object.values(V.byMember)){
    let previous;
    for (const v of visits){
      if (v.node === from || v.node === into){
        const ordinal = v.i + 1;
        if (!examples.has(v.node)) examples.set(v.node, {original: v.node, projected: into, ordinal});
        // Prefer the earliest shared position so visit number cannot give away the answer.
        if (positions.has(ordinal) && positions.get(ordinal) !== v.node) common = Math.min(common ?? Infinity, ordinal);
        positions.set(ordinal, v.node);
        if (!v.cut && previous !== v.node && (previous === from || previous === into)) lost++;
      }
      previous = v.node;
    }
  }
  if (common != null) examples.forEach(v => v.ordinal = common);
  return {lost, pair: examples.size === 2 ? [examples.get(from), examples.get(into)] : []};
}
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
const RECIPE_NEEDS_JOURNEYS = ["draw.mark: 'journey' (every member a dot on their own path, on a clock)", "nodes.by: 'triage' (the ER triage zones of the synthetic journeys data)", "window.by: 'first_contact' | 'week' (each member's own clock, or the calendar)", "encode: {color, size} (what colours and sizes a dot)", "with.chart: 'kpis' (tiles) and 'heat' (the finale heat strip)"];
const RECIPE_NEEDS = [].concat(["links.seq: 'next' (a member's next visit at another node)", "order: 'visit' (columns by visit number)", "place.layout: 'map' (the node rows' x, y) and 'columns' (Sankey, alluvial)", "with.join: 'inside' (a chart drawn inside each node)"], RECIPE_NEEDS_JOURNEYS);
function toRecipe(board){
  const F = fields(board), m = mode(board); if (m === 'empty') return null;
  if (m === 'journeys'){
    const src = journeySource(board), r = {nodes: {by: F.attr === 'triage' ? 'triage' : F.attr === 'specialty' ? 'specialty' : 'kind'}, links: null, place: {layout: 'map'}, draw: {mark: 'journey'},
      window: {by: F.clock === 'week' ? 'week' : 'first_contact'}, encode: {color: F.colour || JOURNEY.DEFAULT[src].colour, size: F.sizeby || JOURNEY.DEFAULT[src].size}};
    const w = []; if (F.kpis) w.push({chart: 'kpis'}); if (F.finale) w.push({chart: 'heat', join: 'finale'}); if (w.length) r.with = w;
    return r;
  }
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
// A journeys recipe: nodes.by (triage | kind | specialty), draw.mark 'journey', window.by (first_contact | week),
// encode {color, size}, with [{chart: 'kpis'}, {chart: 'heat', join: 'finale'}].
function journeyFromRecipe(r){
  const by = r.nodes.by, mark = (r.draw || {}).mark || 'journey';
  if (by !== 'triage' && by !== 'kind' && by !== 'specialty') return {why: `Journeys follow members through care settings (kind), specialties, or the ER triage zones, not ${by}.`, fix: {path: 'nodes.by', value: 'kind'}};
  if (mark !== 'journey') return {why: 'Triage zones, a clock and encodings draw journeys: every member a dot on their own path. Other marks are for the other flows.', fix: {path: 'draw.mark', value: 'journey'}};
  if (r.links) return {why: 'Journeys follow each member’s own path on a clock, so they carry no links of their own. Links are for a network, a Sankey or an alluvial chart.', fix: {path: 'links', value: null}};
  if (r.order) return {why: 'Journeys follow a clock; visit order lines members up by visit number. Pick one.', fix: {path: 'order', value: null}};
  if (r.size) return {why: 'A journey’s dot is sized by encode.size (cost, visits), not by a weight on the nodes.', fix: {path: 'size', value: null}};
  const src = by === 'triage' ? 'triage' : 'claims', S = JOURNEY.SUPPORT[src], D = JOURNEY.DEFAULT[src], E = r.encode || {};
  const b = {nodes: [by === 'triage' ? 'n_triage' : by === 'specialty' ? 'n_specialty' : 'n_setting'], links: [], weight: [], order: [], follow: [], as: [], clock: [], colour: [], sizeby: [], show: []};
  const wb = (r.window || {}).by || 'first_contact';
  if (wb !== 'week' && wb !== 'first_contact') return {why: `A journeys clock is each member’s own (first_contact) or the calendar (week), not ${wb}.`, fix: {path: 'window.by', value: 'first_contact'}};
  b.clock = [jPiece('clock', wb === 'week' ? 'week' : 'aligned')];
  const color = E.color || D.colour, size = E.size || D.size;
  if (!jPiece('colour', color)) return {why: `A journey can be coloured by ${Object.values(JOURNEY.colour).join(', ')}, not ${color}.`, fix: {path: 'encode.color', value: D.colour}};
  if (!S.colour.includes(color)) return {why: `${src === 'triage' ? 'The triage scenario' : 'Claims'} carry no ${color} to colour by: they carry ${S.colour.join(', ')}.`, fix: {path: 'encode.color', value: D.colour}};
  if (!jPiece('size', size)) return {why: `A journey can be sized by ${Object.values(JOURNEY.size).join(', ')}, not ${size}.`, fix: {path: 'encode.size', value: D.size}};
  if (!S.size.includes(size)) return {why: `${src === 'triage' ? 'The triage scenario' : 'Claims'} carry no ${size} to size by: they carry ${S.size.join(', ')}.`, fix: {path: 'encode.size', value: D.size}};
  b.colour = [jPiece('colour', color)]; b.sizeby = [jPiece('size', size)];
  for (const w of r.with || []){
    if (w.chart === 'kpis') b.show.push('p_kpis'); else if (w.chart === 'heat') b.show.push('x_finale');
    else return {why: `Journeys show KPI tiles (kpis) and a finale heat strip (heat), not ${w.chart}.`, fix: {path: 'with', value: []}};
  }
  return {board: b};
}
// The board a recipe asks for, or {why, fix} when the Flows grammar can't draw it (fix: one change that makes it fit).
function fromRecipe(r){
  if (r && r.nodes && (((r.draw || {}).mark === 'journey') || r.encode || (r.window && (r.window.by === 'week' || r.window.by === 'first_contact')) || r.nodes.by === 'triage')) return journeyFromRecipe(r);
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

// ------------------------------------------------------------------ the words of a recipe, per mode (for whatever routes a typed ask)
// Each word is one recipe path and value, the modes it belongs to, and phrases that ask for it. wordsFor(mode) lists a
// mode's words (no argument: all of them); recipeFromWords(text) is a small reference matcher over `says`, so an ask like
// "patients moving through ER triage over a week, coloured by acuity" becomes a recipe. fromRecipe still has the last word.
const ALL_MODES = MODES.slice(), NO_J = MODES.filter(m => m !== 'journeys');
const WORDS = [
  {path: 'nodes.by', value: 'kind', modes: ALL_MODES, says: ['care setting', 'care settings', 'setting', 'bill kind']},
  {path: 'nodes.by', value: 'specialty', modes: ALL_MODES, says: ['specialty', 'specialties', 'provider type']},
  {path: 'nodes.by', value: 'triage', modes: ['journeys'], says: ['triage', 'er', 'emergency department', 'emergency room', 'ed arrivals']},
  {path: 'links', value: {via: 'member', seq: 'next'}, modes: ['network', 'sankey', 'alluvial', 'dots'], says: ['moves between', 'who goes where', 'next visit', 'transitions']},
  {path: 'size', value: 'patients', modes: ['bubbles', 'sankey', 'alluvial'], says: ['by patients', 'by members', 'how many people']},
  {path: 'size', value: 'claims', modes: ['bubbles', 'sankey', 'alluvial'], says: ['by visits', 'by claims']},
  {path: 'size', value: 'paid', modes: ['bubbles', 'sankey', 'alluvial'], says: ['by paid', 'by spend', 'by cost']},
  {path: 'order', value: 'visit', modes: ['alluvial'], says: ['visit order', '1st visit', 'step by step', 'unroll']},
  {path: 'draw.mark', value: 'unit', modes: ['dots'], says: ['dots', 'one dot per']},
  {path: 'window.by', value: 'day', modes: ['dots'], says: ['moving over time', 'day by day']},
  {path: 'draw.mark', value: 'journey', modes: ['journeys'], says: ['journey', 'journeys', 'moving through', 'patients moving', 'follow patients', 'pathways']},
  {path: 'window.by', value: 'week', modes: ['journeys'], says: ['over a week', 'calendar week', 'calendar', 'weekly', 'hour by hour', 'week']},
  {path: 'window.by', value: 'first_contact', modes: ['journeys'], says: ['from first contact', 'since first contact', 'aligned', 'thirty days', '30 days']},
  {path: 'encode.color', value: 'esi', modes: ['journeys'], says: ['acuity', 'esi', 'severity', 'urgency']},
  {path: 'encode.color', value: 'status', modes: ['journeys'], says: ['status', 'on track', 'delayed']},
  {path: 'encode.color', value: 'channel', modes: ['journeys'], says: ['way in', 'arrival mode', 'how they arrived']},
  {path: 'encode.color', value: 'payer', modes: ['journeys'], says: ['payer', 'insurer', 'coverage']},
  {path: 'encode.color', value: 'here', modes: ['journeys'], says: ['where they are', 'where now', 'setting now']},
  {path: 'encode.size', value: 'cost', modes: ['journeys'], says: ['sized by cost', 'size by cost', 'sized by spend', 'allowed so far', 'paid so far']},
  {path: 'encode.size', value: 'visits', modes: ['journeys'], says: ['sized by visits', 'visits so far']},
  {path: 'with', value: {chart: 'kpis'}, modes: ['journeys'], says: ['kpi', 'kpis', 'tiles', 'headline numbers']},
  {path: 'with', value: {chart: 'heat', join: 'finale'}, modes: ['journeys'], says: ['heat strip', 'heatmap', 'heat map', 'busiest hours', 'finale']},
  {path: 'with', value: {chart: 'bars', by: 'payer', of: 'paid', join: 'inside'}, modes: ['map', 'bubbles', 'network'], says: ['paid by payer', 'bars inside']},
  {path: 'with', value: {chart: 'strip', join: 'path'}, modes: ['dots'], says: ['journey strip', 'strip']},
];
function wordsFor(mode){ return WORDS.filter(w => !mode || w.modes.includes(mode)).map(w => Object.assign({}, w, {modes: w.modes.slice(), says: w.says.slice()})); }
function recipeFromWords(text){
  const q = ' ' + String(text || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ') + ' ';
  const hits = WORDS.map(w => ({w, n: Math.max(0, ...w.says.map(p => q.includes(' ' + p + ' ') ? p.length : 0))})).filter(h => h.n);
  // the mode is the one whose words matched most; ties go to journeys (it has the most words of its own)
  const score = {}; hits.forEach(h => h.w.modes.forEach(m => score[m] = (score[m] || 0) + (h.w.modes.length < 4 ? 1 : .01)));
  const mode = Object.keys(score).sort((a, b) => score[b] - score[a] || (b === 'journeys') - (a === 'journeys'))[0]; if (!mode) return null;
  const r = {nodes: {by: 'kind'}}, put = (path, v) => { const ks = path.split('.'); let o = r; ks.slice(0, -1).forEach(k => o = o[k] = o[k] || {}); const k = ks[ks.length - 1];
    if (k === 'with') (o.with = o.with || []).push(v); else o[k] = v; };
  hits.filter(h => h.w.modes.includes(mode)).sort((a, b) => b.n - a.n).forEach(h => { const ks = h.w.path; if (ks !== 'with' && ks.split('.').reduce((o, k) => o && o[k], r) !== undefined && ks !== 'nodes.by') return; put(ks, h.w.value); });
  if (mode === 'journeys') r.draw = Object.assign({mark: 'journey'}, r.draw);
  return r;
}
const FlowCore = {wordsFor, recipeFromWords, JOURNEY, journeySource, journeyItems, toRecipe, fromRecipe, RECIPE_NEEDS, HYBRID_NAME, hybridOK, hybrid, breakdown, stripOrder, RANK, membersAtStep, membersOnStep, PRESETS, preset, MODES, MODE_NAME, fields, mode, recipe, visits, graph, steps, membersAt, membersOn, whereAt, span, mergePreview, merge, split, moveValue, toCSV, valueOf, prettify, DAY, t};
if (typeof module !== 'undefined' && module.exports) module.exports = FlowCore;
root.FlowCore = FlowCore;
})(typeof window !== 'undefined' ? window : globalThis);
