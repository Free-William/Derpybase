#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The demo warehouse for T1 (DRAFT): an invented team's database, as their Tableau would read it.

Studio's Heronwood star (members, payers, providers, settled claims, member months, held chains at CUT-FINAL, from
bi_roundtrip.ir_from_studio) loaded the way a warehouse would hold it: plain names (fct_claim.paid_amt, not "Paid
amount (settled)"), two schemas' worth of habits, foreign keys declared on most links but not fct_claim.provider_name
(warehouses often skip one, so a relationship has to be inferred), two comments the owners wrote (kept, not
overwritten), and three columns DERPYBase has never described
(fct_claim.load_batch, paid_date as a date, loaded_at as a timestamp).

It also writes the semantic layer we already hold for it, as rows: Studio's descriptions, caveats, folders, value
meanings, measures and drill paths, bound to the warehouse's names. Studio's proposed fields stay proposed.

  python demo_warehouse.py sqlite OUT_DIR                 OUT_DIR/heronwood.db + metadata.csv
  python demo_warehouse.py postgres URL OUT_DIR           loads schema 'heronwood' at URL (needs write access: this is
                                                          setup, not the module) + OUT_DIR/warehouse.sql + metadata.csv
Everything is invented. All data is SYNTHETIC in the sense the repository uses: no real people.
"""
import json
import os
import sqlite3
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.join(HERE, "..", ".."), "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import bi_roundtrip as b  # noqa: E402
import bi_demo  # noqa: E402
import blend  # noqa: E402
import dbconnect as dbc  # noqa: E402

SCHEMA = "heronwood"
# Studio table -> (warehouse table, {Studio column: warehouse column}, primary key)
MAP = {
    "Payer": ("dim_payer", {"payer": "payer_code", "payer_name": "payer_name"}, ["payer_code"]),
    "Calendar": ("dim_month", {"month": "month_key", "year": "cal_year", "maturity": "maturity", "date": "month_start"}, ["month_key"]),
    "Plan": ("dim_plan", {"plan": "plan_code"}, ["plan_code"]),
    "Age band": ("dim_age_band", {"age_band": "age_band"}, ["age_band"]),
    "Member": ("dim_member", {"member_key": "member_id", "sex": "sex"}, ["member_id"]),
    "Provider": ("dim_provider", {"provider": "provider_name", "specialty": "specialty"}, ["provider_name"]),
    "Member month": ("fct_member_month", {"member_key": "member_id", "payer": "payer_code", "month": "month_key", "plan": "plan_code",
                                          "age_band": "age_band", "dual": "dual_status", "mm_any_v": "mm_any", "mm_mid_v": "mm_mid",
                                          "member_days_v": "member_days"}, ["member_id", "payer_code", "month_key"]),
    "Claim": ("fct_claim", {"chain": "chain_id", "member_key": "member_id", "payer": "payer_code", "provider": "provider_name",
                            "svc_month": "svc_month", "paid_month": "paid_month", "bill_kind": "bill_kind", "status": "claim_status",
                            "rule": "settle_rule", "dx": "dx_code", "plan_on_svc": "plan_on_svc", "age_band_on_svc": "age_band_on_svc",
                            "paid_v": "paid_amt", "allowed_v": "allowed_amt", "billed_v": "billed_amt", "counts_v": "claim_count"}, ["chain_id"]),
    "Held chain": ("held_chain", {"chain": "chain_id", "payer": "payer_code", "svc_month": "svc_month", "provider": "provider_name",
                                  "hold": "hold_code", "held_v": "held_amt"}, ["chain_id"]),
}
# declared foreign keys (fct_claim.provider_name -> dim_provider is deliberately not declared)
FKS = [("fct_member_month", "member_id", "dim_member", "member_id"), ("fct_member_month", "payer_code", "dim_payer", "payer_code"),
       ("fct_member_month", "month_key", "dim_month", "month_key"), ("fct_claim", "member_id", "dim_member", "member_id"),
       ("fct_claim", "payer_code", "dim_payer", "payer_code"), ("fct_claim", "svc_month", "dim_month", "month_key")]
COMMENTS = [("fct_claim", None, "Settled claim chains, one row each; loaded nightly from the claims mart."),
            ("dim_provider", "specialty", "Specialty group as billed (NUCC taxonomy group).")]
# columns nobody has described yet: a batch label, a real date and a real timestamp (so a .tds carries both types)
EXTRA_TABLE = "fct_claim"
EXTRA = [("load_batch", "text"), ("paid_date", "date"), ("loaded_at", "timestamp")]


def _extra_values(r):
    h = sum(map(ord, r["chain_id"]))
    day = 1 + h % 28
    return ["'B-2025-07-0%d'" % (1 + h % 3), "'%s-%02d'" % (r["paid_month"], day),
            "'2025-07-0%d %02d:%02d:00'" % (1 + h % 3, h % 24, h % 60)]
PG_TYPES = type_map("interchange.to.postgres.demo")


def studio_ir():
    return b.ir_from_studio(bi_demo.studio_model())


def warehouse_ir(ir=None):
    """Studio's model renamed to the warehouse's tables and columns (formulas, relationships and drill paths too)."""
    ir = json.loads(json.dumps(ir or studio_ir(), default=str))
    tmap = {k: v[0] for k, v in MAP.items()}
    for t in ir["tables"]:
        wt, cmap, _pk = MAP[t["name"]]
        t["caption"] = t["name"]
        if t.get("date_key"):
            t["date_key"] = cmap[t["date_key"]]
        for c in t["columns"]:
            c["name"] = c["source_column"] = cmap[c["name"]]
        for r in t.get("rows") or []:
            for k in list(r):
                r[cmap[k]] = r.pop(k)
        for h in t.get("hierarchies", []):
            h["levels"] = [cmap[l] for l in h["levels"]]
        for m in t.get("measures", []):
            f = m["formula"]
            for st, (wt2, cm2, _p) in MAP.items():
                for sc, wc in cm2.items():
                    f = f.replace("%s.%s)" % (st, sc), "%s.%s)" % (wt2, wc))
                f = f.replace("count_rows(%s)" % st, "count_rows(%s)" % wt2)
            m["formula"] = f
    for r in ir["relationships"]:
        r["from_column"] = MAP[r["from_table"]][1][r["from_column"]]
        r["to_column"] = MAP[r["to_table"]][1][r["to_column"]]
        r["from_table"], r["to_table"] = tmap[r["from_table"]], tmap[r["to_table"]]
    for t in ir["tables"]:
        t["name"] = tmap[t["name"]]
    return ir


def _sql_value(v, datatype):
    if v is None:
        return "NULL"
    if datatype in ("int64", "decimal", "double"):
        return repr(v) if not isinstance(v, str) else v
    return "'%s'" % str(v).replace("'", "''")


def warehouse_sql(wir, dialect="postgres"):
    """CREATE, COMMENT and INSERT statements for the warehouse. Postgres puts it in schema heronwood."""
    pre = SCHEMA + "." if dialect == "postgres" else ""
    out = ["DROP SCHEMA IF EXISTS %s CASCADE;" % SCHEMA, "CREATE SCHEMA %s;" % SCHEMA] if dialect == "postgres" else []
    order = ["dim_payer", "dim_month", "dim_member", "dim_provider", "dim_plan", "dim_age_band", "fct_member_month", "fct_claim", "held_chain"]
    by = {t["name"]: t for t in wir["tables"]}
    for tn in order:
        t = by[tn]
        pk = next(v[2] for v in MAP.values() if v[0] == tn)
        cols = ["  %s %s" % (c["name"], PG_TYPES[c["datatype"]]) for c in t["columns"]]
        if tn == EXTRA_TABLE:
            cols += ["  %s %s" % e for e in EXTRA]
        cols.append("  PRIMARY KEY (%s)" % ", ".join(pk))
        for ft, fc, tt, tc in FKS:
            if ft == tn:
                cols.append("  FOREIGN KEY (%s) REFERENCES %s%s (%s)" % (fc, pre, tt, tc))
        out.append("CREATE TABLE %s%s (\n%s\n);" % (pre, tn, ",\n".join(cols)))
        names = [c["name"] for c in t["columns"]] + ([e[0] for e in EXTRA] if tn == EXTRA_TABLE else [])
        vals = []
        for r in t.get("rows") or []:
            v = [_sql_value(r.get(c["name"]), c["datatype"]) for c in t["columns"]]
            if tn == EXTRA_TABLE:
                v += _extra_values(r)
            vals.append("(%s)" % ", ".join(v))
        for i in range(0, len(vals), 500):
            out.append("INSERT INTO %s%s (%s) VALUES\n%s;" % (pre, tn, ", ".join(names), ",\n".join(vals[i:i + 500])))
    if dialect == "postgres":
        for tn, cn, text in COMMENTS:
            target = "TABLE %s%s" % (pre, tn) if cn is None else "COLUMN %s%s.%s" % (pre, tn, cn)
            out.append("COMMENT ON %s IS '%s';" % (target, text.replace("'", "''")))
    else:
        out.append("CREATE TABLE _derpy_comments (tbl text, col text, \"comment\" text);")
        for tn, cn, text in COMMENTS:
            out.append("INSERT INTO _derpy_comments VALUES ('%s', %s, '%s');" % (tn, "NULL" if cn is None else "'%s'" % cn, text.replace("'", "''")))
    return "\n\n".join(out) + "\n"


def semantic_rows(cat, wir=None, learned_at="2026-12-02T00:00:00Z"):
    """The metadata a team using DERPYBase over this warehouse would hold: the catalog's facts, then Studio's layer."""
    wir = wir or warehouse_ir()
    return blend.facts_rows(cat, learned_at) + blend.ir_rows(wir, "studio", learned_at)


def build_sqlite(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "heronwood.db")
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(warehouse_sql(warehouse_ir(), "sqlite"))
    con.commit()
    con.close()
    url = "sqlite:///" + path
    cat = dbc.catalog(dbc.connect(url))
    blend.write_rows(semantic_rows(cat), os.path.join(out_dir, "metadata.csv"))
    return url


def build_postgres(url, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sql = warehouse_sql(warehouse_ir(), "postgres")
    open(os.path.join(out_dir, "warehouse.sql"), "w").write(sql)
    p = subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", url.split("?")[0], "-f", os.path.join(out_dir, "warehouse.sql")],
                       capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr)
    full = url if "schema=" in url else url + ("&" if "?" in url else "?") + "schema=" + SCHEMA
    cat = dbc.catalog(dbc.connect(full))
    blend.write_rows(semantic_rows(cat), os.path.join(out_dir, "metadata.csv"))
    return full


if __name__ == "__main__":
    if sys.argv[1] == "sqlite":
        print(build_sqlite(sys.argv[2]))
    else:
        print(dbc.safe_url(build_postgres(sys.argv[2], sys.argv[3])))
