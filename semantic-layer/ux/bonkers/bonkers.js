// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Bonkers: a century of invented robot care on one page. Everything it draws is a sum over the rolls
// (window.BONKERS_DATA), and everything it says comes from rows (window.BONKERS_ROWS). Every chart is a control:
// marks inside tooltips are filters too.
(function () {
  'use strict';
  const R = window.BONKERS_ROWS, DATA = window.BONKERS_DATA;
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const NS = 'http://www.w3.org/2000/svg';
  const calm = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const play = (cue, p) => { try { window.FEEL && FEEL.play(cue, p); } catch (e) { /* sound is optional */ } };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const fmt = v => v >= 1e9 ? (v / 1e9).toFixed(1) + 'B' : v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : v >= 1e3 ? (v / 1e3).toFixed(1) + 'k' : v >= 10 ? Math.round(v) + '' : v.toFixed(v < 1 ? 2 : 1);
  const money = v => '$' + fmt(v);

  // ---------- dictionaries and rows ----------
  const DI = DATA.dicts, YEARS = DI.year, Y0 = YEARS[0], NY = YEARS.length;
  const S = {}, SET = DI.setting.map((id, i) => { const r = R.settings.find(x => x.setting === id); S[id] = i; return Object.assign({i}, r); });
  const HOME = S.home, DEATH = S.death, HOME_END = SET.length;           // home appears twice: where episodes start and where they end
  const DX = DI.dx.map((id, i) => Object.assign({i}, R.dx.find(x => x.dx === id)));
  const PX = DI.px.map((id, i) => Object.assign({i}, R.px.find(x => x.px === id)));
  const BANDS = DI.band;
  const GROUP = {}; R.groups.forEach(g => GROUP[g.group] = g);
  const TIPS = {}; R.tooltips.forEach(t => (TIPS[t.target] = TIPS[t.target] || []).push(t));
  Object.values(TIPS).forEach(a => a.sort((a, b) => a.order - b.order));
  const LOOKS = {}; R.looks.forEach(r => { if (r.name) LOOKS[r.look] = {name: r.name, tooltip: r.tooltip, edges: r.edges, flow: r.flow, why: r.why, vars: {}}; else LOOKS[r.look].vars[r.var] = r.value; });
  const PRICE = R.price, PRICE_END = PRICE[PRICE.length - 1];
  const ENROLLED = new Float64Array(NY); DATA.years.forEach(r => ENROLLED[r.year - Y0] = r.enrolled);

  // ---------- the rolls, as typed columns ----------
  let T = null;   // {steps: {n, year, band, dx, prev, setting, nxt, steps, lines, paid}, procs: {..., px}}
  async function decode() {
    const bin = Uint8Array.from(atob(DATA.blob), c => c.charCodeAt(0));
    const buf = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    const out = {};
    for (const c of DATA.cols) {
      const t = out[c.table] = out[c.table] || {n: c.n};
      const Ctor = {u8: Uint8Array, u16: Uint16Array, u32: Uint32Array, f32: Float32Array}[c.type];
      t[c.name] = new Ctor(buf, c.off, c.n);
    }
    return out;
  }

  // ---------- state: what's picked ----------
  const st = {y: [Y0, YEARS[NY - 1]], dx: new Set(), px: new Set(), band: new Set(), group: new Set(),
              setting: -1, link: null, measure: 'lines', per: false, generic: false, look: 'night'};
  const undo = [];
  function snapshot() { return JSON.stringify({y: st.y, dx: [...st.dx], px: [...st.px], band: [...st.band], group: [...st.group], setting: st.setting, link: st.link}); }
  function restore(s) { const o = JSON.parse(s); st.y = o.y; st.dx = new Set(o.dx); st.px = new Set(o.px); st.band = new Set(o.band); st.group = new Set(o.group); st.setting = o.setting; st.link = o.link; }
  function change(fn, from) {
    undo.push(snapshot()); if (undo.length > 80) undo.shift();
    fn(); play('wave'); if (from) fly(from); render();
  }

  // a filter compiled to lookup tables, so the scans below are a few comparisons a row
  function compile(over) {
    const o = Object.assign({}, st, over || {});
    const yA = new Uint8Array(NY), bA = new Uint8Array(BANDS.length), dA = new Uint8Array(DX.length), pA = new Uint8Array(PX.length);
    for (let y = o.y[0]; y <= o.y[1]; y++) yA[y - Y0] = 1;
    BANDS.forEach((b, i) => bA[i] = !o.band.size || o.band.has(i) ? 1 : 0);
    DX.forEach((d, i) => dA[i] = (!o.dx.size || o.dx.has(i)) && (!o.group.size || o.group.has(d.group)) ? 1 : 0);
    PX.forEach((p, i) => pA[i] = !o.px.size || o.px.has(i) ? 1 : 0);
    return {yA, bA, dA, pA, s: o.setting, link: o.link, anyPx: o.px.size > 0};
  }
  // sum a measure over a roll, grouped by up to two keys; keyFn gives the cell (or -1 to skip)
  function scan(t, f, meas, size, keyFn) {
    const t0 = performance.now(), out = new Float64Array(size), M = meas === 'real' ? t.paid : t[meas], yr = t.year, bd = t.band, dx = t.dx, pv = t.prev, se = t.setting, nx = t.nxt, px = t.px;
    const real = meas === 'real', L = f.link, s = f.s;
    for (let i = 0; i < t.n; i++) {
      if (!f.yA[yr[i]] || !f.bA[bd[i]] || !f.dA[dx[i]]) continue;
      if (px && !f.pA[px[i]]) continue;
      if (s >= 0 && se[i] !== s) continue;
      if (L) { if (L.kind === 'in' ? (pv[i] !== L.a || se[i] !== L.b) : (se[i] !== L.a || nx[i] !== L.b)) continue; }
      const k = keyFn(i); if (k < 0) continue;
      out[k] += real ? M[i] * PRICE_END / PRICE[yr[i]] : M[i];
    }
    sumMs += performance.now() - t0;
    return out;
  }
  // the roll a view reads: passes through settings (steps) unless a procedure is picked, then lines of that procedure
  // (money always comes from the procedure roll: the step roll carries only the count, which can't be summed from lines)
  const flowRoll = f => f.anyPx || st.measure !== 'lines' ? [T.procs, st.measure] : [T.steps, 'steps'];
  const measName = (m, roll) => m === 'paid' ? 'paid' : m === 'real' ? 'paid in 2025 dollars' : roll === T.steps ? 'robots passing through' : 'lines';

  // ---------- the speed readout ----------
  let lastMs = 0;
  let sumMs = 0;
  function hud(ms) { lastMs = ms; const el = $('#hud'); if (el) el.textContent = `added up ${fmt(T.steps.n + T.procs.n)} roll rows (${fmt(DATA.meta.lines)} lines underneath) in ${sumMs.toFixed(1)} ms · drew in ${(ms - sumMs).toFixed(1)} ms`; }

  // ---------- render everything ----------
  let tipRefresh = null;
  function render() {
    const t0 = performance.now(); sumMs = 0;
    chips(); timeline(); flow(); network();
    hud(performance.now() - t0);
    if (tipRefresh) tipRefresh();
  }

  // ---------- filter chips (what you see, in words) ----------
  function chips() {
    const c = $('#chips'), parts = [];
    const full = st.y[0] === Y0 && st.y[1] === YEARS[NY - 1];
    parts.push({k: 'y', label: full ? `${Y0}–${YEARS[NY - 1]}` : `${st.y[0]}–${st.y[1]}`, fixed: full});
    if (st.link) parts.push({k: 'link', label: `${nodeLabel(st.link.a)} → ${nodeLabel(st.link.b)}`});
    if (st.setting >= 0) parts.push({k: 'setting', label: `at ${SET[st.setting].label}`});
    st.group.forEach(g => parts.push({k: 'group', v: g, label: GROUP[g].label + ' cluster'}));
    st.dx.forEach(i => parts.push({k: 'dx', v: i, label: DX[i].label}));
    st.px.forEach(i => parts.push({k: 'px', v: i, label: PX[i].label}));
    st.band.forEach(i => parts.push({k: 'band', v: i, label: 'age ' + BANDS[i]}));
    c.innerHTML = parts.map((p, i) => `<span class="chip${p.fixed ? ' fixed' : ''}" data-i="${i}">${esc(p.label)}${p.fixed ? '' : `<button type="button" aria-label="Remove ${esc(p.label)}" data-k="${p.k}" data-v="${p.v === undefined ? '' : p.v}">×</button>`}</span>`).join('')
      + (parts.length > 1 || !full ? '<button type="button" class="clear" data-clear>Clear all</button>' : '<span class="hint">Click anything to filter. Hover for charts you can click.</span>');
  }
  function nodeLabel(i) { return i === HOME_END ? 'Home (after)' : i === HOME ? 'Home' : SET[i].label; }

  // ---------- timeline: a century of care, stacked by setting, with code eras and events ----------
  function timeline() {
    const svg = $('#tl'), W = svg.clientWidth || 900, H = svg.clientHeight || 130, pad = {l: 44, r: 12, t: 18, b: 18};
    const f = compile({y: [Y0, YEARS[NY - 1]]}), [roll, m] = flowRoll(f);
    const ns = SET.length, cube = scan(roll, f, m, NY * ns, i => roll.year[i] * ns + roll.setting[i]);
    const tot = new Float64Array(NY); for (let y = 0; y < NY; y++) for (let s = 0; s < ns; s++) tot[y] += cube[y * ns + s];
    if (st.per) for (let y = 0; y < NY; y++) { const k = ENROLLED[y] ? 1000 / ENROLLED[y] : 0; tot[y] *= k; for (let s = 0; s < ns; s++) cube[y * ns + s] *= k; }
    const max = Math.max(1e-9, ...tot), X = y => pad.l + (W - pad.l - pad.r) * y / Math.max(1, NY - 1), Yv = v => H - pad.b - (H - pad.t - pad.b) * v / max;
    let g = '';
    // code eras behind (rows/eras.csv)
    R.eras.forEach((e, k) => {
      const a = Math.max(Y0, +e.from.slice(0, 4)), b = Math.min(YEARS[NY - 1], +e.to.slice(0, 4));
      if (a > b) return;
      g += `<rect class="era e${k % 2}" x="${X(a - Y0)}" y="${pad.t - 14}" width="${Math.max(1, X(b - Y0) - X(a - Y0))}" height="${H - pad.b - pad.t + 14}"><title>${esc(e.system)}: ${esc(e.note || '')}</title></rect><text class="eralab" x="${X(a - Y0) + 3}" y="${pad.t - 4}">${esc(e.system)}</text>`;
    });
    // stacked areas, one per setting (rows/settings.csv hue)
    const order = SET.filter(s => s.i !== HOME && s.i !== DEATH).sort((a, b) => a.band - b.band);
    const base = new Float64Array(NY);
    order.forEach(s => {
      let top = '', bot = '';
      for (let y = 0; y < NY; y++) { const v = cube[y * ns + s.i]; top += `${y ? 'L' : 'M'}${X(y).toFixed(1)},${Yv(base[y] + v).toFixed(1)}`; base[y] += v; }
      for (let y = NY - 1; y >= 0; y--) bot += `L${X(y).toFixed(1)},${Yv(base[y] - cube[y * ns + s.i]).toFixed(1)}`;
      g += `<path class="area" data-set="${s.i}" d="${top}${bot}Z" style="fill:hsl(${s.hue} 70% var(--l-area))"><title>${esc(s.label)}</title></path>`;
    });
    // the lost quarter (B02) and events (rows/events.csv)
    if (1987 >= Y0 && 1987 <= YEARS[NY - 1]) g += `<rect class="lost" x="${X(1987.5 - Y0) - 2}" y="${pad.t}" width="5" height="${H - pad.t - pad.b}"><title>July–September 1987 was lost in a (synthetic) system conversion. The dip is missing data, not less care (buster B02).</title></rect>`;
    R.events.forEach(e => { const y = +e.year; if (y < Y0 || y > YEARS[NY - 1]) return; g += `<g class="ev ${e.kind}"><line x1="${X(y - Y0)}" x2="${X(y - Y0)}" y1="${pad.t}" y2="${H - pad.b}"/><circle cx="${X(y - Y0)}" cy="${H - pad.b + 5}" r="3"/><title>${y}: ${esc(e.label)}${e.note ? ' — ' + esc(e.note) : ''}</title></g>`; });
    // axis
    for (let y = Math.ceil(Y0 / 10) * 10; y <= YEARS[NY - 1]; y += 10) g += `<text class="ax" x="${X(y - Y0)}" y="${H - 3}">${y}</text>`;
    g += `<text class="ax yl" x="4" y="${pad.t + 8}">${fmt(max)}</text><text class="ax yl" x="4" y="${H - pad.b}">0</text>`;
    // the picked years
    g += `<rect class="pick" x="${X(st.y[0] - Y0) - 2}" y="${pad.t - 14}" width="${X(st.y[1] - Y0) - X(st.y[0] - Y0) + 4}" height="${H - pad.b - pad.t + 14}"/>`;
    g += `<rect class="hit" x="${pad.l}" y="0" width="${W - pad.l - pad.r}" height="${H}"/>`;
    svg.innerHTML = g;
    svg._x = {X, pad, W};
    $('#tlcap').textContent = `${measName(m, roll)}${st.per ? ' per 1,000 enrolled robots' : ''} by year and setting · eras of diagnosis codes behind · drag to pick years`;
  }
  function yearAt(svg, clientX) { const r = svg.getBoundingClientRect(), {pad, W} = svg._x; const t = (clientX - r.left - pad.l) / (W - pad.l - pad.r); return Math.max(Y0, Math.min(YEARS[NY - 1], Math.round(Y0 + t * (NY - 1)))); }
  function brushTimeline() {
    const svg = $('#tl'); let a = null, moved = false;
    svg.addEventListener('pointerdown', e => { a = yearAt(svg, e.clientX); moved = false; svg.setPointerCapture(e.pointerId); });
    svg.addEventListener('pointermove', e => {
      const y = yearAt(svg, e.clientX);
      if (a !== null) { moved = moved || y !== a; const p = $('.pick', svg), {X} = svg._x; const lo = Math.min(a, y), hi = Math.max(a, y); p.setAttribute('x', X(lo - Y0) - 2); p.setAttribute('width', X(hi - Y0) - X(lo - Y0) + 4); hideTip(); return; }
      showTip('year', {year: y}, {x: e.clientX, y: e.clientY, el: svg});
    });
    svg.addEventListener('pointerup', e => {
      if (a === null) return; const y = yearAt(svg, e.clientX), lo = Math.min(a, y), hi = Math.max(a, y); a = null;
      if (moved) change(() => { st.y = [lo, hi]; });
      else change(() => { st.y = [Math.floor(y / 10) * 10, Math.min(YEARS[NY - 1], Math.floor(y / 10) * 10 + 9)]; if (st.y[0] < Y0) st.y[0] = Y0; });
    });
    svg.addEventListener('pointerleave', () => { if (a === null) hideTip(true); });
    // the keyboard: a cursor year; Shift stretches a range from where it started; Enter picks (a lone year picks its decade)
    let cur = null, anchor = null;
    const live = $('#tlkeys');
    const show = () => {
      const {X} = svg._x, p = $('.pick', svg), lo = Math.min(anchor, cur), hi = Math.max(anchor, cur);
      p.setAttribute('x', X(lo - Y0) - 2); p.setAttribute('width', X(hi - Y0) - X(lo - Y0) + 4);
      const r = svg.getBoundingClientRect();
      showTip('year', {year: cur}, {x: r.left + X(cur - Y0), y: r.top + r.height / 2, el: svg});
      live.textContent = lo === hi ? `${cur}. Enter picks ${Math.floor(cur / 10) * 10}s.` : `${lo} to ${hi}. Enter picks these years.`;
    };
    svg.addEventListener('focus', () => { cur = anchor = st.y[0]; show(); });
    svg.addEventListener('blur', () => { cur = anchor = null; hideTip(true); live.textContent = ''; timeline(); });
    svg.addEventListener('keydown', e => {
      if (cur === null) return;
      const step = {ArrowLeft: -1, ArrowRight: 1, ArrowDown: -1, ArrowUp: 1, PageDown: -10, PageUp: 10}[e.key];
      if (step || e.key === 'Home' || e.key === 'End') {
        e.preventDefault();
        cur = e.key === 'Home' ? Y0 : e.key === 'End' ? YEARS[NY - 1] : Math.max(Y0, Math.min(YEARS[NY - 1], cur + step));
        if (!e.shiftKey) anchor = cur;
        play('tick'); show(); return;
      }
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault(); const lo = Math.min(anchor, cur), hi = Math.max(anchor, cur);
        change(() => { st.y = hi > lo ? [lo, hi] : [Math.max(Y0, Math.floor(lo / 10) * 10), Math.min(YEARS[NY - 1], Math.floor(lo / 10) * 10 + 9)]; });
        cur = anchor = st.y[0]; live.textContent = `Picked ${st.y[0]} to ${st.y[1]}.`;
      }
      if (e.key === 'Escape') { anchor = cur; show(); }
    });
  }

  // ---------- patient flow: where robots went, between settings, return loops underneath ----------
  let flowGeom = null;
  function flowLinks(f, roll, m) {
    const N = SET.length + 1, M = new Float64Array(N * N);
    const L = f.link; const fl = Object.assign({}, f, {link: null, s: -1});   // the flow shows every link; the picked one glows
    const ins = scan(roll, fl, m, N * N, i => roll.prev[i] * N + roll.setting[i]);
    const outs = scan(roll, fl, m, N * N, i => { const n = roll.nxt[i]; return n === HOME ? roll.setting[i] * N + HOME_END : n === DEATH ? roll.setting[i] * N + DEATH : -1; });
    for (let k = 0; k < N * N; k++) M[k] = ins[k] + outs[k];
    return {M, N, L};
  }
  function flow() {
    const svg = $('#flow'), W = svg.clientWidth || 600, H = svg.clientHeight || 420;
    const f = compile(), [roll, m] = flowRoll(f), {M, N} = flowLinks(f, roll, m);
    const look = LOOKS[st.look];
    const nodes = [];
    for (let i = 0; i < N; i++) {
      let inn = 0, out = 0; for (let j = 0; j < N; j++) { inn += M[j * N + i]; out += M[i * N + j]; }
      const s = i === HOME_END ? {label: 'Home (after)', band: 6, hue: 210, setting: 'home'} : SET[i];
      const alive = i === HOME_END || (+s.from_year <= st.y[1] && +s.to_year >= st.y[0]);
      nodes.push({i, s, v: Math.max(inn, out), band: i === DEATH ? 6 : +s.band, alive});
    }
    const cols = {}; nodes.forEach(n => { if (n.v > 0) (cols[n.band] = cols[n.band] || []).push(n); });
    const bands = Object.keys(cols).map(Number).sort((a, b) => a - b), pad = {l: 14, r: 92, t: 16, b: 46};
    const colW = (W - pad.l - pad.r) / Math.max(1, bands.length - 1), maxSum = Math.max(...bands.map(b => cols[b].reduce((a, n) => a + n.v, 0)), 1e-9);
    const gap = 10, nodeW = 12, k = (H - pad.t - pad.b - gap * 6) / maxSum;
    bands.forEach((b, bi) => {
      const list = cols[b].sort((x, y) => (+x.s.band) - (+y.s.band) || y.v - x.v); let y = pad.t;
      list.forEach(n => { n.x = pad.l + bi * colW - (bi === bands.length - 1 ? nodeW : 0); n.y = y; n.h = Math.max(n.v > 0 ? 3 : 2, n.v * k); y += n.h + gap; });
    });
    const byI = {}; nodes.forEach(n => byI[n.i] = n);
    const links = [];
    for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) { const v = M[a * N + b]; if (v > 0 && byI[a].x !== undefined && byI[b].x !== undefined) links.push({a, b, v}); }
    // ports: forward links stack on the node's right and left edges, in target order
    const outY = {}, inY = {}; nodes.forEach(n => { outY[n.i] = n.y; inY[n.i] = n.y; });
    const fwd = links.filter(l => byI[l.b].x > byI[l.a].x).sort((p, q) => byI[p.b].y - byI[q.b].y || byI[p.a].y - byI[q.a].y);
    const back = links.filter(l => byI[l.b].x <= byI[l.a].x);
    let g = '';
    const curve = look.flow === 'curve';
    fwd.forEach(l => {
      const A = byI[l.a], B = byI[l.b], w = Math.max(1, l.v * k), y1 = outY[l.a] + w / 2, y2 = inY[l.b] + w / 2; outY[l.a] += w; inY[l.b] += w;
      const x1 = A.x + nodeW, x2 = B.x, mx = (x1 + x2) / 2;
      const d = curve ? `M${x1},${y1}C${mx},${y1} ${mx},${y2} ${x2},${y2}` : `M${x1},${y1}H${mx - 6}Q${mx},${y1} ${mx},${(y1 + y2) / 2}Q${mx},${y2} ${mx + 6},${y2}H${x2}`;
      const on = st.link && linkMatches(l);
      g += `<path class="link${on ? ' on' : ''}${st.link && !on ? ' dim' : ''}" data-a="${l.a}" data-b="${l.b}" d="${d}" stroke-width="${w.toFixed(1)}" style="stroke:hsl(${A.s.hue} 65% var(--l-link))" tabindex="0" role="button" aria-label="${esc(nodeLabel(l.a))} to ${esc(nodeLabel(l.b))}: ${fmt(l.v)}"/>`;
    });
    const low = H - pad.b + 8;
    back.forEach((l, k2) => {
      const A = byI[l.a], B = byI[l.b], w = Math.max(1, Math.min(6, Math.sqrt(l.v * k) * 1.2));
      const x1 = A.x + nodeW / 2, y1 = A.y + A.h, x2 = B.x + nodeW / 2, y2 = B.y + B.h, dip = low + 6 + (k2 % 4) * 7;
      const on = st.link && linkMatches(l);
      g += `<path class="link back${on ? ' on' : ''}${st.link && !on ? ' dim' : ''}" data-a="${l.a}" data-b="${l.b}" d="M${x1},${y1}C${x1},${dip} ${x2},${dip} ${x2},${y2}" stroke-width="${w.toFixed(1)}" tabindex="0" role="button" aria-label="Return loop: ${esc(nodeLabel(l.a))} back to ${esc(nodeLabel(l.b))}: ${fmt(l.v)}"/>`;
    });
    nodes.forEach(n => {
      if (n.x === undefined) return;
      const on = st.setting === n.i;
      g += `<g class="node${on ? ' on' : ''}${n.alive ? '' : ' gone'}" data-n="${n.i}" tabindex="0" role="button" aria-label="${esc(nodeLabel(n.i))}: ${fmt(n.v)}${n.alive ? '' : ' (did not exist in these years)'}">`
        + `<rect x="${n.x}" y="${n.y}" width="${nodeW}" height="${n.h}" rx="3" style="fill:hsl(${n.s.hue} 70% var(--l-node))"/>`
        + `<text x="${n.x + nodeW + 4}" y="${n.y + Math.min(n.h, 22) / 2 + 4}">${esc(nodeLabel(n.i))}<tspan class="v"> ${n.v > 0 ? fmt(n.v) : n.alive ? '0' : 'not yet / no longer'}</tspan></text></g>`;
    });
    g += `<text class="ax" x="${pad.l}" y="${H - 6}">Return loops (dashed, underneath): robots sent back, like a hospital stay ending in the ED again</text>`;
    svg.innerHTML = g;
    flowGeom = {byI, k};
    $('#flowcap').textContent = `Patient flow · ${measName(m, roll)} · click a setting or a link: the map on the right shows only those robots' care`;
  }
  const linkMatches = l => st.link && st.link.a === l.a && (st.link.show === undefined ? st.link.b : st.link.show) === l.b;
  function pickLink(a, b) { const kind = (b === HOME_END || b === DEATH) ? 'out' : 'in'; return {a, b: kind === 'out' && b === HOME_END ? HOME : b, kind, show: b}; }

  // ---------- the map: conditions x procedures, clustered, Gephi-style ----------
  let net = {pos: {}, nodes: [], edges: [], clusters: []};
  function graph() {
    const f = compile(), nd = DX.length, np = PX.length;
    const cell = scan(T.procs, f, st.measure === 'real' ? 'real' : st.measure === 'paid' ? 'paid' : 'lines', nd * np, i => T.procs.dx[i] * np + T.procs.px[i]);
    const dSum = new Float64Array(nd), pSum = new Float64Array(np); let tot = 0;
    for (let d = 0; d < nd; d++) for (let p = 0; p < np; p++) { const v = cell[d * np + p]; if (!v || (!st.generic && PX[p].kind === 'generic')) continue; dSum[d] += v; pSum[p] += v; tot += v; }
    let edges = [];
    for (let d = 0; d < nd; d++) for (let p = 0; p < np; p++) {
      const v = cell[d * np + p]; if (!v || (!st.generic && PX[p].kind === 'generic')) continue;
      const lift = v * tot / (dSum[d] * pSum[p]); edges.push({d, p, v, lift, w: v * Math.min(4, lift)});
    }
    edges.sort((a, b) => b.w - a.w); edges = edges.slice(0, 260).filter(e => e.v >= tot * 0.0004 || e.lift > 3);
    const nodes = [], idx = {};
    const add = (key, kind, i, v) => { if (idx[key] !== undefined) return; idx[key] = nodes.length; nodes.push({key, kind, i, v}); };
    edges.forEach(e => { add('d' + e.d, 'dx', e.d, dSum[e.d]); add('p' + e.p, 'px', e.p, pSum[e.p]); });
    return {nodes, edges: edges.map(e => Object.assign(e, {s: idx['d' + e.d], t: idx['p' + e.p]})), tot};
  }
  // Louvain, two passes: deterministic (nodes in key order), enough for ~120 nodes
  function louvain(nodes, edges) {
    let n = nodes.length, comm = nodes.map((_, i) => i), adj = nodes.map(() => new Map());
    edges.forEach(e => { const w = Math.sqrt(e.w); adj[e.s].set(e.t, (adj[e.s].get(e.t) || 0) + w); adj[e.t].set(e.s, (adj[e.t].get(e.s) || 0) + w); });
    let members = nodes.map((_, i) => [i]);
    for (let level = 0; level < 3; level++) {
      const k = adj.map(m => [...m.values()].reduce((a, b) => a + b, 0)), m2 = k.reduce((a, b) => a + b, 0) || 1;
      const c = adj.map((_, i) => i), tot = k.slice();
      let moved = true, rounds = 0;
      while (moved && rounds++ < 20) {
        moved = false;
        for (let i = 0; i < adj.length; i++) {
          const ci = c[i], links = new Map();
          adj[i].forEach((w, j) => { if (j !== i) links.set(c[j], (links.get(c[j]) || 0) + w); });
          tot[ci] -= k[i];
          let best = ci, gain = (links.get(ci) || 0) - tot[ci] * k[i] / m2;
          links.forEach((w, cj) => { const g = w - tot[cj] * k[i] / m2; if (g > gain + 1e-12) { gain = g; best = cj; } });
          tot[best] += k[i]; if (best !== ci) { c[i] = best; moved = true; }
        }
      }
      const ids = [...new Set(c)], re = {}; ids.forEach((x, i) => re[x] = i);
      if (ids.length === adj.length) break;
      const nAdj = ids.map(() => new Map()), nMem = ids.map(() => []);
      adj.forEach((m, i) => { nMem[re[c[i]]].push(...members[i]); m.forEach((w, j) => { const a = re[c[i]], b = re[c[j]]; nAdj[a].set(b, (nAdj[a].get(b) || 0) + w); }); });
      adj = nAdj; members = nMem;
    }
    members.forEach((mem, ci) => mem.forEach(i => comm[i] = ci));
    return comm;
  }
  function layout(nodes, edges, W, H) {
    const P = nodes.map(nd => net.pos[nd.key] ? Object.assign({}, net.pos[nd.key]) : null);
    const cx = W / 2, cy = H / 2, R0 = Math.min(W, H) * 0.36;
    // a new node starts on a ring near its cluster's existing members, or on the ring in key order
    nodes.forEach((nd, i) => { if (!P[i]) { const a = (hash(nd.key) % 360) * Math.PI / 180; P[i] = {x: cx + Math.cos(a) * R0, y: cy + Math.sin(a) * R0}; } });
    const n = nodes.length, area = W * H, kk = Math.sqrt(area / Math.max(1, n)) * 0.62, wMax = Math.max(...edges.map(e => e.w), 1);
    let temp = Math.min(W, H) / 9;
    for (let it = 0; it < 240; it++) {
      const D = P.map(() => ({x: 0, y: 0}));
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        let dx = P[i].x - P[j].x, dy = P[i].y - P[j].y, d2 = dx * dx + dy * dy + 0.01, d = Math.sqrt(d2);
        const same = nodes[i].c === nodes[j].c ? 0.7 : 1.35, f = same * kk * kk / d;
        D[i].x += dx / d * f; D[i].y += dy / d * f; D[j].x -= dx / d * f; D[j].y -= dy / d * f;
      }
      edges.forEach(e => {
        const a = P[e.s], b = P[e.t], dx = a.x - b.x, dy = a.y - b.y, d = Math.sqrt(dx * dx + dy * dy) + 0.01, f = d * d / kk * (0.25 + 0.75 * Math.sqrt(e.w / wMax));
        D[e.s].x -= dx / d * f; D[e.s].y -= dy / d * f; D[e.t].x += dx / d * f; D[e.t].y += dy / d * f;
      });
      for (let i = 0; i < n; i++) {
        D[i].x += (cx - P[i].x) * 1.6; D[i].y += (cy - P[i].y) * 1.6 * (W / H);     // gravity, a little stronger vertically
        const d = Math.sqrt(D[i].x * D[i].x + D[i].y * D[i].y) + 0.01, s = Math.min(d, temp) / d;
        P[i].x += D[i].x * s; P[i].y += D[i].y * s;
      }
      temp *= 0.975;
    }
    // fit to the view with room for labels (no clamping: clamped nodes pile up on the edges)
    const xs = P.map(p => p.x), ys = P.map(p => p.y), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const mx = 46, my = 34, sc = Math.min((W - 2 * mx) / Math.max(1, x1 - x0), (H - 2 * my) / Math.max(1, y1 - y0), 1.6);
    const ox = (W - (x1 - x0) * sc) / 2, oy = (H - (y1 - y0) * sc) / 2;
    return P.map(p => ({x: ox + (p.x - x0) * sc, y: oy + (p.y - y0) * sc}));
  }
  function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function hull(pts) {
    if (pts.length < 3) return pts;
    pts = pts.slice().sort((a, b) => a.x - b.x || a.y - b.y);
    const cr = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x), lo = [], up = [];
    pts.forEach(p => { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); });
    pts.slice().reverse().forEach(p => { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); });
    return lo.slice(0, -1).concat(up.slice(0, -1));
  }
  function network() {
    const svg = $('#net'), W = svg.clientWidth || 700, H = svg.clientHeight || 460;
    const {nodes, edges, tot} = graph();
    const comm = louvain(nodes, edges);
    // a cluster is named and coloured after its biggest condition group, so colours stay put as filters change
    const byC = {};
    nodes.forEach((nd, i) => { nd.c = comm[i]; const b = byC[nd.c] = byC[nd.c] || {c: nd.c, groups: {}, v: 0, members: []}; b.members.push(i); b.v += nd.v; if (nd.kind === 'dx') b.groups[DX[nd.i].group] = (b.groups[DX[nd.i].group] || 0) + nd.v; });
    const used = {};
    const clusters = Object.values(byC).sort((a, b) => b.v - a.v).map(b => {
      const g = Object.entries(b.groups).sort((x, y) => y[1] - x[1])[0]; b.group = g ? g[0] : 'gut'; used[b.group] = (used[b.group] || 0) + 1;
      b.shade = used[b.group] - 1; b.color = GROUP[b.group][st.look] || '#888'; b.label = GROUP[b.group].label + (b.shade ? ' ' + (b.shade + 1) : ''); return b;
    });
    const C = {}; clusters.forEach(b => C[b.c] = b);
    const P = layout(nodes, edges, W, H);
    const old = net.pos, next = {};
    nodes.forEach((nd, i) => next[nd.key] = P[i]);
    net = {pos: next, nodes, edges, clusters, C, tot, W, H};
    const vMax = Math.max(...nodes.map(n => n.v), 1), wMax = Math.max(...edges.map(e => e.v), 1);
    const r = nd => (nd.kind === 'dx' ? 5 : 3.5) + Math.sqrt(nd.v / vMax) * (nd.kind === 'dx' ? 20 : 14);
    const look = LOOKS[st.look];
    let g = '<g class="hulls">';
    clusters.forEach(b => {
      const pts = []; b.members.forEach(i => { const p = P[i], rr = r(nodes[i]) + 12; for (let a = 0; a < 8; a++) pts.push({x: p.x + Math.cos(a * Math.PI / 4) * rr, y: p.y + Math.sin(a * Math.PI / 4) * rr}); });
      const hl = hull(pts); if (hl.length < 3) return;
      const top = hl.reduce((a, p) => p.y < a.y ? p : a, hl[0]);
      b.top = top;
      g += `<path class="hull${st.group.has(b.group) ? ' on' : ''}" data-c="${b.c}" d="M${hl.map(p => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join('L')}Z" style="fill:${b.color};stroke:${b.color}"/>`
        + `<text class="hlab" data-c="${b.c}" x="${top.x}" y="${top.y - 4}" style="fill:${b.color}">${esc(b.label)} · ${b.members.length}</text>`;
    });
    g += '</g><g class="edges">';
    edges.forEach((e, k) => {
      const a = P[e.s], b = P[e.t], w = 0.6 + 5 * Math.sqrt(e.v / wMax);
      const mx = (a.x + b.x) / 2 + (a.y - b.y) * 0.12, my = (a.y + b.y) / 2 + (b.x - a.x) * 0.12;
      const d = look.edges === 'curve' ? `M${a.x.toFixed(1)},${a.y.toFixed(1)}Q${mx.toFixed(1)},${my.toFixed(1)} ${b.x.toFixed(1)},${b.y.toFixed(1)}` : `M${a.x.toFixed(1)},${a.y.toFixed(1)}L${b.x.toFixed(1)},${b.y.toFixed(1)}`;
      g += `<path class="edge" data-e="${k}" d="${d}" stroke-width="${w.toFixed(2)}" style="stroke:${C[nodes[e.s].c].color}"/>`;
    });
    g += '</g><g class="nodes">';
    nodes.forEach((nd, i) => {
      const p = P[i], rr = r(nd), col = C[nd.c].color, lab = nd.kind === 'dx' ? DX[nd.i].label : PX[nd.i].label;
      const on = nd.kind === 'dx' ? st.dx.has(nd.i) : st.px.has(nd.i), big = rr > 9 || on;
      const shape = nd.kind === 'dx' ? `<circle r="${rr.toFixed(1)}" style="fill:${col}"/>` : `<rect x="${-rr}" y="${-rr}" width="${2 * rr}" height="${2 * rr}" rx="${rr * 0.35}" transform="rotate(45)" style="fill:${col}"/>`;
      g += `<g class="nd ${nd.kind}${on ? ' on' : ''}" data-i="${i}" transform="translate(${(old[nd.key] || p).x.toFixed(1)},${(old[nd.key] || p).y.toFixed(1)})" tabindex="0" role="button" aria-label="${esc(lab)} (${nd.kind === 'dx' ? 'condition' : 'procedure'}): ${fmt(nd.v)}">${shape}<text class="${big ? 'big' : ''}" y="${-rr - 4}">${esc(lab)}</text></g>`;
    });
    g += '</g>';
    if (!nodes.length) g += `<text class="empty" x="${W / 2}" y="${H / 2}">No care matches all of these picks together. Remove a chip, or press z to undo.</text>`;
    svg.innerHTML = g;
    // glide from where each node was (skipped when the person asks for less motion)
    const ndEls = $$('.nd', svg);
    if (!calm()) requestAnimationFrame(() => ndEls.forEach(el => { const p = P[+el.dataset.i]; el.style.transition = 'transform .6s cubic-bezier(.2,.8,.2,1)'; el.setAttribute('transform', `translate(${p.x.toFixed(1)},${p.y.toFixed(1)})`); }));
    else ndEls.forEach(el => { const p = P[+el.dataset.i]; el.setAttribute('transform', `translate(${p.x.toFixed(1)},${p.y.toFixed(1)})`); });
    const scope = st.link ? `robots who went ${nodeLabel(st.link.a)} → ${nodeLabel(st.link.show === undefined ? st.link.b : st.link.show)}` : st.setting >= 0 ? `care at ${SET[st.setting].label}` : 'all care';
    $('#netcap').textContent = `Conditions (circles) × procedures (diamonds) for ${scope}, ${st.y[0]}–${st.y[1]} · ${clusters.length} clusters found by Louvain on ${edges.length} pairings · ${fmt(tot)} ${st.measure === 'lines' ? 'lines' : 'dollars'}`;
  }
  function focusNode(i) {   // fade the lines: everything dims but this node's links and both their ends
    const svg = $('#net'); svg.classList.toggle('focus', i >= 0);
    $$('.edge', svg).forEach(el => { const e = net.edges[+el.dataset.e]; el.classList.toggle('lit', i >= 0 && (e.s === i || e.t === i)); });
    const near = new Set([i]); if (i >= 0) net.edges.forEach(e => { if (e.s === i) near.add(e.t); if (e.t === i) near.add(e.s); });
    $$('.nd', svg).forEach(el => el.classList.toggle('lit', near.has(+el.dataset.i)));
  }

  // ---------- tooltips that hold charts you can click ----------
  const tip = () => $('#tip');
  let tipKey = '', hideT = 0, tipAnchor = null;
  function scope(kind, key) {   // the filter a tooltip's charts use: everything picked, plus the hovered thing
    const o = {dx: new Set(st.dx), px: new Set(st.px), band: new Set(st.band), group: new Set(st.group), setting: st.setting, link: st.link, y: st.y};
    if (kind === 'dx') o.dx = new Set([key.i]);
    if (kind === 'px') o.px = new Set([key.i]);
    if (kind === 'edge') { o.dx = new Set([key.d]); o.px = new Set([key.p]); }
    if (kind === 'setting') { o.setting = key.i; o.link = null; }
    if (kind === 'link') { o.link = key; o.setting = -1; }
    if (kind === 'year') o.y = [key.year, key.year];
    if (kind === 'cluster') { o.dx = new Set(key.dx); }
    return o;
  }
  function tipTitle(kind, key) {
    if (kind === 'dx') { const d = DX[key.i]; return `<b>${esc(d.label)}</b><small>${esc(GROUP[d.group].label)} · ICD-9 ${esc(d.icd9 || '—')} · ICD-10 ${esc(d.icd10)}${d.note ? ' · ' + esc(d.note) : ''}</small>`; }
    if (kind === 'px') { const p = PX[key.i]; return `<b>${esc(p.label)}</b><small>procedure · from ${esc(p.from_year)}${+p.to_year < 2100 ? ' to ' + esc(p.to_year) : ''}${p.note ? ' · ' + esc(p.note) : ''}</small>`; }
    if (kind === 'edge') return `<b>${esc(DX[key.d].label)} + ${esc(PX[key.p].label)}</b><small>${fmt(key.v)} ${st.measure === 'lines' ? 'lines' : 'dollars'} · ${key.lift.toFixed(1)}× more often than chance</small>`;
    if (kind === 'setting') { const s = SET[key.i]; return `<b>${esc(s.label)}</b><small>${esc(s.note || '')}${+s.from_year > 1900 || +s.to_year < 2100 ? ` · exists ${esc(s.from_year)}–${+s.to_year < 2100 ? esc(s.to_year) : 'now'}` : ''}</small>`; }
    if (kind === 'link') return `<b>${esc(nodeLabel(key.a))} → ${esc(nodeLabel(key.show === undefined ? key.b : key.show))}</b><small>${key.kind === 'out' ? 'leaving care' : 'robots who made this move'}</small>`;
    if (kind === 'year') { const r = DATA.years[key.year - Y0] || {}; const ev = R.events.filter(e => +e.year === key.year).map(e => esc(e.label)).join('; '); return `<b>${key.year}</b><small>${fmt(r.enrolled || 0)} robots enrolled · ${fmt(r.cared || 0)} had care · ${fmt(r.deaths || 0)} died${ev ? ' · ' + ev : ''}${key.year === 1987 ? ' · Q3 lost (B02)' : ''}</small>`; }
    if (kind === 'cluster') return `<b>${esc(key.label)} cluster</b><small>${key.n} conditions and procedures that travel together here (Louvain)</small>`;
    return '';
  }
  const DIM = {year: [NY, r => r.year[0]], px: [0, null], dx: [0, null], band: [0, null], setting: [0, null], nxt: [0, null]};
  function miniData(row, o) {
    const f = compile(o), roll = row.by === 'px' || o.px.size || row.measure !== 'steps' ? T.procs : T.steps;
    const meas = row.measure === 'steps' && roll === T.procs ? 'lines' : row.measure === 'paid' && st.measure === 'real' ? 'real' : row.measure;
    const sizes = {year: NY, px: PX.length, dx: DX.length, band: BANDS.length, setting: SET.length, nxt: SET.length};
    const v = scan(roll, f, meas, sizes[row.by], i => roll[row.by][i]);
    if (row.by === 'px' && !st.generic) PX.forEach((p, i) => { if (p.kind === 'generic') v[i] = 0; });
    return {v, meas};
  }
  function spark(row, o, kind) {
    const {v, meas} = miniData(row, o), W = 250, H = 54, max = Math.max(...v, 1e-9);
    let d = ''; for (let y = 0; y < NY; y++) d += `${y ? 'L' : 'M'}${(y * (W - 2) / (NY - 1) + 1).toFixed(1)},${(H - 4 - (H - 10) * v[y] / max).toFixed(1)}`;
    const a = (st.y[0] - Y0) * (W - 2) / (NY - 1), b = (st.y[1] - Y0) * (W - 2) / (NY - 1);
    let peak = 0; for (let y = 1; y < NY; y++) if (v[y] > v[peak]) peak = y;
    return `<div class="mini"><div class="mt">${esc(row.title)}</div><svg class="spark" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" data-mini="spark" role="img" aria-label="${esc(row.title)}: peak ${YEARS[peak]}">`
      + `<rect class="sel" x="${a}" y="0" width="${Math.max(2, b - a)}" height="${H}"/><path class="ar" d="${d}L${W - 1},${H - 4}L1,${H - 4}Z"/><path class="ln" d="${d}"/>`
      + `<circle class="pk" cx="${(peak * (W - 2) / (NY - 1) + 1).toFixed(1)}" cy="${(H - 4 - (H - 10)).toFixed(1)}" r="2.5"/><rect class="brush" x="0" y="0" width="0" height="${H}"/></svg>`
      + `<div class="ms"><span>${Y0}</span><span>peak ${YEARS[peak]}: ${meas === 'paid' || meas === 'real' ? money(v[peak]) : fmt(v[peak])}</span><span>${YEARS[NY - 1]}</span></div></div>`;
  }
  function bars(row, o) {
    const {v, meas} = miniData(row, o);
    const lab = {px: i => PX[i].label, dx: i => DX[i].label, band: i => BANDS[i], setting: i => SET[i].label, nxt: i => i === HOME ? 'Home' : SET[i].label};
    let items = Array.from(v, (x, i) => ({i, x})).filter(e => e.x > 0);
    if (row.by !== 'band') items.sort((a, b) => b.x - a.x);
    if (row.top) items = items.slice(0, +row.top);
    const max = Math.max(...items.map(e => e.x), 1e-9);
    return `<div class="mini"><div class="mt">${esc(row.title)}</div>` + (items.length ? items.map(e => `<button type="button" class="bar" data-click="${row.click}" data-by="${row.by}" data-v="${e.i}" title="Filter to ${esc(lab[row.by](e.i))}"><span class="bl">${esc(lab[row.by](e.i))}</span><span class="bt"><span class="bf" style="width:${(100 * e.x / max).toFixed(1)}%"></span></span><span class="bv">${meas === 'paid' || meas === 'real' ? money(e.x) : fmt(e.x)}</span></button>`).join('') : '<div class="none">nothing here in these years</div>') + '</div>';
  }
  function showTip(kind, key, at) {
    clearTimeout(hideT);
    const id = kind + JSON.stringify(key);
    tipAnchor = {kind, key, at};
    const build = () => {
      const o = scope(kind, key);
      tip().innerHTML = `<div class="tt">${tipTitle(kind, key)}</div>` + (TIPS[kind] || []).map(r => r.viz === 'spark' ? spark(r, o, kind) : bars(r, o)).join('')
        + `<div class="tk">Click a bar or drag the line to filter · <kbd>Esc</kbd> closes</div>`;
      tip().dataset.kind = kind; tip().dataset.key = JSON.stringify(key);
    };
    if (id !== tipKey) { tipKey = id; build(); tipRefresh = () => { if (tip().classList.contains('show')) build(); }; }
    place(at);
    tip().classList.add('show');
  }
  function place(at) {
    const el = tip(), mode = LOOKS[st.look].tooltip, line = $('#leader');
    if (mode === 'dock') {
      el.classList.add('dock'); const r = el.getBoundingClientRect();
      if (at && line) { const x2 = r.left, y2 = r.top + 24; line.setAttribute('d', `M${at.x},${at.y}C${(at.x + x2) / 2},${at.y} ${(at.x + x2) / 2},${y2} ${x2},${y2}`); line.classList.add('show'); }
      return;
    }
    el.classList.remove('dock'); if (line) line.classList.remove('show');
    const w = el.offsetWidth || 280, h = el.offsetHeight || 220, vw = innerWidth, vh = innerHeight;
    let x = at.x + 18, y = at.y + 14; if (x + w > vw - 8) x = at.x - w - 18; if (y + h > vh - 8) y = Math.max(8, vh - h - 8);
    el.style.left = Math.max(8, x) + 'px'; el.style.top = Math.max(8, y) + 'px';
  }
  function hideTip(now) {
    clearTimeout(hideT);
    const go = () => { tip().classList.remove('show'); tipKey = ''; tipRefresh = null; const l = $('#leader'); if (l) l.classList.remove('show'); focusNode(-1); };
    if (now === true) go(); else hideT = setTimeout(go, 380);
  }
  function tipEvents() {
    const el = tip();
    el.addEventListener('pointerenter', () => clearTimeout(hideT));
    el.addEventListener('pointerleave', () => hideTip());
    el.addEventListener('click', e => {
      const b = e.target.closest('.bar'); if (!b) return;
      const v = +b.dataset.v, click = b.dataset.click, a = tipAnchor;
      change(() => {
        if (click === 'px') toggle(st.px, v);
        else if (click === 'dx') toggle(st.dx, v);
        else if (click === 'band') toggle(st.band, v);
        else if (click === 'setting') { st.setting = st.setting === v ? -1 : v; st.link = null; }
        else if (click === 'next' && a && a.kind === 'setting') { st.link = pickLink(a.key.i, v === HOME ? HOME_END : v); st.setting = -1; }
      }, b);
    });
    // the sparkline: drag to pick years, or click for that decade
    let drag = null;
    el.addEventListener('pointerdown', e => {
      const s = e.target.closest('svg.spark'); if (!s) return;
      const r = s.getBoundingClientRect(), yr = cx => Math.max(Y0, Math.min(YEARS[NY - 1], Math.round(Y0 + (cx - r.left) / r.width * (NY - 1))));
      drag = {s, r, yr, a: yr(e.clientX), b: yr(e.clientX)}; s.setPointerCapture(e.pointerId); e.preventDefault();
    });
    el.addEventListener('pointermove', e => {
      if (!drag) return; drag.b = drag.yr(e.clientX);
      const br = $('.brush', drag.s), W = 250, lo = Math.min(drag.a, drag.b), hi = Math.max(drag.a, drag.b);
      br.setAttribute('x', (lo - Y0) * (W - 2) / (NY - 1)); br.setAttribute('width', Math.max(2, (hi - lo) * (W - 2) / (NY - 1)));
    });
    el.addEventListener('pointerup', () => {
      if (!drag) return; const lo = Math.min(drag.a, drag.b), hi = Math.max(drag.a, drag.b), s = drag.s; drag = null;
      change(() => { st.y = hi > lo ? [lo, hi] : [Math.max(Y0, Math.floor(lo / 10) * 10), Math.min(YEARS[NY - 1], Math.floor(lo / 10) * 10 + 9)]; }, s);
    });
  }
  function toggle(set, v) { if (set.has(v)) set.delete(v); else set.add(v); }

  // a short note by what was clicked, for picks that can't be made (said out loud too, for screen readers)
  function say(el, text) {
    const r = el.getBoundingClientRect(), d = document.createElement('div'); d.className = 'say'; d.setAttribute('role', 'status'); d.textContent = text;
    d.style.left = Math.min(innerWidth - 300, r.left) + 'px'; d.style.top = (r.top - 34) + 'px'; document.body.appendChild(d); setTimeout(() => d.remove(), 2600);
  }
  // a small dot flies from what was clicked to the filter bar: the pick lands somewhere you can see
  function fly(from) {
    if (calm() || !from || !from.getBoundingClientRect) return;
    const a = from.getBoundingClientRect(), b = $('#chips').getBoundingClientRect(), d = document.createElement('div');
    d.className = 'flydot'; d.style.left = (a.left + a.width / 2) + 'px'; d.style.top = (a.top + a.height / 2) + 'px'; document.body.appendChild(d);
    requestAnimationFrame(() => { d.style.transform = `translate(${b.left + 60 - a.left - a.width / 2}px, ${b.top + b.height / 2 - a.top - a.height / 2}px) scale(.4)`; d.style.opacity = '0'; });
    setTimeout(() => d.remove(), 650);
  }

  // ---------- pointer and keyboard on the views ----------
  function wire() {
    const fl = $('#flow'), nt = $('#net');
    fl.addEventListener('pointermove', e => {
      const n = e.target.closest('.node'), l = e.target.closest('.link');
      if (n) showTip('setting', {i: +n.dataset.n === HOME_END ? HOME : +n.dataset.n}, {x: e.clientX, y: e.clientY});
      else if (l) showTip('link', pickLink(+l.dataset.a, +l.dataset.b), {x: e.clientX, y: e.clientY});
      else hideTip();
    });
    fl.addEventListener('pointerleave', () => hideTip());
    const flowPick = t => {
      const n = t.closest('.node'), l = t.closest('.link');
      if (n) {
        const i = +n.dataset.n;
        if (i === HOME || i === HOME_END || i === DEATH) { play('refuse'); say(n, 'Home and Died aren\'t places care happens: pick a link into or out of them'); return; }
        change(() => { st.setting = st.setting === i ? -1 : i; st.link = null; }, n);
      }
      else if (l) { const k = pickLink(+l.dataset.a, +l.dataset.b); change(() => { st.link = st.link && st.link.a === k.a && st.link.b === k.b && st.link.kind === k.kind ? null : k; st.setting = -1; }, l); }
    };
    fl.addEventListener('click', e => flowPick(e.target));
    nt.addEventListener('pointermove', e => {
      const n = e.target.closest('.nd'), ed = e.target.closest('.edge'), h = e.target.closest('.hull,.hlab');
      if (n) { const nd = net.nodes[+n.dataset.i]; focusNode(+n.dataset.i); showTip(nd.kind, {i: nd.i}, {x: e.clientX, y: e.clientY}); }
      else if (ed) { const x = net.edges[+ed.dataset.e]; focusNode(-1); showTip('edge', {d: x.d, p: x.p, v: x.v, lift: x.lift}, {x: e.clientX, y: e.clientY}); }
      else if (h) { const b = net.C[+h.dataset.c]; showTip('cluster', {c: b.c, label: b.label, n: b.members.length, dx: b.members.filter(i => net.nodes[i].kind === 'dx').map(i => net.nodes[i].i)}, {x: e.clientX, y: e.clientY}); }
      else { focusNode(-1); hideTip(); }
    });
    nt.addEventListener('pointerleave', () => { hideTip(); });
    const netPick = t => {
      const n = t.closest('.nd'), ed = t.closest('.edge'), h = t.closest('.hull,.hlab');
      if (n) { const nd = net.nodes[+n.dataset.i]; change(() => toggle(nd.kind === 'dx' ? st.dx : st.px, nd.i), n); }
      else if (ed) { const x = net.edges[+ed.dataset.e]; change(() => { st.dx = new Set([x.d]); st.px = new Set([x.p]); }, ed); }
      else if (h) { const b = net.C[+h.dataset.c]; change(() => toggle(st.group, b.group), h); }
    };
    nt.addEventListener('click', e => netPick(e.target));
    // keyboard: focus shows the same tooltip, Enter or Space picks
    [fl, nt].forEach(svg => {
      svg.addEventListener('focusin', e => { const t = e.target, r = t.getBoundingClientRect(), at = {x: r.left + r.width / 2, y: r.top + r.height / 2};
        if (t.classList.contains('node')) showTip('setting', {i: +t.dataset.n === HOME_END ? HOME : +t.dataset.n}, at);
        else if (t.classList.contains('link')) showTip('link', pickLink(+t.dataset.a, +t.dataset.b), at);
        else if (t.classList.contains('nd')) { const nd = net.nodes[+t.dataset.i]; focusNode(+t.dataset.i); showTip(nd.kind, {i: nd.i}, at); } });
      svg.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); (svg === fl ? flowPick : netPick)(e.target); } });
    });
    $('#chips').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.clear !== undefined) { change(() => { st.y = [Y0, YEARS[NY - 1]]; st.dx.clear(); st.px.clear(); st.band.clear(); st.group.clear(); st.setting = -1; st.link = null; }); play('clear'); return; }
      const k = b.dataset.k, v = +b.dataset.v;
      change(() => { if (k === 'y') st.y = [Y0, YEARS[NY - 1]]; else if (k === 'link') st.link = null; else if (k === 'setting') st.setting = -1; else if (k === 'group') st.group.delete(b.dataset.v); else st[k].delete(v); });
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') { hideTip(true); closePanel(); }
      if ((e.key === 'z' || e.key === 'Z') && !e.target.closest('input,select,textarea') && undo.length) { restore(undo.pop()); play('clear'); render(); }
    });
    $('#measure').addEventListener('change', e => { st.measure = e.target.value; play('toggle'); render(); });
    $('#per').addEventListener('change', e => { st.per = e.target.checked; render(); });
    $('#generic').addEventListener('change', e => { st.generic = e.target.checked; net.pos = {}; render(); });
    $$('[data-look]').forEach(b => b.addEventListener('click', () => setLook(b.dataset.look)));
    $$('[data-panel]').forEach(b => b.addEventListener('click', () => openPanel(b.dataset.panel)));
    $('#sound').addEventListener('click', () => { if (window.FEEL) { FEEL.setSound(!FEEL.sound); $('#sound').setAttribute('aria-pressed', FEEL.sound); $('#sound').textContent = FEEL.sound ? '🔊' : '🔇'; } });
    let rT = 0; addEventListener('resize', () => { clearTimeout(rT); rT = setTimeout(() => { net.pos = {}; render(); }, 150); });
  }

  // ---------- the side panel: about the data, held lines, export, looks ----------
  function openPanel(which) {
    const p = $('#panel'); if (p.dataset.open === which) return closePanel();
    p.dataset.open = which; p.classList.add('open'); play('open');
    $$('[data-panel]').forEach(b => b.setAttribute('aria-expanded', b.dataset.panel === which));
    p.innerHTML = `<button type="button" class="x" aria-label="Close">×</button>` + ({about, held, exp, look: looks})[which]();
    $('.x', p).addEventListener('click', closePanel);
    if (which === 'exp') {
      $('#gexf').addEventListener('click', () => download('bonkers-map.gexf', gexfText(), 'application/xml'));
      $('#csv').addEventListener('click', () => download('bonkers-pairings.csv', csvText(), 'text/csv'));
      $('#gexfc').addEventListener('click', e => copy(e.currentTarget, gexfText()));
      $('#csvc').addEventListener('click', e => copy(e.currentTarget, csvText()));
    }
    if (which === 'look') $$('[data-look]', p).forEach(b => b.addEventListener('click', () => setLook(b.dataset.look)));
  }
  function closePanel() { const p = $('#panel'); if (!p.classList.contains('open')) return; p.classList.remove('open'); p.dataset.open = ''; play('close'); $$('[data-panel]').forEach(b => b.setAttribute('aria-expanded', 'false')); }
  function about() {
    const m = DATA.meta;
    return `<h3>Where this comes from</h3><p><b>Invented data.</b> ${fmt(m.robots)} robots, ${fmt(m.episodes)} episodes of care and ${fmt(m.lines)} claim lines over ${m.y0}–${m.y1}, generated from rows by <code>gen.py</code> (scale ${m.scale}, hash-seeded: the same on any machine). The robots are the tell; the conditions, procedures, code systems and the years things arrived are real in shape only, and each row's note says where that shape comes from. <a href="https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md" target="_blank" rel="noopener">How we make synthetic data to stress our process</a>.</p>`
      + `<h3>How the page reads it</h3><p>Lines arrive with a code, not a condition. <code>rolls.py</code> reads each code through a dated crosswalk (words before 1979, ICD-9-CM to September 2015, ICD-10-CM after) and holds what it can't read honestly. The page adds up the rolls: ${fmt(T.steps.n)} step rows and ${fmt(T.procs.n)} procedure rows, each measure summed once per grain, so any filter adds up without double counting. Distinct robots are exact only per year.</p>`
      + `<h3>Rows behind this page</h3><ul class="rows">${['settings', 'dx', 'px', 'pairs', 'transitions', 'trends', 'eras', 'code_changes', 'events', 'busters', 'tooltips', 'looks', 'groups'].map(n => `<li><code>rows/${n}.csv</code></li>`).join('')}</ul>`;
  }
  function held() {
    const by = {}; DATA.holds.forEach(h => by[h.buster] = (by[h.buster] || 0) + h.lines);
    return `<h3>Held, not guessed</h3><p>Lines the rolls refused to read, by buster. They are counted here and left out of every chart.</p>`
      + R.busters.map(b => `<div class="bus"><b>${esc(b.id)}</b> ${esc(b.buster)}<small>${esc(b['what it breaks'])} → ${esc(b['how the rolls handle it'])}</small><span class="n">${by[b.id] ? fmt(by[b.id]) + ' lines held' : 'handled in place'}</span></div>`).join('');
  }
  function exp() {
    return `<h3>Take it with you</h3><p>The map as you see it now (${net.nodes.length} nodes, ${net.edges.length} edges, clusters and positions included):</p>`
      + `<button type="button" class="big" id="gexf">Download for Gephi (.gexf)</button><button type="button" class="big" id="gexfc">Copy the .gexf text</button><button type="button" class="big" id="csv">Download the pairings (.csv)</button><button type="button" class="big" id="csvc">Copy the pairings</button>`
      + `<p class="note">Where downloads are blocked (inside a claude.ai frame), Copy works: paste into a file named <code>bonkers-map.gexf</code> and open it in Gephi.</p>`
      + `<p class="note">For Tableau or Power BI, <code>export.py</code> also writes the rolls as plain CSVs (<code>out/rolls/</code>).</p>`;
  }
  function looks() {
    return `<h3>Two ways to see it</h3>` + Object.entries(LOOKS).map(([k, l]) => `<button type="button" class="lookcard${k === st.look ? ' on' : ''}" data-look="${k}"><b>${esc(l.name)}</b><small>${esc(l.why)}</small></button>`).join('');
  }
  // inside a claude.ai artifact a file goes through the downloads capability (the frame blocks plain links); elsewhere a link
  let saver = null;
  if (window.claude && window.claude.use) window.claude.use('downloads').then(d => { saver = d; }, () => {});
  function download(name, text, type) {
    if (saver) { saver.save({filename: name, data: text}).then(() => play('done'), () => play('refuse')); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], {type})); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); play('done');
  }
  function copy(btn, text) {
    const was = btn.textContent;
    navigator.clipboard.writeText(text).then(() => { btn.textContent = 'Copied'; play('done'); }, () => { btn.textContent = 'Copy was refused here'; play('refuse'); });
    setTimeout(() => btn.textContent = was, 1800);
  }
  function gexfText() {
    const x = s => esc(s), hex = c => { const m = /^#?([0-9a-f]{6})$/i.exec(c) || [0, '888888']; const n = parseInt(m[1], 16); return `r="${n >> 16}" g="${(n >> 8) & 255}" b="${n & 255}"`; };
    let out = `<?xml version="1.0" encoding="UTF-8"?>\n<gexf xmlns="http://gexf.net/1.3" xmlns:viz="http://gexf.net/1.3/viz" version="1.3">\n<meta><creator>DERPYBase bonkers (synthetic robots)</creator><description>${x($('#netcap').textContent)}</description></meta>\n<graph defaultedgetype="undirected">\n<attributes class="node"><attribute id="kind" title="kind" type="string"/><attribute id="cluster" title="cluster" type="string"/><attribute id="value" title="value" type="double"/></attributes>\n<nodes>\n`;
    net.nodes.forEach((nd, i) => { const p = net.pos[nd.key], b = net.C[nd.c]; out += `<node id="${x(nd.key)}" label="${x(nd.kind === 'dx' ? DX[nd.i].label : PX[nd.i].label)}"><attvalues><attvalue for="kind" value="${nd.kind}"/><attvalue for="cluster" value="${x(b.label)}"/><attvalue for="value" value="${nd.v}"/></attvalues><viz:color ${hex(b.color)}/><viz:position x="${p.x.toFixed(1)}" y="${(-p.y).toFixed(1)}" z="0"/><viz:size value="${(4 + Math.sqrt(nd.v) / 40).toFixed(2)}"/></node>\n`; });
    out += '</nodes>\n<edges>\n';
    net.edges.forEach((e, k) => out += `<edge id="${k}" source="${x(net.nodes[e.s].key)}" target="${x(net.nodes[e.t].key)}" weight="${e.v}"/>\n`);
    return out + '</edges>\n</graph>\n</gexf>\n';
  }
  function csvText() {
    const q = s => `"${String(s).replace(/"/g, '""')}"`;
    return 'condition,procedure,value,lift,cluster\n' + net.edges.map(e => [q(DX[e.d].label), q(PX[e.p].label), e.v, e.lift.toFixed(3), q(net.C[net.nodes[e.s].c].label)].join(',')).join('\n') + '\n';
  }
  function setLook(k) {
    if (!LOOKS[k]) return; st.look = k; const v = LOOKS[k].vars;
    Object.entries(v).forEach(([n, x]) => document.documentElement.style.setProperty('--' + n, x));
    document.documentElement.dataset.look = k;
    $$('[data-look]').forEach(b => b.classList.toggle('on', b.dataset.look === k));
    try { localStorage.setItem('bonkers-look', k); } catch (e) { /* private mode */ }
    play('morph'); hideTip(true); if (T) render();
  }

  // ---------- start ----------
  async function start() {
    let saved = null; try { saved = localStorage.getItem('bonkers-look'); } catch (e) { /* private mode */ }
    const q = new URLSearchParams(location.search).get('look');
    setLook(LOOKS[q] ? q : LOOKS[saved] ? saved : 'night');
    const t0 = performance.now();
    T = await decode();
    const ms = performance.now() - t0;
    const m = DATA.meta;
    $('#facts').textContent = `${fmt(m.robots)} robots · ${fmt(m.lines)} claim lines · ${m.y0}–${m.y1} · synthetic`;
    $('#loading').remove();
    tipEvents(); brushTimeline(); wire(); render();
    window.BONKERS = {st, T, render, scan, compile, net: () => net, decodeMs: ms, lastMs: () => lastMs, change, pickLink, HOME_END};
    document.documentElement.dataset.ready = '1';
  }
  start().catch(err => { const l = $('#loading'); if (l) l.textContent = 'Could not open the data: ' + err.message; throw err; });
})();
