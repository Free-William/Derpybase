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
  if (from==='board') return {ok:true}; // moving a piece that's already there is never gated; only new pieces are
  if (state[sh].includes(id)) return {ok:true, dup:true, why:`${nameOf(id)} is already in the sentence.`};
  if (f.status==='deprecated') return {ok:false, why:`${f.name} is retired.${(CTX[id]||[])[0] ? ' ' + CTX[id][0].text : ''}`, swapTo:f.deprecated_by};
  if (f.status==='not_built') return {ok:false, why:`${f.name} is designed but not built in this draft${f.came_from ? ' (' + f.came_from + ')' : ''}.`};
  if (f.sensitivity==='restricted' && !(typeof RELEASE!=='undefined' && RELEASE[id])) return {ok:false, why:`${f.name} is restricted: the read layer refuses it without authorization.`, alt: FB.age_band && id!=='age_band' ? 'age_band' : null};
  const missing = {};
  if (sh==='vals' && MEAS[id]){
    const cl = state.rows.filter(d => DIM[d] && !dimOK(d, id));
    cl.forEach(d => missing[d] = factsOf(id).filter(x => !DIM[d][x]));
    if (cl.length) return {ok:false, why:whyNot(cl[0], id), plain:plainWhy(id, cl[0], missing[cl[0]]), clashes:cl, missing};
  }
  if (sh==='rows' && DIM[id]){
    const cl = state.vals.filter(m => MEAS[m] && !dimOK(id, m));
    cl.forEach(m => missing[m] = factsOf(m).filter(x => !DIM[id][x]));
    if (cl.length) return {ok:false, why:whyNot(id, cl[0]), plain:plainWhy(cl[0], id, missing[cl[0]]), clashes:cl, missing};
  }
  return {ok:true};
}
// one plain sentence for people who don't speak star schema; the store's own wording follows it
function plainWhy(m, d, facts){
  return `${nameOf(m)} is counted from ${(facts||[]).map(f => FNAME[f]).join(' and ')}, and those rows don't record a ${nameOf(d).toLowerCase()}. Putting them together would repeat the same numbers on every ${nameOf(d).toLowerCase()}, so Studio won't.`;
}
SNAP.fit = fit; SNAP.teethOf = teethOf;
// The second fix for a ratio refused by a claim-only dimension (PMPM by Specialty): the same ratio with ALL member
// months in scope as its denominator, a separately named measure (allDenFor in the page). Returns the measures to
// swap, or null when the refusal has no such fix.
function allDenSwap(id, F){
  if (typeof allDenFor!=='function' || !F || !F.clashes) return null;
  const isM = !!MEAS[id], ms = isM ? [id] : F.clashes.filter(m => MEAS[m]), dims = isM ? state.rows : [...state.rows, id];
  return ms.length && ms.every(m => allDenFor(m, dims)) ? ms : null;
}
SNAP.allDenSwap = allDenSwap;

