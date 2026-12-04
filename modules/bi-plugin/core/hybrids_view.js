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
    const cards = R.cards(HY), card = cards.find(c => c.id === pick) || cards[0];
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

  root.DerpyHybridsView = V;
  if (typeof module !== 'undefined' && module.exports) module.exports = V;
})(typeof window !== 'undefined' ? window : globalThis);
