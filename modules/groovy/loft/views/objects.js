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
const SHIP = new Set(O.X.rows.map(r => r.slice(0, 3).join('\u0001')));
const HEAD = O.X.rows.filter(r => /^(pack|kind|rel|spinoff|recipe|term):/.test(r[0]));
// the song as objects, live: every table through its spin-off read backwards, shipped rows keep their origin
function rows(){
  const out = HEAD.slice(), seen = {}; O.X.rows.forEach(r => { seen[r.slice(0, 3).join('\u0001')] = r; });
  Object.keys(O.SP).forEach(n => { const t = LOFT.R[n]; if (!t) return;
    O.SP[n].transpose(t, '', RES).forEach(r => { const k = r.slice(0, 3).join('\u0001'); out.push(seen[k] || [r[0], r[1], r[2], 'sp']); }); });
  return out;
}
function diff(live){
  const rs = live || rows(), liveKeys = new Set();
  let added = 0;
  rs.forEach(r => { const k = r.slice(0, 3).join('\u0001'); liveKeys.add(k); if (r[3] === 'sp' && !SHIP.has(k)) added++; });
  let removed = 0;
  SHIP.forEach(k => { if (!liveKeys.has(k)) removed++; });
  return {added, removed, total: added + removed};
}
V.host({rows});
LOFT.objects = {rows, diff, open: pick => V.open(pick)};
LOFT.view('objects', body => {
  const rc = window.SUITE_OBJECTS.receipt || {};
  const say = h('p.lf-hint'), grid = h('div.ob-kinds');
  const draw = () => {
    const live = rows(), I = O.Index(live, O.X), kinds = {};
    I.order.forEach(e => { const k = O.kindOf(e); kinds[k] = (kinds[k] || 0) + 1; });
    const d = diff(live);
    const status = !d.total ? 'Nothing changed since the gate.' :
      d.added && d.removed ? d.added + ' proposed row' + (d.added === 1 ? '' : 's') + ' added and ' + d.removed + ' gated row' + (d.removed === 1 ? '' : 's') + ' removed since the gate.' :
      d.added ? d.added + ' of your changed rows are proposed: they have not been through the gate.' :
      d.removed + ' gated row' + (d.removed === 1 ? '' : 's') + ' removed since the gate.';
    say.textContent = I.order.length + ' objects in one shape, every connection named both ways. Kernel: ' + (rc.objects || '?') + '. ' + status;
    grid.innerHTML = '';
    Object.keys(kinds).filter(k => !/^kind:(kind|term|rel|spinoff|recipe|pack)$/.test(k)).sort((a, b) => kinds[b] - kinds[a]).forEach(k => {
      const first = I.order.find(e => O.kindOf(e) === k);
      const b = h('button.ob-kind', {type: 'button', 'data-kind': k, title: O.X.one(k, 'about'), onclick: () => V.open(first)},
        h('span.ob-g', {text: O.X.one(k, 'glyph') || '·'}), h('b', {text: O.X.one(k, 'label') || k.slice(5)}), h('small', {text: ' ' + kinds[k]}));
      b.appendChild(V.tiny(I, first, 120, 56, false)); grid.appendChild(b);
    });
  };
  body.appendChild(h('div.ob-bar', {}, h('button.lf-btn', {type: 'button', text: 'Every object…', onclick: () => V.open('pattern:drop')}), say));
  body.appendChild(grid); draw();
  LOFT.on('change', draw);
});
})();
