// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Menu forms: the same right-click menu in five shapes. Studio's menus are built by dock/dock.js into #ctxmenu as
// buttons, and that file keeps owning what is in a menu and what each item does. This file only gives those same
// buttons another form, so every menu in Studio (a field, a piece, a mark, a tile, a sheet, a map box) changes
// together and nothing a menu can do is lost:
//   list     as dock.js draws it;
//   radial   the items in a ring around the pointer. A direction is enough: anywhere in an item's wedge chooses it,
//            so the target is as wide as the screen, and a stick can point at it. More than a ring holds goes
//            behind a More slice;
//   palette  a sheet at the pointer with a box to type in, which narrows the items;
//   strip    labelled buttons in a row beside the thing itself;
//   tiles    big squares with the icon on top, four to a row, as a console's home screen: easy to aim at from a sofa.
// A menu that asks for typed text (rename, a new group) always stays a list, because a ring cannot hold a text box.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const el = () => document.getElementById('ctxmenu');
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const num = (name, d) => { const v = parseFloat(F.token('menu', name, d)); return isFinite(v) ? v : d; };
let at = {x: 0, y: 0, target: null}, mine = false, more = false, start = {x: 0, y: 0, t: 0, armed: false}, down = 0;
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };

// where the menu was asked for: dock.js clamps its own left/top for a list, so the forms place themselves from this
document.addEventListener('contextmenu', e => {
  if (e.target.closest && e.target.closest('input, textarea, select, .ctxmenu')) return;
  if (e.button === 2 || e.clientX || e.clientY) at = {x: e.clientX, y: e.clientY, target: e.target};
  else { const r = e.target.getBoundingClientRect(); at = {x: r.left + Math.min(24, r.width / 2), y: r.bottom + 2, target: e.target}; }
  more = false; aimedAt = performance.now();
}, true);

const items = m => [...m.querySelectorAll('button[role^="menuitem"]')].filter(b => !b.classList.contains('fm-more'));
const clampTo = (m, x, y, w, h) => { m.style.left = Math.max(6, Math.min(x, innerWidth - w - 6)) + 'px'; m.style.top = Math.max(6, Math.min(y, innerHeight - h - 6)) + 'px'; };

const WHEELS = ['radial', 'pie', 'arc'];
function plain(m){ m.style.removeProperty('width'); m.style.removeProperty('height'); m.classList.remove('fm-radial', 'fm-pie', 'fm-arc', 'fm-arcdown', 'fm-palette', 'fm-strip', 'fm-tiles', 'fm-moreopen'); m.style.removeProperty('--fm-n'); m.querySelectorAll('.fm-catch, .fm-hub, .fm-more, .fmq, .fm-disc').forEach(x => x.remove()); items(m).forEach(b => { b.hidden = false; b.classList.remove('fm-over'); b.removeAttribute('data-fm-slot'); b.removeAttribute('data-fm-angle'); b.removeAttribute('data-fm-side'); b.style.removeProperty('max-width'); b.style.removeProperty('--fm-x'); b.style.removeProperty('--fm-y'); b.style.removeProperty('--fm-i'); b.style.removeProperty('--fm-rot'); }); }

