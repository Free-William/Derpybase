// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The feel library's applier: any element that says what it is (data-fx="bar", "button", "panel"...) takes every
// pattern row that applies to its kind. The patterns, channels, elements, triggers, looks, durations and guards are
// rows in ./rows; curves are rows in viz/geometry/rows/curves.csv. This file only knows how to draw each CHANNEL and
// how to wire each TRIGGER; it knows no pattern by name. Run in node it exposes the same parsing and look math that
// build.js uses to check the guards, so the checker and the page can't disagree.
//
// Rules it keeps whatever the rows say: nothing ever blocks input (every animation can be interrupted mid-way and a
// press can't stick down), under reduced motion only channels that don't move are drawn, Calm drops patterns whose
// calm is off, labels are never touched, and sound only plays through the existing feel cues with sound switched on.
(function (root) {
  'use strict';
  const FX = {};

  // ------------------------------------------------------------------ shared with build.js (node)
  // "scale=1.02 lift=2" -> {scale: 1.02, lift: 2}
  FX.spec = s => { const o = {}; String(s || '').trim().split(/\s+/).filter(Boolean).forEach(kv => { const i = kv.indexOf('='); if (i < 1) throw new Error(`"${kv}" is not channel=amount`); const v = +kv.slice(i + 1); if (!isFinite(v)) throw new Error(`"${kv}": amount is not a number`); o[kv.slice(0, i)] = v; }); return o; };
  // rest value of each channel: the gain stretches the distance from it
  FX.REST = {scale: 1, scale_y: 1, opacity: 1, width: 1, dim_others: 1};
  FX.UNGAINED = {hold: 1, count: 1, check: 1, glide: 1, underline: 1, inset: 1, shadow: 1, outline: 1, dim_others: 1};
  FX.gain = (sp, g) => { const o = {}; Object.keys(sp).forEach(k => { const r = FX.REST[k] != null ? FX.REST[k] : 0;
    o[k] = FX.UNGAINED[k] || g === 1 ? sp[k] : +(r + (sp[k] - r) * g).toFixed(4);
    if (k === 'opacity' || k === 'dim_others') o[k] = Math.max(0, Math.min(1, o[k])); }); return o; };
  // the look's version of a pattern: amounts, curve and duration
  FX.inLook = (p, look, durations) => {
    const g = +(look && look.gain) || 1, dg = +(look && look.duration_gain) || 1, swaps = {};
    String(look && look.curves || '').split(/\s+/).filter(Boolean).forEach(s => { const [a, b] = s.split('>'); swaps[a] = b; });
    const curve = swaps[p.curve] || p.curve;
    // a duration named after the curve (rebound_desk) follows the curve's swap (rebound_arcade), so a spring plays true
    const dur = p.duration === p.curve && swaps[p.curve] && durations[swaps[p.curve]] != null ? swaps[p.curve] : p.duration;
    // an entrance starts from 'not there yet', which no look stretches; the look still changes its curve
    const amt = s => s && s !== 'same' && s !== 'off' ? FX.gain(FX.spec(s), p.trigger === 'enter' ? 1 : g) : s;
    return {curve, duration: dur, ms: Math.round((+durations[dur] || 0) * dg), does: amt(p.does), calm: amt(p.calm), reduced: p.reduced ? FX.spec(p.reduced) : {}};
  };
  // a pattern's repeat: once | n | loop@hz  -> {n, hz}
  FX.repeat = r => { r = String(r || 'once'); if (r === 'once') return {n: 1}; const m = /^loop@([\d.]+)$/.exec(r); if (m) return {n: Infinity, hz: +m[1]}; if (/^\d+$/.test(r)) return {n: +r}; throw new Error(`repeat "${r}" is not once, a count or loop@hz`); };
  FX.ROWFILES = ['sources', 'channels', 'elements', 'durations', 'triggers', 'looks', 'guards', 'patterns'];

  if (typeof document === 'undefined') { if (typeof module !== 'undefined') module.exports = FX; return; }

  // ------------------------------------------------------------------ browser
  const LIB = root.FX_LIB || {};
  const by = (rows, k) => Object.fromEntries((rows || []).map(r => [r[k], r]));
  FX.lib = LIB; FX.P = by(LIB.patterns, 'pattern'); FX.E = by(LIB.elements, 'element'); FX.T = by(LIB.triggers, 'trigger');
  FX.L = by(LIB.looks, 'look'); FX.D = Object.fromEntries((LIB.durations || []).map(r => [r.duration, +r.ms])); FX.C = LIB.curves || {};
  const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} }};
  const mq = q => root.matchMedia ? root.matchMedia(q).matches : false;
  FX.reduced = () => document.body && document.body.dataset.fxReduced === '1' || mq('(prefers-reduced-motion: reduce)');
  FX.opaque = () => document.body && document.body.dataset.fxOpaque === '1' || mq('(prefers-reduced-transparency: reduce)') || mq('(forced-colors: active)');
  FX.calm = () => { const b = document.body; return !!(b && (b.dataset.calm === '1' || b.classList.contains('feel-calm'))) || !!(root.FEEL && root.FEEL.calm && root.FEEL.calm()); };
  FX.look = el => { const h = el && el.closest && el.closest('[data-look]'); return (h && h.dataset.look) || (document.body && document.body.dataset.look) || 'desk'; };
  FX.sound = store.get('derpy-sound') === 'on';
  FX.setSound = on => { FX.sound = !!on; store.set('derpy-sound', on ? 'on' : 'off'); };
  FX.log = [];   // what played: {pattern, el kind, look, mode} (tests and the demo read it)

  // which patterns an element takes for a trigger: rows that apply to its kind, status use (trial only when named),
  // narrowed by data-fx-use / data-fx-skip on it or an ancestor
  const listAttr = (el, a) => { const h = el.closest(`[${a}]`); return h ? h.getAttribute(a).split(/\s+/).filter(Boolean) : null; };
  FX.patternsFor = (el, trigger) => { const kind = el.dataset.fx, use = listAttr(el, 'data-fx-use'), skip = listAttr(el, 'data-fx-skip') || [];
    return (LIB.patterns || []).filter(p => p.trigger === trigger && p.applies_to.split(/\s+/).includes(kind) && !skip.includes(p.pattern)
      && (use ? use.includes(p.pattern) : p.status === 'use') && p.status !== 'refused'); };

  // ------------------------------------------------------------------ channels -> CSS
  const isSvg = el => el instanceof SVGElement;
  const colorOf = el => getComputedStyle(el).getPropertyValue('--fx-c').trim() || (isSvg(el) ? getComputedStyle(el).fill : '') || 'rgb(90,120,220)';
  const glowC = (el, a) => { const c = colorOf(el), m = /rgba?\(([^)]+)\)/.exec(c); return m ? `rgba(${m[1].split(',').slice(0, 3).join(',')},${a})` : c; };
  // one frame of CSS for a spec (amounts already in the look)
  function frame(el, sp) {
    const f = {}, tr = [], fil = [], sh = [];
    if (sp.lift) tr.push(`translateY(${-sp.lift}px)`);
    if (sp.slide) tr.push(`translateX(${(el.dataset.fxSide === 'left' ? -1 : 1) * sp.slide}px)`);
    if (sp.tilt) tr.push(`rotate(${sp.tilt}deg)`);
    if (sp.scale != null) tr.push(`scale(${sp.scale})`);
    if (sp.scale_y != null) tr.push(`scaleY(${sp.scale_y})`);
    if (tr.length) f.transform = tr.join(' ');
    if (sp.lightness) fil.push(`brightness(${(1 + sp.lightness / 100).toFixed(3)})`);
    if (sp.rim) fil.push(`brightness(${(1 + sp.rim * .18).toFixed(3)})`);
    if (sp.glow) (isSvg(el) ? fil : sh).push(isSvg(el) ? `drop-shadow(0 0 ${(sp.glow * 14).toFixed(1)}px ${glowC(el, .85)})` : `0 0 ${(sp.glow * 22).toFixed(1)}px ${(sp.glow * 4).toFixed(1)}px ${glowC(el, .45)}`);
    if (sp.shadow) (isSvg(el) ? fil : sh).push(isSvg(el) ? `drop-shadow(0 ${sp.shadow * 2}px ${sp.shadow * 2.5}px rgba(0,0,0,.25))` : `0 ${sp.shadow * 2}px ${sp.shadow * 6}px rgba(0,0,0,.2)`);
    if (sp.inset && !isSvg(el)) sh.push(`inset 0 ${sp.inset * 2}px ${sp.inset * 5}px rgba(0,0,0,.28)`);
    if (sp.rim && !isSvg(el)) sh.push(`inset 0 1px 0 rgba(255,255,255,${Math.min(1, sp.rim).toFixed(2)})`);
    if (sp.outline) { if (isSvg(el)) { f.stroke = 'var(--fx-ring, #1d2bd6)'; f.strokeWidth = `${sp.outline}px`; } else sh.push(`0 0 0 ${sp.outline}px var(--fx-ring, #1d2bd6)`); }
    if (fil.length) f.filter = fil.join(' ');
    if (sh.length) f.boxShadow = sh.join(', ');
    if (sp.opacity != null) f.opacity = sp.opacity;
    if (sp.ghost != null) { f.opacity = sp.ghost; if (isSvg(el)) { f.strokeDasharray = '3 2'; f.stroke = 'currentColor'; } else f.outline = '1.5px dashed currentColor'; }
    if (sp.blur && !isSvg(el)) f.backdropFilter = `blur(${sp.blur}px)`;
    if (sp.glass != null && !isSvg(el)) f.backgroundColor = `color-mix(in srgb, var(--fx-surface, var(--card, #fff)) ${Math.round(sp.glass * 100)}%, transparent)`;
    if (sp.width && isSvg(el)) f.strokeWidth = `${(parseFloat(getComputedStyle(el).strokeWidth) || 1.5) * sp.width}px`;
    return f;
  }
  // the resting frame for the same properties, so every animation starts and ends on what the page drew
  function restFor(f) { const r = {}; Object.keys(f).forEach(k => { r[k] = {transform: 'none', filter: 'none', boxShadow: 'none', opacity: 1, backdropFilter: 'none', outline: '0px solid transparent', strokeDasharray: 'none'}[k]; if (r[k] === undefined) delete r[k]; }); return r; }

  // channels that aren't a CSS frame: drawn by a helper, each one self-cleaning
  const SPECIAL = {
    ring(el, v, o) { const r = el.getBoundingClientRect(), d = document.createElement('span'); d.className = 'fx-ring'; d.setAttribute('aria-hidden', 'true');
      Object.assign(d.style, {left: `${r.left + r.width / 2}px`, top: `${r.top + r.height / 2}px`, width: `${Math.max(8, Math.min(r.width, r.height))}px`, height: `${Math.max(8, Math.min(r.width, r.height))}px`, borderColor: glowC(el, .7)});
      document.body.appendChild(d); const a = d.animate([{transform: 'translate(-50%,-50%) scale(1)', opacity: o.opacity != null ? o.opacity : .5}, {transform: `translate(-50%,-50%) scale(${1 + v / 12})`, opacity: 0}], {duration: o.ms, easing: o.easing, iterations: o.iterations || 1});
      a.onfinish = a.oncancel = () => d.remove(); return a; },
    shake(el, v, o) { return el.animate([0, -1, 1, -.6, .6, -.25, 0].map(k => ({transform: `translateX(${k * v}px)`})), {duration: o.ms, easing: 'linear', composite: 'add'}); },
    count(el, v, o) { const to = +el.dataset.fxTo, from = +el.dataset.fxFrom; if (!isFinite(to) || !isFinite(from)) return null; const fmt = x => (Math.abs(to) >= 100 ? Math.round(x) : Math.round(x * 10) / 10).toLocaleString();
      if (o.instant) { el.textContent = fmt(to); return null; } const ease = curveFn(o.curve), t0 = performance.now(), steps = Math.max(1, v);
      const tick = now => { const t = Math.min(1, (now - t0) / o.ms), q = Math.round(ease(t) * steps) / steps; el.textContent = fmt(from + (to - from) * q); if (t < 1) el._fxCount = requestAnimationFrame(tick); };
      cancelAnimationFrame(el._fxCount); el._fxCount = requestAnimationFrame(tick); return null; },
    check(el, v, o) { const r = el.getBoundingClientRect(), s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('class', 'fx-check'); s.setAttribute('aria-hidden', 'true'); s.setAttribute('viewBox', '0 0 24 24');
      Object.assign(s.style, {left: `${r.right - 26}px`, top: `${r.top + r.height / 2 - 11}px`}); s.innerHTML = '<path d="M5 12.5l4.5 4.5L19 7.5" pathLength="1"/>'; document.body.appendChild(s);
      const p = s.firstChild, a = p.animate([{strokeDashoffset: 1}, {strokeDashoffset: 0}], {duration: o.instant ? 1 : o.ms, easing: o.easing, fill: 'forwards'}); setTimeout(() => s.remove(), (o.instant ? 0 : o.ms) + 900); return a; },
    trace(el, v) { document.querySelectorAll('.fx-trace').forEach(t => t.remove()); const r = el.getBoundingClientRect(), d = document.createElement('span'); d.className = 'fx-trace'; d.setAttribute('aria-hidden', 'true');
      Object.assign(d.style, {left: `${r.left + r.width / 2 + scrollX}px`, top: `${r.top - 9 + scrollY}px`, opacity: v, background: colorOf(el)}); document.body.appendChild(d); return null; },
    trail(el, v, o) { if (!isSvg(el) || !el.getTotalLength) return null; const c = el.cloneNode(), L = el.getTotalLength(); c.removeAttribute('data-fx'); c.setAttribute('aria-hidden', 'true'); c.classList.add('fx-trail');
      c.style.strokeDasharray = `${L * v} ${L}`; el.after(c); const a = c.animate([{strokeDashoffset: L, opacity: .9}, {strokeDashoffset: -L * v, opacity: 0}], {duration: o.ms, easing: o.easing}); a.onfinish = () => c.remove(); return a; },
    glide(el, v, o) { const ring = FX.focusRing(), r = el.getBoundingClientRect(), to = {left: `${r.left - 4}px`, top: `${r.top - 4}px`, width: `${r.width + 8}px`, height: `${r.height + 8}px`};
      const from = ring.dataset.on === '1' ? {left: ring.style.left, top: ring.style.top, width: ring.style.width, height: ring.style.height} : to;
      Object.assign(ring.style, to); ring.dataset.on = '1'; ring.style.borderWidth = `${o.outline || 2}px`; if (o.instant || from === to) return null;
      return ring.animate([from, to], {duration: o.ms, easing: o.easing}); },
    underline(el, v, o) { if (o.instant) return null; return el.animate([{backgroundSize: '0% 3px'}, {backgroundSize: '100% 3px'}], {duration: o.ms, easing: o.easing}); },
    dim_others(el, v, o) { const kind = el.dataset.fx, host = el.closest('[data-fx-group]') || el.parentNode; const sib = [...host.querySelectorAll(`[data-fx="${kind}"]`)].filter(x => x !== el);
      const anims = sib.map(s => s.animate([{opacity: 1}, {opacity: v}], {duration: o.instant ? 1 : o.ms, easing: o.easing, fill: 'forwards'})); return {anims}; },
  };
  FX.focusRing = () => { let r = document.querySelector('.fx-focus-ring'); if (!r) { r = document.createElement('div'); r.className = 'fx-focus-ring'; r.setAttribute('aria-hidden', 'true'); document.body.appendChild(r); } return r; };

  // curve id -> CSS easing (built by build.js) and a JS function for counters
  const curveFn = id => { const s = FX.C[id] || 'linear', m = /^linear\((.*)\)$/.exec(s);
    if (m) { const pts = m[1].split(',').map(Number), n = pts.length - 1; return t => { const x = t * n, i = Math.min(n - 1, Math.floor(x)); return pts[i] + (pts[i + 1] - pts[i]) * (x - i); }; }
    const b = /cubic-bezier\(([^)]+)\)/.exec(s); if (!b) return t => t; const [x1, y1, x2, y2] = b[1].split(',').map(Number);
    return t => { let lo = 0, hi = 1, u = t; for (let i = 0; i < 30; i++) { u = (lo + hi) / 2; const x = 3 * (1 - u) * (1 - u) * u * x1 + 3 * (1 - u) * u * u * x2 + u * u * u; if (x < t) lo = u; else hi = u; } return 3 * (1 - u) * (1 - u) * u * y1 + 3 * (1 - u) * u * u * y2 + u * u * u; }; };
  FX.easing = id => FX.C[id] || 'linear';

  // ------------------------------------------------------------------ play one pattern on one element
  const LAYERS = new WeakMap();   // el -> {layer: [animations]}
  const stopLayer = (el, layer, back) => { const L = LAYERS.get(el) || {}, a = L[layer]; if (!a) return; delete L[layer];
    a.forEach(x => { if (x && x.anims) x.anims.forEach(y => back ? (y.reverse(), y.onfinish = () => y.cancel()) : y.cancel()); else if (x) { if (back && x.playState !== 'idle') { x.reverse(); x.onfinish = () => x.cancel(); } else x.cancel(); } }); };
  FX.play = function (el, id, opt) {
    opt = opt || {}; const p = FX.P[id]; if (!p || !el) return null;
    const kind = FX.E[el.dataset.fx]; if (kind && kind.kind === 'text' && el.dataset.fx === 'label') return null;   // labels: never
    const reduced = FX.reduced(), calm = FX.calm(), lk = FX.L[opt.look || FX.look(el)] || FX.L.desk, V = FX.inLook(p, lk, FX.D);
    let sp, mode = 'full';
    if (reduced) { sp = V.reduced; mode = 'reduced'; }
    else if (calm) { if (p.calm === 'off') { FX.log.push({pattern: id, el: el.dataset.fx, look: lk.look, mode: 'calm-off'}); return null; } sp = V.calm === 'same' ? V.does : V.calm; mode = 'calm'; }
    else sp = V.does;
    if (FX.opaque() && p.opaque) sp = Object.assign({}, sp, FX.spec(p.opaque));
    sp = Object.assign({}, sp);
    if (reduced) Object.keys(sp).forEach(k => { if ((LIB.channels || []).some(c => c.channel === k && c.moves === '1')) delete sp[k]; });
    const instant = reduced || V.ms === 0, ms = instant ? (p.shape === 'blip' ? 260 : 0) : V.ms, easing = instant ? 'linear' : FX.easing(V.curve);
    const rep = FX.repeat(p.repeat), iterations = rep.n === Infinity ? Infinity : rep.n;
    const layer = (FX.T[p.trigger] || {}).layer || 'once', base = {ms: Math.max(1, ms), easing, curve: V.curve, instant, outline: sp.outline, iterations: reduced ? 1 : iterations};
    FX.log.push({pattern: id, el: el.dataset.fx, look: lk.look, mode, ms});
    const anims = [], hold = sp.hold || 0; delete sp.hold;
    const played = {};
    Object.keys(SPECIAL).forEach(k => { if (sp[k] != null) { played[k] = 1; anims.push(SPECIAL[k](el, sp[k], Object.assign({}, base, {opacity: sp.opacity}))); delete sp[k]; } });
    // a rolling number still lands on its new value when the roll itself is left out
    if (/(^|\s)count=/.test(p.does) && !played.count) SPECIAL.count(el, 0, {instant: true});
    const f = frame(el, sp);
    if (Object.keys(f).length) {
      const r = restFor(f); let kf;
      if (p.shape === 'to') kf = [r, f];
      else if (p.shape === 'from') kf = [f, r];
      else kf = hold ? [Object.assign({offset: 0}, f), Object.assign({offset: Math.min(.6, hold / Math.max(1, ms + hold))}, f), Object.assign({offset: 1}, r)] : [r, Object.assign({offset: .3}, f), r];
      const delay = (opt.index || 0) * Math.min(+p.stagger || 0, 300 / Math.max(1, opt.count || 1));
      const a = el.animate(kf, {duration: Math.max(1, ms + (p.shape === 'blip' ? hold : 0)), easing: p.shape === 'blip' ? 'linear' : easing, iterations: base.iterations, delay: reduced ? 0 : delay, fill: p.shape === 'to' ? 'forwards' : 'backwards'});
      anims.push(a);
    }
    if (p.sound && FX.sound && !reduced && root.FEEL && root.FEEL.play) try { root.FEEL.play(p.sound, {el}); } catch (e) {}
    else if (p.sound && FX.sound && FX.tone) FX.tone(p.sound, el);
    if (['to'].includes(p.shape) || iterations === Infinity) { const L = LAYERS.get(el) || {}; L[layer] = (L[layer] || []).concat(anims); LAYERS.set(el, L); }
    return anims;
  };
  // run every pattern for a trigger; triggers that undo another play that layer back to rest
  FX.fire = function (el, trigger, opt) {
    const t = FX.T[trigger]; if (!t || !el || !el.dataset || !el.dataset.fx) return [];
    if (t.undoes) { stopLayer(el, FX.T[t.undoes].layer, true); if (trigger === 'blur') { const r = document.querySelector('.fx-focus-ring'); if (r) r.dataset.on = '0'; } }
    else if (t.layer !== 'once') stopLayer(el, t.layer, false);
    const ps = FX.patternsFor(el, trigger);
    // the focus ring is one shared overlay, so its patterns ride along with whatever takes focus
    if (trigger === 'focus') (LIB.patterns || []).filter(p => p.trigger === 'focus' && p.status === 'use' && p.applies_to.split(/\s+/).includes('focus_ring')).forEach(p => ps.push(p));
    return ps.map(p => FX.play(el, p.pattern, opt));
  };
  ['enter', 'commit', 'refuse', 'done', 'error', 'edge', 'relocate', 'open', 'close'].forEach(t => {
    FX[t] = (els, opt) => { const list = els && els.length != null && !els.dataset ? [...els] : [els]; list.forEach((el, i) => FX.fire(el, t, Object.assign({index: i, count: list.length}, opt))); };
  });
  FX.changed = (el, from, to) => { if (from != null) { el.dataset.fxFrom = from; el.dataset.fxTo = to; } return FX.fire(el, 'change'); };
  FX.live = (el, on) => on === false ? stopLayer(el, 'loop', false) : FX.fire(el, 'live');

  // ------------------------------------------------------------------ wiring: one listener set per root
  FX.bind = function (rootEl) {
    rootEl = rootEl || document; if (rootEl._fxBound) return; rootEl._fxBound = true;
    const kindOf = e => e.target && e.target.closest ? e.target.closest('[data-fx]') : null;
    const pressed = new Set(); let rest = null, drag = null;
    rootEl.addEventListener('pointerover', e => { const el = kindOf(e); if (!el || el.contains(e.relatedTarget)) return; FX.fire(el, 'hover');
      clearTimeout(rest); rest = setTimeout(() => FX.fire(el, 'preview'), 350); });
    rootEl.addEventListener('pointerout', e => { const el = kindOf(e); if (!el || el.contains(e.relatedTarget)) return; clearTimeout(rest); FX.fire(el, 'unhover'); stopLayer(el, 'preview', true); if (pressed.has(el)) { pressed.delete(el); FX.fire(el, 'release'); } });
    rootEl.addEventListener('pointerdown', e => { const el = kindOf(e); if (!el) return; pressed.add(el); FX.fire(el, 'press'); drag = {el, x: e.clientX, y: e.clientY, on: false}; });
    const up = () => { pressed.forEach(el => FX.fire(el, 'release')); pressed.clear(); if (drag && drag.on) FX.fire(drag.el, 'drop'); drag = null; };
    rootEl.addEventListener('pointerup', up); rootEl.addEventListener('pointercancel', up);
    rootEl.addEventListener('pointermove', e => { if (drag && !drag.on && drag.el.draggable !== false && drag.el.dataset.fxDrag === '1' && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 4) { drag.on = true; FX.fire(drag.el, 'drag'); } });
    rootEl.addEventListener('keydown', e => { if (e.key !== 'Enter' && e.key !== ' ') return; const el = kindOf(e); if (!el || pressed.has(el)) return; pressed.add(el); FX.fire(el, 'press'); });
    rootEl.addEventListener('keyup', e => { if (e.key === 'Enter' || e.key === ' ') up(); });
    rootEl.addEventListener('focusin', e => { const el = kindOf(e); if (!el) return; let vis = true; try { vis = el.matches(':focus-visible'); } catch (x) {} if (vis) FX.fire(el, 'focus'); });
    rootEl.addEventListener('focusout', e => { const el = kindOf(e); if (el) FX.fire(el, 'blur'); });
    // a pick is the element's own aria state, so the page decides and FX only answers
    const mo = new MutationObserver(ms => ms.forEach(m => { const el = m.target; if (!el.dataset || !el.dataset.fx) return; const v = el.getAttribute(m.attributeName) === 'true';
      if (v !== (m.oldValue === 'true')) FX.fire(el, v ? 'select' : 'deselect'); }));
    mo.observe(rootEl === document ? document.body : rootEl, {subtree: true, attributes: true, attributeOldValue: true, attributeFilter: ['aria-pressed', 'aria-selected']});
    (rootEl === document ? document.body : rootEl).querySelectorAll('[data-fx]').forEach(el => FX.fire(el, 'rest'));
  };

  // ------------------------------------------------------------------ a tiny fallback voice for pages without feel.js:
  // one soft mallet per cue, low-passed and quiet (the muted mix our human approved), only when sound is on
  let AC = null;
  const PITCH = {tap: 660, mark: 520, refuse: 196, bonk: 147, done: 784, drop: 392, open: 587, close: 494, wave: 440, tab: 698};
  FX.tone = function (cue, el) { if (!FX.sound || !PITCH[cue]) return; try { AC = AC || new (root.AudioContext || root.webkitAudioContext)(); } catch (e) { return; }
    const t = AC.currentTime, o = AC.createOscillator(), g = AC.createGain(), lp = AC.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1900;
    let f = PITCH[cue]; if (cue === 'mark' && el) { const v = +el.dataset.v; if (isFinite(v)) f = 330 + Math.max(0, Math.min(1, v)) * 440; }
    o.type = cue === 'refuse' || cue === 'bonk' ? 'triangle' : 'sine'; o.frequency.setValueAtTime(f, t); if (cue === 'refuse') o.frequency.exponentialRampToValueAtTime(f * .8, t + .16);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.12 * .35, t + .006); g.gain.exponentialRampToValueAtTime(.0005, t + .22);
    o.connect(lp); lp.connect(g); g.connect(AC.destination); o.start(t); o.stop(t + .25); };

  root.FX = FX;
})(typeof window !== 'undefined' ? window : globalThis);
