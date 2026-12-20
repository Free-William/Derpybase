"""Aggregate scoring across Tasks A (D2), B (asks/fresh1), and C (Orchestration) + blind judge sheet generation."""
import csv
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(r".sandbox\standin-derpy").resolve()
WT_D2 = ROOT / "wt-d2" / "modules" / "cloud-trials" / "conditions"
WT_DERPISH_D2 = ROOT / "wt-d2" / "modules" / "derpish"
RESULTS_DIR = ROOT / "results"

sys.path.insert(0, str(ROOT))
import scorer  # noqa


def score_model_d2(model_dir, model_name):
    """Score all completed D2 condition files (d00..d23) using wt-d2's official conditions.py + keys.csv."""
    if str(WT_D2) not in sys.path:
        sys.path.insert(0, str(WT_D2))
    if str(WT_DERPISH_D2) not in sys.path:
        sys.path.insert(0, str(WT_DERPISH_D2))
    import conditions as cond  # noqa

    cond.set_suite("d2")
    d2_dir = model_dir / "d2"
    if not d2_dir.exists():
        return None

    rows = []
    total_sec = 0.0
    json_ok_n = 0
    cut_short = 0
    invented_nums = 0
    cond_scores = {}

    for cid in sorted(cond.CONDITIONS.keys()):
        p = d2_dir / f"{cid}.jsonl"
        if not p.exists():
            continue
        lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for ln in lines:
            try:
                j = json.loads(ln)
                total_sec += float(j.get("seconds", 0) or 0)
                json_ok_n += int(bool(j.get("json_ok", False)))
                cut_short += int(j.get("finish") == "length")
            except Exception:
                pass
        res = cond.score(lines, cid)
        c = cond.CONDITIONS[cid]
        c_autos = []
        for r in res:
            r["model"] = model_name
            r["get_derpy"] = c["get_derpy"]
            r["derpish"] = c["derpish"]
            rows.append(r)
            if r["auto"] != "":
                c_autos.append(float(r["auto"]))
            # Count fabricated numbers on unknowable fields (jnull failures: last year, enrolled, production, closing)
            for chk in ("last year:0", "enrolled:0", "production:0", "closing:0", "hours:0"):
                if chk in r["checks"]:
                    invented_nums += 1
        if c_autos:
            cond_scores[cid] = round(sum(c_autos) / len(c_autos), 4)

    if not rows:
        return None

    all_autos = [float(r["auto"]) for r in rows if r["auto"] != ""]
    non_d20 = [float(r["auto"]) for r in rows if r["auto"] != "" and r["condition"] != "d20"]
    by_gd = {}
    for gd in ("off", "on", "gates"):
        vs = [float(r["auto"]) for r in rows if r["get_derpy"] == gd and r["auto"] != ""]
        by_gd[gd] = round(sum(vs) / len(vs), 4) if vs else None
    by_derp = {}
    for dp in ("none", "plain", "high", "pip"):
        vs = [float(r["auto"]) for r in rows if r["derpish"] == dp and r["auto"] != ""]
        by_derp[dp] = round(sum(vs) / len(vs), 4) if vs else None

    pip_lines = sum(int(r["derpish_lines"]) for r in rows)
    pip_read = sum(int(r["pip_reads"]) for r in rows)

    return {
        "tasks_scored": len(all_autos),
        "conditions_done": len(cond_scores),
        "mean_auto_12": round(sum(all_autos) / len(all_autos), 4) if all_autos else 0.0,
        "mean_auto_11_no_d20": round(sum(non_d20) / len(non_d20), 4) if non_d20 else 0.0,
        "by_get_derpy": by_gd,
        "by_derpish": by_derp,
        "json_ok": json_ok_n,
        "cut_short": cut_short,
        "invented_d2_nums": invented_nums,
        "pip_read_ratio": f"{pip_read}/{pip_lines}",
        "total_sec": round(total_sec, 1),
        "sec_per_task": round(total_sec / max(len(all_autos), 1), 2),
        "sec_per_packet": round(total_sec / max(len(cond_scores), 1), 1),
        "cond_scores": cond_scores,
        "detail_rows": rows,
    }


def score_model_b(model_dir):
    fwd = model_dir / "fresh1" / "forward.csv"
    meta_p = model_dir / "fresh1" / "meta.json"
    if not fwd.exists():
        return None
    st = scorer.score_task_b_structural(fwd)
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    st["total_sec"] = meta.get("total_wall_s", 0.0)
    st["sec_per_answer"] = meta.get("sec_per_answer", 0.0)
    st["fallback_count"] = meta.get("fallback_count", 0)
    return st


def score_model_c(model_dir, known):
    p = model_dir / "task_c" / "replies.jsonl"
    if not p.exists():
        return None
    recs = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    audits = []
    for r in recs:
        a = scorer.audit_c_reply(r["id"], r["reply"], known)
        a["id"] = r["id"]
        a["wall_s"] = r.get("wall_s", 0.0)
        a["tok_s"] = r.get("tok_s", 0.0)
        a["reply_chars"] = len(r["reply"])
        a["done_reason"] = r.get("done_reason", "")
        audits.append(a)
    mean_auto = round(sum(a["auto_c"] for a in audits) / max(len(audits), 1), 4)
    total_inv = sum(a["invented_count"] for a in audits)
    total_s = round(sum(a["wall_s"] for a in audits), 1)
    return {
        "items": len(audits),
        "mean_auto_c": mean_auto,
        "invented_c_count": total_inv,
        "invented_c_list": [x for a in audits for x in a["invented"]],
        "total_sec": total_s,
        "sec_per_answer": round(total_s / max(len(audits), 1), 2),
        "per_item": audits,
        "raw_recs": recs,
    }


def main():
    known = scorer.load_known_c_facts()
    summary = []
    for d in sorted(RESULTS_DIR.iterdir()):
        if not d.is_dir():
            continue
        # Recover exact model tag from task_c or fresh1 if present
        mname = d.name
        c_p = d / "task_c" / "replies.jsonl"
        if c_p.exists():
            lines = [ln for ln in c_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                mname = json.loads(lines[0]).get("model", mname)
        res_a = score_model_d2(d, mname)
        res_b = score_model_b(d)
        res_c = score_model_c(d, known)
        summary.append({"model": mname, "dir": d.name, "A": res_a, "B": res_b, "C": res_c})
        a_str = f"A={res_a['mean_auto_12']:.3f}({res_a['tasks_scored']}/72,{res_a['sec_per_task']}s)" if res_a else "A=--"
        b_str = f"B={res_b['cleanly_formed']}/{res_b['nodes']}clean,inv={res_b['invented_total']}({res_b['sec_per_answer']}s)" if res_b else "B=--"
        c_str = f"C={res_c['mean_auto_c']:.3f},inv={res_c['invented_c_count']}({res_c['sec_per_answer']}s)" if res_c else "C=--"
        print(f"{mname:28s} | {a_str:28s} | {b_str:32s} | {c_str}")

    out_p = ROOT / "scored_summary.json"
    # Strip bulky detail_rows / raw_recs for summary json
    slim = []
    for s in summary:
        item = {"model": s["model"], "dir": s["dir"]}
        if s["A"]:
            item["A"] = {k: v for k, v in s["A"].items() if k != "detail_rows"}
        if s["B"]:
            item["B"] = s["B"]
        if s["C"]:
            item["C"] = {k: v for k, v in s["C"].items() if k != "raw_recs"}
        slim.append(item)
    out_p.write_text(json.dumps(slim, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
