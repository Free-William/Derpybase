// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Declarative SVG Visual Stage driven directly by Groovy's balllook: rows
// (all 8 looks: stream, lanes, shapes, river, orbit, plinko, clock, bubbles)
// and wild.csv rows (strings, cats, meat, crossing plank game, fireworks,
// sea, dance, garden). Respects reduced motion cleanly.
(function (root) {
  'use strict';

  const PITCH_COLORS = [
    '#b8401f', '#c96b1f', '#a68700', '#5e8a1e', '#1e8a4b', '#1d7468',
    '#22689e', '#3a57c4', '#5b45c9', '#8a37a8', '#bd2f63', '#a62639',
  ];
  const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const SHAPES = ['circle', 'rect', 'diamond', 'triangle'];

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function colorFor(ev, colorBy, chColors) {
    if (colorBy === 'pitch') {
      const m = ev.midi != null ? ((ev.midi % 12) + 12) % 12 : 0;
      return PITCH_COLORS[m];
    }
    if (colorBy === 'velocity') {
      const v = Math.max(0, Math.min(1, ev.velocity || 0.5));
      const r = Math.round(40 + v * 190);
      const b = Math.round(200 - v * 150);
      return `rgb(${r},78,${b})`;
    }
    return chColors[ev.channel] || ev.color || '#4b3fd1';
  }

  function shapeSvg(shape, cx, cy, r, fill, opacity, extra) {
    const op = opacity != null ? opacity : 0.9;
    const ex = extra || '';
    if (shape === 'rect') {
      return `<rect x="${(cx - r).toFixed(1)}" y="${(cy - r).toFixed(1)}" width="${(r * 2).toFixed(1)}" height="${(r * 2).toFixed(1)}" rx="2" fill="${fill}" opacity="${op}" ${ex}/>`;
    }
    if (shape === 'diamond') {
      return `<polygon points="${cx.toFixed(1)},${(cy - r * 1.2).toFixed(1)} ${(cx + r * 1.2).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + r * 1.2).toFixed(1)} ${(cx - r * 1.2).toFixed(1)},${cy.toFixed(1)}" fill="${fill}" opacity="${op}" ${ex}/>`;
    }
    if (shape === 'triangle') {
      return `<polygon points="${cx.toFixed(1)},${(cy - r * 1.2).toFixed(1)} ${(cx + r * 1.1).toFixed(1)},${(cy + r).toFixed(1)} ${(cx - r * 1.1).toFixed(1)},${(cy + r).toFixed(1)}" fill="${fill}" opacity="${op}" ${ex}/>`;
    }
    return `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r.toFixed(1)}" fill="${fill}" opacity="${op}" ${ex}/>`;
  }

  // Interactive game state for wild:crossing (press a gap to lay a plank!)
  const crossingPlanks = Object.create(null);
  function togglePlank(step) {
    crossingPlanks[step] = !crossingPlanks[step];
    return !!crossingPlanks[step];
  }

  function renderStageSvg(opts) {
    const tables = opts.tables || {};
    const sched = opts.schedule || { events: [], totalSeconds: 8, barSec: 2, startBar: 1, totalBars: 4 };
    const look = opts.look || { look: 'stream', title: 'One stream', layout: 'stream', lane_by: 'none', color_by: 'channel', shape_by: 'none', size_by: 'velocity', y_by: 'pitch', trail: 'gate' };
    const elapsed = opts.elapsed || 0;
    const levels = opts.levels || {};
    const calm = !!opts.calm;
    const W = opts.width || 720;
    const H = opts.height || 300;

    const chs = tables.channels || [];
    const chColors = Object.create(null);
    const chIdx = Object.create(null);
    chs.forEach((c, i) => { chColors[c.channel] = c.color || '#4b3fd1'; chIdx[c.channel] = i; });

    const layout = look.layout || 'stream';
    const parts = [];
    parts.push(`<svg class="stage-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(look.title || look.look)} visual stage" data-layout="${esc(layout)}" data-look="${esc(look.look || look.wild || 'stream')}">`);
    parts.push(`<rect x="0" y="0" width="${W}" height="${H}" rx="10" class="st-bg"/>`);

    // Window of events around current playhead (show 2 bars around playhead)
    const winSec = Math.max(2, sched.barSec * 2);
    const playX = W * 0.28;
    const visible = (sched.events || []).filter(ev => {
      const dt = ev.time - elapsed;
      return dt >= -winSec * 0.35 && dt <= winSec * 0.75;
    });

    if (layout === 'orbit') {
      const cx = W / 2, cy = H / 2;
      const maxR = Math.min(W, H) * 0.42;
      const barFrac = ((elapsed % sched.barSec) / sched.barSec);
      const handAng = barFrac * Math.PI * 2 - Math.PI / 2;
      chs.forEach((c, i) => {
        const r = 24 + ((i + 1) / Math.max(1, chs.length)) * (maxR - 24);
        parts.push(`<circle cx="${cx}" cy="${cy}" r="${r.toFixed(1)}" fill="none" stroke="${esc(c.color || '#666')}" stroke-opacity="0.22" stroke-width="1.2"/>`);
      });
      parts.push(`<line x1="${cx}" y1="${cy}" x2="${(cx + Math.cos(handAng) * maxR).toFixed(1)}" y2="${(cy + Math.sin(handAng) * maxR).toFixed(1)}" stroke="currentColor" stroke-opacity="0.55" stroke-width="2"/>`);
      visible.slice(0, 140).forEach(ev => {
        const i = chIdx[ev.channel] || 0;
        const r = 24 + ((i + 1) / Math.max(1, chs.length)) * (maxR - 24);
        const ang = (ev.step / 16) * Math.PI * 2 - Math.PI / 2;
        const x = cx + Math.cos(ang) * r;
        const y = cy + Math.sin(ang) * r;
        const active = Math.abs(ev.time - elapsed) < 0.09;
        const rad = (active && !calm ? 8 : 5) * (0.6 + ev.velocity * 0.6);
        parts.push(shapeSvg('circle', x, y, rad, colorFor(ev, look.color_by, chColors), active ? 1 : 0.75));
      });
    } else if (layout === 'clock') {
      const cx = W / 2, cy = H / 2, R = Math.min(W, H) * 0.38;
      parts.push(`<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="currentColor" stroke-opacity="0.18" stroke-width="1.5"/>`);
      for (let h = 0; h < 12; h++) {
        const ang = (h / 12) * Math.PI * 2 - Math.PI / 2;
        const x = cx + Math.cos(ang) * R, y = cy + Math.sin(ang) * R;
        const tx = cx + Math.cos(ang) * (R + 18), ty = cy + Math.sin(ang) * (R + 18);
        parts.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="${PITCH_COLORS[h]}" opacity="0.45"/>`);
        parts.push(`<text x="${tx.toFixed(1)}" y="${(ty + 4).toFixed(1)}" text-anchor="middle" class="st-lbl">${NOTE_NAMES[h]}</text>`);
      }
      const activePts = [];
      let drumPulse = 0;
      visible.forEach(ev => {
        if (Math.abs(ev.time - elapsed) > 0.16) return;
        if (ev.kind === 'drum') { drumPulse = Math.max(drumPulse, ev.velocity); return; }
        if (ev.midi != null) {
          const h = ((ev.midi % 12) + 12) % 12;
          const ang = (h / 12) * Math.PI * 2 - Math.PI / 2;
          const x = cx + Math.cos(ang) * R, y = cy + Math.sin(ang) * R;
          activePts.push([x, y, PITCH_COLORS[h]]);
          parts.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="9" fill="${PITCH_COLORS[h]}"/>`);
        }
      });
      if (activePts.length >= 2) {
        parts.push(`<polygon points="${activePts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ')}" fill="#4b3fd1" fill-opacity="0.22" stroke="#4b3fd1" stroke-width="2"/>`);
      }
      parts.push(`<circle cx="${cx}" cy="${cy}" r="${(16 + (calm ? 0 : drumPulse * 24)).toFixed(1)}" fill="#b8401f" opacity="${(0.25 + drumPulse * 0.6).toFixed(2)}"/>`);
    } else if (layout === 'bubbles') {
      const strips = tables.strips || [];
      const cols = Math.max(4, Math.ceil(strips.length / 2));
      strips.forEach((s, i) => {
        const col = i % cols, row = Math.floor(i / cols);
        const cx = ((col + 0.5) / cols) * (W - 40) + 20;
        const cy = row === 0 ? H * 0.34 : H * 0.72;
        const lvl = levels[s.strip] || Number(s.level || 0.4) * 0.35;
        const r = 14 + (calm ? 12 : lvl * 30);
        parts.push(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r.toFixed(1)}" fill="${esc(s.color || '#4b3fd1')}" opacity="${s.mute === '1' ? '0.18' : '0.72'}"/>`);
        parts.push(`<text x="${cx.toFixed(1)}" y="${(cy + 4).toFixed(1)}" text-anchor="middle" class="st-lbl-w">${esc(s.name || s.strip)}</text>`);
      });
    } else if (layout === 'fall') {
      // Plinko through the mixer routes
      const strips = tables.strips || [];
      const tierY = { channel: 42, group: 135, send: 175, master: H - 36 };
      const pos = Object.create(null);
      ['channel', 'group', 'send', 'master'].forEach(k => {
        const list = strips.filter(s => s.kind === k);
        list.forEach((s, i) => {
          pos[s.strip] = { x: ((i + 1) / (list.length + 1)) * (W - 40) + 20, y: tierY[k], color: s.color || '#555', name: s.name || s.strip };
        });
      });
      (tables.routes || []).forEach(r => {
        const a = pos[r.from], b = pos[r.to];
        if (!a || !b) return;
        parts.push(`<line x1="${a.x.toFixed(1)}" y1="${a.y}" x2="${b.x.toFixed(1)}" y2="${b.y}" stroke="${esc(a.color)}" stroke-opacity="${(0.18 + Number(r.amount || 0.2) * 0.5).toFixed(2)}" stroke-width="${(1 + Number(r.amount || 0.2) * 3).toFixed(1)}"/>`);
      });
      Object.keys(pos).forEach(k => {
        const p = pos[k];
        parts.push(`<rect x="${(p.x - 24).toFixed(1)}" y="${p.y - 10}" width="48" height="20" rx="5" fill="${esc(p.color)}" opacity="0.85"/>`);
        parts.push(`<text x="${p.x.toFixed(1)}" y="${p.y + 4}" text-anchor="middle" class="st-lbl-w">${esc(p.name.slice(0, 7))}</text>`);
      });
      visible.slice(0, 40).forEach(ev => {
        const dt = elapsed - ev.time;
        if (dt < 0 || dt > 0.45) return;
        const p = pos[ev.channel];
        const m = pos.master;
        if (!p || !m) return;
        const frac = Math.min(1, dt / 0.45);
        const bx = p.x + (m.x - p.x) * frac;
        const by = p.y + (m.y - p.y) * frac;
        parts.push(`<circle cx="${bx.toFixed(1)}" cy="${by.toFixed(1)}" r="${(4 + ev.velocity * 5).toFixed(1)}" fill="${esc(p.color)}"/>`);
      });
    } else if (layout === 'walkers') {
      // Wild #2: "The crossing" — interactive game! Notes are ground, rests are gaps; click a gap to lay a plank!
      const curBar = Math.floor(elapsed / sched.barSec) + sched.startBar;
      const barSteps = Object.create(null);
      (sched.events || []).forEach(ev => { if (ev.bar === curBar) barSteps[ev.step] = ev.color || '#2e7a3c'; });
      const cellW = (W - 40) / 16;
      const groundY = H * 0.7;
      for (let s = 0; s < 16; s++) {
        const x = 20 + s * cellW;
        if (barSteps[s]) {
          parts.push(`<rect x="${x.toFixed(1)}" y="${groundY}" width="${(cellW - 3).toFixed(1)}" height="20" rx="3" fill="${esc(barSteps[s])}"/>`);
        } else if (crossingPlanks[s]) {
          parts.push(`<rect x="${x.toFixed(1)}" y="${groundY}" width="${(cellW - 3).toFixed(1)}" height="12" rx="2" fill="#c98b2c" class="st-plank" data-plank="${s}" style="cursor:pointer"/>`);
        } else {
          parts.push(`<rect x="${x.toFixed(1)}" y="${groundY + 4}" width="${(cellW - 3).toFixed(1)}" height="16" rx="2" fill="none" stroke="#999" stroke-dasharray="3 2" class="st-gap" data-plank="${s}" style="cursor:pointer"><title>Gap at step ${s + 1}: click to lay a plank</title></rect>`);
        }
      }
      const stepPos = ((elapsed / sched.stepSec) % 16);
      const sx = 20 + stepPos * cellW + cellW / 2;
      const onGap = !barSteps[Math.floor(stepPos)] && !crossingPlanks[Math.floor(stepPos)];
      const sy = onGap ? groundY - 46 : groundY - 14;
      if (onGap) parts.push(`<line x1="${sx.toFixed(1)}" y1="${sy - 10}" x2="${sx.toFixed(1)}" y2="${sy - 32}" stroke="#888"/><circle cx="${sx.toFixed(1)}" cy="${sy - 40}" r="11" fill="#bd2f63" opacity="0.85"/>`);
      parts.push(`<circle cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="10" fill="#2e7a3c"/>`);
      parts.push(`<text x="20" y="26" class="st-lbl">The Crossing — click any dashed rest gap to lay a plank (${Object.values(crossingPlanks).filter(Boolean).length} laid)</text>`);
    } else if (layout === 'fireworks' || layout === 'garden' || layout === 'sea' || layout === 'cats' || layout === 'grill' || layout === 'strings') {
      // Wild expressive layouts driven from row metadata
      const rowsN = Math.max(1, chs.length);
      if (layout === 'strings') {
        chs.forEach((c, i) => {
          const y = 24 + (i + 0.5) * ((H - 48) / rowsN);
          const lvl = levels[c.channel] || 0;
          const vib = calm ? 0 : Math.sin(elapsed * 40 + i) * lvl * 8;
          parts.push(`<path d="M 20 ${y.toFixed(1)} Q ${(W / 2).toFixed(1)} ${(y + vib).toFixed(1)} ${W - 20} ${y.toFixed(1)}" fill="none" stroke="${esc(c.color || '#666')}" stroke-width="${(1.5 + lvl * 2).toFixed(1)}"/>`);
        });
        parts.push(`<line x1="${playX}" y1="16" x2="${playX}" y2="${H - 16}" stroke="currentColor" stroke-opacity="0.45" stroke-width="2"/>`);
      }
      visible.slice(0, 120).forEach(ev => {
        const dt = ev.time - elapsed;
        const x = playX + (dt / winSec) * (W - 60);
        const i = chIdx[ev.channel] || 0;
        const y = layout === 'fireworks'
          ? H - 30 - (((ev.midi != null ? ev.midi : 48) - 24) / 72) * (H - 60)
          : 24 + (i + 0.5) * ((H - 48) / rowsN);
        const active = Math.abs(dt) < 0.08;
        const col = colorFor(ev, look.color_by, chColors);
        const r = 4 + ev.velocity * 6;
        if (layout === 'fireworks' && active) {
          for (let k = 0; k < 8; k++) {
            const a = (k / 8) * Math.PI * 2;
            parts.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${(x + Math.cos(a) * 18).toFixed(1)}" y2="${(y + Math.sin(a) * 18).toFixed(1)}" stroke="${col}" stroke-width="2"/>`);
          }
        } else if (layout === 'garden') {
          parts.push(`<line x1="${x.toFixed(1)}" y1="${H - 18}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="#2e7a3c" stroke-width="1.5" opacity="0.6"/>`);
          parts.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(active ? r * 1.4 : r).toFixed(1)}" fill="${col}"/>`);
        } else {
          parts.push(shapeSvg(layout === 'grill' ? 'rect' : 'circle', x, y, active ? r * 1.3 : r, col, active ? 1 : 0.8));
        }
      });
      parts.push(`<text x="16" y="20" class="st-lbl">${esc(look.title || layout)}: ${esc(look.about || '')}</text>`);
    } else {
      // Standard stream layouts: stream, lanes, shapes, river
      const laneBy = look.lane_by || 'none';
      const lanes = laneBy === 'channel'
        ? chs.map(c => c.channel)
        : laneBy === 'kind'
          ? ['drum', 'bass', 'chords', 'lead']
          : laneBy === 'group'
            ? Array.from(new Set((tables.tracks || []).map(t => t.group || 'master')))
            : ['all'];

      const trackGroup = Object.create(null);
      (tables.tracks || []).forEach(t => { trackGroup[t.track] = t.group || 'master'; });

      // Draw lane guides
      lanes.forEach((ln, idx) => {
        const y = 26 + ((idx + 0.5) / Math.max(1, lanes.length)) * (H - 52);
        parts.push(`<line x1="20" y1="${y.toFixed(1)}" x2="${W - 20}" y2="${y.toFixed(1)}" stroke="currentColor" stroke-opacity="0.1" stroke-dasharray="4 4"/>`);
        if (laneBy !== 'none') parts.push(`<text x="10" y="${(y + 3).toFixed(1)}" class="st-lbl">${esc(ln)}</text>`);
      });
      // Playhead line
      parts.push(`<line x1="${playX}" y1="14" x2="${playX}" y2="${H - 14}" stroke="currentColor" stroke-opacity="0.5" stroke-width="2"/>`);

      visible.slice(0, 160).forEach(ev => {
        const dt = ev.time - elapsed;
        const x = playX + (dt / winSec) * (W - 60);
        let y;
        if (look.y_by === 'pitch' && laneBy === 'none') {
          y = ev.midi != null
            ? H - 36 - Math.max(0, Math.min(1, (ev.midi - 28) / 60)) * (H - 64)
            : H - 22 - ((chIdx[ev.channel] || 0) % 6) * 5;
        } else {
          const laneKey = laneBy === 'channel' ? ev.channel : laneBy === 'kind' ? ev.kind : laneBy === 'group' ? (trackGroup[ev.channel] || 'master') : 'all';
          const li = Math.max(0, lanes.indexOf(laneKey));
          const base = 26 + ((li + 0.5) / Math.max(1, lanes.length)) * (H - 52);
          const hop = (!calm && look.y_by === 'lane') ? -Math.abs(Math.sin(dt * 8)) * 10 : 0;
          y = base + hop;
        }
        const col = colorFor(ev, look.color_by, chColors);
        const r = look.size_by === 'gate'
          ? Math.max(3, Math.min(11, 3 + ev.duration * 6))
          : 3.5 + ev.velocity * 6;
        const shape = look.shape_by === 'channel'
          ? SHAPES[(chIdx[ev.channel] || 0) % SHAPES.length]
          : look.shape_by === 'kind'
            ? SHAPES[Math.max(0, ['drum', 'bass', 'chords', 'lead'].indexOf(ev.kind)) % SHAPES.length]
            : 'circle';
        if (look.trail === 'gate' || look.trail === 'comet') {
          const tw = Math.max(6, (ev.duration / winSec) * (W - 60));
          parts.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${(x + tw).toFixed(1)}" y2="${y.toFixed(1)}" stroke="${col}" stroke-width="${(r * 0.7).toFixed(1)}" stroke-linecap="round" stroke-opacity="0.35"/>`);
        }
        const active = Math.abs(dt) < 0.08;
        parts.push(shapeSvg(shape, x, y, active && !calm ? r * 1.25 : r, col, active ? 1 : 0.85));
      });
    }

    parts.push('</svg>');
    return parts.join('');
  }

  const API = { renderStageSvg, togglePlank, crossingPlanks };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.GroovyStage = API;
})(typeof window !== 'undefined' ? window : globalThis);
