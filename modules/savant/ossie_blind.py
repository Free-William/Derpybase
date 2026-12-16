# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blind relationship test on four of Apache Ossie's example models (EXPERIMENT; models in
modules/ossie/fixtures/apache, Apache-2.0). Three of them declare no relationships at all, which is the savant's whole
point: say which columns join, from names and values, when nobody wrote it down.

The answers (blind_truth.csv) were written and committed before the savant ever ran on these models. The models carry
no data, so a value sample is rolled per column: keys get their own values, a labelled foreign key holds values from
the key it points at (as referential integrity guarantees), everything else is rolled from its name and type. Only
relationships are scored. A self-join (EMPLOYEE.MANAGER_ID) is a known gap of v0 and stays in the count.

  python ossie_blind.py OUT_DIR [DECOYS]   one OUT_DIR/<model>.json per model; DECOYS (e.g. 0.35) is the share of
                                           plain columns that share values with a key without being a foreign key
"""
import csv
import json
import os
import random
import string
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.join(HERE, "..", ".."), "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
FIX = os.path.join(HERE, "..", "ossie", "fixtures", "apache")
FILES = {"flights": "flights.semantic_model.yaml", "people": "people.semantic_model.yaml",
         "sap": "sap_business_partner.semantic_model.yaml", "renamed": "renamed_fields.yaml"}
TYPES = type_map("osi.to.postgres.faa")
# keys a database would know as unique even where the model names no primary key (FAA tables: code, id, tail_nr)
KEYS = {("CARRIER", "code"), ("AIRPORT", "code"), ("ROUTE", "id"), ("AIRCRAFT", "tail_nr"), ("FLIGHT", "id"),
        ("AIRCRAFT", "serial_nr")}


def code(rnd, n):
    return "".join(rnd.choice(string.ascii_uppercase) for _ in range(n))


def key_values(table, col, n, rnd):
    c = col.lower()
    if c == "code" and table == "CARRIER":
        return sorted({code(rnd, 2) for _ in range(n * 3)})[:n]
    if c == "code":
        return sorted({code(rnd, 3) for _ in range(n * 3)})[:n]
    if c == "tail_nr":
        return ["N%03d%s" % (i + 100, code(rnd, 2)) for i in range(n)]
    if "number" in c or c in ("customer", "bp_number"):
        return ["%010d" % (1000000 + i * 7) for i in range(n)]
    if c.endswith("_id") or c == "id" or c == "serial_nr":
        return [str(i + 1) for i in range(n)] if c in ("id", "serial_nr") else ["E%05d" % (i + 11) for i in range(n)]
    if c.endswith("code"):
        return ["D%02d" % (i + 1) for i in range(n)]
    return ["K%d" % i for i in range(n)]


def roll(name, dtype, n, rnd):
    c = name.lower()
    if dtype == "Boolean" or c in ("cancelled", "diverted", "regrettable"):
        return [rnd.choice(["true", "false"]) for _ in range(n)]
    if dtype == "Date" or c in ("date", "opened") or "date" in c:
        return ["20%02d-%02d-%02d" % (rnd.randint(0, 5), rnd.randint(1, 12), rnd.randint(1, 28)) for _ in range(n)]
    if c in ("departure", "arrival", "scheduled_departure", "scheduled_arrival", "wheels_on", "wheels_off"):
        return ["2004-%02d-%02d %02d:%02d:00" % (rnd.randint(1, 12), rnd.randint(1, 28), rnd.randint(0, 23),
                                                 rnd.randint(0, 59)) for _ in range(n)]
    if c in ("latitude", "longitude"):
        return ["%.4f" % (rnd.random() * 90) for _ in range(n)]
    if dtype == "Decimal" or c in ("total_amount", "total_usd"):
        return ["%.2f" % (rnd.random() * 500) for _ in range(n)]
    if dtype == "Integer" or c in ("dep_delay", "arr_delay", "air_time", "distance", "duration", "length",
                                   "nr_seats", "capacity", "year", "scheduled_duration", "nr", "dist_grp"):
        return [str(rnd.randint(0, 900)) for _ in range(n)]
    if "status" in c or "category" in c or c in ("shape", "segment", "country", "division", "sales_org",
                                                 "distr_channel", "delivery_block", "cancel_code", "state_code",
                                                 "manufacturer", "model", "designator"):
        return [rnd.choice(["A", "B", "C", "D"]) + rnd.choice(["", "1", "2"]) for _ in range(n)]
    return ["%s %s" % (rnd.choice(["North", "Lake", "Pine", "Gold", "Iron"]), rnd.choice(["Field", "Air", "Co"]))
            for _ in range(n)]


def decoy(vals, pools, rnd):
    """A column that is not a foreign key but shares values with a key, as real data often does (codes, years,
    small integers, ids reused as labels). Its values come from a key pool of the same kind, wholly or in part, so
    value containment alone can't tell it from a real relationship (cold audit, 2026-12-13)."""
    num = all(v.lstrip("-").isdigit() for v in vals[:20] if v)
    same = [p for p in pools.values() if all(v.lstrip("-").isdigit() for v in p[:20] if v) == num]
    if not same:
        return vals
    pool = rnd.choice(same)
    share = rnd.choice([1.0, 1.0, 0.7])
    return [rnd.choice(pool) if rnd.random() < share else v for v in vals]


