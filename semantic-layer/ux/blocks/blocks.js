// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Blocks: a small set of directly workable pieces, each drawn from a spec row and bound to a value in a data row.
// A dial, a slider, a number box, a select, a toggle, a cell (and a run of cells), a meter. They know nothing about
// what the value means: a spec says the range, step, unit and curve, and a binding says how to read and write it.
// Every block speaks one protocol, so whatever holds the rows hears the same four calls from all of them:
//
//   bind.get()            the value now (a number, or the cell's state)
//   bind.begin()          a change is starting (open an edit)
//   bind.set(v)           write the value into the row; then bind.live() while it is still moving
//   bind.commit(label)    the change is done: make it one edit. Return false to refuse; the block snaps back
//   bind.cancel()         nothing changed after all
//   bind.reset()          optional: the value to go back to on double-click or Delete (null for none)
//   bind.show()           optional: the block has focus or the pointer (say which row this is)
//   bind.cue(name)        optional: a sound or pulse; by default window.FEEL.play when a feel layer is on the page
//
// A spec is a plain object, usually a row: {kind, label, name, lo, hi, step, unit, curve: 'lin'|'log', options: 'a|b|c',
// tip, prefix}. `prefix` adds a host's own class names beside the blocks' (bk-dial and <prefix>-knob) so a host can keep
// its style sheet. No HTML strings are used, nothing is fetched, and less motion is honoured (blocks.css).
'use strict';
(function(root){
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const SVG = /^(svg|path|circle|line)$/;
function h(sel, attrs){ const m = sel.split('.'), el = SVG.test(m[0]) ? document.createElementNS('http://www.w3.org/2000/svg', m[0]) : document.createElement(m[0] || 'div');
  const cls = m.slice(1).filter(Boolean); if (cls.length) el.setAttribute('class', cls.join(' '));
  let start = 1; if (attrs && typeof attrs === 'object' && !(attrs instanceof Node) && !Array.isArray(attrs)){ start = 2;
    for (const k in attrs){ const v = attrs[k]; if (v == null || v === false) continue; if (k === 'text') el.textContent = v; else if (k.slice(0, 2) === 'on' && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (k === 'style' && typeof v === 'object'){ for (const p in v){ if (p.slice(0, 2) === '--') el.style.setProperty(p, v[p]); else el.style[p] = v[p]; } } else el.setAttribute(k, v === true ? '' : v); } }
  for (let i = start; i < arguments.length; i++){ const add = k => { if (k == null || k === false) return; if (Array.isArray(k)) k.forEach(add); else el.appendChild(k instanceof Node ? k : document.createTextNode(String(k))); }; add(arguments[i]); }
  return el; }

// ---- numbers: a value in words, and the value's place between lo and hi (0..1) on a straight or a log scale
function fmt(c, v){ if (c.kind === 'select') return ((c.options || '').split('|')[Math.round(v)] || ''); const st = +c.step || 1, dp = st >= 1 ? 0 : st >= .1 ? 1 : st >= .01 ? 2 : 3;
  if (c.unit === 'Hz') return v >= 1000 ? (v / 1000).toFixed(v >= 10000 ? 1 : 2) + ' kHz' : Math.round(v) + ' Hz';
  if (c.unit === 's' && v < 1) return Math.round(v * 1000) + ' ms';
  return (+(+v).toFixed(dp)) + (c.unit ? ' ' + c.unit : ''); }
const toNorm = (c, v) => c.curve === 'log' ? Math.log(v / c.lo) / Math.log(c.hi / c.lo) : (v - c.lo) / (c.hi - c.lo);
function fromNorm(c, n){ n = clamp(n, 0, 1); let v = c.curve === 'log' ? c.lo * Math.pow(c.hi / c.lo, n) : +c.lo + n * (c.hi - c.lo); const st = +c.step || 1; if (c.curve !== 'log' || st >= 1) v = Math.round(v / st) * st; else v = +v.toPrecision(3); return clamp(+v.toFixed(4), +c.lo, +c.hi); }

// ---- the protocol, with every optional call filled in
function bound(b){ const cue = n => { const F = root.FEEL; if (F && F.play) F.play(n); };
  return {get: b.get, set: b.set || (() => {}), begin: b.begin || (() => {}), live: b.live || (() => {}), commit: b.commit || (() => true), cancel: b.cancel || (() => {}), reset: b.reset || (() => null), show: b.show || (() => {}), cue: b.cue || cue, press: b.press}; }
const cls = (c, generic, own) => '.bk.' + generic + (c.prefix ? '.' + c.prefix + '-ctl.' + c.prefix + '-' + own : '') + (c.cls ? '.' + String(c.cls).trim().split(/\s+/).join('.') : '');
const part = (c, generic, own) => '.' + generic + (c.prefix ? '.' + c.prefix + '-' + own : '');
const nameOf = c => c.name || String(c.label || '').toLowerCase();
function finish(el, c, paint){ el.bkPaint = paint; el.bkSpec = c; paint(); return el; }
// a refused change: the value is put back by whoever refused; the block repaints and shakes its head once
function refused(el, paint){ paint(); el.classList.remove('bk-no'); void el.offsetWidth; el.classList.add('bk-no'); setTimeout(() => el.classList.remove('bk-no'), 400); }

// ---- dial and slider: one value, dragged up or down, wheeled, or stepped with the keyboard
function turn(c, bind, slider){ const B = bound(bind), name = nameOf(c); let arc, dot, thumb, fill;
  const face = slider ? h('span' + part(c, 'bk-track', 'fader-t'), {}, fill = h('i'), thumb = h('b'))
    : h('svg', {viewBox: '0 0 40 40', 'aria-hidden': 'true'}, h('circle' + part(c, 'bk-dial-bg', 'knob-bg'), {cx: 20, cy: 20, r: 15}), arc = h('path' + part(c, 'bk-dial-arc', 'knob-arc')), dot = h('line' + part(c, 'bk-dial-dot', 'knob-dot'), {x1: 20, y1: 20, x2: 20, y2: 8}));
  const out = h('output', {'aria-hidden': 'true'});
  const el = h('div' + cls(c, slider ? 'bk-slider' : 'bk-dial', slider ? 'fader' : 'knob'), {role: 'slider', tabindex: 0, 'aria-label': name, 'aria-valuemin': c.lo, 'aria-valuemax': c.hi, 'aria-orientation': 'vertical', title: (c.tip ? c.tip + ' ' : '') + '(drag up or down; Shift is fine; double-click puts it back)'}, face, h('span' + part(c, 'bk-label', 'ctl-l'), {text: c.label}), out);
  const paint = () => { const v = +B.get(); if (isNaN(v)) return; const n = clamp(toNorm(c, v), 0, 1); el.setAttribute('aria-valuenow', v); el.setAttribute('aria-valuetext', fmt(c, v)); out.textContent = fmt(c, v);
    if (slider){ thumb.style.bottom = n * 100 + '%'; fill.style.height = n * 100 + '%'; }
    else { const mid = +c.lo < 0 ? clamp(toNorm(c, 0), 0, 1) : 0, ang = t => (-135 + t * 270) * Math.PI / 180, pt = t => [20 + 15 * Math.sin(ang(t)), 20 - 15 * Math.cos(ang(t))], a = pt(Math.min(mid, n)), b = pt(Math.max(mid, n));
      arc.setAttribute('d', `M${a[0].toFixed(2)} ${a[1].toFixed(2)} A15 15 0 ${Math.abs(n - mid) * 270 > 180 ? 1 : 0} 1 ${b[0].toFixed(2)} ${b[1].toFixed(2)}`); dot.setAttribute('transform', `rotate(${-135 + n * 270} 20 20)`); } };
  const label = v => name + ' ' + fmt(c, v);
  // moving: write, say it is live, repaint. done: the same, then one edit (or a refusal)
  const put = (v, done) => { B.begin(); B.set(v); if (done){ if (B.commit(label(v)) === false) return refused(el, paint), false; } else B.live(); paint(); B.show(); return true; };
  let drag = null;
  el.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); el.focus(); try { el.setPointerCapture(e.pointerId); } catch (err) {} drag = {y: e.clientY, n: toNorm(c, +B.get()), moved: false}; B.begin(); el.classList.add('on'); });
  el.addEventListener('pointermove', e => { if (!drag) return; const dn = (drag.y - e.clientY) / (e.shiftKey ? 900 : slider ? 120 : 170); if (Math.abs(drag.y - e.clientY) > 1) drag.moved = true; const v = fromNorm(c, drag.n + dn); if (v !== +B.get()) put(v, false); });
  const up = () => { if (!drag) return; const m = drag.moved; drag = null; el.classList.remove('on'); if (!m) return B.cancel(); if (B.commit(label(+B.get())) === false) refused(el, paint); else { B.cue('tick'); paint(); } };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  const back = () => { const s = B.reset(); if (s == null) return false; if (put(+s, true)) B.cue('clear'); return true; };
  el.addEventListener('dblclick', back);
  el.addEventListener('wheel', e => { if (document.activeElement !== el) return; e.preventDefault(); const g = +B.get(), d = -Math.sign(e.deltaY); let v = fromNorm(c, toNorm(c, g) + d * (e.shiftKey ? .005 : .02)); if (v === g && c.curve !== 'log') v = clamp(g + d * (+c.step || 1), +c.lo, +c.hi); put(v, true); }, {passive: false});
  el.addEventListener('keydown', e => { const g = +B.get(), n = toNorm(c, g), small = Math.max(1 / 200, (+c.step || 1) / (c.hi - c.lo)), d = {ArrowUp: small, ArrowRight: small, ArrowDown: -small, ArrowLeft: -small, PageUp: .1, PageDown: -.1}[e.key];
    if (d != null){ e.preventDefault(); let v = fromNorm(c, n + d); if (v === g && c.curve !== 'log') v = clamp(g + Math.sign(d) * (+c.step || 1), +c.lo, +c.hi); put(v, true); }
    else if (e.key === 'Home'){ e.preventDefault(); put(+c.lo, true); } else if (e.key === 'End'){ e.preventDefault(); put(+c.hi, true); }
    else if (e.key === 'Delete' || e.key === 'Backspace'){ if (back()) e.preventDefault(); } });
  el.addEventListener('focus', B.show); el.addEventListener('pointerenter', B.show);
  return finish(el, c, paint); }
