// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Snap: Studio's Build shelves as one sentence of pieces that snap together ("Show … by … only … as …").
// The shape of a piece is drawn from the model, not decoration: a measure's tabs are the facts it needs, a dimension's
// sockets are the facts it reaches (the join graph in DIM), a filter's sockets are the facts it applies to. A piece fits
// when every tab finds a socket, which is exactly Studio's existing dimOK() rule, so the picture and the refusal can't
// disagree. The "by" plate between measures and dimensions shows the stitch for the whole view.
//
// It runs after app.html's script and uses its globals (state, FB, DIM, MEAS, FILT, factsOf, dimOK, whyNot, renderAll,
// renderBuild, chipHTML, addToCanvas, REFS, PAIRS, VIZ_META, profile, toast). Nothing here computes a number: the store,
// the planner and the chart engine are untouched, and the classic shelves stay one click away.
(function(){
'use strict';
if (typeof state === 'undefined' || !document.querySelector('.shelves')) return;

const FACTS = [['member_month','Members','member months'], ['claim_event','Claims','settled claims'], ['claim_held','Held','held chains'], ['intake','Intake','raw intake rows']];
const FNAME = Object.fromEntries(FACTS.map(([k,,n]) => [k, n]));
const SLOT_Y = [7, 15.5, 24, 32.5];
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const store = {get(k){ try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v){ try { localStorage.setItem(k, v); } catch (e) {} }};
const SNAP = window.SNAP = {on:true, sound: store.get('derpy-snap-sound')==='on', fresh:null, drag:null, busy:false};
const board = $('.shelves');
board.classList.add('snapboard');

// ------------------------------------------------------------ what a piece needs, reaches, and whether it fits now
const home = id => { const f = FB[id]; return !f ? null : f.role==='measure' ? 'vals' : f.role==='filter' ? 'filters' : 'rows'; };
const kindOf = id => ({vals:'meas', rows:'dim', filters:'filt'})[home(id)];
function teethOf(id){
  const k = kindOf(id);
  if (k==='meas') return MEAS[id] ? factsOf(id) : [];
  if (k==='filt') return (FILT[id] || {}).applies || [];
  return Object.keys(DIM[id] || {});
}
const nameOf = id => FB[id] ? (FB[id].caption || FB[id].name) : id;
// SNAP.fit(id) -> {ok, why, clashes:[ids on the board it can't sit with], missing:{clashId:[facts]}, swapTo, alt, dup}
function fit(id, from){
  const f = FB[id]; if (!f) return {ok:false, why:'Not a field in this dictionary.'};
  const sh = home(id);
  if (from!=='board' && state[sh].includes(id)) return {ok:true, dup:true, why:`${nameOf(id)} is already in the sentence.`};
  if (f.status==='deprecated') return {ok:false, why:`${f.name} is retired.${(CTX[id]||[])[0] ? ' ' + CTX[id][0].text : ''}`, swapTo:f.deprecated_by};
  if (f.status==='not_built') return {ok:false, why:`${f.name} is designed but not built in this draft${f.came_from ? ' (' + f.came_from + ')' : ''}.`};
  if (f.sensitivity==='restricted') return {ok:false, why:`${f.name} is restricted: the read layer refuses it without authorization.`, alt: FB.age_band && id!=='age_band' ? 'age_band' : null};
  const missing = {};
  if (sh==='vals' && MEAS[id]){
    const cl = state.rows.filter(d => DIM[d] && !dimOK(d, id));
    cl.forEach(d => missing[d] = factsOf(id).filter(x => !DIM[d][x]));
    if (cl.length) return {ok:false, why:whyNot(cl[0], id), clashes:cl, missing};
  }
  if (sh==='rows' && DIM[id]){
    const cl = state.vals.filter(m => MEAS[m] && !dimOK(id, m));
    cl.forEach(m => missing[m] = factsOf(m).filter(x => !DIM[id][x]));
    if (cl.length) return {ok:false, why:whyNot(id, cl[0]), clashes:cl, missing};
  }
  return {ok:true};
}
SNAP.fit = fit; SNAP.teethOf = teethOf;

// ------------------------------------------------------------ drawing: teeth on each piece, the plate, the chart piece
function keySVG(id){
  const k = kindOf(id), have = new Set(teethOf(id));
  const onBoard = [...state.rows, ...state.vals, ...state.filters].includes(id);
  const parts = FACTS.map(([f], i) => {
    const y = SLOT_Y[i];
    // on the board a tooth also says whether it is plugged in: a tab locks when every dimension reaches its fact,
    // a socket fills when some measure here reads its fact
    const miss = state.rows.some(d => DIM[d] && !DIM[d][f]), lock = onBoard && state.rows.some(d => DIM[d]) && !miss;
    const plug = onBoard && state.vals.some(m => MEAS[m] && factsOf(m).includes(f));
    if (k==='meas') return have.has(f) ? `<path class="t need${!onBoard ? '' : miss ? ' clash' : lock ? ' lock' : ''}" data-f="${f}" d="M0,${y-4.4} A4.4,4.4 0 0 1 0,${y+4.4} Z"/>` : '';
    return have.has(f) ? `<path class="s reach${plug && k==='dim' ? ' plug' : ''}" data-f="${f}" d="M0.5,${y-4.4} A4.4,4.4 0 0 1 0.5,${y+4.4}"/>` : `<rect class="s miss" data-f="${f}" x="1" y="${y-.6}" width="2.4" height="1.2"/>`;
  }).join('');
  const what = k==='meas' ? 'needs' : k==='filt' ? 'applies to' : 'reaches';
  const list = [...have].map(f => FNAME[f]).join(', ') || 'no fact in this draft';
  return `<svg class="teeth" viewBox="0 0 10 40" aria-hidden="true"><title>${esc(nameOf(id))} ${what}: ${esc(list)}</title>${parts}</svg>`;
}
const baseChip = chipHTML;
chipHTML = function(id, shelf){
  const h = baseChip(id, shelf);
  if (!SNAP.on) return h;
  const k = kindOf(id), f = FB[id];
  const what = k==='meas' ? 'measure' : k==='filt' ? 'filter' : 'dimension';
  const teeth = teethOf(id).map(x => FNAME[x]).join(', ') || 'nothing yet';
  const aria = `${nameOf(id)}, ${what}, ${k==='meas' ? 'needs' : 'reaches'} ${teeth}. Delete removes it, Alt and an arrow key moves it.`;
  return h.replace('<span class="chip', `<span draggable="true" tabindex="0" role="button" aria-label="${esc(aria)}" data-kind="${k}" class="chip`)
          .replace(/<\/span>$/, keySVG(id) + '</span>');
};

function plateRows(){
  return FACTS.map(([f, short, long]) => {
    const need = state.vals.filter(m => MEAS[m] && factsOf(m).includes(f));
    const miss = state.rows.filter(d => DIM[d] && !DIM[d][f]);
    const st = !need.length ? 'idle' : miss.length ? 'clash' : state.rows.length ? 'lock' : 'need';
    const tip = !need.length ? `No measure here reads ${long}.` :
      `${need.map(nameOf).join(', ')} ${need.length>1?'read':'reads'} ${long}. ` + (miss.length ? `${miss.map(nameOf).join(', ')} ${miss.length>1?'have':'has'} no path to them, so they're refused rather than repeated.` : state.rows.length ? `Every dimension here reaches them.` : 'Add a dimension to split them.');
    return {f, short, st, tip, miss};
  });
}
function renderPlate(click){
  let el = $('#snapplate');
  if (!el){ el = document.createElement('div'); el.id = 'snapplate'; el.className = 'snapplate'; board.insertBefore(el, $('.shelf[data-shelf="rows"]')); }
  const P = plateRows(), any = P.some(p => p.st!=='idle');
  el.setAttribute('role', 'img');
  el.setAttribute('aria-label', 'Facts this view stitches together: ' + (any ? P.filter(p => p.st!=='idle').map(p => `${FNAME[p.f]} ${p.st==='lock' ? 'locked in' : p.st==='clash' ? 'refused by ' + p.miss.map(nameOf).join(', ') : 'waiting for a dimension'}`).join('; ') : 'none yet'));
  el.innerHTML = `<div class="ph" title="Each row is a fact table. A tab on the left means a measure needs it; a filled socket on the right means every dimension reaches it.">facts it stitches</div>` +
    P.map(p => `<div class="pr ${p.st}" data-f="${p.f}" title="${esc(p.tip)}"><svg viewBox="0 0 30 11" aria-hidden="true"><line class="ln" x1="7" y1="5.5" x2="23" y2="5.5"/><circle class="bt" cx="4" cy="5.5" r="3.4"/><circle class="sk" cx="26" cy="5.5" r="3.4"/></svg><span>${p.short}${p.st==='clash' ? ' · ' + esc(p.miss.map(nameOf).join(', ')) + ' can’t reach' : ''}</span></div>`).join('');
  if (click && !reduced()){ el.classList.remove('click'); void el.offsetWidth; el.classList.add('click'); }
}
function ensureAs(){
  if ($('#snapas')) return;
  const s = document.createElement('div'); s.className = 'shelf snapas'; s.id = 'snapas'; s.dataset.shelf = 'viz';
  s.innerHTML = '<h4><span class="kw">as</span><span class="cl">chart</span></h4><div class="chips" id="sh-viz"></div>';
  board.appendChild(s);
}
function renderAs(fresh){
  ensureAs();
  const cur = state.viz, card = $(`#vizbar .vcard[data-viz="${cur}"]`), sug = $('#vizbar .vcard.sug');
  const th = card ? card.querySelector('.th').innerHTML : '';
  let h = `<button class="vpiece${fresh ? ' snapin' : ''}" data-snapviz="${cur}" title="The view at the end of the sentence. Click to pick another below, or drag one up here.">${th ? `<span class="th">${th}</span>` : ''}${esc((VIZ_META[cur]||[cur])[0])}</button>`;
  if (sug && sug.dataset.viz!==cur){ const t2 = sug.querySelector('.th').innerHTML; h += `<button class="vpiece ghostp" data-snapviz-try="${sug.dataset.viz}" title="Suggested from what the fields mean. Click to snap it in.">${t2 ? `<span class="th">${t2}</span>` : ''}${esc((VIZ_META[sug.dataset.viz]||[sug.dataset.viz])[0])}?</button>`; }
  $('#sh-viz').innerHTML = h;
  $$('#vizbar .vcard').forEach(b => b.setAttribute('draggable', 'true'));
}
// "fits next": a short, honest list of pieces that would snap in now, from the dictionary's own pairings and references
function nextFor(sh){
  const on = new Set([...state.rows, ...state.vals, ...state.filters]);
  const ok = id => !on.has(id) && FB[id] && FB[id].status==='built' && FB[id].approval==='approved' && FB[id].sensitivity!=='restricted' && home(id)===sh && fit(id).ok;
  const byRefs = (a, b) => (REFS[b]||0) - (REFS[a]||0);
  if (sh==='rows'){
    if (state.rows.length >= 3 || !state.vals.length) return [];
    const needs = PAIRS.filter(p => p.kind==='needs' && state.vals.includes(p.from)).map(p => p.to).filter(ok);
    const rest = Object.keys(DIM).filter(id => ok(id) && FB[id].role==='dimension').sort(byRefs);
    return [...new Set([...needs, ...rest])].slice(0, 2);
  }
  if (sh==='vals'){
    if (state.vals.length >= 4) return [];
    return Object.keys(MEAS).filter(ok).sort(byRefs).slice(0, state.vals.length ? 1 : 2);
  }
  if (sh==='filters'){
    if (state.filters.length >= 2 || !state.vals.length) return [];
    return Object.keys(FILT).filter(ok).slice(0, 1);
  }
  return [];
}
function renderNext(){
  ['vals','rows','filters'].forEach(sh => {
    const shelf = $(`.shelf[data-shelf="${sh}"]`); if (!shelf) return;
    // inside the rail, at its open end, so the next piece is offered exactly where it would land
    let el = shelf.querySelector('.snapnext');
    if (!el){ el = document.createElement('span'); el.className = 'snapnext'; }
    shelf.querySelector('.chips').appendChild(el);
    const ids = nextFor(sh);
    el.innerHTML = ids.length ? `<span class="lab">fits next</span>` + ids.map(id => `<button data-snapadd="${id}" title="${esc(FB[id].meaning || '')}">+ ${esc(nameOf(id))}</button>`).join('') : '';
  });
}

// ------------------------------------------------------------ after every Build render
const baseRender = renderBuild;
renderBuild = function(){
  if (typeof syncMode==='function' && $('#snapmode')) syncMode(); // the fidelity picker re-renders Build only
  baseRender.apply(this, arguments);
  if (!SNAP.on) return;
  const fresh = SNAP.fresh; SNAP.fresh = null;
  renderPlate(!!fresh && fresh!=='__viz');
  renderAs(fresh==='__viz');
  renderNext();
  if (fresh && fresh!=='__viz'){
    const c = $(`#buildpane .shelves .chip[data-id="${fresh}"]`);
    if (c && !reduced()) c.classList.add('snapin');
    if (SNAP.refocus && c) c.focus();
  }
  SNAP.refocus = false;
};

// ------------------------------------------------------------ feedback: sound (off by default), live region, forecast
let AC = null;
function tick(ok){
  if (!SNAP.sound) return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    const o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime;
    o.type = ok ? 'triangle' : 'sawtooth'; o.frequency.setValueAtTime(ok ? 1320 : 150, t); if (ok) o.frequency.exponentialRampToValueAtTime(660, t + .05);
    g.gain.setValueAtTime(ok ? .09 : .05, t); g.gain.exponentialRampToValueAtTime(.0001, t + (ok ? .08 : .18));
    o.connect(g).connect(AC.destination); o.start(t); o.stop(t + .2);
  } catch (e) {}
}
const sr = document.createElement('div'); sr.className = 'snapsr'; sr.setAttribute('aria-live', 'polite'); board.appendChild(sr);
const say = t => { sr.textContent = ''; setTimeout(() => sr.textContent = t, 30); };
const cast = document.createElement('div'); cast.className = 'snapcast'; cast.setAttribute('aria-hidden', 'true'); board.appendChild(cast);
const distinct = id => (profile().fields[id] || {}).distinct || 1;
function forecast(id, F){
  if (F.dup) return `${esc(nameOf(id))} is already in the sentence`;
  if (!F.ok) return `<b>Won’t fit</b> · ${esc(F.clashes ? F.clashes.map(nameOf).join(', ') + ' can’t sit with it' : F.why.split('.')[0])}`;
  const sh = home(id);
  const dims = sh==='rows' && !state.rows.includes(id) ? [...state.rows, id] : state.rows;
  const cells = dims.filter(d => DIM[d]).reduce((a, d) => a * distinct(d), 1);
  const nm = dims.filter(d => DIM[d]).map(distinct).join(' × ');
  if (sh==='rows') return `<b>Snaps in</b> · ${nm} = ${fmtN.format(cells)} cells${state.vals.length ? ' for ' + state.vals.length + ' measure' + (state.vals.length>1?'s':'') : ''}`;
  if (sh==='vals') return `<b>Snaps in</b> · needs ${teethOf(id).map(f => FNAME[f]).join(' and ')}${state.rows.length ? ', and every dimension here reaches ' + (teethOf(id).length>1 ? 'them' : 'it') : ''}`;
  const skip = (window.__lastQ ? window.__lastQ.facts : []).filter(x => !teethOf(id).includes(x));
  return `<b>Snaps in</b> · filters ${teethOf(id).filter(x => !window.__lastQ || window.__lastQ.facts.includes(x)).map(f => FNAME[f]).join(' and ') || 'nothing on the board yet'}${skip.length ? '; leaves ' + skip.map(f => FNAME[f]).join(', ') + ' as they are' : ''}`;
}

// ------------------------------------------------------------ dragging (HTML drag and drop, so the tree's own folder dragging keeps working)
let gap = null;
function dragImage(id){
  const f = FB[id], el = document.createElement('div'); el.className = 'snapdragimg';
  el.innerHTML = `<span class="role r-${f.role}">${ROLE_CH[f.role]}</span>${esc(nameOf(id))}`;
  document.body.appendChild(el); setTimeout(() => el.remove(), 0); return el;
}
function begin(id, from, e){
  if (!FB[id]) return;
  const F = fit(id, from);
  SNAP.drag = {id, from, fit:F, idx:null, shelf:home(id)};
  try { e.dataTransfer.setData('text/plain', id); e.dataTransfer.effectAllowed = 'copyMove'; e.dataTransfer.setDragImage(dragImage(id), 14, 17); } catch (err) {}
  board.classList.add('dragging');
  const t = $(`.shelf[data-shelf="${home(id)}"]`); t && t.classList.add('target', F.ok && !F.dup ? 'fits' : F.dup && from!=='board' ? 'fits' : 'locked');
  (F.clashes || []).forEach(c => { const ch = $(`#buildpane .shelves .chip[data-id="${c}"]`); if (!ch) return; ch.classList.add('clash'); (F.missing[c] || []).forEach(x => ch.querySelectorAll(`.teeth [data-f="${x}"]`).forEach(s => s.classList.add('x'))); });
  if (F.clashes){ const need = new Set(Object.values(F.missing).flat()); $$('#snapplate .pr').forEach(r => need.has(r.dataset.f) && r.classList.add('flash')); }
  cast.innerHTML = forecast(id, F); cast.classList.toggle('no', !F.ok); cast.classList.add('on');
  if (from==='board') setTimeout(() => { const ch = $(`#buildpane .shelves .chip[data-id="${id}"]`); ch && ch.classList.add('lifted'); }, 0);
}
function cleanup(){
  SNAP.drag = null; board.classList.remove('dragging');
  $$('.snapboard .shelf').forEach(s => s.classList.remove('target','fits','locked','over'));
  $$('#buildpane .chip.clash,#buildpane .chip.lifted').forEach(c => c.classList.remove('clash','lifted'));
  $$('#buildpane .teeth .x').forEach(s => s.classList.remove('x'));
  $$('#snapplate .pr.flash').forEach(r => r.classList.remove('flash'));
  cast.classList.remove('on'); if (gap){ gap.remove(); gap = null; }
}
function indexAt(chipsEl, x, y, skip){
  const list = [...chipsEl.querySelectorAll('.chip')].filter(c => c.dataset.id!==skip);
  for (let i = 0; i < list.length; i++){ const r = list[i].getBoundingClientRect(); if (y < r.top || (y <= r.bottom && x < r.left + r.width/2)) return {i, before:list[i]}; }
  return {i:list.length, before:null};
}
function over(e){
  const D = SNAP.drag; if (!D) return;
  e.preventDefault();
  try { e.dataTransfer.dropEffect = D.from==='board' ? 'move' : 'copy'; } catch (err) {}
  if (D.from==='viz') { $('#snapas').classList.add('over'); return; }
  const t = $(`.shelf[data-shelf="${D.shelf}"]`); if (!t) return;
  t.classList.add('over');
  if (!D.fit.ok || (D.fit.dup && D.from!=='board')) return;
  const chips = t.querySelector('.chips');
  const inside = e.target.closest && e.target.closest('.shelf')===t;
  const at = inside ? indexAt(chips, e.clientX, e.clientY, D.from==='board' ? D.id : null) : {i:null, before:null};
  if (at.i===D.idx && gap) return;
  D.idx = at.i;
  if (!gap){ gap = document.createElement('span'); gap.className = 'gap'; }
  chips.insertBefore(gap, at.before || chips.querySelector(':scope > .snapnext'));
  chips.querySelector(':scope > .hint') && (chips.querySelector(':scope > .hint').style.display = 'none');
  requestAnimationFrame(() => gap && gap.classList.add('open'));
}
function snapIn(id, idx){
  const sh = home(id), arr = state[sh].filter(x => x!==id);
  arr.splice(idx==null ? arr.length : Math.min(idx, arr.length), 0, id);
  state[sh] = arr; state.sel = id; SNAP.fresh = id;
  renderAll(); tick(true);
  say(`${nameOf(id)} snapped in. ${sentence()}`);
}
function refuse(id, F, x, y){
  tick(false);
  const pane = $('#buildpane'), host = pane.getBoundingClientRect();
  $$('.snappop').forEach(p => p.remove());
  const pop = document.createElement('div'); pop.className = 'snappop'; pop.setAttribute('role', 'alertdialog'); pop.setAttribute('aria-label', 'This piece won’t fit');
  const acts = [];
  if (F.clashes) acts.push(`<button class="go" data-snapswap="${id}">Swap: take out ${esc(F.clashes.map(nameOf).join(', '))}, snap in ${esc(nameOf(id))}</button>`);
  if (F.swapTo && FB[F.swapTo]) acts.push(`<button class="go" data-snapuse="${F.swapTo}">Use ${esc(nameOf(F.swapTo))} instead</button>`);
  if (F.alt && FB[F.alt]) acts.push(`<button class="go" data-snapuse="${F.alt}">Use ${esc(nameOf(F.alt))} instead</button>`);
  acts.push('<button data-snapclose>Leave it out</button>');
  pop.innerHTML = `<b>⛔ ${esc(nameOf(id))} won’t fit${F.clashes ? ' with ' + esc(F.clashes.map(nameOf).join(', ')) : ''}</b>${esc(F.why)}<div class="acts">${acts.join('')}</div>`;
  pane.appendChild(pop);
  const w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(host.width - w - 8, x - host.left - w/2)) + 'px';
  pop.style.top = (y - host.top + pane.scrollTop + 14) + 'px';
  pop.querySelector('button').focus();
  say(`${nameOf(id)} won't fit. ${F.why}`);
  (F.clashes || []).forEach(c => { const ch = $(`#buildpane .shelves .chip[data-id="${c}"]`); if (ch && !reduced()){ ch.classList.remove('clash'); void ch.offsetWidth; ch.classList.add('clash'); setTimeout(() => ch.classList.remove('clash'), 900); } });
}
function drop(e){
  const D = SNAP.drag; if (!D) return;
  e.preventDefault(); e.stopPropagation();
  const {id, fit:F} = D, idx = D.idx, x = e.clientX, y = e.clientY;
  cleanup();
  if (D.from==='viz') return snapViz(id, x, y);
  if (F.dup && D.from!=='board'){ const c = $(`#buildpane .shelves .chip[data-id="${id}"]`); c && c.classList.add('snapin'); toast(F.why); return; }
  if (!F.ok) return refuse(id, F, x, y);
  snapIn(id, idx);
}
function snapViz(v, x, y){
  const card = $(`#vizbar .vcard[data-viz="${v}"]`); if (!card) return;
  if (card.getAttribute('aria-disabled')==='true'){ const why = (card.title || '').split(': ').slice(1).join(': ') || 'This view would mislead with these pieces.'; return refuse(v, {ok:false, why}, x, y); }
  state.viz = v; SNAP.fresh = '__viz'; renderAll(); tick(true); say(`Shown as ${(VIZ_META[v]||[v])[0]}.`);
}
function sentence(){
  const n = a => a.map(nameOf).join(', ');
  return `Show ${n(state.vals) || 'nothing yet'}${state.rows.length ? ' by ' + n(state.rows) : ''}${state.filters.length ? ', only ' + n(state.filters) : ''}, as ${(VIZ_META[state.viz]||[state.viz])[0]}.`;
}
SNAP.sentence = sentence;

