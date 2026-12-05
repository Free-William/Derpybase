// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// One hybrid card drawn into a host's visual: a picker of cards, the card's prompt (never its gallery finding, which
// is a claim about other rows), notes about the view, and the card itself drawn by its own render(el, K).
(function (root) {
  'use strict';
  const V = {};
  const el = (doc, tag, cls, text) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

  // host: the element to draw in. rows/given: from the host. pick: the card id chosen. onPick(id): the person chose one.
  V.draw = function (host, rows, given, pick, o = {}) {
    const doc = host.ownerDocument, R = root.DerpyRecipeRows, HK = root.HK, HY = root.HYBRIDS || [];
    host.replaceChildren();
    const box = el(doc, 'div', 'hy-root'); host.appendChild(box);
    const FR = root.DerpyFlowRows, FC = root.FlowCore, FV = root.FlowView;
    const flows = FR && FC && FV ? FR.CARDS.map(c => Object.assign({flow: true}, c)) : [];
    const cards = R.cards(HY).concat(flows), card = cards.find(c => c.id === pick) || cards[0];
    if (!card) { box.appendChild(el(doc, 'div', 'hy-refused', 'No hybrid cards are in this build.')); return {card: null}; }
    const bar = el(doc, 'div', 'hy-bar'); box.appendChild(bar);
    if (o.picker !== false) {
      const sel = el(doc, 'select'); sel.setAttribute('aria-label', 'Hybrid');
      cards.forEach(c => { const op = el(doc, 'option', null, c.title); op.value = c.id; if (c.id === card.id) op.selected = true; sel.appendChild(op); });
      sel.addEventListener('change', () => o.onPick && o.onPick(sel.value));
      bar.appendChild(sel);
    } else bar.appendChild(el(doc, 'b', null, card.title));
    bar.appendChild(el(doc, 'span', 'hy-prompt', card.prompt));
    const roles = R.match(rows.length ? Object.keys(rows[0]) : [], given);
    if (card.flow) return V.flow(box, rows, roles, card, o);
    const out = R.toKitData(rows, roles, {source: o.source});
    out.notes = (o.extraNotes || []).concat(out.notes);
    if (out.notes.length) { const n = el(doc, 'div', 'hy-notes'); out.notes.forEach(t => n.appendChild(el(doc, 'div', null, t))); box.appendChild(n); }
    if (out.refused) { box.appendChild(el(doc, 'div', 'hy-refused', out.refused)); return {card, roles, refused: out.refused, notes: out.notes}; }
    const draw = el(doc, 'div', 'hy-draw'); box.appendChild(draw);
    const K = HK.init(out.data); R.palette(K);
    const entry = HY.find(h => h.id === card.id);
    try { entry.render(draw, K); }
    catch (e) { draw.replaceChildren(el(doc, 'div', 'hy-refused', `${card.title} could not draw these rows: ${e && e.message || e}`)); return {card, roles, error: String(e), notes: out.notes, K}; }
    return {card, roles, notes: out.notes, K, rows: out.data.rows.length};
  };

  // a Flows view: the host's rows reshaped to the Flows tab's claim grain, drawn by the Flows tab's own FlowView.
  // A pick (a node, a band, a dot) comes back as the members it means, for the host's selection.
  V.flow = function (box, rows, roles, card, o) {
    const doc = box.ownerDocument, FR = root.DerpyFlowRows, FC = root.FlowCore, FV = root.FlowView;
    const out = FR.toFlowRows(rows, roles), notes = (o.extraNotes || []).concat(out.notes);
    const nbox = () => { const n = el(doc, 'div', 'hy-notes'); notes.forEach(t => n.appendChild(el(doc, 'div', null, t))); return n; };
    if (out.refused) { if (notes.length) box.appendChild(nbox()); box.appendChild(el(doc, 'div', 'hy-refused', out.refused)); return {card, roles, refused: out.refused, notes}; }
    const N = FR.nodeRows(FC, out.attr, out.rows);
    if (!N.preset) notes.push(`Nodes are one per ${out.attr.replace('_', ' ')} value, laid out left to right${N.dropped ? `; ${N.dropped} more value(s) beyond 12 are left out` : ''}.`);
    if (notes.length) box.appendChild(nbox());
    const draw = el(doc, 'div', 'hy-draw'); box.appendChild(draw);
    const board = FR.board(FC, card, out.attr === 'specialty' ? 'n_specialty' : 'n_setting');
    // payers: Studio's colours for Studio's codes (in Studio's order), then the rest in the order they first appear
    const payers = {}, known = (FV.DEFAULT && FV.DEFAULT.payers) || [], seen = [...new Set(out.rows.map(r => r.payer))];
    const spare = ['#CC79A7', '#56B4E9', '#8f8f9c', '#7a4fb0', '#3d7d6a'];
    known.filter(p => seen.includes(p)).concat(seen.filter(p => !known.includes(p)))
      .forEach((p, i) => { payers[p] = {name: p, color: known.includes(p) ? FV.DEFAULT.payerColor(p) : spare[i % spare.length]}; });
    // a pick lights what was picked (FlowView's focus) and hands the host the members to select. ctrl-click adds a pick
    // or takes it away again; a click on empty space clears. The host always gets the whole set, so Tableau and Power BI
    // behave the same.
    const W = draw.clientWidth || 640, H = draw.clientHeight || 360, picked = new Map();
    let pickAttr = null, res;
    const tell = () => { if (!o.onSelect) return; const m = new Set(); picked.forEach(ms => ms.forEach(x => m.add(x)));
      o.onSelect({attr: pickAttr, values: [...picked.keys()], members: [...m].sort()}); };
    const paint = () => { res = FV.draw(draw, out.rows, N.nodes, board, {width: W, height: H, T: o.T, payers,
      focus: picked.size ? {attr: pickAttr, values: [...picked.keys()]} : null, onPick}); };
    const onPick = p => {
      if (!(p.additive && p.attr === pickAttr)) { picked.clear(); pickAttr = p.attr; picked.set(p.value, p.members); }
      else if (picked.has(p.value)) picked.delete(p.value);
      else picked.set(p.value, p.members);
      if (!picked.size) pickAttr = null;
      paint(); tell();
    };
    draw.addEventListener('click', e => { if (e.target.closest && e.target.closest('[data-cfd]')) return;
      if (!picked.size) return; picked.clear(); pickAttr = null; paint(); tell(); });
    paint();
    return {card, roles, notes, get flow() { return res; }, rows: out.rows.length, flowRows: out.rows, board};
  };

  root.DerpyHybridsView = V;
  if (typeof module !== 'undefined' && module.exports) module.exports = V;
})(typeof window !== 'undefined' ? window : globalThis);
