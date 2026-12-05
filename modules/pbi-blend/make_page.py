#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build two-tools.html (DRAFT): one metadata.csv, published to Tableau (T1) and Power BI (P1), side by side.

Everything on the page comes from one run on the demo warehouse: Tableau's data pane from the data source parts T1
writes (one folder level, folders A to Z, a drill path inside its folder), Power BI's field list read back from the
TMDL P1 writes (folders at any depth, names A to Z inside each folder), the rows behind each field, both receipts,
and the check numbers the database computed for each tool.

  python make_page.py [OUT_HTML] [--pg URL]      default: two-tools.html beside this file, on SQLite
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbi_blend as pb  # noqa: E402

blend, dbc, b = pb.blend, pb.dbc, pb.b
sys.path.insert(0, pb.BLEND)
sys.path.insert(0, os.path.join(HERE, "..", "pbi-improve"))
import demo_warehouse as dw  # noqa: E402
import pbi_improve as pi  # noqa: E402

WITNESS = [("paid", "dim_payer.payer_code"), ("pmpm", "dim_payer.payer_code")]


def tableau_pane(ir, rec):
    """Per data source part: folders as Tableau lists them (flattened, A to Z), fields in authored order inside each."""
    rank = {tuple(k): i for i, k in enumerate(ir["origin"].get("field_order", []))}
    parts = []
    for part in b.tableau_split(ir):
        folders = {}
        for t in part["tables"]:
            db_t = t["source"]["db_table"]
            for c in b.visible_columns(part, t):
                if c.get("hidden"):
                    continue
                folders.setdefault(b.tableau_folder(c["folder"]) if c.get("folder") else "", []).append(
                    {"label": b.caption(c), "subject": "column:%s.%s" % (db_t, c["name"]), "kind": "dim" if c.get("summarize") in (None, "none") else "num",
                     "o": rank.get((t["name"], "c", c["name"]), 10 ** 6)})
            for m in t.get("measures", []):
                folders.setdefault(b.tableau_folder(m["folder"]) if m.get("folder") else "", []).append(
                    {"label": b.caption(m), "subject": "measure:%s.%s" % (db_t, m["name"]), "kind": "num", "o": rank.get((t["name"], "m", m["name"]), 10 ** 6)})
            for h in t.get("hierarchies", []):
                folders.setdefault(b.tableau_folder(h["folder"]) if h.get("folder") else "", []).append(
                    {"label": h["name"], "subject": "hierarchy:%s.%s" % (db_t, h["name"]), "kind": "drill", "o": -1})
        parts.append({"name": part["name"], "folders": [{"name": k, "fields": sorted(v, key=lambda f: f["o"])} for k, v in sorted(folders.items())]})
    left_out = [{"item": i["item"], "why": i["why"]} for i in rec["items"] if i["status"] == "blocked"]
    return {"parts": parts, "left_out": left_out, "counts": rec["counts"]}


def powerbi_pane(out, ir):
    """Read back from the TMDL written: tables A to Z, display folders as a tree, names A to Z inside each folder."""
    inv = pi.load(out)
    by_caption = {}
    for t in ir["tables"]:
        for m in t.get("measures", []):
            by_caption[(t["name"], b.caption(m))] = "measure:%s.%s" % (t["source"]["db_table"], m.get("_role_of") or m["name"])
    db_of = {t["name"]: t["source"]["db_table"] for t in ir["tables"]}
    tables = []
    for t in sorted(inv["tables"], key=lambda x: x["name"].lower()):
        tree = {}

        def put(path, item):
            node = tree
            for p in [x for x in (path or "").split("\\") if x]:
                node = node.setdefault(("f", p), {})
            node[("i", item["label"].lower())] = item
        for c in t["columns"]:
            if c["hidden"]:
                continue
            put(c["folder"], {"label": c["name"], "subject": "column:%s.%s" % (db_of.get(t["name"], ""), c["source_column"] or ""), "kind": "dim" if c["summarize"] in (None, "none") else "num"})
        for m in t["measures"]:
            put(m["folder"], {"label": m["name"], "subject": by_caption.get((t["name"], m["name"]), ""), "kind": "num", "role": "USERELATIONSHIP" in (m["expr"] or "")})
        for h in t["hierarchies"]:
            put(h["folder"], {"label": h["name"], "subject": "hierarchy:%s.%s" % (db_of.get(t["name"], ""), h["name"]), "kind": "drill"})

        def flat(node):
            out = []
            for (k, name), v in sorted(node.items(), key=lambda kv: (kv[0][0] != "f", kv[0][1].lower())):
                out.append({"folder": name, "children": flat(v)} if k == "f" else v)
            return out
        if tree:
            tables.append({"name": t["name"], "items": flat(tree)})
    return tables


def rows_for(rows):
    cur = blend.current(rows)
    out = {}
    for s, attrs in cur.items():
        out[s] = [{"attr": a, "value": (r["value"] if len(r["value"]) < 160 else r["value"][:157] + "..."), "origin": r["origin"], "status": r["status"]}
                  for a, r in attrs.items() if not a.startswith("derpy.") and a not in ("_exists",)]
    return out


def build(pg=None):
    tmp = tempfile.mkdtemp(prefix="two-tools-")
    if pg:
        url = dw.build_postgres(pg, os.path.join(tmp, "w"))
    else:
        url = dw.build_sqlite(os.path.join(tmp, "w"))
    meta = os.path.join(tmp, "w", "metadata.csv")
    t1 = blend.publish(url, meta, os.path.join(tmp, "tableau"), witness=WITNESS) if pg else None
    p1 = pb.publish(url, meta, os.path.join(tmp, "powerbi"), witness=WITNESS + [("Paid amount (settled) by paid month", "dim_month.cal_year")])
    db = dbc.connect(url)
    ir_t, _rep = blend.build_ir(blend.read_rows(meta), dbc.catalog(db))
    rec_t = t1["receipt"] if t1 else blend.blend_receipt(ir_t, _rep, [])
    wit_t = t1["witness"] if t1 else blend.db_witness(db, ir_t, WITNESS)
    data = {"tableau": tableau_pane(ir_t, rec_t), "powerbi": powerbi_pane(os.path.join(tmp, "powerbi"), p1["ir"]),
            "pbi_counts": p1["receipt"]["counts"], "rows": rows_for(blend.read_rows(meta)),
            "witness": {"tableau": wit_t["checks"], "powerbi": p1["witness"]["checks"]},
            "db": "Postgres 16" if pg else "SQLite", "mode": p1["receipt"]["blend"]["mode"]}
    return data


def main():
    args = sys.argv[1:]
    pg = None
    if "--pg" in args:
        i = args.index("--pg")
        pg = args[i + 1]
        del args[i:i + 2]
    out = args[0] if args else os.path.join(HERE, "two-tools.html")
    data = build(pg)
    with open(os.path.join(HERE, "two_tools_page.html"), encoding="utf-8") as f:
        page = f.read()
    with open(out, "w", encoding="utf-8") as f:
        f.write(page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"), default=str).replace("</", "<\\/")))
    print(out)


if __name__ == "__main__":
    main()
