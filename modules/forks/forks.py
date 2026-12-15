#!/usr/bin/env python3
"""Decision forks: the options we looked at before running with one, as rows.

Everything that matters is a row:
  rows/log.csv     append-only log (at, by, item, attr, value), one fact per row
  rows/attrs.csv   which attributes exist, on which items, and their allowed values
  rows/depths.csv  the exploration ladder (named .. shipped)
  rows/checks.csv  the automated analysis: each check is a row (kind, stakes, n, severity)

Items:  fork:<id>            a decision
        fork:<id>/<option>   one option of it
        incident:<id>        something that went wrong, traced to a decision

The code only folds the log, gates new rows against attrs.csv, and runs the check
kinds the rows name. Stdlib only.

  python forks.py open DECISION --ask "..." --stakes reversible --where pr:12 --by claude/x
  python forks.py option DECISION OPT --label "..." --depth tried --evidence branch:y --by ...
  python forks.py choose DECISION OPT --why "..." --by ...
  python forks.py prefer DECISION OPT --picked-by will --receipt github:<url> --why "..." --by ...
  python forks.py set ITEM ATTR VALUE --by ...
  python forks.py incident ID --says "..." --decision fork:x --found-by ... --by ...
  python forks.py check [--strict]     flags from rows/checks.csv; exit 1 on error (or warn with --strict)
  python forks.py report               markdown analysis to stdout
  python forks.py build                writes views/report.md and index.html
"""
import argparse
import copy
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  (one filler: each marker exactly once, safe inside <script>)
ROWS = os.path.join(HERE, "rows")
LOG_HEAD = ["at", "by", "item", "attr", "value"]
ID = r"[a-z0-9][a-z0-9-]*"
ITEM_RE = {
    "decision": re.compile(r"^fork:(%s)$" % ID),
    "option": re.compile(r"^fork:(%s)/(%s)$" % (ID, ID)),
    "incident": re.compile(r"^incident:(%s)$" % ID),
}
AT_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?Z$")
KINDS = {"min_options", "min_explored", "chose_needs_why", "saved_needs_revisit_if", "explored_needs_evidence",
         "option_after_choice", "irreversible_needs_human", "incident_single_path", "open_too_long", "chose_is_option",
         "cross_family_judge", "dropped_needs_why"}


class Refused(Exception):
    pass


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ts(s):
    """A row's time as a real instant. Both allowed forms (with or without seconds) parse; impossible dates don't."""
    if not isinstance(s, str) or not AT_RE.match(s):
        raise ValueError("time %r is not UTC like 2026-12-08T17:00Z" % (s,))
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ" if s.count(":") == 2 else "%Y-%m-%dT%H:%MZ")
    except ValueError:
        raise ValueError("time %r is not a real UTC date and time" % s)


def load_rules(rows=ROWS):
    """The rule rows, refused whole if they contradict themselves (duplicate ids, unknown check kinds)."""
    attrs, depths, ids = {}, {}, set()
    for r in read_csv(os.path.join(rows, "attrs.csv")):
        if (r["on"], r["attr"]) in attrs:
            raise Refused("attrs.csv: %s %s appears twice" % (r["on"], r["attr"]))
        attrs[(r["on"], r["attr"])] = r
    for r in read_csv(os.path.join(rows, "depths.csv")):
        if r["depth"] in depths:
            raise Refused("depths.csv: %s appears twice" % r["depth"])
        depths[r["depth"]] = r
    checks = read_csv(os.path.join(rows, "checks.csv"))
    for c in checks:
        if c["id"] in ids:
            raise Refused("checks.csv: check id %s appears twice" % c["id"])
        if c["kind"] not in KINDS:
            raise Refused("checks.csv: %s has unknown kind %r" % (c["id"], c["kind"]))
        ids.add(c["id"])
    return attrs, depths, checks


def load_people(rows=ROWS):
    return {r["id"]: r for r in read_csv(os.path.join(rows, "people.csv"))}


def load_receipts(rows=ROWS):
    return {r["kind"]: r for r in read_csv(os.path.join(rows, "receipts.csv"))}


def load_families(rows=ROWS):
    """Map writer prefixes to model/human families from rows/families.csv (for cross-family judging)."""
    p = os.path.join(rows, "families.csv")
    return {r["prefix"].lower(): r["family"] for r in read_csv(p)} if os.path.exists(p) else {}


def family_of(writer, families):
    """Resolve a writer string (e.g. 'codex/box-derpy', 'antigravity-derpy', 'will') to its family, or None."""
    if not writer:
        return None
    token = re.split(r"[/:\-\s]+", writer.strip().lower())[0]
    return families.get(token)


