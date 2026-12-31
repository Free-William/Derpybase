// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// DERPYBase Studio's chart engine (DRAFT). One renderer for every chart Studio draws, library-free.
//
// The model is deliberately not Show Me's "dimension or measure, discrete or continuous". A chart reads a FRAME:
// cells keyed by any number of dimensions, each cell carrying a value AND its state (value, confirmed zero, no
// eligible result, partial because chains are held, compared against an incomplete period), plus the semantic
// properties the store already knows (additivity, time and knowledge clocks, hierarchy, multi-valued attributes).
// A frame can come from a star (Studio's drill-across query), from tall entity-attribute-value rows, nested
// attribute paths included (fromTall), or from nodes and edges (fromGraph). Marks state what they need in those
// semantic terms and refuse with a reason when the frame can't honestly give it. See viz/README.md.
//
// Runs in the browser (window.DViz) and in node (module.exports) so its rules can be tested without a page.
(function (root) {
  'use strict';
  const DV = {version: '0.1.0'};
  // BEGIN shared HTML escape (also embedded by Door)
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  // END shared HTML escape
  DV.esc = esc;
  let UID = 0;
  const r1 = x => Math.round(x * 10) / 10;

  // ------------------------------------------------------------------ states: a cell is never just a number
  // ok: a value. zero: approved facts exist and sum to zero. none: no eligible fact (never drawn as zero).
  // partial: a value, but held chains inside this cell are not in it. unknown: a source said "unknown".
  // immature: a comparison that leans on an incomplete period (R-LAG-90).
  DV.STATES = {
    ok: 'value', zero: 'confirmed 0', none: 'no eligible result', partial: 'partial (held chains not counted)',
    unknown: 'unknown', immature: 'compares against an incomplete period', suppressed: 'suppressed (a small cell)',
  };
  const hasVal = st => st === 'ok' || st === 'zero' || st === 'partial' || st === 'immature';
  DV.hasVal = hasVal;

  // ------------------------------------------------------------------ frames
  // F = {fields:{id:{name, kind:'dim'|'measure', additive, ratio, multivalued, time:'valid'|'knowledge'|null,
  //      order:[values], fmt(v), parent}}, dims:[ids], meas:[ids], cells:[{k, kv:{dim:value}, v:{}, st:{}, held:{},
  //      parts:{m:[num, den]}, n:{}}], maturity(dim, value) -> 'incomplete'|null, rowsOf(m, cell?) -> numbers,
  //      ghost: F at another cutoff, edges, meta}
  DV.frame = function (o) {
    const F = Object.assign({fields: {}, dims: [], meas: [], cells: [], meta: {}}, o);
    F.cells.forEach(c => { c.v = c.v || {}; c.st = c.st || {}; c.held = c.held || {}; c.parts = c.parts || {}; c.n = c.n || {};
      F.meas.forEach(m => { if (!c.st[m]) c.st[m] = c.v[m] == null ? 'none' : c.v[m] === 0 ? 'zero' : 'ok'; }); });
    return F;
  };
  const fld = (F, id) => F.fields[id] || {name: id};
  const nameOf = (F, id) => fld(F, id).name || id;
  DV.compact = (v, pre = '') => { const a = Math.abs(v), s = v < 0 ? '−' : ''; const f = (x, u) => s + pre + (x >= 100 ? Math.round(x) : +x.toFixed(x >= 10 ? 0 : 1)) + u; return a >= 1e9 ? f(a / 1e9, 'B') : a >= 1e6 ? f(a / 1e6, 'M') : a >= 1e3 ? f(a / 1e3, 'K') : s + pre + (a >= 10 || a === 0 ? Math.round(a) : +a.toFixed(2)); };
  const axOf = (F, m, v) => fld(F, m).axisFmt ? fld(F, m).axisFmt(v) : fmtOf(F, m, v);
  const fmtOf = (F, m, v) => v == null ? '' : (fld(F, m).fmt ? fld(F, m).fmt(v) : String(r1(v)));
  const isTime = (F, d) => !!fld(F, d).time;
  const mature = (F, d, v) => !(F.maturity && F.maturity(d, v) === 'incomplete');
  DV.valuesOf = function (F, d) {
    const seen = new Set(), out = [];
    F.cells.forEach(c => { const v = c.kv[d]; if (v !== undefined && !seen.has(v)) { seen.add(v); out.push(v); } });
    const ord = fld(F, d).order;
    if (ord) return out.sort((a, b) => (ord.indexOf(a) + 1 || 1e9) - (ord.indexOf(b) + 1 || 1e9) || String(a).localeCompare(String(b)));
    return out.sort((a, b) => String(a).localeCompare(String(b), 'en', {numeric: true}));
  };

  // Tall rows (entity, attribute, value), pivoted on read. Attribute names may be paths ("address.city"); a path
  // asked for as a dimension becomes a nested dimension. An entity with two values of an attribute belongs to both,
  // so that dimension is marked multi-valued and its parts don't add up to the whole: stacks and slices refuse it.
  // Plain rows (one per combination of dimensions) to a frame. A state column, if given, is per measure:
  // row[stateCol] = {paid: 'partial'} or a single state for all; heldCol likewise. Missing values stay "no result".
  // the words a BI tool's '<measure> state' measure returns (P1/T1), mapped to engine states
  const STATE_WORDS = {'no eligible result': 'none', 'confirmed zero': 'zero', confirmed: 'ok', partial: 'partial', unknown: 'unknown', immature: 'immature'};
  DV.fromRows = function (rows, o) {
    const dims = o.dims || [], meas = o.meas || [], fields = {};
    dims.forEach(d => fields[d] = Object.assign({name: d, kind: 'dim'}, (o.fields || {})[d]));
    meas.forEach(m => fields[m] = Object.assign({name: m, kind: 'measure', additive: true}, (o.fields || {})[m]));
    const per = (x, m) => x == null ? undefined : typeof x === 'object' ? x[m] : x;
    const cells = rows.map((r, i) => { const kv = {}, v = {}, st = {}, held = {};
      dims.forEach(d => kv[d] = r[d] == null || r[d] === '' ? '(not recorded)' : r[d]);
      meas.forEach(m => { const x = r[m]; v[m] = x == null || x === '' || Number.isNaN(+x) ? null : +x; const s = per(o.stateCol && r[o.stateCol], m); if (s) st[m] = STATE_WORDS[String(s).toLowerCase()] || s; const h = per(o.heldCol && r[o.heldCol], m); if (h) held[m] = +h; });
      return {k: JSON.stringify(dims.map(d => kv[d])), kv, v, st, held, rowCount: 1}; });
    return DV.frame({fields, dims, meas, cells, maturity: o.maturity || null});
  };
  DV.fromTall = function (rows, o) {
    const ent = o.entity || 'entity', att = o.attr || 'attr', val = o.value || 'value';
    const by = new Map();
    rows.forEach(r => { const e = r[ent]; if (!by.has(e)) by.set(e, {}); const a = by.get(e); (a[r[att]] = a[r[att]] || []).push(r[val]); });
    const dims = o.dims, m = o.measure, fields = {}, multi = {};
    dims.forEach(d => { fields[d] = {name: (o.names || {})[d] || d.split('.').pop(), kind: 'dim', path: d.split('.'), parent: d.includes('.') ? d.split('.').slice(0, -1).join('.') : null}; });
    const cells = new Map();
    for (const [e, a] of by) {
      let combos = [[]];
      dims.forEach(d => { const vs = a[d] && a[d].length ? [...new Set(a[d])] : ['(not recorded)']; if (vs.length > 1) multi[d] = true; const nx = []; combos.forEach(c => vs.forEach(v => nx.push([...c, v]))); combos = nx; });
      const w = m.attr ? (a[m.attr] || []).reduce((s, x) => s + (+x || 0), 0) : 1;
      combos.forEach(kv => { const k = JSON.stringify(kv); if (!cells.has(k)) cells.set(k, {k, kv: Object.fromEntries(dims.map((d, i) => [d, kv[i]])), v: {[m.id]: 0}, n: {[m.id]: 0}, rowCount: 0, members: new Set()});
        const c = cells.get(k); c.v[m.id] += w; c.n[m.id] += 1; c.rowCount += m.attr ? (a[m.attr] || []).length : 1; c.members.add(e); });
    }
    dims.forEach(d => { if (multi[d]) fields[d].multivalued = true; });
    fields[m.id] = {name: m.name || m.id, kind: 'measure', additive: true, unit: m.unit || (m.attr ? '' : 'entities')};
    return DV.frame({fields, dims, meas: [m.id], cells: [...cells.values()], meta: {source: 'tall', entities: by.size}});
  };

  // Nodes and edges, for relational marks (and the Gephi / Cytoscape round trip).
  DV.fromGraph = function (g, o = {}) {
    const fields = {node: {name: o.nodeName || 'Node', kind: 'dim'}, w: {name: o.weightName || 'Weight', kind: 'measure', additive: true}};
    const cells = g.nodes.map(n => ({k: n.id, kv: {node: n.id}, v: {w: n.weight ?? null}, st: n.state ? {w: n.state} : undefined}));
    return DV.frame({fields, dims: ['node'], meas: ['w'], cells, edges: g.edges, nodes: g.nodes, meta: {source: 'graph'}});
  };

  // ------------------------------------------------------------------ resolve a spec against a frame
  // S = {mark, x, color, facet, y:[measures], size, calc:{op, scope}, ref:[{type, value}], topN, sort, stack}
  DV.resolve = function (F, S) {
    const R = Object.assign({}, S), used = new Set();
    const pick = want => { if (want && F.dims.includes(want)) { used.add(want); return want; } return null; };
    R.facet = pick(S.facet);
    if (Array.isArray(S.x)) { R.x = S.x.filter(d => F.dims.includes(d)); R.x.forEach(d => used.add(d)); }
    else R.x = pick(S.x) || pick(F.dims.find(d => isTime(F, d) && fld(F, d).time === 'valid' && !used.has(d))) || pick(F.dims.find(d => !used.has(d)));
    R.color = pick(S.color) || pick(F.dims.find(d => !used.has(d)));
    R.extra = F.dims.filter(d => !used.has(d));
    R.y = (S.y && S.y.length ? S.y : F.meas).filter(m => F.meas.includes(m));
    return R;
  };

  // ------------------------------------------------------------------ the marks, and what each needs, in semantic terms
  const additive = (F, m) => { const f = fld(F, m); return f.additive !== false && !f.ratio; };
  const isStacked = (F, R, m) => (R.mark === 'bar' || R.mark === 'area') && !!R.color && additive(F, m) && R.stack !== false && !fld(F, R.color).multivalued && !fld(F, m).rank && !fld(F, m).signed;
  const multiIn = (F, R) => [R.color, ...(Array.isArray(R.x) ? R.x : [R.x])].filter(Boolean).find(d => fld(F, d).multivalued);
  const negIn = (F, ms) => ms.some(m => F.cells.some(c => hasVal(c.st[m]) && c.v[m] < 0));
  const why = {
    ratioStack: (F, m) => `${nameOf(F, m)} is a ratio of sums, so its parts don't add up to the whole. Stacks, slices and areas would mislead; lines, points and grouped bars don't.`,
    multi: (F, d) => `${nameOf(F, d)} is multi-valued (one member can hold more than one value), so its parts double count and can't be stacked or sliced.`,
  };
  const M = DV.MARKS = {};
  const mk = (id, o) => (M[id] = Object.assign({id}, o));
  mk('line', {label: 'Line', group: 'Time and trend', check(F, R) {
    if (!R.y.length) return 'needs a measure';
    if (!R.x || Array.isArray(R.x)) return 'needs one dimension along the axis, ideally a time dimension';
    if (R.extra.length) return `one dimension too many for a line (${R.extra.map(d => nameOf(F, d)).join(', ')}); facet by it instead`;
    if (!isTime(F, R.x) && !fld(F, R.x).order) return `${nameOf(F, R.x)} has no order, so a line between its values would draw a trend that isn't there. Use Bars`;
    return null; }, score(F, R) { return R.x && isTime(F, R.x) ? 10 : 2; }});
  mk('area', {label: 'Area', group: 'Time and trend', check(F, R) {
    const l = M.line.check(F, R); if (l) return l;
    const nonAdd = R.y.find(m => !additive(F, m)); if (nonAdd) return why.ratioStack(F, nonAdd);
    const mv = multiIn(F, R); if (mv) return why.multi(F, mv);
    if (negIn(F, R.y)) return 'has negative values; stacked areas would hide them. Use a line';
    return null; }, score(F, R) { return R.x && isTime(F, R.x) ? 6 : 1; }});
  mk('bar', {label: 'Bars', group: 'Compare', check(F, R) {
    if (!R.y.length) return 'needs a measure';
    if (!R.x || (Array.isArray(R.x) && !R.x.length)) return 'needs a dimension';
    if (R.extra.length) return `one dimension too many (${R.extra.map(d => nameOf(F, d)).join(', ')}); nest it on the axis or facet by it`;
    return null; }, score(F, R) { return R.x && !isTime(F, R.x) ? 9 : 5; }});
  mk('combo', {label: 'Combo', group: 'Compare', check(F, R) {
    if (R.y.length !== 2) return 'needs exactly two measures (bars on the left axis, a line on the right)';
    if (R.color || R.extra.length || R.facet) return `draws one bar and one point per ${R.x ? nameOf(F, R.x).toLowerCase() : 'step'}; remove ${nameOf(F, R.color || R.extra[0] || R.facet)} or use Bars with panels`;
    return M.line.check(F, R); }, score(F, R) { return R.y.length === 2 ? 7 : 0; }});
  mk('point', {label: 'Scatter', group: 'Relationships', check(F, R) {
    if (R.y.length < 2) return 'needs two measures (x and y); a third sizes the bubbles';
    if (!F.dims.length) return 'needs a dimension: one point per member of it';
    if (F.dims.length > 2) return 'needs one or two dimensions (points, then colour)';
    return null; }, score(F, R) { return R.y.length >= 2 ? 6 : 0; }});
  mk('heat', {label: 'Heatmap', group: 'Compare', check(F, R) {
    if (R.y.length !== 1) return 'needs exactly one measure';
    if (F.dims.length !== 2) return 'needs exactly two dimensions (rows and columns)';
    return null; }, score(F) { return F.dims.length === 2 ? 5 : 0; }});
  mk('kpi', {label: 'KPI cards', group: 'Summary', check(F, R) {
    if (!R.y.length) return 'needs a measure';
    if (F.dims.length > 1 || (F.dims.length === 1 && !isTime(F, F.dims[0]))) return 'needs no dimension, or only a time dimension for the sparkline';
    return null; }, score(F) { return F.dims.length <= 1 ? 4 : 0; }});
  mk('box', {label: 'Box and strip', group: 'Distribution', check(F, R) {
    if (!F.rowsOf) return 'needs row-level values, which this source does not give';
    if (R.y.length !== 1) return 'needs exactly one measure';
    if (fld(F, R.y[0]).ratio) return `${nameOf(F, R.y[0])} is a ratio of sums: it has no row-level values to distribute`;
    if (F.dims.length > 1) return 'needs one dimension (one box per value) or none';
    return null; }, score() { return 1; }});
  mk('hist', {label: 'Histogram', group: 'Distribution', check(F, R) { return M.box.check(F, R); }, score() { return 1; }});
  mk('treemap', {label: 'Treemap', group: 'Part to whole', check(F, R) {
    if (R.y.length !== 1) return 'needs exactly one measure';
    if (!additive(F, R.y[0])) return why.ratioStack(F, R.y[0]);
    if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; tiles of running totals double count`;
    if (!F.dims.length || F.dims.length > 2) return 'needs one or two dimensions (groups, then tiles)';
    const mv = F.dims.find(d => fld(F, d).multivalued); if (mv) return why.multi(F, mv);
    if (negIn(F, R.y)) return 'has negative values, and an area can\'t be negative. Use bars, which draw them below the axis';
    return null; }, score(F) { return F.dims.length === 2 ? 3 : 2; }});
  mk('waterfall', {label: 'Waterfall', group: 'Part to whole', check(F, R) {
    if (R.y.length !== 1) return 'needs exactly one measure';
    if (!additive(F, R.y[0])) return `${nameOf(F, R.y[0])} isn't additive, so the steps wouldn't add to the total`;
    if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; a waterfall of it would add the totals up again`;
    if (F.dims.length !== 1) return 'needs exactly one dimension (the steps)';
    return null; }, score() { return 1; }});

  // Crosstab: rows by columns, totals and subtotals by each measure's meaning (see aggregate()).
  const MAXCOLS = 80;
  mk('crosstab', {label: 'Crosstab', group: 'Tables', check(F, R) {
    if (!R.y.length) return 'needs a measure';
    if (F.dims.length > 4) return `has ${F.dims.length} dimensions; a crosstab past four can't be read. Filter, or remove one`;
    const bad = (R.cols || []).find(d => !F.dims.includes(d)); if (bad) return `${nameOf(F, bad)} is not in this question, so it can't go across`;
    const unsafe = restrictedIn(F).find(d => !kOf(F, d)); if (unsafe) return `${nameOf(F, unsafe)} is restricted and has no small-cell rule, so no view reads it`;
    const cols = xtCols(F, R), n = cols.reduce((a, d) => a * DV.valuesOf(F, d).length, 1) + (cols.length ? 1 : 0);
    if (n * R.y.length > MAXCOLS) return `would need ${n * R.y.length} columns; put ${nameOf(F, cols[cols.length - 1])} on rows, or use fewer measures`;
    return null; }, score(F, R) { return F.dims.length >= 2 && R.y.length >= 2 ? 4 : 2; }});
  // Filled map by a geographic dimension. Geometry: vendor/geo-new-england.js (ZIP3 tiles at approximate centroids).
  const geoIn = F => F.dims.filter(d => fld(F, d).geo);
  mk('span', {label: 'Spans', group: 'Time and trend', check(F, R) {
    if (R.y.length !== 2) return 'needs exactly two measures: where each span starts and where it ends';
    if (!R.x || Array.isArray(R.x)) return 'needs one dimension for the lanes (a track, a room, a person)';
    if (R.facet) return 'draws its lanes in one panel; remove the panels';
    const [a, b] = R.y, bad = F.cells.find(c => hasVal(c.st[a]) && hasVal(c.st[b]) && c.v[b] < c.v[a]);
    if (bad) return `has a span that ends before it starts (${nameOf(F, a)} ${fmtOf(F, a, bad.v[a])}, ${nameOf(F, b)} ${fmtOf(F, b, bad.v[b])})`;
    if (!F.cells.some(c => hasVal(c.st[a]) && hasVal(c.st[b]))) return 'has no row with both a start and an end';
    return null; }, score() { return 0; }});
  mk('map', {label: 'Map', group: 'Geography', check(F, R) {
    if (R.y.length !== 1) return 'needs exactly one measure (a filled map shades one)';
    if (!F.dims.length) return 'needs a geographic dimension, such as ZIP3';
    const nongeo = F.dims.filter(d => !fld(F, d).geo);
    if (!geoIn(F).length) return `${nameOf(F, nongeo[0])} is not a geographic dimension, so it has no place on a map. Use Bars or the Crosstab`;
    if (F.dims.length > 1) return `draws one area per ${nameOf(F, geoIn(F)[0])}; ${nameOf(F, nongeo[0] || geoIn(F)[1])} is one dimension too many. Filter to one value instead`;
    const d = geoIn(F)[0], G = geoData();
    if (!G || fld(F, d).geo !== 'zip3') return `has no shapes for ${nameOf(F, d)} (only ZIP3 tiles for New England are vendored)`;
    if (fld(F, d).restricted && !kOf(F, d)) return `${nameOf(F, d)} is restricted and has no small-cell rule, so no view reads it`;
    if (fld(F, d).restricted && F.cells.some(c => R.y.some(m => hasVal(c.st[m])) && c.pop == null)) return `${nameOf(F, d)} is restricted, and this source gives no member count per area, so small cells can't be suppressed`;
    return null; }, score() { return 12; }});
  mk('waffle', {label: 'Waffle', group: 'Part to whole', check(F, R) {
    if (R.y.length !== 1) return 'needs exactly one measure';
    if (!additive(F, R.y[0])) return why.ratioStack(F, R.y[0]);
    if (fld(F, R.y[0]).cumulative) return `${nameOf(F, R.y[0])} is already a running total; waffle cells of running totals double count`;
    if (F.dims.length !== 1) return 'needs exactly one dimension (the parts of the whole)';
    const mv = F.dims.find(d => fld(F, d).multivalued); if (mv) return why.multi(F, mv);
    if (negIn(F, R.y)) return 'has negative values, and a part-to-whole waffle cannot draw negative proportions. Use bars instead';
    return null; }, score(F) { return F.dims.length === 1 ? 3 : 0; }});
  mk('marimekko', {label: 'Marimekko', group: 'Part to whole', check(F, R) {
    if (!R.y.length) return 'needs a measure';
    const m = R.y[0], wm = R.widthMeasure || m;
    if (!additive(F, m) && !fld(F, m).partOfWhole) return why.ratioStack(F, m);
    if (wm !== m && !additive(F, wm) && !fld(F, wm).partOfWhole) return why.ratioStack(F, wm);
    if (fld(F, m).cumulative) return `${nameOf(F, m)} is already a running total; a Marimekko of running totals double counts`;
    if (F.dims.length !== 2) return 'needs exactly two dimensions (column widths and stacked segments)';
    const mv = F.dims.find(d => fld(F, d).multivalued); if (mv) return why.multi(F, mv);
    if (negIn(F, wm === m ? [m] : [m, wm])) return 'has negative values, and variable-width areas cannot be negative. Use bars instead';
    return null; }, score(F) { return F.dims.length === 2 ? 4 : 0; }});
  const GEO_LAYER_KINDS = new Set(['basemap', 'buffer', 'route', 'destination', 'origin']);
  mk('geo_layers', {label: 'Layered map', group: 'Geography', check(F, R) {
    const g = R.geo || {};
    if (g.radius != null && (!isFinite(+g.radius) || +g.radius < 0)) return `buffer radius must be a non-negative number (got ${g.radius})`;
    if (Array.isArray(R.layers)) {
      const bad = R.layers.find(l => !GEO_LAYER_KINDS.has(l.kind));
      if (bad) return `unknown map layer kind "${bad.kind}" (expected basemap, buffer, route, destination or origin)`;
    }
    const latF = g.destLat || 'dest_lat', lonF = g.destLon || 'dest_lon';
    if (!g.origin || !isFinite(+g.origin.lat) || !isFinite(+g.origin.lon)) return 'needs an origin point with numeric latitude and longitude';
    const hasCoords = F.cells.some(c => isFinite(+(c.v[latF] ?? c.kv[latF])) && isFinite(+(c.v[lonF] ?? c.kv[lonF])));
    if (F.cells.length && !hasCoords && !g.allowEmpty) return `needs numeric destination coordinates (${latF}, ${lonF}) on the frame`;
    return null; }, score() { return 0; }});

  // ------------------------------------------------------------------ what each tool can render natively
  // One table for Studio's target setting (Advanced, Tableau native, Power BI native), the exporters and the in-tool
  // plugin. Levels: 'native' (built into the tool), 'extension' (an official viz extension or a certified/AppSource
  // custom visual), 'drawn' (only DERPYBase draws it). `needs` says what data a view needs beyond the flat table a
  // Tableau worksheet or a Power BI visual hands over: 'rows' (that table), 'row_level' (unaggregated rows),
  // 'cutoffs' (values at every knowledge cutoff), 'prior_cutoff', 'holds' (held-chain counts per cell).
  // Checked 2026-12-03: Tableau's Sankey ships as a viz extension, not a mark type; Power BI has no built-in box plot.
  const N = (t, p, needs, note) => ({tableau: t, powerbi: p, needs, note});
  DV.TOOLS = {tableau: 'Tableau', powerbi: 'Power BI'};
  DV.NATIVE = {
    view: {
      table: N('native', 'native', ['rows'], {tableau: 'text table', powerbi: 'table or matrix'}),
      line: N('native', 'native', ['rows'], {tableau: 'line mark', powerbi: 'line chart'}),
      area: N('native', 'native', ['rows'], {tableau: 'area mark', powerbi: 'stacked area chart'}),
      bar: N('native', 'native', ['rows'], {tableau: 'bar mark', powerbi: 'clustered or stacked column chart'}),
      combo: N('native', 'native', ['rows'], {tableau: 'dual axis', powerbi: 'line and clustered column chart'}),
      point: N('native', 'native', ['rows'], {tableau: 'circle mark on two measures', powerbi: 'scatter chart'}),
      heat: N('native', 'native', ['rows'], {tableau: 'highlight table', powerbi: 'matrix with background colour scales'}),
      kpi: N('native', 'native', ['rows'], {tableau: 'text mark (BANs) with a sparkline sheet', powerbi: 'card and KPI visuals'}),
      box: N('native', 'extension', ['row_level'], {tableau: 'box plot from Show Me', powerbi: 'no built-in box plot; AppSource custom visuals only'}),
      hist: N('native', 'native', ['row_level'], {tableau: 'bins on a bar mark', powerbi: 'bin group on a column chart'}),
      treemap: N('native', 'native', ['rows'], {tableau: 'square mark (treemap)', powerbi: 'treemap'}),
      span: N('native', 'extension', ['rows'], {tableau: 'Gantt bar mark sized by a duration', powerbi: 'no span mark: a Gantt custom visual, or a stacked bar with a hidden first series'}),
      waterfall: N('extension', 'native', ['rows'], {tableau: 'no waterfall mark: a workaround of Gantt bars sized by a running total table calculation', powerbi: 'waterfall chart'}),
      pie: N('extension', 'native', ['rows'], {tableau: 'the pie mark is built in; a donut is a workaround of two pies on a dual axis with a blank one on top', powerbi: 'donut chart'}),
      tree: N('drawn', 'drawn', ['rows'], {tableau: 'no hierarchy-block chart', powerbi: 'the decomposition tree is a different view'}),
      sankey: N('extension', 'extension', ['rows'], {tableau: "Tableau's Sankey viz extension", powerbi: 'AppSource Sankey custom visual'}),
      graph: N('drawn', 'drawn', ['rows'], {tableau: 'no node-link layout', powerbi: 'no built-in network visual'}),
      crosstab: N('native', 'native', ['rows'], {tableau: 'text table (crosstab) with Analysis > Totals; a ratio total is recomputed only when the measure is an aggregate calculation such as SUM([Paid]) / SUM([Member months]); refused totals and suppressed cells are drawn by DERPYBase', powerbi: 'matrix visual with row and column subtotals; a DIVIDE(SUM(...), SUM(...)) measure is recomputed at each total; refused totals and suppressed cells are drawn by DERPYBase'}),
      map: N('extension', 'extension', ['rows', 'geometry'], {tableau: 'filled map; ZIP3 is not a built-in geographic role, so it needs a spatial file of ZIP3 shapes joined to the data', powerbi: 'filled map (Bing; Microsoft lists the Bing map visuals as scheduled for deprecation, replaced by Azure Maps) cannot geocode ZIP3; the shape map takes a custom TopoJSON but is still a preview feature (checked 2026-12-04)'}),
      waffle: N('drawn', 'extension', ['rows'], {tableau: 'no waffle mark: requires joining or unioning a 100-row scaffold template table', powerbi: 'no built-in waffle visual; requires AppSource custom visual or SVG DAX measure'}),
      marimekko: N('drawn', 'extension', ['rows'], {tableau: 'no variable-width bar mark: requires RUNNING_SUM/WINDOW_SUM table calcs on a bar chart', powerbi: 'no built-in Marimekko visual; requires AppSource Mekko custom visual'}),
      geo_layers: N('native', 'extension', ['rows', 'geometry'], {tableau: 'Mark Layers (2020.4+) plus manual MAKEPOINT/DISTANCE/BUFFER/MAKELINE calculated fields and a parameter action', powerbi: 'Azure Maps reference layers; no built-in geodesic buffer-filter interaction without DAX'}),
      belief: N('extension', 'extension', ['rows', 'cutoffs'], {tableau: 'the line coloured by cutoff is built in, but the value at every cutoff has to come from an extra file DERPYBase computes', powerbi: 'the line with the cutoff as its legend is built in, but the value at every cutoff has to come from an extra file DERPYBase computes'}),
    },
    calc: {
      pct_total: N('native', 'native', ['rows'], {tableau: 'quick table calculation: percent of total', powerbi: 'show value as percent of grand total'}),
      running: N('native', 'native', ['rows'], {tableau: 'quick table calculation: running total', powerbi: 'quick measure or visual calculation: running sum'}),
      pop: N('native', 'native', ['rows'], {tableau: 'quick table calculation: difference', powerbi: 'visual calculation: PREVIOUS'}),
      pop_pct: N('native', 'native', ['rows'], {tableau: 'quick table calculation: percent difference', powerbi: 'quick measure: month-over-month change'}),
      sply: N('native', 'native', ['rows'], {tableau: 'quick table calculation: year over year growth', powerbi: 'quick measure: year-over-year change'}),
      ytd: N('native', 'native', ['rows'], {tableau: 'quick table calculation: YTD total', powerbi: 'quick measure: year-to-date total'}),
      rolling3: N('native', 'native', ['rows'], {tableau: 'moving calculation, sum of 3', powerbi: 'visual calculation: MOVINGAVERAGE times 3, or a DAX window'}),
      rolling12: N('native', 'native', ['rows'], {tableau: 'moving calculation, sum of 12', powerbi: 'DAX DATESINPERIOD rolling 12 months'}),
      rank: N('native', 'native', ['rows'], {tableau: 'quick table calculation: rank', powerbi: 'visual calculation: RANK'}),
    },
    feature: {
      ref_avg: N('native', 'native', ['rows'], {tableau: 'reference line: average', powerbi: 'analytics pane: average line'}),
      ref_median: N('native', 'native', ['rows'], {tableau: 'reference line: median', powerbi: 'analytics pane: median line'}),
      ref_target: N('native', 'native', ['rows'], {tableau: 'reference line: constant', powerbi: 'analytics pane: constant line'}),
      ref_iqr: N('native', 'drawn', ['rows'], {tableau: 'reference band: 25th to 75th percentile', powerbi: 'the analytics pane has percentile lines but no band'}),
      ghost: N('drawn', 'drawn', ['rows', 'prior_cutoff'], {tableau: 'no prior-cutoff overlay', powerbi: 'no prior-cutoff overlay'}),
      nest: N('native', 'native', ['rows'], {tableau: 'nested headers', powerbi: 'hierarchical axis'}),
      facet: N('native', 'native', ['rows'], {tableau: 'panes on rows or columns', powerbi: 'small multiples'}),
      top_n: N('extension', 'extension', ['rows'], {tableau: 'the top N filter drops the rest; an Other bucket needs a set and a calculated field that folds the rest into it', powerbi: 'the Top N filter drops the rest; an Other bucket needs a calculated table or a DAX measure over a disconnected member list'}),
      labels: N('native', 'native', ['rows'], {tableau: 'mark labels', powerbi: 'data labels'}),
      replay: N('drawn', 'drawn', ['rows'], {tableau: 'no recorded replay', powerbi: 'no recorded replay'}),
      suppress: N('drawn', 'drawn', ['rows'], {tableau: 'no built-in small-cell suppression; a calculated field can blank small cells, and complementary suppression is left to the author', powerbi: 'no built-in small-cell suppression; a measure can blank small cells, and complementary suppression is left to the author'}),
      slicer: N('native', 'native', ['rows'], {tableau: 'filter card on a dashboard, applied to selected worksheets', powerbi: 'slicer visual'}),
      slicer_range: N('native', 'native', ['rows'], {tableau: 'range-of-dates filter', powerbi: 'between slicer on a date'}),
      cross_filter: N('native', 'native', ['rows'], {tableau: 'dashboard filter action', powerbi: 'cross-filter interaction'}),
      cross_highlight: N('native', 'native', ['rows'], {tableau: 'dashboard highlight action', powerbi: 'cross-highlight interaction'}),
      slicer_reach: N('drawn', 'drawn', ['rows'], {tableau: 'a filter that does not apply to a sheet is silent on that sheet', powerbi: 'edit interactions can turn a slicer off for a visual, but the visual does not say so or why'}),
      // Flows (flow/flow.js): one grammar from nodes up. Checked 2026-12-04: neither tool lays out a node-link graph;
      // Sankey and multi-step (alluvial) flows ship as Tableau viz extensions and AppSource custom visuals.
      flow_map: N('native', 'native', ['rows'], {tableau: 'circle marks on two position fields', powerbi: 'scatter chart on two position columns'}),
      flow_bubbles: N('native', 'native', ['rows'], {tableau: 'circle marks sized by a measure at fixed positions', powerbi: 'scatter chart with a size field'}),
      flow_network: N('drawn', 'drawn', ['rows'], {tableau: 'no node-link layout; links are hand-built paths from a densified table', powerbi: 'no built-in network visual'}),
      flow_sankey: N('extension', 'extension', ['rows'], {tableau: "Tableau's Sankey viz extension; returns to an earlier column are not drawn", powerbi: 'AppSource Sankey custom visual'}),
      flow_alluvial: N('extension', 'extension', ['rows'], {tableau: 'a multi-level Sankey viz extension, with the steps built in a calculated table first', powerbi: 'AppSource multi-level Sankey or alluvial custom visual'}),
      flow_dots: N('drawn', 'drawn', ['row_level'], {tableau: 'the Pages shelf steps marks through time, but marks do not travel along links or keep seats', powerbi: 'the play axis animates a scatter chart, but points do not travel along links'}),
      flow_journeys: N('drawn', 'drawn', ['row_level'], {tableau: 'the Pages shelf steps marks through time, but dots do not travel between zones on their own paths, and a clock that starts at each member\'s first contact is a calculated field', powerbi: 'the play axis animates a scatter chart, but points do not follow each member\'s path between zones'}),
      flow_nodes: N('drawn', 'drawn', ['rows'], {tableau: 'groups can merge values, but not by dragging one node onto another on the chart', powerbi: 'groups can merge values in the field list, not on the chart'}),
      flow_hy_payer: N('drawn', 'drawn', ['rows'], {tableau: 'Viz in Tooltip shows a chart on hover, but a chart cannot be drawn inside a mark on the canvas', powerbi: 'no visual draws a chart inside each node of a network or map'}),
      flow_hy_strip: N('native', 'extension', ['row_level'], {tableau: 'the strip alone is a Gantt bar chart; linking its rows to travelling dots is drawn', powerbi: 'a Gantt-style strip needs an AppSource custom visual; linking it to travelling dots is drawn'}),
      spotlight: N('drawn', 'drawn', ['rows'], {tableau: 'Pages shelf filters out non-active members unless paired with a 1=1 self-join workaround', powerbi: 'Play axis filters scatter charts only; no cross-visual spotlight cycle'}),
      rank_color: N('drawn', 'drawn', ['rows'], {tableau: 'requires a RANK() table calculation on colour with manual compute-using partitioning', powerbi: 'requires a RANKX() DAX measure wired to conditional formatting rules'}),
      spatial_ops: N('native', 'drawn', ['rows'], {tableau: 'MAKEPOINT, DISTANCE, BUFFER and MAKELINE calculated fields', powerbi: 'no built-in geodesic buffer or great-circle route primitive'}),
      direct_bind: N('drawn', 'drawn', ['rows'], {tableau: 'requires a parameter, a parameter action and often a helper sheet', powerbi: 'no click-to-parameter write-back on marks'}),
      states: N('drawn', 'drawn', ['rows', 'holds'], {tableau: 'can colour or shape by a state field; the badge, the off-axis ring and the held count are drawn', powerbi: 'can colour by a state field; the badge, the off-axis ring and the held count are drawn'}),
    },
  };
  // a plain-words name for every entry (the landing page's table prints these)
  DV.NATIVE_LABELS = {
    table: 'Table', line: 'Line', area: 'Area', bar: 'Bars', combo: 'Combo (two axes)', point: 'Scatter and bubble', heat: 'Heatmap', kpi: 'KPI cards',
    box: 'Box and strip', hist: 'Histogram', treemap: 'Treemap', span: 'Spans (Gantt bars)', waterfall: 'Waterfall', pie: 'Donut', tree: 'Tree blocks', sankey: 'Sankey',
    graph: 'Network', crosstab: 'Crosstab (matrix)', map: 'Filled map', waffle: 'Waffle chart', marimekko: 'Marimekko', geo_layers: 'Layered geo map', belief: 'Belief over time',
    pct_total: 'Percent of total', running: 'Running total', pop: 'Change vs previous', pop_pct: '% change vs previous', sply: 'Same period last year',
    ytd: 'Year to date', rolling3: 'Rolling 3 periods', rolling12: 'Rolling 12 periods', rank: 'Rank',
    ref_avg: 'Average line', ref_median: 'Median line', ref_target: 'Target line', ref_iqr: 'Middle-half band', ghost: 'Ghost at a prior cutoff',
    nest: 'Nested axis', facet: 'Small multiples', top_n: 'Top N with Other', labels: 'Data labels', replay: 'Replay the build',
    suppress: 'Small-cell suppression', slicer: 'Slicers', slicer_range: 'Range slicer on a date', cross_filter: 'Click a chart to cross-filter',
    cross_highlight: 'Cross-highlight', slicer_reach: "Says when a slicer can't reach a tile, and why",
    flow_map: 'Flows: nodes on a map', flow_bubbles: 'Flows: bubbles sized by a measure', flow_network: 'Flows: network of links',
    flow_sankey: 'Flows: Sankey bands', flow_alluvial: 'Flows: alluvial steps', flow_dots: 'Flows: members as travelling dots', flow_journeys: 'Flows: journeys through zones on a clock',
    flow_nodes: 'Flows: merge nodes by dragging', flow_hy_payer: 'Flows: a chart inside each node', flow_hy_strip: 'Flows: journey strip beside the dots',
    spotlight: 'Animated spotlight without filtering', rank_color: 'Colour by live measure rank', spatial_ops: 'Built-in geodesic distance, arcs and buffers', direct_bind: 'Direct mark-to-control binding',
    states: 'Result states on every mark',
  };
  Object.values(DV.NATIVE).forEach(g => Object.entries(g).forEach(([id, e]) => { e.label = DV.NATIVE_LABELS[id] || id; }));
  // {level, note, needs} for one item and tool; target 'advanced' allows everything
  DV.native = (kind, id, tool) => { const e = (DV.NATIVE[kind] || {})[id]; return e ? {level: e[tool], note: e.note[tool], needs: e.needs} : {level: 'drawn', note: 'not in the native-support table', needs: ['rows']}; };
  DV.allowed = (kind, id, target) => !target || target === 'advanced' || DV.native(kind, id, target).level === 'native';
  DV.notNative = (kind, id, target, label) => { const n = DV.native(kind, id, target); return `${label} isn't built into ${DV.TOOLS[target]} (${n.level === 'extension' ? 'only as an extension: ' : ''}${n.note}). Switch the target to Advanced to use it`; };

  DV.options = function (F, S, o = {}) {
    return Object.values(M).map(m => { const Rm = DV.resolve(F, Object.assign({}, S, {mark: m.id})); let why = m.check(F, Rm);
      if (!why && !DV.allowed('view', m.id, o.target)) why = DV.notNative('view', m.id, o.target, m.label);
      return {id: m.id, label: m.label, group: m.group, ok: !why, why: why || '', score: why ? -1 : m.score(F, Rm), native: {tableau: DV.native('view', m.id, 'tableau').level, powerbi: DV.native('view', m.id, 'powerbi').level}}; });
  };
  DV.suggest = function (F, S) { const o = DV.options(F, S).filter(x => x.ok).sort((a, b) => b.score - a.score); return o.length ? o[0].id : null; };

  // ------------------------------------------------------------------ quick calculations by meaning (browser first; K5 moves them into the kernel)
  // Each returns a new frame, or {refused: reason}. Refusals come from additivity and the period anchor.
  DV.CALCS = {
    pct_total: 'Percent of total', running: 'Running total', pop: 'Change vs previous period', pop_pct: '% change vs previous period', rank: 'Rank',
    ytd: 'Year to date', rolling3: 'Rolling 3 periods', rolling12: 'Rolling 12 periods', sply: 'Change vs same period last year',
  };
  DV.calc = function (F, S) {
    const c = S.calc; if (!c || !c.op) return F;
    const R = DV.resolve(F, S), op = c.op;
    const along = R.x && !Array.isArray(R.x) ? R.x : null;
    for (const m of R.y) {
      const f = fld(F, m);
      if ((op === 'pct_total' || op === 'running') && !additive(F, m))
        return {refused: op === 'pct_total'
          ? `Percent of total refused for ${f.name}: it is ${f.ratio ? 'a ratio of sums' : 'not additive'}, so the parts don't sum to a total. Show the ratio itself, or percent of total of its numerator.`
          : `Running total refused for ${f.name}: it is ${f.ratio ? 'a ratio of sums' : 'not additive'}, and adding it up over time would mean nothing.`};
      if (op === 'running' && f.semiAdditive) return {refused: `Running total refused for ${f.name}: it is a balance (semi-additive over time), so adding periods double counts.`};
      const onAxis = [...(Array.isArray(R.x) ? R.x : [R.x]), R.color].filter(Boolean);
      if (op === 'pct_total' && onAxis.some(d => fld(F, d).multivalued)) return {refused: why.multi(F, onAxis.find(d => fld(F, d).multivalued))};
      if (['ytd', 'rolling3', 'rolling12'].includes(op) && (!additive(F, m) || f.semiAdditive)) return {refused: `${DV.CALCS[op]} refused for ${f.name}: it is ${f.ratio ? 'a ratio of sums' : f.semiAdditive ? 'a balance' : 'not additive'}, so periods can't be added together.`};
    }
    if (['running', 'pop', 'pop_pct', 'ytd', 'rolling3', 'rolling12', 'sply'].includes(op) && !(along && (isTime(F, along) || fld(F, along).order)))
      return {refused: `${DV.CALCS[op]} needs an ordered dimension on the axis, such as a month. ${along ? nameOf(F, along) + ' has no declared order.' : ''}`.trim()};
    const G = Object.assign({}, F, {fields: Object.assign({}, F.fields), cells: F.cells.map(x => Object.assign({}, x, {v: Object.assign({}, x.v), st: Object.assign({}, x.st), parts: Object.assign({}, x.parts), base: x.v, bst: Object.assign({}, x.st)}))});
    const xs = along ? DV.valuesOf(F, along) : [null];
    const groupKey = (cell, without) => JSON.stringify(F.dims.filter(d => d !== without).map(d => cell.kv[d]));
    for (const m of R.y) {
      const f = G.fields[m] = Object.assign({}, F.fields[m]);
      const orig = F.fields[m];
      if (op === 'pct_total') {
        const scope = c.scope || (R.color && along ? 'x' : 'all');
        const tot = {};
        G.cells.forEach(x => { if (!hasVal(x.st[m])) return; const key = scope === 'x' ? String(x.kv[along]) : '*'; tot[key] = (tot[key] || 0) + x.v[m]; });
        const anyPartial = {}; G.cells.forEach(x => { if (x.st[m] === 'partial') anyPartial[scope === 'x' ? String(x.kv[along]) : '*'] = true; });
        G.cells.forEach(x => { if (!hasVal(x.st[m])) return; const key = scope === 'x' ? String(x.kv[along]) : '*'; x.v[m] = tot[key] ? x.v[m] / tot[key] : null; if (x.v[m] == null) x.st[m] = 'none'; else if (anyPartial[key] && x.st[m] !== 'partial') { x.st[m] = 'partial'; x.note = 'a share of a partial total'; } });
        Object.assign(f, {name: `${orig.name} · % of total${scope === 'x' ? ' within each ' + nameOf(F, along).toLowerCase() : ''}`, fmt: v => (100 * v).toFixed(1) + '%', additive: true, ratio: false, unit: '%', exp: {mul: 100, dp: 2, unit: 'percent'}, derived: op});
      } else if (op === 'running' || op === 'pop' || op === 'pop_pct') {
        const groups = {};
        G.cells.forEach(x => { (groups[groupKey(x, along)] = groups[groupKey(x, along)] || {})[String(x.kv[along])] = x; });
        Object.values(groups).forEach(g => {
          let run = 0, carry = false, started = false, prev = null;
          xs.forEach(xv => {
            const x = g[String(xv)];
            if (op === 'running') {
              if (!x) return;
              if (hasVal(x.bst[m])) { run += x.base[m]; x.v[m] = run; started = true; }
              else if (started) { x.v[m] = run; x.st[m] = 'ok'; x.note = 'no eligible facts in this period; the total is carried'; }
              else x.v[m] = null;
              if (x.bst[m] === 'partial') carry = true;
              if (carry && x.v[m] != null) { x.st[m] = 'partial'; x.note = 'a running total through a period with held chains'; }
              else if (x.v[m] != null && x.st[m] !== 'partial') x.st[m] = x.v[m] === 0 ? 'zero' : 'ok';
              return;
            }
            if (!x) { prev = null; return; }
            const pv = prev; prev = x;
            if (!pv || !hasVal(pv.bst[m]) || !hasVal(x.bst[m])) { x.v[m] = null; x.st[m] = 'none'; x.note = pv ? 'one side of the comparison has no eligible result' : 'no previous period'; return; }
            const a = x.base[m], b = pv.base[m];
            x.v[m] = op === 'pop' ? a - b : (b ? (a - b) / Math.abs(b) : null);
            if (x.v[m] == null) { x.st[m] = 'none'; x.note = 'the previous period is zero'; return; }
            const imm = !mature(F, along, xv) || !mature(F, along, pv.kv[along]);
            if (imm) { x.st[m] = 'immature'; x.note = `compares ${!mature(F, along, xv) ? xv : pv.kv[along]}, an incomplete period (R-LAG-90): the change is mostly claims still to arrive`; }
            else if (x.bst[m] === 'partial' || pv.bst[m] === 'partial') x.st[m] = 'partial';
            else x.st[m] = x.v[m] === 0 ? 'zero' : 'ok';
          });
        });
        if (op === 'running') Object.assign(f, {name: `${orig.name} · running total`, derived: op, cumulative: true});
        if (op === 'pop') Object.assign(f, {name: `${orig.name} · change vs previous ${nameOf(F, along).toLowerCase()}`, derived: op, additive: false, signed: true});
        if (op === 'pop_pct') Object.assign(f, {name: `${orig.name} · % change vs previous ${nameOf(F, along).toLowerCase()}`, fmt: v => (v >= 0 ? '+' : '') + (100 * v).toFixed(1) + '%', derived: op, additive: false, ratio: false, signed: true, unit: '%', exp: {mul: 100, dp: 2, unit: 'percent'}});
      } else if (op === 'ytd' || op === 'rolling3' || op === 'rolling12' || op === 'sply') {
        const N = op === 'rolling3' ? 3 : 12, groups = {};
        G.cells.forEach(x => { (groups[groupKey(x, along)] = groups[groupKey(x, along)] || {})[String(x.kv[along])] = x; });
        const yearOf = v => String(v).slice(0, 4);
        Object.values(groups).forEach(g => {
          xs.forEach((xv, i) => {
            const x = g[String(xv)]; if (!x) return;
            if (op === 'sply') { // the same period a year (12 steps of a monthly axis) earlier
              const pv = i >= 12 ? g[String(xs[i - 12])] : null;
              if (!pv || !hasVal(pv.bst[m]) || !hasVal(x.bst[m])) { x.v[m] = null; x.st[m] = 'none'; x.note = pv ? 'one side of the comparison has no eligible result' : 'no same period last year in the data'; return; }
              x.v[m] = x.base[m] - pv.base[m];
              const imm = !mature(F, along, xv) || !mature(F, along, pv.kv[along]);
              if (imm) { x.st[m] = 'immature'; x.note = 'compares an incomplete period (R-LAG-90)'; }
              else x.st[m] = x.bst[m] === 'partial' || pv.bst[m] === 'partial' ? 'partial' : x.v[m] === 0 ? 'zero' : 'ok';
              return;
            }
            const win = op === 'ytd' ? xs.slice(0, i + 1).filter(v => yearOf(v) === yearOf(xv)) : xs.slice(Math.max(0, i - N + 1), i + 1);
            if (op !== 'ytd' && i < N - 1) { x.v[m] = null; x.st[m] = 'none'; x.note = `fewer than ${N} periods before this one`; return; }
            const cs = win.map(v => g[String(v)]).filter(Boolean), vals = cs.filter(c => hasVal(c.bst[m]));
            if (!vals.length) { x.v[m] = null; x.st[m] = 'none'; return; }
            x.v[m] = vals.reduce((a, c) => a + c.base[m], 0);
            const held = cs.some(c => c.bst[m] === 'partial'), inc = win.some(v => !mature(F, along, v));
            x.st[m] = held ? 'partial' : x.v[m] === 0 ? 'zero' : 'ok';
            if (inc && !mature(F, along, xv)) x.note = 'the window ends in an incomplete period';
            else if (inc) { x.st[m] = 'immature'; x.note = 'the window includes an incomplete period'; }
            if (held) x.note = 'held chains inside the window are not counted';
          });
        });
        const per = nameOf(F, along).toLowerCase();
        Object.assign(f, op === 'sply' ? {name: `${orig.name} · change vs same ${per} last year`, derived: op, additive: false, signed: true}
          : {name: `${orig.name} · ${op === 'ytd' ? 'year to date' : `rolling ${N} ${per}s`}`, derived: op, cumulative: true});
      } else if (op === 'rank') {
        const scope = R.color && along ? 'x' : 'all', groups = {};
        G.cells.forEach(x => { if (hasVal(x.st[m])) (groups[scope === 'x' ? String(x.kv[along]) : '*'] = groups[scope === 'x' ? String(x.kv[along]) : '*'] || []).push(x); });
        Object.values(groups).forEach(g => { g.sort((a, b) => b.base[m] - a.base[m]); let rank = 0, last = null; g.forEach((x, i) => { if (x.base[m] !== last) rank = i + 1; last = x.base[m]; x.v[m] = rank; }); });
        Object.assign(f, {name: `${orig.name} · rank${scope === 'x' ? ' within each ' + nameOf(F, along).toLowerCase() : ''}`, fmt: v => '#' + v, additive: false, ratio: false, derived: op, rank: true, exp: {dp: 0, unit: 'rank'}});
      }
    }
    G.calcApplied = op;
    return G;
  };

  // Top N by a governed measure: ties at the cut are kept and said, the rest is "Other" for additive measures only.
  DV.topN = function (F, S) {
    const n = +S.topN; if (!n) return F;
    const R = DV.resolve(F, S), d = Array.isArray(R.x) ? R.x[R.x.length - 1] : R.x, m = R.y[0];
    if (!d || !m) return F;
    if (isTime(F, d) || fld(F, d).order) return Object.assign({}, F, {topNote: `Top N doesn't apply to ${nameOf(F, d)}: it is an ordered axis, and dropping periods would hide the gaps.`});
    const tot = {}; F.cells.forEach(c => { if (hasVal(c.st[m])) tot[c.kv[d]] = (tot[c.kv[d]] || 0) + c.v[m]; });
    const ranked = Object.entries(tot).sort((a, b) => b[1] - a[1]);
    if (ranked.length <= n) return F;
    const cut = ranked[n - 1][1], keep = new Set(ranked.filter(([, v], i) => i < n || v === cut).map(([k]) => k));
    const ties = keep.size - n, rest = ranked.length - keep.size;
    const out = F.cells.filter(c => keep.has(String(c.kv[d])) || keep.has(c.kv[d]));
    const other = new Map();
    if (additive(F, m)) F.cells.filter(c => !keep.has(String(c.kv[d])) && !keep.has(c.kv[d])).forEach(c => {
      const kv = Object.assign({}, c.kv, {[d]: `Other (${rest})`}), k = JSON.stringify(F.dims.map(x => kv[x]));
      const o = other.get(k) || {k: null, kv, v: {}, st: {}, held: {}, parts: {}, n: {}, other: true};
      F.meas.forEach(mm => { if (!additive(F, mm)) { o.v[mm] = null; o.st[mm] = 'none'; o.note = `${nameOf(F, mm)} can't be summed into Other`; return; }
        if (hasVal(c.st[mm])) { o.v[mm] = (o.v[mm] || 0) + c.v[mm]; o.st[mm] = o.st[mm] === 'partial' || c.st[mm] === 'partial' ? 'partial' : 'ok'; o.held[mm] = (o.held[mm] || 0) + (c.held[mm] || 0); } else o.st[mm] = o.st[mm] || 'none'; });
      other.set(k, o); });
    const G = Object.assign({}, F, {cells: out.concat([...other.values()])});
    G.fields = Object.assign({}, F.fields, {[d]: Object.assign({}, F.fields[d], {order: ranked.filter(([k]) => keep.has(k)).map(([k]) => k).concat(other.size ? [`Other (${rest})`] : [])})});
    G.topKeep = {d, keep};
    G.topNote = `Top ${n} ${nameOf(F, d).toLowerCase()} by ${nameOf(F, m)}${ties ? `, plus ${ties} tied at the cut` : ''}; ${rest} more ${additive(F, m) ? 'summed as Other' : 'not shown (a ratio can\'t be summed into Other)'}.`;
    return G;
  };

  // ------------------------------------------------------------------ restricted dimensions: small-cell suppression
  // A field marked restricted (Studio: ZIP3) is read only by the crosstab and the map, and only after this runs. A cell
  // with a value and fewer than k members behind it (c.pop) is suppressed: its value, numerator, denominator, held count
  // and member count are removed, and it can't be drilled. k defaults to 11, the CMS cell-size rule (no cell of 1 to 10).
  // With complementary: true, more cells are suppressed, smallest first, until the hidden cells are at least two and hold
  // at least k members together, so a total minus the visible areas reveals no single area and no small group; it still
  // reveals the hidden block's sum, so no view uses it to show a total. Every view (Table, Crosstab, Map) suppresses
  // without it, and any total that contains a suppressed cell is withheld instead.
  DV.SUPPRESS_K = 11;
  function restrictedIn(F) { return F.dims.filter(d => fld(F, d).restricted); }
  function kOf(F, d) { const s = fld(F, d).suppress; return s ? (typeof s === 'object' && s.k) || DV.SUPPRESS_K : 0; }
  DV.suppress = function (F, o = {}) {
    const rd = restrictedIn(F); if (!rd.length) return F;
    const k = Math.max(...rd.map(d => kOf(F, d))), unit = (fld(F, rd[0]).suppress || {}).unit || 'members';
    const valued = c => F.meas.some(m => hasVal(c.st[m])), pop = c => c.pop == null ? 0 : c.pop;
    const prim = new Set(), comp = new Set();
    F.cells.forEach((c, i) => { if ((valued(c) || pop(c) > 0) && pop(c) < k) prim.add(i); }); // a no-result cell over a few members still tells something about them
    let safe = !prim.size, why = '';
    if (o.complementary && prim.size) {
      const sum = () => [...prim, ...comp].reduce((a, i) => a + pop(F.cells[i]), 0);
      const cand = F.cells.map((c, i) => i).filter(i => !prim.has(i) && valued(F.cells[i])).sort((a, b) => pop(F.cells[a]) - pop(F.cells[b]) || String(F.cells[a].k).localeCompare(String(F.cells[b].k)));
      while ((prim.size + comp.size < 2 || sum() < k) && cand.length) comp.add(cand.shift());
      safe = prim.size + comp.size >= 2 && sum() >= k;
      if (!safe) why = `too few areas to hide the small ones behind; the total would give them away`;
    }
    const hide = (c, kind) => { const x = Object.assign({}, c, {v: {}, st: {}, held: {}, parts: {}, n: {}, pop: null, sup: kind, supK: k, k: null});
      Object.defineProperty(x, '__orig', {value: c, enumerable: false}); F.meas.forEach(m => { x.v[m] = null; x.st[m] = 'suppressed'; }); return x; };
    const out = Object.assign({}, F, {cells: F.cells.map((c, i) => prim.has(i) ? hide(c, 'primary') : comp.has(i) ? hide(c, 'complementary') : c)});
    out.suppression = {k, unit, dims: rd, primary: prim.size, complementary: comp.size, protected: !!o.complementary && safe, why};
    return out;
  };

  // ------------------------------------------------------------------ one total, by the measure's meaning
  // Additive: the sum of the cells that have a value (no-result cells are absent, never zeros). Ratio of sums (PMPM):
  // the numerators and the denominators are each summed, then divided, times the measure's scale; never a sum or a
  // mean of the cell ratios. Anything else, a total across a multi-valued dimension, and a total that would expose a
  // suppressed cell are refused with the reason. A held cell makes the total partial; an incomplete period, incomplete.
  const incOf = (F, c) => F.dims.some(d => !mature(F, d, c.kv[d])) || !!c.inc;
  function aggregate(F, cells, over, m) {
    const f = fld(F, m), out = {v: null, st: 'none', held: 0, inc: false, why: ''};
    const no = why => Object.assign(out, {st: 'refused', why});
    const mv = over.find(d => fld(F, d).multivalued);
    if (mv) return no(`${nameOf(F, mv)} is multi-valued (one member can hold more than one value), so a total across it would count members twice`);
    if (f.cumulative || f.derived || f.rank) return no(`${nameOf(F, m)} is computed cell by cell by a calculation; a total of it isn't defined`);
    if (f.semiAdditive && over.some(d => isTime(F, d))) return no(`${nameOf(F, m)} is a balance: it doesn't add across time`);
    const sup = cells.filter(c => c.st[m] === 'suppressed');
    if (sup.length && !(F.suppression && F.suppression.protected)) return no(F.suppression && F.suppression.why ? `withheld: ${F.suppression.why}` : `withheld: it contains ${sup.length} suppressed cell${sup.length > 1 ? 's' : ''}, which could be worked out from it by subtraction`);
    const src = cells.map(c => c.st[m] === 'suppressed' ? c.__orig : c).filter(Boolean);
    if (src.some(c => c.st[m] === 'unknown')) return Object.assign(out, {st: 'unknown', why: 'a cell in it is unknown'});
    out.held = src.reduce((a, c) => a + (+c.held[m] || 0), 0); out.inc = src.some(c => incOf(F, c));
    const partial = out.held > 0 || src.some(c => c.st[m] === 'partial');
    if (f.ratio) {
      // a denominator shared by several cells (parts[4], its group key: an all-member denominator not split by a
      // dimension it doesn't carry) is counted once per group, so the total is the overall ratio, not N times it
      let A = null, B = null; const denSeen = new Set();
      for (const c of src) { const p = c.parts && c.parts[m];
        if (!p) { if (hasVal(c.st[m])) return no(`${nameOf(F, m)} is a ratio of sums, and a cell in this total carries no numerator and denominator; a ratio total is never a sum or an average of ratios`); continue; }
        if (p[0] != null) A = (A || 0) + p[0];
        if (p[1] != null && !(p[4] != null && denSeen.has(p[4]))) { if (p[4] != null) denSeen.add(p[4]); B = (B || 0) + p[1]; } }
      if (A == null || !B) return out;
      let k = f.scale; if (k == null) { const c = src.find(x => hasVal(x.st[m]) && x.parts[m] && x.parts[m][0] && x.parts[m][1]); k = c ? c.v[m] * c.parts[m][1] / c.parts[m][0] : 1; }
      return Object.assign(out, {v: k * A / B, parts: [A, B], st: partial ? 'partial' : 'ok'});
    }
    if (!additive(F, m)) return no(`${nameOf(F, m)} isn't additive and has no numerator and denominator, so a total would be made up`);
    const vs = src.filter(c => hasVal(c.st[m])); if (!vs.length) return out;
    const v = vs.reduce((a, c) => a + c.v[m], 0);
    return Object.assign(out, {v, st: partial ? 'partial' : v === 0 ? 'zero' : 'ok'});
  }
  DV.aggregate = aggregate;

  // ------------------------------------------------------------------ crosstab model: entries on each axis, cells by meaning
  // Columns: S.cols if given, else the dimension with the fewest values (12 or fewer) when there are two or more.
  function xtCols(F, S) {
    if (Array.isArray(S.cols)) return S.cols.filter(d => F.dims.includes(d)).slice(0, 2);
    if (F.dims.length < 2) return [];
    const by = F.dims.map(d => [d, DV.valuesOf(F, d).length]).sort((a, b) => a[1] - b[1]);
    return by[0][1] <= 12 ? [by[0][0]] : [];
  }
  DV.crosstab = function (F, S) {
    const ms = (S.y && S.y.length ? S.y : F.meas).filter(m => F.meas.includes(m));
    const cols = xtCols(F, S), rows = F.dims.filter(d => !cols.includes(d));
    const sub = cells => ({fields: F.fields, cells});
    let n = 0;
    // rows: a stepped tree (each group row carries its subtotal), then the grand total
    const tree = (lvl, assign, cells) => DV.valuesOf(sub(cells), rows[lvl]).map(v => {
      const a = Object.assign({}, assign, {[rows[lvl]]: v}), cs = cells.filter(c => c.kv[rows[lvl]] === v);
      const node = {id: 'r' + n++, kind: lvl === rows.length - 1 ? 'leaf' : 'sub', assign: a, depth: lvl, dim: rows[lvl], value: v};
      if (node.kind === 'sub') node.children = tree(lvl + 1, a, cs);
      return node; });
    const roots = rows.length ? tree(0, {}, F.cells) : [];
    const grand = {id: 'rG', kind: 'grand', assign: {}, depth: 0};
    const colE = [];
    if (!cols.length) colE.push({id: 'cG', kind: 'grand', assign: {}});
    else {
      const outer = DV.valuesOf(F, cols[0]);
      outer.forEach(v => {
        if (cols.length === 1) colE.push({id: 'c' + colE.length, kind: 'leaf', assign: {[cols[0]]: v}});
        else { const inner = DV.valuesOf(sub(F.cells.filter(c => c.kv[cols[0]] === v)), cols[1]);
          inner.forEach(w => colE.push({id: 'c' + colE.length, kind: 'leaf', assign: {[cols[0]]: v, [cols[1]]: w}}));
          colE.push({id: 'c' + colE.length, kind: 'sub', assign: {[cols[0]]: v}}); }
      });
      colE.push({id: 'cG', kind: 'grand', assign: {}});
    }
    const flat = []; const walk = ns => ns.forEach(x => { flat.push(x); if (x.children) walk(x.children); }); walk(roots);
    const rowE = rows.length ? flat.concat([grand]) : [grand];
    const key = c => JSON.stringify(F.dims.map(d => c.kv[d])), byKey = new Map(F.cells.map(c => [key(c), c]));
    const rowCells = new Map(), cache = new Map();
    const match = (c, a) => Object.keys(a).every(d => c.kv[d] === a[d]);
    function get(r, c, m) {
      const ck = r.id + '|' + c.id + '|' + m; if (cache.has(ck)) return cache.get(ck);
      const a = Object.assign({}, r.assign, c.assign); let out;
      if (Object.keys(a).length === F.dims.length) {
        const cell = byKey.get(JSON.stringify(F.dims.map(d => a[d])));
        out = cell ? {v: cell.v[m], st: cell.st[m], held: cell.held[m] || 0, inc: incOf(F, cell), cell} : {v: null, st: 'none', held: 0, inc: false, absent: true};
      } else {
        if (!rowCells.has(r.id)) rowCells.set(r.id, F.cells.filter(x => match(x, r.assign)));
        out = aggregate(F, rowCells.get(r.id).filter(x => match(x, c.assign)), F.dims.filter(d => !(d in a)), m);
      }
      cache.set(ck, out); return out;
    }
    return {rows, cols, ms, roots, rowE, colE, get, grand};
  };
  // Row order for a sort: siblings move together and keep their children; values that aren't numbers go last.
  DV.xtOrder = function (X, sort) {
    const val = (node, s) => { const g = X.get(node, X.colE.find(c => c.id === s.col) || X.colE[X.colE.length - 1], s.m); return hasVal(g.st) ? g.v : null; };
    const sorted = ns => {
      if (!sort || !sort.dir) return ns;
      const sg = sort.dir === 'asc' ? 1 : -1;
      if (sort.label) return ns.slice().sort((a, b) => sg * String(a.value).localeCompare(String(b.value), 'en', {numeric: true}));
      return ns.slice().sort((a, b) => { const x = val(a, sort), y = val(b, sort); if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1; return sg * (x - y); });
    };
    const out = []; const walk = ns => sorted(ns).forEach(x => { out.push(x.id); if (x.children) walk(x.children); }); walk(X.roots);
    out.push(X.grand.id); return out.filter(id => X.rowE.some(r => r.id === id));
  };
  function geoData() { return DV.GEO || root.DVIZ_GEO || null; }
  function geoUSData() { return DV.GEO_US || root.DVIZ_GEO_US || null; }

  // ------------------------------------------------------------------ spatial primitives (H-SPATIALCALC fix)
  // Native geodesic distance, bearing destination, buffer polygon ring and great-circle arc interpolation.
  const RAD = Math.PI / 180, DEG = 180 / Math.PI;
  const EARTH_R = {mi: 3958.7613, km: 6371.0088};
  DV.spatial = {
    EARTH_MI: EARTH_R.mi, EARTH_KM: EARTH_R.km,
    haversine(lat1, lon1, lat2, lon2, unit = 'mi') {
      const R = EARTH_R[unit] || EARTH_R.mi;
      const p1 = lat1 * RAD, p2 = lat2 * RAD, dp = (lat2 - lat1) * RAD, dl = (lon2 - lon1) * RAD;
      const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
      return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
    },
    destinationPoint(lat, lon, bearingDeg, dist, unit = 'mi') {
      const R = EARTH_R[unit] || EARTH_R.mi, d = dist / R, b = bearingDeg * RAD, p1 = lat * RAD, l1 = lon * RAD;
      const sinP2 = Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b);
      const p2 = Math.asin(Math.max(-1, Math.min(1, sinP2)));
      const l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
      return [l2 * DEG, p2 * DEG];
    },
    bufferRing(lat, lon, radius, unit = 'mi', steps = 72) {
      const pts = [];
      for (let i = 0; i <= steps; i++) pts.push(DV.spatial.destinationPoint(lat, lon, (360 * i) / steps, radius, unit));
      return pts;
    },
    greatCircle(lat1, lon1, lat2, lon2, steps = 24) {
      const p1 = lat1 * RAD, l1 = lon1 * RAD, p2 = lat2 * RAD, l2 = lon2 * RAD;
      const v1 = [Math.cos(p1) * Math.cos(l1), Math.cos(p1) * Math.sin(l1), Math.sin(p1)];
      const v2 = [Math.cos(p2) * Math.cos(l2), Math.cos(p2) * Math.sin(l2), Math.sin(p2)];
      const dot = Math.max(-1, Math.min(1, v1[0] * v2[0] + v1[1] * v2[1] + v1[2] * v2[2]));
      const om = Math.acos(dot);
      if (om < 1e-6) return [[lon1, lat1], [lon2, lat2]];
      const sinO = Math.sin(om), pts = [];
      for (let i = 0; i <= steps; i++) {
        const t = i / steps, a = Math.sin((1 - t) * om) / sinO, b = Math.sin(t * om) / sinO;
        const x = a * v1[0] + b * v2[0], y = a * v1[1] + b * v2[1], z = a * v1[2] + b * v2[2];
        pts.push([Math.atan2(y, x) * DEG, Math.atan2(z, Math.hypot(x, y)) * DEG]);
      }
      return pts;
    },
    withinBuffer(items, oLat, oLon, radius, unit = 'mi', getLat = x => x.dest_lat, getLon = x => x.dest_lon) {
      const out = [];
      for (const it of items) {
        const la = +getLat(it), lo = +getLon(it);
        if (!isFinite(la) || !isFinite(lo)) continue;
        const dist = DV.spatial.haversine(oLat, oLon, la, lo, unit);
        if (dist <= radius + 1e-9) out.push(Object.assign({}, it, {distance: dist}));
      }
      return out;
    },
  };

  // ------------------------------------------------------------------ spotlight & rank-color helpers (H-PAGES, H-RANKCOLOR)
  DV.spotlightCycle = function (F, o = {}) {
    const dim = o.dim || F.dims[0], m = o.measure || F.meas[0], order = o.order || 'desc';
    const tot = new Map();
    F.cells.forEach(c => { const k = c.kv[dim]; if (k == null) return; const v = hasVal(c.st[m]) ? c.v[m] : 0; tot.set(k, (tot.get(k) || 0) + v); });
    const rows = [...tot.entries()].map(([value, total]) => ({value, total}));
    if (order === 'desc') rows.sort((a, b) => b.total - a.total || String(a.value).localeCompare(String(b.value)));
    else if (order === 'asc') rows.sort((a, b) => a.total - b.total || String(a.value).localeCompare(String(b.value)));
    else { const ord = DV.valuesOf(F, dim); rows.sort((a, b) => ord.indexOf(a.value) - ord.indexOf(b.value)); }
    return rows.map((r, i) => ({rank: i + 1, value: r.value, total: r.total}));
  };
  DV.rankMap = function (F, dim, measure, dir = 'desc') {
    const seq = DV.spotlightCycle(F, {dim, measure, order: dir});
    const out = new Map();
    seq.forEach(r => out.set(String(r.value), r.rank));
    return out;
  };

  // ------------------------------------------------------------------ scales
  function niceTicks(lo, hi, n = 5) {
    if (lo === hi) { hi = lo + 1; }
    const span = hi - lo, step0 = Math.pow(10, Math.floor(Math.log10(span / n))), err = span / n / step0;
    const step = step0 * (err >= 7.5 ? 10 : err >= 3.5 ? 5 : err >= 1.5 ? 2 : 1);
    const a = Math.floor(lo / step) * step, b = Math.ceil(hi / step) * step, t = [];
    for (let v = a; v <= b + step / 2; v += step) t.push(Math.abs(v) < step / 1e6 ? 0 : v);
    return t;
  }
  DV.niceTicks = niceTicks;
  const lin = (d0, d1, r0, r1) => v => r0 + (r1 - r0) * (v - d0) / ((d1 - d0) || 1);

  // ------------------------------------------------------------------ shared SVG bits
  // the position sits on an outer group: a CSS animation's transform on the same element would replace it
  const badge = (x, y, o = {}) => `<g transform="translate(${r1(x)},${r1(y)})" pointer-events="none"><g class="dv-badge${o.d != null ? ' dv-in' : ''}"${o.d != null ? ` style="--d:${Math.round(o.d)}ms"` : ''}><circle r="5.2" fill="#8a5a00"/><rect x="-2.3" y="-2.6" width="1.6" height="5.2" fill="#fff"/><rect x=".7" y="-2.6" width="1.6" height="5.2" fill="#fff"/></g></g>`;
  DV.badge = badge;
  function defs(u, col) {
    return `<defs><pattern id="d${u}" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r="1.1" fill="#4b3fd1" fill-opacity=".55"/></pattern><pattern id="h${u}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff" fill-opacity=".0"/><line x1="0" y1="0" x2="0" y2="6" stroke="${col || '#8a8a94'}" stroke-width="2.2" stroke-opacity=".55"/></pattern>` +
      `<pattern id="g${u}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="5" stroke="#9a9aa3" stroke-width="1.6"/></pattern></defs>`;
  }
  // colour and size go in style, because the class rules (.dv-t) would beat presentation attributes
  const T = (x, y, s, o = {}) => { const st = [o.d != null ? `--d:${Math.round(o.d)}ms` : '', o.fill ? `fill:${o.fill}` : '', o.fs ? `font-size:${o.fs}px` : '', o.w ? `font-weight:${o.w}` : ''].filter(Boolean).join(';');
    return `<text x="${r1(x)}" y="${r1(y)}"${o.a ? ` text-anchor="${o.a}"` : ''}${st ? ` style="${st}"` : ''} class="${o.c || 'dv-t'}${o.d != null ? ' dv-in' : ''}">${esc(s)}</text>`; };
  const clip = (s, n) => { s = String(s); return s.length > n ? s.slice(0, n - 1) + '…' : s; };

  // A write needs one identifiable source row. Both edit adapters consume this gate.
  const editRule = {keys: 1, rows: 1, why: 'Read only. This mark does not identify a single source row.'};
  function markAttrs(ctx, mk) {
    const edit = mk.edit || mk.rowEdit;
    if (edit) {
      if (!ctx.editKeys) {
        ctx.editKeys = new Map();
        for (const row of ctx.editCells) ctx.editKeys.set(row.k, (ctx.editKeys.get(row.k) || 0) + 1);
      }
      const c = edit.cell, measures = edit.ms || [edit.m];
      if (c.k == null || ctx.editKeys.get(c.k) !== editRule.keys || c.other || ctx.computed ||
          (c.members != null && (c.members.size ?? c.members.length) !== editRule.rows) ||
          (c.rowCount != null && c.rowCount !== editRule.rows) ||
          !measures.every(m => (c.n[m] ?? c.rowCount) === editRule.rows)) {
        delete mk.edit; delete mk.rowEdit;
        mk.lines.push(editRule.why);
        if (mk.aria) mk.aria += '. ' + editRule.why;
      }
    }
    const i = ctx.marks.push(mk) - 1;
    return ` data-dv="${i}" role="graphics-symbol" aria-label="${esc(mk.aria || mk.lines.join(', '))}"${mk.cf ? ` data-cfd="${esc(mk.cf[0])}" data-cfv="${esc(mk.cf[1])}"` : ''}${ctx.anim ? ` class="dv-in ${mk.cls || ''}" style="--d:${Math.round(mk.delay || 0)}ms"` : mk.cls ? ` class="${mk.cls}"` : ''}`;
  }
  // a ratio's numerator or denominator in words and display units ("Paid amount (settled) $18,570"), never raw storage units
  const partTxt = (F, m, i, v) => { const p = (fld(F, m).partsOf || [])[i]; if (v == null) return (p ? p.name + ' ' : '') + 'none'; return p ? `${p.name} ${p.fmt ? p.fmt(v) : expV(p.exp, v)}` : String(+(+v).toFixed(2)); };
  DV.partTxt = partTxt;
  function stateLine(F, m, c) {
    const st = c.st[m], out = [];
    if (st === 'partial') out.push(`⏸ partial: ${c.held[m] ? c.held[m] + ' held chain(s) not counted' : 'held chains not counted'}`);
    if (st === 'none') out.push('no eligible result (not a zero)');
    if (st === 'zero') out.push('confirmed 0: approved facts sum to zero');
    if (st === 'immature') out.push('compares against an incomplete period (R-LAG-90)');
    if (st === 'unknown') out.push('a source reported this as unknown');
    if (st === 'suppressed') out.push(c.sup === 'complementary' ? 'suppressed to protect a smaller area: with it shown, a hidden cell could be worked out from the total (complementary suppression)' : `suppressed: fewer than ${c.supK || DV.SUPPRESS_K} members, so the value is not shown (small-cell rule)`);
    if (c.note && st !== 'none') out.push(c.note);
    if (c.note && st === 'none' && c.note !== 'no eligible result') out.push(c.note);
    const p = c.parts && c.parts[m]; if (p && p[0] != null) out.push(`= ${p[2] || partTxt(F, m, 0, p[0])} ÷ ${p[3] || partTxt(F, m, 1, p[1])}, each summed first`);
    return out;
  }

  // ------------------------------------------------------------------ cartesian panel: bar, line, area, combo
  function cartPanel(F, R, cells, box, ctx, opt) {
    const mark = R.mark, xs = Array.isArray(R.x) ? R.x : [R.x];
    const xd = xs[xs.length - 1], nest = xs.slice(0, -1);
    const ms = mark === 'combo' ? [R.y[0]] : [opt.m];
    const m2 = mark === 'combo' ? R.y[1] : null;
    const colorD = mark === 'combo' ? null : R.color;
    const u = ctx.uid, mini = ctx.mini;
    // x positions: nested dimensions become grouped bands with headers
    const keyOf = c => JSON.stringify(xs.map(d => c.kv[d]));
    let xkeys = [];
    if (nest.length) { const seen = new Set(); const sorted = cells.slice().sort((a, b) => { for (const d of xs) { const o = DV.valuesOf(F, d); const r = o.indexOf(a.kv[d]) - o.indexOf(b.kv[d]); if (r) return r; } return 0; }); sorted.forEach(c => { const k = keyOf(c); if (!seen.has(k)) { seen.add(k); xkeys.push(k); } }); }
    else xkeys = DV.valuesOf(Object.assign({}, F, {cells}), xd).map(v => JSON.stringify([v]));
    if (R.sort && !isTime(F, xd) && !nest.length) {
      const tot = {}; cells.forEach(c => { const v = c.v[ms[0]]; if (hasVal(c.st[ms[0]])) tot[keyOf(c)] = (tot[keyOf(c)] || 0) + v; });
      if (R.sort === 'desc') xkeys.sort((a, b) => (tot[b] || 0) - (tot[a] || 0));
      if (R.sort === 'asc') xkeys.sort((a, b) => (tot[a] || 0) - (tot[b] || 0));
    }
    if (F.fields[xd] && F.fields[xd].order && !R.sort) { const o = F.fields[xd].order; if (!nest.length) xkeys.sort((a, b) => (o.indexOf(JSON.parse(a)[0]) + 1 || 1e9) - (o.indexOf(JSON.parse(b)[0]) + 1 || 1e9)); }
    const series = colorD ? DV.valuesOf(Object.assign({}, F, {cells}), colorD) : [null];
    const L = mini ? 2 : (opt.L || 62), Rt = mini ? 2 : (m2 ? 62 : 14), Tp = mini ? 2 : (m2 || opt.axisTitle ? 26 : 10), B = mini ? 2 : (nest.length ? 52 : 38);
    const X0 = box.x + L, X1 = box.x + box.w - Rt, Y0 = box.y + Tp, Y1 = box.y + box.h - B;
    const bw = (X1 - X0) / Math.max(1, xkeys.length), xc = i => X0 + bw * (i + .5);
    const cellAt = (xk, s) => cells.find(c => keyOf(c) === xk && (s == null || c.kv[colorD] === s));
    const stacked = mark !== 'combo' && isStacked(F, R, ms[0]);
    // y domain
    const vals = [];
    xkeys.forEach(xk => { let pos = 0, neg = 0; series.forEach(s => { const c = cellAt(xk, s); if (!c || !hasVal(c.st[ms[0]])) return; const v = c.v[ms[0]];
      if (stacked) { if (v >= 0) pos += v; else neg += v; } else vals.push(v); });
      if (stacked) vals.push(pos, neg); });
    if (ctx.ghost) ctx.ghost.cells.forEach(c => { if (hasVal(c.st[ms[0]])) vals.push(c.v[ms[0]]); });
    (opt.refs || []).forEach(r => r.value != null && vals.push(r.value));
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals, lo === 0 ? 1e-9 : 0);
    if (fld(F, ms[0]).rank) { lo = 0; hi = Math.max(1, ...vals); }
    let ticks = niceTicks(lo, hi, mini ? 2 : 5); lo = ticks[0]; hi = ticks[ticks.length - 1];
    // a fixed axis (S.domain.y = [lo, hi]): the axis stays put while the rows change, so a dragged or playing mark can be read
    if (R.domain && R.domain.y && !fld(F, ms[0]).rank) { lo = R.domain.y[0]; hi = R.domain.y[1]; ticks = niceTicks(lo, hi, mini ? 2 : 5).filter(t => t >= lo && t <= hi); }
    const y = fld(F, ms[0]).rank ? lin(hi, lo, Y0, Y1) : lin(lo, hi, Y1, Y0);
    const baseY = fld(F, ms[0]).rank ? Y1 : y(0);
    let g = '';
    // incomplete periods: a hatched band behind the marks, labelled once
    const incIdx = xkeys.map((xk, i) => (!mature(F, xd, JSON.parse(xk)[xs.length - 1]) ? i : -1)).filter(i => i >= 0);
    if (incIdx.length) {
      incIdx.forEach(i => { g += `<rect x="${r1(X0 + bw * i)}" y="${Y0}" width="${r1(bw)}" height="${r1(Y1 - Y0)}" fill="url(#h${u})" opacity=".55" class="dv-inc"/>`; });
      if (!mini) { const right = X0 + bw * incIdx[0] > X0 + (X1 - X0) * .55; g += right ? T(X1 - 4, Y0 + 10, 'incomplete · still filling', {a: 'end', c: 'dv-t dv-note'}) : T(X0 + bw * incIdx[0] + 4, Y0 + 10, 'incomplete · still filling (R-LAG-90)', {c: 'dv-t dv-note'}); }
    }
    if (!mini) {
      ticks.forEach(t => { const yy = y(t); g += `<line x1="${X0}" x2="${X1}" y1="${r1(yy)}" y2="${r1(yy)}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(X0 - 6, yy + 3.5, fld(F, ms[0]).rank ? '#' + t : axOf(F, ms[0], t), {a: 'end', c: 'dv-t dv-ax'}); });
      if (opt.axisTitle) g += T(box.x + 2, Y0 - 12, nameOf(F, ms[0]), {c: 'dv-t dv-axname'});
      // x labels: thin out when crowded; nested dimensions get a second row with brackets
      const step = nest.length ? 1 : Math.ceil(xkeys.length / Math.max(1, Math.floor((X1 - X0) / 56)));
      xkeys.forEach((xk, i) => { const kv = JSON.parse(xk); if (i % step === 0 || xkeys.length <= 12) g += T(xc(i), Y1 + 24, clip((nest.length ? (ctx.short || ctx.lab) : ctx.lab)(xd, kv[kv.length - 1]), Math.max(4, Math.floor(bw * step / 6.2))), {a: 'middle', c: 'dv-t dv-ax'}); });
      if (nest.length) { let start = 0; for (let i = 1; i <= xkeys.length; i++) { const a = JSON.parse(xkeys[start])[0], b = i < xkeys.length ? JSON.parse(xkeys[i])[0] : undefined;
        if (a !== b) { const x0 = X0 + bw * start + 3, x1 = X0 + bw * i - 3; g += `<path d="M${r1(x0)},${Y1 + 30} v4 H${r1(x1)} v-4" class="dv-bracket"/>` + T((x0 + x1) / 2, Y1 + 46, clip(ctx.lab(nest[0], a), Math.max(4, Math.floor((x1 - x0) / 6.5))), {a: 'middle', c: 'dv-t dv-ax2'}); start = i; } } }
    } else g += `<line x1="${X0}" x2="${X1}" y1="${r1(baseY)}" y2="${r1(baseY)}" class="dv-zero"/>`;
    // hit areas for the crosshair (one per x band), drawn first so marks sit above them
    if (!mini && (mark === 'line' || mark === 'area' || mark === 'combo')) xkeys.forEach((xk, i) => { g += `<rect x="${r1(X0 + bw * i)}" y="${Y0}" width="${r1(bw)}" height="${r1(Y1 - Y0)}" class="dv-hit" data-band="${i}"/>`; });
    const innerVals = nest.length && !colorD ? DV.valuesOf(Object.assign({}, F, {cells}), xd) : null;
    const rankColor = R.colorBy === 'rank' ? DV.rankMap(Object.assign({}, F, {cells}), colorD || xd, ms[0], R.rankDir || 'desc') : null;
    const rankPal = R.rankPalette || CATS;
    const col = (s, j, xk) => {
      if (rankColor) { const rkKey = s != null ? String(s) : (xk ? String(JSON.parse(xk)[xs.length - 1]) : ''); const rk = rankColor.get(rkKey); if (rk != null) return rankPal[(rk - 1) % rankPal.length]; }
      return s == null ? (innerVals && xk ? ctx.color(xd, JSON.parse(xk)[xs.length - 1], innerVals.indexOf(JSON.parse(xk)[xs.length - 1])) : (opt.color || ctx.color(null, ms[0], 0))) : ctx.color(colorD, s, j);
    };
    const spot = R.spotlight && R.spotlight.active != null ? R.spotlight : null;
    const spotOf = (c, s) => {
      if (!spot) return {cls: '', op: null};
      const sd = spot.dim || colorD || xd, val = c.kv[sd] != null ? c.kv[sd] : s;
      const hit = Array.isArray(spot.active) ? spot.active.includes(val) : String(val) === String(spot.active);
      return hit ? {cls: ' dv-spot-on', op: null} : {cls: ' dv-spot-dim', op: spot.dimOpacity != null ? spot.dimOpacity : 0.22};
    };
    const label = (xk, s) => { const kv = JSON.parse(xk); return xs.map((d, i) => ctx.lab(d, kv[i])).join(' › ') + (s != null ? ' · ' + ctx.lab(colorD, s) : ''); };
    const tipFor = (c, m, xk, s) => ({lines: [label(xk, s), `${nameOf(F, m)}: ${hasVal(c.st[m]) ? fmtOf(F, m, c.v[m]) : DV.STATES[c.st[m]]}`, ...stateLine(F, m, c), c.inc ? 'still filling at this cutoff (R-LAG-90)' : ''].filter(Boolean), k: c.k, m: c.drillM || m, cf: ctx.cf(c, colorD || xd), series: s, band: xkeys.indexOf(xk)});
    const noneY = Y1 + (mini ? 0 : 7);
    const noneMark = (i, s, j, c, m, xk) => `<circle cx="${r1(xc(i) + (series.length > 1 && !stacked ? (j - (series.length - 1) / 2) * Math.min(9, bw / series.length) : 0))}" cy="${r1(noneY)}" r="3.4" class="dv-none" stroke="${col(s, j)}"${markAttrs(ctx, Object.assign(tipFor(c, m, xk, s), {cls: 'dv-none-m', delay: i * ctx.stagger}))}/>`;
    // ghost: the same marks at the comparison cutoff, outlined
    const ghostAt = (xk, s) => ctx.ghost && ctx.ghost.cells.find(c => JSON.stringify(xs.map(d => c.kv[d])) === xk && (s == null || c.kv[colorD] === s));
    const partials = [];
    if (mark === 'bar' || mark === 'combo') {
      const m = ms[0];
      const gw = stacked || series.length === 1 ? bw * .72 : bw * .84 / series.length, stackTop = {}, stackTot = {};
      xkeys.forEach((xk, i) => {
        let pos = 0, neg = 0;
        series.forEach((s, j) => {
          const c = cellAt(xk, s); if (!c) return;
          const st = c.st[m], x = stacked || series.length === 1 ? xc(i) - gw / 2 : X0 + bw * i + bw * .08 + j * gw;
          const gc = ghostAt(xk, s);
          if (gc && hasVal(gc.st[m]) && !stacked) { const gy = y(gc.v[m]); g += `<rect x="${r1(x - 1.5)}" y="${r1(Math.min(gy, baseY))}" width="${r1(gw + 3)}" height="${r1(Math.abs(baseY - gy))}" class="dv-ghost"><title>${esc(label(xk, s))} at ${esc(ctx.ghostName || 'the comparison cutoff')}: ${esc(fmtOf(F, m, gc.v[m]))}</title></rect>`; }
          if (!hasVal(st)) { g += noneMark(i, s, j, c, m, xk); return; }
          const v = c.v[m];
          let y0, y1;
          if (stacked) { if (v >= 0) { y0 = y(pos); pos += v; y1 = y(pos); } else { y0 = y(neg); neg += v; y1 = y(neg); } stackTop[i] = Math.min(stackTop[i] ?? baseY, y(pos)); stackTot[i] = pos + neg; }
          else { y0 = baseY; y1 = y(v); }
          const top = Math.min(y0, y1), h = Math.max(v === 0 ? 0 : .8, Math.abs(y1 - y0));
          const inc = !mature(F, xd, JSON.parse(xk)[xs.length - 1]);
          const tip = Object.assign(tipFor(c, m, xk, s), {delay: i * ctx.stagger + j * 20, cls: 'dv-bar' + spotOf(c, s).cls, edit: stacked || mark === 'combo' || fld(F, m).rank || fld(F, m).derived ? null : {type: 'bar', m, cell: c, scale: {lo, hi, p0: Y1, p1: Y0}}});
          const sp = spotOf(c, s);
          if (v === 0) { g += `<rect x="${r1(x)}" y="${r1(baseY - 1)}" width="${r1(Math.max(1, gw))}" height="2" fill="${col(s, j)}"${markAttrs(ctx, tip)}/>`; return; }
          const fop = sp.op != null ? sp.op : (inc || st === 'immature' ? '.5' : null);
          g += `<rect x="${r1(x)}" y="${r1(top)}" width="${r1(Math.max(1, gw))}" height="${r1(h)}" rx="${mini ? 0 : Math.min(2, gw / 6)}" fill="${col(s, j, xk)}"${fop != null ? ` fill-opacity="${fop}"` : ''}${markAttrs(ctx, tip)}/>`;
          if (inc || st === 'immature') g += `<rect x="${r1(x)}" y="${r1(top)}" width="${r1(Math.max(1, gw))}" height="${r1(h)}" fill="url(#${st === 'immature' ? 'd' : 'h'}${u})" pointer-events="none"/>`;
          if (st === 'partial' && !mini) partials.push([x + gw / 2, v >= 0 ? top - 7 : top + h + 7, i * ctx.stagger + j * 20 + 300]);
          if (ctx.labels && !mini && !stacked && bw > 26) g += T(x + gw / 2, v >= 0 ? top - (st === 'partial' ? 15 : 4) : top + h + 12, fmtOf(F, m, v), {a: 'middle', c: 'dv-t dv-lbl'});
        });
      });
      if (stacked && ctx.labels && !mini && mark === 'bar' && bw > 30) Object.keys(stackTot).forEach(i => { g += T(xc(+i), stackTop[i] - 5, fmtOf(F, ms[0], stackTot[i]), {a: 'middle', c: 'dv-t dv-lbl'}); });
    }
    if (mark === 'line' || mark === 'area' || mark === 'combo') {
      const lm = mark === 'combo' ? m2 : ms[0];
      let yL = y, lo2, hi2;
      if (mark === 'combo') {
        const v2 = cells.filter(c => hasVal(c.st[lm])).map(c => c.v[lm]);
        const sameUnit = (fld(F, lm).unit || 'a') === (fld(F, ms[0]).unit || 'b');
        if (sameUnit) yL = y; else { const t2 = niceTicks(Math.min(0, ...v2), Math.max(0, ...v2, 1e-9), 5); lo2 = t2[0]; hi2 = t2[t2.length - 1]; yL = lin(lo2, hi2, Y1, Y0);
          if (!mini) t2.forEach(t => { g += T(X1 + 6, yL(t) + 3.5, axOf(F, lm, t), {c: 'dv-t dv-ax dv-ax-r'}); }); }
      }
      const base = {}; // stacked area baselines per x
      series.forEach((s, j) => {
        const pts = xkeys.map((xk, i) => { const c = cellAt(xk, s); return {i, xk, c, st: c ? c.st[lm] : 'none', v: c && hasVal(c.st[lm]) ? c.v[lm] : null}; });
        const style = colorD && fld(F, colorD).seriesStyle ? fld(F, colorD).seriesStyle(s) : {};
        const lc = mark === 'combo' ? (opt.color2 || '#D55E00') : col(s, j);
        const Y = (p) => { const b = stacked ? (base[p.i] || 0) : 0; return yL(b + p.v); };
        // ghost line at the comparison cutoff
        if (ctx.ghost && mark !== 'combo') { const gp = xkeys.map((xk, i) => { const gc = ghostAt(xk, s); return gc && hasVal(gc.st[lm]) ? [xc(i), yL(gc.v[lm])] : null; });
          let d = ''; gp.forEach((p, i) => { if (!p) return; d += (i && gp[i - 1] ? 'L' : 'M') + r1(p[0]) + ',' + r1(p[1]); }); if (d) g += `<path d="${d}" class="dv-ghostline" stroke="${lc}"><title>${esc(ctx.ghostName || 'comparison cutoff')}${s != null ? ' · ' + esc(ctx.lab(colorD, s)) : ''}</title></path>`; }
        // area fill per contiguous run
        if (mark === 'area') {
          let run = [];
          const flush = () => { if (run.length) { const top = run.map(p => `${r1(xc(p.i))},${r1(Y(p))}`), bot = run.slice().reverse().map(p => `${r1(xc(p.i))},${r1(yL(stacked ? (base[p.i] || 0) : 0))}`);
            g += `<path d="M${top.join('L')}L${bot.join('L')}Z" fill="${lc}" fill-opacity="${stacked ? .82 : .22}" class="dv-area${ctx.anim ? ' dv-in' : ''}"${ctx.anim ? ` style="--d:${j * 120}ms"` : ''}/>`; } run = []; };
          pts.forEach(p => { if (p.v == null) flush(); else run.push(p); }); flush();
        }
        // line segments: solid when both ends are settled values, dashed through incomplete periods, dotted through held
        if (!(mark === 'area' && stacked)) {
          for (let i = 1; i < pts.length; i++) {
            const a = pts[i - 1], b = pts[i]; if (a.v == null || b.v == null) continue;
            const inc = !mature(F, xd, JSON.parse(b.xk)[xs.length - 1]) || b.st === 'immature' || (b.c && b.c.inc);
            const held = a.st === 'partial' || b.st === 'partial';
            const dash = style.dash || (held ? '1.5 3.5' : inc ? '5 4' : '');
            g += `<line x1="${r1(xc(a.i))}" y1="${r1(Y(a))}" x2="${r1(xc(b.i))}" y2="${r1(Y(b))}" stroke="${lc}" stroke-width="${mini ? 1.6 : (style.width || 2.2)}"${dash ? ` stroke-dasharray="${dash}"` : ''}${b.c && b.c.inc ? ' stroke-opacity=".45"' : ''} stroke-linecap="round" class="dv-seg${ctx.anim ? ' dv-in' : ''}"${ctx.anim ? ` style="--d:${Math.round(b.i * ctx.stagger + j * (ctx.seriesDelay || 60))}ms"` : ''} data-series="${esc(s ?? '')}"/>`;
          }
        }
        // points: filled for values, ringed for partial, hollow on the axis for no eligible result
        pts.forEach(p => {
          if (!p.c) return;
          if (p.v == null) { if (!mini) g += `<circle cx="${r1(xc(p.i) + (series.length > 1 ? (j - (series.length - 1) / 2) * Math.min(9, bw / series.length) : 0))}" cy="${r1(noneY)}" r="3.4" class="dv-none" stroke="${lc}"${markAttrs(ctx, Object.assign(tipFor(p.c, lm, p.xk, s), {cls: 'dv-none-m', delay: p.i * ctx.stagger}))}/>`; return; }
          const show = !mini && !(mark === 'area' && stacked && p.st === 'ok') && (pts.length <= 40 || p.st !== 'ok');
          const r = 3.2;
          const tip = Object.assign(tipFor(p.c, lm, p.xk, s), {delay: p.i * ctx.stagger + j * (ctx.seriesDelay || 60), cls: 'dv-pt' + (show ? '' : ' dv-pt-h')});
          g += `<circle cx="${r1(xc(p.i))}" cy="${r1(Y(p))}" r="${mini ? 0 : r}" fill="${p.st === 'immature' || p.c.inc ? '#fff' : lc}" stroke="${lc}" stroke-width="1.4"${p.c.inc ? ' stroke-opacity=".6"' : ''} data-series="${esc(s ?? '')}" data-band="${p.i}"${markAttrs(ctx, tip)}/>`;
          if (p.st === 'partial' && !mini) partials.push([xc(p.i), Y(p) - 10, ctx.anim ? p.i * ctx.stagger + j * (ctx.seriesDelay || 60) : null]);
          if (ctx.labels && !mini && p.i === pts.length - 1 - [...pts].reverse().findIndex(q => q.v != null)) g += T(xc(p.i), Y(p) - 9, fmtOf(F, lm, p.v), {a: 'middle', c: 'dv-t dv-lbl'});
        });
        if (stacked) pts.forEach(p => { if (p.v != null) base[p.i] = (base[p.i] || 0) + p.v; });
        // end label: the series name at its last value, so a legend lookup isn't needed
        if (!mini && !opt.noEnd && s != null && series.length <= 6 && mark !== 'combo') { const last = pts.slice().reverse().find(p => p.v != null); if (last && last.i === pts.length - 1) ctx.endLabels.push({x: X1 + 4, y: Y(last), s: (ctx.endLab || ctx.lab)(colorD, s), col: lc, d: ctx.anim ? last.i * ctx.stagger + j * (ctx.seriesDelay || 60) : null}); }
      });
    }
    partials.forEach(([px, py, d]) => { g += badge(px, py, {d: ctx.anim ? d : null}); });
    // reference lines and bands
    (opt.refs || []).forEach(r => {
      if (r.lo != null) { g += `<rect x="${X0}" y="${r1(y(r.hi))}" width="${r1(X1 - X0)}" height="${r1(Math.abs(y(r.lo) - y(r.hi)))}" class="dv-band"><title>${esc(r.label)}</title></rect>`; if (!mini) g += T(X1 - 4, y(r.hi) - 4, r.label, {a: 'end', c: 'dv-t dv-ref'}); return; }
      if (r.value == null) return; const yy = y(r.value);
      g += `<line x1="${X0}" x2="${X1}" y1="${r1(yy)}" y2="${r1(yy)}" class="dv-refline ${r.type}"><title>${esc(r.label)}</title></line>`;
      if (!mini) g += T(X0 + 6, yy - 5, `${r.label}: ${fmtOf(F, ms[0], r.value)}`, {c: 'dv-t dv-ref'});
    });
    if (mark === 'combo' && !mini) { g += T(box.x + 2, Y0 - 14, '▇ ' + clip(nameOf(F, ms[0]), 40) + ' (left)', {c: 'dv-t dv-axname', fill: opt.color || ctx.color(null, ms[0], 0)}) + T(box.x + box.w - 2, Y0 - 14, '— ' + clip(nameOf(F, m2), 40) + ' (right)', {a: 'end', c: 'dv-t dv-axname', fill: '#b2541a'}); }
    return {svg: g, series: innerVals || series, colorD: innerVals ? xd : colorD, xkeys, plot: {X0, X1, Y0, Y1}, bw};
  }

  // ------------------------------------------------------------------ scatter
  function pointPanel(F, R, cells, box, ctx) {
    const [mx, my, ms] = R.y, d = F.dims[0], cd = F.dims[1] || null, mini = ctx.mini;
    const L = mini ? 2 : 64, B = mini ? 2 : 34, X0 = box.x + L, X1 = box.x + box.w - 16, Y0 = box.y + 10, Y1 = box.y + box.h - B;
    const pts = cells.filter(c => hasVal(c.st[mx]) && hasVal(c.st[my]));
    const out = cells.filter(c => !(hasVal(c.st[mx]) && hasVal(c.st[my])));
    // loops, not Math.min(...list): spreading runs out of stack past ~120k points, and hosts now hand over that many
    const lo = (f, a) => pts.reduce((m, c) => Math.min(m, f(c)), a), hi = (f, a) => pts.reduce((m, c) => Math.max(m, f(c)), a);
    const tx = niceTicks(lo(c => c.v[mx], 0), hi(c => c.v[mx], 1e-9), 5), ty = niceTicks(lo(c => c.v[my], 0), hi(c => c.v[my], 1e-9), 5);
    const x = lin(tx[0], tx[tx.length - 1], X0, X1), y = lin(ty[0], ty[ty.length - 1], Y1, Y0);
    const smax = ms ? hi(c => Math.abs(c.v[ms] || 0), 1e-9) : 1;
    let g = '';
    if (!mini) { tx.forEach(t => { g += `<line x1="${r1(x(t))}" x2="${r1(x(t))}" y1="${Y0}" y2="${Y1}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(x(t), Y1 + 14, fmtOf(F, mx, t), {a: 'middle', c: 'dv-t dv-ax'}); });
      ty.forEach(t => { g += `<line x1="${X0}" x2="${X1}" y1="${r1(y(t))}" y2="${r1(y(t))}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(X0 - 6, y(t) + 3.5, fmtOf(F, my, t), {a: 'end', c: 'dv-t dv-ax'}); });
      g += T((X0 + X1) / 2, Y1 + 29, nameOf(F, mx) + ' →', {a: 'middle', c: 'dv-t dv-axname'}) + T(X0 + 4, Y0 + 2, '↑ ' + nameOf(F, my), {c: 'dv-t dv-axname'}); }
    const series = cd ? DV.valuesOf(F, cd) : [null];
    // the engine room (../engines): past its draw threshold every point goes into one picture drawn by the GPU (or as
    // density), and only the biggest few keep their own SVG mark, tooltip and click (engines rows/policy.csv svg_marks_kept)
    const big = bigDots(pts, mx, my, x, y, box, ctx, (c, i) => { const s = cd ? c.kv[cd] : null; return s == null ? ctx.color(d, c.kv[d], i) : ctx.color(cd, s, series.indexOf(s)); });
    if (big) g += big.svg;
    (big ? big.keep : pts.slice().sort((a, b) => (b.v[ms] || 0) - (a.v[ms] || 0))).forEach((c, i) => {
      const s = cd ? c.kv[cd] : null, j = series.indexOf(s), col = s == null ? ctx.color(d, c.kv[d], i) : ctx.color(cd, s, j);
      const r = mini ? 1.6 : ms ? 3 + 15 * Math.sqrt(Math.abs(c.v[ms] || 0) / smax) : 4.5;
      const partial = [mx, my, ms].some(m => m && c.st[m] === 'partial');
      const inc = F.dims.some(dd => !mature(F, dd, c.kv[dd]));
      const lines = [F.dims.map(dd => ctx.lab(dd, c.kv[dd])).join(' · '), `${nameOf(F, mx)}: ${fmtOf(F, mx, c.v[mx])}`, `${nameOf(F, my)}: ${fmtOf(F, my, c.v[my])}`].concat(ms ? [`${nameOf(F, ms)}: ${fmtOf(F, ms, c.v[ms])}`] : []).concat(partial ? ['⏸ partial: held chains not counted'] : []).concat(inc ? ['incomplete period'] : []);
      g += `<circle cx="${r1(x(c.v[mx]))}" cy="${r1(y(c.v[my]))}" r="${r1(r)}" fill="${col}" fill-opacity="${inc ? .25 : .72}" stroke="${partial ? col : '#fff'}" stroke-width="${partial ? 1.6 : .8}"${partial ? ' stroke-dasharray="2 2"' : ''}${markAttrs(ctx, {lines, k: c.k, m: my, cf: ctx.cf(c, d), delay: i * 8, cls: 'dv-pt', series: s})}/>`;
      if (!mini && (pts.length <= 18 || i < 5)) g += T(x(c.v[mx]) + r + 3, y(c.v[my]) + 3.5, clip(ctx.lab(d, c.kv[d]), 18), {c: 'dv-t dv-lbl'});
    });
    if (!mini && out.length) g += T(X1, Y0 + 2, `${out.length} not plotted: no eligible result on one axis`, {a: 'end', c: 'dv-t dv-note'});
    return {svg: g, series, colorD: cd};
  }

  function bigDots(pts, mx, my, x, y, box, ctx, colorOf) {
    const E = typeof window !== 'undefined' && window.DERPY_ENGINES;
    if (!E || typeof document === 'undefined' || E.choose('draw', pts.length).engine === 'svg') return null;
    const n = pts.length, xs = new Float64Array(n), ys = new Float64Array(n), idx = new Uint8Array(n), pal = [], palIx = new Map();
    for (let i = 0; i < n; i++) {
      const c = pts[i]; xs[i] = x(c.v[mx]) - box.x; ys[i] = y(c.v[my]) - box.y;
      const col = colorOf(c, i); let j = palIx.get(col); if (j === undefined) { j = pal.length < 8 ? pal.length : 7; if (pal.length < 8) { pal.push(col); palIx.set(col, j); } } idx[i] = j;
    }
    const cv = document.createElement('canvas'), dpr = window.devicePixelRatio || 1; cv.width = Math.round(box.w * dpr); cv.height = Math.round(box.h * dpr);
    const lk = (typeof document !== 'undefined' && document.body && document.body.dataset && document.body.dataset.look) || 'desk';
    const out = E.dots(cv, {x: xs, y: ys, x0: 0, x1: box.w, y0: box.h, y1: 0, color: idx, palette: pal, r: ctx.mini ? 1 : 2.2, alpha: n > 200000 ? .35 : .6, look: lk, note: 'Studio chart', sync: true});
    const kept = +((E.rows.policy || []).find(p => p.id === 'svg_marks_kept') || {value: 1500}).value;
    const lab = (E.engines('draw').find(r => r.engine === out.engine) || {}).label || out.engine;
    return {keep: ctx.mini ? [] : pts.slice(0, kept), svg: `<image x="${r1(box.x)}" y="${r1(box.y)}" width="${r1(box.w)}" height="${r1(box.h)}" href="${cv.toDataURL('image/png')}" preserveAspectRatio="none" class="dv-bigdots" aria-hidden="true"/>` +
      (ctx.mini ? '' : T(box.x + box.w - 16, box.y + 22, `${n.toLocaleString()} points · ${lab} · ${Math.round(out.ms)} ms · the first ${Math.min(kept, n).toLocaleString()} keep their own tooltip`, {a: 'end', c: 'dv-t dv-note'}))};
  }

  // ------------------------------------------------------------------ heatmap (the Stakes red; small cells guarded)
  function heatPanel(F, R, box, ctx) {
    const m = R.y[0], [dr, dc] = isTime(F, F.dims[0]) ? [F.dims[1], F.dims[0]] : [F.dims[0], F.dims[1]];
    const rows = DV.valuesOf(F, dr), cols = DV.valuesOf(F, dc), mini = ctx.mini;
    const L = mini ? 0 : Math.min(170, 12 + 6.4 * Math.max(...rows.map(v => String(ctx.lab(dr, v)).length), 4)), Tp = mini ? 0 : 26;
    const cw = (box.w - L - (mini ? 0 : 8)) / Math.max(1, cols.length), ch = Math.min(mini ? 99 : 26, (box.h - Tp - (mini ? 0 : 20)) / Math.max(1, rows.length));
    const vs = F.cells.filter(c => hasVal(c.st[m])).map(c => c.v[m]), vmax = Math.max(...vs.map(Math.abs), 1e-9), neg = vs.some(v => v < 0);
    const guard = ctx.smallCell || 0;
    let g = '';
    const monthly = cols.every(c => /^\d{4}-\d{2}$/.test(String(c))) && cw < 34;
    if (!mini && monthly) cols.forEach((c, j) => { const s = String(c); g += T(box.x + L + cw * (j + .5), box.y + 20, 'JFMAMJJASOND'[+s.slice(5) - 1], {a: 'middle', c: 'dv-t dv-ax'}); if (!j || s.endsWith('-01')) g += T(box.x + L + cw * j + 1, box.y + 8, s.slice(0, 4), {c: 'dv-t dv-ax2'}); });
    else if (!mini) cols.forEach((c, j) => { if (cols.length <= 24 || j % Math.ceil(cols.length / 18) === 0) g += T(box.x + L + cw * (j + .5), box.y + 16, clip((ctx.short || ctx.lab)(dc, c), Math.max(3, Math.floor(cw / 5.6))), {a: 'middle', c: 'dv-t dv-ax'}); });
    rows.forEach((rv, i) => {
      if (!mini) g += T(box.x + L - 6, box.y + Tp + ch * (i + .5) + 4, clip(ctx.lab(dr, rv), 26), {a: 'end', c: 'dv-t dv-ax'});
      cols.forEach((cv, j) => {
        const c = F.cells.find(x => x.kv[dr] === rv && x.kv[dc] === cv); if (!c) return;
        const x = box.x + L + cw * j, y = box.y + Tp + ch * i, st = c.st[m];
        const small = guard && c.n && c.n[m] != null && c.n[m] > 0 && c.n[m] < guard;
        const inc = !mature(F, dc, cv) || !mature(F, dr, rv);
        let fill, txt = '';
        if (!hasVal(st)) fill = '#fff';
        else if (small) fill = `url(#g${ctx.uid})`;
        else { const p = Math.abs(c.v[m]) / vmax; fill = neg && c.v[m] < 0 ? heatBlue(p) : heatRed(p); txt = fmtOf(F, m, c.v[m]); }
        const lines = [`${ctx.lab(dr, rv)} · ${ctx.lab(dc, cv)}`, `${nameOf(F, m)}: ${hasVal(st) ? (small ? `hidden: built on ${c.n[m]} row(s), under the small-cell guard of ${guard}` : fmtOf(F, m, c.v[m])) : DV.STATES[st]}`, ...stateLine(F, m, c)].concat(inc ? ['incomplete period'] : []);
        g += `<rect x="${r1(x + .5)}" y="${r1(y + .5)}" width="${r1(Math.max(.5, cw - (cw < 20 ? .6 : 1)))}" height="${r1(Math.max(.5, ch - 1))}" rx="${mini ? 0 : 2}" fill="${fill}"${!hasVal(st) ? ' stroke="#d6d4ce" stroke-dasharray="2 2"' : ''}${markAttrs(ctx, {lines, k: c.k, m, cf: ctx.cf(c, dr), delay: (i + j) * 10, cls: 'dv-cell'})}/>`;
        if (inc && hasVal(st)) g += `<rect x="${r1(x + .5)}" y="${r1(y + .5)}" width="${r1(Math.max(.5, cw - 1))}" height="${r1(Math.max(.5, ch - 1))}" fill="url(#h${ctx.uid})" pointer-events="none"/>`;
        if (st === 'partial' && !mini) g += badge(x + cw - 6.5, y + 6.5);
        if (!mini && txt && cw > 46 && ch >= 16) g += `<text x="${r1(x + cw / 2)}" y="${r1(y + ch / 2 + 4)}" text-anchor="middle" class="dv-t dv-cellv" style="fill:${Math.pow(Math.abs(c.v[m]) / vmax, .55) > .55 ? '#fff' : '#1c1c21'}" pointer-events="none">${esc(txt)}</text>`;
      });
    });
    return {svg: g, h: Tp + ch * rows.length + (mini ? 0 : 10)};
  }
  function heatRed(p) { if (DV._ramps && DV._ramps.heat_red) return DV._ramps.heat_red(p); const a = [255, 245, 240], b = [165, 15, 21], t = Math.pow(p, .55); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; }
  function heatBlue(p) { if (DV._ramps && DV._ramps.heat_blue) return DV._ramps.heat_blue(p); const a = [244, 248, 255], b = [8, 69, 148], t = Math.pow(p, .55); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; }

  // ------------------------------------------------------------------ KPI cards: compare complete periods by default
  function kpiCards(F, R, ctx) {
    const td = F.dims[0] || null;
    return R.y.map((m, mi) => {
      const xs = td ? DV.valuesOf(F, td) : [];
      const at = v => F.cells.find(c => (td ? c.kv[td] === v : true));
      const done = xs.filter(v => mature(F, td, v)), last = done[done.length - 1], prev = done[done.length - 2];
      let cur, pc, note = '';
      if (td) { cur = last != null ? at(last) : null; pc = prev != null ? at(prev) : null; const inc = xs.filter(v => !mature(F, td, v)); if (inc.length) note = `${inc.length} later period(s) still filling, not compared`; }
      else cur = F.cells[0];
      const st = cur ? cur.st[m] : 'none', v = cur && hasVal(st) ? cur.v[m] : null;
      const pv = pc && hasVal(pc.st[m]) ? pc.v[m] : null;
      const d = v != null && pv != null ? v - pv : null, dp = d != null && pv ? d / Math.abs(pv) : null;
      // sparkline
      const W = 220, H = 46; let sp = '';
      if (td && xs.length > 1) {
        const pts = xs.map((x, i) => { const c = at(x); return {i, x, v: c && hasVal(c.st[m]) ? c.v[m] : null, inc: !mature(F, td, x)}; });
        const vv = pts.filter(p => p.v != null).map(p => p.v), lo = Math.min(...vv, 0), hi = Math.max(...vv, 1e-9);
        const X = i => 3 + (W - 6) * i / (xs.length - 1), Y = v => H - 4 - (H - 8) * (v - lo) / ((hi - lo) || 1);
        const firstInc = pts.findIndex(p => p.inc);
        if (firstInc >= 0) sp += `<rect x="${r1(X(firstInc) - (W - 6) / (xs.length - 1) / 2)}" y="0" width="${r1(W - X(firstInc) + (W - 6) / (xs.length - 1) / 2)}" height="${H}" fill="url(#h${ctx.uid})" opacity=".5"/>`;
        for (let i = 1; i < pts.length; i++) if (pts[i].v != null && pts[i - 1].v != null) sp += `<line x1="${r1(X(i - 1))}" y1="${r1(Y(pts[i - 1].v))}" x2="${r1(X(i))}" y2="${r1(Y(pts[i].v))}" stroke="${ctx.color(null, m, mi)}" stroke-width="1.8"${pts[i].inc ? ' stroke-dasharray="3 3"' : ''} stroke-linecap="round"/>`;
        pts.forEach(p => { if (p.v == null) sp += `<circle cx="${r1(X(p.i))}" cy="${H - 4}" r="2.4" class="dv-none" stroke="${ctx.color(null, m, mi)}"/>`; });
        const li = xs.indexOf(last); if (li >= 0 && pts[li].v != null) sp += `<circle cx="${r1(X(li))}" cy="${r1(Y(pts[li].v))}" r="3.4" fill="${ctx.color(null, m, mi)}"/>`;
        sp = `<svg viewBox="0 0 ${W} ${H}" class="dv-spark" aria-hidden="true">${defs(ctx.uid)}${sp}</svg>`;
      }
      const good = fld(F, m).higherIsBetter ?? (fld(F, m).lowerIsBetter ? false : undefined);
      const dcls = d == null ? '' : d === 0 ? 'flat' : (good === undefined ? 'neutral' : (d > 0) === good ? 'good' : 'bad');
      const lines = [`${nameOf(F, m)}${td && last != null ? ' · ' + ctx.lab(td, last) : ''}: ${v != null ? fmtOf(F, m, v) : DV.STATES[st]}`].concat(d != null ? [`vs ${ctx.lab(td, prev)}: ${d >= 0 ? '+' : '−'}${fmtOf(F, m, Math.abs(d))}${dp != null ? ` (${d >= 0 ? '+' : '−'}${Math.abs(100 * dp).toFixed(1)}%)` : ''}`] : []).concat(cur ? stateLine(F, m, cur) : []);
      return `<div class="dv-kpi" tabindex="-1"${markAttrs(ctx, {lines, k: cur ? cur.k : '__tot', m, delay: mi * 90, cls: 'dv-kpi-m'})}>
        <div class="dv-kpi-n">${esc(nameOf(F, m))}</div>
        <div class="dv-kpi-v">${v != null ? esc(fmtOf(F, m, v)) : `<span class="dv-kpi-none">${esc(DV.STATES[st])}</span>`}${st === 'partial' ? '<span class="dv-kpi-p" title="Held chains are not in this figure">⏸ partial</span>' : ''}</div>
        <div class="dv-kpi-d ${dcls}">${d != null ? `${d > 0 ? '▲' : d < 0 ? '▼' : '■'} ${esc(fmtOf(F, m, Math.abs(d)))}${dp != null ? ` · ${Math.abs(100 * dp).toFixed(1)}%` : ''} <span>vs ${esc(ctx.lab(td, prev))}</span>` : td ? '<span>no complete previous period to compare</span>' : ''}</div>
        <div class="dv-kpi-s">${td && last != null ? `Latest complete ${esc(nameOf(F, td).toLowerCase())}: <b>${esc(ctx.lab(td, last))}</b>` : ''}${note ? ` · ${esc(note)}` : ''}</div>${sp}</div>`;
    }).join('');
  }

  // ------------------------------------------------------------------ distributions from row-level values
  function quant(a, q) { if (!a.length) return null; const p = (a.length - 1) * q, lo = Math.floor(p), hi = Math.ceil(p); return a[lo] + (a[hi] - a[lo]) * (p - lo); }
  DV.quant = quant;
  function distPanel(F, R, box, ctx, kind) {
    const m = R.y[0], d = F.dims[0] || null, mini = ctx.mini;
    const groups = d ? DV.valuesOf(F, d).map(v => ({v, vals: F.rowsOf(m, v).slice().sort((a, b) => a - b)})) : [{v: null, vals: F.rowsOf(m, null).slice().sort((a, b) => a - b)}];
    const all = groups.flatMap(gr => gr.vals).sort((a, b) => a - b);
    if (!all.length) return {svg: T(box.x + 10, box.y + 20, 'No rows to distribute'), n: 0};
    const L = mini ? 2 : (kind === 'box' ? Math.min(160, 14 + 6.4 * Math.max(4, ...groups.map(gr => String(ctx.lab(d, gr.v ?? 'All')).length))) : 60), X0 = box.x + L, X1 = box.x + box.w - 14, Y0 = box.y + 8, Y1 = box.y + box.h - (mini ? 2 : 30);
    let g = '';
    if (kind === 'box') {
      // horizontal boxes, one per group, with every row as a jittered strip behind
      const p95 = quant(all, .95), pos = all.filter(v => v > 0), logS = all[0] >= 0 && pos.length && all[all.length - 1] / Math.max(quant(pos, .25), 1e-9) > 200;
      let t, x;
      if (logS) { const unit = Math.max(1, quant(pos, .05) / 10), f = v => Math.log10(1 + Math.max(0, v) / unit), hiE = Math.ceil(Math.log10(all[all.length - 1] || 1));
        t = [0]; for (let e = Math.floor(Math.log10(unit * 10)); e <= hiE; e++) t.push(Math.pow(10, e)); const fx = lin(0, f(t[t.length - 1]), X0, X1); x = v => fx(f(v)); }
      else { t = niceTicks(Math.min(0, all[0]), all[all.length - 1], 5); x = lin(t[0], t[t.length - 1], X0, X1); }
      const rh = (Y1 - Y0) / groups.length;
      if (!mini) t.forEach(tk => { g += `<line x1="${r1(x(tk))}" x2="${r1(x(tk))}" y1="${Y0}" y2="${Y1}" class="${tk === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(x(tk), Y1 + 14, fmtOf(F, m, tk), {a: 'middle', c: 'dv-t dv-ax'}); });
      groups.forEach((gr, i) => {
        const a = gr.vals, cy = Y0 + rh * (i + .5), bh = Math.min(22, rh * .55), col = d ? ctx.color(d, gr.v, i) : ctx.color(null, m, 0);
        if (!a.length) { g += T(X0 + 4, cy + 4, 'no rows', {c: 'dv-t dv-note'}); return; }
        const q1 = quant(a, .25), q2 = quant(a, .5), q3 = quant(a, .75), iqr = q3 - q1, lo = a.find(v => v >= q1 - 1.5 * iqr), hi = [...a].reverse().find(v => v <= q3 + 1.5 * iqr);
        let seed = 7 + i; const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
        const strip = a.length > 600 ? a.filter((_, j) => j % Math.ceil(a.length / 600) === 0) : a;
        if (!mini) strip.forEach(v => { g += `<circle cx="${r1(x(v))}" cy="${r1(cy + (rnd() - .5) * bh * 1.6)}" r="1.6" fill="${col}" fill-opacity=".28"/>`; });
        g += `<line x1="${r1(x(lo))}" x2="${r1(x(hi))}" y1="${r1(cy)}" y2="${r1(cy)}" stroke="#45454d" stroke-width="1.2"/><line x1="${r1(x(lo))}" x2="${r1(x(lo))}" y1="${r1(cy - bh / 3)}" y2="${r1(cy + bh / 3)}" stroke="#45454d"/><line x1="${r1(x(hi))}" x2="${r1(x(hi))}" y1="${r1(cy - bh / 3)}" y2="${r1(cy + bh / 3)}" stroke="#45454d"/>`;
        const lines = [`${d ? ctx.lab(d, gr.v) : 'All rows'}: ${a.length} rows`, `median ${fmtOf(F, m, q2)}`, `middle half ${fmtOf(F, m, q1)} to ${fmtOf(F, m, q3)}`, `whiskers ${fmtOf(F, m, lo)} to ${fmtOf(F, m, hi)} (1.5 × IQR)`, `${a.filter(v => v < lo || v > hi).length} beyond the whiskers`];
        g += `<rect x="${r1(x(q1))}" y="${r1(cy - bh / 2)}" width="${r1(Math.max(1, x(q3) - x(q1)))}" height="${r1(bh)}" rx="3" fill="${col}" fill-opacity=".85" stroke="#fff"${markAttrs(ctx, {lines, k: d ? JSON.stringify([gr.v]) : '__tot', m, cf: d ? ctx.cf({kv: {[d]: gr.v}}, d) : null, delay: i * 60, cls: 'dv-box'})}/><line x1="${r1(x(q2))}" x2="${r1(x(q2))}" y1="${r1(cy - bh / 2)}" y2="${r1(cy + bh / 2)}" stroke="#fff" stroke-width="2.2" pointer-events="none"/>`;
        if (!mini) g += T(X0 - 8, cy + 4, clip(d ? ctx.lab(d, gr.v) : 'All rows', 24), {a: 'end', c: 'dv-t dv-ax'});
      });
      if (!mini) g += T(X1, Y1 + 28, `${nameOf(F, m)}, one dot per ${F.rowGrain || 'row'}${logS ? ' · log scale: values span orders of magnitude' : ''}`, {a: 'end', c: 'dv-t dv-axname'});
    } else {
      // histogram: Freedman-Diaconis bins over all rows, stacked by group
      const q1 = quant(all, .25), q3 = quant(all, .75), bwd = Math.max((2 * (q3 - q1)) / Math.cbrt(all.length), (all[all.length - 1] - all[0]) / 40 || 1);
      const lo = Math.floor(all[0] / bwd) * bwd, nb = Math.max(1, Math.ceil((all[all.length - 1] - lo) / bwd + 1e-9));
      const bins = Array.from({length: nb}, () => groups.map(() => 0));
      groups.forEach((gr, gi) => gr.vals.forEach(v => { bins[Math.min(nb - 1, Math.floor((v - lo) / bwd))][gi]++; }));
      const cmax = Math.max(...bins.map(b => b.reduce((a, x) => a + x, 0)), 1), ty = niceTicks(0, cmax, mini ? 2 : 4);
      const x = lin(lo, lo + nb * bwd, X0, X1), y = lin(0, ty[ty.length - 1], Y1, Y0);
      if (!mini) { ty.forEach(t => { g += `<line x1="${X0}" x2="${X1}" y1="${r1(y(t))}" y2="${r1(y(t))}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(X0 - 6, y(t) + 3.5, String(t), {a: 'end', c: 'dv-t dv-ax'}); });
        niceTicks(lo, lo + nb * bwd, 6).filter(t => t >= lo && t <= lo + nb * bwd).forEach(t => { g += T(x(t), Y1 + 14, fmtOf(F, m, t), {a: 'middle', c: 'dv-t dv-ax'}); }); }
      bins.forEach((b, i) => { let acc = 0; b.forEach((n, gi) => { if (!n) return; const y0 = y(acc), y1 = y(acc + n); acc += n; const col = d ? ctx.color(d, groups[gi].v, gi) : ctx.color(null, m, 0);
        g += `<rect x="${r1(x(lo + i * bwd) + .5)}" y="${r1(y1)}" width="${r1(Math.max(.5, x(lo + (i + 1) * bwd) - x(lo + i * bwd) - 1))}" height="${r1(y0 - y1)}" fill="${col}" fill-opacity=".86"${markAttrs(ctx, {lines: [`${fmtOf(F, m, lo + i * bwd)} to ${fmtOf(F, m, lo + (i + 1) * bwd)}`, `${d ? ctx.lab(d, groups[gi].v) + ': ' : ''}${n} rows`], k: '__tot', m, delay: i * 12, cls: 'dv-bar', series: d ? groups[gi].v : null})}/>`; }); });
      if (!mini) g += T(X1, Y1 + 28, `${nameOf(F, m)} · rows per bin (bin width ${fmtOf(F, m, bwd)})`, {a: 'end', c: 'dv-t dv-axname'});
    }
    return {svg: g, n: all.length, series: d ? groups.map(gr => gr.v) : [null], colorD: d};
  }

  // ------------------------------------------------------------------ treemap (squarified)
  // ------------------------------------------------------------------ span panel: one bar per row from a start to an end, on a lane per value
  // (a Gantt bar, a stay, a clip on a track). Lanes run down, the two measures share the horizontal axis.
  function spanPanel(F, R, box, ctx) {
    const mini = ctx.mini, laneD = R.x, [m0, m1] = R.y, colorD = R.color && R.color !== laneD ? R.color : null;
    let lanes = DV.valuesOf(F, laneD); const ord = fld(F, laneD).order; if (ord) lanes = lanes.slice().sort((a, b) => (ord.indexOf(a) + 1 || 1e9) - (ord.indexOf(b) + 1 || 1e9));
    const series = colorD ? DV.valuesOf(F, colorD) : [null];
    const ok = F.cells.filter(c => hasVal(c.st[m0]) && hasVal(c.st[m1]));
    const longest = lanes.reduce((n, v) => Math.max(n, String(ctx.lab(laneD, v)).length), 0);
    const L = mini ? 2 : Math.min(150, Math.max(46, longest * 6.4 + 14)), Rt = mini ? 2 : 12, Tp = mini ? 2 : 8, B = mini ? 2 : 24;
    const X0 = box.x + L, X1 = box.x + box.w - Rt, Y0 = box.y + Tp, Y1 = box.y + box.h - B;
    const fixed = R.domain && R.domain.x;
    let lo = fixed ? fixed[0] : Math.min(...ok.map(c => c.v[m0]), ok.length ? Infinity : 0), hi = fixed ? fixed[1] : Math.max(...ok.map(c => c.v[m1]), ok.length ? -Infinity : 1);
    let ticks = niceTicks(lo, hi, mini ? 2 : Math.max(3, Math.min(10, Math.floor((X1 - X0) / 64))));
    if (fixed) ticks = ticks.filter(t => t >= lo && t <= hi); else { lo = ticks[0]; hi = ticks[ticks.length - 1]; }
    const x = lin(lo, hi, X0, X1), lh = (Y1 - Y0) / Math.max(1, lanes.length), bh = Math.max(3, Math.min(22, lh * .72));
    let g = '';
    if (!mini) {
      ticks.forEach(t => { g += `<line x1="${r1(x(t))}" x2="${r1(x(t))}" y1="${Y0}" y2="${Y1}" class="dv-grid"/>` + T(x(t), Y1 + 14, axOf(F, m0, t), {a: 'middle', c: 'dv-t dv-ax'}); });
      lanes.forEach((v, i) => { g += (i ? `<line x1="${X0}" x2="${X1}" y1="${r1(Y0 + lh * i)}" y2="${r1(Y0 + lh * i)}" class="dv-grid"/>` : '') + T(X0 - 6, Y0 + lh * (i + .5) + 3.5, clip(ctx.lab(laneD, v), Math.floor((L - 8) / 6)), {a: 'end', c: 'dv-t dv-ax'}); });
    }
    const scale = {lo, hi, p0: X0, p1: X1};
    F.cells.forEach((c, n) => { const i = lanes.indexOf(c.kv[laneD]); if (i < 0 || !hasVal(c.st[m0]) || !hasVal(c.st[m1])) return;
      const a = c.v[m0], b = c.v[m1], s = colorD ? c.kv[colorD] : null, j = colorD ? series.indexOf(s) : 0, xa = x(Math.max(lo, Math.min(hi, a))), xb = x(Math.max(lo, Math.min(hi, b))), w = Math.max(2, xb - xa), y = Y0 + lh * (i + .5) - bh / 2;
      const name = [ctx.lab(laneD, c.kv[laneD]), ...R.extra.map(d => ctx.lab(d, c.kv[d])), s != null ? ctx.lab(colorD, s) : null].filter(v => v != null && v !== '').join(' · ');
      const idx = ctx.marks.length, text = s != null ? ctx.lab(colorD, s) : R.extra.length ? ctx.lab(R.extra[0], c.kv[R.extra[0]]) : '';
      g += `<rect x="${r1(xa)}" y="${r1(y)}" width="${r1(w)}" height="${r1(bh)}" rx="${mini ? 0 : 3}" fill="${colorD ? ctx.color(colorD, s, j) : ctx.color(null, m0, 0)}"${markAttrs(ctx, {lines: [name, `${nameOf(F, m0)}: ${fmtOf(F, m0, a)}`, `${nameOf(F, m1)}: ${fmtOf(F, m1, b)}`], k: c.k, m: m0, cf: ctx.cf(c, colorD || laneD), series: s, cls: 'dv-bar dv-span', delay: n * ctx.stagger,
        edit: {type: 'span', ms: [m0, m1], cell: c, scale}})}/>`;
      if (!mini && text && w > 30) g += `<text x="${r1(xa + 5)}" y="${r1(y + bh / 2 + 3.5)}" class="dv-t dv-spanlab" data-dv-lab="${idx}" pointer-events="none">${esc(clip(text, Math.floor((w - 8) / 6)))}</text>`; });
    return {svg: `<g class="dv-body">${g}</g>`, series, colorD};
  }

  function squarify(items, x, y, w, h) {
    const out = [], tot = items.reduce((a, it) => a + it.v, 0); if (!tot) return out;
    const scale = w * h / tot; let rest = items.map(it => Object.assign({}, it, {a: it.v * scale})).filter(it => it.a > 0);
    while (rest.length) {
      const short = Math.min(w, h); let row = [rest[0]], i = 1;
      const worst = r => { const s = r.reduce((a, it) => a + it.a, 0), mx = Math.max(...r.map(it => it.a)), mn = Math.min(...r.map(it => it.a)); return Math.max(short * short * mx / (s * s), s * s / (short * short * mn)); };
      while (i < rest.length && worst(row.concat([rest[i]])) <= worst(row)) { row.push(rest[i]); i++; }
      const s = row.reduce((a, it) => a + it.a, 0);
      if (w >= h) { const cw = s / h; let yy = y; row.forEach(it => { const ch = it.a / cw; out.push(Object.assign(it, {x, y: yy, w: cw, h: ch})); yy += ch; }); x += cw; w -= cw; }
      else { const ch = s / w; let xx = x; row.forEach(it => { const cw = it.a / ch; out.push(Object.assign(it, {x: xx, y, w: cw, h: ch})); xx += cw; }); y += ch; h -= ch; }
      rest = rest.slice(i);
    }
    return out;
  }
  DV.squarify = squarify;
  function treemapPanel(F, R, box, ctx) {
    const m = R.y[0], [d1, d2] = F.dims, mini = ctx.mini;
    const ok = F.cells.filter(c => hasVal(c.st[m]) && c.v[m] > 0), none = F.cells.filter(c => !hasVal(c.st[m]));
    let g = '';
    const groups = d2 ? DV.valuesOf(F, d1).map((v, i) => ({v, i, cells: ok.filter(c => c.kv[d1] === v)})).map(gr => Object.assign(gr, {v2: gr.cells.reduce((a, c) => a + c.v[m], 0)})).filter(gr => gr.v2 > 0) : null;
    const tiles = d2 ? squarify(groups.map(gr => ({v: gr.v2, key: gr.v, gr})).sort((a, b) => b.v - a.v), box.x, box.y, box.w, box.h) : [{x: box.x, y: box.y, w: box.w, h: box.h, gr: {cells: ok, i: 0}}];
    tiles.forEach(T0 => {
      const pad = d2 && !mini ? 16 : 0;
      if (d2 && !mini) g += `<rect x="${r1(T0.x + 1)}" y="${r1(T0.y + 1)}" width="${r1(Math.max(0, T0.w - 2))}" height="${r1(Math.max(0, T0.h - 2))}" fill="#f2f1ee" rx="3"/>` + (T0.w > 50 ? T(T0.x + 6, T0.y + 12, clip(ctx.lab(d1, T0.key), Math.floor(T0.w / 6.5)), {c: 'dv-t dv-tmh'}) : '');
      const leaf = d2 ? d2 : d1;
      const items = T0.gr.cells.map(c => ({v: c.v[m], c})).sort((a, b) => b.v - a.v);
      squarify(items, T0.x + (pad ? 2 : 0), T0.y + pad, Math.max(0, T0.w - (pad ? 4 : 0)), Math.max(0, T0.h - pad - (pad ? 2 : 0))).forEach((it, j) => {
        const c = it.c, col = d2 ? ctx.color(d1, c.kv[d1], T0.gr.i) : ctx.color(d1, c.kv[d1], j);
        const inc = F.dims.some(dd => !mature(F, dd, c.kv[dd]));
        const lines = [F.dims.map(dd => ctx.lab(dd, c.kv[dd])).join(' › '), `${nameOf(F, m)}: ${fmtOf(F, m, c.v[m])}`, ...stateLine(F, m, c)];
        g += `<rect x="${r1(it.x + .5)}" y="${r1(it.y + .5)}" width="${r1(Math.max(0, it.w - 1))}" height="${r1(Math.max(0, it.h - 1))}" fill="${col}" fill-opacity="${d2 ? Math.max(.42, .92 - j * .07) : .88}" rx="${mini ? 0 : 2}"${markAttrs(ctx, {lines, k: c.k, m, cf: ctx.cf(c, leaf), delay: j * 25, cls: 'dv-cell'})}/>`;
        if (c.st[m] === 'partial' && !mini) g += badge(it.x + it.w - 8, it.y + 8);
        if (inc) g += `<rect x="${r1(it.x + .5)}" y="${r1(it.y + .5)}" width="${r1(Math.max(0, it.w - 1))}" height="${r1(Math.max(0, it.h - 1))}" fill="url(#h${ctx.uid})" pointer-events="none"/>`;
        if (!mini && it.w > 46 && it.h > 22) g += `<text x="${r1(it.x + 5)}" y="${r1(it.y + 14)}" class="dv-t dv-tml" pointer-events="none">${esc(clip(ctx.lab(leaf, c.kv[leaf]), Math.floor(it.w / 6.4)))}</text>` + (it.h > 34 ? `<text x="${r1(it.x + 5)}" y="${r1(it.y + 27)}" class="dv-t dv-tmv" pointer-events="none">${esc(fmtOf(F, m, c.v[m]))}</text>` : '');
      });
    });
    return {svg: g, none: none.length};
  }

  // ------------------------------------------------------------------ waterfall
  function waterfallPanel(F, R, box, ctx) {
    const m = R.y[0], d = F.dims[0], xs = DV.valuesOf(F, d), mini = ctx.mini;
    const steps = xs.map(v => F.cells.find(c => c.kv[d] === v)).filter(Boolean);
    let run = 0; const bars = steps.map(c => { const v = hasVal(c.st[m]) ? c.v[m] : 0; const a = run; run += v; return {c, a, b: run, v, none: !hasVal(c.st[m])}; });
    const lo = Math.min(0, ...bars.map(b => Math.min(b.a, b.b))), hi = Math.max(0, ...bars.map(b => Math.max(b.a, b.b)));
    const ticks = niceTicks(lo, hi, mini ? 2 : 5), n = bars.length + 1;
    const L = mini ? 2 : 64, X0 = box.x + L, X1 = box.x + box.w - 10, Y0 = box.y + 10, Y1 = box.y + box.h - (mini ? 2 : 30), bw = (X1 - X0) / n;
    const y = lin(ticks[0], ticks[ticks.length - 1], Y1, Y0);
    let g = '';
    if (!mini) ticks.forEach(t => { g += `<line x1="${X0}" x2="${X1}" y1="${r1(y(t))}" y2="${r1(y(t))}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(X0 - 6, y(t) + 3.5, fmtOf(F, m, t), {a: 'end', c: 'dv-t dv-ax'}); });
    bars.forEach((b, i) => {
      const x = X0 + bw * i + bw * .14, w = bw * .72, inc = !mature(F, d, b.c.kv[d]);
      if (b.none) { g += `<circle cx="${r1(x + w / 2)}" cy="${r1(y(b.a))}" r="3.6" class="dv-none" stroke="#76767f"${markAttrs(ctx, {lines: [ctx.lab(d, b.c.kv[d]), DV.STATES.none], k: b.c.k, m, delay: i * ctx.stagger})}/>`; return; }
      const col = b.v >= 0 ? '#2f8f5b' : '#b4372b';
      g += `<rect x="${r1(x)}" y="${r1(y(Math.max(b.a, b.b)))}" width="${r1(w)}" height="${r1(Math.max(.8, Math.abs(y(b.a) - y(b.b))))}" fill="${col}"${inc ? ' fill-opacity=".5"' : ''}${markAttrs(ctx, {lines: [ctx.lab(d, b.c.kv[d]), `${b.v >= 0 ? '+' : '−'}${fmtOf(F, m, Math.abs(b.v))}`, `running ${fmtOf(F, m, b.b)}`, ...stateLine(F, m, b.c)], k: b.c.k, m, cf: ctx.cf(b.c, d), delay: i * ctx.stagger, cls: 'dv-bar'})}/>`;
      if (inc || b.c.st[m] === 'partial') g += `<rect x="${r1(x)}" y="${r1(y(Math.max(b.a, b.b)))}" width="${r1(w)}" height="${r1(Math.abs(y(b.a) - y(b.b)))}" fill="url(#h${ctx.uid})" pointer-events="none"/>`;
      if (i < bars.length - 1) g += `<line x1="${r1(x + w)}" x2="${r1(x + bw)}" y1="${r1(y(b.b))}" y2="${r1(y(b.b))}" class="dv-conn"/>`;
      if (!mini && (n <= 14 || i % Math.ceil(n / 12) === 0)) g += T(x + w / 2, Y1 + 14, clip(ctx.lab(d, b.c.kv[d]), Math.floor(bw / 6)), {a: 'middle', c: 'dv-t dv-ax'});
    });
    const xT = X0 + bw * bars.length + bw * .14;
    const heldSteps = bars.filter(b => b.c.st[m] === 'partial'), noneSteps = bars.filter(b => b.none);
    const totLines = ['Total', fmtOf(F, m, run)].concat(heldSteps.length ? [`⏸ partial: ${heldSteps.length} step(s) have held chains not counted`] : []).concat(noneSteps.length ? [`${noneSteps.length} step(s) with no eligible result`] : []);
    g += `<rect x="${r1(xT)}" y="${r1(y(Math.max(0, run)))}" width="${r1(bw * .72)}" height="${r1(Math.abs(y(0) - y(run)))}" fill="#4b3fd1"${markAttrs(ctx, {lines: totLines, k: '__tot', m, delay: bars.length * ctx.stagger, cls: 'dv-bar'})}/>`;
    if (!mini) g += T(xT + bw * .36, Y1 + 14, 'Total', {a: 'middle', c: 'dv-t dv-ax', w: 600});
    return {svg: g};
  }

  // ------------------------------------------------------------------ crosstab (pivot table / matrix), an HTML grid
  // Stepped rows: a group row carries its subtotal and its children follow, indented, so a sort can move whole groups.
  function seqP(p) { if (DV._ramps && DV._ramps.seq_violet) return DV._ramps.seq_violet(p); const a = [244, 242, 253], b = [43, 31, 143], t = Math.pow(Math.max(0, Math.min(1, p)), .65); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; }
  DV.seq = seqP;
  const BADGE_IN = '<svg class="dv-xb" viewBox="-6 -6 12 12" width="11" height="11" aria-hidden="true"><circle r="5.2" fill="#8a5a00"/><rect x="-2.3" y="-2.6" width="1.6" height="5.2" fill="#fff"/><rect x=".7" y="-2.6" width="1.6" height="5.2" fill="#fff"/></svg>';
  function crosstabHTML(F, R, ctx) {
    const X = DV.crosstab(F, R), ms = X.ms, restricted = restrictedIn(F).length > 0;
    const leafR = X.rows.length ? X.rowE.filter(r => r.kind === 'leaf') : [X.grand], leafC = X.cols.length ? X.colE.filter(c => c.kind === 'leaf') : X.colE;
    if (ctx.mini) { // thumbnail: a header and a shaded block of the first measure
      const rs = leafR.slice(0, 5), cs = leafC.slice(0, 5), m = ms[0], vs = []; rs.forEach(r => cs.forEach(c => { const g = X.get(r, c, m); if (hasVal(g.st)) vs.push(Math.abs(g.v)); }));
      const mx = Math.max(1e-9, ...vs), cw = 52 / Math.max(1, cs.length), rh = 28 / Math.max(1, rs.length);
      let g = `<rect x="6" y="4" width="52" height="5" rx="1" fill="currentColor" opacity=".55"/>`;
      rs.forEach((r, i) => cs.forEach((c, j) => { const x = X.get(r, c, m); g += `<rect x="${r1(6 + j * cw + .4)}" y="${r1(10 + i * rh + .4)}" width="${r1(cw - .8)}" height="${r1(rh - .8)}" fill="${hasVal(x.st) ? seqP(Math.abs(x.v) / mx) : '#fff'}"${hasVal(x.st) ? '' : ' stroke="#cfcac0" stroke-width=".6"'}/>`; }));
      return {html: `<svg viewBox="0 0 64 40" class="dv-svg dv-mini" aria-hidden="true">${g}</svg>`, X};
    }
    const lab = (d, v) => ctx.lab(d, v);
    const colPath = c => c.kind === 'grand' ? (X.cols.length ? 'all ' + X.cols.map(d => nameOf(F, d).toLowerCase()).join(' and ') : '') : X.cols.filter(d => d in c.assign).map(d => lab(d, c.assign[d])).join(' · ') + (c.kind === 'sub' ? ' (subtotal)' : '');
    const rowPath = r => r.kind === 'grand' ? (X.rows.length ? 'Total' : 'All') : X.rows.filter(d => d in r.assign).map(d => lab(d, r.assign[d])).join(' › ') + (r.kind === 'sub' ? ' (subtotal)' : '');
    const hr = {}; if (R.heat) ms.forEach(m => { const vs = []; leafR.forEach(r => leafC.forEach(c => { const g = X.get(r, c, m); if (hasVal(g.st)) vs.push(g.v); })); hr[m] = vs.length ? [Math.min(...vs), Math.max(...vs)] : [0, 1]; });
    const reasons = new Map(), sort = R.xtSort || null;
    const cellTD = (r, c, m) => {
      const g = X.get(r, c, m), st = g.st, tot = r.kind !== 'leaf' || c.kind !== 'leaf', leaf = !tot || (!X.rows.length && c.kind === 'leaf') || (!X.cols.length && r.kind === 'leaf');
      const val = hasVal(st) ? fmtOf(F, m, g.v) : '';
      const lines = [[rowPath(r), colPath(c)].filter(Boolean).join(' · '), `${nameOf(F, m)}: ${hasVal(st) ? val : st === 'refused' ? 'no total' : DV.STATES[st] || st}`];
      if (g.cell) lines.push(...stateLine(F, m, g.cell));
      else {
        if (st === 'refused') { lines.push(g.why); reasons.set(g.why, (reasons.get(g.why) || 0) + 1); }
        if (g.absent) lines.push('no eligible result (not a zero): no fact has this combination');
        if (st === 'partial') lines.push(`⏸ partial: ${g.held ? g.held + ' held chain(s) not counted' : 'held chains not counted'}`);
        if (st === 'unknown') lines.push(g.why);
        if (hasVal(st) && g.parts) lines.push(`= ${partTxt(F, m, 0, g.parts[0])} ÷ ${partTxt(F, m, 1, g.parts[1])}: numerators and denominators summed first, then divided`);
        else if (hasVal(st) && tot) lines.push('sum of the cells that have a value');
      }
      if (g.inc) lines.push('includes an incomplete period');
      const cls = ['dv-xc', 'st-' + st, tot && !leaf ? 'dv-xtot' : '', g.inc ? 'dv-xinc' : '', m === ms[0] && X.cols.length ? 'dv-xfirst' : ''].filter(Boolean).join(' ');
      let bg = '', fg = '';
      if (R.heat && leaf && hasVal(st)) { const [lo, hi] = hr[m], p = hi > lo ? (g.v - lo) / (hi - lo) : .5; bg = seqP(.08 + .8 * p); if (Math.pow(.08 + .8 * p, .65) > .6) fg = '#fff'; }
      const body = hasVal(st) ? `${esc(val)}${st === 'partial' ? BADGE_IN : ''}` : st === 'none' ? '<span class="dv-xn">no result</span>' : st === 'suppressed' ? `<span class="dv-xs">suppressed</span>` : st === 'refused' ? '<span class="dv-xr">n/a</span>' : `<span class="dv-xn">${esc(st)}</span>`;
      const i = ctx.marks.push({lines, k: leaf && g.cell && !restricted ? g.cell.k : null, m}) - 1;
      return `<td role="gridcell" class="${cls}" data-dv="${i}" tabindex="-1" aria-label="${esc(lines.join('. '))}"${bg ? ` style="background-color:${bg};${fg ? `color:${fg}` : ''}"` : ''}>${body}</td>`;
    };
    const arrow = on => `<span class="dv-xa" aria-hidden="true">${on === 'ascending' ? '▲' : on === 'descending' ? '▼' : '↕'}</span>`;
    const ariaS = key => sort && sort.dir && ((key === 'label' && sort.label) || (sort.col + '|' + sort.m === key)) ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none';
    const hdrN = X.cols.length + 1;
    const cornerS = ariaS('label');
    let head = `<tr role="row"><th class="dv-xcorner" role="columnheader" scope="col" rowspan="${hdrN}" data-xs="label" aria-sort="${cornerS}" tabindex="-1" title="Sort rows by name">${esc(X.rows.map(d => nameOf(F, d)).join(' › ') || ' ')}${X.rows.length ? arrow(cornerS) : ''}</th>`;
    const span = n => n > 1 ? ` colspan="${n}"` : '';
    if (X.cols.length === 2) {
      const groups = []; X.colE.forEach(c => { if (c.kind === 'grand') return; const v = c.assign[X.cols[0]], gq = groups[groups.length - 1]; if (gq && gq.v === v) gq.n++; else groups.push({v, n: 1}); });
      head += groups.map(gq => `<th role="columnheader" scope="colgroup" class="dv-xg"${span(gq.n * ms.length)}>${esc(lab(X.cols[0], gq.v))}</th>`).join('') + `<th role="columnheader" scope="colgroup" class="dv-xg dv-xtot" rowspan="2"${span(ms.length)}>Total</th></tr><tr role="row">`;
      head += X.colE.filter(c => c.kind !== 'grand').map(c => `<th role="columnheader" scope="colgroup" class="${c.kind === 'sub' ? 'dv-xtot' : ''}"${span(ms.length)}>${esc(c.kind === 'sub' ? 'Total' : lab(X.cols[1], c.assign[X.cols[1]]))}</th>`).join('') + '</tr><tr role="row">';
    } else if (X.cols.length === 1) {
      head += X.colE.map(c => `<th role="columnheader" scope="colgroup" class="${c.kind === 'grand' ? 'dv-xtot' : 'dv-xg'}"${span(ms.length)}>${esc(c.kind === 'grand' ? 'Total' : lab(X.cols[0], c.assign[X.cols[0]]))}</th>`).join('') + '</tr><tr role="row">';
    }
    head += X.colE.map(c => ms.map(m => { const key = c.id + '|' + m, a = ariaS(key); return `<th role="columnheader" scope="col" class="dv-xm${c.kind !== 'leaf' && X.cols.length ? ' dv-xtot' : ''}${m === ms[0] && X.cols.length ? ' dv-xfirst' : ''}" data-xs="${key}" aria-sort="${a}" tabindex="-1" title="Sort rows by ${esc(nameOf(F, m))}${X.cols.length ? ', ' + esc(colPath(c)) : ''}">${esc(nameOf(F, m))}${arrow(a)}</th>`; }).join('')).join('') + '</tr>';
    const order = DV.xtOrder(X, sort), byId = new Map(X.rowE.map(r => [r.id, r]));
    let first = true;
    const body = order.map(id => { const r = byId.get(id);
      const th = `<th role="rowheader" scope="row" class="dv-xrh dv-xk-${r.kind}" style="padding-left:${10 + 16 * (r.kind === 'grand' ? 0 : r.depth)}px" tabindex="-1">${esc(r.kind === 'grand' ? (X.rows.length ? 'Total' : 'All') : lab(r.dim, r.value))}</th>`;
      let tds = X.colE.map(c => ms.map(m => cellTD(r, c, m)).join('')).join('');
      if (first) { tds = tds.replace('tabindex="-1"', 'tabindex="0"'); first = false; }
      return `<tr role="row" data-xr="${r.id}" class="dv-xk-${r.kind}">${th}${tds}</tr>`; }).join('');
    const n = X.rowE.length;
    const summary = `Crosstab of ${ms.map(m => nameOf(F, m)).join(', ')}${X.rows.length ? ' by ' + X.rows.map(d => nameOf(F, d)).join(' then ') : ''}${X.cols.length ? ', across ' + X.cols.map(d => nameOf(F, d)).join(' then ') : ''}. ${n} rows. Arrow keys move between cells; Enter on a column header sorts by it.`;
    const notes = [...reasons.entries()].map(([w, c]) => `${c} total${c > 1 ? 's' : ''} not shown: ${w}.`);
    if (F.suppression && F.suppression.primary) notes.unshift(`${restrictedIn(F).map(d => nameOf(F, d)).join(', ')} is restricted: ${F.suppression.primary} cell${F.suppression.primary > 1 ? 's' : ''} with fewer than ${F.suppression.k} ${F.suppression.unit} ${F.suppression.primary > 1 ? 'are' : 'is'} suppressed, and any total that contains one is withheld, so it can't be worked out by subtraction.`);
    const heatLeg = R.heat ? `<span class="dv-ramp"><i style="background:linear-gradient(90deg,${seqP(0)},${seqP(.5)},${seqP(1)})"></i>shading: lowest → highest cell within each measure (totals unshaded)</span>` : '';
    const html = `<div class="dv-xt" role="region" aria-label="${esc(summary)}"><table class="dv-xtt" role="grid" aria-label="${esc(summary)}" aria-rowcount="${n + hdrN}" aria-colcount="${1 + X.colE.length * ms.length}"><thead>${head}</thead><tbody>${body}</tbody></table></div>` +
      `<div class="dv-legend">${heatLeg}${cueLegend(F, R, {mark: 'crosstab'}, ctx)}<span class="dv-cue"><i class="dv-sw dv-sw-x"></i>bold: totals, by each measure's meaning (a ratio is re-divided, never summed)</span></div>${notes.length ? `<div class="dv-note">${notes.map(esc).join(' ')}</div>` : ''}`;
    return {html, X, summary};
  }

  // ------------------------------------------------------------------ filled map: ZIP3 tiles over state and county lines
  const hexPts = (x, y, r) => [0, 1, 2, 3, 4, 5].map(i => { const a = Math.PI / 180 * (60 * i - 30); return `${r1(x + r * Math.cos(a))},${r1(y + r * Math.sin(a))}`; }).join(' ');
  const wrap = (s, n) => { const out = []; let line = ''; String(s).split(' ').forEach(w => { if ((line + ' ' + w).trim().length > n && line) { out.push(line); line = w; } else line = (line + ' ' + w).trim(); }); if (line) out.push(line); return out; };
  function mapPanel(F, R, box, ctx) {
    const G = geoData(), d = geoIn(F)[0], m = R.y[0], mini = ctx.mini, restricted = !!fld(F, d).restricted;
    const tileOf = new Map(G.tiles.map(t => [t.z, t])), cellOf = new Map();
    F.cells.forEach(c => { if (tileOf.has(String(c.kv[d]))) cellOf.set(String(c.kv[d]), c); });
    const off = F.cells.filter(c => !tileOf.has(String(c.kv[d])));
    const pts = cellOf.size ? [...cellOf.keys()].map(z => tileOf.get(z)) : G.tiles;
    const side = mini ? 0 : Math.min(290, Math.max(200, box.w * .28)), mw = box.w - side - (mini ? 0 : 20), mh = box.h;
    let x0 = Math.min(...pts.map(t => t.x)) - 2 * G.R, y0 = Math.min(...pts.map(t => t.y)) - 2 * G.R;
    let ew = Math.max(...pts.map(t => t.x)) + 2 * G.R - x0, eh = Math.max(...pts.map(t => t.y)) + 2 * G.R - y0;
    const asp = mw / mh; if (ew / eh < asp) { const nw = eh * asp; x0 -= (nw - ew) / 2; ew = nw; } else { const nh = ew / asp; y0 -= (nh - eh) / 2; eh = nh; }
    const s = mw / ew, X = x => box.x + (x - x0) * s, Y = y => box.y + (y - y0) * s, rr = G.R * s * .94;
    let g = `<clipPath id="mc${ctx.uid}"><rect x="${box.x}" y="${box.y}" width="${r1(mw)}" height="${r1(mh)}"/></clipPath><g clip-path="url(#mc${ctx.uid})"><rect x="${box.x}" y="${box.y}" width="${r1(mw)}" height="${r1(mh)}" fill="#fbfaf8"/>`;
    g += `<g transform="translate(${r1(box.x - x0 * s)},${r1(box.y - y0 * s)}) scale(${s.toFixed(4)})" aria-hidden="true">${G.states.map(st => `<path d="${st.d}" fill="${cellOf.size && [...cellOf.keys()].some(z => tileOf.get(z).st === st.id) ? '#f1efe9' : '#f7f6f2'}" stroke="#bdb9af" stroke-width="${mini ? .6 : 1.1}" vector-effect="non-scaling-stroke"><title>${esc(st.name)}</title></path>`).join('')}${mini ? '' : `<path d="${G.counties}" fill="none" stroke="#dcd9d1" stroke-width=".7" stroke-dasharray="3 2" vector-effect="non-scaling-stroke"/>`}</g>`;
    const vals = [...cellOf.values()].filter(c => hasVal(c.st[m])).map(c => c.v[m]);
    const lo = vals.length ? (additive(F, m) ? Math.min(0, ...vals) : Math.min(...vals)) : 0, hi = vals.length ? Math.max(...vals) : 1, P = v => (v - lo) / ((hi - lo) || 1);
    const inView = t => X(t.x) > box.x - rr && X(t.x) < box.x + mw + rr && Y(t.y) > box.y - rr && Y(t.y) < box.y + mh + rr;
    G.tiles.filter(inView).forEach((t, i) => {
      const c = cellOf.get(t.z), st = c ? c.st[m] : 'none', cx = X(t.x), cy = Y(t.y), inc = c && incOf(F, c);
      let fill = '#fff', stroke = '#d6d4ce', extra = ' stroke-dasharray="2 2"', tc = '#8a8a94', sub = '';
      if (hasVal(st)) { const p = P(c.v[m]); fill = seqP(p); stroke = '#fff'; extra = ''; tc = Math.pow(p, .65) > .5 ? '#fff' : '#1c1c21'; }
      else if (st === 'suppressed') { fill = '#eceae4'; stroke = '#fff'; extra = ''; tc = '#45454d'; sub = c.sup === 'complementary' ? 'hidden' : '<' + c.supK; }
      if (hasVal(st)) { const f = fmtOf(F, m, c.v[m]); sub = f.length <= 6 ? f : (fld(F, m).axisFmt ? fld(F, m).axisFmt(c.v[m]) : DV.compact(c.v[m])); }
      const lines = [`${ctx.lab(d, t.z)} · ${t.st}`, `${nameOf(F, m)}: ${hasVal(st) ? fmtOf(F, m, c.v[m]) : c ? DV.STATES[st] : 'no eligible result (not a zero)'}`].concat(c ? stateLine(F, m, c) : ['no member in this area for this question']).concat(c && hasVal(st) && c.pop != null ? [`${c.pop} members behind it`] : []).concat(inc ? ['includes an incomplete period'] : []).concat(['tile placed near the area\'s centre; not its boundary']);
      g += `<polygon points="${hexPts(cx, cy, rr)}" fill="${fill}" stroke="${stroke}" stroke-width="1.2"${extra}${markAttrs(ctx, {lines, k: c && !restricted ? c.k : null, m, cls: 'dv-tile', delay: i * 9})}/>`;
      if (st === 'suppressed') g += `<polygon points="${hexPts(cx, cy, rr - .6)}" fill="url(#g${ctx.uid})" opacity=".55" pointer-events="none"/>`;
      if (inc && hasVal(st)) g += `<polygon points="${hexPts(cx, cy, rr - .6)}" fill="url(#h${ctx.uid})" pointer-events="none"/>`;
      if (st === 'partial' && !mini) g += badge(cx + rr * .62, cy - rr * .5);
      if (!mini && rr >= 11) { const two = rr >= 17 && sub; g += `<text x="${r1(cx)}" y="${r1(cy + (two ? -1.5 : 3.5))}" text-anchor="middle" class="dv-t dv-tz" style="fill:${tc};font-size:${rr >= 17 ? 10 : 9}px" pointer-events="none">${esc(t.z)}</text>`; if (two) g += `<text x="${r1(cx)}" y="${r1(cy + 10)}" text-anchor="middle" class="dv-t dv-tv" style="fill:${tc};font-size:${sub.length > 5 ? 8.5 : 9.5}px" pointer-events="none">${esc(sub)}</text>`; }
    });
    g += '</g>';
    if (mini) return {svg: g};
    // side panel: the total by the measure's meaning, and every area the tiles can't place
    const sx = box.x + mw + 20, sw = side; let y = box.y + 14;
    const tot = aggregate(F, F.cells, [d], m);
    g += T(sx, y, 'All areas', {c: 'dv-t dv-axname'}); y += 22;
    if (hasVal(tot.st)) { g += `<text x="${r1(sx)}" y="${r1(y)}" class="dv-t" style="font-size:20px;font-weight:700;fill:#1c1c21"${markAttrs(ctx, {lines: [`All areas · ${nameOf(F, m)}: ${fmtOf(F, m, tot.v)}`, tot.parts ? `= ${partTxt(F, m, 0, tot.parts[0])} ÷ ${partTxt(F, m, 1, tot.parts[1])}: numerators and denominators summed first, then divided` : 'sum of the areas with a value', ...(tot.st === 'partial' ? [`⏸ partial: ${tot.held} held chain(s) not counted`] : []), ...(F.suppression && F.suppression.primary ? ['includes the suppressed areas, which are protected by complementary suppression'] : [])], k: null, m, cls: 'dv-tot'})}>${esc(fmtOf(F, m, tot.v))}</text>`; if (tot.st === 'partial') g += badge(sx + 8 + 11 * fmtOf(F, m, tot.v).length, y - 7); y += 16; }
    else { g += T(sx, y, tot.st === 'refused' ? 'withheld' : DV.STATES[tot.st] || tot.st, {c: 'dv-t', fs: 14, w: 600, fill: '#6a6458'}); y += 15; wrap((tot.why || '').replace(/^withheld: /, ''), 40).forEach(l => { g += T(sx, y, l, {c: 'dv-t dv-note'}); y += 12; }); }
    g += T(sx, y, nameOf(F, m), {c: 'dv-t dv-ax'}); y += 24;
    if (off.length) {
      g += T(sx, y, `Not on the map (${off.length})`, {c: 'dv-t dv-axname'}); y += 15;
      off.slice(0, 9).forEach(c => { const z = String(c.kv[d]), st = c.st[m], lab = /^\d{3}$/.test(z) ? `${z} (outside New England)` : ctx.lab(d, z);
        const v = hasVal(st) ? fmtOf(F, m, c.v[m]) : st === 'suppressed' ? (c.sup === 'complementary' ? 'hidden' : `<${c.supK}`) : DV.STATES[st];
        g += `<g${markAttrs(ctx, {lines: [lab, `${nameOf(F, m)}: ${hasVal(st) ? v : DV.STATES[st]}`, ...stateLine(F, m, c)], k: restricted ? null : c.k, m, cls: 'dv-offl'})}><rect x="${r1(sx - 3)}" y="${r1(y - 10)}" width="${r1(sw - 4)}" height="14" fill="transparent"/>${T(sx, y, clip(lab, 28), {c: 'dv-t'})}${T(sx + sw - 10, y, v, {a: 'end', c: 'dv-t', fill: st === 'suppressed' ? '#6a6458' : '#1c1c21', w: 600})}</g>`; y += 15; });
      if (off.length > 9) { g += T(sx, y, `+${off.length - 9} more in the data table`, {c: 'dv-t dv-ax'}); y += 15; }
    }
    const sup = F.suppression;
    const note = [`Tiles are ${nameOf(F, d)} areas placed on a hex grid near each area's centre (the mean of its ZIP Code Tabulation Area centres, moved up to ${Math.ceil(Math.max(...G.tiles.map(t => t.moved)))} km to fit); they are not ${nameOf(F, d)} boundaries. State and county lines: US Census Bureau, via us-atlas.`,
      sup && (sup.primary || sup.complementary) ? `${nameOf(F, d)} is restricted: ${sup.primary} area${sup.primary === 1 ? '' : 's'} with fewer than ${sup.k} ${sup.unit} ${sup.primary === 1 ? 'is' : 'are'} suppressed${sup.complementary ? `, and ${sup.complementary} more ${sup.complementary === 1 ? 'is' : 'are'} hidden so the suppressed ones can't be worked out from the total (complementary suppression)` : ', and the total of all areas is withheld, so they can\'t be worked out by subtraction'}.` : restricted ? `${nameOf(F, d)} is restricted: areas with fewer than ${kOf(F, d)} members would be suppressed; none are here.` : ''].filter(Boolean).join(' ');
    const legend = `<span class="dv-ramp"><i style="background:linear-gradient(90deg,${seqP(0)},${seqP(.5)},${seqP(1)})"></i>${esc(vals.length ? `${fld(F, m).axisFmt ? fld(F, m).axisFmt(lo) : fmtOf(F, m, lo)} → ${fld(F, m).axisFmt ? fld(F, m).axisFmt(hi) : fmtOf(F, m, hi)}` : 'no values')} ${esc(nameOf(F, m))}</span><span class="dv-cue"><i class="dv-sw dv-sw-n"></i>no member in this area</span>`;
    return {svg: g, legend, note: esc(note)};
  }

  // ------------------------------------------------------------------ horizontal bar panel (spotlight + rank color native)
  function hbarPanel(F, R, cells, box, ctx, opt) {
    const xd = Array.isArray(R.x) ? R.x[R.x.length - 1] : R.x, m = opt.m, colorD = R.color, mini = ctx.mini;
    const rankAll = DV.rankMap(Object.assign({}, F, {cells}), xd, m, R.rankDir || 'desc');
    const colorRank = R.colorBy === 'rank' ? DV.rankMap(Object.assign({}, F, {cells}), colorD || xd, m, R.rankDir || 'desc') : null;
    const rankPal = R.rankPalette || CATS;
    let items = cells.filter(c => c.kv[xd] != null).slice();
    if (R.sort === 'desc') items.sort((a, b) => (hasVal(b.st[m]) ? b.v[m] : -1e18) - (hasVal(a.st[m]) ? a.v[m] : -1e18));
    else if (R.sort === 'asc') items.sort((a, b) => (hasVal(a.st[m]) ? a.v[m] : 1e18) - (hasVal(b.st[m]) ? b.v[m] : 1e18));
    const L = mini ? 2 : Math.min(165, Math.max(92, 16 + 6.4 * Math.max(...items.map(c => String(ctx.lab(xd, c.kv[xd])).length), 4)));
    const Rt = mini ? 2 : 76, Tp = mini ? 2 : 12, B = mini ? 2 : 26;
    const X0 = box.x + L, X1 = box.x + box.w - Rt, Y0 = box.y + Tp, Y1 = box.y + box.h - B;
    const vals = items.filter(c => hasVal(c.st[m])).map(c => c.v[m]);
    const ticks = niceTicks(Math.min(0, ...vals), Math.max(0, ...vals, 1e-9), mini ? 2 : 5);
    const x = lin(ticks[0], ticks[ticks.length - 1], X0, X1), xZero = x(0);
    const rh = (Y1 - Y0) / Math.max(1, items.length), bh = Math.max(4, Math.min(24, rh * .72));
    const series = colorD ? DV.valuesOf(Object.assign({}, F, {cells}), colorD) : [null];
    const spot = R.spotlight && R.spotlight.active != null ? R.spotlight : null;
    let g = '';
    if (!mini) ticks.forEach(t => { const xx = x(t); g += `<line x1="${r1(xx)}" x2="${r1(xx)}" y1="${Y0}" y2="${Y1}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(xx, Y1 + 15, axOf(F, m, t), {a: 'middle', c: 'dv-t dv-ax'}); });
    items.forEach((c, i) => {
      const cy = Y0 + rh * (i + .5), yTop = cy - bh / 2, s = colorD ? c.kv[colorD] : null, j = s != null ? series.indexOf(s) : i;
      const rkKey = s != null ? String(s) : String(c.kv[xd]);
      const col = colorRank && colorRank.has(rkKey) ? rankPal[(colorRank.get(rkKey) - 1) % rankPal.length] : (s != null ? ctx.color(colorD, s, j) : ctx.color(xd, c.kv[xd], i));
      const sd = spot ? (spot.dim || colorD || xd) : null;
      const hit = !spot || (Array.isArray(spot.active) ? spot.active.includes(c.kv[sd]) : String(c.kv[sd]) === String(spot.active));
      const op = hit ? 1 : (spot.dimOpacity != null ? spot.dimOpacity : 0.2);
      if (!mini) g += T(X0 - 8, cy + 3.8, clip(ctx.lab(xd, c.kv[xd]), 22), {a: 'end', c: 'dv-t ' + (hit ? 'dv-ax2' : 'dv-ax'), fill: hit ? null : '#8a8a94'});
      if (!hasVal(c.st[m])) return;
      const v = c.v[m], xv = x(v), bx = Math.min(xZero, xv), bw = Math.max(1.5, Math.abs(xv - xZero));
      const lines = [ctx.lab(xd, c.kv[xd]) + (s != null ? ' · ' + ctx.lab(colorD, s) : ''), `${nameOf(F, m)}: ${fmtOf(F, m, v)}`, `Rank #${rankAll.get(String(c.kv[xd])) || i + 1}`, ...stateLine(F, m, c)];
      g += `<rect x="${r1(bx)}" y="${r1(yTop)}" width="${r1(bw)}" height="${r1(bh)}" rx="${mini ? 0 : 3}" fill="${col}" fill-opacity="${op}"${markAttrs(ctx, {lines, k: c.k, m, series: s, kv: c.kv, cls: 'dv-bar' + (hit ? ' dv-spot-on' : ' dv-spot-dim'), delay: i * ctx.stagger})}/>`;
      if (!mini && ctx.labels !== false) g += T(Math.max(xZero, xv) + 6, cy + 3.8, fmtOf(F, m, v), {c: 'dv-t dv-lbl', fill: hit ? null : '#8a8a94'});
    });
    return {svg: g, series, colorD};
  }

  // ------------------------------------------------------------------ waffle chart: part-to-whole without a 100-row scaffold (H-SCAFFOLD fix)
  function hamiltonAllocate(shares, total) {
    const raw = shares.map(p => p * total), floors = raw.map(x => Math.floor(x));
    let rem = total - floors.reduce((a, b) => a + b, 0);
    const order = raw.map((x, i) => [x - floors[i], i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    for (let k = 0; k < rem && k < order.length; k++) floors[order[k][1]] += 1;
    return floors;
  }
  function wafflePanel(F, R, box, ctx) {
    const d = F.dims[0], m = R.y[0], mini = ctx.mini;
    const cfg = Object.assign({grid: 10, shape: 'square', mode: 'multiples', rounding: 'exact', fillDirection: 'bottom-up', showBans: true}, R.waffle || {});
    const G = Math.max(2, Math.min(20, +cfg.grid || 10)), N = G * G;
    const order = DV.valuesOf(F, d);
    const rows = order.map((val, idx) => {
      const c = F.cells.find(x => x.kv[d] === val) || {k: null, kv: {[d]: val}, v: {[m]: null}, st: {[m]: 'none'}, held: {}};
      return {val, idx, c, v: hasVal(c.st[m]) ? Math.max(0, c.v[m]) : 0, st: c.st[m]};
    });
    if (R.sort === 'desc') rows.sort((a, b) => b.v - a.v);
    else if (R.sort === 'asc') rows.sort((a, b) => a.v - b.v);
    const total = rows.reduce((a, r) => a + r.v, 0) || 1;
    const shares = rows.map(r => r.v / total);
    const indep = shares.map(p => Math.round(p * N));
    const ham = hamiltonAllocate(shares, N);
    const diag = {
      grid: G, totalCells: N, totalValue: total,
      sumIndependent: indep.reduce((a, b) => a + b, 0),
      sumHamilton: ham.reduce((a, b) => a + b, 0),
      parts: rows.map((r, i) => ({value: r.val, raw: r.v, share: shares[i], pctExact: shares[i] * 100, cellsExact: shares[i] * N, cellsIndependent: indep[i], cellsHamilton: ham[i]})),
    };
    const emptyFill = cfg.emptyColor || 'var(--dv-waffle-empty, #e6e4de)';
    let g = '';
    const tileShape = (x, y, sz, fill, op, extraAttrs) => cfg.shape === 'circle'
      ? `<circle cx="${r1(x + sz / 2)}" cy="${r1(y + sz / 2)}" r="${r1(sz * .44)}" fill="${fill}"${op != null ? ` fill-opacity="${op}"` : ''}${extraAttrs || ''}/>`
      : `<rect x="${r1(x)}" y="${r1(y)}" width="${r1(sz)}" height="${r1(sz)}" rx="${mini ? 0 : Math.max(1.5, sz * .16)}" fill="${fill}"${op != null ? ` fill-opacity="${op}"` : ''}${extraAttrs || ''}/>`;
    const cellXY = (ox, oy, sz, gap, idx) => {
      const col = idx % G, row = Math.floor(idx / G);
      const r = cfg.fillDirection === 'top-down' ? row : (G - 1 - row);
      return [ox + col * (sz + gap), oy + r * (sz + gap)];
    };

    if (cfg.mode === 'mosaic') {
      const counts = cfg.rounding === 'independent' ? indep : ham;
      const banH = mini || !cfg.showBans ? 6 : 64;
      const side = Math.min(box.w - 32, box.h - banH - 16), gap = mini ? 1 : Math.max(2, side * .018);
      const sz = (side - gap * (G - 1)) / G, ox = box.x + (box.w - side) / 2, oy = box.y + 8;
      let cursor = 0;
      rows.forEach((r, ri) => {
        const col = ctx.color(d, r.val, ri), cnt = counts[ri];
        const lines = [ctx.lab(d, r.val), `${nameOf(F, m)}: ${fmtOf(F, m, r.v)} (${(shares[ri] * 100).toFixed(2)}%)`, `Mosaic cells: ${cnt} of ${N} (${cfg.rounding === 'independent' ? 'independent rounding' : 'Hamilton largest-remainder'})`, ...stateLine(F, m, r.c)];
        g += `<g class="dv-waffle-grp"${markAttrs(ctx, {lines, k: r.c.k, m, series: r.val, kv: r.c.kv, cls: 'dv-waffle-part', delay: ri * 40})}>`;
        for (let k = 0; k < cnt && cursor < N; k++, cursor++) {
          const [cx, cy] = cellXY(ox, oy, sz, gap, cursor);
          g += tileShape(cx, cy, sz, col, r.st === 'immature' ? .55 : 1);
        }
        g += '</g>';
      });
      while (cursor < N) { const [cx, cy] = cellXY(ox, oy, sz, gap, cursor++); g += tileShape(cx, cy, sz, emptyFill, 1); }
      if (!mini && cfg.showBans) {
        const bw = box.w / Math.max(1, rows.length), by = oy + side + 26;
        rows.forEach((r, ri) => {
          const cx = box.x + bw * (ri + .5), col = ctx.color(d, r.val, ri);
          g += T(cx, by, `${(shares[ri] * 100).toFixed(1)}%`, {a: 'middle', c: 'dv-t dv-waffle-ban', fs: 22, w: 700, fill: col});
          g += T(cx, by + 18, `${ctx.lab(d, r.val)} (${ham[ri]}/${N})`, {a: 'middle', c: 'dv-t dv-ax2', fs: 12});
        });
      }
    } else {
      const k = Math.max(1, rows.length), padX = mini ? 4 : 24, slotW = (box.w - padX * 2) / k;
      const banH = mini || !cfg.showBans ? 4 : 74;
      const maxSide = Math.min(slotW - (mini ? 6 : 26), box.h - banH - 22);
      const gap = mini ? 1 : Math.max(2, maxSide * .022), sz = (maxSide - gap * (G - 1)) / G;
      const oy = box.y + (mini ? 2 : 12);
      rows.forEach((r, ri) => {
        const ox = box.x + padX + slotW * ri + (slotW - maxSide) / 2, col = ctx.color(d, r.val, ri);
        const exact = shares[ri] * N, fillCnt = cfg.rounding === 'hamilton' ? ham[ri] : cfg.rounding === 'independent' ? indep[ri] : exact;
        const full = Math.floor(fillCnt + 1e-9), frac = cfg.rounding === 'exact' ? Math.max(0, fillCnt - full) : 0;
        const lines = [ctx.lab(d, r.val), `${nameOf(F, m)}: ${fmtOf(F, m, r.v)} (${(shares[ri] * 100).toFixed(2)}%)`, `Grid fill: ${cfg.rounding === 'exact' ? `${exact.toFixed(2)} / ${N} cells (fractional edge)` : `${Math.round(fillCnt)} / ${N} cells (${cfg.rounding})`}`, ...stateLine(F, m, r.c)];
        g += `<g class="dv-waffle-panel"${markAttrs(ctx, {lines, k: r.c.k, m, series: r.val, kv: r.c.kv, cls: 'dv-waffle-part', delay: ri * 50})}>`;
        for (let idx = 0; idx < N; idx++) {
          const [cx, cy] = cellXY(ox, oy, sz, gap, idx);
          if (idx < full) g += tileShape(cx, cy, sz, col, r.st === 'immature' ? .55 : 1);
          else if (idx === full && frac > 0.015) {
            g += tileShape(cx, cy, sz, emptyFill, 1);
            const cid = `wf${ctx.uid}_${ri}_${idx}`;
            g += `<clipPath id="${cid}"><rect x="${r1(cx)}" y="${r1(cy)}" width="${r1(sz * frac)}" height="${r1(sz)}"/></clipPath>`;
            g += `<g clip-path="url(#${cid})">${tileShape(cx, cy, sz, col, 1)}</g>`;
          } else g += tileShape(cx, cy, sz, emptyFill, 1);
        }
        if (r.st === 'partial' && !mini) g += badge(ox + maxSide - 4, oy + 4);
        if (!mini && cfg.showBans) {
          const cx = ox + maxSide / 2, by = oy + maxSide + 32;
          const pctStr = cfg.rounding === 'exact' ? `${(shares[ri] * 100).toFixed(1)}%` : `${Math.round(fillCnt)}%`;
          g += T(cx, by, pctStr, {a: 'middle', c: 'dv-t dv-waffle-ban', fs: 26, w: 700, fill: col});
          g += T(cx, by + 19, ctx.lab(d, r.val), {a: 'middle', c: 'dv-t dv-ax2', fs: 13, w: 600});
          g += T(cx, by + 35, fmtOf(F, m, r.v), {a: 'middle', c: 'dv-t dv-ax', fs: 11});
        }
        g += '</g>';
      });
    }
    const note = !mini && diag.sumIndependent !== N
      ? `Rounding check: independent integer percentages sum to ${diag.sumIndependent}% (${indep.join(' + ')}); exact shares sum to 100.0% and Hamilton largest-remainder sums to ${diag.sumHamilton}% (${ham.join(' + ')}).`
      : '';
    return {svg: g, series: rows.map(r => r.val), colorD: d, diag, note};
  }

  // ------------------------------------------------------------------ Marimekko chart: variable-width stacked bars without RUNNING_SUM (H-RUNNINGSUM, H-TABLECALCONLY fix)
  function marimekkoPanel(F, R, box, ctx) {
    const xd = Array.isArray(R.x) ? R.x[0] : R.x, cd = R.color || F.dims.find(d => d !== xd), m = R.y[0], wm = R.widthMeasure || null, mini = ctx.mini;
    const cfg = Object.assign({gap: 2, parityLine: 0.5, pipelineLens: false, calloutMinPx: 44}, R.marimekko || {});
    const cols = DV.valuesOf(F, xd), segs = DV.valuesOf(F, cd);
    const L = mini ? 2 : 52, Rt = mini ? 2 : 28, Tp = mini ? 2 : 66, B = mini ? 2 : 86;
    const X0 = box.x + L, X1 = box.x + box.w - Rt, Y0 = box.y + Tp, Y1 = box.y + box.h - B;
    const Wp = Math.max(10, X1 - X0), Hp = Math.max(10, Y1 - Y0);

    const colData = cols.map(xv => {
      const cRows = F.cells.filter(c => c.kv[xd] === xv);
      let wVal = 0;
      if (wm) {
        const wCell = cRows.find(c => hasVal(c.st[wm]) && c.v[wm] != null);
        wVal = wCell ? Math.max(0, wCell.v[wm]) : 0;
      } else {
        wVal = cRows.reduce((a, c) => a + (hasVal(c.st[m]) ? Math.max(0, c.v[m]) : 0), 0);
      }
      const segRows = segs.map(sv => {
        const c = cRows.find(x => x.kv[cd] === sv);
        return {sv, c, v: c && hasVal(c.st[m]) ? Math.max(0, c.v[m]) : 0, st: c ? c.st[m] : 'none'};
      });
      const hSum = segRows.reduce((a, s) => a + s.v, 0) || 1;
      return {xv, wVal, hSum, segRows};
    });
    if (R.sort === 'desc') colData.sort((a, b) => b.wVal - a.wVal);
    else if (R.sort === 'asc') colData.sort((a, b) => a.wVal - b.wVal);
    const rawWSum = colData.reduce((a, c) => a + c.wVal, 0) || 1;
    const gap = mini ? 0.5 : Math.min(cfg.gap, Wp / Math.max(1, colData.length * 10));
    const usableW = Math.max(10, Wp - gap * Math.max(0, colData.length - 1));

    let g = '';
    if (!mini) {
      [0, .25, .5, .75, 1].forEach(t => {
        const yy = Y1 - Hp * t;
        g += `<line x1="${r1(X0)}" x2="${r1(X1)}" y1="${r1(yy)}" y2="${r1(yy)}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + T(X0 - 8, yy + 3.5, Math.round(t * 100) + '%', {a: 'end', c: 'dv-t dv-ax'});
      });
    }
    let curX = X0;
    const diagCols = [], lensPts = [], narrowTop = [], narrowBot = [];
    colData.forEach((cdObj, ci) => {
      const normShare = cdObj.wVal / rawWSum;
      const cw = Math.max(2, usableW * normShare);
      const xStart = curX, xMid = xStart + cw / 2;
      curX += cw + gap;
      let yCur = Y1;
      const segInfo = [];
      cdObj.segRows.forEach((sr, si) => {
        const hShare = sr.v / cdObj.hSum;
        const sh = Hp * hShare;
        const yTop = yCur - sh;
        const col = ctx.color(cd, sr.sv, si);
        const joint = normShare * hShare;
        const rawPct = wm && fld(F, wm).partOfWhole ? cdObj.wVal : normShare;
        const lines = [
          `${ctx.lab(xd, cdObj.xv)} · ${ctx.lab(cd, sr.sv)}`,
          `Within ${ctx.lab(xd, cdObj.xv)}: ${(hShare * 100).toFixed(1)}%${sr.c && !fld(F, m).partOfWhole ? ` (${fmtOf(F, m, sr.v)})` : ''}`,
          `Column width (${nameOf(F, xd)} share): ${(rawPct * 100).toFixed(1)}%${Math.abs(rawWSum - 1) > 0.002 && wm ? ` (normalized ${(normShare * 100).toFixed(1)}%)` : ''}`,
          `Joint share of total area: ${(joint * 100).toFixed(2)}%`,
          ...(sr.c ? stateLine(F, m, sr.c) : []),
        ];
        g += `<rect x="${r1(xStart)}" y="${r1(yTop)}" width="${r1(cw)}" height="${r1(Math.max(0.5, sh))}" fill="${col}" fill-opacity="${sr.st === 'immature' ? .55 : .92}" stroke="#fff" stroke-width="${mini ? 0.4 : 1}"${markAttrs(ctx, {lines, k: sr.c ? sr.c.k : null, m, series: sr.sv, kv: {[xd]: cdObj.xv, [cd]: sr.sv}, cls: 'dv-mekko-cell', delay: ci * 28 + si * 18})}/>`;
        if (!mini && cw >= cfg.calloutMinPx && sh >= 22) {
          g += T(xMid, yTop + sh / 2 + 4, `${Math.round(hShare * 100)}%`, {a: 'middle', c: 'dv-t dv-tml', fs: cw > 70 ? 12 : 10.5});
        }
        if (si === 0) lensPts.push([xMid, yTop, hShare, cdObj.xv]);
        segInfo.push({seg: sr.sv, hShare, joint, raw: sr.v});
        yCur = yTop;
      });
      const wLabel = wm && fld(F, wm).partOfWhole ? `${Math.round(cdObj.wVal * 100)}%` : `${(normShare * 100).toFixed(1)}%`;
      if (!mini) {
        if (cw >= cfg.calloutMinPx) {
          g += T(xMid, Y0 - 10, wLabel, {a: 'middle', c: 'dv-t dv-ax2', fs: 11});
          g += T(xMid, Y1 + 18, clip(ctx.lab(xd, cdObj.xv), Math.max(6, Math.floor(cw / 6.8))), {a: 'middle', c: 'dv-t dv-ax2', fs: 11});
        } else {
          narrowTop.push({xMid, label: wLabel, xv: cdObj.xv, h0: cdObj.segRows[0] ? Math.round((cdObj.segRows[0].v / cdObj.hSum) * 100) + '%' : ''});
          narrowBot.push({xMid, label: `${ctx.lab(xd, cdObj.xv)} (${wLabel})`});
        }
      }
      diagCols.push({x: cdObj.xv, widthRaw: cdObj.wVal, widthNorm: normShare, segments: segInfo});
    });
    if (!mini && narrowTop.length) {
      narrowTop.forEach((nt, idx) => {
        const ty = Y0 - 10 - idx * 14;
        g += `<line x1="${r1(nt.xMid)}" y1="${r1(Y0 - 2)}" x2="${r1(nt.xMid)}" y2="${r1(ty + 2)}" class="dv-conn"/>`;
        g += T(nt.xMid, ty, `${nt.label} (${nt.h0})`, {a: 'end', c: 'dv-t dv-ax2', fs: 10});
      });
    }
    if (!mini && narrowBot.length) {
      narrowBot.forEach((nb, idx) => {
        const ty = Y1 + 36 + idx * 16;
        g += `<line x1="${r1(nb.xMid)}" y1="${r1(Y1 + 2)}" x2="${r1(nb.xMid)}" y2="${r1(ty - 9)}" class="dv-conn"/>`;
        g += T(nb.xMid, ty, nb.label, {a: 'end', c: 'dv-t dv-ax2', fs: 10.5});
      });
    }
    if (cfg.parityLine != null && isFinite(cfg.parityLine)) {
      const py = Y1 - Hp * cfg.parityLine;
      g += `<line x1="${r1(X0)}" x2="${r1(X1)}" y1="${r1(py)}" y2="${r1(py)}" class="dv-refline" stroke-dasharray="5 4"/>`;
      if (!mini) g += T(X1 - 4, py - 5, `${Math.round(cfg.parityLine * 100)}% parity`, {a: 'end', c: 'dv-t dv-ref', fs: 10});
    }
    if (!mini && cfg.pipelineLens && lensPts.length > 1) {
      const pathD = 'M' + lensPts.map(p => `${r1(p[0])},${r1(p[1])}`).join('L');
      g += `<path d="${pathD}" fill="none" stroke="var(--dv-lens-stroke, #111827)" stroke-width="2.2" stroke-dasharray="4 3" opacity=".88" pointer-events="none"/>`;
      lensPts.forEach(p => {
        g += `<circle cx="${r1(p[0])}" cy="${r1(p[1])}" r="3.8" fill="#fff" stroke="var(--dv-lens-stroke, #111827)" stroke-width="2" pointer-events="none"/>`;
      });
    }
    const rawPctSum = wm && fld(F, wm).partOfWhole ? Math.round(rawWSum * 1000) / 10 : 100;
    const note = !mini && wm && fld(F, wm).partOfWhole && Math.abs(rawPctSum - 100) > 0.05
      ? `Source integrity note: published column totals sum to ${rawPctSum}% due to source rounding; column widths are proportionally normalized to 100% of plot width while tooltips preserve exact published figures.`
      : '';
    return {svg: g, series: segs, colorD: cd, columns: diagCols, rawWidthSum: rawWSum, note};
  }

  // ------------------------------------------------------------------ layered geo map: first-class mark layers + native geodesic spatial ops (H-MARKLAYERS, H-SPATIALCALC, H-PARAMACTION fix)
  function geoLayersPanel(F, R, box, ctx) {
    const gCfg = R.geo || {}, mini = ctx.mini;
    const unit = gCfg.unit || 'mi', radius = gCfg.radius != null ? +gCfg.radius : 500;
    const oLat = +gCfg.origin.lat, oLon = +gCfg.origin.lon, oCode = gCfg.origin.code || 'Origin', oLabel = gCfg.origin.label || oCode;
    const latF = gCfg.destLat || 'dest_lat', lonF = gCfg.destLon || 'dest_lon';
    const dCodeF = gCfg.destCode || F.dims[0] || 'dest';
    const pad = mini ? 4 : 18;
    const b = gCfg.bounds || {minLon: -125.5, maxLon: -66.5, minLat: 24.0, maxLat: 49.8};
    const lat0 = (b.minLat + b.maxLat) / 2, cos0 = Math.cos(lat0 * RAD);
    const spanX = (b.maxLon - b.minLon) * cos0, spanY = b.maxLat - b.minLat;
    const innerW = box.w - pad * 2, innerH = box.h - pad * 2;
    const sc = Math.min(innerW / spanX, innerH / spanY);
    const ox = box.x + pad + (innerW - spanX * sc) / 2, oy = box.y + pad + (innerH - spanY * sc) / 2;
    const proj = (lon, lat) => [ox + (lon - b.minLon) * cos0 * sc, oy + (b.maxLat - lat) * sc];
    const unproj = (px, py) => [b.minLon + (px - ox) / (cos0 * sc), b.maxLat - (py - oy) / sc];

    const defaultLayers = [
      {id: 'basemap', label: 'US States', kind: 'basemap', visible: true, zOrder: 1},
      {id: 'buffer', label: 'Buffer Area', kind: 'buffer', visible: true, zOrder: 2, color: '#3b82f6', opacity: 0.14},
      {id: 'route', label: 'Flight Routes', kind: 'route', visible: true, zOrder: 3, color: '#2563eb', opacity: 0.55, geodesic: true},
      {id: 'destination', label: 'Destinations', kind: 'destination', visible: true, zOrder: 4, shape: 'square', color: '#1d4ed8', size: 7},
      {id: 'origin', label: 'Origin Airport', kind: 'origin', visible: true, zOrder: 5, shape: 'circle', color: '#111111', size: 8},
    ];
    const layers = (Array.isArray(R.layers) && R.layers.length ? R.layers : defaultLayers).slice().sort((a, b) => (a.zOrder || 0) - (b.zOrder || 0));

    const inBuf = [], outBuf = [];
    F.cells.forEach(c => {
      const la = +(c.v[latF] ?? c.kv[latF]), lo = +(c.v[lonF] ?? c.kv[lonF]);
      if (!isFinite(la) || !isFinite(lo)) return;
      const dist = DV.spatial.haversine(oLat, oLon, la, lo, unit);
      const rec = {c, lat: la, lon: lo, dist, code: c.kv[dCodeF] || c.k};
      if (dist <= radius + 1e-9) inBuf.push(rec); else outBuf.push(rec);
    });
    inBuf.sort((a, b) => a.dist - b.dist);

    const [opx, opy] = proj(oLon, oLat);
    let g = `<clipPath id="glc${ctx.uid}"><rect x="${r1(box.x)}" y="${r1(box.y)}" width="${r1(box.w)}" height="${r1(box.h)}"/></clipPath><g clip-path="url(#glc${ctx.uid})">`;
    const usGeo = geoUSData();
    const ringPts = DV.spatial.bufferRing(oLat, oLon, radius, unit, 72);
    const eastRim = DV.spatial.destinationPoint(oLat, oLon, 90, radius, unit);
    const [rimX, rimY] = proj(eastRim[0], eastRim[1]);

    layers.forEach(ly => {
      if (ly.visible === false) return;
      if (ly.kind === 'basemap' && usGeo) {
        g += `<g class="dv-gl-basemap" data-layer="${esc(ly.id)}" aria-hidden="true">`;
        usGeo.states.forEach(st => {
          const pd = st.rings.map(rg => 'M' + rg.map(([lo, la]) => { const [px, py] = proj(lo, la); return `${r1(px)},${r1(py)}`; }).join('L') + 'Z').join('');
          g += `<path d="${pd}" fill="${ly.fill || 'var(--dv-map-land, #f4f1ea)'}" stroke="${ly.stroke || 'var(--dv-map-border, #cbc5b8)'}" stroke-width="${mini ? 0.5 : 0.95}"/>`;
        });
        g += '</g>';
      } else if (ly.kind === 'buffer') {
        const pd = 'M' + ringPts.map(([lo, la]) => { const [px, py] = proj(lo, la); return `${r1(px)},${r1(py)}`; }).join('L') + 'Z';
        g += `<g class="dv-gl-buffer" data-layer="${esc(ly.id)}"><path d="${pd}" fill="${ly.color || '#3b82f6'}" fill-opacity="${ly.opacity != null ? ly.opacity : 0.14}" stroke="${ly.stroke || ly.color || '#2563eb'}" stroke-width="1.8" stroke-dasharray="6 4"/>`;
        if (!mini && gCfg.rimHandle !== false) {
          g += `<circle cx="${r1(rimX)}" cy="${r1(rimY)}" r="6.5" fill="#fff" stroke="${ly.stroke || ly.color || '#2563eb'}" stroke-width="2.2" class="dv-rim-handle" data-dv-rim="1" role="slider" aria-label="Drag to adjust buffer radius (${Math.round(radius)} ${unit})" tabindex="-1"/>`;
        }
        g += '</g>';
      } else if (ly.kind === 'route') {
        const geodesic = ly.geodesic !== false;
        g += `<g class="dv-gl-routes" data-layer="${esc(ly.id)}">`;
        inBuf.forEach((rec, i) => {
          const pts = geodesic ? DV.spatial.greatCircle(oLat, oLon, rec.lat, rec.lon, 20) : [[oLon, oLat], [rec.lon, rec.lat]];
          const pd = 'M' + pts.map(([lo, la]) => { const [px, py] = proj(lo, la); return `${r1(px)},${r1(py)}`; }).join('L');
          const airlines = rec.c.v.airlines != null ? rec.c.v.airlines : null;
          const sw = airlines ? Math.min(3.4, 0.9 + Math.sqrt(airlines) * 0.7) : (ly.strokeWidth || 1.35);
          const lines = [`${oCode} → ${rec.code}${rec.c.kv.dest_city ? ' (' + rec.c.kv.dest_city + ')' : ''}`, `Geodesic distance: ${Math.round(rec.dist).toLocaleString()} ${unit}`, ...(airlines != null ? [`Airlines on route: ${airlines}`] : [])];
          g += `<path d="${pd}" fill="none" stroke="${ly.color || '#2563eb'}" stroke-opacity="${ly.opacity != null ? ly.opacity : 0.55}" stroke-width="${r1(sw)}" stroke-linecap="round"${markAttrs(ctx, {lines, k: rec.c.k, m: 'distance', kv: rec.c.kv, role: 'route', cls: 'dv-gl-arc', delay: Math.min(300, i * 6)})}/>`;
        });
        g += '</g>';
      } else if (ly.kind === 'destination') {
        const sz = mini ? 3 : (ly.size || 7.2);
        g += `<g class="dv-gl-dests" data-layer="${esc(ly.id)}">`;
        inBuf.forEach((rec, i) => {
          const [px, py] = proj(rec.lon, rec.lat);
          const airlines = rec.c.v.airlines != null ? rec.c.v.airlines : null;
          const lines = [`Destination: ${rec.code}${rec.c.kv.dest_name ? ' — ' + rec.c.kv.dest_name : ''}`, ...(rec.c.kv.dest_city ? [`City: ${rec.c.kv.dest_city}`] : []), `Distance from ${oCode}: ${Math.round(rec.dist).toLocaleString()} ${unit}`, ...(airlines != null ? [`Airlines: ${airlines}`] : []), 'Click to set as new origin'];
          const attrs = markAttrs(ctx, {lines, k: rec.c.k, m: 'distance', kv: rec.c.kv, selectValue: rec.code, bind: 'origin', cls: 'dv-gl-dest', delay: Math.min(300, i * 6)});
          if (ly.shape === 'circle') g += `<circle cx="${r1(px)}" cy="${r1(py)}" r="${r1(sz / 2)}" fill="${ly.color || '#1d4ed8'}" stroke="#fff" stroke-width="1"${attrs}/>`;
          else g += `<rect x="${r1(px - sz / 2)}" y="${r1(py - sz / 2)}" width="${r1(sz)}" height="${r1(sz)}" rx="1.2" fill="${ly.color || '#1d4ed8'}" stroke="#fff" stroke-width="1"${attrs}/>`;
        });
        g += '</g>';
      } else if (ly.kind === 'origin') {
        const rr = mini ? 4 : (ly.size || 8);
        const lines = [`Origin: ${oCode} — ${oLabel}`, `Buffer radius: ${Math.round(radius).toLocaleString()} ${unit}`, `Destinations within buffer: ${inBuf.length} of ${inBuf.length + outBuf.length} routes`];
        g += `<g class="dv-gl-origin" data-layer="${esc(ly.id)}"><circle cx="${r1(opx)}" cy="${r1(opy)}" r="${r1(rr + 4)}" fill="${ly.color || '#111111'}" fill-opacity=".18" pointer-events="none"/><circle cx="${r1(opx)}" cy="${r1(opy)}" r="${r1(rr)}" fill="${ly.color || '#111111'}" stroke="#fff" stroke-width="2"${markAttrs(ctx, {lines, k: oCode, m: 'origin', selectValue: oCode, bind: 'origin', cls: 'dv-gl-orig'})}/>`;
        if (!mini) g += T(opx, opy - rr - 6, oCode, {a: 'middle', c: 'dv-t dv-lbl', fs: 11, w: 700});
        g += '</g>';
      }
    });
    g += '</g>';
    const legend = layers.filter(l => l.visible !== false && l.kind !== 'basemap').map(l => `<span><i class="dv-sw" style="background:${esc(l.color || '#111')};${l.shape === 'circle' || l.kind === 'origin' ? 'border-radius:50%' : ''}"></i>${esc(l.label || l.kind)}</span>`).join('');
    return {svg: g, legend, inBuffer: inBuf, outBuffer: outBuf, geoProj: {proj, unproj, opx, opy, rimX, rimY, origin: {lat: oLat, lon: oLon, code: oCode}, radius, unit}};
  }

  // ------------------------------------------------------------------ reference lines, computed by meaning
  DV.REFS = {avg: 'Average', median: 'Median', iqr: 'Middle half (band)', target: 'Target', prior: 'Prior cutoff'};
  function refsFor(F, R, cells, m, ctx) {
    const xd = Array.isArray(R.x) ? R.x[R.x.length - 1] : R.x;
    // averages leave out incomplete periods and cells with no value, and say so; on stacked bars they average the stacks
    const ok = cells.filter(c => hasVal(c.st[m]) && (!xd || mature(F, xd, c.kv[xd])) && !c.inc);
    let vs;
    if (isStacked(F, R, m)) { const xs = Array.isArray(R.x) ? R.x : [R.x], t = {}; ok.forEach(c => { const k = JSON.stringify(xs.map(d => c.kv[d])); t[k] = (t[k] || 0) + c.v[m]; }); vs = Object.values(t).sort((a, b) => a - b); }
    else vs = ok.map(c => c.v[m]).sort((a, b) => a - b);
    const out = [];
    (R.ref || []).forEach(r => {
      const sfx = xd && cells.some(c => !mature(F, xd, c.kv[xd])) ? ' (complete periods)' : '';
      if (r.type === 'avg' && vs.length) out.push({type: 'avg', value: vs.reduce((a, b) => a + b, 0) / vs.length, label: 'Average' + sfx});
      if (r.type === 'median' && vs.length) out.push({type: 'median', value: quant(vs, .5), label: 'Median' + sfx});
      if (r.type === 'iqr' && vs.length > 3) out.push({type: 'iqr', lo: quant(vs, .25), hi: quant(vs, .75), label: 'Middle half' + sfx});
      if (r.type === 'target' && r.value != null && isFinite(r.value)) out.push({type: 'target', value: +r.value, label: r.label || 'Target'});
    });
    return out;
  }

  // ------------------------------------------------------------------ the one entry point
  // ctx: {color(dim, value, i), lab(dim, value), cf(cell, dim) -> [dim, value] | null, mini, anim, ghost, ghostName, smallCell}
  DV.render = function (F0, S, ctx0 = {}) {
    const ctx = Object.assign({color: (d, v, i) => CATS[i % CATS.length], lab: (d, v) => String(v), cf: () => null, stagger: 0}, ctx0, {uid: 'dv' + (++UID), marks: [], endLabels: []});
    if (ctx.anim && !ctx.stagger) ctx.stagger = ctx.replay ? 140 : 18;
    let F = F0;
    ctx.computed = !!(S.calc && S.calc.op || F.calcApplied);
    ctx.editCells = F.cells;
    ctx.editKeys = null;
    const mark = M[S.mark];
    if (!mark) return {refused: `Unknown view "${S.mark}". The engine refuses unknown shapes rather than drawing a table by accident (K3).`, marks: []};
    // the target setting: in a native mode, only what that tool draws itself (result states are always shown)
    const tg = ctx.target;
    if (tg && tg !== 'advanced') {
      const no = [!DV.allowed('view', S.view || S.mark, tg) && DV.notNative('view', S.view || S.mark, tg, mark.label),
        S.calc && S.calc.op && !DV.allowed('calc', S.calc.op, tg) && DV.notNative('calc', S.calc.op, tg, DV.CALCS[S.calc.op]),
        ...(S.ref || []).map(r => !DV.allowed('feature', 'ref_' + r.type, tg) && DV.notNative('feature', 'ref_' + r.type, tg, {iqr: 'A middle-half band'}[r.type] || 'That reference line'))].find(Boolean);
      if (no) return {refused: no + '.', marks: []};
      if (ctx.ghost && !DV.allowed('feature', 'ghost', tg)) ctx.ghost = null;
      if (ctx.replay && !DV.allowed('feature', 'replay', tg)) { ctx.replay = false; ctx.anim = false; }
    }
    // a restricted dimension is read only by the crosstab and the map, and never through a calculation
    const rdims = restrictedIn(F);
    if (rdims.length && S.mark !== 'crosstab' && S.mark !== 'map') return {refused: `${mark.label}: ${nameOf(F, rdims[0])} is restricted. Only the crosstab and the map read it, and only with small cells suppressed.`, marks: []};
    if (rdims.length && S.calc && S.calc.op) return {refused: `${DV.CALCS[S.calc.op]} refused: ${nameOf(F, rdims[0])} is restricted, and the calculation would be worked from cells that are suppressed.`, marks: []};
    // calculations and top N come before the check, so their refusals are said in the same place
    if (S.calc && S.calc.op) { const c = DV.calc(F, S); if (c.refused) return {refused: c.refused, marks: []}; F = c; }
    if (S.topN) F = DV.topN(F, S);
    const R = DV.resolve(F, S); R.mark = S.mark;
    if (S.domain) { const bad = ['x', 'y'].find(a => S.domain[a] != null && !(Array.isArray(S.domain[a]) && S.domain[a].length === 2 && S.domain[a].every(v => typeof v === 'number' && isFinite(v)) && S.domain[a][0] < S.domain[a][1]));
      if (bad) return {refused: `${mark.label}: the fixed ${bad} axis needs two numbers, the lower first (it is ${JSON.stringify(S.domain[bad])}).`, marks: []}; }
    const why = mark.check(F, R); if (why) return {refused: `${mark.label}: ${why}.`.replace(/\.\.$/, '.'), marks: []};
    // one rule for every view that reads a restricted dimension (Table, Crosstab, Map): small cells are suppressed and
    // any total that contains one is withheld, so the hidden block can't be worked out by subtraction (practitioner
    // review 2026-12-04: the map printed "All areas 2,646" beside 2,153 visible, giving the suppressed 493 away)
    if (rdims.length) F = DV.suppress(F, {complementary: false});
    if (ctx.ghost && S.calc && S.calc.op) { const gc = DV.calc(ctx.ghost, S); ctx.ghost = gc.refused ? null : gc; }
    if (ctx.ghost && F.topKeep) { const {d, keep} = F.topKeep; ctx.ghost = Object.assign({}, ctx.ghost, {cells: ctx.ghost.cells.filter(c => keep.has(String(c.kv[d])) || keep.has(c.kv[d]))}); }
    const W = ctx.width || 800, mini = ctx.mini;
    let H = ctx.height || (mini ? 60 : 320), body = '', legend = '', extra = '';
    let series = [null], colorD = null;
    const facetD = R.facet, multiM = (S.mark === 'bar' || S.mark === 'line' || S.mark === 'area') && R.y.length > 1;
    if (S.mark === 'crosstab') {
      const x = crosstabHTML(F, R, ctx);
      return finish({html: x.html, svg: null, more: {grid: !mini, xt: x.X, xtSort: R.xtSort || null, table: '', summary: x.summary || summarize(F, R, S, ctx)}});
    }
    if (S.mark === 'kpi') {
      const html = kpiCards(F, R, ctx);
      return finish({html: `<div class="dv-kpis">${html}</div>`, svg: null});
    }
    if (S.mark === 'line' || S.mark === 'area' || S.mark === 'bar' || S.mark === 'combo') {
      // small multiples: one panel per facet value and, when several measures, per measure (each on its own axis)
      const fv = facetD ? DV.valuesOf(F, facetD) : [null], mv = multiM ? R.y : [R.y[0]];
      const panels = []; fv.forEach(f => mv.forEach(m => panels.push({f, m})));
      const cols = panels.length === 1 ? 1 : mini ? Math.min(panels.length, 3) : Math.min(panels.length, W >= 760 ? (panels.length <= 4 ? 2 : 3) : 1);
      const rows = Math.ceil(panels.length / cols), ph = panels.length === 1 ? H : Math.max(mini ? 24 : 170, (mini ? 60 : 210));
      H = panels.length === 1 ? H : rows * (ph + (mini ? 2 : 26));
      const pw = W / cols;
      const shared = S.scale !== 'independent';
      panels.forEach((p, i) => {
        const cx = (i % cols) * pw, cy = Math.floor(i / cols) * (ph + (panels.length > 1 && !mini ? 26 : 0)) + (panels.length > 1 && !mini ? 22 : 0);
        const cells = facetD ? F.cells.filter(c => c.kv[facetD] === p.f) : F.cells;
        const refs = refsFor(F, R, cells, p.m, ctx);
        if (facetD && shared && !multiM) { // shared scale across facets: feed every facet's extremes as invisible refs
          const all = F.cells.filter(c => hasVal(c.st[p.m])); if (all.length && !(S.mark !== 'line' && R.color && additive(F, p.m))) { refs.push({value: Math.max(...all.map(c => c.v[p.m])), hidden: true}); refs.push({value: Math.min(...all.map(c => c.v[p.m])), hidden: true}); }
        }
        const res = (S.mark === 'bar' && S.orientation === 'horizontal')
          ? hbarPanel(F, R, cells, {x: cx, y: cy, w: pw - (cols > 1 ? 10 : 0), h: ph - (panels.length > 1 && !mini ? 4 : 0)}, ctx, {m: p.m})
          : cartPanel(F, R, cells, {x: cx, y: cy, w: pw - (cols > 1 ? 10 : 0), h: ph - (panels.length > 1 && !mini ? 4 : 0)}, ctx, {m: p.m, refs: refs.filter(r => !r.hidden).concat(refs.filter(r => r.hidden).map(r => Object.assign({}, r, {type: 'hidden', label: ''}))), color: multiM && !R.color ? ctx.color(null, p.m, i) : null, noEnd: panels.length > 1 && cols > 1, axisTitle: !!S.axisTitle && !mini});
        body += res.svg.replace(/<line[^>]*class="dv-refline hidden"[^>]*><title>[^<]*<\/title><\/line>/g, '').replace(/<text[^>]*class="dv-t dv-ref"[^>]*>: [^<]*<\/text>/g, '');
        if (panels.length > 1 && !mini) body += T(cx + 4, cy - 7, [p.f != null ? ctx.lab(facetD, p.f) : null, multiM ? nameOf(F, p.m) : null].filter(Boolean).join(' · '), {c: 'dv-t dv-facet'});
        series = res.series; colorD = res.colorD;
      });
      if (S.mark === 'combo') legend = `<span><i class="dv-sw" style="background:${ctx.color(null, R.y[0], 0)}"></i>${esc(nameOf(F, R.y[0]))} (bars, left)</span><span><i class="dv-sw dv-sw-l" style="background:#D55E00"></i>${esc(nameOf(F, R.y[1]))} (line, ${(fld(F, R.y[0]).unit || 1) === (fld(F, R.y[1]).unit || 2) ? 'same axis: same unit' : 'right axis'})</span>`;
    } else if (S.mark === 'point') {
      const res = pointPanel(F, R, F.cells, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; series = res.series; colorD = res.colorD;
    } else if (S.mark === 'heat') {
      H = mini ? H : Math.min(560, Math.max(160, 40 + 26 * DV.valuesOf(F, isTime(F, F.dims[0]) ? F.dims[1] : F.dims[0]).length));
      const res = heatPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; if (!mini) H = Math.max(80, res.h + 6);
      if (!mini) legend = `<span class="dv-ramp"><i style="background:linear-gradient(90deg,${heatRed(0)},${heatRed(.5)},${heatRed(1)})"></i>low → high ${esc(nameOf(F, R.y[0]))} (square-root ramp)</span>${ctx.smallCell ? `<span><i class="dv-sw dv-sw-g"></i>under ${ctx.smallCell} rows: hidden (small-cell guard)</span>` : ''}<span><i class="dv-sw dv-sw-n"></i>no eligible result</span>`;
    } else if (S.mark === 'box' || S.mark === 'hist') {
      if (S.mark === 'box' && !mini) H = Math.min(520, Math.max(150, 50 + 40 * (F.dims[0] ? DV.valuesOf(F, F.dims[0]).length : 1)));
      const res = distPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx, S.mark); body = res.svg; series = S.mark === 'hist' ? res.series : [null]; colorD = S.mark === 'hist' ? res.colorD : null;
      extra = mini ? '' : `${res.n} rows. Ratios have no rows to distribute; these are the fact rows behind ${esc(nameOf(F, R.y[0]))}.`;
    } else if (S.mark === 'treemap') {
      const res = treemapPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; if (res.none && !mini) extra = `${res.none} cell(s) with no eligible result are not drawn (an area can't show them); the data table lists them.`;
    } else if (S.mark === 'waterfall') {
      body = waterfallPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx).svg;
    } else if (S.mark === 'span') {
      if (!mini && !ctx.height) H = Math.min(560, Math.max(110, 36 + 26 * DV.valuesOf(F, R.x).length));
      const res = spanPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; series = res.series; colorD = res.colorD;
    } else if (S.mark === 'map') {
      if (!mini) H = ctx.height || 420;
      const res = mapPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; if (!mini) { legend = res.legend; extra = res.note; }
    } else if (S.mark === 'waffle') {
      if (!mini) H = ctx.height || 360;
      const res = wafflePanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; series = res.series; colorD = res.colorD; ctx.waffleDiag = res.diag; if (res.note && !mini) extra = res.note;
    } else if (S.mark === 'marimekko') {
      if (!mini) H = ctx.height || 440;
      const res = marimekkoPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; series = res.series; colorD = res.colorD; ctx.mekkoCols = res.columns; ctx.mekkoRawSum = res.rawWidthSum; if (res.note && !mini) extra = res.note;
    } else if (S.mark === 'geo_layers') {
      if (!mini) H = ctx.height || 480;
      const res = geoLayersPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx); body = res.svg; ctx.geoProj = res.geoProj; ctx.geoCounts = {inBuffer: res.inBuffer.length, outBuffer: res.outBuffer.length}; if (!mini) legend = res.legend;
    } else if (mark.rows && DV.rowPanel) {
      // a mark defined by rows (viz/geometry): its geometry, layout, state cues and interactions are all rows
      if (!mini && !ctx.height && mark.rows.height) H = mark.rows.height;
      const res = DV.rowPanel(F, R, {x: 0, y: 0, w: W, h: H}, ctx, mark); ctx.rowItems = res.items; body = res.svg; series = res.series; colorD = res.colorD; if (res.note && !mini) extra = res.note;
    }
    // end labels, nudged apart
    if (ctx.endLabels.length) { const ls = ctx.endLabels.sort((a, b) => a.y - b.y); for (let i = 1; i < ls.length; i++) if (ls[i].y - ls[i - 1].y < 13) ls[i].y = ls[i - 1].y + 13; }
    const hasEnd = ctx.endLabels.length && !mini;
    const Wv = W + (hasEnd ? 96 : 0);
    if (hasEnd) body += ctx.endLabels.map(l => T(l.x, l.y + 3.5, clip(l.s, 16), {c: 'dv-t dv-end', fill: l.col, d: l.d})).join('');
    if (!legend && colorD && series[0] != null && !mini) {
      const legRank = S.colorBy === 'rank' && R.y[0] ? DV.rankMap(F, colorD, R.y[0], S.rankDir || 'desc') : null;
      const legPal = S.rankPalette || CATS;
      const legItems = legRank ? series.slice().sort((a, b) => (legRank.get(String(a)) || 99) - (legRank.get(String(b)) || 99)) : series;
      legend = legItems.slice(0, 16).map((s, j) => {
        const st = fld(F, colorD).seriesStyle ? fld(F, colorD).seriesStyle(s) : {};
        const swCol = legRank && legRank.has(String(s)) ? legPal[(legRank.get(String(s)) - 1) % legPal.length] : ctx.color(colorD, s, j);
        const txt = legRank && legRank.has(String(s)) ? `#${legRank.get(String(s))} ${ctx.lab(colorD, s)}` : ctx.lab(colorD, s);
        return `<button class="dv-leg" data-dv-series="${esc(s)}" aria-pressed="false" title="Highlight ${esc(ctx.lab(colorD, s))}"><i class="dv-sw${st.dash ? ' dv-sw-d' : ''}" style="background:${swCol};${st.dash ? `--c:${swCol}` : ''}"></i>${esc(txt)}</button>`;
      }).join('') + (series.length > 16 ? `<span>+${series.length - 16} more</span>` : '');
    }
    const summary = summarize(F, R, S, ctx);
    const svg = `<svg viewBox="0 0 ${Wv} ${r1(H)}" class="dv-svg${mini ? ' dv-mini' : ''}" role="graphics-document" aria-roledescription="chart" aria-label="${esc(summary)}"${mini ? ' aria-hidden="true"' : ' tabindex="0"'} data-dv-root="${ctx.uid}" font-family="Inter, system-ui, -apple-system, 'Segoe UI', sans-serif">${defs(ctx.uid)}<g class="dv-body">${body}</g></svg>`;
    return finish({svg, html: null});

    function finish(o) {
      const states = cueLegend(F, R, S, ctx);
      const note = [F.topNote, extra, F.calcApplied ? calcNote(F, R) : ''].filter(Boolean).join(' ');
      return Object.assign({
        html: o.html ? o.html : `${o.svg}${mini ? '' : `<div class="dv-legend">${legend}${states}</div>`}${note && !mini ? `<div class="dv-note">${note}</div>` : ''}`,
        marks: ctx.marks, uid: ctx.uid, frame: F, resolved: R, rowItems: ctx.rowItems, noTooltips: !!S.noTooltips,
        waffleDiag: ctx.waffleDiag || null, mekkoCols: ctx.mekkoCols || null, mekkoRawSum: ctx.mekkoRawSum || null,
        geoProj: ctx.geoProj || null, geoCounts: ctx.geoCounts || null,
        summary: summarize(F, R, S, ctx), table: mini ? '' : DV.table(F, R, ctx),
      }, o.more || {});
    }
  };
  // the engine's own helpers, for marks defined by rows (viz/geometry/rowmarks.js); not a public API
  DV._h = {fld, nameOf, fmtOf, axOf, isTime, mature, additive, multiIn, negIn, stateLine, markAttrs, T, clip, badge, defs, lin, niceTicks, r1, heatRed, heatBlue, seqP,
    codeRamps: {
      heat_red: p => { const a = [255, 245, 240], b = [165, 15, 21], t = Math.pow(p, .55); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; },
      heat_blue: p => { const a = [244, 248, 255], b = [8, 69, 148], t = Math.pow(p, .55); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; },
      seq_violet: p => { const a = [244, 242, 253], b = [43, 31, 143], t = Math.pow(Math.max(0, Math.min(1, p)), .65); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; },
    }};
  const CATS = ['#4b3fd1', '#56B4E9', '#E69F00', '#009E73', '#CC79A7', '#0072B2', '#D55E00', '#8f8f9c'];
  DV.CATS = CATS;
  function calcNote(F, R) { return R.y.map(m => fld(F, m).derived ? `${nameOf(F, m)} is computed in your browser from the governed cells (K5 moves it into the kernel).` : '').filter(Boolean)[0] || ''; }
  function cueLegend(F, R, S, ctx) {
    // only the cues this chart actually uses
    const ms = R.y, sts = new Set(); F.cells.forEach(c => ms.forEach(m => sts.add(c.st[m])));
    const xd = Array.isArray(R.x) ? R.x[R.x.length - 1] : R.x;
    const inc = F.dims.some(d => F.cells.some(c => !mature(F, d, c.kv[d]))) || F.cells.some(c => c.inc);
    const out = [];
    if (inc) out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-h"></i>incomplete period</span>`);
    if (sts.has('partial')) out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-p"></i>partial: held chains not counted</span>`);
    if (sts.has('none')) out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-n"></i>no eligible result (not zero)</span>`);
    if (sts.has('suppressed')) out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-g"></i>suppressed: fewer than ${(F.suppression || {}).k || DV.SUPPRESS_K} ${(F.suppression || {}).unit || 'members'}${(F.suppression || {}).complementary ? ', or hidden to protect one' : ''}</span>`);
    if (sts.has('immature')) out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-d2"></i>compares against an incomplete period</span>`);
    if (ctx.ghost && S.mark !== 'kpi') out.push(`<span class="dv-cue"><i class="dv-sw dv-sw-gh"></i>${esc(ctx.ghostName || 'comparison cutoff')}</span>`);
    return out.join('');
  }
  function summarize(F, R, S, ctx) {
    const m = R.y || [];
    const n = F.cells.length, st = {}; F.cells.forEach(c => m.forEach(mm => { st[c.st[mm]] = (st[c.st[mm]] || 0) + 1; }));
    const parts = [`${(M[S.mark] || {}).label || S.mark} of ${m.map(x => nameOf(F, x)).join(' and ')}`];
    const xs = Array.isArray(R.x) ? R.x : [R.x];
    if (xs.filter(Boolean).length) parts.push(`by ${xs.filter(Boolean).map(d => nameOf(F, d)).join(' then ')}`);
    if (R.color) parts.push(`coloured by ${nameOf(F, R.color)}`);
    if (R.facet) parts.push(`one panel per ${nameOf(F, R.facet)}`);
    let s = parts.join(', ') + `. ${n} cells.`;
    if (st.partial) s += ` ${st.partial} partial because chains are held.`;
    if (st.none) s += ` ${st.none} with no eligible result.`;
    if (st.suppressed) s += ` ${st.suppressed} suppressed as small cells.`;
    return s;
  }

  // ------------------------------------------------------------------ the data table behind every chart (accessibility floor, and "show as table")
  DV.table = function (F, R, ctx) {
    const ms = R.y || F.meas, ds = F.dims;
    const head = `<tr>${ds.map(d => `<th scope="col">${esc(nameOf(F, d))}</th>`).join('')}${ms.map(m => `<th scope="col" class="n">${esc(nameOf(F, m))}</th><th scope="col">State</th>`).join('')}</tr>`;
    const rows = F.cells.slice(0, 500).map(c => `<tr>${ds.map(d => `<td>${esc(ctx.lab(d, c.kv[d]))}</td>`).join('')}${ms.map(m => `<td class="n">${hasVal(c.st[m]) ? esc(fmtOf(F, m, c.v[m])) : ''}</td><td>${esc(c.st[m] === 'ok' ? '' : DV.STATES[c.st[m]])}${c.held[m] ? ` (${c.held[m]} held)` : ''}${ds.some(d => !mature(F, d, c.kv[d])) || c.inc ? `${c.st[m] === 'ok' ? '' : '; '}incomplete period` : ''}</td>`).join('')}</tr>`).join('');
    return `<table class="dv-table"><caption>${esc(summarize(F, R, {mark: R.mark}, ctx))}</caption><thead>${head}</thead><tbody>${rows}</tbody></table>${F.cells.length > 500 ? `<div class="dv-note">First 500 of ${F.cells.length} cells; the CSV has all of them.</div>` : ''}`;
  };

  // ------------------------------------------------------------------ exports
  const csvQ = s => { if (typeof s !== 'number') { s = String(s ?? ''); if (/^[=+\-@\t\r]/.test(s) && !/^-?\d+(\.\d+)?$/.test(s)) s = "'" + s; } else s = String(s); return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  // Values leave in display units, never storage units: a field may declare exp = {div, mul, dp, unit} (money stored
  // in cents carries div:100, dp:2, unit:'USD'), and a ratio declares partsOf = [{name, exp}, {name, exp}] for its
  // numerator and denominator. Dimension members leave as their display names (field.label), with a code column
  // beside them when a name differs from its code.
  const expV = (e, v) => { if (v == null || v === '' || Number.isNaN(+v)) return ''; e = e || {}; const x = +v * (e.mul || 1) / (e.div || 1); return e.dp == null ? +x.toFixed(6) : x.toFixed(e.dp); };
  const expH = (name, e) => name + (e && e.unit ? ', ' + e.unit : '');
  DV.expValue = (F, m, v) => expV(fld(F, m).exp, v);
  // 'Period complete': no when the cell's own period is still filling; a frame may say more with F.periodOf(c, own),
  // e.g. 'partial' for a figure over several months when any month in its scope is immature (Studio: all-period PMPM).
  const periodOf = (F, c) => { const own = F.dims.every(d => mature(F, d, c.kv[d])) && !c.inc ? 'yes' : 'no'; return (F.periodOf && F.periodOf(c, own)) || own; };
  DV.periodOf = periodOf;
  DV.csv = function (F, R, meta = {}) {
    const ms = (R && R.y) || F.meas;
    const labOf = (d, v) => { const f = fld(F, d); return meta.lab ? meta.lab(d, v) : f.label ? f.label(v) : v; };
    const coded = F.dims.filter(d => F.cells.some(c => String(labOf(d, c.kv[d])) !== String(c.kv[d])));
    const hasParts = m => !fld(F, m).derived && F.cells.some(c => c.parts[m] && c.parts[m][0] !== undefined);
    const pOf = (m, i) => (fld(F, m).partsOf || [])[i] || {};
    const head = [...F.dims.flatMap(d => coded.includes(d) ? [nameOf(F, d), nameOf(F, d) + ' code'] : [nameOf(F, d)]),
      ...ms.flatMap(m => [expH(nameOf(F, m), fld(F, m).exp), nameOf(F, m) + ' state', nameOf(F, m) + ' held chains',
        ...(hasParts(m) ? [0, 1].map(i => `${nameOf(F, m)} ${i ? 'denominator' : 'numerator'}${pOf(m, i).name ? ': ' + expH(pOf(m, i).name, pOf(m, i).exp) : ''}`) : [])]), 'Period complete'];
    const lines = [head.map(csvQ).join(',')];
    F.cells.forEach(c => lines.push([...F.dims.flatMap(d => coded.includes(d) ? [labOf(d, c.kv[d]), c.kv[d]] : [c.kv[d]]),
      ...ms.flatMap(m => [hasVal(c.st[m]) ? expV(fld(F, m).exp, c.v[m]) : '', c.st[m], c.held[m] || 0,
        ...(hasParts(m) ? [0, 1].map(i => c.parts[m] ? expV(pOf(m, i).exp, c.parts[m][i]) : '') : [])]),
      periodOf(F, c)].map(csvQ).join(',')));
    const foot = meta.receipt ? ['', '# ' + meta.receipt.replace(/\n/g, ' ')] : [];
    return lines.concat(foot).join('\n') + '\n';
  };
  DV.CSS_EXPORT = `.dv-t{font:11px Inter,system-ui,sans-serif;fill:#45454d}.dv-ax{fill:#76767f}.dv-ax2{fill:#45454d;font-weight:600}.dv-note{fill:#8a5a00;font-size:10px}.dv-grid{stroke:#ecebe6}.dv-zero{stroke:#9a9aa3}.dv-none{fill:#fff;stroke-width:1.6}.dv-ghost{fill:none;stroke:#1c1c21;stroke-opacity:.5;stroke-dasharray:3 2}.dv-ghostline{fill:none;stroke-width:1.6;stroke-dasharray:2 3;opacity:.55}.dv-refline{stroke:#1c1c21;stroke-dasharray:6 3;stroke-width:1.2}.dv-refline.target{stroke:#b4372b}.dv-band{fill:#4b3fd1;fill-opacity:.07}.dv-ref{fill:#1c1c21;font-weight:600}.dv-hit{fill:transparent}.dv-bracket{fill:none;stroke:#b8b6ae}.dv-conn{stroke:#9a9aa3;stroke-dasharray:2 2}.dv-facet{font-weight:700;fill:#1c1c21;font-size:12px}.dv-axname{fill:#45454d;font-weight:600}.dv-end{font-weight:600}.dv-held{fill:#8a5a00;font-size:10px}.dv-lbl{font-size:10.5px;fill:#1c1c21;font-weight:600}.dv-badge circle{stroke:#fff;stroke-width:1.2}.dv-cellv{font-size:10.5px}.dv-tml{fill:#fff;font-weight:600}.dv-tmv{fill:#fff;opacity:.9}.dv-tmh{font-weight:700;fill:#45454d}.dv-pt-h{opacity:0}`;
  // SVG file: the chart plus its receipt as a footer, standalone (styles inlined)
  DV.svgFile = function (svg, footer) {
    const vb = /viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(svg); const w = vb ? +vb[1] : 800, h = vb ? +vb[2] : 320, fh = footer ? 16 + 13 * footer.length : 0;
    let s = svg.replace(/<svg ([^>]*)viewBox="0 0 [\d.]+ [\d.]+"/, (m, a) => `<svg xmlns="http://www.w3.org/2000/svg" ${a.replace(/\s*xmlns="[^"]*"\s*/g, ' ').trimStart()}viewBox="0 0 ${w} ${h + fh}" width="${w * 1.5}" height="${(h + fh) * 1.5}"`)
      .replace(/ tabindex="0"/, '').replace(/ class="dv-in[^"]*"/g, '').replace(/ style="--d:\d+ms"/g, '');
    s = s.replace(/(<svg[^>]*>)/, `$1<style>${DV.CSS_EXPORT}</style><rect width="100%" height="100%" fill="#fff"/>`);
    if (footer) s = s.replace(/<\/svg>$/, `<g transform="translate(0,${h + 10})"><line x1="0" x2="${w}" y1="0" y2="0" stroke="#e4e2dc"/>${footer.map((l, i) => `<text x="2" y="${14 + 13 * i}" class="dv-t" font-size="10" fill="#76767f">${esc(l)}</text>`).join('')}</g></svg>`);
    return s;
  };

  // Graph files for Gephi (GEXF 1.3) and Cytoscape desktop / yEd (GraphML). States and holds travel as attributes.
  DV.gexf = function (g, meta = {}) {
    const nAttrs = ['kind', 'weight', 'state', 'held'], eAttrs = ['state', 'held'];
    const x = s => esc(s);
    return `<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://gexf.net/1.3" xmlns:viz="http://gexf.net/1.3/viz" version="1.3">
  <meta lastmodifieddate="${x(meta.date || '')}"><creator>DERPYBase Studio</creator><description>${x(meta.description || '')}</description></meta>
  <graph defaultedgetype="${g.directed === false ? 'undirected' : 'directed'}" mode="static">
    <attributes class="node">${nAttrs.map((a, i) => `<attribute id="n${i}" title="${a}" type="${a === 'weight' ? 'double' : a === 'held' ? 'integer' : 'string'}"/>`).join('')}</attributes>
    <attributes class="edge">${eAttrs.map((a, i) => `<attribute id="e${i}" title="${a}" type="${a === 'held' ? 'integer' : 'string'}"/>`).join('')}</attributes>
    <nodes>
${g.nodes.map(n => `      <node id="${x(n.id)}" label="${x(n.label ?? n.id)}"><attvalues><attvalue for="n0" value="${x(n.kind || '')}"/><attvalue for="n1" value="${+n.weight || 0}"/><attvalue for="n2" value="${x(n.state || 'ok')}"/><attvalue for="n3" value="${+n.held || 0}"/></attvalues>${n.color ? `<viz:color ${hexRGB(n.color)}/>` : ''}<viz:size value="${r1(n.size || 6)}"/></node>`).join('\n')}
    </nodes>
    <edges>
${g.edges.map((e, i) => `      <edge id="e${i}" source="${x(e.source)}" target="${x(e.target)}" weight="${e.weight == null ? 0 : +e.weight}"><attvalues><attvalue for="e0" value="${x(e.state || 'ok')}"/><attvalue for="e1" value="${+e.held || 0}"/></attvalues></edge>`).join('\n')}
    </edges>
  </graph>
</gexf>
`;
  };
  function hexRGB(h) { const m = /^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})/i.exec(h || ''); return m ? `r="${parseInt(m[1], 16)}" g="${parseInt(m[2], 16)}" b="${parseInt(m[3], 16)}"` : 'r="120" g="120" b="120"'; }
  DV.graphml = function (g) {
    const x = s => esc(s);
    return `<?xml version="1.0" encoding="UTF-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://graphml.graphdrawing.org/xmlns http://graphml.graphdrawing.org/xmlns/1.0/graphml.xsd">
  <key id="label" for="node" attr.name="label" attr.type="string"/>
  <key id="kind" for="node" attr.name="kind" attr.type="string"/>
  <key id="nweight" for="node" attr.name="weight" attr.type="double"/>
  <key id="nstate" for="node" attr.name="state" attr.type="string"/>
  <key id="nheld" for="node" attr.name="held" attr.type="int"/>
  <key id="weight" for="edge" attr.name="weight" attr.type="double"/>
  <key id="estate" for="edge" attr.name="state" attr.type="string"/>
  <key id="eheld" for="edge" attr.name="held" attr.type="int"/>
  <graph id="G" edgedefault="${g.directed === false ? 'undirected' : 'directed'}">
${g.nodes.map(n => `    <node id="${x(n.id)}"><data key="label">${x(n.label ?? n.id)}</data><data key="kind">${x(n.kind || '')}</data><data key="nweight">${+n.weight || 0}</data><data key="nstate">${x(n.state || 'ok')}</data><data key="nheld">${+n.held || 0}</data></node>`).join('\n')}
${g.edges.map((e, i) => `    <edge id="e${i}" source="${x(e.source)}" target="${x(e.target)}"><data key="weight">${e.weight == null ? 0 : +e.weight}</data><data key="estate">${x(e.state || 'ok')}</data><data key="eheld">${+e.held || 0}</data></edge>`).join('\n')}
  </graph>
</graphml>
`;
  };

  // ------------------------------------------------------------------ interaction: tooltips, crosshair, keyboard, highlight, drill
  DV.wire = function (el, res, h = {}) {
    if (typeof document === 'undefined' || !el) return;
    const marks = res.marks, svg = el.querySelector('svg.dv-svg') || el;
    let tip = document.getElementById('dv-tip');
    if (!tip) { tip = document.createElement('div'); tip.id = 'dv-tip'; tip.setAttribute('role', 'tooltip'); document.body.appendChild(tip); }
    let live = el.querySelector('.dv-live'); if (!live) { live = document.createElement('div'); live.className = 'dv-live'; live.setAttribute('aria-live', 'polite'); el.appendChild(live); }
    const show = (lines, x, y) => { if (res.noTooltips || h.noTooltips) return; tip.replaceChildren(...lines.map((l, i) => { const e = document.createElement(i === 0 ? 'b' : 'div'); e.textContent = l; return e; })); tip.classList.add('on');
      const r = tip.getBoundingClientRect(); tip.style.left = Math.min(window.innerWidth - r.width - 8, x + 14) + 'px'; tip.style.top = Math.max(8, Math.min(window.innerHeight - r.height - 8, y - r.height - 10)) + 'px'; };
    const hide = () => tip.classList.remove('on');
    const markEls = [...el.querySelectorAll('[data-dv]')];
    const cross = el.querySelector('.dv-hit') ? (() => { const ln = document.createElementNS('http://www.w3.org/2000/svg', 'line'); ln.setAttribute('class', 'dv-cross'); svg.querySelector('.dv-body').appendChild(ln); return ln; })() : null;
    el.addEventListener('mousemove', e => {
      const t = e.target.closest('[data-dv]'), band = e.target.closest('.dv-hit');
      if (band && cross) { // crosshair: every series at this x
        const b = +band.dataset.band, here = markEls.filter(x => +x.dataset.band === b && marks[+x.dataset.dv]);
        const bx = band.getBBox ? band.getBBox() : null; if (bx) { cross.setAttribute('x1', bx.x + bx.width / 2); cross.setAttribute('x2', bx.x + bx.width / 2); cross.setAttribute('y1', bx.y); cross.setAttribute('y2', bx.y + bx.height); cross.style.opacity = 1; }
        markEls.forEach(x => x.classList.toggle('dv-hot', here.includes(x)));
        if (here.length) { const ms = here.map(x => marks[+x.dataset.dv]); show([ms[0].lines[0].split(' · ')[0], ...ms.map(mk => (mk.series != null && mk.series !== '' ? (h.lab ? h.lab(mk.series) : mk.series) + ': ' : '') + mk.lines[1].split(': ').slice(1).join(': ') + (mk.lines.length > 2 ? ' · ' + mk.lines.slice(2).join(' · ') : ''))], e.clientX, e.clientY); }
        return;
      }
      if (cross) cross.style.opacity = 0;
      if (t) { const mk = marks[+t.dataset.dv]; if (mk) show(mk.lines, e.clientX, e.clientY); } else hide();
    });
    el.addEventListener('mouseleave', () => { hide(); if (cross) cross.style.opacity = 0; markEls.forEach(x => x.classList.remove('dv-hot')); });
    el.addEventListener('click', e => {
      const lg = e.target.closest('[data-dv-series]');
      if (lg) { // highlight, not filter: the others fade, nothing is removed
        const on = lg.getAttribute('aria-pressed') !== 'true';
        el.querySelectorAll('[data-dv-series]').forEach(b => b.setAttribute('aria-pressed', b === lg && on ? 'true' : 'false'));
        const s = lg.dataset.dvSeries;
        el.classList.toggle('dv-hl', on);
        el.querySelectorAll('[data-dv],[data-series]').forEach(x => { const mk = marks[+x.dataset.dv]; const ser = x.dataset.series ?? (mk ? String(mk.series ?? '') : ''); x.classList.toggle('dv-on', on && ser === s); });
        return;
      }
      const band = e.target.closest('.dv-hit');
      const t = e.target.closest('[data-dv]') || (band ? markEls.find(x => +x.dataset.band === +band.dataset.band) : null);
      if (t && h.onSelect) { const mk = marks[+t.dataset.dv]; if (mk) h.onSelect(mk); }
      if (t && h.onDrill) { const mk = marks[+t.dataset.dv]; if (mk && mk.k != null) h.onDrill(mk.k, mk.m); }
    });
    if (res.grid) return wireGrid(el, res, h, live, show, hide);
    // keyboard: the chart is one tab stop; arrows walk the marks, Enter opens the rows behind one
    let fi = -1;
    const focus = i => { markEls.forEach(x => x.classList.remove('dv-focus')); fi = (i + markEls.length) % markEls.length; const x = markEls[fi]; if (!x) return; x.classList.add('dv-focus'); const mk = marks[+x.dataset.dv]; live.textContent = mk ? mk.lines.join('. ') : ''; const r = x.getBoundingClientRect(); if (mk) show(mk.lines, r.left + r.width / 2, r.top); };
    svg.addEventListener('keydown', e => {
      if (!markEls.length) return;
      if (['ArrowRight', 'ArrowDown'].includes(e.key)) { focus(fi + 1); e.preventDefault(); }
      else if (['ArrowLeft', 'ArrowUp'].includes(e.key)) { focus(fi - 1); e.preventDefault(); }
      else if (e.key === 'Home') { focus(0); e.preventDefault(); } else if (e.key === 'End') { focus(markEls.length - 1); e.preventDefault(); }
      else if (e.key === 'Enter' && fi >= 0 && h.onDrill) { const mk = marks[+markEls[fi].dataset.dv]; if (mk && mk.k != null) h.onDrill(mk.k, mk.m); }
      else if (e.key === 'Escape') { hide(); markEls.forEach(x => x.classList.remove('dv-focus')); fi = -1; }
    });
    svg.addEventListener('blur', () => { hide(); markEls.forEach(x => x.classList.remove('dv-focus')); });
    if (h.focusAt != null && markEls[h.focusAt]) { try { svg.focus({preventScroll: true}); } catch (e) {} focus(h.focusAt); }   // a redrawn chart keeps the mark that had focus
    if (typeof window !== 'undefined' && window.DERPY_ENGINES && typeof window.DERPY_ENGINES.marks === 'function' && svg && svg.tagName && svg.tagName.toLowerCase() === 'svg' && !svg.classList.contains('dv-mini')) {
      window.DERPY_ENGINES.marks(svg, { look: (document.body && document.body.dataset && document.body.dataset.look) || 'desk', host: 'viz' });
    }
  };

  // ------------------------------------------------------------------ direct manipulation: marks a person can drag
  // DV.editable(el, res, o) lets a person change the rows behind a chart by working its marks. A bar's top is dragged
  // to change its measure; a span is dragged sideways to move it, and by an end to stretch it. Nothing is written here:
  // the engine reports what the mark would become, in data terms, and the caller owns the rows.
  //   o.step       snap to this (default 1 for a span, none for a bar)
  //   o.min, o.max limits (default: the axis the mark is drawn on)
  //   o.can(e)     false for a mark that may not be worked (default: every bar that is not stacked, every span)
  //   o.onLive(e)  called as the mark moves; o.onCommit(e) once when it is let go (return false to refuse: the mark
  //                goes back); o.onCancel(e) when Escape ends a drag
  // e = {type: 'bar' | 'span', part: 'value' | 'move' | 'start' | 'end', key, kv, values: {measure: new}, from: {measure: old}}
  // With the keyboard: Shift + arrows on the focused mark change it by one step (Page Up and Page Down by ten); for a
  // span, Shift + Left or Right moves it and Alt + Shift + Left or Right moves its end. Each press is one commit.
  DV.editable = function (el, res, o = {}) {
    if (typeof document === 'undefined' || !el || !res || !res.marks) return null;
    const svg = el.querySelector('svg.dv-svg'); if (!svg) return null;
    const marks = res.marks, live = el.querySelector('.dv-live');
    const info = t => { const mk = t && marks[+t.dataset.dv]; return mk && mk.edit ? mk : null; };
    const evt = (mk, part, values) => { const E = mk.edit, from = {}; (E.ms || [E.m]).forEach(m => from[m] = E.cell.v[m]); return {type: E.type, part, key: E.cell.k, kv: E.cell.kv, values, from}; };
    const allowed = (mk, part) => !o.can || o.can(evt(mk, part, {})) !== false;
    const snap = (v, step) => step ? Math.round(v / step) * step : v, fix = v => +(+v).toFixed(6);
    const lim = E => [o.min != null ? o.min : E.scale.lo, o.max != null ? o.max : E.scale.hi];
    const stepOf = E => o.step != null ? o.step : E.type === 'span' ? 1 : 0;
    el.classList.add('dv-edit'); el.querySelectorAll('[data-dv]').forEach(t => { const mk = info(t); if (mk && allowed(mk, mk.edit.type === 'bar' ? 'value' : 'move')) t.classList.add('dv-can', 'dv-can-' + mk.edit.type); });
    // what the mark would be for these values, in the picture's own units (no row is touched)
    const place = (t, mk, vals) => { const E = mk.edit, s = E.scale, px = v => s.p0 + (s.p1 - s.p0) * (Math.max(s.lo, Math.min(s.hi, v)) - s.lo) / ((s.hi - s.lo) || 1);
      if (E.type === 'bar') { const yv = px(vals[E.m]), y0 = px(Math.max(s.lo, Math.min(s.hi, 0))); t.setAttribute('y', r1(Math.min(yv, y0))); t.setAttribute('height', r1(Math.max(1, Math.abs(y0 - yv)))); }
      else { const xa = px(vals[E.ms[0]]), xb = px(vals[E.ms[1]]); t.setAttribute('x', r1(xa)); t.setAttribute('width', r1(Math.max(2, xb - xa))); const lab = svg.querySelector(`[data-dv-lab="${t.dataset.dv}"]`); if (lab) lab.setAttribute('x', r1(xa + 5)); } };
    const say = e => { if (live) live.textContent = Object.keys(e.values).map(m => `${nameOf(res.frame, m)} ${fmtOf(res.frame, m, e.values[m])}`).join(', '); };
    const next = (mk, part, delta) => { const E = mk.edit, st = stepOf(E), [mn, mx] = lim(E), c = E.cell, vals = {};
      if (E.type === 'bar') vals[E.m] = fix(Math.max(mn, Math.min(mx, snap(c.v[E.m] + delta, st))));
      else { const a = c.v[E.ms[0]], b = c.v[E.ms[1]], len = b - a, min = st || (E.scale.hi - E.scale.lo) / 200;
        if (part === 'move') { const na = Math.max(mn, Math.min(mx - len, snap(a + delta, st))); vals[E.ms[0]] = fix(na); vals[E.ms[1]] = fix(na + len); }
        else if (part === 'start') { vals[E.ms[0]] = fix(Math.max(mn, Math.min(b - min, snap(a + delta, st)))); vals[E.ms[1]] = b; }
        else { vals[E.ms[0]] = a; vals[E.ms[1]] = fix(Math.min(mx, Math.max(a + min, snap(b + delta, st)))); } }
      return vals; };
    const same = (mk, vals) => Object.keys(vals).every(m => vals[m] === mk.edit.cell.v[m]);
    const refuse = t => { t.classList.add('dv-refused'); setTimeout(() => t.classList.remove('dv-refused'), 400); };
    const pt = e => { const m = svg.getScreenCTM(); if (!m) return {x: e.clientX, y: e.clientY}; const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return p.matrixTransform(m.inverse()); };
    let d = null;
    const partAt = (t, mk, e) => { if (mk.edit.type === 'bar') return 'value'; const p = pt(e), x = +t.getAttribute('x'), w = +t.getAttribute('width'), edge = Math.min(7, w / 4); return p.x < x + edge ? 'start' : p.x > x + w - edge ? 'end' : 'move'; };
    const end = (commit, cancel) => { if (!d) return; const {t, mk, part, vals, id} = d; d = null; try { t.releasePointerCapture(id); } catch (e) {} t.classList.remove('dv-dragging'); el.classList.remove('dv-working');
      const changed = vals && !same(mk, vals), e = evt(mk, part, vals || {});
      if (!commit || !changed) { place(t, mk, mk.edit.cell.v); if (cancel && o.onCancel) o.onCancel(e); }
      else if (o.onCommit && o.onCommit(e) === false) { place(t, mk, mk.edit.cell.v); refuse(t); }
      if (o.busy) o.busy(false, changed && commit); };
    el.addEventListener('pointerdown', e => { const t = e.target.closest('[data-dv]'), mk = info(t); if (!mk || e.button > 0) return; const part = partAt(t, mk, e); if (!allowed(mk, part)) return;
      d = {t, mk, part, p: pt(e), id: e.pointerId, vals: null, moved: false}; try { t.setPointerCapture(e.pointerId); } catch (err) {} t.classList.add('dv-dragging'); el.classList.add('dv-working'); if (o.busy) o.busy(true); e.preventDefault(); });
    el.addEventListener('pointermove', e => { if (!d) { const t = e.target.closest && e.target.closest('[data-dv]'), mk = info(t); if (mk && mk.edit.type === 'span' && t.classList.contains('dv-can')) t.style.cursor = partAt(t, mk, e) === 'move' ? 'grab' : 'ew-resize'; return; }
      const E = d.mk.edit, s = E.scale, p = pt(e), per = (s.hi - s.lo) / ((s.p1 - s.p0) || 1), delta = (E.type === 'bar' ? p.y - d.p.y : p.x - d.p.x) * per, vals = next(d.mk, d.part, delta);
      if (d.vals && Object.keys(vals).every(m => vals[m] === d.vals[m])) return; d.vals = vals; d.moved = true; el.dataset.dvMoved = '1'; place(d.t, d.mk, vals); const ev = evt(d.mk, d.part, vals); say(ev); if (o.onLive) o.onLive(ev); });
    el.addEventListener('pointerup', () => end(true)); el.addEventListener('pointercancel', () => end(false, true));
    // a drag is not a press: the click that follows one does not drill
    el.addEventListener('click', e => { if (el.dataset.dvMoved) { delete el.dataset.dvMoved; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
    el.addEventListener('pointerdown', () => { delete el.dataset.dvMoved; }, true);
    svg.addEventListener('keydown', e => { if (e.key === 'Escape' && d) { end(false, true); e.stopImmediatePropagation(); return; }
      if (!e.shiftKey || !/^(Arrow|Page)/.test(e.key)) return; const t = el.querySelector('.dv-focus[data-dv]'), mk = info(t); if (!mk) return; const E = mk.edit, st = stepOf(E) || (E.scale.hi - E.scale.lo) / 100;
      let part, delta; if (E.type === 'bar') { part = 'value'; delta = e.key === 'ArrowUp' ? st : e.key === 'ArrowDown' ? -st : e.key === 'PageUp' ? st * 10 : e.key === 'PageDown' ? -st * 10 : 0; }
      else { part = e.altKey ? 'end' : 'move'; delta = e.key === 'ArrowRight' ? st : e.key === 'ArrowLeft' ? -st : e.key === 'PageUp' ? st * 10 : e.key === 'PageDown' ? -st * 10 : 0; }
      if (!delta) return; e.preventDefault(); e.stopImmediatePropagation(); if (!allowed(mk, part)) return;
      const vals = next(mk, part, delta); if (same(mk, vals)) return; const ev = evt(mk, part, vals); place(t, mk, vals); say(ev); if (o.busy) o.busy(true); if (o.onLive) o.onLive(ev);
      const no = o.onCommit && o.onCommit(ev) === false; if (no) { place(t, mk, mk.edit.cell.v); refuse(t); } if (o.busy) o.busy(false, !no); }, true);
    return {next, place};
  };

  // ------------------------------------------------------------------ a chart that stays where it is put
  // DV.mount(el, F, S, ctx, h) draws a chart into el and hands back {res, update(F, S), el}. update() draws new rows
  // in the same place: el and whatever else is inside it stay, the drawing is swapped in one step with no entrance
  // animation, the focused mark keeps its focus, and an update that arrives while a mark is being dragged waits until
  // it is let go. h takes DV.wire's handlers, and h.edit takes DV.editable's options. A view the engine refuses leaves
  // its reason in el, in words.
  DV.mount = function (el, F, S, ctx = {}, h = {}) {
    if (typeof document === 'undefined' || !el) return null;
    const H = {el, res: null, host: null, dragging: false, pending: null};
    const draw = (F1, S1, first) => {
      const res = DV.render(F1, S1, Object.assign({}, ctx, {width: ctx.width || el.clientWidth || 640, anim: first ? ctx.anim : false}));
      const old = H.host, marksOld = old ? [...old.querySelectorAll('[data-dv]')] : [], fEl = old && old.querySelector('.dv-focus'), fi = fEl && old.contains(document.activeElement) ? marksOld.indexOf(fEl) : -1;
      const host = document.createElement('div'); host.className = 'dv-mount';
      if (res.refused) { const p = document.createElement('p'); p.className = 'dv-refusal'; p.textContent = res.refused; host.appendChild(p); }
      else { const doc = new DOMParser().parseFromString('<div>' + res.html + '</div>', 'text/html'); [...doc.body.firstChild.childNodes].forEach(n => host.appendChild(document.importNode(n, true))); }
      if (old && old.parentNode === el) el.replaceChild(host, old); else el.appendChild(host);
      H.host = host; H.res = res;
      if (!res.refused) { DV.wire(host, res, Object.assign({}, h, fi >= 0 ? {focusAt: fi} : {}));
        if (h.edit) DV.editable(host, res, Object.assign({}, h.edit, {busy: (on, done) => { H.dragging = on; if (h.edit.busy) h.edit.busy(on, done); if (!on && H.pending) { const p = H.pending; H.pending = null; H.update(p[0], p[1]); } }})); }
      return res; };
    H.update = (F2, S2) => { if (S2) S = S2; if (F2) F = F2; if (H.dragging) { H.pending = [F, S]; return H.res; } return draw(F, S, false); };
    draw(F, S, true);
    return H;
  };

  // The crosstab is an ARIA grid: one tab stop (a roving tabindex), arrows move by cell, Home and End go to the ends of a
  // row (with Ctrl, of the grid), Enter or Space on a column header sorts by it, Enter on a cell opens the rows behind it.
  // Sorting moves the row elements (siblings together, children with their group); it builds no HTML.
  function wireGrid(el, res, h, live, show, hide) {
    const tbl = el.querySelector('table[role="grid"]'); if (!tbl) return;
    const X = res.xt, marks = res.marks; let sort = res.xtSort || null;
    const corner = tbl.querySelector('.dv-xcorner');
    const matrix = () => { const hr = tbl.tHead.rows, last = hr[hr.length - 1]; return [[corner, ...[...last.cells].filter(c => c !== corner)], ...[...tbl.tBodies[0].rows].map(r => [...r.cells])]; };
    const where = t => { const Mx = matrix(); for (let i = 0; i < Mx.length; i++) { const j = Mx[i].indexOf(t); if (j >= 0) return [i, j]; } return [1, 1]; };
    const say = t => { const mk = marks[+t.dataset.dv]; live.textContent = mk ? mk.lines.join('. ') : t.textContent; if (mk) { const r = t.getBoundingClientRect(); show(mk.lines, r.left + r.width / 2, r.top); } else hide(); };
    const go = (i, j) => { const Mx = matrix(); i = Math.max(0, Math.min(Mx.length - 1, i)); j = Math.max(0, Math.min(Mx[i].length - 1, j)); const t = Mx[i][j]; if (!t) return;
      tbl.querySelectorAll('[tabindex="0"]').forEach(x => { x.tabIndex = -1; }); t.tabIndex = 0; t.focus(); say(t); };
    const doSort = th => {
      const key = th.dataset.xs, isLabel = key === 'label', same = sort && (isLabel ? sort.label : sort.col + '|' + sort.m === key);
      const cyc = isLabel ? ['asc', 'desc', null] : ['desc', 'asc', null], dir = same ? cyc[(cyc.indexOf(sort.dir) + 1) % 3] : cyc[0];
      const [col, m] = isLabel ? [null, null] : key.split('|');
      sort = dir ? (isLabel ? {label: true, dir} : {col, m, dir}) : null;
      const tb = tbl.tBodies[0], byId = new Map([...tb.rows].map(r => [r.dataset.xr, r]));
      DV.xtOrder(X, sort).forEach(id => { const r = byId.get(id); if (r) tb.appendChild(r); });
      tbl.querySelectorAll('th[data-xs]').forEach(x => { const on = sort && (x.dataset.xs === 'label' ? sort.label : sort.col + '|' + sort.m === x.dataset.xs); x.setAttribute('aria-sort', on ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'); const a = x.querySelector('.dv-xa'); if (a) a.textContent = on ? (sort.dir === 'asc' ? '▲' : '▼') : '↕'; });
      live.textContent = sort ? `Sorted by ${th.textContent.replace(/[▲▼↕]/g, '').trim()}, ${sort.dir === 'asc' ? 'ascending' : 'descending'}` : 'Natural order';
      if (h.onSort) h.onSort(sort);
    };
    tbl.addEventListener('click', e => { const th = e.target.closest('th[data-xs]'); if (th) { doSort(th); tbl.querySelectorAll('[tabindex="0"]').forEach(x => { x.tabIndex = -1; }); th.tabIndex = 0; } });
    tbl.addEventListener('keydown', e => {
      const t = e.target.closest('th,td'); if (!t) return; const [i, j] = where(t), Mx = matrix();
      const k = e.key;
      if (k === 'ArrowRight') go(i, j + 1); else if (k === 'ArrowLeft') go(i, j - 1); else if (k === 'ArrowDown') go(i + 1, j); else if (k === 'ArrowUp') go(i - 1, j);
      else if (k === 'PageDown') go(i + 10, j); else if (k === 'PageUp') go(i - 10, j);
      else if (k === 'Home') go(e.ctrlKey ? 0 : i, 0); else if (k === 'End') go(e.ctrlKey ? Mx.length - 1 : i, Mx[e.ctrlKey ? Mx.length - 1 : i].length - 1);
      else if ((k === 'Enter' || k === ' ') && t.dataset.xs) doSort(t);
      else if (k === 'Enter' && h.onDrill) { const mk = marks[+t.dataset.dv]; if (mk && mk.k != null) h.onDrill(mk.k, mk.m); return; }
      else if (k === 'Escape') { hide(); return; } else return;
      e.preventDefault();
    });
    tbl.addEventListener('focusout', () => hide());
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = DV; else root.DViz = DV;
})(typeof window !== 'undefined' ? window : globalThis);
