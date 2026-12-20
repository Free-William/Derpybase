"""reconcile: validate blind pruned-hunt CSVs, verify seals, and compare families as rows.

A try from the blind pruned-fork hunt (AG01, Antigravity / Gemini on DERPY).
`modules/pruned/pruned.py` checks `rows/prunings.csv` in place, but blind multi-family
hunts need three things without ever touching the seed table:
  1. Check an external blind CSV against PF1-PF8 + hunt targets + optional SHA-256 seal.
  2. Reconcile two or more blind CSVs into a family-steering matrix (realms, verdicts,
     reasons) and candidate cross-family pairs, surfacing fence clashes ("what one family
     fences and another reopens is the most interesting row on the map").
  3. Match `revisit_if` clauses against newly supplied facts so dormant rows can wake up.

Usage:
  python reconcile.py check FILE [--seal SHA256]
  python reconcile.py compare [LABEL=]FILE [LABEL=]FILE ... [--seal LABEL=SHA256 ...]
                              [--fact "new fact text" ...] [--csv-out DIR] [--md]

All targets, thresholds, and stopwords live in tries/reconcile_rules.csv.
Stdlib only. Never reads rows/prunings.csv unless explicitly passed on the command line.
"""
import csv
import hashlib
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PRUNED_DIR = os.path.dirname(HERE)
if PRUNED_DIR not in sys.path:
    sys.path.insert(0, PRUNED_DIR)
import pruned  # noqa: E402

RULES_CSV = os.path.join(HERE, "reconcile_rules.csv")
SCHEMA_TABLES = ("realms", "reasons", "verdicts", "prompts", "hunt", "checks")
TOKEN_RE = re.compile(r"[a-z0-9]+")


def load_rules(path=RULES_CSV):
    targets, thresholds, stopwords = {}, {}, set()
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            k, key, val = r["kind"].strip(), r["key"].strip(), r["value"].strip()
            if k == "target":
                targets[key] = int(val)
            elif k == "threshold":
                thresholds[key] = float(val) if "." in val else int(val)
            elif k == "stopword":
                stopwords.add(key.lower())
    return {"targets": targets, "thresholds": thresholds, "stopwords": stopwords}


def load_schema(rows_dir=None):
    """Load only the reference tables (never rows/prunings.csv) to keep blind runs blind."""
    return {name: pruned.rd(name, rows_dir) for name in SCHEMA_TABLES}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("verify_seal()", "code/fork/modules/pruned/tries/reconcile")
def verify_seal(actual_sha, expected_seal, min_hex=12):
    if not expected_seal:
        return "unverified"
    exp = expected_seal.strip().lower()
    if len(exp) < min_hex or not all(c in "0123456789abcdef" for c in exp):
        return "invalid-seal"
    return "match" if actual_sha.lower().startswith(exp) else "mismatch"


def read_submission(path):
    with open(path, encoding="utf-8", newline="") as fh:
        rows_raw = list(csv.reader(fh))
    if not rows_raw:
        return [], []
    head = rows_raw[0]
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return head, rows


def inspect_submission(path, label=None, expected_seal=None, schema=None, rules=None):
    schema = schema or load_schema()
    rules = rules or load_rules()
    t = rules["targets"]
    label = label or os.path.splitext(os.path.basename(path))[0]
    head, rows = read_submission(path)
    digest = sha256_file(path)
    seal_status = verify_seal(digest, expected_seal, t.get("min_seal_hex", 12))

    pf_bad = []
    if head != pruned.COLUMNS["prunings"]:
        pf_bad.append(("SCHEMA", "-", f"columns {head} != expected {pruned.COLUMNS['prunings']}"))
    else:
        data = dict(schema)
        data["prunings"] = rows
        pf_bad = pruned.check(data)

    n_rows = len(rows)
    n_realms = len({r.get("realm", "").strip() for r in rows if r.get("realm", "").strip()})
    n_fences = sum(1 for r in rows if r.get("verdict", "").strip() == "keep-closed")
    n_ours = sum(1 for r in rows if r.get("realm", "").strip() == "ours")

    target_misses = []
    if n_rows < t.get("min_rows", 15):
        target_misses.append(f"rows {n_rows} < {t['min_rows']}")
    if n_realms < t.get("min_realms", 3):
        target_misses.append(f"realms {n_realms} < {t['min_realms']}")
    if n_fences < t.get("min_fences", 3):
        target_misses.append(f"fences {n_fences} < {t['min_fences']}")
    if n_ours < t.get("min_ours", 2):
        target_misses.append(f"ours {n_ours} < {t['min_ours']}")

    return {
        "label": label,
        "path": path,
        "sha256": digest,
        "seal_status": seal_status,
        "rows": rows,
        "n_rows": n_rows,
        "n_realms": n_realms,
        "n_fences": n_fences,
        "n_ours": n_ours,
        "pf_bad": pf_bad,
        "target_misses": target_misses,
        "ok": (not pf_bad) and (not target_misses) and seal_status in ("match", "unverified"),
    }