def many_attrs(attrs):
    return {a for (on, a), r in attrs.items() if r["many"] == "yes"}


def load_log(rows=ROWS):
    p = os.path.join(rows, "log.csv")
    return read_csv(p) if os.path.exists(p) else []


def kind_of(item):
    for k, rx in ITEM_RE.items():
        if rx.match(item):
            return k
    return None


# ---------------------------------------------------------------- fold

def _put(d, attr, value, i, many):
    d.setdefault("_first", {}).setdefault(attr, i)
    d.setdefault("_last", {})[attr] = i
    d.setdefault("_all", {}).setdefault(attr, []).append(i)
    if attr in many:
        vals = d.setdefault(attr, [])
        if value.startswith("-"):
            if value[1:] in vals:
                vals.remove(value[1:])
        elif value not in vals:
            vals.append(value)
    else:
        d[attr] = value


def _apply_row(state, r, i, many):
    """Fold a single log row into `state` in place (O(1) per row)."""
    item, attr, value, at = r["item"], r["attr"], r["value"], ts(r["at"])
    k = kind_of(item)
    if k in ("decision", "option"):
        m = ITEM_RE[k].match(item)
        d = state["decisions"].setdefault(m.group(1), {"id": m.group(1), "options": {}, "opened": at, "opened_i": i, "by": r["by"]})
        if k == "decision":
            _put(d, attr, value, i, many)
        else:
            o = d["options"].setdefault(m.group(2), {"id": m.group(2), "added": at, "added_i": i, "by": r["by"]})
            _put(o, attr, value, i, many)
    elif k == "incident":
        iid = ITEM_RE[k].match(item).group(1)
        _put(state["incidents"].setdefault(iid, {"id": iid, "at": at, "at_i": i, "by": r["by"]}), attr, value, i, many)


def fold(log, many=("where", "evidence")):
    """Log rows -> {"decisions": {id: {...}}, "incidents": {id: {...}}}. Pure.

    The log's own order is the clock for history: each item keeps _first[attr] and _last[attr] (positions in the log
    where the attribute was first and last written) and _all[attr] (every position), so the checks can ask what was
    on the table at a given row (see upto()). The `at` times are what people read; a row written later with an
    earlier time is recorded where it was appended and never changes what an earlier row saw."""
    state = {"decisions": {}, "incidents": {}}
    many = set(many)
    for i, r in enumerate(log):
        _apply_row(state, r, i, many)
    return state


def upto(log, i, strict=False, many=("where", "evidence")):
    """The folded state as it stood when log row i was written: rows up to and including i, or only those before it
    when strict (an option written after or with a person's pick wasn't ready for it)."""
    return fold(log[:i] if strict else log[:i + 1], many)


def check_log(log):
    """Refuse a log that can't be folded, naming the row (a hand edit could put a bad time in)."""
    for n, r in enumerate(log, start=2):
        try:
            ts(r.get("at"))
        except ValueError as e:
            raise Refused("log.csv line %d: %s" % (n, e))


def check_append_only(old_log, new_log):
    """The log's row order is its history, so committed rows may never move, change or go. Refuse a new log whose
    first rows aren't exactly the old log (run against the base branch in CI: forks.py append-only --base FILE)."""
    if len(new_log) < len(old_log):
        raise Refused("log.csv lost rows: %d before, %d now" % (len(old_log), len(new_log)))
    for n, (a, b) in enumerate(zip(old_log, new_log), start=2):
        if [a.get(h) for h in LOG_HEAD] != [b.get(h) for h in LOG_HEAD]:
            raise Refused("log.csv line %d changed or moved; rows are only ever appended" % n)


def prefix_digest(log, n):
    """sha256 of the first n log rows, in a fixed form, so a seal pins both their content and their order."""
    f = io.StringIO()
    csv.writer(f, lineterminator="\n").writerows([[r.get(h, "") for h in LOG_HEAD] for r in log[:n]])
    return hashlib.sha256(f.getvalue().encode("utf-8")).hexdigest()


def load_seals(rows=ROWS):
    p = os.path.join(rows, "seals.csv")
    return read_csv(p) if os.path.exists(p) else []


def check_seals(log, seals):
    """Each seal row (rows, sha256) pins the first `rows` log rows. Seals only grow, and every one must still match,
    so moving or editing a sealed row is refused even where the base branch has no log yet."""
    last = 0
    for n, s in enumerate(seals, start=2):
        k = int(s["rows"])
        if k < last:
            raise Refused("seals.csv line %d: seals only grow (%d after %d)" % (n, k, last))
        if k > len(log):
            raise Refused("seals.csv line %d seals %d rows; log.csv has %d" % (n, k, len(log)))
        if prefix_digest(log, k) != s["sha256"]:
            raise Refused("seals.csv line %d: the first %d rows of log.csv moved or changed since they were sealed" % (n, k))
        last = k


