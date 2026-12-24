// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Derpy Home, the team window. Everything it shows is a row in window_rows.js (built by build.py from ./rows and
// from the rows the team already keeps). This file knows how to DRAW a kind of thing (an AI, a ride, a ticket, a
// beat), how to run a kind of verb, and how to test a growth need; it knows no tab, ride, verb, look or stage by
// name. Effects go through the feel library (fx.js) by element kind, so reduced motion, Calm and sound all follow
// its rules. The map is drawn twice: lights on the GPU (WebGL2, or a 2D canvas when there is none) under an SVG of
// shapes and words, so every object stays focusable, readable and high-contrast whatever the GPU does.
(function () {
  'use strict';
  const W = window.WIN, FX = window.FX || null;
  const $ = s => document.querySelector(s);
  const store = { get: (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private mode: nothing kept */ } } };
  const by = (rows, k) => Object.fromEntries((rows || []).map(r => [r[k], r]));
  const words = s => String(s || '').split(/\s+/).filter(Boolean);
  const NOTE = Object.fromEntries(W.notes.map(n => [n.note, n.text]));
  const LOOKS = by(W.looks, 'look'), TABS = [...W.tabs].sort((a, b) => a.order - b.order), VERBS = W.verbs, LAYERS = W.layers;
  const STAGES = [...W.growth].sort((a, b) => a.order - b.order), SIDX = Object.fromEntries(STAGES.map((g, i) => [g.stage, i]));
  const FAM = by(W.families, 'family'), HOODS = [...W.hoods].sort((a, b) => a.order - b.order), LANES = by(W.lanes, 'status');
  const HOMES = by(W.homes, 'home'), METERS = by(W.meters, 'app'), FACT = by(W.factors, 'id'), PROV = by(W.providers, 'id');
  const CUE = by(W.cues, 'event'), REPLY = W.replies;
  const SYNTH = '../../' + W.synth_page;
  const reduced = () => (FX && FX.reduced && FX.reduced()) || matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ------------------------------------------------------------------ tiny DOM helpers (text only, never innerHTML)
  function h(tag, a, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(a || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v;
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (k === 'style') Object.assign(el.style, v); else el.setAttribute(k, v === true ? '' : v);
    }
    kids.flat().forEach(c => c != null && c !== false && el.append(c instanceof Node ? c : document.createTextNode(String(c))));
    return el;
  }
  const NS = 'http://www.w3.org/2000/svg';
  function sv(tag, a, ...kids) {
    const el = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(a || {})) { if (v == null || v === false) continue; if (k === 'text') el.textContent = v; else if (k.startsWith('on')) el.addEventListener(k.slice(2), v); else el.setAttribute(k, v); }
    kids.flat().forEach(c => c && el.append(c));
    return el;
  }
  const cue = (event, el) => { const c = CUE[event]; if (!c) return; if (FX && el && el.dataset && el.dataset.fx) FX.fire(el, c.fx); if (FX) FX.tone(c.tone, el); };
  function toast(text, bad) { const t = h('div', { class: 'toast' + (bad ? ' no' : ''), 'data-fx': 'toast', role: bad ? 'alert' : 'status' }, text);
    $('#toasts').append(t); if (FX) FX.fire(t, bad ? 'refuse' : 'enter'); setTimeout(() => t.remove(), bad ? 6500 : 4200); }
  const invented = () => h('a', { class: 'inv', href: SYNTH, target: '_blank', title: 'How we make synthetic data to stress our process' }, NOTE.invented);
  const ago = iso => { const m = (NOW() - Date.parse(iso)) / 60000; if (!isFinite(m)) return ''; if (m < 1) return 'just now'; if (m < 90) return Math.round(m) + ' min ago';
    if (m < 60 * 36) return Math.round(m / 60) + ' h ago'; return Math.round(m / 1440) + ' days ago'; };
  const hhmm = iso => iso ? iso.slice(11, 16) : '';

  // ------------------------------------------------------------------ state
  const S = {
    profile: store.get('dh.profile', 'team'), look: store.get('dh.look', 'midway'), tab: null,
    layers: new Set(JSON.parse(store.get('dh.layers', 'null') || 'null') || LAYERS.filter(l => l.default === '1').map(l => l.layer)),
    calm: store.get('dh.calm', '0') === '1', preview: null, room: new Set(), thread: null, sel: null, form: 'plain',
    drag: null, seen: store.get('dh.seen', ''), filter: null, day: null,
  };
  const P = {};  // per-profile session state: sent asks, extra talk, work copy, opened early, events, statuses
  function PS() {
    if (!P[S.profile]) {
      const saved = JSON.parse(store.get('dh.p.' + S.profile, '{}') || '{}');
      P[S.profile] = { asks: saved.asks || 0, early: new Set(saved.early || []), talk: [], events: [],
        work: W.work.filter(w => w.profile === S.profile).map(w => ({ ...w })), status: {} };
    }
    return P[S.profile];
  }
  const save = () => { const p = PS(); store.set('dh.p.' + S.profile, JSON.stringify({ asks: p.asks, early: [...p.early] })); };
  const PROFILE = () => W.profiles.find(p => p.profile === S.profile) || W.profiles[0];
  const NOW = () => Date.parse(PROFILE().day + 'T05:45:00Z') + (performance.now() - T0);
  const T0 = performance.now();
  const AGENTS = () => W.agents.filter(a => a.profile === S.profile).map(a => ({ ...a, status: PS().status[a.agent] || a.status }));
  const AG = () => by(AGENTS(), 'agent');
  const awake = a => a && (a.status === 'awake' || a.status === 'here');
  const colorOf = a => { if (!a) return 'var(--line)'; const dark = LOOKS[S.look].glow === '1';
    if (a.kind === 'home' && HOMES[a.home]) return dark ? HOMES[a.home].dark : HOMES[a.home].light;
    const f = FAM[a.family]; return f ? (dark ? f.dark : f.light) : 'var(--line)'; };
  const TALK = () => W.talk.filter(t => t.profile === S.profile).concat(PS().talk);
  const BEATS = () => W.beats.filter(b => b.profile === S.profile);
  const USAGE = () => W.usage.filter(u => u.profile === S.profile);
  const today = () => PROFILE().day;
  const nowUse = id => USAGE().find(u => u.agent === id && u.day === today());

  // ------------------------------------------------------------------ growth: which stage the grounds are at
  function metrics() {
    const ag = AGENTS(), n = k => ag.filter(a => a.kind === k).length;
    return { ais: ag.filter(a => !['human', 'home'].includes(a.kind)).length, asks: +PROFILE().asks_to_date + PS().asks,
      local: n('local'), boxes: n('box'), homes: n('home') };
  }
  const NEEDS = [['ais', 'needs_ais', 'AIs'], ['asks', 'needs_asks', 'questions asked'], ['local', 'needs_local', 'local models'], ['boxes', 'needs_boxes', 'boxes of your own'], ['homes', 'needs_homes', 'homes']];
  function stageIdx() {
    if (S.preview != null) return S.preview;
    const m = metrics(); let i = 0;
    STAGES.forEach((g, k) => { if (NEEDS.every(([mk, gk]) => m[mk] >= +g[gk])) i = Math.max(i, k); });
    return i;
  }
  const isOpen = (id, opensAt) => SIDX[opensAt] <= stageIdx() || PS().early.has(id);
  const tabOpen = t => isOpen('tab:' + t.tab, t.opens_at);
  const rideOpen = r => isOpen('ride:' + r.ride, r.opens_at);
  let lastStage = null;
  function checkGrowth() {
    const i = stageIdx();
    if (lastStage != null && i > lastStage && S.preview == null) {
      const g = STAGES[i], opened = TABS.filter(t => SIDX[t.opens_at] === i).map(t => t.label);
      toast(`${g.glyph} Your grounds grew into ${g.name.toLowerCase()}. ${opened.length ? opened.join(' and ') + ' opened. ' : ''}${W.rides.filter(r => SIDX[r.opens_at] === i).length} rides moved onto empty lots.`);
      cue('grow', $('#growchip')); GLX.wave(1.4);
    }
    lastStage = i;
  }

  // ------------------------------------------------------------------ the GPU layer: lights under the map
  const GLX = (function () {
    const cv = $('#gl'); let gl = null, ctx = null, prog, buf, mode = 'none', pts = [], waves = [], bursts = [], raf = 0;
    try { gl = cv.getContext('webgl2', { premultipliedAlpha: true, antialias: false }); } catch (e) { gl = null; }
    if (gl) {
      const vs = `#version 300 es
        in vec2 p; in float sz; in vec4 c; in float sh; uniform vec2 res; uniform float dpr; out vec4 vc; out float vs;
        void main(){ vec2 q = p / res * 2.0 - 1.0; gl_Position = vec4(q.x, -q.y, 0, 1); gl_PointSize = sz * dpr; vc = c; vs = sh; }`;
      const fs = `#version 300 es
        precision mediump float; in vec4 vc; in float vs; out vec4 o;
        void main(){ float d = length(gl_PointCoord - .5) * 2.; float a;
          if (vs < .5) a = exp(-d * d * 3.2);                       // glow
          else if (vs < 1.5) a = smoothstep(.06, 0., abs(d - .86)) ; // ring
          else a = smoothstep(1., .55, d);                           // spark
          a *= vc.a; if (d > 1.) discard; o = vec4(vc.rgb * a, a); }`;
      const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
      try {
        prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(prog);
        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('link');
        buf = gl.createBuffer(); mode = 'webgl2';
      } catch (e) { gl = null; }
    }
    if (!gl) { ctx = cv.getContext('2d'); mode = ctx ? 'canvas' : 'none'; }
    document.documentElement.dataset.gpu = mode;
    const rgb = c => { const m = /^#?([0-9a-f]{6})$/i.exec(String(c).trim()); if (!m) return [1, .8, .35]; const n = parseInt(m[1], 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
    function size() { const r = cv.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); if (cv.width !== Math.round(r.width * d)) { cv.width = Math.round(r.width * d); cv.height = Math.round(r.height * d); } return [r.width, r.height, d]; }
    function paint(list) {
      const [w, hgt, d] = size();
      if (gl) {
        const a = new Float32Array(list.length * 8); list.forEach((p, i) => a.set(p, i * 8));
        gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(prog);
        gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, a, gl.DYNAMIC_DRAW);
        const at = (n, k, off) => { const l = gl.getAttribLocation(prog, n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, k, gl.FLOAT, false, 32, off * 4); };
        at('p', 2, 0); at('sz', 1, 2); at('c', 4, 3); at('sh', 1, 7);
        gl.uniform2f(gl.getUniformLocation(prog, 'res'), w, hgt); gl.uniform1f(gl.getUniformLocation(prog, 'dpr'), d);
        gl.drawArrays(gl.POINTS, 0, list.length);
      } else if (ctx) {   // the simplified look for machines without a GPU: same lights, fewer of them, plain gradients
        ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, w, hgt); ctx.globalCompositeOperation = 'lighter';
        list.forEach((p, i) => { if (p[7] === 2 && i % 2) return; const [x, y, s, r, g, b, al, shp] = p, rad = s / 2, col = `${r * 255 | 0},${g * 255 | 0},${b * 255 | 0}`;
          if (shp === 1) { ctx.strokeStyle = `rgba(${col},${al})`; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad * .86, 0, 6.283); ctx.stroke(); return; }
          const gr = ctx.createRadialGradient(x, y, 0, x, y, rad); gr.addColorStop(0, `rgba(${col},${al})`); gr.addColorStop(1, `rgba(${col},0)`); ctx.fillStyle = gr; ctx.fillRect(x - rad, y - rad, rad * 2, rad * 2); });
      }
    }
    let scene = null;
    function frame(t) {
      raf = 0; if (!scene || S.look !== 'midway') return paint([]);
      const still = reduced(), calm = S.calm, out = [], time = still ? 0 : t / 1000;
      for (const g of scene.glows) out.push([g.x, g.y, g.s * (calm ? .7 : 1), ...rgb(g.c), g.a * (calm ? .6 : 1), 0]);
      for (const f of scene.flows) {
        const n = Math.max(1, Math.round(f.n * (calm ? .35 : 1)));
        for (let i = 0; i < n; i++) { let u = ((time * f.speed) + i / n) % 1; if (f.back) u = 1 - u;
          const q = bez(f, u); out.push([q[0], q[1], f.size, ...rgb(f.c), .85, 2]); out.push([q[0], q[1], f.size * 3.2, ...rgb(f.c), .18, 0]); }
      }
      for (const o of scene.orbits) { const k = o.n; for (let i = 0; i < k; i++) { const a = i / k * 6.283 + time * .12 * (o.dir || 1);
        out.push([o.x + Math.cos(a) * o.r, o.y + Math.sin(a) * o.r, 5, ...rgb(o.c), .9, 2]); } }
      const now = performance.now();
      bursts = bursts.filter(b => now - b.t0 < b.ms);
      for (const b of bursts) { const u = (now - b.t0) / b.ms; for (let i = 0; i < 6; i++) { const v = Math.max(0, Math.min(1, u - i * .04)); const q = bez(b.f, b.back ? 1 - v : v);
        out.push([q[0], q[1], 9 - i, ...rgb(b.c), .95 - i * .12, 2]); } out.push([...bez(b.f, b.back ? 1 - u : u), 34, ...rgb(b.c), .35, 0]); }
      waves = waves.filter(w => now - w.t0 < w.ms);
      for (const w of waves) { const u = (now - w.t0) / w.ms; out.push([scene.cx, scene.cy, 40 + u * scene.R * 2.1, ...rgb(w.c), (1 - u) * .7, 1]); }
      paint(out);
      if (!still && S.look === 'midway' && !document.hidden) raf = requestAnimationFrame(frame);
      else if (bursts.length || waves.length) raf = requestAnimationFrame(frame);
    }
    const bez = (f, u) => { const a = 1 - u; return [a * a * f.x0 + 2 * a * u * f.x1 + u * u * f.x2, a * a * f.y0 + 2 * a * u * f.y1 + u * u * f.y2]; };
    const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };
    return { mode, set(sc) { scene = sc; kick(); }, kick,
      burst(f, c, back) { if (reduced()) return; bursts.push({ f, c, back, t0: performance.now(), ms: 900 }); kick(); },
      wave(m, c) { if (reduced()) return; waves.push({ t0: performance.now(), ms: 1600 * (m || 1), c: c || LOOKS[S.look].accent }); kick(); },
      running: () => !!raf,
      stats: () => ({ mode, scene: scene && { glows: scene.glows.length, flows: scene.flows.length, orbits: scene.orbits.length } }) };
  })();

  // ------------------------------------------------------------------ layout of the map
  let geo = {};      // id -> {x,y,r}
  let paths = {};    // agent id -> bezier from you
  function layoutGrounds(w, hgt) {
    const cx = w / 2, cy = hgt / 2 + 10, R = Math.min(w, hgt) / 2 * .9, ag = AGENTS(); geo = { _c: { x: cx, y: cy, R } }; paths = {};
    const center = W.rings.find(r => r.radius === '0'), centerHolds = words(center && center.holds);
    const claimed = new Set();
    ag.forEach(a => { if (centerHolds.includes(a.kind) || centerHolds.includes('home:' + a.home) && a.kind === 'home') { claimed.add(a.agent); geo[a.agent] = { x: cx, y: cy, r: a.kind === 'human' ? 24 : R * .15 }; } });
    for (const ring of W.rings) {
      if (ring.radius === '0' || ring.holds === 'ride') continue;
      const mem = ag.filter(a => !claimed.has(a.agent) && words(ring.holds).includes(a.kind));
      const f = +ring.from_deg, t = +ring.to_deg, full = t - f >= 360, rad = +ring.radius * R;
      mem.forEach((a, i) => { const u = full ? i / mem.length : (mem.length === 1 ? .5 : i / (mem.length - 1)); const ang = (f + (t - f) * u) * Math.PI / 180 + (full ? -Math.PI / 2 : 0);
        geo[a.agent] = { x: cx + Math.cos(ang) * rad, y: cy + Math.sin(ang) * rad, r: { cloud: 30, box: 26, local: 19, home: 22 }[a.kind] || 20 }; claimed.add(a.agent); });
    }
    const rr = +W.rings.find(r => r.holds === 'ride').radius * R, rides = ridesInOrder();
    rides.forEach((r, i) => { const ang = i / rides.length * Math.PI * 2 - Math.PI / 2 + Math.PI / rides.length; geo['ride:' + r.ride] = { x: cx + Math.cos(ang) * rr, y: cy + Math.sin(ang) * rr, r: 15, ang }; });
    const you = ag.find(a => a.kind === 'human');
    ag.forEach(a => { if (a === you || !geo[a.agent] || !you) return; const p0 = geo[you.agent], p2 = geo[a.agent];
      const mx = (p0.x + p2.x) / 2, my = (p0.y + p2.y) / 2, dx = p2.x - p0.x, dy = p2.y - p0.y, L = Math.hypot(dx, dy) || 1;
      paths[a.agent] = { x0: p0.x, y0: p0.y, x1: mx - dy / L * L * .18, y1: my + dx / L * L * .18, x2: p2.x, y2: p2.y }; });
  }
  const ridesInOrder = () => HOODS.flatMap(hd => W.rides.filter(r => r.hood === hd.hood));

  // ------------------------------------------------------------------ drawing the map
  function draw() {
    const svg = $('#map'), r = svg.getBoundingClientRect(); svg.replaceChildren();
    svg.setAttribute('viewBox', `0 0 ${r.width} ${r.height}`);
    if (LOOKS[S.look].stage === 'lanes') drawLanes(svg, r.width, r.height); else drawGrounds(svg, r.width, r.height);
    if (FX) FX.bind(svg);
    drawChrome();
  }
  function objG(kind, id, label, extra) {
    return sv('g', Object.assign({ 'data-kind': kind, 'data-id': id, tabindex: 0, role: 'button', 'aria-label': label, 'data-fx': kind === 'ride' ? 'bubble' : 'node' }, extra || {}));
  }
  function usageArc(g, a, x, y, rad) {
    if (!S.layers.has('rings') || !['cloud', 'box'].includes(a.kind)) return;
    const u = nowUse(a.agent); if (!u || u.window_pct === '') return;
    const pct = Math.min(100, +u.window_pct), stale = (NOW() - Date.parse(u.read_at)) > 864e5, C = 2 * Math.PI * rad;
    g.append(sv('circle', { class: 'ring-bg', cx: x, cy: y, r: rad }));
    g.append(sv('circle', { class: 'ring' + (stale ? ' stale' : ''), cx: x, cy: y, r: rad, stroke: pct >= 85 ? '#e5484d' : colorOf(a),
      'stroke-dasharray': `${C * pct / 100} ${C}`, transform: `rotate(-90 ${x} ${y})`, 'data-pct': u.window_pct, 'data-stale': stale ? 1 : 0 }));
    if (+u.window_pct > 100) g.append(sv('text', { x, y: y - rad - 4, 'text-anchor': 'middle', class: 'sub', text: 'over' }));
  }
  function tickets(g, a, x, y, rad) {
    if (!S.layers.has('tickets')) return;
    const mine = PS().work.filter(w => w.owner === a.agent && !+(LANES[w.status] || {}).closed);
    mine.forEach((w, i) => g.append(sv('rect', { class: 'ticket', x: x + rad + 4 + i * 9, y: y - 8, width: 7, height: 16, rx: 1.5, fill: LANES[w.status].colour,
      'data-item': w.item }, sv('title', { text: `${w.title} (${LANES[w.status].label})` }))));
  }
  function xr(g, x, y, text) { if (S.layers.has('xray')) g.append(sv('text', { class: 'xr', x, y, 'text-anchor': 'middle', text })); }

  function drawGrounds(svg, w, hgt) {
    layoutGrounds(w, hgt);
    const ag = AGENTS(), you = ag.find(a => a.kind === 'human'), c = geo._c, talk = TALK();
    const glows = [], flows = [], orbits = [], dark = LOOKS[S.look].glow === '1';
    // the Green
    const green = ag.find(a => a.kind === 'home' && geo[a.agent] && geo[a.agent].x === c.x && geo[a.agent].y === c.y);
    if (green) { const gg = objG('agent', green.agent, green.name + ': ' + green.about); gg.append(sv('circle', { class: 'hit', cx: c.x, cy: c.y, r: geo[green.agent].r, fill: 'none', style: `stroke:${colorOf(green)};stroke-width:2;fill:color-mix(in srgb, ${colorOf(green)} 10%, transparent)` }));
      gg.append(sv('text', { x: c.x, y: c.y - geo[green.agent].r - 6, 'text-anchor': 'middle', class: 'sub', text: (HOMES.green && HOMES.green.emblem || '') + ' ' + green.name })); svg.append(gg); }
    // paths first, under everything
    for (const a of ag) { const p = paths[a.agent]; if (!p) continue; const n = talk.filter(t => (t.from === a.agent || words(t.to).includes(a.agent))).length;
      svg.append(sv('path', { class: 'path' + (n ? ' hot' : ''), d: `M${p.x0},${p.y0} Q${p.x1},${p.y1} ${p.x2},${p.y2}`, 'stroke-dasharray': GLX.mode === 'none' || !S.layers.has('flows') ? '3 5' : null }));
      if (S.layers.has('flows') && n) {
        const outN = talk.filter(t => t.from !== a.agent && words(t.to).includes(a.agent)).length, inN = talk.filter(t => t.from === a.agent).length;
        if (outN) flows.push({ ...p, n: 2 + outN * 2, speed: .09 + outN * .01, size: 4, c: LOOKS[S.look].accent });
        if (inN) flows.push({ ...p, n: 2 + inN * 2, speed: .07 + inN * .01, size: 4, c: colorOf(a), back: true });
      }
    }
    // the rides ring
    if (S.layers.has('rides')) {
      let rideIdx = 0;
      HOODS.forEach(hd => { const mine = W.rides.filter(r => r.hood === hd.hood); if (!mine.length) return;
        const step = Math.PI * 2 / W.rides.length, a0 = geo['ride:' + mine[0].ride].ang - step * .42, a1 = geo['ride:' + mine[mine.length - 1].ride].ang + step * .42, rr = c.R * .72;
        const P = a => [c.x + Math.cos(a) * rr, c.y + Math.sin(a) * rr], [x0, y0] = P(a0), [x1, y1] = P(a1), am = (a0 + a1) / 2, flip = Math.sin(am) > .15;
        const id = 'hood-' + hd.hood, d = flip ? `M${x1},${y1} A${rr},${rr} 0 0 0 ${x0},${y0}` : `M${x0},${y0} A${rr},${rr} 0 0 1 ${x1},${y1}`;
        svg.append(sv('path', { id, d, fill: 'none', stroke: HOOD_C(hd.hood), 'stroke-width': 2, 'stroke-opacity': .55, 'stroke-linecap': 'round' }));
        const t = sv('text', { class: 'hood', dy: flip ? 12 : -5 }); t.append(sv('textPath', { href: '#' + id, startOffset: '50%', 'text-anchor': 'middle', text: hd.glyph + ' ' + hd.name })); svg.append(t); });
      ridesInOrder().forEach(r => {
        const p = geo['ride:' + r.ride], open = rideOpen(r), g = objG('ride', r.ride, `${r.name}${open ? '' : ' (empty lot, opens at ' + r.opens_at + ')'}: ${r.about}`, { class: open ? 'ride-m' : 'lot' });
        g.append(sv('circle', { class: 'hit', cx: p.x, cy: p.y, r: p.r }));
        g.append(sv('text', { x: p.x, y: p.y + 4.5, 'text-anchor': 'middle', style: 'font-size:14px;stroke-width:0', text: open ? r.glyph : '·' }));
        const out = 1.0 + (rideIdx++ % 2 ? 40 : 24) / (c.R * .82); const lx = c.x + (p.x - c.x) * out, ly = c.y + (p.y - c.y) * out;
        g.append(sv('text', { x: lx, y: ly + 3, 'text-anchor': Math.cos(p.ang) > .3 ? 'start' : Math.cos(p.ang) < -.3 ? 'end' : 'middle', class: open ? '' : 'sub', style: 'font-size:10.5px', text: open ? r.name : 'lot: ' + STAGES[SIDX[r.opens_at]].name.toLowerCase() }));
        xr(g, p.x, p.y + 28, 'rides.csv · ' + r.ride);
        svg.append(g);
        if (open) glows.push({ x: p.x, y: p.y, s: 46, c: HOOD_C(r.hood), a: .5 });
      });
    }
    // AIs, homes and you
    for (const a of ag) {
      const p = geo[a.agent]; if (!p || a === green) continue;
      if (a.kind === 'home' && !S.layers.has('homes')) continue;
      const col = colorOf(a), g = objG('agent', a.agent, `${a.name}: ${a.about}`);
      g.style.setProperty('--fx-c', col);
      const shape = a.kind === 'cloud' ? tent(p.x, p.y, p.r) : a.kind === 'home' ? house(p.x, p.y, p.r) : null;
      if (shape) g.append(sv('path', { class: 'hit', d: shape, style: `stroke:${col};stroke-width:2` }));
      else g.append(sv('circle', { class: 'hit', cx: p.x, cy: p.y, r: p.r, style: `stroke:${col};stroke-width:2${a.kind === 'local' ? ';stroke-dasharray:3 2' : ''}` }));
      const glyph = a.kind === 'home' ? (HOMES[a.home] || {}).emblem : a.kind === 'human' ? '🙂' : a.name.slice(0, 1);
      g.append(sv('text', { x: p.x, y: p.y + 5, 'text-anchor': 'middle', style: `font-size:${a.kind === 'human' ? 18 : 14}px;font-weight:700;stroke-width:0;fill:${a.kind === 'home' || a.kind === 'human' ? 'var(--ink)' : col}`, text: glyph || '' }));
      g.append(sv('text', { x: p.x, y: p.y + p.r + 15, 'text-anchor': 'middle', text: a.name }));
      if (!awake(a)) g.append(sv('text', { x: p.x, y: p.y + p.r + 27, 'text-anchor': 'middle', class: 'sub', text: a.status === 'training' ? 'training' : 'asleep' }));
      usageArc(g, a, p.x, p.y, p.r + 7); tickets(g, a, p.x, p.y, p.r + 8);
      xr(g, p.x, p.y - p.r - 12, 'agents.csv · ' + a.agent);
      svg.append(g);
      glows.push({ x: p.x, y: p.y, s: p.r * (awake(a) ? 4.2 : 2.2), c: col, a: awake(a) ? .55 : .18 });
      if (a.kind === 'home' && S.layers.has('homes') && HOMES[a.home]) orbits.push({ x: p.x, y: p.y, r: p.r + 14, n: HOMES[a.home].residents.length, c: col, dir: a.agent.length % 2 ? 1 : -1 });
      if (a.kind === 'human' && S.layers.has('beats')) glows.push({ x: p.x, y: p.y, s: 120, c: LOOKS[S.look].accent, a: .35 });
    }
    // terrain: a fan of next moves off the selected ticket's owner
    if (S.sel && S.sel.kind === 'task') { const w = PS().work.find(x => x.item === S.sel.id), p = w && geo[w.owner];
      if (p) nextMoves(w).forEach((m, i, arr) => { const ang = -Math.PI / 2 + (i - (arr.length - 1) / 2) * .45, x2 = p.x + Math.cos(ang) * 70, y2 = p.y + Math.sin(ang) * 70 - 20;
        svg.append(sv('path', { class: 'fan', d: `M${p.x},${p.y} L${x2},${y2}` })); svg.append(sv('text', { x: x2, y: y2 - 4, 'text-anchor': 'middle', class: 'sub', text: m.cue + (m.ok ? '' : ' ✕') })); }); }
    GLX.set(dark ? { cx: c.x, cy: c.y, R: c.R, glows, flows, orbits } : null);
  }
  const HOOD_C = hd => ({ gate: '#ffcf5a', mirrors: '#b7a3f5', bigtop: '#ff8fb1', archive: '#86aef7', works: '#7ee2a8' })[hd] || '#ffcf5a';
  const tent = (x, y, r) => `M${x - r},${y + r * .7} L${x},${y - r} L${x + r},${y + r * .7} Q${x},${y + r * .45} ${x - r},${y + r * .7}Z`;
  const house = (x, y, r) => `M${x - r * .85},${y + r * .75} L${x - r * .85},${y - r * .15} L${x},${y - r} L${x + r * .85},${y - r * .15} L${x + r * .85},${y + r * .75}Z`;

  function drawLanes(svg, w, hgt) {
    GLX.set(null);
    const order = Object.fromEntries(W.lanes_order.map(k => [k.kind, +k.order])), ag = AGENTS().filter(a => a.kind !== 'home' || S.layers.has('homes')).sort((a, b) => order[a.kind] - order[b.kind]);
    const top = 104, left = 168, right = Math.max(260, w * .3), rowH = Math.max(22, Math.min(38, (hgt - top - 190) / (ag.length + 1)));
    const talk = TALK(), times = talk.map(t => Date.parse(t.at)).concat(BEATS().map(b => Date.parse(b.at)));
    const t0 = Math.min(...times) - 18e5, t1 = Math.max(...times, NOW() - 6e4) + 9e5, X = t => left + (t - t0) / (t1 - t0) * (w - left - right);
    geo = {}; const y0 = top + rowH;
    svg.append(sv('text', { x: 14, y: top - 18, class: 'sub', text: 'TODAY, ' + PROFILE().day }));
    for (let t = Math.ceil(t0 / 36e5) * 36e5; t < t1; t += 36e5) { svg.append(sv('line', { class: 'lane-line', x1: X(t), x2: X(t), y1: top - 8, y2: y0 + ag.length * rowH, 'stroke-dasharray': '2 4' }));
      svg.append(sv('text', { x: X(t), y: top - 12, 'text-anchor': 'middle', class: 'sub', text: new Date(t).toISOString().slice(11, 16) })); }
    svg.append(sv('text', { x: w - right + 14, y: top - 18, class: 'sub', text: 'WINDOW USED · OPEN WORK' }));
    // backstage lane on top
    if (S.layers.has('beats')) { svg.append(sv('text', { x: 14, y: top + rowH / 2 + 4, class: 'sub', text: '🎭 Backstage' }));
      BEATS().concat(PS().events).forEach((b, i) => { const g = objG('event', 'beat:' + i, b.text); g.append(sv('rect', { class: 'hit', x: X(Date.parse(b.at)) - 3, y: top + 6, width: 6, height: rowH - 12, rx: 1 })); svg.append(g); }); }
    ag.forEach((a, i) => {
      const y = y0 + i * rowH, col = colorOf(a), g = objG('agent', a.agent, `${a.name}: ${a.about}`, { 'data-fx': 'cell' });
      g.append(sv('rect', { class: 'hit lane-bg', x: 8, y: y + 2, width: w - 16, height: rowH - 4, rx: 2, style: i % 2 ? 'opacity:.55' : '' }));
      g.append(sv('rect', { x: 8, y: y + 2, width: 4, height: rowH - 4, fill: col }));
      g.append(sv('text', { x: 20, y: y + rowH / 2 + 4, text: a.name + (awake(a) ? '' : ' · ' + (a.status === 'training' ? 'training' : 'asleep')) }));
      xr(g, 120, y + rowH - 6, 'agents.csv · ' + a.agent);
      // window bar
      const u = nowUse(a.agent), bx = w - right + 14, bw = right * .45;
      if (S.layers.has('rings') && u && u.window_pct !== '' && ['cloud', 'box'].includes(a.kind)) { const pct = Math.min(100, +u.window_pct), stale = (NOW() - Date.parse(u.read_at)) > 864e5;
        g.append(sv('rect', { x: bx, y: y + rowH / 2 - 5, width: bw, height: 10, fill: 'var(--line)', rx: 1 }));
        g.append(sv('rect', { class: 'ring' + (stale ? ' stale' : ''), x: bx, y: y + rowH / 2 - 5, width: bw * pct / 100, height: 10, fill: stale ? 'none' : pct >= 85 ? '#c62828' : col, stroke: col, rx: 1, 'data-pct': u.window_pct, 'data-stale': stale ? 1 : 0 }));
        g.append(sv('text', { x: bx + bw + 6, y: y + rowH / 2 + 4, class: 'sub', text: (+u.window_pct > 100 ? 'over ' : '') + u.window_pct + '%' + (stale ? ' (old)' : '') })); }
      else if (S.layers.has('rings') && ['local', 'home'].includes(a.kind)) g.append(sv('text', { x: bx, y: y + rowH / 2 + 4, class: 'sub', text: 'no window, runs here' }));
      geo[a.agent] = { x: bx + bw + 60, y: y + rowH / 2, r: 6, lane: y };
      if (S.layers.has('tickets')) PS().work.filter(x => x.owner === a.agent && !+(LANES[x.status] || {}).closed).forEach((x, k) => g.append(sv('rect', { class: 'ticket', x: bx + bw + 52 + k * 10, y: y + rowH / 2 - 7, width: 8, height: 14, fill: LANES[x.status].colour, 'data-item': x.item }, sv('title', { text: x.title }))));
      svg.append(g);
    });
    // talk: a dot on the sender's lane, a hollow dot on each receiver's, joined by a thin line
    if (S.layers.has('flows')) talk.forEach((t, i) => { const fy = geo[t.from], x = X(Date.parse(t.at)); if (!fy) return;
      words(t.to).forEach(to => { const ty = geo[to]; if (ty) svg.append(sv('line', { x1: x, x2: x, y1: fy.y, y2: ty.y, stroke: colorOf(AG()[t.from]), 'stroke-width': 1, opacity: .5 })); if (ty) svg.append(sv('circle', { cx: x, cy: ty.y, r: 3.5, fill: 'var(--surface)', stroke: colorOf(AG()[t.from]) })); });
      const g = objG('message', t.thread + '#' + i, `${(AG()[t.from] || {}).name}: ${t.text}`); g.append(sv('circle', { class: 'hit', cx: x, cy: fy.y, r: 5.5, style: `fill:${colorOf(AG()[t.from])};stroke:var(--bg)` })); svg.append(g); });
    // the Carnival along the bottom: each ride a square, empty lots dashed
    if (S.layers.has('rides')) { const rides = ridesInOrder(), yb = Math.min(hgt - 112, y0 + ag.length * rowH + 40), step = Math.min(30, (w - 40) / rides.length);
      svg.append(sv('text', { x: 14, y: yb - 10, class: 'sub', text: '🎡 BRAIN CARNIVAL · ' + rides.filter(rideOpen).length + ' of ' + rides.length + ' rides open' }));
      rides.forEach((r, i) => { const open = rideOpen(r), x = 14 + i * step, g = objG('ride', r.ride, `${r.name}: ${r.about}`, { class: open ? 'ride-m' : 'lot' });
        g.append(sv('rect', { class: 'hit', x, y: yb, width: step - 4, height: step - 4, rx: 1 })); g.append(sv('text', { x: x + (step - 4) / 2, y: yb + step / 2 + 2, 'text-anchor': 'middle', style: 'font-size:13px;stroke-width:0', text: open ? r.glyph : '' }));
        geo['ride:' + r.ride] = { x: x + step / 2, y: yb + step / 2, r: step / 2 }; svg.append(g); }); }
  }

  // ------------------------------------------------------------------ chrome: tabs, layers, growth chip, ribbon
  function drawChrome() {
    const i = stageIdx(), g = STAGES[i], nx = STAGES[i + 1], m = metrics();
    const chip = $('#growchip'); chip.replaceChildren(`${g.glyph} ${g.name}${S.preview != null ? ' (preview)' : ''}`);
    if (nx) { const done = NEEDS.filter(([mk, gk]) => m[mk] >= +nx[gk]).length; chip.append(h('span', { class: 'bar', title: `${done} of ${NEEDS.length} needs met for ${nx.name.toLowerCase()}` }, h('i', { style: { width: (done / NEEDS.length * 100) + '%' } }))); }
    chip.setAttribute('aria-label', `Your grounds: ${g.name}. Open Grow`);
    const needYou = PS().work.filter(w => w.status === 'done' || (w.owner && !awake(AG()[w.owner]) && !+(LANES[w.status] || {}).closed)).length;
    const newB = allEvents().filter(e => S.seen && e.at > S.seen).length, ag = AGENTS().filter(a => a.kind !== 'human');
    $('#ribbon').textContent = `${PROFILE().name} · ${ag.filter(awake).length} of ${ag.length} awake · ${needYou} need you · ${newB} new backstage`;
    // tabs
    const tabs = $('#tabs'); tabs.replaceChildren();
    TABS.forEach(t => { const open = tabOpen(t), sel = S.tab === t.tab;
      const b = h('button', { class: 'tab' + (open ? '' : ' locked'), role: 'tab', 'aria-selected': sel ? 'true' : 'false', 'data-fx': 'tab', 'data-kind': 'tab', 'data-id': t.tab,
        title: `${t.label} (${t.key}): ${t.about}${open ? '' : ' — opens at ' + STAGES[SIDX[t.opens_at]].name.toLowerCase()}`, onclick: () => openTab(sel ? null : t.tab) },
        h('span', { class: 'g', 'aria-hidden': 'true' }, open ? t.glyph : '🔒'), t.label);
      const n = badge(t.tab); if (n && open) b.append(h('span', { class: 'n', 'aria-label': n + ' new' }, n));
      tabs.append(b); });
    // layers
    const L = $('#layers'); L.replaceChildren();
    LAYERS.forEach(l => L.append(h('button', { 'aria-pressed': S.layers.has(l.layer) ? 'true' : 'false', 'data-fx': 'chip', title: `${l.about} (${l.key})${GLX.mode !== 'webgl2' && l.gpu ? ' · without a GPU: ' + l.fallback : ''}`,
      onclick: () => toggleLayer(l.layer) }, l.label)));
    $('#xraybtn').setAttribute('aria-pressed', S.layers.has('xray') ? 'true' : 'false');
    if (FX) { FX.bind($('#tabs')); FX.bind(L); }
  }
  function badge(tab) {
    if (tab === 'backstage') return allEvents().filter(e => S.seen && e.at > S.seen).length || '';
    if (tab === 'work') return PS().work.filter(w => w.status === 'done').length || '';
    if (tab === 'talk') return PS().talk.filter(t => t.from !== 'you' && !t.read).length || '';
    return '';
  }
  function toggleLayer(l) { S.layers.has(l) ? S.layers.delete(l) : S.layers.add(l); store.set('dh.layers', JSON.stringify([...S.layers])); draw(); }

  // ------------------------------------------------------------------ the rail
  function openTab(tab) {
    const was = S.tab; S.tab = tab; document.body.classList.toggle('panel-open', !!tab);
    if (tab && TABS.find(t => t.tab === tab) && !tabOpen(TABS.find(t => t.tab === tab))) {
      const t = TABS.find(x => x.tab === tab); renderLocked(t); cue('assign_no', $('#panel')); drawChrome(); return;
    }
    renderPanel(); drawChrome();
    cue(tab ? 'tab_open' : 'tab_close', $('#panel'));
    setTimeout(draw, reduced() ? 0 : 300);   // the stage re-centres beside the panel
    if (tab && was !== tab) { const lay = (TABS.find(t => t.tab === tab) || {}).layer; if (lay && by(LAYERS, 'layer')[lay] && !S.layers.has(lay)) toggleLayer(lay); }
  }
  function head(t) { return h('h2', {}, h('span', { 'aria-hidden': 'true' }, t.glyph), t.label, h('button', { class: 'ib x', 'data-fx': 'button', title: 'Fold the panel away (Esc)', onclick: () => openTab(null) }, '✕')); }
  function renderLocked(t) {
    const st = STAGES[SIDX[t.opens_at]];
    $('#panel').replaceChildren(h('div', { class: 'in' }, head(t), h('p', { class: 'about' }, t.about),
      h('div', { class: 'card' }, h('p', {}, `This opens when your grounds grow into ${st.name.toLowerCase()} ${st.glyph}: ${st.about}.`),
        h('button', { class: 'btn solid', 'data-fx': 'button', onclick: () => early('tab:' + t.tab) }, '🔓 Open it now'), ' ', h('button', { class: 'btn', 'data-fx': 'button', onclick: () => openTab('grow') }, 'See how it grows'))));
  }
  function renderPanel() {
    const pn = $('#panel'); if (!S.tab) { pn.replaceChildren(); return; }
    const look = LOOKS[S.look];
    if (look.rail === 'accordion') {
      const box = h('div', { class: 'in' }, h('h2', {}, '📒 Daybook', h('button', { class: 'ib x', 'data-fx': 'button', onclick: () => openTab(null), title: 'Fold away (Esc)' }, '✕')));
      TABS.forEach(t => { const open = tabOpen(t), d = h('details', { 'data-tab': t.tab, open: S.tab === t.tab || null }, h('summary', { class: open ? '' : 'locked' }, t.glyph, ' ', t.label, open ? '' : ' 🔒'));
        d.addEventListener('toggle', () => { if (d.open) { S.tab = t.tab; if (!d.querySelector('.body')) d.append(h('div', { class: 'body' }, open ? RENDER[t.tab]() : lockedBody(t))); drawChrome(); } });
        if (S.tab === t.tab) d.append(h('div', { class: 'body' }, open ? RENDER[t.tab]() : lockedBody(t)));
        box.append(d); });
      pn.replaceChildren(box);
    } else {
      const t = TABS.find(x => x.tab === S.tab);
      pn.replaceChildren(h('div', { class: 'in' }, head(t), h('p', { class: 'about' }, t.about), RENDER[t.tab]()));
    }
    if (S.tab !== 'talk' && S.tab !== lastRendered) pn.scrollTop = 0;
    lastRendered = S.tab;
    if (FX) FX.bind(pn);
  }
  let lastRendered = null;
  const lockedBody = t => h('div', {}, h('p', { class: 'muted small' }, `Opens at ${STAGES[SIDX[t.opens_at]].name.toLowerCase()}.`), h('button', { class: 'btn', 'data-fx': 'button', onclick: () => early('tab:' + t.tab) }, '🔓 Open it now'));
  function early(id) { PS().early.add(id); save(); toast('Opened early. Your grounds keep growing around it.'); cue('grow', $('#growchip')); renderPanel(); draw(); }

  // ---- Talk
  function renderTalk() {
    const ag = AGENTS(), talk = TALK(), threads = [...new Set(talk.map(t => t.thread))];
    if (!S.thread || !threads.includes(S.thread)) S.thread = threads[threads.length - 1] || null;
    PS().talk.forEach(t => { t.read = true; });
    const box = h('div', {});
    box.append(h('div', { class: 'threads' }, threads.map(th => { const first = talk.find(t => t.thread === th), orphan = first.from !== 'you';
      return h('button', { class: 'chip', 'aria-pressed': th === S.thread ? 'true' : 'false', 'data-fx': 'chip', title: first.text, onclick: () => { S.thread = th; renderPanel(); } },
        orphan ? '↘ ' : '', first.text.slice(0, 22) + (first.text.length > 22 ? '…' : '')); }),
      h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => { S.thread = 'new-' + Date.now(); renderPanel(); } }, '＋ new')));
    const msgs = talk.filter(t => t.thread === S.thread);
    if (msgs.length && msgs[0].from !== 'you') box.append(h('p', { class: 'muted small' }, '↘ This arrived on its own: no question of yours started it.'));
    const list = h('div', { class: 'msgs' });
    let i = 0;
    while (i < msgs.length) {
      const m = msgs[i];
      if (m.from === 'you') { list.append(msgEl(m)); i++; continue; }
      const run = []; while (i < msgs.length && msgs[i].from !== 'you') run.push(msgs[i++]);
      list.append(run.length > 1 ? h('div', { class: 'answers' }, h('div', { class: 'small muted' }, `${run.length} answers side by side`), run.map(msgEl)) : msgEl(run[0]));
    }
    box.append(list);
    if (msgs.some(m => m.synthetic === '1')) box.append(h('p', { class: 'small' }, invented()));
    // composer
    const room = S.room; if (!room.size) ag.filter(a => a.kind !== 'human' && awake(a)).slice(0, 1).forEach(a => room.add(a.agent));
    const to = h('div', { class: 'to', role: 'group', 'aria-label': 'Who to ask' },
      h('button', { class: 'chip', 'data-fx': 'chip', 'aria-pressed': ag.filter(a => a.kind !== 'human' && awake(a)).every(a => room.has(a.agent)) ? 'true' : 'false', title: 'Everyone awake',
        onclick: () => { const aw = ag.filter(a => a.kind !== 'human' && awake(a)); const all = aw.every(a => room.has(a.agent)); room.clear(); if (!all) aw.forEach(a => room.add(a.agent)); renderPanel(); } }, '🎪 the room'),
      ag.filter(a => a.kind !== 'human').map(a => h('button', { class: 'chip' + (awake(a) ? '' : ' off'), 'data-fx': 'chip', 'data-kind': 'agent', 'data-id': a.agent, 'aria-pressed': room.has(a.agent) ? 'true' : 'false',
        title: awake(a) ? a.about : `${a.name} is ${a.status}`, onclick: () => { room.has(a.agent) ? room.delete(a.agent) : room.add(a.agent); renderPanel(); } },
        h('span', { class: 'dot', style: { background: colorOf(a) } }), a.name)));
    const ta = h('textarea', { 'aria-label': 'Message', placeholder: 'Ask one AI, a few, or the whole room…', id: 'say' });
    const form = h('select', { 'aria-label': 'Send as (Carry)', title: 'Carry: send the same thought as raw words, a map or a spec', onchange: e => { S.form = e.target.value; } },
      ['plain', 'raw', 'map', 'spec'].map(f => h('option', { value: f, selected: S.form === f || null }, 'send as ' + f)));
    const long = h('input', { type: 'checkbox', id: 'long' });
    const send = h('button', { class: 'btn solid', 'data-fx': 'button', onclick: () => sendMsg(ta.value, long.checked) }, 'Send');
    ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) sendMsg(ta.value, long.checked); });
    box.append(h('div', { class: 'composer' }, to, ta, h('div', { class: 'row', style: { marginTop: '6px' } }, form, h('label', { class: 'small', title: 'Ask it anyway: a half-formed idea gets a bounded try' }, long, ' 🎯 long shot'), h('span', { class: 'grow1' }), send),
      h('div', { class: 'row small', style: { marginTop: '6px' } }, h('button', { class: 'chip', 'data-fx': 'chip', onclick: copyWorkflow, title: 'The same habits in any chat outside Derpy' }, '🧳 copy the take-home workflow'))));
    setTimeout(() => { const l = $('#panel'); if (l) l.scrollTop = l.scrollHeight; }, 0);
    return box;
  }
  function msgEl(m) {
    const a = AG()[m.from] || { name: m.from }, you = m.from === 'you', d = h('div', { class: 'msg' + (you ? ' you' : '') + (m.demo ? ' demo' : ''), 'data-kind': 'message', 'data-id': m.thread + '#' + TALK().indexOf(m), style: { '--c': colorOf(a) } },
      h('div', { class: 'who' }, you ? `You → ${words(m.to).map(x => (AG()[x] || {}).name || x).join(', ')}` : a.name, ' · ', hhmm(m.at), m.form === 'derpish' ? ' · 🐾 Derpish' : '', m.real ? ' · live' : ''),
      h('div', { class: m.form === 'derpish' ? 'derpish' : '' }, m.text));
    if (m.showDerpish && m.derpish && m.form !== 'derpish') d.append(h('div', { class: 'derpish small muted' }, '🐾 ' + m.derpish));
    if (m.consulted) d.append(h('div', { class: 'small muted' }, 'Consulted: ' + m.consulted));
    if (m.demo) d.append(h('div', { class: 'small muted' }, NOTE.demo));
    return d;
  }
  function copyWorkflow() { const url = new URL('../../docs/07-use-the-ai-workflow-anywhere.md', location.href).href;
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => toast('Copied the take-home workflow link: paste it into any chat.'), () => toast('The take-home workflow: ' + url)); }
  async function sendMsg(text, long) {
    text = String(text || '').trim(); const ag = AG(), to = [...S.room].filter(x => ag[x]);
    if (!text) { toast('Write something to send first.', true); return; }
    if (!to.length) { toast('Pick who to ask: one AI, a few, or the room.', true); return; }
    const p = PS(), th = S.thread && S.thread.startsWith('new-') || !S.thread ? 't' + Date.now() : S.thread, at = new Date(NOW()).toISOString();
    S.thread = th; p.talk.push({ profile: S.profile, thread: th, at, from: 'you', to: to.join(' '), form: S.form, text, consulted: '', synthetic: '0', derpish: '' });
    p.asks++; save();
    if (long) addWork({ title: 'Long shot: ' + text.slice(0, 60), kind: 'longshot', skills: '' }, 'Logged as a long shot: it gets a bounded try, and Backstage will say what it became.');
    cue('send', $('#say'));
    to.forEach(x => { if (paths[x]) GLX.burst(paths[x], LOOKS[S.look].accent, false); });
    renderPanel(); draw(); checkGrowth();
    for (const [k, x] of to.entries()) {
      const a = ag[x];
      if (!awake(a)) { p.talk.push({ profile: S.profile, thread: th, at, from: x, to: 'you', form: 'plain', text: `(${a.name} is ${a.status}; nothing was sent. Wake it from its menu, or hand this to someone awake.)`, consulted: '', synthetic: '0', demo: false }); if (S.tab === 'talk') renderPanel(); continue; }
      await new Promise(r => setTimeout(r, reduced() ? 50 : 500 + k * 380));
      const r = await replyFrom(a, text);
      p.talk.push({ profile: S.profile, thread: th, at: new Date(NOW()).toISOString(), from: x, to: 'you', ...r, synthetic: '0' });
      if (paths[x]) GLX.burst(paths[x], colorOf(a), true);
      if (S.tab === 'talk') renderPanel(); drawChrome();
      cue('reply', document.querySelector(`#map [data-id="${x}"]`));
    }
  }
  async function replyFrom(a, text) {
    const prov = PROV[a.provider];
    if (prov && prov.base_url && /^http:\/\/127\.0\.0\.1/.test(prov.base_url)) {   // a local model may really answer
      try { const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 3500);
        const res = await fetch(prov.base_url.replace(/\/$/, '') + '/chat/completions', { method: 'POST', signal: ctl.signal, headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ model: prov.model || a.model, messages: [{ role: 'user', content: text }], max_tokens: 200 }) });
        clearTimeout(tm); if (res.ok) { const j = await res.json(), c = j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content; if (c) return { text: String(c), form: 'plain', real: true, consulted: '' }; }
      } catch (e) { /* not running: fall back to the demo voice */ }
    }
    const kind = a.kind, tmpl = REPLY.find(r => r.kind === kind) || REPLY.find(r => r.kind === 'cloud');
    const route = suggest({ kind: 'any', skills: '' }, [a.agent]);
    const t = tmpl.template.replace('{words}', words(text).slice(0, 8).join(' ') + (words(text).length > 8 ? '…' : '')).replace('{route}', route ? route.name : 'you')
      .replace('{home}', a.name).replace('{name}', a.name);
    return { text: t, form: tmpl.form, demo: true, consulted: kind === 'home' ? a.name : '', derpish: tmpl.form === 'derpish' ? t : '' };
  }

  // ---- Usage
  function verdictOf(a, u) {
    if (!u || ['local', 'home', 'human'].includes(a.kind)) return null;
    if (!awake(a)) return ['ASLEEP', `${a.name} is ${a.status}; its window waits`];
    const m = METERS[a.meter], wk = +u.week_pct, win = +u.window_pct;
    if (m) return wk < +m.spend_under_pct ? ['SPEND', `under ${m.spend_under_pct}% of the week used (installer/wake-meter.csv)`] : wk >= +m.slow_over_pct ? ['HAND OFF', `over ${m.slow_over_pct}% of the week`] : ['STEADY', 'on pace for the week'];
    const r = by(W.routes, 'rule');
    if (win >= 85) return ['HAND OFF', r['near-cap'].why]; if (win < 60) return ['SPEND', r.headroom.why]; return ['STEADY', 'on pace'];
  }
  function renderUsage() {
    const ag = AGENTS().filter(a => a.kind !== 'human'), box = h('div', {}), days = [...new Set(USAGE().map(u => u.day))].sort();
    const spend = ag.map(a => [a, verdictOf(a, nowUse(a.agent))]).filter(([, v]) => v && v[0] === 'SPEND');
    box.append(h('div', { class: 'card' }, h('b', {}, spend.length ? `Spend before it resets: ${spend.map(([a]) => a.name).join(', ')}` : 'Nothing is about to go unused.'),
      h('div', { class: 'small muted' }, 'Headroom that expires unused is wasted; work goes where it is (rule P19).')));
    const talk = TALK().filter(t => t.from !== 'you'), local = talk.filter(t => ['local', 'home'].includes((AG()[t.from] || {}).kind)).length;
    box.append(h('div', { class: 'card small' }, `Local share of answers: ${local} of ${talk.length} (${talk.length ? Math.round(local / talk.length * 100) : 0}%). Local models go first; a cloud AI fills the gap.`));
    box.append(h('h3', {}, 'Every AI'));
    ag.forEach(a => {
      const u = nowUse(a.agent), v = verdictOf(a, u), col = colorOf(a), hist = days.map(d => +((USAGE().find(x => x.agent === a.agent && x.day === d) || {}).used || 0));
      const stale = u && (NOW() - Date.parse(u.read_at)) > 864e5, pct = u && u.window_pct !== '' ? +u.window_pct : null, local = ['local', 'home'].includes(a.kind);
      const ring = sv('svg', { width: 46, height: 46, viewBox: '0 0 46 46', role: 'img', 'aria-label': local ? 'no window' : `${pct}% of window` },
        sv('circle', { cx: 23, cy: 23, r: 18, fill: 'none', stroke: 'var(--line)', 'stroke-width': 5 }),
        !local && pct != null ? sv('circle', { cx: 23, cy: 23, r: 18, fill: 'none', stroke: pct >= 85 ? '#e5484d' : col, 'stroke-width': 5, 'stroke-dasharray': `${113 * Math.min(100, pct) / 100} 113`, transform: 'rotate(-90 23 23)', 'stroke-linecap': 'round', class: stale ? 'stale' : '', style: stale ? 'stroke-dasharray:2 3' : '' }) : null,
        sv('text', { x: 23, y: 27, 'text-anchor': 'middle', text: local ? '∞' : (pct > 100 ? 'over' : pct + '%') }));
      const mx = Math.max(1, ...hist), spark = sv('svg', { class: 'spark', viewBox: `0 0 100 26`, preserveAspectRatio: 'none', 'aria-hidden': 'true' },
        sv('polyline', { points: hist.map((x, i) => `${i / Math.max(1, hist.length - 1) * 100},${24 - x / mx * 22}`).join(' '), fill: 'none', stroke: col, 'stroke-width': 1.5, 'vector-effect': 'non-scaling-stroke' }));
      const f = FACT[a.energy], tok = u && u.unit === 'tokens' ? +u.used : null, wh = f && tok != null ? tok / 1000 * ((+f.in_wh_per_1k_mid + +f.out_wh_per_1k_mid) / 2) : null;
      box.append(h('div', { class: 'card meter', 'data-kind': 'agent', 'data-id': a.agent, 'data-fx': 'tile' }, ring, h('div', {},
        h('div', { class: 'row' }, h('b', {}, a.name), h('span', { class: 'grow1 small muted' }, a.model), v ? h('span', { class: 'verdict', title: v[1], style: { color: v[0] === 'HAND OFF' ? '#e5484d' : v[0] === 'SPEND' ? col : 'var(--mute)' } }, v[0]) : null),
        spark,
        h('div', { class: 'small muted' }, local ? `no window, runs here · ${u ? (+u.used).toLocaleString() + ' ' + u.unit + ' today' : ''}` :
          u ? `${u.week_pct}% of the week${u.resets_at ? ' · window resets ' + hhmm(u.resets_at) + ' UTC' : ''} · today ${(+u.used).toLocaleString()} ${u.unit}${stale ? ' · last read ' + ago(u.read_at) : ''}` : 'no reading'),
        h('div', { class: 'small muted' }, wh != null ? `≈ ${wh < 10 ? wh.toFixed(1) : Math.round(wh)} Wh today (${f.id}, ${f.model_class}, modules/green)` : f ? `energy not metered: its meter counts ${u ? u.unit : 'nothing'}, not tokens` : ''))));
    });
    box.append(h('p', { class: 'small' }, invented()));
    // the weekly games: real results from modules/cloud-trials
    const rounds = [...new Set(W.trials.map(t => t.round))].sort(), last = rounds[rounds.length - 1];
    if (last) box.append(h('h3', {}, '🏅 This week\'s games (real, modules/cloud-trials)'),
      ...W.trials.filter(t => t.round === last).map(t => h('div', { class: 'row small' }, h('span', { class: 'grow1' }, `${t.family} · ${t.models.slice(0, 2).join(', ')}`), h('b', {}, `${t.right}/${t.of}`), h('span', { class: 'muted' }, ` ${Math.round(t.right / t.of * 100)}%`))));
    box.append(h('h3', {}, '🌱 The pledge'), h('p', { class: 'small' }, NOTE.pledge, ' ', h('a', { href: '../../docs/30-green-derpy.md', target: '_blank' }, 'The plan')));
    box.append(h('button', { class: 'btn', 'data-fx': 'button', onclick: () => toStudio('usage') }, '📊 Open usage in Studio'));
    return box;
  }

  // ---- Work: the Tasks module's lanes and its gate of moves
  function gate(item, to, who) {
    const rows = W.moves.filter(m => (m.from === item.status || m.from === '*') && m.to === to);
    if (!rows.length) return { ok: false, why: `${LANES[item.status].label} can't go straight to ${(LANES[to] || {}).label || to}` };
    const isHuman = who === 'you', owner = item.owner, ok = rows.find(m => words(m.who.replace(/\|/g, ' ')).some(w => w === 'anyone' || (w === 'owner' && who === owner) || (w === 'not-owner' && who !== owner) || (w === 'poster' && who === item.poster) || (w === 'human' && isHuman)));
    if (!ok) return { ok: false, why: rows[0].why_not || 'the gate says no' };
    if (ok.needs && !item[ok.needs]) return { ok: false, why: ok.needs_why || 'needs ' + ok.needs, needs: ok.needs, cue: ok.cue };
    return { ok: true, cue: ok.cue };
  }
  function canTake(item, agentId) {
    const a = AG()[agentId]; if (!a) return { ok: false, why: 'nobody there' };
    if (!awake(a)) return { ok: false, why: `${a.name} is ${a.status === 'training' ? 'busy training' : 'asleep'} (rule P31: work never waits on an absent owner)` };
    if (a.kind === 'home' && !S.layers.has('homes')) return { ok: false, why: 'homes are hidden' };
    if (item.owner === agentId) return { ok: false, why: `${a.name} already has it` };
    if (item.owner && !+(LANES[item.status] || {}).closed && item.status !== 'done') { const rel = W.moves.find(m => m.from === 'claimed' && m.to === 'open'), o = AG()[item.owner];
      return { ok: false, why: `${o ? o.name : item.owner} has it, and ${rel ? rel.why_not : 'only the owner lets it go'}` }; }
    if (item.status === 'open') return gate(item, 'claimed', agentId);
    if (item.status === 'done') return gate(item, 'checked', agentId).ok ? { ok: true, check: true, cue: 'check' } : gate(item, 'checked', agentId);
    return gate(item, 'open', 'you');   // only the owner lets a claim go
  }
  function assign(itemId, agentId) {
    const it = PS().work.find(w => w.item === itemId), v = canTake(it, agentId), el = document.querySelector(`#map [data-id="${agentId}"]`), a = AG()[agentId];
    if (!v.ok) { toast(`Not handed to ${a ? a.name : agentId}: ${v.why}.`, true); cue('assign_no', el); return false; }
    if (v.check) { it.status = 'checked'; it.checker = agentId; toast(`${a.name} checks "${it.title}".`); }
    else { it.status = 'claimed'; it.owner = agentId; toast(`${a.name} claimed "${it.title}".`); }
    cue('assign_ok', el); if (paths[agentId]) GLX.burst(paths[agentId], LOOKS[S.look].accent, false);
    PS().events.push({ at: new Date(NOW()).toISOString(), kind: 'bus', who: agentId, text: `${a.name} ${v.check ? 'checks' : 'claimed'}: ${it.title}`, synthetic: '0' });
    renderPanel(); draw(); return true;
  }
  function suggest(item, skip) {
    const ag = AGENTS().filter(a => a.kind !== 'human' && !(skip || []).includes(a.agent)), R = W.routes;
    if (/sign-off|taste/.test(item.kind)) return AG().you;
    let best = null, bs = -1e9;
    ag.forEach(a => { if (!awake(a)) return; let s = 0; const u = nowUse(a.agent), win = u && u.window_pct !== '' ? +u.window_pct : 0;
      if (words(a.skills).some(k => words(item.skills + ' ' + item.kind).includes(k))) s += 3;
      if (['local', 'home'].includes(a.kind)) s += 2; if (win < 60) s += 1; if (win >= 85) s -= 3;
      if (s > bs) { bs = s; best = a; } });
    void R; return best;
  }
  function nextMoves(item) { return W.moves.filter(m => m.from === item.status || (m.from === '*' && !+(LANES[item.status] || {}).closed)).map(m => ({ cue: m.cue, to: m.to, ok: gate(item, m.to, 'you').ok })); }
  function addWork(o, msg) { const p = PS(), id = 'n' + (p.work.length + 1) + '-' + Date.now().toString(36).slice(-3);
    p.work.push({ profile: S.profile, item: id, title: o.title, status: 'open', owner: '', poster: 'you', kind: o.kind || 'write', skills: o.skills || '', after: '', blocked_on: '', result: '', synthetic: '0' });
    toast(msg || `Posted "${o.title}" in Up for grabs.`); renderPanel(); draw(); return id; }
  function renderWork() {
    const p = PS(), box = h('div', {}), ag = AG();
    const absent = p.work.filter(w => w.owner && !awake(ag[w.owner]) && !+(LANES[w.status] || {}).closed);
    const needs = p.work.filter(w => w.status === 'done');
    box.append(h('h3', {}, 'Needs you'));
    if (!absent.length && !needs.length) box.append(h('p', { class: 'small muted' }, 'Nothing is waiting on you.'));
    absent.forEach(w => box.append(h('div', { class: 'card small', 'data-kind': 'task', 'data-id': w.item }, h('b', { class: 'warn' }, 'Owner asleep: '), `${w.title} sits with ${ag[w.owner].name}, who is ${ag[w.owner].status}. `,
      h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => handoff('task', w.item) }, '🤝 hand it back'))));
    needs.forEach(w => box.append(h('div', { class: 'card small', 'data-kind': 'task', 'data-id': w.item }, `✔ ${w.title} is done (${w.result || 'no link'}); someone other than ${(ag[w.owner] || {}).name} checks it. Drag it onto a checker.`)));
    box.append(h('p', { class: 'small muted' }, 'Drag a ticket onto an AI on the map, or onto a lane here. The gate (modules/tasks/rows/moves.csv) says yes or why not before you let go.'));
    [...W.lanes].sort((a, b) => a.order - b.order).forEach(l => {
      const items = p.work.filter(w => w.status === l.status); if (!items.length && +l.closed) return;
      const hd = h('div', { class: 'lanehead', 'data-lane': l.status, style: { color: l.colour } }, h('span', { class: 'dot', style: { background: l.colour } }), `${l.label} · ${items.length}`);
      hd.addEventListener('dragover', e => { if (!S.drag) return; const it = p.work.find(w => w.item === S.drag), v = gate(it, l.status, 'you'); hd.classList.toggle('drop-ok', v.ok); hd.classList.toggle('drop-no', !v.ok); hd.title = v.ok ? 'Let go to move it here' : 'No: ' + v.why; if (v.ok) e.preventDefault(); });
      hd.addEventListener('dragleave', () => hd.classList.remove('drop-ok', 'drop-no'));
      hd.addEventListener('drop', e => { e.preventDefault(); hd.classList.remove('drop-ok', 'drop-no'); moveItem(S.drag, l.status); });
      box.append(hd);
      items.forEach(w => box.append(ticketEl(w)));
    });
    box.append(h('div', { class: 'row', style: { marginTop: '10px' } }, h('input', { id: 'newwork', placeholder: 'New item…', 'aria-label': 'New work item', style: { flex: 1, background: 'var(--bg)', border: '1px solid var(--line)', borderRadius: 'var(--r)', padding: '4px 8px' },
      onkeydown: e => { if (e.key === 'Enter' && e.target.value.trim()) addWork({ title: e.target.value.trim() }); } }), h('button', { class: 'btn', 'data-fx': 'button', onclick: () => { const v = $('#newwork').value.trim(); if (v) addWork({ title: v }); } }, 'Post')));
    if (p.work.some(w => w.synthetic === '1')) box.append(h('p', { class: 'small' }, invented()));
    return box;
  }
  function ticketEl(w) {
    const ag = AG(), sug = w.status === 'open' ? suggest(w) : null, a = ag[w.owner];
    const t = h('div', { class: 'card ticket', draggable: 'true', 'data-kind': 'task', 'data-id': w.item, 'data-fx': 'tile', tabindex: 0, style: { '--c': LANES[w.status].colour },
      ondragstart: e => { S.drag = w.item; t.classList.add('dragging'); e.dataTransfer.setData('text/plain', w.item); e.dataTransfer.effectAllowed = 'move'; },
      ondragend: () => { S.drag = null; t.classList.remove('dragging'); document.querySelectorAll('.drop-ok,.drop-no').forEach(x => x.classList.remove('drop-ok', 'drop-no')); },
      onclick: () => { S.sel = { kind: 'task', id: w.item }; draw(); } },
      h('div', { class: 'row' }, h('b', { class: 'grow1' }, w.title), a ? h('span', { class: 'small', title: a.name }, h('span', { class: 'dot', style: { background: colorOf(a) } }), ' ', a.name) : null),
      w.blocked_on ? h('div', { class: 'small warn' }, '⛔ waits on ' + w.blocked_on) : null,
      w.after ? h('div', { class: 'small muted' }, 'after ' + w.after) : null,
      sug ? h('div', { class: 'small' }, 'Suggest: ', h('button', { class: 'chip', 'data-fx': 'chip', title: 'Skills, local first, then headroom (rows/routes.csv)', onclick: e => { e.stopPropagation(); assign(w.item, sug.agent); } }, h('span', { class: 'dot', style: { background: colorOf(sug) } }), sug.name)) : null);
    return t;
  }
  function moveItem(id, to) { const it = PS().work.find(w => w.item === id); if (!it) return; const v = gate(it, to, 'you');
    if (!v.ok) { toast(`Can't move "${it.title}": ${v.why}.`, true); cue('assign_no', document.querySelector(`[data-lane="${to}"]`)); return; }
    it.status = to; if (to === 'claimed') it.owner = 'you'; if (to === 'open') it.owner = ''; toast(`"${it.title}" → ${LANES[to].label}.`); cue('assign_ok'); renderPanel(); draw(); }
  function handoff(kind, id) {
    const p = PS(), ag = AG(), items = kind === 'task' ? p.work.filter(w => w.item === id) : p.work.filter(w => w.owner === id && !+(LANES[w.status] || {}).closed);
    if (!items.length) { toast('Nothing to hand off.'); return; }
    let n = 0; items.forEach(w => { const o = ag[w.owner];
      if (o && awake(o)) { toast(`${o.name} is awake: ask it in Talk to let "${w.title}" go (only the owner lets a claim go).`, true); return; }
      w.status = 'open'; w.owner = ''; n++; p.events.push({ at: new Date(NOW()).toISOString(), kind: 'handoff', who: 'you', text: `Handed back "${w.title}" from ${o ? o.name : 'nobody'} (asleep) under P31`, synthetic: '0' }); });
    if (n) { toast(`Handed ${n} item${n > 1 ? 's' : ''} back to Up for grabs; the router suggests who has headroom.`); cue('assign_ok'); renderPanel(); draw(); }
  }

  // ---- Carnival
  function renderCarnival() {
    const box = h('div', {}), open = W.rides.filter(rideOpen).length;
    box.append(h('p', { class: 'small' }, `${open} of ${W.rides.length} rides open: all ${W.parts.length} parts of the Brain Carnival page, plus its promises, the team and the pledge. Each says where it lives here.`));
    HOODS.forEach(hd => {
      box.append(h('h3', {}, hd.glyph + ' ' + hd.name), h('p', { class: 'about' }, hd.about));
      box.append(h('div', { class: 'rides' }, W.rides.filter(r => r.hood === hd.hood).map(r => { const o = rideOpen(r), th = W.things[r.part];
        return h('div', { class: 'card ride' + (o ? '' : ' lotted'), 'data-kind': 'ride', 'data-id': r.ride, 'data-fx': 'tile', tabindex: 0 },
          h('div', { class: 'row' }, h('span', { class: 'g', 'aria-hidden': 'true' }, o ? r.glyph : '🪧'), h('span', { class: 't grow1' }, r.name)),
          h('div', { class: 'small muted' }, th ? th.one_line : r.about),
          h('div', { class: 'small' }, '↳ ', r.grounds),
          h('div', { class: 'lives' }, words(r.lives).map(pl => placeChip(pl))),
          o ? h('div', { class: 'row', style: { marginTop: '5px' } }, r.command ? h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => runRide(r) }, '▶ run') : null,
            h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => window.open('../../' + (th ? th.path : r.status_from), '_blank') }, '📄 read'),
            /\.csv$/.test(r.status_from) ? h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => toStudio('ride', r) }, '📊 Studio') : null)
            : h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => early('ride:' + r.ride) }, `🔓 open now (lot for ${STAGES[SIDX[r.opens_at]].name.toLowerCase()})`)); })));
    });
    return box;
  }
  function placeChip(pl) {
    const [k, v] = pl.split(':'), lab = k === 'tab' ? (TABS.find(t => t.tab === v) || {}).label : k === 'layer' ? (by(LAYERS, 'layer')[v] || {}).label : (VERBS.find(x => x.verb === v) || {}).label;
    return h('button', { class: 'chip', 'data-fx': 'chip', title: `Lives in the ${k} "${lab}"`, onclick: () => k === 'tab' ? openTab(v) : k === 'layer' ? toggleLayer(v) : toast(`"${lab}" is on the right-click menu of ${(VERBS.find(x => x.verb === v) || {}).applies_to.replace(/ /g, ', ')}s.`) },
      k === 'tab' ? '▤ ' : k === 'layer' ? '◎ ' : '⋯ ', lab);
  }
  async function runRide(r) {
    const home = await homeUp();
    (navigator.clipboard ? navigator.clipboard.writeText(r.command) : Promise.reject()).catch(() => {});
    toast(home ? `Derpy Home is running: ${r.command}` : `${NOTE.run}: ${r.command}`);
    PS().events.push({ at: new Date(NOW()).toISOString(), kind: 'ride', who: 'you', text: `Ran ${r.name}: ${r.command}`, synthetic: '0' });
    cue('ride_run', document.querySelector(`#map [data-id="${r.ride}"]`)); GLX.wave(.8, HOOD_C(r.hood)); drawChrome();
  }
  let homeState = null;
  async function homeUp() { if (homeState != null) return homeState; try { const r = await fetch('/api/status', { cache: 'no-store' }); homeState = r.ok; } catch (e) { homeState = false; } return homeState; }

  // ---- Backstage: the real rows, newest first
  const KIND_G = { rule: '🔔', deadend: '🚧', fork: '🌿', safety: '🛑', longshot: '🎯', pruned: '🍃', bus: '🛤', lease: '⏳', hold: '✋', handoff: '🎩', promise: '🏮', ride: '▶' };
  function allEvents() { return W.backstage.concat(BEATS().map(b => ({ ...b, src: 'modules/home-window/rows/beats.csv', inv: true })), PS().events.map(e => ({ ...e, src: 'this session' }))); }
  function renderBackstage() {
    const ev = allEvents().filter(e => (!S.filter || e.kind === S.filter) && (!S.day || e.at.slice(0, 10) === S.day)).sort((a, b) => (b.at || '').localeCompare(a.at || ''));
    const counts = Object.assign({}, W.backstage_counts); BEATS().forEach(b => { counts[b.kind] = (counts[b.kind] || 0) + 1; });
    const box = h('div', {});
    box.append(h('div', { class: 'threads' }, h('button', { class: 'chip', 'data-fx': 'chip', 'aria-pressed': !S.filter ? 'true' : 'false', onclick: () => { S.filter = null; renderPanel(); } }, 'all'),
      Object.entries(counts).map(([k, n]) => h('button', { class: 'chip', 'data-fx': 'chip', 'aria-pressed': S.filter === k ? 'true' : 'false', onclick: () => { S.filter = S.filter === k ? null : k; renderPanel(); } }, (KIND_G[k] || '•') + ' ' + k + ' ' + n))));
    // the timeline wall: events per day over three weeks
    const daysBack = 21, end = Date.parse(today()), cnt = [];
    for (let i = daysBack - 1; i >= 0; i--) { const d = new Date(end - i * 864e5).toISOString().slice(0, 10); cnt.push([d, allEvents().filter(e => (e.at || '').slice(0, 10) === d).length]); }
    const mx = Math.max(1, ...cnt.map(c => c[1]));
    box.append(h('h3', {}, '🗓 The timeline wall'), sv('svg', { class: 'hist', viewBox: `0 0 ${daysBack * 10} 44`, preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Events per day, last three weeks' },
      cnt.map(([d, n], i) => sv('rect', { x: i * 10 + 1, y: 42 - n / mx * 40, width: 8, height: Math.max(1, n / mx * 40), class: S.day === d ? 'on' : '', style: 'cursor:pointer', onclick: () => { S.day = S.day === d ? null : d; renderPanel(); } }, sv('title', { text: `${d}: ${n}` })))));
    if (S.day) box.append(h('p', { class: 'small' }, `Only ${S.day} `, h('button', { class: 'chip', onclick: () => { S.day = null; renderPanel(); } }, 'show all')));
    box.append(h('div', { class: 'row small', style: { margin: '6px 0' } }, h('span', { class: 'grow1 muted' }, S.seen ? `New since ${S.seen.slice(0, 16).replace('T', ' ')} are lit` : 'Mark what you have seen, and what lands later is lit'),
      h('button', { class: 'chip', 'data-fx': 'chip', onclick: () => { S.seen = new Date(NOW()).toISOString(); store.set('dh.seen', S.seen); renderPanel(); drawChrome(); } }, '✓ mark all seen')));
    ev.slice(0, 80).forEach((e, i) => box.append(h('div', { class: 'ev' + (S.seen && e.at > S.seen ? ' new' : ''), 'data-kind': 'event', 'data-id': 'ev:' + i, 'data-src': e.src, 'data-text': e.text, tabindex: 0 },
      h('span', { 'aria-hidden': 'true' }, KIND_G[e.kind] || '•'), h('div', {}, h('div', { class: 't' }, e.text), h('div', { class: 'src' }, (e.at || 'undated').slice(0, 16).replace('T', ' '), ' · ', e.src, e.inv ? ' · ' : '', e.inv ? invented() : '')))));
    box.append(h('button', { class: 'btn', 'data-fx': 'button', onclick: () => toStudio('backstage') }, '📊 Open backstage in Studio'));
    return box;
  }

  // ---- Grow
  function renderGrow() {
    const i = stageIdx(), m = metrics(), nx = STAGES[i + 1], box = h('div', {});
    box.append(h('div', { class: 'ladder' }, STAGES.map((g, k) => h('button', { class: 'step' + (k === i ? ' now' : k < i ? ' done' : ''), 'data-fx': 'button', title: g.about + (S.preview != null ? '' : ' — press to preview'),
      onclick: () => { S.preview = S.preview === k ? null : k; renderPanel(); draw(); } }, h('span', { class: 'g' }, g.glyph), g.name))));
    if (S.preview != null) box.append(h('p', { class: 'small' }, `Previewing ${STAGES[S.preview].name.toLowerCase()}. `, h('button', { class: 'chip', onclick: () => { S.preview = null; renderPanel(); draw(); } }, 'back to yours')));
    box.append(h('p', { class: 'small' }, STAGES[i].about + '.'));
    if (nx) { box.append(h('h3', {}, `To grow into ${nx.name.toLowerCase()} ${nx.glyph}`));
      NEEDS.forEach(([mk, gk, lab]) => { const need = +nx[gk]; if (!need) return; const have = Math.min(m[mk], need);
        box.append(h('div', { class: 'need' }, h('span', {}, `${m[mk]} of ${need} ${lab}`), h('span', { class: 'bar' }, h('i', { style: { width: (have / need * 100) + '%' } })))); });
      const tabs = TABS.filter(t => SIDX[t.opens_at] === i + 1), rides = W.rides.filter(r => SIDX[r.opens_at] === i + 1);
      box.append(h('p', { class: 'small' }, 'Opens then: ', [...tabs.map(t => t.glyph + ' ' + t.label), ...rides.map(r => r.glyph + ' ' + r.name)].join(', ') || 'nothing new'));
    } else box.append(h('p', { class: 'small' }, 'Your grounds are the whole fairground. New parts of the Brain Carnival land on fresh lots as they ship.'));
    const lots = +STAGES[i].lots, used = W.rides.filter(rideOpen).length;
    box.append(h('p', { class: 'small muted' }, `${used} rides on ${lots} lots${PS().early.size ? ` · opened early: ${[...PS().early].map(x => x.split(':')[1]).join(', ')}` : ''}. Nothing is locked: any ride or tab opens early from its menu.`));
    // the promise wall: each promise is lit once the place it lives is open
    box.append(h('h3', {}, '🏮 The promise wall (Get Derpy)'));
    W.promises.forEach(p => { const t = W.promise_text.find(x => x.id === p.promise), [k, v] = p.lives.split(':'), lit = k === 'tab' ? tabOpen(TABS.find(x => x.tab === v)) : true;
      box.append(h('div', { class: 'promise' }, h('span', { class: 'lamp' + (lit ? ' lit' : ''), 'aria-label': lit ? 'lit' : 'not yet' }), h('div', {}, h('b', {}, `${p.promise} ${t ? t.promise : ''}`), h('div', { class: 'small muted' }, p.shows)))); });
    box.append(h('h3', {}, '🚪 Installed'), h('p', { class: 'small' }, NOTE.install, ' ', h('a', { href: '../../installer/README.md', target: '_blank' }, 'The installer')));
    box.append(h('p', { class: 'small muted' }, `Map lights: ${GLX.mode === 'webgl2' ? 'drawn on your graphics card (WebGL2)' : GLX.mode === 'canvas' ? 'simplified (no WebGL2 here)' : 'off'}.`));
    return box;
  }
  const RENDER = { talk: renderTalk, usage: renderUsage, work: renderWork, carnival: renderCarnival, backstage: renderBackstage, grow: renderGrow };

  // ------------------------------------------------------------------ Studio: the window hands rows to the suite
  function toStudio(what, r) {
    let title, rows;
    if (what === 'usage') { title = 'Derpy Home usage'; rows = USAGE().map(u => ({ day: u.day, ai: (AG()[u.agent] || {}).name || u.agent, used: +u.used, unit: u.unit })); }
    else if (what === 'backstage') { title = 'Derpy Home backstage'; rows = allEvents().map(e => ({ day: (e.at || '').slice(0, 10) || 'undated', kind: e.kind, events: 1 })); }
    else if (what === 'agent') { title = 'Usage of ' + r.name; rows = USAGE().filter(u => u.agent === r.agent).map(u => ({ day: u.day, used: +u.used })); }
    else if (what === 'work') { title = 'Derpy Home work'; rows = PS().work.map(w => ({ lane: LANES[w.status].label, owner: (AG()[w.owner] || {}).name || 'nobody', items: 1 })); }
    else { title = r.name; return fetch('../../' + r.status_from).then(x => x.text()).then(txt => { const lines = txt.trim().split(/\r?\n/), hd = lines[0].split(',');
      const rws = lines.slice(1).map(l => { const v = splitCsv(l), o = {}; hd.forEach((k, i) => { o[k] = v[i]; }); return o; }); return studioPack(title, rws); }).catch(() => toast('Could not read ' + r.status_from, true)); }
    return studioPack(title, rows);
  }
  function splitCsv(line) { const out = []; let cur = '', q = false; for (let i = 0; i < line.length; i++) { const ch = line[i]; if (q) { if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; } else if (ch === '"') q = true; else if (ch === ',') { out.push(cur); cur = ''; } else cur += ch; } out.push(cur); return out; }
  function studioPack(title, rows) {
    if (!rows.length) { toast('Nothing to show yet.', true); return; }
    const cols = Object.keys(rows[0]), num = c => rows.every(r => r[c] === '' || r[c] == null || isFinite(+r[c]));
    const id = 'own-' + title.toLowerCase().replace(/[^a-z0-9]+/g, '-');
    const fields = cols.map(c => ({ field: c, kind: num(c) ? 'measure' : 'dim', label: c.replace(/_/g, ' '), unit: '', about: 'from Derpy Home: ' + title, source_field: c, synthetic: '0', agg: num(c) ? 'sum' : '', scale: '' }));
    const pack = { id, title, fields, cols, rows: rows.map(r => cols.map(c => num(c) ? +r[c] || 0 : String(r[c] == null ? '' : r[c]))) };
    let all = []; try { all = JSON.parse(localStorage.getItem('suite.own') || '[]'); } catch (e) { all = []; }
    all = [pack].concat((Array.isArray(all) ? all : []).filter(x => x && x.id !== id)); try { localStorage.setItem('suite.own', JSON.stringify(all)); } catch (e) { toast('Too big to hand to Studio from here.', true); return; }
    window.open('../../semantic-layer/ux/suite/suite.html?ds=' + encodeURIComponent(id), '_blank');
    toast(`Opened "${title}" in DERPYBase Studio (kept in this browser only).`);
  }

  // ------------------------------------------------------------------ one action list: right-click, hover and keys
  function objOf(kind, id) {
    if (kind === 'agent') return AG()[id]; if (kind === 'task') return PS().work.find(w => w.item === id); if (kind === 'ride') return W.rides.find(r => r.ride === id);
    if (kind === 'tab') return TABS.find(t => t.tab === id);
    if (kind === 'message') { const i = +id.split('#')[1]; return TALK()[i]; }
    if (kind === 'event') { const el = document.querySelector(`[data-kind="event"][data-id="${CSS.escape(id)}"]`); return el ? { text: el.dataset.text || el.getAttribute('aria-label'), src: el.dataset.src } : { text: id }; }
    return null;
  }
  function verbsFor(kind, id) {
    const o = objOf(kind, id);
    return VERBS.filter(v => words(v.applies_to).includes(kind)).map(v => {
      let off = null;
      if (v.does.startsWith('move:')) { const g = o && gate(o, v.does.slice(5), 'you'); if (!g || !g.ok) off = g ? g.why : 'no item'; }
      if (v.verb === 'early') { const open = kind === 'ride' ? rideOpen(o) : kind === 'tab' ? tabOpen(o) : true; if (open) off = 'already open'; }
      if (v.verb === 'run' && !(o && o.command)) off = 'this ride has nothing to run; it lives in ' + (o ? o.lives : '');
      if (v.verb === 'derpish' && !(o && o.derpish)) off = 'no Derpish reading recorded for this one';
      if (v.verb === 'assign' && kind === 'agent' && !awake(o)) off = `${o.name} is ${o.status}`;
      if (v.verb === 'talk' && o && o.kind === 'human') off = 'that is you';
      return { ...v, off };
    });
  }
  function doVerb(v, kind, id) {
    const o = objOf(kind, id); closeMenu();
    if (v.off) { toast(`${v.label}: ${v.off}.`, true); return; }
    const [what, arg] = v.does.split(':');
    switch (what) {
      case 'open': if (arg === 'talk' && kind === 'agent') { S.room = new Set([id]); } openTab(arg); break;
      case 'room': { const who = kind === 'agent' ? id : (o && o.from); if (!who || who === 'you') return; S.room.has(who) ? S.room.delete(who) : S.room.add(who); toast(`${(AG()[who] || {}).name} is ${S.room.has(who) ? 'in' : 'out of'} the room.`); if (S.tab === 'talk') renderPanel(); break; }
      case 'assign': if (kind === 'agent') { openTab('work'); toast(`Drag a ticket onto ${o.name}, or press a suggestion.`); }
        else { const s = suggest(o); if (s) assign(id, s.agent); else toast('Nobody awake fits it.', true); } break;
      case 'handoff': handoff(kind, id); break;
      case 'wake': { const st = PS().status; st[id] = awake(o) ? 'asleep' : 'awake'; toast(`${o.name} ${st[id] === 'awake' ? 'may be woken by the five-minute check' : 'won\'t be woken'}.`); draw(); if (S.tab) renderPanel(); break; }
      case 'tray': toast(NOTE.tray + '.'); break;
      case 'door': confirmSure(`Send a file to your PC through the little door, from ${o.name}?`, () => toast(NOTE.door + '.')); break;
      case 'move': moveItem(id, arg); break;
      case 'fork': PS().events.push({ at: new Date(NOW()).toISOString(), kind: 'fork', who: 'you', text: `Another way tried on "${(o.title || o.text || '').slice(0, 60)}": options saved as a decision fork`, synthetic: '0' }); toast('Recorded a decision fork. Backstage keeps it.'); cue('beat'); GLX.wave(.8); drawChrome(); break;
      case 'longshot': addWork({ title: 'Long shot: ' + String(o.text).slice(0, 60), kind: 'longshot' }, 'Logged as a long shot (Ask it anyway).'); break;
      case 'derpish': o.showDerpish = !o.showDerpish; renderPanel(); break;
      case 'carry': S.form = S.form === 'map' ? 'spec' : 'map'; S.room = new Set(words(o.to).filter(x => x !== 'you').concat(o.from !== 'you' ? [o.from] : [])); openTab('talk'); setTimeout(() => { const t = $('#say'); if (t) t.value = o.text; }, 30); toast(`Same thought, now as a ${S.form}: send it and compare what lands.`); break;
      case 'totask': addWork({ title: String(o.text || o.title).slice(0, 70) }); break;
      case 'run': runRide(o); break;
      case 'studio': kind === 'ride' ? toStudio('ride', o) : kind === 'task' ? toStudio('work') : toStudio('backstage'); break;
      case 'early': early(kind + ':' + id); break;
      case 'learn': learn(kind, id, o); break;
      case 'xray': toggleLayer('xray'); break;
      case 'source': { const src = kind === 'ride' ? o.status_from : o.src; if (src && !/session/.test(src)) window.open('../../' + src, '_blank'); else toast('This one was made in this session; it has no file yet.'); break; }
      default: break;
    }
  }
  function learn(kind, id, o) {
    const src = { agent: 'rows/agents.csv', task: 'rows/work.csv (Tasks gate: modules/tasks/rows/moves.csv)', ride: 'rows/rides.csv', message: 'rows/talk.csv', event: o && o.src, tab: 'rows/tabs.csv' }[kind];
    toast(`${o ? (o.name || o.label || o.title || String(o.text || '').slice(0, 60)) : id}: ${o ? (o.about || o.text || '') : ''} (from ${src})`);
  }
  function confirmSure(q, yes) {
    const m = $('#menu'); m.className = 'list'; m.hidden = false; const r = $('#stage').getBoundingClientRect();
    m.style.left = (r.left + r.width / 2 - 120) + 'px'; m.style.top = (r.top + r.height / 2 - 40) + 'px';
    m.replaceChildren(h('div', { class: 'hd' }, '🚪 ' + q), h('button', { 'data-fx': 'button', onclick: () => { closeMenu(); yes(); } }, '✔ Yes, send it'), h('button', { 'data-fx': 'button', onclick: closeMenu }, '✕ No'));
    m.querySelector('button').focus();
  }
  let menuFor = null;
  function openMenu(kind, id, x, y) {
    const m = $('#menu'), look = LOOKS[S.look], vs = verbsFor(kind, id), o = objOf(kind, id), title = o ? (o.name || o.label || o.title || String(o.text || '').slice(0, 40)) : id;
    menuFor = { kind, id }; m.hidden = false; m.replaceChildren(); m.className = look.menu;
    if (look.menu === 'ring') {
      const vw = innerWidth, vh = innerHeight, R1 = 84, n = vs.length, inner = Math.min(n, 9);
      x = Math.max(160, Math.min(vw - 160, x)); y = Math.max(150, Math.min(vh - 150, y));
      m.style.left = x + 'px'; m.style.top = y + 'px';
      m.append(h('div', { class: 'hd' }, title));
      vs.forEach((v, i) => { const ring = i < inner ? 0 : 1, k = ring ? i - inner : i, cnt = ring ? n - inner : inner, rad = ring ? R1 + 66 : R1, a = -Math.PI / 2 + k / cnt * Math.PI * 2 + (ring ? Math.PI / cnt : 0);
        const b = h('button', { role: 'menuitem', 'data-fx': 'button', title: v.off ? v.off : v.about, 'aria-disabled': v.off ? 'true' : null, style: { left: Math.cos(a) * rad + 'px', top: Math.sin(a) * rad + 'px' }, onclick: () => doVerb(v, kind, id) },
          h('span', { class: 'g', 'aria-hidden': 'true' }, v.glyph), v.label);
        m.append(b); if (FX && !reduced()) FX.fire(b, 'enter'); });
    } else {
      m.style.left = Math.min(innerWidth - 250, x) + 'px'; m.style.top = Math.min(innerHeight - 30 * vs.length - 40, y) + 'px';
      m.append(h('div', { class: 'hd' }, title));
      vs.forEach(v => m.append(h('button', { role: 'menuitem', 'data-fx': 'button', title: v.off || v.about, 'aria-disabled': v.off ? 'true' : null, onclick: () => doVerb(v, kind, id) },
        h('span', { 'aria-hidden': 'true' }, v.glyph), v.label, h('span', { class: 'k' }, v.key ? v.key.toUpperCase() : ''))));
    }
    if (FX) FX.bind(m);
    const first = m.querySelector('button'); if (first) first.focus();
    tip(null);
  }
  function closeMenu() { const m = $('#menu'); m.hidden = true; m.replaceChildren(); menuFor = null; }

  // ------------------------------------------------------------------ the tooltip: every object describes itself
  function tip(target, x, y) {
    const t = $('#tip'); if (!target) { t.hidden = true; return; }
    const kind = target.dataset.kind, id = target.dataset.id, o = objOf(kind, id); if (!o) { t.hidden = true; return; }
    const cues = [], vs = verbsFor(kind, id).filter(v => !v.off);
    let title = '', about = '', col = null;
    if (kind === 'agent') { title = o.name; about = o.about; col = colorOf(o); const u = nowUse(o.agent);
      cues.push(o.kind, (FAM[o.family] || {}).label || o.family, o.status); if (o.model) cues.push(o.model);
      if (u && u.window_pct !== '') cues.push(`window ${u.window_pct}%`); if (o.kind === 'home' && HOMES[o.home]) { cues.push(`${HOMES[o.home].residents.length} residents`); about = HOMES[o.home].question + ' ' + HOMES[o.home].keeps; }
      const open = PS().work.filter(w => w.owner === o.agent && !+(LANES[w.status] || {}).closed).length; if (open) cues.push(`${open} open item${open > 1 ? 's' : ''}`); }
    else if (kind === 'ride') { title = `${o.glyph} ${o.name}`; about = (W.things[o.part] || {}).one_line || o.about; cues.push(HOODS.find(x => x.hood === o.hood).name, rideOpen(o) ? 'open' : `lot: opens at ${o.opens_at}`, ...words(o.lives)); }
    else if (kind === 'task') { title = o.title; about = `${LANES[o.status].label}${o.owner ? ' · ' + ((AG()[o.owner] || {}).name || o.owner) : ''}`; cues.push(o.kind, LANES[o.status].label); }
    else if (kind === 'message') { title = (AG()[o.from] || {}).name || o.from; about = o.text; cues.push(o.form); }
    else if (kind === 'tab') { title = o.label; about = o.about; cues.push(tabOpen(o) ? 'open' : 'opens at ' + o.opens_at, 'key ' + o.key); }
    else { title = 'Backstage'; about = o.text; if (o.src) cues.push(o.src); }
    t.replaceChildren(h('div', { class: 'h' }, col ? h('span', { class: 'dot', style: { background: col } }) : null, title), h('div', { class: 'cues' }, cues.filter(Boolean).map(c => h('span', { class: 'chip' }, c))),
      h('div', {}, String(about).slice(0, 220)), h('div', { class: 'acts' }, `${vs.slice(0, 3).map(v => v.glyph + ' ' + v.label).join(' · ')} · right-click for all ${verbsFor(kind, id).length}`));
    if (S.layers.has('xray')) { const raw = Object.fromEntries(Object.entries(o).filter(([k, v]) => typeof v === 'string' && v && k !== 'about')); t.append(h('pre', {}, `${kind} row\n` + JSON.stringify(raw, null, 1).slice(0, 600))); }
    t.hidden = false; const w = t.offsetWidth, hh = t.offsetHeight;
    t.style.left = Math.min(innerWidth - w - 8, x + 14) + 'px'; t.style.top = Math.min(innerHeight - hh - 8, y + 14) + 'px';
  }

  // ------------------------------------------------------------------ wiring
  function applyLook() {
    const l = LOOKS[S.look] || W.looks[0]; S.look = l.look; store.set('dh.look', l.look);
    const b = document.body; b.dataset.look = l.look; b.dataset.rail = l.rail; b.dataset.corners = l.corners; b.dataset.menu = l.menu;
    ['bg', 'surface', 'ink', 'mute', 'line', 'accent'].forEach(k => b.style.setProperty('--' + k, l[k])); b.style.setProperty('--glow', l.glow);
    b.style.setProperty('--fx-ring', l.accent);
    document.querySelector('meta[name=viewport]');
    $('#looks').replaceChildren(...W.looks.map(x => h('button', { role: 'radio', 'aria-checked': x.look === S.look ? 'true' : 'false', 'data-fx': 'chip', title: x.about, onclick: () => { S.look = x.look; applyLook(); renderPanel(); draw(); } }, x.name.split(' ')[0])));
    // the feel library's look follows ours, through the body
    b.dataset.fxLook = l.fx_look; if (FX && FX.L && FX.L[l.fx_look]) b.setAttribute('data-look-fx', l.fx_look);
    b.dataset.calm = S.calm ? '1' : '0';
  }
  function wire() {
    const ps = $('#profile'); W.profiles.forEach(p => ps.append(h('option', { value: p.profile, selected: p.profile === S.profile || null, title: p.about }, p.name)));
    ps.addEventListener('change', () => { S.profile = ps.value; store.set('dh.profile', S.profile); S.room = new Set(); S.thread = null; S.sel = null; lastStage = null; draw(); renderPanel(); checkGrowth(); });
    const snd = $('#sound'); const setSnd = on => { if (FX) FX.setSound(on); snd.textContent = on ? '🔊' : '🔇'; snd.setAttribute('aria-pressed', on ? 'true' : 'false'); };
    setSnd(FX ? FX.sound : false); snd.addEventListener('click', () => setSnd(!(FX && FX.sound)));
    const calm = $('#calm'); calm.setAttribute('aria-pressed', S.calm ? 'true' : 'false');
    calm.addEventListener('click', () => { S.calm = !S.calm; store.set('dh.calm', S.calm ? '1' : '0'); calm.setAttribute('aria-pressed', S.calm ? 'true' : 'false'); document.body.dataset.calm = S.calm ? '1' : '0'; draw(); });
    $('#xraybtn').addEventListener('click', () => toggleLayer('xray'));
    $('#growchip').addEventListener('click', () => openTab('grow')); $('#growchip').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openTab('grow'); } });
    $('#helpbtn').addEventListener('click', () => help(true)); $('#helpclose').addEventListener('click', () => help(false));
    $('#synthlink').href = SYNTH;
    $('#keys').replaceChildren(...TABS.map(t => h('li', {}, `${t.key} ${t.label}`)), ...LAYERS.map(l => h('li', {}, `Shift+${l.key} ${l.label}`)),
      h('li', {}, 'Right-click or Shift+F10: actions'), h('li', {}, 'Esc: close'), h('li', {}, '? this help'));
    // pointer: tooltips and menus on anything with a kind, in the map or the panel
    document.addEventListener('pointerover', e => { const t = e.target.closest && e.target.closest('[data-kind]'); if (t && !menuFor) tip(t, e.clientX, e.clientY); });
    document.addEventListener('pointermove', e => { const t = $('#tip'); if (!t.hidden) { t.style.left = Math.min(innerWidth - t.offsetWidth - 8, e.clientX + 14) + 'px'; t.style.top = Math.min(innerHeight - t.offsetHeight - 8, e.clientY + 14) + 'px'; } });
    document.addEventListener('pointerout', e => { const t = e.target.closest && e.target.closest('[data-kind]'); if (t && !(e.relatedTarget && t.contains(e.relatedTarget))) tip(null); });
    document.addEventListener('contextmenu', e => { const t = e.target.closest && e.target.closest('[data-kind]'); if (!t) return; e.preventDefault(); openMenu(t.dataset.kind, t.dataset.id, e.clientX, e.clientY); });
    document.addEventListener('pointerdown', e => { if (!$('#menu').hidden && !e.target.closest('#menu')) closeMenu(); });
    $('#map').addEventListener('click', e => { const t = e.target.closest('[data-kind]'); if (!t) return;
      if (t.dataset.kind === 'agent') { const a = AG()[t.dataset.id]; if (a && a.kind !== 'human') { S.room = new Set([a.agent]); openTab('talk'); } else openTab('work'); }
      else if (t.dataset.kind === 'ride') { const r = W.rides.find(x => x.ride === t.dataset.id); const pl = words(r.lives).find(p => p.startsWith('tab:')); if (!rideOpen(r)) openMenu('ride', r.ride, e.clientX, e.clientY); else openTab(pl ? pl.split(':')[1] : 'carnival'); }
      else if (t.dataset.kind === 'message' || t.dataset.kind === 'event') openTab(t.dataset.kind === 'message' ? 'talk' : 'backstage'); });
    // drag a ticket from the panel onto an AI on the map: the gate answers before you let go
    const map = $('#map');
    map.addEventListener('dragover', e => { if (!S.drag) return; const t = e.target.closest('[data-kind="agent"]'); map.querySelectorAll('.drop-ok,.drop-no').forEach(x => x.classList.remove('drop-ok', 'drop-no')); if (!t) return;
      const v = canTake(PS().work.find(w => w.item === S.drag), t.dataset.id); t.classList.add(v.ok ? 'drop-ok' : 'drop-no'); tipText(v.ok ? `Let go: ${(AG()[t.dataset.id] || {}).name} ${v.check ? 'checks' : 'claims'} it` : 'No: ' + v.why, e.clientX, e.clientY); if (v.ok) { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; } });
    map.addEventListener('drop', e => { const t = e.target.closest('[data-kind="agent"]'); e.preventDefault(); $('#tip').hidden = true; if (t && S.drag) assign(S.drag, t.dataset.id); });
    map.addEventListener('dragleave', e => { if (!map.contains(e.relatedTarget)) $('#tip').hidden = true; });
    // keys
    document.addEventListener('keydown', e => {
      if (e.target.closest && e.target.closest('textarea,input,select')) { if (e.key === 'Escape') e.target.blur(); return; }
      if (!$('#help').hidden) { if (e.key === 'Escape') help(false); return; }
      if (e.key === 'Escape') { if (menuFor || !$('#menu').hidden) closeMenu(); else if (S.tab) openTab(null); tip(null); return; }
      const focus = document.activeElement && document.activeElement.closest && document.activeElement.closest('[data-kind]');
      if ((e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) && focus) { e.preventDefault(); const r = focus.getBoundingClientRect(); openMenu(focus.dataset.kind, focus.dataset.id, r.left + r.width / 2, r.top + r.height / 2); return; }
      if (focus && !e.ctrlKey && !e.metaKey && !e.altKey) { const v = verbsFor(focus.dataset.kind, focus.dataset.id).find(x => x.key && x.key === e.key.toLowerCase()); if (v) { e.preventDefault(); doVerb(v, focus.dataset.kind, focus.dataset.id); return; } }
      if (e.key === 'Enter' && focus && focus.closest('#map')) { focus.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
      const t = TABS.find(x => x.key === e.key); if (t && !e.ctrlKey && !e.metaKey && !e.altKey) { openTab(S.tab === t.tab ? null : t.tab); return; }
      const l = LAYERS.find(x => x.key.toLowerCase() === e.key.toLowerCase() && e.shiftKey === (x.key !== x.key.toLowerCase()) ); if (l) { toggleLayer(l.layer); return; }
      if (e.key === '?') help(true);
    });
    document.addEventListener('focusin', e => { const t = e.target.closest && e.target.closest('#map [data-kind]'); if (t) { const r = t.getBoundingClientRect(); tip(t, r.right, r.top); } });
    let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(draw, 120); });
    document.addEventListener('visibilitychange', () => GLX.kick());
  }
  function tipText(s, x, y) { const t = $('#tip'); t.replaceChildren(s); t.hidden = false; t.style.left = (x + 14) + 'px'; t.style.top = (y + 14) + 'px'; }
  function help(on) { $('#help').hidden = !on; if (on) $('#helpclose').focus(); }

  // test hooks (read-only views of state; the tests drive the page as a person would)
  window.DH = { S, GLX, verbsFor, gate, canTake, stageIdx, metrics, suggest, assign, sendMsg, allEvents, AG, PS, openTab, draw, doVerb: (verb, kind, id) => doVerb(verbsFor(kind, id).find(v => v.verb === verb), kind, id) };

  applyLook(); wire(); draw(); checkGrowth();
  if (store.get('dh.tab', '')) openTab(store.get('dh.tab', ''));
})();
