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
if (typeof state === 'undefined' || !window.FlowCore || !window.FlowView || !window.SnapKit) return;
const C = window.FlowCore, NS = 'http://www.w3.org/2000/svg';
const FL = window.FLOWS = {
  nodes: {bill_kind: C.preset('bill_kind'), specialty: C.preset('specialty'), triage: C.preset('triage')},
  hist: [], board: {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']},
  T: null, playing: false, speed: 1, K: 5,
};
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const W8 = {members: {name: 'Members', unit: 'members', meas: 'claim_events'}, visits: {name: 'Visits', unit: 'visits', meas: 'claim_events'}, paid: {name: 'Paid', unit: 'paid', meas: 'paid'}};
const fmtW = (kind, v) => kind === 'paid' ? fmt('paid', v) : fmtN.format(v) + ' ' + W8[kind].unit.replace(/s$/, v === 1 ? '' : 's');
const plural = (n, w) => `${fmtN.format(n)} ${w}${n === 1 ? '' : 's'}`;
const ATTR_NAME = {bill_kind: 'Care setting', specialty: 'Specialty group', triage: 'ER triage zones'};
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
  const out = {F, m, attr, nodes, kind, P, V, keep, nAll: all.length, nRows: rows.length, movers, T: 'T' in o ? o.T : FL.T, cutoff: state.cutoff, src: P.src, E: STUDIO_ENV};
  out.G = C.graph(V, kind);
  if (m === 'alluvial') out.S = C.steps(V, kind, FL.K);
  out.hy = C.hybrid(board);
  if (out.hy === 'payer') out.B = C.breakdown(V);
  return out;
}

// ------------------------------------------------------------------ the drawing lives in view.js (FlowView), shared with the BI plugins
// Studio's environment: its formats, payer colours, the dashboard focus, and what a pick means through Studio's key sets.
const V_ = window.FlowView;
const STUDIO_ENV = {money: c => fmt('paid', c), payers: ['BB', 'HW', 'EC'], payerColor: p => SRC_COL[p], payerName: p => SRC_NAME[p],
  focus: () => state.dashFocus, memberSet: (attr, v) => FL.memberSet(attr, v)};
