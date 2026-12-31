// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Start from a source. Pick one of the store's tables and Build shapes itself around it: the field list groups by
// table, a first view is made from that table's own fields, the Focus workspace folds what the start does not call
// for, and a line beside the chart offers the next fields from the same source. The rule engine then adapts the strip
// to what is on the view, as it does for any task.
// Everything it reads is rows the page already has: the dictionary's entities and fields, and which measure can be
// cut by which dimension (the page's own dimOK). adapt/starts.csv says which of the four steps a start takes.
// A start is one entry in the ledger and one press undoes all of it. A source that no built measure reaches is
// listed and says so; it is not hidden.
// Other modules can add sources: ADAPT.source.add({source, title, grain, about, kinds: [..], start(): bool}).
// Checked by adapt/test_source.js.
(function(){
'use strict';
const A = window.ADAPT; if (!A || !A.ROWS || !A.ROWS.starts || typeof FB === 'undefined' || typeof ENT === 'undefined' || typeof dimOK !== 'function') return;
const {ROWS, S} = A, STEP = Object.fromEntries(ROWS.starts.map(r => [r.step, r.value]));
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
const body = document.body, TD = typeof TIME_DIMS !== 'undefined' ? TIME_DIMS : ['month', 'year'];
const sound = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const nm = id => (FB[id] && (FB[id].caption || FB[id].name)) || id;
const built = f => f.status === 'built' && !f.deprecated_by;
const isM = id => typeof MEAS !== 'undefined' && !!MEAS[id];
// a key (one mark per person) or a restricted field is never what a start draws by
const isD = id => typeof DIM !== 'undefined' && !!DIM[id] && FB[id] && FB[id].datatype !== 'key' && FB[id].sensitivity !== 'restricted';
const EXTRA = [];

// ------------------------------------------------------------------ the sources, read from the dictionary
// One row per table that has a built field: its own measures and dimensions, and the first view it can start with.
function sources(){
  const by = {}; Object.values(FB).forEach(f => { if (built(f) && ENT[f.entity]) (by[f.entity] = by[f.entity] || []).push(f.id); });
  const allM = Object.keys(FB).filter(id => isM(id) && built(FB[id])), allD = Object.keys(FB).filter(id => isD(id) && built(FB[id]));
  const rows = Object.entries(by).map(([id, ids]) => {
    const e = ENT[id], ms = ids.filter(isM), ds = ids.filter(isD), plain = ms.filter(m => FB[m].datatype !== 'ratio');
    // the measure: the source's own (a plain one before a ratio), or for a table of dimensions the first measure one of them can cut
    let m = plain[0] || ms[0] || null, d = null;
    if (!m && ds.length){ for (const dm of ds){ const hit = allM.find(x => FB[x].datatype !== 'ratio' && dimOK(dm, x)); if (hit){ m = hit; d = dm; break; } } }
    // the dimension: a date first (change over time is the first question), then one of the source's own, then any that fits
    if (m && !d) d = [...TD.filter(t => t === 'month'), ...TD, ...ds, ...allD].find(x => isD(x) && dimOK(x, m)) || null;
    return {source: id, title: e.name, grain: e.grain || '', layer: e.layer || '', form: e.form || '', measures: ms, dims: ds, others: ids.filter(x => !isM(x) && !isD(x)), first: m ? {m, d} : null,
      why: m ? '' : 'No built measure reaches this table yet, so there is nothing to draw from it'};
  });
  rows.sort((a, b) => (!!b.first - !!a.first) || (b.measures.length - a.measures.length) || (b.dims.length - a.dims.length) || a.title.localeCompare(b.title));
  return rows.concat(EXTRA.map(x => Object.assign({measures: [], dims: [], others: [], first: null, extra: true, why: ''}, x)));
}
const find = id => sources().find(s => s.source === id);
const sentence = s => s.extra ? (s.about || '') : s.first ? `Starts with ${nm(s.first.m)}${s.first.d ? ' by ' + nm(s.first.d) : ''}` : s.why;

// ------------------------------------------------------------------ starting
function syncLens(){ $$('#lens button[data-l]').forEach(b => b.classList.toggle('on', b.dataset.l === state.lens)); }
function start(id){
  const s = find(id); if (!s) return {ok: false, why: 'No such source'};
  if (!s.extra && !s.first){ try { toast(s.why); } catch (e) {} sound('refuse'); A.say(`Not started. ${s.why}`); return {ok: false, why: s.why}; }
  // Registered starts can mutate nested filters and switch workspaces synchronously.
  const before = {view: structuredClone({rows: state.rows, vals: state.vals, filters: state.filters,
    keyset: state.keyset, lens: state.lens, sel: state.sel}), ws: S.ws, ledger: S.ledger.length,
    source: S.source || null, kinds: (S.sourceKinds || []).slice()};
  if (s.extra){
    let ok = false;
    try { ok = s.start() !== false; } catch (e) {}
    if (ok){ S.source = id; S.sourceKinds = (s.kinds || []).slice(); syncLens(); done(s, before); }
    return {ok};
  }
  try { snapshot(); } catch (e) {}
  if (STEP.view){ state.vals = [s.first.m]; state.rows = s.first.d ? [s.first.d] : []; state.filters = []; state.keyset = []; state.sel = s.first.m; }
  if (STEP.fields) state.lens = STEP.fields;
  S.source = id; S.sourceKinds = [];
  syncLens();
  renderAll(); try { snapshot(); } catch (e) {}
  done(s, before);
  return {ok: true, view: s.first};
}
// one ledger entry for the whole start; undoing it puts the view, the field list and the workspace back
function done(s, before){
  const from = S.ws, to = !s.extra && STEP.workspace && S.ws === 'classic' ? STEP.workspace : S.ws;
  if (to !== from) A.setWorkspace(to, true);
  // Reuse only a workspace change made by this start, never an earlier ledger entry.
  let e = S.ledger.slice(before.ledger).find(x => x.ws && x.ws.from === before.ws && x.ws.to === S.ws);
  if (!e){ e = {id: 'S' + S.ledger.length, who: 'you', changes: [], inverse: [], status: 'applied'}; S.ledger.push(e); }
  e.reason = `Started from ${s.title}: ${sentence(s).replace(/^Starts with /, '')}`; e.source = s.source;
  e.back = () => {
    S.source = before.source;
    S.sourceKinds = before.kinds;
    try { snapshot(); } catch (x) {}
    Object.assign(state, before.view);
    syncLens(); renderAll();
    try { snapshot(); } catch (x) {}
    paintNext();
  };
  close(); A.paint(); paintNext(); A.rest();
  A.say(`Started from ${s.title}. ${sentence(s)}.${to !== from ? ' The Focus workspace folds the tools this start does not call for.' : ''} Undo is in the Tools bar.`); sound('morph');
  try { document.dispatchEvent(new CustomEvent('adapt:source', {detail: {source: s.source, kinds: s.kinds || []}})); } catch (x) {}
}
function leave(){ if (!S.source) return; S.source = null; S.sourceKinds = []; paintNext(); A.paint(); A.say('No longer starting from a source. The view stays as it is.'); }

// ------------------------------------------------------------------ what next: fields from the same source that fit the view
function nexts(){
  const s = S.source && find(S.source); if (!s || s.extra) return [];
  const ok = (d, ms) => ms.every(m => dimOK(d, m)), cap = Math.max(0, +STEP.next || 0);
  const ms = s.measures.filter(m => !state.vals.includes(m) && state.rows.every(d => !isD(d) || dimOK(d, m))).map(m => ({shelf: 'vals', id: m, label: '+ ' + nm(m)}));
  const ds = s.dims.filter(d => !state.rows.includes(d) && ok(d, state.vals.filter(isM))).map(d => ({shelf: 'rows', id: d, label: 'by ' + nm(d)}));
  // ways to cut it come first, then more to show, sharing the room
  const half = Math.ceil(cap / 2), out = ds.slice(0, Math.max(half, cap - ms.length)).concat(ms).slice(0, cap);
  // a source with little of its own: dimensions from other tables that can cut what is on Show
  if (out.length < 2) Object.keys(FB).filter(d => isD(d) && built(FB[d]) && !s.dims.includes(d) && !state.rows.includes(d) && !TD.includes(d) && state.vals.some(isM) && ok(d, state.vals.filter(isM))).slice(0, 3).forEach(d => out.push({shelf: 'rows', id: d, label: 'by ' + nm(d), far: true}));
  return out.slice(0, cap);
}
const nextEl = document.createElement('div'); nextEl.id = 'adnext'; nextEl.setAttribute('role', 'group');
function paintNext(){
  const s = S.source && find(S.source), vb = $('#vizbox');
  if (!s || s.extra || state.tab !== 'build' || !vb || body.classList.contains('adkit')){ nextEl.remove(); return; }
  const n = nexts(); nextEl.setAttribute('aria-label', `Next from ${s.title}`);
  nextEl.innerHTML = `<span class="adnlab" title="${esc(s.grain ? 'One row is ' + s.grain : '')}">⛁ From ${esc(s.title)}</span>` + (n.length ? n.map(x => `<button type="button" class="adnchip" data-adnext="${x.id}" data-adshelf="${x.shelf}" title="${esc((FB[x.id].meaning || '') + (x.far ? ' (from another table that can cut this view)' : ''))}">${esc(x.label)}</button>`).join('') : '<span class="adnnone">every field of this source that fits is on the view</span>') + `<button type="button" class="adnchip adnswap" data-adsrcopen title="Start again from another source">Change source</button><button type="button" class="adx" data-adsrcleave aria-label="Stop offering fields from ${esc(s.title)}" title="Stop offering fields from this source. The view stays">×</button>`;
  if (nextEl.nextElementSibling !== vb) vb.parentElement.insertBefore(nextEl, vb);
}
function add(id, shelf){ if (!FB[id] || state[shelf].includes(id)) return false; try { snapshot(); } catch (e) {} state[shelf].push(id); state.sel = id; renderAll(); try { snapshot(); } catch (e) {} sound('snap'); A.say(`Added ${nm(id)} from ${find(S.source).title}`); return true; }

// ------------------------------------------------------------------ the picker: each source is a small picture of its own fields
const dlg = document.createElement('div'); dlg.id = 'adsrc'; dlg.hidden = true; dlg.setAttribute('role', 'dialog'); dlg.setAttribute('aria-modal', 'true'); dlg.setAttribute('aria-labelledby', 'adsrct'); body.appendChild(dlg);
let opener = null;
function open(){
  const rows = sources(); opener = document.activeElement;
  const dots = s => `<span class="adsdots" aria-hidden="true">${s.measures.map(() => '<i class="m"></i>').join('')}${s.dims.map(() => '<i class="d"></i>').join('')}${s.others.map(() => '<i class="o"></i>').join('')}</span>`;
  const count = s => s.extra ? esc((s.kinds || []).join(', ')) : `${s.measures.length} ${s.measures.length === 1 ? 'measure' : 'measures'} · ${s.dims.length} ${s.dims.length === 1 ? 'dimension' : 'dimensions'}${s.others.length ? ' · ' + s.others.length + ' other' : ''}`;
  dlg.innerHTML = `<div class="adsbox"><div class="adsh"><b id="adsrct">Start from a source</b><button type="button" class="adib" data-adsrcclose aria-label="Close">✕</button></div>
    <p class="adsabout">Pick a table and Build shapes itself around it: a first view from its own fields, the field list grouped by table, and the next fields offered beside the chart. One press in the Tools bar undoes the start.</p>
    <div class="adsgrid">${rows.map(s => `<button type="button" class="adscard${s.first || s.extra ? '' : ' adsoff'}${S.source === s.source ? ' on' : ''}" data-adsrc="${esc(s.source)}" aria-disabled="${!(s.first || s.extra)}"><b>${esc(s.title)}</b>${dots(s)}<span class="adsgrain">${esc(s.grain ? 'one row is ' + s.grain.replace(/^one /, 'one ') : s.about || '')}${s.form ? ' · ' + esc(s.form.replace(/_/g, ' ')) : ''}</span><span class="adscount">${count(s)}</span><span class="adsfirst">${esc(sentence(s))}</span></button>`).join('')}</div>
    <p class="adsabout adsleg" aria-hidden="true"><i class="m"></i> measure <i class="d"></i> dimension <i class="o"></i> other field</p></div>`;
  dlg.hidden = false; body.classList.add('adsrcon'); const f = dlg.querySelector('.adscard.on') || dlg.querySelector('.adscard'); f && f.focus(); sound('open');
}
function close(){ if (dlg.hidden) return; dlg.hidden = true; dlg.innerHTML = ''; body.classList.remove('adsrcon'); if (opener && opener.isConnected) opener.focus(); }

document.addEventListener('click', e => {
  const T = s => e.target.closest && e.target.closest(s); let b;
  if (T('[data-adsrcopen]')){ e.stopPropagation(); return open(); }
  if (T('[data-adsrcclose]') || e.target === dlg) return close();
  if ((b = T('[data-adsrc]'))){ start(b.dataset.adsrc); return; }
  if ((b = T('[data-adnext]'))){ add(b.dataset.adnext, b.dataset.adshelf); return; }
  if (T('[data-adsrcleave]')) return leave();
}, true);
document.addEventListener('keydown', e => {
  if (dlg.hidden) return;
  if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); close(); return; }
  if (e.key === 'Tab'){ const f = [...dlg.querySelectorAll('button')]; if (!f.length) return; const i = f.indexOf(document.activeElement); if (e.shiftKey && i <= 0){ e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && i === f.length - 1){ e.preventDefault(); f[0].focus(); } }
  if (/^Arrow/.test(e.key) && e.target.closest('.adscard')){ e.preventDefault(); const f = [...dlg.querySelectorAll('.adscard')], i = f.indexOf(e.target.closest('.adscard')), n = f[i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1)]; n && n.focus(); }
}, true);

