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
function apply(form, opt){
  const mv = F.move; if (!mv || mv.OFF) return [];
  form = form || F.get('deck'); opt = opt || {};
  const mine = rows().filter(r => r.deck === form), named = new Set(rows().map(r => r.panel)), out = [];
  if (opt.sweep !== false) for (const id of named){
    if (mine.some(r => r.panel === id)) continue;
    const w = mv.where(id), h = mv.home(id); if (w && h && w.zone !== h) out.push(Object.assign({id}, mv.place(id, h, null, {quiet: true, room: true})));
  }
  for (const r of mine){
    const w = mv.where(r.panel); if (w && w.zone === r.zone) continue;
    out.push(Object.assign({id: r.panel}, mv.place(r.panel, r.zone, r.pos === '' ? null : +r.pos, {quiet: true, room: true})));
  }
  return out;
}
const later = opt => requestAnimationFrame(() => { try { apply(null, opt); } catch (e) { console.error('deck', e); } });
F.on(f => { if (f === 'deck') later(); });
// on page load a panel a person moved stays where they left it (the mover saved it): only the chosen placement's own
// rows are laid out, and panels are sent home only when the placement itself changes
const first = () => later({sweep: false});
if (document.readyState === 'complete') first(); else window.addEventListener('load', first);
F.deck = {apply, rows};
})();
