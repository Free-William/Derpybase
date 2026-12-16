/* The Fields pane at scale (BEAST round 3: "hundreds of fields across sources"). Folders (the groups fields.js and the semantic layer make) are
   collapsible with a count each; past rules.csv fields_open_max fields they start closed, except those holding a field already on the view;
   an open folder draws rules.csv fields_page chips and a "Show more" button for the rest, so a 300-column file draws a screenful of chips,
   not 300 little graphs. The find box (semantic.js) filters over every field, not only the drawn ones: matches open their folders, with
   "n of m" in the header. Small datasets look exactly as before (everything open, nothing to page). The chip itself is app.js's. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, h = function (tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; };
  var rule = function (k, d) { var r = (R.rules || []).filter(function (x) { return x.rule === k; })[0]; return r ? +r.value : d; };
  var openMap = {}, more = {}, state = { q: '', host: null, groups: null, make: null, ds: '', used: null };
  function matches(f, q) { return !q || (SUITE_FIELDS.label(f) + ' ' + f.field + ' ' + (f.about || '') + ' ' + (f.synonyms || '') + ' ' + (f.source_field || '')).toLowerCase().indexOf(q) >= 0; }
  function draw() {
    var host = state.host; if (!host) return; host.innerHTML = '';
    var q = state.q, total = 0; state.groups.forEach(function (g) { total += g[1].length; });
    var big = total > rule('fields_open_max', 40), page = rule('fields_page', 60), shown = 0, hits = 0;
    host.dataset.total = total; host.classList.toggle('big', big);
    if (big) {   /* the whole pane's size, and the two buttons that open and close every folder */
      var bar = h('div', 'fcount', null, host), n = h('span', null, total + ' fields in ' + state.groups.length + ' folders', bar); n.className = 'fn';
      var a = h('button', 'sact', 'Open all', bar), c = h('button', 'sact', 'Close all', bar);
      a.onclick = function () { state.groups.forEach(function (g) { openMap[state.ds + '|' + g[0]] = true; }); draw(); }; c.onclick = function () { state.groups.forEach(function (g) { openMap[state.ds + '|' + g[0]] = false; }); draw(); };
    }
    state.groups.forEach(function (gr) {
      var name = gr[0], all = gr[1], fs = all.filter(function (f) { return matches(f, q); }); if (q && !fs.length) return; hits += fs.length;
      var key = state.ds + '|' + name, inUse = all.some(function (f) { return state.used[f.field]; });
      var open = q ? true : key in openMap ? openMap[key] : !big || inUse;   /* a search opens what matches; a big dataset starts closed except folders in use */
      var hd = h('div', 'fgroup' + (big ? ' fold' : ''), name, host); hd.dataset.n = q ? fs.length + ' of ' + all.length : all.length; hd.dataset.open = open ? '1' : '0';
      if (big) { hd.tabIndex = 0; hd.setAttribute('role', 'button'); hd.setAttribute('aria-expanded', open ? 'true' : 'false'); hd.title = (open ? 'Close ' : 'Open ') + name + ' (' + all.length + ' fields)';
        var tg = function () { openMap[key] = !open; draw(); var again = host.querySelector('.fgroup[data-key="' + (state.ds + '|' + name).replace(/"/g, '') + '"]'); if (again) again.focus(); };
        hd.dataset.key = (state.ds + '|' + name).replace(/"/g, ''); hd.addEventListener('click', tg); hd.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { if (e.target !== hd) return; e.preventDefault(); tg(); } }); }
      if (!open) return;
      var lim = (more[key] || 1) * page, vis = fs.slice(0, lim); shown += vis.length;
      vis.forEach(function (f) { state.make(host, f); });
      if (fs.length > lim) { var mb = h('button', 'fmore sact', 'Show ' + Math.min(page, fs.length - lim) + ' more of ' + (fs.length - lim) + ' left in ' + name, host); mb.onclick = function () { more[key] = (more[key] || 1) + 1; draw(); }; }
    });
    if (q && !hits) h('p', 'hint fnone', 'No field matches “' + q + '”. Search reads names, meanings, synonyms and where a field came from.', host);
    host.dataset.shown = shown;
  }
  window.SUITE_FPANE = {
    /* app.js: put the folders into the pane; make(host, f) builds one chip */
    list: function (fl, groups, make, ds, used) { var host = h('div', 'flist', null, fl); state.host = host; state.groups = groups; state.make = make; state.ds = ds; state.used = used || {}; if (state.dsq !== ds) { state.q = ''; state.dsq = ds; } draw(); return host; },
    /* semantic.js find box: filter over every field */
    filter: function (q) { q = String(q || '').trim().toLowerCase(); if (q === state.q) return; state.q = q; draw(); },
    query: function () { return state.q; },
    draw: draw
  };
})();
