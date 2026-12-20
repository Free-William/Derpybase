"""The flex: the same Derpish rows the fork made from our Python, run on every chip back end we have.

Will (2026-12-20 22:18Z): make the fork, try to break it, and "make it CUDA or chip code or any of the ones we already
can". The fork's programs were translated from Python by py2derp.py; the ones whose every word has a lowering row
(modules/derpish/rows/lowering.csv) go down the metal ladder unchanged (findings/metal): C, Rust, WASM (V8),
ARM64 NEON and SVE2 (qemu), DuckDB SQL. Each answer is checked three ways: against the Derpish interpreter, against
the ORIGINAL Python function, and against the other back ends. GPU sources are written for the boxes, which have the
GPUs: CUDA for BEAST (NVIDIA RTX 5060), HIP with unified (managed) memory and WGSL for DERPY (AMD, shared memory).
The CUDA source is also run here on the CPU through a small emulation header, so its logic is checked before a box
compiles it.

    python chips.py                 writes out/chips.csv and gpu/ (CUDA, HIP, WGSL sources + inputs for the boxes)

A program that can't go down is a chip break, written with its reason to out/chips.csv.
"""
import csv
import importlib.util
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
METAL = os.path.join(HERE, "..", "metal")
sys.path.insert(0, METAL)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import derpish  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import modern  # noqa: E402
import to_c  # noqa: E402
import to_wgsl  # noqa: E402

PACK = os.path.join(HERE, "pack")
CHIPS = os.path.join(HERE, "out", "chips-pack")
GPU = os.path.join(HERE, "gpu")
TARGETS = ["c", "rust", "wasm", "arm64-neon", "arm64-sve2", "duckdb", "cuda (cpu emulation)"]


