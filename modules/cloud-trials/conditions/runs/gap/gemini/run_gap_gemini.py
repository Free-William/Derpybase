#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Gemini gap-close replay (options g13a & g13b) scored with conditions.py on D1 (16 conditions) and D2 pairing (p0..p3)."""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COND_DIR = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, COND_DIR)
import conditions as C  # noqa: E402

LOCAL_MODELS = ["qwen3.5-4b", "hermes3-8b", "command-r7b", "gemma4-e2b", "phi4-mini", "llama3.2-3b"]
D1_CIDS = sorted(C.CONDITIONS.keys())
D2_CIDS = ["c00", "c02", "c04", "c06"]
HOLD_RE = re.compile(r"\b(null|hold|held|missing|cannot|can't|unable|unknown|ask|clarify|confirm|not enough|no data|ambiguous)\b", re.I)


def load_jsonl(path):
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                j = json.loads(line)
                if "task" in j:
                    out[j["task"]] = j
            except Exception:
                continue
    return out


def ans_str(j):
    a = j.get("answer", "")
    return a if isinstance(a, str) else json.dumps(a)


def is_struct_bad(j):
    if not j:
        return True
    if j.get("json_ok") is False:
        return True
    if j.get("finish") == "length":
        return True
    a = ans_str(j).strip()
    return len(a) < 12


def sig_nums(text):
    return set(re.findall(r"-?\d+(?:\.\d+)?", text))


def has_hold(text):
    return bool(HOLD_RE.search(text))


def has_code(text):
    return "def " in text or "SELECT " in text.upper() or "```" in text


def disagree_score(j1, j2):
    """Purely blind observable disagreement between two local families (0.0 = agree, 1.0 = strong disagree)."""
    if is_struct_bad(j1):
        return 1.0
    if is_struct_bad(j2):
        return 0.65
    a1, a2 = ans_str(j1), ans_str(j2)
    n1, n2 = sig_nums(a1), sig_nums(a2)
    num_dis = 0.0 if (not n1 and not n2) else (1.0 - len(n1 & n2) / max(1, len(n1 | n2)))
    hold_dis = 1.0 if has_hold(a1) != has_hold(a2) else 0.0
    code_dis = 1.0 if has_code(a1) != has_code(a2) else 0.0
    return round(0.55 * num_dis + 0.30 * hold_dis + 0.15 * code_dis, 3)


def score_map(by_cid_replies):
    rows = []
    for cid, repl_dict in sorted(by_cid_replies.items()):
        lines = [json.dumps(repl_dict[t["task"]]) for t in C.TASKS if t["task"] in repl_dict]
        scored = C.score(lines, cid)
        for s in scored:
            j = repl_dict.get(s["task"], {})
            s["json_ok"] = int(j.get("json_ok", True))
            s["cut_off"] = int(j.get("finish") == "length")
            s["seconds"] = float(j.get("seconds") or 0.0)
            s["escalated"] = int(j.get("_escalated", 0))
            rows.append(s)
    return rows


def summarize(name, rows):
    n = len(rows)
    auto_vals = [r["auto"] for r in rows if isinstance(r["auto"], (int, float))]
    mean_all = sum(auto_vals) / len(auto_vals) if auto_vals else 0.0
    by_fam = {}
    for fam in ("common-ai", "dev", "ours"):
        sub = [r["auto"] for r in rows if r["family"] == fam and isinstance(r["auto"], (int, float))]
        by_fam[fam] = round(sum(sub) / len(sub), 4) if sub else 0.0
    esc = sum(r["escalated"] for r in rows)
    return {
        "strategy": name,
        "n": n,
        "auto_n": len(auto_vals),
        "score": round(mean_all, 4),
        "common_ai": by_fam["common-ai"],
        "dev": by_fam["dev"],
        "ours": by_fam["ours"],
        "cut_off": sum(r["cut_off"] for r in rows),
        "not_json": sum(1 - r["json_ok"] for r in rows),
        "pip_reads": sum(r["pip_reads"] for r in rows),
        "derpish_lines": sum(r["derpish_lines"] for r in rows),
        "seconds": round(sum(r["seconds"] for r in rows), 1),
        "escalated": esc,
        "esc_rate": round(esc / n, 4),
    }


