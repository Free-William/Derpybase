# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Assemble the "Drawn from rows" page: index.html plus the generated pages it frames.

    python docs/drawn/build.py [out_dir]      (default: docs/drawn/site, not committed)

It rebuilds the six row apps and Studio from their rows, then copies them beside index.html.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "site"))
os.makedirs(os.path.join(out, "apps"), exist_ok=True)
packs = os.path.join(ROOT, "apps", "rowapp", "packs")
for pack in sorted(os.listdir(packs)):
    subprocess.run([sys.executable, os.path.join(ROOT, "apps", "rowapp", "rowapp.py"), os.path.join(packs, pack)], check=True)
    shutil.copy(os.path.join(packs, pack, "out", "app.html"), os.path.join(out, "apps", pack + ".html"))
ux = os.path.join(ROOT, "semantic-layer", "ux")
subprocess.run([sys.executable, "studio_bridge.py"], cwd=ux, check=True)
shutil.copy(os.path.join(ux, "studio.html"), os.path.join(out, "studio.html"))
shutil.copy(os.path.join(HERE, "index.html"), os.path.join(out, "index.html"))
print("wrote", out)
