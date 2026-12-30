/* The gallery: gallery.csv rows (paired looks) plus one card for every dataset x fitting view, all drawn live. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, root = document.getElementById('shelvesG'), look = 'desk';
  try { look = (window.localStorage && localStorage.getItem('suite.galleryLook')) || 'desk'; } catch (e) {}
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function svg(parent) { var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); parent.appendChild(s); return s; }
  function bg(l) { var L = S.byId('looks', l); var m = /--bg:([^;]+)/.exec(L.vars); return m ? m[1] : '#fff'; }
  function encOf(s) { var o = {}; (s || '').split(';').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  function applyLook() {
    var L = S.byId('looks', look); L.vars.split(';').forEach(function (kv) { var i = kv.indexOf(':'); if (i > 0) document.documentElement.style.setProperty(kv.slice(0, i).trim(), kv.slice(i + 1).trim()); });
    document.documentElement.style.setProperty('--ms', (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : +L.ms) + 'ms'); document.documentElement.style.setProperty('--ease', L.ease);
    document.body.dataset.look = look; document.getElementById('glook').textContent = 'Gallery look: ' + L.title;
  }
  var obs = null, buildGen = 0;
  function build() {
    if (obs) { obs.disconnect(); obs = null; }
    var gen = ++buildGen, jobs = [], byNode = new Map();
    root.innerHTML = '';
    function schedule(host, s, ds, viz, enc, opts) {
      if (S.isLoaded(ds)) { S.render(s, ds, viz, enc, opts); return; }
      S.render(s, ds, viz, enc, opts);
      var job = { host: host, s: s, ds: ds, viz: viz, enc: enc, opts: opts };
      jobs.push(job);
      if (!byNode.has(host)) byNode.set(host, []);
      byNode.get(host).push(job);
    }
    var shelves = []; R.gallery.forEach(function (g) { if (shelves.indexOf(g.shelf) < 0) shelves.push(g.shelf); });
    shelves.forEach(function (name) {
      var sec = h('section', 'gshelf', null, root); h('h2', null, name, sec); var grid = h('div', 'grow-cards', null, sec);
      R.gallery.filter(function (g) { return g.shelf === name; }).forEach(function (g) {
        var card = h('article', 'gcard' + (g.dataset ? '' : ' link'), null, grid); h('h3', null, g.title, card); h('p', null, g.about, card);
        if (!g.dataset) { var a = h('a', 'go', 'Open ▸', card); a.href = (g.hosted && location.protocol !== 'file:') ? g.hosted : g.href; return; }   /* hosted: where the card points when this page is served from a site (Pages, preview, Space) that doesn't carry the repo path in href */
        var pair = h('div', 'pair', null, card);
        [g.look_a, g.look_b].forEach(function (l) {
          var a = h('a', null, null, pair); a.href = 'suite.html?ds=' + g.dataset + '&viz=' + g.viz + '&look=' + l + (g.enc ? '&enc=' + encodeURIComponent(g.enc) : '') + (g.flag ? '&flag=' + encodeURIComponent(g.flag) : '');   /* a key flag rides along */
          a.style.background = bg(l); var s = svg(a); schedule(card, s, g.dataset, g.viz, encOf(g.enc), { mini: true, W: 260, H: 150, look: l });
          h('span', null, S.byId('looks', l).title, a); a.setAttribute('aria-label', g.title + ', ' + S.byId('looks', l).title + ' look');
        });
        var d = S.byId('datasets', g.dataset), meta = h('div', 'meta', null, card);
        h('span', 'badge k-' + d.kind, d.kind, meta); h('span', null, d.title + ' · ' + d.licence, meta);
        if (d.kind === 'synthetic') { var sl = h('a', 'synlink', 'how we make it', meta); sl.href = S.rule('synthetic_page', ''); sl.target = '_blank'; sl.rel = 'noopener'; }
        if (g.flag) { var kf = (R.keysets || []).filter(function (k) { return k.id === g.flag; })[0]; if (kf) h('span', 'badge k-flag', 'key flag: ' + kf.label, meta); }
      });
    });
    var sec = h('section', 'gshelf', null, root); h('h2', null, 'Every view of every dataset', sec); var ev = h('div', 'every', null, sec);
    R.datasets.forEach(function (d) {
      S.fits(d.id).forEach(function (v) {
        var a = h('a', null, null, ev); a.href = 'suite.html?ds=' + d.id + '&viz=' + v.id + '&look=' + look;
        schedule(a, svg(a), d.id, v.id, {}, { mini: true, W: 170, H: 96, look: look }); h('div', null, d.title + ' · ' + v.title, a);
      });
    });
    function runJob(j) {
      S.load(j.ds, { only: true }).then(function () { if (gen === buildGen && j.s.isConnected) S.render(j.s, j.ds, j.viz, j.enc, j.opts); }, function () { });
    }
    if (jobs.length) {
      if (window.IntersectionObserver) {
        obs = new IntersectionObserver(function (entries) {
          entries.forEach(function (en) {
            if (!en.isIntersecting) return;
            var list = byNode.get(en.target); if (!list) return;
            obs && obs.unobserve(en.target); byNode.delete(en.target);
            list.forEach(runJob);
          });
        }, { rootMargin: '250px' });
        byNode.forEach(function (_, node) { obs.observe(node); });
      } else {
        jobs.forEach(runJob);
      }
    }
  }
  document.getElementById('glook').onclick = function () { var i = R.looks.map(function (l) { return l.id; }).indexOf(look); look = R.looks[(i + 1) % R.looks.length].id; try { window.localStorage && localStorage.setItem('suite.galleryLook', look); } catch (e) {} applyLook(); build(); };
  applyLook(); build();
})();
