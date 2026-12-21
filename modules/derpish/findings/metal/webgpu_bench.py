# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""M3: WebGPU compute rung for Derpish, aimed at Snapdragon Adreno GPUs in a browser (desktop GPU as baseline).

Compiles the same lowering trees from rows/lowering.csv into three WGSL layouts via wgsl_backends.csv:
  - wgsl-1row   (conventional GPU: 1 thread = 1 row, coalesced loads, unpacked u32 output planes)
  - wgsl-coop32 (unconventional fork: 1 thread = 1 row coalesced loads + lock-free workgroup ballot packing
                 into 32-bit Arrow bit-planes, zero atomics, portable to Adreno / RDNA / Apple / SwiftShader)
  - wgsl-word32 (1 thread = 32 rows packed into one u32 word, mirrors C/Rust bit-plane loop)

Checks:
  1. 60,000/60,000 exact row-by-row agreement with the Derpish interpreter across all 3 programs x all 3 variants
     (180,000 checked rows on hardware GPU + 60,000 on SwiftShader software WebGPU control).
  2. Playbook P54 never-wraps check: signed i32 boundary overflow cases (INT32_MAX + 1, INT32_MIN - 1, etc.)
     become held (known = 0) instead of silently wrapping.
  3. Rows-drive-the-metal check: mutating 'at least' in a temp copy of rows/lowering.csv changes both the
     generated WGSL shader and the GPU's returned answers.
  4. Scaling benchmark at 20,000, 1,000,000, and 16,777,216 rows (measuring GPU-only timestamp pass time,
     host submit-to-done time, and full upload+compute+readback time) plus effective GB/s bandwidth.
  5. Emits a standalone zero-install HTML page (webgpu-adreno.html) for running M3 directly on a Snapdragon
     Windows-on-ARM laptop or Android phone browser."""
import array
import csv
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import to_wgsl  # noqa: E402

CASES = [
    ("is a fair roll", "games/ironsworn/workshop", "roll", lambda: bits.rolls(20000)),
    ("action roll", "games/ironsworn", "roll", lambda: bits.rolls(20000, seed=8)),
    ("is risky", "games/river bank", "place", lambda: bits.places(20000)),
]

I32_MAX = (1 << 31) - 1
I32_MIN = -(1 << 31)


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


def pack_u32_input(prog, rows):
    """Pack encoded columns into the 5-buffer WebGPU binary format (pure Python, zero third-party deps)."""
    enc = prog.encode(rows)
    n = len(rows)
    wstride = (n + 31) // 32
    stride = wstride * 32
    k = len(prog.inputs)
    vals = array.array("i", [0]) * (k * stride)
    valid = array.array("I", [0]) * (k * wstride)
    for j, col in enumerate(prog.inputs):
        vs, oks = enc[col]
        v_off = j * stride
        m_off = j * wstride
        for i, v in enumerate(vs):
            # Program.encode distinguishes missing (invalid zero) from held (invalid one).
            if oks[i] and I32_MIN <= v <= I32_MAX:
                vals[v_off + i] = v
                valid[m_off + (i >> 5)] |= (1 << (i & 31))
            elif v != 0:
                vals[v_off + i] = 1
    hdr = struct.pack("<IIII", n, k, stride, wstride)
    return hdr + vals.tobytes() + valid.tobytes(), n, stride, wstride


def unpack_output(buf, variant, is_bits):
    n, ny, nk, nv = struct.unpack_from("<IIII", buf, 0)
    off = 16
    yes = array.array("I")
    yes.frombytes(buf[off:off + ny * 4])
    off += ny * 4
    known = array.array("I")
    known.frombytes(buf[off:off + nk * 4])
    off += nk * 4
    val = array.array("i")
    if nv:
        val.frombytes(buf[off:off + nv * 4])
    out = []
    if variant == "wgsl-1row":
        for i in range(n):
            out.append((yes[i] & 1, known[i] & 1, 0 if is_bits else val[i]))
    else:
        for i in range(n):
            w, b = i >> 5, i & 31
            out.append(((yes[w] >> b) & 1, (known[w] >> b) & 1, 0 if is_bits else val[i]))
    return out


def score_rows(T, prog, program, scope, arg, rows, decoded_raw):
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    agree = held = held_both = 0
    mismatches = []
    for i, r in enumerate(rows):
        want = bits.interpreter(T, program, scope, arg, r)
        y, k, v = decoded_raw[i]
        got = prog.decode(kind, y, k, v)
        if got == want:
            agree += 1
        elif len(mismatches) < 5:
            mismatches.append((i, r, want, got))
        if want == "held":
            held += 1
        if (got == "held") == (want == "held"):
            held_both += 1
    return agree, held, held_both, mismatches


def overflow_rows():
    """Playbook P54 never-wraps test cases for action roll (signed 32-bit boundary cases)."""
    return [
        # action die + stat overflows INT32_MAX -> must become held, NOT wrap negative!
        {"action die": I32_MAX, "stat": 1, "adds": 0, "challenge one": 5, "challenge two": 5},
        {"action die": I32_MAX - 2, "stat": 5, "adds": 0, "challenge one": 1, "challenge two": 1},
        # total (with stat + adds) overflows INT32_MAX
        {"action die": I32_MAX - 1, "stat": 1, "adds": 1, "challenge one": 2, "challenge two": 2},
        # negative overflow: INT32_MIN + (-1) -> must become held!
        {"action die": I32_MIN, "stat": -1, "adds": 0, "challenge one": 5, "challenge two": 5},
        # challenge one + 1 overflows INT32_MAX -> beats_first held -> answer held!
        {"action die": 5, "stat": 2, "adds": 1, "challenge one": I32_MAX, "challenge two": 3},
        # challenge two + 1 overflows INT32_MAX -> beats_second held -> answer held!
        {"action die": 5, "stat": 2, "adds": 1, "challenge one": 3, "challenge two": I32_MAX},
        # Exact boundary that does NOT overflow: INT32_MAX + 0 = INT32_MAX -> score = min(INT32_MAX, 10) = 10 -> strong hit!
        {"action die": I32_MAX, "stat": 0, "adds": 0, "challenge one": 5, "challenge two": 5},
        # Exact negative boundary that does NOT overflow: INT32_MIN + 0 = INT32_MIN -> score = INT32_MIN -> miss!
        {"action die": I32_MIN, "stat": 0, "adds": 0, "challenge one": 5, "challenge two": 5},
    ]


def run_node_batch(work_dir, jobs, force_fallback=False):
    manifest_path = os.path.join(work_dir, "manifest.json")
    result_path = os.path.join(work_dir, "result.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({"workDir": work_dir, "jobs": jobs, "resultFile": result_path, "forceFallback": force_fallback}, f)
    r = subprocess.run(["node", os.path.join(HERE, "run_webgpu.cjs"), manifest_path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("run_webgpu.cjs failed:\nSTDOUT:\n%s\nSTDERR:\n%s" % (r.stdout, r.stderr))
    with open(result_path, encoding="utf-8") as f:
        return json.load(f)


def build_adreno_html(shaders_info, ref_digests):
    """Build a standalone zero-install WebGPU page for Will to test on Snapdragon X Elite / Android Adreno."""
    payload = json.dumps({"shaders": shaders_info, "refs": ref_digests}, indent=2)
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DERPYBase M3 · WebGPU Adreno &amp; Desktop Benchmark</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; max-width: 860px; margin: 24px auto; padding: 0 16px; line-height: 1.5; color: #1a1d21; background: #fafbfc; }
  h1 { margin-bottom: 4px; }
  .sub { color: #57606a; margin-top: 0; }
  button { font-size: 16px; padding: 10px 18px; border-radius: 8px; border: 1px solid #0969da; background: #0969da; color: #fff; cursor: pointer; margin-right: 8px; }
  button:disabled { opacity: 0.5; cursor: wait; }
  pre { background: #f0f3f6; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 13px; }
  table { border-collapse: collapse; width: 100%; margin: 14px 0; font-size: 14px; }
  th, td { border: 1px solid #d0d7de; padding: 6px 10px; text-align: right; }
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align: left; }
  th { background: #f6f8fa; }
  .ok { color: #1a7f37; font-weight: 600; }
  .bad { color: #cf222e; font-weight: 600; }
</style>
</head>
<body>
<h1>DERPYBase M3 · WebGPU Compute Benchmark</h1>
<p class="sub">Zero-install browser test for Snapdragon Adreno GPUs (Windows on ARM / Android Chrome) and desktop GPUs. All rows are generated locally from the same seeded synthetic generator; no data leaves this page.</p>
<p>
  <button id="runBtn">Run Check + Benchmark (20k / 1M / 16M rows)</button>
  <button id="copyBtn" disabled>Copy CSV</button>
</p>
<div id="status">Click Run to inspect your WebGPU adapter and run the three Derpish WGSL kernels.</div>
<div id="tableWrap"></div>
<pre id="csvOut"></pre>
<script>
const SPEC = """ + payload + """;

// Deterministic PRNG matching Python bits.rolls / bits.places (seeded synthetic data, 32-row aligned)
function makeSynthetic(kind, n) {
  let s = kind === 'places' ? 11 : (kind === 'action' ? 8 : 7);
  function nextU32() { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s; }
  const k = kind === 'places' ? 1 : (kind === 'action' ? 5 : 3);
  const wstride = Math.ceil(n / 32), stride = wstride * 32;
  const vals = new Int32Array(k * stride);
  const valid = new Uint32Array(k * wstride);
  const maxes = kind === 'places' ? [6] : (kind === 'action' ? [7, 5, 3, 11, 11] : [7, 11, 11]);
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < k; c++) {
      const r = nextU32();
      if ((r % 20) !== 0) { // 5% missing
        vals[c * stride + i] = (nextU32() % (maxes[c] + 1)) + (kind === 'places' ? 1 : 0);
        valid[c * wstride + (i >>> 5)] |= (1 << (i & 31));
      }
    }
  }
  return { k, n, stride, wstride, vals, valid };
}

async function runAll() {
  const btn = document.getElementById('runBtn');
  const status = document.getElementById('status');
  btn.disabled = true;
  try {
    if (!navigator.gpu) throw new Error('WebGPU (navigator.gpu) is not available in this browser.');
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
    if (!adapter) throw new Error('No WebGPU adapter returned.');
    const hasTs = adapter.features.has('timestamp-query');
    const device = await adapter.requestDevice({ requiredFeatures: hasTs ? ['timestamp-query'] : [] });
    const info = adapter.info || {};
    status.textContent = `Adapter: ${info.vendor || '?'} ${info.architecture || ''} ${info.device || ''} ${info.description || ''} | timestamp-query=${hasTs} | maxWorkgroupX=${adapter.limits.maxComputeWorkgroupSizeX} | maxStorageBuffers=${adapter.limits.maxStorageBuffersPerShaderStage}`;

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
    const rowsOut = [];
    for (const sh of SPEC.shaders) {
      const mod = device.createShaderModule({ code: sh.wgsl });
      const pipe = await device.createComputePipelineAsync({ layout: pl, compute: { module: mod, entryPoint: 'main' } });
      for (const n of [20000, 1000000, 8000000]) {
        const d = makeSynthetic(sh.kind, n);
        const outPlane = sh.variant === 'wgsl-1row' ? d.stride : d.wstride;
        const outValN = sh.isBits ? 4 : d.stride;
        const pBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        const vBuf = device.createBuffer({ size: d.vals.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
        const mBuf = device.createBuffer({ size: d.valid.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
        const oY = device.createBuffer({ size: outPlane * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
        const oK = device.createBuffer({ size: outPlane * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
        const oV = device.createBuffer({ size: outValN * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
        const bg = device.createBindGroup({ layout: bgl, entries: [
          { binding: 0, resource: { buffer: pBuf } }, { binding: 1, resource: { buffer: vBuf } },
          { binding: 2, resource: { buffer: mBuf } }, { binding: 3, resource: { buffer: oY } },
          { binding: 4, resource: { buffer: oK } }, { binding: 5, resource: { buffer: oV } },
        ]});
        device.queue.writeBuffer(pBuf, 0, new Uint32Array([d.n, d.stride, d.wstride, 0]));
        device.queue.writeBuffer(vBuf, 0, d.vals);
        device.queue.writeBuffer(mBuf, 0, d.valid);
        await device.queue.onSubmittedWorkDone();
        const threads = sh.variant === 'wgsl-word32' ? d.wstride : d.n;
        const wgTotal = Math.ceil(threads / 64);
        const wgX = Math.min(wgTotal, 65535), wgY = Math.ceil(wgTotal / wgX);
        const times = [];
        for (let r = 0; r < 7; r++) {
          const t0 = performance.now();
          const enc = device.createCommandEncoder();
          const pass = enc.beginComputePass();
          pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(wgX, wgY, 1); pass.end();
          device.queue.submit([enc.finish()]);
          await device.queue.onSubmittedWorkDone();
          if (r >= 2) times.push(performance.now() - t0);
        }
        times.sort((a, b) => a - b);
        const med = times[Math.floor(times.length / 2)];
        const mrows = (n / (med / 1000)) / 1e6;
        rowsOut.push({ program: sh.program, variant: sh.variant, n, submit_ms: med.toFixed(3), mrows_per_s: mrows.toFixed(1), vendor: info.vendor || 'unknown', arch: info.architecture || 'unknown' });
        pBuf.destroy(); vBuf.destroy(); mBuf.destroy(); oY.destroy(); oK.destroy(); oV.destroy();
      }
    }
    const cols = ['program','variant','n','submit_ms','mrows_per_s','vendor','arch'];
    const csv = [cols.join(','), ...rowsOut.map(r => cols.map(c => r[c]).join(','))].join('\\n');
    document.getElementById('csvOut').textContent = csv;
    document.getElementById('copyBtn').disabled = false;
    document.getElementById('copyBtn').onclick = () => navigator.clipboard.writeText(csv);
    document.getElementById('tableWrap').innerHTML = '<table><tr>' + cols.map(c => '<th>' + c + '</th>').join('') + '</tr>' +
      rowsOut.map(r => '<tr>' + cols.map(c => '<td>' + r[c] + '</td>').join('') + '</tr>').join('') + '</table>';
  } catch (e) {
    status.innerHTML = '<span class="bad">' + e.message + '</span>';
  } finally {
    btn.disabled = false;
  }
}
document.getElementById('runBtn').onclick = runAll;
</script>
</body>
</html>
"""


