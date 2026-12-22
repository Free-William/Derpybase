// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
/* Derpy's Den — Antigravity take (rows-driven papercraft house, two looks, Studio kit + feel library). */
(function () {
  'use strict';

  const RAW = window.DEN_ROWS;
  if (!RAW) return;

  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => Array.from(root.querySelectorAll(s));
  const clone = o => JSON.parse(JSON.stringify(o));

  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
  };

  // ---- Lookup maps strictly from rows (C01) ----
  const ROOMS = RAW.rooms.slice().sort((a, b) => +a.order - +b.order);
  const LAYERS = RAW.layers.slice().sort((a, b) => +a.depth - +b.depth);
  const LAYER_BY_ID = Object.fromEntries(LAYERS.map(l => [l.id, l]));
  const OBJECTS = RAW.objects.slice();
  const DOORS = RAW.doors.slice().sort((a, b) => +a.order - +b.order);
  const ACTIVITIES = RAW.activities.slice();
  const FEEDS_META = Object.fromEntries(RAW.feeds.map(f => [f.id, f]));
  const LOOKS = RAW.looks.slice();
  const LOOK_BY_ID = Object.fromEntries(LOOKS.map(l => [l.id, l]));
  const SOUNDS_BY_ID = Object.fromEntries(RAW.sounds.map(s => [s.id, s]));
  const RESIDENT = RAW.resident || {};
  const PALETTE = RAW.palette || {};
  const DOCS_SYNTH = RAW.docs_synthetic || '../../../docs/33-how-we-make-synthetic-data.md';

  const urlParams = new URLSearchParams(location.search);
  const IDLE_MS = Math.max(400, +(urlParams.get('idle_ms') || 60000));

  // ---- Mutable runtime state ----
  const state = {
    look: urlParams.get('look') && LOOK_BY_ID[urlParams.get('look')] ? urlParams.get('look') : (LOOKS[0] ? LOOKS[0].id : 'diorama'),
    soundOn: false,          // C06: off by default until first interaction; restored after gesture/toggle
    soundStored: store.get('derpy-den-sound') === 'on',
    userInteracted: false,
    reducedMotion: !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) || urlParams.get('reduced') === '1',
    screensaver: false,
    lastInputAt: performance.now(),
    activeRoom: ROOMS[2] ? ROOMS[2].id : (ROOMS[0] ? ROOMS[0].id : 'lounge'),
    cameraX: 0,
    tiltX: 0,
    tiltY: 0,
    feeds: clone(RAW.feed_data),
    demoOffline: false,
    activeBuster: null,
    selectedItem: null,
    openDoor: null,
    // Resident actor state
    derpy: {
      x: 0.5,        // normalized [0..1] across whole house width
      targetX: 0.5,
      room: 'lounge',
      activity: null,
      until: 0,
      facing: 1,
      walking: false,
      blinking: false,
      lastBlink: performance.now(),
      postTrips: 0,
      tickCount: 0,
    },
    lastFrameAt: performance.now(),
    hiddenAt: null,
    audioCtx: null,
    rafId: 0,
    fpsSamples: [],
  };

  // ---- WebAudio Synth driven by sounds.csv + extra_sounds.csv (C06) ----
  function playSound(soundId) {
    if (!state.soundOn || !state.userInteracted) return;
    const row = SOUNDS_BY_ID[soundId];
    if (!row) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!state.audioCtx) state.audioCtx = new AC();
      if (state.audioCtx.state === 'suspended') state.audioCtx.resume();
      const ctx = state.audioCtx;
      const now = ctx.currentTime;
      const gainNode = ctx.createGain();
      const vol = Math.min(0.25, +(row.gain || 0.08));
      gainNode.gain.setValueAtTime(vol, now);
      gainNode.gain.exponentialRampToValueAtTime(0.0008, now + 0.16);
      gainNode.connect(ctx.destination);
      const spec = String(row.synth || '');
      if (spec.includes('noise')) {
        const len = Math.floor(ctx.sampleRate * 0.12);
        const buf = ctx.createBuffer(1, len, ctx.sampleRate);
        const data = buf.getChannelData(0);
        for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / len);
        const src = ctx.createBufferSource();
        src.buffer = buf;
        const fil = ctx.createBiquadFilter();
        fil.type = spec.includes('lowpass') ? 'lowpass' : spec.includes('hp') ? 'highpass' : 'bandpass';
        fil.frequency.setValueAtTime(spec.includes('400') ? 400 : spec.includes('3k') ? 3000 : 1800, now);
        src.connect(fil);
        fil.connect(gainNode);
        src.start(now);
      } else {
        const osc = ctx.createOscillator();
        osc.type = spec.includes('triangle') ? 'triangle' : 'sine';
        const f0 = spec.includes('2.8k') ? 2800 : spec.includes('1.2k') ? 1200 : spec.includes('260') ? 260 : 220;
        const f1 = spec.includes('3.6k') ? 3600 : spec.includes('190') ? 190 : f0 * 0.85;
        osc.frequency.setValueAtTime(f0, now);
        osc.frequency.exponentialRampToValueAtTime(Math.max(40, f1), now + 0.14);
        osc.connect(gainNode);
        osc.start(now);
        osc.stop(now + 0.16);
      }
    } catch (e) { /* audio blocked in headless */ }
  }

  function setSound(on, fromUser) {
    state.soundOn = !!on;
    if (fromUser) store.set('derpy-den-sound', state.soundOn ? 'on' : 'off');
    const btn = $('#btn-sound');
    if (btn) {
      btn.setAttribute('aria-pressed', String(state.soundOn));
      btn.textContent = state.soundOn ? 'Sound: On' : 'Sound: Off';
    }
    if (window.FX && FX.setSound) FX.setSound(state.soundOn);
  }

  function setReducedMotion(on) {
    state.reducedMotion = !!on;
    document.body.classList.toggle('reduced-motion', state.reducedMotion);
    document.body.dataset.fxReduced = state.reducedMotion ? '1' : '0';
    const btn = $('#btn-motion');
    if (btn) {
      btn.setAttribute('aria-pressed', String(state.reducedMotion));
      btn.textContent = state.reducedMotion ? 'Motion: Reduced' : 'Motion: On';
    }
    if (state.reducedMotion) {
      state.tiltX = 0;
      state.tiltY = 0;
      applyParallax(0, 0);
    }
  }

  // ---- Room geometry helpers ----
  const totalVw = ROOMS.reduce((s, r) => s + (+r.width_vw || 60), 0);
  const ROOM_LAYOUT = {};
  {
    let cursor = 0;
    ROOMS.forEach(r => {
      const w = (+r.width_vw || 60) / totalVw;
      ROOM_LAYOUT[r.id] = { start: cursor, width: w, center: cursor + w / 2, room: r };
      cursor += w;
    });
  }

  function houseXFor(roomId, localX) {
    const rl = ROOM_LAYOUT[roomId] || ROOM_LAYOUT[ROOMS[0].id];
    return rl.start + Math.max(0.05, Math.min(0.95, +localX || 0.5)) * rl.width;
  }

  // ---- Palette token helper from hojak/rows/palette.csv ----
  function pal(tok, fallback) {
    const row = PALETTE[tok];
    if (!row) return fallback;
    return state.look === 'shadowbox' ? row.dark : row.light;
  }

  // ---- Source / freshness metadata badge (C04) ----
  function feedInfoHtml(feedId) {
    const meta = FEEDS_META[feedId];
    const data = state.feeds[feedId] || {};
    if (!meta) return '<div class="hover-src">Source: modules/den/rows/ (built ' + RAW.built_at + ')</div>';
    const isSynth = state.demoOffline || !!data.synthetic || meta.real === 'no';
    const asOf = data.as_of || RAW.built_at;
    const synthHtml = isSynth
      ? ' <a class="synth-badge" href="' + DOCS_SYNTH + '" target="_blank" rel="noopener">synthetic · docs/33</a>'
      : '';
    return '<div class="hover-src"><strong>Source:</strong> ' + esc(meta.id) + ' (' + esc(meta.path_or_api || meta.source) + ')<br><strong>As of:</strong> ' + esc(asOf) + synthHtml + '</div>';
  }

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // ---- Studio kit bridge (C02): adopt Den feed data and render real SUITE charts ----
  function renderStudioSvg(container, dsId, title, fields, rows, vizId, enc, W, H) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'suite-svg');
    svg.setAttribute('data-studio-viz', vizId);
    svg.setAttribute('aria-hidden', 'true');
    container.appendChild(svg);
    if (window.SUITE && SUITE.adopt && SUITE.render && rows.length) {
      SUITE.adopt(dsId, title, fields, rows);
      SUITE.render(svg, dsId, vizId, enc, { mini: true, look: state.look, W: W || 140, H: H || 56, pad: 4 });
    }
    return svg;
  }

  // ---- Render each object's papercraft + Studio viz interior ----
  function populateObjectViz(btn, obj) {
    const viz = btn.querySelector('.obj-viz');
    const pill = btn.querySelector('.obj-pill');
    const foot = btn.querySelector('.obj-foot');
    viz.innerHTML = '';
    const fdata = state.feeds[obj.feed] || {};

    if (obj.id === 'tv') {
      const items = fdata.items || [];
      pill.textContent = items.length ? (fdata.burst ? items.length + '/hr' : items.length + ' ev') : 'quiet';
      if (!items.length) {
        // B01: zero events today -> calm test card
        viz.innerHTML = '<div class="tv-quiet-card">quiet day<br>last: ' + esc(fdata.last_seen || fdata.as_of || 'yesterday') + '</div>';
        foot.textContent = 'quiet day · ' + (fdata.last_seen || fdata.as_of || '');
      } else {
        let tickerText;
        const byHome = {};
        items.forEach(it => { byHome[it.home || 'hearth'] = (byHome[it.home || 'hearth'] || 0) + 1; });
        const summaryRows = Object.keys(byHome).map(h => ({ home: h, count: byHome[h] }));
        if (fdata.burst || items.length > 50) {
          // B02: 400 events/hr -> throttle to summary line per home
          tickerText = summaryRows.map(r => r.home + ': ' + r.count + ' events/hr').join('  ·  ');
          foot.textContent = 'throttled summary (' + items.length + ' events)';
        } else {
          tickerText = items.slice(0, 8).map(it => '[' + it.home + '] ' + it.title).join('  ·  ');
          foot.textContent = 'live ticker · ' + items.length + ' recent';
        }
        const wrap = document.createElement('div');
        wrap.className = 'tv-ticker-wrap';
        wrap.innerHTML = '<span class="tv-ticker-track">' + esc(tickerText) + '  ·  ' + esc(tickerText) + '</span>';
        viz.appendChild(wrap);
        renderStudioSvg(viz, 'den_tv', 'Activity by home',
          [{ field: 'home', kind: 'dim', label: 'Home' }, { field: 'count', kind: 'measure', label: 'Events', agg: 'sum' }],
          summaryRows, 'bar', { x: 'home', y: 'count' }, 150, 42);
      }
      return;
    }

    if (obj.id === 'computer') {
      const states = fdata.states || [];
      const spark = fdata.sparkline || [];
      const total = states.reduce((s, r) => s + (+r.count || 0), 0);
      pill.textContent = total + ' thr';
      renderStudioSvg(viz, 'den_comp_line', 'Replies/hr',
        [{ field: 'hour', kind: 'time', label: 'Hour' }, { field: 'replies', kind: 'measure', label: 'Replies', agg: 'sum' }],
        spark, 'line', { x: 'hour', y: 'replies' }, 130, 30);
      renderStudioSvg(viz, 'den_comp_bar', 'Threads',
        [{ field: 'state', kind: 'dim', label: 'State' }, { field: 'count', kind: 'measure', label: 'Threads', agg: 'sum' }],
        states, 'bar', { x: 'state', y: 'count' }, 130, 26);
      foot.textContent = states.map(s => s.state[0] + ':' + s.count).join(' ');
      return;
    }

    if (obj.id === 'painting-flow') {
      const flow = fdata.flow || [];
      pill.textContent = 'n=' + (fdata.count || 0);
      renderStudioSvg(viz, 'den_flow', 'Process flow',
        [{ field: 'from', kind: 'from', label: 'From' }, { field: 'to', kind: 'to', label: 'To' }, { field: 'count', kind: 'measure', label: 'Steps', agg: 'sum' }],
        flow, 'sankey', { from: 'from', to: 'to', y: 'count' }, 150, 56);
      foot.textContent = (fdata.newest && fdata.newest.rule) ? 'newest: ' + fdata.newest.rule : 'process flow';
      return;
    }

    if (obj.id === 'painting-forks') {
      const items = fdata.items || [];
      pill.textContent = (fdata.kept_count || 0) + 'k/' + (fdata.data_count || 0) + 'd';
      const rows = [
        { branch: 'Kept', kind: 'ink', count: Math.max(1, fdata.kept_count || 1) },
        { branch: 'Data', kind: 'pencil', count: Math.max(1, fdata.data_count || 1) },
      ];
      renderStudioSvg(viz, 'den_forks_tree', 'Forks',
        [{ field: 'branch', kind: 'level', label: 'Branch' }, { field: 'kind', kind: 'level', label: 'Kind' }, { field: 'count', kind: 'measure', label: 'Forks', agg: 'sum' }],
        rows, 'tree', { levels: 'branch,kind', y: 'count' }, 140, 52);
      foot.textContent = (fdata.total || items.length) + ' logged forks';
      return;
    }

    if (obj.id === 'mistake-shelf') {
      const jars = (fdata.jars || []).slice(0, 10);
      pill.textContent = (fdata.total || 0) + ' jars';
      const rows = jars.map(j => ({ kind: j.label || j.kind, phylum: j.phylum || 'P?', count: +j.count || 1 }));
      renderStudioSvg(viz, 'den_mistakes', 'Mistakes',
        [{ field: 'kind', kind: 'dim', label: 'Kind' }, { field: 'phylum', kind: 'dim', label: 'Phylum' }, { field: 'count', kind: 'measure', label: 'Found', agg: 'sum' }],
        rows, 'bar', { x: 'kind', y: 'count', color: 'phylum' }, 165, 54);
      foot.textContent = jars.length ? 'top: ' + (jars[0].label || jars[0].kind) : 'empty shelf';
      return;
    }

    if (obj.id === 'pine') {
      const homes = fdata.homes || [];
      pill.textContent = homes.length + ' birds';
      const rows = homes.map(h => ({ tree: 'Hojak pine', home: h.home, notes: +h.notes || 1 }));
      renderStudioSvg(viz, 'den_pine', 'Homes',
        [{ field: 'tree', kind: 'level', label: 'Tree' }, { field: 'home', kind: 'level', label: 'Home' }, { field: 'notes', kind: 'measure', label: 'Notes', agg: 'sum' }],
        rows, 'tree', { levels: 'tree,home', y: 'notes' }, 135, 58);
      foot.textContent = homes.map(h => h.home).slice(0, 3).join(', ');
      return;
    }

    if (obj.id === 'patch') {
      const items = fdata.items || [];
      pill.textContent = items.length + ' PRs';
      const rows = items.map((p, idx) => ({ num: idx + 1, kind: p.kind || 'core', title: '#' + p.number + ' ' + p.title }));
      renderStudioSvg(viz, 'den_patch', 'Merged PRs',
        [{ field: 'num', kind: 'measure', label: 'Order', agg: 'sum' }, { field: 'kind', kind: 'dim', label: 'Area' }, { field: 'title', kind: 'label', label: 'PR' }],
        rows, 'strip', { x: 'num', y: 'kind', detail: 'title' }, 180, 44);
      foot.textContent = items.length + ' sprouts this week';
      return;
    }

    if (obj.id === 'mailslot') {
      const items = fdata.items || [];
      const full = items.length >= 25;
      pill.textContent = full ? 'basket ' + items.length : items.length + ' PRs';
      viz.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;gap:4px;font-size:11px;font-weight:800;">'
        + (full ? '<span class="obj-pill">FULL BASKET</span>' : '<span>' + items.length + ' envelopes</span>')
        + '</div>';
      foot.textContent = full ? 'capped basket (' + items.length + ')' : (items[0] ? '#' + items[0].number : 'empty');
      return;
    }

    if (obj.id === 'fork-trunk') {
      const n = fdata.data_count || 0;
      const deg = -Math.min(35, 6 + Math.floor(n * 1.2));
      pill.textContent = n + ' saved';
      viz.innerHTML = '<div class="trunk-lid" style="transform:rotate(' + deg + 'deg)"></div>'
        + '<div class="trunk-body">' + n + ' options</div>';
      foot.textContent = 'kept as data';
      return;
    }

    if (obj.id === 'lamp') {
      const stale = !!fdata.stale;
      const st = stale ? 'neutral' : (fdata.status || 'green');
      pill.textContent = stale ? 'stale' : st;
      viz.innerHTML = '<div class="lamp-bulb state-' + esc(st) + '" data-ci-state="' + esc(st) + '"></div>';
      foot.textContent = stale ? 'neutral (stale)' : 'CI: ' + st;
      return;
    }

    if (obj.id === 'round-window') {
      const stale = !!fdata.stale;
      const st = stale ? 'fog' : (fdata.status === 'failed' ? 'drizzle' : fdata.status === 'running' ? 'cloudy' : 'sunny');
      pill.textContent = st;
      viz.innerHTML = '<div class="window-circle weather-' + esc(st) + '">' + esc(st) + '</div>';
      foot.textContent = stale ? 'last seen: ' + esc(fdata.as_of || '3d ago') : (state.look === 'shadowbox' ? st + ' · moon' : st);
      return;
    }

    if (obj.id === 'pinboard') {
      const lanes = fdata.lanes || { needs_will: [], in_progress: [], done: [] };
      pill.textContent = (lanes.needs_will || []).length + ' Will';
      viz.innerHTML = '<div class="kanban-mini">'
        + '<div class="kanban-lane"><strong>' + (lanes.needs_will || []).length + '</strong>Will</div>'
        + '<div class="kanban-lane"><strong>' + (lanes.in_progress || []).length + '</strong>Now</div>'
        + '<div class="kanban-lane"><strong>' + (lanes.done || []).length + '</strong>Done</div>'
        + '</div>';
      foot.textContent = (fdata.total || 0) + ' tasks pinned';
      return;
    }

    if (obj.id === 'fridge') {
      const nw = fdata.newest || { n: '0', rule: 'P00' };
      pill.textContent = '#' + (nw.n || '0');
      const tokens = String(nw.rule || 'P00').split(/\s+/).slice(0, 3);
      viz.innerHTML = '<div class="fridge-magnets">'
        + '<span class="magnet-tile" style="--rot:-3deg">#' + esc(nw.n) + '</span>'
        + tokens.map((t, i) => '<span class="magnet-tile" style="--rot:' + (i % 2 ? 3 : -2) + 'deg">' + esc(t) + '</span>').join('')
        + '</div>';
      foot.textContent = (nw.rule || '').slice(0, 22);
      return;
    }

    if (obj.id === 'kettle') {
      const raw = +(fdata.raw_pct != null ? fdata.raw_pct : (fdata.pct_left || 0));
      const clamped = Math.max(0, Math.min(100, raw));
      const held = raw < 0 || raw > 100 || !!fdata.held;
      pill.textContent = held ? 'held' : clamped + '%';
      viz.innerHTML = '<div class="gauge-bar"><div class="gauge-fill" style="width:' + clamped + '%"></div></div>'
        + '<div style="font-size:10px;margin-top:3px;font-weight:700;">'
        + (held ? '<span class="held-badge">held</span> raw ' + esc(raw) + '%' : clamped + '% steam (synthetic)')
        + '</div>';
      foot.textContent = held ? 'clamped ' + clamped + '% (raw ' + raw + '%)' : 'weekly budget';
      return;
    }

    if (obj.id === 'magpie') {
      const cnt = (fdata.items || []).length || fdata.count || 0;
      pill.textContent = cnt ? cnt + ' ask' : 'quiet';
      viz.innerHTML = '<svg viewBox="0 0 80 42" width="76" height="38" aria-hidden="true">'
        + '<path d="M10 34 Q40 28 70 32" stroke="' + pal('bark', '#6b4a2e') + '" stroke-width="4" fill="none"/>'
        + (cnt > 0
          ? '<ellipse cx="42" cy="22" rx="13" ry="8" fill="' + pal('magpie', '#16181d') + '"/>'
            + '<ellipse cx="43" cy="25" rx="7" ry="4" fill="' + pal('magpie_white', '#fbfaf6') + '"/>'
            + '<circle cx="54" cy="15" r="5.5" fill="' + pal('magpie', '#16181d') + '"/>'
            + '<polygon points="59,14 67,16 59,18" fill="' + pal('eye', '#f6c400') + '"/>'
            + '<path d="M29 22 L12 16 L27 26 Z" fill="' + pal('magpie_sheen', '#2c4a7a') + '"/>'
            + '<circle cx="55.5" cy="14" r="1.2" fill="' + pal('gleam', '#ffffff') + '"/>'
          : '<text x="40" y="20" text-anchor="middle" font-size="9" fill="' + pal('ink', '#1f1a17') + '">branch empty</text>')
        + '</svg>';
      foot.textContent = cnt ? 'magpie perched' : 'nothing waiting';
      return;
    }

    // Armchair or any future object row without a feed
    pill.textContent = obj.derpy_verb ? obj.derpy_verb.split('|')[0] : 'prop';
    viz.innerHTML = '<svg viewBox="0 0 80 44" width="74" height="40" aria-hidden="true">'
      + '<rect x="16" y="8" width="48" height="24" rx="8" fill="' + pal('cinnabar', '#c4392b') + '" stroke="' + pal('ink', '#1f1a17') + '" stroke-width="2"/>'
      + '<rect x="10" y="20" width="12" height="18" rx="4" fill="' + pal('coat_shade', '#b9772a') + '" stroke="' + pal('ink', '#1f1a17') + '" stroke-width="2"/>'
      + '<rect x="58" y="20" width="12" height="18" rx="4" fill="' + pal('coat_shade', '#b9772a') + '" stroke="' + pal('ink', '#1f1a17') + '" stroke-width="2"/>'
      + '<rect x="18" y="24" width="44" height="14" rx="4" fill="' + pal('cream', '#f6ecd6') + '" stroke="' + pal('ink', '#1f1a17') + '" stroke-width="2"/>'
      + '</svg>';
    foot.textContent = 'derpy spot';
  }

  // ---- Build Derpy SVG strictly from resident.csv parts + hojak palette (C03) ----
  function buildDerpyActor() {
    const roomsEl = $('#den-rooms');
    let host = $('#den-resident-layer');
    if (!host) {
      host = document.createElement('div');
      host.className = 'den-resident-layer';
      host.id = 'den-resident-layer';
    }
    if (roomsEl && host.parentNode !== roomsEl) roomsEl.appendChild(host);
    host.innerHTML = '';
    const el = document.createElement('div');
    el.className = 'derpy-actor';
    el.id = 'derpy-actor';
    el.setAttribute('aria-label', (RESIDENT.name || 'Derpy') + ', ' + (RESIDENT.kind || 'tiny-kaiju'));
    const bubble = document.createElement('div');
    bubble.className = 'derpy-bubble';
    bubble.id = 'derpy-bubble';
    bubble.textContent = 'wandering';
    el.appendChild(bubble);

    const parts = String(RESIDENT.parts || '').split('|').filter(Boolean);
    const coat = pal('coat', '#d99a3a');
    const shade = pal('coat_shade', '#b9772a');
    const cream = pal('cream', '#f6ecd6');
    const line = pal('line', '#1f1a17');
    const eye = pal('eye', '#f6c400');
    const cin = pal('cinnabar', '#c4392b');
    const pup = pal('pupil', '#14100e');
    const tongue = pal('tongue', '#ef8f86');
    const gleam = pal('gleam', '#ffffff');

    // Original folk-tiger kaiju cut from paper with visible brass split-pin joints
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 110 110');
    svg.setAttribute('class', 'derpy-svg');
    svg.setAttribute('width', '112');
    svg.setAttribute('height', '112');
    svg.setAttribute('data-parts', parts.join('|'));
    svg.innerHTML =
      '<g data-part="tail"><path d="M26 74 Q8 64 14 48 Q20 58 32 66 Z" fill="' + coat + '" stroke="' + line + '" stroke-width="2.2"/><circle cx="28" cy="70" r="3" fill="#ffd21f" stroke="' + line + '" stroke-width="1.2"/></g>'
      + '<g data-part="back-spikes"><polygon points="30,52 24,44 35,46" fill="' + cin + '" stroke="' + line + '" stroke-width="1.5"/><polygon points="28,62 20,57 31,58" fill="' + cin + '" stroke="' + line + '" stroke-width="1.5"/></g>'
      + '<g data-part="body"><ellipse cx="52" cy="72" rx="22" ry="18" fill="' + coat + '" stroke="' + line + '" stroke-width="2.4"/><path d="M40 62 L46 66 M37 72 L45 73 M41 81 L48 79" stroke="' + line + '" stroke-width="2.2" stroke-linecap="round"/></g>'
      + '<g data-part="belly"><ellipse cx="59" cy="75" rx="11" ry="12" fill="' + cream + '" stroke="' + line + '" stroke-width="1.6"/></g>'
      + '<g data-part="left-claw"><ellipse cx="42" cy="89" rx="7" ry="5" fill="' + shade + '" stroke="' + line + '" stroke-width="2"/><circle cx="43" cy="86" r="2.4" fill="#ffd21f" stroke="' + line + '" stroke-width="1"/></g>'
      + '<g data-part="right-claw"><ellipse cx="64" cy="89" rx="7" ry="5" fill="' + shade + '" stroke="' + line + '" stroke-width="2"/><circle cx="63" cy="86" r="2.4" fill="#ffd21f" stroke="' + line + '" stroke-width="1"/></g>'
      + '<g data-part="head" transform="rotate(-7 58 42)">'
      + '  <g data-part="horn-nub"><polygon points="48,18 52,8 57,19" fill="' + cin + '" stroke="' + line + '" stroke-width="1.8"/></g>'
      + '  <ellipse cx="58" cy="40" rx="22" ry="19" fill="' + coat + '" stroke="' + line + '" stroke-width="2.4"/>'
      + '  <ellipse cx="63" cy="47" rx="12" ry="8" fill="' + cream + '" stroke="' + line + '" stroke-width="1.4"/>'
      + '  <path d="M44 26 Q50 22 54 27" stroke="' + line + '" stroke-width="2.4" fill="none"/>'
      + '  <path d="M62 23 Q69 18 75 24" stroke="' + line + '" stroke-width="2.4" fill="none"/>'
      + '  <g data-part="left-eye" class="derpy-eye"><circle cx="49" cy="37" r="6.8" fill="' + eye + '" stroke="' + cin + '" stroke-width="1.8"/><circle cx="50" cy="37" r="3.6" fill="' + pup + '"/><circle cx="51.4" cy="35.3" r="1.3" fill="' + gleam + '"/></g>'
      + '  <g data-part="right-eye" class="derpy-eye"><circle cx="68" cy="36" r="6.2" fill="' + eye + '" stroke="' + cin + '" stroke-width="1.8"/><circle cx="68.5" cy="36" r="2.5" fill="' + pup + '"/><circle cx="69.6" cy="34.6" r="1.1" fill="' + gleam + '"/></g>'
      + '  <path d="M55 48 Q63 53 71 47" stroke="' + line + '" stroke-width="2" fill="none" stroke-linecap="round"/>'
      + '  <g data-part="tongue"><path d="M64 50 Q67 57 70 50 Z" fill="' + tongue + '" stroke="' + line + '" stroke-width="1.3"/></g>'
      + '  <circle cx="55" cy="57" r="2.8" fill="#ffd21f" stroke="' + line + '" stroke-width="1.1"/>'
      + '</g>';
    el.appendChild(svg);
    host.appendChild(el);
    positionDerpy();
  }

  function positionDerpy() {
    const actor = $('#derpy-actor');
    if (!actor) return;
    actor.style.left = (state.derpy.x * 100).toFixed(3) + '%';
    actor.classList.toggle('facing-left', state.derpy.facing < 0);
    actor.classList.toggle('is-walking', state.derpy.walking && !state.reducedMotion);
  }

  // ---- Build chrome & stage completely from rows (C01, C14) ----
  function buildTopChrome() {
    // Room jump buttons from rooms.csv
    const roomTabs = $('#room-tabs');
    roomTabs.innerHTML = '';
    ROOMS.forEach(r => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'paper-btn';
      b.dataset.room = r.id;
      b.dataset.fx = 'button';
      b.textContent = r.title.replace(/^The\s+/i, '');
      b.addEventListener('click', () => {
        markUserInteraction();
        playSound('page_turn');
        focusRoom(r.id);
      });
      roomTabs.appendChild(b);
    });

    // Neutral doors A-D bar from rows/doors.csv (C14)
    const doorsBar = $('#doors-bar');
    doorsBar.innerHTML = '';
    const lbl = document.createElement('span');
    lbl.style.cssText = 'font-size:11px;font-weight:800;margin-right:2px;';
    lbl.textContent = 'Views:';
    doorsBar.appendChild(lbl);
    DOORS.forEach(d => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'paper-btn door-chip';
      b.dataset.doorId = d.id;
      b.dataset.fx = 'button';
      b.textContent = d.label;
      b.setAttribute('aria-label', 'Open door ' + d.label + ': ' + d.hover);
      b.title = d.hover;
      b.addEventListener('click', () => openDoor(d));
      doorsBar.appendChild(b);
    });

    // Look switcher from looks.csv (U4)
    const lookSwitch = $('#look-switch');
    lookSwitch.innerHTML = '';
    LOOKS.forEach(lk => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'paper-btn';
      b.dataset.lookBtn = lk.id;
      b.dataset.fx = 'button';
      b.textContent = lk.id === 'diorama' ? 'Day diorama' : 'Night shadow-box';
      b.title = lk.about;
      b.addEventListener('click', () => {
        markUserInteraction();
        playSound('page_turn');
        applyLook(lk.id);
      });
      lookSwitch.appendChild(b);
    });
  }

  function buildStage() {
    const house = $('#den-house');
    const roomsEl = $('#den-rooms');
    roomsEl.innerHTML = '';

    // House width in diorama look comes from sum of rooms.csv width_vw
    house.style.width = totalVw + 'vw';

    // Sky card
    const sky = $('#den-sky');
    sky.innerHTML = '<div class="sky-orb"></div>'
      + '<div class="sky-cloud" style="left:14%"></div>'
      + '<div class="sky-cloud" style="left:54%;top:42px;width:90px"></div>';

    // Rooms in order from rooms.csv, each with 5 parallax layers from layers.csv
    ROOMS.forEach(room => {
      const rEl = document.createElement('section');
      rEl.className = 'den-room';
      rEl.dataset.room = room.id;
      rEl.setAttribute('aria-label', room.title);
      rEl.style.width = ((+room.width_vw / totalVw) * 100).toFixed(4) + '%';
      rEl.style.background = state.look === 'shadowbox' ? room.night_tint : room.day_tint;

      rEl.innerHTML = '<div class="room-backdrop"></div><div class="room-floor"></div>'
        + '<div class="room-label">' + esc(room.title) + '</div>';

      const layerEls = {};
      LAYERS.forEach(ly => {
        const lDiv = document.createElement('div');
        lDiv.className = 'room-layer';
        lDiv.dataset.layer = ly.id;
        lDiv.dataset.parallax = ly.parallax;
        rEl.appendChild(lDiv);
        layerEls[ly.id] = lDiv;
      });

      // Collect interactive items in this room (objects + doors) sorted left-to-right for C11/C14 keyboard order
      const roomDoors = DOORS.filter(d => d.room === room.id);
      const roomObjects = OBJECTS.filter(o => o.room === room.id);

      // Render doors from rows/doors.csv (C14: neutral labels A-D, keyboard reachable)
      roomDoors.forEach(door => {
        const ly = LAYER_BY_ID[door.layer] || LAYER_BY_ID.far;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'den-door';
        btn.id = 'door-' + door.id;
        btn.dataset.doorId = door.id;
        btn.dataset.doorOrder = door.order;
        btn.dataset.fx = 'button';
        btn.style.left = Math.round((+door.x || 0.1) * 100) + '%';
        btn.style.transform = 'translateX(-50%)';
        btn.setAttribute('aria-label', 'Door ' + door.label + ' — ' + door.hover);
        btn.innerHTML = '<span class="door-plaque">' + esc(door.label) + '</span>'
          + '<span class="door-knob" aria-hidden="true"></span>'
          + '<span class="door-caption">Take ' + esc(door.label) + '</span>';

        btn.addEventListener('pointerenter', e => showHoverCard(e, 'Door ' + door.label, door.hover + ' — ' + door.press, null, 'rows/doors.csv · target: ' + door.target));
        btn.addEventListener('pointermove', moveHoverCard);
        btn.addEventListener('pointerleave', hideHoverCard);
        btn.addEventListener('focus', () => showHoverCardForEl(btn, 'Door ' + door.label, door.hover + ' — ' + door.press, null, 'rows/doors.csv · target: ' + door.target));
        btn.addEventListener('blur', hideHoverCard);
        btn.addEventListener('click', e => {
          markUserInteraction();
          if (state.look === 'shadowbox' && !e.shiftKey && e.detail > 0) {
            showRadialMenu(e.clientX, e.clientY, [
              { label: 'Open take ' + door.label, fn: () => openDoor(door) },
              { label: 'Peek inside', fn: () => sendDerpyToDoor(door) },
              { label: 'Door notes', fn: () => openDoorPanel(door) },
            ]);
          } else {
            openDoor(door);
          }
        });
        (layerEls[ly.id] || layerEls.far).appendChild(btn);
      });

      // Render objects from rows/objects.csv
      roomObjects.forEach((obj) => {
        const ly = LAYER_BY_ID[obj.layer] || LAYER_BY_ID.mid;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'den-object obj-' + obj.id;
        btn.id = 'obj-' + obj.id;
        btn.dataset.objectId = obj.id;
        btn.dataset.room = obj.room;
        btn.dataset.fx = 'card';
        btn.style.setProperty('--obj-shadow', '0 ' + (ly.shadow_px || 4) + 'px ' + ((+ly.shadow_px || 4) * 2.4) + 'px rgba(0,0,0,0.24)');

        const prettyTitle = obj.id.replace(/-/g, ' ');
        btn.setAttribute('aria-label', prettyTitle + ': ' + (obj.hover || obj.shows || room.title));
        btn.innerHTML = '<div class="obj-head"><span class="obj-title">' + esc(prettyTitle) + '</span><span class="obj-pill">…</span></div>'
          + '<div class="obj-viz"></div>'
          + '<div class="obj-foot"></div>';

        btn.addEventListener('pointerenter', e => showObjectHover(e, obj));
        btn.addEventListener('pointermove', moveHoverCard);
        btn.addEventListener('pointerleave', hideHoverCard);
        btn.addEventListener('focus', () => showObjectHoverForEl(btn, obj));
        btn.addEventListener('blur', hideHoverCard);
        btn.addEventListener('click', e => {
          markUserInteraction();
          playSound('paper_slip');
          if (state.look === 'shadowbox' && e.detail > 0) {
            showRadialMenu(e.clientX, e.clientY, [
              { label: 'Inspect panel', fn: () => openObjectPanel(obj) },
              { label: 'Send Derpy here', fn: () => sendDerpyToObject(obj) },
              { label: 'Close menu', fn: () => hideRadialMenu() },
            ]);
          } else {
            openObjectPanel(obj);
          }
        });

        (layerEls[ly.id] || layerEls.mid).appendChild(btn);
        populateObjectViz(btn, obj);
      });

      roomsEl.appendChild(rEl);
    });

    buildDerpyActor();
    layoutRoomItems();
    renderPanelDoorsSection();
    if (window.FX && FX.wire) {
      try { FX.wire(document.body); } catch (e) { /* keep going */ }
    }
  }

  // Non-overlapping room interior layout driven by rows/objects.csv & rows/doors.csv x-order
  function layoutRoomItems() {
    const compact = state.look === 'shadowbox';
    ROOMS.forEach(room => {
      const roomObjs = OBJECTS.filter(o => o.room === room.id).slice().sort((a, b) => (+a.x || 0) - (+b.x || 0));
      const roomDoors = DOORS.filter(d => d.room === room.id).slice().sort((a, b) => (+a.order || 0) - (+b.order || 0));

      // Place doors strictly in order without overlap even in compact 5-room shadowbox
      roomDoors.forEach((door, i) => {
        const el = $('#door-' + door.id);
        if (!el) return;
        let pct = Math.round((+door.x || 0.12) * 100);
        if (compact) {
          if (roomDoors.length > 1) {
            pct = 18 + i * 26;
          } else {
            pct = Math.max(18, Math.min(82, pct));
          }
        } else {
          pct = Math.max(7, Math.min(92, pct));
        }
        el.style.left = pct + '%';
      });

      // Place objects in clean non-overlapping rows preserving their CSV x-ordering
      const n = roomObjs.length;
      if (compact) {
        // 2-column grid in upper 54% of room so doors at bottom never collide
        const cols = 2;
        const wPct = 44;
        roomObjs.forEach((obj, idx) => {
          const el = $('#obj-' + obj.id);
          if (!el) return;
          const col = idx % cols;
          const row = Math.floor(idx / cols);
          const leftPct = col === 0 ? 4 : 52;
          const topPct = 9 + row * 24;
          el.style.left = leftPct + '%';
          el.style.top = topPct + '%';
          el.style.width = wPct + '%';
        });
      } else {
        // Diorama wide room: spread horizontally by x-order with zero overlap
        const pad = 4;
        const gap = 3;
        const slotW = Math.min(28, (100 - pad * 2 - gap * Math.max(0, n - 1)) / Math.max(1, n));
        roomObjs.forEach((obj, idx) => {
          const el = $('#obj-' + obj.id);
          if (!el) return;
          const ly = LAYER_BY_ID[obj.layer] || LAYER_BY_ID.mid;
          const leftPct = pad + idx * (slotW + gap);
          const topPct = ly.id === 'far' ? 14 : ly.id === 'near' ? 40 : ly.id === 'stage' ? 42 : 28;
          el.style.left = leftPct.toFixed(1) + '%';
          el.style.top = topPct + '%';
          el.style.width = slotW.toFixed(1) + '%';
        });
      }
    });
  }

  function refreshAllObjects() {
    OBJECTS.forEach(obj => {
      const btn = $('#obj-' + obj.id);
      if (btn) populateObjectViz(btn, obj);
    });
    const banner = $('#demo-banner');
    if (banner) {
      banner.hidden = !state.demoOffline;
      const link = $('#demo-docs-link');
      if (link) link.href = DOCS_SYNTH;
    }
  }

  // ---- Hover tooltip card (C04, B03 safe wrap + clip) ----
  function showObjectHover(e, obj) {
    let extra = '';
    if (obj.id === 'mailslot') {
      const items = (state.feeds['feed:prs'] || {}).items || [];
      if (items[0]) extra = '<div style="margin-top:4px;font-weight:700;">Latest: #' + esc(items[0].number) + ' ' + esc(items[0].title) + '</div>';
    } else if (obj.id === 'kettle') {
      const b = state.feeds['feed:budget'] || {};
      const raw = b.raw_pct != null ? b.raw_pct : b.pct_left;
      if (raw < 0 || raw > 100 || b.held) {
        extra = '<div style="margin-top:4px;"><span class="held-badge">held</span> Raw value: ' + esc(raw) + '% (clamped on gauge)</div>';
      }
    }
    showHoverCard(e, obj.id.replace(/-/g, ' '), (obj.hover || obj.shows || '') + extra, obj.feed);
  }

  function showObjectHoverForEl(el, obj) {
    const r = el.getBoundingClientRect();
    showObjectHover({ clientX: r.left + r.width / 2, clientY: r.top + 8 }, obj);
  }

  function showHoverCardForEl(el, title, bodyHtml, feedId, customSource) {
    const r = el.getBoundingClientRect();
    showHoverCard({ clientX: r.left + r.width / 2, clientY: r.top + 8 }, title, bodyHtml, feedId, customSource);
  }

  function showHoverCard(e, title, bodyHtml, feedId, customSource) {
    const card = $('#den-hover-card');
    const srcHtml = customSource
      ? '<div class="hover-src"><strong>Source:</strong> ' + esc(customSource) + '<br><strong>As of:</strong> ' + esc(RAW.built_at) + '</div>'
      : feedInfoHtml(feedId);
    card.innerHTML = '<div class="hover-title">' + esc(title) + '</div><div>' + bodyHtml + '</div>' + srcHtml;
    card.hidden = false;
    moveHoverCard(e);
  }

  function moveHoverCard(e) {
    const card = $('#den-hover-card');
    if (card.hidden) return;
    const x = Math.min(window.innerWidth - 316, Math.max(10, (e.clientX || 120) + 14));
    const y = Math.min(window.innerHeight - 230, Math.max(10, (e.clientY || 120) + 14));
    card.style.left = x + 'px';
    card.style.top = y + 'px';
  }

  function hideHoverCard() {
    $('#den-hover-card').hidden = true;
  }

  // ---- Shadowbox Radial Menu ----
  function showRadialMenu(x, y, items) {
    const menu = $('#radial-menu');
    menu.innerHTML = '';
    items.forEach(it => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'paper-btn';
      b.textContent = it.label;
      b.addEventListener('click', () => { hideRadialMenu(); it.fn(); });
      menu.appendChild(b);
    });
    menu.style.left = Math.max(96, Math.min(window.innerWidth - 96, x)) + 'px';
    menu.style.top = Math.max(96, Math.min(window.innerHeight - 96, y)) + 'px';
    menu.hidden = false;
  }

  function hideRadialMenu() {
    $('#radial-menu').hidden = true;
  }

  // ---- Right-hand detail panel (strictly <= 30% width, C09) ----
  function renderPanelDoorsSection() {
    const box = $('#panel-doors-section');
    if (!box) return;
    box.innerHTML = '<div class="panel-kicker">Derpy Home views (rows/doors.csv)</div>'
      + '<div class="panel-doors-grid"></div>';
    const grid = box.querySelector('.panel-doors-grid');
    DOORS.forEach(d => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'paper-btn';
      b.textContent = 'Door ' + d.label;
      b.title = d.hover;
      b.addEventListener('click', () => openDoor(d));
      grid.appendChild(b);
    });
  }

  function openObjectPanel(obj) {
    hideHoverCard();
    state.selectedItem = obj.id;
    const panel = $('#den-panel');
    panel.hidden = false;
    $('#btn-panel').setAttribute('aria-expanded', 'true');
    $('#panel-kicker').textContent = (obj.room || 'house') + ' · ' + (obj.studio_element || 'prop');
    $('#panel-title').textContent = obj.id.replace(/-/g, ' ');
    $('#panel-meta').innerHTML = feedInfoHtml(obj.feed);

    const body = $('#panel-body');
    const fdata = state.feeds[obj.feed] || {};
    let html = '<p style="margin-top:0">' + esc(obj.shows || obj.hover || '') + '</p>';

    if (obj.id === 'tv') {
      const items = (fdata.items || []).slice(0, 10);
      html += items.length
        ? '<ul class="panel-list">' + items.map(it => '<li><strong>' + esc(it.home) + '</strong> · ' + esc(it.title) + '<br><small>' + esc(it.at) + '</small></li>').join('') + '</ul>'
        : '<p><strong>quiet day</strong> — last seen ' + esc(fdata.last_seen || fdata.as_of || '') + '</p>';
    } else if (obj.id === 'mailslot') {
      const items = (fdata.items || []).slice(0, 12);
      html += '<p>Total open PRs: <strong>' + (fdata.items || []).length + '</strong></p>'
        + '<ul class="panel-list">' + items.map(p => '<li><strong>#' + esc(p.number) + '</strong> [' + esc(p.state) + '] ' + esc(p.title) + '</li>').join('') + '</ul>';
    } else if (obj.id === 'mistake-shelf') {
      const jars = fdata.jars || [];
      html += '<ul class="panel-list">' + jars.map(j => '<li><strong>' + esc(j.kind) + '</strong>: ' + esc(j.label || j.kind) + ' (' + esc(j.count) + ')</li>').join('') + '</ul>';
    } else if (obj.id === 'painting-flow' || obj.id === 'fridge') {
      const rec = (fdata.recent || []).slice(0, 8);
      html += '<ul class="panel-list">' + rec.map(r => '<li><strong>#' + esc(r.n) + ' ' + esc(r.rule) + '</strong><br>' + esc((r.change || '').slice(0, 140)) + '</li>').join('') + '</ul>';
    } else if (obj.id === 'pinboard') {
      const lanes = fdata.lanes || { needs_will: [], in_progress: [], done: [] };
      html += '<p>Needs Will: <strong>' + lanes.needs_will.length + '</strong> · In progress: <strong>' + lanes.in_progress.length + '</strong> · Done: <strong>' + lanes.done.length + '</strong></p>';
      html += '<ul class="panel-list">' + lanes.needs_will.slice(0, 6).map(t => '<li><strong>Needs Will:</strong> ' + esc(t.title || t.id) + '</li>').join('') + '</ul>';
    } else if (obj.id === 'kettle') {
      const raw = fdata.raw_pct != null ? fdata.raw_pct : fdata.pct_left;
      const held = raw < 0 || raw > 100 || !!fdata.held;
      html += '<p>Steam gauge: <strong>' + Math.max(0, Math.min(100, +raw || 0)) + '%</strong>'
        + (held ? ' <span class="held-badge">held</span> (raw: ' + esc(raw) + '%)' : '') + '</p>'
        + '<p>' + esc(fdata.note || '') + '</p>';
    } else if (obj.id === 'computer') {
      const list = fdata.list || [];
      html += '<ul class="panel-list">' + list.map(t => '<li><strong>[' + esc(t.state) + ']</strong> ' + esc(t.title) + ' (' + esc(t.at) + ')</li>').join('') + '</ul>';
    } else if (obj.id === 'painting-forks' || obj.id === 'fork-trunk') {
      const items = (fdata.items || []).slice(0, 10);
      html += '<ul class="panel-list">' + items.map(f => '<li><strong>' + esc(f.id) + '</strong> (' + esc(f.outcome || 'data') + ')<br>' + esc(f.ask || '') + '</li>').join('') + '</ul>';
    } else if (obj.id === 'patch') {
      const items = fdata.items || [];
      html += '<ul class="panel-list">' + items.map(p => '<li><strong>#' + esc(p.number) + '</strong> ' + esc(p.title) + ' (' + esc(p.day) + ')</li>').join('') + '</ul>';
    } else if (obj.id === 'pine') {
      const homes = fdata.homes || [];
      html += '<ul class="panel-list">' + homes.map(h => '<li><strong>' + esc(h.home) + '</strong> — ' + esc(h.notes) + ' notes today</li>').join('') + '</ul>';
    } else if (obj.id === 'lamp' || obj.id === 'round-window') {
      html += '<p>Status: <strong>' + esc(fdata.stale ? 'stale (fog / neutral)' : (fdata.status || 'green')) + '</strong> · last seen ' + esc(fdata.as_of || '') + '</p>';
    }
    body.innerHTML = html;
  }

  function openDoorPanel(door) {
    const panel = $('#den-panel');
    panel.hidden = false;
    $('#btn-panel').setAttribute('aria-expanded', 'true');
    $('#panel-kicker').textContent = 'Door ' + door.label + ' · rows/doors.csv';
    $('#panel-title').textContent = door.hover;
    $('#panel-meta').innerHTML = '<div class="hover-src"><strong>Target:</strong> ' + esc(door.target) + '<br><strong>Room:</strong> ' + esc(door.room) + '</div>';
    $('#panel-body').innerHTML = '<p>' + esc(door.press) + '</p>'
      + '<button type="button" class="paper-btn is-active" id="panel-open-door-btn">Open take ' + esc(door.label) + ' full screen</button>';
    $('#panel-open-door-btn').addEventListener('click', () => openDoor(door));
  }

  function openHouseSummaryPanel() {
    const panel = $('#den-panel');
    panel.hidden = false;
    $('#btn-panel').setAttribute('aria-expanded', 'true');
    $('#panel-kicker').textContent = 'House overview';
    $('#panel-title').textContent = "Derpy's Den";
    $('#panel-meta').innerHTML = '<div class="hover-src"><strong>Rows built:</strong> ' + esc(RAW.built_at) + '<br><strong>Look:</strong> ' + esc((LOOK_BY_ID[state.look] || {}).title || state.look) + '</div>';
    $('#panel-body').innerHTML = '<p>Five papercraft rooms drawn strictly from <code>modules/den/rows/*.csv</code>, reusing Studio\'s <code>suite.js</code> chart engine and <code>feel/library</code>.</p>'
      + '<p>Pick any object in the house to inspect its source rows, or step through doors <strong>A–D</strong> below to open each Derpy Home view full screen.</p>';
  }

  function closePanel() {
    $('#den-panel').hidden = true;
    $('#btn-panel').setAttribute('aria-expanded', 'false');
    state.selectedItem = null;
  }

  // ---- Doors A-D full-screen view + paper return tab (C14, cloud/340) ----
  function openDoor(door) {
    markUserInteraction();
    hideHoverCard();
    hideRadialMenu();
    playSound('door_creak');
    state.openDoor = door;
    const overlay = $('#door-overlay');
    const bar = $('#door-frame-bar');
    const iframe = $('#door-iframe');
    const fallback = $('#door-fallback');
    const resolvedTarget = '../../../' + String(door.target || '').replace(/^\/+/, '');
    bar.textContent = 'Door ' + door.label + ' — ' + door.hover + ' (' + door.target + ')';
    iframe.src = resolvedTarget;
    iframe.hidden = false;
    fallback.hidden = true;
    overlay.dataset.doorId = door.id;
    overlay.dataset.doorLabel = door.label;
    overlay.dataset.doorTarget = door.target;
    overlay.hidden = false;
    $('#door-return-tab').focus();
  }

  function closeDoor() {
    const overlay = $('#door-overlay');
    if (overlay.hidden) return;
    playSound('page_turn');
    overlay.hidden = true;
    $('#door-iframe').src = 'about:blank';
    const prev = state.openDoor;
    state.openDoor = null;
    if (prev) {
      const btn = $('#door-' + prev.id);
      if (btn) btn.focus();
    }
  }

  // ---- Look switching (U4: diorama vs shadowbox) ----
  function applyLook(lookId) {
    if (!LOOK_BY_ID[lookId]) return;
    state.look = lookId;
    document.body.dataset.look = lookId;
    $$('[data-look-btn]').forEach(b => b.classList.toggle('is-active', b.dataset.lookBtn === lookId));
    $$('.den-room').forEach(rEl => {
      const r = ROOM_LAYOUT[rEl.dataset.room].room;
      rEl.style.background = lookId === 'shadowbox' ? r.night_tint : r.day_tint;
    });
    const lk = LOOK_BY_ID[lookId];
    $('#den-status-line').textContent = lk.title + ' · ' + ROOMS.length + ' rooms · ' + DOORS.length + ' doors';
    buildDerpyActor();
    layoutRoomItems();
    refreshAllObjects();
    if (lookId === 'shadowbox') {
      $('#den-house').style.transform = 'none';
    } else {
      focusRoom(state.activeRoom);
    }
  }

  // ---- Camera & Parallax ----
  function focusRoom(roomId) {
    const rl = ROOM_LAYOUT[roomId];
    if (!rl) return;
    state.activeRoom = roomId;
    $$('#room-tabs button').forEach(b => b.classList.toggle('is-active', b.dataset.room === roomId));
    if (state.look !== 'diorama') return;
    const vp = $('#den-viewport');
    const house = $('#den-house');
    const maxScroll = Math.max(0, house.scrollWidth - vp.clientWidth);
    const desired = rl.center * house.scrollWidth - vp.clientWidth / 2;
    state.cameraX = Math.max(0, Math.min(maxScroll, desired));
    house.style.transform = 'translate3d(' + (-state.cameraX).toFixed(1) + 'px, 0, 0)';
  }

  function applyParallax(nx, ny) {
    if (state.reducedMotion) {
      $$('.room-layer').forEach(l => { l.style.transform = 'none'; });
      if (state.look === 'shadowbox') $('#den-house').style.transform = 'none';
      return;
    }
    const lk = LOOK_BY_ID[state.look] || { parallax_gain: 1 };
    const gain = (+lk.parallax_gain || 1) * 14;
    $$('.room-layer').forEach(l => {
      const p = +l.dataset.parallax || 0;
      const dx = (nx * p * gain).toFixed(2);
      const dy = (ny * p * gain * 0.45).toFixed(2);
      l.style.transform = 'translate3d(' + dx + 'px, ' + dy + 'px, 0)';
    });
    if (state.look === 'shadowbox') {
      const rx = (-ny * 3.5).toFixed(2);
      const ry = (nx * 4.5).toFixed(2);
      $('#den-house').style.transform = 'rotateX(' + rx + 'deg) rotateY(' + ry + 'deg)';
    }
  }

  // ---- Derpy Autonomous Life State Machine (activities.csv + door-visit) ----
  function pickNextActivity(now) {
    const isNight = state.look === 'shadowbox';
    const actData = state.feeds['feed:activity'] || {};
    const thrData = state.feeds['feed:threads'] || {};
    const mailData = state.feeds['feed:mail'] || {};
    const prData = state.feeds['feed:prs'] || {};

    // B06: all threads waiting on our human -> suppress kettle, tap pinboard
    const allWaiting = !!thrData.all_waiting;
    if (allWaiting) {
      const pinAct = ACTIVITIES.find(a => a.id === 'pin-task') || ACTIVITIES[0];
      return startActivity(pinAct, now, 'tapping pinboard (waiting on Will)');
    }

    // B04: cap post-collection trips even with 80 open PRs
    const prCount = (prData.items || []).length;
    if (prCount > 0 && state.derpy.postTrips === 0 && Math.random() < 0.25) {
      state.derpy.postTrips = 1;
      const postAct = ACTIVITIES.find(a => a.id === 'collect-post');
      if (postAct) return startActivity(postAct, now);
    }

    // Weighted selection from activities.csv
    const pool = [];
    ACTIVITIES.forEach(a => {
      let w = isNight ? (+a.weight_night || 0) : (+a.weight_day || 0);
      if (a.id === 'watch-tv' && (!actData.items || !actData.items.length)) w = 0; // B01 quiet day -> pick other rooms
      if (a.id === 'brew' && allWaiting) w = 0; // B06 suppress kettle
      if (a.id === 'wave-magpie' && ((mailData.items || []).length > 0)) w = Math.max(w, 1);
      for (let i = 0; i < w; i++) pool.push(a);
    });
    const chosen = pool.length ? pool[Math.floor(Math.random() * pool.length)] : ACTIVITIES[0];
    startActivity(chosen, now);
  }

  function startActivity(act, now, customNote) {
    if (!act) return;
    state.derpy.activity = act;
    const durMs = ((+act.min_s || 4) + Math.random() * Math.max(1, (+act.max_s || 8) - (+act.min_s || 4))) * 1000;
    state.derpy.until = now + durMs;
    state.derpy.tickCount++;

    // Reset any ajar door before picking a new spot
    $$('.den-door.is-ajar').forEach(d => d.classList.remove('is-ajar'));

    if (act.id === 'door-visit' && DOORS.length) {
      // C14/cloud/340: Derpy peeks through a random door and comes back; NEVER navigates the page!
      const door = DOORS[Math.floor(Math.random() * DOORS.length)];
      sendDerpyToDoor(door, durMs, now);
      return;
    }

    const obj = OBJECTS.find(o => o.id === act.object);
    if (obj) {
      state.derpy.room = obj.room;
      state.derpy.targetX = houseXFor(obj.room, obj.x);
    } else {
      const r = ROOMS[Math.floor(Math.random() * ROOMS.length)];
      state.derpy.room = r.id;
      state.derpy.targetX = houseXFor(r.id, 0.25 + Math.random() * 0.5);
    }
    const label = customNote || (act.verb + (obj ? ' · ' + obj.id.replace(/-/g, ' ') : ''));
    updateActivityReadout(label);
    if (act.sound) playSound(act.sound);
    if (state.reducedMotion) {
      // C07: fade between spots instead of walking
      const actor = $('#derpy-actor');
      if (actor) actor.style.opacity = '0.35';
      state.derpy.x = state.derpy.targetX;
      state.derpy.walking = false;
      positionDerpy();
      if (actor) actor.style.opacity = '1';
    }
  }

  function sendDerpyToObject(obj) {
    const act = ACTIVITIES.find(a => a.object === obj.id) || { id: 'visit', object: obj.id, verb: 'inspect', min_s: 5, max_s: 8, sound: 'footstep' };
    startActivity(act, performance.now());
  }

  function sendDerpyToDoor(door, durMs, now) {
    state.derpy.room = door.room;
    state.derpy.targetX = houseXFor(door.room, door.x);
    state.derpy.until = (now || performance.now()) + (durMs || 6000);
    updateActivityReadout('peek · Door ' + door.label);
    const doorEl = $('#door-' + door.id);
    if (doorEl) {
      doorEl.classList.add('is-ajar');
      setTimeout(() => doorEl.classList.remove('is-ajar'), 2600);
    }
    playSound('door_creak');
  }

  function updateActivityReadout(text) {
    const b = $('#derpy-bubble');
    if (b) b.textContent = text;
    const f = $('#activity-readout');
    if (f) f.textContent = (RESIDENT.name || 'Derpy') + ': ' + text + ' (' + state.derpy.room + ')';
  }

  // ---- Main Animation Loop (60 fps target, B10 hidden-tab safe) ----
  function tick(now) {
    state.rafId = requestAnimationFrame(tick);
    const rawDt = now - state.lastFrameAt;
    state.lastFrameAt = now;

    if (rawDt > 0 && rawDt < 500) {
      state.fpsSamples.push(1000 / rawDt);
      if (state.fpsSamples.length > 90) state.fpsSamples.shift();
    }

    // B10: huge delta (e.g. tab hidden for 6 hours) -> wake gently from a nap, NO catch-up stampede!
    if (rawDt > 60000) {
      const napAct = ACTIVITIES.find(a => a.id === 'nap') || ACTIVITIES[0];
      state.derpy.walking = false;
      startActivity(napAct, now, 'woke from a nap');
      return;
    }

    const dt = Math.max(0, Math.min(rawDt, 50)) / 1000;

    // Screensaver check (C10: idle 60s -> fade chrome + follow Derpy)
    if (!state.screensaver && !state.openDoor && (now - state.lastInputAt) >= IDLE_MS) {
      enterScreensaver();
    }

    // Resident movement
    if (!state.reducedMotion) {
      const diff = state.derpy.targetX - state.derpy.x;
      const speedNorm = (+RESIDENT.walk_px_s || 42) / 1600;
      if (Math.abs(diff) > 0.004) {
        state.derpy.facing = diff > 0 ? 1 : -1;
        state.derpy.walking = true;
        const step = Math.sign(diff) * Math.min(Math.abs(diff), speedNorm * dt);
        state.derpy.x += step;
        positionDerpy();
        if (state.screensaver && state.look === 'diorama') {
          const vp = $('#den-viewport');
          const house = $('#den-house');
          const maxScroll = Math.max(0, house.scrollWidth - vp.clientWidth);
          const desired = state.derpy.x * house.scrollWidth - vp.clientWidth / 2;
          state.cameraX += (Math.max(0, Math.min(maxScroll, desired)) - state.cameraX) * Math.min(1, dt * 3);
          house.style.transform = 'translate3d(' + (-state.cameraX).toFixed(1) + 'px, 0, 0)';
        }
      } else {
        state.derpy.walking = false;
        positionDerpy();
      }
    }

    // Blink every blink_s
    const blinkMs = (+RESIDENT.blink_s || 4.5) * 1000;
    if (now - state.derpy.lastBlink > blinkMs) {
      state.derpy.lastBlink = now;
      $$('.derpy-eye').forEach(g => { g.style.transform = 'scaleY(0.12)'; g.style.transformOrigin = 'center'; });
      setTimeout(() => { $$('.derpy-eye').forEach(g => { g.style.transform = ''; }); }, 140);
    }

    if (now >= state.derpy.until) {
      pickNextActivity(now);
    }
  }

  function enterScreensaver() {
    state.screensaver = true;
    document.body.classList.add('screensaver');
    hideHoverCard();
    hideRadialMenu();
    closePanel();
  }

  function wakeFromScreensaver() {
    state.lastInputAt = performance.now();
    if (state.screensaver) {
      state.screensaver = false;
      document.body.classList.remove('screensaver');
    }
  }

  function markUserInteraction() {
    wakeFromScreensaver();
    if (!state.userInteracted) {
      state.userInteracted = true;
      if (state.soundStored) setSound(true, false);
    }
  }

  // ---- Algorithm Busters API (C13: B01-B10) ----
  function resetBusters() {
    state.feeds = clone(RAW.feed_data);
    state.demoOffline = false;
    state.activeBuster = null;
    state.derpy.postTrips = 0;
    refreshAllObjects();
  }

  function applyBuster(id) {
    resetBusters();
    state.activeBuster = id;
    if (id === 'B01') {
      state.feeds['feed:activity'] = { items: [], last_seen: '2026-12-21T22:15Z', as_of: '2026-12-22T03:50Z', synthetic: false };
      refreshAllObjects();
      pickNextActivity(performance.now());
    } else if (id === 'B02') {
      const homes = ['hearth', 'kite', 'lantern', 'orchard', 'workshop'];
      const items = Array.from({ length: 400 }, (_, i) => ({
        at: '2026-12-22T03:' + String(i % 60).padStart(2, '0') + 'Z',
        kind: 'event',
        ref: 'ev:' + i,
        title: 'Burst event #' + i,
        home: homes[i % homes.length],
      }));
      state.feeds['feed:activity'] = { items, burst: true, total_events: 400, as_of: '2026-12-22T03:59Z', synthetic: true };
      refreshAllObjects();
    } else if (id === 'B03') {
      const longTitle = '🚀🔥 مرحبا بالعالم تجربة نص طويل جداً من اليمين إلى اليسار ' + 'long-pr-title-with-emoji-🎉-and-details-'.repeat(7);
      state.feeds['feed:prs'] = {
        items: [{ number: 999, title: longTitle.slice(0, 310), state: 'open', updated_at: '2026-12-22T03:55Z' }],
        as_of: '2026-12-22T03:55Z',
        synthetic: true,
      };
      refreshAllObjects();
      const slot = $('#obj-mailslot');
      if (slot) showObjectHoverForEl(slot, OBJECTS.find(o => o.id === 'mailslot'));
    } else if (id === 'B04') {
      state.feeds['feed:prs'] = {
        items: Array.from({ length: 80 }, (_, i) => ({ number: 900 + i, title: 'Open PR #' + (900 + i), state: 'open', updated_at: '2026-12-22T03:50Z' })),
        as_of: '2026-12-22T03:50Z',
        synthetic: true,
      };
      state.derpy.postTrips = 0;
      refreshAllObjects();
      // Trigger multiple ticks to confirm Derpy never makes 80 trips
      for (let i = 0; i < 6; i++) pickNextActivity(performance.now() + i * 100);
    } else if (id === 'B05') {
      state.feeds['feed:ci'] = { status: 'green', stale: true, as_of: '2026-12-19T02:00Z', runs: [], synthetic: true };
      refreshAllObjects();
    } else if (id === 'B06') {
      state.feeds['feed:threads'] = {
        states: [{ state: 'waiting', count: 9 }, { state: 'working', count: 0 }, { state: 'done', count: 0 }],
        sparkline: [{ hour: '00h', replies: 1 }, { hour: '12h', replies: 1 }],
        list: [{ title: 'All threads waiting on Will', state: 'waiting', at: '03:50Z' }],
        all_waiting: true,
        as_of: '2026-12-22T03:50Z',
        synthetic: true,
      };
      state.feeds['feed:mail'] = { items: [{ id: 'ask-will', title: 'Waiting on our human' }], count: 9, as_of: '2026-12-22T03:50Z', synthetic: true };
      refreshAllObjects();
      pickNextActivity(performance.now());
    } else if (id === 'B07') {
      const m = clone(state.feeds['feed:mistakes']);
      m.jars.unshift({ kind: 'K99', label: '', phylum: 'P9', count: 5 });
      m.total = (m.total || 0) + 5;
      state.feeds['feed:mistakes'] = m;
      refreshAllObjects();
    } else if (id === 'B08') {
      state.feeds['feed:budget'] = { pct_left: 142, raw_pct: 142, held: true, note: 'Out-of-range test value', as_of: '2026-12-22T03:50Z', synthetic: true };
      refreshAllObjects();
      const kEl = $('#obj-kettle');
      if (kEl) showObjectHoverForEl(kEl, OBJECTS.find(o => o.id === 'kettle'));
    } else if (id === 'B09') {
      state.demoOffline = true;
      Object.keys(state.feeds).forEach(k => { state.feeds[k].synthetic = true; });
      refreshAllObjects();
    } else if (id === 'B10') {
      const beforeTicks = state.derpy.tickCount;
      const now = performance.now();
      state.lastFrameAt = now - 6 * 3600 * 1000;
      tick(now);
      return { ticksAdded: state.derpy.tickCount - beforeTicks, activity: state.derpy.activity && state.derpy.activity.id, bubble: $('#derpy-bubble').textContent };
    }
    return { buster: id, ok: true };
  }

  // ---- Wire global controls & keyboard (C06, C07, C10, C11, C14) ----
  function wireEvents() {
    $('#btn-sound').addEventListener('click', () => {
      state.userInteracted = true;
      setSound(!state.soundOn, true);
      if (state.soundOn) playSound('paper_slip');
    });

    $('#btn-motion').addEventListener('click', () => {
      markUserInteraction();
      setReducedMotion(!state.reducedMotion);
    });

    $('#btn-fullscreen').addEventListener('click', () => {
      markUserInteraction();
      if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
        document.documentElement.requestFullscreen().catch(() => {});
      } else if (document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
      }
    });

    $('#btn-panel').addEventListener('click', () => {
      markUserInteraction();
      if ($('#den-panel').hidden) openHouseSummaryPanel();
      else closePanel();
    });

    $('#panel-close').addEventListener('click', () => {
      markUserInteraction();
      closePanel();
    });

    $('#door-return-tab').addEventListener('click', closeDoor);

    document.addEventListener('pointermove', e => {
      wakeFromScreensaver();
      const nx = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
      const ny = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
      applyParallax(nx, ny);
    }, { passive: true });

    document.addEventListener('pointerdown', e => {
      markUserInteraction();
      if (!$('#radial-menu').hidden && !e.target.closest('#radial-menu') && !e.target.closest('.den-object') && !e.target.closest('.den-door')) {
        hideRadialMenu();
      }
    });

    document.addEventListener('keydown', e => {
      markUserInteraction();
      if (e.key === 'Escape') {
        if (!$('#door-overlay').hidden) { closeDoor(); return; }
        if (!$('#radial-menu').hidden) { hideRadialMenu(); return; }
        if (!$('#den-panel').hidden) { closePanel(); return; }
        hideHoverCard();
      }
    });

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        state.hiddenAt = performance.now();
      } else if (state.hiddenAt != null) {
        const away = performance.now() - state.hiddenAt;
        state.hiddenAt = null;
        if (away > 60000) {
          const napAct = ACTIVITIES.find(a => a.id === 'nap') || ACTIVITIES[0];
          state.derpy.walking = false;
          startActivity(napAct, performance.now(), 'woke from a nap');
        }
      }
    });

    window.addEventListener('resize', () => {
      if (state.look === 'diorama') focusRoom(state.activeRoom);
    });
  }

  // ---- Boot ----
  buildTopChrome();
  buildStage();
  wireEvents();
  setSound(false, false); // C06: always off until user interacts
  setReducedMotion(state.reducedMotion);
  applyLook(state.look);
  focusRoom(state.activeRoom);
  pickNextActivity(performance.now());
  if (urlParams.get('buster')) applyBuster(urlParams.get('buster'));
  state.rafId = requestAnimationFrame(tick);

  // Clean inspection & test API
  window.DEN_API = {
    state,
    rows: RAW,
    applyLook,
    focusRoom,
    openDoor,
    closeDoor,
    openObjectPanel,
    closePanel,
    setSound,
    setReducedMotion,
    enterScreensaver,
    wakeFromScreensaver,
    applyBuster,
    resetBusters,
    triggerDoorVisit() {
      const act = ACTIVITIES.find(a => a.id === 'door-visit');
      if (act) startActivity(act, performance.now());
    },
    avgFps() {
      if (!state.fpsSamples.length) return 60;
      return state.fpsSamples.reduce((a, b) => a + b, 0) / state.fpsSamples.length;
    },
  };
})();
