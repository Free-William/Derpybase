# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pile words on the chips (Will, 2026-12-18 19:32Z: Derpish carries the basic primitives as its foundation).

A pile program is a pile maker (keep, each, group) over a per-row program, then a reducer (count, add up, count
each). The per-row program is lowered as before (lower.py) and runs as one kernel. The reducer is the pile
primitives in rows/primitives.csv (popcount, sum, group_count), done as one tally per pile and key: r_tally in
backends.csv, once per language. Group counts replay unknown keys to keep their reasons. Keep drops held answers and a total that leaves
64 bits is held, never wrapped. Which plane feeds the tally comes from the lowering rows' lanes column:
compress -> the yes plane, load -> the values, group_count -> the values as keys; popcount -> a count,
sum -> a total.

Runs on C, Rust and DuckDB. WebAssembly and ARM build from the same C rows but their runners don't pass
piles yet. Group keys get small dense codes on the host first (a dictionary step, as column stores do)."""
import csv
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile

try:
    import numpy as np
except ImportError:
    np = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
try:
    import metal  # noqa: E402
except ImportError:
    metal = None
import to_lang  # noqa: E402
import to_sql  # noqa: E402

dl = lower.dl
MAKERS = {"compress": "mask", "load": "values", "group_count": "keys"}
REDUCERS = {"popcount": "count", "sum": "sum", "group_count": "count each"}
# C53 M2: only these (maker word, reducer word) pairs and inner step kinds are valid on the pile tally.
# Keyed by Derpish word pair (not row-derived feed/reduce) so mutating a lowering row's lanes still drives the tally (m8_piles).
ALLOWED_PAIRS = {
    ("keep", "count"): "bits",
    ("each", "add up"): "col",
    ("group", "count each"): "col",
}


class Pile:
    def __init__(self, T, program, scope, *, data="unstated", review_on=None):
        p = T.program(program, scope)
        if p is None:
            raise KeyError((program, scope))
        dl.require_lowerable(T, p, scope, data, review_on)
        steps = T.steps.get((p["program"], p["scope"])) or []
        low = lower.lowering_rows(T)
        if len(steps) != 2:
            raise NotImplementedError("a pile program is a maker then a reducer, for now")
        mk, rd = steps
        for step in steps:
            if T.program(step["word"], scope) is not None:
                raise NotImplementedError("cannot inline program %r" % step["word"])
        # C53 audit PILE-1: a two-step program that isn't a maker then a reducer is refused, never a KeyError
        mk_row, rd_row = low.get(mk["word"]), low.get(rd["word"])
        if mk_row is None or mk_row["lanes"] not in MAKERS or mk_row.get("gives") not in ("pile", "piles"):
            raise NotImplementedError("%r doesn't start with a pile maker (keep, each, group)" % program)
        if rd_row is None or rd_row["lanes"] not in REDUCERS or rd["args"] != mk["name"] or p["gives"] != rd["name"]:
            raise NotImplementedError("%r doesn't end with a reducer (count, add up, count each) of its pile" % program)
        mk_args = mk["args"].split("|")
        if len(mk_args) != 2 or mk_args[0] != p["takes"] or T.program(mk_args[1], scope) is None:
            raise NotImplementedError("%r's pile maker must run a program over the pile it takes" % program)
        self.feed = MAKERS[mk_row["lanes"]]
        # A maker whose known is "all" (keep) never holds: a row its program holds is just not kept, as in the
        # interpreter, where a held answer counts as no. Group counts recover held keys after the tally.
        self.skips_held = low[mk["word"]]["known"].strip() == "all"
        self.reduce = REDUCERS[low[rd["word"]]["lanes"]]
        want_kind = ALLOWED_PAIRS.get((mk["word"], rd["word"]))
        if want_kind is None:
            raise NotImplementedError("%r combines %s with %s, which piles.py doesn't lower" % (program, mk["word"], rd["word"]))
        inner = mk["args"].split("|")[1]
        self.inner = lower.Program(T, inner, scope, T.program(inner, scope)["takes"],
                                   data=data, review_on=review_on)
        inner_step = next(s for s in self.inner.steps if s["name"] == self.inner.answer)
        if inner_step["kind"] != want_kind:
            raise NotImplementedError("%r's inner program %r gives %s, not %s" % (program, inner, inner_step["kind"], want_kind))
        if self.reduce == "sum":
            static = self.inner.static_unit(self.inner.answer, self.inner.kinds)
            if static is not None and static != "number":
                raise NotImplementedError("%r sums %s values, not numbers" % (program, static))
        self.program, self.scope = program, scope
        self.data, self.review_on = data, review_on

    def replay(self, rows):
        return interpreter(self.inner.T, self.program, self.scope, rows, data=self.data, review_on=self.review_on)

    def check_sum_unit(self):
        """Verify after encode() that a summed value lane actually carries numbers, never text or date codes."""
        if self.reduce == "sum":
            unit = self.inner.unit(self.inner.answer)
            if unit != "number":
                raise NotImplementedError("%r sums %s values, not numbers" % (self.program, unit))

    def lane_rows(self, rows):
        """Explicit holds have no lane encoding. Mask their results (known cleared) and replay the original rows,
        for every feed (C53 audit PILE-2: keep and each refused such batches). A masked row reads as missing in
        the lanes, and its known bit is cleared after, so keep replays it and each holds its pile."""
        inputs, masked = list(rows), []
        blank = None if self.inner.arg in self.inner.direct else {c: None for c in self.inner.inputs}
        for i, row in enumerate(rows):
            if isinstance(row, dl.Held) or (isinstance(row, dict) and
                    any(isinstance(row.get(c), dl.Held) for c in self.inner.inputs)):
                inputs[i] = blank
                masked.append(i)
        return inputs, masked

    def group_answers(self, piles, counts, unknown):
        """The tally skips unknown keys. Recover just those rows, in input order, including each hold's kind."""
        offset = 0
        answers = []
        for pile, by in zip(piles, counts):
            pending = [row for i, row in enumerate(pile, offset) if i in unknown]
            offset += len(pile)
            if pending:
                extra = self.replay(pending)
                if extra == "held":
                    answers.append("held")
                    continue
                for key, count in extra.items():
                    by[key] = by.get(key, 0) + count
            answers.append({k: by[k] for k in dl.group_keys(by)})
        return answers

    def planes_args(self, piles, yes, known, val):
        """pile ids, dense keys (and their values), and which planes the tally reads."""
        if np is None or metal is None:
            raise ImportError("piles execution requires numpy")
        n = sum(len(p) for p in piles)
        pile = np.repeat(np.arange(len(piles), dtype=np.int32), [len(p) for p in piles])
        keys, K, key = None, 1, None
        if self.feed == "keys":
            ok = np.array([metal.bit(known, i) for i in range(n)], bool)
            keys, inv = np.unique(val[:n][ok], return_inverse=True)
            key = np.zeros(n, np.int32)
            key[ok] = inv
            K = max(len(keys), 1)
        return n, pile, key, K, keys

    def answers(self, piles, out, held, K, keys, known):
        res = []
        for p in range(len(piles)):
            if held[p] and self.feed != "keys":
                res.append("held")
            elif self.reduce == "count each":
                res.append({self.inner.decode("col", 0, 1, int(keys[j])): int(out[p * K + j]) for j in range(K) if out[p * K + j]})
            else:
                res.append(int(out[p]))
        if self.feed == "keys":
            unknown = {i for i in range(sum(map(len, piles))) if not metal.bit(known, i)}
            return self.group_answers(piles, res, unknown)
        return res


