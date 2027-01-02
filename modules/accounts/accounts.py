# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""accounts v0.1 (first pass): accounts, sign-in, role admin, people's rights over their own data, the rights audit
and "what if this person joined that group", as rows on top of modules/rights.

Everything that decides anything is a row admitted through the kernel's gate, so it starts proposed and needs a
second person to approve it (approvers.csv names the capability by entity prefix):
  accounts       acct: rows (acct.principal, acct.status, acct.label); the status moves only along lifecycle.csv
  sign-in        signin: rows (acct.account, acct.method, acct.issuer, acct.subject). We never hold a password: the
                 host's identity provider proves who someone is, and sign_in() maps its (issuer, subject) to an
                 account. Only an approved method on an approved, active account signs anyone in.
  subject links  link: rows (acct.account, acct.kind, acct.value) say which records are about a person
  requests       req: rows (req.subject, req.kind see|export|correct|forget, ...), handled by the steps in steps.csv
Role admin is group membership in the rights module (edge: rows): add_member() and end_member() only propose.

The code is the evaluator and the tools the step rows name; steps.py runs the steps. Every sign-in attempt, every
step and every erase writes a kernel receipt.
"""
import csv
import hashlib
import io
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "rights"))
import rights as rt  # noqa: E402

k = rt.k
ROWS = os.path.join(HERE, "rows")
PREFIXES = ("acct:", "signin:", "link:", "req:")
METHODS = set()   # filled from terms.csv below: the acct.method values we accept
ERASED = rt.ERASED_LOGIN   # "[erased]": one placeholder, so the rights module knows an erased login names nobody


def read_csv(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def security_invariants():
    """U6 row-driven accounts security invariants read at runtime from rows/security-invariants.csv."""
    return read_csv("security-invariants.csv")


def _inv(category, key, default="yes"):
    for r in security_invariants():
        if r.get("category") == category and r.get("key") == key and r.get("enforced") == "yes":
            return r.get("value", default)
    return default


METHODS.update(next(t for t in read_csv("terms.csv") if t["attr"] == "acct.method")["allowed"].split("|"))


def _moment(t):
    """A recorded time to compare: minutes and seconds alike (06:00Z is 06:00:00Z)."""
    from datetime import datetime
    return datetime.fromisoformat(t[:-1] + (":00" if len(t) == 17 else ""))


def _iso_date(at):
    return at[:10]


def _rights_on(conn, at, on=None):
    """The rights as they stand on the day of `at` (or `on`): an expired grant grants nothing (break-it ACCT-06)."""
    return rt.Rights(conn, known_at=at, on=on or _iso_date(at))


class _Acting:
    """Whether someone may act, asked on the day they act and on the day the call names: a capability counts only
    if both grant it. A grant that ended can't come back through an earlier `on`, and one that hasn't started can't
    through a later one (C86-A1, antigravity 12-31)."""

    def __init__(self, conn, at, on=None, *more_days):
        days = {_iso_date(at), on or _iso_date(at)} | {d for d in more_days if d}
        self.snaps = [_rights_on(conn, at, d) for d in sorted(days)]

    def can(self, who, cap, obj):
        answers = [s.can(who, cap, obj) for s in self.snaps]
        return next((a for a in answers if not a["allowed"]), answers[0])


# ----------------------------------------------------------------- install, propose, approve
def install(conn, at):
    """The dictionary for acct.* and req.* attributes (the rights module must already be installed)."""
    rows = []
    for t in read_csv("terms.csv"):
        e = "term:" + t["attr"]
        rows += [{"entity": e, "attr": "meaning", "value": t["meaning"]}, {"entity": e, "attr": "type", "value": t["type"]},
                 {"entity": e, "attr": "owner", "value": "accounts module"}]
        if t["allowed"]:
            rows.append({"entity": e, "attr": "allowed", "value": t["allowed"]})
        if t.get("blank_meaning"):
            rows.append({"entity": e, "attr": "blank_meaning", "value": t["blank_meaning"]})
    rt._stage_admit(conn, "accounts-dictionary", rows, at, "accounts module", rt.SCHEMA_POLICY)


def propose(conn, batch, rows, at, by):
    """Account, sign-in, link and request rows from a person or agent: all proposed, `by` recorded as the source."""
    return rt.propose(conn, batch, rows, at, by)


def approver_for(entity):
    for a in read_csv("approvers.csv"):
        if entity.startswith(a["prefix"]):
            return a
    return None


def approve(conn, entity, by, decision_id, at, on=None):
    """Four-eyes approval for any accounts or rights entity: `by` must hold the capability approvers.csv names for its
    prefix and must not have proposed it. An entity no approvers row covers is refused, never waved through."""
    a = approver_for(entity)
    if a is None:
        raise k.Refusal(["no approvers row covers %s, so nobody may approve it here" % entity])
    snap = _Acting(conn, at, on)
    proposers = _proposers(conn, entity)
    if _inv("four_eyes", "alias_equivalence") == "yes" and rt.proposers_match_actor(conn, by, proposers, at):
        proposers = proposers | {by}
    problems = []
    if by in proposers:
        problems.append("%s proposed %s and can't also approve it (four eyes)" % (by, entity))
    if not snap.can(by, a["capability"], a["object"])["allowed"]:
        problems.append("%s doesn't hold %s on %s" % (by, a["capability"], a["object"]))
    if entity.startswith("acct:"):
        problems += _lifecycle_problems(conn, entity, at, snap, by) + _principal_problems(conn, entity, at)
    elif entity.startswith("signin:"):
        problems += _signin_problems(conn, entity) + _owner_problems(conn, entity)
    elif entity.startswith("link:"):
        problems += _owner_problems(conn, entity)
    if problems:
        raise k.Refusal(problems)
    return k.approve(conn, entity, by, decision_id, at)


def _proposers(conn, entity):
    return rt.proposers_since_decision(conn, entity)


PRINCIPAL_KINDS = ("user:", "agent:", "service:")


def _principal_problems(conn, entity, at):
    """An account signs in as a person, an agent or a service that the rights rows know, never as a group (ACCT-04).
    Once an account has an approved principal, it cannot be repointed to a different principal (C112 F05): existing
    sign-in credentials and subject links belong to the original person."""
    rows = conn.execute("SELECT value, approval FROM current WHERE entity=? AND attr='acct.principal' ORDER BY learned_at, stmt_id",
                        (entity,)).fetchall()
    if not rows:
        return []
    known = _rights_on(conn, at).ents
    approved_principals = {v for v, a in rows if a == "approved" and v}
    proposed_principals = sorted({v for v, a in rows if a == "proposed" and v})
    for value, appr in rows:
        p = value or ""
        if not p.startswith(PRINCIPAL_KINDS):
            return ["%s names %s, which isn't a user, agent or service" % (entity, p)]
        if not known.get(p, {}).get("_approved"):
            return ["%s names %s, which the rights rows don't know" % (entity, p)]
        if appr == "proposed" and approved_principals and p not in approved_principals:
            return ["%s already belongs to %s and cannot be reassigned to %s" % (
                entity, ", ".join(sorted(approved_principals)), p)]
    if _inv("ownership", "single_proposed_principal") == "yes" and len(proposed_principals) > 1:
        return ["%s proposes multiple principals (%s) across validity spans; one account belongs to one principal"
                % (entity, ", ".join(proposed_principals))]
    return []


def _owner_problems(conn, entity):
    """A sign-in credential or a subject link that already belongs to an account can't be repointed to another one
    (C112 review C2): Bob's identity provider subject must never start signing in as Sam, and a link that says which
    records are about a person must never move them under someone else's see request. To move one, end it and
    propose a new row."""
    rows = conn.execute("SELECT value, approval FROM current WHERE entity=? AND attr='acct.account'", (entity,)).fetchall()
    owners = {v for v, a in rows if a == "approved" and v}
    moved = sorted({v or "" for v, a in rows if a == "proposed" and owners and v not in owners})
    problems = ["%s already belongs to %s and cannot be reassigned to %s" % (entity, ", ".join(sorted(owners)), m)
                for m in moved]
    proposed_owners = sorted({v for v, a in rows if a == "proposed" and v})
    if _inv("ownership", "single_proposed_account") == "yes" and len(proposed_owners) > 1:
        problems.append("%s proposes multiple accounts (%s) across validity spans; one entity belongs to one account"
                        % (entity, ", ".join(proposed_owners)))
    return problems


def _signin_problems(conn, entity):
    """A sign-in cannot be approved with an erased or blank subject/issuer or an unaccepted method (C112 F01). A blank
    value the gate dropped counts as missing, and "[erased]" with invisible characters or odd spacing is still erased
    (C112 review: S03c, S03d)."""
    rows = conn.execute("SELECT attr, value, approval FROM current WHERE entity=?", (entity,)).fetchall()
    now = {}
    for attr, value, approval in rows:
        if approval == "proposed" or attr not in now:
            now[attr] = value
    proposed = {attr: value for attr, value, approval in rows if approval == "proposed"}
    problems = []
    v = now.get("acct.subject")
    if not _words(v or ""):
        problems.append("%s cannot use a blank acct.subject" % entity)
    elif "".join(_words(v)) == rt.ERASED_LOGIN.casefold():
        problems.append("%s cannot use %r as acct.subject" % (entity, v))
    # issuer and method are checked as proposed; sign_in refuses a sign-in that names no method (break-it ACCT-03)
    if "acct.issuer" in proposed and not _words(proposed["acct.issuer"] or ""):
        problems.append("%s cannot use a blank acct.issuer" % entity)
    if "acct.method" in proposed and proposed["acct.method"] not in METHODS:
        problems.append("%s names no method we accept (%s)" % (entity, "|".join(sorted(METHODS))))
    if _inv("signin", "validate_every_row") == "yes":
        for attr, value, approval in rows:
            if attr == "acct.subject":
                if not _words(value or ""):
                    problems.append("%s cannot use a blank acct.subject" % entity)
                elif "".join(_words(value)) == rt.ERASED_LOGIN.casefold():
                    problems.append("%s cannot use %r as acct.subject" % (entity, value))
            elif approval == "proposed" and attr == "acct.issuer" and not _words(value or ""):
                problems.append("%s cannot use a blank acct.issuer" % entity)
            elif approval == "proposed" and attr == "acct.method" and value not in METHODS:
                problems.append("%s names no method we accept (%s)" % (entity, "|".join(sorted(METHODS))))
    return list(dict.fromkeys(problems))

def _lifecycle_problems(conn, entity, at, snap=None, by=None):
    rows = conn.execute("SELECT stmt_id, admitted_in, value, approval FROM current WHERE entity=? AND attr='acct.status' "
                        "ORDER BY learned_at, stmt_id", (entity,)).fetchall()
    approved_rows = [(sid, bid, v) for sid, bid, v, a in rows if a == "approved"]
    if _inv("lifecycle", "order_by_word_pos") == "yes":
        approved_rows.sort(key=lambda r: k._word_pos(conn, r[0], r[1]))
    approved = [v for _, _, v in approved_rows]
    if _inv("lifecycle", "closed_is_terminal") == "yes" and "closed" in approved and approved[-1] != "closed":
        approved = [v for v in approved if v != "closed"] + ["closed"]
    proposed = [v for _, _, v, a in rows if a == "proposed"]
    if not proposed:
        return []
    if conn.execute("SELECT 1 FROM current WHERE entity=? AND attr='acct.status' AND approval='proposed'"
                    " AND value='closed' AND NULLIF(valid_to,'') IS NOT NULL", (entity,)).fetchone():
        return ["a closed account cannot expire and reopen"]
    # a suspension (or an invite) that ends by date would hand the account back to the status under it with no
    # approved move: only an active status may carry an end date (C86-A2, antigravity 12-31)
    dated = conn.execute("SELECT value FROM current WHERE entity=? AND attr='acct.status' AND approval='proposed'"
                         " AND value NOT IN ('active','closed') AND NULLIF(valid_to,'') IS NOT NULL", (entity,)).fetchone()
    if dated:
        return ["a %s status can't end on a date; ending it needs an approved status move" % dated[0]]
    allowed = {(r["from_status"], r["to_status"]) for r in read_csv("lifecycle.csv")}
    statuses = {r["to_status"] for r in read_csv("lifecycle.csv")} | {r["from_status"] for r in read_csv("lifecycle.csv")}
    if len(set(proposed)) > 1:
        return ["%s has %d status moves waiting (%s); settle one at a time" % (entity, len(set(proposed)), ", ".join(proposed))]
    new = proposed[-1]
    if new not in statuses:
        return ["%s isn't a status in lifecycle.csv" % new]
    if not approved:
        return [] if new in ("invited", "active") else ["a new account starts invited or active, not %s" % new]
    if (approved[-1], new) not in allowed:
        return ["lifecycle.csv has no move from %s to %s" % (approved[-1], new)]
    need = next(r["capability"] for r in read_csv("lifecycle.csv") if (r["from_status"], r["to_status"]) == (approved[-1], new))
    if snap is not None and not snap.can(by, need, "accounts")["allowed"]:
        return ["moving %s from %s to %s needs %s" % (entity, approved[-1], new, need)]
    return []


def change_status(conn, acct, to, by, at, batch=None):
    """Propose an account's next status; approve() checks the move against lifecycle.csv."""
    return propose(conn, batch or "status-%s-%s" % (acct[5:], at), [{"entity": acct, "attr": "acct.status", "value": to}],
                   at, by)


