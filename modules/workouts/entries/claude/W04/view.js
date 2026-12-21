/* W04 view: proportional brushing. Sales by sub-category with the top N products' part lit; the sort control picks
   the key list (sort.csv) and the bar mode (layers.csv) together, and the same bars morph between modes. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, svg, bars = {}, hoverSub = null;
  var CAT_A = { Furniture: '#4e79a7', 'Office Supplies': '#59a14f', Technology: '#b07aa1' };
  var CAT_B = { Furniture: '#5d8bff', 'Office Supplies': '#5be39b', Technology: '#d08cff' };

  function on(ly) { if (!ly.when) return true; var p = ly.when.split('='); return String(L.P[p[0]]) === p[1]; }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', W = Math.max(640, viz.clientWidth - 24), pal = dark ? CAT_B : CAT_A;
    var subs = L.order('orders', 'sub_category', 'w04');
    var cells = L.cells('orders', ['sub_category'], ['sales', 'topn_sales', 'rest_sales', 'topn_share', 'products']), by = {};
    cells.forEach(function (c) { by[c.sub_category] = c; });
    var cat = {}; var cc = L.col('orders', 'category'), sc = L.col('orders', 'sub_category'); for (var i = 0; i < sc.length; i++) cat[sc[i]] = cc[i];
    var share = L.P.sort === 'share', lw = 120, rw = 90, top = 34, rh = Math.max(24, Math.min(36, (viz.clientHeight - 90) / subs.length));
    var maxS = UI.nice(Math.max.apply(null, cells.map(function (c) { return c.sales; })));
    var x = UI.lin(0, share ? 1 : maxS, lw, W - rw);
    if (!svg) { svg = h('svg', {}); viz.appendChild(svg); }
    svg.setAttribute('width', W + 24); svg.setAttribute('height', top + subs.length * rh + 40);
    var head = svg.querySelector('.head') || svg.appendChild(h('text', { class: 'head ink2', x: 4, y: 16, 'font-size': 12 }));
    head.textContent = (share ? 'Top ' + L.P.n + ' products as a share of each sub-category, sorted by that share' : 'Sales by sub-category; the lit part is the top ' + L.P.n + ' products, sorted by total') + ' · hover a bar for the products';
    var layers = L.rows('layers', 'w04').filter(on);
    var easing = S.reduced() ? 'none' : 'all .6s cubic-bezier(.2,' + (dark ? '1.3' : '1') + ',.4,1)';
    subs.forEach(function (s, k) {
      var c = by[s], y = top + k * rh, col = pal[cat[s]] || '#888', b = bars[s];
      if (!b) {
        b = bars[s] = { g: h('g', { tabindex: '0', 'aria-label': s }) };
        b.lab = b.g.appendChild(h('text', { class: 'ink', x: lw - 8, y: rh / 2 + 4, 'text-anchor': 'end', 'font-size': 12 }));
        b.rest = b.g.appendChild(h('rect', { x: lw, y: 3, height: rh - 8, rx: dark ? 3 : 0 }));
        b.top = b.g.appendChild(h('rect', { x: lw, y: 3, height: rh - 8, rx: dark ? 3 : 0 }));
        b.val = b.g.appendChild(h('text', { class: 'ink2', y: rh / 2 + 4, 'font-size': 11 }));
        b.g.addEventListener('pointerenter', function (e) { hoverSub = s; S.snd.tick(); tip(e, s); dim(); });
        b.g.addEventListener('pointermove', function (e) { tip(e, s); });
        b.g.addEventListener('pointerleave', function () { hoverSub = null; S.hide(); dim(); });
        b.g.style.transform = 'translate(0px,' + y + 'px)';
        svg.appendChild(b.g);
      }
      b.g.style.transition = easing; b.top.style.transition = easing; b.rest.style.transition = easing; b.val.style.transition = easing;
      b.g.style.transform = 'translate(0px,' + y + 'px)';
      b.lab.textContent = s;
      layers.forEach(function (ly) {
        if (ly.mark === 'bar') {
          var tv = share ? c.topn_share : c.topn_sales, all = share ? 1 : c.sales;
          b.top.setAttribute('width', Math.max(0, x(tv) - x(0))); b.top.setAttribute('fill', col);
          b.rest.setAttribute('x', x(tv)); b.rest.setAttribute('width', Math.max(0, x(all) - x(tv))); b.rest.setAttribute('fill', col); b.rest.setAttribute('opacity', dark ? .26 : .22);
        }
        if (ly.mark === 'text') {
          var end = share ? x(1) : x(c.sales);
          b.val.setAttribute('x', end + 6); b.val.textContent = share ? Math.round(c.topn_share * 100) + '%' : UI.money(c.sales, 0);
          if (share) { b.val.setAttribute('x', x(c.topn_share) + 6 < x(1) - 40 ? x(1) + 6 : x(1) + 6); b.val.textContent = Math.round(c.topn_share * 100) + '% top ' + L.P.n; }
        }
      });
    });
    /* axis + legend */
    svg.querySelectorAll('.ax').forEach(function (n) { n.remove(); });
    var ticks = share ? [0, .25, .5, .75, 1] : [0, maxS / 4, maxS / 2, maxS * 3 / 4, maxS], yb = top + subs.length * rh + 4;
    ticks.forEach(function (t) { svg.appendChild(h('text', { class: 'ax ink2', x: x(t), y: yb + 12, 'text-anchor': 'middle', 'font-size': 10, text: share ? Math.round(t * 100) + '%' : UI.money(t, 0) })); svg.insertBefore(h('line', { class: 'ax grid', x1: x(t), x2: x(t), y1: top, y2: yb }), svg.firstChild); });
    Object.keys(pal).forEach(function (k2, i) { svg.appendChild(h('rect', { class: 'ax', x: lw + i * 140, y: yb + 22, width: 10, height: 10, fill: pal[k2] })); svg.appendChild(h('text', { class: 'ax ink2', x: lw + 14 + i * 140, y: yb + 31, 'font-size': 11, text: k2 })); });
    dim();
  }

  function dim() { Object.keys(bars).forEach(function (s) { bars[s].g.classList.toggle('dimmed', hoverSub != null && hoverSub !== s); }); }

  function tip(e, s) {
    var per = L.at('orders', ['sub_category', 'product'], 'sales'), list = [];
    per.forEach(function (v, k) { var p = k.split(L.SEP); if (p[0] === s) list.push([p[1], v]); });
    list.sort(function (a, b) { return b[1] - a[1]; });
    var c = L.cells('orders', ['sub_category'], ['sales', 'topn_sales', 'topn_share', 'products']).filter(function (r) { return r.sub_category === s; })[0], n = +L.P.n;
    S.tip(e, '<b>' + s + '</b><br>Sales ' + UI.money(c.sales, 1) + ' from ' + c.products + ' products<br>Top ' + n + ': ' + UI.money(c.topn_sales, 1) + ' (' + Math.round(c.topn_share * 100) + '%)' +
      '<ol style="margin:4px 0 0 16px;padding:0">' + list.slice(0, Math.min(n, 8)).map(function (p) { return '<li>' + p[0].slice(0, 46) + ' · ' + UI.money(p[1], 1) + '</li>'; }).join('') + (n > 8 ? '<li>…</li>' : '') + '</ol>' +
      '<span class="lin">Top N sales = sales per product, keep the top ' + n + ', add up (measures.csv: then sum across product, keep top {n})</span>');
  }

  S = UI.Shell(L, { WK: WK, draw: function () { if (S && S.look() !== draw._look) { draw._look = S.look(); S.viz.innerHTML = ''; svg = null; bars = {}; } draw(); } });
  draw._look = S.look();
  draw();
})();
