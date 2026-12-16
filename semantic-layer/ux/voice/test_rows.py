# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The voice kit keeps its own speaker rows (it is part of the core viewer and reads no module). These checks keep them
true to the communities' rows, so a renamed home, a new home or a recoloured one fails here instead of drifting."""
import csv
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMM = os.path.join(HERE, "..", "..", "..", "modules", "switchboard", "communities", "rows")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class SpeakersMatchHomes(unittest.TestCase):
    def setUp(self):
        self.speak = {r["home"]: r for r in rows(os.path.join(HERE, "rows", "speakers.csv"))}
        self.homes = {r["home"]: r for r in rows(os.path.join(COMM, "homes.csv"))}
        self.pal = {r["community"]: r for r in rows(os.path.join(COMM, "palette.csv"))}

    def test_same_homes(self):
        self.assertEqual(set(self.speak) - {"all"}, set(self.homes))

    def test_names_and_questions(self):
        for h, r in self.homes.items():
            self.assertEqual(self.speak[h]["speaker"], r["home_name"], h)
            self.assertEqual(self.speak[h]["question"], r["question"], h)

    def test_colours(self):
        for h, p in self.pal.items():
            if h in self.speak:
                self.assertEqual((self.speak[h]["light"], self.speak[h]["dark"]), (p["light"], p["dark"]), h)

    def test_rows_js_current(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
