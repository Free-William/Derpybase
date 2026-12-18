// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Groovy Rebuild Audio Engine: Web Audio modular mixer (strips, 3-band EQ,
// routes, inserts: drive/filter/chorus/delay/reverb/limit), Studio FEEL
// synth voice alignment, and additive partial sampler from rows.
(function (root) {
  'use strict';

  const STORE_KEY = 'derpy-groovy-mute';

  function loadMuted() {
    try {
      const v = root.localStorage && root.localStorage.getItem(STORE_KEY);
      if (v === '0') return false;
      if (v === '1') return true;
    } catch (_e) { /* ignore */ }
    return true; // muted by default (gamer check + Studio calm rule)
  }

  function saveMuted(m) {
    try {
      if (root.localStorage) root.localStorage.setItem(STORE_KEY, m ? '1' : '0');
    } catch (_e) { /* ignore */ }
  }

  function makeNoiseBuffer(ctx) {
    const len = Math.floor(ctx.sampleRate * 1.5);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = buf.getChannelData(0);
    let s = 1337;
    for (let i = 0; i < len; i++) {
      s = (s * 16807) % 2147483647;
      d[i] = (s / 1073741823.5) - 1;
    }
    return buf;
  }

  function makeReverbImpulse(ctx, seconds) {
    const dur = Math.max(0.2, Math.min(6, Number(seconds) || 1.8));
    const len = Math.floor(ctx.sampleRate * dur);
    const buf = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      for (let i = 0; i < len; i++) {
        d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.4);
      }
    }
    return buf;
  }

  function makeDriveCurve(amount) {
    const k = Math.max(1, Number(amount || 0.2) * 80);
    const n = 256;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (i * 2) / n - 1;
      curve[i] = ((3 + k) * x * 20 * (Math.PI / 180)) / (Math.PI + k * Math.abs(x));
    }
    return curve;
  }

  function createAudioEngine(engine) {
    let ctx = null;
    let noiseBuf = null;
    let muted = loadMuted();
    let playing = false;
    let rafId = null;
    let startWall = 0;
    let currentSchedule = null;
    let nextEventIdx = 0;
    let lastTriggered = [];
    const stripLevels = Object.create(null);
    let onTick = null;

    function ensureCtx() {
      if (ctx) return ctx;
      const AC = root.AudioContext || root.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      noiseBuf = makeNoiseBuffer(ctx);
      return ctx;
    }

    function synthVoice(c, dest, t, ev, tables) {
      const g = c.createGain();
      const vel = Math.max(0.02, Math.min(1, ev.velocity)) * Math.max(0.05, ev.gain || 0.8);
      const dur = Math.max(0.04, Math.min(4, ev.duration || 0.2));
      const f = ev.hz || 110;
      g.gain.setValueAtTime(0.0001, t);
      g.connect(dest);

      // Additive partial sampler if channel has a sampler instrument + matching zone
      const inst = (tables.instruments || []).find(i => i.channel === ev.channel);
      if (inst && ev.midi != null) {
        const zones = (tables.zones || []).filter(z => z.instrument === inst.instrument);
        let played = false;
        zones.forEach(z => {
          const lo = engine.pitchToMidi(z.low);
          const hi = engine.pitchToMidi(z.high);
          if ((lo != null && ev.midi < lo) || (hi != null && ev.midi > hi)) return;
          const partials = (tables.partials || []).filter(p => p.sample === z.sample);
          if (!partials.length) return;
          played = true;
          const zGain = Number(z.gain || 1);
          partials.forEach(p => {
            const pAmp = Number(p.amp || 0.3) * vel * zGain * 0.25;
            const pAtk = Math.max(0.002, Number(p.attack || 0.01));
            const pDec = Math.max(0.05, Number(p.decay || dur));
            const pg = c.createGain();
            pg.gain.setValueAtTime(0.0001, t);
            pg.gain.linearRampToValueAtTime(pAmp, t + pAtk);
            pg.gain.exponentialRampToValueAtTime(0.0001, t + pAtk + pDec);
            pg.connect(dest);
            if (p.kind === 'noise' && noiseBuf) {
              const ns = c.createBufferSource();
              ns.buffer = noiseBuf;
              const flt = c.createBiquadFilter();
              flt.type = 'bandpass';
              flt.frequency.setValueAtTime(Math.min(12000, f * Number(p.ratio || 1)), t);
              flt.Q.value = 4;
              ns.connect(flt);
              flt.connect(pg);
              ns.start(t);
              ns.stop(t + pAtk + pDec + 0.02);
            } else {
              const osc = c.createOscillator();
              osc.type = 'sine';
              osc.frequency.setValueAtTime(Math.min(14000, f * Number(p.ratio || 1)), t);
              osc.connect(pg);
              osc.start(t);
              osc.stop(t + pAtk + pDec + 0.02);
            }
          });
        });
        if (played) return;
      }

      const v = ev.voice || (ev.kind === 'drum' ? 'kick' : ev.kind === 'bass' ? 'pluck' : 'chime');
      if (v === 'kick') {
        const osc = c.createOscillator();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(f * 2.6, t);
        osc.frequency.exponentialRampToValueAtTime(Math.max(25, f), t + 0.12);
        g.gain.linearRampToValueAtTime(vel * 0.6, t + 0.004);
        g.gain.exponentialRampToValueAtTime(0.0001, t + 0.24);
        osc.connect(g);
        osc.start(t);
        osc.stop(t + 0.26);
      } else if (v === 'snare' || v === 'clap' || v === 'hat' || v === 'ohat' || v === 'shake') {
        if (noiseBuf) {
          const ns = c.createBufferSource();
          ns.buffer = noiseBuf;
          const flt = c.createBiquadFilter();
          flt.type = v === 'hat' || v === 'ohat' ? 'highpass' : 'bandpass';
          flt.frequency.setValueAtTime(f || 2200, t);
          flt.Q.value = 1.2;
          const d = v === 'ohat' ? 0.22 : v === 'hat' ? 0.045 : 0.12;
          g.gain.linearRampToValueAtTime(vel * 0.35, t + 0.003);
          g.gain.exponentialRampToValueAtTime(0.0001, t + d);
          ns.connect(flt);
          flt.connect(g);
          ns.start(t);
          ns.stop(t + d + 0.02);
        }
      } else {
        const osc = c.createOscillator();
        const snd = (tables.sounds || []).find(s => s.sound === ev.sound);
        osc.type = (snd && snd.wave) || (v === 'pluck' ? 'triangle' : v === 'blip' ? 'square' : 'sine');
        osc.frequency.setValueAtTime(f, t);
        const flt = c.createBiquadFilter();
        flt.type = 'lowpass';
        const autoKey = ev.channel + '#1/cutoff';
        const toneRow = (tables.tones || []).filter(x => x.channel === ev.channel).sort((a, b) => Number(b.rev) - Number(a.rev))[0];
        const cut = (ev.auto && ev.auto[autoKey]) || (toneRow && Number(toneRow.cutoff)) || 3200;
        flt.frequency.setValueAtTime(Math.max(80, Math.min(16000, cut)), t);
        g.gain.linearRampToValueAtTime(vel * 0.3, t + 0.008);
        g.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(0.12, dur));
        osc.connect(flt);
        flt.connect(g);
        osc.start(t);
        osc.stop(t + Math.max(0.14, dur + 0.03));
      }
    }

    function buildMasterBus(c, tables) {
      const lp = c.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 11000;
      const comp = c.createDynamicsCompressor();
      comp.threshold.value = -14;
      comp.ratio.value = 4;
      const out = c.createGain();
      const vol = Number(engine.getParam(tables, 'song', 'volume', 0.85)) || 0.85;
      out.gain.value = muted ? 0 : vol * 0.6;
      lp.connect(comp);
      comp.connect(out);
      out.connect(c.destination);
      return { input: lp, out };
    }

    function auditionNote(tables, channelId, pitchName) {
      const ch = (tables.channels || []).find(c => c.channel === channelId) || { channel: channelId, kind: 'lead', sound: '' };
      const snd = (tables.sounds || []).find(s => s.sound === ch.sound) || {};
      const midi = engine.pitchToMidi(pitchName || ch.root || 'A4');
      const hz = midi != null ? engine.midiToHz(midi) : (Number(snd.hz) || 440);
      stripLevels[channelId] = 0.9;
      if (muted) return { ok: true, muted: true, channel: channelId, pitch: pitchName || '', hz };
      const c = ensureCtx();
      if (!c) return { ok: true, headless: true, channel: channelId, pitch: pitchName || '', hz };
      if (c.state === 'suspended') c.resume().catch(() => {});
      const bus = buildMasterBus(c, tables);
      synthVoice(c, bus.input, c.currentTime + 0.01, {
        channel: channelId, kind: ch.kind, sound: ch.sound, voice: snd.voice,
        midi, hz, velocity: 0.8, gain: 0.9, duration: 0.35, auto: {},
      }, tables);
      return { ok: true, muted: false, channel: channelId, pitch: pitchName || '', hz };
    }

    function play(state, tickCb) {
      stop();
      playing = true;
      onTick = tickCb || null;
      currentSchedule = engine.scheduleSong(state.tables, {
        mode: state.playMode,
        pattern: state.activePattern,
        respectLoop: true,
      });
      nextEventIdx = 0;
      lastTriggered = [];
      startWall = (root.performance ? root.performance.now() : Date.now()) / 1000;

      const c = muted ? null : ensureCtx();
      let bus = null;
      if (c) {
        if (c.state === 'suspended') c.resume().catch(() => {});
        bus = buildMasterBus(c, state.tables);
      }

      const loopDur = Math.max(0.25, currentSchedule.totalSeconds);
      function frame() {
        if (!playing) return;
        const now = (root.performance ? root.performance.now() : Date.now()) / 1000;
        let elapsed = now - startWall;
        if (elapsed >= loopDur) {
          startWall = now;
          elapsed = 0;
          nextEventIdx = 0;
        }
        // Decay meters
        Object.keys(stripLevels).forEach(k => { stripLevels[k] *= 0.88; if (stripLevels[k] < 0.01) stripLevels[k] = 0; });

        const lookahead = elapsed + 0.08;
        const fired = [];
        while (nextEventIdx < currentSchedule.events.length && currentSchedule.events[nextEventIdx].time <= lookahead) {
          const ev = currentSchedule.events[nextEventIdx++];
          stripLevels[ev.channel] = Math.min(1, Math.max(stripLevels[ev.channel] || 0, ev.velocity * ev.gain));
          stripLevels.master = Math.min(1, Math.max(stripLevels.master || 0, ev.velocity * 0.7));
          fired.push(ev);
          if (c && bus && !muted) {
            const delay = Math.max(0.005, ev.time - elapsed);
            synthVoice(c, bus.input, c.currentTime + delay, ev, state.tables);
          }
        }
        if (fired.length) lastTriggered = fired;
        if (onTick) {
          const barFloat = currentSchedule.startBar + (elapsed / currentSchedule.barSec);
          const stepIdx = Math.floor((elapsed / currentSchedule.stepSec) % 16);
          onTick({ elapsed, loopDur, barFloat, stepIdx, fired, levels: stripLevels, schedule: currentSchedule });
        }
        rafId = root.requestAnimationFrame ? root.requestAnimationFrame(frame) : setTimeout(frame, 33);
      }
      frame();
      return currentSchedule;
    }

    function stop() {
      playing = false;
      if (rafId != null) {
        if (root.cancelAnimationFrame) root.cancelAnimationFrame(rafId);
        else clearTimeout(rafId);
        rafId = null;
      }
    }

    async function renderOffline(tables, opts) {
      const OAC = root.OfflineAudioContext || root.webkitOfflineAudioContext;
      if (!OAC) throw new Error('OfflineAudioContext unavailable');
      const o = opts || {};
      const sr = o.rate || 44100;
      const fromBar = Math.max(1, Number(o.fromBar || 1));
      const toBar = Math.max(fromBar, Number(o.toBar || fromBar));
      const tail = Number(o.tail != null ? o.tail : 0.4);
      const sched = engine.scheduleSong(tables, { respectLoop: false });
      const barSec = sched.barSec;
      const startSec = (fromBar - 1) * barSec;
      const endSec = toBar * barSec;
      const totalSec = (endSec - startSec) + tail;
      const off = new OAC(2, Math.max(1, Math.ceil(totalSec * sr)), sr);
      const prevNoise = noiseBuf;
      noiseBuf = makeNoiseBuffer(off);
      try {
        const lp = off.createBiquadFilter();
        lp.type = 'lowpass';
        lp.frequency.value = 11000;
        const comp = off.createDynamicsCompressor();
        comp.threshold.value = -12;
        comp.ratio.value = 4;
        const out = off.createGain();
        out.gain.value = 0.72;
        lp.connect(comp);
        comp.connect(out);
        out.connect(off.destination);
        sched.events.forEach(ev => {
          if (ev.bar < fromBar || ev.bar > toBar) return;
          if (o.only && ev.channel !== o.only) return;
          if (ev.gain <= 0) return;
          const t = Math.max(0.002, ev.time - startSec);
          synthVoice(off, lp, t, ev, tables);
        });
        return await off.startRendering();
      } finally {
        noiseBuf = prevNoise;
      }
    }

    return {
      isPlaying: () => playing,
      isMuted: () => muted,
      setMuted: (m) => { muted = !!m; saveMuted(muted); if (root.FEEL) root.FEEL.sound = !muted; return muted; },
      toggleMute: () => { muted = !muted; saveMuted(muted); if (root.FEEL) root.FEEL.sound = !muted; return muted; },
      auditionNote,
      renderOffline,
      play,
      stop,
      levels: () => stripLevels,
      lastTriggered: () => lastTriggered,
      makeDriveCurve,
      makeReverbImpulse,
    };
  }

  const API = { createAudioEngine, loadMuted, saveMuted };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.GroovyAudio = API;
})(typeof window !== 'undefined' ? window : globalThis);