// ------------------------------------------------------------ radial: three kinds of wheel, one set of rules
// ring  pills on a ring around the pointer (the first radial);
// pie   a weapon wheel: the disc is cut into wedges, each wedge is the whole of its direction, the hub names the pick;
// arc   a fan of cards held over the pointer like a hand: the cards spread on an arc, the one you point at rises.
// All three choose by direction from where you pressed, take a flick (press, move, let go), keep arrows and Tab, and
// list under themselves what a wheel cannot hold. The numbers for each are rows (forms/tokens.csv, form pie / arc).
const SVGNS = 'http://www.w3.org/2000/svg';
function radial(m, kind){
  kind = kind || 'radial';
  const tk = num;   // the tokens of the form in use
  const all = items(m), ring = Math.max(4, tk('ring', 8)), R = tk('radius', 104);
  // what the ring cannot hold is listed under it straight away: one press reaches every choice, as in the list menu
  const onRing = all.slice(0, ring), over = all.slice(ring);
  m.classList.add('fm-radial'); if (kind !== 'radial') m.classList.add('fm-' + kind); m.classList.toggle('fm-moreopen', over.length > 0);
  const slots = onRing.slice();
  const n = slots.length; m.style.setProperty('--fm-n', n);
  over.forEach(b => b.classList.add('fm-over'));
  const hub = document.createElement('div'); hub.className = 'fm-hub'; hub.setAttribute('aria-hidden', 'true');
  const ch = m.querySelector('.ch'); hub.innerHTML = `<span class="fm-hubt">${ch ? ch.innerHTML : ''}</span><span class="fm-hubs"></span>`; m.prepend(hub);
  const c = document.createElement('div'); c.className = 'fm-catch'; c.setAttribute('aria-hidden', 'true'); m.prepend(c);
  const extra = over.length ? over.length * 38 + 20 : 0;
  if (kind === 'pie'){
    // the wedges: the outer radius is the disc, the inner one the hub; a label sits in the middle of its wedge
    const Ro = tk('outer', 158), Ri = tk('inner', 46), Rm = (Ro + Ri) / 2, gap = tk('gap', 2.5), half = Ro + 10;
    const cx = Math.max(half + 6, Math.min(at.x, innerWidth - half - 6)), cy = Math.max(half + 6, Math.min(at.y, innerHeight - half - 6 - extra));
    m.style.left = (cx - half) + 'px'; m.style.top = (cy - half) + 'px'; m.style.width = 2 * half + 'px'; m.style.height = 2 * half + 'px';
    const svg = document.createElementNS(SVGNS, 'svg'); svg.setAttribute('class', 'fm-disc'); svg.setAttribute('viewBox', `${-half} ${-half} ${2 * half} ${2 * half}`); svg.setAttribute('aria-hidden', 'true');
    const P = (r, deg) => { const a = (deg - 90) * Math.PI / 180; return [(r * Math.cos(a)).toFixed(1), (r * Math.sin(a)).toFixed(1)]; };
    let paths = `<circle class="fm-rim" r="${Ro + 6}"/>`;
    slots.forEach((b, i) => {
      const w = 360 / n, a0 = i * w - w / 2 + gap / 2, a1 = i * w + w / 2 - gap / 2, big = a1 - a0 > 180 ? 1 : 0;
      const [x0, y0] = P(Ro, a0), [x1, y1] = P(Ro, a1), [x2, y2] = P(Ri, a1), [x3, y3] = P(Ri, a0);
      paths += `<path class="fm-wedge" data-w="${i}" d="M${x0} ${y0}A${Ro} ${Ro} 0 ${big} 1 ${x1} ${y1}L${x2} ${y2}A${Ri} ${Ri} 0 ${big} 0 ${x3} ${y3}Z"/>`;
      const [tx, ty] = P(Ro + 1, i * w); paths += `<circle class="fm-tick" data-w="${i}" cx="${tx}" cy="${ty}" r="2.4"/>`;
    });
    svg.innerHTML = paths; m.prepend(svg);
    slots.forEach((b, i) => {
      const deg = i * 360 / n, a = (deg - 90) * Math.PI / 180;
      b.style.setProperty('--fm-x', Math.round(Math.cos(a) * Rm) + 'px'); b.style.setProperty('--fm-y', Math.round(Math.sin(a) * Rm) + 'px'); b.style.setProperty('--fm-i', i);
      b.dataset.fmSlot = i; b.dataset.fmAngle = Math.round(deg); b.dataset.fmSide = 'mid'; b.style.maxWidth = Math.round(Math.min(104, 2 * Math.PI * Rm / n - 6)) + 'px';
    });
    c.style.setProperty('--fm-cx', cx + 'px'); c.style.setProperty('--fm-cy', cy + 'px');
  } else if (kind === 'arc'){
    // a hand of cards: they hang from a point below the pointer, so the fan arcs over the place you pressed. Near the
    // top of the window the hand turns over and fans out below instead
    const spread = tk('spread', 150), Rh = tk('radius', 230), lift = tk('lift', 64), cw = tk('card-w', 92), chh = tk('card-h', 104);
    // the top card stands `lift` above the press, so the pointer is never under a card and the fan arcs over it
    const up = at.y > lift + chh;
    const half = Rh * Math.sin(Math.min(spread, 179) / 2 * Math.PI / 180) + cw;
    const cx = Math.max(half + 4, Math.min(at.x, innerWidth - half - 4));
    // compute exact card vertical bounds relative to cy so neither hub nor overflow (.fm-over) ever leaves the viewport
    let minDy = up ? -lift - chh / 2 : -62, maxDy = up ? 62 : lift + chh / 2;
    for (let i = 0; i < n; i++){
      const t = n === 1 ? 0 : -spread / 2 + i * spread / (n - 1), a = (t - 90) * Math.PI / 180, s = up ? 1 : -1;
      const dy = (up ? -lift + Rh : lift - Rh) + s * Rh * Math.sin(a);
      minDy = Math.min(minDy, dy - chh / 2); maxDy = Math.max(maxDy, dy + chh / 2);
    }
    const H = Math.ceil(Math.max(Math.abs(minDy), Math.abs(maxDy), 64));
    const cy = Math.max(H + 6, Math.min(at.y, innerHeight - H - 6 - extra));
    const px = cx, py = up ? cy - lift + Rh : cy + lift - Rh;   // the pivot the cards hang from
    m.style.left = (cx - half) + 'px'; m.style.top = (cy - H) + 'px'; m.style.width = 2 * half + 'px'; m.style.height = 2 * H + 'px';
    m.classList.toggle('fm-arcdown', !up);
    slots.forEach((b, i) => {
      const t = n === 1 ? 0 : -spread / 2 + i * spread / (n - 1), a = (t - 90) * Math.PI / 180, s = up ? 1 : -1;
      const x = px + Rh * Math.cos(a), y = py + s * Rh * Math.sin(a);
      b.style.setProperty('--fm-x', Math.round(x - cx) + 'px'); b.style.setProperty('--fm-y', Math.round(y - cy) + 'px'); b.style.setProperty('--fm-i', i);
      b.style.setProperty('--fm-rot', ((up ? t : -t) * .7).toFixed(1) + 'deg');
      const deg = (Math.atan2(y - cy, x - cx) * 180 / Math.PI + 90 + 360) % 360;
      b.dataset.fmSlot = i; b.dataset.fmAngle = Math.round(deg); b.dataset.fmSide = 'mid'; b.style.maxWidth = cw + 'px';
    });
    c.style.setProperty('--fm-cx', cx + 'px'); c.style.setProperty('--fm-cy', cy + 'px');
  } else {
    slots.forEach((b, i) => {
      const deg = i * 360 / n, a = (deg - 90) * Math.PI / 180;
      // a wider ring left and right than up and down, because labels are wider than they are tall
      const cx = Math.cos(a), side = cx > .3 ? 'right' : cx < -.3 ? 'left' : 'mid';
      b.style.setProperty('--fm-x', Math.round(cx * R) + 'px'); b.style.setProperty('--fm-y', Math.round(Math.sin(a) * R) + 'px'); b.style.setProperty('--fm-i', i);
      b.dataset.fmSlot = i; b.dataset.fmAngle = Math.round(deg); b.dataset.fmSide = side;
    });
    // the anchor is the pointer. Only the ring itself must fit: a label on the edge side is cut to the room there is.
    // The menu's own box is the ring's (so "where is the menu" has an honest answer for a script or a screen reader)
    const edge = R + num('edge', 102), hw = R + 96, hh = R + 34;
    const cx = Math.max(edge, Math.min(at.x, innerWidth - edge)), cy = Math.max(hh, Math.min(at.y, innerHeight - hh - extra));
    m.style.left = (cx - hw) + 'px'; m.style.top = (cy - hh) + 'px'; m.style.width = 2 * hw + 'px'; m.style.height = 2 * hh + 'px';
    c.style.setProperty('--fm-cx', cx + 'px'); c.style.setProperty('--fm-cy', cy + 'px');
    slots.forEach(b => { const x = parseFloat(b.style.getPropertyValue('--fm-x')), room = b.dataset.fmSide === 'left' ? cx + x - 6 : b.dataset.fmSide === 'right' ? innerWidth - (cx + x) - 6 : 2 * Math.min(cx + x, innerWidth - cx - x) - 12; b.style.maxWidth = Math.max(72, Math.min(184, room)) + 'px'; });
  }
  // the pointer may already sit inside a wedge: nothing is pointed at until it has moved a little
  start = {x: at.x, y: at.y, t: Date.now(), armed: false};
  const first = slots.find(b => b.getAttribute('aria-disabled') !== 'true') || slots[0]; first && first.focus({preventScroll: true});
  say(m);
}
const say = m => {
  const h = m.querySelector('.fm-hubs'), a = document.activeElement; if (!h) return;
  const on = a && m.contains(a) && a.matches('button'), off = on && a.getAttribute('aria-disabled') === 'true';
  h.textContent = !on ? '' : off ? (a.title || a.getAttribute('aria-description') || 'Not available here') : (a.querySelector('.tx') || a).textContent.trim();
  h.classList.toggle('fm-no', !!off);
  const w = on ? a.dataset.fmSlot : null; m.querySelectorAll('.fm-disc [data-w]').forEach(p => { const lit = p.dataset.w === w; p.classList.toggle('on', lit); p.classList.toggle('off', lit && !!off); });
};
// pointing: the wedge under the pointer takes focus; inside the dead zone nothing is chosen
function point(m, x, y){
  const r = m.getBoundingClientRect(), dx = x - (r.left + r.width / 2), dy = y - (r.top + r.height / 2), d = Math.hypot(dx, dy);
  if (d < num('dead', 26)) return null;
  const deg = (Math.atan2(dy, dx) * 180 / Math.PI + 90 + 360) % 360, slots = [...m.querySelectorAll('[data-fm-slot]')];
  let best = null, gap = 999; for (const b of slots){ const g = Math.abs(((deg - +b.dataset.fmAngle + 540) % 360) - 180); if (g < gap){ gap = g; best = b; } }
  if (m.classList.contains('fm-arc') && gap > num('cone', 55)) return null;
  return best;
}