def seal(rows=ROWS):
    """Append a seal for the whole log if it grew since the last one. build does this, so committed rows are pinned."""
    log, seals = load_log(rows), load_seals(rows)
    check_seals(log, seals)
    if log and (not seals or int(seals[-1]["rows"]) < len(log)):
        p = os.path.join(rows, "seals.csv")
        fresh = not os.path.exists(p)
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            if fresh:
                w.writerow(["rows", "sha256"])
            w.writerow([len(log), prefix_digest(log, len(log))])
        return True
    return False


# ---------------------------------------------------------------- gate

def gate(new_rows, log, attrs, people=None, receipts=None):
    """Refuse the whole batch if any row breaks a rule. Returns nothing; raises Refused.

    A human_pick needs, earlier in the log or the batch, picked_by (a person in rows/people.csv) and pick_receipt
    (<kind>:<ref>, a kind in rows/receipts.csv). Anyone may write the rows; what a pick counts for depends on its
    receipt's strength, which the checks read."""
    if people is None or receipts is None:
        people, receipts = load_people(), load_receipts()
    many = many_attrs(attrs)
    check_log(log)
    trial = list(log)
    state = fold(trial, many)
    for r in new_rows:
        item, attr, value, by, at = r["item"], r["attr"], r["value"], r["by"], r["at"]
        if not by.strip():
            raise Refused("every row needs a writer (--by or DERPY_WRITER)")
        try:
            ts(at)
        except ValueError as e:
            raise Refused(str(e))
        k = kind_of(item)
        if not k:
            raise Refused("item %r is not fork:<id>, fork:<id>/<option> or incident:<id>" % item)
        rule = attrs.get((k, attr))
        if not rule:
            raise Refused("%s has no attribute %r (rows/attrs.csv)" % (k, attr))
        if value == "" or value != value.strip() or "\n" in value:
            raise Refused("%s %s: empty or untrimmed value" % (item, attr))
        allowed = rule["values"]
        if allowed == "#":
            try:
                x = float(value)
                if not math.isfinite(x) or x < 0:
                    raise ValueError
            except ValueError:
                raise Refused("%s %s must be a finite number of 0 or more" % (item, attr))
        elif allowed and value not in allowed.split("|"):
            raise Refused("%s %s must be one of %s, not %r" % (item, attr, allowed, value))
        if value.startswith("-") and rule["many"] != "yes":
            raise Refused("%s %s: only many-valued attributes take '-' removals" % (item, attr))
        if k == "option":
            did = ITEM_RE[k].match(item).group(1)
            if did not in state["decisions"]:
                raise Refused("%s: open fork:%s before adding options" % (item, did))
        if k == "decision" and attr != "ask":
            did = ITEM_RE[k].match(item).group(1)
            if did not in state["decisions"] or "ask" not in state["decisions"][did]:
                raise Refused("fork:%s: the first row of a decision is its ask" % did)
        if k == "decision" and attr in ("chose", "human_pick"):
            did = ITEM_RE[k].match(item).group(1)
            if value not in state["decisions"][did]["options"]:
                raise Refused("fork:%s %s: %r is not one of its options" % (did, attr, value))
        if k == "decision" and attr == "picked_by":
            if people.get(value, {}).get("kind") != "human":
                raise Refused("fork picked_by: %r is not a person in rows/people.csv" % value)
        if k == "decision" and attr == "pick_receipt":
            if value.split(":", 1)[0] not in receipts or ":" not in value or not value.split(":", 1)[1].strip():
                raise Refused("pick_receipt %r must be <kind>:<ref> with a kind from rows/receipts.csv" % value)
        if k == "decision" and attr == "human_pick":
            d = state["decisions"][ITEM_RE[k].match(item).group(1)]
            if not d.get("picked_by") or not d.get("pick_receipt"):
                raise Refused("fork:%s human_pick needs picked_by and pick_receipt written first" % d["id"])
        if k == "incident" and attr == "decision":
            m = ITEM_RE["decision"].match(value)
            if not m or m.group(1) not in state["decisions"]:
                raise Refused("%s decision: %r is not a recorded fork" % (item, value))
        trial.append(r)
        _apply_row(state, r, len(trial) - 1, many)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append(new_rows, rows=ROWS):
    attrs, _, _ = load_rules(rows)
    log = load_log(rows)
    check_seals(log, load_seals(rows))
    gate(new_rows, log, attrs, load_people(rows), load_receipts(rows))
    p = os.path.join(rows, "log.csv")
    fresh = not os.path.exists(p)
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, LOG_HEAD, lineterminator="\n")
        if fresh:
            w.writeheader()
        for r in new_rows:
            w.writerow({h: r[h] for h in LOG_HEAD})
    return len(new_rows)


