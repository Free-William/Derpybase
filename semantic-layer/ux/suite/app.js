/* The suite's shell: auto-hiding top menu (the anchor), right panel that pops out, shelves, drag and drop,
   dataset chooser, context menus (list or radial, by look), year scrubber, one-press undo. Menus and looks are rows. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, $ = function (q, r) { return (r || document).querySelector(q); };
  var store = window.localStorage || { getItem: function () { return null; }, setItem: function () {} };
  var search0 = location.search, qs = new URLSearchParams(location.search);   /* search0: what the address held before the first paint rewrote it (views.js restores from it) */
  var st = {
    ds: qs.get('ds') || 'school', viz: qs.get('viz') || '', enc: parseEnc(qs.get('enc')), filters: [], year: null,
    look: qs.get('look') || store.getItem('suite.look') || 'desk', panel: store.getItem('suite.panel') || 'open', tab: 'fields',
    pin: store.getItem('suite.pin') === '1', sound: !!(window.FEEL && window.FEEL.sound),
    calm: store.getItem('suite.motion') === 'off' || matchMedia('(prefers-reduced-motion: reduce)').matches,
    ext: {},   /* OS/VW: select.js, filters.js, views.js, dash.js keep their state here so undo, URL and saved states carry it */
    mode: qs.get('mode') === 'edit' ? 'edit' : 'use'   /* use: work with the data; edit: arrange the suite itself (Will, 2026-12-16) */
  };
  var undo = [], redo = [], playing = null, last = { enc: {}, year: null, timeField: null, rows: [] }, painted = false, paintReq = 0, chooserObs = null;
  function parseEnc(s) { var o = {}; (s || '').split(';').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  /* R7-02: one undo stack for the view and the semantic layer. A snapshot also holds the stored model of the dataset (calculations, bins,
     groups, sets, parameters, aliases, hierarchies, renames, relationships: localStorage suite.custom.<ds>), the context picked and who is
     signed in; every write to them goes through semEdit, which pushes once per action (an action that already pushed is not pushed twice). */
  function semKeys() { return ['suite.custom.' + st.ds, 'suite.ctx', 'suite.user']; }
  function semSnap(extra) { var o = {}; semKeys().concat(extra || []).forEach(function (k) { try { o[k] = localStorage.getItem(k); } catch (e) { o[k] = null; } }); return o; }
  function snap(inverse) { return JSON.stringify({ ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year, sort: st.sort, ext: st.ext, sem: semSnap(inverse && Object.keys(JSON.parse(inverse).sem || {})) }); }
  var pushedNow = false, semNow = false;   /* in this tick: something pushed; a model write pushed (a push right after it is the same step) */
  function push() { if (semNow) return; redo.length = 0; undo.push(snap()); if (undo.length > 60) undo.shift(); if (!pushedNow) { pushedNow = true; setTimeout(function () { pushedNow = semNow = false; }, 0); } }
  function semEdit(key) {
    if (!pushedNow) { push(); semNow = true; }
    /* A relationship may live on the other table. Capture that store before its first
       write in this action, and carry the same keys into the inverse snapshot. */
    if (key && semKeys().indexOf(key) < 0 && undo.length) {
      var i = undo.length - 1, s = JSON.parse(undo[i]);
      if (!(key in s.sem)) { s.sem[key] = semSnap([key])[key]; undo[i] = JSON.stringify(s); }
    }
  }
  function restore(json) {   /* the view state, then the stored model; a change of who is signed in reloads the page with the stacks kept */
    var s = JSON.parse(json), sem = s.sem || {}, who = null; delete s.sem;
    try { who = localStorage.getItem('suite.user'); Object.keys(sem).forEach(function (k) { if (sem[k] == null) localStorage.removeItem(k); else localStorage.setItem(k, sem[k]); }); } catch (e) { }
    ['ds', 'viz', 'enc', 'filters', 'year', 'sort', 'ext'].forEach(function (k) { st[k] = s[k]; });   /* a key the snapshot left out (undefined) goes back to undefined too */
    if ('suite.user' in sem && sem['suite.user'] !== who) { keepStacks(); location.reload(); return false; }
    return true;
  }
  function defaultDataset() { var v = R.datasets.filter(function (x) { return !x.hidden; })[0]; return (v || R.datasets[0]).id; }
  function sanitizeDash(dash, dropId) {
    if (!dash || !Array.isArray(dash.sheets)) return { changed: false, activeDropped: false, nextSheet: null };
    var changed = false, activeDropped = false, kept = [], oldToNew = {};
    if (dash.fil && typeof dash.fil === 'object') {
      Object.keys(dash.fil).forEach(function (k) { if (k === dropId || !S.byId('datasets', k)) { delete dash.fil[k]; changed = true; } });
    }
    dash.sheets.forEach(function (sh, idx) {
      var sid = sh && sh.ds;
      if (!sid || sid === dropId || !S.byId('datasets', sid)) {
        changed = true;
        if (idx === dash.active) activeDropped = true;
      } else {
        oldToNew[idx] = kept.length;
        kept.push(sh);
      }
    });
    if (!changed) return { changed: false, activeDropped: false, nextSheet: null };
    dash.sheets = kept;
    if (dash.sel) {
      if (dash.sel.ds === dropId || !S.byId('datasets', dash.sel.ds) || !(dash.sel.from in oldToNew)) dash.sel = null;
      else dash.sel.from = oldToNew[dash.sel.from];
    }
    if (!kept.length) { dash.active = 0; dash.on = 0; dash.sel = null; dash.max = null; return { changed: true, activeDropped: activeDropped, nextSheet: null }; }
    dash.active = (dash.active in oldToNew) ? oldToNew[dash.active] : Math.min(dash.active || 0, kept.length - 1);
    if (dash.max != null) dash.max = (dash.max in oldToNew) ? oldToNew[dash.max] : (kept.length >= 2 ? dash.active : null);
    if (kept.length < 2) { dash.on = 0; dash.sel = null; dash.max = null; }
    return { changed: true, activeDropped: activeDropped, nextSheet: kept[dash.active] || null };
  }
  function sanitizeSnap(json, dropId) {
    try {
      var s = JSON.parse(json);
      if (!s || !s.ds || s.ds === dropId || !S.byId('datasets', s.ds)) return null;
      if (dropId && s.sem && ('suite.custom.' + dropId) in s.sem) delete s.sem['suite.custom.' + dropId];
      if (s.ext && s.ext.dash) sanitizeDash(s.ext.dash, dropId);
      return JSON.stringify(s);
    } catch (e) { return null; }
  }
  function applySheetToState(sh, dash) {
    var cl = function (o) { return JSON.parse(JSON.stringify(o)); };
    st.ds = sh.ds; st.viz = (sh.viz && S.byId('viz', sh.viz)) ? sh.viz : bestView(sh.ds);
    st.enc = sh.enc ? cl(sh.enc) : {};
    st.filters = (dash && dash.fil && Array.isArray(dash.fil[sh.ds])) ? cl(dash.fil[sh.ds]) : [];
    st.year = null;
    st.ext = st.ext || {};
    if (sh.agg && Object.keys(sh.agg).length) st.ext.agg = cl(sh.agg); else delete st.ext.agg;
    if (sh.ov) st.ext.ov = cl(sh.ov); else delete st.ext.ov;
    if (sh.xt) st.ext.xt = cl(sh.xt); else delete st.ext.xt;
    if (sh.name) st.ext.sname = sh.name; else delete st.ext.sname;
    delete st.ext.drill;
  }
  function clearToastUndo() {
    var t = $('#toast'); if (!t) return;
    t.querySelectorAll('button').forEach(function (b) { b.remove(); });
  }
  function purgeDataset(id, opts) {
    opts = opts || {};
    undo = undo.map(function (x) { return sanitizeSnap(x, id); }).filter(Boolean);
    redo = redo.map(function (x) { return sanitizeSnap(x, id); }).filter(Boolean);
    try {
      var lastSaved = JSON.parse(localStorage.getItem('suite.last') || 'null');
      if (lastSaved) {
        if (lastSaved.ds === id || !S.byId('datasets', lastSaved.ds)) localStorage.removeItem('suite.last');
        else if (lastSaved.ext && lastSaved.ext.dash && sanitizeDash(lastSaved.ext.dash, id).changed) localStorage.setItem('suite.last', JSON.stringify(lastSaved));
      }
    } catch (e) { }
    if (opts.msg) toast(opts.msg, { noUndo: true });
    else if (!opts.silent) clearToastUndo();
    var dashInfo = (st.ext && st.ext.dash) ? sanitizeDash(st.ext.dash, id) : { changed: false, activeDropped: false, nextSheet: null };
    var wasActive = st.ds === id || !S.byId('datasets', st.ds);
    if (wasActive || dashInfo.activeDropped) {
      if (dashInfo.nextSheet && S.byId('datasets', dashInfo.nextSheet.ds)) applySheetToState(dashInfo.nextSheet, st.ext && st.ext.dash);
      else {
        if (st.ext) { delete st.ext.agg; delete st.ext.drill; delete st.ext.ov; delete st.ext.xt; delete st.ext.sname; }
        st.ds = defaultDataset(); st.enc = {}; st.filters = []; st.year = null; st.viz = bestView(st.ds);
      }
      buildMenu();
      return paint(opts.msg || '', { noUndo: true });
    }
    buildMenu();
    if (dashInfo.changed) return paint(opts.msg || '', { noUndo: true });
  }
  function keepStacks() { try { sessionStorage.setItem('suite.undo', JSON.stringify({ undo: undo, redo: redo })); } catch (e) { } }
  (function () { try { var k = JSON.parse(sessionStorage.getItem('suite.undo') || 'null'); sessionStorage.removeItem('suite.undo'); if (k) { undo = (k.undo || []).map(function (x) { return sanitizeSnap(x); }).filter(Boolean); redo = (k.redo || []).map(function (x) { return sanitizeSnap(x); }).filter(Boolean); } } catch (e) { } })();   /* stacks kept over a sign-in's reload */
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
    var bar = $('#menubar');
    var ae = document.activeElement, restore = null;
    if (ae && bar && bar.contains(ae)) {
      if (ae.id === 'dsbtn') restore = 'dsbtn';
      else if (ae.classList && ae.classList.contains('modeb')) restore = 'modeb';
      else if (ae.classList && ae.classList.contains('pinb')) restore = 'pinb';
      else if (ae.classList && ae.classList.contains('vname')) restore = 'vname';
    }
    bar.innerHTML = '';
    var brand = h('span', 'brand', 'DERPYBase Studio', bar); brand.title = 'The suite. Demos are in the gallery.';
    var mb = h('button', 'modeb m-' + st.mode + (tmpMode ? ' temp' : ''), st.mode === 'edit' ? (tmpMode ? '✎ Editing · back to Using when you save or cancel' : '✎ Editing · E to leave') : '▶ Using', bar); mb.title = st.mode === 'edit' ? (tmpMode ? 'Editing for one step: the mode you were in comes back when you save or cancel. Press E to go back now.' : 'Editing the suite itself. Press E or click here to go back to using it.') : 'Using the data. Press E to edit the suite itself.';   /* R8-01: the chip says how to leave */ mb.onclick = function () { act('mode'); };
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
    if (restore && !document.getElementById('forgetdlg') && !bar.inert) {
      var rf = restore === 'dsbtn' ? $('#dsbtn') : bar.querySelector('.' + restore);
      if (rf && !rf.inert) rf.focus();
    }
  }
  /* r3: the dataset name is a list of every dataset, so one pick switches (rows/behaviors.csv dsswitch); the view's name still opens the chooser */
  function crumbs() {
    var c = $('#crumb'); if (!c) return; var d = S.byId('datasets', st.ds), v = S.byId('viz', st.viz);
    var ae = document.activeElement, restore = null;
    if (ae && c.contains(ae)) {
      if (ae.id === 'dsbtn') restore = 'dsbtn';
      else if (ae.classList && ae.classList.contains('vname')) restore = 'vname';
    }
    c.innerHTML = '';
    var sel = h('select', 'dssel', null, c); sel.id = 'dssel'; sel.setAttribute('aria-label', 'Dataset: pick one to switch'); sel.title = 'Switch dataset: every dataset by name, one pick switches (Shift+D)';
    R.datasets.filter(function (x) { return !x.hidden || x.id === st.ds; }).forEach(function (x) { var o = h('option', null, x.title + (x.n ? ' · ' + x.n + ' rows' : ''), sel); o.value = x.id; });
    var br = h('option', null, 'Browse with previews…', sel); br.value = '__browse'; sel.value = d.id;
    sel.onchange = function () { var id = sel.value; sel.value = d.id; if (id === '__browse') chooser(true); else if (id !== st.ds) pickDataset(id); };
    sel.className += ' sronly'; sel.tabIndex = -1;   /* OC-04: the native select stays for assistive tech and scripts; the visible control is the one-click list below */
    var db = h('button', 'dsbtn', d.title + ' ▾', c); db.id = 'dsbtn'; db.type = 'button'; db.setAttribute('aria-haspopup', 'listbox'); db.setAttribute('aria-expanded', 'false'); db.title = 'Switch dataset: hover or press for the list, one click on a name switches (Shift+D)';
    c.insertBefore(db, sel.nextSibling); dsList(db, sel);
    var vn = h('span', 'vname', ' › ' + (v ? v.title : ''), c); vn.tabIndex = 0; vn.setAttribute('role', 'button'); vn.title = 'Browse datasets with previews'; vn.onclick = function () { chooser(true); }; vn.onkeydown = function (e) { if (e.key === 'Enter') chooser(true); };
    var tr = (st.ext && st.ext.drill) || [];   /* JD-VW10: the drill trail, every level a step back (rows/behaviors.csv crumbto) */
    var old = $('#drilltrail'); if (old) old.remove();
    if (tr.length) h('span', 'vname', ' › ' + tr.map(function (x) { return x.at; }).join(' › '), c);   /* the top crumb names where you are; the trail you click sits on the view, always in sight */
    if (tr.length) { var dt = h('nav', 'drilltrail', null); dt.id = 'drilltrail'; dt.setAttribute('aria-label', 'Drill trail'); $('#filters').parentNode.insertBefore(dt, $('#filters')); h('span', 'dlab', 'Drilled: ', dt);
      tr.forEach(function (s, k) { if (k) h('span', 'dsep', ' › ', dt); var b = h('button', 'dcrumb', k ? tr[k - 1].at : 'All', dt); b.title = k ? 'Back to ' + tr[k - 1].at : 'Back to the top: everything'; b.onclick = function () { SUITE_ACTIONS.DO.crumbto({ k: k }); }; });
      h('span', 'dsep', ' › ', dt); var cur = h('b', 'dcrumb cur', tr[tr.length - 1].at, dt); cur.setAttribute('aria-current', 'location'); }
    if (restore && !document.getElementById('forgetdlg')) {
      var bar = $('#menubar');
      if (!bar || !bar.inert) {
        var rf = restore === 'dsbtn' ? db : c.querySelector('.vname[tabindex="0"]');
        if (rf && !rf.inert) rf.focus();
      }
    }
  }
  /* OC-04: the dataset list opens on hover or press; a click on a name, or press on the button, slide and let go on a name, switches: one physical click either way */
  function dsList(btn, sel) {
    var box = null, byHover = false, away = null;
    function close() { clearTimeout(away); if (box) { box.remove(); box = null; } btn.setAttribute('aria-expanded', 'false'); document.removeEventListener('pointerdown', outside, true); }
    function outside(e) { if (box && !box.contains(e.target) && e.target !== btn) close(); }
    function pick(id) { close(); if (id === '__browse') chooser(true); else if (id !== st.ds) pickDataset(id); }
    function open(hover) {
      if (box) return; byHover = hover; var r = btn.getBoundingClientRect();
      box = h('div', 'dslist', null, document.body); box.id = 'dslist'; box.setAttribute('role', 'listbox'); box.style.left = r.left + 'px'; box.style.top = (r.bottom - 1) + 'px'; box.style.minWidth = r.width + 'px';
      [].slice.call(sel.options).forEach(function (o) {
        var it = h('button', 'dsitem' + (o.value === st.ds ? ' cur' : ''), o.textContent, box); it.type = 'button'; it.dataset.ds = o.value; it.setAttribute('role', 'option'); it.setAttribute('aria-selected', o.value === st.ds ? 'true' : 'false');
        it.addEventListener('pointerenter', function () { if (o.value !== '__browse') S.prefetch(o.value); });
        it.addEventListener('focus', function () { if (o.value !== '__browse') S.prefetch(o.value); });
        it.addEventListener('pointerup', function (e) { if (e.button === 0) { e.preventDefault(); pick(o.value); } });   /* press on the button, slide, let go here; or the click that follows a hover */
        it.addEventListener('click', function () { if (box) pick(o.value); });   /* keyboard Enter */
      });
      btn.setAttribute('aria-expanded', 'true'); document.addEventListener('pointerdown', outside, true);
      box.addEventListener('pointerenter', function () { clearTimeout(away); }); box.addEventListener('pointerleave', function () { if (byHover || true) away = setTimeout(close, 350); });
      box.addEventListener('keydown', function (e) { var its = [].slice.call(box.querySelectorAll('.dsitem')), i = its.indexOf(document.activeElement);
        if (e.key === 'Escape') { e.preventDefault(); close(); btn.focus(); } else if (e.key === 'ArrowDown') { e.preventDefault(); its[Math.min(its.length - 1, i + 1)].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); its[Math.max(0, i - 1)].focus(); } });
    }
    btn.addEventListener('pointerenter', function () { clearTimeout(away); open(true); });
    btn.addEventListener('pointerleave', function () { away = setTimeout(function () { if (box && !box.matches(':hover')) close(); }, 350); });
    btn.addEventListener('pointerdown', function (e) { if (e.button !== 0) return; if (!box) open(false); });
    btn.addEventListener('pointerup', function (e) { var n = document.elementFromPoint(e.clientX, e.clientY), it = n && n.closest && n.closest('.dsitem'); if (it && box) pick(it.dataset.ds); });   /* touch: the up lands on the button; find the name under the finger */
    btn.addEventListener('keydown', function (e) { if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (box) close(); open(false); var c = box && (box.querySelector('.cur') || box.querySelector('.dsitem')); if (c) c.focus(); } });
    SUITE_DSLIST = { open: function () { open(false); var c = box && (box.querySelector('.cur') || box.querySelector('.dsitem')); if (c) c.focus(); }, close: close };
  }
  var SUITE_DSLIST = null;
  var hideT = null;
  function showMenu(on) { clearTimeout(hideT); if (on) document.body.classList.add('menu-on'); else if (!st.pin) hideT = setTimeout(function () { if (!$('#menubar').matches(':hover') && !$('#menubar').contains(document.activeElement) && !$('#dslist')) { document.body.classList.remove('menu-on'); $('#menubar').querySelectorAll('.mgroup').forEach(function (w) { w.classList.remove('open'); }); } }, 900); }

  function act(what) {
    if (window.SUITE_ACTIONS && SUITE_ACTIONS.DO[what] && ['undo','redo','csv','clear'].indexOf(what) < 0 && !{ chooser: 1, source: 1, views: 1, motion: 1, sound: 1, panel: 1, pinmenu: 1, palette: 1, mode: 1, gallery: 1, reset: 1 }[what]) return SUITE_ACTIONS.DO[what]({});   /* menu rows may name any universal behavior's handler */
    if (what === 'chooser') return chooser(true);
    if (what === 'source') { setTab('source'); return openPanel(); }
    if (what === 'views') { setTab('views'); return openPanel(); }
    if (what === 'csv') return downloadCsv();
    if (what === 'undo') return doUndo();
    if (what === 'redo') return doRedo();
    if (what === 'clear') { push(); st.filters = []; return paint('Filters cleared'); }
    if (what === 'motion') { st.calm = !st.calm; store.setItem('suite.motion', st.calm ? 'off' : 'on'); applyLook(); buildMenu(); return toast(st.calm ? 'Motion reduced' : 'Motion on'); }
    if (what === 'sound') { st.sound = !st.sound; if (window.FEEL) window.FEEL.setSound(st.sound); buildMenu(); return toast(st.sound ? 'Sound on (soft clicks)' : 'Sound off'); }
    if (what === 'panel') { st.panel = st.panel === 'open' ? 'rail' : 'open'; store.setItem('suite.panel', st.panel); applyLook(); return setTimeout(paint, st.calm ? 0 : 260); }
    if (what === 'pinmenu') { st.pin = !st.pin; store.setItem('suite.pin', st.pin ? '1' : '0'); applyLook(); buildMenu(); return showMenu(true); }
    if (what === 'palette') return SUITE_ACTIONS.palette();
    if (what === 'mode') { tmpMode = null; return setMode(st.mode === 'edit' ? 'use' : 'edit'); }
    if (what === 'gallery') { location.href = 'gallery.html'; return; }
    if (what === 'reset') { st.look = 'desk'; st.panel = 'open'; st.pin = true; st.calm = matchMedia('(prefers-reduced-motion: reduce)').matches; ['suite.look', 'suite.panel', 'suite.motion'].forEach(function (k) { store.setItem(k, ''); }); store.setItem('suite.pin', '1'); applyLook(); buildMenu(); showMenu(true); paint(); return toast('Back to the plain look and layout'); }
  }
  /* R8-01: an authoring step offered in Use (rows/direct.csv, the quick strip) is a temporary Edit: the mode the person was in comes back when the card or editor closes (save, cancel, Escape) */
  var tmpMode = null;
  function endTemp() { if (!tmpMode) return; var back = tmpMode.back; if (tmpMode.obs) tmpMode.obs.disconnect(); tmpMode = null; if (st.mode === 'edit') setMode(back, true); else buildMenu(); }
  function tempEdit(run) {
    if (st.mode === 'edit') return run();
    var host = document.getElementById('pane-detail'), before = host && host.querySelector('.dcard'); tmpMode = { back: st.mode }; setMode('edit', true); var r = run();
    var card = host && host.querySelector('.dcard'), me = tmpMode; if (!me) return;
    if (r && typeof r.inline === 'function') { r.inline(function () { if (tmpMode === me) endTemp(); }); return; }   /* OC-01: a one-box edit in place hands back a way to say it is done */
    if (card && card !== before) {
      me.card = card; var bx = document.createElement('button'); bx.className = 'dchip tempx'; bx.textContent = 'Cancel · back to Using'; card.appendChild(bx);
      var cancel = function () { if (card.parentNode) card.remove(); endTemp(); }; bx.onclick = cancel;
      card.addEventListener('keydown', function (e) { if (e.key === 'Escape') cancel(); });
      card.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('button'); if (!b || b === bx || !/^Save/.test(b.textContent)) return; setTimeout(function () { var t = document.getElementById('toast'); if (tmpMode === me && !/^Not saved/.test(t ? t.textContent : '')) endTemp(); }, 0); });
      var inp = card.querySelector('input.dinput'); if (inp && !card.querySelector('textarea, select')) inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') setTimeout(function () { if (tmpMode === me) endTemp(); }, 0); });   /* a one-line ask saves on Enter */
      me.obs = new MutationObserver(function () { if (!card.isConnected && tmpMode === me) endTemp(); }); me.obs.observe(host, { childList: true });
    } else setTimeout(function () { if (tmpMode !== me) return; var f = document.activeElement; if (f && f.closest && f.closest('#pane-format') && /TEXTAREA|INPUT/.test(f.tagName)) f.addEventListener('blur', function () { setTimeout(function () { if (tmpMode === me) endTemp(); }, 0); }, { once: true }); else endTemp(); }, 120);
  }
  function setMode(m, quiet) { st.mode = m; applyLook(); buildMenu(); paint(); (quiet ? toast(m === 'edit' ? 'Editing for one step: you go back to Using when you save or cancel' : 'Back to Using') : toast(m === 'edit' ? 'Editing the suite: right-click a field, shelf, menu or the view to rename, group, hide or give it a key. E goes back.' : 'Using the suite: right-click follows the data')); blip('open'); }
  function setLook(id) { st.look = id; applyLook(); buildMenu(); paint(); toast(S.byId('looks', id).title + ': ' + S.byId('looks', id).about); }

  /* ---- right panel: Fields / Views / Source ---- */
  function setTab(t) { st.tab = t; if (t === 'detail') { var dt = document.querySelector('#tabs [data-t=detail]'); if (dt) dt.classList.remove('news'); } document.querySelectorAll('#tabs button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.t === t); }); document.querySelectorAll('.pane').forEach(function (p) { p.hidden = p.dataset.t !== t; }); }
  function openPanel() { if (st.panel !== 'open') act('panel'); }
  function buildPanel() {
    var d = S.byId('datasets', st.ds), fl = $('#pane-fields'); fl.innerHTML = '';
    var head = h('button', 'dshead', null, fl); h('b', null, d.title, head); h('span', 'badge k-' + d.kind, d.kind, head); h('small', null, d.n + ' rows · change ▸', head); head.onclick = function () { chooser(true); };
    var C = SUITE_FIELDS.custom(), keyOf = {}; Object.keys(C.keys).forEach(function (k) { keyOf[C.keys[k]] = k; });
    if (st.mode === 'edit') h('p', 'hint edithint', 'Editing: right-click a field to rename it, put it in a folder, pin it, hide it or give it a key. Hidden fields show faded here only.', fl);
    /* one renderer for a field wherever it appears: this pane, a menu's header, the connections chart's nodes */
    function addChip(host, f) {
      var used = Object.keys(st.enc).filter(function (k) { return String(st.enc[k]).split(',').indexOf(f.field) >= 0; });
      var chip = SUITE_FIELDS.chip(f, { used: used, key: keyOf[f.field] }); host.appendChild(chip); chip.tabIndex = 0; chip.setAttribute('role', 'button');
      chip.setAttribute('aria-label', SUITE_FIELDS.label(f) + ', ' + f.kind + '. Drag onto a shelf or the view, or press Enter for options');
      chip.addEventListener('pointerenter', function () { window.SUITE_ACTIONS && SUITE_ACTIONS.point('field', { field: f.field }); }); chip.addEventListener('focus', function () { window.SUITE_ACTIONS && SUITE_ACTIONS.point('field', { field: f.field }); });
      dragSource(chip, { field: f.field });
      if (window.SUITE_ACTIONS && SUITE_ACTIONS.WHEN.isdialog({ field: f.field })) {   /* OC-02: one click on the funnel opens the filter dialog */
        var fb = h('button', 'chipfilt', '⏷', chip); fb.type = 'button'; fb.title = 'Filter by ' + SUITE_FIELDS.label(f) + ': one click'; fb.setAttribute('aria-label', 'Filter by ' + SUITE_FIELDS.label(f));
        fb.addEventListener('pointerdown', function (e) { e.stopPropagation(); }); fb.addEventListener('dblclick', function (e) { e.stopPropagation(); }); fb.addEventListener('click', function (e) { e.stopPropagation(); SUITE_ACTIONS.DO.chipfilter({ field: f.field }); });
      }
      chip.addEventListener('keydown', function (e) { if (e.key === 'F2' && e.target === chip) { e.preventDefault(); if (window.SUITE_QUICK) SUITE_QUICK.run('renameinline', { field: f.field }); } if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); var r = chip.getBoundingClientRect(); SUITE_ACTIONS.open('field', { field: f.field }, r.left - 10, r.top + r.height / 2); } });
      chip.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('field', { field: f.field }, e.clientX, e.clientY); });
    }
    var gs = SUITE_FIELDS.groups(S.fieldsOf(st.ds), st.mode === 'edit'), onView = {}; Object.keys(st.enc).forEach(function (k) { String(st.enc[k]).split(',').forEach(function (x) { onView[x] = 1; }); });
    SUITE_FPANE.list(fl, gs, addChip, st.ds, onView);   /* fieldspane.js: folders with counts, closed when there are hundreds, paged */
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
    SUITE_FIELDS.connections(sp, st.ds);
    var tb = h('table', 'ftab', null, sp), tr = h('tr', null, null, tb); ['Field', 'Kind', 'From'].forEach(function (x) { h('th', null, x, tr); });
    S.fieldsOf(st.ds).forEach(function (f) { var r = h('tr', null, null, tb); h('td', null, f.label, r); h('td', null, f.kind + (f.synthetic === '1' ? ' · syn' : ''), r); h('td', null, f.source_field || '', r); });
    if (window.SUITE_SEM) SUITE_SEM.panel(fl, sp);   /* parameters, model filters, related tables, the model map (semantic.js) */
  }

  /* ---- shelves on the stage: the current view's slots, each a drop target ---- */
  function buildShelves() {
    var sh = $('#shelves'); sh.innerHTML = ''; var v = S.byId('viz', st.viz);
    S.slotsOf(v).forEach(function (s) {
      var name = (v.id === 'crosstab' && { y: 'Values', cols: 'Column field', rows: 'Row fields' }[s.slot]) || (v.id === 'combo' && { y: 'Bars', y2: 'Line (right axis)' }[s.slot]) || { x: 'Columns', y: v.id === 'sankey' || v.id === 'treemap' || v.id === 'sunburst' || v.id === 'tree' ? 'Size' : 'Rows', color: 'Colour', size: 'Size', detail: 'Label', from: 'From', to: 'To', levels: 'Levels' }[s.slot] || s.slot;
      var shelf = h('div', 'shelf' + (s.opt ? ' opt' : ''), null, sh); shelf.dataset.slot = s.slot; shelf.dataset.kinds = s.kinds.join('|');
      h('span', 'sname', name, shelf); SUITE_FIELDS.sockets(shelf, s.kinds);
      shelf.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('shelf', { slot: s.slot, shelf: shelf }, e.clientX, e.clientY); });
      shelf.addEventListener('pointerenter', function () { window.SUITE_ACTIONS && SUITE_ACTIONS.point('shelf', { slot: s.slot, shelf: shelf }); });
      String(last.enc[s.slot] || '').split(',').filter(function (x) { return x && x !== '-'; }).forEach(function (fname) {
        var f = S.fieldOf(st.ds, fname), pill = h('span', 'pill kind-' + f.kind, SUITE_FIELDS.label(f), shelf); pill.dataset.field = fname; var pn = SUITE_FIELDS.nub(f); if (pn) pill.appendChild(pn);
        pill.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); SUITE_ACTIONS.open('shelf', { slot: s.slot, shelf: shelf, data: [fname] }, e.clientX, e.clientY); }); pill.tabIndex = 0; pill.title = 'Drag off to remove, or drag to another shelf';
        dragSource(pill, { field: fname, from: s.slot });
        pill.addEventListener('keydown', function (e) { if (e.key === 'Delete' || e.key === 'Backspace') { removeFrom(s.slot); } });
      });
      if (!last.enc[s.slot] || last.enc[s.slot] === '-') h('span', 'empty', s.opt ? 'drop to add' : 'drop a field', shelf);
    });
    /* OC-02: the Filters shelf on every view: one drag of any field onto it opens the filter dialog for that field */
    var fs = h('div', 'shelf opt filters', null, sh); fs.dataset.slot = 'filters'; fs.dataset.kinds = 'dim|label|level|time|from|to|geo|measure'; h('span', 'sname', 'Filters', fs);
    var nf = (st.filters || []).length; h('span', 'empty', nf ? nf + ' on: cards sit above the view' : 'drop to filter', fs);
    /* JD-VW03: the Pages shelf on every view: any field that is not a measure pages the view, one value at a time, with play */
    var pg = h('div', 'shelf opt pages', null, sh); pg.dataset.slot = 'pages'; pg.dataset.kinds = 'dim|label|level|time|from|to|geo'; h('span', 'sname', 'Pages', pg); SUITE_FIELDS.sockets(pg, pg.dataset.kinds.split('|'));
    pg.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('shelf', { slot: 'pages', shelf: pg }, e.clientX, e.clientY); });
    var pf = pageOf();
    if (pf) { var fo = S.fieldOf(st.ds, pf.f), pp = h('span', 'pill kind-' + fo.kind, SUITE_FIELDS.label(fo), pg); pp.dataset.field = pf.f; pp.tabIndex = 0; pp.title = 'Drag off (or Delete) to stop paging'; dragSource(pp, { field: pf.f, from: 'pages' }); pp.addEventListener('keydown', function (e) { if (e.key === 'Delete' || e.key === 'Backspace') removeFrom('pages'); }); }
    else h('span', 'empty', 'drop to page through', pg);
  }
  function pageOf() { var p = st.ext && st.ext.pages; return p && S.fieldOf(st.ds, p.f) ? p : null; }
  function pageVals(f) { var u = {}, out = [], eq = st.filters.filter(function (x) { return x.length === 2 && x[0] !== f; }); S.D[st.ds].forEach(function (r) { if (!eq.every(function (x) { return r[x[0]] === x[1]; })) return; var v = r[f]; if (v == null || v === '') return; var k = typeof v + ':' + v; if (!u[k]) { u[k] = 1; out.push(v); } }); return out.sort(function (a, b) { return typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), undefined, { numeric: true }); }); }
  function setPages(f) { push(); st.ext = st.ext || {}; if (f) st.ext.pages = { f: f, i: 0 }; else delete st.ext.pages; paint(f ? S.fieldOf(st.ds, f).label + ' on Pages: one value at a time, ▶ plays them' : 'Pages cleared'); }

  /* ---- drag and drop with pointer events (mouse, pen and touch), with a ghost and live drop hints ---- */
  var drag = null, dropAt = null;   /* dropAt: where the pointer let go, so a many shelf (tree levels) can order by drop position */
  function slotIndex(shelf, field) {   /* how many of the shelf's other pills sit before the pointer (earlier row, or same row and left of its middle) */
    var pills = [].slice.call(shelf.querySelectorAll('.pill')).filter(function (q) { return q.dataset.field !== field; });
    if (!dropAt) return pills.length;
    return pills.filter(function (q) { var r = q.getBoundingClientRect(); return dropAt.y > r.bottom || (dropAt.y >= r.top && dropAt.x > r.left + r.width / 2); }).length;
  }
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
        var p = drag.p; drag = null; dropAt = { x: ev.clientX, y: ev.clientY }; try { dropOn(t, p); } finally { dropAt = null; }
      }
      document.addEventListener('pointermove', move); document.addEventListener('pointerup', up);
    });
  }
  function target(x, y) { var n = document.elementFromPoint(x, y); return n && (n.closest('.shelf') || n.closest('.qzone') || n.closest('#stage') || n.closest('#panel')); }
  function hintTargets(p) {
    if (window.SUITE_SELECT) SUITE_SELECT.dragging(p);   /* several selected fields travel together */
    var f = p.field && S.fieldOf(st.ds, p.field);
    document.querySelectorAll('.shelf').forEach(function (s) { s.classList.add(f && s.dataset.kinds.split('|').indexOf(f.kind) >= 0 ? 'can' : 'cant'); });
    $('#stage').classList.add('can');
  }
  function dropOn(t, p) {
    if (!t) return;
    if (t.classList && t.classList.contains('shelf') && t.dataset.slot === 'filters' && p.field && window.SUITE_FILTERS) { if (p.from) { /* dragged off another shelf: it stays there, the filter is extra */ } blip('drop'); return SUITE_ACTIONS.DO.shelffilter({ field: p.field }); }   /* OC-02 */
    if (window.SUITE_SELECT && SUITE_SELECT.drop(t, p)) return;
    if (p.viz) { if (t.id === 'stage' || t.closest('#stage')) setViz(p.viz, {}); return; }
    var f = S.fieldOf(st.ds, p.field);
    if (t.id === 'panel') { if (p.from) removeFrom(p.from); return; }
    if (t.classList.contains('shelf') && t.dataset.slot === 'pages') { if (t.dataset.kinds.split('|').indexOf(f.kind) < 0) { blip('err'); return toast(f.label + ' is a measure; Pages takes a field whose values can be pages'); } if (p.from && p.from !== 'pages') removeFrom(p.from); blip('drop'); return setPages(p.field); }
    if (t.classList.contains('shelf')) {
      if (t.dataset.kinds.split('|').indexOf(f.kind) < 0) { blip('err'); return toast(f.label + ' is a ' + f.kind + '; ' + t.querySelector('.sname').textContent + ' takes ' + t.dataset.kinds.replace(/\|/g, ' or ')); }
      push(); var enc = Object.assign({}, last.enc); if (p.from) { var fl = String(enc[p.from] || '').split(',').filter(function (x) { return x && x !== p.field; }); if (fl.length && p.from !== t.dataset.slot) enc[p.from] = fl.join(','); else delete enc[p.from]; }   /* moving one level out of a many shelf takes only that one */
      for (var k in enc) if (enc[k] === p.field) delete enc[k];
      var sl = S.slotsOf(S.byId('viz', st.viz)).filter(function (x) { return x.slot === t.dataset.slot; })[0], cur = String(last.enc[t.dataset.slot] || '');
      if (sl && sl.many && cur && cur !== '-') {   /* a shelf that takes many (tree levels): the field joins the list, it never replaces it */
        var lst = cur.split(',').filter(function (x) { return x && x !== p.field; }); lst.splice(slotIndex(t, p.field), 0, p.field); enc[t.dataset.slot] = lst.join(',');   /* drop position sets the order (fit() keeps an explicit list) */
      } else enc[t.dataset.slot] = p.field;
      st.enc = enc; blip('drop'); return paint(f.label + ' on ' + t.querySelector('.sname').textContent);
    }
    if (t.id === 'stage') {   /* dropped on the view itself: keep the view if the field fits it, else pick the best view that uses it */
      push(); var v = S.byId('viz', st.viz), slot = S.slotsOf(v).filter(function (s) { return s.kinds.indexOf(f.kind) >= 0 && !s.many; }).sort(function (a, b) { return (last.enc[a.slot] ? 1 : 0) - (last.enc[b.slot] ? 1 : 0); })[0];
      if (slot) { var e2 = Object.assign({}, last.enc); e2[slot.slot] = p.field; st.enc = e2; blip('drop'); return paint(f.label + ' → ' + slot.slot); }
      var alt = S.fits(st.ds).filter(function (vv) { return S.slotsOf(vv).some(function (s) { return s.kinds.indexOf(f.kind) >= 0; }); })[0];
      if (alt) { var e3 = {}; S.slotsOf(alt).some(function (s) { if (s.kinds.indexOf(f.kind) >= 0) { e3[s.slot] = p.field; return true; } }); setViz(alt.id, e3, true); }
    }
  }
  function removeFrom(slot) { if (slot === 'pages') return setPages(null); push(); var e = Object.assign({}, last.enc), s = S.slotsOf(S.byId('viz', st.viz)).filter(function (x) { return x.slot === slot; })[0]; if (s && s.opt) e[slot] = '-'; else { delete e[slot]; toast('That shelf needs a field, so the suite picked the next one that fits'); } st.enc = e; blip('undo'); paint('Removed from ' + slot); }

  /* ---- context menus: list (Desk) or radial ring (Arcade), from the look row ---- */
  function closeMenu() { if (window.SUITE_ACTIONS) SUITE_ACTIONS.close(); }

  /* ---- dataset chooser: every dataset as a card with a live preview and its source ---- */
  /* a dataset's best view that its fields can actually draw (a family's first view may need levels the set lacks) */
  function bestView(id) { var okv = S.fits(id).map(function (v) { return v.id; }); return ((S.byId('datasets', id) || {}).best_for || '').split('|').filter(function (v) { return okv.indexOf(v) >= 0; })[0] || okv[0] || 'table'; }
  function chooser(on) {
    if (chooserObs) { chooserObs.disconnect(); chooserObs = null; }
    var c = $('#chooser'); c.hidden = !on; if (!on) return;
    if (window.SUITE_OWN && SUITE_OWN.sync) SUITE_OWN.sync({ quiet: true, inChooser: true });
    var grid = $('#dsgrid'); grid.innerHTML = '';
    var pendingCards = [];
    function drawPreview(card, d, best, svg) {
      if (!card.isConnected || c.hidden) return;
      S.render(svg, d.id, best, {}, { mini: true, W: 260, H: 120, look: st.look });
    }
    R.datasets.forEach(function (d) {
      if (d.hidden) return;
      var card = h('button', 'dscard' + (d.id === st.ds ? ' cur' : ''), null, grid); card.dataset.ds = d.id;
      var best = bestView(d.id), svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); card.appendChild(svg);
      if (S.isLoaded(d.id)) S.render(svg, d.id, best, {}, { mini: true, W: 260, H: 120, look: st.look });
      else {
        S.render(svg, d.id, best, {}, { mini: true, W: 260, H: 120, look: st.look });
        pendingCards.push({ card: card, d: d, best: best, svg: svg });
      }
      var t = h('div', 'dst', null, card); h('b', null, d.title, t); h('span', 'badge k-' + d.kind, d.kind, t);
      h('p', null, d.blurb, card);
      var meta = h('div', 'dsm', null, card); h('span', null, d.n + ' rows', meta); h('span', null, d.licence, meta);
      h('div', 'dsbest', 'Best for: ' + (d.best_for || '').split('|').map(function (v) { return S.byId('viz', v).title; }).join(', '), card);
      h('div', 'dsfits', S.fits(d.id).length + ' views fit', card);
      card.addEventListener('pointerenter', function () { S.prefetch(d.id); });
      card.addEventListener('focus', function () { S.prefetch(d.id); });
      card.onclick = function () { pickDataset(d.id); };
    });
    if (pendingCards.length) {
      var byCard = new Map();
      pendingCards.forEach(function (item) { byCard.set(item.card, item); });
      if (window.IntersectionObserver) {
        chooserObs = new IntersectionObserver(function (entries) {
          entries.forEach(function (en) {
            if (!en.isIntersecting) return;
            var item = byCard.get(en.target); if (!item) return;
            chooserObs && chooserObs.unobserve(en.target); byCard.delete(en.target);
            S.load(item.d.id, { only: true }).then(function () { drawPreview(item.card, item.d, item.best, item.svg); }, function () { });
          });
        }, { root: c, rootMargin: '120px' });
        pendingCards.forEach(function (item) { chooserObs.observe(item.card); });
      } else {
        pendingCards.forEach(function (item) { S.load(item.d.id, { only: true }).then(function () { drawPreview(item.card, item.d, item.best, item.svg); }, function () { }); });
      }
    }
    if (window.SUITE_OWN) SUITE_OWN.chooser(grid);   /* owndata.js: "Open your own data…" first, Forget on each of yours */
    blip('open');
    var cur0 = $('.dscard.cur') || $('.dscard') || $('#chooser-close');
    if (cur0) cur0.focus();
    setTimeout(function () { if (!c.hidden && !document.getElementById('forgetdlg') && !c.contains(document.activeElement)) { var cur = $('.dscard.cur') || $('.dscard') || $('#chooser-close'); cur && cur.focus(); } }, 30);
  }
  function pickDataset(id) { push(); if (window.SUITE_DASH && SUITE_DASH.on()) SUITE_DASH.sync(); if (st.ext) { delete st.ext.agg; delete st.ext.drill; } st.ds = id;   /* r3: the sheet you edit takes the new dataset; its old dataset's filters stay in the dashboard, the other sheets keep theirs */
    st.enc = {}; st.filters = []; st.year = null; st.viz = bestView(id); chooser(false); blip('drop');
    var p = paint(S.byId('datasets', id).title + ': ' + S.fits(id).length + ' views fit. They are in the Views tab.'); buildMenu(); return p; }
  function setViz(id, enc, keepFilters) { push(); st.viz = id; st.enc = enc || {}; if (!keepFilters) st.filters = st.filters; blip('drop'); paint(S.byId('viz', id).title + ': ' + S.byId('viz', id).question); }

  /* ---- paint ---- */
  function neededDatasets() {
    var out = S.byId('datasets', st.ds) ? [st.ds] : [];
    var dash = st.ext && st.ext.dash;
    if (dash && dash.on && Array.isArray(dash.sheets)) dash.sheets.forEach(function (sh) { if (sh && sh.ds && S.byId('datasets', sh.ds) && out.indexOf(sh.ds) < 0) out.push(sh.ds); });
    return out;
  }
  function paint(msg, toastOpts) {
    if (!S.byId('datasets', st.ds)) { st.ds = defaultDataset(); st.enc = {}; st.filters = []; st.year = null; st.viz = bestView(st.ds); }
    if (st.ext && st.ext.dash) sanitizeDash(st.ext.dash);
    var need = neededDatasets();
    if (!S.ready(need)) {
      var req = ++paintReq, d0 = S.byId('datasets', st.ds);
      document.body.classList.add('loading');
      if (d0) $('#sub').textContent = d0.title + ' · loading rows…';
      if (!painted) S.render($('#view'), st.ds, st.viz || bestView(st.ds), st.enc, { look: st.look });
      return Promise.resolve().then(function () {
        if (req !== paintReq) return;
        return S.load(need).then(function () {
          if (req !== paintReq) return;
          document.body.classList.remove('loading');
          return paint(msg, toastOpts);
        }, function (err) {
          if (req !== paintReq) return;
          document.body.classList.remove('loading');
          toast('Could not load ' + (d0 ? d0.title : st.ds) + ': ' + (err && err.message || 'load failed'), { noUndo: true });
        });
      });
    }
    paintReq++;
    document.body.classList.remove('loading');
    if (window.SUITE_SEM) SUITE_SEM.prepare(st);   /* the semantic layer turns its rows into columns first (semantic.js) */
    if (!S.fit(st.ds, st.viz)) st.viz = (S.fits(st.ds)[0] || {}).id;
    var svg = $('#view'), pgf = pageOf(), pgv = pgf ? pageVals(pgf.f) : null, filters = st.filters.filter(function (f) { return f.length === 2; }).concat(pgf && pgv.length && S.fieldOf(st.ds, pgf.f).kind !== 'time' ? [[pgf.f, pgv[Math.min(pgf.i, pgv.length - 1)]]] : []), outs = st.filters.filter(function (f) { return f.length !== 2; });   /* [field, value] keeps one value; every longer kind goes through filters.js */
    if (pgf && pgv.length && S.fieldOf(st.ds, pgf.f).kind === 'time') st.year = pgv[Math.min(pgf.i, pgv.length - 1)];   /* a time field on Pages is the year the view shows */
    D_filter(outs.concat(window.SUITE_DASH ? SUITE_DASH.extra(-1) : []), S.scopeOf(st.ds, st.viz, st.enc, filters, st.year));   /* R7-06: Top N ranks inside what the view shows */   /* dashboard actions: the other sheets' picks filter this one */
    S.hooks.vagg = (st.ext && st.ext.agg) || {};   /* r3: this view's own aggregation per measure (S.aggOf answers from it) */
    last = S.render(svg, st.ds, st.viz, st.enc, { look: st.look, year: st.year, filters: filters, sort: st.sort, view: window.SUITE_VIEWS && SUITE_VIEWS.opts(), agg: st.ext && st.ext.agg });
    D_unfilter();
    painted = true;
    st.enc = last.enc; st.year = last.year;
    var d = S.byId('datasets', st.ds), v = S.byId('viz', st.viz);
    var myT = (SUITE_FIELDS.custom().titles || {})[st.viz]; $('#ttl').textContent = myT || v.question.replace(/\?$/, '') + '?'; $('#ttl').title = myT ? 'Your title; the view asks: ' + v.question : '';
    $('#sub').textContent = d.title + (d.kind !== 'real' ? ' (' + d.kind + ')' : '') + ' · ' + v.title + (last.year != null ? ' · ' + last.year : '') + ' · ' + d.credit;
    var fb = $('#filters'); fb.innerHTML = '';
    if (!window.SUITE_FILTERS) st.filters.forEach(function (f, i) { var b = h('button', 'fchip', (f[0] === '!' ? 'not ' + f[2] : f[0] === 'in' ? S.fieldOf(st.ds, f[1]).label + ': ' + f[2].length + ' picked' : f[1]) + ' ✕', fb); b.onclick = function () { push(); st.filters.splice(i, 1); paint(); }; });
    scrubber(); buildShelves(); buildPanel(); setTab(st.tab); crumbs(); wireMarks(); if (window.SUITE_ACTIONS) SUITE_ACTIONS.afterPaint();
    if (window.SUITE_VIEWS) SUITE_VIEWS.afterPaint();
    if (window.SUITE_BOARD) SUITE_BOARD.afterPaint();   /* diagram.js: the board */
    if (window.SUITE_QUICK) SUITE_QUICK.afterPaint();   /* quick.js: the chart-type strip, one-press buttons, sheet tabs */
    var u = new URLSearchParams({ ds: st.ds, viz: st.viz, look: st.look, enc: Object.keys(st.enc).map(function (k) { return k + '=' + st.enc[k]; }).join(';') }); if (window.SUITE_VIEWS) SUITE_VIEWS.url(u); else if (qs.get('s')) u.set('s', qs.get('s'));   /* filters, sort, year and the OS/VW state ride in ?s= */
    history.replaceState(null, '', '?' + u.toString());
    if (msg) toast(msg, toastOpts);
  }
  var saved = null;
  function D_filter(outs, scope) { if (!outs.length) return; saved = S.D[st.ds]; S.D[st.ds] = window.SUITE_FILTERS ? SUITE_FILTERS.apply(saved, outs, scope) : saved; }
  function D_unfilter() { if (saved) { S.D[st.ds] = saved; saved = null; } }
  function scrubber() {
    var sc = $('#scrub'), tf = last.timeField, pgf = pageOf(); sc.classList.toggle('paging', !!pgf);
    if (pgf) {   /* JD-VW03: the scrubber pages through the Pages field's values */
      var pv = pageVals(pgf.f), rr = $('#yr'); sc.hidden = false; pgf.i = Math.min(pgf.i, pv.length - 1); rr.min = 0; rr.max = pv.length - 1; rr.value = pgf.i; rr.setAttribute('aria-label', S.fieldOf(st.ds, pgf.f).label + ': page'); $('#yrl').textContent = pv[pgf.i] + ' (' + (pgf.i + 1) + ' of ' + pv.length + ')';
      $('#play').setAttribute('aria-label', 'Play the pages');
      rr.oninput = function () { pgf.i = +rr.value; paint(); };
      $('#play').textContent = playing ? '❚❚' : '▶';
      $('#play').onclick = function () {
        if (playing) { clearInterval(playing); playing = null; $('#play').textContent = '▶'; return; }
        if (pgf.i >= pv.length - 1) pgf.i = 0; $('#play').textContent = '❚❚';
        playing = setInterval(function () { var q = pageOf(); if (!q || q.i >= pageVals(q.f).length - 1) { clearInterval(playing); playing = null; paint(); return; } q.i++; paint(); }, st.calm ? 1400 : 700);
        paint();
      };
      return;
    }
    $('#yr').setAttribute('aria-label', 'Year'); $('#play').setAttribute('aria-label', 'Play the years');
    sc.hidden = !tf; if (!tf) return;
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
      n.addEventListener('pointerenter', function (e) { tip.hidden = false; tip.innerHTML = ''; tip.appendChild(SUITE_ACTIONS.tip(info, n)); place(e); n.classList.add('lit'); });
      n.addEventListener('pointermove', place);
      n.addEventListener('pointerleave', function () { tip.hidden = true; n.classList.remove('lit'); });
      n.addEventListener('focus', function () { var r = n.getBoundingClientRect(); tip.hidden = false; tip.textContent = info.say; tip.style.transform = 'translate(' + (r.right + 8) + 'px,' + r.top + 'px)'; });
      n.addEventListener('blur', function () { tip.hidden = true; });
      n.addEventListener('click', function (e) { e.stopPropagation(); if (window.SUITE_SELECT && SUITE_SELECT.click(e, n, info)) return; SUITE_ACTIONS.open('mark', { info: info, node: n }, e.clientX + 12, e.clientY + 12); });   /* a little off the pointer, so a double-click still lands on the mark (quick.js drills) */
      n.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); SUITE_ACTIONS.open('mark', { info: info, node: n }, e.clientX, e.clientY); });
      n.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var r = n.getBoundingClientRect(); SUITE_ACTIONS.open('mark', { info: info, node: n }, r.left + r.width / 2, r.top + r.height / 2); } });
    });
    function place(e) { tip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - 310) + 'px,' + Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8) + 'px)'; }
  }
  var toastT = null, toastReturnFocus = null;
  function canFocusControl(el) {
    if (!el || !el.isConnected || el.disabled || el.hidden || el.inert) return false;
    if (el.closest && (el.closest('#toast') || el.closest('[inert]') || el.closest('[hidden]'))) return false;
    var cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function restoreToastFocus() {
    if (document.getElementById('forgetdlg')) return;
    var prev = toastReturnFocus;
    toastReturnFocus = null;
    if (canFocusControl(prev)) { prev.focus(); return; }
    var ch = $('#chooser');
    var cands = (ch && !ch.hidden)
      ? [$('#dsgrid .dscard.cur'), $('#dsgrid .dscard'), $('#chooser-close')]
      : [$('#dsbtn'), $('#pane-fields .dshead'), $('#tabs button[aria-selected="true"]'), $('#rail-toggle'), $('#menubar .modeb')];
    for (var i = 0; i < cands.length; i++) {
      if (canFocusControl(cands[i])) { cands[i].focus(); return; }
    }
  }
  function deactivateToast(clearBody) {
    var t = $('#toast'); if (!t) return false;
    var hadFocus = t.contains(document.activeElement);
    clearTimeout(toastT); toastT = null;
    t.classList.remove('in');
    t.inert = true;
    t.dataset.tag = '';
    t.dataset.rev = '';
    t.querySelectorAll('button').forEach(function (b) {
      b.disabled = true;
      b.tabIndex = -1;
      b.onclick = null;
    });
    if (clearBody) t.innerHTML = '';
    if (hadFocus) restoreToastFocus();
    else toastReturnFocus = null;
    return true;
  }
  function toast(msg, opts) {
    var t = $('#toast');
    var hadFocus = t.contains(document.activeElement);
    if (!hadFocus && canFocusControl(document.activeElement)) toastReturnFocus = document.activeElement;
    clearTimeout(toastT); toastT = null;
    t.inert = !!document.getElementById('forgetdlg');
    t.dataset.tag = (opts && opts.tag) || '';
    t.dataset.rev = (opts && opts.rev) || '';
    t.classList.add('in');
    t.innerHTML = ''; h('span', null, msg, t);
    if (opts && opts.action && opts.action.label && opts.action.onClick) {
      var ab = h('button', 'toastact', opts.action.label, t); ab.type = 'button';
      var onAct = opts.action.onClick;
      ab.onclick = function () { if (t.inert || ab.disabled || !t.classList.contains('in')) return; onAct(); };
    } else if (undo.length && !(opts && opts.noUndo)) {
      var b = h('button', null, 'Undo', t); b.type = 'button';
      b.onclick = function () { if (t.inert || b.disabled || !t.classList.contains('in')) return; doUndo(); };
    }
    if (hadFocus) restoreToastFocus();
    toastT = setTimeout(function () { deactivateToast(false); }, (opts && opts.ms) || 3600);
  }
  function dismissToast(tag, rev) {
    var t = $('#toast'); if (!t) return false;
    if (tag && t.dataset.tag !== tag) return false;
    if (rev && t.dataset.rev !== rev) return false;
    var had = t.classList.contains('in') || !!t.dataset.tag;
    deactivateToast(true);
    return had;
  }
  function popValid(stack) {
    while (stack.length) {
      var clean = sanitizeSnap(stack.pop());
      if (clean) return clean;
    }
    return null;
  }
  function doRedo() { var next = popValid(redo); if (!next) return toast('Nothing to redo', { noUndo: !undo.length }); undo.push(snap(next)); if (!restore(next)) return; blip('drop'); paint(); toast('Redone'); }
  function doUndo() { var prev = popValid(undo); if (!prev) return toast('Nothing to undo', { noUndo: true }); redo.push(snap(prev)); if (!restore(prev)) return; blip('undo'); paint(); toast('Undone'); }
  function downloadCsv() {
    var rows = last.rows || S.D[st.ds], cols = Object.keys(rows[0] || {}), esc = function (v) { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([[cols.join(',')].concat(rows.map(function (r) { return cols.map(function (c) { return esc(r[c]); }).join(','); })).join('\n')], { type: 'text/csv' }));
    a.download = st.ds + '-' + st.viz + '.csv'; a.click();
  }

  /* ---- boot ---- */
  function boot() {
    var toastEl = $('#toast');
    if (toastEl) {
      if (!toastEl.classList.contains('in')) toastEl.inert = true;
      toastEl.addEventListener('focusin', function (e) {
        if (canFocusControl(e.relatedTarget)) toastReturnFocus = e.relatedTarget;
      });
    }
    if (!S.byId('datasets', st.ds)) st.ds = defaultDataset();
    if (!st.viz || !S.byId('viz', st.viz)) st.viz = bestView(st.ds);
    applyLook(); buildMenu();
    document.querySelectorAll('#tabs button').forEach(function (b) { b.onclick = function () { setTab(b.dataset.t); openPanel(); blip('open'); }; });
    $('#view').addEventListener('pointerenter', function (e) { if (!e.target.closest || !e.target.closest('.mk')) window.SUITE_ACTIONS && SUITE_ACTIONS.point('canvas', {}); });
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
      if (document.getElementById('forgetdlg')) return;
      var typing = /INPUT|TEXTAREA/.test((e.target || {}).tagName) && e.target.type !== 'range';
      if (e.key === 'Escape') { closeMenu(); chooser(false); }
      if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !e.shiftKey) { e.preventDefault(); return doUndo(); }
      if ((e.ctrlKey || e.metaKey) && (e.key === 'y' || (e.key === 'z' && e.shiftKey) || e.key === 'Z')) { e.preventDefault(); return doRedo(); }
      if ((e.ctrlKey || e.metaKey) && e.key === '0') { e.preventDefault(); return act('reset'); }
      if (typing || e.ctrlKey || e.metaKey || e.altKey) { if (e.key === 'Alt') { e.preventDefault(); showMenu(true); $('#menubar .mbtn').focus(); } return; }
      var ck = SUITE_FIELDS.custom().keys[e.key.toLowerCase()];
      if (ck && S.fieldOf(st.ds, ck)) { e.preventDefault(); return SUITE_ACTIONS.DO.puton({ field: ck }); }
      if (e.key === 'e' || e.key === 'E') return act('mode');
      if (e.key === '/') { e.preventDefault(); return SUITE_ACTIONS.palette(); }
      if (e.key === 'D') return SUITE_ACTIONS.DO.dsswitch({}); if (e.key === 'd') act('chooser'); if (e.key === 'v' || e.key === 'V') act('views'); if (e.key === 'g' || e.key === 'G') act('gallery'); if (e.key === '\\') act('panel');
    });
    var ro = new ResizeObserver(function () { if (painted) paint(); }); ro.observe($('#stage'));
    if (st.pin) showMenu(true); else { document.body.classList.add('menu-on'); setTimeout(function () { showMenu(false); }, 2200); }
    paint(); if (qs.get('choose') === '1') chooser(true);
  }
  window.SUITE_APP = { dslist: function () { return SUITE_DSLIST; }, semEdit: semEdit, keepStacks: keepStacks, undoDepth: function () { return [undo.length, redo.length]; }, purgeDataset: purgeDataset, sanitizeDash: sanitizeDash, setPages: setPages, pageOf: pageOf, h: h, push: push, toast: toast, dismissToast: dismissToast, setTab: setTab, openPanel: openPanel, blip: blip, last: function () { return last; }, st: st, act: act, paint: paint, chooser: chooser, pickDataset: pickDataset, setViz: setViz, dropOn: dropOn, setLook: setLook, setMode: setMode, tempEdit: tempEdit, endTemp: endTemp, tmpMode: function () { return tmpMode; }, buildMenu: buildMenu, buildPanel: buildPanel, removeFrom: removeFrom, dragSource: dragSource, search0: search0, snap: snap, redo: doRedo, undo: doUndo };
  boot();
})();
