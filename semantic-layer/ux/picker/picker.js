// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The piece picker: the whole semantic layer (every field and measure in the dictionary, grouped by folder or table),
// searched with the field list's own search box and ticked down to a project set. The project set is what Build offers:
// the field tree, the snap pieces' "fits next" and the command palette's Add and Open read PICKER.shows(id).
//  - A piece on the shelves is never dropped: unticking one keeps it and says why.
//  - The choice is saved in localStorage; "All" goes back to the whole layer, "Starter set" to the pieces the page's own
//    examples use (the opening board, the palette presets and the starter dashboard), read from the page, not listed here.
//  - Every action answers: the row pulses, a line says what happened, and an optional sound plays with its caption
//    (the snap sound's remembered mute; studio-feel's FEEL.play when that layer is on the page).
//  - Keyboard: / searches, arrows move, Space ticks, Enter ticks the first match, Escape clears a search, then closes.
//  - Replays and the AI build show the pieces found and ticked here first (PICKER.rehearse) before they snap in.
// It runs after app.html's script, snap, dash and flow, and uses their globals (state, FIELDS, FB, CTX, ENT, PRESETS,
// lensPaths, renderTree, renderAll, ROLE_CH, esc, $, $$, toast, SNAP).
(function(){
'use strict';
if (typeof state === 'undefined' || typeof FIELDS === 'undefined' || !document.getElementById('tree')) return;

const KEY = 'derpy-picker-v1';
const store = {get(k){ try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v){ try { localStorage.setItem(k, v); } catch (e) {} }};
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const ids = () => FIELDS.map(f => f.id);
const nameOf = id => FB[id] ? (FB[id].caption || FB[id].name) : id;
const onShelf = id => state.rows.includes(id) || state.vals.includes(id) || state.filters.includes(id);
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : /(ch|sh|s|x)$/.test(w) ? 'es' : 's'}`;

// The starter set: the pieces the examples already use, read from the page when it opens.
const STARTER = (() => {
  const s = new Set([...state.rows, ...state.vals, ...state.filters]);
  (typeof PRESETS !== 'undefined' ? PRESETS : []).forEach(p => [...p.rows, ...p.vals, ...p.filters].forEach(id => s.add(id)));
  (state.dash || []).forEach(sp => [...(sp.rows || []), ...(sp.vals || []), ...(sp.filters || [])].forEach(id => s.add(id)));
  return ids().filter(id => s.has(id));
})();

// P.set: the chosen ids, or null for the whole layer. P.known: the ids that existed when the choice was made, so a field
// made later in this session (a proposal) joins the project instead of hiding. P.hold: pieces a replay borrows.
const P = {set: null, known: new Set(ids()), hold: new Set(), open: false, role: 'all', only: false, busy: false, last: '', lastCaption: '', matchedIds: []};
const ROWS = window.PICKER_ROWS || {};
const CUES_BY = Object.fromEntries((ROWS.cues || []).map(r => [r.name, r]));
const TAG_RULES = ROWS.tags || [
  {attr: 'status', match: 'deprecated', cls: 'warn', label: 'retired', title: ''},
  {attr: 'status', match: 'not_built', cls: 'warn', label: 'not built', title: ''},
  {attr: 'status', match: 'exploration', cls: 'warn', label: 'exploration', title: ''},
  {attr: 'sensitivity', match: 'restricted', cls: 'lock', label: 'restricted', title: ''},
  {attr: 'approval', match: 'proposed', cls: 'prop', label: 'proposed', title: ''},
];
const RANK_W = Object.assign({exact_name: 100, prefix_name: 60, word_name: 40, substr_name: 25, folder_match: 12, meaning_match: 8, context_match: 4},
  Object.fromEntries((ROWS.ranking || []).map(r => [r.bucket, +r.weight || 0])));
function load(){
  let o = null; try { o = JSON.parse(store.get(KEY) || 'null'); } catch (e) { o = null; }
  if (o && o.v === 1 && o.all === true){ P.set = null; return 'saved'; }
  if (o && o.v === 1 && Array.isArray(o.ids)){
    const have = new Set(ids());
    P.set = new Set(o.ids.filter(id => have.has(id)));
    P.known = new Set((Array.isArray(o.known) ? o.known : ids()).filter(id => have.has(id)));
    return 'saved';
  }
  P.set = new Set(STARTER); P.known = new Set(ids());
  return 'starter';
}
function save(){
  store.set(KEY, JSON.stringify(P.set === null ? {v: 1, all: true} : {v: 1, ids: ids().filter(id => P.set.has(id)), known: [...P.known]}));
}
const P0 = load();

// in the set the user chose (a field made after the choice counts as chosen)
const inSet = id => P.set === null || P.set.has(id) || !P.known.has(id);
// what Build offers: the chosen set, plus anything on the shelves, plus what a replay is borrowing
const shows = id => inSet(id) || onShelf(id) || P.hold.has(id);
const inUse = () => ids().filter(shows);

// ------------------------------------------------------------ sound: row-driven from picker/cues.csv, wired to studio-feel when on the page
const CAP = document.createElement('div'); CAP.id = 'pkcap'; CAP.className = 'pkcap'; CAP.setAttribute('aria-hidden', 'true');
const soundOn = () => window.FEEL ? !!FEEL.sound : !!(window.SNAP ? SNAP.sound : store.get('derpy-snap-sound') === 'on');
let AC = null;
function cue(name){
  if (!soundOn()) return false;
  const spec = CUES_BY[name] || {};
  P.lastCaption = spec.caption || name;
  const cap = CAP; if (cap){ cap.textContent = '♪ ' + P.lastCaption; cap.classList.remove('on'); void cap.offsetWidth; cap.classList.add('on'); }
  if (window.FEEL && FEEL.play){ try { FEEL.play(spec.feel_cue || 'tap'); } catch (e) {} return true; }
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    const o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime;
    const f0 = +spec.freq_start || 600, f1 = +spec.freq_end || 600;
    o.type = spec.wave || 'triangle'; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + .07);
    g.gain.setValueAtTime(+spec.gain || .07, t); g.gain.exponentialRampToValueAtTime(.0001, t + .14);
    o.connect(g).connect(AC.destination); o.start(t); o.stop(t + .16);
  } catch (e) {}
  return true;
}
function setSound(on){
  if (window.FEEL && FEEL.setSound) FEEL.setSound(on);
  if (window.SNAP) SNAP.sound = on;
  store.set('derpy-snap-sound', on ? 'on' : 'off');
  const sb = $('#snapsound'); if (sb){ sb.textContent = on ? '\u{1F50A}' : '\u{1F507}'; sb.setAttribute('aria-pressed', String(on)); }
  paintHead(); tell(on ? 'Sound on. Each sound shows a caption here.' : 'Sound off.'); if (on) cue('tick');
}

// ------------------------------------------------------------ feedback: one line that says what happened, read aloud
function tell(t, kind){
  P.last = t; P.kind = kind || '';
  const el = $('#pkmsg'); if (el){ el.textContent = t; el.className = 'pkmsg' + (kind ? ' ' + kind : ''); }
  const sr = $('#pksr'); if (sr){ sr.textContent = ''; setTimeout(() => sr.textContent = t, 30); }
}
function pulse(el, cls){ if (!el) return; el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); setTimeout(() => el.classList.remove(cls), 700); }

// ------------------------------------------------------------ changing the set
function choose(id, on){
  if (!FB[id]) return false;
  if (P.set === null){ if (on) return true; P.set = new Set(ids()); }
  P.known.add(id);
  if (on) P.set.add(id); else P.set.delete(id);
  return true;
}
function toggle(id, on, quiet){
  if (!FB[id]) return {ok: false};
  if (!on && onShelf(id)){
    const msg = `Kept ${nameOf(id)}: it's on the shelves. Take it off the board first, then untick it.`;
    if (!quiet){ tell(msg, 'kept'); cue('refuse'); refresh(); $$(`#tree .pkrow[data-id="${id}"]`).forEach(r => pulse(r, 'pk-shake')); }
    return {ok: false, kept: true, why: msg};
  }
  const was = inSet(id); choose(id, on); save();
  if (!quiet){
    tell(was === on ? `${nameOf(id)} was already ${on ? 'in' : 'out of'} the project.` : `${on ? 'Added' : 'Took out'} ${nameOf(id)}. ${headline()}.`, on ? 'add' : 'out');
    cue(on ? 'tick' : 'untick'); refresh(); $$(`#tree .pkrow[data-id="${id}"]`).forEach(r => pulse(r, 'pk-pulse'));
  }
  return {ok: true};
}
function setMany(list, on, label){
  const kept = [];
  list.forEach(id => { if (!on && onShelf(id)){ kept.push(id); return; } choose(id, on); });
  save();
  const n = list.length - kept.length;
  tell(`${on ? 'Ticked' : 'Unticked'} ${plural(n, 'piece')}${label ? ' in ' + label : ''}.` + (kept.length ? ` Kept ${kept.map(nameOf).join(', ')}: on the shelves.` : '') + ` ${headline()}.`, kept.length ? 'kept' : on ? 'add' : 'out');
  cue(kept.length && !n ? 'refuse' : 'bulk'); refresh();
  return {changed: n, kept};
}
function all(){ P.set = null; save(); tell(`The whole layer: all ${ids().length} fields are in the project.`, 'add'); cue('bulk'); refresh(); }
function starter(){ P.set = new Set(STARTER); P.known = new Set(ids()); save(); tell(`Starter set: the ${STARTER.length} pieces the examples use. ${headline()}.`, 'add'); cue('bulk'); refresh(); }
function clear(){ P.set = new Set(); P.known = new Set(ids()); save(); const k = ids().filter(onShelf); tell(`Cleared.${k.length ? ` Kept ${k.map(nameOf).join(', ')}: on the shelves.` : ''} ${headline()}.`, k.length ? 'kept' : 'out'); cue('bulk'); refresh(); }

