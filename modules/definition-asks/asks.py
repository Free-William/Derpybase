#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The definition asks: neutral conflicting rows, saved decision rows, and reruns when new interpretations arrive.

Data-first engine for Bounty B20 (Top 15 #3, adapted from EX-132 / Who counts and EX-133):
  - All asks, entities, events, declarative interpretations, hold controls, and append-only decisions live in rows/*.csv.
  - Evaluates interpretations in both Python and SQLite and cross-checks exact agreement.
  - Presents conflicting rows with NO preferred answer (every case starts unanswered; Unsure keeps the question open).
  - Computes minimal separating panels and hold-out checks from the rows automatically.
  - Supports adaptive pivot-on-unsure (folding in the winning B20 fork): when a reviewer marks a panel case Unsure,
    checks whether another conflicting row (e.g. Dee) can still separate the remaining rules without forcing a guess.
  - Saves reviewer picks as append-only rows in rows/decisions.csv and reruns them when a new interpretation arrives,
    reopening ONLY when the new interpretation collides with prior answers and asking only the minimal new witness.

Usage:
  python modules/definition-asks/asks.py inspect [--ask came-twice-may] [--rev 1]
  python modules/definition-asks/asks.py decide --ask came-twice-may --rev 1 --by reviewer --answer Bo=exclude --answer Cy=exclude --holdout Dee=include [--write]
  python modules/definition-asks/asks.py rerun --decision dec-001 --rev 2 [--by reviewer] [--answer Fay=exclude] [--write]
  python modules/definition-asks/asks.py check
  python modules/definition-asks/asks.py fork-bench [--write]
  python modules/definition-asks/asks.py build [--out index.html]

Standard library only.
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import sqlite3
import sys
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS_DIR = os.path.join(HERE, "rows")
PAGEKIT_DIR = os.path.join(ROOT, "semantic-layer", "ux", "pagekit")
if PAGEKIT_DIR not in sys.path:
    sys.path.insert(0, PAGEKIT_DIR)
import pagekit  # noqa: E402

VALID_GRAINS = ("visits", "days")
VALID_COMPARISONS = ("exactly", "at_least")
VALID_ANSWERS = ("include", "exclude", "unsure")
VALID_DECISION_STATUS = ("settled", "open", "reopened", "none_fit", "no_match")

DECISION_FIELDS = (
    "decision_id", "at", "by", "ask_id", "revision", "supersedes",
    "answers_json", "status", "chosen_rule_id", "compatible_rules",
    "contact_list", "contact_count", "holdout_case", "holdout_ok",
    "reopen_witness", "note", "spec_sha256",
)

FORK_TRIAL_FIELDS = (
    "trial_id", "ask_id", "revision", "scenario", "answers_json",
    "static_panel_status", "static_remaining", "adaptive_status",
    "adaptive_remaining", "adaptive_pivot_case", "resolved_by_pivot",
)


class HoldError(ValueError):
    """Raised when an input, specification, or coverage invariant fails (hold, never guess)."""
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_obj(obj):
    return hashlib.sha256(wire(obj).encode("utf-8")).hexdigest()


def parse_iso_date(text, ctx="date"):
    if not isinstance(text, str) or not text:
        raise HoldError("bad_date", f"{ctx}: missing date")
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise HoldError("bad_date", f"{ctx}: invalid ISO date {text!r}") from exc
    if parsed.isoformat() != text:
        raise HoldError("bad_date", f"{ctx}: non-canonical ISO date {text!r}")
    return parsed


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def load_store(rows_dir=None):
    rows_dir = rows_dir or ROWS_DIR
    store = {
        "asks": read_csv(os.path.join(rows_dir, "asks.csv")),
        "entities": read_csv(os.path.join(rows_dir, "entities.csv")),
        "events": read_csv(os.path.join(rows_dir, "events.csv")),
        "interpretations": read_csv(os.path.join(rows_dir, "interpretations.csv")),
        "decisions": read_csv(os.path.join(rows_dir, "decisions.csv"))
        if os.path.exists(os.path.join(rows_dir, "decisions.csv")) else [],
        "holds": read_csv(os.path.join(rows_dir, "holds.csv"))
        if os.path.exists(os.path.join(rows_dir, "holds.csv")) else [],
        "fork_trials": read_csv(os.path.join(rows_dir, "fork_trials.csv"))
        if os.path.exists(os.path.join(rows_dir, "fork_trials.csv")) else [],
    }
    validate_store(store)
    return store


def validate_rule(rule):
    rid = rule.get("rule_id", "")
    if not rid:
        raise HoldError("bad_rule", "rule_id is required")
    if rule.get("grain") not in VALID_GRAINS:
        raise HoldError("bad_rule", f"{rid}: grain {rule.get('grain')!r} must be in {VALID_GRAINS}")
    if rule.get("comparison") not in VALID_COMPARISONS:
        raise HoldError("bad_rule", f"{rid}: comparison {rule.get('comparison')!r} must be in {VALID_COMPARISONS}")
    try:
        thr = int(rule.get("threshold", ""))
    except ValueError as exc:
        raise HoldError("bad_rule", f"{rid}: threshold must be an integer") from exc
    if thr < 1:
        raise HoldError("bad_rule", f"{rid}: threshold must be >= 1")
    for flag in ("consecutive_only", "exclude_weekends"):
        if str(rule.get(flag, "0")) not in ("0", "1"):
            raise HoldError("bad_rule", f"{rid}: {flag} must be 0 or 1")
    if str(rule.get("consecutive_only", "0")) == "1" and rule.get("grain") != "days":
        raise HoldError("bad_rule", f"{rid}: consecutive_only requires grain=days")
    return {
        "ask_id": rule.get("ask_id", ""),
        "rule_id": rid,
        "label": rule.get("label", rid),
        "grain": rule["grain"],
        "comparison": rule["comparison"],
        "threshold": thr,
        "consecutive_only": int(rule.get("consecutive_only", "0")),
        "layer_filter": rule.get("layer_filter", ""),
        "exclude_weekends": int(rule.get("exclude_weekends", "0")),
        "arrived_rev": int(rule.get("arrived_rev", "1")),
        "origin": rule.get("origin", ""),
        "plain_english": rule.get("plain_english", ""),
    }


def validate_store(store):
    asks = {}
    for a in store["asks"]:
        aid = a.get("ask_id", "")
        if not aid or aid in asks:
            raise HoldError("bad_ask", f"missing or duplicate ask_id {aid!r}")
        start = parse_iso_date(a.get("window_start", ""), f"{aid}.window_start")
        stop = parse_iso_date(a.get("window_stop_exclusive", ""), f"{aid}.window_stop_exclusive")
        if not (start < stop):
            raise HoldError("bad_window", f"{aid}: window_start must precede window_stop_exclusive")
        if str(a.get("complete_register", "")) != "1":
            raise HoldError("coverage_unknown", f"{aid}: register coverage is not confirmed complete")
        asks[aid] = a

    entities_by_ask = {aid: set() for aid in asks}
    for e in store["entities"]:
        aid, eid = e.get("ask_id", ""), e.get("entity_id", "")
        if aid not in asks:
            raise HoldError("unknown_ask", f"entity {eid!r} references unknown ask {aid!r}")
        if not eid or eid in entities_by_ask[aid]:
            raise HoldError("bad_entity", f"{aid}: missing or duplicate entity_id {eid!r}")
        entities_by_ask[aid].add(eid)

    seen_events = set()
    for ev in store["events"]:
        aid, eid, vid = ev.get("ask_id", ""), ev.get("entity_id", ""), ev.get("event_id", "")
        if aid not in asks:
            raise HoldError("unknown_ask", f"event {vid!r} references unknown ask {aid!r}")
        if eid not in entities_by_ask[aid]:
            raise HoldError("unknown_entity", f"{aid}: event {vid!r} references unlisted entity {eid!r}")
        if not vid:
            raise HoldError("bad_event_key", f"{aid}/{eid}: empty event_id")
        key = (aid, eid, vid)
        if key in seen_events:
            raise HoldError("duplicate_event_key", f"{aid}: duplicate (entity_id, event_id) = ({eid!r}, {vid!r})")
        seen_events.add(key)
        parse_iso_date(ev.get("event_date", ""), f"{aid}/{eid}/{vid}")

    seen_rules = set()
    for r in store["interpretations"]:
        vr = validate_rule(r)
        aid = vr["ask_id"]
        if aid not in asks:
            raise HoldError("unknown_ask", f"rule {vr['rule_id']!r} references unknown ask {aid!r}")
        if (aid, vr["rule_id"]) in seen_rules:
            raise HoldError("duplicate_rule", f"{aid}: duplicate rule_id {vr['rule_id']!r}")
        seen_rules.add((aid, vr["rule_id"]))

    seen_decs = set()
    for d in store["decisions"]:
        did = d.get("decision_id", "")
        if not did or did in seen_decs:
            raise HoldError("bad_decision", f"missing or duplicate decision_id {did!r}")
        seen_decs.add(did)
        if d.get("ask_id") not in asks:
            raise HoldError("unknown_ask", f"decision {did} references unknown ask {d.get('ask_id')!r}")
        if d.get("status") not in VALID_DECISION_STATUS:
            raise HoldError("bad_decision", f"decision {did} has invalid status {d.get('status')!r}")
        try:
            ans = json.loads(d.get("answers_json") or "{}")
        except json.JSONDecodeError as exc:
            raise HoldError("bad_decision", f"decision {did} has invalid answers_json") from exc
        for k, v in ans.items():
            if v not in VALID_ANSWERS:
                raise HoldError("bad_decision", f"decision {did}: invalid answer {v!r} for {k!r}")


def slice_revision(store, ask_id, revision, extra_rules=None, extra_entities=None, extra_events=None):
    ask = next((a for a in store["asks"] if a["ask_id"] == ask_id), None)
    if ask is None:
        raise HoldError("missing_spec", f"unknown ask_id {ask_id!r}")
    if str(ask.get("complete_register", "")) != "1":
        raise HoldError("coverage_unknown", f"{ask_id}: complete register required")
    rev = int(revision)
    entities = [e for e in store["entities"] if e["ask_id"] == ask_id and int(e["arrived_rev"]) <= rev]
    if extra_entities:
        entities = entities + list(extra_entities)
    entity_ids = {e["entity_id"] for e in entities}
    events = [ev for ev in store["events"] if ev["ask_id"] == ask_id and int(ev["arrived_rev"]) <= rev]
    if extra_events:
        events = events + list(extra_events)
    seen = set()
    for ev in events:
        if ev["entity_id"] not in entity_ids:
            raise HoldError("unknown_entity", f"event references unlisted entity {ev['entity_id']!r}")
        k = (ev["entity_id"], ev["event_id"])
        if not ev.get("event_id") or k in seen:
            raise HoldError("duplicate_event_key", f"duplicate or empty key {k!r}")
        seen.add(k)
        parse_iso_date(ev["event_date"], f"{ask_id}/{ev['entity_id']}/{ev['event_id']}")
    rules = [
        validate_rule(r)
        for r in store["interpretations"]
        if r["ask_id"] == ask_id and int(r["arrived_rev"]) <= rev
    ]
    if extra_rules:
        for r in extra_rules:
            vr = validate_rule(dict(r, ask_id=ask_id))
            if any(x["rule_id"] == vr["rule_id"] for x in rules):
                raise HoldError("duplicate_rule", f"rule_id {vr['rule_id']!r} already exists")
            rules.append(vr)
    # Neutral alphabetical order by rule_id so no rule is visually privileged by position.
    rules.sort(key=lambda r: r["rule_id"])
    spec_obj = {
        "ask_id": ask_id,
        "revision": rev,
        "window_start": ask["window_start"],
        "window_stop_exclusive": ask["window_stop_exclusive"],
        "coverage_rule": ask["coverage_rule"],
        "rules": [
            {k: r[k] for k in ("rule_id", "grain", "comparison", "threshold",
                               "consecutive_only", "layer_filter", "exclude_weekends")}
            for r in rules
        ],
    }
    return ask, entities, events, rules, sha256_obj(spec_obj)


def _max_consecutive_run(sorted_dates):
    if not sorted_dates:
        return 0
    best = 1
    cur = 1
    for i in range(1, len(sorted_dates)):
        if (sorted_dates[i] - sorted_dates[i - 1]).days == 1:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 1
    return best


def evaluate_python(ask, entities, events, rule):
    """Pure-Python evaluation of one declarative interpretation row."""
    start = ask["window_start"]
    stop = ask["window_stop_exclusive"]
    layer_filter = rule["layer_filter"]
    grain = rule["grain"]
    comp = rule["comparison"]
    thr = rule["threshold"]
    consec = bool(rule["consecutive_only"])
    no_wknd = bool(rule["exclude_weekends"])

    buckets = {e["entity_id"]: set() for e in entities}
    for ev in events:
        d = ev["event_date"]
        if not (start <= d < stop):
            continue
        if layer_filter and ev.get("layer", "") != layer_filter:
            continue
        if no_wknd and date.fromisoformat(d).weekday() >= 5:
            continue
        buckets[ev["entity_id"]].add(ev["event_id"] if grain == "visits" else d)

    out = set()
    for eid, vals in buckets.items():
        if consec:
            days = sorted(date.fromisoformat(d) for d in vals)
            run = _max_consecutive_run(days)
            if comp == "exactly":
                ok = len(days) == thr and run == thr
            else:
                ok = run >= thr
        else:
            n = len(vals)
            ok = (n == thr) if comp == "exactly" else (n >= thr)
        if ok:
            out.add(eid)
    return sorted(out)


def evaluate_sqlite(ask, entities, events, rule, conn=None):
    """Independent SQLite evaluation of the same declarative interpretation row."""
    own = conn is None
    if own:
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE events(entity_id TEXT, event_id TEXT, event_date TEXT, layer TEXT)")
    else:
        conn.execute("DELETE FROM events")
    conn.executemany(
        "INSERT INTO events(entity_id, event_id, event_date, layer) VALUES (?, ?, ?, ?)",
        [(ev["entity_id"], ev["event_id"], ev["event_date"], ev.get("layer", "")) for ev in events],
    )
    where = ["event_date >= ?", "event_date < ?"]
    params = [ask["window_start"], ask["window_stop_exclusive"]]
    if rule["layer_filter"]:
        where.append("layer = ?")
        params.append(rule["layer_filter"])
    if rule["exclude_weekends"]:
        where.append("CAST(strftime('%w', event_date) AS INTEGER) NOT IN (0, 6)")
    wsql = " AND ".join(where)

    if rule["consecutive_only"]:
        sql = f"""
            WITH distinct_days AS (
                SELECT DISTINCT entity_id, event_date,
                       CAST(julianday(event_date) AS INTEGER) AS jd
                FROM events
                WHERE {wsql}
            ),
            numbered AS (
                SELECT entity_id, jd,
                       jd - ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY jd) AS grp,
                       COUNT(*) OVER (PARTITION BY entity_id) AS total_days
                FROM distinct_days
            ),
            runs AS (
                SELECT entity_id, total_days, COUNT(*) AS run_len
                FROM numbered
                GROUP BY entity_id, total_days, grp
            ),
            best AS (
                SELECT entity_id, MAX(total_days) AS total_days, MAX(run_len) AS max_run
                FROM runs
                GROUP BY entity_id
            )
            SELECT entity_id FROM best
            WHERE {'total_days = ? AND max_run = ?' if rule['comparison'] == 'exactly' else 'max_run >= ?'}
        """
        qparams = params + ([rule["threshold"], rule["threshold"]] if rule["comparison"] == "exactly" else [rule["threshold"]])
    else:
        col = "event_id" if rule["grain"] == "visits" else "event_date"
        op = "=" if rule["comparison"] == "exactly" else ">="
        sql = f"""
            SELECT entity_id FROM events
            WHERE {wsql}
            GROUP BY entity_id
            HAVING COUNT(DISTINCT {col}) {op} ?
        """
        qparams = params + [rule["threshold"]]

    result = sorted(row[0] for row in conn.execute(sql, qparams))
    if own:
        conn.close()
    return result


def evaluate_all(ask, entities, events, rules, verify_sqlite=True):
    """Evaluate every active interpretation; assert Python == SQLite agreement."""
    out = {}
    conn = None
    if verify_sqlite:
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE events(entity_id TEXT, event_id TEXT, event_date TEXT, layer TEXT)")
    try:
        for r in rules:
            py_res = evaluate_python(ask, entities, events, r)
            if verify_sqlite:
                sq_res = evaluate_sqlite(ask, entities, events, r, conn=conn)
                if py_res != sq_res:
                    raise AssertionError(f"Python/SQLite mismatch on {r['rule_id']}: {py_res} != {sq_res}")
            out[r["rule_id"]] = py_res
    finally:
        if conn is not None:
            conn.close()
    return out


def find_minimal_panels(rule_members, candidate_entities):
    """Return all smallest subsets of candidate_entities that uniquely separate every rule."""
    rids = sorted(rule_members.keys())
    if len(rids) <= 1:
        return [[]]
    cands = list(candidate_entities)
    for size in range(1, len(cands) + 1):
        panels = []
        for panel in itertools.combinations(cands, size):
            sigs = {tuple(e in rule_members[r] for e in panel) for r in rids}
            if len(sigs) == len(rids):
                panels.append(list(panel))
        if panels:
            return panels
    return []


def find_equal_total_swaps(rule_members):
    """Detect pairs of rules with equal counts but different contact lists."""
    swaps = []
    for r1, r2 in itertools.combinations(sorted(rule_members.keys()), 2):
        s1, s2 = set(rule_members[r1]), set(rule_members[r2])
        if len(s1) == len(s2) and s1 != s2:
            swaps.append({
                "rule_a": r1,
                "rule_b": r2,
                "count": len(s1),
                "only_a": sorted(s1 - s2),
                "only_b": sorted(s2 - s1),
                "shared": sorted(s1 & s2),
            })
    return swaps


def distinguish_pair(rule_a, rule_b, ask, dates=None):
    """Construct the smallest synthetic single-entity history distinguishing two interpretations."""
    dates = dates or ["2026-04-30", "2026-05-01", "2026-05-02", "2026-05-03", "2026-05-31", "2026-06-01"]
    entities = [{"entity_id": "witness"}]
    layers = sorted({x for x in (rule_a["layer_filter"], rule_b["layer_filter"]) if x} or {"register"})
    for k in range(1, 5):
        for combo in itertools.combinations_with_replacement(list(itertools.product(dates, layers)), k):
            events = [
                {"entity_id": "witness", "event_id": str(i), "event_date": d, "layer": ly}
                for i, (d, ly) in enumerate(combo)
            ]
            in_a = "witness" in evaluate_python(ask, entities, events, rule_a)
            in_b = "witness" in evaluate_python(ask, entities, events, rule_b)
            if in_a != in_b:
                return {
                    "dates": [d for d, _ in combo],
                    "layers": [ly for _, ly in combo],
                    "in_a": in_a,
                    "in_b": in_b,
                }
    return None


def analyze_revision(store, ask_id, revision, extra_rules=None, extra_entities=None, extra_events=None):
    """Full neutral analysis of an ask at a given revision (never selects a preferred answer)."""
    ask, entities, events, rules, spec_sha = slice_revision(
        store, ask_id, revision, extra_rules=extra_rules,
        extra_entities=extra_entities, extra_events=extra_events,
    )
    members = evaluate_all(ask, entities, events, rules, verify_sqlite=True)
    all_ids = [e["entity_id"] for e in entities]
    sets = [set(members[r["rule_id"]]) for r in rules]
    always_in = sorted(set.intersection(*sets)) if sets else []
    possible = set.union(*sets) if sets else set()
    never_in = sorted(set(all_ids) - possible)
    depends = [eid for eid in all_ids if eid in possible and eid not in always_in]
    panels = find_minimal_panels(members, depends)
    primary_panel = panels[0] if panels else []
    holdout_cases = [eid for eid in depends if eid not in primary_panel]
    swaps = find_equal_total_swaps(members)
    return {
        "ask": ask,
        "revision": int(revision),
        "spec_sha256": spec_sha,
        "preferred_rule": None,  # Invariant: no pre-selected or preferred answer
        "entities": entities,
        "events": events,
        "rules": rules,
        "members": members,
        "partition": {
            "always_in": always_in,
            "never_in": never_in,
            "depends": depends,
        },
        "minimal_panels": panels,
        "primary_panel": primary_panel,
        "holdout_cases": holdout_cases,
        "equal_total_swaps": swaps,
    }


def _split_score(entity_id, members, compatible_ids):
    """Information-gain balance score: higher when an entity splits compatible rules closest to 50/50."""
    n = len(compatible_ids)
    if n <= 1:
        return 0.0
    k = sum(1 for r in compatible_ids if entity_id in members[r])
    if k == 0 or k == n:
        return 0.0
    p = k / n
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def resolve_answers(analysis, answers, none_fit=False):
    """Filter candidate rules by reviewer answers; compute adaptive pivot when Unsure stalls a panel."""
    answers = dict(answers or {})
    for k, v in answers.items():
        if v not in VALID_ANSWERS:
            raise HoldError("bad_answer", f"invalid answer {v!r} for {k!r}")

    members = analysis["members"]
    all_rids = [r["rule_id"] for r in analysis["rules"]]
    compatible = []
    eliminated = {}

    if not none_fit:
        for rid in all_rids:
            reasons = []
            for eid, verdict in sorted(answers.items()):
                if verdict == "unsure":
                    continue
                is_in = eid in members[rid]
                if verdict == "include" and not is_in:
                    reasons.append(f"excludes {eid}")
                elif verdict == "exclude" and is_in:
                    reasons.append(f"includes {eid}")
            if reasons:
                eliminated[rid] = reasons
            else:
                compatible.append(rid)
    else:
        for rid in all_rids:
            eliminated[rid] = ["reviewer indicated none of the listed rules fit"]

    all_ids = [e["entity_id"] for e in analysis["entities"]]
    if compatible:
        sets = [set(members[r]) for r in compatible]
        certain_in = sorted(set.intersection(*sets))
        possible = set.union(*sets)
        certain_out = sorted(set(all_ids) - possible)
        still_depends = [eid for eid in all_ids if eid in possible and eid not in certain_in]
    else:
        certain_in, certain_out, still_depends = [], [], []

    if none_fit or not compatible:
        status = "none_fit"
        chosen_rule_id = ""
    elif len(compatible) == 1:
        status = "settled"
        chosen_rule_id = compatible[0]
    else:
        status = "open"
        chosen_rule_id = ""

    # Rank remaining unanswered entities that still separate the remaining compatible rules.
    unanswered_splitters = []
    unsure_ids = {eid for eid, v in answers.items() if v == "unsure"}
    for eid in still_depends:
        if eid in answers:
            continue
        score = _split_score(eid, members, compatible)
        if score > 0:
            unanswered_splitters.append((score, eid))
    unanswered_splitters.sort(key=lambda t: (-t[0], t[1]))
    next_cases = [eid for _, eid in unanswered_splitters]

    # Adaptive pivot-on-unsure: if any primary panel case was marked Unsure, surface a non-panel splitter (e.g. Dee).
    primary_set = set(analysis["primary_panel"])
    panel_unsure = sorted(eid for eid in unsure_ids if eid in primary_set)
    pivot_cases = [eid for eid in next_cases if eid not in primary_set] if panel_unsure else []
    blocked_on_unsure = bool(status == "open" and not next_cases and unsure_ids)

    # Hold-out predictions when settled (cases outside answered set that were in depends).
    holdout_predictions = {}
    if status == "settled":
        for eid in analysis["holdout_cases"]:
            if eid not in answers:
                holdout_predictions[eid] = "include" if eid in members[chosen_rule_id] else "exclude"

    return {
        "status": status,
        "chosen_rule_id": chosen_rule_id,
        "compatible_rules": compatible,
        "eliminated": eliminated,
        "certain_in": certain_in,
        "certain_out": certain_out,
        "still_depends": still_depends,
        "next_separating_cases": next_cases,
        "panel_unsure": panel_unsure,
        "pivot_cases": pivot_cases,
        "blocked_on_unsure": blocked_on_unsure,
        "holdout_predictions": holdout_predictions,
        "contact_list": members[chosen_rule_id] if chosen_rule_id else [],
        "contact_count": len(members[chosen_rule_id]) if chosen_rule_id else None,
    }


def build_decision_row(store, ask_id, revision, by, answers, holdout_case="", holdout_ok="",
                       supersedes="", reopen_witness="", note="", none_fit=False,
                       at=None, decision_id=None, extra_rules=None):
    analysis = analyze_revision(store, ask_id, revision, extra_rules=extra_rules)
    res = resolve_answers(analysis, answers, none_fit=none_fit)
    existing_ids = {d["decision_id"] for d in store["decisions"]}
    if not decision_id:
        n = len(existing_ids) + 1
        while f"dec-{n:03d}" in existing_ids:
            n += 1
        decision_id = f"dec-{n:03d}"
    at = at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "decision_id": decision_id,
        "at": at,
        "by": by,
        "ask_id": ask_id,
        "revision": str(int(revision)),
        "supersedes": supersedes,
        "answers_json": wire(answers),
        "status": "no_match" if res["status"] == "none_fit" and not none_fit else res["status"],
        "chosen_rule_id": res["chosen_rule_id"],
        "compatible_rules": "|".join(res["compatible_rules"]),
        "contact_list": "|".join(res["contact_list"]),
        "contact_count": "" if res["contact_count"] is None else str(res["contact_count"]),
        "holdout_case": holdout_case,
        "holdout_ok": holdout_ok,
        "reopen_witness": reopen_witness,
        "note": note,
        "spec_sha256": analysis["spec_sha256"],
    }


def rerun_decision(store, prior_decision, target_rev, extra_rules=None, new_answers=None, reconsider=False):
    """Replay a saved decision row when a new interpretation arrives; reopen only on collision."""
    ask_id = prior_decision["ask_id"]
    prior_answers = json.loads(prior_decision.get("answers_json") or "{}")
    prior_contacts = [x for x in (prior_decision.get("contact_list") or "").split("|") if x]
    prior_rule = prior_decision.get("chosen_rule_id", "")

    analysis_new = analyze_revision(store, ask_id, target_rev, extra_rules=extra_rules)
    # Legacy none_fit rows cannot distinguish rejection from an empty candidate set.
    held = prior_decision["status"] == "none_fit" and not reconsider
    replay_before = resolve_answers(analysis_new, prior_answers, none_fit=held)

    # Determine whether the saved decision collided with the newly arrived interpretation(s).
    if held:
        rerun_state = "awaiting_reconsideration"
        witness = ""
        synthetic_witness = None
    elif replay_before["status"] == "open":
        rerun_state = "reopened_by_new_interpretation"
        witness = replay_before["next_separating_cases"][0] if replay_before["next_separating_cases"] else ""
        # If no existing row separates the remaining rules, synthesize a witness automatically.
        synthetic_witness = None
        if not witness and len(replay_before["compatible_rules"]) >= 2:
            rmap = {r["rule_id"]: r for r in analysis_new["rules"]}
            ra = rmap[replay_before["compatible_rules"][0]]
            rb = rmap[replay_before["compatible_rules"][1]]
            synthetic_witness = distinguish_pair(ra, rb, analysis_new["ask"])
    elif replay_before["status"] == "settled":
        new_contacts = replay_before["contact_list"]
        if new_contacts == prior_contacts and replay_before["chosen_rule_id"] == prior_rule:
            rerun_state = "still_settled_unchanged"
        else:
            rerun_state = "still_settled_membership_changed"
        witness = ""
        synthetic_witness = None
    else:
        rerun_state = "invalidated_no_match"
        witness = ""
        synthetic_witness = None

    merged_answers = dict(prior_answers)
    if new_answers:
        merged_answers.update(new_answers)
    replay_after = resolve_answers(analysis_new, merged_answers, none_fit=held)

    after_contacts = replay_after["contact_list"]
    added = sorted(set(after_contacts) - set(prior_contacts)) if after_contacts else []
    removed = sorted(set(prior_contacts) - set(after_contacts)) if after_contacts else []
    equal_total_swap = bool(
        prior_contacts and after_contacts
        and len(prior_contacts) == len(after_contacts)
        and set(prior_contacts) != set(after_contacts)
    )

    return {
        "ask_id": ask_id,
        "prior_decision_id": prior_decision["decision_id"],
        "prior_revision": int(prior_decision["revision"]),
        "target_revision": int(target_rev),
        "prior_rule": prior_rule,
        "prior_contacts": prior_contacts,
        "prior_answers": prior_answers,
        "rerun_state": rerun_state,
        "requires_reconsideration": held,
        "candidates_for_review": resolve_answers(analysis_new, merged_answers)["compatible_rules"] if held else [],
        "reopen_witness": witness,
        "synthetic_witness": synthetic_witness,
        "replay_before_new_answer": replay_before,
        "merged_answers": merged_answers,
        "replay_after_new_answer": replay_after,
        "diff": {
            "added": added,
            "removed": removed,
            "unchanged": sorted(set(prior_contacts) & set(after_contacts)) if after_contacts else [],
            "count_before": len(prior_contacts),
            "count_after": len(after_contacts) if after_contacts else None,
            "equal_total_swap": equal_total_swap,
        },
        "spec_sha256": analysis_new["spec_sha256"],
    }


def run_hold_checks(store):
    """Execute every negative-control hold row in rows/holds.csv and verify each fires its expected code."""
    results = []
    for h in store["holds"]:
        hid = h["hold_id"]
        aid = h["ask_id"]
        kind = h["kind"]
        expected = h["expected_code"]
        payload = json.loads(h["payload_json"])
        got = None
        msg = ""
        try:
            if kind == "bad_date":
                slice_revision(store, aid, 1, extra_events=[payload])
            elif kind == "duplicate_key":
                slice_revision(store, aid, 1, extra_events=[payload])
            elif kind == "unknown_coverage":
                mod = dict(store)
                mod["asks"] = [
                    dict(a, complete_register="0") if a["ask_id"] == aid else a
                    for a in store["asks"]
                ]
                slice_revision(mod, aid, 1)
            elif kind == "unknown_entity":
                slice_revision(store, aid, 1, extra_events=[payload])
            elif kind == "changed_spec":
                _, _, _, _, actual_sha = slice_revision(store, aid, 1)
                if actual_sha != payload.get("pinned_sha256"):
                    raise HoldError("spec_hash_mismatch", f"expected {payload.get('pinned_sha256')}, got {actual_sha}")
            elif kind == "aggregate_only":
                if "summary" in payload and "events" not in payload:
                    raise HoldError(
                        "aggregate_only_cannot_prove_membership",
                        f"aggregate summary {payload['summary']} erases member identities",
                    )
            else:
                raise HoldError("unknown_hold_kind", f"unsupported hold kind {kind!r}")
        except HoldError as exc:
            got = exc.code
            msg = exc.message
        passed = (got == expected)
        results.append({
            "hold_id": hid,
            "ask_id": aid,
            "kind": kind,
            "expected": expected,
            "got": got or "NO_HOLD",
            "passed": passed,
            "message": msg,
        })
    return results


def run_fork_benchmark(store):
    """Compare Option A (static panel) vs Option B (adaptive pivot-on-unsure) across all single-Unsure scenarios."""
    rows = []
    tid = 0
    for rev in (1, 2):
        analysis = analyze_revision(store, "came-twice-may", rev)
        panel = analysis["primary_panel"]
        # Generate every single-Unsure assignment over the primary panel (one panel member Unsure, rest include/exclude).
        for u_idx, u_ent in enumerate(panel):
            others = [e for i, e in enumerate(panel) if i != u_idx]
            for combo in itertools.product(("include", "exclude"), repeat=len(others)):
                tid += 1
                ans = {u_ent: "unsure"}
                for e, v in zip(others, combo):
                    ans[e] = v
                res = resolve_answers(analysis, ans)
                static_rem = len(res["compatible_rules"])
                pivot = res["pivot_cases"][0] if res["pivot_cases"] else ""
                if pivot:
                    # Check whether answering the pivot case settles all remaining branches.
                    branches = [
                        resolve_answers(analysis, dict(ans, **{pivot: v}))
                        for v in ("include", "exclude")
                    ]
                    all_settled = all(b["status"] == "settled" for b in branches)
                    max_rem = max(len(b["compatible_rules"]) for b in branches)
                else:
                    all_settled = False
                    max_rem = static_rem
                rows.append({
                    "trial_id": f"F{tid:02d}",
                    "ask_id": "came-twice-may",
                    "revision": str(rev),
                    "scenario": f"rev{rev}: {u_ent}=unsure, " + ", ".join(f"{e}={v}" for e, v in zip(others, combo)),
                    "answers_json": wire(ans),
                    "static_panel_status": res["status"],
                    "static_remaining": str(static_rem),
                    "adaptive_status": "settled" if all_settled else res["status"],
                    "adaptive_remaining": str(max_rem),
                    "adaptive_pivot_case": pivot,
                    "resolved_by_pivot": "1" if (res["status"] == "open" and all_settled) else "0",
                })
    return rows


def check_126_histories(store):
    """Replay ChatGPT EX-132's 126 single-guest histories x 4 base readings across Python and SQLite."""
    ask, _, _, rules, _ = slice_revision(store, "came-twice-may", 1)
    dates = ["2026-04-30", "2026-05-01", "2026-05-02", "2026-05-31", "2026-06-01"]
    witnesses = {}
    n = 0
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE events(entity_id TEXT, event_id TEXT, event_date TEXT, layer TEXT)")
    try:
        for k in range(5):
            for ds in itertools.combinations_with_replacement(dates, k):
                n += 1
                ents = [{"entity_id": "x"}]
                evs = [{"entity_id": "x", "event_id": str(i), "event_date": d, "layer": "register"}
                       for i, d in enumerate(ds)]
                out = {}
                for r in rules:
                    py_r = evaluate_python(ask, ents, evs, r)
                    sq_r = evaluate_sqlite(ask, ents, evs, r, conn=conn)
                    if py_r != sq_r:
                        raise AssertionError(f"126-history mismatch on {r['rule_id']} {ds}")
                    out[r["rule_id"]] = py_r
                for r1, r2 in itertools.combinations(sorted(out.keys()), 2):
                    if out[r1] != out[r2]:
                        witnesses.setdefault((r1, r2), list(ds))
    finally:
        conn.close()
    if n != 126 or len(witnesses) != 6:
        raise AssertionError(f"expected 126 histories & 6 pair witnesses, got {n}, {len(witnesses)}")
    return {"histories": n, "rule_pairs_separated": len(witnesses)}


def build_payload(store):
    """Build the full JSON payload embedded into index.html via pagekit."""
    asks_payload = {}
    for a in store["asks"]:
        aid = a["ask_id"]
        revs = {}
        for r in range(int(a["base_rev"]), int(a["latest_rev"]) + 1):
            revs[str(r)] = analyze_revision(store, aid, r)
        asks_payload[aid] = {
            "meta": a,
            "revisions": revs,
        }
    holds = run_hold_checks(store)
    fork_trials = store["fork_trials"] or run_fork_benchmark(store)
    reruns = []
    for d in store["decisions"]:
        ask = next(a for a in store["asks"] if a["ask_id"] == d["ask_id"])
        latest = int(ask["latest_rev"])
        if int(d["revision"]) < latest:
            reruns.append(rerun_decision(store, d, latest))
    return {
        "module": "definition-asks",
        "asks": asks_payload,
        "decisions": store["decisions"],
        "reruns": reruns,
        "holds": holds,
        "fork_trials": fork_trials,
        "cross_check_126": check_126_histories(store),
    }


def build_page(rows_dir=None, out_path=None):
    store = load_store(rows_dir)
    payload = build_payload(store)
    template = os.path.join(HERE, "page.html")
    slots_csv = os.path.join(HERE, "slots.csv")
    html = pagekit.build(
        template,
        slots_csv,
        fns={"embed_data": lambda _page: pagekit.js(payload)},
        name="definition-asks/page.html",
        base=HERE,
    )
    out_path = out_path or os.path.join(HERE, "index.html")
    pagekit.write(out_path, html)
    return out_path, payload


def parse_kv_answers(items):
    out = {}
    for item in items or []:
        if "=" not in item:
            raise HoldError("bad_answer", f"expected Entity=include|exclude|unsure, got {item!r}")
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip().lower()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="The definition asks: neutral review, decision rows, and reruns.")
    ap.add_argument("--rows", default=ROWS_DIR, help="Path to rows directory")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect neutral partition, minimal panel, and equal-total swaps")
    p_ins.add_argument("--ask", default="came-twice-may")
    p_ins.add_argument("--rev", type=int, default=1)

    p_dec = sub.add_parser("decide", help="Resolve reviewer answers and optionally append a decision row")
    p_dec.add_argument("--ask", default="came-twice-may")
    p_dec.add_argument("--rev", type=int, default=1)
    p_dec.add_argument("--by", required=True)
    p_dec.add_argument("--answer", action="append", default=[], help="Entity=include|exclude|unsure")
    p_dec.add_argument("--holdout", default="", help="Holdout check Entity=include|exclude")
    p_dec.add_argument("--note", default="")
    p_dec.add_argument("--none-fit", action="store_true")
    p_dec.add_argument("--at", default="")
    p_dec.add_argument("--id", default="")
    p_dec.add_argument("--write", action="store_true")

    p_rer = sub.add_parser("rerun", help="Replay a saved decision when a new interpretation arrives")
    p_rer.add_argument("--decision", required=True)
    p_rer.add_argument("--rev", type=int, required=True)
    p_rer.add_argument("--by", default="")
    p_rer.add_argument("--answer", action="append", default=[], help="New answer Entity=include|exclude|unsure")
    p_rer.add_argument("--note", default="")
    p_rer.add_argument("--at", default="")
    p_rer.add_argument("--id", default="")
    p_rer.add_argument("--reconsider", action="store_true", help="Explicitly reconsider a saved none_fit decision")
    p_rer.add_argument("--write", action="store_true")

    sub.add_parser("check", help="Validate rows, Python==SQLite 126-history agreement, and all hold controls")

    p_fb = sub.add_parser("fork-bench", help="Benchmark static-panel vs adaptive-pivot-on-unsure fork")
    p_fb.add_argument("--write", action="store_true")

    p_bld = sub.add_parser("build", help="Build index.html from page.html, slots.csv, and rows/*.csv")
    p_bld.add_argument("--out", default=os.path.join(HERE, "index.html"))

    args = ap.parse_args(argv)
    store = load_store(args.rows)

    if args.cmd == "inspect":
        an = analyze_revision(store, args.ask, args.rev)
        print(json.dumps({
            "ask_id": args.ask,
            "revision": args.rev,
            "preferred_rule": an["preferred_rule"],
            "partition": an["partition"],
            "minimal_panels": an["minimal_panels"],
            "holdout_cases": an["holdout_cases"],
            "equal_total_swaps": an["equal_total_swaps"],
            "members": an["members"],
            "spec_sha256": an["spec_sha256"],
        }, indent=2))
    elif args.cmd == "decide":
        ans = parse_kv_answers(args.answer)
        h_case, h_ok = "", ""
        if args.holdout:
            hmap = parse_kv_answers([args.holdout])
            h_case, h_verdict = next(iter(hmap.items()))
            an = analyze_revision(store, args.ask, args.rev)
            res = resolve_answers(an, ans, none_fit=args.none_fit)
            pred = res["holdout_predictions"].get(h_case)
            h_ok = "match" if pred == h_verdict else f"mismatch(predicted={pred},reviewer={h_verdict})"
        row = build_decision_row(
            store, args.ask, args.rev, args.by, ans,
            holdout_case=h_case, holdout_ok=h_ok, note=args.note,
            none_fit=args.none_fit, at=args.at or None, decision_id=args.id or None,
        )
        if args.write:
            decs = store["decisions"] + [row]
            write_csv(os.path.join(args.rows, "decisions.csv"), DECISION_FIELDS, decs)
        print(json.dumps(row, indent=2))
    elif args.cmd == "rerun":
        prior = next((d for d in store["decisions"] if d["decision_id"] == args.decision), None)
        if prior is None:
            raise HoldError("missing_decision", f"decision {args.decision!r} not found")
        new_ans = parse_kv_answers(args.answer)
        rr = rerun_decision(store, prior, args.rev, new_answers=new_ans, reconsider=args.reconsider)
        if args.write:
            by = args.by or prior["by"]
            row = build_decision_row(
                store, prior["ask_id"], args.rev, by, rr["merged_answers"],
                none_fit=rr["requires_reconsideration"],
                supersedes=prior["decision_id"], reopen_witness=rr["reopen_witness"],
                note=args.note or f"Rerun of {prior['decision_id']} at rev {args.rev} ({rr['rerun_state']})",
                at=args.at or None, decision_id=args.id or None,
            )
            decs = store["decisions"] + [row]
            write_csv(os.path.join(args.rows, "decisions.csv"), DECISION_FIELDS, decs)
            rr["saved_decision"] = row
        print(json.dumps(rr, indent=2))
    elif args.cmd == "check":
        cc = check_126_histories(store)
        holds = run_hold_checks(store)
        bad = [h for h in holds if not h["passed"]]
        print(f"rows ok; 126-history Python==SQLite ok ({cc['rule_pairs_separated']} pairs); holds {len(holds) - len(bad)}/{len(holds)} ok")
        if bad:
            for h in bad:
                print("FAIL HOLD:", h, file=sys.stderr)
            return 1
    elif args.cmd == "fork-bench":
        rows = run_fork_benchmark(store)
        if args.write:
            write_csv(os.path.join(args.rows, "fork_trials.csv"), FORK_TRIAL_FIELDS, rows)
        rev1 = [r for r in rows if r["revision"] == "1"]
        rev2 = [r for r in rows if r["revision"] == "2"]
        print(f"rev1: {sum(int(r['resolved_by_pivot']) for r in rev1)}/{len(rev1)} single-Unsure stalls resolved by adaptive pivot")
        print(f"rev2: {sum(int(r['resolved_by_pivot']) for r in rev2)}/{len(rev2)} single-Unsure stalls resolved by adaptive pivot")
    elif args.cmd == "build":
        out_path, _ = build_page(args.rows, args.out)
        print(f"built {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