// ------------------------------------------------------------ drawing: teeth on each piece, the plate, the chart piece
function keySVG(id){
  // Four slots along the edge, one per fact, left to right in plate order. A measure's tabs hang off its bottom
  // edge; a dimension's or filter's sockets are cut into its top edge, so a measure on the Show row points down
  // at the sockets on the row below it. Sized to read at 100% zoom: 14px wide, 8px deep, 18px apart.
  const k = kindOf(id), have = new Set(teethOf(id));
  const onBoard = [...state.rows, ...state.vals, ...state.filters].includes(id);
  const parts = FACTS.map(([f], i) => {
    const x = 2 + i*18, tip = `${FNAME[f]}`;
    // on the board a tooth also says whether it is plugged in: a tab locks when every dimension reaches its fact,
    // a socket fills when some measure here reads its fact
    const miss = state.rows.some(d => DIM[d] && !DIM[d][f]), lock = onBoard && state.rows.some(d => DIM[d]) && !miss;
    const plug = onBoard && state.vals.some(m => MEAS[m] && factsOf(m).includes(f));
    const cup = `M${x},0 V3 Q${x},8 ${x+5},8 H${x+9} Q${x+14},8 ${x+14},3 V0`;
    // shape and colour come from the tooth rows via SnapKit (teeth_*.csv); the plain cup when the kit isn't on the page
    const look = window.SnapKit ? SnapKit.tooth(x, {slot: i, role: k==='meas' ? 'tab' : k==='filt' ? 'filter' : 'socket', fact: f}) : ` d="${cup}"`;
    if (k==='meas') return have.has(f) ? `<path class="t need${!onBoard ? '' : miss ? ' clash' : lock ? ' lock' : ''}" data-f="${f}"${look}><title>${tip}</title></path>` : '';
    return have.has(f) ? `<path class="s reach${plug && k==='dim' ? ' plug' : ''}" data-f="${f}"${look}><title>${tip}</title></path>` : `<rect class="s miss" data-f="${f}" x="${x+3}" y="0" width="8" height="2.5"/>`;
  }).join('');
  const what = k==='meas' ? 'needs' : k==='filt' ? 'applies to' : 'reaches';
  const list = [...have].map(f => FNAME[f]).join(', ') || 'no fact in this draft';
  return `<svg class="teeth" viewBox="0 0 74 9" width="74" height="9" aria-hidden="true"><title>${esc(nameOf(id))} ${what}: ${esc(list)}</title>${parts}</svg>`;
}
const baseChip = chipHTML;
chipHTML = function(id, shelf){
  const h = baseChip(id, shelf);
  if (!SNAP.on) return h;
  const k = kindOf(id), f = FB[id];
  const what = k==='meas' ? 'measure' : k==='filt' ? 'filter' : 'dimension';
  const teeth = teethOf(id).map(x => FNAME[x]).join(', ') || 'nothing yet';
  const aria = `${nameOf(id)}, ${what}, ${k==='meas' ? 'needs' : k==='filt' ? 'applies to' : 'reaches'} ${teeth}. Enter opens its page, Delete removes it, Alt and an arrow key moves it.`;
  return h.replace('<span class="chip', `<span draggable="true" tabindex="0" role="group" aria-label="${esc(aria)}" data-kind="${k}" class="chip`)
          .replace(/<\/span>$/, keySVG(id) + '</span>');
};

