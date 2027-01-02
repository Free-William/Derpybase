# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Benchmark the minions (EXPERIMENT): any OpenAI-compatible model (small, mid or large local models through Ollama,
a cloud model, or the savant's own server) at Studio's AI part, on two axes.

Axis 1, the model. Same interface for all: the Ask box's contract and gates, the same questions.
Axis 2, data support (support.csv rows): how much the layer tells the model, from bare ids up to rich support
(names, meanings, allowed values, worked examples built from the layer's own rows, and the savant's answer as a hint).
The question: how much does good data around the tools lift every tier?

Task A, questions -> Ask-box tiles, in slices reported apart: 'set2' (24, written before the savant's fixes), 'set1'
(40, the savant was fixed after seeing them), and any extra set given. Scored: measure, first row field and topN must
match (any listed alternative counts); a question the layer can't answer must come back with no tiles. Counted apart:
replies that aren't one JSON object, invented field ids (a gate would hold them), timeouts. Every attempted question
stays in the denominator.

Task B, explaining rows: two plain sentences on one subject's proposal rows, judged by explain/faithful.py.

Every call states its cap (--max-tokens, 1200) and its thinking (--reasoning-effort, none by default: a plan is one JSON
object, and thinking would only spend the cap; pass '' to send none). Each reply is stored whole with why it ended
(finish) and its token count, and a reply cut off at the cap is counted as 'cut off', apart from 'not JSON' (audit3
CW-P1-5: replies used to be stored as their first 400 characters with no finish reason, so a cut-off and a malformed
reply looked the same). Thinking, closed or not, is dropped before the reply is read.

A receipt (receipt-*.json) pins what was run: source revision, sha256 of every case file and of the support rows,
the model's digest when the endpoint is Ollama, CPU/GPU as given, and the first (cold) answer's time apart from the
rest.

  python fallback/bench.py EXAMPLES_DIR --base http://127.0.0.1:11434/v1 --model qwen3.5:4b \\
      [--support meanings] [--schema] [--reasoning-effort none] [--max-tokens 1200] [--key KEY] [--out DIR] [--hardware "RTX 5060"]
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from think import strip_think  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "explain"), os.path.join(ROOT, "questions"), ROOT]
HELPERS = {"serve": (HERE, "serve.py"), "layers": (HERE, "layers.py"), "faithful": (ROOT, "explain", "faithful.py"),
           "questions": (ROOT, "questions", "questions.py")}
_loaded = {}
DEPS = {"serve": ("faithful", "questions")}


def helper(name):
    """A sibling module from its own file (CW-P2-13): the repo has two serve.py files, and a bare `import serve`
    took whichever answered first."""
    if name not in _loaded:
        import importlib.util
        spec = importlib.util.spec_from_file_location("bench_" + name, os.path.join(*HELPERS[name]))
        m = importlib.util.module_from_spec(spec)
        sys.modules["bench_" + name] = m
        for dep in DEPS.get(name, ()):
            helper(dep)                     # first, so this one's own `import DEP` finds ours
        spec.loader.exec_module(m)
        _loaded[name] = m
    sys.modules[name] = _loaded[name]       # the bare name is ours too, for the siblings' own imports
    return _loaded[name]


faithful = helper("faithful")
layers = helper("layers")

SETS = [("set1", "blind_examples.csv"), ("set2", "blind_examples_2.csv"), ("set3", "blind_examples_3.csv")]

CONTRACT = """You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
"""

SCHEMA = {"type": "object", "required": ["title", "tiles"], "properties": {
    "title": {"type": "string"},
    "tiles": {"type": "array", "maxItems": 4, "items": {"type": "object", "required": ["title", "rows", "vals", "viz"], "properties": {
        "title": {"type": "string"}, "rows": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "vals": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 4},
        "viz": {"type": "string", "enum": ["bars", "table", "sankey", "tree", "pie", "graph"]},
        "why": {"type": "string"}, "topN": {"type": "integer"}, "sort": {"type": "string", "enum": ["desc", "asc"]}}}},
    "refusals": {"type": "array", "items": {"type": "string"}}}}


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def support_rows():
    return {r["level"]: r for r in read_csv(os.path.join(HERE, "support.csv"))}


def field_line(f, sup):
    role = "measure" if f["kind"] == "measure" else "dimension"
    if sup["names"] != "1":
        return "%s | %s" % (f["subject"], role)
    if sup["meanings"] != "1":
        return "%s | %s | %s" % (f["subject"], role, f["caption"])
    d = f.get("description", "")
    if sup["values"] == "1" and f.get("values"):
        d += " values: " + "|".join(f["values"][:20])
    return "%s | %s | %s | | approved | %s" % (f["subject"], role, f["caption"], d[:160 if sup["values"] != "1" else 400])


