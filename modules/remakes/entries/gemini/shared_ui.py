#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Shared CSS/JS design system, dual-look shell (Look A Rail vs Look B HUD Radial),
semantic provenance cards, pentatonic audio, URL-hash options, accessible table view,
and WebGL2/WebGPU shader runtime for Gemini's blind-remakes pieces."""
from shared_gpu import SHARED_GPU_JS

SHARED_CSS = r"""
:root {
  --bg: #f6f5f0;
  --bg-elev: #ffffff;
  --bg-soft: #eeece5;
  --bg-hover: #e5e2d8;
  --ink: #161d29;
  --ink-2: #435066;
  --ink-muted: #5a667a;
  --line: #d6d3c8;
  --line-strong: #b8b3a4;
  --acc: #1d5fd6;
  --acc-soft: rgba(29, 95, 214, 0.11);
  --acc-ink: #ffffff;
  --warn: #b45309;
  --warn-soft: rgba(180, 83, 9, 0.12);
  --danger: #b91c1c;
  --danger-soft: rgba(185, 28, 28, 0.11);
  --ok: #0f766e;
  --ok-soft: rgba(15, 118, 110, 0.11);
  --shadow-sm: 0 2px 8px rgba(18, 24, 38, 0.06);
  --shadow-md: 0 10px 30px rgba(18, 24, 38, 0.12);
  --shadow-lg: 0 20px 52px rgba(18, 24, 38, 0.22);
  --r-sm: 6px;
  --r-md: 10px;
  --r-lg: 14px;
  --spring: cubic-bezier(0.22, 1.35, 0.36, 1);
  --ease: cubic-bezier(0.2, 0.8, 0.2, 1);
  --font: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
  --mono: "JetBrains Mono", "Cascadia Code", ui-monospace, SFMono-Regular, monospace;
  /* Colorblind-safe Okabe-Ito / Tol tuned palette (light) */
  --c0: #1d5fd6;
  --c1: #d95f02;
  --c2: #0f766e;
  --c3: #7c3aed;
  --c4: #be185d;
  --c5: #b45309;
  --c6: #0369a1;
  --c7: #4d7c0f;
}

html[data-theme="dark"] {
  --bg: #0e131c;
  --bg-elev: #161d2a;
  --bg-soft: #1d2638;
  --bg-hover: #27324a;
  --ink: #f1f5f9;
  --ink-2: #cbd5e1;
  --ink-muted: #94a3b8;
  --line: #29354d;
  --line-strong: #3d4d6d;
  --acc: #60a5fa;
  --acc-soft: rgba(96, 165, 250, 0.16);
  --acc-ink: #0b1220;
  --warn: #fbbf24;
  --warn-soft: rgba(251, 191, 36, 0.16);
  --danger: #f87171;
  --danger-soft: rgba(248, 113, 113, 0.16);
  --ok: #2dd4bf;
  --ok-soft: rgba(45, 212, 191, 0.15);
  --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.35);
  --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.45);
  --shadow-lg: 0 24px 60px rgba(0, 0, 0, 0.6);
  --c0: #60a5fa;
  --c1: #fb923c;
  --c2: #2dd4bf;
  --c3: #c084fc;
  --c4: #f472b6;
  --c5: #fbbf24;
  --c6: #38bdf8;
  --c7: #a3e635;
}

*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0; padding: 0; height: 100%; overflow: hidden;
  background: var(--bg); color: var(--ink);
  font: 13px/1.45 var(--font);
  -webkit-font-smoothing: antialiased;
}

.app {
  display: flex; flex-direction: column; height: 100vh; width: 100vw; overflow: hidden;
}

/* Top Header Bar */
.topbar {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px; min-height: 48px;
  background: var(--bg-elev); border-bottom: 1px solid var(--line);
  z-index: 40; flex-shrink: 0;
}
.brand { display: flex; align-items: center; gap: 8px; min-width: 0; }
.brand-dot {
  width: 10px; height: 10px; border-radius: 50%; background: var(--acc);
  box-shadow: 0 0 0 3px var(--acc-soft); flex-shrink: 0;
}
.brand h1 { margin: 0; font-size: 14px; font-weight: 700; letter-spacing: -0.01em; white-space: nowrap; }
.brand .sub { font-size: 12px; color: var(--ink-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
  letter-spacing: 0.01em; white-space: nowrap; border: 1px solid transparent;
  cursor: pointer; transition: transform 140ms var(--spring), background 140ms var(--ease);
}
.badge:active { transform: scale(0.96); }
.badge-syn { background: var(--warn-soft); color: var(--warn); border-color: var(--warn); }
.badge-real { background: var(--ok-soft); color: var(--ok); border-color: var(--ok); }
.badge-family { background: var(--acc-soft); color: var(--acc); }

.top-controls {
  margin-left: auto; display: flex; align-items: center; gap: 6px; flex-wrap: nowrap;
}

/* Tactile Buttons (Gamer Check U4) */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  min-height: 32px; padding: 4px 10px; border-radius: var(--r-sm);
  border: 1px solid var(--line); background: var(--bg-elev); color: var(--ink);
  font: 600 12px/1 var(--font); cursor: pointer; white-space: nowrap;
  transition: transform 140ms var(--spring), background 140ms var(--ease), border-color 140ms var(--ease), box-shadow 140ms var(--ease);
}
.btn:hover { background: var(--bg-soft); border-color: var(--line-strong); }
.btn:active { transform: scale(0.96); }
.btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
.btn.active, .btn.primary {
  background: var(--acc); color: var(--acc-ink); border-color: var(--acc);
}
.btn.active:hover, .btn.primary:hover { filter: brightness(1.06); }
.btn.ghost { background: transparent; border-color: transparent; }
.btn.ghost:hover { background: var(--bg-soft); border-color: var(--line); }

.seg {
  display: inline-flex; padding: 2px; border-radius: var(--r-sm);
  background: var(--bg-soft); border: 1px solid var(--line); gap: 2px;
}
.seg button {
  border: 0; background: transparent; color: var(--ink-2);
  padding: 4px 9px; border-radius: 4px; font: 600 11.5px/1 var(--font);
  cursor: pointer; min-height: 26px;
  transition: background 140ms var(--ease), color 140ms var(--ease), transform 140ms var(--spring);
}
.seg button:active { transform: scale(0.96); }
.seg button.on { background: var(--bg-elev); color: var(--ink); box-shadow: var(--shadow-sm); }
.seg button:focus-visible { outline: 2px solid var(--acc); outline-offset: 1px; }

/* Main Workspace Layout */
.workspace {
  flex: 1; display: flex; min-height: 0; position: relative; overflow: hidden;
}
.stage {
  flex: 1; display: flex; flex-direction: column; min-width: 0; min-height: 0;
  position: relative; overflow: hidden;
}

/* KPI / Status Strip */
.kpi-strip {
  display: flex; align-items: stretch; gap: 8px; padding: 8px 14px;
  background: var(--bg); border-bottom: 1px solid var(--line);
  overflow-x: auto; flex-shrink: 0;
}
.kpi {
  background: var(--bg-elev); border: 1px solid var(--line); border-radius: var(--r-md);
  padding: 6px 11px; min-width: 118px; display: flex; flex-direction: column; gap: 2px;
  box-shadow: var(--shadow-sm); transition: border-color 140ms var(--ease);
}
.kpi .k-lbl { font-size: 10.5px; font-weight: 600; color: var(--ink-muted); text-transform: uppercase; letter-spacing: 0.03em; }
.kpi .k-val { font-size: 17px; font-weight: 800; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.kpi .k-sub { font-size: 11px; color: var(--ink-2); white-space: nowrap; }
.kpi.warn { border-color: var(--warn); background: var(--warn-soft); }
.kpi.ok { border-color: var(--ok); }

/* Canvas Container */
.viz-wrap {
  flex: 1; position: relative; min-height: 0; overflow: hidden;
  display: flex; flex-direction: column; padding: 10px 14px; gap: 8px;
}
.viz-card {
  flex: 1; position: relative; min-height: 0;
  background: var(--bg-elev); border: 1px solid var(--line);
  border-radius: var(--r-lg); box-shadow: var(--shadow-sm);
  overflow: hidden; display: flex; flex-direction: column;
}

/* LOOK A: Right Collapsible Studio/Clinic Rail + Slide-Over Drawer */
.rail-wrap {
  display: flex; flex-shrink: 0; z-index: 30; position: relative;
}
body[data-look="hud"] .rail-wrap { display: none; }

.drawer {
  width: 348px; max-width: 42vw; background: var(--bg-elev);
  border-left: 1px solid var(--line); box-shadow: var(--shadow-md);
  display: flex; flex-direction: column; min-height: 0;
  transition: width 200ms var(--ease), opacity 180ms var(--ease);
  overflow: hidden;
}
.drawer.closed { width: 0; border-left: 0; opacity: 0; pointer-events: none; }
.drawer-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 12px; border-bottom: 1px solid var(--line); flex-shrink: 0;
}
.drawer-head h2 { margin: 0; font-size: 13px; font-weight: 700; }
.drawer-body {
  flex: 1; overflow-y: auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 10px;
}

.rail {
  width: 52px; background: var(--bg-elev); border-left: 1px solid var(--line);
  display: flex; flex-direction: column; align-items: center; padding: 8px 4px; gap: 6px;
  flex-shrink: 0;
}
.rail-btn {
  width: 44px; min-height: 44px; border-radius: var(--r-md);
  border: 1px solid transparent; background: transparent; color: var(--ink-2);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
  font: 600 9.5px/1.1 var(--font); cursor: pointer;
  transition: transform 140ms var(--spring), background 140ms var(--ease), color 140ms var(--ease);
}
.rail-btn svg { width: 17px; height: 17px; }
.rail-btn:hover { background: var(--bg-soft); color: var(--ink); }
.rail-btn:active { transform: scale(0.94); }
.rail-btn.on { background: var(--acc-soft); color: var(--acc); border-color: var(--acc); }
.rail-btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 1px; }

/* LOOK B: Floating HUD Bottom-Right Dock + Radial Command Ring */
.hud-dock {
  display: none; position: absolute; right: 16px; bottom: 16px; z-index: 45;
  flex-direction: column; align-items: flex-end; gap: 8px;
  transition: opacity 260ms var(--ease), transform 220ms var(--spring);
}
body[data-look="hud"] .hud-dock { display: flex; }
.hud-dock.idle { opacity: 0.78; transform: translateY(2px); }
.hud-dock:hover, .hud-dock:focus-within, .hud-dock.radial-open { opacity: 1; transform: translateY(0); }

.hud-bar {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap; justify-content: flex-end;
  padding: 6px 8px; border-radius: 999px;
  background: color-mix(in srgb, var(--bg-elev) 92%, transparent);
  backdrop-filter: blur(10px); border: 1px solid var(--line-strong);
  box-shadow: var(--shadow-md);
}
.hud-chip {
  display: inline-flex; align-items: center; gap: 5px;
  min-height: 34px; padding: 4px 11px; border-radius: 999px;
  border: 1px solid var(--line); background: var(--bg-soft); color: var(--ink);
  font: 600 12px/1 var(--font); cursor: pointer;
  transition: transform 140ms var(--spring), background 140ms var(--ease), border-color 140ms var(--ease);
}
.hud-chip:hover { border-color: var(--acc); background: var(--acc-soft); color: var(--acc); transform: translateY(-1px); }
.hud-chip:active { transform: scale(0.95); }
.hud-chip:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
.hud-chip .slot-k { font-size: 10px; font-weight: 700; text-transform: uppercase; color: var(--ink-muted); }
.hud-chip.active { background: var(--acc); color: var(--acc-ink); border-color: var(--acc); }
.hud-chip.active .slot-k { color: var(--acc-ink); opacity: 0.85; }

/* Radial Command Menu (Frostpunk / Game HUD style) */
.radial-backdrop {
  position: fixed; inset: 0; z-index: 70; display: none;
}
.radial-backdrop.open { display: block; }
.radial-ring {
  position: fixed; z-index: 75; width: 256px; height: 256px;
  transform: translate(-50%, -50%) scale(0.86); opacity: 0; pointer-events: none;
  transition: transform 180ms var(--spring), opacity 150ms var(--ease);
}
.radial-ring.open { transform: translate(-50%, -50%) scale(1); opacity: 1; pointer-events: auto; }
.radial-center {
  position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
  width: 84px; height: 84px; border-radius: 50%;
  background: var(--bg-elev); border: 2px solid var(--acc); box-shadow: var(--shadow-md);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 6px; font-size: 10.5px; font-weight: 700; color: var(--ink);
  z-index: 2;
}
.radial-center small { font-size: 9px; font-weight: 600; color: var(--ink-muted); }
.radial-item {
  position: absolute; left: 50%; top: 50%;
  width: 86px; min-height: 44px; padding: 5px 7px; border-radius: 12px;
  border: 1px solid var(--line-strong); background: var(--bg-elev); color: var(--ink);
  box-shadow: var(--shadow-md); font: 700 11px/1.15 var(--font);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; cursor: pointer; gap: 2px;
  transition: transform 140ms var(--spring), background 140ms var(--ease), border-color 140ms var(--ease);
}
.radial-item:hover, .radial-item:focus-visible {
  background: var(--acc); color: var(--acc-ink); border-color: var(--acc); outline: none; z-index: 4;
}
.radial-item kbd {
  font: 700 9px/1 var(--mono); opacity: 0.7;
}

/* Semantic Cards, Shelves & Option Switches */
.shelf {
  border: 1px solid var(--line); border-radius: var(--r-md); padding: 8px 10px;
  background: var(--bg); display: flex; flex-direction: column; gap: 6px;
  transition: border-color 140ms var(--ease), background 140ms var(--ease);
}
.shelf.drag-over { border-color: var(--acc); background: var(--acc-soft); }
.shelf-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.shelf-lbl { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-muted); }
.shelf select {
  width: 100%; padding: 6px 8px; border-radius: var(--r-sm);
  border: 1px solid var(--line-strong); background: var(--bg-elev); color: var(--ink);
  font: 600 12.5px/1.2 var(--font); cursor: pointer;
}
.shelf select:focus-visible { outline: 2px solid var(--acc); outline-offset: 1px; }

.sem-card {
  border: 1px solid var(--line); border-radius: var(--r-md); padding: 8px 10px;
  background: var(--bg-elev); display: flex; flex-direction: column; gap: 4px;
  cursor: pointer; transition: border-color 140ms var(--ease), transform 140ms var(--spring), box-shadow 140ms var(--ease);
}
.sem-card:hover { border-color: var(--acc); box-shadow: var(--shadow-sm); transform: translateY(-1px); }
.sem-card:active { transform: scale(0.98); }
.sem-card-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.sem-name { font-weight: 700; font-size: 12.5px; }
.role-tag {
  font: 700 10px/1 var(--mono); padding: 2px 6px; border-radius: 4px; text-transform: uppercase;
}
.role-dim { background: var(--acc-soft); color: var(--acc); }
.role-measure { background: var(--ok-soft); color: var(--ok); }
.role-time { background: var(--warn-soft); color: var(--warn); }
.role-flag { background: var(--danger-soft); color: var(--danger); }
.sem-meta { font-size: 11px; color: var(--ink-muted); }
.sem-src { font: 500 10.5px/1.3 var(--mono); color: var(--ink-2); background: var(--bg-soft); padding: 3px 6px; border-radius: 4px; word-break: break-word; }

.opt-row {
  display: flex; align-items: flex-start; justify-content: space-between; gap: 10px;
  padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--r-md);
  background: var(--bg-elev);
}
.opt-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.opt-title { font-weight: 700; font-size: 12px; }
.opt-desc { font-size: 11px; color: var(--ink-muted); }
.opt-credit { font: 600 10px/1.2 var(--mono); color: var(--acc); margin-top: 2px; }

.switch {
  position: relative; width: 38px; height: 22px; flex-shrink: 0;
  border-radius: 999px; border: 1px solid var(--line-strong); background: var(--bg-soft);
  cursor: pointer; transition: background 150ms var(--ease), border-color 150ms var(--ease);
}
.switch::after {
  content: ""; position: absolute; left: 2px; top: 2px; width: 16px; height: 16px;
  border-radius: 50%; background: var(--ink-2);
  transition: transform 170ms var(--spring), background 150ms var(--ease);
}
.switch[aria-checked="true"] { background: var(--acc); border-color: var(--acc); }
.switch[aria-checked="true"]::after { transform: translateX(16px); background: var(--acc-ink); }
.switch:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }

/* Modals (Semantic Inspector, Table View, Synthetic Provenance, HUD Popover) */
.modal-bg {
  position: fixed; inset: 0; z-index: 90; background: rgba(10, 14, 24, 0.5);
  display: none; align-items: center; justify-content: center; padding: 18px;
}
.modal-bg.open { display: flex; }
.modal-box {
  background: var(--bg-elev); border: 1px solid var(--line-strong); border-radius: var(--r-lg);
  box-shadow: var(--shadow-lg); max-width: 820px; width: 100%; max-height: 84vh;
  display: flex; flex-direction: column; overflow: hidden;
}
.modal-hd {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 12px 16px; border-bottom: 1px solid var(--line);
}
.modal-hd h3 { margin: 0; font-size: 14px; font-weight: 700; }
.modal-bd { padding: 14px 16px; overflow-y: auto; flex: 1; }

/* Accessible Data Table */
.dt-wrap { overflow: auto; max-height: 62vh; border: 1px solid var(--line); border-radius: var(--r-md); }
.dt { width: 100%; border-collapse: collapse; font-size: 12px; font-variant-numeric: tabular-nums; }
.dt th, .dt td { padding: 7px 10px; border-bottom: 1px solid var(--line); text-align: left; white-space: nowrap; }
.dt th { background: var(--bg-soft); position: sticky; top: 0; font-weight: 700; cursor: pointer; user-select: none; }
.dt th:hover { background: var(--bg-hover); }
.dt tr:hover td { background: var(--acc-soft); }

/* Floating Tooltip */
.tip {
  position: fixed; z-index: 80; pointer-events: none; opacity: 0;
  background: var(--bg-elev); color: var(--ink);
  border: 1px solid var(--line-strong); border-radius: var(--r-md);
  box-shadow: var(--shadow-md); padding: 9px 11px; max-width: 300px;
  font-size: 12px; transition: opacity 100ms var(--ease);
}
.tip.show { opacity: 1; }
.tip h4 { margin: 0 0 4px; font-size: 12.5px; }
.tip .t-row { display: flex; justify-content: space-between; gap: 12px; font-size: 11.5px; color: var(--ink-2); }
.tip .t-row b { color: var(--ink); font-variant-numeric: tabular-nums; }

/* Story Bookmarks */
.story-card {
  border: 1px solid var(--line); border-radius: var(--r-md); padding: 9px 11px;
  background: var(--bg-elev); cursor: pointer; text-align: left; width: 100%; color: var(--ink);
  font: inherit; display: flex; flex-direction: column; gap: 3px;
  transition: border-color 140ms var(--ease), transform 140ms var(--spring), background 140ms var(--ease);
}
.story-card:hover { border-color: var(--acc); background: var(--acc-soft); transform: translateY(-1px); }
.story-card:active { transform: scale(0.98); }
.story-card.active { border-color: var(--acc); box-shadow: 0 0 0 2px var(--acc-soft); }
.story-card b { font-size: 12.5px; }
.story-card span { font-size: 11.5px; color: var(--ink-2); }

/* Banner / Caveat Callout */
.guard-banner {
  display: flex; align-items: center; gap: 10px; padding: 7px 12px;
  background: var(--warn-soft); border: 1px solid var(--warn); border-radius: var(--r-md);
  color: var(--ink); font-size: 12px; flex-shrink: 0;
}
.guard-banner b { color: var(--warn); }

/* Calm / Reduced Motion */
html[data-calm="1"] *, html[data-calm="1"] *::before, html[data-calm="1"] *::after {
  animation-duration: 0.001ms !important;
  animation-iteration-count: 1 !important;
  transition-duration: 0.001ms !important;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    transition-duration: 0.001ms !important;
  }
}

.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0;
}
"""

