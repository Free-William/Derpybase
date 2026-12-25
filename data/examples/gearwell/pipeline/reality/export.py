#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Export the whole flagged dataset for analysis anywhere: plain formats, the DERPYBase semantic layer rows Studio
reads, and one Studio extract file that carries all of it with its lineage and checksums.

  python export.py write --work WORK [--reality reality.json] [--answer ANSWER] --out DIR [--formats csv,sqlite,jsonl,xlsx,parquet]
  python export.py open FILE.dsx            # verify every part of an extract against its checksums and print what's in it

What goes out is rows too: rows/export.csv (one SQL per table: members, claims, versions, lineage to file and line,
diagnoses, procedures, stays, cost, risk, holds, flags and the knowledge rows), rows/suite_datasets.csv and
rows/suite.csv (the two Studio datasets and their fields).

  DIR/tables/<format>/   every table, written by modules/data-io send_out's writers and read back: a table whose row
                         count, column counts, sums or row digests differ after writing fails the export
  DIR/semantic/          Studio's dataset contract: rows/datasets.csv, rows/fields.csv, rows/flags.csv, data/*.csv
  DIR/gearwell-reality.dsx   the Studio extract (below)

The Studio extract (.dsx) is a zip with nothing compressed, so anything that reads a zip, or a page with forty lines
of JavaScript, can open it. extract.json names the format and version, says the data is synthetic, and lists every
part with its rows, bytes and sha256. Inside: semantic/ (what Studio opens), tables/ (every table as CSV with a CSVW
sidecar), lineage/reality.json (every traced flag, step by step from file and line), rows/ (the checks and the
knowledge they used). Every entry has the same timestamp, so the same load gives the same bytes."""
import argparse
import csv
import decimal
import gzip
import hashlib
import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "modules", "data-io"))
FORMAT = "derpybase-studio-extract"
VERSION = "1"
STAMP = (2026, 1, 1, 0, 0, 0)


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def itype(vals):
    vals = [v for v in vals if v not in (None, "")]
    if vals and all(isinstance(v, int) for v in vals):
        return "int64"
    if vals and all(isinstance(v, (int, float)) for v in vals):
        return "decimal"
    return "string"


def tables(db):
    import send_out as so
    out = []
    for t in rows("export.csv"):
        cur = db.execute(t["sql"])
        cols = [d[0] for d in cur.description]
        data = cur.fetchall()
        types = [itype([r[i] for r in data]) for i in range(len(cols))]
        recs = []
        for r in data:
            rec = {}
            for c, ty, v in zip(cols, types, r):
                if ty == "decimal" and v not in (None, ""):
                    v = decimal.Decimal(repr(v)) if isinstance(v, float) else decimal.Decimal(v)
                elif ty == "string" and v is not None:
                    v = str(v)
                rec[c] = v
            recs.append(rec)
        out.append(so.Table("gw_" + t["table"], list(zip(cols, types)), recs, key=(),
                            comment="Gearwell (invented plan, synthetic robots): " + t["about"]))
    return out


def plain(tabs, out, formats):
    """Each format through send_out's writer, then read back and compared."""
    import send_out as so
    receipt = {}
    for fmt in formats:
        if fmt == "parquet":
            try:
                import pyarrow  # noqa: F401
            except ImportError:
                receipt[fmt] = "skipped: pyarrow is not installed here (pip install pyarrow, then run again)"
                continue
        if fmt == "xlsx":
            try:
                import openpyxl  # noqa: F401
            except ImportError:
                receipt[fmt] = "skipped: openpyxl is not installed here"
                continue
        target = os.path.join(out, "tables", fmt)
        os.makedirs(target, exist_ok=True)
        if fmt == "csv":
            so.write_csv(tabs, target)
        elif fmt == "jsonl":
            so.write_jsonl(tabs, target)
        elif fmt == "parquet":
            so.write_arrow(tabs, target, "parquet")
        elif fmt == "sqlite":
            target = os.path.join(target, "gearwell-reality.sqlite")
            if os.path.exists(target):
                os.remove(target)
            so.write_sqlite(tabs, target)
            target = "sqlite:///" + target
        elif fmt == "xlsx":
            target = os.path.join(target, "gearwell-reality.xlsx")
            so.write_xlsx(tabs, target)
        got = so.readback(tabs, target, fmt)
        bad = [t.name for t in tabs if not so.same(so.checks(t), got[t.name])]
        if bad:
            raise SystemExit("%s: read back differs for %s" % (fmt, ", ".join(bad)))
        receipt[fmt] = {t.name: len(t.rows) for t in tabs}
    return receipt


