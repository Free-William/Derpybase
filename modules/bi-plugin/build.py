#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build both plugins from the same two files: Studio's chart engine (semantic-layer/ux/viz/viz.js) and the plugin
core (core/plugin_core.js). Nothing is copied by hand, so the plugins draw exactly what Studio draws.

  python build.py tableau [--lib PATH]   tableau/dist/: index.html, the manifest, engine, core, glue. --lib copies
                                         Tableau's tableau.extensions.1.latest.js (Apache-2.0, from
                                         github.com/tableau/extensions-api, lib/) into dist; without it the page
                                         needs the file beside it when served.
  python build.py powerbi                powerbi/dist/*.pbiviz via Microsoft's pbiviz (npm install first), then the
                                         certification audit (no fetch, XMLHttpRequest or eval)
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIZ = os.path.join(HERE, "..", "..", "semantic-layer", "ux", "viz")
SHARED = [(os.path.join(VIZ, "viz.js"), "viz.js"), (os.path.join(VIZ, "viz.css"), "viz.css"),
          (os.path.join(HERE, "core", "plugin_core.js"), "plugin_core.js"), (os.path.join(HERE, "core", "plugin.css"), "plugin.css")]


def tableau(lib=None):
    out = os.path.join(HERE, "tableau", "dist")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for src, name in SHARED:
        shutil.copy(src, os.path.join(out, name))
    for name in ("index.html", "tableau_main.js", "derpy-states.trex"):
        shutil.copy(os.path.join(HERE, "tableau", name), os.path.join(out, name))
    if lib:
        shutil.copy(lib, os.path.join(out, "tableau.extensions.1.latest.js"))
    return out


def powerbi(audit=True):
    root = os.path.join(HERE, "powerbi")
    vend = os.path.join(root, "src", "vendor")
    shutil.rmtree(vend, ignore_errors=True)
    os.makedirs(vend)
    for src, name in SHARED:
        shutil.copy(src, os.path.join(vend, name))
    if not os.path.isdir(os.path.join(root, "node_modules")):
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=root, check=True)
    subprocess.run(["npx", "pbiviz", "package"], cwd=root, check=True)
    if audit:
        subprocess.run(["npx", "pbiviz", "package", "--certification-audit"], cwd=root, check=True)
    return sorted(glob.glob(os.path.join(root, "dist", "*.pbiviz")))[-1]


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("tableau", "powerbi"):
        sys.exit(__doc__)
    if a[0] == "tableau":
        print(tableau(a[a.index("--lib") + 1] if "--lib" in a else None))
    else:
        print(powerbi())
