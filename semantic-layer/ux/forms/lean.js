// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Next steps (family "lean"): rest on a menu item and the steps people usually take after it are pulled in.
//   off   menus offer one step at a time (as Studio ships);
//   peek  the usual next steps are named under the item, so you learn the road without anything changing;
//   pull  they slide in as choices under the item (or, in a ring menu, as small satellites past its wedge). One press
//         does both steps: the item, then the next step on the thing it acts on (the same field, its piece on the
//         shelves, the chart or the sheet).
// What usually comes next is rows (forms/lean_next.csv: after, then, on, weight, why), matched on the start of an
// item's words, so a row is written once for every field. What this person actually does next is counted on this
// device only (localStorage derpy-lean) and added to the weights, so the suggestions lean toward their own habits.
// dock.js still owns what every item does: a next step is found in the next menu by its words and pressed there, so
// it does exactly what pressing it by hand would, and is refused the same way when it is not available.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const ROWS = (F.ROWS.lean_next || []).map(r => Object.assign({}, r, {w: +r.weight || 1}));
const KEY = 'derpy-lean', el = () => document.getElementById('ctxmenu');
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const say = t => { try { window.FEEL && FEEL.announce ? FEEL.announce(t) : (typeof toast === 'function' && toast(t)); } catch (e) {} };
// an item's own words, without its key hint (Enter, F2) or its submenu arrow
const words = b => { const t = b.querySelector('.tx'); if (t) return t.textContent.replace(/\s+/g, ' ').trim(); const c = b.cloneNode(true); c.querySelectorAll('.kb, .ic').forEach(x => x.remove()); return (c.textContent || '').replace(/[▸✓]/g, '').replace(/\s+/g, ' ').trim(); };
const mine = n => n.nodeType === 1 && n.classList.contains('fm-lean');
let learned = (() => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } })();
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(learned)); } catch (e) {} };
// what a menu was opened on: the element, the field id it carries, and where
let ctx = {target: null, id: '', x: 0, y: 0}, lastPick = null, timer = 0, showingFor = null;
document.addEventListener('contextmenu', e => {
  if (e.target.closest && e.target.closest('input, textarea, select, .ctxmenu')) return;
  const t = e.target, h = t.closest ? t.closest('[data-id]') : null;
  ctx = {target: t, id: h ? h.dataset.id : '', x: e.clientX, y: e.clientY};
}, true);

// the kind of thing a step acts on, so a step this person takes can be learned with where to find it next time
const KINDS = [['#buildpane .shelves .chip[data-id]', '#buildpane .shelves .chip[data-id="{id}"]'], ['#tree .obj[data-id]', '#tree .obj[data-id="{id}"]'], ['#vizbox', '#vizbox'], ['#dsheets [data-dsheet]', '#dsheets [data-dsheet].on'], ['#tiles .tile[data-ti]', 'same']];
const kindOf = t => { for (const [s, on] of KINDS) if (t && t.closest && t.closest(s)) return on; return ''; };
const stem = s => s.split(' ').slice(0, 3).join(' ');

// the next steps for an item's words: the rows that match, plus this person's own counts
function nextFor(label){
  const out = {};
  for (const r of ROWS) if (label.startsWith(r.after)) { const k = r.then + '|' + r.on; out[k] = out[k] || {then: r.then, on: r.on, w: 0, why: r.why}; out[k].w += r.w; }
  for (const [k, n] of Object.entries(learned[stem(label)] || {})){ const [then, on] = k.split('|'); out[k] = out[k] || {then, on, w: 0, why: 'You often do this next'}; out[k].w += 2 * n; if (out[k].why !== 'You often do this next') out[k].why += ' (and you often do)'; }
  return Object.values(out).sort((a, b) => b.w - a.w).slice(0, Math.max(1, +F.token('lean', 'n', 3) || 3));
}
function clear(m){ (m || el() || document).querySelectorAll('.fm-lean').forEach(x => x.remove()); showingFor = null; const h = m && m.querySelector('.fm-hubn'); h && h.remove(); }

