"""Harbor CRM: a small Sales Cloud-style app whose data lives in a DERPYBase store.

Every write goes through the reference kernel's gate (derpybase_mini.stage + admit): an attribute must have an
approved dictionary term, codes must be in their domain, blanks need a declared meaning, and a wrong-type value
refuses the whole batch. Rows entered by a person are origin "supplied" and approve on admission under the kernel's
default policy; rows an assistant drafts are origin "inferred" and stay "proposed" until someone calls approve().

The kernel lives in the sibling folder derpybase/finance-close/engine (its derpybase_mini.py copy).
Standard library only.
"""
import datetime as dt
import json
import os
import re
import secrets
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "derpybase", "finance-close", "engine"))
import derpybase_mini as k  # noqa: E402

KINDS = ("account", "contact", "opportunity", "activity")
STAGES = ("Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost")
STAGE_PROB = {"Prospecting": 10, "Qualification": 25, "Proposal": 50, "Negotiation": 75,
              "Closed Won": 100, "Closed Lost": 0}
INDUSTRIES = "Logistics|Healthcare|Software|Insurance|Food and beverage|Architecture|Education|Retail"
ACTIVITY_TYPES = "Call|Email|Meeting|Task"

# attribute -> (meaning, type, allowed, blank_meaning)
TERMS = {
    "kind": ("What sort of CRM record this is", "code", "account|contact|opportunity|activity", None),
    "name": ("Display name of an account, contact or opportunity", "text", None, None),
    "industry": ("Industry of an account", "code", INDUSTRIES, "industry not yet known"),
    "rep": ("Sales rep who owns the record", "text", None, "no rep assigned"),
    "phone": ("Phone number", "text", None, "no phone on file"),
    "city": ("City of an account", "text", None, "city not on file"),
    "title": ("Job title of a contact", "text", None, "title not on file"),
    "email": ("Email address of a contact", "text", None, "no email on file"),
    "account": ("Account a contact or opportunity belongs to (account id)", "text", None, "no account linked"),
    "stage": ("Sales stage of an opportunity", "code", "|".join(STAGES), None),
    "amount": ("Expected value of an opportunity, in US dollars", "decimal", None, "no amount yet"),
    "close_date": ("Expected close date of an opportunity", "date", None, "no close date set"),
    "subject": ("What an activity is about", "text", None, None),
    "activity_type": ("Kind of activity", "code", ACTIVITY_TYPES, None),
    "related": ("Account or opportunity id an activity relates to", "text", None, "not linked to a record"),
    "due_date": ("Due date of a task or follow-up", "date", None, "no due date"),
    "done": ("Whether the activity is complete", "code", "Yes|No", "completion not recorded"),
}

FIELDS = {
    "account": ["name", "industry", "rep", "phone", "city"],
    "contact": ["name", "title", "email", "phone", "account"],
    "opportunity": ["name", "account", "stage", "amount", "close_date", "rep"],
    "activity": ["subject", "activity_type", "related", "due_date", "done", "rep"],
}

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def today_utc():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


