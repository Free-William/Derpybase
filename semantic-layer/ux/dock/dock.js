// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Dock: Build shaped like Tableau and Power BI, and right-click menus on every object.
//  - The Data panel (field list) resizes from its right edge (drag, or arrow keys on the grip; double-click resets),
//    tucks into a 40 px rail (the ⇤ button or Ctrl+B) and pops out over the page from that rail, so every object is one
//    click away whatever the page is scrolled to. Esc or a click outside puts a popped panel away; 📌 docks it again.
//  - Fold all / Open all for long lists; folder headings stick (dock.css), so hundreds of objects from several semantic
//    layers stay navigable.
//  - The drop zones run as rows across the top of Build and stay in view while the chart scrolls, but only while they
//    take no more than 45% of the frame, so the chart always keeps most of it.
//  - Right-click (or the menu key / Shift+F10 on a focused object) opens a menu for: fields in the list, pieces on the
//    shelves, chart pieces, dashboard tiles and model-map boxes. Arrow keys move, Enter runs, Esc closes.
// Runs after the picker, and uses the page's globals (state, FB, FIELDS, renderAll, renderTree, addToCanvas, ...).
(function(){
'use strict';
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} },
  // trySet says whether the write held: false when the browser throws (quota, private mode) or, with the read_back rule,
  // when reading the key back doesn't give the same text. Only the workbook save uses it; set stays fire-and-forget.
  trySet: (k, v, readBack) => { try { localStorage.setItem(k, v); return !readBack || localStorage.getItem(k) === v; } catch (e) { return false; } }};
const KW = 'derpy-dock-w', KT = 'derpy-dock-tuck', MINW = 220, MAXW = 560, W0 = 310;
const left = document.querySelector('.pane.left'), body = document.body;
const play = (n, o) => { if (window.FEEL && FEEL.play) try { FEEL.play(n, o || {}); } catch (e) {} };
const D = {w: W0, last: '', hid: new Set(), layer: '', names: {}};
const KH = 'derpy-dock-hidden', KN = 'derpy-dock-names', KL = 'derpy-dock-layer';
try { (JSON.parse(store.get(KH) || '[]') || []).forEach(id => D.hid.add(id)); } catch (e) {}
try { D.names = JSON.parse(store.get(KN) || '{}') || {}; } catch (e) { D.names = {}; }
D.layer = store.get(KL) || '';
const inLayer = id => !D.layer || (typeof layersOf === 'function' && layersOf(id).includes(D.layer));

// ------------------------------------------------------------ width
function setW(w, quiet){
  D.w = Math.round(Math.max(MINW, Math.min(MAXW, w)));
  body.style.setProperty('--dockw', D.w + 'px');
  if (!quiet) store.set(KW, String(D.w));
  if (grip) grip.setAttribute('aria-valuenow', String(D.w));
  if (state.tab === 'build' && !body.classList.contains('dresizing')) requestAnimationFrame(() => { try { renderBuild(); } catch (e) {} });
}
const grip = document.createElement('button');
grip.className = 'dgrip'; grip.type = 'button'; grip.setAttribute('role', 'separator'); grip.setAttribute('aria-orientation', 'vertical');
grip.setAttribute('aria-label', 'Resize the Data panel (arrow keys; double-click resets)'); grip.setAttribute('aria-valuemin', String(MINW)); grip.setAttribute('aria-valuemax', String(MAXW));
grip.title = 'Drag to resize the Data panel · double-click resets';
left.appendChild(grip);
grip.addEventListener('pointerdown', e => {
  if (body.classList.contains('dtuck') && !body.classList.contains('dpop')) return;
  e.preventDefault(); grip.setPointerCapture && grip.setPointerCapture(e.pointerId);
  const x0 = e.clientX, w0 = D.w; body.classList.add('dresizing');
  const mv = ev => setW(w0 + ev.clientX - x0, true);
  const up = () => { grip.removeEventListener('pointermove', mv); grip.removeEventListener('pointerup', up); grip.removeEventListener('pointercancel', up); body.classList.remove('dresizing'); setW(D.w); };
  grip.addEventListener('pointermove', mv); grip.addEventListener('pointerup', up); grip.addEventListener('pointercancel', up);
});
grip.addEventListener('dblclick', () => { setW(W0); toast('Data panel back to its usual width'); });
grip.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft'){ e.preventDefault(); setW(D.w + (e.key === 'ArrowRight' ? 24 : -24)); }
  if (e.key === 'Home'){ e.preventDefault(); setW(MINW); } if (e.key === 'End'){ e.preventDefault(); setW(MAXW); }
});

// ------------------------------------------------------------ tuck, pop out, dock
const rail = document.createElement('div'); rail.className = 'drail';
rail.innerHTML = `<button type="button" data-dopen title="Show the Data panel over the page (Ctrl+B docks it)" aria-label="Show the Data panel"><span aria-hidden="true">▸</span></button>` +
  `<button type="button" class="dlabel" data-dopen aria-label="Data: show every object">Data</button><span class="dcount" id="dcount"></span>` +
  `<button type="button" data-dsearch title="Search the objects" aria-label="Search the objects"><span aria-hidden="true">⌕</span></button>`;
left.prepend(rail);
function tuck(on, quiet){
  body.classList.toggle('dtuck', on); body.classList.remove('dpop');
  store.set(KT, on ? '1' : '0'); paintBar();
  if (!quiet){ toast(on ? 'Data panel tucked away: the rail on the left brings it back (Ctrl+B)' : 'Data panel docked'); play(on ? 'close' : 'open'); }
  requestAnimationFrame(() => { try { state.tab === 'build' ? renderBuild() : null; } catch (e) {} });
}
function pop(on, focusSearch){
  if (!body.classList.contains('dtuck')) return;
  body.classList.toggle('dpop', on);
  if (on){ play('open'); const q = $('#q'); if (focusSearch && q){ q.focus(); q.select(); } else { const t = left.querySelector('.treebody .obj, .treebody .pkrow input'); (t || q).focus(); } }
  else { const b = rail.querySelector('[data-dopen]'); b && b.focus(); }
}
rail.addEventListener('click', e => {
  if (e.target.closest('[data-dopen]')) return pop(true);
  if (e.target.closest('[data-dsearch]')) return pop(true, true);
});
// a click outside a popped panel puts it away; a drag out of it (onto the shelves) leaves it open
document.addEventListener('pointerdown', e => {
  if (!body.classList.contains('dpop')) return;
  if (left.contains(e.target) || e.target.closest('.ctxmenu, #cmdk, .tip, #tip')) return;
  pop(false);
}, true);
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && (e.key === 'b' || e.key === 'B')){ e.preventDefault(); tuck(!body.classList.contains('dtuck')); return; }
  if (e.key === 'Escape' && body.classList.contains('dpop') && !(window.PICKER && PICKER.isOpen) && !$('#cmdk.on') && menu.el.hidden){ e.preventDefault(); pop(false); }
});

// ------------------------------------------------------------ the panel's own bar: how many objects, fold all, tuck
const bar = document.createElement('div'); bar.className = 'dbar'; bar.id = 'dbar';
bar.innerHTML = `<span class="dn" id="dn" aria-live="polite"></span><button type="button" class="dhidn" data-dhid hidden></button><button type="button" class="dcalc" data-dcalc title="New calculation (opens formula studio)" aria-label="New calculation"><span aria-hidden="true">ƒ+</span></button><button type="button" data-dfold="0" title="Fold every folder">Fold all</button><button type="button" data-dfold="1" title="Open every folder">Open all</button>` +
  `<button type="button" class="dpin" id="dtuckbtn" data-dtuck title="Hide the Data panel: tuck it into a rail (Ctrl+B)" aria-label="Hide the Data panel"><span aria-hidden="true">⇤</span></button>`;
const head = left.querySelector('.treehead');
head.insertBefore(bar, head.firstChild);
// View options and the legend button share one row
// the sort order, View options and the legend button share one row, so the objects start higher up
// the row under the search box: one chip per semantic layer (one click browses one layer, as Tableau's data source list),
// then View options (which now also hold the sort order) and the legend
const lchips = document.createElement('div'); lchips.className = 'dlayers'; lchips.id = 'dlayer'; lchips.setAttribute('role', 'group'); lchips.setAttribute('aria-label', 'Which semantic layer to browse');
{ const vo = $('#viewopts'), lb = $('#legendbtn'), so = $('#sort'); if (vo && lb){ const row = document.createElement('div'); row.className = 'dopts'; (so || vo).before(row); row.append(lchips, vo, lb);
  if (so){ const box = vo.querySelector('summary') ? vo : null; const wrap = document.createElement('div'); wrap.className = 'dsortbox'; wrap.innerHTML = '<span class="small">Sort the list</span>'; wrap.append(so); box ? box.querySelector('summary').after(wrap) : row.append(wrap); } } }
