# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Practical impact of step order on the metal back ends (Rust, WASM, DuckDB) vs the interpreter."""
import sys, os, random, copy, csv, shutil, tempfile, traceback, json
M = sys.argv[1]; sys.path.insert(0, M); sys.path.insert(0, os.path.dirname(M))
import bits, lower, metal, modern, to_lang

def topo(steps):
    names = {s["name"] for s in steps}
    need = {s["name"]: {a for a in (s["args"].split("|") if s["args"] else []) if a in names and a != s["name"]} for s in steps}
    out, done = [], set()
    while len(out) < len(steps):
        nxt = next((s for s in steps if s["name"] not in done and need[s["name"]] <= done), None)
        if nxt is None: raise ValueError("cycle")
        out.append(nxt); done.add(nxt["name"])
    return out

T = lower.dl.Language(packs=bits.PACKS)
orig = {k: list(v) for k, v in T.steps.items()}
def variants(key, n=5):
    base = orig[key]; vs = [("source", base), ("reversed", base[::-1])]
    for i in range(n):
        r = random.Random(i); b = list(base); r.shuffle(b); vs.append(("shuffle%d" % i, b))
    return vs + [(name + "+topo", topo(s)) for name, s in vs[1:]]

out = []
# A: every program x lowering (does lower.Program accept the order?)
for key in sorted(orig):
    prog, scope = key
    p = T.program(prog, scope)
    if p is None: continue
    arg = p["takes"].split("|")[0]
    try:
        lower.Program(T, prog, scope, arg); ok0 = True
    except Exception as e:
        ok0 = False
    if not ok0: continue
    src0 = to_lang.Writer(lower.Program(T, prog, scope, arg), "derpish", "rust").source()
    for name, st in variants(key):
        T.steps[key] = st
        try:
            src = to_lang.Writer(lower.Program(T, prog, scope, arg), "derpish", "rust").source()
            res = "same code" if src == src0 else "different code"
        except Exception as e:
            res = "refused: %s %s" % (type(e).__name__, str(e)[:60])
        T.steps[key] = orig[key]
        out.append({"part": "lower", "program": prog, "scope": scope, "steps": len(orig[key]), "order": name, "result": res})
# B: run the 3 metal cases on real targets per order
for program, scope, arg, mk in metal.CASES:
    rows = mk()[:5000]
    p = T.program(program, scope); key = (p["program"], p["scope"])
    for name, st in variants(key, 3):
        T.steps[key] = st
        for target in ["rust", "wasm", "duckdb"]:
            d = tempfile.mkdtemp()
            try:
                r = modern.run_target(target, T, program, scope, arg, rows, d, write=False)
                res = "agree %d/%d" % (r["agree"], r["rows"])
            except Exception as e:
                res = "refused: %s %s" % (type(e).__name__, str(e)[:60])
            finally:
                shutil.rmtree(d, ignore_errors=True)
            out.append({"part": "run", "program": program, "scope": scope, "steps": len(st), "order": name, "target": target, "result": res})
        T.steps[key] = orig[key]
w = csv.DictWriter(open(sys.argv[2], "w", newline=""), ["part", "program", "scope", "steps", "order", "target", "result"]); w.writeheader(); w.writerows(out)
