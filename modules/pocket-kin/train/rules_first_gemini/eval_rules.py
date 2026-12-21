# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Evaluate pure-row English -> Derpish phrase rules (strict vs fork_open_verb) on held asks,
split cleanly by natural vs synthetic and by kind, plus emit fallback_held.jsonl for the hybrid GPU arm."""
import argparse
import collections
import csv
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN_DIR = os.path.dirname(HERE)
sys.path.insert(0, TRAIN_DIR)
sys.path.insert(0, HERE)

import hearth as H  # noqa: E402
import rules_first as RF  # noqa: E402
import translator as TR  # noqa: E402


def load_held(cache_path=None):
    if cache_path and os.path.exists(cache_path):
        return json.load(open(cache_path, encoding="utf-8"))["test"]
    H.MID = "ember-pocket"
    tasks = {t["ask"] + (" Inputs: %s." % t["data"].replace(";", ", ") if t["data"] else "")
             for t in H.kin.rows(os.path.join(H.COND, "rows", "tasks.csv"))}
    out = []
    for e in TR.english_examples()["test"]:
        ask = e["messages"][1]["content"].split(": ", 1)[1]
        gold_text = e["messages"][-1]["content"]
        gold_steps = TR._steps(gold_text.splitlines())
        out.append({
            "kind": e["kind"],
            "source": "natural" if ask in tasks else "synthetic",
            "user": e["messages"][1]["content"],
            "ask": ask,
            "gold_text": gold_text,
            "gold_key": TR.steps_key(gold_steps) if gold_steps else None,
        })
    return out


def evaluate(held, tier, verify_pip=True):
    rules = RF.load_rules(tier=tier)
    rows_out = []
    fallback = []
    seen_fallback_asks = set()
    by = collections.defaultdict(lambda: {"total": 0, "covered": 0, "exact": 0, "wrong": 0,
                                          "sent_matched": 0, "sent_total": 0,
                                          "pathway_ok": 0})
    wrong_cases = []
    for idx, r in enumerate(held):
        res = RF.translate_ask(r["ask"], rules, verify_pip=verify_pip)
        gold_key = [tuple(x) for x in r["gold_key"]] if r["gold_key"] else None
        exact = False
        pathway_ok = False
        if res["covered"]:
            pred_key = TR.steps_of("\n".join(res["lines"]))
            exact = (pred_key is not None and pred_key == gold_key)
            if not exact:
                wrong_cases.append({"idx": idx, "source": r["source"], "kind": r["kind"],
                                    "ask": r["ask"], "pred": pred_key, "gold": gold_key,
                                    "rule_ids": res["rule_ids"]})
            else:
                pw = RF.to_pathway(r["ask"], res["lines"])
                gold_pw = RF.to_pathway(r["ask"], r["gold_text"].splitlines())
                if pw and gold_pw:
                    chk = TR.check_pathway(pw, gold_pw)
                    pathway_ok = all(chk.values())
        else:
            if r["ask"] not in seen_fallback_asks:
                seen_fallback_asks.add(r["ask"])
                fallback.append({
                    "id": f"rf-fb-{len(fallback)+1:03d}",
                    "source": r["source"],
                    "kind": r["kind"],
                    "user": r["user"],
                    "ask": r["ask"],
                    "matched_sentences": res["matched_sentences"],
                    "total_sentences": res["total_sentences"],
                    "unmatched_sentences": res["unmatched"],
                })

        for bucket in ("all", r["source"], f"{r['source']}:{r['kind']}"):
            b = by[bucket]
            b["total"] += 1
            b["covered"] += int(res["covered"])
            b["exact"] += int(exact)
            b["wrong"] += int(res["covered"] and not exact)
            b["sent_matched"] += res["matched_sentences"]
            b["sent_total"] += res["total_sentences"]
            b["pathway_ok"] += int(pathway_ok)

        rows_out.append({
            "idx": idx,
            "tier": tier,
            "source": r["source"],
            "kind": r["kind"],
            "covered": "yes" if res["covered"] else "no",
            "exact": "yes" if exact else "no",
            "pathway_exact": "yes" if pathway_ok else "no",
            "matched_sentences": res["matched_sentences"],
            "total_sentences": res["total_sentences"],
            "rule_ids": "|".join(res["rule_ids"]),
            "unmatched": " || ".join(res["unmatched"]),
        })
    return by, rows_out, fallback, wrong_cases


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args(argv)
    held = load_held(a.cache)

    summary_rows = []
    all_wrong = {}
    for tier in ("strict", "fork_open_verb"):
        by, detail, fallback, wrong = evaluate(held, tier, verify_pip=True)
        all_wrong[tier] = wrong
        print(f"\n=== HELD EVALUATION · tier={tier} ===")
        for k in ("all", "natural", "synthetic", "synthetic:english to steps",
                  "synthetic:english to long steps", "synthetic:english to group steps"):
            if k not in by:
                continue
            b = by[k]
            cov_pct = 100.0 * b["covered"] / b["total"] if b["total"] else 0.0
            prec_pct = 100.0 * b["exact"] / b["covered"] if b["covered"] else 0.0
            sent_pct = 100.0 * b["sent_matched"] / b["sent_total"] if b["sent_total"] else 0.0
            print(f"  {k:34s} cov={b['covered']:3d}/{b['total']:3d} ({cov_pct:5.1f}%) | "
                  f"exact={b['exact']:3d} wrong={b['wrong']:2d} (prec={prec_pct:5.1f}%) | "
                  f"pathway={b['pathway_ok']:3d} | sents={b['sent_matched']:4d}/{b['sent_total']:4d} ({sent_pct:5.1f}%)")
            summary_rows.append({
                "tier": tier, "bucket": k, "total": b["total"], "covered": b["covered"],
                "coverage_pct": f"{cov_pct:.1f}", "exact": b["exact"], "wrong": b["wrong"],
                "precision_pct": f"{prec_pct:.1f}" if b["covered"] else "",
                "pathway_exact": b["pathway_ok"],
                "sent_matched": b["sent_matched"], "sent_total": b["sent_total"],
                "sent_coverage_pct": f"{sent_pct:.1f}",
            })
        if wrong:
            print(f"  Wrong cases ({len(wrong)}):")
            for w in wrong[:10]:
                print(f"    [{w['source']}/{w['kind']}] {w['ask']}")
                print(f"      PRED: {w['pred']}")
                print(f"      GOLD: {w['gold']}")

        if tier == "strict":
            fb_path = os.path.join(a.out, "fallback_held_strict.jsonl")
            with open(fb_path, "w", encoding="utf-8", newline="\n") as f:
                for item in fallback:
                    f.write(json.dumps(item) + "\n")
            det_path = os.path.join(a.out, "held_predictions_strict.csv")
            with open(det_path, "w", encoding="utf-8", newline="\n") as f:
                w = csv.DictWriter(f, fieldnames=list(detail[0].keys()), lineterminator="\n")
                w.writeheader()
                w.writerows(detail)
        else:
            fb_path = os.path.join(a.out, "fallback_held_fork.jsonl")
            with open(fb_path, "w", encoding="utf-8", newline="\n") as f:
                for item in fallback:
                    f.write(json.dumps(item) + "\n")

    sum_path = os.path.join(a.out, "results.csv")
    with open(sum_path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(summary_rows)

    phrases_sha = hashlib.sha256(open(RF.PHRASES_CSV, "rb").read()).hexdigest()
    print(f"\nphrases.csv sha256: {phrases_sha}")
    print(f"Wrote results.csv + fallback_held_strict.jsonl + fallback_held_fork.jsonl in {a.out}")


if __name__ == "__main__":
    main()
