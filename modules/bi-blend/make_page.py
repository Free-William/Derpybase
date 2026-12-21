#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build blend.html (DRAFT): the T1 module drawn from real runs, in Studio's style.

Every number and name on the page comes from running the module on the demo warehouse (demo_warehouse.py), in three
scenes: a cold start (only the catalog and inferences), the semantic layer we already hold, and the database changing
under it (fct_claim.paid_amt renamed). The witness numbers are computed by the database with plain GROUP BY queries.

  python make_page.py [OUT_HTML] [--pg URL]     default OUT_HTML: blend.html beside this file; --pg uses Postgres
                                                (a database this script may write the demo schema into)
"""
import re
import os
import shutil
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402
sys.path.insert(0, HERE)
import blend  # noqa: E402
import dbconnect as dbc  # noqa: E402
import demo_warehouse as dw  # noqa: E402

b = blend.b
WITNESS = [("paid", "dim_payer.payer_code"), ("mm_any", "dim_payer.payer_code"), ("pmpm", "dim_payer.payer_code"),
           ("held_chains", "dim_payer.payer_code")]


def pane(ir, rep, rows, cat):
    """What Tableau's data pane would list, per data source part: folders (one level, as Tableau flattens them),
    fields with caption, type and description, measures with their calculation, drill paths, and what's left out."""
    cur = blend.current(rows)
    rank = {tuple(k): i for i, k in enumerate(ir["origin"].get("field_order", []))}

    def order(tn, kind, nm):
        return rank.get((tn, kind, nm), 10 ** 6)
    parts = []
    names_all = {}
    for part in b.tableau_split(ir):
        names = b.tableau_names(part)
        tables = []
        for t in b.tableau_order(part):
            fields = []
            db_t = t["source"]["db_table"]
            for c in b.visible_columns(part, t):
                subj = "column:%s.%s" % (db_t, c["name"])
                d = c.get("derpy") or {}
                fields.append({"kind": "measure" if c.get("summarize") not in (None, "none") and c["datatype"] in dbc.NUMERIC else "dimension",
                               "caption": b.caption(c), "name": names[(t["name"], c["name"])], "db": "%s.%s" % (db_t, c["name"]),
                               "type": c["datatype"], "folder": b.tableau_folder(c["folder"]) if c.get("folder") else "",
                               "path": c.get("folder") or "", "order": order(t["name"], "c", c["name"]),
                               "hidden": bool(c.get("hidden")), "desc": b.describe(c, "tableau", b.omitted_names(part)) or "",
                               "labels": len(c.get("value_labels") or {}), "subject": subj,
                               "statuses": _statuses(cur.get(subj, {})), "bare": subj in rep["bare"]})
            for m in t.get("measures", []):
                try:
                    calc = b.to_tableau_calc(part, b.parse_formula(part, m["formula"]))
                except Exception:          # noqa: BLE001  (a measure tableau_split left in but can't compile is shown as blocked)
                    calc = None
                if not b._reads_only(part, m) or calc is None:
                    continue
                subj = "measure:%s.%s" % (db_t, m["name"])
                fields.append({"kind": "calc", "caption": b.caption(m), "name": m["name"], "db": m["formula"], "type": "calc",
                               "folder": b.tableau_folder(m["folder"]) if m.get("folder") else "", "hidden": bool(m.get("hidden")),
                               "path": m.get("folder") or "", "order": order(t["name"], "m", m["name"]),
                               "desc": b.describe(m, "tableau", b.omitted_names(part)) or "", "calc": calc, "subject": subj,
                               "statuses": _statuses(cur.get(subj, {})), "reads": _reads(m["formula"], part)})
            tables.append({"name": t["name"], "db": db_t, "fields": fields,
                           "drill": [{"name": h["name"], "levels": [b.caption(b.column(t, l)) for l in h["levels"]],
                                      "folder": b.tableau_folder(h["folder"]) if h.get("folder") else "", "path": h.get("folder") or "",
                                      "order": min(order(t["name"], "c", l) for l in h["levels"])} for h in t.get("hierarchies", [])],
                           "desc": t.get("description") or ""})
        if part.get("_multi_fact"):      # as written: a multi-fact source can't publish nested calculations
            calcs = {"[%s]" % b.tableau_measure_name(part, t["name"], f["name"]): f["calc"] for t in tables for f in t["fields"] if f.get("calc")}
            for t in tables:
                for f in t["fields"]:
                    if f.get("calc"):
                        for _ in range(4):
                            f["calc"] = re.sub(r"\(?(\[Calculation_[^\]]+\])\)?", lambda m: "(%s)" % calcs[m.group(1)] if m.group(1) in calcs else m.group(0), f["calc"])
        parts.append({"name": part["name"].split(" - ")[-1], "tables": tables})
    rec = blend.blend_receipt(ir, rep, [])
    left = [{"item": i["item"], "why": i["why"]} for i in rec["items"] if i["status"] == "blocked"]
    return {"parts": parts, "left_out": left, "counts": rec["counts"]}


