// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Dashboard slicers and click-to-cross-filter for DERPYBase Studio's Dashboard tab.
//  - Slicers: a strip above the tiles. A slicer on a dimension becomes one more FILT entry, applied only to the tiles
//    whose facts that dimension reaches (DIM, the same join graph dimOK() reads). A tile it can't reach keeps its
//    numbers and says why on a badge; it is never filtered halfway (a ratio filtered on one side only would be wrong).
//  - Cross-filter: clicking a mark (bar, point, treemap or icicle block, heatmap cell, Sankey node, donut slice) or a
//    table row sets state.dashFocus, a temporary slicer on ALL of the mark's dimension values (a bar for Heronwood in
//    2024-03 is Payer = Heronwood AND Month = 2024-03). It is row-level and follows the slicer reach rule: a tile is
//    filtered only if every picked dimension reaches every fact it reads, otherwise it is untouched and says why. The
//    source tile keeps every mark and highlights the pick. Ctrl or Cmd adds marks (OR across marks); Esc or Clear resets.
//    "Members who ever had X" (member-level) stays available as an explicit key-set term in Build.
// Runs after app.html's script and the snap modules, and wraps their globals the way snap.js does: withSpec (applies
// slicers and the cross-filter per tile), dvCtx (a tile mark carries every dimension value of its cell), runQuery and
// receiptHTML (the receipt names the dashboard filters), renderDash (draws the intro, strip, badges and highlight),
// vizPie and vizTree (marks get the data-cfd / data-cfv attributes the chart engine already puts on its own marks).
// Nothing is computed a new way.
'use strict';
(function(){
if (typeof renderDash !== 'function' || typeof withSpec !== 'function') return;
const DS = window.DASH = {cf: null, now: null};
state.slicers = state.slicers || [];
const ENT = {member_month:'member months', claim_event:'claims', claim_held:'held chains', intake:'intake rows'};
const RANGE = ['month', 'year'];
const OFFER = ['payer', 'month', 'year', 'plan', 'age_band', 'sex', 'dual', 'specialty', 'provider', 'bill_kind', 'claim_status', 'settle_rule', 'dx'].filter(d => DIM[d]);
const nameOf = d => KEY_ATTRS[d] || (FB[d] && (FB[d].caption || FB[d].name)) || d;
// a mark cross-filters on the dimensions a slicer could take; a restricted dimension (ZIP3) never becomes a filter
const cfAble = d => !!(d && OFFER.includes(d) && !(FB[d] && FB[d].sensitivity === 'restricted'));
const and = xs => xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1];
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const valLab = (d, v) => lab(d, v);

// ------------------------------------------------------------------ slicer model
// The values of a dimension at one knowledge cutoff, or with none given, at every cutoff the dashboard's tiles use.
const dashCuts = () => { const c = [...new Set(state.dash.map(t => t.cutoff).filter(Boolean))]; return c.length ? c : [state.cutoff]; };
DS.valuesOf = function(d, cut){
  const cuts = cut ? [cut] : dashCuts(), key = cuts.join(',') + '|' + d; if (DS.valuesOf.cache[key]) return DS.valuesOf.cache[key];
  const s = new Set(), save = state.cutoff;
  try { for (const c of cuts){ state.cutoff = c; for (const f of Object.keys(DIM[d])) for (const r of factRows(f)){ const v = DIM[d][f][1](r); if (v != null) s.add(String(v)); } } }
  finally { state.cutoff = save; }
  const out = [...s].sort((a, b) => RANGE.includes(d) ? a.localeCompare(b) : valLab(d, a).localeCompare(valLab(d, b), 'en', {numeric: true}));
  return DS.valuesOf.cache[key] = out;
};
DS.valuesOf.cache = {};
const isRange = s => RANGE.includes(s.dim);
// Whether a slicer narrows anything at a tile's own cutoff (a range covering every month that cutoff has filters
// nothing). With no cutoff given: at any cutoff the dashboard's tiles use.
DS.activeAt = (s, cut) => isRange(s) ? (() => { const v = DS.valuesOf(s.dim, cut); return !!(s.lo && s.hi) && v.length > 0 && (s.lo > v[0] || s.hi < v[v.length - 1]); })() : !!(s.values && s.values.length);
DS.active = (s, cut) => cut ? DS.activeAt(s, cut) : dashCuts().some(c => DS.activeAt(s, c));
DS.pass = (s, v) => isRange(s) ? String(v) >= s.lo && String(v) <= s.hi : s.values.includes(String(v));
DS.find = d => state.slicers.find(s => s.dim === d);
DS.text = s => {
  if (!DS.active(s)) return 'All';
  if (isRange(s)) return s.lo === s.hi ? valLab(s.dim, s.lo) : `${valLab(s.dim, s.lo)} to ${valLab(s.dim, s.hi)}`;
  return s.values.length === 1 ? valLab(s.dim, s.values[0]) : `${valLab(s.dim, s.values[0])} +${s.values.length - 1}`;
};
// One FILT entry per slicer dimension, exactly like a predefined filter: it applies to the facts the dimension reaches.
const fid = d => 'dsl:' + d;
OFFER.forEach(d => { FILT[fid(d)] = {applies: Object.keys(DIM[d]), slicer: d, test: (fact, r) => { const s = DS.find(d); return !s || !DS.active(s, state.cutoff) || DS.pass(s, DIM[d][fact][1](r)); }}; });
// The cross-filter is one more FILT entry, like a slicer on several dimensions at once: a row passes when it matches
// every dimension value of at least one picked mark (AND within a mark, OR across marks). It applies to the facts all
// the picked dimensions reach; a tile is given it only when those are all the facts it reads (DS.plan).
const FACTS = ['member_month', 'claim_event', 'claim_held', 'intake'];
FILT['dsl:cf'] = {get applies(){ const C = DS.cf; return C ? FACTS.filter(f => C.dims.every(d => DIM[d][f])) : []; }, cross: true,
  test: (fact, r) => { const C = DS.cf; return !C || C.picks.some(p => Object.keys(p).every(d => String(DIM[d][fact][1](r)) === p[d])); }};
// A picked mark is {dimension: value}; its words, and the words of several (OR)
const pickKey = p => JSON.stringify(Object.keys(p).sort().map(d => [d, p[d]]));
const pickText = p => Object.keys(p).map(d => `${nameOf(d)} = ${valLab(d, p[d])}`).join(' and ');
const cfText = ps => ps.length > 1 ? ps.map(p => Object.keys(p).length > 1 ? `(${pickText(p)})` : pickText(p)).join(' or ') : pickText(ps[0]);
const cfShort = ps => ps.map(p => Object.keys(p).map(d => valLab(d, p[d])).join(' · ')).join(' or ');
const cfDims = ps => [...new Set(ps.flatMap(p => Object.keys(p)))];
// The dashboard focus has two kinds:
//  - rows: picked marks, {picks: [{dim: value}]}, a temporary slicer (row-level), set by a click on a mark or table row;
//  - members: a member set, {kind: 'members', attr, values, label}, a key-set term (atomSet over KEY_ATTRS), set by the
//    Flows tab ("members who made this move") or any caller of DASH.focusMembers. It keeps only the members in the set,
//    on every fact that carries member_key; a tile that reads intake rows (no member key) is untouched and says why.
// A focus written the old way, {attr, value(s)} with no picks, is a member set.
DS.focus = function(F){ F = F === undefined ? state.dashFocus : F; if (!F) return null;
  if (F.picks && F.picks.length) return {kind: 'rows', picks: F.picks, dims: cfDims(F.picks), src: F.src};
  if (F.attr && KEY_ATTRS[F.attr]){ const values = (F.values || [F.value]).filter(v => v != null).map(String); if (values.length) return {kind: 'members', attr: F.attr, values, label: F.label || null, dims: [F.attr], src: F.src}; }
  return null; };
const MEMBER_FACTS = ['member_month', 'claim_event', 'claim_held'];
const fText = f => f.kind === 'members' ? (f.label || `members with ${nameOf(f.attr)} = ${f.values.map(v => valLab(f.attr, v)).join(' or ')}`) : cfText(f.picks);
const fShort = f => f.kind === 'members' ? (f.label || `members: ${f.values.map(v => valLab(f.attr, v)).join(' or ')}`) : cfShort(f.picks);
DS.cfText = cfText; DS.fText = fText;
// Hooks for other tabs (flow.js): put a member set or picked rows on the dashboard as its focus. src is a tile id or null.
DS.focusMembers = function(attr, values, opts){ opts = opts || {}; values = [].concat(values).filter(v => v != null).map(String);
  state.dashFocus = values.length && KEY_ATTRS[attr] ? {kind: 'members', attr, value: values[0], values, label: opts.label || null, src: opts.src == null ? null : opts.src} : null;
  if (state.tab === 'dash') renderDash(); return state.dashFocus; };
DS.focusRows = function(picks, opts){ opts = opts || {}; picks = (picks || []).map(clean).filter(Boolean);
  const d0 = picks.length ? Object.keys(picks[0])[0] : null;
  state.dashFocus = picks.length ? {picks, src: opts.src == null ? null : opts.src, attr: d0, value: picks[0][d0], values: picks.map(p => p[d0])} : null;
  if (state.tab === 'dash') renderDash(); return state.dashFocus; };

// Which facts a tile reads, and whether a dimension reaches all of them.
DS.factsOf = spec => [...new Set(spec.vals.filter(v => MEAS[v] && !['deprecated', 'not_built'].includes((FB[v] || {}).status)).flatMap(factsOf))];
DS.reach = (spec, d) => { const facts = DS.factsOf(spec), miss = facts.filter(f => !DIM[d][f]);
  return {ok: facts.length > 0 && !miss.length, miss, none: !facts.length, heldMiss: facts.includes('claim_event') && !DIM[d].claim_held}; };
// Why a tile isn't filtered by a slicer, in words
const notWhy = x => x.none ? 'it has no measure to filter' : `${and(x.miss.map(f => ENT[f]))} don’t carry it`;
const cfNotWhy = x => x.none ? 'it has no measure to filter' : x.members ? `${and(x.miss.map(f => ENT[f]))} carry no member key, so a member set can’t reach them` : `${and(x.miss.map(f => ENT[f]))} don’t carry ${and(x.dims.map(nameOf))}`;
// What the dashboard does to one tile: the slicers it honours, the ones it can't, and the cross-filter. A tile is
// either fully filtered or untouched:
//  - a slicer that reaches the settled claims but not the held chains (Plan, Age band, Sex) filters the claims, and the
//    tile's held count and partial flags are not shown (P.held), because they would be counts of every plan's chains;
//  - a tile that reads intake rows, which carry no member key, isn't cross-filtered at all (P.cfMiss), as a slicer
//    that misses one of a tile's facts isn't applied.
DS.plan = function(spec){
  const out = {filters: [], on: [], notOn: [], held: [], cf: null, src: false, cfNot: null}, cut = spec.cutoff || state.cutoff;
  for (const s of state.slicers){ if (!DS.active(s, cut)) continue;
    const r = DS.reach(spec, s.dim);
    if (r.ok){ out.filters.push(fid(s.dim)); out.on.push(s.dim); if (r.heldMiss) out.held.push(s.dim); }
    else out.notOn.push({dim: s.dim, miss: r.miss, none: r.none}); }
  const f = DS.focus();
  if (f && f.kind === 'rows'){
    if (f.src != null && spec.id === f.src) out.src = true;
    else { const dims = f.dims, rs = dims.map(d => [d, DS.reach(spec, d)]), bad = rs.filter(x => !x[1].ok);
      // the slicer reach rule: every picked dimension must reach every fact the tile reads, or the tile is untouched
      if (bad.length) out.cfNot = {dims: bad.map(x => x[0]), miss: [...new Set(bad.flatMap(x => x[1].miss))], none: bad.some(x => x[1].none)};
      else { out.cf = f; out.filters.push('dsl:cf'); rs.forEach(([d, r]) => { if (r.heldMiss && !out.held.includes(d)) out.held.push(d); }); } } }
  else if (f && f.kind === 'members'){
    if (f.src != null && spec.id === f.src) out.src = true;
    else { const facts = DS.factsOf(spec), miss = facts.filter(x => !MEMBER_FACTS.includes(x));
      // the same rule for a member set: it reaches the facts that carry member_key, so a tile reading intake is untouched
      if (!facts.length || miss.length) out.cfNot = {dims: [f.attr], miss, none: !facts.length, members: true};
      else out.cf = f; } }
  return out;
};

// ------------------------------------------------------------------ per-tile query: the page's own engine, with the dashboard's filters
withSpec = function(spec, fn){
  const save = specOf(), pv = state.preview, prev = [DS.cf, DS.now, DS.ks];
  const P = DS.plan(spec);
  Object.assign(state, {vfil: [], agg: {}}, JSON.parse(JSON.stringify(spec))); state.preview = 'live';   // a tile's own keep / exclude filters, never Build's
  state.filters = [...state.filters, ...P.filters];
  DS.cf = P.cf && P.cf.kind === 'rows' ? P.cf : null; DS.ks = P.cf && P.cf.kind === 'members' ? P.cf : null; DS.now = P;
  try { return fn(); } finally { Object.assign(state, save); state.preview = pv; [DS.cf, DS.now, DS.ks] = prev; }
};
// A member-set focus is the key set intersected with the OR of its values (one atomSet per value), as the Build key set
const baseEval = evalKeyset;
evalKeyset = function(){
  const b = baseEval.apply(this, arguments), K = DS.ks; if (!K) return b;
  const U = new Set(); K.values.forEach(v => atomSet({attr: K.attr, value: v}).forEach(k => U.add(k)));
  return b ? new Set([...b].filter(k => U.has(k))) : U;
};
const atomText = (a, v) => `${a}=${/^[\w.-]+$/.test(v) ? v : "'" + v + "'"}`;
const baseKs = ksText;
ksText = function(){
  const t = baseKs.apply(this, arguments), K = DS.ks; if (!K) return t;
  const f = K.values.length > 1 ? '(' + K.values.map(v => atomText(K.attr, v)).join(' or ') + ')' : atomText(K.attr, K.values[0]);
  return t ? `(${t}) and ${f}` : f;
};
// A tile's marks carry every dimension value of their cell (cf[2]), so a click filters on all of them, as in Tableau and
// Power BI. data-cfd / data-cfv still name one of them (the colour or axis dimension) for the tooltip and the keyboard.
const cfValOK = (d, v) => DS.valuesOf(d).includes(String(v));
const baseCtx = dvCtx;
dvCtx = function(extra){
  const c = baseCtx.apply(this, arguments); if (!(extra && extra.tile)) return c;
  c.cf = (cell, d) => { const kv = cell && cell.kv; if (!kv || typeof kv !== 'object') return null; const o = {};
    for (const k of Object.keys(kv)) if (cfAble(k) && kv[k] != null && cfValOK(k, kv[k])) o[k] = String(kv[k]);
    const ks = Object.keys(o); if (!ks.length) return null; const p = d && o[d] != null ? d : ks[0];
    return [p, o[p], o]; };
  return c;
};
const sliceText = d => { const s = DS.find(d); return `${nameOf(d)} ${isRange(s) ? `from ${s.lo} to ${s.hi}` : 'in {' + s.values.map(v => valLab(d, v)).join(', ') + '}'}`; };
const baseRun = runQuery;
runQuery = function(){
  const Q = baseRun.apply(this, arguments), P = DS.now;
  if (P && P.on.length) Q.steps.splice(1, 0, `Dashboard slicer${P.on.length > 1 ? 's' : ''}: ${P.on.map(sliceText).join('; ')}, applied to every fact the dimension reaches`);
  if (P) DS.lastQ = Q;
  if (P && P.cf) Q.steps.splice(1, 0, P.cf.kind === 'members' ? `Dashboard focus: ${fText(P.cf)} (a member set, semi-joined on member_key like a key-set term)` : `Dashboard cross-filter: ${cfText(P.cf.picks)}, row by row on every fact ${P.cf.dims.length > 1 ? 'these dimensions reach' : 'the dimension reaches'}`);
  // held chains don't carry the slicer's dimension: their count and the partial flags would describe every plan's chains
  if (P && P.held.length){ Q.heldWithheld = `held chains don’t carry ${and(P.held.map(nameOf))}`; Q.heldBy = {};
    const i = Q.steps.findIndex(x => /^Holds: /.test(x)); if (i >= 0) Q.steps[i] = `Holds: held chains excluded from totals (F-A4); their count and partial flags are not shown, because ${Q.heldWithheld}`; }
  return Q;
};
// A tile the dashboard's filters leave with no rows says so. It is never drawn as an empty shape or an "All · 0" block.
const baseTile = tileBody;
DS.out = new WeakMap(); // spec -> {Q, res}: what each tile drew, so its marks and rows can carry their dimension values
tileBody = function(spec){
  DS.lastQ = null; const P = DS.plan(spec), b = baseTile.apply(this, arguments), Q = DS.lastQ;
  DS.out.set(spec, {Q, res: b.res});
  if (Q && !Q.rows.length && (P.on.length || P.cf)){
    const why = [...P.on.map(sliceText), P.cf ? fText(P.cf) : ''].filter(Boolean);
    b.body = `<div class="dsl-none" data-dslnone-tile><b>No eligible result.</b> No ${esc(and(DS.factsOf(spec).map(f => ENT[f])))} match ${esc(why.join(' and '))}. Nothing is drawn, because this is not a zero.</div>`; b.res = null;
  }
  return b;
};
const baseReceipt = receiptHTML;
receiptHTML = function(){
  const h = baseReceipt.apply(this, arguments), P = DS.now; if (!P) return h;
  const rows = [...P.on.map(d => `${esc(sliceText(d))}${P.held.includes(d) ? ' <span class="small">(held chains don’t carry it, so the held count and partial flags are not shown)</span>' : ''}`),
    ...P.notOn.map(x => `<span class="dsl-no">not filtered by ${esc(nameOf(x.dim))}</span>: ${esc(notWhy(x))}`),
    P.cf ? (P.cf.kind === 'members' ? `focus: ${esc(fText(P.cf))}, a member set (key-set term)` : `cross-filter: ${esc(cfText(P.cf.picks))}, row-level like a slicer`) : '', P.cfNot ? `<span class="dsl-no">not cross-filtered</span>: ${esc(cfNotWhy(P.cfNot))}, so no part of this tile is` : '', P.src ? 'source of the cross-filter: keeps every mark, highlights the pick' : ''].filter(Boolean);
  return rows.length ? h.replace('</dl>', `<dt>Dashboard</dt><dd>${rows.join('<br>')}</dd></dl>`) : h;
};

// ------------------------------------------------------------------ donut slices and icicle blocks carry their member, like the engine's marks
const basePie = vizPie;
vizPie = function(D){
  const h = basePie.apply(this, arguments), d = D.dims[0]; if (!cfAble(d)) return h;
  const items = D.rows.map((r, i) => ({k: r.kv[0], v: Math.max(0, r.v), i})).sort((a, b) => b.v - a.v); let j = 0;
  return h.replace(/<path d=/g, m => { const it = items[j++]; return it ? `<path data-cfd="${esc(d)}" data-cfv="${esc(it.k)}" d=` : m; });
};
const baseTree = vizTree;
vizTree = function(D){
  const h = baseTree.apply(this, arguments), order = [];
  const walk = (n, depth, path) => { const me = depth ? [n.d, n.name] : null, p = me ? [...path, me] : path; order.push({me, path: p});
    [...n.ch.values()].sort((a, b) => b.v - a.v).forEach(c => walk(c, depth + 1, p)); };
  walk(nest(D), 0, []); let j = 0;
  return h.replace(/<rect x=/g, m => { const o = order[j++]; if (!o || !o.me || !cfAble(o.me[0])) return m;
    return `<rect data-cfd="${esc(o.me[0])}" data-cfv="${esc(o.me[1])}" data-dslpath="${esc(JSON.stringify(o.path.filter(x => cfAble(x[0]))))}" x=`; });
};

// ------------------------------------------------------------------ the cross-filter pick
// A mark's dimension values: the engine's (data-cfk), an icicle block's path, or the one data-cfd names
DS.kvOf = function(el){
  if (el.dataset.cfk){ try { return JSON.parse(el.dataset.cfk); } catch (e) {} }
  if (el.dataset.dslpath){ const o = {}; JSON.parse(el.dataset.dslpath).forEach(([d, v]) => { o[d] = String(v); }); if (Object.keys(o).length) return o; }
  return el.dataset.cfd ? {[el.dataset.cfd]: el.dataset.cfv} : null;
};
const clean = kv => { const o = {}; Object.keys(kv || {}).forEach(d => { if (cfAble(d) && kv[d] != null) o[d] = String(kv[d]); }); return Object.keys(o).length ? o : null; };
DS.pick = function(ti, kv, add){
  const spec = state.dash[ti]; kv = clean(typeof kv === 'string' ? {[kv]: arguments[2]} : kv); if (typeof arguments[1] === 'string') add = arguments[3];
  if (!spec || !kv) return;
  if (spec.id == null) spec.id = Date.now() + Math.random();
  const F = state.dashFocus, mine = !!(F && F.picks && F.src === spec.id), cur = mine ? F.picks : [], key = pickKey(kv);
  let next;
  if (add && mine) next = cur.some(p => pickKey(p) === key) ? cur.filter(p => pickKey(p) !== key) : [...cur, kv];
  else if (mine && cur.length === 1 && pickKey(cur[0]) === key) next = [];
  else next = [kv];
  const d0 = next.length ? Object.keys(next[0])[0] : null;
  state.dashFocus = next.length ? {picks: next, src: spec.id, attr: d0, value: next[0][d0], values: next.map(p => p[d0])} : null;
  renderDash();
  if (!next.length) return say('Cross-filter cleared. Every tile shows all rows again.');
  const plans = state.dash.map(DS.plan), on = plans.filter(x => x.cf).length, not = state.dash.filter((t, i) => plans[i].cfNot);
  say(`Cross-filter: ${cfText(next)}. ${plural(on, 'other tile')} filtered${not.length ? `; not filtered: ${not.map(t => t.title).join(', ')}, which can’t use it` : ''}. “${spec.title}” highlights the pick. Escape clears.`);
};
DS.clear = function(){ if (!state.dashFocus) return false; state.dashFocus = null; renderDash(); say('Cross-filter cleared. Every tile shows all rows again.'); return true; };

// ------------------------------------------------------------------ live region
function say(t){ let l = document.getElementById('dsllive'); if (!l){ l = document.createElement('div'); l.id = 'dsllive'; l.className = 'dsl-sr'; l.setAttribute('aria-live', 'polite'); l.setAttribute('role', 'status'); document.body.appendChild(l); } l.textContent = ''; setTimeout(() => { l.textContent = t; }, 30); DS.said = t; }
DS.say = say;

// ------------------------------------------------------------------ the strip
function stripHTML(){
  const n = state.dash.length, act = state.slicers.filter(s => DS.active(s));
  const plans = state.dash.map(DS.plan), filtered = plans.filter(p => p.on.length).length, cant = plans.filter(p => p.notOn.length).length, cantDims = [...new Set(plans.flatMap(p => p.notOn.map(x => nameOf(x.dim))))];
  const chips = state.slicers.map(s => { const on = DS.active(s);
    return `<span class="dsl-chip${on ? ' on' : ''}" data-dslwrap="${s.dim}"><button class="dsl-open" data-dsl="${s.dim}" aria-haspopup="dialog" aria-expanded="${DS.open === s.dim}" title="${esc(nameOf(s.dim))}: ${esc(on ? DS.text(s) : 'all values')}"><span class="k">${esc(nameOf(s.dim))}</span><span class="v">${esc(DS.text(s))}</span><span class="car" aria-hidden="true">▾</span></button><button class="dsl-x" data-dslx="${s.dim}" aria-label="Remove the ${esc(nameOf(s.dim))} slicer" title="Remove">×</button></span>`; }).join('');
  const sum = !n ? '' : act.length ? `<span class="dsl-sum"><b>${filtered}</b> of ${n} tiles filtered${cant ? ` · <span class="dsl-cant">${cant} can’t use ${esc(and(cantDims))}</span>` : ''}</span>` : state.slicers.length ? '<span class="dsl-sum">Pick values to filter the tiles</span>' : '<span class="dsl-sum">Filter every tile by one dimension. A tile that can’t use it says why.</span>';
  return `<div class="dsl-bar" role="toolbar" aria-label="Dashboard slicers"><span class="dsl-lab">Slicers</span><span class="dsl-chips">${chips}<button class="dsl-add" data-dsladd aria-haspopup="dialog" aria-expanded="${DS.open === '+'}">+ Slicer</button></span>${sum}</div>`;
}
function host(){
  let h = document.getElementById('dashslicers');
  if (!h){ h = document.createElement('div'); h.id = 'dashslicers'; const t = document.getElementById('tiles'); t.parentNode.insertBefore(h, t); }
  return h;
}
// One compact line of badges per tile. Each badge shows a few words; its full wording is in the title (hover) and in a
// visually hidden span, so screen readers and text search get all of it.
const badge = (cls, short, full, attrs) => `<span class="dsl-badge ${cls}"${attrs || ''} title="${esc(full)}"><span aria-hidden="true">${esc(short)}</span><span class="dsl-sr">${esc(full)}</span></span>`;
function badgesHTML(spec){
  const P = DS.plan(spec), b = [];
  if (P.on.length) b.push(badge('yes', `Filtered: ${P.on.map(nameOf).join(' · ')}`, `Filtered by ${P.on.map(nameOf).join(' · ')}: ${P.on.map(sliceText).join('; ')}`));
  P.notOn.forEach(x => b.push(badge('no', `⊘ ${nameOf(x.dim)}`, `⊘ Not filtered by ${nameOf(x.dim)}: ${notWhy(x)}. ${x.none ? 'This tile has no measure a slicer could filter, so it is unchanged.' : `This tile's numbers are unchanged: ${and(x.miss.map(f => ENT[f]))} have no ${nameOf(x.dim).toLowerCase()}, so filtering would change one side of the tile and not the other.`}`, ` data-dslnot="${x.dim}"`)));
  if (P.held.length) b.push(badge('part', '⏸ held count hidden', `⏸ held count not shown: held chains don’t carry ${and(P.held.map(nameOf))}. The settled claims are filtered; their count and the partial flags are not shown rather than shown unfiltered.`, ' data-dslheld'));
  if (P.src) b.push(badge('src', '◎ Source', `Source of the cross-filter (${fText(DS.focus())}): highlights the pick, doesn’t filter itself`));
  if (P.cf) b.push(P.cf.kind === 'members' ? badge('cf', `Focus: ${fShort(P.cf)}`, `Focus: ${fText(P.cf)}, a member set: only these members’ rows are kept`) : badge('cf', `Cross-filtered: ${cfShort(P.cf.picks)}`, `Cross-filtered: ${cfText(P.cf.picks)}, row by row, like a slicer`));
  if (P.cfNot) b.push(badge('no', '⊘ Not cross-filtered', `⊘ Not cross-filtered: ${cfNotWhy(P.cfNot)}, so this tile keeps every row. Filtering part of it would give a number that looks right and isn’t.`, ' data-dslnot="cf"'));
  return b.length ? `<div class="dsl-badges">${b.join('')}</div>` : '';
}
// Whether a mark belongs to the pick: every picked dimension it has matches one picked mark (null: it has none of them)
function inPick(kv, picks){
  if (!kv) return null; let seen = null;
  for (const p of picks){ const sh = Object.keys(p).filter(d => kv[d] != null); if (!sh.length) continue; seen = false; if (sh.every(d => String(kv[d]) === p[d])) return true; }
  return seen;
}
DS.inPick = inPick;
function highlight(){
  const F = DS.focus(); if (!F || F.src == null) return;
  if (F.kind === 'members') F.picks = F.values.map(v => ({[F.attr]: v}));
  const i = state.dash.findIndex(t => t.id === F.src); const el = i < 0 ? null : document.querySelector(`#tiles .tile[data-ti="${i}"]`); if (!el) return;
  el.classList.add('dsl-src');
  const lit = new Set();
  el.querySelectorAll('[data-cfd]').forEach(x => { const s = inPick(DS.kvOf(x), F.picks); if (s === null) return; x.classList.toggle('dsl-sel', s); x.classList.toggle('dsl-dim', !s); if (x.matches('td')) x.setAttribute('aria-pressed', s); if (s && x.dataset.series) lit.add(x.dataset.series); });
  el.querySelectorAll('tr').forEach(tr => { const c = tr.querySelector('td[data-cfd]'); if (c) tr.classList.toggle('dsl-dim', !inPick(DS.kvOf(c), F.picks)); });
  // a line or area series with a picked point stays lit; the others fade with their points
  if (el.querySelector('[data-cfd][data-series]')) el.querySelectorAll('.dv-seg[data-series],.dv-area[data-series]').forEach(x => x.classList.toggle('dsl-dim', !lit.has(x.dataset.series)));
  // Sankey flows: lit when they leave or reach a picked node
  const labs = F.picks.filter(p => Object.keys(p).length === 1).map(p => { const d = Object.keys(p)[0]; return valLab(d, p[d]); });
  el.querySelectorAll('path').forEach(p => { if (p.dataset.cfd) return; const t = (p.querySelector('title') || {}).textContent || ''; if (!t.includes(' → ')) return;
    const [a, rest] = t.split(' → '), b = rest.split(': ')[0]; p.classList.toggle('dsl-dim', !(labs.includes(a) || labs.includes(b))); });
}
// Engine marks get every dimension value of their cell; table rows get theirs, so a click on any cell picks the row
function markKeys(){
  $$('#tiles .tile').forEach(el => { const t = state.dash[+el.dataset.ti], o = t && DS.out.get(t); if (!o) return;
    if (o.res && o.res.marks) el.querySelectorAll('[data-dv][data-cfd]').forEach(x => { const mk = o.res.marks[+x.dataset.dv]; if (mk && mk.cf && mk.cf[2]) x.dataset.cfk = JSON.stringify(mk.cf[2]); });
    const Q = o.Q, tb = el.querySelector(':scope > table'); if (!Q || !tb || el.querySelector('table [data-dv]')) return;
    [...tb.querySelectorAll('tr')].slice(1).forEach((tr, j) => { const r = Q.rows[j]; if (!r) return; const kv = clean(Object.fromEntries(Q.dims.map((d, i) => [d, r.kv[i]])));
      [...tr.children].slice(0, Q.dims.length).forEach((td, i) => { const d = Q.dims[i];
        if (kv && kv[d] != null && !(FB[d] && FB[d].sensitivity==='restricted')){ td.dataset.cfd = d; td.dataset.cfv = kv[d]; td.dataset.cfk = JSON.stringify(kv); td.title = `Click to cross-filter the other tiles by ${pickText(kv)}`; }
        else { delete td.dataset.cfd; delete td.dataset.cfv; delete td.dataset.cfk; } }); });
  });
}
function keyboardMarks(){
  $$('#tiles .tile').forEach(el => {
    el.querySelectorAll('td[data-cfd]').forEach(td => { td.tabIndex = 0; td.setAttribute('role', 'button'); if (!td.hasAttribute('aria-pressed')) td.setAttribute('aria-pressed', 'false'); td.setAttribute('aria-label', `${valLab(td.dataset.cfd, td.dataset.cfv)}: cross-filter the other tiles by ${pickText(DS.kvOf(td))}`); });
    el.querySelectorAll('svg [data-cfd]:not([data-dv])').forEach(x => { x.setAttribute('tabindex', '0'); x.setAttribute('role', 'button'); x.setAttribute('aria-label', `${(x.querySelector('title') || {}).textContent || valLab(x.dataset.cfd, x.dataset.cfv)}. Enter cross-filters the other tiles`); });
  });
}
// ------------------------------------------------------------------ the calm first screen: one intro line, a compact legend
const NUMW = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];
function introHTML(legend){
  const n = state.dash.length, seeded = n && state.dash.every(t => t.seeded), tiles = `${NUMW[n] || n} tile${n === 1 ? '' : 's'}`;
  const line = !n ? 'Pin views from the Build tab, or ask the AI to build a dashboard.'
    : seeded ? `${tiles} on an invented health plan, computed live. Click a bar to cross-filter, add a slicer, or ▶ Replay a tile.`
    : `${tiles}, computed live. Click a bar to cross-filter, or add a slicer.`;
  const L = LAYERS || {}, both = `--la:${(L.fin || {}).col};--lb:${(L.care || {}).col}`;
  const leg = legend ? `<span class="dsl-leg" aria-hidden="true"><span title="${esc(L.fin.name)}: ${esc(L.fin.note)}"><span class="lyr" style="background:${L.fin.col}"></span>Finance</span><span title="${esc(L.care.name)}: ${esc(L.care.note)}"><span class="lyr" style="background:${L.care.col}"></span>Care</span><span title="A key both layers share (Payer, Month)"><span class="lyr key" style="${both}"></span>shared key</span><span title="A field or tile that combines both layers"><span class="lyr both" style="${both}"></span>both</span></span>` : '';
  const about = `<div class="dsl-aboutpop" id="dslabout" role="dialog" aria-label="About this dashboard" hidden><p>For People and AI that make mistakes.</p>${seeded ? `<p><b>This is DERPYBase Studio</b>, on an invented health plan: three payers, their members and claims, computed live in this page. These tiles are what the AI box builds for <b>“Cost and care network across both layers”</b>. Click a bar or a block to cross-filter, add a slicer, press ▶ Replay to watch a tile being built, or open <b>Build</b> to snap your own view together.</p>` : ''}<p>Pin views from the Build tab, or ask the AI. It builds every tile through the same field list and shelves you use, so you can watch, stop, and edit any step.</p>${legend || ''}</div>`;
  return `<div class="dsl-intro"><span class="dsl-line">${esc(line)}</span>${leg}<button class="dsl-about" data-dslabout aria-expanded="false" aria-controls="dslabout">${legend ? `<span class="sw" aria-hidden="true"><span class="lyr" style="background:${L.fin.col}"></span><span class="lyr" style="background:${L.care.col}"></span></span>Two layers` : 'About'} <span aria-hidden="true">ⓘ</span></button></div>${about}`;
}
// the tile's provenance line: one line, darker grey, the full text on hover; the receipt popover holds the details
function metaLine(el){ const m = el.querySelector('.meta'); if (!m || m.classList.contains('dsl-meta')) return; m.classList.add('dsl-meta'); m.title = m.textContent.replace(/\s+/g, ' ').replace(/ ▾/, '').trim() + ' (open ⛁ for the routing receipt)';
  // the receipt chip gives way first (its name is in the receipt), so the cutoff, holds and export targets stay readable
  const rest = document.createElement('span'); rest.className = 'dsl-mrest'; [...m.childNodes].filter(n => !(n.nodeType === 1 && n.classList.contains('rchip'))).forEach(n => rest.appendChild(n)); m.appendChild(rest);
  // the line waits for hover or focus (dash.css), laid over the field chips so the chart never moves
  const u = el.querySelector(':scope > .uses'); if (u) u.before(m); }
DS.after = function(){
  if (!document.getElementById('tiles')) return;
  const hadFocus = document.activeElement && document.activeElement.closest && document.activeElement.closest('#dashslicers') ? (document.activeElement.dataset.dsl || document.activeElement.dataset.dslx || (document.activeElement.hasAttribute('data-dsladd') ? '+' : null)) : null;
  // the intro: one line and a compact legend; the long paragraph, the pin hint and the full legend sit behind "Two layers ⓘ"
  const note = document.getElementById('dashnote'), lay = document.getElementById('dashlayers'), wasOpen = DS.about;
  if (note && lay){ const legend = lay.innerHTML; lay.innerHTML = ''; lay.hidden = true; note.innerHTML = introHTML(legend); note.removeAttribute('style'); note.className = 'dsl-introwrap';
    if (wasOpen) toggleAbout(true); }
  const fo = document.getElementById('dashfocus');
  host().innerHTML = stripHTML();
  if (hadFocus){ const f = hadFocus === '+' ? host().querySelector('[data-dsladd]') : host().querySelector(`[data-dsl="${hadFocus}"]`) || host().querySelector('[data-dsladd]'); f && f.focus(); }
  markKeys();
  $$('#tiles .tile').forEach(el => { const t = state.dash[+el.dataset.ti]; if (!t) return; metaLine(el); const m = el.querySelector(':scope > .uses') || el.querySelector('.meta'); const h = badgesHTML(t); if (h && m) m.insertAdjacentHTML('afterend', h); });
  // the cross-filter sits in the strip as one chip, so a click never pushes the tiles down; Clear is the chip's ×
  const F = state.dashFocus;
  if (fo){ fo.className = 'dsl-cfwrap'; const bar = host().querySelector('.dsl-chips'); bar && bar.after(fo);
    // a dashboard parameter (snap/links.js) sits in the same row and survives the chip being drawn or cleared
    const keep = [...fo.querySelectorAll('.dashparam')];
    const f = DS.focus();
    if (f){ const src = f.src != null && state.dash.find(t => t.id === f.src);
      fo.innerHTML = `<span class="dsl-cfchip" role="status" title="${esc(`Cross-filter: ${src ? 'the other tiles' : 'every tile'} keep only ${f.kind === 'members' ? '' : 'rows with '} ${fText(f)}${src ? `; “${src.title}” highlights it` : ''}. ${f.kind === 'members' ? 'A member set: only these members’ rows are kept, on every fact that carries a member key.' : 'Like a slicer on every dimension of the clicked mark, row by row; a tile those dimensions don’t fully reach is left untouched and says why.'} Ctrl or ⌘-click adds marks; Esc clears.`)}"><span class="k">Cross-filter</span><span class="v">${esc(fShort(f))}</span><span class="dsl-sr">Cross-filter: ${src ? 'the other tiles' : 'every tile'} keep only ${f.kind === 'members' ? '' : 'rows with '} ${esc(fText(f))}${src ? `; “${esc(src.title)}” highlights it` : ''}. Ctrl or ⌘-click adds marks; Esc clears.</span><button class="dsl-x" data-cfclear aria-label="Clear the cross-filter" title="Clear (Esc)">×</button></span>`; }
    else fo.innerHTML = '';
    fo.prepend(...keep); }
  highlight(); keyboardMarks();
  if (DS.open) placePop();
};
function toggleAbout(on){ const b = document.querySelector('[data-dslabout]'), p = document.getElementById('dslabout'); if (!b || !p) return; on = on == null ? p.hidden : on; p.hidden = !on; b.setAttribute('aria-expanded', on); DS.about = on; }
DS.toggleAbout = toggleAbout;
const baseRender = renderDash;
renderDash = function(){ const r = baseRender.apply(this, arguments); DS.after(); return r; };

// ------------------------------------------------------------------ the popover: values (list or range) or the dimension picker
function pop(){ let p = document.getElementById('dslpop'); if (!p){ p = document.createElement('div'); p.id = 'dslpop'; p.className = 'dsl-pop'; p.setAttribute('role', 'dialog'); const d = document.querySelector('#v-dash .dash'); (d || document.body).appendChild(p); } return p; }
function placePop(){
  const p = pop(), a = DS.open === '+' ? host().querySelector('[data-dsladd]') : host().querySelector(`[data-dsl="${DS.open}"]`), d = p.parentNode;
  if (!a){ closePop(); return; }
  const r = a.getBoundingClientRect(), dr = d.getBoundingClientRect();
  p.style.top = (r.bottom - dr.top + 6) + 'px'; p.style.left = Math.max(0, Math.min(dr.width - p.offsetWidth - 4, r.left - dr.left)) + 'px';
  host().querySelectorAll('[aria-expanded]').forEach(b => b.setAttribute('aria-expanded', (b.dataset.dsl || (b.hasAttribute('data-dsladd') ? '+' : '')) === DS.open));
}
function closePop(back){ const p = document.getElementById('dslpop'); const was = DS.open; DS.open = null; if (p){ p.classList.remove('on'); p.innerHTML = ''; }
  host().querySelectorAll('[aria-expanded]').forEach(b => b.setAttribute('aria-expanded', 'false'));
  if (back && was){ const f = was === '+' ? host().querySelector('[data-dsladd]') : host().querySelector(`[data-dsl="${was}"]`); f && f.focus(); } }
DS.closePop = closePop;
function reachLine(d){ const n = state.dash.length; if (!n) return ''; const ok = state.dash.filter(t => DS.reach(t, d).ok).length; return ok === n ? `every tile can use it` : `${ok} of ${n} tiles can use it`; }
function openPicker(){
  DS.open = '+'; const p = pop(), left = OFFER.filter(d => !DS.find(d));
  p.setAttribute('aria-label', 'Add a slicer');
  p.innerHTML = `<div class="dsl-ph">Add a slicer on</div><div class="dsl-list" role="listbox" aria-label="Dimensions" tabindex="0">${left.map((d, i) => `<div role="option" id="dslo-${d}" class="dsl-opt${i === 0 ? ' act' : ''}" data-dslpick="${d}" aria-selected="false"><span class="nm">${esc(nameOf(d))}</span><span class="rc">${esc(reachLine(d))}${RANGE.includes(d) ? ' · range' : ''}</span></div>`).join('')}</div>`;
  p.classList.add('on'); placePop(); const L = p.querySelector('.dsl-list'); setAct(L, 0); L.focus({preventScroll: true});
}
function openValues(d){
  DS.open = d; const s = DS.find(d), p = pop(); p.setAttribute('aria-label', nameOf(d) + ' slicer');
  if (isRange(s)) p.innerHTML = rangeHTML(s); else p.innerHTML = `<div class="dsl-ph">${esc(nameOf(d))}<span class="rc">${esc(reachLine(d))}</span></div><input type="search" class="dsl-q" placeholder="Search ${DS.valuesOf(d).length} values" aria-label="Search ${esc(nameOf(d))} values"><div class="dsl-acts"><button class="dsl-lnk" data-dslall>Select all</button><button class="dsl-lnk" data-dslnone>Clear</button><span class="dsl-n"></span></div><div class="dsl-list" role="listbox" aria-multiselectable="true" aria-label="${esc(nameOf(d))} values" tabindex="0"></div>`;
  p.classList.add('on'); placePop(); // placed before focus, so focusing never scrolls the page to a stale spot
  if (!isRange(s)){ listFill(); const L = p.querySelector('.dsl-list'); setAct(L, 0); p.querySelector('.dsl-q').focus({preventScroll: true}); }
  else p.querySelector('select').focus({preventScroll: true});
}
function rangeHTML(s){
  const vs = DS.valuesOf(s.dim), lo = s.lo || vs[0], hi = s.hi || vs[vs.length - 1], a = vs.indexOf(lo), b = vs.indexOf(hi);
  const opt = sel => vs.map(v => `<option value="${esc(v)}"${v === sel ? ' selected' : ''}>${esc(valLab(s.dim, v))}</option>`).join('');
  return `<div class="dsl-ph">${esc(nameOf(s.dim))}<span class="rc">${esc(reachLine(s.dim))}</span></div><div class="dsl-range"><label>From <select data-dsllo aria-label="${esc(nameOf(s.dim))} from">${opt(lo)}</select></label><label>to <select data-dslhi aria-label="${esc(nameOf(s.dim))} to">${opt(hi)}</select></label></div>
    <div class="dsl-track" aria-hidden="true">${vs.map((v, i) => `<i class="${i >= a && i <= b ? 'on' : ''}${maturityOf(v) === 'incomplete' && s.dim === 'month' ? ' inc' : ''}" data-dslv="${esc(v)}" title="${esc(valLab(s.dim, v))}"></i>`).join('')}</div>
    <div class="dsl-acts"><span class="dsl-n">${b - a + 1} of ${vs.length} ${s.dim === 'month' ? 'months' : 'values'}</span><button class="dsl-lnk" data-dslreset>All</button></div>`;
}
function listFill(){
  const p = pop(), d = DS.open, s = DS.find(d), q = (p.querySelector('.dsl-q').value || '').toLowerCase(), L = p.querySelector('.dsl-list');
  const vs = DS.valuesOf(d).filter(v => !q || valLab(d, v).toLowerCase().includes(q));
  L.innerHTML = vs.map((v, i) => `<div role="option" id="dslv-${i}" class="dsl-opt" data-dslv="${esc(v)}" aria-selected="${s.values.includes(v)}"><i class="box" aria-hidden="true"></i><span class="nm">${d === 'payer' ? `<span class="sw" style="background:${SRC_COL[v] || '#999'}"></span>` : ''}${esc(valLab(d, v))}</span></div>`).join('') || '<div class="dsl-empty">No value matches</div>';
  p.querySelector('.dsl-n').textContent = s.values.length ? `${s.values.length} selected` : 'All (none picked)';
  setAct(L, Math.min(DS.act || 0, vs.length - 1));
}
function setAct(L, i){ const os = [...L.querySelectorAll('[role=option]')]; if (!os.length){ L.removeAttribute('aria-activedescendant'); return; } i = (i + os.length) % os.length; DS.act = i; os.forEach((o, j) => o.classList.toggle('act', j === i)); L.setAttribute('aria-activedescendant', os[i].id); const o = os[i]; if (o.offsetTop < L.scrollTop) L.scrollTop = o.offsetTop; else if (o.offsetTop + o.offsetHeight > L.scrollTop + L.clientHeight) L.scrollTop = o.offsetTop + o.offsetHeight - L.clientHeight; } // never scrolls the page
function applySlicer(d, msg){
  renderDash(); const s = DS.find(d), plans = state.dash.map(DS.plan), on = plans.filter(p => p.on.includes(d)).length, no = state.dash.filter((t, i) => plans[i].notOn.some(x => x.dim === d));
  if (msg) return say(msg);
  say(`${nameOf(d)} slicer: ${DS.active(s) ? DS.text(s) : 'all values'}. ${DS.active(s) ? `${plural(on, 'tile')} filtered${no.length ? `; not filtered: ${no.map(t => t.title).join(', ')}, which can’t use ${nameOf(d)}` : ''}.` : 'No tile is filtered by it.'}`);
}
function toggleValue(v){ const d = DS.open, s = DS.find(d); s.values = s.values.includes(v) ? s.values.filter(x => x !== v) : [...s.values, v]; listFill(); applySlicer(d); }
DS.addSlicer = function(d, opts){ if (!OFFER.includes(d)) return null; let s = DS.find(d); if (!s){ s = isRange({dim: d}) ? {dim: d, lo: null, hi: null} : {dim: d, values: []}; state.slicers.push(s); } Object.assign(s, opts || {}); renderDash(); return s; };
DS.removeSlicer = function(d){ state.slicers = state.slicers.filter(s => s.dim !== d); if (DS.open === d) closePop(); renderDash(); say(`${nameOf(d)} slicer removed. No tile is filtered by it.`); };

// ------------------------------------------------------------------ events
document.addEventListener('click', e => {
  const t = e.target;
  if (t.closest('#dashslicers')){
    const x = t.closest('[data-dslx]'); if (x){ DS.removeSlicer(x.dataset.dslx); const a = host().querySelector('[data-dsladd]'); a && a.focus(); return; }
    const o = t.closest('[data-dsl]'); if (o){ if (DS.open === o.dataset.dsl) closePop(); else openValues(o.dataset.dsl); return; }
    if (t.closest('[data-dsladd]')){ if (DS.open === '+') closePop(); else openPicker(); return; }
    return;
  }
  const p = t.closest('#dslpop');
  if (p){
    const pk = t.closest('[data-dslpick]'); if (pk){ const d = pk.dataset.dslpick; closePop(); DS.addSlicer(d); openValues(d); say(`${nameOf(d)} slicer added: ${reachLine(d)}. Pick values.`); return; }
    const v = t.closest('.dsl-list [data-dslv]'); if (v){ const os = [...p.querySelectorAll('[role=option]')]; setAct(p.querySelector('.dsl-list'), os.indexOf(v)); toggleValue(v.dataset.dslv); return; }
    const tv = t.closest('.dsl-track [data-dslv]'); if (tv){ const s = DS.find(DS.open), vs = DS.valuesOf(s.dim), w = tv.dataset.dslv, lo = s.lo || vs[0], hi = s.hi || vs[vs.length - 1];
      if (w < lo) s.lo = w; else if (w > hi) s.hi = w; else if (w <= lo || Math.abs(vs.indexOf(w) - vs.indexOf(lo)) < Math.abs(vs.indexOf(hi) - vs.indexOf(w))) s.lo = w; else s.hi = w; s.hi = s.hi || hi; s.lo = s.lo || lo; p.innerHTML = rangeHTML(s); applySlicer(s.dim); return; }
    if (t.closest('[data-dslall]')){ const s = DS.find(DS.open); s.values = DS.valuesOf(s.dim).slice(); listFill(); applySlicer(s.dim); return; }
    if (t.closest('[data-dslnone]')){ const s = DS.find(DS.open); s.values = []; listFill(); applySlicer(s.dim); return; }
    if (t.closest('[data-dslreset]')){ const s = DS.find(DS.open); s.lo = s.hi = null; p.innerHTML = rangeHTML(s); applySlicer(s.dim); return; }
    return;
  }
  if (DS.open) closePop();
});
document.addEventListener('change', e => {
  const t = e.target; if (!t.matches('#dslpop [data-dsllo], #dslpop [data-dslhi]')) return; // a search box fires change on blur too
  const s = DS.find(DS.open); if (!s) return; const vs = DS.valuesOf(s.dim);
  if (t.matches('[data-dsllo]')){ s.lo = t.value; s.hi = s.hi || vs[vs.length - 1]; if (s.hi < s.lo) s.hi = s.lo; }
  if (t.matches('[data-dslhi]')){ s.hi = t.value; s.lo = s.lo || vs[0]; if (s.lo > s.hi) s.lo = s.hi; }
  const which = t.matches('[data-dsllo]') ? 'lo' : 'hi'; pop().innerHTML = rangeHTML(s); applySlicer(s.dim); const f = pop().querySelector(which === 'lo' ? '[data-dsllo]' : '[data-dslhi]'); f && f.focus();
});
document.addEventListener('input', e => { if (e.target.matches('#dslpop .dsl-q')){ DS.act = 0; listFill(); } });
document.addEventListener('keydown', e => {
  const t = e.target, p = t.closest && t.closest('#dslpop');
  if (p){
    const L = p.querySelector('.dsl-list');
    if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); closePop(true); return; }
    if (!L) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); if (t.matches('.dsl-q') && e.key === 'ArrowDown'){ L.focus(); setAct(L, DS.act || 0); return; } setAct(L, (DS.act || 0) + (e.key === 'ArrowDown' ? 1 : -1)); return; }
    if (t === L && (e.key === 'Home' || e.key === 'End')){ e.preventDefault(); setAct(L, e.key === 'Home' ? 0 : -1); return; }
    if ((t === L && (e.key === ' ' || e.key === 'Enter')) || (t.matches('.dsl-q') && e.key === 'Enter')){
      e.preventDefault(); const o = L.querySelectorAll('[role=option]')[DS.act || 0]; if (!o) return;
      if (o.dataset.dslpick){ const d = o.dataset.dslpick; closePop(); DS.addSlicer(d); openValues(d); say(`${nameOf(d)} slicer added: ${reachLine(d)}. Pick values.`); }
      else toggleValue(o.dataset.dslv);
      return;
    }
    return;
  }
  if (e.key === 'Escape' && state.tab === 'dash'){
    if (DS.open){ closePop(true); return; }
    if (DS.about){ toggleAbout(false); const b = document.querySelector('[data-dslabout]'); b && b.focus(); return; }
    const rp = document.getElementById('rpop'); if (rp && rp.classList.contains('on')) return;
    // keep the keyboard where it was: the same tile's chart (or the same cell) once the tiles redraw
    const tile = t.closest && t.closest('#tiles .tile'), ti = tile ? tile.dataset.ti : null, wasSvg = !!(t.matches && t.matches('svg.dv-svg'));
    const cfd = t.dataset && t.dataset.cfd, cfv = t.dataset && t.dataset.cfv;
    if (DS.clear()){
      e.preventDefault();
      const el = ti != null && document.querySelector(`#tiles .tile[data-ti="${ti}"]`);
      const back = el && ((wasSvg && el.querySelector('svg.dv-svg')) || (cfd && el.querySelector(`[data-cfd="${CSS.escape(cfd)}"][data-cfv="${CSS.escape(cfv || '')}"]`)) || el.querySelector('svg.dv-svg,[tabindex],button'));
      back && back.focus();
    }
    return;
  }
  // Enter or Space on a focused mark or cell picks it (ctrl or cmd adds); a chart's focused mark comes from its arrow keys
  if ((e.key === 'Enter' || e.key === ' ') && t.closest && t.closest('#tiles')){
    let m = t.closest('[data-cfd]'); const svg = t.matches && t.matches('svg.dv-svg') ? t : null;
    if (!m && svg) m = svg.querySelector('.dv-focus[data-cfd]');
    if (!m || !cfAble(m.dataset.cfd)) return;
    e.preventDefault(); e.stopPropagation();
    const ti = +m.closest('.tile').dataset.ti, attr = m.dataset.cfd, v = m.dataset.cfv, isTd = m.matches('td'), cfk = m.dataset.cfk;
    DS.pick(ti, DS.kvOf(m), e.ctrlKey || e.metaKey);
    const el = document.querySelector(`#tiles .tile[data-ti="${ti}"]`); if (!el) return;
    // the same mark again: by all its dimension values when it has them (a payer-and-month bar), else by its own one
    const back = svg ? el.querySelector('svg.dv-svg') : (cfk && !isTd && el.querySelector(`[data-cfk="${CSS.escape(cfk)}"]`)) || el.querySelector(`${isTd ? 'td' : '[data-cfd]'}[data-cfd="${CSS.escape(attr)}"][data-cfv="${CSS.escape(v)}"]`); back && back.focus();
  }
}, true);
// a click on any mark or cell with a member cross-filters (the capture runs before the page's own cell handler)
const tilesEl = document.getElementById('tiles');
tilesEl && tilesEl.addEventListener('click', e => {
  const m = e.target.closest('[data-cfd]'); if (!m || !cfAble(m.dataset.cfd)) return;
  e.stopImmediatePropagation(); e.preventDefault();
  DS.pick(+m.closest('.tile').dataset.ti, DS.kvOf(m), e.ctrlKey || e.metaKey);
}, true);
// the page's Clear button announces too
const fo = document.getElementById('dashfocus');
fo && fo.addEventListener('click', e => { if (e.target.closest('[data-cfclear]')) say('Cross-filter cleared. Every tile shows all rows again.'); });
// "Two layers ⓘ": the full legend and the longer introduction; Esc or a click elsewhere closes it
document.addEventListener('click', e => { if (e.target.closest('[data-dslabout]')){ toggleAbout(); return; } if (DS.about && !e.target.closest('#dslabout')) toggleAbout(false); });
// ------------------------------------------------------------------ phones: Studio is a laptop tool, and says so kindly
// Below 700px a full-width panel at the top says what Studio is, points to the tour on the landing page, and offers
// "Show it anyway" (remembered for the visit). The CSS keeps the header and the Ask row inside the screen either way.
(function phone(){
  let seen = false; try { seen = sessionStorage.getItem('derpy-studio-phone') === 'shown'; } catch (e) {}
  if (seen || document.getElementById('dslphone')) return;
  const d = document.createElement('section'); d.id = 'dslphone'; d.className = 'dsl-phone'; d.setAttribute('aria-label', 'About Studio on a small screen');
  d.innerHTML = `<h2>DERPYBase Studio</h2><p>A semantic layer and dashboard builder on an invented health plan. Every number is computed live in the page, with a receipt for how it was made.</p><p><b>Studio is built for a laptop-sized screen.</b> On a phone, the tour shows what it does in a few minutes.</p><div class="acts"><a href="index.html">Take the tour</a><button type="button" data-dslphonex>Show it anyway</button></div>`;
  document.body.insertBefore(d, document.body.firstChild);
  d.querySelector('[data-dslphonex]').addEventListener('click', () => { d.remove(); try { sessionStorage.setItem('derpy-studio-phone', 'shown'); } catch (e) {} const t = document.querySelector('header'); t && t.focus && t.focus(); });
})();
if (state.tab === 'dash') renderDash();
})();
