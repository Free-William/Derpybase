// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Headless browser WebNN runner for M8 (NPU / GPU / CPU fit test: Derpish int8 tensor planes + Pip small models).
// Usage: node run_webnn.cjs manifest.json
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
<html><head><meta charset="utf-8"><title>DERPYBase M8 WebNN Runner</title></head>
<body><script>
function typedArrayFor(dtype, buf, byteOffset, length) {
  if (dtype === 'int8') return new Int8Array(buf, byteOffset, length);
  if (dtype === 'uint8') return new Uint8Array(buf, byteOffset, length);
  if (dtype === 'int32') return new Int32Array(buf, byteOffset, length);
  if (dtype === 'float32') return new Float32Array(buf, byteOffset, length);
  throw new Error('Unsupported dtype: ' + dtype);
}

function makeTypedArray(dtype, vals) {
  if (dtype === 'int8') return new Int8Array(vals);
  if (dtype === 'uint8') return new Uint8Array(vals);
  if (dtype === 'int32') return new Int32Array(vals);
  if (dtype === 'float32') return new Float32Array(vals);
  throw new Error('Unsupported dtype: ' + dtype);
}

function median(arr) {
  const s = [...arr].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

function buildDerpishElemGraph(builder, ir, N) {
  const env = {};
  for (const inp of ir.inputs) {
    env[inp.name] = builder.input(inp.name, { dataType: inp.dtype, shape: [N] });
  }
  for (const [cname, c] of Object.entries(ir.consts)) {
    env[cname] = builder.constant({ dataType: c.dtype, shape: c.dims }, makeTypedArray(c.dtype, c.values));
  }
  for (const op of ir.ops) {
    const a = env[op.inputs[0]];
    const b = op.inputs.length > 1 ? env[op.inputs[1]] : null;
    const c = op.inputs.length > 2 ? env[op.inputs[2]] : null;
    if (op.op === 'Cast') env[op.output] = builder.cast(a, op.attrs.to);
    else if (op.op === 'Add') env[op.output] = builder.add(a, b);
    else if (op.op === 'Sub') env[op.output] = builder.sub(a, b);
    else if (op.op === 'Min') env[op.output] = builder.min(a, b);
    else if (op.op === 'GreaterOrEqual') env[op.output] = builder.greaterOrEqual(a, b);
    else if (op.op === 'Equal') env[op.output] = builder.equal(a, b);
    else if (op.op === 'And') env[op.output] = builder.logicalAnd(a, b);
    else if (op.op === 'Or') env[op.output] = builder.logicalOr(a, b);
    else if (op.op === 'Not') env[op.output] = builder.logicalNot(a);
    else if (op.op === 'Where') env[op.output] = builder.where(a, b, c);
    else throw new Error('Unknown op: ' + op.op);
  }
  const outs = {};
  for (const o of ir.outputs) outs[o.name] = env[o.src];
  return outs;
}

function buildFairRollMatmulGraph(builder, N) {
  const X_q = builder.input('X_q', { dataType: 'int8', shape: [N, 3] });
  const V_u8 = builder.input('V_u8', { dataType: 'uint8', shape: [N, 3] });
  const W_q = builder.constant({ dataType: 'int8', shape: [3, 6] }, new Int8Array([
    1, -1, 0, 0, 0, 0,
    0, 0, 1, -1, 0, 0,
    0, 0, 0, 0, 1, -1,
  ]));
  const s1 = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([1.0]));
  const zp0 = builder.constant({ dataType: 'int8', shape: [1, 1] }, new Int8Array([0]));
  const B = builder.constant({ dataType: 'float32', shape: [1, 6] }, new Float32Array([-1, 6, -1, 10, -1, 10]));
  const zeroF = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([0]));
  const pairW = builder.constant({ dataType: 'float32', shape: [6, 3] }, new Float32Array([
    1,0,0, 1,0,0, 0,1,0, 0,1,0, 0,0,1, 0,0,1
  ]));
  const twoF = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([2]));
  const oneF = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([1]));
  const e0 = builder.constant({ dataType: 'float32', shape: [3, 1] }, new Float32Array([1, 0, 0]));
  const e1 = builder.constant({ dataType: 'float32', shape: [3, 1] }, new Float32Array([0, 1, 0]));
  const e2 = builder.constant({ dataType: 'float32', shape: [3, 1] }, new Float32Array([0, 0, 1]));

  const X_f = builder.dequantizeLinear(X_q, s1, zp0);
  const W_f = builder.dequantizeLinear(W_q, s1, zp0);
  const mm = builder.matmul(X_f, W_f);
  const shifted = builder.add(mm, B);
  const chk_f = builder.cast(builder.greaterOrEqual(shifted, zeroF), 'float32');
  const die_sum = builder.matmul(chk_f, pairW);
  const die_in_f = builder.cast(builder.greaterOrEqual(die_sum, twoF), 'float32');
  const V_f = builder.cast(V_u8, 'float32');
  const k_ok = builder.mul(V_f, die_in_f);
  const k_bad = builder.mul(V_f, builder.sub(oneF, die_in_f));
  const y_d = builder.matmul(k_ok, e0);
  const y_1 = builder.matmul(k_ok, e1);
  const y_2 = builder.matmul(k_ok, e2);
  const b_d = builder.matmul(k_bad, e0);
  const b_1 = builder.matmul(k_bad, e1);
  const b_2 = builder.matmul(k_bad, e2);
  const yd1 = builder.mul(y_d, y_1);
  const yes_f = builder.mul(yd1, y_2);
  const kf = builder.add(builder.add(b_d, builder.mul(y_d, b_1)), builder.mul(yd1, b_2));
  const known_f = builder.add(yes_f, kf);
  return {
    out_known: builder.cast(known_f, 'uint8'),
    out_yes: builder.cast(yes_f, 'uint8'),
  };
}

