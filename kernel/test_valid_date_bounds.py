# SPDX-License-Identifier: Apache-2.0
"""Check admission verdicts for calendar dates used as validity bounds."""
import sys

from test_derpybase_mini import db, fresh, refused, row, snapshot


def main():
    leap_day = "2024-02-29"
    learned_at = "2026-02-01T00:00Z"
    cases = (
        (None, True),
        (leap_day, True),
        ("0001-01-01", True),
        ("9999-12-31", True),
        ("2023-02-29", False),
        ("2024-2-29", False),
        (" " + leap_day, False),
        (leap_day + " ", False),
        ("\t" + leap_day + "\t", False),
    )
    passed = 0
    for bound in ("vf", "vt"):
        for value, should_admit in cases:
            conn = fresh()
            try:
                before = snapshot(conn)
                db.stage(conn, "bounds", [
                    row("r1", "cust:aster", "customer_name", "Aster Bakery"),
                    row("r2", "cust:birch", "status", "OPEN", **{bound: value}),
                ])
                reason = refused(db.admit, conn, "bounds", learned_at)
                if should_admit:
                    ok = reason is None and store_customer_count(conn) == 2
                else:
                    ok = bool(reason and "valid interval" in reason and snapshot(conn) == before)
                passed += ok
                print(f"{'PASS' if ok else 'FAIL'} {bound}={value!r}")
            finally:
                conn.close()
    total = 2 * len(cases)
    print(f"{passed}/{total} boundary checks passed")
    return 0 if passed == total else 1


def store_customer_count(conn):
    return conn.execute("SELECT COUNT(*) FROM current WHERE entity LIKE 'cust:%'").fetchone()[0]


if __name__ == "__main__":
    sys.exit(main())
