# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A DERPYBase sandbox any cloud AI can use: an MCP server (streamable HTTP, JSON replies) over the reference kernel.

Paste its address into Claude (Add custom connector) or ChatGPT (Developer mode, no auth) and that AI can stage rows,
run the gate, read holds and receipts, and approve, each in its own throwaway store in memory. The tools, their
arguments and read-only flags are rows (rows/tools.csv), the limits are rows (rows/limits.csv), and the greeting is
rows (rows/about.csv). This file only reads them and calls the kernel's own functions.

    python modules/sandbox-mcp/serve.py --port 8711            # then http://127.0.0.1:8711/mcp

Standard library only. Single-threaded here, so each store (a SQLite connection) stays on one thread; a threaded host
passes make_handler a run function that does the same (space/gateway.py).
"""
import argparse
import csv
import json
import re
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpybase_mini as db  # noqa: E402
sys.path.insert(0, HERE)
import link  # noqa: E402  Studio links: a visitor's AI drives their open Studio page

PROTOCOL = "2025-06-18"
TYPES = {"string": "string", "array": "array", "boolean": "boolean", "object": "object"}
REQUIRED_ROW_KEYS = ("source_row", "entity", "attr", "source")
ROW_KEYS = ("source_row", "entity", "attr", "value", "source", "origin", "valid_from", "valid_to")


def rows(name):
    with open(os.path.join(HERE, "rows", name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


TOOLS = rows("tools")
LIMITS = {r["key"]: r["value"] for r in rows("limits")}
ABOUT = [r["line"] for r in rows("about")]


def schema(args):
    """An input schema from a tools.csv args cell: name:type:required:about, separated by |."""
    props, req = {}, []
    for part in filter(None, (args or "").split("|")):
        name, typ, need, about = part.split(":", 3)
        props[name] = {"type": TYPES[typ], "description": about}
        if typ == "array":
            props[name]["items"] = {"type": "object"}
        if need == "yes":
            req.append(name)
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


def tool_list():
    return [{"name": t["name"], "title": t["title"], "description": t["about"], "inputSchema": schema(t["args"]),
             "annotations": {"title": t["title"], "readOnlyHint": t["read_only"] == "yes",
                             "destructiveHint": False, "openWorldHint": False}} for t in TOOLS]


class Refused(Exception):
    pass


def parse_json(raw, empty):
    """JSON or ValueError: no NaN or Infinity, and nesting too deep for Python is refused, not a crash (recheck B02, B05)."""
    def no_constant(c):
        raise ValueError("%s is not a number here" % c)
    try:
        return json.loads(raw or empty, parse_constant=no_constant)
    except RecursionError:
        raise ValueError("nested too deeply")


def read_body(handler, limit_kb):
    """The request body, or (status, message) to refuse with. Content-Length must be a whole number from 0 to the
    limit (C49-F01: -1 used to read without end, "abc" dropped the connection); chunked bodies are refused."""
    if handler.headers.get_all("Transfer-Encoding"):   # any, even blank first (recheck round 2)
        return 411, "Send a Content-Length, not a chunked body"
    cls = handler.headers.get_all("Content-Length") or ["0"]
    if len(cls) > 1:
        return 400, "Send one Content-Length"
    cl = cls[0].strip()
    if not re.fullmatch(r"[0-9]{1,12}", cl):   # ASCII digits only: "\u00b2".isdigit() is True (recheck B02)
        return 400, "Content-Length must be a whole number"
    n = int(cl)
    if n > int(limit_kb) * 1024:
        return 413, "Request bigger than %s KB" % limit_kb
    return handler.rfile.read(n) if n else b""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def table(header, data):
    return [dict(zip(header, r)) for r in data]


def run_tool(conn, name, a, who="", visitor=""):
    t = next((x for x in TOOLS if x["name"] == name), None)
    if not t:
        raise Refused("No tool named %r" % name)
    if not isinstance(a, dict):
        raise Refused("arguments must be an object")
    props = schema(t["args"])["properties"]
    allowed = set(props)
    extra = set(a) - allowed
    if extra:
        raise Refused("Unknown argument(s): " + ", ".join(sorted(extra)))
    missing = [k for k in schema(t["args"])["required"] if a.get(k) in (None, "")]
    if missing:
        raise Refused("Missing argument(s): " + ", ".join(missing))
    for name, v in a.items():   # each argument has the type its tools.csv row says (C49-F07: "false" read as True)
        want = props[name]["type"]
        ok = {"string": isinstance(v, str), "array": isinstance(v, list), "boolean": isinstance(v, bool), "object": isinstance(v, dict)}[want]
        if not ok and v is not None:
            raise Refused("%s must be a %s" % (name, want))
    k = t["kernel"]
    if k == "about":
        return {"about": ABOUT, "tools": [x["name"] for x in TOOLS], "limits": {x: LIMITS[x] for x in LIMITS if x != "allowed_origins"}}
    if k == "example":
        out = []
        for batch, f in (("dictionary", "dictionary.csv"), ("customers", "customers.csv")):
            with open(os.path.join(ROOT, "kernel", "examples", f), newline="", encoding="utf-8") as fh:
                db.stage(conn, batch, [{c: (r.get(c) or None) if c in ROW_KEYS[3:] else r[c] for c in ROW_KEYS} for r in csv.DictReader(fh)])
            out.append(db.admit(conn, batch, now()))
        return {"admitted": [{"run": r["run_id"], "admitted": r["admitted"], "held": r["held"]} for r in out],
                "next": "Call holds to see what the gate held and why."}
    if k == "stage":
        rs = a["rows"]
        if not isinstance(rs, list) or not rs:
            raise Refused("rows must be a non-empty list")
        if len(rs) > int(LIMITS["max_rows_per_stage"]):
            raise Refused("This sandbox takes at most %s rows per batch" % LIMITS["max_rows_per_stage"])
        clean = []
        for i, r in enumerate(rs):
            if not isinstance(r, dict):
                raise Refused("row %d is not an object" % (i + 1))
            bad = set(r) - set(ROW_KEYS)
            if bad:
                raise Refused("row %d has unknown key(s) %s" % (i + 1, ", ".join(sorted(bad))))
            bad = [c for c in REQUIRED_ROW_KEYS
                   if isinstance(r.get(c), bool) or not isinstance(r.get(c), (str, int, float)) or str(r.get(c)).strip() == ""]
            if bad:
                raise Refused("row %d needs %s" % (i + 1, ", ".join(bad)))
            clean.append({c: (None if r.get(c) in (None, "") else str(r[c])) for c in ROW_KEYS})
        have = conn.execute("SELECT count(*) FROM intake").fetchone()[0]
        if have + len(clean) > int(LIMITS["max_rows_per_session"]):
            raise Refused("This sandbox is full: %s rows per conversation (it has %d). Start a new conversation for more."
                          % (LIMITS["max_rows_per_session"], have))
        db.stage(conn, a["batch"], clean)
        return {"staged": len(clean), "batch": a["batch"], "next": "Call admit to run the gate."}
    if k == "admit":
        r = db.admit(conn, a["batch"], a.get("at") or now())
        return {"run": r["run_id"], "admitted": r["admitted"], "held": r["held"], "note": r.get("note")}
    if k == "approve":
        db.approve(conn, a["entity"], "sandbox visitor", a["decision"], a.get("at") or now(), a.get("attr"))
        return {"approved": a["entity"] + ("." + a["attr"] if a.get("attr") else ""), "decision": a["decision"]}
    if k == "show":
        if a.get("valid_on") and not a.get("at"):
            raise Refused("valid_on needs at (the recorded time to read at)")
        if a.get("at"):
            return table(("entity", "attr", "value", "approval", "origin", "valid_from", "valid_to", "learned_at"),
                         db.believed(conn, a["at"], a.get("valid_on"), require_approved=bool(a.get("approved"))))
        return table(("entity", "attr", "value", "approval", "origin"), db.values(conn, require_approved=bool(a.get("approved"))))
    if k == "holds":
        out = table(("hold_id", "batch", "entity", "attr", "value", "code", "reason"), conn.execute(
            "SELECT hold_id, batch_id, entity, attr, value, code, reason FROM holds"
            " WHERE released_by IS NULL AND carried_to IS NULL ORDER BY hold_id").fetchall())
        # what the dictionary declares for the held attribute (allowed codes, meaning, type), so the AI reading the
        # hold needn't guess the domain from other rows
        for h in out:
            t = db._term(conn, h["attr"]) if h["attr"] else None   # the kernel's own dictionary read
            h["declared"] = {a: t[a] for a in ("meaning", "type", "unit", "allowed", "blank_meaning") if t and t[a]}
        return out
    if k == "receipts":
        return table(("step", "name", "check", "result", "detail"), db.receipts(conn, a["run"]))
    if k.startswith("studio_"):   # the visitor's open Studio page, through its pairing code (link.py); no store involved
        try:
            if k == "studio_look":
                return link.LINKS.look(a["code"], who, visitor)
            if k == "studio_plan":
                return link.LINKS.send(a["code"], {"action": "plan", "plan": a["plan"], "ask": a.get("ask") or ""}, who, visitor)
            if k == "studio_do":
                if a.get("action") == "plan":
                    raise Refused("Use studio_plan to send a dashboard plan, not studio_do")
                return link.LINKS.send(a["code"], {x: a[x] for x in ("action", "tile", "text", "viz", "filter", "field", "value") if a.get(x) is not None}, who, visitor)
        except link.Refused as e:
            raise Refused(str(e))
    raise Refused("Tool row %r names no kernel call this server knows" % name)


class Sandboxes:
    """One store per MCP session, in memory, gone after session_minutes idle; the oldest go first past max_sessions."""

    FULL, TOO_MANY, HELD = "full", "too many", "held"

    def __init__(self, clock=time.monotonic):
        self.clock, self.s, self.opened = clock, {}, {}

    def sweep(self):
        ttl = float(LIMITS["session_minutes"]) * 60
        for sid in [k for k, v in self.s.items() if self.clock() - v[1] > ttl]:
            self.drop(sid)

    def new(self, who=""):
        """A new sandbox's id, or FULL / TOO_MANY / HELD (this address already holds its share, all in use). Making room drops only a sandbox idle evict_idle_minutes; nobody
        in use is evicted, and one visitor opens at most new_sessions_per_minute (C49-F05)."""
        self.sweep()
        t = self.clock()
        for k in [k for k, v in self.opened.items() if not [x for x in v if t - x < 60]]:
            del self.opened[k]
        mine = [x for x in self.opened.get(who, []) if t - x < 60]
        if len(mine) >= int(LIMITS["new_sessions_per_minute"]):
            return self.TOO_MANY
        idle = float(LIMITS["evict_idle_minutes"]) * 60
        held = [k for k, v in self.s.items() if v[2] == who]
        if len(held) >= int(LIMITS["max_sessions_per_visitor"]):
            # one address holds only its share of the box (recheck B04); its own oldest idle seat makes room, so a
            # classroom's abandoned tabs don't lock the next student out for an hour (recheck round 2)
            own = min(held, key=lambda k: self.s[k][1])
            if t - self.s[own][1] < idle:
                return self.HELD
            self.drop(own)
        if len(self.s) >= int(LIMITS["max_sessions"]):
            oldest = min(self.s, key=lambda k: self.s[k][1])
            if t - self.s[oldest][1] < idle:
                return self.FULL
            self.drop(oldest)
        self.opened[who] = mine + [t]
        sid = uuid.uuid4().hex
        self.s[sid] = [db.connect(":memory:"), t, who]
        return sid

    def get(self, sid):
        v = self.s.get(sid)
        if v and self.clock() - v[1] <= float(LIMITS["session_minutes"]) * 60:
            v[1] = self.clock()   # refreshed before anything can sweep it (C49-F05's off-by-one)
            return v[0]
        if v:
            self.drop(sid)

    def drop(self, sid):
        v = self.s.pop(sid, None)
        if v:
            v[0].close()


def handle(boxes, msg, sid, who=""):
    """One JSON-RPC message: (reply or None, new session id or None, http status)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Not a JSON-RPC 2.0 request"}}, None, 400
    m, mid = msg["method"], msg.get("id")
    if m == "initialize":
        new = boxes.new(who)
        if new == boxes.TOO_MANY:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32002, "message": "Too many new sandboxes from here this minute"}}, None, 429
        if new == boxes.HELD:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32004, "message": "Your address already has %s sandboxes in use; one frees up after %s idle minutes" % (LIMITS["max_sessions_per_visitor"], LIMITS["evict_idle_minutes"])}}, None, 429
        if new == boxes.FULL:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32003, "message": "Every sandbox is in use; try again in a few minutes"}}, None, 503
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": PROTOCOL, "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "derpybase-sandbox", "title": "DERPYBase sandbox", "version": "0.1"},
            "instructions": " ".join(ABOUT)}}, new, 200
    conn = boxes.get(sid) if sid else None
    if conn is None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32001, "message": "Unknown or expired session: initialize again"}}, None, 404
    if mid is None:   # a notification (notifications/initialized and the like): accepted, no reply
        return None, None, 202
    if m == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}, None, 200
    if m == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": tool_list()}}, None, 200
    if m == "tools/call":
        p = msg.get("params") or {}
        if not isinstance(p, dict) or not isinstance(p.get("name"), str):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "params must be an object with a tool name"}}, None, 200
        try:
            out = run_tool(conn, p["name"], p.get("arguments") if p.get("arguments") is not None else {}, sid, who)
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
                                                            "structuredContent": {"result": out}, "isError": False}}, None, 200
        except (Refused, db.Refusal) as e:
            why = getattr(e, "reasons", None) or [str(e)]
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "Refused: " + "; ".join(why)}], "isError": True}}, None, 200
        except Exception as e:   # anything else is our bug, answered as one (never a dropped connection or a traceback)
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "Refused: the sandbox could not do that (%s)" % type(e).__name__}], "isError": True}}, None, 200
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "No method " + str(m)}}, None, 200


