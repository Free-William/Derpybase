// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Pad: Studio with a game controller, and with the same actions from the keyboard. What each button does is a row in
// forms/pad_map.csv (so it can be remapped by editing data), the regions focus can jump between are rows in
// pad_regions.csv, what the button-hint legend says in each situation is pad_contexts.csv + pad_hints.csv, and every
// number (dead zone, repeat, glide time) is a row in pad_tokens.csv. This file is only the machinery:
//   - spatial focus: a direction moves focus to the best candidate that way, preferring the same region, never trapping;
//   - a polling loop that runs only while a pad is connected, with edge detection and key-repeat for held directions;
//   - #fmring, a focus ring that glides between targets, and #fmhints, a legend of what each button does right now;
//   - the keyboard twin of every button: hold Alt+Shift and use the keys in the "keys" column of pad_map.csv
//     (Alt+Shift+Arrows move focus, +Enter chooses, +Backspace goes back, +M menu, +T tools, +PageUp/PageDown tabs,
//     +[ and +] regions, +F the Form chooser, +H the hint legend). Alt+Shift was picked because Alt+Arrow already
//     moves a piece along its rail (snap.js) and Ctrl+Alt+Arrow belongs to the desktop on some systems.
// Nothing is drawn, and nothing runs, until a pad is connected or one of those keys is pressed.
(function(){
'use strict';
const ROWS = window.FORMS_ROWS, FM = window.FORMS; if (!ROWS || !FM || !ROWS.pad_map) return;
const TOK = Object.fromEntries(ROWS.pad_tokens.map(t => [t.token, t.value]));
const N = k => +TOK[k];
const body = document.body, $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const say = t => { if (window.FEEL && FEEL.announce) FEEL.announce(t); };
const cue = c => { if (window.FEEL && FEEL.play) try { FEEL.play(c); } catch (e) {} };
const still = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);   // feel.js makes this true for "Less motion" too
const visible = el => { if (!el || !el.isConnected) return false; if (el.checkVisibility) return el.checkVisibility({checkVisibilityCSS: true}); const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };

// ------------------------------------------------------------ the rows, read once
const MAP = ROWS.pad_map, BUTTONS = MAP.filter(r => r.kind === 'button'), STICKS = MAP.filter(r => r.kind === 'stick');
const ofAction = a => MAP.find(r => r.action === a);
const normCombo = s => { const p = s.split('+'), k = p.pop(), has = m => p.includes(m); return ['Ctrl', 'Alt', 'Shift', 'Meta'].filter(has).concat(k).join('+'); };
const KEYS = {}; for (const r of MAP) if (r.keys) KEYS[normCombo(r.keys)] = r;
const comboOf = e => normCombo([e.ctrlKey && 'Ctrl', e.altKey && 'Alt', e.shiftKey && 'Shift', e.metaKey && 'Meta'].filter(Boolean).concat(e.code).join('+'));

// ------------------------------------------------------------ state
// using: who touched Studio last. 'pad' and 'key' show the ring; only 'pad' (or the hint key) shows the legend; 'mouse' hides both.
const S = {movedAt: 0, using: null, connected: false, raf: 0, lastT: 0, forced: false, prev: {}, held: {}, last: null, mem: new Map(), pos: null, lastDir: null, sig: null};
const tabNow = () => ((document.querySelector('#tabs button.on') || {}).dataset || {}).tab || '';

// ------------------------------------------------------------ regions
const tabOk = r => { const t = tabNow(), neg = r.tabs[0] === '!', list = r.tabs.replace('!', '').split(/\s+/); return r.tabs === '*' || (neg ? !list.includes(t) : list.includes(t)); };
const regions = () => ROWS.pad_regions.filter(tabOk).map(row => ({row, el: $(row.container)})).filter(r => r.el && visible(r.el));
const modal = () => regions().find(r => r.row.modal) || null;   // an open menu, palette or chooser takes all the focus
const itemsOf = r => $$(r.row.focusable, r.el).filter(e => visible(e) && !e.disabled && !e.closest('[inert]'));
const regionOf = el => { let best = null; if (el) for (const r of regions()) if (r.el.contains(el) && (!best || best.el.contains(r.el))) best = r; return best; };   // the innermost region around el
const text = el => !!(el && el.matches && el.matches(TOK.text_inputs));
const here = () => { const a = document.activeElement; return a && a !== body && visible(a) && !a.closest('#fmring,#fmhints') ? a : null; };

// ------------------------------------------------------------ the focus ring
let ring = null, hints = null, ro = null;
function mkRing(){
  if (ring) return ring;
  ring = document.createElement('div'); ring.id = 'fmring'; ring.setAttribute('aria-hidden', 'true'); document.body.appendChild(ring);
  ro = window.ResizeObserver ? new ResizeObserver(() => S.last && placeRing(S.last, performance.now() - S.movedAt > 250)) : null;
  return ring;
}
function placeRing(el, instant){
  if (!ring || !el || !el.isConnected) return;
  const r = el.getBoundingClientRect(), p = N('ring_pad'), br = parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0;
  const reduce = still(), first = !ring.classList.contains('on');
  ring.style.transitionDuration = instant || first || reduce ? '0ms' : N('glide_ms') + 'ms'; if (!instant) S.movedAt = performance.now();
  ring.dataset.still = reduce ? '1' : '';
  ring.style.left = Math.round(r.left - p) + 'px'; ring.style.top = Math.round(r.top - p) + 'px';
  ring.style.width = Math.round(r.width + 2 * p) + 'px'; ring.style.height = Math.round(r.height + 2 * p) + 'px';
  ring.style.borderRadius = Math.min(br + p, 999) + 'px';
  ring.classList.add('on'); body.classList.add('fm-ring-on');
  if (ro) { ro.disconnect(); ro.observe(el); }
  dodge(r);
}
function hideRing(){ if (ring) ring.classList.remove('on'); body.classList.remove('fm-ring-on'); if (ro) ro.disconnect(); }
// While the page scrolls the ring must stick to its target, so the glide is switched off for that moment.
// A scroll that follows our own move (focus() scrolls the target into view) is part of the glide; any other scroll is instant.
function stick(){ if (!ring || !S.last || !ring.classList.contains('on')) return; placeRing(S.last, performance.now() - S.movedAt > 250); }
addEventListener('scroll', stick, true); addEventListener('resize', stick);

// ------------------------------------------------------------ the button-hint legend
function context(){
  for (const c of ROWS.pad_contexts) {
    if (c.test === 'exists' ? $(c.selector) : document.activeElement && document.activeElement.matches && document.activeElement.matches(c.selector)) return c.context;
  }
  return 'default';
}
function paintHints(){
  const want = (S.using === 'pad' && S.connected) || (S.using === 'key' && S.forced);
  if (!want) { if (hints) hints.hidden = true; body.classList.remove('fm-hints-on'); return; }
  if (!hints) {
    hints = document.createElement('div'); hints.id = 'fmhints'; hints.setAttribute('aria-hidden', 'true'); document.body.appendChild(hints);
    const mo = new MutationObserver(() => S.using && paintHints());   // a menu, the palette or the chooser opening changes what the buttons do
    for (const s of ['#ctxmenu', '#cmdk', '#fmpanel']) { const e = $(s); e && mo.observe(e, {attributes: true, attributeFilter: ['hidden', 'class']}); }
  }
  const ctx = context(), pad = S.using === 'pad', seen = new Set(), out = [];
  for (const h of ROWS.pad_hints.filter(h => h.context === ctx)) {
    const m = ofAction(h.action); if (!m || seen.has(h.action)) continue; seen.add(h.action);
    const g = pad ? `<i class="fmg fmg-${m.shape}${m.tone ? ' fmg-' + m.tone : ''}">${m.glyph}</i>` : `<kbd>${m.keyboard}</kbd>`;
    out.push(`<span class="fmh" data-act="${h.action}">${g}<b>${h.label}</b></span>`);
  }
  hints.dataset.context = ctx; hints.innerHTML = out.join(''); hints.hidden = false; body.classList.add('fm-hints-on');
  hints.dataset.still = still() ? '1' : '';
}
// If the ring's target sits where the legend is, the legend hops to the top edge so it never hides what you are on.
function dodge(r){
  if (!hints || hints.hidden) return;
  hints.dataset.pos = 'bottom'; const h = hints.getBoundingClientRect();
  if (r.bottom > h.top && r.top < h.bottom && r.right > h.left && r.left < h.right) hints.dataset.pos = 'top';
}

// ------------------------------------------------------------ who is using it
function using(u){
  if (u === undefined) return S.using;
  if (S.using === u) return S.using;
  S.using = u; body.classList.toggle('fm-using-pad', u === 'pad'); body.classList.toggle('fm-using-key', u === 'key');
  if (u === 'pad' || u === 'key') { mkRing(); const t = here(); if (t) { S.last = t; placeRing(t); } } else hideRing();
  paintHints(); return u;
}
// A mouse that really moves (not a page shifting under a still pointer) hands the interface back to the pointer.
addEventListener('pointermove', e => {
  if (e.pointerType === 'touch') return;
  const p = S.pos; S.pos = [e.clientX, e.clientY];
  if (p && Math.hypot(p[0] - e.clientX, p[1] - e.clientY) > 3) using('mouse');   // the first sample only records where the pointer is
}, {capture: true, passive: true});
addEventListener('pointerdown', () => using('mouse'), {capture: true, passive: true});
document.addEventListener('focusin', e => {
  if (e.target.closest && e.target.closest('#fmring,#fmhints')) return;
  S.last = e.target; if (S.using === 'pad' || S.using === 'key') { placeRing(e.target); paintHints(); }
});
document.addEventListener('focusout', () => setTimeout(() => { if (S.using && (document.activeElement === body || !document.activeElement)) { const e = restore(); if (!e) hideRing(); } }, 100));

// ------------------------------------------------------------ focusing
function focusEl(el){
  if (!el || !el.isConnected) return false;
  el.focus(); if (document.activeElement !== el) return false;
  S.last = el; const r = regionOf(el); if (r) S.mem.set(r.row.id, el);
  return true;
}
const itemsFor = r => { const e = r.row.enter && $$(r.row.enter, r.el).filter(visible)[0]; return {first: e || itemsOf(r)[0], all: itemsOf(r)}; };
function enter(r){
  const m = S.mem.get(r.row.id), it = itemsFor(r);
  return focusEl(m && m.isConnected && visible(m) && r.el.contains(m) ? m : it.first);
}
// When a redraw throws focus away (a field is added, a chip is removed) it is put back on the same piece, or else the region start.
function sigOf(el){ if (!el) return null; const r = regionOf(el); return {id: el.id, did: el.dataset && el.dataset.id, tag: el.tagName, region: r && r.row.id}; }
function restore(){
  if (document.activeElement && document.activeElement !== body && visible(document.activeElement)) return document.activeElement;
  const s = S.sig; let c = null;
  const rs = regions(), r = (s && rs.find(x => x.row.id === s.region)) || rs.find(x => x.row.jump === '1');
  if (s && r) c = itemsOf(r).find(e => (s.id && e.id === s.id) || (s.did && e.dataset.id === s.did)) || null;
  if (!c && r) c = itemsFor(r).first;
  return focusEl(c) ? c : null;
}
const target = () => here() || (S.last && visible(S.last) ? S.last : null);

// ------------------------------------------------------------ spatial focus
// Candidates are scored by the gap straight ahead, plus a heavier penalty for being off to the side, plus a smaller one for
// the centres not lining up; another region costs a flat extra so focus stays in its region while anything there is that way.
function scrollerOf(el){ for (let p = el.parentElement; p && p !== body; p = p.parentElement) { const o = getComputedStyle(p); if (/auto|scroll|hidden|clip/.test(o.overflowY + o.overflowX)) return p; } return null; }
function pick(from, dx, dy, pool){
  const a = from.getBoundingClientRect(), ac = [a.left + a.width / 2, a.top + a.height / 2], reg = regionOf(from), fs = scrollerOf(from), vw = innerWidth, vh = innerHeight;
  const sc = new Map(); let best = null, bs = Infinity;
  for (const el of pool) {
    if (el === from || el.contains(from) || !visible(el)) continue;
    const b = el.getBoundingClientRect(); if (b.width <= 0 || b.height <= 0) continue;
    const bc = [b.left + b.width / 2, b.top + b.height / 2], along = (bc[0] - ac[0]) * dx + (bc[1] - ac[1]) * dy;
    if (along < 1) continue;
    // It must lie wholly beyond us in that direction (a little overlap is forgiven), not be a wide thing beside us: a full-width
    // list row has nothing to its right inside the list. Only things inside the focused one (a chip's own x button) may overlap it.
    const T = 4, inside = from.contains(el);
    if (!inside && (dx > 0 ? b.left < a.right - T : dx < 0 ? b.right > a.left + T : dy > 0 ? b.top < a.bottom - T : b.bottom > a.top + T)) continue;
    const s = scrollerOf(el), clip = sc.has(s) ? sc.get(s) : sc.set(s, s && s.getBoundingClientRect()).get(s);
    if (!(b.right > 0 && b.bottom > 0 && b.left < vw && b.top < vh) && s !== fs) continue;   // off the page, and not in the list we are scrolling
    if (clip && s !== fs && !(b.right > clip.left && b.left < clip.right && b.bottom > clip.top && b.top < clip.bottom)) continue;   // scrolled out of its own box
    const gap = dx > 0 ? Math.max(0, b.left - a.right) : dx < 0 ? Math.max(0, a.left - b.right) : dy > 0 ? Math.max(0, b.top - a.bottom) : Math.max(0, a.top - b.bottom);
    const cross = dx ? Math.max(0, b.top - a.bottom, a.top - b.bottom) : Math.max(0, b.left - a.right, a.left - b.right), off = dx ? Math.abs(bc[1] - ac[1]) : Math.abs(bc[0] - ac[0]);
    const r = regionOf(el), score = gap + .25 * along + N('off_axis') * cross + N('off_centre') * off + (reg && r !== reg ? N('region_penalty') : 0);
    if (score < bs) { bs = score; best = el; }
  }
  return best;
}
const poolFor = scope => {
  if (scope) return $$(scope.row.focusable, scope.el);
  const sel = [TOK.focusable].concat(ROWS.pad_regions.filter(tabOk).map(r => r.focusable)).join(',');
  return $$(sel).filter(e => !e.disabled && !e.matches(TOK.skip) && !e.closest('[inert],#fmring,#fmhints'));
};
// A ring menu hands each item data-fm-slot and data-fm-angle (0 = up, clockwise); the stick's angle picks the nearest.
const radial = () => { const m = $('#ctxmenu'); return body.getAttribute('data-fm-menu') === 'radial' && m && !m.hidden ? $$('[data-fm-angle]', m).filter(e => e.getAttribute('aria-disabled') !== 'true') : null; };
function radialPick(dx, dy){
  const items = radial(); if (!items || !items.length) return false;
  const ang = (Math.atan2(dx, -dy) * 180 / Math.PI + 360) % 360;
  const dist = e => { const d = Math.abs(((+e.getAttribute('data-fm-angle') % 360) + 360) % 360 - ang); return Math.min(d, 360 - d); };
  const e = items.reduce((b, x) => dist(x) < dist(b) ? x : b);
  if (e !== document.activeElement) { focusEl(e); cue('tick'); }
  return true;
}
const ARROW = {'0,-1': 'ArrowUp', '0,1': 'ArrowDown', '-1,0': 'ArrowLeft', '1,0': 'ArrowRight'};
const keyTo = (el, key) => (el || document).dispatchEvent(new KeyboardEvent('keydown', {key, code: key, bubbles: true, cancelable: true}));
function step(el, d){   // a select or a slider has no "next field" for left/right, so the pad turns them into values
  if (el.tagName === 'SELECT') { const n = el.options.length, i = Math.max(0, Math.min(n - 1, el.selectedIndex + d)); if (i === el.selectedIndex) return false; el.selectedIndex = i; }
  else { const s = +el.step || 1; el.value = Math.max(+el.min || 0, Math.min(el.max === '' ? 100 : +el.max, +el.value + d * s)); }
  el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); return true;
}
function dir(dx, dy, o){
  o = o || {}; if (!dx && !dy) return false;
  S.lastDir = [dx, dy];
  if (radialPick(dx, dy)) return true;
  const sc = modal(), cur = target(), key = ARROW[dx + ',' + dy];
  if (sc && sc.row.modal === 'arrows' && key) { keyTo(here() || sc.el, key); S.sig = sigOf(here()); return true; }
  if (o.caret && cur) {   // from a pad, left and right inside a field move the caret, and up and down leave it
    if (text(cur) && dx) { const p = (cur.selectionStart || 0) + dx; try { cur.setSelectionRange(p, p); } catch (e) {} return true; }
    if ((cur.tagName === 'SELECT' || cur.type === 'range') && dx && step(cur, dx)) { cue('tick'); say(cur.tagName === 'SELECT' ? cur.options[cur.selectedIndex].text : cur.value); return true; }
  }
  if (!cur) { const rs = regions().filter(r => r.row.jump === '1' || r.row.modal), r = sc || rs[0]; return !!(r && enter(r)); }
  const next = pick(cur, dx, dy, poolFor(sc));
  if (next && focusEl(next)) { cue('tick'); S.sig = sigOf(next); return true; }
  bump(dx, dy); say(`Nothing further ${dx < 0 ? 'left' : dx > 0 ? 'right' : dy < 0 ? 'up' : 'down'}.`); cue('refuse'); return false;
}
function bump(dx, dy){   // a small shove on the ring: the move was heard, there is just nothing that way
  if (!ring || !ring.classList.contains('on') || still()) return;
  ring.animate([{transform: 'translate(0,0)'}, {transform: `translate(${dx * 6}px,${dy * 6}px)`}, {transform: 'translate(0,0)'}], {duration: 160, easing: 'ease-out'});
}

