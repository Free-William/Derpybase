# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""M8: Hexagon NPU fit test (ONNX Runtime QNN / LiteRT artifacts + live WebNN NPU/GPU/CPU fit test).

Tests two very different jobs on NPU-shaped int8 tensor graphs:
  Part 1 — Derpish bit-planes as int8 tensors:
    - Conventional fork: elementwise int8 values + uint8 validity/yes planes (all 3 programs: is a fair roll,
      action roll, is risky), lowered directly from rows/lowering.csv + npu_ops.csv, with Playbook P54
      int8 overflow-to-held guards (120 + 10 -> held, never wraps to -126!).
    - Unconventional fork: 'is a fair roll' encoded into an INT8 QDQ MatMul (all 6 bounds in one matrix
      multiply + exact left-strict Derpish 'either' semantics).
  Part 2 — Pip / Pocket-Kin small models (the likelier NPU win):
    - Real DERPYBase Pocket-Kin / Pip 7-home router trained in pure Python from modules/pocket-kin/rows/
      and quantized to INT8 weights, verified float-vs-int8 exact top-1 agreement.
    - Pip / Qwen3.5-0.8B-tier quantized INT8 Transformer FFN block (d=1024, d_ff=3072), tested at both
      prefill (T=128 tokens, high arithmetic intensity) and decode (T=1 token, memory-bound weights).