// long toolbar labels get a short form for a laptop-width Build (dock.css shows it; the full name stays the button's name)
[['#wiretoggle', 'Wiring'], ['#srctoggle', 'Sources'], ['#snapreplay', '▶ Snap'], ['#snapmode', 'Classic'], ['#pin', '📌 Pin']].forEach(([q, t]) => { const b = $(q); if (b){ b.dataset.short = t; if (!b.title) b.title = b.textContent.trim(); } });
bar.addEventListener('click', e => {
  const f = e.target.closest('[data-dfold]'); if (f) return foldAll(f.dataset.dfold === '1');
  if (e.target.closest('[data-dhid]')){ body.classList.toggle('dshowhid'); return renderTree(); }
  if (e.target.closest('[data-dcalc]')) return blankCalc();
  if (e.target.closest('[data-dtuck]')){ if (body.classList.contains('dpop')) return tuck(false); return tuck(!body.classList.contains('dtuck')); }
});
function foldAll(open){
  const keys = [...document.querySelectorAll('#tree .folder')].map(f => f.dataset.key).filter(Boolean);
  if (!keys.length) return;
  keys.forEach(k => { if (open) delete state.open[k]; else state.open[k] = false; });
  renderTree(); toast(open ? `Opened ${keys.length} folders` : `Folded ${keys.length} folders`);
}
function counts(){
  const all = typeof FIELDS !== 'undefined' ? FIELDS : [], seen = id => !D.hid.has(id) && inLayer(id), inP = all.filter(f => inProject(f.id) && seen(f.id)).length;
  const vis = [...document.querySelectorAll('#tree .obj')].filter(o => !o.classList.contains('dlay') && (!o.classList.contains('dhid') || body.classList.contains('dshowhid')));
  const ids = new Set(vis.map(o => o.dataset.id));
  return {all: all.length, project: inP, shown: vis.length, unique: ids.size, folders: document.querySelectorAll('#tree .folder:not(.dempty)').length, hidden: D.hid.size, layer: D.layer};
}
function paintBar(){
  const c = counts(), q = (state.q || '').trim();
  const t = window.PICKER && PICKER.isOpen ? `${c.all} objects in the layer` : q ? `${c.unique} of ${c.project} match “${q}”` : `${c.project} objects`;
  const dn = $('#dn'); if (dn){ dn.textContent = t; dn.title = `${c.project} objects in ${c.folders} folders`; }
  const dc = $('#dcount'); if (dc) dc.textContent = String(c.project);
  bar.querySelectorAll('[data-dfold]').forEach(b => b.hidden = !!(window.PICKER && PICKER.isOpen));
  const pin = bar.querySelector('[data-dtuck]'), popped = body.classList.contains('dpop');
  if (pin){ pin.innerHTML = popped ? '<span aria-hidden="true">📌</span>' : '<span aria-hidden="true">⇤</span>'; pin.title = popped ? 'Dock the Data panel beside the page' : 'Hide the Data panel: tuck it into a rail (Ctrl+B)'; pin.setAttribute('aria-label', popped ? 'Dock the Data panel' : 'Hide the Data panel'); }
  const hn = bar.querySelector('.dhidn'), nh = [...D.hid].filter(id => FB[id]).length;
  if (hn){ hn.hidden = !nh; hn.textContent = body.classList.contains('dshowhid') ? `Hide ${nh} again` : `${nh} hidden`; hn.title = body.classList.contains('dshowhid') ? 'Put the hidden fields away again' : 'Show the fields you hid (right-click a field to hide it)'; }
}
new MutationObserver(paintBar).observe(body, {attributes: true, attributeFilter: ['class']});
// the hover card would sit on top of an open menu
if (typeof showTip === 'function'){ const baseTip = showTip; showTip = function(){ if (!menu.el.hidden) return; return baseTip.apply(this, arguments); }; }
const baseTree = renderTree;
renderTree = function(){ const r = baseTree.apply(this, arguments); sift(); paintBar(); if (typeof paintLayers === 'function' && lsel) paintLayers(); return r; };
// hidden fields and the layer switcher: mark the rows, then fold away folders left with nothing to show
function sift(){
  const tb = $('#tree'); if (!tb || (window.PICKER && PICKER.isOpen)) return;
  const showH = body.classList.contains('dshowhid');
  tb.querySelectorAll('.obj[data-id]').forEach(o => { const id = o.dataset.id; o.dataset.layer = typeof layersOf === 'function' ? layersOf(id).join('+') : ''; o.classList.toggle('dhid', D.hid.has(id)); o.classList.toggle('dlay', !inLayer(id)); if (D.hid.has(id)) o.title = 'Hidden: right-click > Unhide'; });
  [...tb.querySelectorAll('.folder')].reverse().forEach(fd => { const any = [...fd.querySelectorAll('.obj[data-id]')].some(o => !o.classList.contains('dlay') && (showH || !o.classList.contains('dhid'))); fd.classList.toggle('dempty', !any); });
}

// ------------------------------------------------------------ drop zones on top: sticky while they leave the chart room
function stick(){
  const sh = document.querySelector('#buildpane>.shelves'), pane = document.querySelector('.pane.center');
  if (!sh || !pane) return;
  const ok = state.tab === 'build' && body.classList.contains('snap') && sh.offsetHeight > 0 && sh.offsetHeight <= pane.clientHeight * .45;
  sh.classList.toggle('dstick', ok);
  // anything scrolled into view (focus, a search hit, a drag) lands below the stuck zones, not under them
  pane.style.scrollPaddingTop = ok ? (sh.offsetHeight + 8) + 'px' : '';
}
// the chart fills the rest of the window, as in Tableau and Power BI: its box ends at the window's bottom edge, and the
// chart is drawn at the height that fits (two tries at most: draw, measure, redraw scaled)
const FIT = {scale: 1, busy: false};
function fitBox(){
  const vb = $('#vizbox'), pane = document.querySelector('.pane.center');
  if (!vb || !pane || state.tab !== 'build' || !vb.classList.contains('on') || body.classList.contains('dfull') && false){ vb && vb.classList.remove('dfit'); if (vb) vb.style.height = ''; return null; }
  const pr = pane.getBoundingClientRect(), top = vb.getBoundingClientRect().top - pr.top + pane.scrollTop;
  const st = document.getElementById('dsheets'), sh = st && st.offsetParent ? st.offsetHeight + 4 : 0;
  const avail = Math.max(280, Math.floor(pane.clientHeight - top - 12 - sh));
  vb.classList.add('dfit'); vb.style.height = avail + 'px';
  return avail;
}
function fit(){
  if (FIT.busy) return; const avail = fitBox(); if (!avail) return;
  const vb = $('#vizbox'), need = vb.scrollHeight;
  let next = FIT.scale;
  if (need > avail + 2) next = FIT.scale * Math.max(.35, (avail - 8) / need);
  else if (need < avail - 60 && FIT.scale < 1.6) next = Math.min(1.6, FIT.scale * (avail - 8) / need);
  if (Math.abs(next - FIT.scale) < .03) return;
  FIT.scale = next; FIT.busy = true;
  try { renderViz.apply(null, FIT.args); } catch (e) {} finally { FIT.busy = false; }
  if ($('#vizbox').scrollHeight > avail + 2){ FIT.scale *= Math.max(.35, (avail - 8) / $('#vizbox').scrollHeight); FIT.busy = true; try { renderViz.apply(null, FIT.args); } catch (e) {} finally { FIT.busy = false; } }
}
const baseViz = renderViz;
// when the view can't draw the chosen chart it falls back to a table: that is part of the change that caused it, so the
// current undo step takes the fallback in (otherwise one double-click would need two undos)
renderViz = function(){ FIT.args = [...arguments]; const v0 = state.viz; const r = baseViz.apply(this, arguments);
  if (state.viz !== v0 && typeof HIST !== 'undefined' && !HIST.restoring && HIST.i === HIST.stack.length - 1 && HIST.i >= 0){ try { HIST.stack[HIST.i] = JSON.stringify(Object.fromEntries(snapKeys.map(k => [k, state[k]]))); } catch (e) {} } try { paintFull(); paintVbar(); paintSlicers(); paintAgg(); } catch (e) {} return r; };
// a piece whose aggregation isn't its sum says so on the piece
function paintAgg(){ document.querySelectorAll('#buildpane .shelves .chip[data-id]').forEach(c => { const a = (state.agg || {})[c.dataset.id]; let t = c.querySelector('.dagg'); if (!a){ if (t) t.outerHTML = ''; return; } if (!t){ t = document.createElement('span'); t.className = 'dagg'; const x = c.querySelector('.x'); x ? x.before(t) : c.append(t); } t.textContent = ({avg: 'AVG', min: 'MIN', max: 'MAX'})[a]; t.title = AGGS.find(g => g[0] === a)[1] + ' instead of the sum'; }); }
const chartH = h => Math.max(150, Math.round(h * FIT.scale));
const baseBuild = typeof renderBuild === 'function' ? renderBuild : null;
if (baseBuild) renderBuild = function(){ const r = baseBuild.apply(this, arguments); try { paintVfil(); paintAgg(); if (WB.sheets.length) paintSheets(); } catch (e) {} if (!FIT.busy){ stick(); fit(); } return r; };
if (window.DViz && DViz.wire){ const bw = DViz.wire; DViz.wire = function(el, res){ if (el){ el.__res = res; if (el.classList && el.classList.contains('vchart')) try { tipLines(res); } catch (e) {} } return bw.apply(this, arguments); }; }

// the padding belongs to Build only: another tab scrolled with it would land things lower than they should be
if (typeof switchTab === 'function'){ const baseTab = switchTab; switchTab = function(){ const r = baseTab.apply(this, arguments); stick(); return r; }; }
let rz = 0; addEventListener('resize', () => { stick(); cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { if (state.tab === 'build') renderBuild(); }); });

