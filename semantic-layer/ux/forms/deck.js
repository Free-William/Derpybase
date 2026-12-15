// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Placement: where the big pieces stand, as rows. A placement (forms/forms.csv, family deck) is a short list of
// panel -> zone rows in forms/deck_places.csv, laid out through the same mover a person uses (FORMS.move), so a
// placement is only ever a set of moves a person could have made by hand, can be undone with Arrange, refuses a
// locked panel, and keeps the chart its room. Going back home puts every panel a placement names back at its home.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const rows = () => (F.ROWS.deck_places || []);
function apply(form){
  const mv = F.move; if (!mv || mv.OFF) return [];
  form = form || F.get('deck');
  const mine = rows().filter(r => r.deck === form), named = new Set(rows().map(r => r.panel)), out = [];
  for (const id of named){
    if (mine.some(r => r.panel === id)) continue;
    const w = mv.where(id), h = mv.home(id); if (w && h && w.zone !== h) out.push(Object.assign({id}, mv.place(id, h, null, {quiet: true, room: true})));
  }
  for (const r of mine){
    const w = mv.where(r.panel); if (w && w.zone === r.zone) continue;
    out.push(Object.assign({id: r.panel}, mv.place(r.panel, r.zone, r.pos === '' ? null : +r.pos, {quiet: true, room: true})));
  }
  return out;
}
const later = () => requestAnimationFrame(() => { try { apply(); } catch (e) { console.error('deck', e); } });
F.on(f => { if (f === 'deck') later(); });
if (document.readyState === 'complete') later(); else window.addEventListener('load', later);
F.deck = {apply, rows};
})();