const dial = (c, bind) => turn(c, bind, false), slider = (c, bind) => turn(c, bind, true);

// ---- a number box and a select: the browser's own controls, on the same protocol
function number(c, bind){ const B = bound(bind), name = nameOf(c), el = h('label' + cls(c, 'bk-number', 'numbox'), {title: c.tip}, h('span', {text: c.label}));
  const i = h('input', {type: 'number', min: c.lo, max: c.hi, step: c.step, inputmode: 'decimal', 'aria-label': name, onfocus: B.show}); el.appendChild(i); if (c.unit) el.appendChild(h('small', {text: c.unit}));
  const paint = () => { const v = +B.get(); if (!isNaN(v) && document.activeElement !== i) i.value = v; };
  i.addEventListener('change', () => { const v = clamp(+i.value || +c.lo, +c.lo, +c.hi); B.begin(); B.set(v); if (B.commit(name + ' ' + fmt(c, v)) === false){ i.value = B.get(); refused(el, paint); } else { i.value = v; B.show(); } });
  return finish(el, c, paint); }
function select(c, bind){ const B = bound(bind), name = nameOf(c), el = h('label' + cls(c, 'bk-select', 'sel'), {title: c.tip}, h('span', {text: c.label}));
  const s = h('select', {'aria-label': name, onfocus: B.show, onpointerenter: B.show}, (c.options || '').split('|').map((o, i) => h('option', {value: i, text: o}))); el.appendChild(s);
  const paint = () => { const v = +B.get(); if (!isNaN(v)) s.value = String(Math.round(v)); };
  s.addEventListener('change', () => { const v = +s.value; B.begin(); B.set(v); if (B.commit(name + ' ' + fmt(c, v)) === false) refused(el, paint); else { B.cue('toggle'); B.show(); } });
  return finish(el, c, paint); }