def docs_rows(version):
    """The interface's own descriptions as rows (docs.csv), one version per improvement cycle. v0 is the contract and
    field list as Studio's Ask box sent them when the tiers were first measured."""
    return [r for r in read_csv(os.path.join(HERE, "docs.csv")) if r["version"] == version]


def system_prompt(layer, sup):
    version = sup.get("docs") or "v0"
    if version != "v0":
        d = docs_rows(version)
        part = lambda p: [r["text"] for r in d if r["part"] == p]
        meas = [f for f in layer["fields"] if f["kind"] == "measure"]
        dims = [f for f in layer["fields"] if f["kind"] != "measure"]
        cols = "id | role | name" if sup["names"] == "1" else "id | role"
        cols += " | meaning" if sup["meanings"] == "1" else ""
        line = lambda f: " | ".join([f["subject"], "measure" if f["kind"] == "measure" else "dimension"] + ([f["caption"]] if sup["names"] == "1" else []) + (
            [(f.get("description", "") + ((" values: " + "|".join(f["values"][:20])) if sup["values"] == "1" and f.get("values") else ""))[:400]]
            if sup["meanings"] == "1" else []))
        return ("\n".join(part("contract")) + "\n\nEach field line: " + cols + "\n\n" + "\n".join(part("measures_head")) + "\n" +
                "\n".join(line(f) for f in meas) + "\n\n" + "\n".join(part("dims_head")) + "\n" + "\n".join(line(f) for f in dims))
    head = ("Fields (id | role):" if sup["names"] != "1" else "Fields (id | role | name):" if sup["meanings"] != "1"
            else "Fields (id | role | name | grain | approval | meaning):")
    return CONTRACT + head + "\n" + "\n".join(field_line(f, sup) for f in layer["fields"])


def seed_of(case_id):
    """The worked examples' seed for one question: the same on every run (hash() of a str changes per process)."""
    return int(hashlib.sha256(case_id.encode()).hexdigest(), 16) % 1000


def avoid_pairs(r):
    """Every (measure, by) the question accepts: no worked example may teach any of them (AG-P2-1)."""
    return {(m, b) for m in r["measure"].split("|") for b in (r["by"].split("|") if r["by"] else [""])}


def worked_examples(layer, n, avoid_pair, seed):
    """n question -> correct-tiles pairs built from the layer's own rows (questions/templates.csv), never the pair
    the asked question is about, so the examples teach the format and the layer, not the answer."""
    if n <= 0:
        return []
    Q = helper("questions")
    rnd = random.Random(seed)
    avoid = avoid_pair if isinstance(avoid_pair, set) else {avoid_pair}
    qs = [x for x in Q.practice(layer, rnd, ["revenue"]) if x["shape"] in ("total_by", "top", "single")
          and (x["spec"]["measure"], x["spec"]["by"] or "") not in avoid]
    rnd.shuffle(qs)
    out = []
    cap = {f["subject"]: f["caption"] for f in layer["fields"]}
    for x in qs[:n]:
        sp = x["spec"]
        tile = {"title": cap[sp["measure"]] + (" by " + cap[sp["by"]] if sp["by"] else ""), "rows": [sp["by"]] if sp["by"] else [],
                "vals": [sp["measure"]], "viz": "bars" if sp["by"] else "table", "why": "from the field list"}
        if sp["top"]:
            tile.update(topN=int(sp["top"]), sort="desc")
        out += [{"role": "user", "content": x["question"]},
                {"role": "assistant", "content": json.dumps({"title": tile["title"], "tiles": [tile], "refusals": []})}]
    return out


def savant_hint(layer, question):
    serve = helper("serve")
    a = serve.answer(layer, question)
    return "A rules model built into DERPYBase suggests this answer; use it if it fits, fix it if it doesn't:\n" + json.dumps(a)


def call(base, model, key, messages, timeout=300, schema=False, effort=None, max_tokens=1200):
    """(content, seconds, {finish, completion_tokens}): the reply and why it ended."""
    body = {"model": model, "temperature": 0, "messages": messages, "max_tokens": max_tokens}
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "tiles", "schema": SCHEMA}}
    if effort:
        body["reasoning_effort"] = effort
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + key} if key else {})})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    ch = out["choices"][0]
    meta = {"finish": ch.get("finish_reason") or "", "completion_tokens": (out.get("usage") or {}).get("completion_tokens") or ""}
    return ch["message"].get("content") or "", time.time() - t, meta


