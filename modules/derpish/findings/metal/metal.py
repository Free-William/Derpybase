# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Take Derpish down to the CPU (Will, 2026-12-18). Builds on findings/bits.py (PR 511): the same lowering rows,
now carried two rungs further down.

1. C rung: each program's lowering trees become plain C (to_c.py), 64 rows per 64-bit word. gcc compiles it,
   and we check every row against the Derpish interpreter, held answers included.
2. Instruction rung: the same C, compiled for three CPU families (x86-64 with AVX-512, ARM with SVE, RISC-V
   with its vector extension), and we count which machine instructions each compiler chose.
3. The 6502 rung lives in to_6502.py (a Commodore 64's CPU, emulated).

Writes metal.csv, isa.csv and asm/<program>.<target>.s. Deterministic apart from timings, which stay in the
findings text, not the rows."""
import collections
import csv
import ctypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import lower  # noqa: E402
import to_c  # noqa: E402
import bits  # noqa: E402  (findings/bits.py: the datasets and the interpreter check)

CASES = [("is a fair roll", "games/ironsworn/workshop", "roll", lambda: bits.rolls(20000)),
         ("action roll", "games/ironsworn", "roll", lambda: bits.rolls(20000, seed=8)),
         ("is risky", "games/river bank", "place", lambda: bits.places(20000))]
TARGETS = [("x86-64 + AVX-512 (clang)", "clang", ["--target=x86_64-linux-gnu", "-march=x86-64-v4"]),
           ("x86-64 + AVX-512 (gcc)", "gcc", ["-march=x86-64-v4"]),
           ("x86-64 baseline (SSE2)", "gcc", ["-march=x86-64"]),
           ("ARM64 + SVE", "clang", ["--target=aarch64-linux-gnu", "-march=armv8.2-a+sve"]),
           ("RISC-V + V", "clang", ["--target=riscv64-linux-gnu", "-march=rv64gcv"])]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def build(src, name, cc="clang", flags=("-O3", "-march=native")):
    d = tempfile.mkdtemp()
    c, so = os.path.join(d, name + ".c"), os.path.join(d, name + ".so")
    open(c, "w").write(src)
    subprocess.run([cc, *flags, "-shared", "-fPIC", "-o", so, c], check=True, capture_output=True)
    return ctypes.CDLL(so), d


def arrays(prog, rows):
    enc = prog.encode(rows)
    n = len(rows)
    nw = (n + 63) // 64
    args, keep = [], []
    for c in prog.inputs:
        vals, ok = enc[c]
        v = np.zeros(nw * 64, dtype=np.int32)
        v[:n] = vals
        bitsv = np.zeros(nw * 64, dtype=np.uint8)
        bitsv[:n] = ok
        valid = np.packbits(bitsv.reshape(nw, 64)[:, ::-1], axis=1).view(">u8").astype(np.uint64).ravel()
        keep += [v, valid]
        args += [v.ctypes.data_as(ctypes.c_void_p), valid.ctypes.data_as(ctypes.c_void_p)]
    return args, keep, n, nw


def run_c(fn, prog, rows, repeat=1):
    args, keep, n, nw = arrays(prog, rows)
    yes, known = np.zeros(nw, np.uint64), np.zeros(nw, np.uint64)
    val = np.zeros(nw * 64, np.int32)
    out = [yes.ctypes.data_as(ctypes.c_void_p), known.ctypes.data_as(ctypes.c_void_p), val.ctypes.data_as(ctypes.c_void_p)]
    t0 = time.perf_counter()
    for _ in range(repeat):
        fn(*args, ctypes.c_long(n), *out)
    dt = (time.perf_counter() - t0) / repeat
    return yes, known, val, dt


def bit(words, i):
    return int(words[i >> 6]) >> (i & 63) & 1


def check(T, program, scope, arg, rows):
    prog = lower.Program(T, program, scope, arg)
    src = to_c.CWriter(prog, "derpish").source()
    lib, d = build(src, slug(program))
    fn = lib.derpish
    yes, known, val, t_c = run_c(fn, prog, rows, repeat=20)
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    t0 = time.perf_counter()
    ref = [bits.interpreter(T, program, scope, arg, r) for r in rows]
    t_row = time.perf_counter() - t0
    agree = held = held_both = 0
    for i, want in enumerate(ref):
        got = prog.decode(kind, bit(yes, i), bit(known, i), int(val[i]))
        agree += got == want
        held += want == "held"
        held_both += (got == "held") == (want == "held")
    # throughput on a bigger block: the same rows, 50 times over (a million rows)
    big = rows * 50
    _, _, _, t_big = run_c(fn, prog, big, repeat=3)
    shutil.rmtree(d, ignore_errors=True)
    return src, {"program": program, "rows": len(rows), "agree": agree, "held": held, "held both": held_both,
                 "c lines": src.count("\n"), "c ms": t_c * 1000, "interpreter ms": t_row * 1000,
                 "million rows ms": t_big * 1000}


def asm(src, cc, flags):
    with tempfile.TemporaryDirectory() as d:
        c = os.path.join(d, "k.c")
        open(c, "w").write(src)
        r = subprocess.run([cc, "-O3", "-ffreestanding", "-fno-asynchronous-unwind-tables", *flags, "-S", "-o", "-", c],
                           capture_output=True, text=True, check=True)
    return r.stdout


def mnemonics(s):
    out = []
    for ln in s.splitlines():
        ln = ln.strip()
        if not ln or ln[0] in ".#/@" or ln.endswith(":") or ln.startswith("//"):
            continue
        out.append(ln.split()[0])
    return out


# What a curious reader would want to know about the instructions that show up most. Rows, so anyone can add one.
GLOSS = {}


def load_gloss():
    p = os.path.join(HERE, "instructions.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            GLOSS[(r["family"], r["instruction"])] = r


def family(target):
    return "x86" if target.startswith("x86") else "arm" if target.startswith("ARM") else "riscv"


def main():
    T = lower.dl.Language(packs=bits.PACKS)
    load_gloss()
    res, isa = [], []
    os.makedirs(os.path.join(HERE, "asm"), exist_ok=True)
    for program, scope, arg, mk in CASES:
        src, r = check(T, program, scope, arg, mk())
        res.append(r)
        open(os.path.join(HERE, "asm", slug(program) + ".c"), "w").write(src)
        for target, cc, flags in TARGETS:
            s = asm(src, cc, flags)
            open(os.path.join(HERE, "asm", "%s.%s.s" % (slug(program), slug(target))), "w").write(s)
            m = mnemonics(s)
            top = collections.Counter(m).most_common(6)
            fam = family(target)
            vec = [x for x in set(m) if (fam, x) in GLOSS and GLOSS[(fam, x)]["kind"] in ("vector", "mask")]
            isa.append({"program": program, "target": target, "instructions": len(m), "distinct": len(set(m)),
                        "most used": " ".join("%s:%d" % t for t in top), "vector or mask kinds": len(vec)})
    return res, isa


def write(res, isa):
    cols = ["program", "rows", "agree", "held", "held both", "c lines"]
    with open(os.path.join(HERE, "metal.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(res)
    with open(os.path.join(HERE, "isa.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(isa[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(isa)


if __name__ == "__main__":
    res, isa = main()
    for r in res:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    for r in isa:
        print(r)
    write(res, isa)
