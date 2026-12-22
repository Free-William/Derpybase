/* Team ledger page: usage for the three cloud AIs, a zoomable tree of work, then every task by every member, drawn from window.LEDGER
   (ledger.py writes it). Data comes from ?data=DIR/ledger_data.js, else the synthetic sample. No images: SVG from data. */
(function () {
  'use strict';
  var qs = new URLSearchParams(location.search);
  var src = qs.get('data') || (window.LEDGER_BASE || '') + (window.LEDGER_SRC || 'sample/ledger_data.js');
  if (!/^[\w./-]+\.js$/.test(src)) src = 'sample/ledger_data.js';  // a relative file path only, never a URL
  var s = document.createElement('script');
  s.src = src;
  s.onload = function () { start(window.LEDGER); };
  s.onerror = function () { document.getElementById('sub').textContent = 'Could not load ' + src; };
  document.head.appendChild(s);

  var NS = 'http://www.w3.org/2000/svg';
  var KIND_ORDER = ['human', 'cloud-ai', 'machine', 'community', 'local-model', 'tool', 'code'];
  var KIND_NAME = {'human': 'Our human', 'cloud-ai': 'Cloud AIs', 'machine': 'Machines', 'community': 'Communities', 'local-model': 'Local models',
                   'tool': 'Tools', 'code': 'Plain code'};
  var ROLE_COLOR = {built: '#2563eb', reviewed: '#9333ea', judged: '#c026d3', challenged: '#db2777', tested: '#0d9488',
                    published: '#0891b2', claimed: '#ca8a04', 'handed off': '#ea580c', received: '#a16207',
                    reported: '#64748b'};
  var FAM_COLOR = {claude: '#c2410c', chatgpt: '#047857', gemini: '#1d4ed8'};
  var state = {q: '', tab: 'members', pick: null, focus: '*', size: 'work', open: {}};
  var L;

  function el(tag, attrs, kids) {
    var n = tag.indexOf('svg:') === 0 ? document.createElementNS(NS, tag.slice(4)) : document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === 'text') n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]);
    });
    (kids || []).forEach(function (k) { if (k) n.appendChild(k); });
    return n;
  }
  function fmt(n) {
    n = +n || 0;
    return n >= 1e9 ? (n / 1e9).toFixed(1) + 'G' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'k' : String(n);
  }
  function hours(sec) { return (sec / 3600).toFixed(1) + ' h'; }

  function start(data) {
    L = data;
    L.byMember = {}; L.members.forEach(function (m) { L.byMember[m.member] = m; });
    L.byTask = {}; L.tasks.forEach(function (t) { L.byTask[t.task] = t; });
    document.getElementById('synthetic').hidden = !(L.meta && +L.meta.synthetic);
    var active = L.members.filter(function (m) { return +m.tasks > 0; }).length;
    document.getElementById('sub').textContent = L.members.length + ' members (' + active + ' with work here), ' +
      L.tasks.length + ' tasks, ' + L.contributions.length + ' contributions';
    document.getElementById('q').addEventListener('input', function (e) { state.q = e.target.value.toLowerCase(); grid(); });
    Array.prototype.forEach.call(document.querySelectorAll('[role=tab]'), function (b) {
      b.addEventListener('click', function () { tab(b.getAttribute('data-tab')); });
    });
    (qs.get('open') || '').split(',').forEach(function (k) { if (k) state.open[k] = true; });  // links can open tasks
    if (qs.get('size') in SIZE) state.size = qs.get('size');
    var f = qs.get('focus');
    if (f && tree().byId[f]) state.focus = f;
    if (!window.LedgerHUD) { usage(); legend(); }  // ChatGPT's looks draw their own usage band and legend
    icicle(); grid(); tab('members');
    if (f && L.byTask[f]) pick('task', f);
    var rz;
    window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(icicle, 150); });
    if (window.LEDGER_AFTER) window.LEDGER_AFTER(L, {usage: usage, grid: grid, ROLE_COLOR: ROLE_COLOR, FAM_COLOR: FAM_COLOR});
  }

  // ------------------------------------------------------------ usage: one card per cloud AI
  function usage() {
    var box = document.getElementById('usage');
    box.textContent = '';
    var days = Array.from(new Set(L.usage.map(function (u) { return u.day; }))).sort();
    L.members.filter(function (m) { return m.kind === 'cloud-ai'; }).forEach(function (m) {
      var rows = L.usage.filter(function (u) { return u.member === m.member; });
      var sum = function (k) { return rows.reduce(function (a, u) { return a + (+u[k] || 0); }, 0); };
      var tok = sum('tokens'), sec = sum('seconds'), by = sum('bytes'), runs = sum('runs');
      var metric = tok ? 'tokens' : 'seconds';
      var perDay = days.map(function (d) {
        return rows.filter(function (u) { return u.day === d; }).reduce(function (a, u) { return a + (+u[metric] || 0); }, 0);
      });
      var boxes = {};
      rows.forEach(function (u) { boxes[(u.box || 'no box') + (u.surface ? ' ' + u.surface : '')] = 1; });
      var fam = (L.families || []).filter(function (f) { return f.member === m.member; })[0] || {};
      var card = el('div', {'class': 'card', 'style': '--fam:' + (FAM_COLOR[m.member] || '#555'), tabindex: '0',
                            'aria-label': m.name + ' usage'});
      card.appendChild(el('h2', {text: m.name}));
      card.appendChild(el('p', {'class': 'big', text: tok ? fmt(tok) + ' tokens' : hours(sec) + ' worked'}));
      card.appendChild(el('p', {'class': 'small', text: runs + ' box runs · ' + fmt(by) + 'B written to the team folder'}));
      card.appendChild(spark(perDay, days, FAM_COLOR[m.member]));
      var split = Object.keys(boxes).sort().map(function (b) { return b; }).join(' · ');
      card.appendChild(el('p', {'class': 'small', text: 'boxes and surfaces: ' + (split || 'none metered')}));
      // one member, but the vendor may count separate limits (Gemini and Antigravity): one meter line per limit
      (L.limits || []).filter(function (x) { return x.member === m.member; }).forEach(function (x) {
        var lr = x.surface ? rows.filter(function (u) { return u.surface === x.surface; }) : [];
        var lt = lr.reduce(function (a, u) { return a + (+u.tokens || 0); }, 0), ls = lr.reduce(function (a, u) { return a + (+u.seconds || 0); }, 0);
        var val = !x.surface ? 'not metered here' : lt ? fmt(lt) + ' tokens' : hours(ls) + ' worked';
        var line = el('p', {'class': 'limit', title: x.note});
        line.appendChild(el('span', {'class': 'lname', text: x.limit}));
        line.appendChild(el('span', {'class': 'lval', text: val}));
        card.appendChild(line);
      });
      card.appendChild(el('p', {'class': 'note', text: fam.meter_note || ''}));
      card.addEventListener('click', function () { pick('member', m.member); });
      box.appendChild(card);
    });
  }
  function spark(vals, days, color) {
    var w = 220, h = 46, max = Math.max.apply(null, vals.concat([1]));
    var svg = el('svg:svg', {viewBox: '0 0 ' + w + ' ' + h, 'class': 'spark', role: 'img',
                             'aria-label': 'per day, peak ' + fmt(max)});
    var bw = w / Math.max(vals.length, 1);
    vals.forEach(function (v, i) {
      var bh = Math.max(v ? 1.5 : 0, (h - 4) * v / max);
      var r = el('svg:rect', {x: i * bw + 1, y: h - bh, width: Math.max(1, bw - 2), height: bh, fill: color, rx: 1.5});
      r.appendChild(el('svg:title', {text: days[i] + ': ' + fmt(v)}));
      svg.appendChild(r);
    });
    return svg;
  }

  function legend() {
    var lg = document.getElementById('legend');
    lg.textContent = '';
    Object.keys(ROLE_COLOR).forEach(function (r) {
      lg.appendChild(el('span', {'class': 'chip', style: '--c:' + ROLE_COLOR[r], text: r}));
    });
    lg.appendChild(el('span', {'class': 'small', text: 'Each cell: top bar = what they did (contributions by role); ' +
      'bottom bar = what it cost (ChatGPT in tokens, Claude and Gemini in time). Faded = inside a closed task\'s parts. ' +
      'Every bar of a kind shares one scale across what is on screen, so lengths compare.'}));
  }

  // ------------------------------------------------------------ the tree of work: big tasks hold little ones
  // rows/nesting.csv decides what holds what (a challenge round holds its pull requests); ledger.py writes part_of.
  var KIND_LABEL = {weekly: 'Weekly sets', workday: 'Work days', challenge: 'Challenge rounds', bounty: 'Bounties',
                    job: 'Bus jobs', process: 'Process rules', pr: 'Pull requests', other: 'Other'};
  var SIZE = {work: {label: 'work', of: function (t) { return +t.contributions || 0; }},
              tokens: {label: 'tokens', of: function (t) { return +t.tokens || 0; }},
              time: {label: 'time', of: function (t) { return +t.seconds || 0; }}};
  function tree() {
    if (L.tree) return L.tree;
    var kids = {}, roots = {};
    L.tasks.forEach(function (t) {
      if (t.kind === 'post') return;
      if (t.part_of && L.byTask[t.part_of]) (kids[t.part_of] = kids[t.part_of] || []).push(t.task);
      else (roots[t.kind] = roots[t.kind] || []).push(t.task);
    });
    L.kids = kids;
    var top = {id: '*', name: 'All work', children: []};
    Object.keys(KIND_LABEL).forEach(function (k) {
      if (roots[k]) top.children.push({id: 'kind:' + k, name: KIND_LABEL[k], kind: k, children: roots[k].map(node)});
    });
    function node(id) { return {id: id, task: id, name: id, children: (kids[id] || []).map(node)}; }
    var byId = {};
    (function walk(n, up) { n.up = up; byId[n.id] = n; n.children.forEach(function (c) { walk(c, n); }); })(top, null);
    L.tree = {top: top, byId: byId};
    return L.tree;
  }
  function value(n) {
    var own = n.task ? SIZE[state.size].of(L.byTask[n.task]) : 0;
    return n.children.reduce(function (a, c) { return a + value(c); }, own);
  }
  function below(task) {  // every task under this one, all the way down
    var out = [];
    (L.kids[task] || []).forEach(function (k) { out.push(k); out = out.concat(below(k)); });
    return out;
  }
  function trail(id) {
    var n = tree().byId[id], out = [];
    while (n) { out.unshift(n); n = n.up; }
    return out;
  }

  // A zoomable icicle: the focus spans the full width, each band down is one level of parts, widths = the chosen size.
  function icicle() {
    var host = document.getElementById('icicle');
    if (!host) {  // a page that predates the tree (a HUD look's own page) gets the strip just above the legend
      var lg = document.getElementById('legend') || document.getElementById('grid');
      host = el('div', {id: 'icicle', 'class': 'icicle'});
      lg.parentNode.insertBefore(host, lg);
    }
    host.textContent = '';
    var T = tree(), focus = T.byId[state.focus] || T.top;
    var crumbs = el('nav', {'class': 'crumbs', 'aria-label': 'Where you are in the tree of work'});
    trail(focus.id).forEach(function (n, i, all) {
      var b = el('button', {type: 'button', 'class': 'crumb', text: n.task ? n.task : n.name});
      if (i === all.length - 1) b.setAttribute('aria-current', 'true');
      b.addEventListener('click', function () { zoom(n.id); });
      crumbs.appendChild(b);
    });
    var sizes = el('span', {'class': 'sizes', role: 'radiogroup', 'aria-label': 'Size the tree by'});
    Object.keys(SIZE).forEach(function (k) {
      var b = el('button', {type: 'button', role: 'radio', 'aria-checked': String(state.size === k), text: SIZE[k].label});
      b.addEventListener('click', function () { state.size = k; icicle(); });
      sizes.appendChild(b);
    });
    crumbs.appendChild(el('span', {'class': 'small', text: 'size by'}));
    crumbs.appendChild(sizes);
    host.appendChild(crumbs);
    var W = Math.max(320, host.clientWidth || 800), bandH = 26, bands = 3;
    var svg = el('svg:svg', {viewBox: '0 0 ' + W + ' ' + (bandH * bands + 2), 'class': 'iciclesvg', role: 'img',
                             'aria-label': 'Tree of work under ' + focus.name + ', sized by ' + SIZE[state.size].label});
    var total = value(focus) || 1;
    function lay(n, x, w, d) {
      if (d >= bands || w < 1.5) return;
      var t = n.task ? L.byTask[n.task] : null;
      var g = el('svg:g', {'class': 'seg' + (n === focus ? ' here' : ''), tabindex: d && w > 8 ? '0' : '-1'});
      var fill = n.kind ? 'var(--line)' : kindTint(t ? t.kind : '');
      g.appendChild(el('svg:rect', {x: x + 0.5, y: d * bandH + 1, width: Math.max(0.5, w - 1), height: bandH - 2, rx: 3, fill: fill}));
      if (w > 44) g.appendChild(el('svg:text', {x: x + 5, y: d * bandH + bandH * 0.66, 'class': 'seglabel',
        text: clip((n.task ? n.task + ' ' : '') + (t ? titleOf(t) : n.name), w / 6.3)}));
      var v = value(n);
      g.appendChild(el('svg:title', {text: (n.task ? n.task + ' · ' + ((t && t.title) || '') : n.name) + '\n' +
        sizeText(v) + (n.children.length ? ' · ' + plural(n.children.length, 'part') : '')}));
      if (n !== focus) {
        g.addEventListener('click', function () { if (n.children.length) zoom(n.id); else if (n.task) pick('task', n.task); });
        g.addEventListener('keydown', function (e) { if (e.key === 'Enter') { if (n.children.length) zoom(n.id); else pick('task', n.task); } });
      }
      svg.appendChild(g);
      var cx = x, vs = n.children.map(value), sum = vs.reduce(function (a, b) { return a + b; }, 0);
      var own = Math.max(0, v - sum);  // the task's own share stays at the left, unlabelled
      cx += w * own / (v || 1);
      n.children.map(function (c, i) { return [c, vs[i]]; }).sort(function (a, b) { return b[1] - a[1]; })
        .forEach(function (cv) { var cw = w * cv[1] / (v || 1); lay(cv[0], cx, cw, d + 1); cx += cw; });
    }
    // the focus is the crumb above; the bands start one level under it
    var cx = 0, kidsV = focus.children.map(value), ownV = Math.max(0, total - kidsV.reduce(function (a, b) { return a + b; }, 0));
    cx += W * ownV / total;
    focus.children.map(function (c, i) { return [c, kidsV[i]]; }).sort(function (a, b) { return b[1] - a[1]; })
      .forEach(function (cv) { var w = W * cv[1] / total; lay(cv[0], cx, w, 0); cx += w; });
    if (ownV) svg.appendChild(el('svg:rect', {x: 0.5, y: 1, width: Math.max(0.5, W * ownV / total - 1), height: bandH * bands - 2,
                                              rx: 3, 'class': 'ownshare'}));
    if (ownV && W * ownV / total > 90) svg.appendChild(el('svg:text', {x: 8, y: bandH * 0.66, 'class': 'seglabel muted',
      text: clip((focus.task || focus.name) + ' itself: ' + sizeText(ownV), W * ownV / total / 6.3)}));
    host.appendChild(svg);
  }
  var KIND_TINT = {challenge: '#d4c5f9', bounty: '#fde2a7', pr: '#bfdbfe', job: '#c7f0d8', process: '#fbcfe8',
                   workday: '#fed7aa', weekly: '#e9d5ff', other: '#e5e7eb'};
  function kindTint(k) { return KIND_TINT[k] || '#e5e7eb'; }
  function titleOf(t) {  // the title without the task id it often starts with ("B90: ...", "Bounty B90 · ...")
    var id = t.task.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return (t.title || '').replace(new RegExp('^\\W*(bounty|challenge)?\\s*' + id + '\\s*[:·—-]?\\s*', 'i'), '');
  }
  function plural(n, w) { return n + ' ' + w + (n === 1 ? '' : 's'); }
  function clip(s, n) { n = Math.floor(n); return s.length > n ? s.slice(0, Math.max(1, n - 1)) + '…' : s; }
  function sizeText(v) {
    return state.size === 'tokens' ? fmt(v) + ' tokens' : state.size === 'time' ? mins(v) : v + ' contributions';
  }
  function mins(sec) { sec = +sec || 0; return sec >= 5400 ? (sec / 3600).toFixed(1) + ' h' : Math.round(sec / 60) + ' min'; }
  function zoom(id) {
    state.focus = id;
    var n = tree().byId[id];
    if (n && n.task) state.open[n.task] = true;
    icicle(); grid();
    if (n && n.task) pick('task', n.task);
  }

  // ------------------------------------------------------------ grid: tasks x members, the cell = a little bar graph
  function cols() {
    var used = {};
    L.contributions.forEach(function (c) { used[c.member] = 1; });
    return L.members.filter(function (m) { return used[m.member]; })
      .sort(function (a, b) { return KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind) || b.tasks - a.tasks; });
  }
  function matches(t) {
    if (!state.q) return true;
    var q = state.q;
    if ((t.task + ' ' + t.title + ' ' + t.members).toLowerCase().indexOf(q) >= 0) return true;
    return L.contributions.some(function (c) { return c.task === t.task && (c.what || '').toLowerCase().indexOf(q) >= 0; });
  }
  function visibleRows() {
    var T = tree(), focus = T.byId[state.focus] || T.top, out = [];
    var hit = {};
    L.tasks.forEach(function (t) { if (t.kind !== 'post' && matches(t)) hit[t.task] = 1; });
    function shows(id) { return hit[id] || below(id).some(function (k) { return hit[k]; }); }
    function add(n, depth) {
      if (!shows(n.task)) return;
      var open = !!state.open[n.task] || (state.q && n.children.some(function (c) { return shows(c.task); }));
      out.push({t: L.byTask[n.task], depth: depth, open: open, parts: n.children.length});
      if (open) n.children.slice().sort(byLast).forEach(function (c) { add(c, depth + 1); });
    }
    function byLast(a, b) { return (lastOf(b.task) || '').localeCompare(lastOf(a.task) || ''); }
    var starts = focus.task ? [focus] : focus.id === '*' ? focus.children.reduce(function (a, k) { return a.concat(k.children); }, [])
                                                          : focus.children;
    starts.sort(byLast).forEach(function (n) { add(n, 0); });
    return out.slice(0, 500);
  }
  function lastOf(task) {
    if (!L.lastAll) L.lastAll = {};
    if (!(task in L.lastAll)) {
      L.lastAll[task] = [task].concat(below(task)).reduce(function (a, k) { return ((L.byTask[k] || {}).last || '') > a ? L.byTask[k].last : a; }, '');
    }
    return L.lastAll[task];
  }
  function cellIndex() {
    if (L.cells) return L.cells;
    var cells = {};
    function at(task, member) { var k = task + '\u0001' + member; return cells[k] = cells[k] || {roles: {}, n: 0, tokens: 0, seconds: 0, runs: 0}; }
    L.contributions.forEach(function (c) {
      var x = at(c.task, c.member); x.roles[c.role] = (x.roles[c.role] || 0) + 1; x.n++;
      if (c.via) { x.via = x.via || {}; x.via[c.via] = (x.via[c.via] || 0) + 1; }
    });
    (L.spend || []).forEach(function (s) {
      if (!s.task) return;
      var x = at(s.task, s.member); x.tokens += +s.tokens || 0; x.seconds += +s.seconds || 0; x.runs += +s.runs || 0;
    });
    L.cells = cells;
    return cells;
  }
  function cellFor(task, member, withParts) {  // a closed big task shows its parts' work too, drawn lighter
    var cells = cellIndex(), own = cells[task + '\u0001' + member], parts = null;
    if (withParts) below(task).forEach(function (k) {
      var x = cells[k + '\u0001' + member];
      if (!x) return;
      parts = parts || {roles: {}, n: 0, tokens: 0, seconds: 0, runs: 0};
      Object.keys(x.roles).forEach(function (r) { parts.roles[r] = (parts.roles[r] || 0) + x.roles[r]; });
      parts.n += x.n; parts.tokens += x.tokens; parts.seconds += x.seconds; parts.runs += x.runs;
    });
    return own || parts ? {own: own || {roles: {}, n: 0, tokens: 0, seconds: 0, runs: 0}, parts: parts} : null;
  }
  function unitOf(m) { return m.member === 'chatgpt' ? 'tokens' : 'seconds'; }
  function grid() {
    var g = document.getElementById('grid');
    g.textContent = '';
    var cs = cols(), rows = visibleRows();
    if (window.LedgerHUD) return window.LedgerHUD.render(L, cs, rows.map(function (r) { return r.t; }), ROLE_COLOR, pick, fmt);
    var cw = 46, rh = 26, lw = 300, top = 96, sw = 150;
    var data = rows.map(function (r) {
      return cs.map(function (m) { return cellFor(r.t.task, m.member, r.parts && !r.open); });
    });
    // bar scales, computed from what is on screen: work = contributions, spend per unit (tokens for ChatGPT, time else)
    var maxN = 1, maxU = {tokens: 1, seconds: 1}, maxT = {tokens: 1, seconds: 1};
    data.forEach(function (row, ri) {
      row.forEach(function (c, i) {
        if (!c) return;
        var u = unitOf(cs[i]);
        maxN = Math.max(maxN, c.own.n + (c.parts ? c.parts.n : 0));
        maxU[u] = Math.max(maxU[u], c.own[u] + (c.parts ? c.parts[u] : 0));
      });
      var t = rows[ri].t, all = rows[ri].parts && !rows[ri].open;
      maxT.tokens = Math.max(maxT.tokens, +(all ? t.tokens_all : t.tokens) || 0);
      maxT.seconds = Math.max(maxT.seconds, +(all ? t.seconds_all : t.seconds) || 0);
    });
    var W = lw + cs.length * cw + sw + 20;
    var svg = el('svg:svg', {width: W, height: top + rows.length * rh + 10, 'class': 'gridsvg'});
    var kindAt = null, nk = 0;
    cs.forEach(function (m, i) {
      var x = lw + i * cw + cw / 2;
      if (m.kind !== kindAt) {
        kindAt = m.kind;
        svg.appendChild(el('svg:line', {x1: lw + i * cw, x2: lw + i * cw, y1: 4, y2: top + rows.length * rh, 'class': 'kindline'}));
        svg.appendChild(el('svg:text', {x: lw + i * cw + 3, y: 12 + 12 * (nk++ % 2), 'class': 'kindlabel', text: KIND_NAME[m.kind]}));
      }
      var t = el('svg:text', {x: x, y: top - 6, transform: 'rotate(-55 ' + x + ' ' + (top - 6) + ')', 'class': 'collabel',
                              fill: FAM_COLOR[m.member] || 'currentColor', tabindex: '0', text: m.name});
      t.addEventListener('click', function () { pick('member', m.member); });
      svg.appendChild(t);
    });
    var sx = lw + cs.length * cw + 12;
    svg.appendChild(el('svg:line', {x1: sx - 6, x2: sx - 6, y1: 4, y2: top + rows.length * rh, 'class': 'kindline'}));
    svg.appendChild(el('svg:text', {x: sx, y: top - 26, 'class': 'kindlabel', text: 'Spend on the task'}));
    svg.appendChild(el('svg:text', {x: sx, y: top - 12, 'class': 'small', text: 'tokens · time'}));
    rows.forEach(function (r, ri) {
      var t = r.t, y = top + ri * rh, ind = 14 * r.depth;
      var row = el('svg:g', {'class': 'row' + (r.depth ? ' sub' : ''), tabindex: '0', role: 'row',
                             'aria-level': String(r.depth + 1), 'aria-label': t.task + ' ' + (t.title || '') +
                             (r.parts ? (r.open ? ', open, ' : ', closed, ') + plural(r.parts, 'part') : '')});
      if (r.parts) row.setAttribute('aria-expanded', String(r.open));
      row.appendChild(el('svg:rect', {x: 0, y: y, width: W, height: rh, 'class': 'rowbg'}));
      for (var d = 0; d < r.depth; d++) {
        row.appendChild(el('svg:line', {x1: 9 + 14 * d, x2: 9 + 14 * d, y1: y, y2: y + rh, 'class': 'guide'}));
      }
      if (r.parts) {  // a caret drawn from two strokes; it turns as the task opens
        var cx0 = ind + 9, cy0 = y + rh / 2;
        var caret = el('svg:path', {d: r.open ? 'M' + (cx0 - 4) + ',' + (cy0 - 2) + 'l4,4l4,-4' : 'M' + (cx0 - 2) + ',' + (cy0 - 4) + 'l4,4l-4,4',
                                     'class': 'caret'});
        row.appendChild(caret);
        var ctl = el('svg:rect', {x: ind, y: y, width: 18, height: rh, 'class': 'hit'});
        ctl.appendChild(el('svg:title', {text: (r.open ? 'Close ' : 'Open ') + t.task + ': ' + plural(r.parts, 'part')}));
        ctl.addEventListener('click', function (e) { e.stopPropagation(); toggle(t.task); });
        row.appendChild(ctl);
      }
      row.appendChild(el('svg:rect', {x: ind + 20, y: y + 6, width: 6, height: rh - 12, rx: 2, fill: kindTint(t.kind)}));
      row.appendChild(el('svg:text', {x: ind + 30, y: y + rh * 0.66, 'class': 'tasklabel' + (r.parts ? ' big' : ''),
                                      text: clip(t.task + '  ' + titleOf(t), (lw - ind - 40) / 6.6) }));
      if (r.parts) row.appendChild(el('svg:text', {x: lw - 6, y: y + rh * 0.66, 'class': 'partcount', 'text-anchor': 'end',
                                                   text: r.parts + (r.open ? ' ▾' : ' ▸')}));
      cs.forEach(function (m, i) {
        var c = data[ri][i];
        if (!c) return;
        var x0 = lw + i * cw + 4, bw = cw - 8, u = unitOf(m);
        var tip = m.name + ' on ' + t.task + ': ' + c.own.n + ' contributions' + roleText(c.own.roles) + viaText(c.own.via) +
          (c.own[u] ? ' · ' + (u === 'tokens' ? fmt(c.own.tokens) + ' tokens, ' : '') + mins(c.own.seconds) + ' over ' + c.own.runs.toFixed(1) + ' runs' : '') +
          (c.parts ? '\nin its parts: ' + c.parts.n + ' contributions' + (c.parts[u] ? ', ' + (u === 'tokens' ? fmt(c.parts.tokens) + ' tokens, ' : '') + mins(c.parts.seconds) : '') : '');
        if (window.LEDGER_CELL) {  // a look may draw the cell its own way (HUD kits): same data, its own shapes
          var drawn = window.LEDGER_CELL({cx: x0 + bw / 2, cy: y + rh / 2, r: 8, roles: c.own.n ? c.own.roles : c.parts.roles,
                                         total: c.own.n || c.parts.n, member: m, task: t, spend: c,
                                         color: function (k) { return ROLE_COLOR[k] || '#888'; }, el: el});
          if (drawn) { drawn.appendChild(el('svg:title', {text: tip})); row.appendChild(drawn); return; }
        }
        // top bar: what they did, one segment per role, length = contributions on the same scale for every cell
        var bx = x0;
        [['own', 1], ['parts', 0.45]].forEach(function (p) {
          var part = c[p[0]];
          if (!part) return;
          Object.keys(part.roles).sort().forEach(function (k) {
            var w = Math.max(1.5, bw * part.roles[k] / maxN);
            row.appendChild(el('svg:rect', {x: bx, y: y + 5, width: w, height: 7, fill: ROLE_COLOR[k] || '#888', 'fill-opacity': p[1]}));
            bx += w;
          });
        });
        // bottom bar: what it cost, length = this member's tokens (ChatGPT) or time against the most on screen
        var spend = c.own[u], spendP = c.parts ? c.parts[u] : 0;
        if (spend || spendP) {
          var fam = FAM_COLOR[m.member] || '#555';
          row.appendChild(el('svg:rect', {x: x0, y: y + 15, width: bw, height: 5, 'class': 'track'}));
          var w1 = spend ? Math.max(1.5, bw * spend / maxU[u]) : 0;
          if (w1) row.appendChild(el('svg:rect', {x: x0, y: y + 15, width: w1, height: 5, fill: fam}));
          if (spendP) row.appendChild(el('svg:rect', {x: x0 + w1, y: y + 15, width: Math.max(1.5, bw * spendP / maxU[u]), height: 5, fill: fam, 'fill-opacity': 0.4}));
        }
        var hit = el('svg:rect', {x: x0 - 2, y: y + 2, width: bw + 4, height: rh - 4, 'class': 'hit'});
        hit.appendChild(el('svg:title', {text: tip}));
        row.appendChild(hit);
      });
      // the task's own spend, tokens then time (with its parts while it is closed)
      var all = r.parts && !r.open, tok = +(all ? t.tokens_all : t.tokens) || 0, sec = +(all ? t.seconds_all : t.seconds) || 0;
      [['tokens', tok, FAM_COLOR.chatgpt, fmt(tok)], ['seconds', sec, '#6b7280', mins(sec)]].forEach(function (b, k) {
        if (!b[1]) return;
        var w = Math.max(1.5, 70 * b[1] / maxT[b[0]]);
        row.appendChild(el('svg:rect', {x: sx, y: y + 5 + k * 9, width: w, height: 6, rx: 1, fill: b[2]}));
        row.appendChild(el('svg:text', {x: sx + w + 4, y: y + 11 + k * 9, 'class': 'barval', text: b[3]}));
      });
      row.addEventListener('click', function () { pick('task', t.task); });
      row.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') pick('task', t.task);
        if (e.key === 'ArrowRight' && r.parts && !r.open) toggle(t.task);
        if (e.key === 'ArrowLeft' && r.parts && r.open) toggle(t.task);
        if (e.key === 'ArrowDown' && row.nextSibling) { e.preventDefault(); row.nextSibling.focus(); }
        if (e.key === 'ArrowUp' && row.previousSibling && row.previousSibling.classList && row.previousSibling.classList.contains('row')) {
          e.preventDefault(); row.previousSibling.focus();
        }
      });
      svg.appendChild(row);
    });
    g.appendChild(svg);
  }
  function viaText(via) {
    if (!via) return '';
    return '\nran here: ' + Object.keys(via).map(function (v) { return ((L.byMember[v] || {}).name || v) + ' ' + via[v]; }).join(', ');
  }
  function roleText(roles) {
    var k = Object.keys(roles);
    return k.length ? ' (' + k.map(function (r) { return r + ' ' + roles[r]; }).join(', ') + ')' : '';
  }
  function toggle(task) {
    state.open[task] = !state.open[task];
    grid();
    var n = document.querySelector('.row[aria-label^="' + task.replace(/"/g, '') + ' "]');
    if (n) n.focus();
  }

  // ------------------------------------------------------------ side panel
  function tab(name) {
    state.tab = name;
    Array.prototype.forEach.call(document.querySelectorAll('[role=tab]'), function (b) {
      b.setAttribute('aria-selected', String(b.getAttribute('data-tab') === name));
    });
    var p = document.getElementById('pane');
    p.textContent = '';
    if (name === 'members') return membersPane(p);
    if (name === 'about') return aboutPane(p);
    return detailPane(p);
  }
  function pick(kind, id) { if (window.LedgerHUD) window.LedgerHUD.picked(kind, id); state.pick = {kind: kind, id: id}; tab('detail'); }

  function membersPane(p) {
    KIND_ORDER.forEach(function (k) {
      var ms = L.members.filter(function (m) { return m.kind === k; })
        .sort(function (a, b) { return b.tasks - a.tasks || a.name.localeCompare(b.name); });
      if (!ms.length) return;
      var det = el('details', ['human', 'cloud-ai', 'machine'].indexOf(k) >= 0 ? {open: ''} : {});
      det.appendChild(el('summary', {text: KIND_NAME[k] + ' (' + ms.length + ')'}));
      if (k === 'community') det.appendChild(el('p', {'class': 'note', text: 'From here down, work counts toward the machine it ran on; each still lists its own tasks.'}));
      var ul = el('ul', {'class': 'mlist'});
      ms.forEach(function (m) {
        var b = el('button', {'class': 'mbtn', type: 'button'});
        b.appendChild(el('span', {'class': 'mname', text: m.name}));
        b.appendChild(el('span', {'class': 'mcount', text: +m.tasks ? m.tasks + ' tasks' : '—'}));
        b.addEventListener('click', function () { pick('member', m.member); });
        ul.appendChild(el('li', {}, [b]));
      });
      det.appendChild(ul);
      p.appendChild(det);
    });
  }

  function detailPane(p) {
    if (!state.pick) { p.appendChild(el('p', {text: 'Pick a task row or a member.'})); return; }
    if (state.pick.kind === 'member') {
      var m = L.byMember[state.pick.id];
      p.appendChild(el('h2', {text: m.name}));
      p.appendChild(el('p', {'class': 'small', text: KIND_NAME[m.kind] + (m.boxes ? ' · where: ' + m.boxes.replace(/\|/g, ', ') : '')}));
      p.appendChild(el('p', {text: m.line || ''}));
      var al = L.aliases.filter(function (a) { return a.member === m.member && a.alias !== m.member; });
      if (al.length) p.appendChild(el('p', {'class': 'small', text: 'Also appears as: ' + al.map(function (a) { return a.alias; }).join(', ')}));
      var mine = L.contributions.filter(function (c) { return c.member === m.member || c.via === m.member; });
      if (m.kind === 'machine') {
        var ran = {};
        mine.forEach(function (c) { if (c.via) ran[c.via] = (ran[c.via] || 0) + 1; });
        var names = Object.keys(ran).sort(function (a, b) { return ran[b] - ran[a]; });
        if (names.length) p.appendChild(el('p', {'class': 'small', text: 'What ran here: ' + names.map(function (v) {
          return ((L.byMember[v] || {}).name || v) + ' (' + ran[v] + ')'; }).join(', ')}));
      }
      var byTask = {};
      mine.forEach(function (c) { (byTask[c.task] = byTask[c.task] || []).push(c); });
      p.appendChild(el('h3', {text: Object.keys(byTask).length + ' tasks'}));
      var maxMine = Object.keys(byTask).reduce(function (a, t) {
        var c = cellFor(t, m.member, false); return Math.max(a, c ? c.own[unitOf(m)] : 0);
      }, 1);
      var ul = el('ul', {'class': 'tlist'});
      Object.keys(byTask).sort(function (a, b) {
        return (byTask[b][byTask[b].length - 1].at || '').localeCompare(byTask[a][byTask[a].length - 1].at || '');
      }).slice(0, 200).forEach(function (t) {
        var roles = Array.from(new Set(byTask[t].map(function (c) { return c.role; })));
        var b = el('button', {'class': 'tbtn', type: 'button'});
        b.appendChild(el('span', {text: t + ' ' + ((L.byTask[t] || {}).title || '').slice(0, 48)}));
        var sc = cellFor(t, m.member, false), u = unitOf(m);
        if (sc && sc.own[u]) {
          b.appendChild(el('span', {'class': 'ptrack'}, [el('span', {'class': 'pbar', style: 'background:' +
            (FAM_COLOR[m.member] || '#555') + ';width:' + Math.max(2, 100 * sc.own[u] / maxMine) + '%'})]));
          b.appendChild(el('span', {'class': 'mcount', text: u === 'tokens' ? fmt(sc.own.tokens) + ' tokens' : mins(sc.own.seconds)}));
        }
        roles.forEach(function (r) { b.appendChild(el('span', {'class': 'chip', style: '--c:' + ROLE_COLOR[r], text: r})); });
        b.addEventListener('click', function () { pick('task', t); });
        ul.appendChild(el('li', {}, [b]));
      });
      p.appendChild(ul);
      return;
    }
    var t = L.byTask[state.pick.id] || {task: state.pick.id};
    var path = el('nav', {'class': 'crumbs small', 'aria-label': 'Tasks that hold this one'});
    trail(t.task).slice(0, -1).forEach(function (n) {
      var b = el('button', {'class': 'crumb', type: 'button', text: n.task || n.name});
      b.addEventListener('click', function () { if (n.task) pick('task', n.task); zoom(n.id); });
      path.appendChild(b);
    });
    p.appendChild(path);
    p.appendChild(el('h2', {text: t.task}));
    if (t.title) p.appendChild(el('p', {text: t.title}));
    var sub = below(t.task);
    // what each member spent on it: own (solid) and in its parts (faded), one bar per cloud AI per unit
    var spendRows = L.members.filter(function (m) { return m.kind === 'cloud-ai'; }).map(function (m) {
      var own = cellFor(t.task, m.member, false), all = cellFor(t.task, m.member, true), u = unitOf(m);
      return {m: m, u: u, own: own ? own.own[u] : 0, parts: all && all.parts ? all.parts[u] : 0,
              runs: (own ? own.own.runs : 0) + (all && all.parts ? all.parts.runs : 0),
              tok: (own ? own.own.tokens : 0) + (all && all.parts ? all.parts.tokens : 0),
              sec: (own ? own.own.seconds : 0) + (all && all.parts ? all.parts.seconds : 0)};
    }).filter(function (r) { return r.own || r.parts; });
    if (spendRows.length) {
      p.appendChild(el('h3', {text: 'What each spent' + (sub.length ? ' (with the ' + plural(sub.length, 'task') + ' under it)' : '')}));
      var maxBy = {};
      spendRows.forEach(function (r) { maxBy[r.u] = Math.max(maxBy[r.u] || 1, r.own + r.parts); });
      var W = 300, svg = el('svg:svg', {viewBox: '0 0 ' + W + ' ' + (spendRows.length * 30), 'class': 'spendsvg', role: 'img',
                                       'aria-label': 'Spend by member on ' + t.task});
      spendRows.forEach(function (r, i) {
        var y = i * 30, bw = 170, fam = FAM_COLOR[r.m.member] || '#555';
        svg.appendChild(el('svg:text', {x: 0, y: y + 13, 'class': 'barname', fill: fam, text: r.m.name}));
        var w1 = bw * r.own / maxBy[r.u], w2 = bw * r.parts / maxBy[r.u];
        svg.appendChild(el('svg:rect', {x: 70, y: y + 4, width: bw, height: 11, 'class': 'track'}));
        if (w1) svg.appendChild(el('svg:rect', {x: 70, y: y + 4, width: Math.max(1.5, w1), height: 11, rx: 2, fill: fam}));
        if (w2) svg.appendChild(el('svg:rect', {x: 70 + w1, y: y + 4, width: Math.max(1.5, w2), height: 11, rx: 2, fill: fam, 'fill-opacity': 0.4}));
        svg.appendChild(el('svg:text', {x: 70, y: y + 27, 'class': 'barval',
          text: (r.tok ? fmt(r.tok) + ' tokens · ' : '') + mins(r.sec) + ' · ' + r.runs.toFixed(1) + ' runs'}));
      });
      p.appendChild(svg);
      p.appendChild(el('p', {'class': 'note', text: 'A run\'s spend is shared evenly over the tasks it touched on that box while it ran (rows/spend.csv). Claude cloud threads have no meter yet.'}));
    }
    var parts = (L.kids[t.task] || []).map(function (k) { return L.byTask[k]; });
    if (parts.length) {
      p.appendChild(el('h3', {text: plural(parts.length, 'part') + ', biggest first'}));
      var pv = function (x) { var n = tree().byId[x.task]; return n ? value(n) : 0; };
      parts.sort(function (a, b) { return pv(b) - pv(a); });
      var top = Math.max.apply(null, parts.map(pv).concat([1]));
      var ul = el('ul', {'class': 'tlist'});
      parts.forEach(function (x) {
        var b = el('button', {'class': 'tbtn part', type: 'button'});
        b.appendChild(el('span', {text: x.task + ' ' + clip(titleOf(x), 40) + (+x.parts ? '  (' + plural(+x.parts, 'part') + ')' : '')}));
        var bar = el('span', {'class': 'pbar', style: 'width:' + Math.max(2, 100 * pv(x) / top) + '%'});
        b.appendChild(el('span', {'class': 'ptrack'}, [bar]));
        b.appendChild(el('span', {'class': 'mcount', text: sizeText(pv(x))}));
        b.addEventListener('click', function () { pick('task', x.task); });
        ul.appendChild(el('li', {}, [b]));
      });
      p.appendChild(ul);
      var zb = el('button', {'class': 'link', type: 'button', text: 'Zoom the tree into ' + t.task});
      zb.addEventListener('click', function () { zoom(t.task); });
      p.appendChild(zb);
    }
    var cs = L.contributions.filter(function (c) { return c.task === t.task; })
      .sort(function (a, b) { return (a.at || '~').localeCompare(b.at || '~'); });
    p.appendChild(el('h3', {text: 'Who did what (' + cs.length + ')'}));
    var ol = el('ol', {'class': 'who'});
    cs.forEach(function (c) {
      var m = L.byMember[c.member] || {name: c.member};
      var li = el('li', {style: '--c:' + (ROLE_COLOR[c.role] || '#888')});
      li.appendChild(el('span', {'class': 'when', text: (c.at || 'undated').replace('T', ' ').slice(0, 16)}));
      li.appendChild(el('b', {text: m.name}));
      if (c.via) li.appendChild(el('span', {'class': 'small', text: ' via ' + ((L.byMember[c.via] || {}).name || c.via)}));
      li.appendChild(el('span', {'class': 'chip', style: '--c:' + (ROLE_COLOR[c.role] || '#888'), text: c.role}));
      if (c.box) li.appendChild(el('span', {'class': 'small', text: ' on ' + c.box + (c.surface ? ' (' + c.surface + ')' : '')}));
      li.appendChild(el('div', {'class': 'what', text: c.what || ''}));
      li.appendChild(el('div', {'class': 'ref', text: c.source + ': ' + (c.ref || '')}));
      ol.appendChild(li);
    });
    p.appendChild(ol);
  }

  function aboutPane(p) {
    p.appendChild(el('p', {text: 'One roster: three cloud AIs (each one member whatever box or surface it runs on) and the machines (DERPY, BEAST, the GitHub runners), with the communities, local models, tools and plain code that run on them. Off the cloud, the machine is the unit of work: a community voice, local model, tool or script counts toward the machine it ran on, and is named beside it.'}));
    p.appendChild(el('p', {text: 'Usage is kept for the three cloud AIs only: tokens where the tool prints them, time worked otherwise, and bytes written to the team folder as bandwidth.'}));
    p.appendChild(el('p', {text: 'Every rule here is a row in modules/team-ledger/rows: who is who (members, aliases, families), what counts as a task (task_ids), what was done (roles), and where usage comes from (meters).'}));
    if (L.meta) p.appendChild(el('p', {'class': 'small', text: 'Built from: ' + (L.meta.built_from || '')}));
  }
})();
