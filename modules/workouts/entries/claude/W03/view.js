/* W03 view: John Snow's 1854 cholera map. Deaths, pumps, density, nearest-pump areas, a buffer you can click to set,
   and two bar charts: average distance to each pump and deaths nearest each pump. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, bg = { key: '' }, focus = null;
  var PAL_A = ['#4e79a7', '#f28e2b', '#59a14f', '#e15759', '#76b7b2', '#edc948', '#b07aa1', '#9c755f'];
  var PAL_B = ['#5d8bff', '#ffb347', '#5be39b', '#ff5f6d', '#4ee6f0', '#ffe066', '#d08cff', '#c8a27a'];

  function on(ly) { if (!ly.when) return true; var p = ly.when.split('='); return String(L.P[p[0]]) === p[1]; }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', pal = dark ? PAL_B : PAL_A;
    var W = Math.max(720, viz.clientWidth - 16), Hh = Math.max(460, viz.clientHeight - 16), mw = Math.round(W * 0.62), bw = W - mw - 24;
    var P = WK.tables.pumps.data, D = WK.tables.deaths.data, A = WK.tables.places.data;
    var lons = D.lon.concat(P.lon), lats = D.lat.concat(P.lat);
    var lo0 = Math.min.apply(null, lons), lo1 = Math.max.apply(null, lons), la0 = Math.min.apply(null, lats), la1 = Math.max.apply(null, lats);
    var k = Math.cos(51.513 * Math.PI / 180), padM = 0.06, spanX = (lo1 - lo0) * k, spanY = la1 - la0;
    var sc = Math.min((mw - 40) / (spanX * (1 + padM * 2)), (Hh - 40) / (spanY * (1 + padM * 2)));
    var cx = (lo0 + lo1) / 2, cy = (la0 + la1) / 2;
    function X(lon) { return mw / 2 + (lon - cx) * k * sc; }
    function Y(lat) { return Hh / 2 - (lat - cy) * sc; }
    var mPerPx = Layer.metres(cx, cy, cx + 1 / (k * sc), cy);
    viz.innerHTML = '';
    var wrap = h('div', { style: 'position:relative;display:flex;gap:24px;padding:8px' });
    var mapBox = h('div', { style: 'position:relative;width:' + mw + 'px;height:' + Hh + 'px;border-radius:10px;overflow:hidden;' + (dark ? 'background:#0a0f1d;box-shadow:inset 0 0 0 1px rgba(120,160,255,.2)' : 'background:#f1efe8;box-shadow:inset 0 0 0 1px #ddd8cc') });
    var cv = h('canvas', { width: mw, height: Hh, style: 'position:absolute;inset:0' });
    mapBox.appendChild(cv);
    var layers = L.rows('layers', 'w03').slice().sort(function (a, b) { return a.layer - b.layer; });
    paintBackground(cv, layers, X, Y, P, D, pal, dark, mw, Hh);
    var svg = h('svg', { width: mw, height: Hh, style: 'position:absolute;inset:0' });
    var near = L.col('deaths', 'nearest_pump'), dist = L.col('deaths', 'dist_m');
    var ip = {}; P.pump.forEach(function (p, i) { ip[p] = i; });
    layers.forEach(function (ly) {
      if (!on(ly)) return;
      if (ly.mark === 'circle') P.pump.forEach(function (p, i) {
        var r = L.P.buffer / mPerPx;
        svg.appendChild(h('circle', { class: 'mark', cx: X(P.lon[i]), cy: Y(P.lat[i]), r: r, fill: dark ? 'rgba(93,139,255,.08)' : 'rgba(47,111,228,.07)', stroke: dark ? '#9fb6ff' : '#2f6fe4', 'stroke-width': focus === p ? 2.2 : 1, 'stroke-dasharray': '5 4' }));
      });
      if (ly.mark === 'dot') A.loc_id.forEach(function (id, i) {
        var n = A.deaths[i], c = h('circle', { cx: X(A.lon[i]), cy: Y(A.lat[i]), r: 2 + Math.sqrt(n) * 2.1, fill: dark ? 'rgba(255,95,109,.75)' : 'rgba(178,34,34,.72)', stroke: dark ? '#0a0f1d' : '#fff', 'stroke-width': .8 });
        c.addEventListener('pointerenter', function (e) { S.snd.tick(); S.tip(e, '<b>' + n + ' death' + (n > 1 ? 's' : '') + '</b> at address ' + id + '<span class="lin">deaths_aggregate.csv, one circle per address, area by count</span>'); });
        c.addEventListener('pointerleave', S.hide);
        svg.appendChild(c);
      });
      if (ly.mark === 'pump') P.pump.forEach(function (p, i) {
        var g = h('g', { transform: 'translate(' + X(P.lon[i]) + ',' + Y(P.lat[i]) + ')', tabindex: '0', style: 'cursor:pointer' });
        g.appendChild(h('rect', { x: -6, y: -6, width: 12, height: 12, rx: 2, transform: 'rotate(45)', fill: pal[i % pal.length], stroke: dark ? '#fff' : '#1d2025', 'stroke-width': 1.4 }));
        var east = X(P.lon[i]) > mw - 120;
        g.appendChild(h('text', { class: 'ink', x: east ? -10 : 10, y: 4, 'text-anchor': east ? 'end' : 'start', 'font-size': 11, 'font-weight': 650, text: p, style: 'paint-order:stroke;stroke:' + (dark ? '#0a0f1d' : '#f1efe8') + ';stroke-width:3px' }));
        g.addEventListener('pointerenter', function (e) { S.snd.tick(); pumpTip(e, p); });
        g.addEventListener('pointerleave', S.hide);
        g.addEventListener('click', function () { setFocus(p); });
        svg.appendChild(g);
      });
    });
    var inB = L.at('deaths', [], 'in_buffer').get('') || 0, all = L.at('deaths', [], 'deaths_n').get('');
    svg.appendChild(h('text', { class: 'ink', x: 12, y: Hh - 14, 'font-size': 12, text: inB + ' of ' + all + ' deaths (' + Math.round(100 * inB / all) + '%) are within ' + L.P.buffer + ' m of their nearest pump · ' + Math.round(L.at('deaths', [], 'avg_dist').get('')) + ' m on average' }));
    var sb = 100 / mPerPx; svg.appendChild(h('line', { x1: mw - 20 - sb, x2: mw - 20, y1: Hh - 18, y2: Hh - 18, stroke: dark ? '#cfd8ee' : '#1d2025', 'stroke-width': 2 })); svg.appendChild(h('text', { class: 'ink2', x: mw - 20 - sb / 2, y: Hh - 24, 'text-anchor': 'middle', 'font-size': 10, text: '100 m' }));
    mapBox.appendChild(svg);
    wrap.appendChild(mapBox);
    var side = h('div', { style: 'width:' + bw + 'px' });
    side.appendChild(bars('Average distance to a pump', 'avg_dist', function (v) { return Math.round(v) + ' m'; }, bw, pal, dark, true));
    side.appendChild(bars('Deaths nearest each pump', 'deaths_n', function (v) { return v; }, bw, pal, dark, false));
    side.appendChild(bands(bw, dark));
    wrap.appendChild(side);
    viz.appendChild(wrap);
  }

  function paintBackground(cv, layers, X, Y, P, D, pal, dark, w, hgt) {
    var key = [w, hgt, dark, L.P.regions, L.P.density].join('|');
    var ctx = cv.getContext('2d');
    if (bg.key === key && bg.img) { ctx.putImageData(bg.img, 0, 0); return; }
    var img = ctx.createImageData(w, hgt), px = img.data, step = 3, i, j;
    var pts = P.pump.map(function (_, i) { return [X(P.lon[i]), Y(P.lat[i])]; });
    var base = dark ? [10, 15, 29] : [241, 239, 232];
    var regions = layers.some(function (l) { return l.mark === 'area' && on(l); }), heat = layers.some(function (l) { return l.mark === 'heat' && on(l); });
    var dx = D.lon.map(X), dy = D.lat.map(Y), bwd = 22, H = new Float32Array(Math.ceil(w / step) * Math.ceil(hgt / step)), hmax = 0, cols = Math.ceil(w / step);
    if (heat) for (j = 0; j < hgt; j += step) for (i = 0; i < w; i += step) {
      var s = 0; for (var q = 0; q < dx.length; q++) { var ex = (i - dx[q]) / bwd, ey = (j - dy[q]) / bwd, e2 = ex * ex + ey * ey; if (e2 < 9) s += Math.exp(-e2 / 2); }
      H[(j / step) * cols + i / step] = s; if (s > hmax) hmax = s;
    }
    for (j = 0; j < hgt; j++) for (i = 0; i < w; i++) {
      var o = (j * w + i) * 4, r = base[0], g = base[1], b = base[2];
      if (regions) {
        var best = 0, bd = Infinity, sec = Infinity;
        for (var p = 0; p < pts.length; p++) { var d = (i - pts[p][0]) * (i - pts[p][0]) + (j - pts[p][1]) * (j - pts[p][1]); if (d < bd) { sec = bd; bd = d; best = p; } else if (d < sec) sec = d; }
        var c = hex(pal[best % pal.length]), a = dark ? .13 : .12, edge = Math.sqrt(sec) - Math.sqrt(bd) < 1.2;
        r = r + (c[0] - r) * (edge ? a * 3 : a); g = g + (c[1] - g) * (edge ? a * 3 : a); b = b + (c[2] - b) * (edge ? a * 3 : a);
      }
      if (heat && hmax) {
        var t = H[Math.floor(j / step) * cols + Math.floor(i / step)] / hmax;
        if (t > .04) { var hc = dark ? [255, 95, 109] : [200, 40, 40], al = Math.min(.55, t * .7); r += (hc[0] - r) * al; g += (hc[1] - g) * al; b += (hc[2] - b) * al; }
      }
      px[o] = r; px[o + 1] = g; px[o + 2] = b; px[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    bg = { key: key, img: img };
  }
  function hex(s) { return [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)]; }

  function bars(title, m, fmt, bw, pal, dark, sets) {
    var vals = L.at('deaths', ['nearest_pump'], m), pumps = WK.tables.pumps.data.pump;
    var list = pumps.map(function (p, i) { return { p: p, i: i, v: vals.get(p) }; }).sort(function (a, b) { return (b.v || 0) - (a.v || 0); });
    var max = Math.max.apply(null, list.map(function (d) { return d.v || 0; })) || 1, rh = 22, lw = 118;
    var svg = h('svg', { width: bw, height: 26 + list.length * rh + 8 });
    svg.appendChild(h('text', { class: 'ink', x: 0, y: 14, 'font-size': 13, 'font-weight': 650, text: title }));
    list.forEach(function (d, k) {
      var y = 24 + k * rh, w = d.v ? (bw - lw - 50) * d.v / max : 0;
      var g = h('g', { style: 'cursor:' + (sets && d.v ? 'pointer' : 'default'), class: focus && focus !== d.p ? 'dimmed' : '' });
      g.appendChild(h('text', { class: 'ink2', x: lw - 6, y: y + 14, 'text-anchor': 'end', 'font-size': 11, text: d.p }));
      g.appendChild(h('rect', { x: lw, y: y + 3, width: Math.max(0, w), height: rh - 7, rx: dark ? 4 : 1, fill: pal[d.i % pal.length] }));
      g.appendChild(h('text', { class: 'ink2', x: lw + w + 5, y: y + 14, 'font-size': 11, text: d.v == null ? 'no deaths nearest' : fmt(d.v) }));
      g.addEventListener('pointerenter', function (e) { S.snd.tick(); pumpTip(e, d.p); });
      g.addEventListener('pointerleave', S.hide);
      if (sets && d.v) g.addEventListener('click', function () { setFocus(d.p); });
      svg.appendChild(g);
    });
    if (sets) svg.appendChild(h('text', { class: 'ink2', x: bw, y: 14, 'text-anchor': 'end', 'font-size': 10, text: 'click: buffer = that distance' }));
    return svg;
  }

  function bands(bw, dark) {   /* how many deaths at each distance from their nearest pump */
    var names = L.field('deaths', 'dist_band').names.split('|'), v = L.at('deaths', ['dist_band'], 'deaths_n');
    var max = Math.max.apply(null, names.map(function (n) { return v.get(n) || 0; })) || 1, rh = 20, lw = 118;
    var svg = h('svg', { width: bw, height: 30 + names.length * rh });
    svg.appendChild(h('text', { class: 'ink', x: 0, y: 16, 'font-size': 13, 'font-weight': 650, text: 'Deaths by distance to nearest pump' }));
    names.forEach(function (n, k) {
      var y = 24 + k * rh, w = (bw - lw - 50) * (v.get(n) || 0) / max, lim = [50, 100, 150, 200, 300, 1e9][k];
      svg.appendChild(h('text', { class: 'ink2', x: lw - 6, y: y + 13, 'text-anchor': 'end', 'font-size': 11, text: n }));
      svg.appendChild(h('rect', { x: lw, y: y + 3, width: w, height: rh - 7, fill: lim <= +L.P.buffer + 0.1 ? (dark ? '#9fb6ff' : '#2f6fe4') : (dark ? '#3a4560' : '#c9ccd2') }));
      svg.appendChild(h('text', { class: 'ink2', x: lw + w + 5, y: y + 13, 'font-size': 11, text: v.get(n) || 0 }));
    });
    return svg;
  }

  function pumpTip(e, p) {
    var a = L.at('deaths', ['nearest_pump'], 'avg_dist').get(p), n = L.at('deaths', ['nearest_pump'], 'deaths_n').get(p) || 0, ib = L.at('deaths', ['nearest_pump'], 'in_buffer').get(p) || 0;
    S.tip(e, '<b>' + p + ' pump</b><br>' + n + ' deaths nearest to it' + (a != null ? '<br>Average distance ' + Math.round(a) + ' m' : '') + '<br>' + ib + ' within the ' + L.P.buffer + ' m buffer' +
      '<span class="lin">Nearest pump and distance are field kinds (fields.csv: nearest, distance; straight-line, great-circle metres)</span>');
  }

  function setFocus(p) {
    focus = focus === p ? null : p;
    var a = focus && L.at('deaths', ['nearest_pump'], 'avg_dist').get(p);
    if (a) S.set('buffer', Math.round(a / 5) * 5); else draw();
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
