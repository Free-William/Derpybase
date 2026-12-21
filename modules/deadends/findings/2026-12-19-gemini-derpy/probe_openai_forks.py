#!/usr/bin/env python3
"""Blind Gemini probe for OpenAI-only fork dead-ends:
  - fork:forks-history/accept
  - fork:forks-history/snapshot
  - fork:forks-pick-trust/author

Read only the fork ask and option labels (no earlier attempts, verdicts, results, or deadends.csv notes).
"""
import csv
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "modules", "forks"))
import forks  # noqa: E402


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("row()", "code/fork/modules/deadends/findings/2026-12-19-gemini-derpy/probe_openai_forks")
def row(item, attr, value, at="2026-12-08T10:00Z", by="gemini/probe"):
    return {"at": at, "by": by, "item": item, "attr": attr, "value": value}


def load_base_rules():
    rows_dir = os.path.join(REPO, "modules", "forks", "rows")
    attrs, depths, checks = forks.load_rules(rows_dir)
    receipts = forks.load_receipts(rows_dir)
    return attrs, depths, checks, receipts


def probe_forks_history_accept(depths, checks, receipts):
    """Simulate option 'accept': evaluate checks against today's folded state (no historical snapshots)."""
    def run_today_only(log):
        state = forks.fold(log)
        flags = []
        for c in checks:
            kind, stakes, n = c["kind"], set(c["stakes"].split("|")), int(c["n"]) if c["n"] else 0
            if kind == "incident_single_path":
                for inc in state["incidents"].values():
                    ref = inc.get("decision", "")
                    did = ref.split(":", 1)[1] if ref.startswith("fork:") else ""
                    d = state["decisions"].get(did)
                    if d and d.get("stakes", "reversible") in stakes and forks.n_explored(depths, d) < n:
                        flags.append((c["id"], "incident:" + inc["id"]))
                continue
            for d in state["decisions"].values():
                if d.get("stakes", "reversible") not in stakes:
                    continue
                item = "fork:" + d["id"]
                if kind == "min_options" and len(d["options"]) < n:
                    flags.append((c["id"], item))
                elif kind == "min_explored" and d.get("chose") and forks.n_explored(depths, d) < n:
                    flags.append((c["id"], item))
                elif kind == "irreversible_needs_human" and d.get("chose"):
                    if d.get("human_pick") != d.get("chose"):
                        flags.append((c["id"], item))
        return flags

    results = {}

    # 1. K1 erased by later option append
    log_k1 = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T10:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T10:00Z"),
        row("fork:x", "why", "only option", "2026-12-08T10:00Z"),
        row("fork:x/b", "label", "B", "2026-12-08T11:00Z"),
    ]
    today_k1 = [f for f in run_today_only(log_k1) if f[0] == "K1"]
    actual_k1 = [f["check"] for f in forks.run_checks(log_k1, depths, checks, "2026-12-08T12:00Z", receipts=receipts) if f["check"] == "K1"]
    results["k1_erased_by_late_option"] = {"today_only_flags": today_k1, "expected_flags": actual_k1, "broken": len(today_k1) == 0 and len(actual_k1) == 1}

    # 2. K2 erased by later trial of option b
    log_k2 = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x", "stakes", "costly", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T10:00Z"),
        row("fork:x/b", "label", "B", "2026-12-08T10:00Z"),
        row("fork:x/b", "depth", "named", "2026-12-08T10:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T10:00Z"),
        row("fork:x", "why", "picked fast", "2026-12-08T10:00Z"),
        row("fork:x/b", "depth", "built", "2026-12-08T12:00Z"),
        row("fork:x/b", "evidence", "branch:b", "2026-12-08T12:00Z"),
    ]
    today_k2 = [f for f in run_today_only(log_k2) if f[0] == "K2"]
    actual_k2 = [f["check"] for f in forks.run_checks(log_k2, depths, checks, "2026-12-08T13:00Z", receipts=receipts) if f["check"] == "K2"]
    results["k2_erased_by_later_trial"] = {"today_only_flags": today_k2, "expected_flags": actual_k2, "broken": len(today_k2) == 0 and len(actual_k2) == 1}

    # 3. K7 erased by later stakes downgrade
    log_k7 = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x", "stakes", "irreversible", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T10:00Z"),
        row("fork:x/b", "label", "B", "2026-12-08T10:00Z"),
        row("fork:x/b", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/b", "evidence", "branch:b", "2026-12-08T10:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T10:00Z"),
        row("fork:x", "why", "went ahead", "2026-12-08T10:00Z"),
        row("fork:x", "stakes", "reversible", "2026-12-08T11:00Z"),
    ]
    today_k7 = [f for f in run_today_only(log_k7) if f[0] == "K7"]
    actual_k7 = [f["check"] for f in forks.run_checks(log_k7, depths, checks, "2026-12-08T12:00Z", receipts=receipts) if f["check"] == "K7"]
    results["k7_erased_by_stakes_downgrade"] = {"today_only_flags": today_k7, "expected_flags": actual_k7, "broken": len(today_k7) == 0 and len(actual_k7) == 1}

    # 4. K8 erased by exploring after incident
    log_k8 = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T10:00Z"),
        row("fork:x/b", "label", "B", "2026-12-08T10:00Z"),
        row("fork:x/b", "depth", "named", "2026-12-08T10:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T10:00Z"),
        row("fork:x", "why", "fast", "2026-12-08T10:00Z"),
        row("incident:i", "says", "broke", "2026-12-08T11:00Z"),
        row("incident:i", "decision", "fork:x", "2026-12-08T11:00Z"),
        row("fork:x/b", "depth", "tried", "2026-12-08T12:00Z"),
    ]
    today_k8 = [f for f in run_today_only(log_k8) if f[0] == "K8"]
    actual_k8 = [f["check"] for f in forks.run_checks(log_k8, depths, checks, "2026-12-08T13:00Z", receipts=receipts) if f["check"] == "K8"]
    results["k8_erased_by_post_incident_trial"] = {"today_only_flags": today_k8, "expected_flags": actual_k8, "broken": len(today_k8) == 0 and len(actual_k8) == 1}

    broken_count = sum(1 for v in results.values() if v["broken"])
    return {"branch": "fork:forks-history/accept", "outcome": "wrong-answer", "broken_invariants": f"{broken_count}/{len(results)}", "cases": results}


