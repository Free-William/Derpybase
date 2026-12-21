# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write the rolls the page needs as compact columns (out/data.js), plus CSVs for Tableau / Power BI (out/rolls/).

  python export.py --db out/bench-s100.duckdb --scale 100

Columns are dictionary codes (Uint8) and measures (Uint32 / Float32), base64 encoded, so a few hundred thousand
roll rows travel in a few MB and the page adds them up in a few milliseconds.
"""
import argparse
import base64
import csv
import gzip
import json
import os
import struct

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


TYPES = {"B": "u8", "H": "u16", "I": "u32", "f": "f32"}


class Blob:
    """every column back to back, each padded to 4 bytes so the page can view it in place; gzipped at the end"""
    def __init__(self):
        self.buf, self.cols = bytearray(), []

    def add(self, table, name, fmt, values):
        self.cols.append(dict(table=table, name=name, type=TYPES[fmt], off=len(self.buf), n=len(values)))
        self.buf += struct.pack("<%d%s" % (len(values), fmt), *values)
        self.buf += b"\0" * (-len(self.buf) % 4)


def columns(con, blob, table, dims, measures, dicts):
    res = con.execute(f"SELECT {', '.join(dims + [m for m, _ in measures])} FROM {table} ORDER BY {', '.join(dims)}").fetchall()
    for i, d in enumerate(dims):
        key = "dx" if d == "dx" else "setting" if d in ("prev", "setting", "nxt") else d
        idx = {v: k for k, v in enumerate(dicts[key])}
        blob.add(table[2:], d, "B", [idx[r[i]] for r in res])
    for j, (m, fmt) in enumerate(measures):
        # counts take the narrowest width that holds them; paid travels in whole dollars (it compresses ~3x better
        # than floats; each roll row is off by at most 50 cents, said on the page)
        vals = [int(round(float(r[len(dims) + j]))) for r in res]
        lo, hi = min(vals, default=0), max(vals, default=0)
        width = "B" if 0 <= lo and hi < 256 else "H" if 0 <= lo and hi < 65536 else "I" if lo >= 0 else "f"
        blob.add(table[2:], m, width, [float(v) for v in vals] if width == "f" else vals)
    return len(res)


def export(con, scale, csv_dir=None):
    y0, y1 = con.execute("SELECT min(year), max(year) FROM r_years").fetchone()
    dicts = {
        "year": list(range(y0, y1 + 1)),
        "band": [r["band"] for r in rows("ages.csv")],
        "dx": [r["dx"] for r in rows("dx.csv")],
        "setting": [r["setting"] for r in rows("settings.csv")],
        "px": [r["px"] for r in rows("px.csv")],
    }
    blob = Blob()
    n_steps = columns(con, blob, "r_steps", ["year", "band", "dx", "prev", "setting", "nxt"],
                      [("steps", "I")], dicts)   # lines and paid per step are the procs roll summed over px
    n_procs = columns(con, blob, "r_procs", ["year", "band", "dx", "prev", "setting", "nxt", "px"],
                      [("lines", "I"), ("paid", "f")], dicts)
    data = {
        "dicts": dicts,
        "cols": blob.cols,
        "blob": base64.b64encode(gzip.compress(bytes(blob.buf), 9, mtime=0)).decode(),
        "n": {"steps": n_steps, "procs": n_procs},
        "years": [dict(zip(("year", "enrolled", "cared", "deaths"), r))
                  for r in con.execute("SELECT * FROM r_years ORDER BY 1").fetchall()],
        "holds": [dict(zip(("year", "buster", "lines"), r))
                  for r in con.execute("SELECT * FROM r_holds ORDER BY 1, 2").fetchall()],
        "meta": dict(scale=scale, robots=con.execute("SELECT count(*) FROM robots").fetchone()[0],
                     lines=con.execute("SELECT count(*) FROM lines").fetchone()[0],
                     episodes=con.execute("SELECT count(*) FROM episodes").fetchone()[0], y0=y0, y1=y1),
    }
    # the rolls as plain CSVs, for opening in Tableau or Power BI (the CB4 comparison)
    if csv_dir:
        os.makedirs(csv_dir, exist_ok=True)
        for t in ("r_steps", "r_procs", "r_years", "r_holds"):
            con.execute(f"COPY {t} TO '{os.path.join(csv_dir, t[2:] + '.csv')}' (HEADER)")
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(HERE, "out", "bonkers.duckdb"))
    ap.add_argument("--scale", type=float, default=1)
    a = ap.parse_args()
    con = duckdb.connect(a.db, read_only=False)
    if not con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'r_steps'").fetchone()[0]:
        import rolls
        rolls.build(con)
    data = export(con, a.scale, os.path.join(HERE, "out", "rolls"))
    path = os.path.join(HERE, "out", "data.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("window.BONKERS_DATA=" + json.dumps(data, separators=(",", ":")) + ";\n")
    print(path, os.path.getsize(path) // 1000, "KB;", data["n"]["steps"], "step rows,", data["n"]["procs"], "procedure rows")
