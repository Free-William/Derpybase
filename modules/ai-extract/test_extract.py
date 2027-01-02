"""Checks for AI extracts: budgets hold, each gate rule rejects its known-bad SQL and passes its good one,
the truth is the sealed one, and the r1/r2 scores reproduce. Run: python modules/ai-extract/test_extract.py"""
import csv, hashlib, os, re, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402


class Extract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "build"], check=True, capture_output=True)
        cls.conn = extract.connect()

    def test_budgets(self):
        for x in extract.rows(os.path.join(HERE, "out", "sizes.csv")):
            if x["budget"]:
                self.assertLessEqual(int(x["bytes"]), int(x["budget"]), x["recipe"])

    def test_protected_sections_stay(self):
        for rec in extract.r("recipes.csv"):
            text = open(os.path.join(HERE, "out", "extract-%s.md" % rec["id"]), encoding="utf-8").read()
            for s in filter(None, rec["protect"].split("|")):
                self.assertIn("## %s " % s, text, rec["id"])

    def test_rule_examples(self):
        rules = {x["id"]: x for x in extract.r("rules.csv")}
        ex = extract.r("rule_examples.csv")
        self.assertTrue({x["rule"] for x in ex} >= {k for k, v in rules.items() if v["check"] == "pattern"})
        for x in ex:
            flags, ok, _ = extract.gate({"sql": x["sql"], "cites": ["R01"]}, "R01", self.conn)
            self.assertTrue(ok, x["sql"])
            self.assertEqual("G3:" + x["rule"] in flags, x["expect"] == "flag", x["sql"])

    def test_empty_result_flags(self):
        flags, _, _ = extract.gate({"sql": "SELECT sum(paid) FROM gw_month WHERE month = '2026-12'", "cites": ["R07"]}, "R07", self.conn)
        self.assertIn("G5", flags)

    def test_cites_must_exist(self):
        flags, _, _ = extract.gate({"sql": "SELECT 1", "cites": ["gw-month.made_up"]}, "gw-month.paid", self.conn)
        self.assertIn("G2", flags)

    def test_truth_is_sealed(self):
        subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "truth"], check=True, capture_output=True)
        got = hashlib.sha256(open(os.path.join(HERE, "out", "truth.csv"), "rb").read()).hexdigest()
        for run in ("r1", "r2"):
            self.assertEqual(got, extract.rows(os.path.join(HERE, "trials", run, "seal.csv"))[0]["sha256"])
        subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "truth", "--set", "gemini"], check=True, capture_output=True)
        seal = {x["file"]: x["sha256"] for x in extract.rows(os.path.join(HERE, "trials", "r3", "seal.csv"))}
        for f in ("out/truth-gemini.csv", "rows/questions-gemini.csv", "trials/r3/prompt-schema.md", "trials/r3/prompt-extract.md", "trials/r3/prompt-full.md"):
            self.assertEqual(hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest(), seal[f], f)

    def test_pack_is_the_superset(self):
        """The main layer (pack) holds every kind and attribute any projection reads, and every id an AI extract cites."""
        tall = extract.pack_rows(self.conn)
        have = {(k, a) for k, _, a, _ in tall}
        ids = {i for _, i, _, _ in tall}
        for p in extract.r("projections.csv"):
            for a in p["from_attr"].split("|"):
                self.assertIn((p["from_kind"], a), have, (p["target"], p["element"]))
        for rec in extract.r("recipes.csv"):
            text = open(os.path.join(HERE, "out", "extract-%s.md" % rec["id"]), encoding="utf-8").read()
            for line in text.splitlines():
                m = re.match(r"(flag:[\w-]+|R\d+|gw-[a-z]+\.\w+|HOLD-[A-Z-]+)\b", line)
                if m:
                    self.assertIn(m.group(1), ids, line)

    def test_server_errors_are_counted_apart(self):
        """Codex review of PR 232: a stopped run's unasked questions and a retried error must not score as wrong."""
        import json, tempfile, types
        d = tempfile.mkdtemp()
        qs = extract.questions()
        lines = [{"q": qs[0]["id"], "refuse": "", "error": "HTTP 500"},  # retried below: the retry counts
                 {"q": qs[0]["id"], "sql": qs[0]["truth_sql"], "answer": "", "cites": ["x"], "refuse": ""},
                 {"q": qs[1]["id"], "refuse": "", "error": "HTTP 500"}]  # run stopped here
        with open(os.path.join(d, "answers-m-full.jsonl"), "w") as f:
            f.write("\n".join(json.dumps(x) for x in lines))
        extract.cmd_score(types.SimpleNamespace(dir=d, set=""))
        s = extract.rows(os.path.join(d, "summary.csv"))[0]
        self.assertEqual((s["right"], s["of"], s["errors"], s["unasked"]), ("1", "1", "1", str(len(qs) - 2)))

    def test_isolated_error_leaves_gaps_missing(self):
        """Codex recheck at 475e2eb7: one error mid-run must not turn an unrelated gap into unasked."""
        import json, tempfile, types
        d = tempfile.mkdtemp()
        qs = extract.questions()
        lines = [{"q": qs[0]["id"], "refuse": "", "error": "HTTP 500"}]  # isolated error, run went on
        lines += [{"q": q["id"], "sql": q["truth_sql"], "answer": "", "cites": ["x"], "refuse": ""} for q in qs[2:]]  # qs[1] never written
        with open(os.path.join(d, "answers-m-full.jsonl"), "w") as f:
            f.write("\n".join(json.dumps(x) for x in lines))
        extract.cmd_score(types.SimpleNamespace(dir=d, set=""))
        s = extract.rows(os.path.join(d, "summary.csv"))[0]
        self.assertEqual((s["of"], s["errors"], s["unasked"]), (str(len(qs) - 1), "1", "0"))

    def test_retry_while_down_keeps_gaps_missing(self):
        """Claude DERPY recheck at 7102c257: a retry of earlier errors that fails again must not turn a gap into unasked."""
        import json, tempfile, types
        d = tempfile.mkdtemp()
        qs = extract.questions()
        ok = lambda q: {"q": q["id"], "sql": q["truth_sql"], "answer": "", "cites": ["x"], "refuse": ""}
        err = lambda q: {"q": q["id"], "refuse": "", "error": "HTTP 500"}
        lines = [err(qs[0])] + [ok(q) for q in qs[1:] if q is not qs[14]]  # run 1: G01 error, G15 never written
        lines += [err(qs[0]), err(qs[1]), err(qs[2])]  # retry while the server is still down
        with open(os.path.join(d, "answers-m-full.jsonl"), "w") as f:
            f.write("\n".join(json.dumps(x) for x in lines))
        extract.cmd_score(types.SimpleNamespace(dir=d, set=""))
        s = extract.rows(os.path.join(d, "summary.csv"))[0]
        self.assertEqual((s["of"], s["errors"], s["unasked"]), (str(len(qs) - 1), "1", "0"))

    def test_extra_must_be_an_object(self):
        import tempfile, types
        for bad in ("[1]", "null", '{"messages": []}'):
            with self.assertRaises(SystemExit):
                extract.cmd_run(types.SimpleNamespace(dir=tempfile.mkdtemp(), set="", arms="full", model="m", v1="http://x/v1",
                                                      max_tokens=10, timeout=1, max_errors=3, extra=bad, label=""))

    def test_cites_checked_against_own_block(self):
        text = open(os.path.join(HERE, "trials", "r3", "prompt-extract.md"), encoding="utf-8").read()
        blocks = extract.frozen_blocks(text)
        self.assertEqual(len(blocks), 20)
        self.assertIn("gw-stays.reason", text)  # the file as a whole has it (finance block)
        self.assertNotIn("gw-stays.reason", blocks["G06"])  # cohorts block: no stays table, so a stays cite is flagged

    def test_scores_reproduce(self):
        for run, qset in (("r1", []), ("r2", []), ("r3", ["--set", "gemini"]), ("r3-small", ["--set", "gemini"])):
            d = os.path.join(HERE, "trials", run)
            before = [open(os.path.join(d, f)).read() for f in ("summary.csv", "results.csv")]
            subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "score", d] + qset, check=True, capture_output=True)
            self.assertEqual(before, [open(os.path.join(d, f)).read() for f in ("summary.csv", "results.csv")], run)

    def test_run_keeps_any_exception_as_error_and_stops(self):
        """Claude/Codex DERPY recheck: an exception text with backslashes or newlines must stay a server error."""
        import json, tempfile, types
        from unittest import mock
        d = tempfile.mkdtemp()
        boom = OSError('[WinError 10061] "C:\\ollama\\x"\nrefused\tnow')
        with mock.patch.object(extract.urllib.request, "urlopen", side_effect=boom):
            rc = extract.cmd_run(types.SimpleNamespace(dir=d, set="", arms="full", model="m", v1="http://x/v1",
                                                       max_tokens=10, timeout=1, max_errors=3, extra="", label=""))
        self.assertEqual(rc, 2)
        rows_ = [json.loads(x) for x in open(os.path.join(d, "answers-m-full.jsonl"))]
        self.assertEqual(len(rows_), 3)
        self.assertTrue(all(r.get("error") for r in rows_))
        extract.cmd_score(types.SimpleNamespace(dir=d, set=""))
        s = extract.rows(os.path.join(d, "summary.csv"))[0]
        self.assertEqual((s["of"], s["errors"], s["unasked"]), ("0", "3", str(len(extract.questions()) - 3)))


if __name__ == "__main__":
    unittest.main()
