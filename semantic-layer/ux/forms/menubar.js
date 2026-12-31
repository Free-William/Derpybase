// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Menu bar (family "bar"): File, Data and View menus over Build whose items come and go with what is on the canvas.
// Each item is a row (forms/menubar.csv) with a "when" that names a rule (forms/menubar_when.csv): Save, Export and
// Pin show once a view exists, Blend and Relationships once the view reads a second source, and the sizing, arranging
// and device previews once you ask for more view options (from the View menu or by asking in Search and run). An
// item that can do nothing now is not shown at all, rather than greyed. When a menu opens with items it did not have
// the last time, they arrive marked, and the menu's foot says why, in the rule's own words.
// Every item presses the page's own control or calls its own function (DOCK.save, ADAPT.source, the route plan,
// the model map), so a menu is one more way to reach a thing, never a second copy of it.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const R = F.ROWS, body = document.body, $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const ITEMS = R.menubar || [], WHEN = Object.fromEntries((R.menubar_when || []).map(r => [r.when, r.why]));
const MENUS = [...new Set(ITEMS.map(r => r.menu))];
const {esc} = F;   // forms.js's one escaper
const G = n => { try { return eval(n); } catch (e) { return undefined; } };
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const st = () => G('state') || {};
const on = () => F.get('bar') === 'menus';
let asked = false, frame = '', size = 0, arranged = false, openM = '', seen = {}, fresh = {};

// ------------------------------------------------------------ what is true now
function sources(){
  const s = st(), ef = G('entityFor'), E = G('ENT') || {}, out = new Map();
  for (const id of (s.vals || [])) { let es = []; try { es = ef(id); } catch (e) {} for (const e of es) if (!out.has(e)) out.set(e, (E[e] && (E[e].label || E[e].name)) || String(e).replace(/_/g, ' ')); }
  return out;
}
const hasView = () => { const s = st(); return !!((s.vals || []).length || (s.rows || []).length); };
const tab = () => st().tab || 'build', ready = sel => { const b = $(sel); return !!b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; };
const TEST = {always: () => true, build: () => tab() === 'build', sortable: () => tab() === 'build' && ready('#vizbox [data-dsort]'), canundo: () => ready('#undo'), canredo: () => ready('#redo'), view: () => tab() === 'build' && hasView(), sources2: () => sources().size >= 2, notasked: () => !asked, asked: () => asked, framed: () => !!frame};
const why = w => { let t = WHEN[w] || ''; if (w === 'sources2'){ const S = sources(); t = t.replace('{n}', S.size).replace('{names}', [...S.values()].join(' and ')); } return t; };
const shown = m => ITEMS.filter(r => r.menu === m && (TEST[r.when] || (() => false))());

// ------------------------------------------------------------ what each item does
const press = sel => { const b = $(sel); if (b){ b.click(); return true; } return false; };
const DO = {
  newsheet: () => window.DOCK && DOCK.newSheet(),
  source: () => window.ADAPT && ADAPT.source && ADAPT.source.open(),
  save: () => window.DOCK && DOCK.save(),
  csv: () => press('#vizbox [data-vzexp="csv"]'),
  pin: () => press('#pin'),
  clear: () => press('#clear'),
  blend: () => press('#route'),
  relationships: () => { G('switchTab')('map'); },
  joins: () => press('#srctoggle'),
  wires: () => press('#wiretoggle'),
  ask: () => ask(),
  fit: () => { size = 0; paintView(); window.DOCK && DOCK.fit(); },
  bigger: () => { size = Math.min(3, size + 1); paintView(); },
  smaller: () => { size = Math.max(-2, size - 1); paintView(); },
  arrange: () => { arranged = !arranged; paintView(); },
  full: () => press('#vizbox [data-dfull]'),   // DOCK.full is a getter (is it on?), so press the dock's own button
  phone: () => { frame = 'phone'; paintView(); },
  tablet: () => { frame = 'tablet'; paintView(); },
  desktop: () => { frame = ''; paintView(); },
};
function ask(){
  if (asked) return; asked = true; cue('open');
  try { G('toast')('More view options: size, arrange and device previews are in the View menu now'); } catch (e) {}
  paint(); open('View');
}
// sizes, arrangement and device frames are classes on body, so CSS (menubar.css) does the drawing
function paintView(){
  body.dataset.mbframe = frame; body.dataset.mbsize = String(size); body.classList.toggle('mb-arranged', arranged);
  requestAnimationFrame(() => { try { if (st().tab === 'build') G('renderBuild')(); } catch (e) {} });
}