// the way in: a button at the top of the Tools bar, and one on the welcome card
A.after(what => {
  if (what === 'bar'){ const b = $('#adbody'); if (b && state.tab === 'build' && !b.querySelector('.adsrcbtn')) b.insertAdjacentHTML('afterbegin', `<button type="button" class="adsrcbtn" data-adsrcopen><b>⛁ ${S.source && find(S.source) ? 'From ' + esc(find(S.source).title) : 'Start from a source'}</b><span>${S.source ? 'Change the source this workspace is built around' : 'Pick a table and the workspace builds itself around it'}</span></button>`); }
  if (what === 'strip') paintNext();
});
const w = $('#welcome'); if (w && !w.querySelector('[data-adsrcopen]')){ const d = w.querySelector('div') || w; d.insertAdjacentHTML('beforeend', ' <button type="button" class="adsrcwel" data-adsrcopen>Or start from a source</button>'); }
// undoing the start's ledger entry also puts the view back (adapt.js calls e.back)
A.source = {list: sources, start, leave, open, close, nexts, add: x => { if (!x || !x.source || typeof x.start !== 'function' || EXTRA.some(y => y.source === x.source)) return false; EXTRA.push(x); return true; }, current: () => S.source || null};
const q = new URLSearchParams(location.search).get('source');
if (q) setTimeout(() => { if (q === 'pick') open(); else start(q); }, 0);
})();
