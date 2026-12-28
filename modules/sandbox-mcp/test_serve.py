# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The sandbox MCP server over real HTTP: the handshake, tools from rows, the kernel round trip, isolation, limits.

    python -m unittest modules/sandbox-mcp/test_serve.py
"""
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "testkit"))
from http_stub import raw_status  # noqa: E402


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


class Sandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clock = Clock()
        cls.boxes = serve.Sandboxes(cls.clock)
        cls.srv = HTTPServer(("127.0.0.1", 0), serve.make_handler(cls.boxes))
        cls.url = "http://127.0.0.1:%d/mcp" % cls.srv.server_port
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def post(self, body, sid=None, headers=None, raw=None):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if sid:
            h["Mcp-Session-Id"] = sid
        h.update(headers or {})
        req = urllib.request.Request(self.url, data=raw if raw is not None else json.dumps(body).encode(), headers=h, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                data = r.read()
                return r.status, (json.loads(data) if data else None), r.headers.get("Mcp-Session-Id")
        except urllib.error.HTTPError as e:
            data = e.read()
            return e.code, (json.loads(data) if data else None), None

    def start(self):
        st, body, sid = self.post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": serve.PROTOCOL, "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}})
        self.assertEqual(st, 200)
        self.assertTrue(sid)
        st, _, _ = self.post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
        self.assertEqual(st, 202)
        return sid, body

    def call(self, sid, name, args=None):
        st, body, _ = self.post({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}, sid)
        self.assertEqual(st, 200)
        r = body["result"]
        return r["isError"], (r["structuredContent"]["result"] if not r["isError"] else r["content"][0]["text"])

    def test_handshake_names_the_sandbox(self):
        _, body = self.start()
        self.assertEqual(body["result"]["serverInfo"]["name"], "derpybase-sandbox")
        self.assertIn("sandbox", body["result"]["instructions"])

    def test_tools_are_the_rows(self):
        sid, _ = self.start()
        _, body, _ = self.post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
        tools = body["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], [r["name"] for r in serve.TOOLS])
        ro = {t["name"]: t["annotations"]["readOnlyHint"] for t in tools}
        self.assertEqual(ro, {r["name"]: r["read_only"] == "yes" for r in serve.TOOLS})
        self.assertTrue(ro["show"] and ro["holds"] and not ro["approve"] and not ro["stage_rows"])
        stage = next(t for t in tools if t["name"] == "stage_rows")["inputSchema"]
        self.assertEqual(stage["required"], ["batch", "rows"])

    def test_example_round_trip_through_the_kernel(self):
        sid, _ = self.start()
        err, out = self.call(sid, "load_example")
        self.assertFalse(err, out)
        self.assertEqual(len(out["admitted"]), 2)
        err, vals = self.call(sid, "show")
        self.assertFalse(err)
        self.assertTrue(any(v["entity"] == "cust:aster" for v in vals))
        err, run = self.call(sid, "receipts", {"run": out["admitted"][1]["run"]})
        self.assertFalse(err)
        self.assertTrue(run)
        err, holds = self.call(sid, "holds")
        self.assertFalse(err)
        paused = [h for h in holds if h["value"] == "PAUSED"]
        self.assertEqual(len(paused), 1, holds)
        self.assertEqual(paused[0]["declared"]["allowed"], "OPEN|CLOSED")   # the domain comes with the hold

    def test_stage_admit_approve(self):
        sid, _ = self.start()
        self.call(sid, "load_example")   # the dictionary defines the terms the gate checks against
        err, out = self.call(sid, "stage_rows", {"batch": "mine", "rows": [
            {"source_row": "m1", "entity": "cust:willow", "attr": "customer_name", "value": "Willow Co", "source": "visitor", "origin": "inferred"}]})
        self.assertFalse(err, out)
        err, r = self.call(sid, "admit", {"batch": "mine"})
        self.assertFalse(err, r)
        self.assertEqual(r["admitted"], 1)
        err, a = self.call(sid, "approve", {"entity": "cust:willow", "decision": "D-1"})
        self.assertFalse(err, a)
        vals = self.call(sid, "show")[1]
        self.assertEqual([v["approval"] for v in vals if v["entity"] == "cust:willow"], ["approved"])

    def test_each_conversation_has_its_own_store(self):
        a, _ = self.start()
        b, _ = self.start()
        self.call(a, "load_example")
        self.assertTrue(self.call(a, "show")[1])
        self.assertEqual(self.call(b, "show")[1], [])

    def test_refusals_are_tool_errors_not_crashes(self):
        sid, _ = self.start()
        self.assertTrue(self.call(sid, "admit", {"batch": "nothing-staged"})[0])
        self.assertTrue(self.call(sid, "stage_rows", {"batch": "x", "rows": [{"entity": "e", "nope": 1}]})[0])
        self.assertTrue(self.call(sid, "show", {"valid_on": "2026-01-01"})[0])
        self.assertTrue(self.call(sid, "no_such_tool")[0])
        self.assertTrue(self.call(sid, "holds", {"extra": 1})[0])
        self.assertTrue(self.call(sid, "stage_rows", {"batch": "x"})[0])

    def test_row_limit(self):
        sid, _ = self.start()
        n = int(serve.LIMITS["max_rows_per_stage"]) + 1
        err, msg = self.call(sid, "stage_rows", {"batch": "big", "rows": [{"source_row": str(i), "entity": "e", "attr": "a", "source": "s"} for i in range(n)]})
        self.assertTrue(err)
        self.assertIn("at most", msg)

    def test_body_limit(self):
        sid, _ = self.start()
        st, _, _ = self.post(None, sid, raw=b" " * (int(serve.LIMITS["max_body_kb"]) * 1024 + 1))
        self.assertEqual(st, 413)

    def test_audit3_negative_or_bad_content_length_is_refused(self):
        for n in ("-1", "-99999", "abc"):
            self.assertIn(" 400", raw_status(self.srv.server_port, "POST", "/mcp",
                                             {"Content-Type": "application/json", "Content-Length": n}), n)

    def test_unknown_session_and_origin(self):
        st, body, _ = self.post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}, "not-a-session")
        self.assertEqual(st, 404)
        st, _, _ = self.post({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(st, 403)

    def test_audit3_get_never_evicts_the_session_it_fetches(self):
        """AG-P1-04: at capacity, get() swept with >= before refreshing, so reading the oldest session dropped it."""
        old = dict(serve.LIMITS)
        serve.LIMITS["max_sessions"] = "3"
        try:
            clock = Clock()
            boxes = serve.Sandboxes(clock)
            sids = []
            for i in range(3):
                clock.t = float(i)
                sids.append(boxes.new())
            clock.t = 10.0
            self.assertIsNotNone(boxes.get(sids[0]))            # the oldest, fetched at capacity, survives
            self.assertEqual(len(boxes.s), 3)
            clock.t = 11.0
            boxes.new()                                          # a fourth: the least recently used (sids[1]) goes
            self.assertIn(sids[0], boxes.s)
            self.assertNotIn(sids[1], boxes.s)
            self.assertEqual(len(boxes.s), 3)
            clock.t = 11.0 + float(serve.LIMITS["session_minutes"]) * 60 + 1
            self.assertIsNone(boxes.get(sids[0]))               # idle past its time: gone, not refreshed back
        finally:
            serve.LIMITS.clear()
            serve.LIMITS.update(old)

    def test_audit3_per_session_batch_and_row_caps(self):
        """AG-P1-04: each sandbox takes a bounded number of batches and rows (rows/limits.csv), so one session
        can't grow without end."""
        self.assertIn("max_batches_per_session", serve.LIMITS)
        self.assertIn("max_rows_per_session", serve.LIMITS)
        old = dict(serve.LIMITS)
        serve.LIMITS.update(max_batches_per_session="2", max_rows_per_session="5")
        try:
            sid, _ = self.start()
            row = lambda i: {"source_row": str(i), "entity": "e:%d" % i, "attr": "a", "value": "v", "source": "s"}  # noqa: E731
            self.assertFalse(self.call(sid, "stage_rows", {"batch": "b1", "rows": [row(1), row(2)]})[0])
            self.assertFalse(self.call(sid, "stage_rows", {"batch": "b2", "rows": [row(3)]})[0])
            err, msg = self.call(sid, "stage_rows", {"batch": "b3", "rows": [row(4)]})
            self.assertTrue(err)
            self.assertIn("at most 2 batches", msg)
            err, msg = self.call(sid, "stage_rows", {"batch": "b2", "rows": [row(5), row(6), row(7)]})
            self.assertTrue(err)
            self.assertIn("at most 5 rows", msg)
            self.assertFalse(self.call(sid, "stage_rows", {"batch": "b2", "rows": [row(5), row(6)]})[0])
        finally:
            serve.LIMITS.clear()
            serve.LIMITS.update(old)

    def test_idle_sandboxes_expire(self):
        sid, _ = self.start()
        self.clock.t += float(serve.LIMITS["session_minutes"]) * 60 + 1
        st, _, _ = self.post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}, sid)
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()