# ----------------------------------------------------------------- the snapshot
class Accounts:
    """Every accounts row the store believed at `known_at`. Only approved rows count for anything that grants."""

    def __init__(self, conn, known_at=rt.EVER, on=None):
        self.conn, self.known_at, self.on = conn, known_at, on
        self.approved, self.proposed = {}, {}
        # latest recorded wins (break-it ACCT-01: a later undated "closed" must beat an earlier dated "active")
        for (e, a, v, appr, _o, _vf, _vt, _l) in rt.believed_in_order(conn, known_at, on):
            if not e.startswith(PREFIXES) or appr == "rejected":
                continue
            (self.approved if appr == "approved" else self.proposed).setdefault(e, {})[a] = v

    def accounts(self):
        return {e: d for e, d in self.approved.items() if e.startswith("acct:")}

    def account_of(self, principal):
        for e, d in self.accounts().items():
            if d.get("acct.principal") == principal:
                return e
        return None

    def links(self, acct):
        return [d for e, d in sorted(self.approved.items()) if e.startswith("link:") and d.get("acct.account") == acct]

    def requests(self, problems=None):
        """Each request as it was asked: the rows of its own ask batch. A later proposal to the same req: entity from
        anyone can't turn a see into a forget (break-it DSAR-05)."""
        import datetime as dt
        out, sources = {}, {}
        days = {r["kind"]: int(r["deadline_days"]) for r in read_csv("request-kinds.csv")}
        q = ("SELECT entity, attr, value, source FROM store WHERE entity GLOB 'req:*' AND admitted_in = 'ask-' || substr(entity, 5)"
             " AND learned_at <= ? ORDER BY stmt_id")
        for e, a, v, source in self.conn.execute(q, (k._read_time(self.conn, self.known_at) if self.known_at != rt.EVER else "9999",)):
            out.setdefault(e, {}).setdefault(a, v)
            sources.setdefault(e, set()).add(source)
        for e, req in list(out.items()):
            if not all(req.get(a) for a in ("req.subject", "req.kind", "req.asked_by", "req.asked_on")):
                reason = "incomplete request"
            elif sources[e] != {req["req.asked_by"]}:
                reason = "request source differs from requester"
            elif req["req.kind"] not in days:
                reason = "unknown request kind"
            else:
                try:
                    dt.date.fromisoformat(req["req.asked_on"]) + dt.timedelta(days=days[req["req.kind"]])
                    continue
                except (ValueError, OverflowError):
                    reason = "invalid request deadline"
            if problems is not None:
                problems[e] = reason
            del out[e]
        return out


# ----------------------------------------------------------------- sign in
def sign_in(conn, issuer, subject, at, on=None):
    """Map an identity provider's (issuer, subject) to a principal, or refuse with the reason. Every attempt, good or
    bad, writes a receipt, so failed sign-ins are part of the audit."""
    k._read_time(conn, at)   # validate UTC timestamp before writing any receipt
    today = _iso_date(at)
    on = on or today   # break-it ACCT-02: an expired or future sign-in row doesn't count today
    # C112 F01: the sign-in must be valid on the day of acting (`today`), and on `on` if specified: a backdated
    # `on` cannot revive an expired sign-in or account, and `[erased]` or blank credentials never sign anyone in.
    days = sorted({today, on})
    out = {"principal": None, "account": None, "refused": None}
    if not issuer or not subject or not str(issuer).strip() or not str(subject).strip() or rt._erased(subject):
        out["refused"] = "that sign-in credential is blank or erased"
    else:
        resolved = []
        for day in days:
            snap = Accounts(conn, known_at=at, on=day)
            methods = [(e, d) for e, d in sorted(snap.approved.items()) if e.startswith("signin:")
                       and d.get("acct.issuer") == issuer and d.get("acct.subject") == subject]
            pending = [e for e, d in snap.proposed.items() if e.startswith("signin:")
                       and d.get("acct.issuer") == issuer and d.get("acct.subject") == subject]
            if not methods:
                out["refused"] = ("that sign-in is proposed and not yet approved" if pending
                                  else "no approved sign-in method matches that issuer and subject")
                break
            if any(d.get("acct.method") not in METHODS for _, d in methods):   # break-it ACCT-03
                out["refused"] = "that sign-in names no method we accept (%s)" % "|".join(sorted(METHODS))
                break
            if len({d.get("acct.account") for _, d in methods}) > 1:
                out["refused"] = "that identity is tied to more than one account; a person must settle which"
                break
            acct = methods[0][1].get("acct.account")
            a = snap.accounts().get(acct)
            if not a:
                out["refused"] = "the account %s isn't approved" % acct
                break
            if a.get("acct.status") != "active":
                out["refused"] = "the account %s is %s" % (acct, a.get("acct.status") or "without a status")
                break
            if not (a.get("acct.principal") or "").startswith(PRINCIPAL_KINDS):
                out["refused"] = "the account %s names no person, agent or service" % acct
                break
            resolved.append((a["acct.principal"], acct))
        if out["refused"] is None:
            if len(set(resolved)) != 1:
                out["refused"] = "that identity resolves differently across dates; a person must settle which"
            else:
                out.update(principal=resolved[0][0], account=resolved[0][1])
    run = "signin:%s:%s" % (at, hashlib.sha256(json.dumps([issuer, subject]).encode()).hexdigest()[:10])
    k._receipts(conn, run, [("sign in", "signin rows, acct rows", "", "approved method on an active account",
                             "refused" if out["refused"] else "pass",
                             out["refused"] or "%s as %s" % (out["account"], out["principal"]))])
    conn.commit()
    out["receipt"] = run
    return out


