# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The one door of the public sandbox: Studio at /, the sandbox MCP endpoint at /mcp, the small model at /v1.

It starts llama-server on a port only this box can reach (space.csv: model, model_port, context), then serves:
  /                         the entry page (space.csv front) when staged, else Studio; /studio.html Studio, with the ask box starting on this Space's model the first time (space.csv rows)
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
import link  # noqa: E402  Studio links (the page side is studio_link below)

with open(os.path.join(HERE, "space.csv"), newline="", encoding="utf-8") as f:
    S = {r["key"]: r["value"] for r in csv.DictReader(f)}
UX = os.path.join(ROOT, "semantic-layer", "ux")
STUDIO = os.path.join(UX, "studio.html")
PAGES = set(filter(None, S.get("pages", "").split("|")))
# The front door (space.csv front): the entry page staged in _apps/_entry/ and the walkthrough files beside it.
_front = S.get("front", "").split("|")
# normpath: space.csv writes "/" and Windows joins with "\\"; one spelling per path on every machine (C103-F07)
FRONT = os.path.normpath(os.path.join(ROOT, _front[0])) if _front[0] else ""
FRONT_FILES = {n: os.path.normpath(os.path.join(os.path.dirname(FRONT), n)) for n in _front[1:] if n}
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


def app_file(path):
    """The file a /<folder>/... path names inside one of the app folders, or None. Never outside the folder,
    never a test, recorder or build script."""
    parts = path.lstrip("/").split("/", 1)
    if len(parts) != 2 or parts[0] not in DIRS:
        return None
    base = os.path.realpath(DIRS[parts[0]])
    f = os.path.realpath(os.path.join(base, parts[1]))
    name = os.path.basename(f)
    if not f.startswith(base + os.sep) or not os.path.isfile(f) or os.path.splitext(f)[1] not in TYPES:
        return None
    if name.startswith(tuple(S["never_serve"].split("|"))):
        return None
    if set(os.path.relpath(f, base).split(os.sep)[:-1]) & set(S["never_serve_dirs"].split("|")):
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
            "<h1>Everything running in this sandbox</h1><ul><li><a href='/'>Start here</a>: every part of DERPYBase with a live demo and a walkthrough.</li><li><a href='/studio.html'>DERPYBase Studio</a>: the full Studio, with an AI ask box "
            "on this Space's small model.</li>%s<li><code>/mcp</code>: the sandbox MCP endpoint for your own AI. <code>/v1</code>: the "
            "small model. <a href='/health'>/health</a>: what the model is doing.</li></ul>%s<p>All data here is invented or openly "
            "licensed; each dataset shows its licence.</p>" % (live, ("<h2>In the code</h2><ul>%s</ul>" % code) if code else ""))


LOST = ("<!doctype html><meta charset=utf-8><title>Not here</title><body style='font:16px system-ui;margin:3em'>"
        "<h1>Nothing at this address</h1><p>This sandbox serves <a href='/'>DERPYBase Studio</a> and its pages, the MCP "
        "endpoint at <code>/mcp</code> for your own AI, and a small model at <code>/v1</code>.</p>")


class _Sink:
    """Where a HEAD answer's body goes."""
    def write(self, b):
        return len(b)

    def flush(self):
        pass