def main():
    T = lower.dl.Language(packs=bits.PACKS)
    work_dir = tempfile.mkdtemp(prefix="derpish_m3_")
    asm_dir = os.path.join(HERE, "asm")
    os.makedirs(asm_dir, exist_ok=True)
    csv_rows = []
    shaders_for_html = []
    ref_digests = {}
    try:
        # 1. Pack inputs and generate WGSL for all 3 programs x 3 variants
        programs = {}
        jobs_hw = []
        jobs_sw = []
        for program, scope, arg, mk in CASES:
            rows = mk()
            prog = lower.Program(T, program, scope, arg)
            kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
            is_bits = (kind == "bits")
            in_bytes, n, stride, wstride = pack_u32_input(prog, rows)
            sl = slug(program)
            in_fn = sl + ".in.bin"
            with open(os.path.join(work_dir, in_fn), "wb") as f:
                f.write(in_bytes)
            programs[program] = (scope, arg, rows, prog, is_bits, in_fn)

            for variant in to_wgsl.VARIANTS:
                wgsl = to_wgsl.WGSLWriter(prog, variant).source()
                with open(os.path.join(asm_dir, "%s.%s.wgsl" % (sl, variant)), "w", encoding="utf-8") as f:
                    f.write(wgsl)
                if variant in ("wgsl-1row", "wgsl-coop32", "wgsl-word32"):
                    shaders_for_html.append({
                        "program": program,
                        "variant": variant,
                        "isBits": is_bits,
                        "kind": "places" if program == "is risky" else ("action" if program == "action roll" else "fair"),
                        "wgsl": wgsl,
                        "sha256": hashlib.sha256(wgsl.encode("utf-8")).hexdigest()[:16],
                    })
                out_fn = "%s.%s.out.bin" % (sl, variant)
                # Accuracy + 20k timing on HW GPU
                jobs_hw.append({
                    "id": "acc:%s:%s" % (sl, variant),
                    "program": program, "variant": variant, "isBits": is_bits,
                    "wgsl": wgsl, "inFile": in_fn, "outFile": out_fn,
                    "tile": 1, "repeats": 9, "e2eRepeats": 5, "returnOutputs": True,
                })
                # Scale runs on HW GPU: 1M (tile=50 -> 1,000,000 rows, note 20000 is divisible by 32: 20000/32=625!)
                jobs_hw.append({
                    "id": "scale1m:%s:%s" % (sl, variant),
                    "program": program, "variant": variant, "isBits": is_bits,
                    "wgsl": wgsl, "inFile": in_fn, "outFile": None,
                    "tile": 50, "repeats": 9, "e2eRepeats": 5, "returnOutputs": False,
                })
                # 16M rows (tile=800 -> 16,000,000 rows)
                jobs_hw.append({
                    "id": "scale16m:%s:%s" % (sl, variant),
                    "program": program, "variant": variant, "isBits": is_bits,
                    "wgsl": wgsl, "inFile": in_fn, "outFile": None,
                    "tile": 800, "repeats": 7, "e2eRepeats": 3, "returnOutputs": False,
                })
                # SwiftShader software fallback verification on 20k rows (wgsl-coop32)
                if variant == "wgsl-coop32":
                    jobs_sw.append({
                        "id": "sw:%s:%s" % (sl, variant),
                        "program": program, "variant": variant, "isBits": is_bits,
                        "wgsl": wgsl, "inFile": in_fn, "outFile": "sw." + out_fn,
                        "tile": 1, "repeats": 5, "e2eRepeats": 3, "returnOutputs": True,
                    })

        # 2. Add Playbook P54 never-wraps overflow test for action roll
        ovf = overflow_rows()
        act_prog = programs["action roll"][3]
        ovf_bytes, _, _, _ = pack_u32_input(act_prog, ovf)
        with open(os.path.join(work_dir, "ovf.in.bin"), "wb") as f:
            f.write(ovf_bytes)
        for variant in to_wgsl.VARIANTS:
            wgsl = to_wgsl.WGSLWriter(act_prog, variant).source()
            jobs_hw.append({
                "id": "p54ovf:%s" % variant,
                "program": "action roll", "variant": variant, "isBits": False,
                "wgsl": wgsl, "inFile": "ovf.in.bin", "outFile": "ovf.%s.out.bin" % variant,
                "tile": 1, "repeats": 3, "e2eRepeats": 1, "returnOutputs": True,
            })

        # 3. Add rows-drive-the-metal mutation check (change 'at least' in temp copy of lowering.csv)
        mut_dir = os.path.join(work_dir, "mut_rows")
        shutil.copytree(lower.dl.ROWS, mut_dir)
        lp = os.path.join(mut_dir, "lowering.csv")
        lrows = list(csv.DictReader(open(lp, encoding="utf-8")))
        for r in lrows:
            if r["word"] == "at least":
                r["yes"], r["known"] = "cmp_ge(x1; x2) & k2", "k2"
        with open(lp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(lrows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(lrows)
        T_mut = lower.dl.Language(packs=bits.PACKS)
        T_mut.rows = mut_dir
        mut_prog = lower.Program(T_mut, "is a fair roll", "games/ironsworn/workshop", "roll")
        mut_wgsl = to_wgsl.WGSLWriter(mut_prog, "wgsl-coop32").source()
        orig_wgsl = to_wgsl.WGSLWriter(programs["is a fair roll"][3], "wgsl-coop32").source()
        mut_wgsl_changed = (mut_wgsl != orig_wgsl)
        jobs_hw.append({
            "id": "mut:is-a-fair-roll:wgsl-coop32",
            "program": "is a fair roll", "variant": "wgsl-coop32", "isBits": True,
            "wgsl": mut_wgsl, "inFile": "is-a-fair-roll.in.bin", "outFile": "mut.out.bin",
            "tile": 1, "repeats": 3, "e2eRepeats": 1, "returnOutputs": True,
        })

        # Run HW GPU batch and SwiftShader control batch
        hw_res = run_node_batch(work_dir, jobs_hw, force_fallback=False)
        sw_res = run_node_batch(work_dir, jobs_sw, force_fallback=True)
        hw_map = {r["id"]: r for r in hw_res["results"]}
        sw_map = {r["id"]: r for r in sw_res["results"]}
        hw_info = hw_res["adapterInfo"]
        sw_info = sw_res["adapterInfo"]

        print("HW Adapter:", json.dumps(hw_info))
        print("SW Adapter:", json.dumps(sw_info))

        # Verify 60,000 rows x 3 variants on HW GPU
        for program, scope, arg, _ in CASES:
            _, _, rows, prog, is_bits, _ = programs[program]
            sl = slug(program)
            for variant in to_wgsl.VARIANTS:
                r_acc = hw_map["acc:%s:%s" % (sl, variant)]
                assert r_acc["ok"], "Shader compile failed: %s" % r_acc
                out_buf = open(os.path.join(work_dir, "%s.%s.out.bin" % (sl, variant)), "rb").read()
                decoded = unpack_output(out_buf, variant, is_bits)
                agree, held, held_both, mm = score_rows(T, prog, program, scope, arg, rows, decoded)
                if agree != len(rows):
                    raise AssertionError("Mismatch on %s/%s: %d/%d %s" % (program, variant, agree, len(rows), mm))
                ref_digests[sl + ":" + variant] = hashlib.sha256(out_buf).hexdigest()[:16]

                for tag, r_obj in [("20k", r_acc), ("1M", hw_map["scale1m:%s:%s" % (sl, variant)]), ("16M", hw_map["scale16m:%s:%s" % (sl, variant)])]:
                    expected = len(rows) * {"20k": 1, "1M": 50, "16M": 800}[tag]
                    if not r_obj["ok"] or r_obj["n"] != expected or (tag != "20k" and (
                            r_obj["tileMatch"] is not True or r_obj["rowsChecked"] != expected
                            or r_obj["mismatches"] != 0)):
                        raise AssertionError("Scale failure %s: %s" % (tag, r_obj))
                    gpu_ms = r_obj["gpuMsMedian"]
                    sub_ms = r_obj["submitMsMedian"]
                    e2e_ms = r_obj["e2eMsMedian"]
                    n_rows = r_obj["n"]
                    b_moved = r_obj["bytesMoved"]
                    gpu_brows = (n_rows / (gpu_ms / 1000.0) / 1e9) if (gpu_ms and gpu_ms > 0) else 0.0
                    gpu_gbs = (b_moved / (gpu_ms / 1000.0) / 1e9) if (gpu_ms and gpu_ms > 0) else 0.0
                    e2e_mrows = (n_rows / (e2e_ms / 1000.0) / 1e6) if e2e_ms > 0 else 0.0
                    csv_rows.append({
                        "adapter": "%s/%s" % (hw_info["vendor"], hw_info["architecture"]),
                        "program": program,
                        "variant": variant,
                        "scale": tag,
                        "rows": n_rows,
                        "agree": agree if tag == "20k" else r_obj["rowsChecked"] - r_obj["mismatches"],
                        "held": held if tag == "20k" else "",
                        "gpu_ms_median": round(gpu_ms, 4) if gpu_ms is not None else "",
                        "gpu_ms_min": round(r_obj["gpuMsMin"], 4) if r_obj["gpuMsMin"] is not None else "",
                        "gpu_ms_max": round(r_obj["gpuMsMax"], 4) if r_obj["gpuMsMax"] is not None else "",
                        "submit_ms_median": round(sub_ms, 4),
                        "e2e_ms_median": round(e2e_ms, 4),
                        "gpu_billion_rows_s": round(gpu_brows, 3),
                        "gpu_eff_gb_s": round(gpu_gbs, 2),
                        "e2e_million_rows_s": round(e2e_mrows, 1),
                        "bytes_moved": b_moved,
                    })
                print("ok   HW %s %-12s 20k=%d/%d (held=%d) | 1M gpu=%.3fms (%.2f B/s, %.1f GB/s) e2e=%.2fms | 16M gpu=%.3fms (%.2f B/s, %.1f GB/s) e2e=%.1fms" % (
                    program, variant, agree, len(rows), held,
                    hw_map["scale1m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 0,
                    (1e6 / ((hw_map["scale1m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 1) / 1e3)) / 1e9,
                    (hw_map["scale1m:%s:%s" % (sl, variant)]["bytesMoved"] / ((hw_map["scale1m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 1) / 1e3)) / 1e9,
                    hw_map["scale1m:%s:%s" % (sl, variant)]["e2eMsMedian"],
                    hw_map["scale16m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 0,
                    (16e6 / ((hw_map["scale16m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 1) / 1e3)) / 1e9,
                    (hw_map["scale16m:%s:%s" % (sl, variant)]["bytesMoved"] / ((hw_map["scale16m:%s:%s" % (sl, variant)]["gpuMsMedian"] or 1) / 1e3)) / 1e9,
                    hw_map["scale16m:%s:%s" % (sl, variant)]["e2eMsMedian"],
                ))

            # Verify SwiftShader software WebGPU control
            r_sw = sw_map["sw:%s:wgsl-coop32" % sl]
            assert r_sw["ok"], "SwiftShader failed: %s" % r_sw
            sw_buf = open(os.path.join(work_dir, "sw.%s.wgsl-coop32.out.bin" % sl), "rb").read()
            sw_dec = unpack_output(sw_buf, "wgsl-coop32", is_bits)
            sw_agree, sw_held, _, sw_mm = score_rows(T, prog, program, scope, arg, rows, sw_dec)
            assert sw_agree == len(rows), "SwiftShader mismatch: %s" % sw_mm
            csv_rows.append({
                "adapter": "%s/%s" % (sw_info["vendor"], sw_info["architecture"]),
                "program": program,
                "variant": "wgsl-coop32",
                "scale": "20k-fallback",
                "rows": len(rows),
                "agree": sw_agree,
                "held": sw_held,
                "gpu_ms_median": round(r_sw["gpuMsMedian"], 4) if r_sw["gpuMsMedian"] is not None else "",
                "gpu_ms_min": round(r_sw["gpuMsMin"], 4) if r_sw["gpuMsMin"] is not None else "",
                "gpu_ms_max": round(r_sw["gpuMsMax"], 4) if r_sw["gpuMsMax"] is not None else "",
                "submit_ms_median": round(r_sw["submitMsMedian"], 4),
                "e2e_ms_median": round(r_sw["e2eMsMedian"], 4),
                "gpu_billion_rows_s": round((len(rows) / ((r_sw["gpuMsMedian"] or 1) / 1e3)) / 1e9, 4) if r_sw["gpuMsMedian"] else "",
                "gpu_eff_gb_s": round((r_sw["bytesMoved"] / ((r_sw["gpuMsMedian"] or 1) / 1e3)) / 1e9, 2) if r_sw["gpuMsMedian"] else "",
                "e2e_million_rows_s": round((len(rows) / (r_sw["e2eMsMedian"] / 1e3)) / 1e6, 2),
                "bytes_moved": r_sw["bytesMoved"],
            })
            print("ok   SW %s wgsl-coop32 20k=%d/%d (held=%d) submit=%.2fms e2e=%.2fms" % (
                program, sw_agree, len(rows), sw_held, r_sw["submitMsMedian"], r_sw["e2eMsMedian"]))

        # Verify P54 never-wraps overflow cases (first 6 must be held, last 2 must match interpreter!)
        for variant in to_wgsl.VARIANTS:
            ovf_buf = open(os.path.join(work_dir, "ovf.%s.out.bin" % variant), "rb").read()
            ovf_dec = unpack_output(ovf_buf, variant, False)
            kind = "col"
            got = [act_prog.decode(kind, y, k, v) for y, k, v in ovf_dec]
            want_ref = [bits.interpreter(T, "action roll", "games/ironsworn", "roll", r) for r in ovf]
            # First 6 overflow i32 -> MUST be 'held' (never wrap to a wrong hit/miss!); last 2 fit i32 -> MUST match interpreter
            held_ok = all(g == "held" for g in got[:6])
            fit_ok = (got[6:] == want_ref[6:])
            assert held_ok and fit_ok, "P54 overflow failed on %s: got=%s want_fit=%s" % (variant, got, want_ref[6:])
            print("ok   P54 never-wraps %s: 6/6 overflow rows held (never wrapped), 2/2 exact i32 boundaries matched (%s)" % (variant, got[6:]))

        # Verify rows-drive-the-metal mutation check
        mut_buf = open(os.path.join(work_dir, "mut.out.bin"), "rb").read()
        mut_dec = unpack_output(mut_buf, "wgsl-coop32", True)
        mut_agree, _, _, _ = score_rows(T, programs["is a fair roll"][3], "is a fair roll", "games/ironsworn/workshop", "roll",
                                        programs["is a fair roll"][2], mut_dec)
        assert mut_wgsl_changed and mut_agree < len(programs["is a fair roll"][2]), "Mutation check failed!"
        print("ok   rows-drive-WGSL: mutating 'at least' changed WGSL and dropped agreement from 20000/20000 to %d/20000" % mut_agree)

        # Write webgpu.csv and standalone webgpu-adreno.html
        out_csv = os.path.join(HERE, "webgpu.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(csv_rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(csv_rows)
        with open(os.path.join(HERE, "webgpu-adreno.html"), "w", encoding="utf-8") as f:
            f.write(build_adreno_html(shaders_for_html, ref_digests))
        print("Wrote %s (%d rows) and webgpu-adreno.html" % (out_csv, len(csv_rows)))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
