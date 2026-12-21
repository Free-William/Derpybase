"""The flex: the same Derpish rows the fork made from our Python, run on every chip back end we have.

Will (2026-12-20 22:18Z): make the fork, try to break it, and "make it CUDA or chip code or any of the ones we already
can". The fork's programs were translated from Python by py2derp.py; the ones whose every word has a lowering row
(modules/derpish/rows/lowering.csv) go down the metal ladder unchanged (findings/metal): C, Rust, WASM (V8),
ARM64 NEON and SVE2 (qemu), DuckDB SQL. Each answer is checked three ways: against the Derpish interpreter, against
the ORIGINAL Python function, and against the other back ends. GPU sources are written for the boxes, which have the
GPUs: CUDA for BEAST (NVIDIA RTX 5060), HIP with unified (managed) memory and WGSL for DERPY (AMD, shared memory).
Each CUDA and HIP file (rows/gpu_dialects.csv: dialect x memory mode) is also compiled here as plain C through a small
shim and run on the CPU, so the very file a box compiles is checked first.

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
# The reference answers are the ORIGINAL Python: on the fork branch score.py wears the switch, so ask it for Python.
os.environ["DERPISH_FORK"] = "python"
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
TARGETS = ["c", "rust", "wasm", "arm64-neon", "arm64-sve2", "duckdb"]  # + one per rows/gpu_dialects.csv row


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
            # 'plus 0' first, so a missing value holds instead of reading as a value that isn't 0 (round 1 chip break).
            # Python and the fork's own lace() read a missing flag as no; saying that here needs "is missing" lowered
            # (a core word still to come), since "is empty" is a text word: so the 69 are this wrapper's (breaks.csv 8).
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
# A GPU dialect is a row of rows/gpu_dialects.csv (its allocate, copy, wait and launch spellings): CUDA and HIP differ
# only in those words, so adding a dialect or a memory mode is a row, not code.
SHIM = r"""
/* Lets a generated CUDA or HIP file compile as plain C and run on the CPU, one 'thread' at a time, so the very file a
   box compiles is checked where no GPU is. Included before the file (-include), so the file's own macros step aside. */