function plateRows(){
  return FACTS.map(([f, short, long]) => {
    const need = state.vals.filter(m => MEAS[m] && factsOf(m).includes(f));
    const miss = state.rows.filter(d => DIM[d] && !DIM[d][f]);
    const st = !need.length ? 'idle' : miss.length ? 'clash' : state.rows.some(d => DIM[d]) ? 'lock' : 'need';
    const tip = !need.length ? `No measure here reads ${long}.` :
      `${need.map(nameOf).join(', ')} ${need.length>1?'read':'reads'} ${long}. ` + (miss.length ? `${miss.map(nameOf).join(', ')} ${miss.length>1?'have':'has'} no path to them, so they're refused rather than repeated.` : state.rows.some(d => DIM[d]) ? `Every dimension here reaches them.` : 'Add a dimension to split them.');
    return {f, short, st, tip, miss};
  });
}
function renderPlate(click){
  let el = $('#snapplate');
  if (!el){ el = document.createElement('div'); el.id = 'snapplate'; el.className = 'snapplate'; board.insertBefore(el, $('.shelf[data-shelf="rows"]')); }
  const P = plateRows(), any = P.some(p => p.st!=='idle');
  el.setAttribute('role', 'img');
  el.setAttribute('aria-label', 'Facts this view stitches together: ' + (any ? P.filter(p => p.st!=='idle').map(p => `${FNAME[p.f]} ${p.st==='lock' ? 'locked in' : p.st==='clash' ? 'refused by ' + p.miss.map(nameOf).join(', ') : 'waiting for a dimension'}`).join('; ') : 'none yet'));
  el.innerHTML = `<div class="ph">what it joins <button class="snaphelp" data-snaphelp aria-expanded="${!!SNAP.help}" title="How pieces fit">?</button></div>` +
    (SNAP.help ? `<div class="snaphelpbox" role="note"><b>How pieces fit.</b> Each bump is a table of facts: Members (member months), Claims, Held claims, Intake rows. A measure has a <b>tab</b> for each table it's counted from. A dimension has a <b>socket</b> for each table that records it. A piece snaps in when every tab finds a socket. This box shows the tables your measures need: a solid line means every dimension reaches that table, a red dashed one means one doesn't.${window.SnapKit ? '<br><b>What the shapes and colours show:</b> ' + SnapKit.teethPicker() : ''}</div>` : '') +
    P.map(p => `<div class="pr ${p.st}${p.st==='clash' ? ' fixable' : ''}" data-f="${p.f}" title="${esc(p.tip)}"><svg viewBox="0 0 30 11" aria-hidden="true"><line class="ln" x1="7" y1="5.5" x2="23" y2="5.5"/>${window.SnapKit ? `<path class="bt tooth"${SnapKit.tooth(0, {slot: FACTS.findIndex(x => x[0] === p.f), role: 'tab', fact: p.f})} transform="translate(0,1.5) scale(.55)"/>` : '<circle class="bt" cx="4" cy="5.5" r="3.4"/>'}<circle class="sk" cx="26" cy="5.5" r="3.4"/></svg><span>${({member_month:'Members',claim_event:'Claims',claim_held:'Held claims',intake:'Intake rows'})[p.f]}${p.st==='clash' ? ' · ' + esc(p.miss.map(nameOf).join(', ')) + ' can’t reach' : ''}</span>${p.st==='clash' ? `<button class="snapfix" data-snapout="${esc(p.miss.join(','))}">take out ${esc(p.miss.map(nameOf).join(', '))}</button>` : ''}</div>`).join('');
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
  const cur = state.viz, card = $(`#vizbar .vcard[data-viz="${cur}"]`);
  let sug = $('#vizbar .vcard.sug');
  const want = SNAP.wantViz && SNAP.wantViz!==cur ? $(`#vizbar .vcard[data-viz="${SNAP.wantViz}"]`) : null;
  if (SNAP.wantViz===cur) SNAP.wantViz = null;
  const th = card ? card.querySelector('.th').innerHTML : '';
  let h = `<button class="vpiece${fresh ? ' snapin' : ''}" data-snapviz="${cur}" title="The view at the end of the sentence. Click to pick another below, or drag one up here.">${th ? `<span class="th">${th}</span>` : ''}${esc((VIZ_META[cur]||[cur])[0])}</button>`;
  if (want && want.getAttribute('aria-disabled')==='true'){
    const why = (want.title || '').split(': ').slice(1).join(': ');
    h += `<span class="vpiece ghostp waiting" title="${esc(why)}">${esc((VIZ_META[SNAP.wantViz]||[SNAP.wantViz])[0])} \u00b7 ${esc(why.split(':')[0].split('.')[0] || 'not with these pieces')}</span>`; sug = null;
  } else if (want){ sug = want; }
  if (sug && sug.dataset.viz!==cur){ const t2 = sug.querySelector('.th').innerHTML; h += `<button class="vpiece ghostp" data-snapviz-try="${sug.dataset.viz}" title="Suggested from what the fields mean. Click to snap it in.">${t2 ? `<span class="th">${t2}</span>` : ''}${esc((VIZ_META[sug.dataset.viz]||[sug.dataset.viz])[0])}?</button>`; }
  $('#sh-viz').innerHTML = h;
  $$('#vizbar .vcard').forEach(b => b.setAttribute('draggable', 'true'));
}
// "fits next": a short, honest list of pieces that would snap in now, from the dictionary's own pairings and references
function nextFor(sh){
  const on = new Set([...state.rows, ...state.vals, ...state.filters]);
  const ok = id => !on.has(id) && FB[id] && inProject(id) && FB[id].status==='built' && FB[id].approval==='approved' && FB[id].sensitivity!=='restricted' && home(id)===sh && fit(id).ok;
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
  const fresh = SNAP.fresh, refocus = SNAP.refocus; SNAP.fresh = null; SNAP.refocus = false;
  baseRender.apply(this, arguments);
  if (!SNAP.on) return;
  renderPlate(!!fresh && fresh!=='__viz');
  renderAs(fresh==='__viz');
  renderNext();
  if (fresh && fresh!=='__viz'){
    const c = $(`#buildpane .shelves .chip[data-id="${fresh}"]`);
    if (c && !reduced()) c.classList.add('snapin');
    if (refocus && c) c.focus();
  }
};

