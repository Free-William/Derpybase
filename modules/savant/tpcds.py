# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A blind third-party test (EXPERIMENT): Apache Ossie's own TPC-DS example model (modules/ossie/fixtures/apache,
Apache-2.0), which nobody on the team wrote and the savant was never tuned on.

The model has names, types, primary keys, relationships and metrics but no data, so this rolls a value sample the way
a real TPC-DS load looks: surrogate keys count up, foreign keys hold values from the key they point at (as referential
integrity guarantees), prices are decimals, names are words. Nothing about which column is which is told to the
savant beyond what a database would tell it: no foreign keys are declared (TPC-DS declares none).

Truth, from the model only: the four relationships; each single-column primary key is a key; columns the metrics SUM
are measures summed; a relationship's source column is a foreign key (a date key when it points at date_dim).

  python tpcds.py OUT.json
"""
import json
import os
import random
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.join(HERE, "..", ".."), "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
SRC = os.path.join(HERE, "..", "ossie", "fixtures", "apache", "tpcds_semantic_model.yaml")
TYPES = type_map("osi.to.postgres.tpcds")


def build(seed=5):
    rnd = random.Random(seed)
    d = yaml.safe_load(open(SRC, encoding="utf-8"))
    n = {"store_sales": 400, "date_dim": 365, "customer": 120, "item": 80, "store": 12}
    pk = {ds["name"]: ds["primary_key"][0] for ds in d["datasets"] if len(ds.get("primary_key") or []) == 1}
    ref = {}
    for r in d["relationships"]:
        ref[(r["from"], r["from_columns"][0])] = (r["to"], r["to_columns"][0])
    pools, tables = {}, []
    order = sorted(d["datasets"], key=lambda ds: ds["name"] == "store_sales")
    for ds in order:
        rows, cols = n[ds["name"]], []
        for f in ds["fields"]:
            name, dtyp = f["name"], f.get("datatype")
            if pk.get(ds["name"]) == name:
                start = rnd.randint(1, 2450000) if name == "d_date_sk" else 1
                vals = [str(start + i) for i in range(rows)]
                pools[(ds["name"], name)] = vals
            elif (ds["name"], name) in ref:
                vals = [rnd.choice(pools[ref[(ds["name"], name)]]) for _ in range(rows)]
            else:
                vals = roll(name, dtyp, rows, rnd)
            cols.append({"name": name, "type": TYPES.get(dtyp, TYPES.fallback),
                         "pk": pk.get(ds["name"]) == name, "fk": None, "values": vals[:200]})
        tables.append({"name": ds["name"], "rows": rows, "columns": cols})
    truth = []
    for (t, c), (rt, rc) in ref.items():
        truth.append({"subject": "relationship:%s.%s->%s.%s" % (t, c, rt, rc), "attr": "active", "value": "true"})
        truth.append({"subject": "column:%s.%s" % (t, c), "attr": "role", "value": "date" if rt == "date_dim" else "fk"})
    for t, c in pk.items():
        truth.append({"subject": "column:%s.%s" % (t, c), "attr": "role", "value": "key"})
    summed = set()
    for m in d["metrics"]:
        sql = m["expression"]["sql"]
        for t in tables:
            for c in t["columns"]:
                if "SUM(%s.%s)" % (t["name"], c["name"]) in sql:
                    summed.add((t["name"], c["name"]))
    for t, c in sorted(summed):
        truth.append({"subject": "column:%s.%s" % (t, c), "attr": "role", "value": "measure"})
        truth.append({"subject": "column:%s.%s" % (t, c), "attr": "summarize", "value": "sum"})
    return {"id": "tpcds", "domain": "tpcds", "tables": tables, "truth": truth}


def roll(name, dtyp, rows, rnd):
    if dtyp == "Decimal":
        return ["%.2f" % (rnd.random() * 300) for _ in range(rows)]
    if dtyp == "Integer":
        hi = 30 if "employees" in name else 100 if "quantity" in name else 3000 if "year" not in name else 0
        if "year" in name:
            return [str(rnd.choice([1999, 2000, 2001, 2002])) for _ in range(rows)]
        return [str(rnd.randint(1, hi)) for _ in range(rows)]
    if dtyp == "Date":
        return ["20%02d-%02d-%02d" % (rnd.randint(0, 3), rnd.randint(1, 12), rnd.randint(1, 28)) for _ in range(rows)]
    if name.endswith("_id"):
        return ["AAAAAAAA%08d" % rnd.randint(0, 99999999) for _ in range(rows)]
    if "quarter" in name:
        return ["%d Q%d" % (rnd.choice([1999, 2000, 2001]), rnd.randint(1, 4)) for _ in range(rows)]
    if "moy" in name:
        return [str(rnd.randint(1, 12)) for _ in range(rows)]
    if "email" in name:
        return ["%s@example.com" % "".join(rnd.choice("abcdefgh") for _ in range(6)) for _ in range(rows)]
    if "state" in name:
        return [rnd.choice(["TN", "GA", "AL", "SD"]) for _ in range(rows)]
    return [rnd.choice(["able", "ought", "pri", "bar", "eing", "anti", "cally"]) + " " +
            rnd.choice(["Store", "Brand", "Name", "Plus", "One"]) for _ in range(rows)]


if __name__ == "__main__":
    wh = build()
    json.dump(wh, open(sys.argv[1], "w"))
    print("tpcds: %d tables, %d truth rows" % (len(wh["tables"]), len(wh["truth"])))
