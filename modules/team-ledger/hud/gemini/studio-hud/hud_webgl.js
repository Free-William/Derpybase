// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD WebGL2 Procedural Engine with automatic & testable Canvas 2D fallback.
// Drives both the ambient telemetry backdrop AND WebGL2 radial/harmonic gauge canvases purely from data uniforms.
(function (root) {
  'use strict';
  var StudioHud = root.StudioHud = root.StudioHud || {};

  var VERT_SRC = [
    '#version 300 es',
    'in vec2 a_pos;',
    'out vec2 v_uv;',
    'void main() {',
    '  v_uv = a_pos * 0.5 + 0.5;',
    '  gl_Position = vec4(a_pos, 0.0, 1.0);',
    '}'
  ].join('\n');

  // Ambient data-driven backdrop shader for orbital-holodeck (u_mode=0) and kinetic-prism (u_mode=1)
  var BACKDROP_FRAG = [
    '#version 300 es',
    'precision highp float;',
    'in vec2 v_uv;',
    'out vec4 fragColor;',
    'uniform vec2 u_res;',
    'uniform float u_time;',
    'uniform float u_calm;',
    'uniform int u_mode;',
    'uniform vec2 u_focus;',
    'uniform vec3 u_bg;',
    'uniform vec3 u_accent;',
    'uniform vec3 u_accent2;',
    'uniform float u_series[32];',
    'void main() {',
    '  vec2 uv = v_uv;',
    '  float aspect = u_res.x / max(u_res.y, 1.0);',
    '  vec2 p = (uv - vec2(0.5)) * vec2(aspect, 1.0);',
    '  float t = mix(u_time, 0.0, u_calm);',
    '  vec3 col = u_bg;',
    '  int idx = int(clamp(uv.x * 31.0, 0.0, 31.0));',
    '  float sVal = u_series[idx];',
    '  if (u_mode == 0) {',
    '    // Orbital Holodeck: diegetic visor horizon arcs + data-driven energy halo',
    '    vec2 f = (u_focus - vec2(0.5)) * vec2(aspect, 1.0);',
    '    float d = length(p - f * 0.25);',
    '    float rings = smoothstep(0.012, 0.0, abs(fract(d * 5.2 - t * 0.04) - 0.5));',
    '    float horizon = smoothstep(0.008, 0.0, abs(p.y + 0.12 * sin(p.x * 2.2 + t * 0.18)));',
    '    float glow = exp(-d * 2.6) * (0.14 + 0.16 * sVal);',
    '    vec2 g = abs(fract(uv * vec2(28.0, 16.0)) - 0.5);',
    '    float grid = smoothstep(0.485, 0.5, max(g.x, g.y)) * 0.06;',
    '    col += u_accent2 * (rings * 0.06 + grid + glow * 0.75);',
    '    col += u_accent * (horizon * 0.05 + exp(-length(p - f) * 3.4) * 0.11);',
    '  } else {',
    '    // Kinetic Prism: diagonal rhythm wave bands modulated by real daily series',
    '    float diag = uv.x * 0.85 + uv.y * 0.55;',
    '    float band = sin(diag * 26.0 - t * 0.65) * 0.5 + 0.5;',
    '    float ribbon = smoothstep(0.86, 0.98, band) * (0.045 + 0.09 * sVal);',
    '    float slash = smoothstep(0.009, 0.0, abs(fract(diag * 6.0) - 0.5)) * 0.065;',
    '    float pulse = exp(-length(p) * 1.9) * (0.08 + 0.12 * sVal);',
    '    col += u_accent2 * (ribbon + pulse * 0.65);',
    '    col += u_accent * (slash * (0.4 + 0.8 * sVal));',
    '  }',
    '  float vig = smoothstep(1.35, 0.25, length(p));',
    '  col *= mix(0.74, 1.0, vig);',
    '  fragColor = vec4(col, 1.0);',
    '}'
  ].join('\n');

  // Procedural WebGL2 Gauge Shader (Orbital Fresnel Ring OR Kinetic Harmonic Spectrum Ring)
  var GAUGE_FRAG = [
    '#version 300 es',
    'precision highp float;',
    'in vec2 v_uv;',
    'out vec4 fragColor;',
    'uniform float u_value;',
    'uniform float u_unmetered;',
    'uniform float u_time;',
    'uniform float u_calm;',
    'uniform int u_mode;',
    'uniform vec3 u_color;',
    'uniform vec3 u_accent;',
    'uniform vec3 u_bg;',
    'uniform float u_bins[16];',
    'const float PI = 3.14159265;',
    'void main() {',
    '  vec2 p = v_uv * 2.0 - 1.0;',
    '  float r = length(p);',
    '  if (r > 0.98) discard;',
    '  float a = atan(p.x, -p.y);',
    '  float ang = fract((a + PI) / (2.0 * PI) + 0.5);',
    '  float t = mix(u_time, 0.0, u_calm);',
    '  vec3 col = u_bg;',
    '  float alpha = 0.0;',
    '  if (u_mode == 0) {',
    '    // Orbital Fresnel arc gauge',
    '    float track = smoothstep(0.095, 0.075, abs(r - 0.72));',
    '    float filled = step(ang, clamp(u_value, 0.03, 0.98));',
    '    float unm = step(clamp(u_value, 0.03, 0.98), ang) * step(ang, clamp(u_value + u_unmetered, 0.0, 0.98));',
    '    float hatch = step(0.5, fract((p.x + p.y) * 14.0));',
    '    float innerRing = smoothstep(0.025, 0.008, abs(r - 0.52)) * 0.55;',
    '    float pulse = 0.88 + 0.12 * sin(t * 2.2 - ang * 12.0);',
    '    float glow = exp(-abs(r - 0.72) * 11.0) * filled * 0.55;',
    '    col = mix(u_bg, u_color * 0.28, track);',
    '    col = mix(col, u_color * (1.05 * pulse), track * filled);',
    '    col = mix(col, u_accent * 0.85, track * unm * hatch);',
    '    col += u_color * glow + u_accent * innerRing * 0.35;',
    '    // 24 radial ticks',
    '    float tick = smoothstep(0.05, 0.015, abs(fract(ang * 24.0) - 0.5)) * step(0.84, r) * step(r, 0.92);',
    '    col += u_accent * tick * 0.65;',
    '    alpha = clamp(track + glow + innerRing + tick, 0.0, 1.0);',
    '  } else {',
    '    // Kinetic Prism harmonic equalizer ring',
    '    int bi = int(clamp(floor(ang * 16.0), 0.0, 15.0));',
    '    float bv = u_bins[bi];',
    '    float cellEdge = smoothstep(0.04, 0.09, abs(fract(ang * 16.0) - 0.5));',
    '    float outerR = 0.56 + 0.36 * bv;',
    '    float bar = step(0.52, r) * step(r, outerR) * (1.0 - cellEdge * 0.85);',
    '    float baseRing = smoothstep(0.035, 0.012, abs(r - 0.48));',
    '    float peakRing = smoothstep(0.022, 0.008, abs(r - 0.92)) * step(ang, clamp(u_value, 0.04, 0.98));',
    '    float unm = step(clamp(u_value, 0.04, 0.98), ang) * step(ang, clamp(u_value + u_unmetered, 0.0, 0.98));',
    '    float hatch = step(0.5, fract((p.x - p.y) * 16.0)) * step(0.86, r) * step(r, 0.95);',
    '    float shimmer = 0.9 + 0.1 * sin(t * 3.0 + float(bi) * 0.6);',
    '    col = u_bg;',
    '    col = mix(col, u_color * shimmer, bar);',
    '    col += u_accent * (baseRing * 0.65 + peakRing * 0.95);',
    '    col = mix(col, vec3(1.0, 0.62, 0.25), unm * hatch);',
    '    alpha = clamp(bar + baseRing + peakRing + unm * hatch, 0.0, 1.0);',
    '  }',
    '  fragColor = vec4(col, alpha);',
    '}'
  ].join('\n');

  function compileProgram(gl, vsSrc, fsSrc) {
    function make(type, src) {
      var s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
        gl.deleteShader(s);
        return null;
      }
      return s;
    }
    var vs = make(gl.VERTEX_SHADER, vsSrc);
    var fs = make(gl.FRAGMENT_SHADER, fsSrc);
    if (!vs || !fs) return null;
    var p = gl.createProgram();
    gl.attachShader(p, vs);
    gl.attachShader(p, fs);
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      gl.deleteProgram(p);
      return null;
    }
    return p;
  }

  function detectWebGL2() {
    try {
      var c = document.createElement('canvas');
      var gl = c.getContext('webgl2', { antialias: true, alpha: true, preserveDrawingBuffer: true });
      if (!gl) return false;
      var ok = !!compileProgram(gl, VERT_SRC, GAUGE_FRAG);
      var ext = gl.getExtension('WEBGL_lose_context');
      if (ext) ext.loseContext();
      return ok;
    } catch (e) {
      return false;
    }
  }

  var HAS_WEBGL2 = null;
  function supportsWebGL2() {
    if (HAS_WEBGL2 === null) HAS_WEBGL2 = detectWebGL2();
    return HAS_WEBGL2;
  }

  // Shared Canvas 2D fallback renderer for backdrop (works on ALL 4 looks, zero GPU needed)
  function drawBackdrop2D(canvas, st) {
    var dpr = Math.min(root.devicePixelRatio || 1, 2);
    var w = Math.max(320, Math.floor((canvas.clientWidth || root.innerWidth) * dpr));
    var h = Math.max(200, Math.floor((canvas.clientHeight || root.innerHeight) * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    var g = canvas.getContext('2d');
    if (!g) return;
    var tok = StudioHud.Core.tokensFor(st.look);
    g.fillStyle = tok['f-bg'] || '#081017';
    g.fillRect(0, 0, w, h);

    var look = st.look;
    var series = st.series || [];
    if (look === 'tactical-vector') {
      g.strokeStyle = 'rgba(94, 242, 230, 0.055)';
      g.lineWidth = 1;
      var step = Math.round(44 * dpr);
      for (var x = 0; x < w; x += step) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); }
      for (var y = 0; y < h; y += step) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
      // Subtle data horizon curve across bottom
      g.strokeStyle = 'rgba(94, 242, 230, 0.14)';
      g.beginPath();
      for (var i = 0; i < 32; i++) {
        var px = (i / 31) * w;
        var py = h - (24 + (series[i] || 0) * 64) * dpr;
        if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
      }
      g.stroke();
    } else if (look === 'cartographer-astrolabe') {
      // Warm vellum rhumb lines & subtle latitude/longitude graticule
      g.strokeStyle = 'rgba(143, 50, 25, 0.065)';
      g.lineWidth = 1;
      var cx = w * 0.78, cy = h * 0.24;
      for (var r = 90 * dpr; r < Math.max(w, h) * 1.1; r += 130 * dpr) {
        g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();
      }
      for (var k = 0; k < 16; k++) {
        var a = (k * Math.PI) / 8;
        g.beginPath();
        g.moveTo(cx, cy);
        g.lineTo(cx + Math.cos(a) * Math.max(w, h), cy + Math.sin(a) * Math.max(w, h));
        g.stroke();
      }
    } else if (look === 'orbital-holodeck') {
      // Software Canvas 2D fallback for Orbital Holodeck: concentric orbital rings + data glow
      var ox = w * (0.5 + (st.focus[0] - 0.5) * 0.2);
      var oy = h * (0.5 + (st.focus[1] - 0.5) * 0.2);
      var grad = g.createRadialGradient(ox, oy, 20 * dpr, ox, oy, Math.max(w, h) * 0.6);
      grad.addColorStop(0, 'rgba(86, 212, 255, 0.16)');
      grad.addColorStop(0.5, 'rgba(255, 190, 85, 0.06)');
      grad.addColorStop(1, 'rgba(6, 10, 22, 0)');
      g.fillStyle = grad;
      g.fillRect(0, 0, w, h);
      g.strokeStyle = 'rgba(86, 212, 255, 0.11)';
      g.lineWidth = 1;
      for (var or = 70 * dpr; or < Math.max(w, h) * 0.75; or += 95 * dpr) {
        g.beginPath(); g.arc(ox, oy, or, 0, Math.PI * 2); g.stroke();
      }
    } else {
      // Software Canvas 2D fallback for Kinetic Prism: diagonal energy wave ribbons
      g.save();
      g.strokeStyle = 'rgba(255, 107, 139, 0.12)';
      g.lineWidth = 10 * dpr;
      for (var b = -h; b < w + h; b += 68 * dpr) {
        var sIdx = Math.abs(Math.floor(b / (68 * dpr))) % 32;
        g.globalAlpha = 0.08 + 0.14 * (series[sIdx] || 0);
        g.beginPath();
        g.moveTo(b, 0);
        g.lineTo(b - h * 0.62, h);
        g.stroke();
      }
      g.restore();
    }
  }

  // Canvas 2D procedural fallback for WebGL2 Gauge canvases (pixel-crisp equivalent)
  function drawGauge2D(canvas, opts) {
    var dpr = Math.min(root.devicePixelRatio || 1, 2);
    var size = Math.round(96 * dpr);
    if (canvas.width !== size || canvas.height !== size) { canvas.width = size; canvas.height = size; }
    var g = canvas.getContext('2d');
    if (!g) return;
    g.clearRect(0, 0, size, size);
    var cx = size / 2, cy = size / 2;
    var val = Math.max(0.03, Math.min(0.98, +opts.value || 0));
    var unm = Math.max(0, Math.min(0.95 - val, +opts.unmetered || 0));
    var color = opts.color || '#56d4ff';
    var accent = opts.accent || '#ffbe55';
    var start = -Math.PI / 2;

    if (opts.mode === 0) {
      // Orbital Holodeck 2D fallback
      var r = size * 0.36;
      g.lineWidth = size * 0.085;
      g.strokeStyle = 'rgba(146, 175, 222, 0.18)';
      g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();

      g.strokeStyle = color;
      g.shadowColor = color;
      g.shadowBlur = 8 * dpr;
      g.beginPath(); g.arc(cx, cy, r, start, start + val * Math.PI * 2); g.stroke();
      g.shadowBlur = 0;

      if (unm > 0.01) {
        g.strokeStyle = accent;
        g.setLineDash([3 * dpr, 3 * dpr]);
        g.beginPath(); g.arc(cx, cy, r, start + val * Math.PI * 2, start + (val + unm) * Math.PI * 2); g.stroke();
        g.setLineDash([]);
      }
      g.lineWidth = 1.2 * dpr;
      g.strokeStyle = accent;
      g.globalAlpha = 0.5;
      g.beginPath(); g.arc(cx, cy, size * 0.25, 0, Math.PI * 2); g.stroke();
      g.globalAlpha = 1;
      for (var t = 0; t < 24; t++) {
        var ta = start + (t / 24) * Math.PI * 2;
        g.beginPath();
        g.moveTo(cx + Math.cos(ta) * size * 0.42, cy + Math.sin(ta) * size * 0.42);
        g.lineTo(cx + Math.cos(ta) * size * 0.46, cy + Math.sin(ta) * size * 0.46);
        g.stroke();
      }
    } else {
      // Kinetic Prism harmonic ring 2D fallback
      var bins = opts.bins || [];
      g.lineWidth = 1.5 * dpr;
      g.strokeStyle = accent;
      g.globalAlpha = 0.7;
      g.beginPath(); g.arc(cx, cy, size * 0.23, 0, Math.PI * 2); g.stroke();
      g.globalAlpha = 1;
      for (var i = 0; i < 16; i++) {
        var a0 = start + (i / 16) * Math.PI * 2 + 0.05;
        var a1 = start + ((i + 1) / 16) * Math.PI * 2 - 0.05;
        var bv = bins[i] !== undefined ? bins[i] : 0.25;
        var r0 = size * 0.26;
        var r1 = size * (0.28 + 0.18 * bv);
        g.fillStyle = color;
        g.beginPath();
        g.arc(cx, cy, r1, a0, a1);
        g.arc(cx, cy, r0, a1, a0, true);
        g.closePath();
        g.fill();
      }
      g.lineWidth = 2.2 * dpr;
      g.strokeStyle = accent;
      g.beginPath(); g.arc(cx, cy, size * 0.46, start, start + val * Math.PI * 2); g.stroke();
      if (unm > 0.01) {
        g.strokeStyle = '#ff9248';
        g.setLineDash([3 * dpr, 3 * dpr]);
        g.beginPath(); g.arc(cx, cy, size * 0.46, start + val * Math.PI * 2, start + (val + unm) * Math.PI * 2); g.stroke();
        g.setLineDash([]);
      }
    }
  }

  // Render a single WebGL2 or Canvas 2D fallback gauge onto a canvas
  function renderGaugeCanvas(canvas, opts) {
    var useGpu = !opts.forceFallback && supportsWebGL2();
    var mode = opts.look === 'kinetic-prism' ? 1 : 0;
    if (!useGpu) {
      drawGauge2D(canvas, {
        value: opts.value, unmetered: opts.unmetered, color: opts.color,
        accent: opts.accent, mode: mode, bins: opts.bins
      });
      canvas.setAttribute('data-renderer', 'canvas2d-fallback');
      return 'canvas2d-fallback';
    }
    try {
      var dpr = Math.min(root.devicePixelRatio || 1, 2);
      var size = Math.round(96 * dpr);
      if (canvas.width !== size || canvas.height !== size) { canvas.width = size; canvas.height = size; }
      var gl = canvas.getContext('webgl2', { antialias: true, alpha: true, preserveDrawingBuffer: true });
      if (!gl) throw new Error('no webgl2');
      var prog = compileProgram(gl, VERT_SRC, GAUGE_FRAG);
      if (!prog) throw new Error('shader compile failed');
      var buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      var loc = gl.getAttribLocation(prog, 'a_pos');
      gl.viewport(0, 0, size, size);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(prog);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

      var binsArr = new Float32Array(16);
      for (var i = 0; i < 16; i++) binsArr[i] = (opts.bins && opts.bins[i] !== undefined) ? opts.bins[i] : 0.25;

      gl.uniform1f(gl.getUniformLocation(prog, 'u_value'), +opts.value || 0);
      gl.uniform1f(gl.getUniformLocation(prog, 'u_unmetered'), +opts.unmetered || 0);
      gl.uniform1f(gl.getUniformLocation(prog, 'u_time'), opts.time || 0);
      gl.uniform1f(gl.getUniformLocation(prog, 'u_calm'), opts.reducedMotion ? 1.0 : 0.0);
      gl.uniform1i(gl.getUniformLocation(prog, 'u_mode'), mode);
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_color'), StudioHud.Core.hexToRgb01(opts.color));
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_accent'), StudioHud.Core.hexToRgb01(opts.accent));
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_bg'), StudioHud.Core.hexToRgb01(opts.bg));
      gl.uniform1fv(gl.getUniformLocation(prog, 'u_bins[0]'), binsArr);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      canvas.setAttribute('data-renderer', 'webgl2');
      return 'webgl2';
    } catch (e) {
      // Fresh canvas fallback if a context was already bound
      drawGauge2D(canvas, {
        value: opts.value, unmetered: opts.unmetered, color: opts.color,
        accent: opts.accent, mode: mode, bins: opts.bins
      });
      canvas.setAttribute('data-renderer', 'canvas2d-fallback');
      return 'canvas2d-fallback';
    }
  }

  // Mount persistent backdrop controller (replaces canvas cleanly when switching 2D <-> WebGL2)
  function createBackdrop(wrapEl) {
    var st = {
      look: 'tactical-vector',
      series: new Float32Array(32),
      focus: [0.5, 0.5],
      reducedMotion: false,
      forceFallback: false,
      activeRenderer: 'canvas2d',
      raf: 0,
      canvas: null,
      gl: null,
      prog: null
    };

    function resetCanvas(wantWebGL) {
      wrapEl.textContent = '';
      var c = document.createElement('canvas');
      c.className = 'hud-backdrop-canvas';
      c.setAttribute('aria-hidden', 'true');
      wrapEl.appendChild(c);
      st.canvas = c;
      st.gl = null;
      st.prog = null;
      if (wantWebGL) {
        try {
          var gl = c.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true });
          if (gl) {
            var prog = compileProgram(gl, VERT_SRC, BACKDROP_FRAG);
            if (prog) {
              var buf = gl.createBuffer();
              gl.bindBuffer(gl.ARRAY_BUFFER, buf);
              gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
              st.gl = gl;
              st.prog = prog;
              st.activeRenderer = 'webgl2';
              c.setAttribute('data-renderer', 'webgl2');
              return;
            }
          }
        } catch (e) {}
      }
      st.activeRenderer = (StudioHud.Core.lookById(st.look).renderer === 'webgl2') ? 'canvas2d-fallback' : 'canvas2d';
      c.setAttribute('data-renderer', st.activeRenderer);
    }

    function drawGL(nowSec) {
      var gl = st.gl, prog = st.prog, c = st.canvas;
      if (!gl || !prog || !c) return;
      var dpr = Math.min(root.devicePixelRatio || 1, 1.5);
      var w = Math.max(320, Math.floor((c.clientWidth || root.innerWidth) * dpr));
      var h = Math.max(200, Math.floor((c.clientHeight || root.innerHeight) * dpr));
      if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
      gl.viewport(0, 0, w, h);
      gl.useProgram(prog);
      var loc = gl.getAttribLocation(prog, 'a_pos');
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

      var tok = StudioHud.Core.tokensFor(st.look);
      gl.uniform2f(gl.getUniformLocation(prog, 'u_res'), w, h);
      gl.uniform1f(gl.getUniformLocation(prog, 'u_time'), nowSec);
      gl.uniform1f(gl.getUniformLocation(prog, 'u_calm'), st.reducedMotion ? 1.0 : 0.0);
      gl.uniform1i(gl.getUniformLocation(prog, 'u_mode'), st.look === 'kinetic-prism' ? 1 : 0);
      gl.uniform2f(gl.getUniformLocation(prog, 'u_focus'), st.focus[0], st.focus[1]);
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_bg'), StudioHud.Core.hexToRgb01(tok['f-bg']));
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_accent'), StudioHud.Core.hexToRgb01(tok['f-accent']));
      gl.uniform3fv(gl.getUniformLocation(prog, 'u_accent2'), StudioHud.Core.hexToRgb01(tok['f-accent2']));
      gl.uniform1fv(gl.getUniformLocation(prog, 'u_series[0]'), st.series);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }

    function loop(ts) {
      if (st.gl) {
        drawGL(ts * 0.001);
        if (!st.reducedMotion) st.raf = root.requestAnimationFrame(loop);
      }
    }

    function update(opts) {
      if (opts) {
        if ('look' in opts) st.look = opts.look;
        if ('reducedMotion' in opts) st.reducedMotion = !!opts.reducedMotion;
        if ('forceFallback' in opts) st.forceFallback = !!opts.forceFallback;
        if (opts.focus) st.focus = opts.focus;
        if (opts.series) {
          var arr = new Float32Array(32);
          var src = opts.series;
          var max = Math.max.apply(null, src.concat([1]));
          for (var i = 0; i < 32; i++) {
            var si = src.length ? Math.min(src.length - 1, Math.floor((i / 32) * src.length)) : 0;
            arr[i] = src.length ? (src[si] / max) : 0.25;
          }
          st.series = arr;
        }
      }
      if (st.raf) { root.cancelAnimationFrame(st.raf); st.raf = 0; }
      var lk = StudioHud.Core.lookById(st.look) || {};
      var wantWebGL = lk.renderer === 'webgl2' && !st.forceFallback && supportsWebGL2();
      resetCanvas(wantWebGL);
      if (st.gl) {
        drawGL(0.4);
        if (!st.reducedMotion) st.raf = root.requestAnimationFrame(loop);
      } else {
        drawBackdrop2D(st.canvas, st);
      }
      return st.activeRenderer;
    }

    root.addEventListener('resize', function () {
      if (st.gl) drawGL(0.4);
      else if (st.canvas) drawBackdrop2D(st.canvas, st);
    });

    return {
      update: update,
      setFocus: function (u, v) {
        st.focus = [u, v];
        if (st.gl && st.reducedMotion) drawGL(0.4);
        else if (!st.gl && st.canvas && st.look === 'orbital-holodeck') drawBackdrop2D(st.canvas, st);
      },
      getRenderer: function () { return st.activeRenderer; }
    };
  }

  StudioHud.WebGL = {
    supportsWebGL2: supportsWebGL2,
    createBackdrop: createBackdrop,
    renderGaugeCanvas: renderGaugeCanvas
  };
})(window);
