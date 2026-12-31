# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpish as binary (Will, 2026-12-18): a fork that tries two things and keeps the rows as the source.

1. Bytecode. Every word gets a fixed code from its place in rows/words.csv (the file only grows, so codes never
   move), and every program is packed as bytes: per step, the word's code and its arguments. The bytes read back
   to exactly the same step rows, so they are a compiled view of the rows, never a second source.
2. Two bit-planes, lowered from rows. Each word has a row in rows/lowering.csv that writes it in a few
   primitives (rows/primitives.csv: load, compare, mask, select...), each with a small kernel and the vector
   instruction it stands for, so the ladder is Derpish, then primitives, then bits, and every rung is rows.
   A condition is worked out on a whole block of rows at once: one plane says yes/no, the other
   says whether the answer is known (like Arrow's validity bitmap). and/or/not and Derpish's lazy *either* become
   bitwise operations, and a missing value stays held instead of silently turning into yes or no (the SQLite gap
   the B34/B35 reviews kept finding). The planes are checked row by row against the interpreter.

Writes findings/bits.csv and findings/bits-findings.md. Deterministic (seeded)."""
import csv
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import derpish as dl  # noqa: E402

PACKS = ["ironsworn", "willows", "food-safety", "tabletop", "healthcare", "population-health", "bi", "studio-suite"]


# ------------------------------------------------------------------------------------------------ 1. bytecode
def varint(n):
    out = bytearray()
    while True:
        b, n = n & 0x7F, n >> 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def read_varint(buf, i):
    n = shift = 0
    while True:
        b = buf[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def codes(T):
    """{word: code}: core and High words numbered by their row in words.csv (from 1), so a code never moves."""
    return {w: i + 1 for i, w in enumerate(T.words)}


ARG_TAG = {"name": 0, "text": 1, "number": 2, "ctx": 3}


def pack_program(T, key):
    """Bytes for one program's steps: a string table, then per step its name, its word and its arguments."""
    C = codes(T)
    strings, index = [], {}

    def s(x):
        if x not in index:
            index[x] = len(strings)
            strings.append(x)
        return index[x]

    body = bytearray()
    steps = T.steps.get(key, [])
    body += varint(len(steps))
    for st in steps:
        body += varint(s(st["name"]))
        w = st["word"]
        if w in C and not T.program(w, key[1]):
            body += varint(C[w] << 1)                 # even: a word's code
        else:
            body += varint((s(w) << 1) | 1)           # odd: a program called by name
        args = st["args"].split("|") if st["args"] else []
        body += varint(len(args))
        for a in args:
            k = dl.arg_kind(a)
            tag = ARG_TAG.get(k, 0)
            if tag == 2:
                body += varint((int(a) * 2 if int(a) >= 0 else -int(a) * 2 - 1) << 2 | tag)
            else:
                body += varint(s(a) << 2 | tag)
    head = bytearray(varint(len(strings)))
    for x in strings:
        b = x.encode("utf-8")
        head += varint(len(b)) + b
    return bytes(head + body)


def unpack_program(T, key, buf):
    C = {v: k for k, v in codes(T).items()}
    n, i = read_varint(buf, 0)
    strings = []
    for _ in range(n):
        ln, i = read_varint(buf, i)
        strings.append(buf[i:i + ln].decode("utf-8"))
        i += ln
    nsteps, i = read_varint(buf, i)
    rows = []
    for k in range(nsteps):
        name, i = read_varint(buf, i)
        w, i = read_varint(buf, i)
        word = strings[w >> 1] if w & 1 else C[w >> 1]
        na, i = read_varint(buf, i)
        args = []
        for _ in range(na):
            v, i = read_varint(buf, i)
            tag, v = v & 3, v >> 2
            if tag == 2:
                args.append(str(v // 2 if v % 2 == 0 else -(v + 1) // 2))
            else:
                args.append(strings[v])
        rows.append({"program": key[0], "scope": key[1], "step": str(k + 1), "name": strings[name], "word": word,
                     "args": "|".join(args)})
    return rows


def csv_size(rows):
    return sum(len(",".join([r["program"], r["scope"], r["step"], r["name"], r["word"], r["args"]])) + 1 for r in rows)


# ------------------------------------------------------------------------------------------------ 2. bit-planes
class Block:
    """A block of rows held column by column, for working conditions out as bit-planes."""

    def __init__(self, rows):
        self.rows, self.n = rows, len(rows)
        self.all = (1 << self.n) - 1


def _mask(block, pred):
    m = 0
    for i, r in enumerate(block.rows):
        if pred(r):
            m |= 1 << i
    return m


def lowering(T):
    """{word: row} from rows/lowering.csv: each word lowered to lane and mask primitives (rows/primitives.csv)."""
    return {r["word"]: r for r in csv.DictReader(open(os.path.join(T.rows, "lowering.csv"), encoding="utf-8"))}


def kernels(block):
    """The bottom rung: one small kernel per primitive. Lanes are lists (one value per row, None where missing);
    masks are ints (one bit per row). Each line names the vector instruction it stands for in rows/primitives.csv."""
    n = block.n

    def lanes(x):
        return x if isinstance(x, list) else [x] * n

    def lane2(f):
        return lambda a, b: [None if x is None or y is None else f(x, y) for x, y in zip(lanes(a), lanes(b))]

    def arithmetic(word, op):
        checked = dl._held2(op, word)
        return lane2(lambda x, y: checked(None, x, y))

    def mask(f):
        def m(a, b):
            out = 0
            for i, (x, y) in enumerate(zip(lanes(a), lanes(b))):
                if x is not None and y is not None and f(x, y):
                    out |= 1 << i
            return out
        return m

    def _choices(pool):
        return pool.split("|") if isinstance(pool, str) else list(pool)

    def member(a, pool):
        choices = _choices(pool)
        out = 0
        for i, x in enumerate(lanes(a)):
            if x is not None and dl.one_of_values(x, choices) is True:
                out |= 1 << i
        return out

    def blank(a):
        # is empty's one compare (rows/primitives.csv): a blank text, by the interpreter's own is_empty (C53)
        return sum(1 << i for i, x in enumerate(lanes(a)) if isinstance(x, str) and dl.is_empty(x) is True)

    def select(c, a, b):
        a, b = lanes(a), lanes(b)
        return [a[i] if c >> i & 1 else b[i] for i in range(n)]

    def load(rows, col):
        # A held record holds every field, including fields read through another field.
        absent = dl.Held("no %r in this row" % col, "missing")
        return [r if isinstance(r, dl.Held) else r.get(col, absent) if isinstance(r, dict) else absent
                for r in lanes(rows)]

    return {"load": load,
            "present": lambda xs: sum(1 << i for i, x in enumerate(lanes(xs)) if x is not None and not isinstance(x, dl.Held)),
            "add": arithmetic("plus", lambda x, y: x + y), "sub": arithmetic("minus", lambda x, y: x - y),
            "mul": arithmetic("times", lambda x, y: x * y), "min": arithmetic("smaller of", min),
            "max": arithmetic("larger of", max),
            "cmp_ge": mask(lambda x, y: x >= y), "cmp_eq": mask(lambda x, y: dl.same_value(x, y) is True),
            "member": member, "select": select, "blank": blank,
            # Python's lanes never wrap, so integer sums, differences and products fit here; the C and 6502 rungs test their own lane width
            "fits_add": mask(lambda x, y: True), "fits_sub": mask(lambda x, y: True),
            "fits_mul": mask(lambda x, y: True)}


class Planes:
    """Works out a Derpish program over a Block, one step at a time, by the rows in rows/lowering.csv: each word's
    yes plane, known plane and values are written there in primitives, and the kernels do the rest."""

    def __init__(self, T, scope, block, arg_name):
        self.T, self.scope, self.b, self.arg = T, scope, block, arg_name
        self.low, self.k = lowering(T), kernels(block)

    def run(self, program):
        p = self.T.program(program, self.scope)
        key = (p["program"], p["scope"])
        self.env = {st["name"]: st for st in self.T.steps[key]}
        self.memo, self.missing_of, self.no_from_missing = {}, {}, 0
        return self.get(p["gives"])

    def get(self, name):
        if name not in self.memo:
            self.memo[name] = self.step(self.env[name])
        return self.memo[name]

    def val(self, a):
        """(x, known, yes) for an argument: values (or a constant), the known plane, and the yes plane if a yes/no."""
        k = dl.arg_kind(a)
        b = self.b
        if k in ("number", "text", "ctx"):
            v = int(a) if k == "number" else a[1:-1] if k == "text" else dl.ctx_value(self.T.ctx(a[1:], self.scope))
            return v, b.all, (b.all if v else 0) if isinstance(v, bool) else None
        if a == self.arg:
            return list(b.rows), self.k["present"](list(b.rows)), None
        kind, v, known = self.get(a)
        return (None, known, v) if kind == "bits" else (v, known, None)

    def step(self, st):
        row = self.low.get(st["word"])
        if row is None:
            raise NotImplementedError("no lowering row for %r yet" % st["word"])
        names = dict(self.k, all=self.b.all)
        for i, a in enumerate(st["args"].split("|"), 1):
            x, k, y = self.val(a)
            if i == 1 and st["word"] in ("held when", "either") and y is None:
                raise NotImplementedError("%r needs a yes/no condition" % st["word"])
            if st["word"] in ("is", "is one of") and x is None and y is not None:
                x = [bool(y >> j & 1) for j in range(self.b.n)]
            if a == self.arg and k != self.b.all:
                missing = sum(1 << j for j, value in enumerate(x) if value is None)
            else:
                missing = self.missing_of.get(a, 0)
            if st["word"] != "field" and isinstance(x, list) and (k | missing) != self.b.all:
                # Only plain None can compare equal to another missing input. Keep holds
                # through field reads, then supply safe placeholders to eager kernels.
                x = [None if isinstance(value, dl.Held) else value for value in x]
            names.update({"x%d" % i: x, "k%d" % i: k, "y%d" % i: y if y is not None else 0,
                          "m%d" % i: missing})
        if st["word"] == "field":
            col = names["x2"]
            rule = self.T.ctx(col + " id", self.scope) if isinstance(col, str) else None
            if rule is not None:
                mode = str(dl.ctx_value(rule))
                names["load"] = lambda rows, key: [dl.id_gate(v, mode) for v in self.k["load"](rows, key)]
        if st["word"] == "whole number field":
            def checked(rows, col):
                values = [dl.whole_field(row, col) for row in rows]
                return [None if isinstance(v, dl.Held) else v for v in values]
            names["load"] = checked
        ev = lambda f: eval(f.replace(";", ","), {"__builtins__": {}}, names)   # noqa: S307 (formulas are our own rows)
        known = ev(row["known"])
        if st["word"] == "is":
            both_k = names["k1"] & names["k2"]
            if both_k:
                xs1 = names["x1"] if isinstance(names["x1"], list) else [names["x1"]] * self.b.n
                xs2 = names["x2"] if isinstance(names["x2"], list) else [names["x2"]] * self.b.n
                for j in range(self.b.n):
                    if both_k >> j & 1 and isinstance(dl.same_value(xs1[j], xs2[j]), dl.Held):
                        known &= ~(1 << j)
        elif st["word"] == "is empty":
            # A value that is not text holds in the interpreter (dl.is_empty), so it is not known here either.
            xs1 = names["x1"] if isinstance(names["x1"], list) else [names["x1"]] * self.b.n
            for j in range(self.b.n):
                if names["k1"] >> j & 1 and isinstance(dl.is_empty(xs1[j]), dl.Held):
                    known &= ~(1 << j)
        elif st["word"] == "is one of":
            self.no_from_missing |= names["m1"]
            if names["k1"]:
                xs1 = names["x1"] if isinstance(names["x1"], list) else [names["x1"]] * self.b.n
                pool = names["x2"].split("|") if isinstance(names["x2"], str) else list(names["x2"])
                for j in range(self.b.n):
                    if names["k1"] >> j & 1 and isinstance(dl.one_of_values(xs1[j], pool), dl.Held):
                        known &= ~(1 << j)
        if row["yes"] and not (row["value"] and names.get("x2") is not None):   # either picks values when its branches are values
            res = ("bits", ev(row["yes"]), known)
        else:
            values = ev(row["value"])
            if row["lanes"] in ("add", "sub", "mul", "min", "max"):
                for j, value in enumerate(values):
                    if isinstance(value, dl.Held):
                        known &= ~(1 << j)
                        values[j] = None
            res = ("col", values, known)
        if st["word"] == "field":
            self.missing_of[st["name"]] = sum(1 << j for j, value in enumerate(res[1]) if value is None)
        elif st["word"] == "held when":
            self.missing_of[st["name"]] = ~names["y1"] & names["k1"] & names["m2"]
        elif st["word"] == "either":
            self.missing_of[st["name"]] = (names["y1"] & names["m2"]) | ((~names["y1"] & self.b.all) & names["k1"] & names["m3"])
        else:
            self.missing_of[st["name"]] = 0
        return res


def interpreter(T, program, scope, arg, row):
    """The interpreter's answer for one row, or 'held' when it can't work one out (a missing value)."""
    try:
        v = dl.run(T, program, scope, {arg: row})
    except (TypeError, KeyError, AttributeError):   # month of a missing day (None.year)
        return "held"
    return "held" if isinstance(v, dl.Held) else v


def rolls(n, seed=7, missing=0.05):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        r = {"action die": rnd.randint(0, 7), "stat": rnd.randint(0, 5), "adds": rnd.randint(0, 3),
             "challenge one": rnd.randint(0, 11), "challenge two": rnd.randint(0, 11)}
        for k in list(r):
            if rnd.random() < missing:
                r[k] = None
        out.append(r)
    return out


def places(n, seed=11, missing=0.05):
    rnd = random.Random(seed)
    names = ["the Wild Wood", "the Wide World", "Toad Hall", "the River Bank", "Badger's house", "the River"]
    return [None if rnd.random() < missing else rnd.choice(names) for _ in range(n)]


def check_planes(T, program, scope, arg, rows):
    b = Block(rows)
    t0 = time.perf_counter()
    pl = Planes(T, scope, b, arg)
    out = pl.run(program)
    t_bits = time.perf_counter() - t0
    t0 = time.perf_counter()
    ref = [interpreter(T, program, scope, arg, r) for r in rows]
    t_row = time.perf_counter() - t0
    agree = held_ok = 0
    for i, want in enumerate(ref):
        known = out[2] >> i & 1
        if out[0] == "bits":
            got = bool(out[1] >> i & 1) if known else "held"
        else:
            got = out[1][i] if known else "held"
        agree += got == want
        held_ok += (got == "held") == (want == "held")
    return {"program": program, "rows": len(rows), "agree": agree, "no from missing": bin(pl.no_from_missing).count("1"), "held both": held_ok,
            "held": sum(1 for x in ref if x == "held"), "bits ms": round(t_bits * 1000, 1), "row by row ms": round(t_row * 1000, 1)}


def main():
    T = dl.Language(packs=PACKS)
    out = []
    total_b = total_c = 0
    bad = []
    for key in sorted(T.steps):
        buf = pack_program(T, key)
        back = unpack_program(T, key, buf)
        same = [{k: r[k] for k in ("program", "scope", "step", "name", "word", "args")} for r in T.steps[key]] == back
        if not same:
            bad.append(key)
        total_b += len(buf)
        total_c += csv_size(T.steps[key])
    out.append({"what": "bytecode", "programs": len(T.steps), "read back the same": len(T.steps) - len(bad),
                "bytes": total_b, "csv bytes": total_c})
    for program, scope, arg, rows in [("is a fair roll", "games/ironsworn/workshop", "roll", rolls(20000)),
                                      ("action roll", "games/ironsworn", "roll", rolls(20000, seed=8)),
                                      ("is risky", "games/river bank", "place", places(20000))]:
        r = check_planes(T, program, scope, arg, rows)
        out.append(dict(what="planes", **r))
    return out, bad


def write(res):
    cols = ["what", "program", "programs", "read back the same", "bytes", "csv bytes", "rows", "agree", "held both",
            "held", "no from missing", "bits ms", "row by row ms"]
    with open(os.path.join(HERE, "bits.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        for r in res:
            w.writerow({k: r.get(k, "") for k in cols if k not in ("bits ms", "row by row ms")} |
                       {"bits ms": "", "row by row ms": ""})   # timings vary by machine: in the findings, not the rows


if __name__ == "__main__":
    res, bad = main()
    for r in res:
        print(r)
    if bad:
        print("did not read back:", bad)
    write(res)
