// Groovy Row Studio — Pure Web Audio API Engine (Live + Offline WAV + MIDI Export)
// Zero external libraries. Every voice, mixer strip, bus route, insert FX and automation curve reads CSV rows.
(function (root) {
  'use strict';

  function mulberry32(seed) {
    let a = (Number(seed) || 1) >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function midiToHz(midi) {
    return 440 * Math.pow(2, (Number(midi) - 69) / 12);
  }

  function clamp(v, lo, hi) {
    const n = Number(v);
    if (!Number.isFinite(n)) return lo;
    return Math.max(lo, Math.min(hi, n));
  }

  function stepDurationSec(bpm) {
    return 60 / clamp(bpm, 40, 240) / 4;
  }

  function swingOffsetSec(stepIndex, swingPct, stepSec, optIn) {
    if (!optIn) return 0;
    if ((stepIndex % 2) === 0) return 0;
    // 50% -> 0 shift; 66.67% -> +1/3 of a pair (triplet swing); 75% -> +0.5 step
    const frac = (clamp(swingPct, 50, 75) - 50) / 50;
    return frac * stepSec;
  }

  function makeDriveCurve(amount) {
    const k = clamp(amount, 0, 1) * 45;
    const n = 256;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (i * 2) / (n - 1) - 1;
      curve[i] = k < 0.01 ? x : Math.tanh(x * (1 + k * 0.22)) / Math.tanh(1 + k * 0.22);
    }
    return curve;
  }

  function createNoiseBuffer(ctx, seed, seconds) {
    const sr = ctx.sampleRate;
    const len = Math.max(1, Math.floor(sr * (seconds || 2.0)));
    const buf = ctx.createBuffer(1, len, sr);
    const data = buf.getChannelData(0);
    const rnd = mulberry32(seed || 1337);
    for (let i = 0; i < len; i++) data[i] = rnd() * 2 - 1;
    return buf;
  }

  function createReverbIR(ctx, seconds, damp, seed) {
    const sr = ctx.sampleRate;
    const dur = clamp(seconds, 0.2, 5.0);
    const len = Math.max(1, Math.floor(sr * dur));
    const buf = ctx.createBuffer(2, len, sr);
    const rnd = mulberry32((seed || 2026) + 911);
    const dmp = clamp(damp, 0, 1);
    for (let ch = 0; ch < 2; ch++) {
      const data = buf.getChannelData(ch);
      let lp = 0;
      const alpha = 0.22 + (1 - dmp) * 0.65;
      for (let i = 0; i < len; i++) {
        const env = Math.pow(1 - i / len, 2.4);
        const w = (rnd() * 2 - 1) * env;
        lp = lp + alpha * (w - lp);
        data[i] = lp * 0.55;
      }
    }
    return buf;
  }

  // Evaluate piecewise automation value at exact bar (1-indexed float)
  function evalAutomation(points, bar) {
    if (!points || !points.length) return null;
    const sorted = points.slice().sort((a, b) => Number(a.bar) - Number(b.bar));
    if (bar <= Number(sorted[0].bar)) return Number(sorted[0].value);
    const last = sorted[sorted.length - 1];
    if (bar >= Number(last.bar)) return Number(last.value);
    for (let i = 0; i < sorted.length - 1; i++) {
      const a = sorted[i], b = sorted[i + 1];
      const ba = Number(a.bar), bb = Number(b.bar);
      if (bar >= ba && bar <= bb) {
        const t = bb === ba ? 0 : (bar - ba) / (bb - ba);
        const va = Number(a.value), vb = Number(b.value);
        if (b.curve === 'exp' && va > 0 && vb > 0) {
          return va * Math.pow(vb / va, t);
        }
        return va + (vb - va) * t;
      }
    }
    return Number(last.value);
  }

  // best-of-both: time signature changes (rows/meters.csv). A row says "from this bar on, a bar has N
  // sixteenth steps" (4/4 = 16, 3/4 = 12, 7/8 = 14). Every bar <-> seconds conversion goes through here.
  function meterList(tables) {
    const rows = (tables.meters || []).map(m => ({ bar: Math.max(1, Math.round(Number(m.bar)) || 1), steps: Math.round(clamp(m.steps, 4, 32)), label: m.label || '' }))
      .sort((a, b) => a.bar - b.bar);
    if (!rows.length || rows[0].bar !== 1) rows.unshift({ bar: 1, steps: 16, label: '4/4' });
    return rows;
  }
  function stepsInBar(meters, bar) {
    let st = 16;
    for (const m of meters) { if (m.bar <= bar) st = m.steps; else break; }
    return st;
  }
  // absolute sixteenth-step index where a (possibly fractional) 1-indexed bar starts
  function barToStep(meters, barFloat) {
    const whole = Math.floor(barFloat);
    let step = 0;
    for (let b = 1; b < whole; b++) step += stepsInBar(meters, b);
    return step + (barFloat - whole) * stepsInBar(meters, whole);
  }
  function stepToBar(meters, step) {
    let b = 1, acc = 0;
    for (let guard = 0; guard < 4096; guard++) {
      const n = stepsInBar(meters, b);
      if (acc + n > step) return b + (step - acc) / n;
      acc += n; b++;
    }
    return b;
  }
  // best-of-both (audit BUG-04): the written signature of a meter row. The label wins when it agrees with the
  // step count (6/8 and 3/4 both have 12 steps); otherwise quarters when it divides by 4, eighths when even.
  function meterSig(m) {
    const mm = /^(\d+)\/(\d+)$/.exec(String(m.label || '').trim());
    if (mm) { const num = Number(mm[1]), den = Number(mm[2]); if ([2, 4, 8, 16].includes(den) && num * 16 / den === m.steps) return [num, den]; }
    if (m.steps % 4 === 0) return [m.steps / 4, 4];
    if (m.steps % 2 === 0) return [m.steps / 2, 8];
    return [m.steps, 16];
  }
  function meterAt(meters, bar) { let cur = meters[0]; for (const m of meters) { if (m.bar <= bar) cur = m; else break; } return cur; }
  // The first beat strictly after a step, and whether it starts a bar. A beat is one note of the
  // signature's lower number (a quarter = 4 steps, an eighth = 2), counted from each bar's start.
  function nextBeat(meters, afterStep) {
    let b = 1, acc = 0;
    for (let guard = 0; guard < 4096; guard++) {
      const m = meterAt(meters, b), n = m.steps, len = 16 / meterSig(m)[1];
      if (acc + n > afterStep) {
        for (let k = 0; k * len < n; k++) { const st = acc + k * len; if (st > afterStep) return { step: st, downbeat: k === 0 }; }
      }
      acc += n; b++;
    }
    return { step: Infinity, downbeat: false };
  }
  // Bar, beat and sixteenth for a (fractional) bar position, in that bar's own meter
  function barBeat(meters, barFloat) {
    const whole = Math.max(1, Math.floor(barFloat)), m = meterAt(meters, whole), len = 16 / meterSig(m)[1];
    const inBar = Math.max(0, barFloat - whole) * m.steps;
    return { bar: whole, beat: Math.floor(inBar / len + 1e-9) + 1, sub: Math.floor(inBar % len + 1e-9) + 1, beats: meterSig(m)[0] };
  }

  function makeTimeMap(tables, bpm) {
    const meters = meterList(tables);
    const stepSec = stepDurationSec(bpm);
    return {
      meters,
      stepSec,
      barToSec: bar => barToStep(meters, bar) * stepSec,
      secToBar: sec => stepToBar(meters, Math.max(0, sec) / stepSec),
      stepsInBar: bar => stepsInBar(meters, Math.floor(bar)),
    };
  }

  // best-of-both: samples (from Claude's ride). A sample is either a recipe of partials in rows/samples.csv
  // (so the studio ships no recorded audio) or audio you dropped in or recorded, kept in memory by name.
  const RUNTIME_SAMPLES = {}; // name -> { sampleRate, channels: [Float32Array] }
  const BUFFER_CACHE = typeof WeakMap !== 'undefined' ? new WeakMap() : null; // ctx -> { name: AudioBuffer }
  function putSample(name, sampleRate, channels) {
    RUNTIME_SAMPLES[name] = { sampleRate, channels };
  }
  function recipeChannels(recipe, sr, seconds) {
    const len = Math.floor(sr * seconds);
    const d = new Float32Array(len);
    const parts = String(recipe || '220:1').trim().split(/\s+/).map(t => t.split(':'));
    let noise = 0, vib = 0;
    const tones = [];
    for (const [k, v] of parts) {
      if (k === 'noise') noise = Number(v) || 0;
      else if (k === 'vib') vib = Number(v) || 0;
      else if (Number(k) > 0) tones.push([Number(k), Number(v) || 0]);
    }
    const rnd = mulberry32(7);
    const phases = tones.map(() => 0);
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const env = Math.min(1, t * 20) * Math.exp(-t * 1.2);
      const wob = vib ? 1 + 0.006 * Math.sin(2 * Math.PI * vib * t) : 1;
      let v = 0;
      tones.forEach(([hz, amp], j) => { phases[j] += 2 * Math.PI * hz * wob / sr; v += amp * Math.sin(phases[j]); });
      v += noise * (rnd() * 2 - 1);
      d[i] = v * env * 0.5;
    }
    return [d];
  }
  function sampleBuffer(ctx, tables, name) {
    let cache = BUFFER_CACHE ? BUFFER_CACHE.get(ctx) : null;
    if (BUFFER_CACHE && !cache) { cache = {}; BUFFER_CACHE.set(ctx, cache); }
    if (cache && cache[name]) return cache[name];
    let src = RUNTIME_SAMPLES[name];
    if (!src) {
      const row = (tables.samples || []).find(r => r.sample === name);
      src = { sampleRate: ctx.sampleRate, channels: recipeChannels(row ? row.recipe : '220:1', ctx.sampleRate, clamp(row && row.seconds, 0.2, 8) || 2) };
    }
    const buf = ctx.createBuffer(src.channels.length, src.channels[0].length, src.sampleRate);
    src.channels.forEach((c, i) => buf.getChannelData(i).set(c));
    if (cache) cache[name] = buf;
    return buf;
  }
  function forgetBuffers(ctx) { if (BUFFER_CACHE && ctx) BUFFER_CACHE.delete(ctx); }
  // Peak outline of a sample (real audio or recipe) for drawing takes: n buckets of max |x|
  const PEAK_CACHE = {};
  function samplePeaks(tables, name, offsetSec, durSec, n) {
    const key = [name, offsetSec, durSec, n].join('|');
    if (PEAK_CACHE[key]) return PEAK_CACHE[key];
    let src = RUNTIME_SAMPLES[name];
    if (!src) {
      const row = (tables.samples || []).find(r => r.sample === name);
      src = { sampleRate: 11025, channels: recipeChannels(row ? row.recipe : '220:1', 11025, clamp(row && row.seconds, 0.2, 8) || 2) };
    }
    const d = src.channels[0], sr = src.sampleRate, out = new Array(n).fill(0);
    const s0 = Math.floor(offsetSec * sr), span = Math.max(1, Math.floor(durSec * sr));
    let mx = 1e-9;
    for (let i = 0; i < n; i++) {
      const a0 = s0 + Math.floor(i * span / n), a1 = s0 + Math.floor((i + 1) * span / n);
      let m = 0;
      for (let j = a0; j < a1 && j < d.length; j += 4) { const v = Math.abs(d[j]); if (v > m) m = v; }
      out[i] = m; if (m > mx) mx = m;
    }
    const res = out.map(v => v / mx);
    PEAK_CACHE[key] = res;
    return res;
  }

  // best-of-both: pitch-bend and mod-wheel lanes (rows/cc.csv), recorded or drawn per pattern step.
  function ccPointsFor(tables, pattern, track, lane) {
    return (tables.cc || []).filter(r => r.pattern === pattern && r.track === track && r.lane === lane)
      .map(r => ({ step: Number(r.step), value: Number(r.value) })).sort((a, b) => a.step - b.step);
  }
  function ccValueAt(points, step, fallback) {
    let v = fallback;
    for (const pt of points) { if (pt.step <= step) v = pt.value; else break; }
    return v;
  }

  // Expand song or pattern rows into a sorted event list with deterministic PRNG
  function compileEvents(tables, opts) {
    const o = opts || {};
    const songMap = {};
    for (const r of (tables.song || [])) songMap[r.param] = r.value;
    const bpm = clamp(o.bpm !== undefined ? o.bpm : songMap.bpm, 40, 240);
    const swing = clamp(songMap.swing, 50, 75);
    const humanize = clamp(songMap.humanize, 0, 1);
    const seed = Number(songMap.seed) || 2026;
    const mode = o.mode || songMap.mode || 'song';
    const stepSec = stepDurationSec(bpm);
    const barSec = stepSec * 16;
    const tm = makeTimeMap(tables, bpm); // best-of-both: meters

    const trackMap = {};
    const tracks = (tables.tracks || []).slice().sort((a, b) => Number(a.order) - Number(b.order));
    const anyTrackSolo = tracks.some(t => String(t.solo) === '1');
    for (const t of tracks) trackMap[t.track] = t;

    const patMap = {};
    for (const p of (tables.patterns || [])) patMap[p.pattern] = p;

    const notesByPatTrack = {};
    for (const n of (tables.notes || [])) {
      const k = n.pattern + '||' + n.track;
      if (!notesByPatTrack[k]) notesByPatTrack[k] = [];
      notesByPatTrack[k].push(n);
    }

    const clips = [];
    let totalBars = 1;
    if (mode === 'pattern') {
      const selPat = o.pattern || (tables.patterns && tables.patterns[0] ? tables.patterns[0].pattern : '');
      const pObj = patMap[selPat];
      const pBars = pObj ? Math.max(1, Math.ceil(Number(pObj.steps || 16) / 16)) : 1;
      totalBars = pBars;
      for (const t of tracks) {
        clips.push({ clip: 'pat_' + t.track, track: t.track, pattern: selPat, start_bar: 1, bars: pBars, offset_step: 0, muted: '0' });
      }
    } else {
      for (const c of (tables.clips || [])) {
        clips.push(c);
        const end = Number(c.start_bar) + Number(c.bars) - 1;
        if (Number.isFinite(end) && end > totalBars) totalBars = end;
      }
    }

    const events = [];
    const rnd = mulberry32(seed);
    for (const c of clips) {
      if (String(c.muted) === '1') continue;
      const tr = trackMap[c.track];
      if (!tr) continue;
      // Track-level mute/solo check (solo wins over mute)
      if (anyTrackSolo ? String(tr.solo) !== '1' : String(tr.muted) === '1') continue;
      const pat = patMap[c.pattern];
      const patSteps = Math.max(4, Number(pat ? pat.steps : 16) || 16);
      const startBar = Math.max(1, Number(c.start_bar) || 1);
      const clipBars = Math.max(1, Number(c.bars) || 1);
      const clipSteps = clipBars * 16;
      const offsetStep = Number(c.offset_step) || 0;
      const patNotes = notesByPatTrack[c.pattern + '||' + c.track] || [];
      if (!patNotes.length) continue;
      const bendPts = ccPointsFor(tables, c.pattern, c.track, 'bend');
      const modPts = ccPointsFor(tables, c.pattern, c.track, 'mod');

      // best-of-both: walk the clip bar by bar so a 3/4 or 7/8 bar has fewer steps; in 4/4 this is the
      // same walk as before (localStep = barIdx*16 + s).
      const clipStepList = [];
      for (let bi = 0; bi < clipBars; bi++) {
        const bar = startBar + bi;
        const n = tm.stepsInBar(bar);
        const bar0 = barToStep(tm.meters, bar);
        for (let sIn = 0; sIn < n; sIn++) clipStepList.push([bi * 16 + sIn, bar0 + sIn]);
      }
      for (const [localStep, absStep] of clipStepList) {
        const patStep = (localStep + offsetStep) % patSteps;
        for (const nt of patNotes) {
          if (Number(nt.step) !== patStep) continue;
          const chance = clamp(nt.chance === '' ? 1 : nt.chance, 0, 1);
          if (chance < 1 && rnd() > chance) continue;
          const ratchet = Math.max(1, Math.min(8, Math.round(Number(nt.ratchet) || 1)));
          const baseTime = absStep * stepSec + swingOffsetSec(absStep, swing, stepSec, String(tr.swing_opt) !== '0');
          const durSteps = Math.max(0.25, Number(nt.dur_steps) || 1);
          const gate = clamp(nt.gate === '' ? 0.85 : nt.gate, 0.05, 1.0);
          const baseDur = durSteps * stepSec * gate;
          const baseVel = clamp(nt.velocity === '' ? 0.8 : nt.velocity, 0.01, 1.0);
          for (let r = 0; r < ratchet; r++) {
            const humTime = humanize > 0 ? (rnd() - 0.5) * 0.018 * humanize : 0;
            const humVel = humanize > 0 ? 1 + (rnd() - 0.5) * 0.16 * humanize : 1;
            const subOffset = (r / ratchet) * stepSec;
            const subDur = ratchet > 1 ? (stepSec / ratchet) * 0.78 : baseDur;
            events.push({
              time: Math.max(0, baseTime + subOffset + humTime),
              bar: stepToBar(tm.meters, absStep),
              step: absStep,
              track: c.track,
              instrument: tr.instrument,
              strip: tr.strip,
              midi: clamp(nt.midi, 0, 127),
              velocity: clamp(baseVel * humVel, 0.02, 1.0),
              duration: Math.max(0.02, subDur),
              note_id: nt.note_id,
              clip: c.clip,
              color: tr.color,
              // best-of-both: bend (-1..1 = -2..+2 semitones) and mod (0..1 vibrato) at the note's start and
              // every lane point that falls inside the note, as [secondsIntoNote, value]
              bend: bendPts.length ? [[0, ccValueAt(bendPts, patStep, 0)]].concat(bendPts.filter(pt => pt.step > patStep && pt.step < patStep + durSteps).map(pt => [(pt.step - patStep) * stepSec, pt.value])) : null,
              mod: modPts.length ? [[0, ccValueAt(modPts, patStep, 0)]].concat(modPts.filter(pt => pt.step > patStep && pt.step < patStep + durSteps).map(pt => [(pt.step - patStep) * stepSec, pt.value])) : null,
            });
          }
        }
      }
    }
    // best-of-both: audio takes (rows/takes.csv) on audio tracks. Only the take marked active in each
    // stretch plays, which is how comping works: split takes into stretches, pick the best one for each.
    if (mode !== 'pattern') {
      for (const tk of (tables.takes || [])) {
        if (String(tk.active) !== '1') continue;
        const tr = trackMap[tk.track];
        if (!tr) continue;
        if (anyTrackSolo ? String(tr.solo) !== '1' : String(tr.muted) === '1') continue;
        const sb = Math.max(1, Number(tk.start_bar) || 1), nb = Math.max(0.25, Number(tk.bars) || 1);
        const t0 = tm.barToSec(sb);
        events.push({
          time: t0, bar: sb, step: barToStep(tm.meters, sb), track: tk.track, instrument: tr.instrument, strip: tr.strip,
          midi: 60, velocity: clamp(tk.gain === '' ? 0.8 : tk.gain, 0, 1.5), duration: tm.barToSec(sb + nb) - t0,
          kind: 'take', sample: tk.sample, offsetSec: Math.max(0, Number(tk.offset_sec) || 0), take: tk.take, color: tr.color,
        });
        const end = Math.ceil(sb + nb - 1);
        if (end > totalBars) totalBars = end;
      }
    }
    events.sort((a, b) => a.time - b.time);
    return { events, totalBars, bpm, stepSec, barSec, totalSec: tm.barToSec(totalBars + 1), timeMap: tm };
  }

  // Build mixer graph on any BaseAudioContext (live AudioContext or OfflineAudioContext)
  function buildMixerGraph(ctx, tables, bpm, seed, opts) {
    const o = opts || {};
    const strips = tables.strips || [];
    const routes = tables.routes || [];
    const inserts = tables.inserts || [];
    const songMap = {};
    for (const r of (tables.song || [])) songMap[r.param] = r.value;
    const stepSec = stepDurationSec(bpm);
    // best-of-both (Codex audit F33): solo on any strip, bus or return included. A strip plays while something is
    // soloed if it is soloed, feeds a soloed strip (soloing Music Bus keeps its tracks), or is fed by one of those
    // (so their buses, the returns they send to, and master still play). Edges are every route row, main and send.
    const soloed = new Set(strips.filter(s => s.kind !== 'master' && String(s.solo) === '1').map(s => s.strip));
    const anyStripSolo = soloed.size > 0;
    const inSoloPath = (() => {
      const down = {}, up = {};
      for (const r of routes) { (down[r.from_strip] = down[r.from_strip] || []).push(r.to_strip); (up[r.to_strip] = up[r.to_strip] || []).push(r.from_strip); }
      const reach = (start, adj) => { const seen = new Set(), st = [start]; while (st.length) { const n = st.pop(); for (const m of adj[n] || []) if (!seen.has(m)) { seen.add(m); st.push(m); } } return seen; };
      const keep = new Set(soloed);
      for (const sid of soloed) for (const n of reach(sid, up)) keep.add(n);
      for (const sid of [...keep]) for (const n of reach(sid, down)) keep.add(n); // what the kept strips feed: buses, returns, master
      return id => keep.has(id);
    })();

    const nodes = {}; // stripId -> { input, eqLow, eqMid, eqHigh, pan, fader, out, analyser, insertsById }
    const insertHandles = {}; // insert_id -> { node, params, unit }
    const routeGains = {}; // routeId -> GainNode

    for (const s of strips) {
      const input = ctx.createGain();
      const eqLow = ctx.createBiquadFilter();
      eqLow.type = 'lowshelf'; eqLow.frequency.value = 180; eqLow.gain.value = clamp(s.eq_low, -12, 12);
      const eqMid = ctx.createBiquadFilter();
      eqMid.type = 'peaking'; eqMid.frequency.value = 1100; eqMid.Q.value = 1.0; eqMid.gain.value = clamp(s.eq_mid, -12, 12);
      const eqHigh = ctx.createBiquadFilter();
      eqHigh.type = 'highshelf'; eqHigh.frequency.value = 5500; eqHigh.gain.value = clamp(s.eq_high, -12, 12);

      let chain = input;
      chain.connect(eqLow); eqLow.connect(eqMid); eqMid.connect(eqHigh);
      chain = eqHigh;

      // Insert FX chain ordered by slot
      const stripInserts = inserts
        .filter(ins => ins.strip === s.strip && String(ins.bypass) !== '1')
        .sort((a, b) => Number(a.slot) - Number(b.slot));

      for (const ins of stripInserts) {
        let p = {};
        try { p = JSON.parse(ins.params_json || '{}'); } catch (_) {}
        if (ins.unit === 'drive') {
          const ws = ctx.createWaveShaper();
          ws.curve = makeDriveCurve(p.amount !== undefined ? p.amount : 0.25);
          ws.oversample = '2x';
          const tone = ctx.createBiquadFilter();
          tone.type = 'lowpass';
          tone.frequency.value = clamp(p.tone || 4000, 400, 16000);
          chain.connect(ws); ws.connect(tone);
          chain = tone;
          insertHandles[ins.insert_id] = { unit: 'drive', ws, tone };
        } else if (ins.unit === 'filter') {
          const flt = ctx.createBiquadFilter();
          flt.type = p.type || 'lowpass';
          flt.frequency.value = clamp(p.cutoff || 12000, 60, 18000);
          flt.Q.value = clamp(p.res || 0.8, 0.5, 16);
          chain.connect(flt);
          chain = flt;
          insertHandles[ins.insert_id] = { unit: 'filter', cutoff: flt.frequency, res: flt.Q, node: flt };
        } else if (ins.unit === 'compressor') {
          const comp = ctx.createDynamicsCompressor();
          comp.threshold.value = clamp(p.threshold !== undefined ? p.threshold : -16, -40, 0);
          comp.ratio.value = clamp(p.ratio || 3.5, 1, 20);
          comp.attack.value = clamp(p.attack || 0.008, 0.001, 0.2);
          comp.release.value = clamp(p.release || 0.14, 0.02, 1.0);
          chain.connect(comp);
          chain = comp;
          insertHandles[ins.insert_id] = { unit: 'compressor', node: comp };
        } else if (ins.unit === 'chorus') {
          const dry = ctx.createGain();
          const wet = ctx.createGain();
          const outG = ctx.createGain();
          const mix = clamp(p.mix !== undefined ? p.mix : 0.3, 0, 1);
          dry.gain.value = 1 - mix * 0.5;
          wet.gain.value = mix;
          const dly = ctx.createDelay(0.1);
          dly.delayTime.value = 0.014;
          const lfo = ctx.createOscillator();
          lfo.type = 'sine';
          lfo.frequency.value = clamp(p.rate || 0.7, 0.05, 5);
          const lfoG = ctx.createGain();
          lfoG.gain.value = clamp(p.depth || 0.35, 0, 1) * 0.006;
          lfo.connect(lfoG); lfoG.connect(dly.delayTime);
          lfo.start(0);
          chain.connect(dry); dry.connect(outG);
          chain.connect(dly); dly.connect(wet); wet.connect(outG);
          chain = outG;
          insertHandles[ins.insert_id] = { unit: 'chorus', wet, dry, lfo };
        } else if (ins.unit === 'delay') {
          const dry = ctx.createGain();
          const wet = ctx.createGain();
          const outG = ctx.createGain();
          const mix = clamp(p.mix !== undefined ? p.mix : 1.0, 0, 1);
          dry.gain.value = 1 - mix;
          wet.gain.value = mix;
          const dly = ctx.createDelay(2.0);
          dly.delayTime.value = clamp((Number(p.steps) || 3) * stepSec, 0.03, 1.9);
          const fb = ctx.createGain();
          fb.gain.value = clamp(p.feedback !== undefined ? p.feedback : 0.4, 0, 0.85);
          const tone = ctx.createBiquadFilter();
          tone.type = 'lowpass';
          tone.frequency.value = clamp(p.tone || 2600, 300, 12000);
          chain.connect(dry); dry.connect(outG);
          chain.connect(dly); dly.connect(tone); tone.connect(fb); fb.connect(dly);
          tone.connect(wet); wet.connect(outG);
          chain = outG;
          insertHandles[ins.insert_id] = { unit: 'delay', dly, fb, tone };
        } else if (ins.unit === 'reverb') {
          const dry = ctx.createGain();
          const wet = ctx.createGain();
          const outG = ctx.createGain();
          const mix = clamp(p.mix !== undefined ? p.mix : 1.0, 0, 1);
          dry.gain.value = 1 - mix;
          wet.gain.value = mix;
          const conv = ctx.createConvolver();
          conv.buffer = createReverbIR(ctx, p.seconds || 2.0, p.damp || 0.45, seed);
          chain.connect(dry); dry.connect(outG);
          chain.connect(conv); conv.connect(wet); wet.connect(outG);
          chain = outG;
          insertHandles[ins.insert_id] = { unit: 'reverb', conv, wet };
        } else if (ins.unit === 'duck') {
          // best-of-both: sidechain ducking (from Claude's ride). The key track's hits dip this strip's gain.
          const dg = ctx.createGain();
          dg.gain.value = 1;
          chain.connect(dg);
          chain = dg;
          insertHandles[ins.insert_id] = { unit: 'duck', gain: dg.gain, key: p.key || 'kick', depth: clamp(p.depth !== undefined ? p.depth : 0.5, 0, 0.95), release: clamp(p.release || 0.18, 0.02, 1.0) };
        } else if (ins.unit === 'limiter') {
          const lim = ctx.createDynamicsCompressor();
          lim.threshold.value = clamp(p.threshold !== undefined ? p.threshold : -1.5, -24, 0);
          lim.knee.value = 2;
          lim.ratio.value = 20;
          lim.attack.value = 0.002;
          lim.release.value = clamp(p.release || 0.08, 0.02, 0.6);
          chain.connect(lim);
          chain = lim;
          insertHandles[ins.insert_id] = { unit: 'limiter', node: lim };
        }
      }

      const pan = ctx.createStereoPanner();
      pan.pan.value = clamp(s.pan, -1, 1);
      const fader = ctx.createGain();
      const muted = s.kind === 'master' ? String(s.mute) === '1'
        : s.kind === 'track' ? (anyStripSolo ? !inSoloPath(s.strip) : String(s.mute) === '1')
          : (String(s.mute) === '1' || (anyStripSolo && !inSoloPath(s.strip)));
      let baseLvl = clamp(s.level, 0, 1.5);
      if (s.strip === 'master') baseLvl = clamp(songMap.master_volume !== undefined ? songMap.master_volume : baseLvl, 0, 1.5);
      fader.gain.value = muted ? 0 : baseLvl;

      chain.connect(pan);
      pan.connect(fader);

      let analyser = null;
      if (o.withAnalysers) {
        analyser = ctx.createAnalyser();
        analyser.fftSize = s.strip === 'master' ? 256 : 128;
        fader.connect(analyser);
      }
      // best-of-both (Codex audit F30): a longer tap on master so the oscilloscope draws the real output
      let scope = null;
      if (o.withAnalysers && s.strip === 'master') { scope = ctx.createAnalyser(); scope.fftSize = 2048; fader.connect(scope); }

      nodes[s.strip] = { strip: s, input, eqLow, eqMid, eqHigh, pan, fader, analyser, scope };
    }

    // Connect routes (only if acyclic!)
    if (!root.GroovyStore || !root.GroovyStore.detectRoutingCycle(routes)) {
      for (const r of routes) {
        const src = nodes[r.from_strip];
        const dst = nodes[r.to_strip];
        if (!src || !dst) continue;
        const g = ctx.createGain();
        g.gain.value = clamp(r.amount, 0, 1.5);
        const tap = String(r.pre_fader) === '1' ? src.pan : src.fader;
        tap.connect(g);
        g.connect(dst.input);
        routeGains[r.route] = g;
      }
    }

    const masterNode = nodes.master;
    if (masterNode) {
      masterNode.fader.connect(o.destination || ctx.destination);
    }

    return { nodes, insertHandles, routeGains, master: masterNode };
  }

  // best-of-both: when a key track hits, every duck insert keyed to it dips and recovers
  function applyDucks(graph, ev, when) {
    if (!graph || !graph.insertHandles) return;
    for (const h of Object.values(graph.insertHandles)) {
      if (h.unit !== 'duck' || h.key !== ev.track) continue;
      const floor = 1 - h.depth * clamp(ev.velocity, 0, 1);
      h.gain.cancelScheduledValues(when);
      h.gain.setValueAtTime(floor, when);
      h.gain.setTargetAtTime(1, when + 0.01, h.release / 3);
    }
  }

  // Schedule automation curves onto Web Audio AudioParams (works BOTH live & offline!)
  function scheduleAutomation(tables, graph, bpm, startTime, offsetBar) {
    const tm = makeTimeMap(tables, bpm); // best-of-both: meters
    const grouped = {};
    for (const a of (tables.automation || [])) {
      const k = `${a.target_table}|${a.target_key}|${a.param}`;
      if (!grouped[k]) grouped[k] = [];
      grouped[k].push(a);
    }
    for (const [k, pts] of Object.entries(grouped)) {
      const [tbl, key, param] = k.split('|');
      let audioParam = null;
      if (tbl === 'inserts' && graph.insertHandles[key]) {
        const h = graph.insertHandles[key];
        if (param === 'cutoff' && h.cutoff) audioParam = h.cutoff;
        else if (param === 'res' && h.res) audioParam = h.res;
      } else if (tbl === 'routes' && graph.routeGains[key] && param === 'amount') {
        audioParam = graph.routeGains[key].gain;
      } else if (tbl === 'strips' && graph.nodes[key]) {
        if (param === 'level') audioParam = graph.nodes[key].fader.gain;
        else if (param === 'pan') audioParam = graph.nodes[key].pan.pan;
      }
      if (!audioParam) continue;
      const sorted = pts.slice().sort((a, b) => Number(a.bar) - Number(b.bar));
      const initVal = evalAutomation(sorted, offsetBar);
      if (initVal !== null) {
        audioParam.setValueAtTime(Math.max(0.0001, initVal), startTime);
      }
      for (const p of sorted) {
        const pBar = Number(p.bar);
        if (pBar <= offsetBar) continue;
        const t = startTime + tm.barToSec(pBar) - tm.barToSec(offsetBar);
        const val = Number(p.value);
        if (p.curve === 'exp' && val > 0) {
          audioParam.exponentialRampToValueAtTime(Math.max(0.0001, val), t);
        } else {
          audioParam.linearRampToValueAtTime(val, t);
        }
      }
    }
  }

  // Trigger one note/drum voice directly from CSV instrument params + partials
  function triggerVoice(ctx, dest, noiseBuf, tables, ev, when) {
    const inst = (tables.instruments || []).find(i => i.instrument === ev.instrument);
    const engine = inst ? inst.engine : 'synth_poly';
    const p = {};
    for (const r of (tables.params || [])) {
      if (r.instrument === ev.instrument) p[r.param] = r.value;
    }
    const partials = (tables.partials || []).filter(r => r.instrument === ev.instrument);
    const vel = clamp(ev.velocity, 0.02, 1.0);
    const tuneSt = clamp(p.tune || 0, -24, 24);
    const baseHz = midiToHz(ev.midi + tuneSt);
    const dur = Math.max(0.025, ev.duration || 0.2);

    const aA = clamp(p.amp_a || 0.005, 0.001, 2.0);
    const aD = clamp(p.amp_d || 0.2, 0.01, 3.0);
    const aS = clamp(p.amp_s !== undefined ? p.amp_s : 0.4, 0, 1);
    const aR = clamp(p.amp_r || 0.15, 0.01, 4.0);

    // best-of-both: audio takes and the sampler (from Claude's ride)
    if (ev.kind === 'take' || engine === 'audio') {
      const buf = sampleBuffer(ctx, tables, ev.sample || p.sample || 'vox');
      const src = ctx.createBufferSource();
      src.buffer = buf;
      const g = ctx.createGain();
      const len = Math.min(dur, Math.max(0.02, buf.duration - (ev.offsetSec || 0)));
      g.gain.setValueAtTime(0.0001, when);
      g.gain.linearRampToValueAtTime(vel, when + 0.01);
      g.gain.setValueAtTime(vel, when + Math.max(0.011, len - 0.03));
      g.gain.linearRampToValueAtTime(0.0001, when + len);
      src.connect(g); g.connect(dest);
      src.start(when, Math.min(buf.duration - 0.01, ev.offsetSec || 0));
      src.stop(when + len + 0.02);
      return;
    }
    if (engine === 'sampler') {
      // the sample is cut into equal slices; the note picks the slice (MIDI note mod slices)
      const buf = sampleBuffer(ctx, tables, p.sample || 'vox');
      const sl = Math.max(1, Math.round(Number(p.slices) || 8));
      const slice = ((Math.round(ev.midi) % sl) + sl) % sl;
      const sd = buf.duration / sl;
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.playbackRate.value = Math.pow(2, tuneSt / 12);
      const flt = ctx.createBiquadFilter();
      flt.type = p.filter_type || 'lowpass';
      flt.frequency.value = clamp(p.cutoff || 6000, 60, 18000);
      flt.Q.value = clamp(p.res || 0.8, 0.5, 16);
      const env = ctx.createGain();
      const len = Math.min(sd, dur + aR);
      env.gain.setValueAtTime(0.0001, when);
      env.gain.linearRampToValueAtTime(vel * 0.9, when + aA);
      env.gain.setValueAtTime(vel * 0.9, when + Math.max(aA + 0.001, len - aR));
      env.gain.linearRampToValueAtTime(0.0001, when + len);
      // best-of-both (audit BUG-05): bend and mod reach the sampler too (detune in cents, +-2 semitones; vibrato)
      if (ev.bend) for (const [dt, v] of ev.bend) src.detune.setValueAtTime(clamp(v, -1, 1) * 200, when + dt);
      if (ev.mod && ev.mod.some(([, v]) => v > 0.001)) {
        const vib = ctx.createOscillator(); vib.frequency.value = 5.5;
        const vg = ctx.createGain(); vg.gain.value = 0;
        for (const [dt, v] of ev.mod) vg.gain.setValueAtTime(clamp(v, 0, 1) * 45, when + dt);
        vib.connect(vg); vg.connect(src.detune); vib.start(when); vib.stop(when + len + 0.02);
      }
      src.connect(flt); flt.connect(env); env.connect(dest);
      src.start(when, slice * sd);
      src.stop(when + len + 0.02);
      return;
    }

    // Drum engines
    if (engine === 'drum_kick') {
      const osc = ctx.createOscillator();
      osc.type = p.osc_wave || 'sine';
      const f0 = Math.max(38, baseHz * 0.78);
      const pEnvSt = clamp(p.pitch_env || 26, 0, 48);
      const fStart = f0 * Math.pow(2, pEnvSt / 12);
      osc.frequency.setValueAtTime(fStart, when);
      osc.frequency.exponentialRampToValueAtTime(f0, when + 0.055);
      const env = ctx.createGain();
      env.gain.setValueAtTime(0.0001, when);
      env.gain.linearRampToValueAtTime(vel * 0.95, when + aA);
      env.gain.exponentialRampToValueAtTime(0.0001, when + aA + aD + aR);
      const drv = ctx.createWaveShaper();
      drv.curve = makeDriveCurve(p.drive || 0.2);
      osc.connect(drv); drv.connect(env); env.connect(dest);
      osc.start(when); osc.stop(when + aA + aD + aR + 0.03);
      // Click transient
      if (Number(p.noise_level) > 0.01) {
        const ns = ctx.createBufferSource(); ns.buffer = noiseBuf;
        const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 1800; bp.Q.value = 1.2;
        const ng = ctx.createGain();
        ng.gain.setValueAtTime(vel * Number(p.noise_level) * 0.45, when);
        ng.gain.exponentialRampToValueAtTime(0.0001, when + 0.018);
        ns.connect(bp); bp.connect(ng); ng.connect(dest);
        ns.start(when); ns.stop(when + 0.025);
      }
      return;
    }

    if (engine === 'drum_snare') {
      // Body tone
      const osc = ctx.createOscillator();
      osc.type = p.osc_wave || 'triangle';
      osc.frequency.setValueAtTime(215 * Math.pow(2, tuneSt / 12), when);
      osc.frequency.exponentialRampToValueAtTime(145 * Math.pow(2, tuneSt / 12), when + 0.06);
      const og = ctx.createGain();
      og.gain.setValueAtTime(vel * 0.55, when);
      og.gain.exponentialRampToValueAtTime(0.0001, when + 0.11);
      osc.connect(og); og.connect(dest);
      osc.start(when); osc.stop(when + 0.13);
      // Snare wires
      const ns = ctx.createBufferSource(); ns.buffer = noiseBuf;
      const bp = ctx.createBiquadFilter();
      bp.type = p.filter_type || 'bandpass';
      bp.frequency.value = clamp(p.cutoff || 1850, 200, 12000);
      bp.Q.value = clamp(p.res || 1.1, 0.5, 10);
      const ng = ctx.createGain();
      ng.gain.setValueAtTime(vel * clamp(p.noise_level || 0.85, 0, 1) * 0.65, when);
      ng.gain.exponentialRampToValueAtTime(0.0001, when + aD + aR);
      ns.connect(bp); bp.connect(ng); ng.connect(dest);
      ns.start(when); ns.stop(when + aD + aR + 0.03);
      return;
    }

    if (engine === 'drum_clap') {
      for (const offset of [0, 0.011, 0.022]) {
        const ns = ctx.createBufferSource(); ns.buffer = noiseBuf;
        const bp = ctx.createBiquadFilter();
        bp.type = 'bandpass';
        bp.frequency.value = clamp(p.cutoff || 1350, 300, 8000);
        bp.Q.value = clamp(p.res || 1.8, 0.5, 10);
        const ng = ctx.createGain();
        const isLast = offset > 0.015;
        const tail = isLast ? (aD + aR) : 0.025;
        ng.gain.setValueAtTime(vel * (isLast ? 0.52 : 0.36), when + offset);
        ng.gain.exponentialRampToValueAtTime(0.0001, when + offset + tail);
        ns.connect(bp); bp.connect(ng); ng.connect(dest);
        ns.start(when + offset); ns.stop(when + offset + tail + 0.02);
      }
      return;
    }

    if (engine === 'drum_hat' || engine === 'drum_shaker') {
      const isOpen = engine === 'drum_hat' && ev.midi >= 45;
      const tail = isOpen ? Math.max(0.26, aD * 3.8) : (aD + aR);
      const ns = ctx.createBufferSource(); ns.buffer = noiseBuf;
      const flt = ctx.createBiquadFilter();
      flt.type = p.filter_type || (engine === 'drum_hat' ? 'highpass' : 'bandpass');
      flt.frequency.value = clamp(p.cutoff || 5800, 500, 14000);
      flt.Q.value = clamp(p.res || 1.5, 0.5, 10);
      const ng = ctx.createGain();
      ng.gain.setValueAtTime(0.0001, when);
      ng.gain.linearRampToValueAtTime(vel * (isOpen ? 0.34 : 0.28), when + aA);
      ng.gain.exponentialRampToValueAtTime(0.0001, when + aA + tail);
      ns.connect(flt); flt.connect(ng); ng.connect(dest);
      ns.start(when); ns.stop(when + aA + tail + 0.02);
      return;
    }

    // Melodic Synthesizer (Dual Osc + Sub + Additive Partials from partials.csv + Filter Env + LFO)
    const sum = ctx.createGain();
    sum.gain.value = 1;

    const flt = ctx.createBiquadFilter();
    flt.type = p.filter_type || 'lowpass';
    const baseCut = clamp(p.cutoff || 1600, 60, 16000);
    const fEnvOct = clamp(p.filter_env || 1.5, -4, 4);
    const peakCut = clamp(baseCut * Math.pow(2, fEnvOct * (0.4 + 0.6 * vel)), 60, 18000);
    flt.Q.value = clamp(p.res || 1.5, 0.5, 16);
    flt.frequency.setValueAtTime(baseCut, when);
    flt.frequency.linearRampToValueAtTime(peakCut, when + clamp(p.filter_a || 0.008, 0.001, 2));
    flt.frequency.exponentialRampToValueAtTime(Math.max(60, baseCut), when + clamp(p.filter_a || 0.008, 0.001, 2) + clamp(p.filter_d || 0.25, 0.01, 3));

    const amp = ctx.createGain();
    const peakAmp = vel * (engine === 'synth_sub' ? 0.52 : 0.28);
    const sustainAmp = Math.max(0.0001, peakAmp * Math.max(0.02, aS));
    amp.gain.setValueAtTime(0.0001, when);
    amp.gain.linearRampToValueAtTime(peakAmp, when + aA);
    amp.gain.exponentialRampToValueAtTime(sustainAmp, when + aA + aD);
    const relStart = Math.max(when + aA + 0.01, when + dur);
    amp.gain.setValueAtTime(sustainAmp, relStart);
    amp.gain.exponentialRampToValueAtTime(0.0001, relStart + aR);
    const stopAt = relStart + aR + 0.04;

    let head = sum;
    if (Number(p.drive) > 0.02) {
      const ws = ctx.createWaveShaper();
      ws.curve = makeDriveCurve(p.drive);
      head.connect(ws);
      head = ws;
    }
    head.connect(flt);
    flt.connect(amp);
    amp.connect(dest);

    const oscs = [];
    const o1 = ctx.createOscillator();
    o1.type = p.osc_wave || 'sawtooth';
    o1.frequency.setValueAtTime(baseHz, when);
    const o1g = ctx.createGain(); o1g.gain.value = 0.55;
    o1.connect(o1g); o1g.connect(sum);
    oscs.push(o1);

    const o2 = ctx.createOscillator();
    o2.type = p.osc2_wave || 'triangle';
    o2.frequency.setValueAtTime(baseHz, when);
    o2.detune.setValueAtTime(clamp(p.osc2_detune || 6, -50, 50), when);
    const o2g = ctx.createGain(); o2g.gain.value = 0.35;
    o2.connect(o2g); o2g.connect(sum);
    oscs.push(o2);

    if (Number(p.sub_level) > 0.02) {
      const sub = ctx.createOscillator();
      sub.type = 'sine';
      sub.frequency.setValueAtTime(baseHz * 0.5, when);
      const sg = ctx.createGain(); sg.gain.value = clamp(p.sub_level, 0, 1) * 0.55;
      sub.connect(sg); sg.connect(sum);
      oscs.push(sub);
    }

    // Additive partials from partials.csv
    for (const part of partials) {
      const ratio = Number(part.ratio) || 1;
      if (baseHz * ratio > 16000) continue;
      const po = ctx.createOscillator();
      po.type = 'sine';
      po.frequency.setValueAtTime(baseHz * ratio, when);
      const pg = ctx.createGain();
      const pAmp = clamp(part.amp, 0, 1) * 0.25;
      const pDec = clamp(part.decay, 0.05, 1) * Math.max(0.15, dur);
      pg.gain.setValueAtTime(pAmp, when);
      pg.gain.exponentialRampToValueAtTime(0.0001, when + pDec + 0.05);
      po.connect(pg); pg.connect(sum);
      oscs.push(po);
    }

    // LFO modulation
    if (Number(p.lfo_depth) > 0.01) {
      const lfo = ctx.createOscillator();
      lfo.type = p.lfo_wave || 'sine';
      lfo.frequency.value = clamp(p.lfo_rate || 3, 0.1, 16);
      const lg = ctx.createGain();
      const tgt = p.lfo_target || 'cutoff';
      if (tgt === 'pitch') {
        lg.gain.value = clamp(p.lfo_depth, 0, 1) * 28;
        lfo.connect(lg); lg.connect(o1.detune); lg.connect(o2.detune);
      } else if (tgt === 'amp') {
        lg.gain.value = clamp(p.lfo_depth, 0, 1) * peakAmp * 0.35;
        lfo.connect(lg); lg.connect(amp.gain);
      } else {
        lg.gain.value = clamp(p.lfo_depth, 0, 1) * baseCut * 0.5;
        lfo.connect(lg); lg.connect(flt.frequency);
      }
      lfo.start(when); lfo.stop(stopAt);
    }

    // best-of-both: pitch-bend lane moves every oscillator (+-2 semitones); mod-wheel lane adds vibrato
    if (ev.bend) {
      for (const o of oscs) {
        for (const [dt, v] of ev.bend) o.detune.setValueAtTime((o === o2 ? clamp(p.osc2_detune || 6, -50, 50) : 0) + clamp(v, -1, 1) * 200, when + dt);
      }
    }
    if (ev.mod && ev.mod.some(([, v]) => v > 0.001)) {
      const vib = ctx.createOscillator();
      vib.frequency.value = 5.5;
      const vg = ctx.createGain();
      vg.gain.value = 0;
      for (const [dt, v] of ev.mod) vg.gain.setValueAtTime(clamp(v, 0, 1) * 45, when + dt);
      vib.connect(vg);
      for (const o of oscs) vg.connect(o.detune);
      vib.start(when); vib.stop(stopAt);
    }

    for (const o of oscs) { o.start(when); o.stop(stopAt); }
  }

  function triggerMetronome(ctx, dest, when, accent) {
    const osc = ctx.createOscillator();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(accent ? 1320 : 880, when);
    const g = ctx.createGain();
    g.gain.setValueAtTime(accent ? 0.22 : 0.12, when);
    g.gain.exponentialRampToValueAtTime(0.0001, when + 0.035);
    osc.connect(g); g.connect(dest);
    osc.start(when); osc.stop(when + 0.04);
  }

  // Encode stereo AudioBuffer -> 16-bit PCM RIFF WAV Uint8Array
  function encodeWav(audioBuffer) {
    const numCh = audioBuffer.numberOfChannels;
    const sr = audioBuffer.sampleRate;
    const frames = audioBuffer.length;
    const bytesPerSample = 2;
    const blockAlign = numCh * bytesPerSample;
    const dataSize = frames * blockAlign;
    const buf = new ArrayBuffer(44 + dataSize);
    const view = new DataView(buf);
    function str(off, s) { for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i)); }
    str(0, 'RIFF');
    view.setUint32(4, 36 + dataSize, true);
    str(8, 'WAVE');
    str(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, numCh, true);
    view.setUint32(24, sr, true);
    view.setUint32(28, sr * blockAlign, true);
    view.setUint16(32, blockAlign, true);
    view.setUint16(34, 16, true);
    str(36, 'data');
    view.setUint32(40, dataSize, true);
    const chs = [];
    for (let c = 0; c < numCh; c++) chs.push(audioBuffer.getChannelData(c));
    let off = 44;
    for (let i = 0; i < frames; i++) {
      for (let c = 0; c < numCh; c++) {
        const s = Math.max(-1, Math.min(1, chs[c][i]));
        view.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
        off += 2;
      }
    }
    return new Uint8Array(buf);
  }

  // Render full song offline via OfflineAudioContext -> { wavBytes, buffer, stats, barRms }
  async function renderOfflineWav(tables, opts) {
    const o = opts || {};
    const sr = o.sampleRate || 44100;
    const compiled = compileEvents(tables, { mode: 'song' });
    const tailSec = o.tailSec !== undefined ? o.tailSec : 1.5;
    const totalSec = compiled.totalSec + tailSec;
    const length = Math.ceil(totalSec * sr);
    const oac = new OfflineAudioContext(2, length, sr);
    const songMap = {};
    for (const r of (tables.song || [])) songMap[r.param] = r.value;
    const seed = Number(songMap.seed) || 2026;
    const graph = buildMixerGraph(oac, tables, compiled.bpm, seed, { withAnalysers: false });
    scheduleAutomation(tables, graph, compiled.bpm, 0, 1.0);
    const noiseBuf = createNoiseBuffer(oac, seed, 2.0);

    for (const ev of compiled.events) {
      const stripNode = graph.nodes[ev.strip] || graph.master;
      if (stripNode) triggerVoice(oac, stripNode.input, noiseBuf, tables, ev, ev.time);
      applyDucks(graph, ev, ev.time); // best-of-both
    }

    const buffer = await oac.startRendering();
    const l = buffer.getChannelData(0);
    const r = buffer.getChannelData(1);
    let peak = 0, sumSq = 0;
    for (let i = 0; i < l.length; i++) {
      const a = Math.abs(l[i]), b = Math.abs(r[i]);
      if (a > peak) peak = a;
      if (b > peak) peak = b;
      sumSq += 0.5 * (l[i] * l[i] + r[i] * r[i]);
    }
    const rms = Math.sqrt(sumSq / Math.max(1, l.length));
    const barRms = [];
    for (let b = 0; b < compiled.totalBars; b++) {
      const s0 = Math.floor(compiled.timeMap.barToSec(b + 1) * sr);
      const s1 = Math.min(l.length, Math.floor(compiled.timeMap.barToSec(b + 2) * sr));
      let sq = 0;
      for (let i = s0; i < s1; i++) sq += 0.5 * (l[i] * l[i] + r[i] * r[i]);
      barRms.push(Math.sqrt(sq / Math.max(1, s1 - s0)));
    }
    const wavBytes = encodeWav(buffer);
    return {
      wavBytes,
      buffer,
      barRms,
      stats: {
        sampleRate: sr,
        channels: 2,
        totalBars: compiled.totalBars,
        bpm: compiled.bpm,
        durationSec: +totalSec.toFixed(3),
        songSec: +compiled.totalSec.toFixed(3),
        eventCount: compiled.events.length,
        peakLinear: +peak.toFixed(5),
        peakDb: peak > 0 ? +(20 * Math.log10(peak)).toFixed(2) : -99,
        rmsDb: rms > 0 ? +(20 * Math.log10(rms)).toFixed(2) : -99,
        wavBytes: wavBytes.length,
      },
    };
  }

  // Standard MIDI File (SMF Type 1) exporter — pure binary builder, zero libs
  function exportMidi(tables) {
    const compiled = compileEvents(tables, { mode: 'song' });
    const tpq = 480;
    const usPerQuarter = Math.round(60000000 / compiled.bpm);

    function vlq(n) {
      let v = Math.max(0, Math.round(n));
      const out = [v & 0x7F];
      while ((v >>= 7) > 0) out.unshift((v & 0x7F) | 0x80);
      return out;
    }
    function u16(n) { return [(n >> 8) & 0xFF, n & 0xFF]; }
    function u32(n) { return [(n >>> 24) & 0xFF, (n >>> 16) & 0xFF, (n >>> 8) & 0xFF, n & 0xFF]; }
    function ascii(s) { return Array.from(String(s)).map(c => c.charCodeAt(0) & 0x7F); }
    function makeTrack(bytes) {
      return [...ascii('MTrk'), ...u32(bytes.length), ...bytes];
    }

    const tracksOut = [];
    // Tempo track (track 0)
    const t0 = [
      0x00, 0xFF, 0x51, 0x03, (usPerQuarter >> 16) & 0xFF, (usPerQuarter >> 8) & 0xFF, usPerQuarter & 0xFF,
    ];
    // best-of-both: one time-signature event per meters.csv row (16 steps = 4/4, 12 = 3/4, 14 = 7/8 ...)
    let lastMeterTick = 0;
    for (const m of compiled.timeMap.meters) {
      const tick = Math.round(barToStep(compiled.timeMap.meters, m.bar) * tpq / 4);
      const [num, den] = meterSig(m); // best-of-both (audit BUG-04): 6/8 stays 6/8, odd step counts stay whole
      t0.push(...vlq(tick - lastMeterTick), 0xFF, 0x58, 0x04, num, Math.log2(den), 0x18, 0x08);
      lastMeterTick = tick;
    }
    t0.push(0x00, 0xFF, 0x2F, 0x00);
    tracksOut.push(makeTrack(t0));

    const tracks = (tables.tracks || []).slice().sort((a, b) => Number(a.order) - Number(b.order));
    let melCh = 0;
    for (const tr of tracks) {
      const isDrum = tr.kind === 'drum';
      const ch = isDrum ? 9 : (melCh === 9 ? ++melCh : melCh++);
      const trEvents = compiled.events.filter(e => e.track === tr.track && e.kind !== 'take');
      const msgs = [];
      const secPerTick = (60 / compiled.bpm) / tpq;
      for (const ev of trEvents) {
        const tickOn = Math.max(0, Math.round(ev.time / secPerTick));
        const tickOff = Math.max(tickOn + 1, Math.round((ev.time + ev.duration) / secPerTick));
        const vel7 = Math.max(1, Math.min(127, Math.round(ev.velocity * 127)));
        const pitch = Math.max(0, Math.min(127, Math.round(ev.midi)));
        msgs.push({ tick: tickOn, order: 1, bytes: [0x90 | (ch & 0x0F), pitch, vel7] });
        // best-of-both: bend lane as pitch-bend messages, mod lane as CC1
        for (const [dt, v] of (ev.bend || [])) {
          const b14 = Math.max(0, Math.min(16383, Math.round(8192 + clamp(v, -1, 1) * 8191)));
          msgs.push({ tick: Math.round((ev.time + dt) / secPerTick), order: 0.5, bytes: [0xE0 | (ch & 0x0F), b14 & 0x7F, (b14 >> 7) & 0x7F] });
        }
        for (const [dt, v] of (ev.mod || [])) {
          msgs.push({ tick: Math.round((ev.time + dt) / secPerTick), order: 0.5, bytes: [0xB0 | (ch & 0x0F), 1, Math.round(clamp(v, 0, 1) * 127)] });
        }
        // best-of-both (audit BUG-05): a bent or modulated note hands the wheels back to centre/zero when it ends,
        // so the next (unbent) pattern is not left bent in another DAW
        if (ev.bend && ev.bend.some(([, v]) => Math.abs(v) > 0.001)) msgs.push({ tick: tickOff, order: -0.5, bytes: [0xE0 | (ch & 0x0F), 0x00, 0x40] });
        if (ev.mod && ev.mod.some(([, v]) => v > 0.001)) msgs.push({ tick: tickOff, order: -0.5, bytes: [0xB0 | (ch & 0x0F), 1, 0] });
        msgs.push({ tick: tickOff, order: 0, bytes: [0x80 | (ch & 0x0F), pitch, 0] });
      }
      msgs.sort((a, b) => a.tick - b.tick || a.order - b.order);
      const nameBytes = ascii(tr.name || tr.track);
      const body = [0x00, 0xFF, 0x03, ...vlq(nameBytes.length), ...nameBytes];
      let lastTick = 0;
      for (const m of msgs) {
        body.push(...vlq(m.tick - lastTick), ...m.bytes);
        lastTick = m.tick;
      }
      body.push(0x00, 0xFF, 0x2F, 0x00);
      tracksOut.push(makeTrack(body));
    }

    const header = [...ascii('MThd'), ...u32(6), ...u16(1), ...u16(tracksOut.length), ...u16(tpq)];
    const all = header.concat(...tracksOut);
    return new Uint8Array(all);
  }

  // Real-time interactive Web Audio player
  function createLiveEngine(store) {
    let ctx = null;
    let graph = null;
    let noiseBuf = null;
    let playing = false;
    let startCtxTime = 0;
    let startBarOffset = 1.0;
    let curBar = 1.0;
    let nextSchedIdx = 0;
    let compiled = null;
    let timer = null;
    let lastMetroStep = -1; // best-of-both: absolute step of the last click
    let activeHits = []; // { track, midi, time, color, vel } for visualizers
    let mediaDest = null;

    function ensureContext() {
      if (!ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        ctx = new AC({ sampleRate: 44100 });
        mediaDest = ctx.createMediaStreamDestination ? ctx.createMediaStreamDestination() : null;
      }
      if (ctx.state === 'suspended') ctx.resume();
      return ctx;
    }

    function rebuildGraph() {
      if (!ctx) return;
      const bpm = store.getSongNum('bpm', 118);
      const seed = store.getSongNum('seed', 2026);
      // Disconnect previous master cleanly
      if (graph && graph.master) {
        try { graph.master.fader.disconnect(); } catch (_) {}
      }
      noiseBuf = createNoiseBuffer(ctx, seed, 2.0);
      graph = buildMixerGraph(ctx, store.tables, bpm, seed, { withAnalysers: true });
      if (mediaDest && graph.master) {
        graph.master.fader.connect(mediaDest);
      }
      if (playing) {
        scheduleAutomation(store.tables, graph, bpm, ctx.currentTime, curBar);
      }
    }

    function auditionNote(trackId, midi, vel, durSec, extra) {
      if (store.getSong('sound_enabled', '0') !== '1') return;
      ensureContext();
      if (!graph) rebuildGraph();
      const tr = (store.tables.tracks || []).find(t => t.track === trackId);
      if (!tr) return;
      const stripNode = graph.nodes[tr.strip] || graph.master;
      const ev = Object.assign({ track: trackId, instrument: tr.instrument, strip: tr.strip, midi, velocity: vel || 0.85, duration: durSec || 0.35, color: tr.color }, extra || {});
      triggerVoice(ctx, stripNode.input, noiseBuf, store.tables, ev, ctx.currentTime + 0.005);
      activeHits.push({ track: trackId, midi, at: performance.now(), color: tr.color, vel: ev.velocity });
    }

    function start(fromBar, selectedPattern) {
      if (store.getSong('sound_enabled', '0') !== '1') {
        store.setCell('song', { param: 'sound_enabled' }, 'value', '1', 'Enable browser audio');
      }
      ensureContext();
      const mode = store.getSong('mode', 'song');
      compiled = compileEvents(store.tables, { mode, pattern: selectedPattern });
      rebuildGraph();
      startBarOffset = fromBar !== undefined ? fromBar : curBar;
      if (startBarOffset < 1 || startBarOffset > compiled.totalBars + 0.99) startBarOffset = 1.0;
      startCtxTime = ctx.currentTime + 0.04;
      scheduleAutomation(store.tables, graph, compiled.bpm, startCtxTime, startBarOffset);
      const startSec = compiled.timeMap.barToSec(startBarOffset);
      nextSchedIdx = compiled.events.findIndex(e => e.time >= startSec - 0.001);
      if (nextSchedIdx < 0) nextSchedIdx = compiled.events.length;
      lastMetroStep = startSec / compiled.stepSec - 0.01;
      playing = true;
      if (timer) clearInterval(timer);
      timer = setInterval(tick, 25);
    }

    function stop(resetBar) {
      playing = false;
      if (timer) { clearInterval(timer); timer = null; }
      if (resetBar) curBar = 1.0;
      if (graph) rebuildGraph();
    }

    function seek(bar) {
      curBar = Math.max(1.0, bar);
      if (playing) {
        start(curBar);
      }
    }

    function tick() {
      if (!playing || !ctx || !compiled) return;
      const now = ctx.currentTime;
      const elapsed = Math.max(0, now - startCtxTime);
      const barSec = compiled.barSec;
      const loopOn = store.getSong('loop', '0') === '1' || store.getSong('mode', 'song') === 'pattern';
      const loopStart = store.getSong('mode', 'song') === 'pattern' ? 1 : clamp(store.getSongNum('loop_start_bar', 1), 1, compiled.totalBars);
      const loopEnd = store.getSong('mode', 'song') === 'pattern' ? compiled.totalBars : clamp(store.getSongNum('loop_end_bar', compiled.totalBars), loopStart, compiled.totalBars);
      const endBar = loopOn ? (loopEnd + 1) : (compiled.totalBars + 1);

      const tmap = compiled.timeMap; // best-of-both: meters
      curBar = tmap.secToBar(tmap.barToSec(startBarOffset) + elapsed);
      if (curBar >= endBar) {
        if (loopOn) {
          startBarOffset = loopStart;
          startCtxTime = now + 0.02;
          curBar = loopStart;
          const lsSec = tmap.barToSec(loopStart);
          nextSchedIdx = compiled.events.findIndex(e => e.time >= lsSec - 0.001);
          if (nextSchedIdx < 0) nextSchedIdx = compiled.events.length;
          scheduleAutomation(store.tables, graph, compiled.bpm, startCtxTime, loopStart);
          lastMetroStep = tmap.barToSec(loopStart) / tmap.stepSec - 0.01;
        } else {
          stop(true);
          return;
        }
      }

      const lookaheadSec = 0.12;
      const songNowSec = tmap.barToSec(curBar);
      const horizonSec = songNowSec + lookaheadSec;
      while (nextSchedIdx < compiled.events.length && compiled.events[nextSchedIdx].time <= horizonSec) {
        const ev = compiled.events[nextSchedIdx++];
        if (ev.bar >= endBar) break;
        const when = startCtxTime + (ev.time - tmap.barToSec(startBarOffset));
        if (when >= now - 0.02) {
          const stripNode = graph.nodes[ev.strip] || graph.master;
          if (stripNode) triggerVoice(ctx, stripNode.input, noiseBuf, store.tables, ev, Math.max(now, when));
          applyDucks(graph, ev, Math.max(now, when)); // best-of-both
          const delayMs = Math.max(0, (when - now) * 1000);
          setTimeout(() => {
            activeHits.push({ track: ev.track, midi: ev.midi, at: performance.now(), color: ev.color, vel: ev.velocity });
            if (activeHits.length > 64) activeHits.shift();
          }, delayMs);
        }
      }

      // Metronome click
      if (store.getSong('metronome', '0') === '1' && graph.master) {
        // best-of-both (audit BUG-04): a click on every beat of each bar's own meter (quarters in 4/4, eighths
        // in 7/8), counted from the bar's start, so downbeats stay on the bar after any odd meter; accent on each.
        const nowStep = tmap.barToSec(curBar) / tmap.stepSec;
        for (let nb = nextBeat(tmap.meters, lastMetroStep); nb.step <= nowStep + 1.4; nb = nextBeat(tmap.meters, lastMetroStep)) {
          lastMetroStep = nb.step;
          const when = startCtxTime + (nb.step * tmap.stepSec - tmap.barToSec(startBarOffset));
          if (when >= now - 0.01) triggerMetronome(ctx, graph.master.input, Math.max(now, when), nb.downbeat);
        }
      }
    }

    function getMeters() {
      const levels = {};
      if (!graph) return { levels, fft: null, limiterGr: 0 };
      const tmp = new Float32Array(128);
      for (const [id, n] of Object.entries(graph.nodes)) {
        if (!n.analyser) { levels[id] = 0; continue; }
        n.analyser.getFloatTimeDomainData(tmp);
        let sq = 0;
        for (let i = 0; i < tmp.length; i++) sq += tmp[i] * tmp[i];
        levels[id] = Math.min(1, Math.sqrt(sq / tmp.length) * 3.2);
      }
      let fft = null;
      if (graph.master && graph.master.analyser) {
        fft = new Uint8Array(graph.master.analyser.frequencyBinCount);
        graph.master.analyser.getByteFrequencyData(fft);
      }
      let scope = null;
      if (graph.master && graph.master.scope) { scope = new Float32Array(graph.master.scope.fftSize); graph.master.scope.getFloatTimeDomainData(scope); }
      let limiterGr = 0;
      for (const h of Object.values(graph.insertHandles)) {
        if (h.unit === 'limiter' && h.node && typeof h.node.reduction === 'number') {
          limiterGr = Math.min(limiterGr, h.node.reduction);
        }
      }
      return { levels, fft, limiterGr, scope };
    }

    function getRecentHits(windowMs) {
      const cut = performance.now() - (windowMs || 450);
      activeHits = activeHits.filter(h => h.at >= cut);
      return activeHits;
    }

    return {
      get playing() { return playing; },
      get curBar() { return curBar; },
      get audioStream() { return mediaDest ? mediaDest.stream : null; },
      get context() { return ctx; },
      get compiled() { return compiled; },
      get graph() { return graph; },
      ensureContext,
      rebuildGraph,
      auditionNote,
      start,
      stop,
      seek,
      getMeters,
      getRecentHits,
    };
  }

  const api = {
    mulberry32,
    midiToHz,
    stepDurationSec,
    swingOffsetSec,
    evalAutomation,
    compileEvents,
    buildMixerGraph,
    scheduleAutomation,
    triggerVoice,
    encodeWav,
    renderOfflineWav,
    exportMidi,
    createLiveEngine,
    // best-of-both
    makeTimeMap,
    meterList,
    meterSig,
    nextBeat,
    barBeat,
    putSample,
    sampleBuffer,
    forgetBuffers,
    samplePeaks,
    applyDucks,
    RUNTIME_SAMPLES,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GroovyAudio = api;
})(typeof window !== 'undefined' ? window : globalThis);
