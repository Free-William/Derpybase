// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Pull: the board leans toward what a piece usually goes with.
//
// 1. While you hold a piece, a few live lines run from it to its strongest partners: a ghost piece in the rail it
//    would land in, or the partner itself if it's already on the board. Each line ends in a tag saying why. The
//    reasons come from three places, all already in the store or the page:
//      - the join graph and the dictionary's pairings ("needs Month", "use with", "rolls up to"),
//      - sheets that used them together (the pinned dashboard and the starter sheets),
//      - the data itself, for Member: the share of members who carry each tall-side attribute.
//    Partners that wouldn't fit the board (or the piece) are left out, so a line never points at a refusal. At most
//    four lines, drawn faint, gone on drop. A piece added without dragging (double-click, Enter, "fits next") gets the
//    same lines for a moment, from where it landed.
// 2. Member's attributes, stacked under it. The tall side keeps one row per member, attribute and value (the index
//    behind the key set). With Member on the board, a drawer under it lists those attributes by where they're
//    recorded (member months, claims, derived, holds), nests declared roll-ups (Payer › Plan, Specialty › Provider),
//    and opens each to its top values with member counts. Every attribute can go on the board as a dimension ("by"),
//    and every value can narrow the members ("only members with …", one key-set term).
//
// Runs after snap.js and links.js; uses their exports and app.html's globals. Nothing here computes a number the
// engine doesn't: counts come from keyIndex(), which the key set already uses.
(function(){
'use strict';
if (!window.SNAP || !window.LINKS || typeof state === 'undefined' || !document.querySelector('.shelves')) return;
const board = $('.shelves'), NS = 'http://www.w3.org/2000/svg';
const {say, tick, nameOf} = SNAP;
const reduced = () => SNAP.reduced();
const PULL = window.PULL = {max:4, on:null, keep:null, open:false, openAttr:{}};
const onBoard = () => new Set([...state.rows, ...state.vals, ...state.filters]);

// ------------------------------------------------------------ support table
if (window.DViz && DViz.NATIVE && DViz.NATIVE.feature){
  const N = (tableau, powerbi, note) => ({tableau, powerbi, note, needs:['rows']});
  Object.assign(DViz.NATIVE.feature, {
    pull: N('drawn', 'drawn', {tableau:'Show Me suggests chart types for the fields you picked; nothing points at related fields while you drag', powerbi:'no live lines to related fields while you drag'}),
    tall_attrs: N('drawn', 'drawn', {tableau:'attributes arrive as columns of a member table; a tall attribute table needs a pivot or a relationship per attribute', powerbi:'attributes arrive as columns of a member table; a tall attribute table needs a pivot or a bridge table'}),
  });
}

// ------------------------------------------------------------ associations
// the sheets we can learn "used together" from: whatever is pinned now, plus the starter sheets the AI plans
function sheets(){
  const out = (state.dash || []).map(t => [...t.rows, ...t.vals, ...(t.filters || [])]);
  if (!sheets.starter){
    sheets.starter = [];
    try { for (const ask of ['', 'cost and care network across both layers']) (agentPlan(ask).tiles || []).forEach(t => t.rows && sheets.starter.push([...t.rows, ...t.vals, ...(t.filtersExtra || [])])); } catch (e) {}
  }
  return out.concat(sheets.starter);
}
// tall side: attribute -> {members carrying it, share}
const DIM_OF_ATTR = {payer:'payer', plan:'plan', age_band:'age_band', dual:'dual', dx:'dx', bill_kind:'bill_kind', specialty:'specialty', provider:'provider', claim_status:'claim_status'};
function attrShare(){
  const {idx, all} = keyIndex(), out = {};
  Object.keys(KEY_ATTRS).forEach(a => { const s = new Set(Object.values(idx[a] || {}).flatMap(x => [...x])); out[a] = {n: s.size, share: all.size ? s.size / all.size : 0, values: Object.keys(idx[a] || {}).length}; });
  return out;
}
// what tells members apart: for each attribute, PMPM per value (settled paid over member months of the members who
// carry it, values with 10+ members), and the ratio of the highest to the lowest. Coverage near 100% says nothing.
function memberSpread(){
  const ck = state.cutoff; if (memberSpread.c && memberSpread.c.ck===ck) return memberSpread.c.v;
  const {idx} = keyIndex(), paid = {}, mm = {}, out = {};
  factRows('claim_event').forEach(r => { if (r.member_key) paid[r.member_key] = (paid[r.member_key] || 0) + (MEAS.paid.f(r) || 0); });
  factRows('member_month').forEach(r => { mm[r.member_key] = (mm[r.member_key] || 0) + (MEAS.mm_any.f(r) || 0); });
  Object.keys(DIM_OF_ATTR).forEach(a => {
    const per = Object.entries(idx[a] || {}).filter(([, ks]) => ks.size >= 10).map(([v, ks]) => { let p = 0, m = 0; ks.forEach(k => { p += paid[k] || 0; m += mm[k] || 0; }); return [v, m ? p / m : null]; }).filter(x => x[1] > 0);
    if (per.length >= 2){ const vs = per.map(x => x[1]); out[a] = {x: Math.max(...vs) / Math.min(...vs), per}; }
  });
  memberSpread.c = {ck, v: out}; return out;
}
// can a partner join the board once id is on it? (both ways for a measure and a dimension)
function partnerFits(id, p){
  const F = SNAP.fit(p); if (!F.ok || F.dup) return false;
  const a = SNAP.kindOf(id), b = SNAP.kindOf(p);
  if (a==='dim' && b==='meas') return DIM[id] ? dimOK(id, p) : true;
  if (a==='meas' && b==='dim') return DIM[p] ? dimOK(p, id) : true;
  return true;
}
function assoc(id){
  const S = {}, add = (p, w, why) => { if (p===id || !FB[p]) return; const s = S[p] = S[p] || {id:p, score:0, why:[]}; s.score += w; if (why && !s.why.includes(why)) s.why.push(why); };
  PAIRS.forEach(r => {
    if (r.kind==='avoid_with') return; // and removed outright below, whatever else suggests it
    const w = r.kind==='needs' ? 3 : 2;
    if (r.from===id) add(r.to, w, r.kind==='needs' ? 'needs it' : 'use with');
    if (r.to===id) add(r.from, w - .5, r.kind==='needs' ? 'needs it' : 'use with');
  });
  if (parentOf(id)) add(parentOf(id), 1.5, 'rolls up to');
  childrenOf(id).forEach(c => add(c, 1.5, 'drills to'));
  const co = {}; sheets().forEach(sh => { if (sh.includes(id)) sh.forEach(p => { if (p!==id) co[p] = (co[p] || 0) + 1; }); });
  Object.entries(co).forEach(([p, n]) => add(p, n, `together in ${n} sheet${n===1 ? '' : 's'}`));
  if (id==='member_key'){
    const A = attrShare();
    const SP = memberSpread();
    Object.entries(DIM_OF_ATTR).forEach(([a, d]) => {
      if (SP[a] && SP[a].x >= 1.2) add(d, 1 + Math.log2(SP[a].x), `PMPM spreads ${SP[a].x.toFixed(1)}× across it`);
      else if (A[a] && A[a].share && A[a].share < .9) add(d, 2 * A[a].share, `on ${Math.round(100 * A[a].share)}% of members`);
    });
  }
  PAIRS.forEach(r => { if (r.kind==='avoid_with' && (r.from===id || r.to===id)) delete S[r.from===id ? r.to : r.from]; }); // the dictionary's "avoid with" always wins
  Object.values(S).forEach(s => s.score += .02 * (REFS[s.id] || 0)); // ties go to the more referenced field
  const on = onBoard();
  PAIRS.forEach(r => { if (r.kind==='avoid_with'){ if (on.has(r.from)) delete S[r.to]; if (on.has(r.to)) delete S[r.from]; } }); // nor with anything already on the board
  return Object.values(S).filter(s => FB[s.id].status==='built' && FB[s.id].sensitivity!=='restricted' && (on.has(s.id) || partnerFits(id, s.id)))
    .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id)).slice(0, PULL.max);
}
PULL.assoc = assoc;

