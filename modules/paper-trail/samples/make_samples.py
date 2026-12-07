# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rebuild each sample store by running its steps.csv through the real door, one row per command, at the recorded
time the row names. So a sample is exactly what a person would get by typing those commands, and nothing else.
`@file.csv` in an approve row means every entity that file proposes.   python make_samples.py [OUT_FOLDER]"""
import csv
import os
import shlex
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import paper_trail  # noqa: E402


def run(sample, out, pack=None):
    src = os.path.join(HERE, sample) if not os.path.isabs(sample) else sample
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    here = os.getcwd()
    os.chdir(src)   # steps name their files relative to the sample
    try:
        with open("steps.csv", newline="", encoding="utf-8") as f:
            for step in csv.DictReader(f):
                args = []
                for a in shlex.split(step["args"]):
                    if a.startswith("@"):
                        with open(a[1:], newline="", encoding="utf-8") as g:
                            args += list(dict.fromkeys(r["entity"] for r in csv.DictReader(g)))
                    else:
                        args.append(a)
                code = paper_trail.main([step["command"]] + args + ["--dir", out, "--at", step["at"]] +
                                        (["--pack", pack] if pack else []))
                if code not in (0, 1):
                    raise SystemExit("step failed: %s %s" % (step["command"], step["args"]))
    finally:
        os.chdir(here)
    return out


if __name__ == "__main__":
    for name in ("requirements", "policy"):
        out = os.path.join(sys.argv[1], name) if len(sys.argv) > 1 else os.path.join(HERE, name, "store")
        run(name, out)
        if len(sys.argv) < 2:   # the committed sample: rows.csv and the page beside the inputs
            shutil.copy(os.path.join(out, "rows.csv"), os.path.join(HERE, name, "rows.csv"))
            shutil.rmtree(os.path.join(HERE, name, "out"), ignore_errors=True)
            shutil.copytree(os.path.join(out, "out"), os.path.join(HERE, name, "out"))
            shutil.rmtree(out)
