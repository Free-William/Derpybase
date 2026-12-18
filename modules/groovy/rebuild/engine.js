// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Pure deterministic Groovy row engine, 85-rule gate, transaction ledger,
// sequencer/scheduler, routing calculator, cross-filter, and DViz frame builder.
// Runs identically in Node (module.exports) and Browser (window.GroovyEngine).
(function (root) {
  'use strict';

  const NOTE_SEMI = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  const SEMI_NAME = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

  function pitchToMidi(name) {
    if (name == null || name === '') return null;
    const m = /^([A-Ga-g])([#b]?)(-?\d+)$/.exec(String(name).trim());
    if (!m) return null;
    let semi = NOTE_SEMI[m[1].toUpperCase()];
    if (m[2] === '#') semi += 1;
    else if (m[2] === 'b') semi -= 1;
    const oct = parseInt(m[3], 10);
    return (oct + 1) * 12 + semi;
  }

  function midiToPitch(midi) {
    if (midi == null || isNaN(midi)) return '';
    const n = Math.round(Number(midi));
    const semi = ((n % 12) + 12) % 12;
    const oct = Math.floor(n / 12) - 1;
    return SEMI_NAME[semi] + String(oct);
  }

  function midiToHz(midi) {
    if (midi == null || isNaN(midi)) return null;
    return 440 * Math.pow(2, (Number(midi) - 69) / 12);
  }

  // Deterministic PRNG (mulberry32) seeded from param:song/seed
  function mulberry32(seed) {
    let a = (Number(seed) || 2026) >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function clone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function num(v, fallback) {
    if (v === '' || v == null) return fallback;
    const n = Number(v);
    return isNaN(n) ? fallback : n;
  }

  // Execute all Groovy declarative rule: rows (key, ref, range, in) AND declarative cross-row invariants (rows/invariants.csv)
  const DEFAULT_INVARIANTS = [
    { invariant: 'route_acyclic', table: 'routes', kind: 'acyclic', says: 'a route cannot send sound round in a circle' },
    { invariant: 'clip_no_overlap', table: 'clips', kind: 'no_overlap', says: 'two clips on one track cannot overlap' },
    { invariant: 'send_target_is_send', table: 'routes', kind: 'send_target', says: 'a send route must point to a send strip' },
    { invariant: 'param_in_control_range', table: 'params', kind: 'control_range', says: 'a dial must stay between {lo} and {hi}' },
    { invariant: 'zone_start_lt_end', table: 'zones', kind: 'order_lt', says: 'a zone must start before it ends' },
    { invariant: 'single_master', table: 'strips', kind: 'exact_one', says: 'the studio must have exactly one master strip' },
  ];

  function validateInvariants(tables, invariants) {
    const errors = [];
    const list = Array.isArray(invariants) && invariants.length ? invariants : DEFAULT_INVARIANTS;
    for (let ii = 0; ii < list.length; ii++) {
      const inv = list[ii];
      const kind = inv.kind || '';
      const says = inv.says || inv.invariant || 'invariant failed';
      if (kind === 'acyclic') {
        const adj = Object.create(null);
        (tables.routes || []).forEach(r => {
          if (!adj[r.from]) adj[r.from] = [];
          adj[r.from].push(r.to);
        });
        const vis = Object.create(null);
        let cycle = false;
        const dfs = u => {
          vis[u] = 1;
          const outs = adj[u] || [];
          for (let i = 0; i < outs.length; i++) {
            const v = outs[i];
            if (vis[v] === 1) { cycle = true; return; }
            if (!vis[v]) dfs(v);
          }
          vis[u] = 2;
        };
        Object.keys(adj).forEach(u => { if (!vis[u]) dfs(u); });
        if (cycle) errors.push({ table: 'routes', row: -1, col: 'from|to', rule: 'acyclic', value: '', says });
      } else if (kind === 'no_overlap') {
        const byTrk = Object.create(null);
        (tables.clips || []).forEach(c => {
          if (!byTrk[c.track]) byTrk[c.track] = [];
          byTrk[c.track].push(c);
        });
        Object.keys(byTrk).forEach(trk => {
          const spans = byTrk[trk]
            .map(c => ({ id: c.clip, s: num(c.bar, 1), e: num(c.bar, 1) + num(c.bars, 1) }))
            .sort((a, b) => a.s - b.s);
          for (let i = 0; i < spans.length - 1; i++) {
            if (spans[i].e > spans[i + 1].s) {
              errors.push({ table: 'clips', row: i, col: 'bar|bars', rule: 'no_overlap', value: `${spans[i].id}/${spans[i + 1].id}`, says });
            }
          }
        });
      } else if (kind === 'send_target') {
        const sk = Object.create(null);
        (tables.strips || []).forEach(s => { sk[s.strip] = s.kind; });
        (tables.routes || []).forEach((r, i) => {
          if (r.kind === 'send' && sk[r.to] !== 'send') {
            errors.push({ table: 'routes', row: i, col: 'to', rule: 'send_target', value: `${r.from}->${r.to}`, says });
          }
        });
      } else if (kind === 'control_range') {
        const ctlMap = Object.create(null);
        (tables.controls || []).forEach(c => { ctlMap[c.panel + '\u0001' + c.param] = c; });
        const instSet = Object.create(null);
        (tables.instruments || []).forEach(i => { instSet[i.instrument] = 1; });
        const insUnit = Object.create(null);
        (tables.inserts || []).forEach(i => { insUnit[i.strip + '#' + i.slot] = i.unit; });
        (tables.params || []).forEach((p, i) => {
          const panel = p.owner === 'song' ? 'song' : (instSet[p.owner] ? 'sampler' : (insUnit[p.owner] || ''));
          const c = ctlMap[panel + '\u0001' + p.param];
          if (c && c.lo !== '' && c.hi !== '' && c.lo != null && c.hi != null) {
            const nv = Number(p.value), lo = Number(c.lo), hi = Number(c.hi);
            if (isNaN(nv) || nv < lo || nv > hi) {
              errors.push({
                table: 'params', row: i, col: 'value', rule: 'control_range', value: String(p.value),
                says: says.replace('{lo}', c.lo).replace('{hi}', c.hi),
              });
            }
          }
        });
      } else if (kind === 'order_lt') {
        (tables.zones || []).forEach((z, i) => {
          if (num(z.start, 0) >= num(z.end, 1)) {
            errors.push({ table: 'zones', row: i, col: 'start|end', rule: 'order_lt', value: `${z.start}..${z.end}`, says });
          }
        });
      } else if (kind === 'exact_one') {
        const masters = (tables.strips || []).filter(s => s.kind === 'master');
        if (masters.length !== 1) {
          errors.push({ table: 'strips', row: -1, col: 'kind', rule: 'exact_one', value: String(masters.length), says });
        }
      }
    }
    return errors;
  }

  function validateTables(tables, rules, invariants) {
    const errors = [];
    const ruleList = Array.isArray(rules) ? rules : (tables.rules || []);
    for (let ri = 0; ri < ruleList.length; ri++) {
      const r = ruleList[ri];
      const tbl = r.table || '';
      const col = r.col || '';
      const kind = r.rule || '';
      const arg = r.arg || '';
      const says = r.says || (tbl + '.' + col + ' failed ' + kind);
      const rows = tables[tbl] || [];
      if (['key', 'ref', 'range', 'in', 'acyclic', 'no_overlap', 'send_target', 'control_range', 'order_lt', 'exact_one'].indexOf(kind) < 0) {
        errors.push({ table: 'rules', row: ri, col: 'rule', rule: kind, value: kind, says: `"${kind}" is not a kind of rule` });
        continue;
      }
      if (['acyclic', 'no_overlap', 'send_target', 'control_range', 'order_lt', 'exact_one'].indexOf(kind) >= 0) continue;

      if (kind === 'key') {
        const cols = col.split('|').filter(Boolean);
        const seen = Object.create(null);
        for (let i = 0; i < rows.length; i++) {
          const k = cols.map(c => String(rows[i][c] == null ? '' : rows[i][c])).join('\u0001');
          if (seen[k]) {
            errors.push({ table: tbl, row: i, col, rule: kind, value: k, says });
          }
          seen[k] = 1;
        }
      } else if (kind === 'ref') {
        const dot = arg.indexOf('.');
        const refTbl = dot >= 0 ? arg.slice(0, dot) : arg;
        const refCol = dot >= 0 ? arg.slice(dot + 1) : '';
        const valid = Object.create(null);
        (tables[refTbl] || []).forEach(row => {
          const rv = row[refCol];
          if (rv != null && rv !== '') valid[String(rv)] = 1;
        });
        for (let i = 0; i < rows.length; i++) {
          const v = rows[i][col];
          if (v != null && v !== '' && !valid[String(v)]) {
            errors.push({ table: tbl, row: i, col, rule: kind, value: String(v), says });
          }
        }
      } else if (kind === 'in') {
        const allowed = Object.create(null);
        String(arg).split('|').forEach(x => { if (x !== '') allowed[x] = 1; });
        for (let i = 0; i < rows.length; i++) {
          const v = rows[i][col];
          if (v != null && v !== '' && !allowed[String(v)]) {
            errors.push({ table: tbl, row: i, col, rule: kind, value: String(v), says });
          }
        }
      } else if (kind === 'range') {
        const parts = String(arg).split('|');
        const lo = Number(parts[0]);
        const hi = Number(parts[1]);
        const whole = parts[2] === 'whole';
        for (let i = 0; i < rows.length; i++) {
          const v = rows[i][col];
          if (v == null || v === '') continue;
          const n = Number(v);
          if (isNaN(n) || n < lo || n > hi || (whole && Math.floor(n) !== n)) {
            errors.push({ table: tbl, row: i, col, rule: kind, value: String(v), says });
          }
        }
      }
    }
    return errors.concat(validateInvariants(tables, invariants));
  }

  function diffTables(before, after) {
    const changes = [];
    const names = Array.from(new Set(Object.keys(before).concat(Object.keys(after))));
    names.forEach(t => {
      const a = before[t] || [];
      const b = after[t] || [];
      if (JSON.stringify(a) === JSON.stringify(b)) return;
      changes.push({ table: t, beforeCount: a.length, afterCount: b.length, delta: b.length - a.length });
    });
    return changes;
  }

  function createState(initialTables, meta) {
    const tables = clone(initialTables || {});
    const defaultPatterns = tables.patterns || [];
    return {
      tables,
      defaultTables: clone(tables),
      songId: (meta && meta.songId) || 'default',
      room: (meta && meta.room) || 'compose',
      activePattern: (defaultPatterns[0] && defaultPatterns[0].pattern) || 'groove',
      pickedTrack: null,
      selectedInstrument: (tables.instruments && tables.instruments[0] && tables.instruments[0].instrument) || 'keys',
      selectedChannel: (tables.channels && tables.channels[0] && tables.channels[0].channel) || 'kick',
      selectedBallLook: (tables.balls && tables.balls[0] && tables.balls[0].look) || 'stream',
      selectedWild: '',
      playMode: 'song',
      undoStack: [],
      redoStack: [],
      refusals: [],
      txSeq: 0,
    };
  }

  function getParam(tables, owner, param, fallback) {
    const rows = tables.params || [];
    for (let i = 0; i < rows.length; i++) {
      if (rows[i].owner === owner && rows[i].param === param) return rows[i].value;
    }
    return fallback;
  }

  function applyTx(state, label, mutator) {
    const draft = clone(state.tables);
    mutator(draft);
    const inv = (root.GROOVY_DATA && root.GROOVY_DATA.invariants) || DEFAULT_INVARIANTS;
    const errors = validateTables(draft, draft.rules || state.defaultTables.rules || [], inv);
    if (errors.length) {
      const entry = { at: new Date().toISOString(), label, errors };
      state.refusals.unshift(entry);
      if (state.refusals.length > 50) state.refusals.length = 50;
      return { ok: false, errors };
    }
    const diff = diffTables(state.tables, draft);
    state.txSeq += 1;
    const tx = {
      id: state.txSeq,
      at: new Date().toISOString(),
      label,
      diff,
      before: clone(state.tables),
      after: draft,
    };
    state.tables = draft;
    state.undoStack.push(tx);
    if (state.undoStack.length > 100) state.undoStack.shift();
    state.redoStack = [];
    return { ok: true, tx };
  }

  function undo(state) {
    if (!state.undoStack.length) return { ok: false, reason: 'nothing to undo' };
    const tx = state.undoStack.pop();
    state.tables = clone(tx.before);
    state.redoStack.push(tx);
    return { ok: true, tx };
  }

  function redo(state) {
    if (!state.redoStack.length) return { ok: false, reason: 'nothing to redo' };
    const tx = state.redoStack.pop();
    state.tables = clone(tx.after);
    state.undoStack.push(tx);
    return { ok: true, tx };
  }

  // Musical edit helpers (all pass through applyTx + 85-rule gate)
  function toggleNote(state, pattern, channel, step, pitch, opts) {
    const p = pitch == null ? '' : String(pitch);
    const s = String(step);
    return applyTx(state, `toggle note ${pattern}/${channel}@${s}${p ? '/' + p : ''}`, draft => {
      draft.notes = draft.notes || [];
      const idx = draft.notes.findIndex(n =>
        n.pattern === pattern && n.channel === channel && String(n.step) === s && String(n.pitch || '') === p
      );
      if (idx >= 0) {
        draft.notes.splice(idx, 1);
      } else {
        const ch = (draft.channels || []).find(c => c.channel === channel);
        const defPitch = p || (ch && ch.kind !== 'drum' ? (ch.root || 'A3') : '');
        draft.notes.push({
          pattern,
          channel,
          step: s,
          pitch: defPitch,
          velocity: String(opts && opts.velocity != null ? opts.velocity : 0.75),
          semi: String(opts && opts.semi != null ? opts.semi : 0),
          gate: String(opts && opts.gate != null ? opts.gate : (ch && ch.kind === 'chords' ? 2 : 1)),
          chance: String(opts && opts.chance != null ? opts.chance : 1),
          ratchet: String(opts && opts.ratchet != null ? opts.ratchet : 1),
        });
      }
    });
  }

  function setNoteField(state, pattern, channel, step, pitch, field, value) {
    const p = pitch == null ? '' : String(pitch);
    const s = String(step);
    return applyTx(state, `set note ${field}=${value}`, draft => {
      const note = (draft.notes || []).find(n =>
        n.pattern === pattern && n.channel === channel && String(n.step) === s && String(n.pitch || '') === p
      );
      if (note) note[field] = String(value);
    });
  }

  function setStrip(state, stripId, field, value) {
    return applyTx(state, `mixer ${stripId}.${field}=${value}`, draft => {
      const st = (draft.strips || []).find(x => x.strip === stripId);
      if (st) st[field] = String(value);
    });
  }

  function setRoute(state, from, to, amount) {
    return applyTx(state, `route ${from}->${to}=${amount}`, draft => {
      const rt = (draft.routes || []).find(x => x.from === from && x.to === to);
      if (rt) rt.amount = String(amount);
      else {
        draft.routes = draft.routes || [];
        draft.routes.push({ from, to, kind: 'send', amount: String(amount) });
      }
    });
  }

  function setParam(state, owner, param, value) {
    return applyTx(state, `param ${owner}/${param}=${value}`, draft => {
      draft.params = draft.params || [];
      const row = draft.params.find(x => x.owner === owner && x.param === param);
      if (row) row.value = String(value);
      else draft.params.push({ owner, param, value: String(value) });
    });
  }

  function setTone(state, channel, patch) {
    return applyTx(state, `tone ${channel} new rev`, draft => {
      draft.tones = draft.tones || [];
      const prevs = draft.tones.filter(t => t.channel === channel);
      const latest = prevs.sort((a, b) => Number(b.rev) - Number(a.rev))[0] || {
        channel, rev: '0', tune: '0', decay: '1', cutoff: '4800', resonance: '0.7', drive: '0', attack: '', release: ''
      };
      const next = Object.assign({}, latest, patch, {
        channel,
        rev: String(Number(latest.rev || 0) + 1),
      });
      draft.tones.push(next);
    });
  }

  function addClip(state, clip) {
    return applyTx(state, `add clip ${clip.clip}`, draft => {
      draft.clips = draft.clips || [];
      draft.clips.push({
        clip: String(clip.clip),
        track: String(clip.track),
        pattern: String(clip.pattern),
        bar: String(clip.bar),
        bars: String(clip.bars),
        mute: String(clip.mute != null ? clip.mute : 0),
      });
    });
  }

  function updateClip(state, clipId, patch) {
    return applyTx(state, `edit clip ${clipId}`, draft => {
      const c = (draft.clips || []).find(x => x.clip === clipId);
      if (c) Object.keys(patch).forEach(k => { c[k] = String(patch[k]); });
    });
  }

  function removeClip(state, clipId) {
    return applyTx(state, `remove clip ${clipId}`, draft => {
      draft.clips = (draft.clips || []).filter(x => x.clip !== clipId);
    });
  }

  function setInsert(state, strip, slot, on) {
    return applyTx(state, `insert ${strip}#${slot} on=${on}`, draft => {
      const ins = (draft.inserts || []).find(x => x.strip === strip && String(x.slot) === String(slot));
      if (ins) ins.on = String(on ? 1 : 0);
    });
  }

  function setAuto(state, owner, param, bar, value) {
    return applyTx(state, `auto ${owner}/${param}@bar${bar}=${value}`, draft => {
      draft.automation = draft.automation || [];
      const b = String(bar);
      const row = draft.automation.find(x => x.owner === owner && x.param === param && String(x.bar) === b);
      if (row) row.value = String(value);
      else draft.automation.push({ owner, param, bar: b, value: String(value) });
    });
  }

  function loadSong(state, songId, songTables) {
    return applyTx(state, `load song ${songId}`, draft => {
      const keepStudio = ['sounds', 'units', 'controls', 'panels', 'rules', 'findings', 'balls'];
      if (songId === 'default') {
        const def = clone(state.defaultTables);
        Object.keys(def).forEach(k => { draft[k] = def[k]; });
      } else if (songId === 'empty') {
        Object.keys(draft).forEach(k => {
          if (keepStudio.indexOf(k) < 0) draft[k] = [];
        });
        draft.strips = [{ strip: 'master', name: 'Master', kind: 'master', color: '#333333', order: '99', level: '0.85', pan: '0', mute: '0', solo: '0', low: '0', mid: '0', high: '0' }];
        draft.params = [
          { owner: 'song', param: 'bpm', value: '100' },
          { owner: 'song', param: 'swing', value: '50' },
          { owner: 'song', param: 'bars', value: '8' },
          { owner: 'song', param: 'loop', value: '0' },
          { owner: 'song', param: 'loop_from', value: '1' },
          { owner: 'song', param: 'loop_to', value: '4' },
          { owner: 'song', param: 'humanize', value: '0' },
          { owner: 'song', param: 'seed', value: '2026' },
          { owner: 'song', param: 'volume', value: '0.85' },
        ];
      } else if (songTables) {
        Object.keys(songTables).forEach(k => {
          if (k !== 'held') draft[k] = clone(songTables[k]);
        });
        // Ensure master strip exists if song omitted it
        if (!(draft.strips || []).some(s => s.strip === 'master')) {
          draft.strips = (draft.strips || []).concat([{ strip: 'master', name: 'Master', kind: 'master', color: '#333333', order: '99', level: '0.85', pan: '0', mute: '0', solo: '0', low: '0', mid: '0', high: '0' }]);
        }
      }
    });
  }

  // Linearly interpolate automation value for (owner, param) at fractional bar
  function sampleAutomation(autoRows, owner, param, barPos) {
    const pts = (autoRows || [])
      .filter(a => a.owner === owner && a.param === param)
      .map(a => ({ bar: Number(a.bar), value: Number(a.value) }))
      .filter(p => !isNaN(p.bar) && !isNaN(p.value))
      .sort((a, b) => a.bar - b.bar);
    if (!pts.length) return null;
    if (barPos <= pts[0].bar) return pts[0].value;
    if (barPos >= pts[pts.length - 1].bar) return pts[pts.length - 1].value;
    for (let i = 0; i < pts.length - 1; i++) {
      if (barPos >= pts[i].bar && barPos <= pts[i + 1].bar) {
        const span = pts[i + 1].bar - pts[i].bar || 1;
        const t = (barPos - pts[i].bar) / span;
        return pts[i].value + t * (pts[i + 1].value - pts[i].value);
      }
    }
    return pts[pts.length - 1].value;
  }

  // Compute effective route gains from every strip to master (cycle-safe)
  function computeRouting(tables) {
    const strips = tables.strips || [];
    const routes = tables.routes || [];
    const byId = Object.create(null);
    strips.forEach(s => { byId[s.strip] = s; });

    const anySolo = strips.some(s => s.kind === 'channel' && num(s.solo, 0) === 1);
    function stripGain(id) {
      const s = byId[id];
      if (!s) return 0;
      if (num(s.mute, 0) === 1) return 0;
      if (anySolo && s.kind === 'channel' && num(s.solo, 0) !== 1) return 0;
      return num(s.level, 1);
    }

    const adj = Object.create(null);
    routes.forEach(r => {
      if (!adj[r.from]) adj[r.from] = [];
      adj[r.from].push({ to: r.to, kind: r.kind, amount: num(r.amount, 0) });
    });

    const load = Object.create(null);
    const toMaster = Object.create(null);
    strips.forEach(s => { load[s.strip] = 0; toMaster[s.strip] = 0; });

    function walk(id, g, visited) {
      load[id] = (load[id] || 0) + g;
      if (id === 'master') return g;
      const out = adj[id] || [];
      let sum = 0;
      for (let i = 0; i < out.length; i++) {
        const e = out[i];
        if (visited[e.to]) continue; // prevent cycle infinite loop
        const ng = g * e.amount * stripGain(e.to);
        if (ng <= 0) continue;
        const nextVis = Object.assign(Object.create(null), visited);
        nextVis[e.to] = 1;
        sum += walk(e.to, ng, nextVis);
      }
      return sum;
    }

    strips.forEach(s => {
      if (s.kind === 'channel') {
        const g0 = stripGain(s.strip);
        const vis = Object.create(null);
        vis[s.strip] = 1;
        toMaster[s.strip] = g0 > 0 ? walk(s.strip, g0, vis) : 0;
      }
    });

    return { anySolo, toMaster, load, routes };
  }

  // Pure deterministic song/pattern scheduler
  function scheduleSong(tables, opts) {
    const o = opts || {};
    const bpm = Math.max(20, Math.min(300, num(getParam(tables, 'song', 'bpm', 100), 100)));
    const swing = Math.max(50, Math.min(75, num(getParam(tables, 'song', 'swing', 50), 50)));
    const humanize = Math.max(0, Math.min(1, num(getParam(tables, 'song', 'humanize', 0), 0)));
    const seed = num(getParam(tables, 'song', 'seed', 2026), 2026);
    const loopOn = o.respectLoop !== false && num(getParam(tables, 'song', 'loop', 0), 0) === 1;
    const loopFrom = Math.max(1, Math.floor(num(getParam(tables, 'song', 'loop_from', 1), 1)));
    const loopTo = Math.max(loopFrom, Math.floor(num(getParam(tables, 'song', 'loop_to', 4), 4)));
    const declaredBars = Math.max(1, Math.floor(num(getParam(tables, 'song', 'bars', 8), 8)));

    const stepSec = 60 / bpm / 4; // 16th note
    const barSec = stepSec * 16;
    const rng = mulberry32(seed);

    const chById = Object.create(null);
    (tables.channels || []).forEach(c => { chById[c.channel] = c; });
    const sndById = Object.create(null);
    (tables.sounds || []).forEach(s => { sndById[s.sound] = s; });
    const patById = Object.create(null);
    (tables.patterns || []).forEach(p => { patById[p.pattern] = p; });
    const instByCh = Object.create(null);
    (tables.instruments || []).forEach(inst => { instByCh[inst.channel] = inst; });

    const routing = computeRouting(tables);
    const notesByPatCh = Object.create(null);
    (tables.notes || []).forEach(n => {
      const k = n.pattern + '\u0001' + n.channel;
      if (!notesByPatCh[k]) notesByPatCh[k] = [];
      notesByPatCh[k].push(n);
    });

    const events = [];
    let startBar = 1;
    let endBar = declaredBars;

    if (o.mode === 'pattern' && o.pattern) {
      const pat = patById[o.pattern];
      const steps = pat ? Math.max(8, num(pat.steps, 16)) : 16;
      const barsForPat = Math.max(1, Math.ceil(steps / 16));
      startBar = 1;
      endBar = barsForPat;
      (tables.channels || []).forEach(ch => {
        const nlist = notesByPatCh[o.pattern + '\u0001' + ch.channel] || [];
        emitNotes(nlist, ch, pat, 1, barsForPat, 0, o.pattern);
      });
    } else {
      const clips = (tables.clips || []).filter(c => num(c.mute, 0) !== 1);
      const maxClipBar = clips.reduce((mx, c) => Math.max(mx, num(c.bar, 1) + num(c.bars, 1) - 1), declaredBars);
      if (loopOn) {
        startBar = loopFrom;
        endBar = loopTo;
      } else {
        startBar = 1;
        endBar = Math.max(declaredBars, maxClipBar);
      }

      const sortedClips = clips.slice().sort((a, b) => num(a.bar, 1) - num(b.bar, 1) || String(a.track).localeCompare(String(b.track)));
      sortedClips.forEach(clip => {
        const ch = chById[clip.track];
        const pat = patById[clip.pattern];
        if (!ch || !pat) return;
        const cStart = num(clip.bar, 1);
        const cBars = Math.max(1, num(clip.bars, 1));
        const nlist = notesByPatCh[clip.pattern + '\u0001' + clip.track] || [];
        emitNotes(nlist, ch, pat, cStart, cBars, startBar - 1, clip.pattern);
      });
    }

    function emitNotes(nlist, ch, pat, clipBar, clipBars, barOffset, patId) {
      const patSteps = Math.max(1, num(pat && pat.steps, 16));
      const snd = sndById[ch.sound] || null;
      const inst = instByCh[ch.channel] || null;
      const effGain = routing.toMaster[ch.channel] != null ? routing.toMaster[ch.channel] : 1;

      const sortedNotes = nlist.slice().sort((a, b) => num(a.step, 0) - num(b.step, 0) || String(a.pitch || '').localeCompare(String(b.pitch || '')));
      for (let b = 0; b < clipBars; b++) {
        const absBar = clipBar + b;
        if (absBar < startBar || absBar > endBar) continue;
        for (let ni = 0; ni < sortedNotes.length; ni++) {
          const n = sortedNotes[ni];
          const step = num(n.step, 0);
          const stepBarOffset = Math.floor(step / 16);
          if (step >= patSteps) continue;
          if (patSteps > 16 && (b % Math.ceil(patSteps / 16)) !== stepBarOffset) continue;
          const stepInBar = step % 16;

          const chance = num(n.chance, 1);
          if (chance < 1 && rng() > chance) continue;

          const ratchet = Math.max(1, Math.min(4, Math.round(num(n.ratchet, 1))));
          const semi = num(n.semi, 0);
          const gate = Math.max(0.1, num(n.gate, 1));
          const baseVel = Math.max(0.01, Math.min(1, num(n.velocity, 0.7)));

          const swingShift = (num(ch.swing, 0) === 1 && (stepInBar % 2 === 1))
            ? ((swing - 50) / 50) * stepSec
            : 0;

          const baseMidi = n.pitch ? pitchToMidi(n.pitch) : (ch.root ? pitchToMidi(ch.root) : null);
          const midi = baseMidi != null ? baseMidi + semi : null;
          const hz = midi != null ? midiToHz(midi) : (snd && snd.hz ? num(snd.hz, 110) * Math.pow(2, semi / 12) : null);

          for (let r = 0; r < ratchet; r++) {
            const jitterT = humanize > 0 ? (rng() - 0.5) * 0.018 * humanize : 0;
            const jitterV = humanize > 0 ? (rng() - 0.5) * 0.14 * humanize : 0;
            const t = Math.max(0, (absBar - 1 - barOffset) * barSec + stepInBar * stepSec + swingShift + (r * stepSec / ratchet) + jitterT);
            const vel = Math.max(0.01, Math.min(1, baseVel + jitterV));
            const dur = (gate * stepSec) / ratchet;
            const barFrac = absBar + stepInBar / 16;

            // Evaluate any bar automation relevant to this channel's inserts
            const auto = {};
            (tables.automation || []).forEach(a => {
              if (a.owner && (a.owner === ch.channel || a.owner.indexOf(ch.channel + '#') === 0 || a.owner === 'master' || a.owner === 'drums#1')) {
                const key = a.owner + '/' + a.param;
                if (!(key in auto)) auto[key] = sampleAutomation(tables.automation, a.owner, a.param, barFrac);
              }
            });

            events.push({
              id: `${patId}:${ch.channel}:${absBar}:${stepInBar}:${n.pitch || ''}:${r}`,
              time: +t.toFixed(6),
              duration: +dur.toFixed(6),
              bar: absBar,
              step: stepInBar,
              pattern: patId,
              channel: ch.channel,
              kind: ch.kind || 'drum',
              color: ch.color || '#4b3fd1',
              pitch: midi != null ? midiToPitch(midi) : '',
              midi,
              hz: hz != null ? +hz.toFixed(3) : null,
              velocity: +vel.toFixed(4),
              gain: +effGain.toFixed(4),
              sound: ch.sound || '',
              voice: (snd && snd.voice) || '',
              instrument: inst ? inst.instrument : '',
              auto,
            });
          }
        }
      }
    }

    events.sort((a, b) => a.time - b.time || a.channel.localeCompare(b.channel));
    const totalBars = Math.max(1, endBar - startBar + 1);
    return {
      bpm,
      swing,
      startBar,
      endBar,
      totalBars,
      totalSeconds: +(totalBars * barSec).toFixed(4),
      stepSec,
      barSec,
      events,
    };
  }

  // Cross-panel highlight driven by loft/cross/cross.csv
  function computeCross(tables, pickedTrack) {
    if (!pickedTrack) {
      return { picked: null, activeBars: {}, activeTracks: {}, dimTracks: {}, dimClips: {}, dimBars: {}, dimStrips: {} };
    }
    const clips = (tables.clips || []).filter(c => num(c.mute, 0) !== 1);
    const activeBars = Object.create(null);
    clips.forEach(c => {
      if (c.track === pickedTrack) {
        const s = num(c.bar, 1);
        const len = num(c.bars, 1);
        for (let b = s; b < s + len; b++) activeBars[b] = 1;
      }
    });
    const activeTracks = Object.create(null);
    activeTracks[pickedTrack] = 1;
    const dimClips = Object.create(null);
    clips.forEach(c => {
      const s = num(c.bar, 1);
      const len = num(c.bars, 1);
      let overlaps = false;
      for (let b = s; b < s + len; b++) {
        if (activeBars[b]) { overlaps = true; break; }
      }
      if (overlaps) activeTracks[c.track] = 1;
      else dimClips[c.clip] = 1;
    });
    const dimTracks = Object.create(null);
    (tables.tracks || []).forEach(t => {
      if (!activeTracks[t.track]) dimTracks[t.track] = 1;
    });
    const dimStrips = Object.create(null);
    (tables.strips || []).forEach(s => {
      if (s.kind === 'channel' && !activeTracks[s.strip]) dimStrips[s.strip] = 1;
    });
    const dimBars = Object.create(null);
    (tables.automation || []).forEach(a => {
      if (!activeBars[num(a.bar, 0)]) dimBars[String(a.bar)] = 1;
    });
    return { picked: pickedTrack, activeBars, activeTracks, dimTracks, dimClips, dimBars, dimStrips };
  }

  // Build DViz-compatible semantic frames directly from song rows (honest none states for silent bars!)
  function buildChartFrame(tables, chartSpec, DV) {
    const sched = scheduleSong(tables, { respectLoop: false });
    const makeFrame = DV && DV.frame ? DV.frame : (o => o);

    if (chartSpec.chart === 'density') {
      const byBar = Object.create(null);
      sched.events.forEach(e => { byBar[e.bar] = (byBar[e.bar] || 0) + 1; });
      const order = [];
      const cells = [];
      for (let b = sched.startBar; b <= sched.endBar; b++) {
        const lbl = 'Bar ' + b;
        order.push(lbl);
        const v = byBar[b];
        cells.push({
          k: lbl,
          kv: { bar: lbl },
          v: { hits: v != null ? v : null },
          st: { hits: v != null ? 'ok' : 'none' },
        });
      }
      return makeFrame({
        fields: {
          bar: { name: 'Bar', kind: 'dim', order },
          hits: { name: 'Scheduled hits', kind: 'measure', additive: true },
        },
        dims: ['bar'],
        meas: ['hits'],
        cells,
      });
    }

    if (chartSpec.chart === 'channels' || chartSpec.chart === 'velocity') {
      const chs = (tables.channels || []).slice().sort((a, b) => num(a.order, 99) - num(b.order, 99));
      const counts = Object.create(null);
      const velSum = Object.create(null);
      sched.events.forEach(e => {
        counts[e.channel] = (counts[e.channel] || 0) + 1;
        velSum[e.channel] = (velSum[e.channel] || 0) + e.velocity;
      });
      const order = chs.map(c => c.name || c.channel);
      const isVel = chartSpec.chart === 'velocity';
      const measId = isVel ? 'avg_vel' : 'hits';
      const cells = chs.map(c => {
        const lbl = c.name || c.channel;
        const cnt = counts[c.channel] || 0;
        const val = isVel ? (cnt ? +(velSum[c.channel] / cnt).toFixed(2) : null) : (cnt || null);
        return {
          k: lbl,
          kv: { channel: lbl },
          v: { [measId]: val },
          st: { [measId]: val != null ? 'ok' : 'none' },
        };
      });
      return makeFrame({
        fields: {
          channel: { name: 'Channel', kind: 'dim', order },
          [measId]: { name: isVel ? 'Mean velocity' : 'Scheduled hits', kind: 'measure', additive: !isVel },
        },
        dims: ['channel'],
        meas: [measId],
        cells,
      });
    }

    // routing load by strip
    const rt = computeRouting(tables);
    const strips = (tables.strips || []).slice().sort((a, b) => num(a.order, 99) - num(b.order, 99));
    const order = strips.map(s => s.name || s.strip);
    const cells = strips.map(s => {
      const lbl = s.name || s.strip;
      const val = +(rt.load[s.strip] || 0).toFixed(2);
      return {
        k: lbl,
        kv: { strip: lbl },
        v: { load: val > 0 ? val : null },
        st: { load: val > 0 ? 'ok' : 'none' },
      };
    });
    return makeFrame({
      fields: {
        strip: { name: 'Mixer strip', kind: 'dim', order },
        load: { name: 'Effective route load', kind: 'measure', additive: false },
      },
      dims: ['strip'],
      meas: ['load'],
      cells,
    });
  }

  // Convert live edited wide tables back to tall object rows for SUITE_OBJVIEW
  function toTallRows(tables, suiteObj) {
    if (!suiteObj || !suiteObj.SP) return [];
    const out = [];
    const seen = Object.create(null);
    function pushRow(r) {
      const k = r[0] + '\u0001' + r[1] + '\u0001' + r[2];
      if (!seen[k]) { seen[k] = 1; out.push(r); }
    }
    // Keep meta objects (pack, kind, rel, spinoff, recipe, term) from shipped base
    (suiteObj.X.rows || []).forEach(r => {
      const pfx = String(r[0]).split(':')[0];
      if (['pack', 'kind', 'rel', 'spinoff', 'recipe', 'term'].indexOf(pfx) >= 0) pushRow(r);
    });
    const res = suiteObj.resolver(suiteObj.X);
    Object.keys(suiteObj.SP).forEach(name => {
      const wide = tables[name];
      if (!Array.isArray(wide) || !wide.length) return;
      try {
        suiteObj.SP[name].transpose(wide, 'supplied', res).forEach(pushRow);
      } catch (_e) { /* keep going */ }
    });
    return out;
  }

  const API = {
    pitchToMidi,
    midiToPitch,
    midiToHz,
    mulberry32,
    validateTables,
    createState,
    getParam,
    applyTx,
    undo,
    redo,
    toggleNote,
    setNoteField,
    setStrip,
    setRoute,
    setParam,
    setTone,
    addClip,
    updateClip,
    removeClip,
    setInsert,
    setAuto,
    loadSong,
    sampleAutomation,
    computeRouting,
    scheduleSong,
    computeCross,
    buildChartFrame,
    toTallRows,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.GroovyEngine = API;
})(typeof window !== 'undefined' ? window : globalThis);
