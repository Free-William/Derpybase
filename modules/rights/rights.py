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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402

ROWS = os.path.join(HERE, "rows")
STRICT = {"name": "rights-strict-v1", "auto_approve": ()}
SCHEMA_POLICY = {"name": "rights-dictionary-v1", "auto_approve": ("supplied",)}
EVER = "9999-12-31T23:59Z"
RESTRICT = {"show": 0, "mask": 1, "aggregate_only": 2, "hide": 3}
PREFIX = {"user:": "user", "agent:": "agent", "service:": "service", "grp:": "group"}
PRED_OPS = ("eq", "ne", "in", "gt", "ge", "lt", "le", "startswith", "contains")


def read_csv(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


CLS_OPS = {(r["treatment"], r["operation"]): r for r in read_csv("cls-ops.csv")}
RECEIPT_RULES = {r["section"]: r for r in read_csv("receipt-rules.csv")}


def cls_policy(treatment, operation):
    return CLS_OPS.get((treatment, operation), {"decision": "refuse", "reason": "operation not permitted by cls-ops.csv"})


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


def propose(conn, batch, rows, at, by):
    """Rights rows from a person or agent: admitted through the gate, all proposed. `by` is recorded as the source."""
    return _stage_admit(conn, batch, rows, at, by, STRICT)


def load_data(conn, batch, rows, at, source="demo warehouse"):
    return _stage_admit(conn, batch, rows, at, source, k.DEFAULT_POLICY)


def approve(conn, entity, by, decision_id, at):
    """Four-eyes approval of a proposed rights entity: `by` must hold set_rights now and must not have proposed it."""
    snap = Rights(conn, known_at=at)
    proposers = {r[0] for r in conn.execute("SELECT DISTINCT source FROM current WHERE entity=? AND approval='proposed'",
                                            (entity,))}
    problems = []
    if snap.setting("four_eyes") == "yes" and by in proposers:
        problems.append("%s proposed %s and can't also approve it (four eyes)" % (by, entity))
    if not snap.can(by, "set_rights", "rights")["allowed"]:
        problems.append("%s doesn't hold set_rights" % by)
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
        ents = {}
        for (e, a, v, appr, _o, vf, vt, _l) in k.believed(conn, known_at, valid_on=on):
            if appr == "rejected":
                continue
            d = ents.setdefault(e, {"_approved": True})
            d[a[7:] if a.startswith("rights.") else a] = v
            d["_approved"] = d["_approved"] and appr == "approved"
        self.ents, self.settings = ents, {}
        self.settings = {e[8:]: d.get("setting") for e, d in ents.items() if e.startswith("setting:") and self._counts(d, "allow")}
        self.edges = [d for e, d in ents.items() if e.startswith("edge:")]
        self.rules = {e: d for e, d in ents.items() if e.startswith("rule:")}
        self.cols = {e: d for e, d in ents.items() if e.startswith("col:")}
        self.grants = {e: d for e, d in ents.items() if e.startswith("grant:")}
        self.ent_rows = {e: d for e, d in ents.items() if e.startswith("ent:")}
        self.derived = {}
        for e, d in sorted(ents.items()):
            if e.startswith("derived:") and self._counts(d, "deny"):
                srcs = [s.strip() for s in (d.get("sources") or "").split(",") if s.strip()]
                if d.get("applies_to") and d.get("attr") and srcs:
                    self.derived.setdefault((d["applies_to"], d["attr"]), []).extend(srcs)
        self.data = {}
        for e, d in ents.items():
            if ":" in e and e.split(":")[0] not in ("edge", "rule", "col", "grant", "ent", "setting", "term", "user", "grp",
                                                     "agent", "service", "derived"):
                self.data.setdefault(e.split(":")[0], {})[e] = d

    # ------------------------------------------------------------- what counts
    def setting(self, name):
        return self.settings.get(name)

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
        d = self.ents.get(p)
        return (d or {}).get("kind") or next((v for pre, v in PREFIX.items() if p.startswith(pre)), "unknown")

    def principals(self, kinds=("user", "agent", "service")):
        return sorted(e for e, d in self.ents.items() if d.get("kind") in kinds and self._counts(d, "allow"))

    def groups(self, p, effect="allow"):
        """Every group p belongs to, through nested groups. For deny, proposed memberships count too (fail closed)."""
        out, todo = set(), [p]
        while todo:
            x = todo.pop()
            for e in self.edges:
                if e.get("kind") == "member_of" and e.get("from") == x and self._counts(e, effect) and e["to"] not in out:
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
                if e.get("kind") == "reports_to" and e.get("to") == x and self._counts(e, "allow") and e["from"] not in out:
                    out.add(e["from"])
                    todo.append(e["from"])
        return out

    def entitled(self, p, key):
        mine = {p} | self.groups(p, "allow")
        return {d.get("value") for d in self.ent_rows.values()
                if d.get("principal") in mine and d.get("key") == key and self._counts(d, "allow")}

    # ------------------------------------------------------------- rows
    def _match(self, rule, row, p):
        op, attr, arg = rule.get("op"), rule.get("attr"), rule.get("arg")
        val = row.get(attr)
        if op == "all":
            return True
        if op == "eq":
            return val is not None and val == arg
        if op == "entitled":
            return val is not None and val in self.entitled(p, arg)
        if op == "self":
            login = (self.ents.get(p) or {}).get("login")
            return val not in (None, "") and (val == p or (bool(login) and val == login))
        if op == "under":
            return val is not None and val in self.under(p)
        if op == "held":
            return rule.get("effect") == "deny" or self.setting("untranslated_rule") != "deny_all"
        return False

    def row_decision(self, p, kind, ent, row):
        allows, denies, dim_allows = [], [], {}
        for rid, r in sorted(self.rules.items()):
            if r.get("applies_to") != kind:
                continue
            eff = r.get("effect")
            if not self._counts(r, eff) or not self.applies(r.get("principal"), p, eff):
                continue
            if eff == "deny" and r.get("unless") and self.applies(r["unless"], p, "allow"):
                continue
            if r.get("op") == "held" and self.setting("untranslated_rule") == "deny_all":
                denies.append(rid)   # a rule we couldn't translate closes the table for its principals
                continue
            dim = r.get("dimension") or ""
            if eff == "allow":
                dim_allows.setdefault(dim, False)
            if self._match(r, row, p):
                (allows if eff == "allow" else denies).append(rid)
                if eff == "allow":
                    dim_allows[dim] = True
            elif eff == "deny" and self.setting("null_deny_attr") == "deny" and r.get("attr") not in (None, "", "*") and row.get(r.get("attr")) in (None, ""):
                denies.append(rid)
        ok = bool(allows) and not (denies and self.setting("deny_wins") != "no")
        if ok and dim_allows:
            ok = all(dim_allows.values())
        if not allows and not dim_allows and self.setting("default_effect") == "allow" and not denies:
            ok = True
        return {"visible": ok, "allowed_by": allows, "denied_by": denies}

    def visible(self, p, kind):
        return {e: self.row_decision(p, kind, e, row) for e, row in sorted(self.data.get(kind, {}).items())}

    # ------------------------------------------------------------- columns
    def schema_attrs(self, kind):
        pre = "term:" + kind + "."
        out = {e[5:] for e in self.ents if e.startswith(pre)}
        out |= {a for (k_name, a) in self.derived if k_name == kind}
        out |= {c.get("attr") for c in self.cols.values() if c.get("applies_to") == kind and c.get("attr") not in (None, "*")}
        return sorted(out)

    def column(self, p, kind, attr, _seen=None):
        """User rules beat group rules beat everyone; within a level the most restrictive wins (deny wins). Derived
        attributes transitively inherit at least the strictest treatment among their declared source attributes."""
        own = None
        for lv in self.levels(p, "deny"):
            hits = [(rid, c) for rid, c in sorted(self.cols.items())
                    if c.get("applies_to") == kind and c.get("attr") in (attr, "*") and c.get("principal") in lv
                    and self._counts(c, "allow" if c.get("treatment") == "show" else "deny")]
            if hits:
                rid, c = max(hits, key=lambda h: RESTRICT[h[1]["treatment"]])
                own = {"treatment": c["treatment"], "by": rid}
                break
        if own is None:
            own = {"treatment": self.setting("column_default") or "hide", "by": "setting:column_default"}
        srcs = self.derived.get((kind, attr), ())
        if srcs:
            seen = (_seen or set()) | {attr}
            cands = [own] if own["by"] != "setting:column_default" else []
            for s in srcs:
                if s in seen:
                    cands.append({"treatment": "hide", "by": "cycle:" + s})
                else:
                    st = self.column(p, kind, s, _seen=seen)
                    cands.append({"treatment": st["treatment"], "by": "derived:%s<-%s" % (attr, st["by"])})
            if cands:
                return max(cands, key=lambda t: RESTRICT[t["treatment"]])
        return own

    # ------------------------------------------------------------- capabilities
    def can(self, p, capability, obj):
        """Most specific object level with a rule for this principal decides (content over project); at that level the
        principal's own rule beats its groups', and among groups deny wins; nothing at all is a deny."""
        parts = obj.split("/")
        for depth in range(len(parts), 0, -1):
            here = "/".join(parts[:depth])
            for lv in self.levels(p, "deny"):
                hits = [(gid, g) for gid, g in sorted(self.grants.items())
                        if g.get("object") == here and g.get("capability") == capability and g.get("principal") in lv
                        and self._counts(g, g.get("effect"))]
                if hits:
                    deny = [gid for gid, g in hits if g["effect"] == "deny"]
                    if deny:
                        return {"allowed": False, "by": deny, "level": here}
                    return {"allowed": True, "by": [gid for gid, _ in hits], "level": here}
        return {"allowed": False, "by": ["setting:default_effect"], "level": None}

    # ------------------------------------------------------------- explain
    def explain(self, p, kind, ent):
        d = self.row_decision(p, kind, ent, self.data.get(kind, {}).get(ent, {}))
        lines = []
        for rid in d["allowed_by"]:
            lines.append("allowed by %s: %s" % (rid, self.rules[rid].get("why") or self.rules[rid].get("op")))
        for rid in d["denied_by"]:
            lines.append("denied by %s: %s" % (rid, self.rules[rid].get("why") or self.rules[rid].get("op")))
        if not lines:
            lines.append("no rule allows it, and the default is %s" % self.setting("default_effect"))
        return {"visible": d["visible"], "lines": lines, "groups": sorted(self.groups(p))}

    def who_can_see(self, kind, ent):
        row = self.data.get(kind, {}).get(ent, {})
        return {p: self.row_decision(p, kind, ent, row) for p in self.principals() if self.row_decision(p, kind, ent, row)["visible"]}


# ----------------------------------------------------------------- reads
def _mask(v, min_hidden=4, full=False):
    if v is None:
        return None
    s = str(v)
    return "••••" if (full or len(s) - 2 < min_hidden) else "•••" + s[-2:]


def _as_num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _eval_pred(val, op, arg):
    if val is None:
        return False
    if op == "in":
        items = arg if isinstance(arg, (list, tuple, set)) else [x.strip() for x in str(arg).split(",")]
        return val in items or str(val) in {str(x) for x in items}
    if op == "startswith":
        return str(val).startswith(str(arg))
    if op == "contains":
        return str(arg) in str(val)
    nv, na = _as_num(val), _as_num(arg)
    a, b = (nv, na) if (nv is not None and na is not None) else (str(val), str(arg))
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "gt":
        return a > b
    if op == "ge":
        return a >= b
    if op == "lt":
        return a < b
    if op == "le":
        return a <= b
    return False


def _sort_key(val):
    if val is None:
        return (2, 0.0, "")
    nv = _as_num(val)
    return (0, nv, "") if nv is not None else (1, 0.0, str(val))


def _redaction_receipt(snap, who, kind, k_info=None):
    """Zero-leak redaction receipt (rows/receipt-rules.csv): computed strictly from policy rows, principal entitlements,
    and dictionary schema terms — never touching snap.data — so hidden row counts and sub-k values leak 0 bits."""
    policies = []
    for rid, r in sorted(snap.rules.items()):
        eff = r.get("effect")
        if r.get("applies_to") != kind or not snap._counts(r, eff):
            continue
        holders = [w for w in who if snap.applies(r.get("principal"), w, eff)
                   and not (eff == "deny" and r.get("unless") and snap.applies(r["unless"], w, "allow"))]
        if not holders:
            continue
        op = r.get("op")
        scope = sorted({v for w in holders for v in snap.entitled(w, r.get("arg"))}) if op == "entitled" else (r.get("arg") or op)
        policies.append({"rule": rid, "effect": eff, "dimension": r.get("dimension") or "default", "grain": kind,
                         "attr": r.get("attr"), "op": op, "scope": scope, "why": r.get("why") or op})
    col_red = {}
    for a in snap.schema_attrs(kind):
        t = max((snap.column(w, kind, a) for w in who), key=lambda x: RESTRICT[x["treatment"]])
        if t["treatment"] != "show":
            col_red[a] = {"treatment": t["treatment"], "by": t["by"]}
    rcpt = {"mode": "zero_leak", "grain": kind, "principals": list(who), "row_policies": policies,
            "column_redactions": col_red, "rules_spec": sorted(RECEIPT_RULES.keys()),
            "zero_leak_invariant": RECEIPT_RULES["row_policies"]["invariant"]}
    if k_info is not None:
        rcpt["k_suppression"] = k_info
    return rcpt


def _read_cap(snap, p):
    return "ai_read" if snap.kind(p) == "agent" else "view"


def read(conn, p, kind, obj, at, on=None, on_behalf_of=None, record=True, where=None, order_by=None):
    """Rows of `kind` as principal p sees them. An agent acting for a person gets the intersection of both: the rows
    both may see, each column at the stricter treatment of the two. Filter (`where`) and sort (`order_by`) operations
    are gated by rows/cls-ops.csv so hidden, masked and aggregate-only columns cannot be probed by side channels."""
    snap = Rights(conn, known_at=at, on=on)
    who = [p] + ([on_behalf_of] if on_behalf_of else [])
    steps, out = [], {"rows": [], "columns": {}, "refused": None}
    for w in who:
        c = snap.can(w, _read_cap(snap, w), obj)
        steps.append(("capability", "grant rows", "", "%s %s on %s" % (w, _read_cap(snap, w), obj),
                      "pass" if c["allowed"] else "refused", ",".join(c["by"])))
        if not c["allowed"]:
            out["refused"] = "%s may not %s %s" % (w, _read_cap(snap, w), obj)
    if out["refused"] is None:
        attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")} | set(snap.schema_attrs(kind)))
        for a in attrs:
            ts = [snap.column(w, kind, a) for w in who]
            out["columns"][a] = max(ts, key=lambda t: RESTRICT[t["treatment"]])
        if not any(t["treatment"] in ("show", "mask") for t in out["columns"].values()):
            out["refused"] = "every column is aggregate-only or hidden for %s: use aggregate()" % " and ".join(who)
            steps.append(("column rules", "col rows", "", "some column readable", "refused", out["refused"]))
    if out["refused"] is None and where:
        for w_attr, w_op, _w_arg in where:
            wt = max((snap.column(w, kind, w_attr) for w in who), key=lambda t: RESTRICT[t["treatment"]])
            pol = cls_policy(wt["treatment"], "where")
            if pol["decision"] != "allow" or w_op not in PRED_OPS:
                out["refused"] = "cannot filter %s (%s): %s" % (w_attr, wt["treatment"], pol["reason"] if w_op in PRED_OPS else "unknown operator")
                steps.append(("filter gate", "cls-ops.csv", "", "where %s %s" % (w_attr, w_op), "refused", out["refused"]))
                break
    if out["refused"] is None and order_by:
        o_attr = order_by[1:] if order_by.startswith("-") else order_by
        if o_attr != "entity":
            ot = max((snap.column(w, kind, o_attr) for w in who), key=lambda t: RESTRICT[t["treatment"]])
            pol = cls_policy(ot["treatment"], "order_by")
            if pol["decision"] != "allow":
                out["refused"] = "cannot sort by %s (%s): %s" % (o_attr, ot["treatment"], pol["reason"])
                steps.append(("sort gate", "cls-ops.csv", "", "order_by %s" % o_attr, "refused", out["refused"]))
    if out["refused"] is None:
        min_hidden = int(snap.setting("mask_min_hidden") or 4)
        present_attrs = {a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")}
        decisions = [snap.visible(w, kind) for w in who]
        for ent, row in sorted(snap.data.get(kind, {}).items()):
            if all(d[ent]["visible"] for d in decisions):
                if where and not all(_eval_pred(row.get(wa), wo, wg) for wa, wo, wg in where):
                    continue
                shown = {"entity": ent}
                for a, t in out["columns"].items():
                    if a not in present_attrs and a not in row:
                        continue
                    if t["treatment"] == "show":
                        shown[a] = row.get(a)
                    elif t["treatment"] == "mask":
                        shown[a] = _mask(row.get(a), min_hidden=min_hidden, full=t["by"].startswith("derived:"))
                out["rows"].append(shown)
        if order_by:
            desc = order_by.startswith("-")
            o_attr = order_by[1:] if desc else order_by
            out["rows"].sort(key=lambda x: _sort_key(x.get(o_attr)), reverse=desc)
        steps.append(("row rules", "rule rows", "", "visible to every principal in %s" % who, "pass", "%d rows" % len(out["rows"])))
        steps.append(("column rules", "col rows", "", "stricter treatment wins", "pass",
                      ";".join("%s=%s" % (a, t["treatment"]) for a, t in out["columns"].items())))
    if snap.setting("redaction_receipt") == "zero_leak":
        out["redaction_receipt"] = _redaction_receipt(snap, who, kind)
    if record:
        run = "rights-read:%s:%s:%s" % (p, kind, hashlib.sha256(json.dumps([who, obj, at, on, where, order_by]).encode()).hexdigest()[:10])
        k._receipts(conn, run, steps)
        conn.commit()
        out["receipt"] = run
    return out


def aggregate(conn, p, kind, measure, by, obj, at, on=None, record=True, on_behalf_of=None, where=None, having=None):
    """Sum of `measure` and row count by `by`, over the rows p (and `on_behalf_of`) may see. Columns allowed only in
    aggregates work here; hidden or masked ones are refused. Small cells under min_cell plus enough complementary
    neighbours to bring the suppressed pool >= min_cell are suppressed; sub-threshold totals and parent-slice deltas
    under min_cell suppress the grand total too; HAVING runs only over post-suppression visible cells."""
    snap = Rights(conn, known_at=at, on=on)
    who = [p] + ([on_behalf_of] if on_behalf_of else [])
    for w in who:
        c = snap.can(w, _read_cap(snap, w), obj)
        if not c["allowed"]:
            return {"refused": "%s may not %s %s" % (w, _read_cap(snap, w), obj)}
    for a in (measure, by):
        t = max((snap.column(w, kind, a) for w in who), key=lambda x: RESTRICT[x["treatment"]])["treatment"]
        if t in ("hide", "mask"):
            return {"refused": "%s is %s for %s" % (a, "hidden" if t == "hide" else "masked", " and ".join(who))}
    if where:
        for w_attr, w_op, _w_arg in where:
            wt = max((snap.column(w, kind, w_attr) for w in who), key=lambda x: RESTRICT[x["treatment"]])
            pol = cls_policy(wt["treatment"], "where")
            if pol["decision"] != "allow" or w_op not in PRED_OPS:
                return {"refused": "cannot filter %s (%s): %s" % (w_attr, wt["treatment"], pol["reason"] if w_op in PRED_OPS else "unknown operator")}
    if having:
        for h_metric, h_op, _h_arg in having:
            if h_metric not in ("sum", "rows") or h_op not in PRED_OPS:
                return {"refused": "invalid having predicate (%s, %s)" % (h_metric, h_op)}
    vis_maps = [snap.visible(w, kind) for w in who]
    cells, parent_rows = {}, 0
    for ent, row in snap.data.get(kind, {}).items():
        if all(vm[ent]["visible"] for vm in vis_maps):
            parent_rows += 1
            if where and not all(_eval_pred(row.get(wa), wo, wg) for wa, wo, wg in where):
                continue
            g = cells.setdefault(row.get(by), {"rows": 0, "sum": 0.0})
            g["rows"] += 1
            g["sum"] += float(row.get(measure) or 0)
    n = int(snap.setting("min_cell") or 11)
    small = sorted(g for g, v in cells.items() if v["rows"] < n)
    if len(small) == 1 and len(cells) > 1:
        rest = sorted((v["rows"], g) for g, v in cells.items() if g not in small)
        small.append(rest[0][1])
    while len(small) >= 2 and sum(cells[g]["rows"] for g in small) < n:
        rest = sorted((v["rows"], g) for g, v in cells.items() if g not in small)
        if not rest:
            break
        small.append(rest[0][1])
    total_rows = sum(v["rows"] for v in cells.values())
    slice_diff_leak = bool(where) and snap.setting("complementary_slice_guard") == "yes" and 0 < (parent_rows - total_rows) < n
    if slice_diff_leak and not small and cells:
        small.append(sorted((v["rows"], g) for g, v in cells.items())[0][1])
    total_suppressed = (total_rows < n) or slice_diff_leak
    total_val = None if total_suppressed else {"rows": total_rows, "sum": round(sum(v["sum"] for v in cells.values()), 2)}
    out = {"cells": {}, "suppressed": sorted(small), "min_cell": n, "total": total_val}
    for g, v in sorted(cells.items()):
        if g in small:
            out["cells"][g] = None
        else:
            cell_obj = {"rows": v["rows"], "sum": round(v["sum"], 2)}
            if not having or all(_eval_pred(cell_obj[hm], ho, hg) for hm, ho, hg in having):
                out["cells"][g] = cell_obj
    if snap.setting("redaction_receipt") == "zero_leak":
        uniform_msg = "suppressed under k-anonymity pool (min_cell=%d with complementary protection)" % n
        k_info = {"policy": "setting:complementary_slice_guard" if slice_diff_leak else "setting:min_cell",
                  "grain": by, "min_cell": n, "total_suppressed": total_suppressed,
                  "cells": {str(g): uniform_msg for g in sorted(small)}}
        out["redaction_receipt"] = _redaction_receipt(snap, who, kind, k_info=k_info)
    if record:
        run = "rights-agg:%s:%s:%s" % (p, kind, hashlib.sha256(json.dumps([who, measure, by, obj, at, on, where, having]).encode()).hexdigest()[:10])
        k._receipts(conn, run, [("aggregate", "rule rows, col rows", "", "min cell %d, complementary" % n, "pass",
                                 "suppressed %s" % ",".join(map(str, sorted(small))))])
        conn.commit()
        out["receipt"] = run
    return out


def view_as(conn, p, q, kind, at, on=None):
    """What q sees that p doesn't, and the other way round, with the real identity of each (no stand-in)."""
    snap = Rights(conn, known_at=at, on=on)
    a = {e for e, d in snap.visible(p, kind).items() if d["visible"]}
    b = {e for e, d in snap.visible(q, kind).items() if d["visible"]}
    return {"only_" + p: sorted(a - b), "only_" + q: sorted(b - a), "both": len(a & b)}


# ----------------------------------------------------------------- out to the BI tools
def native_entitlements(snap, kind):
    """The rules as an entitlement table a BI tool can filter by: (login, key, value, effect) per user or agent.
    Key '*' means every row. Groups, nesting, the management tree and `unless` are flattened here, so the tool's side
    is one simple test. Rules that can't flatten (held) give the principal no rows at all (fail closed)."""
    out, closed = [], set()
    for p in snap.principals():
        login = (snap.ents.get(p) or {}).get("login")
        if not login:
            continue
        for rid, r in sorted(snap.rules.items()):
            eff = r.get("effect")
            if r.get("applies_to") != kind or not snap._counts(r, eff) or not snap.applies(r.get("principal"), p, eff):
                continue
            if eff == "deny" and r.get("unless") and snap.applies(r["unless"], p, "allow"):
                continue
            op, attr = r.get("op"), r.get("attr")
            if op == "all":
                vals = [("*", "*")]
            elif op == "eq":
                vals = [(attr, r.get("arg"))]
            elif op == "entitled":
                vals = [(attr, v) for v in sorted(snap.entitled(p, r.get("arg")))]
            elif op == "self":
                vals = [(attr, p), (attr, login)]
            elif op == "under":
                vals = [(attr, x) for x in sorted(snap.under(p))]
            else:
                closed.add(login)
                vals = [("*", "*")] if eff == "deny" or snap.setting("untranslated_rule") == "deny_all" else []
                eff = "deny"
            dim = r.get("dimension") or ""
            null_deny = eff == "deny" and snap.setting("null_deny_attr") == "deny"
            if eff == "allow" and not vals:
                out.append({"login": login, "key": "__none__", "value": "__none__", "effect": "allow", "rule": rid,
                            "dimension": dim, "null_deny": False})
            out += [{"login": login, "key": a, "value": v, "effect": eff, "rule": rid,
                     "dimension": dim, "null_deny": null_deny} for a, v in vals]
    return out, sorted(closed)


def simulate_native(table, login, row):
    """What the exported filter does, written independently of Rights: the twin we test the export against."""
    mine = [t for t in table if t["login"] == login]
    hit = lambda t: t["key"] == "*" or (t["key"] != "__none__" and row.get(t["key"]) == t["value"])  # noqa: E731
    deny_hit = lambda t: hit(t) or (t.get("null_deny") and t["key"] not in ("*", "__none__") and row.get(t["key"]) in (None, ""))  # noqa: E731
    allows_by_dim = {}
    for t in mine:
        if t["effect"] == "allow":
            allows_by_dim.setdefault(t.get("dimension", ""), []).append(t)
    if not allows_by_dim:
        return False
    return all(any(hit(t) for t in grp) for grp in allows_by_dim.values()) and not any(deny_hit(t) for t in mine if t["effect"] == "deny")


def _dax_str(s):
    return '"%s"' % str(s).replace('"', '""')


def write_powerbi(conn, kind, table_name, out_dir, at, columns=None, id_col="id"):
    """A Power BI role per column profile (OLS can't vary per user inside one role), all sharing one dynamic RLS
    filter over the Entitlements table. Masks and aggregate-only columns have no native form: they go over as hidden
    (stricter), and the receipt says so. When a role's OLS hides a column referenced by the dynamic RLS filter (RK-5),
    that role automatically switches to pre-flattened primary-key entitlements on `id_col` so DAX never touches an
    OLS-hidden column."""
    snap = Rights(conn, known_at=at)
    table, closed = native_entitlements(snap, kind)
    export_table = list(table)
    os.makedirs(os.path.join(out_dir, "roles"), exist_ok=True)
    keys = sorted({t["key"] for t in table if t["key"] not in ("*", "__none__")})
    columns = columns or {a: a.split(".", 1)[1] for a in keys}
    test = " || ".join(['Entitlements[Key] = "*"'] + ['(Entitlements[Key] = %s && Entitlements[Value] = %s[%s])'
                                                      % (_dax_str(a), table_name, columns.get(a, a.split(".", 1)[-1])) for a in keys])
    dax = ("VAR u = USERPRINCIPALNAME()\n\t\t\tVAR mine = FILTER(Entitlements, Entitlements[Login] = u)\n\t\t\tRETURN\n"
           "\t\t\t\tNOT ISEMPTY(FILTER(mine, Entitlements[Effect] = \"allow\" && (%s)))\n"
           "\t\t\t\t&& ISEMPTY(FILTER(mine, Entitlements[Effect] = \"deny\" && (%s)))") % (test, test)
    id_test = '(Entitlements[Key] = %s && Entitlements[Value] = %s[%s])' % (_dax_str(id_col), table_name, id_col)
    id_dax = ("VAR u = USERPRINCIPALNAME()\n\t\t\tVAR mine = FILTER(Entitlements, Entitlements[Login] = u)\n\t\t\tRETURN\n"
              "\t\t\t\tNOT ISEMPTY(FILTER(mine, Entitlements[Effect] = \"allow\" && (%s)))\n"
              "\t\t\t\t&& ISEMPTY(FILTER(mine, Entitlements[Effect] = \"deny\" && (%s)))") % (id_test, id_test)
    attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
    login_to_p = {(snap.ents.get(p) or {}).get("login"): p for p in snap.principals() if (snap.ents.get(p) or {}).get("login")}
    profiles, receipt = {}, {"native": [], "stricter": [], "closed": closed, "roles": {}, "ols_rls_mitigated": []}
    for p in snap.principals():
        login = (snap.ents.get(p) or {}).get("login")
        if not login:
            continue
        prof = tuple((a, snap.column(p, kind, a)["treatment"]) for a in attrs)
        profiles.setdefault(prof, []).append(login)
    for i, (prof, logins) in enumerate(sorted(profiles.items(), key=lambda x: x[1])):
        name = "DERPYBase rights %d" % (i + 1)
        hidden = [a for a, t in prof if t != "show"]
        conflict = sorted(set(keys) & set(hidden))
        role_dax = id_dax if conflict else dax
        if conflict:
            receipt["ols_rls_mitigated"].append({"role": name, "avoided_hidden_keys": conflict, "via": id_col})
            for lg in logins:
                pr = login_to_p[lg]
                for ent_id, dec in sorted(snap.visible(pr, kind).items()):
                    if dec["visible"]:
                        export_table.append({"login": lg, "key": id_col, "value": ent_id, "effect": "allow",
                                             "rule": ",".join(dec["allowed_by"]) or "ols-safe"})
        lines = ["role '%s'" % name, "\tmodelPermission: read", "", "\ttablePermission %s =" % table_name, "\t\t\t" + role_dax]
        for a in hidden:
            lines += ["", "\t\tcolumnPermission %s" % columns.get(a, a.split(".", 1)[-1]), "\t\t\tmetadataPermission: none"]
        lines += ["", "\ttablePermission Entitlements = Entitlements[Login] = USERPRINCIPALNAME()", ""]
        with open(os.path.join(out_dir, "roles", name + ".tmdl"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        receipt["roles"][name] = {"members": logins, "hidden": hidden}
        for a, t in prof:
            (receipt["native"] if t in ("show", "hide") else receipt["stricter"]).append(
                {"role": name, "column": a, "ours": t, "power_bi": "visible" if t == "show" else "hidden (OLS)"})
    _write_table(out_dir, export_table)
    with open(os.path.join(out_dir, "receipt-powerbi.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1, sort_keys=True)
    return receipt


def write_tableau(conn, kind, key_attr, out_dir, at):
    """Tableau's textbook entitlement pattern, exact: one row per (login, row key) a user may see, related to the
    data on the key, with a data source filter USERNAME() = [Login]. Exact pairs carry deny rules and the management
    tree, which a single calculated field can't. Columns other than show are listed for hiding (Tableau has no column
    security), so the receipt names each one."""
    snap = Rights(conn, known_at=at)
    os.makedirs(out_dir, exist_ok=True)
    pairs = []
    for p in snap.principals():
        login = (snap.ents.get(p) or {}).get("login")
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
    attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
    receipt = {"pairs": len(pairs), "filter": calc.strip().splitlines()[-1], "columns": {}}
    for p in snap.principals():
        login = (snap.ents.get(p) or {}).get("login")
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
    open(os.path.join(d, "database.tmdl"), "w").write("database 'DERPYBase rights kit'\n\tcompatibilityLevel: 1601\n")
    open(os.path.join(d, "model.tmdl"), "w").write("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n")
    open(os.path.join(d, "expressions.tmdl"), "w").write(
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
        open(os.path.join(d, "tables", name + ".tmdl"), "w").write("\n".join(lines))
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
ROLE_RE = re.compile(r"^role\s+'?([^'\n]+?)'?\s*$", re.M)
TP_RE = re.compile(r"^\ttablePermission\s+'?([^'=\n]+?)'?\s*=\s*(.+)$", re.M)
CP_RE = re.compile(r"^\t\tcolumnPermission\s+'?([^'\n]+?)'?\s*\n\t\t\tmetadataPermission:\s*none", re.M)
EQ_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*=\s*\"([^\"]*)\"$")
IN_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*IN\s*\{(.+)\}$")
UPN_RE = re.compile(r"^(?:'?[\w ]+'?)?\[([^\]]+)\]\s*=\s*(?:USERPRINCIPALNAME|USERNAME)\(\)$")


def import_powerbi_roles(tmdl_text, kind, attr_for, slug=None):
    """Power BI roles (TMDL) to proposed rights rows: each role a group, static filters eq rules, IN lists one rule per
    value, [col] = USERPRINCIPALNAME() a self rule, columnPermission none a hide. Anything else is kept verbatim as a
    held rule, which denies until a person translates it (fail closed), and the import says which."""
    rows, report = [], {"translated": [], "held": []}
    add = lambda e, a, v: rows.append({"entity": e, "attr": a, "value": v})  # noqa: E731
    blocks = ROLE_RE.split(tmdl_text)
    for i in range(1, len(blocks), 2):
        role, body = blocks[i].strip(), blocks[i + 1]
        g = "grp:pbi-" + re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")
        add(g, "rights.kind", "group")
        add(g, "rights.label", "Power BI role " + role)
        n = 0
        for table, expr in TP_RE.findall(body):
            expr = expr.strip()
            m_eq, m_in, m_upn = EQ_RE.match(expr), IN_RE.match(expr), UPN_RE.match(expr)
            specs = []
            if m_eq:
                specs = [("eq", attr_for(table, m_eq.group(1)), m_eq.group(2))]
            elif m_in:
                specs = [("eq", attr_for(table, m_in.group(1)), v.strip().strip('"')) for v in m_in.group(2).split(",")]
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
                report["held" if op == "held" else "translated"].append({"role": role, "table": table, "op": op, "expr": expr})
        for col in CP_RE.findall(body):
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
    os.makedirs(out_dir, exist_ok=True)
    attrs = sorted({a for row in snap.data["claim"].values() for a in row if not a.startswith("_")})
    with open(os.path.join(out_dir, "Claims.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id"] + [a.split(".", 1)[1] for a in attrs])
        for ent, row in sorted(snap.data["claim"].items()):
            w.writerow([ent] + [row.get(a, "") for a in attrs])
    write_powerbi(conn, "claim", "Claims", os.path.join(out_dir, "power-bi"), at)
    write_tableau(conn, "claim", "id", os.path.join(out_dir, "tableau"), at)
    _model_tmdl(os.path.join(out_dir, "power-bi"), ["id"] + [a.split(".", 1)[1] for a in attrs])
    with open(os.path.join(out_dir, "expected.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["login", "rows", "amount_total", "hidden_or_stricter_columns"])
        for p in snap.principals():
            login = (snap.ents.get(p) or {}).get("login")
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
