/* Team ledger page: usage for the three cloud AIs, then every task by every member, drawn from window.LEDGER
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
  var KIND_ORDER = ['human', 'cloud-ai', 'community', 'local-model', 'tool', 'code'];
  var KIND_NAME = {'human': 'Our human', 'cloud-ai': 'Cloud AIs', 'community': 'Communities', 'local-model': 'Local models',
                   'tool': 'Tools', 'code': 'Plain code'};
  var ROLE_COLOR = {built: '#2563eb', reviewed: '#9333ea', judged: '#c026d3', challenged: '#db2777', tested: '#0d9488',
                    published: '#0891b2', claimed: '#ca8a04', 'handed off': '#ea580c', received: '#a16207',
                    reported: '#64748b'};
  var FAM_COLOR = {claude: '#c2410c', chatgpt: '#047857', gemini: '#1d4ed8'};
  var state = {q: '', tab: 'members', pick: null};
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
    usage(); legend(); grid(); tab('members');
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
  }

  // ------------------------------------------------------------ grid: tasks x members, the cell = what they did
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
  function grid() {
    var g = document.getElementById('grid');
    g.textContent = '';
    var cs = cols();
    var ts = L.tasks.filter(function (t) { return t.kind !== 'post' && matches(t); })
      .sort(function (a, b) { return (b.last || '').localeCompare(a.last || '') || b.contributions - a.contributions; })
      .slice(0, 400);
    var cw = 30, rh = 22, lw = 260, top = 96;
    var svg = el('svg:svg', {width: lw + cs.length * cw + 60, height: top + ts.length * rh + 10, 'class': 'gridsvg'});
    var kindAt = null, nk = 0;
    cs.forEach(function (m, i) {
      var x = lw + i * cw + cw / 2;
      if (m.kind !== kindAt) {
        kindAt = m.kind;
        svg.appendChild(el('svg:line', {x1: lw + i * cw, x2: lw + i * cw, y1: 4, y2: top + ts.length * rh, 'class': 'kindline'}));
        svg.appendChild(el('svg:text', {x: lw + i * cw + 3, y: 12 + 12 * (nk++ % 2), 'class': 'kindlabel', text: KIND_NAME[m.kind]}));
      }
      var t = el('svg:text', {x: x, y: top - 6, transform: 'rotate(-55 ' + x + ' ' + (top - 6) + ')', 'class': 'collabel',
                              fill: FAM_COLOR[m.member] || 'currentColor', tabindex: '0', text: m.name});
      t.addEventListener('click', function () { pick('member', m.member); });
      svg.appendChild(t);
    });
    var cellsBy = {};
    L.contributions.forEach(function (c) {
      var k = c.task + '\u0001' + c.member;
      (cellsBy[k] = cellsBy[k] || []).push(c);
    });
    ts.forEach(function (t, r) {
      var y = top + r * rh;
      var row = el('svg:g', {'class': 'row', tabindex: '0', role: 'row', 'aria-label': t.task + ' ' + t.title});
      row.appendChild(el('svg:rect', {x: 0, y: y, width: lw + cs.length * cw, height: rh, 'class': 'rowbg'}));
      row.appendChild(el('svg:text', {x: 6, y: y + rh * 0.68, 'class': 'tasklabel',
                                      text: (t.task + '  ' + (t.title || '')).slice(0, 40)}));
      cs.forEach(function (m, i) {
        var cs_ = cellsBy[t.task + '\u0001' + m.member];
        if (!cs_) return;
        var roles = {};
        cs_.forEach(function (c) { roles[c.role] = (roles[c.role] || 0) + 1; });
        var keys = Object.keys(roles), cx = lw + i * cw + cw / 2, cy = y + rh / 2, rad = 8;
        if (window.LEDGER_CELL) {  // a look may draw the cell its own way (HUD kits): same data, its own shapes
          var drawn = window.LEDGER_CELL({cx: cx, cy: cy, r: rad, roles: roles, total: cs_.length, member: m, task: t,
                                         color: function (k) { return ROLE_COLOR[k] || '#888'; }, el: el});
          if (drawn) { row.appendChild(drawn); return; }
        }
        // a small pie of roles: each slice's angle = its share, computed here
        var a0 = -Math.PI / 2, tot = cs_.length;
        keys.forEach(function (k) {
          var a1 = a0 + 2 * Math.PI * roles[k] / tot;
          var path = keys.length === 1 ? null :
            'M' + cx + ',' + cy + 'L' + (cx + rad * Math.cos(a0)) + ',' + (cy + rad * Math.sin(a0)) +
            'A' + rad + ',' + rad + ' 0 ' + (a1 - a0 > Math.PI ? 1 : 0) + ' 1 ' + (cx + rad * Math.cos(a1)) + ',' + (cy + rad * Math.sin(a1)) + 'Z';
          row.appendChild(path ? el('svg:path', {d: path, fill: ROLE_COLOR[k] || '#888'}) :
            el('svg:circle', {cx: cx, cy: cy, r: rad, fill: ROLE_COLOR[k] || '#888'}));
          a0 = a1;
        });
        var hit = el('svg:circle', {cx: cx, cy: cy, r: rad + 2, 'class': 'hit'});
        hit.appendChild(el('svg:title', {text: m.name + ' on ' + t.task + ': ' + keys.map(function (k) { return k + ' ' + roles[k]; }).join(', ')}));
        row.appendChild(hit);
      });
      row.addEventListener('click', function () { pick('task', t.task); });
      row.addEventListener('keydown', function (e) { if (e.key === 'Enter') pick('task', t.task); });
      svg.appendChild(row);
    });
    g.appendChild(svg);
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
  function pick(kind, id) { state.pick = {kind: kind, id: id}; tab('detail'); }

  function membersPane(p) {
    KIND_ORDER.forEach(function (k) {
      var ms = L.members.filter(function (m) { return m.kind === k; })
        .sort(function (a, b) { return b.tasks - a.tasks || a.name.localeCompare(b.name); });
      if (!ms.length) return;
      var det = el('details', k === 'local-model' ? {} : {open: ''});
      det.appendChild(el('summary', {text: KIND_NAME[k] + ' (' + ms.length + ')'}));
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
      var mine = L.contributions.filter(function (c) { return c.member === m.member; });
      var byTask = {};
      mine.forEach(function (c) { (byTask[c.task] = byTask[c.task] || []).push(c); });
      p.appendChild(el('h3', {text: Object.keys(byTask).length + ' tasks'}));
      var ul = el('ul', {'class': 'tlist'});
      Object.keys(byTask).sort(function (a, b) {
        return (byTask[b][byTask[b].length - 1].at || '').localeCompare(byTask[a][byTask[a].length - 1].at || '');
      }).slice(0, 200).forEach(function (t) {
        var roles = Array.from(new Set(byTask[t].map(function (c) { return c.role; })));
        var b = el('button', {'class': 'tbtn', type: 'button'});
        b.appendChild(el('span', {text: t + ' ' + ((L.byTask[t] || {}).title || '').slice(0, 48)}));
        roles.forEach(function (r) { b.appendChild(el('span', {'class': 'chip', style: '--c:' + ROLE_COLOR[r], text: r})); });
        b.addEventListener('click', function () { pick('task', t); });
        ul.appendChild(el('li', {}, [b]));
      });
      p.appendChild(ul);
      return;
    }
    var t = L.byTask[state.pick.id] || {task: state.pick.id};
    p.appendChild(el('h2', {text: t.task}));
    if (t.title) p.appendChild(el('p', {text: t.title}));
    if (t.part_of) {
      var up = el('button', {'class': 'link', type: 'button', text: 'part of ' + t.part_of});
      up.addEventListener('click', function () { pick('task', t.part_of); });
      p.appendChild(up);
    }
    var parts = L.tasks.filter(function (x) { return x.part_of === t.task; });
    if (parts.length) p.appendChild(el('p', {'class': 'small', text: 'Parts: ' + parts.map(function (x) { return x.task; }).join(', ')}));
    var cs = L.contributions.filter(function (c) { return c.task === t.task; })
      .sort(function (a, b) { return (a.at || '~').localeCompare(b.at || '~'); });
    p.appendChild(el('h3', {text: 'Who did what (' + cs.length + ')'}));
    var ol = el('ol', {'class': 'who'});
    cs.forEach(function (c) {
      var m = L.byMember[c.member] || {name: c.member};
      var li = el('li', {style: '--c:' + (ROLE_COLOR[c.role] || '#888')});
      li.appendChild(el('span', {'class': 'when', text: (c.at || 'undated').replace('T', ' ').slice(0, 16)}));
      li.appendChild(el('b', {text: m.name}));
      li.appendChild(el('span', {'class': 'chip', style: '--c:' + (ROLE_COLOR[c.role] || '#888'), text: c.role}));
      if (c.box) li.appendChild(el('span', {'class': 'small', text: ' on ' + c.box + (c.surface ? ' (' + c.surface + ')' : '')}));
      li.appendChild(el('div', {'class': 'what', text: c.what || ''}));
      li.appendChild(el('div', {'class': 'ref', text: c.source + ': ' + (c.ref || '')}));
      ol.appendChild(li);
    });
    p.appendChild(ol);
  }

  function aboutPane(p) {
    p.appendChild(el('p', {text: 'One roster: three cloud AIs (each one member whatever box or surface it runs on), seven communities, local models, tools and plain code. Boxes are where work happened, never who did it.'}));
    p.appendChild(el('p', {text: 'Usage is kept for the three cloud AIs only: tokens where the tool prints them, time worked otherwise, and bytes written to the team folder as bandwidth.'}));
    p.appendChild(el('p', {text: 'Every rule here is a row in modules/team-ledger/rows: who is who (members, aliases, families), what counts as a task (task_ids), what was done (roles), and where usage comes from (meters).'}));
    if (L.meta) p.appendChild(el('p', {'class': 'small', text: 'Built from: ' + (L.meta.built_from || '')}));
  }
})();