// ------------------------------------------------------------ feedback: sound (off by default), live region, forecast
let AC = null;
function tick(ok){
  if (window.FEEL && FEEL.snapped) return FEEL.snapped(ok); // the feel layer owns sound when it is on the page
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
  if (SNAP.busy){ e.preventDefault(); return; }
  if (typeof hideTip==='function'){ TIP.over = false; hideTip(); $('#tip') && $('#tip').classList.remove('on'); }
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
  const overShelf = e.target.closest && e.target.closest('.shelf');
  const away = !!overShelf && overShelf!==t && D.fit.ok && !D.fit.dup;
  if (away!==!!D.away){ D.away = away; cast.innerHTML = away ? `<b>Snaps into ${({vals:'Show', rows:'by', filters:'only'})[D.shelf]}</b> · ${({vals:'measures', rows:'dimensions', filters:'filters'})[D.shelf]} live there` : forecast(D.id, D.fit); }
  if (!D.fit.ok || (D.fit.dup && D.from!=='board')) return;
  const chips = t.querySelector('.chips');
  const inside = e.target.closest && e.target.closest('.shelf')===t;
  const at = inside ? indexAt(chips, e.clientX, e.clientY, D.from==='board' ? D.id : null) : {i:null, before:null};
  if (at.i===D.idx && gap) return;
  D.idx = at.i;
  if (!gap){ gap = document.createElement('span'); gap.className = 'gap'; }
  if (at.before) at.before.before(gap); else chips.insertBefore(gap, chips.querySelector(':scope > .snapnext')); // a piece may sit inside a hierarchy stack
  chips.querySelector(':scope > .hint') && (chips.querySelector(':scope > .hint').style.display = 'none');
  requestAnimationFrame(() => gap && gap.classList.add('open'));
}
function snapIn(id, idx){
  if (state.viz!=='table') SNAP.wantViz = state.viz;
  const sh = home(id), arr = state[sh].filter(x => x!==id);
  arr.splice(idx==null ? arr.length : Math.min(idx, arr.length), 0, id);
  state[sh] = arr; state.sel = id; SNAP.fresh = id;
  renderAll(); tick(true);
  say(`${nameOf(id)} snapped in. ${sentence()}`);
}
function refuse(id, F, x, y){
  tick(false);
  const pane = $('#buildpane'), host = pane.getBoundingClientRect();
  const from = document.activeElement; closePop(false); SNAP.popFrom = from && from!==document.body ? from : null;
  const pop = document.createElement('div'); pop.className = 'snappop'; pop.setAttribute('role', 'alertdialog'); pop.setAttribute('aria-label', 'This piece won’t fit');
  const acts = [];
  if (F.clashes) acts.push(`<button class="go" data-snapswap="${id}">Swap: take out ${esc(F.clashes.map(nameOf).join(', '))}, snap in ${esc(nameOf(id))}</button>`);
  const ad = allDenSwap(id, F);
  if (ad){ const d = MEAS[id] ? F.clashes[0] : id, alts = ad.map(m => allDenFor(m, MEAS[id] ? state.rows : [...state.rows, id]));
    acts.push(`<button class="go" data-snapallden="${id}" title="Builds ${esc(alts.map(nameOf).join(', '))}: each ${esc(nameOf(d).toLowerCase())}'s numerator over every member's member months. A contribution to the overall figure, not a rate for that ${esc(nameOf(d).toLowerCase())}'s members.">Use all member months as the denominator: ${esc(alts.map(nameOf).join(', '))}</button>`); }
  if (F.swapTo && FB[F.swapTo]) acts.push(`<button class="go" data-snapuse="${F.swapTo}">Use ${esc(nameOf(F.swapTo))} instead</button>`);
  if (F.alt && FB[F.alt]) acts.push(`<button class="go" data-snapuse="${F.alt}">Use ${esc(nameOf(F.alt))} instead</button>`);
  acts.push('<button data-snapclose>Leave it out</button>');
  pop.innerHTML = `<b>⛔ ${esc(nameOf(id))} won’t fit${F.clashes ? ' with ' + esc(F.clashes.map(nameOf).join(', ')) : ''}</b>${F.plain ? `<p>${esc(F.plain)}</p><details><summary>In the store's words</summary>${esc(F.why)}</details>` : esc(F.why)}<div class="acts">${acts.join('')}</div>`;
  pane.appendChild(pop);
  const w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(host.width - w - 8, x - host.left - w/2)) + 'px';
  pop.style.top = (y - host.top + pane.scrollTop + 14) + 'px';
  pop.querySelector('button').focus();
  say(`${nameOf(id)} won't fit. ${F.plain || F.why}`);
  (F.clashes || []).forEach(c => { const ch = $(`#buildpane .shelves .chip[data-id="${c}"]`); if (!ch) return; const T = (F.missing[c] || []).flatMap(x => [...ch.querySelectorAll(`.teeth [data-f="${x}"]`)]); T.forEach(t => t.classList.add('x')); ch.classList.remove('clash'); void ch.offsetWidth; ch.classList.add('clash'); setTimeout(() => { ch.classList.remove('clash'); T.forEach(t => t.classList.remove('x')); }, reduced() ? 1600 : 1400); });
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
  state.viz = v; SNAP.wantViz = null; SNAP.fresh = '__viz'; renderAll(); tick(true); say(`Shown as ${(VIZ_META[v]||[v])[0]}.`);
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
board.addEventListener('dragleave', e => { const r = board.getBoundingClientRect(); if (e.clientX <= r.left || e.clientX >= r.right || e.clientY <= r.top || e.clientY >= r.bottom){ $$('.snapboard .shelf').forEach(s => s.classList.remove('over')); if (gap){ gap.remove(); gap = null; } if (SNAP.drag) SNAP.drag.idx = null; } });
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
  const sw = e.target.closest('[data-snapswap]'); if (sw){ const id = sw.dataset.snapswap, F = fit(id); (F.clashes||[]).forEach(c => { const s = home(c); state[s] = state[s].filter(x => x!==c); }); closePop(false); const F2 = fit(id); if (F2.ok && !F2.dup) snapIn(id, null); else if (!F2.ok) refuse(id, F2, innerWidth/2, 200); else renderAll(); return; }
  const al = e.target.closest('[data-snapallden]'); if (al){ const id = al.dataset.snapallden, F = fit(id), ms = allDenSwap(id, F) || []; closePop(false);
    if (MEAS[id]){ const alt = allDenFor(id, state.rows), F2 = alt ? fit(alt) : {ok:false, why:'No all-member denominator for this measure.'}; if (F2.ok && !F2.dup) snapIn(alt, null); else if (!F2.ok) refuse(alt || id, F2, innerWidth/2, 200); else renderAll(); }
    else { const dims = [...state.rows, id]; state.vals = state.vals.map(m => ms.includes(m) ? allDenFor(m, dims) : m); snapIn(id, null); }
    return; }
  const so = e.target.closest('[data-snapout]'); if (so){ const ids = so.dataset.snapout.split(','); state.rows = state.rows.filter(x => !ids.includes(x)); renderAll(); say(`${ids.map(nameOf).join(', ')} taken out. ${sentence()}`); return; }
  const hb = e.target.closest('[data-snaphelp]'); if (hb){ SNAP.help = !SNAP.help; renderPlate(false); const b = $('[data-snaphelp]'); b && b.focus(); return; }
  const u = e.target.closest('[data-snapuse]'); if (u){ closePop(false); const F = fit(u.dataset.snapuse); if (F.ok) snapIn(u.dataset.snapuse, null); else refuse(u.dataset.snapuse, F, innerWidth/2, 200); return; }
  if (e.target.closest('[data-snapclose]')) closePop(true); else if (!e.target.closest('.snappop')) closePop(false);
}, true);
document.addEventListener('keydown', e => { if (e.key==='Escape' && $('.snappop')) closePop(true); });
function closePop(restore){ const had = $$('.snappop'); had.forEach(p => p.remove()); if (restore && had.length && SNAP.popFrom && document.contains(SNAP.popFrom)) SNAP.popFrom.focus(); SNAP.popFrom = null; }

