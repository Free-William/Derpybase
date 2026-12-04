"""Tests for the green module: every check has a known-bad input it must refuse (spec 15.1)."""
import copy
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import green  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


class Rows(unittest.TestCase):
    def setUp(self):
        self.d = green.load()

    def test_rows_are_sound(self):
        self.assertEqual(green.check(self.d), [])

    def test_unknown_source_refused(self):
        d = copy.deepcopy(self.d)
        d["factors"][0]["sources"] = "S99"
        self.assertTrue(any("unknown source S99" in b for b in green.check(d)))

    def test_missing_source_refused(self):
        d = copy.deepcopy(self.d)
        d["sites"][0]["sources"] = ""
        self.assertTrue(any("no source" in b for b in green.check(d)))

    def test_source_without_limit_refused(self):
        d = copy.deepcopy(self.d)
        d["sources"][0]["limit"] = " "
        self.assertTrue(any("no stated limit" in b for b in green.check(d)))

    def test_range_out_of_order_refused(self):
        d = copy.deepcopy(self.d)
        d["factors"][0]["out_wh_per_1k_low"] = "99"
        self.assertTrue(any("low <= mid <= high" in b for b in green.check(d)))

    def test_dirty_clean_site_refused(self):
        d = copy.deepcopy(self.d)
        s = next(x for x in d["sites"] if x["kind"] == "clean")
        s["grid_g_per_kwh_high"] = "400"
        self.assertTrue(any("called clean" in b for b in green.check(d)))

    def test_bad_kind_refused(self):
        d = copy.deepcopy(self.d)
        d["sites"][0]["kind"] = "green-ish"
        self.assertTrue(any("kind" in b for b in green.check(d)))

    def test_extra_field_refused(self):
        d = copy.deepcopy(self.d)
        d["sources"][0][None] = ["spill"]
        self.assertTrue(any("more fields" in b for b in green.check(d)))

    def test_unknown_site_and_class_refused(self):
        d = copy.deepcopy(self.d)
        d["tasks"][0]["site"] = "moon"
        d["tasks"][1]["model_class"] = "huge"
        bad = green.check(d)
        self.assertTrue(any("unknown site moon" in b for b in bad))
        self.assertTrue(any("unknown model class huge" in b for b in bad))

    def test_cached_more_than_input_refused(self):
        d = copy.deepcopy(self.d)
        t = d["tasks"][1]
        t["tokens_in_cached"] = str(float(t["tokens_in"]) + 1)
        self.assertTrue(any("more cached input" in b for b in green.check(d)))

    def test_training_without_gate_refused(self):
        d = copy.deepcopy(self.d)
        d["tasks"][0]["kind"] = "train"
        self.assertTrue(any("training without a passed gate" in b for b in green.check(d)))
        d["gate_answers"] = [{"gate_id": "gate-1", "passed": "1"}]
        d["tasks"][0]["gate"] = "gate-1"
        self.assertFalse(any("training without" in b for b in green.check(d)))


class Estimates(unittest.TestCase):
    def setUp(self):
        self.d = green.load()

    def task(self, **kw):
        t = {"id": "x", "day": "1", "site": "premium-anthropic", "model_class": "premium-mid", "tokens_in": "0",
             "tokens_in_cached": "0", "tokens_out": "0", "watts": "", "seconds": "", "measured_wh": "",
             "deferrable": "0", "kind": "work", "gate": ""}
        t.update(kw)
        return t

    def test_factor_math(self):
        e = green.estimate(self.task(tokens_in="10000", tokens_out="1000"), self.d)
        # premium-mid: in 0.03/0.15/0.25 Wh per 1k, out 0.2/0.6/2 Wh per 1k
        self.assertAlmostEqual(e["wh"][0], 10 * 0.03 + 0.2)
        self.assertAlmostEqual(e["wh"][1], 10 * 0.15 + 0.6)
        self.assertAlmostEqual(e["wh"][2], 10 * 0.25 + 2)
        self.assertEqual(e["method"], "factor")
        # carbon = kWh x grid; water = Wh x L/kWh -> mL
        self.assertAlmostEqual(e["g"][1], e["wh"][1] / 1000 * 473)
        self.assertAlmostEqual(e["ml"][1], e["wh"][1] * 1.1)

    def test_cached_input_is_cheaper(self):
        a = green.estimate(self.task(tokens_in="100000"), self.d)
        b = green.estimate(self.task(tokens_in="100000", tokens_in_cached="100000"), self.d)
        self.assertAlmostEqual(b["wh"][1], a["wh"][1] * 0.1)

    def test_meter_and_measured(self):
        e = green.estimate(self.task(site="beast", model_class="no-model", watts="60", seconds="60"), self.d)
        self.assertEqual(e["method"], "metered")
        self.assertAlmostEqual(e["wh"][1], 1.0)
        self.assertLess(e["wh"][0], e["wh"][1])
        self.assertLess(e["wh"][1], e["wh"][2])
        m = green.estimate(self.task(site="beast", model_class="no-model", watts="60", seconds="60",
                                     measured_wh="2.5"), self.d)
        self.assertEqual((m["method"], m["wh"]), ("measured", (2.5, 2.5, 2.5)))

    def test_unmetered_is_named(self):
        e = green.estimate(self.task(site="beast", model_class="no-model"), self.d)
        self.assertEqual(e["method"], "unmetered")

    def test_ranges_hold(self):
        for t in self.d["tasks"]:
            e = green.estimate(t, self.d)
            for k in ("wh", "g", "ml"):
                self.assertTrue(e[k][0] <= e[k][1] <= e[k][2], (t["id"], k, e[k]))


