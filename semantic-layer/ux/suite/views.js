/* Views (VW04, VW07, VW08, VW12, VW13, VW14, OS04) and everything that ties the new files to the shell:
   table calculations that change the view's values, number formats / axis ranges / colour legend / tooltip text (Format
   tab, Edit mode), a Business-Objects-style query panel, view underlying rows, export (CSV, SVG, PNG, PDF via print),
   and saving: the URL carries the state (?s=), the last state is kept in this browser, named views are saved and reopened.
   Every setting is rows (rows/tablecalcs.csv, formats.csv, colorschemes.csv, behaviors.csv); the code only reads them. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN, FL = window.SUITE_FILTERS;
  var $ = function (q, r) { return (r || document).querySelector(q); }, NS = 'http://www.w3.org/2000/svg';
  var X = function () { st.ext = st.ext || {}; return st.ext; };
  var field = function (f) { return S.fieldOf(st.ds, f) || { label: f, kind: '', field: f }; };
  var flabel = function (f) { return F.label(field(f)); };
  var DIMS = ['dim', 'label', 'level', 'from', 'to'];
  var lget = function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }, lset = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } };
  function savedList() { var a = lget('suite.saved'); return Array.isArray(a) ? a.filter(function (x) { return x && typeof x === 'object' && typeof x.name === 'string'; }) : []; }   /* a damaged store keeps what still reads (AG2-05) */
  var row = function (t, id) { return (R[t] || []).filter(function (r) { return r.id === id; })[0]; };

  /* ---- table calculations: real transforms of the view's values (suite.js calls c.calc.run on the aggregated marks) ---- */
  var CALC = {
    pct: function (vs) { var s = vs.reduce(function (a, b) { return a + b; }, 0); return vs.map(function (v) { return s ? 100 * v / s : 0; }); },
    running: function (vs) { var a = 0; return vs.map(function (v) { a += v; return a; }); },
    rank: function (vs) { return vs.map(function (v) { return 1 + vs.filter(function (w) { return w > v; }).length; }); },
    diff: function (vs) { return vs.map(function (v, i) { return i ? v - vs[i - 1] : 0; }); },
    pctdiff: function (vs) { return vs.map(function (v, i) { return i && vs[i - 1] ? 100 * (v - vs[i - 1]) / Math.abs(vs[i - 1]) : 0; }); },
    mavg: function (vs, k) { var hw = (k - 1) / 2; return vs.map(function (v, i) { var w = vs.slice(Math.max(0, Math.ceil(i - hw)), Math.floor(i + hw) + 1); return w.reduce(function (a, b) { return a + b; }, 0) / w.length; }); }
  };
  var curCalc = null, curFmt = null;
  function calcOf() {
    var id = X().calc, r = id && row('tablecalcs', id); if (!r) return null;
    return { id: id, label: r.label, unit: r.unit, kind: r.kind, run: function (list) { var out = CALC[r.kind](list.map(function (x) { return x.v; }), +r.k || 3); list.forEach(function (x, i) { x.v = out[i]; }); } };
  }
  var calcable = function () { return ['bar', 'line', 'small', 'table', 'combo'].indexOf(st.viz) >= 0; };

  /* ---- number formats (rows/formats.csv) ---- */
  function formatWith(r, v) {
    var d = +r.digits, n = r.kind === 'pct' ? v * 100 : v, a = Math.abs(n), s;
    if (r.kind === 'compact') { s = a >= 1e9 ? (n / 1e9).toFixed(d) + 'B' : a >= 1e6 ? (n / 1e6).toFixed(d) + 'M' : a >= 1e3 ? (n / 1e3).toFixed(d) + 'k' : n.toFixed(d); }
    else if (r.kind === 'sci') s = n.toExponential(d);
    else if (r.kind === 'plain') s = n.toFixed(d);
    else s = n.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
    return (r.prefix || '') + s + (r.suffix || '');
  }
  window.SUITE_FMT = function (v, plain) {
    if (!plain && curCalc && curCalc.unit === 'pct') return v.toFixed(1) + '%';
    if (!plain && curCalc && curCalc.unit === 'rank') return '#' + Math.round(v);
    if (curFmt && curFmt.kind !== 'auto') return formatWith(curFmt, v);
    return null;
  };

  /* ---- what render() gets: calc, axis range, colours, crosstab and combined-chart options ---- */
  function opts(sh) {   /* r6: sh is a dashboard sheet drawn as a tile or slide: its crosstab options (totals, sections...) are its own */
    curCalc = calcable() ? calcOf() : null; curFmt = row('formats', X().nf || 'auto');
    var o = { calc: curCalc, axis: (X().axes || {})[st.viz] || null, xt: (sh ? sh.xt : X().xt) || {}, dual: X().dual || {} };
    var sc = X().colors || (X().scheme && row('colorschemes', X().scheme) && row('colorschemes', X().scheme).colors.split('|')); if (sc) o.cat = sc;
    return o;
  }

  /* ---- tooltip text with field inserts (VW08) ---- */
  function fmtRawField(fname, v) {
    var own = S.hooks && S.hooks.fmtOf && fname && S.hooks.fmtOf(st.ds, fname);
    if (own) { var q = window.SUITE_FMT ? window.SUITE_FMT(v, true) : null; return q != null ? q : own(v); }
    return (S.kit && S.kit.fmtPlain ? S.kit.fmtPlain : S.fmt)(v);
  }
  function tipText(info) {
    var t = (X().tip || {})[st.viz]; if (!t) return null;
    var rows = info.rows && info.rows[0], total = AC.marks().reduce(function (a, n) { return a + n.__info.v; }, 0), rank = AC.marks().filter(function (n) { return n.__info.v > info.v; }).length + 1;
    return t.replace(/<([^>]+)>/g, function (m, k) {
      var kk = k.toLowerCase();
      if (kk === 'value') return typeof info.v === 'number' ? (info.uncalced ? fmtRawField(info.m, info.v) : S.fmt(info.v)) : '';
      if (kk === 'name') return String(info.say).split(':')[0];
      if (kk === 'rank') return String(rank);
      if (kk === 'share') return total && info.m && S.additive(st.ds, info.m) ? (100 * info.v / total).toFixed(1) + '%' : '';
      var f = S.fieldsOf(st.ds).filter(function (x) { return F.label(x).toLowerCase() === kk || x.label.toLowerCase() === kk; })[0];
      if (!f) return m;
      if (f.kind === 'measure' && info.rows && info.rows.length) {
        var q = S.kit.agg(info.rows, [], f.field, S.aggOf(st.ds, f.field))[0];
        return q.empty ? '' : fmtRawField(f.field, q.v);   /* R7-01: a measure over the mark's rows, as the view adds it up */
      }
      if (rows && rows[f.field] != null) return typeof rows[f.field] === 'number' ? fmtRawField(f.field, rows[f.field]) : String(rows[f.field]);
      if (info.filt && info.filt[0] === f.field) return String(info.filt[1]);
      if (info.m === f.field && typeof info.v === 'number') return info.uncalced ? fmtRawField(info.m, info.v) : S.fmt(info.v);
      return '';
    });
  }

  /* ---- dialogs ---- */
  function dlg(title, cls) {
    var old = $('#vdlg'); if (old) old.remove();
    var ov = h('div', 'dlg', null, document.body); ov.id = 'vdlg'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', title);
    var box = h('div', 'dbox wide ' + (cls || ''), null, ov), hd = h('div', 'dhd', null, box); h('b', null, title, hd); var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Close');
    var body = h('div', 'dbody', null, box), foot = h('div', 'dfoot', null, box);
    function close() { ov.remove(); } x.onclick = close; ov.addEventListener('pointerdown', function (e) { if (e.target === ov) close(); }); ov.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); close(); } });
    A.blip('open'); return { ov: ov, body: body, foot: foot, close: close };
  }
  function csvOf(rows, cols) { var cell = function (v) { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }; return [cols.join(',')].concat(rows.map(function (r) { return cols.map(function (c) { return cell(r[c]); }).join(','); })).join('\n'); }
  function download(name, blob) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }
  /* view underlying rows: every column, sortable, paged, with the count and a download */
  function rowsDialog(rows, title) {
    var d = dlg(title || 'The rows behind this view'), cols = S.fieldsOf(st.ds).map(function (f) { return f.field; }).filter(function (f) { return rows[0] ? f in rows[0] : true; }), sortc = null, asc = true, page = 0, per = 100;
    var sum = h('p', 'dsub', '', d.body), wrap = h('div', 'dtablewrap tall', null, d.body), tb = h('table', 'dtable', null, wrap);
    function draw() {
      var rs = rows.slice(); if (sortc) rs.sort(function (a, b) { var x = a[sortc], y = b[sortc]; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) * (asc ? 1 : -1); });
      sum.textContent = rows.length.toLocaleString() + ' rows × ' + cols.length + ' columns' + (rows.length > per ? ' · rows ' + (page * per + 1) + ' to ' + Math.min(rows.length, page * per + per) : '') + ' · of ' + S.D[st.ds].length.toLocaleString() + ' in ' + S.byId('datasets', st.ds).title;
      tb.innerHTML = ''; var tr = h('tr', null, null, tb);
      cols.forEach(function (c) { var th = h('th', null, flabel(c) + (sortc === c ? (asc ? ' ▲' : ' ▼') : ''), tr); th.tabIndex = 0; th.title = 'Sort'; var go = function () { asc = sortc === c ? !asc : true; sortc = c; draw(); }; th.onclick = go; th.onkeydown = function (e) { if (e.key === 'Enter') go(); }; });
      rs.slice(page * per, page * per + per).forEach(function (r) { var t = h('tr', null, null, tb); cols.forEach(function (c) { h('td', typeof r[c] === 'number' ? 'n' : '', typeof r[c] === 'number' ? fmtRawField(c, r[c]) : r[c], t); }); });
    }
    var prev = h('button', 'dchip', '‹ Earlier', d.foot), next = h('button', 'dchip', 'Later ›', d.foot), dl = h('button', 'dchip on', 'Download all ' + rows.length.toLocaleString() + ' rows (CSV)', d.foot);
    prev.onclick = function () { page = Math.max(0, page - 1); draw(); }; next.onclick = function () { page = Math.min(Math.ceil(rows.length / per) - 1, page + 1); draw(); };
    dl.onclick = function () { download(st.ds + '-rows.csv', new Blob([csvOf(rows, cols)], { type: 'text/csv' })); };
    draw(); return d;
  }

  /* ---- export (VW14): SVG and PNG carry their own styles; PDF is the browser's print with a print sheet ---- */
  var STY = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity', 'fill-opacity', 'stroke-opacity', 'font-size', 'font-weight', 'font-family', 'text-anchor', 'paint-order'];
  function styled(src) {
    var c = src.cloneNode(true); c.setAttribute('xmlns', NS);
    var a = [src].concat([].slice.call(src.querySelectorAll('*'))), b = [c].concat([].slice.call(c.querySelectorAll('*')));
    a.forEach(function (n, i) { var cs = getComputedStyle(n), t = [], bn = b[i]; STY.forEach(function (p) { var v = cs.getPropertyValue(p); if (v) t.push(p + ':' + v); }); bn.setAttribute('style', t.join(';')); bn.removeAttribute('class'); });
    [].slice.call(c.querySelectorAll('.selarea, title')).forEach(function (n) { n.remove(); });
    var vb = src.viewBox.baseVal, bg = getComputedStyle(document.body).backgroundColor; c.setAttribute('width', vb.width); c.setAttribute('height', vb.height);
    var r = document.createElementNS(NS, 'rect'); r.setAttribute('x', vb.x); r.setAttribute('y', vb.y); r.setAttribute('width', vb.width); r.setAttribute('height', vb.height); r.setAttribute('fill', bg);   /* covers a widened viewBox too (BEAST r5) */ c.insertBefore(r, c.firstChild);
    return c;
  }
  function svgText() { return new XMLSerializer().serializeToString(styled($('#view'))); }
  function pngBlob() {
    return new Promise(function (res, rej) {
      var txt = svgText(), vb = $('#view').viewBox.baseVal, im = new Image(), k = 2;
      im.onload = function () { var cv = document.createElement('canvas'); cv.width = vb.width * k; cv.height = vb.height * k; var g = cv.getContext('2d'); g.scale(k, k); g.drawImage(im, 0, 0); cv.toBlob(function (b) { b ? res(b) : rej(new Error('no png')); }, 'image/png'); };
      im.onerror = function () { rej(new Error('image failed')); }; im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(txt);
    });
  }
  DO.svg = function () { download(st.ds + '-' + st.viz + '.svg', new Blob([svgText()], { type: 'image/svg+xml' })); A.toast('Saved as a picture (SVG, styles included)'); };
  DO.png = function () { pngBlob().then(function (b) { download(st.ds + '-' + st.viz + '.png', b); A.toast('Saved as a picture (PNG, ' + Math.round(b.size / 1024) + ' kB)'); }, function () { A.toast('The browser would not draw the picture; use the SVG'); }); };
  DO.pdf = function () {
    document.body.classList.add('printing');
    var done = function () { document.body.classList.remove('printing'); window.removeEventListener('afterprint', done); }; window.addEventListener('afterprint', done);
    A.toast('Print opens: choose Save as PDF'); setTimeout(function () { window.print(); setTimeout(done, 300); }, 60);
  };
  /* R8-05: the numbers as shown are every point on the view: a line, an area or a small multiple gives one row per series per period, a crosstab every cell, a heat map every cell */
  function numberRows() {
    var out = [];
    AC.marks().forEach(function (n) {
      var i = n.__info, nm = String(i.say).split(':')[0], meas = i.m ? flabel(i.m) : '';
      if (i.pts && i.pts.length) i.pts.forEach(function (p) { out.push({ mark: i.cat !== undefined ? i.cat : nm, period: p.k, value: p.v, measure: meas }); });
      else if (i.series && i.series.length) i.series.forEach(function (p) { out.push({ mark: i.cat !== undefined ? i.cat : nm, period: p.k, value: p.v, measure: meas }); });
      else out.push({ mark: nm, period: '', value: i.v, measure: meas });
    });
    return out;
  }
  DO.csvmarks = function () {
    var cols = ['mark', 'period', 'value', 'measure'], rows = numberRows();
    download(st.ds + '-' + st.viz + '-numbers.csv', new Blob([csvOf(rows, cols)], { type: 'text/csv' })); A.toast(rows.length + ' numbers saved as they are on the view');
  };
  DO.viewdata = function () { rowsDialog(A.last().rows || S.D[st.ds], 'The rows behind this view'); };

  /* ---- save and restore (VW13) ---- */
  function state() { return { ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year, sort: st.sort, ext: st.ext }; }
  function restore(s) { Object.assign(st, JSON.parse(JSON.stringify(s))); st.ext = st.ext || {}; A.paint(); }
  function url(u) {
    var s = { filters: st.filters, sort: st.sort || undefined, year: st.year, ext: st.ext }, empty = !st.filters.length && !st.sort && !Object.keys(st.ext || {}).length;
    if (!empty) u.set('s', JSON.stringify(s)); else u.delete('s');
    clearTimeout(url.t); url.t = setTimeout(function () { lset('suite.last', state()); }, 200);
  }
  DO.savedlg = function () {
    AC.askText('Save this view', 'Dataset, view, fields, filters, calculations and formats, kept in this browser. Open it again from File › Open a saved view.', S.byId('datasets', st.ds).title + ' · ' + S.byId('viz', st.viz).title, function (t) {
      if (!t) return; var all = savedList(); all = all.filter(function (x) { return x.name !== t; }); all.unshift({ name: t, at: new Date().toISOString().slice(0, 16).replace('T', ' '), s: state() }); lset('suite.saved', all); A.toast('Saved: ' + t);
    });
  };
  DO.opendlg = function () {
    var all = savedList(), cc = AC.card('Saved views', all.length ? all.length + ' kept in this browser' : 'Nothing saved yet. File › Save this view keeps one.');
    all.forEach(function (x, i) { var r = h('div', 'saved', null, cc); var b = h('button', 'dchip', 'Open', r); h('span', null, x.name, r); h('small', null, x.at, r); var d = h('button', 'dchip', 'Delete', r); b.onclick = function () { restore(x.s); A.toast('Opened: ' + x.name); }; d.onclick = function () { var l = savedList(); l.splice(i, 1); lset('suite.saved', l); DO.opendlg(); }; });
  };
  DO.sharelink = function () { var t = location.href; try { navigator.clipboard.writeText(t); } catch (e) { } A.toast('A link to this exact view is on your clipboard (' + t.length + ' characters)'); };
  function restoreFromUrl() {
    var q = new URLSearchParams(A.search0), s = q.get('s');
    if (s) { try { var o = JSON.parse(s); st.filters = o.filters || []; st.sort = o.sort; if (o.year != null) st.year = o.year; st.ext = o.ext || {}; } catch (e) { } return true; }
    if (!A.search0) { var l = lget('suite.last'); if (l && S.byId('datasets', l.ds) && S.byId('viz', l.viz)) { Object.assign(st, l); st.ext = l.ext || {}; return true; } }
    return false;
  }

  /* ---- calculations, formats and the Format tab ---- */
  R.tablecalcs.forEach(function (c) { WHEN['tc_' + c.id] = function (x) { return calcable() && X().calc !== c.id && (!x.field || field(x.field).kind === 'measure'); }; });
  WHEN.tc_on = function () { return !!X().calc; };
  WHEN.iscombo = function () { return st.viz === 'combo'; }; WHEN.iscross = function () { return st.viz === 'crosstab'; };
  WHEN.xtnosub = function () { return st.viz === 'crosstab' && !(X().xt || {}).sub; }; WHEN.xtsub = function () { return st.viz === 'crosstab' && !!(X().xt || {}).sub; };
  WHEN.xtnogrand = function () { return st.viz === 'crosstab' && !(X().xt || {}).grand; }; WHEN.xtgrand = function () { return st.viz === 'crosstab' && !!(X().xt || {}).grand; };
  WHEN.xtnosec = function () { return st.viz === 'crosstab' && !(X().xt || {}).sec; }; WHEN.xtsec = function () { return st.viz === 'crosstab' && !!(X().xt || {}).sec; };
  WHEN.twomeasures = function () { return S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'measure'; }).length > 1 && st.viz !== 'combo'; };
  WHEN.canmakecross = function () { return st.viz !== 'crosstab' && !!S.fits(st.ds).filter(function (v) { return v.id === 'crosstab'; }).length; };
  WHEN.hasformat = function () { return !!(X().nf && X().nf !== 'auto') || !!(X().axes || {})[st.viz] || !!X().colors || !!X().scheme || !!(X().tip || {})[st.viz]; };
  WHEN.hastip = function () { return !!(X().tip || {})[st.viz]; };
  WHEN.sync = function () { return st.viz === 'combo' && !(X().dual || {}).sync; }; WHEN.unsync = function () { return st.viz === 'combo' && !!(X().dual || {}).sync; };
  WHEN.hasundo = function () { return true; };
  DO.calcset = function (c) { var r = (R.tablecalcs || []).filter(function (x) { return x.behavior === c.bid; })[0]; A.push(); X().calc = r.id; A.paint(r.label + ' now runs along the view (' + r.about + ')'); };
  DO.calcoff = function () { A.push(); delete X().calc; A.paint('Back to the plain values'); };
  DO.mkcombo = function () { A.setViz('combo', {}, true); };
  DO.mkcross = function () { A.setViz('crosstab', {}, true); };
  DO.dualsync = function () { A.push(); X().dual = { sync: !(X().dual || {}).sync }; A.paint(X().dual.sync ? 'Both measures share one axis' : 'Each measure has its own axis'); };
  function xt(k, label) { return function () { A.push(); X().xt = Object.assign({}, X().xt || {}); X().xt[k] = X().xt[k] ? 0 : 1; A.paint(label + (X().xt[k] ? ' on' : ' off')); }; }
  WHEN.xtnest = function () { return st.viz === 'crosstab' && String((A.last().enc || {}).rows || '').split(',').filter(Boolean).length > 1; };
  WHEN.xtrankon = function () { return WHEN.xtnest() && !!(X().xt || {}).rank; }; WHEN.xtrankoff = function () { return WHEN.xtnest() && !(X().xt || {}).rank; };
  DO.xtrank = xt('rank', 'Rank within each group');
  DO.xttopk = function () { AC.askText('Keep the top N in each group', 'The rows of the last row field, ranked inside each group of the one above; subtotals and the grand total still count the hidden rows. 0 shows them all.', String((X().xt || {}).topk || 3), function (t) { var n = Math.max(0, Math.floor(+t || 0)); A.push(); X().xt = Object.assign({}, X().xt || {}, { topk: n || undefined }); A.paint(n ? 'Top ' + n + ' in each group' : 'Every row in each group'); }); };   /* JD-VW11 */
  DO.xtsub = xt('sub', 'Subtotals'); DO.xtgrand = xt('grand', 'Grand totals'); DO.xtsec = xt('sec', 'Sections');
  DO.fmtreset = function () { A.push(); delete X().nf; delete X().colors; delete X().scheme; if (X().axes) delete X().axes[st.viz]; if (X().tip) delete X().tip[st.viz]; A.paint('Formatting taken back to the defaults'); };
  function openFormat(sec) { A.setTab('format'); A.openPanel(); var s = $('#pane-format [data-sec="' + sec + '"]'); if (s) { s.classList.add('flash'); var i = s.querySelector('input,select,textarea'); if (i) setTimeout(function () { i.focus(); }, 40); } }
  DO.fmtnum = function () { openFormat('num'); }; DO.fmtaxis = function () { openFormat('axis'); }; DO.fmtcolour = function () { openFormat('colour'); }; DO.fmttip = function () { openFormat('tip'); };
  function setNf(id) { A.push(); X().nf = id; A.paint('Numbers: ' + row('formats', id).label); }
  function buildFormat() {
    var p = $('#pane-format'); if (!p) return; var scrollTop = p.scrollTop; p.innerHTML = ''; var edit = st.mode === 'edit';
    if (!edit) { var n = h('p', 'hint', 'Formatting is authored in Edit mode, so using the data stays uncluttered. What you set stays on while you use the view.', p); var b = h('button', 'dchip', 'Edit the formatting (E)', p); b.onclick = function () { A.setMode('edit'); }; }
    var sec = function (id, title) { var s = h('section', 'fsec', null, p); s.dataset.sec = id; h('h4', null, title, s); return s; };
    var s1 = sec('num', 'Numbers'), sel = h('select', null, null, s1); sel.disabled = !edit; sel.setAttribute('aria-label', 'Number format');
    R.formats.forEach(function (f) { var o = document.createElement('option'); o.value = f.id; o.textContent = f.label + '  ·  ' + (f.id === 'auto' ? (S.kit && S.kit.fmtPlain ? S.kit.fmtPlain(1234567.891) : S.fmt(1234567.891)) : formatWith(f, 1234.5678)); sel.appendChild(o); }); sel.value = X().nf || 'auto'; sel.onchange = function () { setNf(sel.value); };
    var s2 = sec('axis', 'Axis range (the value axis of ' + S.byId('viz', st.viz).title.toLowerCase() + ')'), cur = (X().axes || {})[st.viz] || {}, ax = h('div', 'frow', null, s2);
    var lo = h('input', null, null, ax), hi = h('input', null, null, ax); [lo, hi].forEach(function (i, k) { i.type = 'number'; i.placeholder = k ? 'highest' : 'lowest'; i.disabled = !edit; i.value = cur[k ? 'max' : 'min'] != null ? cur[k ? 'max' : 'min'] : ''; i.setAttribute('aria-label', k ? 'Axis highest' : 'Axis lowest'); });
    function setAxis() { A.push(); X().axes = X().axes || {}; var o = {}; if (lo.value !== '') o.min = +lo.value; if (hi.value !== '') o.max = +hi.value; if (Object.keys(o).length) X().axes[st.viz] = o; else delete X().axes[st.viz]; A.paint('Axis range ' + (o.min != null ? o.min : 'auto') + ' to ' + (o.max != null ? o.max : 'auto')); }
    lo.onchange = hi.onchange = setAxis; var au = h('button', 'dchip', 'Auto', ax); au.disabled = !edit; au.onclick = function () { lo.value = hi.value = ''; setAxis(); };
    var s3 = sec('colour', 'Colour legend'), sc = h('select', null, null, s3); sc.disabled = !edit; sc.setAttribute('aria-label', 'Colour scheme');
    var o0 = document.createElement('option'); o0.value = ''; o0.textContent = 'The look’s own colours'; sc.appendChild(o0); R.colorschemes.forEach(function (c) { var o = document.createElement('option'); o.value = c.id; o.textContent = c.label; sc.appendChild(o); }); sc.value = X().scheme || '';
    sc.onchange = function () { A.push(); delete X().colors; if (sc.value) X().scheme = sc.value; else delete X().scheme; A.paint(sc.value ? 'Colours: ' + row('colorschemes', sc.value).label : 'The look’s own colours'); };
    var cats = A.last().cats, base = opts().cat || (S.R.palettes.filter(function (r) { return r.look === st.look && r.role === 'cat'; })[0] || R.palettes[0]).colors.split('|');
    if (cats && cats.length) { var lg = h('div', 'legedit', null, s3); cats.slice(0, 12).forEach(function (ct, i) { var l = h('label', null, null, lg), c = document.createElement('input'); c.type = 'color'; c.value = hex(base[i % base.length]); c.disabled = !edit; c.setAttribute('aria-label', 'Colour for ' + ct); l.appendChild(c); h('span', null, String(ct), l); c.onchange = function () { A.push(); var arr = base.slice(); while (arr.length < cats.length) arr.push(base[arr.length % base.length]); arr[i] = c.value; X().colors = arr; A.paint(ct + ' recoloured'); }; }); }
    else h('p', 'hint', 'This view has no colour legend. Put a field on Colour to edit its colours here.', s3);
    var s4 = sec('tip', 'Tooltip text'), tt = h('textarea', 'dnote', null, s4); tt.rows = 3; tt.disabled = !edit; tt.value = (X().tip || {})[st.viz] || ''; tt.placeholder = 'e.g. <Region> in <Year>: <value> (rank <rank>)'; tt.setAttribute('aria-label', 'Tooltip text');
    var ins = h('div', 'ins', null, s4); ['value', 'name', 'rank', 'share'].concat(S.fieldsOf(st.ds).map(function (f) { return F.label(f); })).forEach(function (k) { var b = h('button', 'dchip', '<' + k + '>', ins); b.disabled = !edit; b.onclick = function () { tt.value += '<' + k + '>'; tt.dispatchEvent(new Event('change')); }; });
    tt.onchange = function () { A.push(); X().tip = X().tip || {}; if (tt.value.trim()) X().tip[st.viz] = tt.value; else delete X().tip[st.viz]; A.paint('Tooltip text saved for this view'); };
    var rs = h('button', 'dchip', 'Put every format back', p); rs.disabled = !edit; rs.onclick = DO.fmtreset;
    p.scrollTop = scrollTop;
  }
  function hex(c) { if (/^#[0-9a-f]{6}$/i.test(c)) return c; var m = /(\d+),\s*(\d+),\s*(\d+)/.exec(c); return m ? '#' + [1, 2, 3].map(function (i) { return ('0' + (+m[i]).toString(16)).slice(-2); }).join('') : '#888888'; }

  /* ---- the query panel (OS04): result objects, query filters, scope of analysis, run, with row counts ---- */
  var Q = function () { var x = X(); x.query = x.query || { objs: [], scope: [], filters: [], ran: 0 }; return x.query; };
  function queryAdd(fs) {
    A.push(); var q = Q(), n = 0; fs.forEach(function (f) { if (q.objs.indexOf(f) < 0 && S.fieldOf(st.ds, f)) { q.objs.push(f); q.scope = q.scope.filter(function (x) { return x !== f; }); n++; } });
    A.setTab('query'); A.openPanel(); A.paint(n + ' result object' + (n === 1 ? '' : 's') + ' added to the query');
  }
  function queryRows() { var q = Q(); return FL.apply(S.D[st.ds], q.filters.filter(function (x) { return x.length !== 2; })).filter(function (r) { return q.filters.filter(function (x) { return x.length === 2; }).every(function (x) { return r[x[0]] === x[1]; }); }); }
  function queryResult() {
    var q = Q(), rows = queryRows(), dims = q.objs.filter(function (f) { return DIMS.indexOf(field(f).kind) >= 0 || field(f).kind === 'time'; }), ms = q.objs.filter(function (f) { return field(f).kind === 'measure'; }), g = S.kit.dict(), order = [];
    rows.forEach(function (r) { var k = dims.map(function (d) { return r[d]; }).join('\u0001'); if (!g[k]) { g[k] = { d: dims.map(function (d) { return r[d]; }), n: 0, s: S.kit.dict(), c: S.kit.dict(), rs: [] }; order.push(k); } var o = g[k]; o.n++; o.rs.push(r); ms.forEach(function (m) { if (S.kit.isNum(r[m])) { o.s[m] = (o.s[m] || 0) + r[m]; o.c[m] = (o.c[m] || 0) + 1; } }); });
    var out = order.map(function (k) { var o = g[k]; ms.forEach(function (m) { if (o.rs.length) o.s[m] = S.kit.agg(o.rs, [], m, S.aggOf(st.ds, m))[0].v; }); return o; });   /* R7-01: each measure as the view adds it up */
    return { dims: dims, ms: ms, rows: out, source: S.D[st.ds].length, after: rows.length };
  }
  function buildQuery() {
    var p = $('#pane-query'); if (!p) return; var top = p.scrollTop; p.innerHTML = ''; var q = Q();
    h('p', 'hint', 'Pick what you want back: result objects, filters on the query, and the scope of analysis. Run fills the view; until then the view stays as it is. ' + (S.byId('datasets', st.ds).own ? '' : 'This dataset came inside the page, so its rows are already in memory; to query a file before any of its rows load, use Query a file.'), p);
    var qfb = h('button', 'dchip qfileb', 'Query a file before it loads…', p); qfb.onclick = function () { DO.qfile(); };   /* JD-OS04 */
    var s1 = h('section', 'fsec qres', null, p); s1.dataset.sec = 'objs'; h('h4', null, 'Result objects', s1);
    var zone = h('div', 'qzone', null, s1); zone.setAttribute('aria-label', 'Result objects: drop fields here');
    if (!q.objs.length) h('span', 'empty', 'Drop fields here, or select fields and press “Add to the query”', zone);
    q.objs.forEach(function (f) {
      var w = h('div', 'qobj', null, zone); w.tabIndex = 0; w.appendChild(F.chip(field(f), { compact: true })); var x = h('button', 'fx', '✕', w); x.setAttribute('aria-label', 'Take out of the query'); x.onclick = function () { A.push(); q.objs = q.objs.filter(function (z) { return z !== f; }); A.paint(); };
      var ctx = { field: f, data: [f], title: 'A query object · ' + flabel(f) }; w.addEventListener('contextmenu', function (e) { e.preventDefault(); AC.open('qobj', ctx, e.clientX, e.clientY); });
      w.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var r = w.getBoundingClientRect(); AC.open('qobj', ctx, r.left, r.bottom); } }); w.addEventListener('pointerenter', function () { AC.point('qobj', ctx); }); w.addEventListener('focus', function () { AC.point('qobj', ctx); });
    });
    var add = h('select', null, null, s1); add.setAttribute('aria-label', 'Add a result object'); var o0 = document.createElement('option'); o0.value = ''; o0.textContent = 'Add a result object…'; add.appendChild(o0);
    S.fieldsOf(st.ds).filter(function (f) { return q.objs.indexOf(f.field) < 0; }).forEach(function (f) { var o = document.createElement('option'); o.value = f.field; o.textContent = F.label(f) + ' (' + f.kind + ')'; add.appendChild(o); }); add.onchange = function () { if (add.value) queryAdd([add.value]); };
    var s2 = h('section', 'fsec', null, p); s2.dataset.sec = 'qfilters'; h('h4', null, 'Query filters', s2);
    q.filters.forEach(function (o, i) { s2.appendChild(FL.card(o, i, { list: q.filters, noCount: true })); });
    if (!q.filters.length) h('span', 'empty', 'None: every row of the universe comes back', s2);
    var fa = h('select', null, null, s2); fa.setAttribute('aria-label', 'Add a query filter'); var f0 = document.createElement('option'); f0.value = ''; f0.textContent = 'Add a query filter on…'; fa.appendChild(f0); S.fieldsOf(st.ds).forEach(function (f) { var o = document.createElement('option'); o.value = f.field; o.textContent = F.label(f); fa.appendChild(o); });
    fa.onchange = function () { if (fa.value) FL.dialog(fa.value, null, q.filters); };
    var s3 = h('section', 'fsec', null, p); s3.dataset.sec = 'scope'; h('h4', null, 'Scope of analysis', s3); h('p', 'hint', 'Dimensions kept ready for drilling. Break down and drill try these first.', s3);
    q.scope.forEach(function (f) { var w = h('span', 'scopechip', flabel(f), s3), x = h('button', 'fx', '✕', w); x.onclick = function () { A.push(); q.scope = q.scope.filter(function (z) { return z !== f; }); A.paint(); }; });
    var sa = h('select', null, null, s3); sa.setAttribute('aria-label', 'Add to the scope'); var s0 = document.createElement('option'); s0.value = ''; s0.textContent = 'Add a dimension to the scope…'; sa.appendChild(s0);
    S.fieldsOf(st.ds).filter(function (f) { return DIMS.indexOf(f.kind) >= 0 && q.scope.indexOf(f.field) < 0 && q.objs.indexOf(f.field) < 0; }).forEach(function (f) { var o = document.createElement('option'); o.value = f.field; o.textContent = F.label(f); sa.appendChild(o); });
    sa.onchange = function () { if (sa.value) { A.push(); q.scope.push(sa.value); A.paint('In the scope of analysis: ' + flabel(sa.value)); } };
    var res = queryResult(), s4 = h('section', 'fsec qrun', null, p); s4.dataset.sec = 'run';
    var counts = h('div', 'qcounts', null, s4); [[res.source, 'rows in the universe'], [res.after, 'after the query filters'], [res.rows.length, 'rows in the result']].forEach(function (c) { var d = h('div', null, null, counts); h('b', null, c[0].toLocaleString(), d); h('small', null, c[1], d); });
    var run = h('button', 'dchip on qrunb', 'Run the query', s4); run.disabled = !q.objs.length; run.onclick = function () { DO.qrun({}); };
    var clr = h('button', 'dchip', 'Clear the query', s4); clr.onclick = function () { A.push(); st.ext.query = { objs: [], scope: [], filters: [], ran: 0 }; A.paint('Query cleared'); };
    if (q.objs.length) {
      var wrap = h('div', 'dtablewrap', null, s4), tb = h('table', 'dtable', null, wrap), tr = h('tr', null, null, tb); res.dims.concat(res.ms).forEach(function (f) { h('th', null, flabel(f), tr); }); h('th', null, 'Rows', tr);
      res.rows.slice(0, 40).forEach(function (o) { var t = h('tr', null, null, tb); o.d.forEach(function (v) { h('td', null, v, t); }); res.ms.forEach(function (m) { h('td', 'n', fmtRawField(m, o.s[m] || 0), t); }); h('td', 'n', o.n, t); });
      if (res.rows.length > 40) h('p', 'dsub', 'First 40 of ' + res.rows.length.toLocaleString() + '. Run it to see them all in the view.', s4);
    }
    p.scrollTop = top;
  }
  DO.qrun = function () {
    var q = Q(), res = queryResult(); if (!q.objs.length) return A.toast('Add a result object first'); A.push();
    st.filters = q.filters.map(function (o) { return o.slice(); });
    var dims = res.dims.slice(0, 3), e = {};
    if (res.ms.length === 2 && dims.length === 1) { st.viz = 'combo'; e = { x: dims[0], y: res.ms[0], y2: res.ms[1] }; }
    else { st.viz = 'crosstab'; e = { rows: dims.join(',') || undefined, y: res.ms[0] }; if (!dims.length) { st.viz = 'table'; e = { y: res.ms[0] }; } X().xt = Object.assign({ grand: 1 }, X().xt || {}); }
    Object.keys(e).forEach(function (k) { if (e[k] == null) delete e[k]; }); st.enc = e; q.ran = (q.ran || 0) + 1;
    A.paint('Query run: ' + res.rows.length.toLocaleString() + ' rows from ' + res.after.toLocaleString() + ' of ' + res.source.toLocaleString());
  };
  DO.qpanel = function () { A.setTab('query'); A.openPanel(); };
  DO.qadd = function (c) { queryAdd([c.field]); };
  DO.qdrop = function (c) { A.push(); Q().objs = Q().objs.filter(function (f) { return f !== c.field; }); A.paint('Taken out of the query'); };
  DO.qscope = function (c) { A.push(); var q = Q(); q.objs = q.objs.filter(function (f) { return f !== c.field; }); if (q.scope.indexOf(c.field) < 0) q.scope.push(c.field); A.paint(flabel(c.field) + ' is in the scope of analysis'); };
  DO.qfilter = function (c) { FL.dialog(c.field, null, Q().filters); };
  DO.qfromview = function () { A.push(); var q = Q(), e = st.enc; Object.keys(e).forEach(function (k) { String(e[k]).split(',').forEach(function (f) { if (f && f !== '-' && S.fieldOf(st.ds, f) && q.objs.indexOf(f) < 0) q.objs.push(f); }); }); q.filters = st.filters.map(function (o) { return o.slice(); }); A.setTab('query'); A.openPanel(); A.paint('The view’s fields and filters are now a query'); };
  WHEN.qhas = function () { return Q().objs.length > 0; }; WHEN.qnot = function (c) { return !!c.field && Q().objs.indexOf(c.field) < 0; };
  function scopeNext(used, from) { var q = (st.ext || {}).query; if (!q || !q.scope || !q.scope.length) return null; var f = q.scope.filter(function (x) { return !used[x] && x !== from && S.fieldOf(st.ds, x); })[0]; return f ? S.fieldOf(st.ds, f) : null; }

  /* the one hook the shell calls after every paint */
  function afterPaint() {
    FL.afterPaint(); window.SUITE_SELECT && SUITE_SELECT.afterPaint(); buildFormat(); buildQuery(); window.SUITE_DASH && SUITE_DASH.afterPaint();
  }
  window.SUITE_VIEWS = { numberRows: numberRows, opts: opts, url: url, afterPaint: afterPaint, tipText: tipText, scopeNext: scopeNext, rowsDialog: rowsDialog, queryAdd: queryAdd, queryResult: queryResult, pngBlob: pngBlob, svgText: svgText, styled: styled, state: state, restore: restore, formatWith: formatWith, calcOf: calcOf, CALC: CALC, dlg: dlg, csvOf: csvOf, download: download, setNf: setNf, X: X };
  var dock = h('div', 'qzone qdock', 'Drop here to add to the query', $('#panel')); dock.id = 'qdock';   /* a drop strip on every tab while a field is dragged */
  if (restoreFromUrl()) { /* boot already painted once; paint again with the saved state */ }
  A.paint();
})();
