/* W16 view: Entity-anchored cohort retention heatmap with maturity boundary, driven by anchor/elapsed/fill_until rows. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, svg;

  function qName(ms) {
    var d = new Date(ms);
    return d.getUTCFullYear() + ' Q' + (Math.floor(d.getUTCMonth() / 3) + 1);
  }

  function tone(frac, dark) {
    var f = Math.max(0, Math.min(1, frac || 0));
    if (dark) {
      var r = Math.round(24 + f * 69), g = Math.round(38 + f * 189), b = Math.round(68 + f * 87);
      return 'rgb(' + r + ',' + g + ',' + b + ')';
    }
    var r2 = Math.round(238 - f * 204), g2 = Math.round(244 - f * 126), b2 = Math.round(241 - f * 165);
    return 'rgb(' + r2 + ',' + g2 + ',' + b2 + ')';
  }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', metric = L.P.metric;
    var cohorts = L.domain('orders', 'cohort_q');
    var ages = L.domain('orders', 'age_q');
    var mat = L.maturity('orders', 'age_q');
    var cells = L.cells('orders', ['cohort_q', 'age_q'], ['active_states', 'cohort_size', 'retention', 'sales', 'sales_per_state']);
    var by = {};
    cells.forEach(function (c) { by[c.cohort_q + '|' + c.age_q] = c; });
    var maxM = Math.max.apply(null, cells.map(function (c) { return c[metric] || 0; }).concat([1]));
    var observedZeros = cells.filter(function (c) { return c._filled_active_states; }).length;
    var futureSkipped = cohorts.length * ages.length - cells.length;

    var lw = 118, cw = Math.max(36, Math.min(54, Math.floor((Math.max(660, viz.clientWidth - 40) - lw - 24) / Math.max(1, ages.length))));
    var ch = 36, top = 74, W = lw + ages.length * cw + 28, H = top + cohorts.length * ch + 44;

    if (!svg) { svg = h('svg', {}); viz.appendChild(svg); }
    svg.innerHTML = '';
    svg.setAttribute('width', W); svg.setAttribute('height', H);

    /* subtle hatch pattern for unobserved future horizon */
    var defs = svg.appendChild(h('defs', {}));
    var pat = defs.appendChild(h('pattern', { id: 'fut-hatch', width: 8, height: 8, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }));
    pat.appendChild(h('line', { x1: 0, y1: 0, x2: 0, y2: 8, stroke: dark ? 'rgba(150,175,230,.22)' : 'rgba(110,120,135,.22)', 'stroke-width': 2 }));

    svg.appendChild(h('text', { class: 'ink', x: 14, y: 24, 'font-size': 15, 'font-weight': 650, text: cohorts.length + ' state entry cohorts · ' + observedZeros + ' observed 0% gaps vs ' + futureSkipped + ' unobserved future cells' }));
    svg.appendChild(h('text', { class: 'ink2', x: 14, y: 41, 'font-size': 11, text: 'fields.csv: kind=anchor (cohort_q), kind=elapsed (age_q, fill_until=observed) · measures.csv: then=at keep=0 (cohort_size)' }));

    ages.forEach(function (a, ai) {
      svg.appendChild(h('text', { class: 'ink2', x: lw + ai * cw + cw / 2, y: top - 10, 'text-anchor': 'middle', 'font-size': 10, 'font-weight': a === 0 ? 700 : 400, text: 'Q+' + a }));
    });

    cohorts.forEach(function (cq, ci) {
      var y = top + ci * ch, lim = mat.get(String(cq)), c0 = by[cq + '|0'];
      svg.appendChild(h('text', { class: 'ink', x: lw - 10, y: y + ch / 2 + 4, 'text-anchor': 'end', 'font-size': 11, 'font-weight': 600, text: qName(cq) + ' (n=' + (c0 ? c0.cohort_size : 0) + ')' }));
      ages.forEach(function (a, ai) {
        var x = lw + ai * cw, c = by[cq + '|' + a];
        if (a > lim) {
          if (L.P.horizon === 'hatch') {
            var fr = h('rect', { x: x + 2, y: y + 2, width: cw - 4, height: ch - 4, rx: 4, fill: 'url(#fut-hatch)', stroke: dark ? 'rgba(140,165,220,.14)' : '#e2e5ea' });
            fr.addEventListener('pointerenter', function (e) { S.tip(e, '<b>' + qName(cq) + ' · Q+' + a + '</b><br><i>Unobserved future period (cohort maturity stops at Q+' + lim + ')</i><span class="lin">fields.csv fill_until=observed prevents fake 0% cliffs</span>'); });
            fr.addEventListener('pointerleave', function () { S.hide(); });
            svg.appendChild(fr);
          }
          return;
        }
        var val = c ? c[metric] : 0, frac = metric === 'retention' ? (val || 0) : (val || 0) / maxM;
        var g = h('g', { tabindex: '0', 'aria-label': qName(cq) + ' Q+' + a });
        g.appendChild(h('rect', { x: x + 2, y: y + 2, width: cw - 4, height: ch - 4, rx: 4, fill: c && c._filled_active_states ? (dark ? 'rgba(255,139,92,.18)' : '#fbeae4') : tone(frac, dark), stroke: c && c._filled_active_states ? (dark ? '#ff8b5c' : '#d47b5c') : 'none', 'stroke-width': 1 }));
        var txt = metric === 'retention' ? Math.round((val || 0) * 100) + '%' : metric === 'sales' ? UI.money(val || 0, 0) : String(val || 0);
        g.appendChild(h('text', { x: x + cw / 2, y: y + ch / 2 + 4, 'text-anchor': 'middle', 'font-size': 10, 'font-weight': a === 0 ? 700 : 500, fill: frac > 0.55 ? '#fff' : (dark ? '#e8ecf5' : '#1d2025'), text: txt }));
        g.addEventListener('pointerenter', function (e) {
          S.snd.tick();
          S.tip(e, '<b>Cohort ' + qName(cq) + ' · Q+' + a + '</b>' +
            '<br>Active states: <b>' + (c ? c.active_states : 0) + ' / ' + (c ? c.cohort_size : 0) + '</b> (' + ((c ? c.retention : 0) * 100).toFixed(1) + '%)' +
            (c && c._filled_active_states ? '<br><i>Observed zero activity (inside maturity horizon Q+' + lim + ')</i>' : '') +
            '<br>Cohort sales: ' + UI.money(c ? c.sales : 0, 1) + ' (' + UI.money(c ? c.sales_per_state : 0, 1) + ' / cohort state)' +
            '<span class="lin">fields.csv: anchor cohort_q + elapsed age_q (fill_until=observed) · measures.csv: then=at keep=0</span>');
        });
        g.addEventListener('pointerleave', function () { S.hide(); });
        svg.appendChild(g);
      });
    });
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