# ---------------------------------------------------------------- checks

def explored(depths, o):
    return depths.get(o.get("depth", "named"), {}).get("counts_as_explored") == "yes"


def n_explored(depths, d):
    return sum(1 for o in d["options"].values() if explored(depths, o))


def pick_strength(d, receipts):
    """How much a decision's recorded human pick can be trusted: its receipt kind's strength (rows/receipts.csv),
    and whether that kind can be verified where the checks run. None when there's no pick."""
    if not d.get("human_pick"):
        return None
    r = receipts.get(d.get("pick_receipt", "").split(":", 1)[0], {})
    return {"strength": int(r.get("strength", 0) or 0), "verifiable": r.get("verifiable") == "yes",
            "kind": d.get("pick_receipt", "").split(":", 1)[0]}


def run_checks(log, depths, checks, at=None, many=("where", "evidence"), receipts=None, families=None):
    """Each row in checks.csv names a kind; this maps kinds to tests. Returns flags.

    Historical checks read the log as it stood at the row that matters, never today's state, so nothing appended
    later (same time, earlier time, a stakes change, a relink) can clear or create them: K1 and K2 at the original
    choice, K7 at every choice, K8 at every link of an incident to a fork. Needed snapshots are captured in a single
    O(N) pass rather than re-folding the log per check index."""
    receipts = load_receipts() if receipts is None else receipts
    families = load_families() if families is None else families
    at = ts(at or now())
    many_set = set(many)
    state = fold(log, many_set)
    flags = []
    decisions = state["decisions"]
    # Precompute every decision snapshot needed by historical checks in one O(N) pass.
    need = {}
    for dec in decisions.values():
        for idx in dec.get("_all", {}).get("chose", []):
            need.setdefault(idx, set()).add(dec["id"])
    for inc in state["incidents"].values():
        for idx in inc.get("_all", {}).get("decision", []):
            m = ITEM_RE["decision"].match(log[idx]["value"])
            if m:
                need.setdefault(idx, set()).add(m.group(1))
    snaps = {}
    if need:
        cur = {"decisions": {}, "incidents": {}}
        for idx, row in enumerate(log):
            _apply_row(cur, row, idx, many_set)
            if idx in need:
                snaps[idx] = {"decisions": {did: copy.deepcopy(cur["decisions"][did])
                                            for did in need[idx] if did in cur["decisions"]}}

    def snap(i):
        if i not in snaps:
            snaps[i] = upto(log, i, many=many)
        return snaps[i]

    for c in checks:
        kind, stakes = c["kind"], set(c["stakes"].split("|"))
        n = int(c["n"]) if c["n"] else 0

        def flag(item, detail=""):
            flags.append({"check": c["id"], "kind": kind, "severity": c["severity"], "item": item,
                          "says": c["says"], "why": c["why"], "detail": detail})

        if kind == "incident_single_path":
            for inc in state["incidents"].values():
                hit = []
                for li in inc.get("_all", {}).get("decision", []):
                    m = ITEM_RE["decision"].match(log[li]["value"])
                    then = snap(li)["decisions"].get(m.group(1)) if m else None
                    if then is None:
                        continue
                    # what was weighed for the choice in force at the link, if any; else what stood at the link
                    fc = then.get("_last", {}).get("chose")
                    base = snap(fc)["decisions"][then["id"]] if fc is not None else then
                    if base.get("stakes", "reversible") in stakes and n_explored(depths, base) < n:
                        hit.append("fork:%s had %d explored %s" % (then["id"], n_explored(depths, base),
                                                                  "when the choice in force was made" if fc is not None else "when linked"))
                if hit:
                    flag("incident:" + inc["id"], "; ".join(hit))
            continue
        for d in decisions.values():
            item = "fork:" + d["id"]
            opts = d["options"]
            first_choice = d.get("_first", {}).get("chose")
            at_choice = snap(first_choice)["decisions"][d["id"]] if first_choice is not None else d
            in_scope = at_choice.get("stakes", "reversible") in stakes  # stakes as they were at the original choice
            # every choice, as it stood when it was made (stakes included); an unchosen fork is judged as it is now
            at_each = [(ci, snap(ci)["decisions"][d["id"]]) for ci in d.get("_all", {}).get("chose", [])]
            if kind == "min_options":
                bad = [(ci, t) for ci, t in (at_each or [(None, d)])
                       if t.get("stakes", "reversible") in stakes and len(t["options"]) < n]
                if bad:
                    flag(item, "; ".join("%d option(s) %s" % (len(t["options"]), "when %s was chosen (row %d)" % (t["chose"], ci + 2)
                                         if ci is not None else "so far") for ci, t in bad))
            elif kind == "min_explored":
                bad = [(ci, t) for ci, t in at_each
                       if t.get("stakes", "reversible") in stakes and n_explored(depths, t) < n]
                if bad:
                    flag(item, "; ".join("%d explored when %s was chosen (row %d)" % (n_explored(depths, t), t["chose"], ci + 2)
                                         for ci, t in bad))
            elif kind == "chose_needs_why" and in_scope and d.get("chose"):
                if not d.get("why") or d["_last"]["why"] < d["_last"]["chose"]:
                    flag(item, "" if not d.get("why") else "the why predates the latest choice")
            elif kind == "saved_needs_revisit_if" and d.get("stakes", "reversible") in stakes:
                for o in opts.values():
                    if o.get("verdict") == "saved" and not o.get("revisit_if"):
                        flag("%s/%s" % (item, o["id"]))
            elif kind == "explored_needs_evidence" and d.get("stakes", "reversible") in stakes:
                for o in opts.values():
                    if explored(depths, o) and not o.get("evidence"):
                        flag("%s/%s" % (item, o["id"]))
            elif kind == "option_after_choice" and in_scope and first_choice is not None:
                for o in opts.values():
                    if o["added_i"] > first_choice:
                        flag("%s/%s" % (item, o["id"]), "added %s, after the choice of %s" % (
                            iso(o["added"]), iso(ts(log[first_choice]["at"]))))
            elif kind == "irreversible_needs_human":
                # every choice made while the stakes stood at irreversible needs our human's pick of that same option,
                # with a receipt strong enough (n) and verifiable here, already in the log
                for ci in d.get("_all", {}).get("chose", []):
                    then = snap(ci)["decisions"][d["id"]]
                    if then.get("stakes", "reversible") not in stakes:
                        continue
                    ps = pick_strength(then, receipts)
                    if not ps:
                        flag(item, "chose %s with no human pick first" % then["chose"])
                    elif then["human_pick"] != then["chose"]:
                        flag(item, "human picked %s, agents chose %s" % (then["human_pick"], then["chose"]))
                    elif ps["strength"] < n or not ps["verifiable"]:
                        flag(item, "the pick's receipt (%s) is too weak or can't be verified here" % ps["kind"])
            elif kind == "open_too_long" and d.get("stakes", "reversible") in stakes and d.get("status", "open") == "open":
                if (at - d["opened"]).total_seconds() > n * 3600:
                    flag(item, "opened %s" % iso(d["opened"]))
            elif kind == "chose_is_option":
                for a in ("chose", "human_pick"):
                    if d.get(a) and d[a] not in opts:
                        flag(item, "%s=%s" % (a, d[a]))
            elif kind == "cross_family_judge" and d.get("stakes", "reversible") in stakes:
                for o in opts.values():
                    if not o.get("judge_verdict"):
                        continue
                    jb = o.get("judged_by")
                    if not jb:
                        flag("%s/%s" % (item, o["id"]), "judge_verdict=%s without judged_by" % o["judge_verdict"])
                        continue
                    author_fam = family_of(o.get("by"), families)
                    judge_fam = family_of(jb, families)
                    if author_fam and judge_fam and author_fam == judge_fam:
                        flag("%s/%s" % (item, o["id"]),
                             "self-graded: author %s (%s) and judge %s (%s) share a family" % (o.get("by"), author_fam, jb, judge_fam))
            elif kind == "dropped_needs_why" and d.get("stakes", "reversible") in stakes:
                for o in opts.values():
                    if o.get("verdict") == "dropped" and not o.get("result"):
                        flag("%s/%s" % (item, o["id"]), "dropped without result")
    return flags


