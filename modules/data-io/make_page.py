#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rebuild io.html from a fresh demo run (DRAFT).

  python make_page.py [--pg postgresql://USER:PASSWORD@HOST:5432/DB] [--out io.html]
Every number on the page comes from that run's run.json. Local paths are replaced with OUT/ before embedding.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import demo  # noqa: E402

EXAMPLES = {
    "permissive": "dlt, Arrow, DuckDB, openpyxl, Singer SDK, Meltano, ADBC, dbt Core",
    "weak-copyleft": "psycopg, psycopg2 (installed by the customer, unmodified)",
    "copyleft": "Sling CLI",
    "source-available": "Airbyte connectors and platform (ELv2), PeerDB",
    "proprietary": "Fivetran, Tableau, Power BI, the dbt binary",
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pg")
    ap.add_argument("--out", default=os.path.join(HERE, "io.html"))
    ap.add_argument("--keep", help="run the demo into this folder instead of a temporary one")
    a = ap.parse_args(argv)
    out = a.keep or tempfile.mkdtemp(prefix="derpy_io_demo_")
    run = demo.main([out] + (["--pg", a.pg] if a.pg else []))
    data = json.loads(json.dumps(run, default=str).replace(os.path.abspath(out) + "/", "OUT/").replace(os.path.abspath(out), "OUT"))
    for r in data["registry"]:
        r["class"] = ioc.license_class(r["license"])
    data["allowed"] = ioc.ALLOWED_USES
    data["examples"] = EXAMPLES
    pagekit.write_data(os.path.join(HERE, "io_page.html"), a.out, data, marker="__DATA__", separators=None)
    print("wrote %s (%d KB)" % (a.out, os.path.getsize(a.out) // 1024))


if __name__ == "__main__":
    main()