// ------------------------------------------------------------ the lines
let svg = null, ghosts = [], from = null;
function ensureSvg(){
  if (!svg){ svg = document.createElementNS(NS, 'svg'); svg.id = 'snappull'; svg.setAttribute('aria-hidden', 'true'); document.body.appendChild(svg); }
  return svg;
}
function clearPull(){
  ghosts.forEach(g => g.remove()); ghosts = []; if (svg) svg.innerHTML = ''; PULL.on = null; from = null;
  $$('#buildpane .chip.pulled').forEach(c => c.classList.remove('pulled'));
}
// targets: the partner's own piece if it's on the board, else a ghost piece at the end of its rail
function showPull(id, origin){
  clearPull(); clearTimeout(PULL.keep); if (!SNAP.on || SNAP.busy) return;
  const A = assoc(id).filter(a => inProject(a.id)); if (!A.length) return; // offers come from the project set (picker/)
  PULL.on = id; from = origin;
  A.forEach(a => {
    const live = $(`#buildpane .shelves .chip[data-id="${a.id}"]`);
    if (live){ live.classList.add('pulled'); ghosts.push(Object.assign(document.createElement('i'), {hidden:true})); a.el = live; return; }
    const rail = $(`.shelf[data-shelf="${SNAP.home(a.id)}"] .chips`); if (!rail) return;
    const g = document.createElement('button'); g.className = 'snapghost'; g.dataset.pullAdd = a.id; g.dataset.pullFrom = id;
    g.title = `${nameOf(a.id)}: ${a.why.join('; ')}`; g.innerHTML = `+ ${esc(nameOf(a.id))} <span class="why">${esc(a.why[0])}</span>`;
    rail.appendChild(g); ghosts.push(g); a.el = g;
    $$(`.snapnext [data-snapadd="${a.id}"]`).forEach(x => { x.hidden = true; ghosts.push({remove: () => { x.hidden = false; }}); }); // one offer per partner, the one with its reason
  });
  PULL.targets = A; draw();
}
function draw(){
  if (!PULL.on || !PULL.targets) return;
  const s = ensureSvg(), o = typeof from==='function' ? from() : from; if (!o){ clearPull(); return; }
  s.setAttribute('width', innerWidth); s.setAttribute('height', innerHeight);
  s.innerHTML = PULL.targets.filter(a => a.el && document.contains(a.el)).map((a, i) => {
    const r = a.el.getBoundingClientRect(), tx = r.left + Math.min(14, r.width / 2), ty = r.top + r.height / 2;
    const mx = (o.x + tx) / 2, k = Math.max(.15, 1 - i * .2);
    return `<path class="pl" style="--k:${k}" d="M${o.x},${o.y} Q${mx},${Math.min(o.y, ty) - 40} ${tx},${ty}"/><circle class="pd" style="--k:${k}" cx="${tx}" cy="${ty}" r="3.5"/>`;
  }).join('');
}
window.addEventListener('scroll', () => requestAnimationFrame(draw), true);
window.addEventListener('resize', () => requestAnimationFrame(draw));

