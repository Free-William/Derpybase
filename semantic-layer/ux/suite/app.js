/* The suite's shell: auto-hiding top menu (the anchor), right panel that pops out, shelves, drag and drop,
   dataset chooser, context menus (list or radial, by look), year scrubber, one-press undo. Menus and looks are rows. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, $ = function (q, r) { return (r || document).querySelector(q); };
  var store = window.localStorage || { getItem: function () { return null; }, setItem: function () {} };
  var qs = new URLSearchParams(location.search);
  var st = {
    ds: qs.get('ds') || 'school', viz: qs.get('viz') || '', enc: parseEnc(qs.get('enc')), filters: [], year: null,
    look: qs.get('look') || store.getItem('suite.look') || 'desk', panel: store.getItem('suite.panel') || 'open', tab: 'fields',
    pin: store.getItem('suite.pin') === '1', sound: !!(window.FEEL && window.FEEL.sound),
    calm: store.getItem('suite.motion') === 'off' || matchMedia('(prefers-reduced-motion: reduce)').matches,
    mode: qs.get('mode') === 'edit' ? 'edit' : 'use'   /* use: work with the data; edit: arrange the suite itself (Will, 2026-12-16) */
  };
  var undo = [], playing = null, last = null;
  function parseEnc(s) { var o = {}; (s || '').split(';').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  function snap() { return JSON.stringify({ ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year, sort: st.sort }); }
  function push() { undo.push(snap()); if (undo.length > 60) undo.shift(); }
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function kindGlyph(k) { return { measure: '#', dim: 'Abc', time: '◷', label: '⌁', level: '⋔', from: '⇥', to: '⇤' }[k] || '?'; }

  /* ---- sound: soft, original, off until turned on (remembered) ---- */
  var CUE = { pick: 'tap', drop: 'snap', open: 'open', undo: 'unsnap', err: 'refuse' };
  function blip(kind) { if (window.FEEL) window.FEEL.play(CUE[kind] || 'tap', { force: true }); }   /* feel.js: the one engine and the one remembered sound switch */

  /* ---- look: CSS variables and feel from looks.csv ---- */
  function applyLook() {
    var L = S.byId('looks', st.look) || R.looks[0], root = document.documentElement;
    L.vars.split(';').forEach(function (kv) { var i = kv.indexOf(':'); if (i > 0) root.style.setProperty(kv.slice(0, i).trim(), kv.slice(i + 1).trim()); });
    root.style.setProperty('--ease', L.ease); root.style.setProperty('--ms', (st.calm ? 0 : +L.ms) + 'ms');
    document.body.dataset.look = L.id; document.body.dataset.calm = st.calm ? '1' : '0';
    document.body.dataset.panel = st.panel; document.body.dataset.pin = st.pin ? '1' : '0'; document.body.dataset.mode = st.mode;
    store.setItem('suite.look', st.look);
  }

  /* ---- top menu (menu.csv) ---- */
  function buildMenu() {
    var bar = $('#menubar'); bar.innerHTML = '';
    var brand = h('span', 'brand', 'DERPYBase Studio', bar); brand.title = 'The suite. Demos are in the gallery.';
    var mb = h('button', 'modeb m-' + st.mode, st.mode === 'edit' ? '✎ Editing' : '▶ Using', bar); mb.title = st.mode === 'edit' ? 'Editing the suite itself. Press E to go back to using it.' : 'Using the data. Press E to edit the suite itself.'; mb.onclick = function () { act('mode'); };
    var groups = [], MC = (function () { try { return JSON.parse(store.getItem('suite.menucustom')) || {}; } catch (e) { return {}; } })(); R.menu.forEach(function (m) { if (groups.indexOf(m.menu) < 0) groups.push(m.menu); });
    if (MC.order && MC.order.length) groups.sort(function (a, b) { var i = MC.order.indexOf(a), j = MC.order.indexOf(b); return (i < 0 ? 99 : i) - (j < 0 ? 99 : j); });
    groups.forEach(function (gname) {
      if ((MC.hidden || []).indexOf(gname) >= 0 && st.mode !== 'edit') return;
      var wrap = h('div', 'mgroup' + ((MC.hidden || []).indexOf(gname) >= 0 ? ' hid' : ''), null, bar), btn = h('button', 'mbtn', gname, wrap), list = h('div', 'mlist', null, wrap);
      btn.addEventListener('contextmenu', function (e) { e.preventDefault(); if (st.mode === 'edit') SUITE_ACTIONS.open('menu', { menu: gname }, e.clientX, e.clientY + 10); else toast('Press E to edit the menu itself'); });
      btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', 'false');
      btn.onclick = function () { var open = wrap.classList.toggle('open'); btn.setAttribute('aria-expanded', open); bar.querySelectorAll('.mgroup').forEach(function (w) { if (w !== wrap) w.classList.remove('open'); }); blip('open'); };
      R.menu.filter(function (m) { return m.menu === gname; }).forEach(function (m) {
        if (m.do === 'nubs') { R.nubs.forEach(function (n) { item(list, (SUITE_FIELDS.scheme().scheme === n.scheme ? '● ' : '○ ') + n.label, '', n.why, function () { SUITE_FIELDS.setScheme(n.scheme); buildMenu(); paint(); toast(n.label); }); }); return; }
        if (m.do === 'mode') { [['use', 'Use: explore the data', 'Right-click follows the data: filters, drill, why, lineage, likely next steps'], ['edit', 'Edit: arrange the suite', 'Right-click a field, shelf, menu or the view to rename, group, hide or give it a key']].forEach(function (x) { item(list, (st.mode === x[0] ? '● ' : '○ ') + x[1], x[0] === 'edit' ? 'E' : '', x[2], function () { setMode(x[0]); }); }); return; }
        if (m.do === 'looks') { R.looks.forEach(function (L) { item(list, (st.look === L.id ? '● ' : '○ ') + L.title, '', L.about, function () { setLook(L.id); }); }); return; }
        var label = m.label + (m.do === 'motion' ? (st.calm ? ' ✓' : '') : m.do === 'sound' ? (st.sound ? ': on' : ': off') : m.do === 'pinmenu' ? (st.pin ? ' ✓' : '') : '');
        item(list, label, m.key, m.about, function () { act(m.do); });
      });
    });
    h('span', 'spacer', null, bar);
    var crumb = h('span', 'crumb', null, bar); crumb.id = 'crumb';
    var pin = h('button', 'mbtn pinb', st.pin ? '📌' : '⌃', bar); pin.title = st.pin ? 'Let the menu hide itself' : 'Keep the menu showing'; pin.onclick = function () { act('pinmenu'); };
    function item(list, label, key, about, fn) {
      var b = h('button', 'mitem', null, list); h('span', null, label, b); if (key) h('kbd', null, key, b); b.title = about || '';
      b.onclick = function () { bar.querySelectorAll('.mgroup').forEach(function (w) { w.classList.remove('open'); }); fn(); };
    }
    crumbs();
  }
  function crumbs() { var c = $('#crumb'); if (!c) return; var d = S.byId('datasets', st.ds), v = S.byId('viz', st.viz); c.textContent = d.title + ' › ' + (v ? v.title : ''); }
  var hideT = null;
  function showMenu(on) { clearTimeout(hideT); if (on) document.body.classList.add('menu-on'); else if (!st.pin) hideT = setTimeout(function () { if (!$('#menubar').matches(':hover') && !$('#menubar').contains(document.activeElement)) { document.body.classList.remove('menu-on'); $('#menubar').querySelectorAll('.mgroup').forEach(function (w) { w.classList.remove('open'); }); } }, 900); }

  function act(what) {
    if (what === 'chooser') return chooser(true);
    if (what === 'source') { setTab('source'); return openPanel(); }
    if (what === 'views') { setTab('views'); return openPanel(); }
    if (what === 'csv') return downloadCsv();
    if (what === 'undo') return doUndo();
    if (what === 'clear') { push(); st.filters = []; return paint('Filters cleared'); }
    if (what === 'motion') { st.calm = !st.calm; store.setItem('suite.motion', st.calm ? 'off' : 'on'); applyLook(); buildMenu(); return toast(st.calm ? 'Motion reduced' : 'Motion on'); }
    if (what === 'sound') { st.sound = !st.sound; if (window.FEEL) window.FEEL.setSound(st.sound); buildMenu(); return toast(st.sound ? 'Sound on (soft clicks)' : 'Sound off'); }
    if (what === 'panel') { st.panel = st.panel === 'open' ? 'rail' : 'open'; store.setItem('suite.panel', st.panel); applyLook(); return setTimeout(paint, st.calm ? 0 : 260); }
    if (what === 'pinmenu') { st.pin = !st.pin; store.setItem('suite.pin', st.pin ? '1' : '0'); applyLook(); buildMenu(); return showMenu(true); }
    if (what === 'palette') return SUITE_ACTIONS.palette();
    if (what === 'mode') return setMode(st.mode === 'edit' ? 'use' : 'edit');
    if (what === 'gallery') { location.href = 'gallery.html'; return; }
    if (what === 'model') return SUITE_WORK.openModelModal();
    if (what === 'querypanel') return SUITE_WORK.openQueryPanel();
    if (what === 'newcalc') return SUITE_WORK.openCalcModal();
    if (what === 'newparam') return SUITE_WORK.openParamModal();
    if (what === 'rls') return SUITE_WORK.openRLSModal();
    if (what === 'savewb') return SUITE_WORK.openSaveModal();
    if (what === 'exportdlg') return SUITE_WORK.openExportModal();
    if (what === 'formatdlg') return SUITE_WORK.openFormatModal();
    if (what === 'tooltipdlg') return SUITE_WORK.openTooltipModal();
    if (what === 'newsheet') return SUITE_WORK.addSheet();
    if (what === 'newdash') return SUITE_WORK.addDashboard();
    if (what === 'reset') { st.look = 'desk'; st.panel = 'open'; st.pin = true; st.calm = matchMedia('(prefers-reduced-motion: reduce)').matches; ['suite.look', 'suite.panel', 'suite.motion'].forEach(function (k) { store.setItem(k, ''); }); store.setItem('suite.pin', '1'); applyLook(); buildMenu(); showMenu(true); paint(); return toast('Back to the plain look and layout'); }
  }
  function setMode(m) { st.mode = m; applyLook(); buildMenu(); paint(); toast(m === 'edit' ? 'Editing the suite: right-click a field, shelf, menu or the view to rename, group, hide or give it a key. E goes back.' : 'Using the suite: right-click follows the data'); blip('open'); }
  function setLook(id) { st.look = id; applyLook(); buildMenu(); paint(); toast(S.byId('looks', id).title + ': ' + S.byId('looks', id).about); }

  /* ---- right panel: Fields / Views / Source ---- */
  function setTab(t) { st.tab = t; if (t === 'detail') { var dt = document.querySelector('#tabs [data-t=detail]'); if (dt) dt.classList.remove('news'); } document.querySelectorAll('#tabs button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.t === t); }); document.querySelectorAll('.pane').forEach(function (p) { p.hidden = p.dataset.t !== t; }); }
  function openPanel() { if (st.panel !== 'open') act('panel'); }
  function buildPanel() {
    var d = S.byId('datasets', st.ds), fl = $('#pane-fields'); fl.innerHTML = '';
    var head = h('button', 'dshead', null, fl); h('b', null, d.title, head); h('span', 'badge k-' + d.kind, d.kind, head); h('small', null, d.n + ' rows · change ▸', head); head.onclick = function () { chooser(true); };
    var C = SUITE_FIELDS.custom(), keyOf = {}; Object.keys(C.keys).forEach(function (k) { keyOf[C.keys[k]] = k; });
    if (st.mode === 'edit') h('p', 'hint edithint', 'Editing: right-click a field to rename it, put it in a folder, pin it, hide it or give it a key. Hidden fields show faded here only.', fl);
    var grOpts = { search: window.SUITE_WORK ? SUITE_WORK.W.search : '', groupBy: window.SUITE_SEM ? SUITE_SEM.st().groupBy : 'kind' };
    var grList = SUITE_FIELDS.groups(S.fieldsOf(st.ds), st.mode === 'edit', grOpts);
    var flatVis = []; grList.forEach(function (gr) { gr[1].forEach(function (f) { flatVis.push(f.field); }); });
    grList.forEach(function (gr) {
      var fs = gr[1];
      var fg = h('div', 'fgroup', gr[0], fl); fg.dataset.folder = gr[0].replace(/^▸\s*/, '');
      fs.forEach(function (f) {
        /* one renderer for a field wherever it appears: this pane, a menu's header, the connections chart's nodes */
        var used = Object.keys(st.enc).filter(function (k) { return String(st.enc[k]).split(',').indexOf(f.field) >= 0; });
        var sel = window.SUITE_WORK && SUITE_WORK.W.selFields.indexOf(f.field) >= 0;
        var chip = SUITE_FIELDS.chip(f, { used: used, key: keyOf[f.field], selected: sel }); fl.appendChild(chip); chip.tabIndex = 0; chip.setAttribute('role', 'button');
        chip.setAttribute('aria-label', SUITE_FIELDS.label(f) + ', ' + f.kind + '. Drag onto a shelf or the view, Ctrl+Click to multi-select, or press Enter for options');
        chip.addEventListener('pointerenter', function () { SUITE_ACTIONS.point('field', { field: f.field }); }); chip.addEventListener('focus', function () { SUITE_ACTIONS.point('field', { field: f.field }); });
        chip.addEventListener('click', function (e) { if (window.SUITE_WORK) SUITE_WORK.handleFieldClick(e, f.field, flatVis); });
        dragSource(chip, { field: f.field });
        chip.addEventListener('keydown', function (e) {
          if (e.key === 'Enter') { e.preventDefault(); if (e.shiftKey) { SUITE_ACTIONS.DO.puton({ field: f.field }); } else { var r = chip.getBoundingClientRect(); SUITE_ACTIONS.open('field', { field: f.field }, r.left - 10, r.top + r.height / 2); } }
          else if (e.key === ' ') { e.preventDefault(); if (window.SUITE_WORK) SUITE_WORK.handleFieldClick({ ctrlKey: true, preventDefault: function () {}, stopPropagation: function () {} }, f.field, flatVis); }
          else if (e.key === 'F2') { e.preventDefault(); SUITE_ACTIONS.DO.rename({ field: f.field }); }
          else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            var allC = [].slice.call(fl.querySelectorAll('.chip:not([hidden])')), ix = allC.indexOf(chip), nx = allC[e.key === 'ArrowDown' ? ix + 1 : ix - 1];
            if (nx) nx.focus();
          }
        });
        chip.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('field', { field: f.field }, e.clientX, e.clientY); });
      });
    });
    if (window.SUITE_WORK) SUITE_WORK.augmentFieldsPane(fl);
    var vw = $('#pane-views'); vw.innerHTML = '';
    h('p', 'hint', 'Every view this dataset can make. Drag one onto the canvas or press it.', vw);
    S.fits(st.ds).forEach(function (v) {
      var card = h('button', 'vcard' + (v.id === st.viz ? ' cur' : ''), null, vw); card.dataset.viz = v.id;
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); card.appendChild(svg);
      S.render(svg, st.ds, v.id, {}, { mini: true, W: 132, H: 80, look: st.look });
      var t = h('div', 'vt', null, card); h('b', null, v.glyph + ' ' + v.title, t); h('small', null, v.question, t);
      card.title = v.about; card.onclick = function () { setViz(v.id, {}); };
      dragSource(card, { viz: v.id });
    });
    if (window.SUITE_WORK) SUITE_WORK.augmentViewsPane(vw);
    var sp = $('#pane-source'); sp.innerHTML = '';
    h('h3', null, d.title, sp); h('p', null, d.blurb, sp);
    var dl = h('dl', null, null, sp);
    [['Kind', d.kind + (d.kind !== 'real' ? ' (fields marked synthetic are seeded, invented values)' : '')], ['Grain', d.grain], ['Rows', d.n], ['Licence', d.licence], ['Credit', d.credit], ['Held rows', d.holds || '0']].forEach(function (p) { h('dt', null, p[0], dl); h('dd', null, p[1], dl); });
    if (d.source_url) { var a = h('a', null, 'Open the source ↗', sp); a.href = d.source_url; a.target = '_blank'; a.rel = 'noopener'; }
    SUITE_FIELDS.connections(sp, st.ds);
    var tb = h('table', 'ftab', null, sp), tr = h('tr', null, null, tb); ['Field', 'Kind', 'From'].forEach(function (x) { h('th', null, x, tr); });
    S.fieldsOf(st.ds).forEach(function (f) { var r = h('tr', null, null, tb); h('td', null, f.label, r); h('td', null, f.kind + (f.synthetic === '1' ? ' · syn' : ''), r); h('td', null, f.source_field || '', r); });
  }

  /* ---- shelves on the stage: the current view's slots, each a drop target ---- */
  function buildShelves() {
    var sh = $('#shelves'); sh.innerHTML = ''; var v = S.byId('viz', st.viz);
    S.slotsOf(v).forEach(function (s) {
      var name = { x: 'Columns', y: v.id === 'sankey' || v.id === 'treemap' || v.id === 'sunburst' || v.id === 'tree' ? 'Size' : 'Rows', color: 'Colour', size: 'Size', detail: 'Label', from: 'From', to: 'To', levels: 'Levels' }[s.slot] || s.slot;
      var shelf = h('div', 'shelf' + (s.opt ? ' opt' : ''), null, sh); shelf.dataset.slot = s.slot; shelf.dataset.kinds = s.kinds.join('|');
      h('span', 'sname', name, shelf); SUITE_FIELDS.sockets(shelf, s.kinds);
      shelf.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('shelf', { slot: s.slot, shelf: shelf }, e.clientX, e.clientY); });
      shelf.addEventListener('pointerenter', function () { SUITE_ACTIONS.point('shelf', { slot: s.slot, shelf: shelf }); });
      String(last.enc[s.slot] || '').split(',').filter(function (x) { return x && x !== '-'; }).forEach(function (fname) {
        var f = S.fieldOf(st.ds, fname), pill = h('span', 'pill kind-' + f.kind, SUITE_FIELDS.label(f), shelf); pill.dataset.field = fname; var pn = SUITE_FIELDS.nub(f); if (pn) pill.appendChild(pn);
        pill.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); SUITE_ACTIONS.open('shelf', { slot: s.slot, shelf: shelf, data: [fname] }, e.clientX, e.clientY); }); pill.tabIndex = 0; pill.title = 'Drag off to remove, or drag to another shelf';
        dragSource(pill, { field: fname, from: s.slot });
        pill.addEventListener('keydown', function (e) { if (e.key === 'Delete' || e.key === 'Backspace') { removeFrom(s.slot); } });
      });
      if (!last.enc[s.slot] || last.enc[s.slot] === '-') h('span', 'empty', s.opt ? 'drop to add' : 'drop a field', shelf);
    });
    if (window.SUITE_WORK) SUITE_WORK.augmentShelves(sh);
  }

  /* ---- drag and drop with pointer events (mouse, pen and touch), with a ghost and live drop hints ---- */
  var drag = null;
  function dragSource(node, payload) {
    node.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      var sx = e.clientX, sy = e.clientY, started = false;
      function move(ev) {
        if (!started && Math.hypot(ev.clientX - sx, ev.clientY - sy) < 6) return;
        if (!started) {
          started = true;
          var multi = payload.field && !payload.from && window.SUITE_WORK && SUITE_WORK.W.selFields.length > 1 && SUITE_WORK.W.selFields.indexOf(payload.field) >= 0 ? SUITE_WORK.W.selFields.slice() : null;
          var pl = multi ? { field: payload.field, fields: multi } : payload;
          var glabel = multi ? (multi.length + ' fields: ' + multi.slice(0, 3).map(function (fn) { return S.fieldOf(st.ds, fn).label; }).join(', ')) : (payload.field ? S.fieldOf(st.ds, payload.field).label : S.byId('viz', payload.viz).glyph + ' ' + S.byId('viz', payload.viz).title);
          drag = { p: pl, ghost: h('div', 'ghost', glabel, document.body) }; document.body.classList.add('dragging'); hintTargets(pl); blip('pick');
        }
        drag.ghost.style.transform = 'translate(' + (ev.clientX + 12) + 'px,' + (ev.clientY + 8) + 'px)';
        document.querySelectorAll('.hot').forEach(function (n) { n.classList.remove('hot'); });
        var t = target(ev.clientX, ev.clientY); if (t) t.classList.add('hot');
      }
      function up(ev) {
        document.removeEventListener('pointermove', move); document.removeEventListener('pointerup', up);
        if (!started) return;
        var t = target(ev.clientX, ev.clientY); drag.ghost.remove(); document.body.classList.remove('dragging');
        document.querySelectorAll('.hot,.can,.cant').forEach(function (n) { n.classList.remove('hot', 'can', 'cant'); });
        var p = drag.p; drag = null; dropOn(t, p);
      }
      document.addEventListener('pointermove', move); document.addEventListener('pointerup', up);
    });
  }
  function target(x, y) { var n = document.elementFromPoint(x, y); return n && (n.closest('.shelf') || n.closest('.fgroup') || n.closest('#stage') || n.closest('#panel')); }
  function hintTargets(p) {
    var f = p.field && S.fieldOf(st.ds, p.field);
    document.querySelectorAll('.shelf').forEach(function (s) { s.classList.add(f && s.dataset.kinds.split('|').indexOf(f.kind) >= 0 ? 'can' : 'cant'); });
    $('#stage').classList.add('can');
  }
  function dropOn(t, p) {
    if (!t) return;
    if (p.viz) { if (t.id === 'stage' || t.closest('#stage')) setViz(p.viz, {}); return; }
    if (p.fields && p.fields.length > 1) {
      if (t.classList.contains('fgroup') && window.SUITE_SEM) {
        var fName = t.dataset.folder;
        p.fields.forEach(function (fn) { SUITE_SEM.setFolder(st.ds, fn, fName); });
        blip('drop'); return paint('Moved ' + p.fields.length + ' fields to ' + fName);
      }
      if (t.id === 'stage' || t.closest('#stage')) { blip('drop'); return SUITE_WORK.putMultiFields(p.fields); }
    }
    var f = S.fieldOf(st.ds, p.field);
    if (t.classList.contains('fgroup') && window.SUITE_SEM && !p.from) {
      var fn2 = t.dataset.folder; SUITE_SEM.setFolder(st.ds, p.field, fn2); blip('drop'); return paint('Moved ' + f.label + ' to ' + fn2);
    }
    if (t.id === 'panel') { if (p.from) removeFrom(p.from); return; }
    if (t.classList.contains('shelf')) {
      if (t.dataset.slot === 'filters' && window.SUITE_WORK) { blip('open'); return SUITE_WORK.openFilterDialog(p.field); }
      if (t.dataset.slot === 'pages' && window.SUITE_WORK) { var sh = SUITE_WORK.curSheet(); if (sh) sh.pagesField = p.field; blip('drop'); return paint('Pages shelf: ' + f.label); }
      if (t.dataset.kinds.split('|').indexOf(f.kind) < 0) { blip('err'); return toast(f.label + ' is a ' + f.kind + '; ' + t.querySelector('.sname').textContent + ' takes ' + t.dataset.kinds.replace(/\|/g, ' or ')); }
      push(); var enc = Object.assign({}, last.enc); if (p.from) delete enc[p.from];
      for (var k in enc) if (enc[k] === p.field) delete enc[k];
      enc[t.dataset.slot] = p.field; st.enc = enc; blip('drop'); return paint(f.label + ' on ' + t.querySelector('.sname').textContent);
    }
    if (t.id === 'stage') {   /* dropped on the view itself: keep the view if the field fits it, else pick the best view that uses it */
      push(); var v = S.byId('viz', st.viz), slot = S.slotsOf(v).filter(function (s) { return s.kinds.indexOf(f.kind) >= 0 && !s.many; }).sort(function (a, b) { return (last.enc[a.slot] ? 1 : 0) - (last.enc[b.slot] ? 1 : 0); })[0];
      if (slot) { var e2 = Object.assign({}, last.enc); e2[slot.slot] = p.field; st.enc = e2; blip('drop'); return paint(f.label + ' → ' + slot.slot); }
      var alt = S.fits(st.ds).filter(function (vv) { return S.slotsOf(vv).some(function (s) { return s.kinds.indexOf(f.kind) >= 0; }); })[0];
      if (alt) { var e3 = {}; S.slotsOf(alt).some(function (s) { if (s.kinds.indexOf(f.kind) >= 0) { e3[s.slot] = p.field; return true; } }); setViz(alt.id, e3, true); }
    }
  }
  function removeFrom(slot) { push(); var e = Object.assign({}, last.enc), s = S.slotsOf(S.byId('viz', st.viz)).filter(function (x) { return x.slot === slot; })[0]; if (s && s.opt) e[slot] = '-'; else { delete e[slot]; toast('That shelf needs a field, so the suite picked the next one that fits'); } st.enc = e; blip('undo'); paint('Removed from ' + slot); }

  /* ---- context menus: list (Desk) or radial ring (Arcade), from the look row ---- */
  function closeMenu() { if (window.SUITE_ACTIONS) SUITE_ACTIONS.close(); }

  /* ---- dataset chooser: every dataset as a card with a live preview and its source ---- */
  function chooser(on) {
    var c = $('#chooser'); c.hidden = !on; if (!on) return;
    var grid = $('#dsgrid'); grid.innerHTML = '';
    R.datasets.forEach(function (d) {
      if (d.hidden) return;
      var card = h('button', 'dscard' + (d.id === st.ds ? ' cur' : ''), null, grid);
      var best = (d.best_for || '').split('|')[0], svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); card.appendChild(svg);
      S.render(svg, d.id, best, {}, { mini: true, W: 260, H: 120, look: st.look });
      var t = h('div', 'dst', null, card); h('b', null, d.title, t); h('span', 'badge k-' + d.kind, d.kind, t);
      h('p', null, d.blurb, card);
      var meta = h('div', 'dsm', null, card); h('span', null, d.n + ' rows', meta); h('span', null, d.licence, meta);
      h('div', 'dsbest', 'Best for: ' + (d.best_for || '').split('|').map(function (v) { return S.byId('viz', v).title; }).join(', '), card);
      h('div', 'dsfits', S.fits(d.id).length + ' views fit', card);
      card.onclick = function () { pickDataset(d.id); };
    });
    blip('open'); setTimeout(function () { var cur = $('.dscard.cur') || $('.dscard'); cur && cur.focus(); }, 30);
  }
  function pickDataset(id) { push(); st.ds = id; st.enc = {}; st.filters = []; st.year = null; st.viz = (S.byId('datasets', id).best_for || 'table').split('|')[0]; chooser(false); blip('drop'); paint(S.byId('datasets', id).title + ': ' + S.fits(id).length + ' views fit. They are in the Views tab.'); buildMenu(); }
  function setViz(id, enc, keepFilters) { push(); st.viz = id; st.enc = enc || {}; if (!keepFilters) st.filters = st.filters; blip('drop'); paint(S.byId('viz', id).title + ': ' + S.byId('viz', id).question); }

  /* ---- paint ---- */
  function paint(msg) {
    if (!S.fit(st.ds, st.viz)) st.viz = (S.fits(st.ds)[0] || {}).id;
    var svg = $('#view'), sh = window.SUITE_WORK ? SUITE_WORK.curSheet() : null;
    last = S.render(svg, st.ds, st.viz, st.enc, {
      look: st.look, year: st.year, filters: st.filters, sort: st.sort,
      sortBy: sh && sh.sortBy, sortDir: sh && sh.sortDir, tableCalc: sh && sh.tableCalc,
      fmtCfg: sh && sh.fmtCfg, tableOpts: sh && sh.tableOpts, pagesField: sh && sh.pagesField
    });
    st.enc = last.enc; st.year = last.year;
    if (window.SUITE_WORK) SUITE_WORK.syncActiveSheetFromApp();
    var d = S.byId('datasets', st.ds), v = S.byId('viz', st.viz);
    var myT = (SUITE_FIELDS.custom().titles || {})[st.viz]; $('#ttl').textContent = myT || v.question.replace(/\?$/, '') + '?'; $('#ttl').title = myT ? 'Your title; the view asks: ' + v.question : '';
    $('#sub').textContent = d.title + (d.kind !== 'real' ? ' (' + d.kind + ')' : '') + ' · ' + v.title + (last.year != null ? ' · ' + last.year : '') + ' · ' + d.credit;
    var fb = $('#filters'); fb.innerHTML = '';
    st.filters.forEach(function (f, i) {
      var lbl = Array.isArray(f) ? (f[0] === '!' ? 'not ' + f[2] : f[0] === 'in' ? (S.fieldOf(st.ds, f[1]) || { label: f[1] }).label + ': ' + f[2].length + ' picked' : S.disp(st.ds, f[0], f[1]))
        : f.type === 'in' ? f.field + ': ' + (f.exclude ? 'excl ' : '') + f.values.length
        : f.type === 'wildcard' ? f.field + ' ' + f.op + ' "' + f.text + '"'
        : f.type === 'condition' ? f.field + ' ' + f.agg + '(' + f.measure + ')' + f.op + f.value
        : f.type === 'top' ? (f.dir === 'top' ? 'Top ' : 'Bottom ') + f.n + ' ' + f.field + (f.partitionBy ? ' / ' + f.partitionBy : '')
        : f.type === 'range' ? f.field + ' ≥ ' + f.min : 'Filter';
      var b = h('button', 'fchip', lbl + ' ✕', fb);
      b.onclick = function () { push(); st.filters.splice(i, 1); paint(); };
    });
    scrubber(); buildShelves(); buildPanel(); setTab(st.tab); crumbs(); wireMarks();
    if (window.SUITE_WORK) { SUITE_WORK.renderStageControls(); SUITE_WORK.renderSheetBar(); SUITE_WORK.wireCanvasBrush(); }
    if (window.SUITE_ACTIONS) SUITE_ACTIONS.afterPaint();
    var u = new URLSearchParams({ ds: st.ds, viz: st.viz, look: st.look, enc: Object.keys(st.enc).map(function (k) { return k + '=' + st.enc[k]; }).join(';') });
    history.replaceState(null, '', '?' + u.toString());
    if (msg) toast(msg);
  }
  var saved = null;
  function D_filter(outs) { if (!outs.length) return; saved = S.D[st.ds]; S.D[st.ds] = saved.filter(function (r) { return outs.every(function (o) { return o[0] === 'in' ? o[2].indexOf(r[o[1]]) >= 0 : r[o[1]] !== o[2]; }); }); }
  function D_unfilter() { if (saved) { S.D[st.ds] = saved; saved = null; } }
  function scrubber() {
    var sc = $('#scrub'), tf = last.timeField; sc.hidden = !tf; if (!tf) return;
    var ts = S.times(S.D[st.ds], tf), r = $('#yr'); r.min = 0; r.max = ts.length - 1; r.value = ts.indexOf(last.year); $('#yrl').textContent = last.year;
    r.oninput = function () { st.year = ts[+r.value]; paint(); };
    $('#play').textContent = playing ? '❚❚' : '▶';
    $('#play').onclick = function () {
      if (playing) { clearInterval(playing); playing = null; $('#play').textContent = '▶'; return; }
      if (ts.indexOf(st.year) === ts.length - 1) st.year = ts[0];
      $('#play').textContent = '❚❚';
      playing = setInterval(function () { var i = ts.indexOf(st.year); if (i >= ts.length - 1) { clearInterval(playing); playing = null; paint(); return; } st.year = ts[i + 1]; paint(); }, st.calm ? 1400 : 700);
      paint();
    };
  }
  function wireMarks() {
    var tip = $('#tip'), allM = [].slice.call(document.querySelectorAll('#view .mk'));
    allM.forEach(function (n, idx) {
      var info = n.__info;
      n.addEventListener('pointerenter', function (e) { tip.hidden = false; tip.innerHTML = ''; tip.appendChild(SUITE_ACTIONS.tip(info, n)); place(e); n.classList.add('lit'); });
      n.addEventListener('pointermove', place);
      n.addEventListener('pointerleave', function () { tip.hidden = true; n.classList.remove('lit'); });
      n.addEventListener('focus', function () { var r = n.getBoundingClientRect(); tip.hidden = false; tip.textContent = info.say; tip.style.transform = 'translate(' + (r.right + 8) + 'px,' + r.top + 'px)'; SUITE_ACTIONS.point('mark', { info: info, node: n }); });
      n.addEventListener('blur', function () { tip.hidden = true; });
      n.addEventListener('click', function (e) {
        e.stopPropagation();
        if ((e.ctrlKey || e.metaKey) && window.SUITE_WORK) { SUITE_WORK.toggleMarkSelection(n); return; }
        SUITE_ACTIONS.open('mark', { info: info, node: n }, e.clientX, e.clientY);
      });
      n.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); SUITE_ACTIONS.open('mark', { info: info, node: n }, e.clientX, e.clientY); });
      n.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { var r = n.getBoundingClientRect(); SUITE_ACTIONS.open('mark', { info: info, node: n }, r.left + r.width / 2, r.top + r.height / 2); }
        else if (e.key === ' ' && window.SUITE_WORK) { e.preventDefault(); SUITE_WORK.toggleMarkSelection(n); }
        else if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); allM[(idx + 1) % allM.length].focus(); }
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); allM[(idx - 1 + allM.length) % allM.length].focus(); }
      });
    });
    function place(e) { tip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - 310) + 'px,' + Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8) + 'px)'; }
  }
  var toastT = null;
  function toast(msg) {
    var t = $('#toast'); t.innerHTML = ''; h('span', null, msg, t);
    if (undo.length) { var b = h('button', null, 'Undo', t); b.onclick = doUndo; }
    t.classList.add('in'); clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove('in'); }, 3600);
  }
  function doUndo() { if (!undo.length) return toast('Nothing to undo'); var s = JSON.parse(undo.pop()); Object.assign(st, s); blip('undo'); paint(); toast('Undone'); }
  function downloadCsv() {
    var rows = last.rows || S.D[st.ds], cols = Object.keys(rows[0] || {}), esc = function (v) { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([[cols.join(',')].concat(rows.map(function (r) { return cols.map(function (c) { return esc(r[c]); }).join(','); })).join('\n')], { type: 'text/csv' }));
    a.download = st.ds + '-' + st.viz + '.csv'; a.click();
  }

  /* ---- boot ---- */
  function boot() {
    applyLook(); buildMenu();
    if (!S.byId('datasets', st.ds)) st.ds = R.datasets[0].id;
    if (!st.viz || !S.byId('viz', st.viz)) st.viz = (S.byId('datasets', st.ds).best_for || 'table').split('|')[0];
    document.querySelectorAll('#tabs button').forEach(function (b) { b.onclick = function () { setTab(b.dataset.t); openPanel(); blip('open'); }; });
    $('#view').addEventListener('pointerenter', function (e) { if (!e.target.closest || !e.target.closest('.mk')) SUITE_ACTIONS.point('canvas', {}); });
    $('#view').addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('canvas', {}, e.clientX, e.clientY); });
    $('#rail-toggle').onclick = function () { act('panel'); };
    $('#chooser-close').onclick = function () { chooser(false); };
    $('#chooser').addEventListener('click', function (e) { if (e.target.id === 'chooser') chooser(false); });
    document.addEventListener('pointermove', function (e) { if (e.clientY < 10) showMenu(true); else if (e.clientY > 64 && document.body.classList.contains('menu-on')) showMenu(false); });
    $('#menubar').addEventListener('focusin', function () { showMenu(true); });
    $('#menubar').addEventListener('focusout', function () { showMenu(false); });
    $('#lip').onclick = function () { showMenu(true); $('#menubar .mbtn').focus(); };
    document.addEventListener('pointerdown', function (e) { if (!e.target.closest('.ctx')) closeMenu(); if (!e.target.closest('#menubar')) $('#menubar').querySelectorAll('.mgroup').forEach(function (w) { w.classList.remove('open'); }); });
    document.addEventListener('keydown', function (e) {
      var typing = /INPUT|TEXTAREA/.test((e.target || {}).tagName) && e.target.type !== 'range';
      if (e.key === 'Escape') { closeMenu(); chooser(false); }
      if ((e.ctrlKey || e.metaKey) && e.key === 'z') { e.preventDefault(); return doUndo(); }
      if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); return window.SUITE_WORK && SUITE_WORK.saveWorkbook(); }
      if ((e.ctrlKey || e.metaKey) && e.key === '0') { e.preventDefault(); return act('reset'); }
      if (typing || e.ctrlKey || e.metaKey || e.altKey) { if (e.key === 'Alt') { e.preventDefault(); showMenu(true); $('#menubar .mbtn').focus(); } return; }
      var ck = SUITE_FIELDS.custom().keys[e.key.toLowerCase()];
      if (ck && S.fieldOf(st.ds, ck)) { e.preventDefault(); return SUITE_ACTIONS.DO.puton({ field: ck }); }
      if (e.key === 'e' || e.key === 'E') return act('mode');
      if (e.key === '/') { e.preventDefault(); return SUITE_ACTIONS.palette(); }
      if (e.key === 'q' || e.key === 'Q') return act('querypanel');
      if (e.key === 'm' || e.key === 'M') return act('model');
      if (e.key === 'f' || e.key === 'F') { setTab('fields'); openPanel(); var fs_ = $('#field-search'); if (fs_) { e.preventDefault(); fs_.focus(); } return; }
      if (e.key === 'd' || e.key === 'D') act('chooser'); if (e.key === 'v' || e.key === 'V') act('views'); if (e.key === 'g' || e.key === 'G') act('gallery'); if (e.key === '\\') act('panel');
    });
    var ro = new ResizeObserver(function () { if (last) paint(); }); ro.observe($('#stage'));
    if (window.SUITE_WORK) SUITE_WORK.initSheets();
    if (st.pin) showMenu(true); else { document.body.classList.add('menu-on'); setTimeout(function () { showMenu(false); }, 2200); }
    if (!(window.SUITE_WORK && SUITE_WORK.tryRestoreHashOrSaved())) paint();
    if (qs.get('choose') === '1') chooser(true);
  }
  window.SUITE_APP = { h: h, push: push, toast: toast, setTab: setTab, openPanel: openPanel, blip: blip, last: function () { return last; }, st: st, act: act, paint: paint, chooser: chooser, pickDataset: pickDataset, setViz: setViz, dropOn: dropOn, setLook: setLook, setMode: setMode, buildMenu: buildMenu, buildPanel: buildPanel, removeFrom: removeFrom };
  boot();
})();