@_dfork.said("norm_token()", "code/fork/modules/pruned/tries/reconcile")
def norm_token(tok):
    if len(tok) >= 6 and tok.endswith("ing"):
        return tok[:-3]
    if len(tok) >= 5 and tok.endswith("ed"):
        return tok[:-2]
    if len(tok) >= 4 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


def informative_tokens(text, stopwords):
    out = set()
    for raw in TOKEN_RE.findall((text or "").lower()):
        if len(raw) < 3 or raw in stopwords:
            continue
        tok = norm_token(raw)
        if len(tok) >= 3 and tok not in stopwords:
            out.add(tok)
    return out


def classify_pair(row_a, row_b):
    va, vb = row_a.get("verdict", ""), row_b.get("verdict", "")
    ra, rb = row_a.get("reason", ""), row_b.get("reason", "")
    a_fence = (va == "keep-closed") or (ra in pruned.FENCE_REASONS)
    b_fence = (vb == "keep-closed") or (rb in pruned.FENCE_REASONS)
    a_open = va in pruned.OPENING
    b_open = vb in pruned.OPENING
    if (a_fence and b_open) or (b_fence and a_open):
        return "fence-clash"
    if va == vb:
        return "agree"
    return "verdict-diff"


def find_pairs(submissions, rules=None):
    rules = rules or load_rules()
    sw = rules["stopwords"]
    min_j = float(rules["thresholds"].get("overlap_jaccard", 0.16))
    min_shared = int(rules["thresholds"].get("overlap_min_shared", 2))

    indexed = []
    for sub in submissions:
        items = []
        for r in sub["rows"]:
            toks = informative_tokens(f"{r.get('layer', '')} {r.get('closed_off', '')}", sw)
            items.append((r, toks))
        indexed.append((sub["label"], items))

    pairs = []
    for i in range(len(indexed)):
        la, items_a = indexed[i]
        for j in range(i + 1, len(indexed)):
            lb, items_b = indexed[j]
            for ra, ta in items_a:
                if not ta:
                    continue
                for rb, tb in items_b:
                    if ra.get("realm") != rb.get("realm") or not tb:
                        continue
                    shared = ta & tb
                    if len(shared) < min_shared:
                        continue
                    union = ta | tb
                    jaccard = len(shared) / len(union)
                    if jaccard >= min_j:
                        pairs.append({
                            "realm": ra["realm"],
                            "kind": classify_pair(ra, rb),
                            "jaccard": round(jaccard, 3),
                            "shared_tokens": " ".join(sorted(shared)),
                            "left_sub": la,
                            "left_id": ra.get("id", ""),
                            "left_verdict": ra.get("verdict", ""),
                            "left_reason": ra.get("reason", ""),
                            "left_layer": ra.get("layer", ""),
                            "right_sub": lb,
                            "right_id": rb.get("id", ""),
                            "right_verdict": rb.get("verdict", ""),
                            "right_reason": rb.get("reason", ""),
                            "right_layer": rb.get("layer", ""),
                        })
    order = {"fence-clash": 0, "verdict-diff": 1, "agree": 2}
    pairs.sort(key=lambda p: (order.get(p["kind"], 9), -p["jaccard"], p["realm"], p["left_id"], p["right_id"]))
    return pairs


