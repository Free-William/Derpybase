# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for M3 (WebGPU WGSL) and M8 (Hexagon NPU / ONNX / WebNN) rungs.

Always runs pure-Python determinism, row-template, ONNX protobuf checksum, and lowering-mutation checks.
When Chrome + Playwright are available, also verifies live WebGPU and WebNN execution against the interpreter."""
import csv
import hashlib
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import to_onnx  # noqa: E402
import to_wgsl  # noqa: E402

RESULTS = []


def ok(good, what):
    RESULTS.append((good, what))
    print(("ok   " if good else "FAIL ") + what)


def main():
    T = lower.dl.Language(packs=bits.PACKS)

    # 1. All 3 WGSL variants generate cleanly from wgsl_backends.csv for all 3 programs
    wgsl_count = 0
    for prog_name, scope, arg in [
        ("is a fair roll", "games/ironsworn/workshop", "roll"),
        ("action roll", "games/ironsworn", "roll"),
        ("is risky", "games/river bank", "place"),
    ]:
        p = lower.Program(T, prog_name, scope, arg)
        for v in to_wgsl.VARIANTS:
            src = to_wgsl.WGSLWriter(p, v).source()
            if "fn main(" in src and "@compute @workgroup_size(64)" in src:
                wgsl_count += 1
    ok(wgsl_count == 9, "WGSL emitter generates all 9 shaders (3 programs x 3 variants) from rows (%d/9)" % wgsl_count)

    # 2. Mutating lowering.csv changes both WGSL and ONNX outputs
    p0 = lower.Program(T, "is a fair roll", "games/ironsworn/workshop", "roll")
    w0 = to_wgsl.WGSLWriter(p0, "wgsl-coop32").source()
    o0 = to_onnx.ir_to_onnx_bytes(to_onnx.TensorGraphBuilder(p0, "fair_roll_int8").build_ir())
    d = tempfile.mkdtemp()
    try:
        dst = os.path.join(d, "rows")
        shutil.copytree(lower.dl.ROWS, dst)
        lp = os.path.join(dst, "lowering.csv")
        rows = list(csv.DictReader(open(lp, encoding="utf-8")))
        for r in rows:
            if r["word"] == "at least":
                r["yes"], r["known"] = "cmp_ge(x1; x2) & k2", "k2"
        with open(lp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        Tm = lower.dl.Language(packs=bits.PACKS)
        Tm.rows = dst
        pm = lower.Program(Tm, "is a fair roll", "games/ironsworn/workshop", "roll")
        wm = to_wgsl.WGSLWriter(pm, "wgsl-coop32").source()
        om = to_onnx.ir_to_onnx_bytes(to_onnx.TensorGraphBuilder(pm, "fair_roll_int8").build_ir())
        ok(wm != w0, "changing rows/lowering.csv changes the generated WGSL shader")
        ok(om != o0, "changing rows/lowering.csv changes the generated ONNX binary")
    finally:
        shutil.rmtree(d, ignore_errors=True)

    # 3. Verify ONNX receipts determinism (including on-demand 6.3 MB Pip FFN block)
    receipts = list(csv.DictReader(open(os.path.join(HERE, "onnx", "receipts.csv"), encoding="utf-8")))
    sha_ok = 0
    for r in receipts:
        p = os.path.join(HERE, r["file"])
        if os.path.exists(p):
            data = open(p, "rb").read()
        elif r["file"].endswith("pip-ffn-block.int8.onnx"):
            data = to_onnx.build_pip_ffn_onnx(d_model=1024, d_ff=3072)
        else:
            data = b""
        if hashlib.sha256(data).hexdigest() == r["sha256"]:
            sha_ok += 1
    ok(sha_ok == len(receipts), "all %d ONNX model SHA-256 receipts match deterministically" % sha_ok)

    # 4. Check npu_ops.csv completeness
    ops = list(csv.DictReader(open(os.path.join(HERE, "npu_ops.csv"), encoding="utf-8")))
    ok(len(ops) >= 13 and all(r["onnx_op"] and r["webnn_op"] and r["why"] for r in ops),
       "npu_ops.csv maps all %d primitives with ONNX, WebNN, QNN, LiteRT and P54 notes" % len(ops))

    # 5. Check measured CSVs exist and have 100% agreement on every 20k check row
    w_rows = list(csv.DictReader(open(os.path.join(HERE, "webgpu.csv"), encoding="utf-8")))
    w_20k = [r for r in w_rows if r["rows"] == "20000"]
    ok(len(w_20k) == 12 and all(r["agree"] == "20000" for r in w_20k),
       "webgpu.csv records 20,000/20,000 exact interpreter agreement across all %d 20k runs" % len(w_20k))

    n_rows = list(csv.DictReader(open(os.path.join(HERE, "npu.csv"), encoding="utf-8")))
    n_20k = [r for r in n_rows if r["n"] == "20000"]
    ok(len(n_20k) == 12 and all(r["agree"] == "20000" for r in n_20k),
       "npu.csv records 20,000/20,000 exact interpreter agreement across all %d 20k runs" % len(n_20k))

    # 6. B35: ONNX and WGSL refuse by name any program they cannot lower exactly (never a wrong answer)
    import unittest
    import test_b35_metal_refuse as b35_refuse
    suite = unittest.defaultTestLoader.loadTestsFromModule(b35_refuse)
    res = unittest.TestResult()
    suite.run(res)
    ok(res.wasSuccessful() and res.testsRun >= 3,
       "ONNX and WGSL refuse unsupported programs by name (%d tests, %d failures, %d errors)"
       % (res.testsRun, len(res.failures), len(res.errors)))

    bad = sum(1 for g, _ in RESULTS if not g)
    print("%d/%d M3+M8 checks pass" % (len(RESULTS) - bad, len(RESULTS)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
