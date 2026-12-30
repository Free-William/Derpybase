/* Right-click (or press) menus built from rows/actions.csv: which actions show is decided by each row's `when`
   (named tests below), their order and grouping by the rows. Answers open in the Detail tab of the right panel, and
   each answer offers the next step, so one question chains into the next. Desk shows a grouped list; Arcade a ring of
   groups that opens into a ring of actions. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, R = S.R, st = A.st, h = A.h;
  var store = { get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  var hlRows = null;
  /* JD-VW10: the drill trail lives in st.ext.drill (undo, the address and saved views carry it); each step keeps the view it left */
  function trail() { st.ext = st.ext || {}; return (st.ext.drill = st.ext.drill || []); }
  function hasFilt(f) { return st.filters.some(function (x) { return JSON.stringify(x) === JSON.stringify(f); }); }
  function sortedMedian(a) {
    var i = Math.floor(a.length / 2);
    return a.length % 2 ? a[i] : (a[i - 1] + a[i]) / 2;
  }
  var fmt = S.fmt, field = function (f) { return S.fieldOf(st.ds, f) || { label: f, kind: '' }; };
  var ds = function () { return S.byId('datasets', st.ds); };
  var viz = function () { return S.byId('viz', st.viz); };
  var enc = function () { return A.last().enc; };
  var used = function () { var o = {}; Object.keys(enc()).forEach(function (k) { String(enc()[k]).split(',').forEach(function (f) { o[f] = k; }); }); return o; };
  function marks(svg) { return [].slice.call((svg || document.getElementById('view')).querySelectorAll('.mk')).filter(function (n) { return n.__info && typeof n.__info.v === 'number'; }); }
  function timeField() { return S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'time'; })[0]; }
  function nextDim(c) {   /* the query's scope of analysis first, then the dataset's own drill path (its hierarchies), then any dimension not yet on the view */
    var u = used(), sc = window.SUITE_VIEWS && SUITE_VIEWS.scopeNext(u, c.info && c.info.filt && c.info.filt[0]); if (sc) return sc;
    var nx = c.info.filt && window.SUITE_SEM && SUITE_SEM.nextLevel(c.info.filt[0]); if (nx) return S.fieldOf(st.ds, nx);   /* a drill path is a hierarchy object */
    return S.fieldsOf(st.ds).filter(function (f) { return (f.kind === 'dim' || f.kind === 'level') && !u[f.field] && (!c.info.filt || f.field !== c.info.filt[0]); })[0];
  }
  var F = window.SUITE_FIELDS, fieldLabel = function (f) { return F.label(field(f)); };
  /* r6: added lines, labels, bands, trend, smooth and clusters are part of the sheet's state: st.ext.ov = { viz, list:[{t,k?}] }, so undo, saved views, the address and
     each dashboard sheet ({ds,viz,enc,agg,ov}) carry them. They hold no pixels: paintOv(svg, list) works them out from the marks of whatever svg it is given
     (the main view, a tile, a slide), which is the one place every picture of a sheet gets them. */
  function ovGet() { var o = st.ext && st.ext.ov; return o && o.viz === st.viz ? o.list : []; }
  function ovSet(list) { st.ext = st.ext || {}; if (list.length) st.ext.ov = { viz: st.viz, list: list }; else delete st.ext.ov; drawOv(); }
  function ovOn(t) { return ovGet().some(function (o) { return o.t === t; }); }
  function cust() { return F.custom(); }
  function menuCustom() { return store.get('suite.menucustom') || { hidden: [], order: [] }; }
  function axis(svg) {   /* value -> pixel on the view's value axis, fitted from the marks themselves (bars and dots) */
    var pts = marks(svg).map(function (n) { var t = n.tagName.toLowerCase(); if (t === 'rect') return [n.__info.v, n.__info.v >= 0 ? +n.getAttribute('y') : +n.getAttribute('y') + +n.getAttribute('height')]; if (t === 'circle') return [n.__info.v, +n.getAttribute('cy')]; return null; }).filter(Boolean);
    if (pts.length < 2) return null; var n = pts.length, mx = 0, my = 0; pts.forEach(function (p) { mx += p[0] / n; my += p[1] / n; });
    var sxx = 0, sxy = 0, syy = 0; pts.forEach(function (p) { sxx += (p[0] - mx) * (p[0] - mx); sxy += (p[0] - mx) * (p[1] - my); syy += (p[1] - my) * (p[1] - my); });
    if (!sxx || !syy) return null; var b = sxy / sxx, r2 = sxy * sxy / (sxx * syy); if (r2 < .98) return null;
    return function (v) { return my + b * (v - mx); };
  }
  function nameOf(n) { return String(n.__info.say).split(':')[0]; }
  function inOrder(svg) { return marks(svg).sort(function (a, b) { return a.getBBox().x - b.getBBox().x; }); }
  function sortable() { var e = enc(); return st.viz === 'bar' && e.x && field(e.x).kind !== 'time'; }
  function notesKey() { return 'suite.notes.' + st.ds + '.' + st.viz; }

  /* the named tests a row's `when` can use (joined with &) */
  var WHEN = {
    always: function () { return true; },
    filt: function (c) { return !!(c.info && c.info.filt && String(c.info.filt[1]).trim() !== ''); },   /* B3: a blank value has nothing to keep or break down */
    valued: function (c) { return !!(c.info && typeof c.info.v === 'number'); },
    lit: function () { return !!(st.hl || hlRows); },
    hier: function (c) { return !!(c.info && c.info.hier && !(c.info.filt && hasFilt(c.info.filt))); },   /* JD-VW10: never offered for the branch you are already inside */
    nextdim: function (c) { return !!(WHEN.filt(c) && !c.info.hier && nextDim(c)); },
    derived: function (c) { return !!(c.link && !c.link.manual); },   /* a connection found in the rows, not one drawn on the board */
    drilled: function () { return trail().length > 0; },
    drilled2: function () { return trail().length > 1; },
    numtime: function () { return A.last().year != null; },
    dots: function () { return ['scatter', 'bubble', 'strip', 'dotmap'].indexOf(st.viz) >= 0; },
    holds: function () { return +ds().holds > 0; },
    slotfits: function (c) { return slotsFor(c.field).length > 0; },
    dimfield: function (c) { var k = field(c.field).kind; return k === 'dim' || k === 'label' || k === 'level' || k === 'from' || k === 'to'; },
    measurefield: function (c) { return field(c.field).kind === 'measure'; },
    hascolour: function () { return S.slotsOf(viz()).some(function (s) { return s.slot === 'color'; }); },
    swappable: function () { var e = enc(); return st.viz !== 'dotmap' && e.x && e.y && field(e.x).kind === field(e.y).kind; },
    filters: function () { return st.filters.length > 0; },
    notes: function () { return (store.get(notesKey()) || []).length > 0; },
    ordered: function () { return st.viz === 'bar' &&   /* line and area draw one path per series, not one mark per step */  marks().length > 2; },
    axis: function () { return !!axis(); },
    overlays: function () { return ovGet().length > 0; },
    sortable: sortable,
    notbig: function () { return (st.sort || 'big') !== 'big'; }, notsmall: function () { return st.sort !== 'small'; }, notname: function () { return st.sort !== 'name'; }, notnamedesc: function () { return st.sort !== 'namedesc'; }, notbarx: function (c) { return !!c.field && enc().x !== c.field; },
    hasmeasure: function () { return S.fieldsOf(st.ds).some(function (f) { return f.kind === 'measure'; }); },
    shelffull: function (c) { if (c.slot === 'pages') return !!A.pageOf(); var v = enc()[c.slot]; return !!v && v !== '-'; },
    pageable: function (c) { var k = field(c.field).kind; return !!c.field && k !== 'measure' && k !== '' && !(A.pageOf() && A.pageOf().f === c.field); },
    paging: function () { return !!A.pageOf(); },
    synthetic: function (c) { if (ds().kind === 'synthetic') return true; if (c.field) return field(c.field).synthetic === '1'; var e = enc(); return Object.keys(e).some(function (k) { return String(e[k]).split(',').some(function (f) { return field(f).synthetic === '1'; }); }); },
    pinned: function (c) { return cust().top.indexOf(c.field) >= 0; }, notpinned: function (c) { return cust().top.indexOf(c.field) < 0; },
    hidden: function (c) { return cust().hidden.indexOf(c.field) >= 0; }, nothidden: function (c) { return cust().hidden.indexOf(c.field) < 0; },
    haskey: function (c) { var k = cust().keys; return Object.keys(k).some(function (x) { return k[x] === c.field; }); },
    edited: function (c) { var C = cust(); return !!(C.names[c.field] || C.folders[c.field] || C.top.indexOf(c.field) >= 0 || C.hidden.indexOf(c.field) >= 0 || WHEN.haskey(c)); },
    anykey: function () { return Object.keys(cust().keys).length > 0; }, anyhidden: function () { return cust().hidden.length > 0; },
    anyedit: function () { var C = cust(); return Object.keys(C.names).length + Object.keys(C.folders).length + C.hidden.length + C.top.length + Object.keys(C.keys).length + Object.keys(C.titles || {}).length > 0; },
    kbig: function (c) { return !!(c.fn && c.fn.k > (c.fn.t === 'cluster' ? 2 : 3)); },
    menuhidden: function () { return menuCustom().hidden.length > 0; },
    /* B3 (Antigravity on DERPY): guards that keep dead or redundant options out of the big slots */
    nottable: function () { return st.viz !== 'table'; },
    hasmarks: function () { return ['line', 'area', 'small'].indexOf(st.viz) < 0 && marks().length > 2; },
    hastime: function (c) { var tf = timeField(); return !!(tf && c.info && c.info.filt && c.info.filt[0] !== tf.field && typeof c.info.v === 'number'); },
    notonslot: function (c) { return slotsFor(c.field).some(function (s) { return !onSlot(s.slot, c.field); }); },
    notoncolour: function (c) { return !onSlot('color', c.field); }
  };
  function onSlot(slot, f) { return String(enc()[slot] || '').split(',').indexOf(f) >= 0; }
  function slotsFor(fname) { var k = field(fname).kind; return S.slotsOf(viz()).filter(function (s) { return s.kinds.indexOf(k) >= 0 && !s.many; }); }
  var fills = [];
  function plural(w) { return /s$/.test(w) ? w : /[^aeiou]y$/.test(w) ? w.slice(0, -1) + 'ies' : w + 's'; }   /* 'six weeks' stays, 'year' becomes 'years' */
  function fill(t, c) {
    var nd = c.info ? nextDim(c) : null, tf = timeField();
    fills.forEach(function (f) { t = f(t, c); });   /* diagram.js: {grid} {pitch} {snapgrid} {snapobj} */
    if (window.SUITE_SEM) t = SUITE_SEM.fill(t, c);   /* {next} {up} {h} {set} {p} {mf} {role} {r} (semantic.js) */
    return t.replace('{v}', c.info && c.info.filt ? String(c.info.filt[1]) : '').replace('{n}', nd ? nd.label.toLowerCase() : '')
      .replace(/\{k([+-]\d)\}/, function (m, d) { return c.fn ? String(c.fn.k + +d) : ''; }).replace('{fn}', c.fn ? FNAME[c.fn.t] || c.fn.t : '').replace('{g}', c.group || '').replace('{n}', c.group ? Math.min(9, groupFields(c.group).length) : '')
      .replace('{sn}', c.n || '').replace('{f}', c.field ? fieldLabel(c.field) : '').replace('{ts}', tf ? plural(tf.label.toLowerCase()) : 'periods').replace('{t}', tf ? tf.label.toLowerCase() : 'period').replace('{m}', c.menu || '').replace('{slot}', c.slot || '{slot}');
  }

  /* ---- the menu: every option that applies, scored, so the likely ones get the room (Will, 2026-12-16) ----
     score = the row's weight + every likely.csv signal that holds here + what you have reached for before (this browser).
     Ranked: the top menu_big as big buttons with their meaning, the rest grouped, the unlikely ones folded under More.
     Everything: every option at once, in row order, the way everyone else's menus look. */
  var rule = function (k, d) { return +S.rule(k, d); };
  function test(w, c) {
    var m = /^viz=(.+)$/.exec(w); if (m) return m[1].split('|').indexOf(st.viz) >= 0;
    var fm = /^fn:(.+)$/.exec(w); if (fm) return !!(c.fn && c.fn.t === fm[1]);
    var zm = /^zone=(.+)$/.exec(w); if (zm) return !!c._zone && zm[1].split('|').indexOf(c._zone) >= 0;   /* screen zones: a signal scoped to where the object sits (rows zone:*) */
    var hm = /^holder=(.+)$/.exec(w); if (hm) return hm[1].split('|').indexOf(c._on) >= 0;   /* B3: a signal scoped to what was clicked: field, mark, shelf, link, canvas */
    return !!(WHEN[w] && WHEN[w](c));
  }
  function habits() { return store.get('suite.used') || {}; }
  function score(a, c) {
    var why = [['weight in actions.csv', +a.weight || 0]];
    likelyOf(a).forEach(function (l) { if (l.signal.split('&').every(function (w) { return test(w, c); })) why.push([l.why + ' (likely.csv: ' + l.signal + ')', +l.boost]); });
    var z = ZBY[c._zone]; if (z && z.leads.indexOf(a.listed_under) >= 0) why.push([a.listed_under + ' leads in the ' + z.label + ' zone (zone:' + z.id + ')', rule('zone_lead', 25)]);
    var u = habits()[a.id] || 0; if (u) why.push(['you picked it ' + u + ' time' + (u > 1 ? 's' : '') + ' before', Math.min(rule('menu_learn_cap', 30), u * rule('menu_learn', 6))]);
    return { total: why.reduce(function (s, x) { return s + x[1]; }, 0), why: why };
  }
  /* One universal list (Will, 2026-12-16), read from the objects (level two): a click lands on objects (the surface
     clicked, the data elements in it, the functions drawn on it, the folders and sets they sit in); each object has
     the behaviours of its kind and of every kind above it (isa). No holder table: the kind is the holder. Right-click,
     click, hover and the / palette are all views of that same list. */
  var O = window.SUITE_OBJ, BEH = O.of('behavior').map(function (b) { return O.rec(b); });
  /* ---- screen zones (Will, 2026-12-28): the same object offers a different default list by where it sits. Each zone is
     rows (rows/objects.csv zone:*): the page parts it covers (selector, nearest wins), the headings that lead there, the
     ones that fold under More (never removed), and the Edit headings it brings into Using as a one-step edit. ---- */
  var ZONES = O.of('zone').map(function (e) { var r = O.rec(e); ['leads', 'folds', 'brings'].forEach(function (k) { r[k] = r[k] ? String(r[k]).split('|') : []; }); return r; }), ZBY = {};
  ZONES.forEach(function (z) { ZBY[z.id] = z; });
  var lastEl = null, lastAt = 0, overEl = null, litEl = null;
  ['contextmenu', 'pointerdown', 'keydown', 'focusin'].forEach(function (ev) { document.addEventListener(ev, function (e) { if (e.target && e.target.closest && e.target.closest('.ctx, .palette')) return; lastEl = e.target; lastAt = Date.now(); }, true); });
  ['pointerdown', 'keydown'].forEach(function (ev) { document.addEventListener(ev, function (e) { if (!(e.target && e.target.closest && e.target.closest('.ctx, .palette, #pane-detail'))) ret = null; }, true); });   /* a fresh press elsewhere: an old return target is stale */
  document.addEventListener('pointerover', function (e) { overEl = e.target; }, true);
  function zoneAt(n) {   /* [zone, the element that makes it]: the nearest page part any zone's selector names */
    for (; n && n.nodeType === 1; n = n.parentElement) for (var i = 0; i < ZONES.length; i++) if (ZONES[i].selector && n.matches(ZONES[i].selector)) return [ZONES[i], n];
    return null;
  }
  function zoneFor(c, x, y) {
    var el = c._el || (c.node && c.node.nodeType === 1 ? c.node : null) || (c.shelf && c.shelf.nodeType === 1 ? c.shelf : null) || (lastEl && Date.now() - lastAt < 1500 ? lastEl : null);
    var z = el && zoneAt(el); if (z) return z;
    if (x != null && document.elementFromPoint) { var p = document.elementFromPoint(x, y); z = p && zoneAt(p); }
    return z || null;
  }
  function zBrings(z, a) { return !!(z && a.mode === 'edit' && z.brings.indexOf(a.listed_under) >= 0); }
  var CUES = O.of('zonecue').map(function (e) { var r = O.rec(e); return [r.id, r.label, r.about]; });   /* rows: zonecue:* */
  var ZQ = new URLSearchParams(location.search).get('zonecue');   /* read once: the page rewrites its address to hold the state */
  function zcue() { return ZQ || store.get('suite.zonecue') || 'band'; }
  function unlight() { if (litEl) { litEl.classList.remove('zone-lit'); litEl.style.removeProperty('--zc'); litEl = null; } }
  function darkLook() {   /* the look's own background decides which cue colour a zone wears (rows: cue, cue_dark) */
    var m = /#([0-9a-f]{6})/i.exec(getComputedStyle(document.documentElement).getPropertyValue('--bg') || ''); if (!m) return false;
    var n = parseInt(m[1], 16), ch = [n >> 16, (n >> 8) & 255, n & 255].map(function (v) { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); });
    return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2] < .2;
  }
  function zc(z) { return darkLook() && z.cue_dark ? z.cue_dark : z.cue; }
  function zoneDress(on, c) {   /* the menu says which zone it was opened in (band) or lets you look from another (lens) */
    var home = ZBY[c._home], z = ZBY[c._zone], cue = zcue(); if (!menu || !z) return;
    var peek = !!(home && z !== home), lead = z.leads.slice(0, 3).join(', ').toLowerCase(), radial = menu.classList.contains('radial');
    menu.style.setProperty('--zc', zc(z)); menu.classList.add('zoned'); menu.dataset.zone = z.id;
    menu.setAttribute('aria-label', (menu.getAttribute('aria-label') || '') + (peek ? ', seen from the ' + z.label + ' zone; it sits in the ' + home.label + ' zone' : ', in the ' + z.label + ' zone'));
    if (cue === 'off') return;
    if (home && c._homeEl && c._homeEl.isConnected && !peek) { litEl = c._homeEl; litEl.style.setProperty('--zc', zc(home)); litEl.classList.add('zone-lit'); }
    var ref = menu.querySelector('.ctitle');
    if (radial && ref) {   /* a ring names its zone inside its hub, always visible (reviewers 12-28: no hover-only cue) */
      var hb = h('small', 'czone hub' + (peek ? ' peeking' : ''), null, ref); h('span', 'zg', z.glyph + ' ', hb); hb.appendChild(document.createTextNode(peek ? 'Peek: ' + z.short + ' · sits in ' + home.short : z.label));
      ref.title = (peek ? 'Peeking from the ' + z.label + ' zone; it sits in ' + home.label : z.label + ' zone') + ' · ' + ref.title;
    }
    if (radial && cue === 'band') return;
    if (cue === 'band') {
      var b = h('div', 'czone band', null, null); h('span', 'zg', z.glyph, b); h('b', null, z.label, b); h('small', null, (lead ? 'Leads here: ' + lead : '') + (z.brings.length && st.mode !== 'edit' ? ' · its edits open while Using' : ''), b);
      b.title = z.about; b.setAttribute('role', 'note'); menu.insertBefore(b, menu.firstChild); return;
    }
    var tl = h('div', 'czone lens', null, null); tl.setAttribute('role', 'group'); tl.setAttribute('aria-label', peek ? 'Peeking from ' + z.label + '; it sits in ' + home.label + '. Pick a zone to see this object from' : 'See this object from another screen zone');
    ZONES.filter(function (q) { return q.lens !== '0'; }).forEach(function (q) {   /* rows: lens 0 keeps a zone off the strip */
      var t = h('button', 'czt' + (q === z ? ' on' : ''), null, tl); t.type = 'button'; t.style.setProperty('--tc', zc(q)); h('span', 'zg', q.glyph, t); h('span', 'zl', q.short + (home === q ? ' · here' : ''), t);
      t.setAttribute('aria-pressed', q === z ? 'true' : 'false'); t.title = q.label + (home === q ? ' (where it sits)' : ' (a peek: as it would be offered there)') + ': ' + q.about; t.dataset.zone = q.id;
      t.onclick = function () { lensTo(q.id); };
    });
    if (radial) {   /* one anchor for a ring's strip: the bottom of the screen under the ring, like a weapon wheel's page strip */
      tl.classList.add('under'); menu.appendChild(tl); tl.style.left = (parseFloat(menu.style.left) || 0) + 'px';
      var tr = tl.getBoundingClientRect(); if (tr.left < 4) tl.style.left = (parseFloat(tl.style.left) + 4 - tr.left) + 'px'; else if (tr.right > innerWidth - 4) tl.style.left = (parseFloat(tl.style.left) - (tr.right - innerWidth + 4)) + 'px';
      return;
    }
    if (peek) { var nb = h('div', 'czone peek', null, null); nb.textContent = 'Peeking from ' + z.label + ' · it sits in ' + home.label; menu.insertBefore(nb, menu.firstChild); }
    menu.insertBefore(tl, menu.firstChild);
  }
  var swapping = false;
  function lensTo(id) {   /* re-rank in place: no ring re-bloom, a soft pick sound, focus stays on the tab */
    var L = lastMenu; if (!L) return; swapping = true;
    try { open(L.on, Object.assign({}, L.c, { _zone: id }), L.x, L.y); } finally { swapping = false; }
    var nt = menu && menu.querySelector('.czt[data-zone="' + id + '"]'); if (nt) nt.focus();
  }
  function likelyOf(a) { return O.X.contents(a.e).filter(function (l) { return l.indexOf('likely:') === 0; }).map(function (l) { return O.rec(l); }); }
  function kindOfData(f) { var t = window.SUITE_SEM && SUITE_SEM.typeOf(f); return t && O.X.by['kind:' + t] ? 'kind:' + t : 'kind:field'; }
  function targets(on, c, data) {   /* [kind, context] for every object this click is about */
    var t = [], with_ = function (k, x) { t.push([k, Object.assign({}, c, x)]); };
    if (O.surface[on]) with_(O.surface[on], { _on: on });
    (c.only || data).forEach(function (f) { with_(kindOfData(f), { field: f, _on: on }); });
    if (on === 'canvas' || on === 'mark') liveFns().forEach(function (o) { with_(O.X.by['kind:' + o.t] ? 'kind:' + o.t : 'kind:fn', { fn: o }); });
    if (window.SUITE_SEM) SUITE_SEM.setsOn(on, c).forEach(function (s) { with_('kind:setmark', { set: s }); });
    data.map(function (f) { return cust().folders[f]; }).filter(function (g, i, a) { return g && a.indexOf(g) === i; }).forEach(function (g) { with_('kind:folder', { group: g }); });
    return t;
  }
  function dataOf(on, c) {
    if (c.data) return c.data;
    if (on === 'mark') return [c.info.filt && c.info.filt[0], c.info.m].filter(function (f, i, a) { return f && S.fieldOf(st.ds, f) && a.indexOf(f) === i; });
    if (on === 'field') return [c.field];
    if (on === 'shelf') return String(enc()[c.slot] || '').split(',').filter(function (f) { return f && f !== '-'; });
    return [];
  }
  function liveFns() { return ovGet(); }
  var FNAME = { smooth: 'moving average', cluster: 'clusters', trend: 'trend line', avg: 'average line', med: 'median line', band: 'shaded middle half', labels: 'value labels' };
  function groupFields(g) { var C = cust(); return S.fieldsOf(st.ds).filter(function (f) { return C.folders[f.field] === g; }).map(function (f) { return f.field; }); }
  function needsSay(w) { return O.X.one('test:' + w, 'says') || 'not here'; }
  function items(on, c, withGrey) {
    var out = [], grey = [], mode = st.mode || 'use', data = dataOf(on, c), seen = {}, objs = targets(on, c, data), zn = ZBY[c._zone];
    BEH.forEach(function (a, order) {
      if (!(a.mode === mode || a.mode === 'both' || (mode === 'use' && (a.direct_why || zBrings(zn, a))))) return;   /* a direct_why row, or a heading the screen zone brings: an Edit option one step from Use */
      var cands = objs.filter(function (o) { return O.has(o[0], a.e); }).map(function (o) { return Object.assign({}, o[1]); });   /* a fresh context per behaviour: its run keeps its own bid */
      cands.forEach(function (cc) {
        cc.bid = a.id; var failed = (a.when || '').split('&').filter(function (w) { return !test(w, cc); });
        var sc = score(a, cc), base = { group: a.listed_under, about: a.about, id: a.id, order: order, score: sc.total, why: sc.why, derpish: a.derpish, c: cc, zfold: zn && zn.folds.indexOf(a.listed_under) >= 0 ? zn.label : '' };
        if (base.zfold) base.why = base.why.concat([['folds under More in the ' + zn.label + ' zone (zone:' + zn.id + ')', 0]]);
        if (failed.length) { var gl = fill(a.label, cc).replace(/\{\w+\}/g, '…'); if (!seen[gl]) { seen[gl] = 1; grey.push(Object.assign(base, { label: gl, grey: needsSay(failed[0]) })); } return; }
        if (a.do === 'puton') { slotsFor(cc.field).filter(function (s) { return !onSlot(s.slot, cc.field); }).forEach(function (s) { var l = a.label.replace('{f}', fieldLabel(cc.field)).replace('{slot}', s.slot); if (seen[l]) return; seen[l] = 1; out.push(Object.assign({}, base, { label: l, run: function () { DO.puton(cc, s.slot); } })); }); return; }
        var l = fill(a.label, cc); if (seen[l]) return; seen[l] = 1;
        out.push(Object.assign(base, { label: l, run: function () { if (a.mode === 'edit' && (a.direct_why || zBrings(zn, a)) && st.mode !== 'edit') A.tempEdit(function () { DO[a.do](cc); }); else DO[a.do](cc); } }));   /* chosen from Use: switch to Edit by itself */
      });
    });
    /* OS: a multi-selection is an object too: its list is its own behaviors plus its primary member's, minus the ones the set versions replace (rows/selection.csv) */
    if (on === 'selection' && c.primary && !c.inner) {
      var drop = {}, have = {}; BEH.forEach(function (b) { if (b.selection_why) drop[b.id] = 1; }); out.forEach(function (i) { have[i.id] = 1; });
      var pin = items(c.primary.on, Object.assign({}, c.primary.c, { inner: 1, _zone: c._zone }), true);
      pin.forEach(function (i) { if (!drop[i.id] && !have[i.id]) out.push(i); }); (pin.grey || []).forEach(function (i) { if (!drop[i.id]) grey.push(i); });
    }
    if (withGrey) out.grey = grey;
    return out;
  }
  var menu = null, lastMenu = null, ret = null;   /* ret: where focus goes back when the card a menu or the palette opened closes (Codex 12-29: never a stale menu) */
  function close() { unlight(); if (menu) { menu.remove(); menu = null; } }
  function everything() { return store.get('suite.menuview') === 'all'; }
  /* the ranked split every surface shares: the likeliest few big (only if likely enough), then shown, then folded under More */
  function split(its, all) {
    var ranked = its.slice().sort(function (a, b) { return b.score - a.score || a.order - b.order; }), pool = ranked.filter(function (i) { return !i.zfold; }), lit = pool.filter(function (i) { return i.score >= rule('menu_fold', 20); });   /* what the screen zone folds never takes a big slot */
    var big = all ? [] : (lit.length ? lit : pool.length ? pool : ranked).slice(0, Math.min(rule('menu_big', 3), its.length >= 3 ? rule('menu_big', 3) : 1));   /* B3: only options likely enough are big; the Edit canvas keeps its three */
    var rest = all ? its : ranked.filter(function (i) { return big.indexOf(i) < 0; });
    var shown = all ? rest : rest.filter(function (i) { return !i.zfold && i.score >= rule('menu_fold', 20); });
    return { ranked: ranked, big: big, rest: rest, shown: shown, folded: all ? [] : rest.filter(function (i) { return shown.indexOf(i) < 0; }) };
  }
  function open(on, c, x, y) {
    if ((on === 'mark' || on === 'field') && window.SUITE_SELECT) { var rd = SUITE_SELECT.redirect(on, c); if (rd) { on = 'selection'; c = rd; } }   /* a mark or field inside a multi-selection opens the selection's menu */
    if (st.mode === 'edit' && on === 'mark' && !c.piece) on = 'canvas';   /* a piece on the board is itself the object (diagram.js) */
    if (c._home === undefined) { var zf = zoneFor(c, x, y); c = Object.assign({}, c, { _home: zf ? zf[0].id : '', _homeEl: zf ? zf[1] : null }); }   /* screen zones: where the object sits filters its list */
    if (!c._zone && c._home) c = Object.assign({}, c, { _zone: c._home });
    var swap = swapping, ae = document.activeElement, opener = swap && lastMenu ? lastMenu.opener : (ae && ae !== document.body && !(ae.closest && ae.closest('.ctx, .palette')) ? ae : null);   /* focus goes back here on Escape */
    close(); var its = items(on, c, true), grey = its.grey || []; if (!its.length && !grey.length) return;
    lastMenu = { on: on, c: c, its: its, x: x, y: y, opener: opener, pane: swap && lastMenu ? lastMenu.pane : paneOf(opener) }; ret = { el: opener, pane: lastMenu.pane };
    var pad = !!(window.SUITE_PAD && SUITE_PAD.rings()), radial = pad || (S.byId('looks', st.look) || {}).menu === 'radial', all = everything();   /* a game controller gets rings in every look (pad.js) */
    var title = c.title ? c.title : on === 'mark' ? c.info.say : on === 'field' ? fieldLabel(c.field) + ' · ' + field(c.field).kind : on === 'shelf' ? 'The ' + c.slot + ' shelf' : on === 'menu' ? 'The ' + c.menu + ' menu' : on === 'link' ? 'A connection' : S.byId('viz', st.viz).title;
    if (store.get('suite.menuview') === 'chart' && !pad) return chartMenu(on, c, its, grey, title, x, y);
    menu = h('div', 'ctx ' + (radial ? 'radial' : 'list grouped') + (all ? ' all' : ' ranked') + (st.mode === 'edit' ? ' editm' : ''), null, document.body); menu.setAttribute('role', 'menu'); menu.setAttribute('aria-label', String(title));
    var rk = split(its, all), big = rk.big, rest = rk.rest, shown = rk.shown, folded = rk.folded;
    if (radial) ring(big, shown, folded.concat(all ? [] : grey), title); else { list(big, shown, folded, title, grey, all); heads(on, c); }
    if (!radial) zoneDress(on, c);   /* before the list is measured, so it stays on screen */
    foot(its.length + grey.length, folded.length);
    var w = innerWidth, hh = innerHeight, mh = radial ? 0 : menu.offsetHeight;
    menu.style.left = Math.min(Math.max(radial ? 250 : 4, x), w - (radial ? 250 : 330)) + 'px';
    menu.style.top = Math.min(Math.max(radial ? 215 : 4, y), hh - (radial ? (zcue() === 'lens' ? 300 : 250) : mh + 8)) + 'px';   /* a ring with a lens strip leaves the screen's bottom edge to it */
    if (radial) zoneDress(on, c);   /* after the ring is placed: its lens strip goes above or below it */
    if (swap) menu.classList.add('in', 'swap');   /* a lens switch re-ranks in place */
    else requestAnimationFrame(function () { if (!menu) return; menu.classList.add('in'); var fb = menu.querySelector('.citem:not([disabled])'); if (fb) fb.focus(); });
    menu.addEventListener('keydown', function (e) {
      var bs = [].slice.call(menu.querySelectorAll('.czt, .citem, .cmore, .cfoot button')).filter(function (b) { return b.offsetParent && !b.disabled; }), i = bs.indexOf(document.activeElement);   /* More is a stop; greyed items are not */
      if (e.key === 'Escape') { var op = lastMenu && lastMenu.opener; close(); if (op && op.isConnected) op.focus(); return; }
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
    });
    A.blip(swap ? 'pick' : 'open');
  }
  function groupsOf(its) { var g = []; its.forEach(function (i) { if (g.indexOf(i.group) < 0) g.push(i.group); }); return g; }
  function btn(parent, it, cls) {
    var b = h('button', 'citem' + (cls ? ' ' + cls : ''), null, parent); b.setAttribute('role', 'menuitem'); h('span', 'cl', it.label, b);
    if (cls === 'big' && it.about) h('small', 'ca', it.about, b);
    b.title = (it.about || '') + (everything() ? '' : ' · score ' + it.score); b.dataset.act = it.id || '';
    if (it.grey) { b.disabled = true; b.classList.add('grey'); b.title = it.grey; return b; }
    b.onclick = function () { close(); var u = habits(); u[it.id] = (u[it.id] || 0) + 1; store.set('suite.used', u); it.run(); if (it.derpish) sayDerpish(it.derpish, it.c); };
    return b;
  }
  function greyBtn(parent, it) { var b = h('button', 'citem grey', null, parent); b.disabled = true; b.setAttribute('aria-disabled', 'true'); h('span', 'cl', it.label, b); h('small', 'ca', it.grey, b); b.title = it.label + ': ' + it.grey; return b; }
  function list(big, shown, folded, title, grey, all) {
    h('div', 'ctitle', title, menu);
    if (big.length) { var lk = h('div', 'clikely', null, menu); h('div', 'cgroup', 'Likely next', lk); big.forEach(function (i) { btn(lk, i, 'big'); }); }
    groupsOf(shown).forEach(function (g) { h('div', 'cgroup', g, menu); shown.filter(function (i) { return i.group === g; }).forEach(function (i) { btn(menu, i); }); });
    grey = grey || [];
    if (all) { if (grey.length) { h('div', 'cgroup', 'Not here', menu); grey.forEach(function (i) { greyBtn(menu, i); }); } return; }
    if (folded.length || grey.length) {
      var n = folded.length + grey.length, more = h('button', 'cmore', '… ' + n + ' more ▾', menu), box = h('div', 'cfolded', null, menu); box.hidden = true; more.setAttribute('aria-expanded', 'false'); box.id = 'cfolded-' + Date.now(); more.setAttribute('aria-controls', box.id);
      groupsOf(folded).forEach(function (g) { h('div', 'cgroup', g, box); folded.filter(function (i) { return i.group === g; }).forEach(function (i) { btn(box, i, 'unlikely'); }); });
      if (grey.length) { h('div', 'cgroup', 'Not here, and why', box); grey.forEach(function (i) { greyBtn(box, i); }); }
      more.onclick = function () { box.hidden = !box.hidden; more.setAttribute('aria-expanded', String(!box.hidden)); more.textContent = '… ' + n + (box.hidden ? ' more ▾' : ' fewer ▴'); if (!box.hidden) (box.querySelector('.citem:not([disabled])') || more).focus(); };
    }
  }
  /* a menu's header shows the objects it is about, drawn by the same renderer as the Fields pane (little graph, nub, meaning) */
  function heads(on, c) {
    var ds_ = dataOf(on, c); if (!ds_.length || on === 'field') { if (on === 'field') { var hc = menu.querySelector('.ctitle'); hc.textContent = ''; hc.appendChild(F.chip(field(c.field), { compact: true })); } return; }
    var hd = h('div', 'cheads', null, null); ds_.forEach(function (f) { hd.appendChild(F.chip(field(f), { compact: true })); }); menu.insertBefore(hd, menu.querySelector('.ctitle').nextSibling);
  }
  /* the same menu, drawn as a chart by the view engine: one box per option, sized by how likely it is here, grouped */
  function chartMenu(on, c, its, grey, title, x, y) {
    var W = 460, H = 320, sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    menu = h('div', 'ctx chart', null, document.body); menu.setAttribute('role', 'menu'); h('div', 'ctitle', title + ' · the menu as a chart: box size is how likely each option is here', menu);
    if (on !== 'canvas' && on !== 'menu') heads(on, c);
    menu.appendChild(sv); sv.setAttribute('class', 'cchart'); sv.style.width = W + 'px'; sv.style.height = H + 'px';
    S.adopt('_menu', 'Menu', [{ field: 'group', kind: 'level', label: 'Group' }, { field: 'option', kind: 'level', label: 'Option' }, { field: 'likely', kind: 'measure', label: 'How likely here', agg: 'sum' }],
      its.map(function (i) { return { group: i.group, option: i.label, likely: Math.max(1, i.score) }; }));
    S.render(sv, '_menu', 'treemap', { levels: 'group,option', y: 'likely' }, { W: W, H: H, pad: 2, look: st.look });
    [].slice.call(sv.querySelectorAll('.mk')).forEach(function (n) {
      var f = n.__info.filt, it = f && f[0] === 'option' && its.filter(function (i) { return i.label === f[1]; })[0]; if (!it) return;
      n.setAttribute('tabindex', '0'); n.setAttribute('role', 'menuitem'); n.classList.add('citem'); n.setAttribute('aria-label', it.label);
      var t = document.createElementNS('http://www.w3.org/2000/svg', 'title'); t.textContent = it.label + (it.about ? ': ' + it.about : '') + ' · score ' + it.score; n.appendChild(t);
      var go = function () { close(); var u = habits(); u[it.id] = (u[it.id] || 0) + 1; store.set('suite.used', u); it.run(); if (it.derpish) sayDerpish(it.derpish, it.c); };
      n.addEventListener('click', go); n.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); });
    });
    foot(its.length + grey.length, 0);
    menu.style.left = Math.min(Math.max(4, x), innerWidth - W - 30) + 'px'; menu.style.top = Math.min(Math.max(4, y), innerHeight - menu.offsetHeight - 8) + 'px';
    requestAnimationFrame(function () { if (menu) menu.classList.add('in'); }); menu.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
    A.blip('open');
  }
  function foot(n, nf) {
    var f = h('div', 'cfoot', null, menu), view = store.get('suite.menuview') || 'ranked', all = view === 'all';
    var a = h('button', view === 'ranked' ? 'on' : '', 'Ranked', f), b = h('button', all ? 'on' : '', 'Everything (' + n + ')', f), ch = h('button', view === 'chart' ? 'on' : '', 'As a chart', f);
    ch.title = 'The same options drawn by the chart engine: box size is how likely each one is here'; ch.onclick = function () { store.set('suite.menuview', 'chart'); reopen(); };
    a.title = 'Likely options first and big; unlikely ones folded under More'; b.title = 'Every option at once, in a fixed order, the way most tools show them';
    a.onclick = function () { store.set('suite.menuview', 'ranked'); reopen(); }; b.onclick = function () { store.set('suite.menuview', 'all'); reopen(); };
    var w = h('button', 'cwhy', 'Why this order?', f); w.onclick = function () { var L = lastMenu; close(); whyOrder(L); };
  }
  function reopen() { var L = lastMenu; open(L.on, L.c, L.x, L.y); }
  function ring(big, shown, folded, title) {   /* inner ring: the likely options, big; outer ring: the groups (and More) that open into their own ring */
    var t = h('div', 'ctitle', String(title).split(/[:,]/)[0].slice(0, 28), menu); t.title = title;
    function place(bs, r) { bs.forEach(function (b, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / bs.length; b.style.setProperty('--dx', Math.cos(a) * r + 'px'); b.style.setProperty('--dy', Math.sin(a) * r + 'px'); }); }
    var bigs = big.map(function (i) { return btn(menu, i, 'big'); });
    var sets = groupsOf(shown).map(function (g) { return [g, shown.filter(function (i) { return i.group === g; })]; }); if (folded.length) sets.push(['More', folded]);
    var gbs = sets.map(function (st_) {
      var b = h('button', 'citem cgroupb' + (st_[0] === 'More' ? ' unlikely' : ''), st_[0] + ' ▸', menu); b.setAttribute('role', 'menuitem'); b.title = st_[1].map(function (i) { return i.label; }).join(' · ');
      b.onclick = function () {
        [].slice.call(menu.querySelectorAll('.citem')).forEach(function (x) { x.remove(); });
        var back = h('button', 'citem cback', '◂ ' + st_[0], menu); back.onclick = function () { menu.querySelectorAll('.citem').forEach(function (x) { x.remove(); }); first(); };
        var bs = st_[1].map(function (i) { return btn(menu, i); });
        place([back].concat(bs), 140); requestAnimationFrame(function () { menu.classList.remove('in'); requestAnimationFrame(function () { menu.classList.add('in'); (bs[0] || back).focus(); }); });
        A.blip('pick');
      };
      return b;
    });
    function first() { bigs.concat(gbs).forEach(function (b) { menu.appendChild(b); }); place(bigs, 92); place(gbs, 178); (bigs[0] || gbs[0]).focus(); }
    place(bigs, 92); place(gbs, 178);
  }
  function whyOrder(L) {
    var cc = card('Why this order?', 'The ' + L.its.length + ' options for ' + (L.on === 'mark' ? L.c.info.say : L.on) + ', scored here and now. Every number below is a row you can change.');
    var ranked = L.its.slice().sort(function (a, b) { return b.score - a.score || a.order - b.order; });
    var tb = h('table', 'dtable dwhy', null, h('div', 'dtablewrap', null, cc)), tr = h('tr', null, null, tb);
    ['Option', 'Score', 'Because'].forEach(function (x) { h('th', null, x, tr); });
    ranked.forEach(function (i, k) {
      var r = h('tr', k < rule('menu_big', 3) ? 'top' : i.score < rule('menu_fold', 20) ? 'fold' : '', null, tb); h('td', null, i.label, r); h('td', 'n', i.score, r);
      h('td', null, i.why.map(function (w) { return (w[1] >= 0 ? '+' : '') + w[1] + ' ' + w[0]; }).join('; '), r);
    });
    h('p', 'dsub', 'Big buttons: the top ' + rule('menu_big', 3) + '. Folded under More: below ' + rule('menu_fold', 20) + ' (rows/rules.csv). Signals: rows/likely.csv. Habits: +' + rule('menu_learn', 6) + ' a pick, up to +' + rule('menu_learn_cap', 30) + ', kept in this browser.', cc);
    next(cc, [['Forget my habits', function () { store.set('suite.used', {}); A.toast('Habits forgotten: the menu ranks by context only'); }], ['Show every option', function () { store.set('suite.menuview', 'all'); A.toast('Menus now show everything, like most tools'); }]]);
  }

  /* ---- Derpish: a tiny agent (Pip) says what the answer did, asks the big one about words it hasn't been taught,
     and says it again once taught. Rows: modules/derpish/packs/studio-suite, rendered and run by build.py. ---- */
  var SESSION = [];   /* every Derpish program said this session, in order */
  function sayDerpish(name, c) {
    var D = R.derpish && R.derpish.programs[name]; if (!D) return;
    var info = c && c.info, f = info && info.filt ? info.filt[0] : '', v = info && info.filt ? String(info.filt[1]) : '', nd = info ? nextDim(c) : null;
    var put = function (t) { return t.replace(/\{f\}/g, f).replace(/\{v\}/g, v).replace(/\{n\}/g, nd ? nd.field : '?').replace(/\*([^*]+)\*/g, '<i>$1</i>'); };
    var p = document.getElementById('pane-detail'), box = p.querySelector('.derpish') || h('section', 'derpish', null, p); box.innerHTML = '';
    var hd = h('div', 'dhead', null, box); h('span', 'pip', '◕‿◕', hd); h('b', null, 'Pip says it in Derpish', hd); h('small', null, D.about, hd);
    function say(cls, who, lines) { var q = h('div', 'dsay ' + cls, null, box); h('span', 'who', who, q); var ol = h('div', 'lines', null, q); lines.forEach(function (l) { var d = h('div', null, null, ol); d.innerHTML = put(l.replace(/</g, '&lt;')); }); }
    say('tiny', 'Pip', D.pip);
    D.asks.forEach(function (w) { say('bigone', 'Big one, on “' + w + '”', R.derpish.helpers[w].big); });
    if (D.asks.length) say('tiny', 'Pip, taught', D.taught);
    var ck = h('p', 'dsub', 'The words are the program: build.py runs it on real rows and checks it against a plain count (' + R.derpish.checked + ').', box);
    /* the whole session as one Derpish program: every step said so far, in order, as plain text anyone can copy */
    var plain = function (t) { return put(t).replace(/<\/?i>/g, ''); };
    SESSION.push({ name: name, at: new Date().toTimeString().slice(0, 5), lines: D.pip.map(plain) });
    var sess = h('details', 'dsession', null, box); sess.open = SESSION.length > 1;
    h('summary', null, 'This session in Derpish · ' + SESSION.length + ' step' + (SESSION.length > 1 ? 's' : ''), sess);
    var ol2 = h('ol', null, null, sess); SESSION.forEach(function (s) { var li = h('li', null, null, ol2); h('small', null, s.at + ' · ' + s.name, li); s.lines.forEach(function (l) { h('div', null, l, li); }); });
    var cp = h('button', 'dchip', 'Copy as text', sess); cp.type = 'button';
    cp.onclick = function () { var txt = SESSION.map(function (s, i) { return (i + 1) + '. ' + s.name + '\n' + s.lines.map(function (l) { return '   ' + l; }).join('\n'); }).join('\n'); try { navigator.clipboard.writeText(txt); A.toast('The session\u2019s Derpish is on your clipboard'); } catch (e) { A.toast(txt.slice(0, 200)); } };
    var tab = document.querySelector('#tabs [data-t=detail]'); if (tab && st.tab !== 'detail') tab.classList.add('news');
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
  function aggWord(m, cap) { var ag = S.aggOf(st.ds, m), w = { sum: 'added up', mean: 'averaged', median: 'median', min: 'smallest', max: 'biggest', count: 'counted', countd: 'distinct count' }[ag] || String(ag); return cap ? w.charAt(0).toUpperCase() + w.slice(1) : w; }   /* r3 */
  function aggOf(rows, m) { var ag = S.aggOf(st.ds, m), s = 0, n = 0; if (S.hooks.aggs[ag]) return S.hooks.aggs[ag](rows, m); rows.forEach(function (r) { if (typeof r[m] === 'number') { s += r[m]; n++; } }); return ag === 'mean' ? (n ? s / n : 0) : s; }   /* r3: the view's own aggregation, else the model's */

  function sortSay(n) { var b = String(n || 'big').split(':'); return b[0] === 'by' ? 'Sorted by ' + fieldLabel(b[1]) + (b[2] === 'desc' ? ', descending' : ', ascending') : { big: 'Biggest first', small: 'Smallest first', name: 'A to Z', namedesc: 'Z to A' }[n] || n; }
  var DO = {
    keep: function (c) { A.push(); st.filters.push(c.info.filt.slice()); A.paint('Keeping only ' + c.info.filt[1]); },
    leave: function (c) { A.push(); st.filters.push(['!', c.info.filt[0], c.info.filt[1]]); A.paint('Left out ' + c.info.filt[1]); },
    highlight: function (c) { st.hl = c.info.filt.slice(); hlRows = null; paintLit(); A.toast('Highlighting ' + c.info.filt[1]); },
    unhighlight: function () { st.hl = null; hlRows = null; paintLit(); },
    drill: function (c) { if (hasFilt(c.info.filt)) return A.toast('Already inside ' + c.info.filt[1] + '. The trail beside the view name goes back to any level.'); A.push(); trail().push({ f: JSON.stringify(st.filters), e: st.enc, v: st.viz, at: String(c.info.filt[1]) }); st.filters.push(c.info.filt.slice()); A.paint('Inside ' + c.info.filt[1] + '. Back up a level from any mark, or pick a level in the trail.'); },
    breakdown: function (c) {
      var nd = nextDim(c); A.push(); trail().push({ f: JSON.stringify(st.filters), e: st.enc, v: st.viz, at: String(c.info.filt[1]) }); if (!hasFilt(c.info.filt)) st.filters.push(c.info.filt.slice());
      var e = {}; e.x = nd.field; e.y = c.info.m || enc().y; st.viz = 'bar'; st.enc = e; A.paint(c.info.filt[1] + ' by ' + nd.label.toLowerCase());
    },
    up: function () { DO.crumbto({ k: trail().length - 1 }); },
    drilltop: function () { DO.crumbto({ k: 0 }); },
    crumbto: function (c) { var t = trail(), k = Math.max(0, Math.min(c.k, t.length - 1)), s = t[k]; if (!s) return; A.push(); st.ext.drill = t.slice(0, k); st.filters = JSON.parse(s.f); st.enc = s.e; if (s.v) st.viz = s.v; A.paint(k ? 'Back to ' + t[k - 1].at : 'Back to the top: everything'); },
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
      kv(cc, [['Change', (d >= 0 ? '+' : '') + fmt(d) + ' ' + (field(m).unit || '')], ['Change %', a ? ((d >= 0 ? '+' : '') + (100 * d / a).toFixed(1) + '%') : 'n/a'], ['How it adds up', S.aggOf(st.ds, m) === 'mean' ? 'average of rows' : 'sum of rows']]);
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
      h('li', null, (S.aggOf(st.ds, f.field) === 'mean' ? 'Averaged' : S.aggOf(st.ds, f.field) === 'sum' ? 'Added up' : aggWord(f.field, true)) + ': ' + f.label + (f.unit ? ' (' + f.unit + ')' : '') + (f.about ? ', ' + f.about.charAt(0).toLowerCase() + f.about.slice(1) : ''), steps);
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
      function fill(hs) {
        cc.querySelectorAll('.dlist,.dload,p').forEach(function (n) { n.remove(); });
        if (hs.length) { var ol = h('ol', 'dlist', null, cc); hs.forEach(function (x) { h('li', null, (x.key ? x.key + ': ' : '') + x.reason, ol); }); }
        else h('p', null, 'The gate held ' + d.holds + ' row' + (+d.holds === 1 ? '' : 's') + ' from this dataset before it reached the suite. They are not in any number shown here. The reasons live with the source set (' + d.credit + ').', cc);
      }
      var hs = (R.holds || []).filter(function (x) { return x.dataset === st.ds; });
      if (hs.length || !S.loadHolds) return fill(hs);
      var id = st.ds;
      h('p', 'dload', 'Loading held rows…', cc);
      S.loadHolds(id).then(function (list) { if (cc.isConnected && st.ds === id) fill(list); }, function () { if (cc.isConnected && st.ds === id) fill([]); });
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
    puton: function (c, slot) {
      if (!slot) { var ok = slotsFor(c.field); if (!ok.length) return A.toast(field(c.field).label + ' doesn\u2019t fit this view'); var free = ok.filter(function (s) { return !enc()[s.slot] || enc()[s.slot] === '-'; }); slot = (free[0] || ok[0]).slot; }
      A.dropOn(document.querySelector('.shelf[data-slot="' + slot + '"]'), { field: c.field });
    },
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
      kv(cc, [['Kind', f.kind], ['Unit', f.unit], ['How it adds up', S.aggOf(st.ds, f.field) + (S.aggOf(st.ds, f.field) !== f.agg ? ' in this view (the model says ' + f.agg + ')' : '')], ['From', f.source_field], ['Values', f.synthetic === '1' ? 'synthetic (seeded, invented)' : 'from the source'], ['Distinct', distinct.length],
        ['Lowest', nums.length ? fmt(nums[0]) : ''], ['Median', nums.length ? fmt(sortedMedian(nums)) : ''], ['Highest', nums.length ? fmt(nums[nums.length - 1]) : ''],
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
    fold: function () { if (st.panel === 'open') A.act('panel'); },

    /* ---- table calculations, each an answer card ---- */
    pct: function (c) {
      var ms = marks(); if (!ms.length) return A.toast('No values on this view');
      var tot = ms.reduce(function (a, n) { return a + n.__info.v; }, 0), list = ms.slice().sort(function (a, b) { return b.__info.v - a.__info.v; });
      var cc = card('Percent of the total', fmt(tot) + ' in all, across ' + ms.length + ' marks'), bar = h('div', 'dcompare', null, cc), mx = list[0].__info.v || 1;
      list.slice(0, 20).forEach(function (n) { var r = h('div', 'dbarrow' + (c.node === n ? ' me' : ''), null, bar); h('span', null, nameOf(n), r); var t = h('i', null, null, r); t.style.width = (100 * n.__info.v / mx) + '%'; h('b', null, (100 * n.__info.v / tot).toFixed(1) + '%', r); });
      if (c.info) kv(cc, [['This one', (100 * c.info.v / tot).toFixed(1) + '% of the total']]);
      next(cc, [['Rank them', function () { DO.rank(c); }], ['Keep the top 10', function () { DO.top(c); }]]);
    },
    rank: function (c) {
      var list = marks().sort(function (a, b) { return b.__info.v - a.__info.v; }), me = c.node ? list.indexOf(c.node) : -1;
      var cc = card(me >= 0 ? 'Rank ' + (me + 1) + ' of ' + list.length : 'Every mark, top to bottom', c.info ? c.info.say : viz().title), ol = h('ol', 'dlist', null, cc);
      list.forEach(function (n, i) { if (me >= 0 && Math.abs(i - me) > 4 && i > 2) return; var li = h('li', n === c.node ? 'me' : '', nameOf(n) + ': ' + fmt(n.__info.v), ol); li.value = i + 1; });
      next(cc, [['Percent of the total', function () { DO.pct(c); }]]);
    },
    running: function (c) {
      var list = inOrder(), run = 0, at = 0, cc = card('Running total', 'Added up left to right'), bar = h('div', 'dcompare', null, cc), tot = list.reduce(function (a, n) { return a + n.__info.v; }, 0) || 1;
      list.forEach(function (n) { run += n.__info.v; if (n === c.node) at = run; var r = h('div', 'dbarrow' + (n === c.node ? ' me' : ''), null, bar); h('span', null, nameOf(n), r); var t = h('i', null, null, r); t.style.width = (100 * run / tot) + '%'; h('b', null, fmt(run), r); });
      kv(cc, [['Up to this one', fmt(at) + ' (' + (100 * at / tot).toFixed(1) + '% of the total)']]);
    },
    diffprev: function (c) {
      var list = inOrder(), i = list.indexOf(c.node); if (i <= 0) return A.toast('This is the first one in order');
      var a = list[i - 1].__info.v, b = c.info.v, cc = card(nameOf(c.node) + ' against ' + nameOf(list[i - 1]), 'The mark just before it, left to right');
      kv(cc, [['Before', fmt(a)], ['This', fmt(b)], ['Difference', (b - a >= 0 ? '+' : '') + fmt(b - a)], ['Change', a ? ((b - a >= 0 ? '+' : '') + (100 * (b - a) / a).toFixed(1) + '%') : 'n/a']]);
      next(cc, [['Smooth it', function () { DO.movavg(c); }], ['Running total', function () { DO.running(c); }]]);
    },
    movavg: function (c) {
      var K = (c && c.k) || 3; A.push(); ovSet(ovGet().filter(function (o) { return o.t !== 'smooth'; }).concat([{ t: 'smooth', k: K }]));
      var inf = lastOv.smooth, i = inf ? inf.nodes.indexOf(c.node) : -1; A.toast('Smoothed line added' + (i >= 0 ? ': ' + nameOf(c.node) + ' averages ' + fmt(inf.sm[i]) + ' with its neighbours' : ''));
    },
    cluster: function (c) {
      var K = (c && c.k) || 3, ms = marks().filter(function (n) { return n.tagName.toLowerCase() === 'circle'; }); if (ms.length < 6) return A.toast('Too few dots to cluster');
      A.push(); ovSet(ovGet().filter(function (o) { return o.t !== 'cluster'; }).concat([{ t: 'cluster', k: K }]));
      A.toast(K + ' clusters: ' + ((lastOv.cluster || {}).n || []).join(', ') + ' dots');
    },
    explainchg: function (c) {
      var tf = timeField(), ts = S.times(S.D[st.ds], tf.field), y = A.last().year != null ? A.last().year : ts[ts.length - 1], i = ts.indexOf(y), m = c.info.m || enc().y || enc().size, nd = nextDim(c);
      if (i <= 0) return A.toast('This is the first ' + tf.label.toLowerCase() + ' there is');
      var base = S.D[st.ds].filter(function (r) { return r[c.info.filt[0]] === c.info.filt[1]; }), parts = {};
      base.forEach(function (r) { var k = r[nd.field]; if (!parts[k]) parts[k] = [[], []]; if (r[tf.field] === ts[i - 1]) parts[k][0].push(r); if (r[tf.field] === y) parts[k][1].push(r); });
      var ch = Object.keys(parts).map(function (k) { return [k, aggOf(parts[k][1], m) - aggOf(parts[k][0], m)]; }).sort(function (a, b) { return Math.abs(b[1]) - Math.abs(a[1]); });
      var tot = aggOf(base.filter(function (r) { return r[tf.field] === y; }), m) - aggOf(base.filter(function (r) { return r[tf.field] === ts[i - 1]; }), m);
      var cc = card('What moved ' + c.info.filt[1] + '?', field(m).label + ', ' + ts[i - 1] + ' to ' + y + ', split by ' + nd.label.toLowerCase());
      kv(cc, [['Change in all', (tot >= 0 ? '+' : '') + fmt(tot)], ['How it adds up', S.aggOf(st.ds, m) === 'mean' ? 'averages: the parts need not add to the whole' : 'sums: the parts add to the whole']]);
      var bar = h('div', 'dcompare diverge', null, cc), mx = Math.max.apply(null, ch.map(function (x) { return Math.abs(x[1]); })) || 1;
      ch.slice(0, 10).forEach(function (x) { var r = h('div', 'dbarrow ' + (x[1] >= 0 ? 'up' : 'down'), null, bar); h('span', null, x[0], r); var t = h('i', null, null, r); t.style.width = (50 * Math.abs(x[1]) / mx) + '%'; h('b', null, (x[1] >= 0 ? '+' : '') + fmt(x[1]), r); });
      next(cc, [['Break ' + c.info.filt[1] + ' down by ' + nd.label.toLowerCase(), function () { DO.breakdown(c); }], ['Change since the last ' + tf.label.toLowerCase(), function () { DO.prev(c); }]]);
    },
    forecast: function (c) {
      var tf = timeField(), ts = S.times(S.D[st.ds], tf.field), m = c.info.m || enc().y || enc().size;
      var base = S.D[st.ds].filter(function (r) { return r[c.info.filt[0]] === c.info.filt[1]; }), ys = ts.map(function (t) { return aggOf(base.filter(function (r) { return r[tf.field] === t; }), m); });
      var n = ys.length, mx = (n - 1) / 2, my = ys.reduce(function (a, b) { return a + b; }, 0) / n, sxx = 0, sxy = 0; ys.forEach(function (v, i) { sxx += (i - mx) * (i - mx); sxy += (i - mx) * (v - my); });
      var b = sxx ? sxy / sxx : 0, a = my - b * mx, f = a + b * n, err = Math.sqrt(ys.reduce(function (s, v, i) { var e = v - (a + b * i); return s + e * e; }, 0) / Math.max(1, n - 2));
      var step = typeof ts[1] === 'number' ? ts[n - 1] + (ts[n - 1] - ts[n - 2]) : 'next';
      var cc = card(c.info.filt[1] + ' in ' + step + ': about ' + fmt(f), 'A straight line through ' + n + ' periods of ' + field(m).label.toLowerCase());
      var W = 280, H = 70, lo = Math.min.apply(null, ys.concat([f - err])), hi = Math.max.apply(null, ys.concat([f + err])), X = function (i) { return 6 + (W - 12) * i / n; }, Y = function (v) { return H - 6 - (H - 12) * (v - lo) / ((hi - lo) || 1); };
      var sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sv.setAttribute('viewBox', '0 0 ' + W + ' ' + H); sv.setAttribute('class', 'dspark'); cc.appendChild(sv);
      sv.innerHTML = '<path class="ln" d="' + ys.map(function (v, i) { return (i ? 'L' : 'M') + X(i) + ',' + Y(v); }).join(' ') + '"/><line class="fit" x1="' + X(0) + '" y1="' + Y(a) + '" x2="' + X(n) + '" y2="' + Y(f) + '"/><rect class="err" x="' + (X(n) - 4) + '" y="' + Y(f + err) + '" width="8" height="' + Math.max(1, Y(f - err) - Y(f + err)) + '"/><circle class="fc" cx="' + X(n) + '" cy="' + Y(f) + '" r="4"/>';
      kv(cc, [['Forecast', fmt(f)], ['Typical miss so far', '± ' + fmt(err)], ['Per period', (b >= 0 ? '+' : '') + fmt(b)], ['Method', 'least squares on every period; no seasons, no causes']]);
    },
    top: function (c) { pickMarks(c, true); }, bottom: function (c) { pickMarks(c, false); },
    topf: function (c) {
      var m = (enc().y && field(enc().y).kind === 'measure') ? enc().y : (S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'measure'; })[0] || {}).field, g = {};
      (A.last().rows || S.D[st.ds]).forEach(function (r) { g[r[c.field]] = (g[r[c.field]] || 0) + (typeof r[m] === 'number' ? r[m] : 0); });
      var keep = Object.keys(g).sort(function (a, b) { return g[b] - g[a]; }).slice(0, 10), raw = {}; S.D[st.ds].forEach(function (r) { raw[String(r[c.field])] = r[c.field]; });
      A.push(); st.filters.push(['in', c.field, keep.map(function (k) { return raw[k]; })]); A.paint('Top 10 ' + fieldLabel(c.field) + ' by ' + field(m).label.toLowerCase());
    },
    ovtoggle: function (c) { var t = { tglabels: 'labels', tgavg: 'avg' }[c.bid] || c.t; if (ovOn(t)) { A.push(); ovSet(ovGet().filter(function (o) { return o.t !== t; })); A.toast('Took off the ' + FNAME[t]); } else addOv({ t: t }); },   /* quick bar toggles */
    sortcycle: function () { var o = ['big', 'small', 'name', 'namedesc'], n = o[(o.indexOf(st.sort || 'big') + 1) % o.length]; A.push(); st.sort = n; A.paint(sortSay(n)); },
    refavg: function () { addOv({ t: 'avg' }); }, refmed: function () { addOv({ t: 'med' }); }, band: function () { addOv({ t: 'band' }); },
    labels: function () { addOv({ t: 'labels' }); }, trend: function () { addOv({ t: 'trend' }); },
    clearov: function () { A.push(); ovSet([]); A.toast('Added lines and labels taken off'); },
    sortbig: function () { A.push(); st.sort = 'big'; A.paint('Biggest first'); }, sortsmall: function () { A.push(); st.sort = 'small'; A.paint('Smallest first'); }, sortname: function () { A.push(); st.sort = 'name'; A.paint('A to Z'); }, sortnamedesc: function () { A.push(); st.sort = 'namedesc'; A.paint('Z to A'); },
    sortbyf: function (c) { var f = c.field, cur = String(st.sort || '').split(':'), dir = cur[0] === 'by' && cur[1] === f ? (cur[2] === 'asc' ? 'desc' : 'asc') : (field(f).kind === 'measure' ? 'desc' : 'asc'); A.push(); st.sort = 'by:' + f + ':' + dir; A.paint(sortSay(st.sort)); },
    sortby: function () {   /* JD-VW06: the sort dialog: any field, either direction */
      var cur = String(st.sort || 'big'), by = cur.split(':'), cc = card('Sort the bars', 'Now: ' + sortSay(cur) + '. A measure orders the bars by its total per bar; any other field by its value.'), r = h('div', 'drow', null, cc), sel = h('select', 'sortf', null, r);
      [['__v', 'Value (' + fieldLabel(enc().y) + ')'], ['__n', 'Name (' + fieldLabel(enc().x) + ')']].concat(S.fieldsOf(st.ds).filter(function (f) { return f.field !== enc().x && f.field !== enc().y; }).map(function (f) { return [f.field, fieldLabel(f.field)]; })).forEach(function (p) { var o = h('option', null, p[1], sel); o.value = p[0]; });
      sel.value = by[0] === 'by' ? by[1] : /name/.test(cur) ? '__n' : '__v'; sel.setAttribute('aria-label', 'Sort by');
      var go = function (dir) { var f = sel.value, n = f === '__v' ? (dir === 'asc' ? 'small' : 'big') : f === '__n' ? (dir === 'asc' ? 'name' : 'namedesc') : 'by:' + f + ':' + dir; A.push(); st.sort = n; A.paint(sortSay(n)); };
      var ba = h('button', 'dchip sortasc', 'Ascending ↑', r), bd = h('button', 'dchip sortdesc', 'Descending ↓', r); ba.onclick = function () { go('asc'); }; bd.onclick = function () { go('desc'); }; setTimeout(function () { sel.focus(); }, 30);
    },
    play: function () { document.getElementById('play').click(); },
    copyrow: function (c) { var rows = rowsOf(c.info), cols = Object.keys(rows[0] || {}); copyText([cols.join(',')].concat(rows.map(function (r) { return cols.map(function (k) { var v = String(r[k]); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(','); })).join('\n'), rows.length + ' rows copied as CSV'); },
    copyf: function (c) { var f = field(c.field); copyText(fieldLabel(c.field) + ' (' + f.kind + (f.unit ? ', ' + f.unit : '') + '): ' + (f.about || '') + ' Source: ' + (f.source_field || c.field) + ' in ' + ds().credit + (f.synthetic === '1' ? '; synthetic' : ''), 'Copied what ' + fieldLabel(c.field) + ' means'); },
    svg: function () {
      var sv = document.getElementById('view').cloneNode(true); sv.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(sv)], { type: 'image/svg+xml' })); a.download = st.ds + '-' + st.viz + '.svg'; a.click(); A.toast('Saved as a picture');
    },
    clrshelf: function (c) { A.removeFrom(c.slot); },
    pageby: function (c) { A.setPages(c.field); }, pagesoff: function () { A.setPages(null); },
    mode: function () { A.act('mode'); },
    lnkflow: function (c) { var m = (S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'measure'; })[0] || {}).field; A.setViz('sankey', { from: c.link.a, to: c.link.b, y: m }, true); },
    lnkhow: function (c) { var cc = card(fieldLabel(c.link.a) + ' → ' + fieldLabel(c.link.b), 'How the suite knows'); h('p', null, c.link.how.charAt(0).toUpperCase() + c.link.how.slice(1) + '. ' + c.link.n + ' values of ' + fieldLabel(c.link.b).toLowerCase() + ' sit inside ' + fieldLabel(c.link.a).toLowerCase() + '.', cc); next(cc, [['Show it as a flow', function () { DO.lnkflow(c); }]]); },
    lnkdrill: function (c) { var m = (S.fieldsOf(st.ds).filter(function (f) { return f.kind === 'measure'; })[0] || {}).field; A.setViz('bar', { x: c.link.a, y: m }, true); A.toast('Click a bar, then Break it down: the next level is ' + fieldLabel(c.link.b)); },
    fnvar: function (c) {   /* turn a function's variable: the same function, drawn again with the new value */
      var d = /\{k([+-]\d)\}/.exec(O.X.one('behavior:' + c.bid, 'label'));
      var k = c.fn.k + +d[1]; if (c.fn.t === 'smooth') DO.movavg({ k: k }); if (c.fn.t === 'cluster') DO.cluster({ k: k });
    },
    fnoff: function (c) { A.push(); ovSet(ovGet().filter(function (o) { return o.t !== c.fn.t; })); A.toast('Took off the ' + (FNAME[c.fn.t] || c.fn.t)); },
    gkeys: function (c) { var C = cust(), fs = groupFields(c.group).slice(0, 9); Object.keys(C.keys).forEach(function (k) { if (/^[1-9]$/.test(k)) delete C.keys[k]; }); fs.forEach(function (f, i) { C.keys[String(i + 1)] = f; }); F.save(C); A.paint(c.group + ' is a keyboard: ' + fs.map(function (f, i) { return (i + 1) + ' ' + fieldLabel(f); }).join(', ')); },
    gput: function (c) { groupFields(c.group).forEach(function (f) { if (slotsFor(f).length) DO.puton({ field: f }); }); },
    gtable: function (c) { var e = {}, fs = groupFields(c.group); e.x = fs.filter(function (f) { return field(f).kind !== 'measure'; })[0]; A.setViz('table', e, true); A.toast('Table of ' + c.group + ': ' + fs.map(fieldLabel).join(', ')); },
    gungroup: function (c) { var C = cust(); groupFields(c.group).forEach(function (f) { delete C.folders[f]; }); F.save(C); A.paint(c.group + ' ungrouped'); },

    /* ---- edit mode: the person arranges the suite itself (this browser only) ---- */
    rename: function (c) { askText('Rename ' + field(c.field).label, 'Your name for it here. The source name stays in its lineage.', cust().names[c.field] || field(c.field).label, function (t) { var C = cust(); if (t && t !== field(c.field).label) C.names[c.field] = t; else delete C.names[c.field]; F.save(C); A.paint('Renamed'); }); },
    folder: function (c) {
      var C = cust(), have = Object.keys(C.folders).map(function (k) { return C.folders[k]; }).filter(function (v, i, a) { return a.indexOf(v) === i; });
      var cc = askText('Put ' + fieldLabel(c.field) + ' in a folder', 'Folders sit at the top of the Fields pane. Leave it empty to take it out of its folder.', C.folders[c.field] || '', function (t) { var C2 = cust(); if (t) C2.folders[c.field] = t; else delete C2.folders[c.field]; F.save(C2); A.paint(t ? 'In ' + t : 'Out of its folder'); });
      if (have.length) next(cc, have.map(function (g) { return [g, function () { var C2 = cust(); C2.folders[c.field] = g; F.save(C2); A.paint('In ' + g); }]; }));
    },
    pinf: function (c) { var C = cust(); C.top.push(c.field); F.save(C); A.paint('Pinned to the top'); },
    unpinf: function (c) { var C = cust(); C.top = C.top.filter(function (x) { return x !== c.field; }); F.save(C); A.paint('Unpinned'); },
    hidef: function (c) { var C = cust(); C.hidden.push(c.field); F.save(C); A.paint(fieldLabel(c.field) + ' hidden while you use the suite'); },
    showf: function (c) { var C = cust(); C.hidden = C.hidden.filter(function (x) { return x !== c.field; }); F.save(C); A.paint('Shown again'); },
    keyf: function (c) {
      var cc = card('Give ' + fieldLabel(c.field) + ' a key', 'Press a letter or a number. While using the suite, that key puts ' + fieldLabel(c.field) + ' on the view.');
      var bx = h('div', 'dkeycap', 'press a key', cc); bx.tabIndex = 0; setTimeout(function () { bx.focus(); }, 50); watchBack(cc, ret && ret.el, ret && ret.pane);
      var cx = h('button', 'dchip', 'Cancel', cc); cx.type = 'button'; cx.onclick = function () { cc.remove(); };   /* reviewers 12-28: a way out that Tab reaches */
      bx.addEventListener('keydown', function (e) {
        if (e.key === 'Tab' || e.key === 'Escape') return;   /* Tab moves on, Escape reaches the card (it cancels a one-step edit) */
        var k = e.key.toLowerCase(); if (e.ctrlKey || e.metaKey || e.altKey || !/^[a-z0-9]$/.test(k)) return;   /* only assignment keys are captured */
        e.preventDefault(); e.stopPropagation();
        if ('dvge'.indexOf(k) >= 0) { bx.textContent = k.toUpperCase() + ' is the suite’s own key; try another'; return; }
        var C = cust(); Object.keys(C.keys).forEach(function (x) { if (C.keys[x] === c.field) delete C.keys[x]; }); var was = C.keys[k]; C.keys[k] = c.field; F.save(C);
        bx.textContent = k.toUpperCase(); A.paint(k.toUpperCase() + ' now puts ' + fieldLabel(c.field) + ' on the view' + (was ? ' (it was ' + fieldLabel(was) + ')' : ''));
        setTimeout(function () { if (cc.isConnected) cc.remove(); }, 900);   /* done: the card closes, so a one-step edit hands Using back */
      });
      cc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !e.defaultPrevented && cc.isConnected) { e.stopPropagation(); cc.remove(); } });
    },
    unkeyf: function (c) { var C = cust(); Object.keys(C.keys).forEach(function (x) { if (C.keys[x] === c.field) delete C.keys[x]; }); F.save(C); A.paint('Key taken away'); },
    resetf: function (c) { var C = cust(); delete C.names[c.field]; delete C.folders[c.field]; C.top = C.top.filter(function (x) { return x !== c.field; }); C.hidden = C.hidden.filter(function (x) { return x !== c.field; }); Object.keys(C.keys).forEach(function (x) { if (C.keys[x] === c.field) delete C.keys[x]; }); F.save(C); A.paint('Back to how it came'); },
    retitle: function () { var C = cust(); C.titles = C.titles || {}; askText('Rename this view’s title', 'Your own question at the top. Empty puts the view’s own question back.', C.titles[st.viz] || viz().question, function (t) { var C2 = cust(); C2.titles = C2.titles || {}; if (t && t !== viz().question) C2.titles[st.viz] = t; else delete C2.titles[st.viz]; F.save(C2); A.paint('Title changed'); }); },
    nubsc: function () {
      var cc = card('What the nubs show', 'Shape and colour are two separate clues. Pick which one shows the kind of field and which shows where its values come from.'), g = h('div', 'dnubs', null, cc);
      var ks = S.fieldsOf(st.ds).filter(function (f, i, a) { return a.map(function (x) { return x.kind + x.synthetic; }).indexOf(f.kind + f.synthetic) === i; });
      R.nubs.forEach(function (n) {
        var b = h('button', 'dnub' + (F.scheme().scheme === n.scheme ? ' on' : ''), null, g); h('b', null, n.label, b);
        var cur = null; try { cur = localStorage.getItem('suite.nubs'); localStorage.setItem('suite.nubs', n.scheme); } catch (e) {} var row = h('span', 'samples', null, b); ks.forEach(function (f) { var x = F.nub(f); if (x) { var w = h('span', null, null, row); w.appendChild(x); h('small', null, f.kind + (f.synthetic === '1' ? ', synthetic' : ''), w); } }); try { if (cur) localStorage.setItem('suite.nubs', cur); else localStorage.removeItem('suite.nubs'); } catch (e) {}
        h('small', null, n.why, b); b.onclick = function () { F.setScheme(n.scheme); A.buildMenu(); A.paint(n.label); DO.nubsc(); };
      });
    },
    keys: function () { var C = cust(), cc = card('Your keys', 'Press one while using the suite to put its field on the view.'); kv(cc, Object.keys(C.keys).sort().map(function (k) { return [k.toUpperCase(), fieldLabel(C.keys[k])]; })); },
    unhideall: function () { var C = cust(); C.hidden = []; F.save(C); A.paint('Every field shown again'); },
    resetall: function () { F.save({ names: {}, folders: {}, hidden: [], keys: {}, top: [], titles: {} }); A.paint('Every edit in this dataset undone'); },
    menuhide: function (c) { if (c.menu === 'Reset') return A.toast('Reset stays: it is the anchor (Ctrl+0 works anyway)'); var M = menuCustom(); M.hidden.push(c.menu); store.set('suite.menucustom', M); A.buildMenu(); A.toast(c.menu + ' hidden from the menu; Show every hidden menu again brings it back'); },
    menuleft: function (c) { var M = menuCustom(), all = R.menu.map(function (m) { return m.menu; }).filter(function (v, i, a) { return a.indexOf(v) === i; }), ord = M.order.length ? M.order.concat(all.filter(function (g) { return M.order.indexOf(g) < 0; })) : all, i = ord.indexOf(c.menu); if (i > 0) { ord.splice(i, 1); ord.splice(i - 1, 0, c.menu); } M.order = ord; store.set('suite.menucustom', M); A.buildMenu(); },
    menushow: function () { var M = menuCustom(); M.hidden = []; store.set('suite.menucustom', M); A.buildMenu(); A.toast('Every menu shown again'); }
  };
  function pickMarks(c, big) {
    var ms = marks().filter(function (n) { return n.__info.filt; }).sort(function (a, b) { return big ? b.__info.v - a.__info.v : a.__info.v - b.__info.v; }).slice(0, 10); if (!ms.length) return A.toast('Nothing to pick on this view');
    var f = ms[0].__info.filt[0]; A.push(); st.filters.push(['in', f, ms.map(function (n) { return n.__info.filt[1]; })]); A.paint((big ? 'Top' : 'Bottom') + ' 10 by ' + field(ms[0].__info.m || enc().y).label.toLowerCase());
  }
  /* Codex 12-29: focus goes back where the person was after a card, a key card or the palette closes; a re-drawn pane gets the same field's visible twin */
  function paneOf(el) { var p = el && el.closest && el.closest('[id^="pane-"]'); return p ? p.id : ''; }
  function refocus(el, pane, again) {
    if (!el) return; if (!again) setTimeout(function () { var a = document.activeElement; if (!a || a === document.body) refocus(el, pane, true); }, 160);   /* a late repaint can take the focused row away: look once more */ var vis = function (x) { return x && x.isConnected && x.getClientRects().length; };
    pane = pane || paneOf(el); if (!vis(el) && pane && pane !== 'pane-detail' && !vis(document.getElementById(pane)) && document.querySelector('#tabs [data-t="' + pane.slice(5) + '"]')) A.setTab(pane.slice(5));   /* the pane it sat in comes back */
    var f = el.dataset && el.dataset.field, t = vis(el) ? el : f ? [].slice.call(document.querySelectorAll((pane ? '#' + pane + ' ' : '') + '[data-field="' + f + '"]')).filter(function (x) { return vis(x) && x.tabIndex >= 0 && !x.closest('.ctx, .palette'); })[0] : null;
    if (!t) t = document.getElementById('view'); if (t) { if (t.tabIndex < 0 && !/^(BUTTON|INPUT|A|SELECT|TEXTAREA)$/.test(t.tagName)) t.tabIndex = -1; t.focus(); }
  }
  function watchBack(cc, back, pane0) { if (!back) return; var pane = pane0 || paneOf(back), host = cc.parentNode; if (!host) return; var ob = new MutationObserver(function () { if (!cc.isConnected) { ob.disconnect(); setTimeout(function () { var a = document.activeElement; if (!a || a === document.body || !a.isConnected || (pane && paneOf(a) !== pane)) refocus(back, pane); }, 0); } }); ob.observe(host, { childList: true }); }
  function askText(title, sub, val, done) {
    var cc = card(title, sub), inp = h('input', 'dinput', null, cc); inp.value = val || ''; setTimeout(function () { inp.focus(); inp.select(); }, 50);
    var b = h('button', 'dchip', 'Save', cc); b.onclick = function () { done(inp.value.trim()); };
    inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') done(inp.value.trim()); if (e.key !== 'Escape') e.stopPropagation(); }); watchBack(cc, ret && ret.el, ret && ret.pane); return cc;   /* Escape reaches the card, which cancels a one-step edit */
  }
  function addOv(o) { A.push(); ovSet(ovGet().filter(function (x) { return x.t !== o.t; }).concat([o])); A.toast({ avg: 'Average line added', med: 'Median line added', band: 'Middle half shaded', labels: 'Values written on the marks', trend: 'Trend line added' }[o.t] || 'Added'); }
  var lastOv = {};   /* what the last paintOv worked out (cluster sizes, smoothed values), for the toasts */
  function drawOv() { lastOv = paintOv(document.getElementById('view'), ovGet()); }
  /* draw a sheet's overlays onto any svg that holds its marks: the main view, a dashboard tile, a slide (dash.js drawSheet, dashplus.js slideSvg). Redrawing is safe: the old layer goes first. */
  var CLCOL = ['#E69F00', '#56B4E9', '#CC79A7', '#009E73', '#D55E00', '#F0E442'];   /* the same six as .cl0 to .cl5 in suite.css */
  function clusterLegend(sv, ns) {   /* R8-03: with clusters on, the dots are coloured by cluster, so the legend row says Cluster 1..k (on screen, in tiles, Present and every export) */
    var old = sv.querySelector('g.legend:not(.seqleg)'), svgNS = 'http://www.w3.org/2000/svg', x = 0, y = 0, host = sv;
    if (old) { var t0 = old.querySelector('text'); x = t0 ? +t0.getAttribute('x') - 14 : 0; y = t0 ? +t0.getAttribute('y') : 0; host = old.parentNode; old.remove(); } else return;
    var lg = document.createElementNS(svgNS, 'g'); lg.setAttribute('class', 'legend clusterleg'); host.appendChild(lg); var cx = x + 5;
    ns.forEach(function (n, k) {
      var it = document.createElementNS(svgNS, 'g'); it.setAttribute('class', 'legit'); it.setAttribute('data-cluster', String(k + 1)); lg.appendChild(it);
      var d = document.createElementNS(svgNS, 'circle'); d.setAttribute('cx', cx); d.setAttribute('cy', y - 4); d.setAttribute('r', 5); d.setAttribute('fill', CLCOL[k % 6]); it.appendChild(d);
      var t = document.createElementNS(svgNS, 'text'); t.setAttribute('x', cx + 9); t.setAttribute('y', y); t.textContent = 'Cluster ' + (k + 1) + ' · ' + n; it.appendChild(t);
      var w = 60; try { w = t.getBBox().width; } catch (e) { w = t.textContent.length * 7; } cx += 24 + w;
    });
  }
  function paintOv(sv, list) {
    var old = sv.querySelector('g.ov'), info = {}; if (old) old.remove();
    [].slice.call(sv.querySelectorAll('.mk')).forEach(function (n) { if (n.classList) n.classList.remove('cl0', 'cl1', 'cl2', 'cl3', 'cl4', 'cl5'); });
    if (!list || !list.length) return info;
    var g = document.createElementNS('http://www.w3.org/2000/svg', 'g'); g.setAttribute('class', 'ov'); sv.appendChild(g);
    var ms = marks(sv), vs = ms.map(function (n) { return n.__info.v; }).sort(function (a, b) { return a - b; }), ax = axis(sv), W = sv.viewBox.baseVal.width || 800;
    var q = function (p) { return vs[Math.min(vs.length - 1, Math.floor(p * vs.length))]; }, mean = vs.reduce(function (a, b) { return a + b; }, 0) / (vs.length || 1);
    var x0m = Math.max(0, Math.min.apply(null, ms.map(function (n) { return n.getBBox().x; }).concat([60])) - 6);   /* lines start at the plot's left edge, not over the axis labels */
    function add(n, a, t) { var e = document.createElementNS('http://www.w3.org/2000/svg', n); for (var k in a) e.setAttribute(k, a[k]); if (t) e.textContent = t; g.appendChild(e); return e; }
    list.forEach(function (o) {
      if ((o.t === 'avg' || o.t === 'med') && ax) { var v = o.t === 'avg' ? mean : sortedMedian(vs), y = ax(v); add('line', { x1: x0m, x2: W - 20, y1: y, y2: y, class: 'ovline' }); add('text', { x: W - 22, y: y - 5, 'text-anchor': 'end', class: 'ovlab' }, (o.t === 'avg' ? 'average ' : 'median ') + fmt(v)); }
      if (o.t === 'band' && ax) { var y1 = ax(q(.75)), y0 = ax(q(.25)); add('rect', { x: x0m, width: W - 20 - x0m, y: Math.min(y0, y1), height: Math.abs(y0 - y1), class: 'ovband' }); add('text', { x: W - 22, y: Math.min(y0, y1) - 4, 'text-anchor': 'end', class: 'ovlab' }, 'middle half ' + fmt(q(.25)) + ' to ' + fmt(q(.75))); }
      if (o.t === 'labels') {
        var boxes = [];   /* a value that would sit on its neighbour's is left out (the mark still has it in its tooltip), so a crowded slide stays readable */
        ms.filter(function (n) { return n.tagName.toLowerCase() !== 'path'; }).slice(0, 80).forEach(function (n) {
          var bb = n.getBBox(), t = add('text', { x: bb.x + bb.width / 2, y: bb.y - 3, 'text-anchor': 'middle', class: 'ovval' }, fmt(n.__info.v)), tb; try { tb = t.getBBox(); } catch (e) { return; }
          if (boxes.some(function (b) { return tb.x < b.x + b.width && b.x < tb.x + tb.width && tb.y < b.y + b.height && b.y < tb.y + tb.height; })) t.remove(); else boxes.push(tb);
        });
        /* R7-05: lines are paths: each line's points are labelled, its last point first, then the others from the right, and a label that would
           sit on another label, a line's name or the plot's edge is left out (collision avoidance), on the view, tiles and exports alike */
        var lines = ms.filter(function (n) { return n.tagName.toLowerCase() === 'path' && n.__info.pts && n.__info.pts.length; });
        if (lines.length) {
          var taken = [].slice.call(sv.querySelectorAll('text')).filter(function (t) { return !g.contains(t) && t.textContent.trim(); }).map(function (t) { try { return t.getBBox(); } catch (e) { return null; } }).filter(Boolean);
          var hit = function (tb) { return taken.some(function (b) { return tb.x < b.x + b.width && b.x < tb.x + tb.width && tb.y < b.y + b.height && b.y < tb.y + tb.height; }) || tb.x < 0 || tb.y < 0 || tb.x + tb.width > W; };
          var order = []; lines.forEach(function (n) { var P = n.__info.pts; order.push([n, P[P.length - 1]]); }); var most = Math.max.apply(null, lines.map(function (n) { return n.__info.pts.length; }));
          for (var pi = 2; pi <= most; pi++) lines.forEach(function (n) { var P = n.__info.pts; if (P.length - pi >= 0) order.push([n, P[P.length - pi]]); });
          var put = 0; order.forEach(function (q) {
            if (put >= 80) return; var pt = q[1], t = add('text', { x: pt.x, y: pt.y - 8, 'text-anchor': 'middle', class: 'ovval' }, fmt(pt.v)), tb; try { tb = t.getBBox(); } catch (e) { return; }
            /* above, below, then ending just left of the point above or below (a line's own name sits to its right) */
            [[pt.x, pt.y + 18, 'middle'], [pt.x - 4, pt.y - 8, 'end'], [pt.x - 4, pt.y + 18, 'end']].some(function (alt) { if (!hit(tb)) return true; t.setAttribute('x', alt[0]); t.setAttribute('y', alt[1]); t.setAttribute('text-anchor', alt[2]); try { tb = t.getBBox(); } catch (e) { } return false; });
            if (hit(tb)) t.remove(); else { taken.push(tb); put++; }
          });
        }
      }
      if (o.t === 'trend') {
        var P = ms.filter(function (n) { return n.tagName.toLowerCase() === 'circle'; }).map(function (n) { return [+n.getAttribute('cx'), +n.getAttribute('cy')]; }); if (P.length < 3) return;
        var k = P.length, mx = 0, my = 0; P.forEach(function (p) { mx += p[0] / k; my += p[1] / k; }); var sxx = 0, sxy = 0, syy = 0; P.forEach(function (p) { sxx += (p[0] - mx) * (p[0] - mx); sxy += (p[0] - mx) * (p[1] - my); syy += (p[1] - my) * (p[1] - my); });
        var b = sxy / (sxx || 1), x0 = Math.min.apply(null, P.map(function (p) { return p[0]; })), x1 = Math.max.apply(null, P.map(function (p) { return p[0]; })), r2 = sxy * sxy / ((sxx * syy) || 1);
        add('line', { x1: x0, x2: x1, y1: my + b * (x0 - mx), y2: my + b * (x1 - mx), class: 'ovtrend' }); add('text', { x: x1, y: my + b * (x1 - mx) - 6, 'text-anchor': 'end', class: 'ovlab' }, 'trend · fits ' + Math.round(100 * r2) + '% of the spread');
      }
      if (o.t === 'smooth' && ax) {   /* the moving average of the marks left to right, worked out here from this svg's own marks */
        var K = o.k || 3, hw = (K - 1) / 2, nodes = inOrder(sv), sv2 = nodes.map(function (n) { return n.__info.v; }), sm = sv2.map(function (v, i) { var w = sv2.slice(Math.max(0, i - hw), i + hw + 1); return w.reduce(function (a, b) { return a + b; }, 0) / w.length; });
        add('path', { d: nodes.map(function (n, i) { var bb = n.getBBox(); return (i ? 'L' : 'M') + (bb.x + bb.width / 2) + ',' + ax(sm[i]); }).join(' '), class: 'ovsmooth' }); info.smooth = { nodes: nodes, sm: sm };
      }
      if (o.t === 'cluster') {   /* k-means on the dots' positions, started from evenly spaced dots left to right, so the same picture always gives the same groups */
        var K2 = o.k || 3, dots = ms.filter(function (n) { return n.tagName.toLowerCase() === 'circle'; }); if (dots.length < 6) return;
        var P2 = dots.map(function (n) { return [+n.getAttribute('cx'), +n.getAttribute('cy')]; }), sx = P2.slice().sort(function (a, b) { return a[0] - b[0]; }), C = [], lab = [];
        for (var qq = 0; qq < K2; qq++) C.push(sx[Math.round(qq * (sx.length - 1) / (K2 - 1))].slice());
        for (var it = 0; it < 12; it++) {
          lab = P2.map(function (p) { var bi = 0, bd = 1e18; C.forEach(function (c2, kk) { var d = (p[0] - c2[0]) * (p[0] - c2[0]) + (p[1] - c2[1]) * (p[1] - c2[1]); if (d < bd) { bd = d; bi = kk; } }); return bi; });
          C = C.map(function (c2, kk) { var m = P2.filter(function (p, i) { return lab[i] === kk; }); return m.length ? [m.reduce(function (a, p) { return a + p[0]; }, 0) / m.length, m.reduce(function (a, p) { return a + p[1]; }, 0) / m.length] : c2; });
        }
        var ns = C.map(function (c2, kk) { return lab.filter(function (l) { return l === kk; }).length; }); info.cluster = { n: ns };
        dots.forEach(function (n, i) { n.classList.add('cl' + (lab[i] % 6)); if (n.__info) n.__info.cluster = lab[i] + 1; });
        clusterLegend(sv, ns);   /* R8-03: the legend follows what colours the dots now */
        C.forEach(function (cq, kk) { add('circle', { cx: cq[0], cy: cq[1], r: 9, class: 'ovcent cl' + (kk % 6) }); add('text', { x: cq[0] + 12, y: cq[1] + 4, class: 'ovlab' }, 'group ' + (kk + 1) + ' · ' + ns[kk]); });
      }
    });
    return info;
  }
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
  var lastDs = null;
  function afterPaint() { if (lastDs && lastDs !== st.ds && st.ext) st.ext.drill = []; lastDs = st.ds; paintLit(); drawNotes(); if (st.ext && st.ext.ov && st.ext.ov.viz !== st.viz) delete st.ext.ov; drawOv(); }
  /* ---- the hover card (Use mode): the value, where it stands, what it means, where it comes from, its own little line
     over time, and the likeliest next step, so hovering already answers the first questions (Will, 2026-12-16) ---- */
  function tip(info, node) {
    var d = document.createElement('div'); d.className = 'tipcard';
    h('b', null, (window.SUITE_VIEWS && SUITE_VIEWS.tipText(info)) || info.say, d);   /* VW08: the person's own tooltip text (views.js) */
    if (st.mode === 'edit') { h('small', null, 'Editing: right-click for the view’s own settings', d); return d; }
    var m = info.m || enc().y, f = m ? field(m) : null;
    if (typeof info.v === 'number' && (!node || !node.closest || node.closest('#view'))) {   /* rank is among the marks of the sheet you edit */
      var vs = marks().map(function (n) { return n.__info.v; }), tot = vs.reduce(function (a, b) { return a + b; }, 0), rk = vs.filter(function (v) { return v > info.v; }).length + 1;
      h('div', 'tstat', 'Rank ' + rk + ' of ' + vs.length + (tot && f && S.additive(st.ds, f.field) ? ' · ' + (100 * info.v / tot).toFixed(1) + '% of all' : ''), d);
    }
    if (f && f.label) { var mm = h('div', 'tmeta', null, d); h('span', null, f.label + (f.unit ? ' (' + f.unit + ')' : '') + ': ' + aggWord(f.field), mm); if (f.about) h('small', null, f.about, mm); h('small', f.synthetic === '1' ? 'syn' : 'obs', (f.synthetic === '1' ? 'synthetic, seeded values · ' : 'observed · ') + 'from ' + (f.source_field || m), mm); }
    var tf = timeField();
    if (tf && info.filt && m && field(m).kind === 'measure') {
      var base = S.D[st.ds].filter(function (r) { return r[info.filt[0]] === info.filt[1]; }), ts = S.times(S.D[st.ds], tf.field);
      if (ts.length > 2 && ts.length < 400) {
        var ys = ts.map(function (t) { return aggOf(base.filter(function (r) { return r[tf.field] === t; }), m); }), lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys), W = 180, H = 30, yr = A.last().year;
        var sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sv.setAttribute('viewBox', '0 0 ' + W + ' ' + H); sv.setAttribute('class', 'tspark'); d.appendChild(sv);
        var X = function (i) { return 2 + (W - 4) * i / (ys.length - 1); }, Y = function (v) { return H - 3 - (H - 6) * (v - lo) / ((hi - lo) || 1); }, at = ts.indexOf(yr);
        sv.innerHTML = '<path d="' + ys.map(function (v, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1); }).join(' ') + '"/>' + (at >= 0 ? '<circle cx="' + X(at) + '" cy="' + Y(ys[at]) + '" r="2.6"/>' : '');
        h('small', 'tcap', info.filt[1] + ', ' + ts[0] + ' to ' + ts[ts.length - 1] + (at >= 0 ? ' · dot: ' + yr : ''), d);
      }
    }
    point('mark', { info: info, node: node }); var its = items('mark', { info: info, node: node }).sort(function (a, b) { return b.score - a.score; });
    if (its.length) h('small', 'tnext', 'Click for ' + its.length + ' options · likely: ' + its.slice(0, 2).map(function (i) { return i.label; }).join(', '), d);
    return d;
  }
  /* ---- the / palette: the same universal list for whatever you last pointed at, typed instead of clicked ---- */
  var here = { on: 'canvas', c: {} };
  function point(on, c) { var zf = c._home === undefined ? zoneAt(c._el || overEl || document.activeElement) : null;   /* callers pass _el (the row or chip) on hover and on focus */
    here = { on: on, c: zf ? Object.assign({}, c, { _home: zf[0].id, _zone: c._zone || zf[0].id }) : c }; }
  function palette() {
    var wasOpen = !!(menu && lastMenu), ae0 = document.activeElement, backPane = wasOpen ? lastMenu.pane : '', back = wasOpen ? lastMenu.opener : (ae0 && ae0 !== document.body && !(ae0.closest && ae0.closest('.ctx, .palette')) ? ae0 : null);
    ret = { el: back, pane: backPane || paneOf(back) };
    close(); var old = document.getElementById('palette'); if (old) old.remove();
    if (wasOpen) here = { on: lastMenu.on, c: lastMenu.c };   /* an open menu (a lens peek too) is what / is about */
    else { var fe = document.activeElement; if (fe && fe.dataset && fe.dataset.field && fe.matches(':focus-visible') && (!here.c || here.c.field !== fe.dataset.field)) point('field', { field: fe.dataset.field, _el: fe }); }   /* keyboard focus beats a stale hover */
    var on = st.mode === 'edit' && here.on === 'mark' && !here.c.piece ? 'canvas' : here.on, its = items(on, here.c, true), grey = its.grey || [];
    var ranked = its.slice().sort(function (a, b) { return (a.zfold ? 1 : 0) - (b.zfold ? 1 : 0) || b.score - a.score || a.order - b.order; });   /* what the zone folds goes last */
    var pv = h('div', 'palette', null, document.body); pv.id = 'palette'; pv.setAttribute('role', 'dialog'); pv.setAttribute('aria-label', 'Everything you can do here');
    var who = on === 'mark' ? here.c.info.say : on === 'field' ? fieldLabel(here.c.field) : on === 'shelf' ? 'the ' + here.c.slot + ' shelf' : 'the view';
    h('div', 'ptitle', 'Everything you can do with ' + who + ' · the same list as right-click, ranked the same way' + (ZBY[here.c._zone] ? ', as seen from the ' + ZBY[here.c._zone].label + ' zone' : ''), pv);
    var inp = h('input', 'pinput', null, pv); inp.placeholder = 'Type to find an action'; var ul = h('div', 'plist', null, pv);
    function draw() {
      var q = inp.value.toLowerCase(), m = function (i) { return !q || (i.label + ' ' + i.group + ' ' + (i.about || '')).toLowerCase().indexOf(q) >= 0; };
      ul.innerHTML = ''; ranked.filter(m).forEach(function (it, k) { var b = btn(ul, it, k < 3 && !q ? 'big' : ''); h('small', 'pg', it.group, b); b.addEventListener('click', function () { pv.remove(); }); });
      grey.filter(m).forEach(function (it) { greyBtn(ul, it); });
    }
    draw(); inp.oninput = draw; setTimeout(function () { inp.focus(); }, 20);
    pv.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { pv.remove(); refocus(back, backPane || paneOf(back)); }
      if (e.key === 'Enter') { var f = ul.querySelector('.citem:not([disabled])'); if (f && document.activeElement === inp) f.click(); }
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); var bs = [].slice.call(ul.querySelectorAll('.citem:not([disabled])')), i = bs.indexOf(document.activeElement); var nx = bs[e.key === 'ArrowDown' ? i + 1 : i - 1]; if (nx) nx.focus(); else inp.focus(); }
      e.stopPropagation();
    });
    A.blip('open');
  }
  window.SUITE_ACTIONS = { session: function () { return SESSION; }, zones: { list: ZONES, by: ZBY, at: zoneAt, cues: CUES, cue: zcue, setCue: function (q) { ZQ = null; store.set('suite.zonecue', q); } }, card: card, next: next, kv: kv, askText: askText, rowsOf: rowsOf, marks: marks, nameOf: nameOf, nextDim: nextDim, fill: fill, fieldLabel: fieldLabel, open: open, point: point, palette: palette, close: close, afterPaint: afterPaint, DO: DO, WHEN: WHEN, tip: tip, items: items, split: split, score: score, ovOn: ovOn, fills: fills, paintOv: paintOv };
  if (window.SUITE_SEM) SUITE_SEM.attach(window.SUITE_ACTIONS, { card: card, next: next, kv: kv });   /* the semantic layer's handlers and tests join the one list */
  afterPaint();
})();
