// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Timeline t2016-gpu (2016: MapD/HeavyDB; DERPYBase engine room & WebGPU tally PR 663).
// Columns live in GPU storage memory; W1 (as-of join + group-by) and W3 (filter + group-by)
// execute in WGSL compute shaders with exact carry-safe 64-bit atomic sums (lo32/hi32)
// and workgroup-shared LDS pre-aggregation on W3 to eliminate global atomic contention.
// Runs on real hardware WebGPU (e.g. DERPY AMD Radeon 8060S) via headless Chromium/Playwright.
'use strict';

const fs = require('fs');
const http = require('http');
const path = require('path');
const os = require('os');

function parseArgs(argv) {
  const out = { data: '', workload: 'W1', reps: 5, fallback: false };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--data') out.data = argv[++i];
    else if (argv[i] === '--workload') out.workload = argv[++i];
    else if (argv[i] === '--reps') out.reps = parseInt(argv[++i], 10);
    else if (argv[i] === '--fallback') out.fallback = true;
  }
  return out;
}

function loadPlaywright() {
  const candidates = [
    process.env.PLAYWRIGHT_PATH,
    'playwright',
    'playwright-core',
    path.join(os.homedir(), 'DERPYBase/.sandbox/suite-tools/node_modules/playwright-core'),
    path.join(os.homedir(), 'DERPYBase/.sandbox/b41-tools/node_modules/playwright-core'),
  ].filter(Boolean);
  for (const c of candidates) {
    try { return require(c); } catch (_) {}
  }
  throw new Error('Could not load playwright or playwright-core; set PLAYWRIGHT_PATH');
}

function findBrowser() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return undefined;
}

