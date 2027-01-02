// Groovy Row Studio — Full 7-View Browser DAW Renderer (Stages 2–7: Skye, Bramble, Wick, Rivet, Patch)
// Every control, view, shortcut, strip, route, insert, synth param, clip, pattern, note, automation and snapshot reads/writes CSV rows.
(function () {
  'use strict';

  const store = window.GroovyStore.createStore(window.__GROOVY_INITIAL__);
  const audio = window.GroovyAudio.createLiveEngine(store);
  window.__GROOVY_APP__ = { store, audio };

  // Remembered mute / audio gate (localStorage safe under file:// and sandbox)
  try {
    const savedMute = localStorage.getItem('groovy-row-studio-sound');
    if (savedMute === '0') store.tables.song.find(r => r.param === 'sound_enabled').value = '0';
  } catch (_) {}

  const qs = new URLSearchParams(window.location.search);
  const state = {
    activeDock: qs.get('view') || 'rack',
    selectedPattern: qs.get('pattern') || 'drop_a',
    selectedTrack: qs.get('track') || 'lead',
    selectedClip: (store.tables.clips[0] && store.tables.clips[0].clip) || null,
    selectedInsert: (store.tables.inserts[0] && store.tables.inserts[0].insert_id) || null,
    selectedTable: qs.get('table') || 'scorecard',
    selectedSnapshot: qs.get('snap') || 'club_punch',
    tableFilter: '',
    stepLane: 'velocity', // velocity | midi | gate | chance | ratchet
    showAutomation: true,
    autoTarget: 'inserts|ins04|cutoff',
    routingMode: qs.get('rmode') || 'graph', // graph | orbit
    patchFrom: null,
    recording: false,
    chordType: 'min7',
    euclidHits: 5,
    tapTimes: [],
    lastMeters: { levels: {}, fft: null, limiterGr: 0 },
    barRmsCache: null,
    dragState: null,
    paintMode: null,
  };

  if (qs.get('theme')) {
    const tr = store.tables.song.find(r => r.param === 'theme');
    if (tr) tr.value = qs.get('theme');
  }
  if (qs.get('preset')) {
    const pr = store.tables.song.find(r => r.param === 'workspace_preset');
    if (pr) pr.value = qs.get('preset');
  }

  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const app = document.getElementById('app');

  const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const SCALES = {
    minor: [0, 2, 3, 5, 7, 8, 10],
    major: [0, 2, 4, 5, 7, 9, 11],
    dorian: [0, 2, 3, 5, 7, 9, 10],
    pentatonic: [0, 3, 5, 7, 10],
    chromatic: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
  };
  const CHORD_INTERVALS = {
    min: [0, 3, 7],
    maj: [0, 4, 7],
    min7: [0, 3, 7, 10],
    maj7: [0, 4, 7, 11],
    sus4: [0, 5, 7],
  };

  function midiName(m) {
    const n = Math.max(0, Math.min(127, Math.round(Number(m) || 60)));
    return NOTE_NAMES[n % 12] + (Math.floor(n / 12) - 1);
  }

  function inScale(midi) {
    const key = store.getSong('key', 'A');
    const scale = store.getSong('scale', 'minor');
    const root = NOTE_NAMES.indexOf(key);
    const ivs = SCALES[scale] || SCALES.minor;
    return ivs.includes(((midi - (root >= 0 ? root : 9)) % 12 + 12) % 12);
  }

  function euclideanPattern(steps, pulses) {
    const k = Math.max(0, Math.min(steps, pulses));
    const out = [];
    for (let i = 0; i < steps; i++) {
      if (k > 0 && Math.floor((i * k) / steps) !== Math.floor(((i - 1) * k) / steps)) out.push(i);
    }
    return out;
  }

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === 'className') node.className = v;
        else if (k === 'textContent') node.textContent = v;
        else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
        else if (v !== null && v !== undefined) node.setAttribute(k, String(v));
      }
    }
    if (children) {
      for (const c of (Array.isArray(children) ? children : [children])) {
        if (c === null || c === undefined) continue;
        node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
      }
    }
    return node;
  }

  function svgEl(tag, attrs) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, String(v));
    return node;
  }

  function formatBarBeat(barFloat) {
    const totalBeats = Math.max(0, (barFloat - 1) * 4);
    const bar = Math.floor(totalBeats / 4) + 1;
    const beat = Math.floor(totalBeats % 4) + 1;
    const step = Math.floor((totalBeats * 4) % 4) + 1;
    return `BAR ${String(bar).padStart(2, '0')} · ${beat}.${step}`;
  }

  function formatVal(v, ctrl) {
    const n = Number(v);
    if (!Number.isFinite(n)) return String(v);
    const unit = ctrl.unit ? ' ' + ctrl.unit : '';
    if (Math.abs(n) >= 1000 && ctrl.unit === 'Hz') return (n / 1000).toFixed(1) + 'k';
    if (Number(ctrl.step) >= 1) return Math.round(n) + unit;
    if (Number(ctrl.step) >= 0.1) return n.toFixed(1) + unit;
    return n.toFixed(2) + unit;
  }

  function normFromVal(val, ctrl) {
    const lo = Number(ctrl.lo), hi = Number(ctrl.hi);
    const v = Math.max(lo, Math.min(hi, Number(val)));
    if (ctrl.curve === 'log' && lo > 0 && hi > lo) {
      return Math.log(v / lo) / Math.log(hi / lo);
    }
    return hi === lo ? 0 : (v - lo) / (hi - lo);
  }

  function valFromNorm(norm, ctrl) {
    const t = Math.max(0, Math.min(1, norm));
    const lo = Number(ctrl.lo), hi = Number(ctrl.hi), step = Number(ctrl.step) || 0.01;
    let raw = (ctrl.curve === 'log' && lo > 0 && hi > lo)
      ? lo * Math.pow(hi / lo, t)
      : lo + t * (hi - lo);
    raw = Math.round(raw / step) * step;
    raw = Math.max(lo, Math.min(hi, raw));
    return Number(raw.toFixed(4));
  }

  // Accessible SVG Rotary Knob bound directly to a controls.csv row
  function makeKnob(ctrl, currentVal, onCommit, lensInfo) {
    const norm = normFromVal(currentVal, ctrl);
    const angle = -135 + norm * 270;
    const rad = (angle - 90) * Math.PI / 180;
    const x2 = 20 + Math.cos(rad) * 12;
    const y2 = 20 + Math.sin(rad) * 12;

    const svg = svgEl('svg', { class: 'knob-svg', viewBox: '0 0 40 40', role: 'slider', tabindex: '0',
      'aria-label': ctrl.label, 'aria-valuemin': ctrl.lo, 'aria-valuemax': ctrl.hi,
      'aria-valuenow': currentVal, 'aria-valuetext': formatVal(currentVal, ctrl) });
    svg.appendChild(svgEl('circle', { cx: 20, cy: 20, r: 15, fill: 'var(--bg)', stroke: 'var(--border)', 'stroke-width': 2.5 }));
    // Value arc
    const startAng = (-135 - 90) * Math.PI / 180;
    const sx = 20 + Math.cos(startAng) * 15, sy = 20 + Math.sin(startAng) * 15;
    const ex = 20 + Math.cos(rad) * 15, ey = 20 + Math.sin(rad) * 15;
    const largeArc = norm > 0.5 ? 1 : 0;
    if (norm > 0.01) {
      svg.appendChild(svgEl('path', {
        d: `M ${sx.toFixed(1)} ${sy.toFixed(1)} A 15 15 0 ${largeArc} 1 ${ex.toFixed(1)} ${ey.toFixed(1)}`,
        fill: 'none', stroke: 'var(--accent)', 'stroke-width': 2.8, 'stroke-linecap': 'round'
      }));
    }
    svg.appendChild(svgEl('line', { x1: 20, y1: 20, x2: x2.toFixed(1), y2: y2.toFixed(1), stroke: 'var(--text)', 'stroke-width': 2.2, 'stroke-linecap': 'round' }));

    const wrap = el('div', { className: 'knob-wrap', title: `${ctrl.label}: ${ctrl.tip}` }, [
      svg,
      el('span', { className: 'knob-lbl', textContent: ctrl.label }),
      el('span', { className: 'knob-val', textContent: formatVal(currentVal, ctrl) }),
    ]);

    svg.addEventListener('mouseenter', () => {
      if (lensInfo) store.setLens({ table: lensInfo.table, key: lensInfo.key, col: ctrl.param, oldVal: '', newVal: String(currentVal), note: ctrl.tip });
    });
    svg.addEventListener('pointerdown', e => {
      e.preventDefault();
      const startY = e.clientY;
      const startNorm = norm;
      const move = ev => {
        const dn = (startY - ev.clientY) / 130;
        const nv = valFromNorm(startNorm + dn, ctrl);
        onCommit(nv, false);
      };
      const up = ev => {
        window.removeEventListener('pointermove', move);
        window.removeEventListener('pointerup', up);
        const dn = (startY - ev.clientY) / 130;
        onCommit(valFromNorm(startNorm + dn, ctrl), true);
      };
      window.addEventListener('pointermove', move);
      window.addEventListener('pointerup', up);
    });
    svg.addEventListener('keydown', e => {
      const step = e.shiftKey ? 0.1 : 0.03;
      if (e.key === 'ArrowUp' || e.key === 'ArrowRight') { e.preventDefault(); onCommit(valFromNorm(norm + step, ctrl), true); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowLeft') { e.preventDefault(); onCommit(valFromNorm(norm - step, ctrl), true); }
    });
    return wrap;
  }

  function downloadBlob(blob, filename) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  function openHelpDialog() {
    const dlg = document.getElementById('help-dialog');
    dlg.textContent = '';
    dlg.appendChild(el('div', { className: 'dialog-head' }, [
      el('h3', { id: 'help-title', style: 'margin:0;', textContent: 'Keyboard Shortcuts & Workflow Guide (rows/shortcuts.csv)' }),
      el('button', { className: 'small', textContent: 'Close', onClick: () => dlg.close() })
    ]));
    const tbl = el('table', { className: 'data-tbl' });
    tbl.appendChild(el('thead', {}, el('tr', {}, ['Key', 'Action', 'Logic Pro', 'FL Studio'].map(h => el('th', { textContent: h })))));
    const tb = el('tbody');
    for (const s of store.tables.shortcuts) {
      tb.appendChild(el('tr', {}, [
        el('td', { style: 'color:var(--accent);font-weight:700;', textContent: s.combo }),
        el('td', { textContent: s.label }),
        el('td', { textContent: s.logic_equiv }),
        el('td', { textContent: s.fl_equiv }),
      ]));
    }
    tbl.appendChild(tb);
    dlg.appendChild(tbl);
    dlg.appendChild(el('p', { style: 'color:var(--muted);margin-top:10px;', textContent: 'Musical Typing (when Instrument or Piano Roll is open): A W S E D F T G Y H U J K plays one chromatic octave (C4–C5). Enable Rec to capture played notes directly into notes.csv.' }));
    if (dlg.showModal) dlg.showModal();
  }

  function openIoDialog() {
    const dlg = document.getElementById('io-dialog');
    dlg.textContent = '';
    dlg.appendChild(el('div', { className: 'dialog-head' }, [
      el('h3', { id: 'io-title', style: 'margin:0;', textContent: 'Files, Audio & Lossless CSV / EAV Round-Trip' }),
      el('button', { className: 'small', textContent: 'Close', onClick: () => dlg.close() })
    ]));
    const statusBox = el('div', { style: 'margin:8px 0;color:var(--accent2);font-family:monospace;font-size:11px;', textContent: 'Ready. All exports read live CSV rows.' });
    const btnRow = el('div', { style: 'display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;' }, [
      el('button', { className: 'primary', textContent: 'Render Full Song WAV', onClick: async () => {
        statusBox.textContent = 'Rendering 44.1 kHz stereo WAV via OfflineAudioContext...';
        const res = await window.GroovyAudio.renderOfflineWav(store.tables);
        state.barRmsCache = res.barRms;
        downloadBlob(new Blob([res.wavBytes], { type: 'audio/wav' }), 'midnight-ledger.wav');
        statusBox.textContent = `WAV exported: ${res.stats.durationSec}s, peak ${res.stats.peakDb} dBFS, RMS ${res.stats.rmsDb} dBFS, ${res.stats.wavBytes} bytes.`;
      } }),
      el('button', { textContent: 'Export MIDI (.mid)', onClick: () => {
        const mid = window.GroovyAudio.exportMidi(store.tables);
        downloadBlob(new Blob([mid], { type: 'audio/midi' }), 'midnight-ledger.mid');
        statusBox.textContent = `MIDI SMF Type 1 exported: ${mid.length} bytes.`;
      } }),
      el('button', { textContent: 'Download CSV Bundle', onClick: () => {
        const txt = store.exportBundleText();
        downloadBlob(new Blob([txt], { type: 'text/plain;charset=utf-8' }), 'groovy-row-studio-bundle.csv.txt');
        statusBox.textContent = `CSV bundle exported (${Object.keys(store.tables).length} tables, ${txt.length} chars).`;
      } }),
      el('button', { textContent: 'Download Tall EAV (objects.csv)', onClick: () => {
        const txt = store.exportEAV();
        downloadBlob(new Blob([txt], { type: 'text/csv;charset=utf-8' }), 'objects.csv');
        statusBox.textContent = `Tall EAV objects.csv exported (${txt.split('\n').length - 2} triples).`;
      } }),
      el('button', { textContent: 'Download Edits Ledger (edits.csv)', onClick: () => {
        const txt = store.exportEditsCSV();
        downloadBlob(new Blob([txt], { type: 'text/csv;charset=utf-8' }), 'edits.csv');
        statusBox.textContent = `Edits ledger exported (${store.edits.length} rows).`;
      } }),
    ]);
    const ta = el('textarea', { rows: 10, style: 'width:100%;font-family:monospace;font-size:11px;', placeholder: 'Paste a CSV Bundle (=== TABLE: name.csv ===) or Tall EAV objects.csv here to import and validate against rules.csv...' });
    const impRow = el('div', { style: 'display:flex;gap:6px;margin-top:6px;' }, [
      el('button', { textContent: 'Load Current Bundle into Box', onClick: () => { ta.value = store.exportBundleText(); statusBox.textContent = 'Loaded live bundle into editor.'; } }),
      el('button', { className: 'active', textContent: 'Import & Validate Bundle', onClick: () => {
        const r = store.importBundleText(ta.value);
        statusBox.textContent = r.ok ? `Imported ${r.count} tables with 0 rule errors!` : `REFUSED by rules.csv: ${r.errors.join(' | ')}`;
        if (r.ok) { audio.rebuildGraph(); render(); }
      } }),
      el('button', { textContent: 'Import Tall EAV', onClick: () => {
        const r = store.importEAV(ta.value);
        statusBox.textContent = r.ok ? `Imported EAV -> ${r.tables} tables with 0 rule errors!` : `REFUSED: ${r.errors.join(' | ')}`;
        if (r.ok) { audio.rebuildGraph(); render(); }
      } }),
    ]);
    dlg.appendChild(btnRow);
    dlg.appendChild(statusBox);
    dlg.appendChild(ta);
    dlg.appendChild(impRow);
    if (dlg.showModal) dlg.showModal();
  }

  function renderTransport() {
    const header = el('header', { className: 'transport', role: 'banner' });
    header.appendChild(el('div', { className: 'brand' }, [
      el('span', { textContent: 'GROOVY ROW STUDIO' }),
      el('span', { className: 'brand-sub', textContent: store.getSong('title', 'Midnight Ledger') + ' · Rows-First DAW' })
    ]));

    // Play / Stop / Return / Rec / Tap
    header.appendChild(el('button', {
      className: audio.playing ? 'active' : 'primary',
      title: 'Play / Stop (Space)',
      textContent: audio.playing ? '■ Stop' : '▶ Play',
      onClick: () => {
        if (audio.playing) audio.stop(false);
        else {
          try { localStorage.setItem('groovy-row-studio-sound', '1'); } catch (_) {}
          audio.start(audio.curBar, state.selectedPattern);
        }
        render();
      }
    }));
    header.appendChild(el('button', { textContent: '|<', title: 'Return to Bar 1 (Enter)', onClick: () => { audio.seek(1.0); render(); } }));
    header.appendChild(el('button', {
      className: state.recording ? 'rec-on' : 'small',
      title: 'Arm live QWERTY / Keyboard step recording into notes.csv',
      textContent: state.recording ? '● REC' : '○ Rec',
      onClick: () => { state.recording = !state.recording; render(); }
    }));
    header.appendChild(el('button', {
      className: 'small', textContent: 'Tap', title: 'Tap Tempo (T)',
      onClick: handleTapTempo
    }));
    header.appendChild(el('div', { id: 'lcd-clock', className: 'lcd', textContent: formatBarBeat(audio.curBar) }));

    // Live Master Meter + Limiter GR
    const mWrap = el('div', { className: 'master-mini-meter', title: 'Master RMS output & Limiter gain reduction' }, [
      el('div', { className: 'meter-bar-bg' }, el('div', { id: 'master-meter-fill', className: 'meter-bar-fill' })),
      el('div', { id: 'master-meter-txt', className: 'meter-txt', textContent: 'MST -inf dB · GR 0.0' })
    ]);
    header.appendChild(mWrap);

    // Controls driven dynamically from rows/controls.csv (panel === 'transport')
    const trCtrls = (store.tables.controls || [])
      .filter(c => c.panel === 'transport')
      .sort((a, b) => Number(a.order) - Number(b.order));

    const ctrlGrp = el('div', { className: 'ctrl-group' });
    for (const c of trCtrls) {
      const val = store.getSong(c.param, '');
      const wrap = el('div', { className: 'ctrl-item', title: c.tip });
      wrap.appendChild(el('label', { textContent: c.label }));
      const setVal = nv => {
        if (c.param === 'master_volume') {
          const oldM = store.getSong('master_volume', '0.88');
          const mst = store.tables.strips.find(s => s.strip === 'master');
          const ops = [{ kind: 'set', table: 'song', match: { param: 'master_volume' }, col: 'value', oldVal: String(oldM), newVal: String(nv) }];
          if (mst) ops.push({ kind: 'set', table: 'strips', match: { strip: 'master' }, col: 'level', oldVal: String(mst.level), newVal: String(nv) });
          store.commitBatch(ops, `Master Volume -> ${nv}`);
        } else {
          store.setCell('song', { param: c.param }, 'value', nv, `${c.label} -> ${nv}`);
        }
        if (c.param === 'master_volume' || c.param === 'bpm' || c.param === 'swing') audio.rebuildGraph();
        render();
      };
      if (c.kind === 'number') {
        wrap.appendChild(el('input', {
          type: 'number', min: c.lo, max: c.hi, step: c.step, value: val,
          'aria-label': c.label,
          onChange: e => setVal(e.target.value)
        }));
      } else if (c.kind === 'select') {
        wrap.appendChild(el('select', {
          'aria-label': c.label,
          onChange: e => setVal(e.target.value)
        }, c.options.split('|').map(opt => {
          const o = el('option', { value: opt, textContent: opt });
          if (opt === val) o.selected = true;
          return o;
        })));
      } else if (c.kind === 'toggle') {
        const opts = c.options.split('|');
        const isOn = val === opts[1];
        wrap.appendChild(el('button', {
          className: 'small' + (isOn ? ' active' : ''),
          'aria-pressed': String(isOn),
          textContent: opts[0] === '0' ? (isOn ? 'ON' : 'OFF') : val.toUpperCase(),
          onClick: () => setVal(isOn ? opts[0] : opts[1])
        }));
      } else {
        wrap.appendChild(el('input', {
          type: 'range', min: c.lo, max: c.hi, step: c.step, value: val,
          'aria-label': c.label,
          onInput: e => {
            if (c.param === 'master_volume') {
              const oldM = store.getSong('master_volume', '0.88');
              const mst = store.tables.strips.find(s => s.strip === 'master');
              const ops = [{ kind: 'set', table: 'song', match: { param: 'master_volume' }, col: 'value', oldVal: String(oldM), newVal: String(e.target.value) }];
              if (mst) ops.push({ kind: 'set', table: 'strips', match: { strip: 'master' }, col: 'level', oldVal: String(mst.level), newVal: String(e.target.value) });
              store.commitBatch(ops, `Master Volume -> ${e.target.value}`);
            } else {
              store.setCell('song', { param: c.param }, 'value', e.target.value, `${c.label} -> ${e.target.value}`);
            }
            audio.rebuildGraph();
          }
        }));
      }
      ctrlGrp.appendChild(wrap);
    }
    header.appendChild(ctrlGrp);

    // Undo / Redo / Files / Help
    const actionGrp = el('div', { className: 'ctrl-group' }, [
      el('button', { className: 'small', textContent: `↶ ${store.editCursor}`, title: 'Undo (Ctrl+Z)', onClick: () => { if (store.undo()) { audio.rebuildGraph(); render(); } } }),
      el('button', { className: 'small', textContent: `↷ ${store.edits.length - store.editCursor}`, title: 'Redo (Ctrl+Y)', onClick: () => { if (store.redo()) { audio.rebuildGraph(); render(); } } }),
      el('button', { className: 'small', textContent: 'Files / WAV / MIDI', onClick: openIoDialog }),
      el('button', { className: 'small', textContent: '?', title: 'Shortcuts (?)', onClick: openHelpDialog }),
    ]);
    header.appendChild(actionGrp);
    return header;
  }

  function handleTapTempo() {
    const now = performance.now();
    state.tapTimes = state.tapTimes.filter(t => now - t < 2500);
    state.tapTimes.push(now);
    if (state.tapTimes.length >= 2) {
      let sum = 0;
      for (let i = 1; i < state.tapTimes.length; i++) sum += state.tapTimes[i] - state.tapTimes[i - 1];
      const avgMs = sum / (state.tapTimes.length - 1);
      const bpm = Math.max(40, Math.min(240, Math.round(60000 / avgMs)));
      store.setCell('song', { param: 'bpm' }, 'value', String(bpm), `Tap Tempo -> ${bpm} BPM`);
      audio.rebuildGraph();
      render();
    }
  }

  // ==================== ARRANGEMENT + AUTOMATION ====================
  function renderArrangementPanel() {
    const sec = el('section', { className: 'panel arrange-section' });
    const head = el('div', { className: 'panel-head' }, [
      el('span', { textContent: `Arrangement · ${store.songTotalBars()} Bars · ${store.tables.clips.length} Clips` }),
      el('div', { className: 'panel-tools' }, [
        el('button', { className: 'small', textContent: '+ Add Clip', title: 'Add active pattern clip on selected track at playhead bar', onClick: () => {
          const bar = Math.max(1, Math.floor(audio.curBar));
          const cid = 'c' + String(Date.now()).slice(-5);
          const pat = store.tables.patterns.find(p => p.pattern === state.selectedPattern);
          store.addRow('clips', { clip: cid, track: state.selectedTrack, pattern: state.selectedPattern, start_bar: String(bar), bars: '1', offset_step: '0', muted: '0', label: pat ? pat.name : state.selectedPattern }, ['clip'], `Add clip on ${state.selectedTrack} @ bar ${bar}`);
          state.selectedClip = cid;
          render();
        } }),
        el('button', { className: 'small', textContent: 'Split (S)', title: 'Split selected clip at playhead bar', onClick: splitSelectedClip }),
        el('button', { className: 'small', textContent: 'Dup', title: 'Duplicate selected clip right after it', onClick: () => {
          const c = store.tables.clips.find(x => x.clip === state.selectedClip);
          if (!c) return;
          const cid = 'c' + String(Date.now()).slice(-5);
          const nextStart = Number(c.start_bar) + Number(c.bars);
          store.addRow('clips', Object.assign({}, c, { clip: cid, start_bar: String(nextStart) }), ['clip'], `Duplicate clip ${c.clip} -> bar ${nextStart}`);
          state.selectedClip = cid;
          render();
        } }),
        el('button', { className: 'small', textContent: 'Mute Clip', onClick: () => {
          const c = store.tables.clips.find(x => x.clip === state.selectedClip);
          if (!c) return;
          store.setCell('clips', { clip: c.clip }, 'muted', c.muted === '1' ? '0' : '1', `Toggle mute ${c.clip}`);
          render();
        } }),
        el('button', { className: 'small danger', textContent: 'Del', onClick: () => {
          if (!state.selectedClip) return;
          store.deleteRow('clips', { clip: state.selectedClip }, `Delete clip ${state.selectedClip}`);
          state.selectedClip = null;
          render();
        } }),
        el('button', {
          className: 'small' + (state.showAutomation ? ' active' : ''),
          textContent: 'Automation',
          onClick: () => { state.showAutomation = !state.showAutomation; render(); }
        }),
        el('select', {
          'aria-label': 'Automation lane parameter',
          onChange: e => { state.autoTarget = e.target.value; drawArrange(); }
        }, [
          ['inserts|ins04|cutoff', 'Auto: Music Bus Cutoff (Hz)'],
          ['routes|s09|amount', 'Auto: Lead Reverb Send'],
          ['strips|master|level', 'Auto: Master Volume'],
        ].map(([v, l]) => {
          const o = el('option', { value: v, textContent: l });
          if (v === state.autoTarget) o.selected = true;
          return o;
        }))
      ])
    ]);
    sec.appendChild(head);

    const body = el('div', { className: 'panel-body', style: 'padding:0;overflow:hidden;' });
    const cv = el('canvas', { id: 'arrange-canvas', width: '1260', height: '275', style: 'width:100%;height:100%;cursor:pointer;' });
    attachArrangeInteractions(cv);
    body.appendChild(cv);
    sec.appendChild(body);
    return sec;
  }

  function splitSelectedClip() {
    const c = store.tables.clips.find(x => x.clip === state.selectedClip);
    if (!c) return;
    const cutBar = Math.round(audio.curBar);
    const s = Number(c.start_bar), b = Number(c.bars);
    if (cutBar <= s || cutBar >= s + b) {
      store.setLens({ table: 'clips', key: c.clip, col: 'split', oldVal: '', newVal: 'Move playhead inside clip to split', note: `Clip spans bars ${s}..${s + b - 1}` });
      return;
    }
    const leftBars = cutBar - s;
    const rightBars = (s + b) - cutBar;
    const cid2 = 'c' + String(Date.now()).slice(-5);
    store.commitBatch([
      { kind: 'set', table: 'clips', match: { clip: c.clip }, col: 'bars', oldVal: c.bars, newVal: String(leftBars) },
      { kind: 'add', table: 'clips', match: { clip: cid2 }, row: Object.assign({}, c, { clip: cid2, start_bar: String(cutBar), bars: String(rightBars) }) }
    ], `Split clip ${c.clip} at bar ${cutBar}`);
    state.selectedClip = cid2;
    render();
  }

  function attachArrangeInteractions(cv) {
    const leftW = 148, miniH = 18, rulerH = 22;
    cv.addEventListener('pointerdown', e => {
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (cv.width / rect.width);
      const y = (e.clientY - rect.top) * (cv.height / rect.height);
      const totalBars = Math.max(16, store.songTotalBars());
      const barW = (cv.width - leftW - 12) / totalBars;
      const autoH = state.showAutomation ? 54 : 0;
      const tracksTop = miniH + rulerH;
      const tracksH = cv.height - tracksTop - autoH;
      const tracks = store.tables.tracks.slice().sort((a, b) => Number(a.order) - Number(b.order));
      const rowH = tracksH / Math.max(1, tracks.length);

      // Click minimap or ruler -> seek playhead (Shift+drag sets cycle loop range!)
      if (y < tracksTop && x >= leftW) {
        const startBar = Math.max(1, Math.min(totalBars, Math.floor(1 + (x - leftW) / barW)));
        if (e.shiftKey) {
          const onMove = ev => {
            const nx = (ev.clientX - rect.left) * (cv.width / rect.width);
            const endBar = Math.max(startBar, Math.min(totalBars, Math.floor(1 + (nx - leftW) / barW)));
            store.setCell('song', { param: 'loop' }, 'value', '1');
            store.setCell('song', { param: 'loop_start_bar' }, 'value', String(startBar));
            store.setCell('song', { param: 'loop_end_bar' }, 'value', String(endBar));
            drawArrange();
          };
          const onUp = () => { window.removeEventListener('pointermove', onMove); window.removeEventListener('pointerup', onUp); render(); };
          window.addEventListener('pointermove', onMove);
          window.addEventListener('pointerup', onUp);
          return;
        }
        const bar = 1 + Math.max(0, (x - leftW) / barW);
        audio.seek(Math.max(1, Math.floor(bar * 4) / 4));
        drawArrange();
        return;
      }

      // Click automation lane -> add or update breakpoint
      if (state.showAutomation && y >= tracksTop + tracksH && x >= leftW) {
        const [tbl, key, param] = state.autoTarget.split('|');
        const bar = +(1 + Math.max(0, (x - leftW) / barW)).toFixed(2);
        const norm = Math.max(0, Math.min(1, 1 - (y - (tracksTop + tracksH + 6)) / (autoH - 12)));
        let val = norm;
        if (param === 'cutoff') val = Math.round(120 * Math.pow(16000 / 120, norm));
        else if (param === 'level') val = +(norm * 1.2).toFixed(2);
        else val = +norm.toFixed(2);
        const aid = 'a' + String(Date.now()).slice(-5);
        store.addRow('automation', { auto_id: aid, target_table: tbl, target_key: key, param, bar: String(bar), value: String(val), curve: param === 'cutoff' ? 'exp' : 'lin' }, ['auto_id'], `Add automation point @ bar ${bar}`);
        audio.rebuildGraph();
        drawArrange();
        return;
      }

      // Click track header -> select track
      const tIdx = Math.floor((y - tracksTop) / rowH);
      if (tIdx >= 0 && tIdx < tracks.length) {
        const tr = tracks[tIdx];
        state.selectedTrack = tr.track;
        if (x < leftW) {
          store.setLens({ table: 'tracks', key: tr.track, col: 'instrument', oldVal: '', newVal: tr.instrument, note: `Selected track ${tr.name}` });
          render();
          return;
        }
        // Check clip hit
        const barClick = 1 + (x - leftW) / barW;
        const hitClip = store.tables.clips.find(c => c.track === tr.track && barClick >= Number(c.start_bar) && barClick < Number(c.start_bar) + Number(c.bars));
        if (hitClip) {
          state.selectedClip = hitClip.clip;
          state.selectedPattern = hitClip.pattern;
          store.setLens({ table: 'clips', key: hitClip.clip, col: 'start_bar/bars', oldVal: '', newVal: `bar ${hitClip.start_bar} (${hitClip.bars}b) · ${hitClip.pattern}`, note: 'Drag body to move, right edge to resize' });
          const rightEdgePx = leftW + (Number(hitClip.start_bar) - 1 + Number(hitClip.bars)) * barW;
          const isResize = Math.abs(x - rightEdgePx) < 10;
          const origStart = Number(hitClip.start_bar);
          const origBars = Number(hitClip.bars);
          const startX = x;
          const onMove = ev => {
            const nx = (ev.clientX - rect.left) * (cv.width / rect.width);
            const dBars = Math.round((nx - startX) / barW);
            if (isResize) {
              const nb = Math.max(1, Math.min(32, origBars + dBars));
              hitClip.bars = String(nb);
            } else {
              const ns = Math.max(1, Math.min(64, origStart + dBars));
              hitClip.start_bar = String(ns);
            }
            drawArrange();
          };
          const onUp = () => {
            window.removeEventListener('pointermove', onMove);
            window.removeEventListener('pointerup', onUp);
            const finStart = hitClip.start_bar, finBars = hitClip.bars;
            hitClip.start_bar = String(origStart); hitClip.bars = String(origBars);
            if (isResize && finBars !== String(origBars)) store.setCell('clips', { clip: hitClip.clip }, 'bars', finBars, `Resize ${hitClip.clip} -> ${finBars} bars`);
            else if (!isResize && finStart !== String(origStart)) store.setCell('clips', { clip: hitClip.clip }, 'start_bar', finStart, `Move ${hitClip.clip} -> bar ${finStart}`);
            render();
          };
          window.addEventListener('pointermove', onMove);
          window.addEventListener('pointerup', onUp);
          drawArrange();
        }
      }
    });
    cv.addEventListener('dblclick', e => {
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (cv.width / rect.width);
      const y = (e.clientY - rect.top) * (cv.height / rect.height);
      const totalBars = Math.max(16, store.songTotalBars());
      const barW = (cv.width - leftW - 12) / totalBars;
      const autoH = state.showAutomation ? 54 : 0;
      const tracksTop = miniH + rulerH;
      const tracksH = cv.height - tracksTop - autoH;
      const tracks = store.tables.tracks.slice().sort((a, b) => Number(a.order) - Number(b.order));
      const rowH = tracksH / Math.max(1, tracks.length);
      if (x < leftW || y < tracksTop || y >= tracksTop + tracksH) return;
      const tIdx = Math.floor((y - tracksTop) / rowH);
      const tr = tracks[tIdx];
      if (!tr) return;
      const bar = Math.max(1, Math.min(totalBars, Math.floor(1 + (x - leftW) / barW)));
      const cid = 'c' + String(Date.now()).slice(-5);
      const pat = store.tables.patterns.find(p => p.pattern === state.selectedPattern);
      store.addRow('clips', { clip: cid, track: tr.track, pattern: state.selectedPattern, start_bar: String(bar), bars: '1', offset_step: '0', muted: '0', label: pat ? pat.name : state.selectedPattern }, ['clip'], `Double-click add clip on ${tr.name} @ bar ${bar}`);
      state.selectedClip = cid;
      render();
    });
  }

  function drawArrange() {
    const cv = document.getElementById('arrange-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    const cs = getComputedStyle(document.documentElement);
    const bg = cs.getPropertyValue('--bg').trim() || '#0e1117';
    const bg2 = cs.getPropertyValue('--bg2').trim() || '#161b24';
    const grid = cs.getPropertyValue('--grid').trim() || '#232b3c';
    const txt = cs.getPropertyValue('--text').trim() || '#e9eef8';
    const muted = cs.getPropertyValue('--muted').trim() || '#94a3b8';
    const accent = cs.getPropertyValue('--accent').trim() || '#f59e0b';
    const accent2 = cs.getPropertyValue('--accent2').trim() || '#38bdf8';

    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    const totalBars = Math.max(16, store.songTotalBars());
    const leftW = 148, miniH = 18, rulerH = 22;
    const autoH = state.showAutomation ? 54 : 0;
    const tracksTop = miniH + rulerH;
    const tracksH = H - tracksTop - autoH;
    const barW = (W - leftW - 12) / totalBars;
    const tracks = store.tables.tracks.slice().sort((a, b) => Number(a.order) - Number(b.order));
    const rowH = tracksH / Math.max(1, tracks.length);

    // 1. Overview Song Minimap
    ctx.fillStyle = bg2; ctx.fillRect(0, 0, W, miniH);
    ctx.fillStyle = muted; ctx.font = 'bold 9px ui-monospace, monospace';
    ctx.fillText('MINIMAP', 10, 12);
    for (const c of store.tables.clips) {
      const tr = tracks.find(t => t.track === c.track);
      const tIdx = tracks.indexOf(tr);
      if (tIdx < 0) continue;
      const mx = leftW + (Number(c.start_bar) - 1) * barW;
      const mw = Number(c.bars) * barW - 1;
      ctx.fillStyle = tr.color;
      ctx.globalAlpha = c.muted === '1' ? 0.2 : 0.7;
      ctx.fillRect(mx, 2 + (tIdx / tracks.length) * (miniH - 4), mw, Math.max(1.5, (miniH - 4) / tracks.length - 0.5));
    }
    ctx.globalAlpha = 1;

    // 2. Bar Ruler + Cycle Loop Range
    ctx.fillStyle = bg2; ctx.fillRect(0, miniH, W, rulerH);
    if (store.getSong('loop', '0') === '1') {
      const ls = store.getSongNum('loop_start_bar', 1);
      const le = store.getSongNum('loop_end_bar', totalBars);
      ctx.fillStyle = 'rgba(245, 158, 11, 0.28)';
      ctx.fillRect(leftW + (ls - 1) * barW, miniH, (le - ls + 1) * barW, rulerH);
      ctx.fillStyle = accent;
      ctx.fillRect(leftW + (ls - 1) * barW, miniH, (le - ls + 1) * barW, 3);
    }
    ctx.font = 'bold 10.5px ui-monospace, monospace';
    for (let b = 0; b <= totalBars; b++) {
      const x = leftW + b * barW;
      ctx.strokeStyle = b % 4 === 0 ? '#3d4a66' : grid;
      ctx.beginPath(); ctx.moveTo(x, miniH); ctx.lineTo(x, tracksTop + tracksH); ctx.stroke();
      if (b < totalBars) {
        ctx.fillStyle = b % 4 === 0 ? txt : muted;
        ctx.fillText(String(b + 1), x + 4, miniH + 15);
      }
    }

    // 3. Track Headers & Clips
    const hits = audio.getRecentHits(240);
    tracks.forEach((tr, idx) => {
      const y = tracksTop + idx * rowH;
      ctx.fillStyle = tr.track === state.selectedTrack ? 'rgba(56,189,248,0.12)' : (idx % 2 ? bg2 : bg);
      ctx.fillRect(0, y, leftW, rowH - 1);
      ctx.fillStyle = tr.color; ctx.fillRect(0, y, 5, rowH - 1);
      ctx.fillStyle = tr.muted === '1' ? muted : txt;
      ctx.font = '600 11.5px system-ui, sans-serif';
      ctx.fillText(tr.name, 11, y + rowH * 0.64);
      if (tr.solo === '1') { ctx.fillStyle = accent2; ctx.fillText('S', leftW - 28, y + rowH * 0.64); }
      if (tr.muted === '1') { ctx.fillStyle = '#ef4444'; ctx.fillText('M', leftW - 42, y + rowH * 0.64); }

      // Live hit dot
      const h = hits.find(x => x.track === tr.track);
      if (h) {
        ctx.fillStyle = tr.color;
        ctx.beginPath(); ctx.arc(leftW - 12, y + rowH / 2, reducedMotion ? 3.5 : 5, 0, Math.PI * 2); ctx.fill();
      }

      const tClips = store.tables.clips.filter(c => c.track === tr.track);
      for (const c of tClips) {
        const cx = leftW + (Number(c.start_bar) - 1) * barW + 1;
        const cw = Number(c.bars) * barW - 2;
        const isSel = c.clip === state.selectedClip;
        const isAct = audio.playing && audio.curBar >= Number(c.start_bar) && audio.curBar < Number(c.start_bar) + Number(c.bars);
        ctx.fillStyle = tr.color;
        ctx.globalAlpha = c.muted === '1' ? 0.22 : (isAct ? 0.94 : 0.64);
        ctx.fillRect(cx, y + 2, cw, rowH - 4);
        ctx.globalAlpha = 1;
        ctx.strokeStyle = isSel ? '#ffffff' : (isAct ? accent : 'rgba(255,255,255,0.22)');
        ctx.lineWidth = isSel ? 2 : 1;
        ctx.strokeRect(cx + 0.5, y + 2.5, cw - 1, rowH - 5);
        ctx.lineWidth = 1;
        ctx.fillStyle = '#090b10';
        ctx.font = 'bold 9.5px system-ui, sans-serif';
        if (cw > 30) ctx.fillText(c.label || c.pattern, cx + 4, y + rowH * 0.64);
      }
    });

    // 4. Interactive Automation Lane
    if (state.showAutomation) {
      const ay = tracksTop + tracksH;
      ctx.fillStyle = bg2; ctx.fillRect(0, ay, W, autoH);
      ctx.strokeStyle = accent2; ctx.beginPath(); ctx.moveTo(0, ay); ctx.lineTo(W, ay); ctx.stroke();
      const [tbl, key, param] = state.autoTarget.split('|');
      const pts = (store.tables.automation || [])
        .filter(a => a.target_table === tbl && a.target_key === key && a.param === param)
        .sort((a, b) => Number(a.bar) - Number(b.bar));
      ctx.fillStyle = accent2; ctx.font = 'bold 10px ui-monospace, monospace';
      ctx.fillText('AUTOMATION', 10, ay + 16);
      ctx.fillStyle = muted; ctx.font = '10px system-ui, sans-serif';
      ctx.fillText(`${key}.${param}`, 10, ay + 30);
      ctx.fillText('Click curve to add pt', 10, ay + 44);

      const yForVal = val => {
        const v = Number(val);
        let norm = 0.5;
        if (param === 'cutoff') norm = Math.log(Math.max(120, v) / 120) / Math.log(16000 / 120);
        else if (param === 'level') norm = v / 1.2;
        else norm = v;
        return ay + autoH - 6 - Math.max(0, Math.min(1, norm)) * (autoH - 12);
      };

      if (pts.length) {
        ctx.strokeStyle = accent2; ctx.lineWidth = 2;
        ctx.beginPath();
        pts.forEach((p, idx) => {
          const px = leftW + (Number(p.bar) - 1) * barW;
          const py = yForVal(p.value);
          if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        });
        ctx.stroke();
        ctx.lineWidth = 1;
        for (const p of pts) {
          const px = leftW + (Number(p.bar) - 1) * barW;
          const py = yForVal(p.value);
          ctx.fillStyle = accent;
          ctx.beginPath(); ctx.arc(px, py, 4, 0, Math.PI * 2); ctx.fill();
        }
      }
    }

    // 5. Playhead
    const px = leftW + (audio.curBar - 1) * barW;
    ctx.strokeStyle = accent; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke();
    ctx.lineWidth = 1;
  }

  // ==================== DOCK VIEW 1: CHANNEL RACK & STEP LANES ====================
  function renderChannelRack() {
    const wrap = el('div', { className: 'panel-body' });
    const bar = el('div', { style: 'display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;flex-wrap:wrap;' });
    const patSel = el('select', {
      'aria-label': 'Active pattern',
      onChange: e => { state.selectedPattern = e.target.value; render(); }
    }, store.tables.patterns.map(p => {
      const o = el('option', { value: p.pattern, textContent: `${p.name} (${p.steps} steps)` });
      if (p.pattern === state.selectedPattern) o.selected = true;
      return o;
    }));
    const ops = el('div', { style: 'display:flex;gap:5px;flex-wrap:wrap;align-items:center;' }, [
      patSel,
      el('button', { className: 'small', textContent: '+ New Pat', onClick: () => {
        const pid = 'pat_' + String(store.tables.patterns.length + 1);
        store.addRow('patterns', { pattern: pid, name: 'Pattern ' + (store.tables.patterns.length + 1), steps: '16', bars: '1', color: '#38bdf8', about: 'User pattern' }, ['pattern'], `New pattern ${pid}`);
        state.selectedPattern = pid; render();
      } }),
      el('button', { className: 'small', textContent: 'Fill 4s', title: 'Fill selected track every 4 steps', onClick: () => fillPatternTrack(4) }),
      el('button', { className: 'small', textContent: 'Shift R', title: 'Rotate selected track steps right by 1', onClick: () => shiftPatternTrack(1) }),
      el('button', { className: 'small', textContent: 'Seed Rand', title: 'Seeded randomize selected track pattern', onClick: randomizePatternTrack }),
      el('span', { style: 'color:var(--muted);font-size:11px;margin-left:4px;', textContent: 'Euclid:' }),
      el('input', { type: 'number', min: 1, max: 16, value: state.euclidHits, style: 'width:44px;padding:2px 4px;', onChange: e => { state.euclidHits = Number(e.target.value) || 5; } }),
      el('button', { className: 'small active', textContent: 'Apply Euclid', title: 'Generate Euclidean polyrhythm rows for selected track', onClick: applyEuclideanTrack }),
      el('button', { className: 'small danger', textContent: 'Clear Track', onClick: clearPatternTrack }),
    ]);
    bar.appendChild(ops);
    wrap.appendChild(bar);

    const tracks = store.tables.tracks.slice().sort((a, b) => Number(a.order) - Number(b.order));
    const curStep = Math.floor(((audio.curBar - 1) * 16) % 16);
    for (const tr of tracks) {
      const row = el('div', { className: 'step-row' });
      const badge = el('div', { className: 'track-badge' }, [
        el('span', { className: 'swatch', style: `background:${tr.color}` }),
        el('button', {
          className: 'track-name-btn' + (tr.track === state.selectedTrack ? ' sel' : ''),
          textContent: tr.name,
          onClick: () => { state.selectedTrack = tr.track; audio.auditionNote(tr.track, Number(tr.notes_low) || 60, 0.85, 0.25); render(); }
        }),
        el('button', { className: 'small' + (tr.muted === '1' ? ' danger' : ''), textContent: 'M', title: 'Mute track', onClick: () => { store.setCell('tracks', { track: tr.track }, 'muted', tr.muted === '1' ? '0' : '1'); audio.rebuildGraph(); render(); } }),
        el('button', { className: 'small' + (tr.solo === '1' ? ' active' : ''), textContent: 'S', title: 'Solo track', onClick: () => { store.setCell('tracks', { track: tr.track }, 'solo', tr.solo === '1' ? '0' : '1'); audio.rebuildGraph(); render(); } }),
        el('button', { className: 'small' + (tr.swing_opt === '1' ? '' : ' danger'), textContent: 'Sw', title: 'Swing opt-in (tracks.csv swing_opt)', onClick: () => { store.setCell('tracks', { track: tr.track }, 'swing_opt', tr.swing_opt === '1' ? '0' : '1'); render(); } }),
      ]);
      row.appendChild(badge);
      for (let s = 0; s < 16; s++) {
        const hits = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === tr.track && Number(n.step) === s);
        const on = hits.length > 0;
        const vel = on ? Math.max(...hits.map(h => Number(h.velocity) || 0.8)) : 0;
        const btn = el('button', {
          className: 'step-btn' + (Math.floor(s / 4) % 2 ? ' beat-alt' : '') + (on ? ' on' : '') + (audio.playing && curStep === s ? ' playhead' : ''),
          style: on ? `background:${tr.color};opacity:${Math.max(0.42, vel)}` : '',
          title: `${tr.name} step ${s + 1}${on ? ` (${hits.length} note, vel ${vel.toFixed(2)})` : ''}`,
          'data-rack-step': s,
          onPointerDown: () => {
            state.paintMode = !on;
            toggleStep(tr, s, state.paintMode);
          },
          onPointerEnter: e => {
            if (e.buttons === 1 && state.paintMode !== null) toggleStep(tr, s, state.paintMode);
          }
        });
        row.appendChild(btn);
      }
      wrap.appendChild(row);
    }
    window.addEventListener('pointerup', () => { state.paintMode = null; }, { once: true });

    // Per-Step Parameter Bar Lane (velocity | midi | gate | chance | ratchet)
    const laneBox = el('div', { className: 'lane-wrap' });
    const laneHdr = el('div', { style: 'display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;' }, [
      el('span', { style: 'font-weight:700;font-size:11px;', textContent: `Step Parameter Lane · Track: ${state.selectedTrack} (${state.stepLane})` }),
      el('div', { style: 'display:flex;gap:4px;' }, ['velocity', 'midi', 'gate', 'chance', 'ratchet'].map(m =>
        el('button', {
          className: 'small' + (state.stepLane === m ? ' active' : ''),
          textContent: m.toUpperCase(),
          onClick: () => { state.stepLane = m; render(); }
        })
      ))
    ]);
    laneBox.appendChild(laneHdr);
    const lcv = el('canvas', { id: 'step-lane-canvas', width: '1160', height: '76', style: 'width:100%;height:76px;cursor:ns-resize;' });
    lcv.addEventListener('pointerdown', e => {
      const rect = lcv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (lcv.width / rect.width);
      const y = (e.clientY - rect.top) * (lcv.height / rect.height);
      const step = Math.floor(x / (lcv.width / 16));
      const norm = Math.max(0.05, Math.min(1, 1 - y / lcv.height));
      const hit = store.tables.notes.find(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack && Number(n.step) === step);
      if (!hit) return;
      let val;
      if (state.stepLane === 'ratchet') val = String(Math.max(1, Math.min(4, Math.ceil(norm * 4))));
      else if (state.stepLane === 'midi') val = String(Math.round(36 + norm * 48));
      else val = norm.toFixed(2);
      store.setCell('notes', { note_id: hit.note_id }, state.stepLane, val, `${hit.note_id}.${state.stepLane} -> ${val}`);
      drawStepLane();
    });
    laneBox.appendChild(lcv);
    wrap.appendChild(laneBox);
    setTimeout(drawStepLane, 0);
    return wrap;
  }

  function toggleStep(tr, step, wantOn) {
    const existing = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === tr.track && Number(n.step) === step);
    if (wantOn && !existing.length) {
      const nid = 'n' + String(Date.now()).slice(-6) + step;
      const midi = Number(tr.notes_low) || 60;
      store.addRow('notes', { note_id: nid, pattern: state.selectedPattern, track: tr.track, step: String(step), midi: String(midi), dur_steps: '1', velocity: '0.84', gate: '0.85', chance: '1.00', ratchet: '1' }, ['note_id'], `Add ${tr.name} @ step ${step + 1}`);
      audio.auditionNote(tr.track, midi, 0.84, 0.22);
      render();
    } else if (!wantOn && existing.length) {
      const ops = existing.map(h => ({ kind: 'del', table: 'notes', match: { note_id: h.note_id }, row: Object.assign({}, h), index: store.tables.notes.indexOf(h) }));
      store.commitBatch(ops, `Clear ${tr.name} @ step ${step + 1}`);
      render();
    }
  }

  function clearPatternTrack() {
    const hits = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack);
    const ops = hits.map(h => ({ kind: 'del', table: 'notes', match: { note_id: h.note_id }, row: Object.assign({}, h), index: store.tables.notes.indexOf(h) }));
    store.commitBatch(ops, `Clear ${state.selectedTrack} in ${state.selectedPattern}`);
    render();
  }

  function fillPatternTrack(every) {
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    if (!tr) return;
    const ops = [];
    for (let s = 0; s < 16; s += every) {
      if (!store.tables.notes.some(n => n.pattern === state.selectedPattern && n.track === tr.track && Number(n.step) === s)) {
        const nid = 'nf' + String(Date.now()).slice(-5) + s;
        ops.push({ kind: 'add', table: 'notes', match: { note_id: nid }, row: { note_id: nid, pattern: state.selectedPattern, track: tr.track, step: String(s), midi: String(tr.notes_low || 60), dur_steps: '1', velocity: '0.85', gate: '0.85', chance: '1.00', ratchet: '1' } });
      }
    }
    store.commitBatch(ops, `Fill every ${every} on ${tr.name}`);
    render();
  }

  function shiftPatternTrack(delta) {
    const hits = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack);
    const ops = hits.map(h => ({ kind: 'set', table: 'notes', match: { note_id: h.note_id }, col: 'step', oldVal: h.step, newVal: String((Number(h.step) + delta + 16) % 16) }));
    store.commitBatch(ops, `Shift ${state.selectedTrack} right`);
    render();
  }

  function randomizePatternTrack() {
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    if (!tr) return;
    const rnd = window.GroovyAudio.mulberry32(store.getSongNum('seed', 2026) + store.edits.length + 17);
    const hits = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === tr.track);
    const ops = hits.map(h => ({ kind: 'del', table: 'notes', match: { note_id: h.note_id }, row: Object.assign({}, h), index: store.tables.notes.indexOf(h) }));
    const lo = Number(tr.notes_low) || 60, hi = Number(tr.notes_high) || lo;
    for (let s = 0; s < 16; s++) {
      if (rnd() < 0.42) {
        let m = lo + Math.floor(rnd() * (hi - lo + 1));
        if (tr.kind !== 'drum') { while (!inScale(m) && m < hi) m++; }
        const nid = 'nr' + String(Date.now()).slice(-5) + s;
        ops.push({ kind: 'add', table: 'notes', match: { note_id: nid }, row: { note_id: nid, pattern: state.selectedPattern, track: tr.track, step: String(s), midi: String(m), dur_steps: tr.kind === 'drum' ? '1' : '2', velocity: (0.55 + rnd() * 0.4).toFixed(2), gate: '0.85', chance: '1.00', ratchet: '1' } });
      }
    }
    store.commitBatch(ops, `Seeded randomize ${tr.name}`);
    render();
  }

  function applyEuclideanTrack() {
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    if (!tr) return;
    const steps = euclideanPattern(16, state.euclidHits);
    const hits = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === tr.track);
    const ops = hits.map(h => ({ kind: 'del', table: 'notes', match: { note_id: h.note_id }, row: Object.assign({}, h), index: store.tables.notes.indexOf(h) }));
    for (const s of steps) {
      const nid = 'ne' + String(Date.now()).slice(-5) + s;
      ops.push({ kind: 'add', table: 'notes', match: { note_id: nid }, row: { note_id: nid, pattern: state.selectedPattern, track: tr.track, step: String(s), midi: String(tr.notes_low || 60), dur_steps: '1', velocity: s % 4 === 0 ? '0.86' : '0.62', gate: '0.85', chance: '1.00', ratchet: '1' } });
    }
    store.commitBatch(ops, `Euclidean E(${state.euclidHits},16) on ${tr.name}`);
    render();
  }

  function drawStepLane() {
    const cv = document.getElementById('step-lane-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#0e1117';
    ctx.fillRect(0, 0, W, H);
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    const colW = W / 16;
    for (let s = 0; s < 16; s++) {
      ctx.strokeStyle = '#232b3c';
      ctx.strokeRect(s * colW + 1, 1, colW - 2, H - 2);
      const hit = store.tables.notes.find(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack && Number(n.step) === s);
      if (hit) {
        let norm = 0.5, lbl = '';
        if (state.stepLane === 'ratchet') { norm = Number(hit.ratchet) / 4; lbl = 'x' + hit.ratchet; }
        else if (state.stepLane === 'midi') { norm = (Number(hit.midi) - 36) / 48; lbl = midiName(hit.midi); }
        else { norm = Number(hit[state.stepLane]) || 0.8; lbl = Number(norm).toFixed(2); }
        const bh = Math.max(6, Math.min(1, norm) * (H - 18));
        ctx.fillStyle = tr ? tr.color : '#38bdf8';
        ctx.fillRect(s * colW + 6, H - bh - 4, colW - 12, bh);
        ctx.fillStyle = '#e9eef8'; ctx.font = 'bold 9.5px ui-monospace, monospace';
        ctx.fillText(lbl, s * colW + 8, 12);
      }
    }
  }

  // ==================== DOCK VIEW 2: PIANO ROLL ====================
  function renderPianoRoll() {
    const wrap = el('div', { className: 'panel-body', style: 'display:flex;flex-direction:column;gap:6px;' });
    const bar = el('div', { style: 'display:flex;gap:6px;align-items:center;flex-wrap:wrap;' }, [
      el('span', { style: 'font-weight:700;', textContent: 'Track:' }),
      el('select', { onChange: e => { state.selectedTrack = e.target.value; render(); } },
        store.tables.tracks.map(t => { const o = el('option', { value: t.track, textContent: t.name }); if (t.track === state.selectedTrack) o.selected = true; return o; })),
      el('span', { style: 'font-weight:700;', textContent: 'Pattern:' }),
      el('select', { onChange: e => { state.selectedPattern = e.target.value; render(); } },
        store.tables.patterns.map(p => { const o = el('option', { value: p.pattern, textContent: p.name }); if (p.pattern === state.selectedPattern) o.selected = true; return o; })),
      el('select', { 'aria-label': 'Chord stamp type', onChange: e => { state.chordType = e.target.value; } },
        Object.keys(CHORD_INTERVALS).map(k => { const o = el('option', { value: k, textContent: 'Stamp: ' + k }); if (k === state.chordType) o.selected = true; return o; })),
      el('button', { className: 'small', textContent: 'Stamp Chord @ Step 1', onClick: () => {
        const ivs = CHORD_INTERVALS[state.chordType] || [0, 3, 7];
        const ops = ivs.map((iv, idx) => {
          const nid = 'nc' + String(Date.now()).slice(-5) + idx;
          return { kind: 'add', table: 'notes', match: { note_id: nid }, row: { note_id: nid, pattern: state.selectedPattern, track: state.selectedTrack, step: '0', midi: String(57 + iv), dur_steps: '4', velocity: '0.68', gate: '0.92', chance: '1.00', ratchet: '1' } };
        });
        store.commitBatch(ops, `Stamp ${state.chordType} chord on ${state.selectedTrack}`);
        render();
      } }),
      el('button', { className: 'small active', textContent: 'Bake Arp -> Rows', title: 'Arpeggiate current chord notes into 16th note rows', onClick: bakeArpeggio }),
      el('span', { style: 'color:var(--muted);font-size:11px;', textContent: `Scale guide: ${store.getSong('key', 'A')} ${store.getSong('scale', 'minor')} · Click empty to add · Alt/Right-click note to delete` }),
    ]);
    wrap.appendChild(bar);

    const prCv = el('canvas', { id: 'pianoroll-canvas', width: '1220', height: '270', style: 'width:100%;flex:1;min-height:210px;border:1px solid var(--border);border-radius:5px;cursor:crosshair;' });
    attachPianoRollEvents(prCv);
    wrap.appendChild(prCv);
    setTimeout(drawPianoRoll, 0);
    return wrap;
  }

  function bakeArpeggio() {
    const notes = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack);
    const pitches = [...new Set(notes.map(n => Number(n.midi)))].sort((a, b) => a - b);
    const arpPitches = pitches.length ? pitches : [57, 60, 64, 67, 71];
    const ops = notes.map(h => ({ kind: 'del', table: 'notes', match: { note_id: h.note_id }, row: Object.assign({}, h), index: store.tables.notes.indexOf(h) }));
    for (let s = 0; s < 16; s += 2) {
      const m = arpPitches[(s / 2) % arpPitches.length];
      const nid = 'na' + String(Date.now()).slice(-5) + s;
      ops.push({ kind: 'add', table: 'notes', match: { note_id: nid }, row: { note_id: nid, pattern: state.selectedPattern, track: state.selectedTrack, step: String(s), midi: String(m), dur_steps: '2', velocity: '0.72', gate: '0.88', chance: '1.00', ratchet: '1' } });
    }
    store.commitBatch(ops, `Bake Arpeggio (${arpPitches.length} notes) on ${state.selectedTrack}`);
    render();
  }

  function pianoRollBounds() {
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    const lo = tr ? Math.max(24, Number(tr.notes_low) - 2) : 48;
    const hi = tr ? Math.min(96, Math.max(lo + 23, Number(tr.notes_high) + 2)) : 79;
    return { lo, hi, count: hi - lo + 1 };
  }

  function attachPianoRollEvents(cv) {
    const keyW = 64, velH = 44;
    cv.addEventListener('contextmenu', e => e.preventDefault());
    cv.addEventListener('pointerdown', e => {
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (cv.width / rect.width);
      const y = (e.clientY - rect.top) * (cv.height / rect.height);
      const { lo, hi, count } = pianoRollBounds();
      const gridH = cv.height - velH;
      const rowH = gridH / count;
      const stepW = (cv.width - keyW) / 16;

      // Velocity stalk click
      if (y >= gridH && x >= keyW) {
        const step = Math.floor((x - keyW) / stepW);
        const norm = Math.max(0.05, Math.min(1, 1 - (y - gridH - 4) / (velH - 8)));
        const hit = store.tables.notes.find(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack && Number(n.step) === step);
        if (hit) {
          store.setCell('notes', { note_id: hit.note_id }, 'velocity', norm.toFixed(2), `Velocity ${hit.note_id} -> ${norm.toFixed(2)}`);
          drawPianoRoll();
        }
        return;
      }

      const midi = hi - Math.floor(y / rowH);
      if (x < keyW) {
        audio.auditionNote(state.selectedTrack, midi, 0.85, 0.4);
        return;
      }
      const step = Math.max(0, Math.min(15, Math.floor((x - keyW) / stepW)));
      const hit = store.tables.notes.find(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack && Number(n.midi) === midi && step >= Number(n.step) && step < Number(n.step) + Number(n.dur_steps));
      if (hit) {
        if (e.button === 2 || e.altKey) {
          store.deleteRow('notes', { note_id: hit.note_id }, `Delete note ${midiName(midi)}`);
          drawPianoRoll();
          return;
        }
        const endPx = keyW + (Number(hit.step) + Number(hit.dur_steps)) * stepW;
        const isResize = Math.abs(x - endPx) < 10;
        const origStep = Number(hit.step), origMidi = Number(hit.midi), origDur = Number(hit.dur_steps);
        const onMove = ev => {
          const nx = (ev.clientX - rect.left) * (cv.width / rect.width);
          const ny = (ev.clientY - rect.top) * (cv.height / rect.height);
          if (isResize) {
            const nd = Math.max(1, Math.min(16 - origStep, Math.round((nx - (keyW + origStep * stepW)) / stepW)));
            hit.dur_steps = String(nd);
          } else {
            hit.step = String(Math.max(0, Math.min(15, Math.floor((nx - keyW) / stepW))));
            hit.midi = String(Math.max(lo, Math.min(hi, hi - Math.floor(ny / rowH))));
          }
          drawPianoRoll();
        };
        const onUp = () => {
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          const ns = hit.step, nm = hit.midi, nd = hit.dur_steps;
          hit.step = String(origStep); hit.midi = String(origMidi); hit.dur_steps = String(origDur);
          const ops = [];
          if (ns !== String(origStep)) ops.push({ kind: 'set', table: 'notes', match: { note_id: hit.note_id }, col: 'step', oldVal: String(origStep), newVal: ns });
          if (nm !== String(origMidi)) ops.push({ kind: 'set', table: 'notes', match: { note_id: hit.note_id }, col: 'midi', oldVal: String(origMidi), newVal: nm });
          if (nd !== String(origDur)) ops.push({ kind: 'set', table: 'notes', match: { note_id: hit.note_id }, col: 'dur_steps', oldVal: String(origDur), newVal: nd });
          if (ops.length) store.commitBatch(ops, `Edit note ${hit.note_id}`);
          drawPianoRoll();
        };
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
      } else {
        const nid = 'np' + String(Date.now()).slice(-6);
        store.addRow('notes', { note_id: nid, pattern: state.selectedPattern, track: state.selectedTrack, step: String(step), midi: String(midi), dur_steps: '2', velocity: '0.78', gate: '0.88', chance: '1.00', ratchet: '1' }, ['note_id'], `Add ${midiName(midi)} @ step ${step + 1}`);
        audio.auditionNote(state.selectedTrack, midi, 0.78, 0.35);
        drawPianoRoll();
      }
    });
  }

  function drawPianoRoll() {
    const cv = document.getElementById('pianoroll-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    const keyW = 64, velH = 44, gridH = H - velH;
    const { lo, hi, count } = pianoRollBounds();
    const rowH = gridH / count;
    const stepW = (W - keyW) / 16;
    const cs = getComputedStyle(document.documentElement);
    const bg = cs.getPropertyValue('--bg').trim() || '#0e1117';
    const bg2 = cs.getPropertyValue('--bg2').trim() || '#161b24';
    const accent = cs.getPropertyValue('--accent').trim() || '#f59e0b';
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

    // Rows + Scale Highlights + Left Piano Keyboard
    for (let i = 0; i < count; i++) {
      const midi = hi - i;
      const y = i * rowH;
      const isBlack = [1, 3, 6, 8, 10].includes(midi % 12);
      const scaleHit = inScale(midi);
      ctx.fillStyle = scaleHit ? 'rgba(56,189,248,0.075)' : (isBlack ? 'rgba(0,0,0,0.28)' : bg);
      ctx.fillRect(keyW, y, W - keyW, rowH);
      ctx.strokeStyle = 'rgba(255,255,255,0.05)';
      ctx.beginPath(); ctx.moveTo(keyW, y); ctx.lineTo(W, y); ctx.stroke();

      // Piano key
      ctx.fillStyle = isBlack ? '#111827' : '#e2e8f0';
      ctx.fillRect(0, y, keyW - 2, rowH - 0.5);
      if (scaleHit) {
        ctx.fillStyle = '#38bdf8';
        ctx.fillRect(keyW - 6, y + 1, 4, rowH - 2);
      }
      if (midi % 12 === 0 || midi % 12 === 9) {
        ctx.fillStyle = isBlack ? '#f8fafc' : '#0f172a';
        ctx.font = 'bold 9px ui-monospace, monospace';
        ctx.fillText(midiName(midi), 6, y + rowH * 0.78);
      }
    }

    // Step grid
    for (let s = 0; s <= 16; s++) {
      const x = keyW + s * stepW;
      ctx.strokeStyle = s % 4 === 0 ? '#3d4a66' : '#1f2636';
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
    }

    // Velocity lane background
    ctx.fillStyle = bg2; ctx.fillRect(0, gridH, W, velH);
    ctx.strokeStyle = '#3d4a66'; ctx.beginPath(); ctx.moveTo(0, gridH); ctx.lineTo(W, gridH); ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = 'bold 9.5px ui-monospace, monospace';
    ctx.fillText('VEL', 12, gridH + 26);

    // Notes + Velocity stalks
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
    const notes = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === state.selectedTrack);
    for (const n of notes) {
      const midi = Number(n.midi);
      if (midi < lo || midi > hi) continue;
      const y = (hi - midi) * rowH;
      const x = keyW + Number(n.step) * stepW + 1;
      const w = Math.max(8, Number(n.dur_steps) * stepW - 2);
      ctx.fillStyle = tr ? tr.color : '#ec4899';
      ctx.fillRect(x, y + 1, w, rowH - 2);
      ctx.strokeStyle = '#ffffff'; ctx.globalAlpha = 0.5;
      ctx.strokeRect(x + 0.5, y + 1.5, w - 1, rowH - 3);
      ctx.globalAlpha = 1;
      ctx.fillStyle = '#090b10'; ctx.font = 'bold 8.5px ui-monospace, monospace';
      if (w > 26) ctx.fillText(midiName(midi), x + 3, y + rowH * 0.78);

      // Velocity stalk
      const vh = Math.max(4, Number(n.velocity) * (velH - 10));
      ctx.strokeStyle = tr ? tr.color : '#ec4899'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(x + 4, H - 3); ctx.lineTo(x + 4, H - 3 - vh); ctx.stroke();
      ctx.fillStyle = '#ffffff';
      ctx.beginPath(); ctx.arc(x + 4, H - 3 - vh, 3, 0, Math.PI * 2); ctx.fill();
      ctx.lineWidth = 1;
    }

    // Playhead
    if (audio.playing) {
      const stepFloat = ((audio.curBar - 1) * 16) % 16;
      const px = keyW + stepFloat * stepW;
      ctx.strokeStyle = accent; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke();
      ctx.lineWidth = 1;
    }
  }

  // ==================== DOCK VIEW 3: MIXER CONSOLE ====================
  function renderMixer() {
    const body = el('div', { className: 'panel-body', style: 'display:flex;gap:8px;overflow:hidden;' });
    const rack = el('div', { className: 'mixer-rack', style: 'flex:1;' });
    const strips = store.tables.strips.slice().sort((a, b) => Number(a.order) - Number(b.order));
    const ctrlMap = {};
    for (const c of store.tables.controls) ctrlMap[c.control_id] = c;

    for (const s of strips) {
      const stripEl = el('div', { className: `mixer-strip kind-${s.kind}` });
      stripEl.appendChild(el('div', { className: 'strip-hdr' }, [
        el('span', { className: 'swatch', style: `background:${s.color};height:12px;` }),
        el('span', { textContent: s.name, style: 'overflow:hidden;text-overflow:ellipsis;' })
      ]));

      // Insert FX slots
      const fxBox = el('div', { className: 'fx-slots' });
      const sIns = store.tables.inserts.filter(i => i.strip === s.strip).sort((a, b) => Number(a.slot) - Number(b.slot));
      for (const ins of sIns) {
        const pill = el('div', { className: 'fx-pill' + (ins.bypass === '1' ? ' bypassed' : '') }, [
          el('span', { style: 'cursor:pointer;font-weight:600;', textContent: ins.unit, onClick: () => { state.selectedInsert = ins.insert_id; render(); } }),
          el('button', { className: 'small', style: 'padding:0 4px;', textContent: ins.bypass === '1' ? 'Off' : 'On', onClick: () => {
            store.setCell('inserts', { insert_id: ins.insert_id }, 'bypass', ins.bypass === '1' ? '0' : '1', `Bypass ${ins.unit}`);
            audio.rebuildGraph(); render();
          } })
        ]);
        fxBox.appendChild(pill);
      }
      if (!sIns.length) {
        fxBox.appendChild(el('button', { className: 'small', style: 'font-size:10px;opacity:0.7;', textContent: '+ Add FX', onClick: () => {
          const id = 'ins' + String(Date.now()).slice(-4);
          store.addRow('inserts', { insert_id: id, strip: s.strip, slot: '1', unit: 'drive', bypass: '0', params_json: JSON.stringify({ amount: 0.2, tone: 5000 }) }, ['insert_id'], `Add Drive to ${s.name}`);
          state.selectedInsert = id; audio.rebuildGraph(); render();
        } }));
      }
      stripEl.appendChild(fxBox);

      // 3-Band EQ + Pan knobs (from controls.csv)
      const kRow = el('div', { className: 'strip-knobs' });
      for (const cid of ['mx_low', 'mx_mid', 'mx_hi', 'mx_pan']) {
        const c = ctrlMap[cid];
        if (!c) continue;
        kRow.appendChild(makeKnob(c, s[c.param], (nv, done) => {
          store.setCell('strips', { strip: s.strip }, c.param, nv, `${s.name} ${c.label} -> ${nv}`);
          audio.rebuildGraph();
          if (done) render();
        }, { table: 'strips', key: s.strip }));
      }
      // Aux Sends (routes.csv kind === 'send')
      const sends = store.tables.routes.filter(r => r.from_strip === s.strip && r.kind === 'send');
      for (const r of sends) {
        const c = Object.assign({}, ctrlMap.mx_snd, { label: r.to_strip === 'fx_delay' ? 'Echo' : 'Room' });
        kRow.appendChild(makeKnob(c, r.amount, (nv, done) => {
          store.setCell('routes', { route: r.route }, 'amount', nv, `${s.name} -> ${r.to_strip} ${nv}`);
          audio.rebuildGraph();
          if (done) render();
        }, { table: 'routes', key: r.route }));
      }
      stripEl.appendChild(kRow);

      // Vertical Fader + Live Meter
      const fmRow = el('div', { className: 'fader-meter-row' });
      const fader = el('input', {
        type: 'range', className: 'v-fader', min: '0', max: '1.25', step: '0.01', value: s.level,
        'aria-label': `${s.name} level`,
        onInput: e => {
          store.setCell('strips', { strip: s.strip }, 'level', e.target.value, `${s.name} level -> ${e.target.value}`);
          if (s.strip === 'master') store.setCell('song', { param: 'master_volume' }, 'value', e.target.value);
          audio.rebuildGraph();
        }
      });
      const meter = el('div', { className: 'v-meter' }, el('div', { className: 'v-meter-fill', 'data-strip-meter': s.strip }));
      fmRow.appendChild(fader);
      fmRow.appendChild(meter);
      stripEl.appendChild(fmRow);
      stripEl.appendChild(el('div', { className: 'strip-db', 'data-strip-db': s.strip, textContent: `${Number(s.level).toFixed(2)} · -inf dB` }));

      // Master FFT Spectrum
      if (s.strip === 'master') {
        stripEl.appendChild(el('canvas', { id: 'master-fft-canvas', width: '165', height: '56', style: 'width:100%;height:56px;background:var(--bg);border:1px solid var(--border);border-radius:4px;' }));
      }

      // Mute / Solo / Out Bus
      stripEl.appendChild(el('div', { style: 'display:flex;justify-content:center;gap:4px;' }, [
        el('button', { className: 'small' + (s.mute === '1' ? ' danger' : ''), textContent: 'M', onClick: () => { store.setCell('strips', { strip: s.strip }, 'mute', s.mute === '1' ? '0' : '1'); audio.rebuildGraph(); render(); } }),
        el('button', { className: 'small' + (s.solo === '1' ? ' active' : ''), textContent: 'S', onClick: () => { store.setCell('strips', { strip: s.strip }, 'solo', s.solo === '1' ? '0' : '1'); audio.rebuildGraph(); render(); } }),
      ]));
      stripEl.appendChild(el('div', { style: 'font-size:9.5px;color:var(--muted);text-align:center;', textContent: s.out_bus ? '→ ' + s.out_bus : 'OUT 1-2' }));
      rack.appendChild(stripEl);
    }
    body.appendChild(rack);

    // Right Insert FX Inspector Drawer
    const selIns = store.tables.inserts.find(i => i.insert_id === state.selectedInsert);
    if (selIns) {
      const drawer = el('aside', { className: 'fx-drawer' });
      const uInfo = store.tables.units.find(u => u.unit === selIns.unit);
      drawer.appendChild(el('div', { style: 'font-weight:700;color:var(--accent);', textContent: `Insert FX: ${uInfo ? uInfo.name : selIns.unit}` }));
      drawer.appendChild(el('div', { style: 'font-size:11px;color:var(--muted);', textContent: `Strip: ${selIns.strip} · Slot ${selIns.slot} · ${uInfo ? uInfo.about : ''}` }));
      let paramsObj = {};
      try { paramsObj = JSON.parse(selIns.params_json || '{}'); } catch (_) {}
      const fxCtrls = store.tables.controls.filter(c => c.panel === 'insert:' + selIns.unit).sort((a, b) => Number(a.order) - Number(b.order));
      const kGrid = el('div', { className: 'strip-knobs', style: 'gap:8px;' });
      for (const c of fxCtrls) {
        const cur = paramsObj[c.param] !== undefined ? paramsObj[c.param] : c.lo;
        if (c.kind === 'select') {
          const sel = el('select', { onChange: e => {
            paramsObj[c.param] = e.target.value;
            store.setCell('inserts', { insert_id: selIns.insert_id }, 'params_json', JSON.stringify(paramsObj), `${selIns.unit}.${c.param} -> ${e.target.value}`);
            audio.rebuildGraph(); render();
          } }, c.options.split('|').map(o => { const op = el('option', { value: o, textContent: o }); if (o === cur) op.selected = true; return op; }));
          kGrid.appendChild(el('div', { className: 'ctrl-item' }, [el('label', { textContent: c.label }), sel]));
        } else {
          kGrid.appendChild(makeKnob(c, cur, (nv, done) => {
            paramsObj[c.param] = nv;
            store.setCell('inserts', { insert_id: selIns.insert_id }, 'params_json', JSON.stringify(paramsObj), `${selIns.unit}.${c.param} -> ${nv}`);
            audio.rebuildGraph();
            if (done) render();
          }, { table: 'inserts', key: selIns.insert_id }));
        }
      }
      drawer.appendChild(kGrid);
      body.appendChild(drawer);
    }
    return body;
  }

  // ==================== DOCK VIEW 4: INSTRUMENT & SYNTH RACK ====================
  function renderSynth() {
    const body = el('div', { className: 'panel-body' });
    const tr = store.tables.tracks.find(t => t.track === state.selectedTrack) || store.tables.tracks[0];
    const instId = tr.instrument;
    const inst = store.tables.instruments.find(i => i.instrument === instId) || store.tables.instruments[0];
    const pMap = store.getInstParams(instId);

    const topBar = el('div', { style: 'display:flex;align-items:center;gap:10px;margin-bottom:8px;flex-wrap:wrap;' }, [
      el('span', { style: 'font-weight:700;', textContent: 'Track / Instrument:' }),
      el('select', { onChange: e => { state.selectedTrack = e.target.value; render(); } },
        store.tables.tracks.map(t => {
          const ii = store.tables.instruments.find(x => x.instrument === t.instrument);
          const o = el('option', { value: t.track, textContent: `${t.name} — ${ii ? ii.name : t.instrument}` });
          if (t.track === state.selectedTrack) o.selected = true;
          return o;
        })),
      el('span', { style: 'color:var(--muted);font-size:11px;', textContent: `${inst.about} · All dials generated from rows/controls.csv -> rows/params.csv` }),
    ]);
    body.appendChild(topBar);

    const grid = el('div', { className: 'synth-grid' });
    const sections = ['Oscillators', 'Filter', 'Amp ADSR', 'LFO'];
    for (const secName of sections) {
      const card = el('div', { className: 'synth-card' });
      card.appendChild(el('h4', { textContent: secName }));
      const row = el('div', { className: 'synth-controls-flex' });
      const ctrls = store.tables.controls.filter(c => c.panel === 'synth' && c.section === secName).sort((a, b) => Number(a.order) - Number(b.order));
      for (const c of ctrls) {
        const cur = pMap[c.param] !== undefined ? pMap[c.param] : c.lo;
        if (c.kind === 'select') {
          const sel = el('select', { onChange: e => {
            store.setCell('params', { instrument: instId, param: c.param }, 'value', e.target.value, `${inst.name}.${c.param} -> ${e.target.value}`);
            render();
          } }, c.options.split('|').map(opt => { const o = el('option', { value: opt, textContent: opt }); if (opt === cur) o.selected = true; return o; }));
          row.appendChild(el('div', { className: 'ctrl-item', title: c.tip }, [el('label', { textContent: c.label }), sel]));
        } else {
          row.appendChild(makeKnob(c, cur, (nv, done) => {
            store.setCell('params', { instrument: instId, param: c.param }, 'value', String(nv), `${inst.name}.${c.label} -> ${nv}`);
            if (done) render();
          }, { table: 'params', key: instId }));
        }
      }
      card.appendChild(row);
      if (secName === 'Filter') {
        card.appendChild(el('canvas', { id: 'filter-curve-canvas', width: '540', height: '48', style: 'width:100%;height:48px;margin-top:4px;background:var(--bg);border:1px solid var(--border);border-radius:4px;' }));
      } else if (secName === 'Amp ADSR') {
        const acv = el('canvas', { id: 'adsr-curve-canvas', width: '540', height: '48', title: 'Drag horizontally/vertically to sculpt Attack, Decay and Sustain', style: 'width:100%;height:48px;margin-top:4px;background:var(--bg);border:1px solid var(--border);border-radius:4px;cursor:ew-resize;' });
        acv.addEventListener('pointerdown', e => {
          const rect = acv.getBoundingClientRect();
          const upd = ev => {
            const nx = Math.max(0.02, Math.min(0.95, (ev.clientX - rect.left) / rect.width));
            const ny = Math.max(0.0, Math.min(1.0, 1 - (ev.clientY - rect.top) / rect.height));
            if (nx < 0.28) store.setCell('params', { instrument: instId, param: 'amp_a' }, 'value', (nx * 1.2).toFixed(3));
            else if (nx < 0.65) {
              store.setCell('params', { instrument: instId, param: 'amp_d' }, 'value', ((nx - 0.2) * 1.8).toFixed(3));
              store.setCell('params', { instrument: instId, param: 'amp_s' }, 'value', ny.toFixed(2));
            } else {
              store.setCell('params', { instrument: instId, param: 'amp_r' }, 'value', ((1 - nx) * 2.5 + 0.05).toFixed(3));
            }
            drawAdsrCurve(store.getInstParams(instId));
          };
          upd(e);
          const up = () => { window.removeEventListener('pointermove', upd); window.removeEventListener('pointerup', up); render(); };
          window.addEventListener('pointermove', upd);
          window.addEventListener('pointerup', up);
        });
        card.appendChild(acv);
      } else if (secName === 'LFO') {
        card.appendChild(el('canvas', { id: 'osc-scope-canvas', width: '540', height: '48', style: 'width:100%;height:48px;margin-top:4px;background:var(--bg);border:1px solid var(--border);border-radius:4px;' }));
      }
      grid.appendChild(card);
    }
    body.appendChild(grid);

    // Playable 2-Octave Keyboard (C3..B4 or C4..B5)
    const baseMidi = tr.kind === 'bass' ? 36 : 60;
    const kbd = el('div', { className: 'kbd-wrap', role: 'group', 'aria-label': 'On-screen playable keyboard' });
    const whiteOffs = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21, 23];
    const blackOffs = [[1, 0.7], [3, 1.7], [6, 3.7], [8, 4.7], [10, 5.7], [13, 7.7], [15, 8.7], [18, 10.7], [20, 11.7], [22, 12.7]];
    const pressNote = midi => {
      audio.auditionNote(tr.track, midi, 0.88, 0.45);
      if (state.recording) {
        const step = Math.floor(((audio.curBar - 1) * 16) % 16);
        const nid = 'nrec' + String(Date.now()).slice(-5);
        store.addRow('notes', { note_id: nid, pattern: state.selectedPattern, track: tr.track, step: String(step), midi: String(midi), dur_steps: '2', velocity: '0.86', gate: '0.90', chance: '1.00', ratchet: '1' }, ['note_id'], `Record ${midiName(midi)} @ step ${step + 1}`);
      }
    };
    for (const off of whiteOffs) {
      const m = baseMidi + off;
      kbd.appendChild(el('div', { className: 'white-key', 'data-key-midi': m, textContent: midiName(m), onPointerDown: () => pressNote(m) }));
    }
    for (const [off, pos] of blackOffs) {
      const m = baseMidi + off;
      kbd.appendChild(el('div', { className: 'black-key', 'data-key-midi': m, style: `left:${(pos / 14) * 100}%;`, textContent: midiName(m), onPointerDown: e => { e.stopPropagation(); pressNote(m); } }));
    }
    body.appendChild(kbd);
    setTimeout(() => { drawFilterCurve(pMap); drawAdsrCurve(pMap); }, 0);
    return body;
  }

  function drawFilterCurve(pMap) {
    const cv = document.getElementById('filter-curve-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#0e1117';
    ctx.fillRect(0, 0, W, H);
    const fType = pMap.filter_type || 'lowpass';
    const fc = Number(pMap.cutoff) || 1800;
    const Q = Math.max(0.5, Number(pMap.res) || 1.2);
    ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2;
    ctx.beginPath();
    for (let x = 0; x < W; x++) {
      const f = 30 * Math.pow(18000 / 30, x / W);
      const r = f / fc;
      let mag = 1;
      if (fType === 'lowpass') mag = 1 / Math.sqrt(Math.pow(1 - r * r, 2) + Math.pow(r / Q, 2));
      else if (fType === 'highpass') mag = (r * r) / Math.sqrt(Math.pow(1 - r * r, 2) + Math.pow(r / Q, 2));
      else mag = (r / Q) / Math.sqrt(Math.pow(1 - r * r, 2) + Math.pow(r / Q, 2));
      const db = Math.max(-24, Math.min(14, 20 * Math.log10(Math.max(0.01, mag))));
      const y = H - ((db + 24) / 38) * (H - 8) - 4;
      if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = '10px ui-monospace, monospace';
    ctx.fillText(`${fType.toUpperCase()} · ${Math.round(fc)} Hz · Q=${Q.toFixed(1)}`, 8, 14);
  }

  function drawAdsrCurve(pMap) {
    const cv = document.getElementById('adsr-curve-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#0e1117';
    ctx.fillRect(0, 0, W, H);
    const a = Number(pMap.amp_a) || 0.01, d = Number(pMap.amp_d) || 0.2, s = Number(pMap.amp_s) || 0.5, r = Number(pMap.amp_r) || 0.2;
    const tot = a + d + 0.35 + r;
    const xA = (a / tot) * (W - 20) + 10;
    const xD = ((a + d) / tot) * (W - 20) + 10;
    const xS = ((a + d + 0.35) / tot) * (W - 20) + 10;
    const xR = W - 10;
    const yS = H - 8 - s * (H - 22);
    ctx.fillStyle = 'rgba(245, 158, 11, 0.16)';
    ctx.beginPath();
    ctx.moveTo(10, H - 8); ctx.lineTo(xA, 14); ctx.lineTo(xD, yS); ctx.lineTo(xS, yS); ctx.lineTo(xR, H - 8); ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = '#f59e0b'; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = '10px ui-monospace, monospace';
    ctx.fillText(`A ${(a * 1000).toFixed(0)}ms · D ${(d * 1000).toFixed(0)}ms · S ${Math.round(s * 100)}% · R ${(r * 1000).toFixed(0)}ms`, 8, 14);
  }

  // ==================== DOCK VIEW 5: ROUTING GRAPH & GROOVE ORBIT ====================
  function renderRouting() {
    const body = el('div', { className: 'panel-body', style: 'display:flex;flex-direction:column;gap:6px;' });
    const bar = el('div', { style: 'display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;' }, [
      el('div', { style: 'display:flex;gap:5px;' }, [
        el('button', { className: 'small' + (state.routingMode === 'graph' ? ' active' : ''), textContent: 'Signal Flow Ribbons (routes.csv)', onClick: () => { state.routingMode = 'graph'; render(); } }),
        el('button', { className: 'small' + (state.routingMode === 'orbit' ? ' active' : ''), textContent: 'Groove Orbit (Polyrhythm Motion)', onClick: () => { state.routingMode = 'orbit'; render(); } }),
      ]),
      el('div', { style: 'display:flex;gap:6px;align-items:center;' }, [
        el('span', { style: 'font-size:11px;color:var(--muted);', textContent: state.patchFrom ? `Patching from [${state.patchFrom}] — click destination strip` : 'Click any strip then another to patch a send route (R23 blocks cycles!)' }),
        el('button', { className: 'small danger', textContent: 'Test Cycle Refusal (R23)', title: 'Attempt circular bus_drums -> kick route to prove R23 safety gate', onClick: () => {
          store.addRow('routes', { route: 'r_bad', from_strip: 'bus_drums', to_strip: 'kick', kind: 'send', amount: '0.5', pre_fader: '0' }, ['route'], 'Cycle test bus_drums->kick');
          render();
        } })
      ])
    ]);
    body.appendChild(bar);
    const cv = el('canvas', { id: 'routing-canvas', width: '1220', height: '275', style: 'width:100%;flex:1;min-height:220px;border:1px solid var(--border);border-radius:6px;cursor:pointer;' });
    cv.addEventListener('click', e => {
      if (state.routingMode !== 'graph') return;
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (cv.width / rect.width);
      const y = (e.clientY - rect.top) * (cv.height / rect.height);
      const pos = routingLayout(cv.width, cv.height);
      for (const [id, p] of Object.entries(pos)) {
        if (x >= p.x && x <= p.x + p.w && y >= p.y && y <= p.y + p.h) {
          if (!state.patchFrom) {
            state.patchFrom = id;
          } else if (state.patchFrom === id) {
            state.patchFrom = null;
          } else {
            const rid = 's' + String(Date.now()).slice(-4);
            store.addRow('routes', { route: rid, from_strip: state.patchFrom, to_strip: id, kind: 'send', amount: '0.30', pre_fader: '0' }, ['route'], `Patch ${state.patchFrom} -> ${id}`);
            state.patchFrom = null;
            audio.rebuildGraph();
          }
          render();
          return;
        }
      }
    });
    body.appendChild(cv);
    setTimeout(drawRouting, 0);
    return body;
  }

  function routingLayout(W, H) {
    const pos = {};
    const tracks = store.tables.strips.filter(s => s.kind === 'track');
    const buses = store.tables.strips.filter(s => s.kind === 'bus');
    const rets = store.tables.strips.filter(s => s.kind === 'return');
    const mst = store.tables.strips.filter(s => s.kind === 'master');
    const placeCol = (list, cx, w) => {
      const gap = (H - 24) / Math.max(1, list.length);
      list.forEach((s, i) => { pos[s.strip] = { x: cx, y: 12 + i * gap + (gap - 26) / 2, w, h: 26, strip: s }; });
    };
    placeCol(tracks, 40, 145);
    placeCol(buses, W * 0.36, 150);
    placeCol(rets, W * 0.62, 150);
    placeCol(mst, W - 185, 145);
    return pos;
  }

  function drawRouting() {
    const cv = document.getElementById('routing-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    const cs = getComputedStyle(document.documentElement);
    ctx.fillStyle = cs.getPropertyValue('--bg').trim() || '#0e1117';
    ctx.fillRect(0, 0, W, H);

    if (state.routingMode === 'orbit') {
      const cx = W / 2, cy = H / 2, maxR = Math.min(W, H) * 0.44;
      const tracks = store.tables.tracks.slice().sort((a, b) => Number(a.order) - Number(b.order));
      const hits = audio.getRecentHits(300);
      const stepFloat = ((audio.curBar - 1) * 16) % 16;
      const sweepAng = (stepFloat / 16) * Math.PI * 2 - Math.PI / 2;
      // Radial step spokes
      for (let s = 0; s < 16; s++) {
        const ang = (s / 16) * Math.PI * 2 - Math.PI / 2;
        ctx.strokeStyle = s % 4 === 0 ? '#3d4a66' : '#1b2232';
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(ang) * maxR, cy + Math.sin(ang) * maxR); ctx.stroke();
      }
      // Track orbits & polygon geometry
      tracks.forEach((tr, idx) => {
        const r = 24 + (idx / Math.max(1, tracks.length - 1)) * (maxR - 28);
        ctx.strokeStyle = 'rgba(255,255,255,0.08)';
        ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
        const notes = store.tables.notes.filter(n => n.pattern === state.selectedPattern && n.track === tr.track);
        const steps = [...new Set(notes.map(n => Number(n.step)))].sort((a, b) => a - b);
        if (steps.length >= 2) {
          ctx.strokeStyle = tr.color; ctx.globalAlpha = 0.45; ctx.lineWidth = 1.6;
          ctx.beginPath();
          steps.forEach((s, k) => {
            const ang = (s / 16) * Math.PI * 2 - Math.PI / 2;
            const px = cx + Math.cos(ang) * r, py = cy + Math.sin(ang) * r;
            if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
          });
          ctx.closePath(); ctx.stroke(); ctx.globalAlpha = 1; ctx.lineWidth = 1;
        }
        for (const s of steps) {
          const ang = (s / 16) * Math.PI * 2 - Math.PI / 2;
          const px = cx + Math.cos(ang) * r, py = cy + Math.sin(ang) * r;
          ctx.fillStyle = tr.color;
          ctx.beginPath(); ctx.arc(px, py, 4, 0, Math.PI * 2); ctx.fill();
        }
        const liveHit = hits.find(h => h.track === tr.track);
        if (liveHit) {
          const hx = cx + Math.cos(sweepAng) * r, hy = cy + Math.sin(sweepAng) * r;
          ctx.strokeStyle = tr.color; ctx.lineWidth = 2.5;
          ctx.beginPath(); ctx.arc(hx, hy, reducedMotion ? 6 : 11, 0, Math.PI * 2); ctx.stroke();
          ctx.lineWidth = 1;
        }
      });
      // Rotating playhead hand
      ctx.strokeStyle = '#f59e0b'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(sweepAng) * (maxR + 6), cy + Math.sin(sweepAng) * (maxR + 6)); ctx.stroke();
      ctx.fillStyle = '#94a3b8'; ctx.font = 'bold 11px ui-monospace, monospace';
      ctx.fillText(`GROOVE ORBIT · Pattern: ${state.selectedPattern} · Euclidean Polyrhythm Geometry`, 14, 20);
      return;
    }

    // Signal-Flow Node & Ribbon Graph
    const pos = routingLayout(W, H);
    const phase = (performance.now() / 1000) % 1;
    for (const r of store.tables.routes) {
      const a = pos[r.from_strip], b = pos[r.to_strip];
      if (!a || !b) continue;
      const x1 = a.x + a.w, y1 = a.y + a.h / 2;
      const x2 = b.x, y2 = b.y + b.h / 2;
      const mx = (x1 + x2) / 2;
      const lvl = state.lastMeters.levels[r.from_strip] || 0;
      ctx.strokeStyle = r.kind === 'send' ? '#38bdf8' : a.strip.color;
      ctx.globalAlpha = r.kind === 'send' ? 0.55 : 0.72;
      ctx.lineWidth = Math.max(1.5, Number(r.amount) * 4.5 + lvl * 3);
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.bezierCurveTo(mx, y1, mx, y2, x2, y2); ctx.stroke();
      ctx.globalAlpha = 1; ctx.lineWidth = 1;

      // Energy pulse bead along curve while playing
      if (audio.playing && !reducedMotion && lvl > 0.03) {
        const t = phase;
        const inv = 1 - t;
        const bx = inv * inv * inv * x1 + 3 * inv * inv * t * mx + 3 * inv * t * t * mx + t * t * t * x2;
        const by = inv * inv * inv * y1 + 3 * inv * inv * t * y1 + 3 * inv * t * t * y2 + t * t * t * y2;
        ctx.fillStyle = '#ffffff';
        ctx.beginPath(); ctx.arc(bx, by, 3.2, 0, Math.PI * 2); ctx.fill();
      }
    }

    for (const [id, p] of Object.entries(pos)) {
      const lvl = state.lastMeters.levels[id] || 0;
      ctx.fillStyle = cs.getPropertyValue('--bg2').trim() || '#161b24';
      ctx.fillRect(p.x, p.y, p.w, p.h);
      ctx.fillStyle = p.strip.color;
      ctx.fillRect(p.x, p.y, 5, p.h);
      ctx.strokeStyle = state.patchFrom === id ? '#f59e0b' : (lvl > 0.1 ? p.strip.color : '#2b3447');
      ctx.lineWidth = state.patchFrom === id ? 2.5 : 1.2;
      ctx.strokeRect(p.x, p.y, p.w, p.h);
      ctx.lineWidth = 1;
      ctx.fillStyle = cs.getPropertyValue('--text').trim() || '#e9eef8';
      ctx.font = 'bold 11px system-ui, sans-serif';
      ctx.fillText(p.strip.name, p.x + 11, p.y + 17);
      // Mini level meter inside node
      ctx.fillStyle = '#22c55e';
      ctx.fillRect(p.x + p.w - 36, p.y + 9, Math.round(lvl * 30), 8);
    }
  }

  // ==================== DOCK VIEW 6: ROWS, SNAPSHOTS & INSIGHTS ====================
  function renderRowsAndInsights() {
    const body = el('div', { className: 'panel-body' });
    const grid = el('div', { className: 'rows-grid' });

    // Left: Live CSV Table Inspector
    const left = el('div', { className: 'rows-card' });
    const tblNames = Object.keys(store.tables).sort();
    const hdr = el('div', { style: 'display:flex;gap:6px;align-items:center;flex-wrap:wrap;' }, [
      el('strong', { textContent: 'CSV Table:' }),
      el('select', { onChange: e => { state.selectedTable = e.target.value; render(); } },
        tblNames.map(tn => { const o = el('option', { value: tn, textContent: `${tn}.csv (${store.tables[tn].length})` }); if (tn === state.selectedTable) o.selected = true; return o; })),
      el('input', { type: 'text', placeholder: 'Filter rows...', value: state.tableFilter, style: 'flex:1;min-width:110px;', onInput: e => { state.tableFilter = e.target.value; render(); } }),
      el('button', { className: 'small', textContent: 'Replay Edits', title: 'Rebuild song from base state through edit ledger', onClick: () => { store.replayFromEmpty(); audio.rebuildGraph(); render(); } }),
    ]);
    left.appendChild(hdr);

    const rows = store.tables[state.selectedTable] || [];
    const cols = store.headers[state.selectedTable] || (rows[0] ? Object.keys(rows[0]) : []);
    const q = state.tableFilter.trim().toLowerCase();
    const filtered = q ? rows.filter(r => Object.values(r).some(v => String(v).toLowerCase().includes(q))) : rows;
    const tWrap = el('div', { className: 'csv-table-wrap' });
    const tbl = el('table', { className: 'data-tbl' });
    tbl.appendChild(el('thead', {}, el('tr', {}, cols.map(c => el('th', { textContent: c })))));
    const tb = el('tbody');
    for (const r of filtered.slice(0, 120)) {
      tb.appendChild(el('tr', {}, cols.map(c => {
        const val = r[c] !== undefined ? String(r[c]) : '';
        const cls = (state.selectedTable === 'scorecard' && c === 'ours') ? `badge-${val}` : '';
        return el('td', { className: cls, textContent: val });
      })));
    }
    tbl.appendChild(tb);
    tWrap.appendChild(tbl);
    left.appendChild(tWrap);
    grid.appendChild(left);

    // Right: Bramble's Row-Diff Mix Snapshots + Song Data Charts
    const right = el('div', { className: 'rows-card', style: 'gap:8px;overflow:auto;' });
    const snapIds = [...new Set((store.tables.snapshots || []).map(r => r.snapshot))];
    right.appendChild(el('div', { style: 'font-weight:700;color:var(--accent);', textContent: 'A/B/C Row-Diff Mix Snapshots (rows/snapshots.csv)' }));
    const snapBtns = el('div', { style: 'display:flex;gap:5px;flex-wrap:wrap;' });
    for (const sid of snapIds) {
      const first = store.tables.snapshots.find(r => r.snapshot === sid);
      snapBtns.appendChild(el('button', {
        className: 'small' + (state.selectedSnapshot === sid ? ' active' : ''),
        textContent: first ? first.label : sid,
        onClick: () => { state.selectedSnapshot = sid; render(); }
      }));
    }
    snapBtns.appendChild(el('button', { className: 'small primary', textContent: 'Apply Selected Snapshot', onClick: () => {
      store.applySnapshot(state.selectedSnapshot); audio.rebuildGraph(); render();
    } }));
    right.appendChild(snapBtns);

    // Diff preview table
    const diff = store.getSnapshotDiff(state.selectedSnapshot);
    const dtbl = el('table', { className: 'data-tbl' });
    dtbl.appendChild(el('thead', {}, el('tr', {}, ['Table', 'Row', 'Param', 'Current', 'Target'].map(h => el('th', { textContent: h })))));
    const dtb = el('tbody');
    for (const d of diff) {
      dtb.appendChild(el('tr', { className: d.changed ? 'diff-changed' : '' }, [
        el('td', { textContent: d.table }),
        el('td', { textContent: d.key }),
        el('td', { textContent: d.param }),
        el('td', { textContent: d.current }),
        el('td', { style: 'font-weight:700;color:var(--accent);', textContent: d.target }),
      ]));
    }
    dtbl.appendChild(dtb);
    right.appendChild(dtbl);

    // Song Insight Chart Canvas (Notes per Bar + Track Density)
    right.appendChild(el('div', { style: 'font-weight:700;color:var(--accent2);margin-top:4px;', textContent: 'Song Data Insights: Event Density per Bar (compiled from CSV rows)' }));
    right.appendChild(el('canvas', { id: 'insights-chart-canvas', width: '480', height: '105', style: 'width:100%;height:105px;background:var(--bg);border:1px solid var(--border);border-radius:4px;' }));
    grid.appendChild(right);
    body.appendChild(grid);
    setTimeout(drawInsightsChart, 0);
    return body;
  }

  function drawInsightsChart() {
    const cv = document.getElementById('insights-chart-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#0e1117';
    ctx.fillRect(0, 0, W, H);
    const comp = window.GroovyAudio.compileEvents(store.tables, { mode: 'song' });
    const bars = comp.totalBars;
    const counts = new Array(bars).fill(0);
    for (const e of comp.events) {
      const b = Math.min(bars - 1, Math.max(0, Math.floor(e.bar - 1)));
      counts[b]++;
    }
    const maxC = Math.max(1, ...counts);
    const bw = (W - 24) / bars;
    counts.forEach((c, i) => {
      const bh = (c / maxC) * (H - 28);
      ctx.fillStyle = i >= 8 && i <= 13 ? '#ec4899' : (i === 6 || i === 7 ? '#f59e0b' : '#38bdf8');
      ctx.fillRect(12 + i * bw + 2, H - 18 - bh, Math.max(4, bw - 4), bh);
      ctx.fillStyle = '#94a3b8'; ctx.font = '9px ui-monospace, monospace';
      ctx.fillText(String(i + 1), 12 + i * bw + 4, H - 5);
    });
    ctx.fillStyle = '#e9eef8'; ctx.font = '10px ui-monospace, monospace';
    ctx.fillText(`Total: ${comp.events.length} events · ${bars} bars · ${comp.songSec.toFixed(1)}s @ ${comp.bpm} BPM`, 12, 12);
  }

  // ==================== MAIN RENDER & ANIMATION LOOP ====================
  function render() {
    document.documentElement.setAttribute('data-theme', store.getSong('theme', 'studio-dark'));
    app.textContent = '';

    // Sound-off gate banner
    const soundOn = store.getSong('sound_enabled', '0') === '1';
    app.appendChild(el('div', { className: 'sound-banner' + (soundOn ? ' hidden' : ''), role: 'status' }, [
      el('span', { textContent: 'Sound starts OFF (remembered mute). Click Enable Audio or press Space to play Midnight Ledger from CSV rows.' }),
      el('button', { className: 'primary small', textContent: 'Enable Audio & Play', onClick: () => {
        try { localStorage.setItem('groovy-row-studio-sound', '1'); } catch (_) {}
        audio.start(1.0, state.selectedPattern); render();
      } })
    ]));

    app.appendChild(renderTransport());

    const preset = store.getSong('workspace_preset', 'hybrid');
    const ws = el('main', { id: 'main-workspace', className: `workspace preset-${preset}` });
    ws.appendChild(renderArrangementPanel());

    // Dock Views driven by rows/views.csv
    const dock = el('section', { className: 'dock-section' });
    const dockViews = (store.tables.views || []).filter(v => v.area === 'dock').sort((a, b) => Number(a.order) - Number(b.order));
    const tabBar = el('div', { className: 'view-tabs' });
    const tabList = el('div', { className: 'tab-list', role: 'tablist', 'aria-label': 'Studio Views' });
    for (const v of dockViews) {
      const sel = state.activeDock === v.view;
      tabList.appendChild(el('button', {
        className: 'view-tab', role: 'tab', 'aria-selected': String(sel),
        title: `${v.about} (Logic: ${v.logic_equiv} · FL: ${v.fl_equiv})`,
        onClick: () => { state.activeDock = v.view; render(); }
      }, [
        el('span', { textContent: v.title }),
        el('span', { className: 'kbd', textContent: `[${v.shortcut}]` })
      ]));
    }
    const activeViewMeta = dockViews.find(v => v.view === state.activeDock);
    tabBar.appendChild(tabList);
    if (activeViewMeta) {
      tabBar.appendChild(el('span', { style: 'font-size:11px;color:var(--muted);', textContent: `Logic: ${activeViewMeta.logic_equiv} · FL: ${activeViewMeta.fl_equiv}` }));
    }
    dock.appendChild(tabBar);

    if (state.activeDock === 'rack') dock.appendChild(renderChannelRack());
    else if (state.activeDock === 'pianoroll') dock.appendChild(renderPianoRoll());
    else if (state.activeDock === 'mixer') dock.appendChild(renderMixer());
    else if (state.activeDock === 'synth') dock.appendChild(renderSynth());
    else if (state.activeDock === 'routing') dock.appendChild(renderRouting());
    else dock.appendChild(renderRowsAndInsights());

    ws.appendChild(dock);
    app.appendChild(ws);

    // Live Row Lens Footer
    const l = store.lens;
    const isRefused = l.key === 'HELD';
    app.appendChild(el('footer', { className: 'row-lens', role: 'contentinfo' }, [
      el('span', { id: 'row-lens-text' }, [
        'ROW LENS: ',
        el('strong', { textContent: `${l.table}.csv` }),
        ` [${l.key}] · ${l.col}: `,
        el('span', { className: isRefused ? 'lens-refused' : 'lens-change', textContent: l.oldVal !== '' ? `${l.oldVal} → ${l.newVal}` : l.newVal }),
        l.note ? ` — ${l.note}` : ''
      ]),
      el('span', { textContent: `${Object.keys(store.tables).length} CSV tables · ${store.edits.length} edits · 0 external plugins` })
    ]));

    drawArrange();
  }

  function updateLiveMeters() {
    state.lastMeters = audio.getMeters();
    const mstLvl = state.lastMeters.levels.master || 0;
    const fill = document.getElementById('master-meter-fill');
    const txt = document.getElementById('master-meter-txt');
    if (fill) fill.style.width = `${Math.round(mstLvl * 100)}%`;
    if (txt) {
      const db = mstLvl > 0.001 ? (20 * Math.log10(mstLvl)).toFixed(1) : '-inf';
      txt.textContent = `MST ${db} dB · GR ${state.lastMeters.limiterGr.toFixed(1)}`;
    }
    // Strip meters + numeric dB fallback
    document.querySelectorAll('[data-strip-meter]').forEach(elM => {
      const id = elM.getAttribute('data-strip-meter');
      const v = state.lastMeters.levels[id] || 0;
      elM.style.height = `${Math.round(v * 100)}%`;
      const dbEl = document.querySelector(`[data-strip-db="${id}"]`);
      if (dbEl) {
        const st = store.tables.strips.find(x => x.strip === id);
        const db = v > 0.001 ? (20 * Math.log10(v)).toFixed(0) : '-inf';
        dbEl.textContent = `${st ? Number(st.level).toFixed(2) : ''} · ${db} dB`;
      }
    });
    // Live Oscilloscope in Synth view
    const scCv = document.getElementById('osc-scope-canvas');
    if (scCv) {
      const sctx = scCv.getContext('2d');
      const W = scCv.width, H = scCv.height;
      sctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#0e1117';
      sctx.fillRect(0, 0, W, H);
      sctx.strokeStyle = '#22c55e'; sctx.lineWidth = 1.6;
      sctx.beginPath();
      const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
      const pMap = tr ? store.getInstParams(tr.instrument) : {};
      const w1 = pMap.osc_wave || 'triangle';
      for (let x = 0; x < W; x++) {
        const ph = (x / W) * 4 * Math.PI * 2;
        let yv = Math.sin(ph);
        if (w1 === 'sawtooth') yv = 2 * ((ph / (2 * Math.PI)) % 1) - 1;
        else if (w1 === 'square') yv = Math.sin(ph) >= 0 ? 0.85 : -0.85;
        else if (w1 === 'triangle') yv = (2 / Math.PI) * Math.asin(Math.sin(ph));
        const y = H / 2 - yv * (H * 0.36);
        if (x === 0) sctx.moveTo(x, y); else sctx.lineTo(x, y);
      }
      sctx.stroke();
      sctx.fillStyle = '#94a3b8'; sctx.font = '9.5px ui-monospace, monospace';
      sctx.fillText(`OSCILLOSCOPE · ${w1.toUpperCase()} + ${(pMap.osc2_wave || 'sine').toUpperCase()}`, 8, 12);
    }
    // Master FFT
    const fftCv = document.getElementById('master-fft-canvas');
    if (fftCv && state.lastMeters.fft) {
      const ctx = fftCv.getContext('2d');
      const W = fftCv.width, H = fftCv.height;
      ctx.fillStyle = '#0e1117'; ctx.fillRect(0, 0, W, H);
      const bins = state.lastMeters.fft;
      const bw = W / 32;
      for (let i = 0; i < 32; i++) {
        const v = bins[i] / 255;
        ctx.fillStyle = i < 8 ? '#6366f1' : (i < 20 ? '#38bdf8' : '#f59e0b');
        ctx.fillRect(i * bw + 1, H - v * H, bw - 2, v * H);
      }
    }
    // Light up keyboard keys during playback
    const recent = audio.getRecentHits(200);
    document.querySelectorAll('[data-key-midi]').forEach(k => {
      const m = Number(k.getAttribute('data-key-midi'));
      const lit = recent.some(h => h.track === state.selectedTrack && h.midi === m);
      k.classList.toggle('lit', lit);
    });
  }

  function animLoop() {
    const lcd = document.getElementById('lcd-clock');
    if (lcd) lcd.textContent = formatBarBeat(audio.curBar);
    updateLiveMeters();
    drawArrange();
    if (state.activeDock === 'pianoroll') drawPianoRoll();
    else if (state.activeDock === 'routing') drawRouting();
    requestAnimationFrame(animLoop);
  }

  // Global keyboard shortcuts driven by shortcuts.csv + Musical QWERTY typing
  const QWERTY_MAP = { a: 0, w: 1, s: 2, e: 3, d: 4, f: 5, t: 6, g: 7, y: 8, h: 9, u: 10, j: 11, k: 12 };
  window.addEventListener('keydown', e => {
    if (e.target && ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName)) return;
    if (e.code === 'Space') { e.preventDefault(); if (audio.playing) audio.stop(false); else audio.start(audio.curBar, state.selectedPattern); render(); return; }
    if (e.key === 'Enter') { e.preventDefault(); audio.seek(1.0); render(); return; }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); if (store.undo()) { audio.rebuildGraph(); render(); } return; }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); if (store.redo()) { audio.rebuildGraph(); render(); } return; }
    if (e.key === '?') { e.preventDefault(); openHelpDialog(); return; }
    if (e.key.toLowerCase() === 't' && !e.ctrlKey) { handleTapTempo(); return; }
    if (e.key.toLowerCase() === 'l') { store.setCell('song', { param: 'loop' }, 'value', store.getSong('loop', '0') === '1' ? '0' : '1'); render(); return; }
    if (e.key.toLowerCase() === 'm') { store.setCell('song', { param: 'mode' }, 'value', store.getSong('mode', 'song') === 'song' ? 'pattern' : 'song'); render(); return; }
    if (e.key.toLowerCase() === 'k') { store.setCell('song', { param: 'metronome' }, 'value', store.getSong('metronome', '0') === '1' ? '0' : '1'); render(); return; }
    if (e.key.toLowerCase() === 's' && state.activeDock !== 'synth') { splitSelectedClip(); return; }
    const vMatch = store.tables.views.find(v => v.shortcut === e.key && v.area === 'dock');
    if (vMatch) { state.activeDock = vMatch.view; render(); return; }
    if ((state.activeDock === 'synth' || state.activeDock === 'pianoroll') && QWERTY_MAP[e.key.toLowerCase()] !== undefined) {
      const tr = store.tables.tracks.find(t => t.track === state.selectedTrack);
      const base = tr && tr.kind === 'bass' ? 36 : 60;
      audio.auditionNote(state.selectedTrack, base + QWERTY_MAP[e.key.toLowerCase()], 0.85, 0.35);
    }
  });

  // Composite live studio canvas + audio recorder for Endpoint 2 (Arrangement + Live Meters + Orbit / Spectrum!)
  window.__GROOVY_RECORD_CLIP__ = async function (startBar, durationMs) {
    state.activeDock = 'routing';
    state.routingMode = 'graph';
    audio.start(startBar || 8.0, state.selectedPattern);
    render();
    const recCv = document.createElement('canvas');
    recCv.width = 1260; recCv.height = 640;
    const rctx = recCv.getContext('2d');
    const iv = setInterval(() => {
      const arr = document.getElementById('arrange-canvas');
      const rt = document.getElementById('routing-canvas');
      rctx.fillStyle = '#0e1117'; rctx.fillRect(0, 0, recCv.width, recCv.height);
      // Top Transport HUD banner
      rctx.fillStyle = '#161b24'; rctx.fillRect(0, 0, recCv.width, 46);
      rctx.fillStyle = '#f59e0b'; rctx.font = 'bold 16px system-ui, sans-serif';
      rctx.fillText('GROOVY ROW STUDIO · Midnight Ledger (118 BPM · 100% CSV Rows + Web Audio API)', 16, 29);
      rctx.fillStyle = '#38bdf8'; rctx.font = 'bold 15px ui-monospace, monospace';
      rctx.fillText(formatBarBeat(audio.curBar), 820, 29);
      const mst = state.lastMeters.levels.master || 0;
      rctx.fillStyle = '#22c55e'; rctx.fillRect(980, 15, Math.round(mst * 240), 16);
      rctx.strokeStyle = '#2b3447'; rctx.strokeRect(980, 15, 240, 16);
      if (arr) rctx.drawImage(arr, 0, 50, 1260, 290);
      if (rt) rctx.drawImage(rt, 0, 348, 1260, 286);
    }, 50);

    const vStream = recCv.captureStream(20);
    const aStream = audio.audioStream;
    const tracks = [...vStream.getVideoTracks(), ...(aStream ? aStream.getAudioTracks() : [])];
    const combined = new MediaStream(tracks);
    const mime = MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus') ? 'video/webm;codecs=vp8,opus' : 'video/webm';
    const rec = new MediaRecorder(combined, { mimeType: mime });
    const chunks = [];
    rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
    const done = new Promise(res => rec.onstop = res);
    rec.start(100);
    await new Promise(r => setTimeout(r, durationMs || 9200));
    clearInterval(iv);
    rec.stop();
    await done;
    audio.stop(false);
    return new Blob(chunks, { type: mime });
  };

  store.subscribe((kind) => {
    if (kind === 'lens' || kind === 'refused') {
      const l = store.lens;
      const elL = document.getElementById('row-lens-text');
      if (elL) {
        elL.textContent = `ROW LENS: ${l.table}.csv [${l.key}] · ${l.col}: ${l.oldVal !== '' ? l.oldVal + ' → ' + l.newVal : l.newVal}${l.note ? ' — ' + l.note : ''}`;
      }
    }
  });

  render();
  animLoop();
})();
