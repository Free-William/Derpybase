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
from datetime import date, datetime, timezone, timedelta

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
VALID_DECISION_STATUS = ("settled", "open", "reopened", "none_fit")
VALID_NONE_FIT_REASONS = ("", "explicit_rejection", "conflicting_answers")

DECISION_FIELDS = (
    "decision_id", "at", "by", "ask_id", "revision", "supersedes",
    "answers_json", "status", "chosen_rule_id", "compatible_rules",
    "none_fit_reason", "rejected_rules",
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


def parse_rule_list(value, ctx="rejected_rules"):
    """Parse a pipe-delimited string or iterable of rule IDs into a sorted unique list."""
    if not value:
        return []
    if isinstance(value, str):
        parts = value.split("|")
        if any(not p.strip() for p in parts):
            raise HoldError("bad_decision", f"{ctx}: empty rule id in {value!r}")
        return sorted({p.strip() for p in parts})
    cleaned = [str(x).strip() for x in value]
    if any(not x for x in cleaned):
        raise HoldError("bad_decision", f"{ctx}: empty rule id in {value!r}")
    return sorted(set(cleaned))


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
    if not rid.strip():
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
        if not aid.strip() or aid in asks:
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
        if not eid.strip() or eid in entities_by_ask[aid]:
            raise HoldError("bad_entity", f"{aid}: missing or duplicate entity_id {eid!r}")
        entities_by_ask[aid].add(eid)

    seen_events = set()
    for ev in store["events"]:
        aid, eid, vid = ev.get("ask_id", ""), ev.get("entity_id", ""), ev.get("event_id", "")
        if aid not in asks:
            raise HoldError("unknown_ask", f"event {vid!r} references unknown ask {aid!r}")
        if eid not in entities_by_ask[aid]:
            raise HoldError("unknown_entity", f"{aid}: event {vid!r} references unlisted entity {eid!r}")
        if not vid.strip():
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
        if not did.strip() or did in seen_decs:
            raise HoldError("bad_decision", f"missing or duplicate decision_id {did!r}")
        if d.get("supersedes") and d["supersedes"] not in seen_decs:
            raise HoldError("bad_decision", f"{did}: missing predecessor")
        seen_decs.add(did)
        if d.get("ask_id") not in asks:
            raise HoldError("unknown_ask", f"decision {did} references unknown ask {d.get('ask_id')!r}")
        if d.get("status") not in VALID_DECISION_STATUS:
            raise HoldError("bad_decision", f"decision {did} has invalid status {d.get('status')!r}")
        nfr = (d.get("none_fit_reason") or "").strip()
        if nfr not in VALID_NONE_FIT_REASONS:
            raise HoldError("bad_decision", f"decision {did} has invalid none_fit_reason {nfr!r}")
        rej = parse_rule_list(d.get("rejected_rules") or "", f"decision {did}.rejected_rules")
        chosen = (d.get("chosen_rule_id") or "").strip()
        if chosen and chosen in rej:
            raise HoldError("bad_decision", f"decision {did}: chosen_rule_id {chosen!r} cannot also be in rejected_rules")
        try:
            ans = json.loads(d.get("answers_json") or "{}")
        except json.JSONDecodeError as exc:
            raise HoldError("bad_decision", f"decision {did} has invalid answers_json") from exc
        if not isinstance(ans, dict) or not str(d.get("revision", "")).isdigit():
            raise HoldError("bad_decision", f"{did}: invalid answers or revision")
        analysis = analyze_revision(store, d["ask_id"], d["revision"])
        if d.get("spec_sha256") != analysis["spec_sha256"]:
            raise HoldError("bad_decision", f"{did}: specification changed")
        if d["status"] == "settled":
            contacts = analysis["members"].get(chosen)
            if (contacts is None or d["contact_list"] != "|".join(sorted(contacts))
                    or str(len(contacts)) != d["contact_count"] or d.get("holdout_ok", "").startswith("mismatch")):
                raise HoldError("bad_decision", f"{did}: inconsistent settled decision")
        elif chosen or d["contact_list"] or d["contact_count"] not in ("", "0"):
            raise HoldError("bad_decision", f"{did}: unsettled decision carries a result")
        for k, v in ans.items():
            if k not in {e["entity_id"] for e in analysis["entities"]}:
                raise HoldError("bad_decision", f"{did}: unlisted entity")
            if d["status"] == "settled" and v != "unsure" and (k in contacts) != (v == "include"):
                raise HoldError("bad_decision", f"{did}: answer conflicts with contacts")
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
    if dates is None:
        start = date.fromisoformat(ask["window_start"])
        stop = date.fromisoformat(ask["window_stop_exclusive"])
        dates = sorted({(start + timedelta(days=i)).isoformat() for i in range(-1, min(7, (stop - start).days))}
                       | {(stop - timedelta(days=1)).isoformat(), stop.isoformat()})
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


def resolve_answers(analysis, answers, none_fit=False, rejected_rules=None,
                    require_review=False, accept_rule="", legacy_review=False,
                    prior_rule_ids=None):
    """Filter candidate rules by reviewer answers; preserve explicit rejection and adaptive pivots."""
    if not isinstance(answers, dict):
        raise HoldError("bad_answer", "expected answers by entity")
    unknown = set(answers) - {e["entity_id"] for e in analysis["entities"]}
    if unknown:
        raise HoldError("bad_answer", f"unknown entities: {sorted(unknown)}")
    answers = dict(answers)
    for k, v in answers.items():
        if v not in VALID_ANSWERS:
            raise HoldError("bad_answer", f"invalid answer {v!r} for {k!r}")

    members = analysis["members"]
    all_rids = [r["rule_id"] for r in analysis["rules"]]
    rejected_set = set(parse_rule_list(rejected_rules, "rejected_rules"))
    if none_fit:
        rejected_set.update(all_rids)

    accept_rule = (accept_rule or "").strip()
    if accept_rule:
        if accept_rule not in all_rids:
            raise HoldError("unknown_rule", f"accepted rule {accept_rule!r} is not in this revision")
        if accept_rule in rejected_set:
            raise HoldError(
                "rule_explicitly_rejected",
                f"cannot accept {accept_rule!r} without explicit reconsideration",
            )

    compatible = []
    eliminated = {}
    held_rejected_rules = []
    rejected_but_answer_compatible = []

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
        if rid in rejected_set:
            held_rejected_rules.append(rid)
            if not reasons:
                rejected_but_answer_compatible.append(rid)
            if none_fit and not rejected_rules:
                eliminated[rid] = ["reviewer indicated none of the listed rules fit"]
            else:
                eliminated[rid] = ["explicitly rejected by reviewer"] + reasons
        elif reasons:
            eliminated[rid] = reasons
        else:
            compatible.append(rid)

    all_ids = [e["entity_id"] for e in analysis["entities"]]
    if compatible:
        sets = [set(members[r]) for r in compatible]
        certain_in = sorted(set.intersection(*sets))
        possible = set.union(*sets)
        certain_out = sorted(set(all_ids) - possible)
        still_depends = [eid for eid in all_ids if eid in possible and eid not in certain_in]
    else:
        certain_in, certain_out, still_depends = [], [], []

    prior_set = set(prior_rule_ids or ())
    none_fit_reason = ""
    if none_fit:
        status = "none_fit"
        none_fit_reason = "explicit_rejection"
        chosen_rule_id = ""
    elif not compatible:
        if legacy_review:
            status = "reopened"
            chosen_rule_id = ""
        else:
            status = "none_fit"
            none_fit_reason = "explicit_rejection" if held_rejected_rules else "conflicting_answers"
            chosen_rule_id = ""
    elif require_review or legacy_review:
        if accept_rule:
            if accept_rule not in compatible:
                raise HoldError(
                    "accepted_rule_incompatible",
                    f"rule {accept_rule!r} does not match current answers",
                )
            if legacy_review and prior_set and accept_rule in prior_set:
                raise HoldError(
                    "rule_requires_reconsideration",
                    f"prior rule {accept_rule!r} requires explicit reconsideration",
                )
            status = "settled"
            chosen_rule_id = accept_rule
        else:
            status = "reopened"
            chosen_rule_id = ""
            if held_rejected_rules:
                none_fit_reason = "explicit_rejection"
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
        "none_fit_reason": none_fit_reason,
        "rejected_rules": sorted(rejected_set),
        "held_rejected_rules": held_rejected_rules,
        "rejected_but_answer_compatible": rejected_but_answer_compatible,
        "review_required": bool(status == "reopened"),
        "legacy_review_required": bool(legacy_review and status == "reopened"),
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


def decision_row_from_resolution(store, analysis, res, by, answers, holdout_case="", holdout_ok="",
                                 supersedes="", reopen_witness="", note="", at=None, decision_id=None):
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
        "ask_id": analysis["ask"]["ask_id"],
        "revision": str(int(analysis["revision"])),
        "supersedes": supersedes,
        "answers_json": wire(answers),
        "status": res["status"],
        "chosen_rule_id": res["chosen_rule_id"],
        "compatible_rules": "|".join(res["compatible_rules"]),
        "none_fit_reason": res.get("none_fit_reason", ""),
        "rejected_rules": "|".join(res.get("rejected_rules", ())),
        "contact_list": "|".join(res["contact_list"]),
        "contact_count": "" if res["contact_count"] is None else str(res["contact_count"]),
        "holdout_case": holdout_case,
        "holdout_ok": holdout_ok,
        "reopen_witness": reopen_witness,
        "note": note,
        "spec_sha256": analysis["spec_sha256"],
    }


