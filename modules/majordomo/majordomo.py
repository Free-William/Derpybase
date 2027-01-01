#!/usr/bin/env python3
"""Majordomo: the installed recovery route on a box (WD-20261210-majordomo).

When the agent holding a duty runs out of allowance or disconnects, another one picks it up, falling back to the
most competent eligible local agent, with clear notices; the designated lead gets it back cleanly at a checkpoint.

Data first: what may happen is rows (rows/transitions.csv), what people are told is rows (notices.csv,
display.csv), who may cover is rows (candidates.csv), what counts as running out is rows (capacity-signals.csv),
timers are rows (duty-kinds.csv) and the witness test is rows (witness.csv). This file only applies them:

- one writer per box: a SQLite file in DERPY_HOME, every command in one BEGIN IMMEDIATE transaction;
- command receipts keyed by (sender, duty, cmd_id) with a payload hash, so a retry returns the original receipt and
  a conflicting reuse is refused (the Two-Door Bus Stage 0.3 pattern, reused from majordomo_safe_return.py);
- a generation per duty: every offer, appointment and handback bumps it, and a write carrying an older ticket is
  refused, so a delayed write from a stale holder never lands;
- the monitor is the box's five-minute link check (connect.tick), which runs outside every agent; no new startup
  entry or scheduled task is needed.
"""
import calendar
import csv
from datetime import datetime
import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"

SCHEMA = """
create table if not exists duty(duty text primary key, task_class text, lead text, holder text, state text,
  gen integer, cp integer, next_step text, brief text, paused integer, risk integer, blocked text,
  exhausted text, reason text, since real, last_cp_at real, cooled_at real, last text, last_verified text);
create table if not exists receipt(sender text, duty text, cmd_id text, payload text, result text, at real,
  primary key(sender, duty, cmd_id));
create table if not exists event(id integer primary key, at real, duty text, event text, sender text, role text,
  gen integer, outcome text, mode text, detail text);
create table if not exists notice(id integer primary key, at real, duty text, kind text, attention integer,
  banner integer, text text, delivered real, route text);
create table if not exists meta(k text primary key, v text);
"""


