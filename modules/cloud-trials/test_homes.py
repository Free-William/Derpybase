# SPDX-License-Identifier: Apache-2.0
"""Tests for the seven-homes suite: one packet per home per level, blinding strips what names a home, the judge is
scored by its key, and a same-family judge is refused."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import homes as H  # noqa: E402


class Homes(unittest.TestCase):
    def test_packets(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(len(H.write_packets("self", t)), 7)
            self.assertEqual(len(H.write_packets("derpish", t)), 7)
            with open(os.path.join(t, "packet-homes-derpish-workshop.md"), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("Words this home adds to Derpish", text)
            self.assertIn("fresh chat", text)
            with self.assertRaises(SystemExit):
                H.write_packets("talk", t)

    def test_blind_strips_names_footer_and_skin(self):
        d = H.data()
        raw = "Rivet's rubric: test it first. yep (clank!)\n" + H.I.footer(d, "workshop") + "\n_Your cloud agent (Hearth) for Rivet._"
        got = H.blind("workshop", raw, d)
        for bad in ("Rivet", "clank", "Interpreted", "cloud agent", "workshop"):
            self.assertNotIn(bad.lower(), got.lower())
        self.assertIn("test it first", got)
        self.assertIn("the", H.blind("lantern", "Check the source.", d))     # everyday words survive

    def test_judge_key_round_trip(self):
        d = H.data()
        rep = {"%s:%s" % (h, p["id"]): "line about %s" % p["id"] for h in H.homes(d) for p in H.probes("talk")}
        with tempfile.TemporaryDirectory() as t:
            _, kp, n = H.judge_packet("talk", rep, t, seed=3)
            self.assertEqual(n, 28)
            key = H.T.read_csv(kp)
            perfect = {k["id"]: k["home"] for k in key}
            self.assertEqual(sum(s["right"] for s in H.judge_score(kp, perfect).values()), 28)
            wrong = {k["id"]: "lantern" if k["home"] != "lantern" else "kite" for k in key}
            self.assertEqual(sum(s["right"] for s in H.judge_score(kp, wrong).values()), 0)
            made_up = {k["id"]: "castle" for k in key}
            self.assertEqual(sum(s["invented"] for s in H.judge_score(kp, made_up).values()), 28)

    def test_same_family_judge_refused(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write("")
        with self.assertRaises(SystemExit):
            H.main(["judge-score", "--level", "talk", "--replies", f.name, "--round", "X", "--agent", "haiku",
                    "--judge", "opus", "--key", f.name])
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