# ---------------------------------------------------------------- analysis

def pick_event(log, depths, d, many=("where", "evidence")):
    """Compare a person's latest pick with what the agents had chosen by that row, and whether the picked option was
    on the table (explored or saved) in the rows before it. Readiness is unknown when the decision was marked
    reconstructed at the time of the pick."""
    if not d.get("human_pick"):
        return None
    i = d["_last"]["human_pick"]
    then = upto(log, i, many=many)["decisions"][d["id"]]
    prior = upto(log, i, strict=True, many=many)["decisions"][d["id"]]
    agent = then.get("chose")
    o = prior["options"].get(then["human_pick"])
    if then.get("origin") == "reconstructed":
        ready = None
    else:
        ready = bool(o) and (explored(depths, o) or o.get("verdict") == "saved")
    return {"agent": agent, "pick": then["human_pick"], "swap": bool(agent) and agent != then["human_pick"], "ready": ready}



def analyse(state, depths, flags, log, many=("where", "evidence")):
    ds = list(state["decisions"].values())
    events = {d["id"]: pick_event(log, depths, d, many) for d in ds}
    picked = [d for d in ds if events[d["id"]]]
    compared = [d for d in picked if events[d["id"]]["agent"]]
    swaps = [d for d in compared if events[d["id"]]["swap"]]
    nopts = sum(len(d["options"]) for d in ds)
    saved = [(d, o) for d in ds for o in d["options"].values()
             if o.get("verdict") == "saved" and d.get("status") != "closed"]
    by_stakes = {}
    for d in ds:
        s = by_stakes.setdefault(d.get("stakes", "reversible"), {"decisions": 0, "picked": 0, "swaps": 0})
        s["decisions"] += 1
        s["picked"] += 1 if d in compared else 0
        s["swaps"] += 1 if d in swaps else 0
    depth_mix = {k: 0 for k in sorted(depths, key=lambda k: int(depths[k]["rank"]))}
    for d in ds:
        for o in d["options"].values():
            depth_mix[o.get("depth", "named")] += 1
    return {
        "decisions": len(ds), "options": nopts,
        "explored": sum(n_explored(depths, d) for d in ds),
        "avg_options": round(nopts / len(ds), 2) if ds else 0,
        "single_path": sorted({f["item"][5:] for f in flags if f["kind"] == "min_options"}),
        "reconstructed": sum(1 for d in ds if d.get("origin") == "reconstructed"),
        "human_picks": len(picked), "compared": len(compared), "swaps": [d["id"] for d in swaps],
        "swap_rate": round(len(swaps) / len(compared), 2) if compared else None,
        "swaps_ready": [d["id"] for d in swaps if events[d["id"]]["ready"] is True],
        "swaps_not_ready": [d["id"] for d in swaps if events[d["id"]]["ready"] is False],
        "swaps_unknown": [d["id"] for d in swaps if events[d["id"]]["ready"] is None],
        "by_stakes": by_stakes, "depth_mix": depth_mix,
        "saved_waiting": [{"item": "fork:%s/%s" % (d["id"], o["id"]), "label": o.get("label", ""),
                           "revisit_if": o.get("revisit_if", "")} for d, o in saved],
        "incidents": len(state["incidents"]),
        "incidents_single_path": sorted({f["item"] for f in flags if f["kind"] == "incident_single_path"}),
        "flags": {s: sum(1 for f in flags if f["severity"] == s) for s in ("error", "warn", "info")},
    }



