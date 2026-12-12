# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rebuild the whole experiment from rows with one command (EXPERIMENT): roll the practice warehouses, train the
savant, build the Heronwood, TPC-DS and Ossie test sets, score savant and rules on every one, and write

  weights.csv   the model, as rows (model, feature, label, weight)
  words.csv     the caption word table, as rows
  results.csv   every score (set, task, proposer)

Fixed seeds, so the same rows give the same model and the same scores on any box. About 20 seconds on 4 CPU cores.

  python run_all.py [--work DIR]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN = "school,nonprofit,retail,hr,transit,utilities,housing,parks"
HELD = "library,food_bank,sports"


def sh(*args):
    subprocess.run([sys.executable] + list(args), check=True, cwd=HERE, stdout=subprocess.DEVNULL)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", default=None)
    x = ap.parse_args(argv)
    w = x.work or tempfile.mkdtemp(prefix="savant-")
    os.makedirs(w, exist_ok=True)
    t0 = time.time()
    sh("make_corpus.py", os.path.join(w, "train.jsonl"), "--domains", TRAIN, "--n", "80", "--seed", "1")
    sh("make_corpus.py", os.path.join(w, "in.jsonl"), "--domains", TRAIN, "--n", "10", "--seed", "7")
    sh("make_corpus.py", os.path.join(w, "held.jsonl"), "--domains", HELD, "--n", "40", "--seed", "99")
    sh("savant.py", "train", os.path.join(w, "train.jsonl"), "--out", HERE)
    sh("heronwood.py", os.path.join(w, "heronwood"))
    sh("tpcds.py", os.path.join(w, "tpcds.json"))
    sh("ossie_blind.py", os.path.join(w, "ossie"))
    sets = ["in:%s/in.jsonl" % w, "held:%s/held.jsonl" % w, "heronwood:%s/heronwood/heronwood.json" % w,
            "tpcds:%s/tpcds.json" % w] + ["ossie-%s:%s/ossie/%s.json" % (m, w, m)
                                          for m in ("flights", "people", "sap", "renamed")]
    subprocess.run([sys.executable, "evaluate.py", "--sets", ",".join(sets), "--model", HERE,
                    "--out", os.path.join(HERE, "results.csv")], check=True, cwd=HERE)
    print("\nrebuilt in %.0f s; work files in %s" % (time.time() - t0, w))


if __name__ == "__main__":
    main()
