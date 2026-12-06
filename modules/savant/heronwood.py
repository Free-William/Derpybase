# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The out-of-domain test (EXPERIMENT): the Heronwood demo warehouse the BI modules use, and the answers from the
semantic layer the team already holds for it (bi-blend's metadata.csv, written by Studio people and checkers, not by
the savant's generator). Claims and coverage appear nowhere in vocab.csv, so this is a domain the savant never saw.

Truth taken from metadata.csv as it stands: relationships (declared, undeclared and role-playing), drill paths,
summarize, captions, hidden. Roles are derived from those rows: a dimension table's primary key is a key, a column
with a relationship is a foreign key (a date key when it points at the calendar), a summarized column is a measure,
a date-typed column a date. Two labels are this experiment's own and say so: load_batch and loaded_at are technical
(the warehouse doc calls them columns DERPYBase has never described). Hidden is scored on non-measure columns only,
because Studio hides raw measure columns behind measure objects, a convention the corpus doesn't have.

  python heronwood.py OUT_DIR      writes OUT_DIR/heronwood.db, OUT_DIR/metadata.csv, OUT_DIR/heronwood.json
"""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import savant  # noqa: E402

CALENDAR = {"dim_month"}
TECHNICAL = {"fct_claim.load_batch", "fct_claim.loaded_at"}


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "..", "bi-blend", "demo_warehouse.py"), "sqlite", out_dir],
                   check=True, stdout=subprocess.DEVNULL)
    wh = savant.from_sqlite(os.path.join(out_dir, "heronwood.db"))
    meta = savant.read_csv(os.path.join(out_dir, "metadata.csv"))
    wh["truth"] = truth(wh, meta)
    wh["domain"] = "heronwood"
    with open(os.path.join(out_dir, "heronwood.json"), "w", encoding="utf-8") as f:
        json.dump(wh, f)
    return wh


def truth(wh, meta):
    by = {}
    for r in meta:
        by.setdefault(r["subject"], {})[r["attr"]] = r["value"]
    cols = {"%s.%s" % (t["name"], c["name"]): (t, c) for t in wh["tables"] for c in t["columns"]}
    rel = {s.split(":", 1)[1] for s in by if s.startswith("relationship:") and "active" in by[s]}
    src = {r.split("->")[0]: r.split("->")[1] for r in rel}
    out = []

    def T(s, a, v):
        out.append({"subject": s, "attr": a, "value": v})

    for key, (t, c) in cols.items():
        a = by.get("column:" + key, {})
        if key in TECHNICAL:
            role = "technical"
        elif key in src:
            role = "date" if src[key].split(".")[0] in CALENDAR else "fk"
        elif c["pk"]:
            role = "key"
        elif "summarize" in a:
            role = "measure"
        elif c["type"] in ("date", "timestamp"):
            role = "date"
        else:
            role = "dimension"
        s = "column:" + key
        T(s, "role", role)
        if "summarize" in a:
            T(s, "summarize", a["summarize"])
        if "caption" in a:
            T(s, "caption", a["caption"])
        if "description" in a:
            T(s, "description", a["description"])    # for the language half (lora/); evaluate.py doesn't score it
        if role != "measure":
            hidden = a.get("hidden") == "true" or role == "technical"
            T(s, "hidden", "true" if hidden else "false")
    for r in sorted(rel):
        T("relationship:" + r, "active", "true")
    for s, a in by.items():
        if s.startswith("hierarchy:") and "levels" in a:
            tb = s.split(":", 1)[1].split(".")[0]
            lv = json.loads(a["levels"])
            for p, c in zip(lv, lv[1:]):
                T("hierarchy:%s.%s>%s" % (tb, p, c), "levels", json.dumps([p, c]))
    return out


if __name__ == "__main__":
    wh = build(sys.argv[1])
    print("heronwood: %d tables, %d truth rows" % (len(wh["tables"]), len(wh["truth"])))
