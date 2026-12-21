# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Studio's side of the head-to-head: a local DuckDB behind zoom.html (standard library HTTP, one read-only DuckDB).

The steps are rows in steps.csv: each names the SQL a zoom level runs, with {county}, {robot} and {cohort} filled
from the click (bound as parameters, never pasted). The top level reads the layer's rolls; the levels below read the
fold (robot x month, attributes as of the month) and then the raw rows of one patient. Built once per database:
snap, fold and rolls (layer.py), cached in the DuckDB file. Usage: python server.py /tmp/scale-200.duckdb [port]"""
import csv
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layer  # noqa: E402

FEEL = os.path.join(HERE, "..", "..", "..", "..", "..", "..", "semantic-layer", "ux", "feel")
STEPS = {r["step"]: r for r in csv.DictReader(open(os.path.join(HERE, "steps.csv"), encoding="utf-8"))}
LOCK = threading.Lock()


def prepare(db):
    """snap, then fold (built from snap), then every roll. A table is built when it is missing, and fold again when snap
    was rebuilt, so a half-built file never serves (Codex review 12-19: one roll present used to skip all of them)."""
    con = duckdb.connect(db)
    have = {r[0] for r in con.execute("SELECT table_name FROM duckdb_tables()").fetchall()}
    L = layer.Layer()
    chain = [("snap", layer.SNAP), ("fold", layer.FOLD)] + [(st.split('"')[1], st) for st in L.roll_sql()]
    built = set()
    for name, sql in chain:   # rolls read the sources (asof); fold reads snap, so a rebuilt snap rebuilds fold
        if name not in have or (name == "fold" and "snap" in built):
            t = time.time()
            con.execute(sql)
            built.add(name)
            print("built %s in %.1f s" % (name, time.time() - t), flush=True)
    print("ready", flush=True)
    con.close()
    return duckdb.connect(db, read_only=True)


def tokens():
    css = {}
    for r in csv.DictReader(open(os.path.join(HERE, "tokens.csv"), encoding="utf-8")):
        css.setdefault(r["take"], []).append("--%s:%s;" % (r["var"], r["value"]))
    return ":root { %s }\nbody.takeB { %s }" % (" ".join(css["A"]), " ".join(css["B"]))


def plain(v):
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    if type(v).__name__ == "Decimal":
        return float(v)
    return str(v)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            page = open(os.path.join(HERE, "zoom.html"), encoding="utf-8").read().replace("/*TOKENS*/", tokens())
            return self.send(200, page, "text/html; charset=utf-8")
        if u.path in ("/feel.js", "/feel.css"):
            return self.send(200, open(os.path.join(FEEL, u.path[1:]), "rb").read(), "text/javascript" if u.path.endswith("js") else "text/css")
        if u.path == "/steps":
            return self.send(200, json.dumps(list(STEPS.values())), "application/json")
        if u.path == "/api":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            st = STEPS.get(q.get("step", ""))
            if not st:
                return self.send(404, "{}", "application/json")
            names = [n for n in st["params"].split("|") if n]
            args = [int(q[n]) if n == "robot" else q[n] for n in names]
            t = time.perf_counter()
            try:
                with LOCK:
                    cur = CON.cursor()
                out = {}
                for part in st["sql"].split(";;"):
                    nm, sql = part.split("::", 1)
                    res = cur.execute(sql.strip(), args if "?" in sql else [])
                    out[nm.strip()] = {"cols": [d[0] for d in res.description], "rows": [[plain(v) for v in r] for r in res.fetchall()]}
                out["server_ms"] = round((time.perf_counter() - t) * 1000, 1)
                return self.send(200, json.dumps(out), "application/json")
            except (duckdb.Error, KeyError, ValueError) as e:
                return self.send(400, json.dumps({"error": str(e).splitlines()[0]}), "application/json")
        self.send(404, "", "text/plain")


if __name__ == "__main__":
    CON = prepare(sys.argv[1])
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8539
    print("http://127.0.0.1:%d/" % port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