def native(pile_prog, piles, lang):
    """C or Rust: the per-row kernel and the tally in one library, both from rows."""
    if np is None or metal is None:
        raise ImportError("piles native execution requires numpy")
    prog = pile_prog.inner
    rows = [r for p in piles for r in p]
    src = to_lang.Writer(prog, "derpish", lang).source() + "\n" + to_lang.templates()[lang]["r_tally"]
    d = tempfile.mkdtemp()
    try:
        if lang == "c":
            lib, bd = metal.build(src, "pile")
            shutil.rmtree(bd, ignore_errors=True)
        else:
            rs, so = os.path.join(d, "p.rs"), os.path.join(d, "p.so")
            open(rs, "w").write(src)
            subprocess.run(["rustc", "-O", "--crate-type", "cdylib", "-C", "target-cpu=native", "-o", so, rs], check=True, capture_output=True)
            lib = ctypes.CDLL(so)
        inputs, masked = pile_prog.lane_rows(rows)
        yes, known, val, _ = metal.run_c(lib.derpish, prog, inputs)
        pile_prog.check_sum_unit()
        for i in masked:
            known[i >> 6] &= ~(np.uint64(1) << np.uint64(i & 63))
        n, pile, key, K, keys = pile_prog.planes_args(piles, yes, known, val)
        out = np.zeros(len(piles) * K, np.int64)
        held = np.zeros(len(piles), np.uint8)
        P = lambda a: a.ctypes.data_as(ctypes.c_void_p) if a is not None else None
        lib.derpish_tally(ctypes.c_long(n), P(pile), P(key), ctypes.c_long(K),
                          P(yes) if pile_prog.feed == "mask" else None, P(known),
                          P(val) if pile_prog.reduce == "sum" else None, P(out), P(held))
        if pile_prog.skips_held and pile_prog.reduce == "count" and held.any():
            # Tally already counted every known yes. A lane can hold a fraction
            # or overflow even when the interpreter keeps the row. Recount only
            # the unknown rows, preserving pile boundaries and the original data.
            valid = np.unpackbits(known.astype("<u8", copy=False).view(np.uint8), bitorder="little", count=n)
            pending = {}
            for i in np.flatnonzero(valid == 0):
                pending.setdefault(pile[i], []).append(rows[i])
            for p, subset in pending.items():
                extra = pile_prog.replay(subset)
                if extra != "held":
                    out[p] += extra
                    held[p] = 0
        return pile_prog.answers(piles, out, held, K, keys, known)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def duck(pile_prog, piles):
    """DuckDB: the per-row statement, then the tally statement from backends.csv (lang duckdb, r_tally)."""
    if np is None:
        raise ImportError("piles DuckDB execution requires numpy")
    import duckdb
    import pandas as pd
    from string import Template
    prog = pile_prog.inner
    rows = [r for p in piles for r in p]
    inputs, masked = pile_prog.lane_rows(rows)
    df = prog.frame(inputs)
    pile_prog.check_sum_unit()
    df.insert(0, "rid", np.arange(len(rows)))
    con = duckdb.connect()
    con.register("t", df)
    per = con.execute(to_sql.duckdb_sql(prog, keep="rid")).df()
    per.columns = ["rid", "k", "y", "v"]
    if masked:
        per.loc[per["rid"].isin(masked), "k"] = False
    replay = pile_prog.skips_held and pile_prog.reduce == "count"
    unknown = per["rid"][~per["k"].fillna(False).astype(bool)].tolist() if replay or pile_prog.feed == "keys" else []
    if pile_prog.skips_held and not replay:
        per["y"], per["k"] = per["y"].fillna(False) & per["k"].fillna(False), True
    con.register("r", per)
    con.register("piles", pd.DataFrame({"rid": np.arange(len(rows)),
                                        "pile": np.repeat(np.arange(len(piles)), [len(p) for p in piles])}))
    sql = Template(to_lang.templates()["duckdb"]["r_tally"]).substitute(
        keycol=", v AS key" if pile_prog.feed == "keys" else "", rows="SELECT * FROM r",
        mask="y" if pile_prog.feed == "mask" else "TRUE", add="v" if pile_prog.reduce == "sum" else "1")
    sql = sql.replace("GROUP BY pile, v AS key", "GROUP BY pile, v")
    res = {}
    for rec in con.execute(sql).fetchall():
        p = rec[0]
        cur = res.setdefault(p, {"held": False, "by": {}, "total": 0})
        cur["held"] |= bool(rec[-1])
        if pile_prog.feed == "keys":
            if rec[1] is not None and rec[2]:
                cur["by"][prog.decode("col", 0, 1, int(rec[1]))] = int(rec[2])
        else:
            cur["total"] = int(rec[1])
    if pile_prog.feed == "keys":
        counts = [res[p]["by"] if p in res else {} for p in range(len(piles))]
        return pile_prog.group_answers(piles, counts, set(unknown))
    if unknown:   # as in native(): only the rows the lanes couldn't decide go back to the interpreter (PR 638)
        pile_of = np.repeat(np.arange(len(piles)), [len(p) for p in piles])
        pending = {}
        for i in unknown:
            pending.setdefault(int(pile_of[i]), []).append(rows[i])
        for p, subset in pending.items():
            extra = pile_prog.replay(subset)
            if extra != "held":
                cur = res.setdefault(p, {"held": False, "by": {}, "total": 0})
                cur["total"] += extra
                cur["held"] = False
    out = []
    for p in range(len(piles)):
        c = res.get(p, {"held": False, "by": {}, "total": 0})
        if c["held"] or (pile_prog.reduce == "sum" and not -2**63 <= c["total"] < 2**63):
            out.append("held")
        else:
            out.append(c["total"])
    return out