// tree and vizbar are the sources; the board is the target; anywhere else is the bin for pieces lifted off the board
$('#tree').addEventListener('dragstart', e => { if (!SNAP.on) return; const o = e.target.closest('.obj'); if (o) begin(o.dataset.id, 'tree', e); });
board.addEventListener('dragstart', e => { if (!SNAP.on) return; const c = e.target.closest('.chip'); if (c) begin(c.dataset.id, 'board', e); });
$('#vizbar').addEventListener('dragstart', e => { if (!SNAP.on) return; const b = e.target.closest('.vcard'); if (!b) return; SNAP.drag = {id:b.dataset.viz, from:'viz', fit:{ok:true}}; try { e.dataTransfer.setData('text/plain', b.dataset.viz); } catch (err) {} board.classList.add('dragging'); $('#snapas').classList.add('target','fits'); cast.innerHTML = b.getAttribute('aria-disabled')==='true' ? `<b>Won’t fit</b> · ${esc((b.title||'').split(': ').slice(1).join(': '))}` : `<b>Snaps in</b> · show it as ${esc(b.textContent.replace('suggested','').trim())}`; cast.classList.toggle('no', b.getAttribute('aria-disabled')==='true'); cast.classList.add('on'); });
board.addEventListener('dragover', over);
board.addEventListener('dragleave', e => { if (!board.contains(e.relatedTarget)){ $$('.snapboard .shelf').forEach(s => s.classList.remove('over')); if (gap){ gap.remove(); gap = null; } if (SNAP.drag) SNAP.drag.idx = null; } });
board.addEventListener('drop', drop);
document.addEventListener('dragover', e => { if (SNAP.drag && SNAP.drag.from==='board' && !board.contains(e.target)) e.preventDefault(); });
document.addEventListener('drop', e => {
  const D = SNAP.drag; if (!D || D.from!=='board' || board.contains(e.target)) return;
  e.preventDefault(); cleanup();
  const p = document.createElement('div'); p.className = 'snappoof'; p.textContent = nameOf(D.id); p.style.left = e.clientX - 30 + 'px'; p.style.top = e.clientY - 14 + 'px'; document.body.appendChild(p); setTimeout(() => p.remove(), 500);
  state[D.shelf] = state[D.shelf].filter(x => x!==D.id); renderAll(); say(`${nameOf(D.id)} taken out. ${sentence()}`);
});
document.addEventListener('dragend', () => { if (SNAP.drag) cleanup(); });

