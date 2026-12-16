/* Dashboards (VW09): several sheets on one page and actions between them. Sheets are views (viz + fields) of the same
   dataset; the active sheet is the big #view the whole tool edits, the others are tiles beside it, drawn by the same
   engine with the same filters. Clicking a mark acts on the other sheets: Filter (they keep only that value) or Highlight
   (they dim everything else). Right-click still opens the universal menu. Actions, sheets and the active one live in
   st.ext.dash, so undo, the URL and saved views carry them; every control is a behavior row in group Dashboard. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN, FL = window.SUITE_FILTERS;
  var $ = function (q) { return document.querySelector(q); };
  var D = function () { st.ext = st.ext || {}; st.ext.dash = st.ext.dash || { on: 0, sheets: [], active: 0, act: 'filter', sel: null }; return st.ext.dash; };
  var on = function () { return !!(st.ext && st.ext.dash && st.ext.dash.on && st.ext.dash.sheets.length); };

  /* what the dashboard's action puts on sheet i (the sheet you picked on is never filtered by its own pick) */
  function extra(i) {
    var d = st.ext && st.ext.dash; if (!d || !d.on || !d.sel || d.act !== 'filter') return [];
    var me = i < 0 ? d.active : i; return d.sel.from === me ? [] : [['in', d.sel.f, d.sel.vals, 'dash']];
  }
  function withData(fn, i) {
    var saved = S.D[st.ds], outs = st.filters.filter(function (f) { return f.length !== 2; }).concat(extra(i));
    S.D[st.ds] = FL.apply(saved, outs); try { return fn(); } finally { S.D[st.ds] = saved; }
  }
  function sync() { var d = D(); if (d.sheets[d.active]) d.sheets[d.active] = { viz: st.viz, enc: JSON.parse(JSON.stringify(st.enc)) }; }
  function title(sh) { var v = S.byId('viz', sh.viz); return v ? v.glyph + ' ' + v.title : sh.viz; }

  function litAll() {
    var d = D(); [].slice.call(document.querySelectorAll('#tiles .mk')).forEach(function (n) { n.classList.remove('dashdim', 'dashlit'); });
    if (!d.sel || d.act !== 'highlight') return;
    [].slice.call(document.querySelectorAll('#tiles .mk')).forEach(function (n) {
      var tile = n.closest('.tile'), idx = tile ? +tile.dataset.i : d.active; if (idx === d.sel.from || !n.__info) return;
      var i = n.__info, hit = (i.filt && i.filt[0] === d.sel.f && d.sel.vals.indexOf(i.filt[1]) >= 0) || (i.rows || []).some(function (r) { return d.sel.vals.indexOf(r[d.sel.f]) >= 0; });
      n.classList.add(hit ? 'dashlit' : 'dashdim');
    });
  }
  function pick(e, n, info, idx) {
    var d = D(); if (!on() || d.act === 'none' || !info.filt) return false;
    var f = info.filt[0], v = info.filt[1], same = d.sel && d.sel.from === idx && d.sel.f === f;
    if (same && (e.ctrlKey || e.metaKey)) { var i = d.sel.vals.indexOf(v); if (i >= 0) d.sel.vals.splice(i, 1); else d.sel.vals.push(v); if (!d.sel.vals.length) d.sel = null; }
    else if (same && d.sel.vals.length === 1 && d.sel.vals[0] === v) d.sel = null;
    else d.sel = { from: idx, f: f, vals: [v] };
    A.push(); A.paint(d.sel ? (d.act === 'filter' ? 'The other sheets keep only ' : 'The other sheets light up ') + d.sel.vals.join(', ') : 'Dashboard action cleared'); return true;
  }
  function wireTile(tile, idx) {
    var tip = $('#tip');
    [].slice.call(tile.querySelectorAll('.mk')).forEach(function (n) {
      var info = n.__info; if (!info) return;
      n.addEventListener('pointerenter', function (e) { tip.hidden = false; tip.innerHTML = ''; tip.appendChild(AC.tip(info, n)); tip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - 310) + 'px,' + (e.clientY + 14) + 'px)'; });
      n.addEventListener('pointerleave', function () { tip.hidden = true; });
      n.addEventListener('click', function (e) { e.stopPropagation(); if (!pick(e, n, info, idx)) AC.open('mark', { info: info, node: n }, e.clientX, e.clientY); });
      n.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); AC.open('mark', { info: info, node: n }, e.clientX, e.clientY); });
    });
  }
  function bar() {
    var old = $('#dashbar'); if (old) old.remove(); if (!on()) return;
    var d = D(), b = h('div', null, null, null); b.id = 'dashbar'; $('#tiles').insertBefore(b, $('#tiles').firstChild);
    h('b', null, 'Dashboard · ' + d.sheets.length + ' sheets', b);
    AC.items('canvas', {}).filter(function (i) { return i.group === 'Dashboard'; }).sort(function (a, c) { return c.score - a.score; }).forEach(function (it) { var x = h('button', 'sact', it.label, b); x.title = it.about || ''; x.onclick = it.run; });
    var mode = h('span', 'dmode', 'Click a mark to ' + (d.act === 'filter' ? 'filter' : d.act === 'highlight' ? 'highlight' : 'do nothing to') + ' the other sheets', b);
    if (d.sel) { var c = h('button', 'sact on', d.sel.f + ' = ' + d.sel.vals.join(', ') + ' ✕', b); c.onclick = function () { DO.dashclear(); }; }
  }
  function tiles() {
    var host = $('#tiles'); [].slice.call(host.querySelectorAll('.tile')).forEach(function (t) { t.remove(); });
    host.classList.toggle('dash', on()); document.body.dataset.dash = on() ? '1' : '0'; if (!on()) { $('#view').style.order = ''; return; }
    var d = D(); sync(); host.classList.toggle('hasmax', d.max != null); $('#view').style.order = d.active;   /* dashplus.js: a maximized sheet fills the area */ $('#view').dataset.sheet = d.active; $('#view').classList.add('sheet');
    d.sheets.forEach(function (sh, i) {
      if (i === d.active) return;
      var t = h('section', 'tile', null, host); t.dataset.i = i; t.style.order = i; if (d.max === i) t.classList.add('max');
      var hd = h('header', null, null, t), nm = h('button', 'tt', title(sh), hd); nm.title = 'Make this the sheet you are editing'; nm.onclick = function () { DO.dashactive({ sheet: i }); };
      var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Take this sheet off the dashboard'); x.onclick = function () { DO.dashrm({ sheet: i }); };
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', title(sh)); t.appendChild(svg);
      withData(function () { S.render(svg, st.ds, sh.viz, sh.enc, { look: st.look, year: st.year, filters: st.filters.filter(function (f) { return f.length === 2; }), sort: st.sort, view: window.SUITE_VIEWS && SUITE_VIEWS.opts() }); }, i);
      wireTile(t, i);
    });
  }
  function afterPaint() { tiles(); bar(); litAll(); }

  /* ---- behaviors (group Dashboard) ---- */
  function ensure() { var d = D(); if (!d.on) { d.on = 1; d.sheets = [{ viz: st.viz, enc: JSON.parse(JSON.stringify(st.enc)) }]; d.active = 0; } return d; }
  WHEN.dashon = function () { return on(); }; WHEN.dashoff = function () { return !on(); };
  WHEN.dashmore = function () { return on() && D().sheets.length > 1; };
  WHEN.dashsel = function () { return on() && !!D().sel; };
  WHEN.dashfilter = function () { return on() && D().act !== 'filter'; }; WHEN.dashhl = function () { return on() && D().act !== 'highlight'; }; WHEN.dashnone = function () { return on() && D().act !== 'none'; };
  DO.dashnew = function () { A.push(); var d = ensure(); sync(); d.sheets.push({ viz: st.viz, enc: JSON.parse(JSON.stringify(st.enc)) }); d.active = d.sheets.length - 1; A.paint('Sheet ' + d.sheets.length + ' added. Change this view; the other sheets stay. Click marks to act on them.'); };
  DO.dashstart = function () { A.push(); ensure(); A.paint('Dashboard started with this view as sheet 1. Add a sheet, then change it.'); };
  DO.dashactive = function (c) { A.push(); var d = D(); sync(); var sh = d.sheets[c.sheet]; d.active = c.sheet; st.viz = sh.viz; st.enc = JSON.parse(JSON.stringify(sh.enc)); A.paint('Editing sheet ' + (c.sheet + 1) + ': ' + title(sh)); };
  DO.dashrm = function (c) { A.push(); var d = D(); sync(); d.sheets.splice(c.sheet, 1); if (d.sel && d.sel.from === c.sheet) d.sel = null; else if (d.sel && d.sel.from > c.sheet) d.sel.from--; if (d.active > c.sheet) d.active--; if (d.active >= d.sheets.length) d.active = d.sheets.length - 1; if (d.sheets.length < 2) { d.on = 0; d.sel = null; } A.paint('Sheet taken off'); };
  DO.dashact = function (c) { var m = { dashact_filter: 'filter', dashact_hl: 'highlight', dashact_none: 'none' }[c.bid]; A.push(); var d = D(); d.act = m; if (m === 'none') d.sel = null; A.paint({ filter: 'Marks filter the other sheets', highlight: 'Marks highlight in the other sheets', none: 'Marks do nothing to the other sheets' }[m]); };
  DO.dashclear = function () { A.push(); D().sel = null; A.paint('Dashboard action cleared'); };
  DO.dashclose = function () { A.push(); var d = D(); d.on = 0; d.sel = null; A.paint('Dashboard closed: back to one view'); };
  window.SUITE_DASH = { extra: extra, afterPaint: afterPaint, on: on, state: D, click: function (e, n, info) { var t = n.closest('.tile'); return pick(e, n, info, t ? +t.dataset.i : D().active); } };
  window.SUITE_SELECT.clickers.push(function (e, n, info) { if (e.ctrlKey || e.metaKey || e.shiftKey) { if (!on()) return false; } return on() && D().act !== 'none' && !!info.filt && SUITE_DASH.click(e, n, info); });
  A.paint();
})();