// ---- a toggle: one value that is on or off (spec.on and spec.off say what is written; '1' and '0' unless told)
function toggle(c, bind){ const B = bound(bind), name = nameOf(c), on = c.on == null ? '1' : String(c.on), off = c.off == null ? '0' : String(c.off);
  const el = h('button' + cls(c, 'bk-toggle', 'toggle'), {type: 'button', role: 'switch', 'aria-label': name, title: c.tip}, h('i', {'aria-hidden': 'true'}), h('span' + part(c, 'bk-label', 'ctl-l'), {text: c.label}));
  const is = () => String(B.get()) === on, paint = () => { el.setAttribute('aria-checked', String(is())); };
  el.addEventListener('click', () => { const to = is() ? off : on; B.begin(); B.set(to); if (B.commit(name + (to === on ? ' on' : ' off')) === false) refused(el, paint); else { B.cue('toggle'); paint(); B.show(); } });
  el.addEventListener('focus', B.show); el.addEventListener('pointerenter', B.show);
  return finish(el, c, paint); }

// ---- a cell: one pressable square. Bound to a value it is on or off (a step in a grid, an hour in a schedule);
// with bind.press and no value it is momentary (a key). strength is where on the cell it was pressed, 0 top to 1
// bottom, or null when it was pressed from the keyboard.
function cell(c, bind){ const B = bound(bind || {}), name = nameOf(c), on = c.on == null ? '1' : String(c.on), off = c.off == null ? '0' : String(c.off), held = !!B.get;
  const attrs = {role: 'button', tabindex: c.tab == null ? 0 : c.tab, 'aria-label': name, title: c.tip, style: c.style};
  if (c.data) for (const k in c.data) attrs['data-' + k] = c.data[k];
  const el = h('div' + cls(c, 'bk-cell', 'cell'), attrs, c.label != null && c.label !== '' ? h('span', {text: c.label}) : null);
  const is = () => held && String(B.get()) === on, paint = () => { if (held){ el.setAttribute('aria-pressed', String(is())); el.classList.toggle('bk-on', is()); } };
  el.bkPress = strength => { if (B.press) B.press(strength == null ? null : strength); if (!held) return true; const to = is() ? off : on; B.begin(); B.set(to); if (B.commit(name + (to === on ? ' on' : ' off')) === false){ refused(el, paint); return false; } B.cue(to === on ? 'snap' : 'unsnap'); paint(); B.show(); return true; };
  el.bkSet = to => { if (!held || is() === to) return false; return el.bkPress(null); };
  el.addEventListener('focus', B.show); el.addEventListener('pointerenter', B.show);
  return finish(el, c, paint); }