// while a piece is held: follow the pointer
let ptr = null;
document.addEventListener('dragstart', e => {
  if (!SNAP.on || SNAP.busy) return;
  const el = e.target.closest && e.target.closest('#tree .obj, #buildpane .shelves .chip'); if (!el || !FB[el.dataset.id]) return;
  const id = el.dataset.id, r = el.getBoundingClientRect(); ptr = {x: r.left + 20, y: r.top + r.height / 2};
  clearTimeout(PULL.keep); PULL.dropped = false; PULL.fromBoard = !!el.closest('.shelves');
  // a piece that won't fit gets the refusal forecast, not lines toward partners it can't reach with
  if (!PULL.fromBoard && !SNAP.fit(id).ok){ clearPull(); return; }
  setTimeout(() => showPull(id, () => ptr), 0); // after snap.js has set up its drag
}, false);
document.addEventListener('dragover', e => { if (!PULL.on || !ptr) return; ptr = {x: e.clientX, y: e.clientY}; if (!draw.q){ draw.q = requestAnimationFrame(() => { draw.q = 0; draw(); }); } }, true);
document.addEventListener('drop', () => { PULL.dropped = true; }, true);
document.addEventListener('dragend', () => {
  const id = PULL.on; ptr = null; clearPull();
  // it landed (a real drop onto the board, not a cancel): the same lines for a moment from where it sits
  if (id && PULL.dropped && onBoard().has(id)) setTimeout(() => afterSnap(id), 60);
  PULL.dropped = false;
}, true);
function afterSnap(id){
  if (!$(`#buildpane .shelves .chip[data-id="${id}"]`)) return;
  showPull(id, () => { const c = $(`#buildpane .shelves .chip[data-id="${id}"]`); if (!c) return null; const r = c.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; });
  clearTimeout(PULL.keep); PULL.keep = setTimeout(() => { if (PULL.on!==id || SNAP.drag) return; if (!board.matches(':hover') && !ghostFocused()) clearPull(); else fadeLater(id); }, 3200);
}
const ghostFocused = () => !!(document.activeElement && document.activeElement.closest && document.activeElement.closest('.snapghost'));
function fadeLater(id){ clearTimeout(PULL.keep); PULL.keep = setTimeout(() => { if (PULL.on!==id || SNAP.drag) return; if (ghostFocused()) fadeLater(id); else clearPull(); }, 2400); }
// keyboard: P on a focused piece shows its pull lines and ghosts; Tab reaches the ghosts while they're up
board.addEventListener('keydown', e => {
  const c = e.target.classList && e.target.classList.contains('chip') ? e.target : null;
  if (!c || !SNAP.on || (e.key!=='p' && e.key!=='P') || e.altKey || e.ctrlKey || e.metaKey) return;
  e.preventDefault(); afterSnap(c.dataset.id); const g = $('.snapghost'); say(PULL.targets && PULL.targets.length ? `${nameOf(c.dataset.id)} usually goes with ${PULL.targets.map(a => `${nameOf(a.id)} (${a.why[0]})`).join(', ')}.${g ? ' Tab to add one.' : ''}` : `No strong partners for ${nameOf(c.dataset.id)} on this board.`);
});
board.addEventListener('mouseleave', () => { if (PULL.on && !SNAP.drag) fadeLater(PULL.on); });

