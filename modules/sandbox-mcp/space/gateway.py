# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The one door of the public sandbox: Studio at /, the sandbox MCP endpoint at /mcp, the small model at /v1.

It starts llama-server on a port only this box can reach (space.csv: model, model_port, context), then serves:
  /                         Studio, with the ask box starting on this Space's model the first time (space.csv rows)
  /mcp                      modules/sandbox-mcp, unchanged
  /v1/chat/completions      forwarded to llama-server, max_tokens capped, asks_per_minute per visitor
  /v1/models                forwarded
  /health                   what the model is doing (loading, ready, stopped) and llama-server's last lines
Standard library only. Threaded: a slow model answer never holds up the page or /mcp.

    python modules/sandbox-mcp/space/gateway.py [--no-model]     # --no-model: Studio and /mcp only (tests, tiny boxes)
"""
import argparse
import csv
import html
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
import serve  # noqa: E402

with open(os.path.join(HERE, "space.csv"), newline="", encoding="utf-8") as f:
    S = {r["key"]: r["value"] for r in csv.DictReader(f)}
UX = os.path.join(ROOT, "semantic-layer", "ux")
STUDIO = os.path.join(UX, "studio.html")
PAGES = set(filter(None, S.get("pages", "").split("|")))
# The apps that are folders (site/apps.csv, the same rows the preview site uses): served under /<folder>/ by name only.
# The deploy stages them into _apps/ first (python3 site/build_site.py --apps-only: builds the rows that need one,
# drops tests, scripts and each row's `leave` files); the Space serves that staged copy. Without _apps/ (a plain checkout)
# it serves the rows that need no build straight from their folders. A row whose folder isn't there is not listed.
APPS_CSV = os.path.join(ROOT, "site", "apps.csv")
STAGED = os.path.join(ROOT, "_apps")
ROWS = []
if os.path.exists(APPS_CSV):
    with open(APPS_CSV, newline="", encoding="utf-8") as f:
        ROWS = list(csv.DictReader(f))


def _served(a):
    name = a.get("as") or os.path.basename(a["dir"])
    staged = os.path.join(STAGED, name)
    if os.path.isdir(staged):
        return name, staged
    if not a.get("build") and os.path.isdir(os.path.join(ROOT, a["dir"])):
        return name, os.path.join(ROOT, a["dir"])
    return name, None


DIRS = {n: d for n, d in (_served(a) for a in ROWS if a["dir"]) if d}
# listed: code rows (links to GitHub), and app rows whose page is really here
APPS = [a for a in ROWS if a.get("kind") == "code" or (a["link"] and a["link"].split("/")[0] in DIRS)]
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".csv": "text/csv; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png",
         ".md": "text/plain; charset=utf-8", ".jpg": "image/jpeg", ".webp": "image/webp", ".wasm": "application/wasm",
         ".gz": "application/gzip", ".bin": "application/octet-stream", ".webmanifest": "application/manifest+json",
         ".mjs": "text/javascript; charset=utf-8", ".txt": "text/plain; charset=utf-8"}
CHAT_FIELDS = set(filter(None, S.get("chat_fields", "messages|model|temperature|top_p|max_tokens|max_completion_tokens|stop|response_format|seed").split("|")))
SKIP_PATHS = set(filter(None, S.get("skip_paths", "proposals|clips|out|runs|test|tests|__pycache__|.cache").split("|")))
SKIP_FILES = set(filter(None, S.get("skip_files", "mutants.csv|mutate.csv").split("|")))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Upstream redirect refused", headers, fp)


_UPSTREAM_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())


def app_file(path):
    """The file a /<folder>/... path names inside one of the app folders, or None. Never outside the folder,
    never a dotfile, internal build/proposal folder, test, recorder or build script."""
    if not path or "\x00" in path or "\\" in path or path.startswith("//"):
        return None
    parts = path.lstrip("/").split("/", 1)
    if len(parts) != 2 or parts[0] not in DIRS:
        return None
    rel = parts[1]
    if not rel or rel.startswith("/"):
        return None
    segs = rel.split("/")
    if any(s in ("", ".", "..") or s.startswith(".") for s in segs):
        return None
    if any(s in SKIP_PATHS for s in segs[:-1]) or segs[-1] in SKIP_FILES:
        return None
    base = os.path.realpath(DIRS[parts[0]])
    f = os.path.realpath(os.path.join(base, *segs))
    try:
        inside = os.path.commonpath([base, f]) == base and f != base
    except ValueError:
        inside = False
    name = os.path.basename(f)
    if not inside or not os.path.isfile(f) or os.path.splitext(f)[1] not in TYPES:
        return None
    if name.startswith(("test_", "record_", "smoke_")):
        return None
    return f


def apps_page():
    def li(a):
        href = a["link"] if a["link"].startswith("https://") else "/" + a["link"]
        return '<li><a href="%s">%s</a>: %s</li>' % (html.escape(href), html.escape(a["title"]), html.escape(a["what"]))
    live = "".join(li(a) for a in APPS if a["title"] and a.get("kind", "app") == "app")
    code = "".join(li(a) for a in APPS if a["title"] and a.get("kind") == "code")
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>DERPYBase sandbox: everything here</title><body style='font:16px/1.5 system-ui;margin:3em;max-width:760px'>"
            "<h1>Everything running in this sandbox</h1><ul><li><a href='/'>DERPYBase Studio</a>: the full Studio, with an AI ask box "
            "on this Space's small model.</li>%s<li><code>/mcp</code>: the sandbox MCP endpoint for your own AI. <code>/v1</code>: the "
            "small model. <a href='/health'>/health</a>: what the model is doing.</li></ul>%s<p>All data here is invented or openly "
            "licensed; each dataset shows its licence.</p>" % (live, ("<h2>In the code</h2><ul>%s</ul>" % code) if code else ""))


LOST = ("<!doctype html><meta charset=utf-8><title>Not here</title><body style='font:16px system-ui;margin:3em'>"
        "<h1>Nothing at this address</h1><p>This sandbox serves <a href='/'>DERPYBase Studio</a> and its pages, the MCP "
        "endpoint at <code>/mcp</code> for your own AI, and a small model at <code>/v1</code>.</p>")


def first_visit(page):
    """Studio with one line ahead of its scripts: on a first visit (no choice saved), the ask box starts on this
    Space's model. A visitor's own choice always wins after that."""
    have = [p for p in S["studio_provider"].split("|") if ('"id": "%s"' % p) in page or ('"id":"%s"' % p) in page]
    pick = json.dumps({"provider": (have or S["studio_provider"].split("|")[-1:])[0], "base_url": "", "model": S["studio_model"]}).replace("</", "<\\/")
    line = ("<script>try{if(!localStorage.getItem('derpybase.ai')){var c=%s;c.base_url=location.origin+'/v1';"
            "localStorage.setItem('derpybase.ai',JSON.stringify(c));}}catch(e){}</script>" % pick)
    more = ""
    if APPS:   # one small corner link to everything else here; it never covers the view
        more = ("<a href='/apps' style='position:fixed;left:10px;bottom:10px;z-index:50;font:12px system-ui;padding:4px 10px;"
                 "border-radius:12px;background:rgba(30,30,30,.72);color:#fff;text-decoration:none'>More in this sandbox ▸</a>")
    i = page.find("<head>")
    page = page[:i + 6] + line + page[i + 6:] if i >= 0 else line + page
    j = page.rfind("</body>")
    return page[:j] + more + page[j:] if j >= 0 else page + more


class Model:
    """llama-server, watched. The model file is baked into the image at build time (space.csv model_file); only if it
    is missing does llama-server download it (-hf). If llama-server stops, it is started again after a pause, and its
    last lines are kept, so /v1 and /health say what is really happening instead of "still starting" forever."""

    def __init__(self, exe, clock=time.monotonic, popen=subprocess.Popen):
        self.exe, self.clock, self.popen = exe, clock, popen
        self.lines, self.starts, self.exits, self.ready = deque(maxlen=int(S["model_log_lines"])), 0, [], False
        self.lock = threading.Lock()
        self.proc, self.since, self.stopping, self.pause = None, clock(), False, time.sleep

    def args(self):
        f = os.path.join(os.path.expanduser(S["model_dir"]), S["model_file"])
        src = ["-m", f] if os.path.exists(f) else ["-hf", S["model"]]
        return [self.exe] + src + ["--host", "127.0.0.1", "--port", S["model_port"], "-c", S["context"],
                                   "--alias", S["studio_model"], "--jinja"]

    def start(self):
        with self.lock:
            self.starts, self.ready, self.since = self.starts + 1, False, self.clock()
            self.proc = self.popen(self.args(), cwd=os.path.dirname(self.exe) or None, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        threading.Thread(target=self._watch, args=(self.proc,), daemon=True).start()

    def _watch(self, proc):
        for line in proc.stdout:
            print(line, end="", flush=True)
            with self.lock:
                self.lines.append(line.rstrip()[:300])
                if "model loaded" in line or "all slots are idle" in line:
                    self.ready = True
        code = proc.wait()
        with self.lock:
            self.exits.append(code)
            self.ready = False
        if not self.stopping and len(self.exits) <= int(S["model_restarts"]):
            self.pause(min(60, 5 * len(self.exits)))
            self.start()

    def status(self):
        with self.lock:
            running = self.proc is not None and self.proc.poll() is None
            state = "ready" if running and self.ready else "loading" if running else "stopped"
            return {"state": state, "seconds": int(self.clock() - self.since) if self.proc else 0, "starts": self.starts,
                    "exits": list(self.exits), "last_lines": list(self.lines)[-8:]}

    def busy_message(self):
        st = self.status()
        if st["state"] == "stopped":
            last = st["last_lines"][-1] if st["last_lines"] else "no output"
            return "The model stopped (exit %s, after %d starts; last line: %s). See /health" % (
                st["exits"][-1] if st["exits"] else "?", st["starts"], last)
        return "The model is loading (%ds so far, start %d); try again in a minute. See /health" % (st["seconds"], st["starts"])

    def stop(self):
        self.stopping = True
        if self.proc:
            self.proc.terminate()


def start_model():
    exe = shutil.which("llama-server") or ("/app/llama-server" if os.path.exists("/app/llama-server") else None)
    if not exe:
        print("No llama-server here: /v1 will answer 503 and Studio will use its fallbacks.")
        return None
    m = Model(exe)
    m.start()
    return m


class Limiter:
    def __init__(self, per_minute, clock=time.monotonic, max_keys=4096):
        self.n, self.clock, self.seen, self.lock = int(per_minute), clock, defaultdict(deque), threading.Lock()
        self.max_keys = max_keys

    def ok(self, who):
        with self.lock:
            return self._ok(who)

    def _prune(self, t):
        stale = [k for k, dq in self.seen.items() if not dq or t - dq[-1] > 60]
        for k in stale:
            del self.seen[k]
        while len(self.seen) >= self.max_keys:
            oldest = min(self.seen, key=lambda k: self.seen[k][-1] if self.seen[k] else -1)
            del self.seen[oldest]

    def _ok(self, who):
        t = self.clock()
        if who not in self.seen and len(self.seen) >= max(1, self.max_keys // 2):
            self._prune(t)
        q = self.seen[who]
        while q and t - q[0] > 60:
            q.popleft()
        if len(q) >= self.n:
            return False
        q.append(t)
        return True


def sanitize_chat_body(body):
    """Allowlist OpenAI chat keys, strip llama-server internals (n_predict, n, cache_prompt, slot_id, grammar),
    validate types/bounds, and clamp max_tokens to [1, space.csv max_tokens]."""
    if not isinstance(body, dict):
        return None, "Not a chat request"
    if "messages" in body:
        msgs = body["messages"]
        if not isinstance(msgs, list):
            return None, "messages must be a list"
        for m in msgs:
            if not isinstance(m, dict) or not isinstance(m.get("role"), str):
                return None, "Each message must be an object with a string role"
            c = m.get("content")
            if c is not None and not isinstance(c, (str, list)):
                return None, "Message content must be a string or list"
    cap = int(S["max_tokens"])
    req_tokens = []
    for key in ("max_tokens", "max_completion_tokens"):
        if key in body and body[key] is not None:
            v = body[key]
            if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
                return None, "%s must be a positive integer" % key
            req_tokens.append(v)
    tok = min([cap] + req_tokens)
    if "temperature" in body and body["temperature"] is not None:
        v = body["temperature"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not (0.0 <= v <= 2.0):
            return None, "temperature must be a number between 0 and 2"
    if "top_p" in body and body["top_p"] is not None:
        v = body["top_p"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not (0.0 < v <= 1.0):
            return None, "top_p must be a number in (0, 1]"
    if "seed" in body and body["seed"] is not None:
        v = body["seed"]
        if isinstance(v, bool) or not isinstance(v, int):
            return None, "seed must be an integer"
    if "model" in body and body["model"] is not None and not isinstance(body["model"], str):
        return None, "model must be a string"
    if "stop" in body and body["stop"] is not None:
        v = body["stop"]
        if not (isinstance(v, str) or (isinstance(v, list) and len(v) <= 4 and all(isinstance(x, str) for x in v))):
            return None, "stop must be a string or up to 4 strings"
    if "response_format" in body and body["response_format"] is not None:
        rf = body["response_format"]
        if not isinstance(rf, dict) or set(rf) != {"type"} or rf.get("type") not in ("text", "json_object"):
            return None, "response_format only supports type 'text' or 'json_object'"
    clean = {k: v for k, v in body.items() if k in CHAT_FIELDS and k not in ("max_tokens", "max_completion_tokens")}
    clean["max_tokens"] = tok
    clean["n_predict"] = tok
    clean["n"] = 1
    clean["stream"] = False
    clean["cache_prompt"] = False
    return clean, None


def make_handler(boxes, limiter, page, model_url, model=None):
    # threaded, so a slow model answer never holds up the page or /mcp; every sandbox call goes to one worker thread
    one = ThreadPoolExecutor(max_workers=1)
    inflight = threading.BoundedSemaphore(max(1, int(S.get("max_inflight", 4))))
    Base = serve.make_handler(boxes, run=lambda f, *a: one.submit(f, *a).result())

    class H(Base):
        def visitor(self):
            # Behind a reverse proxy, the proxy appends the real client IP on the right; taking trusted_proxy_hops
            # from the right prevents spoofing fake leftmost IPs in X-Forwarded-For.
            xff = self.headers.get("X-Forwarded-For") or ""
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            hops = max(1, int(S.get("trusted_proxy_hops", 1)))
            if parts:
                return parts[-hops] if len(parts) >= hops else parts[0]
            return self.client_address[0]

        def origin_ok_for_v1(self):
            o = self.headers.get("Origin")
            if o is None:
                return True
            o = o.strip()
            if not o:
                return False
            allowed = set(filter(None, serve.LIMITS.get("allowed_origins", "").split("|")))
            if o in allowed:
                return True
            host = (self.headers.get("Host") or "").strip().lower()
            parsed = urllib.parse.urlparse(o)
            return (parsed.scheme in ("http", "https") and parsed.username is None and parsed.password is None
                    and parsed.path == "" and parsed.params == "" and parsed.query == "" and parsed.fragment == ""
                    and bool(host) and parsed.netloc.lower() == host)

        def html(self, body=None, status=200):
            data = (page if body is None else body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def forward(self, method, upstream_path, body=None):
            if not model_url:
                return self.send(503, {"error": {"message": "This box runs no model; Studio falls back to Savant and the rules"}})
            req = urllib.request.Request(model_url + upstream_path, data=body, method=method, headers={"Content-Type": "application/json"})
            max_resp = int(S.get("max_model_response_kb", 1024)) * 1024
            try:
                with _UPSTREAM_OPENER.open(req, timeout=300) as r:
                    raw = r.read(max_resp + 1)
                    if len(raw) > max_resp:
                        return self.send(502, {"error": {"message": "The model response was too big"}})
                    try:
                        parsed = json.loads(raw or b"null")
                    except ValueError:
                        return self.send(502, {"error": {"message": "The model returned invalid JSON"}})
                    return self.send(r.status, parsed)
            except urllib.error.HTTPError as e:
                if 300 <= e.code < 400:
                    return self.send(502, {"error": {"message": "The model returned an unexpected redirect"}})
                if e.code == 503 and model:   # llama-server answers 503 while it loads the model
                    return self.send(503, {"error": {"message": model.busy_message()}})
                return self.send(e.code, {"error": {"message": "The model said: HTTP %d" % e.code}})
            except (urllib.error.URLError, OSError):
                msg = model.busy_message() if model else "The model is still starting; try again in a minute"
                return self.send(503, {"error": {"message": msg}})

        def do_GET(self):
            p = self.path.split("?")[0]
            if p in ("/", "/index.html", "/studio.html"):
                return self.html()
            if p == "/v1/models":
                return self.forward("GET", "/v1/models")
            if p == "/health":   # what the model is doing, with llama-server's last lines: no login needed to see why
                return self.send(200, {"model": model.status() if model else {"state": "none"}})
            if p.startswith("/") and p[1:] in PAGES:   # only the pages named in space.csv, never a path built from the request
                with open(os.path.join(UX, p[1:]), encoding="utf-8") as f:
                    return self.html(f.read())
            if p == "/apps":
                return self.html(apps_page())
            f = app_file(p)
            if f:
                with open(f, "rb") as fh:
                    data = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", TYPES[os.path.splitext(f)[1]])
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=300")
                self.end_headers()
                return self.wfile.write(data)
            if p == "/mcp":
                return Base.do_GET(self)
            return self.html(LOST, 404)

        def do_HEAD(self):   # pages check a file is there before fetching it (the bills page asks for bills.bin.gz)
            f = app_file(self.path.split("?")[0])
            self.send_response(200 if f else 404)
            self.send_header("Content-Type", TYPES[os.path.splitext(f)[1]] if f else "text/html; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(os.path.getsize(f)) if f else "0")
            self.end_headers()

        def do_POST(self):
            p = self.path.split("?")[0]
            if p != "/v1/chat/completions":
                return Base.do_POST(self)
            if not self.origin_ok_for_v1():
                self._drain_small_body()
                return self.send(403, {"error": {"message": "This origin may not call the sandbox model"}})
            max_bytes = int(serve.LIMITS["max_body_kb"]) * 1024
            n, err = serve._parse_content_length(self.headers, max_bytes)
            if err == 400:
                return self.send(400, {"error": {"message": "Invalid Content-Length"}})
            if err == 413:
                return self.send(413, {"error": {"message": "Request too big"}})
            try:
                body = json.loads(self.rfile.read(n) or b"{}", parse_constant=serve._reject_json_constant)
            except ValueError:
                return self.send(400, {"error": {"message": "Not JSON"}})
            clean, why = sanitize_chat_body(body)
            if why:
                return self.send(400, {"error": {"message": why}})
            if not limiter.ok(self.visitor()):
                return self.send(429, {"error": {"message": "Too many asks this minute; Studio's fallbacks will plan this one"}})
            if not inflight.acquire(blocking=False):
                return self.send(503, {"error": {"message": "The model is busy with other visitors; Studio's fallbacks will plan this one"}})
            try:
                return self.forward("POST", "/v1/chat/completions", json.dumps(clean).encode())
            finally:
                inflight.release()

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()

    return H


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--no-model", action="store_true")
    p.add_argument("--port", type=int, default=int(S["port"]))
    a = p.parse_args(argv)
    proc = None if a.no_model else start_model()
    with open(STUDIO, encoding="utf-8") as f:
        page = first_visit(f.read())
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(serve.Sandboxes(), Limiter(S["asks_per_minute"]), page,
                                                      "http://127.0.0.1:%s" % S["model_port"] if proc else None, proc))
    srv.daemon_threads = True
    print("DERPYBase sandbox on port %d: / Studio, /mcp, /v1" % a.port)
    try:
        srv.serve_forever()
    finally:
        if proc:
            proc.stop()


if __name__ == "__main__":
    main()