// a run of cells that work as one thing: one tab stop, arrows move between them (opts.move says how far each arrow
// goes, so a keyboard can make Up an octave and a grid can make it a row), Enter or Space presses, and a press that
// is dragged across cells presses each one it crosses (held cells are all set to what the first one became).
function cells(list, opts){ opts = opts || {}; const move = Object.assign({ArrowRight: 1, ArrowLeft: -1, ArrowUp: -(opts.cols || 1), ArrowDown: opts.cols || 1}, opts.move || {});
  const wrap = h('div.bk-cells' + (opts.cls ? '.' + String(opts.cls).trim().split(/\s+/).join('.') : ''), {role: opts.role || 'group', 'aria-label': opts.label, style: opts.style});
  let focus = clamp(opts.focus == null ? 0 : opts.focus, 0, Math.max(0, list.length - 1));
  list.forEach((el, i) => { el.tabIndex = i === focus ? 0 : -1; el.bkIndex = i; wrap.appendChild(el); });
  const setFocus = (i, quiet) => { i = clamp(i, 0, list.length - 1); if (list[focus]) list[focus].tabIndex = -1; focus = i; list[i].tabIndex = 0; if (!quiet || document.activeElement !== list[i]) list[i].focus({preventScroll: !!quiet}); if (!quiet && list[i].scrollIntoView) list[i].scrollIntoView({block: 'nearest', inline: 'nearest'}); if (opts.onfocus) opts.onfocus(i); };
  const hit = e => { const t = document.elementFromPoint(e.clientX, e.clientY), k = t && t.closest && t.closest('.bk-cell'); if (!k || k.parentNode !== wrap) return null; const r = k.getBoundingClientRect(); return {el: k, strength: clamp((e.clientY - r.top) / r.height, 0, 1)}; };
  let down = null;
  wrap.addEventListener('pointerdown', e => { if (e.button) return; const k = hit(e); if (!k) return; e.preventDefault(); try { wrap.setPointerCapture(e.pointerId); } catch (err) {} setFocus(k.el.bkIndex, true); k.el.bkPress(k.strength); down = {last: k.el, to: k.el.classList.contains('bk-on')}; });
  wrap.addEventListener('pointermove', e => { if (!down) return; const k = hit(e); if (!k || k.el === down.last) return; down.last = k.el; if (k.el.hasAttribute('aria-pressed')) k.el.bkSet(down.to); else k.el.bkPress(k.strength); });
  const up = () => { down = null; }; wrap.addEventListener('pointerup', up); wrap.addEventListener('pointercancel', up);
  wrap.addEventListener('keydown', e => { const d = move[e.key]; if (d != null){ e.preventDefault(); e.stopPropagation(); setFocus(focus + d); } else if (e.key === 'Home'){ e.preventDefault(); setFocus(0); } else if (e.key === 'End'){ e.preventDefault(); setFocus(list.length - 1); }
    else if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); e.stopPropagation(); list[focus].bkPress(null); } });
  wrap.bkFocus = setFocus; wrap.bkPaint = () => list.forEach(el => el.bkPaint()); wrap.bkCells = list; wrap.classList.add('bk'); return wrap; }