def rows_of(name, folder):
    with open(os.path.join(folder, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---- the flex programs: each one's Python original and its inputs -------------------------------------------------
def lace_rows(n=20000, seed=20261220):
    """Every LACE input a stay can have (length of stay 0-30, acute or not, Charlson 0-10, ED visits 0-6), then random
    rows past the edges, a few with a field missing."""
    out = [{"los": a, "acute": b, "charlson": c, "ed6": d} for a in range(31) for b in (0, 1) for c in range(11) for d in range(7)]
    rnd = random.Random(seed)
    while len(out) < n:
        r = {"los": rnd.randint(-5, 400), "acute": rnd.choice([0, 1, 2]), "charlson": rnd.randint(-2, 40), "ed6": rnd.randint(-3, 60)}
        if rnd.random() < 0.02:
            r[rnd.choice(list(r))] = None
        out.append(r)
    return out


def load_python(rel, name):
    sys.path.insert(0, os.path.dirname(os.path.join(ROOT, rel)))   # its own folder's imports (score.py imports sim)
    spec = importlib.util.spec_from_file_location("orig_" + name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, name)


FLEX = [  # program, scope, Python file, function, rows
    ("lace()", "code/fork/data/examples/gearwell/score", "data/examples/gearwell/score.py", "lace", lace_rows),
]


def wrapper(program, scope):
    """A row program the chips can run: each input becomes a column (field), the steps are the fork's own. An input
    that a step uses as a yes/no (Python truthiness) is read as 'not is 0', which is what truthiness means for a
    whole number; a missing one holds (Python would quietly count it as no: a finding, see README)."""
    prog = [r for r in rows_of("programs.csv", PACK) if r["program"] == program and r["scope"] == scope][0]
    steps = [r for r in rows_of("steps.csv", PACK) if r["program"] == program and r["scope"] == scope]
    tests = {s["args"].split("|")[0] for s in steps if s["word"] == "either"}
    name = program[:-2] + " row"
    out, i = [], 0
    for t in prog["takes"].split("|"):
        if t in tests:
            # 'plus 0' first, so a missing value holds instead of reading as a value that isn't 0 (round 1 chip break)
            out += [(t + " value", "field", 'it|"%s"' % t), (t + " number", "plus", t + " value|0"),
                    (t + " zero", "is", t + " number|0"), (t, "not", t + " zero")]
        else:
            out.append((t, "field", 'it|"%s"' % t))
    out += [(s["name"], s["word"], s["args"]) for s in steps]
    return name, prog, [{"program": name, "scope": scope, "step": i + 1, "name": n, "word": w, "args": a} for i, (n, w, a) in enumerate(out)]


def write_chips_pack(made):
    shutil.rmtree(CHIPS, ignore_errors=True)
    os.makedirs(CHIPS)
    for f in ("pack.csv", "scopes.csv"):
        shutil.copy(os.path.join(PACK, f), os.path.join(CHIPS, f))
    with open(os.path.join(CHIPS, "programs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["program", "scope", "takes", "gives", "says", "about", "source"])
        for name, prog, _ in made:
            w.writerow([name, prog["scope"], "it", prog["gives"], name, "%s over a row (chips.py)" % prog["program"], prog["source"]])
    with open(os.path.join(CHIPS, "steps.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["program", "scope", "step", "name", "word", "args"])
        w.writeheader()
        for _, _, steps in made:
            w.writerows(steps)


# ---- CUDA and HIP from the C rung ---------------------------------------------------------------------------------
EMU = r"""
/* Runs a CUDA kernel on the CPU, one 'thread' at a time: checks the generated source's logic where no GPU is. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct dim3_ { unsigned x; }; static struct dim3_ blockIdx, threadIdx, blockDim, gridDim;
#define __global__
#define __device__
#define cudaMalloc(p, n) (*(p) = malloc(n), 0)
#define cudaMallocManaged(p, n) (*(p) = malloc(n), 0)
#define cudaMemcpy(d, s, n, k) memcpy(d, s, n)
#define cudaDeviceSynchronize() 0
#define cudaFree free
#define LAUNCH(k, g, b, ...) do { gridDim.x = g; blockDim.x = b; for (unsigned bi = 0; bi < (g); bi++) for (unsigned ti = 0; ti < (b); ti++) { blockIdx.x = bi; threadIdx.x = ti; k(__VA_ARGS__); } } while (0)
"""


def to_cuda(c_src, k):
    """The C rung's source made a CUDA kernel: one GPU thread works one 64-row word (the same bit planes)."""
    s = c_src.replace("static inline", "__device__ static inline")
    s = re.sub(r"static inline int fits_add\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_add(i32 a, i32 b) { long long o = (long long)a + b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = re.sub(r"static inline int fits_sub\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_sub(i32 a, i32 b) { long long o = (long long)a - b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = re.sub(r"static inline int fits_mul\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_mul(i32 a, i32 b) { long long o = (long long)a * b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = s.replace("void derpish(", "__global__ void derpish(")
    s = re.sub(r"for \(long w = 0; w \* LANES < n; w\+\+\) \{",
               "{ long w = (long)blockIdx.x * blockDim.x + threadIdx.x; if (w * LANES >= n) return;", s, count=1)
    ins = "".join("i32 *d%d; u64 *dv%d;\n" % (j, j) for j in range(k))
    alloc = "".join(" ALLOC(&d%d, nw * 256); memcpy(d%d, p[%d], nw * 256); ALLOC(&dv%d, nw * 8); memcpy(dv%d, p[%d], nw * 8);\n"
                    % (j, j, 2 * j, j, j, 2 * j + 1) for j in range(k))
    call = ", ".join("d%d, dv%d" % (j, j) for j in range(k))
    main = ("int main(int argc, char **argv) {\n FILE *f = fopen(argv[1], \"rb\"); long long n; int k;\n"
            " if (fread(&n, 8, 1, f) != 1 || fread(&k, 4, 1, f) != 1) return 2; long nw = (n + 63) / 64; void *p[%d];\n"
            "%s"
            " %s"
            "%s"
            " u64 *yes, *known; i32 *val; ALLOC(&yes, nw * 8); ALLOC(&known, nw * 8); ALLOC(&val, nw * 256);\n"
            " int threads = 128; int blocks = (int)((nw + threads - 1) / threads);\n"
            " LAUNCH(derpish, blocks, threads, %s, n, yes, known, val); cudaDeviceSynchronize();\n"
            " FILE *o = fopen(argv[2], \"wb\"); fwrite(yes, 8, nw, o); fwrite(known, 8, nw, o); fwrite(val, 4, nw * 64, o); fclose(o);\n"
            " return 0;\n}\n") % (2 * k, "".join(" p[%d] = malloc(nw * 256); if (fread(p[%d], 4, nw * 64, f)) {}; p[%d] = malloc(nw * 8); if (fread(p[%d], 8, nw, f)) {};\n"
                                                % (2 * j, 2 * j, 2 * j + 1, 2 * j + 1) for j in range(k)), ins, alloc, call)
    return s, main


def cuda_file(c_src, k, managed):
    """A .cu a box compiles with nvcc (BEAST) or, through hipify, hipcc (DERPY). managed=True uses unified memory:
    the CPU writes the inputs and reads the answers in the very buffers the GPU works on, with no copy step."""
    kern, main = to_cuda(c_src, k)
    head = ("/* Generated by findings/fork-repo/chips.py from Derpish rows (via the C rung). %s */\n"
            "#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n"
            "#define ALLOC(p, n) %s\n"
            "#define LAUNCH(k, g, b, ...) k<<<g, b>>>(__VA_ARGS__)\n") % (
        "Unified memory: one set of buffers for CPU and GPU." if managed else "Device memory: inputs copied over.",
        "cudaMallocManaged((void **)(p), n)" if managed else "cudaMallocManaged((void **)(p), n)")
    return head + kern + main


def run_emulated(c_src, k, prog, rows, d):
    kern, main = to_cuda(c_src, k)
    src = EMU + "#define ALLOC(p, n) (*(p) = malloc(n))\n" + kern + main
    c, b = os.path.join(d, "emu.c"), os.path.join(d, "emu")
    open(c, "w").write(src)
    subprocess.run(["gcc", "-O2", "-o", b, c], check=True, capture_output=True)
    inp, n, nw = modern.pack(prog, rows)
    open(os.path.join(d, "in.bin"), "wb").write(inp)
    subprocess.run([b, os.path.join(d, "in.bin"), os.path.join(d, "out.bin")], check=True)
    return modern.unpack(open(os.path.join(d, "out.bin"), "rb").read(), nw)


def python_says(fn, r):
    """The original function's answer; a refusal (an error) counts as held."""
    try:
        return fn(**r)
    except Exception:  # noqa: BLE001
        return "held"


def main():
    T0 = derpish.Language(packs=(PACK,))
    made, flex = [], []
    for program, scope, rel, fname, mk in FLEX:
        if T0.program(program, scope) is None:
            print("not in the fork's pack:", program)
            continue
        made.append(wrapper(program, scope))
        flex.append((made[-1][0], scope, rel, fname, mk))
    write_chips_pack(made)
    T = derpish.Language(packs=(CHIPS,))
    os.makedirs(GPU, exist_ok=True)
    results = []
    for name, scope, rel, fname, mk in flex:
        rows = mk()
        fn = load_python(rel, fname)
        py = [python_says(fn, r) for r in rows]
        prog = lower.Program(T, name, scope, "it")
        kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
        interp = [metal.bits.interpreter(T, name, scope, "it", r) for r in rows]
        agree_py_interp = sum(a == b for a, b in zip(py, interp))
        c_src = to_c.CWriter(prog, "derpish").source()
        slug = metal.slug(name)
        open(os.path.join(GPU, slug + ".c"), "w").write(c_src)
        open(os.path.join(GPU, slug + ".cu"), "w").write(cuda_file(c_src, len(prog.inputs), managed=False))
        open(os.path.join(GPU, slug + ".unified.cu"), "w").write(cuda_file(c_src, len(prog.inputs), managed=True))
        for variant in to_wgsl.VARIANTS:
            try:
                open(os.path.join(GPU, "%s.%s.wgsl" % (slug, variant)), "w").write(to_wgsl.WGSLWriter(prog, variant).source())
            except Exception as e:  # noqa: BLE001
                results.append({"program": name, "target": variant, "rows": len(rows), "note": "not written: %s" % e})
        inp, n, nw = modern.pack(prog, rows)
        open(os.path.join(GPU, slug + ".in.bin"), "wb").write(inp)
        with open(os.path.join(GPU, slug + ".python.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["row", "answer"])
            w.writerows(enumerate(py))
        for target in TARGETS:
            d = tempfile.mkdtemp()
            try:
                if target == "c":
                    lib, d2 = metal.build(c_src, slug)
                    yes, known, val, dt = metal.run_c(lib.derpish, prog, rows, repeat=20)
                    big = rows * 50
                    _, _, _, t_big = metal.run_c(lib.derpish, prog, big, repeat=3)
                    ms = dt * 1000
                    note = "%.1f ms per million rows" % (t_big * 1000 * 1_000_000 / len(big))
                elif target.startswith("cuda"):
                    yes, known, val = run_emulated(c_src, len(prog.inputs), prog, rows, d)
                    ms, note = None, "the .cu's logic, run serially on the CPU; GPU runs are the boxes' (gpu/)"
                else:
                    r = modern.run_target(target, T, name, scope, "it", rows, d, write=False)
                    yes, known, val = r["planes"]
                    ms, note = r["ms"], ""
            except (subprocess.CalledProcessError, OSError, ImportError, NotImplementedError) as e:
                results.append({"program": name, "target": target, "rows": len(rows), "note": "did not run: %s" % str(e)[:120]})
                continue
            finally:
                shutil.rmtree(d, ignore_errors=True)
            got = [prog.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i])) for i in range(len(rows))]
            results.append({"program": name, "target": target, "rows": len(rows),
                            "agree with Derpish": sum(a == b for a, b in zip(got, interp)),
                            "agree with Python": sum(a == b for a, b in zip(got, py)),
                            "Derpish agrees with Python": agree_py_interp,
                            "held where Python answered": sum(a == "held" and b != "held" for a, b in zip(got, py)),
                            "ms": round(ms, 3) if ms is not None else "", "note": note})
            print(results[-1], flush=True)
    with open(os.path.join(HERE, "out", "chips.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["program", "target", "rows", "agree with Derpish", "agree with Python",
                               "Derpish agrees with Python", "held where Python answered", "ms", "note"], extrasaction="ignore")
        w.writeheader()
        w.writerows(results)


if __name__ == "__main__":
    main()
