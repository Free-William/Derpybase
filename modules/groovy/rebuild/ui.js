// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Groovy Rebuild Studio UI: wires rooms.csv, shortcuts.csv, charts.csv,
// cross.csv, SUITE_OBJVIEW, DViz + rowmarks, FEEL, GroovyEngine, GroovyScores,
// GroovyAudio, and GroovyStage into one cohesive row-driven workspace.
(function () {
  'use strict';

  const E = window.GroovyEngine;
  const S = window.GroovyScores;
  const A = window.GroovyAudio;
  const ST = window.GroovyStage;
  const DATA = window.GROOVY_DATA || {};
  const OBJ = window.SUITE_OBJ;
  const ROWS = window.SUITE_ROWS || {};

  if (!E || !OBJ) return;

  // Materialize all 22 spinoffs from SUITE_ROWS (single objects source of truth)
  const initialTables = {};
  Object.keys(OBJ.SP || {}).forEach(name => {
    initialTables[name] = ROWS[name] || [];
  });

  const SAVE_KEY = 'derpy-groovy-rebuild-state-v1';
  const state = E.createState(initialTables, { songId: 'default', room: 'compose' });
  // Restore persisted user edits across reloads (same guarantee as Studio dock & Loft)
  try {
    const saved = window.localStorage && window.localStorage.getItem(SAVE_KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      if (parsed && parsed.tables && E.validateTables(parsed.tables, parsed.tables.rules || initialTables.rules, DATA.invariants).length === 0) {
        state.tables = parsed.tables;
        state.songId = parsed.songId || 'default';
      }
    }
  } catch (_e) { /* ignore corrupted storage */ }

  function saveState() {
    try {
      if (window.localStorage) {
        window.localStorage.setItem(SAVE_KEY, JSON.stringify({ songId: state.songId, tables: state.tables }));
      }
    } catch (_e) { /* ignore quota */ }
  }

  function resetState() {
    state.tables = JSON.parse(JSON.stringify(state.defaultTables));
    state.songId = 'default';
    state.undoStack = [];
    state.redoStack = [];
    state.refusals = [];
    try { if (window.localStorage) window.localStorage.removeItem(SAVE_KEY); } catch (_e) {}
    renderAll();
    announce('Restored shipped Groovy rows');
  }

  const audio = A.createAudioEngine(E);
  let activeRowTable = 'notes';
  let browserFilter = '';
  let browserKind = 'patterns';
  let playBar = 1;
  let playStep = 0;
  let playElapsed = 0;
  let litPitches = Object.create(null);

  // Wire Studio Suite's real Objects Inspector directly to live edited rows
  if (window.SUITE_OBJVIEW && window.SUITE_OBJVIEW.host) {
    window.SUITE_OBJVIEW.host({
      rows: () => E.toTallRows(state.tables, OBJ),
    });
  }

  // Load Studio's geometry rowmarks (lollipop, bump, rose) into DViz if present
  if (window.DViz && window.DVizGeometry && window.DVizGeometryRows) {
    try { window.DVizGeometry.load(window.DVizGeometryRows); } catch (_e) { /* ok */ }
  }

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function announce(msg) {
    const el = $('live-announcer');
    if (el) el.textContent = msg;
  }

  function feedback(res, okMsg) {
    const errEl = $('status-refusal');
    if (res && res.ok === false) {
      const msg = (res.errors && res.errors[0] && res.errors[0].says) || res.reason || 'Refused by rule gate';
      if (errEl) errEl.textContent = 'Refused: ' + msg;
      announce('Refused: ' + msg);
      if (window.FEEL && !audio.isMuted()) { try { window.FEEL.play('refuse'); } catch (_e) {} }
      renderRows();
      return false;
    }
    if (errEl) errEl.textContent = '';
    if (okMsg) announce(okMsg);
    saveState();
    if (window.FEEL && !audio.isMuted()) { try { window.FEEL.play('snap'); } catch (_e) {} }
    renderAll();
    return true;
  }

  function setRoom(roomId) {
    const rooms = DATA.rooms || [];
    const r = rooms.find(x => x.room === roomId) || rooms[0];
    if (!r) return;
    state.room = r.room;
    if (r.room === 'toy') state.playMode = 'pattern';
    else if (r.room === 'compose') state.playMode = 'song';

    const ws = $('workspace');
    if (ws) ws.setAttribute('data-layout', r.layout || 'studio');
    const visible = new Set(String(r.panels || '').split('|').filter(Boolean));
    document.querySelectorAll('.panel[data-panel]').forEach(p => {
      p.classList.toggle('hidden', !visible.has(p.getAttribute('data-panel')));
    });
    renderRooms();
    renderAll();
    announce('Switched to ' + r.label + ' room');
  }

  function renderRooms() {
    const nav = $('room-tabs');
    if (!nav) return;
    const rooms = DATA.rooms || [];
    nav.innerHTML = rooms.map(r =>
      `<button type="button" class="${state.room === r.room ? 'on' : ''}" data-room="${esc(r.room)}" title="${esc(r.about)} (${esc(r.key)})">${esc(r.label)}</button>`
    ).join('');
    nav.querySelectorAll('button').forEach(b => {
      b.onclick = () => setRoom(b.getAttribute('data-room'));
    });
  }

  function renderHeader() {
    const rc = OBJ.receipt || {};
    const mb = $('meta-badge');
    if (mb) mb.textContent = `${rc.objects || 0} objects · ${rc.rules_checked || 85} rules · kernel OK`;

    const bpmInp = $('inp-bpm');
    if (bpmInp && document.activeElement !== bpmInp) bpmInp.value = E.getParam(state.tables, 'song', 'bpm', '100');
    const swInp = $('inp-swing');
    if (swInp && document.activeElement !== swInp) swInp.value = E.getParam(state.tables, 'song', 'swing', '56');

    const lp = $('btn-loop');
    if (lp) lp.classList.toggle('on', E.getParam(state.tables, 'song', 'loop', '0') === '1');
    const md = $('btn-mode');
    if (md) md.textContent = state.playMode === 'pattern' ? 'Pattern' : 'Song';
    const pl = $('btn-play');
    if (pl) pl.textContent = audio.isPlaying() ? '■ Stop' : '▶ Play';
    const mt = $('btn-mute');
    if (mt) {
      mt.textContent = audio.isMuted() ? '🔇 Muted' : '🔊 Sound on';
      mt.classList.toggle('on', !audio.isMuted());
    }
    const u = $('btn-undo');
    if (u) u.disabled = !state.undoStack.length;
    const r = $('btn-redo');
    if (r) r.disabled = !state.redoStack.length;

    const stTx = $('status-tx');
    if (stTx) stTx.textContent = `${state.undoStack.length} edits · ${state.refusals.length} refusals · song: ${state.songId}`;
    const stCross = $('status-cross');
    if (stCross) stCross.textContent = state.pickedTrack ? `Focused track: ${state.pickedTrack} (Esc to clear)` : '';
  }

  function renderBrowser() {
    const body = $('body-browser');
    if (!body) return;
    const kinds = ['patterns', 'sounds', 'instruments', 'samples', 'units'];
    const items = (state.tables[browserKind] || []).filter(row => {
      if (!browserFilter) return true;
      return JSON.stringify(row).toLowerCase().includes(browserFilter.toLowerCase());
    });
    const tabsHtml = kinds.map(k =>
      `<button type="button" class="${browserKind === k ? 'on' : ''}" data-bk="${k}">${k} (${(state.tables[k] || []).length})</button>`
    ).join('');
    const listHtml = items.map(row => {
      const id = row.pattern || row.sound || row.instrument || row.sample || row.unit || '';
      const name = row.name || id;
      const sub = row.about || row.kind || (row.steps ? row.steps + ' steps' : '');
      return `<button type="button" class="br-item" data-bkind="${esc(browserKind)}" data-bid="${esc(id)}"><span><b>${esc(name)}</b><br><small>${esc(String(sub).slice(0, 64))}</small></span><small>${esc(id)}</small></button>`;
    }).join('');
    body.innerHTML = `<div class="group" style="margin-bottom:6px">${tabsHtml}</div>
      <input id="br-search" type="search" value="${esc(browserFilter)}" placeholder="Search ${esc(browserKind)}..." style="width:100%;margin-bottom:6px">
      <div class="br-list">${listHtml || '<small>No matching rows</small>'}</div>`;

    body.querySelectorAll('[data-bk]').forEach(b => {
      b.onclick = () => { browserKind = b.getAttribute('data-bk'); renderBrowser(); };
    });
    const sr = $('br-search');
    if (sr) sr.oninput = () => { browserFilter = sr.value; renderBrowser(); };
    body.querySelectorAll('.br-item').forEach(b => {
      b.onclick = () => {
        const k = b.getAttribute('data-bkind');
        const id = b.getAttribute('data-bid');
        if (k === 'patterns') { state.activePattern = id; renderArrange(); announce('Selected pattern ' + id); }
        else if (k === 'instruments') { state.selectedInstrument = id; setRoom('soundlab'); }
        else if (k === 'sounds') {
          const ch = state.selectedChannel || 'kick';
          audio.auditionNote(state.tables, ch, '');
          announce('Auditioned sound ' + id);
        }
      };
    });
  }

  function renderArrange() {
    const body = $('body-arrange');
    if (!body) return;
    const cross = E.computeCross(state.tables, state.pickedTrack);
    const tracks = (state.tables.tracks || []).slice().sort((a, b) => Number(a.order || 99) - Number(b.order || 99));
    const channels = state.tables.channels || [];
    const chById = Object.create(null);
    channels.forEach(c => { chById[c.channel] = c; });
    const patById = Object.create(null);
    (state.tables.patterns || []).forEach(p => { patById[p.pattern] = p; });
    const totalBars = Math.max(8, Number(E.getParam(state.tables, 'song', 'bars', 16)) || 16);

    const songMeta = DATA.songs && DATA.songs[state.songId];
    const creditsHtml = songMeta && songMeta.credit
      ? `<div class="credits-box"><b>${esc(songMeta.credit.title)}</b> by <b>${esc(songMeta.credit.artist)}</b> (${esc(songMeta.credit.licence)}) — ${esc(songMeta.credit.cheer)} <small>${esc(songMeta.credit.changes)}</small></div>`
      : '';

    const tracksHtml = state.room === 'toy' ? '' : `<div class="ar-grid">${tracks.map(t => {
      const ch = chById[t.track] || { name: t.track, color: '#4b3fd1' };
      const dimT = cross.dimTracks[t.track] ? ' dimmed' : '';
      const picked = state.pickedTrack === t.track ? ' picked' : '';
      const clips = (state.tables.clips || []).filter(c => c.track === t.track);
      const clipsHtml = clips.map(c => {
        const pat = patById[c.pattern] || { name: c.pattern, color: ch.color };
        const left = ((Number(c.bar) - 1) / totalBars) * 100;
        const w = (Number(c.bars) / totalBars) * 100;
        const dimC = cross.dimClips[c.clip] ? ' dimmed' : '';
        const mutC = c.mute === '1' ? ' muted' : '';
        return `<div class="ar-clip${dimC}${mutC}" data-clip="${esc(c.clip)}" style="left:${left.toFixed(2)}%;width:${Math.max(2, w).toFixed(2)}%;background:${esc(pat.color || ch.color || '#4b3fd1')}" title="${esc(c.clip)}: ${esc(pat.name)} (bar ${c.bar} × ${c.bars}) — click to toggle mute">${esc(pat.name || c.pattern)}</div>`;
      }).join('');
      const phLeft = Math.min(100, Math.max(0, ((playBar - 1) / totalBars) * 100));
      return `<div class="ar-row">
        <div class="ar-head${dimT}${picked}" data-track="${esc(t.track)}" title="Click to cross-highlight co-occurring tracks (cross.csv)">
          <span class="swatch" style="background:${esc(ch.color || '#4b3fd1')}"></span>
          <span>${esc(ch.name || t.track)}</span>
        </div>
        <div class="ar-lane">${clipsHtml}<div class="ar-playhead" style="left:${phLeft.toFixed(2)}%"></div></div>
      </div>`;
    }).join('')}</div>`;

    // Interactive 16-step pattern grid
    const pats = state.tables.patterns || [];
    if (!pats.some(p => p.pattern === state.activePattern) && pats[0]) state.activePattern = pats[0].pattern;
    const patBtns = pats.map(p =>
      `<button type="button" class="${p.pattern === state.activePattern ? 'on' : ''}" data-pat="${esc(p.pattern)}">${esc(p.name || p.pattern)}</button>`
    ).join('');
    const patNotes = (state.tables.notes || []).filter(n => n.pattern === state.activePattern);
    const noteMap = Object.create(null);
    patNotes.forEach(n => {
      const k = n.channel + ':' + n.step;
      if (!noteMap[k]) noteMap[k] = [];
      noteMap[k].push(n);
    });

    const gridChs = channels.slice().sort((a, b) => Number(a.order || 99) - Number(b.order || 99)).slice(0, 14);
    const stepRowsHtml = gridChs.map(ch => {
      let cells = '';
      for (let s = 0; s < 16; s++) {
        const hit = noteMap[ch.channel + ':' + s];
        const isBeat = s % 4 === 0 ? ' beat' : '';
        const isNow = s === playStep ? ' now' : '';
        const onCls = hit ? ' on' : '';
        const style = hit ? `style="background:${esc(ch.color || '#4b3fd1')}"` : '';
        const txt = hit ? (hit[0].pitch || '●') : '';
        cells += `<button type="button" class="step-cell${isBeat}${onCls}${isNow}" ${style} data-ch="${esc(ch.channel)}" data-step="${s}" data-pitch="${esc(hit && hit[0].pitch ? hit[0].pitch : '')}" aria-pressed="${hit ? 'true' : 'false'}" title="${esc(ch.name)} step ${s + 1}">${esc(txt)}</button>`;
      }
      return `<div class="step-row"><span><span class="swatch" style="display:inline-block;background:${esc(ch.color || '#4b3fd1')}"></span> ${esc(ch.name || ch.channel)}</span>${cells}</div>`;
    }).join('');

    body.innerHTML = `${creditsHtml}${tracksHtml}
      <div class="group" style="margin-top:10px"><b>Pattern grid:</b> ${patBtns || '<small>No patterns</small>'}</div>
      <div class="step-grid">${stepRowsHtml}</div>`;

    body.querySelectorAll('.ar-head[data-track]').forEach(el => {
      el.onclick = () => {
        const t = el.getAttribute('data-track');
        state.pickedTrack = state.pickedTrack === t ? null : t;
        state.selectedChannel = t;
        renderAll();
      };
    });
    body.querySelectorAll('.ar-clip[data-clip]').forEach(el => {
      el.onclick = () => {
        const cid = el.getAttribute('data-clip');
        const c = (state.tables.clips || []).find(x => x.clip === cid);
        if (!c) return;
        feedback(E.updateClip(state, cid, { mute: c.mute === '1' ? '0' : '1' }), `Toggled mute on ${cid}`);
      };
    });
    body.querySelectorAll('[data-pat]').forEach(b => {
      b.onclick = () => { state.activePattern = b.getAttribute('data-pat'); renderArrange(); };
    });
    body.querySelectorAll('.step-cell').forEach(b => {
      b.onclick = () => {
        const ch = b.getAttribute('data-ch');
        const step = b.getAttribute('data-step');
        const pitch = b.getAttribute('data-pitch');
        feedback(E.toggleNote(state, state.activePattern, ch, step, pitch), `Toggled ${ch} step ${Number(step) + 1}`);
        audio.auditionNote(state.tables, ch, pitch);
      };
    });
  }

  function renderMixer() {
    const body = $('body-mixer');
    if (!body) return;
    const cross = E.computeCross(state.tables, state.pickedTrack);
    const levels = audio.levels();
    const strips = (state.tables.strips || []).slice().sort((a, b) => Number(a.order || 99) - Number(b.order || 99));
    body.innerHTML = `<div class="mx-row">${strips.map(s => {
      const dim = cross.dimStrips[s.strip] ? ' dimmed' : '';
      const lvlPct = Math.round((levels[s.strip] || 0) * 100);
      const ins = (state.tables.inserts || []).filter(i => i.strip === s.strip);
      const insHtml = ins.map(i => `<button type="button" class="${i.on === '1' ? 'on' : ''}" data-ins-strip="${esc(i.strip)}" data-ins-slot="${esc(i.slot)}" style="font-size:10px;padding:1px 4px">${esc(i.unit)}</button>`).join(' ');
      return `<div class="mx-strip${dim}" data-strip="${esc(s.strip)}" data-kind="${esc(s.kind)}">
        <div class="mx-bar" style="background:${esc(s.color || '#4b3fd1')}"></div>
        <b>${esc(s.name || s.strip)}</b>
        <small>${esc(s.kind)}</small>
        <div class="mx-meter"><i style="width:${lvlPct}%"></i></div>
        <label style="font-size:11px">Vol ${Number(s.level || 0).toFixed(2)}
          <input type="range" min="0" max="1.2" step="0.02" value="${esc(s.level || 0.8)}" data-mx="${esc(s.strip)}" data-f="level" style="width:100%">
        </label>
        <label style="font-size:11px">Pan ${Number(s.pan || 0).toFixed(2)}
          <input type="range" min="-1" max="1" step="0.05" value="${esc(s.pan || 0)}" data-mx="${esc(s.strip)}" data-f="pan" style="width:100%">
        </label>
        <div class="mx-btns">
          <button type="button" class="${s.mute === '1' ? 'danger' : ''}" data-mxt="${esc(s.strip)}" data-f="mute">M</button>
          <button type="button" class="${s.solo === '1' ? 'on' : ''}" data-mxt="${esc(s.strip)}" data-f="solo">S</button>
        </div>
        ${insHtml ? `<div class="group">${insHtml}</div>` : ''}
      </div>`;
    }).join('')}</div>`;

    body.querySelectorAll('input[data-mx]').forEach(inp => {
      inp.onchange = () => {
        feedback(E.setStrip(state, inp.getAttribute('data-mx'), inp.getAttribute('data-f'), inp.value));
      };
    });
    body.querySelectorAll('button[data-mxt]').forEach(btn => {
      btn.onclick = () => {
        const sid = btn.getAttribute('data-mxt');
        const f = btn.getAttribute('data-f');
        const row = (state.tables.strips || []).find(x => x.strip === sid);
        if (!row) return;
        feedback(E.setStrip(state, sid, f, row[f] === '1' ? '0' : '1'), `Toggled ${f} on ${sid}`);
      };
    });
    body.querySelectorAll('button[data-ins-strip]').forEach(btn => {
      btn.onclick = () => {
        const sid = btn.getAttribute('data-ins-strip');
        const slot = btn.getAttribute('data-ins-slot');
        const row = (state.tables.inserts || []).find(x => x.strip === sid && String(x.slot) === slot);
        if (!row) return;
        feedback(E.setInsert(state, sid, slot, row.on !== '1'), `Toggled insert ${row.unit} on ${sid}`);
      };
    });
  }

  function renderInstrument() {
    const body = $('body-instrument');
    if (!body) return;
    const insts = state.tables.instruments || [];
    const instBtns = insts.map(i =>
      `<button type="button" class="${state.selectedInstrument === i.instrument ? 'on' : ''}" data-inst="${esc(i.instrument)}">${esc(i.name)} (${esc(i.channel)})</button>`
    ).join('');
    const curInst = insts.find(i => i.instrument === state.selectedInstrument) || insts[0];
    const playCh = curInst ? curInst.channel : (state.selectedChannel || 'lead');

    // Playable 2-octave keyboard (C3..B4)
    const keys = [];
    for (let m = 48; m <= 71; m++) {
      const p = E.midiToPitch(m);
      const sharp = p.includes('#') ? ' sharp' : '';
      const lit = litPitches[p] ? ' lit' : '';
      keys.push(`<button type="button" class="pkey${sharp}${lit}" data-key="${esc(p)}" title="Play ${esc(p)} on ${esc(playCh)}">${esc(p)}</button>`);
    }

    // Sampler controls rendered declaratively from control: rows!
    const ctls = (state.tables.controls || [])
      .filter(c => c.panel === 'sampler')
      .sort((a, b) => Number(a.order || 99) - Number(b.order || 99));
    const owner = curInst ? curInst.instrument : 'keys';
    const ctlsHtml = ctls.map(c => {
      const val = E.getParam(state.tables, owner, c.param, c.lo || '0');
      return `<div class="ctl-card" title="${esc(c.tip || '')}">
        <label><span>${esc(c.section || '')} · <b>${esc(c.label || c.param)}</b></span><span>${esc(val)}${esc(c.unit || '')}</span></label>
        <input type="range" min="${esc(c.lo || 0)}" max="${esc(c.hi || 1)}" step="${esc(c.step || 0.01)}" value="${esc(val)}" data-pown="${esc(owner)}" data-ppar="${esc(c.param)}">
      </div>`;
    }).join('');

    // Tone revision history for selected channel
    const toneRevs = (state.tables.tones || []).filter(t => t.channel === playCh).sort((a, b) => Number(a.rev) - Number(b.rev));
    const latestTone = toneRevs[toneRevs.length - 1] || { rev: '1', cutoff: '3000', drive: '0' };
    const toneHtml = `<div class="group" style="margin-top:8px">
      <b>Tone history (${esc(playCh)}):</b> <span class="badge">${toneRevs.length} rev(s), latest #${esc(latestTone.rev)}</span>
      <label>Cutoff <input id="tone-cut" type="range" min="200" max="12000" step="100" value="${esc(latestTone.cutoff || 3000)}"></label>
      <button type="button" id="btn-tone-save">Save new tone rev</button>
    </div>`;

    body.innerHTML = `<div class="group">${instBtns || '<small>No sampler instruments in this song</small>'}</div>
      <div class="piano">${keys.join('')}</div>
      ${toneHtml}
      <div class="ctl-grid">${ctlsHtml}</div>`;

    body.querySelectorAll('[data-inst]').forEach(b => {
      b.onclick = () => { state.selectedInstrument = b.getAttribute('data-inst'); renderInstrument(); };
    });
    body.querySelectorAll('.pkey').forEach(b => {
      b.onclick = () => {
        const p = b.getAttribute('data-key');
        audio.auditionNote(state.tables, playCh, p);
        b.classList.add('lit');
        setTimeout(() => b.classList.remove('lit'), 180);
      };
    });
    body.querySelectorAll('input[data-pown]').forEach(inp => {
      inp.onchange = () => {
        feedback(E.setParam(state, inp.getAttribute('data-pown'), inp.getAttribute('data-ppar'), inp.value));
      };
    });
    const tsBtn = $('btn-tone-save');
    if (tsBtn) {
      tsBtn.onclick = () => {
        const cut = $('tone-cut') ? $('tone-cut').value : '3000';
        feedback(E.setTone(state, playCh, { cutoff: cut }), `Saved new tone revision for ${playCh}`);
      };
    }
  }

  function renderRouting() {
    const body = $('body-routing');
    if (!body) return;
    const cross = E.computeCross(state.tables, state.pickedTrack);
    const rt = E.computeRouting(state.tables);
    const strips = state.tables.strips || [];
    const cols = { channel: 80, group: 250, send: 410, master: 560 };
    const pos = Object.create(null);
    ['channel', 'group', 'send', 'master'].forEach(k => {
      const list = strips.filter(s => s.kind === k);
      list.forEach((s, i) => {
        pos[s.strip] = { x: cols[k], y: 24 + i * Math.min(34, 260 / Math.max(1, list.length)), s };
      });
    });

    const W = 640, H = 310;
    const svg = [`<svg class="rt-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Audio routing graph">`];
    (state.tables.routes || []).forEach(r => {
      const a = pos[r.from], b = pos[r.to];
      if (!a || !b) return;
      const dim = cross.dimStrips[r.from] ? ' opacity="0.12"' : ` opacity="${(0.25 + Number(r.amount || 0.2) * 0.65).toFixed(2)}"`;
      const cx1 = (a.x + b.x) / 2;
      svg.push(`<path d="M ${a.x + 38} ${a.y} C ${cx1} ${a.y}, ${cx1} ${b.y}, ${b.x - 38} ${b.y}" fill="none" stroke="${esc(a.s.color || '#4b3fd1')}" stroke-width="${(1.2 + Number(r.amount || 0.2) * 3.5).toFixed(1)}"${dim}><title>${esc(r.from)} → ${esc(r.to)} (${esc(r.kind)}, ${esc(r.amount)})</title></path>`);
    });
    Object.keys(pos).forEach(k => {
      const p = pos[k];
      const dimCls = cross.dimStrips[k] ? ' dimmed' : '';
      const load = (rt.load[k] || 0).toFixed(2);
      svg.push(`<g class="rt-node${dimCls}" data-node="${esc(k)}">
        <rect x="${p.x - 38}" y="${p.y - 11}" width="76" height="22" rx="6" fill="${esc(p.s.color || '#444')}"/>
        <text x="${p.x}" y="${p.y + 4}" text-anchor="middle" class="st-lbl-w">${esc((p.s.name || k).slice(0, 10))}</text>
        <title>${esc(k)}: effective load ${load}</title>
      </g>`);
    });
    svg.push('</svg>');
    body.innerHTML = svg.join('');
  }

  function renderStage() {
    const body = $('body-balls');
    if (!body) return;
    const balls = (state.tables.balls || []).slice().sort((a, b) => Number(a.order || 99) - Number(b.order || 99));
    const wilds = DATA.wild || [];
    const lookBtns = balls.map(b =>
      `<button type="button" class="${!state.selectedWild && state.selectedBallLook === b.look ? 'on' : ''}" data-look="${esc(b.look)}" title="${esc(b.about)}">${esc(b.title)}</button>`
    ).join('');
    const wildBtns = wilds.map(w =>
      `<button type="button" class="${state.selectedWild === w.wild ? 'on' : ''}" data-wild="${esc(w.wild)}" title="${esc(w.about)}">${esc(w.title)}</button>`
    ).join('');

    const activeLook = state.selectedWild
      ? wilds.find(w => w.wild === state.selectedWild)
      : (balls.find(b => b.look === state.selectedBallLook) || balls[0]);

    const sched = E.scheduleSong(state.tables, { mode: state.playMode, pattern: state.activePattern, respectLoop: true });
    const svg = ST.renderStageSvg({
      tables: state.tables,
      schedule: sched,
      look: activeLook,
      elapsed: playElapsed,
      levels: audio.levels(),
      calm: document.documentElement.getAttribute('data-calm') === '1',
    });

    body.innerHTML = `<div class="group" style="margin-bottom:6px"><b>Looks:</b> ${lookBtns}</div>
      <div class="group" style="margin-bottom:8px"><b>Wild:</b> ${wildBtns}</div>
      <div id="stage-canvas">${svg}</div>`;

    body.querySelectorAll('[data-look]').forEach(b => {
      b.onclick = () => { state.selectedWild = ''; state.selectedBallLook = b.getAttribute('data-look'); renderStage(); };
    });
    body.querySelectorAll('[data-wild]').forEach(b => {
      b.onclick = () => { state.selectedWild = b.getAttribute('data-wild'); renderStage(); };
    });
    body.querySelectorAll('[data-plank]').forEach(el => {
      el.onclick = () => {
        ST.togglePlank(Number(el.getAttribute('data-plank')));
        renderStage();
      };
    });
  }

  function renderCharts() {
    const body = $('body-insight');
    if (!body) return;
    const charts = DATA.charts || [];
    body.innerHTML = `<div class="chart-grid">${charts.map(c =>
      `<div class="chart-card"><h4>${esc(c.title)} <small>(${esc(c.mark)})</small></h4><div id="chart-${esc(c.chart)}"></div><small>${esc(c.about)}</small></div>`
    ).join('')}</div>`;

    charts.forEach(c => {
      const host = $('chart-' + c.chart);
      if (!host) return;
      const frame = E.buildChartFrame(state.tables, c, window.DViz);
      if (window.DViz && window.DViz.render) {
        try {
          const mark = (window.DViz.MARKS && window.DViz.MARKS[c.mark]) ? c.mark : 'bar';
          const res = window.DViz.render(frame, { mark, width: 320, height: 190 });
          host.innerHTML = (res && (res.html || res.svg)) ? (res.html || res.svg) : `<pre>${esc(JSON.stringify(res && res.refusal || 'ok'))}</pre>`;
        } catch (err) {
          host.innerHTML = `<small>Chart notice: ${esc(err.message)}</small>`;
        }
      } else {
        host.innerHTML = `<small>${frame.cells.length} cells</small>`;
      }
    });
  }

  function renderRows() {
    const body = $('body-rows');
    if (!body) return;
    const names = Object.keys(state.tables).sort();
    const sel = `<select id="rows-table-sel">${names.map(n => `<option value="${esc(n)}" ${n === activeRowTable ? 'selected' : ''}>${esc(n)} (${(state.tables[n] || []).length})</option>`).join('')}</select>`;
    const rows = state.tables[activeRowTable] || [];
    const cols = rows[0] ? Object.keys(rows[0]) : [];
    const tableHtml = rows.length
      ? `<table class="rtable"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, 60).map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</tbody></table>`
      : '<small>0 rows in this table</small>';

    const histHtml = state.undoStack.slice(-8).reverse().map(tx =>
      `<li>#${tx.id} <b>${esc(tx.label)}</b> (${tx.diff.map(d => `${d.table}: ${d.beforeCount}→${d.afterCount}`).join(', ') || 'in-place'})</li>`
    ).join('') || '<li>No edits yet</li>';

    const refHtml = state.refusals.slice(0, 5).map(rf =>
      `<li class="err">${esc(rf.label)}: ${esc(rf.errors.map(e => e.says).join('; '))}</li>`
    ).join('') || '<li>0 refusals (all 85 rules passing)</li>';

    body.innerHTML = `<div class="group" style="margin-bottom:8px"><b>Table:</b> ${sel} <span class="badge">${rows.length} rows</span></div>
      <div style="max-height:220px;overflow:auto;margin-bottom:10px">${tableHtml}</div>
      <div class="group" style="align-items:flex-start;gap:16px">
        <div><b>Recent transactions</b><ul style="margin:4px 0;padding-left:18px">${histHtml}</ul></div>
        <div><b>Rule gate refusals</b><ul style="margin:4px 0;padding-left:18px">${refHtml}</ul></div>
      </div>`;

    const selEl = $('rows-table-sel');
    if (selEl) selEl.onchange = () => { activeRowTable = selEl.value; renderRows(); };
  }

  function renderObjectsPanel() {
    const body = $('body-objects');
    if (!body) return;
    const liveRows = E.toTallRows(state.tables, OBJ);
    const I = OBJ.Index(liveRows, OBJ.X);
    const rc = OBJ.receipt || {};
    body.innerHTML = `<p><b>One foundation:</b> ${I.order.length} live objects · ${I.rows.length} rows · kernel gate refusals: ${(rc.gate || []).length}.</p>
      <p><button type="button" class="primary" id="btn-open-objview">Open Studio Suite Every Object fractal graph</button></p>`;
    const btn = $('btn-open-objview');
    if (btn) btn.onclick = () => window.SUITE_OBJVIEW && window.SUITE_OBJVIEW.open('pack:groovy');
  }

  function renderAll() {
    renderHeader();
    const visible = id => {
      const p = $('panel-' + id);
      return p && !p.classList.contains('hidden');
    };
    if (visible('browser')) renderBrowser();
    if (visible('arrange')) renderArrange();
    if (visible('mixer')) renderMixer();
    if (visible('instrument')) renderInstrument();
    if (visible('routing')) renderRouting();
    if (visible('balls')) renderStage();
    if (visible('insight')) renderCharts();
    if (visible('rows')) renderRows();
    if (visible('objects')) renderObjectsPanel();
  }

  function downloadBlob(content, mime, filename) {
    try {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 500);
    } catch (_e) { /* headless */ }
  }

  function togglePlay() {
    if (audio.isPlaying()) {
      audio.stop();
      renderHeader();
      announce('Stopped');
    } else {
      audio.play(state, tick => {
        playBar = Math.floor(tick.barFloat);
        playStep = tick.stepIdx;
        playElapsed = tick.elapsed;
        litPitches = Object.create(null);
        tick.fired.forEach(ev => { if (ev.pitch) litPitches[ev.pitch] = 1; });
        const pos = $('status-pos');
        if (pos) pos.textContent = `Bar ${playBar} · Step ${playStep + 1} · ${tick.schedule.bpm} BPM`;
        const stagePanel = $('panel-balls');
        if (stagePanel && !stagePanel.classList.contains('hidden')) renderStage();
      });
      renderHeader();
      announce('Playing');
    }
  }

  // Bind topbar controls
  $('btn-play').onclick = togglePlay;
  $('btn-mode').onclick = () => { state.playMode = state.playMode === 'song' ? 'pattern' : 'song'; renderHeader(); };
  $('inp-bpm').onchange = e => feedback(E.setParam(state, 'song', 'bpm', e.target.value), 'Updated BPM');
  $('inp-swing').onchange = e => feedback(E.setParam(state, 'song', 'swing', e.target.value), 'Updated swing');
  $('btn-loop').onclick = () => {
    const cur = E.getParam(state.tables, 'song', 'loop', '0');
    feedback(E.setParam(state, 'song', 'loop', cur === '1' ? '0' : '1'), 'Toggled loop');
  };
  $('btn-undo').onclick = () => feedback(E.undo(state), 'Undid last edit');
  $('btn-redo').onclick = () => feedback(E.redo(state), 'Redid edit');
  $('btn-mute').onclick = () => { audio.toggleMute(); renderHeader(); announce(audio.isMuted() ? 'Muted' : 'Sound on'); };
  $('btn-calm').onclick = () => {
    const cur = document.documentElement.getAttribute('data-calm') === '1';
    document.documentElement.setAttribute('data-calm', cur ? '0' : '1');
    $('btn-calm').classList.toggle('on', !cur);
    renderStage();
  };
  $('btn-theme').onclick = () => {
    const cur = document.documentElement.getAttribute('data-theme') === 'dark';
    document.documentElement.setAttribute('data-theme', cur ? 'light' : 'dark');
  };
  $('btn-objects').onclick = () => window.SUITE_OBJVIEW && window.SUITE_OBJVIEW.open('pack:groovy');
  $('song-select').onchange = e => {
    const id = e.target.value;
    audio.stop();
    const songObj = DATA.songs && DATA.songs[id];
    const res = E.loadSong(state, id, songObj ? songObj.tables : null);
    if (res.ok) state.songId = id;
    feedback(res, 'Loaded song ' + id);
  };

  $('btn-midi').onclick = () => {
    const sched = E.scheduleSong(state.tables, { mode: state.playMode, pattern: state.activePattern });
    const bytes = S.exportMidi(sched, state.tables);
    downloadBlob(bytes, 'audio/midi', `groovy-${state.songId}.mid`);
    announce('Exported MIDI');
  };
  $('btn-xml').onclick = () => {
    const sched = E.scheduleSong(state.tables, { mode: state.playMode, pattern: state.activePattern });
    const xml = S.exportMusicXML(sched, state.tables, state.songId);
    downloadBlob(xml, 'application/vnd.recordare.musicxml+xml', `groovy-${state.songId}.musicxml`);
    announce('Exported MusicXML');
  };
  $('btn-csv').onclick = () => {
    const csv = S.toCsv(state.tables[activeRowTable] || []);
    downloadBlob(csv, 'text/csv', `groovy-${state.songId}-${activeRowTable}.csv`);
    announce('Exported CSV');
  };

  // Keyboard shortcuts driven from rows/shortcuts.csv
  document.addEventListener('keydown', ev => {
    if (ev.target && /INPUT|SELECT|TEXTAREA/.test(ev.target.tagName)) return;
    const k = ev.key === ' ' ? 'Space' : ev.key;
    const shortcuts = DATA.shortcuts || [];
    const hit = shortcuts.find(sc => {
      if (sc.key.toLowerCase() !== k.toLowerCase()) return false;
      if (sc.mod === 'ctrl' && !(ev.ctrlKey || ev.metaKey)) return false;
      if (sc.mod === 'shift' && !ev.shiftKey) return false;
      if (!sc.mod && (ev.ctrlKey || ev.metaKey)) return false;
      return true;
    });
    if (!hit) return;
    ev.preventDefault();
    const act = hit.action;
    if (act === 'togglePlay') togglePlay();
    else if (act === 'toggleMute') { audio.toggleMute(); renderHeader(); }
    else if (act === 'undo') feedback(E.undo(state));
    else if (act === 'redo') feedback(E.redo(state));
    else if (act === 'clearFocus') { state.pickedTrack = null; renderAll(); }
    else if (act.startsWith('room:')) setRoom(act.slice(5));
    else if (act === 'panel:objects') window.SUITE_OBJVIEW && window.SUITE_OBJVIEW.open('pack:groovy');
    else if (act.startsWith('panel:')) {
      const p = $('panel-' + act.slice(6));
      if (p) { p.classList.toggle('hidden'); renderAll(); }
    }
  });

  // Initial render
  setRoom('compose');

  // Expose API for headless/automated inspection
  window.GROOVY_REBUILD = {
    state,
    engine: E,
    scores: S,
    audio,
    stage: ST,
    setRoom,
    renderAll,
    togglePlay,
    save: saveState,
    reset: resetState,
  };
})();
