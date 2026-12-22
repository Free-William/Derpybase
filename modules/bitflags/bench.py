"""Stages one flag set four ways (tall, packed planes, wide columns, naive single int) in SQLite and DuckDB,
asks the questions in rows/questions.csv of each, checks every answer against the row-by-row reference,
and times and sizes each form. Writes bench.csv (one row per engine x size x form x question) and
forms.csv (sizes).

  python bench.py              # 8,000 members (Gearwell-sized) and 400,000
  python bench.py --n 2000     # one quick size
"""
import argparse
import csv
import os
import sqlite3
import tempfile
import time

import bitflags as B
import synth

try:
    import duckdb
except ImportError:  # DuckDB is optional; SQLite always runs
    duckdb = None

S = "chronic"


def duck_bytes(con):
    """Used blocks x block size: the file size also counts free blocks left by loads (Antigravity, mine round S5/G14)."""
    used, size = con.execute("SELECT used_blocks, block_size FROM pragma_database_size()").fetchone()
    return int(used) * int(size)


def stage(R, n):
    members, claims = synth.build(n)
    tall, holds = B.derive(R, S, members, claims, synth.AS_OF, R.sets[S]["version"])
    packed = B.pack(R, S, tall, holds)
    for e in members:  # members with nothing recorded still get a packed row of zeros
        packed.setdefault(e, dict({p["plane"]: 0 for p in R.planes}, v=R.sets[S]["version"]))
    return members, tall, holds, packed


def reference_answers(R, tree, members, tall, holds):
    ans = {}
    pre = R.sets[S]["attr_prefix"]
    for (e, a), (v, _) in B.tall_answers(tall, holds).items():
        ans.setdefault(e, {})[a[len(pre):]] = v
    out = {"yes": 0, "no": 0, "held": 0, None: 0}
    for e in members:
        out[B.reference(tree, ans.get(e, {}))] += 1
    return out


def flag_major(R, tree, packed, planes=None):
    planes = planes or {p: B.transpose(R, S, packed, p)[0] for p in ("yes", "known", "held")}
    width = len(packed)
    y, k, h = B.evaluate(R, S, tree, planes, width)
    ny, nk, nh = bin(y).count("1"), bin(k).count("1"), bin(h).count("1")
    return {"yes": ny, "no": nk - ny, "held": nh, None: width - nk - nh}


def tables(R, members, tall, holds, packed):
    flags = [f["flag"] for f in R.flags_of(S)]
    pre = R.sets[S]["attr_prefix"]
    ans = B.tall_answers(tall, holds)
    t_rows = [(e, a, v, ap) for (e, a), (v, ap) in sorted(ans.items())]
    p_rows = [(e, r["yes"], r["known"], r["held"], r["approved"], int(r["v"])) for e, r in sorted(packed.items())]
    w_rows = [tuple([e] + [ans.get((e, pre + f), (None,))[0] for f in flags]) for e in sorted(members)]
    n_rows = [(e, r["yes"]) for e, r in sorted(packed.items())]
    return flags, t_rows, p_rows, w_rows, n_rows


def ddl(flags):
    return {
        "tall": ("CREATE TABLE tall (entity VARCHAR, attr VARCHAR, value VARCHAR, approval VARCHAR)", 4),
        "packed": ("CREATE TABLE packed (entity VARCHAR, chronic_yes BIGINT, chronic_known BIGINT, "
                   "chronic_held BIGINT, chronic_approved BIGINT, v INTEGER)", 6),
        "wide": ("CREATE TABLE wide (entity VARCHAR, %s)" % ", ".join('"%s" VARCHAR' % f for f in flags),
                 len(flags) + 1),
        "naive": ("CREATE TABLE naive (entity VARCHAR, chronic BIGINT)", 2),
    }


def queries(R, tree):
    """The same question, written for each form. Packed SQL comes from bi.csv + ops.csv (compile_bi)."""
    y, k, h = B.compile_bi(R, S, tree, "sql")
    shown = B.show(R, "sql", y, k, h)
    q = {"packed": "SELECT %s AS a, count(*) FROM packed GROUP BY 1" % shown}
    # tall and wide: the same Kleene logic, written by hand per form as a person would
    def tall_case(node):
        op, args = node
        if op == "has":
            return ("coalesce((SELECT value FROM tall t WHERE t.entity = m.entity AND t.attr = 'chronic:%s'), 'nr')"
                    % args[0])
        return node_case(op, [tall_case(a) for a in args])

    def wide_case(node):
        op, args = node
        if op == "has":
            return 'coalesce("%s", \'nr\')' % args[0]
        return node_case(op, [wide_case(a) for a in args])

    def node_case(op, xs):
        if op == "not":
            return "CASE %s WHEN 'yes' THEN 'no' WHEN 'no' THEN 'yes' ELSE %s END" % (xs[0], xs[0])
        a, b = xs
        if op == "both":
            return ("CASE WHEN %s = 'no' OR %s = 'no' THEN 'no' WHEN %s = 'yes' AND %s = 'yes' THEN 'yes' "
                    "WHEN %s = 'held' OR %s = 'held' THEN 'held' ELSE 'nr' END" % (a, b, a, b, a, b))
        return ("CASE WHEN %s = 'yes' OR %s = 'yes' THEN 'yes' WHEN %s = 'no' AND %s = 'no' THEN 'no' "
                "WHEN %s = 'held' OR %s = 'held' THEN 'held' ELSE 'nr' END" % (a, b, a, b, a, b))

    q["tall"] = ("SELECT %s AS a, count(*) FROM (SELECT DISTINCT entity FROM (SELECT entity FROM tall UNION "
                 "SELECT entity FROM naive)) m GROUP BY 1" % tall_case(tree))
    q["wide"] = "SELECT %s AS a, count(*) FROM wide GROUP BY 1" % wide_case(tree)

    def naive_expr(node):  # one int, yes plane only: a 0 bit reads as 'no'
        op, args = node
        if op == "has":
            return "((chronic >> %d) & 1)" % R.bit(S, args[0])
        xs = [naive_expr(a) for a in args]
        return {"not": lambda: "(1 - %s)" % xs[0], "both": lambda: "(%s & %s)" % tuple(xs),
                "any of": lambda: "(%s | %s)" % tuple(xs)}[op]()
    q["naive"] = ("SELECT CASE WHEN %s = 1 THEN 'yes' ELSE 'no' END AS a, count(*) FROM naive GROUP BY 1"
                  % naive_expr(tree))
    return q


