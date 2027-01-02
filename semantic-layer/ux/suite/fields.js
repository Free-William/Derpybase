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
  function scheme() { var s = null; try { s = localStorage.getItem('suite.nubs'); } catch (e) {} return R.nubs.filter(function (r) { return r.scheme === s; })[0] || R.nubs.filter(function (r) { return r.default === '1'; })[0]; }
  function mark(by, v) { return R.nub_marks.filter(function (m) { return m.by === by && m.value === v; })[0] || R.nub_marks.filter(function (m) { return m.by === 'none'; })[0]; }
  /* ---- where a field came from (rows/origins.csv: colour on top of every object) and its grain (rows/grains.csv: the tab on the bottom) ---- */
  function origins(f) {
    var O = R.origins || [], raw = String(f.source_field || ''), parts = raw.split(/\s*(?:\+|,| or )\s*/).filter(Boolean), out = [];
    parts.forEach(function (p) { O.forEach(function (o) { if (out.indexOf(o) < 0 && o.field_prefix && o.field_prefix.split('|').some(function (x) { return x && p.indexOf(x) === 0; })) out.push(o); }); });
    var own = O.filter(function (o) { return (o.datasets || '').split('|').indexOf(f.dataset) >= 0; })[0];
    if (!out.length && own) out.push(own);
    if (/\((?:built|counted|derived)\)/i.test(raw)) {
      var b = O.filter(function (o) { return o.origin === 'built'; })[0];
      if (b && out.indexOf(b) < 0) out.push(b);
    }
    if (out.length === 1 && out[0].origin === 'built' && own) out.unshift(own);   /* worked out from its own table's columns: both colours */
    return out;
  }
  function grainOf(ds) {
    var g = (R.grains || []).filter(function (r) { return r.dataset === ds; })[0]; if (g) return g;
    var d = S.byId('datasets', ds) || {};   /* a set with no grain row (your own file) gets no tab until a row names its grain */
    return { dataset: ds, grain_kind: '', short: d.grain || '' };
  }
  function band(f) {
    var os = origins(f), b = document.createElement('span'); b.className = 'srcband' + (f.synthetic === '1' ? ' synth' : ''); b.setAttribute('aria-hidden', 'true');
    if (!os.length) return b;
    var step = 100 / os.length; b.style.background = 'linear-gradient(90deg,' + os.map(function (o, i) { return o.colour + ' ' + (i * step) + '% ' + ((i + 1) * step) + '%'; }).join(',') + ')';
    return b;
  }
  function nubLook(f) {
    var sc = scheme(), val = function (by) { return by === 'kind' ? f.kind : by === 'origin' ? (f.synthetic === '1' ? 'synthetic' : 'observed') : by === 'grain' ? (f.dataset ? grainOf(f.dataset).grain_kind : '') : ''; };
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
    var n = nub(f); if (n) { chip.appendChild(n); if (scheme().shape_by === 'grain' && f.dataset) n.classList.add('grain'); }
    chip.insertBefore(band(f), chip.firstChild); tipOn(chip, f);
    chip.insertBefore(mini(f), chip.querySelector('.about'));
  }
  function sockets(shelf, kinds) {   /* the shapes a shelf takes, one socket per distinct shape */
    var seen = {}, w = document.createElement('span'), ds = window.SUITE_APP ? SUITE_APP.st.ds : ''; w.className = 'socks';
    kinds.forEach(function (k) { var sample = { kind: k, synthetic: '0', label: 'Takes a ' + k, dataset: ds }; var L = nubLook(sample); if (L.off) return; var key = L.shape + (L.colour || ''); if (seen[key]) return; seen[key] = 1; var n = nub(sample, true); if (n) w.appendChild(n); });
    if (w.childNodes.length) shelf.insertBefore(w, shelf.firstChild.nextSibling);
  }

  /* ---- the rich tooltip: what the field means, where it came from, its grain, a bigger graph of its values ---- */
  var tipEl = null, tipT = 0;
  function tipHide() { clearTimeout(tipT); if (tipEl) { tipEl.remove(); tipEl = null; } }
  function tipShow(chip, f) {
    tipHide(); var t = document.createElement('div'); t.className = 'ftip'; t.setAttribute('role', 'tooltip');
    var add = function (tag, cls, txt, p) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; (p || t).appendChild(e); return e; };
    t.appendChild(band(f));
    var hd = add('div', 'fth'); add('b', null, label(f), hd); if (f.unit) add('span', 'ftu', f.unit, hd); add('span', 'ftk', f.kind, hd);
    if (f.about) add('p', 'fta', f.about);
    var big = mini(f).cloneNode(true); big.setAttribute('width', 220); big.setAttribute('height', 44); big.setAttribute('preserveAspectRatio', 'none'); big.classList.add('big'); t.appendChild(big);
    if (big.dataset.tip) add('small', 'ftg', big.dataset.tip);
    var os = origins(f), src = add('div', 'fts'); add('span', 'ftl', 'Source', src);
    os.forEach(function (o) { var c = add('span', 'ftchip', o.label, src); c.style.setProperty('--oc', o.colour); c.title = o.about || ''; });
    if (f.synthetic === '1') add('span', 'ftsyn', 'synthetic values', src);
    if (f.source_field) add('div', 'ftfrom', 'From ' + f.source_field);
    var g = grainOf(f.dataset), gr = add('div', 'ftgr'); add('span', 'ftl', 'Grain', gr);
    var gn = nub(Object.assign({}, f)); if (gn) { gn.classList.add('grain'); gr.appendChild(gn); }
    var ds = S.byId('datasets', f.dataset); add('span', null, (g.short || '') + (ds ? ' · ' + ds.title : ''), gr);
    document.body.appendChild(t); tipEl = t;
    var r = chip.getBoundingClientRect(), w = t.offsetWidth, hh = t.offsetHeight, x = r.left - w - 10, y = Math.min(window.innerHeight - hh - 8, Math.max(8, r.top - 6));
    if (x < 8) x = Math.min(window.innerWidth - w - 8, r.right + 10);
    t.style.left = x + 'px'; t.style.top = y + 'px';
  }
  function tipOn(chip, f) {
    if (chip.__tip) return; chip.__tip = 1;
    var later = function () { clearTimeout(tipT); tipT = setTimeout(function () { if (chip.isConnected) tipShow(chip, f); }, 380); };
    chip.addEventListener('pointerenter', later); chip.addEventListener('focus', later);
    chip.addEventListener('pointerleave', tipHide); chip.addEventListener('blur', tipHide); chip.addEventListener('pointerdown', tipHide);
  }

  /* ---- the little graph on each field: spread for a measure, top values for a dimension, a line over time ---- */
  var cache = {};
  function mini(f) {
    var key = (S.rev || 0) + ':' + S.R.datasets.length + ':' + f.dataset + ':' + f.field,   /* S.rev: the semantic layer rebuilt the columns */ ds = f.dataset, rows = S.D[ds], W = 64, H = 18;
    var s = svg(W, H, 'mini'), d = cache[key];
    if (!rows) return s;
    if (!d) {
      var vals = rows.map(function (r) { return r[f.field]; });
      if (f.kind === 'measure' || f.kind === 'geo') {
        var ns = vals.filter(S.kit.isNum).sort(function (a, b) { return a - b; });
        if (!ns.length) {
          d = { kind: 'hist', bins: new Array(16).fill(0), tip: 'No numeric values' };
        } else {
          var med = ns.length % 2 ? ns[ns.length >> 1] : (ns[ns.length / 2 - 1] + ns[ns.length / 2]) / 2, lg = ns[0] > 0 && ns[ns.length - 1] / (med || 1) > 20, tf = lg ? Math.log : function (v) { return v; };   /* long-tailed and positive: bin on a log scale so the shape shows */
          var lo = tf(ns[Math.floor(ns.length * .01)] || 0), hi = tf(ns[Math.ceil(ns.length * .99) - 1] || 1), bins = new Array(16).fill(0);
          ns.forEach(function (v) { var i = Math.floor(16 * (tf(v) - lo) / ((hi - lo) || 1)); bins[Math.max(0, Math.min(15, i))]++; });
          d = { kind: 'hist', bins: bins, tip: 'Spread' + (lg ? ' (log scale)' : '') + ': ' + S.fmt(ns[0]) + ' to ' + S.fmt(ns[ns.length - 1]) + ', middle ' + S.fmt(med) };
        }
      } else if (f.kind === 'time') {
        var ts = S.times(rows, f.field), cnt = S.kit.dict(); rows.forEach(function (r) { cnt[r[f.field]] = (cnt[r[f.field]] || 0) + 1; });
        var m = S.fieldsOf(ds).filter(function (x) { return x.kind === 'measure'; })[0], sum = S.kit.dict();
        var nm = S.kit.dict(), avg = m && S.aggOf(ds, m.field) === 'mean';   /* an average measure is averaged per period, not added up */
        if (m) rows.forEach(function (r) { if (S.kit.isNum(r[m.field])) { sum[r[f.field]] = (sum[r[f.field]] || 0) + r[m.field]; nm[r[f.field]] = (nm[r[f.field]] || 0) + 1; } });
        d = { kind: 'line', pts: ts.map(function (t) { return m ? (avg ? (sum[t] || 0) / (nm[t] || 1) : sum[t] || 0) : cnt[t]; }), tip: ts.length + ' periods, ' + ts[0] + ' to ' + ts[ts.length - 1] + (m ? '; the line is ' + m.label.toLowerCase() : '') };
      } else {
        var c = S.kit.dict(); vals.forEach(function (v) { c[v] = (c[v] || 0) + 1; }); var ks = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; });
        d = { kind: 'top', bars: ks.slice(0, 6).map(function (k) { return c[k]; }), tip: ks.length + ' values; most common ' + ks.slice(0, 3).join(', ') };
      }
      cache[key] = d;
    }
    if (d.kind === 'hist' || d.kind === 'top') {
      var bs = d.kind === 'hist' ? d.bins : d.bars, mx = Math.max.apply(null, bs) || 1, bw = W / (d.kind === 'hist' ? 16 : 6);
      bs.forEach(function (b, i) { var hh = Math.max(1, (H - 2) * b / mx); el('rect', { x: i * bw + .5, y: H - hh, width: Math.max(.5, bw - 1), height: hh }, s); });
    } else {
      var p = d.pts, pm = Math.max.apply(null, p), pn = Math.min.apply(null, p), sx = p.length > 1 ? W / (p.length - 1) : W;
      el('path', { d: p.map(function (v, i) { return (i ? 'L' : 'M') + (i * sx).toFixed(1) + ',' + (H - 2 - (H - 4) * (v - pn) / ((pm - pn) || 1)).toFixed(1); }).join(' '), class: 'ln' }, s);
    }
    s.setAttribute('class', 'mini ' + d.kind); var t = el('title', {}, s); t.textContent = d.tip; s.dataset.tip = d.tip;
    return s;
  }

  /* ---- edit mode: the person's own names, folders, hidden fields and keys (this browser only) ---- */
  function key() { return 'suite.custom.' + (window.SUITE_APP ? SUITE_APP.st.ds : ''); }
  function custom(dataset) {   /* a damaged or older store still gives every part its shape, so nothing reads into undefined */
    var c = store.get(typeof dataset === 'string' ? 'suite.custom.' + dataset : key()), d = { names: {}, folders: {}, hidden: [], keys: {}, top: [] };
    if (!c || typeof c !== 'object' || Array.isArray(c)) return d;
    Object.keys(d).forEach(function (k) { if (Array.isArray(d[k]) ? !Array.isArray(c[k]) : (!c[k] || typeof c[k] !== 'object' || Array.isArray(c[k]))) c[k] = d[k]; });
    return c;
  }
  function save(c, dataset) {
    var k = typeof dataset === 'string' ? 'suite.custom.' + dataset : key(), was = null;
    try { was = localStorage.getItem(k); } catch (e) { }
    if (was !== JSON.stringify(c) && window.SUITE_APP && SUITE_APP.semEdit) SUITE_APP.semEdit(k);
    store.set(k, c);
  }
  function label(f) { var n = custom().names[f.field]; return n || f.label; }
  /* groups for the Fields pane: the person's folders first, then the usual ones; hidden fields only in edit mode */
  function groups(fields, editing) {
    var c = custom(), out = [], used = {};
    var tops = fields.filter(function (f) { return c.top.indexOf(f.field) >= 0; }); if (tops.length) { out.push(['Pinned', tops]); tops.forEach(function (f) { used[f.field] = 1; }); }
    var fo = {}; fields.forEach(function (f) { var g = c.folders[f.field]; if (g && !used[f.field]) { (fo[g] = fo[g] || []).push(f); used[f.field] = 1; } });
    Object.keys(fo).sort().forEach(function (g) { out.push(['▸ ' + g, fo[g]]); });
    if (window.SUITE_SEM) SUITE_SEM.groups(fields, used, editing).forEach(function (g) { out.push(g); });   /* the model's hierarchies and folders (semantic.js) */
    [['Dimensions', ['dim', 'label', 'level', 'from', 'to']], ['Time', ['time']], ['Measures', ['measure', 'geo']]].forEach(function (gr) {
      var fs = fields.filter(function (f) { return !used[f.field] && gr[1].indexOf(f.kind) >= 0 && (editing || c.hidden.indexOf(f.field) < 0); });
      if (fs.length) out.push([gr[0], fs]);
    });
    return out;
  }
  /* ---- one renderer for a field (Will, 2026-12-16: panels and menus are collections of the same objects) ---- */
  var GLYPH = { measure: '#', dim: 'Abc', time: '◷', label: '⌁', level: '⋔', from: '⇥', to: '⇤', geo: '⌖' };
  function chip(f, o) {
    o = o || {}; var C = custom(), d = document.createElement('div');
    d.className = 'chip kind-' + f.kind + (C.hidden.indexOf(f.field) >= 0 ? ' hid' : '') + (o.compact ? ' compact' : ''); d.dataset.field = f.field;
    function add(tag, cls, t) { var e = document.createElement(tag); e.className = cls; e.textContent = t; d.appendChild(e); return e; }
    add('span', 'glyph', GLYPH[f.kind] || '?'); var nm = add('span', 'nm', label(f)); if (C.names[f.field]) nm.title = 'Renamed from ' + f.label;
    if (o.key) add('kbd', 'fkey', o.key).title = 'Press ' + o.key + ' to put it on the view';
    if (f.unit) add('span', 'unit', f.unit); if (f.synthetic === '1') d.classList.add('synth');   /* synthetic shows as the hatched source band and in the tooltip, not a badge on every field */
    if (o.used && o.used.length) add('span', 'on', o.used.join(' '));
    add('div', 'about', (f.about || '') + (f.source_field ? ' · from ' + f.source_field : ''));
    decorate(d, f); if (window.SUITE_SEM) SUITE_SEM.badge(d, f);   /* calculated, set, bin, group, detail, certified (semantic.js) */
    return d;
  }

  /* ---- how the fields connect: the semantic layer's links, drawn by the same chart engine as any view.
     The links already exist in the rows (Will, 2026-12-16): hierarchies say them, and a field whose every value sits
     inside exactly one value of another field rolls up to it. Drawing the lines is only a choice to show them. ---- */
  function links(ds) {
    var rows = S.D[ds]; if (!rows) return [];
    var fs = S.fieldsOf(ds).filter(function (f) { return ['dim', 'label', 'level', 'from', 'to', 'time'].indexOf(f.kind) >= 0; }), out = [], seen = {};
    (window.SUITE_SEM ? SUITE_SEM.hiers(ds) : []).forEach(function (hh) { hh.levels.forEach(function (b, i) { var a = hh.levels[i - 1], k = a + '>' + b; if (i && !seen[k]) { seen[k] = 1; out.push({ a: a, b: b, how: 'hierarchy: ' + hh.label }); } }); });
    var dv = S.kit.dict(); fs.forEach(function (f) { var o = S.kit.dict(); rows.forEach(function (r) { o[r[f.field]] = 1; }); dv[f.field] = Object.keys(o).length; });
    fs.forEach(function (a) { fs.forEach(function (b) {
      if (a === b || dv[a.field] >= dv[b.field] || dv[a.field] < 2 || dv[b.field] > 2000 || seen[a.field + '>' + b.field]) return;
      var up = S.kit.dict(), ok = true; for (var i = 0; i < rows.length && ok; i++) { var bv = rows[i][b.field], av = rows[i][a.field]; if (up[bv] === undefined) up[bv] = av; else if (up[bv] !== av) ok = false; }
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
  window.SUITE_FIELDS = { origins: origins, grainOf: grainOf, band: band, tip: tipShow, chip: chip, links: links, connections: connections, decorate: decorate, sockets: sockets, nub: nub, nubLook: nubLook, mini: mini, scheme: scheme, groups: groups, custom: custom, save: save, label: label,
    setScheme: function (s) { try { localStorage.setItem('suite.nubs', s); } catch (e) {} } };
})();
