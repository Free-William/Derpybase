/* The objects view (objects-spec fork): every object of the suite on one screen, each with its own little graph.
   One foundation, shown as it is: an object is an entity with rows; the rings around it are what it sits in (the
   nesting doll), the dot row under it is what sits in it, the lines out are what it points at, the lines in are what
   points at it, and the strip at the bottom is its kind chain with the behaviours each kind brings (a fractal: click
   any neighbour, a kind or a relationship and it opens the same way). Everything drawn here is read from rows:
   SUITE_OBJ.X (what ships, through the kernel's gate), the page's own state (ofState) and a person's own rows.
   Opened from Data › Every object… and the canvas's right-click list (behavior objects). */
(function () {
  'use strict';
  var O = window.SUITE_OBJ, A = function () { return window.SUITE_APP; }, NS = 'http://www.w3.org/2000/svg';
  if (!O) return;
  var REL_COL = { in: '#888', on: '#c2410c', isa: '#7c3aed', reads: '#0f8a5f', mentions: '#0f8a5f', level: '#0e7490', runs: '#be185d', uses_field: '#2a5bd7', of_dataset: '#2a5bd7', of_viz: '#2a5bd7' };
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function s(tag, at, parent, text) { var e = document.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }

  /* the page's own objects: live state, and the person's rows (semantic.js keeps them under suite.custom.<ds>) */
  function live() {
    var rows = [], st = A() && A().st;
    if (st) rows = rows.concat(O.ofState(st).map(function (r) { return [r[0], r[1], r[2], 'sp']; }));
    /* the person's rows as the gate left them (semantic.js reads them back through SUITE_OBJ.gate and sets aside what fails):
       the Objects view never shows a row the suite itself would not draw (Antigravity AG2-06) */
    var M = {}; try { M = window.SUITE_SEM && SUITE_SEM.saved ? SUITE_SEM.saved() : {}; } catch (e) { M = {}; }
    Object.keys(M).forEach(function (t) { if (Array.isArray(M[t])) M[t].forEach(function (r) { if (Array.isArray(r) && typeof r[0] === 'string') rows.push([r[0], r[1], r[2], 'sp']); }); });
    return rows;
  }
  /* a page can hand over its own live rows (Groovy's studio gives the song as it stands, edits included) */
  var HOST = null;
  function index() { return HOST && HOST.rows ? O.Index(HOST.rows(), O.X) : O.Index(live().concat(O.X.rows), O.X); }

  /* one object's little graph: rings for its containers, dots for its contents, lines out and in, its kind chain */
  function tiny(I, e, w, hgt, big) {
    var g = O.graph(e, I), sv = s('svg', { viewBox: '0 0 ' + w + ' ' + hgt, width: w, height: hgt, 'class': 'otiny', role: 'img' }), lab = function (x) { return O.label(x, I); };
    s('title', {}, sv, lab(e) + ': in ' + (g.up.length ? g.up.map(lab).join(' › ') : 'nothing') + '; holds ' + g.down.length + '; points at ' + g.out.length + '; pointed at by ' + g.into.length);
    var cx = w / 2, cy = hgt * 0.44, depth = Math.min(g.up.length, 4);
    for (var i = depth; i >= 1; i--) {   /* the nesting doll: one ring per container, the outermost biggest */
      var rw = 26 + i * (big ? 34 : 15), rh = 16 + i * (big ? 22 : 9);
      s('rect', { x: cx - rw / 2, y: cy - rh / 2, width: rw, height: rh, rx: 6, 'class': 'oring', 'data-up': g.up[i - 1] }, sv);
      if (big) s('text', { x: cx - rw / 2 + 4, y: cy - rh / 2 + 10, 'class': 'oringt' }, sv, lab(g.up[i - 1]));
    }
    var outs = g.out.slice(0, big ? 14 : 7), ins = g.into.slice(0, big ? 14 : 7);
    outs.forEach(function (o, i) {
      var y = 8 + i * ((hgt * 0.8) / Math.max(1, outs.length)), x2 = w - 8;
      s('line', { x1: cx + 10, y1: cy, x2: x2, y2: y, stroke: REL_COL[o.rel] || '#2a5bd7', 'stroke-dasharray': o.origin === 'inferred' ? '3 2' : '', 'class': 'oedge' }, sv);
      var d = s('circle', { cx: x2, cy: y, r: big ? 4 : 2.5, fill: REL_COL[o.rel] || '#2a5bd7', 'class': 'onb', 'data-go': o.to }, sv); s('title', {}, d, o.rel + ' → ' + o.to + (o.origin === 'inferred' ? ' (inferred, ' + o.approval + ')' : ''));
      if (big) s('text', { x: x2 - 6, y: y - 3, 'text-anchor': 'end', 'class': 'oet' }, sv, o.rel + ' ' + lab(o.to));
    });
    ins.forEach(function (o, i) {
      var y = 8 + i * ((hgt * 0.8) / Math.max(1, ins.length));
      s('line', { x1: 8, y1: y, x2: cx - 10, y2: cy, stroke: REL_COL[o.rel] || '#999', 'class': 'oedge in' }, sv);
      var d = s('circle', { cx: 8, cy: y, r: big ? 4 : 2.5, fill: '#999', 'class': 'onb', 'data-go': o.from }, sv); s('title', {}, d, o.from + ' ' + o.rel + ' → this');
      if (big) s('text', { x: 14, y: y - 3, 'class': 'oet' }, sv, lab(o.from) + ' ' + o.rel);
    });
    var downs = g.down.slice(0, big ? 24 : 12);
    downs.forEach(function (c, i) { var d = s('circle', { cx: cx - (downs.length - 1) * 3.5 + i * 7, cy: hgt - 10, r: 2.5, 'class': 'odown onb', 'data-go': c }, sv); s('title', {}, d, 'holds ' + c); });
    if (g.down.length) s('line', { x1: cx, y1: cy + 8, x2: cx, y2: hgt - 14, 'class': 'oedge' }, sv);
    s('circle', { cx: cx, cy: cy, r: big ? 12 : 8, 'class': 'ome' }, sv);
    s('text', { x: cx, y: cy + 4, 'text-anchor': 'middle', 'class': 'omeg' }, sv, O.glyph(e));
    return sv;
  }

  function open(pick) {
    var old = document.getElementById('objdlg'); if (old) old.remove();
    var prevFocus = document.activeElement;
    var I = index(), lab = function (e) { return O.label(e, I); }, ov = h('div', 'dlg' + (HOST ? ' hosted' : ''), null, document.body); ov.id = 'objdlg'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Every object');
    function goLink(text, parent, fn, title) { var a = h('a', 'ogo', text, parent); a.href = '#'; if (title) a.title = title; a.onclick = function (ev) { ev.preventDefault(); fn(); }; return a; }
    var box = h('div', 'dbox wide objbox', null, ov), hd = h('div', 'dhd', null, box);
    var rc = O.receipt || {};
    h('b', null, 'Every object, one foundation', hd);
    h('small', 'osub', ' ' + I.order.length + ' objects · ' + I.rows.length + ' rows · one shape: entity, attr, value, origin · kernel: ' + (rc.objects || '?') + ', gate refusals ' + ((rc.gate || []).length), hd);
    var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Close');
    var body = h('div', 'obody', null, box), side = h('div', 'okinds', null, body), main = h('div', 'omain', null, body), detail = h('div', 'odetail', null, body);
    var find = h('input', 'ofind', null, main); find.placeholder = 'Find an object (name, id or kind)'; find.setAttribute('aria-label', 'Find an object');
    var grid = h('div', 'ogrid', null, main), more = h('button', 'omore', 'More', main);
    var state = { kind: null, q: '', n: 60 };
    function onDocKey(e) {
      if (!ov.isConnected) { document.removeEventListener('keydown', onDocKey, true); return; }
      if (e.key === 'Escape') { e.stopPropagation(); close(); return; }
      if (e.key === 'Tab') {
        var fs = [].slice.call(ov.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),[tabindex]:not([tabindex="-1"])')).filter(function (n) { return n.offsetParent !== null; });
        if (!fs.length) return;
        var first = fs[0], last = fs[fs.length - 1];
        if (e.shiftKey && (document.activeElement === first || !ov.contains(document.activeElement))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && (document.activeElement === last || !ov.contains(document.activeElement))) { e.preventDefault(); first.focus(); }
      }
    }
    function close() { document.removeEventListener('keydown', onDocKey, true); ov.remove(); if (prevFocus && prevFocus.isConnected && prevFocus.focus) try { prevFocus.focus(); } catch (e) { } }
    x.onclick = close; ov.addEventListener('pointerdown', function (e) { if (e.target === ov) close(); }); document.addEventListener('keydown', onDocKey, true);
    /* the kinds as a tree by isa, each with how many objects it has (its own and its children's) */
    var count = {}; I.order.forEach(function (e) { var k = O.kindOf(e); [k].concat(O.ancestors(k)).forEach(function (kk) { count[kk] = (count[kk] || 0) + 1; }); });
    function kindNode(k, parent, depth) {
      var b = h('button', 'okind' + (state.kind === k ? ' on' : ''), null, parent); b.style.paddingLeft = (6 + depth * 12) + 'px'; b.dataset.kind = k;
      h('span', 'og', O.X.one(k, 'glyph') || '·', b); h('span', null, ' ' + (O.X.one(k, 'label') || k.slice(5)), b); h('small', null, ' ' + (count[k] || 0), b);
      b.title = (O.X.one(k, 'about') || '') + ' · behaviours: ' + O.behaviors(k).length + ' (' + O.behaviors(k).filter(function (x) { return x.origin === 'inherited'; }).length + ' inherited)';
      b.onclick = function () { state.kind = state.kind === k ? null : k; state.n = 60; side.querySelectorAll('.okind').forEach(function (z) { z.classList.toggle('on', z.dataset.kind === state.kind); }); draw(); };
      O.children(k).forEach(function (c) { kindNode(c, parent, depth + 1); });
    }
    O.X.order.filter(function (k) { return k.indexOf('kind:') === 0 && !O.parents(k).length && (count[k] || O.children(k).length); }).forEach(function (k) { kindNode(k, side, 0); });
    function list() {
      var q = state.q.toLowerCase(), ds = A() ? 'dataset:' + A().st.ds : '';
      var mine = function (e) { return e === ds || O.chain(e, I).indexOf(ds) >= 0 ? 0 : e.indexOf('canvas:') === 0 || O.chain(e, I).indexOf('canvas:view') >= 0 ? 1 : /^(kind|term|rel|spinoff|recipe|pack):/.test(e) ? 3 : 2; };   /* the pack's own machinery (kinds, dictionary, spin-offs) last */   /* this dataset's objects first, then the page's, then the rest */
      return I.order.slice().sort(function (a, b) { return mine(a) - mine(b); }).filter(function (e) {
        if (state.kind) { var k = O.kindOf(e); if (k !== state.kind && O.ancestors(k).indexOf(state.kind) < 0) return false; }
        return !q || e.toLowerCase().indexOf(q) >= 0 || String(lab(e)).toLowerCase().indexOf(q) >= 0 || O.kindOf(e).indexOf(q) >= 0;
      });
    }
    function draw() {
      grid.innerHTML = ''; var all = list();
      all.slice(0, state.n).forEach(function (e) {
        var c = h('button', 'ocard', null, grid); c.dataset.e = e; c.title = e;
        var top = h('div', 'otop', null, c); h('span', 'og', O.glyph(e), top); h('b', null, String(lab(e)).slice(0, 40), top);
        c.appendChild(tiny(I, e, 150, 74, false));
        var k = O.kindOf(e), kinds = [k].concat(O.ancestors(k));
        h('small', 'ochain', kinds.map(function (kk) { return kk.slice(5); }).join(' ⊂ '), c);
        var oa = {}; (I.by[e] || []).forEach(function (r) { var o = O.originOf(r); oa[o.origin + (o.approval === 'proposed' ? ' (proposed)' : '')] = (oa[o.origin + (o.approval === 'proposed' ? ' (proposed)' : '')] || 0) + 1; });
        h('small', 'oorig', Object.keys(oa).map(function (k2) { return oa[k2] + ' ' + k2; }).join(' · '), c);
        c.onclick = function () { show(e); };
      });
      more.style.display = all.length > state.n ? '' : 'none'; more.textContent = 'More (' + (all.length - state.n) + ' not shown)';
    }
    more.onclick = function () { state.n += 120; draw(); };
    find.oninput = function () { state.q = find.value; state.n = 60; draw(); };
    /* named connections (Codex PR 404's follow, as rows): every relationship by its name, both ways, each one a
       door to the objects behind it; the trail keeps where you walked from, so exploring never loses its way back */
    var trail = [];
    function meaningOf(n) {
      if (I.rel[n] !== undefined) return O.X.one('rel:' + n, 'meaning');
      return (I.inv[n] || []).map(function (r) { return 'read backwards: ' + O.X.one('rel:' + r, 'meaning') + ' (rel:' + r + ')'; }).join('; ');
    }
    function walk(e) {
      var names = I.names(e), keys = Object.keys(names).sort(function (a, b) { return names[b] - names[a]; });
      if (trail.length > 1) {
        var tp = h('p', 'otrail', 'You walked: ', detail);
        trail.slice(-6).forEach(function (t, i, a) { if (i) h('span', null, ' → ', tp); if (i === a.length - 1) { var cur = h('span', 'ogo here', lab(t), tp); cur.title = t; } else goLink(lab(t), tp, function () { trail = trail.slice(0, trail.lastIndexOf(t)); show(t); }, t); });
      }
      if (!keys.length) return;
      h('h4', null, 'Its connections by name (' + keys.length + '): open one to follow it', detail);
      var row = h('div', 'oconn', null, detail), list = h('div', 'olinks oconnlist', null, detail);
      keys.forEach(function (n) {
        var b = h('button', 'oconnb', n + ' ' + names[n], row); b.dataset.conn = n; b.title = meaningOf(n);
        b.onclick = function () {
          var on = b.classList.toggle('on'); row.querySelectorAll('.oconnb').forEach(function (z) { if (z !== b) z.classList.remove('on'); }); list.innerHTML = '';
          if (!on) return;
          var ts = I.follow(e, n); ts.slice(0, 60).forEach(function (t) { goLink(O.glyph(t) + ' ' + lab(t), list, function () { show(t); }, t); });
          if (ts.length > 60) h('small', null, ' and ' + (ts.length - 60) + ' more', list);
        };
      });
    }
    function show(e) {
      if (trail[trail.length - 1] !== e) trail.push(e);
      detail.innerHTML = ''; detail.classList.add('on'); detail.dataset.e = e;
      var g = O.graph(e, I), hd2 = h('div', 'odh', null, detail); h('span', 'og big', O.glyph(e), hd2); h('b', null, lab(e), hd2); h('code', null, e, detail);
      var big = tiny(I, e, 330, 190, true); detail.appendChild(big);
      big.querySelectorAll('[data-go],[data-up]').forEach(function (n) { n.style.cursor = 'pointer'; n.addEventListener('click', function () { var t = n.getAttribute('data-go') || n.getAttribute('data-up'); if (I.by[t]) show(t); }); });
      if (g.up.length) { var p = h('p', 'onest', 'Inside: ', detail); g.up.slice().reverse().forEach(function (u, i) { if (i) h('span', null, ' › ', p); goLink(lab(u), p, function () { show(u); }, u); }); h('span', null, ' › ' + lab(e), p); }
      walk(e);
      h('h4', null, 'Its rows (one shape: attr, value, origin, approval)', detail);
      var tb = h('table', 'dtable orows', null, detail);
      (I.by[e] || []).forEach(function (r) {
        var tr = h('tr', null, null, tb), o = O.originOf(r); h('td', null, r[1], tr); var td = h('td', null, null, tr);
        if (r[1] in I.rel && I.by[r[2]]) goLink(lab(r[2]) + ' ↗', td, function () { show(r[2]); }, r[2]); else td.textContent = String(r[2]).slice(0, 140);
        h('td', 'oo o-' + o.origin, o.origin, tr); h('td', 'oo a-' + o.approval, o.approval, tr);
      });
      if (g.down.length) { h('h4', null, 'Inside it (' + g.down.length + ')', detail); var ul = h('div', 'olinks', null, detail); g.down.slice(0, 40).forEach(function (c) { goLink(O.glyph(c) + ' ' + lab(c), ul, function () { show(c); }, c); }); }
      if (g.into.length) { h('h4', null, 'Pointed at by (' + g.into.length + ')', detail); var ul2 = h('div', 'olinks', null, detail); g.into.slice(0, 40).forEach(function (x2) { goLink(lab(x2.from) + ' · ' + x2.rel, ul2, function () { show(x2.from); }, x2.from); }); }
      var bs = O.behaviors(e);
      if (bs.length) {
        h('h4', null, 'What you can do with it (' + bs.length + '): ' + bs.filter(function (b) { return b.origin === 'supplied'; }).length + ' from its own kind, ' + bs.filter(function (b) { return b.origin === 'inherited'; }).length + ' inherited', detail);
        var by = {}; bs.forEach(function (b) { (by[b.from] = by[b.from] || []).push(b); });
        Object.keys(by).forEach(function (k) { var p2 = h('p', 'obeh', null, detail); goLink((by[k][0].origin === 'inherited' ? 'inherited from ' : 'from its kind ') + (O.X.one(k, 'label') || k), p2, function () { show(k); }, k); h('span', null, ': ' + by[k].map(function (b) { return O.X.one(b.behavior, 'label').replace(/\{f\}/g, lab(e)).replace(/\{\w+\}/g, '…'); }).join(' · '), p2); });
      }
    }
    draw(); if (pick && I.by[pick]) show(pick); find.focus();
    return { ov: ov, show: show, close: close };
  }

  var tries = 0;
  function wire() {
    if (!window.SUITE_ACTIONS) return ++tries < 100 && setTimeout(wire, 50);   /* only the suite has actions; elsewhere stop asking after 5 s */
    SUITE_ACTIONS.DO.objects = function (c) { var f = c && c.field && A() ? (window.SUITE_SEM && SUITE_SEM.resolve ? SUITE_SEM.resolve : O.resolver(O.X))(A().st.ds, c.field) : null; return open(f); };
  }
  wire();
  window.SUITE_OBJVIEW = { open: open, tiny: tiny, index: index, host: function (o) { HOST = o; } };
})();