// clicks: fits-next, the chart piece, refusal actions
$('#buildpane').addEventListener('click', e => {
  const a = e.target.closest('[data-snapadd]'); if (a){ snapIn(a.dataset.snapadd, null); return; }
  const v = e.target.closest('[data-snapviz]'); if (v){ $('#vizbar').scrollIntoView({block:'nearest', behavior: reduced() ? 'auto' : 'smooth'}); const c = $(`#vizbar .vcard[data-viz="${v.dataset.snapviz}"]`); c && (c.classList.remove('flash'), void c.offsetWidth, c.classList.add('flash')); return; }
  const t = e.target.closest('[data-snapviz-try]'); if (t){ snapViz(t.dataset.snapvizTry, 0, 0); return; }
  const sw = e.target.closest('[data-snapswap]'); if (sw){ const id = sw.dataset.snapswap, F = fit(id); (F.clashes||[]).forEach(c => { const s = home(c); state[s] = state[s].filter(x => x!==c); }); $$('.snappop').forEach(p => p.remove()); snapIn(id, null); return; }
  const u = e.target.closest('[data-snapuse]'); if (u){ $$('.snappop').forEach(p => p.remove()); const F = fit(u.dataset.snapuse); if (F.ok) snapIn(u.dataset.snapuse, null); else refuse(u.dataset.snapuse, F, innerWidth/2, 200); return; }
  if (e.target.closest('[data-snapclose]') || !e.target.closest('.snappop')) $$('.snappop').forEach(p => p.remove());
}, true);
document.addEventListener('keydown', e => { if (e.key==='Escape') $$('.snappop').forEach(p => p.remove()); });

