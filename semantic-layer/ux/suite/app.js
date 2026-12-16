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
    pin: store.getItem('suite.pin') === '1', sound: store.getItem('suite.sound') === '1',
    calm: store.getItem('suite.motion') === 'off' || matchMedia('(prefers-reduced-motion: reduce)').matches
  };
  var undo = [], playing = null, last = null;
  function parseEnc(s) { var o = {}; (s || '').split(';').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  function snap() { return JSON.stringify({ ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year }); }
  function push() { undo.push(snap()); if (undo.length > 60) undo.shift(); }
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function kindGlyph(k) { return { measure: '#', dim: 'Abc', time: '◷', label: '⌁', level: '⋔', from: '⇥', to: '⇤' }[k] || '?'; }

  /* ---- sound: soft, original, off until turned on (remembered) ---- */
  var ac = null;
  function blip(kind) {
    if (!st.sound) return;
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      var o = ac.createOscillator(), g = ac.createGain(), f = { pick: 520, drop: 660, open: 440, undo: 330, err: 196 }[kind] || 500;
      o.type = st.look === 'arcade' ? 'triangle' : 'sine'; o.frequency.setValueAtTime(f, ac.currentTime);
      o.frequency.exponentialRampToValueAtTime(f * (kind === 'undo' ? .7 : 1.5), ac.currentTime + .09);
      g.gain.setValueAtTime(.0001, ac.currentTime); g.gain.exponentialRampToValueAtTime(.06, ac.currentTime + .01); g.gain.exponentialRampToValueAtTime(.0001, ac.currentTime + .16);
      o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + .18);
    } catch (e) { /* no audio: silent is fine */ }
  }

  /* ---- look: CSS variables and feel from looks.csv ---- */
  function applyLook() {
    var L = S.byId('looks', st.look) || R.looks[0], root = document.documentElement;
    L.vars.split(';').forEach(function (kv) { var i = kv.indexOf(':'); if (i > 0) root.style.setProperty(kv.slice(0, i).trim(), kv.slice(i + 1).trim()); });
    root.style.setProperty('--ease', L.ease); root.style.setProperty('--ms', (st.calm ? 0 : +L.ms) + 'ms');
    document.body.dataset.look = L.id; document.body.dataset.calm = st.calm ? '1' : '0';
    document.body.dataset.panel = st.panel; document.body.dataset.pin = st.pin ? '1' : '0';
    store.setItem('suite.look', st.look);
  }

  /* ---- top menu (menu.csv) ---- */
  function buildMenu() {
    var bar = $('#menubar'); bar.innerHTML = '';
    var brand = h('span', 'brand', 'DERPYBase Studio', bar); brand.title = 'The suite. Demos are in the gallery.';
    var groups = []; R.menu.forEach(function (m) { if (groups.indexOf(m.menu) < 0) groups.push(m.menu); });
    groups.forEach(function (gname) {
      var wrap = h('div', 'mgroup', null, bar), btn = h('button', 'mbtn', gname, wrap), list = h('div', 'mlist', null, wrap);
      btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', 'false');
      btn.onclick = function () { var open = wrap.classList.toggle('open'); btn.setAttribute('aria-expanded', open); bar.querySelectorAll('.mgroup').forEach(function (w) { if (w !== wrap) w.classList.remove('open'); }); blip('open'); };
      R.menu.filter(function (m) { return m.menu === gname; }).forEach(function (m) {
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
    if (what === 'sound') { st.sound = !st.sound; store.setItem('suite.sound', st.sound ? '1' : '0'); buildMenu(); blip('pick'); return toast(st.sound ? 'Sound on (soft clicks)' : 'Sound off'); }
    if (what === 'panel') { st.panel = st.panel === 'open' ? 'rail' : 'open'; store.setItem('suite.panel', st.panel); applyLook(); return setTimeout(paint, st.calm ? 0 : 260); }
    if (what === 'pinmenu') { st.pin = !st.pin; store.setItem('suite.pin', st.pin ? '1' : '0'); applyLook(); buildMenu(); return showMenu(true); }
    if (what === 'gallery') { location.href = 'gallery.html'; return; }
    if (what === 'reset') { st.look = 'desk'; st.panel = 'open'; st.pin = true; st.calm = matchMedia('(prefers-reduced-motion: reduce)').matches; ['suite.look', 'suite.panel', 'suite.motion'].forEach(function (k) { store.setItem(k, ''); }); store.setItem('suite.pin', '1'); applyLook(); buildMenu(); showMenu(true); paint(); return toast('Back to the plain look and layout'); }
  }
  function setLook(id) { st.look = id; applyLook(); buildMenu(); paint(); toast(S.byId('looks', id).title + ': ' + S.byId('looks', id).about); }

  /* ---- right panel: Fields / Views / Source ---- */
  function setTab(t) { st.tab = t; document.querySelectorAll('#tabs button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.t === t); }); document.querySelectorAll('.pane').forEach(function (p) { p.hidden = p.dataset.t !== t; }); }
  function openPanel() { if (st.panel !== 'open') act('panel'); }
  function buildPanel() {
    var d = S.byId('datasets', st.ds), fl = $('#pane-fields'); fl.innerHTML = '';
    var head = h('button', 'dshead', null, fl); h('b', null, d.title, head); h('span', 'badge k-' + d.kind, d.kind, head); h('small', null, d.n + ' rows · change ▸', head); head.onclick = function () { chooser(true); };
    var groups = [['Dimensions', ['dim', 'label', 'level', 'from', 'to']], ['Time', ['time']], ['Measures', ['measure']]];
    groups.forEach(function (gr) {
      var fs = S.fieldsOf(st.ds).filter(function (f) { return gr[1].indexOf(f.kind) >= 0; }); if (!fs.length) return;
      h('div', 'fgroup', gr[0], fl);
      fs.forEach(function (f) {
        var chip = h('div', 'chip kind-' + f.kind, null, fl); chip.tabIndex = 0; chip.dataset.field = f.field; chip.setAttribute('role', 'button');
        chip.setAttribute('aria-label', f.label + ', ' + f.kind + '. Drag onto a shelf or the view, or press Enter for options');
        h('span', 'glyph', kindGlyph(f.kind), chip); h('span', 'nm', f.label, chip);
        if (f.unit) h('span', 'unit', f.unit, chip); if (f.synthetic === '1') h('span', 'syn', 'synthetic', chip).title = 'Seeded, invented values';
        var used = Object.keys(st.enc).filter(function (k) { return String(st.enc[k]).split(',').indexOf(f.field) >= 0; });
        if (used.length) h('span', 'on', used.join(' '), chip);
        h('div', 'about', (f.about || '') + (f.source_field ? ' · from ' + f.source_field : ''), chip);
        dragSource(chip, { field: f.field });
        chip.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); var r = chip.getBoundingClientRect(); fieldMenu(f.field, r.left - 10, r.top + r.height / 2); } });
        chip.addEventListener('contextmenu', function (e) { e.preventDefault(); fieldMenu(f.field, e.clientX, e.clientY); });
      });
    });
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
    var sp = $('#pane-source'); sp.innerHTML = '';
    h('h3', null, d.title, sp); h('p', null, d.blurb, sp);
    var dl = h('dl', null, null, sp);
    [['Kind', d.kind + (d.kind !== 'real' ? ' (fields marked synthetic are seeded, invented values)' : '')], ['Grain', d.grain], ['Rows', d.n], ['Licence', d.licence], ['Credit', d.credit], ['Held rows', d.holds || '0']].forEach(function (p) { h('dt', null, p[0], dl); h('dd', null, p[1], dl); });
    if (d.source_url) { var a = h('a', null, 'Open the source ↗', sp); a.href = d.source_url; a.target = '_blank'; a.rel = 'noopener'; }
    var tb = h('table', 'ftab', null, sp), tr = h('tr', null, null, tb); ['Field', 'Kind', 'From'].forEach(function (x) { h('th', null, x, tr); });
    S.fieldsOf(st.ds).forEach(function (f) { var r = h('tr', null, null, tb); h('td', null, f.label, r); h('td', null, f.kind + (f.synthetic === '1' ? ' · syn' : ''), r); h('td', null, f.source_field || '', r); });
  }

  /* ---- shelves on the stage: the current view's slots, each a drop target ---- */
  function buildShelves() {
    var sh = $('#shelves'); sh.innerHTML = ''; var v = S.byId('viz', st.viz);
    S.slotsOf(v).forEach(function (s) {
      var name = { x: 'Columns', y: v.id === 'sankey' || v.id === 'treemap' || v.id === 'sunburst' || v.id === 'tree' ? 'Size' : 'Rows', color: 'Colour', size: 'Size', detail: 'Label', from: 'From', to: 'To', levels: 'Levels' }[s.slot] || s.slot;
      var shelf = h('div', 'shelf' + (s.opt ? ' opt' : ''), null, sh); shelf.dataset.slot = s.slot; shelf.dataset.kinds = s.kinds.join('|');
      h('span', 'sname', name, shelf);
      String(last.enc[s.slot] || '').split(',').filter(function (x) { return x && x !== '-'; }).forEach(function (fname) {
        var f = S.fieldOf(st.ds, fname), pill = h('span', 'pill kind-' + f.kind, f.label, shelf); pill.tabIndex = 0; pill.title = 'Drag off to remove, or drag to another shelf';
        dragSource(pill, { field: fname, from: s.slot });
        pill.addEventListener('keydown', function (e) { if (e.key === 'Delete' || e.key === 'Backspace') { removeFrom(s.slot); } });
      });
      if (!last.enc[s.slot] || last.enc[s.slot] === '-') h('span', 'empty', s.opt ? 'drop to add' : 'drop a field', shelf);
    });
  }

  /* ---- drag and drop with pointer events (mouse, pen and touch), with a ghost and live drop hints ---- */
  var drag = null;
  function dragSource(node, payload) {
    node.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      var sx = e.clientX, sy = e.clientY, started = false;
      function move(ev) {
        if (!started && Math.hypot(ev.clientX - sx, ev.clientY - sy) < 6) return;
        if (!started) { started = true; drag = { p: payload, ghost: h('div', 'ghost', payload.field ? S.fieldOf(st.ds, payload.field).label : S.byId('viz', payload.viz).glyph + ' ' + S.byId('viz', payload.viz).title, document.body) }; document.body.classList.add('dragging'); hintTargets(payload); blip('pick'); }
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
  function target(x, y) { var n = document.elementFromPoint(x, y); return n && (n.closest('.shelf') || n.closest('#stage') || n.closest('#panel')); }
  function hintTargets(p) {
    var f = p.field && S.fieldOf(st.ds, p.field);
    document.querySelectorAll('.shelf').forEach(function (s) { s.classList.add(f && s.dataset.kinds.split('|').indexOf(f.kind) >= 0 ? 'can' : 'cant'); });
    $('#stage').classList.add('can');
  }
  function dropOn(t, p) {
    if (!t) return;
    if (p.viz) { if (t.id === 'stage' || t.closest('#stage')) setViz(p.viz, {}); return; }
    var f = S.fieldOf(st.ds, p.field);
    if (t.id === 'panel') { if (p.from) removeFrom(p.from); return; }
    if (t.classList.contains('shelf')) {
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
  function fieldMenu(fname, x, y) {
    var f = S.fieldOf(st.ds, fname), v = S.byId('viz', st.viz), items = [];
    S.slotsOf(v).forEach(function (s) { if (s.kinds.indexOf(f.kind) >= 0 && !s.many) items.push(['Put on ' + s.slot, function () { dropOn(document.querySelector('.shelf[data-slot="' + s.slot + '"]'), { field: fname }); }]); });
    S.fits(st.ds).filter(function (vv) { return vv.id !== st.viz && S.slotsOf(vv).some(function (s) { return s.kinds.indexOf(f.kind) >= 0; }); }).slice(0, 4).forEach(function (vv) {
      items.push([vv.glyph + ' ' + vv.title, function () { var e = {}; S.slotsOf(vv).some(function (s) { if (s.kinds.indexOf(f.kind) >= 0 && !s.many) { e[s.slot] = fname; return true; } }); setViz(vv.id, e, true); }]);
    });
    popMenu(f.label, items, x, y);
  }
  function markMenu(info, x, y) {
    var items = [];
    if (info.filt) items.push(['Keep only ' + info.filt[1], function () { push(); st.filters.push(info.filt); paint('Keeping only ' + info.filt[1]); }]);
    if (info.filt) items.push(['Leave out ' + info.filt[1], function () { push(); st.filters.push(['!', info.filt[0], info.filt[1]]); paint('Left out ' + info.filt[1]); }]);
    if (st.filters.length) items.push(['Clear filters', function () { act('clear'); }]);
    items.push(['Show the numbers', function () { setViz('table', {}, true); }]);
    popMenu(info.say, items, x, y);
  }
  function popMenu(title, items, x, y) {
    closeMenu(); var radial = (S.byId('looks', st.look) || {}).menu === 'radial', m = h('div', 'ctx ' + (radial ? 'radial' : 'list'), null, document.body);
    m.setAttribute('role', 'menu'); var tt = h('div', 'ctitle', radial ? String(title).split(/[:,]/)[0].slice(0, 28) : title, m); tt.title = title;
    items.forEach(function (it, i) {
      var b = h('button', 'citem', it[0], m); b.setAttribute('role', 'menuitem'); b.onclick = function () { closeMenu(); it[1](); };
      if (radial) { var a = -Math.PI / 2 + i * 2 * Math.PI / items.length, r = 118; b.style.setProperty('--dx', Math.cos(a) * r + 'px'); b.style.setProperty('--dy', Math.sin(a) * r + 'px'); }
    });
    var w = innerWidth, hh = innerHeight;
    m.style.left = Math.min(Math.max(radial ? 110 : 4, x), w - (radial ? 110 : 240)) + 'px'; m.style.top = Math.min(Math.max(radial ? 110 : 4, y), hh - (radial ? 110 : 40 + 34 * items.length)) + 'px';
    requestAnimationFrame(function () { m.classList.add('in'); var fb = m.querySelector('.citem'); if (fb) fb.focus(); });
    m.addEventListener('keydown', function (e) {
      var bs = [].slice.call(m.querySelectorAll('.citem')), i = bs.indexOf(document.activeElement);
      if (e.key === 'Escape') closeMenu(); if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); } if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
    });
    blip('open');
  }
  function closeMenu() { var m = $('.ctx'); if (m) m.remove(); }

  /* ---- dataset chooser: every dataset as a card with a live preview and its source ---- */
  function chooser(on) {
    var c = $('#chooser'); c.hidden = !on; if (!on) return;
    var grid = $('#dsgrid'); grid.innerHTML = '';
    R.datasets.forEach(function (d) {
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
    var svg = $('#view'), filters = st.filters.filter(function (f) { return f[0] !== '!'; }), outs = st.filters.filter(function (f) { return f[0] === '!'; });
    D_filter(outs);
    last = S.render(svg, st.ds, st.viz, st.enc, { look: st.look, year: st.year, filters: filters });
    D_unfilter();
    st.enc = last.enc; st.year = last.year;
    var d = S.byId('datasets', st.ds), v = S.byId('viz', st.viz);
    $('#ttl').textContent = v.question.replace(/\?$/, '') + '?';
    $('#sub').textContent = d.title + (d.kind !== 'real' ? ' (' + d.kind + ')' : '') + ' · ' + v.title + (last.year != null ? ' · ' + last.year : '') + ' · ' + d.credit;
    var fb = $('#filters'); fb.innerHTML = '';
    st.filters.forEach(function (f, i) { var b = h('button', 'fchip', (f[0] === '!' ? 'not ' + f[2] : f[1]) + ' ✕', fb); b.onclick = function () { push(); st.filters.splice(i, 1); paint(); }; });
    scrubber(); buildShelves(); buildPanel(); setTab(st.tab); crumbs(); wireMarks();
    var u = new URLSearchParams({ ds: st.ds, viz: st.viz, look: st.look, enc: Object.keys(st.enc).map(function (k) { return k + '=' + st.enc[k]; }).join(';') });
    history.replaceState(null, '', '?' + u.toString());
    if (msg) toast(msg);
  }
  var saved = null;
  function D_filter(outs) { if (!outs.length) return; saved = S.D[st.ds]; S.D[st.ds] = saved.filter(function (r) { return !outs.some(function (o) { return r[o[1]] === o[2]; }); }); }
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
    var tip = $('#tip');
    document.querySelectorAll('#view .mk').forEach(function (n) {
      var info = n.__info;
      n.addEventListener('pointerenter', function (e) { tip.hidden = false; tip.textContent = info.say; place(e); n.classList.add('lit'); });
      n.addEventListener('pointermove', place);
      n.addEventListener('pointerleave', function () { tip.hidden = true; n.classList.remove('lit'); });
      n.addEventListener('focus', function () { var r = n.getBoundingClientRect(); tip.hidden = false; tip.textContent = info.say; tip.style.transform = 'translate(' + (r.right + 8) + 'px,' + r.top + 'px)'; });
      n.addEventListener('blur', function () { tip.hidden = true; });
      n.addEventListener('click', function (e) { markMenu(info, e.clientX, e.clientY); });
      n.addEventListener('contextmenu', function (e) { e.preventDefault(); markMenu(info, e.clientX, e.clientY); });
      n.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var r = n.getBoundingClientRect(); markMenu(info, r.left + r.width / 2, r.top + r.height / 2); } });
    });
    function place(e) { tip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - 300) + 'px,' + (e.clientY + 14) + 'px)'; }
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
      if ((e.ctrlKey || e.metaKey) && e.key === '0') { e.preventDefault(); return act('reset'); }
      if (typing || e.ctrlKey || e.metaKey || e.altKey) { if (e.key === 'Alt') { e.preventDefault(); showMenu(true); $('#menubar .mbtn').focus(); } return; }
      if (e.key === 'd' || e.key === 'D') act('chooser'); if (e.key === 'v' || e.key === 'V') act('views'); if (e.key === 'g' || e.key === 'G') act('gallery'); if (e.key === '\\') act('panel');
    });
    var ro = new ResizeObserver(function () { if (last) paint(); }); ro.observe($('#stage'));
    if (st.pin) showMenu(true); else { document.body.classList.add('menu-on'); setTimeout(function () { showMenu(false); }, 2200); }
    paint(); if (qs.get('choose') === '1') chooser(true);
  }
  window.SUITE_APP = { st: st, act: act, paint: paint, chooser: chooser, pickDataset: pickDataset, setViz: setViz, dropOn: dropOn, setLook: setLook };
  boot();
})();
