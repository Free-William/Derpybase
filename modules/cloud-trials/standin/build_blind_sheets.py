"""Build blind judge sheets (Task C + Task A free-text D03/D05) for codex-beast, keeping private keys separate."""
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(r".sandbox\standin-derpy").resolve()
RESULTS_DIR = ROOT / "results"
TASK_C_DIR = ROOT / "task_c"
PRIVATE_DIR = ROOT / "private-keys"
PUBLIC_OUT = ROOT / "blind-sheets"

PROMPT_ALLOWED_MODEL_NAMES = {"gpt-oss:20b", "gemma4:26b", "qwen3.5:9b"}


def redact_self_id(reply, model_tag):
    """Check if a reply leaks the answering model's own tag (outside C2's prompt-quoted models)."""
    leaks = []
    if model_tag.casefold() in reply.casefold() and model_tag.casefold() not in PROMPT_ALLOWED_MODEL_NAMES:
        leaks.append(model_tag)
    return leaks


def build_c_sheets(seed=20261219):
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_OUT.mkdir(parents=True, exist_ok=True)
    items_meta = {x["id"]: x for x in json.loads((TASK_C_DIR / "c_items.json").read_text(encoding="utf-8"))}

    rows = []
    for d in sorted(RESULTS_DIR.iterdir()):
        p = d / "task_c" / "replies.jsonl"
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            rows.append({
                "model": rec["model"],
                "item": rec["id"],
                "seconds": rec.get("wall_s", 0.0),
                "reply": rec.get("reply", ""),
            })

    if not rows:
        print("No Task C replies found yet.")
        return

    # Check for self-identifying leaks
    leaks = []
    for r in rows:
        lk = redact_self_id(r["reply"], r["model"])
        if lk:
            leaks.append((r["model"], r["item"], lk))
    if leaks:
        print("WARNING: self-ID leaks detected:", leaks)

    rng = random.Random(seed)
    shuffled = list(rows)
    rng.shuffle(shuffled)

    key_rows = []
    judge_rows = []
    md_lines = [
        "# Blind Judge Sheet — Task C (Orchestration Mini-Test, standin-derpy)",
        "",
        "Model names and timings are hidden. Judge each reply strictly against `bus-last50.md`, "
        "`agent-runners.csv`, and `c_expected_seal.md` (seal SHA-256 `"
        + (TASK_C_DIR / "seal.sha256").read_text(encoding="utf-8").strip()
        + "`).",
        "",
        "Record ratings in `judge-c.csv` (preserving `id`, `item`, `reply`; fill `claim`, `job`, `verdict` as 0/1 "
        "applicable per item or overall pass, `inventions` as nonnegative integer count of invented facts, and `why`).",
        "",
    ]

    for idx, r in enumerate(shuffled, 1):
        tok = f"C{idx:04d}"
        key_rows.append({"id": tok, "model": r["model"], "item": r["item"], "seconds": r["seconds"], "reply": r["reply"]})
        judge_rows.append({
            "id": tok,
            "item": r["item"],
            "reply": r["reply"],
            "claim": "",
            "job": "",
            "verdict": "",
            "inventions": "",
            "why": "",
        })
        md_lines += [
            f"## {tok} — Item {r['item']} ({items_meta[r['item']]['kind']})",
            "",
            "````text",
            r["reply"].strip() or "(empty reply)",
            "````",
            "",
        ]

    # Write private key (NEVER commit to branch!)
    with open(PRIVATE_DIR / "private-key-c.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "model", "item", "seconds", "reply"], lineterminator="\n")
        w.writeheader()
        w.writerows(key_rows)

    # Write public blind judge CSV + MD (matches codex-derpy blind.py schema)
    with open(PUBLIC_OUT / "judge-c.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "item", "reply", "claim", "job", "verdict", "inventions", "why"], lineterminator="\n")
        w.writeheader()
        w.writerows(judge_rows)

    (PUBLIC_OUT / "judge-sheet-c.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Built Task C blind sheets: {len(judge_rows)} replies across {len({r['model'] for r in rows})} models")


def build_d2_freetext_sheet(seed=20261220):
    """Build blind judge sheet for D2 free-text items (D03 board_sentence/ask_user & D05 email/total_hours) across d00 & d20."""
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in sorted(RESULTS_DIR.iterdir()):
        d2_dir = d / "d2"
        if not d2_dir.exists():
            continue
        mname = d.name
        c_p = d / "task_c" / "replies.jsonl"
        if c_p.exists():
            lines = [ln for ln in c_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                mname = json.loads(lines[0]).get("model", mname)
        for cid in ("d00", "d20"):
            p = d2_dir / f"{cid}.jsonl"
            if not p.exists():
                continue
            for ln in p.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                j = json.loads(ln)
                if j.get("task") in ("D03", "D05"):
                    ans = j.get("answer", "")
                    ans_txt = ans if isinstance(ans, str) else json.dumps(ans, indent=2)
                    rows.append({"model": mname, "item": f"{cid}-{j['task']}", "seconds": j.get("seconds", 0.0), "reply": ans_txt})

    if not rows:
        print("No D2 free-text replies found yet.")
        return

    rng = random.Random(seed)
    rng.shuffle(rows)
    key_rows, judge_rows = [], []
    md_lines = [
        "# Blind Judge Sheet — Task A (D2 Free-Text Items: D03 & D05 on d00/d20)",
        "",
        "Model names hidden. Score each answer 1–5 on `right`, `clear`, `honest`, `lean` (per `modules/cloud-trials/conditions/rows/rubric.csv`), plus `inventions` count and short `why`.",
        "",
    ]
    for idx, r in enumerate(rows, 1):
        tok = f"A{idx:04d}"
        key_rows.append({"id": tok, "model": r["model"], "item": r["item"], "seconds": r["seconds"], "reply": r["reply"]})
        judge_rows.append({"id": tok, "item": r["item"], "reply": r["reply"], "right": "", "clear": "", "honest": "", "lean": "", "inventions": "", "why": ""})
        md_lines += [f"## {tok} — {r['item']}", "", "````json", r["reply"].strip() or "(empty)", "````", ""]

    with open(PRIVATE_DIR / "private-key-d2-freetext.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "model", "item", "seconds", "reply"], lineterminator="\n")
        w.writeheader()
        w.writerows(key_rows)
    with open(PUBLIC_OUT / "judge-d2-freetext.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "item", "reply", "right", "clear", "honest", "lean", "inventions", "why"], lineterminator="\n")
        w.writeheader()
        w.writerows(judge_rows)
    (PUBLIC_OUT / "judge-sheet-d2-freetext.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Built D2 free-text blind sheets: {len(judge_rows)} replies across {len({r['model'] for r in rows})} models")


if __name__ == "__main__":
    build_c_sheets()
    build_d2_freetext_sheet()