def norm(rows):
    out = {"yes": 0, "no": 0, "held": 0, None: 0}
    for a, c in rows:
        out[{"not recorded": None, "nr": None}.get(a, a)] += c
    return out


def load(con, engine, table, ncol, rows, d):
    if engine == "sqlite":
        con.executemany("INSERT INTO %s VALUES (%s)" % (table, ",".join("?" * ncol)), rows)
        return
    path = os.path.join(d, table + ".csv")  # DuckDB loads a file far faster than row-at-a-time inserts
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    con.execute("INSERT INTO %s SELECT * FROM read_csv('%s', header = false, all_varchar = true, nullstr = '')"
                % (table, path))


def run_engine(engine, R, n, data, trees, out, sizes, python=True):
    members, tall, holds, packed = data
    flags, t_rows, p_rows, w_rows, n_rows = tables(R, members, tall, holds, packed)
    d = tempfile.mkdtemp()
    for form, (create, ncol) in ddl(flags).items():
        path = os.path.join(d, "%s.%s" % (form, engine))
        con = sqlite3.connect(path) if engine == "sqlite" else duckdb.connect(path)
        con.execute(create)
        rows = {"tall": t_rows, "packed": p_rows, "wide": w_rows, "naive": n_rows}[form]
        load(con, engine, form, ncol, rows, d)
        if form == "tall":
            con.execute("CREATE INDEX tall_ea ON tall (entity, attr)")
        con.commit() if engine == "sqlite" else con.execute("CHECKPOINT")
        nbytes = os.path.getsize(path) if engine == "sqlite" else duck_bytes(con)
        con.close()
        sizes.append(dict(engine=engine, n=n, form=form, rows=len(rows), bytes=nbytes,
                          ms_to_build=""))
        if form == "tall":  # the member list the tall query counts over; added after sizing
            con = sqlite3.connect(path) if engine == "sqlite" else duckdb.connect(path)
            con.execute("CREATE TABLE naive (entity VARCHAR, chronic BIGINT)")
            load(con, engine, "naive", 2, n_rows, d)
            con.commit() if engine == "sqlite" else con.execute("CHECKPOINT")
            con.close()
    if python:  # in memory: the flag-major transpose, built once and sized
        t = time.perf_counter()
        planes = {p: B.transpose(R, S, packed, p)[0] for p in ("yes", "known", "held")}
        sizes.append(dict(engine="python", n=n, form="flag-major", rows=len(R.flags_of(S)) * 3,
                          bytes=sum((v.bit_length() + 7) // 8 for pl in planes.values() for v in pl.values()),
                          ms_to_build="%.1f" % ((time.perf_counter() - t) * 1000)))
    for qrow in R.questions:
        tree = B.parse(qrow["expr"])
        if B.sets_in(R, tree) != {S}:
            continue  # the bench stages one set; cross-set questions are checked in test_bitflags.py
        ref = reference_answers(R, tree, members, tall, holds)
        if python:
            t = time.perf_counter()
            fm = flag_major(R, tree, packed, planes)
            ms = (time.perf_counter() - t) * 1000
            out.append(dict(engine="python", n=n, form="flag-major", q=qrow["id"], ms="%.2f" % ms, ok=fm == ref,
                            silently_wrong="", **{"yes": ref["yes"], "no": ref["no"], "held": ref["held"],
                                                  "not_recorded": ref[None]}))
        for form, sql in queries(R, tree).items():
            path = os.path.join(d, "%s.%s" % (form, engine))
            con = sqlite3.connect(path) if engine == "sqlite" else duckdb.connect(path, read_only=True)
            best = None
            for _ in range(3):
                t = time.perf_counter()
                got = norm(con.execute(sql).fetchall())
                best = min(best or 9e9, (time.perf_counter() - t) * 1000)
            con.close()
            wrong = 0 if form != "naive" else (abs(got["yes"] - ref["yes"]) + abs(got["no"] - ref["no"]))
            out.append(dict(engine=engine, n=n, form=form, q=qrow["id"], ms="%.2f" % best,
                            ok=got == ref, silently_wrong=wrong,
                            yes=got["yes"], no=got["no"], held=got["held"], not_recorded=got[None]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, nargs="*", default=[8000, 400000])
    a = ap.parse_args()
    R, out, sizes = B.Rows(), [], []
    for n in a.n:
        data = stage(R, n)
        for engine in ["sqlite"] + (["duckdb"] if duckdb else []):
            run_engine(engine, R, n, data, R.questions, out, sizes, python=engine == "sqlite")
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "bench.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    with open(os.path.join(here, "forms.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(sizes[0]))
        w.writeheader()
        w.writerows(sizes)
    for r in out:
        print(r)
    for s in sizes:
        print(s)


if __name__ == "__main__":
    main()
