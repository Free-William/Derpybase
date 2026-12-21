// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Move: pick up a panel, carry it, and let it snap into place. What can move is rows (forms/movables.csv), where it can
// go and which panels each place accepts is rows (forms/zones.csv), and every number that tunes the feel is a row
// (forms/move_tunings.csv). Where each panel sits is rows too: {id, zone, pos, x, y}, kept in localStorage "derpy-move".
//  - Panels are never taken out of the page's own markup (nothing is reparented). The page styles them with child
//    selectors (#buildpane>.shelves and the like) and other modules put some of them back where they belong when they
//    redraw, so a docked panel stays exactly where it is in the page and is only shown somewhere else: Build's own
//    panels fixed to the window while the Build page gives up the room they take (so the chart's own fit still adds up),
//    and the three edge panels (Data panel, Field pages, Tools bar) by swapping the page's grid columns and edges.
//  - A panel moves only when the person moves it. Undo (the button, or Ctrl+Z while Arrange or the Undo button is up)
//    puts the last move back, and Reset layout takes every mark this file made off the page again.
//  - Outside Arrange nothing looks different. Arrange (the button in the header, or the key in move_tunings.csv)
//    outlines every panel and gives it a grip; a resting pointer also shows a small grip beside a Build panel.
//  - A drag shows a copy of the panel under the pointer, lights the zone it would snap to and the shape it would take
//    there; letting go settles it in with one soft pulse, floats it where it was let go of (snapped to the page's edge
//    or another floating panel when close), or, outside every zone, sends it back with a still red outline (no shake).
//    With less motion there is no flight, only outlines.
//  - Keyboard: in Arrange, Tab reaches each grip; arrow keys carry the panel to the neighbouring zone (neighbours are
//    columns of zones.csv) and say its name in an aria-live region, Enter puts it down, Escape cancels. A controller
//    does the same through forms/pad.js: the rows in forms/move_pad.csv are added to its regions.
//  - ?move=off opens with every panel home, reads no saved rows and saves nothing (checks and recorders).
// Only the Build tab is touched: on every other tab the page is as it ships.
(function(){
'use strict';
const ROWS = window.FORMS_ROWS; if (!ROWS || !ROWS.movables || !ROWS.zones || !window.FORMS) return;
const KEY = 'derpy-move', body = document.body, $ = s => document.querySelector(s);
const T = Object.fromEntries((ROWS.move_tunings || []).map(r => [r.name, r.value !== '' && !isNaN(+r.value) ? +r.value : r.value]));
const tune = (k, d) => (k in T ? T[k] : d);
const ZONES = ROWS.zones.map(z => Object.assign({}, z, {order: +z.order || 0, size: +z.size || 0})).sort((a, b) => a.order - b.order);
const Z = Object.fromEntries(ZONES.map(z => [z.zone, z]));
ZONES.forEach(z => { z.accepts = String(z.accepts || '').split(/\s+/).filter(Boolean); });
// which zones a panel may go to is read off the zones' own rows (their accepts column)
const MOV = ROWS.movables.map(m => Object.assign({}, m, {zones: ZONES.filter(z => z.accepts.includes(m.id)).map(z => z.zone), floatW: +m.float_w || 0}));
const M = Object.fromEntries(MOV.map(m => [m.id, m]));
const BL = 'beside-left', BR = 'beside-right', DOCKS = ['top', 'bottom', BL, BR];
const EDGE = MOV.filter(m => m.host === 'main'), PAGE = MOV.filter(m => m.host === 'build');
const typing = t => !!(t && t.matches && t.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]),textarea,select,[contenteditable]'));
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const OFF = new URLSearchParams(location.search).get('move') === 'off';
const calm = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
const play = n => { if (window.FEEL && FEEL.play) try { FEEL.play(n); } catch (e) {} };
// said aloud through this module's own aria-live region (#mvlive), emptied first so the same words are said again
const say = t => { S.said = t; live.textContent = ''; clearTimeout(say.h); say.h = setTimeout(() => { live.textContent = t; }, 40); };
const note = t => { try { toast(t); } catch (e) {} };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
// CSS asks the same question through a class, so the page's own Less motion switch quiets the outlines too
const calmClass = () => body.classList.toggle('mvcalm', calm());

// ------------------------------------------------------------ where each panel is: rows
const at = {};   // id -> {zone, pos, x, y}
const home = m => ({zone: m.home, pos: 0, x: null, y: null});
MOV.forEach(m => { at[m.id] = home(m); });
if (!OFF){
  let saved = null; try { saved = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { saved = null; }
  // a saved row that names a panel or a zone this page no longer allows is dropped, not obeyed
  (saved && Array.isArray(saved.rows) ? saved.rows : []).forEach(r => { const m = M[r.id]; if (m && m.zones.includes(r.zone)) at[r.id] = {zone: r.zone, pos: +r.pos || 0, x: r.x == null ? null : +r.x, y: r.y == null ? null : +r.y}; });
}
const S = {arrange: false, drag: null, kb: null, said: '', geo: {t: 0, b: 0, l: 0, r: 0}};
const live = document.createElement('div'); live.id = 'mvlive'; live.setAttribute('role', 'status'); live.setAttribute('aria-live', 'polite'); live.setAttribute('aria-atomic', 'true'); body.appendChild(live);
const persist = () => {
  if (OFF) return;
  const rows = MOV.filter(m => at[m.id].zone !== m.home).map(m => Object.assign({id: m.id}, at[m.id]));
  try { rows.length ? localStorage.setItem(KEY, JSON.stringify({v: 1, rows})) : localStorage.removeItem(KEY); } catch (e) {}
};

// ------------------------------------------------------------ geometry
// the element a row names; a Build panel counts only while it is a direct child of the Build page, so a strip that
// another tab has borrowed (the Tools strip goes to Flows) is never placed from here
function elOf(id){
  const m = M[id]; if (!m) return null; const e = $(m.selector);
  if (!e || (m.host === 'build' && (!e.parentElement || e.parentElement.id !== 'buildpane'))) return null;
  return e;
}
const shown = e => !!e && e.getClientRects().length > 0;
const rect = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, w: r.width, h: r.height}; };
const inside = (p, r) => r && p.x >= r.x && p.x <= r.x + r.w && p.y >= r.y && p.y <= r.y + r.h;
const staged = () => body.getAttribute('data-fm-shell') === 'stage';   // Stage keeps the panels behind its two edge tabs, so nothing is carried there
const active = () => typeof state !== 'undefined' && state.tab === 'build' && innerWidth >= tune('min_width', 1000) && !body.classList.contains('dfull') && !staged();
// the column of the window the Build page stands in, from under the header to the window's foot
function frame(){
  const pane = $('.pane.center'), main = $('.main'); if (!pane || !main) return null;
  const pr = pane.getBoundingClientRect(), mr = main.getBoundingClientRect();
  const x1 = pr.left + pane.clientLeft + pane.clientWidth;
  // the Tools tab hangs on the window's right edge: the right column stops short of it rather than hide under it
  let xr = x1, xl = pr.left; const tab = $('#adtab');
  if (tab && shown(tab)){ const tr = tab.getBoundingClientRect(); if (tr.left < x1 && tr.right >= x1 - 2) xr = tr.left - 4; else if (tr.right > xl && tr.left <= xl + 2) xl = tr.right + 4; }
  return {x0: pr.left, x1, xr, xl, y0: mr.top, y1: Math.min(mr.bottom, innerHeight), pane};
}
function setVar(e, k, v){ const s = v == null ? '' : Math.round(v) + 'px'; if (e.style.getPropertyValue(k) !== s){ s ? e.style.setProperty(k, s) : e.style.removeProperty(k); return true; } return false; }
function unplace(e){ delete e.dataset.mvz; delete e.dataset.mvflow; ['--mvx', '--mvy', '--mvw', '--mvh'].forEach(k => e.style.removeProperty(k)); }
const inZone = z => PAGE.filter(m => at[m.id].zone === z).sort((a, b) => at[a.id].pos - at[b.id].pos);