class Commitments(unittest.TestCase):
    def test_demo_states(self):
        led = green.ledger(green.load())
        st = {c["id"]: c["state"] for c in led["commitments"]}
        self.assertEqual(st["G4"], "not yet")      # the demo keeps a miss visible on purpose
        self.assertEqual(st["G5"], "met")
        self.assertTrue(led["demo"])

    def test_local_share_moves(self):
        d = green.load()
        before = green.metrics(d, [green.estimate(t, d) for t in d["tasks"]])["local_share"]
        for t in d["tasks"]:
            if t["site"] in ("derpy-box", "beast"):
                t["site"] = "premium-anthropic"
        after = green.metrics(d, [green.estimate(t, d) for t in d["tasks"]])["local_share"]
        self.assertGreater(before, 0.5)
        self.assertEqual(after, 0)
        st = {c["id"]: c["state"] for c in green.states(d, green.metrics(d, [green.estimate(t, d) for t in d["tasks"]]))}
        self.assertEqual(st["G2"], "not yet")

    def test_not_measured_when_no_data(self):
        d = green.load()
        d["tasks"] = [t for t in d["tasks"] if t["site"] in ("derpy-box", "beast")]
        m = green.metrics(d, [green.estimate(t, d) for t in d["tasks"]])
        self.assertIsNone(m["deferrable_clean_share"])
        self.assertIsNone(m["premium_out_trend"])
        st = {c["id"]: c["state"] for c in green.states(d, m)}
        self.assertEqual(st["G4"], "not measured")


class Routing(unittest.TestCase):
    def test_train_needs_gate(self):
        self.assertEqual(green.route("local", 1, 9999, "train")[0], None)
        self.assertEqual(green.route("local", 1, 9999, "train", gate_ok=True)[0], "clean")

    def test_heavy_deferrable_goes_clean(self):
        self.assertEqual(green.route("premium", 1, 400, "eval")[0], "clean")
        self.assertEqual(green.route("premium", 0, 400, "work")[0], "premium")
        self.assertEqual(green.route("local", 1, 5, "work")[0], "local")

    def test_window(self):
        hours = green.read("demo_hours.csv")
        self.assertEqual(green.window(hours, 3)[0], 11)
        flat = [{"hour": str(h), "g_per_kwh": "100"} for h in range(24)]
        flat[23]["g_per_kwh"] = "1"
        flat[0]["g_per_kwh"] = "2"
        self.assertEqual(green.window(flat, 2), (23, 1.5))   # wraps past midnight
        flat[0]["g_per_kwh"] = "100"
        flat[22]["g_per_kwh"] = "1.5"
        self.assertEqual(green.window(flat, 2)[0], 22)       # hour 23 then hour 0 is not 23 twice
        with self.assertRaises(ValueError):
            green.window(hours, 0)


class Gate(unittest.TestCase):
    def answers(self):
        q = green.read("gate.csv")
        return q, [{"id": x["id"], "evidence": "rows/x.csv", "checker": "Will" if x["checker"] == "Will" else "codex",
                    "checker_family": "openai", "builder_family": "anthropic"} for x in q]

    def test_full_answers_pass(self):
        q, a = self.answers()
        self.assertEqual(green.gate(a, q), (True, []))

    def test_missing_step_refused(self):
        q, a = self.answers()
        ok, why = green.gate([x for x in a if x["id"] != "M2"], q)
        self.assertFalse(ok)
        self.assertTrue(any(w.startswith("M2 missing") for w in why))

    def test_same_family_check_refused(self):
        q, a = self.answers()
        a[0]["checker_family"] = "anthropic"
        ok, why = green.gate(a, q)
        self.assertFalse(ok)
        self.assertTrue(any("own model family" in w for w in why))

    def test_will_must_sign(self):
        q, a = self.answers()
        next(x for x in a if x["id"] == "M8")["checker"] = "coordinator"
        ok, why = green.gate(a, q)
        self.assertFalse(ok)
        self.assertTrue(any("signed by Will" in w for w in why))


class Page(unittest.TestCase):
    def test_build_injects_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = green.build(green.load(), os.path.join(tmp, "l.html"))
            with open(out, encoding="utf-8") as fh:
                html = fh.read()
        self.assertNotIn("/*GREEN_DATA*/null", html)
        self.assertIn('"S20"', html)
        self.assertIn("prefers-reduced-motion", html)
        self.assertIn('id="snd" aria-pressed="false"', html)   # sound starts muted

    def test_committed_page_is_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = green.build(green.load(), os.path.join(tmp, "l.html"))
            with open(out, encoding="utf-8") as fh:
                fresh = fh.read()
        with open(os.path.join(HERE, "ledger.html"), encoding="utf-8") as fh:
            committed = fh.read()
        self.assertEqual(committed, fresh,
                         "ledger.html is stale: run python modules/green/green.py build")

    def test_cli(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "green.py"), "route", "--site-kind", "local",
                            "--kind", "train"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("refused", r.stdout)


if __name__ == "__main__":
    unittest.main()