def rows(name):
    with open(ROWS / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def table(name, key):
    return {r[key]: r for r in rows(name)}


def canon(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Refused(Exception):
    def __init__(self, code, status=409):
        Exception.__init__(self, code)
        self.code, self.status = code, status


# Checks named in transitions.csv's check column. Each is one line of logic rows can't say.
def _cp_next(d, cmd, ctx):
    return int(cmd.get("cp", -1)) > (d["cp"] or 0)


CHECKS = {
    "lead_named": lambda d, cmd, ctx: bool(cmd.get("lead")),
    "holder": lambda d, cmd, ctx: cmd["sender"] == d["holder"],
    "cp_next": _cp_next,
    "cp_not_back": lambda d, cmd, ctx: int(cmd.get("cp", d["cp"] or 0)) >= (d["cp"] or 0),
    "candidate": lambda d, cmd, ctx: bool(cmd.get("to")) and cmd["to"] not in json.loads(d["blocked"] or "[]"),
    "evidence": lambda d, cmd, ctx: bool(re.fullmatch(r"[0-9a-f]{64}", cmd.get("evidence_sha256", "")))
    and cmd.get("happened") in ("happened", "not_happened"),
    "lead_back": lambda d, cmd, ctx: bool(d["lead"]) and d["lead"] != d["holder"],
    "cooled": lambda d, cmd, ctx: ctx["now"] >= (d["cooled_at"] or 0),
    "is_lead": lambda d, cmd, ctx: cmd["sender"] == d["lead"],
}


class Majordomo:
    def __init__(self, path, box="box", clock=time.time):
        self.test_faults = False
        self.path, self.box, self.clock = str(path), box, clock
        self.db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.T = {}
        for r in rows("transitions.csv"):                 # one row per (event, role): a role may be fenced harder
            for role in r["roles"].split("|"):
                self.T.setdefault((r["event"], role), r)
        self.N = table("notices.csv", "notice")
        self.kinds = table("duty-kinds.csv", "task_class")

    def close(self):
        self.db.close()

    # ---------- reading ----------
    def duty(self, name):
        r = self.db.execute("select * from duty where duty=?", (name,)).fetchone()
        return dict(r) if r else None

    def duties(self):
        return [dict(r) for r in self.db.execute("select * from duty order by duty")]

    def kind(self, d):
        return self.kinds.get(d["task_class"]) or self.kinds["chore"]

    def display(self, d):
        """What the banner says now (display.csv): the paused/risk overlay, then the latest notice."""
        for r in rows("display.csv"):
            if (r["paused"] == "yes") == bool(d["paused"]) and (r["risk"] == "yes") == bool(d["risk"]):
                return " ".join(r["text"].format(last=d["last"] or "", last_verified=d["last_verified"] or "")
                                .split())
        return d["last"] or ""

    # ---------- the one writer ----------
    def apply(self, cmd, role, mode="LIVE", now=None):
        """Apply one command. cmd needs sender, duty, cmd_id, event; workers pass ticket (the generation they hold).
        Returns the receipt dict; a retry of the same command returns the original receipt with duplicate=True.
        Raises Refused for a conflict, a stale ticket, a wrong role or a failed check (nothing is written)."""
        cmd = {k: (str(v) if not isinstance(v, str) else v) for k, v in cmd.items() if v is not None}
        for k in ("sender", "duty", "cmd_id", "event"):
            if not cmd.get(k):
                raise Refused("missing_" + k, 400)
        t = self.T.get((cmd["event"], role))
        if not t:
            roles = sorted(r for (e, r) in self.T if e == cmd["event"])
            if not roles:
                raise Refused("unknown_event", 400)
            raise Refused("%s_only" % "_or_".join(roles), 403)
        if "cp" in cmd and (not re.fullmatch(r"[0-9]{1,19}", cmd["cp"]) or int(cmd["cp"]) >= 2**63):
            raise Refused("invalid_cp", 422)
        payload = canon({k: v for k, v in cmd.items() if k != "cmd_id"})
        now = now if now is not None else self.clock()
        db = self.db
        db.execute("begin immediate")
        try:
            old = db.execute("select payload, result from receipt where sender=? and duty=? and cmd_id=?",
                             (cmd["sender"], cmd["duty"], cmd["cmd_id"])).fetchone()
            if old:
                if old["payload"] != payload:
                    raise Refused("conflict_reuse")
                db.execute("commit")
                return dict(json.loads(old["result"]), duplicate=True, recovered_receipt=True)
            d = self.duty(cmd["duty"])
            if d is None:
                if cmd["event"] != "appoint":
                    raise Refused("no_such_duty", 404)
                d = dict(duty=cmd["duty"], task_class=cmd.get("task_class", "chore"), lead="", holder="",
                         state="new", gen=0, cp=0, next_step="", brief="", paused=0, risk=0, blocked="[]",
                         exhausted="{}", reason="", since=now, last_cp_at=now, cooled_at=0, last="",
                         last_verified="")
            self._guard(t, d, cmd, now)
            receipt = self._transition(t, d, cmd, now, mode, role)
            db.execute("insert into receipt values(?,?,?,?,?,?)", (cmd["sender"], cmd["duty"], cmd["cmd_id"],
                                                                     payload, json.dumps(receipt), now))
            if self.test_faults and cmd.get("fail_before_commit") == "yes":          # tests: an injected fault rolls everything back
                raise Refused("injected_fault", 500)
            db.execute("commit")
            return receipt
        except BaseException:
            db.execute("rollback")
            raise

    def _guard(self, t, d, cmd, now):
        if t["ticket"] == "yes" and str(d["gen"]) != cmd.get("ticket", ""):
            raise Refused("stale_generation")
        if t["from"] != "*" and d["state"] not in t["from"].split("|"):
            raise Refused("not_in_%s" % t["from"].replace("|", "_or_"))
        for b in filter(None, t["blocked_by"].split("|")):
            if d[b]:
                raise Refused("paused_or_held")
        for c in filter(None, t["check"].split("+")):
            if not CHECKS[c](d, cmd, {"now": now}):
                raise Refused("check_" + c, 422 if c in ("cp_next", "evidence") else 409)

    def _transition(self, t, d, cmd, now, mode, role=""):
        ev, old_holder = cmd["event"], d["holder"]
        if t["gen"] == "bump":
            d["gen"] += 1
        if t["to"] != "=":
            d["state"] = t["to"]
        info = {}
        if ev in ("appoint", "reassign"):
            d.update(lead=cmd["lead"], holder=cmd["lead"], blocked="[]", since=now, last_cp_at=now, last_verified="",
                     task_class=cmd.get("task_class", d["task_class"]))
            if cmd.get("brief"):
                d["brief"] = cmd["brief"]
        elif ev == "checkpoint":
            d.update(cp=int(cmd.get("cp", d["cp"])), next_step=cmd.get("next_step", d["next_step"]), last_cp_at=now)
            if cmd.get("brief"):
                d["brief"] = cmd["brief"]
        elif ev == "progress":
            d.update(cp=int(cmd["cp"]), next_step=cmd.get("next_step", ""), last_cp_at=now)
            if d["state"] == "loaded":
                d["state"] = "covering" if d["holder"] != d["lead"] else "active"
        elif ev == "lost":
            ex = json.loads(d["exhausted"] or "{}")
            if cmd.get("reason") == "exhausted" and cmd.get("allowance"):
                ex[cmd["allowance"]] = cmd.get("reset", "unknown")
            elif old_holder:
                # Block until retry, reappointment or handback, like an expired offer.
                d["blocked"] = json.dumps(sorted(set(json.loads(d["blocked"])) | {old_holder}))
            d.update(exhausted=json.dumps(ex), reason=cmd.get("reason", "disconnect"), holder="", since=now,
                     last_verified="")                 # a lost holder's progress never shows as current
            info["old"] = old_holder or cmd.get("old", "")
        elif ev == "offer":
            d.update(holder=cmd["to"], since=now)
            info["basis"] = cmd.get("basis", "")
        elif ev == "expired":
            b = json.loads(d["blocked"] or "[]")
            b.append(d["holder"])
            info["old"] = d["holder"]
            d.update(blocked=json.dumps(sorted(set(b))), holder="", since=now)
        elif ev in ("accept", "load"):
            d["since"] = now
        elif ev == "uncertain":
            d["risk"] = 1
        elif ev == "reconcile":
            d["risk"] = 0
            if cmd["happened"] == "happened" and cmd.get("cp"):
                d["cp"] = max(d["cp"], int(cmd["cp"]))
            info["happened"] = "happened" if cmd["happened"] == "happened" else "did not happen"
        elif ev == "pause":
            d["paused"] = 1
        elif ev == "resume":
            d["paused"] = 0
        elif ev == "none_eligible":
            info["why"] = cmd.get("why", "")
        elif ev == "retry":
            d.update(blocked="[]", exhausted=json.dumps({k: v for k, v in json.loads(d["exhausted"] or "{}").items()
                                                         if k not in cmd.get("cleared", "").split("|")}))
            info["why"] = cmd.get("why", "")
        elif ev == "available":
            d["cooled_at"] = d["cooled_at"] or 0
        elif ev == "keep_cover":
            d["cooled_at"] = now + int(self.kind(d)["cooldown_s"])
        elif ev == "handback":
            d.update(holder=d["lead"], since=now, last_cp_at=now, blocked="[]")
        if ev in ("resume", "reconcile"):
            d["since"] = now
        if ev in ("keep_cover", "appoint", "reassign", "handback"):
            lead_allowance = {r["app"]: r["allowance"] for r in rows("candidates.csv")}.get(d["lead"])
            d["exhausted"] = json.dumps({k: v for k, v in json.loads(d["exhausted"] or "{}").items()
                                         if k != lead_allowance})
        if ev in ("lost", "offer", "handback", "appoint", "reassign"):
            d["cooled_at"] = now + int(self.kind(d)["cooldown_s"]) if ev == "offer" else d["cooled_at"]
        text = ""
        if t["notice"]:
            n = self.N[t["notice"]]
            vals = dict(d, box=self.box, old=info.get("old", old_holder), reason=d["reason"],
                        basis=info.get("basis", ""), happened=info.get("happened", ""), why=info.get("why", ""),
                        next_step=d["next_step"] or "no next step saved")
            text = n["text"].format(**vals)
            d["last"] = text
            if t["outcome"] == "verified_progress":
                d["last_verified"] = text
            if d["paused"] or d["risk"]:                 # what goes out carries the pause/risk overlay too
                text = self.display(d)
            self.db.execute("insert into notice(at,duty,kind,attention,banner,text,delivered,route) "
                            "values(?,?,?,?,?,?,?,?)", (now, d["duty"], t["notice"], n["attention"] == "yes",
                                                        n["banner"] == "yes", "[%s] %s" % (mode, text), None, ""))
        cols = list(d)
        self.db.execute("insert or replace into duty(%s) values(%s)" % (",".join(cols), ",".join("?" * len(cols))),
                        [d[c] for c in cols])
        self.db.execute("insert into event(at,duty,event,sender,role,gen,outcome,mode,detail) values(?,?,?,?,?,?,?,?,?)",
                        (now, d["duty"], ev, cmd["sender"], role, d["gen"], t["outcome"], mode,
                         json.dumps({k: v for k, v in cmd.items() if k not in ("sender", "duty", "event")})))
        label = "RESUMED" if t["outcome"] == "verified_progress" and ev == "progress" else ""
        return {"ok": True, "outcome": t["outcome"], "state": d["state"], "gen": d["gen"], "cp": d["cp"],
                "holder": d["holder"], "label": label, "notice": self.display(d), "duplicate": False}

    # ---------- choosing on evidence ----------
    def candidates(self, d, enabled, paused_apps=(), now=None):
        """Eligible covers for a duty, best first, each with its evidence (A3): filtered by this box, task class,
        enabled wake, not paused, not blocked for this duty, not sharing an exhausted allowance; ranked by verified
        progress on the same task class in the last 14 days, then the rank row."""
        now = now if now is not None else self.clock()
        blocked = set(json.loads(d["blocked"] or "[]"))
        ex = json.loads(d["exhausted"] or "{}")
        out, why_not = [], []
        for r in rows("candidates.csv"):
            app = r["app"]
            reason = ("not this box" if r["box"] not in ("*", self.box) else
                      "task class" if r["task_classes"] != "*" and d["task_class"] not in r["task_classes"].split("|")
                      else "not woken on this box" if app not in enabled else
                      "paused by the person" if app in paused_apps else
                      "failed this duty already" if app in blocked else
                      "allowance %s exhausted" % r["allowance"] if r["allowance"] in ex else
                      "not local" if self.kind(d)["local_only"] == "yes" and r["local"] != "yes" else "")
            if reason:
                why_not.append("%s: %s" % (app, reason))
                continue
            n = self.db.execute("select count(*) from event e join duty d on d.duty=e.duty where e.sender=? and "
                                "e.outcome='verified_progress' and d.task_class=? and e.at>?",
                                (app, d["task_class"], now - 14 * 86400)).fetchone()[0]
            out.append(dict(app=app, verified=n, rank=int(r["rank"]),
                            basis="%d verified steps on %s work in 14 days%s, rank %s" % (
                                n, d["task_class"], "" if n else " (thin evidence: default order)", r["rank"])))
        out.sort(key=lambda c: (-c["verified"], c["rank"]))
        return out, why_not

    # ---------- the monitor (runs in the five-minute check) ----------
    def tick(self, enabled, paused_apps=(), signals=None, now=None, inject=None):
        """One monitor pass. signals: {app: meaning} read from the agents' wake logs (capacity-signals.csv).
        Returns the receipts it made. inject (tests and the witness): {duty: event} forced this pass, labelled."""
        now = now if now is not None else self.clock()
        me = "monitor:%s" % self.box
        made = []
        signals = signals or {}
        allowance = {r["app"]: r["allowance"] for r in rows("candidates.csv")}
        self.db.execute("insert or replace into meta values('last_tick', ?)", (str(now),))

        def go(d, event, mode="LIVE", **kw):
            try:
                made.append(self.apply(dict(kw, sender=me, duty=d["duty"], event=event,
                                            cmd_id="%s-%s-g%d-%d" % (event, d["duty"], d["gen"], int(now)),
                                            ticket=str(d["gen"])), "monitor", mode, now=now))
            except Refused as e:
                made.append({"ok": False, "event": event, "duty": d["duty"], "refused": e.code})

        for d in self.duties():
            k = self.kind(d)
            if d["paused"] or d["risk"]:
                continue
            forced = (inject or {}).get(d["duty"])
            if forced == "expired" and d["state"] == "offered":
                go(d, "expired", "SIMULATED")
                continue
            sig = signals.get(d["holder"]) if d["holder"] else None
            reset = "unknown"
            if isinstance(sig, dict):
                sig, reset = sig["meaning"], sig["reset"]
            ex = json.loads(d["exhausted"] or "{}")
            back = [a for a, reset in ex.items() if _passed(reset, now)]
            if forced == "available" or (d["state"] == "covering" and allowance.get(d["lead"]) in back
                                         and now >= (d["cooled_at"] or 0)):
                if d["state"] == "covering":
                    go(d, "available", "SIMULATED" if forced else "LIVE", lead=d["lead"])
                    continue
            if d["state"] == "stalled" and back:
                go(d, "retry", cleared="|".join(back), why="allowance %s reset" % ", ".join(back))
                continue
            if d["state"] in ("active", "loaded", "covering", "returning", "accepted") and not d["paused"]:
                stale = now - max(d["last_cp_at"] or 0, d["since"]) > int(k["grace_s"]) * (int(k["retries"]) + 1)
                if sig == "exhausted":
                    go(d, "lost", reason="exhausted", reset=reset, allowance=allowance.get(d["holder"], ""))
                elif stale:
                    go(d, "lost", reason="disconnect past %ss grace and %s retries" % (k["grace_s"], k["retries"]))
                else:
                    continue
                d = self.duty(d["duty"])                         # lost: look for cover in the same pass
            if d["state"] == "offered" and now - d["since"] > int(k["ack_s"]):
                go(d, "expired")
                continue
            if d["state"] == "waiting" and not d["paused"]:
                cands, why_not = self.candidates(d, enabled, paused_apps, now)
                if cands:
                    go(d, "offer", to=cands[0]["app"], basis=cands[0]["basis"])
                else:
                    go(d, "none_eligible", why="; ".join(why_not) or "no candidates")
        return made

    # ---------- telling the person ----------
    def offer_delivered(self, duty):
        """An offer's time to accept starts when the link has it, not when it was written (DERPY witness, 12-11:
        418 of its 600 seconds were gone before the agent could see it)."""
        self.db.execute("update duty set since=? where duty=? and state='offered'", (self.clock(), duty))

    def outbox(self):
        return [dict(r) for r in self.db.execute("select * from notice where delivered is null order by id")]

    def delivered(self, nid, route):
        self.db.execute("update notice set delivered=?, route=? where id=?", (self.clock(), route, nid))

    def banner(self):
        """Persistent banner lines (Console/Pocket read this file from the team folder): one per duty that needs
        attention, plus any unacknowledged takeover even if service recovered meanwhile."""
        lines = []
        for d in self.duties():
            if d["state"] in ("active", "closed") and not d["paused"] and not d["risk"]:
                continue
            lines.append("- **%s** (%s, generation %d): %s" % (d["duty"], d["state"], d["gen"], self.display(d)))
        return lines

    def supervision_age(self, now=None):
        r = self.db.execute("select v from meta where k='last_tick'").fetchone()
        return None if not r else (now if now is not None else self.clock()) - float(r["v"])


def _passed(reset, now):
    """True when a recorded reset time (ISO 8601 UTC) has passed. Unknown stays unknown (A1): never True."""
    try:
        stamp = datetime.fromisoformat(reset.replace("Z", "+00:00"))
        return stamp.tzinfo is not None and stamp.timestamp() <= now
    except (AttributeError, TypeError, ValueError, OverflowError, OSError):
        return False


def read_signals(home, apps, since):
    """{app: meaning or a dict with meaning and reset} from each agent's wake log written after `since` (capacity-signals.csv). Exhausted beats
    disconnect beats transient."""
    order = {"exhausted": 3, "disconnect": 2, "transient": 1}
    out = {}
    for app in apps:
        log = Path(home) / ("wake-%s.log" % app)
        if not log.exists() or log.stat().st_mtime < since:
            continue
        text = log.read_bytes()[-20000:].decode("utf-8", "replace")
        headers = list(re.finditer(r"(?im)^(?:\d{4}-\d{2}-\d{2}\S*\s+)?wake\b", text))
        if headers:
            text = text[headers[-1].start():]
        reset = None
        for r in rows("capacity-signals.csv"):
            if r["app"] in ("*", app) and r["meaning"] == "reset_hint":
                match = re.search(r["pattern"], text, re.I)
                if match and _passed(match.group(2).strip(), float("inf")):
                    reset = match.group(2).strip()
            if r["app"] in ("*", app) and r["meaning"] in order and re.search(r["pattern"], text, re.I):
                if order[r["meaning"]] > order.get(out.get(app), 0):
                    out[app] = r["meaning"]
        if reset and out.get(app) == "exhausted":
            out[app] = {"meaning": "exhausted", "reset": reset}
    return out


def read_inbox(md, inbox, done_dir=None):
    """Apply each worker command file in WORK/majordomo-inbox/ (one JSON object). The file goes to done/ with its
    receipt, or to refused/ with the reason, so an agent can read what happened."""
    inbox = Path(inbox)
    out = []
    if not inbox.is_dir():
        return out
    work = inbox.parent

    def linked(p):
        """A link a sandbox planted (to the person's files) is never read or written through (AG-P0-6c)."""
        p = Path(p)
        if p.is_symlink() or getattr(p, "is_junction", lambda: False)():
            return True
        if not p.exists():
            return False
        try:                                      # relative_to, not a string prefix: /work-secret isn't /work
            p.resolve().relative_to(work.resolve())
            return False
        except ValueError:
            return True
    if linked(inbox):
        return out
    for f in sorted(inbox.glob("*.json")):
        if linked(f):
            try:
                f.unlink()
            except OSError:
                f.rmdir()                               # a Windows junction named *.json
            out.append((f.name, {"ok": False, "refused": "a_link_is_never_followed"}))
            continue
        if not f.is_file():
            continue
        try:
            cmd = json.loads(f.read_text("utf-8-sig"))
            if cmd.get("role") in ("owner", "monitor"):
                raise Refused("owner_and_monitor_commands_never_come_from_the_inbox", 403)
            cmd.pop("role", None)
            if "sender" not in cmd and "from" in cmd:
                cmd["sender"] = cmd.pop("from")
            res = md.apply(cmd, "worker")
            sub = "done"
        except Refused as e:
            res, sub = {"ok": False, "refused": e.code}, "refused"
        except (ValueError, OSError, AttributeError) as e:
            res, sub = {"ok": False, "refused": "unreadable: %s" % e}, "refused"
        dest = inbox / sub
        if linked(dest):                                # a planted link goes; the real folder is made below
            try:
                dest.unlink()
            except OSError:
                dest.rmdir()                            # a Windows junction
        dest.mkdir(exist_ok=True)
        stem = f.stem
        n = 0
        while (dest / (stem + ".json")).exists() or (dest / (stem + ".receipt.json")).exists():
            n += 1
            stem = "%s-%d" % (f.stem, n)
        f.rename(dest / (stem + ".json"))
        (dest / (stem + ".receipt.json")).write_text(json.dumps(res, indent=1), "utf-8")
        out.append((f.name, res))
    return out


def offer_text(d, box, inbox_hint="/work/majordomo-inbox"):
    """The @-addressed message that really wakes the offered agent (wake-signals.csv: @app anywhere)."""
    g = d["gen"]
    return ("Majordomo: @%s you're offered duty %s (generation %d) on %s. Last safe step: checkpoint %d, %s. "
            "Brief: %s. To take it, write three JSON files, one per step, into %s (WORK/majordomo-inbox): "
            '{"from":"%s","duty":"%s","event":"accept","ticket":"%d","cmd_id":"accept-%d"}, then the same with '
            '"event":"load" and "cmd_id":"load-%d", then do the next step and send "event":"progress","cp":"%d",'
            '"cmd_id":"progress-%d". Receipts appear in %s/done/ or refused/. If you can\'t, do nothing: the offer '
            "expires and the next agent is asked." % (
                d["holder"], d["duty"], g, box, d["cp"], d["next_step"] or "none saved", d["brief"] or "none",
                inbox_hint, d["holder"], d["duty"], g, g, g, d["cp"] + 1, g, inbox_hint))


def ai_health_tick(derpy_home, notify=None, now=None):
    """Keep the optional health check within the installed Majordomo module."""
    import ai_health
    return ai_health.tick(derpy_home, notify, now)
