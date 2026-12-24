# SPDX-License-Identifier: Apache-2.0
"""Care given outside the hospital is never dated strictly inside an inpatient stay (reality check R05), never twice
on one day from one doctor, and a Medicaid crossover follows its Medicare claim (R03)."""
import datetime
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim
sys.path.pop(0)

D = datetime.date


class OutsideVisitsInStays(unittest.TestCase):
    def world(self):
        w = sim.World()
        w.rx, w.adt, w.mds = [], [], []
        w.stays = [
            {"mid": "GW1", "kind": "IP", "from": D(2024, 3, 1), "thru": D(2024, 3, 5)},
            {"mid": "GW1", "kind": "IRF", "from": D(2024, 3, 5), "thru": D(2024, 3, 12), "cid": ""},   # transfer
            {"mid": "GW1", "kind": "SNF", "from": D(2024, 3, 12), "thru": D(2024, 3, 30), "cid": ""},
        ]
        for x in w.stays:
            x.setdefault("cid", "")
        w.claims = [{"cid": "C%d" % i, "mid": mid, "svc": svc, "from": day, "thru": day, "dx": []}
                    for i, (mid, svc, day) in enumerate([
                        ("GW1", "OFFICE", D(2024, 3, 1)),     # admit day: allowed
                        ("GW1", "OFFICE", D(2024, 3, 3)),     # inside the acute stay: dropped
                        ("GW1", "TELE2", D(2024, 3, 5)),      # transfer day, inside the merged stay: dropped
                        ("GW1", "FLU", D(2024, 3, 8)),        # inside rehab: dropped
                        ("GW1", "HOSPDAY", D(2024, 3, 3)),    # hospital care: kept
                        ("GW1", "OFFICE", D(2024, 3, 12)),    # discharge day of the merged stay: allowed
                        ("GW1", "OFFICE", D(2024, 3, 20)),    # during a SNF stay: kept (residents see doctors)
                        ("GW2", "OFFICE", D(2024, 3, 3)),     # another member: kept
                        ("GW2", "OFFICE", D(2024, 3, 3)),     # the same visit again that day: dropped
                        ("GW3", "OFFICE", D(2024, 5, 1)),     # dies 5-3; this claim runs to 5-9 and is clipped
                        ("GW4", "HOSPDAY", D(2024, 6, 1)),    # Medicare-only by now: its crossover goes
                    ])]
        w.claims[-2]["thru"] = D(2024, 5, 9)
        w.members = [{"mid": "GW1", "death": None, "spans": [[(2024, 1), None]]},
                     {"mid": "GW3", "death": D(2024, 5, 3), "spans": [[(2024, 1), (2024, 5)]]},
                     {"mid": "GW4", "death": None, "spans": [[(2023, 1), (2024, 2)]]}]
        w.mcd = [{"kind": "CROSSOVER", "mid": "GW1", "medicare_cid": "C1", "from": D(2024, 3, 3), "thru": D(2024, 3, 3)},
                 {"kind": "CROSSOVER", "mid": "GW3", "medicare_cid": "C9", "from": D(2024, 5, 1), "thru": D(2024, 5, 9)},
                 {"kind": "CROSSOVER", "mid": "GW4", "medicare_cid": "C10", "from": D(2024, 6, 1), "thru": D(2024, 6, 1)},
                 {"kind": "LTSS", "mid": "GW1", "medicare_cid": "", "from": D(2024, 3, 3), "thru": D(2024, 3, 3)}]
        w.imm = [{"mid": "GW1", "day": D(2024, 3, 4), "site": "pharmacy"}, {"mid": "GW1", "day": D(2024, 4, 4), "site": "pharmacy"}]
        w.chart = [{"mid": "GW1", "day": D(2024, 3, 10), "what": "DEPSCR"}]
        return w

    def test_dropped(self):
        w = self.world()
        w.finish()
        self.assertEqual(sorted(c["cid"] for c in w.claims), ["C0", "C10", "C4", "C5", "C6", "C7", "C9"])
        self.assertEqual([r["day"] for r in w.imm], [D(2024, 4, 4)])
        self.assertEqual(w.chart, [])
        self.assertEqual(w.dropped_in_stays, {"claims": 4, "registry": 1, "chart": 1})
        # crossovers follow their Medicare claim: C1 is gone, C9 is clipped at death, C10's month has no Medicaid;
        # other Medicaid lines stay
        self.assertEqual([(r["kind"], r["medicare_cid"], r["thru"]) for r in w.mcd],
                         [("CROSSOVER", "C9", D(2024, 5, 3)), ("LTSS", "", D(2024, 3, 3))])

    def test_rows_name_the_services(self):
        outside = set(sim.World().s["visits_not_during_stays"].split())
        self.assertTrue({"OFFICE", "TELE", "TELE2", "AWV", "FLU"} <= outside)
        self.assertFalse(outside & {"HOSPDAY", "HOSPADM", "SNFVISIT", "CCM", "HHCERT"})   # CCM and HHCERT are billed from the office: busters-blind D35


if __name__ == "__main__":
    unittest.main()
