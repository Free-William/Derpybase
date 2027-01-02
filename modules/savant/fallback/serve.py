# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The savant as a local, no-download model for Studio's Ask box (EXPERIMENT).

Speaks the same OpenAI-shaped protocol the Ask box uses for any provider: POST /v1/chat/completions with a system
message (the contract + the field list: one 'id | role | name | grain | approval | meaning' line per field) and a user message
(the question). It answers with ONE JSON object in choices[0].message.content:

  {"title": ..., "tiles": [{"title", "rows": [dimension ids], "vals": [measure ids], "viz", "why", "topN"?, "sort"?}],
   "refusals": [...]}

The answer comes from the question model (questions/question_weights.csv: about 66 rows of weights, CPU, no
download): it can only pick fields from the list it was given, and it refuses when no measure fits. It does not chat. A system message that starts 'Explain' gets the template explanation of the rows in the user
message instead (explain/explain.csv).
Anything it can't express in a tile (a filter, say) goes into 'refusals' in plain words instead of being dropped
silently. The Ask box's gates check every tile as they would any model's.

  python fallback/serve.py [--port 8701]                    then: base_url http://127.0.0.1:8701/v1, model savant
  python fallback/serve.py --ask FIELDS.txt "question"      one answer, printed
"""
import argparse
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "questions"), os.path.join(os.path.dirname(HERE), "explain"),
                os.path.dirname(HERE)]

MEASURE_ROLES = {"measure", "metric", "value"}
DIM_ROLES = {"dimension", "attribute", "date", "time", "category"}
ASKER = None


def asker():
    global ASKER
    if ASKER is None:
        import questions as Q  # noqa: E402
        ASKER = Q.Asker()
    return ASKER


def fields_from_prompt(text):
    """Field lines 'id | role | name | grain | approval | meaning' (Studio's Ask box) or the five-column shape without
    approval: the last column is the meaning. Roles other than measure and the dimension kinds (e.g. 'filter') are
    left out, since the Ask box offers them neither as rows nor as vals."""
    fields = []
    for line in text.splitlines():
        # a column break is a '|' with a space on either side; value lists inside a meaning use a bare 'A|B'
        parts = [p.strip() for p in re.split(r"\s+\|\s*|\s*\|\s+", line.strip().strip("-* "))]
        if len(parts) < 2 or not parts[0] or " " in parts[0]:
            continue
        parts += [""] * (3 - len(parts))            # 'id | role' alone (no names): the id stands in for the name
        role = parts[1].lower()
        kind = "measure" if role in MEASURE_ROLES else "dimension" if role in DIM_ROLES else None
        if not kind:
            continue
        f = {"subject": parts[0], "kind": kind, "caption": parts[2] or parts[0],
             "description": parts[-1] if len(parts) > 3 else ""}
        if f["caption"] == f["subject"]:
            f["caption"] = f["subject"].split(".")[-1].replace("_", " ")
        vals = re.search(r"(?:values?|allowed)\s*[:=]\s*(.+)$", f["description"], re.I)
        f["values"] = [v.strip() for v in re.split(r"[|,]", vals.group(1))] if vals else []
        fields.append(f)
    return {"fields": fields}


def avoid_pairs(text):
    """Lines '- MEASURE by FIELD: reason' under the 'Never group a number by a field ... avoid it with' block."""
    out, on = {}, False
    for line in text.splitlines():
        if re.match(r"\s*never group a number by", line, re.I):
            on = True
            continue
        m = re.match(r"\s*-\s*(\S+)\s+by\s+(\S+?)\s*:\s*(.*)$", line) if on else None
        if m:
            out[(m.group(1), m.group(2))] = m.group(3).strip()
        elif on and line.strip() and not line.strip().startswith("-"):
            on = False
    return out


def answer(layer, question, avoid=None):
    spec = asker().ask(layer, question)
    if spec["measure"] == "refuse" or not layer["fields"]:
        why = spec.get("why") or "no fields"
        return {"title": question.strip()[:80], "tiles": [],
                "refusals": ["No measure in this layer fits the question (%s). The savant only builds charts from "
                             "the layer's own fields; a language model may help with this one." % why]}
    cap = {f["subject"]: f["caption"] for f in layer["fields"]}
    held = None
    if spec["by"] and (spec["measure"], spec["by"]) in (avoid or {}):
        held = "Not grouped by %s: %s" % (cap[spec["by"]], avoid[(spec["measure"], spec["by"])])
        if spec["top"]:     # a ranking needs the grouping: say so, and offer the plain total labelled as one
            held += ". Top %s isn't shown either, since there is nothing left to rank." % spec["top"]
        spec = dict(spec, by="", top="")
    tile = {"title": ("Total " + cap[spec["measure"]][:1].lower() + cap[spec["measure"]][1:] if held else
                      cap[spec["measure"]] + (" by " + cap[spec["by"]] if spec["by"] else "")),
            "rows": [spec["by"]] if spec["by"] else [], "vals": [spec["measure"]],
            "viz": "bars" if spec["by"] else "table", "why": "savant: " + spec.get("why", "")}
    out = {"title": tile["title"], "tiles": [tile], "refusals": [held] if held else []}
    if spec["top"]:
        tile["topN"] = max(1, min(50, int(spec["top"])))
        tile["sort"] = "desc"
        tile["title"] = "Top %s %s" % (tile["topN"], tile["title"])
        out["title"] = tile["title"]
    if spec["filter"]:
        out["refusals"].append("Filter %s is not applied: tiles carry no filters. Add it on the canvas."
                               % spec["filter"].replace("=", " = "))
    return out


def explain_rows(user, rewrite=None):
    """'subject | attr | value | note' lines -> template explanation by default (W09/T17).
    An optional model rewrite is kept only when faithful.check passes; otherwise the template is served."""
    import faithful
    rows = []
    for line in user.splitlines():
        p = [x.strip() for x in line.split("|")]
        if len(p) >= 4:
            rows.append({"subject": p[0], "attr": p[1], "value": p[2], "note": " | ".join(p[3:]), "origin": "savant"})
    if not rows:
        return "There are no rows to explain."
    res = faithful.explain_default(rows, rewrite=rewrite)
    return res["text"] or "There are no rows to explain."


def completion(body):
    msgs = body.get("messages") or []
    system = "\n".join(m.get("content", "") for m in msgs if m.get("role") == "system")
    user = next((m.get("content", "") for m in reversed(msgs) if m.get("role") == "user"), "")
    if system.lower().startswith("explain"):
        content = explain_rows(user)
    else:
        question = user.strip().split("\n\n")[0]   # the question; anything after a blank line is context for LLMs
        content = json.dumps(answer(fields_from_prompt(system), question, avoid_pairs(system)), ensure_ascii=False)
    return {"id": "savant-%d" % int(time.time() * 1000), "object": "chat.completion", "created": int(time.time()),
            "model": "savant", "choices": [{"index": 0, "finish_reason": "stop",
                                             "message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}


def length(headers):
    sizes = headers.get_all("Content-Length", [])
    if len(sizes) != 1 or "Transfer-Encoding" in headers or not re.fullmatch(r"[0-9]{1,12}", sizes[0].strip()):
        raise ValueError("invalid body length")
    return int(sizes[0])


def request_body(data):
    def reject(value):
        raise ValueError("non-finite number")
    body = json.loads(data, parse_constant=reject)
    msgs = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(msgs, list) or any(
            not isinstance(m, dict) or not isinstance(m.get("role"), str)
            or not isinstance(m.get("content"), str) for m in msgs):
        raise ValueError("invalid messages")
    return body


class Handler(BaseHTTPRequestHandler):
    origin = None

    def allow_origin(self):
        origins = self.headers.get_all("Origin", [])
        self.origin = None
        if not origins:
            return True
        match = re.fullmatch(r"https?://(?:localhost|127[.]0[.]0[.]1|\[::1\])(?::([0-9]{1,5}))?",
                             origins[0], re.I | re.ASCII)
        if len(origins) != 1 or not match or int(match[1] or 0) > 65535:
            self._send(403, {"error": {"message": "Only local browser origins are allowed"}})
            return False
        self.origin = origins[0]
        return True

    def _send(self, code, obj):
        self.send_response(code)
        if self.origin:
            self.send_header("Access-Control-Allow-Origin", self.origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        if code == 204:
            return self.end_headers()
        data = json.dumps(obj).encode("utf-8")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        if not self.allow_origin():
            return
        self._send(204, {})

    def do_GET(self):
        if not self.allow_origin():
            return
        if self.path.rstrip("/").endswith("/models"):
            return self._send(200, {"object": "list", "data": [{"id": "savant", "object": "model", "owned_by": "derpybase"}]})
        self._send(404, {"error": {"message": "only /v1/models and /v1/chat/completions"}})

    def do_POST(self):
        if not self.allow_origin():
            return
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._send(404, {"error": {"message": "only /v1/chat/completions"}})
        try:
<<<<<<< Updated upstream
            n = length(self.headers)
=======
            cl = (self.headers.get("Content-Length") or "0").strip()
            if not re.fullmatch(r"[0-9]{1,12}", cl):   # -1 would read until the client hangs up (audit3 AG-P1-03)
                return self._send(400, {"error": {"message": "Content-Length must be a whole number from 0"}})
            n = int(cl)
>>>>>>> Stashed changes
            if n > 2_000_000:
                return self._send(413, {"error": {"message": "request too large"}})
            if len(self.headers.get_all("Content-Type", [])) != 1 or self.headers.get_content_type() != "application/json":
                return self._send(415, {"error": {"message": "Send application/json"}})
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError("incomplete body")
            body = request_body(raw)
            self._send(200, completion(body))
        except (ValueError, KeyError, RecursionError) as e:
            self._send(400, {"error": {"message": "bad request: %s" % e}})

    def log_message(self, *a):
        pass


def row_port():
    """The port comes from Studio's provider row (semantic-layer/ux/byom/providers.csv, id savant), so the row and the
    server can't drift. 8701 is below Derpy Home's ports (8765 up), so both run side by side (12-12)."""
    import csv
    import urllib.parse
    path = os.path.join(HERE, "..", "..", "..", "semantic-layer", "ux", "byom", "providers.csv")
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["id"] == "savant":
                    return urllib.parse.urlsplit(r["base_url"]).port or 8701
    except OSError:
        pass
    return 8701


def serve(port=None, host="127.0.0.1"):
    port = port or row_port()
    srv = ThreadingHTTPServer((host, port), Handler)
    return srv


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--ask", nargs=2, metavar=("FIELDS", "QUESTION"))
    x = ap.parse_args()
    if x.ask:
        with open(x.ask[0], encoding="utf-8") as f:
            print(json.dumps(answer(fields_from_prompt(f.read()), x.ask[1]), indent=2))
    else:
        s = serve(x.port)
        print("savant on http://127.0.0.1:%d/v1 (model 'savant'); Ctrl+C stops it" % s.server_address[1])
        s.serve_forever()