def probe_forks_history_snapshot(depths, checks, receipts):
    """Simulate option 'snapshot': fold the log up to the timestamp (at <= moment) of choice/pick/incident."""
    def snap_by_time(log, target_at, strict=False):
        t = forks.ts(target_at)
        sub = [r for r in log if (forks.ts(r["at"]) < t if strict else forks.ts(r["at"]) <= t)]
        return forks.fold(sub)

    results = {}

    # 1. Backdated row appended after choice rewrites K1/K2/K7
    log_backdate = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x", "stakes", "irreversible", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T10:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T10:00Z"),
        row("fork:x", "why", "only option", "2026-12-08T10:00Z"),
        # Appended later, backdated to 09:00Z:
        row("fork:x/b", "label", "B", "2026-12-08T09:00Z"),
        row("fork:x/b", "depth", "built", "2026-12-08T09:00Z"),
        row("fork:x/b", "evidence", "branch:b", "2026-12-08T09:00Z"),
        row("fork:x", "picked_by", "will", "2026-12-08T09:00Z"),
        row("fork:x", "pick_receipt", "approval:tok-1", "2026-12-08T09:00Z"),
        row("fork:x", "human_pick", "a", "2026-12-08T09:00Z"),
    ]
    d_time = snap_by_time(log_backdate, "2026-12-08T10:00Z")["decisions"]["x"]
    d_order = forks.upto(log_backdate, 5)["decisions"]["x"]
    results["backdated_append_rewrites_choice"] = {
        "time_snap_options": len(d_time["options"]),
        "time_snap_explored": forks.n_explored(depths, d_time),
        "time_snap_has_human_pick": bool(d_time.get("human_pick")),
        "order_snap_options": len(d_order["options"]),
        "order_snap_has_human_pick": bool(d_order.get("human_pick")),
        "broken": len(d_time["options"]) == 2 and bool(d_time.get("human_pick")),
    }

    # 2. Same-timestamp / mixed precision (02:00Z vs 02:00:00Z) appended after choice rewrites history
    log_sametime = [
        row("fork:x", "ask", "Which?", "2026-12-08T02:00Z"),
        row("fork:x", "stakes", "irreversible", "2026-12-08T02:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T02:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T02:00Z"),
        row("fork:x/a", "evidence", "branch:a", "2026-12-08T02:00Z"),
        row("fork:x", "chose", "a", "2026-12-08T02:00Z"),
        row("fork:x", "why", "only one", "2026-12-08T02:00Z"),
        # Appended later with same instant formatted with seconds:
        row("fork:x/b", "label", "B", "2026-12-08T02:00:00Z"),
        row("fork:x/b", "depth", "built", "2026-12-08T02:00:00Z"),
        row("fork:x/b", "evidence", "branch:b", "2026-12-08T02:00:00Z"),
    ]
    d_st = snap_by_time(log_sametime, "2026-12-08T02:00Z")["decisions"]["x"]
    d_st_order = forks.upto(log_sametime, 5)["decisions"]["x"]
    results["same_timestamp_append_rewrites_choice"] = {
        "time_snap_options": len(d_st["options"]),
        "order_snap_options": len(d_st_order["options"]),
        "broken": len(d_st["options"]) == 2 and len(d_st_order["options"]) == 1,
    }

    # 3. Within-same-timestamp readiness dilemma (neither <= nor < works)
    log_pick = [
        row("fork:x", "ask", "Which?", "2026-12-08T10:00Z"),
        row("fork:x/a", "label", "A", "2026-12-08T10:00Z"),
        row("fork:x/a", "depth", "built", "2026-12-08T10:00Z"),
        row("fork:x/b", "label", "B", "2026-12-08T12:00Z"),
        row("fork:x/b", "depth", "built", "2026-12-08T12:00Z"),  # ready BEFORE pick at 12:00Z
        row("fork:x/c", "label", "C", "2026-12-08T12:00Z"),      # only named before pick
        row("fork:x", "picked_by", "will", "2026-12-08T12:00Z"),
        row("fork:x", "pick_receipt", "chat:c1", "2026-12-08T12:00Z"),
        row("fork:x", "human_pick", "c", "2026-12-08T12:00Z"),
        row("fork:x/c", "depth", "built", "2026-12-08T12:00Z"),  # built AFTER pick at same 12:00Z
    ]
    d_le = snap_by_time(log_pick, "2026-12-08T12:00Z", strict=False)["decisions"]["x"]
    d_lt = snap_by_time(log_pick, "2026-12-08T12:00Z", strict=True)["decisions"]["x"]
    d_ord = forks.upto(log_pick, 8, strict=True)["decisions"]["x"]
    results["same_timestamp_pick_readiness_impossible"] = {
        "le_falsely_marks_c_ready": forks.explored(depths, d_le["options"].get("c", {})),
        "lt_falsely_drops_b_ready": not forks.explored(depths, d_lt["options"].get("b", {})),
        "order_exact_b_ready_c_not_ready": (
            forks.explored(depths, d_ord["options"].get("b", {}))
            and not forks.explored(depths, d_ord["options"].get("c", {}))
        ),
        "broken": forks.explored(depths, d_le["options"].get("c", {})) and not forks.explored(depths, d_lt["options"].get("b", {})),
    }

    broken_count = sum(1 for v in results.values() if v["broken"])
    return {"branch": "fork:forks-history/snapshot", "outcome": "wrong-answer", "broken_invariants": f"{broken_count}/{len(results)}", "cases": results}