function buildQuantLinearGraph(builder, spec, batchN) {
  const X = builder.input('X', { dataType: 'float32', shape: [batchN, spec.inDim] });
  const W_q = builder.constant({ dataType: 'int8', shape: [spec.inDim, spec.outDim] }, new Int8Array(spec.w_i8));
  const s = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([spec.wScale]));
  const zp = builder.constant({ dataType: 'int8', shape: [1, 1] }, new Int8Array([0]));
  const B = builder.constant({ dataType: 'float32', shape: [1, spec.outDim] }, new Float32Array(spec.bias));
  const W_f = builder.dequantizeLinear(W_q, s, zp);
  const Y = builder.add(builder.matmul(X, W_f), B);
  return { Y };
}

function buildPipFFNGraph(builder, spec, seqLen) {
  const d = spec.dModel, ff = spec.dFF;
  const X = builder.input('X', { dataType: 'float32', shape: [seqLen, d] });
  // Deterministic int8 weights generated in JS (seeded LCG matching Python)
  let st = 42 >>> 0;
  function fillI8(len) {
    const a = new Int8Array(len);
    for (let i = 0; i < len; i++) {
      st = (Math.imul(st, 1664525) + 1013904223) >>> 0;
      a[i] = ((st >>> 24) % 121) - 60;
    }
    return a;
  }
  const W1_q = builder.constant({ dataType: 'int8', shape: [d, ff] }, fillI8(d * ff));
  const W2_q = builder.constant({ dataType: 'int8', shape: [ff, d] }, fillI8(ff * d));
  const s = builder.constant({ dataType: 'float32', shape: [1, 1] }, new Float32Array([0.01]));
  const zp = builder.constant({ dataType: 'int8', shape: [1, 1] }, new Int8Array([0]));
  const W1_f = builder.dequantizeLinear(W1_q, s, zp);
  const h1 = builder.relu(builder.matmul(X, W1_f));
  const W2_f = builder.dequantizeLinear(W2_q, s, zp);
  const Y = builder.matmul(h1, W2_f);
  return { Y };
}