// Lay every panel out from the rows. Top and bottom docks stack across the page's full width and take their height
// off the page (so the chart, which fits itself to what is left, never hides under them); side columns stand between
// them and take their width off the page; floating panels stay where they were left, clamped inside the window.
function layout(){
  const live = active(), g = {t: 0, b: 0, l: 0, r: 0};
  body.classList.toggle('mvb', typeof state !== 'undefined' && state.tab === 'build');
  // the edge panels: one attribute each on <body>, only while away from home; move.css swaps the columns and edges
  for (const m of EDGE){ const z = live ? at[m.id].zone : m.home; if (z !== m.home) body.dataset['mv' + m.id] = z; else delete body.dataset['mv' + m.id]; }
  const fr = live ? frame() : null, gap = tune('gap', 8), m0 = tune('margin', 8);
  const by = {top: [], bottom: [], [BL]: [], [BR]: [], float: []};
  // when the page has become too narrow for the columns beside the chart (an edge panel opened, the window shrank),
  // their panels are shown at home until there is room again; the rows are kept
  const sides = !!fr && fr.x1 - fr.x0 - tune('side_min', 200) * [BL, BR].filter(z => inZone(z).some(m => elOf(m.id))).length >= tune('main_min', 520);
  for (const m of PAGE){
    const e = elOf(m.id); if (!e) continue;
    let z = live && fr ? at[m.id].zone : 'flow';
    if ((z === BL || z === BR) && !sides) z = 'flow';
    if (z === 'flow' || !by[z]){ unplace(e); continue; }
    e.dataset.mvz = z; e.dataset.mvflow = Z[z].flow === 'free' ? (m.float_as || 'row') : Z[z].flow; by[z].push({m, e});
  }
  for (const z in by) by[z].sort((a, b) => at[a.m.id].pos - at[b.m.id].pos);
  const any = Object.values(by).some(a => a.length);
  body.classList.toggle('mvon', !!any);
  if (fr && any){
    const W = fr.x1 - fr.x0, H = fr.y1 - fr.y0;
    // each panel in the top and bottom docks gets the height it needs; only when together they would take more than
    // their share of the page are the tallest cut down (evenly), and a panel that is cut scrolls inside itself
    const tb = by.top.concat(by.bottom); tb.forEach(({e}) => { setVar(e, '--mvx', fr.x0); setVar(e, '--mvw', W); setVar(e, '--mvh', H); });
    const need = tb.map(({e}) => e.offsetHeight), give = share(need, Math.max(60 * tb.length, H * tune('dock_share', .45)));
    tb.forEach(({e}, i) => setVar(e, '--mvh', give[i]));
    const stack = (list, fromTop) => { let used = 0; for (const {e} of list){ const h = e.offsetHeight; setVar(e, '--mvy', fromTop ? fr.y0 + used : fr.y1 - used - h); used += h; } return used; };
    g.t = stack(by.top, true); g.b = stack(by.bottom, false);
    const y0 = fr.y0 + g.t, y1 = fr.y1 - g.b, cols = colWidths(W, by[BL].length, by[BR].length), side = (list, z) => {
      if (!list.length) return 0;
      const w = cols[z], each = (y1 - y0 - gap * (list.length + 1)) / list.length;
      let y = y0 + gap; for (const {e} of list){ setVar(e, '--mvw', w - gap * 2); setVar(e, '--mvh', Math.max(48, each)); setVar(e, '--mvx', z === BL ? fr.xl + gap : fr.xr - w + gap); setVar(e, '--mvy', y); y += e.offsetHeight + gap; }
      return w;
    };
    g.l = side(by[BL], BL); g.r = side(by[BR], BR); if (g.l) g.l += fr.xl - fr.x0; if (g.r) g.r += fr.x1 - fr.xr;
    for (const {m, e} of by.float){
      const a = at[m.id], w = Math.max(120, Math.min(m.floatW || e.offsetWidth || 480, W - m0 * 2)), H = fr.y1 - fr.y0;
      setVar(e, '--mvw', w); setVar(e, '--mvh', H - m0 * 2);
      const h = Math.min(e.offsetHeight, H - m0 * 2);
      // never let go of off screen: a floating panel stays over the Build page (not the header or the edge panels),
      // whole when it fits, and is put back there when the window or the page beside it changes size
      a.x = Math.round(clamp(a.x == null ? fr.x0 + 40 : a.x, fr.x0 + m0, Math.max(fr.x0 + m0, fr.x1 - w - m0))); a.y = Math.round(clamp(a.y == null ? fr.y0 + 40 : a.y, fr.y0 + m0, Math.max(fr.y0 + m0, fr.y1 - h - m0)));
      setVar(e, '--mvx', a.x); setVar(e, '--mvy', a.y); setVar(e, '--mvh', fr.y1 - a.y - m0);
    }
  }
  let moved = false;
  for (const [k, v] of [['--mvt', g.t], ['--mvb', g.b], ['--mvl', g.l], ['--mvr', g.r]]) moved = setVar(body, k, any && v ? v : null) || moved;
  S.geo = g;
  return moved;
}
// heights for a budget: everyone gets what they need if it fits; otherwise the tallest are levelled down until it does
function share(need, budget){
  const give = need.slice(); let over = give.reduce((a, b) => a + b, 0) - budget;
  while (over > .5){
    const top = Math.max(...give), tops = give.filter(v => v === top).length, next = Math.max(0, ...give.filter(v => v < top)), cut = Math.min(top - next, over / tops);
    for (let i = 0; i < give.length; i++) if (give[i] === top) give[i] = top - cut;
    over -= cut * tops;
  }
  return give.map(Math.ceil);
}
// the side columns' widths: each as its row asks, narrowed together (never below side_min) so the chart keeps main_min
function colWidths(W, nl, nr){
  const want = z => Math.min(Z[z].size || 260, W * tune('side_share', .34));
  let l = nl ? want(BL) : 0, r = nr ? want(BR) : 0;
  const room = Math.max(0, W - tune('main_min', 520)), lo = tune('side_min', 200);
  if (l + r > room){ const k = room / (l + r); l = l && Math.max(lo, l * k); r = r && Math.max(lo, r * k); }
  return {[BL]: l, [BR]: r};
}
// a side column may be taken only while the chart keeps its room beside it
function roomFor(id, zone){
  if (zone !== BL && zone !== BR) return true;
  const fr = frame(); if (!fr) return true;
  const other = zone === BL ? BR : BL, both = inZone(other).some(m => m.id !== id && elOf(m.id));
  return fr.x1 - fr.x0 - tune('side_min', 200) * (both ? 2 : 1) >= tune('main_min', 520);
}
// lay out, and if that changed the room the chart has, let the Build page draw again into the new room
let busy = false;
function relayout(){
  if (busy) return; busy = true;
  const sig = () => EDGE.map(m => body.dataset['mv' + m.id] || '').join() + JSON.stringify(S.geo);
  try { const was = sig(); layout(); if (was !== sig() && state.tab === 'build' && base.build) base.build(); layout(); }
  catch (e) { console.error('move layout', e); } finally { busy = false; }
}

