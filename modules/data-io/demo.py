#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The whole road, in and out (DRAFT): one run that brings four kinds of source through the gate and sends the store to
seven kinds of target, recording every receipt in OUT/run.json for io.html.

  python demo.py OUT [--pg postgresql://USER@HOST:5432/DB]     (without --pg the warehouse is SQLite)

  in   1  the team's warehouse (Heronwood, T1's demo)          read-only database URL          postgres-psql | sqlite
       2  a pharmacy feed, first delivery                       a dlt pipeline -> landing        dlt + singer-protocol
       3  the provider directory                                a Singer SDK tap, its own process singer-protocol
       4  Airbyte's sample source (products)                    source-faker's recorded output   airbyte-protocol
       5  the pharmacy feed, second delivery (a new code, a correction, a blank)
  out     Parquet, CSV + CSVW, Excel, Singer, SQLite, Postgres (if --pg), dlt -> DuckDB, dlt -> Postgres (if --pg),
          the store as of before delivery 2, and --approved-only refused with its reasons
  hand-off: T1's catalog() reads the Postgres export's column comments back as the owners' meanings

The approvals below are SCRIPTED stand-ins for a person, and say so in mapping.csv ("by demo.py, scripted").
Everything is invented. Needs pyarrow, openpyxl, dlt[duckdb] (and dlt[postgres] with --pg); singer-sdk for the tap.
"""
import argparse
import datetime as dt
import decimal
import os
import shutil
import subprocess
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import bring_in  # noqa: E402
import readers  # noqa: E402
import send_out  # noqa: E402

BY = "demo.py, scripted (stands in for a person)"
T = ["2026-12-01T09:00:00Z", "2026-12-01T09:05:00Z", "2026-12-01T09:10:00Z", "2026-12-01T09:15:00Z", "2026-12-02T09:00:00Z"]
NDC = ["statin", "ssri", "insulin", "ace inhibitor"]


def fills(delivery):
    """An invented pharmacy feed. Delivery 2 corrects RX0003's amount, adds a fill with a class the feed never sent
    before, and repeats RX0007 with its class still blank."""
    import dlt

    @dlt.resource(primary_key="fill_id", name="pharmacy_fill",
                  columns={"fill_id": {"description": "Pharmacy claim (fill) number"},
                           "member_id": {"description": "Member, as the pharmacy benefit manager knows them"},
                           "drug_class": {"description": "Therapeutic class of the drug dispensed"},
                           "fill_date": {"description": "Date dispensed"},
                           "paid_amt": {"description": "Amount the plan paid the pharmacy (USD)"},
                           "days_supply": {"description": "Days of medication dispensed"}})
    def gen():
        ids = range(1, 41) if delivery == 1 else (3, 7, 41)
        for i in ids:
            yield {"fill_id": "RX%04d" % i, "member_id": "M%03d" % (100 + i % 37),
                   "drug_class": None if i == 7 else ("GLP-1 agonist" if i == 41 else NDC[i % 4]),
                   "fill_date": dt.date(2026, 1 + i % 10, 1 + i % 27),
                   "paid_amt": (decimal.Decimal("18.40") if (delivery == 2 and i == 3) else decimal.Decimal("12.25") * (1 + i % 9)),
                   "days_supply": 90 if i % 3 == 0 else 30}
    return gen


def step(run, name, kind, connectors, fn):
    t0 = time.time()
    try:
        out = fn()
        run["steps"].append({"name": name, "kind": kind, "connectors": connectors, "ok": True, "seconds": round(time.time() - t0, 2),
                             "result": out})
    except (ioc.IORefused, ioc.k.Refusal) as e:
        run["steps"].append({"name": name, "kind": kind, "connectors": connectors, "ok": False, "seconds": round(time.time() - t0, 2),
                             "refused": ioc.redact(str(e))})
    print("%-58s %s" % (name, "ok" if run["steps"][-1]["ok"] else "REFUSED: " + run["steps"][-1]["refused"][:90]))
    return run["steps"][-1]


def intake(run, name, source, out, store, learned_at, approvals, connectors, mapping_from=None):
    os.makedirs(out, exist_ok=True)
    mpath = os.path.join(out, "mapping.csv")
    if os.path.exists(mpath):
        os.remove(mpath)
    if mapping_from:      # a known feed: its earlier decisions come along
        shutil.copy(os.path.join(mapping_from, "mapping.csv"), mpath)

    def go():
        _u, streams = readers.open_source(source)
        conn = ioc.open_store(store)
        previous = ioc.read_mapping(mpath)
        rows = bring_in.plan(streams, conn, learned_at, previous=previous)
        ioc.append_mapping(mpath, [r for r in rows if previous.get((r["stream"], r["column"])) != r])
        with open(os.path.join(out, "review.md"), "w", encoding="utf-8") as f:
            f.write(bring_in.review_md(streams, rows, os.path.basename(source)))
        plan = {"declared": sum(r["status"] == "approved" for r in rows), "proposed": sum(r["status"] == "proposed" for r in rows),
                "columns": [{kk: r[kk] for kk in ("stream", "column", "attr", "type", "role", "status", "origin", "note")} for r in rows]}
        for target, changes in approvals:
            bring_in.approve(mpath, target, by=BY, learned_at=learned_at, **changes)
        receipts = bring_in.load(source, mpath, store, learned_at, out_dir=out)
        return {"plan": plan, "load": [{kk: v for kk, v in r.items() if kk != "receipt"} for r in receipts]}
    return step(run, name, "in", connectors, go)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--pg")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    store = os.path.join(out, "store.db")
    run = {"made": "demo.py", "pg": bool(a.pg), "steps": []}
    sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
    import demo_warehouse as dw

    # the team's warehouse (setup, as in T1: a database the team already has)
    if a.pg:
        os.environ.pop("PGOPTIONS", None)
        dw.build_postgres(a.pg + ("&" if "?" in a.pg else "?") + "schema=heronwood", os.path.join(out, "warehouse"))
        wh = a.pg + ("&" if "?" in a.pg else "?") + "schema=heronwood"
        wconn = ["postgres-psql"]
    else:
        wh = dw.build_sqlite(os.path.join(out, "warehouse"))
        wconn = ["sqlite-stdlib"]
    meanings = [  # what a person writes for the columns the warehouse didn't describe (scripted here)
        ("fct_claim.paid_amt", {"meaning": "Amount the payer paid for the claim chain, settled (USD)"}),
        ("fct_claim.allowed_amt", {"meaning": "Allowed amount for the claim chain, settled (USD)"}),
        ("fct_claim.billed_amt", {"meaning": "Amount the provider billed for the claim chain (USD)"}),
        ("fct_claim.claim_status", {"meaning": "Claim chain status after settlement"}),
        ("fct_claim.loaded_at", {"meaning": "When the warehouse loaded the row (ISO timestamp, warehouse clock)"}),
        ("dim_payer.payer_name", {"meaning": "Payer's display name"}),
        ("dim_member.sex", {"meaning": "Member's administrative sex as enrolled"}),
    ]
    intake(run, "1 · the team's warehouse (read-only)", wh, os.path.join(out, "in-1-warehouse"), store, T[0],
           meanings + [("dim_payer", {}), ("dim_provider", {}), ("dim_member", {}), ("dim_month", {}), ("fct_claim", {})], wconn)

    # a pharmacy feed through dlt: dlt extracts and flattens, the landing destination writes Singer files
    import dlt
    import dlt_bridge
    land1 = os.path.join(out, "landing-1")
    dlt.pipeline("pharmacy_feed_1", destination=dlt_bridge.landing(land1), pipelines_dir=os.path.join(out, ".dlt")).run(fills(1)())
    intake(run, "2 · pharmacy feed, delivery 1 (dlt)", land1, os.path.join(out, "in-2-pharmacy"), store, T[1],
           [("pharmacy_fill.drug_class", {"meaning": "Therapeutic class of the drug dispensed", "type": "code",
                                          "allowed": "ace inhibitor|insulin|ssri|statin"}),
            ("pharmacy_fill", {})], ["dlt", "singer-protocol"])

    # the provider directory: a real Singer SDK tap, run as its own process
    tap = os.path.join(out, "provider_directory.singer.jsonl")
    with open(os.path.join(out, "tap-config.json"), "w", encoding="utf-8") as f:
        f.write("{}")
    with open(tap, "wb") as f:
        subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "tap_provider_directory.py"), "--config",
                        os.path.join(out, "tap-config.json")], stdout=f, stderr=subprocess.DEVNULL, check=True)
    intake(run, "3 · provider directory (a Singer SDK tap)", "singer:" + tap, os.path.join(out, "in-3-directory"), store, T[2],
           [("provider_directory.specialty", {"attr": "specialty", "meaning": "Specialty group as billed (NUCC taxonomy group)."}),
            ("provider_directory", {})], ["singer-sdk", "singer-protocol"])

    # Airbyte's sample source: source-faker (ELv2) ran in its own environment; its recorded output is the fixture
    fx = os.path.join(HERE, "fixtures")
    intake(run, "4 · Airbyte source-faker (its own process)",
           "airbyte:%s?catalog=%s" % (os.path.join(fx, "airbyte_source_faker_products.jsonl"), os.path.join(fx, "airbyte_source_faker_catalog.json")),
           os.path.join(out, "in-4-airbyte"), store, T[3], [("products", {})], ["airbyte-source-faker", "airbyte-protocol"])

    # the pharmacy feed again: a correction, a new class, the same blank
    land2 = os.path.join(out, "landing-2")
    dlt.pipeline("pharmacy_feed_2", destination=dlt_bridge.landing(land2), pipelines_dir=os.path.join(out, ".dlt")).run(fills(2)())
    intake(run, "5 · pharmacy feed, delivery 2 (dlt)", land2, os.path.join(out, "in-5-pharmacy"), store, T[4],
           [], ["dlt", "singer-protocol"], mapping_from=os.path.join(out, "in-2-pharmacy"))

    # ---------------------------------------------------------------- out
    def send(name, target, connectors, **kw):
        sub = os.path.join(out, "out", name.split(" ")[0])
        os.makedirs(sub, exist_ok=True)

        def go():
            r = send_out.send(store, target, out=sub, **kw)
            return {"target": r["target"], "shape": r["shape"], "as_of": r["as_of"], "result": r["result"],
                    "files": r["files"], "tables": [{kk: t[kk] for kk in ("table", "rows", "flagged_rows", "read_back_matches")}
                                                    for t in r["tables"]]}
        return step(run, "out · " + name, "out", connectors, go)

    o = os.path.join(out, "out")
    send("parquet (wide + tall)", "parquet:" + os.path.join(o, "parquet"), ["arrow-pyarrow"], shape="both")
    send("csv + CSVW", "csv:" + os.path.join(o, "csv"), ["csv-stdlib", "csvw"])
    send("excel", "xlsx:" + os.path.join(o, "excel", "derpybase.xlsx"), ["xlsx-openpyxl"])
    send("singer (for any Singer target)", "singer:" + os.path.join(o, "derpybase.singer.jsonl"), ["singer-protocol"])
    send("sqlite", "sqlite:///" + os.path.join(o, "derpybase.db"), ["sqlite-stdlib"])
    send("dlt -> duckdb", "dlt:duckdb?file=%s&dataset=derpy_out" % os.path.join(o, "derpybase.duckdb"), ["dlt", "dlt-duckdb"])
    if a.pg:
        pg_out = a.pg + ("&" if "?" in a.pg else "?") + "schema=derpy_out"
        send("postgres (schema derpy_out)", pg_out, ["postgres-psql"])
        creds = urllib.parse.urlsplit(a.pg.split("?")[0])
        if not creds.password and os.environ.get("PGPASSWORD"):   # derpy passes the password in the environment only
            creds = creds._replace(netloc="%s:%s@%s" % (creds.username, urllib.parse.quote(os.environ["PGPASSWORD"], safe=""),
                                                        creds.netloc.rsplit("@", 1)[-1]))
        os.environ["DESTINATION__POSTGRES__CREDENTIALS"] = urllib.parse.urlunsplit(creds)
        send("dlt -> postgres", "dlt:postgres?dataset=derpy_dlt", ["dlt", "dlt-postgres", "psycopg2"])
        send("postgres, someone else's schema", a.pg + ("&" if "?" in a.pg else "?") + "schema=heronwood", ["postgres-psql"])

        def handoff():
            import dbconnect as dbc
            cat = dbc.catalog(dbc.connect(pg_out))
            cols = [(t["name"], c["name"], c["comment"]) for t in cat["tables"] for c in t["columns"]]
            return {"tables": len(cat["tables"]), "columns": len(cols), "with_meaning": sum(1 for x in cols if x[2]),
                    "sample": [{"table": t, "column": c, "meaning": m} for t, c, m in cols if t == "pharmacy_fill"][:6]}
        step(run, "hand-off · T1 reads the meanings back (Tableau next)", "handoff", ["postgres-psql", "tableau-blend"], handoff)
    send("as of before delivery 2", "parquet:" + os.path.join(o, "as-of"), ["arrow-pyarrow"], as_of=T[3])
    send("--approved-only", "csv:" + os.path.join(o, "approved-only"), ["csv-stdlib"], approved_only=True)

    # the store, for the page: wide pharmacy rows and the dictionary
    conn = ioc.open_store(store)
    wide = {t.name: t for t in send_out.wide_tables(conn)}
    run["pharmacy_now"] = [{kk: (str(v) if v is not None else None) for kk, v in r.items()} for r in wide["pharmacy_fill"].rows
                           if r["id"] in ("RX0003", "RX0007", "RX0041", "RX0005")]
    before = {t.name: t for t in send_out.wide_tables(conn, as_of=T[3])}
    run["pharmacy_before"] = [{kk: (str(v) if v is not None else None) for kk, v in r.items()} for r in before["pharmacy_fill"].rows
                              if r["id"] in ("RX0003", "RX0007", "RX0005")]
    run["selma"] = [list(r) for r in conn.execute(
        "SELECT value, source, learned_at, superseded_at FROM store WHERE entity = 'dim_provider:Dr. Selma Corrigan' "
        "AND attr = 'specialty' ORDER BY stmt_id")]
    run["holds"] = [list(r) for r in conn.execute("SELECT entity, attr, value, code, held_at FROM holds WHERE released_at IS NULL ORDER BY hold_id")]
    run["store"] = {"rows": conn.execute("SELECT count(*) FROM store").fetchone()[0],
                    "current": conn.execute("SELECT count(*) FROM current").fetchone()[0],
                    "terms": conn.execute("SELECT count(*) FROM dictionary").fetchone()[0],
                    "kinds": ioc.entity_kinds(conn)}
    run["registry"] = ioc.read_registry()
    ioc.write_json(os.path.join(out, "run.json"), run)
    print("run.json: %d steps, %d ok" % (len(run["steps"]), sum(s["ok"] for s in run["steps"])))
    return run


if __name__ == "__main__":
    main()