// ------------------------------------------------------------ palette
function palette(m){
  m.classList.add('fm-palette');
  const q = document.createElement('input'); q.className = 'fmq'; q.type = 'text'; q.setAttribute('aria-label', 'Type to narrow these choices'); q.placeholder = 'Type to narrow…'; q.autocomplete = 'off'; q.spellcheck = false;
  const ch = m.querySelector('.ch'); (ch || m.firstChild).after(q);
  // at the pointer, like every menu (the floor: a right-click answers where you clicked), kept whole on the page
  const w = Math.min(num('palette-w', 400), innerWidth - 24), h = Math.min(m.getBoundingClientRect().height || 360, innerHeight - 24);
  m.style.width = w + 'px'; clampTo(m, at.x - 14, at.y - 12, w, h);
  q.focus({preventScroll: true}); mark(m);
}
const mark = m => { const L = items(m); L.forEach(b => b.classList.remove('fm-next')); const q = m.querySelector('.fmq'); if (!q || document.activeElement !== q) return; const b = L.find(b => !b.hidden && b.getAttribute('aria-disabled') !== 'true'); b && b.classList.add('fm-next'); };
function narrow(m){
  const q = m.querySelector('.fmq'); if (!q) return; const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
  let shown = 0; for (const b of items(m)){ const t = b.textContent.toLowerCase(), ok = words.every(w => t.includes(w)); b.hidden = !ok; if (ok) shown++; }
  m.classList.toggle('fm-none', !shown); mark(m); m.querySelectorAll('.sep').forEach(s => { s.hidden = !!words.length; });
}