// ------------------------------------------------------------ the rows' own API
function renumber(z){ inZone(z).forEach((m, i) => { at[m.id].pos = i; }); }
function where(id){ return at[id] ? Object.assign({}, at[id]) : null; }
// Undo: every move by the person leaves the rows as they were before it on a stack; one press puts them back.
const UNDO = [], rowsNow = () => JSON.stringify(at);
function remember(before, tag){
  if (before === rowsNow()) return;
  const last = UNDO[UNDO.length - 1]; if (tag && last && last.tag === tag){ paintUndo(); return; }   // a run of nudges is one move
  UNDO.push({rows: before, tag}); while (UNDO.length > tune('undo_depth', 30)) UNDO.shift(); paintUndo();
}
const rectsNow = () => { const o = {}; MOV.forEach(m => { const e = elOf(m.id); if (e && shown(e)) o[m.id] = rect(e); }); return o; };
function restoreRows(rows, quiet){
  const from = rectsNow(), was = JSON.parse(rowsNow()), next = JSON.parse(rows), changed = [];
  MOV.forEach(m => { const r = next[m.id]; at[m.id] = r && m.zones.includes(r.zone) ? r : home(m); if (JSON.stringify(was[m.id]) !== JSON.stringify(at[m.id])) changed.push(m.id); });
  persist(); relayout(); if (S.arrange) paintFrames();
  if (!quiet) changed.forEach(id => land(id, from[id]));
  return changed;
}
function undo(){
  if (S.kb) kbCancel(true); if (S.drag) endDrag(null, true);
  const u = UNDO.pop(); if (!u){ say('Nothing to undo.'); play('bonk'); paintUndo(); return false; }
  const changed = restoreRows(u.rows); paintUndo(); play('unsnap');
  say(changed.length === 1 ? `Undone: ${M[changed[0]].title} is back at ${zoneSaid(changed[0])}.` : `Undone: ${changed.length} panels are back where they were.`);
  return true;
}
// place(id, zone, pos): pos is the place in the dock's stack (0 first) or, for float, {x, y} in window pixels
function place(id, zone, pos, opt){
  opt = opt || {}; const m = M[id];
  if (OFF) return {ok: false, why: 'Move is off (?move=off): every panel stays home'};
  if (!m) return {ok: false, why: 'No such panel: ' + id};
  if (window.FORMS.hold && window.FORMS.hold.locked(id)){ const why = `${m.title} is locked: press its lock to move it`; if (!opt.quiet) refuse(id, why); return {ok: false, why}; }
  if (!m.zones.includes(zone)) return {ok: false, why: `${m.title} cannot go to ${Z[zone] ? Z[zone].title : zone}`};
  if (!roomFor(id, zone)){ const why = `No room ${Z[zone].title.toLowerCase()} at this window width: the chart needs it. Try a dock above or below.`; if (!opt.quiet) refuse(id, why); return {ok: false, why}; }
  const e = elOf(id), from = opt.from || (e && shown(e) ? rect(e) : null), was = at[id].zone, before = rowsNow();
  if (zone === 'float'){ const p = pos && typeof pos === 'object' ? pos : {}; at[id] = {zone, pos: 0, x: p.x == null ? (from ? from.x : null) : +p.x, y: p.y == null ? (from ? from.y : null) : +p.y}; }
  else if (!DOCKS.includes(zone)) at[id] = {zone, pos: 0, x: null, y: null};
  else {
    const list = inZone(zone).filter(x => x.id !== id), i = pos == null || isNaN(+pos) ? list.length : clamp(+pos, 0, list.length);
    list.splice(i, 0, m); at[id] = {zone, pos: i, x: null, y: null}; list.forEach((x, k) => { at[x.id].pos = k; });
  }
  if (was !== zone && DOCKS.includes(was)) renumber(was);
  if (!opt.room) persist(); relayout(); if (!opt.room) remember(before, opt.tag); if (S.arrange) paintFrames();   // a room's own placement (forms/deck.js) is neither saved as a user move nor pushed to undo
  if (!opt.quiet){ land(id, from); say(`${m.title}: ${Z[zone].title}.${DOCKS.includes(zone) && inZone(zone).length > 1 ? ` ${at[id].pos + 1} of ${inZone(zone).length}.` : ''}`); play(zone === 'float' ? 'drop' : 'snap'); paintUndo(); }
  return {ok: true, zone, pos: zone === 'float' ? {x: at[id].x, y: at[id].y} : at[id].pos};
}
// Reset layout: every row goes home and every mark this file put on the page comes off, so the page is as it ships
function reset(quiet){
  if (S.kb) kbCancel(true); if (S.drag) endDrag(null, true);
  const before = rowsNow(), changed = restoreRows(JSON.stringify(Object.fromEntries(MOV.map(m => [m.id, home(m)]))), quiet);
  remember(before);
  if (!quiet){ say(changed.length ? 'Layout reset: every panel is back in its place.' : 'Every panel is already in its place.'); play('clear'); paintUndo(); }
  return true;
}
const list = () => MOV.map(m => Object.assign({id: m.id, title: m.title, home: m.home, zones: m.zones.slice(), present: !!elOf(m.id) && shown(elOf(m.id))}, at[m.id]));

// A floating panel let go of within the snap distance of the page's edge, or of another floating panel's edge, snaps
// to it; otherwise its place is rounded to the grid. Either way it is kept inside the window.
function snapFloat(id, x, y, w, h){
  const fr = frame(), s = tune('snap', 14), g = Math.max(1, tune('grid', 8)), m0 = tune('margin', 8), gap = tune('gap', 8);
  const B = fr ? {x0: fr.x0 + m0, x1: Math.max(fr.x0 + m0, fr.x1 - w - m0), y0: fr.y0 + m0, y1: Math.max(fr.y0 + m0, fr.y1 - h - m0)} : {x0: m0, x1: innerWidth - w - m0, y0: m0, y1: innerHeight - h - m0};
  const xs = [B.x0, B.x1], ys = [B.y0, B.y1];
  for (const o of PAGE){
    if (o.id === id || at[o.id].zone !== 'float') continue; const e = elOf(o.id); if (!e || !shown(e)) continue; const r = rect(e);
    if (y < r.y + r.h + s && y + h > r.y - s) xs.push(r.x, r.x + r.w - w, r.x + r.w + gap, r.x - w - gap);
    if (x < r.x + r.w + s && x + w > r.x - s) ys.push(r.y, r.y + r.h - h, r.y + r.h + gap, r.y - h - gap);
  }
  const near = (v, list) => { let b = null; for (const c of list) if (Math.abs(c - v) <= s && (b == null || Math.abs(c - v) < Math.abs(b - v))) b = c; return b; };
  const sx = near(x, xs), sy = near(y, ys);
  return {x: Math.round(clamp(sx == null ? Math.round(x / g) * g : sx, B.x0, B.x1)), y: Math.round(clamp(sy == null ? Math.round(y / g) * g : sy, B.y0, B.y1)), snapped: sx != null || sy != null};
}

