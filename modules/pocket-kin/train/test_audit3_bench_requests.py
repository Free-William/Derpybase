# SPDX-License-Identifier: Apache-2.0
"""What bench_high.py run sends and keeps, per backend (audit3 CX-04, CW-P1-3, 2026-12-26): the thinking setting and
the context reach llama.cpp too or the run refuses; every answer keeps why it ended and its token count; check strips
thinking, closed or not, and counts a cut-off apart."""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "testkit"))
from http_stub import json_reply  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_high as B


class Fake(BaseHTTPRequestHandler):
    seen, n_ctx, content, reason = [], 4096, "Unclear:\nnothing", "length"

    def log_message(self, *a):
        pass

    def reply(self, body):
        json_reply(self, body)

    def do_GET(self):
        if self.path == "/props":
            return self.reply({"default_generation_settings": {"n_ctx": Fake.n_ctx}})
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append((self.path, body))
        if self.path == "/v1/chat/completions":
            return self.reply({"choices": [{"message": {"content": Fake.content}, "finish_reason": Fake.reason}],
                               "usage": {"prompt_tokens": 50, "completion_tokens": 1200}, "timings": {"predicted_n": 1200}})
        if self.path == "/api/chat":
            return self.reply({"message": {"content": Fake.content}, "done_reason": Fake.reason, "eval_count": 1200,
                               "prompt_eval_count": 50})
        return self.reply({})


class Requests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        with open(os.path.join(self.d, "card.md"), "w") as f:
            f.write("card")
        self.prompts = os.path.join(self.d, "prompts.jsonl")
        with open(self.prompts, "w") as f:
            f.write(json.dumps({"id": "bh000", "kind": "plain", "user": "Count them.", "gold": "x"}) + "\n")
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = "http://127.0.0.1:%d" % self.srv.server_port
        Fake.seen, Fake.n_ctx, Fake.content, Fake.reason = [], 4096, "Unclear:\nnothing", "length"

    def answers(self, path):
        with open(path, encoding="utf-8") as f:
            return list(map(json.loads, f))

    def test_llamacpp_gets_the_thinking_setting_and_its_context_is_confirmed(self):
        out = os.path.join(self.d, "a.jsonl")
        B.run(self.prompts, "m", out, self.url, think=False, ctx=4096, api="llamacpp")
        body = [b for p, b in Fake.seen if p == "/v1/chat/completions"][0]
        self.assertIs(body["chat_template_kwargs"]["enable_thinking"], False)
        self.assertEqual(body["max_tokens"], 1200)
        a = self.answers(out)[0]
        self.assertEqual((a["finish"], a["eval_count"], a["think"], a["ctx"]), ("length", 1200, False, 4096))

    def test_llamacpp_refuses_what_it_cannot_confirm(self):
        out = os.path.join(self.d, "b.jsonl")
        with self.assertRaises(SystemExit) as e:   # the server runs 4096, the run asked for 16384
            B.run(self.prompts, "m", out, self.url, think=False, ctx=16384, api="llamacpp")
        self.assertIn("4096", str(e.exception))
        with self.assertRaises(SystemExit) as e:   # llama-server's template switch is on or off, not a level
            B.run(self.prompts, "m", out, self.url, think="low", ctx=4096, api="llamacpp")
        self.assertIn("low", str(e.exception))
        self.assertFalse(os.path.exists(out) and os.path.getsize(out))

    def test_ollama_states_thinking_off_and_keeps_the_done_reason(self):
        out = os.path.join(self.d, "c.jsonl")
        B.run(self.prompts, "m", out, self.url, ctx=8192, api="ollama")
        body = [b for p, b in Fake.seen if p == "/api/chat"][0]
        self.assertIs(body["think"], False)
        self.assertEqual((body["options"]["num_ctx"], body["options"]["num_predict"]), (8192, 1200))
        self.assertEqual(self.answers(out)[0]["finish"], "length")

    def test_loading_the_bench_keeps_hearth_and_translator_prompts_separate(self):
        import hearth
        self.assertIsNot(B.H, hearth)
        self.assertIn("Your habit:", hearth.system())
        self.assertTrue(B.H.system().startswith(B.TR.SYSTEM))

    def test_the_default_thinking_policy_is_stated(self):
        self.assertEqual(B.THINK_DEFAULT, "off")

    def test_check_strips_thinking_and_counts_a_cut_off_apart(self):
        self.assertEqual(B.strip_think("<think>a</think>Unclear:"), "Unclear:")
        self.assertEqual(B.strip_think("half a thought</think>Unclear:"), "Unclear:")
        self.assertEqual(B.strip_think("<think>never closed, cut off"), "")
        path = os.path.join(os.path.dirname(__file__), "bench", "high-611", "prompts.jsonl")
        with open(path, encoding="utf-8") as f:
            gold = json.loads(f.readline())
        p = os.path.join(self.d, "p.jsonl")
        with open(p, "w") as f:
            f.write(json.dumps(gold) + "\n")
        ans = os.path.join(self.d, "ans.jsonl")
        with open(ans, "w") as f:
            f.write(json.dumps({"id": gold["id"], "answer": "<think>" + gold["gold"], "finish": "length"}) + "\n")
        got = B.check(p, ans)
        self.assertEqual(got["all | high right"]["right"], 0)   # a draft inside an unclosed think block is not the answer
        self.assertEqual(got["cut off"], {"of": 1, "cut": 1})


if __name__ == "__main__":
    unittest.main()