def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def public(state):
    """The folded state for people and pages: times as text, the bookkeeping (_first, _last) left out."""
    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items() if k not in ("_first", "_last", "_all", "opened_i", "added_i", "at_i")}
        if isinstance(x, list):
            return [clean(v) for v in x]
        return iso(x) if isinstance(x, dt.datetime) else x
    return clean(state)


def report_md(state, a, flags):
    L = ["# Decision forks: the report", "",
         "Generated by `python forks.py build` from rows/log.csv. Change the rows, not this file.", ""]
    L += ["| | |", "|---|---|",
          "| Decisions | %d (%d reconstructed from notes, so their options may be incomplete) |" % (a["decisions"], a["reconstructed"]),
          "| Options | %d, of which %d explored (tried or further); %.2f per decision |" % (a["options"], a["explored"], a["avg_options"]),
          "| Single-path decisions | %d |" % len(a["single_path"]),
          "| A person's pick recorded | %d, %d of them after an agent choice to compare with |" % (a["human_picks"], a["compared"]),
          "| Person chose differently | %d%s |" % (len(a["swaps"]), "" if a["swap_rate"] is None else " (swap rate %d%% of %d compared)" % (round(100 * a["swap_rate"]), a["compared"])),
          "| ...their pick was already on the table, explored or saved | %d yes, %d no, %d unknown (reconstructed) |" % (len(a["swaps_ready"]), len(a["swaps_not_ready"]), len(a["swaps_unknown"])),
          "| Incidents | %d, %d traced to a single-path decision |" % (a["incidents"], len(a["incidents_single_path"])),
          "| Flags | %d error, %d warn, %d info |" % (a["flags"]["error"], a["flags"]["warn"], a["flags"]["info"]), ""]
    L += ["## Where people pick differently", "", "| Stakes | Decisions | Pick compared with a choice | Swaps |", "|---|---|---|---|"]
    for s, v in sorted(a["by_stakes"].items()):
        L.append("| %s | %d | %d | %d |" % (s, v["decisions"], v["picked"], v["swaps"]))
    L += ["", "## Saved options waiting", ""]
    for s in a["saved_waiting"] or []:
        L.append("- `%s` %s. Reach for it if: %s" % (s["item"], s["label"], s["revisit_if"] or "(not said)"))
    if not a["saved_waiting"]:
        L.append("None.")
    L += ["", "## Decisions", ""]
    for d in sorted(state["decisions"].values(), key=lambda d: d["opened"]):
        L.append("### fork:%s — %s" % (d["id"], d.get("ask", "")))
        meta = [d.get("stakes", "reversible"), d.get("status", "open"), d.get("origin", "live")]
        if d.get("where"):
            meta.append("where: " + ", ".join(d["where"]))
        L += ["", "_" + " · ".join(meta) + "_", ""]
        for o in d["options"].values():
            mark = []
            if d.get("chose") == o["id"]:
                mark.append("**ran with**")
            if d.get("human_pick") == o["id"]:
                mark.append("**person's pick**")
            ev = (" (" + ", ".join(o["evidence"]) + ")") if o.get("evidence") else ""
            L.append("- `%s` %s — %s, %s%s%s%s" % (
                o["id"], o.get("label", ""), o.get("depth", "named"), o.get("verdict", "undecided"),
                (" " + " ".join(mark)) if mark else "", ev,
                (". " + o["result"]) if o.get("result") else ""))
        if d.get("why"):
            L.append("\nWhy: " + d["why"])
        if d.get("human_why"):
            L.append("\nThe person (%s, receipt %s): %s" % (d.get("picked_by", "?"), d.get("pick_receipt", "none"), d["human_why"]))
        if d.get("note"):
            L.append("\nNote: " + d["note"])
        L.append("")
    L += ["## Flags", ""]
    for f in flags:
        L.append("- %s %s `%s`: %s%s" % (f["severity"], f["check"], f["item"], f["says"],
                                         (" (" + f["detail"] + ")") if f["detail"] else ""))
    if not flags:
        L.append("None.")
    return "\n".join(L) + "\n"


