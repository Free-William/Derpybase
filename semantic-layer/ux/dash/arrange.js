// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Arrange the dashboard, and reach every mark by keyboard. What a move is, which keys do what and how the feel is tuned
// are rows (dash/moves.csv, dash/move_keys.csv, dash/move_tunings.csv); this file only reads them.
//  - Moving a tile: drag it by its title or its ⠿ grip (the other tiles slide out of the way, as cards do in a hand),
//    let go to put it down, Escape while dragging puts it back. The keyboard does the same: Enter or Space on the grip
//    picks the tile up, the arrows carry it (left and right one place, up and down a row of the grid, Home and End to
//    the ends), Enter or Space puts it down, Escape puts it back. The right-click menu on a tile (or Shift+F10 on its
//    grip) and Ctrl K offer the rows with menu or command set: Move earlier, Move later, Move to the top, to the end.
//    Order is state.dash's order, so Present, every export and Ctrl+S follow it. A locked tile (forms/hold.js) is not
//    moved, and says so.
//  - Marks: every chart in a tile is one tab stop (a roving tabindex). Bars, points, treemap and icicle blocks, Sankey
//    nodes and table cells are each focusable; the arrows walk them (move_keys.csv, mode marks), the tooltip and the
//    chart's sound follow the focused mark, and Enter or Space cross-filters exactly as a click does (dash.js). The
//    tile remembers which mark had focus across redraws.
// Less motion (FEEL.calm or the system setting): no sliding, no lift and no settle pulse; the carried tile still
// follows the pointer, because that motion is the person's own hand.
(function(){
'use strict';
const R = window.DASH_MOVE_ROWS; if (!R || typeof renderDash !== 'function' || !window.DASH) return;
const DS = window.DASH, $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const MOVES = Object.fromEntries(R.moves.map(m => [m.id, m]));
const KEYS = {}; R.keys.forEach(k => { (KEYS[k.mode] = KEYS[k.mode] || {})[k.key] = k.action; });
const T = Object.fromEntries(R.tunings.map(r => [r.name, +r.value]));
const calm = () => { try { return window.FEEL && FEEL.calm ? FEEL.calm() : matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const speak = t => { try { typeof say === 'function' ? say(t) : (window.FEEL && FEEL.announce && FEEL.announce(t)); } catch (e) {} try { typeof toast === 'function' && toast(t); } catch (e) {} DM.said = t; };
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const host = () => document.getElementById('tiles');
const tileEl = i => document.querySelector(`#tiles .tile[data-ti="${i}"]`);
const DM = window.DASHMOVE = {rows: R, carry: null, drag: null, said: ''};

// ------------------------------------------------------------ the move itself: one row of moves.csv
// The grid's columns are read off the page (how many tiles share the first tile's row), so up and down follow what
// the person sees at any window size.
const cols = () => { const ts = $$('#tiles .tile[data-ti]'); if (!ts.length) return 1; const y = ts[0].offsetTop; return Math.max(1, ts.filter(e => e.offsetTop === y).length); };
function target(i, id){
  const n = state.dash.length, to = (MOVES[id] || {}).to; if (to == null) return null;
  const j = to === 'first' ? 0 : to === 'last' ? n - 1 : to === '-row' ? i - cols() : to === '+row' ? i + cols() : i + +to;
  return j < 0 || j >= n || j === i ? null : j;
}
const locked = i => { const el = tileEl(i); return !!(el && el.classList.contains('fm-locked')); };
const place = (j, n) => `${j + 1} of ${n}`;
DM.target = target;
// FLIP: where each tile (by its object) stood before a redraw, so the tiles slide from there to their new places
const rects = () => new Map(state.dash.map((t, k) => { const el = tileEl(k); return [t, el ? el.getBoundingClientRect() : null]; }));
function slide(before, skip){
  if (calm() || !before) return;
  state.dash.forEach((t, k) => { const el = tileEl(k), a = before.get(t); if (!el || !a || t === skip) return; const b = el.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top; if (!dx && !dy) return;
    el.style.transition = 'none'; el.style.transform = `translate(${dx}px,${dy}px)`; void el.offsetWidth;
    el.style.transition = `transform ${T.slide_ms || 170}ms cubic-bezier(.2,.8,.2,1)`; el.style.transform = '';
    setTimeout(() => { el.style.transition = ''; }, (T.slide_ms || 170) + 40); });
}
function settle(j){ const el = tileEl(j); if (!el || calm()) return; el.style.setProperty('--dmv-settle', (T.settle_ms || 260) + 'ms'); el.classList.remove('dmv-settle'); void el.offsetWidth; el.classList.add('dmv-settle'); setTimeout(() => el.classList.remove('dmv-settle'), (T.settle_ms || 260) + 60); }
// Move tile i by a moves.csv row. Returns its new index, or null when refused (locked, or already at that end).
DM.move = function(i, id, o){
  o = o || {}; const n = state.dash.length, t = state.dash[i]; if (!t || !MOVES[id]) return null;
  if (locked(i)){ cue('refuse'); speak(`“${t.title}” is locked, so moving it was refused. Press its lock to open it.`); return null; }
  const j = target(i, id);
  if (j == null){ cue('refuse'); speak(`“${t.title}” can’t go ${MOVES[id].label.replace(/^Move /, '').toLowerCase()}: it is ${place(i, n)}.`); return null; }
  const before = rects();
  state.dash.splice(i, 1); state.dash.splice(j, 0, t); renderDash(); slide(before);
  if (!o.quiet){ cue(MOVES[id].cue || 'tick'); speak(`“${t.title}” moved: now ${place(j, n)}.`); }
  if (!o.carry) settle(j);
  return j;
};
DM.moveTo = function(i, j){ const n = state.dash.length, t = state.dash[i]; if (!t || j < 0 || j >= n) return null; if (j === i) return i; if (locked(i)){ cue('refuse'); speak(`“${t.title}” is locked, so moving it was refused. Press its lock to open it.`); return null; }
  state.dash.splice(i, 1); state.dash.splice(j, 0, t); return j; };

// ------------------------------------------------------------ each redraw: grips on the tiles, one tab stop per chart
const MARKS = 'svg [data-cfd], td[data-cfd]';
const markId = m => m.dataset.cfk || `${m.dataset.cfd}=${m.dataset.cfv}#${m.dataset.dv || ''}`;
const tileKey = t => t ? (t.id != null ? 't' + t.id : t.title) : '';
const ACTIVE = new Map();   // tile -> the mark that last had focus in it
function marksOf(el){ return $$(MARKS, el).filter(m => !m.closest('[aria-hidden="true"]') && m.getClientRects().length); }
function decorate(){
  $$('#tiles .tile[data-ti]').forEach(el => {
    const i = +el.dataset.ti, t = state.dash[i]; if (!t) return;
    const tb = el.querySelector(':scope > .tb');
    if (tb && !tb.querySelector('.dmv-grip')){ const g = document.createElement('button'); g.type = 'button'; g.className = 'dmv-grip'; g.dataset.tmove = i;
      g.setAttribute('aria-roledescription', 'move handle'); g.setAttribute('aria-pressed', 'false');
      g.setAttribute('aria-label', `Move “${t.title}”, ${place(i, state.dash.length)}. Drag it, or press Enter and use the arrow keys`);
      g.title = 'Drag to move this tile, or press Enter and use the arrow keys (right-click for more)'; g.innerHTML = '<span aria-hidden="true">⠿</span>'; tb.prepend(g); }
    const h = el.querySelector(':scope > h5'); if (h) h.classList.add('dmv-handle');
    const C = DM.carry; if (C && C.t === t){ el.classList.add('dmv-carry'); const g = el.querySelector('.dmv-grip'); g && g.setAttribute('aria-pressed', 'true'); }
    // marks: the active one is the tile's tab stop; a chart's own svg steps aside so Tab doesn't stop twice
    const ms = marksOf(el); if (!ms.length) return;
    const want = ACTIVE.get(tileKey(t)); let a = ms.findIndex(m => markId(m) === want); if (a < 0) a = 0;
    ms.forEach((m, k) => { m.setAttribute('tabindex', k === a ? '0' : '-1'); m.dataset.dmv = k;
      if (m.matches('svg *')){ m.setAttribute('role', 'button'); m.setAttribute('aria-pressed', String(m.classList.contains('dsl-sel')));
        if (m.dataset.dv != null){ if (m.dataset.dmvLab == null) m.dataset.dmvLab = m.getAttribute('aria-label') || ''; m.setAttribute('aria-label', `${m.dataset.dmvLab}. ${k + 1} of ${ms.length}. Enter cross-filters the other tiles`); } } });
    $$('svg.dv-svg[tabindex="0"]', el).forEach(s => { if (s.querySelector('[data-dmv]')) s.setAttribute('tabindex', '-1'); });
  });
}
DM.decorate = decorate;
const baseRender = renderDash;
renderDash = function(){ const r = baseRender.apply(this, arguments); try { decorate(); } catch (e) { console.error(e); } return r; };

// ------------------------------------------------------------ marks: arrows walk them, the tooltip and sound follow
function focusMark(el, m){
  const ms = marksOf(el); ms.forEach(x => x.setAttribute('tabindex', x === m ? '0' : '-1'));
  const t = state.dash[+el.dataset.ti]; ACTIVE.set(tileKey(t), markId(m));
  m.focus({preventScroll: true}); if (m.scrollIntoView) m.scrollIntoView({block: 'nearest', inline: 'nearest'});
}
document.addEventListener('keydown', e => {
  const m = e.target && e.target.closest && e.target.closest('#tiles [data-dmv]'); if (!m || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  const act = (KEYS.marks || {})[e.key]; if (!act) return;
  const el = m.closest('.tile[data-ti]'), ms = marksOf(el), k = ms.indexOf(m), n = ms.length; if (k < 0) return;
  const j = act === 'next' ? Math.min(n - 1, k + 1) : act === 'prev' ? Math.max(0, k - 1) : act === 'first' ? 0 : act === 'last' ? n - 1 : act === 'next10' ? Math.min(n - 1, k + 10) : act === 'prev10' ? Math.max(0, k - 10) : k;
  e.preventDefault(); e.stopPropagation();   // the chart's own svg handler walks a class, not focus: this replaces it in tiles
  if (j === k){ cue('refuse'); return; }
  focusMark(el, ms[j]);
}, true);
// a focused mark looks and sounds like a hovered one: the chart's tooltip, its ring and its note
document.addEventListener('focusin', e => {
  const m = e.target && e.target.closest && e.target.closest('#tiles [data-dmv]'); if (!m) return;
  m.classList.add('dv-focus'); const b = m.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + Math.min(b.height / 2, 8);
  try { m.dispatchEvent(new MouseEvent('mousemove', {bubbles: true, clientX: x, clientY: y})); } catch (er) {}
  try { m.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, clientX: x, clientY: y})); } catch (er) {}
  const el = m.closest('.tile[data-ti]'), t = el && state.dash[+el.dataset.ti]; if (t) ACTIVE.set(tileKey(t), markId(m));
});
document.addEventListener('focusout', e => {
  const m = e.target && e.target.closest && e.target.closest('#tiles [data-dmv]'); if (!m) return; m.classList.remove('dv-focus');
  const el = m.closest('.tile[data-ti]'); if (el && !(e.relatedTarget && el.contains(e.relatedTarget) && e.relatedTarget.matches('[data-dmv]'))) try { el.dispatchEvent(new MouseEvent('mouseleave')); } catch (er) {}
});

// ------------------------------------------------------------ keyboard carry: the grip picks the tile up
function lift(i){
  const t = state.dash[i]; if (!t) return;
  if (locked(i)){ cue('refuse'); speak(`“${t.title}” is locked, so moving it was refused. Press its lock to open it.`); return; }
  DM.carry = {t, from: i}; decorate(); cue('unsnap');
  speak(`Picked up “${t.title}”, ${place(i, state.dash.length)}. Arrow keys move it, Enter or Space puts it down, Escape puts it back.`);
}
function grip(t){ const k = state.dash.indexOf(t); const g = k < 0 ? null : document.querySelector(`#tiles .tile[data-ti="${k}"] .dmv-grip`); g && g.focus({preventScroll: false}); return k; }
function drop(back){
  const C = DM.carry; if (!C) return; DM.carry = null; let k = state.dash.indexOf(C.t), n = state.dash.length;
  if (back && k !== C.from){ const before = rects(); state.dash.splice(k, 1); state.dash.splice(C.from, 0, C.t); renderDash(); slide(before); k = C.from; }
  else renderDash();
  $$('#tiles .dmv-carry').forEach(x => x.classList.remove('dmv-carry'));
  grip(C.t); settle(k);
  if (back){ cue('close'); speak(`“${C.t.title}” put back: ${place(k, n)}.`); }
  else { cue('snap'); speak(k === C.from ? `“${C.t.title}” put down where it was: ${place(k, n)}.` : `“${C.t.title}” put down: now ${place(k, n)}.`); }
}
DM.lift = lift; DM.drop = drop;
document.addEventListener('keydown', e => {
  const g = e.target && e.target.closest && e.target.closest('#tiles .dmv-grip'); if (!g || e.altKey || e.ctrlKey || e.metaKey) return;
  const i = +g.closest('.tile[data-ti]').dataset.ti, C = DM.carry;
  if (!C || C.t !== state.dash[i]){ if ((KEYS.grip || {})[e.key] === 'lift'){ e.preventDefault(); e.stopPropagation(); if (C) drop(); lift(+g.closest('.tile[data-ti]').dataset.ti); } return; }
  const act = (KEYS.carry || {})[e.key]; if (!act) return;
  if (act === 'drop'){ if (e.key !== 'Tab') e.preventDefault(); e.stopPropagation(); if (e.key === 'Tab'){ DM.carry = null; $$('#tiles .dmv-carry').forEach(x => x.classList.remove('dmv-carry')); $$('#tiles .dmv-grip[aria-pressed="true"]').forEach(x => x.setAttribute('aria-pressed', 'false')); cue('snap'); speak(`“${C.t.title}” put down: ${place(i, state.dash.length)}.`); return; } drop(); return; }
  e.preventDefault(); e.stopPropagation();
  if (act === 'cancel'){ drop(true); return; }
  if (MOVES[act]){ const j = DM.move(i, act, {carry: true}); if (j != null) grip(C.t); }
}, true);
// a grip pressed by a mouse without a drag says how it works; a keyboard press (detail 0) is handled on keydown
document.addEventListener('click', e => {
  const g = e.target && e.target.closest && e.target.closest('#tiles .dmv-grip'); if (!g) return;
  e.preventDefault(); e.stopPropagation(); if (DM.justDragged || e.detail === 0) return;
  speak('Drag the tile by this grip or its title to move it. Or press Enter here and use the arrow keys; right-click for Move to the top.');
}, true);
document.addEventListener('pointerdown', e => { if (DM.carry && !(e.target.closest && e.target.closest('.dmv-carry .dmv-grip'))) drop(); }, true);

// ------------------------------------------------------------ dragging with a pointer
// The carried tile follows the pointer; when the pointer is over another tile's place, the carried tile takes that
// place in the page (the DOM order changes, nothing is redrawn) and the others slide. Letting go commits the order to
// state.dash and redraws once; Escape, or a tile that is locked, leaves state.dash as it was.
function layout(el){ const op = el.offsetParent || document.body, o = op.getBoundingClientRect(); return {x: o.left + el.offsetLeft - op.scrollLeft, y: o.top + el.offsetTop - op.scrollTop, w: el.offsetWidth, h: el.offsetHeight}; }
function follow(D, x, y){ const L = layout(D.el), s = calm() ? 1 : (T.lift_scale || 1.02); D.el.style.transform = `translate(${x - D.ox - L.x}px,${y - D.oy - L.y}px) scale(${s})`; }
function startDrag(D, e){
  const t = state.dash[D.i];
  if (locked(D.i)){ cue('refuse'); speak(`“${t.title}” is locked, so moving it was refused. Press its lock to open it.`); DM.drag = null; return false; }
  const L = layout(D.el); D.ox = D.x - L.x; D.oy = D.y - L.y; D.on = true; D.cur = D.i;
  D.el.classList.add('dmv-lift'); document.body.classList.add('dmv-dragging'); D.el.style.transition = 'none';
  try { D.el.setPointerCapture(e.pointerId); } catch (er) {}
  cue('unsnap'); speak(`Carrying “${t.title}”. Let go to put it down, Escape puts it back.`); return true;
}
function dragTo(D, x, y){
  const others = $$('#tiles .tile[data-ti]').filter(el => el !== D.el);
  const over = others.find(el => { const L = layout(el); return x >= L.x && x <= L.x + L.w && y >= L.y && y <= L.y + L.h; });
  if (over){ const all = $$('#tiles .tile[data-ti]'), k = all.indexOf(over), me = all.indexOf(D.el);
    if (k !== me){ const before = new Map(others.map(el => [el, el.getBoundingClientRect()]));
      if (k > me) over.after(D.el); else over.before(D.el);
      D.cur = $$('#tiles .tile[data-ti]').indexOf(D.el); cue('tick');
      if (!calm()) others.forEach(el => { const a = before.get(el), b = el.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top; if (!dx && !dy) return;
        el.style.transition = 'none'; el.style.transform = `translate(${dx}px,${dy}px)`; void el.offsetWidth; el.style.transition = `transform ${T.slide_ms || 170}ms cubic-bezier(.2,.8,.2,1)`; el.style.transform = ''; }); } }
  follow(D, x, y);
}
function endDrag(D, cancel){
  DM.drag = null; document.body.classList.remove('dmv-dragging'); if (!D.on) return;
  DM.justDragged = true; setTimeout(() => { DM.justDragged = false; }, 60);
  const t = state.dash[D.i], n = state.dash.length, from = D.el.getBoundingClientRect();
  const j = cancel ? D.i : D.cur; if (!cancel && j !== D.i) DM.moveTo(D.i, j);
  renderDash();
  const el = tileEl(j);
  if (el && !calm()){ const b = el.getBoundingClientRect(); el.style.transition = 'none'; el.style.transform = `translate(${from.left - b.left}px,${from.top - b.top}px)`; void el.offsetWidth; el.style.transition = `transform ${T.slide_ms || 170}ms cubic-bezier(.2,.8,.2,1)`; el.style.transform = ''; setTimeout(() => { el.style.transition = ''; settle(j); }, T.slide_ms || 170); }
  if (cancel){ cue('close'); speak(`“${t.title}” put back: ${place(D.i, n)}.`); }
  else if (j === D.i){ cue('close'); speak(`“${t.title}” is where it was: ${place(j, n)}.`); }
  else { cue('snap'); speak(`“${t.title}” put down: now ${place(j, n)}.`); }
}
document.addEventListener('pointerdown', e => {
  if (e.button !== 0 || DM.drag) return; const h = e.target.closest && e.target.closest('#tiles .tile[data-ti] > h5, #tiles .dmv-grip'); if (!h) return;
  const el = h.closest('.tile[data-ti]'); DM.drag = {el, i: +el.dataset.ti, x: e.clientX, y: e.clientY, on: false};
  if (h.classList.contains('dmv-grip')) e.preventDefault();   // the grip never takes focus from a press, only from Tab
});
document.addEventListener('pointermove', e => {
  const D = DM.drag; if (!D) return;
  if (!D.on){ if (Math.hypot(e.clientX - D.x, e.clientY - D.y) < (T.threshold || 5)) return; if (!startDrag(D, e)) return; }
  e.preventDefault(); dragTo(D, e.clientX, e.clientY);
});
document.addEventListener('pointerup', () => { const D = DM.drag; if (D) endDrag(D, false); });
document.addEventListener('pointercancel', () => { const D = DM.drag; if (D) endDrag(D, true); });
document.addEventListener('keydown', e => { const D = DM.drag; if (D && D.on && e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); endDrag(D, true); } }, true);
DM.dragStart = (D, e) => startDrag(D, e); DM.dragTo = dragTo; DM.dragEnd = endDrag;

// ------------------------------------------------------------ the right-click menu and Ctrl K: the rows with menu / command
function items(i){
  const n = state.dash.length; if (n < 2) return [];
  return R.moves.filter(m => m.menu === '1').map(m => { const j = target(i, m.id);
    return {ic: m.icon, t: m.label, off: j == null, why: j == null ? `It is already ${place(i, n)}` : m.about, run: () => { const k = DM.move(i, m.id); if (k != null) grip(state.dash[k]); }}; });
}
DM.items = items;
(function hook(){
  const D = window.DOCK; if (!D || !D.MENUS) return setTimeout(hook, 200);
  const m = D.MENUS.find(x => x.sel === '#tiles .tile[data-ti]'); if (!m || m.moves) return;
  const of = m.of; m.moves = true;
  m.of = (el, target) => { const spec = of(el, target); if (!spec || !spec.items) return spec; const at = spec.items.lastIndexOf('-'), mv = items(+el.dataset.ti);
    if (mv.length) spec.items.splice(at < 0 ? spec.items.length : at, 0, '-', ...mv); return spec; };
})();
if (typeof commands === 'function'){ const was = commands; commands = function(){
  const out = [];
  if (state.dash.length > 1) state.dash.forEach((t, i) => R.moves.filter(m => m.command === '1' && target(i, m.id) != null).forEach(m => out.push({k: 'Dashboard', t: `${m.label}: ${t.title}`, d: m.about, w: m.words,
    run: () => { if (state.tab !== 'dash' && typeof switchTab === 'function') switchTab('dash'); const k = DM.move(state.dash.indexOf(t), m.id); if (k != null) grip(state.dash[k]); }})));
  return [...out, ...was.apply(this, arguments)]; }; }

if (state.tab === 'dash') renderDash(); else try { decorate(); } catch (e) {}
})();
