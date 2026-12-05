"""Harbor CRM server (Python standard library only). Run: python3 server.py [--port 8765] [--store crm.sqlite]

Serves index.html and a small JSON API. Every write goes through the DERPYBase gate (see crm.py); a refused write
returns HTTP 422 with the kernel's reasons and changes nothing.
"""
import argparse
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crm  # noqa: E402
import derpybase_mini as k  # noqa: E402
from seed import seed  # noqa: E402



def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):   # keep test output quiet
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def _refused(self, exc):
            self._send(422, {"ok": False, "reasons": exc.reasons})

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            try:
                if path in ("/", "/index.html"):
                    with open(os.path.join(HERE, "index.html"), "rb") as f:
                        return self._send(200, f.read(), "text/html")
                if path == "/api/summary":
                    return self._send(200, store.summary())
                if path == "/api/records":
                    return self._send(200, store.records())
                if path.startswith("/api/record/"):
                    rec = store.record(path[len("/api/record/"):])
                    return self._send(200, rec) if rec else self._send(404, {"ok": False, "reasons": ["not found"]})
                if path == "/api/holds":
                    return self._send(200, store.holds())
                if path == "/api/audit":
                    return self._send(200, store.audit())
                if path == "/api/dictionary":
                    return self._send(200, store.dictionary())
                return self._send(404, {"ok": False, "reasons": ["no such page"]})
            except k.Refusal as exc:
                return self._refused(exc)

        def do_POST(self):
            path = unquote(urlparse(self.path).path)
            try:
                body = self._body()
                by = (body.get("by") or "Sales user").strip()[:60]
                if path == "/api/records":
                    return self._send(200, store.create(body.get("kind", ""), body.get("fields") or {}, by))
                m = re.fullmatch(r"/api/records/([a-z]+:[0-9a-f]+)", path)
                if m:
                    return self._send(200, store.update(m.group(1), body.get("fields") or {}, by))
                m = re.fullmatch(r"/api/approve/([a-z]+:[0-9a-f]+)", path)
                if m:
                    return self._send(200, store.approve(m.group(1), by))
                return self._send(404, {"ok": False, "reasons": ["no such action"]})
            except k.Refusal as exc:
                return self._refused(exc)
            except (ValueError, TypeError) as exc:
                return self._send(400, {"ok": False, "reasons": ["bad request: %s" % exc]})

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--store", default=os.path.join(HERE, "crm.sqlite"))
    ap.add_argument("--no-seed", action="store_true")
    args = ap.parse_args(argv)
    store = crm.Store(args.store)
    if not args.no_seed:
        seed(store)
    httpd = HTTPServer(("127.0.0.1", args.port), make_handler(store))
    print("Harbor CRM on http://127.0.0.1:%d (store: %s)" % (httpd.server_address[1], args.store), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
