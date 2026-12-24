# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Piloting: an outside AI drives a Studio tab a person is watching, with the same steps the coach uses.

The person's browser tab and their AI meet at a short pairing code. Either side can start it:
  - the AI calls pilot_open and hands the person a link (…/suite/suite.html?pilot=CODE), or
  - the person presses "Let my AI pilot this tab" in the coach, which asks POST /pilot/new for a code, and tells
    their AI the code; the AI calls pilot_join with it.
The AI then sends steps with pilot_send. They are the coach's own verbs (semantic-layer/ux/suite/trainer/rows/
verbs.csv), never state: the tab plays each one on the real controls, visibly, keeps it in the Steps tab to rewind,
and posts back what happened and the workbook rows (POST /pilot/CODE/report), which the AI reads with pilot_read.

Nothing here touches a store, a file or an account: a pilot is a queue of steps in memory that goes when idle
(rows/limits.csv pilot_minutes). Only the session that opened or joined a code can send to it. The tab checks every
step again against its own fields and views before it plays it, and holds the rest with the reason.
Standard library only; every call takes the one lock, so the HTTP routes and the MCP worker can share it.
"""
import csv
import os
import re
import secrets
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I/L: a code is read aloud and typed
CODE = re.compile(r"^[A-Z2-9]{3}-[A-Z2-9]{3}$")


def _verbs():
    for base in (os.path.join(ROOT, "semantic-layer", "ux", "suite", "trainer"), os.path.join(ROOT, "_apps", "suite", "trainer")):
        p = os.path.join(base, "rows", "verbs.csv")
        if os.path.exists(p):
            with open(p, newline="", encoding="utf-8") as f:
                return {r["verb"]: r for r in csv.DictReader(f)}
    return {}


def _public_url():
    p = os.path.join(HERE, "space", "space.csv")
    if os.path.exists(p):
        with open(p, newline="", encoding="utf-8") as f:
            return {r["key"]: r["value"] for r in csv.DictReader(f)}.get("public_url", "")
    return ""


VERBS = _verbs()
PUBLIC = _public_url()
WATCH = {"studio": "/suite/suite.html?pilot={code}"}


class Refused(Exception):
    pass


class Pilots:
    def __init__(self, limits, clock=time.monotonic):
        self.L, self.clock, self.p, self.lock = limits, clock, {}, threading.Lock()

    def _sweep(self):
        ttl = float(self.L.get("pilot_minutes", 60)) * 60
        for c in [k for k, v in self.p.items() if self.clock() - v["touched"] > ttl]:
            del self.p[c]
        while len(self.p) >= int(self.L.get("max_pilots", 200)):
            del self.p[min(self.p, key=lambda k: self.p[k]["touched"])]

    def _new(self, owner, surface):
        self._sweep()
        code = None
        while not code or code in self.p:
            code = "".join(secrets.choice(ALPHABET) for _ in range(3)) + "-" + "".join(secrets.choice(ALPHABET) for _ in range(3))
        self.p[code] = {"owner": owner, "surface": surface, "batches": [], "reports": [], "state": None, "touched": self.clock(), "polled": None}
        return code

    def _get(self, code):
        self._sweep()
        code = (code or "").strip().upper()
        v = self.p.get(code) if CODE.match(code) else None
        if not v:
            raise Refused("No pilot with code %r (codes last %s minutes idle; open a new one)" % (code, self.L.get("pilot_minutes", 60)))
        v["touched"] = self.clock()
        return code, v

    def _watching(self, v):
        if v["polled"] is None:
            return "not yet: nobody has opened the link"
        ago = self.clock() - v["polled"]
        return "yes" if ago < 15 else "not for %d seconds (the tab may be closed)" % ago

    def _link(self, v, code, base=None):
        path = WATCH[v["surface"]].format(code=code)
        base = base if base is not None else PUBLIC
        return (base + path) if base else path

    # ---- MCP tools (rows/tools.csv kernel pilot_*) ----
    def tool(self, kind, a, sid):
        with self.lock:
            if kind == "pilot_verbs":
                return {"verbs": [{"verb": k, "args": [x for x in v["args"].split("|") if x], "a_person_does": v["person_does"], "about": v["about"]} for k, v in VERBS.items()],
                        "how": "Send steps like {\"verb\": \"put_field\", \"field\": \"students\", \"shelf\": \"y\"}. Read pilot_read first: it lists the tab's dataset, fields and views."}
            if kind == "pilot_open":
                surface = a.get("surface") or "studio"
                if surface not in WATCH:
                    raise Refused("Surfaces you can pilot here: " + ", ".join(sorted(WATCH)))
                code = self._new(sid, surface)
                v = self.p[code]
                return {"code": code, "link": self._link(v, code),
                        "tell_the_person": "Open this link and watch: %s . Every step I send plays there on the real buttons, and you can rewind or take your turn." % self._link(v, code),
                        "next": "Wait until pilot_read says watching: yes, then read its fields and send steps with pilot_send."}
            if kind == "pilot_join":
                code, v = self._get(a["code"])
                if v["owner"] and v["owner"] != sid:
                    raise Refused("Another conversation already pilots %s" % code)
                v["owner"] = sid
                return {"code": code, "joined": True, "watching": self._watching(v), "next": "Read pilot_read for the tab's fields, then pilot_send."}
            code, v = self._get(a["code"])
            if v["owner"] != sid:
                raise Refused("Only the conversation that opened or joined %s can use it" % code)
            if kind == "pilot_send":
                steps = a["steps"]
                if not isinstance(steps, list) or not steps:
                    raise Refused("steps must be a non-empty list")
                if len(steps) > int(self.L.get("max_steps_per_send", 40)):
                    raise Refused("At most %s steps per send" % self.L.get("max_steps_per_send", 40))
                bad = []
                for i, s in enumerate(steps):
                    if not isinstance(s, dict) or s.get("verb") not in VERBS:
                        bad.append("step %d: unknown verb %r (pilot_verbs lists them)" % (i + 1, s.get("verb") if isinstance(s, dict) else s))
                        continue
                    want = set(x for x in VERBS[s["verb"]]["args"].split("|") if x)
                    extra = set(s) - want - {"verb"}
                    if extra:
                        bad.append("step %d: %s takes %s, not %s" % (i + 1, s["verb"], ", ".join(sorted(want)) or "nothing", ", ".join(sorted(extra))))
                if bad:
                    raise Refused("; ".join(bad))
                if len(v["batches"]) >= int(self.L.get("max_batches", 200)):
                    raise Refused("This pilot has had its fill of sends; open a new one")
                n = len(v["batches"]) + 1
                v["batches"].append({"n": n, "from": (a.get("from") or "Your AI")[:40], "say": (a.get("say") or "")[:200], "steps": [{k: str(x)[:120] for k, x in s.items()} for s in steps]})
                return {"sent": n, "steps": len(steps), "watching": self._watching(v), "next": "Call pilot_read with after=%d to see what played and what was held." % (n - 1)}
            if kind == "pilot_read":
                after = int(a.get("after") or 0)
                return {"code": code, "watching": self._watching(v), "tab": v["state"], "reports": [r for r in v["reports"] if r.get("n", 0) > after],
                        "sent": len(v["batches"])}
        raise Refused("Unknown pilot call " + kind)

    # ---- the tab's side, over plain HTTP from the same origin ----
    def http(self, method, path, body, host=None):
        base = (("http://" if host.split(":")[0] in ("127.0.0.1", "localhost") else "https://") + host) if host else None   # the address the tab itself came from
        with self.lock:
            parts = path.strip("/").split("/")
            if method == "POST" and parts == ["pilot", "new"]:
                code = self._new(None, "studio")
                return 200, {"code": code, "link": self._link(self.p[code], code, base), "tell_your_ai": "Connect to %s/mcp and call pilot_join with code %s." % (base or PUBLIC or "this sandbox", code)}
            if len(parts) < 2 or parts[0] != "pilot":
                return 404, {"error": "no such pilot route"}
            try:
                code, v = self._get(parts[1])
            except Refused as e:
                return 404, {"error": str(e)}
            if method == "GET" and len(parts) == 2:
                v["polled"] = self.clock()
                after = int((body or {}).get("after") or 0)
                return 200, {"code": code, "paired": bool(v["owner"]), "batches": [b for b in v["batches"] if b["n"] > after]}
            if method == "POST" and len(parts) == 3 and parts[2] in ("report", "state"):
                if not isinstance(body, dict):
                    return 400, {"error": "a report is a JSON object"}
                v["polled"] = self.clock()
                if parts[2] == "state":
                    v["state"] = {k: body.get(k) for k in ("dataset", "view", "shelves", "filters", "fields", "views", "datasets", "rows")}
                else:
                    v["reports"].append({k: body.get(k) for k in ("n", "done", "held", "steps", "rows")})
                    v["reports"] = v["reports"][-50:]
                return 200, {"ok": True}
            return 404, {"error": "no such pilot route"}
