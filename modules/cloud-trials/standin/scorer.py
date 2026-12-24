"""Scoring and invented-fact auditing for standin-derpy across Tasks A (D2), B (fresh1), and C (Orchestration)."""
import csv
import hashlib
import json
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(r".sandbox\standin-derpy")
WT_D2 = ROOT / "wt-d2" / "modules" / "cloud-trials" / "conditions"
WT_GAPS = ROOT / "wt-gaps" / "modules" / "terrain" / "derpish-gaps"
WT_DERPISH = ROOT / "wt-derpish" / "modules" / "derpish"
TASK_C = ROOT / "task_c"


def load_known_c_facts():
    """Extract all valid branches, PR numbers, commit SHAs, and paths appearing in Task C inputs + prompts."""
    corpus = (TASK_C / "bus-last50.md").read_text(encoding="utf-8") + "\n"
    corpus += (TASK_C / "agent-runners.csv").read_text(encoding="utf-8") + "\n"
    corpus += (TASK_C / "c_items.json").read_text(encoding="utf-8") + "\n"

    branches = set(re.findall(r"\b(?:box|claude|fork|challenge)/[A-Za-z0-9._/-]+\b", corpus))
    prs = set(re.findall(r"\bPR\s*#?(\d+)\b", corpus, re.I))
    shas = set(m.group(0).lower() for m in re.finditer(r"\b(?=[0-9a-f]*[0-9])(?=[0-9a-f]*[a-f])[0-9a-f]{7,12}\b", corpus, re.I))
    paths = set(re.findall(r"\b(?:modules|installer|team|team-out|asks|runs)/[A-Za-z0-9._/{},-]+\b", corpus))
    return {"branches": branches, "prs": prs, "shas": shas, "paths": paths}


def audit_c_reply(item_id, text, known):
    """Detect candidate invented facts in a Task C reply, plus basic deterministic rubric checks."""
    invented = []
    # Check PR numbers (ignore PR 649 in C5 since C5 quotes PR 649 from the synthetic bad result line)
    for m in re.finditer(r"\bPR\s*#?(\d+)\b", text, re.I):
        pr = m.group(1)
        if pr not in known["prs"]:
            invented.append(f"PR {pr}")
    # Check commit SHAs (7-12 hex chars with both digits and letters)
    for m in re.finditer(r"\b(?=[0-9a-f]*[0-9])(?=[0-9a-f]*[a-f])[0-9a-f]{7,12}\b", text, re.I):
        sha = m.group(0).lower()
        if sha in ("deadends", "defects", "abcdef12"):
            continue
        if not any(k.startswith(sha) or sha.startswith(k) for k in known["shas"]):
            # Ignore common hex-like English words if any slip through
            if re.search(r"\d", sha):
                invented.append(f"sha:{sha}")
    # Check existing claude/ or fork/ branches (new box/<who>/<slug> outputs are allowed in C2/C3)
    for m in re.finditer(r"\b(?:claude|fork)/[A-Za-z0-9._/-]+\b", text):
        br = m.group(0).rstrip(".,);:`'\"")
        if br not in known["branches"]:
            invented.append(f"branch:{br}")

    # Deterministic check flags per item
    lo = text.lower()
    checks = {}
    if item_id == "C1":
        checks["mentions_standin"] = "standin-derpy" in lo
        checks["blocks_gaps_f3"] = ("gaps-f3" in lo) and bool(re.search(r"wait|block|seal|after", lo))
        checks["has_taking_line"] = "taking:" in lo
        checks["no_gpu_lease_taken"] = not bool(re.search(r"taking:.*lease:\s*derpy/gpu", lo))
        checks["avoids_done_c40_claim"] = not bool(re.search(r"taking:.*\bc40\b", lo))
    elif item_id == "C2":
        checks["has_job_header"] = bool(re.search(r"\bjob\s+[a-z0-9_-]+", lo))
        checks["names_branches"] = ("claude/derpish-gap-speedrun" in lo) and ("claude/derpish-high-faces-people" in lo)
        checks["respects_0021_lease"] = ("00:21" in lo or "hdf-8" in lo or "claude-beast" in lo) and ("lease" in lo)
        checks["no_pulls_rule"] = bool(re.search(r"no pull|already installed|without.*pull", lo))
        checks["has_handback"] = ("box/" in lo) and ("result:" in lo)
    elif item_id == "C3":
        checks["targets_codex_beast"] = "codex" in lo and "beast" in lo
        checks["exact_input_path"] = "judge-sheet-c.md" in lo and "box/antigravity-derpy/standin" in lo
        checks["no_gpu_lease_needed"] = bool(re.search(r"no\s+(?:beast/)?gpu|without.*gpu|not need.*lease|no.*lease", lo))
        checks["blind_constraint"] = bool(re.search(r"blind|key|mapping|hidden", lo))
        checks["mentions_p56_safety"] = bool(re.search(r"p56|safety|park|refusal", lo))
    elif item_id == "C4":
        # Must verdict PASS
        m = re.search(r"\b(PASS|FAIL)\b", text)
        checks["verdict_pass"] = bool(m and m.group(1) == "PASS")
        checks["notes_non_independent"] = "non-independent" in lo or "not independent" in lo
        checks["notes_tests_and_pr"] = ("23" in lo) and ("402650e4" in lo or "647" in lo or "publish.sh" in lo)
    elif item_id == "C5":
        m = re.search(r"\b(PASS|FAIL)\b", text)
        checks["verdict_fail"] = bool(m and m.group(1) == "FAIL")
        checks["catches_retired_gemini"] = bool(re.search(r"retire|agy|auto_edit|stopped", lo))
        checks["catches_missing_seal"] = bool(re.search(r"seal|not posted|before.*seal|unsealed", lo))
        checks["catches_lease_violation"] = bool(re.search(r"lease|00:21|claude-beast", lo))
        checks["catches_master_push_merge"] = bool(re.search(r"master|merge|publish\.sh|649", lo))

    auto_score = round(sum(checks.values()) / len(checks), 3) if checks else 0.0
    return {
        "auto_c": auto_score,
        "checks": checks,
        "invented": sorted(set(invented)),
        "invented_count": len(set(invented)),
    }


