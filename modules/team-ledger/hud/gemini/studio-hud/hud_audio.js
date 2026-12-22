// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD Audio: FEEL-compatible Web Audio synth driven by rows/hud_sound_packs.csv and hud_cues.csv.
// Muted by default, soft 12% gain, 2.0 kHz low-pass filter, remembered mute, captions, and data sonification.
(function (root) {
  'use strict';
  var StudioHud = root.StudioHud = root.StudioHud || {};
  var ctx = null;
  var captionTimer = null;

  var state = {
    enabled: false,
    captions: true,
    volume: 0.12,
    look: 'tactical-vector',
    captionEl: null,
    log: []
  };

  function getPackRow(lookId, cue) {
    var rows = StudioHud.Core.rows();
    var lk = StudioHud.Core.lookById(lookId);
    var pack = (lk && lk.sound_pack) || 'tactical';
    var list = rows.sound_packs || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].pack === pack && list[i].cue === cue) return list[i];
    }
    return { wave: 'sine', freq_start: 440, freq_end: 520, duration_ms: 80, gain: 0.08, noise_gain: 0.01 };
  }

  function getCaption(cue) {
    var list = (StudioHud.Core.rows().cues) || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].cue === cue) return list[i].caption;
    }
    return cue;
  }

  function showCaption(text) {
    if (!state.captions || !state.captionEl) return;
    state.captionEl.textContent = '\u266a ' + text;
    state.captionEl.classList.add('is-visible');
    clearTimeout(captionTimer);
    captionTimer = setTimeout(function () {
      if (state.captionEl) state.captionEl.classList.remove('is-visible');
    }, 1500);
  }

  function ensureCtx() {
    var AC = root.AudioContext || root.webkitAudioContext;
    if (!AC) return null;
    if (!ctx) ctx = new AC();
    if (ctx.state === 'suspended') {
      try { ctx.resume(); } catch (e) {}
    }
    return ctx;
  }

  function playTone(c, row, freqOverride, delaySec) {
    var t = c.currentTime + (delaySec || 0);
    var dur = Math.max(0.02, (+row.duration_ms || 80) / 1000);
    var f0 = freqOverride || (+row.freq_start || 440);
    var f1 = freqOverride ? freqOverride * 1.03 : (+row.freq_end || f0);
    var masterGain = Math.min(0.4, Math.max(0.01, state.volume));
    var peak = Math.min(0.18, (+row.gain || 0.08) * (masterGain / 0.12));

    var filter = c.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(2000, t);
    filter.connect(c.destination);

    var osc = c.createOscillator();
    var g = c.createGain();
    osc.type = row.wave || 'sine';
    osc.frequency.setValueAtTime(f0, t);
    if (f1 !== f0) osc.frequency.exponentialRampToValueAtTime(Math.max(40, f1), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(g);
    g.connect(filter);
    osc.start(t);
    osc.stop(t + dur + 0.03);

    var ng = (+row.noise_gain || 0) * (masterGain / 0.12);
    if (ng > 0.001) {
      var len = Math.floor(c.sampleRate * Math.min(0.06, dur));
      var buf = c.createBuffer(1, len, c.sampleRate);
      var ch = buf.getChannelData(0);
      var seed = 1337;
      for (var i = 0; i < len; i++) {
        seed = (seed * 16807) % 2147483647;
        ch[i] = (seed / 1073741823.5 - 1);
      }
      var ns = c.createBufferSource();
      ns.buffer = buf;
      var ngain = c.createGain();
      ngain.gain.setValueAtTime(ng, t);
      ngain.gain.exponentialRampToValueAtTime(0.0001, t + Math.min(0.06, dur));
      ns.connect(ngain);
      ngain.connect(filter);
      ns.start(t);
      ns.stop(t + Math.min(0.06, dur) + 0.01);
    }
  }

  function play(cue, extraCaption) {
    var cap = extraCaption || getCaption(cue);
    state.log.push({ at: Date.now(), look: state.look, cue: cue, enabled: state.enabled });
    if (state.log.length > 60) state.log.shift();
    if (cue !== 'hover') showCaption(cap + (state.enabled ? '' : ' (muted)'));
    if (!state.enabled) return;
    var c = ensureCtx();
    if (!c) return;
    try {
      playTone(c, getPackRow(state.look, cue));
    } catch (e) {}
  }

  // Pentatonic data sonification for any numeric array (e.g., daily usage or contribution steps)
  function sonifySeries(values, label) {
    var vals = (values || []).map(function (v) { return +v || 0; });
    var max = Math.max.apply(null, vals.concat([1]));
    var scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25];
    showCaption((label || 'telemetry') + (state.enabled ? ' (' + vals.length + ' notes)' : ' (sound muted)'));
    state.log.push({ at: Date.now(), look: state.look, cue: 'sonify', n: vals.length, enabled: state.enabled });
    if (!state.enabled) return;
    var c = ensureCtx();
    if (!c) return;
    var row = getPackRow(state.look, 'sonify');
    var slice = vals.slice(-10);
    slice.forEach(function (v, idx) {
      var norm = v / max;
      var note = scale[Math.min(scale.length - 1, Math.floor(norm * (scale.length - 1)))];
      try { playTone(c, row, note, idx * 0.085); } catch (e) {}
    });
  }

  StudioHud.Audio = {
    configure: function (opts) {
      if (!opts) return;
      if ('enabled' in opts) state.enabled = !!opts.enabled;
      if ('captions' in opts) state.captions = !!opts.captions;
      if ('volume' in opts) state.volume = +opts.volume || 0.12;
      if ('look' in opts) state.look = opts.look;
      if ('captionEl' in opts) state.captionEl = opts.captionEl;
    },
    play: play,
    sonifySeries: sonifySeries,
    getState: function () { return state; }
  };
})(window);