def build_decision_row(store, ask_id, revision, by, answers, holdout_case="", holdout_ok="",
                       supersedes="", reopen_witness="", note="", none_fit=False,
                       rejected_rules=None, require_review=False, accept_rule="",
                       legacy_review=False, prior_rule_ids=None,
                       at=None, decision_id=None, extra_rules=None):
    analysis = analyze_revision(store, ask_id, revision, extra_rules=extra_rules)
    res = resolve_answers(
        analysis, answers, none_fit=none_fit, rejected_rules=rejected_rules,
        require_review=require_review, accept_rule=accept_rule,
        legacy_review=legacy_review, prior_rule_ids=prior_rule_ids,
    )
    return decision_row_from_resolution(
        store, analysis, res, by, answers, holdout_case=holdout_case,
        holdout_ok=holdout_ok, supersedes=supersedes, reopen_witness=reopen_witness,
        note=note, at=at, decision_id=decision_id,
    )


def legacy_review_revision(decisions, decision):
    """Use the original ambiguous rejection only when the whole chain is present."""
    by_id = {d["decision_id"]: d for d in decisions}
    current, seen = decision, set()
    while current["status"] == "reopened":
        seen.add(current["decision_id"])
        parent = by_id.get(current.get("supersedes"))
        if (not parent or parent["decision_id"] in seen or parent["ask_id"] != decision["ask_id"]
                or parent["status"] not in ("reopened", "none_fit")
                or parent.get("none_fit_reason") or parent.get("rejected_rules")
                or int(parent["revision"]) > int(current["revision"])):
            return int(decision["revision"])
        current = parent
    return int(current["revision"])