function show(b){
  const m = el(); if (!m || m.hidden) return; const form = F.get('lean');
  if (form === 'off' || !b || !b.matches('[data-mi]') || b.getAttribute('aria-disabled') === 'true') { if (!b || !b.closest('.fm-lean')) clear(m); return; }
  if (showingFor === b) return;
  clear(m); const nx = nextFor(words(b)); if (!nx.length) return;
  showingFor = b;
  const radial = m.classList.contains('fm-radial');
  if (form === 'peek'){
    if (radial){ const hub = m.querySelector('.fm-hub'); if (hub){ const s = document.createElement('span'); s.className = 'fm-hubn'; s.textContent = 'then ' + nx.map(n => n.then).join(' · '); hub.appendChild(s); } return; }
    const d = document.createElement('div'); d.className = 'fm-lean fm-peek'; d.setAttribute('role', 'note');
    d.innerHTML = `<span class="fm-lk" aria-hidden="true">then usually</span> ${nx.map(n => `<b title="${esc(n.why)}">${esc(n.then)}</b>`).join('<i aria-hidden="true"> · </i>')}`;
    b.after(d); return;
  }
  // pull: real choices. In a ring they fan out past the item's own wedge
  const g = document.createElement('div'); g.className = 'fm-lean fm-pull' + (radial ? ' fm-sat' : ''); g.setAttribute('role', 'group'); g.setAttribute('aria-label', 'Usual next steps, done together with ' + words(b));
  g.innerHTML = nx.map((n, i) => `<button type="button" role="menuitem" tabindex="-1" class="fm-then" data-then="${i}" title="${esc(n.why)}" style="--fm-k:${i}"><span class="ic" aria-hidden="true">↳</span><span class="tx"><small>then</small> ${esc(n.then)}</span></button>`).join('');
  g._next = nx; g._from = b;
  if (radial){
    const a = (+b.dataset.fmAngle - 90) * Math.PI / 180, outer = parseFloat(F.token('menu', 'outer', '')) || 0, R = parseFloat(getComputedStyle(m).getPropertyValue('--fm-menu-radius')) || outer || 104, k = nx.length;
    const mr = m.getBoundingClientRect();
    [...g.children].forEach((c, i) => { const da = (i - (k - 1) / 2) * .44, r2 = outer ? outer + 42 : R * 1.8;
      // kept on the screen: a satellite that would leave it slides back in along its own line
      const x = Math.max(16 - mr.left, Math.min(innerWidth - 16 - mr.left, mr.width / 2 + Math.cos(a + da) * r2)), y = Math.max(18 - mr.top, Math.min(innerHeight - 18 - mr.top, mr.height / 2 + Math.sin(a + da) * r2));   // from the wheel's centre
      c.style.setProperty('--fm-x', Math.round(x) + 'px'); c.style.setProperty('--fm-y', Math.round(y) + 'px'); c.dataset.fmSide = Math.cos(a + da) > .3 ? 'right' : Math.cos(a + da) < -.3 ? 'left' : 'mid'; });
    m.appendChild(g);
    // measured without transforms (offsetWidth), so the bloom animation cannot fool it
    for (const c of g.children){ const w = c.offsetWidth, x = parseFloat(c.style.getPropertyValue('--fm-x')), side = c.dataset.fmSide, l = mr.left + x - (side === 'left' ? w : side === 'mid' ? w / 2 : 0), dx = l < 8 ? 8 - l : l + w > innerWidth - 8 ? innerWidth - 8 - l - w : 0; if (dx) c.style.setProperty('--fm-x', (x + dx) + 'px'); }
  } else b.after(g);
  cue('tick');
}

// both steps: press the item, then find the next step in the next menu by its words and press it there
function chain(g, i){
  const n = g._next[i], from = g._from, first = words(from), c = Object.assign({}, ctx), m = el();
  from.click();
  setTimeout(() => {
    if (m && !m.hidden){ say(`${first} opened its own choices; the next step waits.`); return; }   // it was a submenu or asked for text
    const sel = n.on === 'same' || !n.on ? null : n.on.replace('{id}', (c.id || '').replace(/"/g, ''));
    let t = sel ? document.querySelector(sel) : (c.target && document.contains(c.target) ? c.target : (c.id ? document.querySelector(`[data-id="${c.id}"]`) : null));
    if (!t || !window.DOCK){ say(`Done: ${first}. The next step, ${n.then}, has nothing to act on here.`); cue('refuse'); return; }
    const r = t.getBoundingClientRect(), x = Math.round(r.left + Math.min(r.width / 2, 60)), y = Math.round(r.top + Math.min(r.height / 2, 40));
    ctx = {target: t, id: c.id, x, y}; F.menu && F.menu.aim && F.menu.aim(x, y, t);
    if (!DOCK.openMenu(t, x, y)){ say(`Done: ${first}. ${n.then} is not offered on that.`); cue('refuse'); return; }
    const b = [...el().querySelectorAll('[data-mi]')].find(b => words(b).startsWith(n.then));
    if (!b || b.getAttribute('aria-disabled') === 'true'){ say(`Done: ${first}. ${n.then} is not available here${b && b.title ? ': ' + b.title : ''}.`); cue('refuse'); b && b.focus(); return; }
    learn(first, n.then, n.on); b.click(); cue('done');
    say(`Done: ${first}, then ${n.then}.`);
  }, 40);
}
function learn(a, b, on){ if (!on) return; const k = stem(a); learned[k] = learned[k] || {}; const kk = b + '|' + on; learned[k][kk] = Math.min(20, (learned[k][kk] || 0) + 1); keep(); }

function watch(){
  const m = el(); if (!m || m.dataset.fmLean) return; m.dataset.fmLean = '1';
  m.addEventListener('focusin', e => { clearTimeout(timer); const b = e.target.closest('button'); if (!b || b.closest('.fm-lean')) return; timer = setTimeout(() => show(b), +F.token('lean', 'wait', 160) || 160); });
  m.addEventListener('pointerover', e => { const b = e.target.closest('[data-mi]'); if (b && F.get('menu') === 'list' && document.activeElement !== b) b.focus({preventScroll: true}); });
  m.addEventListener('click', e => {
    const t = e.target.closest('.fm-then'); if (t){ e.stopPropagation(); e.preventDefault(); chain(t.closest('.fm-lean'), +t.dataset.then); return; }
    const b = e.target.closest('[data-mi]'); if (!b || b.getAttribute('aria-disabled') === 'true') return;
    // a step taken by hand: if it follows a step on the same kind of thing within a minute and a half, count the pair
    const now = Date.now(), w = words(b), on = kindOf(ctx.target);
    if (lastPick && now - lastPick.t < 90000 && on && lastPick.w !== w) learn(lastPick.w, stem(w), on);
    lastPick = {w, t: now};
  }, true);
  m.addEventListener('keydown', e => { const t = document.activeElement; if (t && t.classList.contains('fm-then') && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); e.stopPropagation(); t.click(); } }, true);
  new MutationObserver(() => { if (m.hidden) clear(m); }).observe(m, {attributes: true, attributeFilter: ['hidden']});
}
watch(); document.addEventListener('DOMContentLoaded', watch); window.addEventListener('load', watch);
F.on(f => { if (f === 'lean') clear(); });
F.lean = {next: nextFor, rows: ROWS, learned: () => JSON.parse(JSON.stringify(learned)), forget: () => { learned = {}; keep(); }, mine};
})();