// ------------------------------------------------------------ the header: state at a glance, on every Build screen
function counts(){
  const use = inUse(), tabs = new Set(FIELDS.map(f => f.entity)), useTabs = new Set(use.map(id => FB[id].entity));
  const r = {measure: 0, dimension: 0, filter: 0}; use.forEach(id => { const k = FB[id].role === 'attribute' ? 'dimension' : FB[id].role; r[k] = (r[k] || 0) + 1; });
  return {n: use.length, of: FIELDS.length, tables: useTabs.size, tablesOf: tabs.size, roles: r, extra: use.filter(id => !inSet(id))};
}
const headline = () => { const c = counts(); return `${c.n} of ${c.of} fields in this project`; };
function paintHead(){
  const h = $('#pickhead'); if (!h) return;
  const c = counts(), pct = Math.round(100 * c.n / Math.max(1, c.of)), snd = soundOn();
  // how many semantic layers the fields come from (the page's layersOf; the example workspace adds more)
  const nL = typeof layersOf === 'function' ? new Set(FIELDS.flatMap(f => layersOf(f.id))).size : 0;
  const meter = `<span class="pkmeter" aria-hidden="true"><i style="width:${pct}%"></i></span>`;
  const roles = `<span class="pkroles" title="Measures, dimensions and filters in the project"><span class="role r-measure">${ROLE_CH.measure}</span>${c.roles.measure} <span class="role r-dimension">${ROLE_CH.dimension}</span>${c.roles.dimension} <span class="role r-filter">${ROLE_CH.filter}</span>${c.roles.filter} · ${c.tables} of ${c.tablesOf} tables</span>`;
  if (!P.open){
    h.className = 'pickhead';
    h.innerHTML = `<div class="pkline"><span class="pktitle" title="Fields in this project, of every field in the semantic layers (${c.tables} of ${c.tablesOf} tables)"><span class="pkl">Project pieces: </span><b id="pkcount">${c.n} of ${c.of}</b>${nL > 1 ? `<span class="pklyr"> · ${nL} layers</span>` : ''}<span class="pkl"> · ${c.tables} of ${c.tablesOf} tables</span></span>${meter}<button class="pkbtn go" id="pkopen" aria-expanded="false" title="Search the whole semantic layer and tick the pieces this project uses">Choose pieces…</button></div>` +
      `<div class="pksub">${roles}${P.set === null ? ' · <i>whole layer</i>' : ''}</div><div class="pkmsg${P.kind ? ' ' + P.kind : ''}" id="pkmsg" aria-hidden="true">${esc(P.last)}</div>`;
  } else {
    h.className = 'pickhead open';
    const lens = state.lens === 'tables' ? 'tables' : 'folders';
    const narrowed = !!(state.q.trim() || P.role !== 'all' || P.only);
    const untickedMatches = narrowed ? P.matchedIds.filter(id => !shows(id)).length : 0;
    const stat = narrowed ? `<span class="pkstat" id="pkstat">${plural(P.matchedIds.length, 'match')}</span>` : '';
    const tickBtn = untickedMatches ? `<button class="pkbtn pktick" data-pktickmatches title="Add every matching field in one click">Tick ${untickedMatches}</button>` : '';
    h.innerHTML = `<div class="pkline"><span class="pktitle"><b id="pkcount">${c.n} of ${c.of}</b> fields in this project</span>${stat}<button class="pkbtn go" id="pkdone" aria-expanded="true" title="Back to the field list (Esc)">Done</button></div>${meter}` +
      `<div class="pkbar" role="toolbar" aria-label="Picker">` +
        `<button class="pkbtn${P.set === null ? ' on' : ''}" data-pkall title="Every field in the layer">All ${c.of}</button>` +
        `<button class="pkbtn" data-pkstarter title="The pieces Studio's own examples use">Starter ${STARTER.length}</button>` +
        `<button class="pkbtn" data-pkclear title="Untick everything except what's on the shelves">Clear</button>` + tickBtn +
        `<span class="pkgap"></span><span class="pkseg" role="group" aria-label="Group by"><button class="pkbtn${lens === 'folders' ? ' on' : ''}" data-pklens="folders" aria-pressed="${lens === 'folders'}">Folders</button><button class="pkbtn${lens === 'tables' ? ' on' : ''}" data-pklens="tables" aria-pressed="${lens === 'tables'}">Tables</button></span>` +
        `<button class="pkbtn pksnd" data-pksound aria-pressed="${snd}" aria-label="Picker sound" title="Sound for each tick, with a caption (remembered)">${snd ? '\u{1F50A}' : '\u{1F507}'}</button></div>` +
      `<div class="pkbar pkfilt" role="group" aria-label="Show">${[['all', 'Everything'], ['measure', ROLE_CH.measure + ' Measures'], ['dimension', ROLE_CH.dimension + ' Dimensions'], ['filter', ROLE_CH.filter + ' Filters']].map(([k, l]) => `<button class="pkbtn${P.role === k ? ' on' : ''}" data-pkrole="${k}" aria-pressed="${P.role === k}">${l}</button>`).join('')}<label class="pkonly"><input type="checkbox" data-pkonly${P.only ? ' checked' : ''}> Ticked only</label></div>` +
      `<div class="pksub">${roles}</div><div class="pkmsg${P.kind ? ' ' + P.kind : ''}" id="pkmsg" aria-hidden="true">${esc(P.last || 'Search above, tick what this project needs. / searches, Space ticks, Home/End/PgUp/PgDn jump, Esc clears.')}</div>`;
  }
  h.appendChild(CAP); // the caption survives a repaint
}

