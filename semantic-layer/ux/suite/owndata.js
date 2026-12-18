/* Your own data: open a .csv, .tsv or .json file (chooser, File menu, or drop it anywhere on the page) or paste a table.
   Everything happens in this browser: the file is read here, kept in localStorage (size cap: rules.csv own_store_max) and never sent
   anywhere. Kinds, units and labels are inferred from rows/own_hints.csv and rows/own_units.csv; the set is registered like any
   other dataset, so every fitting view, chip graph, menu and the semantic layer work on it. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, KEY = 'suite.own', LOCK_KEY = 'suite.own.lock', LOCK_TTL_MS = 1500;
  var TAB_ID = 't' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10), revSeq = 0, lockSeq = 0;
  var persisted = Object.create(null), localRev = Object.create(null), dirtyUpserts = Object.create(null);
  var seenStoredRev = Object.create(null), sessionOnly = Object.create(null), pendingConflict = Object.create(null);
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

  function build(grid, title) {
    var head = grid[0].map(function (x) { return String(x == null ? '' : x).trim(); }), body = grid.slice(1), cap = +rule('own_rows_max', 100000), cut = 0;
    if (!body.length) throw new Error('there is a header but no rows');
    if (body.length > cap) { cut = body.length - cap; body = body.slice(0, cap); }
    var used = {}, cols = head.map(function (h, i) {
      var name = slug(h, i, used), raw = body.map(function (r) { return r[i] == null ? '' : r[i]; }), have = raw.filter(function (v) { return !MISSING.test(String(v).trim()); });
      var nums = have.map(num), numN = nums.filter(function (x) { return x !== null; }).length, isNum = have.length > 0 && numN / have.length >= .95;
      var hn = hint(name), kind, vals, distinct = {}; have.forEach(function (v) { distinct[v] = 1; }); var dn = Object.keys(distinct).length;
      var unit = '', c = { header: h || 'column ' + (i + 1), field: name, raw: raw };
      if (isNum) {
        var ns = nums.filter(function (x) { return x !== null; }), ints = ns.every(function (x) { return Math.floor(x) === x; }), lo = Math.min.apply(null, ns), hi = Math.max.apply(null, ns);
        if (hn === 'time' && ints && lo >= 1000 && hi <= 2999) kind = 'time';
        else if (hn === 'geo' && /lat/i.test(name) && lo >= -90 && hi <= 90) kind = 'geo';
        else if (hn === 'geo' && !/lat/i.test(name) && lo >= -180 && hi <= 180) kind = 'geo';
        else if (hn === 'label' || (ints && dn === have.length && have.length > 20 && (nums.every(function (x, j) { return j === 0 || x === nums[j - 1] + 1; })))) kind = 'label';
        else if (hn === 'dim' && ints && dn <= 12) kind = 'dim';
        else kind = 'measure';
        if (kind === 'measure' || kind === 'geo') unit = unitOf(c.header, name, have);
        c.vals = raw.map(function (v) { var x = MISSING.test(String(v).trim()) ? null : num(v); return kind === 'dim' || kind === 'label' ? (x === null ? '(blank)' : String(v).trim()) : x; });
      } else {
        var dates = have.length > 0 && have.every(function (v) { return ISO.test(String(v).trim()); });
        kind = dates ? 'time' : (dn > .5 * have.length && dn > 40) ? 'label' : 'dim';
        c.vals = raw.map(function (v) { var s = String(v).trim(); if (MISSING.test(s)) return '(blank)'; return kind === 'time' ? s.replace(/\//g, '-') : s; });
      }
      c.kind = kind; c.unit = unit; c.dn = dn; return c;
    });
    /* three or more text columns that nest (each value of the narrower names one value of the wider) become levels, so the tree views fit */
    var dims = cols.filter(function (c) { return c.kind === 'dim' && c.dn > 1; }).sort(function (a, b) { return a.dn - b.dn; }), best = [];
    dims.forEach(function (root) {
      var chain = [root]; dims.forEach(function (c) {
        var last = chain[chain.length - 1]; if (c === root || c.dn <= last.dn) return;
        var map = {}, fn = true; for (var r = 0; r < c.vals.length && fn; r++) { var k = c.vals[r], v = last.vals[r]; if (map[k] === undefined) map[k] = v; else if (map[k] !== v) fn = false; }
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

  /* ---- registering, delta storage and cross-tab sync ---- */
  function nextRev() { return TAB_ID + ':' + (++revSeq) + ':' + Date.now(); }
  function hashStr(s) {
    var h1 = 0x811c9dc5, h2 = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 ^ (c + i), 0x01000193);
    }
    return (h1 >>> 0).toString(36) + '-' + (h2 >>> 0).toString(36);
  }
  function entryRev(x) {
    if (x && x.rev) return String(x.rev);
    if (!x || !Array.isArray(x.rows)) return 'loaded';
    return 'legacy:' + x.rows.length + ':' + hashStr(JSON.stringify([x.title || '', x.cols || [], x.fields || [], x.rows]));
  }
  function currentRev(id) { return persisted[id] || localRev[id] || null; }
  function clearSemCache(id) {
    if (window.SUITE_SEM && SUITE_SEM.clearDataset) SUITE_SEM.clearDataset(id);
    else S.rev = (S.rev || 0) + 1;
  }
  function register(t, opts) {
    opts = opts || {};
    var id = t.id || 'own-' + (String(t.title).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'data');   /* the same name replaces the earlier copy */
    var rev = opts.fromStorage ? (opts.rev || 'loaded') : (opts.rev || nextRev());
    R.fields = R.fields.filter(function (f) { return f.dataset !== id; }).concat(t.fields.map(function (f) { return Object.assign({ dataset: id }, f); }));
    R.datasets = R.datasets.filter(function (d) { return d.id !== id; });
    var d = { id: id, title: t.title, blurb: 'Your own data: ' + t.rows.length.toLocaleString() + ' rows, ' + t.fields.length + ' fields. It never left your browser.', grain: 'one line per row of your file', licence: 'Yours (kept in this browser only)', credit: 'From your file', source_url: '', best_for: '', file: '', kind: 'yours', holds: '0', n: t.rows.length, own: '1' };
    R.datasets.push(d); S.D[id] = t.rows;
    clearSemCache(id);
    var fits = S.fits(id).map(function (v) { return v.id; }), pref = String(rule('own_best', 'bar|table')).split('|');
    d.best_for = (pref.filter(function (v) { return fits.indexOf(v) >= 0; }).concat(fits).filter(function (v, i, a) { return a.indexOf(v) === i; })).join('|') || 'table';
    localRev[id] = rev;
    if (opts.fromStorage) {
      persisted[id] = rev;
      seenStoredRev[id] = rev;
      delete sessionOnly[id];
      delete dirtyUpserts[id];
      var prevCf = pendingConflict[id];
      if (prevCf) { delete pendingConflict[id]; clearConflictUi(id, t.title, { quiet: true, rev: prevCf.rev }); }
    } else {
      delete persisted[id];
      sessionOnly[id] = true;
      dirtyUpserts[id] = true;
      var prevCf2 = pendingConflict[id];
      if (prevCf2) { delete pendingConflict[id]; clearConflictUi(id, t.title, { quiet: true, rev: prevCf2.rev }); }
      var dlg = document.getElementById('forgetdlg');
      if (dlg && dlg.dataset.ds === id && dlg.dataset.rev !== rev && dlg._closeModal) dlg._closeModal(false);
    }
    return id;
  }
  function pack(id, rev) {
    var d = S.byId('datasets', id), fs = S.fieldsOf(id), cols = fs.map(function (f) { return f.field; });
    return { id: id, title: d.title, rev: rev || nextRev(), fields: fs.map(function (f) { return { field: f.field, kind: f.kind, label: f.label, unit: f.unit, about: f.about, source_field: f.source_field, synthetic: '0', agg: f.agg || '', scale: '' }; }), cols: cols, rows: S.D[id].map(function (r) { return cols.map(function (c) { return r[c]; }); }) };
  }
  function unpack(x) {
    return { id: x.id, title: x.title, fields: x.fields, rows: x.rows.map(function (r) { var o = {}; x.cols.forEach(function (c, i) { o[c] = r[i]; }); return o; }) };
  }
  function readStored() {
    var raw;
    try { raw = localStorage.getItem(KEY); } catch (e) { return { ok: false, list: [], error: e }; }
    if (!raw) return { ok: true, list: [] };
    try {
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return { ok: true, list: [] };
      var valid = parsed.filter(function (x) { return x && typeof x === 'object' && typeof x.id === 'string' && Array.isArray(x.cols) && Array.isArray(x.rows) && Array.isArray(x.fields); });
      return { ok: true, list: valid };
    } catch (e) {
      return { ok: true, list: [] };   /* a damaged store is read as nothing kept */
    }
  }
  function readLock() {
    try {
      var raw = localStorage.getItem(LOCK_KEY), held = null;
      if (raw) { try { held = JSON.parse(raw); } catch (e) { held = null; } }
      return { ok: true, held: held };
    } catch (e) {
      return { ok: false, held: null, error: e };
    }
  }
  function lockHeldByOther(held) {
    return !!(held && held.owner && held.owner !== TAB_ID && (Date.now() - (+held.ts || 0)) <= LOCK_TTL_MS);
  }
  function holdsLock(token) {
    var r = readLock();
    return !!(r.ok && r.held && r.held.owner === TAB_ID && r.held.token === token);
  }
  function acquireLock() {
    var waitMs = Math.max(20, +rule('own_lock_wait_ms', 300));
    var deadline = Date.now() + waitMs;
    var token = TAB_ID + ':' + (++lockSeq) + ':' + Date.now();
    while (true) {
      var r = readLock();
      if (!r.ok) return { ok: false, locked: false, reason: 'storage', canShrinkUnlocked: false, error: r.error };
      if (!lockHeldByOther(r.held)) {
        try {
          localStorage.setItem(LOCK_KEY, JSON.stringify({ owner: TAB_ID, token: token, ts: Date.now() }));
        } catch (e) {
          var isQuota = !!(e && (e.name === 'QuotaExceededError' || e.code === 22 || e.code === 1014));
          return { ok: false, locked: false, reason: isQuota ? 'quota' : 'storage', canShrinkUnlocked: isQuota, error: e };
        }
        if (holdsLock(token)) return { ok: true, locked: true, token: token };
      }
      if (Date.now() >= deadline) {
        return { ok: false, locked: false, reason: 'busy', canShrinkUnlocked: false, error: new Error('another tab is updating browser storage') };
      }
    }
  }
  function releaseLock(token) {
    try {
      if (holdsLock(token)) localStorage.removeItem(LOCK_KEY);
    } catch (e) { }
  }
  function mutateStore(op) {
    var lock = acquireLock(), cap = +rule('own_store_max', 1500000);
    var shrinkFallback = !lock.ok && op.type === 'remove' && lock.canShrinkUnlocked;
    if (!lock.ok && !shrinkFallback) {
      return { ok: false, busy: lock.reason === 'busy', error: lock.error, ids: [], kept: [], tooBig: [] };
    }
    var maxAttempts = lock.locked ? 6 : 1;
    try {
      for (var attempt = 0; attempt < maxAttempts; attempt++) {
        if (lock.locked && !holdsLock(lock.token)) {
          return { ok: false, busy: true, error: new Error('browser storage lock was lost'), ids: [], kept: [], tooBig: [] };
        }
        var cur = readStored();
        if (!cur.ok) return { ok: false, error: cur.error, ids: [], kept: [], tooBig: [] };
        if (op.type === 'remove') {
          var existing = cur.list.filter(function (x) { return x.id === op.id; })[0] || null;
          var curIdsR = cur.list.map(function (x) { return x.id; });
          if (op.expectAbsentInStorage) {
            if (existing) {
              return { ok: false, stale: true, actualRev: entryRev(existing), actualRows: existing.rows.length, ids: curIdsR, kept: curIdsR, tooBig: [] };
            }
            return { ok: true, changed: false, alreadyGone: true, ids: curIdsR, kept: curIdsR, tooBig: [] };
          }
          if (!existing) return { ok: true, changed: false, alreadyGone: true, ids: curIdsR, kept: curIdsR, tooBig: [] };
          if (op.expectedRev && entryRev(existing) !== op.expectedRev) {
            return { ok: false, stale: true, actualRev: entryRev(existing), actualRows: existing.rows.length, ids: curIdsR, kept: curIdsR, tooBig: [] };
          }
          if (lock.locked) {
            if (!holdsLock(lock.token)) return { ok: false, busy: true, error: new Error('browser storage lock was lost'), ids: curIdsR, kept: [], tooBig: [] };
          } else {
            var rPre = readLock();
            if (!rPre.ok) return { ok: false, error: rPre.error, ids: curIdsR, kept: [], tooBig: [] };
            if (lockHeldByOther(rPre.held)) return { ok: false, busy: true, error: new Error('another tab is updating browser storage'), ids: curIdsR, kept: [], tooBig: [] };
          }
          var nextR = cur.list.filter(function (x) { return x.id !== op.id; });
          var sR = nextR.length ? JSON.stringify(nextR) : '[]';
          try { localStorage.setItem(KEY, sR); } catch (e) { return { ok: false, error: e, ids: curIdsR, kept: [], tooBig: [] }; }
          var chkR = readStored();
          if (!chkR.ok) return { ok: false, error: chkR.error, ids: [], kept: [], tooBig: [] };
          if (!chkR.list.some(function (x) { return x.id === op.id; })) {
            var idsR = chkR.list.map(function (x) { return x.id; });
            return { ok: true, changed: true, ids: idsR, kept: idsR, tooBig: [] };
          }
          continue;
        }
        if (op.type === 'upsert') {
          var entries = op.entries || [];
          var reqIds = Object.create(null); entries.forEach(function (e) { reqIds[e.id] = true; });
          var hadReq = cur.list.some(function (x) { return !!reqIds[x.id]; });
          var base = cur.list.filter(function (x) { return !reqIds[x.id]; });
          var fitting = [], tooBig = [];
          entries.forEach(function (e) {
            if (JSON.stringify([e]).length > cap) tooBig.push(e.id);
            else fitting.push(e);
          });
          if (!fitting.length && !hadReq) {
            var curIds = cur.list.map(function (x) { return x.id; });
            var curRevs = Object.create(null); cur.list.forEach(function (x) { curRevs[x.id] = entryRev(x); });
            return { ok: true, changed: false, ids: curIds, kept: curIds, storedRevs: curRevs, tooBig: tooBig };
          }
          var nextU = fitting.concat(base), sU = '[]';
          while (nextU.length && (sU = JSON.stringify(nextU)).length > cap) nextU.pop();
          if (!nextU.length) sU = '[]';
          if (!holdsLock(lock.token)) return { ok: false, busy: true, error: new Error('browser storage lock was lost'), ids: cur.list.map(function (x) { return x.id; }), kept: [], tooBig: tooBig };
          try { localStorage.setItem(KEY, sU); } catch (e) { return { ok: false, error: e, ids: cur.list.map(function (x) { return x.id; }), kept: [], tooBig: tooBig }; }
          var chkU = readStored();
          if (!chkU.ok) return { ok: false, error: chkU.error, ids: [], kept: [], tooBig: tooBig };
          var byChk = Object.create(null); chkU.list.forEach(function (x) { byChk[x.id] = x; });
          var verified = entries.every(function (e) {
            var intended = nextU.some(function (n) { return n.id === e.id; });
            return intended ? (byChk[e.id] && byChk[e.id].rev === e.rev) : !byChk[e.id];
          });
          if (verified) {
            var idsU = chkU.list.map(function (x) { return x.id; });
            var revsU = Object.create(null); chkU.list.forEach(function (x) { revsU[x.id] = entryRev(x); });
            return { ok: true, changed: true, ids: idsU, kept: idsU, storedRevs: revsU, tooBig: tooBig };
          }
        }
      }
      return { ok: false, busy: true, error: new Error('concurrent browser storage update'), ids: [], kept: [], tooBig: [] };
    } finally {
      if (lock.locked) releaseLock(lock.token);
    }
  }
  function keepResult(onlyId) {
    var ids = onlyId ? (S.byId('datasets', onlyId) ? [onlyId] : []) : Object.keys(dirtyUpserts).filter(function (id) { return !!S.byId('datasets', id); });
    if (!ids.length) {
      var cur = readStored();
      return { ok: cur.ok, kept: cur.ok ? cur.list.map(function (x) { return x.id; }) : [], tooBig: [], error: cur.error };
    }
    var entries = ids.slice().reverse().map(function (id) {
      var rev = (dirtyUpserts[id] && localRev[id]) ? localRev[id] : nextRev();
      return pack(id, rev);
    });
    var res = mutateStore({ type: 'upsert', entries: entries });
    if (res.ok) {
      entries.forEach(function (e) {
        delete dirtyUpserts[e.id];
        if (res.kept.indexOf(e.id) >= 0) {
          persisted[e.id] = e.rev;
          localRev[e.id] = e.rev;
          seenStoredRev[e.id] = e.rev;
          delete sessionOnly[e.id];
          var prevCf = pendingConflict[e.id];
          if (prevCf) { delete pendingConflict[e.id]; clearConflictUi(e.id, e.title, { quiet: true, rev: prevCf.rev }); }
        } else {
          delete persisted[e.id];
          sessionOnly[e.id] = true;
          if (res.storedRevs && res.storedRevs[e.id]) seenStoredRev[e.id] = res.storedRevs[e.id];
          else delete seenStoredRev[e.id];
        }
      });
    } else {
      entries.forEach(function (e) {
        delete dirtyUpserts[e.id];
        delete persisted[e.id];
        sessionOnly[e.id] = true;
      });
    }
    return res;
  }
  function keep(onlyId) {   /* delta-only upsert against current storage; never rewrites stale in-memory datasets */
    var res = keepResult(onlyId);
    return res.ok ? res.kept : [];
  }
  function load() {
    var cur = readStored();
    if (!cur.ok) return;
    cur.list.slice().reverse().forEach(function (x) {
      try { register(unpack(x), { fromStorage: true, rev: entryRev(x) }); } catch (e) { /* a broken saved set is skipped */ }
    });
  }
  function chooserCard(id) {
    var grid = document.getElementById('dsgrid');
    if (!grid) return null;
    var cards = grid.querySelectorAll('.dscard[data-ds]');
    for (var i = 0; i < cards.length; i++) {
      if (cards[i].dataset.ds === id) return cards[i];
    }
    return null;
  }
  function clearConflictUi(id, title, opts) {
    opts = opts || {};
    var card = chooserCard(id);
    if (card) {
      var btn = card.querySelector('.ownusesaved');
      if (btn) {
        var hadBtnFocus = (document.activeElement === btn || btn.contains(document.activeElement));
        btn.remove();
        if (hadBtnFocus && !document.getElementById('forgetdlg')) {
          if (isVisibleControl(card)) card.focus();
          else focusSurvivingControl();
        }
      }
    }
    var tag = 'own-conflict:' + id;
    var t = document.getElementById('toast');
    if (t && t.dataset.tag === tag && (!opts.rev || t.dataset.rev === opts.rev)) {
      var hadToastFocus = t.contains(document.activeElement);
      var toastVisible = t.classList.contains('in');
      if (!opts.quiet && toastVisible && opts.removedInOtherTab && A() && A().toast) {
        A().toast('Saved copy of ' + (title || id) + ' was removed in another tab — kept your session copy.', { noUndo: true });
      } else if (A() && A().dismissToast) {
        A().dismissToast(tag, opts.rev);
      } else {
        t.classList.remove('in'); t.inert = true; t.innerHTML = ''; t.dataset.tag = ''; t.dataset.rev = '';
      }
      if (hadToastFocus && !document.getElementById('forgetdlg') && (!document.activeElement || document.activeElement === document.body || t.contains(document.activeElement))) {
        focusSurvivingControl();
      }
    }
  }
  function syncFromStorage(opts) {
    opts = opts || {};
    var cur = readStored();
    if (!cur.ok) return false;
    var byId = Object.create(null);
    cur.list.forEach(function (x) { byId[x.id] = x; });
    var removed = [], updated = [], added = [], conflicts = [], clearedConflicts = [], invalidatedDlg = null;
    var dlg = document.getElementById('forgetdlg');
    R.datasets.filter(function (d) { return d.own; }).forEach(function (d) {
      if (!byId[d.id]) {
        if (persisted[d.id]) removed.push({ id: d.id, title: d.title });
        else {
          delete seenStoredRev[d.id];
          if (pendingConflict[d.id]) {
            clearedConflicts.push({ id: d.id, title: d.title, rev: pendingConflict[d.id].rev });
            delete pendingConflict[d.id];
          }
        }
      }
    });
    removed.forEach(function (item) {
      delete persisted[item.id];
      delete localRev[item.id];
      delete dirtyUpserts[item.id];
      delete seenStoredRev[item.id];
      delete sessionOnly[item.id];
      delete pendingConflict[item.id];
      R.datasets = R.datasets.filter(function (x) { return x.id !== item.id; });
      R.fields = R.fields.filter(function (f) { return f.dataset !== item.id; });
      delete S.D[item.id];
      clearSemCache(item.id);
      if (dlg && dlg.dataset.ds === item.id && dlg._closeModal) {
        dlg._closeModal(false);
        invalidatedDlg = { id: item.id, title: item.title, kind: 'removed' };
      }
      if (A() && A().purgeDataset) {
        var wasActive = A().st.ds === item.id;
        A().purgeDataset(item.id, {
          title: item.title,
          msg: (!opts.quiet && wasActive) ? (item.title + ' was removed in another tab') : '',
          silent: !!opts.quiet || !wasActive
        });
      }
    });
    cur.list.slice().reverse().forEach(function (x) {
      var existing = S.byId('datasets', x.id), rev = entryRev(x);
      // Match the offer against the exact entry we will unpack, even before a storage event.
      var forced = opts.forceId === x.id && (!opts.expectedRev || opts.expectedRev === rev);
      if (!existing) {
        try { register(unpack(x), { fromStorage: true, rev: rev }); added.push(x.id); } catch (e) { }
      } else if (forced) {
        try { register(unpack(x), { fromStorage: true, rev: rev }); updated.push(x.id); } catch (e) { }
        if (dlg && dlg.dataset.ds === x.id && dlg.dataset.rev !== rev && dlg._closeModal) {
          dlg._closeModal(false);
          invalidatedDlg = { id: x.id, title: x.title, rows: x.rows.length, kind: 'updated' };
        }
      } else if (sessionOnly[x.id] && !dirtyUpserts[x.id]) {
        if (seenStoredRev[x.id] !== rev) {
          var old = pendingConflict[x.id];
          if (old) clearConflictUi(x.id, old.title, { quiet: true, rev: old.rev });
          seenStoredRev[x.id] = rev;
          pendingConflict[x.id] = { id: x.id, title: x.title, rev: rev, rows: x.rows.length };
          conflicts.push(pendingConflict[x.id]);
          if (dlg && dlg.dataset.ds === x.id && dlg.dataset.rev !== rev && dlg._closeModal) {
            dlg._closeModal(false);
            invalidatedDlg = { id: x.id, title: x.title, rev: rev, rows: x.rows.length, kind: 'conflict' };
          }
        }
      } else if (persisted[x.id] !== rev && !dirtyUpserts[x.id]) {
        try { register(unpack(x), { fromStorage: true, rev: rev }); updated.push(x.id); } catch (e) { }
        if (dlg && dlg.dataset.ds === x.id && dlg.dataset.rev !== rev && dlg._closeModal) {
          dlg._closeModal(false);
          invalidatedDlg = { id: x.id, title: x.title, rows: x.rows.length, kind: 'updated' };
        }
      } else {
        if (persisted[x.id] === rev) seenStoredRev[x.id] = rev;
        if (dlg && dlg.dataset.ds === x.id && dlg.dataset.rev !== rev && dlg._closeModal) {
          dlg._closeModal(false);
          invalidatedDlg = { id: x.id, title: x.title, rows: x.rows.length, kind: 'updated' };
        }
      }
    });
    if ((added.length || updated.length) && A()) {
      if (A().buildMenu) A().buildMenu();
      if (updated.indexOf(A().st.ds) >= 0) {
        var curDs = A().st.ds, curSt = A().st;
        if (curSt.enc) {
          Object.keys(curSt.enc).forEach(function (k) {
            var okF = String(curSt.enc[k] || '').split(',').filter(function (fn) { return fn && S.fieldOf(curDs, fn); });
            if (okF.length) curSt.enc[k] = okF.join(',');
            else delete curSt.enc[k];
          });
        }
        if (Array.isArray(curSt.filters)) {
          curSt.filters = curSt.filters.filter(function (f) {
            var fn = Array.isArray(f) ? (f.length === 2 ? f[0] : f[1]) : null;
            return !!(fn && S.fieldOf(curDs, fn));
          });
        }
        if (A().paint) A().paint();
      }
    }
    if (clearedConflicts.length) {
      clearedConflicts.forEach(function (item) {
        clearConflictUi(item.id, item.title, { quiet: !!opts.quiet, removedInOtherTab: true, rev: item.rev });
      });
    }
    if ((removed.length || added.length || updated.length || conflicts.length) && !opts.inChooser) {
      var ch = document.getElementById('chooser');
      if (ch && !ch.hidden && A() && A().chooser) A().chooser(true);
    }
    if (invalidatedDlg) {
      var freshCard = (invalidatedDlg.kind === 'updated' || invalidatedDlg.kind === 'conflict') ? chooserCard(invalidatedDlg.id) : null;
      var freshBtn = freshCard ? freshCard.querySelector('.ownforget') : null;
      if (freshBtn && isVisibleControl(freshBtn)) freshBtn.focus();
      else focusSurvivingControl();
      if (A() && A().toast) {
        if (invalidatedDlg.kind === 'conflict') {
          A().toast(invalidatedDlg.title + ' was saved in another tab (' + invalidatedDlg.rows.toLocaleString() + ' rows) while this tab has an unsaved session copy — earlier Forget prompt closed and your session copy was kept.', {
            noUndo: true,
            ms: 8000,
            tag: 'own-conflict:' + invalidatedDlg.id,
            rev: invalidatedDlg.rev || '',
            action: { label: 'Load saved copy', onClick: function () { useSaved(invalidatedDlg.id, invalidatedDlg.rev); } }
          });
        } else {
          var invMsg = invalidatedDlg.kind === 'updated'
            ? (invalidatedDlg.title + ' was replaced in another tab (' + invalidatedDlg.rows.toLocaleString() + ' rows) — earlier Forget prompt closed. Click Forget again to remove the new version.')
            : (invalidatedDlg.title + ' was removed in another tab');
          A().toast(invMsg, { noUndo: true });
        }
      }
    } else if (conflicts.length && !opts.quiet && A() && A().toast) {
      offerSaved(conflicts[0]);
    }
    return !!(clearedConflicts.length || removed.length || added.length || updated.length || conflicts.length || invalidatedDlg);
  }
  function offerSaved(cf) {
    A().toast(cf.title + ' was saved in another tab (' + cf.rows.toLocaleString() + ' rows) while this tab has an unsaved session copy — kept your session copy.', {
      noUndo: true,
      ms: 8000,
      tag: 'own-conflict:' + cf.id,
      rev: cf.rev || '',
      action: { label: 'Load saved copy', onClick: function () { useSaved(cf.id, cf.rev); } }
    });
  }
  function useSaved(id, expectedRev) {
    var before = S.byId('datasets', id), title = before ? before.title : id;
    syncFromStorage({ quiet: true, forceId: id, expectedRev: expectedRev });
    if (pendingConflict[id]) {
      if (A() && A().toast) offerSaved(pendingConflict[id]);
      return false;
    }
    var after = S.byId('datasets', id);
    if (after && persisted[id]) {
      var ch = document.getElementById('chooser');
      if (ch && !ch.hidden && A() && A().chooser) A().chooser(true);
      var nRows = after.n != null ? after.n : (S.D[id] || []).length;
      if (A() && A().toast) A().toast('Loaded saved copy of ' + after.title + ' (' + nRows.toLocaleString() + ' rows).', { noUndo: true });
      return true;
    }
    var prevCf = pendingConflict[id];
    delete pendingConflict[id];
    clearConflictUi(id, title, { quiet: true, rev: prevCf && prevCf.rev });
    if (A() && A().toast) A().toast('No saved copy of ' + title + ' is in browser storage.', { noUndo: true });
    return false;
  }
  function conflictsOf() {
    var out = {};
    Object.keys(pendingConflict).forEach(function (k) { out[k] = Object.assign({}, pendingConflict[k]); });
    return out;
  }
  function forget(id, opts) {
    opts = opts || {};
    var d = S.byId('datasets', id), title = d ? d.title : id;
    if (opts.expectedRev && localRev[id] && localRev[id] !== opts.expectedRev) {
      syncFromStorage({ quiet: true });
      var nd0 = S.byId('datasets', id), n0 = nd0 && nd0.n != null ? nd0.n : null;
      if (A() && A().toast) A().toast(title + ' changed since you opened the Forget prompt — kept the newer version' + (n0 != null ? ' (' + n0.toLocaleString() + ' rows)' : '') + '. Confirm Forget again to remove it.', { noUndo: true });
      return false;
    }
    var removeOp = { type: 'remove', id: id };
    if (opts.expectedPersisted === false) removeOp.expectAbsentInStorage = true;
    else if (opts.expectedRev) removeOp.expectedRev = opts.expectedRev;
    var res = mutateStore(removeOp);
    if (!res.ok) {
      if (res.stale) {
        var wasKnownSaved = !!(opts.expectedPersisted === false && res.actualRev && seenStoredRev[id] === res.actualRev);
        syncFromStorage({ quiet: true, forceId: id });
        var nd = S.byId('datasets', id), nRows = nd && nd.n != null ? nd.n : (res.actualRows != null ? res.actualRows : null);
        if (A() && A().toast) {
          var staleMsg = wasKnownSaved
            ? (title + ' still has an older saved copy in this browser' + (nRows != null ? ' (' + nRows.toLocaleString() + ' rows)' : '') + ' — kept the saved copy and showed it here. Confirm Forget again to remove it.')
            : (title + ' changed since you opened the Forget prompt — kept the newer version' + (nRows != null ? ' (' + nRows.toLocaleString() + ' rows)' : '') + '. Confirm Forget again to remove it.');
          A().toast(staleMsg, { noUndo: true });
        }
        return false;
      }
      if (res.busy) {
        if (A() && A().toast) A().toast('Could not remove ' + title + ' right now — another tab is updating browser storage. Please try again.', { noUndo: true });
        return false;
      }
      if (A() && A().toast) A().toast('Could not remove ' + title + ' from browser storage — your browser blocked the change', { noUndo: true });
      return false;
    }
    var customOk = true;
    try {
      if (localStorage.getItem('suite.custom.' + id) !== null) {
        localStorage.removeItem('suite.custom.' + id);
        if (localStorage.getItem('suite.custom.' + id) !== null) customOk = false;
      }
    } catch (e) { customOk = false; }
    delete persisted[id];
    delete localRev[id];
    delete dirtyUpserts[id];
    delete seenStoredRev[id];
    delete sessionOnly[id];
    var prevCf = pendingConflict[id];
    if (prevCf) { delete pendingConflict[id]; clearConflictUi(id, title, { quiet: true, rev: prevCf.rev }); }
    R.datasets = R.datasets.filter(function (x) { return x.id !== id; });
    R.fields = R.fields.filter(function (f) { return f.dataset !== id; });
    delete S.D[id];
    clearSemCache(id);
    var finalOpts = Object.assign({ title: title }, opts);
    if (!customOk && finalOpts.msg) finalOpts.msg += ' (custom field settings could not be cleared)';
    var paintDone = (A() && A().purgeDataset) ? A().purgeDataset(id, finalOpts) : null;
    if (paintDone && typeof paintDone.then === 'function' && typeof opts.onSettled === 'function') {
      paintDone.then(function () { opts.onSettled(); }, function () { opts.onSettled(); });
    }
    return true;
  }
  function focusablesIn(root) {
    return [].slice.call(root.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')).filter(function (el) {
      if (el.hidden) return false;
      var r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });
  }
  function isVisibleControl(el) {
    if (!el || !el.isConnected || el.disabled || el.hidden || el.inert) return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function focusSurvivingControl() {
    var ch = document.getElementById('chooser');
    var cands = (ch && !ch.hidden)
      ? [document.querySelector('#dsgrid .dscard.cur'), document.querySelector('#dsgrid .dscard'), document.getElementById('chooser-close')]
      : [document.getElementById('dsbtn'), document.querySelector('#pane-fields .dshead'), document.querySelector('#tabs button[aria-selected="true"]'), document.getElementById('rail-toggle'), document.querySelector('#menubar .modeb')];
    for (var i = 0; i < cands.length; i++) {
      if (isVisibleControl(cands[i])) { cands[i].focus(); return cands[i]; }
    }
    return null;
  }
  function confirmForget(d, trigger, onConfirmed) {
    if (!d) return null;
    var old = document.getElementById('forgetdlg'); if (old && old._closeModal) old._closeModal(false); else if (old) old.remove();
    var expectedRev = currentRev(d.id), expectedPersisted = !!persisted[d.id];
    var h = A().h, fs = S.fieldsOf(d.id).length, n = (d.n != null ? d.n : (S.D[d.id] || []).length);
    var ov = h('div', 'dlg', null, document.body);
    ov.id = 'forgetdlg'; ov.dataset.ds = d.id; ov.dataset.rev = expectedRev || '';
    ov.setAttribute('role', 'alertdialog'); ov.setAttribute('aria-modal', 'true');
    ov.setAttribute('aria-labelledby', 'forgetdlg-title'); ov.setAttribute('aria-describedby', 'forgetdlg-desc');
    var box = h('div', 'dbox', null, ov), hd = h('div', 'dhd', null, box);
    var ttl = h('b', null, 'Forget “' + d.title + '” permanently?', hd); ttl.id = 'forgetdlg-title';
    var x = h('button', 'fx', '✕', hd); x.type = 'button'; x.setAttribute('aria-label', 'Close');
    var body = h('div', 'dbody', null, box);
    var desc = h('p', 'qhint', 'This permanently removes ' + n.toLocaleString() + ' rows and ' + fs + ' fields from this browser, and clears any undo steps or dashboard sheets that used it. Your original file on disk is not touched. This cannot be undone.', body);
    desc.id = 'forgetdlg-desc';
    var foot = h('div', 'dfoot', null, box);
    var cancelBtn = h('button', 'dchip owncancel', 'Keep this data', foot); cancelBtn.type = 'button';
    var confirmBtn = h('button', 'dchip ownconfirm', 'Forget permanently', foot); confirmBtn.type = 'button';

    var dimmed = [];
    [].slice.call(document.body.children).forEach(function (el) {
      if (el === ov) return;
      dimmed.push({ el: el, inert: !!el.inert, ariaHidden: el.getAttribute('aria-hidden') });
      el.inert = true;
      el.setAttribute('aria-hidden', 'true');
    });

    var closed = false;
    function onKeyDown(e) {
      if (closed) return;
      if (e.key === 'Escape') {
        e.preventDefault(); e.stopPropagation();
        close(true);
        return;
      }
      if (e.key === 'Tab') {
        var f = focusablesIn(ov);
        if (!f.length) { e.preventDefault(); return; }
        var idx = f.indexOf(document.activeElement);
        e.preventDefault(); e.stopPropagation();
        var next = e.shiftKey
          ? (idx <= 0 ? f[f.length - 1] : f[idx - 1])
          : (idx < 0 || idx >= f.length - 1 ? f[0] : f[idx + 1]);
        next.focus();
        return;
      }
      if (!ov.contains(e.target)) {
        e.preventDefault(); e.stopPropagation();
        cancelBtn.focus();
      }
    }
    function onFocusIn(e) {
      if (closed) return;
      if (!ov.contains(e.target)) {
        e.stopPropagation();
        cancelBtn.focus();
      }
    }
    function close(restoreFocus) {
      if (closed) return;
      closed = true;
      document.removeEventListener('keydown', onKeyDown, true);
      document.removeEventListener('focusin', onFocusIn, true);
      dimmed.forEach(function (m) {
        m.el.inert = (m.el.id === 'toast') ? !m.el.classList.contains('in') : m.inert;
        if (m.ariaHidden === null) m.el.removeAttribute('aria-hidden');
        else m.el.setAttribute('aria-hidden', m.ariaHidden);
      });
      ov.remove();
      if (restoreFocus) {
        if (trigger && isVisibleControl(trigger)) trigger.focus();
        else focusSurvivingControl();
      }
    }
    ov._closeModal = close;

    document.addEventListener('keydown', onKeyDown, true);
    document.addEventListener('focusin', onFocusIn, true);
    cancelBtn.onclick = function () { close(true); };
    x.onclick = function () { close(true); };
    confirmBtn.onclick = function () {
      close(false);
      var ensureFocus = function () {
        if (document.getElementById('forgetdlg')) return;
        if (!document.activeElement || document.activeElement === document.body || !isVisibleControl(document.activeElement)) {
          focusSurvivingControl();
        }
      };
      var ok = forget(d.id, {
        expectedRev: expectedRev,
        expectedPersisted: expectedPersisted,
        msg: 'Forgot ' + d.title + ' — removed from this browser',
        onSettled: ensureFocus
      });
      if (ok && onConfirmed) onConfirmed();
      if (!ok) {
        var freshBtn = document.querySelector('#dsgrid .dscard[data-ds="' + d.id + '"] .ownforget');
        if (freshBtn && isVisibleControl(freshBtn)) freshBtn.focus();
        else if (trigger && isVisibleControl(trigger)) trigger.focus();
        else focusSurvivingControl();
      } else {
        ensureFocus();
      }
    };
    ov.addEventListener('pointerdown', function (e) { if (e.target === ov) close(true); });
    cancelBtn.focus();
    setTimeout(function () { if (!closed && !ov.contains(document.activeElement)) cancelBtn.focus(); }, 20);
    return ov;
  }

  function adoptText(text, name) {
    var title = String(name || 'Pasted table').replace(/\.[a-z0-9]{1,5}$/i, '').replace(/[_]+/g, ' ').trim() || 'My data';
    try {
      syncFromStorage({ quiet: true });
      var t = build(parseText(text, name), title), id = register(t), res = keepResult(id), kept = res.ok && res.kept.indexOf(id) >= 0;
      var tail = kept ? 'Kept in this browser only.' : (res.tooBig && res.tooBig.indexOf(id) >= 0 ? 'Too big to keep after you close this page.' : (res.busy ? 'Another tab was updating browser storage; open for this session only.' : 'Could not keep in browser storage; open for this session only.'));
      A().pickDataset(id);
      A().toast('Opened ' + title + ': ' + t.rows.length.toLocaleString() + ' rows, ' + t.fields.length + ' fields. ' + (t.cut ? t.cut.toLocaleString() + ' rows past the limit were left out. ' : '') + tail);
      var dl = document.getElementById('owndlg'); if (dl) dl.remove();
      return id;
    } catch (e) { A().toast('Could not read ' + (name || 'that table') + ': ' + e.message); return null; }
  }
  function adoptFile(file) { return file.text().then(function (t) { return adoptText(t, file.name); }, function () { A().toast('Could not read ' + file.name); }); }

  /* ---- the chooser card ---- */
  function dialog() {
    var old = document.getElementById('owndlg'); if (old) old.remove();
    var h = A().h, ov = h('div', 'dlg', null, document.body); ov.id = 'owndlg'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Open your own data');
    var box = h('div', 'dbox', null, ov), hd = h('div', 'dhd', null, box); h('b', null, 'Open your own data', hd); var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Close');
    var body = h('div', 'dbody', null, box); h('p', 'qhint', 'A .csv, .tsv or .json file. You can also drop one anywhere on this page. It is read here, in your browser, and kept here. Nothing is sent anywhere.', body);
    var file = h('input', 'ownfile', null, body); file.type = 'file'; file.accept = '.csv,.tsv,.txt,.json,text/csv,application/json'; file.multiple = true; file.setAttribute('aria-label', 'Choose a file');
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
    h('b', null, '+ Open your own data…', t); h('p', null, 'A .csv, .tsv or .json file, or a pasted table. It stays in this browser.', t); t.onclick = function () { A().chooser(false); dialog(); };
    [].slice.call(grid.querySelectorAll('.dscard[data-ds]')).forEach(function (c) {
      var d = S.byId('datasets', c.dataset.ds); if (!d || !d.own) return;
      if (pendingConflict[d.id]) {
        var offeredRev = pendingConflict[d.id].rev;
        var us = h('span', 'ownusesaved', 'Load saved copy (' + pendingConflict[d.id].rows.toLocaleString() + ' rows)', c);
        us.setAttribute('role', 'button'); us.tabIndex = 0; us.title = 'Replace this session-only copy with the newer version saved in another tab';
        var useGo = function (e) { e.stopPropagation(); e.preventDefault(); useSaved(d.id, offeredRev); };
        us.onclick = useGo; us.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') useGo(e); };
      }
      var f = h('span', 'ownforget', 'Forget this data', c); f.setAttribute('role', 'button'); f.tabIndex = 0; f.title = 'Permanently remove from this browser (asks first)';
      var go = function (e) { e.stopPropagation(); e.preventDefault(); confirmForget(d, f, function () { A().chooser(true); }); };
      f.onclick = go; f.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') go(e); };
    });
  }

  /* ---- dropping and pasting anywhere ---- */
  var veil = null;
  function hasFiles(e) { return e.dataTransfer && [].slice.call(e.dataTransfer.types || []).indexOf('Files') >= 0; }
  document.addEventListener('dragover', function (e) { if (!hasFiles(e)) return; e.preventDefault(); if (!veil) { veil = document.createElement('div'); veil.id = 'owndrop'; veil.textContent = 'Drop your file to open it (.csv, .tsv, .json)'; document.body.appendChild(veil); } });
  function unveil() { if (veil) { veil.remove(); veil = null; } }
  document.addEventListener('dragleave', function (e) { if (!e.relatedTarget) unveil(); });
  document.addEventListener('drop', function (e) { if (!hasFiles(e)) return; e.preventDefault(); unveil(); [].slice.call(e.dataTransfer.files).forEach(adoptFile); });
  document.addEventListener('paste', function (e) {
    var tg = e.target || {}; if (/INPUT|TEXTAREA|SELECT/.test(tg.tagName) || tg.isContentEditable) return;
    var t = e.clipboardData && e.clipboardData.getData('text'); if (t && /\n/.test(t.trim()) && /[,\t;|]/.test(t)) { e.preventDefault(); adoptText(t, 'Pasted table'); }
  });

  load();
  window.addEventListener('storage', function (e) { if (e.key === null || e.key === KEY) syncFromStorage({ fromEvent: true }); });
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') syncFromStorage({ quiet: true }); });
  window.addEventListener('focus', function () { syncFromStorage({ quiet: true }); });
  var go = function () {   /* behaviors (rows/behaviors.csv: owndata, ownforget) */
    var DO = AC().DO, W = AC().WHEN;
    DO.owndata = function () { dialog(); };
    DO.ownforget = function () { var id = A().st.ds, d = S.byId('datasets', id); if (!d || !d.own) return; confirmForget(d, document.activeElement, null); };
    W.isown = function () { var d = S.byId('datasets', A().st.ds); return !!(d && d.own); };
  };
  window.addEventListener('load', go);
  window.SUITE_OWN = { parse: parseText, build: build, register: register, adoptText: adoptText, adoptFile: adoptFile, dialog: dialog, chooser: chooser, forget: forget, confirmForget: confirmForget, keep: keep, sync: syncFromStorage, useSaved: useSaved, conflicts: conflictsOf };
})();
