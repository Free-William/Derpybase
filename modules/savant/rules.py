# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The plain-rules baseline the savant is measured against (EXPERIMENT).

These are the rules a careful person writes first, in the style of bi-improve's own proposals: declared keys are
believed, a date type is a date, a number that isn't an id is a measure, a name ending in _id / _key / _code / _no is a
key in its own table and a foreign key elsewhere, a column whose name matches another table's key links to it, and
captions come from bi-improve's own `pretty()` (its abbreviation table included). No drill paths: rules don't guess
those. Same output shape as the savant, origin 'rules'.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bi-improve"))
import features as F  # noqa: E402

try:
    import improve       # noqa: E402  bi-improve's caption rule, used as is
    _pretty = improve.pretty
except Exception:        # pragma: no cover - bi-improve missing: fall back to plain title case
    improve = None
    _pretty = None

KEYISH = {"id", "key", "code", "cd", "no", "num", "nbr"}
TECH = {"load", "etl", "batch", "hash", "ingest", "ingested", "loaded", "dw", "md5", "src"}
AVG = {"rate", "pct", "ratio", "avg", "price", "percent", "share", "per"}


def caption(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    p = _pretty(s) if _pretty else None
    if not p:
        p = " ".join(w.capitalize() for w in s.split("_") if w)
    return p[:1].upper() + p[1:].lower() if p else name


def propose(wh):
    ctx = F.warehouse_context(wh)
    out = []

    def P(s, a, v):
        out.append({"subject": s, "attr": a, "value": v, "origin": "rules", "status": "proposed", "note": "rule",
                    "learned_at": ""})

    keys = {}            # last-token-stripped name -> (table, column) for columns that look like a table's own key
    for t in wh["tables"]:
        for c in t["columns"]:
            toks = F.tokens(c["name"])
            ent = ctx["tables"][t["name"]]["entity"]
            if c.get("pk") or (toks and toks[-1] in KEYISH and any(x in ent for x in toks)):
                keys[c["name"].lower()] = (t["name"], c["name"])
    for t in wh["tables"]:
        tn = t["name"]
        ent = ctx["tables"][tn]["entity"]
        links = {}
        for c in t["columns"]:
            cn, toks = c["name"], F.tokens(c["name"])
            if c.get("fk"):
                links[cn] = c["fk"].split(".", 1)
            elif cn.lower() in keys and keys[cn.lower()][0] != tn:
                links[cn] = list(keys[cn.lower()])
        is_fact = bool(links)
        for c in t["columns"]:
            cn, toks = c["name"], F.tokens(c["name"])
            ty = F.type_class(c.get("type"))
            if set(toks) & TECH:
                role = "technical"
            elif cn in links:
                role = "fk"
            elif c.get("pk") or (toks and toks[-1] in KEYISH and any(x in ent for x in toks)):
                role = "key"
            elif toks and toks[-1] in KEYISH:
                role = "fk"
            elif ty in ("date", "ts"):
                role = "date"
            elif ty in ("int", "num"):
                role = "measure"
            else:
                role = "dimension"
            s = "column:%s.%s" % (tn, cn)
            P(s, "role", role)
            if role == "measure":
                P(s, "summarize", "avg" if set(toks) & AVG else "sum")
            P(s, "caption", caption(cn))
            P(s, "hidden", "true" if role in ("fk", "technical") or (role == "key" and is_fact) else "false")
        for cn, (on, ok) in links.items():
            P("relationship:%s.%s->%s.%s" % (tn, cn, on, ok), "active", "true")
    return out


if __name__ == "__main__":
    wh = json.load(open(sys.argv[1]))
    for r in propose(wh):
        print(r)