// hovering or focusing a piece lights the plate rows its teeth belong to
const litPlate = id => { $$('#snapplate .pr').forEach(r => r.classList.toggle('hl', !!id && teethOf(id).includes(r.dataset.f))); };
board.addEventListener('mouseover', e => { const c = e.target.closest && e.target.closest('.chip'); litPlate(c && SNAP.on && !SNAP.drag ? c.dataset.id : null); });
board.addEventListener('mouseleave', () => litPlate(null));
board.addEventListener('focusin', e => { const c = e.target.closest && e.target.closest('.chip'); litPlate(c ? c.dataset.id : null); });
board.addEventListener('focusout', () => litPlate(null));

// keyboard: Delete takes a focused piece out, Alt+arrow moves it along its rail
board.addEventListener('keydown', e => {
  const c = e.target.closest && e.target.closest('.chip'); if (!c || !SNAP.on || e.target!==c) return; // the x button keeps its own keys
  const id = c.dataset.id, sh = c.dataset.shelf, arr = state[sh]; if (!arr) return;
  if (e.key==='Delete' || e.key==='Backspace'){ e.preventDefault(); const i = arr.indexOf(id); state[sh] = arr.filter(x => x!==id); renderAll(); say(`${nameOf(id)} taken out. ${sentence()}`); const nx = $$(`#buildpane .shelves .chip[data-shelf="${sh}"]`)[Math.max(0, i-1)]; nx && nx.focus(); return; }
  if (e.altKey && (e.key==='ArrowLeft' || e.key==='ArrowRight')){
    e.preventDefault(); const i = arr.indexOf(id), j = i + (e.key==='ArrowLeft' ? -1 : 1); if (j < 0 || j >= arr.length) return;
    const b = arr.slice(); [b[i], b[j]] = [b[j], b[i]]; state[sh] = b; SNAP.fresh = id; SNAP.refocus = true; renderAll(); say(`${nameOf(id)} moved. ${sentence()}`);
  }
  if (e.key==='Enter'){ e.preventDefault(); SNAP.refocus = true; SNAP.fresh = null; c.click(); requestAnimationFrame(() => { const n = $(`#buildpane .shelves .chip[data-id="${id}"]`); n && n.focus(); }); }
});

