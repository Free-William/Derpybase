# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Piloting over real HTTP (pilot.py): an AI opens or joins a code, sends the coach's steps, the watched tab polls,
reports back, and the AI reads it. Only the pairing conversation can send; unknown verbs and foreign pages are refused.

    python -m unittest modules/sandbox-mcp/test_pilot.py
"""
import json
import os
import sys
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_serve  # noqa: E402
import pilot  # noqa: E402
import serve  # noqa: E402


class Pilot(test_serve.Sandbox):
    def tab(self, method, path, body=None, origin=None):
        base = self.url[:-len("/mcp")]
        h = {"Content-Type": "application/json"}
        if origin:
            h["Origin"] = origin
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers=h, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")

    def test_tools_are_listed_with_read_only_flags(self):
        sid, _ = self.start()
        _, body, _ = self.post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
        ro = {t["name"]: t["annotations"]["readOnlyHint"] for t in body["result"]["tools"]}
        self.assertTrue(ro["pilot_read"] and ro["pilot_verbs"])
        self.assertFalse(ro["pilot_send"] or ro["pilot_open"] or ro["pilot_join"])

    def test_verbs_come_from_the_coach_rows(self):
        sid, _ = self.start()
        err, out = self.call(sid, "pilot_verbs")
        self.assertFalse(err)
        names = {v["verb"] for v in out["verbs"]}
        self.assertTrue({"put_field", "show_view", "open_dataset", "filter_to"} <= names)
        self.assertTrue(all(v["a_person_does"] for v in out["verbs"]))

    def test_open_send_poll_report_read(self):
        sid, _ = self.start()
        err, o = self.call(sid, "pilot_open")
        self.assertFalse(err)
        code = o["code"]
        self.assertRegex(code, r"^[A-Z2-9]{3}-[A-Z2-9]{3}$")
        self.assertIn("/suite/suite.html?pilot=" + code, o["link"])
        err, r = self.call(sid, "pilot_read", {"code": code})
        self.assertIn("not yet", r["watching"])
        st, s = self.tab("POST", "/pilot/%s/state" % code, {"dataset": "school", "fields": ["students:measure:Students"], "views": ["bar"]})
        self.assertEqual(st, 200)
        err, sent = self.call(sid, "pilot_send", {"code": code, "say": "Bars of students", "from": "Test AI", "steps": [{"verb": "show_view", "viz": "bar"}, {"verb": "put_field", "field": "students", "shelf": "y"}]})
        self.assertFalse(err)
        self.assertEqual(sent["sent"], 1)
        st, got = self.tab("GET", "/pilot/%s?after=0" % code)
        self.assertEqual(st, 200)
        self.assertEqual(len(got["batches"]), 1)
        self.assertEqual(got["batches"][0]["steps"][1], {"verb": "put_field", "field": "students", "shelf": "y"})
        st, got = self.tab("GET", "/pilot/%s?after=1" % code)
        self.assertEqual(got["batches"], [])
        self.tab("POST", "/pilot/%s/report" % code, {"n": 1, "done": True, "held": [], "steps": [{"n": 1, "ok": True}, {"n": 2, "ok": True}], "rows": "entity,attr,value\nsheet:1,shelf:y,students"})
        err, r = self.call(sid, "pilot_read", {"code": code})
        self.assertEqual(r["watching"], "yes")
        self.assertEqual(r["tab"]["dataset"], "school")
        self.assertTrue(r["reports"][0]["done"])
        self.assertIn("shelf:y,students", r["reports"][0]["rows"])
        err, r = self.call(sid, "pilot_read", {"code": code, "after": "1"})
        self.assertEqual(r["reports"], [])

    def test_tab_first_then_join(self):
        st, n = self.tab("POST", "/pilot/new", {})
        self.assertEqual(st, 200)
        code = n["code"]
        self.assertIn("pilot_join", n["tell_your_ai"])
        a, _ = self.start()
        b, _ = self.start()
        err, j = self.call(a, "pilot_join", {"code": code.lower()})
        self.assertFalse(err)
        err, msg = self.call(b, "pilot_join", {"code": code})
        self.assertTrue(err)
        self.assertIn("Another conversation", msg)
        err, msg = self.call(b, "pilot_send", {"code": code, "steps": [{"verb": "clear_filters"}]})
        self.assertTrue(err)
        self.assertIn("Only the conversation", msg)

    def test_bad_steps_are_refused_with_reasons(self):
        sid, _ = self.start()
        _, o = self.call(sid, "pilot_open")
        err, msg = self.call(sid, "pilot_send", {"code": o["code"], "steps": [{"verb": "drop_table"}, {"verb": "put_field", "field": "x", "shelf": "y", "sql": "1"}]})
        self.assertTrue(err)
        self.assertIn("unknown verb 'drop_table'", msg)
        self.assertIn("not sql", msg)
        err, msg = self.call(sid, "pilot_send", {"code": o["code"], "steps": [{"verb": "clear_filters"}] * 41})
        self.assertTrue(err)
        self.assertIn("At most 40", msg)

    def test_foreign_page_and_unknown_code(self):
        st, _ = self.tab("POST", "/pilot/new", {}, origin="https://evil.example")
        self.assertEqual(st, 403)
        st, body = self.tab("GET", "/pilot/AAA-AAA")
        self.assertEqual(st, 404)
        st, _ = self.tab("GET", "/pilot/../../etc")
        self.assertEqual(st, 404)

    def test_idle_pilots_go(self):
        sid, _ = self.start()
        _, o = self.call(sid, "pilot_open")
        saved = serve.PILOTS.clock
        try:
            t = [1000.0]
            serve.PILOTS.clock = lambda: t[0]
            serve.PILOTS.p[o["code"]]["touched"] = t[0]
            t[0] += float(serve.LIMITS["pilot_minutes"]) * 60 + 1
            st, _ = self.tab("GET", "/pilot/" + o["code"])
            self.assertEqual(st, 404)
        finally:
            serve.PILOTS.clock = saved


if __name__ == "__main__":
    unittest.main()