// ------------------------------------------------------------ the actions
function press(act, el){   // press feedback: the ring squeezes, the legend's glyph dims, the thing itself dips
  const ms = N('press_ms');
  if (ring) { ring.classList.add('press'); setTimeout(() => ring.classList.remove('press'), ms); }
  if (hints && !hints.hidden) { const g = $(`.fmh[data-act="${act}"]`, hints); if (g) { g.classList.add('on'); setTimeout(() => g.classList.remove('on'), ms); } }
  if (el && !still()) { el.classList.add('fm-pressed'); setTimeout(() => el.classList.remove('fm-pressed'), ms); }
}
function confirm(){
  const el = target(); if (!el) return dir(0, 1) || !!restore();
  press('confirm', el); S.sig = sigOf(el); focusEl(el);
  if (el.tagName === 'SELECT') { step(el, 1) || (el.selectedIndex = 0, el.dispatchEvent(new Event('change', {bubbles: true}))); say(el.options[el.selectedIndex].text); }
  else {
    const free = el.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', bubbles: true, cancelable: true}));   // what Enter would do on this thing
    if (free && !text(el)) el.click();
  }
  cue('tap'); setTimeout(restore, 60); return true;
}
function back(){
  const m = modal(), el = target(); press('back', el);
  if (m && m.row.id === 'chooser') { FM.open(false); cue('close'); return true; }
  if (m) { const ev = new KeyboardEvent('keydown', {key: 'Escape', code: 'Escape', bubbles: true, cancelable: true}); (here() || m.el).dispatchEvent(ev); cue('close'); setTimeout(restore, 60); return true; }
  if (text(el)) {   // B leaves a text field
    const r = regionOf(el), alt = r && itemsOf(r).find(e => e !== el && !text(e)); el.blur();
    if (alt) focusEl(alt); say('Left the field.'); return true;
  }
  const ev = new KeyboardEvent('keydown', {key: 'Escape', code: 'Escape', bubbles: true, cancelable: true});
  (el || body).dispatchEvent(ev); if (ev.defaultPrevented) { cue('close'); setTimeout(restore, 60); return true; }
  const r = el && regionOf(el), first = r && itemsFor(r).first;   // nothing to close: climb out, region start, then the tabs
  if (first && first !== el) { focusEl(first); say(r.row.title + '.'); return true; }
  const tabs = regions().find(x => x.row.id === 'tabs');
  if (tabs && r !== tabs) { enter(tabs); say('Tabs.'); return true; }
  say('Nothing to go back to.'); cue('refuse'); return false;
}
function context_(){
  let el = target(); if (!el) { if (!restore()) return false; el = target(); }
  press('context', el); const r = el.getBoundingClientRect();
  el.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, button: 0, clientX: r.left + 8, clientY: r.bottom}));   // like the menu key: no mouse button, so the menu opens by the thing
  const m = $('#ctxmenu'); if (m && !m.hidden) { say(`Menu, ${$$('[role^=menuitem]', m).length} choices.`); return true; }
  say('No menu for this.'); cue('refuse'); return false;
}
function tools(){
  const t = $('#adtab'); press('tools', t);
  if (!t || !visible(t)) { say('The Tools bar is not on this tab.'); cue('refuse'); return false; }
  const bar = $('#adbar'), open = () => t.getAttribute('aria-expanded') === 'true';
  const into = n => { const f = bar && $$('button,select,input,[tabindex]:not([tabindex="-1"])', bar).find(visible); if (f) { focusEl(f); say('Tools.'); } else if (n) setTimeout(() => into(n - 1), 60); };
  if (open() && bar && bar.contains(document.activeElement)) { t.click(); focusEl(t); say('Tools closed.'); return true; }
  if (!open()) t.click();
  into(8); return true;
}
function tab(d){
  if (modal()) { say('Close this first.'); cue('refuse'); return false; }
  const bs = $$('#tabs button[data-tab]').filter(visible), i = bs.findIndex(b => b.classList.contains('on')); if (!bs.length) return false;
  const nb = bs[(i + d + bs.length) % bs.length], onBar = !!(document.activeElement && document.activeElement.closest('#tabs'));
  press(d > 0 ? 'tab_next' : 'tab_prev', nb); nb.click(); cue('tab'); say(`${nb.textContent.replace(/\s*\d+$/, '').trim()} tab.`);
  const go = n => { const r = regions().find(x => x.row.jump === '1'); if (onBar) focusEl(nb); else if (r) enter(r); else if (n) setTimeout(() => go(n - 1), 80); };
  go(4); return true;
}
function region(d){
  const m = modal(); if (m) { say('Close this first.'); cue('refuse'); return false; }
  const L = regions().filter(r => r.row.jump === '1' && itemsOf(r).length); if (!L.length) { say('No regions here.'); return false; }
  const cur = regionOf(target()), i = L.findIndex(r => r === cur || (cur && r.el.contains(cur.el))), n = i < 0 ? (d > 0 ? 0 : L.length - 1) : (i + d + L.length) % L.length;
  press(d > 0 ? 'region_next' : 'region_prev', null); enter(L[n]); cue('tab'); say(`${L[n].row.title}. ${itemsOf(L[n]).length} items.`);
  return L[n].row.id;
}
function palette(){
  press('palette', null);
  if ($('#cmdk.on')) return back();
  document.dispatchEvent(new KeyboardEvent('keydown', {key: 'k', code: 'KeyK', ctrlKey: true, bubbles: true, cancelable: true})); return true;
}
function chooser(){ const p = $('#fmpanel'); press('chooser', null); FM.open(!p || p.hidden); return true; }
function showHints(on){
  S.forced = on === undefined ? !S.forced : !!on;
  if (S.forced && S.using !== 'pad') using('key'); paintHints(); return S.forced;
}
// The right stick scrolls whatever holds the focused thing, or else the page.
function scroll(dx, dy){
  let el = target() && target().parentElement;
  while (el && el !== body && !(el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(el).overflowY))) el = el.parentElement;
  (el && el !== body ? el : document.scrollingElement).scrollBy({left: dx, top: dy, behavior: 'instant'});
}
const ACT = {move: (a, src) => { const [x, y] = String(a || '0,0').split(',').map(Number); return dir(x, y, {caret: src === 'pad'}); }, confirm, back, context: context_, tools, tab_prev: () => tab(-1), tab_next: () => tab(1), region_prev: () => region(-1), region_next: () => region(1), palette, chooser, hints: () => showHints(), scroll: () => false};
function act(id, arg, src){
  if (!ACT[id]) return false;
  if (src !== 'pad' && S.using !== 'pad') using('key');
  return ACT[id](arg, src);
}

