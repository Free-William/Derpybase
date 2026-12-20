# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Benchmark the minions on one box (EXPERIMENT): every local model in local_models.csv (by tier) through Ollama,
plus the savant, at each support level, with the same interface and gates. One summary row per model x support level
goes to OUT/summary.csv; per-question files and a pinned receipt per model sit beside it.

  python fallback/bench_local.py EXAMPLES_DIR [--out bench-out] [--tiers small,mid] [--only qwen3.5:4b,...]
        [--levels bare,meanings,rich,rich+savant] [--schema] [--reasoning-effort none] [--no-pull] [--hardware "..."]

Pulls each listed model that isn't installed (1-70 GB each; --no-pull benches only what is there). A tag that fails
to pull is recorded and skipped. The savant runs from this folder with no download. Use the box's own Ollama base with
--base if it isn't http://127.0.0.1:11434/v1.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("flatten()", "code/fork/modules/savant/fallback/bench_local")
def flatten(model, tier, res):
    rows = []
    for lv, sets in res.get("tiles", {}).items():
        r = {"model": model, "tier": tier, "support": lv, "schema": res.get("schema"),
             "reasoning_effort": res.get("reasoning_effort") or "", "cold_s": sets.get("cold first answer seconds")}
        for s, v in sets.items():
            if isinstance(v, dict):
                r[s + "_right"] = "%d/%d" % (v["right"], v["of"])
                r[s + "_not_json"] = v["not JSON"]
                r[s + "_invented"] = v["invented fields"]
                r[s + "_warm_s"] = v["warm seconds per answer"]
        ex = res.get("explain") or {}
        r["explain_faithful"] = "%s/%s" % (ex.get("faithful", ""), ex.get("of", "")) if ex else ""
        r["digest"] = res.get("receipt", {}).get("model_digest", "")[:19]
        rows.append(r)
    return rows


def write_summary(out, summary):
    with open(os.path.join(out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        keys = []
        for r in summary:
            keys += [k for k in r if k not in keys]
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(summary)


def main():
    import bench
    import serve
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("examples")
    ap.add_argument("--out", default="bench-out")
    ap.add_argument("--base", default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/") + "/v1")
    ap.add_argument("--tiers", default="small")
    ap.add_argument("--only", default="")
    ap.add_argument("--levels", default="bare,meanings,rich,rich+savant")
    ap.add_argument("--schema", action="store_true")
    ap.add_argument("--reasoning-effort", default=None)
    ap.add_argument("--no-pull", action="store_true")
    ap.add_argument("--hardware", default="")
    x = ap.parse_args()
    models = bench.read_csv(os.path.join(HERE, "local_models.csv"))
    models = [m for m in models if (m["tag"] in x.only.split(",") if x.only else m["tier"] in x.tiers.split(","))]
    os.makedirs(x.out, exist_ok=True)
    common = ["--support", x.levels, "--out", x.out, "--hardware", x.hardware] + (["--schema"] if x.schema else []) + (
        ["--reasoning-effort", x.reasoning_effort] if x.reasoning_effort else [])
    summary = []
    srv = serve.serve(8799)                       # the savant first: no download, same harness
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    summary += flatten("savant", "built-in", bench.main([x.examples, "--base", "http://127.0.0.1:8799/v1", "--model", "savant"] + common))
    srv.shutdown()
    for m in models:
        if not x.no_pull and subprocess.run(["ollama", "pull", m["tag"]]).returncode != 0:
            summary.append({"model": m["tag"], "tier": m["tier"], "support": "", "error": "pull failed"})
            continue
        t = time.time()
        try:
            res = bench.main([x.examples, "--base", x.base, "--model", m["tag"]] + common)
            rows = flatten(m["tag"], m["tier"], res)
            for r in rows:
                r["wall_s"] = int(time.time() - t)
            summary += rows
        except Exception as e:      # one model failing must not lose the others' rows
            summary.append({"model": m["tag"], "tier": m["tier"], "support": "", "error": str(e)[:200]})
        write_summary(x.out, summary)
    write_summary(x.out, summary)   # also when only the savant ran
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