// ------------------------------------------------------------ drawing
function mount(){
  let bar = $('#mbbar'); const host = $('#v-build');
  if (!on() || !host){ if (bar) bar.remove(); body.classList.remove('mb-on'); return null; }
  body.classList.add('mb-on');
  if (!bar){ bar = document.createElement('nav'); bar.id = 'mbbar'; bar.className = 'mbbar'; bar.setAttribute('role', 'menubar'); bar.setAttribute('aria-label', 'Build menus'); host.insertBefore(bar, host.firstChild); }
  return bar;
}
function paint(){
  const bar = mount(); if (!bar) return;
  // what each menu holds the first time it is drawn counts as seen, so only later arrivals are marked new
  for (const m of MENUS) if (!seen[m]) seen[m] = shown(m).map(r => r.item);
  bar.innerHTML = MENUS.map(m => `<div class="mbm${openM === m ? ' open' : ''}" data-mbm="${esc(m)}"><button type="button" role="menuitem" aria-haspopup="true" aria-expanded="${openM === m}" class="mbt" data-mbt="${esc(m)}">${esc(m)}<b class="mbn">${shown(m).filter(r => r.item !== 'sources').length}</b></button>${openM === m ? list(m) : ''}</div>`).join('')
    + `<span class="mbctx">${esc(context())}</span>`;
}
function context(){
  if (!hasView()) return 'Blank canvas';
  const S = sources(); return `${S.size} source${S.size === 1 ? '' : 's'}${frame ? ' · ' + frame + ' preview' : ''}`;
}
function list(m){
  const rows = shown(m), nu = rows.filter(r => (fresh[m] || []).includes(r.item));
  const reasons = [...new Set(nu.map(r => why(r.when)).filter(Boolean))];
  const item = r => {
    if (r.do === 'sources'){ const S = sources(); return `<div class="mbsrc" role="presentation"><span class="mbh">Sources in this view</span>${S.size ? [...S.values()].map(n => `<span class="mbs">▤ ${esc(n)}</span>`).join('') : '<span class="mbs mbnone">None yet: add a measure</span>'}</div>`; }
    const tick = (r.do === 'wires' && $('#wiretoggle.on')) || (r.do === 'joins' && $('#srctoggle.on')) || (r.do === 'arrange' && arranged) || (r.do === frame);
    return `<button type="button" role="menuitem" class="mbi${nu.includes(r) ? ' fresh' : ''}" data-mbi="${esc(r.item)}" title="${esc(r.about)}"><span class="mbx">${tick ? '✓' : ''}</span><span class="mbl">${esc(r.label)}</span>${nu.includes(r) ? '<em class="mbnew">new</em>' : ''}${r.key ? `<kbd>${esc(r.key)}</kbd>` : ''}</button>`;
  };
  return `<div class="mbdrop" role="menu" aria-label="${esc(m)}">${rows.map(item).join('')}${reasons.length ? `<div class="mbwhy"><b>New here.</b> ${reasons.map(esc).join(' ')}</div>` : ''}</div>`;
}
// what is new is worked out once, as a menu opens: items it holds now that it did not hold when last seen
function open(m){ if (m && m !== openM){ const now = shown(m).map(r => r.item), was = seen[m] || now; fresh[m] = now.filter(i => !was.includes(i)); seen[m] = now; } openM = m || ''; paint(); if (m){ cue('open'); const f = $(`#mbbar [data-mbm="${CSS.escape(m)}"] .mbi`); f && f.focus({preventScroll: true}); } }

// ------------------------------------------------------------ input
document.addEventListener('click', ev => {
  if (!on()) return;
  const t = ev.target.closest && ev.target.closest('#mbbar [data-mbt], #mbbar [data-mbi]');
  if (!t){ if (openM && !(ev.target.closest && ev.target.closest('#mbbar'))) open(''); return; }
  if (t.dataset.mbt) return open(openM === t.dataset.mbt ? '' : t.dataset.mbt);
  const r = ITEMS.find(x => x.item === t.dataset.mbi && x.menu === openM); open('');
  if (r && DO[r.do]){ cue('pick'); try { DO[r.do](); } catch (e) { console.error('menu', r.item, e); } }
});
// with one menu open, resting on another title opens that one (as desktop menu bars do)
document.addEventListener('pointermove', ev => { if (!openM) return; const t = ev.target.closest && ev.target.closest('#mbbar [data-mbt]'); if (t && t.dataset.mbt !== openM) open(t.dataset.mbt); });
document.addEventListener('keydown', ev => {
  if (!on()) return;
  if (ev.key === 'F10' && !ev.shiftKey){ ev.preventDefault(); open(openM ? '' : MENUS[0]); return; }
  if (!openM) return;
  const items = $$('#mbbar .mbm.open .mbi'), i = items.indexOf(document.activeElement);
  if (ev.key === 'Escape'){ ev.stopPropagation(); const m = openM; open(''); const b = $(`#mbbar [data-mbt="${CSS.escape(m)}"]`); b && b.focus(); }
  else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp'){ ev.preventDefault(); const n = items.length; if (n) items[(i + (ev.key === 'ArrowDown' ? 1 : -1) + n) % n].focus(); }
  else if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft'){ ev.preventDefault(); const k = MENUS.indexOf(openM), n = MENUS.length; open(MENUS[(k + (ev.key === 'ArrowRight' ? 1 : -1) + n) % n]); }
}, true);

// asking in Search and run: "more view options", "view options", "phone"...
const was = window.commands;
if (typeof was === 'function') window.commands = function(){ const out = was.apply(this, arguments); if (on()) out.unshift({k: 'Ask', t: 'Give me more view options', d: 'sizes, auto-arrange, phone and tablet previews', run: () => ask()}); return out; };
for (const n of ['renderBuild', 'renderAll']){ const w = window[n]; if (typeof w === 'function') window[n] = function(){ const o = w.apply(this, arguments); if (on()) paint(); return o; }; }
// the classic menus and the ribbon use these view actions too, so the view is put back only when the bar goes off
F.on(f => { if (f === 'bar'){ paint(); if (F.get('bar') === 'off'){ frame = ''; size = 0; arranged = false; paintView(); } } });
F.menubar = {test: w => !!(TEST[w] && TEST[w]()), open, ask, shown: m => shown(m).map(r => r.item), sources: () => [...sources().values()], get asked(){ return asked; }, get frame(){ return frame; }, reset(){ asked = false; frame = ''; size = 0; arranged = false; seen = {}; paintView(); paint(); }, do: k => DO[k] && DO[k]()};
if (on()) setTimeout(paint, 0);
})();
