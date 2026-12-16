/* Fields that describe themselves (Will, 2026-12-16: "that original better-than-Tableau UX with the little graphs on the
   UX elements was excellent; don't lose track of it"). Every field chip carries a little graph of its own values, and a
   nub shaped like the shelves it fits (rows/nubs.csv, rows/nub_marks.csv: shape and colour are two separate clues, and
   the person picks which is which). Shelves show the sockets they take. Edit mode's changes (names, folders, hidden
   fields, keys) live here too, in this browser only. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, NS = 'http://www.w3.org/2000/svg';
  var store = { get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  var SH = (window.SnapKit && SnapKit.shapes) || { round: function (x) { return 'M' + x + ',0 V3 Q' + x + ',8 ' + (x + 5) + ',8 H' + (x + 9) + ' Q' + (x + 14) + ',8 ' + (x + 14) + ',3 V0'; } };
  function svg(w, hh, cls) { var s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 ' + w + ' ' + hh); s.setAttribute('width', w); s.setAttribute('height', hh); s.setAttribute('class', cls); s.setAttribute('aria-hidden', 'true'); return s; }
  function el(n, a, p) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }

  /* ---- nubs ---- */
  function scheme() { var s = localStorage.getItem('suite.nubs'); return R.nubs.filter(function (r) { return r.scheme === s; })[0] || R.nubs.filter(function (r) { return r.default === '1'; })[0]; }
  function mark(by, v) { return R.nub_marks.filter(function (m) { return m.by === by && m.value === v; })[0] || R.nub_marks.filter(function (m) { return m.by === 'none'; })[0]; }
  function nubLook(f) {
    var sc = scheme(), val = function (by) { return by === 'kind' ? f.kind : by === 'origin' ? (f.synthetic === '1' ? 'synthetic' : 'observed') : ''; };
    var sh = mark(sc.shape_by, val(sc.shape_by)), co = sc.colour_by === 'none' ? null : mark(sc.colour_by, val(sc.colour_by));
    return { shape: sh.shape, colour: co ? co.colour : null, off: sc.shape_by === 'none', says: [sh.says, co && co !== sh ? co.says : ''].filter(Boolean).join('; ') };
  }
  function nub(f, socket) {   /* a tab under a chip; a socket (outline) on a shelf */
    var L = nubLook(f); if (L.off) return null;
    var s = svg(16, 10, 'nub' + (socket ? ' sock' : '')), p = el('path', { d: (SH[L.shape] || SH.round)(1) }, s);
    if (L.colour) p.style.setProperty('--tc', L.colour);
    var t = el('title', {}, s); t.textContent = f.label + ': ' + L.says; return s;
  }
  function decorate(chip, f) {
    var n = nub(f); if (n) chip.appendChild(n);
    chip.insertBefore(mini(f), chip.querySelector('.about'));
  }
  function sockets(shelf, kinds) {   /* the shapes a shelf takes, one socket per distinct shape */
    var seen = {}, w = document.createElement('span'); w.className = 'socks';
    kinds.forEach(function (k) { var L = nubLook({ kind: k, synthetic: '0', label: k }); if (L.off) return; var key = L.shape + (L.colour || ''); if (seen[key]) return; seen[key] = 1; var n = nub({ kind: k, synthetic: '0', label: 'Takes a ' + k }, true); if (n) w.appendChild(n); });
    if (w.childNodes.length) shelf.insertBefore(w, shelf.firstChild.nextSibling);
  }

  /* ---- the little graph on each field: spread for a measure, top values for a dimension, a line over time ---- */
  var cache = {};
  function mini(f) {
    var key = S.R.datasets.length + ':' + f.dataset + ':' + f.field, ds = f.dataset, rows = S.D[ds], W = 64, H = 18;
    var s = svg(W, H, 'mini'), d = cache[key];
    if (!d) {
      var vals = rows.map(function (r) { return r[f.field]; });
      if (f.kind === 'measure' || f.kind === 'geo') {
        var ns = vals.filter(function (v) { return typeof v === 'number'; }).sort(function (a, b) { return a - b; });
        var med = ns[Math.floor(ns.length / 2)], lg = ns[0] > 0 && ns[ns.length - 1] / (med || 1) > 20, tf = lg ? Math.log : function (v) { return v; };   /* long-tailed and positive: bin on a log scale so the shape shows */
        var lo = tf(ns[Math.floor(ns.length * .01)] || 0), hi = tf(ns[Math.ceil(ns.length * .99) - 1] || 1), bins = new Array(16).fill(0);
        ns.forEach(function (v) { var i = Math.floor(16 * (tf(v) - lo) / ((hi - lo) || 1)); bins[Math.max(0, Math.min(15, i))]++; });
        d = { kind: 'hist', bins: bins, tip: 'Spread' + (lg ? ' (log scale)' : '') + ': ' + S.fmt(ns[0]) + ' to ' + S.fmt(ns[ns.length - 1]) + ', middle ' + S.fmt(med) };
      } else if (f.kind === 'time') {
        var ts = S.times(rows, f.field), cnt = {}; rows.forEach(function (r) { cnt[r[f.field]] = (cnt[r[f.field]] || 0) + 1; });
        var m = S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; })[0], sum = {};
        if (m) rows.forEach(function (r) { if (typeof r[m.field] === 'number') sum[r[f.field]] = (sum[r[f.field]] || 0) + r[m.field]; });
        d = { kind: 'line', pts: ts.map(function (t) { return m ? sum[t] || 0 : cnt[t]; }), tip: ts.length + ' periods, ' + ts[0] + ' to ' + ts[ts.length - 1] + (m ? '; the line is ' + m.label.toLowerCase() : '') };
      } else {
        var c = {}; vals.forEach(function (v) { c[v] = (c[v] || 0) + 1; }); var ks = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; });
        d = { kind: 'top', bars: ks.slice(0, 6).map(function (k) { return c[k]; }), tip: ks.length + ' values; most common ' + ks.slice(0, 3).join(', ') };
      }
      cache[key] = d;
    }
    if (d.kind === 'hist' || d.kind === 'top') {
      var bs = d.kind === 'hist' ? d.bins : d.bars, mx = Math.max.apply(null, bs) || 1, bw = W / (d.kind === 'hist' ? 16 : 6);
      bs.forEach(function (b, i) { var hh = Math.max(1, (H - 2) * b / mx); el('rect', { x: i * bw + .5, y: H - hh, width: bw - 1, height: hh }, s); });
    } else {
      var p = d.pts, pm = Math.max.apply(null, p), pn = Math.min.apply(null, p), sx = p.length > 1 ? W / (p.length - 1) : W;
      el('path', { d: p.map(function (v, i) { return (i ? 'L' : 'M') + (i * sx).toFixed(1) + ',' + (H - 2 - (H - 4) * (v - pn) / ((pm - pn) || 1)).toFixed(1); }).join(' '), class: 'ln' }, s);
    }
    s.setAttribute('class', 'mini ' + d.kind); var t = el('title', {}, s); t.textContent = d.tip; s.dataset.tip = d.tip;
    return s;
  }

  /* ---- edit mode: the person's own names, folders, hidden fields and keys (this browser only) ---- */
  function key() { return 'suite.custom.' + (window.SUITE_APP ? SUITE_APP.st.ds : ''); }
  function custom() { return store.get(key()) || { names: {}, folders: {}, hidden: [], keys: {}, top: [] }; }
  function save(c) { store.set(key(), c); }
  function label(f) { var n = custom().names[f.field]; return n || f.label; }
  /* groups for the Fields pane: respects RLS restrictions (SL18), search query (OS01),
     custom folders + semantic folders.csv (SL03), and Group by Folder vs Group by Kind */
  function groups(fields, editing, opts) {
    opts = opts || {};
    var c = custom(), out = [], used = {}, ds = fields[0] ? fields[0].dataset : (window.SUITE_APP ? SUITE_APP.st.ds : '');
    var restr = window.SUITE_SEM ? SUITE_SEM.restrictedFields(ds) : {};
    var q = String(opts.search || '').trim().toLowerCase();
    var vis = fields.filter(function (f) {
      if (restr[f.field]) return false;
      if (!editing && c.hidden.indexOf(f.field) >= 0) return false;
      if (q) {
        var fld = window.SUITE_SEM ? SUITE_SEM.folderOf(ds, f.field) : '';
        var hay = (label(f) + ' ' + f.field + ' ' + (f.about || '') + ' ' + (f.source_field || '') + ' ' + f.kind + ' ' + fld).toLowerCase();
        if (hay.indexOf(q) < 0) return false;
      }
      return true;
    });
    var tops = vis.filter(function (f) { return c.top.indexOf(f.field) >= 0; });
    if (tops.length) { out.push(['Pinned', tops]); tops.forEach(function (f) { used[f.field] = 1; }); }
    var cfo = {}, sfo = {};
    vis.forEach(function (f) {
      if (used[f.field]) return;
      var cg = c.folders[f.field];
      if (cg) { (cfo[cg] = cfo[cg] || []).push(f); used[f.field] = 1; return; }
      if (opts.groupBy === 'folder' && window.SUITE_SEM) {
        var sg = SUITE_SEM.folderOf(ds, f.field);
        if (sg) { (sfo[sg] = sfo[sg] || []).push(f); used[f.field] = 1; }
      }
    });
    Object.keys(cfo).sort().forEach(function (g) { out.push(['▸ ' + g, cfo[g]]); });
    Object.keys(sfo).sort().forEach(function (g) { out.push(['▸ ' + g, sfo[g]]); });
    [['Dimensions', ['dim', 'label', 'level', 'from', 'to']], ['Time', ['time']], ['Measures', ['measure', 'geo']]].forEach(function (gr) {
      var fs = vis.filter(function (f) { return !used[f.field] && gr[1].indexOf(f.kind) >= 0; });
      if (fs.length) out.push([gr[0], fs]);
    });
    return out;
  }
  /* ---- one renderer for a field (Will, 2026-12-16: panels and menus are collections of the same objects) ---- */
  var GLYPH = { measure: 'Σ', dim: 'D', time: '◷', label: 'D', level: '⋔', from: '⇥', to: '⇤', geo: '⌖' };
  function chip(f, o) {
    o = o || {}; var C = custom(), d = document.createElement('div');
    var role = window.SUITE_SEM ? SUITE_SEM.effectiveRole(f.dataset, f) : (f.kind === 'measure' || f.kind === 'geo' ? 'measure' : 'dim');
    var parentDim = window.SUITE_SEM ? SUITE_SEM.attrParentOf(f.dataset, f.field) : '';
    d.className = 'chip kind-' + f.kind + ' role-' + role + (f.derivedKind ? ' der-' + f.derivedKind : '') + (C.hidden.indexOf(f.field) >= 0 ? ' hid' : '') + (o.compact ? ' compact' : '') + (o.selected ? ' sel' : '');
    d.dataset.field = f.field; d.dataset.role = role;
    function add(tag, cls, t) { var e = document.createElement(tag); e.className = cls; e.textContent = t; d.appendChild(e); return e; }
    var gText = role === 'detail' ? 'ATTR' : f.derivedKind === 'calc' ? 'ƒ' : f.derivedKind === 'set' ? '∈' : f.derivedKind === 'group' ? 'G' : f.derivedKind === 'bin' ? '◫' : f.derivedKind === 'blend' ? '🔗' : (GLYPH[f.kind] || '?');
    var gEl = add('span', 'glyph role-badge-' + role, gText);
    gEl.title = role === 'detail' ? ('Detail / Attribute' + (parentDim ? ' of ' + parentDim : '')) : role === 'measure' ? ('Measure (' + (f.agg || 'sum') + ')') : 'Dimension';
    var nm = add('span', 'nm', label(f)); if (C.names[f.field]) nm.title = 'Renamed from ' + f.label;
    if (o.key) add('kbd', 'fkey', o.key).title = 'Press ' + o.key + ' to put it on the view';
    if (f.kind === 'measure' && f.agg) add('span', 'aggtag', f.agg);
    if (f.unit) add('span', 'unit', f.unit); if (f.synthetic === '1') add('span', 'syn', 'synthetic').title = 'Seeded, invented values';
    if (o.used && o.used.length) add('span', 'on', o.used.join(' '));
    var metaParts = [f.about || ''];
    if (parentDim) metaParts.push('Attribute of ' + parentDim);
    if (f.formula) metaParts.push('Formula: ' + f.formula);
    if (f.source_field) metaParts.push('from ' + f.source_field);
    add('div', 'about', metaParts.filter(Boolean).join(' · '));
    decorate(d, f); return d;
  }

  /* ---- how the fields connect: the semantic layer's links, drawn by the same chart engine as any view.
     The links already exist in the rows (Will, 2026-12-16): drill rows say them, and a field whose every value sits
     inside exactly one value of another field rolls up to it. Drawing the lines is only a choice to show them. ---- */
  function links(ds) {
    var rows = S.D[ds], fs = S.fieldsOf(ds).filter(function (f) { return ['dim', 'label', 'level', 'from', 'to', 'time'].indexOf(f.kind) >= 0; }), out = [], seen = {};
    (R.drill || []).filter(function (r) { return r.dataset === ds; }).forEach(function (r) { var k = r.from_field + '>' + r.to_field; if (!seen[k] && S.fieldOf(ds, r.from_field) && S.fieldOf(ds, r.to_field)) { seen[k] = 1; out.push({ a: r.from_field, b: r.to_field, how: 'drill rows: ' + r.hierarchy }); } });
    var dv = {}; fs.forEach(function (f) { var o = {}; rows.forEach(function (r) { o[r[f.field]] = 1; }); dv[f.field] = Object.keys(o).length; });
    fs.forEach(function (a) { fs.forEach(function (b) {
      if (a === b || dv[a.field] >= dv[b.field] || dv[a.field] < 2 || dv[b.field] > 2000 || seen[a.field + '>' + b.field]) return;
      var up = {}, ok = true; for (var i = 0; i < rows.length && ok; i++) { var bv = rows[i][b.field], av = rows[i][a.field]; if (up[bv] === undefined) up[bv] = av; else if (up[bv] !== av) ok = false; }
      if (ok) { seen[a.field + '>' + b.field] = 1; out.push({ a: a.field, b: b.field, how: 'every ' + S.fieldOf(ds, b.field).label.toLowerCase() + ' sits in one ' + S.fieldOf(ds, a.field).label.toLowerCase() }); }
    }); });
    /* keep the direct links only: drop a→c when a→b→c */
    return out.filter(function (l) { return !out.some(function (m) { return m.a === l.a && m.b !== l.b && out.some(function (n) { return n.a === m.b && n.b === l.b; }); }); }).map(function (l) { l.n = dv[l.b]; return l; });
  }
  function connections(parent, ds) {
    var L = links(ds); if (!L.length) return;
    var w = document.createElement('section'); w.className = 'conn'; parent.appendChild(w);
    var hd = document.createElement('h4'); hd.textContent = 'How the fields connect'; w.appendChild(hd);
    var p = document.createElement('p'); p.className = 'hint'; p.textContent = 'Found in the rows, drawn by the same engine as the views. Width: how many values sit inside. Right-click a band for its fields.'; w.appendChild(p);
    S.adopt('_links', 'Connections', [{ field: 'a', kind: 'from', label: 'Rolls up to' }, { field: 'b', kind: 'to', label: 'Field' }, { field: 'n', kind: 'measure', label: 'Values', agg: 'sum' }],
      L.map(function (l) { return { a: S.fieldOf(ds, l.a).label, b: S.fieldOf(ds, l.b).label, n: l.n }; }));
    var sv = svg(300, 30 + 34 * Math.min(8, L.length + 1), 'connsvg'); sv.removeAttribute('width'); sv.removeAttribute('height'); w.appendChild(sv);
    S.render(sv, '_links', 'sankey', { from: 'a', to: 'b', y: 'n' }, { W: 300, H: 30 + 34 * Math.min(8, L.length + 1), pad: 8, look: (window.SUITE_APP || {}).st ? SUITE_APP.st.look : 'desk' });
    var ol = document.createElement('ul'); ol.className = 'connlist'; w.appendChild(ol);
    L.forEach(function (l) { var li = document.createElement('li'); li.textContent = S.fieldOf(ds, l.a).label + ' → ' + S.fieldOf(ds, l.b).label; li.title = l.how; li.dataset.a = l.a; li.dataset.b = l.b; ol.appendChild(li);
      li.addEventListener('contextmenu', function (e) { e.preventDefault(); SUITE_ACTIONS.open('link', { data: [l.a, l.b], link: l }, e.clientX, e.clientY); }); });
    [].slice.call(sv.querySelectorAll('.mk')).forEach(function (n) { n.addEventListener('contextmenu', function (e) { e.preventDefault(); var x = n.__info.filt, l = x && L.filter(function (q) { return S.fieldOf(ds, q.a).label === x[1] || S.fieldOf(ds, q.b).label === x[1]; })[0]; SUITE_ACTIONS.open('link', { data: l ? [l.a, l.b] : [], link: l }, e.clientX, e.clientY); }); });
  }
  window.SUITE_FIELDS = { chip: chip, links: links, connections: connections, decorate: decorate, sockets: sockets, nub: nub, nubLook: nubLook, mini: mini, scheme: scheme, groups: groups, custom: custom, save: save, label: label,
    setScheme: function (s) { localStorage.setItem('suite.nubs', s); } };
})();
