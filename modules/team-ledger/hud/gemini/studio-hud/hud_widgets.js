// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD Procedural Widgets: Frame, Gauge, Meter, Radar, Minimap.
// Every visual element is computed by functions and math over generic Studio data frames.
(function (root) {
  'use strict';
  var StudioHud = root.StudioHud = root.StudioHud || {};

  function polar(cx, cy, r, deg) {
    var rad = (deg - 90) * Math.PI / 180;
    return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
  }
  function arcPath(cx, cy, r, a0, a1) {
    var p0 = polar(cx, cy, r, a0);
    var p1 = polar(cx, cy, r, a1);
    var large = (a1 - a0) > 180 ? 1 : 0;
    return 'M' + p0[0].toFixed(2) + ',' + p0[1].toFixed(2) +
           'A' + r + ',' + r + ' 0 ' + large + ' 1 ' + p1[0].toFixed(2) + ',' + p1[1].toFixed(2);
  }

  // ------------------------------------------------------------------ 1. Parametric Frame Decorator (fixed-aspect corner brackets, zero stretching)
  function decorateFrame(panelEl, lookId, accent) {
    Array.prototype.forEach.call(panelEl.querySelectorAll(':scope > .hud-corner'), function (n) { n.remove(); });
    var el = StudioHud.Core.el;
    var tok = StudioHud.Core.tokensFor(lookId);
    var stroke = accent || tok['f-accent'] || '#5ef2e6';
    var stroke2 = tok['f-accent2'] || stroke;

    var corners = [
      { pos: 'tl', xform: '' },
      { pos: 'tr', xform: 'translate(18 0) scale(-1 1)' },
      { pos: 'bl', xform: 'translate(0 18) scale(1 -1)' },
      { pos: 'br', xform: 'translate(18 18) scale(-1 -1)' }
    ];

    corners.forEach(function (c) {
      var svg = el('svg:svg', {
        viewBox: '0 0 18 18',
        className: 'hud-corner hud-corner-' + c.pos,
        'aria-hidden': 'true'
      });
      var g = el('svg:g', c.xform ? { transform: c.xform } : {});
      if (lookId === 'tactical-vector') {
        if (c.pos === 'tl' || c.pos === 'br') {
          g.appendChild(el('svg:path', { d: 'M11,1 L1,11 L1,17 M11,1 L17,1', fill: 'none', stroke: stroke, 'stroke-width': '1.8' }));
        } else {
          g.appendChild(el('svg:path', { d: 'M1,15 L1,1 L15,1', fill: 'none', stroke: stroke, 'stroke-width': '1.4', 'stroke-opacity': '0.8' }));
        }
      } else if (lookId === 'cartographer-astrolabe') {
        g.appendChild(el('svg:path', { d: 'M2,13 L2,2 L13,2', fill: 'none', stroke: stroke, 'stroke-width': '1.3' }));
        g.appendChild(el('svg:circle', { cx: 5.2, cy: 5.2, r: 1.6, fill: stroke }));
      } else if (lookId === 'orbital-holodeck') {
        g.appendChild(el('svg:path', { d: 'M1,15 L1,5 Q1,1 5,1 L15,1', fill: 'none', stroke: stroke2, 'stroke-width': '1.6' }));
        g.appendChild(el('svg:circle', { cx: 5, cy: 5, r: 1.2, fill: stroke }));
      } else {
        g.appendChild(el('svg:path', { d: 'M1,14 L1,1 L14,1', fill: 'none', stroke: stroke, 'stroke-width': '2.4' }));
        g.appendChild(el('svg:line', { x1: 10, y1: 1, x2: 1, y2: 10, stroke: stroke2, 'stroke-width': '1.4', 'stroke-opacity': '0.7' }));
      }
      svg.appendChild(g);
      panelEl.appendChild(svg);
    });
  }

  // ------------------------------------------------------------------ 2. Procedural Meter Strip
  function renderMeterSvg(series, labels, color, lookId, unmeteredRatio) {
    var el = StudioHud.Core.el;
    var tok = StudioHud.Core.tokensFor(lookId);
    var vals = (series || []).map(function (v) { return +v || 0; });
    var n = Math.max(vals.length, 1);
    var max = Math.max.apply(null, vals.concat([1]));
    var w = 220, h = 36;
    var svg = el('svg:svg', {
      viewBox: '0 0 ' + w + ' ' + h,
      role: 'img',
      'aria-label': 'Daily telemetry meter, peak ' + StudioHud.Core.fmtNum(max)
    });

    // Optional hatched unmetered band on right edge for honest telemetry
    if (unmeteredRatio > 0) {
      var pid = 'hatch-' + lookId + '-' + Math.floor(Math.random() * 1e6);
      var defs = el('svg:defs');
      var pat = el('svg:pattern', { id: pid, width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' });
      pat.appendChild(el('svg:line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: tok['f-warn'], 'stroke-width': '2' }));
      defs.appendChild(pat);
      svg.appendChild(defs);
      var uw = Math.round(w * Math.min(0.28, unmeteredRatio));
      svg.appendChild(el('svg:rect', { x: w - uw, y: 2, width: uw, height: h - 4, fill: 'url(#' + pid + ')', opacity: '0.42' }));
    }

    var bw = w / n;
    if (lookId === 'tactical-vector') {
      // Segmented LED bar stacks
      vals.forEach(function (v, i) {
        var segs = 5;
        var lit = v > 0 ? Math.max(1, Math.round((v / max) * segs)) : 0;
        for (var s = 0; s < segs; s++) {
          var sy = h - (s + 1) * 6.5;
          var r = el('svg:rect', {
            x: (i * bw + 1.5).toFixed(1),
            y: sy.toFixed(1),
            width: Math.max(2, bw - 3).toFixed(1),
            height: '4.5',
            fill: s < lit ? color : tok['f-line2'],
            opacity: s < lit ? (0.65 + 0.35 * (s / segs)).toFixed(2) : '0.45'
          });
          if (s === 0) r.appendChild(el('svg:title', { text: (labels[i] || ('#' + (i + 1))) + ': ' + StudioHud.Core.fmtNum(v) }));
          svg.appendChild(r);
        }
      });
    } else if (lookId === 'cartographer-astrolabe') {
      // Stepped ink-wash area ribbon + baseline rule + brass pin tops
      var pts = ['0,' + (h - 3)];
      vals.forEach(function (v, i) {
        var x = (i + 0.5) * bw;
        var y = h - 4 - (v / max) * (h - 9);
        pts.push(x.toFixed(1) + ',' + y.toFixed(1));
      });
      pts.push(w + ',' + (h - 3));
      svg.appendChild(el('svg:polygon', { points: pts.join(' '), fill: color, 'fill-opacity': '0.18' }));
      svg.appendChild(el('svg:polyline', { points: pts.slice(1, -1).join(' '), fill: 'none', stroke: color, 'stroke-width': '1.8' }));
      svg.appendChild(el('svg:line', { x1: 0, y1: h - 3, x2: w, y2: h - 3, stroke: tok['f-line'], 'stroke-width': '1' }));
      vals.forEach(function (v, i) {
        if (!v) return;
        var cx = (i + 0.5) * bw, cy = h - 4 - (v / max) * (h - 9);
        var c = el('svg:circle', { cx: cx.toFixed(1), cy: cy.toFixed(1), r: '2.1', fill: tok['f-panel'], stroke: color, 'stroke-width': '1.4' });
        c.appendChild(el('svg:title', { text: (labels[i] || ('#' + (i + 1))) + ': ' + StudioHud.Core.fmtNum(v) }));
        svg.appendChild(c);
      });
    } else if (lookId === 'orbital-holodeck') {
      // Smooth plasma waveform with glow halo
      var d = '';
      var area = 'M0,' + (h - 2);
      vals.forEach(function (v, i) {
        var x = (i + 0.5) * bw;
        var y = h - 4 - (v / max) * (h - 10);
        d += (i === 0 ? 'M' : 'L') + x.toFixed(1) + ',' + y.toFixed(1);
        area += 'L' + x.toFixed(1) + ',' + y.toFixed(1);
      });
      area += 'L' + w + ',' + (h - 2) + 'Z';
      svg.appendChild(el('svg:path', { d: area, fill: color, 'fill-opacity': '0.16' }));
      svg.appendChild(el('svg:path', { d: d, fill: 'none', stroke: color, 'stroke-width': '2' }));
      svg.appendChild(el('svg:line', { x1: 0, y1: h - 2, x2: w, y2: h - 2, stroke: tok['f-line'], 'stroke-width': '1' }));
      vals.forEach(function (v, i) {
        var x = (i + 0.5) * bw, y = h - 4 - (v / max) * (h - 10);
        var hit = el('svg:rect', { x: i * bw, y: 0, width: bw, height: h, fill: 'transparent' });
        hit.appendChild(el('svg:title', { text: (labels[i] || ('#' + (i + 1))) + ': ' + StudioHud.Core.fmtNum(v) }));
        svg.appendChild(hit);
        if (v > 0) svg.appendChild(el('svg:circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: '1.8', fill: tok['f-accent'] }));
      });
    } else {
      // Kinetic Prism: slanted equalizer bars with peak caps
      vals.forEach(function (v, i) {
        var bh = Math.max(v > 0 ? 3 : 1, (v / max) * (h - 7));
        var x = i * bw + 2;
        var y = h - bh - 2;
        var rect = el('svg:rect', {
          x: x.toFixed(1), y: y.toFixed(1),
          width: Math.max(2, bw - 4).toFixed(1), height: bh.toFixed(1),
          fill: color, transform: 'skewX(-10)'
        });
        rect.appendChild(el('svg:title', { text: (labels[i] || ('#' + (i + 1))) + ': ' + StudioHud.Core.fmtNum(v) }));
        svg.appendChild(rect);
        if (v > 0) {
          svg.appendChild(el('svg:rect', {
            x: x.toFixed(1), y: Math.max(1, y - 3).toFixed(1),
            width: Math.max(2, bw - 4).toFixed(1), height: '2',
            fill: tok['f-accent'], transform: 'skewX(-10)'
          }));
        }
      });
    }
    return svg;
  }

  // ------------------------------------------------------------------ 3. Procedural Radial/Astrolabe/WebGL2 Gauge Card
  function renderGaugeDial(host, spec) {
    var el = StudioHud.Core.el;
    var look = spec.look;
    var tok = StudioHud.Core.tokensFor(look);
    var ratio = Math.max(0.04, Math.min(0.96, (+spec.value || 0) / Math.max(1, +spec.max || 1)));
    var unm = Math.max(0, Math.min(0.32, +spec.unmeteredRatio || 0));
    var pct = Math.round(ratio * 100);
    var color = spec.color || tok['f-accent'];

    if (look === 'tactical-vector') {
      // Pure SVG 24-segment tactical arc gauge
      var svg = el('svg:svg', { viewBox: '0 0 96 96', role: 'img', 'aria-label': spec.label + ' ' + pct + '% of peak' });
      var cx = 48, cy = 48, r = 36, segs = 24;
      var lit = Math.max(1, Math.round(ratio * segs));
      var unmSegs = Math.round(unm * segs);
      for (var i = 0; i < segs; i++) {
        var a0 = -135 + (270 / segs) * i + 2;
        var a1 = -135 + (270 / segs) * (i + 1) - 2;
        var stroke = tok['f-line2'];
        var op = '0.5';
        if (i < lit) { stroke = color; op = '1'; }
        else if (i < lit + unmSegs) { stroke = tok['f-warn']; op = (i % 2 === 0) ? '0.9' : '0.35'; }
        svg.appendChild(el('svg:path', { d: arcPath(cx, cy, r, a0, a1), fill: 'none', stroke: stroke, 'stroke-width': '7', 'stroke-opacity': op }));
      }
      // Inner scale ring + pointer needle
      svg.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 24, fill: 'none', stroke: tok['f-line'], 'stroke-width': '1', 'stroke-dasharray': '2 3' }));
      var needleAng = -135 + 270 * ratio;
      var tip = polar(cx, cy, 31, needleAng);
      svg.appendChild(el('svg:line', { x1: cx, y1: cy, x2: tip[0].toFixed(1), y2: tip[1].toFixed(1), stroke: tok['f-accent2'], 'stroke-width': '1.8' }));
      svg.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 3.2, fill: tok['f-accent2'] }));
      svg.appendChild(el('svg:text', { x: cx, y: 76, 'text-anchor': 'middle', fill: tok['f-ink'], 'font-size': '11', 'font-weight': '700', text: pct + '%' }));
      host.appendChild(svg);
      return 'svg';
    }

    if (look === 'cartographer-astrolabe') {
      // Pure SVG 360-degree brass astrolabe dial with compass ticks
      var svg2 = el('svg:svg', { viewBox: '0 0 96 96', role: 'img', 'aria-label': spec.label + ' astrolabe ' + pct + '%' });
      var cx2 = 48, cy2 = 48;
      svg2.appendChild(el('svg:circle', { cx: cx2, cy: cy2, r: 42, fill: tok['f-panel2'], stroke: tok['f-line'], 'stroke-width': '1.4' }));
      svg2.appendChild(el('svg:circle', { cx: cx2, cy: cy2, r: 34, fill: tok['f-panel'], stroke: tok['f-line'], 'stroke-width': '1' }));
      // 24 brass degree ticks
      for (var d = 0; d < 24; d++) {
        var ang = d * 15;
        var pIn = polar(cx2, cy2, d % 6 === 0 ? 34 : 37, ang);
        var pOut = polar(cx2, cy2, 42, ang);
        svg2.appendChild(el('svg:line', { x1: pIn[0].toFixed(1), y1: pIn[1].toFixed(1), x2: pOut[0].toFixed(1), y2: pOut[1].toFixed(1), stroke: tok['f-muted'], 'stroke-width': d % 6 === 0 ? '1.3' : '0.8' }));
      }
      // Value arc
      svg2.appendChild(el('svg:path', { d: arcPath(cx2, cy2, 28, 0, Math.max(12, ratio * 355)), fill: 'none', stroke: color, 'stroke-width': '6', 'stroke-linecap': 'butt' }));
      if (unm > 0.01) {
        svg2.appendChild(el('svg:path', { d: arcPath(cx2, cy2, 28, ratio * 355 + 3, Math.min(355, (ratio + unm) * 355)), fill: 'none', stroke: tok['f-warn'], 'stroke-width': '5', 'stroke-dasharray': '3 3' }));
      }
      // Brass pointer diamond
      var pt = polar(cx2, cy2, 32, ratio * 355);
      var pb = polar(cx2, cy2, 10, ratio * 355 + 180);
      svg2.appendChild(el('svg:line', { x1: pb[0].toFixed(1), y1: pb[1].toFixed(1), x2: pt[0].toFixed(1), y2: pt[1].toFixed(1), stroke: tok['f-ink'], 'stroke-width': '1.6' }));
      svg2.appendChild(el('svg:circle', { cx: cx2, cy: cy2, r: 12, fill: tok['f-panel'], stroke: tok['f-line'], 'stroke-width': '1' }));
      svg2.appendChild(el('svg:text', { x: cx2, y: 51.5, 'text-anchor': 'middle', fill: tok['f-ink'], 'font-size': '10.5', 'font-weight': '700', text: pct + '%' }));
      host.appendChild(svg2);
      return 'svg';
    }

    // WebGL2 looks (orbital-holodeck & kinetic-prism) with automatic Canvas 2D fallback!
    var canvas = el('canvas', { width: 96, height: 96, 'aria-label': spec.label + ' ' + pct + '%', role: 'img' });
    host.appendChild(canvas);
    var series = spec.series || [];
    var sMax = Math.max.apply(null, series.concat([1]));
    var bins = [];
    for (var b = 0; b < 16; b++) {
      var si = series.length ? Math.min(series.length - 1, Math.floor((b / 16) * series.length)) : 0;
      bins.push(series.length ? Math.max(0.12, series[si] / sMax) : 0.25);
    }
    var used = StudioHud.WebGL.renderGaugeCanvas(canvas, {
      look: look,
      value: ratio,
      unmetered: unm,
      color: color,
      accent: tok['f-accent'],
      bg: tok['f-panel'],
      bins: bins,
      reducedMotion: spec.reducedMotion,
      forceFallback: spec.forceFallback,
      time: 0.6
    });
    // Crisp SVG center readout over the WebGL2/2D dial so typography stays ultra-sharp
    var overlay = el('svg:svg', {
      viewBox: '0 0 96 96',
      style: 'position:absolute;inset:0;pointer-events:none;',
      'aria-hidden': 'true'
    });
    overlay.appendChild(el('svg:text', { x: 48, y: 51.5, 'text-anchor': 'middle', fill: tok['f-ink'], 'font-size': '12', 'font-weight': '700', text: pct + '%' }));
    host.appendChild(overlay);
    return used;
  }

  function renderGaugeCard(host, spec) {
    var el = StudioHud.Core.el;
    var card = el('article', {
      className: 'hud-panel hud-panel-interactive' + (spec.selected ? ' is-selected' : ''),
      tabindex: '0',
      role: 'button',
      'aria-label': spec.label + ': ' + spec.displayValue
    });

    var head = el('div', { className: 'hud-gauge-head' });
    var idRow = el('div', { className: 'hud-gauge-id' }, [
      StudioHud.Core.avatarSvg(spec.id, spec.color, spec.look),
      el('h2', { className: 'hud-gauge-title', text: spec.label })
    ]);
    var hearBtn = el('button', {
      type: 'button',
      className: 'hud-sonify-btn',
      title: 'Hear ' + spec.label + ' telemetry',
      'aria-label': 'Hear ' + spec.label + ' telemetry',
      text: '\u266a Hear'
    });
    hearBtn.addEventListener('click', function (ev) {
      ev.stopPropagation();
      if (spec.onSonify) spec.onSonify(spec);
    });
    head.appendChild(idRow);
    head.appendChild(hearBtn);
    card.appendChild(head);

    var body = el('div', { className: 'hud-gauge-body' });
    var dialWrap = el('div', { className: 'hud-gauge-dial-wrap' });
    var usedRenderer = renderGaugeDial(dialWrap, spec);
    var stats = el('div', { className: 'hud-gauge-stats' }, [
      el('p', { className: 'hud-kpi-val', text: spec.displayValue }),
      el('p', { className: 'hud-kpi-sub', text: spec.subtext || '' }),
      el('p', { className: 'hud-kpi-meta', text: spec.metaLine || '' })
    ]);
    if (spec.unmeteredNote) {
      stats.appendChild(el('span', { className: 'hud-unmetered-pill', text: spec.unmeteredNote }));
    }
    body.appendChild(dialWrap);
    body.appendChild(stats);
    card.appendChild(body);

    var meterWrap = el('div', { className: 'hud-meter-wrap' });
    meterWrap.appendChild(renderMeterSvg(spec.series, spec.labels || [], spec.color, spec.look, spec.unmeteredRatio || 0));
    card.appendChild(meterWrap);

    decorateFrame(card, spec.look, spec.color);
    card.addEventListener('click', function () { if (spec.onClick) spec.onClick(spec); });
    card.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); if (spec.onClick) spec.onClick(spec); }
    });
    host.appendChild(card);
    return usedRenderer;
  }

  // ------------------------------------------------------------------ 4. Procedural Multi-Axis Radar / Compass / Chord-Wheel
  function renderRadarCard(host, spec) {
    var el = StudioHud.Core.el;
    var look = spec.look;
    var tok = StudioHud.Core.tokensFor(look);
    var card = el('section', { className: 'hud-panel', 'aria-label': spec.title || 'Role balance radar' });
    card.appendChild(el('div', { className: 'hud-widget-title' }, [
      el('span', { text: spec.title || 'Role Radar' }),
      el('span', { text: spec.badge || '' })
    ]));

    var radarHost = el('div', { className: 'hud-radar-host' });
    var axes = (spec.axes || []).slice(0, 8);
    var n = Math.max(axes.length, 3);
    var max = Math.max.apply(null, axes.map(function (a) { return +a.value || 0; }).concat([1]));
    var w = 264, h = 158, cx = 132, cy = 79, R = 42;
    var svg = el('svg:svg', { viewBox: '0 0 ' + w + ' ' + h, role: 'img', 'aria-label': (spec.title || 'Radar') + ' across ' + n + ' axes' });

    // Concentric range rings or polygons
    [0.33, 0.66, 1.0].forEach(function (f) {
      if (look === 'kinetic-prism') {
        var rpts = [];
        for (var k = 0; k < n; k++) {
          var p = polar(cx, cy, R * f, (360 / n) * k);
          rpts.push(p[0].toFixed(1) + ',' + p[1].toFixed(1));
        }
        svg.appendChild(el('svg:polygon', { points: rpts.join(' '), fill: 'none', stroke: tok['f-line'], 'stroke-width': '0.9' }));
      } else {
        svg.appendChild(el('svg:circle', { cx: cx, cy: cy, r: (R * f).toFixed(1), fill: 'none', stroke: tok['f-line'], 'stroke-width': '0.9', 'stroke-dasharray': look === 'tactical-vector' ? '2 3' : '' }));
      }
    });

    // Look-specific backdrop motif
    if (look === 'cartographer-astrolabe') {
      // 8-point compass star in center
      for (var c = 0; c < 8; c++) {
        var tip = polar(cx, cy, R * 0.42, c * 45);
        var s1 = polar(cx, cy, 8, c * 45 - 22);
        var s2 = polar(cx, cy, 8, c * 45 + 22);
        svg.appendChild(el('svg:polygon', {
          points: cx + ',' + cy + ' ' + s1[0].toFixed(1) + ',' + s1[1].toFixed(1) + ' ' + tip[0].toFixed(1) + ',' + tip[1].toFixed(1) + ' ' + s2[0].toFixed(1) + ',' + s2[1].toFixed(1),
          fill: c % 2 === 0 ? tok['f-line'] : 'none',
          stroke: tok['f-line'],
          'stroke-width': '0.6',
          opacity: '0.45'
        }));
      }
    } else if (look === 'tactical-vector' && !spec.reducedMotion) {
      // Rotating sonar sweep wedge (strictly omitted when reducedMotion is true)
      var pA = polar(cx, cy, R, 0), pB = polar(cx, cy, R, 42);
      var sweep = el('svg:path', {
        d: 'M' + cx + ',' + cy + 'L' + pA[0].toFixed(1) + ',' + pA[1].toFixed(1) + 'A' + R + ',' + R + ' 0 0 1 ' + pB[0].toFixed(1) + ',' + pB[1].toFixed(1) + 'Z',
        fill: tok['f-accent'],
        'fill-opacity': '0.16',
        className: 'hud-radar-sweep',
        style: 'transform-origin:' + cx + 'px ' + cy + 'px'
      });
      svg.appendChild(sweep);
    }

    // Spokes, data polygon, and clickable axis labels
    var poly = [];
    axes.forEach(function (ax, i) {
      var deg = (360 / n) * i;
      var outer = polar(cx, cy, R, deg);
      svg.appendChild(el('svg:line', { x1: cx, y1: cy, x2: outer[0].toFixed(1), y2: outer[1].toFixed(1), stroke: tok['f-line2'], 'stroke-width': '0.9' }));
      var vr = Math.max(6, (ax.value / max) * R);
      var pt = polar(cx, cy, vr, deg);
      poly.push(pt[0].toFixed(1) + ',' + pt[1].toFixed(1));
      if (look === 'kinetic-prism') {
        svg.appendChild(el('svg:line', { x1: cx, y1: cy, x2: pt[0].toFixed(1), y2: pt[1].toFixed(1), stroke: ax.color || tok['f-accent'], 'stroke-width': '3.5', 'stroke-linecap': 'round' }));
      }
    });

    svg.appendChild(el('svg:polygon', {
      points: poly.join(' '),
      fill: tok['f-accent'],
      'fill-opacity': look === 'cartographer-astrolabe' ? '0.18' : '0.24',
      stroke: tok['f-accent'],
      'stroke-width': look === 'kinetic-prism' ? '2' : '1.6'
    }));

    axes.forEach(function (ax, i) {
      var deg = (360 / n) * i;
      var vr = Math.max(6, (ax.value / max) * R);
      var pt = polar(cx, cy, vr, deg);
      var lp = polar(cx, cy, R + 13, deg);
      var dot = el('svg:circle', { cx: pt[0].toFixed(1), cy: pt[1].toFixed(1), r: spec.activeAxis === ax.id ? '4.5' : '3', fill: ax.color || tok['f-accent'], stroke: tok['f-panel'], 'stroke-width': '1', style: 'cursor:pointer' });
      dot.appendChild(el('svg:title', { text: ax.label + ': ' + ax.value }));
      dot.addEventListener('click', function () { if (spec.onPickAxis) spec.onPickAxis(ax.id); });
      svg.appendChild(dot);

      var anchor = Math.abs(lp[0] - cx) < 10 ? 'middle' : (lp[0] > cx ? 'start' : 'end');
      var lbl = el('svg:text', {
        x: lp[0].toFixed(1),
        y: (lp[1] + 3).toFixed(1),
        'text-anchor': anchor,
        fill: spec.activeAxis === ax.id ? tok['f-accent'] : tok['f-ink2'],
        'font-size': '9.5',
        'font-weight': spec.activeAxis === ax.id ? '700' : '600',
        style: 'cursor:pointer',
        text: ax.label + ' ' + ax.value
      });
      lbl.addEventListener('click', function () { if (spec.onPickAxis) spec.onPickAxis(ax.id); });
      svg.appendChild(lbl);
    });

    radarHost.appendChild(svg);
    card.appendChild(radarHost);
    decorateFrame(card, look, tok['f-accent']);
    host.appendChild(card);
  }

  // ------------------------------------------------------------------ 5. Interactive Spatial Minimap (Canvas 2D)
  function createMinimapCard(host, spec) {
    var el = StudioHud.Core.el;
    var look = spec.look;
    var tok = StudioHud.Core.tokensFor(look);
    var card = el('section', { className: 'hud-panel', 'aria-label': 'Interactive matrix minimap' });
    card.appendChild(el('div', { className: 'hud-widget-title' }, [
      el('span', { text: 'Sector Minimap' }),
      el('span', { text: (spec.rowCount || 0) + '×' + (spec.colCount || 0) })
    ]));

    var box = el('div', { className: 'hud-minimap-host' });
    var canvas = el('canvas', { width: 220, height: 130, role: 'img', 'aria-label': 'Click or drag to pan matrix viewport' });
    box.appendChild(canvas);
    card.appendChild(box);
    var foot = el('div', { className: 'hud-minimap-foot' }, [
      el('span', { text: 'Click/drag to pan' }),
      el('span', { className: 'hud-mm-pos', text: 'VIEW 100%' })
    ]);
    card.appendChild(foot);
    decorateFrame(card, look, tok['f-accent2']);
    host.appendChild(card);

    var state = { vp: { x: 0, y: 0, w: 1, h: 1 }, dragging: false };

    function draw() {
      var dpr = Math.min(root.devicePixelRatio || 1, 2);
      var cw = Math.max(160, Math.floor((box.clientWidth || 210) * dpr));
      var ch = Math.max(100, Math.floor((box.clientHeight || 130) * dpr));
      if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
      var g = canvas.getContext('2d');
      if (!g) return;
      g.fillStyle = tok['f-panel2'];
      g.fillRect(0, 0, cw, ch);

      // Subtle sector grid lines
      g.strokeStyle = tok['f-line'];
      g.globalAlpha = 0.28;
      g.lineWidth = 1;
      for (var gx = 1; gx < 4; gx++) { g.beginPath(); g.moveTo(cw * gx / 4, 0); g.lineTo(cw * gx / 4, ch); g.stroke(); }
      for (var gy = 1; gy < 4; gy++) { g.beginPath(); g.moveTo(0, ch * gy / 4); g.lineTo(cw, ch * gy / 4); g.stroke(); }
      g.globalAlpha = 1;

      var rows = spec.rows || [], cols = spec.cols || [];
      var rCount = Math.max(1, rows.length), cCount = Math.max(1, cols.length);
      var pad = 6 * dpr;
      var uw = cw - pad * 2, uh = ch - pad * 2;
      var cellW = Math.max(2 * dpr, uw / cCount);
      var cellH = Math.max(2 * dpr, uh / rCount);

      rows.forEach(function (r, ri) {
        var ry = pad + (ri / rCount) * uh;
        if (spec.selectedRow && r.id === spec.selectedRow) {
          g.fillStyle = tok['f-accent'];
          g.globalAlpha = 0.22;
          g.fillRect(0, ry, cw, Math.max(cellH, 3 * dpr));
          g.globalAlpha = 1;
        }
        cols.forEach(function (c, ci) {
          var cell = spec.cellAt(r.id, c.id);
          if (!cell || !cell.count) return;
          var rx = pad + (ci / cCount) * uw;
          g.fillStyle = cell.color || tok['f-accent'];
          g.globalAlpha = Math.min(1, 0.55 + cell.count * 0.15);
          if (look === 'cartographer-astrolabe') {
            g.beginPath();
            g.arc(rx + cellW / 2, ry + cellH / 2, Math.max(1.8 * dpr, Math.min(cellW, cellH) * 0.45), 0, Math.PI * 2);
            g.fill();
          } else {
            g.fillRect(rx, ry, Math.max(2 * dpr, cellW - 0.5 * dpr), Math.max(2 * dpr, cellH - 0.5 * dpr));
          }
          g.globalAlpha = 1;
        });
      });

      // Live viewport reticle box
      var vp = state.vp;
      var vx = pad + vp.x * uw;
      var vy = pad + vp.y * uh;
      var vw = Math.max(16 * dpr, vp.w * uw);
      var vh = Math.max(14 * dpr, vp.h * uh);
      g.strokeStyle = tok['f-accent'];
      g.lineWidth = 1.6 * dpr;
      g.strokeRect(vx, vy, Math.min(cw - vx - 1, vw), Math.min(ch - vy - 1, vh));
      g.fillStyle = tok['f-accent'];
      g.globalAlpha = 0.10;
      g.fillRect(vx, vy, Math.min(cw - vx - 1, vw), Math.min(ch - vy - 1, vh));
      g.globalAlpha = 1;

      var posEl = foot.querySelector('.hud-mm-pos');
      if (posEl) posEl.textContent = 'ROW ' + Math.round(vp.y * rCount + 1) + '/' + rCount;
    }

    function jumpFromEvent(ev) {
      var rect = canvas.getBoundingClientRect();
      var u = Math.max(0, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
      var v = Math.max(0, Math.min(1, (ev.clientY - rect.top) / Math.max(1, rect.height)));
      if (spec.onNavigate) spec.onNavigate(u, v);
    }

    canvas.addEventListener('pointerdown', function (ev) { state.dragging = true; jumpFromEvent(ev); });
    root.addEventListener('pointermove', function (ev) { if (state.dragging) jumpFromEvent(ev); });
    root.addEventListener('pointerup', function () { state.dragging = false; });

    draw();
    return {
      setViewport: function (vp) { state.vp = vp; draw(); },
      redraw: draw
    };
  }

  StudioHud.Frame = { decorate: decorateFrame };
  StudioHud.Gauge = { renderCard: renderGaugeCard };
  StudioHud.Meter = { renderSvg: renderMeterSvg };
  StudioHud.Radar = { renderCard: renderRadarCard };
  StudioHud.Minimap = { createCard: createMinimapCard };
})(window);
