# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The Space's one door, with a stand-in model: Studio's first-visit pick, /mcp, /v1 caps and limits, no model.

    python -m unittest modules/sandbox-mcp/space/test_gateway.py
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gateway  # noqa: E402

SEEN = []
SEEN_PATHS = []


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
        SEEN_PATHS.append(self.path)
        self.reply({"data": [{"id": "qwen3-1.7b"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(body)
        if body.get("messages") and body["messages"][-1].get("content") == "slow":
            time.sleep(1.5)
        if body.get("messages") and body["messages"][-1].get("content") == "bad_json":
            data = b"<<<NOT JSON>>>"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if body.get("messages") and body["messages"][-1].get("content") == "redirect":
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1:9/ssrf")
            self.end_headers()
            return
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

    def test_v1_sanitizes_knobs_rejects_bad_tokens_and_nan(self):
        SEEN.clear()
        # Negative, zero, bool, non-int max_tokens/max_completion_tokens refused
        for bad in ({"messages": [], "max_tokens": -1}, {"messages": [], "max_tokens": 0},
                    {"messages": [], "max_tokens": True}, {"messages": [], "max_tokens": "10"},
                    {"messages": [], "max_tokens": 10, "max_completion_tokens": -1},
                    {"messages": [], "temperature": 9.0}, {"messages": [], "top_p": 0},
                    {"messages": [], "response_format": {"type": "json_schema", "json_schema": {}}},
                    {"messages": ["not-a-dict"]}):
            st, _, _ = self.req("/v1/chat/completions", bad, headers={"X-Forwarded-For": "198.51.100.81"})
            self.assertEqual(st, 400, bad)
        # llama-server internals stripped; max_tokens/n_predict/n/stream/cache_prompt forced
        st, body, _ = self.req("/v1/chat/completions", {
            "messages": [{"role": "user", "content": "hi"}],
            "max_completion_tokens": 5000, "n_predict": -1, "n": 50,
            "cache_prompt": True, "slot_id": 0, "grammar": "root ::= 'a'*",
            "response_format": {"type": "json_object"},
        }, headers={"X-Forwarded-For": "198.51.100.82"})
        self.assertEqual(st, 200, body)
        fwd = SEEN[-1]
        self.assertEqual(fwd["max_tokens"], int(gateway.S["max_tokens"]))
        self.assertEqual(fwd["n_predict"], int(gateway.S["max_tokens"]))
        self.assertEqual(fwd["n"], 1)
        self.assertFalse(fwd["stream"])
        self.assertFalse(fwd["cache_prompt"])
        for stripped in ("slot_id", "grammar", "max_completion_tokens"):
            self.assertNotIn(stripped, fwd)
        # NaN JSON rejected
        req = urllib.request.Request(self.url + "/v1/chat/completions",
                                     data=b'{"messages":[],"temperature":NaN}',
                                     headers={"Content-Type": "application/json", "X-Forwarded-For": "198.51.100.83"},
                                     method="POST")
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(e.exception.code, 400)

    def test_v1_origin_xff_spoofing_and_limiter_bounds(self):
        # Cross-origin and null/empty Origin refused on /v1/chat/completions
        for bad_origin in ("https://evil.example", "null", "", "http://127.0.0.1:%d/path" % self.gw.server_port):
            st, _, _ = self.req("/v1/chat/completions", {"messages": []},
                                headers={"Origin": bad_origin, "X-Forwarded-For": "198.51.100.84"})
            self.assertEqual(st, 403, bad_origin)
        # Same-origin Host matches
        st, _, h = self.req("/v1/chat/completions", {"messages": []},
                            headers={"Origin": "http://127.0.0.1:%d" % self.gw.server_port,
                                     "X-Forwarded-For": "198.51.100.85"})
        self.assertEqual(st, 200)
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        # Spoofing leftmost X-Forwarded-For does NOT bypass asks_per_minute
        codes = [self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]},
                          headers={"X-Forwarded-For": "10.0.0.%d, 198.51.100.86" % i})[0] for i in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        # Limiter bounds key growth
        lim = gateway.Limiter(3, max_keys=20)
        for i in range(60):
            lim.ok("10.0.0.%d" % i)
        self.assertLessEqual(len(lim.seen), 20)

    def test_upstream_hardening_proxy_redirect_bad_json_and_headers(self):
        # Upstream invalid JSON and 302 redirect return clean 502 (never crash or follow redirect)
        st, _, _ = self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "bad_json"}]},
                            headers={"X-Forwarded-For": "198.51.100.87"})
        self.assertEqual(st, 502)
        st, _, _ = self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "redirect"}]},
                            headers={"X-Forwarded-For": "198.51.100.88"})
        self.assertEqual(st, 502)
        # Ambient HTTP_PROXY must not hijack gateway's own loopback forward(); query strings stripped
        SEEN_PATHS.clear()
        old_p, old_np = os.environ.get("HTTP_PROXY"), os.environ.get("NO_PROXY")
        os.environ["HTTP_PROXY"] = "http://127.0.0.1:9"
        os.environ.pop("NO_PROXY", None)
        try:
            with socket.create_connection(("127.0.0.1", self.gw.server_port), timeout=5) as s:
                s.sendall(b"GET /v1/models?ignore=1 HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
                resp = s.recv(4096).decode("latin1", "replace")
            self.assertIn("200 OK", resp.splitlines()[0], resp[:120])
            self.assertIn("X-Content-Type-Options: nosniff", resp)
            self.assertEqual(SEEN_PATHS[-1], "/v1/models")
        finally:
            if old_p is None:
                os.environ.pop("HTTP_PROXY", None)
            else:
                os.environ["HTTP_PROXY"] = old_p
            if old_np is not None:
                os.environ["NO_PROXY"] = old_np
        # Concurrency cap (max_inflight) sheds excess slow /v1 requests with 503
        old_inf = gateway.S.get("max_inflight")
        gateway.S["max_inflight"] = "1"
        try:
            capped_gw = serve(gateway.make_handler(gateway.serve.Sandboxes(), gateway.Limiter(10), "<html></html>",
                                                   "http://127.0.0.1:%d" % self.model.server_port))
            base = "http://127.0.0.1:%d" % capped_gw.server_port
            t = threading.Thread(target=self.req, args=("/v1/chat/completions", {"messages": [{"role": "user", "content": "slow"}]}),
                                 kwargs={"base": base, "headers": {"X-Forwarded-For": "198.51.100.90"}})
            t.start()
            time.sleep(0.2)
            st_busy, bd_busy, _ = self.req("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]},
                                           base=base, headers={"X-Forwarded-For": "198.51.100.91"})
            self.assertEqual(st_busy, 503, bd_busy)
            self.assertIn("busy", bd_busy)
            t.join()
            capped_gw.shutdown()
        finally:
            if old_inf is None:
                gateway.S.pop("max_inflight", None)
            else:
                gateway.S["max_inflight"] = old_inf
        # HTML responses carry nosniff; non-exact page paths rejected
        st, _, h = self.req("/")
        self.assertEqual(st, 200)
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.req("/./pipeline.html")[0], 404)
        # Content-Length: -1 on /v1/chat/completions rejected with 400
        with socket.create_connection(("127.0.0.1", self.gw.server_port), timeout=5) as s:
            s.sendall(b"POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: -1\r\nConnection: close\r\n\r\n{}")
            resp = s.recv(4096).decode("latin1", "replace")
        self.assertIn("400", resp.splitlines()[0])


