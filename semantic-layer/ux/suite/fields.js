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
  /* groups for the Fields pane: the person's folders first, then the usual ones; hidden fields only in edit mode */
  function groups(fields, editing) {
    var c = custom(), out = [], used = {};
    var tops = fields.filter(function (f) { return c.top.indexOf(f.field) >= 0; }); if (tops.length) { out.push(['Pinned', tops]); tops.forEach(function (f) { used[f.field] = 1; }); }
    var fo = {}; fields.forEach(function (f) { var g = c.folders[f.field]; if (g && !used[f.field]) { (fo[g] = fo[g] || []).push(f); used[f.field] = 1; } });
    Object.keys(fo).sort().forEach(function (g) { out.push(['▸ ' + g, fo[g]]); });
    [['Dimensions', ['dim', 'label', 'level', 'from', 'to']], ['Time', ['time']], ['Measures', ['measure', 'geo']]].forEach(function (gr) {
      var fs = fields.filter(function (f) { return !used[f.field] && gr[1].indexOf(f.kind) >= 0 && (editing || c.hidden.indexOf(f.field) < 0); });
      if (fs.length) out.push([gr[0], fs]);
    });
    return out;
  }
  window.SUITE_FIELDS = { decorate: decorate, sockets: sockets, nub: nub, nubLook: nubLook, mini: mini, scheme: scheme, groups: groups, custom: custom, save: save, label: label,
    setScheme: function (s) { localStorage.setItem('suite.nubs', s); } };
})();