def first_visit(page, corner=True, studio=None):
    """Studio with one line ahead of its scripts: on a first visit (no choice saved), the ask box starts on this
    Space's model. A visitor's own choice always wins after that.
    studio: the Studio page whose provider rows decide the pick. The front pages (the house, all.html) hold no provider
    rows of their own; judged by themselves they fell back to the last choice and saved it for good (C103-F02)."""
    rows = page if studio is None else studio
    have = [p for p in S["studio_provider"].split("|") if ('"id": "%s"' % p) in rows or ('"id":"%s"' % p) in rows]
    pick = json.dumps({"provider": (have or S["studio_provider"].split("|")[-1:])[0], "base_url": "", "model": S["studio_model"]})
    line = ("<script>try{if(!localStorage.getItem('derpybase.ai')){var c=%s;c.base_url=location.origin+'/v1';"
            "localStorage.setItem('derpybase.ai',JSON.stringify(c));}}catch(e){}</script>" % pick)
    more = ""
    if APPS and corner:   # one small corner link to everything else here; it never covers the view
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
        if not os.path.exists(f):   # fail closed: never an unchecked download at run time (C49-F09)
            return None
        think = [] if S["thinking"] == "on" else ["--reasoning-budget", "0"]
        return [self.exe, "-m", f] + ["--host", "127.0.0.1", "--port", S["model_port"], "-c", S["context"],
<<<<<<< Updated upstream
                                   "-np", S["model_workers"], "--alias", S["studio_model"], "--jinja"] + think
=======
                                   "-np", S["model_workers"], "--alias", S["studio_model"], "--jinja"]