// ------------------------------------------------------------ right-click menus
const menu = {el: document.createElement('div'), target: null, items: []};
menu.el.className = 'ctxmenu'; menu.el.id = 'ctxmenu'; menu.el.setAttribute('role', 'menu'); menu.el.hidden = true;
document.body.appendChild(menu.el);
const shelfOf = id => ['vals', 'rows', 'filters'].find(s => (state[s] || []).includes(id));
const SHELF = {vals: 'Show', rows: 'by', filters: 'only'};
const nameOf = id => { const f = FB[id]; return f ? (f.caption || f.name) : id; };
const targetShelf = f => f.role === 'measure' ? 'vals' : f.role === 'filter' ? 'filters' : 'rows';
function copy(t){ const done = () => toast(`Copied “${t}”`); try { navigator.clipboard.writeText(t).then(done, () => toast(t)); } catch (e) { toast(t); } }
function removeFrom(id){ const s = shelfOf(id); if (!s) return; state[s] = state[s].filter(x => x !== id); renderAll(); toast(`${nameOf(id)} taken off ${SHELF[s]}`); }
function move(id, d){ const s = shelfOf(id); if (!s) return; const a = state[s], i = a.indexOf(id), j = i + d; if (j < 0 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; renderAll(); toast(`${nameOf(id)} moved ${d < 0 ? 'earlier' : 'later'} on ${SHELF[s]}`); }
function page(id){ state.sel = id; renderWiki(); if (!state.drawer) openDrawer(true); }
function onMap(id){
  const f = FB[id]; switchTab('map'); if (state.map !== 'graph'){ const b = document.querySelector('#mapmode button[data-m="graph"]'); b && b.click(); }
  const g = f && document.querySelector(`#gsvg .gnode[data-ent="${f.entity}"]`); if (g){ g.dispatchEvent(new MouseEvent('mouseenter')); g.scrollIntoView({block: 'nearest', inline: 'center'}); }
}
function fieldItems(id, ctx){
  const f = FB[id]; if (!f) return null; const piece = ctx === 'piece';
  const on = shelfOf(id), to = targetShelf(f), it = [];
  if (on) it.push({ic: '×', t: `Take off ${SHELF[on]}`, run: () => removeFrom(id)});
  else it.push({ic: '+', t: `Add to ${SHELF[to]}`, kb: 'Enter', run: () => { addToCanvas(id); if (state.tab !== 'build') switchTab('build'); toast(`${nameOf(id)} added to ${SHELF[to]}`); play('snap'); }});
  if (on && (state[on] || []).length > 1){ it.push({ic: '↑', t: 'Move earlier', off: state[on].indexOf(id) === 0, run: () => move(id, -1)}); it.push({ic: '↓', t: 'Move later', off: state[on].indexOf(id) === state[on].length - 1, run: () => move(id, 1)}); }
  if (on && piece) it.push(...pieceItems(id, on, f));
  it.push('-');
  it.push({ic: '▤', t: 'Open its field page', run: () => page(id)});
  if (!piece){ it.push({ic: '✎', t: 'Rename…', kb: 'F2', run: () => rename(id)});
    it.push(D.hid.has(id) ? {ic: '◉', t: 'Unhide', run: () => hide(id, false)} : {ic: '◌', t: 'Hide', off: !!on, why: on ? 'It is on the shelves: take it off first' : 'Takes it out of the list; the bar at the top shows how many are hidden', run: () => hide(id, true)}); }
  it.push({ic: 'ƒ', t: 'New calculation from it…', run: () => newCalc(id)});
  if (DIM[id]) it.push({ic: '⊕', t: 'Group values…', sub: () => groupMenu(id)});
  if (!piece) it.push({ic: '🗀', t: 'Move to a folder…', sub: () => folderMenu(id)});
  if (MEAS[id]) it.push({ic: '#', t: 'Number format', sub: () => fmtMenu(id)});
  it.push({ic: '⌗', t: 'Show it on the model map', run: () => onMap(id)});
  if (f.formula) it.push({ic: 'ƒ', t: 'Open its formula in formula studio', run: () => { $('#fname').value = f.name + ' (copy)'; $('#fmean').value = f.meaning; $('#expr').value = f.formula; switchTab('studio'); }});
  it.push({ic: '⧉', t: 'Copy its name', run: () => copy(f.caption || f.name)});
  if (window.PICKER){
    it.push('-');
    const inS = PICKER.inSet(id);
    it.push(inS ? {ic: '−', t: 'Take out of this project', off: !!on, why: on ? 'It is on the shelves: take it off first' : '', run: () => PICKER.toggle(id, false)} : {ic: '+', t: 'Keep it in this project', run: () => PICKER.toggle(id, true)});
  }
  return {head: `<b>${esc(f.caption || f.name)}</b> · ${esc(f.role)}`, items: it};
}
const MENUS = [
  // a piece on the shelves
  {sel: '#buildpane .shelves .chip[data-id]', of: el => fieldItems(el.dataset.id, 'piece')},
  // a field in the Data panel (also while the picker is open)
  {sel: '#tree .obj[data-id], #tree .pkrow[data-id]', of: el => fieldItems(el.dataset.id, 'tree')},
  // a chart piece on the as shelf, or a chart chip under the shelves
  {sel: '#sh-viz .vpiece, #vizbar [data-v]', of: el => ({head: `<b>${esc(el.textContent.trim().replace(/\s+/g, ' ').replace(/\s*(T|PBI)(\s|$)/g, ' ').trim())}</b> · chart`, items: [
    {ic: '▦', t: el.classList.contains('on') ? 'This chart is in use' : 'Draw the view as this chart', off: el.classList.contains('on') || el.disabled, run: () => el.click()},
    {ic: '?', t: 'Why it fits or not', run: () => toast(el.title || el.getAttribute('aria-label') || 'Every chart says on hover what it needs')}]})},
  // a value filter on the only shelf
  {sel: '#sh-filters .chip.dvf', of: el => { const v = (state.vfil || [])[+el.dataset.vf]; if (!v) return null; return {head: `<b>${esc(nameOf(v.d))}</b> · ${v.keep ? 'keep only' : 'exclude'}`, items: [
    {ic: '⇄', t: v.keep ? 'Turn it into Exclude' : 'Turn it into Keep only', run: () => { v.keep = !v.keep; renderAll(); }},
    {ic: '☰', t: 'Choose values…', sub: () => valuesMenu(v.d)},
    '-', {ic: '×', t: 'Remove this filter', run: () => { state.vfil.splice(+el.dataset.vf, 1); renderAll(); toast('Filter removed'); }}]}; }},
  // the chart, or one mark in it
  {sel: '#vizbox', of: (el, t) => chartItems(t)},
  // a sheet tab
  {sel: '#dsheets [data-dsheet]', of: el => { const i = +el.dataset.dsheet, sh = WB.sheets[i]; if (!sh) return null; return {head: `<b>${esc(sh.name)}</b> · sheet`, items: [
    {ic: '⧉', t: 'Duplicate', run: () => newSheet(i)},
    {ic: '✎', t: 'Rename…', sub: () => inputMenu(`<b>${esc(sh.name)}</b> · rename`, 'Sheet name', sh.name, v => renameSheet(i, v))},
    {ic: '📌', t: 'Pin to the dashboard', run: () => { if (i !== WB.cur) useSheet(i); $('#pin') && $('#pin').click(); }},
    '-', {ic: '×', t: 'Delete the sheet', off: WB.sheets.length < 2, why: 'A workbook keeps at least one sheet', run: () => delSheet(i)}]}; }},
  // a dashboard tile
  {sel: '#tiles .tile[data-ti]', of: el => { const i = el.dataset.ti, b = s => el.querySelector(s), title = (b('h5') || {}).textContent || 'Tile';
    return {head: `<b>${esc(title)}</b> · tile`, items: [
      ...(b(`[data-treplay="${i}"]`) ? [{ic: '▶', t: 'Replay how it was built', run: () => b(`[data-treplay="${i}"]`).click()}] : []),
      {ic: '✎', t: 'Edit on the Build tab', run: () => b(`[data-tedit="${i}"]`).click()},
      {ic: '⛁', t: 'Routing receipt', run: () => b(`[data-rt="${i}"]`).click()},
      '-',
      {ic: '×', t: 'Remove from the dashboard', run: () => b(`[data-tdel="${i}"]`).click()}]}; }},
  // a model-map box
  {sel: '#gsvg .gnode[data-ent]', of: el => { const e = el.dataset.ent, E = (typeof ENT !== 'undefined' && ENT[e]) || {}, fs = FIELDS.filter(f => f.entity === e);
    return {head: `<b>${esc(E.name || e)}</b> · ${esc(E.layer || 'table')}`, items: [
      {ic: '◎', t: 'Light up its neighbours', run: () => el.dispatchEvent(new MouseEvent('mouseenter'))},
      {ic: '▤', t: fs.length ? `Open a field page (${fs.length} field${fs.length > 1 ? 's' : ''} live here)` : 'No field lives here', off: !fs.length, run: () => page(fs[0].id)},
      ...(fs.length ? [{ic: '+', t: `Add ${esc(fs[0].caption || fs[0].name)} to Build`, run: () => { addToCanvas(fs[0].id); switchTab('build'); }}] : []),
      {ic: '◐', t: $('#onlyused').checked ? 'Stop highlighting what my canvas uses' : 'Highlight what my canvas uses', run: () => { const c = $('#onlyused'); c.checked = !c.checked; c.onchange && c.onchange(); }}]}; }},
];
function openMenu(target, x, y){
  const m = MENUS.find(m => target.closest(m.sel)); if (!m) return false;
  const el = target.closest(m.sel), spec = m.of(el, target); if (!spec) return false;
  if (typeof TIP !== 'undefined'){ clearTimeout(TIP.t); TIP.over = false; } { const tp = $('#tip'); tp && tp.classList.remove('on'); }
  menu.target = el; menu.x = x; menu.y = y; menu.stack = [];
  return paintMenu(spec, x, y);
}
// a submenu replaces the menu's items where it stands ("← Back" returns), one level, as Tableau's own submenus do
function paintMenu(spec, x, y){
  const el = menu.target; menu.spec = spec;
  menu.items = spec.items.filter(i => i !== '-');
  menu.el.setAttribute('aria-label', el.textContent.trim().slice(0, 60) + ' menu');
  menu.el.innerHTML = `<div class="ch" aria-hidden="true">${spec.head}</div>` + (spec.input ? `<label class="dminl">${esc(spec.input.label)}<input class="dmin" type="text" value="${esc(spec.input.value || '')}"></label>` : '') + spec.items.map(i => i === '-' ? '<div class="sep" role="separator"></div>' :
    `<button type="button" role="${i.tick != null ? 'menuitemcheckbox' : 'menuitem'}" tabindex="-1" data-mi="${menu.items.indexOf(i)}"${i.tick != null ? ` aria-checked="${!!i.tick}"` : ''}${i.off ? ' aria-disabled="true"' : ''}${i.why ? ` title="${esc(i.why)}"` : ''}><span class="ic" aria-hidden="true" data-ic="${esc(i.tick != null ? (i.tick ? '☑' : '☐') : (i.ic || ''))}"></span>${esc(i.t)}${i.kb ? `<span class="kb">${i.kb}</span>` : i.sub ? '<span class="kb">▸</span>' : ''}</button>`).join('');
  menu.el.hidden = false;
  const r = menu.el.getBoundingClientRect(), vw = innerWidth, vh = innerHeight;
  menu.el.style.left = Math.max(4, Math.min(x, vw - r.width - 4)) + 'px';
  menu.el.style.top = Math.max(4, Math.min(y, vh - r.height - 4)) + 'px';
  const first = menu.el.querySelector('.dmin') || menu.el.querySelector('[role^=menuitem]:not([aria-disabled="true"])'); first && first.focus(); if (first && first.select) first.select();
  const mi = menu.el.querySelector('.dmin'); if (mi) mi.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter'){ e.preventDefault(); const it = menu.items.find(i => i.t && !i.off && !i.sub && i.tick == null && i.ic !== '←'); const v = mi.value; closeMenu(true); it ? it.run() : spec.input.ok(v); } if (e.key === 'Escape'){ e.preventDefault(); closeMenu(true); } if (e.key === 'ArrowDown'){ e.preventDefault(); const f = menu.el.querySelector('[role^=menuitem]'); f && f.focus(); } });
  D.last = spec.head.replace(/<[^>]+>/g, ''); play('open');
  return true;
}
function closeMenu(back){ if (menu.el.hidden) return; menu.el.hidden = true; const t = menu.target; menu.target = null; if (back && t && document.contains(t) && t.focus) t.focus(); }
document.addEventListener('contextmenu', e => {
  if (e.target.closest('input, textarea, select, .ctxmenu')) return;
  const kb = e.button !== 2;   // the menu key or Shift+F10 (a mouse's right button is button 2)
  let x = e.clientX, y = e.clientY;
  if (kb){ const r = e.target.getBoundingClientRect(); x = r.left + Math.min(24, r.width / 2); y = r.bottom + 2; }
  if (openMenu(e.target, x, y)) e.preventDefault();
});
menu.el.addEventListener('click', e => {
  const b = e.target.closest('[data-mi]'); if (!b) return;
  const it = menu.items[+b.dataset.mi]; if (!it || it.off){ if (it && it.why) toast(it.why); return; }
  if (it.tick != null){ it.tick = !it.tick; it.toggle && it.toggle(it.tick); b.setAttribute('aria-checked', String(it.tick)); b.querySelector('.ic').dataset.ic = it.tick ? '☑' : '☐'; return; }
  if (it.sub){ const sp = it.sub(); menu.stack.push(menu.spec); sp.items = [{ic: '←', t: 'Back', run: () => paintMenu(menu.stack.pop(), menu.x, menu.y), keep: true}, '-', ...sp.items]; return paintMenu(sp, menu.x, menu.y); }
  if (it.keep) return it.run();
  closeMenu(false); it.run();
});
menu.el.addEventListener('keydown', e => {
  const L = [...menu.el.querySelectorAll('[role^=menuitem]')], i = L.indexOf(document.activeElement);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); const n = L.length; L[(i + (e.key === 'ArrowDown' ? 1 : -1) + n) % n].focus(); }
  else if (e.key === 'Home'){ e.preventDefault(); L[0].focus(); } else if (e.key === 'End'){ e.preventDefault(); L[L.length - 1].focus(); }
  else if ((e.key === 'ArrowLeft' || e.key === 'Backspace') && menu.stack.length){ e.preventDefault(); paintMenu(menu.stack.pop(), menu.x, menu.y); }
  else if (e.key === 'ArrowRight' && menu.items[+document.activeElement.dataset.mi] && menu.items[+document.activeElement.dataset.mi].sub){ e.preventDefault(); document.activeElement.click(); }
  else if (e.key === 'Escape' || e.key === 'Tab'){ e.preventDefault(); e.stopPropagation(); closeMenu(true); }
  else if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); document.activeElement.click(); }
});
document.addEventListener('pointerdown', e => { if (!menu.el.hidden && !menu.el.contains(e.target)) closeMenu(false); }, true);
addEventListener('resize', () => closeMenu(false));
document.addEventListener('scroll', () => closeMenu(false), true);