def planted_flags(db, answer):
    sys.path.insert(0, HERE)
    import reality
    cases = reality.planted(answer)
    ids = [x for c in cases for x in c["files_ids"].split() if x]
    db.execute("DROP TABLE IF EXISTS temp.tmp_planted")
    db.execute("CREATE TEMP TABLE tmp_planted (flag)")
    if ids:
        db.execute("INSERT INTO tmp_planted SELECT DISTINCT f.flag FROM r_flag f JOIN r_cc c ON c.chain IN (f.a_chain, f.b_chain) "
                   "WHERE c.ver IN (%s)" % ",".join("?" * len(ids)), ids)


def semantic(db, out):
    """Studio's dataset contract (data/examples/suite/export.py writes the same shapes)."""
    files = {}
    ds_rows, field_rows = [], []
    fields = rows("suite.csv")
    for d in rows("suite_datasets.csv"):
        cur = db.execute(d["sql"])
        cols = [x[0] for x in cur.description]
        data = cur.fetchall()
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        w.writerows(data)
        files["semantic/data/%s.csv" % d["id"]] = buf.getvalue()
        ds_rows.append({"id": d["id"], "title": d["title"], "blurb": d["blurb"], "grain": d["grain"],
                        "licence": "Apache-2.0 (ours)", "credit": "Invented by Team DERPY from rows in data/examples/gearwell/spec",
                        "source_url": "", "best_for": d["best_for"], "file": "data/%s.csv" % d["id"], "kind": "synthetic",
                        "holds": db.execute("SELECT count(*) FROM r_flag").fetchone()[0] if d["id"] == "gw-reality-flags" else 0})
        for f in fields:
            if f["dataset"] == d["id"]:
                if f["field"] not in cols:
                    raise SystemExit("suite.csv names %s.%s, which the dataset's SQL doesn't give" % (d["id"], f["field"]))
                field_rows.append(dict(f, synthetic=1))
    flags = db.execute("SELECT 'gw-reality-flags' AS dataset, flag, rule, kind, member, day, b_chain, b_what, status, detail FROM r_flag ORDER BY flag")

    def csvtext(cols, data):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        w.writerows(data)
        return buf.getvalue()
    files["semantic/rows/datasets.csv"] = csvtext(list(ds_rows[0]), [list(r.values()) for r in ds_rows])
    files["semantic/rows/fields.csv"] = csvtext(["dataset", "field", "kind", "label", "unit", "about", "source_field", "synthetic", "agg"],
                                                [[r[c] for c in ("dataset", "field", "kind", "label", "unit", "about", "source_field", "synthetic", "agg")] for r in field_rows])
    files["semantic/rows/flags.csv"] = csvtext([x[0] for x in flags.description], flags.fetchall())
    for name, text in files.items():
        p = os.path.join(out, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    return files


def extract(path, parts, title):
    """Write the .dsx: stored (uncompressed) entries, fixed timestamps, extract.json first."""
    listing = []
    for name in sorted(parts):
        b = parts[name] if isinstance(parts[name], bytes) else parts[name].encode("utf-8")
        parts[name] = b
        n = b.count(b"\n") - 1 if name.endswith(".csv") else None
        listing.append({"path": name, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "rows": n})
    head = {"format": FORMAT, "version": VERSION, "title": title, "synthetic": True,
            "about": "Gearwell is an invented health plan whose members are robots; every row is synthetic. "
                     "How we make synthetic data: docs/33-how-we-make-synthetic-data.md",
            "licence": "Apache-2.0 (Team DERPY)", "open_with": "DERPYBase Studio (File > Open your own data, or drop it on the page), or any zip reader",
            "datasets": [p["path"] for p in listing if p["path"].startswith("semantic/data/")], "parts": listing}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, b in [("extract.json", json.dumps(head, indent=1).encode("utf-8"))] + [(k, parts[k]) for k in sorted(parts)]:
            zi = zipfile.ZipInfo(name, STAMP)
            zi.compress_type = zipfile.ZIP_STORED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, b)
    return head


