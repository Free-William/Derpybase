// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Holding (family "hold"): containers that can be locked.
//   free  everything moves, drops and comes off, as Studio ships;
//   lock  every container named in forms/hold_locks.csv (the shelves, the dashboard's tiles, the panels that can be
//         arranged) gets a small lock. A locked one refuses what its row says it stops, says why, and plays the
//         refuse cue; unlocking is one press. Locks are remembered on this device.
// Refusing happens at the door where it can (a drop, a menu item, a tile's ×, a panel being carried) so nothing
// flickers, and again at the one place every change to the shelves and the dashboard passes through (renderAll and
// renderDash): if a locked shelf or tile was changed by any other road, it is put back before anything is drawn and
// the change is named. So a lock holds whatever road a change takes, including ones added later.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const ROWS = F.ROWS.hold_locks || [], BY = Object.fromEntries(ROWS.map(r => [r.id, r]));
const KEY = 'derpy-locks', body = document.body;
const esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const say = t => { try { window.FEEL && FEEL.announce && FEEL.announce(t); } catch (e) {} try { typeof toast === 'function' && toast(t); } catch (e) {} };
let locks = (() => { try { return new Set(JSON.parse(localStorage.getItem(KEY) || '[]')); } catch (e) { return new Set(); } })();
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify([...locks])); } catch (e) {} };
const on = () => F.get('hold') === 'lock';
const SHELF_NAME = {vals: 'Show', rows: 'by', filters: 'only'};
// the key a container is remembered by: a shelf by its shelf, a tile by its title, a panel by its row
function keyOf(row, e){
  if (row.id === 'shelves') return 'shelf:' + (e.dataset.shelf || (e.id || '').replace(/^sh-/, ''));
  if (row.id === 'tiles'){ const t = (typeof state !== 'undefined' && state.dash || [])[+e.dataset.ti]; return 'tile:' + (t ? t.title : e.dataset.ti); }
  return 'panel:' + row.id;
}
const nameOf = k => k.startsWith('shelf:') ? `The ${SHELF_NAME[k.slice(6)] || k.slice(6)} shelf` : k.startsWith('tile:') ? `The tile “${k.slice(5)}”` : (BY[k.slice(6)] || {}).title || k;
const isLocked = k => on() && locks.has(k);
const lockedAt = n => { const c = n && n.closest ? n.closest('[data-fm-lockkey]') : null; return c && isLocked(c.dataset.fmLockkey) ? c : null; };

// ------------------------------------------------------------ the locks themselves
let painting = false;
function paint(){
  if (painting) return; painting = true;
  try {
    document.querySelectorAll('.fm-lockbtn').forEach(b => { if (!on() || !b.parentElement || !b.parentElement.dataset.fmLockkey) b.remove(); });
    document.querySelectorAll('[data-fm-lockkey]').forEach(e => { if (!on()){ delete e.dataset.fmLockkey; e.classList.remove('fm-locked'); } });
    if (!on()) return;
    for (const r of ROWS) for (const e of document.querySelectorAll(r.selector)){
      const k = keyOf(r, e); e.dataset.fmLockkey = k; const L = locks.has(k); e.classList.toggle('fm-locked', L);
      if (getComputedStyle(e).position === 'static') e.classList.add('fm-lockhost');
      let b = [...e.children].find(c => c.classList.contains('fm-lockbtn'));
      if (!b){ b = document.createElement('button'); b.type = 'button'; b.className = 'fm-lockbtn'; e.appendChild(b); }
      if (b.getAttribute('aria-pressed') !== String(L)){ b.setAttribute('aria-pressed', String(L)); b.innerHTML = `<span aria-hidden="true">${L ? '🔒' : '🔓'}</span>`; }
      const lab = `${L ? 'Unlock' : 'Lock'} ${nameOf(k).replace(/^The /, 'the ')}: ${L ? 'it refuses ' + r.stops : 'stops ' + r.stops}`;
      if (b.getAttribute('aria-label') !== lab){ b.setAttribute('aria-label', lab); b.title = lab; }
    }
  } finally { painting = false; }
}
function toggle(k, want){
  const L = want == null ? !locks.has(k) : !!want; if (L === locks.has(k)) return L;
  if (L) locks.add(k); else locks.delete(k); keep();
  if (L) snap(); paint(); cue(L ? 'pin' : 'unsnap');
  say(`${nameOf(k)} is ${L ? 'locked' : 'unlocked'}.`);
  return L;
}
function refuse(c, what){
  const k = c.dataset ? c.dataset.fmLockkey : c, el = c.classList ? c : document.querySelector(`[data-fm-lockkey="${k}"]`);
  cue('refuse'); say(`${nameOf(k)} is locked, so ${what} was refused. Press its lock to open it.`);
  if (el){ el.classList.remove('fm-lockno'); void el.offsetWidth; el.classList.add('fm-lockno'); }
}

