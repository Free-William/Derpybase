"""The little door: a mail slot between an agent's container and this PC.

Agents stay in their container. When a job needs the PC itself (move six files into two folders), the
agent drops a request through its own slot: the pass the owner signed and the move list the owner looked at.
The door, which runs on the host and outside every agent's reach, checks the pass itself at the moment of
each step and does that one narrow file operation, or says no and changes nothing.

Three separate facts, never merged:
  available  - the door component was installed with this profile        (install.csv, profile rows)
  enabled    - the owner has it switched on, on this PC                    (enabled.csv)
  authorized - a pass for this person, agent, device, target, verbs, plan and time  (the signed pass)

Everything the door may do, every state and every refusal is a row in rows/. Code is only the checks and
the file operation. Standard library only.

  python door.py install STATE --profile personal|client      (host, at install)
  python door.py enable STATE on|off                           (owner)
  python door.py target STATE NAME FOLDER                      (owner names a folder the door may ever touch)
  python door.py grant STATE --person P --agent A --target NAME --plan plan.json --minutes 15 [--verbs mkdir,move]
  python door.py slot STATE INBOX_ROOT                         (host loop, one pass: each agent's slot)
  python door.py offer STATE                                   (any agent: what this install offers now; grants nothing)
  python door.py witness STATE --pilot P --agent A --as STATE  (a desktop pilot shows its steps on the same door)
  python door.py stop STATE | go STATE | revoke STATE PASS_ID | undo STATE PASS_ID | report STATE PASS_ID
"""
import csv
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"