def _reads(formula, part):
    cols, tabs, meas = blend.formula_refs(formula)
    return ["%s.%s" % c for c in cols] + tabs + ["[%s]" % m for m in meas]


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("_statuses()", "code/fork/modules/bi-blend/make_page")
def _statuses(attrs):
    out = {}
    for a, r in attrs.items():
        out[a] = {"status": r["status"], "origin": r["origin"], "value": r["value"][:160], "note": r["note"][:160]}
    return out


def scene(title, rows, cat, db, include_proposed=False):
    ir, rep = blend.build_ir(rows, cat, include_proposed)
    counts = {"approved": 0, "proposed": 0, "held": 0}
    remapped = {"column:" + x.split(" -> ")[0] for x in rep.get("remapped", [])}
    for s, attrs in blend.current(rows).items():
        for a, r in attrs.items():
            if s in remapped and a == "_state":
                continue        # an approved remap settles the hold on the old name
            counts[r["status"]] += 1
    wit = None
    try:
        wit = blend.db_witness(db, ir, [w for w in WITNESS if any(m["name"] == w[0] for t in ir["tables"] for m in t["measures"])])
    except Exception as e:  # noqa: BLE001
        wit = {"error": str(e), "checks": []}
    return {"title": title, "pane": pane(ir, rep, rows, cat), "rows": counts, "rows_total": len(rows),
            "report": {k: rep[k] for k in ("held", "refused", "bare", "db_comments")}, "proposed": len({p["subject"] for p in rep["proposed"]}),
            "proposed_list": rep["proposed"][:400], "witness": wit["checks"] if wit else []}


def build(url, workdir):
    db = dbc.connect(url)
    cat = dbc.catalog(db)
    prof = dbc.profile(db, cat)
    cold = blend.facts_rows(cat) + blend.propose(cat, prof, db)
    warm = dw.semantic_rows(cat)
    scenes = [scene("Cold start: the catalog and what can be inferred", cold, cat, db),
              scene("With the semantic layer we already hold", warm, cat, db)]
    # the database changes under it: a copy with paid_amt renamed
    if url.startswith("sqlite:///"):
        p2 = os.path.join(workdir, "changed.db")
        shutil.copy(url[len("sqlite:///"):], p2)
        con = sqlite3.connect(p2)
        con.execute("ALTER TABLE fct_claim RENAME COLUMN paid_amt TO paid_amount")
        con.commit()
        con.close()
        db2 = dbc.connect("sqlite:///" + p2)
    else:
        raise SystemExit("the drift scene renames a column on a SQLite copy; build the page from SQLite")
    cat2 = dbc.catalog(db2)
    new = blend.drift(warm, cat2, learned_at="2026-12-02T18:00:00Z")
    s3 = scene("The database changes: fct_claim.paid_amt is renamed", warm + new, cat2, db2)
    s3["drift"] = [{"subject": r["subject"], "attr": r["attr"], "status": r["status"], "note": r["note"]} for r in new]
    scenes.append(s3)
    # a person approves the remap the drift check proposed: every field and measure that read paid_amt reads paid_amount
    ok = [blend.row(r["subject"], r["attr"], r["value"], "person", "approved", "approved by a person", "2026-12-02T18:05:00Z")
          for r in new if r["attr"] == "renamed_to"]
    s4 = scene("A person approves the remap", warm + new + ok, cat2, db2)
    s4["drift"] = s3["drift"]
    s4["approved"] = [{"subject": r["subject"], "attr": r["attr"], "value": r["value"]} for r in ok]
    s4["remapped"] = blend.build_ir(warm + new + ok, cat2)[1]["remapped"]
    scenes.append(s4)
    # T1c: every fact in one data source (Tableau 2024.2+), so PMPM travels instead of being left out
    with blend.several_facts():
        s5 = scene("Several facts in one data source (Tableau 2024.2 and later)", warm, cat, db)
    s5["several_facts"] = True
    scenes.append(s5)
    catalog_view = []
    inferred = {r["subject"] for r in cold if r["subject"].startswith("relationship:") and r["origin"] == "inferred"}
    for t in cat["tables"]:
        catalog_view.append({"name": t["name"], "comment": t.get("comment"), "pk": t["primary_key"],
                             "columns": [{"name": c["name"], "type": c["datatype"], "native": c["native"], "comment": c.get("comment")}
                                         for c in t["columns"]],
                             "fks": [{"col": f["columns"][0], "ref": f["ref_table"], "refcol": f["ref_columns"][0]} for f in t["foreign_keys"]]})
    prof_summary = {"rows": len(prof), "small_cells": sum(1 for r in prof if r["metric"] == "small_cells"),
                    "identifiers": sum(1 for r in prof if r["metric"] == "identifier"),
                    "values": sum(1 for r in prof if r["metric"] == "value")}
    return {"by": blend.VERSION, "database": db.facts(), "catalog": catalog_view, "inferred": sorted(inferred),
            "profile": prof_summary, "scenes": scenes}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "blend.html")
    work = tempfile.mkdtemp(prefix="blend-page-")
    try:
        url = dw.build_sqlite(work)
        data = build(url, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pagekit.write_data(os.path.join(HERE, "blend_page.html"), out, data, ensure_ascii=False, default=str)
    print("wrote %s (%d KB)" % (out, os.path.getsize(out) // 1024))


if __name__ == "__main__":
    main()