const visibleObjs = () => $$('#tree .obj').filter(o => o.offsetParent);
$('#q').addEventListener('keydown', e => {
  if (!SNAP.on) return;
  if (e.key==='ArrowDown'){ const o = visibleObjs()[0]; if (o){ e.preventDefault(); o.tabIndex = 0; o.focus(); } }
  if (e.key==='Enter' && state.q.trim()){ const o = visibleObjs()[0]; if (o){ e.preventDefault(); addToCanvas(o.dataset.id); } }
});
$('#tree').addEventListener('keydown', e => {
  const o = e.target.closest && e.target.closest('.obj'); if (!o || !SNAP.on) return;
  if (e.key==='Enter'){ e.preventDefault(); addToCanvas(o.dataset.id); return; }
  if (e.key==='ArrowDown' || e.key==='ArrowUp'){ e.preventDefault(); const L = visibleObjs(), i = L.indexOf(o), n = L[i + (e.key==='ArrowDown' ? 1 : -1)]; if (n){ o.tabIndex = -1; n.tabIndex = 0; n.focus(); } else if (e.key==='ArrowUp') $('#q').focus(); }
});

// double-click and every "add" path snap in, so a piece that won't fit says so instead of landing broken
const baseAdd = addToCanvas;
addToCanvas = function(id){
  if (!SNAP.on) return baseAdd(id);
  if (SNAP.busy){ SNAP.stop = true; toast('Replay stopped. Add it again once the board settles.'); return; }
  const F = fit(id);
  if (F.dup){ state.sel = id; renderAll(); return; }
  if (!F.ok){ if (state.tab!=='build') switchTab('build'); const r = ($('#buildpane .shelves') || document.body).getBoundingClientRect(); return refuse(id, F, r.left + r.width/2, r.bottom - 10); }
  snapIn(id, null);
};