// keyboard: Delete takes a focused piece out, Alt+arrow moves it along its rail
board.addEventListener('keydown', e => {
  const c = e.target.closest && e.target.closest('.chip'); if (!c || !SNAP.on) return;
  const id = c.dataset.id, sh = c.dataset.shelf, arr = state[sh]; if (!arr) return;
  if (e.key==='Delete' || e.key==='Backspace'){ e.preventDefault(); const i = arr.indexOf(id); state[sh] = arr.filter(x => x!==id); renderAll(); say(`${nameOf(id)} taken out. ${sentence()}`); const nx = $$(`#buildpane .shelves .chip[data-shelf="${sh}"]`)[Math.max(0, i-1)]; nx && nx.focus(); return; }
  if (e.altKey && (e.key==='ArrowLeft' || e.key==='ArrowRight')){
    e.preventDefault(); const i = arr.indexOf(id), j = i + (e.key==='ArrowLeft' ? -1 : 1); if (j < 0 || j >= arr.length) return;
    const b = arr.slice(); [b[i], b[j]] = [b[j], b[i]]; state[sh] = b; SNAP.fresh = id; SNAP.refocus = true; renderAll(); say(`${nameOf(id)} moved. ${sentence()}`);
  }
  if (e.key==='Enter' || e.key===' '){ e.preventDefault(); c.click(); }
});

