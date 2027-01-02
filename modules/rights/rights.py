# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""rights v0.1 (first pass): who may see which rows, which columns, and do what, as rows through the kernel's gate.

Everything that decides access is a row in the store, admitted through the gate like any other fact:
  principals   user:, grp:, agent: entities (rights.kind, rights.label, rights.login)
  membership   edge: rows, kind member_of (groups nest); reports_to edges give a management tree
  entitlements ent: rows (rights.principal, rights.key, rights.value), with valid_from/valid_to for access that ends
  row rules    rule: rows (principal, applies_to, effect allow|deny, attr, op all|eq|entitled|self|under|held, arg, unless)
  column rules col: rows (principal, applies_to, attr, treatment show|mask|aggregate_only|hide)
  grants       grant: rows (principal, object path, capability, effect)
  settings     setting: rows (rights.setting), so the evaluation order itself is data

Rights rows are admitted under a strict policy, so every one starts proposed. A proposed ALLOW never grants anything;
a proposed DENY already denies (fail closed; both are settings). approve() is four-eyes: the approver must hold
set_rights and must not be the row's proposer. Nobody bypasses row rules by being an admin, owner or author.

The code here is only the evaluator: it reads the rows as of any recorded time and valid date, so "who could see
claim c07 on 3 November, and by which rule" is a query, not an investigation. Every read writes a kernel receipt.
"""
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402

ROWS = os.path.join(HERE, "rows")
STRICT = {"name": "rights-strict-v1", "auto_approve": ()}
SCHEMA_POLICY = {"name": "rights-dictionary-v1", "auto_approve": ("supplied",)}
EVER = "9999-12-31T23:59Z"
RESTRICT = {"show": 0, "mask": 1, "aggregate_only": 2, "hide": 3}
PREFIX = {"user:": "user", "agent:": "agent", "service:": "service", "grp:": "group"}
# What each row-rule op needs filled in. A rule missing one (or with no usable op, e.g. a typo held at the gate) can't
# be evaluated: as a DENY it takes every row it applies to, as an ALLOW it grants nothing (C93 K10, antigravity 12-27:
# a DENY with op=eq and no arg compared val == None and fell open). op=held keeps its own meaning (untranslated_rule).
OP_NEEDS = {"all": (), "eq": ("attr", "arg"), "entitled": ("attr", "arg"), "self": ("attr",), "under": ("attr",)}
# Settings whose absence must not open anything (C93 K10: a fresh install had no untranslated_rule row, and
# None != "deny_all" let a held ALLOW show every row). An approved setting row still overrides these.
FAIL_CLOSED_SETTINGS = {"untranslated_rule": "deny_all", "four_eyes": "yes"}   # four_eyes: C86-R1 (agy 12-31)
MIN_CELL_DEFAULT = 11


def _min_cell(snap):
    """setting:min_cell as a whole number of at least 2. Missing, not a number, or 1 and below falls back to the
    default instead of turning suppression off or crashing (C86-R6, antigravity 12-31): no group has fewer than one
    row, so 1 suppresses nothing, the same as 0 (R6-B1)."""
    try:
        n = int(str(snap.setting("min_cell")).strip())
    except (TypeError, ValueError):
        return MIN_CELL_DEFAULT
    return n if n >= 2 else MIN_CELL_DEFAULT


def _incomplete(rule):
    if rule.get("op") == "held":
        return False
    need = OP_NEEDS.get(rule.get("op"))
    return need is None or any(rule.get(f) in (None, "") for f in need)


OWN_PREFIXES = tuple(PREFIX) + ("edge:", "ent:", "rule:", "col:", "grant:", "setting:")


def _canonical_path(obj):
    """project:x/workbook:y: no empty, '.' or '..' segment, no backslash, no surrounding spaces, each segment kind:name."""
    if not isinstance(obj, str) or "\\" in obj or obj != obj.strip():
        return False
    return all(seg and seg == seg.strip() and seg not in (".", "..") for seg in obj.split("/"))


def read_csv(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def security_invariants():
    """U6 row-driven security invariants read at runtime from rows/security-invariants.csv."""
    return read_csv("security-invariants.csv")


def _inv_map(category):
    return {r["key"]: r["value"] for r in security_invariants()
            if r.get("category") == category and r.get("enforced") == "yes"}


def _inv(category, key, default="yes"):
    return _inv_map(category).get(key, default)


def _fold_unicode(text):
    """Apply NFKC and invisible-Cf stripping per rows/security-invariants.csv (`ident_fold`)."""
    steps = _inv_map("ident_fold")
    s = str(text)
    if steps.get("nfkc") == "yes":
        s = unicodedata.normalize("NFKC", s)
    if steps.get("strip_cf") == "yes":
        s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf")
    return s


def _fold_ident(text, collapse_ws=False):
    """Fold Unicode width, format characters, whitespace and case according to rows/security-invariants.csv."""
    steps = _inv_map("ident_fold")
    s = _fold_unicode(text)
    if steps.get("strip_ws") == "yes":
        s = "".join(s.split()) if collapse_ws else s.strip()
    if steps.get("casefold") == "yes":
        s = s.casefold()
    return s


def actor_aliases(conn, principal, at=EVER):
    """Every folded identifier that names `principal` (principal id, logins, accounts, signin subjects) per
    rows/security-invariants.csv (`four_eyes_alias`), so four-eyes cannot be bypassed through an alias."""
    sources = _inv_map("four_eyes_alias")
    raw = set()
    if not principal:
        return raw
    if sources.get("principal_id") == "yes":
        raw.add(principal)
    cutoff = k._read_time(conn, at) if at != EVER else "9999"
    acct_ids = set()
    if sources.get("rights.login") == "yes":
        for (v,) in conn.execute(
                "SELECT value FROM store WHERE entity=? AND attr='rights.login' AND approval<>'rejected' AND learned_at<=?",
                (principal, cutoff)):
            if v and not _erased(v):
                raw.add(v)
    if sources.get("acct.account") == "yes" or sources.get("acct.subject") == "yes":
        for (e,) in conn.execute(
                "SELECT DISTINCT entity FROM store WHERE entity GLOB 'acct:*' AND attr='acct.principal' "
                "AND value=? AND approval<>'rejected' AND learned_at<=?", (principal, cutoff)):
            acct_ids.add(e)
            if sources.get("acct.account") == "yes":
                raw.add(e)
    if sources.get("acct.subject") == "yes" and acct_ids:
        placeholders = ",".join("?" * len(acct_ids))
        signins = [e for (e,) in conn.execute(
            "SELECT DISTINCT entity FROM store WHERE entity GLOB 'signin:*' AND attr='acct.account' "
            "AND value IN (%s) AND approval<>'rejected' AND learned_at<=?" % placeholders,
            (*sorted(acct_ids), cutoff))]
        if signins:
            sp = ",".join("?" * len(signins))
            for (v,) in conn.execute(
                    "SELECT value FROM store WHERE entity IN (%s) AND attr='acct.subject' "
                    "AND approval<>'rejected' AND learned_at<=?" % sp, (*signins, cutoff)):
                if v and not _erased(v):
                    raw.add(v)
    out = set()
    for item in raw:
        folded = _fold_ident(item)
        if folded:
            out.add(folded)
        compact = _fold_ident(item, collapse_ws=True)
        if compact:
            out.add(compact)
    return out


def proposers_match_actor(conn, actor, proposers, at=EVER):
    """True when any proposer string in `proposers` folds to an alias of `actor`."""
    if not actor or not proposers:
        return False
    aliases = actor_aliases(conn, actor, at=at)
    for src in proposers:
        if not src:
            continue
        if _fold_ident(src) in aliases or _fold_ident(src, collapse_ws=True) in aliases:
            return True
    return False


def approve_kind_matches_prefix(conn, entity):
    """A principal entity's rights.kind must match its prefix (rows/security-invariants.csv `prefix_kind`), so
    agent:rogue can never be approved with rights.kind=user to bypass ai_read (C104-F02)."""
    locks = _inv_map("prefix_kind")
    want = next((kind for pre, kind in locks.items() if entity.startswith(pre)), None)
    if want is None:
        return []
    rows = conn.execute("SELECT value FROM current WHERE entity=? AND attr='rights.kind' AND approval IN ('proposed', 'approved')",
                        (entity,)).fetchall()
    bad = sorted({v or "" for (v,) in rows if v != want})
    return ["%s prefix requires rights.kind=%s, not %r" % (entity, want, v) for v in bad]


def _stage_admit(conn, batch, rows, at, source, policy):
    staged = [{"source_row": "%s-%d" % (batch, i), "entity": r["entity"], "attr": r["attr"], "value": r["value"],
               "source": source, "origin": "supplied", "valid_from": r.get("valid_from") or None,
               "valid_to": r.get("valid_to") or None} for i, r in enumerate(rows)]
    k.stage(conn, batch, staged)
    return k.admit(conn, batch, at, policy=policy)


def install(conn, at, owner="owner"):
    """The dictionary for rights.* and the demo's claim.* attributes, then the bootstrap grant (the owner's one step:
    naming the first person who may approve rights changes)."""
    rows = []
    for t in read_csv("terms.csv"):
        e = "term:" + t["attr"]
        rows += [{"entity": e, "attr": "meaning", "value": t["meaning"]}, {"entity": e, "attr": "type", "value": t["type"]},
                 {"entity": e, "attr": "owner", "value": "rights module"}]
        if t["allowed"]:
            rows.append({"entity": e, "attr": "allowed", "value": t["allowed"]})
        if t["blank_meaning"]:
            rows.append({"entity": e, "attr": "blank_meaning", "value": t["blank_meaning"]})
    _stage_admit(conn, "rights-dictionary", rows, at, "rights module", SCHEMA_POLICY)
    _stage_admit(conn, "rights-bootstrap", read_csv("bootstrap.csv"), at, owner, STRICT)
    for ent in sorted({r["entity"] for r in read_csv("bootstrap.csv")}):
        k.approve(conn, ent, owner, "bootstrap:" + ent, at)


def believed_in_order(conn, known_at, on=None):
    """k.believed, in the order the rows were recorded (learned_at, then statement id), so folding them lets the later
    decision win: a dated "active" and a later undated "closed" are both valid on a day, even in one minute (ACCT-01)."""
    rows = k.believed(conn, known_at, valid_on=on)
    # keyed on everything believed() returns that tells rows apart (approval and both dates too), so an unapproved
    # proposal that repeats an approved value can't lift that value's place in the order (recheck of PR 1096)
    order = {}
    q = ("SELECT stmt_id, entity, attr, value, approval, valid_from, valid_to, learned_at FROM store WHERE learned_at <= ?")
    for sid, *key in conn.execute(q, (k._read_time(conn, known_at),)):
        order[tuple(key)] = max(sid, order.get(tuple(key), 0))
    return sorted(rows, key=lambda r: (r[7], order.get((r[0], r[1], r[2], r[3], r[5], r[6], r[7]), 0)))


# The capabilities that decide proposals and requests: a proposed deny never takes them away early (C112 review C1).
DECISION_CAPABILITIES = ("set_rights", "set_accounts", "sign_close", "erase_data")


def proposers_since_decision(conn, entity):
    """Follow each pending row back through its proposals. A decision on another
    attribute cannot end this chain, even when every change has the same timestamp."""
    return {r[0] for r in conn.execute("""
        WITH RECURSIVE pending(id, source) AS (
            SELECT stmt_id, source FROM current WHERE entity=? AND approval='proposed'
            UNION
            SELECT s.stmt_id, s.source FROM store s JOIN pending p ON s.superseded_by=p.id
            WHERE s.entity=? AND s.approval='proposed'
        ) SELECT DISTINCT source FROM pending""", (entity, entity))}


def propose(conn, batch, rows, at, by):
    """Rights rows from a person or agent: admitted through the gate, all proposed. `by` is recorded as the source."""
    return _stage_admit(conn, batch, rows, at, by, STRICT)


def load_data(conn, batch, rows, at, source="demo warehouse"):
    return _stage_admit(conn, batch, rows, at, source, k.DEFAULT_POLICY)


def approve(conn, entity, by, decision_id, at):
    """Four-eyes approval of a proposed rights entity: `by` must hold set_rights on the day and must not have proposed
    it. Only rights entities: an account or anything else has its own approver (break-it ACCT-05)."""
    if not entity.startswith(OWN_PREFIXES):
        raise k.Refusal(["%s isn't a rights entity; set_rights can't approve it" % entity])
    snap = Rights(conn, known_at=at, on=at[:10])
    # everyone who proposed since the last decision, superseded proposals too (break-it ACCT-08),
    # and any aliased/folded form of `by` (C104-F01)
    proposers = proposers_since_decision(conn, entity)
    if proposers_match_actor(conn, by, proposers, at):
        proposers = proposers | {by}
    problems = []
    if snap.setting("four_eyes") != "no" and by in proposers:   # only an approved "no" turns it off (C86-R1)
        problems.append("%s proposed %s and can't also approve it (four eyes)" % (by, entity))
    if not snap.can(by, "set_rights", "rights")["allowed"]:
        problems.append("%s doesn't hold set_rights" % by)
    # a login another principal already has would make two principals one person to a BI tool (C86-R4)
    problems += approve_login_clashes(conn, entity)
    problems += approve_kind_matches_prefix(conn, entity)
    if problems:
        raise k.Refusal(problems)
    return k.approve(conn, entity, by, decision_id, at)


def propose_and_approve(conn, batch, rows, at, by, approver, at2):
    propose(conn, batch, rows, at, by)
    for i, ent in enumerate(sorted({r["entity"] for r in rows})):
        approve(conn, ent, approver, "%s:%d" % (batch, i), at2)


class Rights:
    """A snapshot of every rights row the store believed at `known_at`, valid on `on` (a date)."""

    def __init__(self, conn, known_at=EVER, on=None):
        self.conn, self.known_at, self.on = conn, known_at, on
        approved, proposed = {}, {}
        # latest recorded wins: a dated row and a later undated one are both valid on a day, and the later decision
        # must count (break-it ACCT-01), so fold rows in the order they were learned
        for (e, a, v, appr, _o, vf, vt, _l) in believed_in_order(conn, known_at, on):
            if appr == "rejected":
                continue
            key = a[7:] if a.startswith("rights.") else a
            (approved if appr == "approved" else proposed).setdefault(e, {})[key] = v
        approved_ents = {e: dict(d, _approved=True) for e, d in approved.items()}
        pending_ents = {e: dict(approved.get(e, {}), **d, _approved=False) for e, d in proposed.items()}
        # A principal is inactive when it has accounts and none of them is active: a closed old account beside an
        # active one blocks nothing (C86 F6 note), and one active account beside it doesn't reopen a suspended one only
        # because the suspended one is listed second.
        with_acct, active = set(), set()
        for e, d in approved_ents.items():
            if e.startswith("acct:") and d.get("acct.principal"):
                with_acct.add(d["acct.principal"])
                if d.get("acct.status") == "active":
                    active.add(d["acct.principal"])
        if on is not None:
            # an account whose dated rows have ended still says whose it was: without this, an expired account
            # dropped out of with_acct and its principal read as one with no accounts at all (C86-R2, agy 12-31)
            for (e, a, v, appr, *_rest) in k.believed(conn, known_at, valid_on=None):
                if appr == "approved" and e.startswith("acct:") and a == "acct.principal" and v:
                    with_acct.add(v)
        self.inactive = with_acct - active
        self.ents = dict(pending_ents)
        self.ents.update(approved_ents)
        self.approved_ents = approved_ents   # who a principal is (kind, login) comes only from here (PR 122 F07)
        self.settings = {e[8:]: d.get("setting") for e, d in approved_ents.items() if e.startswith("setting:")}

        def _pairs(prefix):
            out = []
            for e in sorted(approved_ents.keys() | pending_ents.keys()):
                if e.startswith(prefix):
                    if e in approved_ents:
                        out.append((e, approved_ents[e]))
                    if e in pending_ents:
                        out.append((e, pending_ents[e]))
            return out

        self.edges = [d for _, d in _pairs("edge:")]
        self._rule_items = _pairs("rule:")
        self._col_items = _pairs("col:")
        self._grant_items = _pairs("grant:")
        self._ent_items = _pairs("ent:")
        self.rules = {e: d for e, d in self.ents.items() if e.startswith("rule:")}
        self.cols = {e: d for e, d in self.ents.items() if e.startswith("col:")}
        self.grants = {e: d for e, d in self.ents.items() if e.startswith("grant:")}
        self.ent_rows = {e: d for e, d in self.ents.items() if e.startswith("ent:")}
        self.data = {}
        for e, d in approved_ents.items():   # a proposed claim, or a proposed value on one, is not data yet (C86 RT-05)
            if ":" in e and e.split(":")[0] not in ("edge", "rule", "col", "grant", "ent", "setting", "term", "user", "grp",
                                                     "agent", "service"):
                self.data.setdefault(e.split(":")[0], {})[e] = d

    # ------------------------------------------------------------- what counts
    def setting(self, name):
        v = self.settings.get(name)
        return FAIL_CLOSED_SETTINGS.get(name) if v is None else v

    def _counts(self, d, effect):
        """Approved rows count. A proposed row counts only in the safe direction (settings decide)."""
        if d["_approved"]:
            return True
        if effect == "deny":
            return self.settings.get("proposed_deny_counts", "yes") == "yes"
        return self.settings.get("proposed_allow_counts", "no") == "yes"

    def kind(self, p):
        if p == "*":
            return "everyone"
        # A proposed "rights.kind user" on agent:rogue mustn't turn it into a user (no ai_read check): an unapproved
        # principal is what its prefix says (PR 122 review F07, RIGHTS-09), and a prefix lock (C104-F02) prevents
        # an approved kind mismatch from downgrading agent: to user.
        locked = next((v for pre, v in _inv_map("prefix_kind").items() if p.startswith(pre)), None)
        if locked is not None:
            return locked
        d = self.approved_ents.get(p)
        return (d or {}).get("kind") or next((v for pre, v in PREFIX.items() if p.startswith(pre)), "unknown")

    def principals(self, kinds=("user", "agent", "service")):
        return sorted(e for e, d in self.ents.items() if d.get("kind") in kinds and self._counts(d, "allow"))

    def groups(self, p, effect="allow"):
        """Every group p belongs to, through nested groups. For deny, proposed memberships count too (fail closed)."""
        out, todo = set(), [p]
        while todo:
            x = todo.pop()
            for e in self.edges:
                if (e.get("kind") == "member_of" and e.get("from") == x and e.get("to") and self._counts(e, effect)
                        and e["to"] not in out):   # an edge missing its other end joins nothing (R11b)
                    out.add(e["to"])
                    todo.append(e["to"])
        return out

    def levels(self, p, effect="allow"):
        """Precedence levels, most specific first: the principal itself, its groups, everyone."""
        return [{p}, self.groups(p, effect), {"*"}]

    def applies(self, rule_principal, p, effect):
        return any(rule_principal in lv for lv in self.levels(p, effect))

    def under(self, p):
        """p and everyone who reports to p, at any depth (approved edges only: this grants)."""
        out, todo = {p}, [p]
        while todo:
            x = todo.pop()
            for e in self.edges:
                if (e.get("kind") == "reports_to" and e.get("to") == x and e.get("from") and self._counts(e, "allow")
                        and e["from"] not in out):
                    out.add(e["from"])
                    todo.append(e["from"])
        return out

    def entitled(self, p, key):
        mine = {p} | self.groups(p, "allow")
        return {d.get("value") for _, d in self._ent_items
                if d.get("principal") in mine and d.get("key") == key and self._counts(d, "allow")}

    # ------------------------------------------------------------- rows
    def _match(self, rule, row, p):
        op, attr, arg = rule.get("op"), rule.get("attr"), rule.get("arg")
        if _incomplete(rule):   # no usable op, or a missing attr/arg: a deny takes every row, an allow none
            return rule.get("effect") == "deny"
        val = row.get(attr)
        if op == "all":
            return True
        if op == "eq":
            return val is not None and val == arg
        if op == "entitled":
            return val is not None and val in self.entitled(p, arg)
        if op == "self":
            login = (self.approved_ents.get(p) or {}).get("login")
            targets = (p, login) if login and not _erased(login) else (p,)
            return val is not None and val in targets
        if op == "under":
            return val is not None and val in self.under(p)
        if op == "held":
            return rule.get("effect") == "deny" or self.setting("untranslated_rule") != "deny_all"
        return False

    def _eval_row(self, p, kind, row):
        allows, denies = [], []
        for rid, r in self._rule_items:
            if r.get("applies_to") != kind:
                continue
            eff = r.get("effect")
            if eff not in ("allow", "deny") or not self._counts(r, eff) or not self.applies(r.get("principal"), p, eff):
                continue
            if eff == "deny" and r.get("unless") and self.applies(r["unless"], p, "allow"):
                continue
            if r.get("op") == "held" and self.setting("untranslated_rule") == "deny_all":
                denies.append((rid, r))   # a rule we couldn't translate closes the table for its principals
                continue
            if self._match(r, row, p):
                (allows if eff == "allow" else denies).append((rid, r))
        ok = bool(allows) and not (denies and self.setting("deny_wins") != "no")
        if not allows and self.setting("default_effect") == "allow" and not denies:
            ok = True
        return ok, allows, denies

    def row_decision(self, p, kind, ent, row):
        ok, allows, denies = self._eval_row(p, kind, row)
        return {"visible": ok,
                "allowed_by": list(dict.fromkeys(rid for rid, _ in allows)),
                "denied_by": list(dict.fromkeys(rid for rid, _ in denies))}

    def visible(self, p, kind):
        return {e: self.row_decision(p, kind, e, row) for e, row in sorted(self.data.get(kind, {}).items())}

    # ------------------------------------------------------------- columns
    def column(self, p, kind, attr):
        """User rules beat group rules beat everyone; within a level the most restrictive wins (deny wins).
        Proposed column rules and proposed memberships can only tighten the treatment, never relax it."""
        allow_levels = self.levels(p, "allow")
        res = {"treatment": self.setting("column_default") or "hide", "by": "setting:column_default"}
        base_level = len(allow_levels)
        found = {}   # the most specific level with a rule naming this column, and the same for wildcard rules
        found_masked = {}
        for which in (attr, "*"):
            for i, lv in enumerate(allow_levels):
                hits = [(rid, c) for rid, c in self._col_items
                        if c.get("applies_to") == kind and c.get("attr") == which and c.get("principal") in lv
                        and c.get("treatment") in RESTRICT and self._counts(c, "allow")]
                if hits:
                    rid, c = max(hits, key=lambda h: RESTRICT[h[1]["treatment"]])
                    found[which] = (i, {"treatment": c["treatment"], "by": rid})
                    found_masked[which] = any(h[1]["treatment"] == "mask" for h in hits)
                    break
        masked = False
        if found:
            # A rule naming the column wins at its level or above. A wildcard at a more specific level may tighten it
            # but never relax it: a group's "*: aggregate_only" can't turn everyone's "claim.dx: hide" into a group-by
            # key (C86 RT-01, antigravity 12-29).
            # At the same level the two meet as equals and the stricter wins (deny wins within a level: PR 122 F03).
            named, wild = found.get(attr), found.get("*")
            if named and (not wild or named[0] < wild[0]):
                base_level, res = named
                masked = found_masked.get(attr, False)
            elif wild and named:
                base_level = wild[0]
                res = dict(max((wild[1], named[1]), key=lambda t: RESTRICT[t["treatment"]]))
                masked = found_masked.get(attr, False) or found_masked.get("*", False)
            if named:
                res = dict(res, named=named[1]["treatment"])   # what the rules naming this column say on their own
            else:
                base_level, res = wild
                masked = found_masked.get("*", False)
        named_t = res.get("named")
        named_level = found[attr][0] if attr in found else None
        wild_level = found["*"][0] if "*" in found else None

        def outranked(which, i):
            # Would approving the membership change the answer? A rule naming the column is outranked only by a more
            # specific named rule; a "*" rule by a more specific "*" rule or named rule. Measuring a named rule against
            # a wildcard's level let a group's "claim.dx: hide" wait behind a user's "*: show" (fold recheck F2-02).
            if which == attr:
                return named_level is not None and i > named_level
            return (wild_level is not None and i > wild_level) or (named_level is not None and i > named_level)

        if self.settings.get("proposed_deny_counts", "yes") == "yes":
            deny_levels = self.levels(p, "deny")
            for i, lv in enumerate(deny_levels):
                for rid, c in self._col_items:
                    if not (c.get("applies_to") == kind and c.get("attr") in (attr, "*") and c.get("principal") in lv
                            and c.get("treatment") in RESTRICT and self._counts(c, "deny")):
                        continue
                    if c["_approved"] and (c.get("principal") in allow_levels[i] or outranked(c.get("attr"), i)):
                        # already counted above; or reaching p only through a proposed membership at a level the
                        # approved rules outrank, where approving the membership would change nothing
                        continue
                    # A proposed rule tightens at any level until someone decides it: an emergency "*: hide" must
                    # not wait behind a group's show (PR 122 review F04). Fail closed.
                    if c["treatment"] == "mask":
                        masked = True   # C112 F03: mask and aggregate_only are orthogonal restrictions; never unlock aggregate()
                    if c.get("attr") == attr and c["treatment"] in ("mask", "hide") and (
                            named_t is None or RESTRICT[c["treatment"]] > RESTRICT[named_t]):
                        named_t = c["treatment"]   # aggregate() reads this: a masked key can't be a group (P2-1)
                    if RESTRICT[c["treatment"]] > RESTRICT[res["treatment"]]:
                        if res["treatment"] == "mask":
                            masked = True
                        res = {"treatment": c["treatment"], "by": rid}
        if named_t is not None:
            res = dict(res, named=named_t)
        if masked and res["treatment"] == "aggregate_only":
            res = dict(res, masked=True)
        return res

    # ------------------------------------------------------------- capabilities
    def _emergency_denies(self):
        """Pending deny grants that someone holding set_rights proposed, each as that person proposed it:
        [(grant id, {principal, object, capability, effect})]. Read from every pending proposal row, not only the
        latest, so a later proposal on the same grant by anyone else can't replace an emergency deny and disarm it
        (C112 review D1). A decision (approve or reject) on an attribute ends the rows proposed before it."""
        if "_emergency_list" in self.__dict__:
            return self._emergency_list
        self._emergency_list = []   # set first: the set_rights checks below never come back here (decision capability)
        cutoff = k._read_time(self.conn, self.known_at)
        rows = self.conn.execute("""
            SELECT r.entity, r.attr, r.value, r.source FROM store r
            WHERE r.entity GLOB 'grant:*' AND r.approval = 'proposed' AND r.learned_at <= ?
              AND NOT EXISTS (SELECT 1 FROM store d WHERE d.entity = r.entity AND d.attr = r.attr
                              AND d.approval IN ('approved', 'rejected') AND d.learned_at >= r.learned_at
                              AND d.learned_at <= ? AND d.stmt_id > r.stmt_id)
            ORDER BY r.stmt_id""", (cutoff, cutoff)).fetchall()
        by_source = {}
        for e, a, v, src in rows:
            by_source.setdefault((e, src), {})[a[7:] if a.startswith("rights.") else a] = v
        holds = {}
        for (e, src), spec in sorted(by_source.items()):
            g = dict(self.approved_ents.get(e, {}), **spec)
            if g.get("effect") != "deny":
                continue
            if src not in holds:
                holds[src] = self.can(src, "set_rights", "rights")["allowed"]
            if holds[src]:
                self._emergency_list.append((e, g))
        return self._emergency_list

    def can(self, p, capability, obj):
        """Most specific object level with a rule for this principal decides (content over project); at that level the
        principal's own rule beats its groups', and among groups deny wins; nothing at all is a deny. An inactive
        account's principal holds nothing, and an object path that isn't canonical matches nothing (C86 RT-02)."""
        if p in self.inactive:
            return {"allowed": False, "by": ["inactive account"], "level": None}
        if not _canonical_path(obj):
            return {"allowed": False, "by": ["object path %r isn't canonical" % (obj,)], "level": None}
        parts = obj.split("/")
        allow_levels = self.levels(p, "allow")
        deny_levels = self.levels(p, "deny")
        # C112 F04: a proposed emergency deny grant (e.g. *:deny on a parent project) fails closed across any
        # principal level and ancestor object until decided, matching column() PR 122 F04 symmetry. Only an emergency
        # that someone holding set_rights proposed counts here, and never on the capabilities that decide proposals,
        # so a proposal can't lock every approver out (C112 review C1); other proposed denies keep the ordinary order.
        if self.settings.get("proposed_deny_counts", "yes") == "yes" and capability not in DECISION_CAPABILITIES:
            deny_principals = set().union(*deny_levels)
            for depth in range(len(parts), 0, -1):
                here = "/".join(parts[:depth])
                prop_denies = sorted({gid for gid, g in self._emergency_denies()
                                      if g.get("object") == here and g.get("capability") == capability
                                      and g.get("principal") in deny_principals})
                if prop_denies:
                    return {"allowed": False, "by": prop_denies, "level": here}
        for depth in range(len(parts), 0, -1):
            here = "/".join(parts[:depth])
            for allow_lv, deny_lv in zip(allow_levels, deny_levels):
                # allow grants reach p only through approved memberships; deny grants also through proposed ones
                hits = [(gid, g) for gid, g in self._grant_items
                        if g.get("object") == here and g.get("capability") == capability
                        and g.get("effect") in ("allow", "deny")
                        and g.get("principal") in (allow_lv if g["effect"] == "allow" else deny_lv)
                        and self._counts(g, g["effect"])]
                if hits:
                    deny = sorted({gid for gid, g in hits if g["effect"] == "deny"})
                    if deny:
                        return {"allowed": False, "by": deny, "level": here}
                    return {"allowed": True, "by": sorted({gid for gid, _ in hits}), "level": here}
        return {"allowed": False, "by": ["setting:default_effect"], "level": None}

    # ------------------------------------------------------------- explain
    def explain(self, p, kind, ent):
        ok, allows, denies = self._eval_row(p, kind, self.data.get(kind, {}).get(ent, {}))
        lines = []
        for verb, hits in (("allowed", allows), ("denied", denies)):
            for rid, r in hits:
                tag = "" if r["_approved"] else " (proposed)"
                lines.append("%s by %s%s: %s" % (verb, rid, tag, r.get("why") or r.get("op")))
        if not lines:
            lines.append("no rule allows it, and the default is %s" % self.setting("default_effect"))
        return {"visible": ok, "lines": lines, "groups": sorted(self.groups(p))}

    def who_can_see(self, kind, ent):
        row = self.data.get(kind, {}).get(ent, {})
        return {p: self.row_decision(p, kind, ent, row) for p in self.principals() if self.row_decision(p, kind, ent, row)["visible"]}


# ----------------------------------------------------------------- reads
def _mask(v):
    """The last two characters, and only when they are a small part of the value (C86 RT-05: m06 gave away 06)."""
    if v is None:
        return None
    v = str(v)
    return "•••" + v[-2:] if len(v) >= 8 else "•••"


def _read_cap(snap, p):
    return "ai_read" if snap.kind(p) == "agent" else "view"


def _access(snap, p, obj):
    if p in snap.inactive:
        return {"allowed": False, "by": ["inactive account"]}
    return snap.can(p, _read_cap(snap, p), obj)


def _export_users(snap, kind, left_out=None):
    """The principals an export carries: the read capability and at least one column the BI tool can show. Neither
    tool can mask, so a masked column is hidden there like an aggregate-only one. Someone with nothing shown gets no
    row-level entitlement: Tableau pairs and a Power BI role would hand them the row keys and small counts that
    aggregate() suppresses (C86-R3, antigravity 12-31; mask-only R3-B1, antigravity's 9687ba51 review). Each one left
    out that way goes into `left_out`, for the receipt."""
    objects = [r["object"] for r in read_csv("export-objects.csv") if r["kind"] == kind]
    if len(objects) != 1:
        raise k.Refusal(["expected one export object for %s" % kind])
    attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
    out = []
    for p in snap.principals():
        if not _access(snap, p, objects[0])["allowed"]:
            continue
        if _erased((snap.approved_ents.get(p) or {}).get("login") or ""):
            continue   # forgotten: the placeholder signs nobody in (R4-B1)
        if any(snap.column(p, kind, a)["treatment"] == "show" for a in attrs):   # BI export: mask can't be kept
            out.append(p)
        elif left_out is not None:
            left_out.append({"principal": p, "login": (snap.approved_ents.get(p) or {}).get("login"),
                             "why": "no column the BI tool can show (it can't mask): never row by row"})
    clash = login_clashes(snap)
    if clash:
        raise k.Refusal(clash + ["the BI tool knows a person only by login: export refused"])
    return out


ERASED_LOGIN = "[erased]"   # what accounts.erase() leaves in place of a forgotten person's login (accounts.ERASED)


def _login_key(login):
    login = _fold_unicode(login)
    return str(login).strip().casefold()


def _erased(login):
    return _login_key(login) == _login_key(ERASED_LOGIN)


def login_clashes(snap):
    """Logins two principals share, case and edge spaces aside. Tableau and Power BI know a person only by login, so
    a shared one hands the union of both principals' rows (and, in Power BI, two roles, whose OLS unions to show) to
    whoever signs in with it. Every principal counts, not only the exported ones: one left out still makes the login
    ambiguous (C86-R4, antigravity 12-31). An erased login names nobody, so two forgotten people don't clash and
    don't stop every export (R4-B1, antigravity's 163b8fa6 recheck)."""
    by = {}
    for p in snap.principals():
        login = (snap.approved_ents.get(p) or {}).get("login")
        if login and not _erased(login):
            by.setdefault(_login_key(login), set()).add(p)
    return ["login %r is shared by %s" % (key, ", ".join(sorted(ps))) for key, ps in sorted(by.items()) if len(ps) > 1]


def _overlap(a_from, a_to, b_from, b_to):
    """Whether two validity spans share a day (blank = open; valid_to is the last day)."""
    return (a_from or "") <= (b_to or "9999-12-31") and (b_from or "") <= (a_to or "9999-12-31")


def approve_login_clashes(conn, entity):
    """What approving `entity` would make clash: every login row the approval makes true (each proposed one, whatever
    its dates, and each approved one it doesn't replace) against every approved login another principal holds over a span that shares
    a day with it, not only on the day of approving (R4-B2, R4-B2-future). Its own old login gives way to the new one,
    and clashes between others don't block it. No one may take the erased placeholder as a login (R4-B1)."""
    q = "SELECT value, valid_from, valid_to FROM current WHERE entity=? AND attr='rights.login' AND approval=?"
    proposed = conn.execute(q, (entity, "proposed")).fetchall()
    # an approval replaces only the approved row with the same valid_from (the store key): the others stay true and
    # count too (R4-B2-surviving, antigravity-beast's 0b867f10 recheck)
    kept = {vf for _, vf, _ in proposed}
    mine = proposed + [row for row in conn.execute(q, (entity, "approved")).fetchall() if row[1] not in kept]
    others = conn.execute("SELECT entity, value, valid_from, valid_to FROM current WHERE attr='rights.login' "
                          "AND approval='approved' AND entity<>?", (entity,)).fetchall()
    out = []
    for login, vf, vt in mine:
        if not login:
            continue
        if _erased(login):
            out.append("%r is the erased placeholder, not a login" % login)
            continue
        hit = sorted({e for e, v, f, t in others if v and _login_key(v) == _login_key(login) and _overlap(vf, vt, f, t)})
        if hit:
            out.append("login %r is shared by %s" % (_login_key(login), ", ".join(sorted(hit + [entity]))))
    return out


def read(conn, p, kind, obj, at, on=None, on_behalf_of=None, record=True):
    """Rows of `kind` as principal p sees them. An agent acting for a person gets the intersection of both: the rows
    both may see, each column at the stricter treatment of the two."""
    on = k._read_time(conn, at)[:10] if on is None else on
    snap = Rights(conn, known_at=at, on=on)
    who = [p] + ([on_behalf_of] if on_behalf_of else [])
    steps, out = [], {"rows": [], "columns": {}, "refused": None}
    for w in who:
        c = _access(snap, w, obj)
        steps.append(("capability", "grant rows", "", "%s %s on %s" % (w, _read_cap(snap, w), obj),
                      "pass" if c["allowed"] else "refused", ",".join(c["by"])))
        if not c["allowed"]:
            out["refused"] = "%s may not %s %s" % (w, _read_cap(snap, w), obj)
    if out["refused"] is None:
        attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
        for a in attrs:
            ts = [snap.column(w, kind, a) for w in who]
            out["columns"][a] = max(ts, key=lambda t: RESTRICT[t["treatment"]])
        if not any(t["treatment"] in ("show", "mask") for t in out["columns"].values()):
            out["refused"] = "every column is aggregate-only or hidden for %s: use aggregate()" % " and ".join(who)
            steps.append(("column rules", "col rows", "", "some column readable", "refused", out["refused"]))
    if out["refused"] is None:
        decisions = [snap.visible(w, kind) for w in who]
        for ent, row in sorted(snap.data.get(kind, {}).items()):
            if all(d[ent]["visible"] for d in decisions):
                shown = {"entity": ent}
                for a, t in out["columns"].items():
                    if t["treatment"] == "show":
                        shown[a] = row.get(a)
                    elif t["treatment"] == "mask":
                        shown[a] = _mask(row.get(a))
                out["rows"].append(shown)
        steps.append(("row rules", "rule rows", "", "visible to every principal in %s" % who, "pass", "%d rows" % len(out["rows"])))
        steps.append(("column rules", "col rows", "", "stricter treatment wins", "pass",
                      ";".join("%s=%s" % (a, t["treatment"]) for a, t in out["columns"].items())))
    if record:
        run = "rights-read:%s:%s:%s" % (p, kind, hashlib.sha256(json.dumps([who, obj, at, on]).encode()).hexdigest()[:10])
        k._receipts(conn, run, steps)
        conn.commit()
        out["receipt"] = run
    return out


def _amount(v):
    """A measure value as a number, or None when there isn't one to add (missing, blank, not a number, not finite)."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and x not in (float("inf"), float("-inf")) else None


def _agg_cell(rows, total, unread):
    """A cell or total: a sum only when every row in it had a readable measure; otherwise the sum is held, not guessed."""
    if unread:
        return {"rows": rows, "sum": None, "unread": unread}
    return {"rows": rows, "sum": round(total, 2)}


def aggregate(conn, p, kind, measure, by, obj, at, on=None, record=True):
    """Sum of `measure` and row count by `by`, over the rows p may see. Columns p may only aggregate are allowed here;
    hidden ones are refused. Cells under min_cell are suppressed; if exactly one cell would be suppressed, the next
    smallest goes too, so the total can't give it away (complementary suppression). If the suppressed cells together
    still hold fewer than min_cell rows, the total is suppressed as well. A row whose measure can't be read (missing,
    held at the gate, not a number) is counted in `unread`, and its cell's sum is None rather than a guess."""
    on = k._read_time(conn, at)[:10] if on is None else on
    snap = Rights(conn, known_at=at, on=on)
    c = _access(snap, p, obj)
    if not c["allowed"]:
        return {"refused": "%s may not %s %s" % (p, _read_cap(snap, p), obj)}
    for a in (measure, by):
        col_res = snap.column(p, kind, a)
        t = col_res["treatment"]
        if t in ("hide", "mask"):
            return {"refused": "%s is %s for %s" % (a, "hidden" if t == "hide" else "masked", p)}
        if col_res.get("named") in ("hide", "mask") or col_res.get("masked"):
            why = col_res.get("named") if col_res.get("named") in ("hide", "mask") else "mask"
            return {"refused": "%s is %s for %s (cannot aggregate)" % (a, "hidden" if why == "hide" else "masked", p)}
    tb = snap.column(p, kind, by)
    by_shown = tb["treatment"] == "show"
    vis = snap.visible(p, kind)
    cells = {}
    for ent, row in snap.data.get(kind, {}).items():
        if vis[ent]["visible"]:
            g = cells.setdefault(row.get(by), {"rows": 0, "sum": 0.0, "unread": 0})
            g["rows"] += 1
            amt = _amount(row.get(measure))
            if amt is None:   # missing, held at the gate (a HOLD-CONFLICT never reaches believed) or not a number:
                g["unread"] += 1   # counted, never summed as 0 (C93 K04)
            else:
                g["sum"] += amt
    n = _min_cell(snap)
    def group_key(g):
        return (g is not None, g)
    small = sorted((g for g, v in cells.items() if v["rows"] < n), key=group_key)
    if len(small) == 1 and len(cells) > 1:
        rest = sorted(((v["rows"], g) for g, v in cells.items() if g not in small),
                      key=lambda pair: (pair[0], group_key(pair[1])))
        small.append(rest[0][1])
    out = {"cells": {}, "suppressed": sorted(small, key=group_key), "min_cell": n,
           "total": _agg_cell(sum(v["rows"] for v in cells.values()), sum(v["sum"] for v in cells.values()),
                              sum(v["unread"] for v in cells.values()))}
    if small and (len(small) == len(cells) or sum(cells[g]["rows"] for g in small) < n):
        out["total"] = None   # the total minus the cells shown would give back fewer than min_cell rows (C93 K10)
    for g, v in sorted(cells.items(), key=lambda item: group_key(item[0])):
        out["cells"][g] = None if g in small else _agg_cell(v["rows"], v["sum"], v["unread"])
    if not by_shown and small:
        # p may not read `by` row by row, so a suppressed cell's key would be the very value it hides (one member, one
        # exact amount): suppressed cells keep their place but not their name (C86 RT-01, antigravity 12-29)
        # a placeholder never takes a shown group's key (or an earlier placeholder's): PR 122 review F3
        taken, names, i = {g for g in cells if g not in small}, {}, 0
        for g in out["suppressed"]:
            i += 1
            while "(suppressed %d)" % i in taken:
                i += 1
            names[g] = "(suppressed %d)" % i
            taken.add(names[g])
        # shown groups in their order, then the placeholders: a placeholder sitting between East and West would say
        # where its hidden key sorts (PR 122 review P2-1)
        out["cells"] = dict([(g, v) for g, v in out["cells"].items() if g not in names]
                            + [(names[g], out["cells"][g]) for g in out["suppressed"]])
        out["suppressed"] = [names[g] for g in out["suppressed"]]
        small = out["suppressed"]
    if record:
        run = "rights-agg:%s:%s:%s" % (p, kind, hashlib.sha256(json.dumps([measure, by, obj, at, on]).encode()).hexdigest()[:10])
        unread = sum(v["unread"] for v in cells.values())
        k._receipts(conn, run, [("aggregate", "rule rows, col rows", "", "min cell %d, complementary" % n,
                                 "held" if unread else "pass",
                                 "suppressed %s%s" % (",".join(map(str, small)),
                                                     "; %d rows with no readable %s" % (unread, measure) if unread else "")),
                                ])
        conn.commit()
        out["receipt"] = run
    return out


