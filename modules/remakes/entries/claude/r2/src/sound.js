// ---- Sound: tiny original synth blips, off by default, remembered. ----
const SND = (() => {
  let on = false, ac = null;
  try { on = localStorage.getItem('js-r2-sound') === '1'; } catch (e) { }
  const ctx = () => ac || (ac = new (window.AudioContext || window.webkitAudioContext)());
  function tone(f, d, type, v, slide) {
    if (!on) return; const a = ctx(), t = a.currentTime, o = a.createOscillator(), g = a.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(f, t); if (slide) o.frequency.exponentialRampToValueAtTime(f * slide, t + d);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v || 0.06, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g).connect(a.destination); o.start(t); o.stop(t + d + 0.02);
  }
  return {
    get on() { return on; },
    toggle() { on = !on; try { localStorage.setItem('js-r2-sound', on ? '1' : '0'); } catch (e) { } if (on) tone(660, .12, 'triangle', .05); return on; },
    hover() { tone(1320, .04, 'sine', .015); },
    pick() { tone(520, .08, 'triangle', .04, 1.3); },
    yes() { tone(880, .06, 'sine', .03); },
    no() { tone(180, .12, 'square', .02, .8); },
    snap() { tone(392, .09, 'triangle', .06, 2); setTimeout(() => tone(784, .14, 'sine', .04), 70); },
    tick() { tone(2200, .025, 'sine', .012); },
  };
})();
