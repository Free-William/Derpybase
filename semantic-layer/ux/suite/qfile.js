/* Query a file before it loads (OS04, judged round). The bundled datasets are already in the page; a file of your own does
   not have to be. Only the first rules.csv qfile_peek bytes are read to learn its columns (and a sample, to guess their
   kinds); you pick the result objects and the query filters; Run then streams the file in chunks and keeps only the rows
   that pass and the columns you picked. The rest never enter the suite: not the view, not the store, not localStorage.
   The header-only first read is from Codex on BEAST, PR 398 (local-query.js); the streaming, the filters and the hand-off
   to your own data (owndata.js) are this suite's. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, R = S.R, h = A.h, DO = AC.DO;
  var rule = function (k, d) { var r = (R.rules || []).filter(function (x) { return x.rule === k; })[0]; return r ? r.value : d; };
  var OPS = [['=', 'is'], ['!=', 'is not'], ['~', 'contains'], ['>=', 'at least'], ['<=', 'at most']];

  /* a CSV reader that takes the text in pieces: cells and rows come out as they complete, quotes may span pieces */
  function reader(delim, onRow) {
    var row = [], cell = '', q = false, pend = false, first = true;
    function end() { row.push(cell); cell = ''; if (row.length > 1 || row[0] !== '') onRow(row); row = []; }
    return {
      push: function (t) {
        var i = 0; if (first && t.charCodeAt(0) === 0xFEFF) i = 1; first = false;
        for (; i < t.length; i++) {
          var c = t[i];
          if (pend) { pend = false; if (c === '"') { cell += '"'; continue; } q = false; }
          if (q) { if (c === '"') pend = true; else cell += c; continue; }
          if (c === '"' && cell === '') q = true;
          else if (c === delim) { row.push(cell); cell = ''; }
          else if (c === '\n') end();
          else if (c !== '\r') cell += c;
        }
      },
      done: function () { if (pend) { pend = false; q = false; } if (cell !== '' || row.length) end(); }
    };
  }
  function delimOf(line) { var c = { '\t': 0, ',': 0, ';': 0, '|': 0 }, q = false, best = ','; for (var i = 0; i < line.length; i++) { var ch = line[i]; if (ch === '"') q = !q; else if (!q && ch in c) c[ch]++; } var n = 0; Object.keys(c).forEach(function (d) { if (c[d] > n) { n = c[d]; best = d; } }); return best; }
  function numv(s) { var x = parseFloat(String(s).replace(/[$£€,%\s]/g, '')); return isFinite(x) ? x : null; }
  function test(f, raw) {
    var v = raw == null ? '' : String(raw).trim(), x = String(f.v).trim();
    if (f.op === '=') return v.toLowerCase() === x.toLowerCase();
    if (f.op === '!=') return v.toLowerCase() !== x.toLowerCase();
    if (f.op === '~') return v.toLowerCase().indexOf(x.toLowerCase()) >= 0;
    var a = numv(v), b = numv(x); if (a === null || b === null) return false; return f.op === '>=' ? a >= b : a <= b;
  }

  /* peek: the header and a sample from the first bytes only */
  function peek(file) {
    var cap = +rule('qfile_peek', 65536);
    return file.slice(0, cap).text().then(function (t) {
      var whole = file.size <= cap, cut = whole ? t : t.slice(0, Math.max(t.lastIndexOf('\n'), 0)), d = delimOf(t.split(/\r?\n/)[0] || ''), grid = [];
      var r = reader(d, function (row) { grid.push(row); }); r.push(cut); if (whole) r.done();
      if (!grid.length || !grid[0].length) throw new Error('no header row in the first ' + Math.round(cap / 1024) + ' KB');
      var head = grid[0].map(function (x) { return String(x).trim(); });
      if (head.some(function (x) { return !x; }) || new Set(head).size !== head.length) throw new Error('the columns need distinct, non-empty names');
      var kinds = {}; try { var b = SUITE_OWN.build(grid.length > 1 ? grid : grid.concat([head.map(function () { return ''; })]), 'peek'); b.fields.forEach(function (f) { kinds[f.source_field] = f.kind; }); } catch (e) { }
      return { delim: d, head: head, sample: grid.length - 1, kinds: kinds, peeked: Math.min(cap, file.size), whole: whole };
    });
  }

  /* run: stream every chunk, keep the passing rows' picked cells only */
  function run(file, P, pick, filters, countOnly) {
    var idx = pick.map(function (c) { return P.head.indexOf(c); }), fi = filters.map(function (f) { return Object.assign({ i: P.head.indexOf(f.c) }, f); });
    var kept = [], matched = 0, seen = 0, header = true, bad = 0, max = +rule('own_rows_max', 100000);
    var rd = reader(P.delim, function (row) {
      if (header) { header = false; return; }
      seen++; if (row.length !== P.head.length) { bad++; return; }
      if (!fi.every(function (f) { return test(f, row[f.i]); })) return;
      matched++;
      if (!countOnly && kept.length < max) kept.push(idx.map(function (i) { return row[i]; }));
    });
    var dec = new TextDecoder(), rdr = file.stream().getReader();
    function step() { return rdr.read().then(function (x) { if (x.done) { rd.push(dec.decode()); rd.done(); return; } rd.push(dec.decode(x.value, { stream: true })); return step(); }); }
    return step().then(function () { return { grid: [pick].concat(kept), seen: seen, kept: Math.min(matched, max), bad: bad, cut: Math.max(0, matched - max) }; });
  }

  DO.qfile = function () {
    var cc = AC.card('Query a file before it loads', 'Pick a .csv or .tsv file. First we read ' + Math.round(+rule('qfile_peek', 65536) / 1024) + ' KB to learn the columns. Check impact scans the file without loading it. Run reads it again and loads the selected columns from matching rows.');
    var inp = h('input', 'qfin', null, cc); inp.type = 'file'; inp.accept = '.csv,.tsv,.txt,text/csv'; inp.setAttribute('aria-label', 'A file to query');
    var host = h('div', 'qfhost', null, cc);
    inp.onchange = function () {
      var f = inp.files && inp.files[0];
      host.innerHTML = '';
      if (f) open(f, h('div', null, null, host));
    };
    setTimeout(function () { inp.focus(); }, 30);
  };
  function open(file, host) {
    host.innerHTML = ''; h('p', 'hint', 'Reading the header of ' + file.name + '…', host);
    return peek(file).then(function (P) {
      host.innerHTML = '';
      var info = h('p', 'hint qfinfo', file.name + ': ' + (file.size / 1024).toFixed(0) + ' KB. Read so far: the first ' + (P.peeked / 1024).toFixed(0) + ' KB (' + P.head.length + ' columns, ' + P.sample + ' sample rows read to guess kinds, then dropped). Nothing is loaded yet.', host);
      var s1 = h('section', 'fsec', null, host); h('h4', null, 'Result objects', s1); var fnd = h('input', 'qtext qffind', null, s1); fnd.type = 'search'; fnd.placeholder = 'Find a column'; fnd.setAttribute('aria-label', 'Find a column');
      var list = h('div', 'qlist big qfcols', null, s1), boxes = P.head.map(function (c) { var l = h('label', null, null, list), i = document.createElement('input'); i.type = 'checkbox'; i.value = c; l.appendChild(i); h('span', null, c, l); h('small', null, P.kinds[c] || '', l); return i; });
      fnd.oninput = function () { boxes.forEach(function (b) { b.parentNode.hidden = fnd.value && b.value.toLowerCase().indexOf(fnd.value.toLowerCase()) < 0; }); }; fnd.addEventListener('keydown', function (e) { e.stopPropagation(); });
      var s2 = h('section', 'fsec', null, host); h('h4', null, 'Query filters', s2); var rowsF = h('div', null, null, s2), F = [];
      function addF() {
        var r = h('div', 'drow qfrow', null, rowsF), c = h('select', 'qfc', null, r), o = h('select', 'qfo', null, r), v = h('input', 'qfv', null, r); v.placeholder = 'value'; v.addEventListener('keydown', function (e) { e.stopPropagation(); });
        P.head.forEach(function (x) { var op = document.createElement('option'); op.value = x; op.textContent = x; c.appendChild(op); }); OPS.forEach(function (x) { var op = document.createElement('option'); op.value = x[0]; op.textContent = x[1]; o.appendChild(op); });
        var x = h('button', 'fx', '✕', r); x.setAttribute('aria-label', 'Take this filter away'); var it = { c: c, o: o, v: v }; F.push(it); x.onclick = function () { F.splice(F.indexOf(it), 1); r.remove(); };
      }
      var af = h('button', 'dchip qfadd', '+ Add a query filter', s2); af.onclick = addF;
      var s4 = h('section', 'fsec qrun', null, host), check = h('button', 'dchip qfcheck', 'Check impact', s4), go = h('button', 'dchip on qfrun', 'Run: load only what passes', s4), out = h('p', 'hint qfout', '', s4);
      out.setAttribute('role', 'status');
      var revision = 0;
      function invalidate() { revision++; out.textContent = ''; }
      list.addEventListener('change', invalidate);
      s2.addEventListener('input', invalidate);
      s2.addEventListener('click', function (e) { if (e.target.tagName === 'BUTTON') invalidate(); });
      check.onclick = function () { execute(true); };
      go.onclick = function () { execute(false); };
      function execute(preview) {
        var start = revision;
        var pick = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; }); if (!pick.length) { out.textContent = 'Pick at least one result object.'; return; }
        var fl = F.filter(function (f) { return f.v.value !== ''; }).map(function (f) { return { c: f.c.value, op: f.o.value, v: f.v.value }; });
        out.textContent = 'Reading ' + file.name + ' in pieces…'; check.disabled = go.disabled = true;
        run(file, P, pick, fl, preview).then(function (res) {
          check.disabled = go.disabled = false;
          if (!out.isConnected || start !== revision) {
            out.textContent = 'Query changed. Run or check again.';
            return;
          }
          if (preview) {
            out.textContent = 'Preview only · ' + res.seen.toLocaleString() + ' → ' + res.kept.toLocaleString() + ' rows · ' +
              P.head.length + ' → ' + pick.length + ' columns.' +
              (res.bad ? ' Wrong cell count in ' + res.bad.toLocaleString() + ' rows.' : '') +
              (res.cut ? ' Row limit excludes ' + res.cut.toLocaleString() + ' more matches.' : '');
            return;
          }
          if (!res.kept) { out.textContent = 'No rows pass: ' + res.seen.toLocaleString() + ' rows read, none kept. Nothing was loaded.'; return; }
          var title = file.name.replace(/\.[a-z0-9]{1,5}$/i, '').replace(/[_]+/g, ' ').trim() + ' (query)', t = SUITE_OWN.build(res.grid, title), id = SUITE_OWN.register(t); SUITE_OWN.keep();
          var msg = 'Loaded ' + res.kept.toLocaleString() + ' of ' + res.seen.toLocaleString() + ' rows and ' + pick.length + ' of ' + P.head.length + ' columns; the other ' + (res.seen - res.kept).toLocaleString() + ' rows and ' + (P.head.length - pick.length) + ' columns never entered the suite' + (res.bad ? ' (' + res.bad + ' rows with the wrong number of cells skipped)' : '') + '.';
          S.byId('datasets', id).qfile = { file: file.name, seen: res.seen, kept: res.kept, cols: pick.length, of: P.head.length, filters: fl };
          if (res.cut) msg += ' Row limit excludes ' + res.cut.toLocaleString() + ' more matches.';
          A.pickDataset(id); A.toast(msg);
        }, function (e) { check.disabled = go.disabled = false; out.textContent = 'Could not read ' + file.name + ': ' + e.message; });
      };
    }, function (e) { host.innerHTML = ''; h('p', 'hint', 'Could not use ' + file.name + ': ' + e.message, host); });
  }
  window.SUITE_QFILE = { reader: reader, peek: peek, run: run, open: open };
})();