SHARED_JS = r"""
window.GeminiUX = (function(){
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const NOTES = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5];

  const Sound = {
    key: 'gemini.remakes.sound',
    on: false,
    ctx: null,
    last: 0,
    init(){
      try { this.on = localStorage.getItem(this.key) === 'on'; } catch(e){ this.on = false; }
    },
    toggle(){
      this.on = !this.on;
      try { localStorage.setItem(this.key, this.on ? 'on' : 'off'); } catch(e){}
      if (this.on) this.chime(4);
      return this.on;
    },
    chime(idx=2, vol=0.025, dur=0.14){
      if (!this.on || document.documentElement.dataset.calm === '1') return;
      const now = performance.now();
      if (now - this.last < 65) return;
      this.last = now;
      try {
        this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)();
        if (this.ctx.state === 'suspended') this.ctx.resume();
        const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
        o.type = 'triangle';
        o.frequency.value = NOTES[Math.abs(idx) % NOTES.length];
        g.gain.setValueAtTime(0.0001, t);
        g.gain.exponentialRampToValueAtTime(vol, t + 0.01);
        g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
        o.connect(g); g.connect(this.ctx.destination);
        o.start(t); o.stop(t + dur + 0.02);
      } catch(e){}
    }
  };
  Sound.init();

  function parseHash(){
    const out = { look: null, theme: null, calm: null, opt: {} };
    const h = (location.hash || '').replace(/^#/, '');
    if (!h) return out;
    for (const part of h.split('&')){
      const [k, v] = part.split('=');
      if (!k || v == null) continue;
      if (k === 'look' && (v === 'rail' || v === 'hud')) out.look = v;
      else if (k === 'theme' && (v === 'light' || v === 'dark')) out.theme = v;
      else if (k === 'calm') out.calm = v === '1';
      else if (k === 'opt'){
        for (const pair of decodeURIComponent(v).split(',')){
          const [ok, ov] = pair.split(':');
          if (ok && ov != null) out.opt[ok] = ov === '1' ? true : ov === '0' ? false : ov;
        }
      }
    }
    return out;
  }

  function writeHash(state){
    const parts = [];
    if (state.look) parts.push('look=' + state.look);
    if (state.theme) parts.push('theme=' + state.theme);
    if (state.calm) parts.push('calm=1');
    if (state.opts){
      const o = Object.entries(state.opts).map(([k,v]) => k + ':' + (typeof v === 'boolean' ? (v ? '1' : '0') : v));
      if (o.length) parts.push('opt=' + encodeURIComponent(o.join(',')));
    }
    try { history.replaceState(null, '', '#' + parts.join('&')); } catch(e){}
  }

  function createShell(cfg){
    const hash = parseHash();
    const prefCalm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const savedTheme = (() => { try { return localStorage.getItem('gemini.remakes.theme'); } catch(e){ return null; } })();
    const state = {
      look: hash.look || 'rail',
      theme: hash.theme || savedTheme || 'light',
      calm: hash.calm != null ? hash.calm : prefCalm,
      activeTab: 'shelves',
      drawerOpen: true,
      opts: Object.assign({}, cfg.defaultOpts || {}, hash.opt || {}),
      radialOpen: false,
      radialContext: null,
    };

    const applyLook = (look) => {
      state.look = look;
      document.body.dataset.look = look;
      document.querySelectorAll('[data-look-btn]').forEach(b => b.classList.toggle('on', b.dataset.lookBtn === look));
      writeHash(state);
      Sound.chime(look === 'hud' ? 5 : 3);
      if (cfg.onResize) setTimeout(cfg.onResize, 220);
    };

    const applyTheme = (theme, silent=false) => {
      state.theme = theme;
      document.documentElement.dataset.theme = theme;
      try { localStorage.setItem('gemini.remakes.theme', theme); } catch(e){}
      const tb = document.getElementById('btnTheme');
      if (tb) tb.textContent = theme === 'dark' ? 'Light' : 'Dark';
      if (!silent) {
        writeHash(state);
        Sound.chime(theme === 'dark' ? 1 : 4);
        if (cfg.onTheme) cfg.onTheme(theme);
      }
    };

    const applyCalm = (calm, silent=false) => {
      state.calm = !!calm;
      document.documentElement.dataset.calm = state.calm ? '1' : '0';
      const cb = document.getElementById('btnCalm');
      if (cb) { cb.classList.toggle('active', state.calm); cb.setAttribute('aria-pressed', String(state.calm)); }
      if (!silent) {
        writeHash(state);
        if (cfg.onCalm) cfg.onCalm(state.calm);
      }
    };

    const setOpt = (id, val) => {
      state.opts[id] = val;
      writeHash(state);
      Sound.chime(val ? 4 : 1);
      if (cfg.onOptChange) cfg.onOptChange(id, val, state.opts);
      renderOptionsUI();
    };

    // Rail drawer tabs
    const drawer = document.getElementById('drawer');
    const drawerTitle = document.getElementById('drawerTitle');
    const drawerBody = document.getElementById('drawerBody');
    const openTab = (tab) => {
      if (state.drawerOpen && state.activeTab === tab){
        state.drawerOpen = false;
        drawer.classList.add('closed');
        document.querySelectorAll('.rail-btn').forEach(b => b.classList.remove('on'));
      } else {
        state.activeTab = tab;
        state.drawerOpen = true;
        drawer.classList.remove('closed');
        document.querySelectorAll('.rail-btn').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
        renderDrawer();
      }
      Sound.chime(2);
      if (cfg.onResize) setTimeout(cfg.onResize, 220);
    };

    const renderOptionsUI = () => {
      if (state.activeTab === 'options' && state.drawerOpen) renderDrawer();
      const pop = document.getElementById('hudPopBody');
      if (pop && pop.dataset.mode === 'options') fillOptionsList(pop);
    };

    const fillOptionsList = (container) => {
      container.innerHTML = '';
      (cfg.optionsMeta || []).forEach(o => {
        if (o.kind === 'look' || o.kind === 'sound' || o.kind === 'mode') return;
        const val = !!state.opts[o.option_id];
        const row = document.createElement('div');
        row.className = 'opt-row';
        row.innerHTML = `
          <div class="opt-info">
            <div class="opt-title">${esc(o.label)}</div>
            <div class="opt-desc">${esc(o.what_it_changes)}</div>
            <div class="opt-credit">${esc(o.idea_id)} · ${esc(o.credit || '')}</div>
          </div>
          <button type="button" class="switch" role="switch" aria-checked="${val}" aria-label="${esc(o.label)}" data-opt-id="${esc(o.option_id)}"></button>`;
        row.querySelector('.switch').addEventListener('click', () => setOpt(o.option_id, !state.opts[o.option_id]));
        container.appendChild(row);
      });
    };

    const renderSemanticsList = (container) => {
      container.innerHTML = `<input type="search" id="semSearch" placeholder="Filter semantic fields, measures, caveats..." style="width:100%;padding:6px 8px;border:1px solid var(--line-strong);border-radius:6px;background:var(--bg);color:var(--ink);font:inherit;margin-bottom:4px;">
        <div id="semList" style="display:flex;flex-direction:column;gap:7px;"></div>`;
      const listEl = container.querySelector('#semList');
      const draw = (q) => {
        listEl.innerHTML = '';
        const ql = (q || '').toLowerCase();
        (cfg.semantics || []).filter(s => !ql || (s.label + ' ' + s.field + ' ' + s.meaning + ' ' + (s.source || '')).toLowerCase().includes(ql)).forEach(s => {
          const card = document.createElement('div');
          card.className = 'sem-card';
          card.setAttribute('tabindex', '0');
          card.setAttribute('draggable', 'true');
          card.dataset.field = s.field;
          const rc = s.role === 'measure' ? 'role-measure' : s.role === 'time' ? 'role-time' : s.role === 'flag' ? 'role-flag' : 'role-dim';
          card.innerHTML = `
            <div class="sem-card-top">
              <span class="sem-name">${esc(s.label)}</span>
              <span class="role-tag ${rc}">${esc(s.role || 'dim')}</span>
            </div>
            <div class="sem-meta">${esc(s.meaning || '')}</div>
            <div class="sem-src">${esc(s.source || '')}${s.unit ? ' · unit: ' + esc(s.unit) : ''}${s.grain ? ' · grain: ' + esc(s.grain) : ''}</div>`;
          card.addEventListener('click', () => showSemanticModal(s));
          card.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); showSemanticModal(s); } });
          card.addEventListener('dragstart', e => { e.dataTransfer.setData('text/plain', s.field); });
          listEl.appendChild(card);
        });
      };
      container.querySelector('#semSearch').addEventListener('input', e => draw(e.target.value));
      draw('');
    };

    const renderDrawer = () => {
      if (!drawerBody) return;
      const titles = { shelves: 'Viz-Making Shelves', semantics: 'Semantic Layer Objects', options: 'Outside-Idea Options', stories: 'Guided Story Chapters', table: 'Accessible Data Table' };
      drawerTitle.textContent = titles[state.activeTab] || state.activeTab;
      if (state.activeTab === 'shelves' && cfg.renderShelves) cfg.renderShelves(drawerBody);
      else if (state.activeTab === 'semantics') renderSemanticsList(drawerBody);
      else if (state.activeTab === 'options') fillOptionsList(drawerBody);
      else if (state.activeTab === 'stories' && cfg.renderStories) cfg.renderStories(drawerBody);
      else if (state.activeTab === 'table') openTableModal();
    };

    // Modal helper
    const modalBg = document.getElementById('modalBg');
    const modalTitle = document.getElementById('modalTitle');
    const modalBody = document.getElementById('modalBody');
    const openModal = (title, htmlOrFn) => {
      modalTitle.textContent = title;
      if (typeof htmlOrFn === 'function') { modalBody.innerHTML = ''; htmlOrFn(modalBody); }
      else modalBody.innerHTML = htmlOrFn;
      modalBg.classList.add('open');
      Sound.chime(3);
    };
    const closeModal = () => modalBg.classList.remove('open');
    document.getElementById('modalClose').addEventListener('click', closeModal);
    modalBg.addEventListener('click', e => { if (e.target === modalBg) closeModal(); });

    const showSemanticModal = (s) => {
      const bindBtns = (cfg.bindableShelves || []).filter(sh => !sh.roles || sh.roles.includes(s.role)).map(sh =>
        `<button type="button" class="btn primary" data-bind-shelf="${esc(sh.id)}" data-bind-field="${esc(s.field)}">Bind to ${esc(sh.label)}</button>`
      ).join(' ');
      openModal(`Semantic Object · ${s.label} (${s.field})`, box => {
        box.innerHTML = `
          <div style="display:grid;grid-template-columns:130px 1fr;gap:8px 12px;font-size:12.5px;margin-bottom:14px;">
            <b>Role</b><span><span class="role-tag ${s.role==='measure'?'role-measure':s.role==='time'?'role-time':s.role==='flag'?'role-flag':'role-dim'}">${esc(s.role)}</span></span>
            <b>Source</b><code>${esc(s.source || '—')}</code>
            <b>Meaning</b><span>${esc(s.meaning || '—')}</span>
            <b>Unit / Format</b><span>${esc(s.unit || 'none')}</span>
            <b>Grain</b><span>${esc(s.grain || '—')}</span>
            <b>Additivity</b><span>${esc(s.additivity || '—')}</span>
            <b>Formula / Expr</b><code>${esc(s.expr || s.field)}</code>
            <b>Sensitivity</b><span>${esc(s.sensitivity || 'synthetic / public')}</span>
            <b>Caveat / Note</b><span style="color:var(--warn)">${esc(s.caveat || 'None recorded')}</span>
          </div>
          ${bindBtns ? `<div style="display:flex;gap:8px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:10px;">${bindBtns}</div>` : ''}`;
        box.querySelectorAll('[data-bind-shelf]').forEach(btn => {
          btn.addEventListener('click', () => {
            if (cfg.onBindShelf) cfg.onBindShelf(btn.dataset.bindShelf, btn.dataset.bindField);
            closeModal();
            if (state.activeTab === 'shelves' && state.drawerOpen) renderDrawer();
          });
        });
      });
    };

    const openTableModal = () => {
      if (!cfg.getTableData) return;
      const { title, columns, rows } = cfg.getTableData();
      let sortCol = null, sortDir = -1;
      openModal(title || 'Accessible Data Table', box => {
        const draw = () => {
          const sorted = rows.slice();
          if (sortCol != null){
            sorted.sort((a,b) => {
              const av = a[sortCol], bv = b[sortCol];
              const an = Number(av), bn = Number(bv);
              if (!Number.isNaN(an) && !Number.isNaN(bn)) return (an - bn) * sortDir;
              return String(av ?? '').localeCompare(String(bv ?? '')) * sortDir;
            });
          }
          box.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:var(--ink-muted)">
            <span>${sorted.length} rows · click any column header to sort · non-color accessible view</span>
          </div>
          <div class="dt-wrap"><table class="dt"><thead><tr>${columns.map((c,i)=>`<th tabindex="0" data-ci="${i}">${esc(c.label)}${sortCol===c.key?(sortDir>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead>
          <tbody>${sorted.slice(0, 250).map(r => `<tr>${columns.map(c => `<td>${esc(c.fmt ? c.fmt(r[c.key], r) : r[c.key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
          box.querySelectorAll('th').forEach(th => {
            const act = () => {
              const key = columns[+th.dataset.ci].key;
              if (sortCol === key) sortDir *= -1; else { sortCol = key; sortDir = -1; }
              draw();
            };
            th.addEventListener('click', act);
            th.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
          });
        };
        draw();
      });
    };

    // Look B Radial Command Ring
    const radialBg = document.getElementById('radialBackdrop');
    const radialRing = document.getElementById('radialRing');
    const hudDock = document.getElementById('hudDock');
    const closeRadial = () => {
      state.radialOpen = false;
      radialBg.classList.remove('open');
      radialRing.classList.remove('open');
      if (hudDock) hudDock.classList.remove('radial-open');
    };
    const openRadial = (anchorEl, centerTitle, centerSub, actions) => {
      const r = anchorEl.getBoundingClientRect();
      const cx = Math.max(150, Math.min(window.innerWidth - 150, r.left + r.width / 2));
      const cy = Math.max(150, Math.min(window.innerHeight - 196, r.top - 120));
      radialRing.style.left = cx + 'px';
      radialRing.style.top = cy + 'px';
      radialRing.innerHTML = `<div class="radial-center"><span>${esc(centerTitle)}</span><small>${esc(centerSub)}</small></div>`;
      const rad = 96;
      actions.slice(0, 6).forEach((a, i) => {
        const ang = (-Math.PI / 2) + (i * Math.PI * 2 / Math.min(6, actions.length));
        const x = Math.cos(ang) * rad;
        const y = Math.sin(ang) * rad;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'radial-item';
        btn.style.transform = `translate(calc(-50% + ${x.toFixed(1)}px), calc(-50% + ${y.toFixed(1)}px))`;
        btn.innerHTML = `<kbd>${i + 1}</kbd><span>${esc(a.label)}</span>`;
        btn.addEventListener('click', () => { Sound.chime(i); closeRadial(); a.run(); });
        radialRing.appendChild(btn);
      });
      state.radialOpen = true;
      state.radialActions = actions;
      radialBg.classList.add('open');
      radialRing.classList.add('open');
      if (hudDock) hudDock.classList.add('radial-open');
      Sound.chime(5);
    };
    radialBg.addEventListener('click', closeRadial);

    // Wire header buttons
    document.querySelectorAll('[data-look-btn]').forEach(b => b.addEventListener('click', () => applyLook(b.dataset.lookBtn)));
    document.getElementById('btnTheme').addEventListener('click', () => applyTheme(state.theme === 'dark' ? 'light' : 'dark'));
    document.getElementById('btnCalm').addEventListener('click', () => applyCalm(!state.calm));
    const btnSound = document.getElementById('btnSound');
    const syncSoundBtn = () => {
      btnSound.textContent = Sound.on ? 'Sound: On' : 'Sound: Off';
      btnSound.classList.toggle('active', Sound.on);
      btnSound.setAttribute('aria-pressed', String(Sound.on));
    };
    btnSound.addEventListener('click', () => { Sound.toggle(); syncSoundBtn(); });
    syncSoundBtn();

    document.getElementById('btnTableTop').addEventListener('click', openTableModal);
    document.getElementById('btnReset').addEventListener('click', () => { Sound.chime(0); if (cfg.onReset) cfg.onReset(); });

    const dataBadge = document.getElementById('dataBadge');
    if (dataBadge && cfg.provenanceHtml){
      dataBadge.addEventListener('click', () => openModal(cfg.provenanceTitle || 'Data Provenance & Honesty', cfg.provenanceHtml));
    }

    document.querySelectorAll('.rail-btn').forEach(b => b.addEventListener('click', () => openTab(b.dataset.tab)));
    document.getElementById('drawerClose').addEventListener('click', () => openTab(state.activeTab));

    // HUD Idle fade
    if (hudDock){
      let idleTimer = null;
      const poke = () => {
        hudDock.classList.remove('idle');
        clearTimeout(idleTimer);
        idleTimer = setTimeout(() => { if (!state.radialOpen) hudDock.classList.add('idle'); }, 3500);
      };
      hudDock.addEventListener('mouseenter', poke);
      hudDock.addEventListener('focusin', poke);
      poke();
    }

    // Global Keyboard Shortcuts
    window.addEventListener('keydown', e => {
      if (e.target && ['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)) return;
      if (e.key === 'Escape'){ closeRadial(); closeModal(); }
      else if (state.radialOpen && e.key >= '1' && e.key <= '6'){
        const idx = +e.key - 1;
        if (state.radialActions && state.radialActions[idx]){
          e.preventDefault(); const fn = state.radialActions[idx].run; closeRadial(); fn();
        }
      }
      else if (e.key === 'l' || e.key === 'L'){ applyLook(state.look === 'rail' ? 'hud' : 'rail'); }
      else if (e.key === 'd' || e.key === 'D'){ applyTheme(state.theme === 'dark' ? 'light' : 'dark'); }
      else if (e.key === 't' || e.key === 'T'){ openTableModal(); }
      else if ((e.key === 'r' || e.key === 'R') && cfg.onOpenDefaultRadial){
        e.preventDefault();
        if (state.look !== 'hud') applyLook('hud');
        cfg.onOpenDefaultRadial();
      }
      else if (e.key === ' ' && cfg.onTogglePlay){ e.preventDefault(); cfg.onTogglePlay(); }
    });

    // Initial state application (silent during construction so callers finish initializing)
    applyTheme(state.theme, true);
    applyCalm(state.calm, true);
    document.body.dataset.look = state.look;
    document.querySelectorAll('[data-look-btn]').forEach(b => b.classList.toggle('on', b.dataset.lookBtn === state.look));
    document.querySelectorAll('.rail-btn').forEach(b => b.classList.toggle('on', b.dataset.tab === state.activeTab));
    queueMicrotask(() => renderDrawer());

    // Tooltip helper
    const tip = document.getElementById('tip');
    const showTip = (x, y, html) => {
      tip.innerHTML = html;
      tip.classList.add('show');
      const w = tip.offsetWidth || 240, h = tip.offsetHeight || 90;
      const lx = x + 16 + w > window.innerWidth ? Math.max(8, x - w - 14) : x + 14;
      const ly = y + 16 + h > window.innerHeight ? Math.max(8, y - h - 14) : y + 14;
      tip.style.left = lx + 'px';
      tip.style.top = ly + 'px';
    };
    const hideTip = () => tip.classList.remove('show');

    return {
      state, esc, Sound, setOpt, applyLook, applyTheme, applyCalm,
      renderDrawer, openModal, closeModal, showSemanticModal, openTableModal,
      openRadial, closeRadial, showTip, hideTip, fillOptionsList, renderSemanticsList
    };
  }

  return { createShell, esc, Sound };
})();
"""

