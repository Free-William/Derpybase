// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, the objects: the studio is one objects file of the same shape as the Studio suite's (entity, attr, value,
// origin), through the same kernel gate, so the suite's own objects view opens here unchanged. The song is read as
// it stands now: every table is taken back in through its spin-off, and any row you changed is marked proposed,
// because your edits have not been through the gate yet. Each connection has a name both ways (a pattern contains
// its notes, a channel has notes, a strip has routes out and routes in), and you can walk them and back.
'use strict';
(function(){
const LOFT = window.LOFT, O = window.SUITE_OBJ, V = window.SUITE_OBJVIEW;
if (!LOFT || !O || !V || !window.SUITE_OBJECTS) return;
const h = LOFT.h, RES = O.resolver(O.X);
const key = r => JSON.stringify(r.slice(0, 3));
const SHIP = new Map(O.X.rows.map(r => [key(r), r]));
const HEAD = O.X.rows.filter(r => /^(pack|kind|rel|spinoff|recipe|term):/.test(r[0]));
// the song as objects, live: every table through its spin-off read backwards, shipped rows keep their origin
function rows(){
  const out = HEAD.slice();
  Object.keys(O.SP).forEach(n => { const t = LOFT.R[n]; if (!t) return;
    O.SP[n].transpose(t, '', RES).forEach(r => { out.push(SHIP.get(key(r)) || [r[0], r[1], r[2], 'sp']); }); });
  return out;
}
V.host({rows});
LOFT.objects = {rows, open: pick => V.open(pick)};
LOFT.view('objects', body => {
  const rc = window.SUITE_OBJECTS.receipt || {};
  const say = h('p.lf-hint', {role: 'status'}), grid = h('div.ob-kinds');
  function draw(){
    const I = O.Index(rows(), O.X), kinds = {}, missing = new Set(SHIP.keys());
    let added = 0;
    I.rows.forEach(r => { if (!missing.delete(key(r))) added++; });
    const changes = added || missing.size
      ? 'Proposed changes since the gate. Facts added: ' + added + '. Facts removed: ' + missing.size + '.'
      : 'Nothing changed since the gate.';
    say.textContent = I.order.length + ' objects in one shape, every connection named both ways. Shipped kernel receipt: ' + (rc.objects || '?') + '. ' + changes;
    I.order.forEach(e => { const k = O.kindOf(e); kinds[k] = (kinds[k] || 0) + 1; });
    const focus = grid.contains(document.activeElement) && document.activeElement.dataset.kind;
    grid.replaceChildren();
    Object.keys(kinds).filter(k => !/^kind:(kind|term|rel|spinoff|recipe|pack)$/.test(k)).sort((a, b) => kinds[b] - kinds[a]).forEach(k => {
      const first = I.order.find(e => O.kindOf(e) === k);
      const b = h('button.ob-kind', {type: 'button', 'data-kind': k, title: O.X.one(k, 'about'), onclick: () => V.open(first)},
        h('span.ob-g', {text: O.X.one(k, 'glyph') || '·'}), h('b', {text: O.X.one(k, 'label') || k.slice(5)}), h('small', {text: ' ' + kinds[k]}));
      b.appendChild(V.tiny(I, first, 120, 56, false)); grid.appendChild(b);
    });
    if (focus) (Array.from(grid.children).find(b => b.dataset.kind === focus) || grid.firstElementChild)?.focus({preventScroll: true});
  }
  body.appendChild(h('div.ob-bar', {}, h('button.lf-btn', {type: 'button', text: 'Every object…', onclick: () => V.open('pattern:drop')}), say));
  body.appendChild(grid); draw();
  LOFT.on('change', draw);
});
})();
