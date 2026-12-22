/* W14 view: Dynamic Top N + Pinned All Others, driven by kind=topn in fields.csv and sort.csv. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, svg;

  function activeFilters() {
    if (!L.P.year_filter || L.P.year_filter === 'all') return [];
    return [{ field: 'year', in: [Date.UTC(+L.P.year_filter, 0, 1)] }];
  }

  function fmtVal(m, v) {
    if (m === 'orders_n') return UI.num(v, 0) + ' orders';
    if (m === 'avg_order') return UI.money(v, 2) + ' / order';
    return UI.money(v, 1);
  }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', W = Math.max(620, viz.clientWidth - 28);
    var flt = activeFilters(), metric = L.P.rank_by;
    var ord = L.order('orders', 'state_topn', 'w14', flt);
    var cells = L.cells('orders', ['state_topn'], ['sales', 'orders_n', 'avg_order', 'states_n', 'share'], flt), by = {};
    cells.forEach(function (c) { by[c.state_topn] = c; });
    var meta = L.bucketMeta('orders', 'state_topn', flt);

    var lw = 165, rw = 148, top = 56, rh = 34, H = top + ord.length * rh + 46;
    var maxV = UI.nice(Math.max.apply(null, cells.map(function (c) { return c[metric] || 0; }).concat([1])));
    var x = UI.lin(0, maxV, lw, W - rw);
    var topCol = dark ? '#5d8bff' : '#2f6fe4', otherCol = dark ? '#8b95ad' : '#6c7585';

    if (!svg) { svg = h('svg', {}); viz.appendChild(svg); }
    svg.innerHTML = '';
    svg.setAttribute('width', W); svg.setAttribute('height', H);

    var head = 'Top ' + L.P.n + ' states' + (meta.hasOther ? ' + All Others (' + meta.otherCount + ' states)' : '') +
      ' by ' + (metric === 'sales' ? 'Total Sales' : metric === 'orders_n' ? 'Order Count' : 'Avg Order Size') +
      (L.P.year_filter === 'all' ? ' · 2020–2023' : ' · ' + L.P.year_filter);
    svg.appendChild(h('text', { class: 'ink', x: 14, y: 24, 'font-size': 15, 'font-weight': 650, text: head }));
    svg.appendChild(h('text', { class: 'ink2', x: 14, y: 41, 'font-size': 11, text: 'fields.csv kind=topn re-aggregates raw rows under active filters and pins All Others without a +0/1 sort pill' }));

    [0, 0.25, 0.5, 0.75, 1].forEach(function (f) {
      var v = maxV * f;
      svg.appendChild(h('line', { class: 'grid', x1: x(v), x2: x(v), y1: top - 4, y2: top + ord.length * rh }));
      svg.appendChild(h('text', { class: 'ink2', x: x(v), y: top + ord.length * rh + 16, 'text-anchor': 'middle', 'font-size': 10, text: metric === 'orders_n' ? UI.num(v, 0) : UI.money(v, 0) }));
    });

    ord.forEach(function (name, idx) {
      var c = by[name], y = top + idx * rh, isO = !!c._is_other;
      if (isO && idx > 0) {
        svg.appendChild(h('line', { x1: 14, x2: W - 14, y1: y - 3, y2: y - 3, stroke: dark ? 'rgba(150,180,255,.3)' : '#cfd4dc', 'stroke-dasharray': '4 3' }));
      }
      var g = h('g', { tabindex: '0', 'aria-label': name });
      var labTxt = isO ? name + ' (' + c.states_n + ')' : '#' + (L.P.pin === 'first' && meta.hasOther ? idx : idx + 1) + ' ' + name;
      g.appendChild(h('text', { class: 'ink', x: lw - 10, y: y + rh / 2 + 4, 'text-anchor': 'end', 'font-size': 12, 'font-weight': isO ? 700 : 500, text: labTxt }));
      var bw = Math.max(2, x(c[metric] || 0) - x(0));
      g.appendChild(h('rect', { x: lw, y: y + 5, width: bw, height: rh - 12, rx: dark ? 4 : 2, fill: isO ? otherCol : topCol, opacity: isO ? 0.72 : 0.92 }));
      g.appendChild(h('text', { class: 'ink2', x: lw + bw + 8, y: y + rh / 2 + 4, 'font-size': 11, text: fmtVal(metric, c[metric]) + ' · ' + (c.share * 100).toFixed(1) + '%' }));
      g.addEventListener('pointerenter', function (e) { S.snd.tick(); tip(e, c, meta); });
      g.addEventListener('pointermove', function (e) { tip(e, c, meta); });
      g.addEventListener('pointerleave', function () { S.hide(); });
      svg.appendChild(g);
    });
  }

  function tip(e, c, meta) {
    var extra = '';
    if (c._is_other) {
      extra = '<br><b>Folded states (' + c.states_n + '):</b> next 5 are ' +
        meta.rest.slice(0, 5).map(function (p) { return p[0]; }).join(', ') + (meta.rest.length > 5 ? ', …' : '');
    }
    S.tip(e, '<b>' + c.state_topn + (c._is_other ? ' (' + c.states_n + ' states)' : '') + '</b>' +
      '<br>Sales: ' + UI.money(c.sales, 2) + ' (' + (c.share * 100).toFixed(2) + '% of total)' +
      '<br>Orders: ' + UI.num(c.orders_n, 0) + ' · Weighted avg order: <b>' + UI.money(c.avg_order, 2) + '</b>' + extra +
      '<span class="lin">fields.csv: kind=topn from=state by=' + L.P.rank_by + ' keep=' + L.P.n + ' pin=' + L.P.pin + '</span>');
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
