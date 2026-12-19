# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Builds tablet.html: one page, one Run button, for a phone or tablet (first: Will's Galaxy Tab S11, Sat 12-19).

It carries, for each test program, 20,000 rows of input, the interpreter's own answers for those rows (held
included), the C rows compiled to WebAssembly with 128-bit SIMD, and Antigravity's WGSL kernels (M3,
webgpu-adreno.html). On the device it runs both rungs, checks every answer against the interpreter's, times them
on 1M and 4M rows (the check rows repeated), and gives a result to copy back. No install, nothing leaves the page.

    python3 tablet.py            # writes tablet.html next to this file
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lower  # noqa: E402
import metal  # noqa: E402
import to_lang  # noqa: E402

KIND = {"is a fair roll": "fair", "action roll": "action", "is risky": "places"}


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def wasm(prog):
    src = to_lang.Writer(prog, "derpish", "c").source()
    d = tempfile.mkdtemp()
    c, w = os.path.join(d, "k.c"), os.path.join(d, "k.wasm")
    open(c, "w").write(src)
    subprocess.run(["clang", "--target=wasm32", "-O3", "-msimd128", "-nostdlib", "-ffreestanding", "-Wl,--no-entry",
                    "-Wl,--export=derpish", "-Wl,--export=__heap_base", "-o", w, c], check=True, capture_output=True)
    return base64.b64encode(open(w, "rb").read()).decode()


def program(T, name, scope, arg, rows):
    prog = lower.Program(T, name, scope, arg)
    _, keep, n, nw = metal.arrays(prog, rows)
    vals, valid = keep[0::2], keep[1::2]
    for v in vals:
        assert v.min() >= -128 and v.max() <= 127, "inputs must fit a byte to ship small"
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    yes, known = np.zeros(nw * 64, np.uint8), np.zeros(nw * 64, np.uint8)
    val = np.zeros(nw * 64, np.int32)
    for i, r in enumerate(rows):
        want = metal.bits.interpreter(T, name, scope, arg, r)
        if want == "held":
            continue
        known[i] = 1
        if kind == "bits":
            yes[i] = bool(want)
        else:
            val[i] = want if isinstance(want, int) else prog.words(want)
        assert prog.decode(kind, yes[i], known[i], int(val[i])) == want
    pack = lambda b: np.packbits(b.reshape(-1, 8)[:, ::-1], axis=1).ravel()   # bit i of the plane = row i
    return {"program": name, "kind": KIND[name], "bits": kind == "bits", "k": len(vals), "n": n,
            "vals": b64(np.concatenate(vals).astype(np.int8)), "valid": b64(np.concatenate(valid)),
            "yes": b64(pack(yes)), "known": b64(pack(known)), "val": b64(val), "wasm": wasm(prog)}


def main():
    T = lower.dl.Language(packs=metal.bits.PACKS)
    data = [program(T, name, scope, arg, mk()) for name, scope, arg, mk in metal.CASES]
    page = open(os.path.join(HERE, "webgpu-adreno.html"), encoding="utf-8").read()
    spec = json.loads(re.search(r"const SPEC = (\{.*?\n\});", page, re.S).group(1))
    for p in data:
        p["wgsl"] = {s["variant"]: s["wgsl"] for s in spec["shaders"] if s["program"] == p["program"]}
    html = open(os.path.join(HERE, "tablet.template.html"), encoding="utf-8").read()
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    out = os.path.join(HERE, "tablet.html")
    open(out, "w", encoding="utf-8").write(html)
    print("wrote %s (%d KB)" % (out, len(html) // 1024))


if __name__ == "__main__":
    main()