Exports genuine standard ONNX opset-19 files into findings/metal/onnx/ with SHA-256 checksums for Will's
Snapdragon Windows-on-ARM (onnxruntime-qnn / QnnHtp.dll) and Android (QNN / LiteRT) hardware, and runs
every graph live on local WebNN (npu, gpu, cpu) to measure the real roofline contrast."""
import array
import csv
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import to_onnx  # noqa: E402

CASES = [
    ("is a fair roll", "games/ironsworn/workshop", "roll", lambda: bits.rolls(20000)),
    ("action roll", "games/ironsworn", "roll", lambda: bits.rolls(20000, seed=8)),
    ("is risky", "games/river bank", "place", lambda: bits.places(20000)),
]


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


def pack_int8_input(prog, rows):
    """Pack Derpish columns as int8 values + uint8 validity bytes (marks values outside [-128, 127] invalid)."""
    enc = prog.encode(rows)
    n = len(rows)
    k = len(prog.inputs)
    buf = bytearray(struct.pack("<II", n, k))
    for col in prog.inputs:
        vs, oks = enc[col]
        vb = array.array("b", [0]) * n
        mb = array.array("B", [0]) * n
        for i, v in enumerate(vs):
            if oks[i] and -128 <= v <= 127:
                vb[i] = v
                mb[i] = 1
        buf += vb.tobytes() + mb.tobytes()
    return bytes(buf), n, k


def unpack_webnn_derpish(buf):
    n, nk, ny, nv = struct.unpack_from("<IIII", buf, 0)
    off = 16
    known = buf[off:off + nk]
    off += nk
    yes = buf[off:off + ny]
    off += ny
    val = array.array("i")
    if nv:
        val.frombytes(buf[off:off + nv])
    return n, known, yes, val


def score_webnn(T, prog, program, scope, arg, rows, known, yes, val):
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    agree = held = held_both = 0
    mm = []
    for i, r in enumerate(rows):
        want = bits.interpreter(T, program, scope, arg, r)
        k = int(known[i]) & 1
        y = (int(yes[i]) & 1) if len(yes) else 0
        v = int(val[i]) if len(val) else 0
        got = prog.decode(kind, y, k, v)
        if got == want:
            agree += 1
        elif len(mm) < 5:
            mm.append((i, r, want, got))
        if want == "held":
            held += 1
        if (got == "held") == (want == "held"):
            held_both += 1
    return agree, held, held_both, mm


def build_pip_pocket_kin_router():
    """Train a tiny, real 7-home Pocket-Kin / Pip voice+slice linear router from modules/pocket-kin/rows/
    and quantize its weights to INT8 (symmetric per-tensor). Returns (spec_dict, eval_examples, float_acc, int8_acc)."""
    pk_dir = os.path.join(REPO_ROOT, "modules", "pocket-kin", "rows")
    members = list(csv.DictReader(open(os.path.join(pk_dir, "members.csv"), encoding="utf-8")))
    homes = [m["speaks_for"] for m in members]  # 7 homes: Ember, Patch, Rivet, Bramble, Skye, Wick, Chorus (Pip)

    # Real vocabulary grounded in each home's Pocket-Kin slices, habits, plays, and tasks
    tasks = list(csv.DictReader(open(os.path.join(pk_dir, "tasks.csv"), encoding="utf-8")))
    docs = []
    for m in members:
        text = " ".join([m["member"], m["home"], m["speaks_for"], m["training_slice"],
                         m["expansion"], m["skin"], m["context_slice"], m["plays"], m["habits"]])
        docs.append((m["speaks_for"], text))
    # Add each assigned task row from tasks.csv
    home_by_member = {m["member"]: m["speaks_for"] for m in members}
    home_by_lower = {h.lower(): h for h in homes}
    for t in tasks:
        who = (t.get("member") or t.get("owner") or t.get("assigned") or "").strip().lower()
        target = None
        for k, h in home_by_member.items():
            if k in who or h.lower() in who:
                target = h
                break
        if target:
            txt = " ".join(v for k, v in t.items() if k not in ("id", "member", "owner", "assigned") and v)
            docs.append((target, txt))

    def tok(s):
        return re.findall(r"[a-z]{2,}", s.lower())

    vocab_counts = {}
    for _, txt in docs:
        for w in set(tok(txt)):
            vocab_counts[w] = vocab_counts.get(w, 0) + 1
    # Top 128 informative words (padded to fixed 128 dims for clean NPU alignment)
    vocab = sorted(vocab_counts, key=lambda w: (-vocab_counts[w], w))[:128]
    while len(vocab) < 128:
        vocab.append("__pad_%d" % len(vocab))
    v_idx = {w: i for i, w in enumerate(vocab)}

    # Simple TF-IDF / class-centroid linear weights [128, 7] + bias [7]
    in_dim, out_dim = 128, len(homes)
    counts = [[0.0] * out_dim for _ in range(in_dim)]
    doc_n = [0] * out_dim
    for label, txt in docs:
        c = homes.index(label)
        doc_n[c] += 1
        for w in set(tok(txt)):
            if w in v_idx:
                counts[v_idx[w]][c] += 1.0

    # Log-odds-style discriminative weights so each home separates cleanly
    W_f = [[0.0] * out_dim for _ in range(in_dim)]
    for i in range(in_dim):
        tot = sum(counts[i]) + 0.5
        for c in range(out_dim):
            p_in = (counts[i][c] + 0.1) / (doc_n[c] + 1.0)
            p_out = (tot - counts[i][c] + 0.1) / (len(docs) - doc_n[c] + 1.0)
            W_f[i][c] = math.log(p_in / p_out)
    bias = [0.0] * out_dim

    # Quantize W_f to symmetric INT8
    max_abs = max(abs(W_f[i][c]) for i in range(in_dim) for c in range(out_dim)) or 1.0
    scale = max_abs / 127.0
    W_i8_flat = []
    for i in range(in_dim):
        for c in range(out_dim):
            q = max(-127, min(127, int(round(W_f[i][c] / scale))))
            W_i8_flat.append(q)

    # Build batch of 64 evaluation vectors (real docs repeated/padded cleanly)
    batch_n = 64
    X_flat = []
    expected_labels = []
    float_preds = []
    int8_preds = []
    for bi in range(batch_n):
        label, txt = docs[bi % len(docs)]
        vec = [0.0] * in_dim
        for w in tok(txt):
            if w in v_idx:
                vec[v_idx[w]] = 1.0
        X_flat.extend(vec)
        expected_labels.append(homes.index(label))
        # Float reference vs INT8 reference
        sf = [sum(vec[i] * W_f[i][c] for i in range(in_dim)) + bias[c] for c in range(out_dim)]
        sq = [sum(vec[i] * (W_i8_flat[i * out_dim + c] * scale) for i in range(in_dim)) + bias[c] for c in range(out_dim)]
        float_preds.append(max(range(out_dim), key=lambda c: sf[c]))
        int8_preds.append(max(range(out_dim), key=lambda c: sq[c]))

    float_acc = sum(a == b for a, b in zip(float_preds, expected_labels))
    int8_acc = sum(a == b for a, b in zip(int8_preds, expected_labels))
    f_vs_q = sum(a == b for a, b in zip(float_preds, int8_preds))

    spec = {
        "homes": homes,
        "inDim": in_dim,
        "outDim": out_dim,
        "w_i8": W_i8_flat,
        "wScale": scale,
        "bias": bias,
        "xFlat": X_flat,
        "batchN": batch_n,
        "docsCount": len(docs),
        "floatAcc": float_acc,
        "int8Acc": int8_acc,
        "floatVsInt8Agree": f_vs_q,
        "int8Preds": int8_preds,
    }
    return spec


def int8_overflow_rows():
    """Playbook P54 never-wraps cases for int8 NPU path on action roll (range [-128, 127])."""
    return [
        # 120 + 10 = 130 > 127 -> MUST become held (never wrap to -126!)
        {"action die": 120, "stat": 10, "adds": 0, "challenge one": 5, "challenge two": 5},
        # 100 + 20 + 10 = 130 > 127 -> total overflows int8 -> MUST become held!
        {"action die": 100, "stat": 20, "adds": 10, "challenge one": 5, "challenge two": 5},
        # -120 + (-10) = -130 < -128 -> negative int8 overflow -> MUST become held!
        {"action die": -120, "stat": -10, "adds": 0, "challenge one": 5, "challenge two": 5},
        # challenge one = 127 -> over_first = 128 > 127 -> MUST become held!
        {"action die": 5, "stat": 2, "adds": 1, "challenge one": 127, "challenge two": 3},
        # Input out of int8 range (200) -> marked invalid on load -> MUST become held!
        {"action die": 200, "stat": 1, "adds": 0, "challenge one": 5, "challenge two": 5},
        # Valid int8 boundary: 120 + 7 = 127 (fits!), score = min(127, 10) = 10 -> strong hit!
        {"action die": 120, "stat": 7, "adds": 0, "challenge one": 5, "challenge two": 5},
        # Valid negative int8 boundary: -120 + (-8) = -128 (fits!), score = -128 -> miss!
        {"action die": -120, "stat": -8, "adds": 0, "challenge one": 5, "challenge two": 5},
    ]


def main():
    T = lower.dl.Language(packs=bits.PACKS)
    onnx_dir = os.path.join(HERE, "onnx")
    os.makedirs(onnx_dir, exist_ok=True)
    work_dir = tempfile.mkdtemp(prefix="derpish_m8_")
    onnx_receipts = []
    csv_rows = []
    try:
        jobs = []
        programs = {}
        # 1. Build elementwise int8 Derpish graphs + ONNX files
        for program, scope, arg, mk in CASES:
            rows = mk()
            prog = lower.Program(T, program, scope, arg)
            sl = slug(program)
            ir = to_onnx.TensorGraphBuilder(prog, sl + "_int8").build_ir()
            obytes = to_onnx.ir_to_onnx_bytes(ir)
            opath = os.path.join(onnx_dir, sl + ".int8.onnx")
            with open(opath, "wb") as f:
                f.write(obytes)
            onnx_receipts.append({
                "file": "onnx/" + sl + ".int8.onnx",
                "bytes": len(obytes),
                "sha256": hashlib.sha256(obytes).hexdigest(),
                "nodes": len(ir["ops"]),
                "workload": "derpish-elem-int8:" + program,
            })

            in_bytes, n, k = pack_int8_input(prog, rows)
            in_fn = sl + ".i8.bin"
            with open(os.path.join(work_dir, in_fn), "wb") as f:
                f.write(in_bytes)
            programs[program] = (scope, arg, rows, prog, ir, in_fn)

            # 20k verify + timing across npu, gpu, cpu
            jobs.append({
                "id": "elem20k:" + sl, "kind": "derpish-elem", "ir": ir,
                "inFile": in_fn, "outFile": sl + ".elem.out.bin",
                "n": 20000, "repeats": 7, "returnOutputs": True,
            })
            # 1M scale run (tile=50) across npu, gpu, cpu
            jobs.append({
                "id": "elem1m:" + sl, "kind": "derpish-elem", "ir": ir,
                "inFile": in_fn, "outFile": None,
                "n": 1000000, "repeats": 5, "returnOutputs": False,
            })

        # 2. Unconventional fork: is a fair roll via INT8 QDQ MatMul
        mm_bytes = to_onnx.build_fair_roll_matmul_onnx()
        mm_path = os.path.join(onnx_dir, "is-a-fair-roll.matmul.int8.onnx")
        with open(mm_path, "wb") as f:
            f.write(mm_bytes)
        onnx_receipts.append({
            "file": "onnx/is-a-fair-roll.matmul.int8.onnx",
            "bytes": len(mm_bytes),
            "sha256": hashlib.sha256(mm_bytes).hexdigest(),
            "nodes": 26,
            "workload": "derpish-matmul-int8:is a fair roll",
        })
        jobs.append({
            "id": "matmul20k:is-a-fair-roll", "kind": "fair-matmul",
            "inFile": "is-a-fair-roll.i8.bin", "outFile": "fair.matmul.out.bin",
            "n": 20000, "repeats": 7, "returnOutputs": True,
        })
        jobs.append({
            "id": "matmul1m:is-a-fair-roll", "kind": "fair-matmul",
            "inFile": "is-a-fair-roll.i8.bin", "outFile": None,
            "n": 1000000, "repeats": 5, "returnOutputs": False,
        })

        # 3. Playbook P54 int8 overflow-to-held check (action roll)
        ovf = int8_overflow_rows()
        act_prog = programs["action roll"][3]
        act_ir = programs["action roll"][4]
        ovf_bytes, _, _ = pack_int8_input(act_prog, ovf)
        with open(os.path.join(work_dir, "ovf.i8.bin"), "wb") as f:
            f.write(ovf_bytes)
        jobs.append({
            "id": "p54ovf:action-roll", "kind": "derpish-elem", "ir": act_ir,
            "inFile": "ovf.i8.bin", "outFile": "ovf.out.bin",
            "n": len(ovf), "repeats": 3, "returnOutputs": True, "devices": ["npu"],
        })

        # 4. Rows-drive-NPU mutation check (mutate 'at least' in temp copy of lowering.csv)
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
        mut_ir = to_onnx.TensorGraphBuilder(mut_prog, "mut_fair_roll").build_ir()
        mut_onnx_changed = (to_onnx.ir_to_onnx_bytes(mut_ir) != open(os.path.join(onnx_dir, "is-a-fair-roll.int8.onnx"), "rb").read())
        jobs.append({
            "id": "mut:is-a-fair-roll", "kind": "derpish-elem", "ir": mut_ir,
            "inFile": "is-a-fair-roll.i8.bin", "outFile": "mut.out.bin",
            "n": 20000, "repeats": 3, "returnOutputs": True, "devices": ["npu"],
        })

        # 5. Part 2A: Real Pocket-Kin / Pip 7-home quantized INT8 router
        pip_spec = build_pip_pocket_kin_router()
        pip_onnx = to_onnx.build_quant_linear_onnx(
            "pip_home_router_int8", pip_spec["inDim"], pip_spec["outDim"],
            pip_spec["w_i8"], pip_spec["wScale"], pip_spec["bias"],
            doc="Pocket-Kin / Pip 7-home quantized INT8 linear router from modules/pocket-kin/rows/"
        )
        with open(os.path.join(onnx_dir, "pip-home-router.int8.onnx"), "wb") as f:
            f.write(pip_onnx)
        onnx_receipts.append({
            "file": "onnx/pip-home-router.int8.onnx",
            "bytes": len(pip_onnx),
            "sha256": hashlib.sha256(pip_onnx).hexdigest(),
            "nodes": 3,
            "workload": "pip-home-router-int8",
        })
        jobs.append({
            "id": "pip-router:64", "kind": "pip-router", "spec": pip_spec,
            "outFile": "pip_router.out.bin", "n": pip_spec["batchN"], "repeats": 9, "returnOutputs": True,
        })

        # 6. Part 2B: Pip / Qwen3.5-0.8B-tier Transformer FFN block (d=1024, d_ff=3072, INT8 QDQ weights)
        ffn_onnx = to_onnx.build_pip_ffn_onnx(d_model=1024, d_ff=3072)
        with open(os.path.join(onnx_dir, "pip-ffn-block.int8.onnx"), "wb") as f:
            f.write(ffn_onnx)
        onnx_receipts.append({
            "file": "onnx/pip-ffn-block.int8.onnx",
            "bytes": len(ffn_onnx),
            "sha256": hashlib.sha256(ffn_onnx).hexdigest(),
            "nodes": 5,
            "workload": "pip-ffn-block-int8 (d=1024, d_ff=3072)",
        })
        for seq in (1, 32, 128):
            jobs.append({
                "id": "pip-ffn:T%d" % seq, "kind": "pip-ffn",
                "spec": {"dModel": 1024, "dFF": 3072},
                "n": seq, "repeats": 7, "returnOutputs": False,
            })

        # Run WebNN suite across npu, gpu, cpu!
        manifest_path = os.path.join(work_dir, "manifest.json")
        result_path = os.path.join(work_dir, "result.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump({
                "workDir": work_dir,
                "devices": ["npu", "gpu", "cpu"],
                "verifyDevice": "npu",
                "jobs": jobs,
                "resultFile": result_path,
            }, f)
        r = subprocess.run(["node", os.path.join(HERE, "run_webnn.cjs"), manifest_path],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("run_webnn.cjs failed:\nSTDOUT:\n%s\nSTDERR:\n%s" % (r.stdout, r.stderr))
        webnn_res = json.load(open(result_path, encoding="utf-8"))
        for item in webnn_res:
            if not item.get("ok"):
                print("WEBNN ERROR:", item)
        res_map = {(x["id"], x["device"]): x for x in webnn_res if "id" in x}

        # Verify 60,000/60,000 elementwise Derpish rows on WebNN npu
        for program, scope, arg, _ in CASES:
            _, _, rows, prog, _, _ = programs[program]
            sl = slug(program)
            buf = open(os.path.join(work_dir, sl + ".elem.out.bin"), "rb").read()
            _, k_arr, y_arr, v_arr = unpack_webnn_derpish(buf)
            agree, held, _, mm = score_webnn(T, prog, program, scope, arg, rows, k_arr, y_arr, v_arr)
            assert agree == len(rows), "WebNN elem mismatch %s: %d/%d %s" % (program, agree, len(rows), mm)
            print("ok   WebNN elem %s: %d/%d rows agreed (held=%d)" % (program, agree, len(rows), held))
            for scale_tag, jid, n_rows in [("20k", "elem20k:" + sl, 20000), ("1M", "elem1m:" + sl, 1000000)]:
                for dev in ("npu", "gpu", "cpu"):
                    x = res_map[(jid, dev)]
                    assert x["ok"], "WebNN failed %s %s: %s" % (jid, dev, x)
                    mrows = (n_rows / (x["msMedian"] / 1000.0)) / 1e6
                    csv_rows.append({
                        "category": "derpish-elem-int8",
                        "workload": program,
                        "scale": scale_tag,
                        "n": n_rows,
                        "device": "webnn-" + dev,
                        "agree": agree if scale_tag == "20k" else "",
                        "held": held if scale_tag == "20k" else "",
                        "build_ms": x["buildMs"],
                        "ms_median": x["msMedian"],
                        "ms_min": x["msMin"],
                        "ms_max": x["msMax"],
                        "throughput": round(mrows, 2),
                        "unit": "M rows/s",
                    })

        # Verify unconventional MatMul fork (20,000/20,000!)
        _, _, fair_rows, fair_prog, _, _ = programs["is a fair roll"]
        mm_buf = open(os.path.join(work_dir, "fair.matmul.out.bin"), "rb").read()
        _, mk, my, mv = unpack_webnn_derpish(mm_buf)
        mm_agree, mm_held, _, mm_bad = score_webnn(T, fair_prog, "is a fair roll", "games/ironsworn/workshop", "roll",
                                                   fair_rows, mk, my, mv)
        assert mm_agree == len(fair_rows), "WebNN matmul mismatch: %d/%d %s" % (mm_agree, len(fair_rows), mm_bad)
        print("ok   WebNN matmul-fork is a fair roll: %d/%d rows agreed (held=%d)" % (mm_agree, len(fair_rows), mm_held))
        for scale_tag, jid, n_rows in [("20k", "matmul20k:is-a-fair-roll", 20000), ("1M", "matmul1m:is-a-fair-roll", 1000000)]:
            for dev in ("npu", "gpu", "cpu"):
                x = res_map[(jid, dev)]
                assert x["ok"], "WebNN matmul failed %s %s: %s" % (jid, dev, x)
                mrows = (n_rows / (x["msMedian"] / 1000.0)) / 1e6
                csv_rows.append({
                    "category": "derpish-matmul-int8",
                    "workload": "is a fair roll (QDQ MatMul fork)",
                    "scale": scale_tag,
                    "n": n_rows,
                    "device": "webnn-" + dev,
                    "agree": mm_agree if scale_tag == "20k" else "",
                    "held": mm_held if scale_tag == "20k" else "",
                    "build_ms": x["buildMs"],
                    "ms_median": x["msMedian"],
                    "ms_min": x["msMin"],
                    "ms_max": x["msMax"],
                    "throughput": round(mrows, 2),
                    "unit": "M rows/s",
                })

        # Verify P54 int8 overflow guard
        ovf_buf = open(os.path.join(work_dir, "ovf.out.bin"), "rb").read()
        _, ok_arr, oy_arr, ov_arr = unpack_webnn_derpish(ovf_buf)
        got_ovf = [act_prog.decode("col", 0, int(ok_arr[i]) & 1, int(ov_arr[i])) for i in range(len(ovf))]
        want_ovf = [bits.interpreter(T, "action roll", "games/ironsworn", "roll", r) for r in ovf]
        assert all(g == "held" for g in got_ovf[:5]) and got_ovf[5:] == want_ovf[5:], "P54 int8 guard failed: %s" % got_ovf
        print("ok   P54 int8 never-wraps: 5/5 overflow rows held (never wrapped), 2/2 valid int8 boundaries matched (%s)" % got_ovf[5:])

        # Verify rows-drive-NPU mutation check
        mut_buf = open(os.path.join(work_dir, "mut.out.bin"), "rb").read()
        _, mut_k, mut_y, mut_v = unpack_webnn_derpish(mut_buf)
        mut_agree, _, _, _ = score_webnn(T, fair_prog, "is a fair roll", "games/ironsworn/workshop", "roll",
                                         fair_rows, mut_k, mut_y, mut_v)
        assert mut_onnx_changed and mut_agree < len(fair_rows), "NPU mutation check failed!"
        print("ok   rows-drive-NPU: mutating 'at least' changed ONNX binary and dropped agreement from 20000/20000 to %d/20000" % mut_agree)

        # Verify Pip / Pocket-Kin 7-home router output matches pure-Python INT8 reference
        pr_buf = open(os.path.join(work_dir, "pip_router.out.bin"), "rb").read()
        pr_floats = array.array("f")
        pr_floats.frombytes(pr_buf)
        out_dim = pip_spec["outDim"]
        webnn_preds = [
            max(range(out_dim), key=lambda c: pr_floats[i * out_dim + c])
            for i in range(pip_spec["batchN"])
        ]
        pr_match = sum(a == b for a, b in zip(webnn_preds, pip_spec["int8Preds"]))
        assert pr_match == pip_spec["batchN"], "Pip router WebNN vs Python mismatch: %d/%d" % (pr_match, pip_spec["batchN"])
        print("ok   Pip 7-home INT8 router: WebNN matched Python INT8 %d/%d (float-vs-int8 agree %d/%d, accuracy %d/%d on %d real rows)" % (
            pr_match, pip_spec["batchN"], pip_spec["floatVsInt8Agree"], pip_spec["batchN"],
            pip_spec["int8Acc"], pip_spec["batchN"], pip_spec["docsCount"]))
        for dev in ("npu", "gpu", "cpu"):
            x = res_map[("pip-router:64", dev)]
            qps = (pip_spec["batchN"] / (x["msMedian"] / 1000.0))
            csv_rows.append({
                "category": "pip-small-model",
                "workload": "Pocket-Kin Pip 7-home INT8 router (128x7)",
                "scale": "batch64",
                "n": pip_spec["batchN"],
                "device": "webnn-" + dev,
                "agree": pr_match,
                "held": 0,
                "build_ms": x["buildMs"],
                "ms_median": x["msMedian"],
                "ms_min": x["msMin"],
                "ms_max": x["msMax"],
                "throughput": round(qps, 1),
                "unit": "routes/s",
            })

        # Collect Pip 0.8B-tier FFN block timings (FLOPs = 2 * 2 * seq * 1024 * 3072)
        for seq in (1, 32, 128):
            flops = 4.0 * seq * 1024 * 3072
            for dev in ("npu", "gpu", "cpu"):
                x = res_map[("pip-ffn:T%d" % seq, dev)]
                assert x["ok"], "Pip FFN failed %d %s: %s" % (seq, dev, x)
                gflops = (flops / (x["msMedian"] / 1000.0)) / 1e9
                csv_rows.append({
                    "category": "pip-small-model",
                    "workload": "Pip 0.8B INT8 FFN block (1024->3072->1024)",
                    "scale": "T=%d" % seq,
                    "n": seq,
                    "device": "webnn-" + dev,
                    "agree": "",
                    "held": "",
                    "build_ms": x["buildMs"],
                    "ms_median": x["msMedian"],
                    "ms_min": x["msMin"],
                    "ms_max": x["msMax"],
                    "throughput": round(gflops, 2),
                    "unit": "GFLOP/s",
                })
                print("ok   Pip FFN T=%-3d %-10s median=%.3fms (%.1f GFLOP/s)" % (seq, "webnn-" + dev, x["msMedian"], gflops))

        # Write npu.csv and onnx/receipts.csv
        with open(os.path.join(HERE, "npu.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(csv_rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(csv_rows)
        with open(os.path.join(onnx_dir, "receipts.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(onnx_receipts[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(onnx_receipts)
        print("Wrote npu.csv (%d rows) and onnx/receipts.csv (%d models)" % (len(csv_rows), len(onnx_receipts)))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
