// PR 696 Feel & Sound Runtime for Personal Derpy
// Muted by default (G11), Calm stops all loops (G03), Reduced motion moves nothing (G04/G05).
(function () {
  const STORAGE_KEY = "personal_derpy_prefs_v1";

  function loadPrefs() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch (_) {
      return {};
    }
  }
  function savePrefs(p) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(p));
    } catch (_) {}
  }

  let audioCtx = null;
  function ensureAudio() {
    if (!audioCtx && (window.AudioContext || window.webkitAudioContext)) {
      const AC = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AC();
    }
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    return audioCtx;
  }

  // Synthesize gentle cues matching semantic-layer/ux/feel/cues.csv
  const CUE_RECIPES = {
    tap: { f1: 320, f2: 240, dur: 0.045, type: "triangle", gain: 0.06 },
    mark: { f1: 520, f2: 640, dur: 0.055, type: "sine", gain: 0.045 },
    drop: { f1: 280, f2: 420, dur: 0.08, type: "triangle", gain: 0.06 },
    open: { f1: 340, f2: 520, dur: 0.09, type: "sine", gain: 0.05 },
    close: { f1: 480, f2: 300, dur: 0.08, type: "sine", gain: 0.045 },
    done: { f1: 523.25, f2: 783.99, dur: 0.14, type: "sine", gain: 0.065 },
    refuse: { f1: 210, f2: 155, dur: 0.13, type: "sawtooth", gain: 0.045 },
    wave: { f1: 392, f2: 587.33, dur: 0.16, type: "sine", gain: 0.05 },
    bonk: { f1: 180, f2: 120, dur: 0.07, type: "triangle", gain: 0.05 },
  };

  const Feel = {
    prefs: loadPrefs(),
    soundOn: false,
    calm: false,
    reducedMotion: false,
    solidPanels: false,
    noGpu: false,

    init() {
      const p = this.prefs;
      this.soundOn = Boolean(p.soundOn === true); // default OFF (G11)
      this.calm = Boolean(p.calm === true);
      this.solidPanels = Boolean(p.solidPanels === true);
      this.noGpu = Boolean(p.noGpu === true);

      const mqMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
      const mqTrans = window.matchMedia && window.matchMedia("(prefers-reduced-transparency: reduce)");
      const mqForced = window.matchMedia && window.matchMedia("(forced-colors: active)");

      const syncMedia = () => {
        this.reducedMotion = Boolean(mqMotion && mqMotion.matches);
        const autoSolid = Boolean((mqTrans && mqTrans.matches) || (mqForced && mqForced.matches));
        document.body.dataset.reducedMotion = this.reducedMotion ? "true" : "false";
        document.body.dataset.calm = (this.calm || this.reducedMotion) ? "true" : "false";
        document.body.dataset.solid = (this.solidPanels || autoSolid) ? "true" : "false";
        document.body.dataset.noGpu = this.noGpu ? "true" : "false";
        window.dispatchEvent(new CustomEvent("derpy:feelchange", { detail: this.state() }));
      };

      syncMedia();
      if (mqMotion && mqMotion.addEventListener) mqMotion.addEventListener("change", syncMedia);
      if (mqTrans && mqTrans.addEventListener) mqTrans.addEventListener("change", syncMedia);
      if (mqForced && mqForced.addEventListener) mqForced.addEventListener("change", syncMedia);

      this.bindGlobalPressAndFocus();
    },

    state() {
      return {
        soundOn: this.soundOn,
        calm: this.calm || this.reducedMotion,
        calmUser: this.calm,
        reducedMotion: this.reducedMotion,
        solidPanels: document.body.dataset.solid === "true",
        noGpu: this.noGpu,
      };
    },

    setSound(on) {
      this.soundOn = Boolean(on);
      this.prefs.soundOn = this.soundOn;
      savePrefs(this.prefs);
      if (this.soundOn) this.cue("mark");
      window.dispatchEvent(new CustomEvent("derpy:feelchange", { detail: this.state() }));
    },

    setCalm(on) {
      this.calm = Boolean(on);
      this.prefs.calm = this.calm;
      savePrefs(this.prefs);
      document.body.dataset.calm = (this.calm || this.reducedMotion) ? "true" : "false";
      this.cue(this.calm ? "close" : "open");
      window.dispatchEvent(new CustomEvent("derpy:feelchange", { detail: this.state() }));
    },

    setSolidPanels(on) {
      this.solidPanels = Boolean(on);
      this.prefs.solidPanels = this.solidPanels;
      savePrefs(this.prefs);
      document.body.dataset.solid = this.solidPanels ? "true" : "false";
      window.dispatchEvent(new CustomEvent("derpy:feelchange", { detail: this.state() }));
    },

    setNoGpu(on) {
      this.noGpu = Boolean(on);
      this.prefs.noGpu = this.noGpu;
      savePrefs(this.prefs);
      document.body.dataset.noGpu = this.noGpu ? "true" : "false";
      window.dispatchEvent(new CustomEvent("derpy:feelchange", { detail: this.state() }));
    },

    cue(name, pitchScale = 1.0) {
      if (!this.soundOn) return;
      const r = CUE_RECIPES[name];
      if (!r) return;
      const ctx = ensureAudio();
      if (!ctx) return;
      try {
        const now = ctx.currentTime;
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = r.type;
        osc.frequency.setValueAtTime(r.f1 * pitchScale, now);
        osc.frequency.exponentialRampToValueAtTime(Math.max(40, r.f2 * pitchScale), now + r.dur);
        g.gain.setValueAtTime(0.0001, now);
        g.gain.linearRampToValueAtTime(r.gain, now + 0.01);
        g.gain.exponentialRampToValueAtTime(0.0001, now + r.dur);
        osc.connect(g);
        g.connect(ctx.destination);
        osc.start(now);
        osc.stop(now + r.dur + 0.02);
      } catch (_) {}
    },

    // Tactile 50ms hit-pause commit (commit_hit_pause, guard G04/G05 safe)
    commit(el, cueName = "done") {
      this.cue(cueName);
      if (!el) return;
      el.classList.remove("fx-commit");
      void el.offsetWidth;
      el.classList.add("fx-commit");
      setTimeout(() => el.classList.remove("fx-commit"), 180);
    },

    refuse(el, message) {
      this.cue("refuse");
      if (el) {
        el.classList.remove("fx-refuse");
        void el.offsetWidth;
        el.classList.add("fx-refuse");
        setTimeout(() => el.classList.remove("fx-refuse"), 260);
      }
      if (message) this.toast(message, "error");
    },

    // Non-auto-dismissing error toasts (error_stays), short confirmation toasts for done
    toast(message, kind = "info") {
      const host = document.getElementById("toast-host");
      if (!host) return;
      // Keep error toasts stacked & permanent (error_stays); replace transient status toasts cleanly
      if (kind !== "error") {
        host.querySelectorAll(".toast:not(.toast-error)").forEach((el) => el.remove());
      }
      const item = document.createElement("div");
      item.className = `toast toast-${kind}`;
      item.setAttribute("role", kind === "error" ? "alert" : "status");
      item.dataset.fx = "toast";
      const text = document.createElement("span");
      text.textContent = message;
      const close = document.createElement("button");
      close.type = "button";
      close.className = "toast-close";
      close.setAttribute("aria-label", "Dismiss message");
      close.textContent = "×";
      close.addEventListener("click", () => item.remove());
      item.append(text, close);
      host.appendChild(item);
      if (kind !== "error") {
        setTimeout(() => {
          if (item.isConnected) item.remove();
        }, 4200);
      }
    },

    bindGlobalPressAndFocus() {
      document.addEventListener("pointerdown", (e) => {
        const t = e.target.closest("[data-fx='button'], [data-fx='chip'], [data-fx='tile']");
        if (!t) return;
        t.classList.add("fx-pressed");
        this.cue("tap");
      });
      const release = () => {
        document.querySelectorAll(".fx-pressed").forEach((el) => el.classList.remove("fx-pressed"));
      };
      document.addEventListener("pointerup", release);
      document.addEventListener("pointercancel", release);
    },
  };

  window.DerpyFeel = Feel;
})();