const {PAD, posOf, bentLink, bandPath, bez, seats, occR, pickOf, fmtK, glyphMax} = V_;
const PAYERS = STUDIO_ENV.payers;
const layout = V_.layout, staticSVG = V_.staticSVG, glyphsSVG = V_.glyphsSVG, stripSVG = V_.stripSVG, dotsAt = V_.dotsAt, labelsSVG = V_.labelsSVG;
const nodeTitle = V_.nodeTitle, linkTitle = V_.linkTitle, memberTitle = V_.memberTitle, litOf = V_.litOf, litMembers = V_.litMembers;
FL.glyphsSVG = glyphsSVG; FL.stripSVG = stripSVG;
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
const HUE = {clock: '#0e7490', colour: '#be185d', size: '#a16207', show: '#6d28d9', as: '#b4236b', node: '#4b3fd1', link: '#2a86c7', weight: '#c2410c', order: '#7a4fb0', who: '#3d7d6a', when: '#3d7d6a'};
const PIECES = {
  n_setting: {label: 'Care setting', rail: 'nodes', teeth: ['node'], hue: HUE.node, tip: 'Nodes: Office, Emergency, Hospital stay … (from Bill kind)'},
  n_specialty: {label: 'Specialty group', rail: 'nodes', teeth: ['node'], hue: HUE.node, tip: 'Nodes: Primary care, Emergency, Hospital … (from the billing provider’s specialty)'},
  n_triage: {label: 'ER triage zones', rail: 'nodes', teeth: ['node'], hue: HUE.node, tip: 'Nodes: Home, Ambulance, Door and triage, Treatment bays, Ward … (the synthetic journeys scenario, a second data source)'},
  l_next: {label: 'Next visit', rail: 'links', teeth: ['node'], hue: HUE.link, tip: 'Links: from one visit to the member’s next visit at another node'},
  w_members: {label: 'Members', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: distinct members'},
  w_visits: {label: 'Visits', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: visits at a node, moves along a link'},
  w_paid: {label: 'Paid', rail: 'weight', teeth: ['node'], hue: HUE.weight, tip: 'Weight: settled paid amount'},
  o_visit: {label: 'Visit order', rail: 'order', teeth: ['node', 'link'], hue: HUE.order, tip: 'Order: 1st visit, 2nd visit … as columns'},
  f_member: {label: 'Member', rail: 'follow', teeth: ['node'], hue: HUE.who, tip: 'Entity: one dot per member'},
  f_date: {label: 'Service date', rail: 'follow', teeth: ['node', 'who'], hue: HUE.when, tip: 'Time: the dots move on the calendar'},
  c_aligned: {label: 'From first contact', rail: 'clock', teeth: ['node'], hue: HUE.clock, tip: 'Journeys clock: every member’s own clock starts at their first contact (first claim in claims), so journeys line up'},
  c_week: {label: 'Calendar week', rail: 'clock', teeth: ['node'], hue: HUE.clock, tip: 'Journeys clock: everyone on real dates (the week as it happened for the triage scenario), so daily rhythms show'},
  k_status: {label: 'Status now', rail: 'colour', teeth: ['clock'], hue: HUE.colour, tip: 'Colour by: on track, delayed, stepped down early, danger (triage scenario)'},
  k_esi: {label: 'Acuity (ESI)', rail: 'colour', teeth: ['clock'], hue: HUE.colour, tip: 'Colour by: Emergency Severity Index from triage (triage scenario)'},
  k_channel: {label: 'Way in', rail: 'colour', teeth: ['clock'], hue: HUE.colour, tip: 'Colour by: ambulance, walk-in, urgent care, clinic, nursing facility (triage scenario)'},
  k_payer: {label: 'Payer', rail: 'colour', teeth: ['clock'], hue: HUE.colour, tip: 'Colour by: the payer of the member’s first visit (triage scenario and claims)'},
  k_here: {label: 'Where now', rail: 'colour', teeth: ['clock'], hue: HUE.colour, tip: 'Colour by: the node of the member’s latest visit, which changes as they move (claims)'},
  s_none: {label: 'Same size', rail: 'sizeby', teeth: ['clock'], hue: HUE.size, tip: 'Size by: every dot the same'},
  s_cost: {label: 'Cost so far', rail: 'sizeby', teeth: ['clock'], hue: HUE.size, tip: 'Size by: allowed (triage scenario) or settled paid (claims) accrued so far'},
  s_visits: {label: 'Visits so far', rail: 'sizeby', teeth: ['clock'], hue: HUE.size, tip: 'Size by: visits so far (claims)'},
  p_kpis: {label: 'KPI tiles', rail: 'show', teeth: ['clock'], hue: HUE.show, tip: 'Shows: headline numbers above the map that follow the clock'},
  x_finale: {label: 'Finale', rail: 'show', teeth: ['clock'], hue: HUE.show, tip: 'Shows: at the end of the clock, a card: the week as heat strips (calendar), how each way in went (first contact), visits by setting and period (claims)'},
  g_payer: {label: 'Paid by payer', rail: 'as', teeth: ['node'], hue: HUE.as, tip: 'Hybrid: each node drawn as a small chart of paid by payer, one scale for every node'},
  g_strip: {label: 'Journey strip', rail: 'as', teeth: ['who'], hue: HUE.as, tip: 'Hybrid: every member’s visits on a calendar strip under the dots; pick a row or a dot and the other lights up'},
};
const has = (st, r, id) => (st[r] || []).includes(id);
function fit(id, rail, st){
  const nm = id2 => PIECES[id2].label;
  const JR = ['clock', 'colour', 'sizeby', 'show'], PLAIN = ['links', 'weight', 'order', 'follow', 'as'], jOn = C.fields(st).clock, mixed = PLAIN.filter(r => (st[r] || []).length);
  const clearJ = s => JR.forEach(r => s[r] = []), clearPlain = s => PLAIN.forEach(r => s[r] = []);
  if (rail === 'nodes' && id === 'n_triage' && mixed.length) return {ok: false, plain: 'The triage zones come from the journeys scenario, which draws journeys: patients on their own paths, on a clock. Links, weights, visit order, dots and hybrids belong to the claims flows. Clear them to draw the triage journeys.', why: 'triage zones draw journeys only', clashes: mixed.flatMap(r => st[r]),
    fixes: [{label: 'Draw the triage journeys (take those fields off)', apply: s => { clearPlain(s); s.nodes = ['n_triage']; }}]};
  if (rail === 'nodes') return {ok: true, forecast: id === 'n_triage' ? 'draws the triage scenario’s patients as journeys' : (st.nodes || []).length ? `swaps the nodes; the fields stay on` : 'draws the nodes on the map'};
  if (JR.includes(rail)){
    const src = C.journeySource(st), S = C.JOURNEY.SUPPORT[src], word = C.JOURNEY[rail === 'sizeby' ? 'size' : rail][id], D = C.JOURNEY.DEFAULT[src];
    if (!(st.nodes || []).length) return {ok: false, plain: 'Journeys follow members through nodes. Snap in what the nodes are first: care settings, or the ER triage zones.', why: `${nm(id)} attaches to a journey, and the board has no nodes.`, clashes: [],
      fixes: [{label: 'Snap in Care setting and a clock, then this', apply: s => { s.nodes = ['n_setting']; s.clock = ['c_aligned']; if (rail !== 'clock') s[rail] = [id]; else s.clock = [id]; }}, {label: 'Snap in the ER triage zones, then this', apply: s => { s.nodes = ['n_triage']; if (rail !== 'clock') s[rail] = [id]; else s.clock = [id]; }}]};
    if (mixed.length) return {ok: false, plain: `Journeys follow each member on a clock of their own, so links, weights, visit order, dots and hybrids have nothing to add. ${nm(id)} belongs to a journey: take those fields off to draw one.`, why: 'journeys carry their own path, so the other fields clash', clashes: mixed.flatMap(r => st[r]),
      fixes: [{label: 'Draw journeys (take those fields off)', apply: s => { clearPlain(s); if (rail !== 'clock') s.clock = (s.clock || []).length ? s.clock : ['c_aligned']; s[rail] = [id]; }}]};
    if (rail !== 'clock' && !jOn) return {ok: false, plain: `${nm(id)} colours, sizes or adds to a journey, and a journey needs a clock. Snap in From first contact or Calendar week too.`, why: 'no clock on the board', clashes: [],
      fixes: [{label: 'Snap in From first contact and this', apply: s => { s.clock = ['c_aligned']; s[rail] = rail === 'show' ? uniq([...(s.show || []), id]) : [id]; }}]};
    if ((rail === 'colour' || rail === 'sizeby') && !S[rail === 'colour' ? 'colour' : 'size'].includes(word)){
      const other = src === 'triage' ? 'claims' : 'triage', what = rail === 'colour' ? 'colour' : 'size', have = S[what];
      return {ok: false, plain: `${src === 'triage' ? 'The triage scenario' : 'Claims'} carry no ${word} to ${what} by. ${src === 'triage' ? 'It has' : 'They have'}: ${have.join(', ')}. ${nm(id)} is a field of the ${other === 'claims' ? 'claims' : 'triage scenario'}.`, why: `${word} is not in this data source`, clashes: st.nodes.slice(),
        fixes: [{label: `Use ${have[0]} instead`, apply: s => { const tab = C.JOURNEY[what]; s[rail] = [Object.keys(tab).find(k => tab[k] === have[0])]; }},
          {label: other === 'triage' ? 'Switch to the ER triage zones' : 'Switch to Care setting', apply: s => { s.nodes = [other === 'triage' ? 'n_triage' : 'n_setting']; s[rail] = [id]; }}]};
    }
    return {ok: true, forecast: rail === 'clock' ? 'follows each member on this clock' : rail === 'show' ? (word === 'kpis' ? 'puts headline numbers over the map' : 'shows a card at the end of the clock') : `${rail === 'colour' ? 'colours' : 'sizes'} the dots by ${word}`};
  }
  if (jOn && PLAIN.includes(rail)) return {ok: false, plain: `The board draws journeys, which follow each member on a clock of their own, so ${nm(id)} has nothing to add. To draw ${id === 'f_member' || id === 'f_date' ? 'the plain dots' : 'this'}, take the journey off.`, why: 'journeys carry their own clock and path', clashes: (st.clock || []).slice(),
    fixes: [{label: `Take the journey off and snap in ${nm(id)}`, apply: s => { clearJ(s); if (s.nodes && s.nodes[0] === 'n_triage') s.nodes = ['n_setting']; if (id === 'o_visit' && !(s.links || []).length) s.links = ['l_next']; if (id === 'f_date'){ s.follow = ['f_member', 'f_date']; if (!(s.links || []).length) s.links = ['l_next']; } else s[rail] = rail === 'follow' ? uniq([...(s.follow || []), id]) : [id]; }}]};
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
  if (!(st.nodes || []).length){ ['links', 'weight', 'order', 'follow', 'clock', 'colour', 'sizeby', 'show'].forEach(r => st[r] = []); return; }
  // journeys: a colour, size or panel needs a clock, and only the fields the data source carries stay on
  { const F = C.fields(st), S = C.JOURNEY.SUPPORT[C.journeySource(st)];
    if (!F.clock){ ['colour', 'sizeby', 'show'].forEach(r => st[r] = []); }
    else { const out = [];
      if (F.colour && !S.colour.includes(F.colour)){ out.push(PIECES[st.colour[0]].label); st.colour = []; }
      if (F.sizeby && !S.size.includes(F.sizeby)){ out.push(PIECES[st.sizeby[0]].label); st.sizeby = []; }
      if (out.length) FL.jOff = out.join(' and '); } }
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
      <div class="fl-acts"><button type="button" class="chipbtn" data-flpreview>Preview a merge ↓</button><button class="chipbtn" data-flpin title="Add this flow to the Dashboard, where it cross-filters the other tiles">📌 Pin to dashboard</button></div></div>
    <div class="fl-main"><div class="fl-side"><div class="fl-board"></div><aside class="fl-rows" aria-label="Node rows"></aside></div>
      <div class="fl-stagecol"><div class="fl-modes" role="group" aria-label="What the fields draw"></div><div class="fl-note" aria-live="polite"></div>
      <div class="fl-journeys" hidden></div><div class="fl-canvas"><svg class="fl-svg" role="img"></svg><div class="fl-time" hidden></div><div class="fl-legend"></div></div><div class="fl-strip" hidden></div>
      <div class="fl-linked"><h3>Linked charts <span class="small">pick a node, a band or a dot and these keep only those members; click a bar and the flow does the same</span></h3><div class="fl-ltiles"></div></div></div></div>
    <details class="fl-receipt"><summary>How this is drawn</summary><div></div></details>
    <div class="fl-tip" role="tooltip"></div><div class="dsl-sr" aria-live="polite" id="fllive"></div></div>`;
  VIEW.svg = host.querySelector('.fl-canvas svg'); VIEW.stage = new Stage(VIEW.svg);
  VIEW.board = SnapKit.board(host.querySelector('.fl-board'), {
    name: 'Flow board', slots: [{id: 'node', label: 'nodes'}, {id: 'link', label: 'links'}, {id: 'who', label: 'an entity'}, {id: 'clock', label: 'a clock'}], keyLabel: 'Teeth: what a piece needs',
    rails: [{id: 'nodes', kw: 'Draw', what: 'nodes', kind: 'socket', max: 1, empty: 'what are the nodes?'},
      {id: 'links', kw: 'linked by', what: 'links', kind: 'tab', max: 1, empty: 'add links for a network'},
      {id: 'weight', kw: 'sized by', what: 'weight', kind: 'tab', max: 1, empty: 'add a weight for bands or bubbles'},
      {id: 'order', kw: 'in order of', what: 'visits as columns', kind: 'tab', max: 1, empty: 'visit order unrolls loops'},
      {id: 'follow', kw: 'following', what: 'members over time', kind: 'tab', max: 2, empty: 'members make dots'},
      {id: 'as', kw: 'drawn with', what: 'a second chart', kind: 'tab', max: 1, empty: 'hybrids: a chart in each node, or a journey strip'},
      {id: 'clock', kw: 'on a clock', what: 'journeys', kind: 'tab', max: 1, empty: 'a clock makes journeys: dots on each member’s own path'},
      {id: 'colour', kw: 'coloured by', what: 'a field', kind: 'tab', max: 1, empty: 'journeys: acuity, status, payer …'},
      {id: 'sizeby', kw: 'sized by', what: 'a field', kind: 'tab', max: 1, empty: 'journeys: cost or visits so far'},
      {id: 'show', kw: 'showing', what: 'tiles and a finale', kind: 'tab', max: 2, empty: 'journeys: KPI tiles, a finale heat strip'}],
    pieces: PIECES, tray: Object.keys(PIECES), state: FL.board, fit, after, trayLabel: 'Fields',
    toothWords: {tab: 'needs', socket: 'gives'},
    tooth: (id, slot, st) => { const t = (PIECES[id].teeth || []); if (!t.includes(slot)) return ''; const ok = slot === 'node' ? (st.nodes || []).length : slot === 'link' ? (st.links || []).length : slot === 'clock' ? C.fields(st).clock : has(st, 'follow', 'f_member'); return ok ? 'lock' : 'clash'; },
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
const modeRecipe = {map: ['nodes'], bubbles: ['nodes', 'weight'], network: ['nodes', 'links'], sankey: ['nodes', 'links', 'weight'], alluvial: ['nodes', 'links', 'weight', 'order'], dots: ['nodes', 'member', 'date'], journeys: ['nodes', 'clock']};
const ICON = {
  map: '<circle cx="12" cy="14" r="4"/><circle cx="30" cy="8" r="4"/><circle cx="40" cy="24" r="4"/><circle cx="22" cy="28" r="4"/>',
  bubbles: '<circle cx="13" cy="15" r="8"/><circle cx="31" cy="9" r="3.5"/><circle cx="40" cy="24" r="5"/><circle cx="23" cy="29" r="2.5"/>',
  network: '<path d="M12 14 L30 8 L40 24 L22 28 Z M12 14 L40 24" fill="none" stroke="currentColor" stroke-width="1.4"/><circle cx="12" cy="14" r="3.5"/><circle cx="30" cy="8" r="3.5"/><circle cx="40" cy="24" r="3.5"/><circle cx="22" cy="28" r="3.5"/>',
  sankey: '<rect x="6" y="5" width="4" height="26"/><rect x="38" y="4" width="4" height="12"/><rect x="38" y="20" width="4" height="12"/><path d="M10 6 C24 6 24 5 38 5 L38 15 C24 15 24 16 10 16Z M10 18 C24 18 24 21 38 21 L38 31 C24 31 24 30 10 30Z" opacity=".45"/>',
  alluvial: '<rect x="5" y="4" width="3.5" height="28"/><rect x="22" y="4" width="3.5" height="12"/><rect x="22" y="20" width="3.5" height="12"/><rect x="39" y="4" width="3.5" height="28"/><path d="M8.5 5 C15 5 15 5 22 5 L22 15 C15 15 15 15 8.5 15Z M8.5 17 C15 17 15 21 22 21 L22 31 C15 31 15 31 8.5 31Z M25.5 5 C32 5 32 5 39 5 L39 31 C32 31 32 31 25.5 31Z" opacity=".45"/>',
  journeys: '<circle cx="9" cy="18" r="6" opacity=".18"/><circle cx="24" cy="9" r="5" opacity=".18"/><circle cx="39" cy="22" r="7" opacity=".18"/><path d="M9 18 C15 8 18 8 24 9 S34 14 39 22" fill="none" stroke="currentColor" stroke-width="1.2" stroke-dasharray="2 2"/><circle cx="7" cy="17" r="1.8"/><circle cx="11" cy="19" r="1.8"/><circle cx="25" cy="8" r="1.8"/><circle cx="37" cy="21" r="1.8"/><circle cx="41" cy="23" r="1.8"/><circle cx="31" cy="12" r="2.4" fill="#be185d"/>',
  dots: '<circle cx="13" cy="16" r="9" opacity=".18"/><circle cx="36" cy="20" r="9" opacity=".18"/>' + [[10,14],[14,18],[16,13],[11,19],[33,18],[38,22],[36,16],[24,12]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.8"/>`).join(''),
};
function modesHTML(ctx){
  const m = ctx.m, F = ctx.F, tool = (state.vz || {}).tool || 'advanced';
  const words = {nodes: ATTR_NAME[ctx.attr] || 'nodes', links: 'Next visit', weight: W8[ctx.kind].name, order: 'Visit order', member: 'Member', date: 'Service date', clock: 'Clock'};
  return C.MODES.map(id => {
    const lvl = tool === 'advanced' ? null : DViz.native('feature', 'flow_' + id, tool);
    return `<button type="button" class="fl-mode${m === id ? ' on' : ''}" data-flmode="${id}" aria-pressed="${m === id}" title="${esc(modeRecipe[id].map(r => words[r]).join(' + '))}${lvl ? ` · ${DViz.TOOLS[tool]}: ${lvl.level === 'native' ? 'built in' : lvl.level === 'extension' ? 'add-on' : 'drawn by DERPYBase'}` : ''}">
      <svg viewBox="0 0 48 36" aria-hidden="true">${ICON[id]}</svg><b>${C.MODE_NAME[id]}</b><span>${modeRecipe[id].map(r => `<i class="${(r === 'member' ? F.member : r === 'date' ? F.date : r === 'nodes' ? !!F.nodes : r === 'weight' ? !!F.weight : F[r]) ? 'on' : ''}">${esc(r === 'nodes' ? 'nodes' : r === 'member' ? 'member' : r)}</i>`).join('<wbr>+')}</span>${lvl ? `<em class="lvl ${lvl.level}">${lvl.level === 'native' ? 'built in' : lvl.level === 'extension' ? 'add-on' : 'drawn by us'}</em>` : ''}</button>`;
  }).join('');
}
const JNAME = {colour: {status: 'status now', esi: 'acuity', channel: 'way in', payer: 'payer', here: 'where they are now'}, size: {none: 'nothing', cost: 'cost so far', visits: 'visits so far'}};
const SENT = {
  empty: () => 'Snap in what the nodes are to start.',
  map: c => `${ATTR_NAME[c.attr]} alone is a map: ${plural(c.nodes.filter(n => !n.hidden).length, 'node')} where you put them. Drag one onto another to merge them.`,
  bubbles: c => `${ATTR_NAME[c.attr]} + ${W8[c.kind].name} = bubbles: each node as big as its ${c.kind === 'paid' ? 'paid amount' : W8[c.kind].unit}.`,
  network: c => `${ATTR_NAME[c.attr]} + Next visit = a network: ${plural(Object.keys(c.G.links).length, 'kind')} of move between nodes. Add a weight and the links become bands.`,
  sankey: c => `${ATTR_NAME[c.attr]} + Next visit + ${W8[c.kind].name} = a Sankey: each band as wide as the ${c.kind === 'paid' ? 'paid amount at the visit it reaches (paid isn’t conserved through a node, so bands in and out of it need not match)' : c.kind === 'members' ? 'members who made the move' : 'moves'}. Columns follow your map, left to right.`,
  alluvial: c => `+ Visit order = an alluvial chart: every member’s 1st, 2nd, 3rd … visit in its own column, so loops unroll left to right.`,
  journeys: () => { const F = C.fields(FL.board), src = C.journeySource(FL.board), nm = ATTR_NAME[F.attr || 'bill_kind'].toLowerCase();
    return `${ATTR_NAME[F.attr || 'bill_kind']} + ${F.clock === 'week' ? (src === 'triage' ? 'Calendar week' : 'Calendar') : 'From ' + (src === 'triage' ? 'first contact' : 'first claim')} = journeys: each ${src === 'triage' ? 'patient' : 'member'} a dot on their own path through the ${F.attr === 'triage' ? 'ER triage zones' : nm}${F.colour ? ', coloured by ' + JNAME.colour[F.colour] : ''}${F.sizeby && F.sizeby !== 'none' ? ', sized by ' + JNAME.size[F.sizeby] : ''}${F.kpis ? ', with KPI tiles' : ''}${F.finale ? ' and a finale' : ''}.`; },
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
  if (C.mode(FL.board) === 'journeys') return drawJourneys(animate);
  leaveJourneys();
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

// ------------------------------------------------------------------ Journeys: the DotFlow engine, configured by the board's pieces
// The pieces (clock, colour, size, KPIs, finale) become one DotFlow config (FlowJourneys). Colour, size and clock redraw in
// place; a change to the data (the node rows, the source, the cutoff, slicers) or to the tiles and finale mounts a fresh one.
function journeyData(){
  if (FL.jdata !== undefined) return FL.jdata;
  const el = document.getElementById('journeys'); let d = null;
  try { if (el && !el.textContent.startsWith('/*') && window.DotFlow && window.TriageJourneys) d = JSON.parse(el.textContent); } catch (e) { d = null; }
  return FL.jdata = d;
}
function leaveJourneys(){
  if (!VIEW.jv && !VIEW.host.querySelector('.fl-wrap.fl-isj')) return;
  if (VIEW.jv){ VIEW.jv.ctl.destroy(); VIEW.jv = null; }
  const w = VIEW.host.querySelector('.fl-wrap'); w.classList.remove('fl-isj'); VIEW.host.querySelector('.fl-journeys').hidden = true;
  if (VIEW.host.querySelector('.fl-sent')) VIEW.host.querySelector('.fl-note').classList.remove('on');
}
function drawJourneys(animate){
  const host = VIEW.host, wrap = host.querySelector('.fl-wrap'), el = host.querySelector('.fl-journeys'), F = C.fields(FL.board), src = C.journeySource(FL.board), D = C.JOURNEY.DEFAULT[src];
  stopDots(); wrap.classList.add('fl-isj'); wrap.dataset.jsrc = src; el.hidden = false;
  const attr = F.attr || 'bill_kind', nodes = FL.nodes[attr];
  let ctx, J = null, sig;
  if (src === 'claims'){
    ctx = compute(FL.board, 'flows', {movers: false}); J = C.journeyItems(ctx.V);
    sig = ['claims', F.kpis, F.finale, attr, JSON.stringify(nodes), state.cutoff, ctx.nRows, ctx.V.nVisits, ctx.V.claims].join('|');
  } else {
    const V0 = {byMember: {}, nVisits: 0, nMoves: 0, claims: 0, dropped: {void: 0, unmatched: 0, hidden: 0, unmapped: 0}, payerOf: {}, stayers: 0};
    ctx = {F, m: 'journeys', attr, nodes, kind: 'members', V: V0, G: {nodes: {}, links: {}}, P: {on: [], notOn: [], cf: null, src: false, filters: []}, keep: null, nAll: 0, nRows: 0, hy: null, cutoff: state.cutoff, E: STUDIO_ENV};
    sig = ['triage', F.kpis, F.finale].join('|');
  }
  VIEW.ctx = ctx; VIEW.L = {nodes: [], links: []};
  if (src === 'claims') rowsUI(ctx);
  else host.querySelector('[data-flpreview]').hidden = true;
  host.querySelector('.fl-modes').innerHTML = modesHTML(ctx) + `<p class="fl-sent">${esc(SENT.journeys())}</p>`;
  VIEW.svg.setAttribute('class', 'fl-svg fl-journeys-off');
  const data = src === 'triage' ? journeyData() : null;
  const bits = [];
  if (FL.jOff){ const t = `${FL.jOff} came off: ${src === 'triage' ? 'the triage scenario' : 'claims'} carry no such field.`; say(t); bits.push(`<span class="fl-hyoff">${esc(t)}</span>`); FL.jOff = null; }
  if (src === 'triage') bits.push(`<span>The ER triage scenario is a second data source: 2,772 invented patients, not Studio’s claims. Zones are places, a dot follows a patient’s path.</span>`);
  else { bits.push(`<span>Claims journeys: the same visits as the Dots mode, with the ${esc(ATTR_NAME[attr].toLowerCase())} as zones. A dot sits where its member was last seen.</span>`);
    ctx.P.on.forEach(d => bits.push(`<span class="dsl-badge on">Filtered by the ${esc(KEY_ATTRS[d] || (FB[d] || {}).name || d)} slicer</span>`)); }
  const note = host.querySelector('.fl-note'); note.innerHTML = bits.join(' '); note.classList.toggle('on', true);
  host.querySelector('.fl-ltiles').innerHTML = ''; host.querySelector('.fl-strip').hidden = true;
  const rc = host.querySelector('.fl-receipt > div');
  if (src === 'claims') rc.innerHTML = `<ul><li>Reads <b>${fmtN.format(ctx.nRows)}</b> of ${fmtN.format(ctx.nAll)} settled claim chains at ${esc(state.cutoff)}: <b>${fmtN.format(ctx.V.claims)}</b> claims → <b>${fmtN.format(Object.keys(ctx.V.byMember).length)}</b> members → <b>${fmtN.format(ctx.V.nVisits)}</b> visits, the same visits every other mode draws.</li><li>Each member’s path is their visits in order, entered on the day of the visit’s first claim. Before their first claim they are “not yet seen”; after their last they stay where last seen (the store records claims, not where people are between them).</li><li>Paid so far is the settled paid of the claims in each visit, accrued across the visit’s days. Colour by payer is the payer of the member’s first visit.</li></ul>`;
  else rc.innerHTML = `<ul><li>Reads journeys/journeys.json, a <b>synthetic</b> scenario of ${data ? fmtN.format(data.items.filter(i => !i.lead).length) : '1,414'} patients (plus a lead-in week) from first contact for 30 days. It is not Studio’s claims and has no claim rows; the zones are ER triage zones (FlowCore.PRESETS.triage).</li><li>The pieces are the dotflow’s own options: clock (first contact or the calendar week), colour by, size by, KPI tiles, and the finale (outcomes by way in; on the calendar week, the heat strips of arrivals and crowding).</li></ul>`;
  if (src === 'triage' ? !data : !J.span){
    if (VIEW.jv){ VIEW.jv.ctl.destroy(); VIEW.jv = null; } VIEW.jsig = null;
    el.innerHTML = `<p class="fl-none"><b>${src === 'triage' ? 'The journeys data is not in this page.' : 'No eligible result.'}</b> ${src === 'triage' ? 'Run journeys/make_journeys.py, then embed.py.' : 'No members’ claims match the dashboard’s filters. Nothing is drawn, because this is not a zero.'}</p>`; return;
  }
  const want = {color: F.colour || D.colour, size: F.sizeby || D.size, clock: F.clock === 'week' ? 'wall' : 'aligned'};
  if (!VIEW.jv || VIEW.jv.sig !== sig){
    if (VIEW.jv) VIEW.jv.ctl.destroy(); el.innerHTML = '';
    const cfg = src === 'triage' ? FlowJourneys.triage(data, F) : FlowJourneys.claims(J, nodes, F, {money: c => fmt('paid', c), payers: PAYERS, payerName: p => SRC_NAME[p], payerColor: p => SRC_COL[p]});
    const ctl = DotFlow.mount(el, cfg); VIEW.jv = {sig, ctl};
    if (want.clock !== 'aligned') ctl.set({clock: want.clock});
    if (reduced()){ ctl.seek(.55); ctl.render(); }   // the engine starts paused under reduced motion; show a frame with people in it
    // a choice made on the engine's own side panel is a board change too: the board follows it
    el.addEventListener('click', e => { if (!e.target.closest('[data-k="color"],[data-k="size"],[data-clk]')) return; setTimeout(() => journeyToBoard(), 0); });
  }
  const S = VIEW.jv.ctl.state, diff = {};
  if (S.color !== want.color) diff.color = want.color; if (S.size !== want.size) diff.size = want.size; if (S.clockMode !== want.clock) diff.clock = want.clock;
  if (Object.keys(diff).length) VIEW.jv.ctl.set(diff);
  FL.last = {mode: 'journeys', source: src, members: src === 'triage' ? data.items.length : Object.keys(ctx.V.byMember).length, visits: ctx.V.nVisits, moves: ctx.V.nMoves};
}
function journeyToBoard(){
  const j = VIEW.jv; if (!j) return; const S = j.ctl.state, b = JSON.parse(JSON.stringify(FL.board)), J = C.JOURNEY;
  const pc = (rail, word) => Object.keys(J[rail]).find(k => J[rail][k] === word);
  b.colour = [pc('colour', S.color)]; b.sizeby = [pc('size', S.size)]; b.clock = [pc('clock', S.clockMode === 'wall' ? 'week' : 'aligned')];
  if (JSON.stringify(b) === JSON.stringify(FL.board)) return;
  FL.board = b; VIEW.board.adopt(b); host_sentence();
}
function host_sentence(){ const p = VIEW.host.querySelector('.fl-sent'); if (p) p.textContent = SENT.journeys(); }
// A prompt hook: a recipe in the gallery's format (FlowCore.fromRecipe) becomes the board, through the board, so it
// can be undone and replayed like a person's snaps. Returns {board} or {why, fix} and leaves the board alone then.
FL.apply = function(recipe){ const r = C.fromRecipe(recipe); if (!r.board) return r; if (state.tab !== 'flows') switchTab('flows'); mount(); VIEW.board.set(r.board); return {board: FL.board, mode: C.mode(FL.board), hybrid: C.hybrid(FL.board)}; };
FL.recipe = () => C.toRecipe(FL.board);
FL.journeys = () => VIEW.jv ? {ctl: VIEW.jv.ctl, sig: VIEW.jv.sig, source: C.journeySource(FL.board)} : null;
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
function pairLabel(nodes, n){
  return esc(n.label) + (nodes.some(x => x !== n && x.label === n.label) ? ' (' + esc(n.values.join(', ')) + ')' : '');
}
function pairControls(nodes){
  const visible = nodes.filter(n => !n.hidden);
  if (visible.length < 2) return '';
  const choices = selected => visible.map((n, i) =>
    `<option value="${esc(n.id)}" ${i === selected ? 'selected' : ''}>${pairLabel(visible, n)}</option>`).join('');
  return `<fieldset class="fl-pair"><legend>Preview a merge</legend>
    <label>Move <select data-flfrom>${choices(0)}</select></label>
    <label>Into <select data-flinto>${choices(1)}</select></label>
    <button type="button" class="chipbtn" data-flpair>Show me a pair</button>
    <div role="status"></div>
    <div data-fldecision hidden>
      <button type="button" class="chipbtn" data-flkeep>Keep separate</button>
      <button type="button" class="chipbtn" data-flmerge>Merge nodes</button>
    </div></fieldset>`;
}
// A selection made here highlights this flow but filters the linked charts.
// Count the shared filter before each chart applies its own slicers.
function linkedMembers(focus){
  if (!focus) return new Set(factRows('claim_event').filter(r => r.status !== 'void' && r.member_key).map(r => r.member_key));
  const keys = new Set();
  for (const value of focus.values || [focus.value])
    atomSet({attr: focus.attr, value}).forEach(k => keys.add(k));
  return keys;
}
// Evaluate the same slicers, picks and movers rule as a real edit, without
// drawing or touching history. Restore the original references even on error.
function mergeImpact(ctx, from, into){
  const focus = state.dashFocus, attr = ctx.attr, nodes = FL.nodes[attr];
  const before = Object.keys(ctx.V.byMember);
  if (!ctx.movers && !focus?.attr?.startsWith('care_')) return '';
  const linked = focus?.src === 'flows' && focus.attr?.startsWith('care_') ? linkedMembers(focus) : null;
  try {
    FL.nodes[attr] = C.merge(nodes, from, into);
    if (focus?.attr?.startsWith('care_')) pruneFocus();
    const after = compute(FL.board, 'flows', {movers: ctx.movers}).V;
    const removed = before.filter(k => !after.byMember[k]).length;
    const count = Object.keys(after.byMember).length;
    const parts = [];
    if (focus && !state.dashFocus) parts.push('Merging clears the flow filter.');
    else if (focus?.attr?.startsWith('care_') && (removed || count !== before.length || focus.values?.length !== state.dashFocus.values?.length))
      parts.push('The flow filter or its results change.');
    if (ctx.movers && removed) parts.push('Only members who moved stays on.');
    if (linked){
      const next = linkedMembers(state.dashFocus);
      const left = [...linked].filter(k => !next.has(k)).length;
      if (left || linked.size !== next.size || !state.dashFocus)
        parts.push(`Linked chart filter before slicers: ${linked.size} → ${next.size} members (${left} leave, ${next.size - linked.size + left} join).`);
    }
    if ((!linked && parts.length) || removed || count !== before.length)
      parts.push(`Visible members: ${before.length} → ${count} (${removed} leave, ${count - before.length + removed} join). After merging: ${plural(after.nMoves, 'move')}.`);
    return parts.length ? '<p><strong>' + parts.join(' ') + '</strong></p>' : '';
  } finally { FL.nodes[attr] = nodes; state.dashFocus = focus; }
}
function previewPair(box, ctx){
  const from = box.querySelector('[data-flfrom]').value, into = box.querySelector('[data-flinto]').value;
  const result = C.mergePreview(ctx.V, from, into), out = box.querySelector('[role=status]');
  box.querySelector('[data-fldecision]').hidden = !result?.pair.length;
  if (!result){ out.textContent = 'Choose two different nodes.'; return; }
  const visible = ctx.nodes.filter(n => !n.hidden);
  const name = id => pairLabel(visible, nodeRow(ctx.attr, id));
  const rows = result.pair.map((v, i) =>
    `<li>${i ? 'B' : 'A'} · Visit #${v.ordinal} at ${name(v.original)} → ${name(into)} + ${name(from)}</li>`).join('');
  out.innerHTML = rows ? `<p>Was the visit at ${name(from)}? A says yes, B says no. The merged node alone cannot tell. Visit numbers are per member. A and B may be different people.</p>
    <ul>${rows}</ul><p>Keep the original node to answer for each visit. In this selection the merge removes ${plural(result.lost, 'move')}.</p>
    ${mergeImpact(ctx, from, into)}`
    : 'No pair in this selection. Both nodes need a visible visit.';
}
function rowsUI(ctx){
  const el = VIEW.host.querySelector('.fl-rows'), attr = ctx.attr, G = ctx.G;
  const prior = el.dataset.attr === attr ? [...el.querySelectorAll('.fl-pair select')].map(x => x.value) : [];
  el.dataset.attr = attr;
  el.innerHTML = `<h4>Node rows <span class="small">${esc(ATTR_NAME[attr])}, from ${esc(attr === 'bill_kind' ? 'Bill kind' : 'Specialty')}</span></h4>
    <p class="small fl-how">Drag a node to move it (left to right is the Sankey’s column order). Drop one node on another to merge them. Rename a node here; move a source value with its chip.</p>
    ${pairControls(ctx.nodes)}
    <ol class="fl-rowlist">${ctx.nodes.map(n => { const g = G.nodes[n.id];
      return `<li data-row="${esc(n.id)}" class="${n.hidden ? 'hid' : ''}"><span class="sw" style="background:${n.color}"></span><input class="fl-name" value="${esc(n.label)}" aria-label="Name of node ${esc(n.label)}"><label class="fl-show" title="Show or hide this node"><input type="checkbox" ${n.hidden ? '' : 'checked'} data-flhide="${esc(n.id)}"> show</label>
        <div class="fl-vals">${n.values.map(v => `<button type="button" class="fl-val" data-flval="${esc(v)}" title="Move ${esc(v)} to another node">${esc(v)} ▾</button>`).join('')}${n.values.length > 1 ? `<button type="button" class="fl-split" data-flsplit="${esc(n.id)}">Split</button>` : ''}</div>
        <div class="small fl-cnt">${n.hidden ? 'hidden: its claims are left out' : g ? `${plural(g.members, 'member')} · ${plural(g.visits, 'visit')} · ${fmt('paid', g.paid)}` : 'no visits'}</div></li>`; }).join('')}</ol>
    <div class="fl-rowacts"><button type="button" class="chipbtn" data-flundo ${FL.hist.length ? '' : 'disabled'}>Undo node edit</button><button type="button" class="chipbtn" data-flreset>Reset nodes</button><button type="button" class="chipbtn" data-flcsv>⇩ Node rows (CSV)</button></div>
    <div class="fl-menu" hidden></div>`;
  const selects = [...el.querySelectorAll('.fl-pair select')];
  VIEW.host.querySelector('[data-flpreview]').hidden = !selects.length;
  if (selects.length && prior.length && prior.every(id => ctx.nodes.some(n => n.id === id && !n.hidden)))
    selects.forEach((x, i) => x.value = prior[i]);
}
function editNodes(attr, next, msg){
  const h = {attr, nodes: JSON.parse(JSON.stringify(FL.nodes[attr])), focus: state.dashFocus?.attr?.startsWith('care_') ? state.dashFocus : null};
  FL.hist.push(h);
  if (FL.hist.length > 50) FL.hist.shift();
  setNodes(attr, next, msg);
  if (h.focus) h.after = JSON.stringify(state.dashFocus);
}
function setNodes(attr, next, msg, restore = false){
  FL.nodes[attr] = next;
  if (!restore && state.dashFocus?.attr?.startsWith('care_')) pruneFocus();
  draw(true);
  if (msg) say(msg);
}
FL.undoNodes = () => {
  const h = FL.hist.pop();
  if (!h) return false;
  const restore = h.focus && JSON.stringify(state.dashFocus) === h.after;
  if (restore) state.dashFocus = h.focus;
  setNodes(h.attr, h.nodes, 'Node edit undone.', restore);
  return true;
};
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
    if (e.target.closest('[data-flpreview]')){ host.querySelector('[data-flfrom]').focus(); return; }
    const box = e.target.closest('.fl-pair');
    if (box){
      if (e.target.closest('[data-flpair]')) previewPair(box, VIEW.ctx);
      if (e.target.closest('[data-flkeep]')){
        box.querySelector('[data-fldecision]').hidden = true;
        box.querySelector('[role=status]').textContent = 'Original nodes kept.';
        box.querySelector('[data-flpair]').focus();
      }
      if (e.target.closest('[data-flmerge]')){
        const from = box.querySelector('[data-flfrom]').value, into = box.querySelector('[data-flinto]').value;
        editNodes(attr, C.merge(FL.nodes[attr], from, into), 'Nodes merged. Undo node edit restores both.');
        host.querySelector('[data-flundo]').focus();
      }
      return;
    }
    if (e.target.closest('[data-flundo]')){
      const legend = e.target.closest('.fl-legend');
      FL.undoNodes();
      if (legend) host.querySelector('.fl-legend [data-flundo], .fl-legend [data-flmovers][aria-pressed="true"]')?.focus({preventScroll: true});
      else (host.querySelector('[data-flpair]') || host.querySelector('[data-flreset]')).focus();
      return;
    }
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
    if (e.target.matches('[data-flfrom],[data-flinto]')){
      const box = e.target.closest('.fl-pair');
      box.querySelector('[role=status]').textContent = '';
      box.querySelector('[data-fldecision]').hidden = true;
    }
    if (e.target.matches('.fl-name')){ const id = e.target.closest('li').dataset.row, v = e.target.value.trim() || nodeRow(attr, id).label; editNodes(attr, FL.nodes[attr].map(n => n.id === id ? Object.assign({}, n, {label: v}) : n), `Renamed to ${v}.`); }
    if (e.target.matches('[data-flhide]')){ const id = e.target.dataset.flhide; editNodes(attr, FL.nodes[attr].map(n => n.id === id ? Object.assign({}, n, {hidden: !e.target.checked}) : n), `${nodeRow(attr, id).label} ${e.target.checked ? 'shown' : 'hidden; its claims are left out'}.`); }
    if (e.target.matches('.fl-speed')) FL.speed = +e.target.value;
  });
  host.addEventListener('input', e => { if (e.target.matches('.fl-scrub')){ FL.T = VIEW.sp.t0 + (+e.target.value) * C.DAY; FL.playing = false; timeButton(); timeSync(); kick(); } });
  function cancelDecision(e){
    const keep = host.querySelector('[data-fldecision]:not([hidden]) [data-flkeep]');
    if (!keep) return false;
    e.stopPropagation(); keep.click(); return true;
  }
  host.addEventListener('keydown', e => { if (e.key === 'Escape'){
    if (cancelDecision(e)) return;
    const m = host.querySelector('.fl-menu'); if (m && !m.hidden){ m.hidden = true; return; } if (FL.clear()) e.stopPropagation(); } });
  document.addEventListener('keydown', e => { if (e.key !== 'Escape' || state.tab !== 'flows' || host.contains(e.target)) return; if (document.querySelector('.snappop') || cancelDecision(e)) return; FL.clear(); });
  window.addEventListener('resize', () => { if (state.tab === 'flows') { clearTimeout(VIEW.rt); VIEW.rt = setTimeout(() => draw(false), 120); } });
}

// ------------------------------------------------------------------ a flow pinned to the dashboard: one more tile, cross-filtering both ways
FL.pin = function(){
  const F = C.fields(FL.board), kind = F.weight || 'members', m = C.mode(FL.board); if (m === 'empty'){ toast('Snap in nodes first.'); return null; }
  if (m === 'journeys'){ toast('Journeys play on the Flows tab. Pin a map, network, Sankey or dots to the dashboard.'); say('Journeys are a moving picture with its own clock, so they stay on the Flows tab. Pin a map, network, Sankey or dots instead.'); return null; }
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
switchTab = function(t){ const r = baseSwitch.apply(this, arguments); document.body.classList.toggle('wide', ['bar', 'trip', 'flow', 'flows', 'hybrids'].includes(t)); if (t === 'flows' && VIEW.board) VIEW.board.adopt(FL.board); if (t === 'flows') draw(false); return r; };
if (/^#flows$/.test(location.hash)) switchTab('flows');
})();