def steering_rows(submissions, schema=None):
    schema = schema or load_schema()
    out = []
    for sub in submissions:
        for axis, col, order in (
            ("realm", "realm", [r["id"] for r in schema["realms"]]),
            ("verdict", "verdict", [r["id"] for r in schema["verdicts"]]),
            ("reason", "reason", [r["id"] for r in schema["reasons"]]),
        ):
            counts = Counter(r.get(col, "") for r in sub["rows"])
            total = max(len(sub["rows"]), 1)
            for k in order:
                n = counts.get(k, 0)
                out.append({
                    "submission": sub["label"],
                    "axis": axis,
                    "bucket": k,
                    "count": n,
                    "share_pct": round(100.0 * n / total, 1),
                })
    return out


def match_revisit_facts(submissions, facts, rules=None):
    rules = rules or load_rules()
    sw = rules["stopwords"]
    min_shared = int(rules["thresholds"].get("revisit_min_shared", 2))
    hits = []
    for fact in facts:
        ftoks = informative_tokens(fact, sw)
        if not ftoks:
            continue
        for sub in submissions:
            for r in sub["rows"]:
                rtoks = informative_tokens(f"{r.get('revisit_if', '')} {r.get('layer', '')}", sw)
                shared = ftoks & rtoks
                if len(shared) >= min_shared:
                    hits.append({
                        "fact": fact,
                        "submission": sub["label"],
                        "id": r.get("id", ""),
                        "verdict": r.get("verdict", ""),
                        "layer": r.get("layer", ""),
                        "revisit_if": r.get("revisit_if", ""),
                        "shared_tokens": " ".join(sorted(shared)),
                    })
    hits.sort(key=lambda h: (-len(h["shared_tokens"].split()), h["submission"], h["id"]))
    return hits


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def render_markdown(submissions, steering, pairs, revisit_hits):
    out = ["# Pruned-fork blind reconciliation", "", "## Submissions", "",
           "| Submission | Rows | Realms | Fences | Ours | PF1-PF8 | Targets | Seal | SHA-256 (12) |",
           "|---|---:|---:|---:|---:|---|---|---|---|"]
    for s in submissions:
        pf = "pass" if not s["pf_bad"] else f"FAIL ({len(s['pf_bad'])})"
        tg = "pass" if not s["target_misses"] else "; ".join(s["target_misses"])
        out.append(f"| {s['label']} | {s['n_rows']} | {s['n_realms']} | {s['n_fences']} | {s['n_ours']} | "
                   f"{pf} | {tg} | {s['seal_status']} | `{s['sha256'][:12]}` |")

    # Family steering breakdown: verdict share per submission
    verdicts = [r["bucket"] for r in steering if r["submission"] == submissions[0]["label"] and r["axis"] == "verdict"] if submissions else []
    if verdicts:
        by_sub_v = {(r["submission"], r["bucket"]): r for r in steering if r["axis"] == "verdict"}
        out += ["", "## Family steering (verdict share)", "",
                "| Submission | " + " | ".join(verdicts) + " |",
                "|---|" + "|".join("---:" for _ in verdicts) + "|"]
        for s in submissions:
            cells = [f"{by_sub_v[(s['label'], v)]['count']} ({by_sub_v[(s['label'], v)]['share_pct']:.0f}%)" for v in verdicts]
            out.append(f"| {s['label']} | " + " | ".join(cells) + " |")

    clashes = [p for p in pairs if p["kind"] == "fence-clash"]
    out += ["", f"## Cross-family candidate pairs ({len(pairs)} total, {len(clashes)} fence-clash)", ""]
    if pairs:
        out += ["| Kind | Realm | Jaccard | Left | Right | Shared tokens |",
                "|---|---|---:|---|---|---|"]
        for p in pairs[:25]:
            left = f"{p['left_sub']}:{p['left_id']} ({p['left_verdict']}/{p['left_reason']})"
            right = f"{p['right_sub']}:{p['right_id']} ({p['right_verdict']}/{p['right_reason']})"
            out.append(f"| {p['kind']} | {p['realm']} | {p['jaccard']:.3f} | {left} | {right} | {p['shared_tokens']} |")
    else:
        out.append("_No cross-submission pairs met the overlap threshold._")

    if revisit_hits:
        out += ["", f"## Revisit triggers matched ({len(revisit_hits)})", "",
                "| Submission | Row | Verdict | Matched tokens | Revisit condition |",
                "|---|---|---|---|---|"]
        for h in revisit_hits[:15]:
            out.append(f"| {h['submission']} | {h['id']} | {h['verdict']} | {h['shared_tokens']} | {pruned.md_cell(h['revisit_if'])} |")

    return "\n".join(out) + "\n"


