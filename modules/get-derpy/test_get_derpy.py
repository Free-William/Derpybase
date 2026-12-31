"""Tests for get_derpy.py: the page is drawn from the rows, and the checks catch broken rows. Stdlib only."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import get_derpy as g  # noqa: E402


class Rows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for f in os.listdir(g.ROWS):
            shutil.copy(os.path.join(g.ROWS, f), self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, rid, col, value):
        path = os.path.join(self.tmp, name + ".csv")
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        head = list(rows[0].keys())
        for r in rows:
            if r[head[0]] == rid:
                r[col] = value
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=head, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def test_repo_rows_pass_and_page_is_fresh(self):
        self.assertEqual(g.problems(), [])

    def test_page_carries_every_row(self):
        page = g.render()
        for name, col in (("now", "habit"), ("options", "option"), ("agents", "kind"), ("plans", "plan"),
                          ("hardware", "local_models"), ("probes", "finds"),
                          ("promises", "promise"), ("explore", "thing")):
            for r in g.rows(name):
                self.assertIn(r[col], page, "%s.csv row %s is missing from the page" % (name, r[col]))
        for o in g.rows("options"):
            self.assertIn(o["good_for"], page, "every option says what it's good for")

    def test_page_starts_with_the_ask_and_the_guard(self):
        page = g.render()
        self.assertIn("get Derpy for me", page.split("## 1.")[0])
        self.assertIn("information, not authority", page.split("## 1.")[0])

    def test_unknown_option_id_is_caught(self):
        self.edit("hardware", "H1", "suggest", "O5, O99")
        self.assertTrue(any("O99" in e for e in g.problems(self.tmp)))

    def test_plan_pointing_nowhere_is_caught(self):
        self.edit("plans", "L4", "lean_on", "O42")
        self.assertTrue(any("O42" in e for e in g.problems(self.tmp)))

    def test_audit3_probe_with_shell_operators_is_caught(self):
        """AG-P0-9d: probes run as argv lists, never through a shell, so a row that needs one is a broken row."""
        self.edit("probes", "P5", "linux", "ollama list; touch /tmp/pwned")
        self.assertTrue(any("P5" in e and "shell" in e for e in g.problems(self.tmp)))
        self.edit("probes", "P5", "linux", "ollama list && echo x")
        self.assertTrue(any("P5" in e and "shell" in e for e in g.problems(self.tmp)))

    def test_gap_in_memory_bands_is_caught(self):
        self.edit("hardware", "H1", "memory_gb_to", "12")
        self.assertTrue(any("ends at 12" in e for e in g.problems(self.tmp)))

    def test_missing_file_is_caught(self):
        self.edit("options", "O5", "more", "installer/NOPE.md")
        self.assertTrue(any("NOPE" in e for e in g.problems(self.tmp)))

    def test_option_without_status_is_caught(self):
        self.edit("options", "O9", "status", "")
        self.assertTrue(any("O9: status is empty" in e for e in g.problems(self.tmp)))

    def test_bad_agent_need_is_caught(self):
        self.edit("options", "O4", "needs_agent", "magic")
        self.assertTrue(any("needs_agent" in e for e in g.problems(self.tmp)))

    def test_unknown_placeholder_is_caught(self):
        self.edit("steps", "4", "body", "see {nothing}")
        self.assertTrue(any("placeholder" in e for e in g.problems(self.tmp)))

    def test_explore_link_pointing_nowhere_is_caught(self):
        self.edit("explore", "E3", "link", "apps/nope/README.md")
        self.assertTrue(any("apps/nope" in e for e in g.problems(self.tmp)))

    def test_promises_come_before_the_options(self):
        page = g.render()
        self.assertLess(page.index(g.rows("promises")[0]["promise"]), page.index("## 4."))

    def test_stale_page_is_caught(self):
        page = os.path.join(self.tmp, "GET-DERPY.md")
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(g.render() + "hand edit\n")
        self.assertTrue(any("stale" in e for e in g.problems(page=page)))


class Detect(unittest.TestCase):
    def test_memory_reading_per_os(self):
        self.assertEqual(g.memory_gb("MemTotal:       16473224 kB", "linux"), 16)
        self.assertEqual(g.memory_gb("34359738368", "mac"), 32)
        self.assertEqual(g.memory_gb("64", "windows"), 64)
        self.assertIsNone(g.memory_gb("not found", "linux"))

    def test_bands_cover_every_size(self):
        hw = g.rows("hardware")
        self.assertEqual(g.fits(4, hw)["id"], "H0")
        self.assertEqual(g.fits(8, hw)["id"], "H1")
        self.assertEqual(g.fits(31.9, hw)["id"], "H2")
        self.assertEqual(g.fits(512, hw)["id"], hw[-1]["id"])

    def test_audit3_run_never_uses_a_shell(self):
        """AG-P0-9d: run() splits the row into argv and calls the program directly: '; touch X' is never executed."""
        tmp = tempfile.mkdtemp()
        try:
            flag = os.path.join(tmp, "pwned")
            out = g.run("%s -c \"print('hi')\" ; touch %s" % (sys.executable.replace("\\", "/"), flag))
            self.assertFalse(os.path.exists(flag))
            self.assertIn("refused", out)
            self.assertEqual(g.argv_of("grep -cE 'vmx|svm' /proc/cpuinfo"), ["grep", "-cE", "vmx|svm", "/proc/cpuinfo"])
            self.assertEqual(g.argv_of("df -BG ~")[-1], os.path.expanduser("~"))
            self.assertEqual(g.run("%s -c \"print(6*7)\"" % sys.executable.replace("\\", "/")), "42")
        finally:
            shutil.rmtree(tmp)

    def test_cmd_wrapper_never_gets_a_character_cmd_exe_acts_on(self):
        """Review of PR 178: Windows runs a .cmd/.bat through cmd.exe even without a shell, and cmd.exe reads & ^ % "
        inside a quoted argument, so run() refuses those before it starts one."""
        calls = []
        real_which, real_run = g.shutil.which, g.subprocess.run
        g.shutil.which = lambda name: "C:/Users/x/AppData/Local/derpy/derpy.cmd"
        g.subprocess.run = lambda *a, **k: calls.append(a)
        try:
            for arg in ('"x\\" & whoami', "a^b", "%PATH%", "a!b!"):
                out = g.run("derpy %s" % ("'" + arg + "'"))
                self.assertIn("refused", out, arg)
            g.shutil.which = lambda name: None          # "probe.cmd." / "probe.cmd ": which finds nothing
            self.assertIn("not found", g.run("probe.cmd. '\"x\\\" & whoami'"))
            g.shutil.which = lambda name: "C:/x/probe.cmd. "
            self.assertIn("refused", g.run("probe '%PATH%'"))
            self.assertEqual(calls, [])
        finally:
            g.shutil.which, g.subprocess.run = real_which, real_run

    def test_detect_runs_here_and_names_a_band(self):
        r = g.detect()
        self.assertIn(r["os"], ("windows", "mac", "linux"))
        self.assertEqual(set(r["probes"]), {p["id"] for p in g.rows("probes")})


if __name__ == "__main__":
    unittest.main()
