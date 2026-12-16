/* The suite's single object foundation (plain track redesign):
   Every suite entity (source, dataset, field, calc, bin, group, set, param, hierarchy, relation, context, filter,
   role, user, viz, family, look, palette, format, agg, nub, menu, quickbar, quickfilter, tablecalc, key, function,
   gallery, rule, behavior, need, and runtime mark/shelf/sheet/dashboard/selection/link/piece/line) is one Obj:
     { id, kind, parent, label, about, props, links }
   This kernel owns: (1) unified store/index, (2) unified number formatter, (3) unified user-overlay CRUD,
   (4) fractal runtime node + single recursive behavior resolver, (5) workspace projection, and
   (6) declarative live projections onto window.SUITE_ROWS for unmodified test compatibility. */
(function () {
  'use strict';
  var B = window.SUITE_OBJECTS || { objects: [], holds: [], derpish: null };
  var ALL = [], BY_KIND = {}, BY_ID = {}, BY_PARENT = {}, BY_HOLDER = {};

  function parseLinks(ls) {
    return (ls || []).map(function (s) {
      if (typeof s !== 'string') return s;
      var i = s.indexOf(':');
      return i < 0 ? { rel: 'to', to: s } : { rel: s.slice(0, i), to: s.slice(i + 1) };
    });
  }
  function linkOf(o, rel) { return (o.links || []).filter(function (l) { return !rel || l.rel === rel; }).map(function (l) { return l.to; }); }
  function firstLink(o, rel) { return linkOf(o, rel)[0] || ''; }

  (B.objects || []).forEach(function (raw, idx) {
    var o = { id: raw.id, kind: raw.kind, parent: raw.parent || '', label: raw.label || '', about: raw.about || '', props: raw.props || {}, links: parseLinks(raw.links), order: idx };
    ALL.push(o);
    (BY_KIND[o.kind] = BY_KIND[o.kind] || []).push(o);
    (BY_ID[o.kind] = BY_ID[o.kind] || {})[o.id] = BY_ID[o.kind][o.id] || o;
    if (o.parent) { (BY_PARENT[o.parent] = BY_PARENT[o.parent] || []).push(o); BY_ID[o.kind][o.parent + '/' + o.id] = o; }
    if (o.kind === 'behavior') linkOf(o, 'on').forEach(function (h) { (BY_HOLDER[h] = BY_HOLDER[h] || []).push(o); });
  });

  function of(kind, parent) { var l = BY_KIND[kind] || []; return parent === undefined ? l : l.filter(function (o) { return o.parent === parent; }); }
  function by(kind, id, parent) { var m = BY_ID[kind]; return !m ? null : (parent ? m[parent + '/' + id] : m[id]) || null; }
  function children(parent, kind) { var l = BY_PARENT[parent] || []; return kind ? l.filter(function (o) { return o.kind === kind; }) : l; }
  function rule(id, def) { var o = by('rule', id); return o ? (isNaN(+o.label) ? o.label : +o.label) : def; }

  /* ---- 2. One unified number formatter (formats + number_formats merged into kind='format') ---- */
  function format(f, v, fallback) {
    if (typeof v !== 'number' || !isFinite(v)) return v == null ? '' : String(v);
    if (!f || f.id === 'auto' || f.kind === 'auto') return fallback ? fallback(v) : null;
    var p = f.props || f, fk = p.fkind || p.kind || '', x = v * (+p.scale || (fk === 'pct' ? 100 : 1)), a = Math.abs(x);
    var d = p.decimals !== undefined && p.decimals !== '' ? +p.decimals : (p.digits !== undefined && p.digits !== '' ? +p.digits : 2), s;
    if (fk === 'sci') s = x.toExponential(d);
    else if (p.compact === '1' || fk === 'compact') {
      var u = a >= 1e12 ? [1e12, 'T'] : a >= 1e9 ? [1e9, 'B'] : a >= 1e6 ? [1e6, 'M'] : a >= 1e3 ? [1e3, 'k'] : [1, ''];
      s = (a / u[0]).toFixed(u[1] || fk === 'compact' ? d : Math.min(d, 1)) + u[1];
      return (x < 0 ? '-' : '') + (p.prefix || '') + s + (p.suffix || '');
    } else {
      s = a.toFixed(d);
      if (p.thousands === '1' || (p.thousands === undefined && fk !== 'plain')) { var ps = s.split('.'); ps[0] = ps[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); s = ps.join('.'); }
    }
    return (fk === 'sci' ? '' : (x < 0 ? '-' : '')) + (p.prefix || '') + s + (p.suffix || '');
  }

  /* ---- 6. Declarative projection from the ONE object store onto window.SUITE_ROWS ---- */
  function proj(list, spec, keepObj) {
    return list.map(function (o) {
      var r = {}, p = o.props;
      for (var k in spec) {
        var s = spec[k];
        if (typeof s === 'function') r[k] = s(o);
        else if (s === '@id' || s === '@parent' || s === '@label' || s === '@about') r[k] = o[s.slice(1)];
        else if (s.charAt(0) === '>') r[k] = firstLink(o, s.slice(1));
        else if (s.charAt(0) === '*') r[k] = linkOf(o, s.slice(1)).join('|');
        else if (s.charAt(0) === '=') r[k] = s.slice(1);
        else { var d = s.split('|'); r[k] = p[d[0]] != null && p[d[0]] !== '' ? p[d[0]] : (d[1] !== undefined ? d[1] : ''); }
      }
      if (keepObj) r._obj = o;
      return r;
    });
  }
  function flat(kind, fn) { var out = []; of(kind).forEach(function (o) { fn(o, out); }); return out; }
  function projFmt(scope) {
    var list = of('format').filter(function (o) { return o.parent === 'both' || o.parent === scope; });
    return scope === 'view'
      ? proj(list, { id: '@id', label: function (o) { return o.props.vlabel || o.label; }, kind: function (o) { return o.props.fkind || (o.props.compact === '1' ? 'compact' : 'dec'); }, digits: 'decimals', prefix: 'prefix', suffix: 'suffix', scale: 'scale', compact: 'compact', thousands: 'thousands' }, true)
      : proj(list, { id: '@id', label: '@label', decimals: 'decimals', prefix: 'prefix', suffix: 'suffix', scale: 'scale|1', compact: 'compact|0', thousands: 'thousands', about: '@about' }, true);
  }

  var R = {
    datasets: proj(of('dataset'), { id: '@id', title: '@label', blurb: '@about', grain: 'grain', kind: 'dkind', holds: 'holds|0', licence: 'licence', credit: 'credit', source_url: 'source_url', best_for: 'best_for', file: 'file', n: function (o) { return o.props.n || 0; } }, true),
    fields: proj(of('field'), { dataset: '@parent', field: '@id', kind: 'fkind', label: '@label', unit: 'unit', about: '@about', source_field: 'source_field', synthetic: 'synthetic|0', agg: 'agg', scale: 'scale' }, true),
    drill: flat('field', function (o, out) { linkOf(o, 'drill').forEach(function (t) { var i = t.indexOf('@'); out.push({ dataset: o.parent, hierarchy: i < 0 ? '' : t.slice(i + 1), from_field: o.id, to_field: i < 0 ? t : t.slice(0, i) }); }); }),
    holds: B.holds || [], derpish: B.derpish || null,
    rules: proj(of('rule'), { rule: '@id', value: '@label', why: '@about' }),
    demote: proj(of('demote'), { field: '@id', why: '@about' }),
    agg_rules: proj(of('agg_rule'), { pattern: '@id', agg: '@parent', why: '@about' }),
    aggregations: proj(of('agg'), { id: '@id', label: '@label', about: '@about' }),
    sources: proj(of('source'), { id: '@id', title: '@label', tables: '*table', about: '@about' }),
    relations: proj(of('relation'), { id: '@id', left: '>left', right: '>right', keys: 'keys', cardinality: 'cardinality', about: '@about' }),
    contexts: proj(of('context'), { id: '@id', source: '@parent', label: '@label', relations: '*uses', about: '@about' }),
    security: proj(of('role'), { role: '@id', label: '@label', about: '@about', dataset: '@parent', rule: 'rule', hide: 'hide' }),
    users: proj(of('user'), { user: '@id', name: '@label', role: '>role', attrs: 'attrs', about: '@about' }),
    calcs: proj(of('calc'), { dataset: '@parent', id: '@id', label: '@label', kind: 'fkind', expr: 'expr', format: 'format', agg: 'agg', folder: 'folder', about: '@about' }),
    bins: proj(of('bin'), { dataset: '@parent', id: '@id', label: '@label', field: '>of', size: 'size', about: '@about' }),
    groups: flat('group', function (o, out) { var f = firstLink(o, 'of'), ot = o.props.other || ''; (o.props.buckets || []).forEach(function (b) { out.push({ dataset: o.parent, id: o.id, label: o.label, field: f, group: b.group, values: b.values, other: ot }); }); }),
    sets: proj(of('set'), { dataset: '@parent', id: '@id', label: '@label', field: '>of', members: 'members', top: 'top', by: 'by', condition: 'condition', combine: 'combine', about: '@about' }),
    params: proj(of('param'), { dataset: '@parent', id: '@id', label: '@label', type: 'type', value: 'value', min: 'min', max: 'max', step: 'step', lov: 'lov', about: '@about' }),
    hierarchies: proj(of('hierarchy'), { dataset: '@parent', hierarchy: '@id', label: '@label', levels: '*level' }),
    model_filters: proj(of('mfilter'), { dataset: '@parent', id: '@id', label: '@label', expr: 'expr', scope: 'scope', on: 'on', about: '@about' }),
    field_meta: flat('field', function (o, out) { var m = o.props.meta; if (m) out.push({ dataset: o.parent, field: o.id, type: m.type || '', detail_of: m.detail_of || firstLink(o, 'detail_of'), format: m.format || '', agg: m.agg || '', folder: m.folder || '', synonyms: m.synonyms || '', certified: m.certified || '', owner: m.owner || '', about: m.about || '' }); }),
    aliases: flat('field', function (o, out) { var a = o.props.aliases; if (a) Object.keys(a).forEach(function (v) { out.push({ dataset: o.parent, field: o.id, value: v, alias: a[v] }); }); }),
    viz: proj(of('viz'), { id: '@id', title: '@label', slots: 'slots', glyph: 'glyph', question: 'question', about: '@about' }),
    families: proj(of('family'), { family: '@id', views: '*view' }),
    gallery: proj(of('gallery'), { id: '@id', shelf: '@parent', title: '@label', about: '@about', href: 'href', dataset: 'dataset', viz: 'viz', enc: 'enc', look_a: 'look_a', look_b: 'look_b' }),
    looks: proj(of('look'), { id: '@id', title: '@label', about: '@about', menu: 'menu', ease: 'ease', ms: 'ms', vars: 'vars' }),
    palettes: proj(of('palette').filter(function (o) { return o.parent !== 'scheme'; }), { look: '@parent', role: '@id', colors: 'colors' }),
    colorschemes: proj(of('palette', 'scheme'), { id: '@id', label: '@label', colors: 'colors' }),
    formats: projFmt('view'), number_formats: projFmt('field'),
    nubs: proj(of('nub'), { scheme: '@id', label: '@label', shape_by: 'shape_by', colour_by: 'colour_by', default: 'default', why: '@about' }),
    nub_marks: proj(of('nub_mark'), { by: '@parent', value: '@id', shape: 'shape', colour: 'colour', says: '@label' }),
    menu: proj(of('menu'), { menu: '@parent', item: '@id', label: '@label', key: 'key', do: 'do', about: '@about' }),
    quickbar: proj(of('quickbar'), { id: '@id', kind: 'qkind', behavior: '>runs', glyph: 'glyph', text: '@label', when: 'when' }),
    quickfilters: proj(of('quickfilter'), { id: '@id', label: '@label', behavior: '>runs', filter: 'filter', kinds: 'kinds', about: '@about' }),
    tablecalcs: proj(of('tablecalc'), { id: '@id', behavior: '>runs', label: '@label', kind: 'tkind', k: 'k', unit: 'unit', about: '@about' }),
    keys: proj(of('key'), { key: '@id', does: '@label', where: '@parent', do: 'do' }),
    functions: proj(of('function'), { name: '@id', group: '@parent', level: 'level', min: 'min', max: 'max', sig: '@label', about: '@about', example: 'example' }),
    own_hints: proj(of('own_hint'), { hint: '@id', kind: '@parent', why: '@about' }),
    own_units: proj(of('own_unit'), { suffix: '@id', unit: '@parent', why: '@about' }),
    behaviors: proj(of('behavior'), { id: '@id', mode: 'mode', group: '@parent', label: '@label', when: 'when', do: 'do', weight: 'weight|0', derpish: 'derpish', about: '@about' }, true),
    holders: flat('behavior', function (o, out) { linkOf(o, 'on').forEach(function (h) { out.push({ behavior: o.id, holder: h }); }); }),
    needs: proj(of('need'), { test: '@id', says: '@label' }),
    likely: flat('behavior', function (o, out) { (o.props.boosts || []).forEach(function (b) { out.push({ signal: b[0], action: o.id, boost: String(b[1]), why: b[2] }); }); }),
    direct: proj(of('behavior').filter(function (o) { return o.props.direct; }), { behavior: '@id', why: '@about' }),
    selection: proj(of('behavior').filter(function (o) { return o.props.sel_drop; }), { member: '@id', why: '=replaced on multi-selection' })
  };

  /* ---- 3. One unified user-overlay CRUD store (replaces semantic.js's 10-table KEY/model/put/drop) ---- */
  var KEY = { calcs: 'id', hierarchies: 'hierarchy', groups: 'id', sets: 'id', bins: 'id', params: 'id', model_filters: 'id', field_meta: 'field', aliases: 'value', relations: 'id' };
  var curDs = function () { return window.SUITE_APP ? SUITE_APP.st.ds : ''; };
  var curCust = function () { return window.SUITE_FIELDS ? SUITE_FIELDS.custom() : {}; };
  var semOf = function (C) { return (C.sem = C.sem || {}); };
  var keyOf = function (t, r) { return t === 'aliases' ? r.field + '\u0001' + r.value : r[KEY[t]]; };
  function model(t, d) {
    d = d || curDs();
    var M = semOf(curCust()), mine = (M[t] || []).filter(function (r) { return t === 'relations' || r.dataset === d; }), gone = M.gone || [], ids = {};
    mine.forEach(function (r) { ids[keyOf(t, r)] = 1; });
    var ship = (R[t] || []).filter(function (r) { return (t === 'relations' || r.dataset === d) && !ids[keyOf(t, r)]; });
    return ship.concat(mine).filter(function (r) { return gone.indexOf(t + ':' + keyOf(t, r)) < 0; });
  }
  function put(t, rows, id) {
    var C = curCust(), M = semOf(C), k = id != null ? id : keyOf(t, rows[0]);
    M[t] = (M[t] || []).filter(function (r) { return keyOf(t, r) !== k; }).concat(rows);
    M.gone = (M.gone || []).filter(function (g) { return g !== t + ':' + k; });
    if (window.SUITE_FIELDS) SUITE_FIELDS.save(C);
  }
  function drop(t, k) {
    var C = curCust(), M = semOf(C);
    M[t] = (M[t] || []).filter(function (r) { return keyOf(t, r) !== k; });
    if ((R[t] || []).some(function (r) { return keyOf(t, r) === k; })) M.gone = (M.gone || []).concat([t + ':' + k]);
    if (window.SUITE_FIELDS) SUITE_FIELDS.save(C);
  }
  function shipped(t, k) { return (R[t] || []).some(function (r) { return r.dataset === curDs() && keyOf(t, r) === k; }); }

  /* ---- 4. Fractal runtime Obj & single recursive behavior resolver ---- */
  var childProviders = [];
  function nest(fn) { childProviders.push(fn); }
  function dataIdsOf(kind, c) {
    var S = window.SUITE, A = window.SUITE_APP;
    if (c.data) return c.data;
    if (!S || !A) return [];
    var ds = A.st.ds;
    if (kind === 'mark') return [c.info && c.info.filt && c.info.filt[0], c.info && c.info.m].filter(function (f, i, a) { return f && S.fieldOf(ds, f) && a.indexOf(f) === i; });
    if (kind === 'field') return c.field ? [c.field] : [];
    if (kind === 'shelf') { var e = (A.last && A.last() && A.last().enc) || A.st.enc || {}; return String(e[c.slot] || '').split(',').filter(function (f) { return f && f !== '-'; }); }
    return [];
  }
  function titleOf(kind, c) {
    if (c.title) return c.title;
    var S = window.SUITE, A = window.SUITE_APP, F = window.SUITE_FIELDS;
    if (kind === 'mark') return c.info ? c.info.say : 'Mark';
    if (kind === 'field' && S && A && F) { var f = S.fieldOf(A.st.ds, c.field) || { label: c.field, kind: '' }; return F.label(f) + ' · ' + f.kind; }
    if (kind === 'shelf') return 'The ' + c.slot + ' shelf';
    if (kind === 'menu') return 'The ' + c.menu + ' menu';
    if (kind === 'link') return 'A connection';
    var v = S && A && S.byId('viz', A.st.viz);
    return v ? v.title : kind;
  }
  function node(kind, c) {
    c = c || {}; var dIds = dataIdsOf(kind, c);
    return {
      kind: kind, ctx: c, tags: ['shape:' + kind], dataIds: dIds, title: titleOf(kind, c),
      children: function (env) {
        var kids = [], S = window.SUITE, A = window.SUITE_APP, F = window.SUITE_FIELDS;
        (c.only || dIds).forEach(function (f) { kids.push({ kind: 'field', tags: ['data'], ctx: Object.assign({}, c, { field: f, _on: kind }) }); });
        dIds.forEach(function (f) { var fd = S && A && S.fieldOf(A.st.ds, f); if (fd && fd.sem) kids.push({ kind: 'field:' + fd.sem, tags: ['data:' + fd.sem], ctx: Object.assign({}, c, { field: f }) }); });
        if ((kind === 'canvas' || kind === 'mark') && env && env.liveFns) env.liveFns().forEach(function (o) { kids.push({ kind: 'fn', tags: ['fn:' + o.t, 'fn:*'], ctx: Object.assign({}, c, { fn: o }) }); });
        if (F) { var folders = F.custom().folders || {}, gs = []; dIds.forEach(function (f) { var g = folders[f]; if (g && gs.indexOf(g) < 0) gs.push(g); }); gs.forEach(function (g) { kids.push({ kind: 'group', tags: ['group'], ctx: Object.assign({}, c, { group: g }) }); }); }
        childProviders.forEach(function (prov) { prov(kind, c, dIds).forEach(function (k) { kids.push(k); }); });
        return kids;
      }
    };
  }
  function scoreBehavior(b, c, env) {
    var why = [['weight in actions.csv', +b.props.weight || 0]];
    (b.props.boosts || []).forEach(function (l) { if (l[0].split('&').every(function (w) { return env.test(w, c); })) why.push([l[2] + ' (likely.csv: ' + l[0] + ')', +l[1]]); });
    var u = (env.habits && env.habits()[b.id]) || 0;
    if (u) why.push(['you picked it ' + u + ' time' + (u > 1 ? 's' : '') + ' before', Math.min(rule('menu_learn_cap', 30), u * rule('menu_learn', 6))]);
    return { total: why.reduce(function (s, x) { return s + x[1]; }, 0), why: why };
  }
  function needText(w) { var n = by('need', w); return n ? n.label : 'not here'; }
  function behaviors(on, c, withGrey, env) {
    var nd = node(on, c), mode = env.mode || 'use', out = [], grey = [], seen = {}, byBeh = {};
    nd.tags.forEach(function (t) { (BY_HOLDER[t] || []).forEach(function (b) { (byBeh[b.id] = byBeh[b.id] || []).push(Object.assign({}, c, { _on: on })); }); });
    nd.children(env).forEach(function (k) {
      var done = {};
      k.tags.forEach(function (t) { (BY_HOLDER[t] || []).forEach(function (b) { if (!done[b.id]) { done[b.id] = 1; (byBeh[b.id] = byBeh[b.id] || []).push(k.ctx); } }); });
    });
    of('behavior').forEach(function (b, order) {
      var cands = byBeh[b.id], p = b.props;
      if (!cands || !(p.mode === mode || p.mode === 'both' || (mode === 'use' && p.direct))) return;
      cands.forEach(function (cc) {
        cc = Object.assign({}, cc, { bid: b.id });
        var failed = (p.when || 'always').split('&').filter(function (w) { return !env.test(w, cc); });
        var sc = scoreBehavior(b, cc, env), base = { group: b.parent, about: b.about, id: b.id, order: order, score: sc.total, why: sc.why, derpish: p.derpish || '', c: cc };
        if (failed.length) { var gl = env.fill(b.label, cc).replace(/\{\w+\}/g, '…'); if (!seen[gl]) { seen[gl] = 1; grey.push(Object.assign(base, { label: gl, grey: needText(failed[0]) })); } return; }
        if (env.expand && env.expand(b, cc, base, seen, out)) return;
        var l = env.fill(b.label, cc); if (seen[l]) return; seen[l] = 1;
        out.push(Object.assign(base, { label: l, run: env.makeRun(b, cc) }));
      });
    });
    if (on === 'selection' && c.primary && !c.inner) {
      var have = {}; out.forEach(function (i) { have[i.id] = 1; });
      var pin = behaviors(c.primary.on, Object.assign({}, c.primary.c, { inner: 1 }), true, env);
      pin.forEach(function (i) { var bo = by('behavior', i.id); if (!(bo && bo.props.sel_drop) && !have[i.id]) out.push(i); });
      (pin.grey || []).forEach(function (i) { var bo = by('behavior', i.id); if (!(bo && bo.props.sel_drop)) grey.push(i); });
    }
    if (withGrey) out.grey = grey;
    return out;
  }

  /* ---- 5. Unified workspace projection (sheets, shelves, panels, menus, active fields -> board/dashboard) ---- */
  function slotName(sv, slot) {
    if (!sv) return slot;
    return (sv.id === 'crosstab' && { y: 'Values', cols: 'Column field', rows: 'Row fields' }[slot]) ||
      (sv.id === 'combo' && { y: 'Bars', y2: 'Line (right axis)' }[slot]) ||
      { x: 'Columns', y: sv.id === 'sankey' || sv.id === 'treemap' || sv.id === 'sunburst' || sv.id === 'tree' ? 'Size' : 'Rows', color: 'Colour', size: 'Size', detail: 'Label', from: 'From', to: 'To', levels: 'Levels', filters: 'Filters', pages: 'Pages' }[slot] || slot;
  }
  function workspace() {
    var S = window.SUITE, A = window.SUITE_APP, F = window.SUITE_FIELDS;
    if (!S || !A) return [];
    var st = A.st, out = [], d = st.ext && st.ext.dash, n = d && d.on && d.sheets.length ? d.sheets.length : 1, sv = S.byId('viz', st.viz);
    for (var i = 0; i < n; i++) { var sh = n > 1 && i !== d.active ? d.sheets[i] : { viz: st.viz }, v = S.byId('viz', sh.viz) || sv; out.push({ id: 'sheet:' + i, kind: 'sheet', title: (v.glyph || '') + ' ' + v.title }); }
    (sv ? S.slotsOf(sv).map(function (s) { return s.slot; }) : []).concat(['filters', 'pages']).forEach(function (sl) { out.push({ id: 'shelf:' + sl, kind: 'shelf', title: slotName(sv, sl) }); });
    [['fields', 'Fields'], ['views', 'Views'], ['source', 'Source'], ['detail', 'Detail']].forEach(function (t) { out.push({ id: 'panel:' + t[0], kind: 'panel', title: t[1] + ' panel' }); });
    var seenM = {}; of('menu').forEach(function (m) { if (!seenM[m.parent]) { seenM[m.parent] = 1; out.push({ id: 'menu:' + m.parent, kind: 'menu', title: m.parent }); } });
    var seenF = {}, use = function (f) { if (f && f !== '-' && S.fieldOf(st.ds, f) && !seenF[f]) { seenF[f] = 1; out.push({ id: 'chip:' + f, kind: 'chip', title: F.label(S.fieldOf(st.ds, f)), field: f }); } };
    var enc = (A.last && A.last() && A.last().enc) || st.enc || {};
    Object.keys(enc).forEach(function (k) { String(enc[k]).split(',').forEach(use); });
    if (F) try { F.links(st.ds).slice(0, 5).forEach(function (l) { use(l.a); use(l.b); }); } catch (e) { }
    return out;
  }

  window.SUITE_ROWS = R;
  window.SUITE_OBJ = {
    all: ALL, of: of, by: by, children: children, links: linkOf, firstLink: firstLink, rule: rule, format: format,
    model: model, put: put, drop: drop, shipped: shipped, keyOf: keyOf,
    node: node, nest: nest, dataIds: dataIdsOf, title: titleOf, behaviors: behaviors, needText: needText,
    score: function (a, c, env) { return scoreBehavior(a && a._obj ? a._obj : (by('behavior', a && a.id) || { id: a && a.id, props: { weight: a && a.weight } }), c, env); },
    workspace: workspace, slotName: slotName
  };
})();
