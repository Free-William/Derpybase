# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run bench.py on every small model in local_models.csv through a local Ollama, plus the savant (EXPERIMENT).

For a box that has Ollama (the DERPY box, BEAST). Pulls each model that isn't there yet (a download: about 1-5 GB
each; pass --no-pull to use only what is already installed), runs both tasks, and writes one summary row per model
to OUT/summary.csv next to the per-question files. CPU is fine; the savant row runs from this folder with no download.

  python fallback/bench_local.py EXAMPLES_DIR [--out bench-out] [--no-pull] [--only qwen3.5:2b,phi4-mini]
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
OLLAMA = "http://127.0.0.1:11434/v1"


def bench(examples, base, model, out, extra=()):
    cmd = [sys.executable, os.path.join(HERE, "bench.py"), examples, "--base", base, "--model", model, "--out", out,
           *extra]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return {"model": model, "error": (r.stderr or r.stdout)[-300:]}
    return json.loads(r.stdout[r.stdout.index("{"):])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("examples")
    ap.add_argument("--out", default="bench-out")
    ap.add_argument("--no-pull", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--base", default=OLLAMA, help="the Ollama endpoint, e.g. a Docker one on another port")
    ap.add_argument("--reasoning-effort", default="", help='passed to bench.py; "none" turns thinking off')
    x = ap.parse_args()
    extra = ("--reasoning-effort", x.reasoning_effort) if x.reasoning_effort else ()
    with open(os.path.join(HERE, "local_models.csv"), newline="", encoding="utf-8") as f:
        models = [r for r in csv.DictReader(f)]
    if x.only:
        keep = set(x.only.split(","))
        models = [m for m in models if m["tag"] in keep]
    os.makedirs(x.out, exist_ok=True)
    rows = []
    # the savant first: its own server on a spare port, no download
    sys.path.insert(0, HERE)
    import serve
    srv = serve.serve(8799)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    rows.append({"tag": "savant", "family": "DERPYBase rows", "params": "66 weight rows",
                 **bench(x.examples, "http://127.0.0.1:8799/v1", "savant", x.out)})
    srv.shutdown()
    for m in models:
        if not x.no_pull:
            print("pulling", m["tag"], flush=True)
            if subprocess.run(["ollama", "pull", m["tag"]]).returncode != 0:
                rows.append({"tag": m["tag"], "family": m["family"], "params": m["params"], "error": "pull failed"})
                continue
        t = time.time()
        print("benching", m["tag"], flush=True)
        res = bench(x.examples, x.base, m["tag"], x.out, extra)
        rows.append({"tag": m["tag"], "family": m["family"], "params": m["params"],
                     "reasoning_effort": x.reasoning_effort or "default", "wall_seconds": int(time.time() - t), **res})
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(os.path.join(x.out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
