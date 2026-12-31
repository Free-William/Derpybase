#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the video-card rows: the Python and JavaScript readers agree on every case and with its expected mode,
the rows hang together, deliberate breaks of the rows are caught by the cases, and apply() sends Ollama exactly
what the rows say (against a stand-in server; no real model is touched). Run: python test_gpushare.py"""
import argparse
import copy
import http.server
import json
import os
import re
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gpushare as G  # noqa: E402

passed = failed = 0


def ok(c, what):
    global passed, failed
    if c:
        passed += 1
    else:
        failed += 1
        print("FAIL", what)


def signals(s):
    return {k: float(v) for k, _, v in (kv.partition("=") for kv in s.split(";") if kv)}


def js_modes(R, cases):
    prog = "const C=require(%s);const R=JSON.parse(require('fs').readFileSync(0,'utf8'));" \
           "console.log(JSON.stringify(R.cases.map(c=>C.decide(R,c.s).mode)))" % json.dumps(os.path.join(HERE, "card.js"))
    data = {"rules": R["rules"], "derived": R["derived"], "policy": R["policy"], "cases": [{"s": signals(c["signals"])} for c in cases]}
    return json.loads(subprocess.run(["node", "-e", prog], input=json.dumps(data), capture_output=True, text=True, check=True).stdout)


R = G.rows()
cases = R["cases"]

# 1. the twin: both readers, every case
py = [G.decide(R, signals(c["signals"]))["mode"] for c in cases]
js = js_modes(R, cases)
for c, p, j in zip(cases, py, js):
    ok(p == j, "%s: Python says %s, JavaScript says %s" % (c["id"], p, j))
    ok(p == c["expect"], "%s: expected %s, got %s (%s)" % (c["id"], c["expect"], p, c["why"]))

# 2. the rows hang together
modes = {m["id"] for m in R["modes"]}
names = {s["id"] for s in R["signals"]} | {d["id"] for d in R["derived"]} | {p["id"] for p in R["policy"]}
ok(all(r["mode"] in modes for r in R["rules"]), "every rule names a mode")
ok(not R["rules"][-1]["when"].strip(), "the last rule has no condition, so some mode always applies")
ok(modes == {r["mode"] for r in R["local-ai"]}, "every mode says what the local AI does, once")
ok(modes == {r["mode"] for r in R["share"]}, "every mode says what Studio does (engine room rows/share.csv)")
ok(modes <= {r["mode"] for r in R["rules"]}, "every mode can be reached by some rule")
for r in R["rules"]:
    for t in filter(None, re.split(r"\s+and\s+", r["when"].strip())):
        a, _, b = re.match(r"^(\w+)\s*(>=|<=|!=|=|>|<)\s*(\S+)$", t).groups()
        ok(a in names and (G.NUM.match(b) or b in names), "rule %s: %s names known signals" % (r["order"], t))
for d in R["derived"]:
    ok(all(x in names or G.NUM.match(x) for x in d["formula"].split()[::2]), "derived %s names known signals" % d["id"])
caps = {c["id"] for c in G.read("caps.csv", os.path.dirname(G.SHARE))}
ok(all(c in caps for r in R["share"] for c in filter(None, r["set_aside"].split("|"))), "Studio sets aside only capabilities the engine room probes")
sizes = {s["model"] for s in R["sizes"]}
ok(all(not s["smaller"] or s["smaller"] in sizes for s in R["sizes"]), "every smaller model is itself sized")
ok(all(c["expect"] in modes for c in cases) and {c["expect"] for c in cases} == modes, "the cases reach every mode")
ok(all(r["why"].strip() for t in ("modes", "rules", "local-ai", "signals", "policy", "forks") for r in R[t]), "every row says why")

# 3. a bad term is refused by both readers, not read as false
bad = copy.deepcopy(R)
bad["rules"][0]["when"] = "gpu_present ~ 0"
try:
    G.decide(bad, {})
    ok(False, "Python refuses a bad term")
except ValueError:
    ok(True, "Python refuses a bad term")
try:
    js_modes(bad, cases[:1])
    ok(False, "JavaScript refuses a bad term")
except subprocess.CalledProcessError:
    ok(True, "JavaScript refuses a bad term")

# 3b. formulas and numbers read the same in both readers: a dangling operator is refused, a malformed number is a name
for f in ("vram_total_mb +", "+", ""):
    try:
        G.formula(f, {})
        py_ok = False
    except ValueError:
        py_ok = True
    js = subprocess.run(["node", "-e", "try{require(%s).formula(%s,{});process.exit(1)}catch(e){process.exit(0)}" % (json.dumps(os.path.join(HERE, "card.js")), json.dumps(f))])
    ok(py_ok and js.returncode == 0, "both readers refuse the formula %r" % f)
for f in ("1.2.3 + 5", ". + 2", "-3 - .5", "4. + 0"):
    jsv = float(subprocess.run(["node", "-e", "console.log(require(%s).formula(%s,{}))" % (json.dumps(os.path.join(HERE, "card.js")), json.dumps(f))], capture_output=True, text=True).stdout)
    ok(G.formula(f, {}) == jsv, "both readers agree on %r (%s vs %s)" % (f, G.formula(f, {}), jsv))

# 4. deliberate breaks of the rows: the cases must notice each one
MUTANTS = [
    ("drop rule 2 (graphics first)", lambda M: M["rules"].pop(1)),
    ("Studio's share doubled", lambda M: [p.update(value="3072") for p in M["policy"] if p["id"] == "studio_mb"]),
    ("room ignores the desktop", lambda M: [d.update(formula="vram_total_mb - ai_need_mb") for d in M["derived"]]),
    (">= turned into >", lambda M: [r.update(when=r["when"].replace(">=", ">")) for r in M["rules"]]),
    ("rule 6 flipped to the AI on CPU (fork F2)", lambda M: [r.update(mode="ai_on_cpu") for r in M["rules"] if r["order"] == "6"]),
    ("no-card rule lost", lambda M: M["rules"].pop(0)),
    ("outside AI ignored", lambda M: [r.update(when="outside_ai = 9") for r in M["rules"] if r["order"] == "3"]),
]
for what, f in MUTANTS:
    M = copy.deepcopy(R)
    f(M)
    got = [G.decide(M, signals(c["signals"]))["mode"] for c in cases]
    ok(got != [c["expect"] for c in cases], "the cases catch: " + what)

# 5. apply() sends Ollama what the rows say (a stand-in server on this machine)
sent = []


ON_DISK = {"models": [{"name": "qwen3.5:9b", "size": 6600 * 2**20}]}   # what the stand-in has "on disk" (/api/tags)


class Stub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(ON_DISK if self.path == "/api/tags" else {"models": []}).encode())

    def do_POST(self):
        sent.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), Stub)
threading.Thread(target=srv.serve_forever, daemon=True).start()
for p in R["policy"]:
    if p["id"] == "ollama_url":
        p["value"] = "http://127.0.0.1:%d" % srv.server_port
loaded = [{"name": "qwen3.5:4b", "vram_mb": 3300}]
G.apply(R, G.plan(R, "card_to_pc"), loaded)
ok(sent == [("/api/generate", {"model": "qwen3.5:4b", "keep_alive": 0})], "card back to the PC: keep_alive 0 for the loaded model %s" % sent)
sent.clear()
G.apply(R, G.plan(R, "ai_on_cpu", "qwen3.5:4b"), loaded)
ok(len(sent) == 2 and sent[0][1] == {"model": "qwen3.5:4b", "keep_alive": 0}
   and sent[1][1] == {"model": "qwen3.5:2b", "keep_alive": "10m", "options": {"num_gpu": 0}},
   "graphics first: the model leaves the card, the smaller one loads with num_gpu 0 %s" % sent)
sent.clear()
G.apply(R, G.plan(R, "ai_holds", "qwen3.5:4b"), loaded)
ok(sent == [], "the AI keeps the card: Ollama is left alone")
sent.clear()
G.apply(R, G.plan(R, "ai_on_cpu", None), loaded)
ok(sent == [("/api/generate", {"model": "qwen3.5:4b", "keep_alive": 0})],
   "graphics first with no model named (watch --yes): the loaded model still leaves the card %s" % sent)


# 6. probing an unnamed size: Ollama's own list first, else count the whole card (never 0, which would read as "fits")
def probed(model):
    a = argparse.Namespace(model=model, ai=None, heavy=None, outside=None, studio_heavy=None, gpu=None, vram=8192)
    s, seen = G.probe(R, a)
    return s, seen, G.decide(R, s)["mode"]


s, seen, mode = probed("qwen3.5:9b")
ok(s["ai_need_mb"] == 6600 and mode == "ai_holds", "a model missing from sizes.csv is sized from Ollama's /api/tags (%s, %s)" % (s["ai_need_mb"], mode))
s, seen, mode = probed("mystery:70b")
ok(s["ai_need_mb"] == 8192 and mode == "ai_holds" and seen["notes"], "an unknown model counts as the whole card, not as fitting (%s, %s)" % (s["ai_need_mb"], mode))
s, seen, mode = probed("qwen3.5:4b")
ok(s["ai_need_mb"] == 3555 and mode == "shared", "a sized model is read from rows/sizes.csv (%s, %s)" % (s["ai_need_mb"], mode))
srv.shutdown()

print("%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