>>>>>>> Stashed changes

    def start(self):
        with self.lock:
            self.starts, self.ready, self.since = self.starts + 1, False, self.clock()
            args = self.args()
            if args is None:
                self.lines.append("No checked model file at %s; the model stays off (space.csv model_file)" % S["model_file"])
                self.exits.append("no model file")
                return
            self.proc = self.popen(args, cwd=os.path.dirname(self.exe) or None, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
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
    """asks_per_minute per visitor. Forgets visitors quiet for a minute and never holds more than limiter_max_keys (C49-F03)."""
    def __init__(self, per_minute, clock=time.monotonic):
        self.n, self.clock, self.seen, self.lock = int(per_minute), clock, defaultdict(deque), threading.Lock()
        self.cap, self.swept = int(S["limiter_max_keys"]), clock()

    def available(self, who):
        """Read only. Recheck and charge atomically once a worker is free."""
        with self.lock:
            q = self.seen.get(who)
            return self.n > 0 and (not q or len(q) < self.n or self.clock() - q[-self.n] > 60)

    def ok(self, who):
        with self.lock:
            self._forget()
            return self._ok(who)

    def _forget(self):
        t = self.clock()
        if t - self.swept < 60 and len(self.seen) < self.cap:
            return
        self.swept = t
        for k in [k for k, q in self.seen.items() if not q or t - q[-1] > 60]:
            del self.seen[k]
        while len(self.seen) >= self.cap:
            del self.seen[min(self.seen, key=lambda k: self.seen[k][-1])]

    def _ok(self, who):
        q, t = self.seen[who], self.clock()
        while q and t - q[0] > 60:
            q.popleft()
        if len(q) >= self.n:
            return False
        q.append(t)
        return True


def _number(v, top):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= top


def field_shapes(out):
    """Each passed field in the shape llama-server expects, or why not (recheck B05). The limits are space.csv rows."""
    if "model" in out and not isinstance(out["model"], str):
        return "model must be text"
    if "temperature" in out and not _number(out["temperature"], 2):
        return "temperature must be a number from 0 to 2"
    if "top_p" in out and not _number(out["top_p"], 1):
        return "top_p must be a number from 0 to 1"
    if "stop" in out:
        st = [out["stop"]] if isinstance(out["stop"], str) else out["stop"]
        cap = int(S["v1_max_stop_chars"])
        if not isinstance(st, list) or len(st) > int(S["v1_max_stops"]) or not all(isinstance(x, str) and 1 <= len(x) <= cap for x in st):
            return "stop must be text or up to %s texts, each 1 to %d characters" % (S["v1_max_stops"], cap)
    if "response_format" in out:
        rf = out["response_format"]
        if not isinstance(rf, dict) or set(rf) != {"type"} or rf["type"] not in S["v1_formats"].split("|"):
            return "response_format must be {\"type\": one of %s}" % S["v1_formats"].replace("|", ", ")
    return None


def chat_request(body):
    """What reaches the model: only the v1_fields rows, max_tokens a whole number from 1, cut to the max_tokens row,
    never streamed (C49-F02). A string says why the request is refused."""
    if not isinstance(body, dict):
        return "Not a chat request"
    msgs = body.get("messages")
    if not isinstance(msgs, list) or not msgs or not all(isinstance(m, dict) and isinstance(m.get("role"), str)
                                             and isinstance(m.get("content"), str) for m in msgs):
        return "messages must be a list of {role, content} with text in both"
    out = {k: body[k] for k in S["v1_fields"].split("|") if k in body}
    out["messages"] = [{"role": m["role"], "content": m["content"]} for m in msgs]   # nothing else reaches the template
    why = field_shapes(out)
    if why:
        return why
    cap = int(S["max_tokens"])
    mt = out.get("max_tokens", cap)
    if isinstance(mt, bool) or not isinstance(mt, int) or mt < 1:
        return "max_tokens must be a whole number from 1"
    out["max_tokens"], out["stream"] = min(mt, cap), False
    if S["thinking"] != "on":
        out["chat_template_kwargs"] = {"enable_thinking": False}
    return out


def make_handler(boxes, limiter, page, model_url, model=None, workers=None, queue=None, wait=None):
    # threaded, so a slow model answer never holds up the page or /mcp; every sandbox call goes to one worker thread
    one = ThreadPoolExecutor(max_workers=1)
    # the model answers model_workers asks at a time and model_queue more may wait for it; the rest hear it's busy,
    # so server threads never pile up on llama-server (audit3 CW-P2-2). The numbers are space.csv rows.
    workers = int(S["model_workers"]) if workers is None else workers
    queue = int(S["model_queue"]) if queue is None else queue
    wait = float(S["model_wait_seconds"]) if wait is None else wait
    admit, slots = threading.BoundedSemaphore(workers + queue), threading.BoundedSemaphore(workers)
    Base = serve.make_handler(boxes, run=lambda f, *a: one.submit(f, *a).result())

    class H(Base):
        def visitor(self):
            # The proxy in front appends the address it saw: take the entry trusted_proxy_hops from the right. What a
            # visitor writes to the left of it is theirs to invent, so it is never used (C49-F03).
            # every X-Forwarded-For header, in order: a second header must not hide the proxy's entry (recheck B03)
            xff = [x.strip() for h in (self.headers.get_all("X-Forwarded-For") or []) for x in h.split(",") if x.strip()]
            hops = int(S["trusted_proxy_hops"])
            if hops and len(xff) >= hops:
                return xff[-hops]
            return self.client_address[0]

        def same_site(self):
            """No Origin (curl, an MCP client); a v1_origins row; or Studio on this box: an http(s) Origin naming the
            Host it was sent to, by a v1_hosts name (C49-F04; recheck B01: a rebound name, "null" and odd schemes)."""
            sfs = [x.strip().lower() for x in (self.headers.get_all("Sec-Fetch-Site") or []) if x.strip()]
            if any(x not in ("same-origin", "same-site", "none") for x in sfs):
                return False
            origins = self.headers.get_all("Origin") or []
            if not origins:
                return True
            if len(origins) > 1:
                return False
            origin = origins[0]
            if origin in set(filter(None, S["v1_origins"].split("|"))):
                return True
            try:
                o = urllib.parse.urlsplit(origin)
                name = (o.hostname or "").lower()
            except ValueError:
                return False
            if "@" in o.netloc:   # userinfo has no place in an Origin (recheck round 2)
                return False
            return (o.scheme in ("http", "https") and name in set(S["v1_hosts"].split("|"))
                    and o.netloc.lower() == (self.headers.get("Host") or "").lower())

        def html(self, body=None, status=200):
            data = (page if body is None else body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def file(self, f):
            with open(f, "rb") as fh:
                data = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", TYPES[os.path.splitext(f)[1]])
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=300")
            self.end_headers()
            return self.wfile.write(data)

        def forward(self, method, body=None):
            req = urllib.request.Request(model_url + self.path.split("?", 1)[0], data=body, method=method, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return self.send(r.status, json.loads(r.read() or b"null"))
            except urllib.error.HTTPError as e:
                if e.code == 503 and model:   # llama-server answers 503 while it loads the model
                    return self.send(503, {"error": {"message": model.busy_message()}})
                return self.send(e.code, {"error": {"message": "The model said: HTTP %d" % e.code}})
            except (urllib.error.URLError, OSError):
                msg = model.busy_message() if model else "The model is still starting; try again in a minute"
                return self.send(503, {"error": {"message": msg}})

        def do_GET(self):
            p = self.path.split("?")[0]
            if p in ("/", "/index.html") and FRONT and os.path.isfile(FRONT):   # everything, with Studio one click in
                with open(FRONT, encoding="utf-8") as f:
                    return self.html(first_visit(f.read(), corner=False, studio=page))
            if p in ("/", "/index.html", "/studio.html"):
                return self.html()
            if p.lstrip("/") in FRONT_FILES and os.path.isfile(FRONT_FILES[p.lstrip("/")]):   # all.html, guide.json, guide.txt
                f = FRONT_FILES[p.lstrip("/")]
                if f.endswith(".html"):   # the long page's windows start their ask boxes on this model too
                    with open(f, encoding="utf-8") as fh:
                        return self.html(first_visit(fh.read(), corner=False, studio=page))
                return self.file(f)
            if p == "/v1/models":
                if not self.same_site():
                    return self.send(403, {"error": {"message": "Only Studio on this site may call /v1 from a browser"}})
                return self.bounded(None)
            if p == "/health":   # what the model is doing, with llama-server's last lines: no login needed to see why
                # "you": the address the limits count you as, so the trusted_proxy_hops row can be checked live
                return self.send(200, {"model": model.status() if model else {"state": "none"}, "you": self.visitor()})
            if p.lstrip("/") in PAGES:   # only the pages named in space.csv, never a path built from the request
                try:
                    with open(os.path.join(UX, p.lstrip("/")), encoding="utf-8") as f:
                        return self.html(f.read())
                except OSError:
                    return self.html(LOST, 404)
            if p == "/apps":
                return self.html(apps_page())
            f = app_file(p)
            if f:
                return self.file(f)
            if p == "/mcp":
                return Base.do_GET(self)
            return self.html(LOST, 404)

        def do_HEAD(self):   # pages check a file is there before fetching it (the bills page asks for bills.bin.gz)
            # HEAD answers exactly as GET would, headers and status, with the body dropped: one set of routes (C103-F07)
            if self.path.split("?")[0] in ("/v1/models", "/mcp"):
                self.send_response(405); self.send_header("Content-Length", "0"); self.end_headers(); return
            real, done = self.wfile, self.end_headers

            def headers_then_nothing():
                done()
                self.wfile = _Sink()
            self.end_headers = headers_then_nothing
            try:
                self.do_GET()
            finally:
                self.wfile = real
                del self.end_headers

        def do_POST(self):
            p = self.path.split("?")[0]
            if p.startswith("/link/"):
                return self.studio_link(p[len("/link/"):])
            if p != "/v1/chat/completions":
                return Base.do_POST(self)
            raw = serve.read_body(self, serve.LIMITS["max_body_kb"])
            if isinstance(raw, tuple):
                return self.send(raw[0], {"error": {"message": raw[1]}})
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return self.send(415, {"error": {"message": "Send Content-Type: application/json"}})
            if not self.same_site():
                return self.send(403, {"error": {"message": "Only Studio on this site may call /v1 from a browser"}})
            try:
                body = serve.parse_json(raw, b"{}")
            except ValueError:
                return self.send(400, {"error": {"message": "Not JSON"}})
            body = chat_request(body)
            if isinstance(body, str):
                return self.send(400, {"error": {"message": body}})
            return self.bounded(json.dumps(body).encode())

        def bounded(self, data):
            """Forward one chat ask inside the model's bounds (CW-P2-2): a full queue is a 503 at once, a long wait a 503."""
            if not model_url:
                return self.send(503, {"error": {"message": "This box runs no model; Studio falls back to Savant and the rules"}})
            who = self.visitor()
            if not limiter.available(who):
                return self.send(429, {"error": {"message": "Too many asks this minute; Studio's fallbacks will plan this one"}})
<<<<<<< Updated upstream
=======
            return self.bounded(json.dumps(body).encode())

        def bounded(self, data):
            """Forward one chat ask inside the model's bounds (CW-P2-2): a full queue is a 503 at once, a long wait a 503."""
>>>>>>> Stashed changes
            if not admit.acquire(blocking=False):
                return self.send(503, {"error": {"message": "The model is busy with other visitors' asks; Studio's fallbacks will plan this one"}})
            try:
                if not slots.acquire(timeout=wait):
                    return self.send(503, {"error": {"message": "The model is busy: waited %d s; Studio's fallbacks will plan this one" % wait}})
                try:
<<<<<<< Updated upstream
                    if not limiter.ok(who):
                        return self.send(429, {"error": {"message": "Too many asks this minute; Studio's fallbacks will plan this one"}})
                    return self.forward("GET" if data is None else "POST", data)
=======
                    return self.forward("POST", data)
>>>>>>> Stashed changes
                finally:
                    slots.release()
            finally:
                admit.release()
<<<<<<< Updated upstream

        def studio_link(self, what):
            """The Studio page's side of a link (modules/sandbox-mcp/link.py): only Studio on this site, JSON only.
            new: a pairing code + token; state: what the page shows, plus results of actions it ran; next: a long
            poll for the next action the visitor's AI sent; drop: the visitor pressed Disconnect."""
            if what not in ("new", "state", "next", "drop"):
                return self.send(404, {"error": "No such link call"})
            if not self.same_site():
                return self.send(403, {"error": "Only Studio on this site may link"})
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return self.send(415, {"error": "Send Content-Type: application/json"})
            raw = serve.read_body(self, int(link.LIMITS["link_state_kb"]))
            if isinstance(raw, tuple):
                return self.send(raw[0], {"error": raw[1]})
            try:
                body = serve.parse_json(raw, b"{}")
            except ValueError:
                return self.send(400, {"error": "Not JSON"})
            if not isinstance(body, dict):
                return self.send(400, {"error": "Send one JSON object"})
            try:
                if what == "new":
                    code, token = link.LINKS.new(self.visitor())
                    return self.send(200, {"code": code, "token": token, "mcp": "/mcp", "minutes": link.LIMITS["link_minutes"]})
                code, token = body.get("code"), body.get("token")
                if what == "state":
                    res = body.get("results") if isinstance(body.get("results"), list) else []
                    link.LINKS.post_state(code, token, body.get("state"), res[:10])
                    return self.send(200, {"ok": True})
                if what == "next":
                    return self.send(200, {"action": link.LINKS.next_action(code, token)})
                link.LINKS.drop(code, token)
                return self.send(200, {"ok": True})
            except link.Bad as e:
                return self.send(400, {"error": str(e)})
            except link.Busy as e:
                return self.send(503, {"error": str(e)})
            except link.Refused as e:
                return self.send(429 if "Too many" in str(e) else 404, {"error": str(e)})
=======
>>>>>>> Stashed changes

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
    print("DERPYBase sandbox on port %d: / Studio, /mcp, /v1" % a.port, flush=True)
    try:
        srv.serve_forever()
    finally:
        if proc:
            proc.stop()


if __name__ == "__main__":
    main()
