/* W15 view: Gap-aware trailing rolling average with complete-window edge guard, driven by window=* in measures.csv. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, svg;

  function mName(ms) {
    var d = new Date(ms);
    return d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0');
  }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', W = Math.max(640, viz.clientWidth - 28), H = Math.max(400, viz.clientHeight - 36);
    var st = L.P.focus_state, span = +L.P.span, isAll = st === 'all';
    var rows = isAll
      ? L.cells('orders', ['month'], ['sales', 'rolling_avg', 'rolling_sum'])
      : L.cells('orders', ['state', 'month'], ['sales', 'rolling_avg', 'rolling_sum']).filter(function (c) { return c.state === st; });
    rows.sort(function (a, b) { return a.month - b.month; });

    var gapCount = rows.filter(function (r) { return r._filled_sales; }).length;
    var heldCount = rows.filter(function (r) { return r.rolling_avg == null; }).length;
    var pad = { l: 64, r: 24, t: 54, b: 46 };
    var maxY = UI.nice(Math.max.apply(null, rows.map(function (r) { return Math.max(r.sales || 0, r.rolling_avg || 0); }).concat([1])) * 1.08);
    var x = UI.lin(0, Math.max(1, rows.length - 1), pad.l + 8, W - pad.r - 8);
    var y = UI.lin(0, maxY, H - pad.b, pad.t);
    var barCol = dark ? 'rgba(93,139,255,.35)' : 'rgba(47,111,228,.26)', lineCol = dark ? '#5be39b' : '#1b7a4a', warn = dark ? '#ff8b5c' : '#c7461d';

    if (!svg) { svg = h('svg', {}); viz.appendChild(svg); }
    svg.innerHTML = '';
    svg.setAttribute('width', W); svg.setAttribute('height', H);

    var head = (isAll ? 'All States' : st) + ' · Trailing ' + span + '-month moving average (' +
      (L.P.edge === 'full' ? heldCount + ' leading months held incomplete' : 'partial leading edge allowed') +
      (gapCount ? ' · ' + gapCount + ' zero-order gap months filled' : '') + ')';
    svg.appendChild(h('text', { class: 'ink', x: pad.l, y: 24, 'font-size': 15, 'font-weight': 650, text: head }));
    svg.appendChild(h('text', { class: 'ink2', x: pad.l, y: 41, 'font-size': 11, text: 'measures.csv: window=avg across=month span=' + span + ' min_periods=' + L.P.edge + ' with fields.csv fill=0' }));

    [0, 0.25, 0.5, 0.75, 1].forEach(function (f) {
      var v = maxY * f;
      svg.appendChild(h('line', { class: 'grid', x1: pad.l, x2: W - pad.r, y1: y(v), y2: y(v) }));
      svg.appendChild(h('text', { class: 'ink2', x: pad.l - 8, y: y(v) + 4, 'text-anchor': 'end', 'font-size': 10, text: UI.money(v, 0) }));
    });

    /* leading incomplete edge band */
    if (heldCount > 0 && rows.length > 1) {
      var ex = x(Math.min(rows.length - 1, heldCount - 0.5));
      svg.appendChild(h('rect', { x: pad.l, y: pad.t, width: Math.max(0, ex - pad.l), height: H - pad.t - pad.b, fill: warn, opacity: dark ? 0.12 : 0.08 }));
      svg.appendChild(h('text', { x: pad.l + 6, y: pad.t + 14, 'font-size': 10, fill: warn, text: 'Held: < ' + span + ' mo' }));
    }

    var bw = Math.max(3, (W - pad.l - pad.r) / Math.max(1, rows.length) * 0.62);
    rows.forEach(function (r, i) {
      var cx = x(i);
      if (i % 6 === 0 || i === rows.length - 1) {
        svg.appendChild(h('text', { class: 'ink2', x: cx, y: H - pad.b + 16, 'text-anchor': 'middle', 'font-size': 10, text: mName(r.month) }));
      }
      var bh = Math.max(0, y(0) - y(r.sales || 0));
      svg.appendChild(h('rect', { x: cx - bw / 2, y: y(r.sales || 0), width: bw, height: bh, rx: 1.5, fill: barCol }));
      if (r._filled_sales) {
        svg.appendChild(h('circle', { cx: cx, cy: y(0) - 2, r: 3, fill: warn }));
      }
    });

    /* rolling average polyline skipping held nulls */
    var seg = '', started = false;
    rows.forEach(function (r, i) {
      if (r.rolling_avg == null) { started = false; return; }
      seg += (started ? 'L' : 'M') + x(i).toFixed(1) + ',' + y(r.rolling_avg).toFixed(1);
      started = true;
    });
    if (seg) svg.appendChild(h('path', { d: seg, fill: 'none', stroke: lineCol, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }));

    rows.forEach(function (r, i) {
      var cx = x(i);
      if (r.rolling_avg != null) svg.appendChild(h('circle', { cx: cx, cy: y(r.rolling_avg), r: 3, fill: lineCol }));
      var hit = h('rect', { x: cx - bw, y: pad.t, width: bw * 2, height: H - pad.t - pad.b, fill: 'transparent' });
      hit.addEventListener('pointerenter', function (e) {
        S.snd.tick();
        S.tip(e, '<b>' + (isAll ? 'All States' : st) + ' · ' + mName(r.month) + '</b>' +
          '<br>Monthly sales: ' + UI.money(r.sales, 2) + (r._filled_sales ? ' <i>(no orders — filled 0)</i>' : '') +
          '<br>Trailing ' + span + '-mo avg: <b>' + (r.rolling_avg == null ? 'Held (< ' + span + ' months)' : UI.money(r.rolling_avg, 2)) + '</b>' +
          (r.rolling_sum != null ? '<br>Trailing ' + span + '-mo sum: ' + UI.money(r.rolling_sum, 1) : '') +
          '<span class="lin">measures.csv: window=avg across=month span=' + span + ' min_periods=' + L.P.edge + '</span>');
      });
      hit.addEventListener('pointerleave', function () { S.hide(); });
      svg.appendChild(hit);
    });
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
