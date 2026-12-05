// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowJourneys: the Flows tab's Journeys mode, as DotFlow configurations. A board's journey pieces (FlowCore.fields:
// clock, colour, sizeby, kpis, finale) become one config for the DotFlow engine (journeys/dotflow.js), which draws every
// member as a dot on their own path through the nodes. Two sources:
//   triage  the synthetic scenario (journeys/journeys.json) in TriageJourneys' own config, with the pieces applied to it;
//   claims  Studio's own visits (FlowCore.journeyItems): the zones are the care settings (or specialty groups) of the node
//           rows, the clock is each member's first claim or the calendar, colour and size read the visits.
// No Studio globals: the host passes what it knows (payer names and colours, money formatting) as `env`.
(function(root){
'use strict';
const DAYN = 1440, MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const FIN = '#4b3fd1', CARE = '#e76f51';
const LAYERS = {care: {name: 'Care layer', col: CARE}, fin: {name: 'Finance layer', col: FIN}};

// ---------------------------------------------------------------- triage: the scenario's own config with the pieces applied
function triage(data, F){
  const cfg = root.TriageJourneys.config(data), D = root.FlowCore.JOURNEY.DEFAULT.triage;
  cfg.defaults = {color: F.colour || D.colour, size: F.sizeby || D.size}; cfg.fitHeight = false;
  if (!F.kpis) cfg.kpis = () => [];
  if (!F.finale){ cfg.finale = null; if (cfg.wall) cfg.wall = Object.assign({}, cfg.wall, {finale: null}); }
  return cfg;
}

// ---------------------------------------------------------------- claims: the visits as a DotFlow config
const dayOf = (lo, minutes) => new Date(Date.parse(lo + 'T00:00:00Z') + minutes * 60000);
const dateLabel = d => `${MON[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`;
function claims(J, nodes, F, env){
  env = env || {};
  const lo = J.span.lo, hi = J.span.hi, money = env.money || (v => '$' + Math.round(v).toLocaleString('en-US'));
  const shown = nodes.filter(n => !n.hidden);
  // zones: the node rows' map positions on DotFlow's 1000 x 560 stage, and a "not yet seen" zone before the first claim
  const zones = [{id: 'unseen', label: 'Not yet seen', x: 62, y: 280, group: 'unseen', ax: .6, ay: 1.4, gap: .2, fade: .5, shrink: .5, minR: 34, note: 'Before a member’s first claim in view. The store records claims, not where people are before them.'}]
    .concat(shown.map(n => ({id: n.id, label: n.label, x: 150 + n.x * 800, y: 50 + n.y * 460, group: 'care', ax: 1, ay: 1, minR: 26, note: `${n.label}: ${n.values.join(', ')}`})));
  const groups = [{id: 'unseen', short: 'Not yet seen', label: 'Not yet seen', x0: 12, x1: 118, tint: '#f4f3ef', fill: '#e2e0d8'},
    {id: 'care', short: 'Care', label: 'Care settings', x0: 126, x1: 988, tint: '#f3f2fb', fill: '#cfcaf2'}];
  const cat = (id, label, group, layers, cats, value, why) => { const idx = Object.fromEntries(cats.map((c, i) => [c.v, i]));
    return {id, label, group, layers, cats, value, why, order: v => idx[v] == null ? 99 : idx[v], color: v => (cats[idx[v]] || {col: '#999'}).col, ring: () => false, hollow: () => false}; };
  const payers = (env.payers || ['BB', 'HW', 'EC']).map(p => ({v: p, label: `${p} · ${(env.payerName || (x => x))(p)}`, col: (env.payerColor || (() => '#888'))(p)}));
  const here = shown.map(n => ({v: n.id, label: n.label, col: n.color})).concat([{v: 'unseen', label: 'Not yet seen', col: '#c3c3cb'}]);
  const DL = root.DotFlow, linAt = DL.linAt, stepAt = DL.stepAt;
  const colorModes = [cat('payer', 'Payer', 'Finance layer', ['fin', 'care'], payers, it => it.a.payer, 'The payer of the member’s first visit (a conformed dimension both layers share).'),
    cat('here', 'Where now', 'Care layer', ['care'], here, (it, t) => stepAt(it.s.here, t), 'The node of the member’s latest visit, which changes as they move.')];
  const sizeModes = [{id: 'none', label: 'Same size', layers: [], radius: () => 3.1},
    {id: 'cost', label: 'Paid so far', layers: ['fin'], radius: (it, t) => Math.min(12, 2.2 + 0.06 * Math.sqrt(linAt(it.s.allowed, t))), note: 'Dots grow as settled paid accrues across each visit.'},
    {id: 'visits', label: 'Visits so far', layers: ['care'], radius: (it, t) => Math.min(12, 2.2 + 1.1 * linAt(it.s.visits, t)), note: 'Dots grow with each visit.'}];
  const dayFmt = (t, u) => u < 0 ? ['Before', 'no one has a claim yet'] : [t < DAYN ? 'Day 1' : 'Day ' + (Math.floor(t / DAYN) + 1), 'since each member’s first claim'];
  const alignedTicks = [[0, 'start'], [DAYN, '1d'], [7 * DAYN, '1w'], [30 * DAYN, '1m'], [90 * DAYN, '3m'], [180 * DAYN, '6m'], [365 * DAYN, '1y']].filter(([t]) => t < J.horizon);
  const wallTicks = []; for (let m = 0; m <= J.wallHorizon; m += 90 * DAYN) wallTicks.push([m, dateLabel(dayOf(lo, m)).replace(/ \d+,/, '')]);
  const kpis = (api, t) => {
    const tOf = api.tOf || ((it, x) => x); let seen = 0, visits = 0, paid = 0, moved = 0;
    api.items.forEach(it => { const ti = tOf(it, t); if (ti >= 0){ seen++; const v = linAt(it.s.visits, ti); visits += v; paid += linAt(it.s.allowed, ti); if (v > 1.001) moved++; } });
    return [{v: seen, label: 'members seen'}, {v: Math.round(visits), label: 'visits so far'}, {v: moved, label: 'on to a second visit', focus: 'moved'}, {v: money(paid * 100), label: 'paid so far', col: FIN}];
  };
  const row = (layer, k, v) => `<div class="dfv-r"><i style="background:${LAYERS[layer].col}"></i><span>${k}</span><b>${v}</b></div>`;
  const itemCard = (it, t, api) => { const esc = api.esc, z = stepAt(it.s.here, t), n = nodes.find(x => x.id === z), pay = linAt(it.s.allowed, t), nv = linAt(it.s.visits, t);
    return `<h5>${esc(it.id)}</h5><div class="dfv-small">a member in Studio’s claims</div><div style="margin-top:6px">
      ${row('care', 'Now', z === 'unseen' ? 'Not yet seen' : esc(n ? n.label : z))}${row('care', 'Visits so far', `${Math.floor(nv + .001)} of ${it.a.visits}`)}
      ${row('fin', 'Payer', esc(it.a.payer))}${row('fin', 'Paid so far', `${money(pay * 100)} <span class="dfv-small">of ${money(it.a.paid_total * 100)}</span>`)}</div>`; };
  const total = J.items.length;
  const cfg = {
    data: {items: J.items}, title: 'Journeys through ' + (F.attr === 'specialty' ? 'specialty groups' : 'care settings'), subtitle: `${total} members from Studio’s settled claims, ${lo} to ${hi}. Each dot follows one member’s visits.`,
    zones, groups, layers: LAYERS, width: 1000, height: 560, loopSeconds: 40, holdEnd: .1, transit: .02,
    inMode: () => true, search: (it, q) => (it.id + ' ' + it.a.payer).toLowerCase().includes(q), searchHint: 'Find: member, payer',
    clock: {tau: 2880, horizon: J.horizon, pre: .035, preMinutes: 60, label: 'From first claim', toast: 'From first claim: every member’s clock starts at their own first visit', why: 'Every member’s clock starts at their first claim, so their journeys line up', format: dayFmt, ticks: alignedTicks, censusExclude: ['unseen'], censusOrder: ['care']},
    wall: {label: 'Calendar', title: 'The calendar', toast: 'Calendar: everyone on real dates', why: 'Everyone on real dates, so seasons show', horizon: J.wallHorizon, pre: .02, preMinutes: 60, offset: it => it.start,
      format: (t, u) => u < 0 ? ['Before', lo] : [dateLabel(dayOf(lo, Math.min(t, J.wallHorizon))), 'real time'], ticks: wallTicks, censusExclude: ['unseen'], censusOrder: ['care'], stripHeight: 64, loopSeconds: 48, holdEnd: .1},
    colorModes, sizeModes, focusModes: [{id: 'all', label: 'Everyone'}, {id: 'moved', label: 'Moved on', why: 'Members with a second visit at another node.'}],
    focus: (f, it) => f === 'all' || (f === 'moved' && it.a.moves > 0), kpis, itemCard, isReturn: () => false,
    defaults: {color: F.colour || 'payer', size: F.sizeby || 'cost'},
    beats: [{t0: -60, t1: 4, text: 'Everyone starts out unseen'}, {t0: 4, t1: J.horizon, text: 'Each dot moves when its member’s next claim is at another node'}],
    captionAt: [24, 534], fitHeight: false,
    footnote: 'A dot sits where its member was last seen; the store records claims, not where people are between them. Same visits as the Dots mode, same node rows.',
  };
  if (!F.kpis) cfg.kpis = () => [];
  if (!F.finale){ cfg.finale = null; }
  else {
    const heat = api => { const g = {}; shown.forEach(n => g[n.id] = new Array(12).fill(0)); const span = J.wallHorizon;
      api.items.forEach(it => it.path.forEach(p => { if (g[p[0]]){ const m = Math.min(11, Math.floor(Math.max(0, p[1] + it.start) / span * 12)); g[p[0]][m]++; } }));
      const mx = Math.max(1, ...Object.values(g).flat());
      return `<div style="font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#76767f;font-weight:700">The span, by setting</div>
        <div style="font-size:12px;color:#45454d;margin:2px 0 6px">Visits starting in each twelfth of ${lo} to ${hi}. Darker is busier.</div>` +
        shown.map(n => `<div style="display:flex;align-items:center;gap:4px;margin:1px 0"><span style="width:96px;font-size:10.5px;color:#45454d;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${api.esc(n.label)}</span><div style="display:grid;grid-template-columns:repeat(12,1fr);gap:1px;flex:1">${g[n.id].map((v, i) =>
          `<i title="${api.esc(n.label)}, ${v} visits" style="height:12px;border-radius:2px;background:${n.color};opacity:${(.08 + .92 * v / mx).toFixed(2)}"></i>`).join('')}</div></div>`).join('');
    };
    cfg.finale = heat; cfg.finaleAt = .9997; cfg.wall.finale = heat; cfg.wall.finaleAt = .9995;
  }
  return cfg;
}

root.FlowJourneys = {triage, claims};
})(typeof window !== 'undefined' ? window : globalThis);