class Store:
    """One store file, one connection. The HTTP server is single-threaded, so calls are serial."""

    def __init__(self, path):
        self.path = path
        self.conn = k.connect(path)
        self._seed_dictionary()

    # ------------------------------------------------------------ writes
    def _seed_dictionary(self):
        if self.conn.execute("SELECT 1 FROM dictionary WHERE attr = 'stage'").fetchone():
            return
        rows = []
        for i, (attr, (meaning, typ, allowed, blank)) in enumerate(TERMS.items()):
            base = {"entity": "term:" + attr, "source": "crm-dictionary", "origin": "supplied", "valid_from": None,
                    "valid_to": None}
            for a, v in (("meaning", meaning), ("type", typ), ("allowed", allowed), ("blank_meaning", blank)):
                if v is not None:
                    rows.append(dict(base, source_row="dictionary:%d" % i, attr=a, value=v))
        self.admit("dictionary", rows, now_utc())

    def admit(self, batch_id, rows, learned_at):
        """Stage and admit one batch through the gate. Raises k.Refusal if the whole unit is refused."""
        k.stage(self.conn, batch_id, rows)
        return k.admit(self.conn, batch_id, learned_at)

    def write(self, entity, fields, by, origin="supplied", source=None):
        """Write attributes of one entity as one batch. Blank (None or '') means the attribute is blank."""
        batch = "w-" + uuid.uuid4().hex
        rows = []
        for n, (attr, value) in enumerate(sorted(fields.items())):
            if value == "":
                value = None
            rows.append({"source_row": "ui:%d" % n, "entity": entity, "attr": attr, "value": value,
                         "source": source or "crm-ui (%s)" % by, "origin": origin, "valid_from": None,
                         "valid_to": None})
        result = self.admit(batch, rows, now_utc())
        holds = [dict(zip(("code", "attr", "value", "reason"), r)) for r in self.conn.execute(
            "SELECT code, attr, value, reason FROM holds WHERE batch_id = ?", (batch,))]
        return {"ok": True, "admitted": result["admitted"], "held": result["held"], "holds": holds}

    def create(self, kind, fields, by):
        if kind not in KINDS:
            raise k.Refusal(["unknown record kind %r" % kind])
        entity = "%s:%s" % (kind, secrets.token_hex(3))
        payload = {"kind": kind}
        payload.update({a: v for a, v in fields.items() if a in FIELDS[kind]})
        out = self.write(entity, payload, by)
        out["id"] = entity
        return out

    def update(self, entity, fields, by):
        kind = entity.split(":", 1)[0]
        if kind not in KINDS or not self.conn.execute(
                "SELECT 1 FROM current WHERE entity = ? AND attr = 'kind'", (entity,)).fetchone():
            raise k.Refusal(["no such record: %s" % entity])
        payload = {a: v for a, v in fields.items() if a in FIELDS[kind]}
        out = self.write(entity, payload, by)
        out["id"] = entity
        return out

    def approve(self, entity, by):
        decision = "dec-" + secrets.token_hex(4)
        k.approve(self.conn, entity, by, decision, now_utc())
        return {"ok": True, "decision": decision}

    # ------------------------------------------------------------ reads
    def records(self):
        """Current values of every CRM record, with the derived fields the screens show."""
        out = {}
        for entity, attr, value, approval, origin in self.conn.execute(
                "SELECT entity, attr, value, approval, origin FROM current"
                " WHERE entity NOT LIKE 'term:%' AND entity NOT LIKE 'edge:%' ORDER BY entity, attr"):
            rec = out.setdefault(entity, {"id": entity, "kind": None, "proposed": []})
            rec[attr] = value
            if approval == "proposed":
                rec["proposed"].append(attr)
        recs = [r for r in out.values() if r["kind"] in KINDS]
        for r in recs:
            if r["kind"] == "opportunity":
                stage = r.get("stage")
                r["probability"] = STAGE_PROB.get(stage)
                amount = _num(r.get("amount"))
                r["weighted"] = round(amount * STAGE_PROB[stage] / 100, 2) if amount is not None and stage in STAGE_PROB else None
                r["open"] = stage not in ("Closed Won", "Closed Lost")
            if r["kind"] == "activity":
                r["overdue"] = bool(r.get("due_date") and r["due_date"] < today_utc() and r.get("done") != "Yes")
        return recs

    def record(self, entity):
        recs = self.records()
        rec = next((r for r in recs if r["id"] == entity), None)
        if rec is None:
            return None
        history = [dict(zip(("attr", "value", "source", "origin", "approval", "learned_at", "superseded"), r))
                   for r in self.conn.execute(
                       "SELECT attr, value, source, origin, approval, learned_at, superseded_at IS NOT NULL"
                       " FROM store WHERE entity = ? ORDER BY stmt_id", (entity,))]
        related = [r for r in recs if r["id"] != entity and
                   (r.get("account") == entity or r.get("related") == entity)]
        return {"record": rec, "history": history, "related": related}

    def summary(self):
        recs = self.records()
        opps = [r for r in recs if r["kind"] == "opportunity"]
        stages = []
        for s in STAGES:
            members = [o for o in opps if o.get("stage") == s]
            stages.append({"stage": s, "count": len(members),
                           "amount": round(sum(_num(o.get("amount")) or 0 for o in members), 2)})
        open_opps = [o for o in opps if o["open"]]
        won = [o for o in opps if o.get("stage") == "Closed Won"]
        lost = [o for o in opps if o.get("stage") == "Closed Lost"]
        total = lambda xs: round(sum(_num(o.get("amount")) or 0 for o in xs), 2)
        return {
            "today": today_utc(),
            "accounts": sum(1 for r in recs if r["kind"] == "account"),
            "contacts": sum(1 for r in recs if r["kind"] == "contact"),
            "open_count": len(open_opps),
            "open_pipeline": total(open_opps),
            "weighted_pipeline": round(sum(o["weighted"] or 0 for o in open_opps), 2),
            "won_total": total(won),
            "win_rate": round(100 * len(won) / (len(won) + len(lost)), 1) if won or lost else None,
            "overdue": sum(1 for r in recs if r["kind"] == "activity" and r["overdue"]),
            "by_stage": stages,
            "proposed": sum(1 for r in recs if r["proposed"]),
        }

    def holds(self):
        return [dict(zip(("hold_id", "batch_id", "entity", "attr", "value", "code", "reason"), r)) for r in
                self.conn.execute("SELECT hold_id, batch_id, entity, attr, value, code, reason FROM holds"
                                  " WHERE released_at IS NULL ORDER BY hold_id DESC LIMIT 100")]

    def audit(self):
        return [dict(zip(("entity", "attr", "value", "source", "origin", "approval", "learned_at"), r)) for r in
                self.conn.execute("SELECT entity, attr, value, source, origin, approval, learned_at FROM store"
                                  " ORDER BY stmt_id DESC LIMIT 60")]

    def dictionary(self):
        return [dict(zip(("attr", "meaning", "type", "allowed", "blank_meaning"), r)) for r in self.conn.execute(
            "SELECT attr, meaning, type, allowed, blank_meaning FROM dictionary ORDER BY attr")]


def _num(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None
