// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Search results (family "found"). While the Data panel's search box holds words, each matching field shows a small
// pencil at the end of its row: one press renames it where it sits (the same inline rename as F2 or the menu). The pencil
// floats over the row's end and only shows on hover or keyboard focus, so a name keeps its full width and every row keeps
// its height. Challenge round C04: Codex proposed renaming straight from search results (PR 257); Antigravity's judging
// found the button squeezed names, grew rows and cost a choice of field form; this keeps the one-press rename and none of that.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const q = () => { try { return typeof state !== 'undefined' && String(state.q || '').trim(); } catch (e) { return ''; } };
const on = () => F.get('found') === 'rename' && !!q() && window.DOCK && DOCK.rename;
let mo = null, busy = false;
function stop(e){ e.stopPropagation(); }
function pencil(row){
  const f = (typeof FB !== 'undefined' && FB[row.dataset.id]) || {}, b = document.createElement('button');
  b.type = 'button'; b.className = 'fm-found'; b.textContent = F.token('found', 'glyph', '✎');
  b.title = 'Rename (F2)'; b.setAttribute('aria-label', 'Rename ' + (f.caption || f.name || row.dataset.id));
  b.draggable = false;
  b.addEventListener('pointerdown', stop); b.addEventListener('dblclick', stop);
  b.addEventListener('click', e => { e.stopPropagation(); e.preventDefault(); DOCK.rename(row.dataset.id, row); });
  // Enter and Space on the pencil rename; they must never reach the row, where Enter adds the field to the chart
  b.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' '){ e.stopPropagation(); e.preventDefault(); DOCK.rename(row.dataset.id, row); } else if (e.key !== 'Tab') e.stopPropagation(); });
  return b;
}
function paint(){
  if (busy) return; busy = true;
  try {
    const t = document.getElementById('tree'); if (!t) return;
    if (!on()){ t.querySelectorAll('.fm-found').forEach(b => b.remove()); return; }
    t.querySelectorAll('.obj[data-id]:not(.dlay):not(.dhid)').forEach(r => { if (!r.querySelector(':scope > .fm-found') && !r.querySelector('.dren')) r.appendChild(pencil(r)); });
  } finally { busy = false; }
}
function start(){
  const t = document.getElementById('tree'); if (!t) return;
  if (!mo){ mo = new MutationObserver(paint); mo.observe(t, {childList: true, subtree: true}); }
  paint();
}
F.on(f => { if (f === 'found') paint(); });
F.found = {paint, count: () => document.querySelectorAll('#tree .fm-found').length};
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
window.addEventListener('load', start);
})();
