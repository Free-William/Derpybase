# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Why-hard path P4, "one table, four machines": the kernel's gate (gate.csv, a first-match decision table that the
Derpish Kernel fork runs as a chain of either) written once more as a lookup table over the gate's yes/no inputs.

Retracing the timeline put four things side by side that are the same object: a 1960s decision table, a truth table,
an FPGA lookup table (1985) and a bitmap index. If that holds, the gate needs no chain at all: pack the yes/no facts
into a 12-bit key and read the outcome from a 4,096-row table. This try checks that it holds, from rows:

  1. lut.csv: every one of the 4,096 input combinations run through the Derpish interpreter (the spec), so the table
     is generated from the gate rows and never written by hand. Rows the facts can't produce are marked.
  2. table.csv: the same table folded back into a classic decision table (Y / N / - per input, one line per rule),
     by merging combinations that share an outcome. Expanding it must give lut.csv back exactly.
  3. On messy invented batches (the kernel fork's generator), the lookup gives the interpreter's outcome row for row.
  4. Timing: the gather against the interpreter and the C chain on the same fact columns (a note, not a claim).

Run: python3 lut.py [batches]   (writes lut.csv, table.csv, results.csv; exit 1 on any disagreement)"""
import csv
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
KDIR = os.path.join(ROOT, "modules", "derpish", "findings", "kernel")
sys.path.insert(0, KDIR)
import dkernel as D  # noqa: E402
import test_dkernel as TD  # noqa: E402

import numpy as np  # noqa: E402

# The gate's yes/no inputs, in key order (bit 0 first). Each says how it is read from the fact columns; the term
# fact has three states, so it takes two bits and the pair (missing, approved) both set can't happen.
BITS = [("bad", "bad bound is 1"), ("reversed", "to is before from"), ("link", "link part is 1"),
        ("no term", "term is missing"), ("approved", "term is approved"), ("typed", "known type is 1"),
        ("fits", "fits type is 1"), ("disagree", "versions at least 2"),
        ("overlaps", "overlaps is 1"), ("empty", "value is empty"),
        ("blank meant", "blank ok is 1"), ("listed", "in domain is 1")]
N = len(BITS)


def fact_row(key):
    b = [(key >> i) & 1 for i in range(N)]
    return {"bad bound": b[0], "from": 10 if b[1] else 5, "to": 5 if b[1] else 10, "link part": b[2],
            "term": "missing" if b[3] else ("approved" if b[4] else "proposed"), "known type": b[5], "fits type": b[6],
            "versions": 2 if b[7] else 1, "overlaps": b[8], "value": "" if b[9] else "x", "blank ok": b[10],
            "in domain": b[11]}


NAMES = [b for b, _ in BITS]


def implied():
    """implied.csv: what the fact rows guarantee between inputs (if X then Y; 'not Y' for never both). A key that
    breaks one can't come from facts.csv, so the decision table may treat it as don't-care."""
    out = []
    for r in csv.DictReader(open(os.path.join(HERE, "implied.csv"), encoding="utf-8")):
        neg = r["then"].startswith("not ")
        out.append((NAMES.index(r["if"]), NAMES.index(r["then"][4:] if neg else r["then"]), neg))
    return out


IMPLIED = None


def possible(key, rules=None):
    for a, b, neg in (rules if rules is not None else IMPLIED):
        if key >> a & 1 and (key >> b & 1) == (1 if neg else 0):
            return False
    return True


def build_lut(T):
    keys = list(range(1 << N))
    out = D.interpret(T, [fact_row(k) for k in keys])
    return {k: (o if possible(k) else "impossible") for k, o in zip(keys, out)}


def bits_of(cols):
    """The 12-bit key per row, from the fact columns (numpy, set-wise)."""
    c = {k: np.asarray(v) for k, v in cols.items() if k not in ("term", "value")}
    term = np.asarray(cols["term"], dtype=object)
    empty = np.fromiter((v is None or (isinstance(v, str) and v.strip() == "") for v in cols["value"]), bool,
                        len(cols["value"]))
    parts = [c["bad bound"] == 1, c["to"] < c["from"], c["link part"] == 1, term == "missing", term == "approved",
             c["known type"] == 1, c["fits type"] == 1, c["versions"] >= 2,
             c["overlaps"] == 1, empty, c["blank ok"] == 1, c["in domain"] == 1]
    key = np.zeros(len(empty), np.int32)
    for i, p in enumerate(parts):
        key |= p.astype(np.int32) << i
    return key


def fold(lut):
    """Merge combinations with one outcome into cubes (Quine-McCluskey prime implicants, then a greedy cover).
    Impossible combinations are free (don't-care), as a decision-table writer would treat them."""
    rules = []
    for outcome in sorted({o for o in lut.values() if o != "impossible"}):
        on = {k for k, o in lut.items() if o == outcome}
        free = {k for k, o in lut.items() if o == "impossible"}
        cubes = {(k, 0) for k in on | free}   # (value, mask of don't-care bits)
        primes = set()
        while cubes:
            merged, used = set(), set()
            by = {}
            for v, m in cubes:
                by.setdefault(m, []).append(v)
            for m, vs in by.items():
                s = set(vs)
                for v in vs:
                    for i in range(N):
                        bit = 1 << i
                        if m & bit or v & bit:
                            continue
                        if v | bit in s:
                            merged.add((v, m | bit))
                            used.update({(v, m), (v | bit, m)})
            primes |= cubes - used
            cubes = merged
        primes = [p for p in primes if any(covers(p, k) for k in on)]
        left = set(on)
        while left:
            best = max(primes, key=lambda p: (sum(covers(p, k) for k in left), bin(p[1]).count("1")))
            rules.append((outcome, best))
            left -= {k for k in left if covers(best, k)}
    return rules


def covers(cube, k):
    v, m = cube
    return (k & ~m) == (v & ~m)


def cells(cube):
    v, m = cube
    return ["-" if m >> i & 1 else ("Y" if v >> i & 1 else "N") for i in range(N)]


def main(n_batches=60, write=True):
    global IMPLIED
    T = D.language()
    IMPLIED = implied()[:1]   # level 1: only the term's own three states
    loose = fold(build_lut(T))
    IMPLIED = implied()
    fails = []
    lut = build_lut(T)
    order = {r["when"]: float(r["order"]) for r in D.rows("gate.csv")}
    def sink(name):
        return open(os.path.join(HERE, name) if write else os.devnull, "w", newline="", encoding="utf-8")
    with sink("lut.csv") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["key"] + [b for b, _ in BITS] + ["outcome"])
        for k in sorted(lut):
            w.writerow([k] + [(k >> i) & 1 for i in range(N)] + [lut[k]])
    rules = fold(lut)
    rules.sort(key=lambda r: (order.get(r[0], 99), -bin(r[1][1]).count("1")))
    with sink("table.csv") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["rule", "outcome", "gate row"] + [b for b, _ in BITS] + ["combinations"])
        for i, (o, cube) in enumerate(rules, 1):
            w.writerow([i, o, int(order[o])] + cells(cube) + [1 << bin(cube[1]).count("1")])
    # 2: the folded table expands back to the lookup table exactly (first matching rule; rules with different
    # outcomes don't overlap on possible keys, so order doesn't matter, and we check that too)
    for k, o in lut.items():
        if o == "impossible":
            continue
        hits = {r[0] for r in rules if covers(r[1], k)}
        if hits != {o}:
            fails.append("key %d: table gives %s, lookup %s" % (k, sorted(hits), o))
    # 3: messy batches, the lookup against the interpreter row for row
    rnd = random.Random(25)
    c = D.K.connect()
    D.K.stage(c, "dict", TD.dictionary())
    D.K.admit(c, "dict", "2026-01-01T00:00Z")
    rows = []
    for i in range(n_batches):
        rows += TD.batch(rnd, i, "messy" if rnd.random() < 0.6 else "clean")
    D.K.stage(c, "x", rows)
    data = c.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake "
                     "WHERE batch_id='x'").fetchall()
    F = D.facts(c, data)
    t0 = time.perf_counter()
    ref = D.decide(T, F, "interpret")
    t_interp = time.perf_counter() - t0
    table = np.array([lut[k] for k in range(1 << N)], dtype=object)
    t0 = time.perf_counter()
    got = table[bits_of(F)].tolist()
    t_lut = time.perf_counter() - t0
    keys = bits_of(F)
    broke = [int(k) for k in set(keys.tolist()) if not possible(int(k))]
    if broke:
        fails.append("implied.csv is wrong: the facts produced keys %s" % broke[:5])
    differ = sum(a != b for a, b in zip(got, ref))
    if differ:
        fails.append("%d of %d rows differ from the interpreter" % (differ, len(ref)))
    t_c = None
    try:
        built = D.build_c(T)
        D.decide(T, F, "c", built)
        t0 = time.perf_counter()
        cgot = D.decide(T, F, "c", built)
        t_c = time.perf_counter() - t0
        if cgot != got:
            fails.append("C chain and lookup differ on %d rows" % sum(a != b for a, b in zip(cgot, got)))
    except Exception as e:   # no compiler: the timing row says so
        t_c = "no C: %s" % type(e).__name__
    reach = sorted({o for o in lut.values() if o != "impossible"}, key=lambda o: order.get(o, 99))
    won = {o: sum(v == o for v in lut.values()) for o in reach}
    seen = {o: ref.count(o) for o in set(ref)}
    res = [("lookup rows", 1 << N, "2^%d combinations" % N + " of the gate's yes/no inputs"),
           ("impossible rows", sum(v == "impossible" for v in lut.values()), "keys implied.csv rules out"),
           ("gate rows reachable", "%d of %d" % (len(reach), len(order)), "|".join(reach)),
           ("combinations won per gate row", "", "|".join("%s %d" % (o, won[o]) for o in reach)),
           ("decision-table rules, term states only", len(loose), "folded with only the term's three states as don't-care"),
           ("decision-table rules with implied.csv", len(rules), "Y/N/- form, expands back to the lookup exactly"),
           ("distinct keys seen in batches", len(set(keys.tolist())), "none breaks implied.csv"),
           ("batch rows checked", len(ref), "outcomes seen: " + "|".join("%s %d" % kv for kv in sorted(seen.items()))),
           ("rows differing from the interpreter", differ, "lookup vs Derpish interpreter"),
           ("interpreter s", round(t_interp, 4), "the spec, row by row"),
           ("C chain s", t_c if isinstance(t_c, str) else round(t_c, 4), "metal ladder C, includes lane packing"),
           ("lookup s", round(t_lut, 4), "numpy: %d compares" % N + " to bits, one gather")]
    with sink("results.csv") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["measure", "value", "note"])
        w.writerows(res)
    for r in res:
        print("  %-36s %s  (%s)" % r)
    for x in fails:
        print("FAIL", x)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 60))
