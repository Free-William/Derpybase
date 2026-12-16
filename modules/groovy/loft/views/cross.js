// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, cross-filter: Studio's dashboard grammar in the music panels. On a dashboard a click on a mark is a passing
// slicer and every other chart shows only what goes with it; here "show what plays with Kick" lights the tracks that
// play in the same bars as the kick, the kick's own clips, and the strips and routing boxes of those tracks, and dims
// the rest. Nothing is edited: it is a view, like a slicer, and Esc or × takes it away. What dims in which panel is a
// row of cross/cross.csv (page rows, like wild/wild.csv, not song tables: a kit or a saved song never carries them) (selector, the attribute that names the thing, and whether it is a track, a clip or a
// bar), so a new panel joins by adding a row. Found by the terrain walk g.13 (modules/terrain): a blind answerer had
// nowhere to put "click the kick and show only what plays with it".
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL; if (!LOFT) return;
const T = t => { try { return LOFT.all(t, {}); } catch (e) { return []; } };
const X = {track: null, bars: new Set(), with: new Set()};
const isTrack = id => !!LOFT.find('tracks', {track: id});
const name = id => { const s = LOFT.find('strips', {strip: id}); return s ? s.name : id; };
const span = c => { const out = []; for (let b = +c.bar; b < +c.bar + (+c.bars || 1); b++) out.push(b); return out; };
// what plays with a track: the bars where its unmuted clips sound, and every track with an unmuted clip in one of them
function about(track){
  const live = T('clips').filter(c => c.mute !== '1'), bars = new Set();
  live.filter(c => c.track === track).forEach(c => span(c).forEach(b => bars.add(b)));
  const w = new Set(bars.size ? [track] : []); live.forEach(c => { if (span(c).some(b => bars.has(b))) w.add(c.track); });
  return {bars, with: w};
}
function lit(by, key){
  if (by === 'track') return !isTrack(key) || X.with.has(key);
  if (by === 'bar') return X.bars.has(Math.floor(+key));
  if (by === 'clip'){ const c = LOFT.find('clips', {clip: key}); return !!c && c.mute !== '1' && X.with.has(c.track) && span(c).some(b => X.bars.has(b)); }
  return true;
}
function srcOf(by, key){ if (by === 'track') return key === X.track; if (by === 'clip'){ const c = LOFT.find('clips', {clip: key}); return !!c && c.track === X.track; } return false; }
let busy = false;
function paint(){
  if (busy) return; busy = true;
  try {
    for (const r of window.LOFT_CROSS || []) document.querySelectorAll(r.selector).forEach(el => {
      const key = el.getAttribute(r.attr), dim = !!X.track && !lit(r.by, key), src = !!X.track && srcOf(r.by, key);
      if (el.classList.contains('lf-cf-dim') !== dim) el.classList.toggle('lf-cf-dim', dim);
      if (el.classList.contains('lf-cf-src') !== src) el.classList.toggle('lf-cf-src', src); });
    chip();
  } finally { busy = false; }
}
function chip(){
  let c = document.querySelector('.lf-cfchip'); const tp = document.querySelector('.lf-transport');
  if (!X.track){ if (c) c.remove(); return; } if (!tp) return;
  if (!c){ c = LOFT.h('span.lf-cfchip', {role: 'status'}); tp.appendChild(c); }
  const bars = [...X.bars].sort((a, b) => a - b), say = `Showing what plays with ${name(X.track)}: ${X.with.size} tracks, ${bars.length} bars`;
  if (c.dataset.say === say) return; c.dataset.say = say; while (c.firstChild) c.removeChild(c.firstChild);
  c.appendChild(LOFT.h('span', {text: say})); c.appendChild(LOFT.h('button', {type: 'button', 'aria-label': 'Stop showing what plays with ' + name(X.track), title: 'Show everything again (Esc)', onclick: off}, '×'));
}
function on(track){
  if (!isTrack(track)) return false; if (X.track === track) return off();
  const a = about(track);
  if (!a.bars.size){ LOFT.say(name(track) + ' plays in no bar: every clip of it is muted or it has none.'); LOFT.toast(name(track) + ' plays in no bar, so nothing plays with it'); FEEL.play('refuse'); return false; }
  X.track = track; X.bars = a.bars; X.with = a.with;
  LOFT.say(`Showing what plays with ${name(track)}: ${[...a.with].filter(t => t !== track).map(name).join(', ') || 'nothing else'}. Esc shows everything.`); FEEL.play('snap');
  paint(); LOFT.emit('cross', {track, with: [...X.with], bars: [...X.bars]}); return true;
}
function off(){ if (!X.track) return false; const was = X.track; X.track = null; X.bars = new Set(); X.with = new Set(); paint(); FEEL.play('unsnap'); LOFT.say('Showing everything again.'); LOFT.emit('cross', {track: null, was}); return true; }
// the panels redraw from rows on every change and pick; a redraw drops the classes, so paint again after each one
new MutationObserver(() => { if (X.track) requestAnimationFrame(paint); }).observe(document.documentElement, {childList: true, subtree: true});
// a change to the clips can change what plays with the picked track
LOFT.on('change', () => { if (!X.track) return; if (!isTrack(X.track)) return off(); const a = about(X.track); if (!a.bars.size) return off(); X.bars = a.bars; X.with = a.with; paint(); });
// X on a picked track toggles; Esc clears (only when no menu or dialog has Esc first)
document.addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; const tag = (e.target.tagName || '').toLowerCase(); if (tag === 'input' || tag === 'select' || tag === 'textarea') return;
  if ((e.key === 'x' || e.key === 'X') && LOFT.sel.track && !e.target.closest('.ar-clip')){ e.preventDefault(); on(LOFT.sel.track); }
  else if (e.key === 'Escape' && X.track && !document.querySelector('.lf-menu, dialog[open]')) off(); });
// the menu item the track and strip menus carry
const item = id => ({t: X.track === id ? 'Show everything again' : 'Show what plays with ' + name(id), hint: 'X', run: () => on(id)});
LOFT.cross = {on, off, item, about, get track(){ return X.track; }, get with(){ return [...X.with]; }, get bars(){ return [...X.bars]; }, paint};
})();