// ------------------------------------------------------------ the doors: drops, drags, a tile's ×, menu items
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('.fm-lockbtn'); if (b){ e.preventDefault(); e.stopPropagation(); toggle(b.parentElement.dataset.fmLockkey); return; }
  if (!on()) return;
  const del = e.target.closest && e.target.closest('[data-tdel], .chip .x, [data-snapout]'); const c = del && lockedAt(del);
  if (c){ e.preventDefault(); e.stopImmediatePropagation(); refuse(c, del.matches('[data-tdel]') ? 'removing it' : 'taking a field off'); }
}, true);
document.addEventListener('dragstart', e => {
  if (!on()) return;
  const g = e.target.closest && e.target.closest('.chip[data-id], .tile[data-ti]'); const c = g && lockedAt(g);
  if (c){ e.preventDefault(); e.stopImmediatePropagation(); refuse(c, 'dragging out of it'); }
}, true);
document.addEventListener('dragover', e => { const c = on() && lockedAt(e.target); if (c){ e.stopImmediatePropagation(); if (e.dataTransfer) e.dataTransfer.dropEffect = 'none'; c.classList.add('fm-lockover'); } }, true);
document.addEventListener('dragleave', e => { const c = e.target.closest && e.target.closest('.fm-lockover'); c && c.classList.remove('fm-lockover'); }, true);
document.addEventListener('drop', e => { const c = on() && lockedAt(e.target); if (c){ e.preventDefault(); e.stopImmediatePropagation(); c.classList.remove('fm-lockover'); refuse(c, 'dropping onto it'); } }, true);
// a menu item that would change a locked container is marked, and refused when pressed
const CHANGES = /^(Take off|Move earlier|Move later|Move to the (top|end)|Remove from the dashboard|Swap the two|Drill (down|up) to)/;
const menuEl = () => document.getElementById('ctxmenu');
let menuFor = null;
document.addEventListener('contextmenu', e => { menuFor = on() ? lockedAt(e.target) : null; }, true);
function markMenu(){
  const m = menuEl(); if (!m || m.hidden || !menuFor) return;
  m.querySelectorAll('[data-mi]').forEach(b => { const t = (b.textContent || '').trim(); if (CHANGES.test(t) && !b.dataset.fmLockoff){ b.dataset.fmLockoff = '1'; b.setAttribute('aria-disabled', 'true'); b.title = `${nameOf(menuFor.dataset.fmLockkey)} is locked`; } });
}
function watchMenu(){
  const m = menuEl(); if (!m || m.dataset.fmHold) return; m.dataset.fmHold = '1';
  new MutationObserver(() => markMenu()).observe(m, {childList: true, attributes: true, attributeFilter: ['hidden']});
  m.addEventListener('click', e => { const b = e.target.closest('[data-fm-lockoff]'); if (b && menuFor){ e.preventDefault(); e.stopImmediatePropagation(); refuse(menuFor, (b.textContent || '').trim().toLowerCase()); } }, true);
}

// ------------------------------------------------------------ the backstop: every road to the shelves and tiles
let shot = {};
function snap(){
  if (typeof state === 'undefined') return;
  shot = {}; for (const s of ['vals', 'rows', 'filters']) shot['shelf:' + s] = (state[s] || []).slice();
  (state.dash || []).forEach((t, i) => { shot['tile:' + t.title] = {t, i}; });
}
function guard(){
  if (!on() || typeof state === 'undefined') return;
  const put = [];
  for (const s of ['vals', 'rows', 'filters']){ const k = 'shelf:' + s; if (locks.has(k) && shot[k] && JSON.stringify(state[s]) !== JSON.stringify(shot[k])){ state[s] = shot[k].slice(); put.push(k); } }
  for (const k of locks) if (k.startsWith('tile:') && shot[k] && state.dash && !state.dash.includes(shot[k].t)){ state.dash.splice(Math.min(shot[k].i, state.dash.length), 0, shot[k].t); put.push(k); }
  if (put.length){ cue('refuse'); say(`${put.map(nameOf).join(' and ')} ${put.length > 1 ? 'are' : 'is'} locked, so ${put.length > 1 ? 'they were' : 'it was'} kept as ${put.length > 1 ? 'they were' : 'it was'}.`); }
  snap();
}
function wrap(){
  for (const n of ['renderAll', 'renderBuild', 'renderDash']){
    const f = window[n]; if (typeof f !== 'function' || f.fmHold) continue;
    const w = function(){ guard(); const r = f.apply(this, arguments); paint(); return r; }; w.fmHold = true; window[n] = w;
  }
  snap(); paint(); watchMenu();
}
wrap(); document.addEventListener('DOMContentLoaded', wrap); window.addEventListener('load', wrap);
F.on(f => { if (f === 'hold'){ snap(); paint(); } });
F.hold = {locked: id => isLocked('panel:' + id), isLocked, toggle, keys: () => [...locks], paint, guard, clear: () => { locks = new Set(); keep(); paint(); }};
})();
