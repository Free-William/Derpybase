#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run Studio's suites and write site/evidence.json, the figures the launch page shows.

Each suite's own last line is kept verbatim with its exit code, so anyone can re-run one and compare. A suite
that fails or prints nothing countable stops the script: the page never shows a figure no run produced.

Run from the repository root:   python3 site/evidence.py            (about 20 to 40 minutes: the mutation
suites rebuild and re-test the page once per deliberate break)
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UX = os.path.join(ROOT, "semantic-layer", "ux")

# (kind, cwd, command). kind: checks (witness checks, each with a known-bad case), mutations (deliberate breaks
# a suite must catch) or tests (Python unittest).
SUITES = [
    ("checks", UX, ["node", "viz/test_viz.js"]),
    ("checks", UX, ["node", "viz/test_studio_page.js", "studio.html"]),
    ("checks", UX, ["node", "snap/test_snap.js"]),
    ("checks", UX, ["node", "snap/test_links.js"]),
    ("checks", UX, ["node", "snap/test_pull.js"]),
    ("checks", UX, ["node", "snap/test_kit.js"]),
    ("checks", UX, ["node", "dash/test_dash.js"]),
    ("checks", UX, ["node", "dash/test_first_open.js"]),
    ("checks", UX, ["node", "viz/test_restricted.js"]),
    ("checks", UX, ["node", "flow/test_core.js"]),
    ("checks", UX, ["node", "flow/test_flow.js"]),
    ("checks", UX, ["node", "flow/test_view.js"]),
    ("checks", UX, ["node", "flow/test_layers.js"]),
    ("checks", UX, ["node", "flow/test_loops.js"]),
    ("checks", UX, ["node", "flow/test_mobile.js"]),
    ("checks", UX, ["node", "hybtab/test_tab.js"]),
    ("checks", UX, ["node", "plan/test_routes.js"]),
    ("checks", UX, ["node", "picker/test_picker.js"]),
    ("checks", UX, ["node", "dock/test_dock.js"]),
    ("checks", UX, ["node", "adapt/test_adapt.js"]),
    ("checks", UX, ["node", "adapt/test_canvas.js"]),
    ("checks", UX, ["node", "adapt/test_tabs.js"]),
    ("checks", UX, ["node", "adapt/test_source.js"]),
    ("checks", UX, ["node", "forms/test_menu.js"]),
    ("checks", UX, ["node", "forms/test_pad.js"]),
    ("checks", UX, ["node", "forms/test_shell.js"]),
    ("checks", UX, ["node", "forms/test_look.js"]),
    ("checks", UX, ["node", "forms/test_move.js"]),
    ("checks", UX, ["node", "forms/test_more.js"]),
    ("checks", UX, ["node", "forms/test_aim.js"]),
    ("checks", UX, ["node", "forms/test_rig.js"]),
    ("checks", UX, ["node", "forms/test_rooms.js"]),
    ("checks", UX, ["node", "forms/test_found.js"]),
    ("checks", UX, ["node", "forms/test_menubar.js"]),
    ("mutations", UX, ["node", "viz/mutations.js"]),
    ("mutations", UX, ["node", "snap/mutations.js"]),
    ("mutations", UX, ["node", "snap/mutations_links.js"]),
    ("mutations", UX, ["node", "snap/mutations_pull.js"]),
    ("mutations", UX, ["node", "snap/mutations_kit.js"]),
    ("mutations", UX, ["node", "dash/mutations.js"]),
    ("mutations", UX, ["node", "viz/mutations_restricted.js"]),
    ("mutations", UX, ["node", "viz/mutations_page.js"]),
    ("mutations", UX, ["node", "flow/mutations.js"]),
    ("mutations", UX, ["node", "flow/mutations_layers.js"]),
    ("mutations", UX, ["node", "flow/mutations_loops.js"]),
    ("mutations", UX, ["node", "flow/mutations_mobile.js"]),
    ("mutations", UX, ["node", "plan/mutations.js"]),
    ("mutations", UX, ["node", "picker/mutations.js"]),
    ("mutations", UX, ["node", "dock/mutations.js"]),
    ("mutations", UX, ["node", "adapt/mutations.js"]),
    ("mutations", UX, ["node", "adapt/mutations_canvas.js"]),
    ("mutations", UX, ["node", "adapt/mutations_source.js"]),
    ("mutations", UX, ["node", "forms/mutations_move.js"]),
    ("tests", os.path.join(ROOT, "kernel"), [sys.executable, "-m", "unittest", "test_derpybase_mini", "test_semantic_layer",
                                             "test_bi_roundtrip", "test_bi_flex"]),
    ("tests", UX, [sys.executable, "-m", "unittest", "test_pipeline_bridge", "test_architecture_bridge", "test_tall_table_bridge", "test_studio_feel"]),
]