// ------------------------------------------------------------ the feel: settle, pulse, the still "no", steady outline
function flash(e, cls, ms){ e.classList.remove(cls); void e.offsetWidth; e.classList.add(cls); clearTimeout(e['_mv' + cls]); e['_mv' + cls] = setTimeout(() => e.classList.remove(cls), ms); }
// a short eased settle from where the carried copy was let go of into the panel's new place, then one soft pulse
function land(id, from){
  const e = elOf(id); if (!e || !shown(e)) return;
  if (calm()){ flash(e, 'mvsteady', tune('steady_ms', 1400)); return; }
  const to = rect(e);
  if (from && e.animate && (Math.abs(from.x - to.x) > 2 || Math.abs(from.y - to.y) > 2)){
    const sx = clamp(from.w / Math.max(1, to.w), .3, 3), sy = clamp(from.h / Math.max(1, to.h), .3, 3);
    e.animate([{transformOrigin: '0 0', transform: `translate(${from.x - to.x}px,${from.y - to.y}px) scale(${sx},${sy})`, opacity: .7}, {transformOrigin: '0 0', transform: 'none', opacity: 1}],
      {duration: tune('settle_ms', 280), easing: 'cubic-bezier(.2,.9,.25,1.12)'});
  }
  setTimeout(() => flash(e, 'mvpulse', tune('pulse_ms', 560)), from ? tune('settle_ms', 280) - 40 : 0);
}
// the "no": nothing shakes. The panel (and its outline in Arrange) wears a red outline that fades; with less motion it is a steady one.
function refuse(id, why){
  const e = elOf(id); play('refuse'); say(why); note(why);
  const cls = calm() ? 'mvrefused' : 'mvnope', ms = calm() ? tune('steady_ms', 1400) : tune('no_ms', 520);
  if (e) flash(e, cls, ms);
  if (S.arrange){ const f = frameEl(id); f && flash(f, cls, ms); }
  S.refused = (S.refused || 0) + 1;
}

// ------------------------------------------------------------ Arrange: outlines, grips, the bar at the foot
const layer = document.createElement('div'); layer.id = 'mvlayer'; layer.hidden = true; layer.setAttribute('role', 'group'); layer.setAttribute('aria-label', 'Panels you can move');
const hud = document.createElement('div'); hud.id = 'mvhud'; hud.setAttribute('role', 'toolbar'); hud.setAttribute('aria-label', 'Arrange'); hud.hidden = true;
hud.innerHTML = `<span class="mvhudt"><b>Arrange</b><span class="mvhudh" id="mvhelp">Drag a panel, or Tab to its grip: arrow keys carry it to the next zone, Enter puts it down, Esc cancels, F floats it</span></span>` +
  `<button type="button" class="mvbtn" data-mvundo disabled title="Put the last move back (Ctrl+Z)">Undo move</button><button type="button" class="mvbtn" data-mvreset title="Every panel back where Studio ships it">Reset layout</button><button type="button" class="mvbtn mvdone" data-mvdone>Done</button>`;
// outside Arrange a move leaves one small button up for a few seconds: Undo
const pill = document.createElement('div'); pill.id = 'mvpill'; pill.hidden = true; pill.setAttribute('role', 'group'); pill.setAttribute('aria-label', 'Panel moved');
pill.innerHTML = `<span class="mvpillt"></span><button type="button" class="mvbtn" data-mvundo title="Put the last move back (Ctrl+Z)">Undo</button>`;
const hover = document.createElement('button'); hover.type = 'button'; hover.id = 'mvhover'; hover.className = 'mvhover'; hover.tabIndex = -1; hover.hidden = true;
hover.setAttribute('aria-hidden', 'true'); hover.innerHTML = '<span class="mvdots"></span>';
layer.appendChild(hud); body.append(layer, pill, hover);   // the bar lives in the layer, so a controller's focus stays among the grips and the bar
const frameEl = id => layer.querySelector(`[data-mvframe="${id}"]`);
const zoneSaid = id => Z[at[id].zone].title.toLowerCase();
let pillT = 0;
function paintUndo(){
  hud.querySelector('[data-mvundo]').disabled = !UNDO.length;
  clearTimeout(pillT);
  if (S.arrange || !UNDO.length){ pill.hidden = true; return; }
  pill.querySelector('.mvpillt').textContent = S.said || 'Panel moved.'; pill.hidden = false;
  pillT = setTimeout(() => { if (!pill.contains(document.activeElement)) pill.hidden = true; }, tune('undo_ms', 7000));
}
pill.addEventListener('click', e => { if (e.target.closest('[data-mvundo]')){ undo(); pill.hidden = true; } });
function paintFrames(){
  if (!S.arrange){ layer.querySelectorAll('.mvframe').forEach(f => f.remove()); return; }
  const keep = document.activeElement && layer.contains(document.activeElement) ? document.activeElement.dataset.mvgrip : null;
  layer.querySelectorAll('.mvframe').forEach(f => { if (!M[f.dataset.mvframe] || !elOf(f.dataset.mvframe)) f.remove(); });
  for (const m of MOV){
    const e = elOf(m.id); if (!e) continue;
    let f = frameEl(m.id);
    if (!f){ f = document.createElement('div'); f.className = 'mvframe'; f.dataset.mvframe = m.id;
      f.innerHTML = `<button type="button" class="mvgrip" data-mvgrip="${m.id}" aria-describedby="mvhelp"><span class="mvdots" aria-hidden="true"></span><span class="mvname">${esc(m.title)}</span><span class="mvat"></span></button>`;
      layer.insertBefore(f, hud); }
    const g = f.querySelector('.mvgrip'), here = Z[at[m.id].zone].title;
    g.querySelector('.mvat').textContent = here; g.setAttribute('aria-label', `Move ${m.title}, now: ${here}. ${m.about}`);
  }
  // grips follow the order of the rows, so Tab meets them in a steady order
  const want = MOV.map(m => frameEl(m.id)).filter(Boolean), have = [...layer.querySelectorAll('.mvframe')];
  if (want.some((f, i) => f !== have[i])) want.forEach(f => layer.insertBefore(f, hud));
  if (keep && !(document.activeElement && layer.contains(document.activeElement))){ const g = layer.querySelector(`[data-mvgrip="${keep}"]`); g && g.focus({preventScroll: true}); }
  track();
}
// outlines are drawn over the panels from their boxes, every frame while Arrange is on: the page scrolls and redraws
let raf = 0;
function track(){
  cancelAnimationFrame(raf); if (!S.arrange) return;
  const fr = frame(), pr = fr ? fr.pane.getBoundingClientRect() : null;
  for (const f of layer.querySelectorAll('.mvframe')){
    const id = f.dataset.mvframe, e = elOf(id);
    if (!e || !shown(e)){ f.hidden = true; continue; } f.hidden = false;
    let r = rect(e);
    // a panel still in the page's flow is cut to the part of the page in view; its grip stays reachable at the edge
    if (M[id].host === 'build' && !e.dataset.mvz && pr){ const y0 = Math.max(r.y, pr.top), y1 = Math.min(r.y + r.h, pr.bottom); f.classList.toggle('mvaway', y1 - y0 < 24); r = {x: r.x, y: y1 - y0 < 24 ? clamp(r.y, pr.top + 2, pr.bottom - 30) : y0, w: r.w, h: Math.max(26, y1 - y0)}; }
    else f.classList.remove('mvaway');
    const css = `left:${r.x}px;top:${r.y}px;width:${r.w}px;height:${r.h}px`; if (f.style.cssText !== css) f.style.cssText = css;
    f.classList.toggle('mvlifted', !!(S.drag && S.drag.id === id && S.drag.on) || !!(S.kb && S.kb.id === id));
  }
  raf = requestAnimationFrame(track);
}
function arrange(on, byKey){
  if (OFF) return false;
  on = on == null ? !S.arrange : !!on;
  if (on && !active()){ note(typeof state === 'undefined' || state.tab !== 'build' ? 'Arrange works on the Build tab' : staged() ? 'The Stage layout keeps its panels at the edges. Pick another layout (Forms) to arrange them' : 'The window is too narrow to arrange panels'); return false; }
  if (on === S.arrange) return on;
  if (!on){ if (S.kb) kbCancel(true); if (S.drag) endDrag(null, true); }
  S.arrange = on; calmClass(); body.classList.toggle('mvarrange', on); hud.hidden = !on; layer.hidden = !on; hideHover();
  if (opener){ opener.setAttribute('aria-pressed', String(on)); }
  paintFrames(); paintUndo(); if (on) pill.hidden = true;
  if (on){ play('open'); say(`Arrange on: ${MOV.filter(m => elOf(m.id) && shown(elOf(m.id))).length} panels can move. Tab to a grip, then use the arrow keys.`); if (byKey){ const g = [...layer.querySelectorAll('.mvframe:not([hidden]) .mvgrip')][0]; g && g.focus(); } }
  else { play('close'); say('Arrange off.'); if (layer.contains(document.activeElement) || hud.contains(document.activeElement)) opener && opener.focus(); paintFrames(); }
  return on;
}
hud.addEventListener('click', e => { if (e.target.closest('[data-mvundo]')) undo(); if (e.target.closest('[data-mvreset]')) reset(); if (e.target.closest('[data-mvdone]')) arrange(false); });