def read_signed_in(conn, issuer, subject, kind, obj, at, on=None):
    """Sign in, then read through the rights module as that principal. A refused sign-in reads nothing."""
    today = _iso_date(at)
    on = on or today
    s = sign_in(conn, issuer, subject, at, on=on)
    if s["refused"]:
        return {"rows": [], "refused": s["refused"], "sign_in": s["receipt"]}
    if _inv("live_read", "dual_day_intersection") == "yes" and on != today:
        r_now = rt.read(conn, s["principal"], kind, obj, at, on=today)
        if r_now["refused"]:
            r_now["sign_in"] = s["receipt"]
            return r_now
        r_on = rt.read(conn, s["principal"], kind, obj, at, on=on, record=False)
        if r_on["refused"]:
            return {"rows": [], "columns": r_on.get("columns", {}), "refused": r_on["refused"],
                    "sign_in": s["receipt"], "receipt": r_now.get("receipt")}
        cols = {}
        for a in sorted(set(r_now["columns"]) | set(r_on["columns"])):
            t1 = r_now["columns"].get(a, {"treatment": "hide"})
            t2 = r_on["columns"].get(a, {"treatment": "hide"})
            cols[a] = max((t1, t2), key=lambda t: rt.RESTRICT[t["treatment"]])
        if not any(t["treatment"] in ("show", "mask") for t in cols.values()):
            return {"rows": [], "columns": cols,
                    "refused": "every column is aggregate-only or hidden for %s across %s and %s" % (s["principal"], today, on),
                    "sign_in": s["receipt"], "receipt": r_now.get("receipt")}
        by_ent_on = {row["entity"]: row for row in r_on["rows"]}
        rows = []
        for row in r_now["rows"]:
            if row["entity"] not in by_ent_on:
                continue
            shown = {"entity": row["entity"]}
            for a, t in cols.items():
                if t["treatment"] == "show":
                    shown[a] = row.get(a)
                elif t["treatment"] == "mask":
                    # Take masked value from whichever day already masked it, or mask the show value
                    if r_now["columns"].get(a, {}).get("treatment") == "mask":
                        shown[a] = row.get(a)
                    elif r_on["columns"].get(a, {}).get("treatment") == "mask":
                        shown[a] = by_ent_on[row["entity"]].get(a)
                    else:
                        shown[a] = rt._mask(row.get(a))
            rows.append(shown)
        return {"rows": rows, "columns": cols, "refused": None, "sign_in": s["receipt"], "receipt": r_now.get("receipt")}
    out = rt.read(conn, s["principal"], kind, obj, at, on=on)
    out["sign_in"] = s["receipt"]
    return out


# ----------------------------------------------------------------- role admin (groups in the rights module)
def add_member(conn, user, group, by, at, valid_from=None, valid_to=None):
    kind, name = user.split(":", 1)
    who = name if kind == "user" else "%s-%s" % (kind, name)   # an agent and a user with one name get two edges
    eid = "edge:member-%s-%s" % (who, group.split(":", 1)[1])
    if _inv("role_admin", "collision_free_edge_id") == "yes":
        existing = conn.execute("SELECT attr, value FROM store WHERE entity=? AND attr IN ('from', 'to')", (eid,)).fetchall()
        if existing and any((a == "from" and v != user) or (a == "to" and v != group) for a, v in existing):
            eid = "%s-%s" % (eid, hashlib.sha256(json.dumps([user, group]).encode()).hexdigest()[:8])
    rows = [{"entity": eid, "attr": a, "value": v, "valid_from": valid_from, "valid_to": valid_to}
            for a, v in (("from", user), ("kind", "member_of"), ("to", group))]
    propose(conn, "admin-add-%s-%s" % (eid[5:], at), rows, at, by)
    return eid


def end_member(conn, edge, by, at, last_day):
    """Propose that a membership ends on `last_day`: the edge's rows come again with valid_to set. Until a second
    person approves, the membership stands (an ending only takes access away, and only once approved)."""
    cur = conn.execute("SELECT attr, value, valid_from FROM current WHERE entity=? AND approval='approved'",
                       (edge,)).fetchall()
    if not cur:
        raise k.Refusal(["%s has no approved rows to end" % edge])
    if any(vf and last_day < vf for _, _, vf in cur):
        raise k.Refusal(["%s can't end on %s, before it starts" % (edge, last_day)])
    rows = [{"entity": edge, "attr": a, "value": v, "valid_from": vf, "valid_to": last_day} for a, v, vf in cur]
    return propose(conn, "admin-end-%s-%s" % (edge[5:], at), rows, at, by)


def role_admin(conn, at, on):
    """The admin screen as rows: each group with its members, approved, waiting to be added or waiting to end."""
    snap = rt.Rights(conn, known_at=at, on=on)
    pending_end = {e for (e, a, v, appr, _o, _vf, vt, _l) in k.believed(conn, at)
                   if e.startswith("edge:") and appr == "proposed" and vt}
    groups = {}
    for (e, d) in [(e, d) for e, d in snap.ents.items() if e.startswith("edge:")]:
        if d.get("kind") != "member_of":
            continue
        state = "approved" if d["_approved"] else "waiting to be added"
        if e in pending_end and d["_approved"]:   # a proposed add with an end date is still only waiting to be added
            state = "waiting to end"
        groups.setdefault(d.get("to"), []).append({"member": d.get("from"), "edge": e, "state": state})
    return {g: sorted(m, key=lambda x: x["member"]) for g, m in sorted(groups.items())}


# ----------------------------------------------------------------- what if
def _require(snap, who, caps, obj):
    if not any(snap.can(who, c, obj)["allowed"] for c in caps):
        raise k.Refusal(["%s holds none of %s on %s" % (who, ", ".join(caps), obj)])


