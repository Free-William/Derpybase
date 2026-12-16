/* Dashboards (VW09): several sheets on one page and actions between them. Sheets are views (viz + fields); since round 3 each sheet
   has its own dataset and its own aggregation per measure (sheet = { ds, viz, enc, agg }); the active sheet is the big #view the whole tool edits, the others are tiles beside it, drawn by the same
   engine with the same filters. Clicking a mark acts on the other sheets: Filter (they keep only that value) or Highlight
   (they dim everything else). Right-click still opens the universal menu. Actions, sheets and the active one live in
   st.ext.dash, so undo, the URL and saved views carry them; every control is a behavior row in group Dashboard. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN, FL = window.SUITE_FILTERS;
  var $ = function (q) { return document.querySelector(q); };
  var D = function () { st.ext = st.ext || {}; st.ext.dash = st.ext.dash || { on: 0, sheets: [], active: 0, act: 'filter', sel: null }; return st.ext.dash; };
  var on = function () { return !!(st.ext && st.ext.dash && st.ext.dash.on && st.ext.dash.sheets.length); };

  var clone = function (o) { return JSON.parse(JSON.stringify(o)); };
  /* r3: a sheet is { ds, viz, enc, agg }: its own dataset and its own aggregation per measure (the model's default is the fallback) */
  function cur() { var a = st.ext && st.ext.agg, o = st.ext && st.ext.ov, sh = { ds: st.ds, viz: st.viz, enc: clone(st.enc), agg: a ? clone(a) : {} }; if (o && o.viz === st.viz && o.list.length) sh.ov = clone(o); if (st.ext && st.ext.sname) sh.name = st.ext.sname;   /* R7-07: the sheet's own name */ if (st.ext && st.ext.xt) sh.xt = clone(st.ext.xt); return sh; }   /* r6: + ov, the sheet's own overlays (actions.js) */
  function sdsOf(sh, i) { var d = st.ext && st.ext.dash; return i != null && d && i === d.active ? st.ds : (sh && sh.ds) || st.ds; }
  function setAgg(a) { st.ext = st.ext || {}; if (a && Object.keys(a).length) st.ext.agg = clone(a); else delete st.ext.agg; }
  /* run fn as if sheet sh were the active one: its dataset (and that dataset's own filters) are st.ds meanwhile, its semantic layer is prepared */
  function asSheet(sh, fn) {
    if (!sh || !sh.ds || sh.ds === st.ds) return fn();
    var d = D(), keep = { ds: st.ds, filters: st.filters, year: st.year };
    st.ds = sh.ds; st.filters = (d.fil && d.fil[sh.ds]) || []; st.year = null;
    try { if (window.SUITE_SEM) SUITE_SEM.prepare({ ds: sh.ds, viz: sh.viz, enc: sh.enc, ext: st.ext }); return fn(); }
    finally { st.ds = keep.ds; st.filters = keep.filters; st.year = keep.year; if (window.SUITE_SEM) SUITE_SEM.prepare(st); }
  }
  /* which field of dataset `to` a pick on field f of dataset `from` filters: the same dataset, a relationship row (rows/relations.csv keys),
     or a field of the same name; null when the sheets share nothing (then that sheet is left alone, and the dashboard says so) */
  function targetField(from, f, to) {
    if (!from || from === to) return S.fieldOf(to, f) ? f : null;
    var hit = null;
    (R.relations || []).forEach(function (rel) {
      var fwd = rel.left === from && rel.right === to, back = rel.left === to && rel.right === from; if (!fwd && !back) return;
      String(rel.keys || '').split(';').forEach(function (kv) { var p = kv.split('='); if (p.length === 2 && S.fieldOf(to, fwd ? p[1] : p[0]) && (fwd ? p[0] : p[1]) === f && !hit) hit = fwd ? p[1] : p[0]; });
    });
    if (hit) return hit; var a = S.fieldOf(from, f), b = S.fieldOf(to, f); return a && b && a.kind === b.kind ? f : null;
  }
  /* what the dashboard's action puts on sheet i (the sheet you picked on is never filtered by its own pick) */
  function extra(i) {
    var d = st.ext && st.ext.dash; if (!d || !d.on || !d.sel || d.act !== 'filter') return [];
    var me = i < 0 ? d.active : i; if (d.sel.from === me) return [];
    var tf = targetField(d.sel.ds, d.sel.f, sdsOf(d.sheets[me], me)); return tf ? [['in', tf, d.sel.vals, 'dash']] : [];
  }
  /* the sheets a pick cannot reach (another dataset sharing no field or relationship with the picked one) */
  function unreached() {
    var d = D(); if (!on() || !d.sel) return [];
    return d.sheets.map(function (sh, i) { return { i: i, sh: sh }; }).filter(function (x) { return x.i !== d.sel.from && !targetField(d.sel.ds, d.sel.f, sdsOf(x.sh, x.i)); });
  }
  function reachSay() {
    var u = unreached(), d = D(); if (!u.length) return '';
    return ' Not reached: ' + u.map(function (x) { return 'sheet ' + (x.i + 1) + ' (' + (S.byId('datasets', sdsOf(x.sh, x.i)) || {}).title + ')'; }).join(', ') + ' share no field or relationship with ' + (S.byId('datasets', d.sel.ds) || {}).title + '; only sheets of the same dataset, or related ones, filter each other.';
  }
  function withData(fn, i, sh) {
    var saved = S.D[st.ds], outs = st.filters.filter(function (f) { return f.length !== 2; }).concat(extra(i)), eq = st.filters.filter(function (f) { return f.length === 2; });
    S.D[st.ds] = FL.apply(saved, outs, sh && S.scopeOf(st.ds, sh.viz, sh.enc, eq, st.year)); try { return fn(); } finally { S.D[st.ds] = saved; }   /* R7-06: each sheet ranks Top N inside what it shows */
  }
  /* draw sheet sh (index i) into svg, with its own dataset, filters and aggregation: tiles, Present and every export use this one */
  function drawSheet(svg, sh, i, o) {
    return asSheet(sh, function () {
      return withData(function () {
        var r = S.render(svg, st.ds, sh.viz, sh.enc, Object.assign({ look: st.look, year: st.year, filters: st.filters.filter(function (f) { return f.length === 2; }), sort: st.sort, view: window.SUITE_VIEWS && SUITE_VIEWS.opts(sh), agg: sh.agg }, o || {}));
        AC.paintOv(svg, sh.ov && sh.ov.viz === sh.viz ? sh.ov.list : []);   /* r6: the sheet's labels, lines and clusters, in tiles, Present and every export alike */
        return r;
      }, i, sh);
    });
  }
  function sync() { var d = D(); d.fil = d.fil || {}; d.fil[st.ds] = st.filters; if (d.sheets[d.active]) d.sheets[d.active] = cur(); }
  function title(sh) { var v = S.byId('viz', sh.viz); return sh.name ? (v ? v.glyph + ' ' : '') + sh.name : v ? v.glyph + ' ' + v.title : sh.viz; }
  /* R7-07: rename a sheet (double-click its tab, or the behavior row dashrename): the tab, its tile, Present and every export use the name */
  function nameOf(i) { var d = D(); return on() ? (i === d.active ? st.ext.sname : (d.sheets[i] || {}).name) || '' : (st.ext && st.ext.sname) || ''; }
  DO.dashrename = function (c) {
    var d = D(), i = c && c.sheet != null ? c.sheet : on() ? d.active : 0, v = S.byId('viz', on() && i !== d.active ? d.sheets[i].viz : st.viz) || {};
    AC.askText('Name sheet ' + (i + 1), 'Its tab, its tile, Present and every export show this name. Empty puts the view’s own name back.', nameOf(i) || v.title || '', function (t) {
      t = String(t || '').trim(); A.push(); if (!on() || i === d.active) { if (t) st.ext.sname = t; else delete st.ext.sname; } else { if (t) d.sheets[i].name = t; else delete d.sheets[i].name; }
      if (on()) sync(); A.paint(t ? 'Sheet ' + (i + 1) + ' is now “' + t + '”' : 'Sheet ' + (i + 1) + ' has its view’s name again');
    });
  };

  function litAll() {
    var d = D(); [].slice.call(document.querySelectorAll('#tiles .mk')).forEach(function (n) { n.classList.remove('dashdim', 'dashlit'); });
    if (!d.sel || d.act !== 'highlight') return;
    [].slice.call(document.querySelectorAll('#tiles .mk')).forEach(function (n) {
      var tile = n.closest('.tile'), idx = tile ? +tile.dataset.i : d.active; if (idx === d.sel.from || !n.__info) return;
      var tf = targetField(d.sel.ds, d.sel.f, sdsOf(d.sheets[idx], idx)); if (!tf) return;   /* another dataset with nothing shared: left as it is */
      var i = n.__info, hit = (i.filt && i.filt[0] === tf && d.sel.vals.indexOf(i.filt[1]) >= 0) || (i.rows || []).some(function (r) { return d.sel.vals.indexOf(r[tf]) >= 0; });
      n.classList.add(hit ? 'dashlit' : 'dashdim');
    });
  }
  function pick(e, n, info, idx) {
    var d = D(); if (!on() || d.act === 'none' || !info.filt) return false;
    var f = info.filt[0], v = info.filt[1], same = d.sel && d.sel.from === idx && d.sel.f === f && d.sel.ds === sdsOf(d.sheets[idx], idx);
    if (same && (e.ctrlKey || e.metaKey)) { var i = d.sel.vals.indexOf(v); if (i >= 0) d.sel.vals.splice(i, 1); else d.sel.vals.push(v); if (!d.sel.vals.length) d.sel = null; }
    else if (same && d.sel.vals.length === 1 && d.sel.vals[0] === v) d.sel = null;
    else d.sel = { from: idx, ds: sdsOf(d.sheets[idx], idx), f: f, vals: [v] };
    A.push(); A.paint(d.sel ? (d.act === 'filter' ? 'The other sheets keep only ' : 'The other sheets light up ') + d.sel.vals.join(', ') + '.' + reachSay() : 'Dashboard action cleared'); return true;
  }
  function wireTile(tile, idx) {
    var tip = $('#tip'), sh0 = D().sheets[idx], foreign = sdsOf(sh0, idx) !== st.ds;   /* a tile of another dataset: its menus belong to that sheet, so right-click makes it the one you edit */
    [].slice.call(tile.querySelectorAll('.mk')).forEach(function (n) {
      var info = n.__info; if (!info) return;
      n.addEventListener('pointerenter', function (e) { tip.hidden = false; tip.innerHTML = ''; tip.appendChild(asSheet(sh0, function () { return AC.tip(info, n); })); tip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - 310) + 'px,' + (e.clientY + 14) + 'px)'; });
      n.addEventListener('pointerleave', function () { tip.hidden = true; });
      n.addEventListener('click', function (e) { e.stopPropagation(); if (!pick(e, n, info, idx)) { if (foreign) DO.dashactive({ sheet: idx }); else AC.open('mark', { info: info, node: n }, e.clientX, e.clientY); } });
      n.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); if (foreign) { DO.dashactive({ sheet: idx }); A.toast('That sheet is another dataset: it is the one you edit now. Right-click its marks again for their menu.'); } else AC.open('mark', { info: info, node: n }, e.clientX, e.clientY); });
    });
  }
  function bar() {
    var old = $('#dashbar'); if (old) old.remove(); if (!on()) return;
    var d = D(), b = h('div', null, null, null); b.id = 'dashbar'; $('#tiles').insertBefore(b, $('#tiles').firstChild);
    h('b', null, 'Dashboard · ' + d.sheets.length + ' sheets', b);
    AC.items('canvas', {}).filter(function (i) { return i.group === 'Dashboard'; }).sort(function (a, c) { return c.score - a.score; }).forEach(function (it) { var x = h('button', 'sact', it.label, b); x.title = it.about || ''; x.onclick = it.run; });
    var mode = h('span', 'dmode', 'Click a mark to ' + (d.act === 'filter' ? 'filter' : d.act === 'highlight' ? 'highlight' : 'do nothing to') + ' the other sheets', b);
    if (d.sel) { var c = h('button', 'sact on', d.sel.f + ' = ' + d.sel.vals.join(', ') + ' ✕', b); c.onclick = function () { DO.dashclear(); }; }
    var un = reachSay(); if (un) { var nt = h('span', 'dreach', un.trim(), b); nt.setAttribute('role', 'note'); }   /* r3: say which sheets a pick cannot reach */
  }
  function tiles() {
    var host = $('#tiles'); [].slice.call(host.querySelectorAll('.tile')).forEach(function (t) { t.remove(); });
    host.classList.toggle('dash', on()); document.body.dataset.dash = on() ? '1' : '0'; if (!on()) { delete host.__object; $('#view').style.order = ''; return; }
    var d = D(); sync(); host.classList.toggle('hasmax', d.max != null); $('#view').style.order = d.active;   /* dashplus.js: a maximized sheet fills the area */ $('#view').dataset.sheet = d.active; $('#view').classList.add('sheet');
    host.__object = S.object('dashboards', d);
    host.__object.follow('tiles').forEach(function (tile, i) {
      var sh = tile.value;
      if (i === d.active) return;
      var t = h('section', 'tile', null, host); t.__object = tile; t.dataset.i = i; t.style.order = i; if (d.max === i) t.classList.add('max');
      var hd = h('header', null, null, t), nm = h('button', 'tt', title(sh), hd); nm.title = 'Make this the sheet you are editing'; nm.onclick = function () { DO.dashactive({ sheet: i }); };
      var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Take this sheet off the dashboard'); x.onclick = function () { DO.dashrm({ sheet: i }); };
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', title(sh)); t.appendChild(svg);
      drawSheet(svg, sh, i); wireTile(t, i);
      if (sdsOf(sh, i) !== st.ds) h('small', 'tds', (S.byId('datasets', sdsOf(sh, i)) || {}).title, hd);   /* r3: a sheet of another dataset says so */
    });
  }
  function afterPaint() { tiles(); bar(); litAll(); }

  /* ---- behaviors (group Dashboard) ---- */
  function ensure() { var d = D(); if (!d.on) { d.on = 1; d.sheets = [cur()]; d.active = 0; } return d; }
  WHEN.dashon = function () { return on(); }; WHEN.dashoff = function () { return !on(); };
  WHEN.dashmore = function () { return on() && D().sheets.length > 1; };
  WHEN.dashsel = function () { return on() && !!D().sel; };
  WHEN.dashfilter = function () { return on() && D().act !== 'filter'; }; WHEN.dashhl = function () { return on() && D().act !== 'highlight'; }; WHEN.dashnone = function () { return on() && D().act !== 'none'; };
  DO.dashnew = function () { A.push(); var d = ensure(); sync(); d.sheets.push(cur()); d.active = d.sheets.length - 1; delete st.ext.ov; delete st.ext.sname;   /* r6: overlays belong to the sheet they were turned on for; the new sheet starts plain */ delete d.sheets[d.active].ov; delete d.sheets[d.active].name; A.paint('Sheet ' + d.sheets.length + ' added. Change this view; the other sheets stay. Click marks to act on them.'); };
  DO.dashstart = function () { A.push(); ensure(); A.paint('Dashboard started with this view as sheet 1. Add a sheet, then change it.'); };
  DO.dashactive = function (c) {
    A.push(); var d = D(); sync(); var sh = d.sheets[c.sheet]; d.active = c.sheet; if (d.max != null) d.max = c.sheet;   /* R8-04: a maximized sheet follows the switch, never a stale tile */ if (sh.ds && sh.ds !== st.ds) { st.ds = sh.ds; st.filters = (d.fil && d.fil[sh.ds]) || []; st.year = null; }   /* r3: the sheet's own dataset (and that dataset's filters) come with it */
    st.viz = sh.viz; st.enc = clone(sh.enc); setAgg(sh.agg); if (sh.ov) st.ext.ov = clone(sh.ov); else delete st.ext.ov; if (sh.xt) st.ext.xt = clone(sh.xt); else delete st.ext.xt; if (sh.name) st.ext.sname = sh.name; else delete st.ext.sname;   /* r6: crosstab options per sheet; R7-07 its name */ A.paint('Editing sheet ' + (c.sheet + 1) + ': ' + title(sh)); };
  DO.dashrm = function (c) { A.push(); var d = D(); sync(); d.sheets.splice(c.sheet, 1); if (d.sel && d.sel.from === c.sheet) d.sel = null; else if (d.sel && d.sel.from > c.sheet) d.sel.from--; if (d.active > c.sheet) d.active--; if (d.active >= d.sheets.length) d.active = d.sheets.length - 1; if (d.sheets.length < 2) { d.on = 0; d.sel = null; } if (d.max != null) d.max = d.on ? d.active : null; A.paint('Sheet taken off');   /* R8-04 */ };
  DO.dashact = function (c) { var m = { dashact_filter: 'filter', dashact_hl: 'highlight', dashact_none: 'none' }[c.bid]; A.push(); var d = D(); d.act = m; if (m === 'none') d.sel = null; A.paint({ filter: 'Marks filter the other sheets', highlight: 'Marks highlight in the other sheets', none: 'Marks do nothing to the other sheets' }[m]); };
  DO.dashclear = function () { A.push(); D().sel = null; A.paint('Dashboard action cleared'); };
  DO.dashclose = function () { A.push(); var d = D(); d.on = 0; d.sel = null; d.max = null; A.paint('Dashboard closed: back to one view'); };
  window.SUITE_DASH = { nameOf: nameOf, cur: cur, sync: sync, drawSheet: drawSheet, asSheet: asSheet, sdsOf: sdsOf, targetField: targetField, unreached: unreached, extra: extra, afterPaint: afterPaint, on: on, state: D, click: function (e, n, info) { var t = n.closest('.tile'); return pick(e, n, info, t ? +t.dataset.i : D().active); } };
  window.SUITE_SELECT.clickers.push(function (e, n, info) { if (e.ctrlKey || e.metaKey || e.shiftKey) { if (!on()) return false; } return on() && D().act !== 'none' && !!info.filt && SUITE_DASH.click(e, n, info); });
  A.paint();
})();
