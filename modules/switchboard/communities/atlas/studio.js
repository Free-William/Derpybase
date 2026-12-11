// SPDX-License-Identifier: Apache-2.0
// DERPYBase Village Dispatch & Futures Atlas · Studio ADAPT kit
// Registers in "Start from a source" (ADAPT.source.add) and turns Build into a rows-first workspace (ADAPT.kit).
// Data first, code last: workspaces, panels, tools, rules, views, encodings, bridges, archetypes, and probability trees
// all live in CSV rows compiled into window.COMM_ATLAS by build_atlas.py.
(function () {
  'use strict';
  const A = window.ADAPT, D = window.COMM_ATLAS, CORE = window.COMM_ATLAS_CORE;
  if (!A || !A.source || !A.kit || !D || !CORE) return;

  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));

  const CANON = D.canonical || {};
  const ATLAS = D.atlas || {};
  const HOMES = CANON.homes || [];
  const PROFILES = CANON.profiles || [];
  const ROSTER = CANON.roster || [];
  const COMPANIONS = CANON.companions || [];
  const WORKFLOW = CANON.workflow || [];
  const SELVES = CANON.self || [];
  const ENCODINGS = ATLAS.encodings || [];
  const BRIDGES = ATLAS.bridges || [];
  const VIEWS = (ATLAS.views || []).slice().sort((a, b) => (+a.order || 0) - (+b.order || 0));
  const HOME_ENC = Object.fromEntries(ENCODINGS.filter(e => e.family === 'home').map(e => [e.key, e]));
  const GAPS_BY_HOME = Object.fromEntries((D.checks && D.checks.honest_gaps || []).map(g => [g.home, g]));

  // Geometric emblems (double-encoding alongside deutan-safe colour)
  const EMBLEMS = {
    flame: '<path d="M12 3c2 3.2 5 5.6 5 9.2a5 5 0 0 1-10 0c0-2.1 1.1-3.9 2.3-5.2-.1 1.4.6 2.3 1.4 2.5C11.4 7.7 11.4 5.4 12 3z" fill="currentColor"/>',
    kite: '<path d="M12 3l7 6-7 12-7-12 7-6z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 3v18M5 9h14" stroke="currentColor" stroke-width="1.4"/>',
    lantern: '<rect x="7" y="6" width="10" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9 6V4h6v2M9 18v2h6v-2M12 9v6" stroke="currentColor" stroke-width="1.8"/>',
    sprout: '<path d="M12 20V10M12 12c0-4 3-7 7-7 0 4-3 7-7 7zM12 14c0-3.5-2.5-6-6-6 0 3.5 2.5 6 6 6z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/>',
    anvil: '<path d="M4 8h16v3c0 2-2 3.5-4.5 4H17l1.5 4h-13L7 15h1.5C6 14.5 4 13 4 11V8z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/>',
    knot: '<circle cx="9" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="15" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="2"/>',
    ring: '<circle cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="2.6" fill="currentColor"/>'
  };

  function emblemSvg(shape, size) {
    const s = size || 16;
    return `<svg viewBox="0 0 24 24" width="${s}" height="${s}" aria-hidden="true">${EMBLEMS[shape] || EMBLEMS.ring}</svg>`;
  }

  function isDarkLook() {
    const lk = (document.documentElement.dataset.feelLook || document.body.dataset.feelLook || '').toLowerCase();
    return /dark|night|terminal|slate/.test(lk);
  }

  function homeColor(hid) {
    const e = HOME_ENC[hid];
    if (!e) return '#64748b';
    return isDarkLook() ? e.dark : e.light;
  }

  // ---- Mutable UI session state (never mutates sealed CSV originals!) ----
  const MUTE_KEY = 'derpy-va-mute';
  const ST = {
    lens: 'constellation',
    profile: 'big',
    tier: 'all',
    treeTrack: 'community', // 'community' | 'build'
    selectedHome: null,     // null = all 7 homes
    selectedItem: null,     // {type: 'home'|'agent'|'companion'|'cell'|'forecast', id, extra}
    focusGaps: false,
    query: '',
    xrayTable: 'homes',
    lastCue: { cue: 'ready', text: 'Village Atlas ready · 7 homes loaded from rows' },
    muted: (() => { try { return localStorage.getItem(MUTE_KEY) === '1'; } catch (e) { return false; } })(),
    // Simulated outcome overrides per track (never alter sealed rows)
    simOutcomes: { community: {}, build: {} },
    // Optional tamper test flag (only in UI preview)
    tamperDemo: { community: false, build: false },
    // Session-appended draft rows (kept separate from sealed originals)
    sessionForecasts: { community: [], build: [] },
    sessionTrials: { community: [], build: [] },
    sessionReuses: { community: [], build: [] },
    composerOpen: false
  };

  // Tactile audio + captioned feedback wired into Studio's window.FEEL with remembered mute
  const CUE_WORDS = {
    tap: 'selected',
    morph: 'lens switched',
    snap: 'focused',
    unsnap: 'focus cleared',
    wave: 'filter applied',
    done: 'seal verified',
    refuse: 'blocked / mismatch',
    toggle: 'toggled'
  };
  function cue(name, detail, el) {
    ST.lastCue = { cue: name, text: detail || CUE_WORDS[name] || name };
    if (!ST.muted) {
      try { window.FEEL && FEEL.play && FEEL.play(name, el ? { el } : undefined); } catch (e) {}
    }
    const bar = els.canvas && els.canvas.querySelector('.va-cue-text');
    const pill = els.canvas && els.canvas.querySelector('.va-cue-pill');
    if (bar) bar.textContent = ST.lastCue.text;
    if (pill) pill.textContent = (ST.muted ? '🔇 ' : '♪ ') + (CUE_WORDS[name] || name);
    try { A.say && detail && A.say(detail); } catch (e) {}
  }

  // ---- Build kit rows purely from CSV tables ----
  const KIT_ROWS = {
    kit: 'village-atlas',
    workspaces: (ATLAS.workspaces || []).map(r => Object.assign({}, r)),
    panels: (ATLAS.panels || []).map(r => Object.assign({}, r)),
    tools: (ATLAS.tools || []).map(r => Object.assign({}, r)),
    rules: (ATLAS.rules || []).map(r => Object.assign({}, r))
  };

  const els = { canvas: null, rail: null, inspector: null, futures: null, xray: null };

  // ---- Track helpers ----
  function trackData(track) {
    const t = track || ST.treeTrack;
    const baseForecasts = (t === 'build' ? ATLAS.build_forecasts : ATLAS.community_forecasts) || [];
    const baseTrials = (t === 'build' ? ATLAS.build_trials : ATLAS.community_trials) || [];
    const baseReuses = (t === 'build' ? ATLAS.build_reuses : ATLAS.community_reuses) || [];
    const sealInfo = (D.seals && D.seals[t]) || {};
    const rawCsv = ST.tamperDemo[t]
      ? (sealInfo.raw_csv || '').replace(/0\.50|0\.55/, '0.99')
      : (sealInfo.raw_csv || '');
    const liveHash = CORE.sha256(rawCsv);
    const sealedOk = !!sealInfo.sha256_sealed && liveHash === sealInfo.sha256_sealed;
    const forecasts = baseForecasts.concat(ST.sessionForecasts[t]);
    const trials = baseTrials.concat(ST.sessionTrials[t]);
    const reuses = baseReuses.concat(ST.sessionReuses[t]);
    const scored = CORE.scoreTree(forecasts, trials, ST.simOutcomes[t]);
    return { t, forecasts, trials, reuses, sealInfo, liveHash, sealedOk, scored };
  }

  function filteredRoster(homeId) {
    const q = ST.query.trim().toLowerCase();
    const out = [];
    ROSTER.forEach(r => {
      if (homeId && r.community !== homeId) return;
      if (ST.tier === 'local' && r.kind !== 'resident') return;
      if (ST.tier === 'free-agent' && r.kind !== 'free-agent') return;
      if (ST.tier === 'companion') return;
      if (ST.tier === 'ship' && r.lane !== 'ship') return;
      if (ST.tier === 'to-install' && r.status !== 'to-install') return;
      if (q && !(r.name + ' ' + r.behind + ' ' + r.role + ' ' + r.community + ' ' + r.stage).toLowerCase().includes(q)) return;
      out.push(Object.assign({ _type: 'agent' }, r));
    });
    if (ST.tier === 'all' || ST.tier === 'companion') {
      COMPANIONS.forEach(c => {
        if (homeId && c.community !== homeId) return;
        if (q && !(c.name + ' ' + c.creature + ' ' + c.what + ' ' + c.community).toLowerCase().includes(q)) return;
        out.push(Object.assign({ _type: 'companion', kind: 'companion', behind: c.creature, role: c.what, status: c.module || 'companion', lane: 'ship' }, c));
      });
    }
    return out;
  }

  // ---- Render: Left Rail (Seven Homes & Search) ----
  function paintRail() {
    if (!els.rail) return;
    const sim = CORE.simulateProfile(CANON, ST.profile);
    const simByHome = Object.fromEntries(sim.map(x => [x.home, x]));
    const q = ST.query.trim().toLowerCase();
    const bus = (ATLAS.bus_activity || []).slice(0, 4);

    const cards = HOMES.map(h => {
      const gap = GAPS_BY_HOME[h.home] || { member_count: 0, self_count: 0, gaps: [] };
      const s = simByHome[h.home];
      const enc = HOME_ENC[h.home] || { shape: 'ring' };
      const col = homeColor(h.home);
      const compCount = COMPANIONS.filter(c => c.community === h.home).length;
      const matches = !q || (h.home + ' ' + h.home_name + ' ' + h.question).toLowerCase().includes(q)
        || filteredRoster(h.home).length > 0;
      if (!matches) return '';
      const active = ST.selectedHome === h.home;
      const pillHtml = [];
      if (gap.member_count === 0) pillHtml.push('<span class="va-pill empty">0 members · 0 Self</span>');
      else pillHtml.push(`<span class="va-pill">${gap.member_count} agents · ${compCount} comp</span>`);
      if (s.mode === 'native-seen') pillHtml.push('<span class="va-pill ok">native receipt</span>');
      else if (s.mode === 'candidate') pillHtml.push('<span class="va-pill warn">candidate only</span>');
      else if (s.mode === 'open-self') pillHtml.push('<span class="va-pill warn">open · small-cpu</span>');
      else if (s.mode === 'cloud-interpreted') pillHtml.push('<span class="va-pill gap">cloud interprets</span>');
      else pillHtml.push('<span class="va-pill gap">Hearth interprets</span>');

      return `<button type="button" class="va-home-card${gap.gaps.length ? ' is-gap' : ''}" style="--va-home:${esc(col)}" data-vahome="${esc(h.home)}" aria-pressed="${active}">
        <span class="va-emblem">${emblemSvg(enc.shape, 18)}</span>
        <span>
          <div class="va-home-name">${esc(h.home_name)} <span style="font-weight:400;opacity:.75">(${esc(h.home)})</span></div>
          <div class="va-home-sub">${esc(h.question)}</div>
          <div class="va-badge-row">${pillHtml.join('')}</div>
        </span>
      </button>`;
    }).join('');

    const qInput = els.rail.querySelector('#va-search');
    const keepFocus = document.activeElement === qInput;
    const caret = qInput ? qInput.selectionStart : null;

    els.rail.innerHTML = `<div class="va-root va-rail">
      <input type="search" id="va-search" class="va-search" placeholder="Search 7 homes, 80 agents & companions…" aria-label="Search homes and agents" value="${esc(ST.query)}">
      <div style="display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:var(--ink2,#475569)">
        <span>Profile: <b>${esc(ST.profile)}</b></span>
        ${ST.selectedHome ? '<button type="button" class="va-btn-sm" data-vareset>All 7 homes</button>' : '<span>Click a home to focus</span>'}
      </div>
      <div class="va-home-list" role="group" aria-label="Seven homes">${cards || '<p style="font-size:12px">No home or agent matches your search.</p>'}</div>
      <div class="va-bus-mini">
        <h4>Switchboard snapshot (${esc((D.snapshot_at || '').slice(0, 16))}Z)</h4>
        ${bus.map(b => `<div class="va-bus-item"><b>${esc(b.who)}</b> <span class="va-pill">${esc(b.home)}</span><br>${esc(b.summary)}</div>`).join('')}
      </div>
    </div>`;

    if (keepFocus) {
      const ni = els.rail.querySelector('#va-search');
      if (ni) { ni.focus(); if (caret != null) ni.setSelectionRange(caret, caret); }
    }
  }

  // ---- Render: Main Canvas (4 lenses) ----
  function renderConstellation() {
    const sim = CORE.simulateProfile(CANON, ST.profile);
    const simByHome = Object.fromEntries(sim.map(x => [x.home, x]));
    const td = trackData(ST.treeTrack);

    // Dynamic bridges: static bridges.csv + active profile interpreting bridges when profile !== 'big'
    const dynBridges = BRIDGES.slice();
    sim.forEach(s => {
      if (s.mode === 'hearth-interpreted' && s.home !== 'hearth' && !dynBridges.some(b => b.from_home === 'hearth' && b.to_home === s.home && b.kind === 'interprets')) {
        dynBridges.push({
          bridge_id: 'BR-SIM-' + s.home,
          from_home: 'hearth',
          to_home: s.home,
          kind: 'interprets',
          label: `On ${ST.profile}: ${s.speaker_label}`
        });
      }
    });

    const bridgeSvg = dynBridges.map(b => {
      const a = HOME_ENC[b.from_home], c = HOME_ENC[b.to_home];
      if (!a || !c) return '';
      const x1 = +a.cx, y1 = +a.cy, x2 = +c.cx, y2 = +c.cy;
      const mx = (x1 + x2) / 2 + (y1 - y2) * 0.12;
      const my = (y1 + y2) / 2 + (x2 - x1) * 0.12;
      const touchesSel = !ST.selectedHome || b.from_home === ST.selectedHome || b.to_home === ST.selectedHome;
      const gapMatch = !ST.focusGaps || b.kind === 'interprets' || b.to_home === 'mend' || b.to_home === 'green';
      const cls = `va-bridge kind-${esc(b.kind)}${(!touchesSel || !gapMatch) ? ' dim' : ST.selectedHome ? ' lit' : ''}`;
      const col = b.kind === 'interprets' ? homeColor('hearth') : b.kind === 'provenance' ? homeColor('mend') : '#64748b';
      return `<path class="${cls}" d="M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}" stroke="${esc(col)}" marker-end="url(#va-arrow)"><title>${esc(b.label)}</title></path>`;
    }).join('');

    const nodesSvg = HOMES.map(h => {
      const enc = HOME_ENC[h.home] || { cx: 480, cy: 280, shape: 'ring' };
      const cx = +enc.cx, cy = +enc.cy;
      const col = homeColor(h.home);
      const gap = GAPS_BY_HOME[h.home] || { member_count: 0, self_count: 0, gaps: [] };
      const s = simByHome[h.home];
      const members = filteredRoster(h.home);
      const fCount = td.forecasts.filter(f => !f.home_scope || f.home_scope === 'all' || f.home_scope.split('|').includes(h.home)).length;
      const isSelected = ST.selectedHome === h.home;
      const dim = (ST.selectedHome && !isSelected) || (ST.focusGaps && !s.has_gap);
      const r = h.home === 'green' ? 50 : 46;
      const dash = gap.member_count === 0 ? 'stroke-dasharray="5 4"' : (s.mode !== 'native-seen' ? 'stroke-dasharray="8 3"' : '');

      // Orbiting glyphs around each home (shape-encoded: circle=resident, diamond=free-agent, hex=companion)
      const shownMembers = members.slice(0, 14);
      const orbitR = r + 17;
      const orbitSvg = shownMembers.map((m, idx) => {
        const ang = (-Math.PI / 2) + (idx / Math.max(1, shownMembers.length)) * Math.PI * 2;
        const ox = (cx + Math.cos(ang) * orbitR).toFixed(1);
        const oy = (cy + Math.sin(ang) * orbitR).toFixed(1);
        const dataAttr = m._type === 'companion' ? `data-vacomp="${esc(m.id)}"` : `data-vaagent="${esc(m.id)}"`;
        let shapeEl;
        if (m.kind === 'free-agent') {
          shapeEl = `<polygon points="${ox},${+oy - 5.2} ${+ox + 5.2},${oy} ${ox},${+oy + 5.2} ${+ox - 5.2},${oy}" fill="#6d28d9" stroke="#fff" stroke-width="1"/>`;
        } else if (m.kind === 'companion') {
          shapeEl = `<rect x="${+ox - 4.2}" y="${+oy - 4.2}" width="8.4" height="8.4" rx="1.8" fill="#0369a1" stroke="#fff" stroke-width="1"/>`;
        } else {
          shapeEl = `<circle cx="${ox}" cy="${oy}" r="4.4" fill="${esc(col)}" stroke="#fff" stroke-width="1"/>`;
        }
        return `<g class="va-orbit-dot" ${dataAttr} data-vahome-ref="${esc(h.home)}" role="button" tabindex="0" aria-label="${esc(m.name)} (${esc(m.kind)})"><title>${esc(m.name)} · ${esc(m.behind)} · ${esc(m.role)}</title>${shapeEl}</g>`;
      }).join('');

      const shortModel = (s.model || '').replace('gemma4:31b-it-q8_0', 'gemma4:31b').replace('deepseek-r1:70b', 'r1:70b').replace('not recorded', 'tag unrecorded');
      const stateTag = gap.member_count === 0 ? '0 mem · Hearth interp.'
        : s.mode === 'native-seen' ? `native · ${shortModel || 'seen'}`
        : s.mode === 'candidate' ? `candidate · ${shortModel}`
        : s.mode === 'open-self' ? 'open · Hettie 4B cand.'
        : s.mode === 'cloud-interpreted' ? '1-cloud interprets'
        : 'Hearth interprets';

      return `<g class="va-node-g${isSelected ? ' selected' : ''}${dim ? ' dim' : ''}" data-vahome="${esc(h.home)}" role="button" tabindex="0" aria-label="${esc(h.home_name)} (${esc(h.home)}): ${esc(stateTag)}">
        <circle class="va-ring-bg" cx="${cx}" cy="${cy}" r="${r}" fill="var(--panel,#ffffff)" stroke="${esc(col)}" stroke-width="3.2" ${dash}/>
        <g transform="translate(${cx - 11},${cy - 28})" style="color:${esc(col)}">${emblemSvg(enc.shape, 22)}</g>
        <text x="${cx}" y="${cy + 10}" text-anchor="middle" font-size="14.5" font-weight="700" fill="var(--ink,#0f172a)">${esc(h.home_name)}</text>
        <text x="${cx}" y="${cy + 27}" text-anchor="middle" font-size="12" fill="var(--ink2,#475569)">${gap.member_count}m · ${fCount}f</text>
        <rect x="${cx - 90}" y="${cy + r + 21}" width="180" height="23" rx="11" fill="var(--panel,#ffffff)" stroke="${esc(col)}" stroke-width="1.3" ${dash}/>
        <text x="${cx}" y="${cy + r + 36}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink,#0f172a)">${esc(stateTag)}</text>
      </g>${orbitSvg}`;
    }).join('');

    return `<div class="va-const-wrap">
      <svg class="va-const-svg" viewBox="0 0 960 580" role="img" aria-label="Seven-home village constellation map">
        <defs>
          <marker id="va-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M0 1 L10 5 L0 9 z" fill="#64748b"/>
          </marker>
        </defs>
        ${bridgeSvg}
        ${nodesSvg}
      </svg>
      <div class="va-const-legend">
        <div class="va-leg-group">
          <span class="va-leg-item"><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="#0f766e"/></svg> Resident</span>
          <span class="va-leg-item"><svg width="12" height="12"><polygon points="6,1 11,6 6,11 1,6" fill="#6d28d9"/></svg> Free agent</span>
          <span class="va-leg-item"><svg width="12" height="12"><rect x="2" y="2" width="8" height="8" rx="1.5" fill="#0369a1"/></svg> Companion</span>
          <span class="va-leg-item"><span style="display:inline-block;width:18px;border-top:2.5px dashed #9a3412"></span> Hearth interprets</span>
          <span class="va-leg-item"><span style="display:inline-block;width:18px;border-top:2px dotted #0f766e"></span> Provenance link</span>
        </div>
        <div>Profile simulated: <b>${esc(ST.profile)}</b> · Click any home or orbiting glyph to inspect</div>
      </div>
    </div>`;
  }

  function renderMatrix() {
    const cols = PROFILES;
    const sims = Object.fromEntries(cols.map(p => [p.profile, Object.fromEntries(CORE.simulateProfile(CANON, p.profile).map(r => [r.home, r]))]));
    const rowsHtml = HOMES.filter(h => !ST.selectedHome || h.home === ST.selectedHome).map(h => {
      const col = homeColor(h.home);
      const enc = HOME_ENC[h.home] || { shape: 'ring' };
      const gap = GAPS_BY_HOME[h.home] || { member_count: 0, self_count: 0 };
      const cells = cols.map(p => {
        const s = sims[p.profile][h.home];
        const isSel = ST.selectedItem && ST.selectedItem.type === 'cell' && ST.selectedItem.id === `${h.home}@${p.profile}`;
        const pillCls = s.mode === 'native-seen' ? 'ok' : (s.mode === 'candidate' || s.mode === 'open-self') ? 'warn' : 'gap';
        const badge = s.mode === 'native-seen' ? 'native-seen'
          : s.mode === 'candidate' ? 'candidate'
          : s.mode === 'open-self' ? 'open (own home)'
          : s.mode === 'cloud-interpreted' ? 'one-cloud interprets'
          : 'Hearth interprets';
        return `<td class="${p.profile === ST.profile ? 'active-col' : ''}">
          <button type="button" class="va-cell-btn" data-vacell="${esc(h.home)}@${esc(p.profile)}" aria-pressed="${!!isSel}">
            <span class="va-pill ${pillCls}">${esc(badge)}</span>
            <span style="font-size:11.5px;font-weight:600">${esc(s.model || s.speaker_label)}</span>
            ${s.note ? `<span style="font-size:10.5px;color:var(--ink2,#475569)">${esc(s.note)}</span>` : ''}
          </button>
        </td>`;
      }).join('');
      return `<tr>
        <th scope="row" style="border-left:5px solid ${esc(col)}">
          <div style="display:flex;align-items:center;gap:6px">
            <span class="va-emblem" style="--va-home:${esc(col)}">${emblemSvg(enc.shape, 16)}</span>
            <div>
              <div>${esc(h.home_name)} <small style="opacity:.7">(${esc(h.home)})</small></div>
              ${gap.member_count === 0 ? '<span class="va-pill empty">0 members · 0 Self</span>' : `<small style="color:var(--ink2,#475569)">${gap.member_count} members</small>`}
            </div>
          </div>
        </th>${cells}
      </tr>`;
    }).join('');

    return `<div class="va-matrix-wrap">
      <table class="va-matrix" aria-label="Seven homes by four hardware profiles voice coverage matrix">
        <thead>
          <tr>
            <th>Home</th>
            ${cols.map(p => `<th class="${p.profile === ST.profile ? 'active-col' : ''}">
              <div>${esc(p.profile)} ${p.profile === ST.profile ? '<span class="va-pill">active</span>' : ''}</div>
              <div style="font-weight:400;font-size:11px;color:var(--ink2,#475569)">${esc(p.example)} · ${esc(p.ram_gb)} GB RAM</div>
            </th>`).join('')}
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>`;
  }

  function renderRoster() {
    const activeHomes = ST.selectedHome ? HOMES.filter(h => h.home === ST.selectedHome) : HOMES;
    return activeHomes.map(h => {
      const col = homeColor(h.home);
      const enc = HOME_ENC[h.home] || { shape: 'ring' };
      const items = filteredRoster(h.home);
      const steps = WORKFLOW.filter(w => w.community === h.home).sort((a, b) => (+a.step || 0) - (+b.step || 0));
      const gap = GAPS_BY_HOME[h.home] || { member_count: 0 };

      const wfHtml = steps.length ? `<div class="va-workflow-strip">${steps.map(w => `<div class="va-wf-step">
        <div><b>${esc(w.step)}. ${esc(w.stage)}</b></div>
        <div>${esc(w.what)}</div>
        <div style="font-size:11px;margin-top:3px;color:var(--ink2,#475569)">Check: ${esc(w.check)}</div>
        <div class="va-bad">Known bad: ${esc(w.known_bad)}</div>
      </div>`).join('')}</div>` : '';

      const emptyBanner = gap.member_count === 0
        ? `<div class="va-box" style="border-style:dashed;border-color:${esc(col)};margin-bottom:8px"><b>Honest gap:</b> ${esc(h.home_name)} (${esc(h.home)}) has a charter question (<em>"${esc(h.question)}"</em>) but <b>0 roster members and 0 Self rows</b>. Wren (phi4:14b) and Knotwise currently sit in Lantern; Hearth interprets for ${esc(h.home_name)} with attribution per <code>interpreting.csv</code>.</div>`
        : '';

      const cards = items.map(m => {
        const isSel = ST.selectedItem && ST.selectedItem.id === m.id && ST.selectedItem.type === m._type;
        const dataAttr = m._type === 'companion' ? `data-vacomp="${esc(m.id)}"` : `data-vaagent="${esc(m.id)}"`;
        return `<button type="button" class="va-agent-card" style="--va-home:${esc(col)}" ${dataAttr} data-vahome-ref="${esc(h.home)}" aria-pressed="${!!isSel}">
          <div style="display:flex;justify-content:space-between;gap:6px;align-items:baseline">
            <b>${esc(m.name)}</b>
            <span class="va-pill">${esc(m.kind)}</span>
          </div>
          <div style="font-size:11.5px;color:var(--ink2,#475569)"><code>${esc(m.behind)}</code>${m.stage ? ' · ' + esc(m.stage) : ''}</div>
          <div style="font-size:12px">${esc(m.role)}</div>
          <div class="va-badge-row">
            <span class="va-pill${m.status === 'to-install' ? ' warn' : ' ok'}">${esc(m.status)}</span>
            ${m.lane ? `<span class="va-pill">${esc(m.lane)}</span>` : ''}
          </div>
        </button>`;
      }).join('');

      return `<section style="margin-bottom:16px">
        <h3 style="display:flex;align-items:center;gap:7px;margin:0 0 8px;font-size:14.5px">
          <span class="va-emblem" style="--va-home:${esc(col)}">${emblemSvg(enc.shape, 18)}</span>
          ${esc(h.home_name)} <small style="font-weight:400;color:var(--ink2,#475569)">— ${esc(h.question)}</small>
        </h3>
        ${wfHtml}${emptyBanner}
        ${cards ? `<div class="va-roster-grid">${cards}</div>` : (gap.member_count > 0 ? '<p style="font-size:12px;color:var(--ink2,#475569)">No members match the active filter/search.</p>' : '')}
      </section>`;
    }).join('');
  }

  function renderTree() {
    const td = trackData(ST.treeTrack);
    const sum = td.scored.summary;
    const trackLabel = ST.treeTrack === 'build'
      ? 'This Build’s Own Sealed Process Forecasts (build_forecasts.csv)'
      : 'Team Communities & Voices Futures (community_forecasts.csv)';

    const composerHtml = ST.composerOpen ? `<div class="va-box" style="margin-bottom:10px;border-color:var(--acc,#0284c7)">
      <h4>Append linked row (keeps sealed originals untouched)</h4>
      <form id="va-compose-form">
        <div class="va-form-row">
          <select name="rec_kind" aria-label="Record kind">
            <option value="trial">Trial (record observation)</option>
            <option value="reuse">Hindsight Reuse (second question)</option>
          </select>
          <select name="forecast_id" aria-label="Target forecast">
            ${td.forecasts.map(f => `<option value="${esc(f.forecast_id)}">${esc(f.forecast_id)} (${esc(f.group_id)})</option>`).join('')}
          </select>
          <select name="outcome_code" aria-label="Outcome">
            <option value="unknown">unknown (leave unscored)</option>
            <option value="happened">happened (realized)</option>
            <option value="missed">missed (keep denominator)</option>
          </select>
        </div>
        <div class="va-form-row">
          <input type="text" name="text" required placeholder="Actual observation or hindsight reuse question…" aria-label="Observation or reuse question">
          <input type="text" name="evidence" placeholder="Evidence / witness (e.g. Playwright run, bus/412)" aria-label="Evidence link">
        </div>
        <div style="display:flex;gap:6px">
          <button type="submit" class="va-btn-sm primary">Append row</button>
          <button type="button" class="va-btn-sm" data-vacompose-toggle>Cancel</button>
        </div>
      </form>
    </div>` : '';

    const groupsHtml = td.scored.groups.map(g => {
      const trialsFor = fid => td.trials.filter(tr => tr.forecast_id === fid);
      const reusesFor = fid => {
        const tids = new Set(trialsFor(fid).map(tr => tr.trial_id));
        return td.reuses.filter(ru => tids.has(ru.source_trial));
      };
      const statusBadge = g.unreachable
        ? '<span class="va-pill warn">unreachable (parent did not occur · not scored as miss)</span>'
        : g.winner
          ? `<span class="va-pill ${g.winner_source === 'simulated' ? 'sim' : 'ok'}">${esc(g.winner_source)}: ${esc(g.winner)} · SSE ${g.sse.toFixed(3)} (uniform ${g.uniform_sse.toFixed(3)})</span>`
          : '<span class="va-pill">outcome unknown (left unscored)</span>';

      const cards = g.rows.map(f => {
        const pPct = Math.round((+f.probability || 0) * 100);
        const isWin = g.winner === f.forecast_id;
        const isFalse = !!g.winner && !isWin;
        const isSel = ST.selectedItem && ST.selectedItem.type === 'forecast' && ST.selectedItem.id === f.forecast_id;
        const fTrials = trialsFor(f.forecast_id);
        const fReuses = reusesFor(f.forecast_id);
        return `<div class="va-fnode${isWin ? ' is-true' : ''}${isFalse ? ' is-false' : ''}${isSel ? ' selected' : ''}" data-vafnode="${esc(f.forecast_id)}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
            <b>${esc(f.forecast_id)}</b>
            <span class="va-pill">${esc(f.branch_kind)} · <b>${pPct}%</b></span>
          </div>
          <div class="va-prob-bar" aria-hidden="true"><div class="va-prob-fill" style="width:${pPct}%"></div></div>
          <div>${esc(f.exact_guess)}</div>
          <div style="font-size:11px;color:var(--ink2,#475569)">Method: ${esc(f.method)} · Disconfirms if: ${esc(f.disconfirming_observation)}</div>
          <div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:auto;padding-top:4px">
            <button type="button" class="va-btn-sm" data-vasim="${esc(g.group_id)}::${esc(f.forecast_id)}" ${g.unreachable ? 'disabled' : ''}>${isWin ? 'Clear sim' : 'Sim happened'}</button>
            <button type="button" class="va-btn-sm" data-vafinspect="${esc(f.forecast_id)}">Inspect</button>
            ${fTrials.length ? `<span class="va-pill ok">${fTrials.length} trial${fTrials.length > 1 ? 's' : ''}</span>` : ''}
            ${fReuses.length ? `<span class="va-pill coach">${fReuses.length} reuse${fReuses.length > 1 ? 's' : ''}</span>` : ''}
          </div>
        </div>`;
      }).join('');

      return `<div class="va-tgroup depth-${g.depth}${g.unreachable ? ' unreachable' : ''}" data-vagroup="${esc(g.group_id)}">
        <div class="va-tgroup-h">
          <div>
            <b>${esc(g.group_id)}</b>
            <span class="va-pill">depth ${g.depth}</span>
            <span class="va-pill">parent: ${esc(g.parent_id)}</span>
            <span class="va-pill">horizon: ${esc(g.horizon)}</span>
            <span class="va-pill ${g.prob_valid ? 'ok' : 'empty'}">Σp = ${g.prob_sum.toFixed(2)}</span>
          </div>
          <div style="display:flex;align-items:center;gap:6px">
            ${statusBadge}
            ${g.winner_source === 'simulated' ? `<button type="button" class="va-btn-sm" data-vasim="${esc(g.group_id)}::unknown">Mark unknown</button>` : ''}
          </div>
        </div>
        <div class="va-fnode-list">${cards}</div>
      </div>`;
    }).join('');

    return `<div class="va-tree-header">
      <div>
        <div style="font-weight:700;font-size:13.5px">${esc(trackLabel)}</div>
        <div class="va-seal-box" style="margin-top:4px">
          <span class="va-pill ${td.sealedOk ? 'ok' : 'empty'}">${td.sealedOk ? '🔒 SHA-256 SEAL VERIFIED' : '⚠ SEAL MISMATCH (tamper caught!)'}</span>
          <span class="va-hash" title="Live pure-JS SHA-256 of embedded CSV bytes">${esc(td.liveHash.slice(0, 16))}…</span>
          <span class="va-pill">Scored: ${sum.scored_groups}/${sum.total_groups} · Unknown: ${sum.unknown_groups}${sum.unreachable_groups ? ' · Unreachable: ' + sum.unreachable_groups : ''}</span>
          ${sum.mean_sse != null ? `<span class="va-pill sim">Mean SSE: ${sum.mean_sse.toFixed(3)} vs uniform ${sum.mean_uniform_sse.toFixed(3)}</span>` : ''}
        </div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:6px">
        <button type="button" class="va-btn-sm" data-vatrack="${ST.treeTrack === 'community' ? 'build' : 'community'}">Switch to ${ST.treeTrack === 'community' ? 'Build Process Tree' : 'Communities Tree'}</button>
        <button type="button" class="va-btn-sm" data-vatamper>${ST.tamperDemo[ST.treeTrack] ? 'Restore sealed bytes' : 'Test tamper catch'}</button>
        <button type="button" class="va-btn-sm primary" data-vacompose-toggle>+ Trial / Reuse</button>
      </div>
    </div>${composerHtml}<div class="va-tree-groups">${groupsHtml}</div>`;
  }

  function paintCanvas() {
    if (!els.canvas) return;
    const tabs = VIEWS.map(v => `<button type="button" role="tab" class="va-tab" data-valens="${esc(v.view)}" aria-selected="${ST.lens === v.view}" title="${esc(v.summary)}">
      <span aria-hidden="true">${esc(v.icon)}</span> ${esc(v.title)} <span class="va-kbd">${esc(v.shortcut)}</span>
    </button>`).join('');

    let bodyHtml = '';
    if (ST.lens === 'constellation') bodyHtml = renderConstellation();
    else if (ST.lens === 'matrix') bodyHtml = renderMatrix();
    else if (ST.lens === 'roster') bodyHtml = renderRoster();
    else bodyHtml = renderTree();

    els.canvas.innerHTML = `<div class="va-root">
      <div class="va-topbar">
        <div class="va-lens-tabs" role="tablist" aria-label="Atlas lenses">${tabs}</div>
        <div class="va-status-bar" role="status" aria-live="polite">
          <span class="va-cue-pill">${ST.muted ? '🔇' : '♪'} ${esc(CUE_WORDS[ST.lastCue.cue] || ST.lastCue.cue)}</span>
          <span class="va-cue-text">${esc(ST.lastCue.text)}</span>
          <button type="button" class="va-mute-btn" data-vamute aria-pressed="${ST.muted}" title="Toggle sound effects (captions stay visible)">${ST.muted ? 'Muted' : 'Sound on'}</button>
        </div>
      </div>
      <div class="va-stage">${bodyHtml}</div>
    </div>`;
  }

  // ---- Render: Dock 1 — Inspector (Grounded Dossier & C15 Packet Preview) ----
  function paintInspector() {
    if (!els.inspector) return;
    const item = ST.selectedItem;
    const hid = ST.selectedHome || (item && item.home) || 'mend';
    const pkt = CORE.buildGroundedPacket(D, hid, ST.profile);

    let focusCard = '';
    if (item && item.type === 'agent') {
      const a = ROSTER.find(r => r.id === item.id);
      if (a) {
        focusCard = `<div class="va-box" style="border-left:4px solid ${esc(homeColor(a.community))}">
          <h4>${esc(a.name)} <span class="va-pill">${esc(a.kind)}</span></h4>
          <div><b>Model:</b> <code>${esc(a.behind)}</code> (${esc(a.maker)} · ${esc(a.family)})</div>
          <div><b>Stage:</b> ${esc(a.stage)} · <b>Lane:</b> ${esc(a.lane)} · <b>Status:</b> ${esc(a.status)}</div>
          <p style="margin:6px 0"><b>Role:</b> ${esc(a.role)}</p>
          <p style="margin:6px 0;color:var(--ink2,#475569)"><b>Why:</b> ${esc(a.why)}</p>
          <div style="font-size:11px">Evidence: <code>${esc(a.evidence)}</code></div>
        </div>`;
      }
    } else if (item && item.type === 'companion') {
      const c = COMPANIONS.find(x => x.id === item.id);
      if (c) {
        focusCard = `<div class="va-box" style="border-left:4px solid ${esc(homeColor(c.community))}">
          <h4>${esc(c.name)} <span class="va-pill">companion · ${esc(c.creature)}</span></h4>
          <p style="margin:6px 0">${esc(c.what)}</p>
          <div style="font-size:11.5px">Module: <code>${esc(c.module || 'core')}</code> · Stage: ${esc(c.stage || 'cross-stage')}</div>
        </div>`;
      }
    } else if (item && item.type === 'forecast') {
      const td = trackData(ST.treeTrack);
      const f = td.forecasts.find(x => x.forecast_id === item.id);
      if (f) {
        const trials = td.trials.filter(t => t.forecast_id === f.forecast_id);
        const tids = new Set(trials.map(t => t.trial_id));
        const reuses = td.reuses.filter(r => tids.has(r.source_trial));
        focusCard = `<div class="va-box">
          <h4>Forecast ${esc(f.forecast_id)} <span class="va-pill">${Math.round((+f.probability || 0) * 100)}% · ${esc(f.group_id)}</span></h4>
          <p style="margin:6px 0"><b>Guess:</b> ${esc(f.exact_guess)}</p>
          <div style="font-size:11.5px"><b>Disconfirms if:</b> ${esc(f.disconfirming_observation)}</div>
          <div style="font-size:11.5px;margin-top:4px"><b>Smallest reversible trial:</b> ${esc(f.smallest_reversible_trial)}</div>
          <div style="font-size:11.5px;margin-top:4px"><b>Protected state:</b> ${esc(f.protected_state)}</div>
          ${trials.length ? `<h4 style="margin-top:8px">Linked Trials (${trials.length})</h4>` + trials.map(t => `<div style="font-size:11.5px;margin-bottom:4px"><b>${esc(t.trial_id)}</b> [${esc(t.outcome_code)}]: ${esc(t.actual_observation)}</div>`).join('') : ''}
          ${reuses.length ? `<h4 style="margin-top:8px">Hindsight Reuses (${reuses.length})</h4>` + reuses.map(r => `<div style="font-size:11.5px"><b>${esc(r.reuse_id)}</b>: ${esc(r.new_question)} → ${esc(r.adaptation)}</div>`).join('') : ''}
        </div>`;
      }
    }

    const selfHtml = pkt && pkt.selfRows.length
      ? pkt.selfRows.map(s => `<div style="margin-bottom:6px"><b>${esc(s.key)}</b> (${esc(s.holding_type)}): ${esc(s.title)}</div>`).join('')
      : '<p style="color:#9a3412"><b>0 Self rows recorded yet.</b> Do not invent preferences or decisions for this home.</p>';

    const archHtml = pkt ? `
      <div style="margin-bottom:6px"><b>Observed / chosen (C15 allowed in prompt):</b>
        ${pkt.promptArch.length ? pkt.promptArch.map(a => `<div style="margin-top:3px"><span class="va-pill ok">${esc(a.status)}</span> ${esc(a.value)} <small>(${esc(a.source)})</small></div>`).join('') : '<div style="color:var(--ink2,#475569)">None recorded yet.</div>'}
      </div>
      <div><b>Proposed (coach-only · excluded from prompt per C15):</b>
        ${pkt.coachOnlyArch.length ? pkt.coachOnlyArch.map(a => `<div style="margin-top:3px"><span class="va-pill coach">${esc(a.status)}</span> ${esc(a.system)}: <b>${esc(a.value)}</b> — ${esc(a.basis)}</div>`).join('') : '<div style="color:var(--ink2,#475569)">None.</div>'}
      </div>` : '';

    els.inspector.innerHTML = `<div class="va-root va-dock-grid">
      ${focusCard}
      ${pkt ? `<div class="va-box" style="border-left:4px solid ${esc(homeColor(pkt.home.home))}">
        <h4>${esc(pkt.home.home_name)} (${esc(pkt.home.home)}) · Self & C15 Archetypes <span class="va-pill">${esc(pkt.sim.mode)}</span></h4>
        <div style="margin-bottom:8px"><em>"${esc(pkt.home.question)}"</em></div>
        ${selfHtml}
        <hr style="border:0;border-top:1px solid var(--line,#cbd5e1);margin:8px 0">
        ${archHtml}
      </div>
      <div class="va-box">
        <h4>Read-only Grounded Packet Preview <span class="va-pill">${esc(ST.profile)}</span></h4>
        <div style="font-size:11.5px;color:var(--ink2,#475569)">CLI equivalent: <code>${esc(pkt.cli_preview)}</code></div>
        <pre class="va-pre">${esc(pkt.text)}</pre>
      </div>` : ''}
    </div>`;
  }

  // ---- Render: Dock 2 — Futures Ledger & Scorer ----
  function paintFutures() {
    if (!els.futures) return;
    const td = trackData(ST.treeTrack);
    const sum = td.scored.summary;
    els.futures.innerHTML = `<div class="va-root">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px">
        <div style="font-size:12.5px">
          <b>Track:</b> ${esc(ST.treeTrack)} ·
          <b>Forecasts:</b> ${sum.total_forecasts} (${sum.total_groups} groups) ·
          <b>Trials:</b> ${td.trials.length} ·
          <b>Hindsight Reuses:</b> ${td.reuses.length} ·
          <b>Seal:</b> <code>${esc(td.liveHash.slice(0, 14))}…</code>
        </div>
        <div style="display:flex;gap:6px">
          <button type="button" class="va-btn-sm" data-vaexport="forecasts">Export forecasts CSV</button>
          <button type="button" class="va-btn-sm" data-vaexport="trials">Export trials CSV</button>
          <button type="button" class="va-btn-sm" data-vaexport="reuses">Export reuses CSV</button>
        </div>
      </div>
      <div class="va-dock-grid">
        <div class="va-box">
          <h4>Trials (${td.trials.length})</h4>
          ${td.trials.length ? `<table class="va-table"><thead><tr><th>ID</th><th>Forecast</th><th>Outcome</th><th>Observation</th></tr></thead><tbody>
            ${td.trials.map(t => `<tr><td><code>${esc(t.trial_id)}</code></td><td><code>${esc(t.forecast_id)}</code></td><td><span class="va-pill">${esc(t.outcome_code)}</span></td><td>${esc(t.actual_observation)}</td></tr>`).join('')}
          </tbody></table>` : '<p style="font-size:12px;color:var(--ink2,#475569)">No trials recorded yet — forecasts remain sealed and unscored (unknown).</p>'}
        </div>
        <div class="va-box">
          <h4>Hindsight Reuses (${td.reuses.length})</h4>
          ${td.reuses.length ? `<table class="va-table"><thead><tr><th>ID</th><th>From</th><th>Second question</th><th>Outcome</th></tr></thead><tbody>
            ${td.reuses.map(r => `<tr><td><code>${esc(r.reuse_id)}</code></td><td><code>${esc(r.source_trial)}</code></td><td>${esc(r.new_question)}</td><td><span class="va-pill coach">${esc(r.outcome)}</span></td></tr>`).join('')}
          </tbody></table>` : '<p style="font-size:12px;color:var(--ink2,#475569)">No hindsight reuses yet.</p>'}
        </div>
      </div>
    </div>`;
  }

  // ---- Render: Dock 3 — Rows & Rules Behind This ----
  function paintXray() {
    if (!els.xray) return;
    const tables = {
      homes: CANON.homes || [],
      profiles: CANON.profiles || [],
      voice_grid: CANON.voice_grid || [],
      interpreting: CANON.interpreting || [],
      encodings: ATLAS.encodings || [],
      bridges: ATLAS.bridges || [],
      rules: ATLAS.rules || [],
      views: ATLAS.views || [],
      archetypes: ATLAS.archetypes || [],
      palette_receipts: (D.checks && D.checks.palette) || []
    };
    const cur = tables[ST.xrayTable] || [];
    const cols = cur.length ? Object.keys(cur[0]) : [];
    els.xray.innerHTML = `<div class="va-root">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:8px">
        <label style="font-size:12px;font-weight:600">Inspect CSV table:
          <select id="va-xray-sel" style="margin-left:6px;padding:4px 8px;border-radius:6px;border:1px solid var(--line,#cbd5e1)">
            ${Object.entries(tables).map(([k, rows]) => `<option value="${esc(k)}"${k === ST.xrayTable ? ' selected' : ''}>${esc(k)} (${rows.length} rows)</option>`).join('')}
          </select>
        </label>
        <span class="va-pill ok">C15 archetypes: ${D.checks && D.checks.c15_archetypes && D.checks.c15_archetypes.ok ? 'PASS' : 'CHECK'}</span>
        <span class="va-pill ok">All 7 homes WCAG >= 3:1 UI & deutan-checked</span>
      </div>
      <div style="overflow:auto;max-height:240px;border:1px solid var(--line,#cbd5e1);border-radius:8px">
        <table class="va-table">
          <thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead>
          <tbody>${cur.slice(0, 40).map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</tbody>
        </table>
      </div>
    </div>`;
  }

  function syncAdaptStrip() {
    // ADAPT.think() handles one remove or one add per call; running two gentle passes settles lens transitions cleanly.
    try {
      A.signals && A.signals();
      if (A.think) {
        A.think();
        setTimeout(() => { try { A.signals && A.signals(); A.think && A.think(); } catch (e) {} }, 60);
      }
    } catch (e) {}
  }

  function paintAll(syncStrip) {
    paintRail();
    paintCanvas();
    paintInspector();
    paintFutures();
    paintXray();
    if (syncStrip) syncAdaptStrip();
    else try { A.rest && A.rest(); } catch (e) {}
  }

  // ---- ADAPT Kit Hooks ----
  const hooks = {
    mount: {
      'atlas-canvas': el => { els.canvas = el; paintCanvas(); },
      'homes-rail': el => { els.rail = el; paintRail(); },
      'inspector': el => { els.inspector = el; paintInspector(); },
      'futures': el => { els.futures = el; paintFutures(); },
      'rows-xray': el => { els.xray = el; paintXray(); }
    },
    shown: {
      'atlas-canvas': () => paintCanvas(),
      'inspector': () => paintInspector(),
      'futures': () => paintFutures(),
      'rows-xray': () => paintXray()
    },
    run: {
      'va-lens': v => { ST.lens = v; cue('morph', `Switched lens to ${v}`); paintAll(true); },
      'va-profile': v => { ST.profile = v; cue('wave', `Simulated box profile: ${v}`); paintAll(); },
      'va-tier': v => { ST.tier = v; cue('wave', `Agent filter: ${v}`); paintAll(); },
      'va-tree-src': v => { ST.treeTrack = v; cue('morph', `Probability tree track: ${v}`); paintAll(); },
      'va-focus-gaps': () => { ST.focusGaps = !ST.focusGaps; cue('toggle', ST.focusGaps ? 'Spotlighting honest gaps' : 'Showing all 7 homes'); paintAll(); },
      'va-reset': () => { ST.selectedHome = null; ST.selectedItem = null; ST.query = ''; ST.focusGaps = false; ST.tier = 'all'; cue('unsnap', 'Focus and filters cleared'); paintAll(); }
    },
    state: {
      'va-lens': () => ST.lens,
      'va-profile': () => ST.profile,
      'va-tier': () => ST.tier,
      'va-tree-src': () => ST.treeTrack,
      'va-focus-gaps': () => ST.focusGaps
    },
    options: {
      'va-lens': () => VIEWS.map(v => [v.view, v.title]),
      'va-profile': () => PROFILES.map(p => [p.profile, `${p.profile} (${p.example})`]),
      'va-tier': () => [
        ['all', 'Everyone (agents + companions)'],
        ['local', 'Local residents only'],
        ['free-agent', 'Cloud free agents'],
        ['companion', 'Companions (tools)'],
        ['ship', 'Ship-lane only'],
        ['to-install', 'Queued to-install']
      ],
      'va-tree-src': () => [
        ['community', 'Team Communities Futures'],
        ['build', 'Build Process Forecasts']
      ]
    },
    signals: () => ({
      community_atlas: 1,
      active_lens: ST.lens,
      active_profile: ST.profile,
      has_gaps: (D.checks && D.checks.honest_gaps || []).filter(g => g.gaps.length).length,
      selected_home: ST.selectedHome || 'all'
    })
  };

  // ---- Delegated Events ----
  document.addEventListener('click', e => {
    const T = s => e.target && e.target.closest && e.target.closest(s);
    if (!T('#admain')) return;
    let b;
    if ((b = T('[data-valens]'))) {
      ST.lens = b.dataset.valens;
      cue('morph', `Lens: ${ST.lens}`, b);
      paintAll(true);
      return;
    }
    if ((b = T('[data-vaagent]'))) {
      ST.selectedHome = b.dataset.vahomeRef || ST.selectedHome;
      ST.selectedItem = { type: 'agent', id: b.dataset.vaagent, home: ST.selectedHome };
      cue('snap', `Inspecting agent ${b.dataset.vaagent}`, b);
      paintAll();
      return;
    }
    if ((b = T('[data-vacomp]'))) {
      ST.selectedHome = b.dataset.vahomeRef || ST.selectedHome;
      ST.selectedItem = { type: 'companion', id: b.dataset.vacomp, home: ST.selectedHome };
      cue('snap', `Inspecting companion ${b.dataset.vacomp}`, b);
      paintAll();
      return;
    }
    if ((b = T('[data-vahome]'))) {
      const hid = b.dataset.vahome;
      ST.selectedHome = ST.selectedHome === hid ? null : hid;
      ST.selectedItem = ST.selectedHome ? { type: 'home', id: hid, home: hid } : null;
      cue(ST.selectedHome ? 'snap' : 'unsnap', ST.selectedHome ? `Focused home: ${hid}` : 'Showing all 7 homes', b);
      paintAll();
      return;
    }
    if ((b = T('[data-vacell]'))) {
      const [h, prof] = b.dataset.vacell.split('@');
      ST.selectedHome = h;
      ST.profile = prof;
      ST.selectedItem = { type: 'cell', id: b.dataset.vacell, home: h };
      cue('tap', `Matrix cell ${h} on ${prof}`, b);
      paintAll();
      return;
    }
    if ((b = T('[data-vasim]'))) {
      const [gid, fid] = b.dataset.vasim.split('::');
      const map = ST.simOutcomes[ST.treeTrack];
      if (fid === 'unknown' || map[gid] === fid) {
        delete map[gid];
        cue('unsnap', `${gid} outcome reset to unknown`, b);
      } else {
        map[gid] = fid;
        cue('wave', `Simulated ${fid} in ${gid} (sealed rows untouched)`, b);
      }
      paintAll();
      return;
    }
    if ((b = T('[data-vafinspect]'))) {
      ST.selectedItem = { type: 'forecast', id: b.dataset.vafinspect, home: ST.selectedHome || 'orchard' };
      cue('tap', `Inspecting forecast ${b.dataset.vafinspect}`, b);
      paintAll();
      return;
    }
    if ((b = T('[data-vatrack]'))) {
      ST.treeTrack = b.dataset.vatrack;
      cue('morph', `Probability tree: ${ST.treeTrack}`, b);
      paintAll();
      return;
    }
    if ((b = T('[data-vatamper]'))) {
      ST.tamperDemo[ST.treeTrack] = !ST.tamperDemo[ST.treeTrack];
      cue(ST.tamperDemo[ST.treeTrack] ? 'refuse' : 'done', ST.tamperDemo[ST.treeTrack] ? 'Tampered copy detected by SHA-256 seal check!' : 'Restored original sealed CSV bytes', b);
      paintAll();
      return;
    }
    if (T('[data-vacompose-toggle]')) {
      ST.composerOpen = !ST.composerOpen;
      cue('toggle', ST.composerOpen ? 'Opened trial/reuse composer' : 'Closed composer');
      paintCanvas();
      return;
    }
    if (T('[data-vareset]')) {
      hooks.run['va-reset']();
      return;
    }
    if ((b = T('[data-vamute]'))) {
      ST.muted = !ST.muted;
      try { localStorage.setItem(MUTE_KEY, ST.muted ? '1' : '0'); } catch (err) {}
      cue('toggle', ST.muted ? 'Atlas sound muted (captions stay on)' : 'Atlas sound unmuted', b);
      paintCanvas();
      return;
    }
    if ((b = T('[data-vaexport]'))) {
      const kind = b.dataset.vaexport;
      const td = trackData(ST.treeTrack);
      const rows = kind === 'forecasts' ? td.forecasts : kind === 'trials' ? td.trials : td.reuses;
      const csvText = CORE.toCsv(rows);
      const hash = CORE.sha256(csvText);
      try {
        const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = `${ST.treeTrack}_${kind}.csv`; a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (err) {}
      cue('done', `Exported ${ST.treeTrack}_${kind}.csv (SHA-256 ${hash.slice(0, 12)}…)`, b);
      return;
    }
  });

  document.addEventListener('input', e => {
    if (e.target && e.target.id === 'va-search') {
      ST.query = e.target.value;
      paintRail();
      if (ST.lens === 'constellation' || ST.lens === 'roster') paintCanvas();
    }
  });

  document.addEventListener('change', e => {
    if (e.target && e.target.id === 'va-xray-sel') {
      ST.xrayTable = e.target.value;
      cue('tap', `X-Ray table: ${ST.xrayTable}`);
      paintXray();
    }
  });

  document.addEventListener('submit', e => {
    if (!e.target || e.target.id !== 'va-compose-form') return;
    e.preventDefault();
    const fd = new FormData(e.target);
    const kind = fd.get('rec_kind');
    const fid = fd.get('forecast_id');
    const outcome = fd.get('outcome_code');
    const text = String(fd.get('text') || '').trim();
    const evidence = String(fd.get('evidence') || '').trim() || 'studio-session';
    if (!text) return;
    const td = trackData(ST.treeTrack);
    const f = td.forecasts.find(x => x.forecast_id === fid) || {};
    const nowIso = new Date().toISOString().slice(0, 19) + 'Z';
    if (kind === 'trial') {
      const tid = (ST.treeTrack === 'build' ? 'BT-S' : 'CT-S') + (ST.sessionTrials[ST.treeTrack].length + 1);
      ST.sessionTrials[ST.treeTrack].push({
        trial_id: tid, forecast_id: fid, group_id: f.group_id || '', outcome_code: outcome,
        proposed_change: 'Session entry', protected_state: f.protected_state || 'sealed forecast',
        actual_observation: text, evidence_link: evidence, cost: 'session', misses: '',
        uncertainty: outcome === 'unknown' ? 'pending' : 'observed', next_state: 'recorded', recorded_at: nowIso
      });
      cue('done', `Appended trial ${tid} for ${fid}`);
    } else {
      const rid = (ST.treeTrack === 'build' ? 'BR-S' : 'CR-S') + (ST.sessionReuses[ST.treeTrack].length + 1);
      ST.sessionReuses[ST.treeTrack].push({
        reuse_id: rid, source_trial: fid, new_question: text, matching_condition: 'session-linked',
        known_exception: '', adaptation: text, vs_fresh: 'pending', outcome: 'candidate',
        witness: evidence, attribution: 'studio-session', recorded_at: nowIso
      });
      cue('done', `Appended hindsight reuse ${rid} from ${fid}`);
    }
    ST.composerOpen = false;
    paintAll();
  });

  // Keyboard shortcuts (1-4 switch lenses, Enter/Space activates SVG nodes)
  document.addEventListener('keydown', e => {
    if (A.workspace && A.workspace() !== 'village-atlas') return;
    if (/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) return;
    if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.closest && e.target.closest('#admain [role="button"]')) {
      e.preventDefault();
      e.target.closest('[role="button"]').dispatchEvent(new MouseEvent('click', { bubbles: true }));
      return;
    }
    if (!e.ctrlKey && !e.metaKey && !e.altKey && ['1', '2', '3', '4'].includes(e.key)) {
      const v = VIEWS.find(x => String(x.shortcut) === e.key);
      if (v) { ST.lens = v.view; cue('morph', `Lens ${e.key}: ${v.title}`); paintAll(); }
    }
  });

  // Register in Studio's "Start from a source" picker (ADAPT.source.add)
  A.source.add({
    source: 'comm:village-atlas',
    title: 'Communities & Futures Atlas (7 homes)',
    grain: 'one home, resident, hardware profile, or sealed forecast branch',
    kinds: ['community_atlas', 'home', 'agent', 'forecast_tree'],
    about: 'Seven homes, 60 agents, 20 companions, 7x4 hardware coverage, honest gaps (Mend 0 members, Green no receipt), and sealed probability trees — built from rows',
    start() {
      if (!A.TOOLS['va-lens']) A.kit(KIT_ROWS, hooks);
      A.setWorkspace('village-atlas');
      setTimeout(() => { try { A.signals(); A.think && A.think(); } catch (e) {} }, 50);
      return true;
    }
  });

  window.COMM_ATLAS_STUDIO = {
    rows: KIT_ROWS,
    state: ST,
    hooks,
    paintAll,
    trackData
  };
})();