// double-click and every "add" path snap in, so a piece that won't fit says so instead of landing broken
const baseAdd = addToCanvas;
addToCanvas = function(id){
  if (!SNAP.on) return baseAdd(id);
  const F = fit(id);
  if (F.dup){ state.sel = id; renderAll(); return; }
  if (!F.ok){ const r = ($('#buildpane .shelves') || document.body).getBoundingClientRect(); return refuse(id, F, r.left + r.width/2, r.bottom - 10); }
  snapIn(id, null);
};

// ------------------------------------------------------------ build it in front of me: the sentence, snapped together from empty
const wait = ms => new Promise(r => setTimeout(r, reduced() ? Math.min(ms, 60) : ms));
async function fly(id){
  const f = FB[id], to = $(`.shelf[data-shelf="${home(id)}"] .chips`); if (!to) return;
  const row = $(`#tree .obj[data-id="${id}"]`);
  const from = row && row.offsetParent ? row.getBoundingClientRect() : $('#tree').getBoundingClientRect();
  const b = to.getBoundingClientRect(), last = to.querySelector('.chip:last-of-type');
  const tx = last ? last.getBoundingClientRect().right + 14 : b.left + 4, ty = b.top + 2;
  if (reduced()) return;
  const g = document.createElement('div'); g.className = 'snapfly'; g.innerHTML = `<span class="role r-${f.role}" style="display:inline-grid;width:16px;height:16px;margin-right:6px">${ROLE_CH[f.role]}</span>${esc(nameOf(id))}`;
  g.style.left = from.left + 12 + 'px'; g.style.top = from.top + 'px'; document.body.appendChild(g);
  await wait(20); g.style.left = tx + 'px'; g.style.top = ty + 'px'; await wait(440); g.remove();
}
async function replay(){
  if (SNAP.busy || !SNAP.on) return; SNAP.busy = true;
  const btn = $('#snapreplay'); btn && (btn.disabled = true);
  const saved = {rows:state.rows.slice(), vals:state.vals.slice(), filters:state.filters.slice(), viz:state.viz};
  try {
    state.rows = []; state.vals = []; state.filters = []; state.viz = 'table'; renderAll(); say('Building the sentence from empty.');
    await wait(450);
    for (const [sh, ids] of [['vals', saved.vals], ['rows', saved.rows], ['filters', saved.filters]]){
      for (const id of ids){ await fly(id); state[sh].push(id); state.sel = id; SNAP.fresh = id; renderAll(); tick(true); await wait(330); }
    }
    if (saved.viz!=='table'){ await wait(150); state.viz = saved.viz; state.vzReplay = true; SNAP.fresh = '__viz'; renderAll(); tick(true); }
    say(`Done. ${sentence()}`);
  } catch (err) { Object.assign(state, saved); renderAll(); }
  SNAP.busy = false; btn && (btn.disabled = false);
}
SNAP.replay = replay;