def wide(state):
    """Spreadsheet-friendly views (one row per decision, one per option). Generated; the log stays the source."""
    def table(head, rows):
        f = io.StringIO()
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        for r in rows:
            w.writerow([("; ".join(r.get(h, [])) if isinstance(r.get(h), list) else r.get(h, "")) for h in head])
        return f.getvalue()
    ds = sorted(state["decisions"].values(), key=lambda d: (d["opened"], d["id"]))
    dh = ["id", "ask", "stakes", "area", "status", "origin", "seal", "chose", "why", "human_pick", "picked_by", "pick_receipt", "human_why", "note", "where", "opened", "by"]
    oh = ["decision", "id", "label", "depth", "verdict", "revisit_if", "result", "evidence", "minutes", "judged_by", "judge_verdict", "judge_evidence", "added", "by"]
    opts = [dict(o, decision=d["id"]) for d in ds for o in d["options"].values()]
    return {"views/decisions.csv": table(dh, ds), "views/options.csv": table(oh, opts)}


def page(state, a, flags, depths, checks):
    data = {"decisions": state["decisions"], "incidents": state["incidents"], "analysis": a,
            "flags": flags, "depths": depths, "checks": checks}
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        tpl = f.read()
    return pagekit.fill(tpl, {"/*DATA*/null": pagekit.js(data, sort_keys=True, ensure_ascii=False)}, "page.html")