class AppFolders(unittest.TestCase):
    """The folder apps from site/apps.csv: served by name inside their folder, never a test or anything outside it."""

    def test_serves_the_suite_and_not_its_tests_or_outside(self):
        self.assertTrue(gateway.app_file("/suite/suite.html"))
        self.assertTrue(gateway.app_file("/voice/demo.html"))
        for bad in ("/suite/test_suite.js", "/suite/../../../kernel/derpybase_mini.py", "/suite/make_data.py",
                    "/nowhere/x.html", "/suite/", "/suite", "/suite/.env", "/suite/a\x00.html",
                    "/suite/proposals/b1/README.md", "/engines/mutants.csv", "/engines/runs/chrome-1m.json",
                    "//suite/suite.html", "/suite\\suite.html"):
            self.assertIsNone(gateway.app_file(bad), bad)

    def test_apps_page_lists_every_titled_row_and_studio_links_it(self):
        page = gateway.apps_page()
        for a in gateway.APPS:
            if a["title"]:
                self.assertIn('href="%s"' % (a["link"] if a["link"].startswith("https://") else "/" + a["link"]), page)
        self.assertIn("/apps", gateway.first_visit("<html><head></head><body></body></html>"))


    def test_built_rows_are_listed_only_when_staged(self):
        """A row with a build (bonkers, wreck, bills) has nothing to serve until the deploy stages it into _apps/."""
        for a in gateway.ROWS:
            name = a.get("as") or os.path.basename(a["dir"]) if a["dir"] else None
            if a["build"] and not os.path.isdir(os.path.join(gateway.STAGED, name)):
                self.assertNotIn(name, gateway.DIRS)
                self.assertNotIn(a, gateway.APPS)
        self.assertTrue(any(a.get("kind") == "code" for a in gateway.APPS))

    def test_head_answers_for_app_files_only(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), gateway.make_handler(gateway.serve.Sandboxes(), gateway.Limiter("6"), "<html></html>", None, None))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            base = "http://127.0.0.1:%d" % srv.server_port
            with urllib.request.urlopen(urllib.request.Request(base + "/suite/suite.html", method="HEAD")) as r:
                self.assertEqual(r.status, 200)
                self.assertTrue(r.headers["Content-Type"].startswith("text/html"))
                self.assertEqual(r.read(), b"")
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(urllib.request.Request(base + "/suite/test_suite.js", method="HEAD"))
            self.assertEqual(e.exception.code, 404)
        finally:
            srv.shutdown()