// ------------------------------------------------------------ Member's tall-side attributes, stacked under it
const GROUPS = [['Recorded on member months', ['payer', 'age_band', 'dual']], ['Recorded on claims', ['dx', 'bill_kind', 'specialty', 'claim_status']], ['Derived', ['cost_band']], ['Holds', ['hold']]];
const KIDS = {payer:['plan'], specialty:['provider']}; // declared roll-ups among the attributes (HIER), nested one level deeper
function tallHTML(){
  const A = attrShare(), {idx} = keyIndex(), ks = new Set((state.keyset || []).map(c => c.attr + '=' + c.value));
  const row = (a, depth) => {
    const d = DIM_OF_ATTR[a], info = A[a] || {n:0, share:0, values:0}, open = !!PULL.openAttr[a];
    const canBy = d && DIM[d] && !state.rows.includes(d) && SNAP.fit(d).ok;
    const vals = open ? Object.entries(idx[a] || {}).map(([v, s]) => [v, s.size]).sort((x, y) => y[1] - x[1]).slice(0, 4) : [];
    return `<div class="tattr" style="--d:${depth}" data-attr="${a}">`
      + `<button class="tog" data-tallopen="${a}" aria-expanded="${open}" aria-label="${open ? 'Hide' : 'Show'} the top values of ${esc(KEY_ATTRS[a])}">${open ? '▾' : '▸'}</button>`
      + `<span class="tn">${esc(KEY_ATTRS[a])}</span><span class="bar" title="${info.n} members carry it (${Math.round(100 * info.share)}%)"><i style="width:${Math.round(100 * info.share)}%"></i></span><span class="tc">${Math.round(100 * info.share)}% · ${info.values} value${info.values===1 ? '' : 's'}</span>`
      + (canBy ? `<button class="tby" data-tallby="${d}" title="Put ${esc(nameOf(d))} on the board as a dimension">by</button>` : d && DIM[d] && !state.rows.includes(d) ? (() => { const F = SNAP.fit(d); return `<span class="tlock" tabindex="0" role="note" title="${esc(F.plain || F.why || '')}" aria-label="${esc(KEY_ATTRS[a])} can't go on the board here: ${esc(F.plain || F.why || '')}">by 🔒</span>`; })() : '')
      + `</div>`
      + vals.map(([v, n]) => `<div class="tval" style="--d:${depth + 1}"><span>${esc(a==='payer' ? (SRC_NAME[v] || v) : v)}</span><span class="tc">${n} member${n===1 ? '' : 's'}</span>${ks.has(a + '=' + v) ? '<span class="tc on">in the key set</span>' : `<button class="tonly" data-tallonly="${esc(a)}" data-v="${esc(v)}" title="Keep only members with ${esc(KEY_ATTRS[a])} = ${esc(v)}: one key-set term on the tall side" aria-label="Only members with ${esc(KEY_ATTRS[a])} = ${esc(a==='payer' ? (SRC_NAME[v] || v) : v)}">${(state.keyset || []).some(c => c.attr===a) ? 'or these' : 'only these'}</button>`}</div>`).join('')
      + (KIDS[a] || []).map(k => row(k, depth + 1)).join('');
  };
  return `<div class="tallhead"><b>Tall side</b> · one row per member, attribute and value <span class="nat">${natTagsT()}</span></div>`
    + GROUPS.map(([g, as]) => `<div class="tgroup"><div class="tg">${esc(g)}</div>${as.map(a => row(a, 0)).join('')}</div>`).join('');
}
function natTagsT(){
  if (!window.DViz || !DViz.native) return '';
  return ['tableau', 'powerbi'].map(t => { const n = DViz.native('feature', 'tall_attrs', t); return `<i class="vn vn-${n.level}" title="${esc(DViz.TOOLS[t] + ': ' + n.level + ' (' + n.note + ')')}">${t==='tableau' ? 'T' : 'PBI'}</i>`; }).join('');
}
function renderTall(){
  const c = $('#sh-rows .chip[data-id="member_key"]'); if (!c || !SNAP.on) return;
  const host = c.closest('.lvrow') || c;
  let w = document.createElement('div'); w.className = 'snaptall' + (PULL.open ? ' open' : '');
  const n = Object.keys(KEY_ATTRS).length;
  w.innerHTML = `<button class="tallbtn" data-talltoggle aria-expanded="${PULL.open}">${PULL.open ? '▾' : '▸'} ${n} attributes per member</button>` + (PULL.open ? `<div class="talls">${tallHTML()}</div>` : '');
  const wrap = document.createElement('div'); wrap.className = 'snaptallwrap'; host.before(wrap); wrap.appendChild(host); wrap.appendChild(w);
}
board.addEventListener('click', e => {
  const t = e.target.closest('[data-talltoggle],[data-tallopen],[data-tallby],[data-tallonly],[data-pull-add]'); if (!t) return;
  e.stopPropagation(); e.preventDefault(); if (SNAP.busy) return;
  const d = t.dataset; if (!d.pullAdd) clearPull();
  if ('talltoggle' in d){ PULL.open = !PULL.open; PULL.focus = '[data-talltoggle]'; renderBuild(); say(PULL.open ? 'Member’s attributes shown, by where each is recorded.' : 'Member’s attributes folded.'); }
  else if (d.tallopen){ PULL.openAttr[d.tallopen] = !PULL.openAttr[d.tallopen]; PULL.focus = `[data-tallopen="${d.tallopen}"]`; renderBuild(); }
  else if (d.tallby){ PULL.focus = `#sh-rows .chip[data-id="${d.tallby}"]`; addToCanvas(d.tallby); }
  else if (d.tallonly){ const same = (state.keyset || []).some(c => c.attr===d.tallonly); state.keyset = [...(state.keyset || []), {op: same ? 'OR' : 'AND', attr:d.tallonly, value:d.v}]; PULL.focus = `[data-tallopen="${d.tallonly}"]`; renderAll(); tick(true); say(`Key set: ${ksText()}. ${evalKeyset() ? evalKeyset().size + ' members.' : ''}`); }
  else if (d.pullAdd){ const id = d.pullAdd; clearPull(); addToCanvas(id); }
}, true);