// ------------------------------------------------------------ on or off: classic shelves for anyone who wants them, and for native-tool fidelity
const tools = document.createElement('span'); tools.className = 'snaptools';
tools.innerHTML = `<button class="chipbtn" id="snapreplay" title="Clear the sentence and snap it back together, piece by piece, then draw the chart in recorded time">▶ Snap it together</button><button class="chipbtn" id="snapsound" aria-pressed="${SNAP.sound}" aria-label="Snap sound" title="A soft click when a piece snaps in (off by default)">${SNAP.sound ? '\u{1F50A}' : '\u{1F507}'}</button><button class="chipbtn" id="snapmode" title="Switch between snap pieces and the classic Tableau-style shelves">Classic shelves</button>`;
const pinBtn = $('#pin'); pinBtn && pinBtn.parentElement.insertBefore(tools, pinBtn);
$('#snapreplay').onclick = replay;
$('#snapsound').onclick = e => { SNAP.sound = !SNAP.sound; store.set('derpy-snap-sound', SNAP.sound ? 'on' : 'off'); e.target.textContent = SNAP.sound ? '\u{1F50A}' : '\u{1F507}'; e.target.setAttribute('aria-pressed', SNAP.sound); tick(true); };
const nativeTool = () => typeof toolOf==='function' && state.vz && toolOf(state.vz)!=='advanced';
let setMode = function(on, persist){
  SNAP.on = on; document.body.classList.toggle('snap', on);
  $('#snapmode').textContent = on ? 'Classic shelves' : 'Snap pieces';
  $('#snapmode').classList.toggle('on', !on);
  $('#snapreplay').style.display = on ? '' : 'none'; $('#snapsound').style.display = on ? '' : 'none';
  if (persist) store.set('derpy-snap-mode', on ? 'snap' : 'classic');
  renderAll();
};
// native Tableau / Power BI fidelity shows only what the tool does, so it gets the classic shelves; advanced gets snap pieces
function syncMode(){
  const nat = nativeTool(), want = store.get('derpy-snap-mode')!=='classic' && !nat, m = $('#snapmode');
  if (m){ m.disabled = nat; m.title = nat ? 'Native Tableau or Power BI fidelity shows only what the tool does, so it uses the classic shelves. Switch the target to Advanced for snap pieces.' : 'Switch between snap pieces and the classic Tableau-style shelves'; }
  if (want===SNAP.on) return;
  SNAP.on = want; document.body.classList.toggle('snap', want);
  if (m){ m.textContent = want ? 'Classic shelves' : 'Snap pieces'; m.classList.toggle('on', !want); }
  $('#snapreplay') && ($('#snapreplay').style.display = want ? '' : 'none'); $('#snapsound') && ($('#snapsound').style.display = want ? '' : 'none');
}
const baseAll = renderAll;
renderAll = function(){ syncMode(); return baseAll.apply(this, arguments); };
// The teeth and the plate already show how the view joins, so the wiring lane (store entities and their relationships)
// starts folded away under snap pieces and is one click back with "Wiring lines". Classic shelves keep it on.
function setWiring(on){ state.wiring = on; const w = $('#wiretoggle'); w && w.classList.toggle('on', on); }
const startSnap = store.get('derpy-snap-mode')!=='classic' && !nativeTool();
if (startSnap) setWiring(false);
const baseMode = setMode;
setMode = function(on, persist){ if (persist) setWiring(!on); return baseMode(on, persist); };
SNAP.setMode = setMode;
$('#snapmode').onclick = () => setMode(!SNAP.on, true);
setMode(startSnap, false);
})();