// ---- a meter: a value shown, not worked. get() is asked on every repaint
function meter(c, get){ const fill = h('i'), out = h('output'), el = h('div' + cls(c, 'bk-meter', 'meter'), {role: 'meter', 'aria-label': nameOf(c), 'aria-valuemin': c.lo, 'aria-valuemax': c.hi, title: c.tip}, h('span' + part(c, 'bk-label', 'ctl-l'), {text: c.label}), h('span.bk-meter-t', {}, fill), out);
  const paint = () => { const v = +get(); if (isNaN(v)) return; const n = clamp(toNorm(c, v), 0, 1); el.setAttribute('aria-valuenow', v); el.setAttribute('aria-valuetext', fmt(c, v)); fill.style.width = n * 100 + '%'; out.textContent = fmt(c, v); el.classList.toggle('bk-over', c.warn != null && v > +c.warn); };
  return finish(el, c, paint); }

// a spec row's kind picks the block (a host's older words for a dial and a slider are understood)
const KINDS = {dial, knob: dial, slider, fader: slider, number, select, toggle, cell};
function make(c, bind){ const f = KINDS[c.kind]; if (!f) throw new Error('blocks: no block of kind "' + c.kind + '" (' + Object.keys(KINDS).join(', ') + ')'); return f(c, bind); }
// repaint every block under an element from its row (after an undo, a load, or someone else's edit)
function repaint(el){ (el || document).querySelectorAll('.bk').forEach(b => { if (b.bkPaint) b.bkPaint(); }); }

root.BLOCKS = {make, dial, slider, number, select, toggle, cell, cells, meter, repaint, fmt, toNorm, fromNorm, kinds: Object.keys(KINDS)};
})(typeof window !== 'undefined' ? window : globalThis);
