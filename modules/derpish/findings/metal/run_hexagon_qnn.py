# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Standalone Snapdragon Hexagon NPU runner for M8 (ONNX Runtime QNN Execution Provider + CPU control).

Run on a real Snapdragon Windows-on-ARM laptop (X Elite / X2 Elite with onnxruntime-qnn and QnnHtp.dll)
or Android Snapdragon device to time the exact verified .onnx models in findings/metal/onnx/.

Usage:
  python run_hexagon_qnn.py --check            # verify SHA-256 checksums + 60,000 rows against bits.interpreter
  python run_hexagon_qnn.py                    # verify first, then benchmark QNN HTP vs CPUExecutionProvider"""
import csv
import hashlib
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ONNX_DIR = os.path.join(HERE, "onnx")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def check_sha256():
    import to_onnx
    receipts = list(csv.DictReader(open(os.path.join(ONNX_DIR, "receipts.csv"), encoding="utf-8")))
    for r in receipts:
        p = os.path.join(HERE, r["file"])
        if not os.path.exists(p) and r["file"].endswith("pip-ffn-block.int8.onnx"):
            with open(p, "wb") as f:
                f.write(to_onnx.build_pip_ffn_onnx(d_model=1024, d_ff=3072))
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if got != r["sha256"]:
            raise AssertionError("SHA-256 mismatch for %s: got %s expected %s" % (r["file"], got, r["sha256"]))
    print("ok   SHA-256 verified for %d ONNX models" % len(receipts))
    return receipts


def median(xs):
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2.0


def main():
    check_only = "--check" in sys.argv
    check_sha256()
    try:
        import numpy as np
        import onnxruntime as ort
    except ImportError as e:
        print("Needs onnxruntime-qnn (or onnxruntime) and numpy on target Snapdragon hardware:", e)
        sys.exit(2)

    import bits
    import lower

    avail = ort.get_available_providers()
    print("Host:", platform.platform(), platform.machine(), "ORT:", ort.__version__, "Providers:", avail)
    providers = []
    if "QNNExecutionProvider" in avail:
        htp_path = "QnnHtp.dll" if os.name == "nt" else "libQnnHtp.so"
        providers.append(("QNN-HTP", [("QNNExecutionProvider", {"backend_path": htp_path})]))
    providers.append(("CPU", ["CPUExecutionProvider"]))

    T = lower.dl.Language(packs=bits.PACKS)
    cases = [
        ("is a fair roll", "games/ironsworn/workshop", "roll", "is-a-fair-roll.int8.onnx", bits.rolls(20000)),
        ("action roll", "games/ironsworn", "roll", "action-roll.int8.onnx", bits.rolls(20000, seed=8)),
        ("is risky", "games/river bank", "place", "is-risky.int8.onnx", bits.places(20000)),
    ]

    rows_out = []
    for pname, prov in providers:
        # 1. Elementwise Derpish ONNX checks + timings
        for program, scope, arg, fn, rows in cases:
            prog = lower.Program(T, program, scope, arg)
            kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
            enc = prog.encode(rows)
            feed = {}
            for j, col in enumerate(prog.inputs):
                vs, oks = enc[col]
                v_arr = np.array([v if (ok and -128 <= v <= 127) else 0 for v, ok in zip(vs, oks)], dtype=np.int8)
                m_arr = np.array([1 if (ok and -128 <= v <= 127) else 0 for v, ok in zip(vs, oks)], dtype=np.uint8)
                feed["in_%d" % j] = v_arr
                feed["valid_%d" % j] = m_arr
            sess = ort.InferenceSession(os.path.join(ONNX_DIR, fn), providers=prov)
            outs = sess.run(None, feed)
            known = outs[0]
            yes = outs[1] if kind == "bits" else np.zeros(len(rows), dtype=np.uint8)
            val = outs[1] if kind != "bits" else np.zeros(len(rows), dtype=np.int32)
            agree = sum(
                prog.decode(kind, int(yes[i]) & 1, int(known[i]) & 1, int(val[i])) == bits.interpreter(T, program, scope, arg, r)
                for i, r in enumerate(rows)
            )
            assert agree == len(rows), "%s %s mismatch: %d/%d" % (pname, program, agree, len(rows))
            print("ok   %s %s: %d/%d rows matched" % (pname, program, agree, len(rows)))
            if check_only:
                continue
            # Scale to 1M rows
            feed_1m = {k: np.tile(v, 50) for k, v in feed.items()}
            for _ in range(2):
                sess.run(None, feed_1m)
            ts = []
            for _ in range(7):
                t0 = time.perf_counter()
                sess.run(None, feed_1m)
                ts.append((time.perf_counter() - t0) * 1000.0)
            med = median(ts)
            rows_out.append({"provider": pname, "model": fn, "n": 1000000, "ms_median": round(med, 3),
                             "throughput": round(1e6 / (med / 1e3) / 1e6, 2), "unit": "M rows/s"})

        # 2. Pip 0.8B INT8 FFN block (T=1 and T=128)
        if not check_only:
            sess = ort.InferenceSession(os.path.join(ONNX_DIR, "pip-ffn-block.int8.onnx"), providers=prov)
            for seq in (1, 32, 128):
                x = np.full((seq, 1024), 0.1, dtype=np.float32)
                for _ in range(2):
                    sess.run(None, {"X": x})
                ts = []
                for _ in range(7):
                    t0 = time.perf_counter()
                    sess.run(None, {"X": x})
                    ts.append((time.perf_counter() - t0) * 1000.0)
                med = median(ts)
                gflops = (4.0 * seq * 1024 * 3072) / (med / 1e3) / 1e9
                rows_out.append({"provider": pname, "model": "pip-ffn-block.int8.onnx", "n": seq,
                                 "ms_median": round(med, 3), "throughput": round(gflops, 2), "unit": "GFLOP/s"})

    if not check_only and rows_out:
        w = csv.DictWriter(sys.stdout, list(rows_out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows_out)


if __name__ == "__main__":
    main()
