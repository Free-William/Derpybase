// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Classic menus and the ribbon (family "bar", forms classic and ribbon): the familiar corporate menu bar that the
// Enterprise edition opens with (Will, 2026-12-30: "things in the usual places"). Every menu and item is a row
// (forms/classic_menus.csv). Unlike Studio's own menu bar (forms/menubar.js), nothing comes or goes: an item that
// can't act yet stays in its place, greyed, and says why (menubar_when.csv's needs column). The ribbon draws the same
// rows as tabs with grouped buttons; double-clicking a tab folds it to one line, as Office does.
// Every item presses the page's own control or calls the menu bar's own action, so this is one more way to reach a
// thing, never a second copy of it.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const R = F.ROWS, body = document.body, $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const ITEMS = R.classic_menus || [], NEEDS = Object.fromEntries((R.menubar_when || []).map(r => [r.when, r.needs || '']));
const MENUS = [...new Set(ITEMS.map(r => r.menu))];
const {esc} = F;
const G = n => { try { return eval(n); } catch (e) { return undefined; } };
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const form = () => F.get('bar'), on = () => form() === 'classic' || form() === 'ribbon';
const press = sel => { const b = $(sel); if (b){ b.click(); return true; } return false; };
const MB = () => F.menubar || {};
// actions of our own; the rest are the menu bar's (forms/menubar.js), and tab:<id> opens a tab
const OWN = {
  undo: () => press('#undo'), redo: () => press('#redo'), sort: () => press('#vizbox [data-dsort]'), feel: () => press('#feelopen'),
  palette: () => { const o = G('openCmd'); if (typeof o === 'function') o(); else press('#cmdbtn'); },
  about: () => { const e = window.FEEL && FEEL.edition ? FEEL.edition() : null, row = ((window.FEEL_ROWS || {}).editions || []).find(x => x.edition === (e || 'studio'));
    try { G('toast')(row ? `${row.name}: ${row.about}` : 'DERPYBase Studio'); } catch (err) {} },
};
const SHARED = ['newsheet', 'source', 'save', 'csv', 'pin', 'clear', 'blend', 'relationships', 'joins', 'wires', 'fit', 'bigger', 'smaller', 'arrange', 'full', 'phone', 'tablet', 'desktop'];
function act(k){
  if (k.startsWith('tab:')) return G('switchTab')(k.slice(4));
  if (OWN[k]) return OWN[k]();
  if (MB().do) return MB().do(k);
}
const ready = r => r.needs === 'always' || !r.needs || !!(MB().test && MB().test(r.needs));
let openM = '', tab = MENUS.includes('Edit') ? 'Edit' : MENUS[0], folded = false;

// ------------------------------------------------------------ drawing
function mount(){
  let bar = $('#clbar');
  if (!on()){ if (bar) bar.remove(); body.classList.remove('cl-on'); return null; }
  body.classList.add('cl-on');
  if (!bar){ bar = document.createElement('nav'); bar.id = 'clbar'; bar.setAttribute('role', 'menubar'); const h = $('header'); h ? h.after(bar) : body.prepend(bar); }
  bar.className = 'clbar ' + form() + (folded ? ' folded' : '');
  bar.setAttribute('aria-label', form() === 'ribbon' ? 'Ribbon' : 'Menus');
  return bar;
}
const tick = r => (r.do === 'wires' && $('#wiretoggle.on')) || (r.do === 'joins' && $('#srctoggle.on')) || (r.do === 'arrange' && body.classList.contains('mb-arranged')) || ((r.do === 'phone' || r.do === 'tablet') && body.dataset.mbframe === r.do);
function item(r, cls){
  const ok = ready(r), why = ok ? r.about : (NEEDS[r.needs] || 'Not available yet') + '. ' + r.about;
  return `<button type="button" role="menuitem" class="${cls}${ok ? '' : ' off'}" data-cli="${esc(r.item)}" aria-disabled="${!ok}" title="${esc(why)}"><span class="clx">${tick(r) ? '✓' : ''}</span><span class="cll">${esc(r.label)}</span>${r.key && cls === 'cli' ? `<kbd>${esc(r.key)}</kbd>` : ''}</button>`;
}
function paintClassic(bar){
  return MENUS.map(m => {
    const rows = ITEMS.filter(r => r.menu === m), groups = [...new Set(rows.map(r => r.group))];
    const drop = openM === m ? `<div class="cldrop" role="menu" aria-label="${esc(m)}">${groups.map((g, i) => (i ? '<hr>' : '') + rows.filter(r => r.group === g).map(r => item(r, 'cli')).join('')).join('')}</div>` : '';
    return `<div class="clm${openM === m ? ' open' : ''}" data-clm="${esc(m)}"><button type="button" class="clt" data-clt="${esc(m)}" aria-haspopup="true" aria-expanded="${openM === m}">${esc(m)}</button>${drop}</div>`;
  }).join('');
}
function paintRibbon(bar){
  const rows = ITEMS.filter(r => r.menu === tab), groups = [...new Set(rows.map(r => r.group))];
  return `<div class="cltabs" role="tablist">${MENUS.map(m => `<button type="button" role="tab" class="clt${m === tab ? ' on' : ''}" data-clt="${esc(m)}" aria-selected="${m === tab}" tabindex="${m === tab ? 0 : -1}">${esc(m)}</button>`).join('')}</div>`
    + (folded ? '' : `<div class="clpanel" role="tabpanel" aria-label="${esc(tab)}">${groups.map(g => `<div class="clgroup" data-clg="${esc(g)}"><div class="clbtns">${rows.filter(r => r.group === g).map(r => item(r, 'clb')).join('')}</div><span class="clgl">${esc(g)}</span></div>`).join('')}</div>`);
}
// the page redraws often; the bar's buttons are replaced only when what they say has changed, so they hold still under the pointer
function paint(){ const bar = mount(); if (!bar) return; const h = (form() === 'ribbon' ? paintRibbon : paintClassic)(bar); if (bar._h !== h){ bar.innerHTML = h; bar._h = h; } }
function open(m){
  openM = m || ''; paint();
  if (m){ cue('open'); const f = $('#clbar .clm.open .cli'); f && f.focus({preventScroll: true}); }
}

