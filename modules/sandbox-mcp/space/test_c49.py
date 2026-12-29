# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The C49 audit's guard bypasses, one test each (Antigravity, 2026-12-28, master b61a2a29; report in the team folder,
Discussions/2026-12-28-c49-sandbox-mcp-audit-antigravity-derpy.md). Each test failed on that master and passes now.

    python -m unittest modules/sandbox-mcp/space/test_c49.py
"""
import json
import os
import socket
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gateway  # noqa: E402
serve = gateway.serve

FORWARDED = []


class FakeModel(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.reply({"data": [{"id": "qwen3-1.7b"}]})

    def do_POST(self):
        FORWARDED.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.reply({"choices": [{"message": {"role": "assistant", "content": "ok"}}]})

    def reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def start(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def raw(port, head, body=b""):
    """Send a hand-written request (urllib won't send a negative Content-Length); the status, or 0 if the
    connection was dropped with no reply."""
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall(head.encode() + b"\r\n" + body)
    try:
        s.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    data = b""
    try:
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    except OSError:
        pass
    s.close()
    try:
        return int(data.split(b" ", 2)[1]) if data else 0
    except (IndexError, ValueError):
        return 0


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = start(FakeModel)
        cls.lim = gateway.Limiter(3)
        cls.boxes = serve.Sandboxes()
        page = gateway.first_visit("<html><head></head><body></body></html>")
        cls.gw = start(gateway.make_handler(cls.boxes, cls.lim, page, "http://127.0.0.1:%d" % cls.model.server_port))
        cls.port = cls.gw.server_port
        cls.url = "http://127.0.0.1:%d" % cls.port

    def req(self, path, body=None, headers=None, method=None, data=None):
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        d = data if data is not None else (None if body is None else json.dumps(body).encode())
        r = urllib.request.Request(self.url + path, data=d, headers=h, method=method or ("GET" if d is None else "POST"))
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                b = x.read()
                return x.status, (json.loads(b) if b else None), x.headers
        except urllib.error.HTTPError as e:
            b = e.read()
            try:
                return e.code, json.loads(b), e.headers
            except ValueError:
                return e.code, None, e.headers

    def mcp(self, body, sid=None, headers=None):
        h = dict(headers or {})
        if sid:
            h["Mcp-Session-Id"] = sid
        return self.req("/mcp", body, h)

    def session(self, who="198.51.100.7"):
        st, _, h = self.mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, headers={"X-Forwarded-For": who})
        self.assertEqual(st, 200)
        return h.get("Mcp-Session-Id")

    def tool(self, sid, name, args):
        return self.mcp({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": name, "arguments": args}}, sid)


class F01_ContentLength(Base):
    big = b'{"jsonrpc":"2.0","id":1,"method":"ping","pad":"' + b"x" * 300000 + b'"}'

    def test_negative_length_is_refused_on_mcp(self):
        self.assertEqual(raw(self.port, "POST /mcp HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: -1\r\n", self.big), 400)

    def test_negative_length_is_refused_on_v1(self):
        self.assertEqual(raw(self.port, "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: -1\r\n", self.big), 400)

    def test_non_number_length_gets_an_answer_not_a_dropped_connection(self):
        for path in ("/mcp", "/v1/chat/completions"):
            self.assertEqual(raw(self.port, "POST %s HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: abc\r\n" % path, b"{}"), 400, path)

    def test_chunked_bodies_are_refused(self):
        self.assertEqual(raw(self.port, "POST /mcp HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n", b"2\r\n{}\r\n0\r\n\r\n"), 411)


class F02_ModelCaps(Base):
    def ask(self, extra, who):
        FORWARDED.clear()
        b = {"messages": [{"role": "user", "content": "hi"}]}
        b.update(extra)
        return self.req("/v1/chat/completions", b, {"X-Forwarded-For": who})

    def test_negative_or_non_number_max_tokens_is_refused(self):
        for i, v in enumerate((-1, 0, "abc", 1.5, True)):
            st, _, _ = self.ask({"max_tokens": v}, "192.0.2.%d" % (10 + i))
            self.assertEqual(st, 400, v)
            self.assertEqual(FORWARDED, [], v)

    def test_only_listed_fields_reach_the_model_and_tokens_are_capped(self):
        st, _, _ = self.ask({"n_predict": -1, "max_completion_tokens": 8192, "n": 50, "grammar": "root ::= x", "temperature": 0}, "192.0.2.30")
        self.assertEqual(st, 200)
        sent = FORWARDED[-1]
        for k in ("n_predict", "max_completion_tokens", "n", "grammar"):
            self.assertNotIn(k, sent)
        self.assertEqual(sent["max_tokens"], int(gateway.S["max_tokens"]))
        self.assertEqual(sent["temperature"], 0)
        self.assertIs(sent["stream"], False)

    def test_messages_must_be_a_list(self):
        FORWARDED.clear()
        st, _, _ = self.req("/v1/chat/completions", {"messages": "hi"}, {"X-Forwarded-For": "192.0.2.31"})
        self.assertEqual(st, 400)


class F03_Visitor(Base):
    def test_rotating_the_leftmost_forwarded_address_does_not_reset_the_limit(self):
        codes = [self.req("/v1/chat/completions", {"messages": []}, {"X-Forwarded-For": "spoof-%d, 203.0.113.55" % i})[0]
                 for i in range(6)]
        self.assertEqual(codes[:3], [200, 200, 200])
        self.assertEqual(codes[3:], [429, 429, 429])

    def test_health_shows_whom_the_limits_count(self):
        st, body, _ = self.req("/health", headers={"X-Forwarded-For": "made-up, 203.0.113.80"})
        self.assertEqual(body["you"], "203.0.113.80")

    def test_the_limiter_forgets_quiet_visitors(self):
        clock = Clock()
        lim = gateway.Limiter(3, clock)
        for i in range(50):
            lim.ok("v%d" % i)
        clock.t = 1000
        lim.ok("late")
        self.assertEqual(set(lim.seen), {"late"})

    def test_the_limiter_never_holds_more_than_its_row_says(self):
        lim = gateway.Limiter(3)
        for i in range(int(gateway.S["limiter_max_keys"]) + 50):
            lim.ok("v%d" % i)
        self.assertLessEqual(len(lim.seen), int(gateway.S["limiter_max_keys"]))


class F04_Origin(Base):
    def test_a_web_page_elsewhere_cannot_post_to_the_model(self):
        FORWARDED.clear()
        st, _, _ = self.req("/v1/chat/completions", data=b'{"messages":[]}',
                            headers={"Origin": "https://evil.example", "Content-Type": "text/plain", "X-Forwarded-For": "192.0.2.40"})
        self.assertIn(st, (403, 415))
        st, _, _ = self.req("/v1/chat/completions", {"messages": []}, {"Origin": "https://evil.example", "X-Forwarded-For": "192.0.2.41"})
        self.assertEqual(st, 403)
        self.assertEqual(FORWARDED, [])

    def test_text_plain_without_origin_is_refused(self):
        st, _, _ = self.req("/v1/chat/completions", data=b'{"messages":[]}', headers={"Content-Type": "text/plain", "X-Forwarded-For": "192.0.2.42"})
        self.assertEqual(st, 415)

    def test_rebinding_host_cannot_read_models(self):
        st, _, _ = self.req("/v1/models", headers={"Origin": "https://evil.example", "Host": "rebind.evil.example:7860"})
        self.assertEqual(st, 403)

    def test_studio_on_its_own_origin_still_works(self):
        host = "127.0.0.1:%d" % self.port
        st, _, _ = self.req("/v1/chat/completions", {"messages": []}, {"Origin": "http://" + host, "X-Forwarded-For": "192.0.2.43"})
        self.assertEqual(st, 200)
        st, _, _ = self.req("/v1/chat/completions", {"messages": []},
                            {"Origin": "https://" + host, "X-Forwarded-Proto": "https", "X-Forwarded-For": "192.0.2.44"})
        self.assertEqual(st, 200)


class F05_Sessions(unittest.TestCase):
    def setUp(self):
        self.keep = dict(serve.LIMITS)
        serve.LIMITS.update(max_sessions="5", evict_idle_minutes="5", new_sessions_per_minute="3")
        self.clock = Clock()
        self.boxes = serve.Sandboxes(self.clock)

    def tearDown(self):
        serve.LIMITS.clear()
        serve.LIMITS.update(self.keep)

    def test_using_the_oldest_session_at_the_cap_does_not_evict_it(self):
        sids = []
        for i in range(5):
            self.clock.t = i
            sids.append(self.boxes.new("v%d" % i))
        self.assertIsNotNone(self.boxes.get(sids[0]))
        self.assertEqual(len(self.boxes.s), 5)

    def test_a_flood_of_new_sessions_cannot_evict_active_visitors(self):
        victim = self.boxes.new("victim")
        got = []
        for i in range(30):
            self.clock.t = 10 + i
            got.append(self.boxes.new("flood-%d" % (i % 10)))
        self.assertIsNotNone(self.boxes.get(victim))
        self.assertIn(self.boxes.FULL, got)

    def test_one_visitor_cannot_open_sessions_without_limit(self):
        got = [self.boxes.new("one") for _ in range(5)]
        self.assertEqual(got[3:], [self.boxes.TOO_MANY] * 2)
        self.assertIsNotNone(self.boxes.get(got[0]))

    def test_idle_sessions_still_make_room(self):
        old = self.boxes.new("a")
        for i in range(4):
            self.boxes.new("b%d" % i)
        self.clock.t = 6 * 60
        self.assertIsNotNone(self.boxes.get(self.boxes.new("c")))
        self.assertIsNone(self.boxes.get(old))


class F05_OverHTTP(Base):
    def test_an_initialize_flood_from_one_address_gets_429(self):
        codes = [self.mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                          headers={"X-Forwarded-For": "198.51.100.99"})[0] for _ in range(int(serve.LIMITS["new_sessions_per_minute"]) + 2)]
        self.assertEqual(codes[-1], 429)


class F06_F07_Tools(Base):
    def test_one_session_has_a_row_ceiling(self):
        sid = self.session("198.51.100.60")
        cap, per = int(serve.LIMITS["max_rows_per_session"]), int(serve.LIMITS["max_rows_per_stage"])
        refused = None
        for b in range(cap // per + 2):
            rows = [{"source_row": str(i), "entity": "e:%d" % i, "attr": "a", "value": "v", "source": "s"} for i in range(per)]
            st, body, _ = self.tool(sid, "stage_rows", {"batch": "b%d" % b, "rows": rows})
            self.assertEqual(st, 200)
            if body["result"]["isError"]:
                refused = b
                break
        self.assertEqual(refused, cap // per)

    def test_malformed_calls_get_answers_not_dropped_connections(self):
        sid = self.session("198.51.100.61")
        cases = [
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": "stage_rows"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "show", "arguments": ["approved"]}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "stage_rows", "arguments": {"batch": ["x"], "rows": [{"source_row": "1"}]}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "stage_rows", "arguments": {"batch": "x", "rows": [{"entity": "e:1"}]}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "approve", "arguments": {"entity": ["e"], "decision": "D"}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "receipts", "arguments": {"run": ["r"]}}},
        ]
        for c in cases:
            st, body, _ = self.mcp(c, sid)
            self.assertEqual(st, 200, c)
            self.assertTrue(body.get("error") or body["result"]["isError"], c)

    def test_approved_must_be_a_real_boolean(self):
        sid = self.session("198.51.100.62")
        st, body, _ = self.tool(sid, "show", {"approved": "false"})
        self.assertTrue(body["result"]["isError"])
        self.assertIn("boolean", body["result"]["content"][0]["text"])
        st, body, _ = self.tool(sid, "show", {"approved": False})
        self.assertFalse(body["result"]["isError"])


class F08_F09_Hygiene(unittest.TestCase):
    def test_mutations_proposals_and_runs_are_never_served(self):
        for p in ("/snap/mutations.js", "/suite/proposals/b3/verify_b3.js", "/voice/mutate.csv", "/suite/runs/a.json"):
            self.assertIsNone(gateway.app_file(p), p)

    def test_site_build_skips_mutation_files_too(self):
        sys.path.insert(0, os.path.join(gateway.ROOT, "site"))
        import build_site
        import shutil
        skipped = shutil.ignore_patterns(*build_site.SKIP)(".", ["mutations.js", "mutations_pull.js", "verify_b3.js", "ok.js"])
        self.assertEqual(set(skipped), {"mutations.js", "mutations_pull.js", "verify_b3.js"})

    def test_app_code_is_not_writable_by_the_runtime_user(self):
        with open(os.path.join(HERE, "Dockerfile"), encoding="utf-8") as fh:
            df = fh.read()
        for line in df.splitlines():
            if line.startswith("COPY "):
                self.assertNotIn("--chown=1000", line, line)

    def test_no_model_file_means_no_unchecked_download(self):
        m = gateway.Model("llama-server")
        self.assertIsNone(m.args())   # no baked, hash-checked file on a test box