def view_as(conn, asker, p, q, kind, at, on=None):
    """What q sees that p doesn't, and the other way round, with the real identity of each (no stand-in). Only
    someone who may audit or set rights can ask, and each ask leaves a receipt (C86 RT-05)."""
    today = k._read_time(conn, at)[:10]
    on = today if on is None else on
    snap = Rights(conn, known_at=at, on=on)
    # The asker asks today: a grant that ended or hasn't started fails today, whatever day `on` names (C86-A1). Read
    # only, so today alone: an auditor hired since may look back, one leaving soon may look ahead (A1-R1, antigravity)
    now = snap if on == today else Rights(conn, known_at=at, on=today)
    if not any(now.can(asker, cap, "rights")["allowed"] for cap in ("audit_rights", "set_rights")):
        raise k.Refusal(["%s holds neither audit_rights nor set_rights on rights" % asker])
    a = {e for e, d in snap.visible(p, kind).items() if d["visible"]}
    b = {e for e, d in snap.visible(q, kind).items() if d["visible"]}
    run = "rights-view-as:%s:%s" % (asker, hashlib.sha256(json.dumps([p, q, kind, at, on]).encode()).hexdigest()[:10])
    k._receipts(conn, run, [("view as", "rule rows", "", "%s compared %s with %s" % (asker, p, q), "pass",
                             "%d only %s, %d only %s" % (len(a - b), p, len(b - a), q))])
    conn.commit()
    return {"only_" + p: sorted(a - b), "only_" + q: sorted(b - a), "both": len(a & b), "receipt": run}


