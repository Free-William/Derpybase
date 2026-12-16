#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Turn example sets into Studio suite datasets, as rows say. Run: python export.py OUTDIR [cut ...]

cuts.csv says which set, fact table and fields make each suite dataset, and whether to aggregate; kinds.csv maps a
dictionary role and type to the suite's field kind. Joins come from the set's own relationships.csv (shortest path
from the fact, first listed role wins). Writes OUTDIR/rows/datasets.csv, OUTDIR/rows/fields.csv, OUTDIR/data/<cut>.csv
in the suite's contract, plus source_field, synthetic and holds so the suite can show where every number came from.
Run each set's build.py first (check.py does)."""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = os.path.dirname(HERE)


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wr(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def path_to(rels, start, goal):
    """Shortest join path start -> goal as [(from_field, to_table, to_field)]; first-listed relationship wins ties."""
    frontier, seen = [(start, [])], {start}
    while frontier:
        nxt = []
        for t, p in frontier:
            if t == goal:
                return p
            for r in rels:
                if r["from_table"] == t and r["to_table"] not in seen:
                    seen.add(r["to_table"])
                    nxt.append((r["to_table"], p + [(r["from_table"], r["from_field"], r["to_table"], r["to_field"])]))
        frontier = nxt
    raise SystemExit("no join path from %s to %s" % (start, goal))


def agg_of(x, cut, aggs):
    """How the suite should roll a measure up: an averaged cut is a mean; otherwise agg.csv by unit, else sum."""
    if cut["aggregate"] == "avg":
        return "mean"
    return next((a["agg"] for a in aggs if a["unit"] == x["unit"]), "sum")


FROM = {}   # --from SET=DIR reads that set's tables from DIR (e.g. the full 120,000-member claims run outside git)


def export(cut, kinds, out, aggs):
    d = os.path.join(SETS, cut["set"])
    dic = {(x["table"], x["field"]): x for x in rd(os.path.join(d, "semantic", "dictionary.csv"))}
    rels = rd(os.path.join(d, "semantic", "relationships.csv"))
    man = rd(os.path.join(d, "raw", "MANIFEST.csv"))
    hp = os.path.join(FROM[cut["set"]], "holds.csv") if cut["set"] in FROM else os.path.join(d, "holds.csv")
    holds = rd(hp) if os.path.exists(hp) else []
    tables = {}

    def table(t):
        if t not in tables:
            rows = rd(os.path.join(FROM.get(cut["set"], os.path.join(d, "tables")), t + ".csv"))
            tables[t] = rows
        return tables[t]

    def index(t, f):
        key = (t, f, "idx")
        if key not in tables:
            tables[key] = {r[f]: r for r in table(t)}
        return tables[key]

    specs = [f.split("=", 1) for f in cut["fields"].split("|")]   # table.field[=Label[~kind]]
    fields = [tuple(x[0].split(".", 1)) for x in specs]
    labels = {tuple(x[0].split(".", 1)): x[1].split("~")[0] for x in specs if len(x) == 2}
    forced = {tuple(x[0].split(".", 1)): x[1].split("~")[1] for x in specs if len(x) == 2 and "~" in x[1]}
    names = [f for _, f in fields]
    cols = [f if names.count(f) == 1 else "%s_%s" % (t.split("_", 1)[1], f) for t, f in fields]
    src = dict(zip(cols, fields))
    paths = {t: path_to(rels, cut["fact"], t) for t, _ in fields}
    rows = []
    for r in table(cut["fact"]):
        out_row = {}
        for (t, f), c in zip(fields, cols):
            cur = r
            for _, ff, tt, tf in paths[t]:
                cur = index(tt, tf).get(cur.get(ff, ""), {}) if cur else {}
            out_row[c] = cur.get(f, "") if cur else ""
        rows.append((out_row, r))

    for clause in filter(None, cut.get("where", "").split(";")):   # field>=v, field<=v, field=a/b, field%n=0 (a cut column, else a fact field)
        import re
        f_, op, v = re.match(r"(\w+)(>=|<=|%\d+=|=)(.*)", clause).groups()
        def keep(r, f_=f_, op=op, v=v):
            x = r[0][f_] if f_ in r[0] else r[1].get(f_, "")
            if x == "":
                return False
            if op == ">=":
                return float(x) >= float(v)
            if op == "<=":
                return float(x) <= float(v)
            if op.startswith("%"):
                return float(x) % int(op[1:-1]) == float(v)
            return x in v.split("/")
        rows = [r for r in rows if keep(r)]
    rows = [r for r, _ in rows]

    kind = {}
    for (t, f), c in zip(fields, cols):
        x = dic[(t, f)]
        k = [m["kind"] for m in kinds if m["role"] == x["role"] and m["type"] == x["type"]]
        if not k:
            raise SystemExit("%s.%s: no kind for role %s, type %s in kinds.csv" % (t, f, x["role"], x["type"]))
        kind[c] = forced.get((t, f), k[0])
    if cut["aggregate"]:
        dims = [c for c in cols if kind[c] != "measure"]
        meas = [c for c in cols if kind[c] == "measure"]
        groups = defaultdict(list)
        for r in rows:
            groups[tuple(r[c] for c in dims)].append(r)
        agg = []
        for g, rs in sorted(groups.items()):
            a = dict(zip(dims, g))
            a["rows"] = len(rs)
            for m in meas:
                vals = [float(r[m]) for r in rs if r[m] != ""]
                v = (sum(vals) / len(vals) if cut["aggregate"] == "avg" else sum(vals)) if vals else ""
                a[m] = "" if v == "" else ("%.2f" % v).rstrip("0").rstrip(".")
            agg.append(a)
        rows, cols = agg, dims + ["rows"] + meas
        kind["rows"] = "measure"
    wr(os.path.join(out, "data", cut["cut"] + ".csv"), cols, rows)

    field_rows = []
    for c in cols:
        if c == "rows":
            field_rows.append({"dataset": cut["cut"], "field": c, "kind": "measure", "label": "Records",
                               "unit": "records", "about": "How many source rows each line sums up",
                               "source_field": "(count)", "synthetic": 0, "agg": "sum"})
            continue
        t, f = src[c]
        x = dic[(t, f)]
        syn = int(x["meaning"].upper().startswith("SYNTHETIC"))
        about = x["meaning"] + (" (%s of each group)" % ("average" if cut["aggregate"] == "avg" else "total")
                                if cut["aggregate"] and kind[c] == "measure" else "")
        field_rows.append({"dataset": cut["cut"], "field": c, "kind": kind[c], "label": labels.get((t, f), x["meaning"].split(":")[0][:48])
                           + (" (synthetic depth)" if syn else ""), "unit": x["unit"], "about": about,
                           "source_field": x["source_field"], "synthetic": syn,
                           "agg": agg_of(x, cut, aggs) if kind[c] == "measure" else ""})
    used = {t for t, _ in fields}
    m0 = man[0] if man else {}
    invented = os.path.isdir(os.path.join(d, "spec")) or "fictional" in m0.get("publisher", "").lower()
    real = "synthetic" if invented else "real"
    if any(fr["synthetic"] for fr in field_rows):
        real = "mixed" if real == "real" else real
    ds = {"id": cut["cut"], "title": cut["title"], "blurb": cut["blurb"],
          "grain": "one line per " + (", ".join(c for c in cols if kind[c] != "measure") if cut["aggregate"] else cut["fact"].replace("fact_", "")),
          "licence": m0.get("licence", "") or ("Apache-2.0 (ours)" if invented else ""),
          "credit": m0.get("citation", "") or "Invented by Team DERPY from rows in data/examples/%s/spec" % cut["set"], "source_url": m0.get("url", ""),
          "best_for": cut["best_for"], "file": "data/%s.csv" % cut["cut"], "kind": real,
          "holds": sum(1 for h in holds if h["table"] in used)}
    # what the suite's right-click menus chain through: held rows with reasons, and drill paths
    col_of = {src[c]: c for c in cols if c in src}
    held = [{"dataset": cut["cut"], "table": h["table"], "key": h["key"], "field": col_of.get((h["table"], h["field"]), ""),
             "source_field": h["field"], "value": h["value"], "code": h["code"], "reason": h["reason"]}
            for h in holds if h["table"] in used]
    drill, hier = [], defaultdict(list)
    hp = os.path.join(d, "semantic", "hierarchies.csv")
    for h in (rd(hp) if os.path.exists(hp) else []):
        hier[h["hierarchy"]].append(h)
    for name, levels in hier.items():
        have = [col_of[(h["table"], h["field"])] for h in sorted(levels, key=lambda h: int(h["level"]))
                if (h["table"], h["field"]) in col_of]
        drill += [{"dataset": cut["cut"], "hierarchy": name, "from_field": a, "to_field": b} for a, b in zip(have, have[1:])]
    # semantic model rows (the shapes make_dictionary.py drafts): terms, notes, edges, measures
    terms, notes = [], []
    np_ = os.path.join(d, "semantic", "notes.csv")
    hand = rd(np_) if os.path.exists(np_) else []
    held_by = defaultdict(dict)
    for h in holds:
        held_by[(h["table"], h["field"])].setdefault(h["code"], [0, h["reason"]])[0] += 1
    for fr in field_rows:
        c = fr["field"]
        if c == "rows":
            continue
        t, f = src[c]
        x = dic[(t, f)]
        terms.append({"dataset": cut["cut"], "field": c, "name": fr["label"], "role": fr["kind"], "entity": t.split("_", 1)[1],
                      "grain": "one per " + t.split("_", 1)[1].replace("_", " "), "additivity": {"sum": "additive", "mean": "non-additive (average)"}.get(fr["agg"], ""),
                      "datatype": x["type"], "unit": x["unit"], "origin": "synthetic" if fr["synthetic"] else ("invented" if real == "synthetic" else "observed"),
                      "approval": "proposed", "meaning": x["meaning"], "came_from": "data/examples/%s: %s.%s <- %s" % (cut["set"], t, f, x["source_field"])})
        cf = "data/examples/%s/semantic/dictionary.csv" % cut["set"]
        if x["blank_meaning"]:
            notes.append({"dataset": cut["cut"], "target": c, "value": "", "kind": "blank", "text": "A blank here means: " + x["blank_meaning"], "came_from": cf})
        if fr["synthetic"]:
            notes.append({"dataset": cut["cut"], "target": c, "value": "", "kind": "caveat", "text": "Synthetic depth, seeded and labeled; not in the source.", "came_from": cf})
        for code, (n, why) in sorted(held_by.get((t, f), {}).items()):
            notes.append({"dataset": cut["cut"], "target": c, "value": "", "kind": "breaks",
                          "text": "%d row%s held at the gate (%s)%s %s" % (n, "" if n == 1 else "s", code, ", e.g." if n > 1 else ":", why), "came_from": "data/examples/%s/holds.csv" % cut["set"]})
        for h in hand:
            if (h["table"], h["field"]) == (t, f):
                notes.append({"dataset": cut["cut"], "target": c, "value": h["value"], "kind": h["kind"], "text": h["text"],
                              "came_from": "data/examples/%s/semantic/notes.csv" % cut["set"]})
    edges = [{"dataset": cut["cut"], "from_table": r["from_table"], "from_field": r["from_field"], "to_table": r["to_table"],
              "to_field": r["to_field"], "cardinality": r["cardinality"], "meaning": r["meaning"],
              "columns_from_to_table": "|".join(c for c in cols if c in src and src[c][0] == r["to_table"])}
             for r in rels if r["from_table"] in used | {cut["fact"]} and r["to_table"] in used]
    meas = []
    for m in rd(os.path.join(d, "semantic", "measures.csv")):
        meas.append({"dataset": cut["cut"], "name": m["name"], "label": m["label"], "table": m["table"], "expr": m["expr"],
                     "per": m.get("per", ""), "scale": m.get("scale", ""), "unit": m["unit"], "meaning": m["meaning"],
                     "in_this_cut": int(m["table"] == cut["fact"] or m["table"] in used)})
    return ds, field_rows, len(rows), held, drill, (terms, notes, edges, meas)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    name = "datasets"
    if "--name" in argv:   # --name examples writes rows/datasets-examples.csv and rows/fields-examples.csv
        i = argv.index("--name")
        name, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    while "--from" in argv:
        i = argv.index("--from")
        k, v = argv[i + 1].split("=", 1)
        FROM[k] = v
        argv = argv[:i] + argv[i + 2:]
    out, only = argv[0], set(argv[1:])
    aggs = rd(os.path.join(HERE, "agg.csv"))
    kinds = rd(os.path.join(HERE, "kinds.csv"))
    fams = {f["family"]: int(f["slots"]) for f in rd(os.path.join(HERE, "families.csv"))}
    rules = {r["rule"]: int(r["value"]) for r in rd(os.path.join(HERE, "rules.csv"))}
    dss, frs, bad, hrs, drs = [], [], [], [], []
    mdl = ([], [], [], [])
    for cut in rd(os.path.join(HERE, "cuts.csv")):
        if only and cut["cut"] not in only:
            continue
        ds, fr, n, held, dr, model = export(cut, kinds, out, aggs)
        for acc, part in zip(mdl, model):
            acc += part
        hrs += held
        drs += dr
        dss.append(ds)
        frs += fr
        bad += roomy(ds, fr, fams, rules)
        print("%s: %d rows, %d fields, %d holds behind it" % (cut["cut"], n, len(fr), ds["holds"]))
    sfx = "" if name == "datasets" else "-" + name
    wr(os.path.join(out, "rows", "datasets%s.csv" % sfx), ["id", "title", "blurb", "grain", "licence", "credit", "source_url",
                                                   "best_for", "file", "kind", "holds"], dss)
    wr(os.path.join(out, "rows", "fields%s.csv" % sfx), ["dataset", "field", "kind", "label", "unit", "about",
                                                          "source_field", "synthetic", "agg"], frs)
    wr(os.path.join(out, "rows", "holds%s.csv" % sfx), ["dataset", "table", "key", "field", "source_field", "value", "code", "reason"], hrs)
    wr(os.path.join(out, "rows", "drill%s.csv" % sfx), ["dataset", "hierarchy", "from_field", "to_field"], drs)
    for nm, cols, part in zip(("terms", "notes", "edges", "measures"),
                              (["dataset", "field", "name", "role", "entity", "grain", "additivity", "datatype", "unit", "origin", "approval", "meaning", "came_from"],
                               ["dataset", "target", "value", "kind", "text", "came_from"],
                               ["dataset", "from_table", "from_field", "to_table", "to_field", "cardinality", "meaning", "columns_from_to_table"],
                               ["dataset", "name", "label", "table", "expr", "per", "scale", "unit", "meaning", "in_this_cut"]), mdl):
        wr(os.path.join(out, "rows", "%s%s.csv" % (nm, sfx)), cols, part)
    if bad:
        raise SystemExit("too little room to explore (rules.csv):\n  " + "\n  ".join(bad))


def roomy(ds, fr, fams, rules):
    """Will 12-16: a chart with exactly the fields it needs leaves people nothing to play with."""
    own = [f for f in fr if f["field"] != "rows"]
    need = max(fams[b] for b in ds["best_for"].split("|"))
    dims = sum(1 for f in own if f["kind"] != "measure")
    meas = len(own) - dims
    out = []
    if len(own) - need < rules["spare_fields"]:
        out.append("%s: %d spare fields beyond its widest view (%d slots), needs %d" % (ds["id"], len(own) - need, need, rules["spare_fields"]))
    if dims < rules["min_dims"]:
        out.append("%s: %d dimensions, needs %d" % (ds["id"], dims, rules["min_dims"]))
    if meas < rules["min_measures"]:
        out.append("%s: %d measures, needs %d" % (ds["id"], meas, rules["min_measures"]))
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