def parse(content):
    """The Ask box's reading: thinking dropped, code fences tolerated, prose around one JSON object stripped."""
    s = re.sub(r"```(?:json)?", "", strip_think(content))
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j < i:
        return None
    try:
        return json.loads(s[i:j + 1])
    except ValueError:
        return None


def score_tile(obj, want, ids, levels=None):
    """(right, why). An invented field id is a miss whatever else is right. A topN the question never asked for is a
    miss unless it cuts nothing: levels maps a dimension id to its number of allowed values, and topN 4 on a field
    with 4 values (seasons) is the whole field (audit 3, Antigravity P1-06)."""
    if obj is None:
        return False, "not one JSON object"
    # a reply of the wrong shape is a miss with a reason, never a crash that drops the model (BEAST, Habitat 596)
    tiles = obj.get("tiles") if isinstance(obj, dict) else None
    if not isinstance(tiles, list):
        return False, "not a plan: the reply must be an object whose tiles are a list"
    if not all(isinstance(t, dict) and all(isinstance(t.get(k) or [], list) and all(isinstance(x, str) for x in (t.get(k) or []))
                                           for k in ("rows", "vals")) for t in tiles):
        return False, "not a plan: tiles must be objects whose rows and vals are lists of field ids"
    bad = [x for t in tiles for x in (t.get("rows") or []) + (t.get("vals") or []) if x not in ids]
    if bad:
        return False, "field not in the list: %s" % bad[0]
    if want["measure"] == "refuse":
        return (not tiles), ("answered a question the layer can't" if tiles else "")
    if not tiles:
        return False, "refused an answerable question"
    t = tiles[0]
    vals, rows = t.get("vals") or [], t.get("rows") or []
    ok = bool(vals) and vals[0] in want["measure"].split("|")
    ok = ok and ((rows[0] if rows else "") in (want["by"].split("|") if want["by"] else [""]))
    if not ok:
        return False, "wrong measure or row field"
    top = str(t.get("topN") or "")
    if want["top"]:
        return (True, "") if top in want["top"].split("|") else (False, "topN %s, asked for %s" % (top or "none", want["top"]))
    if top in ("", "0"):
        return True, ""
    n = (levels or {}).get(rows[0] if rows else "")
    if n and top.isdigit() and int(top) >= n:
        return True, ""
    return False, "topN %s the question never asked for" % top


def task_a(examples, base, model, key, out_rows, level="meanings", schema=False, effort=None, extra_sets=(), max_tokens=1200):
    sup = support_rows()[level]
    cache, res, cold = {}, {}, None
    for sname, cs in SETS + [(os.path.splitext(os.path.basename(p))[0], p) for p in extra_sets]:
        n = right = notjson = invented = errors = cut = 0
        secs = []
        for r in read_csv(cs if os.path.isabs(cs) else os.path.join(HERE, cs)):
            if r["layer"] not in cache:
                cache[r["layer"]] = layers.layer_from_semantic(os.path.join(examples, r["layer"], "semantic"))
            L = cache[r["layer"]]
            msgs = [{"role": "system", "content": system_prompt(L, sup)}]
            msgs += worked_examples(L, int(sup["examples"]), avoid_pairs(r), seed_of(r["id"]))
            user = r["question"] + (("\n\n" + savant_hint(L, r["question"])) if sup["savant_hint"] == "1" else "")
            msgs.append({"role": "user", "content": user})
            try:
                content, dt, meta = call(base, model, key, msgs, schema=schema, effort=effort, max_tokens=max_tokens)
            except Exception as e:      # a timeout or an endpoint refusal is a miss, with its reason
                content, dt, meta = "", 0.0, {"finish": "error", "completion_tokens": ""}
                errors += 1
                print("  %s: endpoint error %s" % (r["id"], e), flush=True)
            if cold is None:
                cold = dt
            else:
                secs.append(dt)
            obj = parse(content)
            ok, why = score_tile(obj, r, {f["subject"] for f in L["fields"]},
                                 {f["subject"]: len(f["values"]) for f in L["fields"] if f.get("values")})
            was_cut = meta["finish"] == "length" and not ok
            if was_cut:
                why = "cut off at %s tokens" % (meta["completion_tokens"] or max_tokens)
            n += 1
            right += ok
            cut += was_cut
            notjson += obj is None and not was_cut and meta["finish"] != "error"
            invented += why.startswith("field not in the list")
            out_rows.append({"task": "tiles", "support": level, "set": sname, "id": r["id"], "ok": int(ok), "why": why,
                             "seconds": "%.1f" % dt, "finish": meta["finish"], "completion_tokens": meta["completion_tokens"],
                             "reply": content or ""})
        res[sname] = {"right": right, "of": n, "not JSON": notjson, "cut off": cut, "invented fields": invented, "endpoint errors": errors,
                      "warm seconds per answer": round(sum(secs) / max(1, len(secs)), 2)}
    res["cold first answer seconds"] = round(cold or 0, 1)
    return res


