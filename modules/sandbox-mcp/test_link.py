# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Studio link: pairing codes, the page's long poll, the AI's tools, limits from rows/limits.csv. Run: python3 test_link.py"""
import os, sys, threading, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import link, serve


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.L = link.Links(clock=self.clock)
        self.code, self.token = self.L.new("a")

    def test_code_is_readable(self):
        self.assertRegex(self.code, r"^[2-9A-HJKMNP-Z]{4}-[2-9A-HJKMNP-Z]{4}$")
        self.assertEqual(link.norm(self.code.lower().replace("-", " ")), self.code.replace("-", ""))

    def test_look_before_and_after_state(self):
        self.assertIn("note", self.L.look(self.code))
        self.L.post_state(self.code, self.token, {"board": ["A"]})
        got = self.L.look(self.code)
        self.assertEqual(got["page"], {"board": ["A"]})
        self.assertEqual([a["action"] for a in got["actions"]], [r["action"] for r in link._rows("studio_actions")])

    def test_send_queue_and_poll(self):
        out = self.L.send(self.code, {"action": "say", "text": "hi"})
        self.assertEqual(out["id"], 1)
        self.assertEqual(self.L.next_action(self.code, self.token, wait=0)["text"], "hi")
        self.assertIsNone(self.L.next_action(self.code, self.token, wait=0))

    def test_poll_wakes_on_send(self):
        got = {}
        th = threading.Thread(target=lambda: got.update(a=self.L.next_action(self.code, self.token, wait=5)))
        th.start(); self.L.send(self.code, {"action": "clear_board"}); th.join(6)
        self.assertEqual(got["a"]["action"], "clear_board")

    def test_refusals(self):
        R = link.Refused
        with self.assertRaises(R): self.L.send(self.code, {"action": "drop_database"})
        with self.assertRaises(R): self.L.send(self.code, {"action": "remove_tile"})
        with self.assertRaises(R): self.L.send(self.code, {"action": "plan", "plan": {}})
        with self.assertRaises(R): self.L.send(self.code, {"action": "say", "text": "x" * 281})
        with self.assertRaises(R): self.L.look("ZZZZ-ZZZZ")
        with self.assertRaises(R): self.L.next_action(self.code, "wrong", wait=0)
        with self.assertRaises(R): self.L.post_state(self.code, "wrong", {})

    def test_queue_limit_from_rows(self):
        for _ in range(int(link.LIMITS["link_queue"])):
            self.L.send(self.code, {"action": "clear_board"})
        with self.assertRaises(link.Refused): self.L.send(self.code, {"action": "clear_board"})

    def test_results_kept_short(self):
        for i in range(15):
            self.L.post_state(self.code, self.token, {}, [{"id": i}])
        self.assertEqual([r["id"] for r in self.L.look(self.code)["your_last_results"]], [10, 11, 12, 13, 14])

    def test_expiry_and_drop(self):
        self.clock.t += float(link.LIMITS["link_minutes"]) * 60 + 1
        with self.assertRaises(link.Refused): self.L.look(self.code)
        c, t = self.L.new("b")
        self.L.drop(c, t)
        with self.assertRaises(link.Refused): self.L.look(c)

    def test_use_keeps_it_alive(self):
        self.clock.t += float(link.LIMITS["link_minutes"]) * 60 - 5
        self.L.look(self.code)
        self.clock.t += 10
        self.L.look(self.code)

    def test_new_links_per_minute(self):
        n = int(link.LIMITS["links_per_minute"])
        for _ in range(n): self.L.new("x")
        with self.assertRaises(link.Refused): self.L.new("x")
        self.L.new("y")
        self.clock.t += 61
        self.L.new("x")

    def test_max_links_evicts_oldest(self):
        for i in range(int(link.LIMITS["max_links"]) + 3):
            self.clock.t += 0.001
            self.L.new("w%d" % i)
        self.assertEqual(len(self.L.links), int(link.LIMITS["max_links"]))
        with self.assertRaises(link.Refused): self.L.look(self.code)

    def test_tools_are_rows_and_reach_links(self):
        rows = [l.split(",")[0] for l in open(os.path.join(HERE, "rows", "tools.csv"), encoding="utf-8") if l.startswith("studio_")]
        self.assertEqual(rows, ["studio_look", "studio_plan", "studio_do"])
        c, t = link.LINKS.new("t")
        self.addCleanup(lambda: link.LINKS.links.pop(link.norm(c), None))
        link.LINKS.post_state(c, t, {"board": ["A"]})
        self.assertEqual(serve.run_tool(None, "studio_look", {"code": c})["page"]["board"], ["A"])
        self.assertEqual(serve.run_tool(None, "studio_plan", {"code": c, "plan": {"tiles": []}})["sent"], "plan")
        with self.assertRaises(serve.Refused): serve.run_tool(None, "studio_plan", {"code": c, "plan": "not an object"})
        with self.assertRaises(serve.Refused): serve.run_tool(None, "studio_do", {"code": c, "action": "nope"})
        with self.assertRaises(serve.Refused): serve.run_tool(None, "studio_look", {"code": "ZZZZZZZZ"})


if __name__ == "__main__":
    unittest.main()