def build(rows=ROWS, at=None, write=True):
    at = at or now()
    attrs, depths, checks = load_rules(rows)
    many = many_attrs(attrs)
    log = load_log(rows)
    check_log(log)
    check_seals(log, load_seals(rows))
    if write:
        seal(rows)
    state = fold(log, many)
    flags = run_checks(log, depths, checks, at, many, load_receipts(rows), load_families(rows))
    a = analyse(state, depths, flags, log, many)
    shown = public(state)
    out = {"views/report.md": report_md(shown, a, flags), "index.html": page(shown, a, flags, depths, checks)}
    out.update(wide(shown))
    out["views/built-at.txt"] = at + "\n"  # the time K9 measured against, so a rebuild is reproducible
    if write:
        os.makedirs(os.path.join(HERE, "views"), exist_ok=True)
        for p, text in out.items():
            with open(os.path.join(HERE, p), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    return state, a, flags, out


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", default=ROWS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, *pos, **opts):
        p = sub.add_parser(name)
        for x in pos:
            p.add_argument(x)
        for o in opts:
            p.add_argument("--" + o.replace("_", "-"), dest=o, action="append" if o in ("where", "evidence") else None)
        p.add_argument("--by", default=os.environ.get("DERPY_WRITER", ""))
        p.add_argument("--at", default=None)
        return p

    cmd("open", "decision", ask=1, where=1, area=1, stakes=1, origin=1, seal=1)
    cmd("option", "decision", "option", label=1, depth=1, evidence=1, result=1, minutes=1, verdict=1, revisit_if=1)
    cmd("judge", "decision", "option", verdict=1, evidence=1)
    cmd("choose", "decision", "option", why=1)
    cmd("prefer", "decision", "option", why=1, picked_by=1, receipt=1)
    cmd("set", "item", "attr", "value")
    cmd("incident", "incident", says=1, decision=1, found_by=1)
    c = sub.add_parser("check")
    c.add_argument("--strict", action="store_true")
    c.add_argument("--at", default=None)
    sub.add_parser("report")
    ao = sub.add_parser("append-only")
    ao.add_argument("--base", required=True, help="the log.csv as committed on the base branch")
    ao.add_argument("--base-seals", help="the seals.csv as committed on the base branch")
    b = sub.add_parser("build")
    b.add_argument("--at", default=None)
    args = ap.parse_args(argv)

    if args.cmd == "append-only":
        try:
            log = load_log(args.rows)
            check_append_only(read_csv(args.base) if os.path.getsize(args.base) else [], log)
            seals = load_seals(args.rows)
            if args.base_seals and os.path.getsize(args.base_seals):
                old = read_csv(args.base_seals)
                if seals[:len(old)] != old:
                    raise Refused("seals.csv: committed seals moved, changed or went")
            check_seals(log, seals)
        except Refused as e:
            print("refused: %s" % e, file=sys.stderr)
            return 2
        print("append-only: ok")
        return 0
    if args.cmd in ("check", "report", "build"):
        try:
            state, a, flags, out = build(args.rows, getattr(args, "at", None), write=args.cmd == "build")
        except (Refused, ValueError) as e:
            print("refused: %s" % e, file=sys.stderr)
            return 2
        if args.cmd == "report":
            sys.stdout.write(out["views/report.md"])
            return 0
        for f in flags:
            print("%-5s %-4s %-40s %s %s" % (f["severity"], f["check"], f["item"], f["says"], f["detail"]))
        print("%d decisions, %d options, %d flags" % (a["decisions"], a["options"], len(flags)))
        bad = [f for f in flags if f["severity"] == "error" or (getattr(args, "strict", False) and f["severity"] == "warn")]
        return 1 if bad and args.cmd == "check" else 0

    at = args.at or now()
    rows = []

    def add(item, attr, value):
        if value is None:
            return
        for v in (value if isinstance(value, list) else [value]):
            rows.append({"at": at, "by": args.by, "item": item, "attr": attr, "value": v})

    if args.cmd == "open":
        it = "fork:" + args.decision
        for a in ("ask", "where", "area", "stakes", "origin", "seal"):
            add(it, a, getattr(args, a))
        add(it, "status", "open")
    elif args.cmd == "option":
        it = "fork:%s/%s" % (args.decision, args.option)
        for a in ("label", "depth", "evidence", "result", "minutes", "verdict", "revisit_if"):
            add(it, a, getattr(args, a))
    elif args.cmd == "judge":
        it = "fork:%s/%s" % (args.decision, args.option)
        add(it, "judged_by", args.by)
        add(it, "judge_verdict", args.verdict)
        add(it, "judge_evidence", args.evidence)
    elif args.cmd == "choose":
        add("fork:" + args.decision, "chose", args.option)
        add("fork:" + args.decision, "why", args.why)
        add("fork:" + args.decision, "status", "chosen")
        add("fork:%s/%s" % (args.decision, args.option), "verdict", "chosen")
    elif args.cmd == "prefer":
        add("fork:" + args.decision, "picked_by", args.picked_by)
        add("fork:" + args.decision, "pick_receipt", args.receipt)
        add("fork:" + args.decision, "human_pick", args.option)
        add("fork:" + args.decision, "human_why", args.why)
    elif args.cmd == "set":
        add(args.item, args.attr, args.value)
    elif args.cmd == "incident":
        it = "incident:" + args.incident
        for a in ("says", "decision", "found_by"):
            add(it, a, getattr(args, a))
    try:
        n = append(rows, args.rows)
    except Refused as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    print("%d row(s) written" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