// ------------------------------------------------------------ strip
function strip(m){
  m.classList.add('fm-strip');
  const t = at.target && at.target.closest ? at.target.closest('[data-id], .tile, .vpiece, [data-v], [data-dsheet], .gnode') || at.target : null;
  // beside the thing when the thing is small (a field, a piece, a tab); on something large (a chart, a tile) at the pointer
  const tr = t && document.contains(t) ? t.getBoundingClientRect() : null;
  const r = tr && tr.height <= num('strip-near', 80) && at.x >= tr.left - 4 && at.x <= tr.right + 4 ? {left: Math.max(tr.left, at.x - 60), bottom: Math.min(tr.bottom, at.y + 28), top: Math.max(tr.top, at.y - 28), width: tr.width}   /* never further than a row from the pointer */ : {left: at.x - 14, bottom: at.y + 10, top: at.y - 10, width: 0};
  const w = Math.min(680, innerWidth - 16); m.style.maxWidth = w + 'px';
  const h = m.getBoundingClientRect().height || 44;
  clampTo(m, r.left, r.bottom + 6 + h > innerHeight ? r.top - h - 6 : r.bottom + 6, m.getBoundingClientRect().width, h);
}

// ------------------------------------------------------------ tiles: big squares with the icon on top, as a console's home screen
function tiles(m){
  m.classList.add('fm-tiles');
  const r = m.getBoundingClientRect(); clampTo(m, at.x - 20, at.y - 20, r.width, r.height);
}