// ------------------------------------------------------------ input
document.addEventListener('click', ev => {
  if (!on()) return;
  const t = ev.target.closest && ev.target.closest('#clbar [data-clt], #clbar [data-cli]');
  if (!t){ if (openM && !(ev.target.closest && ev.target.closest('#clbar'))) open(''); return; }
  if (t.dataset.clt){
    // same tab, unfolded: draw nothing, so a double-click lands on the same tab and folds it
    // a click or a key (Enter, Space: detail 0) opens a folded ribbon; only a double-click's second press leaves it folded
    if (form() === 'ribbon'){ if (t.dataset.clt === tab && !folded) return; tab = t.dataset.clt; if (ev.detail !== 2) folded = false; paint(); cue('open');
      if (!ev.detail){ const b = $(`#clbar [data-clt="${CSS.escape(tab)}"]`); b && b.focus(); } return; }
    return open(openM === t.dataset.clt ? '' : t.dataset.clt);
  }
  if (t.getAttribute('aria-disabled') === 'true'){ cue('error'); try { G('toast')(t.title.split('. ')[0]); } catch (e) {} return; }
  const r = ITEMS.find(x => x.item === t.dataset.cli); if (form() === 'classic') open('');
  if (r){ cue('pick'); try { act(r.do); } catch (e) { console.error('menu', r.item, e); } paint(); }
});
document.addEventListener('dblclick', ev => {
  if (form() !== 'ribbon') return;
  const t = ev.target.closest && ev.target.closest('#clbar [data-clt]'); if (!t) return;
  folded = !folded; tab = t.dataset.clt; paint();
});
document.addEventListener('pointermove', ev => { if (!openM) return; const t = ev.target.closest && ev.target.closest('#clbar [data-clt]'); if (t && t.dataset.clt !== openM) open(t.dataset.clt); });
document.addEventListener('keydown', ev => {
  if (form() === 'ribbon'){
    const t = document.activeElement && document.activeElement.closest && document.activeElement.closest('#clbar [data-clt]');
    if (ev.key === 'F10' && !ev.shiftKey){ ev.preventDefault(); ev.stopPropagation(); const b = $('#clbar [data-clt][aria-selected=true]'); b && b.focus(); return; }
    if (t && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft' || ev.key === 'Home' || ev.key === 'End')){
      ev.preventDefault(); const k = MENUS.indexOf(t.dataset.clt), n = MENUS.length;
      tab = MENUS[ev.key === 'Home' ? 0 : ev.key === 'End' ? n - 1 : (k + (ev.key === 'ArrowRight' ? 1 : -1) + n) % n]; folded = false; paint(); cue('open');
      const b = $(`#clbar [data-clt="${CSS.escape(tab)}"]`); b && b.focus(); return;
    }
    if (t && ev.key === 'ArrowDown'){ ev.preventDefault(); if (folded){ folded = false; paint(); } const b = $('#clbar .clpanel [data-cli]'); b && b.focus(); }
    return;
  }
  if (form() !== 'classic') return;
  if (ev.key === 'F10' && !ev.shiftKey){ ev.preventDefault(); ev.stopPropagation(); open(openM ? '' : MENUS[0]); return; }
  if (!openM) return;
  const items = $$('#clbar .clm.open .cli'), i = items.indexOf(document.activeElement);
  if (ev.key === 'Escape'){ ev.stopPropagation(); const m = openM; open(''); const b = $(`#clbar [data-clt="${CSS.escape(m)}"]`); b && b.focus(); }
  else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp'){ ev.preventDefault(); const n = items.length; if (n) items[(i + (ev.key === 'ArrowDown' ? 1 : -1) + n) % n].focus(); }
  else if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft'){ ev.preventDefault(); const k = MENUS.indexOf(openM), n = MENUS.length; open(MENUS[(k + (ev.key === 'ArrowRight' ? 1 : -1) + n) % n]); }
}, true);
for (const n of ['renderBuild', 'renderAll']){ const w = window[n]; if (typeof w === 'function') window[n] = function(){ const o = w.apply(this, arguments); if (on()) paint(); return o; }; }
F.on(f => { if (f === 'bar'){ openM = ''; paint(); } });
F.classic = {open, paint, actions: () => Object.fromEntries([...Object.keys(OWN), ...SHARED].map(k => [k, true])), get tab(){ return tab; }, get folded(){ return folded; }};
setTimeout(paint, 0);
})();