# Facts that are runs by other agents on other machines, not suites here. Each names where it is recorded.
FACTS = {
    "desktop_runs": {"value": 2, "label": "passing runs in Power BI and Tableau Desktop, every checked value matching, after a first run found two faults that were fixed",
                     "source": "STATUS.md: BEAST-Claude on another machine, Habitat 449 (Power BI Desktop 2.160, Tableau Desktop 2026.2) and 450 (Tableau 2026.3); run 447 found the two faults, fixed in c077eea"},
}

NOT_YET = [
    "All of the data is invented. No real health plan's data has been through Studio.",
    "No outside person has used it cold yet; AI stand-ins have.",
    "Another model family has reviewed parts of the kernel and the exports, not yet the whole Studio page.",
    "Performance is measured on a store of about 22,000 rows, not on a warehouse.",
]


def last_line(text):
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def count(kind, out):
    if kind == "tests":
        m = re.search(r"Ran (\d+) tests?", out)
        if not m or not re.search(r"^OK", out, re.M):
            return None
        sk = re.search(r"skipped=(\d+)", out)
        ran = int(m.group(1)) - (int(sk.group(1)) if sk else 0)   # a skipped test is not a passed one
        return ran, ran
    m = re.search(r"(\d+)\s*(?:/|of)\s*(\d+)", last_line(out)) or re.search(r"(\d+) checks?, (\d+) failed", last_line(out))
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    return (a - b, a) if "failed" in m.group(0) else (a, b)


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("figures()", "code/fork/site/evidence")
def figures(tot):
    return [{"value": tot["checks"][0], "label": "browser and engine checks run"},
                      {"value": f'{tot["mutations"][0]}/{tot["mutations"][1]}', "label": "deliberate breaks of the page and engine rules, chosen by the team, each caught by a test"},
                      {"value": tot["tests"][0], "label": "kernel, BI export and page-builder tests run (skipped ones not counted)"},
                      {"value": FACTS["desktop_runs"]["value"], "label": FACTS["desktop_runs"]["label"]}]


def main():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "semantic-layer", "kernel"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if dirty:   # the figures are stamped with HEAD, so they must describe HEAD
        sys.exit("stopped: semantic-layer/ or kernel/ has uncommitted changes; commit or revert them first\n" + dirty)
    runs, tot = [], {"checks": [0, 0], "mutations": [0, 0], "tests": [0, 0]}
    # --resume keeps each finished suite's output in a folder named for this commit, so a run that was cut off
    # (a cloud session stops a long run after two hours) picks up at the first suite it has no result for.
    # Every figure still comes from a run on this exact commit.
    keep = os.path.join(tempfile.gettempdir(), "derpy-evidence-" + commit) if "--resume" in sys.argv else None
    if keep:
        os.makedirs(keep, exist_ok=True)
    for i, (kind, cwd, cmd) in enumerate(SUITES):
        kept = keep and os.path.join(keep, f"{i:02d}.json")
        if kept and os.path.exists(kept):
            d = json.load(open(kept))
            p, out = subprocess.CompletedProcess(cmd, d["exit"]), d["out"]
        else:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=3600)
            out = p.stdout + "\n" + p.stderr
            if kept and p.returncode == 0:
                json.dump({"cmd": cmd, "exit": p.returncode, "out": out}, open(kept, "w"))
        c = count(kind, out)
        rel = os.path.relpath(cwd, ROOT)
        print(f"{rel}$ {' '.join(cmd[1:] if cmd[0] == sys.executable else cmd)} -> {last_line(out)!r} exit {p.returncode}")
        if p.returncode != 0 or c is None or c[0] != c[1]:
            sys.exit(f"stopped: {' '.join(cmd)} did not pass cleanly; no evidence.json written")
        tot[kind][0] += c[0]; tot[kind][1] += c[1]
        log = re.sub(r"[^a-z0-9]+", "-", (rel + "-" + cmd[-1]).lower()).strip("-") + ".log"
        os.makedirs(os.path.join(ROOT, "site", "evidence"), exist_ok=True)
        open(os.path.join(ROOT, "site", "evidence", log), "w").write(f"$ (cd {rel} && {' '.join(cmd)})\n# exit {p.returncode}\n" + out)
        runs.append({"kind": kind, "cwd": rel, "cmd": " ".join(os.path.basename(x) if x == sys.executable else x for x in cmd),
                     "last_line": last_line(out) if kind != "tests" else re.search(r"Ran \d+ tests? in [\d.]+s", out).group(0),
                     "passed": c[0], "of": c[1], "exit": p.returncode, "log": "site/evidence/" + log})
    tools = {"node": subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip(),
             "python": sys.version.split()[0],
             "chromium": subprocess.run(["node", "-e", "require('playwright').chromium.launch().then(async b=>{console.log(b.version());await b.close()})"],
                                        capture_output=True, text=True).stdout.strip()}
    ev = {"commit": commit, "date": datetime.date.today().isoformat(), "tools": tools,
          "figures": figures(tot),
          "facts": FACTS, "not_yet": NOT_YET, "runs": runs}
    json.dump(ev, open(os.path.join(ROOT, "site", "evidence.json"), "w"), indent=1)
    print("wrote site/evidence.json")


if __name__ == "__main__":
    main()