// the header button, beside the Form chooser
let opener = null;
function mount(){
  if (opener) return; const hostEl = $('header'); if (!hostEl) return;
  opener = document.createElement('button'); opener.type = 'button'; opener.id = 'mvopen'; opener.className = 'mvopen';
  opener.setAttribute('aria-pressed', 'false'); opener.title = `Arrange: pick up the page's panels and snap them where you want them (${tune('key', 'Alt+M')})`;
  opener.setAttribute('aria-label', 'Arrange panels'); opener.setAttribute('aria-keyshortcuts', String(tune('key', 'Alt+M'))); opener.innerHTML = '<span class="mvdots" aria-hidden="true"></span><span class="mvol">Arrange</span>';
  const fm = $('#fmopen'); (fm && fm.parentElement ? fm.parentElement : hostEl).insertBefore(opener, fm ? fm.nextSibling : null);
  opener.addEventListener('click', e => arrange(null, e.detail === 0));
}
const KEYSPEC = (() => { const p = String(tune('key', 'Alt+M')).split('+'), k = p.pop(); return {alt: p.includes('Alt'), ctrl: p.includes('Ctrl'), shift: p.includes('Shift'), code: /^[A-Za-z]$/.test(k) ? 'Key' + k.toUpperCase() : k}; })();
document.addEventListener('keydown', e => {
  if (OFF) return;
  if (e.code === KEYSPEC.code && e.altKey === KEYSPEC.alt && (e.ctrlKey || e.metaKey) === KEYSPEC.ctrl && e.shiftKey === KEYSPEC.shift){ e.preventDefault(); arrange(null, true); return; }
  if (e.key === 'Escape' && S.arrange && !S.kb && !S.drag && !$('#cmdk.on') && !$('#ctxmenu:not([hidden])') && (layer.contains(e.target) || hud.contains(e.target) || e.target === body)){ e.preventDefault(); arrange(false); }
});
// Ctrl+Z belongs to the page (it undoes the last change to the sentence). It is this module's only while Arrange is on
// or the Undo button is still up after a move, and then it never reaches the page: the two undo stacks stay separate.
addEventListener('keydown', e => {
  if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || e.key.toLowerCase() !== 'z' || typing(e.target)) return;
  if (!UNDO.length || !(S.arrange || !pill.hidden)) return;
  e.preventDefault(); e.stopImmediatePropagation(); undo(); if (!S.arrange) pill.hidden = true;
}, true);

// ------------------------------------------------------------ the drop targets
// Two ways to say where: a band along each edge of the Build page (the edge panels' along the window's edges), and a
// small compass in the middle of the page with one key per zone, so a zone whose band overlaps the panel's own place
// (the build bar's home is at the top edge) is still one clear aim away. Each target knows the shape the panel would
// take there, which is drawn as the landing preview.
const CELL = {top: [0, -1], bottom: [0, 1], [BL]: [-1, 0], [BR]: [1, 0], flow: [0, 0], left: [-1, 0], right: [1, 0]};
function targets(id){
  const m = M[id], fr = frame(); if (!fr) return [];
  const band = tune('band', 92), g = S.geo, out = [], e = elOf(id), r0 = e && shown(e) ? rect(e) : {x: 0, y: 0, w: 300, h: 60};
  const W = fr.x1 - fr.x0, lh = clamp(r0.h, 28, 140), cw = 150, ch = 40, cg = 6;
  const cx = (fr.x0 + g.l + fr.x1 - g.r) / 2, cy = (fr.y0 + g.t + fr.y1 - g.b) / 2;
  for (const z of m.zones){
    if (z === 'float' || !CELL[z]) continue;
    let r = null, land = null;
    if (z === 'top'){ r = {x: fr.x0, y: fr.y0, w: W, h: g.t + band * .8}; land = {x: fr.x0, y: fr.y0, w: W, h: lh}; }
    else if (z === 'bottom'){ r = {x: fr.x0, y: fr.y1 - g.b - band * .8, w: W, h: g.b + band * .8}; land = {x: fr.x0, y: fr.y1 - lh, w: W, h: lh}; }
    else if (z === BL || z === BR){
      const cwid = colWidths(W, z === BL || inZone(BL).some(x => x.id !== id) ? 1 : 0, z === BR || inZone(BR).some(x => x.id !== id) ? 1 : 0)[z], w = Math.max(z === BL ? g.l : g.r, band * 1.3), y = fr.y0 + g.t + band * .8, h = fr.y1 - g.b - band * .8 - y;
      r = {x: z === BL ? fr.x0 : fr.xr - w, y, w, h}; land = {x: z === BL ? fr.xl + 8 : fr.xr - cwid + 8, y: y + 8, w: cwid - 16, h: clamp(r0.h * 2, 80, h - 16)};
    }
    else if (z === 'flow'){ land = homeSlot(id); if (e && e.dataset.mvz) r = land; }
    else {
      // an edge of the window: the Tools bar's edges are the window's own, the other two stand inside the page's grid
      const mr = $('.main').getBoundingClientRect(), own = id === 'toolbar', X0 = own ? 0 : mr.left, X1 = own ? innerWidth : mr.right, pw = Math.min(r0.w, 400), w = Math.max(Math.min(r0.w, 330), band * 1.5);
      r = {x: z === 'left' ? X0 : X1 - w, y: fr.y0, w, h: fr.y1 - fr.y0}; land = {x: (z === 'left' ? X0 : X1 - pw) + 4, y: r.y + 4, w: pw - 8, h: r.h - 8};
    }
    const [i, j] = CELL[z], c = {x: cx + i * (cw + cg) - cw / 2, y: cy + j * (ch + cg) - ch / 2, w: cw, h: ch};
    if (land) out.push({zone: z, r: r && r.w > 0 && r.h > 0 ? r : null, c, land, title: Z[z].title});
  }
  return out;
}
// where a panel lives in the page's own flow: its own box when it is home, or the gap between its neighbours
function homeSlot(id){
  const e = elOf(id), fr = frame(); if (!e || !fr) return null;
  const pr = fr.pane.getBoundingClientRect();
  const flowing = x => x && shown(x) && !x.dataset.mvz && !/absolute|fixed/.test(getComputedStyle(x).position);
  let r;
  if (!e.dataset.mvz && shown(e)) r = rect(e);
  else {
    let p = e.previousElementSibling; while (p && !flowing(p)) p = p.previousElementSibling;
    let n = e.nextElementSibling; while (n && !flowing(n)) n = n.nextElementSibling;
    const bp = $('#buildpane').getBoundingClientRect(), cs = getComputedStyle($('#buildpane')), x = bp.left + parseFloat(cs.paddingLeft), w = bp.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const y0 = p ? p.getBoundingClientRect().bottom : bp.top + parseFloat(cs.paddingTop), y1 = n ? n.getBoundingClientRect().top : y0 + 40;
    r = {x, y: y1 - y0 < 40 ? (y0 + y1) / 2 - 20 : y0, w, h: Math.max(40, y1 - y0)};
  }
  // the home spot may be scrolled away: its target then waits at the nearest edge of the page in view
  const top = pr.top, bot = pr.bottom;
  if (r.y + r.h < top + 20) r = Object.assign({}, r, {y: top + 4, h: 40}); else if (r.y > bot - 20) r = Object.assign({}, r, {y: bot - 44, h: 40});
  else { const y0 = Math.max(r.y, top), y1 = Math.min(r.y + r.h, bot); r = Object.assign({}, r, {y: y0, h: Math.max(40, y1 - y0)}); }
  return r;
}
// which target a point is over: a compass key first (it is exact), then the edge bands, then the home gap
function hit(p, ts){
  const c = ts.find(t => inside(p, t.c)); if (c) return Object.assign({}, c, {by: 'compass'});
  const o = ['top', 'bottom', BL, BR, 'left', 'right', 'flow'];
  const b = ts.filter(t => t.r && inside(p, t.r)).sort((a, b) => o.indexOf(a.zone) - o.indexOf(b.zone))[0];
  return b ? Object.assign({}, b, {by: 'band'}) : null;
}
// the place in the dock's stack a point asks for: before the first panel whose middle is below it
function slotIn(id, zone, p){
  const others = inZone(zone).filter(m => m.id !== id).map(m => elOf(m.id)).filter(shown);
  let i = 0; for (const o of others){ const r = rect(o); if (p.y > r.y + r.h / 2) i++; } return i;
}
const tlayer = document.createElement('div'); tlayer.id = 'mvtargets'; tlayer.setAttribute('aria-hidden', 'true'); body.appendChild(tlayer);
const box = r => `left:${Math.round(r.x)}px;top:${Math.round(r.y)}px;width:${Math.round(r.w)}px;height:${Math.round(r.h)}px`;
const ARROW = {top: '↑', bottom: '↓', [BL]: '←', [BR]: '→', flow: '●', left: '⇤', right: '⇥'};
// the zones, the one that is lit, and the landing preview: the box the panel would take if it were let go of now
let painted = '';
function paintTargets(ts, on, fl, name){
  const lit = t => on && on.zone === t.zone ? ' mvon' : '', lr = on && on.land ? on.land : fl;
  const html = ts.filter(t => t.r).map(t => `<div class="mvt${lit(t)}" data-mvt="${t.zone}" style="${box(t.r)}"><span class="mvtl">${esc(t.title)}</span></div>`).join('')
    + (lr ? `<div class="mvland${fl && !(on && on.land) ? ' mvfloat' : ''}" data-mvland="${on && on.land ? on.zone : 'float'}" style="${box(lr)}"><span class="mvll">${esc(name || '')} lands here</span></div>` : '')
    + ts.map(t => `<div class="mvc${lit(t)}" data-mvc="${t.zone}" style="${box(t.c)}"><b>${ARROW[t.zone] || ''}</b>${esc(t.title)}</div>`).join('');
  if (html !== painted) tlayer.innerHTML = painted = html;
  tlayer.classList.toggle('mvshow', !!ts.length);
}