class FakeProc:
    """A stand-in llama-server: prints its lines, then exits with code (or keeps running when code is None)."""
    def __init__(self, lines, code):
        self.stdout, self.code, self.done = iter(lines), code, threading.Event()

    def poll(self):
        return self.code if self.done.is_set() else None

    def wait(self):
        if self.code is None:
            threading.Event().wait()
        self.done.set()
        return self.code

    def terminate(self):
        pass


class WatchedModel(unittest.TestCase):
    """Why this exists: on the live Space, /v1 said "still starting" for hours while llama-server was not running."""

    def model(self, runs):
        runs = list(runs)
        m = gateway.Model("llama-server", popen=lambda *a, **k: FakeProc(*runs.pop(0)) if runs else FakeProc([], 1))
        return m

    def wait_for(self, m, state, starts=None):
        for _ in range(400):
            st = m.status()
            if st["state"] == state and (starts is None or st["starts"] >= starts):
                return st
            time.sleep(0.01)
        self.fail("model never reached %s: %s" % (state, m.status()))

    def test_ready_only_once_it_listens(self):
        m = self.model([(["loading model\n", "main: model loaded\n"], None)])
        m.start()
        self.assertEqual(self.wait_for(m, "ready")["starts"], 1)

    def test_a_stopped_model_says_so_with_its_last_line_and_is_started_again(self):
        old = gateway.S["model_restarts"]
        gateway.S["model_restarts"] = "0"   # no pause, no restart: the stopped message itself
        try:
            m = self.model([(["error: failed to download model\n"], 1)])
            m.start()
            st = self.wait_for(m, "stopped")
            self.assertEqual(st["exits"], [1])
            msg = m.busy_message()
            self.assertIn("stopped", msg)
            self.assertIn("failed to download", msg)
            self.assertNotIn("still starting", msg)
        finally:
            gateway.S["model_restarts"] = old

    def test_a_crash_is_restarted(self):
        m = self.model([(["boom\n"], 139), (["srv  update_slots: all slots are idle\n"], None)])
        m.pause = lambda s: None
        m.start()
        st = self.wait_for(m, "ready", starts=2)
        self.assertEqual(st["exits"], [139])

    def test_loading_message_counts_time_and_health_shows_it(self):
        m = self.model([(["loading\n"], None)])
        m.start()
        self.wait_for(m, "loading")
        self.assertIn("loading", m.busy_message())
        page = gateway.first_visit("<html><head></head></html>")
        gw = serve(gateway.make_handler(gateway.serve.Sandboxes(), gateway.Limiter(3), page, "http://127.0.0.1:9", m))
        base = "http://127.0.0.1:%d" % gw.server_port
        with urllib.request.urlopen(base + "/health", timeout=5) as r:
            self.assertEqual(json.loads(r.read())["model"]["state"], "loading")
        r = urllib.request.Request(base + "/v1/chat/completions", data=b'{"messages":[]}', headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(r, timeout=5)
        self.assertEqual(e.exception.code, 503)
        self.assertIn("loading", e.exception.read().decode())

    def test_baked_file_wins_over_download(self):
        m = gateway.Model("llama-server")
        self.assertIn("-hf", m.args())   # no baked file on a test box
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_m")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, gateway.S["model_file"]), "w").close()
        old = gateway.S["model_dir"]
        gateway.S["model_dir"] = d
        try:
            a = m.args()
            self.assertEqual(a[1:3], ["-m", os.path.join(d, gateway.S["model_file"])])
        finally:
            gateway.S["model_dir"] = old
            os.remove(os.path.join(d, gateway.S["model_file"]))
            os.rmdir(d)

    def test_fetch_url_comes_from_the_rows(self):
        import fetch_model
        self.assertEqual(fetch_model.url(), "https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q8_0.gguf")
        self.assertEqual(len(fetch_model.S["model_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
