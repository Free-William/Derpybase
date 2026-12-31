// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Watch a number. Right-click a mark on a dashboard tile (a bar, a point, a table cell) and choose "Watch this
// number": it goes to a small tracker in the corner, like a tracked quest in a game. Found by the terrain module
// (modules/terrain, node s.11, dashboard x games); scored "build first" by Codex and Antigravity, whose risks it answers:
//   - A watch is a row, saved in this browser: what was watched (the mark's own words), the value, the tile, the
//     cutoff, the normalized per-tile applied filter scope (slicers and cross-filter separately), and the immutable
//     original mark identity (dashboard, shelves, aggregation, tile scope, key, caption). The pinned snapshot,
//     applied scope, and origin never change.
//   - Locked versus live is on screen: each watch shows its pinned value, and below it what the same mark reads now,
//     under today's applied per-tile filters, naming why the scope changed when it differs (and flagging older rows
//     whose pinned per-tile scope is unknown). Gone is said, never guessed.
//   - Reconnecting to a replacement tile ID with identical semantics compares normally; connecting across a different
//     caption, key, dimension, measure, aggregation, tile scope, or dashboard keeps the original origin, qualifies
//     colliding captions, retains Rebind, and never says "same now". Older rows with a target but no recoverable
//     origin render as an unverified connection.
//   - Click a watch to jump back to its tile and flash the mark. Esc closes the tracker's focus; x removes a watch.
'use strict';
// esc is the page's own (app.html), as dock.js uses it
(function(){
  const KEY = 'derpy-studio-watch', $ = s => document.querySelector(s);
  const DEF_W = {
    same_now: 'same now',
    now_val: 'now {value}',
    pinned_prefix: 'Pinned {what}',
    connected_to: 'Connected to {target}: {value}',
    connected_gone: "Connected to {target}: not drawn under today's filters",
    unverified_to: 'Unverified connection to {target}: {value}',
    unverified_gone: "Unverified connection to {target}: not drawn under today's filters",
    tile_missing: 'tile missing or changed',
    not_drawn: "not drawn under today's filters",
    choose_tile: 'choose a tile to reconnect',
    rebind_prompt: 'Right-click a mark and choose Rebind here',
    rebind_btn: 'Rebind',
    cancel_btn: 'Cancel',
    filters_changed: 'filters changed',
    filters_changed_why: 'filters changed: {reason}',
    scope_unknown: 'pinned filter scope unknown',
    slicer_added: '{dim} slicer now applies',
    slicer_removed: '{dim} slicer no longer applies',
    slicer_changed: '{dim} slicer changed',
    cf_added: '{dim} filter now applies',
    cf_removed: '{dim} filter no longer applies',
    cf_changed: '{dim} filter changed',
    cf_added_members: '{dim} member filter now applies',
    cf_removed_members: '{dim} member filter no longer applies',
    cf_changed_members: '{dim} member filter changed',
    cf_dim_changed: '{from} → {to} filter',
    cf_kind_changed: '{from} ({fromKind}) → {to} ({toKind}) filter',
    cutoff_changed: 'cutoff changed ({cutoff})',
    rebind_menu: 'Rebind here ({what}: {value})',
    watch_menu: 'Watch this number ({value})',
    rebound_same: 'Watch reconnected. Original snapshot kept.',
    rebound_diff: 'Watch connected to {target}. Pinned {what} ({value}) kept.',
    rebound_unverified: 'Watch connected to {target}. Origin unverified; pinned {what} ({value}) kept.',
    already_watching: 'Already watching that number',
    no_filters: 'no filters',
    scope_all: 'all',
    dim_none: 'no dimension',
    measure_none: 'no measure',
    dash_prefix: 'dashboard {id}',
    key_prefix: 'key {key}'
  };
  const WMAP = Object.assign({}, DEF_W);
  if (typeof window !== 'undefined' && Array.isArray(window.WATCH_WORDS))
    for (const r of window.WATCH_WORDS) if (r && r.key && r.text != null) WMAP[r.key] = String(r.text);
  const W = (k, vars) => String(WMAP[k] || DEF_W[k] || k).replace(/\{(\w+)\}/g, (_, n) => vars && vars[n] != null ? vars[n] : '');

  let rows = [];
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) || '[]');
    if (Array.isArray(parsed)) rows = parsed.filter(x => x && typeof x === 'object' && typeof x.id === 'string' && typeof x.what === 'string' && typeof x.value === 'string');
  } catch (e) { rows = []; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(rows)); } catch (e) {} };
  const live = t => { let l = $('#watchlive'); if (!l){ l = document.createElement('div'); l.id = 'watchlive'; l.className = 'dsl-sr'; l.setAttribute('aria-live', 'polite'); l.setAttribute('role', 'status'); document.body.appendChild(l); } l.textContent = ''; setTimeout(() => { l.textContent = t; }, 30); };

  // what a mark says: "2024-01 · Bluebonnet Mutual, PMPM (paid per member per month): $102.32, = Paid amount ..."
  const NUM_RE = /(?:[-+\u2212]\s*[$€£]|[$€£]\s*[-+\u2212]|[-+\u2212$€£])?\d[\d,]*(?:\.\d+)?[%kKmM]?/;
  const LAB_RE = /^(.*?):\s*((?:[-+\u2212]\s*[$€£]|[$€£]\s*[-+\u2212]|[-+\u2212$€£])?\d[\d,]*(?:\.\d+)?[%kKmM]?)/;
  function read(mark){
    const lab = (mark.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    const m = lab.match(LAB_RE);
    if (m) return {what: m[1], value: m[2]};
    const txt = (mark.textContent || '').replace(/\s+/g, ' ').trim();
    const num = txt.match(NUM_RE);
    return {what: lab.split(':')[0] || txt.slice(0, 60), value: num ? num[0] : txt.slice(0, 24)};
  }
  const tileOf = mark => mark.closest('#tiles .tile[data-ti]');
  const titleOf = tile => ((tile && tile.querySelector('h5')) || {}).textContent || 'Tile';
  const cutOf = tile => { const m = ((tile && tile.textContent) || '').match(/CUT-[\w-]+/); return m ? m[0] : (typeof state !== 'undefined' && state.cutoff) || ''; };
  function dimLabel(d){
    const s = String(d == null ? '' : d);
    if (!s) return '';
    if (typeof KEY_ATTRS !== 'undefined' && KEY_ATTRS && KEY_ATTRS[s]) return String(KEY_ATTRS[s]);
    if (typeof FB !== 'undefined' && FB && FB[s] && (FB[s].caption || FB[s].name)) return String(FB[s].caption || FB[s].name);
    return s.replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase());
  }
  function normSlicer(s){
    if (!s || typeof s !== 'object' || Array.isArray(s) || typeof s.dim !== 'string' || !s.dim) return null;
    if (Array.isArray(s.values) && s.values.length){
      const values = [...new Set(s.values.filter(v => v != null).map(String))].sort();
      return values.length ? {dim: s.dim, values} : null;
    }
    const lo = s.lo != null ? String(s.lo) : (s.from != null ? String(s.from) : '');
    const hi = s.hi != null ? String(s.hi) : (s.to != null ? String(s.to) : '');
    if (lo || hi) return {dim: s.dim, lo, hi};
    return null;
  }
  function normSlicers(list){
    const byDim = new Map();
    for (const raw of list || []){
      const n = normSlicer(raw);
      if (n) byDim.set(n.dim, n);
    }
    return [...byDim.keys()].sort().map(d => byDim.get(d));
  }
  function normCf(c){
    if (!c || typeof c !== 'object' || Array.isArray(c)) return null;
    if (c.kind === 'members'){
      if (typeof c.attr !== 'string' || !c.attr) return null;
      const raw = Array.isArray(c.values) ? c.values : (c.value != null ? [c.value] : []);
      const values = [...new Set(raw.filter(v => v != null).map(String))].sort();
      return values.length ? {kind: 'members', attr: c.attr, values} : null;
    }
    if (c.kind === 'rows' || Array.isArray(c.picks)){
      if (!Array.isArray(c.picks) || !c.picks.length) return null;
      const seen = new Map();
      for (const p of c.picks){
        if (!p || typeof p !== 'object' || Array.isArray(p)) continue;
        const ks = Object.keys(p).filter(k => k && p[k] != null).sort();
        if (!ks.length) continue;
        const obj = Object.fromEntries(ks.map(k => [k, String(p[k])]));
        seen.set(JSON.stringify(obj), obj);
      }
      const picks = [...seen.keys()].sort().map(k => seen.get(k));
      return picks.length ? {kind: 'rows', picks} : null;
    }
    if (typeof c.attr === 'string' && c.attr && (Array.isArray(c.values) || c.value != null)){
      const raw = Array.isArray(c.values) ? c.values : [c.value];
      const values = [...new Set(raw.filter(v => v != null).map(String))].sort();
      return values.length ? {kind: 'members', attr: c.attr, values} : null;
    }
    return null;
  }
  function validSlicer(s){
    if (!s || typeof s !== 'object' || Array.isArray(s) || typeof s.dim !== 'string' || !s.dim) return false;
    if (Array.isArray(s.values)) return s.values.length > 0 && s.values.every(v => typeof v === 'string');
    return typeof s.lo === 'string' && typeof s.hi === 'string' && !!(s.lo || s.hi);
  }
  function validCf(c){
    if (c === null) return true;
    if (!c || typeof c !== 'object' || Array.isArray(c)) return false;
    if (c.kind === 'rows'){
      return Array.isArray(c.picks) && c.picks.length > 0 && c.picks.every(p => {
        if (!p || typeof p !== 'object' || Array.isArray(p)) return false;
        const ks = Object.keys(p);
        return ks.length > 0 && ks.every(k => k && typeof p[k] === 'string');
      });
    }
    if (c.kind === 'members'){
      return typeof c.attr === 'string' && !!c.attr && Array.isArray(c.values) && c.values.length > 0 && c.values.every(v => typeof v === 'string');
    }
    return false;
  }
  function validScope(sc){
    return !!(sc && typeof sc === 'object' && !Array.isArray(sc)
      && Array.isArray(sc.slicers) && sc.slicers.every(validSlicer)
      && validCf(sc.cf));
  }
  function normScope(sc){
    return {slicers: normSlicers(sc && sc.slicers), cf: normCf(sc && sc.cf)};
  }
  function globalSlicers(cut){
    if (typeof state === 'undefined') return [];
    const D = (typeof window !== 'undefined' && window.DASH) || {};
    const act = s => {
      if (!s || typeof s !== 'object' || !s.dim) return false;
      if (typeof D.active === 'function'){
        try { return D.active(s, cut); } catch (e) {}
      }
      return !!((s.values && s.values.length) || s.lo || s.hi || s.from || s.to);
    };
    return normSlicers((state.slicers || []).filter(act));
  }
  function appliedScope(tile){
    const spec = tile && typeof state !== 'undefined' && Array.isArray(state.dash) ? state.dash[+tile.dataset.ti] : null;
    const cut = (spec && spec.cutoff) || (typeof state !== 'undefined' && state.cutoff) || '';
    if (!spec) return {slicers: globalSlicers(cut), cf: null};
    const D = (typeof window !== 'undefined' && window.DASH) || {};
    let P = null;
    if (typeof D.plan === 'function'){
      try {
        if (!Array.isArray(state.slicers)) state.slicers = [];
        P = D.plan(spec);
      } catch (e) { P = null; }
    }
    const vals = Array.isArray(spec.vals) ? spec.vals : [];
    const knownFacts = P && typeof D.factsOf === 'function' ? (!vals.length || D.factsOf(spec).length > 0) : !!P;
    const slicers = P && knownFacts
      ? normSlicers((P.on || []).map(dim => (state.slicers || []).find(s => s && s.dim === dim && (typeof D.active !== 'function' || D.active(s, cut)))).filter(Boolean))
      : globalSlicers(cut);
    let cf = null;
    if (P && knownFacts) cf = normCf(P.cf);
    else {
      const F = typeof state !== 'undefined' ? state.dashFocus : null;
      if (F && !(F.src != null && spec.id != null && F.src === spec.id)) cf = normCf(F);
    }
    return {slicers, cf};
  }
  function slicerText(s){
    if (Array.isArray(s.values) && s.values.length) return `${dimLabel(s.dim)} = ${s.values.join(' or ')}`;
    return `${dimLabel(s.dim)} = ${(s.lo || '…')} to ${(s.hi || '…')}`;
  }
  function cfSummary(cf){
    if (!cf) return '';
    if (cf.kind === 'rows'){
      const picks = cf.picks.map(p => Object.keys(p).sort().map(d => `${dimLabel(d)} = ${p[d]}`).join(' and '));
      return 'cross-filter: ' + picks.join(' or ');
    }
    return `member filter: ${dimLabel(cf.attr)} = ${cf.values.join(' or ')}`;
  }
  function scopeSummary(sc){
    if (!sc) return '';
    const parts = (sc.slicers || []).map(slicerText);
    const c = cfSummary(sc.cf);
    if (c) parts.push(c);
    return parts.join('; ');
  }
  function cfDimsLabel(cf){
    if (!cf) return '';
    if (cf.kind === 'members') return dimLabel(cf.attr);
    const dims = [...new Set(cf.picks.flatMap(p => Object.keys(p)))].sort();
    return dims.map(dimLabel).join(' & ');
  }
  function sameRowScope(x, want){
    const xv = validScope(x.scope), wv = validScope(want.scope);
    if (xv && wv) return sameVal(normScope(x.scope), normScope(want.scope));
    if (!xv && !wv) return (x.filters || '') === (want.filters || '');
    return false;
  }
  function scopeDiff(w, tile){
    const nowScope = tile ? appliedScope(tile) : {slicers: globalSlicers(), cf: null};
    if (!validScope(w.scope)){
      const rec = w.filters || W('no_filters');
      const cur = scopeSummary(nowScope) || W('no_filters');
      return {drift: true, unknown: true, text: W('scope_unknown'),
        title: `Saved without per-tile filter scope (recorded: ${rec}) · Now: ${cur}`};
    }
    const orig = normScope(w.scope);
    const reasons = [];
    const oSl = new Map(orig.slicers.map(s => [s.dim, s]));
    const nSl = new Map(nowScope.slicers.map(s => [s.dim, s]));
    const allDims = [...new Set([...oSl.keys(), ...nSl.keys()])].sort();
    for (const d of allDims){
      const a = oSl.get(d), b = nSl.get(d);
      if (!a && b) reasons.push(W('slicer_added', {dim: dimLabel(d)}));
      else if (a && !b) reasons.push(W('slicer_removed', {dim: dimLabel(d)}));
      else if (!sameVal(a, b)) reasons.push(W('slicer_changed', {dim: dimLabel(d)}));
    }
    if (tile && !sameVal(orig.cf, nowScope.cf)){
      if (!orig.cf && nowScope.cf){
        reasons.push(W(nowScope.cf.kind === 'members' ? 'cf_added_members' : 'cf_added', {dim: cfDimsLabel(nowScope.cf)}));
      } else if (orig.cf && !nowScope.cf){
        reasons.push(W(orig.cf.kind === 'members' ? 'cf_removed_members' : 'cf_removed', {dim: cfDimsLabel(orig.cf)}));
      } else {
        const oD = cfDimsLabel(orig.cf), nD = cfDimsLabel(nowScope.cf);
        if (orig.cf.kind !== nowScope.cf.kind) reasons.push(W('cf_kind_changed', {from: oD, to: nD, fromKind: orig.cf.kind, toKind: nowScope.cf.kind}));
        else if (oD !== nD) reasons.push(W('cf_dim_changed', {from: oD, to: nD}));
        else reasons.push(W(nowScope.cf.kind === 'members' ? 'cf_changed_members' : 'cf_changed', {dim: nD}));
      }
    }
    if (!reasons.length) return {drift: false, unknown: false, text: '', title: ''};
    const pTxt = scopeSummary(orig) || W('no_filters');
    const nTxt = scopeSummary(tile ? nowScope : {slicers: nowScope.slicers, cf: orig.cf}) || W('no_filters');
    return {drift: true, unknown: false, text: W('filters_changed_why', {reason: reasons.join('; ')}),
      title: `Pinned tile scope: ${pTxt} · Now: ${nTxt}`};
  }

  const clone = v => JSON.parse(JSON.stringify(v));
  function canon(v){
    if (Array.isArray(v)) return v.map(canon);
    if (v && typeof v === 'object') return Object.fromEntries(Object.keys(v).sort().map(k => [k, canon(v[k])]));
    return v;
  }
  const sameVal = (a, b) => JSON.stringify(canon(a)) === JSON.stringify(canon(b));
  function canonKey(k){
    const s = String(k == null ? '' : k);
    if (s.startsWith('{') && s.endsWith('}')){
      try { const p = JSON.parse(s); if (p && typeof p === 'object' && !Array.isArray(p)) return JSON.stringify(canon(p)); } catch (e) {}
    }
    return s;
  }

  // A title is a caption. Only a unique tile with unchanged shelves and tile-level filters can supply a live value.
  function specFromTile(tile){
    const t = tile && state.dash[+tile.dataset.ti];
    if (!state.dashboardId || !t || t.id == null || state.dash.filter(x => x && x.id === t.id).length !== 1) return null;
    const vals = clone(t.vals || []);
    return {
      dashboardId: String(state.dashboardId), tileId: t.id,
      rows: clone(t.rows || []), vals,
      agg: vals.map(v => { const a = (t.agg || {})[v]; return a == null ? null : a; }),
      filters: clone(t.filters || []), vfil: clone(t.vfil || []), keyset: clone(t.keyset || [])
    };
  }
  function binding(tile){
    const s = specFromTile(tile);
    if (!s) return null;
    return JSON.stringify([s.dashboardId, s.tileId, s.rows, s.vals, s.agg, s.filters, s.vfil, s.keyset]);
  }
  function parseBinding(b){
    if (typeof b !== 'string' || !b) return null;
    try {
      const a = JSON.parse(b);
      if (!Array.isArray(a) || a.length < 5) return null;
      const full = a.length >= 8 && Array.isArray(a[5]) && Array.isArray(a[6]) && Array.isArray(a[7]);
      if (typeof a[0] !== 'string' || !a[0] || !Array.isArray(a[2]) || !Array.isArray(a[3]) || !Array.isArray(a[4])) return null;
      return {
        dashboardId: a[0], tileId: a[1], rows: a[2], vals: a[3], agg: a[4],
        filters: full ? a[5] : [], vfil: full ? a[6] : [], keyset: full ? a[7] : [], full
      };
    } catch (e) { return null; }
  }
  function validOrigin(o){
    return !!(o && typeof o === 'object'
      && typeof o.dashboardId === 'string' && o.dashboardId
      && Array.isArray(o.rows) && Array.isArray(o.vals) && Array.isArray(o.agg) && o.agg.length === o.vals.length
      && Array.isArray(o.filters) && Array.isArray(o.vfil) && Array.isArray(o.keyset)
      && typeof o.key === 'string' && typeof o.what === 'string');
  }
  function makeOrigin(s, key, what){
    return {
      dashboardId: s.dashboardId, rows: clone(s.rows), vals: clone(s.vals), agg: clone(s.agg),
      filters: clone(s.filters), vfil: clone(s.vfil), keyset: clone(s.keyset),
      key: String(key == null ? '' : key), what: String(what == null ? '' : what)
    };
  }
  function originOf(w){
    if (validOrigin(w.origin)) return w.origin;
    if (w.target != null) return null;
    const pb = parseBinding(w.binding);
    if (!pb || !pb.full) return null;
    return makeOrigin(pb, w.key || '', w.what);
  }
  function liveOf(w){
    const pb = parseBinding(w.binding);
    if (!pb || !pb.full) return null;
    return makeOrigin(pb, w.key || '', w.target != null ? w.target : w.what);
  }
  function fmtItem(x){
    if (typeof x === 'string') return x;
    if (!x || typeof x !== 'object') return String(x);
    if (x.col && x.op != null) return `${x.col} ${x.op} ${x.val ?? ''}`.trim();
    if (x.attr && (x.values || x.value != null)) return `${x.attr} = ${Array.isArray(x.values) ? x.values.join(' or ') : x.value}`;
    return JSON.stringify(canon(x));
  }
  function scopeText(s){
    const parts = [].concat(s.filters || [], s.vfil || [], s.keyset || []).map(fmtItem).filter(Boolean);
    return parts.length ? parts.join(', ') : W('scope_all');
  }
  function measureText(s, withAgg){
    if (!s.vals.length) return W('measure_none');
    return s.vals.map((v, i) => withAgg && s.agg[i] ? `${s.agg[i]}(${v})` : (withAgg ? `default(${v})` : v)).join(', ');
  }
  function rowsText(s){ return s.rows.length ? s.rows.join(' / ') : W('dim_none'); }
  function identityOf(w){
    const liveWhat = w.target != null ? w.target : w.what;
    if (!w.binding) return {kind: 'unbound', origLabel: w.what, liveLabel: liveWhat};
    const orig = originOf(w), live = liveOf(w);
    if (!orig || !live) return {kind: 'unverified', origLabel: w.what, liveLabel: liveWhat};
    const dDash = orig.dashboardId !== live.dashboardId;
    const dRows = !sameVal(orig.rows, live.rows);
    const dVals = !sameVal(orig.vals, live.vals);
    const dAgg = !sameVal(orig.agg, live.agg);
    const dScope = !sameVal([orig.filters, orig.vfil, orig.keyset], [live.filters, live.vfil, live.keyset]);
    const dKey = canonKey(orig.key) !== canonKey(live.key);
    const dWhat = orig.what !== live.what;
    if (!dDash && !dRows && !dVals && !dAgg && !dScope && !dKey && !dWhat)
      return {kind: 'same', origLabel: w.what, liveLabel: liveWhat};
    const oCtx = [], lCtx = [];
    if (dDash){ oCtx.push(W('dash_prefix', {id: orig.dashboardId})); lCtx.push(W('dash_prefix', {id: live.dashboardId})); }
    if (dRows){ oCtx.push(rowsText(orig)); lCtx.push(rowsText(live)); }
    if (dVals || dAgg){ oCtx.push(measureText(orig, dAgg)); lCtx.push(measureText(live, dAgg)); }
    if (dScope){ oCtx.push(scopeText(orig)); lCtx.push(scopeText(live)); }
    if (dKey && !dWhat && !oCtx.length){
      oCtx.push(W('key_prefix', {key: orig.key}));
      lCtx.push(W('key_prefix', {key: live.key}));
    }
    return {
      kind: 'cross',
      origLabel: oCtx.length ? `${orig.what} (${oCtx.join(' · ')})` : orig.what,
      liveLabel: lCtx.length ? `${live.what} (${lCtx.join(' · ')})` : live.what
    };
  }

  function find(w){
    if (!w.binding) return {};
    const tile = [...document.querySelectorAll('#tiles .tile[data-ti]')].find(t => binding(t) === w.binding);
    if (!tile) return {};
    const wantKey = canonKey(w.key || ''), wantWhat = w.target != null ? w.target : w.what;
    const matches = [...tile.querySelectorAll('[data-cfk]')].filter(m =>
      canonKey(m.dataset.cfk || '') === wantKey && read(m).what === wantWhat);
    return {tile, mark: matches.length === 1 ? matches[0] : null};
  }

  let pending = null, seq = 0;
  function add(mark){
    const tile = tileOf(mark), r = read(mark), spec = specFromTile(tile), b = spec ? binding(tile) : null;
    if (!b) return live('This tile needs a unique ID before it can be watched.');
    const key = mark.dataset.cfk || '', sc = appliedScope(tile);
    const w = {id: 'w' + Date.now().toString(36) + '-' + seq++, binding: b, tile: titleOf(tile), key, what: r.what, value: r.value,
      origin: makeOrigin(spec, key, r.what), scope: clone(sc),
      cutoff: cutOf(tile), filters: scopeSummary(sc), at: new Date().toISOString().slice(0, 16).replace('T', ' ')};
    const old = rows.find(x => x.id === pending);
    const wantRow = old || w;
    if (rows.some(x => x !== old && x.binding === b && canonKey(x.key) === canonKey(w.key) && (x.target != null ? x.target : x.what) === r.what && sameRowScope(x, wantRow))){
      if (pending){ pending = null; paint(); }
      live(W('already_watching')); open(true); return;
    }
    if (old){
      if (!validOrigin(old.origin)){ const rec = originOf(old); if (rec) old.origin = rec; }
      Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile});
      pending = null; save(); paint();
      const id = identityOf(old);
      if (id.kind === 'same') live(W('rebound_same'));
      else if (id.kind === 'unverified') live(W('rebound_unverified', {target: id.liveLabel, what: id.origLabel, value: old.value}));
      else live(W('rebound_diff', {target: id.liveLabel, what: id.origLabel, value: old.value}));
      return;
    }
    rows.push(w); save(); paint(); open(true); live(`Watching ${w.what}: ${w.value}`);
  }
  function remove(id){ rows = rows.filter(x => x.id !== id); if (pending === id) pending = null; save(); paint(); }
  function jump(id){
    const w = rows.find(x => x.id === id); if (!w) return;
    if (typeof switchTab === 'function') switchTab('dash');
    setTimeout(() => { const f = find(w), el = f.mark || f.tile; if (!el){ live(`${w.tile} is not on the dashboard any more`); return; }
      (f.tile || el).scrollIntoView({block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
      el.classList.add('watch-flash'); setTimeout(() => el.classList.remove('watch-flash'), 1600);
      const idInfo = identityOf(w);
      const label = idInfo.kind === 'same' ? w.what
        : idInfo.kind === 'unverified' ? `${idInfo.liveLabel} (unverified connection, pinned ${idInfo.origLabel})`
        : `${idInfo.liveLabel} (pinned ${idInfo.origLabel})`;
      live(f.mark ? `${label}, on ${w.tile}` : `${w.tile}: ${idInfo.liveLabel} is not drawn under the filters now`); }, 60);
  }

  let box, isOpen = true;
  function paint(){
    if (!box){
      box = document.createElement('aside'); box.id = 'watchbox'; box.setAttribute('aria-label', 'Watched numbers');
      box.addEventListener('click', e => { const t = e.target.closest('[data-wx],[data-wgo],[data-wbind],.watch-head'); if (!t) return;
        if (t.dataset.wbind){
          pending = pending === t.dataset.wbind ? null : t.dataset.wbind;
          paint(); live(pending ? W('rebind_prompt') + '.' : 'Rebind cancelled'); return;
        }
        if (t.dataset.wx) remove(t.dataset.wx); else if (t.dataset.wgo) jump(t.dataset.wgo); else open(); });
      box.addEventListener('keydown', e => { if (e.key === 'Escape'){ pending = null; paint(); open(false); box.querySelector('.watch-head').focus(); } });
      document.body.appendChild(box);
    }
    box.hidden = !rows.length;
    box.innerHTML = `<button type="button" class="watch-head" aria-expanded="${isOpen}"><span aria-hidden="true">◎</span> Watching ${rows.length}</button><ol class="watch-list">` + rows.map(w => {
      const f = find(w), now = f.mark ? read(f.mark).value : null, id = identityOf(w), same = now === w.value;
      const isCross = id.kind === 'cross', isUnv = id.kind === 'unverified', notSame = isCross || isUnv;
      const nowCut = f.tile ? cutOf(f.tile) : '';
      const state_ = pending === w.id ? esc(W('rebind_prompt'))
        : !w.binding ? esc(W('choose_tile'))
        : !f.tile ? `<span class="watch-gone">${esc(W('tile_missing'))}</span>`
        : now == null ? `<span class="watch-gone">${esc(isUnv ? W('unverified_gone', {target: id.liveLabel}) : isCross ? W('connected_gone', {target: id.liveLabel}) : W('not_drawn'))}</span>`
        : isUnv ? `<span class="watch-unverified">${esc(W('unverified_to', {target: id.liveLabel, value: now}))}</span>`
        : isCross ? `<span class="watch-rebound">${esc(W('connected_to', {target: id.liveLabel, value: now}))}</span>`
        : same ? `<span class="watch-same">${esc(W('same_now'))}</span>`
        : `<span class="watch-now">${esc(W('now_val', {value: now}))}</span>`;
      const fl = validScope(w.scope) ? (scopeSummary(normScope(w.scope)) || W('no_filters')) : (w.filters || W('no_filters'));
      const dInfo = scopeDiff(w, f.tile);
      const drift = dInfo.drift ? ` <span class="watch-drift${dInfo.unknown ? ' watch-scope-unknown' : ''}" title="${esc(dInfo.title)}">${esc(dInfo.text)}</span>` : '';
      const cutDrift = f.tile && nowCut && w.cutoff && nowCut !== w.cutoff ? ` <span class="watch-cutoff">${esc(W('cutoff_changed', {cutoff: nowCut}))}</span>` : '';
      const whatText = notSame ? W('pinned_prefix', {what: id.origLabel}) : w.what;
      const jumpTitle = notSame ? `Jump to ${id.liveLabel} on ${w.tile || 'Tile'}` : `Jump to it on ${w.tile || 'Tile'}`;
      const showBind = !f.tile || notSame || pending === w.id;
      return `<li><button type="button" class="watch-go" data-wgo="${esc(w.id)}" title="${esc(jumpTitle)}"><span class="watch-what">${esc(whatText)}</span>
        <span class="watch-val">${esc(w.value)}</span><span class="watch-meta">${esc(w.cutoff || '')} · ${esc(fl)} · pinned ${esc(w.at || '')}</span>
        <span class="watch-state">${state_}${drift}${cutDrift}</span></button>
        ${showBind ? `<button type="button" class="watch-bind" data-wbind="${esc(w.id)}">${esc(pending === w.id ? W('cancel_btn') : W('rebind_btn'))}</button>` : ''}
        <button type="button" class="watch-x" data-wx="${esc(w.id)}" aria-label="Stop watching ${esc(w.what)}">×</button></li>`;
    }).join('') + `</ol>`;
    open(isOpen);
  }
  function open(v){ isOpen = v === undefined ? !isOpen : v; if (!box) return;
    box.classList.toggle('shut', !isOpen); box.querySelector('.watch-head').setAttribute('aria-expanded', String(isOpen)); }

  let repaint; const soon = () => { clearTimeout(repaint); repaint = setTimeout(paint, 80); };
  function hook(){
    const D = window.DOCK; if (!D || !D.MENUS) return setTimeout(hook, 120);
    const m = D.MENUS.find(x => x.sel === '#tiles .tile[data-ti]'); if (!m || m.watch) return;
    const of = m.of; m.watch = true;
    m.of = (el, target) => { const spec = of(el, target); const mark = target && target.closest && target.closest('[data-cfk]');
      if (spec && mark){ const r = read(mark); spec.items.splice(spec.items.indexOf('-'), 0, {ic: '◎', t: pending ? W('rebind_menu', {what: r.what, value: r.value}) : W('watch_menu', {value: r.value}), run: () => add(mark)}); }
      return spec; };
  }
  hook();
  const obs = new MutationObserver(soon);
  const start = () => { const tl = $('#tiles'); if (tl) obs.observe(tl, {childList: true, subtree: true, attributes: true, attributeFilter: ['aria-label']}); paint(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.WATCH = {add, remove, jump, rows: () => rows.slice(), paint, read, KEY, WORDS: WMAP};
})();