// ------------------------------------------------------------ what Tableau and Power BI put on a right-click, and more
const sortable = () => { try { return SORT_VIEWS(window.__lastQ || runQuery(), state.viz); } catch (e) { return false; } };
const setVz = o => { state.vz = Object.assign({}, state.vz, o); renderBuild(); };
function sortItems(){
  const cur = (state.vz || {}).sort || '', ok = sortable(), why = ok ? '' : 'This chart keeps its natural order (time runs left to right; only bars and treemaps sort)';
  return [['desc', 'Sort largest first', '↓'], ['asc', 'Sort smallest first', '↑'], ['', 'Natural order', '↕']].map(([v, t, ic]) => ({ic, t: t + (cur === v && ok ? ' ✓' : ''), off: !ok || cur === v, why, run: () => { setVz({sort: v}); toast(t); }}));
}
// a piece on a drop zone: filter, sort, quick calculation, format, remove (remove and move come first, above)
function pieceItems(id, on, f){
  const it = [];
  if (DIM[id]){ it.push({ic: '☰', t: 'Filter: choose values…', sub: () => valuesMenu(id)});
    const sl = (state.vslicers || []).includes(id); it.push({ic: '⧉', t: sl ? 'Take the filter control off the view' : 'Show a filter control on the view', run: () => slicer(id, !sl)}); }
  if (MEAS[id] && on === 'vals'){ const am = aggMenu(id); am.items.forEach(x => it.push(Object.assign({}, x, {t: x.off && x.ic === '⊘' ? x.t : 'Aggregation: ' + x.t}))); }
  if (on !== 'filters') it.push({ic: '⇅', t: 'Sort', sub: () => ({head: `<b>${esc(nameOf(id))}</b> · sort`, items: sortItems()})});
  if (MEAS[id] && on === 'vals'){ const tool = typeof toolOf === 'function' ? toolOf(state.vz) : null, ok = typeof CALC_VIEWS === 'function' ? CALC_VIEWS(state.viz) : true;
    it.push({ic: '∑', t: 'Quick calculation', off: !ok, why: ok ? '' : 'This chart takes no quick calculation', sub: () => calcMenu(id, tool)}); }
  return it;
}
function calcMenu(id, tool){
  const L = [['', 'None'], ['pct_total', '% of total'], ['running', 'Running total'], ['pop', 'Change vs previous'], ['pop_pct', '% change vs previous'], ['sply', 'Change vs same period last year'], ['ytd', 'Year to date'], ['rolling3', 'Rolling 3 months'], ['rolling12', 'Rolling 12 months'], ['rank', 'Rank']]
    .filter(([v]) => !v || !window.DViz || !tool || DViz.allowed('calc', v, tool));
  const cur = (state.vz || {}).calc || '';
  return {head: `<b>${esc(nameOf(id))}</b> · quick calculation`, items: L.map(([v, t]) => ({ic: cur === v ? '✓' : '', t, off: cur === v, run: () => { setVz({calc: v}); toast(v ? `Quick calculation: ${t}` : 'Quick calculation off'); }}))};
}
// the default number format of a measure (Tableau: Default Properties > Number Format), saved in this browser
const FMTS = {usd: ['usd', '$1,234 (whole dollars)'], usd2: ['usd2', '$1,234.56 (with cents)'], int: ['int', '1,234 (whole number)'], dec1: ['dec1', '1,234.5 (one decimal)']};
const KF = 'derpy-dock-fmt';
function fmtMenu(id){
  const m = MEAS[id], money = /^usd/.test(m.fmt0 || m.fmt), opts = money ? ['usd', 'usd2'] : ['int', 'dec1'];
  return {head: `<b>${esc(nameOf(id))}</b> · number format`, items: opts.map(k => ({ic: m.fmt === k ? '✓' : '', t: FMTS[k][1], off: m.fmt === k, run: () => setFmt(id, k)}))};
}
function setFmt(id, k, quiet){
  const m = MEAS[id]; if (!m) return; if (!m.fmt0) m.fmt0 = m.fmt; m.fmt = k;
  let o = {}; try { o = JSON.parse(store.get(KF) || '{}') || {}; } catch (e) {} if (k === m.fmt0) delete o[id]; else o[id] = k; store.set(KF, JSON.stringify(o));
  if (!quiet){ renderAll(); toast(`${nameOf(id)}: ${FMTS[k][1]}`); }
}
// values of a dimension, from the store's own rows (the first fact that carries it), for Filter and Keep only
function valuesOf(d){
  const D = DIM[d]; if (!D) return [];
  const fact = Object.keys(D).find(k => Array.isArray(D[k]) && typeof D[k][1] === 'function'); if (!fact) return [];
  const s = new Set(); for (const r of factRows(fact)){ const v = D[fact][1](r); if (v != null && v !== '') s.add(String(v)); if (s.size > 400) break; }
  return [...s].sort((a, b) => a.localeCompare(b, undefined, {numeric: true}));
}
function valuesMenu(d){
  const V = valuesOf(d), cur = (state.vfil || []).find(v => v.d === d), pick = new Set(cur ? cur.vals : []);
  const vals = V.slice(0, 60), more = V.length - vals.length;
  const apply = keep => { state.vfil = (state.vfil || []).filter(v => v.d !== d); if (pick.size) state.vfil.push({d, vals: V.filter(v => pick.has(v)), keep}); renderAll();
    toast(pick.size ? `${keep ? 'Keeping only' : 'Excluding'} ${pick.size} value${pick.size > 1 ? 's' : ''} of ${nameOf(d)}` : `No filter on ${nameOf(d)}`); };
  return {head: `<b>${esc(nameOf(d))}</b> · ${V.length} values${more > 0 ? ` (first ${vals.length})` : ''}`, items: [
    ...vals.map(v => ({t: v, tick: pick.has(v), toggle: on => on ? pick.add(v) : pick.delete(v)})), '-',
    {ic: '✓', t: 'Keep only the ticked values', run: () => apply(true)},
    {ic: '⊘', t: 'Exclude the ticked values', run: () => apply(false)},
    ...(cur ? [{ic: '×', t: 'Remove the filter', run: () => { pick.clear(); apply(true); }}] : [])]};
}
// the chart: on a mark, keep only / exclude / the rows behind it; anywhere, sort, drill, table, pin, download, full screen
function markOf(t){
  const m = t && t.closest && t.closest('#vizbox [data-dv]'), host = m && m.closest('.vchart'); if (!m || !host || !host.__res) return null;
  const mk = (host.__res.marks || [])[+m.dataset.dv]; if (!mk || mk.k == null) return null;
  let kv = null; try { const k = String(mk.k).includes('§') ? String(mk.k).split('§')[1] : mk.k; kv = JSON.parse(k); } catch (e) { kv = null; }
  const dims = (window.__lastQ && window.__lastQ.dims) || state.rows.filter(d => DIM[d]);
  const pairs = Array.isArray(kv) ? dims.map((d, i) => [d, kv[i]]).filter(([d, v]) => v != null && DIM[d]) : [];
  return {mk, pairs, label: pairs.map(([, v]) => v).join(' · ') || (mk.lines && mk.lines[0]) || 'this mark'};
}
function keepOnly(pairs, keep){
  state.vfil = (state.vfil || []).filter(v => !pairs.some(([d]) => d === v.d));
  pairs.forEach(([d, v]) => state.vfil.push({d, vals: [String(v)], keep}));
  renderAll(); toast(`${keep ? 'Keeping only' : 'Excluding'} ${pairs.map(([d, v]) => `${nameOf(d)} = ${v}`).join(' and ')}`); play('snap');
}
function chartItems(t){
  const it = [], mk = markOf(t), Q = window.__lastQ || {};
  if (mk && mk.pairs.length){
    it.push({ic: '✓', t: `Keep only ${mk.label}`, run: () => keepOnly(mk.pairs, true)});
    mk.pairs.forEach(p => it.push({ic: '⊘', t: `Exclude ${nameOf(p[0])} = ${p[1]}`, run: () => keepOnly([p], false)}));
    it.push({ic: '▤', t: 'View the rows behind it', run: () => vizDrill(mk.mk.k, mk.mk.m)});
    it.push('-');
  } else if (mk){ it.push({ic: '▤', t: 'View the rows behind it', run: () => vizDrill(mk.mk.k, mk.mk.m)}, '-'); }
  // drill down / up the declared hierarchies (rolls_up_to rows)
  state.rows.forEach(d => {
    const kids = (typeof childrenOf === 'function' ? childrenOf(d) : []).filter(c => !state.rows.includes(c) && FB[c]);
    if (kids.length) it.push({ic: '⤓', t: `Drill down to ${nameOf(kids[0])}`, run: () => { state.rows.splice(state.rows.indexOf(d) + 1, 0, kids[0]); renderAll(); toast(`Drilled down: ${nameOf(d)} › ${nameOf(kids[0])}`); }});
    const up = typeof parentOf === 'function' ? parentOf(d) : null;
    if (up && FB[up] && !state.rows.includes(up)) it.push({ic: '⤒', t: `Drill up to ${nameOf(up)}`, run: () => { state.rows[state.rows.indexOf(d)] = up; renderAll(); toast(`Drilled up to ${nameOf(up)}`); }});
  });
  const fm = mk && MEAS[mk.mk.m] ? mk.mk.m : null;
  if (fm){ const money = /^usd/.test(MEAS[fm].fmt0 || MEAS[fm].fmt); (money ? ['usd', 'usd2'] : ['int', 'dec1']).forEach(k => it.push({ic: MEAS[fm].fmt === k ? '✓' : '#', t: `Format ${nameOf(fm)} as ${FMTS[k][1]}`, off: MEAS[fm].fmt === k, run: () => setFmt(fm, k)})); }
  it.push({ic: '⇅', t: 'Sort', sub: () => ({head: '<b>Sort</b> · the chart', items: sortItems()})});
  it.push({ic: '💬', t: 'Edit the tooltip…', run: () => { const b = $('#vizbox [data-dtipbtn]'); b && tipPanel(b); }});
  if ((state.vfil || []).length) it.push({ic: '×', t: `Clear ${state.vfil.length} keep / exclude filter${state.vfil.length > 1 ? 's' : ''}`, run: () => { state.vfil = []; renderAll(); toast('Keep / exclude filters cleared'); }});
  it.push('-');
  const tb = $('#vizbox [data-vztable]'); if (tb) it.push({ic: '▦', t: state.vzTable ? 'Back to the chart' : 'Show it as a table', run: () => tb.click()});
  const sw = state.rows.length === 2; if (sw) it.push({ic: '⇄', t: 'Swap the two dimensions', run: () => { state.rows.reverse(); renderAll(); toast('Swapped'); }});
  if ($('#pin')) it.push({ic: '📌', t: 'Pin to the dashboard', run: () => $('#pin').click()});
  const ex = $('#vizbox details.vexp'); if (ex) it.push({ic: '⤓', t: 'Download…', run: () => { ex.open = true; const s0 = ex.querySelector('summary'); s0 && s0.focus(); }});
  it.push({ic: '⤢', t: body.classList.contains('dfull') ? 'Leave full screen' : 'Full screen', kb: body.classList.contains('dfull') ? 'Esc' : '', run: () => full(!body.classList.contains('dfull'))});
  const head = mk ? `<b>${esc(mk.label)}</b> · mark` : `<b>${esc(typeof chartTitle === 'function' ? chartTitle() : 'Chart')}</b>`;
  return {head, items: it};
}
// full screen: the chart alone; Esc or the button brings everything back
function full(on){
  body.classList.toggle('dfull', on); FIT.scale = 1;
  requestAnimationFrame(() => { try { renderBuild(); } catch (e) {} const b = $('#vizbox [data-dfull]'); b && b.focus(); });
  toast(on ? 'Full screen: Esc brings everything back' : 'Back to Build');
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && body.classList.contains('dfull') && menu.el.hidden && !$('#cmdk.on')){ e.preventDefault(); full(false); } });
// rename a field where it sits (F2 or the menu); the new name is saved in this browser; an empty name restores it
function rename(id, row){
  // the row that was pressed is renamed, and focus comes back to that same row (a field can be listed twice: by its family and in a folder)
  const sel = `#tree .obj[data-id="${CSS.escape(id)}"]`, rows = () => [...document.querySelectorAll(sel)];
  const o = (row && row.isConnected && row.matches(sel)) ? row : rows()[0], f = FB[id]; if (!f) return; const at = Math.max(0, rows().indexOf(o));
  if (!o){ const n = prompt('Rename ' + (f.caption || f.name), f.caption || f.name); if (n != null) setName(id, n); return; }
  const nm = o.querySelector('.nm'); if (!nm) return;
  const inp = document.createElement('input'); inp.className = 'dren'; inp.value = f.caption || f.name; inp.setAttribute('aria-label', 'New name for ' + f.name);
  nm.replaceWith(inp); o.draggable = false; inp.focus(); inp.select();
  let done = false;
  const end = ok => { if (done) return; done = true; if (ok) setName(id, inp.value); else renderTree(); const r2 = rows(), o2 = r2[at] || r2[0]; o2 && o2.focus(); };
  inp.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter'){ e.preventDefault(); end(true); } if (e.key === 'Escape'){ e.preventDefault(); end(false); } });
  inp.addEventListener('blur', () => end(true));
  inp.addEventListener('pointerdown', e => e.stopPropagation()); inp.addEventListener('click', e => e.stopPropagation());
}
function setName(id, n, quiet){
  const f = FB[id]; if (!f) return; n = String(n || '').trim();
  if (!('cap0' in f)) f.cap0 = f.caption;
  if (!n || n === (f.cap0 || f.name)){ f.caption = f.cap0; delete D.names[id]; } else { f.caption = n; D.names[id] = n; }
  store.set(KN, JSON.stringify(D.names));
  if (!quiet){ renderAll(); toast(D.names[id] ? `Renamed to “${n}” (in this browser; the field page keeps its real name)` : `${f.name}: name restored`); }
}
function hide(id, on){
  if (on) D.hid.add(id); else D.hid.delete(id);
  store.set(KH, JSON.stringify([...D.hid])); renderTree();
  toast(on ? `${nameOf(id)} hidden: “${D.hid.size} hidden” at the top of the panel brings it back` : `${nameOf(id)} is back in the list`);
}
// a new calculation that starts from this field, in formula studio
function newCalc(id){
  const f = FB[id]; if (!f) return; const ref = `[${f.name}]`;
  $('#fname').value = `New calculation from ${f.caption || f.name}`;
  $('#fmean').value = `Starts from ${f.name}: say what it means.`;
  $('#expr').value = MEAS[id] ? `SUM(${ref})` : f.role === 'filter' ? `IF(${ref}, 1, 0)` : `COUNT_DISTINCT(${ref})`;
  switchTab('studio'); const ex = $('#expr'); if (ex){ ex.focus(); ex.setSelectionRange(ex.value.length, ex.value.length); }
  toast('Formula studio: a new calculation from ' + (f.caption || f.name));
}
document.addEventListener('keydown', e => {
  if (e.key !== 'F2') return; const o = e.target.closest && e.target.closest('#tree .obj[data-id]'); if (!o) return;
  e.preventDefault(); rename(o.dataset.id, o);
});
// value filters show on the only shelf as pills you can right-click or take off, like Tableau's filter pills
function paintVfil(){
  const sh = $('#sh-filters'); if (!sh) return;
  sh.querySelectorAll('.chip.dvf').forEach(c => c.remove());
  (state.vfil || []).forEach((v, i) => {
    if (!FB[v.d]) return;
    const c = document.createElement('span'); c.className = 'chip dvf'; c.dataset.vf = i; c.tabIndex = 0;
    c.title = `${v.keep ? 'Keep only' : 'Exclude'} ${v.vals.join(', ')} (right-click for more)`;
    c.innerHTML = `<span class="role r-filter" style="width:16px;height:16px">${v.keep ? '✓' : '⊘'}</span>${esc(nameOf(v.d))}: ${esc(v.vals.length > 2 ? v.vals.length + ' values' : v.vals.join(', '))}<button type="button" class="x dvx" aria-label="Remove this filter">×</button>`;
    const nx = sh.querySelector(':scope > .snapnext'); nx ? sh.insertBefore(c, nx) : sh.appendChild(c);
  });
}
document.addEventListener('click', e => { const x = e.target.closest('#sh-filters .dvx'); if (!x) return; e.stopPropagation(); const c = x.closest('.chip.dvf'); state.vfil.splice(+c.dataset.vf, 1); renderAll(); toast('Filter removed'); }, true);
// the full-screen button rides on the chart's own bar
function paintFull(){
  const vr = $('#vizbox .vctl .vright'); if (!vr) return;
  const b = vbtn('full', 'dfull', '', '', () => full(!body.classList.contains('dfull'))); b.classList.add('dfullbtn');
  const on = body.classList.contains('dfull'); b.setAttribute('aria-pressed', String(on)); b.title = on ? 'Leave full screen (Esc)' : 'The chart alone, full screen (Esc comes back)';
  b.textContent = on ? '⤡ Exit full screen' : '⤢ Full screen';
  vr.appendChild(b);
}
const lsel = lchips;
function paintLayers(){
  if (typeof LAYERS === 'undefined') return;
  const n = {}; FIELDS.forEach(f => { if (!inProject(f.id)) return; layersOf(f.id).forEach(k => n[k] = (n[k] || 0) + 1); });
  const keys = Object.keys(LAYERS); if (D.layer && !LAYERS[D.layer]) D.layer = '';
  const chip = (k, t, title) => `<button type="button" class="dlay${D.layer === k ? ' on' : ''}" data-dlayer="${k}" aria-pressed="${D.layer === k}" title="${esc(title)}">${esc(t)}</button>`;
  lchips.innerHTML = chip('', 'All', `Every layer (${keys.length})`) + keys.map(k => chip(k, LAYERS[k].name.replace(/ layer$/, '').split(' ')[0], `${LAYERS[k].name}: ${n[k] || 0} fields in this project${LAYERS[k].example ? ' (example, invented, no rows yet)' : ''}`)).join('');
  const ex = $('#dexample'); if (ex && window.XLAYERS) ex.textContent = XLAYERS.loaded ? `Leave out the ${XLAYERS.count()} example fields (reloads)` : 'Add the example workspace: 3 more layers, 300+ designed fields';
}
lchips.addEventListener('click', e => {
  const b = e.target.closest('[data-dlayer]'); if (!b) return;
  D.layer = b.dataset.dlayer; store.set(KL, D.layer); renderTree();
  toast(D.layer ? `Browsing the ${LAYERS[D.layer].name}` : 'Browsing every layer');
});
// the example workspace's switch lives in View options
{ const vo = $('#viewopts'); if (vo && window.XLAYERS){ const b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn dexample'; b.id = 'dexample';
  b.onclick = () => { if (XLAYERS.loaded){ D.layer = ''; store.set(KL, ''); XLAYERS.setOn(false); } else { XLAYERS.setOn(true); paintLayers(); } }; vo.append(b); } }
