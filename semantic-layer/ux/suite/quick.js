/* One-press affordances (BEAST GUI test: "one click deeper than Tableau and Power BI"). A visible strip above the view: chart type,
   sort, swap axes, value labels, average line, new calculation, save; sheet tabs with a + under it; double-click a field chip to put it on
   its best shelf and a mark to drill; Ctrl+S saves, Ctrl+O opens your own data; the dataset name in the top bar opens the chooser.
   Each button runs a behavior row (rows/quickbar.csv names it), so the same action is in every ranked menu too. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, R = S.R, DO = AC.DO, WHEN = AC.WHEN, st = A.st, h = A.h;
  var $ = function (q) { return document.querySelector(q); };
  var beh = function (id) { return SUITE_OBJ.rec('behavior:' + id); };
  var ok = function (w) { return String(w || 'always').split('&').every(function (x) { return WHEN[x] && WHEN[x]({}); }); };
  var TOG = { tglabels: 'labels', tgavg: 'avg' };

  function strip(host) {   /* every view that fits, as small buttons: the current one lit */
    var box = h('span', 'qstrip', null, host); box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Chart type');
    S.fits(st.ds).forEach(function (v) {
      var b = h('button', 'qb qv' + (v.id === st.viz ? ' on' : ''), v.glyph, box); b.dataset.viz = v.id; b.title = v.title + ': ' + v.question; b.setAttribute('aria-label', 'Chart type: ' + v.title); b.setAttribute('aria-pressed', v.id === st.viz ? 'true' : 'false');
      b.onclick = function () { if (v.id !== st.viz) A.setViz(v.id, {}, true); };
    });
  }
  function bar() {
    var host = $('#qbar'); if (!host) return; host.innerHTML = '';
    (R.quickbar || []).forEach(function (q) {
      if (q.kind === 'strip') return strip(host);
      if (!ok(q.when)) return;
      var b = h('button', 'qb', null, host), bh = beh(q.behavior); b.dataset.b = q.behavior; h('span', 'qg', q.glyph, b); h('span', 'qt', q.text, b); b.title = (bh.label || q.text) + (bh.about ? ': ' + bh.about : '');
      if (q.kind === 'toggle') { var on = AC.ovOn(TOG[q.behavior]); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.classList.toggle('on', on); }
      b.onclick = function () { run(q.behavior); };
    });
  }
  function run(id, ctx) {   /* a behavior row's handler, with the same context a canvas menu gives it */
    var b = beh(id), c = Object.assign({ bid: id }, ctx || {}); if (b.mode === 'edit' && st.mode !== 'edit') return A.tempEdit(function () { return DO[b.do](c); }); DO[b.do](c);   /* R8-01: a temporary Edit */
  }
  function tabs() {
    var host = $('#sheettabs'); if (!host) return; host.innerHTML = '';
    var d = window.SUITE_DASH && SUITE_DASH.on() ? SUITE_DASH.state() : null, list = d ? d.sheets : [{ viz: st.viz }], multi = d && d.sheets.some(function (x, k) { return (k === d.active ? st.ds : x.ds || st.ds) !== st.ds; });   /* r3: name the dataset on each tab once the sheets differ */
    list.forEach(function (sh, i) {
      var v = S.byId('viz', i === (d ? d.active : 0) ? st.viz : sh.viz) || {}, b = h('button', 'stab' + (i === (d ? d.active : 0) ? ' on' : ''), (i + 1) + ' · ' + ((window.SUITE_DASH && SUITE_DASH.nameOf(i)) || v.title || sh.viz) + (multi ? ' · ' + ((S.byId('datasets', d.active === i ? st.ds : sh.ds || st.ds) || {}).title || '') : ''), host); b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', i === (d ? d.active : 0));
      b.onclick = function () { if (d && i !== d.active) DO.dashactive({ sheet: i }); };
      b.ondblclick = function () { DO.dashrename({ sheet: i }); }; b.title = 'Double-click to rename this sheet';   /* R7-07 */
    });
    var p = h('button', 'stab plus', '+', host); p.title = 'New sheet: a copy of this view to change; the sheets together make a dashboard'; p.setAttribute('aria-label', 'New sheet'); p.onclick = function () { DO.dashnew({}); };
  }
  DO.qsave = function () {   /* Save without a question: the same record File > Save this view… keeps, named after the view */
    var all; try { all = JSON.parse(localStorage.getItem('suite.saved') || '[]') || []; } catch (e) { all = []; }
    all = Array.isArray(all) ? all.filter(function (x) { return x && typeof x === 'object' && typeof x.name === 'string'; }) : [];   /* a damaged store keeps what still reads (AG2-05) */
    var name = S.byId('datasets', st.ds).title + ' · ' + S.byId('viz', st.viz).title; all = all.filter(function (x) { return x.name !== name; });
    all.unshift({ name: name, at: new Date().toISOString().slice(0, 16).replace('T', ' '), s: SUITE_VIEWS.state() });
    try { localStorage.setItem('suite.saved', JSON.stringify(all)); A.toast('Saved: ' + name + '. File › Open a saved view brings it back.'); } catch (e) { A.toast('This browser would not keep it (storage is full)'); }
  };
  DO.tipedit = function () { A.setTab('format'); A.openPanel(); setTimeout(function () { var t = document.querySelector('#pane-format textarea'); if (t) t.focus(); }, 60); };
  /* r3: open the dataset list in the top bar (the same select a click opens); a pick switches */
  DO.dsswitch = function () { document.body.classList.add('menu-on'); var l = A.dslist && A.dslist(); if (l) l.open(); };   /* OC-04: the one-click list (app.js dsList) */
  /* OC-01: rename a field where it stands: the name turns into a box; Enter or leaving it keeps the name, Escape keeps the old one. From Use this is a temporary Edit (A.tempEdit). */
  DO.renameinline = function (c) {
    var chip = document.querySelector('#pane-fields .chip[data-field="' + c.field + '"]'), nm = chip && chip.querySelector('.nm'); if (!nm) return DO.rename(c);
    var F = window.SUITE_FIELDS, f = S.fieldOf(st.ds, c.field), done = function () {}, over = false, cur = F.label(f);
    var inp = document.createElement('input'); inp.className = 'nmedit'; inp.value = cur; inp.setAttribute('aria-label', 'Rename ' + cur); nm.textContent = ''; nm.appendChild(inp);
    ['pointerdown', 'dblclick', 'click', 'keyup'].forEach(function (t) { inp.addEventListener(t, function (e) { e.stopPropagation(); }); });
    function finish(keep) {
      if (over) return; over = true; var v = inp.value.trim(), C = F.custom();
      if (keep && v && v !== cur) { A.push(); if (v !== f.label) C.names[c.field] = v; else delete C.names[c.field]; F.save(C); A.paint('Renamed to ' + v); } else if (document.body.contains(nm)) { nm.textContent = cur; if (keep === false) A.paint(); }
      done();
    }
    inp.addEventListener('keydown', function (e) { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); finish(true); } else if (e.key === 'Escape') { e.preventDefault(); finish(false); } });
    inp.addEventListener('blur', function () { setTimeout(function () { finish(true); }, 0); });
    setTimeout(function () { inp.focus(); inp.select(); }, 0);
    return { inline: function (cb) { done = cb; } };
  };
  DO.chipfilter = function (c) { SUITE_FILTERS.dialog(c.field); };
  DO.shelffilter = function (c) { SUITE_FILTERS.dialog(c.field); };
  DO.axisdbl = function () { DO.fmtaxis({}); };
  DO.sortcycle = DO.sortcycle || function () {};

  /* double-click: a chip goes on the shelf it fits best; a mark drills one level down */
  document.addEventListener('dblclick', function (e) {
    var chip = e.target.closest && e.target.closest('#pane-fields .chip[data-field]');
    if (chip) { e.preventDefault(); if (e.target.closest('.nm')) return run('renameinline', { field: chip.dataset.field }); return DO.puton({ field: chip.dataset.field }); }   /* the name renames, the rest of the chip puts it on its best shelf */
    if (e.target.closest && e.target.closest('#view .ax, #view .axl') && !e.target.closest('#view .mk')) { e.preventDefault(); return run('axisdbl'); }   /* OC-03 */
    var n = e.target.closest && e.target.closest('.mk');
    if (n && n.__info) {
      AC.close(); var its = AC.items('mark', { info: n.__info, node: n }), it = its.filter(function (x) { return x.id === 'drill'; })[0] || its.filter(function (x) { return x.id === 'breakdown'; })[0];
      if (it) { e.preventDefault(); it.run(); } else A.toast('Nothing lower to drill into from ' + String(n.__info.say).split(':')[0]);
    }
  });
  document.addEventListener('keydown', function (e) {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return; var k = e.key.toLowerCase();
    if (k === 's') { e.preventDefault(); DO.qsave(); } else if (k === 'o') { e.preventDefault(); DO.owndata({}); }
  });
  window.SUITE_QUICK = { afterPaint: function () { bar(); tabs(); }, run: run };
})();
