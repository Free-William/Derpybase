#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The rows a Tableau worksheet or a Power BI visual would hand the plugin, computed by the demo warehouse itself.

Paid by payer and service month, with the result state P1 and T1 write beside each measure ('<measure> state':
partial, no eligible result, confirmed zero, confirmed) and the held count. One row per payer and month in the
calendar, so a month with no claims arrives as "no eligible result" with a blank value, the way the state measure
reports it. Everything is invented (the demo warehouse).

  python make_fixture.py [OUT.json]      default: rows.json beside this file
"""
import json
import os
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bi-blend"))
import demo_warehouse as dw  # noqa: E402

SQL = """
SELECT p.payer_code AS payer, m.month_key AS month,
       (SELECT SUM(c.paid_amt) FROM fct_claim c WHERE c.payer_code = p.payer_code AND c.svc_month = m.month_key) AS paid,
       (SELECT COUNT(*) FROM fct_claim c WHERE c.payer_code = p.payer_code AND c.svc_month = m.month_key) AS n,
       (SELECT COUNT(*) FROM held_chain h WHERE h.payer_code = p.payer_code AND h.svc_month = m.month_key) AS held
FROM dim_payer p CROSS JOIN dim_month m
ORDER BY p.payer_code, m.month_key
"""


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("state()", "code/fork/modules/bi-plugin/fixtures/make_fixture")
def state(n, paid, held):
    if held:
        return "partial"
    if not n:
        return "no eligible result"
    return "confirmed zero" if round(paid or 0, 2) == 0 else "confirmed"


def build():
    tmp = tempfile.mkdtemp(prefix="plugin-fixture-")
    url = dw.build_sqlite(os.path.join(tmp, "w"))
    con = sqlite3.connect(url[len("sqlite:///"):])
    con.row_factory = sqlite3.Row
    rows = []
    for r in con.execute(SQL):
        rows.append({"Payer": r["payer"], "Service month": r["month"],
                     "Paid amount (settled)": None if not r["n"] else round(r["paid"] or 0, 2),
                     "Paid amount (settled) state": state(r["n"], r["paid"], r["held"]),
                     "Paid amount (settled) held": r["held"]})
    con.close()
    return {"note": "Computed by the demo warehouse (SQLite) with plain SQL; invented data.", "rows": rows}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "rows.json")
    with open(out, "w") as f:
        json.dump(build(), f, indent=1)
    print(out)
