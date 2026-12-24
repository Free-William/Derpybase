#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Team DERPY (Antigravity / Gemini on DERPY), 2026-12-18.
"""Tests for B34 Derpish side-by-side code comparison (code_compare.py + views/code_compare*)."""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import code_compare as cc  # noqa: E402

RESULTS = []


def ok(cond, msg):
    RESULTS.append((bool(cond), msg))
    print("%s %s" % ("ok  " if cond else "FAIL", msg))


def run_tests():
    # 1. Fresh build parity check
    errs = cc.check_all()
    ok(not errs, "all generated CSVs and code_compare.html match fresh build (%s)" % (errs or "clean"))

    # 2. Pack coverage check
    progs = list(csv.DictReader(open(os.path.join(cc.VIEWS_DIR, "code_compare_programs.csv"), encoding="utf-8")))
    packs_seen = {r["pack"] for r in progs}
    expected_packs = set(cc.all_pack_names()) | {"core", "core-probe"}
    ok(packs_seen == expected_packs, "covers core + all 7 packs + core-probe (%d packs)" % len(packs_seen))
    ok(len(progs) >= 50, "compares a wide spread of programs (%d >= 50)" % len(progs))
    ok(all(r["determinism_ok"] == "yes" for r in progs), "100%% of compiled Python and SQL outputs are deterministic")

    # 3. Line-level alignment + fan-out evidence
    lines = list(csv.DictReader(open(os.path.join(cc.VIEWS_DIR, "code_compare_lines.csv"), encoding="utf-8")))
    fanout = [r for r in lines if int(r["sql_inline_count"]) > 1]
    ok(len(lines) >= 150, "line-by-line alignment table populated (%d rows)" % len(lines))
    ok(len(fanout) >= 3, "explicitly tracks SQL diamond fan-out lines inlined 2x+ (%d rows)" % len(fanout))

    # 4. Mismatch ledger witnesses
    mismatches = list(csv.DictReader(open(os.path.join(cc.VIEWS_DIR, "code_compare_mismatches.csv"), encoding="utf-8")))
    codes = {r["mismatch_code"] for r in mismatches}
    expected_codes = {
        "SQL_US_DATE_IGNORED",
        "SQL_IMPOSSIBLE_DATE_ROLLOVER",
        "SQL_PADDED_ISO_DATE_NULL",
        "SQL_TRIM_NON_SPACE_WHITESPACE",
        "SQL_THREE_VALUED_NULL",
        "SQL_HELD_LOST_AS_NULL",
        "PY_HELD_CLASS_IDENTITY",
        "PY_VALUE_MISMATCH",
        "PY_SKIPPED_VALIDATION",
    }
    ok(expected_codes.issubset(codes), "all 9 key mismatch classes logged (%d total mismatches)" % len(mismatches))

    # 5. Bulk Stage-A proof
    bulk = list(csv.DictReader(open(os.path.join(cc.VIEWS_DIR, "code_compare_bulk.csv"), encoding="utf-8")))
    ec_first = next((r for r in bulk if r["dataset"] == "ec_eligibility.csv" and r["program"] == "first covered day"), None)
    bb_2024 = next((r for r in bulk if r["dataset"] == "bb_claims_lines_2024*.csv"), None)
    ok(ec_first is not None and int(ec_first["sql_mismatch"]) == 49, "bulk Stage-A proves East Calder first covered day SQL fails 49/49")
    ok(bb_2024 is not None and int(bb_2024["py_held_class_mismatch"]) >= 1, "bulk Stage-A proves real Bluebonnet 2024 claim line triggers Python Held identity mismatch")

    # 6. Self-contained offline HTML view check
    html_text = open(os.path.join(cc.VIEWS_DIR, "code_compare.html"), encoding="utf-8").read()
    ok(not re.search(r'<script[^>]+src=["\']https?://', html_text, re.I), "HTML view has zero external script dependencies")
    ok(not re.search(r'<link[^>]+href=["\']https?://', html_text, re.I), "HTML view has zero external stylesheet dependencies")
    ok('aria-live="polite"' in html_text and 'prefers-reduced-motion' in html_text, "HTML view includes P51 aria-live and reduced-motion rules")
    ok('id="flow-svg"' in html_text and 'id="sound-btn"' in html_text, "HTML view includes Clause X-Ray SVG flow lines and remembered sound mute toggle")

    # 7. Deliberate-break mutation self-test
    muts = cc.self_test()
    ok(len(muts) == 6 and all(passed for _, passed, _ in muts), "6/6 deliberate compiler template mutations caught")

    bad = sum(1 for passed, _ in RESULTS if not passed)
    print("\n%d checks, %d failed" % (len(RESULTS), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run_tests())