// ------------------------------------------------------------ the picker list: cached search index, ranked matches & <mark> highlights
const IDX = {n: -1, lens: '', byId: new Map(), fullGroups: null};
function ensureIndex(){
  const lens = state.lens === 'tables' ? 'tables' : 'folders';
  if (IDX.n === FIELDS.length && IDX.lens === lens && IDX.fullGroups) return;
  IDX.n = FIELDS.length; IDX.lens = lens; IDX.byId = new Map();
  for (const f of FIELDS){
    const nameL = (f.caption || f.name || '').toLowerCase();
    const rawL = (f.name || '').toLowerCase();
    const wordsN = (nameL + ' ' + rawL).split(/[\s(_/-]+/).filter(Boolean);
    const folderL = [(ENT[f.entity] || {}).name, f.entity, ...lensPathsFor(f).map(p => p.join(' '))].filter(Boolean).join(' ').toLowerCase();
    const meaningL = (f.meaning || '').toLowerCase();
    const ctxL = (CTX[f.id] || []).map(c => c.text).filter(Boolean).join(' ').toLowerCase();
    const allL = [f.id, f.name, f.caption, f.meaning, f.role, folderL, ctxL].filter(Boolean).join(' ').toLowerCase();
    IDX.byId.set(f.id, {nameL, rawL, wordsN, folderL, meaningL, ctxL, allL});
  }
  IDX.fullGroups = groupsOf(FIELDS);
}
function words(f){
  ensureIndex();
  const rec = IDX.byId.get(f.id);
  return rec ? rec.allL : [f.id, f.name, f.caption, f.meaning, f.role, (ENT[f.entity] || {}).name, f.entity, ...(CTX[f.id] || []).map(c => c.text), ...lensPathsFor(f).map(p => p.join(' '))].filter(Boolean).join(' ').toLowerCase();
}
function lensPathsFor(f){ const keep = state.lens; state.lens = 'folders'; try { return lensPaths(f); } finally { state.lens = keep; } }
const match = (f, q) => { const w = q.toLowerCase().split(/\s+/).filter(Boolean); if (!w.length) return true; const t = words(f); return w.every(x => t.includes(x)); };
function scoreField(f, ql, toks){
  if (!ql) return 0;
  const rec = IDX.byId.get(f.id); if (!rec) return 0;
  let s = 0;
  if (rec.nameL === ql || rec.rawL === ql || f.id.toLowerCase() === ql) s += RANK_W.exact_name;
  else if (rec.nameL.startsWith(ql) || rec.rawL.startsWith(ql)) s += RANK_W.prefix_name;
  for (const tok of toks){
    if (rec.nameL.includes(tok) || rec.rawL.includes(tok)){
      s += rec.wordsN.some(w => w.startsWith(tok)) ? RANK_W.word_name : RANK_W.substr_name;
    } else if (rec.folderL.includes(tok)) s += RANK_W.folder_match;
    else if (rec.meaningL.includes(tok)) s += RANK_W.meaning_match;
    else if (rec.ctxL.includes(tok)) s += RANK_W.context_match;
  }
  return s;
}
function makeHighlightRe(q){
  const toks = q.toLowerCase().split(/\s+/).filter(Boolean);
  return toks.length ? new RegExp('(' + toks.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'ig') : null;
}
function highlight(text, re){
  const raw = text || '';
  if (!re) return esc(raw);
  return raw.split(re).map((part, i) => i % 2 === 1 ? `<mark class="pkhi">${esc(part)}</mark>` : esc(part)).join('');
}
const roleOk = f => P.role === 'all' || (P.role === 'dimension' ? ['dimension', 'attribute'].includes(f.role) : f.role === P.role);
function groupsOf(list){
  const by = new Map(), lens = state.lens === 'tables' ? 'tables' : 'folders', keep = state.lens;
  state.lens = lens;
  try {
    for (const f of list) for (const p of lensPaths(f)){ const k = p.join(' / '); if (!by.has(k)) by.set(k, []); if (!by.get(k).includes(f)) by.get(k).push(f); }
  } finally { state.lens = keep; }
  return by;
}
function statusTag(f){
  if (onShelf(f.id)) return `<span class="pktag onshelf" title="On the shelves now, so it stays in the project">on shelves</span>`;
  if (P.hold.has(f.id) && !inSet(f.id)) return `<span class="pktag hold">borrowed by the replay</span>`;
  for (const r of TAG_RULES){
    if (f[r.attr] === r.match) return `<span class="pktag ${r.cls}"${r.title ? ` title="${esc(r.title)}"` : ''}>${esc(r.label)}</span>`;
  }
  return '';
}
function renderPicker(){
  const tb = $('#tree');
  ensureIndex();
  const q = state.q.trim(), ql = q.toLowerCase(), toks = ql ? ql.split(/\s+/).filter(Boolean) : [];
  const list = FIELDS.filter(f => match(f, q) && roleOk(f) && (!P.only || shows(f.id)));
  const scores = ql ? new Map(list.map(f => [f.id, scoreField(f, ql, toks)])) : null;
  if (scores) list.sort((a, b) => (scores.get(b.id) - scores.get(a.id)));
  P.matchedIds = list.map(f => f.id);
  paintHead();
  const G = groupsOf(list), full = IDX.fullGroups, hiRe = makeHighlightRe(q);
  const entries = [...G.entries()];
  if (scores){
    entries.forEach(([, fs]) => fs.sort((a, b) => scores.get(b.id) - scores.get(a.id)));
    entries.sort((a, b) => Math.max(...b[1].map(f => scores.get(f.id))) - Math.max(...a[1].map(f => scores.get(f.id))));
  }
  const html = [];
  let gi = 0;
  for (const [g, fs] of entries){
    const every = full.get(g) || fs, on = every.filter(f => shows(f.id)).length;
    html.push(`<div class="pkgrp" data-g="${esc(g)}" role="group" aria-label="${esc(g)}"><label class="pkgh"><input type="checkbox" data-pkgroup="${gi}"${on === every.length ? ' checked' : ''} aria-label="Select all in ${esc(g)}"><span class="pkgn">${esc(g)}</span><span class="pkn">${on} of ${every.length}</span></label>`);
    for (const f of fs){
      const sel = shows(f.id), cls = ['pkrow', sel ? 'on' : '', onShelf(f.id) ? 'pk-onshelf' : ''].join(' ');
      html.push(`<label class="${cls}" data-id="${f.id}" data-role="${f.role}" title="${esc(f.meaning || '')}"><input type="checkbox" data-pk="${f.id}"${sel ? ' checked' : ''}><span class="role r-${f.role}">${ROLE_CH[f.role]}</span><span class="pknm">${highlight(f.caption || f.name, hiRe)}</span>${statusTag(f)}<span class="pkm">${esc(f.meaning || '')}</span></label>`);
    }
    html.push('</div>'); gi++;
  }
  P.groups = entries.map(([g]) => (full.get(g) || []).map(f => f.id));
  tb.className = 'treebody picking';
  const narrowed = P.role !== 'all' || P.only;
  tb.innerHTML = html.join('') || `<div class="hint pkempty">${q ? `No field in the layer matches “${esc(q)}”${narrowed ? ' with these filters' : ''}. Try a meaning, like “cost” or “held”.` : 'No field shows with these filters.'}<span class="pkempty-acts">${q ? '<button type="button" class="chipbtn" data-pkclearq>Clear the search</button>' : ''}${narrowed ? '<button type="button" class="chipbtn" data-pkwhole>Show the whole layer</button>' : ''}</span></div>`;
  $$('#tree input[data-pkgroup]').forEach(i => { const g = P.groups[+i.dataset.pkgroup], on = g.filter(shows).length; i.indeterminate = on > 0 && on < g.length; });
}
// update ticks and counts in place, so focus stays on the row being ticked
function refresh(){
  if (!P.open){ paintHead(); return void (state.tab === 'build' ? renderAll() : renderTree()); }
  paintHead();
  $$('#tree .pkrow').forEach(r => { const id = r.dataset.id, sel = shows(id), i = r.querySelector('input'); i.checked = sel; r.classList.toggle('on', sel); r.classList.toggle('pk-onshelf', onShelf(id)); const t = r.querySelector('.pktag'); const nt = statusTag(FB[id]); if (t) t.outerHTML = nt || ''; else if (nt) r.querySelector('.pknm').insertAdjacentHTML('afterend', nt); });
  $$('#tree .pkgrp').forEach((gEl, k) => { const g = P.groups[k] || [], on = g.filter(shows).length, i = gEl.querySelector('input[data-pkgroup]'); i.checked = on === g.length; i.indeterminate = on > 0 && on < g.length; gEl.querySelector('.pkn').textContent = `${on} of ${g.length}`; });
}

// field-list wrapper: the picker draws in its place while open; otherwise the list (already narrowed by inProject in the
// page) gets a line for matches that are in the layer but not in the project
const baseTree = renderTree;
renderTree = function(){
  if (P.open) return renderPicker();
  baseTree.apply(this, arguments); paintHead();
  const q = state.q.trim();
  if (q){
    const hid = FIELDS.filter(f => !shows(f.id) && match(f, q));
    const b = hid.length ? `<button class="pkmore" data-pkfind title="${esc(hid.map(f => f.name).join(', '))}">${plural(hid.length, 'more match')} in the full layer · show them</button>` : '';
    if (b){ const t = $('#tree'); if (t.querySelector('.hint')) t.innerHTML = ''; t.insertAdjacentHTML('beforeend', b); }
  }
};

// ------------------------------------------------------------ open and close
const Q = $('#q'), PH0 = Q.placeholder;
function open(quiet){
  if (P.open) return; P.open = true; document.body.classList.add('picking');
  Q.placeholder = `Search all ${FIELDS.length} fields…`;
  Q.setAttribute('aria-controls', 'tree');
  renderPicker(); $('#tree').scrollTop = 0;
  if (!quiet){ tell(`Choosing pieces from the whole layer. ${headline()}.`); cue('open'); }
}
function close(quiet){
  if (!P.open) return; P.open = false; document.body.classList.remove('picking');
  Q.placeholder = PH0; if (P.busy) renderTree(); else renderAll(); // a replay renders the board itself
  if (!quiet){ tell(`${headline()}. Build offers these pieces.`); cue('close'); }
}

// ------------------------------------------------------------ the header, list and keyboard
const head = document.createElement('div'); head.id = 'pickhead'; head.className = 'pickhead';
const sr = document.createElement('div'); sr.id = 'pksr'; sr.className = 'pksr'; sr.setAttribute('aria-live', 'polite');
$('#tree').before(head); head.after(sr);
head.addEventListener('click', e => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.id === 'pkopen'){ open(); Q.focus(); return; }
  if (t.id === 'pkdone'){ close(); $('#pkopen') && $('#pkopen').focus(); return; }
  if (t.hasAttribute('data-pkall')) return all();
  if (t.hasAttribute('data-pkstarter')) return starter();
  if (t.hasAttribute('data-pkclear')) return clear();
  if (t.hasAttribute('data-pktickmatches')) return setMany(P.matchedIds.filter(id => !shows(id)), true, 'search matches');
  if (t.hasAttribute('data-pksound')) return setSound(!soundOn());
  if (t.dataset.pkrole){ P.role = t.dataset.pkrole; renderPicker(); tell(`Showing ${t.textContent.replace(/^\S+ /, '').toLowerCase()}.`); return; }
  if (t.dataset.pklens){ const b = $(`#lens button[data-l="${t.dataset.pklens}"]`); if (b) b.click(); else { state.lens = t.dataset.pklens; renderTree(); } tell(`Grouped by ${t.dataset.pklens}.`); return; }
});
head.addEventListener('change', e => { if (e.target.hasAttribute('data-pkonly')){ P.only = e.target.checked; renderPicker(); tell(P.only ? 'Showing ticked pieces only.' : 'Showing the whole layer.'); } });
$('#tree').addEventListener('change', e => {
  if (!P.open) return;
  const i = e.target;
  if (i.dataset.pk) return void toggle(i.dataset.pk, i.checked);
  if (i.dataset.pkgroup != null){ const g = P.groups[+i.dataset.pkgroup] || [], name = i.closest('.pkgrp').dataset.g; setMany(g, i.checked, name); pulse(i.closest('.pkgrp'), 'pk-pulse'); }
});
$('#tree').addEventListener('click', e => {
  const m = e.target.closest('[data-pkfind]'); if (m){ open(); Q.focus(); return; }
  if (!P.open) return;
  if (e.target.closest('[data-pkclearq]')){ clearQ(); return; }
  if (e.target.closest('[data-pkwhole]')){ P.role = 'all'; P.only = false; renderPicker(); paintHead(); Q.focus(); tell('Showing the whole layer.'); }
});
// clearing the search keeps the picker open: Esc backs out one step at a time, like a game menu
function clearQ(){ state.q = ''; Q.value = ''; renderPicker(); Q.focus(); tell('Search cleared. Esc again is done.'); }
const boxes = () => $$('#tree .pkrow input, #tree .pkgh input').filter(x => x.offsetParent);
$('#tree').addEventListener('keydown', e => {
  if (!P.open || !e.target.matches('input[type=checkbox]')) return;
  const L = boxes(), i = L.indexOf(e.target);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); const n = L[i + (e.key === 'ArrowDown' ? 1 : -1)]; if (n) n.focus(); else if (e.key === 'ArrowUp') Q.focus(); }
  else if (e.key === 'Home'){ e.preventDefault(); L[0] && L[0].focus(); }
  else if (e.key === 'End'){ e.preventDefault(); L[L.length - 1] && L[L.length - 1].focus(); }
  else if (e.key === 'PageDown' || e.key === 'PageUp'){ e.preventDefault(); const step = e.key === 'PageDown' ? 8 : -8; const n = L[Math.max(0, Math.min(L.length - 1, i + step))]; n && n.focus(); }
  if (e.key === 'Enter'){ e.preventDefault(); e.target.click(); }
});
Q.addEventListener('keydown', e => {
  if (!P.open) return;
  if (e.key === 'ArrowDown'){ const b = $$('#tree .pkrow input')[0]; if (b){ e.preventDefault(); e.stopImmediatePropagation(); b.focus(); } }
  if (e.key === 'Enter'){ const r = $('#tree .pkrow'); if (r){ e.preventDefault(); e.stopImmediatePropagation(); toggle(r.dataset.id, !shows(r.dataset.id)); } else tell('Nothing in the layer matches that.', 'kept'); }
}, true);
// / searches the layer while the picker is open (otherwise it opens the command palette, as before); Escape is Done
document.addEventListener('keydown', e => {
  if (!P.open) return;
  const typing = /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '') && !(document.activeElement.type === 'checkbox');
  if (e.key === '/' && !typing){ e.preventDefault(); e.stopImmediatePropagation(); Q.focus(); Q.select(); tell('Search the whole layer.'); return; }
  if (e.key === 'Escape' && !$('#cmdk.on')){ e.preventDefault(); if (state.q.trim()) return void clearQ(); close(); $('#pkopen') && $('#pkopen').focus(); }
}, true);
const qInput = () => { if (P.open){ const n = $$('#tree .pkrow').length; tell(state.q.trim() ? `${plural(n, 'match')} in the layer for “${state.q.trim()}”.` : 'The whole layer.'); } };
Q.addEventListener('input', qInput);

