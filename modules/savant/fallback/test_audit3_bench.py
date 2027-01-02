# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The fallback bench keeps why a reply ended (audit3 CW-P1-5, AG-P2-1, 2026-12-26): a reply cut off at the cap is
counted as cut, apart from one that isn't JSON; the stored reply is whole; thinking is never read as the plan; the
call states its cap and its thinking; the worked examples are the same on every run.

    python -m unittest modules/savant/fallback/test_audit3_bench.py
"""
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "data", "examples")
LONG = '{"title": "Cancellations", "tiles": [{"title": "Cancellation rate by hotel", "rows": ["' + "x" * 600


class Fake(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append(body)
        data = json.dumps({"choices": [{"message": {"content": LONG}, "finish_reason": "length"}],
                           "usage": {"completion_tokens": body.get("max_tokens")}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Bench(unittest.TestCase):
    def test_a_cut_off_is_counted_apart_and_kept_whole(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        out = tempfile.mkdtemp()
        cases = os.path.join(out, "one.csv")
        with open(cases, "w") as f:
            f.write("layer,id,question,measure,by,filter,top,note\nhotel-bookings,z1,cancellation rate by hotel,cancel_rate,"
                    "fact_booking.hotel_id|dim_hotel.name,,,\n")
        old = bench.SETS
        bench.SETS = []
        try:
            res = bench.main([EXAMPLES, "--base", "http://127.0.0.1:%d/v1" % srv.server_port, "--model", "m",
                              "--extra-set", cases, "--out", out, "--skip-explain"])
        finally:
            bench.SETS = old
        body = Fake.seen[-1]
        self.assertEqual(body["max_tokens"], 1200)
        self.assertEqual(body["reasoning_effort"], "none")
        got = res["tiles"]["meanings"]["one"]
        self.assertEqual((got["cut off"], got["not JSON"], got["right"]), (1, 0, 0))
        row = list(bench.read_csv(os.path.join(out, "bench-m-effort-none.csv")))[0]
        self.assertEqual((row["finish"], row["completion_tokens"]), ("length", "1200"))
        self.assertTrue(row["why"].startswith("cut off"), row["why"])
        self.assertEqual(row["reply"], LONG)   # whole, not the first 400 characters

    def test_thinking_is_not_the_plan(self):
        self.assertEqual(bench.parse('<think>{"tiles": []}</think>{"tiles": [{"vals": ["a"]}]}'), {"tiles": [{"vals": ["a"]}]})
        self.assertIsNone(bench.parse('<think>{"tiles": []} and then'))

    def test_worked_examples_are_the_same_every_run(self):
        self.assertEqual(bench.seed_of("h01"), bench.seed_of("h01"))
        import hashlib
        self.assertEqual(bench.seed_of("h01"), int(hashlib.sha256(b"h01").hexdigest(), 16) % 1000)

    def test_worked_examples_avoid_every_listed_alternative(self):
        pairs = bench.avoid_pairs({"measure": "a|b", "by": "x|y"})
        self.assertEqual(pairs, {("a", "x"), ("a", "y"), ("b", "x"), ("b", "y")})


if __name__ == "__main__":
    unittest.main()