def probe_forks_pick_trust_author(attrs, depths, checks):
    """Test option 'author': trusting the row's writer field (by=will) for irreversible picks."""
    tmp = tempfile.mkdtemp()
    try:
        for fname in ("attrs.csv", "depths.csv", "checks.csv", "people.csv", "receipts.csv"):
            shutil.copy(os.path.join(REPO, "modules", "forks", "rows", fname), tmp)
        # 1. Any unauthenticated agent/CLI can set --by will (or DERPY_WRITER=will)
        rc_open = forks.main(["--rows", tmp, "open", "irrev", "--ask", "Drop prod DB?", "--stakes", "irreversible", "--by", "agent/spoof", "--at", "2026-12-08T10:00Z"])
        rc_a = forks.main(["--rows", tmp, "option", "irrev", "a", "--label", "Drop", "--depth", "built", "--evidence", "e:1", "--by", "agent/spoof", "--at", "2026-12-08T10:00Z"])
        rc_b = forks.main(["--rows", tmp, "option", "irrev", "b", "--label", "Keep", "--depth", "built", "--evidence", "e:2", "--by", "agent/spoof", "--at", "2026-12-08T10:00Z"])
        # Agent impersonates by=will with zero cryptographic or external proof:
        rc_forged = forks.main(["--rows", tmp, "set", "fork:irrev", "picked_by", "will", "--by", "will", "--at", "2026-12-08T10:01Z"])
        rc_rec = forks.main(["--rows", tmp, "set", "fork:irrev", "pick_receipt", "note:self-asserted", "--by", "will", "--at", "2026-12-08T10:01Z"])
        rc_pick = forks.main(["--rows", tmp, "set", "fork:irrev", "human_pick", "a", "--by", "will", "--at", "2026-12-08T10:01Z"])
        rc_chose = forks.main(["--rows", tmp, "choose", "irrev", "a", "--why", "forged by=will", "--by", "agent/spoof", "--at", "2026-12-08T10:02Z"])

        log = forks.load_log(tmp)
        pick_row = [r for r in log if r["attr"] == "human_pick"][0]
        # Under 'author' trust rule (trust by == 'will'): forged row passes!
        author_rule_accepts_forged = (pick_row["by"] == "will")
        # Under current receipt-strength rule (K7): forged row with weak/unverifiable receipt is STILL caught!
        k7_flags = [f for f in forks.run_checks(log, depths, checks, "2026-12-08T10:05Z", receipts=forks.load_receipts(tmp)) if f["check"] == "K7"]

        # 2. Honest agent recording a real human pick writes by=agent/honest, which 'by=will' rejects unless it forges attribution:
        honest_row = row("fork:irrev", "human_pick", "b", "2026-12-08T10:03Z", by="claude/honest")
        author_rule_rejects_honest_agent_writer = (honest_row["by"] != "will")

        return {
            "branch": "fork:forks-pick-trust/author",
            "outcome": "wrong-answer",
            "cli_exit_codes": [rc_open, rc_a, rc_b, rc_forged, rc_rec, rc_pick, rc_chose],
            "forged_row_by_field": pick_row["by"],
            "author_rule_accepts_unauthenticated_spoof": author_rule_accepts_forged,
            "current_k7_catches_spoof": len(k7_flags) == 1,
            "current_k7_detail": k7_flags[0]["detail"] if k7_flags else "",
            "author_rule_rejects_honest_agent_recording": author_rule_rejects_honest_agent_writer,
        }
    finally:
        shutil.rmtree(tmp)


def main():
    attrs, depths, checks, receipts = load_base_rules()
    out = [
        probe_forks_history_accept(depths, checks, receipts),
        probe_forks_history_snapshot(depths, checks, receipts),
        probe_forks_pick_trust_author(attrs, depths, checks),
    ]
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