// ------------------------------------------------------------ the command palette: the rest of the layer, one Enter away
function commands(){
  const out = [{k: 'Pick', t: 'Choose project pieces…', d: headline(), run: () => { if (state.tab !== 'build') switchTab('build'); open(); Q.focus(); }}];
  if (P.set !== null) out.push({k: 'Pick', t: `Use the whole layer (all ${FIELDS.length} fields)`, run: () => all()});
  out.push({k: 'Pick', t: `Starter set (${STARTER.length} pieces the examples use)`, run: () => starter()});
  FIELDS.filter(f => !shows(f.id)).forEach(f => out.push({k: 'Pick', t: `Add ${f.name} to the project`, d: `${f.role} · in the full layer`, run: () => { toggle(f.id, true); toast(`${f.name} is in the project. ${headline()}.`); }}));
  return out;
}

// ------------------------------------------------------------ replays: show the pieces found and ticked before they snap in
// opts: {wait(ms) -> promise, keep: add to the saved set (an AI build) or only borrow until release() (a replay), stopped()}
async function rehearse(list, opts){
  opts = opts || {}; const wait = opts.wait || (ms => new Promise(r => setTimeout(r, ms))), stopped = opts.stopped || (() => false);
  list = [...new Set(list)].filter(id => FB[id]); if (!list.length || P.busy) return {added: []};
  if (state.tab !== 'build') return {added: list.filter(id => { if (inSet(id)) return false; if (opts.keep) choose(id, true); else P.hold.add(id); return true; })};
  P.busy = true; const wasOpen = P.open, q0 = state.q, added = [];
  document.body.classList.add('pk-rehearse');
  try {
    open(true); tell(`Picking ${plural(list.length, 'piece')} from the layer of ${FIELDS.length}.`); cue('open');
    for (const id of list){
      if (stopped()) break;
      const nm = nameOf(id);
      if (reduced()){ state.q = Q.value = nm; }
      else for (let k = 1; k <= nm.length; k++){ state.q = Q.value = nm.slice(0, k); if (k === nm.length || k % 3 === 0){ renderPicker(); await wait(28); } }
      renderPicker();
      const row = $(`#tree .pkrow[data-id="${id}"]`); row && row.classList.add('pk-hot');
      await wait(reduced() ? 40 : 160);
      if (!inSet(id)){ if (opts.keep) choose(id, true); else P.hold.add(id); added.push(id); }
      if (opts.keep) save();
      refresh(); cue('tick'); const r2 = $(`#tree .pkrow[data-id="${id}"]`); r2 && (r2.classList.add('pk-hot'), pulse(r2, 'pk-pulse'));
      tell(`${added.includes(id) ? 'Ticked' : 'Already in the project:'} ${nm}. ${headline()}.`, 'add');
      await wait(reduced() ? 40 : 240);
    }
  } finally {
    state.q = Q.value = q0;
    if (!wasOpen) close(true); else renderPicker();
    document.body.classList.remove('pk-rehearse'); P.busy = false;
    const msg = added.length ? `Picked ${added.map(nameOf).join(', ')} from the full layer${opts.keep ? '' : ' for this replay'}. ${headline()}.` : `Every piece it uses is already in the project. ${headline()}.`;
    tell(msg, 'add'); paintHead();
  }
  return {added};
}
function release(){ if (!P.hold.size) return; P.hold.clear(); refresh(); }

window.PICKER = {shows, inSet, inUse, open, close, toggle, setMany, all, starter, clear, commands, rehearse, release, counts, headline, setSound, refresh,
  get chosen(){ return P.set === null ? null : [...P.set]; }, get isOpen(){ return P.open; }, get last(){ return P.last; }, get lastCaption(){ return P.lastCaption; },
  get held(){ return [...P.hold]; }, STARTER: STARTER.slice(), loaded: P0, KEY};
renderTree();
})();