// ------------------------------------------------------------ pointer: pick up, carry, snap
const GH = 26;   // height of the carried copy's title strip
function ghostOf(id, r){
  const e = elOf(id), gh = document.createElement('div'); gh.className = 'mvghost'; gh.setAttribute('aria-hidden', 'true');
  const s = Math.min(1, 380 / Math.max(1, r.w), 240 / Math.max(1, r.h)), w = r.w * s, h = r.h * s;
  gh.style.width = w + 'px'; gh.style.height = (h + GH) + 'px'; gh.style.opacity = clamp(+tune('ghost_opacity', .92) || .92, .2, 1); gh.style.setProperty('--mvgms', tune('ghost_ms', 80) + 'ms');
  gh.innerHTML = `<div class="mvghead"><span class="mvdots"></span><span class="mvgname">${esc(M[id].title)}</span><span class="mvgto"></span></div><div class="mvgclip"></div>`;
  if (e && !calm()){
    // a copy of the panel, scaled into the card: ids taken off so the page never has two of anything
    const c = e.cloneNode(true); c.removeAttribute('id'); c.querySelectorAll('[id]').forEach(x => x.removeAttribute('id'));
    unplace(c); c.setAttribute('inert', ''); c.style.cssText = `position:absolute;left:0;top:0;right:auto;bottom:auto;margin:0;width:${r.w}px;height:${r.h}px;transform:scale(${s});transform-origin:0 0;pointer-events:none;animation:none;display:${getComputedStyle(e).display}`;
    gh.querySelector('.mvgclip').appendChild(c);
  }
  gh.dataset.s = s; body.appendChild(gh); return gh;
}
function startPress(id, ev, src){
  if (ev.button !== 0 || S.drag || !active()) return;
  const e = elOf(id); if (!e || !shown(e)) return;
  if (S.kb) kbCancel(true);
  ev.preventDefault(); ev.stopPropagation();
  const r0 = rect(e);
  S.drag = {id, on: false, x0: ev.clientX, y0: ev.clientY, r0, dx: ev.clientX - r0.x, dy: ev.clientY - r0.y, src, pid: ev.pointerId, over: null, fl: null};
  try { src.setPointerCapture(ev.pointerId); } catch (x) {}
  src.addEventListener('pointermove', onMove); src.addEventListener('pointerup', onUp); src.addEventListener('pointercancel', onCancel);
  src.addEventListener('lostpointercapture', onCancel);
}
function lift(d){
  d.on = true; hideHover();
  const e = elOf(d.id); e && e.classList.add('mvsource');
  d.gh = ghostOf(d.id, d.r0); d.s = +d.gh.dataset.s;
  // grab where the pointer pressed, scaled into the smaller card, so the copy does not jump away from the hand
  d.dx = clamp(d.dx * d.s, 10, d.gh.offsetWidth - 10); d.dy = clamp(d.dy * d.s + GH, 10, d.gh.offsetHeight - 10);
  d.ts = targets(d.id); body.classList.add('mvdragging'); calmClass();
  // the size it would float at: its own width as the row asks, the height it has now
  const m0 = tune('margin', 8), fr = frame(); d.fw = Math.max(120, Math.min(M[d.id].floatW || d.r0.w, (fr ? fr.x1 - fr.x0 : innerWidth) - m0 * 2)); d.fh = Math.min(d.r0.h, (fr ? fr.y1 - fr.y0 : innerHeight) - m0 * 2);
  play('tap'); say(`Picked up ${M[d.id].title}.`);
}
function onMove(ev){
  const d = S.drag; if (!d) return;
  if (!d.on){ if (Math.hypot(ev.clientX - d.x0, ev.clientY - d.y0) < tune('threshold', 5)) return; lift(d); }
  const p = {x: ev.clientX, y: ev.clientY}, t = hit(p, d.ts), fr = frame();
  // it may float where it is let go of only over the Build page itself; anywhere else is outside every zone
  const may = M[d.id].zones.includes('float') && !!fr && inside(p, {x: fr.x0, y: fr.y0, w: fr.x1 - fr.x0, h: fr.y1 - fr.y0});
  let gx = p.x - d.dx, gy = p.y - d.dy;
  if (t){
    t.pos = DOCKS.includes(t.zone) ? slotIn(d.id, t.zone, p) : 0;
    // the magnet: the carried copy leans toward the place it will land
    // (toward the compass key when aimed there, so the copy never leaps far from the hand)
    if (!calm()){ const k = tune('magnet', .4), gw = d.gh.offsetWidth, gh = d.gh.offsetHeight, to = t.by === 'compass' ? t.c : t.land; gx += (to.x + to.w / 2 - gw / 2 - gx) * k * (t.by === 'compass' ? .5 : 1); gy += (to.y + to.h / 2 - gh / 2 - gy) * k * (t.by === 'compass' ? .5 : 1); }
  }
  if ((t && t.zone) !== (d.over && d.over.zone)){ if (t) play('tick'); }
  d.over = t;
  d.fl = !t && may ? (f => ({x: f.x, y: f.y, w: d.fw, h: d.fh, snapped: f.snapped}))(snapFloat(d.id, gx, gy + GH * d.s, d.fw, d.fh)) : null;
  // the copy is drawn inside the window even when the pointer is at its edge, so what it says can always be read
  const vx = clamp(gx, 4, Math.max(4, innerWidth - d.gh.offsetWidth - 4)), vy = clamp(gy, 4, Math.max(4, innerHeight - d.gh.offsetHeight - 4));
  d.gh.style.transform = `translate(${vx}px,${vy}px)${!calm() && !t ? ' rotate(-1.2deg)' : ''}`;
  const full = t && !roomFor(d.id, t.zone), no = full || (!t && !d.fl);
  d.gh.classList.toggle('mvlock', (!!t && !full) || !!(d.fl && d.fl.snapped)); d.gh.classList.toggle('mvno', no);
  d.gh.querySelector('.mvgto').textContent = full ? `No room ${t.title.toLowerCase()}` : t ? '→ ' + t.title : d.fl ? (d.fl.snapped ? '→ Float here, snapped' : '→ Float here') : 'Not a place: it goes back';
  paintTargets(d.ts, full ? null : t, d.fl, M[d.id].title);
}
function onUp(ev){ const d = S.drag; if (!d) return; if (!d.on){ endDrag(null, true); const g = layer.querySelector(`[data-mvgrip="${d.id}"]`); g && g.focus({preventScroll: true}); return; } endDrag({x: ev.clientX, y: ev.clientY}); }
function onCancel(){ if (S.drag && !S.drag.ending) endDrag(null, true); }
function endDrag(p, cancel){
  const d = S.drag; if (!d) return; d.ending = true; S.drag = null;
  ['pointermove', 'pointerup', 'pointercancel', 'lostpointercapture'].forEach((n, i) => d.src.removeEventListener(n, [onMove, onUp, onCancel, onCancel][i]));
  try { d.src.releasePointerCapture(d.pid); } catch (x) {}
  body.classList.remove('mvdragging'); paintTargets([]);
  const e = elOf(d.id); e && e.classList.remove('mvsource');
  if (!d.on) return;
  const gr = d.gh ? rect(d.gh) : null, from = gr ? {x: gr.x, y: gr.y + GH * d.s, w: gr.w, h: Math.max(10, gr.h - GH)} : null;
  const done = () => d.gh && d.gh.remove();
  if (cancel){ flyBack(d, done); say(`${M[d.id].title} put down where it was.`); return; }
  if (d.over && !roomFor(d.id, d.over.zone)){ flyBack(d, done); place(d.id, d.over.zone, d.over.pos); return; }
  if (d.over){ done(); place(d.id, d.over.zone, d.over.pos, {from}); return; }
  if (Math.hypot(p.x - d.x0, p.y - d.y0) < 24){ flyBack(d, done); say(`${M[d.id].title} put down where it was.`); return; }
  if (d.fl){ done(); place(d.id, 'float', {x: d.fl.x, y: d.fl.y}, {from}); return; }
  flyBack(d, done); refuse(d.id, `${M[d.id].title} stays where it was: that is not a place for it. It can go to ${M[d.id].zones.filter(z => z !== at[d.id].zone).map(z => Z[z].title.toLowerCase()).join(', ')}.`);
}
// a refused or cancelled carry eases straight back to where it was picked up and fades (no shake)
function flyBack(d, done){
  if (!d.gh || calm() || !d.gh.animate){ done(); return; }
  const a = d.gh.animate([{transform: d.gh.style.transform}, {transform: `translate(${d.r0.x}px,${d.r0.y}px)`, opacity: 0}], {duration: 200, easing: 'cubic-bezier(.4,0,.6,1)'});
  a.onfinish = done; setTimeout(done, 400);
}
layer.addEventListener('pointerdown', ev => { const f = ev.target.closest('.mvframe'); if (f) startPress(f.dataset.mvframe, ev, f); });
hover.addEventListener('pointerdown', ev => { if (hover.dataset.mvfor) startPress(hover.dataset.mvfor, ev, hover); });

