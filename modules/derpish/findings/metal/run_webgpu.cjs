// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Headless browser WebGPU runner for M3 (Derpish down to the metal: WGSL compute shaders).
// Usage: node run_webgpu.cjs manifest.json
'use strict';

const fs = require('fs');
const http = require('http');
const path = require('path');
const os = require('os');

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
    '/usr/bin/google-chrome',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return undefined;
}

const HTML = `<!doctype html>
<html><head><meta charset="utf-8"><title>DERPYBase M3 WebGPU Runner</title></head>
<body><script>
window.runJobs = async function(jobs, opts) {
  if (!navigator.gpu) throw new Error('navigator.gpu not available');
  const adapter = await navigator.gpu.requestAdapter({
    powerPreference: opts.forceFallback ? undefined : 'high-performance',
    forceFallbackAdapter: !!opts.forceFallback
  });
  if (!adapter) throw new Error('No WebGPU adapter (forceFallback=' + !!opts.forceFallback + ')');
  const hasTimestamp = adapter.features.has('timestamp-query');
  const requiredFeatures = hasTimestamp ? ['timestamp-query'] : [];
  const maxBuf = Math.min(adapter.limits.maxStorageBufferBindingSize, 1024 * 1024 * 1024);
  const maxAlloc = Math.min(adapter.limits.maxBufferSize, 1024 * 1024 * 1024);
  const device = await adapter.requestDevice({
    requiredFeatures,
    requiredLimits: {
      maxStorageBufferBindingSize: maxBuf,
      maxBufferSize: maxAlloc
    }
  });
  const adapterInfo = {
    vendor: adapter.info ? adapter.info.vendor : '',
    architecture: adapter.info ? adapter.info.architecture : '',
    device: adapter.info ? adapter.info.device : '',
    description: adapter.info ? adapter.info.description : '',
    isFallback: adapter.info ? !!adapter.info.isFallbackAdapter : !!adapter.isFallbackAdapter,
    hasTimestamp,
    hasSubgroups: adapter.features.has('subgroups'),
    maxWorkgroupSizeX: adapter.limits.maxComputeWorkgroupSizeX,
    maxStorageBuffers: adapter.limits.maxStorageBuffersPerShaderStage,
    maxStorageBufferBindingSize: adapter.limits.maxStorageBufferBindingSize,
    maxWorkgroupsPerDim: adapter.limits.maxComputeWorkgroupsPerDimension,
  };

  const bgl = device.createBindGroupLayout({
    entries: [
      { binding: 0, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'uniform' } },
      { binding: 1, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'read-only-storage' } },
      { binding: 2, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'read-only-storage' } },
      { binding: 3, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'storage' } },
      { binding: 4, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'storage' } },
      { binding: 5, visibility: GPUShaderStage.COMPUTE, buffer: { type: 'storage' } },
    ]
  });
  const pl = device.createPipelineLayout({ bindGroupLayouts: [bgl] });

  function median(arr) {
    const s = [...arr].sort((a, b) => a - b);
    const m = Math.floor(s.length / 2);
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }

  const compareTiles = ${require('./compare_tiles.cjs').toString()};
  const references = new Map();
  const results = [];
  for (const job of jobs) {
    const module = device.createShaderModule({ code: job.wgsl });
    const info = await module.getCompilationInfo();
    const errors = info.messages.filter(m => m.type === 'error').map(m => m.lineNum + ':' + m.message);
    if (errors.length) {
      results.push({ id: job.id, ok: false, errors });
      continue;
    }
    const pipeline = await device.createComputePipelineAsync({
      layout: pl,
      compute: { module, entryPoint: 'main' }
    });

    const resp = await fetch('/bin/' + encodeURIComponent(job.inFile));
    const raw = await resp.arrayBuffer();
    const hdr = new Uint32Array(raw, 0, 4);
    const baseN = hdr[0], k = hdr[1], baseStride = hdr[2], baseWstride = hdr[3];
    const baseVals = new Int32Array(raw, 16, k * baseStride);
    const baseValid = new Uint32Array(raw, 16 + k * baseStride * 4, k * baseWstride);

    const tile = job.tile || 1;
    if (tile > 1 && (!baseN || baseN % 32)) throw new Error('Tiling needs whole input words');
    const n = baseN * tile;
    const key = JSON.stringify([job.inFile, job.variant, job.isBits, job.wgsl, baseN]);
    let comparison = null;
    const wstride = Math.ceil(n / 32);
    const stride = wstride * 32;

    let inVals, inValid;
    if (tile === 1) {
      inVals = baseVals;
      inValid = baseValid;
    } else {
      // Exact tiling of baseN rows (baseN must be multiple of 32 for fast word tiling)
      inVals = new Int32Array(k * stride);
      inValid = new Uint32Array(k * wstride);
      const baseWords = baseN / 32;
      for (let col = 0; col < k; col++) {
        const srcV = baseVals.subarray(col * baseStride, col * baseStride + baseN);
        const srcM = baseValid.subarray(col * baseWstride, col * baseWstride + baseWords);
        for (let t = 0; t < tile; t++) {
          inVals.set(srcV, col * stride + t * baseN);
          inValid.set(srcM, col * wstride + t * baseWords);
        }
      }
    }

    const outPlaneCount = (job.variant === 'wgsl-1row') ? stride : wstride;
    const outValCount = job.isBits ? 4 : stride;

    const paramsData = new Uint32Array([n, stride, wstride, 0]);
    const paramsBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const inValsBuf = device.createBuffer({ size: Math.max(4, inVals.byteLength), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const inValidBuf = device.createBuffer({ size: Math.max(4, inValid.byteLength), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const outYesBuf = device.createBuffer({ size: Math.max(4, outPlaneCount * 4), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const outKnownBuf = device.createBuffer({ size: Math.max(4, outPlaneCount * 4), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const outValBuf = device.createBuffer({ size: Math.max(4, outValCount * 4), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });

    const stYes = device.createBuffer({ size: outYesBuf.size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const stKnown = device.createBuffer({ size: outKnownBuf.size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const stVal = device.createBuffer({ size: outValBuf.size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });

    const bg = device.createBindGroup({
      layout: bgl,
      entries: [
        { binding: 0, resource: { buffer: paramsBuf } },
        { binding: 1, resource: { buffer: inValsBuf } },
        { binding: 2, resource: { buffer: inValidBuf } },
        { binding: 3, resource: { buffer: outYesBuf } },
        { binding: 4, resource: { buffer: outKnownBuf } },
        { binding: 5, resource: { buffer: outValBuf } },
      ]
    });

    const totalThreads = (job.variant === 'wgsl-word32') ? wstride : n;
    const totalWg = Math.max(1, Math.ceil(totalThreads / 64));
    const maxDim = Math.min(65535, adapter.limits.maxComputeWorkgroupsPerDimension);
    const wgX = Math.min(totalWg, maxDim);
    const wgY = Math.ceil(totalWg / wgX);

    let querySet = null, resolveBuf = null, readTsBuf = null;
    if (hasTimestamp) {
      querySet = device.createQuerySet({ type: 'timestamp', count: 2 });
      resolveBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC });
      readTsBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    }

    device.queue.writeBuffer(paramsBuf, 0, paramsData);
    device.queue.writeBuffer(inValsBuf, 0, inVals);
    device.queue.writeBuffer(inValidBuf, 0, inValid);
    await device.queue.onSubmittedWorkDone();

    // Warmup
    for (let w = 0; w < 2; w++) {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(wgX, wgY, 1);
      pass.end();
      device.queue.submit([enc.finish()]);
      await device.queue.onSubmittedWorkDone();
    }

    // Kernel-only timing (GPU timestamp-query + CPU submit-to-done)
    const reps = job.repeats || 7;
    const gpuSamples = [];
    const submitSamples = [];
    for (let r = 0; r < reps; r++) {
      const t0 = performance.now();
      const enc = device.createCommandEncoder();
      const passDesc = hasTimestamp ? { timestampWrites: { querySet, beginningOfPassWriteIndex: 0, endOfPassWriteIndex: 1 } } : {};
      const pass = enc.beginComputePass(passDesc);
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(wgX, wgY, 1);
      pass.end();
      if (hasTimestamp) {
        enc.resolveQuerySet(querySet, 0, 2, resolveBuf, 0);
        enc.copyBufferToBuffer(resolveBuf, 0, readTsBuf, 0, 16);
      }
      device.queue.submit([enc.finish()]);
      await device.queue.onSubmittedWorkDone();
      submitSamples.push(performance.now() - t0);
      if (hasTimestamp) {
        await readTsBuf.mapAsync(GPUMapMode.READ);
        const ts = new BigUint64Array(readTsBuf.getMappedRange());
        const ns = Number(ts[1] - ts[0]);
        readTsBuf.unmap();
        if (ns >= 0) gpuSamples.push(ns / 1e6);
      }
    }

    // End-to-end timing (upload + dispatch + readback)
    const e2eSamples = [];
    const e2eReps = job.e2eRepeats || 3;
    let outYesArr = null, outKnownArr = null, outValArr = null;
    for (let r = 0; r < e2eReps; r++) {
      const t0 = performance.now();
      device.queue.writeBuffer(paramsBuf, 0, paramsData);
      device.queue.writeBuffer(inValsBuf, 0, inVals);
      device.queue.writeBuffer(inValidBuf, 0, inValid);
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(wgX, wgY, 1);
      pass.end();
      enc.copyBufferToBuffer(outYesBuf, 0, stYes, 0, outYesBuf.size);
      enc.copyBufferToBuffer(outKnownBuf, 0, stKnown, 0, outKnownBuf.size);
      if (!job.isBits) enc.copyBufferToBuffer(outValBuf, 0, stVal, 0, outValBuf.size);
      device.queue.submit([enc.finish()]);
      const maps = [stYes.mapAsync(GPUMapMode.READ), stKnown.mapAsync(GPUMapMode.READ)];
      if (!job.isBits) maps.push(stVal.mapAsync(GPUMapMode.READ));
      await Promise.all(maps);
      const dt = performance.now() - t0;
      e2eSamples.push(dt);
      if (r === e2eReps - 1 && (job.returnOutputs || tile > 1)) {
        const yes = new Uint32Array(stYes.getMappedRange());
        const known = new Uint32Array(stKnown.getMappedRange());
        const values = job.isBits ? null : new Int32Array(stVal.getMappedRange());
        if (tile > 1) {
          comparison = compareTiles(baseN, n, job.variant === 'wgsl-1row',
            references.get(key), { yes, known, values });
        }
        if (job.returnOutputs) {
          outYesArr = yes.slice();
          outKnownArr = known.slice();
          outValArr = values ? values.slice() : new Int32Array(0);
          // The caller must independently validate this base output before claiming parity.
          if (tile === 1 && job.outFile) references.set(key, {
            yes: outYesArr, known: outKnownArr, values: values ? outValArr : null,
          });
        }
      }
      stYes.unmap();
      stKnown.unmap();
      if (!job.isBits) stVal.unmap();
    }

    if (job.returnOutputs && job.outFile) {
      const totalBytes = 16 + outYesArr.byteLength + outKnownArr.byteLength + outValArr.byteLength;
      const outBuf = new Uint8Array(totalBytes);
      const outHdr = new Uint32Array(outBuf.buffer, 0, 4);
      outHdr[0] = n; outHdr[1] = outYesArr.length; outHdr[2] = outKnownArr.length; outHdr[3] = outValArr.length;
      let off = 16;
      outBuf.set(new Uint8Array(outYesArr.buffer), off); off += outYesArr.byteLength;
      outBuf.set(new Uint8Array(outKnownArr.buffer), off); off += outKnownArr.byteLength;
      outBuf.set(new Uint8Array(outValArr.buffer), off);
      await fetch('/out/' + encodeURIComponent(job.outFile), { method: 'POST', body: outBuf });
    }

    // Bytes moved by kernel: input values + input valids + output planes (+ output values if col)
    const inBytes = k * (n * 4 + wstride * 4);
    const outBytes = outPlaneCount * 8 + (job.isBits ? 0 : n * 4);
    const totalBytesMoved = inBytes + outBytes;

    paramsBuf.destroy(); inValsBuf.destroy(); inValidBuf.destroy();
    outYesBuf.destroy(); outKnownBuf.destroy(); outValBuf.destroy();
    stYes.destroy(); stKnown.destroy(); stVal.destroy();
    if (querySet) { querySet.destroy(); resolveBuf.destroy(); readTsBuf.destroy(); }

    results.push({
      id: job.id,
      ok: true,
      n,
      wgX, wgY,
      bytesMoved: totalBytesMoved,
      gpuMsMedian: gpuSamples.length ? median(gpuSamples) : null,
      gpuMsMin: gpuSamples.length ? Math.min(...gpuSamples) : null,
      gpuMsMax: gpuSamples.length ? Math.max(...gpuSamples) : null,
      submitMsMedian: median(submitSamples),
      e2eMsMedian: median(e2eSamples),
      tileMatch: comparison ? comparison.mismatches === 0 : null,
      rowsChecked: comparison ? comparison.rowsChecked : null,
      mismatches: comparison ? comparison.mismatches : null,
      firstMismatch: comparison ? comparison.firstMismatch : null,
    });
  }
  device.destroy();
  return { adapterInfo, results };
};
</script></body></html>`;

