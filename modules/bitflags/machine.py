"""Bit-flag planes lowered to machine code, from the same rows (Will 2026-12-19: "does it help the machine
languages too, since they dig that sort of thing being done for them in advance?").

One question from questions.csv becomes one kernel per form and per rung:
  forms   flag-major   one bit per member per flag, 64 members to a word (the transposed planes)
          packed       one int per member per plane (member-major, what the BI fields read)
          wide         one byte per flag per member (0 no, 1 yes, 2 held, 3 not recorded; coded fields hold
                       the values.csv code, -1 held, -2 not recorded)
          tall         member, attr, value rows (DuckDB only: pivoted at query time)
  rungs   C at -O3 for plain x86-64, C at -O3 -march=native (AVX-512 with VPOPCNTQ here), WebAssembly with
          128-bit SIMD run by Node's V8 (as in a browser), DuckDB.

The logic is never written here: both / any of / not come from modules/derpish/rows/lowering.csv (through
ops.csv), and `is` and `has` from ops.csv. emit() turns those formulas into C or SQL text; only the leaves
(how a form stores one flag) differ by form. Every kernel returns yes / no / held / not recorded counts, and
every count must equal the row-by-row reference from the tall answers, or the run fails.

A count of the members in a flag-major plane is a distinct-member count: each member is one bit, so a
cohort's distinct count is a popcount, with no hash table.

Run: python machine.py [--n 1000000] [--reps 15]  -> machine.csv
Needs clang, wasm-ld and node for the WASM rung; duckdb and numpy.
"""
import argparse
import csv
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

import bitflags as B
import synth

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = ("chronic", "profile")
PLANES = ("yes", "known", "held")
CHUNK = 100_000


# ------------------------------------------------------------------ data: synthetic robots, in chunks
def lanes(R):
    """Global lane indexes: yes lanes (code fields get one per code bit) and flag lanes (known / held)."""
    ylanes, flanes = {}, {}
    for s in SETS:
        for name, b in B.lanes_of(R, s, "yes"):
            ylanes[name] = (len(ylanes), s, b)
        for f in R.flags_of(s):
            flanes[f["flag"]] = (len(flanes), s, int(f["bit"]))
    return ylanes, flanes


def chunk(R, seed, n, trees):
    robots = []
    members, claims = synth.build(n, seed=seed, robots=robots)
    tall = {}
    tall["chronic"] = B.derive(R, "chronic", members, claims, synth.AS_OF, R.sets["chronic"]["version"])
    tall["profile"] = synth.profile(robots, seed=seed)
    ents = sorted(members)
    idx = {e: i for i, e in enumerate(ents)}
    out = {}
    ans = {e: {} for e in ents}
    for s in SETS:
        t, h = tall[s]
        packed = B.pack(R, s, t, h)
        for p in PLANES:
            out["%s_%s" % (s, p)] = np.array([packed.get(e, {}).get(p, 0) for e in ents], dtype=np.uint64)
        pre = R.sets[s]["attr_prefix"]
        for (e, a), (v, _) in B.tall_answers(t, h).items():
            ans[e][a[len(pre):]] = v
    # the reference: row by row, from the tall answers, not from the planes
    out["ref"] = np.array([[sum(1 for e in ents if B.reference(tr, ans[e]) == want)
                            for want in ("yes", "no", "held", None)] for tr in trees], dtype=np.int64)
    # wide and tall, from the same tall answers
    flags = [(s, f) for s in SETS for f in R.flags_of(s)]
    wide = np.zeros((len(flags), len(ents)), dtype=np.int8)
    trows = []
    for j, (s, f) in enumerate(flags):
        name = f["flag"]
        for e in ents:
            v = ans[e].get(name)
            if v is None:
                c = 3 if f["kind"] == "flag" else -2
            elif v == "held":
                c = 2 if f["kind"] == "flag" else -1
            elif f["kind"] == "flag":
                c = 1 if v == "yes" else 0
            else:
                c = R.code(s, name, v)
            wide[j, idx[e]] = c
            if v is not None:
                trows.append((idx[e], j, c))
    out["wide"] = wide
    out["tall"] = np.array(trows, dtype=np.int32).reshape(-1, 3)
    return out