// ------------------------------------------------------------ keyboard (and, through forms/pad.js, a controller)
// arrow keys walk the zones' neighbour columns, skipping zones this panel may not use
function step(id, from, dir){
  const ok = M[id].zones; let z = from, seen = new Set();
  for (;;){ const n = Z[z] && Z[z][dir]; if (!n || seen.has(n)) return null; seen.add(n); if (ok.includes(n)) return n; z = n; }
}
const DIR = {ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right'};
const kbShow = () => { const k = S.kb; paintTargets(k.ts, k.ts.find(t => t.zone === k.zone), null, M[k.id].title); };
function kbLift(id, quiet){
  const e = elOf(id); if (!e || !shown(e)) return false;
  calmClass(); S.kb = {id, zone: at[id].zone === 'float' ? M[id].home : at[id].zone, from: rect(e)}; e.classList.add('mvsource'); layer.dataset.mvcarry = id;
  S.kb.ts = targets(id); kbShow();
  if (!quiet){ play('tap'); say(`Picked up ${M[id].title}, now ${zoneSaid(id)}. Arrow keys choose a zone, Enter puts it down, Escape cancels.`); }
  return true;
}
function kbEnd(){ const k = S.kb; S.kb = null; delete layer.dataset.mvcarry; const e = elOf(k.id); e && e.classList.remove('mvsource'); paintTargets([]); return k; }
function kbCancel(quiet){ if (!S.kb) return; const k = kbEnd(); if (!quiet){ play('close'); say(`Cancelled: ${M[k.id].title} stays ${zoneSaid(k.id)}.`); } }
function kbDrop(){ if (!S.kb) return; const k = kbEnd(); if (k.zone === at[k.id].zone){ say(`${M[k.id].title} stays: ${zoneSaid(k.id)}.`); land(k.id, null); return; } place(k.id, k.zone, null); }
function kbStep(id, dir){
  const k = S.kb, n = step(id, k.zone, dir);
  if (!n){ play('bonk'); say(`No zone further ${dir}. Still over: ${Z[k.zone].title}.`); return false; }
  k.zone = n; kbShow(); play('tick');
  say(roomFor(id, n) ? `Over: ${Z[n].title}. Enter puts ${M[id].title} down here, Escape cancels.` : `Over: ${Z[n].title}, but there is no room for it at this window width.`); return true;
}
layer.addEventListener('keydown', ev => {
  const g = ev.target.closest('[data-mvgrip]'); if (!g) return; const id = g.dataset.mvgrip, k = ev.key;
  if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (k === 'Enter' || k === ' '){ ev.preventDefault(); S.kb ? (S.kb.id === id ? kbDrop() : (kbCancel(true), kbLift(id))) : kbLift(id); return; }
  if (k === 'Escape'){ ev.preventDefault(); ev.stopPropagation(); S.kb ? kbCancel() : arrange(false); return; }
  if (DIR[k]){
    ev.preventDefault();
    if (S.kb && S.kb.id !== id) kbCancel(true);
    if (S.kb){ kbStep(id, DIR[k]); return; }
    if (at[id].zone === 'float'){
      const n = tune('nudge', 24) * (ev.shiftKey ? 4 : 1), a = at[id];
      const r = place(id, 'float', {x: a.x + (k === 'ArrowLeft' ? -n : k === 'ArrowRight' ? n : 0), y: a.y + (k === 'ArrowUp' ? -n : k === 'ArrowDown' ? n : 0)}, {quiet: true, tag: 'nudge:' + id});
      if (r.ok){ const b = at[id]; say(`${M[id].title} floating at ${Math.round(b.x)}, ${Math.round(b.y)}.`); play('tick'); } return;
    }
    // an arrow on a resting grip picks the panel up and carries it one zone that way
    if (!step(id, at[id].zone, DIR[k])){ play('bonk'); say(`${M[id].title}: no zone further ${DIR[k]}. It stays ${zoneSaid(id)}.`); return; }
    if (kbLift(id, true)) kbStep(id, DIR[k]);
    return;
  }
  if (k === 'f' || k === 'F'){
    ev.preventDefault(); if (S.kb) kbCancel(true);
    if (!M[id].zones.includes('float')){ refuse(id, `${M[id].title} does not float: it goes to ${M[id].zones.map(z => Z[z].title.toLowerCase()).join(' or ')}.`); return; }
    at[id].zone === 'float' ? place(id, M[id].home, null) : place(id, 'float', null);
    return;
  }
  if (k === 'Home'){ ev.preventDefault(); if (S.kb) kbCancel(true); at[id].zone === M[id].home ? say(`${M[id].title} is already in its place.`) : place(id, M[id].home, null); }
});
// focus on a grip brings its panel into view; focus leaving the grip of a carried panel puts the panel down where it was
layer.addEventListener('focusin', ev => { const g = ev.target.closest('[data-mvgrip]'); if (!g) return; const e = elOf(g.dataset.mvgrip); if (e && !e.dataset.mvz && M[g.dataset.mvgrip].host === 'build' && e.scrollIntoView) e.scrollIntoView({block: 'nearest'}); });
layer.addEventListener('focusout', () => setTimeout(() => { const k = S.kb; if (k && !(document.activeElement && document.activeElement.dataset && document.activeElement.dataset.mvgrip === k.id)) kbCancel(); }, 0));

// ------------------------------------------------------------ the resting grip: shows beside a Build panel the pointer rests on
let hoverT = 0, hideT = 0;
function hideHover(){ clearTimeout(hoverT); hover.hidden = true; delete hover.dataset.mvfor; }
function showHover(id){
  const e = elOf(id); if (!e || !shown(e) || S.arrange || S.drag || !active()) return;
  const r = rect(e), left = r.x >= 16;
  hover.style.left = (left ? r.x - 14 : r.x + r.w + 1) + 'px'; hover.style.top = (Math.max(r.y, (frame() || {y0: 0}).y0) + 6) + 'px';
  hover.dataset.mvfor = id; hover.title = `Drag to move ${M[id].title} (or press ${tune('key', 'Alt+M')} to arrange with the keyboard)`; hover.hidden = false;
}
if (!OFF) document.addEventListener('pointerover', ev => {
  if (ev.pointerType === 'touch' || S.arrange || S.drag || ev.buttons) return;
  if (ev.target === hover || hover.contains(ev.target)){ clearTimeout(hideT); return; }
  const m = PAGE.find(m => { const e = elOf(m.id); return e && e.contains(ev.target); });
  clearTimeout(hoverT);
  if (!m){ clearTimeout(hideT); hideT = setTimeout(hideHover, 500); return; }
  clearTimeout(hideT);
  if (hover.dataset.mvfor !== m.id) hoverT = setTimeout(() => showHover(m.id), tune('hover_ms', 260));
}, {passive: true});
addEventListener('scroll', () => { if (!hover.hidden) hideHover(); }, true);

// ------------------------------------------------------------ the Data panel on the right: its resize grip pulls the other way
document.addEventListener('pointerdown', ev => {
  if (body.dataset.mvdata !== 'right' || !ev.target.closest || !ev.target.closest('.pane.left .dgrip') || !window.DOCK) return;
  ev.preventDefault(); ev.stopPropagation();
  const x0 = ev.clientX, w0 = DOCK.w; body.classList.add('dresizing');
  const mv = e => DOCK.setW(w0 - (e.clientX - x0), true);
  const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); body.classList.remove('dresizing'); DOCK.setW(DOCK.w); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up);
}, true);

