/* Claude's GPU layer for the kit: WebGL2 instanced soft points with fading trails (ping-pong framebuffers).
   VK.gpu(kit) -> null when WebGL2 is missing (pieces fall back to canvas 2D), else {draw(points, n, opts), clear()}.
   points: Float32Array of [x, y, size, r, g, b, a] per point, in CSS pixels. */
(function(){
'use strict';
const VS = `#version 300 es
layout(location=0) in vec2 corner; layout(location=1) in vec3 pos; layout(location=2) in vec4 col;
uniform vec2 view; out vec2 uv; out vec4 c;
void main(){ uv = corner; c = col; vec2 p = pos.xy + corner * pos.z; gl_Position = vec4(p / view * 2.0 - 1.0, 0, 1); gl_Position.y *= -1.0; }`;
const FS = `#version 300 es
precision mediump float; in vec2 uv; in vec4 c; uniform float glow; out vec4 o;
void main(){ float d = length(uv); if (d > 1.0) discard; float core = smoothstep(1.0, 0.55, d); float halo = exp(-d * d * 3.0) * glow;
  float a = c.a * max(core, halo); o = vec4(c.rgb * a, a); }`;
const QV = `#version 300 es
layout(location=0) in vec2 corner; out vec2 uv; void main(){ uv = corner * .5 + .5; gl_Position = vec4(corner, 0, 1); }`;
const QF = `#version 300 es
precision mediump float; in vec2 uv; uniform sampler2D tex; uniform float fade; out vec4 o; void main(){ o = texture(tex, uv) * fade; }`;
function prog(gl, v, f){ const p = gl.createProgram(); [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(([t, s]) => { const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh)); gl.attachShader(p, sh); }); gl.linkProgram(p); return p; }
VK.gpu = function(kit){
  const cv = document.createElement('canvas'); cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2';
  const gl = cv.getContext('webgl2', {premultipliedAlpha: true, alpha: true, antialias: false});
  if (!gl) return null;
  kit.stage.insertBefore(cv, kit.legend);
  let P, Q;
  try { P = prog(gl, VS, FS); Q = prog(gl, QV, QF); } catch (e) { cv.remove(); return null; }
  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const inst = gl.createBuffer();
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 0); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 28, 12); gl.vertexAttribDivisor(2, 1);
  const qvao = gl.createVertexArray(); gl.bindVertexArray(qvao); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(null);
  let fb = [], w = 0, h = 0, cur = 0;
  function target(i){ return fb[i]; }
  function resize(){ const d = devicePixelRatio || 1, W = Math.round(kit.W * d), H = Math.round(kit.H * d); if (W === w && H === h) return; w = W; h = H; cv.width = w; cv.height = h;
    fb.forEach(f => { gl.deleteTexture(f.t); gl.deleteFramebuffer(f.f); }); fb = [0, 1].map(() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); return {t, f}; }); }
  const api = {canvas: cv, gl,
    /* fade: 0 = no trails, 0.85-0.95 = comet trails; glow: halo strength; additive: light-on-dark bloom */
    draw(points, n, o = {}){ resize(); const fade = o.fade || 0, glow = o.glow || 0, add = !!o.additive;
      gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferData(gl.ARRAY_BUFFER, points.subarray(0, n * 7), gl.DYNAMIC_DRAW);
      const src = fb[cur], dst = fb[1 - cur]; gl.viewport(0, 0, w, h);
      // 1) previous frame, faded, into dst
      gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND);
      if (fade > 0) { gl.useProgram(Q); gl.blendFunc(gl.ONE, gl.ZERO); gl.bindVertexArray(qvao); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t);
        gl.uniform1i(gl.getUniformLocation(Q, 'tex'), 0); gl.uniform1f(gl.getUniformLocation(Q, 'fade'), fade); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
      // 2) points on top
      gl.useProgram(P); gl.blendFunc(gl.ONE, add ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(vao);
      const d = devicePixelRatio || 1; gl.uniform2f(gl.getUniformLocation(P, 'view'), w / d, h / d); gl.uniform1f(gl.getUniformLocation(P, 'glow'), glow);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
      // 3) to screen
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.useProgram(Q); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.bindVertexArray(qvao); gl.bindTexture(gl.TEXTURE_2D, dst.t); gl.uniform1f(gl.getUniformLocation(Q, 'fade'), 1); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      cur = 1 - cur; },
    clear(){ resize(); fb.forEach(f => { gl.bindFramebuffer(gl.FRAMEBUFFER, f.f); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.clear(gl.COLOR_BUFFER_BIT); },
    hide(on){ cv.style.display = on ? 'none' : ''; }};
  return api;
};
VK.rgb = hex => { hex = hex.trim(); if (hex.startsWith('#')) { const n = parseInt(hex.length === 4 ? hex.slice(1).split('').map(c => c + c).join('') : hex.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; }
  const m = hex.match(/\d+(\.\d+)?/g) || [0, 0, 0]; return [m[0] / 255, m[1] / 255, m[2] / 255]; };
VK.dark = () => { const c = VK.rgb(VK.css('--s1')); return c[0] + c[1] + c[2] < 1.2; };
})();
