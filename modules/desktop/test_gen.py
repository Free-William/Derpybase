"""Tests for the desktop shell rows -> config generator. Run: python modules/desktop/test_gen.py"""
import copy, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402


class Gen(unittest.TestCase):
    def setUp(self):
        self.rows = gen.load()

    def test_committed_config_matches_rows(self):
        self.assertEqual(gen.main(["--check"]), 0, "run python modules/desktop/gen.py")

    def test_menus_and_files_come_from_rows(self):
        conf, shell = gen.build(self.rows)
        menu_rows = [r for r in self.rows if r["kind"] == "menu"]
        self.assertEqual(sum(len(m["items"]) for m in shell["menus"]), len(menu_rows))
        self.assertEqual([f["ext"][0] for f in conf["bundle"]["fileAssociations"]],
                         [r["key"] for r in self.rows if r["kind"] == "file"])
        self.assertEqual(conf["app"]["windows"], [])           # the window is made only once Home answers
        self.assertFalse(conf["app"]["withGlobalTauri"])        # pages get no Tauri API

    def bad(self, change):
        rows = copy.deepcopy(self.rows)
        change(rows)
        with self.assertRaises(ValueError):
            gen.build(rows)

    def set_action(self, key, action):
        def f(rows):
            next(r for r in rows if r["kind"] == "menu" and r["key"] == key)["value"] = action
        return f

    def test_refuses_actions_outside_the_allow_list(self):
        self.bad(self.set_action("File/Quit", "os:rm"))
        self.bad(self.set_action("File/Quit", "api:/api/upload"))
        self.bad(self.set_action("File/Quit", "url:http://example.com"))
        self.bad(self.set_action("File/Quit", "go:studio"))
        self.bad(self.set_action("File/Quit", "shell:calc"))

    def test_refuses_stray_accel_and_bad_policy(self):
        self.bad(lambda rows: rows.append({"kind": "accel", "key": "Nope/Item", "label": "", "value": "F1", "note": ""}))
        self.bad(lambda rows: next(r for r in rows if r["kind"] == "link" and r["key"] == "other").update(value="inside"))
        self.bad(lambda rows: next(r for r in rows if r["kind"] == "save").update(value="../../etc"))


if __name__ == "__main__":
    unittest.main()
