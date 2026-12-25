# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Builds a small site and runs it in headless Chrome: every checked answer must match the interpreter (lane-edge
holds and 'any of' own-rule answers are counted apart, never as matches). Skips without node + playwright."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def test_missing_notes():
    import build

    data, tag = build.bills(60000)
    note, known = data["note"]
    missing = ~known
    late = data["paid"][0] > data["due"][0]
    assert (missing & late & (tag == 11))[:3000].any()
    assert (note[missing] == 0).all()  # includes duplicates copied from B11
    assert (note[tag == 10] == 1).all()  # blank, still present


def main():
    if not shutil.which("node") or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True,
                                                    env=dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", ""))).returncode:
        print("skip: needs node and playwright")
        return 0
    test_missing_notes()
    d = tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--rows", "60000", "--check", "3000", "--out", os.path.join(d, "site")], check=True)
    subprocess.run(["node", os.path.join(HERE, "bench.js"), os.path.join(d, "site"), os.path.join(d, "out"), "1"], check=True,
                   env=dict(os.environ, TAKES="A"))
    b = json.load(open(os.path.join(d, "out", "bench.json")))[0]
    assert not b.get("error"), b.get("error")
    bad = {p: r.get("wrong") for p, r in b["check"].items() if r.get("wrong") or r.get("skipped")}
    assert not bad, bad
    notes = b["check"]["on time or noted"]
    assert notes["agree"] == notes["rows"], notes
    assert all(r["agree"] + r["lane_edge_holds"] + r["own_rule"] == r["rows"] for r in b["check"].values())
    subprocess.run(["node", os.path.join(HERE, "tile_check.js"), os.path.join(d, "site")], check=True)
    for take in ("A", "B"):     # Play mode: a scripted player wins every round of rounds.csv in both takes
        subprocess.run(["node", os.path.join(HERE, "game_bot.js"), os.path.join(d, "site"), take], check=True)
    print("ok: %d programs x %d rows, 0 different; tiles count what they say; every round won in both takes" % (len(b["check"]), 3000))
    return 0


if __name__ == "__main__":
    sys.exit(main())
