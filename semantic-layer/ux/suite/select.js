/* Selecting things (OS01 to OS07). Fields: Ctrl-click, Shift-click or Space; marks: Ctrl-click, drag a rectangle on empty
   space, or lasso (Alt-drag, or the Lasso tool). A selection of two or more is an object like any other: it opens the same
   ranked menu, click bar and / palette, whose list is shape:selection's behaviors (rows/holders.csv) plus its primary
   member's list minus what the set versions replace (rows/selection.csv). Search finds fields, values, views, datasets and
   actions in one box (Ctrl+K). Show Me lists every view that fits the selected fields. Keys come from rows/keys.csv. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN;
  var $ = function (q, r) { return (r || document).querySelector(q); }, NS = 'http://www.w3.org/2000/svg';
  var field = function (f) { return S.fieldOf(st.ds, f) || { label: f, kind: '', field: f }; };
  var flabel = function (f) { return F.label(field(f)); };
  var fmt = S.fmt;
  var busy = false, marksSel = { list: [], map: {} }, fsel = [], anchor = null, tool = 'rect', clickers = [];

  /* ---- marks ---- */
  function rowKey(info) { var r = info.rows && info.rows.length === 1 && info.rows[0], i = r ? S.D[st.ds].indexOf(r) : -1; return i >= 0 ? 'r' + i : null; }   /* a mark that is one row is that row, not its colour */
  function keyOf(info) {
    var rk = rowKey(info); if (rk) return rk;
    if (info.filt) return info.filt[0] + '\u0001' + info.filt[1];
    return 'say' + info.say;
  }
  function member(info) { return { key: keyOf(info), filt: rowKey(info) ? null : info.filt && info.filt.slice(), say: info.say, v: info.v, m: info.m, rows: info.rows || [] }; }
  function nodes() { return [].slice.call(document.querySelectorAll('#view .mk, .tile svg .mk')).filter(function (n) { return n.__info; }); }
  function paintSel() {
    var any = marksSel.list.length > 0;
    nodes().forEach(function (n) { var on = !!marksSel.map[keyOf(n.__info)]; n.classList.toggle('sel', on); n.setAttribute('aria-selected', on); });
    var v = $('#view'); if (v) v.classList.toggle('hassel', any);
    var all = $('#tiles'); if (all) all.classList.toggle('hassel', any);
    bar(); pointer();
  }
  function setMarks(infos, add) {
    if (!add) { marksSel = { list: [], map: {} }; }
    infos.forEach(function (i) { var m = member(i); if (!marksSel.map[m.key]) { marksSel.map[m.key] = m; marksSel.list.push(m); } });
    paintSel();
  }
  function toggle(info) {
    var m = member(info);
    if (marksSel.map[m.key]) { delete marksSel.map[m.key]; marksSel.list = marksSel.list.filter(function (x) { return x.key !== m.key; }); } else { marksSel.map[m.key] = m; marksSel.list.push(m); }
    A.blip('pick'); paintSel();
  }
  function clearMarks() { marksSel = { list: [], map: {} }; paintSel(); }
  function selCtx() {
    var L = marksSel.list; if (L.length < 2) return null;
    var last = L[L.length - 1], node = nodes().filter(function (n) { return keyOf(n.__info) === last.key; })[0], info = node ? node.__info : { say: last.say, filt: last.filt, rows: last.rows, v: last.v, m: last.m };
    var fs = L.map(function (m) { return m.filt && m.filt[0]; }).concat(L[0].m).filter(function (f, i, a) { return f && S.fieldOf(st.ds, f) && a.indexOf(f) === i; });
    return { kind: 'marks', members: L, n: L.length, data: fs, primary: { on: 'mark', c: { info: info, node: node } }, title: L.length + ' marks selected · ' + L.slice(-3).map(function (m) { return String(m.say).split(':')[0]; }).join(', ') + (L.length > 3 ? '…' : '') };
  }
  function fieldCtx() { if (fsel.length < 2) return null; return { kind: 'fields', fields: fsel.slice(), n: fsel.length, data: fsel.slice(), only: [fsel[fsel.length - 1]], title: fsel.length + ' fields selected · ' + fsel.map(flabel).slice(0, 3).join(', ') + (fsel.length > 3 ? '…' : '') }; }
  function pointer() { var c = selCtx() || fieldCtx(); if (c) AC.point('selection', c); }
  /* called from actions.open for a mark: inside a multi-selection it becomes the selection's menu */
  function redirect(on, c) {
    if (on === 'field') return c.field && fsel.length > 1 && fsel.indexOf(c.field) >= 0 ? fieldCtx() : null;
    var L = marksSel.list; if (L.length < 2 || !c.info || !marksSel.map[keyOf(c.info)]) return null; return selCtx();
  }
  function click(e, n, info) {
    for (var i = 0; i < clickers.length; i++) if (clickers[i](e, n, info)) return true;
    if (e.ctrlKey || e.metaKey) { toggle(info); return true; }
    if (e.shiftKey) { setMarks([info], true); A.blip('pick'); return true; }
    if (marksSel.list.length && !marksSel.map[keyOf(info)]) clearMarks();
    return false;
  }

  /* rectangle and lasso on empty space */
  function startArea(e) {
    var svg = $('#view'); if (e.button !== 0 || (e.target.closest && e.target.closest('.mk, .note'))) return;
    var lasso = tool === 'lasso' || e.altKey, pts = [[e.clientX, e.clientY]], box = svg.getBoundingClientRect(), g = document.createElementNS(NS, 'g'), sh = document.createElementNS(NS, lasso ? 'polyline' : 'rect'), went = false;
    g.setAttribute('class', 'selarea'); g.appendChild(sh); svg.appendChild(g);
    var k = (svg.viewBox.baseVal.width || box.width) / box.width, add = e.ctrlKey || e.metaKey || e.shiftKey;
    function move(ev) {
      var dx = ev.clientX - pts[0][0], dy = ev.clientY - pts[0][1]; if (!went && Math.hypot(dx, dy) < 6) return; went = true;
      if (lasso) { pts.push([ev.clientX, ev.clientY]); sh.setAttribute('points', pts.map(function (p) { return ((p[0] - box.left) * k).toFixed(1) + ',' + ((p[1] - box.top) * k).toFixed(1); }).join(' ')); }
      else { sh.setAttribute('x', (Math.min(pts[0][0], ev.clientX) - box.left) * k); sh.setAttribute('y', (Math.min(pts[0][1], ev.clientY) - box.top) * k); sh.setAttribute('width', Math.abs(dx) * k); sh.setAttribute('height', Math.abs(dy) * k); }
      if (!lasso) pts[1] = [ev.clientX, ev.clientY];
    }
    function up() {
      document.removeEventListener('pointermove', move); document.removeEventListener('pointerup', up); g.remove();
      if (!went) { if (!add && marksSel.list.length) clearMarks(); return; }
      var hit = inArea(lasso, pts);
      if (hit.length) { setMarks(hit.map(function (n) { return n.__info; }), add); A.toast(hit.length + ' mark' + (hit.length === 1 ? '' : 's') + ' picked (' + (lasso ? 'lasso' : 'rectangle') + '). Right-click or press / for what to do with them.'); }
      else if (!add) clearMarks();
    }
    document.addEventListener('pointermove', move); document.addEventListener('pointerup', up);
  }
  function inArea(lasso, pts) {
    var out = [];
    nodes().forEach(function (n) {
      if (!n.closest('#view')) return;
      var b = n.getBoundingClientRect(), cx = b.left + b.width / 2, cy = b.top + b.height / 2, tag = n.tagName.toLowerCase();
      if (lasso) { if (inPoly(cx, cy, pts)) out.push(n); return; }
      var x0 = Math.min(pts[0][0], pts[1][0]), x1 = Math.max(pts[0][0], pts[1][0]), y0 = Math.min(pts[0][1], pts[1][1]), y1 = Math.max(pts[0][1], pts[1][1]);
      var hitb = tag === 'circle' || tag === 'rect' ? (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) : !(b.right < x0 || b.left > x1 || b.bottom < y0 || b.top > y1);
      if (hitb) out.push(n);
    });
    return out;
  }
  function inPoly(x, y, P) { var c = false; for (var i = 0, j = P.length - 1; i < P.length; j = i++) { if ((P[i][1] > y) !== (P[j][1] > y) && x < (P[j][0] - P[i][0]) * (y - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) c = !c; } return c; }

  /* the click bar: the top of the selection's own ranked list, shown as buttons (the same list as right-click) */
  function top(on, c, n) { return AC.items(on, c).sort(function (a, b) { return b.score - a.score || a.order - b.order; }).slice(0, n); }
  function bar() {
    var b = $('#seltools'); if (!b) { b = h('div', null, null, $('#vrow')); b.id = 'seltools'; }
    b.innerHTML = '';
    [['rect', '▭', 'Rectangle: drag on empty space'], ['lasso', '➰', 'Lasso: Alt-drag, or pick this tool and drag']].forEach(function (t) { var x = h('button', 'stool' + (tool === t[0] ? ' on' : ''), t[1], b); x.title = t[2]; x.setAttribute('aria-label', t[2]); x.setAttribute('aria-pressed', tool === t[0]); x.onclick = function () { tool = t[0]; bar(); A.toast(t[2]); }; });
    var L = marksSel.list; if (!L.length) { b.classList.remove('has'); return; }
    b.classList.add('has'); var c = selCtx(), cnt = h('span', 'scount', L.length + ' selected', b); cnt.title = c ? c.title : L[0].say;
    var ctx = c || null, on = 'selection';
    if (!ctx) { var nn = nodes().filter(function (n) { return keyOf(n.__info) === L[0].key; })[0]; if (nn) { ctx = { info: nn.__info, node: nn }; on = 'mark'; } }
    if (ctx) top(on, ctx, 3).forEach(function (it) { var x = h('button', 'sact', it.label, b); x.title = it.about || ''; x.onclick = function () { it.run(); }; });
    var cl = h('button', 'sact clr', 'Clear', b); cl.onclick = clearMarks;
  }

  /* ---- fields ---- */
  function paintFields() {
    document.querySelectorAll('#pane-fields .chip').forEach(function (c) { var on = fsel.indexOf(c.dataset.field) >= 0; c.classList.toggle('fsel', on); c.setAttribute('aria-selected', on); });
    var pf = $('#pane-fields'), old = pf && $('.fselbar', pf); if (old) old.remove();
    if (pf && fsel.length) {
      var bx = h('div', 'fselbar', null, null); pf.insertBefore(bx, pf.firstChild.nextSibling || null);
      h('b', null, fsel.length + ' selected', bx);
      var ctx = fieldCtx(); if (ctx) top('selection', ctx, 4).forEach(function (it) { var x = h('button', 'sact', it.label, bx); x.title = it.about || ''; x.onclick = function () { it.run(); }; });
      var cl = h('button', 'sact clr', 'Clear', bx); cl.onclick = clearFields;
    }
    var v = $('#pane-views'); if (v) showMeMark(v);
    pointer();
  }
  function toggleField(f, add) {
    var i = fsel.indexOf(f); if (i >= 0) fsel.splice(i, 1); else fsel.push(f); anchor = f; A.blip('pick'); paintFields();
  }
  function rangeField(f) {
    var chips = [].slice.call(document.querySelectorAll('#pane-fields .chip')).map(function (c) { return c.dataset.field; }), a = chips.indexOf(anchor || f), b = chips.indexOf(f);
    chips.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(function (x) { if (fsel.indexOf(x) < 0) fsel.push(x); }); paintFields();
  }
  function clearFields() { fsel = []; paintFields(); }
  function wireFields() {
    var pf = $('#pane-fields');
    pf.addEventListener('click', function (e) {
      var c = e.target.closest('.chip'); if (!c) return; var f = c.dataset.field;
      if (e.ctrlKey || e.metaKey) { e.preventDefault(); toggleField(f); } else if (e.shiftKey) { e.preventDefault(); rangeField(f); } else { anchor = f; if (fsel.length) clearFields(); }
    });
    pf.addEventListener('keydown', function (e) { var c = e.target.closest && e.target.closest('.chip'); if (c && e.key === ' ' && e.target === c) { e.preventDefault(); e.stopPropagation(); toggleField(c.dataset.field); } });
  }

  /* dragging several selected fields at once */
  function dragging(p) {
    var g = $('.ghost'); if (g && p.field && fsel.length > 1 && fsel.indexOf(p.field) >= 0) g.textContent = flabel(p.field) + ' + ' + (fsel.length - 1) + ' more';
  }
  function drop(t, p) {
    if (busy) return false;
    if (p.field && t.classList && t.classList.contains('qzone')) { SUITE_VIEWS.queryAdd(fsel.indexOf(p.field) >= 0 && fsel.length > 1 ? fsel.slice() : [p.field]); if (fsel.length) clearFields(); return true; }
    if (!p.field || fsel.length < 2 || fsel.indexOf(p.field) < 0 || p.viz) return false;
    if (t.id === 'panel') return false;
    var pin = t.classList && t.classList.contains('shelf') ? { field: p.field, slot: t.dataset.slot } : null;
    if (pin && t.dataset.kinds.split('|').indexOf(field(p.field).kind) < 0) pin = null;
    placeAll(fsel.slice(), pin); return true;
  }
  /* JD-OS06: several fields dropped at once all land, or the suite says which did not. Each field takes its own slot
     (one replaces another only if it was on the view before, never another dropped field); when the view cannot take them
     all, the best view that takes every one of them is used; the message counts what is on the finished view. */
  function tryOn(vizId, fs, pin) {
    var v = S.byId('viz', vizId), slots = S.slotsOf(v), base = vizId === st.viz ? Object.assign({}, A.last().enc) : {}, enc = {}, taken = {}, placed = [];
    for (var k in base) { var l = String(base[k]).split(',').filter(function (x) { return x && x !== '-' && fs.indexOf(x) < 0; }); if (l.length) base[k] = l.join(','); else delete base[k]; }
    var order = pin ? [pin.field].concat(fs.filter(function (x) { return x !== pin.field; })) : fs;
    order.forEach(function (f) {
      var kd = field(f).kind, cand = slots.filter(function (s) { return s.kinds.indexOf(kd) >= 0 && (s.many || !taken[s.slot]) && (!pin || f !== pin.field || s.slot === pin.slot); });
      cand.sort(function (a, b) { return (a.many ? 1 : 0) - (b.many ? 1 : 0); });
      var s = cand[0]; if (!s) return;
      if (s.many) { var cur = enc[s.slot] || base[s.slot] || ''; enc[s.slot] = (cur ? cur + ',' : '') + f; } else enc[s.slot] = f;
      taken[s.slot] = 1; placed.push(f);
    });
    for (var b in base) if (!taken[b] && !enc[b]) enc[b] = base[b];
    var e2 = S.fit(st.ds, vizId, enc); if (!e2) return { placed: [], enc: null };
    var on = fs.filter(function (f) { return Object.keys(e2).some(function (q) { return String(e2[q]).split(',').indexOf(f) >= 0; }); });
    return { placed: on, enc: enc };
  }
  function placeAll(fs, pin) {
    var here = tryOn(st.viz, fs, pin), best = here, vz = st.viz;
    if (here.placed.length < fs.length) S.fits(st.ds).some(function (v) { if (v.id === st.viz) return false; var r = tryOn(v.id, fs, null); if (r.placed.length > best.placed.length) { best = r; vz = v.id; } return r.placed.length === fs.length; });
    busy = true;
    if (best.enc) { if (vz !== st.viz) A.setViz(vz, best.enc, true); else { A.push(); st.enc = best.enc; A.paint(); } }
    busy = false;
    var fin = A.last().enc, on = fs.filter(function (f) { return Object.keys(fin).some(function (q) { return String(fin[q]).split(',').indexOf(f) >= 0; }); }), off = fs.filter(function (f) { return on.indexOf(f) < 0; });
    clearFields(); off.forEach(function (f) { toggleField(f); });   /* what did not land stays selected, so it can go somewhere else */
    A.toast(on.length + ' of ' + fs.length + ' selected fields are on the view' + (off.length ? '. Not placed: ' + off.map(flabel).join(', ') + ' (no view takes all ' + fs.length + ' at once; still selected)' : '') + (best !== here ? ', as ' + S.byId('viz', vz).title + ' (it takes all of them)' : ''));
    return { on: on, off: off };
  }

  /* ---- Show Me (OS05): the views that fit every selected field ---- */
  function showMe(fields) {
    var out = [];
    S.fits(st.ds).forEach(function (v) {
      var enc = {}, slots = S.slotsOf(v), placed = 0;
      fields.forEach(function (f) {
        var k = field(f).kind, s = slots.filter(function (x) { return x.kinds.indexOf(k) >= 0 && (x.many || !enc[x.slot]); }).sort(function (a, b) { return (a.many ? 1 : 0) - (b.many ? 1 : 0); })[0];
        if (!s) return; enc[s.slot] = s.many && enc[s.slot] ? enc[s.slot] + ',' + f : f; placed++;
      });
      var e2 = placed === fields.length ? S.fit(st.ds, v.id, enc) : null;
      if (e2) out.push({ viz: v, enc: enc });
    });
    return out;
  }
  function showMeMark(vw) {
    var fs = fsel.length ? fsel : [], ok = fs.length ? showMe(fs).map(function (x) { return x.viz.id; }) : null;
    [].slice.call(vw.querySelectorAll('.vcard')).forEach(function (c) { c.classList.toggle('showme', !!ok && ok.indexOf(c.dataset.viz) >= 0); c.classList.toggle('noshow', !!ok && ok.indexOf(c.dataset.viz) < 0); });
    if (ok) ok.slice().reverse().forEach(function (id) { var c = vw.querySelector('.vcard[data-viz="' + id + '"]'); if (c) vw.insertBefore(c, vw.querySelector('.vcard')); });
    var hint = $('.hint', vw); if (hint && ok) hint.textContent = ok.length ? 'Show Me: ' + ok.length + ' view' + (ok.length === 1 ? '' : 's') + ' fit ' + fs.map(flabel).join(' + ') + ', first.' : 'No view takes all of ' + fs.map(flabel).join(', ') + ' at once. Pick fewer.';
  }
  DO.showme = function (c) {
    var fs = c.fields || [c.field], opts = showMe(fs), cc = AC.card('Show me ' + fs.map(flabel).join(' + ') + ' as…', opts.length ? opts.length + ' views fit all ' + fs.length + ' fields. The first is the best fit for this dataset.' : 'No view takes all of them at once. Pick fewer, or put some on as filters.');
    var g = h('div', 'dviews showme-grid', null, cc);
    opts.forEach(function (o, i) {
      var b = h('button', 'dview', null, g), sv = document.createElementNS(NS, 'svg'); b.appendChild(sv); S.render(sv, st.ds, o.viz.id, o.enc, { mini: true, W: 120, H: 70, look: st.look });
      h('span', null, (i ? '' : '★ ') + o.viz.glyph + ' ' + o.viz.title, b); b.title = o.viz.question; b.onclick = function () { A.setViz(o.viz.id, o.enc, true); clearFields(); };
    });
  };
  DO.fsput = function (c) { placeAll(c.fields.slice(), null); };
  DO.fstable = function (c) { var e = {}; e.x = (c.fields.filter(function (f) { return field(f).kind !== 'measure'; })[0]) || c.fields[0]; var m = c.fields.filter(function (f) { return field(f).kind === 'measure'; })[0]; if (m) e.y = m; A.setViz('table', e, true); };
  DO.fsfolder = function (c) {
    AC.askText('Put the ' + c.n + ' selected fields in a folder', 'Folders sit at the top of the Fields pane.', '', function (t) { if (!t) return; var C = F.custom(); c.fields.forEach(function (f) { C.folders[f] = t; }); F.save(C); clearFields(); A.paint(c.n + ' fields are in ' + t); });
  };
  DO.fsquick = function (c) { var P = window.SUITE_FILTERS; c.fields.forEach(function (f) { var k = field(f).kind; P.addQuick(f, k === 'measure' ? 'range' : k === 'time' ? 'date' : 'list'); }); clearFields(); };
  DO.fsquery = function (c) { SUITE_VIEWS.queryAdd(c.fields); clearFields(); };
  DO.fsclear = function () { clearFields(); clearMarks(); };

  /* ---- what a selection of marks does ---- */
  function common(c) { var L = c.members; return L.every(function (m) { return m.filt && m.filt[0] === L[0].filt[0]; }) ? L[0].filt[0] : null; }
  function rowsOfSel(c) {
    var seen = [], base = A.last().rows || S.D[st.ds];
    c.members.forEach(function (m) { (m.rows && m.rows.length ? m.rows : m.filt ? base.filter(function (r) { return r[m.filt[0]] === m.filt[1]; }) : []).forEach(function (r) { if (seen.indexOf(r) < 0) seen.push(r); }); });
    return seen;
  }
  function idxOf(c) { var all = S.D[st.ds], out = []; rowsOfSel(c).forEach(function (r) { var i = all.indexOf(r); if (i >= 0) out.push(i); }); return out; }
  WHEN.selmarks = function (c) { return c.kind === 'marks'; };
  WHEN.selfields = function (c) { return c.kind === 'fields'; };
  WHEN.selfield1 = function (c) { return c.kind === 'marks' && !!common(c); };
  WHEN.selhas = function () { return marksSel.list.length > 0 || fsel.length > 0; };
  WHEN.selnumeric = function (c) { return c.kind === 'marks' && c.members.every(function (m) { return typeof m.v === 'number'; }); };
  function keepSel(c, leave) {
    var f = common(c), vals = f ? c.members.map(function (m) { return m.filt[1]; }) : null; A.push();
    if (f) { var kind = leave ? 'nin' : 'in'; SUITE_FILTERS.dropFilter(kind, f); st.filters.push([kind, f, vals]); }
    else { var idx = idxOf(c), all = S.D[st.ds].map(function (_, i) { return i; }); st.filters.push(['rid', '', leave ? all.filter(function (i) { return idx.indexOf(i) < 0; }) : idx]); }
    var n = c.n; clearMarks(); A.paint((leave ? 'Left out ' : 'Kept only ') + n + ' selected marks');
  }
  DO.selkeep = function (c) { keepSel(c, false); };
  DO.selleave = function (c) { keepSel(c, true); };
  DO.selgroup = function (c) {
    var f = common(c), vals = c.members.map(function (m) { return m.filt[1]; });
    AC.askText('Group the ' + c.n + ' selected', 'They become one value of ' + flabel(f) + ' in every view: ' + vals.slice(0, 6).join(', ') + (vals.length > 6 ? '…' : ''), 'Group of ' + c.n, function (t) { if (!t) return; A.push(); st.filters.push(['grp', f, t, vals]); clearMarks(); A.paint(c.n + ' marks are now one: ' + t); });
  };
  DO.seldetails = function (c) { SUITE_VIEWS.rowsDialog(rowsOfSel(c), c.n + ' selected marks: the rows behind them'); };
  DO.seldim = function () { var v = $('#tiles'); v.classList.toggle('selfocus'); A.toast(v.classList.contains('selfocus') ? 'Everything but the selection is dimmed' : 'Dimming off'); };
  DO.selinvert = function (c) { var keys = c.members.map(function (m) { return m.key; }); marksSel = { list: [], map: {} }; setMarks(nodes().filter(function (n) { return n.closest('#view') && keys.indexOf(keyOf(n.__info)) < 0; }).map(function (n) { return n.__info; }), false); };
  DO.selsum = function (c) {
    var vs = c.members.map(function (m) { return m.v; }).filter(function (v) { return typeof v === 'number'; }), sum = vs.reduce(function (a, b) { return a + b; }, 0), all = AC.marks().reduce(function (a, n) { return a + n.__info.v; }, 0);
    var m0 = (c.members[0] || {}).m || (A.last() && A.last().enc && A.last().enc.y), nonadd = m0 && !S.additive(st.ds, m0);
    if (nonadd) { var rs = rowsOfSel(c); sum = rs.length ? S.kit.agg(rs, [], m0, S.aggOf(st.ds, m0))[0].v : 0; all = 0; }   /* R7-01: an average or an aggregate calculation is worked out over the selection's rows, not its marks added up */
    var cc = AC.card('The ' + c.n + ' selected' + (nonadd ? '' : ', added up'), 'Of the marks on screen'); AC.kv(cc, [['Marks', c.n], [nonadd ? 'Over their rows' : 'Total', fmt(sum)], ['Average', nonadd ? '' : fmt(sum / (vs.length || 1))], ['Smallest', fmt(Math.min.apply(null, vs))], ['Largest', fmt(Math.max.apply(null, vs))], ['Share of everything on screen', all ? (100 * sum / all).toFixed(1) + '%' : '']]);
    AC.next(cc, [['Keep only them', function () { DO.selkeep(c); }], ['Show their rows', function () { DO.seldetails(c); }]]);
  };
  DO.selcopy = function (c) { var rows = rowsOfSel(c), cols = Object.keys(rows[0] || {}); var t = [cols.join(',')].concat(rows.map(function (r) { return cols.map(function (k) { var v = String(r[k]); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(','); })).join('\n'); try { navigator.clipboard.writeText(t); } catch (e) { } A.toast(rows.length + ' rows of the selection copied as CSV'); };
  DO.selpick = function (c) { /* the selected marks' rows become a note-able set: pin one note over all */ DO.seldetails(c); };

  /* ---- search over every object and value (OS01) ---- */
  function search(q) {
    q = q.trim().toLowerCase(); var out = { Fields: [], Values: [], Views: [], Datasets: [], Actions: [] }; if (!q) return out;
    var has = function (s) { return String(s || '').toLowerCase().indexOf(q) >= 0; };
    S.fieldsOf(st.ds).forEach(function (f) { if (has(F.label(f)) || has(f.about) || has(f.field) || has(f.kind) || has(f.source_field) || has(f.synonyms)) out.Fields.push(f);   /* JD-OS01: synonyms too, as the Fields pane's find box */ });
    S.fieldsOf(st.ds).filter(function (f) { return ['dim', 'label', 'level', 'from', 'to'].indexOf(f.kind) >= 0; }).forEach(function (f) {
      var c = {}; S.D[st.ds].forEach(function (r) { if (has(r[f.field])) c[r[f.field]] = (c[r[f.field]] || 0) + 1; });
      Object.keys(c).sort(function (a, b) { return c[b] - c[a]; }).slice(0, 4).forEach(function (v) { out.Values.push({ f: f, v: S.D[st.ds].filter(function (r) { return String(r[f.field]) === v; })[0][f.field], n: c[v] }); });
    });
    out.Values = out.Values.slice(0, 10);
    S.fits(st.ds).forEach(function (v) { if (has(v.title) || has(v.question) || has(v.about)) out.Views.push(v); });
    R.datasets.forEach(function (d) { if (!d.hidden && (has(d.title) || has(d.blurb))) out.Datasets.push(d); });
    SUITE_OBJ.of('behavior').map(function (e) { return SUITE_OBJ.rec(e); }).forEach(function (b) { if ((b.mode === st.mode || b.mode === 'both') && (has(b.label) || has(b.about) || has(b.listed_under)) && out.Actions.map(function (x) { return x.label; }).indexOf(b.label) < 0) out.Actions.push(b); });
    out.Actions = out.Actions.slice(0, 8); return out;
  }
  function buildSearch() {
    var box = h('div', null, null, null); box.id = 'psearch'; var tabs = $('#tabs'); tabs.parentNode.insertBefore(box, tabs.nextSibling);
    var i = h('input', 'sinput', null, box); i.type = 'search'; i.placeholder = 'Search fields, values, views, actions  (Ctrl+K)'; i.setAttribute('aria-label', 'Search every object and value'); i.id = 'sinput';
    var res = h('div', null, null, box); res.id = 'sres'; res.hidden = true;
    function draw() {
      var r = search(i.value), n = 0; res.innerHTML = ''; res.hidden = !i.value.trim();
      Object.keys(r).forEach(function (g) {
        if (!r[g].length) return; h('div', 'sgroup', g, res);
        r[g].forEach(function (o) {
          var b = h('button', 'sres', null, res); n++; b.dataset.g = g;
          if (g === 'Fields') {
            b.appendChild(F.chip(o, { compact: true })); b.dataset.field = o.field; b.title = 'Drag onto a shelf or the view; double-click or Enter puts it on its best shelf; Shift+Enter or a click opens its menu';
            A.dragSource(b, { field: o.field });   /* r3: a found field is draggable like a chip in the Fields pane */
            var tm = null;   /* a click waits a moment, so a double-click (put it on its best shelf) is not eaten by the first click closing the list (BEAST r4) */
            b.onclick = function () { clearTimeout(tm); tm = setTimeout(function () { done(); var rc = b.getBoundingClientRect(); AC.open('field', { field: o.field }, rc.left - 6, rc.top); }, 260); };
            b.ondblclick = function () { clearTimeout(tm); putFound(o.field); };
          }
          if (g === 'Values') { h('span', 'sv', String(o.v), b); h('small', null, 'in ' + F.label(o.f) + ' · ' + o.n + ' rows', b); b.onclick = function () { done(); var rc = b.getBoundingClientRect(); AC.open('value', { info: { filt: [o.f.field, o.v], say: o.v + ' (' + F.label(o.f) + ')', rows: [] }, data: [o.f.field], title: o.v + ' · a value of ' + F.label(o.f) }, rc.left - 6, rc.top); }; }
          if (g === 'Views') { h('span', 'sv', o.glyph + ' ' + o.title, b); h('small', null, o.question, b); b.onclick = function () { done(); A.setViz(o.id, {}, true); }; }
          if (g === 'Datasets') { h('span', 'sv', o.title, b); h('small', null, o.n + ' rows', b); b.onclick = function () { done(); A.pickDataset(o.id); }; }
          if (g === 'Actions') { h('span', 'sv', o.label.replace(/\{\w+\}/g, '…'), b); h('small', null, o.listed_under, b); b.onclick = function () { var q = i.value; done(); AC.palette(); var pi = $('#palette input'); if (pi) { pi.value = q; pi.dispatchEvent(new Event('input')); } }; }
        });
      });
      if (!n && i.value.trim()) h('div', 'sgroup', 'Nothing matches “' + i.value + '” in fields, values, views, datasets or actions', res);
    }
    function done() { res.hidden = true; i.value = ''; }
    function putFound(f) { done(); DO.puton({ field: f }); }   /* the same one-step put-on as double-clicking a chip */
    i.oninput = draw;
    i.addEventListener('keydown', function (e) {
      e.stopPropagation();
      if (e.key === 'Escape') { done(); i.blur(); }
      if (e.key === 'Enter') { var f = res.querySelector('.sres'); if (f) { if (f.dataset.field && !e.shiftKey) putFound(f.dataset.field); else f.click(); } }
      if (e.key === 'ArrowDown') { e.preventDefault(); var f2 = res.querySelector('.sres'); if (f2) f2.focus(); }
    });
    res.addEventListener('keydown', function (e) {
      var bs = [].slice.call(res.querySelectorAll('.sres')), k = bs.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' && bs[k + 1]) { e.preventDefault(); bs[k + 1].focus(); } if (e.key === 'ArrowUp') { e.preventDefault(); (bs[k - 1] || i).focus(); } if (e.key === 'Escape') { done(); i.focus(); }
      if (e.key === 'Enter' && document.activeElement && document.activeElement.dataset.field) { e.preventDefault(); if (e.shiftKey) document.activeElement.click(); else putFound(document.activeElement.dataset.field); }   /* Enter: best shelf; Shift+Enter: the ranked menu */
      e.stopPropagation();
    });
    document.addEventListener('pointerdown', function (e) { if (!e.target.closest('#psearch') && !res.hidden) res.hidden = true; });
    return i;
  }
  function focusSearch() { A.openPanel(); var i = $('#sinput'); i.focus(); i.select(); }

  /* ---- keys from rows/keys.csv, and the sheet that lists them ---- */
  DO.keyshelp = function () {
    var cc = AC.card('Keys', 'From rows/keys.csv. Everything has a key path: Tab walks the panel, filter cards, quick filters and marks; Enter opens the menu on whatever has focus; / lists everything for it.');
    var tb = h('table', 'dtable', null, h('div', 'dtablewrap', null, cc)), tr = h('tr', null, null, tb); ['Key', 'What it does', 'Where'].forEach(function (x) { h('th', null, x, tr); });
    R.keys.forEach(function (k) { var r = h('tr', null, null, tb); var td = h('td', null, null, r); h('kbd', null, k.key, td); h('td', null, k.does, r); h('td', null, k.where, r); });
  };
  DO.searchbox = function () { focusSearch(); };
  DO.selectall = function () { var ns = nodes().filter(function (n) { return n.closest('#view'); }); setMarks(ns.map(function (n) { return n.__info; }), false); A.toast(ns.length + ' marks selected'); };
  var KEYDO = { 'ctrl+k': 'searchbox', '?': 'keyshelp', 'ctrl+a': 'selectall', escape: 'fsclear' };
  function norm(e) { return (e.ctrlKey || e.metaKey ? 'ctrl+' : '') + (e.shiftKey && e.key.length > 1 ? 'shift+' : '') + e.key.toLowerCase(); }
  /* JD-OS07: every object with a right-click menu is in the Tab order, and Shift+F10 or the menu key opens its menu (Enter too on
     shelves, parameters, connections and relationships); the selection box (B) picks marks by rectangle or by corner points from the keys */
  var FOCUSABLE = '#view, .shelf, .sparam, .connlist li, .srelline, .mfilter, .smf';
  function focusables() { [].slice.call(document.querySelectorAll(FOCUSABLE)).forEach(function (n) { if (!n.hasAttribute('tabindex') && !/BUTTON|INPUT|SELECT|A/.test(n.tagName)) n.setAttribute('tabindex', '0'); }); }
  function menuKey(t) { var r = t.getBoundingClientRect(); t.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: r.left + Math.min(r.width / 2, 24), clientY: r.top + Math.min(r.height / 2, 16) })); }
  var kb = null;
  function kbDraw() {
    var svg = $('#view'), box = svg.getBoundingClientRect(), k = (svg.viewBox.baseVal.width || box.width) / box.width, X = function (p) { return [((p[0] - box.left) * k).toFixed(1), ((p[1] - box.top) * k).toFixed(1)]; };
    if (!kb.g || !kb.g.isConnected) { kb.g = document.createElementNS(NS, 'g'); kb.g.setAttribute('class', 'selarea kbox'); svg.appendChild(kb.g); }
    kb.g.innerHTML = '';
    var r = document.createElementNS(NS, kb.pts.length ? 'polyline' : 'rect'); kb.g.appendChild(r);
    if (kb.pts.length) r.setAttribute('points', kb.pts.concat([kb.b, kb.pts[0]]).map(function (p) { return X(p).join(','); }).join(' '));
    else { var a = X([Math.min(kb.a[0], kb.b[0]), Math.min(kb.a[1], kb.b[1])]); r.setAttribute('x', a[0]); r.setAttribute('y', a[1]); r.setAttribute('width', Math.abs(kb.b[0] - kb.a[0]) * k); r.setAttribute('height', Math.abs(kb.b[1] - kb.a[1]) * k); }
    var c = document.createElementNS(NS, 'circle'), cp = X(kb.b); c.setAttribute('cx', cp[0]); c.setAttribute('cy', cp[1]); c.setAttribute('r', 5); c.setAttribute('class', 'kcorner'); kb.g.appendChild(c);
  }
  DO.kbox = function () {
    var svg = $('#view'), box = svg.getBoundingClientRect(), f = document.activeElement && document.activeElement.closest && document.activeElement.closest('#view .mk'), r = f && f.getBoundingClientRect(), c = r ? [r.left + r.width / 2, r.top + r.height / 2] : [box.left + box.width / 2, box.top + box.height / 2];
    kb = { a: [c[0] - 30, c[1] - 30], b: [c[0] + 30, c[1] + 30], pts: [], back: document.activeElement }; kbDraw(); svg.focus();
    A.toast('Selection box: arrows move the corner, Shift+arrows move the whole box, Space drops a corner point (a lasso), Enter picks what is inside, Esc cancels');
  };
  function kbKey(e) {
    var d = e.shiftKey ? 8 : 16, dx = { ArrowLeft: -d, ArrowRight: d }[e.key] || 0, dy = { ArrowUp: -d, ArrowDown: d }[e.key] || 0;
    e.preventDefault(); e.stopPropagation();
    if (dx || dy) { if (e.shiftKey) { kb.a = [kb.a[0] + dx, kb.a[1] + dy]; kb.pts = kb.pts.map(function (p) { return [p[0] + dx, p[1] + dy]; }); } kb.b = [kb.b[0] + dx, kb.b[1] + dy]; return kbDraw(); }
    if (e.key === ' ') { if (!kb.pts.length) kb.pts.push(kb.a.slice()); kb.pts.push(kb.b.slice()); return kbDraw(); }
    var g = kb.g, lasso = kb.pts.length >= 2, pts = lasso ? kb.pts.concat([kb.b]) : [kb.a, kb.b]; if (g) g.remove(); kb = null;
    if (e.key !== 'Enter') return A.toast('Selection box cancelled');
    var hit = inArea(lasso, pts); if (hit.length) { setMarks(hit.map(function (n) { return n.__info; }), false); A.toast(hit.length + ' mark' + (hit.length === 1 ? '' : 's') + ' picked from the keys (' + (lasso ? 'lasso' : 'box') + '). Press / or Shift+F10 for what to do with them.'); hit[0].focus(); }
    else A.toast('No marks inside');
  }
  function keys(e) {
    var typing = /INPUT|TEXTAREA|SELECT/.test((e.target || {}).tagName);
    var n = norm(e), mk = e.target && e.target.classList && e.target.classList.contains && e.target.classList.contains('mk') && e.target.__info;
    if (n === 'ctrl+k') { e.preventDefault(); return DO.searchbox(); }
    if (typing) return;
    if (kb) return kbKey(e);
    if (e.key === 'Tab') focusables();
    var ae = document.activeElement;
    if ((e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) && ae && ae !== document.body) { e.preventDefault(); e.stopPropagation(); return menuKey(ae); }
    if (e.key === 'Enter' && ae && ae.matches && ae.matches('.shelf, .sparam, .connlist li, .srelline, #view')) { e.preventDefault(); e.stopPropagation(); return menuKey(ae); }
    if ((e.key === 'b' || e.key === 'B') && !e.ctrlKey && !e.metaKey && !e.altKey && ae && ae.closest && ae.closest('#view')) { e.preventDefault(); e.stopPropagation(); return DO.kbox(); }
    if (mk && e.key === ' ') { e.preventDefault(); e.stopPropagation(); return toggle(e.target.__info); }
    if (mk && (e.key === 'ArrowRight' || e.key === 'ArrowLeft' || e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      var ns = nodes().filter(function (x) { return x.closest('#view'); }), i = ns.indexOf(e.target), nx = ns[(i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1) + ns.length) % ns.length];
      e.preventDefault(); if (nx) { nx.focus(); if (e.shiftKey) setMarks([nx.__info], true); } return;
    }
    if (n === 'ctrl+a') { e.preventDefault(); return DO.selectall(); }
    if (e.key === '?') { e.preventDefault(); return DO.keyshelp(); }
    if (e.key === 'Escape' && (marksSel.list.length || fsel.length)) { DO.fsclear(); }
  }

  function afterPaint() {
    focusables(); if (kb && !(kb.g && kb.g.isConnected)) kb = null;
    var keep = marksSel.list.filter(function (m) { return nodes().some(function (n) { return keyOf(n.__info) === m.key; }); }); marksSel.list = keep; marksSel.map = {}; keep.forEach(function (m) { marksSel.map[m.key] = m; });
    fsel = fsel.filter(function (f) { return S.fieldOf(st.ds, f); });
    paintSel(); paintFields();
  }
  function boot() {
    buildSearch(); wireFields(); $('#view').addEventListener('pointerdown', startArea); $('#view').addEventListener('dragstart', function (e) { e.preventDefault(); }); document.addEventListener('keydown', keys, true);
    if (!$('#seltools')) bar();
  }
  window.SUITE_SELECT = { click: click, redirect: redirect, dragging: dragging, drop: drop, afterPaint: afterPaint, clickers: clickers, marks: function () { return marksSel.list; }, fields: function () { return fsel.slice(); }, setMarks: setMarks, toggleField: toggleField, clear: function () { clearMarks(); clearFields(); }, search: search, showMe: showMe, nodes: nodes, keyOf: keyOf, ctx: selCtx, fieldCtx: fieldCtx, setTool: function (t) { tool = t; bar(); } };
  boot();
})();
