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

PROTOCOL = "2025-06-18"
TYPES = {"string": "string", "array": "array", "boolean": "boolean"}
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


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def table(header, data):
    return [dict(zip(header, r)) for r in data]


def _parse_content_length(headers, max_bytes):
    """Parse Content-Length strictly: reject negative or non-integer values before reading."""
    raw = headers.get("Content-Length")
    if raw is None or raw == "":
        return 0, None
    try:
        n = int(raw.strip())
    except ValueError:
        return None, 400
    if n < 0:
        return None, 400
    if n > max_bytes:
        return None, 413
    return n, None


def run_tool(conn, name, a):
    if not isinstance(name, str) or not name:
        raise Refused("Tool name must be a string")
    if not isinstance(a, dict):
        raise Refused("Tool arguments must be an object")
    t = next((x for x in TOOLS if x["name"] == name), None)
    if not t:
        raise Refused("No tool named %r" % name)
    sch = schema(t["args"])
    allowed = set(sch["properties"])
    extra = set(a) - allowed
    if extra:
        raise Refused("Unknown argument(s): " + ", ".join(sorted(extra)))
    missing = [k for k in sch["required"] if a.get(k) in (None, "")]
    if missing:
        raise Refused("Missing argument(s): " + ", ".join(missing))
    for k, v in a.items():
        if v is None:
            continue
        want = sch["properties"][k]["type"]
        if want == "string" and not isinstance(v, str):
            raise Refused("Argument %s must be a string" % k)
        if want == "boolean" and not isinstance(v, bool):
            raise Refused("Argument %s must be a boolean" % k)
        if want == "array" and not isinstance(v, list):
            raise Refused("Argument %s must be a list" % k)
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
        cur_rows = conn.execute("SELECT COUNT(*) FROM intake").fetchone()[0]
        max_sess = int(LIMITS.get("max_rows_per_session", 2000))
        if cur_rows + len(rs) > max_sess:
            raise Refused("This sandbox takes at most %d rows per session" % max_sess)
        clean = []
        for i, r in enumerate(rs):
            if not isinstance(r, dict):
                raise Refused("row %d is not an object" % (i + 1))
            bad = set(r) - set(ROW_KEYS)
            if bad:
                raise Refused("row %d has unknown key(s) %s" % (i + 1, ", ".join(sorted(bad))))
            req_missing = [c for c in ("source_row", "entity", "attr", "source") if r.get(c) in (None, "")]
            if req_missing:
                raise Refused("row %d is missing required key(s): %s" % (i + 1, ", ".join(req_missing)))
            clean.append({c: (None if r.get(c) in (None, "") else str(r[c])) for c in ROW_KEYS})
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
    raise Refused("Tool row %r names no kernel call this server knows" % name)


class Sandboxes:
    """One store per MCP session, in memory, gone after session_minutes idle; the oldest go first past max_sessions."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.s = clock, {}

    def sweep(self):
        ttl = float(LIMITS["session_minutes"]) * 60
        for sid in [k for k, v in self.s.items() if self.clock() - v[1] > ttl]:
            self.drop(sid)
        while len(self.s) >= int(LIMITS["max_sessions"]):
            self.drop(min(self.s, key=lambda k: self.s[k][1]))

    def new(self):
        self.sweep()
        sid = uuid.uuid4().hex
        self.s[sid] = [db.connect(":memory:"), self.clock()]
        return sid

    def get(self, sid):
        self.sweep()
        v = self.s.get(sid)
        if v:
            v[1] = self.clock()
            return v[0]

    def drop(self, sid):
        v = self.s.pop(sid, None)
        if v:
            v[0].close()


def handle(boxes, msg, sid):
    """One JSON-RPC message: (reply or None, new session id or None, http status)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Not a JSON-RPC 2.0 request"}}, None, 400
    m, mid = msg["method"], msg.get("id")
    if m == "initialize":
        new = boxes.new()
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
        p = msg.get("params")
        if not isinstance(p, dict):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "params must be an object"}}, None, 200
        args = p.get("arguments")
        if args is None:
            args = {}
        try:
            out = run_tool(conn, p.get("name"), args)
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
                                                            "structuredContent": {"result": out}, "isError": False}}, None, 200
        except (Refused, db.Refusal) as e:
            why = getattr(e, "reasons", None) or [str(e)]
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "Refused: " + "; ".join(why)}], "isError": True}}, None, 200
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

        def guard(self):
            o = self.headers.get("Origin")
            if o and o not in origins:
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
            max_bytes = int(LIMITS["max_body_kb"]) * 1024
            n, err = _parse_content_length(self.headers, max_bytes)
            if err == 400:
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Content-Length"}})
            if err == 413:
                return self.send(413, {"error": "Request bigger than %s KB" % LIMITS["max_body_kb"]})
            try:
                msg = json.loads(self.rfile.read(n) or b"null")
            except ValueError:
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not JSON"}})
            if isinstance(msg, list):
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Send one message per request"}})
            reply, new, status = run(handle, boxes, msg, self.headers.get("Mcp-Session-Id"))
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