window.runWebNNSuite = async function(manifest) {
  if (!navigator.ml) throw new Error('navigator.ml (WebNN) not available');
  const results = [];
  for (const dev of manifest.devices) {
    let ctx;
    try {
      ctx = await navigator.ml.createContext({ deviceType: dev });
    } catch (e) {
      results.push({ device: dev, contextError: String(e) });
      continue;
    }
    for (const job of manifest.jobs) {
      if (job.devices && !job.devices.includes(dev)) continue;
      try {
        const tBuild0 = performance.now();
        const builder = new MLGraphBuilder(ctx);
        let graphOutputs;
        if (job.kind === 'derpish-elem') {
          graphOutputs = buildDerpishElemGraph(builder, job.ir, job.n);
        } else if (job.kind === 'fair-matmul') {
          graphOutputs = buildFairRollMatmulGraph(builder, job.n);
        } else if (job.kind === 'pip-router') {
          graphOutputs = buildQuantLinearGraph(builder, job.spec, job.n);
        } else if (job.kind === 'pip-ffn') {
          graphOutputs = buildPipFFNGraph(builder, job.spec, job.n);
        } else {
          throw new Error('Unknown job kind: ' + job.kind);
        }
        const graph = await builder.build(graphOutputs);
        const buildMs = performance.now() - tBuild0;

        const inTensors = {};
        const inData = {};
        if (job.kind === 'derpish-elem') {
          const resp = await fetch('/bin/' + encodeURIComponent(job.inFile));
          const raw = await resp.arrayBuffer();
          const hdr = new Uint32Array(raw, 0, 2);
          const baseN = hdr[0], k = hdr[1];
          const tile = job.n / baseN;
          let off = 8;
          for (let j = 0; j < k; j++) {
            const baseV = new Int8Array(raw, off, baseN); off += baseN;
            const baseM = new Uint8Array(raw, off, baseN); off += baseN;
            let vv = baseV, mm = baseM;
            if (tile > 1) {
              vv = new Int8Array(job.n);
              mm = new Uint8Array(job.n);
              for (let t = 0; t < tile; t++) {
                vv.set(baseV, t * baseN);
                mm.set(baseM, t * baseN);
              }
            }
            inData['in_' + j] = vv;
            inData['valid_' + j] = mm;
            inTensors['in_' + j] = await ctx.createTensor({ dataType: 'int8', shape: [job.n], writable: true });
            inTensors['valid_' + j] = await ctx.createTensor({ dataType: 'uint8', shape: [job.n], writable: true });
            ctx.writeTensor(inTensors['in_' + j], vv);
            ctx.writeTensor(inTensors['valid_' + j], mm);
          }
        } else if (job.kind === 'fair-matmul') {
          const resp = await fetch('/bin/' + encodeURIComponent(job.inFile));
          const raw = await resp.arrayBuffer();
          const hdr = new Uint32Array(raw, 0, 2);
          const baseN = hdr[0];
          const tile = job.n / baseN;
          let off = 8;
          const colsV = [], colsM = [];
          for (let j = 0; j < 3; j++) {
            colsV.push(new Int8Array(raw, off, baseN)); off += baseN;
            colsM.push(new Uint8Array(raw, off, baseN)); off += baseN;
          }
          const X = new Int8Array(job.n * 3);
          const V = new Uint8Array(job.n * 3);
          for (let i = 0; i < baseN; i++) {
            X[i * 3] = colsV[0][i]; X[i * 3 + 1] = colsV[1][i]; X[i * 3 + 2] = colsV[2][i];
            V[i * 3] = colsM[0][i]; V[i * 3 + 1] = colsM[1][i]; V[i * 3 + 2] = colsM[2][i];
          }
          for (let t = 1; t < tile; t++) {
            X.set(X.subarray(0, baseN * 3), t * baseN * 3);
            V.set(V.subarray(0, baseN * 3), t * baseN * 3);
          }
          inTensors.X_q = await ctx.createTensor({ dataType: 'int8', shape: [job.n, 3], writable: true });
          inTensors.V_u8 = await ctx.createTensor({ dataType: 'uint8', shape: [job.n, 3], writable: true });
          ctx.writeTensor(inTensors.X_q, X);
          ctx.writeTensor(inTensors.V_u8, V);
        } else if (job.kind === 'pip-router') {
          const X = new Float32Array(job.spec.xFlat);
          inTensors.X = await ctx.createTensor({ dataType: 'float32', shape: [job.n, job.spec.inDim], writable: true });
          ctx.writeTensor(inTensors.X, X);
        } else if (job.kind === 'pip-ffn') {
          const X = new Float32Array(job.n * job.spec.dModel);
          for (let i = 0; i < X.length; i++) X[i] = ((i % 17) - 8) * 0.1;
          inTensors.X = await ctx.createTensor({ dataType: 'float32', shape: [job.n, job.spec.dModel], writable: true });
          ctx.writeTensor(inTensors.X, X);
        }

        const outTensors = {};
        if (job.kind === 'derpish-elem') {
          for (const o of job.ir.outputs) {
            outTensors[o.name] = await ctx.createTensor({ dataType: o.dtype, shape: [job.n], readable: true });
          }
        } else if (job.kind === 'fair-matmul') {
          outTensors.out_known = await ctx.createTensor({ dataType: 'uint8', shape: [job.n, 1], readable: true });
          outTensors.out_yes = await ctx.createTensor({ dataType: 'uint8', shape: [job.n, 1], readable: true });
        } else if (job.kind === 'pip-router') {
          outTensors.Y = await ctx.createTensor({ dataType: 'float32', shape: [job.n, job.spec.outDim], readable: true });
        } else if (job.kind === 'pip-ffn') {
          outTensors.Y = await ctx.createTensor({ dataType: 'float32', shape: [job.n, job.spec.dModel], readable: true });
        }

        // Warmup
        for (let w = 0; w < 2; w++) {
          ctx.dispatch(graph, inTensors, outTensors);
          await ctx.readTensor(Object.values(outTensors)[0]);
        }

        // Timed runs (dispatch + readTensor synchronization)
        const reps = job.repeats || 7;
        const times = [];
        let lastOuts = {};
        for (let r = 0; r < reps; r++) {
          const t0 = performance.now();
          ctx.dispatch(graph, inTensors, outTensors);
          const keys = Object.keys(outTensors);
          const bufs = await Promise.all(keys.map(k => ctx.readTensor(outTensors[k])));
          times.push(performance.now() - t0);
          if (r === reps - 1) {
            keys.forEach((k, idx) => { lastOuts[k] = bufs[idx]; });
          }
        }

        if (job.returnOutputs && job.outFile && dev === manifest.verifyDevice) {
          if (job.kind === 'derpish-elem' || job.kind === 'fair-matmul') {
            const kBuf = new Uint8Array(lastOuts.out_known);
            const yBuf = lastOuts.out_yes ? new Uint8Array(lastOuts.out_yes) : new Uint8Array(0);
            const vBuf = lastOuts.out_val ? new Uint8Array(lastOuts.out_val) : new Uint8Array(0);
            const total = 16 + kBuf.byteLength + yBuf.byteLength + vBuf.byteLength;
            const packed = new Uint8Array(total);
            new Uint32Array(packed.buffer, 0, 4).set([job.n, kBuf.byteLength, yBuf.byteLength, vBuf.byteLength]);
            let off = 16;
            packed.set(kBuf, off); off += kBuf.byteLength;
            packed.set(yBuf, off); off += yBuf.byteLength;
            packed.set(vBuf, off);
            await fetch('/out/' + encodeURIComponent(job.outFile), { method: 'POST', body: packed });
          } else if (job.kind === 'pip-router') {
            await fetch('/out/' + encodeURIComponent(job.outFile), { method: 'POST', body: new Uint8Array(lastOuts.Y) });
          }
        }

        // Release tensors
        Object.values(inTensors).forEach(t => t.destroy());
        Object.values(outTensors).forEach(t => t.destroy());
        graph.destroy();

        results.push({
          id: job.id,
          device: dev,
          ok: true,
          n: job.n,
          buildMs: Number(buildMs.toFixed(3)),
          msMedian: Number(median(times).toFixed(4)),
          msMin: Number(Math.min(...times).toFixed(4)),
          msMax: Number(Math.max(...times).toFixed(4)),
        });
      } catch (e) {
        results.push({ id: job.id, device: dev, ok: false, error: String(e) });
      }
    }
    ctx.destroy();
  }
  return results;
};
</script></body></html>`;

async function main() {
  const manifestPath = process.argv[2];
  if (!manifestPath) {
    console.error('Usage: node run_webnn.cjs manifest.json');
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
      res.writeHead(200, { 'Content-Type': 'application/octet-stream' });
      fs.createReadStream(path.join(workDir, path.basename(fn))).pipe(res);
      return;
    }
    if (req.url.startsWith('/out/') && req.method === 'POST') {
      const fn = decodeURIComponent(req.url.slice(5));
      const chunks = [];
      req.on('data', c => chunks.push(c));
      req.on('end', () => {
        fs.writeFileSync(path.join(workDir, path.basename(fn)), Buffer.concat(chunks));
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

  const browser = await pw.chromium.launch({
    executablePath: exe,
    headless: true,
    args: ['--no-sandbox', '--disable-gpu-sandbox', '--enable-features=WebMachineLearningNeuralNetwork'],
  });
  try {
    const page = await browser.newPage();
    page.on('pageerror', err => console.error('PAGEERROR:', err.message));
    await page.goto(`http://127.0.0.1:${port}/`);
    const out = await page.evaluate(async (m) => await window.runWebNNSuite(m), manifest);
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
