/* The gallery: gallery.csv rows (paired looks) plus one card for every dataset x fitting view, all drawn live. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, root = document.getElementById('shelvesG'), look = (window.localStorage && localStorage.getItem('suite.galleryLook')) || 'desk';
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function svg(parent) { var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); parent.appendChild(s); return s; }
  function bg(l) { var L = S.byId('looks', l); var m = /--bg:([^;]+)/.exec(L.vars); return m ? m[1] : '#fff'; }
  function encOf(s) { var o = {}; (s || '').split(';').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  function applyLook() {
    var L = S.byId('looks', look); L.vars.split(';').forEach(function (kv) { var i = kv.indexOf(':'); if (i > 0) document.documentElement.style.setProperty(kv.slice(0, i).trim(), kv.slice(i + 1).trim()); });
    document.documentElement.style.setProperty('--ms', (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : +L.ms) + 'ms'); document.documentElement.style.setProperty('--ease', L.ease);
    document.body.dataset.look = look; document.getElementById('glook').textContent = 'Gallery look: ' + L.title;
  }
  function build() {
    root.innerHTML = '';
    var shelves = []; R.gallery.forEach(function (g) { if (shelves.indexOf(g.shelf) < 0) shelves.push(g.shelf); });
    shelves.forEach(function (name) {
      var sec = h('section', 'gshelf', null, root); h('h2', null, name, sec); var grid = h('div', 'grow-cards', null, sec);
      R.gallery.filter(function (g) { return g.shelf === name; }).forEach(function (g) {
        var card = h('article', 'gcard' + (g.dataset ? '' : ' link'), null, grid); h('h3', null, g.title, card); h('p', null, g.about, card);
        if (!g.dataset) { var a = h('a', 'go', 'Open ▸', card); a.href = g.href; return; }
        var pair = h('div', 'pair', null, card);
        [g.look_a, g.look_b].forEach(function (l) {
          var a = h('a', null, null, pair); a.href = 'suite.html?ds=' + g.dataset + '&viz=' + g.viz + '&look=' + l + (g.enc ? '&enc=' + encodeURIComponent(g.enc) : '');
          a.style.background = bg(l); var s = svg(a); S.render(s, g.dataset, g.viz, encOf(g.enc), { mini: true, W: 260, H: 150, look: l });
          h('span', null, S.byId('looks', l).title, a); a.setAttribute('aria-label', g.title + ', ' + S.byId('looks', l).title + ' look');
        });
        var d = S.byId('datasets', g.dataset), meta = h('div', 'meta', null, card);
        h('span', 'badge k-' + d.kind, d.kind, meta); h('span', null, d.title + ' · ' + d.licence, meta);
      });
    });
    var sec = h('section', 'gshelf', null, root); h('h2', null, 'Every view of every dataset', sec); var ev = h('div', 'every', null, sec);
    R.datasets.forEach(function (d) {
      S.fits(d.id).forEach(function (v) {
        var a = h('a', null, null, ev); a.href = 'suite.html?ds=' + d.id + '&viz=' + v.id + '&look=' + look;
        S.render(svg(a), d.id, v.id, {}, { mini: true, W: 170, H: 96, look: look }); h('div', null, d.title + ' · ' + v.title, a);
      });
    });
  }
  document.getElementById('glook').onclick = function () { var i = R.looks.map(function (l) { return l.id; }).indexOf(look); look = R.looks[(i + 1) % R.looks.length].id; window.localStorage && localStorage.setItem('suite.galleryLook', look); applyLook(); build(); };
  applyLook(); build();
})();
