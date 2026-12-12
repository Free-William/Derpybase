// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Field-row forms. Studio draws each field in the Data panel as a row (app.html objHTML) and dock.js makes it draggable
// and gives it its menu. This file never replaces that element. The name form is all CSS (fields.css). The card form
// restyles the same element and writes a small block into it (type, meaning, where it comes from, status), and only for
// the rows that are near the screen, so a tree of hundreds of fields still scrolls smoothly (a row keeps its full card height
// from the rowh token before its text is written, so the list never shifts under the pointer). The block is taken out again
// when the form changes, so the rows come back exactly as Studio draws them. What is shown is read from the field's own
// dictionary row (FB, built from the store); nothing is made up here.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const on = () => F.get('fields') === 'card' && F.token('fields', 'meaning', '0') === '1';
let io = null, mo = null, tree = null;
const FIELD = id => { try { return (typeof FB !== 'undefined' && FB[id]) || null; } catch (e) { return null; } };
const sentence = (t, n) => { t = String(t || '').replace(/\s+/g, ' ').trim(); const m = t.match(/^.*?[.!?](\s|$)/); let s = m ? m[0].trim() : t; if (s.length > n) s = s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…'; return s; };
const STATUS = f => {
  const st = f.status === 'built' ? f.approval : f.status;
  return ({approved: ['✓', 'approved', 's-ok'], proposed: ['◐', 'proposed', 's-prop'], rejected: ['✕', 'rejected', 's-off'], deprecated: ['⊘', 'deprecated', 's-off'], not_built: ['○', 'not built', 's-new'], exploration: ['◇', 'exploring', 's-prop']})[st] || ['•', st || 'listed', 's-new'];
};
function fill(row){
  if (row.querySelector(':scope > .fm-fc')) return;
  const f = FIELD(row.dataset.id); if (!f) return;
  const [mark, word, cls] = STATUS(f), fam = (f.source_family || []).join(' · ');
  const type = [f.datatype, f.unit].filter(Boolean).join(' · ') || f.role;
  const from = [fam ? 'from ' + fam : '', f.came_from ? String(f.came_from).split(';')[0] : ''].filter(Boolean).join(' · ');
  const box = document.createElement('span'); box.className = 'fm-fc';
  box.innerHTML = `<span class="fc-type" title="${esc(f.role)}: ${esc(type)}">${esc(type)}</span><span class="fc-st ${cls}" title="Status: ${esc(word)}"><span aria-hidden="true">${mark}</span> ${esc(word)}</span><span class="fc-mean">${esc(sentence(f.description || f.meaning, 150))}</span><span class="fc-src" title="${esc(from)}">${esc(from)}</span>`;
  row.appendChild(box);
}
function seen(entries){ for (const e of entries) if (e.isIntersecting){ fill(e.target); io.unobserve(e.target); } }
function watchRows(){
  if (!on() || !tree) return;
  if (!io) io = new IntersectionObserver(seen, {root: null, rootMargin: '300px 0px'});
  // the tree scrolls inside its own pane, so rows are watched against the viewport and the pane clips them
  tree.querySelectorAll('.obj[data-id]').forEach(r => { if (!r.querySelector(':scope > .fm-fc')) io.observe(r); });
}
function clear(){
  if (io){ io.disconnect(); io = null; }
  document.querySelectorAll('#tree .fm-fc').forEach(x => x.remove());
}
function refresh(){
  tree = document.getElementById('tree'); if (!tree) return;
  if (!mo){ mo = new MutationObserver(() => { if (on()) watchRows(); }); mo.observe(tree, {childList: true, subtree: true}); }
  clear(); watchRows();
}
// Search keeps the original result rows, including their menus, layer marks and drag behavior.
function renameResults(){
  if (!tree) return;
  tree.querySelectorAll('.fm-rename').forEach(b => b.remove());
  if (F.get('fields') !== 'rename' || !state.q.trim() || window.PICKER?.isOpen || !window.DOCK) return;
  for (const row of tree.querySelectorAll('.obj[data-id]:not(.dlay):not(.dhid)')){
    const field = FIELD(row.dataset.id);
    if (!field) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'chipbtn fm-rename';
    button.textContent = 'Rename';
    button.setAttribute('aria-label', 'Rename ' + (field.caption || field.name));
    button.addEventListener('click', event => {
      event.stopPropagation();
      DOCK.rename(row.dataset.id, row);
    });
    button.addEventListener('dblclick', event => event.stopPropagation());
    // The tree uses Enter to add a field. Leave native button activation in charge here.
    button.addEventListener('keydown', event => {
      if (event.key === 'Enter') event.stopPropagation();
    });
    row.appendChild(button);
  }
}
const renderFields = renderTree;
renderTree = function(){
  const result = renderFields.apply(this, arguments);
  if (F.get('fields') === 'rename') renameResults();
  return result;
};
F.on(f => {
  if (f !== 'fields') return;
  refresh();
  renameResults();
});
F.fields = {refresh, filled: () => document.querySelectorAll('#tree .fm-fc').length};
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', refresh); else refresh();
window.addEventListener('load', refresh);
})();
