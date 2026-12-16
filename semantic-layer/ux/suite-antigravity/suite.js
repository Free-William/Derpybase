// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio Suite + Demo Gallery Controller (Antigravity C-suite Blind Fork)
// Pure row-driven compatibility engine, drag-and-drop (shelves + spatial canvas drop),
// keyboard parity, undo/redo, Web Audio foley (remembered mute), WCAG contrast audit,
// and theme-immune auto-hiding top anchor recovery.
(function (global) {
  "use strict";

  // -------------------------------------------------------------------------
  // Pure Row-Driven Engine Helpers (also exported for Node tests)
  // -------------------------------------------------------------------------
  function parseCSV(text) {
    const rows = [];
    let row = [], cur = "", inQ = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (inQ) {
        if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; }
        else if (ch === '"') inQ = false;
        else cur += ch;
      } else {
        if (ch === '"') inQ = true;
        else if (ch === ",") { row.push(cur); cur = ""; }
        else if (ch === "\n") {
          row.push(cur); cur = "";
          if (row.some((c) => c !== "")) rows.push(row);
          row = [];
        } else if (ch !== "\r") cur += ch;
      }
    }
    if (cur !== "" || row.length) {
      row.push(cur);
      if (row.some((c) => c !== "")) rows.push(row);
    }
    if (!rows.length) return [];
    const header = rows[0].map((h) => h.trim());
    return rows.slice(1).map((r) => {
      const obj = {};
      header.forEach((h, idx) => { obj[h] = r[idx] !== undefined ? r[idx] : ""; });
      return obj;
    });
  }

  function countKinds(fields) {
    const counts = { dim: 0, measure: 0, time: 0, geo: 0, parent: 0, label: 0 };
    for (const f of fields || []) {
      if (counts[f.kind] !== undefined) counts[f.kind]++;
    }
    return counts;
  }

  function computeFittingViz(fields, vizTypes) {
    const counts = countKinds(fields);
    const fitting = [];
    const unfitting = [];
    for (const vt of vizTypes || []) {
      const reqs = String(vt.required_kinds || "").split("+").map((s) => s.trim()).filter(Boolean);
      const needed = {};
      for (const rk of reqs) needed[rk] = (needed[rk] || 0) + 1;

      const missing = [];
      for (const [k, needCount] of Object.entries(needed)) {
        // Note: `parent` can also act as a `dim` when counting dims for multi-dim charts,
        // while `parent` itself strictly requires a `parent` kind.
        let avail = counts[k] || 0;
        if (k === "dim") avail += counts.parent || 0;
        if (avail < needCount) {
          missing.push(needCount > 1 ? `${needCount}× ${k}` : k);
        }
      }
      if (!missing.length) {
        fitting.push({ ...vt, fits: true, reason: "Fits dataset field kinds" });
      } else {
        unfitting.push({ ...vt, fits: false, reason: `Needs ${missing.join(" + ")}` });
      }
    }
    return { fitting, unfitting, counts };
  }

  function defaultBindingsForViz(viz, fields, dsMeta) {
    const byKind = (k) => fields.filter((f) => f.kind === k);
    const dims = [...byKind("dim"), ...byKind("parent")];
    const measures = byKind("measure");
    const times = byKind("time");
    const geos = byKind("geo");
    const parents = byKind("parent");
    const valid = (name) => name && fields.some((f) => f.field === name) ? name : "";

    let x = valid(dsMeta?.default_x);
    let y = valid(dsMeta?.default_y);
    let color = valid(dsMeta?.default_color);
    let size = valid(dsMeta?.default_size);
    let layer2 = valid(dsMeta?.default_layer2);

    const kindOf = (name) => fields.find((f) => f.field === name)?.kind;

    if (viz === "scatter") {
      if (kindOf(x) !== "measure") x = measures[0]?.field || "";
      if (kindOf(y) !== "measure" || y === x) y = measures.find((m) => m.field !== x)?.field || measures[0]?.field || "";
      if (!color) color = dims[0]?.field || "";
    } else if (viz === "geo_hex") {
      x = geos[0]?.field || x;
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
    } else if (viz === "treemap" || viz === "sunburst") {
      x = parents[0]?.field || dims[0]?.field || "";
      color = x;
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
    } else if (viz === "line" || viz === "area_stream" || viz === "slopegraph" || viz === "small_multiples") {
      x = times[0]?.field || dims[0]?.field || "";
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
      if (!color || color === x) color = dims.find((d) => d.field !== x)?.field || "";
    } else if (viz === "dual_combo") {
      x = times[0]?.field || dims[0]?.field || "";
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
      if (!layer2 || layer2 === y || kindOf(layer2) !== "measure") {
        layer2 = measures.find((m) => m.field !== y)?.field || "";
      }
    } else if (viz === "sankey" || viz === "heatmap") {
      if (!x || kindOf(x) === "measure") x = (viz === "heatmap" ? times[0]?.field : null) || parents[0]?.field || dims[0]?.field || "";
      if (!color || color === x || kindOf(color) === "measure") color = dims.find((d) => d.field !== x)?.field || "";
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
    } else {
      if (!x || kindOf(x) === "measure") x = dims[0]?.field || times[0]?.field || geos[0]?.field || "";
      if (kindOf(y) !== "measure") y = measures[0]?.field || "";
    }

    return { x, y, color, size, layer2 };
  }

  function validateDrop(fieldMeta, slot, viz) {
    if (!fieldMeta) return { ok: false, reason: "Unknown field." };
    const k = fieldMeta.kind;
    if (slot === "layer2") {
      if (k !== "measure") {
        return {
          ok: false,
          reason: `Layer 2 overlays a numeric measure; "${fieldMeta.label}" is ${k}.`,
          fixSlot: "color",
          fixLabel: `Bind "${fieldMeta.label}" to Color instead`,
        };
      }
      return { ok: true };
    }
    if (slot === "size") {
      if (k !== "measure") {
        return {
          ok: false,
          reason: `Size requires a measure; "${fieldMeta.label}" is ${k}.`,
          fixSlot: "color",
          fixLabel: `Bind "${fieldMeta.label}" to Color instead`,
        };
      }
      return { ok: true };
    }
    if (slot === "y") {
      if (k !== "measure") {
        return {
          ok: false,
          reason: `Y / Rows expects a measure; "${fieldMeta.label}" is ${k}.`,
          fixSlot: "x",
          fixLabel: `Bind "${fieldMeta.label}" to X / Columns instead`,
        };
      }
      return { ok: true };
    }
    if (slot === "x" && viz === "geo_hex" && k !== "geo") {
      return {
        ok: false,
        reason: `Geo Hex Cartogram expects a geo code on X; "${fieldMeta.label}" is ${k}.`,
        fixSlot: "color",
        fixLabel: `Bind "${fieldMeta.label}" to Color instead`,
      };
    }
    return { ok: true };
  }

  function switchDatasetState(prevState, newDatasetId, catalog) {
    const dsMeta = catalog.datasets.find((d) => d.dataset === newDatasetId) || catalog.datasets[0];
    const fields = catalog.fields.filter((f) => f.dataset === dsMeta.dataset);
    const { fitting } = computeFittingViz(fields, catalog.viz_types);
    const preferred = fitting.some((v) => v.viz === dsMeta.default_viz)
      ? dsMeta.default_viz
      : (fitting[0]?.viz || "bar");
    const bindings = defaultBindingsForViz(preferred, fields, dsMeta);
    return {
      ...prevState,
      dataset: dsMeta.dataset,
      viz: preferred,
      bindings,
      filters: {}, // Clear stale dataset filters cleanly
      activeHighlight: null,
      searchQuery: "",
      kindFilter: "all",
    };
  }

  function rescueThemeState(prevState) {
    // Strictly preserves dataset, viz, bindings (incl. layer2), filters, agg, sortDir!
    return {
      ...prevState,
      theme: "paper_studio",
      uxMode: "atelier_rail",
      reducedMotion: false,
    };
  }

  function luminance(hex) {
    const c = String(hex || "#000000").replace("#", "");
    if (c.length !== 6) return 0;
    const rgb = [0, 2, 4].map((i) => {
      const v = parseInt(c.slice(i, i + 2), 16) / 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
  }

  function contrastRatio(hexA, hexB) {
    const l1 = luminance(hexA), l2 = luminance(hexB);
    const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  // Export pure API for Node unit tests
  const PureAPI = {
    parseCSV, countKinds, computeFittingViz, defaultBindingsForViz,
    validateDrop, switchDatasetState, rescueThemeState, contrastRatio,
  };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = PureAPI;
    return;
  }

  // -------------------------------------------------------------------------
  // Browser Runtime Controller
  // -------------------------------------------------------------------------
  const BUNDLE = global.DERPY_SUITE_BUNDLE;
  if (!BUNDLE) {
    console.error("DERPY_SUITE_BUNDLE missing. Run build_suite.py first.");
    return;
  }

  const catalog = {
    datasets: [...BUNDLE.datasets],
    fields: [...BUNDLE.fields],
    viz_types: [...BUNDLE.viz_types],
    ux_modes: [...BUNDLE.ux_modes],
    themes: [...BUNDLE.themes],
    gallery: [...BUNDLE.gallery],
    audio: [...BUNDLE.audio],
    data: { ...BUNDLE.data },
  };

  // Parse URL params (?view=gallery&ux=kinetic_deck&theme=fever_dream&dataset=wide_telemetry_320)
  const params = new URLSearchParams(global.location.search);
  const initialView = global.DERPY_DEFAULT_VIEW || params.get("view") || "suite";
  const initialUx = params.get("ux") || "atelier_rail";
  const initialTheme = params.get("theme") || (initialUx === "kinetic_deck" ? "phosphor_arcade" : "paper_studio");
  const initialDs = params.get("dataset") || catalog.datasets[0].dataset;

  let state = switchDatasetState({
    view: initialView, // suite | constellation | gallery
    uxMode: catalog.ux_modes.some((u) => u.mode === initialUx) ? initialUx : "atelier_rail",
    theme: catalog.themes.some((t) => t.theme === initialTheme) ? initialTheme : "paper_studio",
    agg: "sum",
    sortDir: "desc",
    drawerTab: ["data", "shelves", "filters", "info"].includes(params.get("drawer")) ? params.get("drawer") : "data",
    drawerOpen: ["data", "shelves", "filters", "info"].includes(params.get("drawer")),
    drawerPinned: params.get("pinDrawer") === "true",
    anchorPinned: params.get("anchor") === "open",
    flowWires: params.get("wires") ? params.get("wires") === "true" : initialUx === "kinetic_deck",
    muted: localStorage.getItem("derpy_suite_muted") === "true",
    reducedMotion: localStorage.getItem("derpy_suite_rm") === "true",
    pinnedFields: ["paid_amount", "target_amount", "generation_twh", "described_species_k"],
    collapsedGroups: {},
    galleryCategory: "All",
    galleryDataset: "All",
    galleryQuery: "",
    galleryPreviewUx: "atelier_rail",
  }, initialDs, catalog);

  if (params.get("viz")) {
    const f = catalog.fields.filter((x) => x.dataset === state.dataset);
    const fit = computeFittingViz(f, catalog.viz_types).fitting;
    if (fit.some((v) => v.viz === params.get("viz"))) {
      state.viz = params.get("viz");
      state.bindings = defaultBindingsForViz(state.viz, f, getDs());
    }
  }

  const undoStack = [];
  const redoStack = [];
  let draggedField = null;
  let draggedFromSlot = null;
  let audioCtx = null;

  function getDs() {
    return catalog.datasets.find((d) => d.dataset === state.dataset) || catalog.datasets[0];
  }
  function getFields(dsId) {
    return catalog.fields.filter((f) => f.dataset === (dsId || state.dataset));
  }
  function getRows(dsId) {
    return catalog.data[dsId || state.dataset] || [];
  }
  function getTheme(themeId) {
    return catalog.themes.find((t) => t.theme === (themeId || state.theme)) || catalog.themes[0];
  }
  function getFilteredRows() {
    const rows = getRows();
    const activeEntries = Object.entries(state.filters).filter(([, vals]) => vals && vals.length);
    if (!activeEntries.length) return rows;
    return rows.filter((r) => activeEntries.every(([field, allowed]) => allowed.includes(String(r[field]))));
  }

  function snapshot() {
    return JSON.parse(JSON.stringify({
      dataset: state.dataset,
      viz: state.viz,
      bindings: state.bindings,
      filters: state.filters,
      agg: state.agg,
      sortDir: state.sortDir,
      uxMode: state.uxMode,
      theme: state.theme,
      view: state.view,
    }));
  }

  function pushUndo() {
    undoStack.push(snapshot());
    if (undoStack.length > 40) undoStack.shift();
    redoStack.length = 0;
  }

  function doUndo() {
    if (!undoStack.length) return setStatus("Nothing to undo.");
    redoStack.push(snapshot());
    Object.assign(state, undoStack.pop());
    playCue("undo");
    setStatus("Undid last step.");
    renderAll();
  }

  function doRedo() {
    if (!redoStack.length) return setStatus("Nothing to redo.");
    undoStack.push(snapshot());
    Object.assign(state, redoStack.pop());
    playCue("drop_snap");
    setStatus("Redid step.");
    renderAll();
  }

  // -------------------------------------------------------------------------
  // Procedural Web Audio Foley (driven by rows/audio.csv, remembered mute)
  // -------------------------------------------------------------------------
  function playCue(cueName) {
    if (state.muted || state.reducedMotion) return;
    const row = catalog.audio.find((a) => a.cue === cueName);
    if (!row) return;
    try {
      const AC = global.AudioContext || global.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = row.wave || "sine";
      osc.frequency.setValueAtTime(Number(row.freq_hz) || 440, now);
      osc.frequency.exponentialRampToValueAtTime(Math.max(40, Number(row.freq_end_hz) || 440), now + (Number(row.duration_ms) || 70) / 1000);
      gain.gain.setValueAtTime(Number(row.gain) || 0.04, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + (Number(row.duration_ms) || 70) / 1000);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now);
      osc.stop(now + (Number(row.duration_ms) || 70) / 1000 + 0.01);
    } catch (_) { /* silent in headless without audio device */ }
  }

  function setStatus(text, fixAction) {
    const elMsg = document.getElementById("status-msg");
    if (!elMsg) return;
    elMsg.innerHTML = "";
    const span = document.createElement("span");
    span.textContent = text;
    elMsg.appendChild(span);
    if (fixAction) {
      const btn = document.createElement("button");
      btn.className = "btn-secondary";
      btn.style.marginLeft = "8px";
      btn.style.padding = "1px 8px";
      btn.style.minHeight = "22px";
      btn.textContent = fixAction.label;
      btn.addEventListener("click", fixAction.run);
      elMsg.appendChild(btn);
    }
  }

  // -------------------------------------------------------------------------
  // Apply Theme + UX Mode + Contrast Audit
  // -------------------------------------------------------------------------
  function applyThemeAndMode() {
    const t = getTheme();
    const root = document.documentElement.style;
    root.setProperty("--bg", t.bg);
    root.setProperty("--surface", t.surface);
    root.setProperty("--surface-alt", t.surface_alt);
    root.setProperty("--border", t.border);
    root.setProperty("--ink", t.ink);
    root.setProperty("--ink-muted", t.ink_muted);
    root.setProperty("--accent", t.accent);
    root.setProperty("--accent-2", t.accent_2);
    root.setProperty("--good", t.good);
    root.setProperty("--warn", t.warn);
    root.setProperty("--bad", t.bad);

    document.body.dataset.ux = state.uxMode;
    document.body.dataset.theme = t.theme;
    document.body.dataset.wildTheme = t.is_wild === "true" ? "true" : "false";
    document.body.dataset.reducedMotion = state.reducedMotion ? "true" : "false";
    document.body.classList.toggle("anchor-pinned", state.anchorPinned);
    document.body.classList.toggle("drawer-pinned", state.drawerPinned && state.drawerOpen && state.uxMode === "atelier_rail");
    document.body.classList.toggle("show-flow-wires", state.flowWires && state.view === "suite");

    const shell = document.getElementById("top-anchor-shell");
    if (shell) shell.classList.toggle("pinned", state.anchorPinned);

    // Live contrast ratio readout in the theme-immune Top Anchor
    const ratio = contrastRatio(t.ink, t.surface);
    const pill = document.getElementById("anchor-contrast-pill");
    if (pill) {
      const grade = ratio >= 7 ? "AAA" : ratio >= 4.5 ? "AA" : "LOW";
      pill.textContent = `Contrast ${ratio.toFixed(1)}:1 (${grade})`;
      pill.title = t.contrast_note;
    }
    const rescueBtn = document.getElementById("anchor-rescue-btn");
    if (rescueBtn) {
      rescueBtn.style.display = t.is_wild === "true" ? "inline-flex" : "none";
    }
    const bar = document.getElementById("top-anchor-bar");
    if (bar) {
      requestAnimationFrame(() => {
        const h = bar.offsetHeight || 48;
        document.documentElement.style.setProperty("--anchor-h", `${h}px`);
      });
    }
  }

  // -------------------------------------------------------------------------
  // Tooltip & Context Menu
  // -------------------------------------------------------------------------
  const tooltipEl = document.getElementById("chart-tooltip");
  function showTooltip(e, payload) {
    if (!tooltipEl || !payload) return;
    let html = `<div class="tt-title">${escapeHtml(payload.title || "")}</div>`;
    for (const [k, v] of payload.rows || []) {
      html += `<div class="tt-row"><span>${escapeHtml(k)}</span><strong>${escapeHtml(v)}</strong></div>`;
    }
    if (payload.about) {
      html += `<div class="tt-about">${escapeHtml(payload.about)}</div>`;
    }
    tooltipEl.innerHTML = html;
    tooltipEl.classList.add("visible");
    const tx = Math.min(global.innerWidth - 295, e.clientX + 14);
    const ty = Math.min(global.innerHeight - 140, e.clientY + 14);
    tooltipEl.style.left = Math.max(8, tx) + "px";
    tooltipEl.style.top = Math.max(8, ty) + "px";
  }

  function hideTooltip() {
    if (tooltipEl) tooltipEl.classList.remove("visible");
  }

  const ctxMenu = document.getElementById("context-menu");
  function closeContextMenu() {
    if (ctxMenu) ctxMenu.classList.remove("open");
  }

  function openFieldContextMenu(x, y, fieldMeta, fromSlot) {
    if (!ctxMenu) return;
    const isPinned = state.pinnedFields.includes(fieldMeta.field);
    const items = [
      { label: "Bind to X / Columns", key: "X", run: () => assignField("x", fieldMeta.field) },
      { label: "Bind to Y / Rows", key: "Y", run: () => assignField("y", fieldMeta.field) },
      { label: "Bind to Color / Legend", key: "C", run: () => assignField("color", fieldMeta.field) },
      { label: "Bind to Size", key: "S", run: () => assignField("size", fieldMeta.field) },
      { label: "Overlay as Layer 2", key: "L2", run: () => assignField("layer2", fieldMeta.field) },
      { label: "Filter by this field", key: "F", run: () => openFilterForField(fieldMeta.field) },
      { sep: true },
      { label: isPinned ? "Unpin from Hotbar" : "Pin to Hotbar", key: "★", run: () => togglePin(fieldMeta.field) },
    ];
    if (fromSlot) {
      items.push({ sep: true }, { label: `Remove from ${fromSlot.toUpperCase()}`, key: "Del", run: () => unassignSlot(fromSlot) });
    }
    ctxMenu.innerHTML = "";
    items.forEach((it) => {
      if (it.sep) {
        const d = document.createElement("div");
        d.className = "ctx-sep";
        ctxMenu.appendChild(d);
      } else {
        const b = document.createElement("button");
        b.className = "ctx-item";
        b.innerHTML = `<span>${escapeHtml(it.label)}</span><small>${escapeHtml(it.key)}</small>`;
        b.addEventListener("click", () => { closeContextMenu(); it.run(); });
        ctxMenu.appendChild(b);
      }
    });
    ctxMenu.style.left = Math.min(global.innerWidth - 210, x) + "px";
    ctxMenu.style.top = Math.min(global.innerHeight - 280, y) + "px";
    ctxMenu.classList.add("open");
    const first = ctxMenu.querySelector("button");
    if (first) first.focus();
  }

  function escapeHtml(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // -------------------------------------------------------------------------
  // Authoring Actions (Bind, Unbind, Filter, Dataset Switch, Rescue)
  // -------------------------------------------------------------------------
  function assignField(slot, fieldName) {
    const fields = getFields();
    const meta = fields.find((f) => f.field === fieldName);
    if (!meta) return;
    if (slot === "filter") {
      openFilterForField(fieldName);
      return;
    }
    const check = validateDrop(meta, slot, state.viz);
    if (!check.ok) {
      playCue("drop_refuse");
      setStatus(check.reason, check.fixSlot ? {
        label: check.fixLabel,
        run: () => assignField(check.fixSlot, fieldName),
      } : null);
      return;
    }
    pushUndo();
    state.bindings = { ...state.bindings, [slot]: fieldName };
    if (slot === "layer2" && !["bar", "lollipop", "line", "dual_combo", "waterfall"].includes(state.viz)) {
      const fit = computeFittingViz(fields, catalog.viz_types).fitting;
      if (fit.some((v) => v.viz === "dual_combo")) state.viz = "dual_combo";
    }
    playCue("drop_snap");
    setStatus(`Bound "${meta.label}" → ${slot.toUpperCase()}.`);
    renderAll();
  }

  function smartBindField(fieldName) {
    const meta = getFields().find((f) => f.field === fieldName);
    if (!meta) return;
    if (meta.kind === "measure") {
      if (!state.bindings.y || state.bindings.y === fieldName) assignField("y", fieldName);
      else if (!state.bindings.layer2) assignField("layer2", fieldName);
      else assignField("y", fieldName);
    } else if (meta.kind === "time" || meta.kind === "geo" || meta.kind === "parent") {
      assignField("x", fieldName);
    } else {
      if (!state.bindings.x) assignField("x", fieldName);
      else assignField("color", fieldName);
    }
  }

  function unassignSlot(slot) {
    if (!state.bindings[slot]) return;
    pushUndo();
    state.bindings = { ...state.bindings, [slot]: "" };
    playCue("undo");
    setStatus(`Cleared ${slot.toUpperCase()} shelf.`);
    renderAll();
  }

  function toggleMarkFilter(field, val) {
    pushUndo();
    const cur = state.filters[field] || [];
    const sVal = String(val);
    if (cur.length === 1 && cur[0] === sVal) {
      const next = { ...state.filters };
      delete next[field];
      state.filters = next;
      state.activeHighlight = null;
      setStatus(`Cleared filter on ${field}.`);
    } else {
      state.filters = { ...state.filters, [field]: [sVal] };
      state.activeHighlight = sVal;
      setStatus(`Filtered ${field} = "${sVal}" (click mark again or chip to clear).`);
    }
    playCue("filter");
    renderAll();
  }

  function openFilterForField(fieldName) {
    const rows = getRows();
    const vals = [...new Set(rows.map((r) => String(r[fieldName])))].slice(0, 12);
    if (!state.filters[fieldName] && vals.length) {
      pushUndo();
      state.filters = { ...state.filters, [fieldName]: vals.slice(0, Math.min(2, vals.length)) };
    }
    state.drawerTab = "filters";
    state.drawerOpen = true;
    playCue("filter");
    setStatus(`Opened Filters for "${fieldName}".`);
    renderAll();
  }

  function togglePin(fieldName) {
    if (state.pinnedFields.includes(fieldName)) {
      state.pinnedFields = state.pinnedFields.filter((f) => f !== fieldName);
    } else {
      state.pinnedFields = [fieldName, ...state.pinnedFields].slice(0, 8);
    }
    playCue("hover");
    renderFieldDrawer();
  }

  function switchDataset(dsId) {
    if (dsId === state.dataset) return;
    pushUndo();
    state = switchDatasetState(state, dsId, catalog);
    const ds = getDs();
    const { fitting } = computeFittingViz(getFields(), catalog.viz_types);
    playCue("view_switch");
    setStatus(`Loaded "${ds.title}" (${ds.rows_count} rows, ${ds.fields_count} fields) · ${fitting.length} fitting charts ready.`);
    renderAll();
  }

  function switchViz(vizId) {
    if (vizId === state.viz) return;
    pushUndo();
    state.viz = vizId;
    state.bindings = defaultBindingsForViz(vizId, getFields(), getDs());
    playCue("view_switch");
    const vt = catalog.viz_types.find((v) => v.viz === vizId);
    setStatus(`Switched visualization → ${vt?.label || vizId}.`);
    renderAll();
  }

  function rescueCleanUX() {
    pushUndo();
    state = rescueThemeState(state);
    playCue("rescue");
    setStatus("Clean UX restored (Paper Studio + Atelier Rail) — dataset, bindings, filters & Layer 2 preserved!");
    renderAll();
  }

  function openGalleryCardInSuite(card) {
    pushUndo();
    state.dataset = card.dataset;
    state.viz = card.viz;
    state.bindings = { x: card.x || "", y: card.y || "", color: card.color || "", size: card.size || "", layer2: card.layer2 || "" };
    state.filters = {};
    state.uxMode = card.ux_mode || state.uxMode;
    state.theme = card.theme || state.theme;
    state.flowWires = state.uxMode === "kinetic_deck";
    state.view = "suite";
    playCue("view_switch");
    setStatus(`Opened gallery story "${card.title}" in live Suite (${state.uxMode} · ${state.theme}).`);
    renderAll();
  }

  // -------------------------------------------------------------------------
  // Render Top Anchor Controls
  // -------------------------------------------------------------------------
  function renderTopAnchor() {
    // View tabs
    document.querySelectorAll("[data-view-btn]").forEach((b) => {
      const active = b.dataset.viewBtn === state.view;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", active ? "true" : "false");
    });

    // Dataset selector
    const dsSel = document.getElementById("anchor-dataset-select");
    if (dsSel) {
      dsSel.innerHTML = catalog.datasets.map((d) =>
        `<option value="${escapeHtml(d.dataset)}"${d.dataset === state.dataset ? " selected" : ""}>${escapeHtml(d.title)} (${d.fields_count}f)</option>`
      ).join("");
    }

    // UX Mode selector buttons
    document.querySelectorAll("[data-ux-btn]").forEach((b) => {
      const active = b.dataset.uxBtn === state.uxMode;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", active ? "true" : "false");
    });

    // Theme selector
    const thSel = document.getElementById("anchor-theme-select");
    if (thSel) {
      thSel.innerHTML = catalog.themes.map((t) =>
        `<option value="${escapeHtml(t.theme)}"${t.theme === state.theme ? " selected" : ""}>${escapeHtml(t.label)}</option>`
      ).join("");
    }

    // Toggles
    const setToggle = (id, on) => {
      const el = document.getElementById(id);
      if (el) { el.classList.toggle("active", !!on); el.setAttribute("aria-pressed", on ? "true" : "false"); }
    };
    setToggle("anchor-pin-btn", state.anchorPinned);
    setToggle("anchor-wires-btn", state.flowWires);
    setToggle("anchor-sound-btn", !state.muted);
    setToggle("anchor-motion-btn", state.reducedMotion);

    const soundBtn = document.getElementById("anchor-sound-btn");
    if (soundBtn) soundBtn.textContent = state.muted ? "🔇 Muted" : "🔊 Sound";

    const peekText = document.getElementById("peek-status-text");
    if (peekText) {
      const t = getTheme();
      peekText.textContent = t.is_wild === "true"
        ? "Anchor · Wild Theme Active (Hover or Alt+M · Alt+Shift+R Rescue)"
        : `Studio Anchor · ${getDs().title} · Hover or Alt+M`;
    }
  }

  // -------------------------------------------------------------------------
  // Render Suite View (Viz Stage, Fitting Strip, Right Drawers, Kinetic HUD)
  // -------------------------------------------------------------------------
  function renderSuite() {
    const ds = getDs();
    const fields = getFields();
    const filteredRows = getFilteredRows();
    const theme = getTheme();
    const palette = theme.palette.split("|");
    const { fitting, unfitting } = computeFittingViz(fields, catalog.viz_types);
    const activeVt = catalog.viz_types.find((v) => v.viz === state.viz) || fitting[0];

    // Header
    document.getElementById("viz-dataset-kicker").textContent = `${ds.category} · ${ds.synthetic === "true" ? "Synthetic Showcase" : "Real Data"}`;
    document.getElementById("viz-title").textContent = `${ds.title} — ${activeVt?.label || state.viz}`;

    // Meta chips (active filters, Layer 2 status, row count, agg)
    const metaEl = document.getElementById("viz-meta-pills");
    metaEl.innerHTML = "";
    const rowChip = document.createElement("button");
    rowChip.className = "meta-chip";
    rowChip.textContent = `${filteredRows.length} / ${getRows().length} rows · ${state.agg.toUpperCase()}`;
    rowChip.title = "Click to cycle aggregation (SUM → AVG → MEDIAN → MAX → COUNT)";
    rowChip.addEventListener("click", () => {
      const order = ["sum", "avg", "median", "max", "count"];
      pushUndo();
      state.agg = order[(order.indexOf(state.agg) + 1) % order.length];
      playCue("hover");
      setStatus(`Aggregation changed to ${state.agg.toUpperCase()}.`);
      renderAll();
    });
    metaEl.appendChild(rowChip);

    if (state.bindings.layer2) {
      const l2f = fields.find((f) => f.field === state.bindings.layer2);
      const l2Chip = document.createElement("button");
      l2Chip.className = "meta-chip layer2-active";
      l2Chip.textContent = `Layer 2: ${l2f?.label || state.bindings.layer2} ×`;
      l2Chip.title = "Click to remove Layer 2 overlay";
      l2Chip.addEventListener("click", () => unassignSlot("layer2"));
      metaEl.appendChild(l2Chip);
    }

    for (const [f, vals] of Object.entries(state.filters)) {
      if (!vals || !vals.length) continue;
      const fc = document.createElement("button");
      fc.className = "meta-chip active-filter";
      fc.textContent = `${f}: ${vals.join(", ")} ×`;
      fc.title = "Click to clear this filter";
      fc.addEventListener("click", () => {
        pushUndo();
        const next = { ...state.filters };
        delete next[f];
        state.filters = next;
        state.activeHighlight = null;
        playCue("filter");
        setStatus(`Cleared filter on ${f}.`);
        renderAll();
      });
      metaEl.appendChild(fc);
    }

    // Main SVG visualization
    const svgHost = document.getElementById("viz-svg-host");
    global.DERPYCharts.renderChart(svgHost, {
      viz: state.viz,
      rows: filteredRows,
      bindings: state.bindings,
      fields,
      palette,
      agg: state.agg,
      sortDir: state.sortDir,
      compact: false,
      activeHighlight: state.activeHighlight,
      ariaLabel: `${ds.title} as ${activeVt?.label || state.viz}`,
      onHover: showTooltip,
      onLeave: hideTooltip,
      onClick: toggleMarkFilter,
    });

    // Fitting viz quick-strip
    const strip = document.getElementById("fitting-viz-strip");
    strip.innerHTML = `<span class="fitting-label">${fitting.length} Fitting Views:</span>`;
    fitting.forEach((vt) => {
      const btn = document.createElement("button");
      btn.className = "viz-pill-btn" + (vt.viz === state.viz ? " active" : "");
      btn.innerHTML = `<span>${escapeHtml(vt.icon)}</span><span>${escapeHtml(vt.label)}</span>`;
      btn.title = `${vt.summary} (Requires: ${vt.required_kinds})`;
      btn.addEventListener("click", () => switchViz(vt.viz));
      strip.appendChild(btn);
    });
    const lensBtn = document.createElement("button");
    lensBtn.className = "viz-pill-btn constellation-trigger";
    lensBtn.textContent = `✦ Constellation Lens (All ${fitting.length})`;
    lensBtn.title = "See every fitting visualization for this dataset simultaneously with linked hover";
    lensBtn.addEventListener("click", () => { state.view = "constellation"; playCue("view_switch"); renderAll(); });
    strip.appendChild(lensBtn);

    // Drawer & Rail badges
    const filterCount = Object.values(state.filters).filter((v) => v && v.length).length;
    const fBadge = document.getElementById("rail-filter-badge");
    if (fBadge) { fBadge.textContent = String(filterCount); fBadge.style.display = filterCount ? "block" : "none"; }

    const drawerEl = document.getElementById("right-drawer");
    drawerEl.classList.toggle("open", state.drawerOpen);
    document.querySelectorAll(".rail-btn[data-drawer-tab]").forEach((b) => {
      b.classList.toggle("active", state.drawerOpen && b.dataset.drawerTab === state.drawerTab);
    });
    document.querySelectorAll(".drawer-section").forEach((s) => {
      s.classList.toggle("active", s.dataset.section === state.drawerTab);
    });
    const titles = {
      data: `Data Fields (${fields.length})`,
      shelves: "Encodings & Layer 2",
      filters: `Filters (${filterCount})`,
      info: `Source Provenance & Swap (${fitting.length}/${catalog.viz_types.length} fit)`,
    };
    document.getElementById("drawer-title-text").textContent = titles[state.drawerTab] || "Tools";
    const pinBtn = document.getElementById("drawer-pin-btn");
    if (pinBtn) pinBtn.setAttribute("aria-pressed", state.drawerPinned ? "true" : "false");

    renderFieldDrawer();
    renderShelvesDrawer();
    renderFiltersDrawer();
    renderInfoDrawer(fitting, unfitting);
    renderKineticHud();
    requestAnimationFrame(drawFlowWires);
  }

  function makeFieldPill(f, fromSlot) {
    const pill = document.createElement("div");
    pill.className = "field-pill";
    pill.dataset.kind = f.kind;
    pill.dataset.field = f.field;
    pill.draggable = true;
    pill.tabIndex = 0;
    pill.title = `${f.label} (${f.kind}${f.unit ? ", " + f.unit : ""}) — ${f.about}\nDrag onto shelf or canvas · Double-click to bind · Right-click / Shift+F10 for menu`;
    const isPinned = state.pinnedFields.includes(f.field);
    pill.innerHTML = `
      <div class="field-pill-main">
        <span class="field-kind-tag">${escapeHtml(f.kind.slice(0, 3))}</span>
        <span class="field-pill-name">${escapeHtml(f.label)}</span>
        ${f.unit ? `<span class="field-pill-unit">${escapeHtml(f.unit)}</span>` : ""}
      </div>
      <div class="field-pill-actions">
        <button type="button" class="pill-mini-btn" data-pin-btn title="${isPinned ? "Unpin" : "Pin to Hotbar"}">${isPinned ? "★" : "☆"}</button>
        <button type="button" class="pill-mini-btn" data-menu-btn title="Field menu (Shift+F10)">⋯</button>
      </div>
    `;
    pill.addEventListener("dragstart", (e) => {
      draggedField = f.field;
      draggedFromSlot = fromSlot || null;
      document.body.classList.add("is-dragging");
      e.dataTransfer.setData("text/plain", f.field);
      e.dataTransfer.effectAllowed = "copyMove";
      playCue("drag_start");
      requestAnimationFrame(drawFlowWires);
    });
    pill.addEventListener("dragend", () => {
      draggedField = null;
      draggedFromSlot = null;
      document.body.classList.remove("is-dragging");
      document.querySelectorAll(".drag-over, .refuse").forEach((n) => n.classList.remove("drag-over", "refuse"));
      requestAnimationFrame(drawFlowWires);
    });
    pill.addEventListener("dblclick", () => smartBindField(f.field));
    pill.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      openFieldContextMenu(e.clientX, e.clientY, f, fromSlot);
    });
    pill.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); smartBindField(f.field); }
      else if ((e.shiftKey && e.key === "F10") || e.key === "ContextMenu") {
        e.preventDefault();
        const r = pill.getBoundingClientRect();
        openFieldContextMenu(r.left, r.bottom + 4, f, fromSlot);
      }
    });
    pill.querySelector("[data-pin-btn]").addEventListener("click", (e) => { e.stopPropagation(); togglePin(f.field); });
    pill.querySelector("[data-menu-btn]").addEventListener("click", (e) => {
      e.stopPropagation();
      const r = e.currentTarget.getBoundingClientRect();
      openFieldContextMenu(r.left - 160, r.bottom + 4, f, fromSlot);
    });
    return pill;
  }

  function renderFieldDrawer() {
    const fields = getFields();
    const listHost = document.getElementById("field-groups-host");
    const hotbarHost = document.getElementById("field-hotbar-host");
    const q = (state.searchQuery || "").trim().toLowerCase();

    // Update kind filter chips
    document.querySelectorAll(".kind-chip[data-kind-filter]").forEach((c) => {
      c.classList.toggle("active", c.dataset.kindFilter === state.kindFilter);
    });

    // Hotbar (Factorio / Diablo style pinned favorites)
    const pinnedInDs = fields.filter((f) => state.pinnedFields.includes(f.field));
    hotbarHost.innerHTML = "";
    if (pinnedInDs.length) {
      hotbarHost.style.display = "flex";
      hotbarHost.innerHTML = `<div class="hotbar-title"><span>★ Pinned Hotbar</span><span>${pinnedInDs.length}</span></div>`;
      pinnedInDs.forEach((f) => hotbarHost.appendChild(makeFieldPill(f)));
    } else {
      hotbarHost.style.display = "none";
    }

    // Filter fields by search + kind
    const matched = fields.filter((f) => {
      if (state.kindFilter !== "all" && f.kind !== state.kindFilter) return false;
      if (!q) return true;
      return f.label.toLowerCase().includes(q) || f.field.toLowerCase().includes(q) || f.about.toLowerCase().includes(q);
    });

    // Group by layer prefix in `about` (before "·") or by kind
    const groups = new Map();
    for (const f of matched) {
      const layerPart = f.about.includes("·") ? f.about.split("·")[0].trim() : `${f.kind.toUpperCase()} Fields`;
      if (!groups.has(layerPart)) groups.set(layerPart, []);
      groups.get(layerPart).push(f);
    }

    listHost.innerHTML = "";
    const countLabel = document.getElementById("field-match-count");
    if (countLabel) countLabel.textContent = `${matched.length} of ${fields.length} fields`;

    if (!matched.length) {
      listHost.innerHTML = `<div class="shelf-empty-hint">No fields match "${escapeHtml(q)}".</div>`;
      return;
    }

    for (const [gName, gFields] of groups.entries()) {
      const wrap = document.createElement("div");
      const collapsed = !!state.collapsedGroups[gName] && !q;
      wrap.className = "field-group" + (collapsed ? " collapsed" : "");
      const head = document.createElement("button");
      head.type = "button";
      head.className = "field-group-head";
      head.innerHTML = `<span>${collapsed ? "▸" : "▾"} ${escapeHtml(gName)}</span><span>${gFields.length}</span>`;
      head.addEventListener("click", () => {
        state.collapsedGroups[gName] = !state.collapsedGroups[gName];
        renderFieldDrawer();
      });
      const body = document.createElement("div");
      body.className = "field-group-list";
      // Render up to 60 per group immediately (virtual-like cap with show-all button for instant <10ms typing on 320 fields!)
      const cap = q ? 80 : 35;
      gFields.slice(0, cap).forEach((f) => body.appendChild(makeFieldPill(f)));
      if (gFields.length > cap) {
        const more = document.createElement("button");
        more.type = "button";
        more.className = "btn-secondary";
        more.textContent = `Show all ${gFields.length} fields in ${gName}…`;
        more.addEventListener("click", () => {
          more.remove();
          gFields.slice(cap).forEach((f) => body.appendChild(makeFieldPill(f)));
        });
        body.appendChild(more);
      }
      wrap.appendChild(head);
      wrap.appendChild(body);
      listHost.appendChild(wrap);
    }
  }

  function wireDropTarget(el, slot) {
    el.addEventListener("dragover", (e) => {
      e.preventDefault();
      const meta = getFields().find((f) => f.field === draggedField);
      const check = slot === "filter" ? { ok: true } : validateDrop(meta, slot, state.viz);
      el.classList.toggle("drag-over", check.ok);
      el.classList.toggle("refuse", !check.ok);
    });
    el.addEventListener("dragleave", () => {
      el.classList.remove("drag-over", "refuse");
    });
    el.addEventListener("drop", (e) => {
      e.preventDefault();
      el.classList.remove("drag-over", "refuse");
      const fieldName = draggedField || e.dataTransfer.getData("text/plain");
      if (fieldName) assignField(slot, fieldName);
    });
  }

  function renderShelvesDrawer() {
    const host = document.getElementById("shelves-host");
    const fields = getFields();
    const slots = [
      { id: "x", label: "X / Columns", hint: "Drop dimension, time, geo, parent, or measure" },
      { id: "y", label: "Y / Rows (Measure)", hint: "Drop numeric measure" },
      { id: "color", label: "Color / Legend / Flow Target", hint: "Drop category or parent" },
      { id: "size", label: "Size (Bubble Measure)", hint: "Drop measure for scatter size" },
      { id: "layer2", label: "Layer 2 Overlay (Measure)", hint: "Drop second measure for benchmark/combo line" },
    ];
    host.innerHTML = "";
    slots.forEach((sl) => {
      const box = document.createElement("div");
      box.className = "shelf-drop-box";
      box.dataset.shelfSlot = sl.id;
      const boundName = state.bindings[sl.id];
      const meta = boundName ? fields.find((f) => f.field === boundName) : null;
      box.innerHTML = `<div class="shelf-drop-head"><span>${sl.label}</span>${meta ? `<button type="button" class="pill-mini-btn" title="Clear">×</button>` : ""}</div>`;
      if (meta) {
        const chip = document.createElement("div");
        chip.className = "shelf-bound-chip";
        chip.dataset.boundSlot = sl.id;
        chip.innerHTML = `<span>${escapeHtml(meta.label)} <small style="color:var(--ink-muted)">(${meta.kind})</small></span><span>${escapeHtml(meta.unit || "")}</span>`;
        chip.addEventListener("contextmenu", (e) => { e.preventDefault(); openFieldContextMenu(e.clientX, e.clientY, meta, sl.id); });
        box.appendChild(chip);
        box.querySelector(".pill-mini-btn").addEventListener("click", () => unassignSlot(sl.id));
      } else {
        const hint = document.createElement("div");
        hint.className = "shelf-empty-hint";
        hint.textContent = sl.hint;
        box.appendChild(hint);
      }
      wireDropTarget(box, sl.id);
      host.appendChild(box);
    });

    // Aggregation & Sort quick controls
    const ctrl = document.createElement("div");
    ctrl.className = "provenance-card";
    ctrl.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
        <label for="shelf-agg-select"><strong>Aggregation</strong></label>
        <select id="shelf-agg-select" class="anchor-select" style="background:var(--surface);color:var(--ink);border-color:var(--border)">
          ${["sum", "avg", "median", "max", "min", "count"].map((a) => `<option value="${a}"${a === state.agg ? " selected" : ""}>${a.toUpperCase()}</option>`).join("")}
        </select>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
        <label for="shelf-sort-select"><strong>Sort Order</strong></label>
        <select id="shelf-sort-select" class="anchor-select" style="background:var(--surface);color:var(--ink);border-color:var(--border)">
          <option value="desc"${state.sortDir === "desc" ? " selected" : ""}>Descending</option>
          <option value="asc"${state.sortDir === "asc" ? " selected" : ""}>Ascending</option>
          <option value="natural"${state.sortDir === "natural" ? " selected" : ""}>Natural</option>
        </select>
      </div>
    `;
    ctrl.querySelector("#shelf-agg-select").addEventListener("change", (e) => { pushUndo(); state.agg = e.target.value; renderAll(); });
    ctrl.querySelector("#shelf-sort-select").addEventListener("change", (e) => { pushUndo(); state.sortDir = e.target.value; renderAll(); });
    host.appendChild(ctrl);
  }

  function renderFiltersDrawer() {
    const host = document.getElementById("filters-host");
    const fields = getFields().filter((f) => f.kind === "dim" || f.kind === "parent" || f.kind === "time" || f.kind === "geo");
    const rows = getRows();
    host.innerHTML = "";

    const clearBtn = document.createElement("button");
    clearBtn.className = "btn-secondary";
    clearBtn.textContent = "Clear All Active Filters";
    clearBtn.addEventListener("click", () => { pushUndo(); state.filters = {}; state.activeHighlight = null; playCue("filter"); renderAll(); });
    host.appendChild(clearBtn);

    fields.slice(0, 6).forEach((f) => {
      const vals = [...new Set(rows.map((r) => String(r[f.field])))].slice(0, 14);
      const active = state.filters[f.field] || [];
      const card = document.createElement("div");
      card.className = "provenance-card";
      card.innerHTML = `<strong>${escapeHtml(f.label)}</strong><div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px"></div>`;
      const wrap = card.querySelector("div");
      vals.forEach((v) => {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "filter-val-chip" + (active.includes(v) ? " selected" : "");
        chip.textContent = v;
        chip.addEventListener("click", () => {
          pushUndo();
          const cur = new Set(state.filters[f.field] || []);
          if (cur.has(v)) cur.delete(v); else cur.add(v);
          const next = { ...state.filters };
          if (cur.size) next[f.field] = [...cur]; else delete next[f.field];
          state.filters = next;
          playCue("filter");
          setStatus(`Filter updated on ${f.label}.`);
          renderAll();
        });
        wrap.appendChild(chip);
      });
      host.appendChild(card);
    });
  }

  function renderInfoDrawer(fitting, unfitting) {
    const ds = getDs();
    const host = document.getElementById("info-host");
    host.innerHTML = `
      <div class="provenance-card">
        <strong>${escapeHtml(ds.title)}</strong>
        <div>${escapeHtml(ds.description)}</div>
        <div><strong>Provenance:</strong> ${escapeHtml(ds.provenance)}</div>
        <div><strong>Licence:</strong> ${escapeHtml(ds.license)}</div>
        <div><strong>Gallery Inspiration:</strong> ${escapeHtml(ds.inspiration)}</div>
        <div><strong>Contract:</strong> <code>rows/datasets.csv</code> + <code>rows/fields.csv</code> + <code>data/${escapeHtml(ds.dataset)}.csv</code></div>
      </div>
      <div class="provenance-card">
        <strong>Compatibility Engine (${fitting.length} Fit · ${unfitting.length} Skipped)</strong>
        <div style="font-size:11.5px;color:var(--ink-muted)">Computed purely from <code>rows/fields.csv</code> kinds vs <code>rows/viz_types.csv</code>:</div>
        ${unfitting.length ? unfitting.map((u) => `<div style="font-size:11.5px">✕ <strong>${escapeHtml(u.label)}</strong>: ${escapeHtml(u.reason)}</div>`).join("") : `<div style="font-size:11.5px;color:var(--good)">✓ All ${fitting.length} visualizations fit this dataset!</div>`}
      </div>
      <div class="provenance-card">
        <strong>Swap External Contract CSVs</strong>
        <div style="font-size:11.5px;color:var(--ink-muted)">Drop or select another fork's <code>datasets.csv</code>, <code>fields.csv</code>, and <code>data/*.csv</code> files to test live data interchange:</div>
        <input type="file" id="contract-swap-input" multiple accept=".csv" style="font-size:11.5px" />
      </div>
    `;
    host.querySelector("#contract-swap-input").addEventListener("change", handleContractSwapFiles);
  }

  async function handleContractSwapFiles(e) {
    const files = [...(e.target.files || [])];
    if (!files.length) return;
    let newDs = null, newFields = null;
    const newData = {};
    for (const file of files) {
      const txt = await file.text();
      const parsed = parseCSV(txt);
      const lower = file.name.toLowerCase();
      if (lower === "datasets.csv") newDs = parsed;
      else if (lower === "fields.csv") newFields = parsed;
      else if (lower.endsWith(".csv")) newData[file.name.replace(/\.csv$/i, "")] = parsed;
    }
    if (newDs && newFields) {
      let added = 0;
      for (const d of newDs) {
        const id = d.dataset || d.id;
        if (!id || !newData[id]) continue;
        const dFields = newFields.filter((f) => f.dataset === id);
        if (!dFields.length) continue;
        catalog.datasets = catalog.datasets.filter((x) => x.dataset !== id);
        catalog.fields = catalog.fields.filter((x) => x.dataset !== id);
        catalog.datasets.unshift({
          dataset: id,
          title: d.title || d.label || id,
          category: d.category || "Imported Contract",
          rows_count: String(newData[id].length),
          fields_count: String(dFields.length),
          provenance: d.provenance || "Imported via Dataset Row Contract swapper",
          license: d.license || "Custom",
          inspiration: "Cross-fork Contract Swap",
          synthetic: d.synthetic || "true",
          description: d.description || d.about || "Loaded live via datasets.csv + fields.csv + data/<id>.csv.",
          default_viz: d.default_viz || "",
          default_x: d.default_x || "",
          default_y: d.default_y || "",
          default_color: d.default_color || "",
          default_size: d.default_size || "",
          default_layer2: d.default_layer2 || "",
        });
        catalog.fields.push(...dFields);
        catalog.data[id] = newData[id];
        added++;
      }
      if (added) {
        switchDataset(catalog.datasets[0].dataset);
        setStatus(`Imported ${added} external contract dataset(s) and recomputed fitting charts!`);
      } else {
        setStatus("Could not match datasets.csv + fields.csv + data/<id>.csv filenames.");
      }
    } else {
      setStatus("Select datasets.csv, fields.csv, and at least one <id>.csv together.");
    }
  }

  // -------------------------------------------------------------------------
  // Render Kinetic Command Deck Right HUD (UX Mode B — P44 Heavily Varied!)
  // -------------------------------------------------------------------------
  function renderKineticHud() {
    const hud = document.getElementById("kinetic-hud-slots");
    if (!hud) return;
    const fields = getFields();
    const slots = [
      { id: "x", label: "X Axis" },
      { id: "y", label: "Y Measure" },
      { id: "color", label: "Color / Flow" },
      { id: "layer2", label: "Layer 2 ∿" },
    ];
    hud.innerHTML = "";
    slots.forEach((sl) => {
      const bound = state.bindings[sl.id];
      const meta = bound ? fields.find((f) => f.field === bound) : null;
      const box = document.createElement("div");
      box.className = "hud-slot" + (meta ? " filled" : "");
      box.dataset.hudSlot = sl.id;
      box.innerHTML = `
        <div class="hud-slot-label"><span>${sl.label}</span>${meta ? `<button type="button" class="pill-mini-btn" style="width:16px;height:16px;font-size:10px" title="Clear">×</button>` : ""}</div>
        <div style="font-size:11.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${meta ? escapeHtml(meta.label) : '<span style="color:var(--ink-muted);font-weight:400">Drop field…</span>'}</div>
      `;
      if (meta) {
        box.querySelector(".pill-mini-btn").addEventListener("click", (e) => { e.stopPropagation(); unassignSlot(sl.id); });
      }
      wireDropTarget(box, sl.id);
      hud.appendChild(box);
    });

    document.querySelectorAll(".hud-chip-btn[data-hud-drawer]").forEach((b) => {
      b.classList.toggle("active", state.drawerOpen && state.drawerTab === b.dataset.hudDrawer);
    });
  }

  // -------------------------------------------------------------------------
  // Animated SVG Flow Wires (Connecting Right Shelves → Chart Canvas)
  // -------------------------------------------------------------------------
  function drawFlowWires() {
    const svg = document.getElementById("flow-wire-svg");
    if (!svg) return;
    svg.innerHTML = "";
    if ((!state.flowWires && !document.body.classList.contains("is-dragging")) || state.view !== "suite") return;

    const canvas = document.getElementById("viz-canvas-card");
    if (!canvas) return;
    const cb = canvas.getBoundingClientRect();

    const targets = {
      x: [cb.left + cb.width * 0.5, cb.bottom - 54],
      y: [cb.left + 44, cb.top + cb.height * 0.45],
      color: [cb.right - 84, cb.top + 28],
      layer2: [cb.left + cb.width * 0.5, cb.top + 28],
    };

    const selector = state.uxMode === "kinetic_deck" ? ".hud-slot[data-hud-slot]" : ".shelf-drop-box[data-shelf-slot]";
    document.querySelectorAll(selector).forEach((srcEl) => {
      const slot = srcEl.dataset.hudSlot || srcEl.dataset.shelfSlot;
      if (!state.bindings[slot] || !targets[slot]) return;
      const sb = srcEl.getBoundingClientRect();
      if (sb.width === 0 || sb.right > global.innerWidth + 10) return;
      const [tx, ty] = targets[slot];
      const sx = sb.left, sy = sb.top + sb.height / 2;
      const cx = (sx + tx) / 2;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", `M ${sx} ${sy} C ${cx} ${sy}, ${cx} ${ty}, ${tx} ${ty}`);
      path.setAttribute("class", "flow-wire-path" + (slot === "layer2" ? " layer2" : ""));
      svg.appendChild(path);
    });
  }

  // -------------------------------------------------------------------------
  // Render Constellation Lens (Every Fitting Viz Live Simultaneously — U8!)
  // -------------------------------------------------------------------------
  function renderConstellation() {
    const ds = getDs();
    const fields = getFields();
    const rows = getFilteredRows();
    const theme = getTheme();
    const palette = theme.palette.split("|");
    const { fitting } = computeFittingViz(fields, catalog.viz_types);

    document.getElementById("lens-title").textContent = `${ds.title} — All ${fitting.length} Fitting Visualizations`;
    document.getElementById("lens-subtitle").textContent = `${ds.description} Click any card to open it in the interactive Suite, or hover marks for live inspection.`;

    const grid = document.getElementById("lens-grid");
    grid.innerHTML = "";
    fitting.forEach((vt) => {
      const card = document.createElement("article");
      card.className = "lens-card";
      card.tabIndex = 0;
      const b = defaultBindingsForViz(vt.viz, fields, ds);
      card.innerHTML = `
        <div class="lens-card-head">
          <div class="lens-card-title"><span>${escapeHtml(vt.icon)}</span><span>${escapeHtml(vt.label)}</span></div>
          <span class="viz-kicker-badge">${escapeHtml(vt.category)}</span>
        </div>
        <div class="lens-card-svg"></div>
        <div class="lens-card-foot">
          <span>${escapeHtml(vt.inspiration)}</span>
          <strong>Open in Suite →</strong>
        </div>
      `;
      global.DERPYCharts.renderChart(card.querySelector(".lens-card-svg"), {
        viz: vt.viz, rows, bindings: b, fields, palette, agg: state.agg, sortDir: state.sortDir,
        compact: true, onHover: showTooltip, onLeave: hideTooltip,
      });
      const promote = () => {
        pushUndo();
        state.viz = vt.viz;
        state.bindings = b;
        state.view = "suite";
        playCue("view_switch");
        setStatus(`Promoted ${vt.label} from Constellation Lens into Suite.`);
        renderAll();
      };
      card.addEventListener("click", promote);
      card.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); promote(); } });
      grid.appendChild(card);
    });
  }

  // -------------------------------------------------------------------------
  // Render Separate Large Demo Gallery (24 Live Interactive Cards)
  // -------------------------------------------------------------------------
  function renderGallery() {
    const grid = document.getElementById("gallery-grid");
    const q = (state.galleryQuery || "").trim().toLowerCase();
    const cats = ["All", ...new Set(catalog.gallery.map((g) => {
      const vt = catalog.viz_types.find((v) => v.viz === g.viz);
      return vt ? vt.category : "Other";
    }))];

    const catHost = document.getElementById("gallery-cat-chips");
    catHost.innerHTML = "";
    cats.forEach((c) => {
      const b = document.createElement("button");
      b.className = "kind-chip" + (state.galleryCategory === c ? " active" : "");
      b.textContent = c;
      b.addEventListener("click", () => { state.galleryCategory = c; renderGallery(); });
      catHost.appendChild(b);
    });

    const dsFilter = document.getElementById("gallery-dataset-filter");
    if (dsFilter && !dsFilter.options.length) {
      dsFilter.innerHTML = `<option value="All">All 8 Datasets</option>` +
        catalog.datasets.map((d) => `<option value="${escapeHtml(d.dataset)}">${escapeHtml(d.title)}</option>`).join("");
    }
    if (dsFilter) dsFilter.value = state.galleryDataset;

    const filtered = catalog.gallery.filter((g) => {
      const vt = catalog.viz_types.find((v) => v.viz === g.viz);
      if (state.galleryCategory !== "All" && (vt?.category || "Other") !== state.galleryCategory) return false;
      if (state.galleryDataset !== "All" && g.dataset !== state.galleryDataset) return false;
      if (!q) return true;
      return g.title.toLowerCase().includes(q) || g.blurb.toLowerCase().includes(q) || g.inspiration.toLowerCase().includes(q) || g.viz.toLowerCase().includes(q);
    });

    document.getElementById("gallery-count-label").textContent = `Showing ${filtered.length} of ${catalog.gallery.length} live data stories`;

    grid.innerHTML = "";
    filtered.forEach((card) => {
      const ds = catalog.datasets.find((d) => d.dataset === card.dataset);
      const fields = getFields(card.dataset);
      const rows = getRows(card.dataset);
      const th = getTheme(card.theme);
      const art = document.createElement("article");
      art.className = "gallery-card";
      art.innerHTML = `
        <div class="gallery-card-preview" style="background:${th.surface}">
          <span class="gallery-card-badge">${escapeHtml(card.badge)}</span>
          <div class="g-svg-slot" style="width:100%;height:100%"></div>
        </div>
        <div class="gallery-card-body">
          <h3 class="gallery-card-title">${escapeHtml(card.title)}</h3>
          <p class="gallery-card-blurb">${escapeHtml(card.blurb)}</p>
          <div class="gallery-card-meta">
            <span>📊 ${escapeHtml(ds?.title || card.dataset)}</span>
            <span>· ✨ ${escapeHtml(card.inspiration)}</span>
          </div>
          <div class="gallery-card-actions">
            <button type="button" class="btn-primary" data-open-story>Open in Suite (${card.ux_mode === "kinetic_deck" ? "Kinetic" : "Atelier"})</button>
            <button type="button" class="btn-secondary" data-open-alt>Try Paired UX</button>
          </div>
        </div>
      `;
      const yMeta = fields.find((f) => f.field === card.y);
      const cardAgg = yMeta && /%|pts|°F|¢|USD\/MWh|USD\/kg|min|Mya/i.test(yMeta.unit || "") ? "avg" : "sum";
      global.DERPYCharts.renderChart(art.querySelector(".g-svg-slot"), {
        viz: card.viz,
        rows,
        bindings: { x: card.x, y: card.y, color: card.color, size: card.size, layer2: card.layer2 },
        fields,
        palette: th.palette.split("|"),
        agg: cardAgg,
        sortDir: "desc",
        compact: true,
        onHover: showTooltip,
        onLeave: hideTooltip,
      });
      art.querySelector("[data-open-story]").addEventListener("click", () => openGalleryCardInSuite(card));
      art.querySelector("[data-open-alt]").addEventListener("click", () => {
        const altMode = card.ux_mode === "atelier_rail" ? "kinetic_deck" : "atelier_rail";
        const altTheme = altMode === "kinetic_deck" ? "phosphor_arcade" : "paper_studio";
        openGalleryCardInSuite({ ...card, ux_mode: altMode, theme: altTheme });
      });
      grid.appendChild(art);
    });
  }

  // -------------------------------------------------------------------------
  // Master Render & Event Wiring
  // -------------------------------------------------------------------------
  function renderAll() {
    applyThemeAndMode();
    renderTopAnchor();
    document.querySelectorAll(".view-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `${state.view}-view`);
    });
    if (state.view === "suite") renderSuite();
    else if (state.view === "constellation") renderConstellation();
    else if (state.view === "gallery") renderGallery();
  }

  function wireEvents() {
    // Auto-hiding Top Anchor hover & click behavior
    const shell = document.getElementById("top-anchor-shell");
    const hotzone = document.getElementById("top-anchor-hotzone");
    const peek = document.getElementById("top-anchor-peek");
    const bar = document.getElementById("top-anchor-bar");
    let hideTimer = null;

    const openAnchor = () => { clearTimeout(hideTimer); shell.classList.add("open"); };
    const scheduleClose = () => {
      if (state.anchorPinned) return;
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => {
        if (!shell.contains(document.activeElement)) shell.classList.remove("open");
      }, 260);
    };
    [hotzone, peek, bar].forEach((n) => {
      if (!n) return;
      n.addEventListener("mouseenter", openAnchor);
      n.addEventListener("mouseleave", scheduleClose);
    });
    peek?.addEventListener("click", () => {
      shell.classList.toggle("open");
      if (shell.classList.contains("open")) {
        const firstBtn = bar.querySelector("button, select");
        if (firstBtn) firstBtn.focus();
      }
    });

    // Top Anchor controls
    document.querySelectorAll("[data-view-btn]").forEach((b) => {
      b.addEventListener("click", () => {
        state.view = b.dataset.viewBtn;
        playCue("view_switch");
        renderAll();
      });
    });
    document.getElementById("anchor-dataset-select")?.addEventListener("change", (e) => switchDataset(e.target.value));
    document.querySelectorAll("[data-ux-btn]").forEach((b) => {
      b.addEventListener("click", () => {
        pushUndo();
        state.uxMode = b.dataset.uxBtn;
        state.flowWires = state.uxMode === "kinetic_deck";
        playCue("view_switch");
        setStatus(`Switched UX Mode → ${state.uxMode === "atelier_rail" ? "Atelier Rail" : "Kinetic Command Deck"}.`);
        renderAll();
      });
    });
    document.getElementById("anchor-theme-select")?.addEventListener("change", (e) => {
      pushUndo();
      state.theme = e.target.value;
      playCue("view_switch");
      const t = getTheme();
      setStatus(t.is_wild === "true"
        ? "Wild theme active! Hover top edge or press Alt+M / Alt+Shift+R anytime to rescue Clean UX without losing filters or Layer 2."
        : `Theme changed → ${t.label}.`);
      renderAll();
    });
    document.getElementById("anchor-pin-btn")?.addEventListener("click", () => {
      state.anchorPinned = !state.anchorPinned;
      renderAll();
    });
    document.getElementById("anchor-wires-btn")?.addEventListener("click", () => {
      state.flowWires = !state.flowWires;
      renderAll();
    });
    document.getElementById("anchor-sound-btn")?.addEventListener("click", () => {
      state.muted = !state.muted;
      localStorage.setItem("derpy_suite_muted", String(state.muted));
      if (!state.muted) playCue("hover");
      renderAll();
    });
    document.getElementById("anchor-motion-btn")?.addEventListener("click", () => {
      state.reducedMotion = !state.reducedMotion;
      localStorage.setItem("derpy_suite_rm", String(state.reducedMotion));
      renderAll();
    });
    document.getElementById("anchor-rescue-btn")?.addEventListener("click", rescueCleanUX);
    document.getElementById("anchor-undo-btn")?.addEventListener("click", doUndo);

    // Right Atelier Rail buttons
    document.querySelectorAll(".rail-btn[data-drawer-tab]").forEach((b) => {
      b.addEventListener("click", () => {
        const tab = b.dataset.drawerTab;
        if (state.drawerOpen && state.drawerTab === tab) state.drawerOpen = false;
        else { state.drawerTab = tab; state.drawerOpen = true; }
        playCue("hover");
        renderSuite();
      });
    });

    // Kinetic HUD drawer triggers
    document.querySelectorAll(".hud-chip-btn[data-hud-drawer]").forEach((b) => {
      b.addEventListener("click", () => {
        const tab = b.dataset.hudDrawer;
        if (state.drawerOpen && state.drawerTab === tab) state.drawerOpen = false;
        else { state.drawerTab = tab; state.drawerOpen = true; }
        playCue("hover");
        renderSuite();
      });
    });

    document.getElementById("drawer-close-btn")?.addEventListener("click", () => {
      state.drawerOpen = false;
      renderSuite();
    });
    document.getElementById("drawer-pin-btn")?.addEventListener("click", () => {
      state.drawerPinned = !state.drawerPinned;
      applyThemeAndMode();
      renderSuite();
    });

    // Field search & kind chips & collapse-all
    document.getElementById("field-search-input")?.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      renderFieldDrawer();
    });
    document.querySelectorAll(".kind-chip[data-kind-filter]").forEach((c) => {
      c.addEventListener("click", () => {
        state.kindFilter = c.dataset.kindFilter;
        renderFieldDrawer();
      });
    });
    document.getElementById("collapse-all-btn")?.addEventListener("click", () => {
      const groups = new Set(getFields().map((f) => f.about.includes("·") ? f.about.split("·")[0].trim() : `${f.kind.toUpperCase()} Fields`));
      const anyOpen = [...groups].some((g) => !state.collapsedGroups[g]);
      for (const g of groups) state.collapsedGroups[g] = anyOpen;
      renderFieldDrawer();
    });

    // Spatial Canvas Drop Zones (X, Y, Color, Layer 2, Filter)
    document.querySelectorAll(".canvas-drop-zone[data-slot]").forEach((zone) => {
      wireDropTarget(zone, zone.dataset.slot);
    });

    // Gallery search & dataset filter
    document.getElementById("gallery-search-input")?.addEventListener("input", (e) => {
      state.galleryQuery = e.target.value;
      renderGallery();
    });
    document.getElementById("gallery-dataset-filter")?.addEventListener("change", (e) => {
      state.galleryDataset = e.target.value;
      renderGallery();
    });
    document.getElementById("back-to-suite-from-lens")?.addEventListener("click", () => {
      state.view = "suite";
      playCue("view_switch");
      renderAll();
    });
    document.getElementById("back-to-suite-from-gallery")?.addEventListener("click", () => {
      state.view = "suite";
      playCue("view_switch");
      renderAll();
    });

    // Global keyboard shortcuts (U4/U5/A01 + Theme Recovery!)
    document.addEventListener("keydown", (e) => {
      if (e.altKey && e.shiftKey && (e.key === "R" || e.key === "r")) {
        e.preventDefault();
        rescueCleanUX();
        return;
      }
      if (e.altKey && (e.key === "m" || e.key === "M")) {
        e.preventDefault();
        shell.classList.toggle("open");
        if (shell.classList.contains("open")) {
          const focusEl = document.getElementById("anchor-rescue-btn")?.style.display !== "none"
            ? document.getElementById("anchor-rescue-btn")
            : document.getElementById("anchor-dataset-select");
          if (focusEl) focusEl.focus();
        }
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) doRedo(); else doUndo();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
        e.preventDefault();
        doRedo();
        return;
      }
      if (e.key === "Escape") {
        closeContextMenu();
        if (state.drawerOpen && !state.drawerPinned) {
          state.drawerOpen = false;
          renderSuite();
        } else if (shell.classList.contains("open") && !state.anchorPinned) {
          shell.classList.remove("open");
        }
      }
    });

    document.addEventListener("click", (e) => {
      if (ctxMenu && !ctxMenu.contains(e.target)) closeContextMenu();
    });
    global.addEventListener("resize", () => requestAnimationFrame(drawFlowWires));
  }

  // Expose live controller API for tests & debugging
  global.DERPYSuite = {
    ...PureAPI,
    getState: () => ({ ...state }),
    getCatalog: () => catalog,
    switchDataset,
    switchViz,
    assignField,
    unassignSlot,
    toggleMarkFilter,
    rescueCleanUX,
    setView: (v) => { state.view = v; renderAll(); },
    setUxMode: (m) => { state.uxMode = m; state.flowWires = m === "kinetic_deck"; renderAll(); },
    setTheme: (t) => { state.theme = t; renderAll(); },
    openDrawer: (tab) => { state.drawerTab = tab; state.drawerOpen = true; renderSuite(); },
    openAnchor: () => document.getElementById("top-anchor-shell")?.classList.add("open"),
    undo: doUndo,
    redo: doRedo,
  };

  wireEvents();
  renderAll();
  setStatus(`Ready · ${getDs().title} (${computeFittingViz(getFields(), catalog.viz_types).fitting.length} fitting charts) · Hover top edge or press Alt+M for Studio Anchor.`);
})(typeof window !== "undefined" ? window : globalThis);