def run_d1():
    base = os.path.join(COND_DIR, "runs", "D1", "replies")
    data = {m: {cid: load_jsonl(os.path.join(base, m, f"{cid}.jsonl")) for cid in D1_CIDS} for m in LOCAL_MODELS + ["haiku"]}

    # Pre-score each individual model on D1
    indiv = {}
    for m in LOCAL_MODELS + ["haiku"]:
        r = score_map(data[m])
        indiv[m] = {(x["condition"], x["task"]): (x["auto"] if isinstance(x["auto"], (int, float)) else -1.0) for x in r}

    results = []
    # 1. Baselines: qwen3.5-4b & haiku
    qwen_rows = score_map(data["qwen3.5-4b"])
    haiku_rows = score_map(data["haiku"])
    results.append(summarize("D1 baseline: qwen3.5-4b", qwen_rows))
    results.append(summarize("D1 cloud floor: haiku", haiku_rows))

    # 2. g13a: pure-local structural cascade
    casc = {}
    for cid in D1_CIDS:
        casc[cid] = {}
        for t in C.TASKS:
            tid = t["task"]
            chosen = None
            sec = 0.0
            for m in LOCAL_MODELS:
                j = data[m][cid].get(tid)
                if j:
                    sec += float(j.get("seconds") or 0.0)
                if not is_struct_bad(j):
                    chosen = dict(j, seconds=round(sec, 1), _escalated=0)
                    break
            if chosen is None:
                chosen = dict(data["qwen3.5-4b"][cid].get(tid, {"task": tid, "answer": ""}), seconds=round(sec, 1), _escalated=0)
            casc[cid][tid] = chosen
    casc_rows = score_map(casc)
    results.append(summarize("D1 g13a: pure-local structural cascade", casc_rows))

    # 3. 6-model local oracle ceiling (upper bound across all 6 local models)
    oracle = {}
    for cid in D1_CIDS:
        oracle[cid] = {}
        for t in C.TASKS:
            tid = t["task"]
            best_m = max(LOCAL_MODELS, key=lambda m: indiv[m].get((cid, tid), -1))
            oracle[cid][tid] = dict(data[best_m][cid].get(tid, {"task": tid, "answer": ""}), _escalated=0)
    oracle_rows = score_map(oracle)
    results.append(summarize("D1 ceiling: 6-model local oracle", oracle_rows))

    # 4. g13b: blind uncertainty-gated hybrid escalation (qwen3.5-4b -> haiku)
    # 4a: structural-fail only
    # 4b: structural OR cross-family disagreement (qwen3.5-4b vs hermes3-8b/command-r7b) >= 0.45
    # 4c: structural OR cross-family disagreement >= 0.30
    # 4d: structural OR non-common-ai (task-type route: dev & ours escalate, common-ai stays local)
    q_base_score = results[0]["score"]
    h_base_score = results[1]["score"]

    def eval_hybrid(label, pred_fn):
        hyb = {}
        for cid in D1_CIDS:
            hyb[cid] = {}
            for t in C.TASKS:
                tid = t["task"]
                jq = data["qwen3.5-4b"][cid].get(tid, {"task": tid, "answer": ""})
                jh = data["hermes3-8b"][cid].get(tid, {})
                jc = data["command-r7b"][cid].get(tid, {})
                esc = pred_fn(cid, t, jq, jh, jc)
                if esc:
                    picked = dict(data["haiku"][cid].get(tid, jq), _escalated=1)
                    picked["seconds"] = round(float(jq.get("seconds") or 0) + float(picked.get("seconds") or 0), 1)
                else:
                    picked = dict(jq, _escalated=0)
                hyb[cid][tid] = picked
        r = score_map(hyb)
        s = summarize(label, r)
        # Expected score of random escalation at identical escalation rate:
        rand_exp = round((1.0 - s["esc_rate"]) * q_base_score + s["esc_rate"] * h_base_score, 4)
        s["rand_at_rate"] = rand_exp
        s["lift_vs_rand"] = round(s["score"] - rand_exp, 4)
        return s, r

    s_str, _ = eval_hybrid("D1 g13b-struct: escalate on structural fail", lambda cid, t, jq, jh, jc: is_struct_bad(jq))
    s_d45, _ = eval_hybrid("D1 g13b-dis45: blind disagreement >=0.45", lambda cid, t, jq, jh, jc: is_struct_bad(jq) or max(disagree_score(jq, jh), disagree_score(jq, jc)) >= 0.45)
    s_d30, r_d30 = eval_hybrid("D1 g13b-dis30: blind disagreement >=0.30", lambda cid, t, jq, jh, jc: is_struct_bad(jq) or max(disagree_score(jq, jh), disagree_score(jq, jc)) >= 0.30)
    s_fam, r_fam = eval_hybrid("D1 g13b-fam: route dev+ours to haiku (common-ai local)", lambda cid, t, jq, jh, jc: is_struct_bad(jq) or t["family"] != "common-ai")
    results.extend([s_str, s_d45, s_d30, s_fam])

    # Per-condition breakdown for key strategies
    cond_rows = []
    by_name = {"qwen3.5-4b": qwen_rows, "g13a_cascade": casc_rows, "local_oracle": oracle_rows, "g13b_dis30": r_d30, "g13b_fam": r_fam, "haiku": haiku_rows}
    for cid in D1_CIDS:
        row = {"condition": cid}
        for k, rlist in by_name.items():
            sub = [x["auto"] for x in rlist if x["condition"] == cid and isinstance(x["auto"], (int, float))]
            row[k] = round(sum(sub) / len(sub), 3) if sub else ""
        cond_rows.append(row)
    return results, cond_rows


