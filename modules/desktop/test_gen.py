"""Tests for the desktop shell's rows -> config generator (both faces). Run: python modules/desktop/test_gen.py"""
import copy, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402


class Gen(unittest.TestCase):
    def rows(self, face):
        return gen.merged(face)

    def test_links_never_go_through_a_shell(self):
        """Blind review run 1: `cmd /C start "" <url>` let a link holding & or | run a second command on Windows."""
        src = (Path(__file__).resolve().parent / "src-tauri" / "src" / "main.rs").read_text("utf-8")
        body = src[src.index("fn open_external"):src.index("fn port_of")]
        self.assertNotIn('Command::new("cmd")', body)
        self.assertIn("FileProtocolHandler", body)

    def test_committed_config_matches_rows(self):
        self.assertEqual(gen.main(["--check"]), 0, "run python modules/desktop/gen.py")

    def test_both_faces_build_from_rows(self):
        self.assertEqual(gen.faces(), ["derpy", "studio"])
        for face in gen.faces():
            rows = self.rows(face)
            conf, shell = gen.build(rows, face)
            self.assertEqual(sum(len(m["items"]) for m in shell["menus"]), sum(r["kind"] == "menu" for r in rows))
            self.assertEqual(conf["app"]["windows"], [])           # windows are made once Home answers
            self.assertFalse(conf["app"]["withGlobalTauri"])        # pages get no Tauri API
            self.assertEqual(shell["menus"][-1]["title"], "Help")

    def test_faces_differ_where_they_should(self):
        _, studio = gen.build(self.rows("studio"), "studio")
        conf, derpy = gen.build(self.rows("derpy"), "derpy")
        self.assertEqual((studio["close"], derpy["close"]), ("quit", "hide"))
        self.assertEqual(studio["tray"], [])
        self.assertTrue(any(i["action"] == "os:quit" for i in derpy["tray"]))
        self.assertEqual(conf["bundle"]["fileAssociations"], [])   # files open in Studio, not in Derpy Desktop
        self.assertIn("team", derpy["places"])

    def bad(self, face, change):
        rows = copy.deepcopy(self.rows(face))
        change(rows)
        with self.assertRaises(ValueError):
            gen.build(rows, face)

    def set_action(self, key, action, kind="menu"):
        def f(rows):
            next(r for r in rows if r["kind"] == kind and r["key"] == key)["value"] = action
        return f

    def test_refuses_actions_outside_the_allow_lists(self):
        for a in ("os:rm", "api:/api/upload", "url:http://example.com", "go:studio", "shell:calc",
                  "derpy:uninstall", "open:nowhere", "open:team/../..", "view:team", "view:../etc/passwd"):
            self.bad("derpy", self.set_action("Derpy/Home", a))
        self.bad("derpy", self.set_action("Quit", "derpy:nope", kind="tray"))

    def test_allow_rows_never_reach_dangerous_commands(self):
        for argv in ("uninstall", "update", "publish x", "say hi", "sandbox python", "connect --join",
                     "agents --wake off;rm", "voices `x`"):
            self.bad("derpy", lambda rows, a=argv: rows.append(
                {"kind": "allow", "key": "x", "label": "", "value": a, "note": ""}))

    def test_hide_on_close_needs_a_way_out(self):
        self.bad("derpy", lambda rows: [rows.remove(r) for r in [r for r in rows if r["kind"] == "tray" and r["key"] == "Quit"]])

    def test_refuses_stray_accel_and_bad_policy(self):
        self.bad("studio", lambda rows: rows.append({"kind": "accel", "key": "Nope/Item", "label": "", "value": "F1", "note": ""}))
        self.bad("studio", lambda rows: next(r for r in rows if r["kind"] == "link" and r["key"] == "other").update(value="inside"))
        self.bad("studio", lambda rows: next(r for r in rows if r["kind"] == "save").update(value="../../etc"))


if __name__ == "__main__":
    unittest.main()
