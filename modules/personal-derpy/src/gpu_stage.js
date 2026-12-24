// GPU-First Brain Carnival Stage (WebGPU + WebGL2 + Canvas2D Simplified Safety Net)
// Flexes real video cards with up to 3,600+ GPU telemetry flow particles, volumetric SDF optical lens nodes,
// concentric Growth Rings (Stage 1..4 + Custom Wings), click shockwaves, and PR 684 spring physics.
// Sleeps completely under Calm / prefers-reduced-motion (G03/G04) and keeps labels razor-sharp outside bloom (G08).
(function () {
  function hexToRgb(hex) {
    const h = (hex || "#56b8ff").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
  }

  // ---- WebGPU WGSL Shaders ----
  const WGSL_BG_NODES = `
  struct Uniforms {
    res: vec2<f32>,
    time: f32,
    isDark: f32,
    stage: f32,
    calm: f32,
    waveTime: f32,
    nodeCount: f32,
    waveOrigin: vec2<f32>,
    hoverIdx: f32,
    selIdx: f32,
  };
  struct NodeData {
    posRad: vec4<f32>,   // x, y (px), radius (px), ring
    colorState: vec4<f32>, // r, g, b, emphasis (0.3..1.35)
  };
  @group(0) @binding(0) var<uniform> u: Uniforms;
  @group(0) @binding(1) var<storage, read> nodes: array<NodeData>;

  struct VSOut {
    @builtin(position) pos: vec4<f32>,
    @location(0) uv: vec2<f32>,
  };

  @vertex fn vsMain(@builtin(vertex_index) vid: u32) -> VSOut {
    var pts = array<vec2<f32>, 6>(
      vec2<f32>(-1.0, -1.0), vec2<f32>(1.0, -1.0), vec2<f32>(-1.0, 1.0),
      vec2<f32>(-1.0, 1.0),  vec2<f32>(1.0, -1.0), vec2<f32>(1.0, 1.0)
    );
    var out: VSOut;
    out.pos = vec4<f32>(pts[vid], 0.0, 1.0);
    out.uv = pts[vid] * 0.5 + 0.5;
    return out;
  }

  fn hash21(p: vec2<f32>) -> f32 {
    var p3 = fract(vec3<f32>(p.x, p.y, p.x) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
  }

  @fragment fn fsMain(in: VSOut) -> @location(0) vec4<f32> {
    let px = vec2<f32>(in.uv.x, 1.0 - in.uv.y) * u.res;
    // Keep ring center aligned with node 0 (You)
    let cPos = select(u.res * 0.5, nodes[0].posRad.xy, u.nodeCount > 0.5);
    let minDim = min(u.res.x, u.res.y);
    let distC = length(px - cPos);

    // Base surface: Atelier daylight architectural vellum vs Carnival midnight observatory
    var col = select(
      mix(vec3<f32>(0.972, 0.960, 0.935), vec3<f32>(0.925, 0.905, 0.865), clamp(distC / (minDim * 0.95), 0.0, 1.0)),
      mix(vec3<f32>(0.055, 0.082, 0.155), vec3<f32>(0.028, 0.042, 0.082), clamp(distC / (minDim * 0.85), 0.0, 1.0)),
      u.isDark > 0.5
    );

    // Subtle background texture: drafting grid (Atelier) or soft starfield nebula (Carnival)
    if (u.isDark < 0.5) {
      let g = abs(fract(px / 36.0 - 0.5) - 0.5) * 36.0;
      let line = 1.0 - smoothstep(0.0, 1.15, min(g.x, g.y));
      col = mix(col, vec3<f32>(0.83, 0.80, 0.74), line * 0.34);
    } else {
      // Gentle observatory nebula wash
      let ang = atan2(px.y - cPos.y, px.x - cPos.x);
      let neb = 0.5 + 0.5 * sin(ang * 2.0 + distC * 0.008 - u.time * 0.15);
      col += vec3<f32>(0.025, 0.055, 0.12) * neb * exp(-distC / (minDim * 0.55));
      let cell = floor(px / 28.0);
      let star = step(0.986, hash21(cell));
      let starD = length(fract(px / 28.0) - 0.5);
      let twinkle = select(0.75, 0.55 + 0.45 * sin(u.time * 1.9 + hash21(cell + 7.0) * 6.28), u.calm < 0.5);
      col += vec3<f32>(0.55, 0.72, 1.0) * star * smoothstep(0.18, 0.0, starD) * twinkle * 0.48;
    }

    // Concentric Growth Stage Rings (centered on You, scaled to ring 1..4 radii)
    let rScale = min(cPos.x * 2.0, u.res.y * 0.88);
    let ringFracs = array<f32, 4>(0.165, 0.275, 0.375, 0.445);
    for (var r: i32 = 0; r < 4; r = r + 1) {
      let rr = ringFracs[r] * rScale;
      let dRing = abs(distC - rr);
      let unlocked = f32(r + 1) <= u.stage;
      let ringW = select(1.1, 1.8, unlocked);
      let ringMask = smoothstep(ringW, 0.0, dRing);
      if (u.isDark < 0.5) {
        let rc = select(vec3<f32>(0.82, 0.79, 0.73), vec3<f32>(0.24, 0.44, 0.78), unlocked);
        col = mix(col, rc, ringMask * select(0.28, 0.46, unlocked));
      } else {
        let rc = select(vec3<f32>(0.16, 0.22, 0.35), vec3<f32>(0.28, 0.74, 1.0), unlocked);
        let aura = exp(-dRing / 9.0) * select(0.03, 0.14, unlocked);
        col += rc * (ringMask * select(0.24, 0.52, unlocked) + aura);
      }
    }

    // Origin shockwave on click (wave_from_origin)
    if (u.waveTime > 0.0 && u.waveTime < 1.0 && u.calm < 0.5) {
      let wRad = u.waveTime * minDim * 0.42;
      let dW = abs(length(px - u.waveOrigin) - wRad);
      let wAlpha = (1.0 - u.waveTime) * smoothstep(10.0, 0.0, dW);
      let wCol = select(vec3<f32>(0.16, 0.36, 0.84), vec3<f32>(0.38, 0.88, 1.0), u.isDark > 0.5);
      col = mix(col, wCol, wAlpha * 0.45);
    }

    // Volumetric Optical Lens Nodes
    let count = i32(u.nodeCount);
    for (var i: i32 = 0; i < 32; i = i + 1) {
      if (i >= count) { break; }
      let nd = nodes[i];
      let nPos = nd.posRad.xy;
      let rad = nd.posRad.z;
      let nCol = nd.colorState.rgb;
      let emp = nd.colorState.a;
      let d = length(px - nPos) - rad;
      let isFocus = (i == i32(u.hoverIdx)) || (i == i32(u.selIdx));

      // Soft ambient drop shadow (Atelier) or volumetric halo (Carnival)
      if (u.isDark < 0.5) {
        let sh = length(px - (nPos + vec2<f32>(0.0, 4.0))) - rad;
        let shA = exp(-max(sh, 0.0) / 8.0) * 0.14 * emp;
        col = mix(col, vec3<f32>(0.10, 0.11, 0.15), shA);
        if (isFocus) {
          let ring = smoothstep(3.2, 0.0, abs(d - 5.0));
          col = mix(col, nCol, ring * 0.85);
        }
      } else {
        let pulse = select(0.0, 0.08 * sin(u.time * 2.8 + f32(i) * 0.9), u.calm < 0.5);
        let haloR = rad * select(1.45, 2.1, isFocus);
        let halo = exp(-max(d, 0.0) / max(4.0, haloR * 0.52)) * (0.48 + pulse) * emp;
        col += nCol * halo;
        if (isFocus) {
          let ring = smoothstep(2.6, 0.0, abs(d - 6.0));
          col += mix(nCol, vec3<f32>(1.0), 0.5) * ring * 0.9;
        }
      }

      // Optical glass sphere body with upper-left specular bevel
      if (d < 2.0) {
        let inside = smoothstep(1.5, -1.2, d);
        let local = (px - nPos) / max(1.0, rad);
        let spec = pow(clamp(1.0 - length(local + vec2<f32>(0.32, 0.34)), 0.0, 1.0), 3.0);
        let rim = smoothstep(0.65, 1.0, length(local));
        let core = mix(nCol * select(0.92, 0.72, u.isDark > 0.5), mix(nCol, vec3<f32>(1.0), 0.65), spec * 0.78 + rim * 0.35);
        col = mix(col, core, inside * clamp(emp, 0.35, 1.0));
      }
    }

    return vec4<f32>(col, 1.0);
  }
  `;

  const WGSL_PARTICLES = `
  struct PUniforms {
    res: vec2<f32>,
    isDark: f32,
    pad: f32,
  };
  struct Particle {
    posSize: vec4<f32>, // x, y (px), size (px), alpha
    color: vec4<f32>,   // r, g, b, 1
  };
  @group(0) @binding(0) var<uniform> u: PUniforms;
  @group(0) @binding(1) var<storage, read> parts: array<Particle>;

  struct VSOut {
    @builtin(position) pos: vec4<f32>,
    @location(0) local: vec2<f32>,
    @location(1) col: vec4<f32>,
  };

  @vertex fn vsMain(@builtin(vertex_index) vid: u32, @builtin(instance_index) iid: u32) -> VSOut {
    var quad = array<vec2<f32>, 6>(
      vec2<f32>(-1.0, -1.0), vec2<f32>(1.0, -1.0), vec2<f32>(-1.0, 1.0),
      vec2<f32>(-1.0, 1.0),  vec2<f32>(1.0, -1.0), vec2<f32>(1.0, 1.0)
    );
    let p = parts[iid];
    let q = quad[vid];
    let px = p.posSize.xy + q * p.posSize.z;
    let ndc = vec2<f32>((px.x / u.res.x) * 2.0 - 1.0, 1.0 - (px.y / u.res.y) * 2.0);
    var out: VSOut;
    out.pos = vec4<f32>(ndc, 0.0, 1.0);
    out.local = q;
    out.col = vec4<f32>(p.color.rgb, p.posSize.w);
    return out;
  }

  @fragment fn fsMain(in: VSOut) -> @location(0) vec4<f32> {
    let r = length(in.local);
    let a = exp(-r * r * 3.8) * in.col.a;
    if (a < 0.01) { discard; }
    return vec4<f32>(in.col.rgb, a);
  }
  `;

  // ---- WebGL2 GLSL 300 es Shaders (Full feature parity with WebGPU!) ----
  const GL_BG_VS = `#version 300 es
  in vec2 a_pos;
  out vec2 v_uv;
  void main() {
    v_uv = a_pos * 0.5 + 0.5;
    gl_Position = vec4(a_pos, 0.0, 1.0);
  }`;

  const GL_BG_FS = `#version 300 es
  precision highp float;
  in vec2 v_uv;
  out vec4 outColor;
  uniform vec2 u_res;
  uniform float u_time;
  uniform float u_isDark;
  uniform float u_stage;
  uniform float u_calm;
  uniform float u_waveTime;
  uniform vec2 u_waveOrigin;
  uniform int u_nodeCount;
  uniform int u_hoverIdx;
  uniform int u_selIdx;
  uniform vec4 u_nodePos[32];
  uniform vec4 u_nodeCol[32];

  float hash21(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
  }

  void main() {
    vec2 px = vec2(v_uv.x, 1.0 - v_uv.y) * u_res;
    vec2 cPos = (u_nodeCount > 0) ? u_nodePos[0].xy : (u_res * 0.5);
    float minDim = min(u_res.x, u_res.y);
    float distC = length(px - cPos);

    vec3 col = (u_isDark < 0.5)
      ? mix(vec3(0.972, 0.960, 0.935), vec3(0.925, 0.905, 0.865), clamp(distC / (minDim * 0.95), 0.0, 1.0))
      : mix(vec3(0.055, 0.082, 0.155), vec3(0.028, 0.042, 0.082), clamp(distC / (minDim * 0.85), 0.0, 1.0));

    if (u_isDark < 0.5) {
      vec2 g = abs(fract(px / 36.0 - 0.5) - 0.5) * 36.0;
      float line = 1.0 - smoothstep(0.0, 1.15, min(g.x, g.y));
      col = mix(col, vec3(0.83, 0.80, 0.74), line * 0.34);
    } else {
      float ang = atan(px.y - cPos.y, px.x - cPos.x);
      float neb = 0.5 + 0.5 * sin(ang * 2.0 + distC * 0.008 - u_time * 0.15);
      col += vec3(0.025, 0.055, 0.12) * neb * exp(-distC / (minDim * 0.55));
      vec2 cell = floor(px / 28.0);
      float star = step(0.986, hash21(cell));
      float starD = length(fract(px / 28.0) - 0.5);
      float twinkle = (u_calm > 0.5) ? 0.75 : (0.55 + 0.45 * sin(u_time * 1.9 + hash21(cell + 7.0) * 6.28));
      col += vec3(0.55, 0.72, 1.0) * star * smoothstep(0.18, 0.0, starD) * twinkle * 0.48;
    }

    float rScale = min(cPos.x * 2.0, u_res.y * 0.88);
    float ringFracs[4] = float[4](0.165, 0.275, 0.375, 0.445);
    for (int r = 0; r < 4; r++) {
      float rr = ringFracs[r] * rScale;
      float dRing = abs(distC - rr);
      bool unlocked = float(r + 1) <= u_stage;
      float ringW = unlocked ? 1.8 : 1.1;
      float ringMask = smoothstep(ringW, 0.0, dRing);
      if (u_isDark < 0.5) {
        vec3 rc = unlocked ? vec3(0.24, 0.44, 0.78) : vec3(0.82, 0.79, 0.73);
        col = mix(col, rc, ringMask * (unlocked ? 0.46 : 0.28));
      } else {
        vec3 rc = unlocked ? vec3(0.28, 0.74, 1.0) : vec3(0.16, 0.22, 0.35);
        float aura = exp(-dRing / 9.0) * (unlocked ? 0.14 : 0.03);
        col += rc * (ringMask * (unlocked ? 0.52 : 0.24) + aura);
      }
    }

    if (u_waveTime > 0.0 && u_waveTime < 1.0 && u_calm < 0.5) {
      float wRad = u_waveTime * minDim * 0.42;
      float dW = abs(length(px - u_waveOrigin) - wRad);
      float wAlpha = (1.0 - u_waveTime) * smoothstep(10.0, 0.0, dW);
      vec3 wCol = (u_isDark > 0.5) ? vec3(0.38, 0.88, 1.0) : vec3(0.16, 0.36, 0.84);
      col = mix(col, wCol, wAlpha * 0.45);
    }

    for (int i = 0; i < 32; i++) {
      if (i >= u_nodeCount) break;
      vec2 nPos = u_nodePos[i].xy;
      float rad = u_nodePos[i].z;
      vec3 nCol = u_nodeCol[i].rgb;
      float emp = u_nodeCol[i].a;
      float d = length(px - nPos) - rad;
      bool isFocus = (i == u_hoverIdx) || (i == u_selIdx);

      if (u_isDark < 0.5) {
        float sh = length(px - (nPos + vec2(0.0, 4.0))) - rad;
        float shA = exp(-max(sh, 0.0) / 8.0) * 0.14 * emp;
        col = mix(col, vec3(0.10, 0.11, 0.15), shA);
        if (isFocus) {
          float ring = smoothstep(3.2, 0.0, abs(d - 5.0));
          col = mix(col, nCol, ring * 0.85);
        }
      } else {
        float pulse = (u_calm > 0.5) ? 0.0 : (0.08 * sin(u_time * 2.8 + float(i) * 0.9));
        float haloR = rad * (isFocus ? 2.1 : 1.45);
        float halo = exp(-max(d, 0.0) / max(4.0, haloR * 0.52)) * (0.48 + pulse) * emp;
        col += nCol * halo;
        if (isFocus) {
          float ring = smoothstep(2.6, 0.0, abs(d - 6.0));
          col += mix(nCol, vec3(1.0), 0.5) * ring * 0.9;
        }
      }

      if (d < 2.0) {
        float inside = smoothstep(1.5, -1.2, d);
        vec2 local = (px - nPos) / max(1.0, rad);
        float spec = pow(clamp(1.0 - length(local + vec2(0.32, 0.34)), 0.0, 1.0), 3.0);
        float rim = smoothstep(0.65, 1.0, length(local));
        vec3 core = mix(nCol * (u_isDark > 0.5 ? 0.72 : 0.92), mix(nCol, vec3(1.0), 0.65), spec * 0.78 + rim * 0.35);
        col = mix(col, core, inside * clamp(emp, 0.35, 1.0));
      }
    }

    outColor = vec4(col, 1.0);
  }`;

  const GL_PART_VS = `#version 300 es
  in vec4 a_posSize;
  in vec4 a_color;
  uniform vec2 u_res;
  out vec4 v_color;
  void main() {
    vec2 ndc = vec2((a_posSize.x / u_res.x) * 2.0 - 1.0, 1.0 - (a_posSize.y / u_res.y) * 2.0);
    gl_Position = vec4(ndc, 0.0, 1.0);
    gl_PointSize = a_posSize.z;
    v_color = vec4(a_color.rgb, a_posSize.w);
  }`;

  const GL_PART_FS = `#version 300 es
  precision highp float;
  in vec4 v_color;
  out vec4 outColor;
  void main() {
    vec2 c = gl_PointCoord * 2.0 - 1.0;
    float r2 = dot(c, c);
    float a = exp(-r2 * 3.6) * v_color.a;
    if (a < 0.01) discard;
    outColor = vec4(v_color.rgb, a);
  }`;

  class BrainCarnivalStage {
    constructor(canvas, labelHost, opts) {
      this.canvas = canvas;
      this.labelHost = labelHost;
      this.onSelect = opts.onSelect || (() => {});
      this.onTelemetry = opts.onTelemetry || (() => {});

      this.backend = "init";
      this.adapterName = "Probing GPU…";
      this.look = "atelier";
      this.stage = 2;
      this.agents = [];
      this.visibleNodes = [];
      this.edges = [];
      this.hoverId = null;
      this.selectedId = "you";
      this.waveTime = 2.0;
      this.waveOrigin = [0, 0];
      this.time = 0;
      this.lastTs = 0;
      this.rafId = 0;
      this.active = true;
      this.frameMs = 0;

      // 3,600 GPU telemetry flow particles!
      this.particleCount = 3600;
      this.particleSeeds = new Float32Array(this.particleCount * 4); // edgeIdx, phase, speed, spread
      for (let i = 0; i < this.particleCount; i++) {
        this.particleSeeds[i * 4 + 0] = i;
        this.particleSeeds[i * 4 + 1] = Math.random();
        this.particleSeeds[i * 4 + 2] = 0.14 + Math.random() * 0.24;
        this.particleSeeds[i * 4 + 3] = (Math.random() - 0.5) * 16.0;
      }
      this.particleBufCPU = new Float32Array(this.particleCount * 8); // posSize(4), color(4)

      // Per-node spring swell state
      this.nodeSprings = new Map();

      // WebGPU handles
      this.gpu = null;
      // WebGL2 handles
      this.gl = null;
      // Canvas2D handle
      this.ctx2d = null;

      this.width = 960;
      this.height = 560;
      this.dpr = Math.min(window.devicePixelRatio || 1, 2);
      this.rightReserve = 340;

      this.bindPointer();
    }

    async init(forceSimple = false) {
      this.stopLoop();
      // Recreate canvas cleanly if switching context types
      if (this.backend !== "init") {
        const fresh = this.canvas.cloneNode(false);
        this.canvas.replaceWith(fresh);
        this.canvas = fresh;
        this.bindPointer();
      }
      this.gpu = null;
      this.gl = null;
      this.ctx2d = null;

      this.resize();

      if (!forceSimple) {
        const okWebGPU = await this.tryWebGPU();
        if (okWebGPU) {
          this.backend = "WebGPU";
          this.reportTelemetry();
          this.renderOnceOrLoop();
          return;
        }
        const okWebGL2 = this.tryWebGL2();
        if (okWebGL2) {
          this.backend = "WebGL2";
          this.reportTelemetry();
          this.renderOnceOrLoop();
          return;
        }
      }

      this.ctx2d = this.canvas.getContext("2d");
      this.backend = forceSimple ? "Canvas2D (No-GPU Mode)" : "Canvas2D (Fallback)";
      this.adapterName = forceSimple ? "Simplified 2D safety net (user toggled)" : "Software 2D Canvas";
      this.reportTelemetry();
      this.renderOnceOrLoop();
    }

    async tryWebGPU() {
      try {
        if (!navigator.gpu) return false;
        const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
        if (!adapter) return false;
        const info = adapter.info || {};
        this.adapterName = info.description || info.device || info.vendor || "Hardware WebGPU Adapter";
        const device = await adapter.requestDevice();
        const context = this.canvas.getContext("webgpu");
        if (!context) return false;
        const format = navigator.gpu.getPreferredCanvasFormat();
        context.configure({ device, format, alphaMode: "opaque" });

        const bgMod = device.createShaderModule({ code: WGSL_BG_NODES });
        const bgPipe = device.createRenderPipeline({
          layout: "auto",
          vertex: { module: bgMod, entryPoint: "vsMain" },
          fragment: { module: bgMod, entryPoint: "fsMain", targets: [{ format }] },
          primitive: { topology: "triangle-list" },
        });

        const pMod = device.createShaderModule({ code: WGSL_PARTICLES });
        const pPipe = device.createRenderPipeline({
          layout: "auto",
          vertex: { module: pMod, entryPoint: "vsMain" },
          fragment: {
            module: pMod,
            entryPoint: "fsMain",
            targets: [{
              format,
              blend: {
                color: { srcFactor: "src-alpha", dstFactor: "one-minus-src-alpha", operation: "add" },
                alpha: { srcFactor: "one", dstFactor: "one-minus-src-alpha", operation: "add" },
              },
            }],
          },
          primitive: { topology: "triangle-list" },
        });

        const bgUniformBuf = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        const nodesBuf = device.createBuffer({ size: 32 * 32, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
        const pUniformBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        const partsBuf = device.createBuffer({
          size: this.particleCount * 32,
          usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
        });

        const bgBind = device.createBindGroup({
          layout: bgPipe.getBindGroupLayout(0),
          entries: [
            { binding: 0, resource: { buffer: bgUniformBuf } },
            { binding: 1, resource: { buffer: nodesBuf } },
          ],
        });
        const pBind = device.createBindGroup({
          layout: pPipe.getBindGroupLayout(0),
          entries: [
            { binding: 0, resource: { buffer: pUniformBuf } },
            { binding: 1, resource: { buffer: partsBuf } },
          ],
        });

        this.gpu = { device, context, format, bgPipe, pPipe, bgUniformBuf, nodesBuf, pUniformBuf, partsBuf, bgBind, pBind };
        return true;
      } catch (err) {
        console.warn("WebGPU unavailable, falling back to WebGL2:", err);
        return false;
      }
    }

    tryWebGL2() {
      try {
        const gl = this.canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
        if (!gl) return false;
        const ext = gl.getExtension("WEBGL_debug_renderer_info");
        this.adapterName = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : (gl.getParameter(gl.RENDERER) || "WebGL2");

        const mkProg = (vsSrc, fsSrc) => {
          const mk = (t, s) => {
            const sh = gl.createShader(t);
            gl.shaderSource(sh, s);
            gl.compileShader(sh);
            if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
            return sh;
          };
          const p = gl.createProgram();
          gl.attachShader(p, mk(gl.VERTEX_SHADER, vsSrc));
          gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fsSrc));
          gl.linkProgram(p);
          if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
          return p;
        };

        const bgProg = mkProg(GL_BG_VS, GL_BG_FS);
        const pProg = mkProg(GL_PART_VS, GL_PART_FS);
        const quadVbo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, quadVbo);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);

        const partVbo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, partVbo);
        gl.bufferData(gl.ARRAY_BUFFER, this.particleBufCPU.byteLength, gl.DYNAMIC_DRAW);

        this.gl = { gl, bgProg, pProg, quadVbo, partVbo };
        return true;
      } catch (err) {
        console.warn("WebGL2 init failed, using Canvas2D:", err);
        return false;
      }
    }

    setData(agents, stage, look, rightReserve = null) {
      this.agents = agents;
      this.stage = stage;
      this.look = look;
      if (typeof rightReserve === "number") this.rightReserve = rightReserve;
      this.computeLayout();
      this.syncLabels();
      this.renderOnceOrLoop();
    }

    setSelected(id, emitWave = true) {
      this.selectedId = id;
      const nd = this.visibleNodes.find((n) => n.id === id);
      if (nd && emitWave) {
        this.waveOrigin = [nd.x * this.dpr, nd.y * this.dpr];
        this.waveTime = 0.01;
      }
      this.syncLabels();
      this.renderFrame(0.016);
    }

    setActive(isActive) {
      this.active = isActive;
      if (!isActive) this.stopLoop();
      else {
        this.resize();
        this.renderOnceOrLoop();
      }
    }

    resize() {
      const rect = this.canvas.parentElement ? this.canvas.parentElement.getBoundingClientRect() : { width: 960, height: 560 };
      this.width = Math.max(320, Math.round(rect.width));
      this.height = Math.max(320, Math.round(rect.height));
      this.dpr = Math.min(window.devicePixelRatio || 1, 2);
      this.canvas.width = Math.round(this.width * this.dpr);
      this.canvas.height = Math.round(this.height * this.dpr);
      this.computeLayout();
      this.syncLabels();
    }

    computeLayout() {
      const availW = Math.max(360, this.width - this.rightReserve);
      const cx = availW * 0.5;
      const cy = (this.height - (this.look === "carnival" ? 36 : 10)) * 0.5;
      const minDim = Math.min(availW, this.height * 0.88);
      const ringRadii = [0, minDim * 0.165, minDim * 0.275, minDim * 0.375, minDim * 0.445];

      const vis = this.agents.filter((a) => Number(a.stage) <= this.stage);
      this.visibleNodes = vis.map((a) => {
        const ring = Math.min(4, Number(a.ring) || 0);
        const rad = ringRadii[ring];
        const ang = (Number(a.angle_deg) || 0) * (Math.PI / 180);
        const x = cx + Math.cos(ang) * rad;
        const y = cy + Math.sin(ang) * rad;
        const baseR = a.tier === "human" ? 21 : a.tier === "cloud_family" ? 16 : a.tier === "box" ? 13 : 14;
        const color = this.look === "carnival" ? (a.color_carnival || "#56b8ff") : (a.color_atelier || "#2a5bd7");
        if (!this.nodeSprings.has(a.id)) this.nodeSprings.set(a.id, { scale: 1.0, vel: 0.0 });
        return { ...a, x, y, baseR, color, rgb: hexToRgb(color) };
      });

      // Build meaningful Team Flow Edges
      const byId = new Map(this.visibleNodes.map((n) => [n.id, n]));
      const edges = [];
      const addEdge = (aId, bId, weight, curve) => {
        const a = byId.get(aId);
        const b = byId.get(bId);
        if (!a || !b) return;
        edges.push({ a, b, weight, curve, rgb: b.rgb });
      };

      for (const n of this.visibleNodes) {
        if (n.id === "you") continue;
        if (n.tier === "local_home" && n.id !== "hearth" && byId.has("hearth")) {
          addEdge("hearth", n.id, 1.0, 26);
        } else {
          addEdge("you", n.id, n.tier === "cloud_family" ? 1.2 : 0.9, 24);
        }
        if (n.box && byId.has(n.box.replace("box:", "box_")) && n.tier !== "box") {
          addEdge(n.id, n.box.replace("box:", "box_"), 0.55, -22);
        }
      }
      if (byId.has("box_derpy") && byId.has("box_beast")) addEdge("box_derpy", "box_beast", 1.1, 34);
      if (byId.has("claude") && byId.has("codex")) addEdge("claude", "codex", 0.65, 22);
      if (byId.has("codex") && byId.has("gemini")) addEdge("codex", "gemini", 0.65, 22);
      this.edges = edges;
    }

    syncLabels() {
      if (!this.labelHost) return;
      this.labelHost.innerHTML = "";
      for (const n of this.visibleNodes) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "stage-node-label" + (n.id === this.selectedId ? " is-selected" : "");
        btn.dataset.nodeId = n.id;
        btn.dataset.fx = "label";
        btn.style.left = `${n.x}px`;
        btn.style.top = `${n.y + n.baseR + 12}px`;
        const dot = document.createElement("span");
        dot.className = "sn-dot";
        dot.style.background = n.color;
        const txt = document.createElement("span");
        txt.className = "sn-name";
        txt.textContent = n.name;
        btn.append(dot, txt);
        btn.addEventListener("mouseenter", () => {
          this.hoverId = n.id;
          if (document.body.dataset.calm === "true") this.renderFrame(0.016);
        });
        btn.addEventListener("mouseleave", () => {
          if (this.hoverId === n.id) this.hoverId = null;
          if (document.body.dataset.calm === "true") this.renderFrame(0.016);
        });
        btn.addEventListener("click", () => {
          window.DerpyFeel && window.DerpyFeel.cue("mark");
          this.setSelected(n.id, true);
          this.onSelect(n);
        });
        this.labelHost.appendChild(btn);
      }
    }

    bindPointer() {
      this.canvas.addEventListener("pointermove", (e) => {
        const r = this.canvas.getBoundingClientRect();
        const mx = e.clientX - r.left;
        const my = e.clientY - r.top;
        let hit = null;
        for (const n of this.visibleNodes) {
          if (Math.hypot(mx - n.x, my - n.y) <= n.baseR + 12) {
            hit = n.id;
            break;
          }
        }
        if (hit !== this.hoverId) {
          this.hoverId = hit;
          this.canvas.style.cursor = hit ? "pointer" : "default";
          if (document.body.dataset.calm === "true") this.renderFrame(0.016);
        }
      });
      this.canvas.addEventListener("click", (e) => {
        const r = this.canvas.getBoundingClientRect();
        const mx = e.clientX - r.left;
        const my = e.clientY - r.top;
        for (const n of this.visibleNodes) {
          if (Math.hypot(mx - n.x, my - n.y) <= n.baseR + 14) {
            window.DerpyFeel && window.DerpyFeel.cue("wave");
            this.setSelected(n.id, true);
            this.onSelect(n);
            return;
          }
        }
      });
    }

    stopLoop() {
      if (this.rafId) cancelAnimationFrame(this.rafId);
      this.rafId = 0;
    }

    renderOnceOrLoop() {
      this.stopLoop();
      this.renderFrame(0.016);
      const calm = document.body.dataset.calm === "true";
      if (!this.active || calm || document.hidden) return;
      this.lastTs = performance.now();
      const tick = (now) => {
        if (!this.active || document.body.dataset.calm === "true" || document.hidden) {
          this.rafId = 0;
          return;
        }
        const dt = Math.min(0.05, Math.max(0.004, (now - this.lastTs) / 1000));
        this.lastTs = now;
        this.renderFrame(dt);
        this.rafId = requestAnimationFrame(tick);
      };
      this.rafId = requestAnimationFrame(tick);
    }

    updateSimulation(dt) {
      const calm = document.body.dataset.calm === "true";
      if (!calm) {
        this.time += dt;
        if (this.waveTime < 1.05) this.waveTime += dt * 1.45;
      }

      // Spring hover swell (PR 684 effects.csv stiffness/damping)
      const isCarnival = this.look === "carnival";
      const stiff = isCarnival ? 165 : 220;
      const damp = isCarnival ? 13 : 26;
      const swellTarget = isCarnival ? 1.15 : 1.08;

      for (const n of this.visibleNodes) {
        const sp = this.nodeSprings.get(n.id) || { scale: 1.0, vel: 0.0 };
        const tgt = (n.id === this.hoverId || n.id === this.selectedId) ? (calm ? 1.04 : swellTarget) : 1.0;
        if (calm) {
          sp.scale = tgt;
          sp.vel = 0;
        } else {
          const acc = (tgt - sp.scale) * stiff - sp.vel * damp;
          sp.vel += acc * dt;
          sp.scale = Math.max(0.9, Math.min(1.24, sp.scale + sp.vel * dt));
        }
        this.nodeSprings.set(n.id, sp);
      }

      // Compute active GPU particle buffer along Bezier flow edges
      const activeParticles = this.backend.startsWith("Canvas2D") ? 220 : this.particleCount;
      const eLen = Math.max(1, this.edges.length);
      const focusId = this.hoverId || null;
      const dpr = this.dpr;

      for (let i = 0; i < activeParticles; i++) {
        const edge = this.edges[i % eLen];
        if (!edge) continue;
        const seedPhase = this.particleSeeds[i * 4 + 1];
        const speed = this.particleSeeds[i * 4 + 2] * (isCarnival ? 1.15 : 0.72);
        const spread = this.particleSeeds[i * 4 + 3];
        const t = (seedPhase + (calm ? 0.0 : this.time * speed)) % 1.0;

        // Quadratic Bezier arc between edge.a and edge.b
        const ax = edge.a.x, ay = edge.a.y;
        const bx = edge.b.x, by = edge.b.y;
        const mx = (ax + bx) * 0.5;
        const my = (ay + by) * 0.5;
        const dx = bx - ax, dy = by - ay;
        const len = Math.hypot(dx, dy) || 1;
        const nx = -dy / len, ny = dx / len;
        const cx = mx + nx * (edge.curve + spread * 0.45);
        const cy = my + ny * (edge.curve + spread * 0.45);

        const omt = 1 - t;
        const px = (omt * omt * ax + 2 * omt * t * cx + t * t * bx) * dpr;
        const py = (omt * omt * ay + 2 * omt * t * cy + t * t * by) * dpr;

        const connected = !focusId || edge.a.id === focusId || edge.b.id === focusId;
        const emp = connected ? 1.0 : 0.25; // hover_dim_others >= 0.25 (G09)
        const env = Math.sin(t * Math.PI);
        const size = (isCarnival ? 4.4 : 3.2) * dpr * (0.65 + env * 0.55);
        const alpha = env * (isCarnival ? 0.72 : 0.48) * emp;

        const base = i * 8;
        this.particleBufCPU[base + 0] = px;
        this.particleBufCPU[base + 1] = py;
        this.particleBufCPU[base + 2] = size;
        this.particleBufCPU[base + 3] = alpha;
        this.particleBufCPU[base + 4] = edge.rgb[0];
        this.particleBufCPU[base + 5] = edge.rgb[1];
        this.particleBufCPU[base + 6] = edge.rgb[2];
        this.particleBufCPU[base + 7] = 1.0;
      }
      return activeParticles;
    }

    renderFrame(dt) {
      const t0 = performance.now();
      const activeParticles = this.updateSimulation(dt);
      const isDark = this.look === "carnival" ? 1.0 : 0.0;
      const calm = document.body.dataset.calm === "true" ? 1.0 : 0.0;
      const w = this.canvas.width;
      const h = this.canvas.height;
      const hoverIdx = this.visibleNodes.findIndex((n) => n.id === this.hoverId);
      const selIdx = this.visibleNodes.findIndex((n) => n.id === this.selectedId);

      if (this.gpu) {
        const { device, context, bgPipe, pPipe, bgUniformBuf, nodesBuf, pUniformBuf, partsBuf, bgBind, pBind } = this.gpu;
        const uArr = new Float32Array([
          w, h, this.time, isDark,
          this.stage, calm, this.waveTime, this.visibleNodes.length,
          this.waveOrigin[0], this.waveOrigin[1], hoverIdx, selIdx,
        ]);
        device.queue.writeBuffer(bgUniformBuf, 0, uArr);

        const nArr = new Float32Array(32 * 8);
        this.visibleNodes.forEach((n, i) => {
          if (i >= 32) return;
          const sp = this.nodeSprings.get(n.id) || { scale: 1.0 };
          const emp = !this.hoverId || this.hoverId === n.id || this.edges.some((e) => (e.a.id === this.hoverId && e.b.id === n.id) || (e.b.id === this.hoverId && e.a.id === n.id)) ? 1.0 : 0.35;
          nArr[i * 8 + 0] = n.x * this.dpr;
          nArr[i * 8 + 1] = n.y * this.dpr;
          nArr[i * 8 + 2] = n.baseR * sp.scale * this.dpr;
          nArr[i * 8 + 3] = Number(n.ring) || 0;
          nArr[i * 8 + 4] = n.rgb[0];
          nArr[i * 8 + 5] = n.rgb[1];
          nArr[i * 8 + 6] = n.rgb[2];
          nArr[i * 8 + 7] = emp;
        });
        device.queue.writeBuffer(nodesBuf, 0, nArr);
        device.queue.writeBuffer(pUniformBuf, 0, new Float32Array([w, h, isDark, 0]));
        device.queue.writeBuffer(partsBuf, 0, this.particleBufCPU.subarray(0, activeParticles * 8));

        const encoder = device.createCommandEncoder();
        const pass = encoder.beginRenderPass({
          colorAttachments: [{
            view: context.getCurrentTexture().createView(),
            loadOp: "clear",
            storeOp: "store",
            clearValue: { r: 0.04, g: 0.05, b: 0.09, a: 1 },
          }],
        });
        pass.setPipeline(bgPipe);
        pass.setBindGroup(0, bgBind);
        pass.draw(6);
        if (this.edges.length > 0) {
          pass.setPipeline(pPipe);
          pass.setBindGroup(0, pBind);
          pass.draw(6, activeParticles);
        }
        pass.end();
        device.queue.submit([encoder.finish()]);
      } else if (this.gl) {
        const { gl, bgProg, pProg, quadVbo, partVbo } = this.gl;
        gl.viewport(0, 0, w, h);
        gl.disable(gl.BLEND);
        gl.useProgram(bgProg);
        gl.bindBuffer(gl.ARRAY_BUFFER, quadVbo);
        const loc = gl.getAttribLocation(bgProg, "a_pos");
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

        const posArr = new Float32Array(32 * 4);
        const colArr = new Float32Array(32 * 4);
        this.visibleNodes.forEach((n, i) => {
          if (i >= 32) return;
          const sp = this.nodeSprings.get(n.id) || { scale: 1.0 };
          const emp = !this.hoverId || this.hoverId === n.id || this.edges.some((e) => (e.a.id === this.hoverId && e.b.id === n.id) || (e.b.id === this.hoverId && e.a.id === n.id)) ? 1.0 : 0.35;
          posArr[i * 4 + 0] = n.x * this.dpr;
          posArr[i * 4 + 1] = n.y * this.dpr;
          posArr[i * 4 + 2] = n.baseR * sp.scale * this.dpr;
          posArr[i * 4 + 3] = Number(n.ring) || 0;
          colArr[i * 4 + 0] = n.rgb[0];
          colArr[i * 4 + 1] = n.rgb[1];
          colArr[i * 4 + 2] = n.rgb[2];
          colArr[i * 4 + 3] = emp;
        });

        gl.uniform2f(gl.getUniformLocation(bgProg, "u_res"), w, h);
        gl.uniform1f(gl.getUniformLocation(bgProg, "u_time"), this.time);
        gl.uniform1f(gl.getUniformLocation(bgProg, "u_isDark"), isDark);
        gl.uniform1f(gl.getUniformLocation(bgProg, "u_stage"), this.stage);
        gl.uniform1f(gl.getUniformLocation(bgProg, "u_calm"), calm);
        gl.uniform1f(gl.getUniformLocation(bgProg, "u_waveTime"), this.waveTime);
        gl.uniform2f(gl.getUniformLocation(bgProg, "u_waveOrigin"), this.waveOrigin[0], this.waveOrigin[1]);
        gl.uniform1i(gl.getUniformLocation(bgProg, "u_nodeCount"), this.visibleNodes.length);
        gl.uniform1i(gl.getUniformLocation(bgProg, "u_hoverIdx"), hoverIdx);
        gl.uniform1i(gl.getUniformLocation(bgProg, "u_selIdx"), selIdx);
        gl.uniform4fv(gl.getUniformLocation(bgProg, "u_nodePos"), posArr);
        gl.uniform4fv(gl.getUniformLocation(bgProg, "u_nodeCol"), colArr);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

        if (this.edges.length > 0) {
          gl.enable(gl.BLEND);
          gl.blendFunc(gl.SRC_ALPHA, isDark > 0.5 ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA);
          gl.useProgram(pProg);
          gl.uniform2f(gl.getUniformLocation(pProg, "u_res"), w, h);
          gl.bindBuffer(gl.ARRAY_BUFFER, partVbo);
          gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.particleBufCPU.subarray(0, activeParticles * 8));
          const aPS = gl.getAttribLocation(pProg, "a_posSize");
          const aCol = gl.getAttribLocation(pProg, "a_color");
          gl.enableVertexAttribArray(aPS);
          gl.vertexAttribPointer(aPS, 4, gl.FLOAT, false, 32, 0);
          gl.enableVertexAttribArray(aCol);
          gl.vertexAttribPointer(aCol, 4, gl.FLOAT, false, 32, 16);
          gl.drawArrays(gl.POINTS, 0, activeParticles);
        }
      } else if (this.ctx2d) {
        const ctx = this.ctx2d;
        ctx.save();
        ctx.scale(this.dpr, this.dpr);
        ctx.fillStyle = isDark > 0.5 ? "#0b1120" : "#f6f3ec";
        ctx.fillRect(0, 0, this.width, this.height);

        const cx = this.width * 0.5, cy = this.height * 0.5;
        const minDim = Math.min(this.width, this.height);
        [0.17, 0.285, 0.39, 0.465].forEach((f, idx) => {
          ctx.beginPath();
          ctx.arc(cx, cy, f * minDim, 0, Math.PI * 2);
          ctx.strokeStyle = (idx + 1 <= this.stage)
            ? (isDark > 0.5 ? "rgba(86,184,255,0.42)" : "rgba(42,91,215,0.34)")
            : (isDark > 0.5 ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)");
          ctx.lineWidth = idx + 1 <= this.stage ? 1.5 : 1;
          ctx.stroke();
        });

        for (const e of this.edges) {
          ctx.beginPath();
          ctx.moveTo(e.a.x, e.a.y);
          ctx.lineTo(e.b.x, e.b.y);
          ctx.strokeStyle = isDark > 0.5 ? "rgba(130,190,255,0.28)" : "rgba(42,91,215,0.22)";
          ctx.lineWidth = 1.4;
          ctx.stroke();
        }
        for (const n of this.visibleNodes) {
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.baseR, 0, Math.PI * 2);
          ctx.fillStyle = n.color;
          ctx.fill();
          if (n.id === this.selectedId || n.id === this.hoverId) {
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.baseR + 5, 0, Math.PI * 2);
            ctx.strokeStyle = n.color;
            ctx.lineWidth = 2.5;
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      this.frameMs = performance.now() - t0;
    }

    reportTelemetry() {
      this.onTelemetry({
        backend: this.backend,
        adapter: this.adapterName,
        particles: this.backend.startsWith("Canvas2D") ? 0 : this.particleCount,
        nodes: this.visibleNodes.length,
        frameMs: this.frameMs,
      });
    }
  }

  window.BrainCarnivalStage = BrainCarnivalStage;
})();