def what_if(conn, asker, p, at, on, join=(), leave=(), kind="claim", obj=None, record=True):
    """What p would gain and lose if they joined or left groups, before anyone proposes it. Nothing is written to the
    store and no values are shown: only which rows, columns and capabilities change. Only someone who may audit or
    set rights can ask."""
    # The asker asks today: a grant that ended or hasn't started fails today, so `on` may look back or ahead for an
    # auditor who holds the grant now (C86-A1; A1-R1, antigravity's 9687ba51 review). Read only, so today alone.
    _require(_rights_on(conn, at), asker, ("audit_rights", "set_rights"), "rights")
    snap = _rights_on(conn, at, on)
    if p not in snap.principals() or not snap.ents[p]["_approved"]:
        raise k.Refusal(["%s isn't an approved principal" % p])
    # Whether p's account is active is the rights module's own answer (one active account beside a closed old one is
    # active: PR 122 review F1), taken before the picture clears it to show what the rules alone give p.
    active = p not in snap.inactive
    snap.inactive = set()   # the picture is what the rules give p
    join, leave = list(join), list(leave)
    for g in join + leave:
        if g not in snap.ents or snap.kind(g) != "group" or not snap.ents[g]["_approved"]:
            raise k.Refusal(["%s isn't a group in the rights rows" % g])

    for g in leave:
        if g in snap.groups(p) and not any(
                e.get("kind") == "member_of" and e.get("from") == p and e.get("to") == g and e["_approved"]
                for e in snap.edges):
            raise k.Refusal(["%s is inherited, leave a direct group instead" % g])

    def picture(s):
        rows = {e for e, d in s.visible(p, kind).items() if d["visible"]}
        attrs = sorted({a for row in s.data.get(kind, {}).values() for a in row if not a.startswith("_")})
        cols = {a: s.column(p, kind, a)["treatment"] for a in attrs}
        pairs = sorted({(g.get("capability"), g.get("object")) for _, g in s._grant_items})
        caps = {"%s on %s" % cp for cp in pairs if s.can(p, cp[0], cp[1])["allowed"]}
        # what a read would really return (break-it WHATIF-01): the read capability and a readable column too
        can_read = active and s.can(p, rt._read_cap(s, p), target)["allowed"] and any(t in ("show", "mask") for t in cols.values())
        return rows, cols, caps, sorted(s.groups(p)), can_read

    target = obj or "project:%ss" % kind

    before = picture(snap)
    after_snap = rt.Rights(conn, known_at=at, on=on or _iso_date(at))
    after_snap.inactive = set()
    after_snap.edges = [e for e in after_snap.edges
                        if not (e.get("kind") == "member_of" and e.get("from") == p and e.get("to") in leave
                                and e.get("_approved"))]   # leaving ends approved memberships only (WHATIF-04)
    after_snap.edges += [{"from": p, "kind": "member_of", "to": g, "_approved": True} for g in join]
    after = picture(after_snap)
    out = {"who": p, "join": list(join), "leave": list(leave),
           "rows_gained": sorted(after[0] - before[0]), "rows_lost": sorted(before[0] - after[0]),
           "columns_changed": {a: [before[1][a], after[1].get(a)] for a in before[1] if before[1][a] != after[1].get(a)},
           "capabilities_gained": sorted(after[2] - before[2]), "capabilities_lost": sorted(before[2] - after[2]),
           "groups_after": after[3], "can_read": [before[4], after[4]],
           "readable_rows_gained": sorted((after[0] if after[4] else set()) - (before[0] if before[4] else set())),
           "readable_rows_lost": sorted((before[0] if before[4] else set()) - (after[0] if after[4] else set())),
           "written": False}
    if not record:   # a read-only preview (the HUD) commits nothing
        return out
    run = "whatif:%s:%s" % (at, hashlib.sha256(json.dumps([asker, p, list(join), list(leave)]).encode()).hexdigest()[:10])
    k._receipts(conn, run, [("what if", "rights rows", "", "nothing written", "pass",
                             "%s asked about %s: +%d/-%d rows" % (asker, p, len(out["rows_gained"]), len(out["rows_lost"])))])
    conn.commit()
    out["receipt"] = run
    return out


# ----------------------------------------------------------------- rights audit
AUDIT_PREFIXES = ("edge:", "rule:", "col:", "grant:", "ent:", "setting:", "acct:", "signin:", "link:")


def rights_audit(conn, asker, at, entity=None):
    """Who changed which right: every version of every rights and accounts row, who proposed it, who decided, when,
    and what it replaced; then every sign-in attempt. Only someone with audit_rights or set_rights can read it."""
    at = k._read_time(conn, at)   # break-it ACCT-10: 06:00:00Z and 06:00Z are the same moment
    snap = _rights_on(conn, at)
    _require(snap, asker, ("audit_rights", "set_rights"), "rights")
    decided = {d: (by, when, choice) for d, by, when, choice in
               conn.execute("SELECT decision_id, decided_by, decided_at, choice FROM decisions")}
    q = ("SELECT stmt_id, entity, attr, value, approval, source, approved_by, learned_at, superseded_at, valid_from, valid_to"
         " FROM store WHERE learned_at <= ? ORDER BY learned_at, stmt_id")
    changes = []
    last = {}
    for (sid, e, a, v, appr, src, appr_by, learned, sup, vf, vt) in conn.execute(q, (at,)):
        if not e.startswith(AUDIT_PREFIXES) or (entity and e != entity):
            continue
        key = (e, a)
        row = {"when": learned, "entity": e, "attr": a, "value": v, "state": appr, "valid_to": vt,
               "was": last.get(key), "proposed_by": src, "decided_by": None}
        if appr in ("approved", "rejected") and appr_by in decided:
            row["decided_by"] = decided[appr_by][0]
        elif appr == "approved":
            row["decided_by"] = appr_by   # approved by a policy at admission
        changes.append(row)
        if appr == "approved":
            last[key] = v
    signins = [{"run": r, "result": res, "detail": det} for r, res, det in
               conn.execute("SELECT run_id, result, detail FROM receipts WHERE run_id GLOB 'signin:*' ORDER BY run_id")
               if _moment(r.split(":", 1)[1].rsplit(":", 1)[0]) <= _moment(at)]   # 06:00:59Z is after 06:00Z (C86 ACC-08)
    return {"changes": changes, "sign_ins": signins}


# ----------------------------------------------------------------- people's requests about their own data
def ask(conn, req_id, subject_acct, kind, asked_by, at, target=None, value=None, why=None):
    if not isinstance(req_id, str) or not re.fullmatch(r"req:[A-Za-z0-9][\w.-]*", req_id):
        # a request's rows go on its own entity, never onto an account or a claim (C86 ACC-07)
        raise k.Refusal(["%r isn't a request id (req:<name>)" % (req_id,)])
    kinds = {r["kind"] for r in read_csv("request-kinds.csv")}
    if kind not in kinds:
        raise k.Refusal(["%s isn't a request kind in request-kinds.csv" % kind])
    rows = [("req.subject", subject_acct), ("req.kind", kind), ("req.asked_by", asked_by), ("req.asked_on", _iso_date(at))]
    rows += [(a, v) for a, v in (("req.target", target), ("req.value", value), ("req.why", why)) if v is not None]
    propose(conn, "ask-%s" % req_id[4:], [{"entity": req_id, "attr": a, "value": v} for a, v in rows], at, asked_by)
    return req_id


def _closed_requests(conn, at):
    """Requests whose run had ended by `at`: each end is a decision row with its time, so replaying an older report
    shows what was open then (break-it DSAR-05)."""
    at = k._read_time(conn, at)
    return {subj for subj, in conn.execute("SELECT subject FROM decisions WHERE choice='closed' AND decided_at <= ?", (at,))}


def _record_end(conn, state, at):
    if state.get("status") in ("done", "failed"):
        req = state["ctx"]["req_id"]
        if not conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", ("closed:" + req,)).fetchone():
            k.decide(conn, "closed:" + req, req, "closed", "request %s at %s" % (state["status"], state.get("failed_at") or "the end"),
                     state["ctx"]["handler"], at)
            conn.commit()
    return state


def _ever_closed(conn, req_id):
    """Whether the request's run has ended at any time on record. A guard against running it again asks this, not
    _closed_requests(at): an earlier `at` would see it open again (A3-B2, antigravity's f98dd882 review)."""
    return conn.execute("SELECT 1 FROM decisions WHERE choice='closed' AND subject=?", (req_id,)).fetchone() is not None


def _subject_now(ctx):
    """The person the request's subject account names in the run's current accounts, or None."""
    return (ctx["accounts"].accounts().get(ctx["req"].get("req.subject")) or {}).get("acct.principal")


def _subjects(ctx):
    """Everyone who has been the request's subject during the run: none of them may do one of its person steps."""
    return {p for p in [ctx.get("subject_principal"), *(ctx.get("subject_principals") or ())] if p}


def due(conn, at, on):
    """Open requests with their deadline from request-kinds.csv; overdue ones first."""
    days = {r["kind"]: int(r["deadline_days"]) for r in read_csv("request-kinds.csv")}
    import datetime as dt
    out = []
    closed = _closed_requests(conn, at)
    for e, d in Accounts(conn, known_at=at).requests().items():
        if e in closed:
            continue
        asked = dt.date.fromisoformat(d["req.asked_on"])
        deadline = asked + dt.timedelta(days=days[d["req.kind"]])
        out.append({"request": e, "kind": d["req.kind"], "due": deadline.isoformat(),
                    "overdue": deadline < dt.date.fromisoformat(on)})
    return sorted(out, key=lambda x: (not x["overdue"], x["due"]))


# The tools step rows may name. A row can only call what is registered here: rows choose, code doesn't import.
def verify_requester(ctx):
    req = ctx["req"]
    acct = ctx["accounts"].accounts().get(req["req.subject"])
    if not acct:
        return False, "the subject %s isn't an approved account" % req["req.subject"]
    ctx["subject_principal"] = acct.get("acct.principal")
    asked_by = req["req.asked_by"]
    # Someone asking for another person needs handle_requests on the day they asked, on the day it's handled and on
    # the day the handler names: an `on` before an expiry or after a start can't lend it (A1-B1, antigravity 9687ba51)
    snap = _Acting(ctx["conn"], ctx["at"], ctx.get("on"), req.get("req.asked_on"))
    if asked_by == ctx["subject_principal"] or snap.can(asked_by, "handle_requests", "requests")["allowed"]:
        return True, "asked by %s for %s" % (asked_by, req["req.subject"])
    return False, "%s is neither the person nor someone who may handle requests for them" % asked_by