def rows(name):
    with open(ROWS / f"{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def keyed(name, key):
    return {r[key]: r for r in rows(name)}


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def plan_hash(plan):
    return hashlib.sha256(canon(plan).encode()).hexdigest()


# ---------------------------------------------------------------- inside the container (no host access)

def propose(names, rules=None):
    """The move list, built inside the container from the selected names and the sort rule rows."""
    rules = sorted(rules or rows("sort_rules"), key=lambda r: int(r["order"]))
    ops, folders = [], []
    for name in sorted(names):
        for r in rules:
            if any(fnmatch(name.lower(), m) for m in r["match"].split("|")):
                if r["folder"] not in folders:
                    folders.append(r["folder"])
                ops.append({"verb": "move", "src": name, "dst": f"{r['folder']}/{name}", "why": r["why"]})
                break
    plan = [{"verb": "mkdir", "src": "", "dst": f, "why": "new folder"} for f in folders] + ops
    for i, op in enumerate(plan, 1):
        op["n"] = i
    return plan


def check_plan(plan):
    """Container-side sanity check a person can read: no two moves to one name, no name leaves the target."""
    problems, seen = [], set()
    for op in plan:
        for p in (op["src"], op["dst"]):
            if p and (p.startswith(("/", "\\")) or ".." in Path(p).parts or ":" in p):
                problems.append(f"step {op['n']}: {p!r} leaves the folder")
        if op["dst"] in seen:
            problems.append(f"step {op['n']}: two steps write {op['dst']!r}")
        seen.add(op["dst"])
    return problems


def tier_of(verbs):
    order = {"inside": 0, "slot": 1, "pilot": 2, "never": 3}
    v = keyed("verbs", "verb")
    return max((v[x]["tier"] for x in verbs), key=order.__getitem__)


def route(task_verbs, have_container=True):
    """Where a task runs. Inside work never falls back to the host: no container means queue or hand off."""
    tier = tier_of(task_verbs)
    if tier == "inside":
        return ("inside", None) if have_container else ("queued", "NO-ISOLATION")
    if tier == "slot":
        return ("slot", None) if have_container else ("queued", "NO-ISOLATION")
    if tier == "pilot":
        return ("handoff", "PILOT-NOT-GRANTED")
    return ("refused", "NEVER")


# ---------------------------------------------------------------- on the host (the door itself)

class Door:
    """The host side. STATE is a folder no agent container mounts: keys, switches, ledgers, private receipts."""

    def __init__(self, state, clock=None):
        self.state = Path(state)
        self.clock = clock or now_utc

    # files
    def _p(self, name):
        return self.state / name

    def _read(self, name, default=""):
        p = self._p(name)
        return p.read_text(encoding="utf-8").strip() if p.exists() else default

    def _csv(self, name):
        p = self._p(name)
        if not p.exists():
            return []
        with open(p, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def _append(self, name, row):
        p = self._p(name)
        new = not p.exists()
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)

    # the three facts
    def install(self, profile):
        prof = keyed("profiles", "profile")[profile]
        self.state.mkdir(parents=True, exist_ok=True)
        (self._p("install.csv")).write_text(f"key,value\nprofile,{profile}\ndoor_installed,{prof['door_installed']}\n",
                                            encoding="utf-8")
        if not self._p("device.id").exists():
            self._p("device.id").write_text("pc-" + secrets.token_hex(6), encoding="utf-8")
        if prof["door_installed"] == "yes" and not self._p("door.key").exists():
            self._p("door.key").write_text(secrets.token_hex(32), encoding="utf-8")
            try:
                os.chmod(self._p("door.key"), 0o600)
            except OSError:
                pass
        self.enable(prof["enabled_at_install"] == "yes", by="install")
        return prof

    def installed(self):
        return {r["key"]: r["value"] for r in self._csv("install.csv")}.get("door_installed") == "yes"

    def enable(self, on, by="owner"):
        self._append("enabled.csv", {"at": iso(self.clock()), "on": "yes" if on else "no", "by": by})

    def enabled(self):
        r = self._csv("enabled.csv")
        return bool(r) and r[-1]["on"] == "yes"

    def device(self):
        return self._read("device.id")

    def target(self, name, folder):
        self._append("targets.csv", {"name": name, "folder": str(Path(folder).resolve())})

    def targets(self):
        return {r["name"]: r["folder"] for r in self._csv("targets.csv")}

    def _sign(self, body):
        """The HMAC of a pass, or None when this PC has no usable key: an empty or missing door.key never signs and
        never accepts anything (AG-P1-09: an empty key used to give "" == "")."""
        key = self._read("door.key")
        if not key:
            return None
        return hmac.new(key.encode(), canon(body).encode(), hashlib.sha256).hexdigest()

    def grant(self, person, agent, target, plan, minutes=15, verbs=None):
        """The owner's tap. Binds person, agent, device, target, verbs, the exact plan and an expiry."""
        if not self.installed():
            raise SystemExit("NOT-INSTALLED: this PC has no door")
        if target not in self.targets():
            raise SystemExit(f"unknown target {target!r}: the owner names folders with `door.py target` first")
        verbs = sorted(set(verbs or [op["verb"] for op in plan]))
        v = keyed("verbs", "verb")
        bad = [x for x in verbs if v.get(x, {}).get("tier") != "slot"]
        if bad:
            raise SystemExit(f"a door pass carries only slot verbs; {bad} need a pilot grant or never happen")
        if not self._read("door.key"):
            raise SystemExit("NO-KEY: this PC's door key is missing or empty, so it can't sign a pass")
        t = self.clock()
        body = {"id": "pass-" + secrets.token_hex(5), "person": person, "agent": agent, "device": self.device(),
                "target": target, "verbs": verbs, "plan": plan_hash(plan), "steps": len(plan),
                "issued": iso(t), "expires": iso(t + timedelta(minutes=minutes))}
        g = dict(body, sig=self._sign(body))
        self.remember(g)
        return g

    def stop(self, on=True, by="owner"):
        self._append("stop.csv", {"at": iso(self.clock()), "on": "yes" if on else "no", "by": by})
        self.event("*", 0, "stop" if on else "go", "", "", "", by)

    def stopped(self):
        r = self._csv("stop.csv")
        return bool(r) and r[-1]["on"] == "yes"

    def revoke(self, pass_id, by="owner"):
        self._append("revoked.csv", {"at": iso(self.clock()), "pass": pass_id, "by": by})
        self.event(pass_id, 0, "revoked", "", "", "REVOKED")
        return self.report(pass_id)

    def revoked(self, pass_id):
        return any(r["pass"] == pass_id for r in self._csv("revoked.csv"))

    # what everyone may see (no paths) and what only the owner sees (paths)
    def event(self, pass_id, n, state, verb, item, code="", agent="", source="slot"):
        self._append("events.csv", {"at": iso(self.clock()), "pass": pass_id, "agent": agent, "n": n,
                                    "state": state, "verb": verb, "item": item, "code": code, "source": source})

    def offer(self):
        """What this install offers right now, for any agent (local or cloud) to read before it plans.
        Reading it grants nothing; it is how a cloud agent adapts to the box's features and state on the fly."""
        prof = {r["key"]: r["value"] for r in self._csv("install.csv")}
        live = [p for p in self._csv("passes.csv") if not self.revoked(p["pass"])
                and self.clock() < parse(p["expires"]) and len(self.done(p["pass"])) < int(p["steps"])]
        tiers = {}
        for v in rows("verbs"):
            tiers.setdefault(v["tier"], []).append(v["verb"])
        return {"profile": prof.get("profile", ""), "door_installed": self.installed(), "enabled": self.enabled(),
                "stopped": self.stopped(), "targets": sorted(self.targets()), "slot_verbs": tiers.get("slot", []),
                "pilot_verbs": tiers.get("pilot", []), "never": tiers.get("never", []),
                "live_passes": [{k: p[k] for k in ("pass", "agent", "target", "expires")} for p in live],
                "pilots": [r["pilot"] for r in rows("pilots")]}

    def witness(self, pilot, agent, state, verb="", note_item="", pass_id="pilot"):
        """A pilot (a cloud agent at the desktop through Remote Control or computer use) reports what it does,
        so the same door, avatar and badge show it. The door can't enforce a pilot's grant; it shows it, labelled."""
        known = keyed("pilots", "pilot")
        if pilot not in known:
            raise SystemExit(f"unknown pilot {pilot!r}; pilots are rows in rows/pilots.csv")
        if state not in keyed("states", "state"):
            raise SystemExit(f"unknown state {state!r}")
        self.event(pass_id, 0, state, verb, note_item, "", agent, source=pilot)

    def events(self):
        return self._csv("events.csv")

    def done(self, pass_id):
        return {int(r["n"]): r for r in self._csv("receipts.csv") if r["pass"] == pass_id and r["kind"] == "do"}

    # the checks, every step, at the moment of the step
    def check(self, g, agent, plan):
        if not self.installed():
            return "NOT-INSTALLED"
        if not self.enabled():
            return "NOT-ENABLED"
        if not isinstance(g, dict) or not isinstance(plan, list) or not all(isinstance(op, dict) for op in plan):
            return "BAD-REQUEST"
        body = {k: v for k, v in g.items() if k != "sig"}
        mine = self._sign(body)
        if mine is None:
            return "NO-KEY"
        if not hmac.compare_digest(mine, str(g.get("sig", ""))):
            return "BAD-SIG"
        if g["device"] != self.device():
            return "WRONG-DEVICE"
        if g["agent"] != agent:
            return "WRONG-AGENT"
        if self.revoked(g["id"]):
            return "REVOKED"
        if self.stopped():
            return "STOPPED"
        if self.clock() >= parse(g["expires"]):
            return "EXPIRED"
        if plan_hash(plan) != g["plan"]:
            return "PLAN-CHANGED"
        return ""

    def _inside(self, root, rel):
        """The real path for rel inside root, or None if it leaves root or passes through a link."""
        if not rel or rel.startswith(("/", "\\")) or ":" in rel or ".." in Path(rel).parts:
            return None
        p, cur = Path(root) / rel, Path(root)
        for part in Path(rel).parts:
            cur = cur / part
            if cur.is_symlink():
                return None
        try:
            p.resolve().relative_to(Path(root).resolve())
        except ValueError:
            return None
        return p

    @staticmethod
    def _move_no_clobber(src, dst):
        """Move without ever replacing dst. link+unlink fails if dst exists; Windows rename refuses too."""
        try:
            os.link(src, dst)
        except FileExistsError:
            raise
        except OSError:
            if os.name != "nt":
                raise
            os.rename(src, dst)       # Windows: raises FileExistsError if dst exists
            return
        os.unlink(src)

    def apply(self, g, agent, plan, between=None):
        """Do the plan through the slot, step by step, checking the pass before each step."""
        code = self.check(g, agent, plan)
        pid = g.get("id", "?")
        if code:
            self.event(pid, 0, "blocked", "", "", code, agent)
            return {"pass": pid, "blocked": code, "completed": [], "pending": [op["n"] for op in plan]}
        done = self.done(pid)
        if len(done) == len(plan):
            self.event(pid, 0, "blocked", "", "", "REPLAY", agent)
            return {"pass": pid, "blocked": "REPLAY", "completed": sorted(done), "pending": []}
        self.event(pid, 0, "granted", "", "", "", agent)
        root = self.targets()[g["target"]]
        verbs = keyed("verbs", "verb")
        out = {"pass": pid, "blocked": "", "completed": sorted(done), "pending": []}
        for op in plan:
            n = op["n"]
            if n in done:
                continue
            if out["blocked"]:
                out["pending"].append(n)
                continue
            code = self.check(g, agent, plan)          # again, at the moment of the step
            tier = verbs.get(op["verb"], {}).get("tier")
            if not code and tier == "pilot":
                code = "PILOT-NOT-GRANTED"
            elif not code and tier != "slot":
                code = "NEVER"
            elif not code and op["verb"] not in g["verbs"]:
                code = "VERB-NOT-GRANTED"
            src = self._inside(root, op["src"]) if op["src"] else None
            dst = self._inside(root, op["dst"])
            if not code and (dst is None or (op["src"] and src is None)):
                code = "OUTSIDE-TARGET"
            if not code and op["src"] and not src.is_file():
                code = "MISSING"
            if not code and dst.exists():
                code = "CONFLICT"
            item = f"item-{n}"
            if code:
                self.event(pid, n, "blocked", op["verb"], item, code, agent)
                if code in ("REVOKED", "STOPPED", "EXPIRED"):
                    out["blocked"] = code
                    out["pending"].append(n)
                else:
                    out.setdefault("refused", []).append((n, code))
                continue
            self.event(pid, n, "acting", op["verb"], item, "", agent)
            sha = ""
            try:
                if op["verb"] == "mkdir":
                    dst.mkdir()
                else:
                    sha = hashlib.sha256(src.read_bytes()).hexdigest()
                    self._move_no_clobber(src, dst)
            except FileExistsError:
                self.event(pid, n, "blocked", op["verb"], item, "CONFLICT", agent)
                out.setdefault("refused", []).append((n, "CONFLICT"))
                continue
            self._append("receipts.csv", {"at": iso(self.clock()), "pass": pid, "n": n, "kind": "do",
                                          "verb": op["verb"], "src": op["src"], "dst": op["dst"], "sha256": sha})
            self.event(pid, n, "completed", op["verb"], item, "", agent)
            out["completed"].append(n)
            if between:
                between(self, op)
        if not out["blocked"] and not out["pending"]:
            self.event(pid, 0, "completed", "", "", "", agent)
        return out

    def report(self, pass_id):
        """What completed, what remains, which moves can be undone safely right now."""
        steps = [r for r in self._csv("receipts.csv") if r["pass"] == pass_id]
        did = [r for r in steps if r["kind"] == "do"]
        undone = {int(r["n"]) for r in steps if r["kind"] == "undo"}
        g = next((r for r in self._csv("passes.csv") if r["pass"] == pass_id), None)
        root = self.targets().get(g["target"]) if g else None
        safe, unsafe = [], []
        leaving = set()       # files a safe undo would take out again, newest first, as undo() does
        for r in sorted(did, key=lambda r: -int(r["n"])):
            n = int(r["n"])
            if n in undone:
                continue
            why = self._undo_ok(root, r) if root else "MISSING"
            if r["verb"] == "mkdir" and why == "CONFLICT" and root:
                d = Path(root) / r["dst"]
                if d.is_dir() and {p.relative_to(root).as_posix() for p in d.iterdir()} <= leaving:
                    why = ""
            if not why and r["verb"] != "mkdir":
                leaving.add(r["dst"])
            if why:
                unsafe.append([n, why])
            else:
                safe.append(n)
        safe.sort()
        total = int(g["steps"]) if g else len(did)
        return {"pass": pass_id, "completed": sorted(int(r["n"]) for r in did),
                "remaining": total - len(did), "undo_safe": safe, "undo_blocked": unsafe, "undone": sorted(undone)}

    def _undo_ok(self, root, r):
        # undo walks the same paths as the move did, so it gets the same check: inside the folder, never through a
        # link (AG-P1-09: a folder swapped for a link after the job would otherwise pull files in from outside)
        here = self._inside(root, r["dst"])
        back = self._inside(root, r["src"]) if r["verb"] != "mkdir" else None
        if here is None or (r["verb"] != "mkdir" and back is None):
            return "OUTSIDE-TARGET"
        if r["verb"] == "mkdir":
            d = here
            return "" if d.is_dir() and not any(d.iterdir()) else "CONFLICT"
        if not here.is_file():
            return "MISSING"
        if back.exists():
            return "CONFLICT"
        return ""

    def remember(self, g):
        """The door keeps its own copy of each pass's binding facts (not the signature) for reports."""
        self._append("passes.csv", {"pass": g["id"], "person": g["person"], "agent": g["agent"],
                                    "target": g["target"], "steps": g["steps"], "expires": g["expires"]})

    def undo(self, pass_id, by="owner"):
        """The owner's undo: newest first. A taken name is never replaced: both files stay, the conflict is shown."""
        rep = {"undone": [], "kept_both": [], "missing": []}
        g = next((r for r in self._csv("passes.csv") if r["pass"] == pass_id), None)
        root = self.targets()[g["target"]] if g else next(iter(self.targets().values()))
        steps = [r for r in self._csv("receipts.csv") if r["pass"] == pass_id]
        undone = {int(r["n"]) for r in steps if r["kind"] == "undo"}
        for r in sorted((r for r in steps if r["kind"] == "do"), key=lambda r: -int(r["n"])):
            n = int(r["n"])
            if n in undone:
                continue
            why = self._undo_ok(root, r)
            if why == "OUTSIDE-TARGET":
                rep.setdefault("refused", []).append(n)
                self.event(pass_id, n, "blocked", "undo", f"item-{n}", "OUTSIDE-TARGET", by)
                continue
            if r["verb"] == "mkdir" and why:
                rep["kept_both"].append(n)       # folder not empty: leave it, say so
                self.event(pass_id, n, "blocked", "undo", f"item-{n}", "CONFLICT", by)
                continue
            if why == "CONFLICT":
                rep["kept_both"].append(n)
                self.event(pass_id, n, "blocked", "undo", f"item-{n}", "CONFLICT", by)
                continue
            if why == "MISSING":
                rep["missing"].append(n)
                self.event(pass_id, n, "blocked", "undo", f"item-{n}", "MISSING", by)
                continue
            if r["verb"] == "mkdir":
                self._inside(root, r["dst"]).rmdir()
            else:
                try:
                    self._move_no_clobber(self._inside(root, r["dst"]), self._inside(root, r["src"]))
                except FileExistsError:
                    rep["kept_both"].append(n)
                    self.event(pass_id, n, "blocked", "undo", f"item-{n}", "CONFLICT", by)
                    continue
            self._append("receipts.csv", {"at": iso(self.clock()), "pass": pass_id, "n": n, "kind": "undo",
                                          "verb": r["verb"], "src": r["dst"], "dst": r["src"], "sha256": r["sha256"]})
            self.event(pass_id, n, "completed", "undo", f"item-{n}", "", by)
            rep["undone"].append(n)
        return rep

    def slot(self, inbox_root):
        """One pass of the host loop. The agent is the slot the request came through, never what it claims."""
        out = []
        for d in sorted(Path(inbox_root).iterdir()):
            if not d.is_dir():
                continue
            agent = d.name
            for req in sorted(d.glob("req-*.json")):
                try:
                    body = json.loads(req.read_text(encoding="utf-8"))
                    g, plan = body["pass"], body["plan"]
                    # a request is a dict holding a pass (a dict with a text id) and a plan (a list of dicts); any
                    # other shape is a refused request, never a crash of the host loop (AG-P1-09)
                    if (not isinstance(g, dict) or not isinstance(g.get("id", "?"), str) or not isinstance(plan, list)
                            or not all(isinstance(op, dict) for op in plan)):
                        raise TypeError("not a pass and a plan")
                except (ValueError, KeyError, TypeError, IndexError, UnicodeDecodeError):
                    out.append((agent, req.name, {"blocked": "BAD-REQUEST"}))
                    req.rename(req.with_suffix(".bad"))
                    continue
                self.event(g.get("id", "?"), 0, "requested", "", "", "", agent)
                res = self.apply(g, agent, plan)
                out.append((agent, req.name, res))
                req.rename(req.with_suffix(".done"))
        return out


def snapshot(root):
    """Every file and folder under root with a content hash, for before/after comparisons."""
    root = Path(root)
    snap = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        snap[rel] = "dir" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return snap


def diff(before, after):
    gone = sorted(set(before) - set(after))
    new = sorted(set(after) - set(before))
    changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
    return {"gone": gone, "new": new, "changed": changed}


def build_page(replay, out, live=False):
    """The Work / Watch / Play page: page.html plus the rows and a challenge replay, nothing else.
    live=True returns the page for Derpy Home: no replay, it asks Home for this PC's own events."""
    sys.path.insert(0, str(HERE))
    import challenge
    data = {"rows": {n: rows(n) for n in ("states", "holds", "controls", "crew", "pilots", "views")},
            "files": {"selected": challenge.FILES, "other": challenge.NOT_SELECTED},
            "replay": [] if live else json.loads(replay.read_text(encoding="utf-8")), "live": live}
    with open(HERE.parent / "tabletop" / "rows" / "theme_names.csv", newline="", encoding="utf-8") as f:
        data["rows"]["kaiju"] = list(csv.DictReader(f))
    sys.path.insert(0, str(HERE.parent.parent / "semantic-layer" / "ux" / "pagekit"))
    import pagekit                                    # the one page filler: a missing marker stops the build
    html = pagekit.fill(pagekit.read(HERE / "page.html"), {"/*DATA*/null": pagekit.js(data, ensure_ascii=False)},
                        "door page.html")
    if live:
        return html
    out.parent.mkdir(parents=True, exist_ok=True)
    pagekit.write(out, html)
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("install"); s.add_argument("state"); s.add_argument("--profile", required=True,
                                                                          choices=list(keyed("profiles", "profile")))
    s = sub.add_parser("enable"); s.add_argument("state"); s.add_argument("on", choices=["on", "off"])
    s = sub.add_parser("target"); s.add_argument("state"); s.add_argument("name"); s.add_argument("folder")
    s = sub.add_parser("grant"); s.add_argument("state"); s.add_argument("--person", required=True)
    s.add_argument("--agent", required=True); s.add_argument("--target", required=True)
    s.add_argument("--plan", required=True); s.add_argument("--minutes", type=int, default=15)
    s.add_argument("--verbs", default="")
    for c in ("stop", "go"):
        s = sub.add_parser(c); s.add_argument("state")
    for c in ("revoke", "undo", "report"):
        s = sub.add_parser(c); s.add_argument("state"); s.add_argument("pass_id")
    s = sub.add_parser("slot"); s.add_argument("state"); s.add_argument("inbox_root")
    s = sub.add_parser("propose"); s.add_argument("names", nargs="+")
    s = sub.add_parser("offer"); s.add_argument("state")
    s = sub.add_parser("page"); s.add_argument("--replay", default=str(HERE / "runs" / "challenge-1" / "replay.json"))
    s.add_argument("--out", default=str(HERE / "views" / "door.html"))
    s = sub.add_parser("witness"); s.add_argument("state"); s.add_argument("--pilot", required=True)
    s.add_argument("--agent", required=True); s.add_argument("--as", dest="st", required=True)
    s.add_argument("--verb", default=""); s.add_argument("--what", default="")
    a = ap.parse_args(argv)
    if a.cmd == "propose":
        plan = propose(a.names)
        print(json.dumps(plan, indent=1))
        for p in check_plan(plan):
            print("check:", p, file=sys.stderr)
        return 0
    if a.cmd == "page":
        print(build_page(Path(a.replay), Path(a.out)))
        return 0
    d = Door(a.state)
    if a.cmd == "install":
        print(json.dumps(d.install(a.profile), indent=1))
    elif a.cmd == "enable":
        d.enable(a.on == "on")
    elif a.cmd == "target":
        d.target(a.name, a.folder)
    elif a.cmd == "grant":
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        g = d.grant(a.person, a.agent, a.target, plan, a.minutes, [v for v in a.verbs.split(",") if v] or None)
        print(json.dumps(g, indent=1))
    elif a.cmd == "offer":
        print(json.dumps(d.offer(), indent=1))
    elif a.cmd == "witness":
        d.witness(a.pilot, a.agent, a.st, a.verb, a.what)
    elif a.cmd == "stop":
        d.stop(True)
    elif a.cmd == "go":
        d.stop(False)
    elif a.cmd == "revoke":
        print(json.dumps(d.revoke(a.pass_id), indent=1))
    elif a.cmd == "undo":
        print(json.dumps(d.undo(a.pass_id), indent=1))
    elif a.cmd == "report":
        print(json.dumps(d.report(a.pass_id), indent=1))
    elif a.cmd == "slot":
        for agent, name, res in d.slot(a.inbox_root):
            print(agent, name, json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
