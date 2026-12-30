// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Wrecking Ball: the page. The engine (engine.c -> WebAssembly) makes and answers; this file draws the views,
// keeps each tab's cache (rows/tabs.csv) and wires the clicks. Every label, colour, place and rule is a row.
(async function () {
  'use strict';
  const R = window.WRECK_ROWS, $ = s => document.querySelector(s);
  const NSV = 'http://www.w3.org/2000/svg';
  const play = (cue, p) => { try { window.FEEL && FEEL.play(cue, p); } catch (e) { /* sound is optional */ } };
  const calm = () => document.body.classList.contains('calm');
  const fmt = n => Math.round(n).toLocaleString('en-US');
  const money = n => '$' + (Math.abs(n) >= 1e9 ? (n / 1e9).toFixed(2) + 'B' : Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : Math.abs(n) >= 1e4 ? (n / 1e3).toFixed(0) + 'k' : fmt(n));
  const day0 = Date.UTC(2016, 0, 1), dstr = d => new Date(day0 + d * 864e5).toISOString().slice(0, 10);
  const now = () => performance.now();
  function h(tag, attrs, kids) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'on') for (const ev in attrs.on) e.addEventListener(ev, attrs.on[ev]); else e.setAttribute(k, attrs[k]); }
    for (const c of [].concat(kids || [])) if (c != null) e.append(c);
    return e;
  }
  function s(tag, attrs, kids) {
    const e = document.createElementNS(NSV, tag);
    for (const k in attrs || {}) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'on') for (const ev in attrs.on) e.addEventListener(ev, attrs.on[ev]); else e.setAttribute(k, attrs[k]); }
    for (const c of [].concat(kids || [])) if (c != null) e.append(c);
    return e;
  }
  const clear = e => { while (e.firstChild) e.removeChild(e.firstChild); return e; };
  window.WRECK_KIT = { h, s, clear, fmt, play, calm };   // dash.js builds with the same helpers before the engine is up

  // ---------- rows ----------
  const DX = R.dx, ST = R.settings, GR = R.groups, JN = R.journey, CT = R.counties, TABS = R.tabs.filter(t => t.tab !== 'layer');
  const gIdx = Object.fromEntries(GR.map((g, i) => [g.group, i]));
  const names = { first: R.names.filter(r => r.part === 'first').map(r => r.value), model: R.names.filter(r => r.part === 'model').map(r => r.value) };
  const robotName = p => names.first[p % names.first.length] + ' ' + names.model[Math.floor(p / names.first.length) % names.model.length] + '-' + String(p).padStart(5, '0');
  const UX = {}; for (const r of R.ux) (UX[r.variant] = UX[r.variant] || {})[r.key] = r.value.replace(/;/g, ',');

  // ---------- the engine ----------
  const bytes = Uint8Array.from(atob(window.WRECK_WASM), c => c.charCodeAt(0));
  $('#wsize').textContent = Math.round(bytes.length / 1024) + ' KB';
  const W = await WB.boot(bytes, R), E = W.E;
  const ND = W.ND, NS = W.NS, NG = W.NG, NC = W.NC, PPC = W.PPC, NPROV = W.NPROV;
  let C = null, Cbuf = null;   // column views; re-made whenever the engine's memory grows (old views detach)
  const CC = () => { if (Cbuf !== W.mem.buffer) { C = W.cols(); Cbuf = W.mem.buffer; } return C; };
  const scratch = () => E.wb_alloc(8192) >>> 0;

  // ---------- caches (rows/tabs.csv) + IndexedDB for the small answers ----------
  const DISK = (() => {
    let db = null; const ok = (() => { try { return !!window.indexedDB; } catch (e) { return false; } })();
    const open = () => new Promise(res => { if (!ok) return res(null); try { const r = indexedDB.open('wrecking-ball', 1); r.onupgradeneeded = () => r.result.createObjectStore('a'); r.onsuccess = () => res(r.result); r.onerror = () => res(null); } catch (e) { res(null); } });
    const ready = open().then(d => (db = d));
    return {
      get: k => ready.then(() => db ? new Promise(res => { try { const q = db.transaction('a').objectStore('a').get(k); q.onsuccess = () => res(q.result); q.onerror = () => res(undefined); } catch (e) { res(undefined); } }) : undefined),
      put: (k, v) => ready.then(() => { if (db) try { db.transaction('a', 'readwrite').objectStore('a').put(v, k); } catch (e) { /* disk is optional */ } }),
      on: () => !!db
    };
  })();
  class Cache {
    constructor(tab, label, max, disk) { this.tab = tab; this.label = label; this.max = max; this.disk = disk; this.m = new Map(); this.hits = 0; this.disks = 0; this.miss = 0; this.bytes = 0; this.ms = 0; }
    key(k) { return dataKey + '|' + this.tab + '|' + k; }
    get(k) { const kk = this.key(k); if (!this.m.has(kk)) return undefined; const v = this.m.get(kk); this.m.delete(kk); this.m.set(kk, v); this.hits++; return v.v; }
    set(k, v, bytes, ms) {
      const kk = this.key(k); this.m.set(kk, { v, bytes }); this.bytes += bytes || 0; this.miss++; this.ms = ms || 0;
      while (this.m.size > this.max) { const [k0, v0] = this.m.entries().next().value; this.m.delete(k0); this.bytes -= v0.bytes || 0; }
      if (this.disk) DISK.put(kk, v);
      paintLedger();
    }
    async fromDisk(k) { if (!this.disk) return undefined; const v = await DISK.get(this.key(k)); if (v !== undefined) { this.m.set(this.key(k), { v, bytes: 0 }); this.disks++; paintLedger(); } return v; }
  }
  const tabRow = t => R.tabs.find(r => r.tab === t);
  const CACHE = { map: new Cache('map', 'diagnosis maps', +tabRow('map').keep, true), journey: new Cache('map', 'journey samples', 6, false),
    claims: new Cache('claims', 'terrain images', +tabRow('claims').keep, false), web: new Cache('web', 'referral links', +tabRow('web').keep, true),
    layer: new Cache('layer', 'layer charts', 2, true) };
  let dataKey = '';
  function paintLedger() {
    const L = $('#ledger'); if (L.hidden) return;
    clear(L).append(h('b', { text: 'What each tab keeps' }),
      h('table', {}, [h('tr', {}, ['cache', 'kept', 'memory', 'hits', 'disk', 'made', 'last'].map(t => h('th', { text: t })))].concat(
        Object.values(CACHE).map(c => h('tr', {}, [c.label, c.m.size + '/' + c.max, c.bytes ? (c.bytes / 1e6).toFixed(1) + ' MB' : '—', fmt(c.hits), c.disk ? (DISK.on() ? fmt(c.disks) : 'off') : '—', fmt(c.miss), c.ms ? c.ms.toFixed(1) + ' ms' : '—'].map(t => h('td', { text: String(t) })))))),
      ...R.tabs.map(t => h('p', { text: t.label + ': ' + t.cache + '. ' + t.why })),
      h('p', { text: 'The store itself (every claim) lives once in the engine\'s memory and every tab reads it in place: ' + (W.mem.buffer.byteLength / 1e6).toFixed(0) + ' MB right now (' + (W.np ? Math.round((E.wb_heap() >>> 0) / W.np) : 0) + ' B/patient, ' + E.wb_cmode() + ' B/claim).' }));
  }
  let hudT = 0;
  function hud(what, ms, hit) {
    const el = $('#hud'); clear(el);
    el.append(what + ' ', hit ? h('span', { class: 'hit', text: hit }) : (ms != null ? ms.toFixed(1) + ' ms in the engine' : ''));
    clearTimeout(hudT);
  }

  // ---------- look (two heavily different UX variants, rows/ux.csv) ----------
  let ux = localStorage.getItem('wreck-ux') || 'glass'; if (!UX[ux]) ux = 'glass';
  function applyUX(v) {
    ux = v; localStorage.setItem('wreck-ux', v);
    const u = UX[v], st = document.documentElement.style;
    for (const k of ['bg', 'panel', 'ink', 'muted', 'line', 'accent', 'radius', 'font']) st.setProperty('--' + k, u[k]);
    document.body.dataset.ux = v;
    document.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.ux === v));
    $('#jcolor').value = u.dots === 'group' ? '1' : '0'; J.color = +$('#jcolor').value;
    paintTabs(); if (C) { drawLayer(); redrawAll(); }
  }
  const grpHex = g => GR[g][UX[ux].palette] || GR[g].glass;
  const dark = () => ux === 'glass';
  const PC = k => UX[ux][k];   // plane colours (rows/ux.csv)

  // ---------- state ----------
  const HOOK = { frame: [], filter: [], layer: [] };   // dash.js listens here (every frame, after a filter, after the layer draws)
  const S = { tab: 'map', dx: W.dIdx.chf, terms: [], tall: [], side: 4, robot: -1, brushMarked: 0 };
  const J = { cal: +(R.clock.find(r => r.key === 'default_clock') || { value: 1 }).value, u: 0, jump: true, last: 0, playing: false, color: 0, acute: 1, speed: 1, who: 0, draw: (R.clock.find(r => r.key === 'default_draw') || { value: 'gpu' }).value, n: +(R.clock.find(r => r.key === 'default_dots') || { value: 8000 }).value, settle: 0, raf: 0, sample: 0, t: 0 };
  Object.assign(J, window.WRECK_START || {});   // dash.js may start the journey somewhere else (rows/dash.csv)

  // ---------- generate ----------
  const scaleSel = $('#scale');
  for (const r of R.scales) scaleSel.append(h('option', { value: r.scale, text: r.label }));
  const savedScale = localStorage.getItem('wreck-scale');
  scaleSel.value = R.scales.some(r => r.scale === savedScale) ? savedScale : R.scales.find(r => r.default === '1').scale;
  async function generate() {
    const row = R.scales.find(r => r.scale === scaleSel.value), robots = +row.patients, seed = 20261219;
    $('#loading').hidden = false; $('#lt').textContent = 'Making ' + row.label + ' in this tab';
    let lastPaint = 0;
    try {
      await W.generate(robots, seed, async (pass, done, all, lines) => {
        const f = pass === 'count' ? Math.min(1, done / all) * 0.5 : Math.min(1, done / all);
        if (now() - lastPaint > 40) { lastPaint = now(); $('#lbar').style.width = (f * 100).toFixed(1) + '%'; $('#ln').textContent = (pass === 'count' ? 'Counting: ' : 'Making: ') + fmt(Math.min(done, all)) + ' patients · ' + fmt(lines) + ' claim lines'; await new Promise(r => setTimeout(r, 0)); }
      });
    } catch (e) {
      $('#ln').textContent = e.message + '. Pick a smaller scale.'; play('refuse'); return false;
    }
    C = W.cols(); Cbuf = W.mem.buffer;
    dataKey = row.scale + ':' + seed + ':' + window.WRECK_HASH;
    $('#loading').hidden = true;
    $('#facts').textContent = fmt(W.ncl) + ' claim lines · ' + fmt(W.np) + ' patients · made in ' + (W.timing.total / 1000).toFixed(1) + ' s';
    hud('Made ' + fmt(W.ncl) + ' lines in', W.timing.total);
    play('done');
    return true;
  }

  // ---------- filter bar: the planes (yes / no / don't know / held) ----------
  const SIDES = () => [['yes', 0, PC('yes'), 'Has it, known'], ['no', 1, '#94a3b8', 'Known not to'], ['don\'t know', 2, PC('unk'), 'Not known yet (too short in the plan)'], ['held', 3, PC('held'), 'Held at the gate with a reason'], ['everyone', 4, '', 'Ignore the filter']];
  let counts = null;
  function runFilter(quiet) {
    const t = now();
    if (S.terms.some(t => t.dx === 'brush')) { E.wb_selmode(S.side); counts = { yes: S.brushMarked, no: 0, unknown: W.np - S.brushMarked, held: 0, brush: true }; }
    else { counts = W.filter(S.terms); E.wb_selmode(S.terms.length ? S.side : 4); }
    // the tall filter (rows/tall.csv, dash.js) narrows every side: marks AND together, then the sides are counted again
    if (S.tall.length && !counts.brush) {
      S.tall.forEach((t, i) => E.wb_tall_mark(t.slot, t.lo, t.hi, i === 0 ? 1 : 0)); E.wb_tall_use(1); E.wb_sidecounts();
      const o = W.outU(5); counts = { yes: o[0], no: o[1], unknown: o[2], held: o[3], all: o[4] };
    } else E.wb_tall_use(0);
    const ms = now() - t;
    paintFilter();
    if (!quiet) hud('Filter on the bit planes:', ms);
  }
  function paintFilter() {
    const T = clear($('#terms'));
    S.terms.forEach((t, i) => {
      const lab = t.dx === 'brush' ? 'brushed on Every claim' : DX[t.dx].label;
      T.append(h('span', { class: 'chip' }, [
        t.dx === 'brush' ? h('span', { class: 'want', text: '▦' }) : h('button', { type: 'button', class: 'want', title: 'Flip: has it / doesn\'t', text: t.want ? 'has' : 'not', on: { click: () => { t.want = !t.want; play('toggle'); afterFilter(); } } }),
        lab, h('button', { type: 'button', 'aria-label': 'Remove ' + lab, text: '✕', on: { click: () => { S.terms.splice(i, 1); if (!S.terms.length) S.side = 4; play('clear'); afterFilter(); } } })]));
    });
    const sd = clear($('#sides'));
    if (!S.terms.length) { sd.append(h('span', { class: 'cap', text: 'everyone · add a condition to split patients by what we know' })); return; }
    const v = [counts.yes, counts.no, counts.unknown, counts.held, counts.all != null ? counts.all : W.np];
    for (const [lab, m, col, why] of SIDES()) {
      if (counts.brush && (m === 1 || m === 3)) continue;
      sd.append(h('button', { type: 'button', 'aria-pressed': S.side === m, title: why, on: { click: () => { S.side = m; play('tap'); afterFilter(); } } },
        [col ? h('span', { class: 'k', style: 'background:' + col }) : null, lab + ' ' + fmt(v[m])]));
    }
  }
  const addSel = $('#addterm');
  DX.forEach((d, i) => addSel.append(h('option', { value: i, text: d.label })));
  addSel.addEventListener('change', () => {
    const v = addSel.value; addSel.value = ''; if (v === '' || S.terms.length >= 6) return;
    S.terms = S.terms.filter(t => t.dx !== 'brush');
    if (!S.terms.some(t => t.dx === +v)) S.terms.push({ dx: +v, want: true });
    if (S.side === 4) S.side = 0;
    play('wave'); afterFilter();
  });
  function afterFilter() { runFilter(); fillDxPick(); S.robot = -1; refreshTab(true); drawLayer(); for (const f of HOOK.filter) f(); }

  // ---------- tabs ----------
  const tabsEl = $('.tabs');
  for (const t of TABS) tabsEl.append(h('button', { type: 'button', role: 'tab', id: 'tab-' + t.tab, 'aria-controls': 'v-' + t.tab, 'aria-selected': t.tab === S.tab, title: t.why, on: { click: () => switchTab(t.tab) } }, [t.icon + ' ' + t.label]));
  function paintTabs() {
    const b = tabsEl.querySelector('[aria-selected="true"]'), m = tabsEl.querySelector('.tabmark');
    if (b) { m.style.left = b.offsetLeft + 'px'; m.style.width = b.offsetWidth + 'px'; }
  }
  function switchTab(t) {
    if (t === S.tab) return;
    S.tab = t; play('tab');
    tabsEl.querySelectorAll('button').forEach(b => b.setAttribute('aria-selected', b.id === 'tab-' + t));
    document.querySelectorAll('.view').forEach(v => { v.hidden = v.id !== 'v-' + t; });
    paintTabs(); refreshTab(false); markLayerTab();
  }
  function refreshTab(changed) {
    if (!C) return;
    if (S.tab === 'map') { refreshMap(changed); }
    else if (S.tab === 'claims') { sizeTerrain(); renderTerrain(true); }
    else if (S.tab === 'web') { sizeWeb(); refreshWeb(); }
  }
  function redrawAll() { if (S.tab === 'map') { drawMap(); drawJBg(); kick(); paintCard(); } else refreshTab(false); }

  // ========== TAB 1: diagnosis map + robot card + journey ==========
  const dxPick = $('#dxpick');
  function fillDxPick() {
    E.wb_dxcounts(); const u = W.outU(ND), order = DX.map((d, i) => i).sort((a, b) => u[b] - u[a]);
    clear(dxPick);
    for (const i of order) dxPick.append(h('option', { value: i, text: DX[i].label + ' · ' + fmt(u[i]) }));
    dxPick.value = S.dx;
  }
  dxPick.addEventListener('change', () => setDx(+dxPick.value));
  function setDx(d) { if (d === S.dx) return; S.dx = d; dxPick.value = d; S.robot = -1; play('snap'); refreshMap(true); drawLayer(); }

  let MAP = null;
  function mapKey() { return S.dx + '|' + JSON.stringify([S.terms, S.tall]) + '|' + S.side; }
  async function getMap() {
    const k = mapKey();
    let m = CACHE.map.get(k); if (m) { hud('Diagnosis map', null, 'from memory cache'); return m; }
    if (!S.terms.some(t => t.dx === 'brush')) { m = await CACHE.map.fromDisk(k); if (m) { hud('Diagnosis map', null, 'from disk cache (IndexedDB)'); return m; } }
    const t = now();
    const cohort = E.wb_dxmap(S.dx), u = W.outU(257 + ND * ND), f = W.outF(ND);
    E.wb_layout(S.dx, 320);
    const pos = Array.from(new Float32Array(W.mem.buffer, (E.wb_pos()) >>> 0, ND * 2));
    const ms = now() - t;
    m = { cohort, yes: Array.from(u.slice(1, 1 + ND)), unk: Array.from(u.slice(65, 65 + ND)), held: Array.from(u.slice(129, 129 + ND)), next: Array.from(u.slice(193, 193 + ND)),
      edges: Array.from(u.slice(257, 257 + ND * ND)), paid: Array.from(f), pos, ms };
    CACHE.map.set(k, m, ND * ND * 4 + ND * 40, ms);
    hud('Diagnosis map: cohort AND planes, one pass over their claims, force layout:', ms);
    return m;
  }
  async function refreshMap(changed) {
    MAP = await getMap(); drawMap();
    const jk = mapKey() + '|' + J.n + '|' + J.acute + '|' + J.who;
    const t = now(); const n = E.wb_jsample(J.who ? 255 : S.dx, J.n, J.acute); J.sample = n;
    CACHE.journey.set(jk, n, 0, now() - t);
    if (changed) { J.u = vToU(0); $('#tday').value = 0; }
    drawJBg(); J.jump = true; J.settle = 60; kick(); paintCard();
    const d = DX[S.dx];
    $('#mapcap').textContent = fmt(MAP.cohort) + ' patients had ' + d.label.toLowerCase() + ' as the primary diagnosis on a claim';
  }

  // the network: centre = the chosen condition; size = robots who also carry it; ring = yes / don't know / held
  function drawMap() {
    const svg = $('#dxmap'), r = svg.getBoundingClientRect(), Wd = Math.max(200, r.width), Hd = Math.max(160, r.height);
    svg.setAttribute('viewBox', '0 0 ' + Wd + ' ' + Hd); clear(svg);
    if (!MAP) return;
    const cx = Wd / 2, cy = Hd / 2, sx = Wd / 2 - 46, sy = Hd / 2 - 26, D = S.dx, N = Math.max(1, MAP.cohort);
    const P = i => [cx + MAP.pos[i * 2] * sx, cy + MAP.pos[i * 2 + 1] * sy];
    const vis = DX.map((d, i) => i === D || MAP.yes[i] > 0);
    const rad = i => i === D ? 22 : 4 + 15 * Math.sqrt(MAP.yes[i] / N);
    const mine = S.robot >= 0 ? BigInt.asUintN(64, CC().y[S.robot]) : 0n;
    // edges between the others: the strongest 50 co-occurrences
    const ed = [];
    for (let a = 0; a < ND; a++) for (let b = a + 1; b < ND; b++) { const w = MAP.edges[a * ND + b]; if (w && a !== D && b !== D && vis[a] && vis[b]) ed.push([w, a, b]); }
    ed.sort((x, y) => y[0] - x[0]);
    const gE = s('g');
    const mx = ed.length ? ed[0][0] : 1;
    for (const [w, a, b] of ed.slice(0, 50)) { const [x1, y1] = P(a), [x2, y2] = P(b); gE.append(s('line', { class: 'edge', x1, y1, x2, y2, 'stroke-width': (0.5 + 3 * w / mx).toFixed(2) })); }
    // spokes from the centre: width = share who also carry it; an arrow mark where 'came next' is big
    const gS = s('g'); const nmax = Math.max(1, ...MAP.next);
    for (let i = 0; i < ND; i++) {
      if (!vis[i] || i === D) continue;
      const [x, y] = P(i), share = MAP.yes[i] / N, col = grpHex(gIdx[DX[i].group]);
      const mx2 = (cx + x) / 2 + (y - cy) * 0.12, my2 = (cy + y) / 2 - (x - cx) * 0.12;
      gS.append(s('path', { class: 'spoke', d: `M${cx},${cy} Q${mx2},${my2} ${x},${y}`, stroke: col, 'stroke-opacity': 0.25 + 0.6 * share, 'stroke-width': (0.6 + 7 * share).toFixed(2) }));
      if (MAP.next[i] / nmax > 0.15) {
        const tx = 0.25 * cx + 0.5 * mx2 + 0.25 * x, ty = 0.25 * cy + 0.5 * my2 + 0.25 * y, ang = Math.atan2(y - cy, x - cx) * 180 / Math.PI;
        gS.append(s('path', { d: 'M-5,-4 L4,0 L-5,4', fill: col, transform: `translate(${tx},${ty}) rotate(${ang}) scale(${0.8 + 1.2 * MAP.next[i] / nmax})`, opacity: 0.9 }));
      }
    }
    const gN = s('g');
    const order = DX.map((d, i) => i).filter(i => vis[i]).sort((a, b) => (a === D) - (b === D));
    for (const i of order) {
      const [x, y] = P(i), rr = rad(i), col = grpHex(gIdx[DX[i].group]);
      const g = s('g', { class: 'node', tabindex: 0, role: 'button', transform: `translate(${x},${y})`, 'aria-label': DX[i].label + ': ' + fmt(MAP.yes[i]) + ' patients have it, ' + fmt(MAP.unk[i]) + ' not known, ' + fmt(MAP.held[i]) + ' held' });
      g.append(s('circle', { class: 'halo', r: rr + 6 }));
      // plane ring: yes (solid) / don't know (dashed amber) / held (orange) as arcs of the cohort
      const C2 = 2 * Math.PI * (rr + 2.5), fy = MAP.yes[i] / N, fu = MAP.unk[i] / N, fh = MAP.held[i] / N;
      if (i !== D) {
        g.append(s('circle', { r: rr + 2.5, fill: 'none', stroke: 'var(--line)', 'stroke-width': 2 }));
        g.append(s('circle', { r: rr + 2.5, fill: 'none', stroke: PC('unk'), 'stroke-width': 2, 'stroke-dasharray': `${(C2 * fu).toFixed(2)} ${C2}`, transform: `rotate(${-90 + 360 * fy})` }));
        if (fh > 0) g.append(s('circle', { r: rr + 2.5, fill: 'none', stroke: PC('held'), 'stroke-width': 3, 'stroke-dasharray': `${Math.max(1.5, C2 * fh).toFixed(2)} ${C2}`, transform: `rotate(${-90 + 360 * (fy + fu)})` }));
      }
      g.append(s('circle', { class: 'core', r: rr, fill: col, 'fill-opacity': i === D ? 0.95 : 0.8, stroke: i === D ? 'var(--ink)' : 'none', 'stroke-width': 1.5 }));
      if (mine && ((mine >> BigInt(i)) & 1n)) g.append(s('circle', { class: 'mine', r: rr + 6 }));
      if (i === D || rr > 7 || (mine && ((mine >> BigInt(i)) & 1n))) g.append(s('text', { 'text-anchor': 'middle', y: i === D ? 4 : -rr - 6, text: i === D ? DX[i].label : DX[i].label }));
      g.addEventListener('mouseenter', ev => { tip(ev, [h('b', { text: DX[i].label }), h('div', { text: i === D ? fmt(N) + ' patients with it as a primary diagnosis' : fmt(MAP.yes[i]) + ' of ' + fmt(N) + ' also have it (' + (100 * fy).toFixed(1) + '%)' }),
        h('div', { class: 'm', text: fmt(MAP.unk[i]) + ' don\'t know yet · ' + fmt(MAP.held[i]) + ' held · ' + money(MAP.paid[i]) + ' paid on its claims' }),
        i !== D ? h('div', { class: 'm', text: fmt(MAP.next[i]) + ' had it as the next primary diagnosis after their first ' + DX[D].label.toLowerCase() + ' claim' }) : null,
        h('div', { class: 'm', text: i === D ? 'The centre.' : 'Click to make it the centre.' })]); play('mark', { v: fy }); });
      g.addEventListener('mouseleave', untip);
      const go = () => { if (i !== D) setDx(i); };
      g.addEventListener('click', go); g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
      gN.append(g);
    }
    svg.append(gE, gS, gN, s('text', { x: 10, y: Hd - 10, fill: 'var(--muted)', 'font-size': 10.5 }, [
      s('tspan', { text: 'size = patients who also have it · ring: ' }), s('tspan', { fill: PC('unk'), text: 'don\'t know' }), s('tspan', { text: ' · ' }),
      s('tspan', { fill: PC('held'), text: 'held' }), s('tspan', { text: ' · ▸ = what came next' })]));
  }

  // journey: the care map (rows/journey.csv) and the dots (drawn by the engine)
  const jbg = $('#jbg'), jdots = $('#jdots'), jov = $('#jov'), jgl = $('#jgl');
  // ---------- the dots on the graphics card (WebGL2) ----------
  // The engine keeps one 24-byte record per dot (engine.c Dot: fx fy fu seat | node from | colour) and only touches a dot
  // on its next event day. Every frame the whole array goes to the graphics card as is, and this vertex shader works out
  // each position: engine.c dotpos() and wb.js dotPos() are the same maths (the engine test holds them together).
  const DOT_VS = `#version 300 es
in vec4 aA; in vec2 aB; in vec4 aC;
uniform vec2 uCen[18]; uniform float uSp[18]; uniform float uU, uT, uR, uHi, uLag, uGlow, uCrowd; uniform vec2 uRes;
out vec4 vC; out float vR, vS, vFly, vGlow;
float fly = 0.0;
vec2 dotAt(float u) {
  int nd = int(aB.x + 0.5); float fr = aB.y, seat = aA.w;
  float rad = uSp[nd] * sqrt(seat + 0.5), hi = floor(seat / 1024.0), f = hi * 0.13319552 + (seat - hi * 1024.0) * 0.38196601, ang = 6.2831853 * fract(f);
  vec2 tg = uCen[nd] + rad * vec2(cos(ang), sin(ang));
  float dur = fr > 254.5 ? uT * 0.5 : uT;
  fly = 0.0;
  if (aA.z < -1.0 || u < aA.z || u - aA.z >= dur) return tg;
  float s = (u - aA.z) / dur; fly = fr > 254.5 ? 0.0 : sin(3.14159265 * s); s = s < 0.5 ? 2.0 * s * s : 1.0 - (-2.0 * s + 2.0) * (-2.0 * s + 2.0) / 2.0;
  vec2 c;
  if (fr > 254.5) c = (aA.xy + tg) * 0.5;
  else {
    vec2 a = uCen[int(fr + 0.5)], b = uCen[nd], d = b - a; float bend = (length(d) + 1e-3) * 0.3; c = (a + b) * 0.5;
    if (abs(d.x) < 0.35 * abs(d.y)) c.x += (d.y > 0.0 ? 1.0 : -1.0) * bend * 0.7;
    else if (b.x < a.x) c.y = max(a.y, b.y) + bend;
    else c.y = min(a.y, b.y) - bend * 0.55;
  }
  float m = 1.0 - s; return m * m * aA.xy + 2.0 * m * s * c + s * s * tg;
}
void main() {
  vec2 p = dotAt(uU - uLag);
  if (uLag > 0.0 && fly <= 0.0) { gl_Position = vec4(2.0, 2.0, 0.0, 1.0); gl_PointSize = 0.0; return; }   // trails only behind dots in flight
  // uCrowd (1 = few in flight, down to 0.15 when thousands take off together) tones down the swell and glow, and the
  // sprite is only as big as its halo reaches, so a mass take-off doesn't multiply the pixels the card has to shade
  float fl = fly * uCrowd;
  vFly = fl; vR = (uR * (1.0 + 0.6 * fl) + uHi * 2.5) * (uLag > 0.0 ? 0.6 : 1.0); vC = uHi > 0.5 ? vec4(aC.rgb, 1.0) : aC;
  vGlow = uLag > 0.0 ? 0.0 : uHi > 0.5 ? 0.6 : uGlow + 0.5 * fl;
  vS = 2.0 * (vR + (vR * 1.1 + 0.8) * 1.6 * sqrt(vGlow / 0.4)) + 2.0;
  gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0); gl_PointSize = vS;
}`;
  // each dot is a small lit sphere with a soft halo; dots in flight swell, glow brighter and leave a fading comet tail
  const DOT_FS = `#version 300 es
precision mediump float; in vec4 vC; in float vR, vS, vFly, vGlow; uniform float uFade; out vec4 o;
void main() {
  vec2 q = (gl_PointCoord - 0.5) * vS; float d = length(q);
  float core = clamp(vR + 0.5 - d, 0.0, 1.0);
  float k = clamp(d / max(vR, 0.6), 0.0, 1.0), nz = sqrt(1.0 - k * k);
  vec3 n = vec3(q / max(vR, 0.6), nz), L = normalize(vec3(-0.45, -0.55, 0.7));
  float lam = max(dot(n, L), 0.0), spec = pow(max(dot(reflect(-L, n), vec3(0.0, 0.0, 1.0)), 0.0), 18.0);
  vec3 lit = vC.rgb * (0.62 + 0.5 * lam) + vec3(1.0) * spec * 0.45 * step(1.6, vR);
  float x = max(d - vR, 0.0) / (vR * 1.1 + 0.8), halo = exp(-x * x * 2.2) * vGlow * (1.0 - core);
  vec3 col = mix(vC.rgb, lit, core);
  float a = (core + halo) * vC.a * uFade; if (a <= 0.003) discard;
  o = vec4(col * a, a);
}`;
  const GL = (() => {
    const gl = jgl.getContext('webgl2', { premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true });
    if (!gl) return null;
    const sh = (t, src) => { const x = gl.createShader(t); gl.shaderSource(x, src); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
    let pr;
    try { pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, DOT_VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, DOT_FS)); gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr)); }
    catch (e) { console.warn('dots stay on the CPU: ' + e.message); return null; }
    const U = n => gl.getUniformLocation(pr, n), vao = gl.createVertexArray(), buf = gl.createBuffer();
    const un = { cen: U('uCen'), sp: U('uSp'), u: U('uU'), t: U('uT'), r: U('uR'), hi: U('uHi'), res: U('uRes'), lag: U('uLag'), glow: U('uGlow'), fade: U('uFade'), crowd: U('uCrowd') };
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    const at = n => gl.getAttribLocation(pr, n);
    gl.enableVertexAttribArray(at('aA')); gl.vertexAttribPointer(at('aA'), 4, gl.FLOAT, false, 24, 0);
    gl.enableVertexAttribArray(at('aB')); gl.vertexAttribPointer(at('aB'), 2, gl.UNSIGNED_BYTE, false, 24, 16);
    gl.enableVertexAttribArray(at('aC')); gl.vertexAttribPointer(at('aC'), 4, gl.UNSIGNED_BYTE, true, 24, 20);
    let cap = 0;
    return {
      draw(n, hidx, u, transit, r, flying) {
        gl.viewport(0, 0, jgl.width, jgl.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        if (!n) return;
        gl.useProgram(pr); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        const bytes = new Uint8Array(W.mem.buffer, E.wb_jdots() >>> 0, n * 24);
        if (n * 24 > cap) { cap = n * 24; gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.DYNAMIC_DRAW); } else gl.bufferSubData(gl.ARRAY_BUFFER, 0, bytes);
        gl.uniform2fv(un.cen, new Float32Array(W.mem.buffer, E.wb_jcen() >>> 0, 36)); gl.uniform1fv(un.sp, new Float32Array(W.mem.buffer, E.wb_jsp() >>> 0, 18));
        gl.uniform1f(un.u, u); gl.uniform1f(un.t, transit); gl.uniform1f(un.r, r); gl.uniform2f(un.res, jgl.width, jgl.height);
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        // the halo thins as the crowd grows, so a million dots read as a glowing mass, not a white blot
        gl.uniform1f(un.glow, Math.max(0.05, Math.min(0.38, 3000 / Math.sqrt(n) / 60))); gl.uniform1f(un.hi, 0);
        // comet tails: five steps for a few hundred movers, fewer as the crowd in flight grows, none past 20,000
        gl.uniform1f(un.crowd, Math.max(0.15, Math.min(1, 1500 / Math.max(1, flying))));
        const tails = calm() ? 0 : flying < 1500 ? 5 : flying < 6000 ? 3 : flying < 20000 ? 1 : 0;
        for (let k = tails; k >= 1; k--) { gl.uniform1f(un.lag, transit * 0.045 * k); gl.uniform1f(un.fade, 0.28 * (1 - k / 6)); gl.drawArrays(gl.POINTS, 0, n); }
        gl.uniform1f(un.lag, 0); gl.uniform1f(un.fade, 1); gl.drawArrays(gl.POINTS, 0, n);
        if (hidx >= 0 && hidx < n) { gl.uniform1f(un.hi, 1); gl.drawArrays(gl.POINTS, hidx, 1); }
      },
      clear() { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); },
      name: gl.getParameter(gl.VERSION)
    };
  })();
  if (!GL) J.draw = 'cpu';
  const onGPU = () => J.draw === 'gpu' && !!GL;
  const dotR = () => { const rr = R.clock.find(r => r.key === 'dot_radius').value.split('|').map(Number), n = J.sample; return n <= 8000 ? rr[0] : n <= 20000 ? rr[1] : n <= 100000 ? rr[2] : n <= 400000 ? rr[3] : rr[4]; };
  let posAt = -1;   // the clock u that jx/jy were last worked out for (clicks on the graphics-card path)
  const posNow = () => { if (onGPU() && posAt !== J.u) { E.wb_jpos(J.u); posAt = J.u; } };
  let JW = 0, JH = 0, DPR = 1, nodePtr = 0;
  const nodeIndex = JN.map(r => r.node === 'gone' ? NS : r.node === 'outside' ? NS + 1 : W.sIdx[r.node]);
  function jSize() {
    const r = $('#jwrap').getBoundingClientRect(); DPR = Math.min(2, window.devicePixelRatio || 1);
    JW = Math.max(200, Math.round(r.width * DPR)); JH = Math.max(160, Math.round(r.height * DPR));
    for (const c of [jbg, jdots, jgl]) { c.width = JW; c.height = JH; }
    jov.setAttribute('viewBox', `0 0 ${JW / DPR} ${JH / DPR}`);
  }
  const nodeXY = n => { const r = JN[nodeIndex.indexOf(n)]; return [(0.05 + 0.9 * r.x) * JW, (0.08 + 0.86 * r.y) * JH]; };
  function tables() {
    if (!nodePtr) nodePtr = 0;
    const p = scratch();
    const xy = new Float32Array(W.mem.buffer, (p) >>> 0, 36), mxr = new Float32Array(W.mem.buffer, (p + 2048 + 1024) >>> 0, 20), nc = new Uint32Array(W.mem.buffer, (p + 256) >>> 0, 20), gc = new Uint32Array(W.mem.buffer, (p + 512) >>> 0, 20), ramp = new Uint32Array(W.mem.buffer, (p + 1024) >>> 0, 256);
    for (let n = 0; n < NS + 2; n++) { const [x, y] = nodeXY(n); xy[n * 2] = x; xy[n * 2 + 1] = y; mxr[n] = +JN[nodeIndex.indexOf(n)].room * Math.min(JW, JH); }
    for (let n = 0; n < NS; n++) nc[n] = WB.packRGB(ST[n].color);
    nc[NS] = WB.packRGB(dark() ? '#64748b' : '#78716c'); nc[NS + 1] = WB.packRGB(dark() ? '#475569' : '#a8a29e');
    if (!dark()) nc[W.sIdx.home] = WB.packRGB('#57534e');
    for (let g = 0; g < NG; g++) gc[g] = WB.packRGB(grpHex(g));
    for (let i = 0; i < 256; i++) { const t = i / 255, r = Math.round(60 + 195 * Math.min(1, t * 1.6)), g = Math.round(200 - 150 * t), b = Math.round(255 - 200 * t); ramp[i] = (r | (g << 8) | (b << 16) | (255 << 24)) >>> 0; }
    return { xy: p, nc: p + 256, gc: p + 512, ramp: p + 1024, mx: p + 3072 };
  }
  // the clock (rows/clock.csv): a month before the first claim, three years after; log-stretched so the first days get room
  const CK = Object.fromEntries(R.clock.map(r => [r.key, +r.value])), PREU = 0.04;
  const CL = Math.log(1 + CK.knee_day / CK.tau) / CK.knee_u;
  const uToDayR = u => u <= 0 ? u / PREU * CK.before_days : u <= CK.knee_u ? CK.tau * (Math.exp(u * CL) - 1) : CK.knee_day + (u - CK.knee_u) / (1 - CK.knee_u) * (CK.after_days - CK.knee_day);
  const dayToU = d => d <= 0 ? d / CK.before_days * PREU : d <= CK.knee_day ? Math.log(1 + d / CK.tau) / CL : CK.knee_u + (d - CK.knee_day) / (CK.after_days - CK.knee_day) * (1 - CK.knee_u);
  const vToU = v => J.cal ? v / 1000 : -PREU + v / 1000 * (1 + PREU), uToV = u => J.cal ? u * 1000 : (u + PREU) / (1 + PREU) * 1000;
  const uToDay = u => J.cal ? Math.max(0, u) * (W.days - 1) : uToDayR(u);
  const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const when = d => J.cal ? (() => { const x = new Date(day0 + Math.floor(d) * 864e5); return x.getUTCDate() + ' ' + MON[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); })() : d < 0 ? Math.round(-d) + ' days before' : d < 1 ? 'the day of the first claim' : d < 60 ? 'day ' + Math.round(d) : d < 365 ? 'month ' + Math.floor(d / 30.44 + 1) : 'year ' + Math.floor(d / 365.25 + 1) + ', month ' + Math.floor((d % 365.25) / 30.44 + 1);
  function drawTicks() {
    const sv = $('#tticks'); if (!sv) return; clear(sv);
    const w = sv.getBoundingClientRect().width || 300; sv.setAttribute('viewBox', `0 0 ${w} 14`);
    const marks = J.cal ? Array.from({ length: Math.ceil(W.days / 365.25) }, (_, i) => [Math.round(i * 365.25), String(2016 + i)]) : [[0, 'start'], [30, '1 mo'], [120, '4 mo'], [365, '1 yr'], [730, '2 yr'], [1095, '3 yr']];
    for (const [d, lab] of marks) {
      const x = 8 + (w - 16) * uToV(J.cal ? d / (W.days - 1) : dayToU(d)) / 1000;
      sv.append(s('line', { x1: x, x2: x, y1: 0, y2: 4, stroke: 'var(--muted)' }), s('text', { x, y: 13, 'text-anchor': (!J.cal && d === 0) ? 'start' : (!J.cal && d === 1095) ? 'end' : 'middle', text: lab }));
    }
  }
  function drawJBg() {
    jSize(); drawTicks();
    // labels (an SVG layer so they stay crisp; positions follow each bubble's size every frame)
    clear(jov);
    const w = JW / DPR, bands = [...new Set(JN.map(r => r.band))].filter(b => b !== 'After');
    J.bx = b => JN.filter(r => r.band === b).reduce((a, r) => a + (0.05 + 0.9 * r.x) * w, 0) / JN.filter(r => r.band === b).length;
    J.bands = bands;
    for (const b of bands) jov.append(s('text', { class: 'band', x: J.bx(b), y: 13, 'text-anchor': 'middle', text: b }));
    J.lbl = []; J.name = [];
    for (let n = 0; n < NS + 2; n++) {
      const [x, y] = nodeXY(n), r = JN[nodeIndex.indexOf(n)];
      const t1 = s('text', { x: x / DPR, y: y / DPR - 12, 'text-anchor': 'middle', text: r.label }), t2 = s('text', { class: 'n', x: x / DPR, y: y / DPR + 20, 'text-anchor': 'middle' });
      jov.append(t1, t2); J.lbl[n] = t2; J.name[n] = t1;
    }
    J.trail = s('path', { class: 'trail' }); J.ring = s('circle', { class: 'ring', r: 7, opacity: 0 });
    jov.append(J.trail, J.ring);
    J.tab = tables(); J.jump = true;
  }
  // bubbles and desire lines, under the dots: a bubble's size is its crowd (the engine eases it); a line thickens with
  // every trip so far; trips back toward the left are dashed and swing underneath, so round trips read as loops
  const hexA = (c, a) => { const x = c.replace('#', ''), f = x.length === 3 ? x.split('').map(ch => ch + ch).join('') : x; return 'rgba(' + parseInt(f.slice(0, 2), 16) + ',' + parseInt(f.slice(2, 4), 16) + ',' + parseInt(f.slice(4, 6), 16) + ',' + a + ')'; };
  function drawFlow(cnt) {
    const g = jbg.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, JW, JH);
    const ext = new Float32Array(W.mem.buffer, (E.wb_ext()) >>> 0, 18), tr = new Uint32Array(W.mem.buffer, (E.wb_trips()) >>> 0, 18 * 18);
    const line = getComputedStyle(document.body).getPropertyValue('--line');
    g.strokeStyle = line; g.setLineDash([3 * DPR, 6 * DPR]); g.lineWidth = DPR;
    for (let i = 0; i < J.bands.length - 1; i++) { const x = (J.bx(J.bands[i]) + J.bx(J.bands[i + 1])) / 2 * DPR; g.beginPath(); g.moveTo(x, 18 * DPR); g.lineTo(x, JH - 6 * DPR); g.stroke(); }
    g.setLineDash([]);
    let mx = 1; for (let a = 0; a < NS + 2; a++) for (let b = 0; b < NS + 2; b++) if (a !== b && tr[a * 18 + b] > mx) mx = tr[a * 18 + b];
    const col = n => n < NS ? ST[n].color : '#64748b';
    for (let a = 0; a < NS + 2; a++) for (let b = 0; b < NS + 2; b++) {
      const v = tr[a * 18 + b]; if (a === b || !v || a >= NS || b >= NS) continue;
      const [ax, ay] = nodeXY(a), [bx, by] = nodeXY(b), dx = bx - ax, dy = by - ay, d = Math.hypot(dx, dy) || 1, bend = d * 0.3, back = bx < ax;
      let cx = (ax + bx) / 2, cy = (ay + by) / 2;
      if (Math.abs(dx) < 0.35 * Math.abs(dy)) cx += (dy > 0 ? 1 : -1) * bend * 0.7; else if (back) cy = Math.max(ay, by) + bend; else cy = Math.min(ay, by) - bend * 0.55;
      g.globalAlpha = 0.1 + 0.34 * Math.sqrt(v / mx); g.strokeStyle = col(b); g.lineWidth = (0.6 + 5 * Math.sqrt(v / mx)) * DPR; g.lineCap = 'round';
      g.setLineDash(back ? [5 * DPR, 4 * DPR] : []);
      g.beginPath(); g.moveTo(ax, ay); g.quadraticCurveTo(cx, cy, bx, by); g.stroke();
    }
    g.setLineDash([]);
    for (let n = 0; n < NS + 2; n++) {
      const [x, y] = nodeXY(n), r = ext[n], c = col(n);
      // soft bubbles: a glow that fades out past the rim, a lit centre fading to the edge, a thin feathered rim
      const k = n >= NS ? 0.5 : 1, gr = g.createRadialGradient(x - r * 0.25, y - r * 0.3, r * 0.05, x, y, r * 1.18);
      gr.addColorStop(0, hexA(c, 0.24 * k)); gr.addColorStop(0.72, hexA(c, 0.1 * k)); gr.addColorStop(0.86, hexA(c, 0.16 * k)); gr.addColorStop(1, hexA(c, 0));
      g.globalAlpha = 1; g.fillStyle = gr; g.beginPath(); g.arc(x, y, r * 1.18, 0, 7); g.fill();
      g.save(); g.shadowColor = hexA(c, 0.55 * k); g.shadowBlur = 10 * DPR; g.globalAlpha = 0.45 * k; g.strokeStyle = c; g.lineWidth = 1.1 * DPR;
      g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); g.restore();
      if (J.name[n]) { J.name[n].setAttribute('y', (y - r) / DPR - 5); J.lbl[n].setAttribute('y', (y + r) / DPR + 12); }
    }
    g.globalAlpha = 1;
  }
  function frame(ts) {
    J.raf = 0;
    if (!C || S.tab !== 'map') return;
    const dt = Math.min(0.1, J.last ? (ts - J.last) / 1000 : 1 / 60); J.last = ts;
    if (J.playing && !calm()) { J.u = Math.min(1, J.u + dt * J.speed * (J.cal ? 1 / CK.cal_loop_seconds : (1 + PREU) / CK.loop_seconds)); $('#tday').value = uToV(J.u); if (J.u >= 1) setPlay(false); }
    J.t = uToDay(J.u);
    const fb = E.wb_fb(JW, JH);
    if (!J.tab || J.tab.w !== JW) { J.tab = tables(); J.tab.w = JW; J.jump = true; }
    const r = dotR(), gpu = onGPU(), transit = J.cal ? CK.cal_transit_seconds / CK.cal_loop_seconds : CK.transit;
    E.wb_jcal(J.cal);
    const t0 = now(), jump = J.jump || calm() ? 1 : 0; J.jump = false;
    E.wb_jframe(J.u, J.t, jump, CK.before_days, J.tab.xy, J.tab.mx, J.tab.nc, J.tab.gc, J.tab.ramp, J.color, r * DPR, r * DPR * 2.15, S.robot >= 0 ? S.robot : 0xFFFFFFFF, transit, 10 * DPR, gpu ? 1 : 0);
    const ems = now() - t0, ou = W.outU(18 + 3), flying = ou[20], hidx = ou[19] === 0xFFFFFFFF ? -1 : ou[19], changed = ou[18];
    if (gpu) { if (J.wasCpu !== false) { jdots.getContext('2d').clearRect(0, 0, JW, JH); J.wasCpu = false; } GL.draw(J.sample, hidx, J.u, transit, r * DPR, flying); posAt = -1; }
    else {
      if (GL && J.wasCpu !== true) GL.clear(); J.wasCpu = true;
      const img = new ImageData(new Uint8ClampedArray(W.mem.buffer, (fb) >>> 0, JW * JH * 4), JW, JH);
      jdots.getContext('2d').putImageData(img, 0, 0);
    }
    const ms = now() - t0;
    J.ft = J.ft ? J.ft * 0.9 + ms * 0.1 : ms; J.ems = ems; J.changed = changed; J.flying = flying;
    const cnt = W.outU(NS + 2);
    drawFlow(cnt);
    for (let n = 0; n < NS + 2; n++) if (J.lbl[n]) J.lbl[n].textContent = cnt[n] ? fmt(cnt[n]) : '';
    $('#daylbl').textContent = when(J.t) + ' · ' + fmt(J.sample) + ' dots · ' + J.ft.toFixed(1) + ' ms/frame (' + (gpu ? 'graphics card' : 'engine') + ')';
    const dname = DX[S.dx].label.toLowerCase(), away = J.sample - cnt[W.sIdx.home] - cnt[NS] - cnt[NS + 1];
    $('#jcap').textContent = fmt(J.sample) + ' patients' + (J.who ? '' : ' with ' + dname) + (J.cal ? ', every one on the same calendar day: ' : ', clock from their ' + (J.acute ? 'first trip away from the clinic' : 'first claim') + ', three years on: ') + fmt(away) + ' are in care, ' + fmt(cnt[W.sIdx.home]) + ' at home, ' + fmt(cnt[NS]) + ' have died';
    paintPicked();
    for (const f of HOOK.frame) f(cnt, J);
    if (J.playing || J.settle-- > 0) J.raf = requestAnimationFrame(frame);
  }
  function kick() { if (!J.raf) J.raf = requestAnimationFrame(frame); }
  function setPlay(on) { J.playing = on; J.last = 0; $('#play').textContent = on ? '❚❚' : '▶'; $('#play').setAttribute('aria-pressed', on); if (on) { if (J.u >= 1) { J.u = vToU(0); J.jump = true; } play('start'); kick(); } }
  $('#play').addEventListener('click', () => setPlay(!J.playing));
  $('#tday').addEventListener('input', e => { J.u = vToU(+e.target.value); J.jump = true; J.settle = 40; play('tick'); kick(); });
  $('#jcolor').addEventListener('change', e => { J.color = +e.target.value; J.settle = 2; play('toggle'); kick(); });
  $('#jspeed').addEventListener('change', e => { J.speed = +e.target.value; play('toggle'); });
  $('#jclock').addEventListener('change', e => { J.cal = +e.target.value; $('#jacute').disabled = !!J.cal; J.u = vToU(0); $('#tday').value = 0; J.jump = true; drawTicks(); play('toggle'); paintCard(); kick(); });
  $('#jacute').addEventListener('change', e => { J.acute = +e.target.value; play('toggle'); refreshMap(true); });
  $('#jn').addEventListener('change', e => { J.n = +e.target.value; play('toggle'); refreshMap(false); });
  $('#jwho').addEventListener('change', e => { J.who = +e.target.value; play('toggle'); refreshMap(false); });
  $('#jdraw').addEventListener('change', e => { J.draw = e.target.value; play('toggle'); J.settle = 2; kick(); });
  for (const v of R.clock.find(r => r.key === 'dot_choices').value.split('|')) $('#jn').append(h('option', { value: v, text: fmt(+v) }));
  if (!GL) { $('#jdraw').value = 'cpu'; $('#jdraw').disabled = true; $('#jdraw').title = 'WebGL2 is not available in this browser: the engine draws the dots'; }
  jdots.addEventListener('click', ev => {
    posNow(); const r = jdots.getBoundingClientRect(), p = E.wb_jpick((ev.clientX - r.left) * DPR, (ev.clientY - r.top) * DPR, 12 * DPR);
    if (p < 0) { play('refuse'); return; }
    pickRobot(p);
  });
  jdots.addEventListener('mousemove', ev => {
    posNow(); const r = jdots.getBoundingClientRect(), p = E.wb_jpick((ev.clientX - r.left) * DPR, (ev.clientY - r.top) * DPR, 8 * DPR);
    if (p < 0) { untip(); return; }
    tip(ev, [h('b', { text: robotName(p) }), h('div', { class: 'm', text: CC().age[p] + ' · ' + CT[CC().cty[p]].label + ' · ' + CC().pn[p] + ' claims · click to pin above the map' })]);
  });
  jdots.addEventListener('mouseleave', untip);
  jdots.addEventListener('keydown', e => {
    if (e.key === ' ') { e.preventDefault(); setPlay(!J.playing); }
    else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); stepRobot(e.key === 'ArrowRight' ? 1 : -1); }
    else if (e.key === 'Escape') { S.robot = -1; paintCard(); drawMap(); kick(); }
  });
  function stepRobot(d) {
    if (!J.sample) return;
    const ids = new Uint32Array(W.mem.buffer, (E.wb_jsample_ptr()) >>> 0, J.sample);
    let i = S.robot >= 0 ? E.wb_jindex(S.robot) : -1; i = (i + d + J.sample) % J.sample;
    pickRobot(ids[i]);
  }
  function pickRobot(p) { S.robot = p; play('pin'); paintCard(true); drawMap(); J.settle = 4; kick(); }
  function paintPicked() {
    if (S.robot < 0 || !J.trail) { if (J.trail) { J.trail.setAttribute('d', ''); J.ring.setAttribute('opacity', 0); } return; }
    const i = E.wb_jindex(S.robot);
    if (i >= 0) {
      if (onGPU()) E.wb_jpos1(i, J.u);
      const x = new Float32Array(W.mem.buffer, (E.wb_jx()) >>> 0, J.sample)[i] / DPR, y = new Float32Array(W.mem.buffer, (E.wb_jy()) >>> 0, J.sample)[i] / DPR;
      J.ring.setAttribute('cx', x); J.ring.setAttribute('cy', y); J.ring.setAttribute('opacity', 1);
      // the trail: every place this robot visits in the window, in order, through the node centres
      const a = new Uint16Array(W.mem.buffer, (E.wb_janchor_ptr()) >>> 0, J.sample)[i];
      const pts = [nodeXY(W.sIdx.home)]; let last = W.sIdx.home;
      for (let c = CC().first[S.robot]; c < CC().first[S.robot + 1]; c++) {
        if (CC().flag[c] & 63) continue;
        const d = J.cal ? CC().day[c] - J.t : CC().day[c] - a; if (d < (J.cal ? -365 : -CK.before_days)) continue; if (d > (J.cal ? 0 : J.t)) break;
        if (CC().set[c] !== last) { if (last !== W.sIdx.home && pts.length && CC().day[c] - (CC().day[c - 1] || 0) > 1) pts.push(nodeXY(W.sIdx.home)); pts.push(nodeXY(CC().set[c])); last = CC().set[c]; }
      }
      J.trail.setAttribute('d', pts.length > 1 ? 'M' + pts.map(([px, py]) => (px / DPR).toFixed(1) + ',' + (py / DPR).toFixed(1)).join(' L') : '');
    } else { J.trail.setAttribute('d', ''); J.ring.setAttribute('opacity', 0); }
  }

  // ---------- who: names for facilities and doctors (rows/facilities.csv, specialties.csv, names.csv) ----------
  const part = k => R.names.filter(r => r.part === k).map(r => r.value);
  const NM = { saint: part('saint'), place: part('place'), given: part('given'), family: part('family') };
  const hx = n => { n = (n ^ 0x9e3779b9) >>> 0; n = Math.imul(n ^ (n >>> 16), 0x85ebca6b) >>> 0; n = Math.imul(n ^ (n >>> 13), 0xc2b2ae35) >>> 0; return (n ^ (n >>> 16)) >>> 0; };
  const pickN = (arr, n) => arr[hx(n) % arr.length];
  const FAC = R.facilities;
  const facName = f => {
    const { kind, cty } = W.unFac(f), row = FAC[kind], pats = row.patterns.split('|');
    return pickN(pats, f * 7 + 1).replace('{county}', CT[cty].label).replace('{place}', pickN(NM.place, f * 13 + 2)).replace('{saint}', pickN(NM.saint, f * 5 + 3))
      .replace('{family2}', pickN(NM.family, f * 11 + 9)).replace('{family}', pickN(NM.family, f * 3 + 4));
  };
  const facKind = f => FAC[W.unFac(f).kind].label, facCounty = f => CT[W.unFac(f).cty].label;
  const docName = d => {
    const { spec } = W.unDoc(d), creds = W.specRow[spec].credential.split('|'), cred = pickN(creds, d * 29 + 7);
    return (/^(MD|DO)$/.test(cred) ? 'Dr. ' : '') + pickN(NM.given, d * 31 + 3) + ' ' + pickN(NM.family, d * 17 + 5) + ', ' + cred;
  };
  const specName = d => W.spec[W.unDoc(d).spec];
  // a provider in the referral web = place x county x slot; its facility follows the same rule the engine uses
  const provFac = v => {
    const st = Math.floor(v / (NC * PPC)), c = Math.floor(v / PPC) % NC, kind = FAC.findIndex(k => k.kind === ST[st].facility);
    if (kind < 0) return -1;
    const n = CT[c].hub === CT[c].county ? Math.min(6, +FAC[kind].hub_count) : +FAC[kind].per_county;
    return (kind * NC + c) * PPC + (v % PPC) % Math.max(1, n);
  };
  const provName = v => { const f = provFac(v), st = Math.floor(v / (NC * PPC)); return f < 0 ? ST[st].label : facName(f) + ' · ' + ST[st].short; };
  const heldWhy = f => R.busters.filter(b => f >> +b.bit & 1).map(b => b.label).join(', ');
  const SYN = 'https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md';

  // ---------- the robot's card, above the map; it opens down into a full character sheet ----------
  S.sheet = false; S.sheetTab = 'stats';
  const POP = new Map();
  const popKey = () => dataKey + '|' + S.dx + '|' + JSON.stringify([S.terms, S.tall]) + '|' + S.side;
  const NSTAT = R.sheet_stats.length;
  function popStats() {
    const k = popKey();
    if (POP.has(k)) return POP.get(k);
    const t = now(); E.wb_popstats(S.dx); const u = Array.from(W.outU(3584)), ms = now() - t;
    const cum = off => { const out = []; for (let st = 0; st < NSTAT; st++) { const a = new Float64Array(257); let tot = 0; for (let i = 0; i < 256; i++) { a[i + 1] = a[i] + u[off + st * 256 + i]; } tot = a[256]; out.push({ a, tot }); } return out; };
    const v = { all: cum(0), coh: cum(1792), ms }; POP.set(k, v); hud('Full patient dashboard: seven stats for every patient, one pass:', ms);
    return v;
  }
  const pct = (c, b) => { const bi = Math.max(0, Math.min(255, Math.floor(b))); return c.tot ? (c.a[bi] + (c.a[bi + 1] - c.a[bi]) / 2) / c.tot : 0; };
  function portrait(p) {
    // a robot face from its id: head shape, eyes, antenna; tinted by its biggest condition group
    const yv = CC().y[p]; const cnt = new Array(NG).fill(0); for (let d = 0; d < ND; d++) if ((yv >> BigInt(d)) & 1n) cnt[gIdx[DX[d].group]]++;
    const gmax = cnt.indexOf(Math.max(...cnt)), col = Math.max(...cnt) ? grpHex(gmax) : 'var(--muted)', hv = hx(p);
    const sv = s('svg', { class: 'face', viewBox: '0 0 48 48', role: 'img', 'aria-label': 'Patient portrait' });
    const rr = [4, 10, 16][hv % 3];
    sv.append(s('line', { x1: 24, y1: 3, x2: 24, y2: 10, stroke: col, 'stroke-width': 2 }), s('circle', { cx: 24, cy: 3, r: 2.5, fill: col }),
      s('rect', { x: 8, y: 10, width: 32, height: 30, rx: rr, fill: 'var(--panel)', stroke: col, 'stroke-width': 2.2 }));
    const eye = (hv >>> 3) % 3;
    for (const ex of [18, 30]) sv.append(eye === 0 ? s('circle', { cx: ex, cy: 22, r: 3.2, fill: col }) : eye === 1 ? s('rect', { x: ex - 3.5, y: 20, width: 7, height: 4, rx: 1, fill: col }) : s('circle', { cx: ex, cy: 22, r: 3.6, fill: 'none', stroke: col, 'stroke-width': 2 }));
    sv.append(s('path', { d: ['M17 32 Q24 37 31 32', 'M17 33 L31 33', 'M17 34 L20 31 L24 34 L28 31 L31 34'][(hv >>> 6) % 3], fill: 'none', stroke: col, 'stroke-width': 2, 'stroke-linecap': 'round' }));
    if (CC().dead[p] !== 0xFFFF) sv.append(s('path', { d: 'M8 40 L40 10', stroke: 'var(--muted)', 'stroke-width': 1.5, opacity: 0.6 }));
    return { sv, gmax: Math.max(...cnt) ? gmax : -1 };
  }
  // one robot's lines, with who is on each (cached per robot)
  let LINES = { p: -1 };
  function lines(p) {
    if (LINES.p === p && LINES.buf === W.mem.buffer) return LINES.v;
    const v = [];
    for (let c = CC().first[p]; c < CC().first[p + 1]; c++) {
      const w = W.who(c);
      v.push({ c, day: CC().day[c], set: CC().set[c], dx: [CC().dx1[c], CC().dx2[c], CC().dx3[c]].filter(d => d < ND), paid: CC().paid[c], los: CC().los[c], flag: CC().flag[c] & 63, prov: CC().prov[c], fac: w.fac, doc: w.doc, kind: w.kind });
    }
    LINES = { p, buf: W.mem.buffer, v }; return v;
  }
  function paintCard(pop) {
    const el = clear($('#card')); el.classList.remove('pop');
    el.classList.toggle('sheet', S.robot >= 0 && S.sheet); document.body.dataset.sheet = S.robot >= 0 && S.sheet ? 'open' : '';
    if (S.robot < 0) {
      el.append(h('div', { class: 'empty' }, [h('span', { class: 'ghost', text: '🤖' }), h('div', {}, [h('b', { text: 'Pick a patient' }), h('div', { text: 'Click any dot in the journey (or focus it and press → ) to pin that patient here. Their conditions light up on the map below, and the full patient dashboard opens from here.' })])]));
      return;
    }
    const p = S.robot, y = CC().y[p], k = CC().k[p], hh = CC().h[p], a = CC().a[p];
    const dead = CC().dead[p] !== 0xFFFF, sex = CC().sex[p] ? 'F' : 'M';
    const { sv, gmax } = portrait(p);
    const endd = dead && CC().dead[p] < CC().end[p] ? CC().dead[p] : CC().end[p], yrs = (endd - CC().start[p] + 1) / 365.25;
    const ryr = Math.floor(endd / 365.25), rk0 = W.raf(p, ryr), rk = rk0 && { ...rk0, yr: ryr };
    el.append(h('div', { class: 'nav' }, [h('button', { type: 'button', 'aria-label': 'Previous patient', text: '‹', on: { click: () => stepRobot(-1) } }), h('button', { type: 'button', 'aria-label': 'Next patient', text: '›', on: { click: () => stepRobot(1) } })]),
      h('div', { class: 'x' }, [h('button', { type: 'button', 'aria-label': 'Close the card', text: '✕', on: { click: () => { S.robot = -1; play('close'); paintCard(); drawMap(); kick(); } } })]),
      h('div', { class: 'top' }, [sv, h('div', {}, [
        h('div', { class: 'nm' }, [robotName(p), h('a', { class: 'id', href: SYN, target: '_blank', rel: 'noopener', title: 'How we make synthetic data', text: '#' + p + ' · synthetic' })]),
        h('div', { class: 'cls', text: (yrs < 1 ? Math.max(1, Math.round(yrs * 12)) + ' months' : yrs.toFixed(1) + ' years') + ' in the plan · ' + (gmax >= 0 ? 'mostly ' + GR[gmax].label.toLowerCase() : 'no conditions yet') + (dead ? ' · died' : '') }),
        h('div', { class: 'who', text: (sex === 'F' ? 'Female' : 'Male') + ', age ' + CC().age[p] + (yrs >= 1 ? '→' + (CC().age[p] + Math.floor(yrs)) : '') + ' · ' + CT[CC().cty[p]].label + ' · ' + dstr(CC().start[p]).slice(0, 7) + ' → ' + (dead ? 'died ' + dstr(CC().dead[p]) : dstr(CC().end[p]).slice(0, 7)) })])]));
    const at = CC().attr[p], st = CC().astep[p];
    el.append(h('div', { class: 'attr' }, at === 0xFFFFFFFF ? [h('span', { class: 'm', text: 'Not attributed: no kept clinic visits in the last two years (rows/attribution.csv)' })] :
      [h('span', { class: 'm', text: 'Attributed to ' }), h('b', { text: docName(at) }), h('span', { class: 'm', text: ' · ' + specName(at) + ' · ' + facName(W.unDoc(at).fac) + (st === 2 ? ' (specialist; no primary care visits)' : '') })]));
    const conds = h('div', { class: 'conds' }); let unk = 0;
    for (let d = 0; d < ND; d++) {
      const b = 1n << BigInt(d), col = grpHex(gIdx[DX[d].group]);
      if (y & b) conds.append(h('span', { class: 'cc' + ((a & b) ? '' : ' prop'), style: 'border-color:' + col + ';color:' + col, title: (a & b) ? 'Has it, approved (two or more kept claims)' : 'Has it, proposed (one kept claim)', text: DX[d].label + ((a & b) ? '' : ' ?') }));
      else if (hh & b) conds.append(h('span', { class: 'cc held', style: 'border-color:' + PC('held') + ';color:' + PC('held'), title: 'Held: only seen on lines held at the gate (rows/busters.csv)', text: DX[d].label + ' · held' }));
      else if (!(k & b)) unk++;
    }
    if (unk) conds.append(h('span', { class: 'cc', style: 'border-color:' + PC('unk') + ';color:' + PC('unk') + ';border-style:dashed', title: 'Too short in the plan for a known no (rows/planes.csv)', text: 'don\'t know for ' + unk + ' conditions' }));
    let held = 0; for (let c = CC().first[p]; c < CC().first[p + 1]; c++) if (CC().flag[c] & 63) held++;
    el.append(conds, h('div', { class: 'stats' }, [h('span', {}, [h('b', { text: fmt(CC().pn[p] - held) }), ' claims']), h('span', {}, [h('b', { text: money(CC().ppaid[p]) }), ' paid']), h('span', {}, [h('b', { text: String(held) }), ' held lines']),
      rk ? h('span', { class: 'risk', title: 'CMS-HCC V28 risk score, ' + (2016 + rk.yr) + ': ' + rk.paid.length + ' payment HCCs. Open the full patient dashboard for the breakdown.' }, ['risk ', h('b', { text: rk.total.toFixed(2) })]) : h('span', { class: 'risk none', title: 'Not scored: under 18 in the last year in the plan', text: 'risk —' }),
      h('button', { type: 'button', class: 'sheetbtn', 'aria-expanded': S.sheet, title: 'Full patient dashboard (S)', text: S.sheet ? 'Close dashboard ▴' : 'Full patient dashboard ▾', on: { click: () => toggleSheet() } })]));
    el.append(timeline(p));
    if (S.sheet) el.append(sheet(p));
    if (pop && !calm()) { void el.offsetWidth; el.classList.add('pop'); }
  }
  function toggleSheet(on) { S.sheet = on == null ? !S.sheet : on; play(S.sheet ? 'open' : 'close'); paintCard(); setTimeout(() => { drawMap(); }, 30); }
  function timeline(p) {
    // one tick per claim, coloured by place; the journey clock's start is marked
    const dead = CC().dead[p] !== 0xFFFF;
    const tl = s('svg', { class: 'tl', viewBox: '0 0 400 30', preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Every claim line of this patient on its time in the plan' });
    const s0 = CC().start[p], s1 = dead ? CC().dead[p] + 40 : CC().end[p], X = d => 4 + 392 * (d - s0) / Math.max(1, s1 - s0);
    tl.append(s('line', { x1: 4, x2: 396, y1: 15, y2: 15, stroke: 'var(--line)' }));
    if (J.cal) tl.append(s('line', { x1: X(J.t), x2: X(J.t), y1: 0, y2: 30, stroke: PC('unk'), 'stroke-width': 1.5 }));
    const i = J.cal ? -1 : E.wb_jindex(p); if (i >= 0) { const an = new Uint16Array(W.mem.buffer, (E.wb_janchor_ptr()) >>> 0, J.sample)[i]; tl.append(s('rect', { x: X(an - CK.before_days), y: 0, width: Math.max(1, X(an + CK.after_days) - X(an - CK.before_days)), height: 30, fill: PC('unk'), opacity: 0.08 }), s('line', { x1: X(an), x2: X(an), y1: 0, y2: 30, stroke: PC('unk'), 'stroke-width': 1.5 })); }
    for (const L of lines(p)) {
      const x = X(L.day);
      const t = s('rect', { x: x - 1, y: L.flag ? 22 : 6, width: Math.max(2, 392 * Math.max(1, L.los) / Math.max(1, s1 - s0)), height: L.flag ? 6 : 16, fill: L.flag ? PC('held') : ST[L.set].color, opacity: L.flag ? 0.9 : 0.85 });
      t.addEventListener('mouseenter', ev => tip(ev, lineTip(L)));
      t.addEventListener('mouseleave', untip);
      tl.append(t);
    }
    if (dead) tl.append(s('text', { x: X(CC().dead[p]), y: 28, 'font-size': 10, fill: 'var(--muted)', text: '✝' }));
    return tl;
  }
  const lineTip = L => [h('b', { text: dstr(L.day) + ' · ' + ST[L.set].label }), h('div', { text: L.dx.map(d => DX[d].label).join(' + ') }),
    L.fac !== 0xFFFFFFFF ? h('div', { text: facName(L.fac) + ' · ' + docName(L.doc) + ' (' + specName(L.doc) + ')' }) : null,
    h('div', { class: 'm', text: money(L.paid) + ' · ' + L.los + ' days' + (L.flag ? ' · HELD: ' + heldWhy(L.flag) : '') })];

  function sheet(p) {
    const SEC = R.sheet, wrap = h('div', { class: 'sh', role: 'region', 'aria-label': 'Full patient dashboard' });
    const build = { stats: secStats, conditions: secConds, risk: secRisk, money: secMoney, stays: secStays, care: secCare, claims: secClaims, twins: secTwins };
    if (document.body.dataset.ux === 'bench') {
      const bar = h('div', { class: 'shtabs', role: 'tablist' });
      for (const r of SEC) bar.append(h('button', { type: 'button', role: 'tab', 'aria-selected': S.sheetTab === r.id, title: r.why, text: r.label, on: { click: () => { S.sheetTab = r.id; play('tab'); paintCard(); } } }));
      const r = SEC.find(x => x.id === S.sheetTab) || SEC[0];
      wrap.append(bar, h('div', { class: 'shsec', role: 'tabpanel' }, [h('p', { class: 'why', text: r.why }), build[r.id](p)]));
    } else {
      for (const r of SEC) {
        const d = h('details', { class: 'shsec' }); d.open = r.id !== 'claims';
        d.append(h('summary', { title: r.why, text: r.label }), build[r.id](p));
        d.addEventListener('toggle', () => play(d.open ? 'open' : 'close'));
        wrap.append(d);
      }
    }
    return wrap;
  }
  function secStats(p) {
    if (!POP.has(popKey())) {
      // the sheet opens at once; placing the robot among everyone is one pass over every robot, so it lands a beat later
      const box = h('div', { class: 'sstats' }, [h('div', { class: 'm', text: 'Placing ' + robotName(p) + ' among all ' + fmt(W.np) + ' patients…' })]);
      setTimeout(() => { popStats(); if (S.robot === p && box.isConnected) box.replaceWith(secStats(p)); }, 30);
      return box;
    }
    const P2 = popStats(), o = Array.from(new Float32Array(W.mem.buffer, (E.wb_rstat(p)) >>> 0, NSTAT)), box = h('div', { class: 'sstats' });
    const dn = DX[S.dx].label.toLowerCase();
    R.sheet_stats.forEach((r, i) => {
      if (o[i] < 0) { box.append(h('div', { class: 'srow', title: r.why }, [h('span', { class: 'sl', text: r.label }), h('b', { text: '—' }), h('span', { class: 'su', text: 'not scored (under 18 that year)' })])); return; }
      const b = o[i] * +r.scale, pa = pct(P2.all[i], b), pc = pct(P2.coh[i], b);
      const val = r.stat === 'paid' ? money(o[i]) : r.stat === 'risk' ? o[i].toFixed(3) : (o[i] % 1 ? o[i].toFixed(1) : String(o[i]));
      box.append(h('div', { class: 'srow', title: r.why }, [h('span', { class: 'sl', text: r.label }), h('b', { text: val }), h('span', { class: 'su', text: r.unit }),
        h('span', { class: 'sbar', 'aria-label': 'Higher than ' + Math.round(pa * 100) + '% of everyone' }, [h('i', { style: 'width:' + (pa * 100).toFixed(1) + '%' }), h('em', { style: 'left:' + (pc * 100).toFixed(1) + '%', title: 'Among patients with ' + dn + ': ' + Math.round(pc * 100) + '%' })]),
        h('span', { class: 'sp', text: Math.round(pa * 100) + '%' })]));
    });
    box.append(h('div', { class: 'm', text: 'Bar = higher than this share of all ' + fmt(W.np) + ' patients; the tick = among patients with ' + dn + ' as a primary diagnosis. ' + P2.ms.toFixed(0) + ' ms for every patient\'s seven stats.' }));
    return box;
  }
  function secConds(p) {
    const y = CC().y[p], k = CC().k[p], hh = CC().h[p], a = CC().a[p], L = lines(p), box = h('div');
    const rows = [];
    for (let d = 0; d < ND; d++) {
      const b = 1n << BigInt(d); if (!(y & b) && !(hh & b)) continue;
      let first = -1, last = -1, n = 0, paid = 0, nh = 0;
      for (const l of L) if (l.dx.includes(d)) { if (l.flag) { nh++; continue; } if (first < 0) first = l.day; last = l.day; n++; if (l.dx[0] === d) paid += l.paid; }
      rows.push({ d, first, last, n, nh, paid, st: (y & b) ? ((a & b) ? 'yes, approved' : 'yes, proposed') : 'held' });
    }
    rows.sort((x, z) => (x.first < 0 ? 1e9 : x.first) - (z.first < 0 ? 1e9 : z.first));
    const t = h('table', { class: 'stab' }, [h('thead', {}, h('tr', {}, ['Condition', 'Answer', 'First seen', 'Last seen', 'Lines', 'Paid as primary'].map(x => h('th', { text: x }))))]);
    const tb = h('tbody');
    for (const r of rows) tb.append(h('tr', {}, [h('td', {}, [h('i', { class: 'dot', style: 'background:' + grpHex(gIdx[DX[r.d].group]) }), DX[r.d].label]),
      h('td', { style: 'color:' + (r.st === 'held' ? PC('held') : PC('yes')), text: r.st }), h('td', { text: r.first >= 0 ? dstr(r.first) : '—' }), h('td', { text: r.last >= 0 ? dstr(r.last) : '—' }),
      h('td', { text: String(r.n) + (r.nh ? ' (+' + r.nh + ' held)' : '') }), h('td', { text: money(r.paid) })]));
    let unk = 0; for (let d = 0; d < ND; d++) { const b = 1n << BigInt(d); if (!(k & b) && !(hh & b)) unk++; }
    t.append(tb); box.append(t);
    if (unk) box.append(h('div', { class: 'm', style: 'color:' + PC('unk'), text: 'Don\'t know for ' + unk + ' conditions: in the plan under six months, so no is not known yet (rows/planes.csv). Never shown as no.' }));
    box.append(bitsSvg(p));
    return box;
  }
  function bitsSvg(p) {
    const y = CC().y[p], k = CC().k[p], hh = CC().h[p], a = CC().a[p];
    const bg = s('svg', { class: 'bits', viewBox: `0 0 ${ND * 7 + 60} 34`, role: 'img', 'aria-label': 'This patient\'s four condition planes as bits' });
    [['yes', y, PC('yes')], ['known', k, '#94a3b8'], ['held', hh, PC('held')], ['approved', a, '#60a5fa']].forEach(([lab, v, col], r) => {
      bg.append(s('text', { x: 0, y: r * 8 + 7, 'font-size': 7, fill: 'var(--muted)', text: lab }));
      for (let d = 0; d < ND; d++) { const on = (v >> BigInt(d)) & 1n; bg.append(s('rect', { x: 52 + d * 7, y: r * 8, width: 6, height: 7, rx: 1, fill: on ? col : 'var(--line)', 'fill-opacity': on ? 1 : 0.35 })); }
    });
    bg.addEventListener('mousemove', ev => { const r = bg.getBoundingClientRect(), d = Math.floor(((ev.clientX - r.left) / r.width * (ND * 7 + 60) - 52) / 7); if (d < 0 || d >= ND) return untip(); const b = 1n << BigInt(d);
      tip(ev, [h('b', { text: DX[d].label }), h('div', { class: 'm', text: (y & b ? 'yes' : (k & b ? 'no' : (hh & b ? 'held' : 'don\'t know'))) + ((a & b) ? ', approved' : (k & b ? ', proposed' : '')) + ' · bit ' + d + ' of four 64-bit planes' })]); });
    bg.addEventListener('mouseleave', untip);
    return bg;
  }
  function secMoney(p) {
    const L = lines(p).filter(l => !l.flag), dead = CC().dead[p] !== 0xFFFF, s0 = CC().start[p], s1 = dead && CC().dead[p] < CC().end[p] ? CC().dead[p] : CC().end[p];
    const m0 = Math.floor(s0 / 30.44), m1 = Math.floor(s1 / 30.44), nm = Math.max(1, m1 - m0 + 1);
    const by = Array.from({ length: nm }, () => new Float64Array(NS));
    for (const l of L) { const m = Math.min(nm - 1, Math.max(0, Math.floor(l.day / 30.44) - m0)); by[m][l.set] += l.paid; }
    const tot = by.map(r => r.reduce((x, z) => x + z, 0)), mx = Math.max(1, ...tot), W2 = 400, H2 = 90, bw = W2 / nm;
    const sv = s('svg', { class: 'money', viewBox: `0 0 ${W2} ${H2 + 14}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Paid by month' });
    let run = 0; const all = tot.reduce((x, z) => x + z, 0) || 1, pts = [];
    by.forEach((r, m) => {
      let y0 = H2; for (let st = 0; st < NS; st++) { if (!r[st]) continue; const hgt = H2 * r[st] / mx; sv.append(s('rect', { x: m * bw, y: y0 - hgt, width: Math.max(0.8, bw - 0.4), height: hgt, fill: ST[st].color })); y0 -= hgt; }
      run += tot[m]; pts.push((m * bw + bw / 2).toFixed(1) + ',' + (H2 - H2 * run / all).toFixed(1));
      const hit = s('rect', { x: m * bw, y: 0, width: bw, height: H2, fill: 'transparent' });
      hit.addEventListener('mouseenter', ev => tip(ev, [h('b', { text: new Date(day0 + (m + m0) * 30.44 * 864e5).toISOString().slice(0, 7) + ' · ' + money(tot[m]) }), h('div', { class: 'm', text: ST.map((x, i) => r[i] ? x.short + ' ' + money(r[i]) : '').filter(Boolean).join(' · ') || 'nothing paid' })]));
      hit.addEventListener('mouseleave', untip); sv.append(hit);
    });
    sv.append(s('polyline', { points: pts.join(' '), fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.4 }));
    for (let yv = Math.ceil(m0 / 12); yv * 12 <= m1; yv++) { const x = (yv * 12 * 1 - m0) * bw; sv.append(s('text', { x: x + 2, y: H2 + 11, 'font-size': 8, fill: 'var(--muted)', text: String(2016 + yv) })); }
    const years = {}; for (const l of L) { const yy = 2016 + Math.floor(l.day / 365.25); years[yy] = (years[yy] || 0) + l.paid; }
    const peak = tot.indexOf(Math.max(...tot));
    return h('div', {}, [sv, h('div', { class: 'yrs' }, Object.entries(years).map(([yy, v]) => h('span', {}, [yy + ' ', h('b', { text: money(v) })]))),
      h('div', { class: 'm', text: 'Total ' + money(all) + ' over ' + nm + ' months · biggest month ' + new Date(day0 + (peak + m0) * 30.44 * 864e5).toISOString().slice(0, 7) + ' (' + money(tot[peak]) + ') · line = money so far · prices rise 3.5% a year' })]);
  }
  function stays(p) {
    const out = []; let cur = null, busy = -1;
    for (const l of lines(p)) {
      if (l.flag || l.set === W.sIdx.clinic || l.set === W.sIdx.home) continue;
      const end = l.day + Math.max(1, l.los) - 1;
      if (!cur || l.day > busy + 1) { cur = { start: l.day, end, lines: [], paid: 0 }; out.push(cur); busy = -1; }
      cur.lines.push(l); cur.paid += l.paid; cur.end = Math.max(cur.end, end); busy = Math.max(busy, end);
    }
    return out;
  }
  function secStays(p) {
    const st = stays(p), box = h('div', { class: 'stays' });
    if (!st.length) return h('div', { class: 'm', text: 'No stays away from the clinic: every kept line is an office visit.' });
    for (const e of st) {
      const path = h('div', { class: 'path' }); let last = -1;
      for (const l of e.lines) { if (l.set === last) continue; if (last >= 0) path.append(h('span', { class: 'arr', text: '→' })); path.append(h('span', { class: 'pl', style: 'border-color:' + ST[l.set].color, title: facName(l.fac) + ' · ' + docName(l.doc), text: ST[l.set].short })); last = l.set; }
      const facs = [...new Set(e.lines.map(l => l.fac))].map(facName), main = e.lines[0].dx[0];
      box.append(h('div', { class: 'stay' }, [h('div', { class: 'sd', text: dstr(e.start) + (e.end > e.start ? ' → ' + dstr(e.end) + ' · ' + (e.end - e.start + 1) + ' days' : '') }), path,
        h('div', { class: 'm', text: DX[main].label + ' · ' + facs.join(', ') + ' · ' + money(e.paid) })]));
    }
    box.prepend(h('div', { class: 'm', text: st.length + ' stays, ' + money(st.reduce((x, e) => x + e.paid, 0)) + ' in all' }));
    return box;
  }
  function secCare(p) {
    const at = CC().attr[p], L = lines(p).filter(l => !l.flag && l.fac !== 0xFFFFFFFF), box = h('div', { class: 'care' });
    if (at !== 0xFFFFFFFF) {
      E.wb_panel(at); const pn = new Uint32Array(W.mem.buffer, (E.wb_whoptr()) >>> 0, 8);
      box.append(h('div', { class: 'pcp' }, [h('div', { class: 'm', text: 'Attributed doctor · step ' + CC().astep[p] + ' of rows/attribution.csv' }), h('b', { text: docName(at) }),
        h('div', { text: specName(at) + ' · ' + facName(W.unDoc(at).fac) + ' · ' + facCounty(W.unDoc(at).fac) + ' County' }),
        h('div', { class: 'm', text: 'Panel: ' + fmt(pn[5]) + ' patients attributed to this doctor (' + fmt(pn[6]) + ' inside the filter)' })]));
    } else box.append(h('div', { class: 'm', text: 'Not attributed: no kept clinic visits in the last two years in the plan.' }));
    const docs = new Map(), facs = new Map();
    for (const l of L) {
      const d = docs.get(l.doc) || { n: 0, paid: 0, last: 0 }; d.n++; d.paid += l.paid; d.last = l.day; docs.set(l.doc, d);
      const f = facs.get(l.fac) || { n: 0, paid: 0, first: l.day, last: 0, sets: new Set() }; f.n++; f.paid += l.paid; f.last = l.day; f.sets.add(l.set); facs.set(l.fac, f);
    }
    const tbl = (head, rows) => h('table', { class: 'stab' }, [h('thead', {}, h('tr', {}, head.map(x => h('th', { text: x })))), h('tbody', {}, rows)]);
    box.append(h('h4', { text: 'Doctors seen (' + docs.size + ')' }), tbl(['Doctor', 'Specialty', 'Where', 'Lines', 'Paid', 'Last'],
      [...docs].sort((x, z) => z[1].n - x[1].n).map(([d, v]) => h('tr', { class: d === at ? 'me' : '' }, [h('td', { text: docName(d) + (d === at ? ' ★' : '') }), h('td', { text: specName(d) }), h('td', { text: facName(W.unDoc(d).fac) }), h('td', { text: String(v.n) }), h('td', { text: money(v.paid) }), h('td', { text: dstr(v.last) })]))));
    box.append(h('h4', { text: 'Facilities (' + facs.size + ')' }), tbl(['Facility', 'Kind', 'County', 'Care', 'Lines', 'Paid'],
      [...facs].sort((x, z) => z[1].paid - x[1].paid).map(([f, v]) => h('tr', {}, [h('td', { text: facName(f) }), h('td', { text: facKind(f) }), h('td', { text: facCounty(f) }), h('td', { text: [...v.sets].map(x => ST[x].short).join(', ') }), h('td', { text: String(v.n) }), h('td', { text: money(v.paid) })]))));
    return box;
  }
  // ICD-10 code for a condition (dot after the third character), from rows/hcc_codes.csv
  const ICD = d => { const r = W.hcc.codes[DX[d].dx]; return r && r.icd10_code ? r.icd10_code.slice(0, 3) + (r.icd10_code.length > 3 ? '.' + r.icd10_code.slice(3) : '') : ''; };
  const HCCLAB = Object.fromEntries(W.hcc.dis.map(r => [r.key, r.label]));
  function secRisk(p) {
    // every calendar year in the plan scored with V28: a stacked bar per year (demographic, conditions, interactions, count), then the latest year itemised
    const s0 = CC().start[p], dead = CC().dead[p] !== 0xFFFF, e0 = dead && CC().dead[p] < CC().end[p] ? CC().dead[p] : CC().end[p];
    const yrs = []; for (let yr = Math.floor(s0 / 365.25); yr <= Math.floor(e0 / 365.25); yr++) yrs.push([yr, W.raf(p, yr)]);
    const box = h('div', { class: 'riskbox' }), sc = yrs.filter(x => x[1]);
    if (!sc.length) { box.append(h('div', { class: 'm', text: 'Not scored: the CMS-HCC model starts at 18 and this patient was younger every year in the plan.' })); return box; }
    const mx = Math.max(1.5, ...sc.map(x => x[1].total)), bw = 400 / Math.max(10, yrs.length);
    const parts = [['demo', 'Age and sex', 'var(--muted)'], ['disease', 'Conditions (HCCs)', PC('yes')], ['inter', 'Interactions', grpHex(1)], ['count', 'Number of HCCs', grpHex(3)]];
    const sv = s('svg', { class: 'rbars', viewBox: '0 0 400 96', role: 'img', 'aria-label': 'Risk score by year: ' + sc.map(x => (2016 + x[0]) + ' ' + x[1].total.toFixed(2)).join(', ') });
    yrs.forEach(([yr, r], i) => {
      const x = i * bw + 2; let y = 80;
      sv.append(s('text', { x: x + bw / 2 - 2, y: 93, 'text-anchor': 'middle', 'font-size': 8, fill: 'var(--muted)', text: String(2016 + yr) }));
      if (!r) { sv.append(s('text', { x: x + bw / 2 - 2, y: 76, 'text-anchor': 'middle', 'font-size': 8, fill: 'var(--muted)', text: '—' })); return; }
      for (const [k, , col] of parts) { const hh = 74 * r[k] / mx; if (hh <= 0) continue; y -= hh; sv.append(s('rect', { x, y, width: bw - 4, height: hh, fill: col, rx: 1 })); }
      sv.append(s('text', { x: x + bw / 2 - 2, y: y - 2, 'text-anchor': 'middle', 'font-size': 8, fill: 'var(--ink)', text: r.total.toFixed(2) }));
    });
    box.append(sv, h('div', { class: 'rkey' }, parts.map(([, lab, col]) => h('span', {}, [h('i', { class: 'dot', style: 'background:' + col }), lab]))));
    const [ly, L] = sc[sc.length - 1], seg = W.hcc.segs.indexOf(L.seg), HF = R.hcc_factors;
    const coef = (kind, k, k2) => { const r = HF.find(x => x.segment === L.seg && x.kind === kind && x.key === k && (k2 == null || x.key2 === k2)); return r ? +r.coefficient : 0; };
    const from = hc => DX.filter(d => (W.hcc.codes[d.dx] || {}).hcc === hc).map(d => d.label + ' ' + ICD(DX.indexOf(d))).join(', ');
    const t = h('table', { class: 'stab' }, [h('thead', {}, h('tr', {}, ['Part', 'From', 'Adds'].map(x => h('th', { text: x }))))]), tb = h('tbody');
    const row = (a, b, v, cls) => tb.append(h('tr', { class: cls || '' }, [h('td', { text: a }), h('td', { text: b }), h('td', { text: typeof v === 'number' ? v.toFixed(3) : v })]));
    row((L.seg === 'aged' ? 'Aged' : 'Under 65 (disabled)') + ', ' + (CC().sex[p] ? 'female' : 'male') + ', age ' + L.age, 'Demographic factor, community, non-dual', L.demo);
    for (const hc of L.paid) row('HCC ' + hc + ' · ' + HCCLAB[hc], from(hc), coef('disease', hc));
    for (const hc of L.trumped) row('HCC ' + hc + ' · ' + HCCLAB[hc], 'Trumped by a higher HCC in the same family (hierarchy)', 'not paid', 'trumped');
    for (const r of L.inters) row(r.label.split(':')[0], r.label.split(':').slice(1).join(':').trim(), coef('inter', r.key, r.key2));
    if (L.count) row(L.n + ' payment HCCs', 'Count factor', L.count);
    row('Total', 'Payment year ' + (2017 + ly) + ' (diagnoses from ' + (2016 + ly) + ')', L.total, 'total');
    t.append(tb); box.append(t);
    box.append(h('div', { class: 'm', text: 'CMS-HCC V28 community, non-dual continuing-enrollee factors (payment year 2026 tables, from the Tuva Project; rows/hcc_*.csv) applied to every year, before normalization and the coding adjustment. Only diagnoses on kept lines from face-to-face places count (no ambulance or home health; held lines never). Each condition maps to one real ICD-10 code (rows/hcc_codes_in.csv).' }));
    return box;
  }
  function secClaims(p) {
    const L = lines(p);
    const t = h('table', { class: 'stab claims' }, [h('thead', {}, h('tr', {}, ['Date', 'Place', 'Facility', 'Doctor', 'Conditions (ICD-10)', 'Days', 'Paid', ''].map(x => h('th', { text: x }))))]);
    const tb = h('tbody');
    for (const l of L) tb.append(h('tr', { class: l.flag ? 'heldrow' : '' }, [h('td', { text: dstr(l.day) }), h('td', {}, [h('i', { class: 'dot', style: 'background:' + ST[l.set].color }), ST[l.set].short]),
      h('td', { text: l.fac !== 0xFFFFFFFF ? facName(l.fac) : '' }), h('td', { text: l.fac !== 0xFFFFFFFF ? docName(l.doc) + ' · ' + specName(l.doc) : '' }), h('td', { title: 'ICD-10 codes from rows/hcc_codes.csv', text: l.dx.map(d => DX[d].label + (ICD(d) ? ' (' + ICD(d) + ')' : '')).join(' + ') }),
      h('td', { text: String(l.los) }), h('td', { text: money(l.paid) }), h('td', { style: l.flag ? 'color:' + PC('held') : '', text: l.flag ? 'held: ' + heldWhy(l.flag) : 'kept' })]));
    t.append(tb);
    return h('div', { class: 'scroll' }, [h('div', { class: 'm', text: L.length + ' lines (' + L.filter(l => l.flag).length + ' held at the gate, never counted)' }), t]);
  }
  function secTwins(p) {
    const t = now(), n = E.wb_twins(p, 6), ids = Array.from(W.outU(n)), ds = Array.from(W.outF(n)), ms = now() - t, box = h('div', { class: 'twins' });
    ids.forEach((q, i) => {
      let x = CC().y[q] ^ CC().y[p], diff = 0; for (; x; x &= x - 1n) diff++;
      box.append(h('button', { type: 'button', class: 'twin', on: { click: () => pickRobot(q) } }, [portrait(q).sv, h('span', {}, [h('b', { text: robotName(q) }), h('span', { class: 'm', text: CC().age[q] + ' · ' + CT[CC().cty[q]].label + ' · ' + (diff ? diff + ' condition' + (diff > 1 ? 's' : '') + ' different' : 'same conditions') })])]));
    });
    box.append(h('div', { class: 'm', text: 'Scanned all ' + fmt(W.np) + ' patients\' yes planes (XOR + popcount) in ' + ms.toFixed(1) + ' ms. Click one to open their dashboard.' }));
    return box;
  }

  // ========== TAB 2: every claim ==========
  const tcan = $('#tcan'), tov = $('#tov');
  const AX = { 0: { lab: 'calendar', lo: 0, hi: 3650, fmt: v => String(2016 + Math.floor(v / 365.25)) }, 1: { lab: 'age', lo: 0, hi: 105, fmt: v => Math.round(v) + 'y' },
    2: { lab: 'days since joining', lo: 0, hi: 3650, fmt: v => Math.round(v / 365) + 'y' }, 3: { lab: 'paid', lo: 1, hi: 5.6, fmt: v => money(Math.pow(10, v)) }, 4: { lab: 'days', lo: 0, hi: 80, fmt: v => Math.round(v) + 'd' } };
  const T = { ax: 1, ay: 3, col: 0, dx: 255, win: null, W: 0, H: 0, brush: null, pending: 0 };
  const tdx = $('#tdx'); DX.forEach((d, i) => tdx.append(h('option', { value: i, text: d.label })));
  function sizeTerrain() { const r = $('#twrap').getBoundingClientRect(); T.W = Math.max(200, Math.round(r.width * DPR)); T.H = Math.max(160, Math.round(r.height * DPR)); tcan.width = T.W; tcan.height = T.H; tov.setAttribute('viewBox', `0 0 ${T.W / DPR} ${T.H / DPR}`); if (!T.win) resetWin(); }
  function resetWin() { T.win = [AX[T.ax].lo, AX[T.ax].hi, AX[T.ay].lo, AX[T.ay].hi]; }
  const PAD = { l: 46, b: 22 };
  function inner() { return { x: PAD.l * DPR, y: 0, w: T.W - PAD.l * DPR, h: T.H - PAD.b * DPR }; }
  function renderTerrain(full) {
    if (!C) return;
    const key = [T.ax, T.ay, T.col, T.dx, T.win.map(v => v.toFixed(3)).join(','), JSON.stringify([S.terms, S.tall]), S.side, ux, T.W, T.H].join('|');
    const g = tcan.getContext('2d');
    const hit = CACHE.claims.get(key);
    if (hit) { g.clearRect(0, 0, T.W, T.H); g.putImageData(hit.img, PAD.l * DPR, 0); axes(); paintTcap(hit); hud('Every claim', null, 'from memory cache'); return; }
    const I = inner(), stride = full ? 1 : Math.max(1, Math.floor(W.ncl / 2e6));
    const fb = E.wb_fb(I.w, I.h), tb = J.tab || tables();
    const t0 = now();
    E.wb_terrain(T.ax, T.ay, T.win[0], T.win[1], T.win[2], T.win[3], T.col, T.dx, tb.nc, tb.gc, dark() ? 1 : 0, stride);
    const ms = now() - t0, u = W.outU(3);
    const img = new ImageData(new Uint8ClampedArray(new Uint8ClampedArray(W.mem.buffer, (fb) >>> 0, I.w * I.h * 4)), I.w, I.h);
    g.clearRect(0, 0, T.W, T.H); g.putImageData(img, I.x, 0); axes();
    const info = { img, drawn: u[0] * stride, scanned: u[1], ms, stride };
    paintTcap(info);
    if (stride === 1) { CACHE.claims.set(key, info, I.w * I.h * 4, ms); hud('Every claim: ' + fmt(u[1]) + ' lines scanned,', ms); }
    else { hud('Preview (1 line in ' + stride + '),', ms); clearTimeout(T.pending); T.pending = setTimeout(() => renderTerrain(true), 120); }
  }
  function paintTcap(i) { $('#tcap').textContent = (i.stride > 1 ? '≈' : '') + fmt(i.drawn) + ' claim lines drawn' + (i.stride > 1 ? ' (preview)' : '') + ' · every one a pixel\'s worth'; }
  function axes() {
    clear(tov); const I = inner(), w = T.W / DPR, hh = T.H / DPR, il = PAD.l, ib = hh - PAD.b;
    const [x0, x1, y0, y1] = T.win;
    for (let k = 0; k <= 6; k++) { const v = x0 + (x1 - x0) * k / 6, x = il + (w - il) * k / 6; tov.append(s('line', { x1: x, x2: x, y1: ib, y2: ib + 4 }), s('text', { x, y: hh - 6, 'text-anchor': 'middle', text: AX[T.ax].fmt(v) })); }
    for (let k = 0; k <= 5; k++) { const v = y0 + (y1 - y0) * k / 5, y = ib - ib * k / 5; tov.append(s('line', { x1: il - 4, x2: il, y1: y, y2: y }), s('text', { x: il - 6, y: y + 3, 'text-anchor': 'end', text: AX[T.ay].fmt(v) })); }
    if (T.brush) { const b = T.brush; tov.append(s('rect', { class: 'brush', x: Math.min(b[0], b[2]), y: Math.min(b[1], b[3]), width: Math.abs(b[2] - b[0]), height: Math.abs(b[3] - b[1]) })); }
    void I;
  }
  const toData = (px, py) => { const w = T.W / DPR, hh = T.H / DPR - PAD.b; const [x0, x1, y0, y1] = T.win; return [x0 + (x1 - x0) * (px - PAD.l) / (w - PAD.l), y1 - (y1 - y0) * py / hh]; };
  let drag = null;
  tcan.addEventListener('pointerdown', e => { const r = tcan.getBoundingClientRect(); drag = [e.clientX - r.left, e.clientY - r.top]; T.brush = [...drag, ...drag]; tcan.setPointerCapture(e.pointerId); });
  tcan.addEventListener('pointermove', e => { if (!drag) return; const r = tcan.getBoundingClientRect(); T.brush[2] = e.clientX - r.left; T.brush[3] = e.clientY - r.top; axes(); });
  tcan.addEventListener('pointerup', () => { if (!drag) return; drag = null; const b = T.brush; if (Math.abs(b[2] - b[0]) < 4 || Math.abs(b[3] - b[1]) < 4) { T.brush = null; axes(); return; } brushStats(); });
  tcan.addEventListener('dblclick', () => { resetWin(); T.brush = null; play('clear'); renderTerrain(false); });
  tcan.addEventListener('wheel', e => {
    e.preventDefault(); const r = tcan.getBoundingClientRect(), [dx, dy] = toData(e.clientX - r.left, e.clientY - r.top), f = e.deltaY > 0 ? 1.25 : 0.8;
    const [x0, x1, y0, y1] = T.win; T.win = [dx - (dx - x0) * f, dx + (x1 - dx) * f, dy - (dy - y0) * f, dy + (y1 - dy) * f]; T.brush = null;
    play('tick'); renderTerrain(false);
  }, { passive: false });
  for (const [id, k] of [['#tx', 'ax'], ['#ty', 'ay'], ['#tcol', 'col'], ['#tdx', 'dx']]) $(id).addEventListener('change', e => { T[k] = +e.target.value; if (k === 'ax' || k === 'ay') resetWin(); T.brush = null; play('toggle'); renderTerrain(false); });
  function brushStats() {
    const b = T.brush, [ax0, ay1] = toData(Math.min(b[0], b[2]), Math.min(b[1], b[3])), [ax1, ay0] = toData(Math.max(b[0], b[2]), Math.max(b[1], b[3]));
    const t0 = now(); E.wb_brush(T.ax, T.ay, ax0, ax1, ay0, ay1, T.dx); const ms = now() - t0;
    const u = Array.from(W.outU(240)), paid = W.outF(1)[0];
    hud('Box: ' + fmt(u[0]) + ' lines, ' + fmt(u[1]) + ' distinct patients (popcount of a bit plane),', ms);
    play('wave');
    const B = clear($('#bbody'));
    B.append(h('h3', { text: 'Inside the box' }), h('div', { class: 'big', text: fmt(u[0]) + ' lines' }), h('div', { class: 'm', text: fmt(u[1]) + ' distinct patients, exact · ' + money(paid) + ' paid · ' + ms.toFixed(1) + ' ms' }));
    B.append(h('div', { class: 'm', text: 'By place' }), barsSvg(ST.map((x, i) => [x.label, u[2 + i], x.color]).filter(r => r[1])));
    const top = DX.map((d, i) => [d.label, u[32 + i], grpHex(gIdx[d.group])]).filter(r => r[1]).sort((a, b) => b[1] - a[1]).slice(0, 8);
    B.append(h('div', { class: 'm', text: 'Top primary conditions' }), barsSvg(top));
    B.append(h('div', { class: 'm', text: 'Lines per month, 2016–2025' }), sparkSvg(u.slice(100, 220)));
    const hl = R.busters.map(x => [x.label, u[224 + +x.bit], PC('held')]).filter(r => r[1]);
    if (hl.length) B.append(h('div', { class: 'm', text: 'Held lines these patients also have (never counted)' }), barsSvg(hl));
    B.append(h('button', { type: 'button', class: 'act', text: 'Use these ' + fmt(u[1]) + ' patients as the filter', on: { click: () => { S.brushMarked = E.wb_usemark(); S.terms = [{ dx: 'brush', want: true }]; S.side = 0; play('pin'); runFilter(); fillDxPick(); drawLayer(); renderTerrain(false); } } }));
  }

  // ========== TAB 3: referral web (providers as small charts, links as moves) ==========
  const wcan = $('#wcan');
  const WB3 = { W: 0, H: 0, data: null, sel: -1, hover: -1, anim: 0, raf: 0, nodes: null };
  function sizeWeb() { const r = $('#wwrap').getBoundingClientRect(); WB3.W = Math.max(200, Math.round(r.width * DPR)); WB3.H = Math.max(160, Math.round(r.height * DPR)); wcan.width = WB3.W; wcan.height = WB3.H; layoutWeb(); }
  function layoutWeb() {
    const lon = CT.map(c => +c.lon), lat = CT.map(c => +c.lat), l0 = Math.min(...lon), l1 = Math.max(...lon), a0 = Math.min(...lat), a1 = Math.max(...lat);
    const w = WB3.W, hh = WB3.H, m = 70 * DPR, sc = Math.min((w - 2 * m) / (l1 - l0), (hh - 2 * m) / (a1 - a0) * 1.0);
    const cx = CT.map(c => (w - (l1 - l0) * sc) / 2 + (+c.lon - l0) * sc), cy = CT.map(c => (hh + (a1 - a0) * sc) / 2 - (+c.lat - a0) * sc);
    // counties keep their map places but push apart until their rings don't overlap (a few relaxation passes)
    const need = 128 * DPR;
    for (let it = 0; it < 200; it++) {
      for (let a = 0; a < NC; a++) for (let b = a + 1; b < NC; b++) {
        const dx = cx[b] - cx[a], dy = cy[b] - cy[a], d = Math.hypot(dx, dy) || 1;
        if (d < need) { const f = (need - d) / 2 / d; cx[a] -= dx * f; cy[a] -= dy * f; cx[b] += dx * f; cy[b] += dy * f; }
      }
      for (let c = 0; c < NC; c++) { cx[c] = Math.max(m, Math.min(w - m, cx[c])); cy[c] = Math.max(m, Math.min(hh - m, cy[c])); }
    }
    // providers: a ring per county, one sector per place, slots spread inside the sector
    const nodes = [];
    for (let v = 0; v < NPROV; v++) {
      const st = Math.floor(v / (NC * PPC)), c = Math.floor(v / PPC) % NC, sl = v % PPC;
      const inner = ['ER', 'Hospital'].includes(ST[st].band), kinds = ST.map((x, i) => i).filter(i => i !== W.sIdx.home && ['ER', 'Hospital'].includes(ST[i].band) === inner), pos = kinds.indexOf(st);
      const ang = -Math.PI / 2 + 2 * Math.PI * (pos + (sl + 0.5) / PPC) / kinds.length, rr = (inner ? 20 : 44) * DPR;
      nodes.push({ x: cx[c] + Math.cos(ang) * rr, y: cy[c] + Math.sin(ang) * rr, st, c });
    }
    WB3.nodes = nodes; WB3.cx = cx; WB3.cy = cy;
  }
  function webKey() { return [$('#y0').value, $('#y1').value, $('#gap').value, $('#maxe').value, JSON.stringify([S.terms, S.tall]), S.side].join('|'); }
  async function refreshWeb() {
    const y0 = Math.min(+$('#y0').value, +$('#y1').value), y1 = Math.max(+$('#y0').value, +$('#y1').value);
    $('#yl').textContent = (2016 + y0) + (y1 !== y0 ? '–' + (2016 + y1) : '');
    const k = webKey(); let d = CACHE.web.get(k), src = 'from memory cache';
    if (!d && !S.terms.some(t => t.dx === 'brush')) { d = await CACHE.web.fromDisk(k); src = 'from disk cache (IndexedDB)'; }
    if (d) hud('Referral web', null, src);
    else {
      const t0 = now(), d0 = Math.round(y0 * 365.25), d1 = Math.round((y1 + 1) * 365.25) - 1;
      const e = E.wb_links(d0, d1, +$('#gap').value, +$('#maxe').value, 1), u = W.outU(8 + e * 3), links = u[1];
      const edges = Array.from(u.slice(8, 8 + e * 3));
      const pvp = E.wb_provstats(d0, d1), pv = Array.from(new Uint32Array(W.mem.buffer, (pvp) >>> 0, NPROV * (NG + 1)));   // pointer first: the call can grow memory
      const ms = now() - t0;
      d = { edges, links, pv, ms, d0, d1 };
      CACHE.web.set(k, d, edges.length * 4 + pv.length * 4, ms);
      hud('Referral web: ' + fmt(links) + ' moves counted from every claim,', ms);
    }
    WB3.data = d;
    $('#wcap').textContent = fmt(d.links) + ' moves between providers · strongest ' + fmt(d.edges.length / 3) + ' drawn · each provider is a little chart of the conditions it treats';
    paintWebSide(); kickWeb();
  }
  for (const id of ['#y0', '#y1', '#gap', '#maxe']) $(id).addEventListener(id.startsWith('#y') ? 'input' : 'change', () => { play('tick'); refreshWeb(); });
  function drawWeb() {
    WB3.raf = 0;
    if (!WB3.data || S.tab !== 'web') return;
    const g = wcan.getContext('2d'), d = WB3.data, N = WB3.nodes, w = WB3.W, hh = WB3.H;
    g.clearRect(0, 0, w, hh);
    const ink = getComputedStyle(document.body).getPropertyValue('--ink'), muted = getComputedStyle(document.body).getPropertyValue('--muted');
    // counties
    g.font = (11 * DPR) + 'px ' + getComputedStyle(document.body).fontFamily; g.textAlign = 'center';
    for (let c = 0; c < NC; c++) { g.beginPath(); g.arc(WB3.cx[c], WB3.cy[c], 62 * DPR, 0, 7); g.fillStyle = dark() ? 'rgba(125,211,252,0.04)' : 'rgba(120,90,40,0.05)'; g.fill(); }
    // links: curved, width by moves, dashes flow from the first provider to the second
    const E3 = d.edges, nE = E3.length / 3; let mx = 1; for (let i = 0; i < nE; i++) mx = Math.max(mx, E3[i * 3 + 2]);
    const focus = WB3.sel >= 0 ? WB3.sel : WB3.hover;
    g.lineCap = 'round';
    for (let i = 0; i < nE; i++) {
      const a = E3[i * 3], b = E3[i * 3 + 1], wt = E3[i * 3 + 2], A = N[a], B = N[b];
      const on = focus < 0 || a === focus || b === focus, cross = A.c !== B.c;
      g.strokeStyle = ST[A.st].color; g.globalAlpha = on ? (focus >= 0 ? 0.85 : (cross ? 0.45 : 0.2) + 0.5 * Math.sqrt(wt / mx)) : 0.03;
      g.lineWidth = (cross ? 0.9 : 0.4) * (1 + 3 * Math.sqrt(wt / mx)) * DPR;
      if (!calm() && on) { g.setLineDash([4 * DPR, 7 * DPR]); g.lineDashOffset = -WB3.anim * DPR; } else g.setLineDash([]);
      const mxp = (A.x + B.x) / 2 + (B.y - A.y) * 0.18, myp = (A.y + B.y) / 2 - (B.x - A.x) * 0.18;
      g.beginPath(); g.moveTo(A.x, A.y); g.quadraticCurveTo(mxp, myp, B.x, B.y); g.stroke();
    }
    g.setLineDash([]); g.globalAlpha = 1;
    // providers: a dot in the colour of its kind of care. The busiest hubs (and whatever is in focus) open into a small
    // chart: petals are the conditions it treats, by group, so the map is also a chart of what each hub does.
    if (!d.hubs) {
      const score = v => d.pv[v * (NG + 1) + NG] * (N[v].st === W.sIdx.clinic ? 0.15 : 1);
      d.hubs = new Set(Array.from({ length: NPROV }, (_, v) => v).filter(v => d.pv[v * (NG + 1) + NG]).sort((a, b) => score(b) - score(a)).slice(0, 48));
    }
    let pmax = 1; for (let v = 0; v < NPROV; v++) pmax = Math.max(pmax, d.pv[v * (NG + 1) + NG]);
    for (let v = 0; v < NPROV; v++) {
      const n = N[v], tot = d.pv[v * (NG + 1) + NG]; if (!tot) continue;
      const near = focus >= 0 && (v === focus || linked(v, focus)), dim = focus >= 0 && !near;
      const open = v === focus || (focus < 0 && d.hubs.has(v)) || (near && d.hubs.has(v));
      const R0 = (open ? 6 + 7 * Math.sqrt(tot / pmax) : 1.6 + 2.6 * Math.log(1 + tot) / Math.log(1 + pmax)) * DPR;
      g.globalAlpha = dim ? 0.18 : 1;
      if (open) {
        let sum = 0; for (let k = 0; k < NG; k++) sum += d.pv[v * (NG + 1) + k];
        let a0 = -Math.PI / 2;
        g.beginPath(); g.arc(n.x, n.y, R0 + 1.5 * DPR, 0, 7); g.fillStyle = dark() ? 'rgba(11,16,32,.85)' : 'rgba(255,253,248,.9)'; g.fill();
        for (let k = 0; k < NG; k++) {
          const q = d.pv[v * (NG + 1) + k]; if (!q) continue; const da = 2 * Math.PI * q / sum;
          g.beginPath(); g.moveTo(n.x, n.y); g.arc(n.x, n.y, R0 * (0.55 + 0.6 * Math.sqrt(q / sum)), a0 + 0.02, a0 + da - 0.02); g.closePath(); g.fillStyle = grpHex(k); g.fill(); a0 += da;
        }
        g.beginPath(); g.arc(n.x, n.y, R0 * 0.32, 0, 7); g.fillStyle = ST[n.st].color; g.fill();
      } else { g.beginPath(); g.arc(n.x, n.y, R0, 0, 7); g.fillStyle = ST[n.st].color; g.globalAlpha = dim ? 0.15 : 0.75; g.fill(); }
      if (v === focus) { g.globalAlpha = 1; g.beginPath(); g.arc(n.x, n.y, R0 + 5 * DPR, 0, 7); g.strokeStyle = ink; g.lineWidth = 2 * DPR; g.stroke(); }
    }
    g.globalAlpha = 1;
    g.font = '600 ' + (11 * DPR) + 'px ' + getComputedStyle(document.body).fontFamily; g.lineWidth = 3 * DPR; g.strokeStyle = getComputedStyle(document.body).getPropertyValue('--bg');
    for (let c = 0; c < NC; c++) { const y = WB3.cy[c] - 64 * DPR; g.strokeText(CT[c].label, WB3.cx[c], y); g.fillStyle = muted; g.fillText(CT[c].label, WB3.cx[c], y); }
    if (!calm()) { WB3.anim = (WB3.anim + 0.6) % 1100; WB3.raf = setTimeout(() => requestAnimationFrame(drawWeb), 33); }
  }
  function kickWeb() { if (WB3.raf) { clearTimeout(WB3.raf); WB3.raf = 0; } requestAnimationFrame(drawWeb); }
  function linked(v, f) { const E3 = WB3.data.edges; for (let i = 0; i < E3.length; i += 3) if ((E3[i] === v && E3[i + 1] === f) || (E3[i] === f && E3[i + 1] === v)) return true; return false; }
  function webHit(e) {
    const r = wcan.getBoundingClientRect(), x = (e.clientX - r.left) * DPR, y = (e.clientY - r.top) * DPR; let best = -1, bd = (14 * DPR) ** 2;
    if (!WB3.data) return -1;
    WB3.nodes.forEach((n, v) => { if (!WB3.data.pv[v * (NG + 1) + NG]) return; const dd = (n.x - x) ** 2 + (n.y - y) ** 2; if (dd < bd) { bd = dd; best = v; } });
    return best;
  }
  wcan.addEventListener('mousemove', e => {
    const v = webHit(e); if (v !== WB3.hover) { WB3.hover = v; if (calm()) kickWeb(); }
    if (v < 0) { untip(); return; }
    const pv = WB3.data.pv;
    tip(e, [h('b', { text: provName(v) }), h('div', { class: 'm', text: fmt(pv[v * (NG + 1) + NG]) + ' patients seen · petals are conditions by group · click to open' })]);
  });
  wcan.addEventListener('mouseleave', () => { WB3.hover = -1; untip(); if (calm()) kickWeb(); });
  wcan.addEventListener('click', e => { const v = webHit(e); WB3.sel = v === WB3.sel ? -1 : v; play(v < 0 ? 'close' : 'pin'); paintWebSide(); kickWeb(); });
  function paintWebSide() {
    const B = clear($('#wbody')), d = WB3.data; if (!d) return;
    if (WB3.sel < 0) {
      B.append(h('h3', { text: 'Referral web' }), h('div', { class: 'm', text: 'Each provider sits in its county: hospitals and ERs on the inner ring, community care on the outer. The busiest 48 hubs open into a small chart of the conditions they treat (petals, coloured by group). Lines are patients moving from one provider to the next within the window (clinic-to-clinic hops left out); dashes run the way they moved. Click any dot to open it.' }));
      const tot = new Array(NG).fill(0); for (let v = 0; v < NPROV; v++) for (let k = 0; k < NG; k++) tot[k] += d.pv[v * (NG + 1) + k];
      B.append(h('div', { class: 'm', text: 'Claims by condition group' }), barsSvg(GR.map((g, k) => [g.label, tot[k], grpHex(k)]).sort((a, b) => b[1] - a[1])));
      const kind = new Array(NS).fill(0); for (let v = 0; v < NPROV; v++) kind[Math.floor(v / (NC * PPC))] += d.pv[v * (NG + 1) + NG];
      B.append(h('div', { class: 'm', text: 'Patient-visits by kind of care (dot colours)' }), barsSvg(ST.map((x, i) => [x.label, kind[i], x.color]).filter(r => r[1]).sort((a, b) => b[1] - a[1])));
      return;
    }
    const v = WB3.sel, t0 = now(); E.wb_provmonths(v); const ms = now() - t0;
    const months = Array.from(W.outU(120)), pm = Array.from(W.outF(120));
    B.append(h('h3', { text: provName(v) }), h('div', { class: 'big', text: fmt(d.pv[v * (NG + 1) + NG]) + ' patients' }), h('div', { class: 'm', text: money(pm.reduce((a, b) => a + b, 0)) + ' paid over ten years · ' + ms.toFixed(1) + ' ms for this panel' }));
    B.append(h('div', { class: 'm', text: 'Kept claims per month, 2016–2025' }), sparkSvg(months));
    B.append(h('div', { class: 'm', text: 'Conditions treated' }), barsSvg(GR.map((g, k) => [g.label, d.pv[v * (NG + 1) + k], grpHex(k)]).filter(r => r[1]).sort((a, b) => b[1] - a[1])));
    const outs = [], ins = []; const E3 = d.edges;
    for (let i = 0; i < E3.length; i += 3) { if (E3[i] === v) outs.push([provName(E3[i + 1]), E3[i + 2], ST[Math.floor(E3[i + 1] / (NC * PPC))].color]); if (E3[i + 1] === v) ins.push([provName(E3[i]), E3[i + 2], ST[Math.floor(E3[i] / (NC * PPC))].color]); }
    if (outs.length) B.append(h('div', { class: 'm', text: 'Where its patients went next' }), barsSvg(outs.sort((a, b) => b[1] - a[1]).slice(0, 6)));
    if (ins.length) B.append(h('div', { class: 'm', text: 'Where they came from' }), barsSvg(ins.sort((a, b) => b[1] - a[1]).slice(0, 6)));
  }

  // ---------- small charts used by the side panels and the layer ----------
  function barsSvg(rows) {
    const mx = Math.max(1, ...rows.map(r => r[1])), hgt = rows.length * 15 + 2, svg = s('svg', { viewBox: `0 0 290 ${hgt}` });
    rows.forEach(([lab, v, col], i) => svg.append(s('text', { x: 0, y: i * 15 + 11, text: lab.length > 26 ? lab.slice(0, 25) + '…' : lab }), s('rect', { x: 128, y: i * 15 + 3, width: Math.max(1, 98 * v / mx), height: 10, fill: col, rx: 2 }), s('text', { class: 'm', x: 232, y: i * 15 + 11, text: fmt(v) })));
    return svg;
  }
  function sparkSvg(vals) {
    const mx = Math.max(1, ...vals), svg = s('svg', { viewBox: '0 0 270 44' }), pts = vals.map((v, i) => (i * 270 / (vals.length - 1)).toFixed(1) + ',' + (40 - 36 * v / mx).toFixed(1));
    svg.append(s('path', { d: 'M0,40 L' + pts.join(' L') + ' L270,40 Z', fill: 'var(--accent)', 'fill-opacity': 0.15 }), s('path', { d: 'M' + pts.join(' L'), fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.4 }));
    return svg;
  }

  // ========== THE SEMANTIC LAYER (left pop-out): tall + star + graph, drawn from rows and the engine's profile ==========
  const layerEl = $('#layer'), lsvg = $('#lsvg');
  let PROF = null;
  async function profile() {
    let p = CACHE.layer.get('profile'); if (p) return p;
    p = await CACHE.layer.fromDisk('profile'); if (p) return p;
    const t0 = now(); E.wb_profile(); p = Array.from(W.outU(600)); CACHE.layer.set('profile', p, 2400, now() - t0); return p;
  }
  const LPOS = {   // where each object sits in the 400 x 900 drawing; the objects themselves are rows/layer.csv
    tall: (i) => ({ x: 8, y: 32 + i * 36, w: 262, h: 31 }),
    star: { 's.fact': [150, 436, 110, 54], 's.patient': [12, 380, 112, 52], 's.cond': [276, 380, 112, 52], 's.place': [12, 504, 112, 52], 's.prov': [276, 504, 112, 52], 's.day': [150, 540, 110, 50] },
    graph: (i) => ({ x: 8 + i * 130, y: 640, w: 122, h: 122 })
  };
  function objBox(o, idx) {
    if (o.kind === 'tall') return LPOS.tall(idx.tall++);
    if (o.kind === 'star') { const [x, y, w, hh] = LPOS.star[o.id]; return { x, y, w, h: hh }; }
    return LPOS.graph(idx.graph++);
  }
  async function drawLayer() {
    if (!C) return;
    PROF = await profile();
    const P = PROF; clear(lsvg);
    const sec = (y, t) => lsvg.append(s('text', { class: 'sec', x: 10, y, text: t }));
    sec(24, 'Tall rows: one row per fact (entity · attribute · value · origin)'); sec(366, 'Star: fact + dimensions'); sec(626, 'Graphs: nodes and links from the same rows');
    const idx = { tall: 0, graph: 0 }, box = {}, gL = s('g'), gO = s('g');
    lsvg.append(gL, gO);
    for (const o of R.layer) {
      const b = objBox(o, idx); box[o.id] = b;
      const g = s('g', { class: 'obj', 'data-id': o.id, tabindex: 0, role: 'button', 'aria-label': o.label + ': ' + o.about });
      g.append(s('rect', { class: 'box', x: b.x, y: b.y, width: b.w, height: b.h, rx: ux === 'glass' ? 9 : 2 }));
      g.append(s('text', { x: b.x + 6, y: b.y + 12, text: o.label }));
      miniViz(g, o, b, P);
      g.addEventListener('mouseenter', () => focusObj(o.id, true)); g.addEventListener('mouseleave', () => focusObj(o.id, false));
      g.addEventListener('focus', () => focusObj(o.id, true)); g.addEventListener('blur', () => focusObj(o.id, false));
      g.addEventListener('click', e => { if (!e.target.closest('.bar')) useObj(o); });
      g.addEventListener('keydown', e => { if (e.key === 'Enter') useObj(o); });
      gO.append(g);
    }
    // connection lines (rows/layer_links.csv): curved in Glass, elbows in Workbench
    for (const l of R.layer_links) {
      const a = box[l.from], b = box[l.to]; if (!a || !b) continue;
      let d;
      const ax = a.x + a.w, ay = a.y + a.h / 2;
      if (l.from.startsWith('t.')) {   // tall rows leave on the right and run down a bus to the star
        const bx = b.x + b.w / 2, by = b.y, busX = 286 + (R.layer.findIndex(o => o.id === l.from) % 8) * 12;
        d = ux === 'glass' ? `M${ax},${ay} C${busX},${ay} ${busX},${by - 40} ${bx},${by}` : `M${ax},${ay} H${busX} V${by - 10} H${bx} V${by}`;
      } else {
        const x1 = a.x + a.w / 2, y1 = a.y + a.h / 2, x2 = b.x + b.w / 2, y2 = b.y + (b.y > a.y ? 0 : b.h);
        d = ux === 'glass' ? `M${x1},${y1} C${x1},${(y1 + y2) / 2} ${x2},${(y1 + y2) / 2} ${x2},${y2}` : `M${x1},${y1} V${(y1 + y2) / 2} H${x2} V${y2}`;
      }
      const p = s('path', { class: 'ln', d, 'data-a': l.from, 'data-b': l.to }), t = s('text', { class: 'll', 'data-a': l.from, 'data-b': l.to, text: l.label });
      gL.append(p);
      const m = p.getPointAtLength ? null : null; void m;
      gL.append(t);
      requestAnimationFrame(() => { try { const L = p.getTotalLength(), q = p.getPointAtLength(L / 2); t.setAttribute('x', q.x + 3); t.setAttribute('y', q.y - 2); } catch (e) { /* not rendered yet */ } });
    }
    lsvg.append(s('text', { class: 'sec', x: 10, y: 790, text: 'Who uses what' }));
    TABS.forEach((t, i) => {
      const uses = t.uses.split(' '), y = 806 + i * 26;
      const g = s('g', { class: 'obj', 'data-tab': t.tab });
      g.append(s('rect', { class: 'box', x: 8, y, width: 384, height: 22, rx: ux === 'glass' ? 9 : 2 }), s('text', { x: 16, y: y + 15, text: t.icon + ' ' + t.label }), s('text', { class: 'm', x: 190, y: y + 15, text: uses.length + ' objects · ' + t.cache.split(' ')[0] + ' ' + t.cache.split(' ')[1] + '…' }));
      g.addEventListener('mouseenter', () => { lsvg.classList.add('dim'); uses.forEach(id => lsvg.querySelector(`.obj[data-id="${id}"]`)?.classList.add('on')); g.classList.add('on'); });
      g.addEventListener('mouseleave', () => { lsvg.classList.remove('dim'); lsvg.querySelectorAll('.obj.on').forEach(x => x.classList.remove('on')); });
      g.addEventListener('click', () => switchTab(t.tab));
      lsvg.append(g);
    });
    markLayerTab();
    for (const f of HOOK.layer) f(box);
  }
  function markLayerTab() { lsvg.querySelectorAll('[data-tab]').forEach(g => g.querySelector('rect').setAttribute('stroke', g.dataset.tab === S.tab ? 'var(--accent)' : 'var(--line)')); }
  function miniViz(g, o, b, P) {
    const x = o.kind === 'tall' ? b.x + 132 : b.x + 6, y = o.kind === 'tall' ? b.y + 4 : b.y + 17, w = o.kind === 'tall' ? b.w - 138 : b.w - 12, hh = o.kind === 'tall' ? b.h - 8 : b.h - 22;
    const sm = o.kind === 'tall' ? null : s('text', { class: 'm', x: b.x + 6, y: b.y + b.h - 4 });
    const bars = (vals, cols, click) => { const mx = Math.max(1, ...vals), bw = w / vals.length; vals.forEach((v, i) => { const r = s('rect', { class: click ? 'bar' : '', x: x + i * bw + 0.5, y: y + hh - hh * v / mx, width: Math.max(0.8, bw - 1), height: Math.max(0.5, hh * v / mx), fill: cols[i] }); if (click) { r.addEventListener('click', () => click(i)); r.append(s('title', { text: click.label(i) + ': ' + fmt(v) })); } g.append(r); }); };
    const spark = vals => { const mx = Math.max(1, ...vals); g.append(s('path', { d: 'M' + vals.map((v, i) => (x + i * w / (vals.length - 1)).toFixed(1) + ',' + (y + hh - hh * v / mx).toFixed(1)).join(' L'), fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.2 })); };
    const stat = o.stat;
    if (stat === 'place') bars(ST.map((x, i) => P[i]).slice(1), ST.slice(1).map(x => x.color));
    else if (stat === 'dx') {
      const ord = DX.map((d, i) => i).sort((a, b2) => P[16 + b2] - P[16 + a]);
      const fn = i => { setDx(ord[i]); switchTab('map'); }; fn.label = i => DX[ord[i]].label;
      bars(ord.map(i => P[16 + i]), ord.map(i => grpHex(gIdx[DX[i].group])), o.id === 's.cond' || o.id === 't.claim.dx' ? fn : null);
    } else if (stat === 'paid') bars(P.slice(224, 248), new Array(24).fill('var(--accent)'));
    else if (stat === 'month') spark(P.slice(80, 200));
    else if (stat === 'held') bars(P.slice(248, 254), new Array(6).fill(PC('held')));
    else if (stat === 'age') bars(P.slice(200, 222), new Array(22).fill('var(--accent)'));
    else if (stat === 'county') bars(P.slice(256, 256 + NC), new Array(NC).fill('var(--accent)'));
    else if (stat === 'planes') {   // per condition: yes / known no / don't know / held as a stacked column
      const bw = w / ND;
      for (let d = 0; d < ND; d++) {
        const yes = P[300 + d], kn = P[364 + d], held = P[428 + d], unk = W.np - kn - held, parts = [[yes, PC('yes')], [kn - yes, dark() ? '#334155' : '#d6d3d1'], [unk, PC('unk')], [held, PC('held')]];
        let yy = y + hh;
        for (const [v, col] of parts) { const hgt = hh * v / W.np; if (hgt <= 0) continue; yy -= hgt; g.append(s('rect', { x: x + d * bw, y: yy, width: Math.max(0.8, bw - 0.6), height: Math.max(hgt, v ? 0.6 : 0), fill: col })); }
      }
    } else if (stat === 'tall') { const t = HOOK.tallMini && HOOK.tallMini(); if (t) bars(t, new Array(t.length).fill('var(--accent)')); }
    else if (stat === 'claims') { g.append(s('text', { x: b.x + b.w / 2, y: b.y + 36, 'text-anchor': 'middle', 'font-size': 15, text: fmt(W.ncl) })); }
    else if (stat === 'providers') {
      if (o.kind === 'graph') miniRef(g, b); else g.append(s('text', { x: b.x + b.w / 2, y: b.y + 36, 'text-anchor': 'middle', 'font-size': 15, text: fmt(NPROV) }));
    }
    if (o.viz === 'mini-net' && o.stat === 'dx') { clearKids(g, 2); miniDx(g, b); }
    if (o.viz === 'mini-flow') { clearKids(g, 2); miniFlow(g, b); }
    if (sm && o.shows === 'fact') { sm.textContent = 'one row per claim line'; g.append(sm); }
  }
  function clearKids(g, keep) { while (g.childNodes.length > keep) g.removeChild(g.lastChild); }
  function miniDx(g, b) {
    if (!MAP) return; const cx = b.x + b.w / 2, cy = b.y + b.h / 2 + 6, r = b.w / 2 - 14, N = Math.max(1, MAP.cohort);
    for (let i = 0; i < ND; i++) { if (!MAP.yes[i] && i !== S.dx) continue; const x = cx + MAP.pos[i * 2] * r, y = cy + MAP.pos[i * 2 + 1] * r * 0.8; g.append(s('line', { x1: cx, y1: cy, x2: x, y2: y, stroke: 'var(--line)' }), s('circle', { cx: x, cy: y, r: i === S.dx ? 4 : 1 + 4 * Math.sqrt(MAP.yes[i] / N), fill: grpHex(gIdx[DX[i].group]) })); }
  }
  function miniFlow(g, b) {
    const X = r => b.x + 8 + (b.w - 16) * r.x, Y = r => b.y + 20 + (b.h - 28) * r.y, by = Object.fromEntries(JN.map(r => [r.node, r]));
    for (const t of R.transitions) { if (t.group) continue; const a = by[t.from], c = by[t.to]; g.append(s('line', { x1: X(a), y1: Y(a), x2: X(c), y2: Y(c), stroke: 'var(--line)', 'stroke-width': 0.4 + +t.weight * 0.12 })); }
    for (const r of JN) if (r.band !== 'After') g.append(s('circle', { cx: X(r), cy: Y(r), r: 3, fill: (ST.find(x => x.setting === r.node) || {}).color || '#888' }));
  }
  function miniRef(g, b) {
    const d = WB3.data; if (!d || !WB3.nodes) { g.append(s('text', { class: 'm', x: b.x + 8, y: b.y + 60, text: 'opens with the' }), s('text', { class: 'm', x: b.x + 8, y: b.y + 72, text: 'referral web tab' })); return; }
    const xs = WB3.nodes.map(n => n.x), ys = WB3.nodes.map(n => n.y), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const X = v => b.x + 6 + (b.w - 12) * (WB3.nodes[v].x - x0) / (x1 - x0 || 1), Y = v => b.y + 18 + (b.h - 24) * (WB3.nodes[v].y - y0) / (y1 - y0 || 1);
    for (let i = 0; i < Math.min(d.edges.length, 600); i += 3) g.append(s('line', { x1: X(d.edges[i]), y1: Y(d.edges[i]), x2: X(d.edges[i + 1]), y2: Y(d.edges[i + 1]), stroke: ST[WB3.nodes[d.edges[i]].st].color, 'stroke-opacity': 0.35, 'stroke-width': 0.5 }));
  }
  function focusObj(id, on) {
    lsvg.classList.toggle('dim', on);
    lsvg.querySelectorAll('.obj.on, .obj.near, path.ln.on, text.ll.on').forEach(e => e.classList.remove('on', 'near'));
    const xp = $('#xpath');
    if (!on) { xp.classList.remove('on'); $('#ltip').textContent = ''; return; }
    const o = R.layer.find(r => r.id === id);
    lsvg.querySelector(`.obj[data-id="${id}"]`).classList.add('on');
    lsvg.querySelectorAll(`[data-a="${id}"], [data-b="${id}"]`).forEach(e => { e.classList.add('on'); const other = e.dataset.a === id ? e.dataset.b : e.dataset.a; lsvg.querySelector(`.obj[data-id="${other}"]`)?.classList.add('near'); });
    const users = TABS.filter(t => t.uses.split(' ').includes(id));
    $('#ltip').textContent = o.about + (users.length ? ' · used by: ' + users.map(t => t.label).join(', ') : '');
    play('mark', { v: 0.5 });
    // a line from the object to the view that uses it, if it's on screen now
    const tgt = users.find(t => t.tab === S.tab) ? $('#v-' + S.tab + ' .dxmap, #v-' + S.tab + ' .twrap') : null;
    const src = lsvg.querySelector(`.obj[data-id="${id}"] rect`);
    if (tgt && src && layerEl.dataset.open === 'true') {
      const a = src.getBoundingClientRect(), b = tgt.getBoundingClientRect(), x1 = a.right, y1 = a.top + a.height / 2, x2 = Math.max(b.left + 30, layerEl.getBoundingClientRect().right + 30), y2 = b.top + 40;
      xp.setAttribute('d', `M${x1},${y1} C${x1 + 80},${y1} ${x2 - 80},${y2} ${x2},${y2}`); xp.classList.add('on');
    } else xp.classList.remove('on');
  }
  function useObj(o) {
    const users = TABS.filter(t => t.uses.split(' ').includes(o.id));
    play('snap');
    if (users.length && !users.some(t => t.tab === S.tab)) switchTab(users[0].tab);
  }
  function setLayer(open) {
    layerEl.dataset.open = open; $('#layerhandle').setAttribute('aria-expanded', open); document.body.dataset.layer = open ? 'open' : 'closed';
    localStorage.setItem('wreck-layer', open ? '1' : '0'); play(open ? 'open' : 'close');
    if (ux === 'bench') setTimeout(() => { if (C) redrawAll(); }, 360);
  }
  $('#layerhandle').addEventListener('click', () => setLayer(layerEl.dataset.open !== 'true'));
  // Glass floats over the views, so a press outside it tucks it away (rows/ux.csv drawer = over); Workbench pushes, so it stays
  $('main').addEventListener('pointerdown', () => { if (UX[ux].drawer === 'over' && layerEl.dataset.open === 'true') setLayer(false); });

  // ---------- tooltip ----------
  const tipEl = $('#tip');
  function tip(ev, kids) { clear(tipEl).append(...kids.filter(Boolean)); tipEl.classList.add('on'); const x = Math.min(window.innerWidth - 310, ev.clientX + 14), y = Math.min(window.innerHeight - 90, ev.clientY + 14); tipEl.style.left = x + 'px'; tipEl.style.top = y + 'px'; }
  function untip() { tipEl.classList.remove('on'); }

  // ---------- header controls ----------
  document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => { play('toggle'); applyUX(b.dataset.ux); }));
  $('#cachebtn').addEventListener('click', () => { const L = $('#ledger'); L.hidden = !L.hidden; $('#cachebtn').setAttribute('aria-expanded', !L.hidden); play(L.hidden ? 'close' : 'open'); paintLedger(); });
  scaleSel.addEventListener('change', async () => {
    localStorage.setItem('wreck-scale', scaleSel.value); S.robot = -1; S.terms = []; S.side = 4; MAP = null; WB3.data = null; WB3.sel = -1;
    if (await generate()) { runFilter(true); fillDxPick(); refreshTab(true); drawLayer(); }
  });
  document.addEventListener('keydown', e => {
    if (e.target.closest('input, select, textarea')) return;
    if (e.key === 'l' || e.key === 'L') setLayer(layerEl.dataset.open !== 'true');
    else if (e.key >= '1' && e.key <= '3') switchTab(TABS[+e.key - 1].tab);
    else if ((e.key === 's' || e.key === 'S') && S.robot >= 0 && S.tab === 'map') toggleSheet();
    else if (e.key === 'Escape') { if (layerEl.dataset.open === 'true') setLayer(false); else if (S.sheet && S.robot >= 0) toggleSheet(false); else if (S.robot >= 0) { S.robot = -1; paintCard(); drawMap(); kick(); } }
  });
  let rz = 0; window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { paintTabs(); if (C) redrawAll(); }, 120); });
  const mq = window.matchMedia('(prefers-reduced-motion: reduce)'); const setCalm = () => document.body.classList.toggle('calm', mq.matches || !!(window.FEEL && FEEL.less)); setCalm(); mq.addEventListener && mq.addEventListener('change', setCalm);
  document.querySelectorAll('.sidehandle').forEach(b => b.addEventListener('click', () => { const a = b.parentElement, o = a.dataset.open !== 'true'; a.dataset.open = o; b.setAttribute('aria-expanded', o); play(o ? 'open' : 'close'); setTimeout(() => { if (C) refreshTab(false); }, 320); }));

  // ---------- go ----------
  applyUX(ux);
  if (localStorage.getItem('wreck-layer') !== '0') { layerEl.dataset.open = 'true'; $('#layerhandle').setAttribute('aria-expanded', 'true'); document.body.dataset.layer = 'open'; }
  if (await generate()) {
    $('#jclock').value = J.cal; $('#jacute').disabled = !!J.cal; $('#jn').value = J.n; $('#jdraw').value = J.draw; $('#jwho').value = J.who;
    for (const v of R.clock.find(r => r.key === 'speeds').value.split('|')) $('#jspeed').append(h('option', { value: v, text: v === '1' ? '1×' : (+v < 1 ? '1/' + (1 / +v) : v) + '×' }));
    $('#jspeed').value = '1';
    runFilter(true); fillDxPick(); await refreshMap(true); drawLayer();
    J.u = vToU(0); J.jump = true;
    if (!calm()) setTimeout(() => setPlay(true), 600);
    // warm the referral web quietly so the layer's third graph has its data
    setTimeout(async () => { if (!WB3.data) { const was = S.tab; S.tab = 'web'; sizeWeb(); await refreshWeb(); S.tab = was; drawLayer(); J.last = 0; kick(); } }, 1500);
  }
  window.WRECK = { W, S, J, CACHE, T, WB3, R, HOOK, money, robotName, CC, DX, ST, JN, NS, fmt, h, s, clear, play, calm, tip, untip, afterFilter, refreshMap, redrawAll, drawMap, drawJBg, paintCard, drawLayer, focusObj, kick, setPlay, toggleSheet, refreshTab, stepRobot, nodeXY: n => nodeXY(n), jdpr: () => DPR, ux: () => ux, counts: () => counts, map: () => MAP, drawNow: () => { J.last = 0; frame(performance.now()); const gl = jgl.getContext("webgl2"); if (gl) gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); }, switchTab, setDx, pickRobot, applyUX, setLayer, runFilter, profile };
  window.dispatchEvent(new Event('wreck-ready'));
})().catch(e => { const l = document.getElementById('ln'); if (l) l.textContent = 'Could not start: ' + e.message; console.error(e); });
