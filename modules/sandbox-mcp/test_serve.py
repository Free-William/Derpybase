# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The sandbox MCP server over real HTTP: the handshake, tools from rows, the kernel round trip, isolation, limits.

    python -m unittest modules/sandbox-mcp/test_serve.py
"""
import json
import os
import socket
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402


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

    def test_unknown_session_and_origin(self):
        st, body, _ = self.post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}, "not-a-session")
        self.assertEqual(st, 404)
        st, _, _ = self.post({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(st, 403)

    def test_idle_sandboxes_expire(self):
        sid, _ = self.start()
        self.clock.t += float(serve.LIMITS["session_minutes"]) * 60 + 1
        st, _, _ = self.post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}, sid)
        self.assertEqual(st, 404)

    def raw_http(self, payload):
        with socket.create_connection(("127.0.0.1", self.srv.server_port), timeout=5) as s:
            s.sendall(payload)
            s.shutdown(socket.SHUT_WR)
            chunks = []
            while True:
                d = s.recv(4096)
                if not d:
                    break
                chunks.append(d)
            return b"".join(chunks).decode("latin1", "replace")

    def test_content_length_and_transfer_encoding_hardening(self):
        big = b'{"jsonrpc":"2.0","id":1,"method":"initialize","p":"' + b"A" * (300 * 1024) + b'"}'
        for hdr, body in (
            (b"Content-Length: -1\r\n", big),
            (b"Content-Length: abc\r\n", b"{}"),
            (b"Content-Length: 1_0\r\n", b"0123456789"),
            (b"Content-Length: 47\r\nContent-Length: 99\r\n", b'{"jsonrpc":"2.0","id":1,"method":"initialize"} '),
            (b"Transfer-Encoding: chunked\r\n", b"0\r\n\r\n"),
        ):
            resp = self.raw_http(b"POST /mcp HTTP/1.1\r\nHost: 127.0.0.1\r\n" + hdr + b"Connection: close\r\n\r\n" + body)
            self.assertIn("400", resp.splitlines()[0], (hdr, resp[:120]))

    def test_malformed_jsonrpc_nan_and_empty_origin_refused(self):
        sid, _ = self.start()
        # Non-standard JSON NaN/Infinity rejected
        st, _, _ = self.post(None, sid, raw=b'{"jsonrpc":"2.0","id":NaN,"method":"tools/list"}')
        self.assertEqual(st, 400)
        # Non-string method / invalid id rejected
        st, _, _ = self.post({"jsonrpc": "2.0", "id": 1, "method": ["tools/list"]}, sid)
        self.assertEqual(st, 400)
        st, _, _ = self.post({"jsonrpc": "2.0", "id": {"bad": 1}, "method": "tools/list"}, sid)
        self.assertEqual(st, 400)
        # Malformed params/arguments/types never crash handler
        st, body, _ = self.post({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": [1, 2]}, sid)
        self.assertEqual(st, 200)
        self.assertEqual(body["error"]["code"], -32602)
        st, body, _ = self.post({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                 "params": {"name": "about", "arguments": [1]}}, sid)
        self.assertEqual(st, 200)
        self.assertTrue(body["result"]["isError"])
        err, msg = self.call(sid, "admit", {"batch": ["not-a-str"]})
        self.assertTrue(err)
        self.assertIn("string", msg)
        # Empty Origin header is refused (403)
        resp = self.raw_http(b"POST /mcp HTTP/1.1\r\nHost: 127.0.0.1\r\nOrigin: \r\nContent-Length: 46\r\n"
                             b"Connection: close\r\n\r\n" + b'{"jsonrpc":"2.0","id":1,"method":"initialize"}')
        self.assertIn("403", resp.splitlines()[0])
        self.assertIn("X-Content-Type-Options: nosniff", resp)

    def test_stage_validation_origin_and_session_caps(self):
        sid, _ = self.start()
        self.call(sid, "load_example")
        # Missing required NOT NULL columns refused cleanly (no IntegrityError)
        err, msg = self.call(sid, "stage_rows", {"batch": "b1", "rows": [{"value": "x"}]})
        self.assertTrue(err)
        self.assertIn("missing required", msg)
        # Non-scalar row field refused cleanly
        err, msg = self.call(sid, "stage_rows", {"batch": "b2", "rows": [
            {"source_row": "1", "entity": {"x": 1}, "attr": "a", "source": "s"}]})
        self.assertTrue(err)
        self.assertIn("scalar", msg)
        # Unknown origin refused at stage_rows (never crashes admit with CHECK constraint)
        err, msg = self.call(sid, "stage_rows", {"batch": "b3", "rows": [
            {"source_row": "1", "entity": "cust:z", "attr": "customer_name", "value": "Z", "source": "s", "origin": "EVIL"}]})
        self.assertTrue(err)
        self.assertIn("unknown origin", msg)
        # Session total row cap enforced across batches
        old_max = serve.LIMITS["max_rows_per_session"]
        serve.LIMITS["max_rows_per_session"] = "60"
        try:
            sid2, _ = self.start()
            rows35 = [{"source_row": str(i), "entity": "e", "attr": "a", "source": "s"} for i in range(35)]
            self.assertFalse(self.call(sid2, "stage_rows", {"batch": "p1", "rows": rows35})[0])
            err, msg = self.call(sid2, "stage_rows", {"batch": "p2", "rows": rows35})
            self.assertTrue(err)
            self.assertIn("per session", msg)
        finally:
            serve.LIMITS["max_rows_per_session"] = old_max
        # Session admission-run cap enforced against repeated empty admits
        old_rcpt = serve.LIMITS["max_receipts_per_session"]
        serve.LIMITS["max_receipts_per_session"] = "3"
        try:
            sid3, _ = self.start()
            for i in range(3):
                self.assertTrue(self.call(sid3, "admit", {"batch": "empty_%d" % i})[0])
            err, msg = self.call(sid3, "admit", {"batch": "empty_3"})
            self.assertTrue(err)
            self.assertIn("admission runs per session", msg)
        finally:
            serve.LIMITS["max_receipts_per_session"] = old_rcpt

    def test_max_sessions_get_does_not_evict_self(self):
        old = serve.LIMITS["max_sessions"]
        serve.LIMITS["max_sessions"] = "2"
        try:
            clk = Clock()
            b = serve.Sandboxes(clk)
            s1 = b.new()
            clk.t += 1
            s2 = b.new()
            clk.t += 1
            # Both sessions must remain accessible at exactly max_sessions
            self.assertIsNotNone(b.get(s1))
            self.assertIsNotNone(b.get(s2))
            clk.t += 1
            s3 = b.new()
            self.assertIsNotNone(b.get(s3))
            self.assertEqual(len(b.s), 2)
        finally:
            serve.LIMITS["max_sessions"] = old


if __name__ == "__main__":
    unittest.main()