function readI32(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i32`));
  return new Int32Array(buf.buffer, buf.byteOffset, buf.byteLength >> 2);
}

function readI64AsI32(dir, table, col) {
  const buf = fs.readFileSync(path.join(dir, `${table}.${col}.i64`));
  const bi = new BigInt64Array(buf.buffer, buf.byteOffset, buf.byteLength >> 3);
  const out = new Int32Array(bi.length);
  for (let i = 0; i < bi.length; i++) {
    const v = bi[i];
    if (v < -2147483648n || v > 2147483647n) {
      throw new Error('paid_cents element outside int32 range for GPU buffer packing');
    }
    out[i] = Number(v);
  }
  return out;
}

const WGSL_W3 = /* wgsl */ `
struct Params {
  n: u32,
  nYears: u32,
  minYear: i32,
  totalSlots: u32,
};

@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> colCat: array<i32>;
@group(0) @binding(2) var<storage, read> colYear: array<i32>;
@group(0) @binding(3) var<storage, read> colStatus: array<i32>;
@group(0) @binding(4) var<storage, read> colPaid: array<i32>;
@group(0) @binding(5) var<storage, read_write> outLo: array<atomic<u32>>;
@group(0) @binding(6) var<storage, read_write> outHi: array<atomic<u32>>;
@group(0) @binding(7) var<storage, read_write> outCnt: array<atomic<u32>>;

var<workgroup> wgLo: array<atomic<u32>, 64>;
var<workgroup> wgHi: array<atomic<u32>, 64>;
var<workgroup> wgCnt: array<atomic<u32>, 64>;

@compute @workgroup_size(256)
fn main(
  @builtin(local_invocation_id) lid3: vec3<u32>,
  @builtin(workgroup_id) wid3: vec3<u32>,
  @builtin(num_workgroups) nwg3: vec3<u32>
) {
  let lid = lid3.x;
  let slots = params.totalSlots;
  if (lid < slots) {
    atomicStore(&wgLo[lid], 0u);
    atomicStore(&wgHi[lid], 0u);
    atomicStore(&wgCnt[lid], 0u);
  }
  workgroupBarrier();

  let stride = nwg3.x * 256u;
  var idx = wid3.x * 256u + lid;
  let n = params.n;
  let nYears = params.nYears;
  let minYear = params.minYear;

  while (idx < n) {
    if (colStatus[idx] != 1) {
      let slot = u32(colCat[idx]) * nYears + u32(colYear[idx] - minYear);
      let pv = colPaid[idx];
      let dLo = bitcast<u32>(pv);
      let dHi = select(0u, 0xffffffffu, pv < 0);
      let oldLo = atomicAdd(&wgLo[slot], dLo);
      let carry = select(0u, 1u, (oldLo + dLo) < oldLo);
      let hiAdd = dHi + carry;
      if (hiAdd != 0u) {
        atomicAdd(&wgHi[slot], hiAdd);
      }
      atomicAdd(&wgCnt[slot], 1u);
    }
    idx += stride;
  }

  workgroupBarrier();

  if (lid < slots) {
    let c = atomicLoad(&wgCnt[lid]);
    if (c > 0u) {
      let lo = atomicLoad(&wgLo[lid]);
      let hi = atomicLoad(&wgHi[lid]);
      let oldLo = atomicAdd(&outLo[lid], lo);
      let carry = select(0u, 1u, (oldLo + lo) < oldLo);
      let hiAdd = hi + carry;
      if (hiAdd != 0u) {
        atomicAdd(&outHi[lid], hiAdd);
      }
      atomicAdd(&outCnt[lid], c);
    }
  }
}
`;

const WGSL_W1_CLAIMS = /* wgsl */ `
struct Params {
  nClaims: u32,
  nCounties: u32,
  pad0: u32,
  pad1: u32,
};

@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> clRobot: array<i32>;
@group(0) @binding(2) var<storage, read> clDay: array<i32>;
@group(0) @binding(3) var<storage, read> clMonth: array<i32>;
@group(0) @binding(4) var<storage, read> clPaid: array<i32>;
@group(0) @binding(5) var<storage, read> spanOff: array<i32>;
@group(0) @binding(6) var<storage, read> spanFrom: array<i32>;
@group(0) @binding(7) var<storage, read> spanTo: array<i32>;
@group(0) @binding(8) var<storage, read> spanCounty: array<i32>;
@group(0) @binding(9) var<storage, read_write> outLo: array<atomic<u32>>;
@group(0) @binding(10) var<storage, read_write> outHi: array<atomic<u32>>;
@group(0) @binding(11) var<storage, read_write> outSeenC: array<atomic<u32>>;

fn addSlot(slot: u32, pv: i32) {
  let dLo = bitcast<u32>(pv);
  let dHi = select(0u, 0xffffffffu, pv < 0);
  let oldLo = atomicAdd(&outLo[slot], dLo);
  let carry = select(0u, 1u, (oldLo + dLo) < oldLo);
  let hiAdd = dHi + carry;
  if (hiAdd != 0u) {
    atomicAdd(&outHi[slot], hiAdd);
  }
  atomicAdd(&outSeenC[slot], 1u);
}

@compute @workgroup_size(256)
fn main(
  @builtin(local_invocation_id) lid3: vec3<u32>,
  @builtin(workgroup_id) wid3: vec3<u32>,
  @builtin(num_workgroups) nwg3: vec3<u32>
) {
  let stride = nwg3.x * 256u;
  var idx = wid3.x * 256u + lid3.x;
  let n = params.nClaims;
  let nCounties = params.nCounties;

  while (idx < n) {
    let r = u32(clRobot[idx]);
    let day = clDay[idx];
    let mBase = u32(clMonth[idx]) * nCounties;
    let pv = clPaid[idx];
    let s0 = spanOff[r];
    let s1 = spanOff[r + 1u];
    var matched = false;
    var s = s0;
    while (s < s1) {
      if (day >= spanFrom[s] && day < spanTo[s]) {
        addSlot(mBase + u32(spanCounty[s] + 1), pv);
        matched = true;
      }
      s += 1;
    }
    if (!matched) {
      addSlot(mBase, pv);
    }
    idx += stride;
  }
}
`;

const WGSL_W1_MM = /* wgsl */ `
struct Params {
  nMM: u32,
  nCounties: u32,
  pad0: u32,
  pad1: u32,
};

@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> mmRobot: array<i32>;
@group(0) @binding(2) var<storage, read> mmDay: array<i32>;
@group(0) @binding(3) var<storage, read> mmMonth: array<i32>;
@group(0) @binding(4) var<storage, read> spanOff: array<i32>;
@group(0) @binding(5) var<storage, read> spanFrom: array<i32>;
@group(0) @binding(6) var<storage, read> spanTo: array<i32>;
@group(0) @binding(7) var<storage, read> spanCounty: array<i32>;
@group(0) @binding(8) var<storage, read_write> outMM: array<atomic<u32>>;

@compute @workgroup_size(256)
fn main(
  @builtin(local_invocation_id) lid3: vec3<u32>,
  @builtin(workgroup_id) wid3: vec3<u32>,
  @builtin(num_workgroups) nwg3: vec3<u32>
) {
  let stride = nwg3.x * 256u;
  var idx = wid3.x * 256u + lid3.x;
  let n = params.nMM;
  let nCounties = params.nCounties;

  while (idx < n) {
    let r = u32(mmRobot[idx]);
    let day = mmDay[idx];
    let mBase = u32(mmMonth[idx]) * nCounties;
    let s0 = spanOff[r];
    let s1 = spanOff[r + 1u];
    var matched = false;
    var s = s0;
    while (s < s1) {
      if (day >= spanFrom[s] && day < spanTo[s]) {
        atomicAdd(&outMM[mBase + u32(spanCounty[s] + 1)], 1u);
        matched = true;
      }
      s += 1;
    }
    if (!matched) {
      atomicAdd(&outMM[mBase], 1u);
    }
    idx += stride;
  }
}
`;

const HTML = `<!doctype html>
<html><head><meta charset="utf-8"><title>Timelines t2016-gpu WebGPU</title></head>
<body><script>
const WGSL_W3 = ${JSON.stringify(WGSL_W3)};
const WGSL_W1_CLAIMS = ${JSON.stringify(WGSL_W1_CLAIMS)};
const WGSL_W1_MM = ${JSON.stringify(WGSL_W1_MM)};

async function fetchBuf(name) {
  const r = await fetch('/buf/' + name);
  return await r.arrayBuffer();
}

window.runGpu = async function(cfg) {
  const tLoad0 = performance.now();
  if (!navigator.gpu) throw new Error('navigator.gpu unavailable');
  const adapter = await navigator.gpu.requestAdapter({
    powerPreference: cfg.fallback ? undefined : 'high-performance',
    forceFallbackAdapter: !!cfg.fallback
  });
  if (!adapter) throw new Error('No WebGPU adapter');
  const hasTs = adapter.features.has('timestamp-query');
  const maxStor = Math.min(adapter.limits.maxStorageBufferBindingSize, 512 * 1024 * 1024);
  const maxBuf = Math.min(adapter.limits.maxBufferSize, 512 * 1024 * 1024);
  const maxBindings = Math.min(adapter.limits.maxStorageBuffersPerShaderStage, 12);
  const device = await adapter.requestDevice({
    requiredFeatures: hasTs ? ['timestamp-query'] : [],
    requiredLimits: {
      maxStorageBufferBindingSize: maxStor,
      maxBufferSize: maxBuf,
      maxStorageBuffersPerShaderStage: maxBindings,
    }
  });
  const adapterInfo = {
    vendor: adapter.info ? adapter.info.vendor : '',
    architecture: adapter.info ? adapter.info.architecture : '',
    device: adapter.info ? adapter.info.device : '',
    description: adapter.info ? adapter.info.description : '',
    isFallback: adapter.info ? !!adapter.info.isFallbackAdapter : !!adapter.isFallbackAdapter,
    hasTimestamp: hasTs,
  };

  function uploadStorage(arrBuf) {
    const size = Math.max(4, arrBuf.byteLength);
    const b = device.createBuffer({ size, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    if (arrBuf.byteLength > 0) device.queue.writeBuffer(b, 0, arrBuf);
    return b;
  }

  let querySet = null, tsResolve = null, tsRead = null;
  if (hasTs) {
    querySet = device.createQuerySet({ type: 'timestamp', count: 4 });
    tsResolve = device.createBuffer({ size: 32, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC });
    tsRead = device.createBuffer({ size: 32, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  }

  if (cfg.workload === 'W3') {
    const [bCat, bYear, bStatus, bPaid] = await Promise.all([
      fetchBuf('cat'), fetchBuf('year'), fetchBuf('status'), fetchBuf('paid')
    ]);
    const gCat = uploadStorage(bCat);
    const gYear = uploadStorage(bYear);
    const gStatus = uploadStorage(bStatus);
    const gPaid = uploadStorage(bPaid);

    const outBytes = cfg.totalSlots * 4;
    const gLo = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    const gHi = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    const gCnt = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    const sLo = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const sHi = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const sCnt = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });

    const pBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const pData = new Int32Array([cfg.n, cfg.nYears, cfg.minYear, cfg.totalSlots]);
    device.queue.writeBuffer(pBuf, 0, pData);

    const mod = device.createShaderModule({ code: WGSL_W3 });
    const info = await mod.getCompilationInfo();
    const errs = info.messages.filter(m => m.type === 'error');
    if (errs.length) throw new Error(errs.map(e => e.lineNum + ':' + e.message).join('; '));
    const pipe = await device.createComputePipelineAsync({ layout: 'auto', compute: { module: mod, entryPoint: 'main' } });
    const bg = device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: pBuf } },
        { binding: 1, resource: { buffer: gCat } },
        { binding: 2, resource: { buffer: gYear } },
        { binding: 3, resource: { buffer: gStatus } },
        { binding: 4, resource: { buffer: gPaid } },
        { binding: 5, resource: { buffer: gLo } },
        { binding: 6, resource: { buffer: gHi } },
        { binding: 7, resource: { buffer: gCnt } },
      ]
    });

    const wgX = Math.min(1024, Math.max(1, Math.ceil(cfg.n / 256)));
    await device.queue.onSubmittedWorkDone();

    // Warmup 2 passes including staging readback path
    for (let w = 0; w < 2; w++) {
      const enc = device.createCommandEncoder();
      enc.clearBuffer(gLo); enc.clearBuffer(gHi); enc.clearBuffer(gCnt);
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(wgX, 1, 1);
      pass.end();
      enc.copyBufferToBuffer(gLo, 0, sLo, 0, outBytes);
      enc.copyBufferToBuffer(gHi, 0, sHi, 0, outBytes);
      enc.copyBufferToBuffer(gCnt, 0, sCnt, 0, outBytes);
      device.queue.submit([enc.finish()]);
      await Promise.all([sLo.mapAsync(GPUMapMode.READ), sHi.mapAsync(GPUMapMode.READ), sCnt.mapAsync(GPUMapMode.READ)]);
      sLo.unmap(); sHi.unmap(); sCnt.unmap();
    }

    const gpuLoadMs = performance.now() - tLoad0;
    const queryMs = [];
    const gpuKernelMs = [];
    let finalLo = null, finalHi = null, finalCnt = null;

    for (let rep = 0; rep < cfg.reps; rep++) {
      const t0 = performance.now();
      const enc = device.createCommandEncoder();
      enc.clearBuffer(gLo); enc.clearBuffer(gHi); enc.clearBuffer(gCnt);
      const pDesc = hasTs ? { timestampWrites: { querySet, beginningOfPassWriteIndex: 0, endOfPassWriteIndex: 1 } } : {};
      const pass = enc.beginComputePass(pDesc);
      pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(wgX, 1, 1);
      pass.end();
      enc.copyBufferToBuffer(gLo, 0, sLo, 0, outBytes);
      enc.copyBufferToBuffer(gHi, 0, sHi, 0, outBytes);
      enc.copyBufferToBuffer(gCnt, 0, sCnt, 0, outBytes);
      if (hasTs) {
        enc.resolveQuerySet(querySet, 0, 2, tsResolve, 0);
        enc.copyBufferToBuffer(tsResolve, 0, tsRead, 0, 16);
      }
      device.queue.submit([enc.finish()]);
      const maps = [sLo.mapAsync(GPUMapMode.READ), sHi.mapAsync(GPUMapMode.READ), sCnt.mapAsync(GPUMapMode.READ)];
      if (hasTs) maps.push(tsRead.mapAsync(GPUMapMode.READ));
      await Promise.all(maps);
      queryMs.push(performance.now() - t0);

      if (hasTs) {
        const ts = new BigUint64Array(tsRead.getMappedRange());
        gpuKernelMs.push(Number(ts[1] - ts[0]) / 1e6);
        tsRead.unmap();
      }
      if (rep === cfg.reps - 1) {
        finalLo = Array.from(new Uint32Array(sLo.getMappedRange()));
        finalHi = Array.from(new Uint32Array(sHi.getMappedRange()));
        finalCnt = Array.from(new Uint32Array(sCnt.getMappedRange()));
      }
      sLo.unmap(); sHi.unmap(); sCnt.unmap();
    }
    device.destroy();
    return { adapterInfo, gpuLoadMs, queryMs, gpuKernelMs, finalLo, finalHi, finalCnt };
  }

  // W1: two compute passes (claims + mm) sharing GPU-resident tall CSR buffers
  const [bClR, bClD, bClM, bClP, bMmR, bMmD, bMmM, bSOff, bSF, bST, bSC] = await Promise.all([
    fetchBuf('clRobot'), fetchBuf('clDay'), fetchBuf('clMonth'), fetchBuf('clPaid'),
    fetchBuf('mmRobot'), fetchBuf('mmDay'), fetchBuf('mmMonth'),
    fetchBuf('spanOff'), fetchBuf('spanFrom'), fetchBuf('spanTo'), fetchBuf('spanCounty')
  ]);
  const gClR = uploadStorage(bClR), gClD = uploadStorage(bClD), gClM = uploadStorage(bClM), gClP = uploadStorage(bClP);
  const gMmR = uploadStorage(bMmR), gMmD = uploadStorage(bMmD), gMmM = uploadStorage(bMmM);
  const gSOff = uploadStorage(bSOff), gSF = uploadStorage(bSF), gST = uploadStorage(bST), gSC = uploadStorage(bSC);

  const outBytes = cfg.totalSlots * 4;
  const gLo = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
  const gHi = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
  const gSeenC = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
  const gMM = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
  const sLo = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const sHi = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const sSeenC = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const sMM = device.createBuffer({ size: outBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });

  const pClBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(pClBuf, 0, new Uint32Array([cfg.nClaims, cfg.nCounties, 0, 0]));
  const pMmBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(pMmBuf, 0, new Uint32Array([cfg.nMM, cfg.nCounties, 0, 0]));

  const modCl = device.createShaderModule({ code: WGSL_W1_CLAIMS });
  const modMm = device.createShaderModule({ code: WGSL_W1_MM });
  for (const [tag, m] of [['claims', modCl], ['mm', modMm]]) {
    const ci = await m.getCompilationInfo();
    const errs = ci.messages.filter(x => x.type === 'error');
    if (errs.length) throw new Error(tag + ': ' + errs.map(e => e.lineNum + ':' + e.message).join('; '));
  }
  const pipeCl = await device.createComputePipelineAsync({ layout: 'auto', compute: { module: modCl, entryPoint: 'main' } });
  const pipeMm = await device.createComputePipelineAsync({ layout: 'auto', compute: { module: modMm, entryPoint: 'main' } });

  const bgCl = device.createBindGroup({
    layout: pipeCl.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: pClBuf } },
      { binding: 1, resource: { buffer: gClR } },
      { binding: 2, resource: { buffer: gClD } },
      { binding: 3, resource: { buffer: gClM } },
      { binding: 4, resource: { buffer: gClP } },
      { binding: 5, resource: { buffer: gSOff } },
      { binding: 6, resource: { buffer: gSF } },
      { binding: 7, resource: { buffer: gST } },
      { binding: 8, resource: { buffer: gSC } },
      { binding: 9, resource: { buffer: gLo } },
      { binding: 10, resource: { buffer: gHi } },
      { binding: 11, resource: { buffer: gSeenC } },
    ]
  });
  const bgMm = device.createBindGroup({
    layout: pipeMm.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: pMmBuf } },
      { binding: 1, resource: { buffer: gMmR } },
      { binding: 2, resource: { buffer: gMmD } },
      { binding: 3, resource: { buffer: gMmM } },
      { binding: 4, resource: { buffer: gSOff } },
      { binding: 5, resource: { buffer: gSF } },
      { binding: 6, resource: { buffer: gST } },
      { binding: 7, resource: { buffer: gSC } },
      { binding: 8, resource: { buffer: gMM } },
    ]
  });

  const wgCl = Math.min(2048, Math.max(1, Math.ceil(cfg.nClaims / 256)));
  const wgMm = Math.min(2048, Math.max(1, Math.ceil(cfg.nMM / 256)));
  await device.queue.onSubmittedWorkDone();

  // Warmup 2 passes including staging readback path
  for (let w = 0; w < 2; w++) {
    const enc = device.createCommandEncoder();
    enc.clearBuffer(gLo); enc.clearBuffer(gHi); enc.clearBuffer(gSeenC); enc.clearBuffer(gMM);
    const p1 = enc.beginComputePass();
    p1.setPipeline(pipeCl); p1.setBindGroup(0, bgCl); p1.dispatchWorkgroups(wgCl, 1, 1); p1.end();
    const p2 = enc.beginComputePass();
    p2.setPipeline(pipeMm); p2.setBindGroup(0, bgMm); p2.dispatchWorkgroups(wgMm, 1, 1); p2.end();
    enc.copyBufferToBuffer(gLo, 0, sLo, 0, outBytes);
    enc.copyBufferToBuffer(gHi, 0, sHi, 0, outBytes);
    enc.copyBufferToBuffer(gSeenC, 0, sSeenC, 0, outBytes);
    enc.copyBufferToBuffer(gMM, 0, sMM, 0, outBytes);
    device.queue.submit([enc.finish()]);
    await Promise.all([
      sLo.mapAsync(GPUMapMode.READ), sHi.mapAsync(GPUMapMode.READ),
      sSeenC.mapAsync(GPUMapMode.READ), sMM.mapAsync(GPUMapMode.READ)
    ]);
    sLo.unmap(); sHi.unmap(); sSeenC.unmap(); sMM.unmap();
  }

  const gpuLoadMs = performance.now() - tLoad0;
  const queryMs = [];
  const gpuKernelMs = [];
  let finalLo = null, finalHi = null, finalSeenC = null, finalMM = null;

  for (let rep = 0; rep < cfg.reps; rep++) {
    const t0 = performance.now();
    const enc = device.createCommandEncoder();
    enc.clearBuffer(gLo); enc.clearBuffer(gHi); enc.clearBuffer(gSeenC); enc.clearBuffer(gMM);
    const p1Desc = hasTs ? { timestampWrites: { querySet, beginningOfPassWriteIndex: 0, endOfPassWriteIndex: 1 } } : {};
    const p1 = enc.beginComputePass(p1Desc);
    p1.setPipeline(pipeCl); p1.setBindGroup(0, bgCl); p1.dispatchWorkgroups(wgCl, 1, 1); p1.end();
    const p2Desc = hasTs ? { timestampWrites: { querySet, beginningOfPassWriteIndex: 2, endOfPassWriteIndex: 3 } } : {};
    const p2 = enc.beginComputePass(p2Desc);
    p2.setPipeline(pipeMm); p2.setBindGroup(0, bgMm); p2.dispatchWorkgroups(wgMm, 1, 1); p2.end();
    enc.copyBufferToBuffer(gLo, 0, sLo, 0, outBytes);
    enc.copyBufferToBuffer(gHi, 0, sHi, 0, outBytes);
    enc.copyBufferToBuffer(gSeenC, 0, sSeenC, 0, outBytes);
    enc.copyBufferToBuffer(gMM, 0, sMM, 0, outBytes);
    if (hasTs) {
      enc.resolveQuerySet(querySet, 0, 4, tsResolve, 0);
      enc.copyBufferToBuffer(tsResolve, 0, tsRead, 0, 32);
    }
    device.queue.submit([enc.finish()]);
    const maps = [
      sLo.mapAsync(GPUMapMode.READ), sHi.mapAsync(GPUMapMode.READ),
      sSeenC.mapAsync(GPUMapMode.READ), sMM.mapAsync(GPUMapMode.READ)
    ];
    if (hasTs) maps.push(tsRead.mapAsync(GPUMapMode.READ));
    await Promise.all(maps);
    queryMs.push(performance.now() - t0);

    if (hasTs) {
      const ts = new BigUint64Array(tsRead.getMappedRange());
      gpuKernelMs.push((Number(ts[1] - ts[0]) + Number(ts[3] - ts[2])) / 1e6);
      tsRead.unmap();
    }
    if (rep === cfg.reps - 1) {
      finalLo = Array.from(new Uint32Array(sLo.getMappedRange()));
      finalHi = Array.from(new Uint32Array(sHi.getMappedRange()));
      finalSeenC = Array.from(new Uint32Array(sSeenC.getMappedRange()));
      finalMM = Array.from(new Uint32Array(sMM.getMappedRange()));
    }
    sLo.unmap(); sHi.unmap(); sSeenC.unmap(); sMM.unmap();
  }
  device.destroy();
  return { adapterInfo, gpuLoadMs, queryMs, gpuKernelMs, finalLo, finalHi, finalSeenC, finalMM };
};
</script></body></html>`;

function decodeSigned64(lo, hi) {
  const u = (BigInt(hi >>> 0) << 32n) | BigInt(lo >>> 0);
  return BigInt.asIntN(64, u);
}

async function main() {
  const args = parseArgs(process.argv);
  const tLoad0 = performance.now();
  const bufs = {};
  let cfg;

  if (args.workload === 'W3') {
    const cat = readI32(args.data, 'claims', 'category');
    const year = readI32(args.data, 'claims', 'year');
    const status = readI32(args.data, 'claims', 'status');
    const paid = readI64AsI32(args.data, 'claims', 'paid_cents');
    let minYear = 2147483647, maxYear = -2147483648, maxCat = 0;
    for (let i = 0; i < year.length; i++) {
      if (year[i] < minYear) minYear = year[i];
      if (year[i] > maxYear) maxYear = year[i];
      if (cat[i] > maxCat) maxCat = cat[i];
    }
    const nYears = maxYear - minYear + 1;
    const nCats = maxCat + 1;
    bufs.cat = Buffer.from(cat.buffer, cat.byteOffset, cat.byteLength);
    bufs.year = Buffer.from(year.buffer, year.byteOffset, year.byteLength);
    bufs.status = Buffer.from(status.buffer, status.byteOffset, status.byteLength);
    bufs.paid = Buffer.from(paid.buffer, paid.byteOffset, paid.byteLength);
    cfg = { workload: 'W3', n: cat.length, nYears, minYear, nCats, totalSlots: nCats * nYears, reps: args.reps, fallback: args.fallback };
  } else if (args.workload === 'W1') {
    const clRobot = readI32(args.data, 'claims', 'robot');
    const clDay = readI32(args.data, 'claims', 'service_day');
    const clMonth = readI32(args.data, 'claims', 'month');
    const clPaid = readI64AsI32(args.data, 'claims', 'paid_cents');
    const mmRobot = readI32(args.data, 'mm', 'robot');
    const mmDay = readI32(args.data, 'mm', 'month_day');
    const mmMonth = readI32(args.data, 'mm', 'month');

    const tRobot = readI32(args.data, 'tall', 'robot');
    const tAttr = readI32(args.data, 'tall', 'attr');
    const tCounty = readI32(args.data, 'tall', 'county');
    const tFrom = readI32(args.data, 'tall', 'valid_from');
    const tTo = readI32(args.data, 'tall', 'valid_to');
    const tApp = readI32(args.data, 'tall', 'approved');
    const tHeld = readI32(args.data, 'tall', 'held');

    let maxRobot = 0, maxMonth = 0, maxCounty = 0;
    for (let i = 0; i < clRobot.length; i++) {
      if (clRobot[i] > maxRobot) maxRobot = clRobot[i];
      if (clMonth[i] > maxMonth) maxMonth = clMonth[i];
    }
    for (let i = 0; i < mmRobot.length; i++) {
      if (mmRobot[i] > maxRobot) maxRobot = mmRobot[i];
      if (mmMonth[i] > maxMonth) maxMonth = mmMonth[i];
    }
    for (let i = 0; i < tRobot.length; i++) {
      if (tRobot[i] > maxRobot) maxRobot = tRobot[i];
      if (tAttr[i] === 0 && tCounty[i] > maxCounty) maxCounty = tCounty[i];
    }
    const nRobots = maxRobot + 1;
    const nMonths = maxMonth + 1;
    const nCounties = maxCounty + 2;

    const counts = new Int32Array(nRobots);
    let kCount = 0;
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
        counts[tRobot[i]]++; kCount++;
      }
    }
    const spanOff = new Int32Array(nRobots + 1);
    for (let r = 0; r < nRobots; r++) spanOff[r + 1] = spanOff[r] + counts[r];
    const cur = spanOff.slice(0, nRobots);
    const spanFrom = new Int32Array(kCount);
    const spanTo = new Int32Array(kCount);
    const spanCounty = new Int32Array(kCount);
    for (let i = 0; i < tRobot.length; i++) {
      if (tAttr[i] === 0 && tApp[i] === 1 && tHeld[i] === 0 && tCounty[i] >= 0) {
        const p = cur[tRobot[i]]++;
        spanFrom[p] = tFrom[i]; spanTo[p] = tTo[i]; spanCounty[p] = tCounty[i];
      }
    }

    bufs.clRobot = Buffer.from(clRobot.buffer, clRobot.byteOffset, clRobot.byteLength);
    bufs.clDay = Buffer.from(clDay.buffer, clDay.byteOffset, clDay.byteLength);
    bufs.clMonth = Buffer.from(clMonth.buffer, clMonth.byteOffset, clMonth.byteLength);
    bufs.clPaid = Buffer.from(clPaid.buffer, clPaid.byteOffset, clPaid.byteLength);
    bufs.mmRobot = Buffer.from(mmRobot.buffer, mmRobot.byteOffset, mmRobot.byteLength);
    bufs.mmDay = Buffer.from(mmDay.buffer, mmDay.byteOffset, mmDay.byteLength);
    bufs.mmMonth = Buffer.from(mmMonth.buffer, mmMonth.byteOffset, mmMonth.byteLength);
    bufs.spanOff = Buffer.from(spanOff.buffer, spanOff.byteOffset, spanOff.byteLength);
    bufs.spanFrom = Buffer.from(spanFrom.buffer, spanFrom.byteOffset, spanFrom.byteLength);
    bufs.spanTo = Buffer.from(spanTo.buffer, spanTo.byteOffset, spanTo.byteLength);
    bufs.spanCounty = Buffer.from(spanCounty.buffer, spanCounty.byteOffset, spanCounty.byteLength);

    cfg = {
      workload: 'W1', nClaims: clRobot.length, nMM: mmRobot.length,
      nMonths, nCounties, totalSlots: nMonths * nCounties, reps: args.reps, fallback: args.fallback,
    };
  } else {
    throw new Error('unsupported workload: ' + args.workload);
  }

  const srv = http.createServer((req, res) => {
    if (req.url === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html' });
      res.end(HTML);
      return;
    }
    if (req.url.startsWith('/buf/')) {
      const k = req.url.slice(5);
      const b = bufs[k];
      if (!b) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { 'Content-Type': 'application/octet-stream' });
      res.end(b);
      return;
    }
    res.writeHead(404); res.end();
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;

  const pw = loadPlaywright();
  const exe = findBrowser();
  const extraArgs = ['--no-sandbox', '--disable-gpu-sandbox', '--enable-unsafe-webgpu', '--ignore-gpu-blocklist'];
  if (args.fallback) extraArgs.push('--enable-unsafe-swiftshader');

  const browser = await pw.chromium.launch({ executablePath: exe, headless: true, args: extraArgs });
  let res;
  try {
    const page = await browser.newPage();
    page.on('pageerror', err => console.error('PAGEERROR:', err.message));
    await page.goto(`http://127.0.0.1:${port}/`);
    res = await page.evaluate(async c => await window.runGpu(c), cfg);
  } finally {
    await browser.close();
    srv.close();
  }

  const totalLoadMs = performance.now() - tLoad0 - res.queryMs.reduce((a, b) => a + b, 0);

  const lines = [];
  if (args.workload === 'W3') {
    for (let c = 0; c < cfg.nCats; c++) {
      for (let y = 0; y < cfg.nYears; y++) {
        const s = c * cfg.nYears + y;
        if (res.finalCnt[s] > 0) {
          lines.push(`${c},${y + cfg.minYear},${decodeSigned64(res.finalLo[s], res.finalHi[s]).toString()},${res.finalCnt[s]}`);
        }
      }
    }
  } else {
    for (let m = 0; m < cfg.nMonths; m++) {
      const base = m * cfg.nCounties;
      for (let ci = 0; ci < cfg.nCounties; ci++) {
        const s = base + ci;
        if (res.finalSeenC[s] > 0 || res.finalMM[s] > 0) {
          lines.push(`${m},${ci - 1},${decodeSigned64(res.finalLo[s], res.finalHi[s]).toString()},${res.finalMM[s]}`);
        }
      }
    }
  }
  process.stdout.write(lines.join('\n') + '\n');
  process.stderr.write(JSON.stringify({
    load_ms: Math.max(0, totalLoadMs),
    query_ms: res.queryMs,
    gpu_kernel_ms: res.gpuKernelMs,
    adapter: res.adapterInfo,
  }) + '\n');
}

main().catch(err => { console.error(err); process.exit(1); });