def build(model, rnd, decoys=0.0):
    d = yaml.safe_load(open(os.path.join(FIX, FILES[model]), encoding="utf-8"))
    labels = [r for r in csv.DictReader(open(os.path.join(HERE, "blind_truth.csv"), encoding="utf-8"))
              if r["model"] == model]
    ref = {(r["from_table"], r["from_column"]): (r["to_table"], r["to_column"]) for r in labels}
    pk = {}
    for ds in d["datasets"]:
        for c in ds.get("primary_key") or []:
            pk[(ds["name"], c)] = len(ds["primary_key"]) == 1
    sizes = {ds["name"]: rnd.randint(20, 60) for ds in d["datasets"]}
    pools, tables = {}, {}
    # keys first, so foreign keys can draw from them
    for ds in d["datasets"]:
        for f in ds["fields"]:
            k = (ds["name"], f["name"])
            if (pk.get(k) or k in KEYS) and k not in ref:
                pools[k] = key_values(ds["name"], f["name"], sizes[ds["name"]], rnd)
    for ds in d["datasets"]:
        n = sizes[ds["name"]] if not any(x[0] == ds["name"] for x in ref) else rnd.randint(150, 300)
        cols = []
        for f in ds["fields"]:
            k = (ds["name"], f["name"])
            if k in pools:
                vals = pools[k] if len(pools[k]) >= n else pools[k]
            elif k in ref and ref[k] in pools:
                vals = [rnd.choice(pools[ref[k]]) for _ in range(n)]
            elif k in ref:   # points at a key that is itself rolled later (self-join): draw from its pool when known
                vals = None
            else:
                vals = roll(f["name"], f.get("datatype"), n, rnd)
            cols.append({"name": f["name"], "type": TYPES.get(f.get("datatype"), TYPES.fallback),
                         "pk": bool(pk.get(k)), "fk": None, "values": vals})
        tables[ds["name"]] = {"name": ds["name"], "rows": n, "columns": cols}
    for t in tables.values():
        for c in t["columns"]:
            if c["values"] is None:
                rt, rc = ref[(t["name"], c["name"])]
                src = next(x for x in tables[rt]["columns"] if x["name"] == rc)["values"]
                c["values"] = [rnd.choice(src) for _ in range(t["rows"])]
            c["values"] = c["values"][:200]
    if decoys:
        for t in tables.values():
            for c in t["columns"]:
                k = (t["name"], c["name"])
                if not c["pk"] and k not in pools and k not in ref and rnd.random() < decoys:
                    c["values"] = decoy(c["values"], pools, rnd)
                    c["decoy"] = True
    truth = [{"subject": "relationship:%s.%s->%s.%s" % (a + b), "attr": "active", "value": "true"}
             for a, b in ref.items()]
    return {"id": model, "domain": "ossie-" + model, "tables": list(tables.values()), "truth": truth}


if __name__ == "__main__":
    out = sys.argv[1]
    dec = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0   # v1 ran with none; v2 plants decoys in this share of plain columns
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(11)
    for m in FILES:
        json.dump(build(m, rnd, dec), open(os.path.join(out, m + ".json"), "w"))
        print(m)