NOT_DATA = ("term:", "req:", "setting:") + tuple(rt.PREFIX) + PREFIXES


def gather_records(ctx):
    """Every row about the person: entities that a subject link names (link kind = attr, link value = value), in any
    version the store believed by now, expired ones too, plus their held rows. Only links count. A staff member who
    appears in other people's rows (Frank as care manager) is not what those rows are about (break-it DSAR-01/03)."""
    conn, accts, req = ctx["conn"], ctx["accounts"], ctx["req"]
    if req.get("req.kind") == "forget":
        # Include expired identity rows only for erasure. Proposed links never confer ownership.
        accts = Accounts(conn, known_at=ctx["at"])
        ctx["erase_accounts"] = accts
    links = [l for l in accts.links(req["req.subject"]) if l.get("acct.value") not in (None, "", ERASED)]
    keys = {(l.get("acct.kind"), l.get("acct.value")) for l in links}
    rows = [r for r in rt.believed_in_order(conn, ctx["at"])
            if r[3] != "rejected" and not r[0].startswith(NOT_DATA)]
    held = conn.execute("SELECT entity, attr, value FROM holds WHERE entity IS NOT NULL AND held_at <= ? ORDER BY hold_id",
                        (k._read_time(conn, ctx["at"]),)).fetchall()
    # Only approved rows can tie an existing record to the person. A proposal or a held row that says "this is m06's"
    # counts only for an entity with no approved rows at all, so nobody can steer a see or a forget onto someone
    # else's record by proposing a link value (break-it C86 F1).
    vetted = {e for e, a, v, appr, *_ in rows if appr == "approved"}
    ents = {e for e, a, v, appr, *_ in rows if appr == "approved" and (a, v) in keys}
    ents |= {e for e, a, v, appr, *_ in rows if appr != "approved" and (a, v) in keys and e not in vetted}
    ents |= {e for e, a, v in held if (a, v) in keys and e not in vetted}
    if _inv("dsar_gather", "hold_disputed_unvetted") == "yes":
        cutoff = k._read_time(conn, ctx["at"])
        link_attrs = {a for a, _ in keys}
        for ent in sorted(ents - vetted):
            # An unvetted entity cannot be hijacked by proposing a conflicting subject key or foreign-source link
            ent_store = conn.execute(
                "SELECT attr, value, source, admitted_in FROM store WHERE entity=? AND approval<>'rejected' AND learned_at<=?",
                (ent, cutoff)).fetchall()
            ent_holds = conn.execute(
                "SELECT attr, value, source, batch_id FROM holds WHERE entity=? AND held_at<=?",
                (ent, cutoff)).fetchall()
            all_ev = ent_store + ent_holds
            disputed = False
            for a in link_attrs:
                vals = {v for ea, v, _, _ in all_ev if ea == a and v not in (None, "", ERASED)}
                if len(vals) > 1:
                    disputed = True
                    break
            if not disputed:
                match_prov = {(src, bat) for ea, v, src, bat in all_ev if (ea, v) in keys}
                other_prov = {(src, bat) for ea, v, src, bat in all_ev if ea not in link_attrs and v not in (None, "", ERASED)}
                if other_prov and not (match_prov & other_prov):
                    disputed = True
            if disputed:
                ents.discard(ent)
    found = {}
    for e, a, v, *_ in rows + [tuple(h) for h in held]:
        if e in ents and v is not None and v != ERASED:
            found.setdefault(e, {})[a] = v
    ctx["records"] = found
    ctx["links"] = links
    return True, "%d records through %d links" % (len(found), len(links))


def _words(x):
    """The words of a value once width forms, invisible format characters and odd spaces are folded away."""
    text = unicodedata.normalize("NFKC", str(x))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf").casefold().split()


def _ident(x):
    """How mask_others compares identifiers (C112 review C3): "Ｆrank  (contractor)", "user: frank" and a trailing
    zero-width space all fold to the same key as the plain value."""
    return "".join(_words(x))


def mask_others(ctx):
    # The record search includes expired values. Use the same knowledge cutoff here.
    conn = ctx["conn"]
    cutoff = k._read_time(conn, ctx["at"])
    snap = rt.Rights(conn, known_at=ctx["at"], on=None)
    subj_p = ctx.get("subject_principal")
    subj_acct = ctx["req"].get("req.subject")
    me_raw = {subj_p, (snap.ents.get(subj_p) or {}).get("login"), (snap.ents.get(subj_p) or {}).get("label")}
    me_raw.update(link.get("acct.value") for link in ctx["links"])
    for (v,) in conn.execute("SELECT value FROM store WHERE entity=? AND attr='acct.label' AND learned_at<=?",
                             (subj_acct, cutoff)):
        me_raw.add(v)
    others_raw, labels_raw = set(), set()
    for e, d in snap.ents.items():
        if snap.kind(e) in ("user", "agent", "service") and e != subj_p:
            others_raw |= {e, d.get("login")}
            labels_raw.add(d.get("label"))
    # C112 F06: include superseded historical logins, links, labels, and signin subjects of other people,
    # and match case/whitespace-insensitively so variants like "USER:FRANK" or "Frank (contractor)" never leak.
    other_signins = {e for e, in conn.execute(
        "SELECT DISTINCT entity FROM store WHERE entity GLOB 'signin:*' AND attr='acct.account' AND value<>? AND learned_at<=?",
        (subj_acct, cutoff))}
    for e, a, v, approval in conn.execute(
            "SELECT entity, attr, value, approval FROM store WHERE learned_at<=?", (cutoff,)):
        if approval == "rejected" or not v or rt._erased(v):
            continue
        if e.startswith(PRINCIPAL_KINDS) and e != subj_p and a == "rights.login":
            others_raw.add(v)
        elif (e.startswith(PRINCIPAL_KINDS) and e != subj_p and a == "rights.label") or (
                e.startswith("acct:") and e != subj_acct and a == "acct.label"):
            labels_raw.add(v)
        elif e.startswith("link:") and a == "acct.value":
            others_raw.add(v)
        elif e in other_signins and a == "acct.subject":
            others_raw.add(v)
    if _inv("dsar_mask", "mask_other_account_ids") == "yes":
        for (e,) in conn.execute(
                "SELECT DISTINCT entity FROM store WHERE entity GLOB 'acct:*' AND entity<>? "
                "AND approval<>'rejected' AND learned_at<=?", (subj_acct, cutoff)):
            others_raw.add(e)
    # A display name counts only when it is more than one word: a one-word label such as "Pat" is also an ordinary
    # value, and masking it would withhold the subject's own data (C112 review C3, over-masking).
    others_raw |= {x for x in labels_raw if x and len(_words(x)) > 1}
    me_norm = {_ident(x) for x in me_raw if x and not rt._erased(x)}
    others_norm = {_ident(x) for x in others_raw if x and not rt._erased(x)} - me_norm - {""}
    shown, masked = {}, 0
    for ent, row in ctx["records"].items():
        shown[ent] = {}
        for a, v in row.items():
            if v is not None and _ident(v) in others_norm:
                shown[ent][a] = "[another person]"
                masked += 1
            else:
                shown[ent][a] = v
    ctx["shown"] = shown
    return True, "%d values naming other people masked" % masked


def who_could_see(ctx):
    snap = ctx["rights"]
    # Evaluate current permissions against the gathered values, even for expired rows.
    ctx["viewers"] = {}
    for ent, row in ctx["records"].items():
        kind = ent.split(":")[0]
        target = "project:%ss" % kind
        ctx["viewers"][ent] = [
            p for p in snap.principals()
            if rt._access(snap, p, target)["allowed"]   # an inactive account reads nothing, so it can't see either
            and snap.row_decision(p, kind, ent, row)["visible"]
            and any(snap.column(p, kind, a)["treatment"] in ("show", "mask") for a in row)
        ]
    return True, "viewers listed for %d records" % len(ctx["viewers"])


def _origins(conn, ents, at):
    out = {}
    for (e, a, v, appr, origin, vf, vt, learned) in k.believed(conn, at):
        if e in ents:
            out.setdefault(e, {})[a] = {"approval": appr, "origin": origin, "learned_at": learned,
                                        "valid_from": vf, "valid_to": vt}
    return out