def open_extract(path):
    """Read a .dsx back: every part must match extract.json's bytes and sha256."""
    with zipfile.ZipFile(path) as z:
        entries = z.namelist()
        if len(entries) != len(set(entries)):
            raise SystemExit("a name appears twice in the zip: %s" % sorted({n for n in entries if entries.count(n) > 1}))
        if not entries or entries[0] != "extract.json":
            raise SystemExit("extract.json must come first")
        if any(i.compress_type != zipfile.ZIP_STORED for i in z.infolist()):
            raise SystemExit("a part is compressed; a Studio extract stores every part as is")
        head = json.loads(z.read("extract.json"))
        if head.get("format") != FORMAT:
            raise SystemExit("not a Studio extract: format is %r" % head.get("format"))
        if str(head.get("version")) != str(VERSION):
            raise SystemExit("extract version %r; this reader knows %r" % (head.get("version"), VERSION))
        names = set(z.namelist()) - {"extract.json"}
        listed = {p["path"] for p in head["parts"]}
        if names != listed:
            raise SystemExit("extract.json and the zip disagree: %s" % sorted(names ^ listed))
        for p in head["parts"]:
            b = z.read(p["path"])
            if len(b) != p["bytes"] or hashlib.sha256(b).hexdigest() != p["sha256"]:
                raise SystemExit("part %s does not match its checksum" % p["path"])
    return head


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["write", "open"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--work")
    ap.add_argument("--reality", default=os.path.join(HERE, "reality.json"))
    ap.add_argument("--answer")
    ap.add_argument("--out")
    ap.add_argument("--formats", default="csv,sqlite,jsonl,xlsx,parquet")
    a = ap.parse_args(argv)
    if a.what == "open":
        head = open_extract(a.file)
        print("%s v%s: %s, %d parts, all checksums match" % (head["format"], head["version"], head["title"], len(head["parts"])))
        for p in head["parts"]:
            print("  %-48s %10d bytes  %s" % (p["path"], p["bytes"], "" if p["rows"] is None else "%d rows" % p["rows"]))
        return 0
    sys.path.insert(0, HERE)
    import reality
    db = reality.connect(a.work)
    reality.install(db)
    os.makedirs(a.out, exist_ok=True)
    tabs = tables(db)
    receipt = {"plain": plain(tabs, a.out, [f for f in a.formats.split(",") if f])}
    planted_flags(db, a.answer)
    parts = semantic(db, a.out)
    csvdir = os.path.join(a.out, "tables", "csv")
    if os.path.isdir(csvdir):
        for fn in sorted(os.listdir(csvdir)):
            with open(os.path.join(csvdir, fn), "rb") as f:
                parts["tables/" + fn] = f.read()
    if os.path.exists(a.reality):
        with open(a.reality, "rb") as f:
            parts["lineage/reality.json"] = f.read()
    for fn in sorted(os.listdir(ROWS)):
        with open(os.path.join(ROWS, fn), "rb") as f:
            parts["rows/" + fn] = f.read()
    path = os.path.join(a.out, "gearwell-reality.dsx")
    head = extract(path, parts, "Gearwell reality checks: flags, traces and the data behind them")
    open_extract(path)
    receipt["extract"] = {"file": os.path.basename(path), "parts": len(head["parts"]), "bytes": os.path.getsize(path)}
    with open(os.path.join(a.out, "receipt.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1)
    print(json.dumps({k: (v if k != "plain" else {f: (len(x) if isinstance(x, dict) else x) for f, x in v.items()})
                      for k, v in receipt.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
