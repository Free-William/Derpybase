# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Studio links: a visitor's own AI drives the Studio page they have open, through this sandbox's MCP tools.

The page asks for a link (the visitor presses Connect), shows its pairing code, posts a summary of what it shows
(fields, board, how a plan must look) and waits for actions. The visitor tells their AI the code; the AI calls
studio_look / studio_plan / studio_do with it. Actions go only to that page, which checks them with Studio's own
gates and builds them in front of the visitor. Nothing is stored past link_minutes and nothing reaches any store.

The code is what an AI needs; the page also holds a token, so knowing a code never lets anyone read or answer for
the page. Limits are rows (rows/limits.csv), the actions are rows (rows/studio_actions.csv)."""
import collections
import csv
import os
import secrets
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"   # no 0/O, 1/I/L: a code is read aloud and typed by people


def _rows(name):
    with open(os.path.join(HERE, "rows", name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


LIMITS = {r["key"]: r["value"] for r in _rows("limits")}
ACTIONS = _rows("studio_actions")


class Refused(Exception):
    pass


def norm(code):
    return "".join(ch for ch in str(code or "").upper() if ch in ALPHABET)


class Links:
    def __init__(self, clock=time.monotonic):
        self.clock, self.lock = clock, threading.Condition()
        self.links, self.born = {}, collections.defaultdict(list)

    def _sweep(self):
        life = float(LIMITS["link_minutes"]) * 60
        for c in [c for c, l in self.links.items() if self.clock() - l["used"] > life]:
            del self.links[c]

    def new(self, who=""):
        """A link for one page: (code shown as XXXX-XXXX, token the page keeps), or a sentence saying why not."""
        with self.lock:
            self._sweep()
            t = self.clock()
            self.born[who] = [b for b in self.born[who] if t - b < 60]
            if len(self.born[who]) >= int(LIMITS["links_per_minute"]):
                raise Refused("Too many new links from here this minute")
            if len(self.born) > 5000:   # forget quiet addresses so the counter can't grow without end
                for k in [k for k, v in self.born.items() if not v]:
                    del self.born[k]
            while len(self.links) >= int(LIMITS["max_links"]):
                del self.links[min(self.links, key=lambda c: self.links[c]["used"])]
            code = "".join(secrets.choice(ALPHABET) for _ in range(8))
            while code in self.links:
                code = "".join(secrets.choice(ALPHABET) for _ in range(8))
            token = secrets.token_urlsafe(24)
            self.links[code] = {"token": token, "used": t, "state": None, "queue": [], "results": [], "n": 0}
            self.born[who].append(t)
            return code[:4] + "-" + code[4:], token

    def _page(self, code, token):
        self._sweep()
        l = self.links.get(norm(code))
        if not l or not secrets.compare_digest(l["token"], str(token or "")):
            raise Refused("No such link (or it expired): press Connect again on the page")
        l["used"] = self.clock()
        return l

    def _ai(self, code):
        self._sweep()
        l = self.links.get(norm(code))
        if not l:
            raise Refused("No Studio page has that code (or it expired). Ask the visitor for the code under 'Connect your own AI' on their page.")
        l["used"] = self.clock()
        return l

    # ---------------------------------------------------------------- the page's side (same-site HTTP only)
    def post_state(self, code, token, state, results=None):
        with self.lock:
            l = self._page(code, token)
            l["state"] = state
            for r in results or []:
                l["results"] = (l["results"] + [r])[-10:]
            self.lock.notify_all()

    def next_action(self, code, token, wait=None):
        """The page's long poll: the oldest queued action, or None after link_wait_seconds."""
        wait = float(LIMITS["link_wait_seconds"]) if wait is None else wait
        end = self.clock() + wait
        with self.lock:
            while True:
                l = self._page(code, token)
                if l["queue"]:
                    return l["queue"].pop(0)
                left = end - self.clock()
                if left <= 0:
                    return None
                self.lock.wait(min(left, 5))

    def drop(self, code, token):
        with self.lock:
            self._page(code, token)
            self.links.pop(norm(code), None)

    # ---------------------------------------------------------------- the AI's side (MCP tools)
    def look(self, code):
        with self.lock:
            l = self._ai(code)
            if l["state"] is None:
                return {"connected": True, "note": "The page is connected but hasn't described itself yet; try again in a few seconds."}
            return {"connected": True, "page": l["state"], "actions": ACTIONS, "your_last_results": l["results"][-5:],
                    "queued": len(l["queue"])}

    def send(self, code, action):
        known = {a["action"]: a for a in ACTIONS}
        if action.get("action") not in known:
            raise Refused("Unknown action %r; studio_look lists the ones there are" % action.get("action"))
        need = known[action["action"]]["needs"]
        if need and action.get(need) in (None, "", {}):
            raise Refused("%s needs %s" % (action["action"], need))
        if action["action"] == "say" and len(str(action.get("text"))) > 280:
            raise Refused("say takes at most 280 characters")
        with self.lock:
            l = self._ai(code)
            if len(l["queue"]) >= int(LIMITS["link_queue"]):
                raise Refused("The page has %d actions waiting; let it catch up, then call studio_look" % len(l["queue"]))
            l["n"] += 1
            action = dict(action, id=l["n"])
            l["queue"].append(action)
            self.lock.notify_all()
            return {"sent": action["action"], "id": l["n"], "next": "The page builds it in front of the visitor. Call studio_look in a few seconds for the result (gates passed or held, and why)."}


LINKS = Links()
