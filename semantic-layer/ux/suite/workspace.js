/* DERPYBase Studio suite — Full Authoring Workspace Shell (rows-first).
   Powers: Field search (OS01), multi-select objects & multi-drag (OS02/OS06), marquee/lasso/Ctrl mark selection (OS03),
   Query Panel (OS04), Show Me (OS05), full keyboard navigation (OS07), Model/Universe/Joins/Contexts/Blending (SL01/SL02/SL08/SL20),
   Folders & Hierarchies & Types (SL03/SL04/SL05), Formula & LOD editor (SL06/SL07), Default Agg & Formats (SL09/VW07),
   Aliases/Groups/Sets/Bins/Params/Predefined/RLS/Replace-Ref (SL11-SL19), 4-Tab Filter & Quick Filters (SL17/VW01/VW02/VW11),
   Quick Table Calcs (VW04), Tooltip Editor (VW08), Multi-Sheet & Cross-Filtering Dashboard (VW09),
   Drill Breadcrumbs (VW10), Table Breaks/Subtotals (VW12), Workbook Save/Share (VW13), and CSV/SVG/PNG/PDF/PPTX Export (VW14). */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, SEM = window.SUITE_SEM;
  var WB_KEY = 'suite.workbook.v1';
  var h = function (tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; };
  var $ = function (q, r) { return (r || document).querySelector(q); };

  /* ---- Selection & Sheet/Dashboard state ---- */
  var W = {
    search: '',
    selFields: [],          // OS02 / OS06: selected field names
    lastFieldIdx: -1,
    selMarks: [],           // OS03: selected mark DOM nodes / keys
    selectTool: 'pointer',  // 'pointer' | 'marquee' | 'lasso'
    collapsedFolders: {},
    sheets: [],             // VW09: [{ id, name, type:'sheet'|'dashboard', ds, viz, enc, filters, year, sort, sortBy, sortDir, tableCalc, fmtCfg, tooltipTpl, tableOpts, pagesField, tiles }]
    activeSheetId: 'sheet1',
    dashCrossFilter: null   // { ds, field, value, sourceSheetId }
  };

  function curApp() { return window.SUITE_APP; }
  function curSheet() { return W.sheets.filter(function (x) { return x.id === W.activeSheetId; })[0] || W.sheets[0]; }

  function initSheets() {
    var A = curApp();
    if (!W.sheets.length) {
      W.sheets.push({
        id: 'sheet1', name: 'Sheet 1', type: 'sheet',
        ds: A.st.ds, viz: A.st.viz, enc: Object.assign({}, A.st.enc), filters: (A.st.filters || []).slice(),
        year: A.st.year, sort: A.st.sort || 'big', sortBy: '', sortDir: 'desc',
        tableCalc: 'none', fmtCfg: {}, tooltipTpl: '', tableOpts: { breakBy: '', subtotals: true, grandTotal: false }, pagesField: ''
      });
      W.activeSheetId = 'sheet1';
    }
    SEM.ensureWorkspaceSource(A.st.ds);
  }

  function syncActiveSheetFromApp() {
    var A = curApp(), sh = curSheet();
    if (!sh || sh.type !== 'sheet') return;
    sh.ds = A.st.ds; sh.viz = A.st.viz; sh.enc = Object.assign({}, A.st.enc);
    sh.filters = (A.st.filters || []).slice(); sh.year = A.st.year; sh.sort = A.st.sort || 'big';
  }

  function loadSheetIntoApp(id) {
    syncActiveSheetFromApp();
    var sh = W.sheets.filter(function (x) { return x.id === id; })[0];
    if (!sh) return;
    W.activeSheetId = sh.id;
    var A = curApp();
    var dashEl = $('#dashboard-grid'), viewEl = $('#view'), shelvesEl = $('#shelves'), scrubEl = $('#scrub');
    if (sh.type === 'dashboard') {
      if (viewEl) viewEl.style.display = 'none';
      if (shelvesEl) shelvesEl.style.display = 'none';
      if (scrubEl) scrubEl.hidden = true;
      renderDashboard(sh);
      renderSheetBar();
      return;
    }
    if (dashEl) dashEl.hidden = true;
    if (viewEl) viewEl.style.display = '';
    if (shelvesEl) shelvesEl.style.display = '';
    A.st.ds = sh.ds; A.st.viz = sh.viz; A.st.enc = Object.assign({}, sh.enc);
    A.st.filters = (sh.filters || []).slice(); A.st.year = sh.year; A.st.sort = sh.sort || 'big';
    SEM.ensureWorkspaceSource(sh.ds);
    A.paint();
  }

  function addSheet(copyFrom) {
    syncActiveSheetFromApp();
    var A = curApp(), idx = W.sheets.filter(function (s) { return s.type === 'sheet'; }).length + 1;
    var id = 'sheet' + Date.now();
    var base = copyFrom || curSheet();
    var sh = {
      id: id, name: copyFrom ? (base.name + ' (copy)') : ('Sheet ' + idx), type: 'sheet',
      ds: (base && base.ds) || A.st.ds,
      viz: copyFrom ? base.viz : (idx % 2 === 0 ? 'bar' : 'table'),
      enc: copyFrom ? Object.assign({}, base.enc) : {},
      filters: copyFrom ? JSON.parse(JSON.stringify(base.filters || [])) : [],
      year: base ? base.year : null, sort: (base && base.sort) || 'big', sortBy: '', sortDir: 'desc',
      tableCalc: (base && base.tableCalc) || 'none', fmtCfg: copyFrom ? JSON.parse(JSON.stringify(base.fmtCfg || {})) : {},
      tooltipTpl: (base && base.tooltipTpl) || '', tableOpts: copyFrom ? JSON.parse(JSON.stringify(base.tableOpts || {})) : { breakBy: '', subtotals: true, grandTotal: false },
      pagesField: (base && base.pagesField) || ''
    };
    W.sheets.push(sh);
    loadSheetIntoApp(id);
    A.toast('Created ' + sh.name);
    return sh;
  }

  function addDashboard() {
    syncActiveSheetFromApp();
    var A = curApp();
    var normalSheets = W.sheets.filter(function (s) { return s.type === 'sheet'; });
    if (normalSheets.length < 2) {
      // Automatically create a second complementary sheet so the dashboard immediately has 2+ cross-filterable tiles
      var s1 = normalSheets[0];
      var fits = S.fits(s1.ds).filter(function (v) { return v.id !== s1.viz; });
      var v2 = (fits[0] && fits[0].id) || 'table';
      var s2 = {
        id: 'sheet_' + (Date.now() + 1), name: 'Sheet 2', type: 'sheet',
        ds: s1.ds, viz: v2, enc: {}, filters: [], year: s1.year, sort: 'big', sortBy: '', sortDir: 'desc',
        tableCalc: 'none', fmtCfg: {}, tooltipTpl: '', tableOpts: { breakBy: '', subtotals: true, grandTotal: false }, pagesField: ''
      };
      W.sheets.push(s2);
      normalSheets.push(s2);
    }
    var did = 'dash_' + Date.now(), idx = W.sheets.filter(function (s) { return s.type === 'dashboard'; }).length + 1;
    var dash = { id: did, name: 'Dashboard ' + idx, type: 'dashboard', tiles: normalSheets.slice(0, 4).map(function (s) { return s.id; }) };
    W.sheets.push(dash);
    W.dashCrossFilter = null;
    loadSheetIntoApp(did);
    A.toast(dash.name + ': click any mark to cross-filter every tile');
    return dash;
  }

  function renderDashboard(dash) {
    var stage = $('#stage'), grid = $('#dashboard-grid');
    if (!grid) { grid = h('div', 'dash-grid', null, stage); grid.id = 'dashboard-grid'; stage.insertBefore(grid, $('#sheetbar')); }
    grid.hidden = false; grid.innerHTML = '';
    $('#ttl').textContent = dash.name + ' (Interactive Cross-Filter Dashboard)';
    $('#sub').textContent = dash.tiles.length + ' sheets · click any mark in one tile to cross-filter the rest';
    var bar = h('div', 'dash-bar', null, grid);
    if (W.dashCrossFilter) {
      h('span', 'dash-cf', 'Cross-filter: ' + W.dashCrossFilter.field + ' = ' + W.dashCrossFilter.value, bar);
      var clr = h('button', 'dchip', 'Clear cross-filter ✕', bar);
      clr.onclick = function () { W.dashCrossFilter = null; renderDashboard(dash); };
    } else {
      h('span', 'hint', 'Click a mark on any tile to cross-filter the dashboard.', bar);
    }
    var tilesWrap = h('div', 'dash-tiles', null, grid);
    dash.tiles.forEach(function (tid) {
      var sh = W.sheets.filter(function (x) { return x.id === tid; })[0];
      if (!sh) return;
      var card = h('section', 'dash-tile', null, tilesWrap); card.dataset.sheet = sh.id;
      var head = h('div', 'dash-tile-h', null, card);
      h('b', null, sh.name + ' · ' + (S.byId('viz', sh.viz) || { title: sh.viz }).title, head);
      var openBtn = h('button', 'dchip', 'Open sheet', head);
      openBtn.onclick = function () { loadSheetIntoApp(sh.id); };
      var sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sv.setAttribute('class', 'dash-svg'); card.appendChild(sv);
      var flts = (sh.filters || []).slice();
      if (W.dashCrossFilter && W.dashCrossFilter.sourceSheetId !== sh.id && S.fieldOf(sh.ds, W.dashCrossFilter.field)) {
        flts.push([W.dashCrossFilter.field, W.dashCrossFilter.value]);
      }
      S.render(sv, sh.ds, sh.viz, sh.enc, {
        W: 540, H: 310, look: curApp().st.look, year: sh.year, filters: flts,
        sort: sh.sort, sortBy: sh.sortBy, sortDir: sh.sortDir, tableCalc: sh.tableCalc, fmtCfg: sh.fmtCfg, tableOpts: sh.tableOpts
      });
      [].slice.call(sv.querySelectorAll('.mk')).forEach(function (n) {
        n.addEventListener('click', function (e) {
          e.stopPropagation();
          var f = n.__info && n.__info.filt;
          if (!f) return;
          if (W.dashCrossFilter && W.dashCrossFilter.field === f[0] && W.dashCrossFilter.value === f[1]) W.dashCrossFilter = null;
          else W.dashCrossFilter = { ds: sh.ds, field: f[0], value: f[1], sourceSheetId: sh.id };
          renderDashboard(dash);
        });
      });
    });
  }

  function renderSheetBar() {
    var sb = $('#sheetbar'); if (!sb) return;
    sb.innerHTML = '';
    W.sheets.forEach(function (sh) {
      var b = h('button', 'stab' + (sh.id === W.activeSheetId ? ' cur' : '') + (sh.type === 'dashboard' ? ' is-dash' : ''), (sh.type === 'dashboard' ? '⊞ ' : '▤ ') + sh.name, sb);
      b.dataset.sheet = sh.id;
      b.onclick = function () { loadSheetIntoApp(sh.id); };
      b.addEventListener('contextmenu', function (e) {
        e.preventDefault();
        var nm = prompt('Rename "' + sh.name + '" (leave blank to duplicate):', sh.name);
        if (nm === null) return;
        if (nm.trim()) { sh.name = nm.trim(); renderSheetBar(); }
        else if (sh.type === 'sheet') addSheet(sh);
      });
    });
    var addS = h('button', 'stab add', '+ Sheet', sb); addS.id = 'btn-add-sheet'; addS.title = 'Add a new sheet tab'; addS.onclick = function () { addSheet(); };
    var addD = h('button', 'stab add', '+ Dashboard', sb); addD.id = 'btn-add-dash'; addD.title = 'Create a cross-filtering dashboard'; addD.onclick = function () { addDashboard(); };
  }

  function rewriteFieldInSheets(ds, oldF, newF) {
    var n = 0;
    W.sheets.forEach(function (sh) {
      if (sh.type !== 'sheet' || sh.ds !== ds) return;
      Object.keys(sh.enc || {}).forEach(function (k) {
        if (sh.enc[k] === oldF) { sh.enc[k] = newF; n++; }
      });
      (sh.filters || []).forEach(function (f) {
        if (Array.isArray(f)) {
          if ((f[0] === '!' || f[0] === 'in') && f[1] === oldF) { f[1] = newF; n++; }
          else if (f[0] === oldF) { f[0] = newF; n++; }
        } else if (f && f.field === oldF) { f.field = newF; n++; }
      });
    });
    return n;
  }

  /* ---- Generic Modal Dialog helper ---- */
  function openModal(id, title, subtitle, buildFn) {
    var old = $('#work-modal'); if (old) old.remove();
    var ov = h('div', 'wmodal-bg', null, document.body); ov.id = 'work-modal'; ov.dataset.modal = id; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true');
    var box = h('div', 'wmodal', null, ov);
    var hd = h('div', 'wmodal-h', null, box);
    var ht = h('div', null, null, hd); h('h2', null, title, ht); if (subtitle) h('p', 'hint', subtitle, ht);
    var cls = h('button', 'wmodal-x', '✕', hd); cls.setAttribute('aria-label', 'Close'); cls.onclick = function () { ov.remove(); };
    var body = h('div', 'wmodal-b', null, box);
    ov.addEventListener('click', function (e) { if (e.target === ov) ov.remove(); });
    ov.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); ov.remove(); } });
    buildFn(body, function () { ov.remove(); });
    return ov;
  }

  /* ---- SL01 + SL02 + SL08 + SL20: Data Source, Universe, Relationships, Contexts & Blending Modal ---- */
  function openModelModal() {
    var A = curApp(), st = A.st;
    openModal('model', 'Data Source, Semantic Universe & Relationships', 'Multi-table universes (SL01), editable joins & cardinalities (SL02), chasm/fan trap contexts (SL08), and multi-source blending (SL20).', function (body, close) {
      var tabs = h('div', 'wtabs', null, body), content = h('div', 'wtab-body', null, body);
      var mode = 'universe';
      function renderTab(t) {
        mode = t;
        tabs.querySelectorAll('button').forEach(function (b) { b.classList.toggle('on', b.dataset.t === t); });
        content.innerHTML = '';
        if (t === 'universe') renderUniverseTab(content, close);
        else renderBlendTab(content, close);
      }
      [['universe', 'Universes, Joins & Contexts'], ['blend', 'Workspace Sources & Blending (' + SEM.st().workspaceSources.length + ')']].forEach(function (x) {
        var b = h('button', 'wtab', x[1], tabs); b.dataset.t = x[0]; b.onclick = function () { renderTab(x[0]); };
      });
      renderTab('universe');
    });
  }

  function renderUniverseTab(content, close) {
    var A = curApp(), univs = R.universes || [];
    var selU = univs[0] ? univs[0].id : '';
    var top = h('div', 'wrow', null, content);
    h('label', null, 'Universe: ', top);
    var sel = h('select', 'wselect', null, top); sel.id = 'univ-select';
    univs.forEach(function (u) { var o = h('option', null, u.title, sel); o.value = u.id; });
    var canvasWrap = h('div', 'model-canvas', null, content);
    var trapBox = h('div', 'trap-box', null, content);
    var joinEd = h('div', 'join-ed', null, content);

    function drawUniv(uid) {
      selU = uid;
      var u = univs.filter(function (x) { return x.id === uid; })[0]; if (!u) return;
      var tables = u.tables.split('|'), joins = SEM.getJoins(uid);
      canvasWrap.innerHTML = '';
      var sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      sv.setAttribute('viewBox', '0 0 760 210'); sv.setAttribute('class', 'model-svg'); canvasWrap.appendChild(sv);
      var pos = {};
      tables.forEach(function (tb, i) {
        var x = 24 + i * 250, y = i === 1 ? 20 : 60;
        pos[tb] = { x: x, y: y, w: 205, h: 112 };
      });
      // Draw join noodles first
      joins.forEach(function (j) {
        var a = pos[j.left_table], b = pos[j.right_table]; if (!a || !b) return;
        var x1 = a.x + a.w, y1 = a.y + a.h / 2, x2 = b.x, y2 = b.y + b.h / 2;
        if (a.x > b.x) { x1 = a.x; x2 = b.x + b.w; }
        var mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - (j.context && /loop/.test(j.context) ? 28 : 0);
        var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M' + x1 + ',' + y1 + ' Q' + mx + ',' + my + ' ' + x2 + ',' + y2);
        path.setAttribute('class', 'join-edge' + (j.cardinality === 'n-n' ? ' trap' : ''));
        path.dataset.join = j.id;
        path.onclick = function () { showJoinEditor(j); };
        sv.appendChild(path);
        var txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        txt.setAttribute('x', mx); txt.setAttribute('y', my - 4); txt.setAttribute('text-anchor', 'middle'); txt.setAttribute('class', 'join-lbl');
        txt.textContent = j.cardinality + ' (' + j.join_type + ')';
        txt.onclick = function () { showJoinEditor(j); };
        sv.appendChild(txt);
      });
      // Draw table cards
      tables.forEach(function (tb) {
        var p = pos[tb], d = S.byId('datasets', tb) || { title: tb, n: 0 }, fs = S.fieldsOf(tb).slice(0, 4);
        var g = document.createElementNS('http://www.w3.org/2000/svg', 'g'); g.setAttribute('class', 'model-tbl'); g.dataset.table = tb;
        var rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', p.x); rect.setAttribute('y', p.y); rect.setAttribute('width', p.w); rect.setAttribute('height', p.h); rect.setAttribute('rx', 8);
        g.appendChild(rect);
        var t1 = document.createElementNS('http://www.w3.org/2000/svg', 'text'); t1.setAttribute('x', p.x + 10); t1.setAttribute('y', p.y + 20); t1.setAttribute('class', 'mtbl-h'); t1.textContent = tb + ' (' + d.n + ')'; g.appendChild(t1);
        fs.forEach(function (f, fi) {
          var tf = document.createElementNS('http://www.w3.org/2000/svg', 'text'); tf.setAttribute('x', p.x + 10); tf.setAttribute('y', p.y + 38 + fi * 16); tf.setAttribute('class', 'mtbl-f');
          tf.textContent = (f.kind === 'measure' ? 'Σ ' : 'D ') + f.field; g.appendChild(tf);
        });
        sv.appendChild(g);
      });

      // Trap & Context resolver (SL08)
      trapBox.innerHTML = '';
      var traps = SEM.detectTraps(uid);
      if (traps.length) {
        var th = h('div', 'trap-warn', '⚠ ' + traps.length + ' join trap(s) detected: ' + traps.map(function (tr) { return tr.type.toUpperCase(); }).join(', '), trapBox);
        traps.forEach(function (tr) { h('p', 'hint', '• ' + tr.message, trapBox); });
      }
      var ctxs = (R.contexts || []).filter(function (c) { return c.universe === uid; });
      var crow = h('div', 'wrow', null, trapBox);
      h('b', null, 'Resolve with Context: ', crow);
      ctxs.forEach(function (ctx) {
        var cb = h('button', 'dchip' + (SEM.st().activeContext[uid] === ctx.id ? ' on' : ''), ctx.label, crow);
        cb.dataset.ctx = ctx.id; cb.title = ctx.why;
        cb.onclick = function () {
          var res = SEM.buildUniverseDataset(uid, ctx.id);
          if (res) {
            A.pickDataset(res.dsId);
            close();
            A.toast('Loaded ' + u.title + ' using ' + ctx.label + ' (' + res.rows.length + ' safe merged rows)');
          }
        };
      });

      // Join table + editor (SL02)
      joinEd.innerHTML = '';
      h('h4', null, 'Relationships & Cardinalities (click to edit or Detect)', joinEd);
      var tbl = h('table', 'dtable', null, joinEd), tr0 = h('tr', null, null, tbl);
      ['Left', 'Key', 'Cardinality', 'Join', 'Right', 'Actions'].forEach(function (x) { h('th', null, x, tr0); });
      joins.forEach(function (j) {
        var tr = h('tr', null, null, tbl); tr.dataset.joinRow = j.id;
        h('td', null, j.left_table, tr); h('td', null, j.left_key + ' = ' + j.right_key, tr);
        var tdC = h('td', null, null, tr);
        var cSel = h('select', 'wselect-sm', null, tdC); cSel.dataset.cardFor = j.id;
        ['1-1', '1-n', 'n-1', 'n-n'].forEach(function (cv) { var o = h('option', null, cv, cSel); o.value = cv; if (j.cardinality === cv) o.selected = true; });
        cSel.onchange = function () { j.cardinality = cSel.value; SEM.upsertJoin(j); drawUniv(uid); };
        var tdT = h('td', null, null, tr);
        var tSel = h('select', 'wselect-sm', null, tdT);
        ['left', 'inner', 'full'].forEach(function (tv) { var o = h('option', null, tv, tSel); o.value = tv; if (j.join_type === tv) o.selected = true; });
        tSel.onchange = function () { j.join_type = tSel.value; SEM.upsertJoin(j); drawUniv(uid); };
        h('td', null, j.right_table, tr);
        var tdA = h('td', null, null, tr);
        var det = h('button', 'dchip', 'Detect', tdA); det.dataset.detectFor = j.id;
        det.onclick = function () {
          var dRes = SEM.detectCardinality(j.left_table, j.left_key, j.right_table, j.right_key);
          j.cardinality = dRes.cardinality; SEM.upsertJoin(j); drawUniv(uid);
          A.toast('Detected ' + dRes.cardinality + ' (' + dRes.matchedKeys + ' matched keys)');
        };
      });
    }
    function showJoinEditor(j) { var el = joinEd.querySelector('[data-card-for="' + j.id + '"]'); if (el) el.focus(); }
    sel.onchange = function () { drawUniv(sel.value); };
    drawUniv(selU);
  }

  function renderBlendTab(content, close) {
    var A = curApp(), curDs = A.st.ds;
    SEM.ensureWorkspaceSource(curDs);
    h('p', 'hint', 'Add multiple data sources to this workspace and blend a secondary measure onto the primary source via linking fields (SL20).', content);
    var srcRow = h('div', 'wrow', null, content);
    h('b', null, 'Active workspace sources: ', srcRow);
    SEM.st().workspaceSources.forEach(function (sId) {
      var b = h('button', 'dchip' + (sId === curDs ? ' on' : ''), sId, srcRow);
      b.onclick = function () { A.pickDataset(sId); close(); };
    });
    var addSel = h('select', 'wselect', null, srcRow); addSel.id = 'blend-add-src';
    R.datasets.filter(function (d) { return !d.hidden; }).forEach(function (d) { var o = h('option', null, d.title + ' (' + d.id + ')', addSel); o.value = d.id; if (d.id === 'co2-map' && curDs === 'world') o.selected = true; });
    var addBtn = h('button', 'dchip', '+ Add source', srcRow);
    addBtn.onclick = function () { SEM.ensureWorkspaceSource(addSel.value); renderBlendTab(content, close); };

    // Blend form
    var form = h('div', 'wbox', null, content);
    h('h4', null, 'Blend Secondary Source into "' + curDs + '"', form);
    var r1 = h('div', 'wrow', null, form);
    h('label', null, 'Secondary source: ', r1);
    var secSel = h('select', 'wselect', null, r1); secSel.id = 'blend-sec';
    R.datasets.filter(function (d) { return !d.hidden && d.id !== curDs; }).forEach(function (d) { var o = h('option', null, d.id + ' — ' + d.title, secSel); o.value = d.id; if (d.id === 'co2-map') o.selected = true; });
    var r2 = h('div', 'wrow', null, form);
    h('label', null, 'Link Primary field: ', r2);
    var pkSel = h('select', 'wselect', null, r2); pkSel.id = 'blend-pk';
    S.fieldsOf(curDs).filter(function (f) { return f.kind !== 'measure'; }).forEach(function (f) { var o = h('option', null, f.field, pkSel); o.value = f.field; });
    h('label', null, ' = Secondary field: ', r2);
    var skSel = h('select', 'wselect', null, r2); skSel.id = 'blend-sk';
    var r3 = h('div', 'wrow', null, form);
    h('label', null, 'Measure to blend in: ', r3);
    var smSel = h('select', 'wselect', null, r3); smSel.id = 'blend-measure';

    function refillSec() {
      var sds = secSel.value; skSel.innerHTML = ''; smSel.innerHTML = '';
      S.fieldsOf(sds).filter(function (f) { return f.kind !== 'measure'; }).forEach(function (f) { var o = h('option', null, f.field, skSel); o.value = f.field; if (f.field === pkSel.value || (pkSel.value === 'country' && f.field === 'name')) o.selected = true; });
      S.fieldsOf(sds).filter(function (f) { return f.kind === 'measure'; }).forEach(function (f) { var o = h('option', null, f.label + ' (' + f.field + ')', smSel); o.value = f.field; });
    }
    secSel.onchange = refillSec; pkSel.onchange = refillSec; refillSec();

    var go = h('button', 'dchip primary', '🔗 Blend Field into Workspace', form); go.id = 'blend-apply';
    go.onclick = function () {
      SEM.addBlend(curDs, pkSel.value, secSel.value, skSel.value, smSel.value);
      A.paint('Blended ' + smSel.value + ' from ' + secSel.value + ' via ' + pkSel.value + ' = ' + skSel.value);
      close();
    };
  }

  /* ---- SL06 + SL07: Calculated Field & LOD Formula Editor ---- */
  function openCalcModal(seedField) {
    var A = curApp(), ds = A.st.ds;
    openModal('calc', 'Calculated Field & LOD Formula Editor', 'Supports arithmetic, IF(), aggregations, Tableau {FIXED/INCLUDE/EXCLUDE} LODs, BO IN/FORALL/FOREACH contexts, and [Parameters].', function (body, close) {
      var r1 = h('div', 'wrow', null, body);
      var nmIn = h('input', 'dinput', null, r1); nmIn.id = 'calc-name'; nmIn.placeholder = 'Field name (e.g. Regional Avg Life Exp)';
      var kindSel = h('select', 'wselect', null, r1); kindSel.id = 'calc-kind';
      [['measure', 'Measure (Σ)'], ['dim', 'Dimension (D)']].forEach(function (x) { var o = h('option', null, x[1], kindSel); o.value = x[0]; });
      var ta = h('textarea', 'dnote calc-ta', null, body); ta.id = 'calc-formula'; ta.rows = 4;
      ta.value = seedField ? ('[' + seedField + ']') : '';
      ta.placeholder = 'Examples:\n[life_expectancy] - {FIXED [region] : AVG([life_expectancy])}\nIF([avg_grade] >= 85, "Honors", "Standard")';
      var status = h('div', 'calc-status', 'Type a formula to validate live', body); status.id = 'calc-status';

      // Quick insert chips: Fields, Params, Functions from rows/functions.csv
      var ins = h('div', 'calc-ins', null, body);
      var fCol = h('div', null, null, ins); h('b', null, 'Fields & Parameters (click to insert)', fCol);
      var fList = h('div', 'calc-chips', null, fCol);
      S.fieldsOf(ds).forEach(function (f) {
        var b = h('button', 'dchip', '[' + f.field + ']', fList);
        b.onclick = function () { ta.value += (ta.value && !/\s$/.test(ta.value) ? ' ' : '') + '[' + f.field + ']'; check(); ta.focus(); };
      });
      SEM.st().params.forEach(function (p) {
        var b = h('button', 'dchip param', '[' + p.name + ']', fList);
        b.onclick = function () { ta.value += ' [' + p.name + ']'; check(); ta.focus(); };
      });

      var fnCol = h('div', null, null, ins); h('b', null, 'Functions & LODs (rows/functions.csv)', fnCol);
      var fnList = h('div', 'calc-fns', null, fnCol);
      (R.functions || []).forEach(function (fn) {
        var b = h('button', 'fn-item', null, fnList);
        h('b', null, fn.name, b); h('small', null, fn.syntax + ' — ' + fn.about, b);
        b.onclick = function () { ta.value = ta.value ? (ta.value + ' ' + fn.example) : fn.example; check(); ta.focus(); };
      });

      function check() {
        var v = SEM.validateFormula(ds, ta.value);
        if (v.ok) {
          status.className = 'calc-status ok';
          status.textContent = '✓ Valid formula · preview row 1: ' + (typeof v.preview === 'number' ? S.fmt(v.preview) : String(v.preview)) + ' (' + v.inferredKind + ')';
          if (!kindSel.dataset.touched) kindSel.value = v.inferredKind;
        } else {
          status.className = 'calc-status err';
          status.textContent = '✕ ' + v.error;
        }
        return v;
      }
      kindSel.onchange = function () { kindSel.dataset.touched = '1'; };
      ta.oninput = check;
      if (ta.value) check();

      var foot = h('div', 'wrow end', null, body);
      var saveBtn = h('button', 'dchip primary', 'Create Calculated Field', foot); saveBtn.id = 'calc-save';
      saveBtn.onclick = function () {
        var v = check(); if (!v.ok) return;
        var label = nmIn.value.trim() || 'Calc ' + ((SEM.st().calcs[ds] || []).length + 1);
        SEM.addCalc(ds, { label: label, formula: ta.value.trim(), kind: kindSel.value });
        A.paint('Created calculated field "' + label + '"');
        close();
      };
    });
  }

  /* ---- SL11: Edit Aliases ---- */
  function openAliasModal(fieldName) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('aliases', 'Edit Aliases · ' + f.label, 'Set display labels for values of ' + f.label + ' while preserving source keys.', function (body, close) {
      var vals = []; var seen = {};
      S.D[ds].forEach(function (r) { var k = String(r[fieldName]); if (!seen[k]) { seen[k] = 1; vals.push(k); } });
      vals.sort();
      var cur = SEM.getAliases(ds, fieldName), inputs = {};
      var tbl = h('table', 'dtable', null, body), tr0 = h('tr', null, null, tbl);
      h('th', null, 'Source Value', tr0); h('th', null, 'Display Alias', tr0);
      vals.slice(0, 100).forEach(function (v) {
        var tr = h('tr', null, null, tbl); h('td', null, v, tr);
        var td = h('td', null, null, tr), inp = h('input', 'dinput sm', null, td);
        inp.value = cur[v] || ''; inp.placeholder = v; inp.dataset.aliasVal = v;
        inputs[v] = inp;
      });
      var foot = h('div', 'wrow end', null, body);
      var sv = h('button', 'dchip primary', 'Save Aliases', foot); sv.id = 'alias-save';
      sv.onclick = function () {
        Object.keys(inputs).forEach(function (k) { SEM.setAlias(ds, fieldName, k, inputs[k].value.trim()); });
        A.paint('Saved aliases for ' + f.label); close();
      };
    });
  }

  /* ---- SL12: Create Group of Values ---- */
  function openGroupModal(fieldName, preselectedVals) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('group', 'Create Group · ' + f.label, 'Bundle selected values into a named group (creates a new dimension field).', function (body, close) {
      var nm = h('input', 'dinput', null, body); nm.id = 'grp-name'; nm.value = f.label + ' (group)';
      var r1 = h('div', 'wrow', null, body);
      var bucketIn = h('input', 'dinput', null, r1); bucketIn.id = 'grp-bucket'; bucketIn.placeholder = 'Group label (e.g. Focus Group)'; bucketIn.value = 'Focus Group';
      var otherIn = h('input', 'dinput', null, r1); otherIn.id = 'grp-other'; otherIn.placeholder = 'Label for ungrouped (blank = keep original)'; otherIn.value = 'Other';
      var vals = []; var seen = {};
      S.D[ds].forEach(function (r) { var k = String(r[fieldName]); if (!seen[k]) { seen[k] = 1; vals.push(k); } });
      vals.sort();
      var box = h('div', 'dpick', null, body);
      vals.slice(0, 120).forEach(function (v, idx) {
        var l = h('label', null, null, box), cb = document.createElement('input'); cb.type = 'checkbox'; cb.value = v;
        cb.checked = preselectedVals ? preselectedVals.map(String).indexOf(v) >= 0 : idx < 2;
        l.appendChild(cb); h('span', null, String(S.disp(ds, fieldName, v)), l);
      });
      var sv = h('button', 'dchip primary', 'Create Group Field', body); sv.id = 'grp-save';
      sv.onclick = function () {
        var map = {}, bLab = bucketIn.value.trim() || 'Grouped';
        [].slice.call(box.querySelectorAll('input:checked')).forEach(function (cb) { map[cb.value] = bLab; });
        var rec = SEM.addGroup(ds, { baseField: fieldName, label: nm.value.trim() || (f.label + ' (group)'), map: map, otherLabel: otherIn.value.trim() });
        A.paint('Created group "' + rec.label + '"'); close();
      };
    });
  }

  /* ---- SL13: Create Set & Combined Set ---- */
  function openSetModal(fieldName, preselectedVals) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('set', 'Create Set / Combined Set · ' + f.label, 'In/Out membership by list, condition, Top N, or combining two existing sets.', function (body, close) {
      var nm = h('input', 'dinput', null, body); nm.id = 'set-name'; nm.value = f.label + ' Set';
      var modeSel = h('select', 'wselect', null, body); modeSel.id = 'set-mode';
      [['list', 'By picked values'], ['cond', 'By formula condition'], ['top', 'By Top / Bottom N'], ['combined', 'Combined Set (Union / Intersect / Except)']].forEach(function (x) { var o = h('option', null, x[1], modeSel); o.value = x[0]; });
      var area = h('div', 'wbox', null, body);
      var vals = []; var seen = {};
      S.D[ds].forEach(function (r) { var k = String(r[fieldName]); if (!seen[k]) { seen[k] = 1; vals.push(k); } });
      vals.sort();

      function renderMode() {
        area.innerHTML = '';
        if (modeSel.value === 'list') {
          var box = h('div', 'dpick', null, area);
          vals.slice(0, 100).forEach(function (v, idx) {
            var l = h('label', null, null, box), cb = document.createElement('input'); cb.type = 'checkbox'; cb.value = v;
            cb.checked = preselectedVals ? preselectedVals.map(String).indexOf(v) >= 0 : idx < 2;
            l.appendChild(cb); h('span', null, String(S.disp(ds, fieldName, v)), l);
          });
        } else if (modeSel.value === 'cond') {
          var ci = h('input', 'dinput', null, area); ci.id = 'set-cond';
          var m0 = (S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; })[0] || {}).field || '';
          ci.value = m0 ? ('[' + m0 + '] > 50') : '';
        } else if (modeSel.value === 'top') {
          var r = h('div', 'wrow', null, area);
          var nIn = h('input', 'dinput sm', null, r); nIn.id = 'set-topn'; nIn.type = 'number'; nIn.value = '5';
          var mSel = h('select', 'wselect', null, r); mSel.id = 'set-topm';
          S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; }).forEach(function (m) { var o = h('option', null, m.label, mSel); o.value = m.field; });
        } else {
          var existing = SEM.st().sets[ds] || [];
          if (existing.length < 2) { h('p', 'hint', 'Create at least 2 sets on this dataset first, then combine them here.', area); return; }
          var r2 = h('div', 'wrow', null, area);
          var lSel = h('select', 'wselect', null, r2); lSel.id = 'set-left';
          var opSel = h('select', 'wselect', null, r2); opSel.id = 'set-op';
          var rSel = h('select', 'wselect', null, r2); rSel.id = 'set-right';
          existing.forEach(function (s, idx) {
            var o1 = h('option', null, s.label, lSel); o1.value = s.id; if (idx === 0) o1.selected = true;
            var o2 = h('option', null, s.label, rSel); o2.value = s.id; if (idx === 1) o2.selected = true;
          });
          [['UNION', 'All members (UNION)'], ['INTERSECT', 'Shared members (INTERSECT)'], ['LEFT_EXCEPT', 'Left except Right'], ['RIGHT_EXCEPT', 'Right except Left']].forEach(function (x) { var o = h('option', null, x[1], opSel); o.value = x[0]; });
        }
      }
      modeSel.onchange = renderMode; renderMode();
      var sv = h('button', 'dchip primary', 'Save Set', body); sv.id = 'set-save';
      sv.onclick = function () {
        var m = modeSel.value, spec = { baseField: fieldName, label: nm.value.trim() || (f.label + ' Set'), mode: m };
        if (m === 'list') spec.values = [].slice.call(area.querySelectorAll('input:checked')).map(function (c) { return c.value; });
        else if (m === 'cond') spec.cond = $('#set-cond', area).value;
        else if (m === 'top') { spec.topN = +$('#set-topn', area).value || 5; spec.topMeasure = $('#set-topm', area).value; }
        else { spec.left = $('#set-left', area).value; spec.right = $('#set-right', area).value; spec.op = $('#set-op', area).value; }
        var rec = SEM.addSet(ds, spec);
        A.paint('Created set "' + rec.label + '" (In / Out)'); close();
      };
    });
  }

  /* ---- SL14: Create Bins ---- */
  function openBinsModal(fieldName) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    var nums = S.D[ds].map(function (r) { return r[fieldName]; }).filter(function (v) { return typeof v === 'number'; });
    var lo = Math.min.apply(null, nums), hi = Math.max.apply(null, nums), sug = Math.max(1, Math.round((hi - lo) / 8 * 10) / 10);
    openModal('bins', 'Create Bins · ' + f.label, 'Range ' + S.fmt(lo) + ' to ' + S.fmt(hi) + '. Creates a discrete bin dimension for histograms.', function (body, close) {
      var nm = h('input', 'dinput', null, body); nm.id = 'bin-name'; nm.value = f.label + ' (bin)';
      var r = h('div', 'wrow', null, body);
      h('label', null, 'Bin size: ', r);
      var sz = h('input', 'dinput sm', null, r); sz.id = 'bin-size'; sz.type = 'number'; sz.step = 'any'; sz.value = String(sug);
      var sv = h('button', 'dchip primary', 'Create Bins', body); sv.id = 'bin-save';
      sv.onclick = function () {
        var rec = SEM.addBin(ds, { baseField: fieldName, label: nm.value.trim(), size: +sz.value || sug });
        A.paint('Created bins "' + rec.label + '"'); close();
      };
    });
  }

  /* ---- SL15: Create / Edit Parameter ---- */
  function openParamModal() {
    var A = curApp();
    openModal('param', 'Create Parameter (Reader Control)', 'Parameters show live controls on the view and plug into Calculated Fields [Name], Top N filters, and Bins.', function (body, close) {
      var nm = h('input', 'dinput', null, body); nm.id = 'param-name'; nm.placeholder = 'Parameter name (e.g. Threshold)'; nm.value = 'Threshold';
      var r = h('div', 'wrow', null, body);
      var tSel = h('select', 'wselect', null, r); tSel.id = 'param-type';
      [['number', 'Number (Slider)'], ['list', 'List (Dropdown)'], ['string', 'Text']].forEach(function (x) { var o = h('option', null, x[1], tSel); o.value = x[0]; });
      var val = h('input', 'dinput sm', null, r); val.id = 'param-val'; val.value = '75'; val.placeholder = 'Current value';
      var r2 = h('div', 'wrow', null, body);
      var mn = h('input', 'dinput sm', null, r2); mn.id = 'param-min'; mn.type = 'number'; mn.value = '0'; mn.placeholder = 'Min';
      var mx = h('input', 'dinput sm', null, r2); mx.id = 'param-max'; mx.type = 'number'; mx.value = '100'; mx.placeholder = 'Max';
      var stp = h('input', 'dinput sm', null, r2); stp.id = 'param-step'; stp.type = 'number'; stp.value = '5'; stp.placeholder = 'Step';
      var sv = h('button', 'dchip primary', 'Create & Show Control', body); sv.id = 'param-save';
      sv.onclick = function () {
        var rec = SEM.upsertParam({ name: nm.value.trim() || 'Param', type: tSel.value, value: val.value, min: +mn.value, max: +mx.value, step: +stp.value || 1, choices: val.value.split(','), shown: true });
        A.paint('Parameter "' + rec.name + '" added to stage controls'); close();
      };
    });
  }

  /* ---- SL09: Default Aggregation & Number Format per Measure ---- */
  function openDefaultAggModal(fieldName) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('defagg', 'Default Properties · ' + f.label, 'Set default aggregation and number format for this measure across all views.', function (body, close) {
      var r1 = h('div', 'wrow', null, body);
      h('label', null, 'Default aggregation: ', r1);
      var aSel = h('select', 'wselect', null, r1); aSel.id = 'def-agg';
      ['sum', 'mean', 'median', 'min', 'max', 'count', 'countd'].forEach(function (ag) { var o = h('option', null, ag, aSel); o.value = ag; if ((f.agg || 'sum') === ag) o.selected = true; });
      var r2 = h('div', 'wrow', null, body);
      h('label', null, 'Default number format: ', r2);
      var fSel = h('select', 'wselect', null, r2); fSel.id = 'def-fmt';
      var curFmt = SEM.fieldFormat(ds, fieldName);
      (R.formats || []).forEach(function (fr) { var o = h('option', null, fr.label, fSel); o.value = fr.id; if (curFmt.id === fr.id) o.selected = true; });
      var sv = h('button', 'dchip primary', 'Apply Default Properties', body); sv.id = 'def-save';
      sv.onclick = function () {
        SEM.setDefaultAgg(ds, fieldName, aSel.value);
        SEM.setDefaultFormat(ds, fieldName, fSel.value);
        A.paint(f.label + ': default ' + aSel.value + ', format ' + fSel.value); close();
      };
    });
  }

  /* ---- SL04: Change Object Type (Dimension / Measure / Detail Attribute) ---- */
  function openFieldTypeModal(fieldName) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('fieldtype', 'Object Type · ' + f.label, 'Choose Dimension (D), Measure (Σ), or Detail / Attribute (ATTR) attached to a dimension.', function (body, close) {
      var tSel = h('select', 'wselect', null, body); tSel.id = 'ft-role';
      [['dim', 'Dimension (D)'], ['measure', 'Measure (Σ)'], ['detail', 'Detail / Attribute (ATTR)']].forEach(function (x) { var o = h('option', null, x[1], tSel); o.value = x[0]; if (SEM.effectiveRole(ds, f) === x[0]) o.selected = true; });
      var pSel = h('select', 'wselect', null, body); pSel.id = 'ft-parent';
      h('option', null, '(none)', pSel).value = '';
      S.fieldsOf(ds).filter(function (x) { return x.kind !== 'measure' && x.field !== fieldName; }).forEach(function (d) { var o = h('option', null, d.label, pSel); o.value = d.field; if (SEM.attrParentOf(ds, fieldName) === d.field) o.selected = true; });
      var sv = h('button', 'dchip primary', 'Save Object Type', body); sv.id = 'ft-save';
      sv.onclick = function () { SEM.setFieldRole(ds, fieldName, tSel.value, pSel.value); A.paint(f.label + ' is now ' + tSel.value); close(); };
    });
  }

  /* ---- SL05: Create Hierarchy ---- */
  function openHierarchyModal(seedFields) {
    var A = curApp(), ds = A.st.ds;
    openModal('hier', 'Create Drill Hierarchy', 'Order two or more dimensions from top level down; enables +/- drill and breadcrumbs.', function (body, close) {
      var nm = h('input', 'dinput', null, body); nm.id = 'hier-name'; nm.value = 'Custom Hierarchy';
      var dims = S.fieldsOf(ds).filter(function (f) { return f.kind !== 'measure'; });
      var picked = (seedFields || []).filter(function (fn) { return S.fieldOf(ds, fn) && S.fieldOf(ds, fn).kind !== 'measure'; });
      if (picked.length < 2) picked = dims.slice(0, 2).map(function (d) { return d.field; });
      // Order picked fields first in their exact hierarchy order, followed by remaining dims
      var ordered = picked.map(function (fn) { return S.fieldOf(ds, fn); }).concat(dims.filter(function (d) { return picked.indexOf(d.field) < 0; }));
      var box = h('div', 'dpick', null, body);
      ordered.forEach(function (d) {
        var l = h('label', null, null, box), cb = document.createElement('input'); cb.type = 'checkbox'; cb.value = d.field; cb.checked = picked.indexOf(d.field) >= 0;
        l.appendChild(cb); h('span', null, d.label + ' (' + d.field + ')', l);
      });
      var sv = h('button', 'dchip primary', 'Create Hierarchy', body); sv.id = 'hier-save';
      sv.onclick = function () {
        var lvls = [].slice.call(box.querySelectorAll('input:checked')).map(function (c) { return c.value; });
        if (lvls.length < 2) return A.toast('Pick at least 2 levels');
        SEM.addHierarchy(ds, nm.value.trim() || 'Hierarchy', lvls);
        A.paint('Hierarchy created: ' + lvls.join(' › ')); close();
      };
    });
  }

  /* ---- SL19: Replace References ---- */
  function openReplaceRefModal(oldField) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, oldField);
    openModal('repref', 'Replace References · ' + f.label, 'Rewrites shelves, filters, calculated formulas, and sheets referencing this field without breaking views.', function (body, close) {
      var sel = h('select', 'wselect', null, body); sel.id = 'repref-target';
      S.fieldsOf(ds).filter(function (x) { return x.field !== oldField; }).forEach(function (x) { var o = h('option', null, x.label + ' (' + x.field + ', ' + x.kind + ')', sel); o.value = x.field; });
      var sv = h('button', 'dchip primary', 'Replace References', body); sv.id = 'repref-save';
      sv.onclick = function () {
        var cnt = SEM.replaceReferences(ds, oldField, sel.value);
        A.paint('Replaced ' + cnt + ' reference(s) from ' + oldField + ' to ' + sel.value); close();
      };
    });
  }

  /* ---- SL18: Row-Level Security Switcher ---- */
  function openRLSModal() {
    var A = curApp();
    openModal('rls', 'Row-Level Security & Object Restrictions (SL18)', 'Switch active security profile (rows/rls_profiles.csv). Enforced before aggregation, LOVs, and charts.', function (body, close) {
      var cur = SEM.activeRLS().id;
      (R.rls_profiles || []).forEach(function (p) {
        var b = h('button', 'rls-card' + (p.id === cur ? ' on' : ''), null, body); b.dataset.rls = p.id;
        h('b', null, p.label + ' (' + p.role + ')', b);
        h('small', null, p.about + (p.row_predicate ? ' · Row rule: ' + p.row_predicate : '') + (p.hidden_fields ? ' · Restricted fields: ' + p.hidden_fields : ''), b);
        b.onclick = function () { SEM.setRLS(p.id); A.paint('Security profile: ' + p.label); close(); };
      });
    });
  }

  /* ---- SL17 + VW01 + VW11: Full 4-Tab Filter Dialog (LOV + Search + Cascading, Wildcard, Condition, Top/Bottom N per Group) ---- */
  function openFilterDialog(fieldName) {
    var A = curApp(), ds = A.st.ds, f = S.fieldOf(ds, fieldName);
    openModal('filter', 'Filter · ' + f.label, 'General LOV (all values, search, cascading), Wildcard, Condition, or Top/Bottom N (overall or per group).', function (body, close) {
      var tabs = h('div', 'wtabs', null, body), pane = h('div', 'wtab-body', null, body);
      var mode = 'lov';
      function draw(m) {
        mode = m; tabs.querySelectorAll('button').forEach(function (b) { b.classList.toggle('on', b.dataset.m === m); });
        pane.innerHTML = '';
        if (m === 'lov') {
          var sr = h('div', 'wrow', null, pane);
          var qIn = h('input', 'dinput', null, sr); qIn.id = 'flt-lov-search'; qIn.placeholder = 'Search all values…';
          var cascLab = h('label', 'wchk', null, sr), cascCb = document.createElement('input'); cascCb.type = 'checkbox'; cascCb.id = 'flt-casc'; cascLab.appendChild(cascCb); h('span', null, 'Relevant values only', cascLab);
          var excLab = h('label', 'wchk', null, sr), excCb = document.createElement('input'); excCb.type = 'checkbox'; excCb.id = 'flt-exc'; excLab.appendChild(excCb); h('span', null, 'Exclude', excLab);
          var listBox = h('div', 'dpick lov-list', null, pane);
          var selected = {};
          function buildVals() {
            var baseRows = cascCb.checked ? SEM.applyAllFilters(ds, S.D[ds], A.st.filters.filter(function (x) { return (Array.isArray(x) ? x[1] : x.field) !== fieldName; })) : SEM.applyRLS(ds, S.D[ds]);
            var counts = {}; baseRows.forEach(function (r) { var k = String(r[fieldName]); counts[k] = (counts[k] || 0) + 1; });
            var keys = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; });
            if (!Object.keys(selected).length) keys.forEach(function (k) { selected[k] = true; });
            var q = qIn.value.trim().toLowerCase();
            listBox.innerHTML = '';
            var shown = keys.filter(function (k) { return !q || String(S.disp(ds, fieldName, k)).toLowerCase().indexOf(q) >= 0 || k.toLowerCase().indexOf(q) >= 0; });
            h('div', 'hint', shown.length + ' of ' + keys.length + ' distinct values', listBox);
            shown.forEach(function (k) {
              var l = h('label', null, null, listBox), cb = document.createElement('input'); cb.type = 'checkbox'; cb.value = k; cb.checked = !!selected[k];
              cb.onchange = function () { selected[k] = cb.checked; };
              l.appendChild(cb); h('span', null, S.disp(ds, fieldName, k) + ' (' + counts[k] + ')', l);
            });
          }
          qIn.oninput = buildVals; cascCb.onchange = buildVals; buildVals();
          var btns = h('div', 'wrow end', null, pane);
          var allB = h('button', 'dchip', 'Select All', btns); allB.onclick = function () { Object.keys(selected).forEach(function (k) { selected[k] = true; }); buildVals(); };
          var noneB = h('button', 'dchip', 'Clear All', btns); noneB.onclick = function () { Object.keys(selected).forEach(function (k) { selected[k] = false; }); buildVals(); };
          var ap = h('button', 'dchip primary', 'Apply Filter', btns); ap.id = 'flt-apply';
          ap.onclick = function () {
            var keep = Object.keys(selected).filter(function (k) { return selected[k]; });
            A.push(); A.st.filters = A.st.filters.filter(function (x) { return !(x && x.field === fieldName && x.type === 'in'); });
            A.st.filters.push({ type: 'in', field: fieldName, values: keep, exclude: excCb.checked });
            A.paint(f.label + ': ' + (excCb.checked ? 'excluding ' : '') + keep.length + ' values'); close();
          };
        } else if (m === 'wildcard') {
          var opSel = h('select', 'wselect', null, pane); opSel.id = 'flt-wc-op';
          [['contains', 'Contains'], ['starts', 'Starts with'], ['ends', 'Ends with'], ['exact', 'Exact match']].forEach(function (x) { var o = h('option', null, x[1], opSel); o.value = x[0]; });
          var tx = h('input', 'dinput', null, pane); tx.id = 'flt-wc-text'; tx.placeholder = 'Match text…';
          var ap2 = h('button', 'dchip primary', 'Apply Wildcard Filter', pane); ap2.id = 'flt-apply';
          ap2.onclick = function () { A.push(); A.st.filters.push({ type: 'wildcard', field: fieldName, op: opSel.value, text: tx.value }); A.paint('Wildcard filter on ' + f.label); close(); };
        } else if (m === 'condition') {
          var r = h('div', 'wrow', null, pane);
          var mSel = h('select', 'wselect', null, r); mSel.id = 'flt-cond-m';
          S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; }).forEach(function (x) { var o = h('option', null, x.label, mSel); o.value = x.field; });
          var aSel = h('select', 'wselect', null, r); aSel.id = 'flt-cond-agg';
          ['sum', 'mean', 'min', 'max', 'median'].forEach(function (x) { var o = h('option', null, x, aSel); o.value = x; });
          var oSel = h('select', 'wselect', null, r); oSel.id = 'flt-cond-op';
          ['>=', '>', '<=', '<', '=', '!='].forEach(function (x) { var o = h('option', null, x, oSel); o.value = x; });
          var vIn = h('input', 'dinput sm', null, r); vIn.id = 'flt-cond-val'; vIn.type = 'number'; vIn.value = '50';
          var ap3 = h('button', 'dchip primary', 'Apply Condition Filter', pane); ap3.id = 'flt-apply';
          ap3.onclick = function () { A.push(); A.st.filters.push({ type: 'condition', field: fieldName, measure: mSel.value, agg: aSel.value, op: oSel.value, value: +vIn.value }); A.paint('Condition filter on ' + f.label); close(); };
        } else {
          var rt = h('div', 'wrow', null, pane);
          var dSel = h('select', 'wselect', null, rt); dSel.id = 'flt-top-dir';
          [['top', 'Top'], ['bottom', 'Bottom']].forEach(function (x) { var o = h('option', null, x[1], dSel); o.value = x[0]; });
          var nIn = h('input', 'dinput sm', null, rt); nIn.id = 'flt-top-n'; nIn.type = 'number'; nIn.value = '3';
          var tmSel = h('select', 'wselect', null, rt); tmSel.id = 'flt-top-m';
          S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; }).forEach(function (x) { var o = h('option', null, x.label, tmSel); o.value = x.field; });
          var rt2 = h('div', 'wrow', null, pane);
          h('label', null, 'Per group (optional, VW11): ', rt2);
          var pSel = h('select', 'wselect', null, rt2); pSel.id = 'flt-top-part';
          h('option', null, '(Overall — no partition)', pSel).value = '';
          S.fieldsOf(ds).filter(function (x) { return x.kind !== 'measure' && x.field !== fieldName; }).forEach(function (x) { var o = h('option', null, 'Per ' + x.label, pSel); o.value = x.field; });
          var ap4 = h('button', 'dchip primary', 'Apply Top N Filter', pane); ap4.id = 'flt-apply';
          ap4.onclick = function () {
            A.push(); A.st.filters.push({ type: 'top', field: fieldName, dir: dSel.value, n: +nIn.value || 5, measure: tmSel.value, agg: (S.fieldOf(ds, tmSel.value) || {}).agg || 'sum', partitionBy: pSel.value });
            A.paint((dSel.value === 'top' ? 'Top ' : 'Bottom ') + nIn.value + ' ' + f.label + (pSel.value ? ' per ' + pSel.value : '')); close();
          };
        }
      }
      [['lov', 'General (LOV)'], ['wildcard', 'Wildcard'], ['condition', 'Condition'], ['top', 'Top / Bottom N']].forEach(function (x) {
        var b = h('button', 'wtab', x[1], tabs); b.dataset.m = x[0]; b.onclick = function () { draw(x[0]); };
      });
      draw('lov');
    });
  }

  /* ---- OS04: Business Objects-style Query Panel ---- */
  function openQueryPanel() {
    var A = curApp(), ds = A.st.ds;
    var spec = SEM.st().querySpecs[ds] || { resultFields: S.fieldsOf(ds).slice(0, 4).map(function (f) { return f.field; }), queryFilters: [], scopeDepth: 1, applied: false };
    openModal('query', 'Query Panel (Result Objects, Filters & Scope of Analysis)', 'Pick Result Objects, add Query Filters, set drill scope, then Run Query (OS04).', function (body, close) {
      var grid = h('div', 'qp-grid', null, body);
      var col1 = h('div', 'qp-col', null, grid); h('h4', null, 'Available Universe Objects', col1);
      var col2 = h('div', 'qp-col', null, grid); h('h4', null, 'Result Objects', col2);
      var resBox = h('div', 'qp-res', null, col2);
      var picked = spec.resultFields.slice();

      function drawRes() {
        resBox.innerHTML = '';
        picked.forEach(function (fn, idx) {
          var f = S.fieldOf(ds, fn); if (!f) return;
          var pill = h('button', 'dchip', f.label + ' ✕', resBox); pill.dataset.qpRes = fn;
          pill.onclick = function () { picked.splice(idx, 1); drawRes(); };
        });
      }
      S.fieldsOf(ds).forEach(function (f) {
        var b = h('button', 'qp-obj', (f.kind === 'measure' ? 'Σ ' : 'D ') + f.label, col1); b.dataset.qpObj = f.field;
        b.onclick = function () { if (picked.indexOf(f.field) < 0) picked.push(f.field); drawRes(); };
      });
      drawRes();

      // Query Filters
      var qfSec = h('div', 'wbox', null, body); h('h4', null, 'Query Filters (before data loads)', qfSec);
      var qfRow = h('div', 'wrow', null, qfSec);
      var qfField = h('select', 'wselect', null, qfRow); qfField.id = 'qp-flt-field';
      S.fieldsOf(ds).forEach(function (f) { var o = h('option', null, f.label, qfField); o.value = f.field; });
      var qfOp = h('select', 'wselect', null, qfRow); qfOp.id = 'qp-flt-op';
      [['contains', 'contains'], ['>=', '>='], ['<=', '<='], ['exact', '=']].forEach(function (x) { var o = h('option', null, x[1], qfOp); o.value = x[0]; });
      var qfVal = h('input', 'dinput sm', null, qfRow); qfVal.id = 'qp-flt-val'; qfVal.placeholder = 'Value…';
      var qfList = spec.queryFilters.slice(), qfPreview = h('div', 'wrow', null, qfSec);
      function drawQf() {
        qfPreview.innerHTML = '';
        qfList.forEach(function (q, i) {
          var b = h('button', 'dchip', (q.field || '') + ' ' + (q.op || q.type) + ' ' + (q.text != null ? q.text : q.min != null ? q.min : q.max) + ' ✕', qfPreview);
          b.onclick = function () { qfList.splice(i, 1); drawQf(); };
        });
      }
      var addQf = h('button', 'dchip', '+ Add Filter', qfRow); addQf.id = 'qp-add-flt';
      addQf.onclick = function () {
        if (!qfVal.value.trim()) return;
        if (qfOp.value === '>=' || qfOp.value === '<=') qfList.push({ type: 'range', field: qfField.value, min: qfOp.value === '>=' ? +qfVal.value : '', max: qfOp.value === '<=' ? +qfVal.value : '' });
        else qfList.push({ type: 'wildcard', field: qfField.value, op: qfOp.value, text: qfVal.value.trim() });
        qfVal.value = ''; drawQf();
      };
      drawQf();

      var scRow = h('div', 'wrow', null, body);
      h('label', null, 'Scope of analysis (drill levels): ', scRow);
      var scSel = h('select', 'wselect', null, scRow); scSel.id = 'qp-scope';
      [0, 1, 2, 3].forEach(function (n) { var o = h('option', null, n + ' level' + (n === 1 ? '' : 's'), scSel); o.value = String(n); if (n === (spec.scopeDepth || 1)) o.selected = true; });
      var runBtn = h('button', 'dchip primary', '▶ Run Query', scRow); runBtn.id = 'qp-run';
      runBtn.onclick = function () {
        SEM.st().querySpecs[ds] = { resultFields: picked, queryFilters: qfList, scopeDepth: +scSel.value, applied: true };
        SEM.save();
        var dims = picked.filter(function (fn) { return S.fieldOf(ds, fn) && S.fieldOf(ds, fn).kind !== 'measure'; });
        var meas = picked.filter(function (fn) { return S.fieldOf(ds, fn) && S.fieldOf(ds, fn).kind === 'measure'; });
        var enc = {}; if (dims[0]) enc.x = dims[0]; if (meas[0]) enc.y = meas[0]; if (dims[1]) enc.color = dims[1];
        A.st.enc = enc;
        if (dims[0] && meas[0]) A.st.viz = 'bar';
        A.paint('Query ran: ' + picked.length + ' result objects, ' + qfList.length + ' query filter(s), scope ' + scSel.value);
        close();
      };
    });
  }

  /* ---- VW04: Quick Table Calculation Dialog ---- */
  function openTableCalcModal() {
    var A = curApp(), sh = curSheet();
    openModal('tcalc', 'Quick Table Calculation (VW04)', 'Applies directly on the active view (bars, lines, tables) from rows/table_calcs.csv.', function (body, close) {
      (R.table_calcs || []).forEach(function (tc) {
        var b = h('button', 'rls-card' + ((sh.tableCalc || 'none') === tc.id ? ' on' : ''), null, body); b.dataset.tcalc = tc.id;
        h('b', null, tc.label, b); h('small', null, tc.about, b);
        b.onclick = function () { sh.tableCalc = tc.id; A.paint('Table calculation: ' + tc.label); close(); };
      });
    });
  }

  /* ---- VW07: Format Numbers, Axes & Colours Pane ---- */
  function openFormatModal() {
    var A = curApp(), sh = curSheet(), fc = Object.assign({ numFmt: { id: 'inherit' }, xTitle: '', yTitle: '', yScale: '', yMin: '', yMax: '', grid: true, palette: 'auto' }, sh.fmtCfg || {});
    openModal('format', 'Format Numbers, Axes & Colours (VW07)', 'Customizes number formatting, axis titles/scale/range/gridlines, and colour palettes.', function (body, close) {
      var r1 = h('div', 'wrow', null, body);
      h('label', null, 'Number format: ', r1);
      var fSel = h('select', 'wselect', null, r1); fSel.id = 'fmt-num';
      h('option', null, 'Inherit from field', fSel).value = 'inherit';
      (R.formats || []).forEach(function (fr) { var o = h('option', null, fr.label, fSel); o.value = fr.id; if (fc.numFmt && fc.numFmt.id === fr.id) o.selected = true; });

      var r2 = h('div', 'wrow', null, body);
      h('label', null, 'X axis title: ', r2); var xt = h('input', 'dinput sm', null, r2); xt.id = 'fmt-xtitle'; xt.value = fc.xTitle || '';
      h('label', null, 'Y axis title: ', r2); var yt = h('input', 'dinput sm', null, r2); yt.id = 'fmt-ytitle'; yt.value = fc.yTitle || '';

      var r3 = h('div', 'wrow', null, body);
      h('label', null, 'Y scale: ', r3);
      var ys = h('select', 'wselect', null, r3); ys.id = 'fmt-yscale';
      [['', 'Linear'], ['log', 'Logarithmic'], ['sqrt', 'Square root']].forEach(function (x) { var o = h('option', null, x[1], ys); o.value = x[0]; if (fc.yScale === x[0]) o.selected = true; });
      h('label', null, 'Min: ', r3); var ymn = h('input', 'dinput xs', null, r3); ymn.id = 'fmt-ymin'; ymn.value = fc.yMin != null ? fc.yMin : '';
      h('label', null, 'Max: ', r3); var ymx = h('input', 'dinput xs', null, r3); ymx.id = 'fmt-ymax'; ymx.value = fc.yMax != null ? fc.yMax : '';
      var gLab = h('label', 'wchk', null, r3), gCb = document.createElement('input'); gCb.type = 'checkbox'; gCb.id = 'fmt-grid'; gCb.checked = fc.grid !== false; gLab.appendChild(gCb); h('span', null, 'Gridlines', gLab);

      var r4 = h('div', 'wrow', null, body);
      h('label', null, 'Colour palette (rows/palettes.csv): ', r4);
      var pSel = h('select', 'wselect', null, r4); pSel.id = 'fmt-palette';
      [['auto', 'Look default'], ['okabe', 'Okabe-Ito (Colorblind-safe)'], ['viridis', 'Viridis'], ['warm', 'Warm Ember'], ['earth', 'Earth'], ['desk', 'Desk Classic'], ['arcade', 'Arcade Neon']].forEach(function (x) { var o = h('option', null, x[1], pSel); o.value = x[0]; if (fc.palette === x[0]) o.selected = true; });

      var sv = h('button', 'dchip primary', 'Apply Formatting', body); sv.id = 'fmt-save';
      sv.onclick = function () {
        sh.fmtCfg = {
          numFmt: fSel.value === 'inherit' ? { id: 'inherit' } : SEM.getFormatRow(fSel.value),
          xTitle: xt.value.trim(), yTitle: yt.value.trim(), yScale: ys.value,
          yMin: ymn.value.trim(), yMax: ymx.value.trim(), grid: gCb.checked, palette: pSel.value
        };
        A.paint('Formatting applied'); close();
      };
    });
  }

  /* ---- VW08: Edit Tooltip Template ---- */
  function openTooltipModal() {
    var A = curApp(), ds = A.st.ds, sh = curSheet();
    openModal('tooltip', 'Edit Tooltip Template (VW08)', 'Insert field tokens like <mark>, <value>, <rank>, <pct_total> or any <field_name>.', function (body, close) {
      var ta = h('textarea', 'dnote', null, body); ta.id = 'tip-tpl'; ta.rows = 4;
      ta.value = sh.tooltipTpl || '<mark>\nValue: <value> (Rank <rank> · <pct_total>)';
      var toks = h('div', 'calc-chips', null, body);
      ['mark', 'value', 'rank', 'pct_total'].concat(S.fieldsOf(ds).map(function (f) { return f.field; })).forEach(function (tk) {
        var b = h('button', 'dchip', '<' + tk + '>', toks);
        b.onclick = function () { ta.value += ' <' + tk + '>'; ta.focus(); };
      });
      var foot = h('div', 'wrow end', null, body);
      var rst = h('button', 'dchip', 'Reset Default', foot); rst.onclick = function () { sh.tooltipTpl = ''; A.paint('Tooltip reset'); close(); };
      var sv = h('button', 'dchip primary', 'Save Tooltip', foot); sv.id = 'tip-save';
      sv.onclick = function () { sh.tooltipTpl = ta.value; A.toast('Custom tooltip saved'); close(); };
    });
  }

  function formatCustomTip(info, rank, totalMarks, pctStr) {
    var sh = curSheet(); if (!sh || !sh.tooltipTpl) return null;
    var r0 = (info.rows && info.rows[0]) || {};
    return sh.tooltipTpl.replace(/<([a-zA-Z0-9_]+)>/g, function (m, k) {
      if (k === 'mark') return String(info.say || '').split(':')[0];
      if (k === 'value') return typeof info.v === 'number' ? S.fmt(info.v) : String(info.say || '');
      if (k === 'rank') return rank + ' of ' + totalMarks;
      if (k === 'pct_total') return pctStr || '';
      if (r0[k] !== undefined) return String(S.disp(curApp().st.ds, k, r0[k]));
      return m;
    });
  }

  /* ---- VW06: Sort by Another Field ---- */
  function openSortFieldModal() {
    var A = curApp(), ds = A.st.ds, sh = curSheet();
    openModal('sort', 'Sort Marks (VW06)', 'Sort by value, name, or any other measure in the dataset, ascending or descending.', function (body, close) {
      var r = h('div', 'wrow', null, body);
      var fSel = h('select', 'wselect', null, r); fSel.id = 'sort-field';
      h('option', null, '(Current measure)', fSel).value = '';
      h('option', null, '(Alphabetical by name)', fSel).value = '__name__';
      S.fieldsOf(ds).filter(function (f) { return f.kind === 'measure'; }).forEach(function (f) { var o = h('option', null, f.label, fSel); o.value = f.field; if (sh.sortBy === f.field) o.selected = true; });
      var dSel = h('select', 'wselect', null, r); dSel.id = 'sort-dir';
      [['desc', 'Descending (biggest / Z–A)'], ['asc', 'Ascending (smallest / A–Z)']].forEach(function (x) { var o = h('option', null, x[1], dSel); o.value = x[0]; if ((sh.sortDir || 'desc') === x[0]) o.selected = true; });
      var sv = h('button', 'dchip primary', 'Apply Sort', body); sv.id = 'sort-save';
      sv.onclick = function () {
        if (fSel.value === '__name__') { A.st.sort = 'name'; sh.sortBy = ''; sh.sortDir = dSel.value; }
        else if (!fSel.value) { A.st.sort = dSel.value === 'asc' ? 'small' : 'big'; sh.sortBy = ''; sh.sortDir = dSel.value; }
        else { A.st.sort = 'field'; sh.sortBy = fSel.value; sh.sortDir = dSel.value; }
        A.paint('Sorted ' + (fSel.value || 'by value') + ' (' + dSel.value + ')'); close();
      };
    });
  }

  /* ---- VW12: Table Breaks, Sections & Subtotals ---- */
  function openTableBreaksModal() {
    var A = curApp(), ds = A.st.ds, sh = curSheet(), to = sh.tableOpts || {};
    openModal('breaks', 'Table Breaks, Sections & Subtotals (VW12)', 'Group rows into visual sections with bold subtotal rows and a grand total.', function (body, close) {
      var r = h('div', 'wrow', null, body);
      h('label', null, 'Break / Section by: ', r);
      var bSel = h('select', 'wselect', null, r); bSel.id = 'brk-field';
      h('option', null, '(None)', bSel).value = '';
      S.fieldsOf(ds).filter(function (f) { return f.kind !== 'measure'; }).forEach(function (f) { var o = h('option', null, f.label, bSel); o.value = f.field; if (to.breakBy === f.field) o.selected = true; });
      var sLab = h('label', 'wchk', null, body), sCb = document.createElement('input'); sCb.type = 'checkbox'; sCb.id = 'brk-sub'; sCb.checked = to.subtotals !== false; sLab.appendChild(sCb); h('span', null, 'Show subtotals per section', sLab);
      var gLab = h('label', 'wchk', null, body), gCb = document.createElement('input'); gCb.type = 'checkbox'; gCb.id = 'brk-grand'; gCb.checked = true; gLab.appendChild(gCb); h('span', null, 'Show Grand Total row', gLab);
      var sv = h('button', 'dchip primary', 'Apply Table Breaks', body); sv.id = 'brk-save';
      sv.onclick = function () {
        sh.tableOpts = { breakBy: bSel.value, subtotals: sCb.checked, grandTotal: gCb.checked };
        A.st.viz = 'table';
        if (bSel.value && A.st.enc.x === bSel.value) {
          var nextX = S.fieldsOf(ds).filter(function (f) { return (f.kind === 'label' || f.kind === 'dim' || f.kind === 'level') && f.field !== bSel.value; })[0];
          if (nextX) A.st.enc.x = nextX.field;
        }
        A.paint('Table breaks & subtotals applied'); close();
      };
    });
  }

  /* ---- VW13: Workbook Save / Reopen / Share ---- */
  function serializeWorkbook() {
    syncActiveSheetFromApp();
    return {
      version: 1, savedAt: new Date().toISOString(),
      activeSheetId: W.activeSheetId,
      sheets: W.sheets,
      sem: SEM.exportState(),
      custom: window.SUITE_FIELDS ? SUITE_FIELDS.custom() : {}
    };
  }
  function saveWorkbook(silent) {
    var wb = serializeWorkbook();
    try { localStorage.setItem(WB_KEY, JSON.stringify(wb)); } catch (e) {}
    if (!silent) curApp().toast('Workbook saved (' + W.sheets.length + ' tab(s))');
    return wb;
  }
  function loadWorkbook(wbObj) {
    var wb = wbObj;
    if (!wb) {
      try { wb = JSON.parse(localStorage.getItem(WB_KEY) || 'null'); } catch (e) { wb = null; }
    }
    if (!wb || !wb.sheets || !wb.sheets.length) return false;
    if (wb.sem) SEM.importState(wb.sem);
    W.sheets = wb.sheets;
    W.activeSheetId = wb.activeSheetId || wb.sheets[0].id;
    loadSheetIntoApp(W.activeSheetId);
    return true;
  }
  function openSaveModal() {
    var A = curApp();
    openModal('savewb', 'Save, Reopen & Share Workbook (VW13)', 'Persists all sheets, dashboards, calculated fields, formats, aliases, groups, sets, and filters.', function (body, close) {
      var wb = saveWorkbook(true);
      var shareUrl = location.origin + location.pathname + '?ds=' + encodeURIComponent(A.st.ds) + '&viz=' + encodeURIComponent(A.st.viz) + '#wb=' + encodeURIComponent(btoa(unescape(encodeURIComponent(JSON.stringify(wb)))));
      var r = h('div', 'wrow', null, body);
      var svBtn = h('button', 'dchip primary', '💾 Save to Browser (Ctrl+S)', r); svBtn.id = 'wb-save';
      svBtn.onclick = function () { saveWorkbook(); };
      var dlBtn = h('button', 'dchip', '⬇ Download .json', r); dlBtn.id = 'wb-download';
      dlBtn.onclick = function () {
        var bl = new Blob([JSON.stringify(wb, null, 2)], { type: 'application/json' });
        triggerDownload(bl, 'derpy-suite-workbook.json');
        A.toast('Workbook JSON downloaded');
      };
      var cpBtn = h('button', 'dchip', '🔗 Copy Share Link', r); cpBtn.id = 'wb-share';
      cpBtn.onclick = function () {
        try { navigator.clipboard.writeText(shareUrl); } catch (e) {}
        A.toast('Share link ready (' + shareUrl.length + ' chars)');
      };
      h('p', 'hint', 'Share URL (paste to reopen exact workbook):', body);
      var ta = h('textarea', 'dnote', shareUrl, body); ta.id = 'wb-url'; ta.rows = 3;
      h('p', 'hint', 'Or paste workbook JSON to reopen:', body);
      var impTa = h('textarea', 'dnote', '', body); impTa.id = 'wb-import-json'; impTa.rows = 3;
      var impBtn = h('button', 'dchip', '📂 Reopen from JSON', body); impBtn.id = 'wb-import';
      impBtn.onclick = function () {
        try { var parsed = JSON.parse(impTa.value); if (loadWorkbook(parsed)) { A.toast('Workbook reopened'); close(); } }
        catch (e) { A.toast('Invalid JSON: ' + e.message); }
      };
    });
  }

  /* ---- VW14: Full Exporter (CSV, SVG, PNG, PDF, PowerPoint PPTX) — pure JS zero external deps ---- */
  function triggerDownload(blob, filename) {
    window.__suiteLastExport = { filename: filename, size: blob.size, type: blob.type, blob: blob };
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename;
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  }
  function svgToCanvas(svgEl, W_, H_) {
    return new Promise(function (resolve, reject) {
      var clone = svgEl.cloneNode(true);
      clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      clone.setAttribute('width', W_); clone.setAttribute('height', H_);
      var bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      bg.setAttribute('width', '100%'); bg.setAttribute('height', '100%'); bg.setAttribute('fill', '#ffffff');
      clone.insertBefore(bg, clone.firstChild);
      var xml = new XMLSerializer().serializeToString(clone);
      var img = new Image();
      img.onload = function () {
        var cv = document.createElement('canvas'); cv.width = W_; cv.height = H_;
        var g = cv.getContext('2d'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, W_, H_);
        g.drawImage(img, 0, 0, W_, H_);
        resolve(cv);
      };
      img.onerror = function () {
        var cv = document.createElement('canvas'); cv.width = W_; cv.height = H_;
        var g = cv.getContext('2d'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, W_, H_);
        g.fillStyle = '#1f1f2e'; g.font = 'bold 28px sans-serif'; g.fillText($('#ttl').textContent || 'DERPYBase Studio', 40, 60);
        resolve(cv);
      };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
    });
  }
  function canvasToBytes(cv, mime, q) {
    return new Promise(function (res) { cv.toBlob(function (b) { b.arrayBuffer().then(function (ab) { res({ blob: b, bytes: new Uint8Array(ab) }); }); }, mime, q); });
  }
  var CRC_TAB = (function () { var t = new Uint32Array(256); for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b) { var c = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) c = CRC_TAB[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function storedZip(files) {
    var enc = new TextEncoder(), parts = [], cen = [], off = 0;
    files.forEach(function (f) {
      var nm = enc.encode(f.name), d = typeof f.data === 'string' ? enc.encode(f.data) : f.data, crc = crc32(d);
      var h_ = new DataView(new ArrayBuffer(30)); [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [14, crc, 4], [18, d.length, 4], [22, d.length, 4], [26, nm.length, 2]].forEach(function (x) { x[2] === 4 ? h_.setUint32(x[0], x[1], true) : h_.setUint16(x[0], x[1], true); });
      var c_ = new DataView(new ArrayBuffer(46)); [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [16, crc, 4], [20, d.length, 4], [24, d.length, 4], [28, nm.length, 2], [42, off, 4]].forEach(function (x) { x[2] === 4 ? c_.setUint32(x[0], x[1], true) : c_.setUint16(x[0], x[1], true); });
      parts.push(new Uint8Array(h_.buffer), nm, d); cen.push(new Uint8Array(c_.buffer), nm); off += 30 + nm.length + d.length;
    });
    var cs = cen.reduce(function (a, b) { return a + b.length; }, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, cs, true); e.setUint32(16, off, true);
    return new Blob(parts.concat(cen, [new Uint8Array(e.buffer)]), { type: 'application/zip' });
  }
  function buildPdfBlob(jpgBytes, w, h_, title) {
    var enc = new TextEncoder(), parts = [], offs = [], len = 0;
    var put = function (x) { var b = typeof x === 'string' ? enc.encode(x) : x; parts.push(b); len += b.length; };
    var obj = function (n, fn) { offs[n] = len; put(n + ' 0 obj\n'); fn(); put('\nendobj\n'); };
    put('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
    obj(1, function () { put('<< /Type /Catalog /Pages 2 0 R >>'); });
    obj(2, function () { put('<< /Type /Pages /Kids [4 0 R] /Count 1 >>'); });
    obj(3, function () { put('<< /Title (' + String(title).replace(/[()\\]/g, '') + ') /Producer (DERPYBase Studio Suite) >>'); });
    var cs = 'q 960 0 0 540 0 0 cm /Im0 Do Q';
    obj(4, function () { put('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 960 540] /Resources << /XObject << /Im0 6 0 R >> >> /Contents 5 0 R >>'); });
    obj(5, function () { put('<< /Length ' + cs.length + ' >>\nstream\n' + cs + '\nendstream'); });
    obj(6, function () { put('<< /Type /XObject /Subtype /Image /Width ' + w + ' /Height ' + h_ + ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' + jpgBytes.length + ' >>\nstream\n'); put(jpgBytes); put('\nendstream'); });
    var xref = len;
    put('xref\n0 7\n0000000000 65535 f \n' + [1, 2, 3, 4, 5, 6].map(function (i) { return String(offs[i]).padStart(10, '0') + ' 00000 n \n'; }).join(''));
    put('trailer\n<< /Size 7 /Root 1 0 R /Info 3 0 R >>\nstartxref\n' + xref + '\n%%EOF\n');
    return new Blob(parts, { type: 'application/pdf' });
  }
  function buildPptxBlob(pngBytes, title) {
    var H = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
    var NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"';
    var escX = function (s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
    var files = [
      { name: '[Content_Types].xml', data: H + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/></Types>' },
      { name: '_rels/.rels', data: H + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>' },
      { name: 'ppt/presentation.xml', data: H + '<p:presentation ' + NS + '><p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>' },
      { name: 'ppt/_rels/presentation.xml.rels', data: H + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/></Relationships>' },
      { name: 'ppt/slides/slide1.xml', data: H + '<p:sld ' + NS + '><p:cSld><p:spTree>' + GRP + '<p:pic><p:nvPicPr><p:cNvPr id="2" name="' + escX(title) + '"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="457200" y="457200"/><a:ext cx="11277600" cy="5943600"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic></p:spTree></p:cSld></p:sld>' },
      { name: 'ppt/slides/_rels/slide1.xml.rels', data: H + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/></Relationships>' },
      { name: 'ppt/media/image1.png', data: pngBytes }
    ];
    return new Blob([storedZip(files)], { type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation' });
  }
  async function runExport(kind) {
    var A = curApp(), sv = $('#view'), title = $('#ttl').textContent || 'DERPYBase Studio';
    if (kind === 'csv') {
      var rows = (A.last() && A.last().rows) || S.D[A.st.ds], cols = Object.keys(rows[0] || {});
      var csv = [cols.join(',')].concat(rows.map(function (r) { return cols.map(function (c) { var v = String(r[c]); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(','); })).join('\n');
      triggerDownload(new Blob([csv], { type: 'text/csv' }), A.st.ds + '-' + A.st.viz + '.csv');
      A.toast('Exported CSV (' + rows.length + ' rows)'); return window.__suiteLastExport;
    }
    if (kind === 'svg') {
      var sc = sv.cloneNode(true); sc.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      triggerDownload(new Blob([new XMLSerializer().serializeToString(sc)], { type: 'image/svg+xml' }), A.st.ds + '-' + A.st.viz + '.svg');
      A.toast('Exported SVG'); return window.__suiteLastExport;
    }
    var cv = await svgToCanvas(sv, 1280, 720);
    if (kind === 'png') {
      var rPng = await canvasToBytes(cv, 'image/png');
      triggerDownload(rPng.blob, A.st.ds + '-' + A.st.viz + '.png');
      A.toast('Exported PNG (' + rPng.bytes.length + ' bytes)'); return window.__suiteLastExport;
    }
    if (kind === 'pdf') {
      var rJpg = await canvasToBytes(cv, 'image/jpeg', 0.9);
      var pdfBlob = buildPdfBlob(rJpg.bytes, 1280, 720, title);
      triggerDownload(pdfBlob, A.st.ds + '-' + A.st.viz + '.pdf');
      A.toast('Exported PDF (' + pdfBlob.size + ' bytes)'); return window.__suiteLastExport;
    }
    if (kind === 'pptx') {
      var rP = await canvasToBytes(cv, 'image/png');
      var pp = buildPptxBlob(rP.bytes, title);
      triggerDownload(pp, A.st.ds + '-' + A.st.viz + '.pptx');
      A.toast('Exported PowerPoint Slides (.pptx, ' + pp.size + ' bytes)'); return window.__suiteLastExport;
    }
  }
  function openExportModal() {
    openModal('export', 'Export View & Data (VW14)', 'Download data (CSV), vector image (SVG), raster image (PNG), PDF report, or PowerPoint slides (.pptx).', function (body, close) {
      var row = h('div', 'wrow', null, body);
      [['csv', 'CSV Data'], ['svg', 'SVG Vector'], ['png', 'PNG Image'], ['pdf', 'PDF Report'], ['pptx', 'PowerPoint (.pptx)']].forEach(function (x) {
        var b = h('button', 'dchip primary', x[1], row); b.dataset.exp = x[0];
        b.onclick = function () { runExport(x[0]).then(function () { close(); }); };
      });
    });
  }

  /* ---- Stage Controls Bar: Quick Filters (VW02) + Parameter Controls (SL15) + Drill Breadcrumbs (VW10) + Selection Tools (OS03) ---- */
  function toggleQuickFilter(fieldName) {
    var A = curApp(), ds = A.st.ds;
    SEM.st().quickFilters[ds] = SEM.st().quickFilters[ds] || [];
    var arr = SEM.st().quickFilters[ds];
    if (!arr.some(function (x) { return x.field === fieldName; })) {
      var f = S.fieldOf(ds, fieldName);
      arr.push({ field: fieldName, mode: f && f.kind === 'measure' ? 'range' : 'multi' });
      SEM.save();
    }
    A.paint('Quick filter control added for ' + fieldName);
  }

  function renderStageControls() {
    var A = curApp(), ds = A.st.ds, bar = $('#controls'); if (!bar) return;
    bar.innerHTML = '';
    var hasAny = false;

    // 1. Active RLS badge (SL18)
    var rls = SEM.activeRLS();
    if (rls && rls.id !== 'all') {
      hasAny = true;
      var rb = h('button', 'ctrl-pill rls-pill', '🔒 RLS: ' + rls.label, bar);
      rb.onclick = openRLSModal;
    }

    // 2. Drill breadcrumbs (VW10)
    var dr = A.st.filters.filter(function (f) { return Array.isArray(f) && f.length === 2; });
    if (dr.length) {
      hasAny = true;
      var bc = h('div', 'drill-crumbs', null, bar); bc.id = 'drillbar';
      var rootB = h('button', 'crumb-b', 'All', bc); rootB.onclick = function () { A.push(); A.st.filters = []; A.paint('Back to top level'); };
      dr.forEach(function (f, idx) {
        h('span', null, ' › ', bc);
        var cb = h('button', 'crumb-b', S.disp(ds, f[0], f[1]), bc);
        cb.onclick = function () { A.push(); A.st.filters = A.st.filters.slice(0, idx + 1); A.paint('Drilled to ' + f[1]); };
      });
    }

    // 3. Parameter Controls (SL15)
    SEM.st().params.filter(function (p) { return p.shown !== false; }).forEach(function (p) {
      hasAny = true;
      var wrap = h('div', 'ctrl-box param-ctrl', null, bar); wrap.dataset.paramCtrl = p.id;
      h('label', null, '⚙ ' + p.name + ': ', wrap);
      if (p.type === 'number') {
        var rng = h('input', null, null, wrap); rng.type = 'range'; rng.min = p.min; rng.max = p.max; rng.step = p.step || 1; rng.value = p.value;
        var valB = h('b', null, String(p.value), wrap);
        rng.oninput = function () { valB.textContent = rng.value; SEM.setParamValue(p.id, +rng.value); A.paint(); };
      } else if (p.type === 'list' && p.choices.length) {
        var sel = h('select', 'wselect-sm', null, wrap);
        p.choices.forEach(function (c) { var o = h('option', null, c.trim(), sel); o.value = c.trim(); if (c.trim() === String(p.value)) o.selected = true; });
        sel.onchange = function () { SEM.setParamValue(p.id, sel.value); A.paint(); };
      } else {
        var inp = h('input', 'dinput xs', null, wrap); inp.value = p.value;
        inp.onchange = function () { SEM.setParamValue(p.id, inp.value); A.paint(); };
      }
    });

    // 4. Quick Filter Controls on the view (VW02)
    (SEM.st().quickFilters[ds] || []).forEach(function (qf, qi) {
      var f = S.fieldOf(ds, qf.field); if (!f) return;
      hasAny = true;
      var wrap = h('div', 'ctrl-box qf-ctrl', null, bar); wrap.dataset.qf = qf.field;
      h('span', 'qf-lbl', 'Filter · ' + f.label + ':', wrap);
      if (f.kind === 'measure') {
        var nums = S.D[ds].map(function (r) { return r[f.field]; }).filter(function (v) { return typeof v === 'number'; });
        var mn = Math.floor(Math.min.apply(null, nums)), mx = Math.ceil(Math.max.apply(null, nums));
        var curF = A.st.filters.filter(function (x) { return x && x.type === 'range' && x.field === f.field; })[0];
        var rng = h('input', null, null, wrap); rng.type = 'range'; rng.min = mn; rng.max = mx; rng.value = curF && curF.min !== '' ? curF.min : mn;
        var vb = h('b', null, '≥ ' + rng.value, wrap);
        rng.oninput = function () {
          vb.textContent = '≥ ' + rng.value;
          A.st.filters = A.st.filters.filter(function (x) { return !(x && x.type === 'range' && x.field === f.field); });
          A.st.filters.push({ type: 'range', field: f.field, min: +rng.value, max: '' });
          A.paint();
        };
      } else {
        var vals = []; var seen = {};
        S.D[ds].forEach(function (r) { var k = String(r[f.field]); if (!seen[k]) { seen[k] = 1; vals.push(k); } });
        vals.sort();
        var sel = h('select', 'wselect-sm', null, wrap);
        h('option', null, '(All ' + vals.length + ')', sel).value = '__ALL__';
        var curIn = A.st.filters.filter(function (x) { return x && ((x.type === 'in' && x.field === f.field) || (Array.isArray(x) && x[0] === f.field)); })[0];
        var curV = curIn ? (Array.isArray(curIn) ? curIn[1] : (curIn.values && curIn.values.length === 1 ? curIn.values[0] : '__ALL__')) : '__ALL__';
        vals.slice(0, 60).forEach(function (v) { var o = h('option', null, S.disp(ds, f.field, v), sel); o.value = v; if (String(curV) === v) o.selected = true; });
        sel.onchange = function () {
          A.push();
          A.st.filters = A.st.filters.filter(function (x) { return !(x && ((x.type === 'in' && x.field === f.field) || (Array.isArray(x) && x[0] === f.field))); });
          if (sel.value !== '__ALL__') A.st.filters.push({ type: 'in', field: f.field, values: [sel.value], exclude: false });
          A.paint();
        };
      }
      var rm = h('button', 'qf-x', '✕', wrap); rm.title = 'Remove quick filter control';
      rm.onclick = function () { SEM.st().quickFilters[ds].splice(qi, 1); SEM.save(); renderStageControls(); };
    });

    // 5. Canvas Selection Tool Toggle (OS03: Pointer / Marquee / Lasso) + Multi-Mark Action Pill
    var tools = h('div', 'sel-tools', null, bar);
    [['pointer', '↖ Point'], ['marquee', '▭ Box'], ['lasso', 'Lasso']].forEach(function (x) {
      var tb = h('button', 'stool' + (W.selectTool === x[0] ? ' on' : ''), x[1], tools); tb.dataset.stool = x[0];
      tb.onclick = function () { W.selectTool = x[0]; renderStageControls(); curApp().toast('Selection tool: ' + x[1]); };
    });
    if (W.selMarks.length >= 2) {
      hasAny = true;
      var mp = h('div', 'msel-pill', null, bar); mp.id = 'mark-sel-bar';
      h('b', null, W.selMarks.length + ' marks selected', mp);
      var mkKeep = h('button', 'dchip', 'Keep Only', mp);
      mkKeep.onclick = function () { actOnSelectedMarks('keep'); };
      var mkExc = h('button', 'dchip', 'Exclude', mp);
      mkExc.onclick = function () { actOnSelectedMarks('exclude'); };
      var mkGrp = h('button', 'dchip', 'Group', mp);
      mkGrp.onclick = function () { actOnSelectedMarks('group'); };
      var mkSet = h('button', 'dchip', 'Set', mp);
      mkSet.onclick = function () { actOnSelectedMarks('set'); };
      var mkClr = h('button', 'dchip', '✕', mp);
      mkClr.onclick = function () { clearMarkSelection(); };
    }
    bar.hidden = false;
  }

  /* ---- OS03: Multi-Mark Selection (Ctrl+Click, Marquee Rectangle, Lasso Polygon) ---- */
  function clearMarkSelection() {
    W.selMarks = [];
    document.querySelectorAll('#view .mk.msel').forEach(function (n) { n.classList.remove('msel'); });
    renderStageControls();
  }
  function toggleMarkSelection(node) {
    var idx = W.selMarks.indexOf(node);
    if (idx >= 0) { W.selMarks.splice(idx, 1); node.classList.remove('msel'); }
    else { W.selMarks.push(node); node.classList.add('msel'); }
    renderStageControls();
  }
  function pointInPoly(pt, poly) {
    var inside = false;
    for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      var xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
      if (((yi > pt[1]) !== (yj > pt[1])) && (pt[0] < (xj - xi) * (pt[1] - yi) / ((yj - yi) || 1e-9) + xi)) inside = !inside;
    }
    return inside;
  }
  function actOnSelectedMarks(action) {
    var A = curApp(), infos = W.selMarks.map(function (n) { return n.__info; }).filter(function (i) { return i && i.filt; });
    if (!infos.length) return;
    var fName = infos[0].filt[0], vals = [];
    infos.forEach(function (i) { if (vals.indexOf(i.filt[1]) < 0) vals.push(i.filt[1]); });
    if (action === 'keep') { A.push(); A.st.filters.push({ type: 'in', field: fName, values: vals, exclude: false }); clearMarkSelection(); A.paint('Kept ' + vals.length + ' selected marks'); }
    else if (action === 'exclude') { A.push(); A.st.filters.push({ type: 'in', field: fName, values: vals, exclude: true }); clearMarkSelection(); A.paint('Excluded ' + vals.length + ' selected marks'); }
    else if (action === 'group') { openGroupModal(fName, vals); clearMarkSelection(); }
    else if (action === 'set') { openSetModal(fName, vals); clearMarkSelection(); }
  }
  function wireCanvasBrush() {
    var svg = $('#view'); if (!svg || svg.dataset.brushWired) return;
    svg.dataset.brushWired = '1';
    svg.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      if (e.target.closest && e.target.closest('.mk')) return;
      var rect = svg.getBoundingClientRect();
      var sx = e.clientX, sy = e.clientY, pts = [[sx, sy]];
      var box = null, polySvg = null;
      function move(ev) {
        if (Math.hypot(ev.clientX - sx, ev.clientY - sy) < 6) return;
        if (W.selectTool === 'lasso') {
          pts.push([ev.clientX, ev.clientY]);
          if (!polySvg) {
            polySvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            polySvg.setAttribute('class', 'lasso-ov'); document.body.appendChild(polySvg);
            var pl = document.createElementNS('http://www.w3.org/2000/svg', 'polygon'); polySvg.appendChild(pl);
          }
          polySvg.firstChild.setAttribute('points', pts.map(function (p) { return p[0] + ',' + p[1]; }).join(' '));
        } else {
          if (!box) { box = h('div', 'marquee-box', null, document.body); }
          var x0 = Math.min(sx, ev.clientX), y0 = Math.min(sy, ev.clientY), w_ = Math.abs(ev.clientX - sx), h_ = Math.abs(ev.clientY - sy);
          box.style.left = x0 + 'px'; box.style.top = y0 + 'px'; box.style.width = w_ + 'px'; box.style.height = h_ + 'px';
        }
      }
      function up(ev) {
        document.removeEventListener('pointermove', move); document.removeEventListener('pointerup', up);
        if (!box && !polySvg) return;
        var hits = [];
        var x0 = Math.min(sx, ev.clientX), y0 = Math.min(sy, ev.clientY), x1 = Math.max(sx, ev.clientX), y1 = Math.max(sy, ev.clientY);
        document.querySelectorAll('#view .mk').forEach(function (n) {
          var r = n.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
          var hit = polySvg ? pointInPoly([cx, cy], pts) : (r.right >= x0 && r.left <= x1 && r.bottom >= y0 && r.top <= y1);
          if (hit) hits.push(n);
        });
        if (box) box.remove(); if (polySvg) polySvg.remove();
        clearMarkSelection();
        hits.forEach(function (n) { W.selMarks.push(n); n.classList.add('msel'); });
        renderStageControls();
        if (hits.length) curApp().toast('Selected ' + hits.length + ' marks');
      }
      document.addEventListener('pointermove', move); document.addEventListener('pointerup', up);
    });
  }

  /* ---- OS01 + OS02 + OS05 + OS06: Fields Pane Toolbar, Multi-Select, Hierarchies, Predefined Filters & Show Me ---- */
  function augmentFieldsPane(fl) {
    var A = curApp(), ds = A.st.ds;
    // Multi-source switcher pills if > 1 source in workspace (SL20)
    SEM.ensureWorkspaceSource(ds);
    if (SEM.st().workspaceSources.length > 1) {
      var sw = h('div', 'src-switch', null, null);
      SEM.st().workspaceSources.forEach(function (sid) {
        var b = h('button', 'dchip' + (sid === ds ? ' on' : ''), sid, sw);
        b.onclick = function () { A.pickDataset(sid); };
      });
      fl.insertBefore(sw, fl.firstChild);
    }

    // Toolbar: Search (OS01), Group by Folder/Kind (SL03), ƒ+ Calc (SL06), Param+ (SL15), Model (SL01), Query (OS04)
    var tb = h('div', 'ftoolbar', null, null);
    var sWrap = h('div', 'fsearch-wrap', null, tb);
    var sIn = h('input', 'fsearch', null, sWrap); sIn.id = 'field-search'; sIn.type = 'search'; sIn.placeholder = 'Search objects…'; sIn.value = W.search;
    sIn.oninput = function () { W.search = sIn.value; A.buildPanel(); var el = $('#field-search'); if (el) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); } };
    var actRow = h('div', 'ftool-btns', null, tb);
    var gb = h('button', 'fbtn' + (SEM.st().groupBy === 'folder' ? ' on' : ''), SEM.st().groupBy === 'folder' ? '📁 Folders' : '▦ Kind', actRow); gb.id = 'btn-groupby'; gb.title = 'Toggle Group by Folder vs Kind (SL03)';
    gb.onclick = function () { SEM.st().groupBy = SEM.st().groupBy === 'folder' ? 'kind' : 'folder'; SEM.save(); A.buildPanel(); };
    var cf = h('button', 'fbtn', 'ƒ+ Calc', actRow); cf.id = 'btn-new-calc'; cf.title = 'New Calculated Field / LOD (SL06/SL07)'; cf.onclick = function () { openCalcModal(); };
    var qp = h('button', 'fbtn', 'Query', actRow); qp.id = 'btn-query-panel'; qp.title = 'Open Query Panel (OS04)'; qp.onclick = openQueryPanel;
    var md = h('button', 'fbtn', 'Model', actRow); md.id = 'btn-model'; md.title = 'Universes, Joins, Contexts & Blending (SL01/SL02/SL08/SL20)'; md.onclick = openModelModal;
    var dshead = fl.querySelector('.dshead');
    if (dshead) fl.insertBefore(tb, dshead.nextSibling); else fl.insertBefore(tb, fl.firstChild);

    // Multi-select action bar (OS02)
    if (W.selFields.length > 0) {
      var sb = h('div', 'fselbar', null, null); sb.id = 'field-sel-bar';
      h('span', null, W.selFields.length + ' selected', sb);
      var bPut = h('button', 'dchip', 'Add to View', sb); bPut.onclick = function () { putMultiFields(W.selFields); };
      var bFold = h('button', 'dchip', 'Folder', sb); bFold.onclick = function () {
        var nm = prompt('Folder name for ' + W.selFields.length + ' fields:', 'My Folder');
        if (!nm) return;
        W.selFields.forEach(function (fn) { SEM.setFolder(ds, fn, nm.trim()); var C = SUITE_FIELDS.custom(); C.folders[fn] = nm.trim(); SUITE_FIELDS.save(C); });
        W.selFields = []; A.paint('Moved fields to ' + nm);
      };
      var bHier = h('button', 'dchip', 'Hierarchy', sb); bHier.onclick = function () { openHierarchyModal(W.selFields.slice()); };
      var bShow = h('button', 'dchip', 'Show Me', sb); bShow.onclick = function () { A.setTab('views'); };
      var bClr = h('button', 'dchip', '✕', sb); bClr.onclick = function () { W.selFields = []; A.buildPanel(); };
      fl.insertBefore(sb, tb.nextSibling);
    }

    // Collapsible folder headers + drop-onto-folder support (SL03)
    fl.querySelectorAll('.fgroup').forEach(function (gh) {
      var name = gh.textContent;
      gh.classList.add('collapsible');
      gh.onclick = function () { W.collapsedFolders[name] = !W.collapsedFolders[name]; A.buildPanel(); };
      if (W.collapsedFolders[name]) {
        gh.classList.add('closed');
        var nx = gh.nextElementSibling;
        while (nx && nx.classList.contains('chip')) { nx.hidden = true; nx = nx.nextElementSibling; }
      }
    });

    // Hierarchies section (SL05)
    var hiers = SEM.hierarchiesOf(ds);
    if (hiers.length && !W.search) {
      h('div', 'fgroup', 'Hierarchies', fl);
      hiers.forEach(function (hr) {
        var box = h('div', 'hier-item', null, fl); box.dataset.hier = hr.id;
        h('b', null, '⋔ ' + hr.name, box);
        h('small', null, hr.levels.join(' › '), box);
        box.onclick = function () {
          var m = (S.fieldsOf(ds).filter(function (f) { return f.kind === 'measure'; })[0] || {}).field;
          if (hr.levels.length >= 2 && m) { A.setViz('bar', { x: hr.levels[0], y: m }, true); A.toast('Loaded hierarchy ' + hr.name + ': click + on shelf to drill'); }
        };
      });
    }

    // Predefined Filters section (SL16)
    var pfs = SEM.predefinedFor(ds), activePfs = SEM.st().predefActive[ds] || [];
    if (pfs.length) {
      h('div', 'fgroup', 'Predefined Filters', fl);
      pfs.forEach(function (pf) {
        if (W.search && (pf.label + ' ' + pf.about).toLowerCase().indexOf(W.search.toLowerCase()) < 0) return;
        var on = activePfs.indexOf(pf.id) >= 0;
        var b = h('button', 'pf-chip' + (on ? ' on' : ''), (on ? '✓ ' : '⧩ ') + pf.label, fl); b.dataset.pf = pf.id; b.title = pf.about + ' (' + pf.expr + ')';
        b.onclick = function () { var now = SEM.togglePredefined(ds, pf.id); A.paint((now ? 'Applied: ' : 'Removed: ') + pf.label); };
      });
    }

    // Parameters section (SL15)
    if (SEM.st().params.length) {
      h('div', 'fgroup', 'Parameters', fl);
      SEM.st().params.forEach(function (p) {
        var b = h('button', 'pf-chip param', '⚙ ' + p.name + ' = ' + p.value, fl); b.dataset.param = p.id;
        b.onclick = openParamModal;
      });
    }
  }

  function handleFieldClick(e, fieldName, allVisibleFields) {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault(); e.stopPropagation();
      var idx = W.selFields.indexOf(fieldName);
      if (idx >= 0) W.selFields.splice(idx, 1); else W.selFields.push(fieldName);
      W.lastFieldIdx = allVisibleFields.indexOf(fieldName);
      curApp().buildPanel();
      return true;
    }
    if (e.shiftKey && W.lastFieldIdx >= 0) {
      e.preventDefault(); e.stopPropagation();
      var cur = allVisibleFields.indexOf(fieldName);
      var lo = Math.min(W.lastFieldIdx, cur), hi = Math.max(W.lastFieldIdx, cur);
      W.selFields = allVisibleFields.slice(lo, hi + 1);
      curApp().buildPanel();
      return true;
    }
    return false;
  }

  function putMultiFields(fieldNames) {
    var A = curApp(), ds = A.st.ds, fs = fieldNames.map(function (n) { return S.fieldOf(ds, n); }).filter(Boolean);
    if (!fs.length) return;
    var bestViz = bestVizForSelection(ds, fs);
    var enc = {};
    var vObj = S.byId('viz', bestViz);
    if (vObj) {
      var remaining = fs.slice();
      S.slotsOf(vObj).forEach(function (s) {
        if (s.many) {
          var matches = remaining.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0; });
          if (matches.length) { enc[s.slot] = matches.map(function (m) { return m.field; }).join(','); remaining = remaining.filter(function (f) { return matches.indexOf(f) < 0; }); }
          return;
        }
        var hit = remaining.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0; })[0];
        if (hit) { enc[s.slot] = hit.field; remaining.splice(remaining.indexOf(hit), 1); }
      });
    }
    A.push(); A.st.viz = bestViz; A.st.enc = enc;
    A.paint('Placed ' + fs.length + ' fields onto ' + (vObj ? vObj.title : bestViz));
  }

  function bestVizForSelection(ds, fs) {
    var kinds = fs.map(function (f) { return f.kind; });
    var nMeas = kinds.filter(function (k) { return k === 'measure'; }).length;
    var nTime = kinds.filter(function (k) { return k === 'time'; }).length;
    var nDim = kinds.filter(function (k) { return k === 'dim' || k === 'label'; }).length;
    var nLvl = kinds.filter(function (k) { return k === 'level'; }).length;
    var nGeo = kinds.filter(function (k) { return k === 'geo'; }).length;
    var fits = S.fits(ds).map(function (v) { return v.id; });
    var pick = function (id) { return fits.indexOf(id) >= 0 ? id : null; };
    if (nGeo >= 2 && pick('dotmap')) return 'dotmap';
    if (nLvl >= 2 && pick('treemap')) return 'treemap';
    if (nMeas >= 3 && pick('bubble')) return 'bubble';
    if (nMeas >= 2 && pick('scatter')) return 'scatter';
    if (nTime >= 1 && nMeas >= 1 && pick('line')) return 'line';
    if (nDim >= 2 && nMeas >= 1 && pick('heat')) return 'heat';
    if (nDim >= 1 && nMeas >= 1 && pick('bar')) return 'bar';
    return fits[0] || 'table';
  }

  /* ---- OS05: Show Me recommender in the Views tab ---- */
  function augmentViewsPane(vw) {
    var A = curApp(), ds = A.st.ds;
    var sel = W.selFields.map(function (n) { return S.fieldOf(ds, n); }).filter(Boolean);
    if (!sel.length) return;
    var banner = h('div', 'showme-bar', null, null); banner.id = 'showme-banner';
    h('b', null, 'Show Me for: ' + sel.map(function (f) { return f.label; }).join(', '), banner);
    var recId = bestVizForSelection(ds, sel);
    vw.insertBefore(banner, vw.firstChild);
    vw.querySelectorAll('.vcard').forEach(function (card) {
      var vid = card.dataset.viz, vObj = S.byId('viz', vid); if (!vObj) return;
      // Check if every selected field fits at least one slot
      var usedSlots = {}, fitsAll = sel.every(function (f) {
        return S.slotsOf(vObj).some(function (s) {
          if (s.kinds.indexOf(f.kind) >= 0 && (s.many || !usedSlots[s.slot])) { usedSlots[s.slot] = 1; return true; }
          return false;
        });
      });
      if (fitsAll) {
        card.classList.add('sm-fit');
        if (vid === recId) card.classList.add('sm-rec');
        var oldClick = card.onclick;
        card.onclick = function () {
          var enc = {}, rem = sel.slice();
          S.slotsOf(vObj).forEach(function (s) {
            if (s.many) { var ms = rem.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0; }); if (ms.length) { enc[s.slot] = ms.map(function (x) { return x.field; }).join(','); rem = rem.filter(function (x) { return ms.indexOf(x) < 0; }); } return; }
            var hit = rem.filter(function (f) { return s.kinds.indexOf(f.kind) >= 0; })[0];
            if (hit) { enc[s.slot] = hit.field; rem.splice(rem.indexOf(hit), 1); }
          });
          A.setViz(vid, enc, true);
        };
      } else {
        card.classList.add('sm-dim');
      }
    });
  }

  /* ---- VW01 + VW03 + SL05: Filters Shelf, Pages Shelf, and Hierarchy +/- Drill Buttons on Shelves ---- */
  function augmentShelves(shEl) {
    var A = curApp(), ds = A.st.ds, cur = curSheet();
    // Add +/- drill buttons on pills that belong to a hierarchy (SL05, VW10)
    var hiers = SEM.hierarchiesOf(ds);
    shEl.querySelectorAll('.shelf .pill').forEach(function (pill) {
      var fname = pill.dataset.field; if (!fname) return;
      // Table Calc badge if measure on Rows (VW04)
      if (pill.closest('.shelf[data-slot="y"]') && cur && cur.tableCalc && cur.tableCalc !== 'none') {
        var tb = h('span', 'tc-badge', 'Δ ' + cur.tableCalc, pill);
        tb.title = 'Quick Table Calculation active (click to change)';
        tb.onclick = function (e) { e.stopPropagation(); openTableCalcModal(); };
      }
      // Hierarchy +/- buttons (SL05)
      var hMatch = hiers.filter(function (hr) { return hr.levels.indexOf(fname) >= 0; })[0];
      if (hMatch) {
        var idx = hMatch.levels.indexOf(fname);
        if (idx < hMatch.levels.length - 1) {
          var plus = h('button', 'hdrill-btn', '+', pill); plus.title = 'Drill down to ' + hMatch.levels[idx + 1];
          plus.onclick = function (e) {
            e.stopPropagation(); A.push();
            var slot = pill.closest('.shelf').dataset.slot;
            A.st.enc[slot] = hMatch.levels[idx + 1];
            A.paint('Drilled to ' + hMatch.levels[idx + 1]);
          };
        }
        if (idx > 0) {
          var minus = h('button', 'hdrill-btn', '−', pill); minus.title = 'Drill up to ' + hMatch.levels[idx - 1];
          minus.onclick = function (e) {
            e.stopPropagation(); A.push();
            var slot = pill.closest('.shelf').dataset.slot;
            A.st.enc[slot] = hMatch.levels[idx - 1];
            A.paint('Drilled up to ' + hMatch.levels[idx - 1]);
          };
        }
      }
    });

    // Dedicated Filters Shelf (VW01)
    var fshelf = h('div', 'shelf opt filters-shelf', null, shEl); fshelf.id = 'filters-shelf'; fshelf.dataset.slot = 'filters'; fshelf.dataset.kinds = 'dim|measure|time|label|level|from|to|geo';
    h('span', 'sname', 'Filters', fshelf);
    var activeCount = (A.st.filters || []).length + (SEM.st().predefActive[ds] || []).length;
    if (!activeCount) h('span', 'empty', 'drop a field', fshelf);
    (A.st.filters || []).forEach(function (f, i) {
      var lbl = Array.isArray(f) ? (f[0] === '!' ? 'not ' + f[2] : f[0] === 'in' ? f[1] + ' (' + f[2].length + ')' : f[0] + '=' + f[1])
        : f.type === 'in' ? (f.field + ': ' + (f.exclude ? 'excl ' : '') + f.values.length)
        : f.type === 'wildcard' ? (f.field + ' ' + f.op + ' "' + f.text + '"')
        : f.type === 'condition' ? (f.field + ' where ' + f.agg + '(' + f.measure + ')' + f.op + f.value)
        : f.type === 'top' ? ((f.dir === 'top' ? 'Top ' : 'Bottom ') + f.n + ' ' + f.field + (f.partitionBy ? ' / ' + f.partitionBy : ''))
        : f.type === 'range' ? (f.field + ' [' + (f.min || '') + '..' + (f.max || '') + ']') : 'Filter';
      var fp = h('button', 'pill kind-filter', lbl + ' ✕', fshelf); fp.title = 'Click to remove filter; right-click for quick filter control';
      fp.onclick = function () { A.push(); A.st.filters.splice(i, 1); A.paint('Filter removed'); };
      fp.addEventListener('contextmenu', function (e) { e.preventDefault(); var fn = Array.isArray(f) ? (f[0] === '!' || f[0] === 'in' ? f[1] : f[0]) : f.field; if (fn) toggleQuickFilter(fn); });
    });

    // Dedicated Pages Shelf (VW03)
    var pshelf = h('div', 'shelf opt pages-shelf', null, shEl); pshelf.id = 'pages-shelf'; pshelf.dataset.slot = 'pages'; pshelf.dataset.kinds = 'time|dim|level';
    h('span', 'sname', 'Pages', pshelf);
    var pf = (cur && cur.pagesField) || (A.last() && A.last().timeField) || '';
    if (pf) {
      var pp = h('button', 'pill kind-time', pf + (cur && cur.pagesField ? ' ✕' : ''), pshelf);
      if (cur && cur.pagesField) pp.onclick = function () { cur.pagesField = ''; A.paint('Pages cleared'); };
    } else h('span', 'empty', 'drop time/dim', pshelf);
  }

  /* ---- URL Hash Workbook Restore on Boot (VW13) ---- */
  function tryRestoreHashOrSaved() {
    if (location.hash && location.hash.indexOf('#wb=') === 0) {
      try {
        var json = decodeURIComponent(escape(atob(decodeURIComponent(location.hash.slice(4)))));
        var wb = JSON.parse(json);
        return loadWorkbook(wb);
      } catch (e) {}
    }
    return false;
  }

  window.SUITE_WORK = {
    W: W, initSheets: initSheets, syncActiveSheetFromApp: syncActiveSheetFromApp, curSheet: curSheet,
    loadSheetIntoApp: loadSheetIntoApp, addSheet: addSheet, addDashboard: addDashboard, renderSheetBar: renderSheetBar,
    rewriteFieldInSheets: rewriteFieldInSheets,
    openModelModal: openModelModal, openCalcModal: openCalcModal, openAliasModal: openAliasModal,
    openGroupModal: openGroupModal, openSetModal: openSetModal, openBinsModal: openBinsModal,
    openParamModal: openParamModal, openDefaultAggModal: openDefaultAggModal, openFieldTypeModal: openFieldTypeModal,
    openHierarchyModal: openHierarchyModal, openReplaceRefModal: openReplaceRefModal, openRLSModal: openRLSModal,
    openFilterDialog: openFilterDialog, openQueryPanel: openQueryPanel, openTableCalcModal: openTableCalcModal,
    openFormatModal: openFormatModal, openTooltipModal: openTooltipModal, openSortFieldModal: openSortFieldModal,
    openTableBreaksModal: openTableBreaksModal, openSaveModal: openSaveModal, openExportModal: openExportModal,
    saveWorkbook: saveWorkbook, loadWorkbook: loadWorkbook, serializeWorkbook: serializeWorkbook,
    runExport: runExport, toggleQuickFilter: toggleQuickFilter, renderStageControls: renderStageControls,
    clearMarkSelection: clearMarkSelection, toggleMarkSelection: toggleMarkSelection, actOnSelectedMarks: actOnSelectedMarks,
    wireCanvasBrush: wireCanvasBrush, augmentFieldsPane: augmentFieldsPane, augmentViewsPane: augmentViewsPane,
    augmentShelves: augmentShelves, handleFieldClick: handleFieldClick, putMultiFields: putMultiFields,
    formatCustomTip: formatCustomTip, tryRestoreHashOrSaved: tryRestoreHashOrSaved
  };
})();
