# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rebuild each sample store by running its steps.csv through the real door, one row per command, at the recorded
time the row names. So a sample is exactly what a person would get by typing those commands, and nothing else.
`@file.csv` in an approve row means every entity that file proposes; a `start_from` row runs another sample's
steps first.   python make_samples.py [OUT_FOLDER]"""
import csv
import os
import shlex
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import paper_trail  # noqa: E402


def steps(src, out, pack, commands=None):
    here = os.getcwd()
    os.chdir(src)   # steps name their files relative to the sample
    try:
        with open("steps.csv", newline="", encoding="utf-8") as f:
            for step in csv.DictReader(f):
                if step["command"] == "start_from":   # another sample's steps first: a stack's sample builds on the one below
                    steps(os.path.abspath(step["args"]), out, pack, commands)
                    os.chdir(src)
                    continue
                args = []
                for a in shlex.split(step["args"]):
                    if a.startswith("@"):
                        with open(a[1:], newline="", encoding="utf-8") as g:
                            args += list(dict.fromkeys(r["entity"] for r in csv.DictReader(g)))
                    else:
                        args.append(a)
                tail = ["--dir", out, "--at", step["at"]] + (["--pack", pack] if pack else [])
                if step["command"] in (commands or {}):   # a command a pack higher in the stack brings, such as prove
                    code = commands[step["command"]](args + tail)
                else:
                    code = paper_trail.main([step["command"]] + args + tail)
                if code not in (0, 1):
                    raise SystemExit("step failed: %s %s" % (step["command"], step["args"]))
    finally:
        os.chdir(here)


def run(sample, out, pack=None, commands=None):
    """sample: a folder name beside this file, or any folder with a steps.csv. pack: a pack that extends Paper Trail."""
    src = os.path.join(HERE, sample) if not os.path.isabs(sample) else sample
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    steps(src, out, pack, commands)
    return out


def commit(src, pack=None, commands=None):
    """The committed sample: rows.csv and the page beside the inputs."""
    out = run(src, os.path.join(src, "store"), pack, commands)
    shutil.copy(os.path.join(out, "rows.csv"), os.path.join(src, "rows.csv"))
    shutil.rmtree(os.path.join(src, "out"), ignore_errors=True)
    shutil.copytree(os.path.join(out, "out"), os.path.join(src, "out"))
    shutil.rmtree(out)


if __name__ == "__main__":
    for name in ("requirements", "policy"):
        if len(sys.argv) > 1:
            run(name, os.path.join(sys.argv[1], name))
        else:
            commit(os.path.join(HERE, name))