async function main() {
  const manifestPath = process.argv[2];
  if (!manifestPath) {
    console.error('Usage: node run_webgpu.cjs manifest.json');
    process.exit(2);
  }
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
  const workDir = manifest.workDir;
  const pw = loadPlaywright();
  const exe = findBrowser();

  const srv = http.createServer((req, res) => {
    if (req.url === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html' });
      res.end(HTML);
      return;
    }
    if (req.url.startsWith('/bin/')) {
      const fn = decodeURIComponent(req.url.slice(5));
      const full = path.join(workDir, path.basename(fn));
      res.writeHead(200, { 'Content-Type': 'application/octet-stream' });
      fs.createReadStream(full).pipe(res);
      return;
    }
    if (req.url.startsWith('/out/') && req.method === 'POST') {
      const fn = decodeURIComponent(req.url.slice(5));
      const full = path.join(workDir, path.basename(fn));
      const chunks = [];
      req.on('data', c => chunks.push(c));
      req.on('end', () => {
        fs.writeFileSync(full, Buffer.concat(chunks));
        res.writeHead(200);
        res.end('ok');
      });
      return;
    }
    res.writeHead(404);
    res.end('not found');
  });

  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;

  const extraArgs = ['--no-sandbox', '--disable-gpu-sandbox', '--enable-unsafe-webgpu'];
  if (manifest.forceFallback) extraArgs.push('--enable-unsafe-swiftshader');

  const browser = await pw.chromium.launch({
    executablePath: exe,
    headless: true,
    args: extraArgs,
  });
  try {
    const page = await browser.newPage();
    page.on('pageerror', err => console.error('PAGEERROR:', err.message));
    await page.goto(`http://127.0.0.1:${port}/`);
    const out = await page.evaluate(async ({ jobs, opts }) => {
      return await window.runJobs(jobs, opts);
    }, { jobs: manifest.jobs, opts: { forceFallback: !!manifest.forceFallback } });
    fs.writeFileSync(manifest.resultFile, JSON.stringify(out, null, 2));
  } finally {
    await browser.close();
    srv.close();
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
