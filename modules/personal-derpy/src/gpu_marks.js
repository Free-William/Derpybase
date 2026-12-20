// PR 684 Shared WebGL2 Analytical Mark Compositor for Personal Derpy
// Single WebGL2 context lights bars, bubbles, lines, and flow ribbons using rows/effects.csv,
// copies crisp results to 2D overlays, cuts out labels (G08), and falls back cleanly to plain SVG.
(function () {
  let sharedCanvas = null;
  let gl = null;
  let prog = null;
  let vbo = null;
  let rendererName = "none";

  const VS = `#version 300 es
  in vec2 a_pos;
  out vec2 v_uv;
  void main() {
    v_uv = a_pos * 0.5 + 0.5;
    gl_Position = vec4(a_pos, 0.0, 1.0);
  }`;

  // Renders optical bevel + volumetric halo + glass sheen for analytical marks (bars, bubbles, lines, flows)
  const FS = `#version 300 es
  precision highp float;
  in vec2 v_uv;
  out vec4 outColor;
  uniform vec2 u_res;
  uniform int u_count;
  uniform vec4 u_rects[24];    // x, y, w, h in normalized [0..1]
  uniform vec4 u_colors[24];   // r, g, b, kind (0=bar, 1=bubble, 2=flow/line)
  uniform float u_bloom;
  uniform float u_bevel;
  uniform float u_glass;
  uniform float u_dark;
  uniform float u_time;
  uniform int u_hover;

  float sdRoundBox(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
  }

  void main() {
    vec2 px = vec2(v_uv.x, 1.0 - v_uv.y) * u_res;
    vec4 acc = vec4(0.0);

    for (int i = 0; i < 24; i++) {
      if (i >= u_count) break;
      vec4 rc = u_rects[i];
      vec4 cl = u_colors[i];
      vec2 pos = rc.xy * u_res;
      vec2 sz = rc.zw * u_res;
      vec2 center = pos + sz * 0.5;
      float isHover = (i == u_hover) ? 1.0 : 0.0;
      float kind = cl.a;

      float d = 0.0;
      vec2 local = (px - center);
      if (kind > 0.5 && kind < 1.5) {
        // bubble
        float rad = min(sz.x, sz.y) * 0.5 * (1.0 + isHover * 0.09);
        d = length(local) - rad;
      } else {
        // bar or flow band
        vec2 halfSz = sz * 0.5;
        if (isHover > 0.5) halfSz.y *= 1.03;
        d = sdRoundBox(local, halfSz, min(6.0, min(halfSz.x, halfSz.y)));
      }

      // Outer bloom glow (clamped tightly so adjacent marks & labels stay crisp)
      float glowRadius = mix(10.0, 22.0, u_bloom) * (1.0 + isHover * 0.35);
      float halo = exp(-max(d, 0.0) / max(1.0, glowRadius * 0.38)) * u_bloom * (0.48 + isHover * 0.35);

      // Inside mark: subtle bevel rim & upper-left optical glass sheen
      float inside = smoothstep(1.2, -1.2, d);
      vec2 rel = (px - pos) / max(sz, vec2(1.0));
      float topSheen = pow(clamp(1.0 - rel.y, 0.0, 1.0), 2.4) * u_bevel * 0.42;
      float rim = smoothstep(3.5, 0.0, abs(d)) * u_bevel * (0.45 + isHover * 0.4);
      float pulse = (u_dark > 0.5 && u_time > 0.0) ? (0.04 * sin(u_time * 2.8 + float(i) * 0.7)) : 0.0;

      vec3 col = cl.rgb;
      vec3 lit = mix(col, vec3(1.0), clamp(topSheen + pulse, 0.0, 0.55));
      float alphaFill = inside * (u_glass + 0.14 + isHover * 0.12);
      vec3 contrib = col * halo + lit * alphaFill + mix(col, vec3(1.0), 0.55) * rim * 0.55;
      float a = clamp(halo * 0.7 + alphaFill + rim * 0.45, 0.0, 0.92);

      acc.rgb += contrib * (1.0 - acc.a * 0.4);
      acc.a = clamp(acc.a + a * (1.0 - acc.a * 0.35), 0.0, 0.95);
    }

    outColor = acc;
  }`;

  function initSharedGL() {
    if (gl) return true;
    try {
      sharedCanvas = document.createElement("canvas");
      sharedCanvas.width = 640;
      sharedCanvas.height = 320;
      gl = sharedCanvas.getContext("webgl2", { alpha: true, premultipliedAlpha: false, antialias: true });
      if (!gl) return false;
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      rendererName = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : (gl.getParameter(gl.RENDERER) || "WebGL2");

      const compile = (type, src) => {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
          console.warn("gpu_marks shader error:", gl.getShaderInfoLog(s));
          return null;
        }
        return s;
      };
      const vs = compile(gl.VERTEX_SHADER, VS);
      const fs = compile(gl.FRAGMENT_SHADER, FS);
      if (!vs || !fs) { gl = null; return false; }
      prog = gl.createProgram();
      gl.attachShader(prog, vs);
      gl.attachShader(prog, fs);
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
        gl = null;
        return false;
      }
      vbo = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      return true;
    } catch (_) {
      gl = null;
      return false;
    }
  }

  function hexToRgb(hex) {
    const h = (hex || "#56b8ff").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
  }

  function getEffectRow(look, mark) {
    const rows = (window.PERSONAL_DERPY_ROWS && window.PERSONAL_DERPY_ROWS.rows.effects) || [];
    return rows.find((r) => r.look === look && r.mark === mark) || rows[0] || {
      bloom: "0.25", bevel: "0.45", glass_alpha: "0.18",
    };
  }

  // Light a chart overlay canvas from normalized mark rects [{x,y,w,h,color,kind}]
  function paintMarks(targetCanvas, items, opts) {
    if (!targetCanvas) return { engine: "svg-plain" };
    const ctx2d = targetCanvas.getContext("2d");
    const w = targetCanvas.width;
    const h = targetCanvas.height;
    ctx2d.clearRect(0, 0, w, h);

    const noGpu = opts.noGpu || document.body.dataset.noGpu === "true" || document.body.dataset.solid === "true";
    if (noGpu || !initSharedGL()) {
      return { engine: "svg-plain", renderer: "Plain SVG (No-GPU / Solid)" };
    }

    const eff = getEffectRow(opts.look || "atelier", opts.mark || "bar");
    const calm = opts.calm || document.body.dataset.calm === "true";
    const isDark = opts.look === "carnival";

    if (sharedCanvas.width !== w || sharedCanvas.height !== h) {
      sharedCanvas.width = w;
      sharedCanvas.height = h;
    }

    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(prog);

    const loc = gl.getAttribLocation(prog, "a_pos");
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const count = Math.min(24, items.length);
    const rects = new Float32Array(24 * 4);
    const colors = new Float32Array(24 * 4);
    for (let i = 0; i < count; i++) {
      const it = items[i];
      rects[i * 4 + 0] = it.x;
      rects[i * 4 + 1] = it.y;
      rects[i * 4 + 2] = it.w;
      rects[i * 4 + 3] = it.h;
      const rgb = hexToRgb(it.color);
      colors[i * 4 + 0] = rgb[0];
      colors[i * 4 + 1] = rgb[1];
      colors[i * 4 + 2] = rgb[2];
      colors[i * 4 + 3] = it.kind === "bubble" ? 1.0 : it.kind === "flow" ? 2.0 : 0.0;
    }

    gl.uniform2f(gl.getUniformLocation(prog, "u_res"), w, h);
    gl.uniform1i(gl.getUniformLocation(prog, "u_count"), count);
    gl.uniform4fv(gl.getUniformLocation(prog, "u_rects"), rects);
    gl.uniform4fv(gl.getUniformLocation(prog, "u_colors"), colors);
    gl.uniform1f(gl.getUniformLocation(prog, "u_bloom"), calm && isDark ? 0.16 : parseFloat(eff.bloom));
    gl.uniform1f(gl.getUniformLocation(prog, "u_bevel"), parseFloat(eff.bevel));
    gl.uniform1f(gl.getUniformLocation(prog, "u_glass"), parseFloat(eff.glass_alpha));
    gl.uniform1f(gl.getUniformLocation(prog, "u_dark"), isDark ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(prog, "u_time"), calm ? 0.0 : (opts.time || 0));
    gl.uniform1i(gl.getUniformLocation(prog, "u_hover"), typeof opts.hoverIndex === "number" ? opts.hoverIndex : -1);

    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    ctx2d.drawImage(sharedCanvas, 0, 0);

    return { engine: "webgl2-shared", renderer: rendererName, count };
  }

  window.DerpyGpuMarks = {
    paintMarks,
    getRenderer: () => {
      initSharedGL();
      return rendererName;
    },
  };
})();
