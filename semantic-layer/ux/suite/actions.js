/* Right-click (or press) menus built from rows/actions.csv: which actions show is decided by each row's `when`
   (named tests below), their order and grouping by the rows. Answers open in the Detail tab of the right panel, and
   each answer offers the next step, so one question chains into the next. Desk shows a grouped list; Arcade a ring of
   groups that opens into a ring of actions. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, R = S.R, st = A.st, h = A.h;
  var store = { get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  var hlRows = null, drillStack = [];
  var fmt = S.fmt, field = function (f) { return S.fieldOf(st.ds, f) || { label: f, kind: '' }; };
  var ds = function () { return S.byId('datasets', st.ds); };
  var viz = function () { return S.byId('viz', st.viz); };
  var enc = function () { return A.last().enc; };
  var used = function () { var o = {}; Object.keys(enc()).forEach(function (k) { String(enc()[k]).split(',').forEach(function (f) { o[f] = k; }); }); return o; };
  function marks() { return [].slice.call(document.querySelectorAll('#view .mk')).filter(function (n) { return n.__info && typeof n.__info.v === 'number'; }); }
  function timeField() { return S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'time'; })[0]; }
  function nextDim(c) {   /* the dataset's own drill path first (drill rows), then any dimension not yet on the view */
    var u = used(), dr = (R.drill || []).filter(function (d) { return d.dataset === st.ds && c.info.filt && d.from_field === c.info.filt[0]; })[0];
    if (dr && S.fieldOf(st.ds, dr.to_field)) return S.fieldOf(st.ds, dr.to_field);
    return S.fieldsOf(st.ds).filter(function (f) { return (f.kind === 'dim' || f.kind === 'level') && !u[f.field] && (!c.info.filt || f.field !== c.info.filt[0]); })[0];
  }
  function notesKey() { return 'suite.notes.' + st.ds + '.' + st.viz; }

  /* the named tests a row's `when` can use (joined with &) */
  var WHEN = {
    always: function () { return true; },
    filt: function (c) { return !!(c.info && c.info.filt); },
    valued: function (c) { return !!(c.info && typeof c.info.v === 'number'); },
    lit: function () { return !!(st.hl || hlRows); },
    hier: function (c) { return !!(c.info && c.info.hier); },
    nextdim: function (c) { return !!(c.info && c.info.filt && !c.info.hier && nextDim(c)); },
    drilled: function () { return drillStack.length > 0; },
    numtime: function () { return A.last().year != null; },
    dots: function () { return ['scatter', 'bubble', 'strip', 'dotmap'].indexOf(st.viz) >= 0; },
    holds: function () { return +ds().holds > 0; },
    slotfits: function (c) { return slotsFor(c.field).length > 0; },
    dimfield: function (c) { var k = field(c.field).kind; return k === 'dim' || k === 'label' || k === 'level' || k === 'from' || k === 'to'; },
    measurefield: function (c) { return field(c.field).kind === 'measure'; },
    hascolour: function () { return S.slotsOf(viz()).some(function (s) { return s.slot === 'color'; }); },
    swappable: function () { var e = enc(); return e.x && e.y && field(e.x).kind === field(e.y).kind; },
    filters: function () { return st.filters.length > 0; },
    notes: function () { return (store.get(notesKey()) || []).length > 0; }
  };
  function slotsFor(fname) { var k = field(fname).kind; return S.slotsOf(viz()).filter(function (s) { return s.kinds.indexOf(k) >= 0 && !s.many; }); }
  function fill(t, c) {
    var nd = c.info ? nextDim(c) : null, tf = timeField();
    return t.replace('{v}', c.info && c.info.filt ? String(c.info.filt[1]) : '').replace('{n}', nd ? nd.label.toLowerCase() : '')
      .replace('{f}', c.field ? field(c.field).label : '').replace('{t}', tf ? tf.label.toLowerCase() : 'period');
  }

  /* ---- the menu ---- */
  function items(on, c) {
    var out = [];
    R.actions.filter(function (a) { return a.on === on; }).forEach(function (a) {
      if (!a.when.split('&').every(function (w) { return WHEN[w] && WHEN[w](c); })) return;
      if (a.do === 'puton') { slotsFor(c.field).forEach(function (s) { out.push({ group: a.group, label: a.label.replace('{slot}', s.slot), about: a.about, run: function () { DO.puton(c, s.slot); } }); }); return; }
      out.push({ group: a.group, label: fill(a.label, c), about: a.about, id: a.id, run: function () { DO[a.do](c); } });
    });
    return out;
  }
  var menu = null;
  function close() { if (menu) { menu.remove(); menu = null; } }
  function open(on, c, x, y) {
    close(); var its = items(on, c); if (!its.length) return;
    var radial = (S.byId('looks', st.look) || {}).menu === 'radial';
    var title = on === 'mark' ? c.info.say : on === 'field' ? field(c.field).label + ' · ' + field(c.field).kind : S.byId('viz', st.viz).title;
    menu = h('div', 'ctx ' + (radial ? 'radial' : 'list grouped'), null, document.body); menu.setAttribute('role', 'menu');
    var groups = []; its.forEach(function (i) { if (groups.indexOf(i.group) < 0) groups.push(i.group); });
    if (radial) ring(groups, its, title); else list(groups, its, title);
    var w = innerWidth, hh = innerHeight, mh = radial ? 0 : menu.offsetHeight;
    menu.style.left = Math.min(Math.max(radial ? 150 : 4, x), w - (radial ? 150 : 280)) + 'px';
    menu.style.top = Math.min(Math.max(radial ? 150 : 4, y), hh - (radial ? 150 : mh + 8)) + 'px';
    requestAnimationFrame(function () { if (!menu) return; menu.classList.add('in'); var fb = menu.querySelector('.citem'); if (fb) fb.focus(); });
    menu.addEventListener('keydown', function (e) {
      var bs = [].slice.call(menu.querySelectorAll('.citem')), i = bs.indexOf(document.activeElement);
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
    });
    A.blip('open');
  }
  function btn(parent, it) { var b = h('button', 'citem', it.label, parent); b.setAttribute('role', 'menuitem'); b.title = it.about || ''; b.onclick = function () { close(); it.run(); }; return b; }
  function list(groups, its, title) {
    h('div', 'ctitle', title, menu);
    groups.forEach(function (g) { h('div', 'cgroup', g, menu); its.filter(function (i) { return i.group === g; }).forEach(function (i) { btn(menu, i); }); });
  }
  function ring(groups, its, title) {   /* first ring: the groups; picking one opens its actions on a second ring */
    var t = h('div', 'ctitle', String(title).split(/[:,]/)[0].slice(0, 28), menu); t.title = title;
    function place(bs, r) { bs.forEach(function (b, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / bs.length; b.style.setProperty('--dx', Math.cos(a) * r + 'px'); b.style.setProperty('--dy', Math.sin(a) * r + 'px'); }); }
    var gbs = groups.map(function (g) {
      var b = h('button', 'citem cgroupb', g + ' ▸', menu); b.setAttribute('role', 'menuitem'); b.title = its.filter(function (i) { return i.group === g; }).map(function (i) { return i.label; }).join(' · ');
      b.onclick = function () {
        [].slice.call(menu.querySelectorAll('.citem')).forEach(function (x) { x.remove(); });
        var back = h('button', 'citem cback', '◂ ' + g, menu); back.onclick = function () { menu.querySelectorAll('.citem').forEach(function (x) { x.remove(); }); ring2(); };
        var bs = its.filter(function (i) { return i.group === g; }).map(function (i) { return btn(menu, i); });
        place([back].concat(bs), 132); requestAnimationFrame(function () { menu.classList.remove('in'); requestAnimationFrame(function () { menu.classList.add('in'); (bs[0] || back).focus(); }); });
        A.blip('pick');
      };
      return b;
    });
    function ring2() { var bs = groups.map(function (g, i) { var b = gbs[i]; menu.appendChild(b); return b; }); place(bs, 104); bs[0].focus(); }
    place(gbs, 104);
  }

  /* ---- the Detail tab: each answer is a card with its next steps ---- */
  function card(title, sub) {
    var p = document.getElementById('pane-detail'); p.innerHTML = '';
    var c = h('article', 'dcard', null, p); h('h3', null, title, c); if (sub) h('p', 'dsub', sub, c);
    A.setTab('detail'); A.openPanel(); A.blip('open'); return c;
  }
  function next(c, steps) {   /* the chain: what you can ask next from here */
    if (!steps.length) return; var w = h('div', 'dnext', null, c); h('span', null, 'Next:', w);
    steps.forEach(function (s) { var b = h('button', 'dchip', s[0], w); b.onclick = s[1]; });
  }
  function kv(c, pairs) { var dl = h('dl', 'dkv', null, c); pairs.forEach(function (p) { if (p[1] === '' || p[1] == null) return; h('dt', null, p[0], dl); h('dd', null, String(p[1]), dl); }); return dl; }
  function rowsOf(info) {
    if (info.rows && info.rows.length) return info.rows;
    if (!info.filt) return A.last().rows || [];
    return (A.last().rows || S.D[st.ds]).filter(function (r) { return r[info.filt[0]] === info.filt[1]; });
  }
  function aggOf(rows, m) { var f = field(m), s = 0, n = 0; rows.forEach(function (r) { if (typeof r[m] === 'number') { s += r[m]; n++; } }); return f.agg === 'mean' ? (n ? s / n : 0) : s; }

  var DO = {
    keep: function (c) { A.push(); st.filters.push(c.info.filt.slice()); A.paint('Keeping only ' + c.info.filt[1]); },
    leave: function (c) { A.push(); st.filters.push(['!', c.info.filt[0], c.info.filt[1]]); A.paint('Left out ' + c.info.filt[1]); },
    highlight: function (c) { st.hl = c.info.filt.slice(); hlRows = null; paintLit(); A.toast('Highlighting ' + c.info.filt[1]); },
    unhighlight: function () { st.hl = null; hlRows = null; paintLit(); },
    drill: function (c) { drillStack.push(JSON.stringify({ f: st.filters, e: st.enc })); A.push(); st.filters.push(c.info.filt.slice()); A.paint('Inside ' + c.info.filt[1] + '. Back up a level from any mark.'); },
    breakdown: function (c) {
      var nd = nextDim(c); drillStack.push(JSON.stringify({ f: st.filters, e: st.enc, v: st.viz })); A.push(); st.filters.push(c.info.filt.slice());
      var e = {}; e.x = nd.field; e.y = c.info.m || enc().y; st.viz = 'bar'; st.enc = e; A.paint(c.info.filt[1] + ' by ' + nd.label.toLowerCase());
    },
    up: function () { var s = JSON.parse(drillStack.pop()); A.push(); st.filters = s.f; st.enc = s.e; if (s.v) st.viz = s.v; A.paint('Back up a level'); },
    showas: function (c) {
      var cc = card('Show ' + c.info.filt[1] + ' as…', 'Every view that fits ' + ds().title + ', kept to ' + c.info.filt[1] + '.'), g = h('div', 'dviews', null, cc);
      S.fits(st.ds).filter(function (v) { return v.id !== st.viz; }).forEach(function (v) {
        var b = h('button', 'dview', v.glyph + ' ' + v.title, g); b.title = v.question;
        b.onclick = function () { A.push(); if (!st.filters.some(function (f) { return f[0] === c.info.filt[0] && f[1] === c.info.filt[1]; })) st.filters.push(c.info.filt.slice()); st.viz = v.id; st.enc = {}; A.paint(v.title + ' of ' + c.info.filt[1]); };
      });
    },
    prev: function (c) {
      var tf = timeField(), ts = S.times(S.D[st.ds], tf.field), y = A.last().year, i = ts.indexOf(y), m = c.info.m || enc().y || enc().size;
      if (i <= 0) return A.toast('This is the first ' + tf.label.toLowerCase() + ' there is');
      var base = S.D[st.ds].filter(function (r) { return r[c.info.filt[0]] === c.info.filt[1]; });
      var a = aggOf(base.filter(function (r) { return r[tf.field] === ts[i - 1]; }), m), b = aggOf(base.filter(function (r) { return r[tf.field] === y; }), m), d = b - a;
      var cc = card(c.info.filt[1] + ': ' + field(m).label, ts[i - 1] + ' to ' + y);
      var bar = h('div', 'dcompare', null, cc), mx = Math.max(Math.abs(a), Math.abs(b)) || 1;
      [[ts[i - 1], a], [y, b]].forEach(function (p) { var r = h('div', 'dbarrow', null, bar); h('span', null, p[0], r); var t = h('i', null, null, r); t.style.width = (100 * Math.abs(p[1]) / mx) + '%'; h('b', null, fmt(p[1]), r); });
      kv(cc, [['Change', (d >= 0 ? '+' : '') + fmt(d) + ' ' + (field(m).unit || '')], ['Change %', a ? ((d >= 0 ? '+' : '') + (100 * d / a).toFixed(1) + '%') : 'n/a'], ['How it adds up', field(m).agg === 'mean' ? 'average of rows' : 'sum of rows']]);
      next(cc, [['Play the years', function () { document.getElementById('play').click(); }], ['Show it as lines', function () { A.push(); st.filters.push(c.info.filt.slice()); st.viz = 'line'; st.enc = {}; A.paint(); }]]);
    },
    avg: function (c) {
      var ms = marks(), vs = ms.map(function (n) { return n.__info.v; }), tot = vs.reduce(function (s, v) { return s + v; }, 0), mean = tot / vs.length;
      var sd = Math.sqrt(vs.reduce(function (s, v) { return s + (v - mean) * (v - mean); }, 0) / vs.length), rank = vs.filter(function (v) { return v > c.info.v; }).length + 1;
      var cc = card(c.info.say, 'Against the other ' + (vs.length - 1) + ' marks on screen');
      var bar = h('div', 'dcompare', null, cc), mx = Math.max.apply(null, vs.map(Math.abs)) || 1;
      [['This', c.info.v], ['Average', mean], ['Highest', Math.max.apply(null, vs)], ['Lowest', Math.min.apply(null, vs)]].forEach(function (p) { var r = h('div', 'dbarrow' + (p[0] === 'This' ? ' me' : ''), null, bar); h('span', null, p[0], r); var t = h('i', null, null, r); t.style.width = (100 * Math.abs(p[1]) / mx) + '%'; h('b', null, fmt(p[1]), r); });
      kv(cc, [['Rank', rank + ' of ' + vs.length], ['Share of the total', (100 * c.info.v / tot).toFixed(1) + '%'], ['From the average', (sd ? ((c.info.v - mean) / sd).toFixed(2) : '0') + ' standard deviations']]);
      next(cc, [['Light up the outliers', function () { DO.outliers(); }], ['Why this number?', function () { DO.why(c); }]]);
    },
    similar: function (c) {
      var e = enc(), r0 = c.info.rows[0], keys = ['x', 'y', 'size'].map(function (k) { return e[k]; }).filter(function (f) { return f && field(f).kind === 'measure'; });
      var rows = A.last().rows, sd = keys.map(function (k) { var vs = rows.map(function (r) { return r[k]; }), m = vs.reduce(function (a, b) { return a + b; }, 0) / vs.length; return Math.sqrt(vs.reduce(function (a, v) { return a + (v - m) * (v - m); }, 0) / vs.length) || 1; });
      var near = rows.filter(function (r) { return r !== r0; }).map(function (r) { return [r, Math.sqrt(keys.reduce(function (a, k, i) { var d = (r[k] - r0[k]) / sd[i]; return a + d * d; }, 0))]; }).sort(function (a, b) { return a[1] - b[1]; }).slice(0, 5);
      hlRows = [r0].concat(near.map(function (n) { return n[0]; })); st.hl = null; paintLit();
      var cc = card('Most like ' + (e.detail ? r0[e.detail] : c.info.say), 'Nearest on ' + keys.map(function (k) { return field(k).label; }).join(', ') + ' (each scaled by its spread)');
      var ol = h('ol', 'dlist', null, cc); near.forEach(function (n) { h('li', null, (e.detail ? n[0][e.detail] + ': ' : '') + keys.map(function (k) { return field(k).label + ' ' + fmt(n[0][k]); }).join(', '), ol); });
      next(cc, [['Stop highlighting', DO.unhighlight], ['Keep only these', function () { if (!e.detail) return; A.push(); st.filters.push(['in', e.detail, hlRows.map(function (r) { return r[e.detail]; })]); hlRows = null; A.paint('Keeping the six'); }]]);
    },
    outliers: function () {
      var ms = marks(); if (!ms.length) return A.toast('No values to compare on this view');
      var vs = ms.map(function (n) { return n.__info.v; }), mean = vs.reduce(function (a, b) { return a + b; }, 0) / vs.length, sd = Math.sqrt(vs.reduce(function (a, v) { return a + (v - mean) * (v - mean); }, 0) / vs.length) || 1;
      var z = ms.map(function (n) { return [n, (n.__info.v - mean) / sd]; }), far = z.filter(function (p) { return Math.abs(p[1]) > 2; });
      if (!far.length) far = z.sort(function (a, b) { return Math.abs(b[1]) - Math.abs(a[1]); }).slice(0, 3);
      st.hl = null; hlRows = null; ms.forEach(function (n) { n.classList.add('dim'); }); far.forEach(function (p) { p[0].classList.remove('dim'); p[0].classList.add('lit2'); });
      A.toast(far.length + ' outlier' + (far.length > 1 ? 's' : '') + ': ' + far.map(function (p) { return p[0].__info.say.split(':')[0]; }).slice(0, 3).join(', '));
    },
    why: function (c) {
      var i = c.info, m = i.m || enc().y, f = field(m), rows = rowsOf(i), d = ds();
      var cc = card('Why ' + fmt(i.v) + '?', i.say);
      var steps = h('ol', 'dsteps', null, cc);
      h('li', null, rows.length + ' row' + (rows.length === 1 ? '' : 's') + ' of ' + d.title + (A.last().year != null ? ', ' + A.last().year : '') + (i.filt ? ', where ' + field(i.filt[0]).label + ' is ' + i.filt[1] : ''), steps);
      h('li', null, (f.agg === 'mean' ? 'Averaged' : 'Added up') + ': ' + f.label + (f.unit ? ' (' + f.unit + ')' : '') + (f.about ? ', ' + f.about.charAt(0).toLowerCase() + f.about.slice(1) : ''), steps);
      if (st.filters.length) h('li', null, 'With your filters: ' + st.filters.map(function (x) { return x[0] === '!' ? 'not ' + x[2] : x[0] === 'in' ? x[2].length + ' ' + field(x[1]).label : x[1]; }).join(', '), steps);
      h('li', null, f.synthetic === '1' ? 'This field is synthetic: seeded, invented values' : 'From ' + (f.source_field || 'the source') + ' in ' + d.credit, steps);
      next(cc, [['Show the rows behind it', function () { DO.rows(c); }], ['Where it comes from', function () { DO.lineage(c); }], ['Compare with the rest', function () { DO.avg(c); }]]);
    },
    rows: function (c) {
      var rows = rowsOf(c.info), cols = S.fieldsOf(st.ds), cc = card(rows.length + ' rows behind it', c.info.say);
      var wrap = h('div', 'dtablewrap', null, cc), tb = h('table', 'dtable', null, wrap), tr = h('tr', null, null, tb);
      cols.forEach(function (f) { var th = h('th', null, f.label, tr); th.title = (f.about || '') + (f.source_field ? ' · ' + f.source_field : ''); });
      rows.slice(0, 200).forEach(function (r) { var t = h('tr', null, null, tb); cols.forEach(function (f) { h('td', typeof r[f.field] === 'number' ? 'n' : '', typeof r[f.field] === 'number' ? fmt(r[f.field]) : r[f.field], t); }); });
      if (rows.length > 200) h('p', 'dsub', 'First 200 shown. Download the rows from the canvas menu for all of them.', cc);
      next(cc, [['Why this number?', function () { DO.why(c); }]]);
    },
    lineage: function (c) {
      var d = ds(), e = enc(), cc = card('Where it comes from', c.info ? c.info.say : viz().title), flow = h('ol', 'dflow', null, cc);
      function step(t, s, link) { var li = h('li', null, null, flow); h('b', null, t, li); h('span', null, s, li); if (link) { var a = h('a', null, 'open ↗', li); a.href = link; a.target = '_blank'; a.rel = 'noopener'; } }
      step('Source', d.credit + ' · ' + d.licence, d.source_url);
      step('Dataset', d.title + ' · ' + d.kind + ' · ' + d.n + ' rows · grain: ' + d.grain + (+d.holds ? ' · ' + d.holds + ' held' : ''));
      Object.keys(e).filter(function (k) { return e[k] && e[k] !== '-'; }).forEach(function (k) { String(e[k]).split(',').forEach(function (fn) { var f = field(fn); step('Field on ' + k, f.label + ' ← ' + (f.source_field || fn) + (f.synthetic === '1' ? ' (synthetic)' : '') + (f.agg ? ' · ' + f.agg : '')); }); });
      if (st.filters.length || A.last().year != null) step('Filters', st.filters.map(function (x) { return x[0] === '!' ? 'not ' + x[2] : x[0] === 'in' ? field(x[1]).label + ' in ' + x[2].length : x[1]; }).concat(A.last().year != null ? [String(A.last().year)] : []).join(', '));
      step('View', viz().title + ': ' + viz().question);
      if (c.info) step('This mark', c.info.say);
      next(cc, [['Show the rows behind it', function () { if (c.info) DO.rows(c); }], ['About this dataset', function () { A.setTab('source'); }]]);
    },
    holds: function () {
      var d = ds(), cc = card(d.holds + ' held rows', d.title);
      var hs = (R.holds || []).filter(function (x) { return x.dataset === st.ds; });
      if (hs.length) { var ol = h('ol', 'dlist', null, cc); hs.forEach(function (x) { h('li', null, (x.key ? x.key + ': ' : '') + x.reason, ol); }); }
      else h('p', null, 'The gate held ' + d.holds + ' row' + (+d.holds === 1 ? '' : 's') + ' from this dataset before it reached the suite. They are not in any number shown here. The reasons live with the source set (' + d.credit + ').', cc);
    },
    note: function (c) {
      var cc = card('Pin a note', c.info.say), inp = h('textarea', 'dnote', null, cc); inp.rows = 3; inp.placeholder = 'What you noticed';
      var b = h('button', 'dchip', 'Pin it', cc); setTimeout(function () { inp.focus(); }, 50);
      b.onclick = function () {
        var bb = c.node.getBBox(), list = store.get(notesKey()) || []; list.push({ x: bb.x + bb.width / 2, y: bb.y, t: inp.value || c.info.say, on: c.info.say }); store.set(notesKey(), list);
        drawNotes(); A.toast('Pinned. Notes stay in this browser.');
      };
    },
    copy: function (c) { copyText(c.info.say, 'Copied: ' + c.info.say); },
    ask: function (c) {
      var d = ds(), e = enc(), fs = Object.keys(e).filter(function (k) { return e[k] && e[k] !== '-'; }).map(function (k) { return String(e[k]).split(',').map(function (fn) { var f = field(fn); return f.label + ' (' + (f.source_field || fn) + (f.synthetic === '1' ? ', synthetic' : '') + ')'; }).join(', '); });
      copyText('I am looking at "' + d.title + '" (' + d.credit + '; ' + d.licence + '), shown as ' + viz().title.toLowerCase() + '. Fields: ' + fs.join('; ') + '.' + (st.filters.length ? ' Filters: ' + st.filters.map(function (x) { return x[1]; }).join(', ') + '.' : '') + ' This mark reads: ' + c.info.say + '. What could explain it, and what should I check next?', 'A question is on your clipboard for any AI you use');
    },
    puton: function (c, slot) { A.dropOn(document.querySelector('.shelf[data-slot="' + slot + '"]'), { field: c.field }); },
    colour: function (c) { A.push(); var e = Object.assign({}, enc()); e.color = c.field; st.enc = e; A.paint('Coloured by ' + field(c.field).label); },
    fieldas: function (c) {
      var k = field(c.field).kind, cc = card('Show ' + field(c.field).label + ' as…'), g = h('div', 'dviews', null, cc);
      S.fits(st.ds).filter(function (v) { return S.slotsOf(v).some(function (s) { return s.kinds.indexOf(k) >= 0; }); }).forEach(function (v) {
        var b = h('button', 'dview', v.glyph + ' ' + v.title, g); b.title = v.question;
        b.onclick = function () { var e = {}; S.slotsOf(v).some(function (s) { if (s.kinds.indexOf(k) >= 0 && !s.many) { e[s.slot] = c.field; return true; } }); A.setViz(v.id, e, true); };
      });
    },
    describe: function (c) {
      var f = field(c.field), vals = S.D[st.ds].map(function (r) { return r[c.field]; }), cc = card(f.label, f.about || '');
      var nums = vals.filter(function (v) { return typeof v === 'number'; }).sort(function (a, b) { return a - b; });
      var counts = {}; vals.forEach(function (v) { counts[v] = (counts[v] || 0) + 1; }); var distinct = Object.keys(counts);
      kv(cc, [['Kind', f.kind], ['Unit', f.unit], ['How it adds up', f.agg], ['From', f.source_field], ['Values', f.synthetic === '1' ? 'synthetic (seeded, invented)' : 'from the source'], ['Distinct', distinct.length],
        ['Lowest', nums.length ? fmt(nums[0]) : ''], ['Median', nums.length ? fmt(nums[Math.floor(nums.length / 2)]) : ''], ['Highest', nums.length ? fmt(nums[nums.length - 1]) : ''],
        ['Average', nums.length ? fmt(nums.reduce(function (a, b) { return a + b; }, 0) / nums.length) : '']]);
      if (!nums.length || distinct.length <= 40) {
        var top = distinct.sort(function (a, b) { return counts[b] - counts[a]; }).slice(0, 8), bar = h('div', 'dcompare', null, cc), mx = counts[top[0]];
        top.forEach(function (v) { var r = h('div', 'dbarrow', null, bar); h('span', null, v, r); var t = h('i', null, null, r); t.style.width = (100 * counts[v] / mx) + '%'; h('b', null, counts[v], r); });
      }
      next(cc, [f.kind === 'measure' ? ['Show how it spreads', function () { DO.spread(c); }] : ['Filter it…', function () { DO.pick(c); }], ['Show it as…', function () { DO.fieldas(c); }]]);
    },
    spread: function (c) { var g = S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'dim'; })[0]; A.setViz('strip', g ? { x: c.field, y: g.field } : { x: c.field }, true); },
    pick: function (c) {
      var f = field(c.field), counts = {}; S.D[st.ds].forEach(function (r) { counts[r[c.field]] = (counts[r[c.field]] || 0) + 1; });
      var vals = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; }).slice(0, 60), cc = card('Filter ' + f.label, vals.length + ' most common values; tick the ones to keep');
      var cur = st.filters.filter(function (x) { return x[0] === 'in' && x[1] === c.field; })[0], box = h('div', 'dpick', null, cc);
      vals.forEach(function (v) { var l = h('label', null, null, box), i = document.createElement('input'); i.type = 'checkbox'; i.value = v; i.checked = !cur || cur[2].map(String).indexOf(v) >= 0; l.appendChild(i); h('span', null, v + ' · ' + counts[v], l); });
      var raw = {}; S.D[st.ds].forEach(function (r) { raw[String(r[c.field])] = r[c.field]; });
      next(cc, [['Keep the ticked', function () { var keep = [].slice.call(box.querySelectorAll('input:checked')).map(function (i) { return raw[i.value]; }); A.push(); st.filters = st.filters.filter(function (x) { return !(x[0] === 'in' && x[1] === c.field); }); st.filters.push(['in', c.field, keep]); A.paint(f.label + ': ' + keep.length + ' kept'); }],
        ['Tick none', function () { box.querySelectorAll('input').forEach(function (i) { i.checked = false; }); }], ['Tick all', function () { box.querySelectorAll('input').forEach(function (i) { i.checked = true; }); }]]);
    },
    fnumbers: function (c) { A.setViz('table', { x: c.field }, true); },
    swap: function () { A.push(); var e = Object.assign({}, enc()), t = e.x; e.x = e.y; e.y = t; st.enc = e; A.paint('Axes swapped'); },
    numbers: function () { A.setViz('table', {}, true); },
    clear: function () { A.act('clear'); },
    clearnotes: function () { store.set(notesKey(), []); drawNotes(); },
    csv: function () { A.act('csv'); },
    fold: function () { if (st.panel === 'open') A.act('panel'); }
  };
  function copyText(t, msg) { try { navigator.clipboard.writeText(t).then(function () { A.toast(msg); }, function () { fallback(); }); } catch (e) { fallback(); } function fallback() { var cc = card('Copy this'), ta = h('textarea', 'dnote', t, cc); ta.rows = 6; ta.select(); } }

  /* ---- after every paint: highlight and pinned notes ---- */
  function paintLit() {
    var ms = [].slice.call(document.querySelectorAll('#view .mk'));
    ms.forEach(function (n) { n.classList.remove('dim', 'lit2'); });
    if (!st.hl && !hlRows) return;
    ms.forEach(function (n) {
      var i = n.__info, on = st.hl ? (i.filt && i.filt[0] === st.hl[0] && i.filt[1] === st.hl[1]) || (i.rows || []).some(function (r) { return r[st.hl[0]] === st.hl[1]; }) : (i.rows || []).some(function (r) { return hlRows.indexOf(r) >= 0; });
      n.classList.add(on ? 'lit2' : 'dim');
    });
  }
  function drawNotes() {
    var svg = document.getElementById('view'); [].slice.call(svg.querySelectorAll('.note')).forEach(function (n) { n.remove(); });
    (store.get(notesKey()) || []).forEach(function (n, i) {
      var g = document.createElementNS('http://www.w3.org/2000/svg', 'g'); g.setAttribute('class', 'note'); g.setAttribute('transform', 'translate(' + n.x + ',' + n.y + ')'); g.setAttribute('tabindex', '0');
      g.innerHTML = '<line y1="0" y2="-26"></line><circle cy="-30" r="6"></circle><text x="10" y="-26"></text>';
      g.querySelector('text').textContent = n.t.length > 40 ? n.t.slice(0, 39) + '…' : n.t; g.setAttribute('aria-label', 'Note: ' + n.t);
      var t = document.createElementNS('http://www.w3.org/2000/svg', 'title'); t.textContent = n.t + ' (on ' + n.on + '). Double-click to remove.'; g.appendChild(t);
      g.addEventListener('dblclick', function () { var l = store.get(notesKey()) || []; l.splice(i, 1); store.set(notesKey(), l); drawNotes(); });
      svg.appendChild(g);
    });
  }
  function afterPaint() { paintLit(); drawNotes(); }
  window.SUITE_ACTIONS = { open: open, close: close, afterPaint: afterPaint, DO: DO, WHEN: WHEN };
  afterPaint();
})();
