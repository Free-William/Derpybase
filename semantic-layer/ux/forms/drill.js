// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Drill-down forms. Studio opens a field's card on hover (app.html showTip, drawn by tipHTML) and a tool's card on
// rest (adapt/canvas.js, ADAPT.canvas.peek). This file does not draw those cards again. It wraps showTip, lets the card
// be drawn as it always is, then reshapes or extends it, and it uses ADAPT.canvas's own public calls for tools. What each
// form does is read from the rows (forms/tokens.csv, family "drill"):
//   depth 0 + lock 0  glance: the card is a name and one line; it cannot be entered, so nothing holds it open or nests in
//                     it. "More" (or ? on a focused row) opens the whole card. A tool shows the same small card.
//   open / field-open deep: the card opens already down the path the row names. A field shows its rule, then its rows
//                     (a measure's rows, or a dimension's most common values); a tool's card clicks through the chips
//                     of adapt/peeks.csv named in open, so nothing nests deeper than the card's own levels.
// Card (the default) changes nothing: showTip runs as it was.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const $ = s => document.querySelector(s);
const esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const tok = (n, d) => F.token('drill', n, d);
const num = (n, d) => { const v = parseFloat(tok(n, d)); return isFinite(v) ? v : d; };
const path = n => String(tok(n, '') || '').split('>').map(s => s.trim()).filter(Boolean);
// the form a row set describes: depth 0 is a glance, a path to open is deep, anything else is the card
const mode = () => num('depth', 9) <= 0 ? 'glance' : (path('field-open').length || path('open').length) ? 'deep' : 'card';
const sentence = (t, n) => { t = String(t || '').replace(/\s+/g, ' ').trim(); const m = t.match(/^.*?[.!?](\s|$)/); let s = m ? m[0].trim() : t; if (s.length > n) s = s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…'; return s; };
const G = n => { try { return (0, eval)(n); } catch (e) { return undefined; } };   // the page's own top-level names (FB, MEAS, DIM, ...)

// ------------------------------------------------------------ a field's card
let orig = null, last = {el: null, id: null}, hush = false;
function rule(f){
  const rows = [];
  if (f.formula) rows.push(['Rule', `<code>${esc(f.formula)}</code>`]);
  else rows.push(['Rule', esc(f.role === 'measure' ? 'Summed from its rows' : 'A value on each row')]);
  if (f.came_from) rows.push(['From', esc(f.came_from)]);
  if (f.grain) rows.push(['Grain', esc(f.grain)]);
  if (f.additivity) rows.push(['Adds up', esc(f.additivity)]);
  rows.push(['Approval', esc(f.approval + (f.owner ? ' · ' + f.owner : ''))]);
  return `<span class="fm-h">Its rule</span><dl class="fm-rule">${rows.map(r => `<dt>${r[0]}</dt><dd>${r[1]}</dd>`).join('')}</dl>`;
}
function rowsFor(f, n){
  if (f.sensitivity === 'restricted') return `<span class="fm-h">Its rows</span><p class="fm-none">Restricted: its rows are refused at read without authorization.</p>`;
  try {
    const MEAS = G('MEAS'), DIM = G('DIM'), factRows = G('factRows'), fmt = G('fmt'), profile = G('profile'), FB = G('FB');
    const m = MEAS && MEAS[f.id], base = m && (m.ratio ? m.ratio[0] : m.fact ? f.id : null);
    if (base && MEAS[base].fact){
      const fr = factRows(MEAS[base].fact).slice(0, n); if (fr.length){
        const keys = ['member_key', 'payer', 'month', 'plan'].filter(k => k in fr[0]).slice(0, 3), val = base === f.id ? f.name : (FB[base] ? FB[base].name : base);
        return `<span class="fm-h">Its rows${base === f.id ? '' : ' (its numerator)'}</span><table class="fm-rows"><tr>${keys.map(k => `<th>${esc(k.replace('_', ' '))}</th>`).join('')}<th>${esc(val)}</th></tr>${fr.map(r => `<tr>${keys.map(k => `<td>${esc(r[k])}</td>`).join('')}<td>${esc(fmt(base, MEAS[base].f(r)))}</td></tr>`).join('')}</table>`;
      }
    }
    if (DIM && DIM[f.id] && f.role !== 'filter'){
      const v = profile().fields[f.id].values.slice(0, n);
      if (v.length) return `<span class="fm-h">Its most common values</span><table class="fm-rows"><tr><th>value</th><th>rows</th></tr>${v.map(x => `<tr><td>${esc(x.value)}</td><td>${esc(x.count)}</td></tr>`).join('')}</table>`;
    }
  } catch (e) {}
  return `<span class="fm-h">Its rows</span><p class="fm-none">No rows sit behind this field in this draft.</p>`;
}
function place(tip, el){
  const r = el.getBoundingClientRect(), h = tip.offsetHeight;
  tip.style.top = Math.max(8, Math.min(innerHeight - h - 8, r.top - 20)) + 'px';
}
function dress(el){
  const tip = $('#tip'), id = el.dataset.id, FB = G('FB'), f = FB && FB[id]; if (!tip || !f) return;
  last = {el, id};
  const m = mode(); tip.dataset.fmDrill = m; tip.style.setProperty('--fm-drill-lines', String(num('lines', 3)));
  if (m === 'glance'){
    const h = tip.querySelector('h6');
    tip.innerHTML = `${h ? h.outerHTML : ''}<p class="fm-line">${esc(sentence(f.description || f.meaning, 160) || 'No description yet.')}</p>${num('more', 1) ? `<button type="button" class="fm-more" data-fm-more>More</button><span class="fm-key" aria-hidden="true">or ? on the row</span>` : ''}`;
    tip.style.left = (el.getBoundingClientRect().right + 6) + 'px'; place(tip, el);
  } else if (m === 'deep'){
    const want = path('field-open'), n = Math.max(1, num('rows', 3)), acts = tip.querySelector('.acts');
    const html = `<div class="fm-deep">${want.map(k => k === 'rule' ? rule(f) : k === 'rows' ? rowsFor(f, n) : '').join('')}</div>`;
    acts ? acts.insertAdjacentHTML('beforebegin', html) : tip.insertAdjacentHTML('beforeend', html);
    place(tip, el);
  }
}
function wrap(){
  if (orig || typeof window.showTip !== 'function') return !!orig;
  orig = window.showTip;
  window.showTip = function(el){ const r = orig.apply(this, arguments); try { dress(el); } catch (e) { console.error('drill', e); } return r; };
  return true;
}
// More: the whole card, drawn by the page's own tipHTML, and the card can now be entered
function more(){
  const tip = $('#tip'), f = last.id && G('FB') && G('FB')[last.id]; if (!tip || !f || tip.dataset.fmDrill !== 'glance') return false;
  tip.innerHTML = G('tipHTML')(f); tip.dataset.fmDrill = 'card'; if (window.TIP) TIP.over = true;
  if (last.el && last.el.isConnected) place(tip, last.el);
  const b = tip.querySelector('[data-ta]'); if (b) b.focus({preventScroll: true});   // the button that was pressed is gone: keep focus inside the card
  return true;
}
// A card that can be entered can also lie over the thing you were heading for. A right-click on the card's own text (not
// on one of its buttons or links) is meant for what is under it: the card closes and the press goes through.
document.addEventListener('contextmenu', e => {
  const tip = $('#tip'); if (!tip || !e.isTrusted || !tip.contains(e.target) || (e.target.closest && e.target.closest('button, a, input, select, textarea, [data-ta], [data-fm-more]'))) return;
  e.preventDefault(); e.stopPropagation(); tip.classList.remove('on'); if (window.TIP){ TIP.over = false; clearTimeout(TIP.t); }
  const was = tip.style.pointerEvents; tip.style.pointerEvents = 'none'; const under = document.elementFromPoint(e.clientX, e.clientY); tip.style.pointerEvents = was;
  if (under && !tip.contains(under)) under.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, view: window, button: 2, buttons: 2, clientX: e.clientX, clientY: e.clientY, screenX: e.screenX, screenY: e.screenY}));
}, true);
document.addEventListener('click', e => { if (e.target.closest && e.target.closest('#tip [data-fm-more]')){ e.preventDefault(); e.stopPropagation(); more(); } }, true);
// a row reached by keyboard speaks as a hover does, in the forms that open on focus
document.addEventListener('focusin', e => {
  const o = e.target.closest && e.target.closest('#tree .obj[data-id]'); if (hush || !o || mode() === 'card' || typeof window.showTip !== 'function') return;
  clearTimeout(window.TIP && TIP.t); window.showTip(o);
});
document.addEventListener('focusout', e => {
  const o = e.target.closest && e.target.closest('#tree .obj[data-id]'), to = e.relatedTarget; if (!o || mode() === 'card' || typeof window.hideTip !== 'function') return;
  if (to && ($('#tip').contains(to) || (to.closest && to.closest('#tree .obj[data-id]')))) return;   // moving on to another row or into the card
  window.hideTip();
});
document.addEventListener('keydown', e => {
  const tip = $('#tip'); if (!tip || !tip.classList.contains('on')) return;
  if (e.key === 'Escape' && mode() !== 'card'){ const had = tip.contains(document.activeElement); tip.classList.remove('on'); if (window.TIP) TIP.over = false; if (had && last.el && last.el.isConnected){ hush = true; last.el.focus({preventScroll: true}); hush = false; } return; }
  if (e.key === '?' && e.target.closest && e.target.closest('#tree .obj[data-id]') && tip.dataset.fmDrill === 'glance'){ e.preventDefault(); more(); }
});

