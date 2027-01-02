/* Trace and spin out (the "where did this come from?" flex).
   Pick any mark that stands for people or events (a patient, a stay, a month of paid claims) and rewind the data behind it
   to the file and line it came in on: the roster line that first named the patient, every line the gate held or noted,
   each claim's original, cancel and replacement, what the store believed before a later drop changed it, the stays
   built from several bills, the reality flags and the planted test cases, up to the row Studio shows. Then spin out a
   layer: a key flag of that patient (alone, with relatives, with everyone sharing their doctor, or everyone carrying the
   same warnings) and a dashboard of every table and its trail on just them.
   Rows: rows/tracesrc-<pack>.csv (which source has a trail and its tables), rows/trace-stages.csv (the lanes, written by
   data/examples/gearwell/trail/build.py), rows/tracetakes.csv (the two takes), rows/spinscope.csv (how far a layer reaches),
   rows/spinsheets.csv (the layer's sheets). The trail itself is a dataset (gw-trail) built by DuckDB steps kept as rows.
   Address: ?trace=<member id or name>&take=tape|board, ?spinout=<member id or name>&scope=me|family|care|alike. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN;
  var store = {
    get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
  };
  var reduce = function () { return (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) || document.body.classList.contains('less') || !!(window.FEEL && FEEL.less); };
  function play(cue) { if (window.FEEL) try { FEEL.play(cue); } catch (e) { } }
  function stages() { return (R.trace || []).slice().sort(function (a, b) { return a.order - b.order; }); }
  function stageOf(id) { return stages().filter(function (s) { return s.stage === id; })[0] || { stage: id, label: id, colour: '#888' }; }
  function takes() { return R.tracetakes || []; }
  function scopes() { return (R.spinscope || []).slice().sort(function (a, b) { return a.order - b.order; }); }
  function tabs(s) { return String(s || '').split('|').map(function (t) { return t.replace(/^dataset:/, ''); }); }
  function srcOf(ds) { return (R.sources || []).filter(function (s) { return tabs(s.tables).indexOf(ds) >= 0; })[0]; }
  function srcId(s) { return s ? String(s.id).replace(/^source:/, '') : ''; }
  /* the trail config for a dataset: its source has a row in tracesrc, or it is the trail itself */
  function cfgFor(ds) {
    var s = srcId(srcOf(ds));
    return (R.tracesrc || []).filter(function (t) { return t.source === s || t.trail === ds || t.suspects === ds; })[0] || null;
  }
  function cfg() { return cfgFor(st.ds); }
  function money(v) { var n = Number(v); return isFinite(n) ? '$' + n.toLocaleString(undefined, { maximumFractionDigits: 0 }) : String(v); }

  /* the people behind a mark: every distinct key on the rows it stands for */
  function membersOf(c) {
    var k = cfg(); if (!k || !S.fieldOf(st.ds, k.key)) return [];
    var rows = c && c.info ? AC.rowsOf(c.info) : [], seen = {}, out = [];
    rows.forEach(function (r) { var v = r[k.key]; if (v != null && v !== '' && !seen[v]) { seen[v] = 1; out.push(v); } });
    return out;
  }
  WHEN.traceable = function (c) { return membersOf(c).length > 0; };

  function loadTrail(k) { return S.load([k.trail, k.suspects, k.family, k.care].filter(Boolean), { only: true }); }
  function suspectOf(k, m) { return (S.D[k.suspects] || []).filter(function (r) { return r[k.key] === m || r.member_id === m; })[0]; }
  function resolve(k, q) {   /* a member id or a name, from the address or a search */
    var rows = S.D[k.suspects] || [], ql = String(q || '').toLowerCase();
    var hit = rows.filter(function (r) { return r.member_id === q || r[k.key] === q; })[0] || rows.filter(function (r) { return String(r[k.key]).toLowerCase().indexOf(ql) >= 0; })[0];
    return hit ? hit[k.key] : null;
  }

  /* ---- what we believed then: claims that were later corrected, folded as of a drop ---- */
  var KORDER = { 'claim arrived': 0, 'claim cancelled': 1, 'claim replaced': 2 };
  function believed(evs, asOf) {
    var by = {}, holds = 0, flags = 0, changes = 0, known = 0;
    evs.forEach(function (e) {
      if (!e.learned || e.learned > asOf) return;
      if (e.stage !== 'planted' && e.stage !== 'layer') known++;
      if (e.stage === 'gate') holds++;
      if (e.stage === 'reality') flags++;
      if (e.stage === 'admit') changes++;
      if (KORDER[e.kind] == null) return;
      var cur = by[e.ref];
      if (!cur || e.learned > cur.learned || (e.learned === cur.learned && KORDER[e.kind] >= KORDER[cur.kind])) by[e.ref] = e;
    });
    var paid = 0, n = 0, refs = Object.keys(by);
    refs.forEach(function (r) { n++; if (by[r].kind !== 'claim cancelled') paid += Number(by[r].after) || 0; });
    return { paid: paid, claims: n, refs: refs, by: by, holds: holds, flags: flags, changes: changes, known: known };
  }

  /* ---- the trace pane ---- */
  var ui = { el: null, m: null, k: null, evs: [], months: [], asOf: '', take: store.get('suite.trace.take') || 'tape', off: {}, timer: null, pick: null, order: store.get('suite.trace.order') || 'first', openBeat: null, opening: store.get('suite.trace.open') || 'pullback', dock: store.get('suite.trace.dock') || 'side', pos: store.get('suite.trace.pos') };
  /* Where the pane sits (Will, 2027-01-01: "the box on the right covers things and can't be moved, closed, or shrunk"):
     side (docked, the view makes room), float (dragged by its header anywhere, resizable, the view takes the full width),
     min (a slim tab on the edge; press it to bring the pane back). Remembered as suite.trace.dock. */
  var DOCKS = ['side', 'float', 'min'];
  function setDock(d) {
    if (DOCKS.indexOf(d) < 0) d = 'side'; ui.dock = d; store.set('suite.trace.dock', d); play(d === 'min' ? 'close' : 'morph');
    if (ui.el) render();
  }
  function applyDock(el) {
    DOCKS.forEach(function (d) { el.classList.toggle('dock-' + d, ui.dock === d); document.body.classList.toggle('trace-' + d, ui.dock === d); });
    if (ui.dock === 'float' && ui.pos) { el.style.left = ui.pos.x + 'px'; el.style.top = ui.pos.y + 'px'; if (ui.pos.w) el.style.width = ui.pos.w + 'px'; if (ui.pos.h) el.style.height = ui.pos.h + 'px'; el.style.maxHeight = Math.max(180, innerHeight - ui.pos.y - 10) + 'px'; }
    else { el.style.left = el.style.top = el.style.width = el.style.height = el.style.maxHeight = ''; }
  }
  /* drag the pane by its header: it pops out to float where it is dropped, kept inside the window */
  function dragHead(head, el) {
    head.addEventListener('pointerdown', function (e) {
      if (e.button !== 0 || e.target.closest('button,input,a,label')) return;
      var r = el.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top, moved = false;
      function mv(ev) {
        if (!moved && Math.abs(ev.clientX - e.clientX) + Math.abs(ev.clientY - e.clientY) < 6) return;
        if (!moved) { moved = true; if (ui.dock !== 'float') { ui.pos = { x: r.left, y: r.top, w: r.width, h: Math.min(r.height, innerHeight - 80) }; ui.dock = 'float'; store.set('suite.trace.dock', 'float'); applyDock(el); } el.classList.add('dragging'); }
        var x = Math.max(0, Math.min(innerWidth - 120, ev.clientX - dx)), y = Math.max(0, Math.min(innerHeight - 48, ev.clientY - dy));
        el.style.left = x + 'px'; el.style.top = y + 'px'; el.style.maxHeight = Math.max(180, innerHeight - y - 10) + 'px'; ui.pos.x = x; ui.pos.y = y;
      }
      function up() { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (moved) { el.classList.remove('dragging'); store.set('suite.trace.pos', ui.pos); play('drop'); render(); } }
      addEventListener('pointermove', mv); addEventListener('pointerup', up);
    });
    head.addEventListener('dblclick', function (e) { if (!e.target.closest('button,input')) setDock(ui.dock === 'float' ? 'side' : 'float'); });
    if (window.ResizeObserver) { var ro = new ResizeObserver(function () { if (ui.dock === 'float' && ui.pos && el.isConnected && !el.classList.contains('dragging')) { var r = el.getBoundingClientRect(); if (Math.abs(r.width - (ui.pos.w || 0)) > 2 || Math.abs(r.height - (ui.pos.h || 0)) > 2) { ui.pos.w = Math.round(r.width); ui.pos.h = Math.round(r.height); store.set('suite.trace.pos', ui.pos); } } }); ro.observe(el); }
  }
  /* How the view opens beside the tape (Will, 2027-01-01: the first screen of bars was weak; lead with a zoom-out or a summary).
     rows/traceopen.csv: pullback (start on the robot, pull back to all 400) and summary (a dashboard of just this robot). */
  function openings() { return (R.traceopen || []).slice().sort(function (a, b) { return a.order - b.order; }); }
  function openingOf(id) { return openings().filter(function (o) { return o.id === id; })[0] || openings()[0]; }
  function close() {
    if (!ui.el) return; stopRewind();
    var el = ui.el; ui.el = null; ui.m = null; el.classList.add('out'); play('close');
    setTimeout(function () { el.remove(); }, reduce() ? 0 : 220);
    document.body.classList.remove('tracing', 'trace-tape', 'trace-board', 'trace-side', 'trace-float', 'trace-min');
  }
  function open(m, k, take, lead) {
    k = k || cfg(); if (!k) return A.toast('This dataset has no recorded road to rewind');
    if (take) ui.take = take;
    if (lead) ui.opening = lead;
    return loadTrail(k).then(function () {
      var name = resolve(k, m); if (!name) { play('refuse'); A.toast('No trail for ' + m); return; }
      var same = name === ui.m;
      ui.m = name; ui.k = k; ui.pick = null; if (!same) ui.openBeat = null;
      ui.evs = (S.D[k.trail] || []).filter(function (r) { return r[k.key] === name; });
      ui.months = monthsBetween(ui.evs); ui.asOf = ui.months[ui.months.length - 1] || '';
      render(); play('open');
      if (lead) return lead_(name, k);
    });
  }
  /* put the view the opening names in front of the tape; summary reuses the spin-out dashboard on just this robot */
  function lead_(m, k) {
    var o = openingOf(ui.opening); if (!o) return;
    if (o.mode === 'summary') return spin(m, k, scopes()[0], true);
    if (!S.byId('datasets', o.ds)) return;
    var sus = suspectOf(k, m) || {};
    return S.load(o.ds, { only: true }).then(function () {
      A.push(); st.ds = o.ds; st.viz = o.viz; st.enc = encOf(o.enc); st.filters = []; st.year = null;
      st.ext = st.ext || {}; delete st.ext.dash; delete st.ext.agg; delete st.ext.drill; delete st.ext.spun;
      focus = { id: sus.member_id || m, m: m, played: false };
      return A.paint(m + ' among every robot: the ring is them');
    });
  }
  /* the camera: start close on the ringed robot, ease back to the whole view (off under reduced motion) */
  var focus = null;
  function camera() {
    var svg = document.getElementById('view'); if (!svg) return; var old = svg.querySelector('.trfocus'); if (old) old.remove(); if (!focus) return;
    focus.full = (svg.getAttribute('viewBox') || '0 0 800 500').split(' ').map(Number);   /* what the last paint drew: the camera always lands here */
    var o = openingOf('pullback'), enc = encOf(o && o.enc);
    if (st.ds !== (o && o.ds) || st.enc.detail !== enc.detail) { focus = null; return; }
    var mk = [].slice.call(svg.querySelectorAll('circle.mk')).filter(function (n) { return n.getAttribute('data-k') === focus.id; })[0];
    if (!mk) return;
    var cx = +mk.getAttribute('cx'), cy = +mk.getAttribute('cy'), r = +mk.getAttribute('r') || 5;
    var NSs = 'http://www.w3.org/2000/svg', g = document.createElementNS(NSs, 'g'); g.setAttribute('class', 'trfocus'); g.setAttribute('aria-hidden', 'true');
    var ring = document.createElementNS(NSs, 'circle'); ring.setAttribute('cx', cx); ring.setAttribute('cy', cy); ring.setAttribute('r', r + 7); g.appendChild(ring);
    var ring2 = ring.cloneNode(); ring2.setAttribute('class', 'wave'); g.appendChild(ring2);
    var vb0 = (svg.getAttribute('viewBox') || '0 0 800 500').split(' ').map(Number), W = vb0[2], H = vb0[3];
    var rows = S.D[(ui.k || {}).suspects] || [], me = rows.filter(function (x) { return x.member_id === focus.id; })[0] || {};
    var rank = 1 + rows.filter(function (x) { return x.look_closer > (me.look_closer || 0); }).length;
    var t = document.createElementNS(NSs, 'text'); t.setAttribute('x', cx + (cx > W * 0.7 ? -(r + 12) : r + 12)); t.setAttribute('y', cy - r - 6); t.setAttribute('text-anchor', cx > W * 0.7 ? 'end' : 'start');
    t.textContent = focus.m + ' · #' + rank + ' of ' + rows.length + ' to look closer'; g.appendChild(t);
    svg.appendChild(g);
    if (focus.played) return;
    /* start once painting has settled (the tape and the stage resize repaint right after the opening), so no frame is lost */
    clearTimeout(focus.wait); focus.wait = setTimeout(function () { pull(); }, 320);
  }
  function pull() {
    var svg = document.getElementById('view'); if (!focus || focus.played || !svg) return;
    var mk = [].slice.call(svg.querySelectorAll('circle.mk')).filter(function (n) { return n.getAttribute('data-k') === focus.id; })[0]; if (!mk) return;
    focus.played = true; if (reduce()) return;
    var cx = +mk.getAttribute('cx'), cy = +mk.getAttribute('cy'), vb0 = (svg.getAttribute('viewBox') || '0 0 800 500').split(' ').map(Number), W = vb0[2], H = vb0[3];
    var z = 7, w0 = W / z, h0 = H / z, x0 = Math.max(0, Math.min(W - w0, cx - w0 / 2)), y0 = Math.max(0, Math.min(H - h0, cy - h0 / 2)), t0 = null, last = null, hold = 420, dur = 1500;
    svg.setAttribute('viewBox', [x0, y0, w0, h0].join(' ')); svg.classList.add('camera');
    function ease(p) { return 1 - Math.pow(1 - p, 3); }
    function step(ts) {
      if (t0 == null) t0 = ts; if (last != null && ts - last > 80) t0 += ts - last - 16; last = ts;   /* a long frame pauses the camera instead of skipping ahead */
      var p = Math.max(0, Math.min(1, (ts - t0 - hold) / dur)), e = ease(p), v = document.getElementById('view'); if (!v) return;
      if (focus && focus.full) { W = focus.full[2]; H = focus.full[3]; }
      v.setAttribute('viewBox', [x0 * (1 - e), y0 * (1 - e), w0 + (W - w0) * e, h0 + (H - h0) * e].map(function (q) { return q.toFixed(2); }).join(' '));
      if (p < 1) requestAnimationFrame(step); else { v.setAttribute('viewBox', '0 0 ' + W + ' ' + H); v.classList.remove('camera'); play('done'); }
    }
    play('wave'); requestAnimationFrame(step);
  }
  function monthsBetween(evs) {   /* every calendar month from the first drop to the last, so the clock moves one drop at a time */
    var ls = evs.map(function (e) { return e.learned; }).filter(function (m) { return /^\d{4}-\d{2}$/.test(m); }).sort(); if (!ls.length) return [];
    var out = [], y = +ls[0].slice(0, 4), m = +ls[0].slice(5, 7), end = ls[ls.length - 1];
    for (var g = 0; g < 400; g++) { var s = y + '-' + (m < 10 ? '0' : '') + m; out.push(s); if (s >= end) break; m++; if (m > 12) { m = 1; y++; } }
    return out;
  }

  /* ---- reading aids, all rows: rows/tracerefs.csv (keys read as words), tracefeeds.csv (feed names),
     tracebeats.csv (which kinds fold into a claim's story), tracejoin.csv (which planted case explains which story) ---- */
  var refRules = null;
  function plain(s) {
    if (!refRules) refRules = (R.tracerefs || []).slice().sort(function (a, b) { return a.order - b.order; }).map(function (r) { try { return [new RegExp(r.pattern, 'g'), r.replace]; } catch (e) { return null; } }).filter(Boolean);
    s = String(s == null ? '' : s); refRules.forEach(function (r) { s = s.replace(r[0], r[1]); }); return s;
  }
  function feedLabel(f) { var r = (R.tracefeeds || []).filter(function (x) { return x.feed === f; })[0]; return r ? r.label : f; }
  function beatRule(kind) { return (R.tracebeats || []).filter(function (b) { return b.kind === kind; })[0] || null; }
  function storyKey(e) { return String(e.ref || '').replace(/^(claim|member):/, ''); }
  function ranked() { var k = ui.k; return (S.D[k.suspects] || []).slice().sort(function (a, b) { return b.look_closer - a.look_closer; }).map(function (r) { return r[k.key]; }); }

  /* a patient's road as beats: every version of one claim is one story; a planted case joins the story it explains
     (tracejoin) or shows once with the drops it spans; everything else is a beat of its own */
  function beats(evs) {
    var out = [], stories = {}, planted = [];
    evs.forEach(function (e) {
      var br = beatRule(e.kind);
      if (br && br.joins === 'tag') { planted.push(e); return; }
      if (br && br.joins === 'story' && storyKey(e)) {
        var key = storyKey(e), s = stories[key];
        if (!s) { s = stories[key] = { id: 's:' + key, story: true, key: key, steps: [], tags: [] }; out.push(s); }
        s.steps.push(e); return;
      }
      out.push({ id: 'e:' + out.length + ':' + e.kind, story: false, steps: [e], tags: [] });
    });
    var ord = function (a, b) { var x = a.learned || '0000', y = b.learned || '0000'; if (x !== y) return x < y ? -1 : 1; return (KORDER[a.kind] || 0) - (KORDER[b.kind] || 0); };
    out.forEach(function (b) { b.steps.sort(ord); });
    var joins = R.tracejoin || [], loose = {};
    planted.forEach(function (p) {
      var j = joins.filter(function (x) { return x.code === p.ref; })[0], host = null;
      if (j) host = out.filter(function (b) { return b.story && b.steps.some(function (s) { return s.kind === j.joins && s.learned === p.learned; }) && !b.tags.some(function (t) { return t.ref === p.ref && t.learned === p.learned; }); })[0];
      if (host) { host.tags.push(p); return; }
      var key = p.ref + '|' + p.what;
      if (loose[key]) { loose[key].steps.push(p); return; }
      loose[key] = { id: 'p:' + key, story: false, planted: true, steps: [p], tags: [] }; out.push(loose[key]);
    });
    out.forEach(function (b) {
      b.steps.sort(ord);
      var s0 = b.steps[0]; b.learned = s0.learned || ''; b.last = b.steps[b.steps.length - 1].learned || ''; b.stage = b.story ? 'conform' : s0.stage;
      if (b.story && b.steps.length < 2) { b.story = false; b.stage = s0.stage; }
      b.stages = b.steps.concat(b.tags).map(function (e) { return e.stage; });
    });
    return out;
  }
  function storyTitle(b) {
    var f = b.steps.filter(function (e) { return e.feed; })[0], day = b.steps.filter(function (e) { return e.day; })[0];
    return (f ? feedLabel(f.feed) : 'Claim') + (day ? ' for ' + day.day : '');
  }
  function storyPaid(b) {
    var first = null, last = null, cancelled = false;
    b.steps.forEach(function (e) {
      if (e.kind === 'claim arrived' && first == null && e.after !== '') first = Number(e.after);
      if ((e.kind === 'claim replaced' || e.kind === 'believed then') && e.after !== '') last = Number(e.after);
      if (e.kind === 'claim cancelled') cancelled = true; if (e.kind === 'claim replaced') cancelled = false;
    });
    if (first == null && last == null) return '';
    if (last == null || last === first) return cancelled ? money(first) + ', cancelled' : money(first);
    return (first == null ? '' : money(first) + ' → ') + money(last);
  }
  function visibleBeat(b) { return b.stages.some(function (s) { return !ui.off[s]; }); }

  function render() {
    stopRewind();
    var k = ui.k, m = ui.m, sus = suspectOf(k, m) || {};
    var first = !ui.el;
    if (first) {
      ui.el = h('aside', 'trace', null, document.body); ui.el.id = 'trace'; ui.el.setAttribute('role', 'dialog');
      ui.el.addEventListener('keydown', keys); ui.el.tabIndex = -1;
    }
    var el = ui.el; el.innerHTML = ''; el.setAttribute('aria-label', 'Where ' + m + ' came from');
    el.className = 'trace take-' + ui.take + (first && !reduce() ? ' in' : '');
    document.body.classList.add('tracing'); document.body.classList.remove('trace-tape', 'trace-board'); document.body.classList.add('trace-' + ui.take);
    applyDock(el);
    if (ui.dock === 'min') {   /* the slim tab: the robot's name on the edge, press to bring the pane back */
      var tab = h('button', 'trmintab', null, el); tab.type = 'button'; tab.title = 'Bring back where ' + m + ' came from'; tab.setAttribute('aria-label', 'Bring back where ' + m + ' came from');
      h('span', 'trminglyph', '⏪', tab); h('span', 'trminname', m, tab);
      tab.onclick = function () { setDock('side'); };
      var tx = h('button', 'trminx', '×', el); tx.type = 'button'; tx.title = 'Close (Esc)'; tx.setAttribute('aria-label', 'Close'); tx.onclick = close;
      return;
    }
    ui.beats = beats(ui.evs);

    /* header: who, why, and the way to the next patient */
    var head = h('header', 'trhead', null, el); dragHead(head, el); head.title = 'Drag to move · double-click to ' + (ui.dock === 'float' ? 'dock it again' : 'pop it out');
    var bar = h('div', 'trbar', null, head);
    h('small', 'trkick', 'Rewind where it came from', bar);
    var tools = h('div', 'trtools', null, bar);
    var seg = h('span', 'trseg', null, tools); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Take');
    takes().forEach(function (t) {
      var b = h('button', 'trtake' + (t.id === ui.take ? ' on' : ''), t.glyph + ' ' + t.label, seg); b.type = 'button'; b.title = t.about; b.setAttribute('aria-pressed', t.id === ui.take);
      b.onclick = function () { ui.take = t.id; store.set('suite.trace.take', t.id); play('morph'); render(); };
    });
    var og = h('span', 'tropen', null, tools); og.setAttribute('role', 'group'); og.setAttribute('aria-label', 'What the view shows beside the tape');
    openings().forEach(function (o) {
      var b = h('button', 'tropenb' + (o.id === ui.opening ? ' on' : ''), o.glyph + ' ' + o.label, og); b.type = 'button'; b.title = o.about; b.setAttribute('aria-pressed', o.id === ui.opening);
      b.onclick = function () { ui.opening = o.id; store.set('suite.trace.open', o.id); play('morph'); render(); lead_(ui.m, ui.k); };
    });
    var sp = h('button', 'trspin', '✦ Spin out', tools); sp.type = 'button'; sp.title = 'Spin out a layer: a key flag around this patient and a dashboard of every table and its trail on just them'; sp.onclick = function () { spinCard(m, k, el); };
    var ask = h('button', 'trask', 'Ask your AI', tools); ask.type = 'button'; ask.title = 'Copy a question about this patient’s road, with the events, for any AI you use';
    ask.onclick = function () { copyQuestion(m, sus); };
    var dk = h('span', 'trdock', null, tools); dk.setAttribute('role', 'group'); dk.setAttribute('aria-label', 'Where the pane sits');
    var mn = h('button', 'trdockb trshrink', '▁', dk); mn.type = 'button'; mn.title = 'Shrink to a tab on the edge (the view gets the room)'; mn.setAttribute('aria-label', 'Shrink the pane'); mn.onclick = function () { setDock('min'); };
    var fl = h('button', 'trdockb trpop', ui.dock === 'float' ? '⇥' : '⧉', dk); fl.type = 'button'; fl.title = ui.dock === 'float' ? 'Dock it back on the side' : 'Pop it out: drag it anywhere and resize it'; fl.setAttribute('aria-label', fl.title); fl.onclick = function () { setDock(ui.dock === 'float' ? 'side' : 'float'); };
    var x = h('button', 'trx', '×', dk); x.type = 'button'; x.title = 'Close (Esc)'; x.setAttribute('aria-label', 'Close'); x.onclick = close;

    var who = h('div', 'trwho', null, head), rk = ranked(), at = rk.indexOf(m);
    var pv = h('button', 'trprev', '‹', who); pv.type = 'button'; pv.disabled = at <= 0; pv.title = 'The patient ranked just above (←)'; pv.setAttribute('aria-label', 'Previous patient');
    pv.onclick = function () { step(-1); };
    var tt = h('div', 'trtitle', null, who); h('h2', null, m, tt);
    var sub = h('p', 'trsub', null, tt);
    sub.textContent = (sus.member_id ? sus.member_id + ' · ' : '') + (at >= 0 ? '#' + (at + 1) + ' of ' + rk.length + ' to look closer · ' : '') + ui.evs.length + ' things on the road, ' + ui.beats.length + ' beats';
    var nx = h('button', 'trnext', '›', who); nx.type = 'button'; nx.disabled = at < 0 || at >= rk.length - 1; nx.title = 'The patient ranked just below (→)'; nx.setAttribute('aria-label', 'Next patient');
    nx.onclick = function () { step(1); };
    if (sus.why) { var why = h('div', 'trwhy2', null, head); String(sus.why).split(', ').forEach(function (w) { h('span', 'trpill', w, why); }); }

    /* the road bar: one segment per stage, as wide as its share of the road; tap to hide or show it */
    var cnt = {}; ui.evs.forEach(function (e) { cnt[e.stage] = (cnt[e.stage] || 0) + 1; });
    var road = h('div', 'trroad', null, el), segs = h('div', 'trchips', null, road), lab = h('small', 'trroadlab', 'Each colour is a stage of the road. Tap one to hide it.', road);
    segs.setAttribute('role', 'group'); segs.setAttribute('aria-label', 'Stages of the road');
    stages().forEach(function (s) {
      if (!cnt[s.stage]) return;
      var c = h('button', 'trchip' + (ui.off[s.stage] ? ' off' : '') + (s.stage === 'planted' ? ' key' : ''), null, segs); c.type = 'button';
      c.style.setProperty('--sc', s.colour); c.style.flexGrow = String(Math.max(1, Math.sqrt(cnt[s.stage]))); c.dataset.stage = s.stage;
      h('b', null, String(cnt[s.stage]), c);
      var say = s.label + ' · ' + cnt[s.stage] + (ui.off[s.stage] ? ' · hidden, tap to show' : ' · tap to hide');
      c.setAttribute('aria-label', say); c.setAttribute('aria-pressed', String(!ui.off[s.stage]));
      c.title = s.about + (s.stage === 'planted' ? '\nFrom the answer key the build wrote: shown so you can see what the road caught. The load never reads it.' : '');
      var hi = function () { lab.textContent = say; lab.style.setProperty('--sc', s.colour); lab.classList.add('on'); };
      c.onmouseenter = hi; c.onfocus = hi;
      c.onmouseleave = c.onblur = function () { lab.textContent = 'Each colour is a stage of the road. Tap one to hide it.'; lab.classList.remove('on'); };
      c.onclick = function () { ui.off[s.stage] = !ui.off[s.stage]; play('tick'); render(); var again = ui.el.querySelector('.trchip[data-stage="' + s.stage + '"]'); if (again) again.focus(); };
    });

    /* as of: rewind the clock and see what we believed then */
    var clock = h('div', 'trclock', null, el);
    var rw = h('button', 'trrewind', '⏪ Rewind', clock); rw.type = 'button'; rw.title = 'Play the road backwards, drop by drop, to the first line that named this patient';
    rw.onclick = function () { if (ui.timer) stopRewind(); else rewind(); };
    var lb = h('label', 'trasof', null, clock); h('span', null, 'As of', lb);
    var rng = document.createElement('input'); rng.type = 'range'; rng.min = 0; rng.max = Math.max(0, ui.months.length - 1); rng.value = Math.max(0, ui.months.indexOf(ui.asOf)); rng.setAttribute('aria-label', 'As of drop');
    lb.appendChild(rng); var mo = h('b', 'trmonth', ui.asOf || 'now', lb);
    rng.oninput = function () { ui.asOf = ui.months[+rng.value]; mo.textContent = ui.asOf; paintAsOf(); };
    if (ui.take === 'tape') {
      var od = h('button', 'trorder', ui.order === 'first' ? '↓ From the start' : '↑ Newest first', clock); od.type = 'button';
      od.title = 'Read the road from its first line down, or from today up'; od.onclick = function () { ui.order = ui.order === 'first' ? 'last' : 'first'; store.set('suite.trace.order', ui.order); play('tick'); render(); };
    }
    h('div', 'trbelieved', null, el);
    var body = h('div', 'trbody', null, el);
    if (ui.take === 'board') { h('div', 'trdetail', null, el); board(body); } else tape(body);
    h('div', 'trkeys', '← → patient · ↑ ↓ step · Enter open · [ ] clock · Esc close', el);
    paintAsOf();
    if (ui.pick && ui.take === 'board') showDetail(ui.pick);
    if (first || !el.contains(document.activeElement)) try { el.focus({ preventScroll: true }); } catch (e) { }
  }
  function step(d) {
    var rk = ranked(), at = rk.indexOf(ui.m), to = rk[at + d]; if (!to) { play('refuse'); return; }
    open(to, ui.k).then(function () { var b = ui.el && ui.el.querySelector(d < 0 ? '.trprev' : '.trnext'); if (b && !b.disabled) b.focus(); });
  }
  function keys(ev) {
    var t = ev.target, typing = t && (t.tagName === 'INPUT' && t.type !== 'range' || t.tagName === 'TEXTAREA');
    if (typing) return;
    var onRange = t && t.type === 'range';
    if ((ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') && !onRange) { ev.preventDefault(); step(ev.key === 'ArrowLeft' ? -1 : 1); return; }
    if (ev.key === '[' || ev.key === ']') {
      var r = ui.el.querySelector('.trclock input'); if (!r) return; ev.preventDefault();
      r.value = Math.max(0, Math.min(+r.max, +r.value + (ev.key === '[' ? -1 : 1))); r.oninput(); play('tick'); return;
    }
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp' || ev.key === 'j' || ev.key === 'k') {
      if (onRange) return;
      var items = [].slice.call(ui.el.querySelectorAll('.trev,.trpt')); if (!items.length) return; ev.preventDefault();
      var i = items.indexOf(document.activeElement && document.activeElement.closest ? document.activeElement.closest('.trev,.trpt') : null);
      var n = items[Math.max(0, Math.min(items.length - 1, i < 0 ? 0 : i + (ev.key === 'ArrowDown' || ev.key === 'j' ? 1 : -1)))];
      n.focus(); if (n.scrollIntoView) n.scrollIntoView({ block: 'nearest' });
    }
  }
  function srcLine(e) { return [e.feed, e.file, e.line ? 'line ' + e.line : ''].filter(Boolean).join(' · '); }

  /* take A: the road as a tape of beats, grouped by the drop each began in */
  function tape(body) {
    var list = h('ol', 'trtape', null, body), groups = {}, order = [];
    ui.beats.filter(visibleBeat).forEach(function (b) { var g = b.learned || 'across'; if (!groups[g]) { groups[g] = []; order.push(g); } groups[g].push(b); });
    var up = ui.order !== 'first';
    order.sort(function (a, b) { return a === 'across' ? (up ? 1 : -1) : b === 'across' ? (up ? -1 : 1) : (a < b) === up ? 1 : -1; });
    order.forEach(function (g) {
      var li = h('li', 'trgroup', null, list); li.dataset.m = g;
      var n = groups[g].length, wh = h('div', 'trwhen', null, li);
      h('span', null, g === 'across' ? 'Worked out across the load' : 'Drop ' + g, wh); h('small', null, n + (n > 1 ? ' beats' : ' beat'), wh);
      var ul = h('ul', null, null, li);
      groups[g].forEach(function (b) { beatItem(b, ul); });
    });
  }
  function beatItem(b, ul) {
    var e = b.steps[0], s = stageOf(b.stage), it = h('li', 'trev st-' + b.stage + (b.story ? ' story' : '') + (b.planted ? ' st-planted' : ''), null, ul);
    it.style.setProperty('--sc', s.colour); it.tabIndex = 0; it.__e = e; it.__b = b; it.setAttribute('aria-expanded', String(ui.openBeat === b.id));
    var top = h('div', 'trevtop', null, it); h('i', 'trdot', null, top);
    if (b.story) {
      h('b', null, storyTitle(b), top); var pd = storyPaid(b); if (pd) h('small', 'trpaid', pd, top);
      var strip = h('ol', 'trsteps', null, it);
      b.steps.forEach(function (x) {
        var br = beatRule(x.kind) || {}, ss = stageOf(x.stage), li = h('li', 'trstep', null, strip); li.__e = x; li.style.setProperty('--sc', ss.colour);
        h('i', null, br.glyph || '•', li); h('span', null, br.verb || x.kind, li); if (x.learned) h('small', null, x.learned, li);
        li.title = plain(x.what);
      });
    } else {
      h('b', null, b.planted ? 'planted ' + e.ref : e.kind, top);
      if (b.planted && b.steps.length > 1) h('small', null, b.steps.length + ' drops, ' + b.learned + ' to ' + b.last, top); else if (e.day) h('small', null, e.day, top);
      h('p', null, plain(e.what), it);
      var sl = srcLine(e); if (sl) { var c = h('code', 'trsrc', sl, it); c.title = 'Where it came in: the feed, the file exactly as named, and the line'; }
    }
    b.tags.forEach(function (t) { var tg = h('span', 'trtag', '◌ planted ' + t.ref, it); tg.title = t.what; });
    var tog = function () { ui.openBeat = ui.openBeat === b.id ? null : b.id; it.setAttribute('aria-expanded', String(ui.openBeat === b.id)); more(it, b); play('tap'); };
    it.onclick = function (ev) { if (ev.target.closest && ev.target.closest('.trdetail')) return; tog(); };
    it.onkeydown = function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); tog(); } };
    if (ui.openBeat === b.id) more(it, b);
  }
  /* the detail opens inside the beat, under it, so nothing covers the road */
  function more(it, b) {
    var old = it.querySelector('.trdetail'); if (old) old.remove();
    if (ui.openBeat !== b.id) return;
    var box = h('div', 'trdetail on', null, it);
    b.steps.concat(b.tags).forEach(function (e) {
      var s = stageOf(e.stage), one = h('div', 'trone', null, box); one.style.setProperty('--sc', s.colour);
      h('small', null, s.label + (e.learned ? ' · drop ' + e.learned : ''), one);
      if (b.story || b.tags.length) h('p', null, plain(e.what), one);
      var kv = [['Feed', e.feed ? e.feed + (feedLabel(e.feed) !== e.feed ? ' (' + feedLabel(e.feed) + ')' : '') : ''], ['File', e.file], ['Line', e.line], ['Day', e.day], ['Before', e.before], ['After', e.after], ['Status', e.status], ['Reference', e.ref]].filter(function (p) { return p[1] !== '' && p[1] != null; });
      var dl = h('dl', null, null, one); kv.forEach(function (p) { h('dt', null, p[0], dl); h('dd', null, String(p[1]), dl); });
    });
    h('p', 'trwhy', stageOf(b.stage).about, box);
    if (b.planted && b.steps.length > 1) h('p', 'trwhy', 'Shown once: the build planted this case in ' + b.steps.length + ' drops (' + b.steps.map(function (e) { return e.learned; }).join(', ') + ').', box);
  }

  /* take B: the evidence board, lanes by stage, time left to right, threads join a claim's versions */
  var NS = 'http://www.w3.org/2000/svg';
  function sv(tag, attrs, parent) { var n = document.createElementNS(NS, tag); Object.keys(attrs || {}).forEach(function (a) { n.setAttribute(a, attrs[a]); }); if (parent) parent.appendChild(n); return n; }
  function visible() { return ui.evs.filter(function (e) { return !ui.off[e.stage]; }); }
  function board(body) {
    var lanes = stages().filter(function (s) { return ui.evs.some(function (e) { return e.stage === s.stage; }) && !ui.off[s.stage]; });
    var W = Math.max(560, body.clientWidth || ui.el.clientWidth - 40 || 900), L = 150, T = 18, lh = 30, H = T + lanes.length * lh + 26;
    var ms = ui.months.length ? ui.months : ['now'], x0 = L + 84, x1 = W - 16;
    function X(e) { if (!e.learned) return L + 22; var i = ms.indexOf(e.learned); return x0 + (ms.length > 1 ? i * (x1 - x0) / (ms.length - 1) : 0); }
    function Y(st0) { return T + lanes.map(function (s) { return s.stage; }).indexOf(st0) * lh + lh / 2; }
    var svg = sv('svg', { width: W, height: H, viewBox: '0 0 ' + W + ' ' + H, class: 'trboard', role: 'img', 'aria-label': 'Evidence board for ' + ui.m }, body);
    lanes.forEach(function (s, i) {
      var y = T + i * lh; sv('rect', { x: 0, y: y, width: W, height: lh, class: 'trlane' + (i % 2 ? ' odd' : '') }, svg);
      var t = sv('text', { x: 8, y: y + lh / 2 + 4, class: 'trlanel' }, svg); t.textContent = s.label;
      sv('circle', { cx: L - 8, cy: y + lh / 2, r: 4, fill: s.colour }, svg);
    });
    var at = sv('text', { x: L + 22, y: H - 6, class: 'trtick', 'text-anchor': 'middle' }, svg); at.textContent = 'all load';
    var lastx = -1e9; ms.forEach(function (mm, i) { if (mm.slice(5) !== '01' && i !== 0) return; var tx = x0 + (ms.length > 1 ? i * (x1 - x0) / (ms.length - 1) : 0); if (tx - lastx < 56) return; lastx = tx; var t = sv('text', { x: tx, y: H - 6, class: 'trtick', 'text-anchor': 'middle' }, svg); t.textContent = mm; });
    sv('line', { x1: 0, x2: 0, y1: T - 6, y2: H - 18, class: 'trcursor' }, svg);
    var thr = {}; visible().forEach(function (e) { var br = beatRule(e.kind); if (br && br.joins === 'story' && storyKey(e)) (thr[storyKey(e)] = thr[storyKey(e)] || []).push(e); });
    Object.keys(thr).forEach(function (r) {
      var es = thr[r].slice().sort(function (a, b) { return X(a) - X(b); }); if (es.length < 2) return;
      var d = 'M' + es.map(function (e) { return X(e).toFixed(1) + ' ' + Y(e.stage).toFixed(1); }).join(' L');
      var p = sv('path', { d: d, class: 'trthread' }, svg); p.__ref = r;
    });
    var jit = {};
    visible().forEach(function (e) {
      var s = stageOf(e.stage), key = e.stage + '|' + e.learned, j = (jit[key] = (jit[key] || 0) + 1), off = ((j % 5) - 2) * 3;
      var c = sv('circle', { cx: X(e), cy: Y(e.stage) + off, r: e.stage === 'reality' ? 7 : 5, fill: s.colour, class: 'trpt st-' + e.stage, tabindex: 0 }, svg);
      c.__e = e; var tl = sv('title', {}, c); tl.textContent = (e.learned || 'whole load') + ' · ' + e.kind + ': ' + plain(e.what);
      var lit = function () { var key2 = storyKey(e); [].slice.call(svg.querySelectorAll('.trthread')).forEach(function (p) { p.classList.toggle('lit', !!key2 && p.__ref === key2); }); };
      c.addEventListener('click', function () { lit(); showDetail(e); });
      c.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); lit(); showDetail(e); } });
      c.addEventListener('mouseenter', lit); c.addEventListener('focus', lit);
    });
    ui.X = X; ui.svgH = H;
  }
  function paintAsOf() {
    var el = ui.el; if (!el) return; var a = ui.asOf;
    [].slice.call(el.querySelectorAll('.trev,.trpt,.trstep')).forEach(function (n) { var b = n.__b, e = n.__e, l = b ? b.learned : e && e.learned; n.classList.toggle('future', !!(l && l > a)); });
    [].slice.call(el.querySelectorAll('.trgroup')).forEach(function (g) { g.classList.toggle('future', g.dataset.m !== 'across' && g.dataset.m > a); g.classList.toggle('now', g.dataset.m === a); });
    var cur = el.querySelector('.trcursor'); if (cur && ui.X) { var x = ui.X({ learned: a }); cur.setAttribute('x1', x); cur.setAttribute('x2', x); }
    var b = believed(ui.evs, a), t = believed(ui.evs, '9999'), box = el.querySelector('.trbelieved'); if (!box) return; box.innerHTML = '';
    var today = a === ui.months[ui.months.length - 1];
    var same = 0; b.refs.forEach(function (r) { var e = t.by[r]; if (e && e.kind !== 'claim cancelled') same += Number(e.after) || 0; });   /* the same claims, as they stand today */
    var d = same - b.paid;
    box.classList.toggle('past', !today);
    h('b', null, today ? 'Today' : 'As of ' + a, box);
    var row = h('div', 'trnums', null, box);
    [[b.known, 'known'], [b.holds, 'held or noted'], [b.changes, 'changed later'], [b.flags, 'reality flags']].forEach(function (p) { var s = h('span', null, null, row); h('b', null, String(p[0]), s); h('small', null, p[1], s); });
    var say = t.claims ? 'Of the ' + t.claims + ' claims of this patient that were later corrected, ' + b.claims + ' were in hand, believed paid ' + money(b.paid) + (!today && b.claims ? '. Those same claims stand at ' + money(same) + ' today (' + (d >= 0 ? '+' : '−') + money(Math.abs(d)) + ')' : '') + '. The store archives each old value, so any earlier day still reads as it was.' : '';
    box.title = say;
    if (say && !today) h('p', null, say, box);
  }
  function stopRewind() { if (ui.timer) { clearInterval(ui.timer); ui.timer = null; } var b = ui.el && ui.el.querySelector('.trrewind'); if (b) b.textContent = '⏪ Rewind'; }
  function rewind() {
    var rng = ui.el.querySelector('.trclock input'); if (!rng) return;
    if (+rng.value <= 0) rng.value = rng.max;
    if (reduce()) { rng.value = 0; rng.oninput(); play('done'); return; }
    play('wave'); ui.el.querySelector('.trrewind').textContent = '■ Stop';
    ui.timer = setInterval(function () {
      if (+rng.value <= 0) { stopRewind(); play('done'); return; }
      rng.value = +rng.value - 1; rng.oninput();
      var g = ui.el.querySelector('.trgroup.now'); if (g && g.scrollIntoView) g.scrollIntoView({ block: 'nearest' });
    }, 110);
  }
  /* the board's detail docks in its left column, beside the board, never over it */
  function showDetail(e) {
    ui.pick = e; var box = ui.el && ui.el.querySelector('.trdetail'); if (!box) return; box.innerHTML = ''; box.classList.add('on');
    var s = stageOf(e.stage); box.style.setProperty('--sc', s.colour);
    var x = h('button', 'trdx', '×', box); x.type = 'button'; x.setAttribute('aria-label', 'Close the detail'); x.onclick = function () { box.classList.remove('on'); ui.pick = null; };
    h('small', null, s.label + (e.learned ? ' · drop ' + e.learned : ''), box); h('b', null, e.kind, box); h('p', null, plain(e.what), box);
    var kv = [['Feed', e.feed], ['File', e.file], ['Line', e.line], ['Day', e.day], ['Before', e.before], ['After', e.after], ['Status', e.status], ['Reference', e.ref]].filter(function (p) { return p[1] !== '' && p[1] != null; });
    var dl = h('dl', null, null, box); kv.forEach(function (p) { h('dt', null, p[0], dl); h('dd', null, String(p[1]), dl); });
    h('p', 'trwhy', s.about, box);
    var same = storyKey(e) ? ui.evs.filter(function (o) { return o !== e && storyKey(o) === storyKey(e) && (beatRule(o.kind) || {}).joins === 'story'; }) : [];
    if (same.length) { var b2 = h('button', 'dchip', 'Light the ' + same.length + ' other step' + (same.length > 1 ? 's' : '') + ' of this claim', box); b2.type = 'button'; b2.onclick = function () { ui.el.querySelectorAll('.trpt').forEach(function (n) { n.classList.toggle('sib', !!n.__e && storyKey(n.__e) === storyKey(e)); }); }; }
    play('tap');
  }
  function copyQuestion(m, sus) {
    var lines = ui.evs.filter(function (e) { return e.stage !== 'planted'; }).slice(0, 60).map(function (e) { return '- ' + (e.learned || 'whole load') + ' [' + e.stage + '] ' + plain(e.what) + (e.file ? ' (' + srcLine(e) + ')' : ''); });
    var q = 'In DERPYBase Studio I am looking at the synthetic Gearwell health plan (invented data, invented patients). This is the recorded road of one patient, ' + m + ', from the monthly files to the member row' + (sus.why ? ' (flagged to look closer: ' + sus.why + ')' : '') + ':\n' + lines.join('\n') + '\nWhat stands out, what would you check next, and which of these could change a dashboard number?';
    if (navigator.clipboard) navigator.clipboard.writeText(q).then(function () { A.toast('A question about ' + m + '’s road is on your clipboard'); }, function () { A.toast('Copy refused by the browser'); });
  }

  /* ---- spin out a layer ---- */
  function keysFor(k, m, scope) {
    var out = [m], add = function (v) { if (v && out.indexOf(v) < 0) out.push(v); };
    if (scope.via === 'family') (S.D[k.family] || []).forEach(function (r) { if (r[k.key] === m) add(r.relative); if (r.relative === m) add(r[k.key]); });
    if (scope.via === 'care') {
      var mine = (S.D[k.care] || []).filter(function (r) { return r[k.key] === m && /primary care/i.test(r.role); }).map(function (r) { return r.care_team; });
      (S.D[k.care] || []).forEach(function (r) { if (mine.indexOf(r.care_team) >= 0 && /primary care/i.test(r.role)) add(r[k.key]); });
    }
    if (scope.via === 'suspects') {
      var me = suspectOf(k, m), why = me && me.why ? String(me.why).split(', ') : [];
      (S.D[k.suspects] || []).forEach(function (r) { var w = String(r.why || '').split(', '); if (why.some(function (x) { return x && w.indexOf(x) >= 0; })) add(r[k.key]); });
    }
    return out;
  }
  function spinCard(m, k, inside) {
    return loadTrail(k).then(function () {
      var host = inside && inside.querySelector('.trdetail');
      var cc = host || AC.card('Spin out a layer around ' + m, 'A key flag (proposed, kept in this browser) and a dashboard of every table and its road on just those patients');
      if (host) { host.innerHTML = ''; host.classList.add('on', 'spin'); h('small', null, 'Spin out a layer', cc); h('b', null, 'Around ' + m, cc); h('p', null, 'A key flag (proposed, kept in this browser) and a dashboard of every table and its road on just those patients.', cc); }
      var list = h('div', 'trscopes', null, cc), pick = scopes()[0];
      scopes().forEach(function (s, i) {
        var keys = keysFor(k, m, s), l = h('label', 'trscope', null, list), r = document.createElement('input'); r.type = 'radio'; r.name = 'trscope'; r.checked = i === 0; l.appendChild(r);
        var t = h('span', null, null, l); h('b', null, s.label, t); h('small', null, keys.length + ' patient' + (keys.length > 1 ? 's' : '') + ' · ' + s.about, t);
        r.onchange = function () { pick = s; play('tick'); };
        if (keys.length < 2 && s.via) { l.classList.add('thin'); }
      });
      var sh = h('ol', 'trsheets', null, cc); (R.spinsheets || []).forEach(function (s) { h('li', null, s.title + ' — ' + s.why, sh); });
      var go = h('button', 'trgo', '✦ Spin it out', cc); go.type = 'button'; go.onclick = function () { spin(m, k, pick); };
    });
  }
  function encOf(s) { var e = {}; String(s || '').split(';').forEach(function (kv) { var p = kv.split('='); if (p.length === 2) e[p[0].trim()] = p[1].trim(); }); return e; }
  function spin(m, k, scope, keep) {   /* keep: the tape stays open (the summary opening) */
    var keys = keysFor(k, m, scope), label = 'Around ' + m + (scope.via ? ' (' + scope.label.toLowerCase() + ')' : '');
    var flag = { id: 'spin-' + Date.now().toString(36), source: k.source, label: label, from: k.member_table, key: k.key, where: '', about: 'Spun out from the trace of ' + m + ': ' + scope.about + '. Kept in this browser as a proposed flag', origin: 'proposed', keys: keys };
    var mine = store.get('suite.keysets.mine') || []; mine.push(flag); store.set('suite.keysets.mine', mine.slice(-40));
    var fl = ['key', k.key, flag.id, keys, label];
    var sheets = (R.spinsheets || []).slice().sort(function (a, b) { return a.order - b.order; }).filter(function (s) { return S.byId('datasets', s.ds) && S.byId('viz', s.viz); }).map(function (s) { return { ds: s.ds, viz: s.viz, enc: encOf(s.enc), agg: {}, name: s.title }; });
    if (!sheets.length) return A.toast('No sheets to spin out');
    if (!keep) close();
    var need = sheets.map(function (s) { return s.ds; });
    return S.load(need, { only: true }).then(function () {
      A.push();
      st.ds = sheets[0].ds; st.viz = sheets[0].viz; st.enc = sheets[0].enc; st.filters = [fl]; st.year = null;
      st.ext = st.ext || {}; delete st.ext.agg; delete st.ext.drill;
      var fil = {}; sheets.forEach(function (s) { fil[s.ds] = [fl]; });
      st.ext.dash = { on: 1, sheets: sheets, active: 0, act: 'filter', sel: null, fil: fil };
      st.ext.spun = { label: label, n: keys.length, m: m, flag: flag.id, scope: scope.id };
      play('done'); focus = null;
      return A.paint((keep ? 'A summary of ' + m + ': ' : 'Spun out: ') + label + ' · ' + keys.length + ' patient' + (keys.length > 1 ? 's' : '') + ' across ' + sheets.length + ' tables, the trail included');
    });
  }

  DO.rewind = function (c) {
    var ms = membersOf(c), k = cfg(); if (!ms.length) return A.toast('No people behind this mark');
    if (ms.length === 1) return open(ms[0], k);
    return loadTrail(k).then(function () {
      var ranked = ms.map(function (m) { return [m, suspectOf(k, m) || {}]; }).sort(function (a, b) { return (b[1].look_closer || 0) - (a[1].look_closer || 0); });
      var cc = AC.card(ms.length + ' patients behind this mark', 'Pick one to rewind. They are ranked by how much happened on their road (the look-closer score).');
      var ol = h('ol', 'trpicklist', null, cc);
      ranked.slice(0, 25).forEach(function (p) { var li = h('li', null, null, ol), b = h('button', null, null, li); b.type = 'button'; h('b', null, p[0], b); h('small', null, (p[1].look_closer || 0) + ' · ' + (p[1].why || 'nothing unusual'), b); b.onclick = function () { open(p[0], k); }; });
      if (ranked.length > 25) h('p', 'dsub', 'The 25 with the most on their road. Narrow the view to see the rest.', cc);
    });
  };
  DO.spinout = function (c) { var ms = membersOf(c), k = cfg(); if (!ms.length) return A.toast('No people behind this mark'); return spinCard(ms[0], k); };

  /* ---- "Look closer" in the Fields pane: who deserves a rewind, from the trail's own summary ---- */
  function lookCloser() {
    var fl = document.querySelector('#pane-fields'), k = cfg(); if (!fl) return;
    var old = fl.querySelector('.lookcloser'); if (old) old.remove(); if (!k) return;
    var box = h('section', 'lookcloser', null, null), ks = fl.querySelector('.keysets'); fl.insertBefore(box, ks ? ks.nextSibling : (fl.children[2] || null));
    var head = h('div', 'lchead', null, box); h('span', 'lct', 'Look closer', head); h('small', null, 'pick a patient and rewind their road', head);
    var list = h('div', 'lclist', null, box);
    var fill = function () {
      var rows = (S.D[k.suspects] || []).slice().sort(function (a, b) { return b.look_closer - a.look_closer; });
      var top = rows.filter(function (r) { return r.reality_flags > 0 || r.merged_ids > 0; }).concat(rows).filter(function (r, i, a) { return a.indexOf(r) === i; }).slice(0, 6);
      var mx = Math.max.apply(null, rows.map(function (r) { return r.look_closer; })) || 1;
      list.innerHTML = '';
      top.forEach(function (r) {
        var b = h('button', 'lcitem' + (r.reality_flags > 0 ? ' hot' : ''), null, list); b.type = 'button';
        h('b', null, r[k.key], b); h('small', null, r.why || 'a busy road', b);
        var bar = h('span', 'lcbar', null, b), i = h('i', null, null, bar); i.style.width = Math.max(4, Math.round(100 * r.look_closer / mx)) + '%';
        b.title = r.events + ' events: ' + r.reality_flags + ' reality flags, ' + r.gate_holds + ' held or noted, ' + r.changed_after_the_fact + ' changed after the fact, ' + r.cancels_and_replacements + ' cancels and replacements';
        b.onclick = function () { open(r[k.key], k); };
      });
      var f = h('form', 'lcfind', null, list), inp = document.createElement('input'); inp.placeholder = 'Rewind any patient by name or id'; inp.setAttribute('aria-label', 'Rewind any patient by name or id'); f.appendChild(inp);
      f.onsubmit = function (ev) { ev.preventDefault(); if (inp.value.trim()) open(inp.value.trim(), k); };
    };
    if (S.isLoaded(k.suspects)) fill(); else { h('small', 'lcload', 'Loading the road summary…', list); S.load(k.suspects, { only: true }).then(fill); }
  }
  function banner() {
    var sp = st.ext && st.ext.spun, old = document.querySelector('.spunbar'); if (old) old.remove();
    if (!sp || !(st.ext.dash && st.ext.dash.on)) return;
    var vh = document.getElementById('vhead'); if (!vh) return;
    var b = h('div', 'spunbar', null, vh);
    h('span', 'spglyph', '✦', b); h('b', null, 'Spun-out layer', b); h('span', null, sp.label + ' · ' + sp.n + ' patient' + (sp.n > 1 ? 's' : '') + ' · key flag (proposed, yours) on every table, the road included', b);
    var t = h('button', 'dchip', 'Rewind ' + sp.m, b); t.type = 'button'; t.onclick = function () { open(sp.m, cfgFor('gw-member')); };
    var u = h('button', 'dchip', 'Back', b); u.type = 'button'; u.title = 'Undo the spin-out'; u.onclick = function () { A.undo(); };
  }
  var qs = (function () { try { return new URLSearchParams(A.search0 || location.search); } catch (e) { return null; } })();
  var fromLink = qs && (qs.get('trace') ? { t: 'trace', m: qs.get('trace'), take: qs.get('take'), lead: qs.get('open') } : qs.get('spinout') ? { t: 'spin', m: qs.get('spinout'), scope: qs.get('scope') } : null);
  function afterPaint() {
    lookCloser(); banner(); camera();
    if (fromLink) {
      var l = fromLink; fromLink = null; var k = cfg() || (R.tracesrc || [])[0];
      if (!k) return;
      if (l.t === 'trace') open(l.m, k, l.take === 'board' || l.take === 'tape' ? l.take : null, l.lead === 'none' ? null : (openingOf(l.lead) || {}).id || ui.opening);   /* &open=pullback|summary|none */
      else loadTrail(k).then(function () { var m = resolve(k, l.m); if (m) spin(m, k, scopes().filter(function (s) { return s.id === l.scope; })[0] || scopes()[0]); });
    }
    if (ui.el && ui.k && cfg() !== ui.k && !(st.ext && st.ext.spun)) { /* a dataset of another source: the tape stays open until closed */ }
  }
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && ui.el) { close(); e.stopPropagation(); } }, true);
  window.SUITE_TRACE = { afterPaint: afterPaint, open: open, close: close, spin: function (m, scope) { var k = cfg() || (R.tracesrc || [])[0]; return loadTrail(k).then(function () { var mm = resolve(k, m); return mm && spin(mm, k, scopes().filter(function (s) { return s.id === scope; })[0] || scopes()[0]); }); }, believed: believed, keysFor: keysFor, membersOf: membersOf, state: function () { return ui; }, cfgFor: cfgFor, beats: beats, plain: plain };
})();