// a blank new calculation, one click from the panel (Power BI: Home > New measure)
function blankCalc(){
  $('#fname').value = 'New calculation'; $('#fmean').value = 'Say what it means.'; $('#expr').value = '';
  switchTab('studio'); const ex = $('#expr'); if (ex) ex.focus(); toast('Formula studio: a new calculation');
}

// ------------------------------------------------------------ the rest of the parity floor
// Undo and redo cover these too: they ride in the page's history snapshot.
if (typeof snapKeys !== 'undefined') ['agg', 'vslicers', 'tipx'].forEach(k => { if (!snapKeys.includes(k)) snapKeys.push(k); });
if (!state.agg) state.agg = {}; if (!state.vslicers) state.vslicers = []; if (!state.tipx) state.tipx = {hide: [], note: ''};
// a text box inside the menu, for a name (a folder, a group, a sheet): Enter applies, Esc closes
function inputMenu(head, label, value, ok){
  return {head, input: {label, value, ok}, items: [{ic: '✓', t: 'Apply', run: () => { const i = menu.el.querySelector('.dmin'); ok(i ? i.value : value); }}]};
}
// aggregation: sum is each measure's governed default; average, minimum, maximum and count are per group of rows.
// A ratio (a ratio of sums) refuses them: averaging a rate row by row gives the wrong answer.
const AGGS = [['', 'Sum (its definition)'], ['avg', 'Average'], ['min', 'Minimum'], ['max', 'Maximum']];
function aggMenu(id){
  const m = MEAS[id], cur = (state.agg || {})[id] || '';
  if (m && m.ratio) return {head: `<b>${esc(nameOf(id))}</b> · aggregation`, items: [{ic: '⊘', t: 'A ratio of sums: it has no other aggregation', off: true, why: 'Averaging a rate row by row gives the wrong answer, so the layer refuses it'}]};
  return {head: `<b>${esc(nameOf(id))}</b> · aggregation`, items: AGGS.map(([v, t]) => ({ic: cur === v ? '✓' : '', t, off: cur === v, run: () => { state.agg = Object.assign({}, state.agg); if (v) state.agg[id] = v; else delete state.agg[id]; renderAll(); toast(`${nameOf(id)}: ${t}`); }}))};
}
// folders: move a field into a new or existing folder (saved in this browser)
const KFD = 'derpy-dock-folders';
let FOLD = {}; try { FOLD = JSON.parse(store.get(KFD) || '{}') || {}; } catch (e) { FOLD = {}; }
function setFolder(id, name, quiet){
  name = String(name || '').trim(); if (!FB[id]) return;
  if (!FB[id].path0) FB[id].path0 = JSON.stringify(PATHS[id] || [['Unfiled']]);
  if (!name){ PATHS[id] = JSON.parse(FB[id].path0); delete FOLD[id]; }
  else { const top = (JSON.parse(FB[id].path0)[0] || ['Unfiled'])[0]; PATHS[id] = [[top, name]]; FOLD[id] = name; }
  store.set(KFD, JSON.stringify(FOLD));
  if (!quiet){ if (state.lens !== 'folders'){ const b = document.querySelector('#lens [data-l="folders"]'); b && b.click(); } renderTree(); toast(name ? `${nameOf(id)} moved to the folder “${name}”` : `${nameOf(id)} back in its own folder`); }
}
function folderMenu(id){
  const mine = [...new Set(Object.values(FOLD))].sort();
  return Object.assign(inputMenu(`<b>${esc(nameOf(id))}</b> · folder`, 'New folder name', '', v => setFolder(id, v)), {items: [
    {ic: '✓', t: 'Make the folder and move it there', run: () => { const i = menu.el.querySelector('.dmin'); setFolder(id, i ? i.value : ''); }},
    ...mine.map(n => ({ic: '▸', t: `Move to “${n}”`, run: () => setFolder(id, n)})),
    ...(FOLD[id] ? [{ic: '↩', t: 'Back to its own folder', run: () => setFolder(id, '')}] : [])]});
}
// groups: tick values of a dimension, name them, and a new field "X (group)" puts them together (Tableau: Create > Group)
const KG = 'derpy-dock-groups';
let GRPS = []; try { GRPS = JSON.parse(store.get(KG) || '[]') || []; } catch (e) { GRPS = []; }
function makeGroup(g, quiet){
  const base = DIM[g.d], f0 = FB[g.d]; if (!base || !f0) return null;
  let gid = g.id; if (!gid){ let i = 1; do { gid = g.d + '_grp' + i++; } while (FB[gid]); g.id = gid; }
  const S = new Set(g.vals.map(String));
  DIM[gid] = Object.fromEntries(Object.entries(base).map(([fact, [kind, fn]]) => [fact, ['via', r => { const v = fn(r); return S.has(String(v)) ? g.name : v; }]]));
  if (!FB[gid]){ const f = Object.assign({}, f0, {id: gid, name: `${f0.name} (group)`, caption: `${f0.caption || f0.name} (group)`, bases: [g.d], hierarchy_parent: null, hierarchy_capable: 0, approval: 'proposed', origin: 'group',
      meaning: `${f0.name}, with ${g.vals.join(', ')} put together as “${g.name}”; every other value stays as it is. Made in this browser from the field's own values.`, formula: `GROUP([${f0.name}], {${g.vals.map(v => JSON.stringify(v)).join(', ')}} AS ${JSON.stringify(g.name)})`});
    FIELDS.push(f); FB[gid] = f; PATHS[gid] = (PATHS[g.d] || [['Groups']]).map(p => p.slice()); }
  if (!quiet){ GRPS = GRPS.filter(x => x.id !== gid).concat([g]); store.set(KG, JSON.stringify(GRPS)); renderAll(); toast(`New field: ${FB[gid].name}. Drag it to by, or right-click it`); }
  return gid;
}
function groupMenu(d){
  const V = valuesOf(d).slice(0, 60), pick = new Set();
  return Object.assign(inputMenu(`<b>${esc(nameOf(d))}</b> · group values`, 'Name of the group', 'Group 1', () => {}), {items: [
    ...V.map(v => ({t: v, tick: false, toggle: on => on ? pick.add(v) : pick.delete(v)})), '-',
    {ic: '⊕', t: 'Group the ticked values', run: () => { if (pick.size < 1) return toast('Tick the values to put together first'); const i = menu.el.querySelector('.dmin'); const gid = makeGroup({d, vals: [...pick], name: (i && i.value.trim()) || 'Group'});
      if (gid && state.rows.includes(d)){ state.rows[state.rows.indexOf(d)] = gid; renderAll(); } }}]});
}
// a filter control on the view, for the reader (Tableau: Show Filter; Power BI: a slicer)
function slicer(d, on){ state.vslicers = (state.vslicers || []).filter(x => x !== d); if (on) state.vslicers.push(d); renderAll(); toast(on ? `Filter control for ${nameOf(d)} on the view` : 'Filter control taken off'); }
function paintSlicers(){
  const vb = $('#vizbox'), ch = vb && vb.querySelector('.vchart'); if (!vb) return; vb.querySelectorAll('.dvslicers').forEach(x => x.remove());
  const L = (state.vslicers || []).filter(d => DIM[d] && FB[d]); if (!L.length || !ch) return;
  const box = document.createElement('div'); box.className = 'dvslicers';
  box.innerHTML = L.map(d => { const vf = (state.vfil || []).find(v => v.d === d), V = valuesOf(d).slice(0, 24), on = v => !vf || (vf.keep ? vf.vals.includes(v) : !vf.vals.includes(v));
    return `<div class="dvsl" role="group" aria-label="Filter ${esc(nameOf(d))}"><b>${esc(nameOf(d))}</b><button type="button" class="vchip${!vf ? ' on' : ''}" data-dvsl="${d}" data-all aria-pressed="${!vf}">All</button>${V.map(v => `<button type="button" class="vchip${vf && on(v) ? ' on' : ''}" data-dvsl="${d}" data-v="${esc(v)}" aria-pressed="${!!(vf && on(v))}">${esc(v)}</button>`).join('')}<button type="button" class="dvslx" data-dvslx="${d}" aria-label="Take the ${esc(nameOf(d))} control off" title="Take this control off">×</button></div>`; }).join('');
  ch.before(box);
}
document.addEventListener('click', e => {
  const x = e.target.closest('[data-dvslx]'); if (x){ slicer(x.dataset.dvslx, false); return; }
  const b = e.target.closest('[data-dvsl]'); if (!b) return; const d = b.dataset.dvsl;
  if ('all' in b.dataset){ state.vfil = (state.vfil || []).filter(v => v.d !== d); renderAll(); return; }
  const v = b.dataset.v, cur = (state.vfil || []).find(f => f.d === d && f.keep);
  const vals = new Set(cur ? cur.vals : []); vals.has(v) ? vals.delete(v) : vals.add(v);
  state.vfil = (state.vfil || []).filter(f => f.d !== d); if (vals.size) state.vfil.push({d, vals: [...vals], keep: true}); renderAll();
});
// the tooltip: choose which lines the hover card shows, and add a line of your own
function tipPanel(btn){
  closeTipPanel(); const T = state.tipx || {hide: [], note: ''};
  const mk = (($('#vizbox .vchart') || {}).__res || {}).marks || [], lines = (mk[0] && mk[0].lines0) || (mk[0] && mk[0].lines) || [];
  const p = document.createElement('div'); p.className = 'dtip'; p.id = 'dtip'; p.setAttribute('role', 'dialog'); p.setAttribute('aria-label', 'Edit the tooltip');
  p.innerHTML = `<b>Tooltip</b><div class="small">What the hover card shows on each mark</div>` + lines.map((l, i) => `<label><input type="checkbox" data-tl="${i}"${T.hide.includes(i) ? '' : ' checked'}${i === 0 ? ' disabled' : ''}> ${esc(String(l).split(':')[0] || 'line ' + (i + 1))}</label>`).join('') +
    `<label class="dtipn">Your own line <input type="text" data-tn value="${esc(T.note || '')}" placeholder="e.g. Source: settled claims"></label><div class="dtipb"><button type="button" class="chipbtn" data-tok>Done</button></div>`;
  document.body.appendChild(p); const r = btn.getBoundingClientRect(); p.style.left = Math.max(8, Math.min(innerWidth - p.offsetWidth - 8, r.right - p.offsetWidth)) + 'px'; p.style.top = Math.min(innerHeight - p.offsetHeight - 8, r.bottom + 6) + 'px';
  const apply = () => { state.tipx = {hide: [...p.querySelectorAll('[data-tl]')].filter(c => !c.checked).map(c => +c.dataset.tl), note: p.querySelector('[data-tn]').value.trim()}; renderBuild(); };
  p.addEventListener('change', apply); p.querySelector('[data-tok]').onclick = () => { apply(); closeTipPanel(); btn.focus(); };
  p.addEventListener('keydown', e => { if (e.key === 'Escape'){ e.stopPropagation(); closeTipPanel(); btn.focus(); } });
  const f = p.querySelector('input:not([disabled])'); f && f.focus();
}
function closeTipPanel(){ const p = $('#dtip'); p && p.remove(); }
document.addEventListener('pointerdown', e => { const p = $('#dtip'); if (p && !p.contains(e.target) && !e.target.closest('[data-dtipbtn]')) closeTipPanel(); }, true);
function tipLines(res){
  const T = state.tipx || {}; if (!res || !res.marks) return;
  res.marks.forEach(m => { if (!m || !m.lines) return; if (!m.lines0) m.lines0 = m.lines.slice(); m.lines = m.lines0.filter((l, i) => !(T.hide || []).includes(i)); if (T.note) m.lines.push(T.note); });
}
// buttons on the chart's own bar: swap, tooltip, full screen (one click each, as on Tableau's toolbar)
const VB = {};
const vbtn = (k, attr, title, text, on) => { let b = VB[k]; if (!b){ b = VB[k] = document.createElement('button'); b.type = 'button'; b.className = 'vchip'; b.dataset[attr] = '1'; b.title = title; b.textContent = text; b.onclick = on; } return b; };
function paintVbar(){
  const vr = $('#vizbox .vctl .vright'); if (!vr) return;
  const tip = vbtn('tip', 'dtipbtn', 'Choose what the hover card shows', 'Tooltip…', () => $('#dtip') ? closeTipPanel() : tipPanel(VB.tip));
  if (state.rows.length >= 2) vr.prepend(vbtn('swap', 'dswap', 'Swap the first two dimensions (Ctrl+W)', '⇄ Swap', swap)); else if (VB.swap) VB.swap.remove();
  vr.prepend(tip);
  // one press sorts, as Tableau's sort icon: largest first, smallest first, then the natural order again
  if (['bars', 'treemap'].includes(state.viz)){
    const Q = (FIT.args || [])[0], timed = !Q || !SORT_VIEWS(Q, state.viz), so = (state.vz || {}).sort || '';
    const b = vbtn('sort', 'dsort', '', '', sortStep); b.textContent = timed ? '⇅ Sort' : ({'': '⇅ Sort', desc: '↓ Largest first', asc: '↑ Smallest first'})[so] || '⇅ Sort';
    b.title = timed ? 'A time axis keeps time order, so it is not sorted' : ({'': 'Sort largest first', desc: 'Sort smallest first', asc: 'Back to the natural order'})[so];
    b.setAttribute('aria-disabled', String(timed)); b.setAttribute('aria-pressed', String(!timed && !!so)); b.classList.toggle('off', timed); vr.prepend(b);
  } else if (VB.sort) VB.sort.remove();
}
function sortStep(){
  const Q = (FIT.args || [])[0]; if (!Q || !SORT_VIEWS(Q, state.viz)) return toast('A time axis keeps time order, so it is not sorted. Take the time field off to sort.');
  const nx = ({'': 'desc', desc: 'asc', asc: ''})[(state.vz || {}).sort || ''];
  state.vz = Object.assign({}, state.vz, {sort: nx}); renderAll(); toast(({desc: 'Sorted largest first', asc: 'Sorted smallest first', '': 'Natural order'})[nx]);
}
function swap(){ if (state.rows.length < 2) return toast('Swap needs two dimensions on by'); [state.rows[0], state.rows[1]] = [state.rows[1], state.rows[0]]; renderAll(); toast(`Swapped: ${nameOf(state.rows[0])} first`); }
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && (e.key === 'w' || e.key === 'W') && state.tab === 'build' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){ e.preventDefault(); swap(); } });
// sheets: tabs under the chart, as in Tableau; + makes a new one, right-click duplicates, renames, deletes or pins
const SK = ['rows', 'vals', 'filters', 'viz', 'vz', 'keyset', 'vfil', 'agg', 'vslicers', 'tipx', 'cutoff'];
const KS = 'derpy-dock-workbook';
const dashboardId = () => 'dash-' + Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
state.dashboardId = dashboardId();
const WB = {sheets: [], cur: 0, saved: null, savedAt: null, disk: null, failed: null};
// What a save says, which cue it plays and how the time reads are rows (dock/save_words.csv, save_outcomes.csv,
// save_rules.csv), embedded as window.DOCK_SAVE_ROWS by embed.py. The fallback keeps a page built without them honest.
const SAVE = (() => {
  const R = window.DOCK_SAVE_ROWS || {}, W = {}, O = {}, RU = {};
  (R.words || []).forEach(r => { W[r.key] = r.text; }); (R.outcomes || []).forEach(r => { O[r.outcome] = r; }); (R.rules || []).forEach(r => { RU[r.rule] = r.value; });
  if (!O.ok) O.ok = {status: 'when', toast: 'saved_toast', cue: 'pin', live: 'polite', retry: '0', keep_confirmed: '0'};
  if (!O.fail) O.fail = {status: 'fail_status', toast: 'fail_toast', cue: 'refuse', live: 'assertive', retry: '1', keep_confirmed: '1'};
  const word = (k, v) => String(W[k] != null ? W[k] : k).replace(/\{(\w+)\}/g, (m, n) => v && v[n] != null ? v[n] : '');
  return {W, O, RU, word, max: +(RU.list_max || 4), readBack: RU.read_back !== '0'};
})();
const two = n => String(n).padStart(2, '0');
const dayKey = d => d.getFullYear() * 10000 + d.getMonth() * 100 + d.getDate();
// One local formatter for save and reopen: the stored instant is ISO (UTC); what people see is their own clock.
function whenLabel(iso, now){
  // Only the exact ISO string a save writes: a number, true, [2026] or a rolled-over 2026-02-30 is damage, not a time.
  if (typeof iso !== 'string' || !iso) return '';
  const d = new Date(iso); if (isNaN(d.getTime()) || d.toISOString() !== iso) return '';
  now = now || new Date(); const y = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  const v = {time: two(d.getHours()) + ':' + two(d.getMinutes()), date: d.toLocaleDateString(undefined, {month: 'short', day: 'numeric'})};
  return SAVE.word(dayKey(d) === dayKey(now) ? 'when_today' : dayKey(d) === dayKey(y) ? 'when_yesterday' : 'when_older', v);
}
let sheetSeq = 0;
const sheetId = () => 's' + Date.now().toString(36) + (sheetSeq++).toString(36);
// A damaged sheet with no usable name gets one, so its tab and toasts never read "undefined" (R3b-L1, antigravity).
const giveIds = () => WB.sheets.forEach((s, i) => { if (!s.id) s.id = 'i' + i + '-' + sheetId(); if (typeof s.name !== 'string' || !s.name.trim()) s.name = 'Sheet ' + (i + 1); });
// The dashboard as a save compares it: tile.fresh only marks a tile's arrival animation (renderDash clears it on view),
// so it is left out, or merely opening the Dashboard read as an unsaved change (R3b-B1, antigravity; codex in Chromium).
const dashKey = d => JSON.stringify((d || []).map(t => { if (!t || typeof t !== 'object' || Array.isArray(t)) return t; const {fresh, ...rest} = t; return rest; }));
// The sheets (and the dashboard) whose live spec differs from the last confirmed save: what reopening would lose.
// The open sheet is read live (specNow), so DOCK.unsaved() is right even before a save snapshots it. A saved sheet that
// was deleted counts too (reopening brings it back), and so does a change of tab order among the sheets that remain.
function unsaved(){
  const disk = WB.disk || {sheets: {}, names: {}, order: [], dash: '[]'}, out = [], live = new Set(WB.sheets.map(s => s.id));
  WB.sheets.forEach((s, i) => { const d = disk.sheets[s.id], spec = i === WB.cur ? specNow() : s.spec; if (d == null || d !== JSON.stringify({name: s.name, spec})) out.push(s.name); });
  (disk.order || []).forEach(id => { if (!live.has(id)) out.push(SAVE.word('deleted_sheet', {name: (disk.names || {})[id] || id})); });
  const kept = (disk.order || []).filter(id => live.has(id)), now = WB.sheets.map(s => s.id).filter(id => Object.prototype.hasOwnProperty.call(disk.sheets, id));
  if (kept.join('\n') !== now.join('\n')) out.push(SAVE.word('tab_order'));
  if (dashKey(state.dash) !== disk.dash) out.push(SAVE.word('dashboard'));
  return out;
}
function listOf(names){
  if (names.length > SAVE.max) names = names.slice(0, SAVE.max).concat(SAVE.word('list_more', {n: names.length - SAVE.max}));
  return names.length < 2 ? names.join('') : names.slice(0, -1).join(', ') + SAVE.word('list_and') + names[names.length - 1];
}
function remember(sheets, dash){ WB.disk = {sheets: Object.fromEntries(sheets.map(s => [s.id, JSON.stringify({name: s.name, spec: s.spec})])), names: Object.fromEntries(sheets.map(s => [s.id, s.name])), order: sheets.map(s => s.id), dash: dashKey(dash)}; }
const specNow = () => JSON.parse(JSON.stringify(Object.fromEntries(SK.map(k => [k, state[k]]))));
// A knowledge clock this Studio still has (a saved sheet can name one since retired; renderBuild can't draw it).
const knownCut = c => typeof c === 'string' && (typeof M === 'undefined' || !M || !M.cutoffs || Object.prototype.hasOwnProperty.call(M.cutoffs, c));
// Puts a sheet's spec on the page: the state and the knowledge-clock picker together. loadWB and delSheet used to set
// state.cutoff and leave #cutoff showing the previous sheet's clock (B41: codex on beast, widened by antigravity).
function showSpec(sp){
  SK.forEach(k => { if (k in sp) state[k] = JSON.parse(JSON.stringify(sp[k])); });
  const c = $('#cutoff'); if (c && state.cutoff != null) c.value = state.cutoff;
}
function useSheet(i){
  WB.sheets[WB.cur].spec = specNow(); WB.cur = i; showSpec(WB.sheets[i].spec);
  renderAll(); paintSheets(); toast(WB.sheets[i].name);
}
function newSheet(copyOf){
  WB.sheets[WB.cur].spec = specNow();
  const base = copyOf != null ? WB.sheets[copyOf] : null, n = WB.sheets.length + 1;
  const spec = base ? JSON.parse(JSON.stringify(base.spec)) : Object.assign(specNow(), {rows: [], vals: [], filters: [], vfil: [], agg: {}, vslicers: [], tipx: {hide: [], note: ''}, keyset: [], viz: 'bars'});
  let name = base ? base.name + ' (copy)' : 'Sheet ' + n; while (WB.sheets.some(s => s.name === name)) name += '′';
  WB.sheets.splice(base ? copyOf + 1 : WB.sheets.length, 0, {id: sheetId(), name, spec});
  // B41: a copy inserted left of the open tab moves the open tab one right; useSheet must snapshot it there, not into
  // the tab now at its old index (that overwrote another sheet, or the copy, with the open sheet's edits).
  if (base && copyOf < WB.cur) WB.cur++;
  useSheet(base ? copyOf + 1 : WB.sheets.length - 1);
}
function delSheet(i){ if (WB.sheets.length < 2) return toast('A workbook keeps at least one sheet'); WB.sheets[WB.cur].spec = specNow(); const nm = WB.sheets[i].name; WB.sheets.splice(i, 1); WB.cur = Math.min(WB.cur > i ? WB.cur - 1 : WB.cur, WB.sheets.length - 1); showSpec(WB.sheets[WB.cur].spec); renderAll(); paintSheets(); toast(`${nm} deleted (Ctrl+Z won't bring a sheet back; Duplicate first to keep a copy)`); }
const strip = document.createElement('div'); strip.className = 'dsheets'; strip.id = 'dsheets'; strip.setAttribute('role', 'tablist'); strip.setAttribute('aria-label', 'Sheets');
// The tabs repaint; the status line and Retry are made once and only their text changes, so a screen reader's live
// region isn't replaced and a focused control isn't destroyed (Ctrl+S used to drop focus to the page).
const tabs = document.createElement('span'); tabs.className = 'dtabs';
const status = document.createElement('span'); status.className = 'dsaved'; status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
const retry = document.createElement('button'); retry.type = 'button'; retry.className = 'dretry'; retry.hidden = true; retry.textContent = SAVE.word('retry');
strip.append(tabs, status, retry);
// A failure's line is worked out at paint time, not frozen at the failed save: edits made after it, and a local
// midnight passing, both show. WB.saved is kept current first, so it never reads "Saved 23:55" the next morning.
function failText(f){
  f.lost = unsaved(); const last = whenLabel(f.at), again = f.tries > 1 ? SAVE.word('fail_again', {n: f.tries}) : '';
  // No readable time: if a workbook is in this browser (loaded with a damaged time) say so, not "nothing was saved".
  return (f.text = f.lost.length ? SAVE.word(f.status, {again, list: listOf(f.lost)}) : SAVE.word('fail_status_none', {again, last: last ? last + '.' : SAVE.word(WB.disk ? 'fail_last_unknown' : 'fail_last_none')}));
}
function paintStatus(){
  WB.saved = whenLabel(WB.savedAt) || null;
  const f = WB.failed, txt = f ? failText(f) : WB.saved || SAVE.word('idle');
  status.setAttribute('aria-live', f ? f.live : 'polite'); status.classList.toggle('dfail', !!f);
  if (status.textContent !== txt) status.textContent = txt;
  retry.hidden = !(f && f.retry);
}
function paintSheets(){
  const vb = $('#vizbox'); if (vb && strip.previousElementSibling !== vb) vb.after(strip);
  const a = document.activeElement, had = a && tabs.contains(a) ? (a.dataset.dsheet != null ? {i: a.dataset.dsheet} : a.hasAttribute('data-dnewsheet') ? {n: 1} : null) : null;
  tabs.innerHTML = WB.sheets.map((s, i) => `<button type="button" role="tab" class="dsheet${i === WB.cur ? ' on' : ''}" aria-selected="${i === WB.cur}" data-dsheet="${i}" title="${esc(s.name)} · right-click for Duplicate, Rename, Delete">${esc(s.name)}</button>`).join('') +
    `<button type="button" class="dsheet dnew" data-dnewsheet title="New sheet" aria-label="New sheet">＋</button>`;
  if (had){ const t = had.n ? tabs.querySelector('[data-dnewsheet]') : tabs.querySelector(`[data-dsheet="${+had.i < WB.sheets.length ? had.i : WB.cur}"]`); t && t.focus({preventScroll: true}); }
  paintStatus();
}
strip.addEventListener('click', e => { if (e.target.closest('.dretry')) return save(); const t = e.target.closest('[data-dsheet]'); if (t){ const i = +t.dataset.dsheet; if (i !== WB.cur) useSheet(i); return; } if (e.target.closest('[data-dnewsheet]')) newSheet(); });
// A failure's warning follows the dashboard too: every way a tile is pinned, removed or moved either sets the #dashn
// count or redraws the dashboard, so both repaint the line (pinning on Build used to leave it frozen until a tab switch).
const dashMoved = () => { if (WB.failed) paintStatus(); };
if (typeof renderDash === 'function'){ const baseDash = renderDash; renderDash = function(){ const r = baseDash.apply(this, arguments); try { dashMoved(); } catch (e) {} return r; }; }
if ($('#dashn') && typeof MutationObserver === 'function') new MutationObserver(dashMoved).observe($('#dashn'), {childList: true, characterData: true, subtree: true});
function renameSheet(i, n){ n = String(n || '').trim(); if (!n) return; WB.sheets[i].name = n; paintSheets(); toast('Sheet renamed'); }
// Save says "saved" only when the browser kept the write. On failure the edits stay live, the last confirmed time is
// kept, the status line names what reopening would lose, no pin plays, and Retry (or Ctrl+S again) tries once more.
function save(){
  WB.sheets[WB.cur].spec = specNow(); giveIds(); const t = new Date(), dash = state.dash || [];
  const ok = store.trySet(KS, JSON.stringify({v: 1, sheets: WB.sheets, cur: WB.cur, dash, dashboardId: state.dashboardId, at: t.toISOString()}), SAVE.readBack);
  const o = SAVE.O[ok ? 'ok' : 'fail'];
  if (ok){ WB.savedAt = t.toISOString(); WB.failed = null; remember(WB.sheets, dash); }
  else {
    // tries counts failures in a row: the "Try n:" lead changes the live text, so a repeated refusal is announced again
    const at = WB.savedAt, tries = (WB.failed ? WB.failed.tries : 0) + 1;
    if (o.keep_confirmed !== '1') WB.savedAt = null;
    WB.failed = {live: o.live, retry: o.retry === '1', status: o.status, at, tries, lost: [], text: ''};
  }
  const back = document.activeElement === retry && ok;
  paintStatus();
  if (back){ const t2 = tabs.querySelector('.dsheet.on'); t2 && t2.focus({preventScroll: true}); }
  const n = WB.sheets.length;
  toast(SAVE.word(o.toast === 'saved_toast' && dash.length ? 'saved_toast_dash' : o.toast, {n, sheets: SAVE.word(n > 1 ? 'sheet_many' : 'sheet_one')}));
  play(o.cue);
  return ok;
}
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && (e.key === 's' || e.key === 'S')){ e.preventDefault(); save(); } });
function loadWB(){
  let o = null; try { o = JSON.parse(store.get(KS) || 'null'); } catch (e) { o = null; }
  // A damaged workbook opens what it can: only object sheets, and an open-tab index that is a whole number in range
  // (o.cur = -1 used to throw here and stop the dock from starting; B41 S9a, antigravity).
  const sheets = o && o.v === 1 && Array.isArray(o.sheets) ? o.sheets.filter(s => s && typeof s === 'object' && !Array.isArray(s)) : [];
  if (sheets.length){
    WB.sheets = sheets; WB.cur = Number.isInteger(o.cur) && o.cur >= 0 ? Math.min(o.cur, sheets.length - 1) : 0; giveIds();
    WB.savedAt = whenLabel(o.at) ? o.at : null; WB.saved = whenLabel(WB.savedAt) || null; WB.failed = null;
    // A workbook saved before a newer SK key existed: every sheet (not just the open one) gets the page's defaults for
    // the keys it lacks, so switching to an untouched legacy sheet neither keeps the last sheet's values for them nor
    // names it as unsaved just because a save would now write the new key. Every sheet also keeps only the SK keys, as
    // specNow does for the open one: a key this Studio doesn't know used to stay on the other sheets and name them as
    // unsaved the moment they were opened (R3b-M1, antigravity).
    const base = specNow(), own = (o2, k) => Object.prototype.hasOwnProperty.call(o2, k);
    WB.sheets.forEach(s => { const sp = s.spec && typeof s.spec === 'object' && !Array.isArray(s.spec) ? s.spec : {}; s.spec = JSON.parse(JSON.stringify(Object.fromEntries(SK.map(k => [k, own(sp, k) && sp[k] !== undefined ? sp[k] : base[k]])))); });
    // A knowledge clock this Studio no longer has opens at the page's clock, and the toast says so (B41 S9b: it used to
    // be put in state as it was, and renderBuild threw on it). Reopening does the same again, so it isn't "unsaved".
    const retired = [];
    WB.sheets.forEach(s => { if (!knownCut(s.spec.cutoff)){ retired.push({name: s.name, cutoff: s.spec.cutoff}); s.spec.cutoff = base.cutoff; } });
    showSpec(WB.sheets[WB.cur].spec);
    WB.sheets[WB.cur].spec = specNow();
    if (retired.length) toast(SAVE.word('cutoff_retired', {list: listOf(retired.map(r => r.name)), cutoff: listOf([...new Set(retired.map(r => String(r.cutoff)))]), now: base.cutoff}));
    // The saved dashboard as it was, empty included: [] means the tiles were cleared, not "use Studio's starter tiles".
    // A workbook from before the dashboard was saved keeps the page's tiles, remembered as they are, so it isn't unsaved.
    if (Array.isArray(o.dash)) state.dash = o.dash;
    if (typeof o.dashboardId === 'string' && o.dashboardId) state.dashboardId = o.dashboardId;
    for (const t of state.dash || []) if (t && typeof t === 'object' && t.id == null) t.id = sheetId();
    if ($('#dashn')) $('#dashn').textContent = (state.dash || []).length;
    remember(WB.sheets, state.dash);
    return true;
  }
  WB.sheets = [{id: sheetId(), name: 'Sheet 1', spec: specNow()}]; WB.cur = 0; WB.disk = null; return false;
}

