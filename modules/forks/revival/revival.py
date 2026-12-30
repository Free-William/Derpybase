#!/usr/bin/env python3
"""B29 Fork Revival Replay: match dormant decision forks against changed assumptions.

Data-first (stdlib only):
  rows/pool_64.csv      all 64 outcome-redacted saved options from modules/forks/views/options.csv
  rows/dormant.csv      10 focal dormant decision forks (F01..F10), outcome-redacted
  rows/assumptions.csv  10 neutral dated project events (E01..E10)
  rows/blockers.csv     unconventional fork: structured precondition + replay-cost rows
  rows/match_rules.csv  conventional text-matcher params, aliases and stopwords
  rows/ground_truth.csv sealed ground truth (never included in blind packets)
  rows/trials.csv       blind timed trial outcomes across arms (unguided, text-match, blocker-graph)

Commands:
  python revival.py extract        export outcome-redacted pool_64.csv and dormant.csv from modules/forks/views
  python revival.py seal           compute and verify SHA-256 pre-trial seal over corpus + ground truth
  python revival.py match --mode text|blocker   run matcher across all 64 dormant forks
  python revival.py packet --arm unguided|text|blocker --out FILE   emit strictly blind reviewer packet
  python revival.py score          score rows/trials.csv against rows/ground_truth.csv and write views/
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORKS_DIR = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "rows")
VIEWS = os.path.join(HERE, "views")
# The corpus is the forks log as it stood when the replay was sealed (PR 721). Later rows are outcomes, and some
# are the very revivals this replay predicts (port-checks and port-ramps were built at 2026-12-21T19:37Z), so
# reading the live views leaks them into the corpus and breaks the seal.
CORPUS_AS_OF = "2026-12-21T07:23:17Z"

FOCAL_IDS = [
    ("F01", "fork:rights-enforce/sql-predicate"),
    ("F02", "fork:dic-actions/new-language"),
    ("F03", "fork:geometry-existing/port-checks"),
    ("F04", "fork:present-export-route/pptxgenjs"),
    ("F05", "fork:tongue-slices/paraphrases"),
    ("F06", "fork:forks-pick-trust/signed"),
    ("F07", "fork:forks-checks/expr"),
    ("F08", "fork:forks-history/frozen"),
    ("F09", "fork:dbt-pipeline-reach/airflow-dags"),
    ("F10", "fork:geometry-existing/port-ramps"),
]

FORBIDDEN_LEAK_TOKENS = [
    "expected_revive",
    "trigger_event",
    "ground_truth_reason",
    "PR 633",
    "PR 663",
    "PR 684",
    "PR 611",
    "730.8ms",
    "e02ba3d7",
    "17fddede",
]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_rules(rows_dir=ROWS):
    params, aliases, stops = {}, {}, set()
    for r in read_csv(os.path.join(rows_dir, "match_rules.csv")):
        k = r["kind"].strip()
        if k == "param":
            params[r["key"].strip()] = float(r["value"])
        elif k == "alias":
            aliases[r["key"].strip().lower()] = r["value"].strip().lower()
        elif k == "stopword":
            stops.add(r["key"].strip().lower())
    return params, aliases, stops


def tokenize(text, aliases, stops):
    raw = re.findall(r"[a-z0-9][a-z0-9_-]*", (text or "").lower())
    out = []
    for tok in raw:
        parts = [tok] + ([p for p in re.split(r"[-_]", tok) if p] if ("-" in tok or "_" in tok) else [])
        for p in parts:
            if len(p) < 3 and p not in ("pr", "js", "c06", "c59"):
                continue
            p = aliases.get(p, p)
            if p not in stops:
                out.append(p)
    return out


def forks_as_of(forks_dir=FORKS_DIR, as_of=CORPUS_AS_OF):
    """The decisions and options views folded from only the forks log rows at or before as_of."""
    sys.path.insert(0, forks_dir)
    try:
        import forks
    finally:
        sys.path.remove(forks_dir)
    cut = forks.ts(as_of)
    log = [r for r in forks.load_log(os.path.join(forks_dir, "rows")) if forks.ts(r["at"]) <= cut]
    many = forks.many_attrs(forks.load_rules(os.path.join(forks_dir, "rows"))[0])
    views = forks.wide(forks.public(forks.fold(log, many)))
    return ({r["id"]: r for r in csv.DictReader(io.StringIO(views["views/decisions.csv"]))},
            list(csv.DictReader(io.StringIO(views["views/options.csv"]))))


def extract_corpus(forks_dir=FORKS_DIR, rows_dir=ROWS, as_of=CORPUS_AS_OF):
    """Extract all 64 saved options with revisit_if and the 10 focal dormant forks, outcome-redacted."""
    decisions, options = forks_as_of(forks_dir, as_of)
    focal_map = {item: cid for cid, item in FOCAL_IDS}

    pool = []
    focal_rows = {}
    for o in options:
        if o.get("verdict") != "saved" or not o.get("revisit_if", "").strip():
            continue
        dec = decisions.get(o["decision"], {})
        item = "fork:%s/%s" % (o["decision"], o["id"])
        rec = {
            "fork_item": item,
            "decision": o["decision"],
            "option": o["id"],
            "area": dec.get("area", ""),
            "stakes": dec.get("stakes", ""),
            "opened": o.get("added", "")[:10],
            "depth": o.get("depth", ""),
            "ask": dec.get("ask", ""),
            "label": o.get("label", ""),
            "revisit_if": o.get("revisit_if", ""),
            "save_note": o.get("result", ""),
        }
        pool.append(rec)
        if item in focal_map:
            frec = dict(rec)
            frec["case_id"] = focal_map[item]
            focal_rows[focal_map[item]] = frec

    if len(focal_rows) != len(FOCAL_IDS):
        missing = [cid for cid, _ in FOCAL_IDS if cid not in focal_rows]
        raise ValueError("Missing focal dormant forks in modules/forks/views/options.csv: %s" % missing)

    pool_fields = ["fork_item", "decision", "option", "area", "stakes", "opened", "depth", "ask", "label", "revisit_if", "save_note"]
    dormant_fields = ["case_id"] + pool_fields
    ordered_focal = [focal_rows[cid] for cid, _ in FOCAL_IDS]

    pool_path = os.path.join(rows_dir, "pool_64.csv")
    dormant_path = os.path.join(rows_dir, "dormant.csv")
    write_csv(pool_path, pool_fields, pool)
    write_csv(dormant_path, dormant_fields, ordered_focal)

    # Leakage verification
    for p in (pool_path, dormant_path):
        with open(p, encoding="utf-8") as fh:
            body = fh.read()
        for tok in FORBIDDEN_LEAK_TOKENS:
            if tok.casefold() in body.casefold():
                raise ValueError("Leakage check failed: %r found in %s" % (tok, p))

    return len(pool), len(ordered_focal)


def compute_seal(rows_dir=ROWS):
    files = ["pool_64.csv", "dormant.csv", "assumptions.csv", "blockers.csv", "match_rules.csv", "ground_truth.csv"]
    seal_rows = []
    combined = hashlib.sha256()
    for fn in files:
        p = os.path.join(rows_dir, fn)
        digest = sha256_file(p)
        seal_rows.append({"file": fn, "sha256": digest})
        combined.update((fn + ":" + digest + "\n").encode("utf-8"))
    combined_hex = combined.hexdigest()
    seal_rows.append({"file": "COMBINED", "sha256": combined_hex})
    path = os.path.join(rows_dir, "seal.csv")
    if os.path.exists(path):
        if read_csv(path) != seal_rows:
            raise ValueError("sealed inputs changed")
    else:
        write_csv(path, ["file", "sha256"], seal_rows)
    return combined_hex, seal_rows


def match_text(rows_dir=ROWS):
    """Conventional take: weighted lexical IDF overlap between revisit_if/fork text and assumption events."""
    params, aliases, stops = load_rules(rows_dir)
    pool = read_csv(os.path.join(rows_dir, "pool_64.csv"))
    events = read_csv(os.path.join(rows_dir, "assumptions.csv"))

    # Document frequency across all 64 forks + 10 events for IDF weighting
    doc_freq = {}
    fork_vecs = []
    for f in pool:
        rv_toks = set(tokenize(f["revisit_if"], aliases, stops))
        ctx_toks = set(tokenize(f["ask"] + " " + f["label"], aliases, stops))
        area_toks = set(tokenize(f["area"] + " " + f["decision"] + " " + f["option"], aliases, stops))
        weights = {}
        for t in ctx_toks:
            weights[t] = max(weights.get(t, 0.0), 1.0)
        for t in area_toks:
            weights[t] = max(weights.get(t, 0.0), params["area_weight"])
        for t in rv_toks:
            weights[t] = max(weights.get(t, 0.0), params["revisit_weight"])
        for t in weights:
            doc_freq[t] = doc_freq.get(t, 0) + 1
        fork_vecs.append((f, weights, rv_toks))

    event_vecs = []
    for e in events:
        etoks = set(tokenize(e["artifact"] + " " + e["metric"] + " " + e["new_state"] + " " + e["summary"], aliases, stops))
        for t in etoks:
            doc_freq[t] = doc_freq.get(t, 0) + 1
        event_vecs.append((e, etoks))

    n_docs = len(pool) + len(events)
    idf = {t: math.log((n_docs + 1.0) / (df + 1.0)) + 1.0 for t, df in doc_freq.items()}

    candidates = []
    for f, fweights, rv_toks in fork_vecs:
        f_norm = math.sqrt(sum((w * idf[t]) ** 2 for t, w in fweights.items())) or 1.0
        best = None
        for e, etoks in event_vecs:
            shared = sorted(set(fweights) & etoks)
            if not shared:
                continue
            # Require at least one token overlap with revisit_if or >=2 tokens overall
            rv_shared = sorted(rv_toks & etoks)
            if not rv_shared and len(shared) < 2:
                continue
            dot = sum(fweights[t] * (idf[t] ** 2) for t in shared)
            e_norm = math.sqrt(sum(idf[t] ** 2 for t in etoks)) or 1.0
            score = dot / (f_norm * e_norm)
            if best is None or score > best["score"]:
                best = {
                    "fork_item": f["fork_item"],
                    "event_id": e["event_id"],
                    "score": round(score, 4),
                    "shared_tokens": ";".join(shared),
                    "revisit_tokens": ";".join(rv_shared),
                    "revisit_if": f["revisit_if"],
                    "event_summary": e["summary"],
                    "replay_cost_min": "",
                    "value_score": "",
                    "cheap_replay_index": "",
                }
        if best and best["score"] >= params["min_text_score"]:
            candidates.append(best)

    candidates.sort(key=lambda r: (-r["score"], r["fork_item"]))
    return candidates[: int(params["top_k_shortlist"])]


def match_blocker(rows_dir=ROWS):
    """Unconventional fork: structured precondition gate + cheap-replay value/hour triage."""
    pool_map = {r["fork_item"]: r for r in read_csv(os.path.join(rows_dir, "pool_64.csv"))}
    events = read_csv(os.path.join(rows_dir, "assumptions.csv"))
    blockers = read_csv(os.path.join(rows_dir, "blockers.csv"))

    by_artifact = {}
    for e in events:
        by_artifact.setdefault(e["artifact"].strip(), []).append(e)

    cleared = []
    for b in blockers:
        art = b["target_artifact"].strip()
        req = b["required_state"].strip()
        guard = b["negation_guard"].strip()
        matches = by_artifact.get(art, [])
        if guard and any(e["new_state"].strip() == guard for e in matches):
            continue
        for e in matches:
            st = e["new_state"].strip()
            if st == req:
                cost_min = float(b["replay_cost_min"])
                val = float(b["value_score"])
                cri = round(val / (cost_min / 60.0), 2)
                f = pool_map.get(b["fork_item"], {})
                cleared.append({
                    "fork_item": b["fork_item"],
                    "event_id": e["event_id"],
                    "score": 1.0,
                    "shared_tokens": "%s==%s" % (art, req),
                    "revisit_tokens": b["blocker_kind"],
                    "revisit_if": f.get("revisit_if", ""),
                    "event_summary": e["summary"],
                    "replay_cost_min": int(cost_min),
                    "value_score": int(val),
                    "cheap_replay_index": cri,
                })
    cleared.sort(key=lambda r: (-r["cheap_replay_index"], r["replay_cost_min"], r["fork_item"]))
    return cleared


def build_packet(arm, rows_dir=ROWS):
    """Render a strictly blind reviewer prompt packet for arm in {unguided, text, blocker}."""
    pool = read_csv(os.path.join(rows_dir, "pool_64.csv"))
    events = read_csv(os.path.join(rows_dir, "assumptions.csv"))
    # Sealed event summaries include citations. Strip them only in the reviewer copy.
    for event in events:
        for token in FORBIDDEN_LEAK_TOKENS:
            mask = " ".join("[redacted]" for _ in token.split())
            event["summary"] = re.sub(re.escape(token), mask, event["summary"], flags=re.I)
    lines = [
        "# Blind Fork Revival Review Packet (%s arm)" % arm,
        "",
        "You are a blind reviewer evaluating dormant decision forks from DERPYBase.",
        "Every fork's later outcome has been redacted. Do NOT use external files or git history.",
        "Decide ONLY from the evidence in this packet which dormant fork(s) have had their",
        "`revisit_if` condition genuinely satisfied by a dated project event below.",
        "",
        "Rules:",
        "- Revive a fork ONLY if a dated event genuinely satisfies its specific `revisit_if` condition.",
        "- Reject near-misses (e.g., a different module, unrelated scale metric, or unmerged prerequisite).",
        "- Output a strict JSON object: `{\"verdicts\": [{\"fork_item\": \"fork:...\", \"decision\": \"revive\"|\"hold\", \"event_id\": \"E..\"|\"\", \"why\": \"...\"}]}`.",
        "- In unguided mode, you may list only the forks you decide to `revive` (all unlisted forks count as `hold`).",
        "- In shortlist modes (text, blocker), output an explicit `revive` or `hold` entry for every candidate in the shortlist.",
        "",
    ]

    if arm == "unguided":
        lines.append("## Dated Project Events (E01-E10)")
        lines.append("")
        for e in events:
            lines.append("- **%s** (%s): %s" % (e["event_id"], e["date"], e["summary"]))
        lines.append("")
        lines.append("## All %d Dormant Saved Forks (Outcome-Redacted)" % len(pool))
        lines.append("")
        for i, f in enumerate(pool, 1):
            lines.append("%02d. `%s` (%s, depth=%s, area=%s)" % (i, f["fork_item"], f["opened"], f["depth"], f["area"] or "general"))
            lines.append("    - Ask: %s" % f["ask"])
            lines.append("    - Option: %s" % f["label"])
            lines.append("    - revisit_if: %s" % f["revisit_if"])
            if f["save_note"]:
                lines.append("    - Saved note: %s" % f["save_note"])
    elif arm == "text":
        cands = match_text(rows_dir)
        pool_map = {r["fork_item"]: r for r in pool}
        ev_map = {e["event_id"]: e for e in events}
        lines.append("## Candidate Shortlist from Conventional Text Matcher (%d of %d dormant forks)" % (len(cands), len(pool)))
        lines.append("")
        for i, c in enumerate(cands, 1):
            f = pool_map[c["fork_item"]]
            e = ev_map[c["event_id"]]
            lines.append("%02d. `%s` (match_score=%.3f, matched_event=%s, shared=%s)" % (i, c["fork_item"], c["score"], c["event_id"], c["shared_tokens"]))
            lines.append("    - Ask: %s" % f["ask"])
            lines.append("    - Option: %s (depth=%s)" % (f["label"], f["depth"]))
            lines.append("    - revisit_if: %s" % f["revisit_if"])
            lines.append("    - Matched Event %s (%s): %s" % (e["event_id"], e["date"], e["summary"]))
    elif arm == "blocker":
        cands = match_blocker(rows_dir)
        pool_map = {r["fork_item"]: r for r in pool}
        ev_map = {e["event_id"]: e for e in events}
        lines.append("## Candidate Shortlist from Blocker-Precondition Graph (%d of %d dormant forks, ranked by cheap-replay value/hr)" % (len(cands), len(pool)))
        lines.append("")
        for i, c in enumerate(cands, 1):
            f = pool_map[c["fork_item"]]
            e = ev_map[c["event_id"]]
            lines.append("%02d. `%s` (predicate=%s, replay_cost=%d min, value=%d/5, cheap_replay_index=%.2f/hr)" % (
                i, c["fork_item"], c["shared_tokens"], c["replay_cost_min"], c["value_score"], c["cheap_replay_index"]))
            lines.append("    - Ask: %s" % f["ask"])
            lines.append("    - Option: %s (depth=%s)" % (f["label"], f["depth"]))
            lines.append("    - revisit_if: %s" % f["revisit_if"])
            lines.append("    - Matched Event %s (%s): %s" % (e["event_id"], e["date"], e["summary"]))
    else:
        raise ValueError("Unknown arm: %s" % arm)

    text = "\n".join(lines) + "\n"
    for tok in FORBIDDEN_LEAK_TOKENS:
        if tok.casefold() in text.casefold():
            raise ValueError("Blind packet leaked forbidden token %r" % tok)
    return text


def score_trials(rows_dir=ROWS, views_dir=VIEWS):
    """Score rows/trials.csv against rows/ground_truth.csv and write views/revivals.csv + views/arm_metrics.csv."""
    params, _, _ = load_rules(rows_dir)
    gt = {r["fork_item"]: r for r in read_csv(os.path.join(rows_dir, "ground_truth.csv"))}
    dormant = {r["fork_item"]: r for r in read_csv(os.path.join(rows_dir, "dormant.csv"))}
    blockers = {r["fork_item"]: r for r in read_csv(os.path.join(rows_dir, "blockers.csv"))}
    trials = read_csv(os.path.join(rows_dir, "trials.csv"))

    tp_set = {k for k, v in gt.items() if v["expected_revive"] == "yes"}
    tn_set = {k for k, v in gt.items() if v["expected_revive"] == "no"}

    # Compute exact matcher diagnostics
    text_cands = match_text(rows_dir)
    blocker_cands = match_blocker(rows_dir)
    text_map = {c["fork_item"]: c for c in text_cands}
    blocker_map = {c["fork_item"]: c for c in blocker_cands}

    # Build views/revivals.csv (one row per focal dormant fork F01..F10)
    revival_rows = []
    for cid, item in FOCAL_IDS:
        d = dormant[item]
        g = gt[item]
        b = blockers[item]
        tc = text_map.get(item)
        bc = blocker_map.get(item)
        # Count how many trials in each arm revived this item
        arm_votes = {}
        for arm in ("unguided", "text", "blocker", "small_drafter", "small_text", "small_blocker"):
            sub = [t for t in trials if t["arm"] == arm]
            rev = sum(1 for t in sub if item in [x.strip() for x in t["revived_items"].split(";") if x.strip()])
            arm_votes[arm] = "%d/%d" % (rev, len(sub)) if sub else "0/0"
        revival_rows.append({
            "case_id": cid,
            "fork_item": item,
            "opened": d["opened"],
            "depth": d["depth"],
            "revisit_if": d["revisit_if"],
            "expected_revive": g["expected_revive"],
            "trigger_or_distractor": g["trigger_event"] or g["distractor_event"],
            "text_matched": "yes" if tc else "no",
            "text_score": tc["score"] if tc else "",
            "text_event": tc["event_id"] if tc else "",
            "blocker_cleared": "yes" if bc else "no",
            "replay_cost_min": b["replay_cost_min"],
            "value_score": b["value_score"],
            "cheap_replay_index": bc["cheap_replay_index"] if bc else "",
            "unguided_revived": arm_votes["unguided"],
            "text_arm_revived": arm_votes["text"],
            "blocker_arm_revived": arm_votes["blocker"],
            "small_drafter_revived": arm_votes["small_drafter"],
            "small_text_revived": arm_votes["small_text"],
            "small_blocker_revived": arm_votes["small_blocker"],
            "verification_receipt": g["verification_receipt"],
        })

    rev_fields = [
        "case_id", "fork_item", "opened", "depth", "revisit_if", "expected_revive",
        "trigger_or_distractor", "text_matched", "text_score", "text_event",
        "blocker_cleared", "replay_cost_min", "value_score", "cheap_replay_index",
        "unguided_revived", "text_arm_revived", "blocker_arm_revived",
        "small_drafter_revived", "small_text_revived", "small_blocker_revived",
        "verification_receipt",
    ]
    write_csv(os.path.join(views_dir, "revivals.csv"), rev_fields, revival_rows)

    # Compute per-trial and per-arm metrics
    packet_words = {}
    pool_size = len(read_csv(os.path.join(rows_dir, "pool_64.csv")))
    packet_items = {
        "unguided": pool_size,
        "text": len(text_cands),
        "blocker": len(blocker_cands),
        "small_drafter": pool_size,
        "small_text": len(text_cands),
        "small_blocker": len(blocker_cands),
    }
    for arm in ("unguided", "text", "blocker"):
        packet_words[arm] = len(build_packet(arm, rows_dir).split())
    packet_words["small_drafter"] = packet_words["unguided"]
    packet_words["small_text"] = packet_words["text"]
    packet_words["small_blocker"] = packet_words["blocker"]

    trial_metrics = []
    for t in trials:
        arm = t["arm"]
        revived = {x.strip() for x in t["revived_items"].split(";") if x.strip()}
        tp = len(revived & tp_set)
        fp_focal = len(revived & tn_set)
        fp_bg = len(revived - tp_set - tn_set)
        fp = fp_focal + fp_bg
        fn = len(tp_set - revived)
        tn = len(tn_set - revived)
        sec = float(t["elapsed_sec"])
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / len(tp_set) if tp_set else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        useful_per_hr = tp / (sec / 3600.0) if sec > 0 else 0.0
        net_per_hr = max(0, tp - fp) / (sec / 3600.0) if sec > 0 else 0.0
        # Calibrated human review time: reading packet at 200 wpm + 20s per evaluated item
        h_sec = (packet_words[arm] / params["human_wpm"]) * 60.0 + packet_items[arm] * params["human_decide_sec"]
        human_useful_per_hr = tp / (h_sec / 3600.0)
        human_net_per_hr = max(0, tp - fp) / (h_sec / 3600.0)
        trial_metrics.append({
            "trial_id": t["trial_id"],
            "arm": arm,
            "reviewer_model": t["reviewer_model"],
            "elapsed_sec": round(sec, 2),
            "items_reviewed": packet_items[arm],
            "packet_words": packet_words[arm],
            "tp": tp,
            "fp_focal": fp_focal,
            "fp_bg": fp_bg,
            "fn": fn,
            "tn_focal": tn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "useful_revivals_per_hr": round(useful_per_hr, 1),
            "net_useful_per_hr": round(net_per_hr, 1),
            "human_est_sec": round(h_sec, 1),
            "human_useful_per_hr": round(human_useful_per_hr, 2),
            "human_net_per_hr": round(human_net_per_hr, 2),
        })

    tm_fields = [
        "trial_id", "arm", "reviewer_model", "elapsed_sec", "items_reviewed", "packet_words",
        "tp", "fp_focal", "fp_bg", "fn", "tn_focal", "precision", "recall", "f1",
        "useful_revivals_per_hr", "net_useful_per_hr", "human_est_sec",
        "human_useful_per_hr", "human_net_per_hr",
    ]
    write_csv(os.path.join(views_dir, "trial_metrics.csv"), tm_fields, trial_metrics)
    return revival_rows, trial_metrics


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", default=ROWS)
    ap.add_argument("--views", default=VIEWS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("extract")
    sub.add_parser("seal")
    m = sub.add_parser("match")
    m.add_argument("--mode", choices=["text", "blocker"], required=True)
    p = sub.add_parser("packet")
    p.add_argument("--arm", choices=["unguided", "text", "blocker"], required=True)
    p.add_argument("--out", default="")
    sub.add_parser("score")
    args = ap.parse_args(argv)

    if args.cmd == "extract":
        n_pool, n_focal = extract_corpus(FORKS_DIR, args.rows)
        print("extracted %d dormant pool rows, %d focal rows (leakage check: ok)" % (n_pool, n_focal))
    elif args.cmd == "seal":
        comb, rows = compute_seal(args.rows)
        for r in rows:
            print("%-18s %s" % (r["file"], r["sha256"]))
    elif args.cmd == "match":
        res = match_text(args.rows) if args.mode == "text" else match_blocker(args.rows)
        print(json.dumps(res, indent=2))
    elif args.cmd == "packet":
        txt = build_packet(args.arm, args.rows)
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
            print("wrote %s (%d words)" % (args.out, len(txt.split())))
        else:
            sys.stdout.write(txt)
    elif args.cmd == "score":
        rev, tm = score_trials(args.rows, args.views)
        print("scored %d focal revivals across %d trials" % (len(rev), len(tm)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
