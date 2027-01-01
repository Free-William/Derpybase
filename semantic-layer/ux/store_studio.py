#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""store_studio (DRAFT): your own DERPYBase store, opened in a Studio page.

  python3 store_studio.py STORE OUT.html

STORE is a store written by modules/data-io (bring_in), such as Derpy Home's ~/DERPYBase/my-store. OUT.html is one
file that opens offline: your tables as fields (text and dates to group by, numbers to add up), a hover card per field
with its approved meaning, values and holds, bars and tables, and a plain-words box matched to your column names.

The rules it keeps (the same as the store's):
  - read only: the store is opened read-only, never changed;
  - approved values only in totals; a held cell is counted and left out, never filled in;
  - a meaning that only restates the column name is flagged as a draft, not hidden.

Exit 0 with one line saying what it wrote; nonzero with a one-line reason (no store, not a store, nothing in it).
Derpy Home serves the page in a sandbox (CSP sandbox allow-scripts, connect-src 'none'), so it must never need
localStorage, cookies or fetch: everything it shows is in the file. Standard library only. Studio's colours come from app.html at build time, so the two pages stay one design.
"""
import datetime as dt
import decimal
import os
import pathlib
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pagekit"))
import pagekit  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
STUDIO_TYPE = type_map("interchange.to.studio")
sys.path.insert(0, os.path.join(HERE, "..", "..", "modules", "data-io"))


def fail(msg, code=2):
    print("store_studio: " + msg, file=sys.stderr)
    sys.exit(code)


def _plain(v):
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    return v


def payload(store):
    if not os.path.exists(store):
        fail("no store at %s (bring a file in first)" % store)
    try:
        conn = sqlite3.connect(pathlib.Path(os.path.abspath(store)).as_uri() + "?mode=ro", uri=True)   # quoted: ? # % in a path
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    except sqlite3.DatabaseError:
        fail("%s isn't a DERPYBase store" % store)
    if not {"store", "holds", "dictionary"} <= have:
        fail("%s isn't a DERPYBase store" % store)
    import io_core as ioc  # noqa: E402  (imports the reference kernel)
    import send_out  # noqa: E402
    import semantic_layer as sl  # noqa: E402  (the open-holds rule, on the kernel's holds table)
    d = ioc.dictionary(conn)
    holds = conn.execute("SELECT entity, attr, value, code FROM holds h WHERE entity IS NOT NULL AND "
                         + sl.hold_open("h")).fetchall()   # a carried hold is one hold (NB67)
    tables = []
    for t in send_out.wide_tables(conn):
        cols = [(c, ty) for c, ty in t.columns if c not in (t.key[0], "derpy_status")]   # the key is "id", or derpy_record_id when the source had none
        if not t.rows or not cols:
            continue
        # the wide table shortens pharmacy_fill_paid_amt to paid_amt; map back to the dictionary key for approval
        back = {}
        for a in d:
            short = a[len(t.name) + 1:] if a.startswith(t.name + "_") else a
            back.setdefault(short, a)
        out_cols = []
        for c, ty in cols:
            term = d.get(back.get(c, c)) or {}
            out_cols.append({"name": c, "type": STUDIO_TYPE.get(ty, STUDIO_TYPE.fallback),
                             "meaning": t.meanings.get(c) or "", "approval": term.get("approval") or "approved",
                             "unit": term.get("unit") or ""})
        rows = []
        for r in t.rows:
            rec = {c: _plain(r.get(c)) for c, _ty in cols}
            rec["__id"] = r[t.key[0]]
            flags = [f.strip() for f in (r.get("derpy_status") or "").split(";") if f.strip()]
            rec["__held"] = [f.split(":", 1)[0] for f in flags if ":held" in f]
            rec["__proposed"] = [f.split(":", 1)[0] for f in flags if f.endswith(":proposed")]
            rows.append(rec)
        names = {c for c, _ty in cols}
        th = []
        for ent, attr, value, code in holds:
            kind, _, ident = ent.partition(":")
            if kind != t.name:
                continue
            short = attr[len(kind) + 1:] if attr and attr.startswith(kind + "_") and attr[len(kind) + 1:] in names else attr
            th.append({"id": ident, "col": short, "value": value or "", "code": code})
        tables.append({"name": t.name, "cols": out_cols, "rows": rows, "holds": th})
    if not tables:
        fail("%s has no approved rows yet (approve some columns and load them first)" % store, 3)
    tables.sort(key=lambda x: -len(x["rows"]))
    mtime = dt.datetime.fromtimestamp(os.path.getmtime(store), dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return {"store": os.path.basename(os.path.abspath(store)), "built_at": mtime, "tables": tables}


def build(store, out):
    data = payload(store)
    app = pagekit.read(os.path.join(HERE, "app.html"))
    css = app[app.index("<style>") + 7: app.index("</style>")]
    root = css[css.index(":root{"): css.index("}", css.index(":root{")) + 1]   # Studio's colours and fonts, as written
    page = pagekit.read(os.path.join(HERE, "store_studio_app.html"))
    values = {"/*STUDIO_ROOT*/": root, "/*STORE*/": pagekit.js(data, separators=(",", ":"), default=str)}
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    pagekit.write(out, pagekit.fill(page, values, "store_studio_app.html"))
    n = sum(len(t["rows"]) for t in data["tables"])
    print("wrote %s: %d table%s, %d rows, %d held cells" % (out, len(data["tables"]), "" if len(data["tables"]) == 1 else "s",
                                                           n, sum(len(t["holds"]) for t in data["tables"])))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        fail("usage: python3 store_studio.py STORE OUT.html", 1)
    build(argv[0], argv[1])


if __name__ == "__main__":
    main()
