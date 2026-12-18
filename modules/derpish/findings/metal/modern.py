# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpish on what people use today (Will, 2026-12-18: "the real targets should be languages and things people
use today and amazing snapdragon performance"). The same lowering trees go to:

  rust        Rust, from the rust rows of backends.csv (rustc, called in-process)
  wasm        WebAssembly with 128-bit SIMD, from the C rows (clang), run by Node's V8, as in a browser
  arm64-neon  ARMv8.2 with NEON, the vector unit in every Snapdragon, Apple M and Raspberry Pi (run under qemu here)
  arm64-sve2  ARMv9 with SVE2, as in Snapdragon X2's Oryon cores (run under qemu -cpu max here)
  duckdb      one SQL statement for DuckDB, with *known* as its own column, so missing never quietly turns into no

Every target is checked row by row against the Derpish interpreter, held answers included. Writes modern.csv
(agreement and how much of each compiled kernel is vector instructions) and asm/<program>.<target>.*; speeds vary
by machine, so they go to the findings text only. ARM runs here are emulated: they prove the answers, not the speed.
"""
import csv
import ctypes
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import to_lang  # noqa: E402
import to_sql  # noqa: E402


def pack(prog, rows):
    args, keep, n, nw = metal.arrays(prog, rows)
    out = bytearray(struct.pack("<qi", n, len(prog.inputs)))
    for a in keep:
        out += a.tobytes()
    return bytes(out), n, nw


def unpack(buf, nw):
    yes = np.frombuffer(buf, np.uint64, nw, 0)
    known = np.frombuffer(buf, np.uint64, nw, nw * 8)
    val = np.frombuffer(buf, np.int32, nw * 64, nw * 16)
    return yes, known, val


def score(T, prog, program, scope, arg, rows, yes, known, val):
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    agree = held = 0
    for i, r in enumerate(rows):
        want = bits.interpreter(T, program, scope, arg, r)
        got = prog.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i]))
        agree += got == want
        held += want == "held"
    return agree, held


VEC = {"wasm": re.compile(r"\b(v128|[if](8x16|16x8|32x4|64x2))\."),
       "arm64-neon": re.compile(r"\bv\d+\.\d*[bhsd]\b"), "arm64-sve2": re.compile(r"\b[zp]\d+\.?[bhsd]?\b"),
       "rust": re.compile(r"%[yz]mm\d+")}


def vector_share(target, asm_text):
    ins = [ln for ln in asm_text.splitlines() if ln.strip() and not ln.strip().startswith((".", "#", "//", ";"))
           and not ln.strip().endswith(":") and not ln.lstrip().startswith(("(", "local", "end", "block", "loop"))]
    if not ins:
        return 0.0
    return round(sum(1 for ln in ins if VEC[target].search(ln)) / len(ins), 2)


def harness(prog, kernel_c):
    k = len(prog.inputs)
    reads = "".join("p[%d] = malloc(nw * 256); fread(p[%d], 4, nw * 64, f); p[%d] = malloc(nw * 8); fread(p[%d], 8, nw, f);\n"
                    % (2 * j, 2 * j, 2 * j + 1, 2 * j + 1) for j in range(k))
    call = ", ".join("(const void *)p[%d]" % i for i in range(2 * k))
    return ("#include <stdio.h>\n#include <stdlib.h>\n" + kernel_c +
            "int main(int argc, char **argv) {\n FILE *f = fopen(argv[1], \"rb\"); long long n; int k;\n"
            " fread(&n, 8, 1, f); fread(&k, 4, 1, f); long nw = (n + 63) / 64; void *p[%d];\n %s"
            " u64 *yes = calloc(nw, 8), *known = calloc(nw, 8); i32 *val = calloc(nw * 64, 4);\n"
            " derpish(%s, n, yes, known, val);\n FILE *o = fopen(argv[2], \"wb\");\n"
            " fwrite(yes, 8, nw, o); fwrite(known, 8, nw, o); fwrite(val, 4, nw * 64, o); fclose(o); return 0;\n}\n"
            % (2 * k, reads, call))


def run_target(target, T, program, scope, arg, rows, d, write=True):
    prog = lower.Program(T, program, scope, arg)
    slug = metal.slug(program)
    inp, n, nw = pack(prog, rows)
    open(os.path.join(d, "in.bin"), "wb").write(inp)
    out_path = os.path.join(d, "out.bin")
    ms, asm_text = None, ""
    if target == "rust":
        src = to_lang.Writer(prog, "derpish", "rust").source()
        rs, so = os.path.join(d, slug + ".rs"), os.path.join(d, slug + "-rs.so")
        open(rs, "w").write(src)
        subprocess.run(["rustc", "-O", "--crate-type", "cdylib", "-C", "target-cpu=native", "-o", so, rs], check=True, capture_output=True)
        asm_text = subprocess.run(["rustc", "-O", "--crate-type", "cdylib", "-C", "target-cpu=x86-64-v4", "--emit", "asm", "-o", "-", rs],
                                  capture_output=True, text=True).stdout
        fn = ctypes.CDLL(so).derpish
        yes, known, val, dt = metal.run_c(fn, prog, rows, repeat=5)
        ms = dt * 1000
        save = src
    elif target == "wasm":
        src = to_lang.Writer(prog, "derpish", "c").source()
        c, w = os.path.join(d, slug + ".c"), os.path.join(d, slug + ".wasm")
        open(c, "w").write(src)
        flags = ["--target=wasm32", "-O3", "-msimd128", "-nostdlib", "-ffreestanding"]
        subprocess.run(["clang", *flags, "-Wl,--no-entry", "-Wl,--export=derpish", "-Wl,--export=__heap_base", "-o", w, c],
                       check=True, capture_output=True)
        asm_text = subprocess.run(["clang", *flags, "-S", "-o", "-", c], capture_output=True, text=True, check=True).stdout
        r = subprocess.run(["node", os.path.join(HERE, "run.js"), w, os.path.join(d, "in.bin"), out_path, "5"],
                           capture_output=True, text=True, check=True)
        ms = json.loads(r.stdout)["ms"]
        yes, known, val = unpack(open(out_path, "rb").read(), nw)
        save = None
    elif target.startswith("arm64"):
        src = to_lang.Writer(prog, "derpish", "c").source()
        c, b = os.path.join(d, slug + "-h.c"), os.path.join(d, slug + "-arm")
        open(c, "w").write(harness(prog, src))
        march = "-march=armv8.2-a" if target == "arm64-neon" else "-march=armv9-a+sve2"
        subprocess.run(["aarch64-linux-gnu-gcc", "-O3", march, "-static", "-o", b, c], check=True, capture_output=True)
        kc = os.path.join(d, slug + "-k.c")
        open(kc, "w").write(src)
        asm_text = subprocess.run(["clang", "--target=aarch64-linux-gnu", "-O3", "-ffreestanding",
                                   march, "-S", "-o", "-", kc], capture_output=True, text=True, check=True).stdout
        qemu = ["qemu-aarch64"] + (["-cpu", "max"] if target == "arm64-sve2" else [])
        subprocess.run(qemu + [b, os.path.join(d, "in.bin"), out_path], check=True)
        yes, known, val = unpack(open(out_path, "rb").read(), nw)
        save = None
    elif target == "duckdb":
        import duckdb
        import pandas as pd
        sql = to_sql.duckdb_sql(prog, keep="rid")
        enc = prog.encode(rows)
        df = pd.DataFrame({"c%d" % j: pd.array([v if ok else None for v, ok in zip(*enc[col])], dtype="Int32")
                           for j, col in enumerate(prog.inputs)})
        con = duckdb.connect()
        con.register("t", df)
        con.execute("CREATE TABLE rows_t AS SELECT row_number() OVER () - 1 AS rid, * FROM t")
        t0 = time.perf_counter()
        res = con.execute(sql.replace("FROM t", "FROM rows_t") + " ORDER BY rid").fetchall()
        ms = (time.perf_counter() - t0) * 1000
        yes = np.zeros(nw, np.uint64)
        known = np.zeros(nw, np.uint64)
        val = np.zeros(nw * 64, np.int32)
        for i, (_, k, y, v) in enumerate(res):
            if k:
                known[i >> 6] |= np.uint64(1 << (i & 63))
            if y:
                yes[i >> 6] |= np.uint64(1 << (i & 63))
            val[i] = v if v is not None and k else 0   # a held row's value may be past the lane
        save = to_sql.duckdb_sql(prog)
        asm_text = ""
    agree, held = score(T, prog, program, scope, arg, rows, yes, known, val)
    if write and save is not None:
        ext = {"rust": "rs", "duckdb": "sql"}[target]
        open(os.path.join(HERE, "asm", "%s.%s.%s" % (slug, target, ext)), "w").write(save)
    if write and asm_text and target != "rust":
        open(os.path.join(HERE, "asm", "%s.%s.s" % (slug, target)), "w").write(asm_text)
    target_held = sum(1 for i in range(len(rows)) if not metal.bit(known, i))
    return {"program": program, "target": target, "rows": len(rows), "agree": agree, "held": held,
            "target held": target_held, "planes": (yes, known, val), "prog": prog,
            "vector share": vector_share(target, asm_text) if asm_text else "", "ms": ms}


TARGETS = ["rust", "wasm", "arm64-neon", "arm64-sve2", "duckdb"]


def main(n_rows=20000, targets=TARGETS):
    T = lower.dl.Language(packs=bits.PACKS)
    out = []
    for program, scope, arg, mk in metal.CASES:
        rows = mk()[:n_rows]
        for target in targets:
            d = tempfile.mkdtemp()
            try:
                out.append(run_target(target, T, program, scope, arg, rows, d))
            finally:
                shutil.rmtree(d, ignore_errors=True)
    return out


if __name__ == "__main__":
    res = main()
    for r in res:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    with open(os.path.join(HERE, "modern.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["program", "target", "rows", "agree", "held", "vector share"], lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(res)


def speeds(times=50):
    """ms per million rows on this machine, per target (findings text only; varies by machine). DuckDB is timed
    on a count of yes and held rows, so it is not paying to hand a million rows back to Python."""
    import duckdb
    import pandas as pd
    T = lower.dl.Language(packs=bits.PACKS)
    out = []
    for program, scope, arg, mk in metal.CASES:
        rows = mk() * times
        prog = lower.Program(T, program, scope, arg)
        d = tempfile.mkdtemp()
        try:
            src = to_lang.Writer(prog, "derpish", "c").source()
            fn = metal.build(src, "k")[0].derpish
            c_ms = metal.run_c(fn, prog, rows, repeat=5)[3] * 1000
            rs, so = os.path.join(d, "k.rs"), os.path.join(d, "k.so")
            open(rs, "w").write(to_lang.Writer(prog, "derpish", "rust").source())
            subprocess.run(["rustc", "-O", "--crate-type", "cdylib", "-C", "target-cpu=native", "-o", so, rs], check=True, capture_output=True)
            rust_ms = metal.run_c(ctypes.CDLL(so).derpish, prog, rows, repeat=5)[3] * 1000
            inp, n, nw = pack(prog, rows)
            open(os.path.join(d, "in.bin"), "wb").write(inp)
            c, w = os.path.join(d, "k.c"), os.path.join(d, "k.wasm")
            open(c, "w").write(src)
            subprocess.run(["clang", "--target=wasm32", "-O3", "-msimd128", "-nostdlib", "-ffreestanding", "-Wl,--no-entry",
                            "-Wl,--export=derpish", "-Wl,--export=__heap_base", "-o", w, c], check=True, capture_output=True)
            r = subprocess.run(["node", os.path.join(HERE, "run.js"), w, os.path.join(d, "in.bin"), os.path.join(d, "o"), "5"],
                               capture_output=True, text=True, check=True)
            wasm_ms = json.loads(r.stdout)["ms"]
            enc = prog.encode(rows)
            df = pd.DataFrame({"c%d" % j: pd.array([v if ok else None for v, ok in zip(*enc[col])], dtype="Int32")
                               for j, col in enumerate(prog.inputs)})
            con = duckdb.connect()
            con.register("t0", df)
            con.execute("CREATE TABLE t AS SELECT * FROM t0")
            last = [s for s in prog.steps if s["name"] == prog.answer][0]
            agg = "SELECT count(*) FILTER (WHERE NOT %s_k), count(*) FILTER (WHERE %s) FROM (%s)" % (
                "s%d" % [s["name"] for s in prog.steps].index(prog.answer),
                ("s%d_y" if last["kind"] == "bits" else "s%d_k") % [s["name"] for s in prog.steps].index(prog.answer),
                to_sql.duckdb_sql(prog).split("SELECT", 1)[1].split("FROM (", 1)[1].rsplit(")", 1)[0])
            con.execute(agg).fetchall()
            t0 = time.perf_counter()
            for _ in range(5):
                con.execute(agg).fetchall()
            duck_ms = (time.perf_counter() - t0) / 5 * 1000
            per_m = 1e6 / len(rows)
            out.append({"program": program, "rows": len(rows), "c clang": c_ms * per_m, "rust": rust_ms * per_m,
                        "wasm (node)": wasm_ms * per_m, "duckdb": duck_ms * per_m})
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return out
