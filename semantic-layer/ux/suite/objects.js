/* One object model (rows/kinds.csv + rows/objects.csv). Everything in the tool is an object of some kind: a field, a calculation, a
   relationship, a mark, a menu, a dashboard sheet. Every object carries the same four nested layers:
     Use          how it shows up as a thing on screen (inherited down the kind tree: object > field > derived > calc)
     Connections  what it points at and what points at it (the reference columns of its schema, formula references, its parent)
     Data         its schema from kinds.csv and the values of its row
     Actions      the behaviors whose holder is its kind or one of its parents (rows/behaviors.csv `on`)
   This file lifts what the page already holds (rows, the model, the view, dashboard sheets, board pieces, marks) into one list of such
   objects and draws it as the Objects tab: each object a row with its own little chart, each row opening into the four layers, each
   connection another object row, so the nesting can be followed all the way down. */
(function () {
  'use strict';
  var R = window.SUITE_ROWS, S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, st = A.st, h = A.h;
  var NS = 'http://www.w3.org/2000/svg', K = {}, KIDS = {};
  R.kinds.forEach(function (k) { K[k.kind] = k; (KIDS[k.is] = KIDS[k.is] || []).push(k.kind); });
  var FIELDKINDS = ['field', 'calc', 'set', 'bin', 'group'];
  function chain(kind) { var out = []; while (kind && K[kind]) { out.push(kind); kind = K[kind].is; } return out; }
  function inherit(kind, col) { var c = chain(kind); for (var i = 0; i < c.length; i++) if (K[c[i]][col]) return K[c[i]][col]; return ''; }
  function schema(kind) { var out = []; chain(kind).reverse().forEach(function (k) { (K[k].cols || '').split('|').forEach(function (c) { if (c && out.indexOf(c) < 0) out.push(c); }); }); return out; }
  function under(kind) { var out = []; (KIDS[kind] || []).forEach(function (k) { out.push(k); under(k).forEach(function (x) { out.push(x); }); }); return out; }
  /* the holder tokens a kind is offered through: its own and each parent's (a calculation is a field, so it takes a field's menu) */
  function tokensOf(kind) { return chain(kind).map(function (k) { return K[k].holder; }).filter(Boolean); }
  function actionsOf(kind) {
    var tk = tokensOf(kind), by = {}; R.holders.forEach(function (x) { if (tk.indexOf(x.holder) >= 0) by[x.behavior] = 1; });
    return R.behaviors.filter(function (b) { return by[b.id]; });
  }
  function count(kind) { return R.holders.filter(function (x) { return tokensOf(kind).indexOf(x.holder) >= 0; }).length; }

  /* ---- lifting: the page's state into one list of objects ---- */
  var cache = null;
  function sem(t) { try { return SUITE_SEM.model(t); } catch (e) { return (R[t] || []).filter(function (r) { return !r.dataset || r.dataset === st.ds; }); } }
  function build() {
    var ds = st.ds, out = [], by = {}, d0 = S.byId('datasets', ds);
    function add(kind, key, label, o) { o = o || {}; o.kind = kind; o.key = key; o.id = kind + ':' + key; o.label = label || key; o.parent = o.parent || null; out.push(o); by[o.id] = o; return o; }
    R.datasets.forEach(function (d) { add('dataset', d.id, d.title, { row: d, ds: d.id, parent: 'root' }); });
    S.fieldsOf(ds).forEach(function (f) { add(f.sem || 'field', ds + '/' + f.field, SUITE_FIELDS.custom().names[f.field] || f.label, { f: f, row: f, ds: ds, parent: 'dataset:' + ds }); });
    [['hier', 'hierarchies', 'hierarchy'], ['param', 'params', 'id'], ['mfilter', 'model_filters', 'id']].forEach(function (t) {
      sem(t[1]).forEach(function (r) { add(t[0], ds + '/' + r[t[2]], r.label, { row: r, ds: ds, parent: 'dataset:' + ds }); });
    });
    sem('relations').filter(function (r) { return r.left === ds || r.right === ds; }).forEach(function (r) { add('relation', r.id, (S.byId('datasets', r.left) || {}).title + ' ↔ ' + (S.byId('datasets', r.right) || {}).title, { row: r, parent: 'dataset:' + ds }); });
    R.sources.filter(function (r) { return r.tables.split('|').indexOf(ds) >= 0; }).forEach(function (r) {
      add('source', r.id, r.title, { row: r, parent: 'dataset:' + ds });
      R.contexts.filter(function (c) { return c.source === r.id; }).forEach(function (c) { add('context', c.id, c.label, { row: c, parent: 'source:' + r.id }); });
    });
    var seen = {}; R.security.filter(function (r) { return r.dataset === ds; }).forEach(function (r) { if (!seen[r.role]) { seen[r.role] = 1; add('role', r.role, r.label, { row: r, parent: 'dataset:' + ds }); } });
    R.aliases.filter(function (r) { return r.dataset === ds; }).forEach(function (r, i) { add('alias', ds + '/' + r.field + '=' + r.value, r.alias, { row: r, parent: 'dataset:' + ds }); });
    /* the view: its shelves and its marks */
    var viz = S.byId('viz', st.viz), cv = add('canvas', st.viz, viz.title, { row: viz, ds: ds, parent: 'dataset:' + ds });
    S.slotsOf(viz).forEach(function (s) { add('shelf', st.viz + '/' + s.slot, 'The ' + s.slot + ' shelf', { row: { slot: s.slot, kinds: s.kinds.join('|'), opt: s.opt ? '1' : '', many: s.many ? '1' : '', fields: String(st.enc[s.slot] || '') }, ds: ds, parent: cv.id }); });
    var mk = [].slice.call(document.querySelectorAll('#view .mk')).filter(function (n) { return n.__info && n.__info.filt; });
    cv.marks = mk.length;
    mk.slice(0, 12).forEach(function (n, i) { var f = n.__info.filt; add('mark', st.viz + '/' + i, n.__info.say || String(f[1]), { row: { field: f[0], value: String(f[1]), measure: n.__info.m || '' }, ds: ds, parent: cv.id, node: n }); });
    /* menus and the strip above the view */
    var ms = {}; R.menu.forEach(function (r) { if (!ms[r.menu]) ms[r.menu] = add('menu', r.menu, r.menu, { row: { menu: r.menu }, parent: 'root' }); add('menuitem', r.menu + '/' + r.item, r.label || r.item, { row: r, parent: 'menu:' + r.menu }); });
    R.quickbar.forEach(function (r) { add('quickbtn', r.id, r.text, { row: r, parent: 'root' }); });
    R.quickfilters.forEach(function (r) { add('qfilter', r.id, r.label, { row: r, parent: 'root' }); });
    R.tablecalcs.forEach(function (r) { add('tcalc', r.id, r.label, { row: r, parent: 'root' }); });
    R.users.forEach(function (r) { add('user', r.user, r.name, { row: r, parent: 'root' }); });
    var dd = window.SUITE_DASH && SUITE_DASH.on() ? SUITE_DASH.state() : null;
    if (dd) { var db = add('dashboard', 'now', 'The dashboard', { row: { sheets: String(dd.sheets.length) }, parent: 'dataset:' + ds }); dd.sheets.forEach(function (sh, i) { add('sheet', String(i), (SUITE_DASH.nameOf(i) || (S.byId('viz', sh.viz) || {}).title || sh.viz), { row: { dataset: sh.ds || ds, viz: sh.viz }, ds: sh.ds || ds, parent: db.id }); }); }
    var bd = st.ext && st.ext.board; if (bd && bd.pieces) Object.keys(bd.pieces).forEach(function (k) { add('piece', k, bd.pieces[k].label || k, { row: { id: k }, parent: 'dataset:' + ds }); });
    var fo = SUITE_FIELDS.custom().folders || {}; Object.keys(fo).forEach(function (f) { var n = fo[f]; if (!by['folder:' + n]) add('folder', n, n, { row: { name: n }, parent: 'dataset:' + ds }); });
    R.behaviors.forEach(function (b) { add('action', b.id, b.label, { row: b, parent: 'root' }); });
    return { list: out, by: by, ds: ds, title: d0 && d0.title };
  }
  function model() { var k = st.ds + '|' + st.viz + '|' + (S.rev || 0) + '|' + JSON.stringify(st.enc) + '|' + (document.querySelectorAll('#view .mk').length) + '|' + JSON.stringify((st.ext || {}).dash && st.ext.dash.sheets.length) + '|' + JSON.stringify(SUITE_FIELDS.custom()) + '|' + JSON.stringify(sem('calcs').length + sem('params').length + sem('hierarchies').length + sem('relations').length); if (!cache || cache.k !== k) { cache = build(); cache.k = k; reverse(cache); } return cache; }

  /* ---- connections ---- */
  function find(M, kind, name) {
    if (kind === 'field') { for (var i = 0; i < FIELDKINDS.length; i++) { var o = M.by[FIELDKINDS[i] + ':' + M.ds + '/' + name]; if (o) return o; } var l = String(name).toLowerCase(); return M.list.filter(function (x) { return x.f && x.label.toLowerCase() === l; })[0] || null; }
    if (kind === 'dataset' || kind === 'relation' || kind === 'role' || kind === 'source') return M.by[kind + ':' + name] || null;
    return M.by[kind + ':' + name] || M.by[kind + ':' + M.ds + '/' + name] || null;
  }
  function out(M, o) {
    var L = [], seen = {};
    function add(rel, t) { if (t && t.id !== o.id && !seen[rel + t.id]) { seen[rel + t.id] = 1; L.push({ rel: rel, to: t.id }); } }
    if (o.parent && M.by[o.parent]) add('inside', M.by[o.parent]);
    chain(o.kind).forEach(function (k) { (K[k].refs || '').split('|').filter(Boolean).forEach(function (rf) {
      var p = rf.split(':'), many = /\*$/.test(p[1]), rk = p[1].replace(/\*$/, ''), v = (o.row || {})[p[0]]; if (!v) return;
      if (rk === 'expr') { String(v).replace(/\[([^\]]+)\]/g, function (m, n) { add('reads', find(M, 'field', n) || find(M, 'param', n) || M.list.filter(function (x) { return x.kind === 'param' && x.label === n; })[0]); }); return; }
      if (p[0] === 'keys') { String(v).split(/[;=]/).forEach(function (n) { add('matches on', find(M, 'field', n)); }); return; }
      (many ? String(v).split('|') : [String(v)]).forEach(function (n) { add(p[0] === 'dataset' ? 'in' : p[0], find(M, rk, n)); });
    }); });
    if (o.kind === 'set' && o.row.by) add('ranked by', find(M, 'field', o.row.by));
    if (o.kind === 'shelf') String(o.row.fields).split(',').filter(function (f) { return f && f !== '-'; }).forEach(function (f) { add('holds', find(M, 'field', f)); });
    if (o.kind === 'mark') { add('of', find(M, 'field', o.row.field)); add('measures', find(M, 'field', o.row.measure)); }
    if (o.kind === 'sheet') add('of', M.by['dataset:' + o.row.dataset]);
    if (o.kind === 'folder') M.list.filter(function (x) { return x.f && (SUITE_FIELDS.custom().folders || {})[x.f.field] === o.label; }).forEach(function (x) { add('holds', x); });
    if (o.kind === 'menuitem' && o.row.do) add('does', M.by['action:' + o.row.do]);
    if (o.kind === 'quickbtn' && o.row.behavior) add('does', M.by['action:' + o.row.behavior]);
    return L;
  }
  function reverse(M) {   /* the other half of every connection: what points here */
    M.out = {}; M.inn = {}; M.kids = {};
    M.list.forEach(function (o) { M.out[o.id] = out(M, o); });
    M.list.forEach(function (o) { M.out[o.id].forEach(function (l) { if (l.rel === 'inside') (M.kids[l.to] = M.kids[l.to] || []).push(o.id); else (M.inn[l.to] = M.inn[l.to] || []).push({ rel: l.rel, to: o.id }); }); });
  }
  function links(o) { var M = model(); return (M.out[o.id] || []).concat((M.inn[o.id] || []).map(function (l) { return { rel: 'used by (' + l.rel + ')', to: l.to }; })); }
  function dataOf(o) {
    var cols = schema(o.kind), row = o.row || {}, r = [];
    cols.forEach(function (c) { var v = row[c]; if (v !== undefined && v !== '' && v !== null) r.push([c, String(v)]); });
    return { cols: cols, set: r };
  }

  /* ---- the little chart of an object ---- */
  function svg(cls) { var s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 64 18'); s.setAttribute('width', 64); s.setAttribute('height', 18); s.setAttribute('class', 'mini omini ' + cls); return s; }
  function el(t, a, p) { var e = document.createElementNS(NS, t); Object.keys(a).forEach(function (k) { e.setAttribute(k, a[k]); }); p.appendChild(e); return e; }
  function minichart(o) {
    var M = model(), type = inherit(o.kind, 'mini'), n = (M.kids[o.id] || []).length, nl = (M.out[o.id] || []).length + (M.inn[o.id] || []).length;
    if (o.f && S.D[o.ds] && S.D[o.ds].length && o.f.field in S.D[o.ds][0]) { try { var m = SUITE_FIELDS.mini(o.f); m.classList.add('omini'); return m; } catch (e) { } }
    var s = svg('k-' + type), row = o.row || {}, v;
    if (type === 'steps') { var lv = String(row.levels || '').split('|').length; for (var i = 0; i < lv; i++) el('rect', { x: 2 + i * 14, y: 2 + i * 4, width: 12, height: 4, rx: 1 }, s); }
    else if (type === 'pair') { el('rect', { x: 2, y: 4, width: 18, height: 10, rx: 2 }, s); el('rect', { x: 44, y: 4, width: 18, height: 10, rx: 2 }, s); el('path', { d: 'M20,9 L44,9', class: 'ln' }, s); }
    else if (type === 'slider') { var lo = +row.min || 0, hi = +row.max || 1, p = (((+row.value) - lo) / ((hi - lo) || 1)); el('path', { d: 'M3,9 L61,9', class: 'ln' }, s); el('circle', { cx: 3 + 58 * Math.max(0, Math.min(1, isNaN(p) ? .5 : p)), cy: 9, r: 4 }, s); }
    else if (type === 'toggle') { var on = row.on === '1'; el('rect', { x: 20, y: 4, width: 24, height: 10, rx: 5, class: 'ln' }, s); el('circle', { cx: on ? 38 : 26, cy: 9, r: 4 }, s); }
    else if (type === 'stack') { for (var j = 0; j < Math.min(4, Math.max(1, n || nl)); j++) el('rect', { x: 2, y: 2 + j * 4, width: 20 + 10 * ((j * 7 + 3) % 5), height: 3, rx: 1 }, s); }
    else if (type === 'bars') { var w = o.kind === 'canvas' ? o.marks || 0 : nl; for (var b = 0; b < 8; b++) { var hh = 3 + ((b * 5 + (w % 7)) % 11); el('rect', { x: 2 + b * 7.5, y: 16 - hh, width: 5.5, height: hh }, s); } }
    else if (type === 'line') el('path', { d: 'M2,14 L14,9 L26,11 L38,5 L50,7 L62,3', class: 'ln' }, s);
    else if (type === 'view') { el('rect', { x: 2, y: 2, width: 60, height: 14, rx: 2, class: 'ln' }, s); for (var q = 0; q < 5; q++) el('rect', { x: 8 + q * 10, y: 14 - (3 + (q * 3) % 8), width: 6, height: 3 + (q * 3) % 8 }, s); }
    else if (type === 'slot') { el('rect', { x: 2, y: 4, width: 36, height: 10, rx: 2, class: 'ln' }, s); el('circle', { cx: 44, cy: 9, r: 4 }, s); }
    else if (type === 'shield') el('path', { d: 'M32,2 L42,5 L42,10 Q42,15 32,17 Q22,15 22,10 L22,5 Z', class: 'ln' }, s);
    else if (type === 'rows') { for (var r = 0; r < 4; r++) el('rect', { x: 2, y: 2 + r * 4, width: 60, height: 2.5, rx: 1 }, s); }
    else { el('circle', { cx: 32, cy: 9, r: 4 }, s); }
    var t = el('title', {}, s); t.textContent = o.kind + (nl ? ', ' + nl + ' connections' : ''); return s;
  }

  /* ---- the tab ---- */
  var open = {}, focusId = null;
  function onOf(o) { var t = K[o.kind] && K[o.kind].holder; return t && t.indexOf('shape:') === 0 ? t.slice(6) : t === 'data' || t === 'data:calc' ? 'field' : o.kind === 'folder' ? 'canvas' : null; }
  function ctxOf(o) {
    var c = {}; if (o.f) c.field = o.f.field; if (o.kind === 'param') c.p = o.row; if (o.kind === 'mfilter') c.mf = o.row; if (o.kind === 'relation') c.rel = o.row; if (o.kind === 'hier') c.hier = o.row; if (o.kind === 'shelf') c.slot = o.row.slot; if (o.kind === 'menu') c.menu = o.label; return c;
  }
  function row(parent, oid, depth, path) {
    var M = model(), o = M.by[oid]; if (!o) return null;
    var li = h('li', 'orow k-' + o.kind, null, parent); li.dataset.oid = oid; li.setAttribute('role', 'treeitem');
    var isOpen = !!open[oid + '@' + path], b = h('button', 'ohead', null, li); b.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    h('span', 'ocaret', isOpen ? '▾' : '▸', b); b.appendChild(minichart(o)); h('span', 'onm', o.label, b); h('span', 'okind', (K[o.kind] || {}).label || o.kind, b);
    var kids = M.kids[oid] || []; if (kids.length) h('span', 'on', String(kids.length), b).title = kids.length + ' inside';
    b.onclick = function () { open[oid + '@' + path] = !open[oid + '@' + path]; paint(); };
    b.addEventListener('contextmenu', function (e) { var on = onOf(o); if (!on || !AC) return; e.preventDefault(); AC.open(on, ctxOf(o), e.clientX, e.clientY); });
    if (isOpen) { inside(li, o, depth, path + ' > ' + oid); layers(li, o, depth, path + ' > ' + oid); }
    return li;
  }
  /* what sits inside it, grouped by kind; a big group stays folded until opened */
  function inside(li, o, depth, path) {
    var M = model(), kids = M.kids[o.id] || [], g = {}, order = []; if (!kids.length) return;
    kids.forEach(function (id) { var k = M.by[id].kind; if (!g[k]) { g[k] = []; order.push(k); } g[k].push(id); });
    var ul = h('ul', 'osub oinside', null, li);
    order.forEach(function (k) {
      var key = path + '#grp:' + k, on = open[key] === undefined ? g[k].length <= 8 : open[key], gl = h('li', 'orow ogroup', null, ul), b = h('button', 'ohead', null, gl);
      b.setAttribute('aria-expanded', on ? 'true' : 'false'); h('span', 'ocaret', on ? '▾' : '▸', b); h('span', 'onm', (K[k] || {}).label || k, b); h('span', 'on', String(g[k].length), b);
      b.onclick = function () { open[key] = !on; paint(); };
      if (on) { var u = h('ul', 'osub', null, gl); g[k].forEach(function (id) { row(u, id, depth + 1, path); }); }
    });
  }
  function layers(li, o, depth, path) {
    var M = model(), ul = h('ul', 'olayers', null, li), ch = chain(o.kind), ds = dataOf(o), L = links(o), acts = actionsOf(o.kind);
    function layer(name, title, n, body) {
      var key = path + '#' + name, on = !!open[key], l = h('li', 'olayer l-' + name, null, ul), b = h('button', 'olh', null, l); b.setAttribute('aria-expanded', on ? 'true' : 'false');
      h('span', 'ocaret', on ? '▾' : '▸', b); h('span', 'olt', title, b); h('span', 'on', String(n), b); b.onclick = function () { open[key] = !open[key]; paint(); };
      if (on) body(h('div', 'olbody', null, l));
    }
    layer('use', 'Use', 1, function (p) {
      h('p', 'hint', (inherit(o.kind, 'ui') || 'an object') + '.', p);
      h('p', 'ochain', 'Is a: ' + ch.slice().reverse().map(function (k) { return K[k].label; }).join(' › '), p);
    });
    layer('links', 'Connections', L.length, function (p) {
      if (!L.length) h('p', 'hint', 'Nothing points at it and it points at nothing yet.', p);
      var ol = h('ul', 'olinks', null, p);
      L.slice(0, 40).forEach(function (l) { if (depth > 3 || path.split(' > ').indexOf(l.to) >= 0) { h('li', 'olink', l.rel + ' · ' + (M.by[l.to] || {}).label, ol); return; } var w = h('li', 'olink', null, ol); h('span', 'orel', l.rel, w); var sub = h('ul', 'osub', null, w); row(sub, l.to, depth + 1, path); });
      if (L.length > 40) h('p', 'hint', '… and ' + (L.length - 40) + ' more', p);
    });
    layer('data', 'Data and schema', ds.cols.length, function (p) {
      var t = h('table', 'odata', null, p), have = {}; ds.set.forEach(function (x) { have[x[0]] = 1; var r = h('tr', null, null, t); h('th', null, x[0], r); h('td', null, x[1].length > 160 ? x[1].slice(0, 160) + '…' : x[1], r); });
      var rest = ds.cols.filter(function (c) { return !have[c]; }); if (rest.length) h('p', 'hint', 'In its schema, not set: ' + rest.join(', '), p);
    });
    layer('actions', 'Actions', acts.length, function (p) {
      if (!acts.length) h('p', 'hint', 'No behavior reaches this kind of object yet.', p);
      var gs = {}; acts.forEach(function (b) { (gs[b.group] = gs[b.group] || []).push(b); });
      Object.keys(gs).forEach(function (g) { h('div', 'cgroup', g, p); gs[g].forEach(function (b) { var d = h('div', 'oact', null, p); h('span', null, b.label.replace(/\{[^}]+\}/g, '…'), d); h('small', null, b.mode, d); }); });
      var on = onOf(o); if (on && AC) { var bt = h('button', 'oopen', 'Open its menu', p); bt.onclick = function (e) { var r = bt.getBoundingClientRect(); AC.open(on, ctxOf(o), r.left, r.bottom); }; }
    });
  }
  function kindRow(parent, kind, depth) {
    var M = model(), n = M.list.filter(function (o) { return o.kind === kind; }).length, k = K[kind], key = 'kind:' + kind, isOpen = !!open[key];
    var li = h('li', 'orow okind-row', null, parent), b = h('button', 'ohead', null, li); b.setAttribute('aria-expanded', isOpen ? 'true' : 'false'); li.dataset.kind = kind;
    h('span', 'ocaret', isOpen ? '▾' : '▸', b); h('span', 'onm', k.label, b); h('span', 'okind', n + ' here · ' + count(kind) + ' menu offers', b);
    b.onclick = function () { open[key] = !open[key]; paint(); };
    if (isOpen) { var ul = h('ul', 'olayers', null, li); h('p', 'hint', k.about + ' Schema: ' + (schema(kind).join(', ') || 'none') + '.', ul); (KIDS[kind] || []).forEach(function (c) { kindRow(ul, c, depth + 1); }); }
  }
  function paint() {
    var p = document.getElementById('pane-objects'); if (!p) return; var M = model(); p.innerHTML = '';
    h('p', 'hint', 'Everything in the tool is one kind of thing. Open any object to see its four layers: how it is used, what it connects to, its data and schema, its actions. Each connection is an object too: keep opening.', p);
    var sec = h('section', 'fsec', null, p); h('h4', null, M.title + ' and what sits in it', sec);
    var ul = h('ul', 'otree', null, sec); ul.setAttribute('role', 'tree');
    row(ul, 'dataset:' + M.ds, 0, '');
    var groups = [['Everything else in the tool', ['menu', 'quickbtn', 'qfilter', 'tcalc', 'user']]];
    groups.forEach(function (g) { var s2 = h('section', 'fsec', null, p); h('h4', null, g[0], s2); var u2 = h('ul', 'otree', null, s2); M.list.filter(function (o) { return g[1].indexOf(o.kind) >= 0 && (o.kind !== 'menuitem'); }).forEach(function (o) { row(u2, o.id, 0, ''); }); });
    var s3 = h('section', 'fsec', null, p); h('h4', null, 'The kinds: one tree', s3); var u3 = h('ul', 'otree okinds', null, s3); kindRow(u3, 'object', 0);
    if (focusId) { var t = p.querySelector('[data-oid="' + focusId.replace(/"/g, '\\"') + '"]'); if (t) { t.scrollIntoView({ block: 'center' }); t.classList.add('ofocus'); } focusId = null; }
  }
  /* reveal an object: open every parent and its layers, and show the tab */
  function reveal(oid, layer) {
    var M = model(), o = M.by[oid]; if (!o) return false; var p = [], x = o;
    while (x) { p.unshift(x.id); x = x.parent && M.by[x.parent]; }
    var path = ''; p.forEach(function (id, i) { open[id + '@' + path] = true; path += ' > ' + id; if (i === p.length - 1) open[path + '#' + (layer || 'links')] = true; else open[path + '#grp:' + M.by[p[i + 1]].kind] = true; });
    focusId = oid; A.openPanel(); A.setTab('objects'); return true;
  }
  /* which object does a right-click context mean */
  function ofCtx(c) {
    var M = model(), ds = st.ds;
    if (c.rel) return 'relation:' + c.rel.id; if (c.p) return 'param:' + ds + '/' + c.p.id; if (c.mf) return 'mfilter:' + ds + '/' + c.mf.id; if (c.hier) return 'hier:' + ds + '/' + (c.hier.hierarchy || c.hier.id);
    if (c.slot) return 'shelf:' + st.viz + '/' + c.slot; if (c.menu) return 'menu:' + c.menu;
    if (c.field) { var o = find(M, 'field', c.field); if (o) return o.id; }
    if (c.info && c.info.say) { var m = M.list.filter(function (x) { return x.kind === 'mark' && x.label === c.info.say; })[0]; if (m) return m.id; }
    return 'canvas:' + st.viz;
  }
  function nameOf(c) { var o = model().by[ofCtx(c)]; return o ? o.label : 'this'; }
  AC.DO.objtree = function (c) { reveal(ofCtx(c)); };
  var oldFill = AC.fill;
  if (oldFill) AC.fill = function (t, c) { return oldFill(t, c).replace('{o}', nameOf(c)); };
  window.SUITE_OBJ = { kinds: K, chain: chain, schema: schema, under: under, actionsOf: actionsOf, tokensOf: tokensOf, model: model, links: links, dataOf: dataOf, ofCtx: ofCtx, nameOf: nameOf, reveal: reveal, paint: paint, afterPaint: function () { if (st.tab === 'objects') paint(); }, inherit: inherit, count: count, state: open };
})();
