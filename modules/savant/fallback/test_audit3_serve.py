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


class RequestContract(unittest.TestCase):
    def test_structure(self):
        for data in (b'[]', b'{"messages":[null]}', b'{"messages":[{"content":4}]}', b'{"messages":[],"value":NaN}'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                serve.request_body(data)
        self.assertEqual(serve.request_body(b'{"messages":[]}'), {"messages":[]})

    def test_framing(self):
        from email.message import Message
        h = Message()
        h["Content-Length"] = "2"
        self.assertEqual(serve.length(h), 2)
        h["Content-Length"] = "2"
        with self.assertRaises(ValueError):
            serve.length(h)
        del h["Content-Length"]
        h["Transfer-Encoding"] = "chunked"
        with self.assertRaises(ValueError):
            serve.length(h)

    def test_local_browser_contract(self):
        from http.client import HTTPConnection
        from unittest.mock import patch
        stub = patch.object(serve, "completion", return_value={})
        completion = stub.start()
        self.addCleanup(stub.stop)
        srv = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        local = "http://localhost:8765"
        for method, origins, mime, code in [
                ("OPTIONS", [local], "application/json", 204),
                ("POST", [local], "application/json", 200),
                ("POST", [local, local], "application/json", 403),
                ("POST", ["https://example.org"], "text/plain", 403),
                ("POST", [], "text/plain", 415)]:
            with self.subTest(method=method, origins=origins):
                conn = HTTPConnection(*srv.server_address, timeout=3)
                self.addCleanup(conn.close)
                conn.putrequest(method, "/v1/chat/completions")
                for origin in origins:
                    conn.putheader("Origin", origin)
                conn.putheader("Content-Type", mime)
                body = b'{"messages":[]}' if method == "POST" else b""
                conn.putheader("Content-Length", str(len(body)))
                conn.endheaders(body)
                with conn.getresponse() as res:
                    self.assertEqual(res.status, code)
                    self.assertEqual(res.getheader("Access-Control-Allow-Origin"), local if code < 300 else None)
                    if code < 300:
                        self.assertEqual(res.getheader("Vary"), "Origin")
                        self.assertIn("Content-Type", res.getheader("Access-Control-Allow-Headers"))
                    res.read()
        completion.assert_called_once_with({"messages": []})

    def test_short_or_too_deep(self):
        from email.message import Message
        from io import BytesIO
        from unittest.mock import Mock
        for data, extra in [(b'{"messages":[]}', 1), (b"[" * (sys.getrecursionlimit() + 100), 0)]:
            h = object.__new__(serve.Handler)
            h.path = "/v1/chat/completions"
            h.headers = Message()
            h.headers["Content-Type"] = "application/json"
            h.headers["Content-Length"] = str(len(data) + extra)
            h.rfile = BytesIO(data)
            h._send = Mock()
            h.do_POST()
            self.assertEqual(h._send.call_args[0][0], 400)

    def test_bodyless_options(self):
        from io import BytesIO
        from unittest.mock import Mock
        response = Mock(origin=None, wfile=BytesIO())
        serve.Handler._send(response, 204, {})
        self.assertEqual(response.wfile.getvalue(), b"")
        response.send_header.assert_not_called()


if __name__ == "__main__":
    unittest.main()