function dress(){
  const m = el(); if (!m || mine) return;
  mine = true;
  try {
    plain(m);
    if (m.hidden){ m.style.removeProperty('max-width'); return; }
    const asked = F.get('menu'), wheel = WHEELS.includes(asked), long = wheel && items(m).length > Math.max(4, num('ring', 8)) + num('under', 8);
    const form = m.querySelector('.dmin') || long ? 'list' : asked;
    m.dataset.fmForm = form;
    if (WHEELS.includes(form)) radial(m, form); else if (form === 'palette') palette(m); else if (form === 'strip') strip(m); else if (form === 'tiles') tiles(m);
    if (form !== 'list') cue('open');
    if (form !== 'list' && !calm()){ m.classList.remove('fm-in'); void m.offsetWidth; m.classList.add('fm-in'); }
  } finally { Promise.resolve().then(() => { mine = false; }); }
}
function watch(){
  const m = el(); if (!m || m.dataset.fmWatch) return; m.dataset.fmWatch = '1';
  new MutationObserver(recs => { if (mine) return; if (recs.every(r => r.type === 'childList' && [...r.addedNodes, ...r.removedNodes].every(n => n.nodeType === 1 && n.classList.contains('fm-lean')))) return; dress(); }).observe(m, {childList: true, attributes: true, attributeFilter: ['hidden']});
  // a menu that grows after it opened (a next-step note, a longer list) is kept whole on the page
  try { new ResizeObserver(() => { if (m.hidden || m.classList.contains('fm-radial') || m.dataset.fmForm === 'list') return; const r = m.getBoundingClientRect(); if (r.bottom > innerHeight - 6) m.style.top = Math.max(6, innerHeight - r.height - 6) + 'px'; }).observe(m); } catch (e) {}
  m.addEventListener('focusin', () => { say(m); mark(m); });
  m.addEventListener('pointermove', e => {
    if (!m.classList.contains('fm-radial') || (e.target.closest && e.target.closest('.fm-over, .fm-lean'))) return;
    const sat = m.querySelector('.fm-sat');
    if (sat){
      const sb = sat.querySelectorAll('.fm-then');
      if (sb.length){
        const mr = m.getBoundingClientRect(), cx = mr.left + mr.width / 2, cy = mr.top + mr.height / 2;
        const activeSlot = document.activeElement && document.activeElement.hasAttribute('data-fm-slot') ? document.activeElement : null;
        if (activeSlot){
          const ar = activeSlot.getBoundingClientRect();
          let x0 = ar.left, y0 = ar.top, x1 = ar.right, y1 = ar.bottom;
          for (const s of sb){ const sr = s.getBoundingClientRect(); x0 = Math.min(x0, sr.left); y0 = Math.min(y0, sr.top); x1 = Math.max(x1, sr.right); y1 = Math.max(y1, sr.bottom); }
          if (e.clientX >= x0 - 16 && e.clientX <= x1 + 16 && e.clientY >= y0 - 16 && e.clientY <= y1 + 16){
            const d = Math.hypot(e.clientX - cx, e.clientY - cy), sd = Math.hypot(ar.left + ar.width / 2 - cx, ar.top + ar.height / 2 - cy);
            if (d >= sd - 12) return;
          }
        }
      }
    }
    if (!start.armed){ if (Math.hypot(e.clientX - start.x, e.clientY - start.y) < num('arm', 10)) return; start.armed = true; }
    const b = point(m, e.clientX, e.clientY); if (b && document.activeElement !== b){ b.focus({preventScroll: true}); cue('tick'); }
  });
  // press, flick, let go: when the button that opened the ring is held and released over a wedge, that wedge is chosen
  document.addEventListener('pointerdown', e => { if (e.button === 2) down = Date.now(); }, true);
  document.addEventListener('pointerup', e => {
    if (e.button !== 2 || m.hidden || !m.classList.contains('fm-radial') || (e.target.closest && e.target.closest('.fm-over'))) return;
    if (!start.armed || Date.now() - down < num('hold', 220)) return;
    const sat = e.target.closest && e.target.closest('.fm-then'); if (sat){ e.preventDefault(); sat.click(); return; }
    const b = point(m, e.clientX, e.clientY); if (b){ e.preventDefault(); b.click(); }
  }, true);
  m.addEventListener('click', e => {
    { const off = e.target.closest('button[aria-disabled="true"]'); if (off && m.dataset.fmForm !== 'list'){ cue('bonk'); off.classList.remove('fm-nope'); void off.offsetWidth; off.classList.add('fm-nope'); } }
    if (e.target.closest('.fm-more')){ e.stopPropagation(); more = !more; cue('tap'); dress(); const b = m.querySelector(more ? '.fm-over:not([aria-disabled="true"])' : '.fm-more'); b && b.focus({preventScroll: true}); return; }
    if (m.classList.contains('fm-radial') && (e.target === m || e.target.closest('.fm-catch, .fm-hub'))){ e.stopPropagation(); const b = point(m, e.clientX, e.clientY); if (b) b.click(); else if (window.DOCK && DOCK.closeMenu) DOCK.closeMenu(true); }
  }, true);
  m.addEventListener('input', e => { if (e.target.classList.contains('fmq')) narrow(m); });
  m.addEventListener('keydown', e => {
    const form = m.dataset.fmForm;
    if (form === 'palette'){
      const vis = items(m).filter(b => !b.hidden && b.getAttribute('aria-disabled') !== 'true'), a = document.activeElement, inQ = a && a.classList.contains('fmq'), i = vis.indexOf(a);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); e.stopPropagation(); const d = e.key === 'ArrowDown' ? 1 : -1; const n = inQ ? (d > 0 ? vis[0] : vis[vis.length - 1]) : (i + d < 0 || i + d >= vis.length ? m.querySelector('.fmq') : vis[i + d]); n && n.focus({preventScroll: true}); return; }
      if (inQ){ if (e.key === 'Enter'){ e.preventDefault(); e.stopPropagation(); const b = vis.find(b => b.getAttribute('aria-disabled') !== 'true'); b && b.click(); return; } if (e.key !== 'Escape' && e.key !== 'Tab') e.stopPropagation(); return; }
      if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && e.key !== ' '){ const q = m.querySelector('.fmq'); if (q){ q.focus(); } }   // typing anywhere goes to the box
    }
    if ((form === 'strip' || form === 'tiles') && (e.key === 'ArrowRight' || e.key === 'ArrowLeft') && !(e.key === 'ArrowLeft' && m.querySelector('[data-mi] .ic[data-ic="←"]'))){
      const L = items(m), i = L.indexOf(document.activeElement); if (i < 0) return; e.preventDefault(); e.stopPropagation(); L[(i + (e.key === 'ArrowRight' ? 1 : -1) + L.length) % L.length].focus({preventScroll: true});
    }
    if (WHEELS.includes(form) && document.activeElement && document.activeElement.hasAttribute('data-fm-slot') && (e.key === 'ArrowRight' || e.key === 'ArrowLeft' || (e.key === 'Tab' && !m.querySelector('.fm-over')))){
      const L = [...m.querySelectorAll('[data-fm-slot]')], i = L.indexOf(document.activeElement), d = e.key === 'ArrowLeft' || (e.key === 'Tab' && e.shiftKey) ? -1 : 1;
      e.preventDefault(); e.stopPropagation(); L[((i < 0 ? 0 : i + d) + L.length) % L.length].focus({preventScroll: true}); cue('tick'); return;
    }
    if (e.key === 'Tab' && form !== 'list' && form !== 'palette'){ e.preventDefault(); e.stopPropagation(); const L = items(m).filter(b => b.offsetParent), i = L.indexOf(document.activeElement); L.length && L[(i + (e.shiftKey ? -1 : 1) + L.length) % L.length].focus({preventScroll: true}); return; }
    if (WHEELS.includes(form) && document.activeElement && document.activeElement.classList.contains('fm-more') && (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowRight')){ e.preventDefault(); e.stopPropagation(); document.activeElement.click(); }
  }, true);
}
watch(); document.addEventListener('DOMContentLoaded', watch); window.addEventListener('load', watch);
F.on(f => { if (f === 'menu' && window.DOCK && DOCK.closeMenu) DOCK.closeMenu(false); });
// The press that opens a menu can also nudge the page (the chart takes focus and the pane settles by a pixel), and that
// scroll arrives just after the menu is up. dock.js closes its menu on any scroll, so the menu would vanish as it appears.
// A scroll in the first moments after the press is never the person scrolling: it is kept from closing the menu.
let aimedAt = -1e9;
window.addEventListener('scroll', e => { if (performance.now() - aimedAt < +F.token('menu', 'settle', 160) && !(el() && e.target instanceof Node && el().contains(e.target))) e.stopPropagation(); }, true);
F.menu = {aim: (x, y, target) => { at = {x, y, target: target || null}; more = false; aimedAt = performance.now(); }, dress, point: (x, y) => { const m = el(); return m ? point(m, x, y) : null; }, at: () => Object.assign({}, at)};
})();
