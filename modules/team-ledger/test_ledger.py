#!/usr/bin/env python3
"""Team ledger tests: the roster, every buster in rows/busters.csv, and the checks L1-L11 catching broken views."""
import csv, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger, make_sample  # noqa: E402


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Ledger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.out = os.path.join(cls.d, "sample")
        cls.fails = make_sample.main(cls.out)
        cls.c = read(os.path.join(cls.out, "contributions.csv"))
        cls.t = {r["task"]: r for r in read(os.path.join(cls.out, "tasks.csv"))}
        cls.m = {r["member"]: r for r in read(os.path.join(cls.out, "members.csv"))}
        cls.u = read(os.path.join(cls.out, "usage.csv"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d)

    def test_checks_pass_on_the_sample(self):
        self.assertEqual(self.fails, [])

    def test_roster_has_three_cloud_ais_seven_communities_and_no_boxes(self):
        kinds = {}
        for m in self.m.values():
            kinds.setdefault(m["kind"], []).append(m["member"])
        self.assertEqual(sorted(kinds["cloud-ai"]), ["chatgpt", "claude", "gemini"])
        self.assertEqual(len(kinds["community"]), 7)
        self.assertGreater(len(kinds["local-model"]), 20)
        self.assertIn("team-sync", kinds["code"])
        members, aliases = ledger.roster()
        for al, member in (("codex-beast", "chatgpt"), ("codex-derpy", "chatgpt"), ("antigravity-derpy", "gemini"),
                           ("claude-beast", "claude"), ("argon", "gemini"), ("gemini-web", "gemini"), ("gemini-app", "gemini"), ("web-chatgpt", "chatgpt"), ("fable", "claude"),
                           ("lantern", "wick")):
            self.assertEqual(aliases[al]["member"], member, al)

    def test_x1_whole_team_task(self):
        self.assertTrue({"claude", "chatgpt", "gemini", "github"} <= set(self.t["B90"]["with_parts"].split("|")), self.t["B90"])
        self.assertEqual(self.t["PR 990"]["part_of"], "B90")

    def test_x2_one_member_two_boxes(self):
        boxes = {c["box"] for c in self.c if c["task"] == "B90" and c["member"] == "chatgpt" and c["source"] == "bus"}
        self.assertEqual(boxes, {"beast", "derpy"})
        self.assertNotIn("codex-beast", self.m)

    def test_x3_unknown_writer_is_not_guessed(self):
        self.assertFalse([c for c in self.c if "extra notes" in c["what"]])

    def test_x4_idle_spend_shows_in_usage_only(self):
        day = [u for u in self.u if u["day"] == "2026-12-07" and u["member"] == "chatgpt"]
        self.assertEqual(sum(int(u["tokens"]) for u in day), 250000)
        self.assertFalse([c for c in self.c if c["at"].startswith("2026-12-07")])

    def test_x5_plain_code_only_task(self):
        self.assertEqual(self.t["cloud/9001"]["members"], "derpy")  # the machine did it, by plain code
        self.assertEqual({c["via"] for c in self.c if c["task"] == "cloud/9001"}, {"team-sync"})
        self.assertEqual(self.m["team-sync"]["tasks"], "1")

    def test_x6_patch_file_is_not_mends_patch(self):
        self.assertEqual(self.m["patch"]["tasks"], "0")

    def test_x7_handoff_both_ends(self):
        b62 = [(c["member"], c["role"]) for c in self.c if c["task"] == "B62" and "rerun on the GPU" in c["what"]]
        self.assertIn(("chatgpt", "handed off"), b62)
        self.assertIn(("gemini", "received"), b62)

    def test_x8_big_tasks_hold_little_ones(self):
        t = self.t
        self.assertEqual((t["C70"]["part_of"], t["C71"]["part_of"]), ("WD-20261215-sample",) * 2)
        self.assertEqual(t["PR 991"]["part_of"], "C70")
        self.assertEqual(t["PR 992"]["part_of"], "C71")  # rounds nest before bounties (rows/nesting.csv order)
        self.assertEqual(t["PR 993"]["part_of"], "")  # a pull request never holds a pull request
        self.assertEqual((t["PR 991"]["depth"], t["WD-20261215-sample"]["parts"]), ("2", "2"))
        wd = set(t["WD-20261215-sample"]["with_parts"].split("|"))
        self.assertIn("gemini", wd)  # two levels down, still counted
        for r in t.values():  # a big task's spend counts everything under it
            self.assertGreaterEqual(int(r["tokens_all"]), int(r["tokens"]))

    def test_x9_one_run_shares_its_spend(self):
        contribs = [{"at": "2026-12-16T10:00:00Z", "member": "chatgpt", "box": "beast", "task": k, "source": "bus",
                     "role": "claimed"} for k in ("B63", "B64")]
        wakes = [{"at": "2026-12-16T10:20:00Z", "box": "beast", "app": "codex", "event": "done", "seconds": "1500",
                  "usage": "100000", "usage_unit": "tokens"},
                 {"at": "2026-12-16T23:00:00Z", "box": "beast", "app": "codex", "event": "done", "seconds": "60",
                  "usage": "7000", "usage_unit": "tokens"}]
        got = {r["task"]: (r["tokens"], r["seconds"]) for r in ledger.spend_by_task(wakes, contribs)}
        self.assertEqual(got, {"B63": (50000, 750), "B64": (50000, 750), "": (7000, 60)})
        sample = [r for r in read(os.path.join(self.out, "spend.csv")) if r["task"] in ("B63", "B64")]
        self.assertTrue(all(int(r["tokens"]) >= 50000 for r in sample if r["box"] == "beast"), sample)

    def test_usage_only_for_cloud_ais_and_status_notes_credit_communities(self):
        self.assertEqual({u["member"] for u in self.u}, {"claude", "chatgpt", "gemini"})
        wick = [c for c in self.c if c["via"] == "wick"]
        self.assertTrue(wick and all(c["member"] == "unplaced" for c in wick), wick)  # X10: no machine named, none guessed
        self.assertEqual(self.m["wick"]["tasks"], "1")

    def test_off_the_cloud_the_machine_is_the_member(self):
        kinds = {m["member"]: m["kind"] for m in self.m.values()}
        self.assertEqual({kinds[c["member"]] for c in self.c} - {"human", "cloud-ai"}, {"machine"})
        self.assertTrue(all(c["member"] == "github" for c in self.c if c["via"] == "ci"))
        self.assertEqual(sorted(m for m, k in kinds.items() if k == "machine"), ["beast", "derpy", "github", "unplaced"])

    def test_sample_says_it_is_synthetic(self):
        with open(os.path.join(self.out, "ledger_data.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('"synthetic":1', js)
        self.assertIn("docs/33-how-we-make-synthetic-data.md", js)

    def test_real_build_refuses_the_repository(self):
        with self.assertRaises(SystemExit):
            ledger.main(["build", "--out", os.path.join(ledger.ROOT, "modules", "team-ledger", "real")])

    def test_checks_catch_broken_views(self):
        """Each mutant breaks one promise; its check must fail."""
        def mutate(name, fn, want):
            d = os.path.join(self.d, "m-" + want)
            shutil.copytree(self.out, d)
            p = os.path.join(d, name)
            rows = read(p)
            rows = fn(rows)
            with open(p, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["x"], lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            got = ledger.check(d)
            self.assertTrue(any(x.startswith(want) for x in got), (want, got))

        mutate("members.csv", lambda r: r + [dict(r[1], member="codex-beast", kind="cloud-ai")], "L1")
        mutate("members.csv", lambda r: [dict(x, kind="robot") if x["member"] == "tally" else x for x in r], "L2")
        mutate("aliases.csv", lambda r: r + [dict(r[0], member="gemini")], "L3")
        mutate("contributions.csv", lambda r: [dict(x, member="nobody") for x in r], "L5")
        mutate("usage.csv", lambda r: [dict(r[0], member="wick")] + r, "L6")
        mutate("tasks.csv", lambda r: [dict(x, members="claude") if x["task"] == "B90" else x for x in r], "L7")
        mutate("members.csv", lambda r: [dict(x, tasks="999") if x["member"] == "gemini" else x for x in r], "L8")
        mutate("contributions.csv", lambda r: [dict(r[0], role="")] + r[1:], "L9")
        mutate("spend.csv", lambda r: [dict(x, tokens=str(int(x["tokens"]) * 2)) for x in r], "L10")
        mutate("contributions.csv", lambda r: [dict(x, member="wick") if x["via"] == "wick" else x for x in r], "L12")
        mutate("tasks.csv", lambda r: [dict(x, part_of="PR 991") if x["task"] == "PR 993" else x for x in r], "L11")


if __name__ == "__main__":
    unittest.main()
