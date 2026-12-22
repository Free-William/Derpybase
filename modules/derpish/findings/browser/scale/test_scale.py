# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Scale 1 in memory: every strategy gives the asof answer for every question it answers, refusals say why,
and the busters show up where busters.csv says they do. Run: python test_scale.py"""
import os
import sys
from decimal import Decimal

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import layer  # noqa: E402


def norm(rows):
    return sorted(tuple(round(float(v), 4) if isinstance(v, (float, Decimal)) else v for v in r) for r in rows)


def main():
    con = duckdb.connect()
    gen.build(con, 1)
    L = layer.Layer()
    con.execute(layer.SNAP)
    con.execute(layer.FOLD)
    for st in L.roll_sql():
        con.execute(st)
    bad, checked, refused = [], 0, 0
    for q in L.questions:
        want = norm(con.execute(L.sql(q, "asof")).fetchall())
        assert want, q
        for how in ("snapshot", "folded", "rolled", "best"):
            try:
                got = norm(con.execute(L.sql(q, how)).fetchall())
            except layer.Refused as e:
                assert str(e), q
                refused += 1
                continue
            checked += 1
            if got != want:
                bad.append((q, how))
    assert not bad, bad
    # the ledger can't be split by county: refused with a reason, never faked
    try:
        L.piece("ledger claims", ["county"], "asof", "x")
        raise AssertionError("ledger by county should be refused")
    except layer.Refused as e:
        assert "no robot key" in str(e)
    # B04 and B07 show as held / not approved yet; B30 checks with no claim show as held: no robot
    q6 = con.execute(L.sql("Q6 cash out vs incurred by county", "best")).fetchall()
    counties = {r[1] for r in q6}
    assert {"held", "not approved yet", "held: no robot"} <= counties, counties
    # every question's best strategy is one that answers it
    for q in L.questions:
        assert L.best(q) in ("rolled", "folded")
    print("ok: %d strategy answers match asof, %d refusals with reasons" % (checked, refused))


if __name__ == "__main__":
    main()
