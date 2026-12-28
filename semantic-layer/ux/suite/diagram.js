/* The board (B1, diagram-tool behaviors by Codex on BEAST, wired by Claude): the suite's own objects laid out as pieces you can
   align, space, lock, group, nest and connect, the way Visio, Lucidchart, Figma, Miro and draw.io let you. Pieces stand for the
   dashboard's sheets, the view's shelves, the panel's tabs, the top menus and the field chips; lines are the connections the
   suite found in the rows (their ends and direction are read-only, their drawn path is yours) and the ones you draw.
   Everything the person can do is a behavior row (rows/behaviors.csv, ids obj_*): this file holds the board, the named tests
   those rows use and their handlers. The board lives in st.ext.board, so undo, the address and saved views carry it; sheet pieces
   in reading order decide the order of the dashboard's sheets. It shows only in Edit mode. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN, $ = function (q) { return document.querySelector(q); };
  var NS = 'http://www.w3.org/2000/svg', SIZE = { sheet: [160, 80], shelf: [120, 40], panel: [120, 40], menu: [100, 40], chip: [120, 40], box: [120, 40], group: [0, 0] };
  var ROWS = { sheet: 20, shelf: 120, panel: 180, menu: 240, chip: 360 }, GLYPH = { sheet: '▦', shelf: '▭', panel: '▤', menu: '☰', chip: '#', box: '▢', group: '❏' };

  /* ---- the state ---- */
  function peek() { return st.ext && st.ext.board || null; }
  function B() { st.ext = st.ext || {}; if (!st.ext.board) st.ext.board = { on: 0, grid: 0, pitch: 20, snapGrid: 1, snapObj: 1, pieces: {}, lines: [], sel: [], selL: [], n: 0 }; return st.ext.board; }
  var live = function () { var b = peek(); return !!(b && b.on && st.mode === 'edit'); };
  var P = function (id) { var b = peek(); return b && b.pieces[id] || null; };
  var LN = function (id) { var b = peek(); return b && b.lines.filter(function (l) { return l.id === id; })[0] || null; };
  var ids = function () { var b = peek(); return b ? Object.keys(b.pieces) : []; };
  var kids = function (id) { var b = peek(); return ids().filter(function (k) { return b.pieces[k].parent === id; }); };
  function desc(id) { var o = []; kids(id).forEach(function (k) { o.push(k); o = o.concat(desc(k)); }); return o; }
  function inside(id, root) { var p = P(id); while (p) { if (p.id === root) return true; p = P(p.parent); } return false; }
  function eff(c) { var b = peek(), o = b ? b.sel.filter(P) : []; if (c && c.piece && P(c.piece) && o.indexOf(c.piece) < 0) o.push(c.piece); return o; }
  function locked(id) { var p = P(id); while (p) { if (p.locked) return true; p = P(p.parent); } return false; }
  var isBox = function (p) { return p.kind === 'group'; };

  /* ---- geometry ---- */
  function bx(p) { return { l: p.x, t: p.y, r: p.x + p.w, b: p.y + p.h, cx: p.x + p.w / 2, cy: p.y + p.h / 2 }; }
  function shift(set, dx, dy) {   /* move pieces and everything inside them; a drawn bend moves when both its ends do */
    var b = peek(), all = {}; set.forEach(function (id) { all[id] = 1; desc(id).forEach(function (d) { all[d] = 1; }); });
    Object.keys(all).forEach(function (id) { var p = b.pieces[id]; p.x += dx; p.y += dy; });
    b.lines.forEach(function (l) { if (all[l.a] && all[l.b]) l.bends = l.bends.map(function (q) { return [q[0] + dx, q[1] + dy]; }); });
  }
  function refit() {   /* a group is as big as what is in it */
    var b = peek(); ids().filter(function (k) { return isBox(b.pieces[k]); }).sort(function (x, y) { return depth(y) - depth(x); }).forEach(function (k) {
      var ks = kids(k); if (!ks.length) return; var g = b.pieces[k], l = 1e9, t = 1e9, r = -1e9, d = -1e9;
      ks.forEach(function (c) { var q = b.pieces[c]; l = Math.min(l, q.x); t = Math.min(t, q.y); r = Math.max(r, q.x + q.w); d = Math.max(d, q.y + q.h); });
      g.x = l - 12; g.y = t - 26; g.w = r - l + 24; g.h = d - t + 38;
    });
  }
  function depth(id) { var n = 0, p = P(id); while (p && p.parent) { n++; p = P(p.parent); } return n; }
  var port = function (p, name, to) {   /* the point on a piece where a line meets it: a chosen side, or the side facing the other end */
    var q = bx(p); if (!name) { var dx = to[0] - q.cx, dy = to[1] - q.cy; name = Math.abs(dx) * p.h > Math.abs(dy) * p.w ? (dx > 0 ? 'e' : 'w') : (dy > 0 ? 's' : 'n'); }
    return { n: [q.cx, q.t], s: [q.cx, q.b], e: [q.r, q.cy], w: [q.l, q.cy] }[name] || [q.cx, q.cy];
  };
  function path(l) {
    var a = P(l.a), c = P(l.b); if (!a || !c) return [];
    var ca = [bx(a).cx, bx(a).cy], cb = [bx(c).cx, bx(c).cy], first = l.bends[0] || cb, last = l.bends[l.bends.length - 1] || ca;
    return [port(a, l.pa, first)].concat(l.bends, [port(c, l.pb, last)]);
  }
  var segs = function (l) { var q = path(l), o = []; for (var i = 1; i < q.length; i++) o.push([q[i - 1][0], q[i - 1][1], q[i][0], q[i][1]]); return o; };
  function meet(s, t) {
    var d = (s[2] - s[0]) * (t[3] - t[1]) - (s[3] - s[1]) * (t[2] - t[0]); if (!d) return null;
    var u = ((t[0] - s[0]) * (t[3] - t[1]) - (t[1] - s[1]) * (t[2] - t[0])) / d, v = ((t[0] - s[0]) * (s[3] - s[1]) - (t[1] - s[1]) * (s[2] - s[0])) / d;
    return u > .02 && u < .98 && v > .02 && v < .98 ? [s[0] + u * (s[2] - s[0]), s[1] + u * (s[3] - s[1]), s] : null;
  }
  function crossings(l) { var o = []; peek().lines.forEach(function (m) { if (m === l) return; segs(l).forEach(function (s) { segs(m).forEach(function (t) { var x = meet(s, t); if (x) o.push(x); }); }); }); return o; }
  function runAxis(sel) {   /* an evenly spaced row or column of at least two pieces, or null */
    if (sel.length < 2) return null; var ps = sel.map(P), tol = 1.5;
    function check(ax) {
      var c = ps.map(function (p) { return ax === 'x' ? bx(p).cy : bx(p).cx; }); if (Math.max.apply(null, c) - Math.min.apply(null, c) > tol) return false;
      var o = ps.slice().sort(function (p, q) { return ax === 'x' ? p.x - q.x : p.y - q.y; }), gaps = []; for (var i = 1; i < o.length; i++) gaps.push(ax === 'x' ? o[i].x - (o[i - 1].x + o[i - 1].w) : o[i].y - (o[i - 1].y + o[i - 1].h));
      return Math.max.apply(null, gaps) - Math.min.apply(null, gaps) <= tol;
    }
    return check('x') ? 'x' : check('y') ? 'y' : null;
  }
  var sorted = function (sel, ax) { return sel.slice().sort(function (p, q) { return ax === 'x' ? P(p).x - P(q).x : P(p).y - P(q).y; }); };
  function flow(order, ax, gap) {   /* re-lay a run: the first piece stays, the rest follow at `gap` along `ax`, each on the run's centre line */
    var first = P(order[0]), cross = ax === 'x' ? bx(first).cy : bx(first).cx, at = ax === 'x' ? first.x + first.w : first.y + first.h;
    order.slice(1).forEach(function (id) {
      var p = P(id), tx = ax === 'x' ? at + gap : cross - p.w / 2, ty = ax === 'x' ? cross - p.h / 2 : at + gap; shift([id], tx - p.x, ty - p.y); at = ax === 'x' ? p.x + p.w : p.y + p.h;
    });
  }

  /* ---- keeping the board in step with the suite ---- */
  function wanted() {
    var o = [], d = st.ext && st.ext.dash, n = d && d.on && d.sheets.length ? d.sheets.length : 1, sv = S.byId('viz', st.viz);
    for (var i = 0; i < n; i++) { var sh = n > 1 && i !== d.active ? d.sheets[i] : { viz: st.viz }, v = S.byId('viz', sh.viz) || sv; o.push({ id: 'sheet:' + i, kind: 'sheet', title: (v.glyph || '') + ' ' + v.title }); }
    [].slice.call(document.querySelectorAll('#shelves .shelf')).forEach(function (s) { var nm = s.querySelector('.sname'); o.push({ id: 'shelf:' + s.dataset.slot, kind: 'shelf', title: nm ? nm.textContent : s.dataset.slot }); });
    [['fields', 'Fields'], ['views', 'Views'], ['source', 'Source'], ['detail', 'Detail']].forEach(function (t) { o.push({ id: 'panel:' + t[0], kind: 'panel', title: t[1] + ' panel' }); });
    (R().menu || []).map(function (m) { return m.menu; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).forEach(function (m) { o.push({ id: 'menu:' + m, kind: 'menu', title: m }); });
    var seen = {}, use = function (f) { if (f && f !== '-' && S.fieldOf(st.ds, f) && !seen[f]) { seen[f] = 1; o.push({ id: 'chip:' + f, kind: 'chip', title: F.label(S.fieldOf(st.ds, f)), field: f }); } };
    Object.keys(A.last().enc || st.enc).forEach(function (k) { String((A.last().enc || st.enc)[k]).split(',').forEach(use); });
    inferred().forEach(function (l) { use(l.a); use(l.b); });
    return o;
  }
  var R = function () { return S.R; };
  function inferred() { try { return F.links(st.ds).slice(0, 5); } catch (e) { return []; } }
  function place(p) {
    var b = peek(), row = ROWS[p.kind] != null ? ROWS[p.kind] : 460, at = 20, taken = ids().filter(function (k) { return b.pieces[k].kind === p.kind && !b.pieces[k].parent; }).length;
    var perRow = Math.max(3, Math.floor(((($('#board') || {}).clientWidth || 900) - 20) / (p.w + b.pitch)));
    p.x = 20 + (taken % perRow) * (p.w + b.pitch); p.y = row + Math.floor(taken / perRow) * (p.h + b.pitch);
  }
  function sync() {
    var b = peek(); if (!b || !b.on) return; var w = wanted(), have = {};
    w.forEach(function (x) { have[x.id] = 1; var p = b.pieces[x.id]; if (p) { p.title = x.title; return; } p = b.pieces[x.id] = { id: x.id, kind: x.kind, title: x.title, field: x.field, w: SIZE[x.kind][0], h: SIZE[x.kind][1], x: 0, y: 0 }; place(p); });
    ids().forEach(function (k) { var p = b.pieces[k]; if (p.kind !== 'box' && p.kind !== 'group' && !have[k]) { kids(k).forEach(function (c) { b.pieces[c].parent = null; }); delete b.pieces[k]; } });
    b.lines = b.lines.filter(function (l) { return b.pieces[l.a] && b.pieces[l.b] && (l.manual || !l.inferred || false) || (l.inferred && b.pieces[l.a] && b.pieces[l.b]); });
    var want = {}; inferred().forEach(function (k) { var id = 'inf:' + k.a + '>' + k.b; want[id] = 1; if (!LN(id) && b.pieces['chip:' + k.a] && b.pieces['chip:' + k.b]) b.lines.push({ id: id, a: 'chip:' + k.a, b: 'chip:' + k.b, pa: null, pb: null, bends: [], label: '', ea: '', eb: '', jump: 0, manual: 0, inferred: 1, link: { a: k.a, b: k.b, how: k.how } }); });
    b.lines = b.lines.filter(function (l) { return !l.inferred || want[l.id]; });
    b.sel = b.sel.filter(P); b.selL = b.selL.filter(LN); refit();
  }
  function orderSheets() {   /* the sheets' reading order on the board is the dashboard's order */
    var d = st.ext && st.ext.dash, b = peek(); if (!b || !d || !d.on || d.sheets.length < 2) return false;
    var cur = d.sheets.map(function (s, i) { var p = b.pieces['sheet:' + i], q = p && bx(p); return { i: i, band: q ? Math.round(q.cy / 50) : 0, x: q ? q.l : 0 }; });
    var want = cur.slice().sort(function (p, q) { return p.band - q.band || p.x - q.x || p.i - q.i; }).map(function (s) { return s.i; });
    if (want.every(function (v, i) { return v === i; })) return false;
    var to = {}; want.forEach(function (old, nu) { to[old] = nu; });
    if (d.sheets[d.active]) d.sheets[d.active] = SUITE_DASH.cur();
    d.sheets = want.map(function (old) { return d.sheets[old]; }); d.active = to[d.active]; if (d.sel) d.sel.from = to[d.sel.from]; if (d.max != null) d.max = to[d.max];
    var rename = function (id) { var m = /^sheet:(\d+)$/.exec(id); return m ? 'sheet:' + to[+m[1]] : id; }, np = {};
    ids().forEach(function (k) { var p = b.pieces[k]; p.id = rename(k); if (p.parent) p.parent = rename(p.parent); np[p.id] = p; }); b.pieces = np;
    b.lines.forEach(function (l) { l.a = rename(l.a); l.b = rename(l.b); }); b.sel = b.sel.map(rename); return true;
  }
  function done(msg) {   /* after a change: regroup, follow the sheet order, redraw */
    refit(); if (orderSheets()) return A.paint(msg + ' The dashboard’s sheets follow the board.'); draw(); if (msg) A.toast(msg);
  }
  function mut(fn, msg) { A.push(); B(); var r = fn(); if (r === false) return; done(msg); }

  /* ---- the tests the rows use ---- */
  var bd = function () { return peek() || { grid: 0, pitch: 20, snapGrid: 1, snapObj: 1 }; };
  var onoff = function (v) { return v ? 'on' : 'off'; };
  AC.fills.push(function (t) { var b = bd(); return t.replace('{grid}', onoff(b.grid)).replace('{pitch}', b.pitch + ' px').replace('{snapgrid}', onoff(b.snapGrid)).replace('{snapobj}', onoff(b.snapObj)); });
  var piece = function (c) { return c && c.piece ? P(c.piece) : null; }, line = function (c) { return c && c.line ? LN(c.line) : null; };
  var membership = { obj_group: 1, obj_ungroup: 1, obj_dock: 1, obj_release: 1 };
  function movable(c) {
    var sel = eff(c); if (!sel.length) return false;
    return sel.every(function (id) { var p = P(id); return !locked(id) && !(membership[c.bid] && p.parent && P(p.parent).sealed); });
  }
  function targets(id) { var b = peek(); return ids().filter(function (k) { var q = b.pieces[k]; return isBox(q) && k !== id && !q.sealed && !locked(k) && !inside(k, id); }); }
  Object.assign(WHEN, {
    obj_closed: function () { return !(peek() && peek().on); },
    obj_board: function () { return live(); },
    obj_piece: function (c) { return live() && !!piece(c); },
    obj_pair: function (c) { return live() && eff(c).length >= 2; },
    obj_three: function (c) { return live() && eff(c).length >= 3; },
    obj_movable: movable,
    obj_regular: function (c) { return live() && !!runAxis(eff(c)); },
    obj_unlocked: function (c) { var p = piece(c); return !!p && !p.locked; },
    obj_locked: function (c) { var p = piece(c); return !!p && !!p.locked; },
    obj_drawing: function (c) { var sel = eff(c); return live() && sel.length > 0 && sel.every(function (id) { return !!P(id) && (P(id).parent || null) === (P(sel[0]).parent || null); }); },
    obj_bundle: function (c) { var p = piece(c); return !!p && isBox(p); },
    obj_free: function (c) { var p = piece(c); return !!p && !p.parent; },
    obj_target: function (c) { return !!piece(c) && targets(c.piece).length > 0; },
    obj_member: function (c) { var p = piece(c); return !!p && !!p.parent; },
    obj_open: function (c) { var p = piece(c); if (!p) return false; return c.bid === 'obj_release' ? !!p.parent && !P(p.parent).sealed : !p.sealed; },
    obj_container: function (c) { var p = piece(c); return !!p && isBox(p); },
    obj_sealed: function (c) { var p = piece(c); return !!p && !!p.sealed; },
    /* A lock fixes size and position only (rows: behaviors obj_lock, "allowing content edits"), so it doesn't stop writing
       from a piece (duplicate and connect); obj_movable is where locks bite. Spelled out for audit3 AG-P1-07a. */
    obj_writable: function (c) { return live() && !!(piece(c) || line(c)); },
    obj_endpoint: function (c) { var l = line(c); return live() && !!l && !!P(l.a) && !!P(l.b); },
    obj_route: function (c) { return live() && !!line(c); },
    obj_bends: function (c) { var l = line(c); return !!l && l.bends.length > 0; },
    obj_manual: function (c) { var l = line(c); return !!l && !!l.manual && !l.inferred; },
    obj_crossing: function (c) { var l = line(c); return !!l && (l.jump || crossings(l).length > 0); }
  });

  /* ---- drawing ---- */
  var el = function (tag, a, parent) { var e = document.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); if (parent) parent.appendChild(e); return e; };
  var pieceEls = {};
  function pctx(id) {
    var p = P(id), c = { info: { say: p.title }, piece: id, node: pieceEls[id] };
    if (p.kind === 'menu') { c.menu = p.title; return ['menu', c]; }
    if (p.field) c.data = [p.field];
    return ['mark', c];
  }
  function lctx(id) {
    var l = LN(id); return ['link', { line: id, data: l.inferred ? [l.link.a, l.link.b] : [], link: l.inferred ? Object.assign({ manual: 0 }, l.link) : { a: l.a, b: l.b, manual: 1, how: 'drawn on the board' } }];
  }
  function draw() {
    var host = $('#stage'), old = $('#board'), b = peek(); if (!host) return;
    if (!live()) { if (old) old.remove(); document.body.dataset.board = '0'; pieceEls = {}; return; }
    document.body.dataset.board = '1'; sync();
    if (!old) { old = h('div', null, null, host); old.id = 'board'; old.setAttribute('role', 'application'); old.setAttribute('aria-label', 'The board: pieces you can arrange'); old.addEventListener('pointerdown', function (e) { if (e.target === old || e.target.tagName === 'svg') { b.sel = []; b.selL = []; paintSel(); } }); old.addEventListener('contextmenu', function (e) { if (e.target === old || e.target.tagName === 'svg') { e.preventDefault(); AC.point('canvas', {}); AC.open('canvas', {}, e.clientX, e.clientY); } }); }
    old.innerHTML = ''; old.classList.toggle('grid', !!b.grid); old.style.setProperty('--pitch', b.pitch + 'px'); pieceEls = {};
    var hd = h('div', 'bhead', null, old); h('b', null, 'Board', hd); h('span', null, 'Grid ' + onoff(b.grid) + ' (' + b.pitch + ' px) · snap to grid ' + onoff(b.snapGrid) + ' · snap to objects ' + onoff(b.snapObj) + ' · ' + b.sel.length + ' selected', hd).id = 'bstate';
    var sv = el('svg', { class: 'blines' }, old); var df = el('defs', {}, sv), mk = el('marker', { id: 'barrow', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, df); el('path', { d: 'M0,0L10,5L0,10z', class: 'barrowh' }, mk);
    ids().sort(function (x, y) { return depth(x) - depth(y); }).forEach(function (id) {
      var p = b.pieces[id], d = h('div', 'bpiece k-' + p.kind + (p.locked ? ' locked' : '') + (p.sealed ? ' sealed' : '') + (b.sel.indexOf(id) >= 0 ? ' on' : ''), null, old);
      d.dataset.id = id; d.tabIndex = 0; d.setAttribute('role', 'button'); d.setAttribute('aria-label', p.title + (p.locked ? ', locked' : '') + (p.sealed ? ', membership locked' : ''));
      d.style.cssText = 'left:' + p.x + 'px;top:' + p.y + 'px;width:' + p.w + 'px;height:' + p.h + 'px'; pieceEls[id] = d;
      h('span', 'bg', GLYPH[p.kind] || '▢', d); h('span', 'bt', p.title + (p.locked ? ' 🔒' : '') + (p.sealed ? ' ⛓' : ''), d);
      d.addEventListener('pointerdown', function (e) { grab(e, id); });
      d.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); if (b.sel.indexOf(id) < 0) { b.sel = [id]; b.selL = []; paintSel(); } var x = pctx(id); AC.point(x[0], x[1]); AC.open(x[0], x[1], e.clientX, e.clientY); });
      d.addEventListener('focus', function () { var x = pctx(id); AC.point(x[0], x[1]); });
      d.addEventListener('keydown', function (e) { key(e, id); });
    });
    b.lines.forEach(function (l) {
      var q = path(l); if (q.length < 2) return; var g = el('g', { class: 'bline' + (l.inferred ? ' inf' : '') + (b.selL.indexOf(l.id) >= 0 ? ' on' : ''), 'data-id': l.id }, sv);
      var d = q.map(function (r, i) { return (i ? 'L' : 'M') + r[0].toFixed(1) + ',' + r[1].toFixed(1); }).join('');
      el('path', { d: d, class: 'bhit' }, g); el('path', { d: d, class: 'bpath', 'marker-end': 'url(#barrow)' }, g);
      var mid = q[Math.floor(q.length / 2)], m2 = q.length % 2 ? mid : [(q[q.length / 2 - 1][0] + mid[0]) / 2, (q[q.length / 2 - 1][1] + mid[1]) / 2];
      if (l.label) el('text', { x: m2[0], y: m2[1] - 6, class: 'blabel', 'text-anchor': 'middle' }, g).textContent = l.label;
      if (l.ea) el('text', { x: q[0][0] + 4, y: q[0][1] - 5, class: 'bend' }, g).textContent = l.ea;
      if (l.eb) el('text', { x: q[q.length - 1][0] - 4, y: q[q.length - 1][1] - 5, class: 'bend', 'text-anchor': 'end' }, g).textContent = l.eb;
      l.bends.forEach(function (r) { el('circle', { cx: r[0], cy: r[1], r: 3.5, class: 'bbend' }, g); });
      if (l.jump) crossings(l).forEach(function (x) { var s = x[2], len = Math.hypot(s[2] - s[0], s[3] - s[1]) || 1, ux = (s[2] - s[0]) / len, uy = (s[3] - s[1]) / len;
        el('path', { d: 'M' + (x[0] - 6 * ux) + ',' + (x[1] - 6 * uy) + 'A6,6 0 0 1 ' + (x[0] + 6 * ux) + ',' + (x[1] + 6 * uy), class: 'bhop' }, g); });
      g.addEventListener('pointerdown', function (e) { e.stopPropagation(); b.sel = []; b.selL = e.ctrlKey || e.metaKey || e.shiftKey ? b.selL.concat([l.id]) : [l.id]; paintSel(); });
      g.addEventListener('contextmenu', function (e) { e.preventDefault(); e.stopPropagation(); if (b.selL.indexOf(l.id) < 0) { b.selL = [l.id]; b.sel = []; paintSel(); } var x = lctx(l.id); AC.point(x[0], x[1]); AC.open(x[0], x[1], e.clientX, e.clientY); });
    });
  }
  function paintSel() {
    var b = peek(); if (!b) return;
    ids().forEach(function (id) { if (pieceEls[id]) pieceEls[id].classList.toggle('on', b.sel.indexOf(id) >= 0); });
    [].slice.call(document.querySelectorAll('#board .bline')).forEach(function (g) { g.classList.toggle('on', b.selL.indexOf(g.getAttribute('data-id')) >= 0); });
    var s = $('#bstate'); if (s) s.textContent = s.textContent.replace(/\d+ selected/, b.sel.length + ' selected');
  }
  /* ---- moving by hand: pointer drag with the two snaps, arrows in grid steps ---- */
  function snapTo(set, dx, dy) {
    var b = peek(), p = b.pieces[set[0]], q = bx(p), nx = p.x + dx, ny = p.y + dy;
    if (b.snapGrid) { nx = Math.round(nx / b.pitch) * b.pitch; ny = Math.round(ny / b.pitch) * b.pitch; }
    if (b.snapObj) {
      var moving = {}; set.forEach(function (id) { moving[id] = 1; desc(id).forEach(function (k) { moving[k] = 1; }); }); var bestx = 7, besty = 7, ax = 0, ay = 0;
      ids().forEach(function (k) {
        if (moving[k]) return; var o = bx(b.pieces[k]);
        [[nx, o.l], [nx, o.cx - p.w / 2], [nx, o.r - p.w], [nx + p.w, o.r], [nx + p.w / 2, o.cx], [nx + p.w, o.l]].forEach(function (r) { var dd = r[1] - r[0]; if (Math.abs(dd) < Math.abs(bestx) && Math.abs(dd) <= 6) { bestx = dd; ax = dd; } });
        [[ny, o.t], [ny, o.cy - p.h / 2], [ny, o.b - p.h], [ny + p.h, o.b], [ny + p.h / 2, o.cy], [ny + p.h, o.t]].forEach(function (r) { var dd = r[1] - r[0]; if (Math.abs(dd) < Math.abs(besty) && Math.abs(dd) <= 6) { besty = dd; ay = dd; } });
      });
      nx += ax; ny += ay;
    }
    return [nx - p.x, ny - p.y, q];
  }
  function grab(e, id) {
    if (e.button !== 0) return; var b = peek(), sx = e.clientX, sy = e.clientY, moved = false, add = e.ctrlKey || e.metaKey || e.shiftKey;
    e.stopPropagation(); if (add) { var i = b.sel.indexOf(id); if (i >= 0) b.sel.splice(i, 1); else b.sel.push(id); b.selL = []; paintSel(); } else if (b.sel.indexOf(id) < 0) { b.sel = [id]; b.selL = []; paintSel(); }
    function mv(ev) { if (!moved && Math.hypot(ev.clientX - sx, ev.clientY - sy) > 5) moved = true; if (moved) b.sel.forEach(function (k) { if (pieceEls[k]) pieceEls[k].style.transform = 'translate(' + (ev.clientX - sx) + 'px,' + (ev.clientY - sy) + 'px)'; }); }
    function up(ev) {
      document.removeEventListener('pointermove', mv); document.removeEventListener('pointerup', up);
      if (!moved) return; var set = b.sel.filter(function (k) { return !locked(k); }); if (!set.length) { draw(); return A.toast('Locked: unlock it to move it'); }
      var d = snapTo(set, ev.clientX - sx, ev.clientY - sy); if (!d[0] && !d[1]) return draw();
      A.push(); shift(set, d[0], d[1]); done('Moved ' + set.length + (set.length === 1 ? ' piece' : ' pieces'));
    }
    document.addEventListener('pointermove', mv); document.addEventListener('pointerup', up);
  }
  function key(e, id) {
    var b = peek(), k = e.key, dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[k];
    if (k === 'Enter' || k === ' ') { e.preventDefault(); b.sel = e.ctrlKey || e.shiftKey ? b.sel.concat([id]) : [id]; paintSel(); return; }
    if (!dir || e.altKey) return; e.preventDefault(); e.stopPropagation();
    var set = (b.sel.indexOf(id) >= 0 ? b.sel : [id]).filter(function (q) { return !locked(q); }); if (!set.length) return A.toast('Locked: unlock it to move it');
    A.push(); shift(set, dir[0] * (e.shiftKey ? 1 : b.pitch), dir[1] * (e.shiftKey ? 1 : b.pitch)); done(''); var q = pieceEls[id]; if (q) q.focus();
  }

  /* ---- cards that ask one thing ---- */
  function choose(title, sub, options, pick) {
    var cc = AC.card(title, sub); AC.next(cc, options.map(function (o) { return [o[0], function () { pick(o[1], o[0]); }]; })); return cc;
  }
  function field_(cc, label, val) { var l = h('label', 'dlab', label, cc), i = h('input', 'dinput', null, l); i.value = val || ''; i.addEventListener('keydown', function (e) { e.stopPropagation(); }); return i; }
  var uid = function (pre) { var b = B(); b.n++; return pre + ':' + b.n; };
  function addPiece(kind, title, x, y, w, hh) { var b = B(), p = { id: uid(kind), kind: kind, title: title, x: x, y: y, w: w || SIZE[kind][0], h: hh || SIZE[kind][1] }; b.pieces[p.id] = p; return p; }
  function addLine(a, c, o) { var b = B(), l = Object.assign({ id: uid('ln'), a: a, b: c, pa: null, pb: null, bends: [], label: '', ea: '', eb: '', jump: 0, manual: 1 }, o || {}); b.lines.push(l); return l; }

  /* ---- the behaviors ---- */
  DO.obj_open = function () { A.push(); var b = B(); b.on = 1; if (st.mode !== 'edit') { A.setMode('edit'); } sync(); draw(); A.toast('The board: drag pieces, Ctrl-click to select several, right-click for what you can do'); };
  DO.obj_close = function () { A.push(); B().on = 0; draw(); A.toast('Back to the view'); };
  DO.obj_grid = function () { mut(function () { B().grid = B().grid ? 0 : 1; }, 'Grid ' + onoff(!(bd().grid))); };
  DO.obj_pitch = function () {
    AC.askText('Grid size', 'Pixels between grid lines, 8 to 80. The grid and the snap to grid both use it.', String(bd().pitch), function (t) {
      var n = Math.round(+t); if (!(n >= 8 && n <= 80)) return A.toast('Pick a number from 8 to 80');
      mut(function () { B().pitch = n; }, 'Grid size ' + n + ' px');
    });
  };
  DO.obj_snapgrid = function () { mut(function () { B().snapGrid = B().snapGrid ? 0 : 1; }, 'Snap to grid ' + onoff(B().snapGrid)); };
  DO.obj_snapobject = function () { mut(function () { B().snapObj = B().snapObj ? 0 : 1; }, 'Snap to objects ' + onoff(B().snapObj)); };

  DO.obj_align = function (c) {
    var ref = c.piece, set = eff(c);
    choose('Align to ' + P(ref).title, 'This piece stays still; the other ' + (set.length - 1) + ' line up with it. Locked pieces stay where they are.',
      [['Left', 'l'], ['Centre', 'cx'], ['Right', 'r'], ['Top', 't'], ['Middle', 'cy'], ['Bottom', 'b']], function (how) {
        mut(function () {
          var r = bx(P(ref)), n = 0;
          set.forEach(function (id) {
            if (id === ref || locked(id)) return; var p = P(id), q = bx(p), dx = 0, dy = 0;
            if (how === 'l') dx = r.l - q.l; if (how === 'cx') dx = r.cx - q.cx; if (how === 'r') dx = r.r - q.r; if (how === 't') dy = r.t - q.t; if (how === 'cy') dy = r.cy - q.cy; if (how === 'b') dy = r.b - q.b;
            if (dx || dy) { shift([id], dx, dy); n++; }
          });
          if (!n) { A.toast('Already lined up'); return false; }
        }, 'Aligned ' + (set.length - 1) + ' to ' + P(ref).title);
      });
  };
  DO.obj_distribute = function (c) {
    var set = eff(c);
    choose('Space evenly', 'The two outermost pieces stay; the ' + (set.length - 2) + ' between them are spaced so every gap is equal.', [['Across', 'x'], ['Down', 'y']], function (ax) {
      mut(function () {
        var o = sorted(set, ax), f = P(o[0]), l = P(o[o.length - 1]), span = ax === 'x' ? l.x + l.w - f.x : l.y + l.h - f.y, tot = o.reduce(function (a, id) { return a + (ax === 'x' ? P(id).w : P(id).h); }, 0), gap = (span - tot) / (o.length - 1), at = ax === 'x' ? f.x + f.w : f.y + f.h;
        o.slice(1, -1).forEach(function (id) { var p = P(id); if (locked(id)) { at = (ax === 'x' ? p.x + p.w : p.y + p.h); return; } at += gap; shift([id], ax === 'x' ? at - p.x : 0, ax === 'x' ? 0 : at - p.y); at += ax === 'x' ? p.w : p.h; });
      }, 'Spaced evenly ' + (ax === 'x' ? 'across' : 'down'));
    });
  };
  DO.obj_tidy = function (c) {
    var set = eff(c).filter(function (id) { return !locked(id); }), n = set.length, cols = Math.ceil(Math.sqrt(n)), b = bd();
    var o = set.slice().sort(function (p, q) { return Math.round(P(p).y / 20) - Math.round(P(q).y / 20) || P(p).x - P(q).x; }), cw = Math.max.apply(null, o.map(function (id) { return P(id).w; })), chh = Math.max.apply(null, o.map(function (id) { return P(id).h; }));
    var x0 = Math.min.apply(null, o.map(function (id) { return P(id).x; })), y0 = Math.min.apply(null, o.map(function (id) { return P(id).y; })), plan = o.map(function (id, i) { return [id, x0 + (i % cols) * (cw + b.pitch), y0 + Math.floor(i / cols) * (chh + b.pitch)]; });
    var cc = AC.card('Tidy into rows and columns', n + ' pieces in ' + cols + ' columns, gap ' + b.pitch + ' px. This is the preview; nothing has moved yet.'), W = cols * (cw + b.pitch), H = Math.ceil(n / cols) * (chh + b.pitch), k = Math.min(1, 280 / W);
    var sv = el('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'btidy', width: W * k, height: H * k }, cc); plan.forEach(function (q) { var p = P(q[0]); el('rect', { x: q[1] - x0, y: q[2] - y0, width: p.w, height: p.h, class: 'btp' }, sv); el('text', { x: q[1] - x0 + 4, y: q[2] - y0 + 14, class: 'btt' }, sv).textContent = p.title.slice(0, 14); });
    AC.next(cc, [['Tidy them', function () { mut(function () { plan.forEach(function (q) { var p = P(q[0]); shift([q[0]], q[1] - p.x, q[2] - p.y); }); }, 'Tidied ' + n + ' pieces'); }]]);
  };
  DO.obj_gap = function (c) {
    var set = eff(c), ax = runAxis(set), o = sorted(set, ax), now = ax === 'x' ? P(o[1]).x - (P(o[0]).x + P(o[0]).w) : P(o[1]).y - (P(o[0]).y + P(o[0]).h);
    AC.askText('Set gap', 'Pixels between neighbours along this ' + (ax === 'x' ? 'row' : 'column') + '. The first piece stays and the order is kept.', String(Math.round(now)), function (t) {
      var g = +t; if (!(t !== '' && g >= 0 && g <= 400)) return A.toast('Pick a gap from 0 to 400');
      if (o.slice(1).some(locked)) return A.toast('Unlock the pieces that would move first');
      mut(function () { flow(o, ax, g); }, 'Gap ' + g + ' px');
    });
  };
  DO.obj_swap = function (c) {
    var set = eff(c), ax = runAxis(set), others = set.filter(function (id) { return id !== c.piece; });
    choose('Swap places', P(c.piece).title + ' trades places with…', others.map(function (id) { return [P(id).title, id]; }), function (other) {
      mut(function () {
        var o = sorted(set, ax), i = o.indexOf(c.piece), j = o.indexOf(other), gap = ax === 'x' ? P(o[1]).x - (P(o[0]).x + P(o[0]).w) : P(o[1]).y - (P(o[0]).y + P(o[0]).h);
        var first = P(o[0]), x0 = first.x, y0 = first.y, cross = ax === 'x' ? bx(first).cy : bx(first).cx, t = o[i]; o[i] = o[j]; o[j] = t;
        var lead = P(o[0]); shift([o[0]], ax === 'x' ? x0 - lead.x : cross - lead.w / 2 - lead.x, ax === 'x' ? cross - lead.h / 2 - lead.y : y0 - lead.y); flow(o, ax, gap);
      }, P(c.piece).title + ' and ' + P(other).title + ' swapped; their lines stay attached');
    });
  };
  DO.obj_lock = function (c) { var set = eff(c).filter(function (id) { return !P(id).locked; }); mut(function () { set.forEach(function (id) { P(id).locked = 1; }); }, 'Locked size and position of ' + set.length + (set.length === 1 ? ' piece' : ' pieces')); };
  DO.obj_unlock = function (c) { var set = eff(c).filter(function (id) { return P(id).locked; }); mut(function () { set.forEach(function (id) { delete P(id).locked; }); }, 'Unlocked ' + set.length + (set.length === 1 ? ' piece' : ' pieces')); };
  DO.obj_group = function (c) {
    var set = eff(c), b = peek();
    mut(function () {
      var par = P(set[0]).parent || null, g = addPiece('group', 'Group ' + (B().n), 0, 0, 10, 10); g.parent = par; g.lines = b.selL.slice();
      set.forEach(function (id) { P(id).parent = g.id; }); B().sel = [g.id]; B().selL = [];
    }, 'Grouped ' + set.length + ' pieces. Field folders are untouched.');
  };
  DO.obj_ungroup = function (c) {
    var g = P(c.piece), b = B();
    mut(function () {
      kids(g.id).forEach(function (k) { b.pieces[k].parent = g.parent || null; });
      var gone = b.lines.length; b.lines = b.lines.filter(function (l) { return l.a !== g.id && l.b !== g.id; }); delete b.pieces[g.id]; b.sel = b.sel.filter(function (k) { return k !== g.id; }); g.gone = gone - b.lines.length;
    }, 'Ungrouped one level; the pieces stay where they are');
  };
  DO.obj_dock = function (c) {
    var p = P(c.piece);
    choose('Add ' + p.title + ' to a container', 'It moves with the container from now on. Containers that are locked or inside it are not offered.', targets(c.piece).map(function (k) { return [P(k).title, k]; }), function (k) {
      if (!targets(c.piece).some(function (q) { return q === k; }) || inside(k, c.piece)) return A.toast('That container cannot take it');
      mut(function () { p.parent = k; }, p.title + ' is now in ' + P(k).title);
    });
  };
  DO.obj_release = function (c) { var p = P(c.piece), was = P(p.parent); mut(function () { p.parent = P(was.parent) ? was.parent : null; }, p.title + ' left ' + was.title + ' and stayed in place'); };
  DO.obj_seal = function (c) { mut(function () { P(c.piece).sealed = 1; }, 'Membership of ' + P(c.piece).title + ' is locked: it can move, but nothing joins or leaves'); };
  DO.obj_unseal = function (c) { mut(function () { delete P(c.piece).sealed; }, 'Membership of ' + P(c.piece).title + ' is open again'); };

  DO.obj_next = function (c) {
    var p = P(c.piece), D = { Right: [1, 0, 'e', 'w'], Below: [0, 1, 's', 'n'], Left: [-1, 0, 'w', 'e'], Above: [0, -1, 'n', 's'] };
    choose('Duplicate and connect', 'A copy of ' + p.title + ' is placed beside it with a line from this one. Nothing from the source records is copied.', Object.keys(D).map(function (k) { return [k, k]; }), function (k) {
      var d = D[k];
      mut(function () {
        var b = B(), q = addPiece(p.kind === 'group' ? 'box' : p.kind === 'sheet' || p.kind === 'shelf' || p.kind === 'panel' || p.kind === 'menu' || p.kind === 'chip' ? 'box' : p.kind, p.title + ' copy', p.x + d[0] * (p.w + b.pitch), p.y + d[1] * (p.h + b.pitch), p.w, p.h);
        q.copyOf = p.id; if (p.parent && !P(p.parent).sealed) q.parent = p.parent; addLine(p.id, q.id, { pa: d[2], pb: d[3] }); b.sel = [q.id];
      }, 'Copied ' + p.title + ' ' + k.toLowerCase() + ' and connected it');
    });
  };
  function endChoice(c, title, ports) {   /* shared by "attach to a point" and "attach to the whole piece" */
    var l = LN(c.line), end = 'b', cc = AC.card(title, 'The start is ' + P(l.a).title + ', the end is ' + P(l.b).title + (l.inferred ? '. This connection was found in the rows: its ends stay, only its drawn path changes.' : '.'));
    var wrap = h('div', 'dnext', null, cc); h('span', null, 'End:', wrap);
    var bs = [['Start', 'a'], ['End', 'b']].map(function (e) { var x = h('button', 'dchip' + (e[1] === end ? ' on' : ''), e[0], wrap); x.dataset.end = e[1]; x.onclick = function () { end = e[1]; bs.forEach(function (y) { y.classList.toggle('on', y.dataset.end === end); }); }; return x; });
    AC.next(cc, ports.map(function (q) { return [q[0], function () { mut(function () { l[end === 'a' ? 'pa' : 'pb'] = q[1]; }, q[1] ? 'The ' + (end === 'a' ? 'start' : 'end') + ' is fixed on the ' + q[0].toLowerCase() + ' of its piece' : 'The ' + (end === 'a' ? 'start' : 'end') + ' now picks the nearest side'); }]; }));
    return cc;
  }
  DO.obj_fixed = function (c) { endChoice(c, 'Attach an end to a point', [['Top', 'n'], ['Right', 'e'], ['Bottom', 's'], ['Left', 'w']]); };
  DO.obj_float = function (c) { endChoice(c, 'Attach an end to the whole piece', [['Whole piece', null]]); };
  DO.obj_bend = function (c) {
    var l = LN(c.line);
    choose('Add a bend', 'A waypoint is placed on the line and pulled ' + (bd().pitch * 2) + ' px toward the side you pick. Neither end moves.', [['Up', [0, -1]], ['Down', [0, 1]], ['Left', [-1, 0]], ['Right', [1, 0]]], function (d) {
      mut(function () {
        var q = path(l), best = 0, bl = -1; for (var i = 1; i < q.length; i++) { var ln = Math.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]); if (ln > bl) { bl = ln; best = i - 1; } }
        var m = [(q[best][0] + q[best + 1][0]) / 2 + d[0] * bd().pitch * 2, (q[best][1] + q[best + 1][1]) / 2 + d[1] * bd().pitch * 2]; l.bends.splice(best, 0, m);
      }, 'Bend added');
    });
  };
  DO.obj_straighten = function (c) { var l = LN(c.line); mut(function () { l.bends = []; }, 'Bends cleared'); };
  DO.obj_reverse = function (c) {
    var l = LN(c.line); mut(function () { var t = l.a; l.a = l.b; l.b = t; t = l.pa; l.pa = l.pb; l.pb = t; t = l.ea; l.ea = l.eb; l.eb = t; l.bends.reverse(); }, 'Flow reversed: the ends and their labels swapped together');
  };
  DO.obj_insert = function (c) {
    var l = LN(c.line), cc = AC.card('Insert a step', 'The line is replaced by two lines through a new piece, in one undoable change.'), inp = field_(cc, 'Name of the step', 'New step');
    AC.next(cc, [['Insert it', function () {
      mut(function () {
        var b = B(), q = path(l), m = [(q[0][0] + q[q.length - 1][0]) / 2, (q[0][1] + q[q.length - 1][1]) / 2], p = addPiece('box', inp.value.trim() || 'New step', 0, 0);
        p.x = Math.round((m[0] - p.w / 2) / b.pitch) * b.pitch; p.y = Math.round((m[1] - p.h / 2) / b.pitch) * b.pitch;
        var first = addLine(l.a, p.id, { pa: l.pa, label: l.label, ea: l.ea }), second = addLine(p.id, l.b, { pb: l.pb, eb: l.eb });
        b.lines = b.lines.filter(function (x) { return x !== l; }); b.selL = [first.id, second.id]; b.sel = [];
      }, 'Inserted a step on the line');
    }]]);
    setTimeout(function () { inp.focus(); inp.select(); }, 40);
  };
  DO.obj_caption = function (c) {
    var l = LN(c.line), cc = AC.card('Label this line', 'Display labels only; the connection’s own names and its evidence stay as they were.');
    var a = field_(cc, 'Along the line', l.label), s = field_(cc, 'At the start', l.ea), e = field_(cc, 'At the end', l.eb);
    AC.next(cc, [['Save labels', function () { mut(function () { l.label = a.value.trim(); l.ea = s.value.trim(); l.eb = e.value.trim(); }, 'Labels saved'); }]]);
    setTimeout(function () { a.focus(); }, 40);
  };
  DO.obj_jump = function (c) { var l = LN(c.line); mut(function () { l.jump = l.jump ? 0 : 1; }, l.jump ? 'Line jumps off' : 'Line jumps on: crossings are marked, not joined'); };

  window.SUITE_BOARD = { B: B, peek: peek, P: P, line: LN, pieces: ids, ctx: pctx, lineCtx: lctx, eff: eff, sync: sync, draw: draw, shift: shift, refit: refit, crossings: crossings, path: path, runAxis: runAxis, locked: locked, addPiece: addPiece, addLine: addLine, done: done,
    afterPaint: function () { draw(); }, select: function (list, ls) { var b = B(); b.sel = list.slice(); b.selL = (ls || []).slice(); paintSel(); }, el: function (id) { return pieceEls[id]; }, desc: desc, targets: targets };
  A.paint();
})();
