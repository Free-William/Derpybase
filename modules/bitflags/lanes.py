"""Lane sizing, first pass: the same chronic planes stored as different integer layouts, sized in SQLite and
DuckDB. Writes lane-sizes.csv. Layouts are rows in rows/lanes.csv; this script only stores and measures them.

  python lanes.py --n 100000
"""
import argparse
import csv
import os
import sqlite3
import tempfile

import bitflags as B
import synth

try:
    import duckdb
except ImportError:
    duckdb = None

def duck_bytes(con):
    """Used blocks x block size: the file size also counts free blocks left by loads (Antigravity, mine round S5/G14)."""
    used, size = con.execute("SELECT used_blocks, block_size FROM pragma_database_size()").fetchone()
    return int(used) * int(size)


HERE = os.path.dirname(os.path.abspath(__file__))
S = "chronic"


def split(v, parts, bits):
    return [(v >> (i * bits)) & ((1 << bits) - 1) for i in range(parts)]


def layout_rows(lay, packed):
    """Columns and values for one layout row."""
    parts, bits, typ = int(lay["parts"]), int(lay["bits_per_part"]), lay["type"]
    planes = ["yes", "known", "held", "approved"]
    cols, rows = [], []
    if lay["layout"] == "yes_known_one_lane":  # yes in bits 0-29, known in 30-59, one BIGINT; held/approved another
        cols = ["yk BIGINT", "ha BIGINT"]
        for e, r in sorted(packed.items()):
            rows.append((e, r["yes"] | r["known"] << 30, r["held"] | r["approved"] << 30))
        return cols, rows
    if lay["layout"] == "prevalence_order":  # most common flags in the lowest bits (smaller varints in SQLite)
        count = [sum((r["known"] >> b) & 1 for r in packed.values()) for b in range(30)]
        order = sorted(range(30), key=lambda b: (-count[b], b))
        remap = lambda v: sum(((v >> b) & 1) << i for i, b in enumerate(order))
        packed = {e: {p: remap(r[p]) for p in planes} for e, r in packed.items()}
    for p in planes:
        for i in range(parts):
            cols.append("%s_%d %s" % (p, i, typ))
    for e, r in sorted(packed.items()):
        vals = []
        for p in planes:
            v = r[p]
            if lay["layout"] == "sign_bit" and p == "yes":
                v = (v & ~1) - ((v & 1) << 63)  # flag 0 moved to the sign bit; decode (v & (2**63-1)) | (v < 0)
            if lay["layout"] == "offset_signed":
                v = v - (1 << (bits - 1)) if parts == 1 else v
            vals += split(v, parts, bits) if parts > 1 else [v]
        rows.append(tuple([e] + vals))
    return cols, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400000)
    a = ap.parse_args()
    R = B.Rows()
    members, claims = synth.build(a.n)
    tall, holds = B.derive(R, S, members, claims, synth.AS_OF, R.sets[S]["version"])
    packed = B.pack(R, S, tall, holds)
    for e in members:
        packed.setdefault(e, dict(yes=0, known=0, held=0, approved=0, v=R.sets[S]["version"]))
    d, out = tempfile.mkdtemp(), []
    for lay in [x for x in B.read("lanes.csv") if x["runs"] == "yes"]:
        cols, rows = layout_rows(lay, packed)
        for engine in ["sqlite"] + (["duckdb"] if duckdb else []):
            path = os.path.join(d, "%s.%s" % (lay["layout"], engine))
            con = sqlite3.connect(path) if engine == "sqlite" else duckdb.connect(path)
            con.execute("CREATE TABLE t (%s)" % ", ".join(cols))  # lanes only: the entity key costs the same everywhere
            if engine == "sqlite":
                con.executemany("INSERT INTO t VALUES (%s)" % ",".join("?" * len(cols)), [r[1:] for r in rows])
                con.commit()
            else:
                f = os.path.join(d, "x.csv")
                with open(f, "w", newline="") as fh:
                    csv.writer(fh).writerows(r[1:] for r in rows)
                con.execute("INSERT INTO t SELECT * FROM read_csv('%s', header = false, columns = {%s})" % (
                    f, ", ".join("'%s': '%s'" % tuple(c.split()) for c in cols)))
                con.execute("CHECKPOINT")
            nbytes = os.path.getsize(path) if engine == "sqlite" else duck_bytes(con)
            con.close()
            out.append(dict(layout=lay["layout"], engine=engine, n=a.n, columns=len(cols),
                            bytes=nbytes, bytes_per_row="%.2f" % (nbytes / a.n)))
    with open(os.path.join(HERE, "lane-sizes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
