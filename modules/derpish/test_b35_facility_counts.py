# SPDX-License-Identifier: Apache-2.0
"""B35: population-health facility counts with field presence checks.

Folds codex on derpy's three B35 asks (2026-12-30: facility counts, pqi presence, facility keys) into the
population-health pack. A stay that lacks the prevention (pqi) field, a row that lacks the facility or kind field,
and a field that holds something other than text no longer stop the whole report: each is counted or listed
apart, with its reason, and a null value stays distinct from an absent field. Checked against an independent
Python reference on a seeded grid, in the interpreter, load_python and standalone to_python.

Run: python3 modules/derpish/test_b35_facility_counts.py
"""
import itertools
import json
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402

SCOPE = "healthcare/population health"
NEW_PROGRAMS = (
    "has kind field", "is roster row", "is stay row", "has prevention field", "is blank prevention",
    "missing prevention note", "odd prevention note", "facility counts", "facility of", "facility report",
    "has facility field", "has named facility", "is blank facility", "checked facility report",
)
ABSENT = object()
PQI = ["X", "1", None, "", " ", 1, 0, True, False, [], {}, ABSENT]
FACILITY = ["A", "B", " A", None, "", " ", 1, True, [], ABSENT]
KIND = ["stay", "roster", "other", None, ABSENT]


def _row(kind, facility, pqi, extra=None):
    r = {}
    if kind is not ABSENT:
        r["kind"] = kind
    if facility is not ABSENT:
        r["facility"] = facility
    if pqi is not ABSENT:
        r["pqi"] = pqi
    r.update(extra or {})
    return r


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def _blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def ref_counts(rows):
    """Independent reference for one facility's pile."""
    roster = [r for r in rows if r.get("kind", ABSENT) == "roster"]
    stays = [r for r in rows if r.get("kind", ABSENT) == "stay"]
    flagged = blank = 0
    missing, invalid = [], []
    for s in stays:
        if "pqi" not in s:
            missing.append({"stay": s, "reason": "missing pqi"})
        elif _text(s["pqi"]):
            flagged += 1
        elif _blank(s["pqi"]):
            blank += 1
        else:
            invalid.append({"stay": s, "reason": "pqi is not text"})
    return {"stays": len(stays), "flagged": flagged, "blank": blank, "held": len(missing) + len(invalid),
            "roster": len(roster), "unknown": len(rows) - len(roster) - len(stays),
            "missing": missing, "invalid": invalid}


def ref_checked(rows):
    named, blank, invalid, missing = {}, [], [], []
    for r in rows:
        if "facility" not in r:
            missing.append(r)
        elif _text(r["facility"]):
            named.setdefault(r["facility"], []).append(r)
        elif _blank(r["facility"]):
            blank.append(r)
        else:
            invalid.append(r)
    return {"counts": {k: ref_counts(v) for k, v in named.items()}, "blank": blank, "invalid": invalid,
            "missing": missing}


def _enc(v):
    return json.dumps(dl._jsonable(v), sort_keys=True, separators=(",", ":"))


class FacilityCountsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["population-health"])
        cls.engines = {}
        for prog in ("facility counts", "checked facility report"):
            ns = {}
            exec(compile(cp.to_python(cls.T, prog, SCOPE, data="sandbox"), "<derpish:%s>" % prog, "exec"), ns, ns)
            cls.engines[prog] = {
                "interpreted": (lambda p: lambda rows: dl.run(cls.T, p, SCOPE, {"rows": rows}, data="sandbox"))(prog),
                "loaded": cp.load_python(cls.T, prog, SCOPE, data="sandbox"),
                "standalone": ns[cp.ident(prog)],
            }

    def _agree(self, prog, rows, want):
        for name, run in self.engines[prog].items():
            got = run([dict(r) for r in rows])
            self.assertEqual(_enc(got), _enc(want), "%s %s on %r" % (prog, name, rows))

    def test_pack_checks_round_trip_and_r8_gate(self):
        bad = [(cid, msg) for cid, ok, msg in dl.check(self.T) if not ok]
        self.assertEqual(bad, [], "dl.check(population-health) failed: %s" % bad)
        for name in NEW_PROGRAMS:
            row = self.T.programs[(name, SCOPE)]
            self.assertEqual((row["approval"], row["origin"], row["approved_by"]), ("proposed", "inferred", ""), name)
            self.assertEqual(dl.round_trip(self.T, name, SCOPE), [], name)
        for state in ("approved", "unstated"):
            got = dl.run(self.T, "checked facility report", SCOPE, {"rows": []}, data=state)
            self.assertIsInstance(got, dl.Held, "proposed program must hold on data=%r" % state)
        self.assertEqual(_enc(dl.run(self.T, "checked facility report", SCOPE, {"rows": []}, data="proposed")),
                         _enc({"counts": {}, "blank": [], "invalid": [], "missing": []}))

    def test_settings_are_rows(self):
        for key, value in (("facility field", "facility"), ("kind field", "kind"), ("roster kind", "roster"),
                           ("stay kind", "stay"), ("prevention field", "pqi")):
            self.assertEqual(self.T.context[(SCOPE, key)]["value"], value, key)

    def test_missing_pqi_no_longer_stops_valid_peers(self):
        # codex's 36/36 probe: an absent pqi on A stopped B's valid count too.
        rows = [_row("roster", "A", ABSENT), _row("stay", "B", "Y"),
                _row("stay", "A", ABSENT, {"id": 7, "reason": "source"}), _row("stay", "A", None)]
        want = ref_checked(rows)
        self.assertEqual(want["counts"]["B"]["flagged"], 1)
        self.assertEqual(want["counts"]["A"]["missing"],
                         [{"stay": {"kind": "stay", "facility": "A", "id": 7, "reason": "source"},
                           "reason": "missing pqi"}])
        self.assertEqual((want["counts"]["A"]["blank"], want["counts"]["A"]["held"]), (1, 1))
        self._agree("checked facility report", rows, want)

    def test_null_is_not_absent(self):
        rows = [_row("stay", None, None), _row("stay", ABSENT, "Z"), _row("stay", "A", ABSENT), _row("stay", "A", None)]
        got = dl.run(self.T, "checked facility report", SCOPE, {"rows": rows}, data="sandbox")
        self.assertEqual(got["blank"], [rows[0]])
        self.assertEqual(got["missing"], [rows[1]])
        self.assertEqual(got["counts"]["A"]["blank"], 1)
        self.assertEqual([m["stay"] for m in got["counts"]["A"]["missing"]], [rows[2]])

    def test_roster_only_and_unknown_kinds(self):
        rows = [_row("roster", "A", ABSENT), _row("roster", "A", ABSENT), _row("other", "A", "X"),
                _row(ABSENT, "A", "X"), _row(None, "A", "X")]
        want = ref_checked(rows)
        self.assertEqual((want["counts"]["A"]["roster"], want["counts"]["A"]["unknown"],
                          want["counts"]["A"]["stays"]), (2, 3, 0))
        self._agree("checked facility report", rows, want)

    def test_balanced_roster_trap_every_order(self):
        # codex on beast's balanced fixture (Discussions/2026-12-30-b35-facility-roster-codex-beast.*): A is listed
        # twice, B never, one stay each. Both aggregate checks pass, so only per-facility pairs catch it.
        base = [_row("roster", "A", ABSENT), _row("roster", "A", ABSENT),
                _row("stay", "A", "X"), _row("stay", "B", "X")]
        roster_rows = sum(1 for r in base if r["kind"] == "roster")
        sites = {r["facility"] for r in base}
        joined = sum(1 for s in base if s["kind"] == "stay" for r in base
                     if r["kind"] == "roster" and r["facility"] == s["facility"])
        self.assertEqual((roster_rows, len(sites), joined), (2, 2, 2), "the trap: both totals look right")
        orders = sorted({tuple(_enc(base[i]) for i in p): p for p in itertools.permutations(range(4))}.values())
        self.assertEqual(len(orders), 12)
        for p in orders:
            rows = [base[i] for i in p]
            want = ref_checked(rows)
            pairs = {k: (v["roster"], v["stays"]) for k, v in want["counts"].items()}
            self.assertEqual(pairs, {"A": (2, 1), "B": (0, 1)}, p)
            for name, run in self.engines["checked facility report"].items():
                got = run([dict(r) for r in rows])
                self.assertEqual({k: (v["roster"], v["stays"]) for k, v in got["counts"].items()},
                                 {"A": (2, 1), "B": (0, 1)}, "%s %r" % (name, p))
            self._agree("checked facility report", rows, want)

    def test_every_single_row(self):
        n = 0
        for kind, facility, pqi in itertools.product(KIND, FACILITY, PQI):
            rows = [_row(kind, facility, pqi)]
            self._agree("checked facility report", rows, ref_checked(rows))
            if facility is ABSENT or _text(facility):
                self._agree("facility counts", rows, ref_counts(rows))
            n += 1
        self.assertEqual(n, len(KIND) * len(FACILITY) * len(PQI))

    def test_seeded_batches_both_orders(self):
        rng = random.Random(35)
        for _ in range(150):
            rows = [_row(rng.choice(KIND), rng.choice(FACILITY), rng.choice(PQI), {"n": i})
                    for i in range(rng.randint(0, 9))]
            for order in (rows, rows[::-1]):
                self._agree("checked facility report", order, ref_checked(order))

    def test_empty(self):
        self._agree("facility counts", [], ref_counts([]))
        self._agree("checked facility report", [], ref_checked([]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