def data(R, n, trees, cache):
    path = os.path.join(cache, "machine-%d.npz" % n)
    key = json.dumps([q["expr"] for q in R.questions])
    if os.path.exists(path):
        z = np.load(path)
        if str(z["key"]) == key:
            return {k: z[k] for k in z.files}
    parts = []
    for c in range(0, n, CHUNK):
        t0 = time.time()
        parts.append(chunk(R, 1217 + c // CHUNK, min(CHUNK, n - c), trees))
        print("  robots %d-%d built in %.0f s" % (c, c + min(CHUNK, n - c), time.time() - t0), flush=True)
    out = {}
    base = 0
    talls = []
    for p in parts:
        t = p["tall"].copy()
        t[:, 0] += base
        talls.append(t)
        base += p["chronic_yes"].shape[0]
    for k in parts[0]:
        if k == "ref":
            out[k] = sum(p[k] for p in parts)
        elif k == "wide":
            out[k] = np.concatenate([p[k] for p in parts], axis=1)
        elif k != "tall":
            out[k] = np.concatenate([p[k] for p in parts])
    out["tall"] = np.concatenate(talls)
    os.makedirs(cache, exist_ok=True)
    np.savez(path, key=key, **out)
    return out


def flag_major(R, d, n):
    """Transposes the packed planes: one row of 64-bit words per lane, bit i = member i (zero-padded)."""
    ylanes, flanes = lanes(R)
    words = (n + 63) // 64
    planes = {}
    for p in PLANES:
        lane_map = ylanes if p == "yes" else flanes
        arr = np.zeros((len(lane_map), words * 8), dtype=np.uint8)
        for name, (i, s, b) in lane_map.items():
            bits = ((d["%s_%s" % (s, p)] >> np.uint64(b)) & np.uint64(1)).astype(np.uint8)
            packed = np.packbits(bits, bitorder="little")
            arr[i, :packed.size] = packed
        planes[p] = np.ascontiguousarray(arr.view(np.uint64))
    return planes, words


# ------------------------------------------------------------------ emit: ops.csv formulas -> C or SQL text
def formula_text(text, env):
    """An ops / lowering formula as C-like text: & | and ~x written as (all & ~x)."""
    toks, pos = B.TOK.findall(text), [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def atom():
        t = take()
        if t == "~":
            return "(all & ~%s)" % atom()
        if t == "(":
            v = expr()
            take()
            return "(%s)" % v
        return env[t]

    def term():
        v = atom()
        while peek() == "&":
            take()
            v = "%s & %s" % (v, atom())
        return v

    def expr():
        v = term()
        while peek() == "|":
            take()
            v = "%s | %s" % (v, term())
        return v

    return expr()


def emit(R, tree, leaf, lines, tmp):
    """Appends (text, name) statements that compute tree's yes, known and held; returns the three names.
    leaf(op, args) gives a leaf's three expressions in the form's own storage."""
    def new(text):
        name = "t%d" % tmp[0]
        tmp[0] += 1
        lines.append((text, name))
        return name

    op, args = tree
    if op in ("has", "is"):
        y, k, h = leaf(op, args)
        k = new(k)
        return new(y), k, new(h)
    env = {"all": "all"}
    for i, a in enumerate(args, 1):
        env["y%d" % i], env["k%d" % i], env["h%d" % i] = emit(R, a, leaf, lines, tmp)
    row = R.ops[op]
    env["known"] = new(formula_text(row["known"], env))
    return new(formula_text(row["yes"], env)), env["known"], new(formula_text(row["held"], env))


def c_leaf(R, form, ylanes, flanes):
    def leaf(op, args):
        f = args[0]
        s, row = R.find(f)
        b, w = int(row["bit"]), int(row["width"])
        fi = flanes[f][0]
        if form == "flag":
            k, h = "K[%d*words+w]" % fi, "H[%d*words+w]" % fi
            if op == "has":
                return "Y[%d*words+w]" % ylanes[f][0], k, h
            code, eq = R.code(s, f, args[1]), []
            for i in range(w):
                lane = "Y[%d*words+w]" % ylanes["%s#%d" % (f, i)][0]
                eq.append(lane if (code >> i) & 1 else "(all & ~%s)" % lane)
            return "(%s & %s)" % (" & ".join(eq), k), k, h
        if form == "packed":
            col = lambda p: "(%s_%s[i] >> %d)" % (s, p, b)
            k, h = "(%s & 1)" % col("known"), "(%s & 1)" % col("held")
            if op == "has":
                return "(%s & 1)" % col("yes"), k, h
            return "((uint64_t)((%s & %d) == %d) & %s)" % (col("yes"), (1 << w) - 1, R.code(s, f, args[1]), k), k, h
        x = "W[%d*n+i]" % fi  # wide
        if op == "has":
            return "(uint64_t)(%s == 1)" % x, "(uint64_t)(%s <= 1)" % x, "(uint64_t)(%s == 2)" % x
        return "(uint64_t)(%s == %d)" % (x, R.code(s, f, args[1])), "(uint64_t)(%s >= 0)" % x, "(uint64_t)(%s == -1)" % x
    return leaf


def c_source(R, trees):
    ylanes, flanes = lanes(R)
    out = ["#include <stdint.h>",
           "/* Generated by machine.py from questions.csv, ops.csv and derpish/rows/lowering.csv. */"]
    for qi, tree in enumerate(trees):
        for form in ("flag", "packed", "wide"):
            lines, tmp = [], [0]
            y, k, h = emit(R, tree, c_leaf(R, form, ylanes, flanes), lines, tmp)
            body = "\n".join("    uint64_t %s = %s;" % (nm, tx) for tx, nm in lines)
            if form == "flag":
                out.append("""void q%d_flag(const uint64_t *Y, const uint64_t *K, const uint64_t *H, uint64_t words,
                uint64_t n, uint64_t *out) {
  uint64_t cy = 0, ck = 0, ch = 0;
  for (uint64_t w = 0; w < words; w++) {
    uint64_t all = (w == words - 1 && (n & 63)) ? ((1ULL << (n & 63)) - 1) : ~0ULL;
%s
    cy += __builtin_popcountll(%s); ck += __builtin_popcountll(%s); ch += __builtin_popcountll(%s);
  }
  out[0] = cy; out[1] = ck - cy; out[2] = ch; out[3] = n - ck - ch;
}""" % (qi, body, y, k, h))
            elif form == "packed":
                out.append("""void q%d_packed(const uint64_t *chronic_yes, const uint64_t *chronic_known,
                  const uint64_t *chronic_held, const uint64_t *profile_yes, const uint64_t *profile_known,
                  const uint64_t *profile_held, uint64_t n, uint64_t *out) {
  uint64_t cy = 0, ck = 0, ch = 0, all = 1;
  for (uint64_t i = 0; i < n; i++) {
%s
    cy += %s; ck += %s; ch += %s;
  }
  out[0] = cy; out[1] = ck - cy; out[2] = ch; out[3] = n - ck - ch;
}""" % (qi, body, y, k, h))
            else:
                out.append("""void q%d_wide(const int8_t *W, uint64_t n, uint64_t *out) {
  uint64_t cy = 0, ck = 0, ch = 0, all = 1;
  for (uint64_t i = 0; i < n; i++) {
%s
    cy += %s; ck += %s; ch += %s;
  }
  out[0] = cy; out[1] = ck - cy; out[2] = ch; out[3] = n - ck - ch;
}""" % (qi, body, y, k, h))
    return "\n\n".join(out) + "\n"


# ------------------------------------------------------------------ WGSL (WebGPU): flag-major over 32-bit words
def wgsl_source(R, tree):
    """One compute shader: one thread per 32-member word, counts summed per workgroup, then once globally."""
    ylanes, flanes = lanes(R)
    lines, tmp = [], [0]
    y, k, h = emit(R, tree, c_leaf(R, "flag", ylanes, flanes), lines, tmp)
    body = "\n".join("  let %s: u32 = %s;" % (nm, tx) for tx, nm in lines)
    body, y, k, h = (re.sub(r"\ball\b", "allm", x) for x in (body, y, k, h))  # all() is a WGSL built-in
    return """// Generated by machine.py from questions.csv, ops.csv and derpish/rows/lowering.csv.
struct P { words: u32, n: u32, pad0: u32, pad1: u32 }
@group(0) @binding(0) var<uniform> p: P;
@group(0) @binding(1) var<storage, read> Y: array<u32>;
@group(0) @binding(2) var<storage, read> K: array<u32>;
@group(0) @binding(3) var<storage, read> H: array<u32>;
@group(0) @binding(4) var<storage, read_write> out: array<atomic<u32>, 3>;
var<workgroup> part: array<atomic<u32>, 3>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32,
        @builtin(num_workgroups) nwg: vec3<u32>) {
  let w = gid.x + gid.y * nwg.x * 256u;
  if (w < p.words) {
  let words = p.words;
  let rest = p.n & 31u;
  var allm: u32 = 0xffffffffu;
  if (w == words - 1u && rest != 0u) { allm = (1u << rest) - 1u; }
%s
  atomicAdd(&part[0], countOneBits(%s));
  atomicAdd(&part[1], countOneBits(%s));
  atomicAdd(&part[2], countOneBits(%s));
  }
  workgroupBarrier();
  if (li == 0u) {
    atomicAdd(&out[0], atomicLoad(&part[0]));
    atomicAdd(&out[1], atomicLoad(&part[1]));
    atomicAdd(&out[2], atomicLoad(&part[2]));
  }
}
""" % (body, y, k, h)


def dump(R, trees, d, planes, n, folder):
    """Writes what gpu.html needs: 32-bit flag-major planes, the shaders and the reference counts."""
    os.makedirs(folder, exist_ok=True)
    words32 = (n + 31) // 32
    for k, a in (("Y", planes["yes"]), ("K", planes["known"]), ("H", planes["held"])):
        a32 = np.ascontiguousarray(a).view(np.uint32)[:, :words32]  # little-endian: word w = members 32w..32w+31
        np.ascontiguousarray(a32).tofile(os.path.join(folder, k + ".bin"))
    man = {"n": n, "words": words32, "questions": [
        {"id": q["id"], "label": q["label"], "expr": q["expr"], "wgsl": wgsl_source(R, t),
         "reference": [int(x) for x in d["ref"][i]]} for i, (q, t) in enumerate(zip(R.questions, trees))]}
    with open(os.path.join(folder, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print("wrote %s: %d members, %d words per lane" % (folder, n, words32))


# ------------------------------------------------------------------ SQL (DuckDB): packed, wide, tall
def sql(R, tree, form):
    ylanes, flanes = lanes(R)
    flags = [f for s in SETS for f in R.flags_of(s)]

    def leaf(op, args):
        f = args[0]
        s, row = R.find(f)
        b, w = int(row["bit"]), int(row["width"])
        if form == "packed":
            col = lambda p: "(%s_%s >> %d)" % (s, p, b)
            k, h = "(%s & 1)" % col("known"), "(%s & 1)" % col("held")
            if op == "has":
                return "(%s & 1)" % col("yes"), k, h
            return "((%s & %d) = %d)::UBIGINT & %s" % (col("yes"), (1 << w) - 1, R.code(s, f, args[1]), k), k, h
        x = '"%s"' % f
        if op == "has":
            return "(%s = 1)::UBIGINT" % x, "(%s <= 1)::UBIGINT" % x, "(%s = 2)::UBIGINT" % x
        return "(%s = %d)::UBIGINT" % (x, R.code(s, f, args[1])), "(%s >= 0)::UBIGINT" % x, "(%s = -1)::UBIGINT" % x

    lines, tmp = [], [0]
    y, k, h = emit(R, tree, leaf, lines, tmp)
    # inline the temporaries (DuckDB has no per-row variables)
    exprs = {}
    for tx, nm in lines:
        tx = re.sub(r"\bt\d+\b", lambda m: "(%s)" % exprs[m.group(0)], tx)
        exprs[nm] = tx
    fin = lambda v: re.sub(r"\ball\b", "1::UBIGINT", exprs.get(v, v))  # 'all' is one row here
    sel = "SELECT sum(%s) AS y, sum(%s) AS k, sum(%s) AS h, count(*) AS n FROM %s" % (
        fin(y), fin(k), fin(h), "packed" if form == "packed" else "%s")
    if form == "packed":
        return sel
    if form == "wide":
        return sel % "wide"
    piv = ", ".join("coalesce(max(CASE WHEN a = %d THEN v END), %d) AS \"%s\"" %
                    (flanes[f["flag"]][0], 3 if f["kind"] == "flag" else -2, f["flag"]) for f in flags)
    return sel % ("(SELECT m.m, %s FROM members m LEFT JOIN tall t ON t.m = m.m GROUP BY m.m) p" % piv)


# ------------------------------------------------------------------ runners
def build_native(src, d, arch):
    c, so = os.path.join(d, "k.c"), os.path.join(d, "k-%s.so" % arch)
    open(c, "w").write(src)
    flags = ["-O3", "-shared", "-fPIC", "-Wno-invalid-feature-combination"] + (["-march=native"] if arch == "native" else ["-march=x86-64"])
    subprocess.run(["clang"] + flags + [c, "-o", so], check=True)
    return ctypes.CDLL(so)


def time_it(fn, reps):
    ts = []
    for _ in range(reps):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return float(np.median(ts))


def run_native(lib, trees, d, planes, words, n, reps):
    u64p = ctypes.POINTER(ctypes.c_uint64)
    ptr = lambda a: a.ctypes.data_as(u64p)
    out = np.zeros(4, dtype=np.uint64)
    res = []
    cols = [d["%s_%s" % (s, p)] for s in SETS for p in PLANES]
    wide = np.ascontiguousarray(d["wide"])
    for qi in range(len(trees)):
        calls = {
            "flag-major": lambda: getattr(lib, "q%d_flag" % qi)(ptr(planes["yes"]), ptr(planes["known"]),
                                                               ptr(planes["held"]), ctypes.c_uint64(words),
                                                               ctypes.c_uint64(n), ptr(out)),
            "packed": lambda: getattr(lib, "q%d_packed" % qi)(*[ptr(c) for c in cols], ctypes.c_uint64(n), ptr(out)),
            "wide": lambda: getattr(lib, "q%d_wide" % qi)(wide.ctypes.data_as(ctypes.c_void_p),
                                                         ctypes.c_uint64(n), ptr(out)),
        }
        for form, call in calls.items():
            call()
            got = [int(x) for x in out]
            res.append((qi, form, got, time_it(call, reps)))
    return res


JS = r"""
const fs = require('fs');
const [wasmPath, dir, n, words, nq, reps] = [process.argv[2], process.argv[3], ...process.argv.slice(4).map(Number)];
const bin = f => fs.readFileSync(dir + '/' + f);
const blobs = {Y: bin('Y.bin'), K: bin('K.bin'), H: bin('H.bin'), W: bin('W.bin')};
for (const s of ['chronic', 'profile']) for (const p of ['yes', 'known', 'held']) blobs[s + '_' + p] = bin(s + '_' + p + '.bin');
const total = Object.values(blobs).reduce((a, b) => a + b.length + 64, 0) + 4096;
const mem = new WebAssembly.Memory({initial: Math.ceil((total + 1048576) / 65536) + 16});
const inst = new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(wasmPath)), {env: {memory: mem}});
const at = {}; let off = 1048576;
for (const [k, b] of Object.entries(blobs)) { at[k] = off; new Uint8Array(mem.buffer, off, b.length).set(b); off += Math.ceil((b.length + 64) / 64) * 64; }
const out = off; const res = [];
const read = () => Array.from(new BigUint64Array(mem.buffer, out, 4)).map(Number);
for (let q = 0; q < nq; q++) {
  const calls = {
    'flag-major': () => inst.exports['q' + q + '_flag'](at.Y, at.K, at.H, BigInt(words), BigInt(n), out),
    'packed': () => inst.exports['q' + q + '_packed'](at.chronic_yes, at.chronic_known, at.chronic_held, at.profile_yes, at.profile_known, at.profile_held, BigInt(n), out),
    'wide': () => inst.exports['q' + q + '_wide'](at.W, BigInt(n), out),
  };
  for (const [form, f] of Object.entries(calls)) {
    f(); const got = read(); const ts = [];
    for (let r = 0; r < reps; r++) { const t = performance.now(); f(); ts.push(performance.now() - t); }
    ts.sort((a, b) => a - b);
    res.push([q, form, got, ts[Math.floor(ts.length / 2)]]);
  }
}
console.log(JSON.stringify(res));
"""


def run_wasm(src, trees, d, planes, words, n, reps, tmp):
    c, w = os.path.join(tmp, "k.c"), os.path.join(tmp, "k.wasm")
    open(c, "w").write(src)
    subprocess.run(["clang", "--target=wasm32", "-O3", "-msimd128", "-nostdlib", "-ffreestanding",
                    "-Wl,--no-entry", "-Wl,--export-all", "-Wl,--import-memory", c, "-o", w], check=True)
    for k, a in (("Y", planes["yes"]), ("K", planes["known"]), ("H", planes["held"]), ("W", d["wide"])):
        np.ascontiguousarray(a).tofile(os.path.join(tmp, k + ".bin"))
    for s in SETS:
        for p in PLANES:
            d["%s_%s" % (s, p)].tofile(os.path.join(tmp, "%s_%s.bin" % (s, p)))
    js = os.path.join(tmp, "run.js")
    open(js, "w").write(JS)
    r = subprocess.run(["node", js, w, tmp, str(n), str(words), str(len(trees)), str(reps)],
                       check=True, capture_output=True, text=True)
    return [(q, f, g, ms) for q, f, g, ms in json.loads(r.stdout)]


def run_duck(R, trees, d, n, reps):
    import duckdb
    con = duckdb.connect()
    con.register("p_df", {k: d[k] for k in ("%s_%s" % (s, p) for s in SETS for p in PLANES)})
    con.execute("CREATE TABLE packed AS SELECT * FROM p_df")
    flags = [f["flag"] for s in SETS for f in R.flags_of(s)]
    con.register("w_df", {f: d["wide"][j] for j, f in enumerate(flags)})
    con.execute("CREATE TABLE wide AS SELECT * FROM w_df")
    t = d["tall"]
    con.register("t_df", {"m": t[:, 0], "a": t[:, 1].astype(np.int16), "v": t[:, 2].astype(np.int16)})
    con.execute("CREATE TABLE tall AS SELECT * FROM t_df")
    con.execute("CREATE TABLE members AS SELECT range::INTEGER AS m FROM range(%d)" % n)
    res = []
    for qi, tree in enumerate(trees):
        for form in ("packed", "wide", "tall"):
            q = sql(R, tree, form)
            run = lambda: con.execute(q).fetchone()
            y, k, h, cnt = run()
            got = [int(y), int(k) - int(y), int(h), int(cnt) - int(k) - int(h)]
            res.append((qi, form, got, time_it(run, max(3, reps // 3) if form == "tall" else reps)))
    return res


def main(argv=None, R=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1_000_000)
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "bitflags"))
    ap.add_argument("--out", default=os.path.join(HERE, "machine.csv"))
    ap.add_argument("--dump", help="write planes + WGSL shaders + reference counts here for gpu.html, then stop")
    ap.add_argument("--rungs", default="c,wasm,duckdb", help="any of c, wasm, duckdb")
    a = ap.parse_args(argv)
    R = R or B.Rows()
    rungs = set(a.rungs.split(","))
    if "wasm" in rungs and not (shutil.which("node") and shutil.which("wasm-ld")):
        print("no node or wasm-ld here: skipping the WebAssembly rung")
        rungs.discard("wasm")
    trees = [B.parse(q["expr"]) for q in R.questions]
    print("building %d robots (cached after the first run)" % a.n, flush=True)
    d = data(R, a.n, trees, a.cache)
    n = d["chronic_yes"].shape[0]
    planes, words = flag_major(R, d, n)
    if a.dump:
        dump(R, trees, d, planes, n, a.dump)
        return 0
    src = c_source(R, trees)
    rows, wrong = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        runs = []
        for arch, label in (("x86-64", "C -O3, plain x86-64"), ("native", "C -O3 -march=native (AVX-512)"))[
                :2 if "c" in rungs else 0]:
            lib = build_native(src, tmp, arch)
            runs += [(label,) + r for r in run_native(lib, trees, d, planes, words, n, a.reps)]
        if "wasm" in rungs:
            runs += [("WebAssembly SIMD (Node V8)",) + r for r in run_wasm(src, trees, d, planes, words, n, a.reps, tmp)]
        if "duckdb" in rungs:
            runs += [("DuckDB %s" % __import__("duckdb").__version__,) + r for r in run_duck(R, trees, d, n, a.reps)]
    for rung, qi, form, got, ms in runs:
        ref = [int(x) for x in d["ref"][qi]]
        ok = got == ref
        wrong += not ok
        rows.append({"question": R.questions[qi]["id"], "rung": rung, "form": form, "rows": n,
                     "ms": "%.3f" % ms, "m_rows_per_s": "%.0f" % (n / ms / 1000),
                     "yes": got[0], "no": got[1], "held": got[2], "not_recorded": got[3],
                     "matches_reference": "yes" if ok else "NO (reference %s)" % ref})
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        by.setdefault((r["rung"], r["form"]), []).append(float(r["ms"]))
    print("%d robots, %d questions, CPU %s" % (n, len(trees), platform.processor() or platform.machine()))
    for (rung, form), ms in by.items():
        print("  %-36s %-10s median %8.3f ms  (range %.3f-%.3f)" % (rung, form, float(np.median(ms)), min(ms), max(ms)))
    print("answers that differ from the reference: %d of %d" % (wrong, len(rows)))
    return 0 if wrong == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
