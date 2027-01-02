# SPDX-License-Identifier: Apache-2.0
"""audit3 CX-10: the backend `defaults()` picks (rows/backend-defaults.csv) is what `bench_high.py run` uses when no
--api is given. A fixture defaults file selects llamacpp for one box and size; the CLI, run against a stub server with
no --api, must send its request to llama-server's path, and an explicit --api still wins."""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest

import bench_high as B

HERE = os.path.dirname(os.path.abspath(__file__))


class Stub(http.server.BaseHTTPRequestHandler):
    paths = []

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Stub.paths.append(self.path)
        if self.path == "/v1/chat/completions":
            out = {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "timings": {}}
        else:
            out = {"message": {"content": "ok"}, "done_reason": "stop"}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):   # llama-server's /props: bench_high confirms the server's context before a llamacpp run
        data = json.dumps({"default_generation_settings": {"n_ctx": 16384}} if self.path == "/props" else {}).encode()
        self.send_response(200 if self.path == "/props" else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


class BackendDefault(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name
        self.defs = os.path.join(self.d, "backend-defaults.csv")
        with open(self.defs, "w", encoding="utf-8") as f:
            f.write("profile,memory_gb,backend,runs,why\nDERPY,32,llamacpp,6,fixture\n")

    def test_lookup(self):
        self.assertEqual(B.default_api(None, "DERPY", "32", self.defs), "llamacpp")
        self.assertEqual(B.default_api("ollama", "DERPY", "32", self.defs), "ollama")   # an explicit --api wins
        self.assertEqual(B.default_api(None, "BEAST", "16", self.defs), "ollama")       # no row: the starting default
        self.assertEqual(B.default_api(None, "", "", self.defs), "ollama")

    def test_unknown_backend_is_refused(self):
        with open(self.defs, "a", encoding="utf-8") as f:
            f.write("OTHER,16,unrecognised,1,fixture\n")
        with self.assertRaisesRegex(ValueError, "Unknown backend"):
            B.default_api(None, "OTHER", "16", self.defs)

    def test_the_cli_sends_requests_where_the_default_says(self):
        prompts = os.path.join(self.d, "prompts.jsonl")
        with open(prompts, "w", encoding="utf-8") as f:
            f.write(json.dumps({"id": "x1", "user": "hi", "gold": "", "kind": "plain"}) + "\n")
        with open(os.path.join(self.d, "card.md"), "w", encoding="utf-8") as f:
            f.write("card")
        srv = http.server.HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d" % srv.server_address[1]
            env = dict(os.environ, BENCH_HIGH_DEFAULTS=self.defs)
            for extra, want in (([], "/v1/chat/completions"), (["--api", "ollama"], "/api/chat")):
                Stub.paths = []
                out = os.path.join(self.d, "answers-%d.jsonl" % len(extra))
                r = subprocess.run([sys.executable, os.path.join(HERE, "bench_high.py"), "run", "--prompts", prompts,
                                    "--model", "m", "--out", out, "--url", url, "--profile", "DERPY", "--memory-gb", "32"]
                                   + extra, capture_output=True, text=True, env=env, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(Stub.paths[0], want, extra)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