// ------------------------------------------------------------ build it in front of me: the sentence, snapped together from empty
const wait = ms => new Promise(r => setTimeout(r, reduced() ? Math.min(ms, 60) : ms));
async function fly(id){
  let g = null;
  try {
  const f = FB[id], to = $(`.shelf[data-shelf="${home(id)}"] .chips`); if (!to) return;
  const row = $(`#tree .obj[data-id="${id}"]`);
  const from = row && row.offsetParent ? row.getBoundingClientRect() : $('#tree').getBoundingClientRect();
  const b = to.getBoundingClientRect(), last = to.querySelector('.chip:last-of-type');
  const tx = last ? last.getBoundingClientRect().right + 14 : b.left + 4, ty = b.top + 2;
  if (reduced()) return;
  g = document.createElement('div'); g.className = 'snapfly'; g.innerHTML = `<span class="role r-${f.role}" style="display:inline-grid;width:16px;height:16px;margin-right:6px">${ROLE_CH[f.role]}</span>${esc(nameOf(id))}`;
  g.style.left = from.left + 12 + 'px'; g.style.top = from.top + 'px'; document.body.appendChild(g);
  await wait(20); g.style.left = tx + 'px'; g.style.top = ty + 'px'; await wait(440);
  } finally { g && g.remove(); }
}
async function replay(){
  if (SNAP.busy){ SNAP.stop = true; return; } // the same button stops it
  if (!SNAP.on) return; SNAP.busy = true; SNAP.stop = false;
  const btn = $('#snapreplay'); btn && (btn.textContent = '\u25a0 Stop', btn.setAttribute('aria-pressed', 'true'));
  const saved = {rows:state.rows.slice(), vals:state.vals.slice(), filters:state.filters.slice(), viz:state.viz, sel:state.sel};
  const X = SNAP.extras || [], xs = X.map(x => x.save()); // other piece kinds (parameters) replay after the sentence's rails
  board.classList.add('busy'); board.setAttribute('aria-busy', 'true'); HIST.restoring = true; // the replay is one step for undo, not one per piece
  try {
    // the pieces come from the project set: show them found and ticked in the picker first (borrowed while the board is empty)
    if (window.PICKER) await PICKER.rehearse([...saved.vals, ...saved.rows, ...saved.filters].filter(id => FB[id]), {wait, keep: false, stopped: () => SNAP.stop});
    if (SNAP.stop) throw new Error('stopped');
    state.rows = []; state.vals = []; state.filters = []; state.viz = 'table'; X.forEach(x => x.clear()); renderAll(); say('Building the sentence from empty.');
    await wait(450);
    for (const [sh, ids] of [['vals', saved.vals], ['rows', saved.rows], ['filters', saved.filters]]){
      for (const id of ids){ if (SNAP.stop) throw new Error('stopped'); await fly(id); state[sh].push(id); state.sel = id; SNAP.fresh = id; renderAll(); tick(true); await wait(330); }
    }
    for (let i = 0; i < X.length; i++){ if (SNAP.stop) throw new Error('stopped'); await X[i].play(xs[i], {wait, stopped: () => SNAP.stop}); }
    if (SNAP.stop) throw new Error('stopped');
    if (saved.viz!=='table'){ await wait(150); state.viz = saved.viz; state.vzReplay = true; SNAP.fresh = '__viz'; renderAll(); tick(true); }
    state.sel = saved.sel;
    say(`Done. ${sentence()}`);
  } catch (err) { Object.assign(state, saved); X.forEach((x, i) => x.restore(xs[i])); renderAll(); say(`Stopped. ${sentence()}`); }
  finally {
    window.PICKER && PICKER.release();
    HIST.restoring = false; board.classList.remove('busy'); board.removeAttribute('aria-busy');
    SNAP.busy = false; SNAP.stop = false; btn && (btn.textContent = '\u25b6 Snap it together', btn.setAttribute('aria-pressed', 'false')); renderBuild();
  }
}
SNAP.replay = replay;
Object.assign(SNAP, {say, tick, nameOf, home, kindOf, reduced, plainWhy});

