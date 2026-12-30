"""Audit3 (2026-12-26) AG-P1-03 for the Savant stand-in server: a negative or unreadable Content-Length is a 400,
never rfile.read(-1) waiting for the connection to close.  python -m unittest modules/savant/fallback/test_audit3_serve.py"""
import os
import sys
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "testkit"))
from http_stub import raw_status  # noqa: E402


class ContentLength(unittest.TestCase):
    def test_negative_or_bad_content_length_is_refused(self):
        srv = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            for n in ("-1", "-5", "abc"):
                self.assertIn(" 400", raw_status(srv.server_address[1], "POST", "/v1/chat/completions",
                                                 {"Content-Type": "application/json", "Content-Length": n}), n)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