def interpreter(T, program, scope, pile, *, data="unstated", review_on=None):
    try:
        v = dl.run(T, program, scope, {T.program(program, scope)["takes"]: pile},
                   data=data, review_on=review_on)
    except (TypeError, KeyError, AttributeError):
        return "held"
    return "held" if isinstance(v, dl.Held) else v


PROGRAMS = ["count on time", "add up members", "count by month"]


def main(n=4000, size=10, write=True):
    import workbench
    T = workbench.language()
    rows = workbench.bills(n, seed=9)
    piles = [rows[i:i + size] for i in range(0, n, size)]
    out = []
    for program in PROGRAMS:
        want = [interpreter(T, program, workbench.SCOPE, p) for p in piles]
        for target in ("c", "rust", "duckdb"):
            got = duck(Pile(T, program, workbench.SCOPE), piles) if target == "duckdb" else \
                native(Pile(T, program, workbench.SCOPE), piles, target)
            out.append({"program": program, "target": target, "piles": len(piles), "rows a pile": size,
                        "agree": sum(g == w for g, w in zip(got, want)), "held": want.count("held"),
                        "wrong": sum(g != w for g, w in zip(got, want))})
    if write:
        with open(os.path.join(HERE, "workbench", "piles.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(out)
    return out


if __name__ == "__main__":
    for r in main():
        print(r)