// ------------------------------------------------------------ start
{ const w = +store.get(KW); setW(w >= MINW && w <= MAXW ? w : W0, true); }
if (store.get(KT) === '1') tuck(true, true);
GRPS.forEach(g => { try { makeGroup(g, true); } catch (e) {} });
Object.keys(FOLD).forEach(id => FB[id] && setFolder(id, FOLD[id], true));
Object.keys(D.names).forEach(id => FB[id] && setName(id, D.names[id], true));
const hadWB = loadWB();
try { const o = JSON.parse(store.get(KF) || '{}') || {}; Object.keys(o).forEach(id => MEAS[id] && FMTS[o[id]] && setFmt(id, o[id], true)); } catch (e) {}
paintLayers(); paintBar(); stick();
if (hadWB || GRPS.length || Object.keys(FOLD).length || Object.keys(D.names).length || D.hid.size || D.layer) try { renderAll(); } catch (e) {}
else try { renderBuild(); } catch (e) {}
window.DOCK = {chartH, fit, setW, tuck, pop, foldAll, openMenu, closeMenu, stick, counts, MENUS, rename, setName, hide, full, keepOnly, setFmt, valuesOf, newCalc,
  get hidden(){ return [...D.hid]; }, save, whenLabel, unsaved, newSheet, useSheet, delSheet, renameSheet, swap, slicer, makeGroup, setFolder, tipPanel, aggMenu, get WB(){ return WB; }, get layer(){ return D.layer; }, get full(){ return body.classList.contains('dfull'); }, get w(){ return D.w; }, get tucked(){ return body.classList.contains('dtuck'); }, get popped(){ return body.classList.contains('dpop'); },
  get menuOpen(){ return !menu.el.hidden; }, get last(){ return D.last; }, MINW, MAXW, KW, KT};
})();
