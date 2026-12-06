// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rows from a Tableau worksheet or a Power BI visual, at claim grain, turned into the claim rows Studio's Flows tab reads
// (semantic-layer/ux/flow: FlowCore for the grammar, FlowView for the drawing). The flows then draw exactly as they do in
// Studio. Roles come from recipe_rows.js's matcher; this file only reshapes.
(function (root) {
  'use strict';
  const F = {};
  const isNull = v => v == null || v === '%null%' || (typeof v === 'string' && v.trim() === '') || (typeof v === 'number' && isNaN(v));
  const pad = n => String(n).padStart(2, '0');
// A date cell as a calendar day. Hosts hand dates over as Date objects: at UTC midnight, or (Power BI) at the viewer's
  // local midnight, which is the previous UTC day east of Greenwich. Read UTC midnight as UTC, anything else as local.
  const cal = d => (d.getUTCHours() || d.getUTCMinutes() || d.getUTCSeconds() || d.getUTCMilliseconds())
    ? [d.getFullYear(), d.getMonth() + 1, d.getDate()] : [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()];
  const day = v => { if (v instanceof Date && !isNaN(v)) { const [y, m, d] = cal(v); return `${y}-${pad(m)}-${pad(d)}`; }
    // a day (anything may follow it, as before), or a bare month, read as its 1st
    const t = String(v).trim(), m = /^(\d{4})-(0[1-9]|1[0-2])-(\d{2})(?!\d)/.exec(t) || /^(\d{4})-(0[1-9]|1[0-2])()$/.exec(t);
    return m ? `${m[1]}-${m[2]}-${m[3] || '01'}` : null; };
  const monthOnly = v => !(v instanceof Date) && /^\d{4}-(0[1-9]|1[0-2])$/.test(String(v == null ? '' : v).trim());
  const heldOf = v => !isNull(v) && (typeof v === 'number' ? !!v : ['1', 'true', 'yes', 'held', 'partial'].includes(String(v).trim().toLowerCase()));

  // the flow cards a person can pick: each is the smallest board for one view, the Flows tab's own recipe
  F.CARDS = [
    {id: 'flow-map', title: 'Flow: where care happens (map)', mode: 'map', prompt: 'Where members get care: one node per care setting, placed like a map.'},
    {id: 'flow-bubbles', title: 'Flow: members at each setting (bubbles)', mode: 'bubbles', prompt: 'How many members reach each care setting: bubble area is members.'},
    {id: 'flow-network', title: 'Flow: who moves where (network)', mode: 'network', prompt: 'Who moves where: each line is members going from one setting to their next.'},
    {id: 'flow-sankey', title: 'Flow: moves as bands (Sankey)', mode: 'sankey', prompt: 'The same moves as bands, left to right; returns land in a "back to" column.'},
    {id: 'flow-alluvial', title: 'Flow: 1st, 2nd, 3rd visit (alluvial)', mode: 'alluvial', prompt: 'Each member\'s 1st, 2nd and 3rd visit as columns, so paths read in order.'},
    {id: 'flow-dots', title: 'Flow: each member as a dot (dots)', mode: 'dots', prompt: 'Each member as a dot, sitting where they were on the chosen day.'},
    {id: 'flow-cards', title: 'Flow: nodes drawn as paid-by-payer charts', mode: 'network', as: 'payer', prompt: 'The moves network with every node drawn as paid by payer, on one scale.'},
    {id: 'flow-strip', title: 'Flow: dots with a journey strip', mode: 'dots', as: 'strip', prompt: 'The dots, with each member\'s journey as a strip underneath.'},
  ];
  F.board = (FC, card, nodesPiece) => { const b = FC.recipe(card.mode, {nodes: [nodesPiece || 'n_setting']}); if (card.as) b.as = ['g_' + card.as]; return b; };

  // rows + roles -> {rows (the Flows tab's claim grain), attr, notes, refused}. The node attribute is bill kind when the
  // view has it, else specialty. Held chains aren't settled visits, so they're left out (and counted).
  F.toFlowRows = function (rows, roles) {
    const notes = [];
    const need = ['member', 'service_date'].filter(r => !roles[r]);
    if (need.length) return {rows: null, notes, refused: `Put ${need.map(r => r.replace('_', ' ')).join(' and ')} on the view: a flow follows each member from one visit to the next.`};
    const attr = roles.bill_kind ? 'bill_kind' : roles.specialty ? 'specialty' : null;
    if (!attr) return {rows: null, notes, refused: 'Put bill kind (care setting) or specialty on the view: those are the flow\'s nodes.'};
    let monthly = 0, undated = 0, held = 0, noMember = 0, voided = 0, noNode = 0, joined = 0;
    const byChain = new Map();
    const out = [];
    rows.forEach((r, i) => {
      const svc = day(r[roles.service_date]);
      if (!svc) { undated++; return; }
      if (monthOnly(r[roles.service_date])) monthly++;
      if (roles.held && heldOf(r[roles.held])) { held++; return; }
      const chain = roles.claim && !isNull(r[roles.claim]) ? String(r[roles.claim]) : null;
      const paidC = roles.paid && !isNull(r[roles.paid]) && Number.isFinite(+r[roles.paid]) ? Math.round(+r[roles.paid] * 100) : 0;
      // a claim the view splits over several rows (one per line, say) is one claim, as in Studio: its paid is summed
      if (chain != null && byChain.has(chain)) { byChain.get(chain).paid += paidC; joined++; return; }
      const st = roles.status && !isNull(r[roles.status]) ? String(r[roles.status]).trim().toLowerCase() : 'settled';
      if (st === 'void') voided++;
      const m = r[roles.member];
      if (isNull(m)) noMember++;
      const key = role => { if (!roles[role]) return undefined; const v = r[roles[role]]; if (isNull(v)) { if (role === attr) noNode++; return null; } return String(v); };
      const row = {member_key: isNull(m) ? null : String(m), svc, svc_month: svc.slice(0, 7), bill_kind: key('bill_kind'),
        specialty: key('specialty'), paid: paidC, payer: roles.payer && !isNull(r[roles.payer]) ? String(r[roles.payer]) : '(not given)',
        status: st, chain: chain != null ? chain : 'row' + i};
      if (chain != null) byChain.set(chain, row);
      out.push(row);
    });
    if (monthly) notes.push(`${monthly} row(s) give a service month, not a day: each is read as the 1st, so visits in the same month keep the view's row order.`);
    if (undated) notes.push(`${undated} row(s) have no service day and are left out (a flow orders visits by day).`);
    if (held) notes.push(`${held} held claim(s) are left out: a flow draws settled visits.`);
    if (noNode) notes.push(`${noNode} claim(s) have no ${attr.replace('_', ' ')} and are left out: there's no node to put them on.`);
    if (joined) notes.push(`${joined} row(s) share a claim id with an earlier row and are joined into that claim (paid summed).`);
    if (voided) notes.push(`${voided} void claim(s) are left out, as in Studio: a voided claim is not a visit.`);
    if (noMember) notes.push(`${noMember} claim(s) have no member and can't be followed.`);
    if (!roles.paid) notes.push('No paid on the view: bubbles and bands can be sized by members or visits, not paid.');
    return {rows: out, attr, notes, refused: null};
  };

  // node rows for the values on the view: Studio's starting set when the values are Studio's, else one node per value,
  // spread left to right in the order they first appear (a person can't drag nodes inside a host's visual, so the
  // starting layout is the layout)
  F.nodeRows = function (FC, attr, rows) {
    const vals = [...new Set(rows.map(r => r[attr]).filter(v => v != null))];
    const pre = FC.PRESETS[attr] ? FC.preset(attr) : null;
    if (pre) { const known = new Set(pre.flatMap(n => n.values)); if (vals.length && vals.filter(v => known.has(v)).length / vals.length >= .5) return {nodes: pre, preset: true}; }
    const CAT = ['#4b3fd1', '#2a86c7', '#d55e00', '#b65c9b', '#7a4fb0', '#3d7d6a', '#8a6d12', '#0072B2', '#009E73', '#CC79A7'];
    const nodes = vals.slice(0, 12).map((v, i, a) => ({id: 'v' + i, label: v, values: [v], x: a.length > 1 ? .07 + .86 * i / (a.length - 1) : .5, y: i % 2 ? .66 : .3, color: CAT[i % CAT.length], hidden: false}));
    return {nodes, preset: false, dropped: Math.max(0, vals.length - 12)};
  };

  root.DerpyFlowRows = F;
  if (typeof module !== 'undefined' && module.exports) module.exports = F;
})(typeof window !== 'undefined' ? window : globalThis);
