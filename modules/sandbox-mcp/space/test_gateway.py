# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The Space's one door, with a stand-in model: Studio's first-visit pick, /mcp, /v1 caps and limits, no model.

    python -m unittest modules/sandbox-mcp/space/test_gateway.py
"""
import json
import os
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gateway  # noqa: E402

SEEN = []


class FakeModel(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply({"data": [{"id": "qwen3-1.7b"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(body)
        if body["messages"][-1]["content"] == "slow":
            time.sleep(1.5)
        self.reply({"choices": [{"message": {"role": "assistant", "content": "{\"ok\": true}"}}]})


def serve(handler, threaded=True):
    srv = (ThreadingHTTPServer if threaded else HTTPServer)(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class Gateway(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = serve(FakeModel)
        page = gateway.first_visit("<html><head><title>Studio</title></head><body>studio</body></html>")
        cls.lim = gateway.Limiter(3)
        cls.gw = serve(gateway.make_handler(gateway.serve.Sandboxes(), cls.lim, page, "http://127.0.0.1:%d" % cls.model.server_port))
        cls.bare = serve(gateway.make_handler(gateway.serve.Sandboxes(), gateway.Limiter(3), page, None))
        cls.url = "http://127.0.0.1:%d" % cls.gw.server_port

    def req(self, path, body=None, base=None, headers=None):
        h = {"Content-Type": "application/json", "X-Forwarded-For": "203.0.113.%d" % (hash(self._testMethodName) % 200)}
        h.update(headers or {})
        r = urllib.request.Request((base or self.url) + path, data=None if body is None else json.dumps(body).encode(), headers=h,
                                   method="GET" if body is None else "POST")
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                return x.status, x.read().decode(), x.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), e.headers

    def test_studio_first_visit_picks_this_model(self):
        st, page, h = self.req("/")
        self.assertEqual(st, 200)
        self.assertIn("text/html", h["Content-Type"])
        self.assertIn("location.origin+'/v1'", page)
        self.assertIn("if(!localStorage.getItem('derpybase.ai'))", page)   # a visitor's own choice wins
        self.assertLess(page.index("derpybase.ai"), page.index("<title>"))

    def test_mcp_is_the_sandbox(self):
        st, body, h = self.req("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["result"]["serverInfo"]["name"], "derpybase-sandbox")
        sid = h["Mcp-Session-Id"]
        st, body, _ = self.req("/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "load_example", "arguments": {}}},
                               headers={"Mcp-Session-Id": sid})
        self.assertFalse(json.loads(body)["result"]["isError"], body)

    def test_first_visit_picks_the_first_provider_row_the_page_has(self):
        self.assertIn('"provider": "site"', gateway.first_visit('<head></head><script>X={"id": "site"}</script>'))
        self.assertIn('"provider": "custom"', gateway.first_visit('<head></head><script>X={"id": "custom"}</script>'))

    def test_studio_links_open_here_and_unknown_paths_are_friendly(self):
        for name in sorted(gateway.PAGES):
            st, body, h = self.req("/" + name)
            self.assertEqual(st, 200, name)
            self.assertIn("text/html", h["Content-Type"])
        for path in ("/nope.html", "/../serve.py", "/semantic-layer/ux/app.html"):
            st, body, _ = self.req(path)
            self.assertEqual(st, 404, path)
            self.assertIn("Nothing at this address", body)
        self.assertEqual(self.req("/mcp")[0], 405)   # the MCP endpoint still answers as itself

    def test_model_is_capped(self):
        SEEN.clear()
        st, body, _ = self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}], "max_tokens": 99999, "stream": True})
        self.assertEqual(st, 200, body)
        self.assertEqual(SEEN[-1]["max_tokens"], int(gateway.S["max_tokens"]))
        self.assertFalse(SEEN[-1]["stream"])
        self.assertEqual(self.req("/v1/models")[0], 200)

    def test_asks_per_minute_per_visitor(self):
        codes = [self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})[0] for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        other = self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]}, headers={"X-Forwarded-For": "198.51.100.9"})
        self.assertEqual(other[0], 200)

    def test_a_slow_model_does_not_hold_the_door(self):
        t = threading.Thread(target=self.req, args=("/v1/chat/completions", {"messages": [{"role": "user", "content": "slow"}]}),
                             kwargs={"headers": {"X-Forwarded-For": "198.51.100.77"}})
        t.start()
        time.sleep(0.2)
        t0 = time.monotonic()
        self.assertEqual(self.req("/")[0], 200)
        self.assertLess(time.monotonic() - t0, 1.0)
        t.join()

    def test_no_model_answers_503_so_studio_falls_back(self):
        st, body, _ = self.req("/v1/chat/completions", {"messages": []}, base="http://127.0.0.1:%d" % self.bare.server_port)
        self.assertEqual(st, 503)
        self.assertIn("fall", body)


if __name__ == "__main__":
    unittest.main()