// ------------------------------------------------------------ on or off: classic shelves for anyone who wants them, and for native-tool fidelity
const tools = document.createElement('span'); tools.className = 'snaptools';
tools.innerHTML = `<button class="chipbtn" id="snapreplay" title="Clear the sentence and snap it back together, piece by piece, then draw the chart in recorded time">▶ Snap it together</button><button class="chipbtn" id="snapsound" aria-pressed="${SNAP.sound}" aria-label="Snap sound" title="A soft click when a piece snaps in (off by default)">${SNAP.sound ? '\u{1F50A}' : '\u{1F507}'}</button><button class="chipbtn" id="snapmode" title="Switch between snap pieces and the classic Tableau-style shelves">Classic shelves</button>`;
const pinBtn = $('#pin'); pinBtn && pinBtn.parentElement.insertBefore(tools, pinBtn);
$('#snapreplay').onclick = replay;
$('#snapsound').onclick = e => { SNAP.sound = !SNAP.sound; store.set('derpy-snap-sound', SNAP.sound ? 'on' : 'off'); e.target.textContent = SNAP.sound ? '\u{1F50A}' : '\u{1F507}'; e.target.setAttribute('aria-pressed', SNAP.sound); tick(true); };
const nativeTool = () => typeof toolOf==='function' && state.vz && toolOf(state.vz)!=='advanced';
// reading and tab order follow the sentence (Show, plate, by, only, as) under snap pieces, and the classic order otherwise
function domOrder(on){
  const v = $('.shelf[data-shelf="vals"]'), r = $('.shelf[data-shelf="rows"]'), f = $('.shelf[data-shelf="filters"]'), pl = $('#snapplate');
  if (!v || !r || !f) return;
  if (on){ board.insertBefore(v, board.firstChild); if (pl) board.insertBefore(pl, r); }
  else board.insertBefore(r, v);
}
let setMode = function(on, persist){
  SNAP.on = on; document.body.classList.toggle('snap', on); domOrder(on);
  $('#snapmode').classList.toggle('on', !on); $('#snapmode').setAttribute('aria-pressed', String(!on));
  $('#snapreplay').style.display = on ? '' : 'none'; $('#snapsound').style.display = on ? '' : 'none';
  if (persist) store.set('derpy-snap-mode', on ? 'snap' : 'classic');
  renderAll();
};
// native Tableau / Power BI fidelity shows only what the tool does, so it gets the classic shelves; advanced gets snap pieces
function syncMode(){
  const nat = nativeTool(), want = store.get('derpy-snap-mode')!=='classic' && !nat, m = $('#snapmode');
  if (m){ m.disabled = nat; m.title = nat ? 'Native Tableau or Power BI fidelity shows only what the tool does, so it uses the classic shelves. Switch the target to Advanced for snap pieces.' : 'Switch between snap pieces and the classic Tableau-style shelves'; }
  if (want===SNAP.on) return;
  SNAP.on = want; document.body.classList.toggle('snap', want); domOrder(want); setWiring(!want);
  if (m){ m.classList.toggle('on', !want); m.setAttribute('aria-pressed', String(!want)); }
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
