/* Your own data: open a .csv, .tsv or .json file or a Studio extract (.dsx) (chooser, File menu, or drop it anywhere on the page) or paste a table.
   Everything happens in this browser: the file is read here, kept in localStorage (size cap: rules.csv own_store_max) and never sent
   anywhere. Kinds, units and labels are inferred from rows/own_hints.csv and rows/own_units.csv; the set is registered like any
   other dataset, so every fitting view, chip graph, menu and the semantic layer work on it. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, KEY = 'suite.own';
  var rule = S.rule;
  var A = function () { return window.SUITE_APP; }, AC = function () { return window.SUITE_ACTIONS; };
  var MISSING = /^(|na|n\/a|null|nan|none|#n\/a|-)$/i;

  /* ---- parsing: CSV/TSV with quotes (commas, tabs, newlines and "" inside quotes), and JSON ---- */
  function delimiter(text) {
    var line = text.split(/\r?\n/).filter(function (l) { return l.trim(); })[0] || '', best = ',', n = -1, q = false, c = { '\t': 0, ';': 0, ',': 0, '|': 0 };
    for (var i = 0; i < line.length; i++) { var ch = line[i]; if (ch === '"') q = !q; else if (!q && ch in c) c[ch]++; }
    ['\t', ',', ';', '|'].forEach(function (d) { if (c[d] > n) { n = c[d]; best = d; } });
    return best;
  }
  function parseDelimited(text, d) {
    var rows = [], row = [], cell = '', q = false, i = 0, n = text.length;
    if (text.charCodeAt(0) === 0xFEFF) i = 1;
    for (; i < n; i++) {
      var ch = text[i];
      if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
      else if (ch === '"' && cell === '') q = true;
      else if (ch === d) { row.push(cell); cell = ''; }
      else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(cell); cell = ''; if (row.length > 1 || row[0] !== '') rows.push(row); row = []; }
      else cell += ch;
    }
    if (cell !== '' || row.length) { row.push(cell); if (row.length > 1 || row[0] !== '') rows.push(row); }
    return rows;
  }
  function parseJson(text) {
    var j = JSON.parse(text);
    if (!Array.isArray(j)) { var k = Object.keys(j).filter(function (x) { return Array.isArray(j[x]); })[0]; if (!k) throw new Error('no list of rows in this JSON'); j = j[k]; }
    if (!j.length) throw new Error('the list is empty');
    if (Array.isArray(j[0])) return j.map(function (r) { return r.map(function (v) { return v == null ? '' : v; }); });
    var cols = []; j.slice(0, 500).forEach(function (o) { Object.keys(o || {}).forEach(function (c) { if (cols.indexOf(c) < 0) cols.push(c); }); });
    return [cols].concat(j.map(function (o) { return cols.map(function (c) { var v = (o || {})[c]; return v == null ? '' : typeof v === 'object' ? JSON.stringify(v) : v; }); }));
  }
  function parseText(text, name) {
    text = String(text).replace(/^﻿/, ''); var t = text.trim();
    if (!t) throw new Error('it is empty');
    if (/\.json$/i.test(name || '') || /^[\[{]/.test(t)) { try { return parseJson(t); } catch (e) { if (/\.json$/i.test(name || '')) throw e; } }
    return parseDelimited(text, delimiter(text));
  }

  /* ---- inference ---- */
  var NUM = /^[-+]?(\$|£|€)?\s*[-+]?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?(e[-+]?\d+)?\s*%?$|^[-+]?(\$|£|€)?\s*\.\d+\s*%?$/i;
  function num(v) {
    if (typeof v === 'number') return isFinite(v) ? v : null;
    var s = String(v).trim(); if (!NUM.test(s)) return null;
    var x = parseFloat(s.replace(/[$£€,%\s]/g, '')); return isFinite(x) ? x : null;
  }
  var ISO = /^\d{4}([-\/]\d{2}([-\/]\d{2})?)?([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[-+]\d{2}:?\d{2})?)?$/;
  function human(h) { var s = String(h).replace(/\s*[\(\[][^\)\]]{1,12}[\)\]]\s*$/, '').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_\-.]+/g, ' ').trim(); return s ? s.charAt(0).toUpperCase() + s.slice(1) : String(h); }
  function slug(h, i, used) {
    var s = String(h).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'column_' + (i + 1); if (/^\d/.test(s)) s = 'c_' + s;
    var b = s, k = 2; while (used[s]) s = b + '_' + k++; used[s] = 1; return s;
  }
  function hint(name) { var r = (R.own_hints || []).filter(function (x) { return new RegExp(x.hint, 'i').test(name); })[0]; return r ? r.kind : ''; }
  function unitOf(header, name, vals) {
    var m = /[\(\[]([^\)\]]{1,12})[\)\]]\s*$/.exec(header); if (m) return m[1].trim();
    var u = (R.own_units || []).filter(function (x) { return name.slice(-x.suffix.length) === x.suffix; })[0]; if (u) return u.unit;
    var f = vals.filter(function (v) { return typeof v === 'string'; })[0]; if (f) { if (/%\s*$/.test(f)) return '%'; var c = /^[-+]?\s*(\$|£|€)/.exec(f); if (c) return c[1]; }
    return '';
  }
  function aggOf(name, unit) { var r = (R.agg_rules || []).filter(function (x) { return name.indexOf(x.pattern) >= 0; })[0]; return r ? r.agg : unit === '%' ? 'mean' : 'sum'; }

  function build(grid, title, kinds) {   /* kinds: header -> kind an extract declares; it wins over guessing */
    var head = grid[0].map(function (x) { return String(x == null ? '' : x).trim(); }), body = grid.slice(1), cap = Math.max(+rule('own_rows_max', 100000), window.DERPY_ENGINES ? DERPY_ENGINES.maxRows() : 0), cut = 0;
    if (!body.length) throw new Error('there is a header but no rows');
    if (body.length > cap) { cut = body.length - cap; body = body.slice(0, cap); }
    var used = {}, cols = head.map(function (h, i) {
      var name = slug(h, i, used), raw = body.map(function (r) { return r[i] == null ? '' : r[i]; }), have = raw.filter(function (v) { return !MISSING.test(String(v).trim()); });
      var nums = have.map(num), numN = nums.filter(function (x) { return x !== null; }).length, isNum = have.length > 0 && numN / have.length >= .95;
      var hn = (kinds && kinds[h]) || hint(name), kind, vals, distinct = S.kit.dict(); have.forEach(function (v) { distinct[v] = 1; }); var dn = Object.keys(distinct).length;
      var unit = '', c = { header: h || 'column ' + (i + 1), field: name, raw: raw };
      if (isNum) {
        var ns = nums.filter(function (x) { return x !== null; }), ints = ns.every(function (x) { return Math.floor(x) === x; }), mm = S.kit.minmax(ns), lo = mm[0], hi = mm[1];
        if (hn === 'time' && ints && lo >= 1000 && hi <= 2999) kind = 'time';
        else if (hn === 'geo' && /lat/i.test(name) && lo >= -90 && hi <= 90) kind = 'geo';
        else if (hn === 'geo' && !/lat/i.test(name) && lo >= -180 && hi <= 180) kind = 'geo';
        else if (hn === 'label' || (ints && dn === have.length && have.length > 20 && (nums.every(function (x, j) { return j === 0 || x === nums[j - 1] + 1; })))) kind = 'label';
        else if (hn === 'dim' && (ints && dn <= 12 || kinds && kinds[h])) kind = 'dim';
        else kind = 'measure';
        if (kind === 'measure' || kind === 'geo') unit = unitOf(c.header, name, have);
        c.vals = raw.map(function (v) { var x = MISSING.test(String(v).trim()) ? null : num(v); return kind === 'dim' || kind === 'label' ? (x === null ? '(blank)' : String(v).trim()) : x; });
      } else {
        var dates = have.length > 0 && have.every(function (v) { return ISO.test(String(v).trim()); });
        kind = dates ? 'time' : hn === 'label' || hn === 'dim' ? hn : (dn > .5 * have.length && dn > 40) ? 'label' : 'dim';
        c.vals = raw.map(function (v) { var s = String(v).trim(); if (MISSING.test(s)) return '(blank)'; return kind === 'time' ? s.replace(/\//g, '-') : s; });
      }
      c.kind = kind; c.unit = unit; c.dn = dn; return c;
    });
    /* three or more text columns that nest (each value of the narrower names one value of the wider) become levels, so the tree views fit */
    var dims = cols.filter(function (c) { return c.kind === 'dim' && c.dn > 1; }).sort(function (a, b) { return a.dn - b.dn; }), best = [];
    dims.forEach(function (root) {
      var chain = [root]; dims.forEach(function (c) {
        var last = chain[chain.length - 1]; if (c === root || c.dn <= last.dn) return;
        var map = S.kit.dict(), fn = true; for (var r = 0; r < c.vals.length && fn; r++) { var k = c.vals[r], v = last.vals[r]; if (map[k] === undefined) map[k] = v; else if (map[k] !== v) fn = false; }
        if (fn) chain.push(c);
      });
      if (chain.length > best.length) best = chain;
    });
    if (best.length >= 3) best.forEach(function (c, i) { if (i > 0 || cols.some(function (o) { return o.kind === 'dim' && best.indexOf(o) < 0; })) c.kind = 'level'; });
    var rows = body.map(function (_, r) { var o = {}; cols.forEach(function (c) { o[c.field] = c.vals[r]; }); return o; });
    var fields = cols.map(function (c) {
      var lab = human(c.header); if (c.unit && lab.toLowerCase().slice(-c.unit.length - 1) === ' ' + c.unit.toLowerCase()) lab = lab.slice(0, -c.unit.length - 1);   /* "Weight kg" with unit kg reads "Weight (kg)" */
      return { field: c.field, kind: c.kind, label: lab, unit: c.unit, about: 'from your file: column "' + c.header + '"', source_field: c.header, synthetic: '0', agg: c.kind === 'measure' || c.kind === 'geo' ? (c.kind === 'geo' ? 'mean' : aggOf(c.field, c.unit)) : '', scale: '' };
    });
    if (!fields.some(function (f) { return f.kind === 'measure'; })) {   /* nothing to add up: count the rows, so a bar, a treemap or a table still has a size */
      fields.push({ field: 'records', kind: 'measure', label: 'Records', unit: 'rows', about: 'from your file: one per row, counted here', source_field: '(count)', synthetic: '0', agg: 'sum', scale: '' });
      rows.forEach(function (r) { r.records = 1; });
    }
    return { title: title, fields: fields, rows: rows, cut: cut };
  }

  /* ---- registering and keeping ---- */
  function register(t) {
    var id = t.id || 'own-' + (String(t.title).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'data');   /* the same name replaces the earlier copy */
    R.fields = R.fields.filter(function (f) { return f.dataset !== id; }).concat(t.fields.map(function (f) { return Object.assign({ dataset: id }, f); }));
    R.datasets = R.datasets.filter(function (d) { return d.id !== id; });
    var d = { id: id, title: t.title, blurb: 'Your own data: ' + t.rows.length.toLocaleString() + ' rows, ' + t.fields.length + ' fields. It never left your browser.', grain: 'one line per row of your file', licence: 'Yours (kept in this browser only)', credit: 'From your file', source_url: '', best_for: '', file: '', kind: 'yours', holds: '0', n: t.rows.length, own: '1' };
    if (t.meta) { Object.assign(d, t.meta); d.meta = t.meta; }   /* an extract's own blurb, licence and credit, kept across reloads */
    R.datasets.push(d); S.D[id] = t.rows; S.rev = (S.rev || 0) + 1;
    if (window.SUITE_SEM && SUITE_SEM.invalidate) SUITE_SEM.invalidate(id);
    var fits = S.fits(id).map(function (v) { return v.id; }), pref = String(rule('own_best', 'bar|table')).split('|');
    d.best_for = (pref.filter(function (v) { return fits.indexOf(v) >= 0; }).concat(fits).filter(function (v, i, a) { return a.indexOf(v) === i; })).join('|') || 'table';
    return id;
  }
  function pack(id) {
    var d = S.byId('datasets', id), fs = S.fieldsOf(id), cols = fs.map(function (f) { return f.field; });
    return { id: id, title: d.title, fields: fs.map(function (f) { return { field: f.field, kind: f.kind, label: f.label, unit: f.unit, about: f.about, source_field: f.source_field, synthetic: f.synthetic || '0', agg: f.agg || '', scale: '' }; }), meta: d.meta || null, cols: cols, rows: S.D[id].map(function (r) { return cols.map(function (c) { return r[c]; }); }) };
  }
  function keep(droppedId) {   /* newest first; merge datasets saved by other open tabs before trimming under own_store_max */
    var local = R.datasets.filter(function (d) { return d.own; }).map(function (d) { return pack(d.id); }).reverse();
    var seen = {}; local.forEach(function (x) { seen[x.id] = 1; });
    var stored = []; try { stored = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { stored = []; }
    if (!Array.isArray(stored)) stored = [];
    var all = local.concat(stored.filter(function (x) { return x && x.id && x.id !== droppedId && !seen[x.id]; }));
    var cap = +rule('own_store_max', 1500000), s;
    all = all.filter(function (x) { return JSON.stringify(x).length <= cap; });   /* a set too big to keep alone is skipped, never kept at the cost of the others */
    while (all.length && (s = JSON.stringify(all)).length > cap) all.pop();
    var kept = all.map(function (x) { return x.id; });
    try { localStorage.setItem(KEY, all.length ? s : '[]'); } catch (e) { kept = []; }
    return kept;
  }
  function load() {
    var all; try { all = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { all = []; }
    if (!Array.isArray(all)) all = [];   /* a damaged store is read as nothing kept */
    all.reverse().forEach(function (x) { try { register({ id: x.id, title: x.title, meta: x.meta, fields: x.fields, rows: x.rows.map(function (r) { var o = {}; x.cols.forEach(function (c, i) { o[c] = r[i]; }); return o; }) }); } catch (e) { /* a broken saved set is skipped */ } });
  }
  function forget(id) { R.datasets = R.datasets.filter(function (d) { return d.id !== id; }); R.fields = R.fields.filter(function (f) { return f.dataset !== id; }); delete S.D[id]; if (window.SUITE_SEM && SUITE_SEM.invalidate) SUITE_SEM.invalidate(id); keep(id); }

  function adoptText(text, name) {
    var title = String(name || 'Pasted table').replace(/\.[a-z0-9]{1,5}$/i, '').replace(/[_]+/g, ' ').trim() || 'My data';
    try {
      var t = build(parseText(text, name), title), id = register(t), kept = keep().indexOf(id) >= 0;
      A().pickDataset(id);
      A().toast('Opened ' + title + ': ' + t.rows.length.toLocaleString() + ' rows, ' + t.fields.length + ' fields. ' + (t.cut ? t.cut.toLocaleString() + ' rows past the limit were left out. ' : '') + (kept ? 'Kept in this browser only.' : 'Too big to keep after you close this page.'));
      var dl = document.getElementById('owndlg'); if (dl) dl.remove();
      return id;
    } catch (e) { A().toast('Could not read ' + (name || 'that table') + ': ' + e.message); return null; }
  }
  /* ---- a Studio extract (.dsx): a stored zip with extract.json listing every part and its sha256 ---- */
  function unzipStored(buf) {   /* entries from the central directory; stored (method 0) only, as the format promises */
    var v = new DataView(buf), u8 = new Uint8Array(buf), eocd = -1, dec = new TextDecoder();
    for (var i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) { if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; } }
    if (eocd < 0) throw new Error('not a zip file');
    var n = v.getUint16(eocd + 10, true), at = v.getUint32(eocd + 16, true), out = Object.create(null);   /* no inherited names: an entry called toString or __proto__ is just an entry */
    for (var k = 0; k < n; k++) {
      if (v.getUint32(at, true) !== 0x02014b50) throw new Error('damaged zip directory');
      var method = v.getUint16(at + 10, true), size = v.getUint32(at + 20, true), nl = v.getUint16(at + 28, true), xl = v.getUint16(at + 30, true), cl = v.getUint16(at + 32, true), off = v.getUint32(at + 42, true);
      var name = dec.decode(u8.subarray(at + 46, at + 46 + nl));
      if (method !== 0) throw new Error(name + ' is compressed; a Studio extract stores every part as is');
      var lnl = v.getUint16(off + 26, true), lxl = v.getUint16(off + 28, true), start = off + 30 + lnl + lxl;
      if (Object.prototype.hasOwnProperty.call(out, name)) throw new Error(name + ' appears twice in the zip');
      if (k === 0 && name !== 'extract.json') throw new Error('extract.json must come first');
      out[name] = u8.subarray(start, start + size); at += 46 + nl + xl + cl;
    }
    return out;
  }
  function hex(b) { return [].slice.call(new Uint8Array(b)).map(function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }
  function adoptExtract(file) {
    var dec = new TextDecoder();
    return file.arrayBuffer().then(function (buf) {
      var parts = unzipStored(buf), head = JSON.parse(dec.decode(parts['extract.json'] || new Uint8Array()));
      if (head.format !== 'derpybase-studio-extract') throw new Error('extract.json does not name the Studio extract format');
      if (String(head.version) !== '1') throw new Error('it is version ' + head.version + ' of the Studio extract format; this Studio reads version 1');
      var listed = Object.create(null); listed['extract.json'] = 1; head.parts.forEach(function (p) { listed[p.path] = 1; });   /* every file in the zip is listed and checked, nothing more */
      var stray = Object.keys(parts).filter(function (n) { return listed[n] !== 1; }); if (stray.length) throw new Error('extract.json does not list ' + stray.join(', '));
      return Promise.all(head.parts.map(function (p) {
        var b = parts[p.path]; if (!b || b.length !== p.bytes) return Promise.reject(new Error(p.path + ' is missing or the wrong size'));
        return crypto.subtle.digest('SHA-256', b).then(function (d) { if (hex(d) !== p.sha256) throw new Error(p.path + ' does not match its checksum'); });
      })).then(function () {
        var csvOf = function (path) { var g = parseDelimited(dec.decode(parts[path]), ','), hd = g[0]; return g.slice(1).filter(function (r) { return r.length > 1; }).map(function (r) { var o = {}; hd.forEach(function (c, i) { o[c] = r[i]; }); return o; }); };
        var dss = csvOf('semantic/rows/datasets.csv'), fds = csvOf('semantic/rows/fields.csv'), first = null, empty = [];
        dss = dss.filter(function (d) { var g = parts['semantic/' + d.file] ? parseDelimited(dec.decode(parts['semantic/' + d.file]), ',') : []; if (g.length > 1) return true; empty.push(d.title); return false; });   /* a dataset with a header and no rows (no flags yet) is noted, not a failure */
        if (!dss.length) throw new Error('every dataset in it is empty');
        dss.forEach(function (d) {
          var said = {}; fds.forEach(function (f) { if (f.dataset === d.id) said[f.field] = { dimension: 'dim', label: 'label', time: 'time' }[f.kind] || ''; });
          var t = build(parseDelimited(dec.decode(parts['semantic/' + d.file]), ','), d.title, said);
          fds.filter(function (f) { return f.dataset === d.id; }).forEach(function (f) {   /* the extract's own labels, units and sources win over guesses */
            var x = t.fields.filter(function (y) { return y.source_field === f.field; })[0]; if (!x) return;
            x.label = f.label || x.label; x.unit = f.unit || x.unit; x.about = f.about || x.about; x.source_field = f.source_field || x.source_field; x.synthetic = String(f.synthetic || '0');
            if (f.kind === 'measure' && x.kind === 'measure') x.agg = f.agg || x.agg;
          });
          t.id = d.id; var id = register(t), r = S.byId('datasets', id);
          var meta = { blurb: d.blurb, grain: d.grain, licence: d.licence, credit: d.credit + ' (opened from ' + file.name + ', every checksum matched)', kind: d.kind || 'synthetic', holds: d.holds || '0' };
          Object.assign(r, meta); r.meta = meta;
          first = first || id;
        });
        keep(); A().pickDataset(first);
        A().toast('Opened ' + head.title + ': ' + dss.length + ' dataset' + (dss.length === 1 ? '' : 's') + ', ' + head.parts.length + ' parts, every checksum matched.' + (empty.length ? ' Empty, so not opened: ' + empty.join(', ') + '.' : ''));
        var dl = document.getElementById('owndlg'); if (dl) dl.remove();
        return first;
      });
    }).catch(function (e) { A().toast('Could not open ' + file.name + ': ' + e.message); return null; });
  }
  function adoptFile(file) { if (/\.dsx$/i.test(file.name)) return adoptExtract(file); return file.text().then(function (t) { return adoptText(t, file.name); }, function () { A().toast('Could not read ' + file.name); }); }

  /* ---- the chooser card ---- */
  function dialog() {
    var old = document.getElementById('owndlg'); if (old) old.remove();
    var h = A().h, ov = h('div', 'dlg', null, document.body); ov.id = 'owndlg'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Open your own data');
    var box = h('div', 'dbox', null, ov), hd = h('div', 'dhd', null, box); h('b', null, 'Open your own data', hd); var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Close');
    var body = h('div', 'dbody', null, box); h('p', 'qhint', 'A .csv, .tsv or .json file, or a DERPYBase Studio extract (.dsx). You can also drop one anywhere on this page. It is read here, in your browser, and kept here. Nothing is sent anywhere.', body);
    var file = h('input', 'ownfile', null, body); file.type = 'file'; file.accept = '.csv,.tsv,.txt,.json,.dsx,text/csv,application/json'; file.multiple = true; file.setAttribute('aria-label', 'Choose a file');
    file.onchange = function () { [].slice.call(file.files).forEach(adoptFile); };
    h('p', 'qhint', 'Or paste a table (copied from a spreadsheet, or CSV text):', body);
    var ta = h('textarea', 'dnote ownpaste', null, body); ta.rows = 6; ta.setAttribute('aria-label', 'Paste a table'); ta.placeholder = 'name,amount\nNorth,12\nSouth,9';
    var foot = h('div', 'dfoot', null, box), go = h('button', 'dchip', 'Use the pasted table', foot); go.onclick = function () { if (ta.value.trim()) adoptText(ta.value, 'Pasted table'); };
    h('span', 'dprev', 'Kinds (time, measure, dimension, level) and units are worked out from the values and the names.', foot);
    function close() { ov.remove(); } x.onclick = close; ov.addEventListener('pointerdown', function (e) { if (e.target === ov) close(); });
    ov.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); close(); } });
    setTimeout(function () { file.focus(); }, 30); return ov;
  }
  /* the chooser: a first tile to open your own, and a Forget button on each of yours (app.js calls this after it draws the cards) */
  function chooser(grid) {
    var h = A().h, t = h('button', 'dscard ownnew', null, grid); grid.insertBefore(t, grid.firstChild);
    h('b', null, '+ Open your own data…', t); h('p', null, 'A .csv, .tsv or .json file, a Studio extract (.dsx), or a pasted table. It stays in this browser.', t); t.onclick = function () { A().chooser(false); dialog(); };
    [].slice.call(grid.querySelectorAll('.dscard[data-ds]')).forEach(function (c) {
      var d = S.byId('datasets', c.dataset.ds); if (!d || !d.own) return;
      var f = h('span', 'ownforget', 'Forget this data', c); f.setAttribute('role', 'button'); f.tabIndex = 0; f.title = 'Take it out of this browser';
      var go = function (e) { e.stopPropagation(); e.preventDefault(); var cur = A().st.ds === d.id; forget(d.id); if (cur) A().pickDataset(R.datasets.filter(function (x) { return !x.hidden; })[0].id); A().chooser(true); A().toast('Forgot ' + d.title); };
      f.onclick = go; f.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(e); } };
    });
  }

  /* ---- dropping and pasting anywhere ---- */
  var veil = null;
  function hasFiles(e) { return e.dataTransfer && [].slice.call(e.dataTransfer.types || []).indexOf('Files') >= 0; }
  document.addEventListener('dragover', function (e) { if (!hasFiles(e)) return; e.preventDefault(); if (!veil) { veil = document.createElement('div'); veil.id = 'owndrop'; veil.textContent = 'Drop your file to open it (.csv, .tsv, .json, .dsx)'; document.body.appendChild(veil); } });
  function unveil() { if (veil) { veil.remove(); veil = null; } }
  document.addEventListener('dragleave', function (e) { if (!e.relatedTarget) unveil(); });
  document.addEventListener('drop', function (e) { if (!hasFiles(e)) return; e.preventDefault(); unveil(); [].slice.call(e.dataTransfer.files).forEach(adoptFile); });
  document.addEventListener('paste', function (e) {
    var tg = e.target || {}; if (/INPUT|TEXTAREA|SELECT/.test(tg.tagName) || tg.isContentEditable) return;
    var t = e.clipboardData && e.clipboardData.getData('text'); if (t && /\n/.test(t.trim()) && /[,\t;|]/.test(t)) { e.preventDefault(); adoptText(t, 'Pasted table'); }
  });

  load();
  var go = function () {   /* behaviors (rows/behaviors.csv: owndata, ownforget) */
    var DO = AC().DO, W = AC().WHEN;
    DO.owndata = function () { dialog(); };
    DO.ownforget = function () { var id = A().st.ds, d = S.byId('datasets', id); forget(id); A().pickDataset(R.datasets.filter(function (x) { return !x.hidden; })[0].id); A().toast('Forgot ' + d.title + ' (removed from this browser)'); };
    W.isown = function () { var d = S.byId('datasets', A().st.ds); return !!(d && d.own); };
  };
  window.addEventListener('load', go);
  window.SUITE_OWN = { parse: parseText, build: build, register: register, adoptText: adoptText, adoptFile: adoptFile, adoptExtract: adoptExtract, unzipStored: unzipStored, dialog: dialog, chooser: chooser, forget: forget, keep: keep };
})();
