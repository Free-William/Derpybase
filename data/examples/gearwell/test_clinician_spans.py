# SPDX-License-Identifier: Apache-2.0
"""Closed clinician spans and every monthly roster must agree, including runout."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render
import sim


class ClinicianSpans(unittest.TestCase):
    def test_provider_seeds(self):
        for seed in range(1217, 1237):
            with self.subTest(seed=seed):
                w = sim.World(seed=seed)
                w.build_providers()
                rd = render.Render(w, {}, None, None)
                # B29 deliberately shares an NPI between two clinicians.
                source = {(rd.clin_npi(c), c["first"], c["last"], c["group"]): c
                          for c in w.clinicians}
                self.assertEqual(len(source), len(w.clinicians))
                for c in w.clinicians:
                    if c["end"] is not None:
                        self.assertLessEqual(c["start"], c["end"], c["clin_id"])

                rd.providers()
                seen = set()
                for dm in rd.dms:
                    month = min(dm, w.last)
                    expected = {key for key, c in source.items() if c["start"] <= month
                                and (c["end"] is None or sim.add_months(month, -2) <= c["end"])}
                    rows = rd.files[dm, "CLIN_ROSTER"]
                    actual = {(r["npi"], r["first_name"], r["last_name"], r["group_facility_id"])
                              for r in rows}
                    self.assertEqual(len(rows), len(actual), dm)
                    self.assertEqual(actual, expected, dm)
                    self.assertFalse(any(r["end_date"] and r["end_date"] < r["start_date"]
                                         for r in rows), dm)
                    seen.update(actual)
                self.assertEqual(seen, set(source))


if __name__ == "__main__":
    unittest.main()
