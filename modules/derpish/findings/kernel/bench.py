# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Speed of the Derpish Kernel fork against derpybase_mini.admit, one core, in-memory and file stores.
Writes bench.csv: per size and case, the kernel's time, the fork's time on each rung, and where the fork's time
goes (facts, gate, store). Every timed run is also checked: same admitted and held counts as the kernel.
Run: python3 bench.py [--quick]"""
import csv
import os
import random
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dkernel as D  # noqa: E402
import test_dkernel as TT  # noqa: E402

K = D.K


def load_rows(n, seed=1):
    """A clean first load: approved terms, good values, a few blanks (some declared, some held) and unknown codes."""
    rnd = random.Random(seed)
    good = [t for t in TT.TERMS if t[4] == "supplied" and t[5]]
    out = []
    for i in range(n // 4):
        for a, t, *_ in rnd.sample(good, 4):
            vals = [v for v in TT.VALUES[t] if v is None or not v.strip() or K._type_ok(t, v)]
            out.append(dict(source_row="r%d" % i, entity="cust:%d" % i, attr=a, value=rnd.choice(vals), source="crm",
                            origin=rnd.choice(["observed", "inferred"])))
    return out


def store(path):
    c = K.connect(path)
    K.stage(c, "dict", TT.dictionary())
    K.admit(c, "dict", "2026-01-01T00:00Z")
    return c


def timed(fn):
    t = time.perf_counter()
    r = fn()
    return r, time.perf_counter() - t


def one(n, case, kind, rung, T, built):
    rows = load_rows(n)
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.sqlite") if kind == "file" else ":memory:"
    c = store(path)
    K.stage(c, "b1", rows)
    if case == "restate":   # the same rows again under a new batch: every key already has a current row
        K.admit(c, "b1", "2026-01-02T00:00Z") if rung == "kernel" else D.admit(c, "b1", "2026-01-02T00:00Z", "c", T, built)
        K.stage(c, "b2", rows)
    b, at = ("b2", "2026-01-03T00:00Z") if case == "restate" else ("b1", "2026-01-02T00:00Z")
    if rung == "kernel":
        r, s = timed(lambda: K.admit(c, b, at))
        parts = {}
    else:
        data = c.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                         " WHERE batch_id=?", (b,)).fetchall()
        F, tf = timed(lambda: D.facts(c, sorted(data, key=K._authority(K.DEFAULT_POLICY))))
        _, tg = timed(lambda: D.decide(T, F, rung, built if rung == "c" else None))
        r, s = timed(lambda: D.admit(c, b, at, rung, T, built if rung == "c" else None))
        parts = {"facts s": round(tf, 3), "gate s": round(tg, 3), "store and rest s": round(max(s - tf - tg, 0), 3)}
    c.close()
    return r, s, parts


def main(quick=False):
    T = D.language()
    built = D.build_c(T)
    out = []
    sizes = [20000, 100000] if quick else [20000, 100000, 300000]
    for n in sizes:
        for case in ("first load", "restate"):
            for kind in ("memory", "file"):
                if kind == "file" and n != 100000:
                    continue
                base, ks, _ = one(n, case, kind, "kernel", T, built)
                for rung in ("c", "duckdb") + (("interpret",) if n == 20000 and case == "first load" and kind == "memory" else ()):
                    if case == "restate" and rung != "c":
                        continue
                    r, s, parts = one(n, case, kind, rung, T, built)
                    row = {"rows": n, "case": case, "store": kind, "rung": rung, "kernel s": round(ks, 3), "derpish s": round(s, 3),
                           "speedup": round(ks / s, 2), "kernel rows/s": int(n / ks), "derpish rows/s": int(n / s),
                           "same counts": (base["admitted"], base["held"]) == (r["admitted"], r["held"]),
                           "bulk rows": r.get("fast", 0), "kernel store step rows": r.get("kernel store step", 0)}
                    row.update(parts)
                    out.append(row)
                    print(row)
    # the gate alone: a million fact rows through the C rung vs the interpreter (the spec), per row
    F = D.facts(store(":memory:"), [])
    import itertools
    one_row = {"bad bound": 0, "from": D.LANE_LO, "to": D.LANE_HI, "link part": 0, "term": "approved", "known type": 1,
               "fits type": 1, "versions": 1, "value": "x", "blank ok": 0, "in domain": 1}
    variants = [dict(one_row), dict(one_row, **{"versions": 2}), dict(one_row, value=" "), dict(one_row, **{"in domain": 0}),
                dict(one_row, term="proposed"), dict(one_row, **{"from": 9, "to": 3})]
    big = list(itertools.islice(itertools.cycle(variants), 1000000))
    F = {k: [r[k] for r in big] for k in one_row}
    _, tc = timed(lambda: D.decide(T, F, "c", built))
    small = {k: v[:20000] for k, v in F.items()}
    _, ti = timed(lambda: D.decide(T, small, "interpret"))
    import ctypes
    import numpy as np
    fn, prog, _d = built
    keep, n, nw = D.lanes(prog, F)
    yes, known, val = np.zeros(nw, np.uint64), np.zeros(nw, np.uint64), np.zeros(nw * 64, np.int32)
    args = [a.ctypes.data_as(ctypes.c_void_p) for a in keep] + [ctypes.c_long(n)] + [a.ctypes.data_as(ctypes.c_void_p) for a in (yes, known, val)]
    _, tk = timed(lambda: [fn(*args) for _ in range(10)])
    out.append({"rows": 1000000, "case": "gate only", "store": "", "rung": "c kernel loop (lanes ready)", "derpish s": round(tk / 10, 4),
                "derpish rows/s": int(1e6 / (tk / 10))})
    out.append({"rows": 1000000, "case": "gate only", "store": "", "rung": "c incl. lanes from Python lists", "derpish s": round(tc, 3),
                "derpish rows/s": int(1e6 / tc)})
    out.append({"rows": 20000, "case": "gate only", "store": "", "rung": "interpret", "derpish s": round(ti, 3), "derpish rows/s": int(2e4 / ti)})
    print(out[-3:])
    cols = []
    for r in out:
        cols += [k for k in r if k not in cols]
    with open(os.path.join(HERE, "bench.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    main("--quick" in sys.argv)