def write_files(ctx):
    rows = [{"entity": e, "attr": a, "value": "" if v is None else v}   # a declared blank reads back as "" (DSAR-07)
            for e, r in sorted(ctx["shown"].items()) for a, v in sorted(r.items())]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["entity", "attr", "value"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    files = {"records.csv": buf.getvalue(), "records.json": json.dumps(rows, indent=1, sort_keys=True) + "\n"}
    out_dir = ctx.get("out_dir")
    digests = {}
    for name, text in files.items():
        digests[name] = hashlib.sha256(text.encode()).hexdigest()
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
            with open(os.path.join(out_dir, name), encoding="utf-8", newline="") as f:
                if hashlib.sha256(f.read().encode()).hexdigest() != digests[name]:
                    return False, "%s didn't read back to its digest" % name
    back = list(csv.DictReader(io.StringIO(files["records.csv"])))
    if back != rows or json.loads(files["records.json"]) != rows:
        return False, "the files don't read back to the same rows"
    ctx["files"], ctx["digests"] = files, digests
    return True, " ".join("%s=%s" % (n, d[:12]) for n, d in sorted(digests.items()))


def deliver(ctx):
    ctx["answer"] = {"request": ctx["req_id"], "records": ctx.get("shown"), "viewers": ctx.get("viewers"),
                     "origins": _origins(ctx["conn"], set(ctx.get("records") or {}), ctx["at"]),
                     "digests": ctx.get("digests")}
    return True, "answer ready for %s" % ctx["req"]["req.subject"]


def check_target(ctx):
    target = ctx["req"].get("req.target") or ""
    cut = target.find(".", target.find(":")) if ":" in target else -1
    ent, attr = (target[:cut], target[cut + 1:]) if cut > 0 else ("", "")
    if ent not in ctx["records"] or attr not in ctx["records"][ent]:
        return False, "%s isn't one of this person's records" % (target or "(no target)")
    if attr in {r["attr"] for r in read_csv("retention.csv")}:
        return False, "%s is protected by retention" % attr
    if any(link.get("acct.kind") == attr for link in ctx["links"]):
        return False, "%s identifies the subject" % attr
    ctx["target"] = (ent, attr)
    return True, "%s.%s is theirs" % (ent, attr)


def _pending_correction(conn, ent, attr):
    return conn.execute("SELECT stmt_id, value, source, admitted_in FROM current "
                        "WHERE entity=? AND attr=? AND approval='proposed'", (ent, attr)).fetchall()


def propose_correction(ctx):
    ent, attr = ctx["target"]
    value = ctx["req"].get("req.value")
    if value is None:
        return False, "the request names no corrected value"
    conn = ctx["conn"]
    span = conn.execute("SELECT valid_from, valid_to FROM current WHERE entity=? AND attr=? AND approval='approved' "
                        "ORDER BY learned_at DESC, stmt_id DESC", (ent, attr)).fetchone() or (None, None)
    row = {"entity": ent, "attr": attr, "value": value, "valid_from": span[0], "valid_to": span[1]}   # DSAR-06
    rt._stage_admit(conn, "correct-%s" % ctx["req_id"][4:], [row], ctx["at"],
                    ctx["req"]["req.asked_by"], rt.STRICT)
    st = conn.execute("SELECT approval FROM current WHERE entity=? AND attr=? ORDER BY stmt_id", (ent, attr)).fetchall()
    if ("approved",) not in st or ("proposed",) not in st:
        return False, "the correction didn't land as a proposal beside the original"
    pending = _pending_correction(conn, ent, attr)
    if len(pending) != 1 or pending[0][1:] != (value, ctx["req"]["req.asked_by"], "correct-" + ctx["req_id"][4:]):
        return False, "the correction needs one matching proposal"
    ctx["correction"] = (ent, attr, *pending[0])
    return True, "%s.%s proposed beside the original" % (ent, attr)


def decide_correction(ctx, by, approve_it, decision_id):
    """The person step for a correction: a data owner other than the requester approves or rejects it."""
    # Hold the kernel write lock from the statement check through the decision.
    with k._writer(ctx["conn"]):
        return _decide_correction_locked(ctx, by, approve_it, decision_id)


def _decide_correction_locked(ctx, by, approve_it, decision_id):
    ent, attr = ctx["target"]
    if by == ctx["req"]["req.asked_by"] or by in _subjects(ctx):
        raise k.Refusal(["%s asked for this correction and can't also decide it" % by])
    if not _Acting(ctx["conn"], ctx["at"], ctx.get("on")).can(by, "correct_data", "requests")["allowed"]:   # break-it DSAR-02
        raise k.Refusal(["%s doesn't hold correct_data, so can't decide a correction" % by])
    pending = _pending_correction(ctx["conn"], ent, attr)
    if (len(pending) != 1 or (ent, attr, *pending[0]) != ctx.get("correction")
            or pending[0][1] != ctx["req"].get("req.value") or pending[0][2] != ctx["req"]["req.asked_by"]):
        raise k.Refusal(["the correction changed since review began"])
    ent_proposers = _proposers(ctx["conn"], ent)
    if _inv("four_eyes", "alias_equivalence") == "yes" and rt.proposers_match_actor(ctx["conn"], by, ent_proposers, ctx["at"]):
        ent_proposers = ent_proposers | {by}
    if by in ent_proposers:
        raise k.Refusal(["a proposer cannot decide this correction"])
    (k.approve if approve_it else k.reject)(ctx["conn"], ent, by, decision_id, ctx["at"], attr=attr)
    return True, "%s %s the correction" % (by, "approved" if approve_it else "rejected")


def _plan_erasure(ctx):
    keep = {r["attr"]: r for r in read_csv("retention.csv")}
    ctx["retained"] = {(e, a): keep[a] for e, r in ctx["records"].items() for a in r if a in keep}
    ctx["to_erase"] = sorted((e, a) for e, r in ctx["records"].items() for a in r if (e, a) not in ctx["retained"])
    ctx["erase_targets"] = _erase_targets(ctx)


def check_retention(ctx):
    _plan_erasure(ctx)
    for (e, a), why in sorted(ctx["retained"].items()):
        k._receipts(ctx["conn"], "retain:%s:%s.%s" % (ctx["req_id"], e, a),
                    [("retain", "retention.csv", "", "kept by a retention row", "held", "%s: %s" % (why["law"], why["why"]))])
    ctx["erase_digest"] = _erase_digest(ctx)
    return True, "%d values to erase, %d kept by retention rows; review digest %s" % (
        len(ctx["to_erase"]), len(ctx["retained"]), ctx["erase_digest"][:12])


def _erase_targets(ctx):
    accts, subject = ctx["erase_accounts"], ctx["req"]["req.subject"]
    conn = ctx["conn"]
    cutoff = k._read_time(conn, ctx["at"])
    targets = list(ctx["to_erase"])
    # A pending change of owner cannot redirect erasure onto another account.
    for e, d in {**accts.proposed, **accts.approved}.items():
        if d.get("acct.account") == subject:
            if e.startswith("link:"):
                targets.append((e, "acct.value"))
            elif e.startswith("signin:"):
                targets.append((e, "acct.subject"))
    # C112 F06: rejected or held signin:/link: rows for this subject never appear in accts.approved/proposed,
    # so include them unless an approved row assigns that entity to a different account.
    other_approved = {e for e, d in accts.approved.items() if d.get("acct.account") not in (None, subject)}
    for table, tcol in (("store", "learned_at"), ("holds", "held_at")):
        for e, in conn.execute(
                "SELECT DISTINCT entity FROM %s WHERE (entity GLOB 'signin:*' OR entity GLOB 'link:*') "
                "AND attr='acct.account' AND value=? AND %s<=?" % (table, tcol), (subject, cutoff)):
            if e in other_approved:
                continue
            targets.append((e, "acct.subject" if e.startswith("signin:") else "acct.value"))
    targets += [(subject, "acct.label")]
    p = (accts.accounts().get(subject) or {}).get("acct.principal")
    if p:
        targets += [(p, "rights.label"), (p, "rights.login")]   # the id stays as the audit key; the name and login go
    targets += [(e, a) for e, d in accts.requests().items() if d.get("req.subject") == subject for a in ("req.value", "req.why")]
    return sorted(set(targets))


def _erase_digest(ctx):
    """Bind the review to every target and its versions, including held values."""
    rows = []
    for e, a in ctx["erase_targets"]:
        for table in ("store", "holds", "intake", "outcomes"):
            rows.extend((e, a, table, v) for v, in ctx["conn"].execute(
                "SELECT value FROM %s WHERE entity=? AND attr=? ORDER BY value" % table, (e, a)))
    review = [ctx["req_id"], ctx["to_erase"], sorted(ctx["retained"]), ctx["erase_targets"], rows]
    return hashlib.sha256(json.dumps(review).encode()).hexdigest()


def _review_matches(ctx, digest):
    fresh = dict(ctx)
    gather_records(fresh)
    _plan_erasure(fresh)
    return digest == ctx["erase_digest"] == _erase_digest(ctx) == _erase_digest(fresh)


def approve_erase(ctx, by, approve_it, decision_id, digest=None):
    """The person step for forget: someone holding erase_data, who didn't ask, approves the exact list they reviewed
    (its digest, from check_retention). A no ends the request."""
    snap = _Acting(ctx["conn"], ctx["at"], ctx.get("on"))
    if by == ctx["req"]["req.asked_by"] or by in _subjects(ctx):
        raise k.Refusal(["%s asked for this erase and can't also approve it" % by])
    if not snap.can(by, "erase_data", "requests")["allowed"]:
        raise k.Refusal(["%s doesn't hold erase_data" % by])
    if approve_it and not _review_matches(ctx, digest):
        raise k.Refusal(["the erase scope changed or digest differs: review it again"])
    k.decide(ctx["conn"], decision_id, ctx["req_id"], "approve" if approve_it else "reject",
             "erase %s by %s" % ("approved" if approve_it else "refused", by), by, ctx["at"])
    ctx["erase_decision"] = decision_id if approve_it else None
    return approve_it, "%s %s the erase" % (by, "approved" if approve_it else "refused")


def _written_forms(v):
    """v as audit text may hold it: as is, inside %r (either quote style) and inside JSON."""
    r = repr(v)[1:-1]
    return {v, r, json.dumps(v)[1:-1], json.dumps(v, ensure_ascii=False)[1:-1], r.replace("'", "\\'"),
            r.replace('"', '\\"')}   # JSON as written either way, non-ASCII escaped or not (fold recheck F2-04)


def erase(ctx):
    """Overwrite each value in every version (store, intake, holds, outcomes), and the subject links. This is the one
    place values are changed in place: a law beats our never-overwrite rule, and the decision row says who allowed it."""
    if not ctx.get("erase_decision"):
        return False, "no approved erase decision"
    conn, n = ctx["conn"], 0
    subject = ctx["req"]["req.subject"]
    accts = ctx["accounts"]
    targets = ctx["erase_targets"]
    values = {r[0] for (e, a) in targets for table in ("store", "holds", "intake", "outcomes") for r in conn.execute(
        "SELECT value FROM %s WHERE entity=? AND attr=? AND value IS NOT NULL AND value<>?" % table, (e, a, ERASED))}
    with k._writer(conn):
        if not _review_matches(ctx, ctx["erase_digest"]):
            return False, "the erase scope changed after approval: review it again"
        for (e, a) in targets:
            for table in ("store", "intake", "holds", "outcomes"):
                n += conn.execute("UPDATE %s SET value=? WHERE entity=? AND attr=? AND IFNULL(value,'')<>?" % table,
                                  (ERASED, e, a, ERASED)).rowcount
        # Ownership comes from the request id or the account slot in a sign-in,
        # never from finding a matching value in arbitrary audit text (C86 F2).
        requests = {e for e, a in targets if a == "req.why" and e.startswith("req:")}
        signins = {e for e, a in targets if a == "acct.subject" and e.startswith("signin:")}
        # Each value as written and as %r or JSON would have rendered it (an escaped newline or quote is still the
        # value: PR 122 review F02, antigravity 12-29). Longest first, so a value never leaves a piece of a longer one.
        forms = sorted({f for v in filter(None, values) for f in _written_forms(v)}, key=len, reverse=True)
        scrub = [re.compile(r"(?<![\w.@-])%s(?![\w@-])" % re.escape(f)) for f in forms]
        # A row this erase owns outright (a decision about an erased row, a hold on an erased attribute) loses the value
        # even inside a longer token such as m06-patient or m06@other.example (PR 122 review P2-3).
        scrub_owned = [re.compile(r"(?<!\w)%s(?!\w)" % re.escape(f)) for f in forms]
        for rid, att, step, read, wrote, detail in conn.execute(
                "SELECT run_id, attempt, step, read, wrote, detail FROM receipts "
                "WHERE run_id GLOB 'request:*' OR run_id GLOB 'retain:*' OR run_id GLOB 'signin:*'").fetchall():
            kind, _, key = rid.partition(":")
            if kind == "request":
                owned = key.rpartition(":")[0] in requests
            elif kind == "retain":
                owned = any(key == f"{req}:{e}.{a}" for req in requests for e, a in ctx["retained"])
            else:
                owned = ((detail or "").startswith((subject + " as ", "the account " + subject + " "))
                         or key in signins or rid in signins)
            if not owned:
                continue
            cols = (read, wrote, detail)
            # Legacy proposals rendered the value with %r, including escaped newlines.
            if kind == "request" and key.endswith(":propose") and detail:
                head, marker, rest = detail.partition(" proposed as ")
                _, suffix, tail = rest.rpartition(" beside the original")
                if marker and suffix:
                    detail = head + marker + ERASED + suffix + tail
            new = (read, wrote, detail)
            for pattern in scrub:
                new = tuple(pattern.sub(ERASED, col) if col else col for col in new)
            if new != cols:
                conn.execute("UPDATE receipts SET read=?, wrote=?, detail=? WHERE run_id=? AND attempt=? AND step=?",
                             (*new, rid, att, step))
        # A decision about one of the erased rows quotes the values it approved (attr='value'): those go too. The
        # decision, who made it and when stay (C86 ACC-02, antigravity 12-29). Ownership is the decision's subject,
        # an erased entity or one of its attributes, never a value found in some other decision's text.
        owned_ents = {e for e, a in targets}
        for did, subj, reason in conn.execute("SELECT decision_id, subject, reason FROM decisions").fetchall():
            if subj not in owned_ents and subj.split(".", 1)[0] not in owned_ents:
                continue
            new = reason
            for pattern in scrub_owned:
                new = pattern.sub(ERASED, new)
            if new != reason:
                conn.execute("UPDATE decisions SET reason=? WHERE decision_id=?", (new, did))
        # A hold on an erased attribute quotes its value in its reason ("this one (s1) says 'X'"): the value column went
        # above, the reason goes here (PR 122 review F01). The hold, its code and when it was held stay.
        for (e, a) in targets:
            for hid, reason in conn.execute("SELECT hold_id, reason FROM holds WHERE entity=? AND attr=?", (e, a)).fetchall():
                new = reason
                for pattern in scrub_owned:
                    new = pattern.sub(ERASED, new)
                if new != reason:
                    conn.execute("UPDATE holds SET reason=? WHERE hold_id=?", (new, hid))
    left = [t for t in ("store", "intake", "holds", "outcomes")
            for (e, a) in targets if conn.execute("SELECT 1 FROM %s WHERE entity=? AND attr=? AND IFNULL(value,'')<>?"
                                                         % t, (e, a, ERASED)).fetchone()]
    if left:
        return False, "values survived in %s" % ", ".join(sorted(set(left)))
    ctx["erased"] = targets
    if accts.accounts().get(subject, {}).get("acct.status") != "closed":   # break-it DSAR-03: forgotten means closed
        change_status(conn, subject, "closed", ctx["handler"], ctx["at"], batch="forget-close-%s" % ctx["req_id"][4:])
    return True, "%d stored values erased across %d attributes (decision %s)" % (n, len(targets), ctx["erase_decision"])


def close_account(ctx, by, approve_it, decision_id):
    """The person step after an erase: a second person with set_accounts approves closing the account (approve()
    checks four eyes and lifecycle.csv). Refusing leaves the erase done and the account as it was."""
    subject = ctx["req"]["req.subject"]
    # like every other person step, neither the asker nor anyone who has been the subject decides it: the subject
    # could otherwise veto closing their own forgotten account (C86-A4-B2, antigravity's 0b867f10 recheck)
    if by == ctx["req"]["req.asked_by"] or by in _subjects(ctx):
        raise k.Refusal(["%s asked for this erase or is its subject, so can't decide closing %s" % (by, subject)])
    pending = ctx["conn"].execute("SELECT 1 FROM current WHERE entity=? AND attr='acct.status' AND value='closed' "
                                  "AND approval='proposed'", (subject,)).fetchone()
    if not pending:
        if _inv("dsar_forget", "require_approved_closed") == "yes":
            cur_status = Accounts(ctx["conn"], known_at=ctx["at"], on=ctx.get("on")).accounts().get(subject, {}).get("acct.status")
            if cur_status != "closed":
                raise k.Refusal(["%s is still %s and has no pending closing proposal; propose closing again"
                                 % (subject, cur_status or "without an approved status")])
        return True, "%s was already closed" % subject
    # deciding either way takes set_accounts and someone other than who proposed the closing (break-it C86 F5)
    if not _Acting(ctx["conn"], ctx["at"], ctx.get("on")).can(by, "set_accounts", "accounts")["allowed"]:
        raise k.Refusal(["%s doesn't hold set_accounts, so can't decide closing %s" % (by, subject)])
    subj_proposers = _proposers(ctx["conn"], subject)
    if _inv("four_eyes", "alias_equivalence") == "yes" and rt.proposers_match_actor(ctx["conn"], by, subj_proposers, ctx["at"]):
        subj_proposers = subj_proposers | {by}
    if by in subj_proposers:
        raise k.Refusal(["%s proposed closing %s and can't also decide it" % (by, subject)])
    if not approve_it:
        return False, "%s refused closing %s" % (by, subject)
    approve(ctx["conn"], subject, by, decision_id, ctx["at"], on=ctx.get("on"))
    return True, "%s approved closing %s" % (by, subject)


def list_copies(ctx):
    ctx["copies"] = read_csv("copies.csv")
    return True, "%d outside copies to chase" % len(ctx["copies"])


TOOLS = {"accounts:" + f.__name__: f for f in (verify_requester, gather_records, mask_others, who_could_see, write_files,
                                               deliver, check_target, propose_correction, check_retention, erase,
                                               list_copies)}
PERSON_STEPS = {("correct", "decide"): decide_correction, ("forget", "approve"): approve_erase,
                ("forget", "close"): close_account}


def handle(conn, req_id, by, at, on=None, out_dir=None, handoffs=None):
    """Run a request's steps from rows/steps.csv as `by`, who must hold handle_requests. Returns the run state: done,
    waiting on a person step (finish it with resume_request) or failed at a named step."""
    import steps as st
    k._read_time(conn, at)   # a real UTC time, or a refusal
    latest = conn.execute(k.LATEST_TIME_SQL).fetchone()[0]
    # Nothing that happened after `at` may be unseen: a handler whose grant was revoked at 06:10 can't start a run
    # at 06:06 (A3-B2b, antigravity's 163b8fa6 recheck). Compared as instants, not with k._time_problem, which
    # also refuses times a read may name (test_minute_means_zero_seconds); the writes still check the shape.
    if latest and _moment(at) < _moment(latest):
        raise k.Refusal(["can't handle %s at %s, before the latest recorded time %s" % (req_id, at, latest)])
    on = on or _iso_date(at)
    _require(_Acting(conn, at, on), by, ("handle_requests",), "requests")   # the handler acts today (C86-A1)
    snap = _rights_on(conn, at, on)
    if _ever_closed(conn, req_id):   # a refused or finished run stays ended, whatever `at` says: ask again (C86-A3, A3-B2)
        raise k.Refusal(["%s is already closed; a new request is needed to run it again" % req_id])
    accts = Accounts(conn, known_at=at, on=on)
    problems = {}
    req = accts.requests(problems).get(req_id)
    if req_id in problems:
        raise k.Refusal([problems[req_id]])
    if not req:
        raise k.Refusal(["no request %s" % req_id])
    subject = accts.accounts().get(req.get("req.subject")) or {}
    ctx = {"conn": conn, "req_id": req_id, "req": req, "at": at, "on": on, "rights": snap, "accounts": accts,
           "out_dir": out_dir, "handler": by,
           "subject_principal": subject.get("acct.principal")}   # known from the start, whoever does verify (DSAR-04)
    state = {"steps": st.plan(req["req.kind"], ROWS, handoffs), "ctx": ctx, "next": 0}
    return _record_end(conn, st.run(state, TOOLS, _receipt(conn, req_id)), at)


def resume_request(conn, state, by, at, **decision):
    """Finish the person step the run waits on, as `by`, at `at`: the time the person acted, which the caller must
    give. It is checked before anything happens, so a stale time refuses cleanly instead of failing half way, and the
    rest of the run (decisions, the closing record) happens at it too: nothing is backdated (DSAR-05). Rights are
    read on the later of the request's day and the day of acting, so a grant that ended in between grants nothing."""
    import steps as st
    ctx = state["ctx"]
    problem = k._time_problem(conn, at)
    from datetime import datetime
    if not problem and datetime.fromisoformat(at[:-1]) < datetime.fromisoformat(ctx["at"][:-1]):   # receipts carry no time, so the store alone can't see this backdate
        problem = "the person can't act at %s, before the request was handled at %s" % (at, ctx["at"])
    if problem:
        raise k.Refusal([problem])
    if _ever_closed(conn, ctx["req_id"]):   # a saved copy of a waiting run can't finish a request already ended (A3-B1)
        raise k.Refusal(["%s is already closed; a new request is needed to run it again" % ctx["req_id"]])
    cur_step = state["steps"][state["next"]]["step"]
    # C112 F05: a saved copy of an earlier waiting step (e.g. forget.approve after erase already ran) cannot replay
    # and abort or re-decide a step that already completed with pass or fail.
    if conn.execute("SELECT 1 FROM receipts WHERE run_id=? AND result IN ('pass', 'fail')",
                    ("request:%s:%s" % (ctx["req_id"], cur_step),)).fetchone():
        raise k.Refusal(["%s step %s was already decided and cannot be replayed" % (ctx["req_id"], cur_step)])
    keys = ("at", "on", "rights", "accounts", "subject_principal", "subject_principals")
    before = {key: ctx.get(key) for key in keys}
    ctx["at"], ctx["on"] = at, max(ctx.get("on") or "", _iso_date(at))
    # the steps after this one read the rights and accounts as they stand now, not as they stood when the run began:
    # a grant that ended or an account suspended in between counts (C86-A4, antigravity 12-31)
    ctx["rights"] = _rights_on(conn, at, ctx["on"])
    ctx["accounts"] = Accounts(conn, known_at=at, on=ctx["on"])
    # and so does the subject: an account approved in between names its person now, and the one it named before
    # still counts, so neither can do a step of their own request (A4-B1, antigravity's 9687ba51 review)
    now = _subject_now(ctx)
    ctx["subject_principals"] = sorted(_subjects(ctx) | ({now} if now else set()))
    ctx["subject_principal"] = now or ctx.get("subject_principal")
    try:
        return _resume_at(conn, state, by, decision)
    except Exception:   # a refusal or a bad call (Antigravity's note): either way the request stays as it was
        ctx.update(before)
        raise


def _resume_at(conn, state, by, decision):
    import steps as st
    s = state["steps"][state["next"]]
    ctx = state["ctx"]
    fn = PERSON_STEPS.get((ctx["req"]["req.kind"], s["step"]))
    if fn:
        decision["by"] = by
    else:
        # any other step a person does: someone who may handle requests, and neither the asker nor the person (DSAR-04)
        if by == ctx["req"].get("req.asked_by") or by in _subjects(ctx):
            raise k.Refusal(["%s asked for this request or is its subject, so can't do its %s step" % (by, s["step"])])
        _require(_Acting(conn, ctx["at"], ctx.get("on")), by, ("handle_requests",), "requests")
        decision.setdefault("detail", "done by %s" % by)
    return _record_end(conn, st.resume(state, TOOLS, _receipt(conn, state["ctx"]["req_id"]), fn, **decision), ctx["at"])


def _receipt(conn, req_id):
    def write(step, result, detail):
        k._receipts(conn, "request:%s:%s" % (req_id, step["step"]),
                    [(step["step"], step["tool"] or "a person", "", step["check"], result, "%s (%s)" % (detail, step["done_by"]))])
        conn.commit()
    return write


# ----------------------------------------------------------------- the demo world
def demo(conn=None):
    """The rights demo, then accounts: Pat proposes the grants and Sam approves; Sam proposes accounts, Carol approves."""
    conn = rt.demo(conn)
    install(conn, "2026-12-02T09:00Z")
    rt.propose_and_approve(conn, "accounts-grants", read_csv("demo-grants.csv"), "2026-12-02T09:05Z", "user:pat",
                           "user:sam", "2026-12-02T09:10Z")
    propose(conn, "demo-accounts", read_csv("demo-accounts.csv"), "2026-12-02T09:15Z", "user:sam")
    for i, ent in enumerate(sorted({r["entity"] for r in read_csv("demo-accounts.csv")})):
        approve(conn, ent, "user:carol", "demo-accounts:%d" % i, "2026-12-02T09:20Z")
    change_status(conn, "acct:frank", "suspended", "user:sam", "2026-12-05T10:00Z")   # the contract paused
    approve(conn, "acct:frank", "user:carol", "demo-suspend-frank", "2026-12-05T10:05Z")
    return conn


if __name__ == "__main__":
    c = demo()
    at, on = "2026-12-12T06:00Z", "2026-12-12"
    for iss, sub in (("https://login.heronwood.example", "8f3a-alice"), ("urn:contractor-idp.example", "frank@contractor.example"),
                     ("https://login.heronwood.example", "nobody")):
        s = sign_in(c, iss, sub, at, on=on)
        print("sign in %-28s %s" % (sub, s["refused"] or "as " + s["principal"]))
    w = what_if(c, "user:dana", "user:bob", at, on, join=["grp:east-analysts"])
    print("what if bob joined East analysts: +%d rows, capabilities +%s" % (len(w["rows_gained"]), w["capabilities_gained"]))
