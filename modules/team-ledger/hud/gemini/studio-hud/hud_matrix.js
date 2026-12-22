// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD Matrix: reusable 2D entity x item grid with look-specific procedural glyphs
// and chronological handoff flow trajectories computed from the data.
(function (root) {
  'use strict';
  var StudioHud = root.StudioHud = root.StudioHud || {};

  function renderMatrix(scrollHost, spec) {
    scrollHost.textContent = '';
    var el = StudioHud.Core.el;
    var look = spec.look;
    var tok = StudioHud.Core.tokensFor(look);
    var cols = spec.cols || [];
    var rows = spec.rows || [];
    var roleColors = spec.roleColors || {};
    var cw = 48, rh = 26, lw = 326, top = 96, barColW = 156;
    var gridRight = lw + cols.length * cw;
    var width = gridRight + barColW + 24;
    var height = top + Math.max(1, rows.length) * rh + 18;
    var maxOps = Math.max.apply(null, rows.map(function (r) { return (r.events && r.events.length) || 1; }).concat([1]));

    var svg = el('svg:svg', {
      width: width,
      height: height,
      className: 'hud-matrix-svg',
      role: 'grid',
      'aria-label': spec.ariaLabel || 'Entity by item matrix'
    });

    // Arrowhead marker for chronological handoff flow trajectories
    var defs = el('svg:defs');
    var mid = 'hud-arrow-' + look;
    var marker = el('svg:marker', { id: mid, viewBox: '0 0 10 10', refX: '7', refY: '5', markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse' });
    marker.appendChild(el('svg:path', { d: 'M1,1 L9,5 L1,9 Z', fill: tok['f-accent'] }));
    defs.appendChild(marker);
    svg.appendChild(defs);

    // Subtle column & group guides
    var groupAt = null, ng = 0;
    cols.forEach(function (c, ci) {
      var x = lw + ci * cw;
      var cx = x + cw / 2;
      if (c.group !== groupAt) {
        groupAt = c.group;
        svg.appendChild(el('svg:line', {
          x1: x, x2: x, y1: 6, y2: top + rows.length * rh,
          stroke: tok['f-line'], 'stroke-width': look === 'cartographer-astrolabe' ? '1.3' : '1',
          'stroke-dasharray': look === 'tactical-vector' ? '3 3' : ''
        }));
        svg.appendChild(el('svg:text', {
          x: x + 4, y: 15 + 12 * (ng++ % 2),
          className: 'hud-kind-label',
          text: c.groupLabel || c.group
        }));
      }
      if (spec.selectedCol && spec.selectedCol === c.id) {
        svg.appendChild(el('svg:rect', {
          x: x, y: top - 2, width: cw, height: rows.length * rh + 4,
          fill: tok['f-accent'], 'fill-opacity': '0.10'
        }));
      }
      var colText = el('svg:text', {
        x: cx, y: top - 8,
        transform: 'rotate(-50 ' + cx + ' ' + (top - 8) + ')',
        className: 'hud-col-label',
        fill: c.color || tok['f-ink'],
        tabindex: '0',
        text: c.label
      });
      colText.addEventListener('click', function () { if (spec.onPickCol) spec.onPickCol(c.id); });
      colText.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); if (spec.onPickCol) spec.onPickCol(c.id); }
      });
      svg.appendChild(colText);
    });

    // Right-hand Ops Density Meter Column Header
    svg.appendChild(el('svg:line', {
      x1: gridRight + 8, x2: gridRight + 8, y1: 6, y2: top + rows.length * rh,
      stroke: tok['f-line'], 'stroke-width': '1'
    }));
    svg.appendChild(el('svg:text', {
      x: gridRight + 16, y: top - 10,
      className: 'hud-kind-label',
      text: 'OPS MIX & VOLUME'
    }));

    // Horizontal rules + empty state
    if (!rows.length) {
      svg.appendChild(el('svg:text', {
        x: 16, y: top + 28,
        fill: tok['f-muted'], 'font-size': '13',
        text: 'No matching items for the current filter.'
      }));
      scrollHost.appendChild(svg);
      return;
    }

    var flowLayer = el('svg:g', { className: 'hud-flow-layer', 'aria-hidden': 'true' });

    function drawFlowForRow(row, ry) {
      flowLayer.textContent = '';
      if (!row || !row.events || row.events.length < 2) return;
      // Map col id -> column index
      var colIdx = {};
      cols.forEach(function (c, i) { colIdx[c.id] = i; });
      // Build ordered unique consecutive contributor stops
      var stops = [];
      row.events.forEach(function (ev) {
        if (!(ev.col in colIdx)) return;
        var idx = colIdx[ev.col];
        if (!stops.length || stops[stops.length - 1].idx !== idx) {
          stops.push({ idx: idx, role: ev.role, col: ev.col });
        }
      });
      if (stops.length < 2) return;
      var cy = ry + rh / 2;
      for (var s = 0; s < stops.length - 1; s++) {
        var x1 = lw + stops[s].idx * cw + cw / 2;
        var x2 = lw + stops[s + 1].idx * cw + cw / 2;
        var midX = (x1 + x2) / 2;
        var lift = Math.min(26, 10 + Math.abs(x2 - x1) * 0.14) * (s % 2 === 0 ? -1 : 1);
        var d = look === 'kinetic-prism'
          ? ('M' + x1 + ',' + cy + ' L' + midX + ',' + (cy + lift) + ' L' + x2 + ',' + cy)
          : ('M' + x1 + ',' + cy + ' Q' + midX + ',' + (cy + lift) + ' ' + x2 + ',' + cy);
        flowLayer.appendChild(el('svg:path', {
          d: d,
          className: 'hud-flow-arc' + (spec.reducedMotion ? '' : ' hud-flow-animated'),
          stroke: tok['f-accent'],
          'stroke-width': look === 'kinetic-prism' ? '2.2' : '1.7',
          'marker-end': 'url(#' + mid + ')'
        }));
      }
    }

    var colIndexMap = {};
    cols.forEach(function (c, i) { colIndexMap[c.id] = i; });

    function drawCellGlyph(g, cx, cy, rolesObj, totalCount) {
      var keys = Object.keys(rolesObj);
      var rad = 8.4;
      if (look === 'tactical-vector') {
        // Chamfered hexagon / segmented tactical pip
        var hexPts = [];
        for (var h = 0; h < 6; h++) {
          var ha = -Math.PI / 2 + (Math.PI / 3) * h;
          hexPts.push((cx + (rad + 1.1) * Math.cos(ha)).toFixed(1) + ',' + (cy + (rad + 1.1) * Math.sin(ha)).toFixed(1));
        }
        g.appendChild(el('svg:polygon', { points: hexPts.join(' '), fill: tok['f-panel'], stroke: tok['f-line'], 'stroke-width': '1' }));
        var a0 = -Math.PI / 2;
        keys.forEach(function (k) {
          var a1 = a0 + 2 * Math.PI * (rolesObj[k] / totalCount);
          if (keys.length === 1) {
            g.appendChild(el('svg:polygon', { points: hexPts.join(' '), fill: roleColors[k] || tok['f-accent'], 'fill-opacity': '0.92' }));
          } else {
            var d = 'M' + cx + ',' + cy + 'L' + (cx + rad * Math.cos(a0)).toFixed(1) + ',' + (cy + rad * Math.sin(a0)).toFixed(1) +
              'A' + rad + ',' + rad + ' 0 ' + (a1 - a0 > Math.PI ? 1 : 0) + ' 1 ' + (cx + rad * Math.cos(a1)).toFixed(1) + ',' + (cy + rad * Math.sin(a1)).toFixed(1) + 'Z';
            g.appendChild(el('svg:path', { d: d, fill: roleColors[k] || tok['f-accent'] }));
          }
          a0 = a1;
        });
        if (totalCount > 1) {
          g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 2.3, fill: tok['f-bg'] }));
        }
      } else if (look === 'cartographer-astrolabe') {
        // Wax-seal scalloped compass rosette computed by trigonometry
        var sc = [];
        for (var p = 0; p < 16; p++) {
          var pa = (p * Math.PI) / 8;
          var pr = (p % 2 === 0) ? rad + 1.2 : rad - 0.8;
          sc.push((cx + pr * Math.cos(pa)).toFixed(1) + ',' + (cy + pr * Math.sin(pa)).toFixed(1));
        }
        g.appendChild(el('svg:polygon', { points: sc.join(' '), fill: tok['f-panel2'], stroke: tok['f-line'], 'stroke-width': '0.9' }));
        var b0 = -Math.PI / 2;
        keys.forEach(function (k) {
          var b1 = b0 + 2 * Math.PI * (rolesObj[k] / totalCount);
          if (keys.length === 1) {
            g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: rad - 1.2, fill: roleColors[k] || tok['f-accent'] }));
          } else {
            var rIn = rad - 1.0;
            var d2 = 'M' + cx + ',' + cy + 'L' + (cx + rIn * Math.cos(b0)).toFixed(1) + ',' + (cy + rIn * Math.sin(b0)).toFixed(1) +
              'A' + rIn + ',' + rIn + ' 0 ' + (b1 - b0 > Math.PI ? 1 : 0) + ' 1 ' + (cx + rIn * Math.cos(b1)).toFixed(1) + ',' + (cy + rIn * Math.sin(b1)).toFixed(1) + 'Z';
            g.appendChild(el('svg:path', { d: d2, fill: roleColors[k] || tok['f-accent'] }));
          }
          b0 = b1;
        });
        g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 2.1, fill: tok['f-panel'] }));
      } else if (look === 'orbital-holodeck') {
        // Diegetic orbital node: glowing outer orbital ring + segmented arc + luminous core
        g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: rad + 1.4, fill: 'none', stroke: tok['f-accent2'], 'stroke-width': '0.8', 'stroke-opacity': '0.45' }));
        var c0 = -Math.PI / 2;
        keys.forEach(function (k) {
          var c1 = c0 + 2 * Math.PI * (rolesObj[k] / totalCount);
          if (keys.length === 1) {
            g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: rad - 0.8, fill: roleColors[k] || tok['f-accent'], 'fill-opacity': '0.85' }));
          } else {
            var ro = rad - 0.6;
            var d3 = 'M' + cx + ',' + cy + 'L' + (cx + ro * Math.cos(c0)).toFixed(1) + ',' + (cy + ro * Math.sin(c0)).toFixed(1) +
              'A' + ro + ',' + ro + ' 0 ' + (c1 - c0 > Math.PI ? 1 : 0) + ' 1 ' + (cx + ro * Math.cos(c1)).toFixed(1) + ',' + (cy + ro * Math.sin(c1)).toFixed(1) + 'Z';
            g.appendChild(el('svg:path', { d: d3, fill: roleColors[k] || tok['f-accent'], 'fill-opacity': '0.9' }));
          }
          c0 = c1;
        });
        g.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 2.4, fill: tok['f-ink'] }));
      } else {
        // Kinetic Prism: bold rotated diamond facets + outer accent ring for multi-role cells
        var dm = (cx) + ',' + (cy - rad) + ' ' + (cx + rad) + ',' + cy + ' ' + cx + ',' + (cy + rad) + ' ' + (cx - rad) + ',' + cy;
        g.appendChild(el('svg:polygon', {
          points: dm,
          fill: roleColors[keys[0]] || tok['f-accent'],
          stroke: keys.length > 1 ? tok['f-accent'] : tok['f-bg'],
          'stroke-width': keys.length > 1 ? '1.8' : '1'
        }));
        if (keys.length > 1) {
          var r2 = rad * 0.56;
          var dm2 = cx + ',' + (cy - r2) + ' ' + (cx + r2) + ',' + cy + ' ' + cx + ',' + (cy + r2) + ' ' + (cx - r2) + ',' + cy;
          g.appendChild(el('svg:polygon', { points: dm2, fill: roleColors[keys[1]] || tok['f-accent2'] }));
        }
      }
    }

    var selectedRowY = null;
    var selectedRowObj = null;

    rows.forEach(function (row, ri) {
      var y = top + ri * rh;
      var isSel = spec.selectedRow === row.id;
      if (isSel) { selectedRowY = y; selectedRowObj = row; }

      var rg = el('svg:g', {
        className: 'hud-matrix-row' + (isSel ? ' is-selected' : ''),
        tabindex: '0',
        role: 'row',
        'data-row-id': row.id,
        'aria-label': row.id + ' ' + (row.title || '')
      });

      rg.appendChild(el('svg:rect', {
        x: 0, y: y, width: gridRight + barColW, height: rh,
        className: 'hud-row-bg',
        fill: ri % 2 === 1 ? (look === 'cartographer-astrolabe' ? 'rgba(130,100,50,0.045)' : 'rgba(255,255,255,0.018)') : 'transparent'
      }));
      rg.appendChild(el('svg:line', {
        x1: 0, x2: gridRight + barColW, y1: y + rh, y2: y + rh,
        stroke: tok['f-line2'], 'stroke-width': '0.7', 'stroke-opacity': '0.6'
      }));

      // Coordinate / index prefix + Task ID + title + optional combo chain badge
      var idxLabel = String(ri + 1).padStart(2, '0');
      var lbl = el('svg:text', { x: 10, y: y + rh * 0.67, className: 'hud-task-label' });
      lbl.appendChild(el('svg:tspan', { fill: tok['f-muted'], 'font-size': '10', text: idxLabel + ' ' }));
      lbl.appendChild(el('svg:tspan', { className: 'hud-task-id', text: row.id + ' ' }));
      lbl.appendChild(el('svg:tspan', { text: (row.title || '').slice(0, 34) }));
      rg.appendChild(lbl);

      if (look === 'kinetic-prism' && row.uniqueCols >= 3) {
        rg.appendChild(el('svg:rect', { x: lw - 36, y: y + 5.5, width: 30, height: 15, fill: tok['f-accent'], rx: '1' }));
        rg.appendChild(el('svg:text', { x: lw - 21, y: y + 16, 'text-anchor': 'middle', fill: tok['f-on-accent'], 'font-size': '9.5', 'font-weight': '800', text: row.uniqueCols + 'x' }));
      }

      cols.forEach(function (c, ci) {
        var cell = spec.cellAt(row.id, c.id);
        if (!cell || !cell.count) return;
        var cx = lw + ci * cw + cw / 2;
        var cy = y + rh / 2;
        drawCellGlyph(rg, cx, cy, cell.roles, cell.count);
        var hit = el('svg:circle', { cx: cx, cy: cy, r: 12, fill: 'transparent', stroke: 'transparent' });
        var roleSummary = Object.keys(cell.roles).map(function (k) { return k + ' ' + cell.roles[k]; }).join(', ');
        hit.appendChild(el('svg:title', { text: c.label + ' on ' + row.id + ': ' + roleSummary }));
        rg.appendChild(hit);
      });

      // Right-hand procedural stacked role bar per task row
      var evs = row.events || [];
      var barX = gridRight + 16;
      var barMaxW = barColW - 46;
      var barW = Math.max(8, (evs.length / maxOps) * barMaxW);
      var byRole = {};
      evs.forEach(function (ev) { byRole[ev.role] = (byRole[ev.role] || 0) + 1; });
      var bx = barX;
      rg.appendChild(el('svg:rect', { x: barX, y: y + 8, width: barMaxW, height: 10, fill: tok['f-line2'], opacity: '0.45', rx: look === 'orbital-holodeck' ? '3' : '1' }));
      Object.keys(byRole).forEach(function (rk) {
        var segW = (byRole[rk] / Math.max(1, evs.length)) * barW;
        rg.appendChild(el('svg:rect', {
          x: bx.toFixed(1), y: y + 8, width: Math.max(2, segW - 0.8).toFixed(1), height: 10,
          fill: roleColors[rk] || tok['f-accent'], rx: look === 'orbital-holodeck' ? '2' : '0'
        }));
        bx += segW;
      });
      rg.appendChild(el('svg:text', {
        x: barX + barMaxW + 8, y: y + 16.5,
        fill: tok['f-muted'], 'font-size': '10.5', 'font-weight': '700',
        text: String(evs.length)
      }));

      rg.addEventListener('mouseenter', function () {
        drawFlowForRow(row, y);
        if (spec.onHoverRow) spec.onHoverRow(row);
      });
      rg.addEventListener('click', function () {
        if (spec.onPickRow) spec.onPickRow(row.id);
      });
      rg.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          if (spec.onPickRow) spec.onPickRow(row.id);
        } else if (ev.key === 'ArrowDown') {
          ev.preventDefault();
          var next = rg.nextElementSibling;
          if (next && next.classList.contains('hud-matrix-row')) next.focus();
        } else if (ev.key === 'ArrowUp') {
          ev.preventDefault();
          var prev = rg.previousElementSibling;
          if (prev && prev.classList.contains('hud-matrix-row')) prev.focus();
        }
      });

      svg.appendChild(rg);
    });

    svg.appendChild(flowLayer);
    if (selectedRowObj) drawFlowForRow(selectedRowObj, selectedRowY);

    svg.addEventListener('mouseleave', function () {
      if (selectedRowObj) drawFlowForRow(selectedRowObj, selectedRowY);
      else flowLayer.textContent = '';
    });

    scrollHost.appendChild(svg);

    // Sync scroll viewport back to minimap
    function emitViewport() {
      if (!spec.onViewportChange) return;
      var sw = Math.max(1, scrollHost.scrollWidth);
      var sh = Math.max(1, scrollHost.scrollHeight);
      spec.onViewportChange({
        x: scrollHost.scrollLeft / sw,
        y: scrollHost.scrollTop / sh,
        w: Math.min(1, scrollHost.clientWidth / sw),
        h: Math.min(1, scrollHost.clientHeight / sh)
      });
    }
    scrollHost.onscroll = emitViewport;
    setTimeout(emitViewport, 0);
  }

  StudioHud.Matrix = { render: renderMatrix };
})(window);