# ----------------------------------------------------------------- out to the BI tools
def native_entitlements(snap, kind, principals=None):
    """The rules as an entitlement table a BI tool can filter by: (login, key, value, effect) per user or agent.
    Key '*' means every row. Groups, nesting, the management tree and `unless` are flattened here, so the tool's side
    is one simple test. Rules that can't flatten (held) give the principal no rows at all (fail closed)."""
    out, closed = [], set()
    for p in snap.principals() if principals is None else principals:
        login = (snap.approved_ents.get(p) or {}).get("login")
        if not login:
            continue
        for rid, r in snap._rule_items:
            eff = r.get("effect")
            if r.get("applies_to") != kind or eff not in ("allow", "deny") or not snap._counts(r, eff) or not snap.applies(r.get("principal"), p, eff):
                continue
            if eff == "deny" and r.get("unless") and snap.applies(r["unless"], p, "allow"):
                continue
            op, attr = r.get("op"), r.get("attr")
            if _incomplete(r):
                if eff == "allow":
                    continue   # grants nothing; a deny falls to the closing branch below
                op = "held"
            if op == "all":
                vals = [("*", "*")]
            elif op == "eq":
                vals = [(attr, r.get("arg"))]
            elif op == "entitled":
                vals = [(attr, v) for v in sorted(snap.entitled(p, r.get("arg")))]
            elif op == "self":
                vals = [(attr, p)] + ([(attr, login)] if login and not _erased(login) else [])
            elif op == "under":
                vals = [(attr, x) for x in sorted(snap.under(p))]
            else:
                closed.add(login)
                vals = [("*", "*")] if eff == "deny" or snap.setting("untranslated_rule") == "deny_all" else []
                eff = "deny"
            out += [{"login": login, "key": a, "value": v, "effect": eff, "rule": rid} for a, v in vals]
    return out, sorted(closed)


