# SPDX-License-Identifier: Apache-2.0
"""Build improve.html from real runs of improve.py on the invented team data source. Run: python make_page.py"""
import csv
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import improve as I  # noqa: E402
import team_source as T  # noqa: E402
import blend  # noqa: E402
import demo_warehouse as dw  # noqa: E402

ORIGINS = ["derpybase", "inferred", "fill"]


def build():
    tmp = tempfile.mkdtemp(prefix="improve-page-")
    cat = T.postgres_catalog()
    tds = os.path.join(tmp, "Claims (Heronwood).tds")
    with open(tds, "w", encoding="utf-8") as f:
        f.write(T.team_tds(cat))
    res = I.run(tds, tmp, dw.semantic_rows(cat), cat)
    rp = os.path.join(tmp, "rows.csv")
    I.accept(os.path.join(HERE, "demo_fill.csv"), rp)
    rows = blend.read_rows(rp)
    inv = res["inventory"]
    iss = res["issues"]
    by_field = {}
    for x in iss:
        for n in x["subject"].split(" and "):
            by_field.setdefault(n, []).append(x["kind"])
    fields = [{"name": f["name"], "caption": f["caption"], "kind": f["kind"], "role": f["role"], "datatype": f["datatype"],
               "hidden": f["hidden"], "folder": f["folder"], "desc": f["description"], "table": f["table"],
               "reads": f["formula"] or "%s.%s" % (f["relation"], f["remote"]), "labels": len(f["value_labels"]),
               "issues": by_field.get(f["name"], []), "order": f["order"]} for f in inv["fields"]]
    props = []
    for i, r in enumerate(rows):
        if r["status"] == "proposed" and r["origin"] in ORIGINS:
            props.append({"seq": i, "subject": r["subject"], "attr": r["attr"], "value": blend.decode(r["attr"], r["value"]),
                          "origin": r["origin"], "note": r["note"], "kind": I.KINDS.get(r["attr"])})
    # the write-back, for real: everything approved, then the promise checked
    I.approve_all(rp, kinds=("captions", "descriptions", "pane", "hides"))     # the page shows hides too, marked
    out = os.path.join(tmp, "out")
    dest, rep = I.publish(tds, rp, out)
    with open(tds, encoding="utf-8") as f:
        before = f.read()
    with open(dest, encoding="utf-8") as f:
        after = f.read()
    kept = {x["name"] for x in I.inventory(I.load(dest)["ds"])["fields"]}
    witness = {"names": len(kept & {f["name"] for f in inv["fields"]}), "of": len(inv["fields"]),
               "violations": I.untouched(before, after), "changed": len([c for c in rep["changed"] if c["field"] != "(data pane)"]),
               "calcs": sum(f["kind"] == "calc" for f in inv["fields"])}
    kinds = {}
    for x in iss:
        kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
    return {"by": I.VERSION, "name": inv["name"], "fields": fields, "props": props, "drills": inv["drills"],
            "tables": inv["tables"], "relationships": inv["relationships"], "issues": kinds, "witness": witness,
            "ordering": inv["ordering"]}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "improve.html")
    with open(os.path.join(HERE, "improve_page.html"), encoding="utf-8") as f:
        page = f.read()
    data = json.dumps(build(), separators=(",", ":")).replace("</", "<\\/")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page.replace("/*DATA*/null", data))
    print("wrote %s (%d KB)" % (out, os.path.getsize(out) // 1024))


if __name__ == "__main__":
    main()
