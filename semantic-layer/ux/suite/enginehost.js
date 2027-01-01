/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The suite's side of the engine room (../engines): big scatters drawn by the GPU or as density, Look › Engines… in the
   Detail tab, and the small engine chip in the view's corner. Adding up goes through the engines in suite.js agg(). */
(function () {
  'use strict';
  var E = window.DERPY_ENGINES, P = window.DERPY_ENGINE_PANEL, S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS;
  if (!E || !S || !A || !AC) return;
  var K = S.kit;

  /* ---- big scatters: one picture of every dot, plus a hit layer that names the nearest dot ---- */
  window.SUITE_BIGDOTS = {
    wants: function (n) { return E.choose('draw', n).engine !== 'svg'; },
    draw: function (g, c, rows, sized) {
      var e = c.enc, n = rows.length, fx = c.fx(e.x), fy = c.fx(e.y);
      var xs = new Float64Array(n), ys = new Float64Array(n), vx = new Float64Array(n), vy = new Float64Array(n);
      for (var i = 0; i < n; i++) { vx[i] = rows[i][e.x]; vy[i] = rows[i][e.y]; }
      var x = K.scale(K.ext(vx, false), [c.L, c.W - c.Rm], fx.scale), y = K.scale(K.rng(c, K.ext(vy, false)), [c.H - c.B, c.T], fy.scale);
      for (i = 0; i < n; i++) { xs[i] = x(vx[i]); ys[i] = y(vy[i]); }
      K.axes(g, c, x, y, K.lab(c.ds, e.x), K.lab(c.ds, e.y), x.ticks(6), y.ticks(5));
      var cats = [], idx = null;
      if (e.color) {
        var seen = new Map(); idx = new Uint8Array(n);
        for (i = 0; i < n; i++) { var k = rows[i][e.color], j = seen.get(k); if (j === undefined) { j = cats.length; seen.set(k, j); cats.push(k); } idx[i] = j % Math.min(8, c.cat.length); }
      }
      var P = E.picture({ x: xs, y: ys, x0: 0, x1: c.W, y0: c.H, y1: 0, color: idx, palette: c.cat.slice(0, 8), r: c.mini ? 1 : 2.2, sync: !!c.mini, alpha: n > 200000 ? 0.35 : 0.6, look: A.st.look, calm: !!A.st.calm, note: K.lab(c.ds, e.x) + ' × ' + K.lab(c.ds, e.y) }, c.W, c.H), out = P.first;
      var img = K.el('image', { x: 0, y: 0, width: c.W, height: c.H, class: 'bigdots', 'aria-hidden': 'true', preserveAspectRatio: 'none', href: '' }, g);
      P.url.then(function (u) { img.setAttribute('href', u); });
      if (c.mini) { c.catList = e.color ? cats : null; return; }   /* a thumbnail: the picture is enough */
      var label = E.engines('draw').filter(function (r) { return r.engine === out.engine; })[0];
      var capt = K.el('text', { x: c.W - c.Rm, y: c.T - 6, class: 'axl', 'text-anchor': 'end' }, g, ''), say = function (eng, ms) { var L = E.engines('draw').filter(function (r) { return r.engine === eng; })[0]; capt.textContent = n.toLocaleString() + ' dots · ' + (L ? L.label : eng) + (ms != null ? ' · ' + Math.round(ms) + ' ms' + (eng !== 'webgpu' && E.held && E.held['draw:webgpu'] ? ' (the GPU path failed, so it stands in)' : '') : ' (the GPU path failed, so it stood in)') + (eng === 'density' && e.color ? ' · density shows counts, not colour' : '') + (sized ? ' · too many to size each one' : ''); };
      say(out.engine, out.ms); P.engine.then(function (eng) { if (eng !== out.engine) say(eng, null); });
      var ring = K.el('circle', { r: 6, class: 'bigdots-ring', visibility: 'hidden' }, g);
      var hit = K.el('rect', { x: c.L, y: c.T, width: Math.max(0, c.W - c.Rm - c.L), height: Math.max(0, c.H - c.B - c.T), class: 'bigdots-hit', tabindex: 0, role: 'img', 'aria-label': n.toLocaleString() + ' dots of ' + K.lab(c.ds, e.y) + ' against ' + K.lab(c.ds, e.x) + ', drawn by ' + (label ? label.label : out.engine) + '. Point at a dot to name it.' }, g);
      var tip = document.getElementById('tip'), cur = -1;
      function infoFor(r) { var id = e.detail ? r[e.detail] : ''; return { say: (id ? id + ': ' : '') + K.lab(c.ds, e.x) + ' ' + c.fxx(r[e.x]) + ', ' + K.lab(c.ds, e.y) + ' ' + c.fy(r[e.y]), filt: e.color ? [e.color, r[e.color]] : (e.detail ? [e.detail, r[e.detail]] : null), rows: [r], v: r[e.y], m: e.y, cat: e.color ? r[e.color] : undefined }; }
      function at(ev) { var svg = g.ownerSVGElement || g, p = svg.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY; var q = p.matrixTransform(svg.getScreenCTM().inverse()); return out.pick(q.x, q.y); }
      hit.addEventListener('pointermove', function (ev) {
        var i = at(ev); if (i === cur) { if (!tip.hidden) tip.style.transform = 'translate(' + Math.min(ev.clientX + 14, innerWidth - 310) + 'px,' + (ev.clientY + 14) + 'px)'; return; } cur = i;
        if (i < 0) { ring.setAttribute('visibility', 'hidden'); tip.hidden = true; return; }
        ring.setAttribute('cx', xs[i]); ring.setAttribute('cy', ys[i]); ring.setAttribute('visibility', 'visible'); ring.__info = infoFor(rows[i]);
        tip.hidden = false; tip.innerHTML = ''; tip.appendChild(AC.tip(ring.__info, ring)); tip.style.transform = 'translate(' + Math.min(ev.clientX + 14, innerWidth - 310) + 'px,' + (ev.clientY + 14) + 'px)';
      });
      hit.addEventListener('pointerleave', function () { cur = -1; ring.setAttribute('visibility', 'hidden'); tip.hidden = true; });
      function menu(ev) { var i = at(ev); if (i < 0) return; ev.preventDefault(); ev.stopPropagation(); AC.open('mark', { info: infoFor(rows[i]), node: ring }, ev.clientX + 12, ev.clientY + 12); }
      hit.addEventListener('click', menu); hit.addEventListener('contextmenu', menu);
      c.catList = e.color ? cats : null;
      if (e.color) K.legend(g, c, cats.slice(0, Math.min(8, c.cat.length)));
    }
  };

  /* ---- Look › Engines…: the panel in the Detail tab, in this look's form ---- */
  function race() {
    var st = A.st, ds = st.ds, rows = (S.D && S.D[ds]) || [], fs = S.fieldsOf(ds) || [];
    /* the view's own fields first (its first grouping field and first measure), else the dataset's */
    var onView = Object.keys(st.enc || {}).map(function (k) { return String(st.enc[k]).split(',')[0]; }), kindOf = function (ks) { return function (f) { return ks.indexOf(f.kind) >= 0; }; };
    var pick = function (test) { return fs.filter(function (f) { return test(f) && onView.indexOf(f.field) >= 0; })[0] || fs.filter(test)[0]; };
    var dim = pick(kindOf(['dim', 'level', 'time'])), mea = pick(function (f) { return f.kind === 'measure' && f.field !== 'records'; }) || pick(kindOf(['measure']));
    if (!rows.length || !dim) { A.toast('This dataset has no field to group by'); return null; }
    var n = Math.min(rows.length, +((E.rows.policy || []).filter(function (p) { return p.id === 'race_rows'; })[0] || { value: 200000 }).value);
    var part = n < rows.length ? rows.slice(0, n) : rows;
    var r = E.raceTally(part, [dim.field], mea ? mea.field : null, K.groupRows);
    A.toast('Race on ' + n.toLocaleString() + ' rows: ' + (E.engines('tally').filter(function (x) { return x.engine === r.winner; })[0] || {}).label + ' won, every answer checked');
    return r;
  }
  function open() {
    var c = AC.card('Engines', 'What answers each job on this device, and why. Auto picks the best engine this device and host allow; a pick here is kept in this browser.');
    var host = document.createElement('div'); c.appendChild(host);
    var st = A.st, rows = (S.D && S.D[st.ds]) || [];
    P.render(host, { look: st.look, race: race, raceNote: rows.length < 20000 ? 'This dataset has ' + rows.length.toLocaleString() + ' rows, under the size where a fast engine pays (rows/engines.csv min_n). Open your own file of up to ' + E.maxRows().toLocaleString() + ' rows to see the difference.' : null, onChange: function () { A.paint(); } });
    AC.next(c, [['Open your own file…', function () { if (AC.DO.owndata) AC.DO.owndata({}); }]]);
  }
  /* ---- GPU effects for ordinary marks (bars, lines, areas, bubbles, flows): rows/effects.csv via E.marks ---- */
  /* ?gpu=0 keeps the plain SVG marks (the entry page's Plain | GPU curtain loads the same view twice, once this way) */
  var plainOnly = /(^|[?&])gpu=0(&|$)/.test(A.search0 != null ? A.search0 : location.search);
  if (typeof E.marks === 'function' && typeof S.render === 'function') {
    var origRender = S.render;
    S.render = function (svg, ds, vizId, enc, opts) {
      var res = origRender.apply(this, arguments);
      if (opts && opts.mini) return res;
      if (svg && svg.id === 'view') {
        if (plainOnly || vizId === 'table' || vizId === 'crosstab' || res.loading || !res.rows || !res.rows.length) {
          E.marks.detach(svg);
          svg.dataset.gpuMarks = plainOnly ? 'off' : 'none';
        } else {
          E.marks(svg, { look: (opts && opts.look) || A.st.look || 'desk', viz: vizId, host: 'suite' });
        }
      }
      return res;
    };
  }
  AC.DO.engines = open;
  var stage = document.getElementById('stage');
  if (stage && P) P.chip(stage, open);
})();
