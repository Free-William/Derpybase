# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Description word F1 for an eval_lora.py run, read back from its eval_rows_*.csv (EXPERIMENT).

eval_lora.py scores captions by word F1 but descriptions only by three checks; fork1.py adds a description word F1.
This puts the first run on the same footing without regenerating anything.

  python lora/desc_f1_rows.py MODULES_SAVANT_DIR      (reads work/run/eval_rows_*.csv)
"""
import csv
import json
import os
import sys

sav = sys.argv[1]
sys.path.insert(0, sav)
import evaluate  # noqa: E402

for name in ("lora_sft_held", "lora_sft_heronwood", "base_sft_held", "base_sft_heronwood"):
    rows = list(csv.DictReader(open(os.path.join(sav, "work", "run", "eval_rows_%s.csv" % name), encoding="utf-8")))
    f = []
    for r in rows:
        truth = json.loads(r["truth"])["description"]
        try:
            d = str(json.loads(r["output"].strip().split("\n")[0]).get("description", ""))
        except Exception:
            d = ""
        f.append(evaluate.tokf1(d, truth))
    print(name, "description word F1 %.3f (n=%d)" % (sum(f) / len(f), len(f)))