#define DERPISH_CPU_SHIM 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct dim3_ { unsigned x; }; static struct dim3_ blockIdx, threadIdx, blockDim, gridDim;
#define __global__
#define __device__
#define ALLOC(p, n) (*(p) = malloc(n), 0)
#define COPY_IN(d, s, n) (memcpy(d, s, n), 0)
#define READ_BACK(h, d, n) (memcpy(h, d, n), 0)
#define ZERO(d, n) (memset(d, 0, n), 0)
#define SYNC() 0
#define CHECK(x) do { if ((int)(x)) { fprintf(stderr, "failed: %s\n", #x); exit(3); } } while (0)
#define LAUNCH(k, g, b, ...) do { gridDim.x = g; blockDim.x = b; for (unsigned bi = 0; bi < (g); bi++) for (unsigned ti = 0; ti < (b); ti++) { blockIdx.x = bi; threadIdx.x = ti; k(__VA_ARGS__); } } while (0)
"""


def gpu_dialects():
    with open(os.path.join(HERE, "rows", "gpu_dialects.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def to_gpu(c_src, k):
    """The C rung's source made a GPU kernel: one GPU thread works one 64-row word (the same bit planes)."""
    s = c_src.replace("static inline", "__device__ static inline")
    s = re.sub(r"static inline int fits_add\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_add(i32 a, i32 b) { long long o = (long long)a + b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = re.sub(r"static inline int fits_sub\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_sub(i32 a, i32 b) { long long o = (long long)a - b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = re.sub(r"static inline int fits_mul\(i32 a, i32 b\) \{[^}]*\}",
               "static inline int fits_mul(i32 a, i32 b) { long long o = (long long)a * b; return o >= -2147483648LL && o <= 2147483647LL; }", s)
    s = s.replace("void derpish(", "__global__ void derpish(")
    s = re.sub(r"(?<!long )\blong\b(?! long)", "long long", s)  # Windows keeps long at 32 bits (blind round)
    s = re.sub(r"for \(long long w = 0; w \* LANES < n; w\+\+\) \{",
               "{ long long w = (long long)blockIdx.x * blockDim.x + threadIdx.x; if (w * LANES >= n) return;", s, count=1)
    ins = "".join(" i32 *d%d; u64 *dv%d;\n" % (j, j) for j in range(k))
    alloc = "".join(" CHECK(ALLOC(&d%d, nw * 256)); CHECK(ALLOC(&dv%d, nw * 8));\n" % (j, j) for j in range(k))
    copy = "".join(" CHECK(COPY_IN(d%d, p[%d], nw * 256)); CHECK(COPY_IN(dv%d, p[%d], nw * 8));" % (j, 2 * j, j, 2 * j + 1) for j in range(k))
    call = ", ".join("d%d, dv%d" % (j, j) for j in range(k))
    reads = "".join(" p[%d] = malloc(nw * 256); if (fread(p[%d], 4, nw * 64, f)) {}; p[%d] = malloc(nw * 8); if (fread(p[%d], 8, nw, f)) {};\n"
                    % (2 * j, 2 * j, 2 * j + 1, 2 * j + 1) for j in range(k))
    # Two timings (blind round, Gemini on DERPY): the kernel alone, and the whole trip a caller pays (inputs in, kernel,
    # answers back where the CPU reads them), which is where device, unified and pinned memory differ.
    main = ("int main(int argc, char **argv) {\n FILE *f = fopen(argv[1], \"rb\"); long long n; int k;\n"
            " if (!f || fread(&n, 8, 1, f) != 1 || fread(&k, 4, 1, f) != 1) return 2; long long nw = (n + 63) / 64; void *p[%d];\n"
            "%s%s%s"
            " u64 *yes, *known; i32 *val; CHECK(ALLOC(&yes, nw * 8)); CHECK(ALLOC(&known, nw * 8)); CHECK(ALLOC(&val, nw * 256));\n"
            " CHECK(ZERO(yes, nw * 8)); CHECK(ZERO(known, nw * 8)); CHECK(ZERO(val, nw * 256));\n"
            " u64 *hy = (u64 *)malloc(nw * 8), *hk = (u64 *)malloc(nw * 8); i32 *hv = (i32 *)malloc(nw * 256);\n"
            " int threads = 128; int blocks = (int)((nw + threads - 1) / threads);\n"
            "%s\n"
            " LAUNCH(derpish, blocks, threads, %s, n, yes, known, val); CHECK(SYNC());\n"
            " CHECK(READ_BACK(hy, yes, nw * 8)); CHECK(READ_BACK(hk, known, nw * 8)); CHECK(READ_BACK(hv, val, nw * 256));\n"
            " int reps = argc > 3 ? atoi(argv[3]) : 0; if (reps > 0) {\n"
            "  double t0 = now_ms(); for (int r = 0; r < reps; r++) { LAUNCH(derpish, blocks, threads, %s, n, yes, known, val); CHECK(SYNC()); }\n"
            "  double t1 = now_ms(); for (int r = 0; r < reps; r++) {%s LAUNCH(derpish, blocks, threads, %s, n, yes, known, val); CHECK(SYNC());"
            " CHECK(READ_BACK(hy, yes, nw * 8)); CHECK(READ_BACK(hk, known, nw * 8)); CHECK(READ_BACK(hv, val, nw * 256)); }\n"
            "  double t2 = now_ms(); fprintf(stderr, \"%%.4f ms kernel only, %%.4f ms whole trip (in, kernel, back), per run of %%lld rows\\n\","
            " (t1 - t0) / reps, (t2 - t1) / reps, n); }\n"
            " FILE *o = fopen(argv[2], \"wb\"); fwrite(hy, 8, nw, o); fwrite(hk, 8, nw, o); fwrite(hv, 4, nw * 64, o); fclose(o);\n"
            " return 0;\n}\n") % (2 * k, reads, ins, alloc, copy, call, call, copy, call)
    return s, main


def gpu_file(c_src, k, row):
    """The source a box compiles: CUDA (nvcc, BEAST) or HIP (hipcc, DERPY), in one memory mode, all from one row."""
    kern, main = to_gpu(c_src, k)
    pre = row["host_view"].replace("hostview_", "")
    if row["host_view"] == "same":  # one set of buffers: reading back is the CPU reading the shared memory
        view = "#define READ_BACK(h, d, n) (memcpy(h, d, n), 0)\n#define ZERO(d, n) (memset(d, 0, n), 0)\n"
    else:
        view = ("#define READ_BACK(h, d, n) %sMemcpy(h, d, n, %sMemcpyDeviceToHost)\n#define ZERO(d, n) %sMemset(d, 0, n)\n" % (pre, pre, pre))
    view += '#define CHECK(x) do { int e_ = (int)(x); if (e_) { fprintf(stderr, "GPU call failed (error %d): %s\\n", e_, #x); exit(3); } } while (0)\n'
    head = ("/* Generated by findings/fork-repo/chips.py from Derpish rows (via the C rung), row %s/%s of rows/gpu_dialects.csv.\n"
            "   %s\n   For: %s.  Build: %s\n   Run: ./%s lace-row.in.bin out.bin 200   (the last number = timed repeats) */\n"
            "#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <time.h>\n"
            "#ifndef DERPISH_CPU_SHIM\n#include <%s>\n#define ALLOC(p, n) %s\n#define COPY_IN(d, s, n) %s\n%s"
            "#define SYNC() %s\n#define LAUNCH(k, g, b, ...) %s\n#endif\n"
            "static double now_ms(void) { struct timespec t; timespec_get(&t, TIME_UTC); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }\n") % (
        row["dialect"], row["memory"], row["says"], row["box"], row["build"], re.search(r"-o (\S+)", row["build"]).group(1), row["include"], row["alloc"], row["copy_in"],
        view, row["sync"], row["launch"])
    return head + kern + main


def run_on_cpu(path, prog, rows, d):
    """Compile the generated GPU file itself as C through the shim and run it on this CPU."""
    shim, b = os.path.join(d, "shim.h"), os.path.join(d, "gpu-on-cpu")
    open(shim, "w").write(SHIM)
    subprocess.run(["gcc", "-O2", "-x", "c", "-include", shim, "-o", b, path], check=True, capture_output=True)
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
        gpu_files = {}
        for row in gpu_dialects():
            path = os.path.join(GPU, slug + row["ext"])
            open(path, "w").write(gpu_file(c_src, len(prog.inputs), row))
            gpu_files["%s %s (cpu run of the file)" % (row["dialect"], row["memory"])] = path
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
        for target in TARGETS + list(gpu_files):
            d = tempfile.mkdtemp()
            try:
                if target == "c":
                    lib, d2 = metal.build(c_src, slug)
                    yes, known, val, dt = metal.run_c(lib.derpish, prog, rows, repeat=20)
                    big = rows * 50
                    _, _, _, t_big = metal.run_c(lib.derpish, prog, big, repeat=3)
                    ms = dt * 1000
                    note = "%.1f ms per million rows" % (t_big * 1000 * 1_000_000 / len(big))
                elif target in gpu_files:
                    yes, known, val = run_on_cpu(gpu_files[target], prog, rows, d)
                    ms, note = None, "gpu/%s compiled as C and run serially on the CPU; the GPU run is the box's" % os.path.basename(gpu_files[target])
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
