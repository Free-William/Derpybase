#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Shared WebGL2 + WebGPU-probed GPU Flex Engine for Gemini's blind-remakes entries.
Driven by entries/gemini/gpu_effects.csv (PR 684 Desk/Arcade rows + PR 696 motion guards).
Provides:
  - Hardware GPU detection & WebGPU adapter probe (exposes window.__GEMINI_GPU__)
  - Shader A: SDF Thermal Pressure / Density / Quarantine Force-Field fragment shader
  - Shader B: 120k-250k Vertex-Shader Trajectory, Spring-Morph & Barrier-Physics Particle Engine
  - Clean automatic + one-click No-GPU Fallback without capping the GPU flex ceiling.
"""

SHARED_GPU_JS = r"""
window.GeminiGPU = (function(){
  'use strict';

  function parseColorRGB(cssColor){
    const s = (cssColor || '').trim();
    if (s.startsWith('#')){
      const h = s.length === 4 ? s[1]+s[1]+s[2]+s[2]+s[3]+s[3] : s.slice(1, 7);
      const n = parseInt(h, 16);
      if (!Number.isNaN(n)) return [((n>>16)&255)/255, ((n>>8)&255)/255, (n&255)/255];
    }
    const m = s.match(/[\d.]+/g);
    if (m && m.length >= 3) return [+m[0]/255, +m[1]/255, +m[2]/255];
    return [0.18, 0.44, 0.88];
  }

  function compileShader(gl, type, src){
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)){
      const log = gl.getShaderInfoLog(sh);
      gl.deleteShader(sh);
      throw new Error('GLSL compile error: ' + log);
    }
    return sh;
  }

  function linkProgram(gl, vsSrc, fsSrc){
    const p = gl.createProgram();
    const vs = compileShader(gl, gl.VERTEX_SHADER, vsSrc);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSrc);
    gl.attachShader(p, vs);
    gl.attachShader(p, fs);
    gl.linkProgram(p);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)){
      const log = gl.getProgramInfoLog(p);
      gl.deleteProgram(p);
      throw new Error('GLSL link error: ' + log);
    }
    return p;
  }

  // Shader A: Full-screen SDF Thermal / Density / Quarantine Force-Field Shader
  const FIELD_VS = `#version 300 es
    precision highp float;
    const vec2 POS[3] = vec2[3](vec2(-1.0,-1.0), vec2(3.0,-1.0), vec2(-1.0,3.0));
    out vec2 vUv;
    void main(){
      vec2 p = POS[gl_VertexID];
      vUv = vec2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5);
      gl_Position = vec4(p, 0.0, 1.0);
    }
  `;

  const FIELD_FS = `#version 300 es
    precision highp float;
    in vec2 vUv;
    out vec4 fragColor;
    uniform float uTime;
    uniform float uCalm;
    uniform float uDark;
    uniform float uBloom;
    uniform float uPulseHz;
    uniform int uCount;
    uniform vec4 uSpots[16];     // x, y (0..1), radius (0..1), intensity (0..1)
    uniform vec3 uColors[16];
    uniform float uBarrierX;     // >0 enables vertical quarantine force-field wall
    uniform float uBarrierShield;// 1.0 = shielded emerald, 0.0 = breached crimson

    void main(){
      vec3 acc = vec3(0.0);
      float field = 0.0;
      float pulse = (uCalm > 0.5 || uPulseHz <= 0.01) ? 1.0 : (0.90 + 0.10 * sin(uTime * uPulseHz * 6.283185));
      for (int i = 0; i < 16; i++){
        if (i >= uCount) break;
        vec4 s = uSpots[i];
        vec2 d = (vUv - s.xy) * vec2(1.45, 1.0);
        float r = max(0.015, s.z);
        float dist = length(d) / r;
        float g = exp(-dist * dist * 2.15) * s.w * pulse;
        // Subtle analytical SDF contour rings
        float ring = smoothstep(0.045, 0.0, abs(dist - 0.85)) * s.w * 0.28;
        acc += uColors[i] * (g + ring);
        field += g + ring * 0.6;
      }

      // Optional Quarantine Force-Field Barrier (Personal Best Lens 3)
      if (uBarrierX > 0.01){
        float dx = abs(vUv.x - uBarrierX);
        float wall = exp(-dx * dx * 2600.0);
        float aura = exp(-dx * dx * 180.0) * 0.35;
        float scan = (uCalm > 0.5) ? 0.85 : (0.72 + 0.28 * sin(vUv.y * 55.0 - uTime * 3.8));
        vec3 bCol = mix(vec3(0.92, 0.22, 0.24), vec3(0.08, 0.78, 0.66), uBarrierShield);
        float bStr = (wall * 0.95 + aura) * scan;
        acc += bCol * bStr;
        field += bStr * 0.85;
      }

      float alpha = clamp(field * (uDark > 0.5 ? (0.34 + uBloom * 0.32) : (0.18 + uBloom * 0.16)), 0.0, 0.68);
      vec3 col = field > 0.0001 ? (acc / max(field, 0.22)) : vec3(0.0);
      fragColor = vec4(col, alpha);
    }
  `;

  // Shader B: 120k-250k Vertex-Shader Particle Engine (Bezier Flow / Morph Galaxy / Quarantine Physics)
  const PARTICLE_VS = `#version 300 es
    precision highp float;
    layout(location=0) in vec4 aP01;   // start.xy, ctrl1.xy (or morphEnd.xy in mode 1)
    layout(location=1) in vec4 aP23;   // ctrl2.xy, end.xy   (or orbitCenter/radius in mode 1)
    layout(location=2) in vec4 aCol;   // r, g, b, alphaWeight
    layout(location=3) in vec4 aMeta;  // phase, speed, sizePx, kind (0=normal, 1=return/buster, 2=highlight)

    uniform float uTime;
    uniform float uMorph;      // 0..1 smooth spring morph for mode 1
    uniform float uMode;       // 0=Bezier flow, 1=Spring-morph galaxy/cohort, 2=Quarantine barrier physics
    uniform float uCalm;
    uniform float uDark;
    uniform float uBloom;
    uniform float uTrailSpeed;
    uniform float uPointScale;
    uniform float uDpr;
    uniform float uShield;     // 1.0=quarantined, 0.0=breached (mode 2)
    uniform float uBarrierX;
    uniform vec2 uViewport;

    out vec4 vCol;
    out float vKind;
    out float vGlow;

    vec2 cubicBezier(vec2 p0, vec2 p1, vec2 p2, vec2 p3, float t){
      float u = 1.0 - t;
      return u*u*u*p0 + 3.0*u*u*t*p1 + 3.0*u*t*t*p2 + t*t*t*p3;
    }

    void main(){
      float spd = (uCalm > 0.5) ? 0.0 : max(0.08, uTrailSpeed);
      vec2 pos;
      float alpha = aCol.a;
      float sz = aMeta.z * uPointScale * uDpr;

      if (uMode < 0.5){
        // Mode 0: Cubic Bezier Trajectory Advection (V01 120k clinical stream + PB Cascade)
        float t = fract(aMeta.x + uTime * aMeta.y * spd);
        vec2 p0 = aP01.xy, p1 = aP01.zw, p2 = aP23.xy, p3 = aP23.zw;
        pos = cubicBezier(p0, p1, p2, p3, t);
        // Subtle laminar ribbon thickness spread
        float spread = sin(aMeta.x * 437.3 + t * 6.2831) * 0.008 * (1.0 - abs(t - 0.5) * 1.4);
        pos.y += spread;
        // Fade gently at entry/exit ends
        alpha *= smoothstep(0.0, 0.08, t) * smoothstep(1.0, 0.90, t);
      } else if (uMode < 1.5){
        // Mode 1: Smooth Spring-Morph Population Galaxy / Cohort Member Field (V03 200k, V06 120k, PB Claims 250k)
        float m = uMorph * uMorph * (3.0 - 2.0 * uMorph);
        vec2 base = mix(aP01.xy, aP01.zw, m);
        float ang = aMeta.x * 6.283185 + uTime * aMeta.y * spd * 0.9;
        vec2 off = vec2(cos(ang), sin(ang)) * aP23.xy;
        pos = base + off;
      } else {
        // Mode 2: P50 Quarantine Barrier Physics (Personal Best Lens 3, 250k marks)
        float t = fract(aMeta.x + uTime * aMeta.y * spd * 1.15);
        vec2 p0 = aP01.xy, p3 = aP23.zw;
        if (aMeta.w > 0.5 && uShield > 0.5){
          // Algorithm buster particle approaches barrier, deflects into Quarantine chamber!
          float bx = uBarrierX - 0.015;
          if (t < 0.58){
            float u = t / 0.58;
            pos = mix(p0, vec2(bx, mix(p0.y, aP01.w, 0.5)), u);
          } else {
            float u = (t - 0.58) / 0.42;
            vec2 bounceStart = vec2(bx, mix(p0.y, aP01.w, 0.5));
            vec2 trap = vec2(bx - 0.14 - u * 0.09, clamp(aP01.w + sin(u * 4.5 + aMeta.x * 18.0) * 0.07, 0.08, 0.92));
            pos = mix(bounceStart, trap, u * u);
          }
          sz *= 1.35;
        } else {
          // Clean claim (or unshielded buster breaching the barrier!)
          vec2 c1 = aP01.zw, c2 = aP23.xy;
          pos = cubicBezier(p0, c1, c2, p3, t);
          if (aMeta.w > 0.5 && uShield < 0.5) {
            // Breaching buster expands with turbulent shockwave past barrier
            if (pos.x > uBarrierX) {
              pos.y += sin(pos.x * 26.0 + aMeta.x * 20.0 + uTime * 4.0) * 0.035;
              sz *= 1.65;
            }
          }
        }
        alpha *= smoothstep(0.0, 0.05, t) * smoothstep(1.0, 0.93, t);
      }

      vec2 clip = vec2(pos.x * 2.0 - 1.0, 1.0 - pos.y * 2.0);
      gl_Position = vec4(clip, 0.0, 1.0);
      gl_PointSize = clamp(sz, 1.25 * uDpr, 18.0 * uDpr);
      vCol = vec4(aCol.rgb, alpha);
      vKind = aMeta.w;
      vGlow = uBloom;
    }
  `;

  const PARTICLE_FS = `#version 300 es
    precision highp float;
    in vec4 vCol;
    in float vKind;
    in float vGlow;
    uniform float uDark;
    uniform float uBevel;
    out vec4 fragColor;

    void main(){
      vec2 p = gl_PointCoord * 2.0 - 1.0;
      float r2 = dot(p, p);
      if (r2 > 1.0) discard;
      float r = sqrt(r2);
      // PR 684 optical bevel specular core + smooth radial halo
      float core = smoothstep(0.62, 0.08, r);
      float halo = exp(-r2 * (3.2 - vGlow * 1.4));
      float spec = exp(-dot(p + vec2(0.28, 0.28), p + vec2(0.28, 0.28)) * 9.0) * uBevel * 0.55;
      vec3 rgb = vCol.rgb + vec3(spec);
      if (vKind > 1.5) rgb = mix(rgb, vec3(1.0, 0.95, 0.80), 0.25 * core);
      float a = vCol.a * mix(core * 0.85, halo, 0.45 + vGlow * 0.4);
      if (uDark < 0.5) {
        // Light mode: crisp optical pigment (never muddy white)
        rgb = mix(vCol.rgb * 0.86, vec3(1.0), spec * 0.25);
        a = min(0.86, a * 1.25);
      } else if (vGlow > 0.45) {
        // Arcade additive mode: prevent white blowout when tens of thousands of marks stack
        a *= 0.28;
      }
      fragColor = vec4(rgb, a);
    }
  `;

  function createEngine(canvas, opts){
    opts = opts || {};
    const pieceId = opts.pieceId || 'piece';
    const effects = opts.gpuEffects || {
      desk: { mark_budget: 120000, bloom: 0.12, bevel: 0.34, glass_alpha: 0.16, pulse_hz: 0.0, trail_speed: 0.20, point_scale: 1.0, treatment: 'drafting_point' },
      arcade: { mark_budget: 120000, bloom: 0.66, bevel: 0.72, glass_alpha: 0.28, pulse_hz: 0.42, trail_speed: 0.48, point_scale: 1.18, treatment: 'neon_starfield' }
    };

    const telemetry = {
      pieceId,
      active: false,
      fallback: false,
      backend: 'Canvas2D-Fallback',
      webgpuAvailable: false,
      webgpuAdapter: 'none',
      renderer: 'unavailable',
      vendor: 'unavailable',
      software_gl: false,
      markCount: 0,
      look: 'desk',
      treatment: effects.desk.treatment || 'drafting_point',
      shaderCompiled: false,
      framesRendered: 0,
      lastDrawMs: 0,
      fps: 0,
    };
    window.__GEMINI_GPU__ = telemetry;

    // Async WebGPU capability probe (reports real Radeon / GPU adapter when available)
    if (typeof navigator !== 'undefined' && navigator.gpu && navigator.gpu.requestAdapter){
      navigator.gpu.requestAdapter().then(adapter => {
        if (!adapter) return;
        telemetry.webgpuAvailable = true;
        const info = adapter.info || {};
        telemetry.webgpuAdapter = [info.vendor, info.architecture, info.description || info.device].filter(Boolean).join(' · ') || 'WebGPU Hardware Adapter';
        if (opts.onTelemetryUpdate) opts.onTelemetryUpdate(telemetry);
      }).catch(() => {});
    }

    let gl = null;
    try {
      gl = canvas.getContext('webgl2', { alpha: true, antialias: false, depth: false, premultipliedAlpha: true, powerPreference: 'high-performance' });
    } catch(e){ gl = null; }

    if (!gl){
      telemetry.fallback = true;
      telemetry.active = false;
      return {
        ok: false, telemetry,
        setLook(){}, setEnabled(){}, resize(){}, uploadParticles(){}, setHotspots(){}, setBarrier(){}, render(){}
      };
    }

    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    telemetry.renderer = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : String(gl.getParameter(gl.RENDERER));
    telemetry.vendor = dbg ? String(gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL)) : String(gl.getParameter(gl.VENDOR));
    telemetry.software_gl = /swiftshader|llvmpipe|microsoft basic render|software/i.test(telemetry.renderer);
    telemetry.backend = 'WebGL2';

    let fieldProg = null, partProg = null;
    try {
      fieldProg = linkProgram(gl, FIELD_VS, FIELD_FS);
      partProg = linkProgram(gl, PARTICLE_VS, PARTICLE_FS);
      telemetry.shaderCompiled = true;
      telemetry.active = true;
    } catch(err){
      console.error('GeminiGPU shader init failed:', err);
      telemetry.fallback = true;
      telemetry.active = false;
      return {
        ok: false, telemetry,
        setLook(){}, setEnabled(){}, resize(){}, uploadParticles(){}, setHotspots(){}, setBarrier(){}, render(){}
      };
    }

    // Create VAO & 4 VBOs for up to 250k+ particles
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const bufs = [0,1,2,3].map(loc => {
      const b = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 4, gl.FLOAT, false, 0, 0);
      return b;
    });
    gl.bindVertexArray(null);

    const fLoc = {
      uTime: gl.getUniformLocation(fieldProg, 'uTime'),
      uCalm: gl.getUniformLocation(fieldProg, 'uCalm'),
      uDark: gl.getUniformLocation(fieldProg, 'uDark'),
      uBloom: gl.getUniformLocation(fieldProg, 'uBloom'),
      uPulseHz: gl.getUniformLocation(fieldProg, 'uPulseHz'),
      uCount: gl.getUniformLocation(fieldProg, 'uCount'),
      uSpots: gl.getUniformLocation(fieldProg, 'uSpots[0]'),
      uColors: gl.getUniformLocation(fieldProg, 'uColors[0]'),
      uBarrierX: gl.getUniformLocation(fieldProg, 'uBarrierX'),
      uBarrierShield: gl.getUniformLocation(fieldProg, 'uBarrierShield'),
    };
    const pLoc = {
      uTime: gl.getUniformLocation(partProg, 'uTime'),
      uMorph: gl.getUniformLocation(partProg, 'uMorph'),
      uMode: gl.getUniformLocation(partProg, 'uMode'),
      uCalm: gl.getUniformLocation(partProg, 'uCalm'),
      uDark: gl.getUniformLocation(partProg, 'uDark'),
      uBloom: gl.getUniformLocation(partProg, 'uBloom'),
      uBevel: gl.getUniformLocation(partProg, 'uBevel'),
      uTrailSpeed: gl.getUniformLocation(partProg, 'uTrailSpeed'),
      uPointScale: gl.getUniformLocation(partProg, 'uPointScale'),
      uDpr: gl.getUniformLocation(partProg, 'uDpr'),
      uShield: gl.getUniformLocation(partProg, 'uShield'),
      uBarrierX: gl.getUniformLocation(partProg, 'uBarrierX'),
      uViewport: gl.getUniformLocation(partProg, 'uViewport'),
    };

    const st = {
      enabled: true,
      look: 'desk',
      mode: 0,
      count: 0,
      spotsData: new Float32Array(16 * 4),
      spotCols: new Float32Array(16 * 3),
      spotCount: 0,
      barrierX: 0.0,
      barrierShield: 1.0,
      morphStart: 0,
      morphDur: 550,
      dpr: Math.min(2, window.devicePixelRatio || 1),
      w: 800, h: 400,
      lastFrameTs: performance.now(),
    };

    function resize(w, h){
      st.dpr = Math.min(2, window.devicePixelRatio || 1);
      st.w = Math.max(64, Math.floor(w));
      st.h = Math.max(64, Math.floor(h));
      const pw = Math.floor(st.w * st.dpr), ph = Math.floor(st.h * st.dpr);
      if (canvas.width !== pw || canvas.height !== ph){
        canvas.width = pw;
        canvas.height = ph;
        canvas.style.width = st.w + 'px';
        canvas.style.height = st.h + 'px';
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
    }

    function setEnabled(on){
      st.enabled = !!on;
      telemetry.active = st.enabled && telemetry.shaderCompiled;
      telemetry.fallback = !telemetry.active;
      canvas.style.display = telemetry.active ? 'block' : 'none';
      if (!telemetry.active) {
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
      }
      if (opts.onTelemetryUpdate) opts.onTelemetryUpdate(telemetry);
    }

    function setLook(look){
      st.look = (look === 'arcade' && effects.arcade) ? 'arcade' : 'desk';
      const row = effects[st.look] || effects.desk;
      telemetry.look = st.look;
      telemetry.treatment = row.treatment || st.look;
      if (opts.onTelemetryUpdate) opts.onTelemetryUpdate(telemetry);
    }

    function uploadParticles(p01, p23, col, meta, count, mode, animateMorph){
      st.count = count;
      st.mode = mode || 0;
      telemetry.markCount = count;
      const arrays = [p01, p23, col, meta];
      for (let i = 0; i < 4; i++){
        gl.bindBuffer(gl.ARRAY_BUFFER, bufs[i]);
        gl.bufferData(gl.ARRAY_BUFFER, arrays[i], gl.DYNAMIC_DRAW);
      }
      st.morphStart = animateMorph ? performance.now() : 0;
      if (opts.onTelemetryUpdate) opts.onTelemetryUpdate(telemetry);
    }

    function setHotspots(spots){
      st.spotCount = Math.min(16, (spots || []).length);
      for (let i = 0; i < st.spotCount; i++){
        const s = spots[i];
        st.spotsData[i*4+0] = s.x;
        st.spotsData[i*4+1] = s.y;
        st.spotsData[i*4+2] = s.r || 0.14;
        st.spotsData[i*4+3] = s.w != null ? s.w : 0.7;
        const rgb = Array.isArray(s.rgb) ? s.rgb : parseColorRGB(s.color);
        st.spotCols[i*3+0] = rgb[0];
        st.spotCols[i*3+1] = rgb[1];
        st.spotCols[i*3+2] = rgb[2];
      }
    }

    function setBarrier(xNorm, shielded){
      st.barrierX = xNorm || 0.0;
      st.barrierShield = shielded ? 1.0 : 0.0;
    }

    function render(nowMs, isDark, isCalm){
      if (!st.enabled || !telemetry.shaderCompiled) return;
      const t0 = performance.now();
      const row = effects[st.look] || effects.desk;
      const tSec = nowMs * 0.001;
      const darkF = isDark ? 1.0 : 0.0;
      const calmF = isCalm ? 1.0 : 0.0;
      const morph = (st.morphStart > 0 && !isCalm) ? Math.min(1.0, (nowMs - st.morphStart) / st.morphDur) : 1.0;

      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND);

      // Pass 1: SDF Thermal / Density / Quarantine Force-Field
      if (st.spotCount > 0 || st.barrierX > 0.01){
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(fieldProg);
        gl.uniform1f(fLoc.uTime, tSec);
        gl.uniform1f(fLoc.uCalm, calmF);
        gl.uniform1f(fLoc.uDark, darkF);
        gl.uniform1f(fLoc.uBloom, Number(row.bloom || 0.14));
        gl.uniform1f(fLoc.uPulseHz, Number(row.pulse_hz || 0.0));
        gl.uniform1i(fLoc.uCount, st.spotCount);
        gl.uniform4fv(fLoc.uSpots, st.spotsData);
        gl.uniform3fv(fLoc.uColors, st.spotCols);
        gl.uniform1f(fLoc.uBarrierX, st.barrierX);
        gl.uniform1f(fLoc.uBarrierShield, st.barrierShield);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }

      // Pass 2: 120k-250k Vertex-Shader Particles
      if (st.count > 0){
        if (isDark && st.look === 'arcade'){
          gl.blendFunc(gl.SRC_ALPHA, gl.ONE); // Luminous additive neon light table
        } else {
          gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); // Crisp optical pigment
        }
        gl.useProgram(partProg);
        gl.uniform1f(pLoc.uTime, tSec);
        gl.uniform1f(pLoc.uMorph, morph);
        gl.uniform1f(pLoc.uMode, st.mode);
        gl.uniform1f(pLoc.uCalm, calmF);
        gl.uniform1f(pLoc.uDark, darkF);
        gl.uniform1f(pLoc.uBloom, Number(row.bloom || 0.14));
        gl.uniform1f(pLoc.uBevel, Number(row.bevel || 0.34));
        gl.uniform1f(pLoc.uTrailSpeed, Number(row.trail_speed || 0.22));
        gl.uniform1f(pLoc.uPointScale, Number(row.point_scale || 1.0));
        gl.uniform1f(pLoc.uDpr, st.dpr);
        gl.uniform1f(pLoc.uShield, st.barrierShield);
        gl.uniform1f(pLoc.uBarrierX, st.barrierX);
        gl.uniform2f(pLoc.uViewport, st.w, st.h);
        gl.bindVertexArray(vao);
        gl.drawArrays(gl.POINTS, 0, st.count);
        gl.bindVertexArray(null);
      }

      const dtDraw = performance.now() - t0;
      const dtFrame = Math.max(1, nowMs - st.lastFrameTs);
      st.lastFrameTs = nowMs;
      telemetry.framesRendered++;
      telemetry.lastDrawMs = Number(dtDraw.toFixed(2));
      telemetry.fps = Math.round(telemetry.fps ? telemetry.fps * 0.85 + (1000 / dtFrame) * 0.15 : (1000 / dtFrame));
    }

    return { ok: true, gl, telemetry, setLook, setEnabled, resize, uploadParticles, setHotspots, setBarrier, render };
  }

  function wireHeaderControls(shell, gpuOptId, arcadeOptId, engine){
    const btnGpu = document.getElementById('btnGpuToggle');
    const btnLook = document.getElementById('btnShaderLook');
    let syncing = false;
    const sync = () => {
      if (syncing) return;
      syncing = true;
      try {
        const on = !!shell.state.opts[gpuOptId] && engine.ok;
        const arc = !!shell.state.opts[arcadeOptId];
        engine.setEnabled(on);
        engine.setLook(arc ? 'arcade' : 'desk');
        if (btnGpu){
          const kLabel = engine.telemetry.markCount >= 1000 ? Math.round(engine.telemetry.markCount/1000) + 'k' : String(engine.telemetry.markCount);
          const tag = on ? `GPU · ${kLabel} · ${engine.telemetry.webgpuAvailable ? 'WebGPU+GL2' : 'WebGL2'}` : 'No-GPU Simple';
          btnGpu.textContent = tag;
          btnGpu.classList.toggle('active', on);
          btnGpu.title = on
            ? `Hardware GPU active (${engine.telemetry.renderer}; WebGPU: ${engine.telemetry.webgpuAdapter}). Click to test No-GPU fallback.`
            : 'Simplified No-GPU Fallback active. Click to restore full GPU shader flex.';
        }
        if (btnLook){
          btnLook.textContent = arc ? 'Arcade Neon' : 'Desk Glass';
          btnLook.classList.toggle('active', arc);
          btnLook.style.display = on ? '' : 'none';
        }
      } finally {
        syncing = false;
      }
    };
    if (btnGpu) btnGpu.addEventListener('click', () => {
      if (!engine.ok) return;
      shell.setOpt(gpuOptId, !shell.state.opts[gpuOptId]);
      sync();
    });
    if (btnLook) btnLook.addEventListener('click', () => {
      shell.setOpt(arcadeOptId, !shell.state.opts[arcadeOptId]);
      sync();
    });
    return sync;
  }

  return { createEngine, parseColorRGB, wireHeaderControls };
})();
"""
