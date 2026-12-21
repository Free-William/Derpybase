/* W01 view: small multiples of Sales (Modified) by quarter, one panel per state, drawn from layers.csv rows. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, panels = {}, svg, hoverQ = null;
  var GREY = '#898989', RED = '#c00000';

  function qName(ms) { var d = new Date(ms); return 'Q' + (Math.floor(d.getUTCMonth() / 3) + 1) + ' ' + d.getUTCFullYear(); }

  function draw(animate) {
    var viz = S.viz, W = Math.max(480, viz.clientWidth - 24), cols = Math.max(1, +L.P.cols), dark = S.look() === 'b';
    var quarters = L.domain('orders', 'quarter'), lastQ = quarters[quarters.length - 1];
    var cells = L.cells('orders', ['state', 'quarter'], ['sales_mod', 'threshold', 'above']);
    var states = L.order('orders', 'state', 'w01'), urg = L.at('orders', ['state'], 'urgent'), cnt = L.at('orders', ['state'], 'above_count');
    var shown = states.filter(function (s) { return L.P.show === 'all' || urg.get(String(s)) === 1; });
    var byState = {}; cells.forEach(function (c) { (byState[c.state] = byState[c.state] || []).push(c); });
    var layers = L.rows('layers', 'w01').slice().sort(function (a, b) { return a.layer - b.layer; });
    var gap = 14, pw = (W - gap * (cols - 1)) / cols, ph = Math.max(110, Math.min(170, pw * 0.42)), head = 26;
    var rowsN = Math.ceil(shown.length / cols), H = rowsN * (ph + head + gap) + 40;
    var gmax = 0; cells.forEach(function (c) { if (shown.indexOf(c.state) >= 0) gmax = Math.max(gmax, c.sales_mod || 0, c.threshold || 0); });

    if (!svg) { svg = h('svg', { id: 'sm' }); viz.appendChild(svg); }
    svg.setAttribute('width', W + 24); svg.setAttribute('height', H);
    var keep = {};
    shown.forEach(function (st, i) {
      keep[st] = 1;
      var col = i % cols, row = Math.floor(i / cols), x = 12 + col * (pw + gap), y = 30 + row * (ph + head + gap);
      var p = panels[st];
      if (!p) {
        p = panels[st] = h('g', { class: 'panel', tabindex: '0', 'aria-label': st });
        p.style.transform = 'translate(' + x + 'px,' + (y + 30) + 'px)'; p.style.opacity = '0';
        svg.appendChild(p);
      }
      p.style.transition = S.reduced() ? 'none' : 'transform .55s cubic-bezier(.2,' + (dark ? '1.25' : '1') + ',.4,1), opacity .35s';
      requestAnimationFrame(function () { p.style.transform = 'translate(' + x + 'px,' + y + 'px)'; p.style.opacity = '1'; });
      panel(p, st, byState[st] || [], quarters, lastQ, pw, ph, head, gmax, layers, urg.get(String(st)) === 1, cnt.get(String(st)) || 0, dark);
    });
    Object.keys(panels).forEach(function (st) { if (!keep[st]) { panels[st].remove(); delete panels[st]; } });
    var note = svg.querySelector('.count') || svg.appendChild(h('text', { class: 'count ink2', x: 12, y: 18, 'font-size': 12 }));
    note.textContent = shown.length + ' of ' + states.length + ' states · sorted by urgent, then quarters above the threshold · right-click or Q for the pocket';
  }

  function panel(p, st, cs, quarters, lastQ, pw, ph, head, gmax, layers, isUrgent, nAbove, dark) {
    p.innerHTML = '';
    cs.sort(function (a, b) { return a.quarter - b.quarter; });
    var max = L.P.axis === 'shared' ? gmax : Math.max.apply(null, cs.map(function (c) { return Math.max(c.sales_mod || 0, c.threshold || 0); }).concat([1]));
    max = UI.nice(max * 1.05);
    var x = UI.lin(0, quarters.length - 1, 8, pw - 8), y = UI.lin(0, max, head + ph - 4, head + 6);
    var qi = {}; quarters.forEach(function (q, i) { qi[q] = i; });
    var grey = dark ? '#9aa4ba' : GREY, red = dark ? '#ff4d5e' : RED;
    p.appendChild(h('rect', { class: 'pbg', x: 0, y: 0, width: pw, height: head + ph, rx: 6, fill: dark ? 'rgba(93,139,255,.07)' : 'rgba(0,0,0,.025)' }));
    p.appendChild(h('text', { class: 'ink', x: 8, y: 17, 'font-size': 13, 'font-weight': 650, text: st }));
    var badge = (isUrgent ? 'URGENT · ' : '') + nAbove + ' above';
    p.appendChild(h('text', { x: pw - 8, y: 17, 'text-anchor': 'end', 'font-size': 11, 'font-weight': isUrgent ? 700 : 400, fill: isUrgent ? red : grey, text: badge }));
    p.appendChild(h('line', { class: 'grid', x1: 8, x2: pw - 8, y1: y(0), y2: y(0) }));
    p.appendChild(h('text', { class: 'ink2', x: 8, y: head + 12, 'font-size': 9, text: UI.money(max, 0) }));
    var thr = cs.length ? cs[0].threshold : null;
    layers.forEach(function (ly) {
      if (ly.mark === 'band' && isUrgent) {
        var last = cs.filter(function (c) { return c.quarter === lastQ; })[0];
        if (last) p.appendChild(h('rect', { x: x(qi[lastQ]) - 9, y: head + 4, width: 18, height: ph - 8, rx: 4, fill: red, opacity: dark ? .22 : .14 }));
      } else if (ly.mark === 'ref' && thr != null) {
        p.appendChild(h('line', { x1: 8, x2: pw - 8, y1: y(thr), y2: y(thr), stroke: grey, 'stroke-dasharray': '4 3', 'stroke-width': 1 }));
        p.appendChild(h('text', { x: pw - 8, y: y(thr) - 3, 'text-anchor': 'end', 'font-size': 9, fill: grey, text: 'threshold ' + UI.money(thr) }));
      } else if (ly.mark === 'line') {
        var d = cs.map(function (c, i) { return (i ? 'L' : 'M') + x(qi[c.quarter]).toFixed(1) + ',' + y(c[ly.y] || 0).toFixed(1); }).join('');
        var path = h('path', { d: d, fill: 'none', stroke: grey, 'stroke-width': 1.6, 'stroke-linejoin': 'round' });
        if (dark) path.setAttribute('filter', 'drop-shadow(0 0 3px rgba(160,180,255,.5))');
        p.appendChild(path);
        if (!S.reduced()) { var len = path.getTotalLength ? path.getTotalLength() : 0; if (len) { path.style.strokeDasharray = len; path.style.strokeDashoffset = len; path.style.transition = 'stroke-dashoffset .9s ease-out'; requestAnimationFrame(function () { path.style.strokeDashoffset = 0; }); } }
      } else if (ly.mark === 'dot') {
        cs.forEach(function (c) { if (c[ly.when] === 1) p.appendChild(h('circle', { cx: x(qi[c.quarter]), cy: y(c[ly.y]), r: dark ? 4.2 : 3.6, fill: red, stroke: dark ? '#0b0f1c' : '#fff', 'stroke-width': 1 })); });
      }
    });
    /* hover catchers: one per quarter, linked across every panel */
    cs.forEach(function (c) {
      var cx = x(qi[c.quarter]), r = h('rect', { x: cx - (pw / quarters.length) / 2, y: head, width: pw / quarters.length, height: ph, fill: 'transparent' });
      r.addEventListener('pointerenter', function (e) { link(c.quarter); S.snd.tick(); tipFor(e, st, c); });
      r.addEventListener('pointermove', function (e) { tipFor(e, st, c); });
      r.addEventListener('pointerleave', function () { link(null); S.hide(); });
      p.appendChild(r);
    });
    p.appendChild(h('line', { class: 'qline', 'data-q': '', x1: 0, x2: 0, y1: head + 2, y2: head + ph - 2, stroke: dark ? '#9fb6ff' : '#2f6fe4', 'stroke-width': 1, opacity: 0, 'pointer-events': 'none' }));
    p._x = function (q) { return x(qi[q]); };
  }

  function link(q) {   /* one quarter lit in every panel: Tableau needs a highlight action for this */
    hoverQ = q;
    Object.keys(panels).forEach(function (st) { var p = panels[st], l = p.querySelector('.qline'); if (!l) return; if (q == null) l.setAttribute('opacity', 0); else { var xx = p._x(q); l.setAttribute('x1', xx); l.setAttribute('x2', xx); l.setAttribute('opacity', .7); } });
  }

  function tipFor(e, st, c) {
    var raw = L.at('orders', ['state', 'quarter'], 'sales_raw');
    var real = raw.get(st + L.SEP + c.quarter);
    S.tip(e, '<b>' + st + ' · ' + qName(c.quarter) + '</b><br>Sales (Modified): ' + UI.money(c.sales_mod, 2) +
      (c._filled_sales_mod ? ' <i>(no orders: filled with 0)</i>' : '') +
      '<br>Sales: ' + UI.money(real || 0, 2) + '<br>Threshold: ' + UI.money(c.threshold, 2) +
      (c.above === 1 ? '<br><b style="color:#c00000">Above the threshold</b>' : '') +
      '<span class="lin">Sales (Modified) = SUM(Sales) per state and quarter, ×10 under $5,000 · Threshold = 2 × average across quarters (measures.csv)</span>');
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
