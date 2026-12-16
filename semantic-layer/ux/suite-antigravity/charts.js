// SPDX-License-Identifier: Apache-2.0
// Pure SVG visualization engine for DERPYBase C-suite (Antigravity Blind Fork)
// Renders 14 interactive chart types directly from rows/datasets.csv + rows/fields.csv + data/<id>.csv.
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  // Equal-area US 50-state + DC hex tile coordinates (col, row)
  const US_HEX_GRID = {
    AK: [0, 0], ME: [10, 0],
    VT: [9, 1], NH: [10, 1],
    WA: [1, 2], ID: [2, 2], MT: [3, 2], ND: [4, 2], MN: [5, 2], WI: [6, 2], MI: [7, 2], NY: [8, 2], MA: [9, 2], RI: [10, 2],
    OR: [1, 3], NV: [2, 3], WY: [3, 3], SD: [4, 3], IA: [5, 3], IL: [6, 3], IN: [7, 3], OH: [8, 3], PA: [9, 3], NJ: [10, 3], CT: [11, 3],
    CA: [1, 4], UT: [2, 4], CO: [3, 4], NE: [4, 4], MO: [5, 4], KY: [6, 4], WV: [7, 4], VA: [8, 4], MD: [9, 4], DE: [10, 4],
    AZ: [2, 5], NM: [3, 5], KS: [4, 5], AR: [5, 5], TN: [6, 5], NC: [7, 5], SC: [8, 5], DC: [9, 5],
    OK: [4, 6], LA: [5, 6], MS: [6, 6], AL: [7, 6], GA: [8, 6],
    HI: [0, 7], TX: [4, 7], FL: [8, 7],
  };

  // World macro-region equal-area hex layout
  const WORLD_HEX_GRID = {
    NA: [1, 1, "North America"],
    EU: [3, 1, "Europe"],
    AP: [5, 1, "Asia-Pacific"],
    LA: [2, 2, "Latin America"],
    AF: [3, 2, "Africa"],
    ME: [4, 2, "Middle East"],
  };

  function el(tag, attrs, text) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v !== undefined && v !== null) node.setAttribute(k, String(v));
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function num(v) {
    const n = Number(v);
    return Number.isFinite(n) ? n : 0;
  }

  function fmt(v, unit) {
    if (!Number.isFinite(v)) return "—";
    const abs = Math.abs(v);
    let s;
    if (abs >= 1e6) s = (v / 1e6).toFixed(2) + "M";
    else if (abs >= 1e3) s = (v / 1e3).toFixed(1) + "k";
    else if (Math.abs(v - Math.round(v)) < 1e-6) s = Math.round(v).toLocaleString();
    else if (abs >= 100) s = Math.round(v).toLocaleString();
    else s = v.toFixed(1);
    return unit ? `${s} ${unit}` : s;
  }

  function trunc(s, n) {
    const str = String(s ?? "");
    return str.length > n ? str.slice(0, n - 1) + "…" : str;
  }

  function aggregate(values, agg) {
    if (!values.length) return 0;
    if (agg === "count") return values.length;
    if (agg === "min") return Math.min(...values);
    if (agg === "max") return Math.max(...values);
    if (agg === "median") {
      const a = [...values].sort((x, y) => x - y);
      const m = Math.floor(a.length / 2);
      return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2;
    }
    const sum = values.reduce((a, b) => a + b, 0);
    if (agg === "avg") return sum / values.length;
    return sum;
  }

  function groupBy(rows, keyFn, valField, agg) {
    const map = new Map();
    for (const r of rows) {
      const k = keyFn(r);
      if (!map.has(k)) map.set(k, { key: k, vals: [], rows: [] });
      const g = map.get(k);
      g.vals.push(num(r[valField]));
      g.rows.push(r);
    }
    const out = [];
    for (const g of map.values()) {
      out.push({ key: g.key, value: aggregate(g.vals, agg), count: g.rows.length, rows: g.rows });
    }
    return out;
  }

  function colorScale(palette, keys) {
    const map = new Map();
    let i = 0;
    for (const k of keys) {
      if (!map.has(k)) {
        map.set(k, palette[i % palette.length]);
        i++;
      }
    }
    return (k) => map.get(k) || palette[0];
  }

  function mixHex(c1, c2, t) {
    const clamp = Math.max(0, Math.min(1, t));
    const p = (h) => {
      const x = h.replace("#", "");
      return [parseInt(x.slice(0, 2), 16), parseInt(x.slice(2, 4), 16), parseInt(x.slice(4, 6), 16)];
    };
    const [r1, g1, b1] = p(c1);
    const [r2, g2, b2] = p(c2);
    const r = Math.round(r1 + (r2 - r1) * clamp);
    const g = Math.round(g1 + (g2 - g1) * clamp);
    const b = Math.round(b1 + (b2 - b1) * clamp);
    return `rgb(${r},${g},${b})`;
  }

  function attachMarkHandlers(node, payload, opts) {
    node.classList.add("viz-mark");
    if (opts.activeHighlight && payload.filterKey && opts.activeHighlight !== payload.filterKey) {
      node.classList.add("dimmed");
    }
    if (opts.onHover) {
      node.addEventListener("mouseenter", (e) => opts.onHover(e, payload));
      node.addEventListener("mousemove", (e) => opts.onHover(e, payload));
      node.addEventListener("mouseleave", () => opts.onLeave && opts.onLeave());
    }
    if (opts.onClick && payload.filterField && payload.filterKey !== undefined) {
      node.addEventListener("click", (e) => {
        e.stopPropagation();
        opts.onClick(payload.filterField, payload.filterKey);
      });
    }
  }

  function fieldMeta(fields, name) {
    return fields.find((f) => f.field === name) || { field: name || "", label: name || "", unit: "", about: "", kind: "dim" };
  }

  function drawEmpty(svg, W, H, msg) {
    svg.appendChild(el("text", {
      x: W / 2, y: H / 2, "text-anchor": "middle", class: "viz-axis-text", "font-size": 14,
    }, msg));
    return svg;
  }

  function drawLegend(svg, items, colorOf, x0, y0, maxItems) {
    const shown = items.slice(0, maxItems || 7);
    let cx = x0;
    for (const item of shown) {
      const g = el("g", { transform: `translate(${cx}, ${y0})` });
      g.appendChild(el("rect", { x: 0, y: -8, width: 10, height: 10, rx: 3, fill: colorOf(item) }));
      const label = trunc(item, 16);
      g.appendChild(el("text", { x: 14, y: 1, class: "viz-axis-text" }, label));
      svg.appendChild(g);
      cx += 26 + label.length * 6.2;
      if (cx > x0 + 620) break;
    }
  }

  // -------------------------------------------------------------------------
  // 1. RANKED BAR & 2. LOLLIPOP (with optional Layer 2 benchmark line)
  // -------------------------------------------------------------------------
  function renderBarOrLollipop(svg, ctx, isLollipop) {
    const { rows, bindings, fields, palette, agg, sortDir, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "dim" || f.kind === "time" || f.kind === "geo")?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    const cF = bindings.color;
    const l2F = bindings.layer2;
    if (!xF || !yF) return drawEmpty(svg, W, H, "Bind a category/time field to X and a measure to Y.");

    const xMeta = fieldMeta(fields, xF);
    const yMeta = fieldMeta(fields, yF);
    const l2Meta = l2F ? fieldMeta(fields, l2F) : null;

    let groups = groupBy(rows, (r) => r[xF], yF, agg);
    if (sortDir === "desc") groups.sort((a, b) => b.value - a.value);
    else if (sortDir === "asc") groups.sort((a, b) => a.value - b.value);
    const maxBars = compact ? 10 : 18;
    groups = groups.slice(0, maxBars);

    const colorKeys = groups.map((g) => (cF ? g.rows[0][cF] : g.key));
    const colorOf = colorScale(palette, colorKeys);

    const pad = compact
      ? { t: 16, r: l2F ? 34 : 18, b: 36, l: 78 }
      : { t: 34, r: l2F ? 64 : 34, b: 46, l: 152 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const maxV = Math.max(1e-9, ...groups.map((g) => Math.max(0, g.value)));
    const minV = Math.min(0, ...groups.map((g) => g.value));
    const span = maxV - minV || 1;
    const xPos = (v) => pad.l + ((v - minV) / span) * pw;
    const zeroX = xPos(0);

    // Gridlines
    const ticks = compact ? 3 : 5;
    for (let i = 0; i <= ticks; i++) {
      const v = minV + (span * i) / ticks;
      const gx = xPos(v);
      svg.appendChild(el("line", { x1: gx, y1: pad.t, x2: gx, y2: pad.t + ph, class: "viz-gridline" }));
      svg.appendChild(el("text", { x: gx, y: pad.t + ph + 16, "text-anchor": "middle", class: "viz-axis-text" }, fmt(v)));
    }
    svg.appendChild(el("line", { x1: zeroX, y1: pad.t, x2: zeroX, y2: pad.t + ph, stroke: "var(--ink-muted)", "stroke-width": 1.2 }));

    const rowH = ph / Math.max(1, groups.length);
    const barH = Math.max(6, Math.min(28, rowH * 0.66));

    // Optional Layer 2 points along bars
    const l2Vals = l2F ? groups.map((g) => aggregate(g.rows.map((r) => num(r[l2F])), "avg")) : [];
    const l2Min = l2Vals.length ? Math.min(...l2Vals) : 0;
    const l2Max = l2Vals.length ? Math.max(...l2Vals) : 1;
    const l2Span = (l2Max - l2Min) || 1;
    const l2X = (v) => pad.l + ((v - l2Min) / l2Span) * pw;

    groups.forEach((g, idx) => {
      const cy = pad.t + idx * rowH + rowH / 2;
      const cKey = cF ? g.rows[0][cF] : g.key;
      const fill = colorOf(cKey);
      const x1 = Math.min(zeroX, xPos(g.value));
      const bw = Math.max(2, Math.abs(xPos(g.value) - zeroX));

      svg.appendChild(el("text", {
        x: pad.l - 8, y: cy + 4, "text-anchor": "end", class: "viz-axis-text",
      }, trunc(g.key, compact ? 11 : 22)));

      const payload = {
        title: String(g.key),
        rows: [
          [yMeta.label, fmt(g.value, yMeta.unit)],
          ...(cF ? [[fieldMeta(fields, cF).label, String(cKey)]] : []),
          ...(l2F ? [[`Layer 2 · ${l2Meta.label}`, fmt(l2Vals[idx], l2Meta.unit)]] : []),
          ["Records", String(g.count)],
        ],
        about: yMeta.about || xMeta.about,
        filterField: xF,
        filterKey: g.key,
      };

      if (isLollipop) {
        const stem = el("line", { x1: zeroX, y1: cy, x2: xPos(g.value), y2: cy, stroke: fill, "stroke-width": compact ? 2.2 : 3.2, "stroke-linecap": "round" });
        const dot = el("circle", { cx: xPos(g.value), cy, r: compact ? 4.5 : 7, fill, stroke: "var(--surface)", "stroke-width": 2 });
        attachMarkHandlers(stem, payload, opts);
        attachMarkHandlers(dot, payload, opts);
        svg.appendChild(stem);
        svg.appendChild(dot);
      } else {
        const rect = el("rect", { x: x1, y: cy - barH / 2, width: bw, height: barH, rx: 4, fill });
        attachMarkHandlers(rect, payload, opts);
        svg.appendChild(rect);
      }

      if (!compact) {
        svg.appendChild(el("text", {
          x: xPos(g.value) + (g.value >= 0 ? 8 : -8),
          y: cy + 4,
          "text-anchor": g.value >= 0 ? "start" : "end",
          class: "viz-value-text",
        }, fmt(g.value, yMeta.unit)));
      }
    });

    // Layer 2 overlay polyline
    if (l2F && groups.length > 1) {
      const pts = groups.map((g, idx) => `${l2X(l2Vals[idx]).toFixed(1)},${(pad.t + idx * rowH + rowH / 2).toFixed(1)}`).join(" ");
      svg.appendChild(el("polyline", { points: pts, fill: "none", stroke: "var(--accent-2)", "stroke-width": 2.4, "stroke-dasharray": "5 3" }));
      groups.forEach((g, idx) => {
        const cy = pad.t + idx * rowH + rowH / 2;
        const dot = el("circle", { cx: l2X(l2Vals[idx]), cy, r: compact ? 3 : 4.5, fill: "var(--accent-2)", stroke: "var(--surface)", "stroke-width": 1.5 });
        svg.appendChild(dot);
      });
      if (!compact) {
        svg.appendChild(el("text", { x: pad.l + pw, y: pad.t - 12, "text-anchor": "end", fill: "var(--accent-2)", "font-size": 11, "font-weight": 700 },
          `Layer 2: ${l2Meta.label} (${fmt(l2Min)} – ${fmt(l2Max, l2Meta.unit)})`));
      }
    }

    if (!compact) {
      svg.appendChild(el("text", { x: pad.l + pw / 2, y: H - 8, "text-anchor": "middle", class: "viz-axis-text", "font-weight": 700 },
        `${agg.toUpperCase()}(${yMeta.label})${yMeta.unit ? " · " + yMeta.unit : ""}`));
      if (cF) drawLegend(svg, [...new Set(colorKeys)], colorOf, pad.l, 16, 6);
    }
    return svg;
  }

  // -------------------------------------------------------------------------
  // 3. MULTI-SERIES LINE & 4. STACKED AREA / STREAM
  // -------------------------------------------------------------------------
  function renderTimeSeries(svg, ctx, stacked) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "time")?.field || fields.find((f) => f.kind === "dim")?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    const cF = bindings.color || fields.find((f) => f.kind === "dim" && f.field !== xF)?.field;
    const l2F = bindings.layer2;
    if (!xF || !yF) return drawEmpty(svg, W, H, "Bind a time field to X and a measure to Y.");

    const yMeta = fieldMeta(fields, yF);
    const l2Meta = l2F ? fieldMeta(fields, l2F) : null;
    const times = [...new Set(rows.map((r) => String(r[xF])))].sort();
    const seriesKeys = cF ? [...new Set(rows.map((r) => String(r[cF])))] : [yMeta.label];
    const colorOf = colorScale(palette, seriesKeys);

    const matrix = seriesKeys.map((sk) => {
      return {
        key: sk,
        vals: times.map((t) => {
          const matched = rows.filter((r) => String(r[xF]) === t && (!cF || String(r[cF]) === sk));
          return aggregate(matched.map((r) => num(r[yF])), agg);
        }),
      };
    });

    const pad = compact
      ? { t: 16, r: 16, b: 28, l: 42 }
      : { t: 38, r: l2F ? 62 : 28, b: 44, l: 68 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    let maxV = 1e-9;
    if (stacked) {
      for (let ti = 0; ti < times.length; ti++) {
        const sum = matrix.reduce((s, m) => s + Math.max(0, m.vals[ti]), 0);
        if (sum > maxV) maxV = sum;
      }
    } else {
      for (const m of matrix) {
        for (const v of m.vals) if (v > maxV) maxV = v;
      }
    }
    const xPos = (ti) => pad.l + (times.length <= 1 ? pw / 2 : (ti / (times.length - 1)) * pw);
    const yPos = (v) => pad.t + ph - (Math.max(0, v) / (maxV * 1.08)) * ph;

    // Gridlines
    const yTicks = compact ? 3 : 5;
    for (let i = 0; i <= yTicks; i++) {
      const v = (maxV * 1.08 * i) / yTicks;
      const gy = yPos(v);
      svg.appendChild(el("line", { x1: pad.l, y1: gy, x2: pad.l + pw, y2: gy, class: "viz-gridline" }));
      svg.appendChild(el("text", { x: pad.l - 8, y: gy + 4, "text-anchor": "end", class: "viz-axis-text" }, fmt(v)));
    }
    times.forEach((t, ti) => {
      if (compact && times.length > 6 && ti % 2 !== 0 && ti !== times.length - 1) return;
      svg.appendChild(el("text", { x: xPos(ti), y: pad.t + ph + 18, "text-anchor": "middle", class: "viz-axis-text" }, trunc(t, 9)));
    });

    if (stacked) {
      const cumPrev = new Array(times.length).fill(0);
      matrix.forEach((m) => {
        const top = m.vals.map((v, ti) => cumPrev[ti] + Math.max(0, v));
        const dTop = top.map((v, ti) => `${ti === 0 ? "M" : "L"} ${xPos(ti).toFixed(1)} ${yPos(v).toFixed(1)}`).join(" ");
        const dBot = [...cumPrev].reverse().map((v, ri) => {
          const ti = times.length - 1 - ri;
          return `L ${xPos(ti).toFixed(1)} ${yPos(v).toFixed(1)}`;
        }).join(" ");
        const area = el("path", { d: `${dTop} ${dBot} Z`, fill: colorOf(m.key), "fill-opacity": 0.82, stroke: "var(--surface)", "stroke-width": 1.2 });
        const total = m.vals.reduce((a, b) => a + b, 0);
        attachMarkHandlers(area, {
          title: m.key,
          rows: [
            [`Total ${yMeta.label}`, fmt(total, yMeta.unit)],
            [`Latest (${times[times.length - 1]})`, fmt(m.vals[m.vals.length - 1], yMeta.unit)],
          ],
          about: yMeta.about,
          filterField: cF || xF,
          filterKey: m.key,
        }, opts);
        svg.appendChild(area);
        for (let ti = 0; ti < times.length; ti++) cumPrev[ti] = top[ti];
      });
    } else {
      matrix.forEach((m) => {
        const stroke = colorOf(m.key);
        const pts = m.vals.map((v, ti) => `${xPos(ti).toFixed(1)},${yPos(v).toFixed(1)}`).join(" ");
        svg.appendChild(el("polyline", { points: pts, fill: "none", stroke, "stroke-width": compact ? 2 : 3, "stroke-linejoin": "round", "stroke-linecap": "round" }));
        m.vals.forEach((v, ti) => {
          const dot = el("circle", { cx: xPos(ti), cy: yPos(v), r: compact ? 3 : 5, fill: stroke, stroke: "var(--surface)", "stroke-width": 1.8 });
          attachMarkHandlers(dot, {
            title: `${m.key} · ${times[ti]}`,
            rows: [[yMeta.label, fmt(v, yMeta.unit)]],
            about: yMeta.about,
            filterField: cF || xF,
            filterKey: cF ? m.key : times[ti],
          }, opts);
          svg.appendChild(dot);
        });
      });

      // Layer 2 average line on right axis
      if (l2F && !compact) {
        const l2Vals = times.map((t) => aggregate(rows.filter((r) => String(r[xF]) === t).map((r) => num(r[l2F])), "avg"));
        const l2Max = Math.max(1e-9, ...l2Vals) * 1.12;
        const l2Y = (v) => pad.t + ph - (Math.max(0, v) / l2Max) * ph;
        const pts = l2Vals.map((v, ti) => `${xPos(ti).toFixed(1)},${l2Y(v).toFixed(1)}`).join(" ");
        svg.appendChild(el("polyline", { points: pts, fill: "none", stroke: "var(--accent-2)", "stroke-width": 2.6, "stroke-dasharray": "6 4" }));
        l2Vals.forEach((v, ti) => {
          svg.appendChild(el("circle", { cx: xPos(ti), cy: l2Y(v), r: 4.5, fill: "var(--accent-2)", stroke: "var(--surface)", "stroke-width": 1.5 }));
        });
        svg.appendChild(el("text", { x: pad.l + pw + 6, y: pad.t + 8, fill: "var(--accent-2)", "font-size": 10.5, "font-weight": 700 }, fmt(l2Max, l2Meta.unit)));
        svg.appendChild(el("text", { x: pad.l + pw + 6, y: pad.t + ph, fill: "var(--accent-2)", "font-size": 10.5, "font-weight": 700 }, "0"));
      }
    }

    if (!compact) drawLegend(svg, seriesKeys, colorOf, pad.l, 18, 7);
    return svg;
  }

  // -------------------------------------------------------------------------
  // 5. DUAL-LAYER COMBO (Bars on Left Axis + Layer 2 Line on Right Axis)
  // -------------------------------------------------------------------------
  function renderDualCombo(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "time" || f.kind === "dim")?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    const l2F = bindings.layer2 || fields.find((f) => f.kind === "measure" && f.field !== yF)?.field;
    if (!xF || !yF) return drawEmpty(svg, W, H, "Bind X (time/dim), Y (bar measure), and Layer 2 (line measure).");

    const yMeta = fieldMeta(fields, yF);
    const l2Meta = l2F ? fieldMeta(fields, l2F) : null;
    const groups = groupBy(rows, (r) => String(r[xF]), yF, agg);
    const l2Vals = l2F ? groups.map((g) => aggregate(g.rows.map((r) => num(r[l2F])), "avg")) : [];

    const pad = compact
      ? { t: 18, r: 34, b: 30, l: 44 }
      : { t: 38, r: 68, b: 48, l: 72 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const maxY = Math.max(1e-9, ...groups.map((g) => Math.max(0, g.value))) * 1.12;
    const minY = Math.min(0, ...groups.map((g) => g.value));
    const spanY = maxY - minY || 1;
    const yPos = (v) => pad.t + ph - ((v - minY) / spanY) * ph;
    const zeroY = yPos(0);

    const maxL2 = l2Vals.length ? Math.max(1e-9, ...l2Vals) * 1.12 : 1;
    const minL2 = l2Vals.length ? Math.min(0, ...l2Vals) : 0;
    const spanL2 = maxL2 - minL2 || 1;
    const l2Pos = (v) => pad.t + ph - ((v - minL2) / spanL2) * ph;

    // Gridlines & Left/Right axes
    const ticks = compact ? 3 : 5;
    for (let i = 0; i <= ticks; i++) {
      const v = minY + (spanY * i) / ticks;
      const gy = yPos(v);
      svg.appendChild(el("line", { x1: pad.l, y1: gy, x2: pad.l + pw, y2: gy, class: "viz-gridline" }));
      svg.appendChild(el("text", { x: pad.l - 8, y: gy + 4, "text-anchor": "end", class: "viz-axis-text" }, fmt(v)));
      if (l2F) {
        const v2 = minL2 + (spanL2 * i) / ticks;
        svg.appendChild(el("text", { x: pad.l + pw + 8, y: gy + 4, fill: "var(--accent-2)", "font-size": 10.5, "font-weight": 700 }, fmt(v2)));
      }
    }

    const colW = pw / Math.max(1, groups.length);
    const barW = Math.max(8, Math.min(48, colW * 0.56));
    const pts = [];

    groups.forEach((g, idx) => {
      const cx = pad.l + idx * colW + colW / 2;
      const y1 = Math.min(zeroY, yPos(g.value));
      const bh = Math.max(2, Math.abs(yPos(g.value) - zeroY));
      const rect = el("rect", { x: cx - barW / 2, y: y1, width: barW, height: bh, rx: 4, fill: palette[0], "fill-opacity": 0.85 });
      attachMarkHandlers(rect, {
        title: g.key,
        rows: [
          [`Layer 1 · ${yMeta.label}`, fmt(g.value, yMeta.unit)],
          ...(l2F ? [[`Layer 2 · ${l2Meta.label}`, fmt(l2Vals[idx], l2Meta.unit)]] : []),
          ["Records", String(g.count)],
        ],
        about: yMeta.about,
        filterField: xF,
        filterKey: g.key,
      }, opts);
      svg.appendChild(rect);

      if (!compact || groups.length <= 8 || idx % 2 === 0) {
        svg.appendChild(el("text", { x: cx, y: pad.t + ph + 18, "text-anchor": "middle", class: "viz-axis-text" }, trunc(g.key, compact ? 7 : 12)));
      }
      if (l2F) pts.push(`${cx.toFixed(1)},${l2Pos(l2Vals[idx]).toFixed(1)}`);
    });

    if (l2F && pts.length) {
      svg.appendChild(el("polyline", { points: pts.join(" "), fill: "none", stroke: "var(--accent-2)", "stroke-width": compact ? 2.2 : 3.2, "stroke-linejoin": "round" }));
      groups.forEach((g, idx) => {
        const cx = pad.l + idx * colW + colW / 2;
        const cy = l2Pos(l2Vals[idx]);
        const dot = el("circle", { cx, cy, r: compact ? 3.2 : 5.5, fill: "var(--accent-2)", stroke: "var(--surface)", "stroke-width": 2 });
        attachMarkHandlers(dot, {
          title: `${g.key} (Layer 2)`,
          rows: [
            [`Layer 2 · ${l2Meta.label}`, fmt(l2Vals[idx], l2Meta.unit)],
            [`Layer 1 · ${yMeta.label}`, fmt(g.value, yMeta.unit)],
          ],
          about: l2Meta.about,
          filterField: xF,
          filterKey: g.key,
        }, opts);
        svg.appendChild(dot);
      });
    }

    if (!compact) {
      svg.appendChild(el("text", { x: pad.l, y: 18, fill: palette[0], "font-size": 12, "font-weight": 800 }, `▊ Layer 1: ${yMeta.label} (${yMeta.unit || agg})`));
      if (l2F) {
        svg.appendChild(el("text", { x: pad.l + pw, y: 18, "text-anchor": "end", fill: "var(--accent-2)", "font-size": 12, "font-weight": 800 }, `∿ Layer 2: ${l2Meta.label} (${l2Meta.unit || "avg"})`));
      }
    }
    return svg;
  }

  // -------------------------------------------------------------------------
  // 6. SCATTER + BUBBLE + OLS TRENDLINE & QUADRANT MEDIANS
  // -------------------------------------------------------------------------
  function renderScatter(svg, ctx) {
    const { rows, bindings, fields, palette, compact, opts, W, H } = ctx;
    const measures = fields.filter((f) => f.kind === "measure");
    let xF = bindings.x;
    let yF = bindings.y;
    if (!xF || fieldMeta(fields, xF).kind !== "measure") xF = measures[0]?.field;
    if (!yF || fieldMeta(fields, yF).kind !== "measure" || yF === xF) yF = measures.find((m) => m.field !== xF)?.field || measures[0]?.field;
    if (!xF || !yF) return drawEmpty(svg, W, H, "Scatter requires two measure fields.");

    const cF = bindings.color || fields.find((f) => f.kind === "dim" || f.kind === "parent")?.field;
    const sF = bindings.size && fieldMeta(fields, bindings.size).kind === "measure" ? bindings.size : null;
    const lblF = fields.find((f) => f.kind === "label")?.field || fields.find((f) => f.kind === "dim")?.field;

    const xMeta = fieldMeta(fields, xF);
    const yMeta = fieldMeta(fields, yF);
    const sMeta = sF ? fieldMeta(fields, sF) : null;

    const xs = rows.map((r) => num(r[xF]));
    const ys = rows.map((r) => num(r[yF]));
    const ss = sF ? rows.map((r) => Math.max(0, num(r[sF]))) : [];
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const spanX = (maxX - minX) || 1;
    const spanY = (maxY - minY) || 1;
    const maxS = ss.length ? Math.max(1e-9, ...ss) : 1;

    const pad = compact
      ? { t: 16, r: 16, b: 28, l: 42 }
      : { t: 36, r: 30, b: 48, l: 68 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const xPos = (v) => pad.l + ((v - minX) / spanX) * pw;
    const yPos = (v) => pad.t + ph - ((v - minY) / spanY) * ph;

    // Grid + quadrant medians
    const ticks = compact ? 3 : 5;
    for (let i = 0; i <= ticks; i++) {
      const vx = minX + (spanX * i) / ticks;
      const vy = minY + (spanY * i) / ticks;
      svg.appendChild(el("line", { x1: xPos(vx), y1: pad.t, x2: xPos(vx), y2: pad.t + ph, class: "viz-gridline" }));
      svg.appendChild(el("line", { x1: pad.l, y1: yPos(vy), x2: pad.l + pw, y2: yPos(vy), class: "viz-gridline" }));
      svg.appendChild(el("text", { x: xPos(vx), y: pad.t + ph + 16, "text-anchor": "middle", class: "viz-axis-text" }, fmt(vx)));
      svg.appendChild(el("text", { x: pad.l - 8, y: yPos(vy) + 4, "text-anchor": "end", class: "viz-axis-text" }, fmt(vy)));
    }

    // OLS linear trendline
    const n = rows.length;
    if (n >= 3) {
      const mx = xs.reduce((a, b) => a + b, 0) / n;
      const my = ys.reduce((a, b) => a + b, 0) / n;
      let numS = 0, denS = 0;
      for (let i = 0; i < n; i++) { numS += (xs[i] - mx) * (ys[i] - my); denS += (xs[i] - mx) ** 2; }
      if (denS > 1e-9) {
        const slope = numS / denS;
        const intercept = my - slope * mx;
        const yA = Math.max(minY, Math.min(maxY, slope * minX + intercept));
        const yB = Math.max(minY, Math.min(maxY, slope * maxX + intercept));
        svg.appendChild(el("line", {
          x1: xPos(minX), y1: yPos(yA), x2: xPos(maxX), y2: yPos(yB),
          stroke: "var(--accent-2)", "stroke-width": 2, "stroke-dasharray": "6 4", opacity: 0.8,
        }));
      }
    }

    const cKeys = cF ? [...new Set(rows.map((r) => String(r[cF])))] : ["All"];
    const colorOf = colorScale(palette, cKeys);

    rows.forEach((r, idx) => {
      const cx = xPos(xs[idx]);
      const cy = yPos(ys[idx]);
      const radius = sF
        ? (compact ? 3.5 : 5) + Math.sqrt(ss[idx] / maxS) * (compact ? 8 : 16)
        : (compact ? 4 : 6.5);
      const ck = cF ? String(r[cF]) : "All";
      const dot = el("circle", { cx, cy, r: radius, fill: colorOf(ck), "fill-opacity": 0.78, stroke: "var(--surface)", "stroke-width": 1.6 });
      attachMarkHandlers(dot, {
        title: lblF ? String(r[lblF]) : ck,
        rows: [
          [xMeta.label, fmt(xs[idx], xMeta.unit)],
          [yMeta.label, fmt(ys[idx], yMeta.unit)],
          ...(sF ? [[sMeta.label, fmt(ss[idx], sMeta.unit)]] : []),
          ...(cF ? [[fieldMeta(fields, cF).label, ck]] : []),
        ],
        about: yMeta.about || xMeta.about,
        filterField: cF || lblF,
        filterKey: ck,
      }, opts);
      svg.appendChild(dot);
    });

    if (!compact) {
      svg.appendChild(el("text", { x: pad.l + pw / 2, y: H - 8, "text-anchor": "middle", class: "viz-axis-text", "font-weight": 700 },
        `${xMeta.label}${xMeta.unit ? " (" + xMeta.unit + ")" : ""}`));
      drawLegend(svg, cKeys, colorOf, pad.l, 18, 7);
    }
    return svg;
  }

  // -------------------------------------------------------------------------
  // 7. 2D MATRIX HEATMAP
  // -------------------------------------------------------------------------
  function renderHeatmap(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "time" || f.kind === "dim")?.field;
    const yDimF = bindings.color || fields.find((f) => (f.kind === "dim" || f.kind === "parent") && f.field !== xF)?.field;
    const valF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!xF || !yDimF || !valF) return drawEmpty(svg, W, H, "Heatmap needs X (dim/time), Color (second dim), and Y (measure).");

    const valMeta = fieldMeta(fields, valF);
    const cols = [...new Set(rows.map((r) => String(r[xF])))];
    const rKeys = [...new Set(rows.map((r) => String(r[yDimF])))].slice(0, compact ? 7 : 12);
    const cKeys = cols.slice(0, compact ? 9 : 14);

    const grid = new Map();
    let minV = Infinity, maxV = -Infinity;
    for (const rk of rKeys) {
      for (const ck of cKeys) {
        const matched = rows.filter((r) => String(r[yDimF]) === rk && String(r[xF]) === ck);
        const v = matched.length ? aggregate(matched.map((r) => num(r[valF])), agg) : null;
        grid.set(`${rk}||${ck}`, v);
        if (v !== null) { if (v < minV) minV = v; if (v > maxV) maxV = v; }
      }
    }
    if (!Number.isFinite(minV)) { minV = 0; maxV = 1; }
    const span = (maxV - minV) || 1;

    const pad = compact
      ? { t: 14, r: 12, b: 26, l: 64 }
      : { t: 32, r: 24, b: 44, l: 136 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;
    const cw = pw / Math.max(1, cKeys.length);
    const ch = ph / Math.max(1, rKeys.length);

    rKeys.forEach((rk, ri) => {
      svg.appendChild(el("text", { x: pad.l - 8, y: pad.t + ri * ch + ch / 2 + 4, "text-anchor": "end", class: "viz-axis-text" }, trunc(rk, compact ? 9 : 18)));
      cKeys.forEach((ck, ci) => {
        const v = grid.get(`${rk}||${ck}`);
        const t = v === null ? 0 : (v - minV) / span;
        const fill = v === null ? "var(--surface-alt)" : mixHex("#e2e8f0", palette[0], 0.15 + t * 0.85);
        const rect = el("rect", {
          x: pad.l + ci * cw + 1.5, y: pad.t + ri * ch + 1.5,
          width: Math.max(4, cw - 3), height: Math.max(4, ch - 3), rx: 4, fill,
        });
        attachMarkHandlers(rect, {
          title: `${rk} × ${ck}`,
          rows: [[valMeta.label, v === null ? "No data" : fmt(v, valMeta.unit)]],
          about: valMeta.about,
          filterField: yDimF,
          filterKey: rk,
        }, opts);
        svg.appendChild(rect);
        if (!compact && v !== null && cw > 42 && ch > 22) {
          svg.appendChild(el("text", {
            x: pad.l + ci * cw + cw / 2, y: pad.t + ri * ch + ch / 2 + 4,
            "text-anchor": "middle", "font-size": 10.5, "font-weight": 700,
            fill: t > 0.55 ? "#ffffff" : "#0f172a", "pointer-events": "none",
          }, fmt(v)));
        }
      });
    });

    cKeys.forEach((ck, ci) => {
      svg.appendChild(el("text", { x: pad.l + ci * cw + cw / 2, y: pad.t + ph + 16, "text-anchor": "middle", class: "viz-axis-text" }, trunc(ck, compact ? 6 : 11)));
    });
    return svg;
  }

  // -------------------------------------------------------------------------
  // 8. SQUARIFIED HIERARCHICAL TREEMAP
  // -------------------------------------------------------------------------
  function layoutTreemap(items, x, y, w, h) {
    const rects = [];
    const total = items.reduce((s, d) => s + d.value, 0) || 1;
    let cx = x, cy = y, cw = w, ch = h;
    const sorted = [...items].sort((a, b) => b.value - a.value);
    let i = 0;
    while (i < sorted.length) {
      const horiz = cw >= ch;
      let strip = [], stripSum = 0;
      const remTotal = sorted.slice(i).reduce((s, d) => s + d.value, 0) || 1;
      const targetFrac = Math.min(0.45, Math.max(0.22, sorted[i].value / remTotal));
      while (i < sorted.length) {
        strip.push(sorted[i]);
        stripSum += sorted[i].value;
        i++;
        if (stripSum / remTotal >= targetFrac || strip.length >= 4) break;
      }
      const frac = stripSum / remTotal;
      if (horiz) {
        const sw = cw * frac;
        let sy = cy;
        for (const item of strip) {
          const sh = ch * (item.value / (stripSum || 1));
          rects.push({ item, x: cx, y: sy, w: sw, h: sh });
          sy += sh;
        }
        cx += sw; cw -= sw;
      } else {
        const sh = ch * frac;
        let sx = cx;
        for (const item of strip) {
          const sw = cw * (item.value / (stripSum || 1));
          rects.push({ item, x: sx, y: cy, w: sw, h: sh });
          sx += sw;
        }
        cy += sh; ch -= sh;
      }
    }
    return rects;
  }

  function renderTreemap(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const pF = fields.find((f) => f.kind === "parent")?.field || bindings.color || bindings.x;
    const leafF = fields.find((f) => f.kind === "dim" && f.field !== pF)?.field || fields.find((f) => f.kind === "label")?.field || pF;
    const valF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!pF || !valF) return drawEmpty(svg, W, H, "Treemap needs a parent/dim field and a positive measure.");

    const valMeta = fieldMeta(fields, valF);
    const items = groupBy(rows, (r) => `${r[pF]}||${r[leafF]}`, valF, agg)
      .map((g) => {
        const [parent, leaf] = g.key.split("||");
        return { parent, leaf, value: Math.max(0.01, g.value), count: g.count };
      })
      .filter((d) => d.value > 0);

    const parents = [...new Set(items.map((d) => d.parent))];
    const colorOf = colorScale(palette, parents);
    const pad = compact ? { t: 8, r: 8, b: 8, l: 8 } : { t: 32, r: 14, b: 14, l: 14 };
    const rects = layoutTreemap(items, pad.l, pad.t, W - pad.l - pad.r, H - pad.t - pad.b);

    for (const r of rects) {
      const g = el("g");
      const box = el("rect", {
        x: r.x + 1.5, y: r.y + 1.5,
        width: Math.max(2, r.w - 3), height: Math.max(2, r.h - 3),
        rx: 5, fill: colorOf(r.item.parent), "fill-opacity": 0.88, stroke: "var(--surface)", "stroke-width": 1.6,
      });
      attachMarkHandlers(box, {
        title: r.item.leaf,
        rows: [
          [fieldMeta(fields, pF).label, r.item.parent],
          [valMeta.label, fmt(r.item.value, valMeta.unit)],
        ],
        about: valMeta.about,
        filterField: pF,
        filterKey: r.item.parent,
      }, opts);
      g.appendChild(box);
      if (r.w > (compact ? 42 : 64) && r.h > (compact ? 22 : 30)) {
        g.appendChild(el("text", {
          x: r.x + 8, y: r.y + 18, fill: "#ffffff", "font-size": compact ? 9.5 : 11.5, "font-weight": 800, "pointer-events": "none",
        }, trunc(r.item.leaf, Math.floor(r.w / 7.2))));
        if (!compact && r.h > 44) {
          g.appendChild(el("text", {
            x: r.x + 8, y: r.y + 34, fill: "rgba(255,255,255,0.88)", "font-size": 10.5, "font-family": "var(--font-mono)", "pointer-events": "none",
          }, fmt(r.item.value, valMeta.unit)));
        }
      }
      svg.appendChild(g);
    }

    if (!compact) drawLegend(svg, parents, colorOf, pad.l, 16, 7);
    return svg;
  }

  // -------------------------------------------------------------------------
  // 9. RADIAL SUNBURST (Parent Inner Ring + Clade/Leaf Outer Ring)
  // -------------------------------------------------------------------------
  function arcPath(cx, cy, r0, r1, a0, a1) {
    const large = a1 - a0 > Math.PI ? 1 : 0;
    const x0 = cx + r1 * Math.cos(a0), y0 = cy + r1 * Math.sin(a0);
    const x1 = cx + r1 * Math.cos(a1), y1 = cy + r1 * Math.sin(a1);
    const x2 = cx + r0 * Math.cos(a1), y2 = cy + r0 * Math.sin(a1);
    const x3 = cx + r0 * Math.cos(a0), y3 = cy + r0 * Math.sin(a0);
    return `M ${x0.toFixed(1)} ${y0.toFixed(1)} A ${r1} ${r1} 0 ${large} 1 ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)} A ${r0} ${r0} 0 ${large} 0 ${x3.toFixed(1)} ${y3.toFixed(1)} Z`;
  }

  function renderSunburst(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const pF = fields.find((f) => f.kind === "parent")?.field || bindings.color || bindings.x;
    const leafF = fields.find((f) => f.kind === "dim" && f.field !== pF)?.field || pF;
    const valF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!pF || !valF) return drawEmpty(svg, W, H, "Sunburst needs a parent hierarchy field and a measure.");

    const valMeta = fieldMeta(fields, valF);
    const byParent = new Map();
    let total = 0;
    for (const r of rows) {
      const p = String(r[pF]), l = String(r[leafF]), v = Math.max(0.01, num(r[valF]));
      total += v;
      if (!byParent.has(p)) byParent.set(p, { parent: p, total: 0, children: new Map() });
      const node = byParent.get(p);
      node.total += v;
      node.children.set(l, (node.children.get(l) || 0) + v);
    }
    const parents = [...byParent.values()].sort((a, b) => b.total - a.total);
    const colorOf = colorScale(palette, parents.map((p) => p.parent));

    const cx = W / 2, cy = H / 2 + (compact ? 0 : 8);
    const R = Math.min(W, H) * (compact ? 0.44 : 0.40);
    const r0 = R * 0.30, r1 = R * 0.62, r2 = R;

    let angle = -Math.PI / 2;
    for (const p of parents) {
      const sweep = (p.total / (total || 1)) * Math.PI * 2;
      const end = angle + Math.max(0.02, sweep - 0.01);
      const inner = el("path", { d: arcPath(cx, cy, r0, r1, angle, end), fill: colorOf(p.parent), stroke: "var(--surface)", "stroke-width": 1.6 });
      attachMarkHandlers(inner, {
        title: p.parent,
        rows: [
          [valMeta.label, fmt(p.total, valMeta.unit)],
          ["Share", ((p.total / (total || 1)) * 100).toFixed(1) + "%"],
        ],
        about: valMeta.about,
        filterField: pF,
        filterKey: p.parent,
      }, opts);
      svg.appendChild(inner);

      let cAng = angle;
      const kids = [...p.children.entries()].sort((a, b) => b[1] - a[1]);
      for (const [kName, kVal] of kids) {
        const kSweep = (kVal / (p.total || 1)) * (end - angle);
        const kEnd = cAng + Math.max(0.012, kSweep - 0.006);
        const outer = el("path", {
          d: arcPath(cx, cy, r1 + 2, r2, cAng, Math.min(end, kEnd)),
          fill: colorOf(p.parent), "fill-opacity": 0.68, stroke: "var(--surface)", "stroke-width": 1.2,
        });
        attachMarkHandlers(outer, {
          title: kName,
          rows: [
            [fieldMeta(fields, pF).label, p.parent],
            [valMeta.label, fmt(kVal, valMeta.unit)],
          ],
          about: valMeta.about,
          filterField: pF,
          filterKey: p.parent,
        }, opts);
        svg.appendChild(outer);
        cAng += kSweep;
      }
      angle += sweep;
    }

    svg.appendChild(el("text", { x: cx, y: cy - 3, "text-anchor": "middle", class: "viz-value-text", "font-size": compact ? 10 : 13 }, fmt(total)));
    svg.appendChild(el("text", { x: cx, y: cy + 12, "text-anchor": "middle", class: "viz-axis-text", "font-size": compact ? 8.5 : 10.5 }, trunc(valMeta.unit || valMeta.label, 12)));
    if (!compact) drawLegend(svg, parents.map((p) => p.parent), colorOf, 18, 20, 7);
    return svg;
  }

  // -------------------------------------------------------------------------
  // 10. FLOW / SANKEY DIAGRAM
  // -------------------------------------------------------------------------
  function renderSankey(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const srcF = bindings.x || fields.find((f) => f.kind === "parent" || f.kind === "dim")?.field;
    const dstF = bindings.color || fields.find((f) => f.kind === "dim" && f.field !== srcF)?.field;
    const valF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!srcF || !dstF || !valF) return drawEmpty(svg, W, H, "Sankey needs Source (X), Target (Color), and Measure (Y).");

    const valMeta = fieldMeta(fields, valF);
    const linkMap = new Map();
    const srcTotals = new Map(), dstTotals = new Map();
    for (const r of rows) {
      const s = String(r[srcF]), d = String(r[dstF]), v = Math.max(0, num(r[valF]));
      if (v <= 0) continue;
      const lk = `${s}||${d}`;
      linkMap.set(lk, (linkMap.get(lk) || 0) + v);
      srcTotals.set(s, (srcTotals.get(s) || 0) + v);
      dstTotals.set(d, (dstTotals.get(d) || 0) + v);
    }

    const srcs = [...srcTotals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    const dsts = [...dstTotals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    const total = srcs.reduce((s, x) => s + x[1], 0) || 1;
    const colorOf = colorScale(palette, dsts.map((d) => d[0]));

    const pad = compact
      ? { t: 12, r: 72, b: 12, l: 72 }
      : { t: 28, r: 148, b: 24, l: 148 };
    const nodeW = compact ? 10 : 16;
    const ph = H - pad.t - pad.b;
    const gap = compact ? 5 : 8;

    const layoutCol = (entries, x) => {
      const avail = ph - gap * Math.max(0, entries.length - 1);
      const map = new Map();
      let y = pad.t;
      for (const [k, v] of entries) {
        const h = Math.max(4, (v / total) * avail);
        map.set(k, { key: k, total: v, x, y, h, offset: 0 });
        y += h + gap;
      }
      return map;
    };
    const leftNodes = layoutCol(srcs, pad.l);
    const rightNodes = layoutCol(dsts, W - pad.r - nodeW);

    // Draw ribbons
    for (const [lk, v] of linkMap.entries()) {
      const [s, d] = lk.split("||");
      const ln = leftNodes.get(s), rn = rightNodes.get(d);
      if (!ln || !rn) continue;
      const sh = (v / (ln.total || 1)) * ln.h;
      const dh = (v / (rn.total || 1)) * rn.h;
      const y1 = ln.y + ln.offset + sh / 2;
      const y2 = rn.y + rn.offset + dh / 2;
      ln.offset += sh;
      rn.offset += dh;
      const x1 = ln.x + nodeW, x2 = rn.x;
      const mx = (x1 + x2) / 2;
      const path = el("path", {
        d: `M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}`,
        fill: "none", stroke: colorOf(d), "stroke-width": Math.max(1.5, (sh + dh) / 2), "stroke-opacity": 0.42,
      });
      attachMarkHandlers(path, {
        title: `${s} → ${d}`,
        rows: [[valMeta.label, fmt(v, valMeta.unit)]],
        about: valMeta.about,
        filterField: dstF,
        filterKey: d,
      }, opts);
      svg.appendChild(path);
    }

    // Draw nodes
    for (const n of leftNodes.values()) {
      const rect = el("rect", { x: n.x, y: n.y, width: nodeW, height: n.h, rx: 3, fill: "var(--ink)" });
      attachMarkHandlers(rect, { title: n.key, rows: [[valMeta.label, fmt(n.total, valMeta.unit)]], filterField: srcF, filterKey: n.key }, opts);
      svg.appendChild(rect);
      svg.appendChild(el("text", { x: n.x - 6, y: n.y + n.h / 2 + 4, "text-anchor": "end", class: "viz-axis-text" }, trunc(n.key, compact ? 10 : 20)));
    }
    for (const n of rightNodes.values()) {
      const rect = el("rect", { x: n.x, y: n.y, width: nodeW, height: n.h, rx: 3, fill: colorOf(n.key) });
      attachMarkHandlers(rect, { title: n.key, rows: [[valMeta.label, fmt(n.total, valMeta.unit)]], filterField: dstF, filterKey: n.key }, opts);
      svg.appendChild(rect);
      svg.appendChild(el("text", { x: n.x + nodeW + 6, y: n.y + n.h / 2 + 4, "text-anchor": "start", class: "viz-axis-text" }, trunc(n.key, compact ? 10 : 20)));
    }
    return svg;
  }

  // -------------------------------------------------------------------------
  // 11. OFFLINE GEO HEX CARTOGRAM (50 US States + DC OR World Macro-Regions)
  // -------------------------------------------------------------------------
  function hexPoints(cx, cy, r) {
    const pts = [];
    for (let i = 0; i < 6; i++) {
      const a = (Math.PI / 3) * i - Math.PI / 6;
      pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`);
    }
    return pts.join(" ");
  }

  function renderGeoHex(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const geoF = fields.find((f) => f.kind === "geo")?.field || bindings.x;
    const valF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!geoF || !valF) return drawEmpty(svg, W, H, "Geo Hex Cartogram needs a geo field and a measure.");

    const valMeta = fieldMeta(fields, valF);
    const groups = groupBy(rows, (r) => String(r[geoF]).trim().toUpperCase(), valF, agg);
    const byCode = new Map(groups.map((g) => [g.key, g]));
    const isWorld = groups.length > 0 && groups.every((g) => WORLD_HEX_GRID[g.key]);
    const isUS = !isWorld && groups.some((g) => US_HEX_GRID[g.key]);
    const layout = isUS ? US_HEX_GRID : WORLD_HEX_GRID;

    const vals = groups.map((g) => g.value);
    const minV = Math.min(...vals, 0), maxV = Math.max(...vals, 1);
    const span = (maxV - minV) || 1;

    const cols = isUS ? 12 : 6;
    const rowCount = isUS ? 8 : 3;
    const r = Math.min((W - 40) / (cols * 1.82), (H - (compact ? 24 : 58)) / (rowCount * 1.65));
    const dx = r * Math.sqrt(3);
    const dy = r * 1.52;
    const gridW = (cols - 0.5) * dx;
    const gridH = (rowCount - 1) * dy + 2 * r;
    const ox = (W - gridW) / 2 + r;
    const oy = (H - gridH) / 2 + (compact ? r * 0.6 : r * 1.2);

    for (const [code, coord] of Object.entries(layout)) {
      const [col, row, niceName] = coord;
      const cx = ox + col * dx + (row % 2 ? dx / 2 : 0);
      const cy = oy + row * dy;
      const g = byCode.get(code);
      const v = g ? g.value : null;
      const t = v === null ? 0 : (v - minV) / span;
      const fill = v === null ? "var(--surface-alt)" : mixHex("#dbeafe", palette[0], 0.12 + t * 0.88);
      const poly = el("polygon", {
        points: hexPoints(cx, cy, r * 0.94),
        fill, stroke: "var(--surface)", "stroke-width": compact ? 1.2 : 2,
      });
      attachMarkHandlers(poly, {
        title: niceName ? `${niceName} (${code})` : (g?.rows[0]?.state_name ? `${g.rows[0].state_name} (${code})` : code),
        rows: [
          [valMeta.label, v === null ? "No data" : fmt(v, valMeta.unit)],
          ...(g ? [["Records", String(g.count)]] : []),
        ],
        about: valMeta.about,
        filterField: geoF,
        filterKey: code,
      }, opts);
      svg.appendChild(poly);
      svg.appendChild(el("text", {
        x: cx, y: cy + (compact ? 3 : 2), "text-anchor": "middle",
        "font-size": Math.max(8, r * (isUS ? 0.52 : 0.34)), "font-weight": 800,
        fill: t > 0.52 ? "#ffffff" : "#0f172a", "pointer-events": "none",
      }, code));
      if (!compact && !isUS && v !== null) {
        svg.appendChild(el("text", {
          x: cx, y: cy + r * 0.42, "text-anchor": "middle", "font-size": 10, "font-family": "var(--font-mono)",
          fill: t > 0.52 ? "#ffffff" : "#0f172a", "pointer-events": "none",
        }, fmt(v)));
      }
    }

    if (!compact) {
      svg.appendChild(el("text", { x: W / 2, y: 20, "text-anchor": "middle", class: "viz-axis-text", "font-weight": 700 },
        `${isUS ? "Equal-Area US Hex Atlas" : "Equal-Area World Region Cartogram"} · ${valMeta.label} (${fmt(minV)} → ${fmt(maxV, valMeta.unit)})`));
    }
    return svg;
  }

  // -------------------------------------------------------------------------
  // 12. WATERFALL BRIDGE (with optional Layer 2 overlay)
  // -------------------------------------------------------------------------
  function renderWaterfall(svg, ctx) {
    const { rows, bindings, fields, agg, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "dim" || f.kind === "time")?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    const l2F = bindings.layer2;
    if (!xF || !yF) return drawEmpty(svg, W, H, "Waterfall needs a step dimension (X) and a measure (Y).");

    const yMeta = fieldMeta(fields, yF);
    const l2Meta = l2F ? fieldMeta(fields, l2F) : null;
    const groups = groupBy(rows, (r) => String(r[xF]), yF, agg).slice(0, compact ? 10 : 14);
    let run = 0;
    const steps = groups.map((g, idx) => {
      const start = idx === 0 ? 0 : run;
      const end = idx === 0 ? g.value : run + g.value;
      run = end;
      return { ...g, start, end, isBase: idx === 0, l2: l2F ? aggregate(g.rows.map((r) => num(r[l2F])), "avg") : null };
    });
    steps.push({ key: "Ending Total", value: run, start: 0, end: run, isTotal: true, count: rows.length, l2: null });

    const allV = steps.flatMap((s) => [s.start, s.end, 0]);
    const minV = Math.min(...allV), maxV = Math.max(...allV, 1) * 1.1;
    const span = (maxV - minV) || 1;
    const pad = compact ? { t: 16, r: 14, b: 30, l: 42 } : { t: 36, r: 44, b: 56, l: 64 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    const yPos = (v) => pad.t + ph - ((v - minV) / span) * ph;

    const colW = pw / Math.max(1, steps.length);
    const barW = Math.max(8, Math.min(44, colW * 0.62));

    for (let i = 0; i <= 4; i++) {
      const v = minV + (span * i) / 4;
      svg.appendChild(el("line", { x1: pad.l, y1: yPos(v), x2: pad.l + pw, y2: yPos(v), class: "viz-gridline" }));
      svg.appendChild(el("text", { x: pad.l - 7, y: yPos(v) + 4, "text-anchor": "end", class: "viz-axis-text" }, fmt(v)));
    }

    steps.forEach((s, idx) => {
      const cx = pad.l + idx * colW + colW / 2;
      const yTop = yPos(Math.max(s.start, s.end));
      const yBot = yPos(Math.min(s.start, s.end));
      const fill = s.isTotal || s.isBase ? "var(--accent)" : s.value >= 0 ? "var(--good)" : "var(--bad)";
      const rect = el("rect", { x: cx - barW / 2, y: yTop, width: barW, height: Math.max(3, yBot - yTop), rx: 4, fill });
      attachMarkHandlers(rect, {
        title: s.key,
        rows: [
          [s.isTotal ? "Ending Total" : yMeta.label, fmt(s.value, yMeta.unit)],
          ["Running Total", fmt(s.end, yMeta.unit)],
          ...(s.l2 !== null ? [[`Layer 2 · ${l2Meta.label}`, fmt(s.l2, l2Meta.unit)]] : []),
        ],
        about: yMeta.about,
        filterField: s.isTotal ? null : xF,
        filterKey: s.key,
      }, opts);
      svg.appendChild(rect);
      if (idx < steps.length - 1) {
        svg.appendChild(el("line", {
          x1: cx + barW / 2, y1: yPos(s.end), x2: cx + colW - barW / 2, y2: yPos(s.end),
          stroke: "var(--ink-muted)", "stroke-dasharray": "3 3", "stroke-width": 1,
        }));
      }
      if (!compact || idx % 2 === 0 || s.isTotal) {
        svg.appendChild(el("text", { x: cx, y: pad.t + ph + 16, "text-anchor": "middle", class: "viz-axis-text" }, trunc(s.key, compact ? 7 : 11)));
      }
    });
    return svg;
  }

  // -------------------------------------------------------------------------
  // 13. PERIOD SLOPEGRAPH (First vs Last Time Period)
  // -------------------------------------------------------------------------
  function renderSlopegraph(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const tF = fields.find((f) => f.kind === "time")?.field || bindings.x;
    const dF = bindings.color || fields.find((f) => f.kind === "dim" && f.field !== tF)?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!tF || !dF || !yF) return drawEmpty(svg, W, H, "Slopegraph needs a time field, a category, and a measure.");

    const yMeta = fieldMeta(fields, yF);
    const times = [...new Set(rows.map((r) => String(r[tF])))].sort();
    const t0 = times[0], t1 = times[times.length - 1];
    const dims = [...new Set(rows.map((r) => String(r[dF])))].slice(0, compact ? 7 : 10);
    const colorOf = colorScale(palette, dims);

    const lines = dims.map((d) => {
      const v0 = aggregate(rows.filter((r) => String(r[dF]) === d && String(r[tF]) === t0).map((r) => num(r[yF])), agg);
      const v1 = aggregate(rows.filter((r) => String(r[dF]) === d && String(r[tF]) === t1).map((r) => num(r[yF])), agg);
      return { key: d, v0, v1, delta: v1 - v0 };
    });

    const allV = lines.flatMap((l) => [l.v0, l.v1]);
    const minV = Math.min(...allV), maxV = Math.max(...allV);
    const span = (maxV - minV) || 1;
    const pad = compact ? { t: 22, r: 64, b: 16, l: 64 } : { t: 40, r: 156, b: 24, l: 156 };
    const x0 = pad.l, x1 = W - pad.r;
    const yPos = (v) => pad.t + (H - pad.t - pad.b) * (1 - (v - minV) / span);

    svg.appendChild(el("line", { x1: x0, y1: pad.t - 6, x2: x0, y2: H - pad.b + 6, stroke: "var(--border)", "stroke-width": 1.5 }));
    svg.appendChild(el("line", { x1: x1, y1: pad.t - 6, x2: x1, y2: H - pad.b + 6, stroke: "var(--border)", "stroke-width": 1.5 }));
    svg.appendChild(el("text", { x: x0, y: pad.t - 14, "text-anchor": "middle", class: "viz-value-text" }, t0));
    svg.appendChild(el("text", { x: x1, y: pad.t - 14, "text-anchor": "middle", class: "viz-value-text" }, t1));

    lines.forEach((l) => {
      const c = colorOf(l.key);
      const yA = yPos(l.v0), yB = yPos(l.v1);
      const seg = el("line", { x1: x0, y1: yA, x2: x1, y2: yB, stroke: c, "stroke-width": compact ? 2.4 : 3.2 });
      const payload = {
        title: l.key,
        rows: [
          [t0, fmt(l.v0, yMeta.unit)],
          [t1, fmt(l.v1, yMeta.unit)],
          ["Net Change", (l.delta >= 0 ? "+" : "") + fmt(l.delta, yMeta.unit)],
        ],
        about: yMeta.about,
        filterField: dF,
        filterKey: l.key,
      };
      attachMarkHandlers(seg, payload, opts);
      svg.appendChild(seg);
      svg.appendChild(el("circle", { cx: x0, cy: yA, r: compact ? 3.5 : 5, fill: c }));
      svg.appendChild(el("circle", { cx: x1, cy: yB, r: compact ? 3.5 : 5, fill: c }));
      svg.appendChild(el("text", { x: x0 - 8, y: yA + 4, "text-anchor": "end", class: "viz-axis-text" }, `${trunc(l.key, compact ? 8 : 14)} ${fmt(l.v0)}`));
      svg.appendChild(el("text", { x: x1 + 8, y: yB + 4, "text-anchor": "start", class: "viz-axis-text" }, `${fmt(l.v1)} ${trunc(l.key, compact ? 8 : 14)}`));
    });
    return svg;
  }

  // -------------------------------------------------------------------------
  // 14. FACETED SMALL MULTIPLES TRELLIS
  // -------------------------------------------------------------------------
  function renderSmallMultiples(svg, ctx) {
    const { rows, bindings, fields, palette, agg, compact, opts, W, H } = ctx;
    const xF = bindings.x || fields.find((f) => f.kind === "time")?.field || fields.find((f) => f.kind === "dim")?.field;
    const fF = bindings.color || fields.find((f) => f.kind === "dim" && f.field !== xF)?.field;
    const yF = bindings.y || fields.find((f) => f.kind === "measure")?.field;
    if (!xF || !fF || !yF) return drawEmpty(svg, W, H, "Small Multiples needs X (time), Color/Facet (dim), and Y (measure).");

    const yMeta = fieldMeta(fields, yF);
    const xs = [...new Set(rows.map((r) => String(r[xF])))].sort();
    const facets = [...new Set(rows.map((r) => String(r[fF])))].slice(0, compact ? 6 : 9);
    const colorOf = colorScale(palette, facets);

    const series = facets.map((fk) => ({
      key: fk,
      vals: xs.map((x) => aggregate(rows.filter((r) => String(r[fF]) === fk && String(r[xF]) === x).map((r) => num(r[yF])), agg)),
    }));
    const maxV = Math.max(1e-9, ...series.flatMap((s) => s.vals)) * 1.1;

    const cols = facets.length <= 4 ? 2 : 3;
    const rCount = Math.ceil(facets.length / cols);
    const gap = compact ? 8 : 14;
    const pad = compact ? 8 : 16;
    const cw = (W - pad * 2 - gap * (cols - 1)) / cols;
    const ch = (H - pad * 2 - gap * (rCount - 1)) / rCount;

    series.forEach((s, idx) => {
      const col = idx % cols, row = Math.floor(idx / cols);
      const gx = pad + col * (cw + gap), gy = pad + row * (ch + gap);
      const g = el("g");
      const bg = el("rect", { x: gx, y: gy, width: cw, height: ch, rx: 8, fill: "var(--surface-alt)", stroke: "var(--border)", "stroke-width": 1 });
      attachMarkHandlers(bg, {
        title: s.key,
        rows: [
          [`Peak ${yMeta.label}`, fmt(Math.max(...s.vals), yMeta.unit)],
          [`Latest (${xs[xs.length - 1]})`, fmt(s.vals[s.vals.length - 1], yMeta.unit)],
        ],
        about: yMeta.about,
        filterField: fF,
        filterKey: s.key,
      }, opts);
      g.appendChild(bg);
      g.appendChild(el("text", { x: gx + 8, y: gy + 15, class: "viz-value-text", "font-size": compact ? 9.5 : 11 }, trunc(s.key, 18)));

      const ix = gx + 10, iy = gy + 22, iw = cw - 20, ih = ch - 32;
      const px = (i) => ix + (xs.length <= 1 ? iw / 2 : (i / (xs.length - 1)) * iw);
      const py = (v) => iy + ih - (Math.max(0, v) / maxV) * ih;
      const c = colorOf(s.key);
      const areaD = s.vals.map((v, i) => `${i === 0 ? "M" : "L"} ${px(i).toFixed(1)} ${py(v).toFixed(1)}`).join(" ") + ` L ${px(xs.length - 1).toFixed(1)} ${iy + ih} L ${px(0).toFixed(1)} ${iy + ih} Z`;
      g.appendChild(el("path", { d: areaD, fill: c, "fill-opacity": 0.22, "pointer-events": "none" }));
      g.appendChild(el("polyline", { points: s.vals.map((v, i) => `${px(i).toFixed(1)},${py(v).toFixed(1)}`).join(" "), fill: "none", stroke: c, "stroke-width": 2.2, "pointer-events": "none" }));
      svg.appendChild(g);
    });
    return svg;
  }

  // -------------------------------------------------------------------------
  // Public Dispatcher
  // -------------------------------------------------------------------------
  function renderChart(container, config) {
    const W = config.width || (config.compact ? 340 : 880);
    const H = config.height || (config.compact ? 190 : 480);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": config.ariaLabel || `${config.viz} visualization` });
    const ctx = {
      rows: config.rows || [],
      bindings: config.bindings || {},
      fields: config.fields || [],
      palette: config.palette || ["#0f62fe", "#d9480f", "#0d9488", "#7c3aed", "#c2410c", "#2563eb"],
      agg: config.agg || "sum",
      sortDir: config.sortDir || "desc",
      compact: !!config.compact,
      opts: {
        onHover: config.onHover,
        onLeave: config.onLeave,
        onClick: config.onClick,
        activeHighlight: config.activeHighlight || null,
      },
      W, H,
    };

    if (!ctx.rows.length) {
      drawEmpty(svg, W, H, "No rows match the current filter. Clear filters to restore data.");
    } else {
      switch (config.viz) {
        case "bar": renderBarOrLollipop(svg, ctx, false); break;
        case "lollipop": renderBarOrLollipop(svg, ctx, true); break;
        case "line": renderTimeSeries(svg, ctx, false); break;
        case "area_stream": renderTimeSeries(svg, ctx, true); break;
        case "dual_combo": renderDualCombo(svg, ctx); break;
        case "scatter": renderScatter(svg, ctx); break;
        case "heatmap": renderHeatmap(svg, ctx); break;
        case "treemap": renderTreemap(svg, ctx); break;
        case "sunburst": renderSunburst(svg, ctx); break;
        case "sankey": renderSankey(svg, ctx); break;
        case "geo_hex": renderGeoHex(svg, ctx); break;
        case "waterfall": renderWaterfall(svg, ctx); break;
        case "slopegraph": renderSlopegraph(svg, ctx); break;
        case "small_multiples": renderSmallMultiples(svg, ctx); break;
        default: renderBarOrLollipop(svg, ctx, false);
      }
    }

    if (container) {
      container.innerHTML = "";
      container.appendChild(svg);
    }
    return svg;
  }

  global.DERPYCharts = { renderChart, fmt, aggregate };
})(typeof window !== "undefined" ? window : globalThis);
