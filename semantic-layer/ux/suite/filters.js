/* Filters (VW01, VW02, VW11, OS04's query filters): every kind of filter is one array in st.filters, applied by one
   function, drawn as one kind of card, and acted on through the one universal list (rows/behaviors.csv, holder
   shape:filter / shape:quick). Kinds:
     [f, v]                 keep one value (suite.js does this itself)
     ['!', f, v]            leave one value out
     ['in', f, [v...]]      keep these values        ['nin', f, [v...]]   leave these out
     ['range', f, lo, hi]   between (numbers, years, dates as text)
     ['wild', f, 'Ch*']     wildcard match (* and ?)
     ['topn', f, n, m, 'top'|'bottom', per]   the n values of f with the biggest (smallest) total of m; with per, n in each value of per (JD-VW11)
     ['cond', f, m, op, x]  values of f whose total of m is >=, <=, = x
     ['rid', '', [i...]]    these rows of the dataset (marks picked by rectangle or lasso that stand for no value)
     ['grp', f, name, [v...]]   a group: those values of f become one value called name (a transform, listed with the filters)
   Quick filters (st.ext.qf: [{f, k}], kinds in rows/quickfilters.csv) are controls beside the view that set these same filters.
   Every card shows a tiny graph of the field's values with the kept ones lit (the little graphs on UX elements). */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN;
  var NS = 'http://www.w3.org/2000/svg', $ = function (q) { return document.querySelector(q); };
  var X = function () { st.ext = st.ext || {}; st.ext.qf = st.ext.qf || []; return st.ext; };
  var field = function (f) { return S.fieldOf(st.ds, f) || { label: f, kind: '', field: f }; };
  var flabel = function (f) { return F.label(field(f)); };
  var DIMS = ['dim', 'label', 'level', 'from', 'to'];
  var isDim = function (f) { return DIMS.indexOf(field(f).kind) >= 0; };
  var cmp = function (a, b) { return typeof a === 'number' && typeof b === 'number' ? a - b : String(a) < String(b) ? -1 : String(a) > String(b) ? 1 : 0; };
  var fmt = S.fmt;
  var KINDS = { key: 1, '!': 1, 'in': 1, 'nin': 1, range: 1, wild: 1, topn: 1, cond: 1, rid: 1, grp: 1 };
  var fieldOfFilter = function (o) { return KINDS[o[0]] ? o[1] : o[0]; };
  var kindOf = function (o) { return KINDS[o[0]] ? o[0] : 'eq'; };

  /* ---- how a filter reads, and what it lets through ---- */
  /* R7-01: each value's total of m the way the view adds m up (its own aggregation, or an aggregate calculation worked out over the
     value's rows), never the row-level column added up */
  function totals(rows, f, m) {
    var g = S.kit.dict(); S.kit.agg(rows, [f], m, S.aggOf(st.ds, m)).forEach(function (t) { if (!t.empty) g[t.key[0]] = t.v; });
    return g;
  }
  function wildRe(p) { return new RegExp('^' + String(p).replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.') + '$', 'i'); }
  /* the test on one value of the filter's field; set-level kinds look at the rows first */
  function valueTest(o, rows) {
    var k = kindOf(o);
    if (k === 'eq') return function (v) { return v === o[1]; };
    if (k === '!') return function (v) { return v !== o[2]; };
    if (k === 'in') return function (v) { return o[2].indexOf(v) >= 0; };
    if (k === 'key') { var ks = S.kit.dict(); o[3].forEach(function (x) { ks[x] = 1; }); return function (v) { return !!ks[v]; }; }   /* keysets.js: a key flag semi-joined on its key */
    if (k === 'nin') return function (v) { return o[2].indexOf(v) < 0; };
    if (k === 'range') { var numB = S.kit.isNum(o[2]) && S.kit.isNum(o[3]); return function (v) { if (numB) return S.kit.isNum(v) && v >= o[2] && v <= o[3]; return v != null && v !== '' && cmp(v, o[2]) >= 0 && cmp(v, o[3]) <= 0; }; }
    if (k === 'wild') { var re = wildRe(o[2]); return function (v) { return re.test(String(v)); }; }
    if (k === 'topn') { var g = totals(rows, o[1], o[3]), ks = Object.keys(g).sort(function (a, b) { return o[4] === 'bottom' ? g[a] - g[b] : g[b] - g[a]; }).slice(0, +o[2]), set = S.kit.dict(); ks.forEach(function (x) { set[x] = 1; }); return function (v) { return !!set[v]; }; }
    if (k === 'cond') { var t = totals(rows, o[1], o[2]), x = +o[4]; return function (v) { if (!(v in t)) return false; var s = t[v]; return o[3] === '>=' ? s >= x : o[3] === '<=' ? s <= x : s === x; }; }
    if (k === 'grp') return function (v) { return true; };
    return function () { return true; };
  }
  /* JD-VW11: Top N per group: the ranking runs inside each value of the per field, so Top 1 country by population per region keeps one in each region */
  function rowTest(o, rows) {
    if (o[0] !== 'topn' || !o[5]) { var t = valueTest(o, rows); return function (r) { return t(r[o[1]]); }; }
    var by = S.kit.dict(), keep = S.kit.dict(); rows.forEach(function (r) { (by[r[o[5]]] = by[r[o[5]]] || []).push(r); });
    Object.keys(by).forEach(function (g) { var t = valueTest(o, by[g]); by[g].forEach(function (r) { if (t(r[o[1]])) keep[g + '\u0001' + r[o[1]]] = 1; }); });
    return function (r) { return !!keep[r[o[5]] + '\u0001' + r[o[1]]]; };
  }
  /* R7-06: scope says which rows the view shows (its one-value filters and the year it holds): Top N and conditions rank inside them,
     as Tableau ranks after dimension filters, so "Top 2 in each region" are the top two of the year on screen, not of every year added up */
  function apply(rows, outs, scope) {
    var cur = rows, rowLevel = outs.filter(function (o) { return ['topn', 'cond', 'grp'].indexOf(o[0]) < 0; });
    rowLevel.forEach(function (o) {
      if (o[0] === 'key' && !S.fieldOf(st.ds, o[1])) return;   /* a flag whose key this table lacks doesn't reach it */
      if (o[0] === 'rid') { var set = S.kit.dict(); o[2].forEach(function (i) { set[i] = 1; }); cur = cur.filter(function (r) { return set[rows.indexOf(r)]; }); return; }
      var t = valueTest(o, cur), f = fieldOfFilter(o); cur = cur.filter(function (r) { return t(r[f]); });
    });
    outs.filter(function (o) { return o[0] === 'topn' || o[0] === 'cond'; }).forEach(function (o) { var t = rowTest(o, scope ? cur.filter(scope) : cur); cur = cur.filter(t); });
    outs.filter(function (o) { return o[0] === 'grp'; }).forEach(function (o) {
      cur = cur.map(function (r) { if (o[3].indexOf(r[o[1]]) < 0) return r; var q = Object.assign({}, r); q[o[1]] = o[2]; return q; });
    });
    return cur;
  }
  function allDistinct(f) { var o = S.kit.dict(); S.D[st.ds].forEach(function (r) { o[r[f]] = 1; }); return Object.keys(o).length; }
  function label(o) {
    var k = kindOf(o), f = fieldOfFilter(o), nm = f ? flabel(f) : '';
    if (k === 'eq') return nm + ': ' + o[1];
    if (k === '!') return nm + ': not ' + o[2];
    if (k === 'in') return nm + ': ' + o[2].length + ' of ' + allDistinct(f) + ' kept';
    if (k === 'key') return 'Key flag: ' + o[4] + ' (' + o[3].length + ' ' + (o[3].length === 1 ? nm.toLowerCase() : nm.toLowerCase().replace(/[^aeiou]y$/, function (m) { return m[0] + 'ie'; }) + 's') + ')';
    if (k === 'nin') return nm + ': ' + o[2].length + ' left out';
    if (k === 'range') return nm + ': ' + fmt(o[2]) + ' to ' + fmt(o[3]);
    if (k === 'wild') return nm + ' matches ' + o[2];
    if (k === 'topn') return (o[4] === 'bottom' ? 'Bottom ' : 'Top ') + o[2] + ' ' + nm + ' by ' + flabel(o[3]) + (o[5] ? ' in each ' + flabel(o[5]) : '');
    if (k === 'cond') return nm + ' where ' + flabel(o[2]) + ' ' + o[3] + ' ' + fmt(+o[4]);
    if (k === 'rid') return o[2].length + ' picked row' + (o[2].length === 1 ? '' : 's');
    if (k === 'grp') return nm + ': ' + o[2] + ' (' + o[3].length + ' grouped)';
    return String(o);
  }
  function rowsLeft(extra) { var fl = st.filters.concat(extra || []); return apply(S.D[st.ds], fl).length; }

  /* ---- the tiny graph on every filter card: the field's values, the kept ones lit ---- */
  var cache = S.kit.dict();
  function valuesOf(f) {
    var rows = S.D[st.ds] || [], key = (S.rev || 0) + ':' + S.R.datasets.length + ':' + rows.length + ':' + st.ds + ':' + f;
    if (cache[key] && cache[key].rows === rows) return cache[key].d;
    var fk = field(f).kind, num = fk === 'measure' || fk === 'geo' || rows.some(function (r) { return S.kit.isNum(r[f]); }), d;
    if (num) {
      var vs = rows.map(function (r) { return r[f]; }).filter(S.kit.isNum), bins = [];
      if (!vs.length) { d = { num: true, bins: [{ n: 0, mid: 0 }], lo: 0, hi: 0, empty: true }; }
      else {
        var mm = S.kit.minmax(vs), lo = mm[0], hi = mm[1];
        for (var i = 0; i < 20; i++) bins.push({ n: 0, mid: lo + (hi - lo) * (i + .5) / 20 });
        vs.forEach(function (v) { bins[Math.max(0, Math.min(19, Math.floor(20 * (v - lo) / ((hi - lo) || 1))))].n++; });
        d = { num: true, bins: bins, lo: lo, hi: hi };
      }
    } else {
      var c = S.kit.dict(); rows.forEach(function (r) { c[r[f]] = (c[r[f]] || 0) + 1; });
      var ks = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; }), raw = S.kit.dict(); rows.forEach(function (r) { raw[String(r[f])] = r[f]; });
      d = { num: false, bins: ks.slice(0, 14).map(function (k) { return { n: c[k], mid: raw[k], name: k }; }), distinct: ks.length };
    }
    cache[key] = { rows: rows, d: d };
    return d;
  }
  function graph(f, test, w, hh) {
    w = w || 92; hh = hh || 22;
    var d = valuesOf(f), s = document.createElementNS(NS, 'svg'), mx = Math.max.apply(null, d.bins.map(function (b) { return b.n; })) || 1, bw = w / d.bins.length;
    s.setAttribute('viewBox', '0 0 ' + w + ' ' + hh); s.setAttribute('width', w); s.setAttribute('height', hh); s.setAttribute('class', 'vgraph'); s.setAttribute('aria-hidden', 'true');
    d.bins.forEach(function (b, i) {
      var r = document.createElementNS(NS, 'rect'), bh = Math.max(1.5, (hh - 2) * b.n / mx); r.setAttribute('x', i * bw + .4); r.setAttribute('y', hh - bh); r.setAttribute('width', Math.max(.8, bw - .8)); r.setAttribute('height', bh);
      r.setAttribute('class', !test || test(b.mid) ? 'on' : 'off'); s.appendChild(r);
    });
    var t = document.createElementNS(NS, 'title'); t.textContent = field(f).label + ': ' + (d.num ? fmt(d.lo) + ' to ' + fmt(d.hi) : d.distinct + ' values') + '. Lit bars are kept.'; s.appendChild(t);
    return s;
  }
  function graphFor(o) { var f = fieldOfFilter(o); if (!f || o[0] === 'rid') return null; var t = valueTest(o, S.D[st.ds]); return graph(f, o[0] === 'grp' ? null : t); }

  /* ---- the filter cards above the view ---- */
  function card(o, i, opts) {
    opts = opts || {}; var list = opts.list || st.filters;
    var c = h('div', 'fcard k-' + kindOf(o), null, null); c.tabIndex = 0; c.setAttribute('role', 'button'); c.dataset.kind = kindOf(o); c.dataset.i = i;
    var g = graphFor(o); if (g) c.appendChild(g);
    var t = h('span', 'fl', label(o), c); t.title = 'A filter: right-click or press Enter for everything you can do with it';
    var x = h('button', 'fx', '✕', c); x.setAttribute('aria-label', 'Remove this filter'); x.onclick = function (e) { e.stopPropagation(); A.push(); list.splice(i, 1); A.paint(); };
    var ctx = { fi: i, list: list, filter: o, field: fieldOfFilter(o) || undefined, data: fieldOfFilter(o) ? [fieldOfFilter(o)] : [], title: 'A filter · ' + label(o) };
    var openMenu = function (e) { e.preventDefault(); e.stopPropagation(); var r = c.getBoundingClientRect(); AC.open('filter', ctx, e.clientX || r.left + 10, e.clientY || r.bottom); };
    c.addEventListener('contextmenu', openMenu); c.addEventListener('click', openMenu);
    c.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); var r = c.getBoundingClientRect(); AC.open('filter', ctx, r.left, r.bottom); } if (e.key === 'Delete') { A.push(); list.splice(i, 1); A.paint(); } });
    c.addEventListener('pointerenter', function () { AC.point('filter', ctx); }); c.addEventListener('focus', function () { AC.point('filter', ctx); });
    return c;
  }
  function renderCards() {
    var fb = $('#filters');   /* keep the semantic layer's chips (role, model filters, from semantic.js); redraw only the filter cards */
    [].slice.call(fb.children).forEach(function (n) { if (!/\b(smfchip|srolechip|suserchip)\b/.test(n.className)) n.remove(); });
    st.filters.forEach(function (o, i) { fb.appendChild(card(o, i)); });
    if (st.filters.length) { var n = rowsLeft(), tot = S.D[st.ds].length, ct = h('span', 'fcount', n.toLocaleString() + ' of ' + tot.toLocaleString() + ' rows', fb); ct.title = 'Rows left after every filter'; }
  }

  /* ---- setting a filter (one per field and kind) ---- */
  function setFilter(o, quiet) {
    if (!quiet) A.push();
    var k = kindOf(o), f = fieldOfFilter(o);
    st.filters = st.filters.filter(function (x) { return !(kindOf(x) === k && fieldOfFilter(x) === f && k !== 'rid' && k !== 'grp' && k !== '!'); });
    if (o) st.filters.push(o); A.paint();
  }
  function dropFilter(kind, f) { var n = st.filters.length; st.filters = st.filters.filter(function (x) { return !(kindOf(x) === kind && fieldOfFilter(x) === f); }); return n !== st.filters.length; }
  function current(kind, f) { return st.filters.filter(function (x) { return kindOf(x) === kind && fieldOfFilter(x) === f; })[0]; }

  /* ---- quick filters: controls beside the view; the field's own chip (with its little graph) heads each ---- */
  var qsig = '';
  function qrow(id) { return R.quickfilters.filter(function (q) { return q.id === id; })[0]; }
  function distinctVals(f) { var c = S.kit.dict(), raw = S.kit.dict(); S.D[st.ds].forEach(function (r) { c[r[f]] = (c[r[f]] || 0) + 1; raw[String(r[f])] = r[f]; }); return Object.keys(c).sort(function (a, b) { return c[b] - c[a]; }).map(function (k) { return { v: raw[k], n: c[k] }; }); }
  function refreshQ() {
    [].slice.call(document.querySelectorAll('#qfs .qcard')).forEach(function (q) {
      var f = q.dataset.f, k = q.dataset.k, slot = q.querySelector('.qgraph'), fl = current(R.quickfilters.filter(function (x) { return x.id === k; })[0].filter, f);
      slot.innerHTML = ''; slot.appendChild(graph(f, fl ? valueTest(fl, S.D[st.ds]) : null, 150, 30));
      var cap = q.querySelector('.qcap'); if (cap) cap.textContent = fl ? label(fl) : 'everything kept';
    });
  }
  function buildQuick() {
    var box = $('#qfs'), qf = X().qf.filter(function (q) { return S.fieldOf(st.ds, q.f); }), sig = st.ds + JSON.stringify(qf);
    box.hidden = !qf.length; document.body.dataset.qf = qf.length ? '1' : '0';
    if (sig === qsig) { refreshQ(); return; }
    qsig = sig; box.innerHTML = '';
    qf.forEach(function (q) {
      var row = qrow(q.k), f = field(q.f), c = h('section', 'qcard q-' + q.k, null, box); c.dataset.f = q.f; c.dataset.k = q.k; c.tabIndex = 0;
      var hd = h('header', null, null, c); hd.appendChild(F.chip(f, { compact: true })); h('span', 'qk', row.label, hd);
      var x = h('button', 'fx', '✕', hd); x.setAttribute('aria-label', 'Take this quick filter away'); x.onclick = function () { A.push(); X().qf = X().qf.filter(function (z) { return z !== q && !(z.f === q.f && z.k === q.k); }); dropFilter(row.filter, q.f); A.paint(); };
      h('div', 'qgraph', null, c); h('small', 'qcap', '', c);
      var ctrl = h('div', 'qctl', null, c); CONTROL[q.k](ctrl, q.f);
      var ctx = { field: q.f, data: [q.f], quick: q, title: 'A quick filter · ' + f.label };
      c.addEventListener('contextmenu', function (e) { e.preventDefault(); AC.open('quick', ctx, e.clientX, e.clientY); });
      c.addEventListener('pointerenter', function () { AC.point('quick', ctx); }); c.addEventListener('focus', function () { AC.point('quick', ctx); });
      c.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target === c) { var r = c.getBoundingClientRect(); AC.open('quick', ctx, r.left, r.bottom); } });
    });
    refreshQ();
  }
  var CONTROL = {
    list: function (ctrl, f) {
      var vs = distinctVals(f).slice(0, 40), cur = current('in', f), box = h('div', 'qlist', null, ctrl);
      vs.forEach(function (o) { var l = h('label', null, null, box), i = document.createElement('input'); i.type = 'checkbox'; i.checked = !cur || cur[2].indexOf(o.v) >= 0; l.appendChild(i); h('span', null, String(o.v), l); h('small', null, o.n, l);
        i.onchange = function () { var keep = vs.filter(function (_, j) { return box.querySelectorAll('input')[j].checked; }).map(function (z) { return z.v; }); if (keep.length === vs.length) { A.push(); dropFilter('in', f); A.paint(); } else setFilter(['in', f, keep]); }; });
      var bar = h('div', 'qbtns', null, ctrl); var all = h('button', 'dchip', 'All', bar), none = h('button', 'dchip', 'None', bar);
      all.onclick = function () { box.querySelectorAll('input').forEach(function (i) { i.checked = true; }); A.push(); dropFilter('in', f); A.paint(); };
      none.onclick = function () { box.querySelectorAll('input').forEach(function (i) { i.checked = false; }); setFilter(['in', f, []]); };
    },
    range: function (ctrl, f) {
      var d = valuesOf(f), cur = current('range', f), lo = h('input', null, null, ctrl), hi = h('input', null, null, ctrl), out = h('output', null, '', ctrl), step = (d.hi - d.lo) / 200 || 1;
      [lo, hi].forEach(function (i, n) { i.type = 'range'; i.min = d.lo; i.max = d.hi; i.step = step; i.value = cur ? cur[2 + n] : n ? d.hi : d.lo; i.setAttribute('aria-label', (n ? 'Highest ' : 'Lowest ') + field(f).label); });
      function go(commit) { var a = Math.min(+lo.value, +hi.value), b = Math.max(+lo.value, +hi.value); out.textContent = fmt(a) + ' to ' + fmt(b); if (a <= d.lo && b >= d.hi) { if (dropFilter('range', f)) { if (commit) A.push(); A.paint(); } return; } if (commit) A.push(); setFilter(['range', f, a, b], true); }
      lo.oninput = hi.oninput = function () { go(false); }; lo.onchange = hi.onchange = function () { go(false); }; out.textContent = cur ? fmt(cur[2]) + ' to ' + fmt(cur[3]) : fmt(d.lo) + ' to ' + fmt(d.hi);
      lo.addEventListener('pointerdown', function () { A.push(); }); hi.addEventListener('pointerdown', function () { A.push(); });
    },
    date: function (ctrl, f) {
      var ts = S.times(S.D[st.ds], f), cur = current('range', f), a = h('select', null, null, ctrl), b = h('select', null, null, ctrl);
      [a, b].forEach(function (sel, n) { sel.setAttribute('aria-label', n ? 'Until' : 'From'); ts.forEach(function (t, i) { var o = document.createElement('option'); o.value = i; o.textContent = t; sel.appendChild(o); }); sel.value = cur ? ts.indexOf(cur[2 + n]) : n ? ts.length - 1 : 0; });
      function go() { var i = Math.min(+a.value, +b.value), j = Math.max(+a.value, +b.value); if (i === 0 && j === ts.length - 1) { A.push(); dropFilter('range', f); A.paint(); } else setFilter(['range', f, ts[i], ts[j]]); }
      a.onchange = b.onchange = go;
    },
    wild: function (ctrl, f) {
      var cur = current('wild', f), i = h('input', 'qtext', null, ctrl); i.type = 'search'; i.placeholder = 'e.g. Ch*  or  *land'; i.value = cur ? cur[2] : ''; i.setAttribute('aria-label', 'Wildcard for ' + field(f).label);
      function go() { if (!i.value) { if (dropFilter('wild', f)) { A.push(); A.paint(); } } else setFilter(['wild', f, i.value]); }
      i.onchange = go; i.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); e.stopPropagation(); });
      h('small', 'qhint', '* any run of letters, ? one letter', ctrl);
    },
    topn: function (ctrl, f) {
      var cur = current('topn', f), n = h('input', null, null, ctrl), m = h('select', null, null, ctrl), dir = h('select', null, null, ctrl), ms = S.fieldsOf(st.ds).filter(function (x) { return x.kind === 'measure'; });
      n.type = 'number'; n.min = 1; n.max = 500; n.value = cur ? cur[2] : 10; n.setAttribute('aria-label', 'How many');
      ms.forEach(function (x) { var o = document.createElement('option'); o.value = x.field; o.textContent = 'by ' + x.label; m.appendChild(o); }); m.value = cur ? cur[3] : viewMeasure();
      [['top', 'Top'], ['bottom', 'Bottom']].forEach(function (p) { var o = document.createElement('option'); o.value = p[0]; o.textContent = p[1]; dir.appendChild(o); }); if (cur) dir.value = cur[4];
      var per = h('select', 'qper', null, ctrl); per.setAttribute('aria-label', 'In each'); [['', 'overall']].concat(S.fieldsOf(st.ds).filter(function (x) { return perOK(x) && x.field !== f; }).map(function (x) { return [x.field, 'in each ' + x.label]; })).forEach(function (p) { var o = document.createElement('option'); o.value = p[0]; o.textContent = p[1]; per.appendChild(o); }); if (cur) per.value = cur[5] || '';
      function go() { var o = ['topn', f, Math.max(1, +n.value || 10), m.value, dir.value]; if (per.value) o.push(per.value); setFilter(o); } n.onchange = m.onchange = dir.onchange = per.onchange = go;
      if (!cur) setTimeout(function () { }, 0);
    }
  };
  /* R7-06: a Top N ranks by the measure the view shows unless the person picks another (it used to take the dataset's first measure) */
  function viewMeasure() { var e = (A.last() && A.last().enc) || st.enc || {}, ok = function (f) { return f && field(f) && field(f).kind === 'measure'; }; return ok(e.y) ? e.y : ok(e.color) ? e.color : ok(e.size) ? e.size : (S.fieldsOf(st.ds).filter(function (z) { return z.kind === 'measure'; })[0] || {}).field; }
  var perOK = function (x) { return isDim(x.field) || x.kind === 'time'; };   /* R7-06: "in each Year" too */
  function addQuick(f, k) {
    A.push(); var x = X(); x.qf = x.qf.filter(function (q) { return !(q.f === f && q.k === k); }); x.qf.push({ f: f, k: k });
    var row = qrow(k); if (row.filter === 'topn' && !current('topn', f)) { var m = viewMeasure(); if (m) st.filters.push(['topn', f, 10, m, 'top']); }
    A.paint(flabel(f) + ' is a quick filter beside the view (' + row.label.toLowerCase() + ')');
  }

  /* ---- the filter dialog: General, Condition, Top ---- */
  function dialog(f, fi, list) {
    list = list || st.filters;
    var old = $('#fdlg'); if (old) old.remove();
    var fd = field(f), dim = isDim(f), ms = S.fieldsOf(st.ds).filter(function (x) { return x.kind === 'measure'; }), ex = fi != null ? list[fi] : null;
    var ov = h('div', 'dlg', null, document.body); ov.id = 'fdlg'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Filter ' + fd.label);
    var box = h('div', 'dbox', null, ov), hd = h('div', 'dhd', null, box); hd.appendChild(F.chip(fd, { compact: true })); h('b', null, 'Filter', hd);
    var tabs = h('div', 'dtabs', null, box), body = h('div', 'dbody', null, box), foot = h('div', 'dfoot', null, box), prev = h('span', 'dprev', '', foot);
    var tab = ex ? ({ topn: 'top', cond: 'cond' }[ex[0]] || 'gen') : 'gen', P = {}, vals = dim ? distinctVals(f) : [], d = dim ? null : valuesOf(f);
    function candidate() {
      if (tab === 'gen') {
        if (dim) { var picked = vals.filter(function (v, i) { return P.boxes[i].checked; }).map(function (v) { return v.v; }); if (P.wild.value) return ['wild', f, P.wild.value]; if (picked.length === vals.length) return null; return P.mode.value === 'out' ? ['nin', f, picked] : ['in', f, picked]; }
        var a = +P.lo.value, b = +P.hi.value; return a <= d.lo && b >= d.hi ? null : ['range', f, Math.min(a, b), Math.max(a, b)];
      }
      if (tab === 'cond') return P.cv.value === '' ? null : ['cond', f, P.cm.value, P.cop.value, +P.cv.value];
      var tn = ['topn', f, Math.max(1, +P.tn.value || 10), P.tm.value, P.td.value]; if (P.tp && P.tp.value) tn.push(P.tp.value); return tn;
    }
    function update() { var o = candidate(), base = list.filter(function (x, i) { return i !== fi && !(kindOf(x) === (o && kindOf(o)) && fieldOfFilter(x) === f); }), n = apply(S.D[st.ds].filter(function (r) { return base.filter(function (x) { return x.length === 2; }).every(function (x) { return r[x[0]] === x[1]; }); }), base.filter(function (x) { return x.length !== 2; }).concat(o ? [o] : []).filter(function (x) { return x.length !== 2; }), S.scopeOf(st.ds, st.viz, st.enc, [], st.year)), K = function (rs) { var u = S.kit.dict(); rs.forEach(function (r) { u[r[f]] = 1; }); return Object.keys(u).length; }; prev.textContent = (o ? label(o) : 'Nothing filtered') + ' · ' + n.length.toLocaleString() + ' rows, ' + K(n) + ' ' + fd.label + ' value' + (K(n) === 1 ? '' : 's'); }
    function draw() {
      body.innerHTML = ''; tabs.innerHTML = '';
      [['gen', 'General', true], ['cond', 'Condition', dim && ms.length], ['top', 'Top', dim && ms.length]].forEach(function (t) { var b = h('button', 'dtab' + (tab === t[0] ? ' on' : ''), t[1], tabs); b.disabled = !t[2]; b.setAttribute('aria-selected', tab === t[0]); b.onclick = function () { tab = t[0]; draw(); }; });
      if (tab === 'gen' && dim) {
        var r1 = h('div', 'drow', null, body); P.mode = h('select', null, null, r1); [['in', 'Keep the ticked'], ['out', 'Leave out the ticked']].forEach(function (p) { var o = document.createElement('option'); o.value = p[0]; o.textContent = p[1]; P.mode.appendChild(o); }); if (ex && ex[0] === 'nin') P.mode.value = 'out';
        P.wild = h('input', 'qtext', null, r1); P.wild.type = 'search'; P.wild.placeholder = 'or match: Ch*'; P.wild.value = ex && ex[0] === 'wild' ? ex[2] : '';
        var lst = h('div', 'qlist big', null, body); P.boxes = [];
        vals.forEach(function (o) { var l = h('label', null, null, lst), i = document.createElement('input'); i.type = 'checkbox'; i.checked = !ex || (ex[0] === 'in' || ex[0] === 'nin' ? ex[2].indexOf(o.v) >= 0 : true); P.boxes.push(i); l.appendChild(i); h('span', null, String(o.v), l); h('small', null, o.n, l); i.onchange = update; });
        var bar = h('div', 'qbtns', null, body); h('button', 'dchip', 'All', bar).onclick = function () { P.boxes.forEach(function (i) { i.checked = true; }); update(); }; h('button', 'dchip', 'None', bar).onclick = function () { P.boxes.forEach(function (i) { i.checked = false; }); update(); };
        P.mode.onchange = P.wild.oninput = update; P.wild.addEventListener('keydown', function (e) { e.stopPropagation(); });
      } else if (tab === 'gen') {
        var r2 = h('div', 'drow', null, body); P.lo = h('input', null, null, r2); P.hi = h('input', null, null, r2); var out = h('output', null, '', r2);
        [P.lo, P.hi].forEach(function (i, n) { i.type = 'range'; i.min = d.lo; i.max = d.hi; i.step = (d.hi - d.lo) / 200 || 1; i.value = ex && ex[0] === 'range' ? ex[2 + n] : n ? d.hi : d.lo; i.oninput = function () { out.textContent = fmt(Math.min(+P.lo.value, +P.hi.value)) + ' to ' + fmt(Math.max(+P.lo.value, +P.hi.value)); update(); }; }); P.lo.oninput();
        body.appendChild(graph(f, null, 300, 40));
      } else if (tab === 'cond') {
        var r3 = h('div', 'drow', null, body); h('span', null, 'Keep ' + fd.label + ' where the total of', r3);
        P.cm = h('select', null, null, r3); ms.forEach(function (x) { var o = document.createElement('option'); o.value = x.field; o.textContent = x.label; P.cm.appendChild(o); }); if (ex && ex[0] === 'cond') P.cm.value = ex[2];
        P.cop = h('select', null, null, r3); ['>=', '<=', '='].forEach(function (x) { var o = document.createElement('option'); o.value = x; o.textContent = x; P.cop.appendChild(o); }); if (ex && ex[0] === 'cond') P.cop.value = ex[3];
        P.cv = h('input', null, null, r3); P.cv.type = 'number'; P.cv.placeholder = 'value'; if (ex && ex[0] === 'cond') P.cv.value = ex[4]; P.cm.onchange = P.cop.onchange = P.cv.oninput = update;
        h('p', 'dsub', 'Adds up (or averages, as the measure says) per ' + fd.label.toLowerCase() + ', then keeps the ones that pass.', body);
      } else {
        var r4 = h('div', 'drow', null, body); P.td = h('select', null, null, r4); [['top', 'Top'], ['bottom', 'Bottom']].forEach(function (p) { var o = document.createElement('option'); o.value = p[0]; o.textContent = p[1]; P.td.appendChild(o); });
        P.tn = h('input', null, null, r4); P.tn.type = 'number'; P.tn.min = 1; P.tn.value = ex && ex[0] === 'topn' ? ex[2] : 10; h('span', null, fd.label + ' by', r4);
        P.tm = h('select', null, null, r4); ms.forEach(function (x) { var o = document.createElement('option'); o.value = x.field; o.textContent = x.label; P.tm.appendChild(o); }); if (ex && ex[0] === 'topn') { P.tm.value = ex[3]; P.td.value = ex[4]; } else P.tm.value = viewMeasure();
        var r5 = h('div', 'drow', null, body); h('span', null, 'Ranked', r5); P.tp = h('select', 'tper', null, r5); P.tp.setAttribute('aria-label', 'Ranked in each');
        [['', 'across everything']].concat(S.fieldsOf(st.ds).filter(function (x) { return perOK(x) && x.field !== f; }).map(function (x) { return [x.field, 'in each ' + x.label]; })).forEach(function (p) { var o = document.createElement('option'); o.value = p[0]; o.textContent = p[1]; P.tp.appendChild(o); }); if (ex && ex[0] === 'topn') P.tp.value = ex[5] || '';
        P.td.onchange = P.tn.oninput = P.tm.onchange = P.tp.onchange = update;
      }
      update();
    }
    var ok = h('button', 'dchip on', 'OK', foot), no = h('button', 'dchip', 'Cancel', foot);
    function close() { ov.remove(); }
    ok.onclick = function () { var o = candidate(); close(); A.push(); if (fi != null) list.splice(fi, 1); var k = o && kindOf(o); if (o) { for (var j = list.length - 1; j >= 0; j--) if (kindOf(list[j]) === k && fieldOfFilter(list[j]) === f) list.splice(j, 1); list.push(o); } A.paint(o ? label(o) : 'No filter on ' + fd.label); };
    no.onclick = close; ov.addEventListener('pointerdown', function (e) { if (e.target === ov) close(); });
    ov.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); close(); } if (e.key === 'Enter' && e.target.tagName !== 'BUTTON' && e.target.tagName !== 'TEXTAREA') { e.stopPropagation(); ok.click(); } });
    draw(); setTimeout(function () { var fb = body.querySelector('input,select'); if (fb) fb.focus(); }, 30); A.blip('open');
  }

  /* ---- named tests for the behavior rows ---- */
  R.quickfilters.forEach(function (q) { WHEN['qk_' + q.id] = function (c) { return !!c.field && q.kinds.split('|').indexOf(field(c.field).kind) >= 0 && !X().qf.some(function (z) { return z.f === c.field && z.k === q.id; }) && (q.id !== 'topn' || S.fieldsOf(st.ds).some(function (x) { return x.kind === 'measure'; })); }; });
  WHEN.isqf = function (c) { return !!c.field && X().qf.some(function (z) { return z.f === c.field; }); };
  WHEN.isdialog = function (c) { return !!c.field && (isDim(c.field) || field(c.field).kind === 'measure' || field(c.field).kind === 'time'); };
  WHEN.invertible = function (c) { return !!c.filter && ['eq', '!', 'in', 'nin'].indexOf(kindOf(c.filter)) >= 0; };
  WHEN.editable = function (c) { return !!c.filter && ['rid'].indexOf(kindOf(c.filter)) < 0; };
  WHEN.qfable = function (c) { return !!c.filter && ['in', 'range', 'wild', 'topn'].indexOf(kindOf(c.filter)) >= 0; };
  WHEN.hasfilter = function (c) { return !!c.field && st.filters.some(function (x) { return fieldOfFilter(x) === c.field; }); };

  DO.fdialog = function (c) { dialog(c.field); };
  DO.fedit = function (c) {
    var o = c.filter, list = c.list || st.filters;
    if (o[0] === 'grp') return AC.askText('Rename the group', 'Its ' + o[3].length + ' values: ' + o[3].join(', '), o[2], function (t) { if (!t) return; A.push(); o[2] = t; A.paint('Renamed to ' + t); });
    dialog(fieldOfFilter(o), c.fi, list);
  };
  DO.fremove = function (c) { A.push(); (c.list || st.filters).splice(c.fi, 1); A.paint('Filter taken off'); };
  DO.finvert = function (c) {
    var o = c.filter, k = kindOf(o), n = k === 'eq' ? ['!', o[0], o[1]] : k === '!' ? [o[1], o[2]] : k === 'in' ? ['nin', o[1], o[2]] : ['in', o[1], o[2]];
    A.push(); (c.list || st.filters)[c.fi] = n; A.paint('Turned around: ' + label(n));
  };
  DO.fqf = function (c) { var k = kindOf(c.filter), f = fieldOfFilter(c.filter); addQuick(f, k === 'in' ? 'list' : k === 'range' ? (field(f).kind === 'time' ? 'date' : 'range') : k); };
  DO.qfadd = function (c) { var q = R.quickfilters.filter(function (x) { return x.behavior === c.bid; })[0]; addQuick(c.field, q.id); };
  DO.qfoff = function (c) { A.push(); var f = c.field; X().qf.filter(function (z) { return z.f === f; }).forEach(function (z) { dropFilter(qrow(z.k).filter, f); }); X().qf = X().qf.filter(function (z) { return z.f !== f; }); A.paint(flabel(f) + ' is no longer a quick filter'); };
  DO.qfreset = function (c) { A.push(); var q = c.quick; dropFilter(qrow(q.k).filter, q.f); A.paint('Reset ' + flabel(q.f)); };
  DO.fclearf = function (c) { A.push(); st.filters = st.filters.filter(function (x) { return fieldOfFilter(x) !== c.field; }); A.paint('Every filter on ' + flabel(c.field) + ' taken off'); };

  window.SUITE_FILTERS = { apply: apply, label: label, card: card, graph: graph, graphFor: graphFor, setFilter: setFilter, dropFilter: dropFilter, current: current, dialog: dialog, addQuick: addQuick, rowsLeft: rowsLeft, kindOf: kindOf, fieldOf: fieldOfFilter, valueTest: valueTest,
    refresh: function () { renderCards(); buildQuick(); } };
  /* called after every paint by views.js; the cards are rebuilt, the quick filter controls only refreshed */
  window.SUITE_FILTERS.afterPaint = window.SUITE_FILTERS.refresh;
})();
