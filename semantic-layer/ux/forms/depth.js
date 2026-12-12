// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Depth forms: the one depth form that needs code is Tilt, where a card leans toward the pointer and a light follows
// it, as a card game does. Everything else is depth.css from the rows. The lean is capped by the form's own token
// (forms/tokens.csv depth,tilt,deg), is off under reduced motion, and never moves the element's box, so hit targets
// and layout stay where they are: only the drawing leans.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const SEL = '.tile, .card, .shelf, .adpk, .vcard';
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
let on = null, raf = 0, last = null;
function clear(){ if (on){ on.classList.remove('fm-tilting'); ['--fm-rx', '--fm-ry', '--fm-rx-n', '--fm-ry-n', '--fm-mx', '--fm-my'].forEach(k => on.style.removeProperty(k)); on = null; } }
function paint(){
  raf = 0; const e = last; if (!e) return;
  if (F.get('depth') !== 'tilt' || calm() || document.body.classList.contains('mvcarry')){ clear(); return; }
  const t = e.target && e.target.closest ? e.target.closest(SEL) : null;
  if (t !== on) clear(); if (!t) return;
  const r = t.getBoundingClientRect(); if (!r.width || !r.height) return;
  const nx = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1)), ny = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
  const deg = +F.token('depth', 'deg', 6) || 6, big = r.width * r.height > 160000 ? .45 : 1;   // a big surface leans less
  on = t; t.classList.add('fm-tilting');
  t.style.setProperty('--fm-rx', (-ny * deg * big).toFixed(2) + 'deg'); t.style.setProperty('--fm-ry', (nx * deg * big).toFixed(2) + 'deg');
  t.style.setProperty('--fm-rx-n', (-ny).toFixed(2)); t.style.setProperty('--fm-ry-n', nx.toFixed(2));
  t.style.setProperty('--fm-mx', ((nx + 1) * 50).toFixed(1) + '%'); t.style.setProperty('--fm-my', ((ny + 1) * 50).toFixed(1) + '%');
}
document.addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; last = e; if (!raf) raf = requestAnimationFrame(paint); }, {passive: true});
document.addEventListener('pointerleave', clear); window.addEventListener('blur', clear);
F.on(f => { if (f === 'depth') clear(); });
F.depth = {clear, at: () => on};
})();
