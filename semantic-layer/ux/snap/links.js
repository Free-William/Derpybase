// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Links: two more piece kinds for the snap sentence, both drawn from what the store already says.
//
// 1. Parameters ("with ◆ Payer pick = Heronwood"). "Medicare Advantage only" is a filter with its value baked in
//    ([Payer] = "HW"). A parameter pops that value out into a piece of its own. Filters, calculations and pinned
//    sheets plug into it through a ◆ socket and a wire, and changing the pick updates every one of them, because they
//    all read the same value when the engine runs. Nothing here computes a number differently: the linked filter is
//    one more FILT entry and the linked calculation is one more ratio of sums in MEAS, run by the same engine.
// 2. Hierarchy stacks. Studio's declared roll-ups (HIER, from the metadata rows) stack dimension pieces: a child sits
//    under its parent, joined by an elbow (dashed while the roll-up is only proposed). Each level keeps its own
//    sockets, so you can see reach narrow as you drill (Payer reaches all four facts; Plan reaches two). Drilling down
//    adds the next level under the stack, rolling up takes the deepest off, and a level the view's measures can't
//    reach is locked with the same plain reason a refused piece gets.
//
// It runs after snap.js and uses its exports (SNAP.fit, say, tick, nameOf, extras) and app.html's globals.
(function(){
'use strict';
if (!window.SNAP || typeof state === 'undefined' || !document.querySelector('.shelves')) return;
const FOUR = ['member_month','claim_event','claim_held','intake'];
const board = $('.shelves'), NS = 'http://www.w3.org/2000/svg';
const {say, tick, nameOf} = SNAP;
const reduced = () => SNAP.reduced();
const LK = window.LINKS = {fresh:null, pulse:null};

// ------------------------------------------------------------ native support, kept honest per tool (read by the tags below)
const N = (tableau, powerbi, note) => ({tableau, powerbi, note, needs:['rows']});
if (window.DViz && DViz.NATIVE && DViz.NATIVE.feature){
  Object.assign(DViz.NATIVE.feature, {
    param: N('native', 'native', {tableau:'a parameter with a list of values and a parameter control; it filters through a calculated field ([Payer] = [Payer pick]) on Filters, and every sheet that uses it follows it', powerbi:'built from parts: a disconnected Payer table, a single-select slicer and SELECTEDVALUE in each measure (what-if parameters are numeric; field parameters swap fields, not values)'}),
    hier_drill: N('native', 'native', {tableau:'a hierarchy in the data pane; + and − on the pill drill down and up', powerbi:'a hierarchy in the model; drill buttons on the visual'}),
    hier_reach: N('drawn', 'drawn', {tableau:'nothing marks which facts a level can reach before you drill', powerbi:'drills to any level; a level the measure\'s table can\'t filter repeats the total on every row'}),
  });
}
function natTags(id){
  if (!window.DViz || !DViz.native) return '';
  return ['tableau','powerbi'].map(t => { const n = DViz.native('feature', id, t); return `<i class="vn vn-${n.level}" title="${esc(DViz.TOOLS[t] + ': ' + n.level + ' (' + n.note + ')')}">${t==='tableau' ? 'T' : 'PBI'}</i>`; }).join('');
}
const tool = () => typeof toolOf==='function' && state.vz ? toolOf(state.vz) : 'advanced';

// ------------------------------------------------------------ parameters and the pieces that plug into them
const PARAMS = window.PARAMS = {
  p_payer:{id:'p_payer', name:'Payer pick', values:['HW','BB','EC'], def:'HW', label:v => SRC_NAME[v] || v, baked:{f_hw:'HW'},
    meaning:'One payer, picked once. Every filter, calculation and pinned sheet that plugs into it follows the pick.'},
};
if (!state.params) state.params = {p_payer:'HW'};
if (!state.links) state.links = [];
if (typeof snapKeys!=='undefined' && !snapKeys.includes('params')) snapKeys.push('params', 'links'); // one undo step per pick
const pv = id => state.params[id] ?? PARAMS[id].def;
const like = (base, o) => Object.assign({}, FB[base], {caption:undefined, origin:'user', approval:'proposed', status:'built', deprecated_by:null, hierarchy_parent:null, hierarchy_capable:0, came_from:'◆ Payer pick, a parameter made in Studio'}, o);
const isP = r => r.payer===pv('p_payer');
const LINKED = window.LINKED = {
  pf_payer:{param:'p_payer', field:like('f_hw', {id:'pf_payer', name:'Payer = ◆ Payer pick', meaning:'Keeps the payer picked in ◆ Payer pick. It is "Medicare Advantage only" with its value popped out into a parameter.', formula:'[Payer] = [◆ Payer pick]'}),
    filt:{applies:FOUR.slice(), test:(fact, r) => isP(r)}},
  pm_paid_sel:{param:'p_payer', helper:true, field:like('paid', {id:'pm_paid_sel', name:'Paid, ◆ payer', meaning:'Settled paid for the payer picked in ◆ Payer pick; zero for the others.', formula:'IF [Payer] = [◆ Payer pick] THEN [Paid amount (settled)] ELSE 0 END'}),
    meas:{fact:MEAS.paid.fact, f:r => isP(r) ? MEAS.paid.f(r) : 0, fmt:MEAS.paid.fmt}},
  pm_mm_sel:{param:'p_payer', helper:true, field:like('mm_any', {id:'pm_mm_sel', name:'Member months, ◆ payer', meaning:'Any-day member months for the payer picked in ◆ Payer pick; zero for the others.', formula:'IF [Payer] = [◆ Payer pick] THEN [Member months (any day)] ELSE 0 END'}),
    meas:{fact:MEAS.mm_any.fact, f:r => isP(r) ? MEAS.mm_any.f(r) : 0, fmt:MEAS.mm_any.fmt}},
  pm_pmpm_sel:{param:'p_payer', field:like('pmpm', {id:'pm_pmpm_sel', name:'PMPM, ◆ payer', meaning:'PMPM for the payer picked in ◆ Payer pick: a ratio of sums, recomputed at every grain, so it sits beside the all-payer PMPM.', formula:'RATIO_OF_SUMS([Paid, ◆ payer], [Member months, ◆ payer])'}),
    meas:{ratio:['pm_paid_sel','pm_mm_sel'], k:1, fmt:MEAS.pmpm.fmt}},
};
Object.entries(LINKED).forEach(([id, L]) => { FB[id] = L.field; if (L.filt) FILT[id] = L.filt; if (L.meas) MEAS[id] = L.meas; });
const usesParam = (ids, p) => ids.some(x => LINKED[x] && LINKED[x].param===p);
const consumers = p => [...state.vals, ...state.filters].filter(x => LINKED[x] && LINKED[x].param===p);
const pinned = p => (state.dash || []).filter(t => usesParam([...t.vals, ...(t.filters || [])], p));
function drives(p){
  const c = consumers(p).length, t = pinned(p).length, parts = [`${c} piece${c===1 ? '' : 's'}`];
  if (t) parts.push(`${t} pinned sheet${t===1 ? '' : 's'}`);
  return parts.join(' and ');
}
function paramHTML(p){
  const P = PARAMS[p];
  return `<span class="ppiece${LK.fresh===p ? ' snapin' : ''}" data-param="${p}" tabindex="0" role="group" aria-label="Parameter ${esc(P.name)}, set to ${esc(P.label(pv(p)))}. It drives ${drives(p)}." title="${esc(P.meaning)}">`
    + `<span class="dia" aria-hidden="true">◆</span><span class="pn">${esc(P.name)}</span>`
    + `<select data-pval="${p}" aria-label="${esc(P.name)}">${P.values.map(v => `<option value="${v}"${v===pv(p) ? ' selected' : ''}>${esc(P.label(v))}</option>`).join('')}</select>`
    + `<span class="drv">drives ${drives(p)}</span><span class="nat">${natTags('param')}</span><button class="x" data-unparam="${p}" aria-label="Take out ${esc(P.name)} and the pieces it drives">×</button></span>`;
}
function ensureWith(){
  let w = $('#snapwith');
  if (!w){ w = document.createElement('div'); w.id = 'snapwith'; w.className = 'snapwith'; w.innerHTML = `<h4><span class="kw">with</span><span class="cl">Parameters · one value, many pieces</span></h4><div class="chips" id="sh-with"></div>`; }
  if (w.parentElement!==board) board.appendChild(w);
  return w;
}
function renderWith(){
  const w = ensureWith(), ch = w.querySelector('.chips'), on = state.links.filter(p => PARAMS[p]);
  if (!SNAP.on){ // classic shelves show what the target tool shows: a parameter control or a slicer, no wires
    w.className = 'snapwith classic'; w.hidden = !on.length;
    const t = tool(), lab = t==='powerbi' ? 'Slicer on a disconnected table' : 'Parameter';
    w.querySelector('h4').innerHTML = `${lab}s <span class="small">${t==='powerbi' ? 'how Power BI builds a value you pick once: a disconnected table, a slicer and SELECTEDVALUE in each measure' : t==='tableau' ? 'a Tableau parameter control' : ''}</span>`;
    ch.innerHTML = on.map(p => `<label class="pctl">${esc(PARAMS[p].name)} <select data-pval="${p}">${PARAMS[p].values.map(v => `<option value="${v}"${v===pv(p) ? ' selected' : ''}>${esc(PARAMS[p].label(v))}</option>`).join('')}</select></label>`).join('');
    return;
  }
  w.className = 'snapwith'; w.querySelector('h4').innerHTML = `<span class="kw">with</span><span class="cl">Parameters · one value, many pieces</span>`;
  const offers = [];
  if (!on.length){
    if (state.filters.includes('f_hw')) offers.push(`<button data-mkparam="p_payer" data-from="f_hw" title="Medicare Advantage only has Heronwood baked in. This pops the value out into a parameter piece the filter plugs into.">◆ Pop “Heronwood” out into a parameter</button>`);
    else if (state.vals.length) offers.push(`<button data-mkparam="p_payer" title="${esc(PARAMS.p_payer.meaning)}">+ ◆ Payer pick</button>`);
  } else {
    if (!state.filters.includes('pf_payer')) offers.push(`<button data-lkadd="pf_payer" title="${esc(FB.pf_payer.meaning)}">+ Payer = ◆ <span class="small">only</span></button>`);
    if (!state.vals.includes('pm_pmpm_sel')) offers.push(`<button data-lkadd="pm_pmpm_sel" title="${esc(FB.pm_pmpm_sel.meaning)}">+ PMPM, ◆ payer <span class="small">Show</span></button>`);
  }
  w.hidden = !on.length && !offers.length;
  ch.innerHTML = on.map(paramHTML).join('') + (offers.length ? `<span class="snapnext"><span class="lab">${on.length ? 'plugs into' : 'make one'}</span>${offers.join('')}</span>` : '');
}
function makeParam(p, from){
  if (!state.links.includes(p)) state.links = [...state.links, p];
  if (from && PARAMS[p].baked[from]!==undefined){
    state.params = {...state.params, [p]: PARAMS[p].baked[from]};
    const i = state.filters.indexOf(from); if (i >= 0){ const f = state.filters.slice(); f.splice(i, 1, 'pf_payer'); state.filters = f; }
  }
  LK.fresh = p; LK.pulse = from ? p : null; renderAll(); tick(true);
  say(from ? `${nameOf(from)} became Payer = ◆ Payer pick, set to ${PARAMS[p].label(pv(p))}. Change the pick and everything wired to it follows.` : `◆ ${PARAMS[p].name} snapped in, set to ${PARAMS[p].label(pv(p))}.`);
}
function setParam(p, v){
  if (!PARAMS[p] || !PARAMS[p].values.includes(v) || v===pv(p)) return;
  if (SNAP.busy){ renderAll(); toast('The replay is running. Pick again once it settles.'); return; }
  state.params = {...state.params, [p]: v}; LK.pulse = p; LK.focus = `select[data-pval="${p}"]`;
  renderAll(); if (state.tab==='dash' && typeof renderDash==='function') renderDash();
  tick(true); say(`◆ ${PARAMS[p].name} is now ${PARAMS[p].label(v)}. It drives ${drives(p)}, and they all follow.`);
}
function dropParam(p){
  const pins = pinned(p).length;
  if (pins){ toast(`${PARAMS[p].name} still drives ${pins} pinned sheet${pins===1 ? '' : 's'}. Take ${pins===1 ? 'it' : 'them'} off the dashboard first.`); say(`${PARAMS[p].name} stays: it still drives ${pins} pinned sheet${pins===1 ? '' : 's'}.`); return; }
  const gone = consumers(p); LK.focus = '#snapwith button, #sh-vals .chip';
  state.links = state.links.filter(x => x!==p); state.vals = state.vals.filter(x => !gone.includes(x)); state.filters = state.filters.filter(x => !gone.includes(x));
  renderAll(); say(`${PARAMS[p].name} taken out${gone.length ? `, with the ${gone.length} piece${gone.length===1 ? '' : 's'} it drove (${gone.map(nameOf).join(', ')})` : ''}. Undo brings them back.`);
}
// a linked piece brings its parameter with it
const prevAdd = addToCanvas;
addToCanvas = function(id){
  const L = LINKED[id];
  if (L && SNAP.on && !SNAP.busy && !state.links.includes(L.param)){ state.links = [...state.links, L.param]; LK.fresh = L.param; }
  return prevAdd.apply(this, arguments);
};
// ◆ sockets on linked pieces, and the wires from each parameter to them
function sockets(){
  $$('#buildpane .shelves .chip').forEach(c => {
    const L = LINKED[c.dataset.id]; if (!L) return;
    const on = state.links.includes(L.param); c.classList.add('linked');
    if (!c.querySelector('.psock')){ const s = document.createElement('span'); s.className = 'psock' + (on ? ' on' : ''); s.textContent = '◆'; s.title = on ? `Its value comes from ◆ ${PARAMS[L.param].name}` : `Waiting for ◆ ${PARAMS[L.param].name}`; const x = c.querySelector('.x'); c.insertBefore(s, x); }
    if (LK.pulse===L.param && !reduced()) c.classList.add('lpulse');
  });
}
function drawWires(){
  let svg = $('#snapwires');
  if (!SNAP.on){ if (svg) svg.remove(); return; }
  if (!svg){ svg = document.createElementNS(NS, 'svg'); svg.id = 'snapwires'; svg.setAttribute('aria-hidden', 'true'); }
  if (svg.parentElement!==board) board.appendChild(svg);
  const B = board.getBoundingClientRect(); svg.setAttribute('width', board.scrollWidth); svg.setAttribute('height', board.scrollHeight);
  let h = '';
  $$('#snapwith .ppiece').forEach(pp => {
    const p = pp.dataset.param, a = pp.querySelector('.dia').getBoundingClientRect(), ax = a.left + a.width/2 - B.left, ay = a.top - B.top + 2;
    consumers(p).forEach(id => {
      const c = $(`#buildpane .shelves .chip[data-id="${id}"] .psock`); if (!c) return;
      const r = c.getBoundingClientRect(), bx = r.left + r.width/2 - B.left, by = r.bottom - B.top - 2;
      const up = by < ay, cy = Math.max(30, Math.abs(ay - by) * .5);
      h += `<path pathLength="100" class="${LK.pulse===p && !reduced() ? 'flow' : ''}" d="M${ax},${ay} C${ax},${ay - (up ? cy : -cy)} ${bx},${by + (up ? cy : -cy)} ${bx},${by}"/>`;
    });
  });
  svg.innerHTML = h;
}
window.addEventListener('resize', () => requestAnimationFrame(drawWires));
// wires stay faint until you point at (or focus) the parameter, so they never become noise on a busy board
const hot = on => board.classList.toggle('wirehot', on);
board.addEventListener('mouseover', e => hot(!!(e.target.closest && e.target.closest('.ppiece, .chip.linked'))));
board.addEventListener('focusin', e => hot(!!(e.target.closest && e.target.closest('.ppiece, .chip.linked'))));
board.addEventListener('mouseleave', () => hot(false));

// ------------------------------------------------------------ hierarchy stacks
const hierOf = (child, parent) => HIER.find(h => h.child===child && h.parent===parent) || {};
const SHORT = {member_month:'Members', claim_event:'Claims', claim_held:'Held', intake:'Intake'};
function stacks(){
  const rail = $('#sh-rows'); if (!rail) return;
  const chips = [...rail.querySelectorAll(':scope > .chip')];
  for (let i = 0; i < chips.length;){
    let j = i;
    while (j + 1 < chips.length && parentOf(chips[j+1].dataset.id)===chips[j].dataset.id) j++;
    const run = chips.slice(i, j + 1).map(c => c.dataset.id), top = run[0], deep = run[run.length - 1];
    const kids = childrenOf(deep).filter(k => DIM[k] && FB[k] && !state.rows.includes(k));
    const up = run.length===1 && parentOf(top) && DIM[parentOf(top)] && !state.rows.includes(parentOf(top)) ? parentOf(top) : null;
    if (run.length > 1 || kids.length || up){
      const st = document.createElement('div'); st.className = 'snapstack' + (run.length > 1 ? ' multi' : '');
      st.setAttribute('role', 'group'); st.setAttribute('aria-label', run.length > 1 ? `Hierarchy: ${run.map(nameOf).join(' › ')}` : `${nameOf(top)}, part of a hierarchy`);
      chips[i].before(st);
      chips.slice(i, j + 1).forEach((c, k) => {
        const row = document.createElement('div'); row.className = 'lvrow'; row.style.setProperty('--lv', k);
        if (k){
          const H = hierOf(run[k], run[k-1]), prop = H.approval && H.approval!=='approved';
          const lost = SNAP.teethOf(run[k-1]).filter(f => !SNAP.teethOf(run[k]).includes(f));
          row.innerHTML = `<svg class="elbow${prop ? ' proposed' : ''}" viewBox="0 0 14 24"><title>${esc(nameOf(run[k]))} rolls up to ${esc(nameOf(run[k-1]))}${H.came_from ? ' · from ' + esc(H.came_from) : ''}${prop ? ' · proposed, not yet approved' : ''}</title><path d="M3,0 V14 Q3,19 8,19 H14"/></svg>`;
          row.appendChild(c);
          if (lost.length) row.insertAdjacentHTML('beforeend', `<span class="narrow" title="${esc(nameOf(run[k]))} isn't recorded on ${esc(lost.map(f => SHORT[f]).join(' or '))} rows, so it reaches fewer facts than ${esc(nameOf(run[k-1]))}">reaches ${SNAP.teethOf(run[k]).length} of ${SNAP.teethOf(run[k-1]).length} facts</span>`);
          if (prop) row.insertAdjacentHTML('beforeend', `<span class="proptag" title="This roll-up is in the metadata rows as proposed, not approved">proposed</span>`);
        } else row.appendChild(c);
        st.appendChild(row);
      });
      const ctl = document.createElement('div'); ctl.className = 'snapctl'; st.style.setProperty('--depth', run.length - 1);
      ctl.innerHTML = kids.map(k => { const F = SNAP.fit(k); return `<button data-drill="${k}" data-after="${deep}" class="${F.ok ? '' : 'locked'}" title="${esc(F.ok ? `Drill down: ${nameOf(k)} goes under ${nameOf(deep)}. Its sockets show the facts it reaches.` : (F.plain || F.why))}" aria-label="Drill down to ${esc(nameOf(k))}${F.ok ? '' : ', locked'}">▾ ${esc(nameOf(k))}${F.ok ? '' : ' 🔒'}</button>`; }).join('')
        + (run.length > 1 ? `<button data-rollup="${deep}" title="Roll up: take ${esc(nameOf(deep))} off the stack" aria-label="Roll up from ${esc(nameOf(deep))}">▴ roll up</button>` : '')
        + (up ? (() => { const F = SNAP.fit(up); return `<button data-rollto="${up}" data-from="${top}" class="${F.ok ? '' : 'locked'}" title="${esc(F.ok ? `Roll up: ${nameOf(top)} becomes ${nameOf(up)}` : (F.plain || F.why))}" aria-label="Roll up to ${esc(nameOf(up))}">▴ ${esc(nameOf(up))}</button>`; })() : '')
        + `<span class="nat">${natTags('hier_drill')}</span>`;
      st.appendChild(ctl);
    }
    i = j + 1;
  }
}
// classic shelves: the tools' own drill (+ to go down, − to come up), no stacking and no reach locks
function classicDrill(){
  $$('#sh-rows .chip').forEach(c => {
    const id = c.dataset.id, kid = childrenOf(id).find(k => DIM[k] && !state.rows.includes(k)), par = parentOf(id);
    const btns = (kid ? `<button class="cdrill" data-drill="${kid}" data-after="${id}" title="Drill down to ${esc(nameOf(kid))}" aria-label="Drill down to ${esc(nameOf(kid))}">+</button>` : '')
      + (par && state.rows.includes(par) && !childrenOf(id).some(k => state.rows.includes(k)) ? `<button class="cdrill" data-rollup="${id}" title="Roll up" aria-label="Roll up from ${esc(nameOf(id))}">−</button>` : '');
    if (btns && !c.querySelector('.cdrill')) c.querySelector('.x').insertAdjacentHTML('beforebegin', btns);
  });
}
function drill(kid, after){
  const F = SNAP.on ? SNAP.fit(kid) : {ok:true};
  if (!F.ok){ addToCanvas(kid); return; } // the refusal, with its fix, comes from the snap piece's own path
  const i = state.rows.indexOf(after), r = state.rows.slice(); r.splice(i + 1, 0, kid); state.rows = r;
  SNAP.fresh = kid; state.sel = kid; LK.focus = `#sh-rows .chip[data-id="${kid}"]`; renderAll(); tick(true); say(`Drilled down to ${nameOf(kid)}. ${SNAP.sentence()}`);
}
function rollup(id){ const par = parentOf(id); state.rows = state.rows.filter(x => x!==id); LK.focus = `#sh-rows .chip[data-id="${par}"]`; renderAll(); tick(true); say(`Rolled up: ${nameOf(id)} taken off. ${SNAP.sentence()}`); }
function rollto(up, from){
  const F = SNAP.fit(up); if (!F.ok){ addToCanvas(up); return; }
  state.rows = state.rows.map(x => x===from ? up : x); SNAP.fresh = up; LK.focus = `#sh-rows .chip[data-id="${up}"]`; renderAll(); tick(true); say(`Rolled up to ${nameOf(up)}. ${SNAP.sentence()}`);
}

// ------------------------------------------------------------ events
board.addEventListener('click', e => {
  const t = e.target.closest('[data-drill],[data-rollup],[data-rollto],[data-mkparam],[data-lkadd],[data-unparam]'); if (!t) return;
  e.stopPropagation(); e.preventDefault();
  if (SNAP.busy) return;
  const d = t.dataset;
  if (d.drill) drill(d.drill, d.after); else if (d.rollup) rollup(d.rollup); else if (d.rollto) rollto(d.rollto, d.from);
  else if (d.mkparam) makeParam(d.mkparam, d.from); else if (d.lkadd) addToCanvas(d.lkadd); else if (d.unparam) dropParam(d.unparam);
}, true);
document.addEventListener('change', e => { const s = e.target.closest && e.target.closest('select[data-pval]'); if (s) setParam(s.dataset.pval, s.value); });
// pieces inside a parameter keep their own keys (the select needs arrows, the piece must not be dragged by them)
board.addEventListener('keydown', e => { if (e.target.closest && e.target.closest('.ppiece') && e.target.tagName==='SELECT') e.stopPropagation(); }, true);

// ------------------------------------------------------------ after every Build render
const prevRender = renderBuild;
renderBuild = function(){
  prevRender.apply(this, arguments);
  try {
    const act = document.activeElement, fid = act && act.classList && act.classList.contains('chip') ? act.dataset.id : null;
    if (!SNAP.busy){ const need = [...state.vals, ...state.filters].map(x => LINKED[x] && LINKED[x].param).filter(p => p && !state.links.includes(p)); if (need.length) state.links = [...state.links, ...new Set(need)]; }
    renderWith();
    if (SNAP.on){ stacks(); sockets(); } else { classicDrill(); drawWires(); }
    if (LK.focus){ const f = $(LK.focus); LK.focus = null; if (f){ f.focus(); } }
    else if (fid && document.activeElement!==act){ const c = $(`#buildpane .shelves .chip[data-id="${fid}"]`); c && c.focus(); } // moving a piece into a stack keeps its focus
    requestAnimationFrame(() => { drawWires(); LK.pulse = null; LK.fresh = null; setTimeout(() => $$('.lpulse,#snapwith .snapin').forEach(x => x.classList.remove('lpulse', 'snapin')), 900); });
  } catch (err) { console.error('links', err); }
};
// the dashboard gets the same control: one pick, every pinned sheet that plugs into it
if (typeof renderDash==='function'){
  const prevDash = renderDash;
  renderDash = function(){
    prevDash.apply(this, arguments);
    const used = Object.keys(PARAMS).filter(p => pinned(p).length), host = $('#dashfocus'); if (!host || !used.length) return;
    host.insertAdjacentHTML('afterbegin', used.map(p => `<div class="note dashparam"><span class="dia">◆</span><b>${esc(PARAMS[p].name)}</b> <select data-pval="${p}" aria-label="${esc(PARAMS[p].name)}">${PARAMS[p].values.map(v => `<option value="${v}"${v===pv(p) ? ' selected' : ''}>${esc(PARAMS[p].label(v))}</option>`).join('')}</select> drives ${pinned(p).length} pinned sheet${pinned(p).length===1 ? '' : 's'}: change it once and each one follows.</div>`).join(''));
  };
}
// the replay snaps parameters in after the rails, so their wires connect to pieces already waiting for them
(SNAP.extras = SNAP.extras || []).push({
  save: () => state.links.slice(), clear: () => { state.links = []; }, restore: l => { state.links = l; },
  play: async (l, {wait, stopped}) => { for (const p of l){ if (stopped()) return; state.links = [...state.links, p]; LK.fresh = p; LK.pulse = p; renderAll(); tick(true); await wait(700); } },
});
Object.assign(LK, {PARAMS, LINKED, makeParam, setParam, dropParam, drill, rollup, rollto, drawWires});
if (typeof renderAll==='function') renderAll();
})();