def simulate_native(table, login, row):
    """What the exported filter does, written independently of Rights: the twin we test the export against."""
    mine = [t for t in table if t["login"] == login]
    hit = lambda t: t["key"] == "*" or row.get(t["key"]) == t["value"]  # noqa: E731
    return any(hit(t) for t in mine if t["effect"] == "allow") and not any(hit(t) for t in mine if t["effect"] == "deny")


def _dax_str(s):
    return '"%s"' % str(s).replace('"', '""')


def write_powerbi(conn, kind, table_name, out_dir, at, columns=None, on=None):
    """A Power BI role per column profile (OLS can't vary per user inside one role), all sharing one dynamic RLS
    filter over the Entitlements table. Masks and aggregate-only columns have no native form: they go over as hidden
    (stricter), and the receipt says so."""
    on = k._read_time(conn, at)[:10] if on is None else on
    snap = Rights(conn, known_at=at, on=on)
    # The filter below is "some allow and no deny, else nothing": settings that mean anything else can't go over, so
    # the export is refused rather than made to disagree with Rights (C86 RT-04).
    odd = [n for n, safe in (("default_effect", ("deny", None)), ("deny_wins", ("yes", None))) if snap.setting(n) not in safe]
    if odd:
        raise k.Refusal(["the Power BI filter can't express %s; export refused" % ", ".join(
            "setting:%s=%s" % (n, snap.setting(n)) for n in odd)])
    left_out = []
    users = _export_users(snap, kind, left_out)
    table, closed = native_entitlements(snap, kind, users)
    os.makedirs(os.path.join(out_dir, "roles"), exist_ok=True)
    keys = sorted({t["key"] for t in table if t["key"] != "*"})
    columns = columns or {a: a.split(".", 1)[1] for a in keys}
    attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
    bad = [n for n in [table_name] + [columns.get(a, a.split(".", 1)[-1]) for a in set(keys) | set(attrs)]
           if not PBI_NAME_RE.fullmatch(str(n))]
    if bad:   # names go into DAX and TMDL as they are: anything but a plain name could rewrite the filter (C86 RT-04)
        raise k.Refusal(["%r isn't a plain table or column name (letters, digits, underscore)" % b for b in sorted(map(str, bad))])
    test = " || ".join(['Entitlements[Key] = "*"'] + ['(Entitlements[Key] = %s && Entitlements[Value] = %s[%s])'
                                                      % (_dax_str(a), table_name, columns.get(a, a.split(".", 1)[-1])) for a in keys])
    dax = ("VAR u = USERPRINCIPALNAME()\n\t\t\tVAR mine = FILTER(Entitlements, Entitlements[Login] = u)\n\t\t\tRETURN\n"
           "\t\t\t\tNOT ISEMPTY(FILTER(mine, Entitlements[Effect] = \"allow\" && (%s)))\n"
           "\t\t\t\t&& ISEMPTY(FILTER(mine, Entitlements[Effect] = \"deny\" && (%s)))") % (test, test)
    profiles, receipt = {}, {"native": [], "stricter": [], "closed": closed, "roles": {}, "not_exported": left_out}
    for p in users:
        login = (snap.approved_ents.get(p) or {}).get("login")
        if not login:
            continue
        prof = tuple((a, snap.column(p, kind, a)["treatment"]) for a in attrs)
        profiles.setdefault(prof, []).append(login)
    for i, (prof, logins) in enumerate(sorted(profiles.items(), key=lambda x: x[1])):
        name = "DERPYBase rights %d" % (i + 1)
        hidden = [a for a, t in prof if t != "show"]
        lines = ["role '%s'" % name, "\tmodelPermission: read", "", "\ttablePermission %s =" % table_name, "\t\t\t" + dax]
        for a in hidden:
            lines += ["", "\t\tcolumnPermission %s" % columns.get(a, a.split(".", 1)[-1]), "\t\t\tmetadataPermission: none"]
        lines += ["", "\ttablePermission Entitlements = Entitlements[Login] = USERPRINCIPALNAME()", ""]
        with open(os.path.join(out_dir, "roles", name + ".tmdl"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        receipt["roles"][name] = {"members": logins, "hidden": hidden}
        for a, t in prof:
            (receipt["native"] if t in ("show", "hide") else receipt["stricter"]).append(
                {"role": name, "column": a, "ours": t, "power_bi": "visible" if t == "show" else "hidden (OLS)"})
    _write_table(out_dir, table)
    with open(os.path.join(out_dir, "receipt-powerbi.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1, sort_keys=True)
    return receipt


def write_tableau(conn, kind, key_attr, out_dir, at, on=None):
    """Tableau's textbook entitlement pattern, exact: one row per (login, row key) a user may see, related to the
    data on the key, with a data source filter USERNAME() = [Login]. Exact pairs carry deny rules and the management
    tree, which a single calculated field can't. Columns other than show are listed for hiding (Tableau has no column
    security), so the receipt names each one."""
    on = k._read_time(conn, at)[:10] if on is None else on
    snap = Rights(conn, known_at=at, on=on)
    left_out = []
    users = _export_users(snap, kind, left_out)
    attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
    if _inv("tableau_export", "require_show_key_attr") == "yes" and key_attr in attrs:
        blocked = [p for p in users if snap.column(p, kind, key_attr)["treatment"] != "show"]
        if blocked:
            raise k.Refusal(["Tableau key_attr %r is not shown to %s; export refused"
                             % (key_attr, ", ".join(sorted(blocked)))])
    if _inv("tableau_export", "require_unique_key") == "yes":
        key_vals = [row.get(key_attr) or ent for ent, row in sorted(snap.data.get(kind, {}).items())]
        if len(key_vals) != len(set(key_vals)):
            raise k.Refusal(["Tableau key_attr %r is not unique across %s rows; export refused" % (key_attr, kind)])
    os.makedirs(out_dir, exist_ok=True)
    pairs = []
    for p in users:
        login = (snap.approved_ents.get(p) or {}).get("login")
        if login:
            for ent, d in snap.visible(p, kind).items():
                if d["visible"]:
                    row = snap.data[kind][ent]
                    pairs.append((login, row.get(key_attr) or ent))
    with open(os.path.join(out_dir, "Entitlements (exact).csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Login", "Key"])
        w.writerows(sorted(pairs))
    calc = "// Data source filter (or data policy condition on a virtual connection)\nUSERNAME() = [Login]\n"
    with open(os.path.join(out_dir, "data-source-filter.calc"), "w", encoding="utf-8") as f:
        f.write(calc)
    receipt = {"pairs": len(pairs), "filter": calc.strip().splitlines()[-1], "columns": {}, "not_exported": left_out}
    for p in users:
        login = (snap.approved_ents.get(p) or {}).get("login")
        if login:
            receipt["columns"][login] = {a: snap.column(p, kind, a)["treatment"] for a in attrs
                                         if snap.column(p, kind, a)["treatment"] != "show"}
    with open(os.path.join(out_dir, "receipt-tableau.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1, sort_keys=True)
    return receipt


def _model_tmdl(pbi_dir, claim_cols):
    """A minimal TMDL model around the roles (Claims + Entitlements read from the kit's CSVs), so Microsoft's TOM can
    load and validate the roles, and Desktop can open it in TMDL view."""
    d = os.path.join(pbi_dir, "definition")
    os.makedirs(os.path.join(d, "tables"), exist_ok=True)
    with open(os.path.join(d, "database.tmdl"), "w", encoding="utf-8") as f:
        f.write("database 'DERPYBase rights kit'\n\tcompatibilityLevel: 1601\n")
    with open(os.path.join(d, "model.tmdl"), "w", encoding="utf-8") as f:
        f.write("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n")
    with open(os.path.join(d, "expressions.tmdl"), "w", encoding="utf-8") as f:
        f.write(
            'expression KitFolder = "C:\\DERPYBase\\rights-kit" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')

    def table(name, cols, csv_name, numeric=()):
        lines = ["table %s" % name, ""]
        for c in cols:
            lines += ["\tcolumn %s" % c, "\t\tdataType: %s" % ("double" if c in numeric else "string"),
                      "\t\tsummarizeBy: %s" % ("sum" if c in numeric else "none"), "\t\tsourceColumn: %s" % c, ""]
        typed = ", ".join('{"%s", %s}' % (c, "type number" if c in numeric else "type text") for c in cols)
        lines += ["\tpartition %s = m" % name, "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
                  '\t\t\t\t    Source = Csv.Document(File.Contents(KitFolder & "\\%s"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),' % csv_name,
                  "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                  "\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {%s})" % typed, "\t\t\t\tin", "\t\t\t\t    Typed", ""]
        with open(os.path.join(d, "tables", name + ".tmdl"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    table("Claims", claim_cols, "Claims.csv", numeric=("amount",))
    table("Entitlements", ["Login", "Key", "Value", "Effect", "Rule"], "power-bi\\Entitlements.csv")
    if os.path.isdir(os.path.join(pbi_dir, "roles")):
        shutil.rmtree(os.path.join(d, "roles"), ignore_errors=True)
        shutil.copytree(os.path.join(pbi_dir, "roles"), os.path.join(d, "roles"))


def _write_table(out_dir, table):
    with open(os.path.join(out_dir, "Entitlements.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Login", "Key", "Value", "Effect", "Rule"])
        w.writeheader()
        for t in table:
            w.writerow({"Login": t["login"], "Key": t["key"], "Value": t["value"], "Effect": t["effect"], "Rule": t["rule"]})


# ----------------------------------------------------------------- in from Power BI
PBI_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ROLE_RE = re.compile(r"^role\s+'?([^'\n]+?)'?\s*$", re.M)
TP_HEAD_RE = re.compile(r"tablePermission\s+'?([^'=]+?)'?\s*(?:=\s*(.*?))?\s*$")
PROP_RE = re.compile(r"[A-Za-z]\w*\s*:\s*\S.*")
EQ_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*=\s*\"([^\"]*)\"$")
IN_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*IN\s*\{([^{}]+)\}$")
UPN_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*=\s*(?:USERPRINCIPALNAME|USERNAME)\(\)$")
IN_ITEM_RE = re.compile(r'\s*(?:"((?:[^"]|"")*)"|(-?\d+(?:\.\d+)?))\s*(,|\Z)')


def _in_values(body):
    """The values of a DAX IN list, exactly: a quoted literal keeps its commas and turns "" into ", a bare number stays
    as written. Anything else gives None, so the whole filter is held rather than guessed (PR 122 review F2)."""
    vals, pos, sep = [], 0, ","
    while sep == ",":
        m = IN_ITEM_RE.match(body, pos)
        if not m:
            return None   # an empty item, a trailing comma, a measure or a column: not a plain literal
        vals.append(m.group(1).replace('""', '"') if m.group(1) is not None else m.group(2))
        pos, sep = m.end(), m.group(3)
    return vals


def _even_indent(body):
    """Every line indented with tabs only, or every line with spaces only in whole levels of the role's smallest space
    indent. Never both in one role: a tab head and a four-space continuation both read as depth 1, so the filter's
    second clause was dropped and the first went over as an allow (PR 122 head recheck, claude on derpy 12-29)."""
    # lstrip() with no argument, so a no-break space lead fails the all() below (PR122-F3-01; strays also catch it)
    leads = [line[:len(line) - len(line.lstrip())] for line in body.split("\n") if line.strip()]
    spaces = [len(w) for w in leads if w and set(w) == {" "}]
    if spaces and any(w and set(w) != {" "} for w in leads):
        return False
    unit = min(spaces, default=1)
    return all(not w or set(w) == {"\t"} or (set(w) == {" "} and len(w) % unit == 0) for w in leads)


def _none_prop(text):
    """metadataPermission: none, whatever whitespace sits around the colon (a tab too: PR 122 review F06)."""
    return re.sub(r"\s+", "", text).lower() == "metadatapermission:none"


def _tmdl_known_top(text, depth):
    """A line a role may hold at depth 1 that isn't a tablePermission: a property, a member or an annotation.
    Anything else at depth 0 or 1 (a filter continuation on the head's own depth) is a stray."""
    return depth == 1 and (PROP_RE.fullmatch(text) is not None or text.split()[0] in ("member", "annotation"))


def _tmdl_member_line(text):
    """A line a member may hold: a property (memberType: group, identityProvider: AzureAD) or an annotation."""
    return PROP_RE.fullmatch(text) is not None or text.split()[0] == "annotation"


def _tmdl_tables(body, strays=None):
    """The tablePermission blocks of one role, read by indentation: (table, filter expression or None, table-level
    metadataPermission none?, [columns with metadataPermission none]). A filter that goes on over more lines is joined,
    never cut at the first line, and a property can sit between columnPermission and its metadataPermission (C86 RT-03).
    A line at depth 0 or 1 that is none of those goes into strays, so the caller holds the role instead of dropping it
    (PR122-F3-01: '&& [VIP] <> "yes"' on the head's own depth was dropped and the filter went over as East alone)."""
    out, cur, col = [], None, None
    lines = [line for line in body.split("\n") if line.strip()]
    # TMDL is written with tabs, but a file saved through an editor may use spaces: one level is then the smallest
    # space indent in the role (PR 122 review F06: four spaces read as depth 0 and every block was dropped).
    lead = lambda line: line[:len(line) - len(line.lstrip(" \t"))]  # noqa: E731
    unit = min((len(lead(line)) for line in lines if lead(line) and set(lead(line)) == {" "}), default=1)
    owner = None   # what a depth-2 line outside a tablePermission belongs to: only a member's own lines are expected
    for line in lines:
        ws = lead(line)
        depth = ws.count("\t") + ws.count(" ") // unit
        text = line.strip()
        if text.startswith("//"):
            continue   # a comment closes nothing: one between a head and its continuation dropped the continuation
        if depth <= 1:
            cur = col = owner = None
            m = TP_HEAD_RE.match(text) if depth == 1 else None
            if m:
                cur = {"table": m.group(1), "expr": [m.group(2)] if m.group(2) else [], "none": False, "cols": []}
                out.append(cur)
            elif _tmdl_known_top(text, depth):
                owner = text.split()[0]
            elif strays is not None:
                strays.append(text)
            continue
        if cur is None:
            # an annotation is one line; a member's own lines are properties (memberType:) or annotations. Anything
            # else, e.g. a continuation after an annotation or a member closed the tablePermission, is a stray
            # (NOTE-MEMBER-CHILD, antigravity on ed3400c: '&& [VIP]' under a member was skipped as the member's)
            if strays is not None and not (owner == "member" and _tmdl_member_line(text)):
                strays.append(text)
            continue
        if depth == 2 and text.startswith("columnPermission"):
            col = text[len("columnPermission"):].strip().strip("'")
            continue
        if col is not None and depth >= 3:
            if PROP_RE.fullmatch(text):
                if _none_prop(text):
                    cur["cols"].append(col)
            elif text.split()[0] != "annotation" and strays is not None:
                # C112 F04: a stray filter clause (e.g. && [VIP] <> "yes") indented under columnPermission must
                # never be silently swallowed while the preceding allow filter imports on its own.
                strays.append(text)
            continue
        col = None
        if depth == 2 and PROP_RE.fullmatch(text):
            if _none_prop(text):
                cur["none"] = True
            continue
        cur["expr"].append(text)   # a continuation of the filter
    return [(t["table"], " ".join(t["expr"]) or None, t["none"], t["cols"]) for t in out]


def import_powerbi_roles(tmdl_text, kind, attr_for, slug=None):
    """Power BI roles (TMDL) to proposed rights rows: each role a group, static filters eq rules, IN lists one rule per
    value, [col] = USERPRINCIPALNAME() a self rule, columnPermission none a hide. Anything else (a filter over several
    clauses, a whole table set to none) is kept verbatim as a held rule, which denies until a person translates it
    (fail closed), and the import says which."""
    rows, report = [], {"translated": [], "held": []}
    add = lambda e, a, v: rows.append({"entity": e, "attr": a, "value": v})  # noqa: E731
    # a file saved on Windows may start with a UTF-8 BOM, which hid the first role from ROLE_RE (NOTE-WIN-BOM)
    blocks, slugs, seen_roles = ROLE_RE.split(tmdl_text.removeprefix("\ufeff")), {}, {}
    role_counts = {}
    for idx in range(1, len(blocks), 2):
        rk = blocks[idx].strip().casefold()
        role_counts[rk] = role_counts.get(rk, 0) + 1
    hold_all_dups = _inv("tmdl_import", "duplicate_role_policy") == "hold_all_occurrences"
    for i in range(1, len(blocks), 2):
        role, body = blocks[i].strip(), blocks[i + 1]
        rk = role.casefold()
        seen_roles[rk] = seen_roles.get(rk, 0) + 1
        dup_role = (role_counts[rk] > 1) if hold_all_dups else (seen_roles[rk] > 1)
        g = "grp:pbi-" + re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")
        if slugs.setdefault(g, role) != role:   # East/West and East-West are two roles, never one group (P2-2)
            g += "-" + hashlib.sha256(role.encode()).hexdigest()[:6]
            slugs[g] = role
        if seen_roles[rk] > 1:
            g = "%s-dup%d" % (g, seen_roles[rk])
        add(g, "rights.kind", "group")
        add(g, "rights.label", "Power BI role " + role)
        n = 0
        strays = []
        tables = _tmdl_tables(body, strays)
        # Every tablePermission line must land in a block; if the layout hid one, the whole role is held, never read
        # as granting less or hiding less than it says (PR 122 review F06: fail closed, not 0 translated and 0 held).
        heads = sum(1 for line in body.split("\n") if line.strip().startswith("tablePermission"))
        nones = sum(1 for line in body.split("\n") if _none_prop(line.strip()))
        placed = sum(1 for t in tables if t[2]) + sum(len(t[3]) for t in tables)
        # C112 F04: modelPermission: none (or any non-read modelPermission) must never import as an allow; multiple
        # tablePermission filters in Power BI are AND-ed, whereas separate Rights allow rules are OR-ed; duplicate
        # role blocks in one TMDL are ambiguous. All three fail closed as held rules.
        bad_mp = [m.group(1).strip() for line in body.split("\n")
                  for m in [re.match(r"^modelpermission\s*:\s*(.+)$", line.strip(), re.I)]
                  if m and m.group(1).strip().lower() != "read"]
        filter_tables = sum(1 for t in tables if t[1] is not None)
        if dup_role:
            tables = [(None, "duplicate role name %r in TMDL" % role, None, [])]
        elif bad_mp:
            tables = [(None, "unsupported modelPermission: %s" % ", ".join(bad_mp), None, [])]
        elif heads != len(tables) or nones != placed or strays or not _even_indent(body):
            # every tablePermission and every metadataPermission none must land where it belongs, on an indent that
            # is all tabs or whole levels of spaces; otherwise the whole role is held (fold recheck F2-01: an uneven
            # indent dropped a column hide and a table's none while its filter still went over as an allow)
            tables = [(None, "role body not read (%d tablePermission lines, %d placed; %d none, %d placed)"
                       % (heads, len(tables), nones, placed), None, [])]
        elif filter_tables > 1:
            combined = " && ".join("%s: %s" % (t[0], t[1]) for t in tables if t[1] is not None)
            all_cols = [c for t in tables for c in t[3]]
            tables = [(None, "multiple tablePermission filters (Power BI AND cannot flatten to OR): " + combined, None, all_cols)]
        for table, expr, none, cols in tables:
            specs = []
            if none is None:   # the role's layout wasn't read
                specs = [("held", "*", expr or "")]
            elif none:
                specs = [("held", "*", "metadataPermission: none" + (" with filter " + expr if expr else ""))]
            elif expr:
                m_eq, m_in, m_upn = EQ_RE.match(expr), IN_RE.match(expr), UPN_RE.match(expr)
                if m_eq:
                    specs = [("eq", attr_for(table, m_eq.group(1)), m_eq.group(2))]
                elif m_in and _in_values(m_in.group(2)) is not None:
                    specs = [("eq", attr_for(table, m_in.group(1)), v) for v in _in_values(m_in.group(2))]
                elif m_upn:
                    specs = [("self", attr_for(table, m_upn.group(1)), "")]
                else:
                    specs = [("held", "*", expr)]
            for op, attr, arg in specs:
                n += 1
                rid = "rule:%s-%d" % (g[4:], n)
                for a, v in [("principal", g), ("applies_to", kind), ("effect", "allow"), ("attr", attr), ("op", op),
                             ("arg", arg), ("why", "imported from Power BI role %s, table %s" % (role, table))]:
                    add(rid, "rights." + a, v)
                report["held" if op == "held" else "translated"].append(
                    {"role": role, "table": table, "op": op, "expr": arg if op == "held" else expr})
            for col in cols:
                n += 1
                cid = "col:%s-%d" % (g[4:], n)
                for a, v in [("principal", g), ("applies_to", kind), ("attr", attr_for(None, col)), ("treatment", "hide")]:
                    add(cid, "rights." + a, v)
                report["translated"].append({"role": role, "column": col, "op": "hide"})
    return rows, report


def demo(conn=None, at="2026-12-12T06:00Z"):
    """The demo world: claims, then the rights rows proposed by Pat (privacy office) and approved by Sam."""
    conn = conn or k.connect()
    install(conn, "2026-12-01T09:00Z", owner="user:will")
    load_data(conn, "demo-claims", read_csv("demo-claims.csv"), "2026-12-01T09:05Z")
    propose_and_approve(conn, "demo-rights", read_csv("demo-rights.csv"), "2026-12-01T09:10Z", "user:pat", "user:sam",
                        "2026-12-01T09:20Z")
    return conn


def kit(out_dir, conn=None, at="2026-12-12T06:00Z", on="2026-12-12"):
    """A check kit for real Desktop runs: the demo claims as one wide table, both exports, and what each login must
    see. Nothing in it is real: invented people, invented claims."""
    conn = conn or demo()
    snap = Rights(conn, known_at=at, on=on)
    _export_users(snap, "claim")   # a login clash refuses before any file is written, Claims.csv too (R4-N1)
    os.makedirs(out_dir, exist_ok=True)
    attrs = sorted({a for row in snap.data["claim"].values() for a in row if not a.startswith("_")})
    with open(os.path.join(out_dir, "Claims.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id"] + [a.split(".", 1)[1] for a in attrs])
        for ent, row in sorted(snap.data["claim"].items()):
            w.writerow([ent] + [row.get(a, "") for a in attrs])
    write_powerbi(conn, "claim", "Claims", os.path.join(out_dir, "power-bi"), at, on=on)
    write_tableau(conn, "claim", "id", os.path.join(out_dir, "tableau"), at, on=on)
    _model_tmdl(os.path.join(out_dir, "power-bi"), ["id"] + [a.split(".", 1)[1] for a in attrs])
    with open(os.path.join(out_dir, "expected.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["login", "rows", "amount_total", "hidden_or_stricter_columns"])
        for p in _export_users(snap, "claim"):
            login = (snap.approved_ents.get(p) or {}).get("login")
            vis = [e for e, d in snap.visible(p, "claim").items() if d["visible"]]
            hid = [a.split(".", 1)[1] for a in attrs if snap.column(p, "claim", a)["treatment"] != "show"]
            w.writerow([login, len(vis), "%.2f" % sum(float(snap.data["claim"][e]["claim.amount"]) for e in vis), " ".join(hid)])
    lines = ["# Rights kit: Desktop checks", "", "Invented people and claims. Generated by `python modules/rights/rights.py kit DIR` "
             "from rows/desktop-checks.csv; change the rows, not this file.", "",
             "| id | tool | step | expect |", "|---|---|---|---|"]
    for c in read_csv("desktop-checks.csv"):
        lines.append("| %s | %s | %s | %s |" % (c["id"], c["tool"], c["step"], c["expect"]))
    lines += ["", "Report each id as pass, fail (with what you saw) or skipped (why)."]
    with open(os.path.join(out_dir, "CHECKS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out_dir


if __name__ == "__main__":
    if sys.argv[1:2] == ["kit"]:
        print(kit(sys.argv[2] if len(sys.argv) > 2 else "rights-kit"))
        sys.exit(0)
    c = demo()
    for p in Rights(c).principals():
        r = read(c, p, "claim", "project:claims", "2026-12-12T06:00Z", on="2026-12-12", record=False)
        print("%-14s %s" % (p, r["refused"] or "%d rows; %s" % (len(r["rows"]), ", ".join(
            "%s=%s" % (a[6:], t["treatment"]) for a, t in r["columns"].items() if t["treatment"] != "show"))))