def parse_labeled(arg):
    if "=" in arg and not os.path.exists(arg):
        label, path = arg.split("=", 1)
        return label.strip(), path.strip()
    return os.path.splitext(os.path.basename(arg))[0], arg


def main(argv):
    if not argv or argv[0] not in ("check", "compare"):
        print(__doc__)
        return 2
    cmd = argv[0]
    args = argv[1:]
    schema = load_schema()
    rules = load_rules()

    if cmd == "check":
        if not args:
            print(__doc__)
            return 2
        path = args[0]
        seal = None
        i = 1
        while i < len(args):
            if args[i] == "--seal" and i + 1 < len(args):
                seal = args[i + 1]
                i += 2
            else:
                return 2
        sub = inspect_submission(path, expected_seal=seal, schema=schema, rules=rules)
        for c, rid, msg in sub["pf_bad"]:
            print(f"{c} {rid}: {msg}")
        for m in sub["target_misses"]:
            print(f"TARGET: {m}")
        print(f"reconcile: {sub['label']} rows={sub['n_rows']} realms={sub['n_realms']} "
              f"fences={sub['n_fences']} ours={sub['n_ours']} seal={sub['seal_status']} sha256={sub['sha256']}")
        return 0 if sub["ok"] else 1

    # compare
    files, seals, facts = [], {}, []
    csv_out, as_md = None, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--seal" and i + 1 < len(args):
            k, v = args[i + 1].split("=", 1)
            seals[k.strip()] = v.strip()
            i += 2
        elif a == "--fact" and i + 1 < len(args):
            facts.append(args[i + 1])
            i += 2
        elif a == "--csv-out" and i + 1 < len(args):
            csv_out = args[i + 1]
            i += 2
        elif a == "--md":
            as_md = True
            i += 1
        else:
            files.append(parse_labeled(a))
            i += 1
    if len(files) < 1:
        print(__doc__)
        return 2
    subs = [inspect_submission(p, label=lbl, expected_seal=seals.get(lbl), schema=schema, rules=rules) for lbl, p in files]
    steering = steering_rows(subs, schema=schema)
    pairs = find_pairs(subs, rules=rules)
    hits = match_revisit_facts(subs, facts, rules=rules) if facts else []

    if csv_out:
        write_csv(
            os.path.join(csv_out, "submissions.csv"),
            ["label", "n_rows", "n_realms", "n_fences", "n_ours", "pf_errors", "target_misses", "seal_status", "sha256"],
            [{
                "label": s["label"], "n_rows": s["n_rows"], "n_realms": s["n_realms"],
                "n_fences": s["n_fences"], "n_ours": s["n_ours"],
                "pf_errors": len(s["pf_bad"]), "target_misses": "; ".join(s["target_misses"]),
                "seal_status": s["seal_status"], "sha256": s["sha256"],
            } for s in subs],
        )
        write_csv(os.path.join(csv_out, "steering.csv"),
                  ["submission", "axis", "bucket", "count", "share_pct"], steering)
        write_csv(os.path.join(csv_out, "pairs.csv"),
                  ["kind", "realm", "jaccard", "shared_tokens", "left_sub", "left_id", "left_verdict",
                   "left_reason", "left_layer", "right_sub", "right_id", "right_verdict", "right_reason", "right_layer"],
                  pairs)

    if as_md:
        sys.stdout.write(render_markdown(subs, steering, pairs, hits))
    else:
        clashes = sum(1 for p in pairs if p["kind"] == "fence-clash")
        print(f"reconcile: {len(subs)} submissions, {len(pairs)} candidate pairs ({clashes} fence-clash), {len(hits)} revisit hits")
    return 0 if all(s["ok"] for s in subs) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