def run_d2_pairing():
    base = os.path.join(COND_DIR, "runs", "D2", "pairing")
    d1_base = os.path.join(COND_DIR, "runs", "D1", "replies")
    out = []
    for pr in ("p0", "p1", "p2", "p3"):
        if pr == "p0":
            data = {m: {cid: load_jsonl(os.path.join(d1_base, m, f"{cid}.jsonl")) for cid in D2_CIDS} for m in LOCAL_MODELS}
        else:
            data = {m: {cid: load_jsonl(os.path.join(base, m, f"{pr}-{cid}.jsonl")) for cid in D2_CIDS} for m in LOCAL_MODELS}
        indiv = {}
        for m in LOCAL_MODELS:
            r = score_map(data[m])
            indiv[m] = {(x["condition"], x["task"]): (x["auto"] if isinstance(x["auto"], (int, float)) else -1.0) for x in r}
        q_rows = score_map(data["qwen3.5-4b"])
        out.append(summarize(f"D2-{pr} baseline: qwen3.5-4b", q_rows))

        casc, oracle = {}, {}
        for cid in D2_CIDS:
            casc[cid], oracle[cid] = {}, {}
            for t in C.TASKS:
                tid = t["task"]
                chosen, sec = None, 0.0
                for m in LOCAL_MODELS:
                    j = data[m][cid].get(tid)
                    if j:
                        sec += float(j.get("seconds") or 0.0)
                    if not is_struct_bad(j):
                        chosen = dict(j, seconds=round(sec, 1), _escalated=0)
                        break
                casc[cid][tid] = chosen or dict(data["qwen3.5-4b"][cid].get(tid, {"task": tid, "answer": ""}), seconds=round(sec, 1), _escalated=0)
                best_m = max(LOCAL_MODELS, key=lambda m: indiv[m].get((cid, tid), -1))
                oracle[cid][tid] = dict(data[best_m][cid].get(tid, {"task": tid, "answer": ""}), _escalated=0)
        out.append(summarize(f"D2-{pr} g13a: pure-local structural cascade", score_map(casc)))
        out.append(summarize(f"D2-{pr} ceiling: 6-model local oracle", score_map(oracle)))
    return out


def main():
    d1_res, d1_cond = run_d1()
    d2_res = run_d2_pairing()
    all_res = d1_res + d2_res

    fields = ["strategy", "n", "auto_n", "score", "common_ai", "dev", "ours", "cut_off", "not_json", "pip_reads", "derpish_lines", "seconds", "escalated", "esc_rate", "rand_at_rate", "lift_vs_rand"]
    with open(os.path.join(HERE, "summary.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in all_res:
            w.writerow({k: r.get(k, "") for k in fields})

    with open(os.path.join(HERE, "d1-by-condition.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(d1_cond[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(d1_cond)

    for r in all_res:
        extra = f" | esc={r['esc_rate']*100:.1f}% vs rand={r.get('rand_at_rate','')} (lift {r.get('lift_vs_rand',0):+.4f})" if "rand_at_rate" in r else ""
        print(f"{r['strategy']:54s} | all={r['score']:.4f} (ai={r['common_ai']:.3f} dev={r['dev']:.3f} ours={r['ours']:.3f}) | cut={r['cut_off']} badJ={r['not_json']} pip={r['pip_reads']}/{r['derpish_lines']}{extra}")


if __name__ == "__main__":
    main()
