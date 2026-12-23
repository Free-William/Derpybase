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
MAX_REQ_BYTES = 1_048_576
WIN_RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)


def _bad_segment(part):
    if not part or part in (".", ".."):
        return True
    if any(ord(ch) < 32 for ch in part):
        return True
    if part.endswith((".", " ")):
        return True
    if part.split(".", 1)[0].lower() in WIN_RESERVED:
        return True
    return False


def _folder_sha(folder):
    return hashlib.sha256(str(Path(folder).resolve()).encode("utf-8")).hexdigest()


def _overlaps(a, b):
    a, b = Path(a).resolve(), Path(b).resolve()
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        try:
            x.relative_to(y)
            return True
        except ValueError:
            pass
    return False


def _valid_plan(plan):
    if not isinstance(plan, list) or not plan:
        return False
    seen_n = set()
    for op in plan:
        if not isinstance(op, dict):
            return False
        n = op.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0 or n in seen_n:
            return False
        seen_n.add(n)
        if not isinstance(op.get("verb"), str) or not op["verb"]:
            return False
        if not isinstance(op.get("src"), str) or not isinstance(op.get("dst"), str):
            return False
    return True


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
    if not _valid_plan(plan):
        return ["plan is malformed: each step needs a unique positive n and string verb/src/dst"]
    problems, seen = [], set()
    for op in plan:
        for p in (op["src"], op["dst"]):
            if not p:
                continue
            parts = Path(p).parts
            if (p.startswith(("/", "\\")) or ":" in p or not parts
                    or ".." in parts or any(_bad_segment(part) for part in parts)):
                problems.append(f"step {op['n']}: {p!r} leaves the folder")
        key = op["dst"].lower()
        if key in seen:
            problems.append(f"step {op['n']}: two steps write {op['dst']!r}")
        seen.add(key)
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

    @staticmethod
    def _is_link(path):
        p = Path(path)
        if p.is_symlink():
            return True
        if hasattr(p, "is_junction") and p.is_junction():
            return True
        if os.name == "nt":
            try:
                if os.lstat(p).st_file_attributes & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                    return True
            except OSError:
                pass
        return False

    def target(self, name, folder):
        if not isinstance(name, str) or not name:
            raise SystemExit("target name must be a non-empty string")
        fp = Path(folder)
        if self._is_link(fp):
            raise SystemExit("OUTSIDE-TARGET: target folder may not be a symlink or junction")
        resolved = fp.resolve()
        if _overlaps(resolved, self.state.resolve()):
            raise SystemExit("OUTSIDE-TARGET: target folder may not overlap door state")
        self._append("targets.csv", {"name": name, "folder": str(resolved)})

    def targets(self):
        return {r["name"]: r["folder"] for r in self._csv("targets.csv")}

    def _sign(self, body):
        key = self._read("door.key")
        return hmac.new(key.encode(), canon(body).encode(), hashlib.sha256).hexdigest() if key else ""

    def grant(self, person, agent, target, plan, minutes=15, verbs=None):
        """The owner's tap. Binds person, agent, device, target, folder hash, verbs, the exact plan and an expiry."""
        if not self.installed():
            raise SystemExit("NOT-INSTALLED: this PC has no door")
        if not self._read("door.key"):
            raise SystemExit("BAD-SIG: door.key is missing or empty")
        if target not in self.targets():
            raise SystemExit(f"unknown target {target!r}: the owner names folders with `door.py target` first")
        if not isinstance(minutes, (int, float)) or isinstance(minutes, bool) or minutes <= 0:
            raise SystemExit("minutes must be positive")
        if not _valid_plan(plan):
            raise SystemExit("invalid plan: steps must have unique positive n and string verb/src/dst")
        if verbs is None:
            verbs = sorted(set(op["verb"] for op in plan))
        else:
            verbs = sorted(set(verbs))
        if not verbs:
            raise SystemExit("a door pass must carry at least one slot verb")
        v = keyed("verbs", "verb")
        bad = [x for x in verbs if v.get(x, {}).get("tier") != "slot"]
        if bad:
            raise SystemExit(f"a door pass carries only slot verbs; {bad} need a pilot grant or never happen")
        t = self.clock()
        folder_sha = _folder_sha(self.targets()[target])
        body = {"id": "pass-" + secrets.token_hex(5), "person": person, "agent": agent, "device": self.device(),
                "target": target, "folder_sha": folder_sha, "verbs": verbs, "plan": plan_hash(plan), "steps": len(plan),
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
                and not self.spent(p["pass"])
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

    def spent(self, pass_id):
        return any(
            r["pass"] == pass_id and r.get("source") == "slot"
            and r["state"] == "completed" and str(r.get("n", "")) == "0"
            for r in self._csv("events.csv")
        )

    # the checks, every step, at the moment of the step
    def check(self, g, agent, plan):
        if not self.installed():
            return "NOT-INSTALLED"
        if not self.enabled():
            return "NOT-ENABLED"
        if not isinstance(g, dict) or not _valid_plan(plan):
            return "BAD-SIG"
        body = {k: v for k, v in g.items() if k != "sig"}
        expected = self._sign(body)
        sig = g.get("sig")
        if not expected or not isinstance(sig, str):
            return "BAD-SIG"
        if not hmac.compare_digest(expected, sig):
            return "BAD-SIG"
        for req_key in ("id", "device", "agent", "target", "verbs", "plan", "steps", "expires"):
            if req_key not in g:
                return "BAD-SIG"
        if not isinstance(g["verbs"], list) or not isinstance(g["expires"], str):
            return "BAD-SIG"
        if g["device"] != self.device():
            return "WRONG-DEVICE"
        if g["agent"] != agent:
            return "WRONG-AGENT"
        if self.revoked(g["id"]):
            return "REVOKED"
        if self.stopped():
            return "STOPPED"
        try:
            exp = parse(g["expires"])
        except ValueError:
            return "BAD-SIG"
        if self.clock() >= exp:
            return "EXPIRED"
        if plan_hash(plan) != g["plan"] or g["steps"] != len(plan):
            return "PLAN-CHANGED"
        root = self.targets().get(g["target"])
        if not root or _folder_sha(root) != g.get("folder_sha"):
            return "OUTSIDE-TARGET"
        return ""

    def _inside(self, root, rel):
        """The real path for rel inside root, or None if it leaves root, hits door state, uses bad names, or passes through a link."""
        if not isinstance(rel, str) or not rel or "\x00" in rel:
            return None
        if rel.startswith(("/", "\\")) or ":" in rel:
            return None
        parts = Path(rel).parts
        if not parts or any(_bad_segment(part) for part in parts):
            return None
        root_p = Path(root)
        if self._is_link(root_p):
            return None
        root_res = root_p.resolve()
        if _overlaps(root_res, self.state.resolve()):
            return None
        p, cur = root_p / rel, root_p
        for part in parts:
            cur = cur / part
            if self._is_link(cur):
                return None
        try:
            p_res = p.resolve()
            p_res.relative_to(root_res)
        except (ValueError, OSError):
            return None
        if _overlaps(p_res, self.state.resolve()):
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
        pid = g.get("id", "?") if isinstance(g, dict) else "?"
        pending_all = [op["n"] for op in plan if isinstance(op, dict) and "n" in op] if isinstance(plan, list) else []
        code = self.check(g, agent, plan)
        if code:
            self.event(pid, 0, "blocked", "", "", code, agent)
            return {"pass": pid, "blocked": code, "completed": [], "pending": pending_all}
        done = self.done(pid)
        if len(done) == len(plan) or self.spent(pid):
            self.event(pid, 0, "blocked", "", "", "REPLAY", agent)
            return {"pass": pid, "blocked": "REPLAY", "completed": sorted(done), "pending": []}
        self.event(pid, 0, "granted", "", "", "", agent)
        root = self.targets().get(g["target"])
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
            elif not code and op["verb"] == "mkdir" and op["src"]:
                code = "VERB-NOT-GRANTED"
            elif not code and op["verb"] in ("move", "rename") and not op["src"]:
                code = "MISSING"
            src = self._inside(root, op["src"]) if (root and op["src"]) else None
            dst = self._inside(root, op["dst"]) if root else None
            if not code and (dst is None or (op["src"] and src is None)):
                code = "OUTSIDE-TARGET"
            if not code and op["verb"] == "rename" and src.parent != dst.parent:
                code = "VERB-NOT-GRANTED"
            if not code and op["src"] and not src.is_file():
                code = "MISSING"
            if not code and (dst.exists() or self._is_link(dst)):
                code = "CONFLICT"
            item = f"item-{n}"
            if code:
                self.event(pid, n, "blocked", op["verb"], item, code, agent)
                if code in ("REVOKED", "STOPPED", "EXPIRED", "OUTSIDE-TARGET") and code != "OUTSIDE-TARGET":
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
            except (FileNotFoundError, NotADirectoryError):
                self.event(pid, n, "blocked", op["verb"], item, "MISSING", agent)
                out.setdefault("refused", []).append((n, "MISSING"))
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

    def _pass_root(self, pass_id):
        g = next((r for r in self._csv("passes.csv") if r["pass"] == pass_id), None)
        if not g:
            return None, None
        root = self.targets().get(g["target"])
        if not root:
            return g, None
        want_sha = g.get("folder_sha", "")
        if want_sha and _folder_sha(root) != want_sha:
            return g, None
        return g, root

    def report(self, pass_id):
        """What completed, what remains, which moves can be undone safely right now."""
        steps = [r for r in self._csv("receipts.csv") if r["pass"] == pass_id]
        did = [r for r in steps if r["kind"] == "do"]
        undone = {int(r["n"]) for r in steps if r["kind"] == "undo"}
        g, root = self._pass_root(pass_id)
        if not g:
            return {"pass": pass_id, "completed": [], "remaining": 0,
                    "undo_safe": [], "undo_blocked": [], "undone": []}
        safe, unsafe = [], []
        leaving = set()       # files a safe undo would take out again, newest first, as undo() does
        for r in sorted(did, key=lambda r: -int(r["n"])):
            n = int(r["n"])
            if n in undone:
                continue
            why = self._undo_ok(root, r)
            if r["verb"] == "mkdir" and why == "CONFLICT" and root:
                d = self._inside(root, r["dst"])
                if d and d.is_dir() and {p.relative_to(root).as_posix() for p in d.iterdir()} <= leaving:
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
        if not root:
            return "OUTSIDE-TARGET"
        if r["verb"] == "mkdir":
            d = self._inside(root, r["dst"])
            if d is None:
                return "OUTSIDE-TARGET"
            return "" if d.is_dir() and not any(d.iterdir()) else "CONFLICT"
        here = self._inside(root, r["dst"])
        back = self._inside(root, r["src"])
        if here is None or back is None:
            return "OUTSIDE-TARGET"
        if not here.is_file():
            return "MISSING"
        if back.exists() or self._is_link(back):
            return "CONFLICT"
        if r.get("sha256") and hashlib.sha256(here.read_bytes()).hexdigest() != r["sha256"]:
            return "CONFLICT"
        return ""

    def remember(self, g):
        """The door keeps its own copy of each pass's binding facts (not the signature) for reports."""
        self._append("passes.csv", {"pass": g["id"], "person": g["person"], "agent": g["agent"],
                                    "target": g["target"], "folder_sha": g.get("folder_sha", ""),
                                    "steps": g["steps"], "expires": g["expires"]})

    def undo(self, pass_id, by="owner"):
        """The owner's undo: newest first. A taken name is never replaced: both files stay, the conflict is shown."""
        rep = {"undone": [], "kept_both": [], "missing": []}
        g, root = self._pass_root(pass_id)
        if not g:
            return rep
        steps = [r for r in self._csv("receipts.csv") if r["pass"] == pass_id]
        undone = {int(r["n"]) for r in steps if r["kind"] == "undo"}
        for r in sorted((r for r in steps if r["kind"] == "do"), key=lambda r: -int(r["n"])):
            n = int(r["n"])
            if n in undone:
                continue
            why = self._undo_ok(root, r)
            if why == "OUTSIDE-TARGET":
                rep["kept_both"].append(n)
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
                d = self._inside(root, r["dst"])
                if d is None:
                    rep["kept_both"].append(n)
                    self.event(pass_id, n, "blocked", "undo", f"item-{n}", "OUTSIDE-TARGET", by)
                    continue
                d.rmdir()
            else:
                here = self._inside(root, r["dst"])
                back = self._inside(root, r["src"])
                if here is None or back is None:
                    rep["kept_both"].append(n)
                    self.event(pass_id, n, "blocked", "undo", f"item-{n}", "OUTSIDE-TARGET", by)
                    continue
                try:
                    self._move_no_clobber(here, back)
                except FileExistsError:
                    rep["kept_both"].append(n)
                    self.event(pass_id, n, "blocked", "undo", f"item-{n}", "CONFLICT", by)
                    continue
            self._append("receipts.csv", {"at": iso(self.clock()), "pass": pass_id, "n": n, "kind": "undo",
                                          "verb": r["verb"], "src": r["dst"], "dst": r["src"], "sha256": r["sha256"]})
            self.event(pass_id, n, "completed", "undo", f"item-{n}", "", by)
            rep["undone"].append(n)
        return rep

    @staticmethod
    def _archive_req(req, suffix):
        target = req.with_suffix(suffix)
        if not target.exists():
            req.rename(target)
            return target
        stem = req.stem
        i = 1
        while True:
            cand = req.with_name(f"{stem}.{i}{suffix}")
            if not cand.exists():
                req.rename(cand)
                return cand
            i += 1

    def slot(self, inbox_root):
        """One pass of the host loop. The agent is the slot the request came through, never what it claims."""
        out = []
        for d in sorted(Path(inbox_root).iterdir()):
            if not d.is_dir() or self._is_link(d):
                continue
            agent = d.name
            for req in sorted(d.glob("req-*.json")):
                if self._is_link(req) or not req.is_file():
                    out.append((agent, req.name, {"blocked": "BAD-SIG"}))
                    continue
                try:
                    if req.stat().st_size > MAX_REQ_BYTES:
                        raise ValueError("request exceeds size limit")
                    body = json.loads(req.read_text(encoding="utf-8"))
                    if not isinstance(body, dict):
                        raise TypeError("body must be a JSON object")
                    g, plan = body["pass"], body["plan"]
                    if not isinstance(g, dict) or not isinstance(plan, list):
                        raise TypeError("pass must be object and plan must be list")
                except (ValueError, KeyError, TypeError, OSError):
                    out.append((agent, req.name, {"blocked": "BAD-SIG"}))
                    self._archive_req(req, ".bad")
                    continue
                pid = g.get("id", "?") if isinstance(g.get("id"), str) else "?"
                self.event(pid, 0, "requested", "", "", "", agent)
                res = self.apply(g, agent, plan)
                out.append((agent, req.name, res))
                self._archive_req(req, ".done")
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