def wrap_html(title, subtitle, badge_text, badge_class, stage_html, hud_html, script_body, extra_css=""):
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light" data-calm="0">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>{title} · Gemini Blind Remake</title>
<style>
{SHARED_CSS}
{extra_css}
</style>
</head>
<body data-look="rail">
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="brand-dot" aria-hidden="true"></span>
      <h1>{title}</h1>
      <span class="sub">{subtitle}</span>
      <button type="button" id="dataBadge" class="badge {badge_class}" title="Click for data provenance & honesty note">{badge_text}</button>
      <span class="badge badge-family" title="Gemini family blind remake (Antigravity on DERPY)">Gemini</span>
    </div>
    <div class="top-controls">
      <button type="button" id="btnGpuToggle" class="btn active" title="Toggle WebGL2/WebGPU flex vs simplified No-GPU fallback">GPU · WebGL2</button>
      <button type="button" id="btnShaderLook" class="btn" title="Switch PR 684 GPU shader lighting: Desk Glass vs Arcade Neon">Desk Glass</button>
      <div class="seg" role="group" aria-label="UX Look switcher (P44)">
        <button type="button" data-look-btn="rail" class="on" title="Look A: Right collapsible Studio/Clinic Rail (L)">Rail</button>
        <button type="button" data-look-btn="hud" title="Look B: Full-canvas HUD with Radial Command Ring (L)">HUD Radial</button>
      </div>
      <button type="button" id="btnTableTop" class="btn" title="Accessible Data Table (T)">Table</button>
      <button type="button" id="btnCalm" class="btn" title="Honour prefers-reduced-motion / Calm mode">Calm</button>
      <button type="button" id="btnSound" class="btn" title="Optional pentatonic chimes (remembered mute)">Sound: Off</button>
      <button type="button" id="btnTheme" class="btn" title="Switch Light / Dark theme (D)">Dark</button>
      <button type="button" id="btnReset" class="btn ghost" title="Reset shelves, filters and options">Reset</button>
    </div>
  </header>

  <div class="workspace">
    <main class="stage" id="stage">
      {stage_html}
      <div class="hud-dock" id="hudDock" aria-label="HUD Semantic Shelf Dock">
        {hud_html}
      </div>
    </main>

    <aside class="rail-wrap" aria-label="Studio / Clinic Inspector">
      <section class="drawer" id="drawer" aria-live="polite">
        <div class="drawer-head">
          <h2 id="drawerTitle">Viz-Making Shelves</h2>
          <button type="button" id="drawerClose" class="btn ghost" style="min-height:26px;padding:2px 7px;" aria-label="Collapse drawer">✕</button>
        </div>
        <div class="drawer-body" id="drawerBody"></div>
      </section>
      <nav class="rail" aria-label="Inspector Tabs">
        <button type="button" class="rail-btn on" data-tab="shelves" title="Viz-Making Shelves">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="4" rx="1"/><rect x="3" y="10" width="18" height="4" rx="1"/><rect x="3" y="16" width="18" height="4" rx="1"/></svg>
          <span>Shelves</span>
        </button>
        <button type="button" class="rail-btn" data-tab="semantics" title="Semantic Layer Objects">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="6" cy="6" r="3"/><circle cx="18" cy="6" r="3"/><circle cx="12" cy="18" r="3"/><path d="M8.5 7.5 11 15.5M15.5 7.5 13 15.5"/></svg>
          <span>Layer</span>
        </button>
        <button type="button" class="rail-btn" data-tab="options" title="Outside-Idea Options">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="4" y1="7" x2="20" y2="7"/><circle cx="9" cy="7" r="2.5" fill="currentColor"/><line x1="4" y1="17" x2="20" y2="17"/><circle cx="15" cy="17" r="2.5" fill="currentColor"/></svg>
          <span>Options</span>
        </button>
        <button type="button" class="rail-btn" data-tab="stories" title="Guided Story Chapters">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 5h10a4 4 0 0 1 4 4v10H8a4 4 0 0 0-4 4V5z"/></svg>
          <span>Stories</span>
        </button>
        <button type="button" class="rail-btn" data-tab="table" title="Accessible Data Table (T)">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="9" y1="4" x2="9" y2="20"/></svg>
          <span>Table</span>
        </button>
      </nav>
    </aside>
  </div>
</div>

<div class="radial-backdrop" id="radialBackdrop"></div>
<div class="radial-ring" id="radialRing" role="menu" aria-label="Radial Command Menu"></div>

<div class="modal-bg" id="modalBg" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
  <div class="modal-box">
    <div class="modal-hd">
      <h3 id="modalTitle">Inspector</h3>
      <button type="button" id="modalClose" class="btn ghost" aria-label="Close modal">✕</button>
    </div>
    <div class="modal-bd" id="modalBody"></div>
  </div>
</div>

<div class="tip" id="tip" role="status" aria-live="polite"></div>

<script>
{SHARED_GPU_JS}
</script>
<script>
{SHARED_JS}
</script>
<script>
{script_body}
</script>
</body>
</html>
"""