// ------------------------------------------------------------ a tool's card (adapt/canvas.js)
let tg = null, tgT = 0, tgFor = null;
const anchorOf = el => el && el.closest && el.closest('#adstrip .adcopy[data-adcopy], #admap .admark');
const toolOf = a => a.dataset.adcopy || a.dataset.admark;
function glanceHide(){ clearTimeout(tgT); if (tg) tg.hidden = true; tgFor = null; }
function glanceShow(a){
  const A = window.ADAPT, t = A && A.TOOLS && A.TOOLS[toolOf(a)]; if (!t) return;
  if (!tg){ tg = document.createElement('div'); tg.className = 'fm-tg'; tg.setAttribute('role', 'tooltip'); document.body.appendChild(tg);
    tg.addEventListener('pointerenter', () => clearTimeout(tgT)); tg.addEventListener('pointerleave', () => { tgT = setTimeout(glanceHide, 200); });
    tg.addEventListener('click', e => { if (!e.target.closest('[data-fm-more]')) return; const a2 = tgFor, tool = a2 && toolOf(a2); glanceHide(); if (tool && A.canvas) A.canvas.peek(tool, a2, true); }); }
  tgFor = a; tg.style.setProperty('--fm-drill-lines', String(num('lines', 1)));
  tg.innerHTML = `<b>${esc(t.title)}</b><p>${esc(t.about)}</p>${num('more', 1) ? '<button type="button" class="fm-more" data-fm-more>More</button>' : ''}`; tg.hidden = false;
  const r = a.getBoundingClientRect(), w = tg.offsetWidth, h = tg.offsetHeight;
  tg.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left)) + 'px'; tg.style.top = (r.bottom + 8 + h > innerHeight ? Math.max(8, r.top - h - 8) : r.bottom + 8) + 'px';
}
// capture on window: in a glance, canvas.js never hears the rest, so its card (which locks after a moment) never opens by itself
window.addEventListener('pointerover', e => {
  if (mode() !== 'glance') return; const a = anchorOf(e.target); if (!a) return;
  e.stopImmediatePropagation(); if (tgFor === a) { clearTimeout(tgT); return; }
  clearTimeout(tgT); tgT = setTimeout(() => glanceShow(a), 300);
}, true);
window.addEventListener('pointerout', e => { if (mode() !== 'glance') return; const a = anchorOf(e.target); if (!a || (e.relatedTarget && (a.contains(e.relatedTarget) || (tg && tg.contains(e.relatedTarget))))) return; clearTimeout(tgT); tgT = setTimeout(glanceHide, 200); });
// deep: when the card is drawn at its first level, open the chips the row names, one level at a time
let deepFor = null;
function deepen(){
  const pk = $('#adpeek'); if (!pk || pk.hidden){ deepFor = null; return; }
  const A = window.ADAPT, st = A && A.canvas && A.canvas.peeked && A.canvas.peeked(); if (!st || deepFor === st.tool) return;
  if (mode() !== 'deep') return;
  const want = path('open'); deepFor = st.tool;
  for (let i = 0; i < want.length; i++){ const b = pk.querySelector(`[data-adchip="${want[i]}"][data-adlvl="${i}"]`); if (!b) break; if (b.getAttribute('aria-expanded') !== 'true') b.click(); }
}
function watchPeek(){ const pk = $('#adpeek'); if (!pk || pk.dataset.fmWatch) return; pk.dataset.fmWatch = '1'; new MutationObserver(() => deepen()).observe(pk, {childList: true, attributes: true, attributeFilter: ['hidden']}); }

F.on(f => { if (f === 'drill'){ glanceHide(); deepFor = null; const t = $('#tip'); if (t){ t.classList.remove('on'); delete t.dataset.fmDrill; } } });
const boot = () => { wrap(); watchPeek(); };
boot(); document.addEventListener('DOMContentLoaded', boot); window.addEventListener('load', boot);
F.drill = {mode, more, wrapped: () => !!orig};
})();
