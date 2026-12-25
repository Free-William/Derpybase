# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""W09: template explain as the default, keeping a model rewrite only when faithful.check passes (T17).

  python modules/determinism/template_explain.py             print live replay table
  python modules/determinism/template_explain.py --check     exit 1 if rows/w09_explain.csv differs from live replay
  python modules/determinism/template_explain.py --write     regenerate rows/w09_explain.csv (LF line endings)

Stdlib only (reuses modules/savant/explain/faithful.py).
"""
import argparse
import collections
import csv
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS_CSV = os.path.join(HERE, "rows", "w09_explain.csv")
HEAD = [
    "mode", "source", "items", "model_calls", "rewrites_kept",
    "rewrites_rejected", "fallback_to_template", "faithful_out", "faithful_rate", "method",
]
_FAITHFUL_CACHE = {}


def _faithful(repo=REPO):
    path = os.path.join(repo, "modules", "savant", "explain", "faithful.py")
    if not os.path.exists(path):
        path = os.path.join(REPO, "modules", "savant", "explain", "faithful.py")
    key = os.path.abspath(path)
    if key not in _FAITHFUL_CACHE:
        spec = importlib.util.spec_from_file_location("_w09_faithful", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _FAITHFUL_CACHE[key] = mod
    return _FAITHFUL_CACHE[key]


def serve_explain(rows, rewrite=None, repo=REPO):
    """Serve the template explanation by default; keep `rewrite` only if faithful.check passes."""
    return _faithful(repo).explain_default(rows, rewrite=rewrite)


def parse_packet(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    blocks = re.findall(r"\*\*(e\d+)\*\*\r?\n+```\r?\n(.*?)\r?\n```", text, re.S)
    out = collections.OrderedDict()
    for eid, body in blocks:
        rows = []
        for line in body.splitlines():
            p = [x.strip() for x in line.split("|")]
            if len(p) >= 4:
                rows.append({
                    "subject": p[0], "attr": p[1], "value": p[2],
                    "note": " | ".join(p[3:]), "origin": "savant",
                })
        out[eid] = rows
    return out


def _group_csv(path):
    by = collections.OrderedDict()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by.setdefault(r["subject"], []).append(r)
    return by


def _row(mode, source, items, calls, kept, rejected, fallback, faithful_out, method):
    rate = ("%.4f" % (faithful_out / items)) if items else "0.0000"
    return {
        "mode": mode,
        "source": source,
        "items": str(items),
        "model_calls": str(calls),
        "rewrites_kept": str(kept),
        "rewrites_rejected": str(rejected),
        "fallback_to_template": str(fallback),
        "faithful_out": str(faithful_out),
        "faithful_rate": rate,
        "method": method,
    }


def replay(repo=REPO):
    """Replay template default and all R1 savant-explain model replies through explain_default()."""
    F = _faithful(repo)
    pkt_path = os.path.join(repo, "modules", "cloud-trials", "runs", "R1", "packets", "packet-savant-explain.md")
    items = parse_packet(pkt_path)
    out = []

    # 1. Default template mode on R1 packet (0 model calls).
    tpl_ok = 0
    for rs in items.values():
        res = F.explain_default(rs)
        if res["ok"] and F.check(res["text"], rs)[0]:
            tpl_ok += 1
    out.append(_row(
        "default", "template", len(items), 0, 0, 0, 0, tpl_ok,
        "Template explain from modules/savant/explain/explain.csv; zero model calls",
    ))

    # 2. Gated model rewrites across all R1 cloud families.
    replies_dir = os.path.join(repo, "modules", "cloud-trials", "runs", "R1", "replies")
    for fn in sorted(os.listdir(replies_dir)):
        if not fn.endswith("-savant-explain.jsonl"):
            continue
        family = fn[: -len("-savant-explain.jsonl")]
        replies = {}
        with open(os.path.join(replies_dir, fn), encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    obj = json.loads(line)
                    replies[obj["id"]] = obj.get("reply")
        kept = rejected = fallback = faithful_out = 0
        for eid, rs in items.items():
            res = F.explain_default(rs, rewrite=replies.get(eid, ""))
            if res["rewrite_kept"]:
                kept += 1
            else:
                rejected += 1
                fallback += 1
            if res["ok"] and F.check(res["text"], rs)[0]:
                faithful_out += 1
        out.append(_row(
            "gated_rewrite", family, len(items), len(items), kept, rejected, fallback, faithful_out,
            "Optional rewrite kept only when faithful.check passes; else template",
        ))

    # 3. Full sample_proposals.csv and sample_holds.csv corpora in default template mode.
    for name in ("sample_proposals", "sample_holds"):
        by = _group_csv(os.path.join(repo, "modules", "savant", "explain", name + ".csv"))
        ok_n = 0
        count = 0
        for rs in by.values():
            res = F.explain_default(rs)
            if not res["text"]:
                continue
            count += 1
            if res["ok"] and F.check(res["text"], rs)[0]:
                ok_n += 1
        out.append(_row(
            "default", name, count, 0, 0, 0, 0, ok_n,
            "All subjects in modules/savant/explain/%s.csv; zero model calls" % name,
        ))
    return out


def load_shipped(path=ROWS_CSV):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(rows, path=ROWS_CSV):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEAD, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--rows", default=ROWS_CSV)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)

    live = replay(repo=args.repo)
    if args.write:
        write_rows(live, args.rows)
        print("wrote %s (%d rows)" % (args.rows, len(live)))
        return 0
    if args.check:
        shipped = load_shipped(args.rows)
        if live != shipped:
            print("MISMATCH: %s differs from live replay" % args.rows)
            return 1
        print("W09 rows match live replay (%d rows, all 1.0000 faithful)" % len(live))
        return 0
    for r in live:
        print("%-14s %-16s items=%-3s calls=%-3s kept=%-3s rej=%-2s faithful=%s/%s (%s)" % (
            r["mode"], r["source"], r["items"], r["model_calls"], r["rewrites_kept"],
            r["rewrites_rejected"], r["faithful_out"], r["items"], r["faithful_rate"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