// ------------------------------------------------------------ hooks: lay out again whenever the Build page draws
const base = {build: null};
if (typeof window.renderBuild === 'function'){
  base.build = window.renderBuild;
  window.renderBuild = function(){ const r = base.build.apply(this, arguments); if (!busy) relayout(); return r; };
}
if (typeof window.switchTab === 'function'){
  const bt = window.switchTab;
  window.switchTab = function(t){ if (t !== 'build'){ if (S.arrange) arrange(false); hideHover(); pill.hidden = true; } const r = bt.apply(this, arguments); try { layout(); } catch (e) {} return r; };
}
if (window.FORMS.on) window.FORMS.on(f => { if (f !== 'shell') return; requestAnimationFrame(() => { try { relayout(); } catch (e) {} if (S.arrange && !active()) arrange(false); }); });
let rz = 0; addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { try { relayout(); } catch (e) {} if (S.arrange && !active()) arrange(false); }); });
// strips that come and go (the Tools strip) or are redrawn are placed again as soon as they appear
const bp = $('#buildpane');
if (bp && window.MutationObserver){ let q = 0; new MutationObserver(() => { cancelAnimationFrame(q); q = requestAnimationFrame(() => { if (!busy) try { layout(); } catch (e) {} if (S.arrange) paintFrames(); }); }).observe(bp, {childList: true}); }
// a docked panel that grows or shrinks (a field added to the sentence) moves its neighbours
if (window.ResizeObserver){ let q = 0; const ro = new ResizeObserver(() => { cancelAnimationFrame(q); q = requestAnimationFrame(() => { if (!busy && body.classList.contains('mvon')) relayout(); }); }); PAGE.forEach(m => { const e = elOf(m.id); e && ro.observe(e); }); }

// a controller: forms/pad.js reads its regions from rows, so Arrange's grips and bar are added as rows (forms/move_pad.csv)
// (a carried panel takes the arrows first; Arrange itself comes after the page's own menus, which pad.js asks in row order)
if (ROWS.pad_regions && ROWS.move_pad) for (const r of ROWS.move_pad){
  const L = ROWS.pad_regions; if (L.some(x => x.id === r.id)) continue;
  if (r.modal === 'arrows') L.unshift(r); else if (r.modal) L.splice(L.reduce((k, x, i) => x.modal ? i + 1 : k, 0), 0, r); else L.push(r);
}

window.FORMS.move = {place: (id, zone, pos, opt) => place(id, zone, pos, opt), where, home: id => M[id] ? M[id].home : null, reset: () => reset(), undo, arrange: on => arrange(on), list, targets, snapFloat,
  get arranging(){ return S.arrange; }, get said(){ return S.said; }, get carrying(){ return S.kb ? S.kb.id : S.drag && S.drag.on ? S.drag.id : null; }, get undoable(){ return UNDO.length; }, get refused(){ return S.refused || 0; },
  ROWS: {movables: MOV, zones: ZONES, tunings: T}, KEY, OFF};
if (OFF) return;   // ?move=off: every panel home, no button, no key, nothing saved
mount(); document.addEventListener('DOMContentLoaded', mount);
try { relayout(); } catch (e) { console.error('move start', e); }
})();