def rerun_decision(store, prior_decision, target_rev, extra_rules=None, new_answers=None,
                   reconsider_rules=None, reconsider_all=False, accept_rule="", none_fit=False):
    """Replay a saved decision row when a new interpretation arrives; preserve explicit rejections."""
    ask_id = prior_decision["ask_id"]
    prior_rev = int(prior_decision["revision"])
    if int(target_rev) < prior_rev:
        raise HoldError("bad_revision", "cannot replay backwards")
    prior_status = prior_decision.get("status", "")
    prior_none_fit_reason = (prior_decision.get("none_fit_reason") or "").strip()
    prior_rejected = parse_rule_list(prior_decision.get("rejected_rules") or "", "prior.rejected_rules")
    prior_answers = json.loads(prior_decision.get("answers_json") or "{}")
    prior_contacts = [x for x in (prior_decision.get("contact_list") or "").split("|") if x]
    prior_rule = prior_decision.get("chosen_rule_id", "")

    prior_is_legacy_ambiguous = bool(
        prior_status in ("none_fit", "reopened") and not prior_none_fit_reason and not prior_rejected
    )
    review_rev = (legacy_review_revision(store["decisions"], prior_decision)
                  if prior_is_legacy_ambiguous else prior_rev)
    _, _, _, review_rules, _ = slice_revision(store, ask_id, review_rev)
    review_rule_ids = [r["rule_id"] for r in review_rules]
    prior_had_explicit_rejection = bool(prior_rejected or prior_none_fit_reason == "explicit_rejection")
    if prior_none_fit_reason == "explicit_rejection" and not prior_rejected:
        prior_rejected = list(review_rule_ids)

    analysis_new = analyze_revision(store, ask_id, target_rev, extra_rules=extra_rules)
    all_new_rids = {r["rule_id"] for r in analysis_new["rules"]}
    new_candidates_arrived = [
        r["rule_id"] for r in analysis_new["rules"]
        if r["rule_id"] not in set(review_rule_ids)
    ]

    conflict = prior_none_fit_reason == "conflicting_answers"
    before_require_review = bool((prior_had_explicit_rejection or conflict) and not prior_rule)
    replay_before = resolve_answers(
        analysis_new,
        prior_answers,
        rejected_rules=prior_rejected,
        require_review=before_require_review,
        legacy_review=prior_is_legacy_ambiguous,
        prior_rule_ids=review_rule_ids,
    )

    witness = ""
    synthetic_witness = None
    if prior_is_legacy_ambiguous:
        rerun_state = "needs_review_legacy_none_fit"
        witness = replay_before["next_separating_cases"][0] if replay_before["next_separating_cases"] else ""
    elif conflict:
        rerun_state = "needs_review_after_conflict" if replay_before["compatible_rules"] else "invalidated_no_match"
    elif before_require_review:
        if replay_before["compatible_rules"]:
            rerun_state = "reopened_new_candidate_after_rejection"
            witness = replay_before["next_separating_cases"][0] if replay_before["next_separating_cases"] else ""
        else:
            rerun_state = "held_explicit_rejection"
    elif replay_before["status"] == "open":
        rerun_state = "reopened_by_new_interpretation"
        witness = replay_before["next_separating_cases"][0] if replay_before["next_separating_cases"] else ""
        # If no existing row separates the remaining rules, synthesize a witness automatically.
        if not witness and len(replay_before["compatible_rules"]) >= 2:
            rmap = {r["rule_id"]: r for r in analysis_new["rules"]}
            ra = rmap[replay_before["compatible_rules"][0]]
            rb = rmap[replay_before["compatible_rules"][1]]
            synthetic_witness = distinguish_pair(ra, rb, analysis_new["ask"])
    elif replay_before["status"] == "settled":
        new_contacts = replay_before["contact_list"]
        if prior_status == "none_fit":
            rerun_state = "settled_by_new_interpretation"
        elif new_contacts == prior_contacts and replay_before["chosen_rule_id"] == prior_rule:
            rerun_state = "still_settled_unchanged"
        else:
            rerun_state = "still_settled_membership_changed"
    else:
        rerun_state = "invalidated_no_match"

    reconsider_list = parse_rule_list(reconsider_rules, "reconsider_rules")
    known_reconsider_targets = all_new_rids | set(prior_rejected) | set(review_rule_ids)
    for rid in reconsider_list:
        if rid not in known_reconsider_targets:
            raise HoldError("unknown_rule", f"cannot reconsider unknown rule {rid!r}")

    after_rejected = set(prior_rejected)
    lifted_any = bool(reconsider_all or reconsider_list)
    if reconsider_all:
        after_rejected.clear()
        reconsidered_effective = sorted(
            set(prior_rejected) | (set(review_rule_ids) if prior_is_legacy_ambiguous else set())
        )
    elif reconsider_list:
        if prior_is_legacy_ambiguous:
            # Specific reconsideration on a legacy none_fit row reinstates only the named rule(s).
            after_rejected.update(set(review_rule_ids) - set(reconsider_list))
        for rid in reconsider_list:
            after_rejected.discard(rid)
        reconsidered_effective = reconsider_list
    else:
        reconsidered_effective = []

    after_legacy = bool(prior_is_legacy_ambiguous and not lifted_any and not none_fit)
    after_require_review = bool(before_require_review
                                and not lifted_any and not none_fit)

    merged_answers = dict(prior_answers)
    if new_answers:
        merged_answers.update(new_answers)
    replay_after = resolve_answers(
        analysis_new,
        merged_answers,
        none_fit=none_fit,
        rejected_rules=sorted(after_rejected),
        require_review=after_require_review,
        accept_rule=accept_rule,
        legacy_review=after_legacy,
        prior_rule_ids=review_rule_ids,
    )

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
        "prior_revision": prior_rev,
        "target_revision": int(target_rev),
        "prior_status": prior_status,
        "prior_none_fit_reason": prior_none_fit_reason,
        "prior_rejected_rules": prior_rejected,
        "prior_is_legacy_ambiguous": prior_is_legacy_ambiguous,
        "prior_rule": prior_rule,
        "prior_contacts": prior_contacts,
        "prior_answers": prior_answers,
        "rerun_state": rerun_state,
        "reopen_witness": witness,
        "synthetic_witness": synthetic_witness,
        "new_candidates_arrived": new_candidates_arrived,
        "new_candidates_compatible": [
            r for r in replay_before["compatible_rules"] if r in set(new_candidates_arrived)
        ],
        "reconsidered_rules": reconsidered_effective,
        "accepted_rule": (accept_rule or "").strip(),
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
    p_rer.add_argument("--reconsider", action="append", default=[], help="Explicitly reconsider a previously rejected rule_id")
    p_rer.add_argument("--reconsider-all", action="store_true", help="Explicitly lift all prior rule rejections / legacy none_fit hold")
    p_rer.add_argument("--accept-rule", default="", help="Explicitly accept a newly arrived compatible rule_id after prior rejection")
    p_rer.add_argument("--none-fit", action="store_true", help="Explicitly reject all candidate rules at the target revision too")
    p_rer.add_argument("--note", default="")
    p_rer.add_argument("--at", default="")
    p_rer.add_argument("--id", default="")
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
            if pred is None or pred != h_verdict:
                raise HoldError("holdout_mismatch", f"{h_case}: predicted {pred}, reviewer {h_verdict}")
            h_ok = "match"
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
        rr = rerun_decision(
            store, prior, args.rev, new_answers=new_ans,
            reconsider_rules=args.reconsider, reconsider_all=args.reconsider_all,
            accept_rule=args.accept_rule, none_fit=args.none_fit,
        )
        if args.write:
            by = args.by or prior["by"]
            analysis_new = analyze_revision(store, prior["ask_id"], args.rev)
            row = decision_row_from_resolution(
                store, analysis_new, rr["replay_after_new_answer"], by, rr["merged_answers"],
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
