/* W13 view: Pareto 80/20 concentration curve, 100% driven by running=* rows in measures.csv. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, svg;

  function activeFilters() {
    return L.P.scope && L.P.scope !== 'all' ? [{ field: 'category', in: [L.P.scope] }] : [];
  }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', W = Math.max(620, viz.clientWidth - 28), H = Math.max(420, viz.clientHeight - 34);
    var flt = activeFilters(), byRank = L.P.scale_mode === 'rank', tgt = +L.P.target / 100;
    var pts = L.cells('orders', ['product'], ['sales', 'cum_sales', 'cum_share', 'prod_rank', 'prod_pct', 'in_pareto'], flt);
    pts.sort(function (a, b) { return a.prod_rank - b.prod_rank; });
    var cc = L.at('orders', [], 'cross_count', flt).get('') || 0;
    var cs = L.at('orders', [], 'cross_share', flt).get('');
    var cross = pts[cc - 1] || pts[pts.length - 1];
    var total = pts.length ? pts[pts.length - 1].cum_sales : 0;

    var pad = { l: 58, r: 28, t: 54, b: 48 };
    var x = UI.lin(0, byRank ? Math.max(1, pts.length) : 1, pad.l, W - pad.r);
    var y = UI.lin(0, 1, H - pad.b, pad.t);
    var accent = dark ? '#5be39b' : '#1b7a4a', ink = dark ? '#5d8bff' : '#2f6fe4', warn = dark ? '#ff8b5c' : '#c7461d';

    if (!svg) { svg = h('svg', {}); viz.appendChild(svg); }
    svg.innerHTML = '';
    svg.setAttribute('width', W); svg.setAttribute('height', H);

    var headline = cc + ' of ' + pts.length + ' products (' + ((cs || 0) * 100).toFixed(1) + '%) drive ' + L.P.target + '% of ' +
      (L.P.scope === 'all' ? 'Superstore' : L.P.scope) + ' sales (' + UI.money(total, 1) + ')';
    svg.appendChild(h('text', { class: 'ink', x: pad.l, y: 24, 'font-size': 15, 'font-weight': 650, text: headline }));
    svg.appendChild(h('text', { class: 'ink2', x: pad.l, y: 41, 'font-size': 11, text: 'Sorted descending by sales via measures.csv (running=share, rank_pct, in_pareto) · move pointer along curve to inspect any product' }));

    /* grid + axes */
    [0, 0.2, 0.4, 0.6, 0.8, 1].forEach(function (v) {
      svg.appendChild(h('line', { class: 'grid', x1: pad.l, x2: W - pad.r, y1: y(v), y2: y(v) }));
      svg.appendChild(h('text', { class: 'ink2', x: pad.l - 8, y: y(v) + 4, 'text-anchor': 'end', 'font-size': 10, text: Math.round(v * 100) + '%' }));
    });
    var xTicks = byRank ? [0, Math.round(pts.length * 0.25), Math.round(pts.length * 0.5), Math.round(pts.length * 0.75), pts.length] : [0, 0.2, 0.4, 0.6, 0.8, 1];
    xTicks.forEach(function (v) {
      svg.appendChild(h('line', { class: 'grid', x1: x(v), x2: x(v), y1: pad.t, y2: H - pad.b }));
      svg.appendChild(h('text', { class: 'ink2', x: x(v), y: H - pad.b + 16, 'text-anchor': 'middle', 'font-size': 10, text: byRank ? UI.num(v) : Math.round(v * 100) + '%' }));
    });
    svg.appendChild(h('text', { class: 'ink2', x: (pad.l + W - pad.r) / 2, y: H - 12, 'text-anchor': 'middle', 'font-size': 11, text: byRank ? 'Product rank (1 = highest sales)' : 'Share of products (sorted highest to lowest sales)' }));
    /* equality diagonal */
    svg.appendChild(h('line', { x1: x(0), y1: y(0), x2: x(byRank ? pts.length : 1), y2: y(1), stroke: dark ? 'rgba(180,195,230,.22)' : '#cfd4dc', 'stroke-dasharray': '4 4' }));

    /* downsample polyline cleanly to <= 360 segments while preserving the exact crossing point */
    var step = Math.max(1, Math.floor(pts.length / 320)), sampled = [];
    for (var i = 0; i < pts.length; i += step) sampled.push(pts[i]);
    if (cross && sampled.indexOf(cross) < 0) sampled.push(cross);
    if (pts.length && sampled[sampled.length - 1] !== pts[pts.length - 1]) sampled.push(pts[pts.length - 1]);
    sampled.sort(function (a, b) { return a.prod_rank - b.prod_rank; });

    var px = function (p) { return x(byRank ? p.prod_rank : p.prod_pct); };
    var layers = L.rows('layers', 'w13').slice().sort(function (a, b) { return a.layer - b.layer; });
    layers.forEach(function (ly) {
      if (ly.mark === 'area' && cross) {
        var inPts = sampled.filter(function (p) { return p.prod_rank <= cross.prod_rank; });
        var ad = 'M' + x(0).toFixed(1) + ',' + y(0).toFixed(1) + inPts.map(function (p) { return 'L' + px(p).toFixed(1) + ',' + y(p.cum_share).toFixed(1); }).join('') +
          'L' + px(cross).toFixed(1) + ',' + y(0).toFixed(1) + 'Z';
        svg.appendChild(h('path', { d: ad, fill: accent, opacity: dark ? 0.16 : 0.13 }));
      } else if (ly.mark === 'curve' && sampled.length) {
        var cd = 'M' + x(0).toFixed(1) + ',' + y(0).toFixed(1) + sampled.map(function (p) { return 'L' + px(p).toFixed(1) + ',' + y(p.cum_share).toFixed(1); }).join('');
        svg.appendChild(h('path', { d: cd, fill: 'none', stroke: ink, 'stroke-width': 2.2, 'stroke-linejoin': 'round' }));
      } else if (ly.mark === 'ref_h') {
        svg.appendChild(h('line', { x1: pad.l, x2: W - pad.r, y1: y(tgt), y2: y(tgt), stroke: warn, 'stroke-dasharray': '5 4', 'stroke-width': 1.2 }));
        svg.appendChild(h('text', { x: W - pad.r - 4, y: y(tgt) - 5, 'text-anchor': 'end', 'font-size': 10, fill: warn, text: L.P.target + '% target' }));
      } else if (ly.mark === 'ref_v' && cross) {
        svg.appendChild(h('line', { x1: px(cross), x2: px(cross), y1: y(cross.cum_share), y2: y(0), stroke: accent, 'stroke-dasharray': '4 3', 'stroke-width': 1.2 }));
      } else if (ly.mark === 'cross_dot' && cross) {
        svg.appendChild(h('circle', { cx: px(cross), cy: y(cross.cum_share), r: 5.5, fill: accent, stroke: dark ? '#0b0f1c' : '#fff', 'stroke-width': 2 }));
        svg.appendChild(h('text', { x: px(cross) + 10, y: y(cross.cum_share) + 14, 'font-size': 11, 'font-weight': 650, fill: accent, text: '#' + cross.prod_rank + ' (' + ((cs || 0) * 100).toFixed(1) + '% of products)' }));
      }
    });

    /* interactive crosshair */
    var guide = svg.appendChild(h('line', { x1: 0, x2: 0, y1: pad.t, y2: H - pad.b, stroke: ink, opacity: 0, 'stroke-dasharray': '2 3', 'pointer-events': 'none' }));
    var dot = svg.appendChild(h('circle', { r: 4.5, fill: ink, stroke: dark ? '#0b0f1c' : '#fff', 'stroke-width': 1.5, opacity: 0, 'pointer-events': 'none' }));
    var catchRect = h('rect', { x: pad.l, y: pad.t, width: W - pad.l - pad.r, height: H - pad.t - pad.b, fill: 'transparent', style: 'cursor:crosshair' });
    catchRect.addEventListener('pointermove', function (e) {
      var rect = svg.getBoundingClientRect(), mx = e.clientX - rect.left;
      var frac = Math.max(0, Math.min(1, (mx - pad.l) / Math.max(1, W - pad.l - pad.r)));
      var idx = Math.min(pts.length - 1, Math.max(0, Math.round(frac * (pts.length - 1))));
      var p = pts[idx]; if (!p) return;
      var cx = px(p), cy = y(p.cum_share);
      guide.setAttribute('x1', cx); guide.setAttribute('x2', cx); guide.setAttribute('opacity', 0.55);
      dot.setAttribute('cx', cx); dot.setAttribute('cy', cy); dot.setAttribute('opacity', 1);
      S.tip(e, '<b>#' + p.prod_rank + ' · ' + p.product.slice(0, 56) + '</b><br>Product sales: ' + UI.money(p.sales, 2) +
        '<br>Cumulative: ' + UI.money(p.cum_sales, 1) + ' (<b>' + (p.cum_share * 100).toFixed(2) + '%</b>)' +
        '<br>Percentile: top ' + (p.prod_pct * 100).toFixed(2) + '% · ' + (p.in_pareto ? '<b style="color:' + accent + '">Inside ' + L.P.target + '% core</b>' : 'Long tail') +
        '<span class="lin">measures.csv: running=share / rank_pct / in_pareto across product (target=' + L.P.target + '%)</span>');
    });
    catchRect.addEventListener('pointerleave', function () { guide.setAttribute('opacity', 0); dot.setAttribute('opacity', 0); S.hide(); });
    svg.appendChild(catchRect);
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