def make_handler(boxes, run=lambda f, *a: f(*a)):
    """run: how a call reaches the stores. Here directly; a threaded host passes one that hands every call to a
    single worker thread, since each store is a SQLite connection that lives on one thread."""
    origins = set(filter(None, LIMITS["allowed_origins"].split("|")))

    class H(BaseHTTPRequestHandler):
        server_version = "derpybase-sandbox/0.1"

        def log_message(self, *a):
            pass

        def send(self, status, body=None, sid=None):
            self.send_response(status)
            if sid:
                self.send_header("Mcp-Session-Id", sid)
            data = b"" if body is None else json.dumps(body).encode()
            if body is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def visitor(self):
            return self.client_address[0]

        def guard(self):
            given = self.headers.get_all("Origin") or []   # every Origin, even a blank first one (recheck round 2)
            if given and (len(given) > 1 or given[0] not in origins):
                self.send(403, {"error": "This origin may not call the sandbox"})
                return False
            if self.path.split("?")[0] != "/mcp":
                self.send(404, {"error": "The MCP endpoint is /mcp"})
                return False
            return True

        def do_GET(self):
            if self.path == "/":
                return self.send(200, {"name": "DERPYBase sandbox", "mcp": "/mcp", "about": ABOUT})
            if self.guard():
                self.send(405, {"error": "This server answers POST with JSON; it opens no event stream"})

        def do_DELETE(self):
            if self.guard():
                run(boxes.drop, self.headers.get("Mcp-Session-Id") or "")
                self.send(204)

        def do_POST(self):
            if not self.guard():
                return
            raw = read_body(self, LIMITS["max_body_kb"])
            if isinstance(raw, tuple):
                return self.send(raw[0], {"error": raw[1]})
            try:
                msg = parse_json(raw, b"null")
            except ValueError:
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not JSON"}})
            if isinstance(msg, list):
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Send one message per request"}})
            reply, new, status = run(handle, boxes, msg, self.headers.get("Mcp-Session-Id"), self.visitor())
            self.send(status, reply, new)

    return H


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8711)
    a = p.parse_args(argv)
    srv = HTTPServer((a.host, a.port), make_handler(Sandboxes()))
    print("DERPYBase sandbox MCP at http://%s:%d/mcp" % (a.host, srv.server_port))
    srv.serve_forever()


if __name__ == "__main__":
    main()