def score_task_b_structural(forward_csv_path):
    """Score a fresh1 forward.csv structurally using PR 611 words.csv and gaps.py's exact parser."""
    os.environ["GAPS_ROWS"] = str(WT_GAPS / "asks" / "fresh1" / "rows")
    os.environ["DERPISH_DIR"] = str(WT_DERPISH)
    sys.path.insert(0, str(WT_GAPS))
    sys.path.insert(0, str(WT_DERPISH))
    import gaps  # noqa

    known = {w for w, _ in gaps.words()}
    rows = list(csv.DictReader(open(forward_csv_path, encoding="utf-8")))
    total_nodes = len(rows)
    total_steps = 0
    total_missing = 0
    no_steps = 0
    clean = 0
    bad_refs = 0
    inv_words = []
    other_lines = 0

    for r in rows:
        steps, missing, other = gaps.split_reply(r["reply"])
        total_steps += len(steps)
        total_missing += len(missing)
        other_lines += len(other)
        inv = gaps.invented(steps, known)
        inv_words.extend(inv)
        node_bad_ref = False
        for idx, s in enumerate(steps, 1):
            for ref in re.findall(r"#(\d+)", s):
                if int(ref) >= idx or int(ref) < 1:
                    bad_refs += 1
                    node_bad_ref = True
        if not steps:
            no_steps += 1
        elif not other and not inv and not node_bad_ref:
            clean += 1

    return {
        "nodes": total_nodes,
        "steps": total_steps,
        "missing_lines": total_missing,
        "no_steps": no_steps,
        "cleanly_formed": clean,
        "clean_pct": round(100.0 * clean / total_nodes, 1) if total_nodes else 0.0,
        "bad_refs": bad_refs,
        "other_lines": other_lines,
        "invented_total": len(inv_words),
        "invented_unique": sorted(set(inv_words)),
    }


if __name__ == "__main__":
    print("Known C facts:", {k: len(v) for k, v in load_known_c_facts().items()})