// ------------------------------------------------------------ the keyboard twin
document.addEventListener('keydown', e => {
  if (e.isComposing) return;
  const r = KEYS[comboOf(e)];
  if (!r) { if (e.isTrusted && S.using === 'pad' && e.key !== 'Alt' && e.key !== 'Shift') using('key'); return; }   // a real key press means hands moved to the keyboard (our own synthetic Enter does not)
  e.preventDefault(); e.stopImmediatePropagation(); act(r.action, r.arg, 'key');
}, true);

// ------------------------------------------------------------ the polling loop
const down = b => !!b && (b.pressed || b.value > .5);
const readPad = () => { const l = navigator.getGamepads ? navigator.getGamepads() : []; for (const p of l || []) if (p && p.connected) return p; return null; };
function repeat(key, on, t, fire){   // fire once on the edge, then after repeat_delay, then every repeat_rate while held
  const h = S.held[key];
  if (!on) { delete S.held[key]; return; }
  if (!h) { S.held[key] = {next: t + N('repeat_delay')}; fire(); return; }
  if (t >= h.next) { h.next = t + N('repeat_rate'); fire(); }
}
function tick(t){
  const p = readPad(); if (!p) { stop(); return; }
  S.raf = requestAnimationFrame(tick);
  const dt = S.lastT ? Math.min(.1, (t - S.lastT) / 1000) : 0; S.lastT = t;
  const dirs = {}, vec = [0, 0]; let woke = false;
  const wake = () => { if (S.using !== 'pad') { woke = true; using('pad'); } };
  for (const r of BUTTONS) {
    const on = down(p.buttons[+r.index]), was = S.prev[r.index]; S.prev[r.index] = on;
    if (r.action === 'move') { if (on) { const [x, y] = r.arg.split(',').map(Number); dirs[r.arg] = [x, y]; vec[0] += x; vec[1] += y; } continue; }
    if (on && !was) { wake(); if (!woke || r.action === 'hints') act(r.action, r.arg, 'pad'); else { const t0 = target(); t0 && placeRing(t0); } woke = false; }
  }
  for (const r of STICKS) {
    const x = p.axes[+r.index] || 0, y = p.axes[+r.index + 1] || 0, m = Math.hypot(x, y);
    if (r.action === 'move' && m > N('deadzone')) {
      wake(); vec[0] = x; vec[1] = y;   // a stick leaning is a held direction along its stronger axis
      const k = Math.abs(x) > Math.abs(y) ? [Math.sign(x), 0] : [0, Math.sign(y)]; dirs[k.join(',')] = k;
    }
    if (r.action === 'scroll') { const d = N('scroll_deadzone'), f = v => Math.abs(v) < d ? 0 : Math.sign(v) * (Math.abs(v) - d) / (1 - d); if (f(x) || f(y)) { wake(); scroll(f(x) * N('scroll_speed') * dt, f(y) * N('scroll_speed') * dt); } }
  }
  for (const k of Object.keys(S.held)) if (!dirs[k] && k !== 'radial') delete S.held[k];
  if (radial()) { if (vec[0] || vec[1]) radialPick(vec[0], vec[1]); return; }   // in a ring the direction is a position, not a step
  if (woke) { const t0 = target(); t0 && placeRing(t0); return; }
  for (const k of Object.keys(dirs)) repeat(k, true, t, () => { wake(); dir(dirs[k][0], dirs[k][1], {caret: true}); });
}
function start(){ if (!S.raf) { S.lastT = 0; S.raf = requestAnimationFrame(tick); } }
function stop(){ if (S.raf) cancelAnimationFrame(S.raf); S.raf = 0; S.prev = {}; S.held = {}; if (S.connected && !readPad()) { S.connected = false; if (S.using === 'pad') using(null); say('Controller disconnected.'); } }
addEventListener('gamepadconnected', () => { S.connected = true; start(); using('pad'); paintHints(); say('Controller connected. Press any button.'); });
addEventListener('gamepaddisconnected', () => { setTimeout(() => { if (!readPad()) { if (S.raf) cancelAnimationFrame(S.raf); S.raf = 0; stop(); } }, 0); });
if (readPad()) { S.connected = true; start(); }   // a pad already awake when the page loads

// ------------------------------------------------------------ for tests and other modules
window.FORMS.pad = {dir: (dx, dy) => act('move', dx + ',' + dy), act, region, using, hints: showHints, map: MAP, running: () => !!S.raf, context, regions: () => regions().map(r => r.row.id)};
})();
