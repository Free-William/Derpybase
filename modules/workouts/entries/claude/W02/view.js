/* W02 view: patients waiting in each 30-minute slot of the day; pick a slot to see who was waiting and for how long. */
(function () {
  'use strict';
  var h = UI.h, L = Layer(WK), S, sel = null, svg, det;
  var BANDS = ['#bcd6e8', '#86b6d6', '#4f8fc0', '#2a68a0', '#123f6e'], BANDS_B = ['#7ef0d0', '#4ed6e6', '#4aa8ff', '#8c7bff', '#ff5fa8'];
  var REF = ['#4e79a7', '#f28e2b', '#59a14f', '#e15759', '#b07aa1', '#76b7b2', '#edc948', '#9c755f'];

  function hm(ms) { var m = Math.round(ms / 60000), hh = Math.floor(m / 60) % 24, mm = m % 60; return (hh < 10 ? '0' : '') + hh + ':' + (mm < 10 ? '0' : '') + mm; }
  function stamp(ms) { var d = new Date(ms); return d.toISOString().slice(0, 10) + ' ' + hm(ms - Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())); }

  function draw() {
    var viz = S.viz, dark = S.look() === 'b', W = Math.max(640, viz.clientWidth - 24), top = 26, ch = Math.max(220, Math.min(320, viz.clientHeight * 0.42));
    var split = L.P.split === 'referral';
    var dims = split ? ['slot', 'referral'] : ['slot'], cells = L.cells('visits', dims, ['waiting', 'avg_wait']);
    var slots = L.domain('visits', 'slot'), total = {}, stackAt = {};
    cells.forEach(function (c) { total[c.slot] = (total[c.slot] || 0) + (c.waiting || 0); });
    var max = UI.nice(Math.max.apply(null, slots.map(function (s) { return total[s] || 0; })) * 1.12);
    var x = UI.lin(0, 864e5, 46, W - 10), y = UI.lin(0, max, top + ch, top + 10), bw = x(30 * 60000) - x(0);
    viz.innerHTML = '';
    svg = h('svg', { width: W + 24, height: top + ch + 34 });
    var layers = L.rows('layers', 'w02').slice().sort(function (a, b) { return a.layer - b.layer; });
    var busiest = L.at('visits', [], 'busiest').get('');
    layers.forEach(function (ly) {
      if (ly.mark === 'band') for (var t = 0; t < 864e5; t += 2 * 36e5) if ((t / 72e5) % 2 === 0) svg.appendChild(h('rect', { x: x(t), y: top, width: x(72e5) - x(0), height: ch, fill: dark ? 'rgba(120,160,255,.07)' : 'rgba(0,0,0,.04)' }));
      if (ly.mark === 'bar') {
        var refs = split ? L.domain('visits', 'referral') : [null];
        cells.sort(function (a, b) { return refs.indexOf(a.referral) - refs.indexOf(b.referral); }).forEach(function (c) {
          var base = stackAt[c.slot] || 0, v = c.waiting || 0; stackAt[c.slot] = base + v; if (!v) return;
          var col = split ? REF[refs.indexOf(c.referral) % REF.length] : dark ? '#5d8bff' : '#3b6fa8';
          var r = h('rect', { class: 'mark bar', 'data-slot': c.slot, x: x(c.slot) + 1, y: y(base + v), width: Math.max(1, bw - 2), height: y(base) - y(base + v), fill: col, rx: dark ? 2 : 0, tabindex: split ? null : '0' });
          r.style.cursor = 'pointer';
          r.addEventListener('pointerenter', function (e) { S.snd.tick(); tip(e, c); r.setAttribute('opacity', .82); });
          r.addEventListener('pointermove', function (e) { tip(e, c); });
          r.addEventListener('pointerleave', function () { S.hide(); r.removeAttribute('opacity'); });
          r.addEventListener('click', function () { pick(sel === c.slot ? null : c.slot); });
          r.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(sel === c.slot ? null : c.slot); } });
          svg.appendChild(r);
        });
      }
      if (ly.mark === 'text') slots.forEach(function (s) { var v = total[s] || 0; svg.appendChild(h('text', { class: 'ink2', x: x(s) + bw / 2, y: y(v) - 4, 'text-anchor': 'middle', 'font-size': 10, text: v })); });
      if (ly.mark === 'ref' && busiest) { svg.appendChild(h('line', { x1: x(0), x2: x(864e5), y1: y(busiest), y2: y(busiest), stroke: dark ? '#ff5fa8' : '#c0504d', 'stroke-dasharray': '4 3' })); svg.appendChild(h('text', { x: x(0) + 4, y: y(busiest) - 4, 'text-anchor': 'start', 'font-size': 10, fill: dark ? '#ff5fa8' : '#c0504d', text: 'busiest slot: ' + busiest })); }
    });
    for (var t = 0; t <= 864e5; t += 2 * 36e5) svg.appendChild(h('text', { class: 'ink2', x: x(t), y: top + ch + 16, 'font-size': 11, 'text-anchor': 'middle', text: hm(t) }));
    svg.appendChild(h('text', { class: 'ink2', x: 4, y: top + 4, 'font-size': 11, text: 'Patients waiting, ' + L.P.quarter + ' · click a bar for who was waiting' }));
    if (split) L.domain('visits', 'referral').forEach(function (rf, i) { svg.appendChild(h('rect', { x: 330 + i * 120, y: top - 6, width: 10, height: 10, fill: REF[i % REF.length] })); svg.appendChild(h('text', { class: 'ink2', x: 344 + i * 120, y: top + 3, 'font-size': 11, text: rf })); });
    viz.appendChild(svg);
    det = h('div', { id: 'detail', style: 'padding:6px 12px 20px' });
    viz.appendChild(det);
    pick(sel, true);
  }

  function tip(e, c) {
    S.tip(e, '<b>' + hm(c.slot) + '–' + hm(c.slot + 18e5) + (c.referral ? ' · ' + c.referral : '') + '</b><br>' + c.waiting + ' patients waiting' +
      (c.avg_wait != null ? '<br>Average wait ' + c.avg_wait.toFixed(1) + ' min' : '') +
      '<span class="lin">A visit counts in every 30-minute slot its wait overlaps (fields.csv: slot, step 30, cycle day) · quarter ' + L.P.quarter + '</span>');
  }

  function pick(slot, quiet) {
    sel = slot; if (!quiet) S.snd.pick();
    var dark = S.look() === 'b';
    svg.querySelectorAll('.bar').forEach(function (b) { b.classList.toggle('dimmed', slot != null && +b.getAttribute('data-slot') !== slot); });
    det.innerHTML = '';
    if (slot == null) { det.appendChild(h('p', { class: 'blurb', text: 'Pick a bar to list the patients waiting in that slot.' })); return; }
    var sl = L.col('visits', 'slot'), q = L.col('visits', 'quarter'), st = L.col('visits', 'start'), en = L.col('visits', 'end'), w = L.col('visits', 'wait'), id = L.col('visits', 'patient_id'), rf = L.col('visits', 'referral'), band = L.col('visits', 'wait_band');
    var rows = [];
    for (var i = 0; i < sl.length; i++) if (q[i] === L.P.quarter && sl[i].indexOf(slot) >= 0) rows.push(i);
    rows.sort(function (a, b) { return (st[a] % 864e5) - (st[b] % 864e5); });
    var names = L.field('visits', 'wait_band').names.split('|'), pal = dark ? BANDS_B : BANDS;
    det.appendChild(h('h2', { style: 'font-size:15px;margin:8px 0 6px', text: 'Waiting ' + hm(slot) + '–' + hm(slot + 18e5) + ' · ' + rows.length + ' patients · ' + L.P.quarter }));
    var legend = h('div', { style: 'display:flex;gap:10px;font-size:11px;margin:0 0 6px;flex-wrap:wrap' });
    names.forEach(function (n, i) { legend.appendChild(h('span', {}, [h('span', { style: 'display:inline-block;width:10px;height:10px;margin-right:4px;background:' + pal[i] }), n])); });
    det.appendChild(legend);
    var W = Math.max(640, S.viz.clientWidth - 48), lw = 430, tw = W - lw, rowH = 20;
    var g = h('svg', { width: W, height: rows.length * rowH + 30 });
    var t0 = slot - 36e5, t1 = slot + 18e5 + 36e5, x = UI.lin(t0, t1, lw, W - 8);
    g.appendChild(h('rect', { x: x(slot), y: 0, width: x(slot + 18e5) - x(slot), height: rows.length * rowH + 8, fill: dark ? 'rgba(93,139,255,.14)' : 'rgba(59,111,168,.10)' }));
    [['Referral', 0], ['Patient', 150], ['Arrived', 255], ['Seen', 345]].forEach(function (c) { g.appendChild(h('text', { class: 'ink2', x: c[1], y: 11, 'font-size': 10, 'font-weight': 700, text: c[0] })); });
    for (var tt = t0; tt <= t1; tt += 18e5) g.appendChild(h('text', { class: 'ink2', x: x(tt), y: 11, 'font-size': 10, 'text-anchor': 'middle', text: hm(((tt % 864e5) + 864e5) % 864e5) }));
    rows.forEach(function (i, k) {
      var yy = 18 + k * rowH, s = st[i] % 864e5, e = s + (en[i] - st[i]);
      if (s > slot + 18e5) { s -= 864e5; e -= 864e5; }   /* a wait that began before midnight */
      g.appendChild(h('text', { class: 'ink', x: 0, y: yy + 11, 'font-size': 11, text: rf[i] }));
      g.appendChild(h('text', { class: 'ink', x: 150, y: yy + 11, 'font-size': 11, text: id[i] }));
      g.appendChild(h('text', { class: 'ink2', x: 255, y: yy + 11, 'font-size': 11, text: stamp(st[i]).slice(5) }));
      g.appendChild(h('text', { class: 'ink2', x: 345, y: yy + 11, 'font-size': 11, text: hm(en[i] % 864e5) }));
      var b = h('rect', { x: x(Math.max(t0, s)), y: yy + 2, width: Math.max(2, x(Math.min(t1, e)) - x(Math.max(t0, s))), height: rowH - 6, rx: 3, fill: pal[names.indexOf(band[i])] });
      b.addEventListener('pointerenter', function (ev) { S.tip(ev, '<b>' + id[i] + '</b><br>Waited ' + w[i] + ' min (' + band[i] + ')<br>' + stamp(st[i]) + ' → ' + hm(en[i] % 864e5) + '<br>Referral: ' + rf[i] + '<span class="lin">Bar = the wait itself on the clock; the shaded column is the slot</span>'); });
      b.addEventListener('pointerleave', S.hide);
      g.appendChild(b);
      g.appendChild(h('text', { x: x(Math.min(t1, e)) + 4, y: yy + 11, 'font-size': 10, class: 'ink2', text: w[i] + 'm' }));
    });
    det.appendChild(g);
  }

  S = UI.Shell(L, { WK: WK, draw: draw });
  draw();
})();