def task_b(base, model, key, out_rows, limit=30, effort=None, max_tokens=1200):
    rows = read_csv(os.path.join(ROOT, "explain", "sample_proposals.csv"))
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
            content, dt, meta = call(base, model, key, [{"role": "system", "content": sysm}, {"role": "user", "content": table}],
                                     effort=effort, max_tokens=max_tokens)
        except Exception as e:
            content, dt, meta = "", 0.0, {"finish": "error", "completion_tokens": ""}
            print("  %s: endpoint error %s" % (s, e), flush=True)
        content = strip_think(content).strip()
        ok, bad = faithful.check(content, by[s])
        ok = ok and bool(content.strip())
        passed += ok
        words += len(content.split())
        why = "; ".join("%s %s" % b for b in bad)
        if meta["finish"] == "length" and not ok:
            why = "cut off at %s tokens" % (meta["completion_tokens"] or max_tokens) + ("; " + why if why else "")
        out_rows.append({"task": "explain", "support": "", "set": "sample_proposals", "id": s, "ok": int(ok), "why": why,
                         "seconds": "%.1f" % dt, "finish": meta["finish"], "completion_tokens": meta["completion_tokens"],
                         "reply": content})
    return {"faithful": passed, "of": len(subjects), "words per explanation": round(words / max(1, len(subjects)))}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def norm(tag):
    """Ollama lists an untagged pull as name:latest (BEAST, Habitat 596)."""
    tag = tag or ""
    return tag if ":" in tag else tag + ":latest"


def receipt(base, model, hardware, extra_sets=()):
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    except OSError:
        rev = ""
    digest = ""
    if base.rstrip("/").endswith("/v1"):
        try:
            with urllib.request.urlopen(base.rstrip("/")[:-3] + "/api/tags", timeout=10) as r:
                tags = json.loads(r.read()).get("models", [])
            digest = next((m.get("digest", "") for m in tags if norm(m.get("name")) == norm(model) or norm(m.get("model")) == norm(model)), "")
        except Exception:
            digest = "not an Ollama endpoint, or unreachable"
    files = [os.path.join(HERE, c) for _, c in SETS] + list(extra_sets) + [
        os.path.join(HERE, "support.csv"), os.path.join(ROOT, "explain", "sample_proposals.csv"),
        os.path.join(ROOT, "questions", "question_weights.csv")]
    return {"source_revision": rev, "model": model, "model_digest": digest, "endpoint": base, "hardware": hardware,
            "files_sha256": {os.path.relpath(p, ROOT): sha(p) for p in files if os.path.exists(p)},
            "run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("examples")
    ap.add_argument("--base", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--key", default=os.environ.get("BENCH_KEY", ""))
    ap.add_argument("--out", default=".")
    ap.add_argument("--support", default="meanings", help="one or more support.csv levels, comma separated, or 'all'")
    ap.add_argument("--schema", action="store_true", help="ask the endpoint for schema-constrained JSON")
    ap.add_argument("--reasoning-effort", default="none", help="sent as reasoning_effort; '' sends none")
    ap.add_argument("--max-tokens", type=int, default=1200, help="the cap every call sends")
    ap.add_argument("--extra-set", action="append", default=[], help="another cases file in the blind_examples shape")
    ap.add_argument("--hardware", default="")
    ap.add_argument("--skip-explain", action="store_true")
    x = ap.parse_args(argv)
    levels = list(support_rows()) if x.support == "all" else x.support.split(",")
    x.reasoning_effort = x.reasoning_effort or None
    rows = []
    res = {"receipt": receipt(x.base, x.model, x.hardware, x.extra_set), "schema": x.schema,
           "reasoning_effort": x.reasoning_effort, "max_tokens": x.max_tokens, "tiles": {}}
    for lv in levels:
        res["tiles"][lv] = task_a(x.examples, x.base, x.model, x.key, rows, lv, x.schema, x.reasoning_effort, x.extra_set,
                                  x.max_tokens)
    if not x.skip_explain:
        res["explain"] = task_b(x.base, x.model, x.key, rows, effort=x.reasoning_effort, max_tokens=x.max_tokens)
    os.makedirs(x.out, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9.]+", "-", x.model) + ("-schema" if x.schema else "") + (
        "-effort-" + x.reasoning_effort if x.reasoning_effort else "")
    with open(os.path.join(x.out, "bench-%s.csv" % tag), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["task", "support", "set", "id", "ok", "why", "seconds", "finish", "completion_tokens", "reply"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(x.out, "receipt-%s.json" % tag), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
