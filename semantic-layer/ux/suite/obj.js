/* One object row type (fork/suite-objects, exploratory). Every piece of the suite is an object: an id, a kind, a parent (what it
   sits inside) and links (what it is connected to). build.py writes the objects the rows hold (R.objects: datasets, fields, calcs,
   relations, hierarchies and their levels, the kernel's model...); live() adds the ones the page holds in its state (the open sheet,
   its view, shelves, marks, filters and added lines, the dashboard and its tiles, the board's pieces, and the model objects the
   person made in this browser). Behaviors attach to kinds (rows/attach.csv); an object's list is its kind's own, plus every kind it
   is a kind of (kinds.csv is_a), plus what its containers reach down with, plus what the objects it carries bring along.
   holders() works out the old holders.csv from the same two tables, and actions.js builds its menus from it.
   SUITE_OBJ: get(id), children(id), ancestors(id), links(id), behaviors(id), holders(), panel() and the Objects tab. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, K = {}, NS = 'http://www.w3.org/2000/svg';
  (R.kinds || []).forEach(function (k) { K[k.kind] = k; });
  var A = function () { return window.SUITE_APP; };
  var split = function (s) { return String(s || '').split('|').filter(Boolean); };
  function chain(k) { var out = []; while (k && out.indexOf(k) < 0) { out.push(k); k = K[k] ? K[k].is_a : ''; } return out; }
  function nestedKinds(k, seen) { seen = seen || {}; split(K[k] && K[k].nests).forEach(function (c) { if (!seen[c]) { seen[c] = 1; nestedKinds(c, seen); } }); return seen; }
  function takes(k, w) { return split(K[k] && K[k].takes).indexOf(w) >= 0; }
  function hstr(k) { return split(K[k] && K[k].holder); }

  /* the old holders.csv, worked out: the same rule as objects.py holders() */
  var HOLDERS = null;
  function derive(kinds, attach) {   /* pure: any kinds and attach rows (the checks feed it broken ones) */
    var K0 = {}; kinds.forEach(function (k) { K0[k.kind] = k; });
    var sp = function (k, c) { return split(K0[k] && K0[k][c]); };
    var ch = function (k) { var o = []; while (k && o.indexOf(k) < 0) { o.push(k); k = K0[k] ? K0[k].is_a : ''; } return o; };
    var nest = function (k, seen) { seen = seen || {}; sp(k, 'nests').forEach(function (c) { if (!seen[c]) { seen[c] = 1; nest(c, seen); } }); return seen; };
    var out = [], seen = {};
    attach.forEach(function (a) {
      var hs = sp(a.kind, 'holder').slice();
      Object.keys(K0).forEach(function (k2) { if (k2 !== a.kind && ch(k2).indexOf(a.kind) >= 0 && sp(k2, 'takes').indexOf('isa') >= 0) hs = hs.concat(sp(k2, 'holder')); });
      if (a.reach === 'down') Object.keys(nest(a.kind)).sort().forEach(function (k3) { if (sp(k3, 'takes').indexOf('container') >= 0) hs = hs.concat(sp(k3, 'holder')); });
      hs.forEach(function (h) { var key = a.behavior + '\u0001' + h; if (!seen[key]) { seen[key] = 1; out.push({ behavior: a.behavior, holder: h }); } });
    });
    return out;
  }
  function holders() { return HOLDERS || (HOLDERS = derive(R.kinds || [], R.attach || [])); }

  /* ---- the objects ---- */
  var STATIC = R.objects || [], SIDX = {};
  STATIC.forEach(function (o) { SIDX[o.id] = o; });
  var mk = function (id, kind, parent, label, links, extra) { return Object.assign({ id: id, kind: kind, parent: parent, label: label, links: links || [], data_ref: '', schema_ref: '', src: 'live', about: '' }, extra || {}); };
  function live() {
    var a = A(), out = []; if (!a || !a.st) return out;
    var st = a.st, ds = st.ds, sh = 'sheet:current', v = S.byId('viz', st.viz) || { title: st.viz };
    out.push(mk(sh, 'sheet', 'dataset:' + ds, (st.ext && st.ext.sname) || v.title, [['shows', 'viz:' + st.viz]], { src: 'st (undo, the address, saved views)' }));
    out.push(mk('view:current', 'view', sh, v.title + ' (the canvas)', [['drawn by', 'viz:' + st.viz]], { src: 'st.viz' }));
    Object.keys(st.enc || {}).forEach(function (slot) {
      var fs = String(st.enc[slot] || '').split(',').filter(function (f) { return f && f !== '-'; });
      out.push(mk('shelf:current.' + slot, 'shelf', sh, slot, fs.map(function (f) { return ['carries', fobj(ds, f)]; }), { src: 'st.enc' }));
    });
    [].slice.call(document.querySelectorAll('#view .mk')).slice(0, 40).forEach(function (n, i) {
      var info = n.__info || {}, fs = [info.filt && info.filt[0], info.m].filter(function (f, j, all) { return f && S.fieldOf(ds, f) && all.indexOf(f) === j; });
      out.push(mk('mark:current.' + i, 'mark', 'view:current', info.say || 'mark ' + i, fs.map(function (f) { return ['carries', fobj(ds, f)]; }), { src: 'drawn' }));
    });
    (st.filters || []).forEach(function (f, i) { var fld = f.field || f[0]; out.push(mk('filter:current.' + i, 'filter', sh, 'Filter on ' + fld, fld ? [['carries', fobj(ds, fld)]] : [], { src: 'st.filters' })); });
    var ov = st.ext && st.ext.ov && st.ext.ov.viz === st.viz ? st.ext.ov.list : [];
    ov.forEach(function (o, i) { out.push(mk('overlay:current.' + i, K[o.t === 'smooth' || o.t === 'cluster' ? o.t : 'overlay'] ? (o.t === 'smooth' || o.t === 'cluster' ? o.t : 'overlay') : 'overlay', 'view:current', o.t, [], { src: 'st.ext.ov' })); });
    var dash = st.ext && st.ext.dash;
    if (dash && dash.sheets && dash.sheets.length) {
      out.push(mk('dashboard:current', 'dashboard', 'model:suite', 'Dashboard (' + dash.sheets.length + ' sheets)', [], { src: 'st.ext.dash' }));
      dash.sheets.forEach(function (s, i) { out.push(mk('tile:' + i, 'tile', 'dashboard:current', s.name || ((S.byId('viz', s.viz) || {}).title + ' · ' + s.ds), [['of', 'dataset:' + s.ds], ['shows', 'viz:' + s.viz]], { src: 'st.ext.dash.sheets' })); });
    }
    var bd = st.ext && st.ext.board;
    if (bd && bd.pieces && Object.keys(bd.pieces).length) {
      out.push(mk('board:current', 'board', 'model:suite', 'The board', [], { src: 'st.ext.board' }));
      Object.keys(bd.pieces).forEach(function (k) { var p = bd.pieces[k]; out.push(mk('piece:' + k, 'piece', p.parent ? 'piece:' + p.parent : 'board:current', p.title || k, p.field ? [['stands for', fobj(ds, p.field)]] : [], { src: 'st.ext.board.pieces' })); });
      (bd.lines || []).forEach(function (l) { out.push(mk('wire:' + l.id, 'wire', 'board:current', l.id, [['from', 'piece:' + l.a], ['to', 'piece:' + l.b]], { src: 'st.ext.board.lines' })); });
    }
    /* the model objects the person made in this browser (semantic.js keeps them in the same rows, in localStorage) */
    if (window.SUITE_SEM) {
      [['calcs', 'calc'], ['sets', 'set'], ['bins', 'bin'], ['params', 'param'], ['model_filters', 'mfilter']].forEach(function (t) {
        SUITE_SEM.model(t[0], ds).forEach(function (r) { var id = t[1] + ':' + ds + '.' + r.id; if (!SIDX[id]) out.push(mk(id, t[1], r.field ? fobj(ds, r.field) : 'dataset:' + ds, r.label, [], { src: 'yours (this browser)', about: r.about || '' })); });
      });
      SUITE_SEM.model('hierarchies', ds).forEach(function (r) { var id = 'hierarchy:' + ds + '.' + r.hierarchy; if (SIDX[id]) return; out.push(mk(id, 'hierarchy', 'dataset:' + ds, r.label, [], { src: 'yours (this browser)' })); split(r.levels).forEach(function (lv, i) { out.push(mk(id.replace('hierarchy:', 'level:') + '.' + (i + 1), 'level', id, lv, [['uses', fobj(ds, lv)]], { src: 'yours (this browser)' })); }); });
    }
    return out;
  }
  function fobj(ds, f) { var c = 'calc:' + ds + '.' + f; return SIDX[c] ? c : ['bin', 'set', 'group'].map(function (k) { return k + ':' + ds + '.' + f; }).filter(function (x) { return SIDX[x]; })[0] || 'field:' + ds + '.' + f; }

  var IDX = null, KIDS = null, BACK = null, stamp = 0;
  function index() {
    if (IDX && stamp === (A() && A().st ? JSON.stringify([A().st.ds, A().st.viz, A().st.enc, A().st.filters, A().st.ext, document.querySelectorAll('#view .mk').length]) : '')) return;
    stamp = A() && A().st ? JSON.stringify([A().st.ds, A().st.viz, A().st.enc, A().st.filters, A().st.ext, document.querySelectorAll('#view .mk').length]) : '';
    IDX = Object.assign({}, SIDX); KIDS = {}; BACK = {};
    live().forEach(function (o) { IDX[o.id] = o; });
    Object.keys(IDX).forEach(function (id) { var o = IDX[id]; (KIDS[o.parent] = KIDS[o.parent] || []).push(o); o.links.forEach(function (l) { (BACK[l[1]] = BACK[l[1]] || []).push([l[0], id]); }); });
  }
  function get(id) { index(); return IDX[id] || null; }
  function children(id) { index(); return KIDS[id] || []; }
  function ancestors(id) { index(); var out = [], o = IDX[id], guard = 0; while (o && o.parent && guard++ < 50) { o = IDX[o.parent]; if (o) out.push(o); } return out; }
  function links(id) { index(); var o = IDX[id]; return { out: o ? o.links : [], into: BACK[id] || [] }; }
  /* an object's behaviors, each with where it comes from: its kind, a kind it is a kind of, a container reaching down, or an object it carries */
  function kindList(kind, via) {
    var ch = chain(kind), out = [];
    (R.attach || []).forEach(function (a) { var i = ch.indexOf(a.kind); if (i === 0) out.push({ behavior: a.behavior, via: via || 'own (' + kind + ')' }); else if (i > 0) out.push({ behavior: a.behavior, via: (via ? via + ', ' : '') + 'is-a ' + a.kind }); });
    return out;
  }
  function behaviors(id) {
    var o = get(id); if (!o) return [];
    var out = kindList(o.kind), ch = chain(o.kind);
    if (ch.some(function (k) { return takes(k, 'container'); })) ancestors(id).forEach(function (an) {
      var ach = chain(an.kind);
      (R.attach || []).forEach(function (a) { if (a.reach === 'down' && ach.indexOf(a.kind) >= 0 && ch.some(function (k) { return nestedKinds(a.kind)[k]; })) out.push({ behavior: a.behavior, via: 'inside ' + an.id + ' (' + a.kind + ' reaches down)' }); });
    });
    o.links.forEach(function (l) { if (l[0] !== 'carries') return; var x = get(l[1]); if (x) kindList(x.kind, 'carries ' + x.id).forEach(function (b) { out.push(b); }); });
    var seen = {}; return out.filter(function (b) { if (seen[b.behavior + b.via]) return false; seen[b.behavior + b.via] = 1; return true; });
  }

  /* ---- drawing the nesting: each object with its tiny graph (parent above, children below, links to the side) ---- */
  var GLY = { model: '◎', source: '⛁', table: '▤', dataset: '▦', field: '#', calc: 'ƒ', bin: '▥', group: '❏', bucket: '◫', set: '◐', param: '⊿', hierarchy: '⋔', level: '↳', relation: '⇄', context: '⇢', role: '⚑', rule: '§', user: '☺', mfilter: '⏷', alias: '“', note: '✎', hold: '⚠', viz: '◔', shelf: '▭', function: 'λ', menu: '☰', item: '·', sheet: '▣', view: '▢', mark: '●', filter: '⏷', overlay: '〰', smooth: '〰', cluster: '⁂', dashboard: '▦', tile: '▫', board: '⌗', piece: '▢', wire: '╱' };
  function tiny(o) {
    var kids = children(o.id), lk = links(o.id), sv = document.createElementNS(NS, 'svg'); sv.setAttribute('viewBox', '0 0 64 22'); sv.setAttribute('class', 'objtiny'); sv.setAttribute('aria-hidden', 'true');
    var el = function (n, a) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); sv.appendChild(e); return e; };
    if (o.parent) { el('line', { x1: 14, y1: 2, x2: 14, y2: 9, class: 'up' }); el('circle', { cx: 14, cy: 2, r: 1.6, class: 'par' }); }
    kids.slice(0, 6).forEach(function (k, i) { var x = 6 + i * 3.4; el('line', { x1: 14, y1: 11, x2: x, y2: 19, class: 'down' }); el('circle', { cx: x, cy: 19.5, r: 1.4, class: 'kid' }); });
    var nl = lk.out.length + lk.into.length;
    for (var i = 0; i < Math.min(5, nl); i++) { var y = 3 + i * 4; el('line', { x1: 16, y1: 11, x2: 46, y2: y, class: 'lk' + (i < lk.out.length ? '' : ' in') }); el('rect', { x: 45, y: y - 1.4, width: 2.8, height: 2.8, class: 'lkd' }); }
    el('circle', { cx: 14, cy: 11, r: 3.2, class: 'me k-' + o.kind });
    if (nl > 5 || kids.length > 6) el('text', { x: 50, y: 20, class: 'more' }).textContent = '+' + Math.max(nl - 5, 0, kids.length - 6);
    return sv;
  }
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  var OPEN = {};
  /* the same menus: right-click an object opens the menu of what it stands for on the page */
  function menuFor(o, x, y) {
    var AC = window.SUITE_ACTIONS, ds = A().st.ds, fk = o.id.split(':')[1] || '';
    if (/^(field|calc|bin|group|set)$/.test(o.kind) && fk.split('.')[0] === ds) return AC.open('field', { field: fk.slice(ds.length + 1) }, x, y);
    if (o.kind === 'view' || o.kind === 'sheet') return AC.open('canvas', {}, x, y);
    if (o.kind === 'shelf' && o.id.indexOf('shelf:current.') === 0) return AC.open('shelf', { slot: o.label, shelf: document.querySelector('.shelf[data-slot="' + o.label + '"]') }, x, y);
    if (o.kind === 'relation') { var r = (R.relations || []).filter(function (q) { return 'relation:' + q.id === o.id; })[0]; if (r) return AC.open('relation', { rel: r, title: 'Relationship: ' + o.label, data: [] }, x, y); }
    if (o.kind === 'menu') return AC.open('menu', { menu: o.label }, x, y);
    A().toast('A ' + o.kind + ': its behaviors are listed under it (no menu of its own on the page yet)');
  }
  function node(host, o, depth, maxDepth) {
    var li = h('li', 'objli', null, host), row = h('div', 'objnode k-' + o.kind, null, li), kids = children(o.id);
    row.dataset.id = o.id; row.tabIndex = 0; row.setAttribute('role', 'treeitem');
    var open = o.id in OPEN ? OPEN[o.id] : depth < maxDepth; row.setAttribute('aria-expanded', kids.length ? String(open) : 'false');
    h('span', 'otw', kids.length ? (open ? '▾' : '▸') : ' ', row); h('span', 'og', GLY[o.kind] || '◇', row); h('span', 'ol', o.label, row); h('span', 'ok', o.kind + (kids.length ? ' · ' + kids.length : ''), row);
    row.appendChild(tiny(o)); row.title = o.id + (o.about ? '\n' + o.about : '');
    var tog = function () { OPEN[o.id] = !open; draw(); }, detail = function () { var d = li.querySelector(':scope > .objcard'); if (d) { d.remove(); return; } li.insertBefore(card(o), li.children[1] || null); };
    row.addEventListener('click', function (e) { if (e.target.classList.contains('otw') && kids.length) tog(); else detail(); });
    row.addEventListener('dblclick', function () { if (kids.length) tog(); });
    row.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight' && kids.length && !open) tog(); else if (e.key === 'ArrowLeft' && open) tog(); else if (e.key === 'Enter') detail(); });
    row.addEventListener('contextmenu', function (e) { e.preventDefault(); menuFor(o, e.clientX, e.clientY); });
    if (open && kids.length) { var ul = h('ul', 'objul', null, li); ul.setAttribute('role', 'group'); kids.slice(0, 80).forEach(function (k) { node(ul, k, depth + 1, maxDepth); }); if (kids.length > 80) h('li', 'hint', (kids.length - 80) + ' more', ul); }
  }
  function card(o) {
    var c = document.createElement('div'); c.className = 'objcard';
    h('div', 'ocrumb', ancestors(o.id).reverse().map(function (a) { return a.label; }).concat([o.label]).join(' › '), c);
    var dl = h('dl', null, null, c), row = function (k, v) { if (!v) return; h('dt', null, k, dl); h('dd', null, v, dl); };
    row('Kind', chain(o.kind).join(' → ')); row('From', o.src); row('Schema', o.schema_ref); row('Data', o.data_ref); row('About', o.about);
    var lk = links(o.id); if (lk.out.length || lk.into.length) { var ul = h('ul', 'olinks', null, c); lk.out.forEach(function (l) { h('li', null, l[0] + ' → ' + ((get(l[1]) || {}).label || l[1]), ul); }); lk.into.slice(0, 12).forEach(function (l) { h('li', 'in', ((get(l[1]) || {}).label || l[1]) + ' → ' + l[0] + ' this', ul); }); }
    var bs = behaviors(o.id), byVia = {}; bs.forEach(function (b) { (byVia[b.via] = byVia[b.via] || []).push(b.behavior); });
    var bx = h('div', 'obehs', null, c); h('b', null, bs.length + ' behaviors', bx);
    Object.keys(byVia).forEach(function (v) { var p = h('p', null, null, bx); h('i', null, v + ': ', p); p.appendChild(document.createTextNode(byVia[v].map(function (id) { var b = (R.behaviors || []).filter(function (x) { return x.id === id; })[0]; return b ? b.label.replace(/\{\w+\}/g, '…') : id; }).join(' · '))); });
    return c;
  }
  var host = null, root = 'model:suite';
  function draw() {
    if (!host) return; host.innerHTML = '';
    var ds = A().st.ds, me = 'dataset:' + ds, path = ancestors(me).map(function (a) { return a.id; });
    path.concat([me, 'sheet:current', 'view:current']).forEach(function (id) { if (!(id in OPEN)) OPEN[id] = true; });
    var n = Object.keys(IDX).length, kinds = {}; Object.keys(IDX).forEach(function (id) { kinds[IDX[id].kind] = 1; });
    h('p', 'hint', 'Every piece of the suite is one kind of object: an id, a kind, what it sits inside and what it links to. ' + n + ' objects of ' + Object.keys(kinds).length + ' kinds. Each line’s tiny graph: its parent above, what sits inside it below, its links to the side. Click for its kind, links and behaviors (and where each comes from); right-click for its menu.', host);
    var ul = h('ul', 'objtree', null, host); ul.setAttribute('role', 'tree'); node(ul, get(root), 0, 1);
  }
  /* the Fields pane and the Source tab draw the nesting too: a chip says what it sits inside; the Source tab lists what sits inside the dataset */
  function panel(fl, sp, op) {
    index(); var ds = A().st.ds;
    [].slice.call(fl.querySelectorAll('.chip[data-field]')).forEach(function (c) {
      var o = get(fobj(ds, c.dataset.field)); if (!o) return; c.dataset.obj = o.id; var p = get(o.parent);
      if (p && p.kind !== 'dataset') { c.dataset.in = p.label; c.title = (c.title ? c.title + '\n' : '') + 'Sits inside ' + p.label + ' (' + p.kind + ')'; c.classList.add('nested'); }
    });
    if (sp) {
      var w = h('section', 'sobjects', null, sp), me = get('dataset:' + ds); h('h4', null, 'Inside this dataset', w);
      if (me) { h('p', 'hint ocrumb', ancestors(me.id).reverse().map(function (a) { return a.label; }).concat([me.label]).join(' › '), w); var ul = h('ul', 'objtree', null, w); children(me.id).filter(function (k) { return k.kind !== 'field' || children(k.id).length; }).slice(0, 40).forEach(function (k) { node(ul, k, 1, 2); }); }
    }
    if (op) { host = op; draw(); }
  }
  window.SUITE_OBJ = { get: get, children: children, ancestors: ancestors, links: links, behaviors: behaviors, holders: holders, derive: derive, chain: chain, live: live, panel: panel, draw: draw, all: function () { index(); return IDX; } };
})();