// ------------------------------------------------------------ after every Build render
let prev = onBoard();
const prevRender = renderBuild;
renderBuild = function(){
  const keepFocus = PULL.focus; PULL.focus = null;
  prevRender.apply(this, arguments);
  try {
    const act = document.activeElement;
    renderTall();
    if (keepFocus){ const f = $(keepFocus); f && f.focus(); }
    else if (act && act!==document.activeElement && act.classList && act.classList.contains('chip') && document.contains(act)) act.focus(); // the drawer's wrap moved Member
    // a piece that arrived without a drag (double-click, Enter, fits next, a ghost) gets its lines for a moment
    const now = onBoard(), added = [...now].filter(x => !prev.has(x)); prev = now;
    if (PULL.on && !SNAP.drag && !added.length) requestAnimationFrame(() => { if (PULL.targets) PULL.targets.forEach(a => { if (a.el && !document.contains(a.el)) a.el = $(`#buildpane .shelves .chip[data-id="${a.id}"]`); }); draw(); });
    if (added.length===1 && !SNAP.busy && !SNAP.drag && SNAP.on && !HIST.restoring) requestAnimationFrame(() => afterSnap(added[0])); // not on undo
    if (PULL.on && SNAP.drag && ptr) requestAnimationFrame(() => showPull(PULL.on, () => ptr)); // a re-render mid-hold rebuilds its ghosts
    if (SNAP.busy || !SNAP.on) clearPull();
  } catch (err) { console.error('pull', err); }
};
Object.assign(PULL, {showPull, clearPull, afterSnap, sheets, attrShare, memberSpread});
renderAll();
})();
