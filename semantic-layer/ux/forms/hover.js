// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Hover forms: what resting the pointer on something does. Studio's own rich card (#tip, drawn by the page) keeps
// saying what a field is and drawing its numbers; this file decides where that card goes and what else answers the
// pointer, so the same knowledge reaches you in a different place and a different voice per form:
//   tip     the card beside the field, as Studio ships;
//   note    the card pinned in the right margin as a paper note, an inked line back to the field, a scribble under
//           whatever you rest on;
//   hud     corner brackets lock on to what you rest on, and a readout along the bottom says what it is; a field's
//           card opens as a wide heads-up panel above the readout;
//   spot    after a short rest the page dims round what you rest on, and a field's card comes up under it;
//   bench   an inspector at the right edge of the window, and a measured outline (width x height) on what you rest on;
//   bounce  a tilted bubble follows the pointer with what the thing is, and sparkles trail behind.
// The delays are rows (tokens.csv, family hover). Nothing here takes a click or changes what a press does; with
// reduced motion every form still works, without its motion (no trail, no wobble, no fades).
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || document.body.classList.contains('feel-calm'); } catch (e) { return false; } };
const form = () => F.get('hover');
const AIM = '#tree .obj, .shelf .chip, .chip[data-id], .vpiece, rect.dv-bar, [data-snapadd], .rg-slot, .rg-oi, button, [role="tab"], .mbt';
let over = null, timer = 0, ring = null, hud = null, ink = null, trailAt = 0, last = {x: 0, y: 0};
const mk = (id, cls) => { let e = document.getElementById(id); if (!e){ e = document.createElement('div'); e.id = id; e.className = cls; e.setAttribute('aria-hidden', 'true'); document.body.appendChild(e); } return e; };
const fieldOf = el => { const id = el && el.closest && (el.closest('[data-id]') || {}).dataset; const k = id && id.id; return k && typeof FB !== 'undefined' && FB[k] ? FB[k] : null; };
function nameOf(el){
  const f = fieldOf(el); if (f) return {name: f.caption || f.name, kind: f.role, about: f.meaning || f.description || ''};
  if (el.matches('rect.dv-bar')){ const t = el.querySelector('title'); return {name: t ? t.textContent.split('\n')[0] : 'A bar', kind: 'mark', about: t ? t.textContent.split('\n').slice(1).join(' ') : ''}; }
  const label = (el.getAttribute('aria-label') || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  return {name: label || 'Control', kind: el.matches('button, [role="tab"]') ? 'control' : 'piece', about: el.getAttribute('title') || el.getAttribute('aria-description') || ''};
}
function clear(){
  clearTimeout(timer); over = null;
  ring && (ring.className = 'fm-hv-ring'); ring && (ring.textContent = '');
  document.body.classList.remove('fm-hv-spoton', 'fm-hv-benchleft', 'fm-hv-noteleft');
  ['fm-hv-hud', 'fm-hv-bench', 'fm-hv-bubble'].forEach(id => { const el = document.getElementById(id); el && el.classList.remove('on'); });
  ink && (ink.innerHTML = '');
}
function frame(el){
  const r = el.getBoundingClientRect(); if (!r.width || !r.height) return null;
  ring = mk('fm-hv-ring', 'fm-hv-ring'); const pad = form() === 'hud' ? 5 : form() === 'spot' ? 6 : 3;
  ring.style.left = (r.left - pad) + 'px'; ring.style.top = (r.top - pad) + 'px'; ring.style.width = (r.width + 2 * pad) + 'px'; ring.style.height = (r.height + 2 * pad) + 'px';
  return r;
}
function show(el){
  const f = form(); if (f === 'tip' || !el || !document.contains(el)) return;
  const r = frame(el); if (!r) return; const n = nameOf(el);
  ring.className = 'fm-hv-ring on fm-hv-' + f + (calm() ? ' calm' : '');
  if (f === 'hud'){
    ring.innerHTML = `<i></i><i></i><i></i><i></i><b>${F.esc(n.kind === 'control' ? 'CTRL' : (n.kind || 'obj').toUpperCase())}</b>`;
    hud = mk('fm-hv-hud', 'fm-hv-hud'); hud.innerHTML = `<span class="k">${F.esc((n.kind || '').toUpperCase())}</span><b>${F.esc(n.name)}</b><span class="a">${F.esc(n.about)}</span><span class="xy">${Math.round(r.left)},${Math.round(r.top)}</span>`; hud.classList.add('on');
  } else if (f === 'bench'){
    ring.innerHTML = `<b>${Math.round(r.width)} × ${Math.round(r.height)}</b>`;
    document.body.classList.toggle('fm-hv-benchleft', r.left + r.width / 2 > innerWidth / 2);   // the inspector stands on the far side
    const isField = !!fieldOf(el);
    if (!isField){ const t = document.getElementById('tip'); t && t.classList.remove('on'); }
    hud = mk('fm-hv-bench', 'fm-hv-bench fm-hv-card'); hud.innerHTML = `<h6>Inspector</h6><b>${F.esc(n.name)}</b><dl><dt>Kind</dt><dd>${F.esc(n.kind || '')}</dd><dt>Size</dt><dd>${Math.round(r.width)} × ${Math.round(r.height)} px</dd><dt>At</dt><dd>${Math.round(r.left)}, ${Math.round(r.top)}</dd></dl><p>${F.esc(n.about)}</p>`; hud.classList.toggle('on', !isField);
  } else if (f === 'note'){
    document.body.classList.toggle('fm-hv-noteleft', r.left + r.width / 2 > innerWidth / 2);
    ring.innerHTML = '<svg viewBox="0 0 100 10" preserveAspectRatio="none"><path d="M1 6 C 12 2, 22 9, 34 5 S 58 2, 70 6 S 90 8, 99 4"/></svg>';
  } else if (f === 'spot'){
    document.body.classList.add('fm-hv-spoton');
  } else if (f === 'bounce'){
    hud = mk('fm-hv-bubble', 'fm-hv-bubble fm-hv-card'); hud.innerHTML = `<b>${F.esc(n.name)}</b>${n.about ? `<span>${F.esc(n.about.slice(0, 90))}</span>` : ''}`; hud.classList.toggle('on', !fieldOf(el)); place(hud, last.x + 18, last.y + 22);
  }
}
const place = (e, x, y) => { const w = e.offsetWidth || 240, h = e.offsetHeight || 60; e.style.left = Math.max(6, Math.min(x, innerWidth - w - 8)) + 'px'; e.style.top = Math.max(6, Math.min(y, innerHeight - h - 8)) + 'px'; };
document.addEventListener('pointerover', e => {
  if (form() === 'tip') return;
  if (e.target.closest && e.target.closest('#ctxmenu, #tip, .fm-hv-card, #fmpanel')) return;
  const el = e.target.closest && e.target.closest(AIM); if (!el || el === over) return;
  clear(); over = el;
  timer = setTimeout(() => show(el), calm() ? 0 : +F.token('hover', 'delay', 200) * (form() === 'spot' ? 1 : .5));
}, true);
document.addEventListener('pointerout', e => { if (over && !(e.relatedTarget && over.contains(e.relatedTarget))) { const keep = e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest('#tip'); if (!keep) clear(); } }, true);
document.addEventListener('focusin', e => {
  if (form() === 'tip') return;
  if (e.target.closest && e.target.closest('#ctxmenu, #tip, .fm-hv-card, #fmpanel')) return;
  const el = e.target.closest && e.target.closest(AIM); if (!el) return;
  clear(); over = el; show(el);
}, true);
document.addEventListener('focusout', e => { if (over && e.target && over.contains(e.target) && !(e.relatedTarget && (over.contains(e.relatedTarget) || (e.relatedTarget.closest && e.relatedTarget.closest('#tip'))))) clear(); }, true);
document.addEventListener('keydown', e => { if (e.key === 'Escape' && form() !== 'tip'){ clear(); const t = document.getElementById('tip'); t && t.classList.remove('on'); } }, true);
document.addEventListener('contextmenu', () => { if (form() !== 'tip') clear(); }, true);
document.addEventListener('click', e => { if (form() !== 'tip' && e.target && e.target.closest && e.target.closest('[role="tab"], #tabs button')) clear(); }, true);
document.addEventListener('pointermove', e => {
  last = {x: e.clientX, y: e.clientY};
  if (form() !== 'bounce') return;
  const b = document.getElementById('fm-hv-bubble'); if (b && b.classList.contains('on')) place(b, e.clientX + 18, e.clientY + 22);
  // keep #tip reachable for drill=card chips: retip() places #tip near the pointer once on open; do not chase it away on move
  if (calm() || performance.now() - trailAt < 45) return; trailAt = performance.now();
  const s = document.createElement('i'); s.className = 'fm-hv-spark'; s.setAttribute('aria-hidden', 'true'); s.style.left = e.clientX + 'px'; s.style.top = e.clientY + 'px'; s.style.setProperty('--h', Math.round(Math.random() * 360)); document.body.appendChild(s); setTimeout(() => s.remove(), 700);
}, true);
window.addEventListener('scroll', () => { if (over && form() !== 'tip') { const el = over; frame(el); if (form() === 'note') link(); } }, true);

// the field's own card (#tip) goes where the form says: the page places it beside the field, this moves it after
function link(){
  ink = mk('fm-hv-ink', 'fm-hv-ink'); const t = document.getElementById('tip');
  if (form() !== 'note' || !t || !t.classList.contains('on')){ ink.innerHTML = ''; return; }
  const src = document.querySelector(`#tree .obj[data-id="${CSS.escape((typeof TIP !== "undefined" && TIP.id) || t.dataset.fmFor || '')}"]`) || over; if (!src){ ink.innerHTML = ''; return; }
  const a = src.getBoundingClientRect();
  const leftSide = a.left + a.width / 2 > innerWidth / 2;
  document.body.classList.toggle('fm-hv-noteleft', leftSide);
  const b = t.getBoundingClientRect();
  const x0 = leftSide ? a.left : a.right, y0 = a.top + a.height / 2, x1 = leftSide ? b.right : b.left, y1 = b.top + 28, mx = (x0 + x1) / 2;
  ink.innerHTML = `<svg width="${innerWidth}" height="${innerHeight}"><path d="M${x0} ${y0} C ${mx} ${y0 - 40}, ${mx} ${y1 + 40}, ${x1} ${y1}"/><circle cx="${x0 + (leftSide ? -3 : 3)}" cy="${y0}" r="4"/></svg>`;
}
function retip(){
  const t = document.getElementById('tip'); if (!t) return;
  const f = form(); ['note', 'hud', 'spot', 'bench', 'bounce'].forEach(k => t.classList.toggle('fm-hv-' + k, f === k));
  if (!t.classList.contains('on') || f === 'tip'){ link(); return; }
  const src = over && fieldOf(over) ? over : null; if (src) t.dataset.fmFor = fieldOf(src).id;
  if (f === 'spot' && src){ const r = src.getBoundingClientRect(); place(t, r.left, r.bottom + 12); }
  else if (f === 'bounce'){ place(t, last.x + 22, last.y + 26); }
  if (f === 'bench'){ const b = document.getElementById('fm-hv-bench'); b && b.classList.remove('on'); }
  link();
}
let mine = false;
function watch(){
  const t = document.getElementById('tip'); if (!t || t.dataset.fmHv) return; t.dataset.fmHv = '1';
  new MutationObserver(() => { if (mine) return; mine = true; try { retip(); } finally { Promise.resolve().then(() => { mine = false; }); } }).observe(t, {attributes: true, attributeFilter: ['class', 'style']});
}
watch(); document.addEventListener('DOMContentLoaded', watch); window.addEventListener('load', watch);
F.on(f => { if (f === 'hover'){ clear(); retip(); } });
F.hover = {show: el => { over = el; show(el); }, clear, nameOf};
})();
