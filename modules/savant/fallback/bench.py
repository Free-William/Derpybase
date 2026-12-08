# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Benchmark any OpenAI-compatible model on our references (EXPERIMENT): small local models through Ollama, a cloud
model, or the savant's own server, all on the same footing.

Task A, questions -> Ask-box tiles: blind_examples.csv + blind_examples_2.csv (four example layers) and, when its
files are given, Heronwood. The model gets the same kind of system prompt the Ask box sends (the contract + one
'id | role | name | grain | approval | meaning' line per field). Scored like the savant: measure, first row field and topN must
match (any listed alternative counts); a question the layer can't answer must come back with no tiles. Filters are
not scored (tiles carry none). Also counted: replies that aren't one JSON object, and fields that aren't in the
list (a gate would hold those).

Task B, explaining rows: the model explains one subject's proposal rows in two sentences; explain/faithful.py checks
that every number, name, code and quoted caption is in the rows. Counted: pass rate, and words per explanation.

  python fallback/bench.py EXAMPLES_DIR --base http://127.0.0.1:11434/v1 --model qwen2.5:3b [--key KEY] [--out DIR]
  (Ollama serves http://127.0.0.1:11434/v1; the savant: python fallback/serve.py, then --base http://127.0.0.1:8765/v1
  --model savant --skip-explain)
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "explain"), ROOT]
import faithful  # noqa: E402
import layers  # noqa: E402

CONTRACT = """You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Use only field ids from the list below. If no measure in the list answers the question, return "tiles": [] and say
why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
"""


def system_prompt(layer, contract=CONTRACT):
    lines = []
    for f in layer["fields"]:
        d = f.get("description", "") + ((" values: " + "|".join(f["values"])) if f.get("values") else "")
        lines.append("%s | %s | %s | | approved | %s" % (f["subject"], f["kind"], f["caption"], d[:160]))
    return contract + "\n".join(lines)


REASONING = ""   # --reasoning-effort: "none" turns thinking off on models that think by default (Qwen3.5 on Ollama)


def call(base, model, key, system, user, timeout=180):
    msg = {"model": model, "temperature": 0, "messages": [{"role": "system", "content": system},
                                                          {"role": "user", "content": user}]}
    if REASONING:
        msg["reasoning_effort"] = REASONING
    body = json.dumps(msg).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body, method="POST",
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + key} if key else {})})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"], time.time() - t


def parse(content):
    """The Ask box's reading: code fences tolerated, prose around one JSON object stripped."""
    s = re.sub(r"```(?:json)?", "", content or "")
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j < i:
        return None
    try:
        return json.loads(s[i:j + 1])
    except ValueError:
        return None


def score_tile(obj, want, ids):
    if obj is None:
        return False, "not one JSON object"
    tiles = obj.get("tiles") or []
    bad = [x for t in tiles for x in (t.get("rows") or []) + (t.get("vals") or []) if x not in ids]
    if want["measure"] == "refuse":
        return (not tiles), ("answered a question the layer can't" if tiles else "")
    if not tiles:
        return False, "refused an answerable question"
    t = tiles[0]
    vals, rows = t.get("vals") or [], t.get("rows") or []
    ok = bool(vals) and vals[0] in want["measure"].split("|")
    ok = ok and ((rows[0] if rows else "") in (want["by"].split("|") if want["by"] else [""]))
    top = str(t.get("topN") or "")
    ok = ok and (top in want["top"].split("|") if want["top"] else top in ("", "0"))
    return ok, ("field not in the list: %s" % bad[0]) if bad else ""


def task_a(examples, base, model, key, out_rows, extra_sets=()):
    sets = ["blind_examples.csv", "blind_examples_2.csv"] + list(extra_sets)
    cache, n, right, notjson, invented, secs = {}, 0, 0, 0, 0, 0.0
    for cs in sets:
        with open(os.path.join(HERE, cs), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["layer"] not in cache:
                    cache[r["layer"]] = layers.layer_from_semantic(os.path.join(examples, r["layer"], "semantic"))
                L = cache[r["layer"]]
                try:
                    content, dt = call(base, model, key, system_prompt(L), r["question"])
                except Exception as e:      # a timeout or refusal from the endpoint counts as a miss, with its reason
                    content, dt = "", 0.0
                    print("  %s: endpoint error %s" % (r["id"], e))
                obj = parse(content)
                ok, why = score_tile(obj, r, {f["subject"] for f in L["fields"]})
                n += 1
                right += ok
                notjson += obj is None
                invented += why.startswith("field not in the list")
                secs += dt
                out_rows.append({"task": "tiles", "set": cs, "id": r["id"], "ok": int(ok), "why": why,
                                 "seconds": "%.1f" % dt, "reply": (content or "")[:400]})
    return {"tiles right": "%d/%d" % (right, n), "not JSON": notjson, "invented fields": invented,
            "seconds per answer": "%.1f" % (secs / max(1, n))}


def task_b(base, model, key, out_rows, limit=30):
    with open(os.path.join(ROOT, "explain", "sample_proposals.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        by.setdefault(r["subject"], []).append(r)
    subjects = sorted(by)[:limit]
    sysm = ("Explain these proposal rows to a data steward in at most two plain sentences. Use only facts in the "
            "rows: no new numbers, names, codes or captions.")
    passed, words = 0, 0
    for s in subjects:
        table = "\n".join("%s | %s | %s | %s" % (r["subject"], r["attr"], r["value"], r["note"]) for r in by[s])
        try:
            content, dt = call(base, model, key, sysm, table)
        except Exception as e:
            content, dt = "", 0.0
            print("  %s: endpoint error %s" % (s, e))
        ok, bad = faithful.check(content, by[s])
        ok = ok and bool(content.strip())
        passed += ok
        words += len(content.split())
        out_rows.append({"task": "explain", "set": "sample_proposals", "id": s, "ok": int(ok),
                         "why": "; ".join("%s %s" % b for b in bad), "seconds": "%.1f" % dt, "reply": content[:400]})
    return {"explanations faithful": "%d/%d" % (passed, len(subjects)), "words per explanation": round(words / max(1, len(subjects)))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("examples")
    ap.add_argument("--base", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--key", default=os.environ.get("BENCH_KEY", ""))
    ap.add_argument("--out", default=".")
    ap.add_argument("--skip-explain", action="store_true")
    ap.add_argument("--reasoning-effort", default="", help='sent as reasoning_effort; "none" turns thinking off')
    x = ap.parse_args()
    REASONING = x.reasoning_effort
    rows = []
    res = {"model": x.model, **task_a(x.examples, x.base, x.model, x.key, rows)}
    if not x.skip_explain:
        res.update(task_b(x.base, x.model, x.key, rows))
    os.makedirs(x.out, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9.]+", "-", x.model)
    with open(os.path.join(x.out, "bench-%s.csv" % tag), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["task", "set", "id", "ok", "why", "seconds", "reply"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(x.out, "bench-%s.json" % tag), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
