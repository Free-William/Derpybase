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
  python build.py tableau-hybrids [--lib PATH]   recipes/tableau/dist: Studio's hybrid cards as a second viz extension
  python build.py powerbi-hybrids                recipes/powerbi/dist/*.pbiviz: the same cards as a second visual
  python build.py tableau-groovy [--lib PATH]     groovy/tableau/dist: Groovy, the beat maker (modules/groovy/toyview.js),
                                                 playing the worksheet's rows as its notes
  python build.py powerbi-groovy                  groovy/powerbi/dist/*.pbiviz: the same toy as a Power BI visual
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIZ = os.path.join(HERE, "..", "..", "semantic-layer", "ux", "viz")
SHARED = [(os.path.join(VIZ, "viz.js"), "viz.js"), (os.path.join(VIZ, "viz.css"), "viz.css"),
          (os.path.join(VIZ, "vendor", "geo-new-england.js"), "geo-new-england.js"),
          (os.path.join(VIZ, "geometry", "rows.bundle.js"), "rows.bundle.js"),
          (os.path.join(VIZ, "geometry", "rowmarks.js"), "rowmarks.js"),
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


HYB = os.path.join(HERE, "..", "..", "semantic-layer", "ux", "hybrids")
FLOW = os.path.join(HERE, "..", "..", "semantic-layer", "ux", "flow")


def hybrid_entries():
    """Studio's hybrid cards, in the gallery's order (order.json), as one script; the kit beside it."""
    import json
    order = json.load(open(os.path.join(HYB, "order.json")))
    # the claim-row cards only: the pipeline scenes (scene-*.js and their _scene-kit.js) draw the pipeline's own facts,
    # not rows a Tableau or Power BI view can hand over
    files = sorted(f for f in glob.glob(os.path.join(HYB, "entries", "*.js"))
                   if not os.path.basename(f).startswith(("scene-", "_")))
    stem = lambda f: os.path.basename(f)[:-3]
    files.sort(key=lambda f: (order.index(stem(f)) if stem(f) in order else len(order), stem(f)))
    return "\n".join("// ---- %s\n%s" % (os.path.basename(f), open(f, encoding="utf-8").read()) for f in files)


HYB_SHARED = [(os.path.join(HYB, "kit.js"), "hybrid_kit.js"), (os.path.join(HERE, "core", "recipe_rows.js"), "recipe_rows.js"),
              (os.path.join(HERE, "core", "hybrids_view.js"), "hybrids_view.js"), (os.path.join(HERE, "core", "hybrids.css"), "hybrids.css"),
              # the Flows tab's own grammar and drawing (semantic-layer/ux/flow), and the host-rows adapter for them
              (os.path.join(FLOW, "core.js"), "flow_core.js"), (os.path.join(FLOW, "view.js"), "flow_view.js"),
              (os.path.join(FLOW, "flow.css"), "flow.css"), (os.path.join(HERE, "core", "flow_rows.js"), "flow_rows.js")]


def tableau_hybrids(lib=None):
    out = os.path.join(HERE, "recipes", "tableau", "dist")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for src, name in HYB_SHARED:
        shutil.copy(src, os.path.join(out, name))
    open(os.path.join(out, "hybrid_entries.js"), "w", encoding="utf-8", newline="\n").write(hybrid_entries())
    for name in ("hybrids.html", "hybrids_main.js", "derpy-hybrids.trex"):
        shutil.copy(os.path.join(HERE, "recipes", "tableau", name), os.path.join(out, name))
    if lib:
        shutil.copy(lib, os.path.join(out, "tableau.extensions.1.latest.js"))
    return out


def powerbi_hybrids(audit=True):
    import json
    root = os.path.join(HERE, "recipes", "powerbi")
    vend = os.path.join(root, "src", "vendor")
    shutil.rmtree(vend, ignore_errors=True)
    os.makedirs(vend)
    for src, name in HYB_SHARED:
        shutil.copy(src, os.path.join(vend, name))
    open(os.path.join(vend, "hybrid_entries.js"), "w", encoding="utf-8", newline="\n").write(hybrid_entries())
    # the format pane's card list comes from the entries themselves, so a new card appears without editing JSON
    cards = subprocess.run(["node", "-e", "global.window=global;require(process.argv[1]);require(process.argv[2]);"
                            "const F=require(process.argv[3]);"
                            "console.log(JSON.stringify(HYBRIDS.map(h=>({value:h.id,displayName:h.title})).concat(F.CARDS.map(c=>({value:c.id,displayName:c.title})))))",
                            os.path.join(vend, "hybrid_kit.js"), os.path.join(vend, "hybrid_entries.js"), os.path.join(vend, "flow_rows.js")],
                           capture_output=True, text=True, check=True).stdout
    cap_path = os.path.join(root, "capabilities.json")
    cap = json.load(open(cap_path))
    cap["objects"]["view"]["properties"]["card"]["type"]["enumeration"] = json.loads(cards)
    json.dump(cap, open(cap_path, "w"), indent=2)
    if not os.path.isdir(os.path.join(root, "node_modules")):
        nm = os.path.join(HERE, "powerbi", "node_modules")
        if os.path.isdir(nm):
            os.symlink(nm, os.path.join(root, "node_modules"))
        else:
            subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=root, check=True)
    subprocess.run(["npx", "pbiviz", "package"], cwd=root, check=True)
    if audit:
        subprocess.run(["npx", "pbiviz", "package", "--certification-audit"], cwd=root, check=True)
    return sorted(glob.glob(os.path.join(root, "dist", "*.pbiviz")))[-1]


GROOVY = os.path.join(HERE, "..", "groovy")
GROOVY_SHARED = [(os.path.join(GROOVY, "toyview.js"), "toyview.js"), (os.path.join(HERE, "core", "groovy_rows.js"), "groovy_rows.js"),
                (os.path.join(HERE, "core", "groovy_host.js"), "groovy_host.js"), (os.path.join(HERE, "core", "groovy_host.css"), "groovy_host.css")]


def groovy_toyview():
    """toyview.js is built from Groovy's rows and feel.js's voices; build it fresh so the plugins carry the current toy."""
    subprocess.run([sys.executable, os.path.join(GROOVY, "build.py")], check=True, stdout=subprocess.DEVNULL)


def tableau_groovy(lib=None):
    groovy_toyview()
    out = os.path.join(HERE, "groovy", "tableau", "dist")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for src, name in GROOVY_SHARED:
        shutil.copy(src, os.path.join(out, name))
    for name in ("groovy.html", "groovy_main.js", "derpy-groovy.trex"):
        shutil.copy(os.path.join(HERE, "groovy", "tableau", name), os.path.join(out, name))
    if lib:
        shutil.copy(lib, os.path.join(out, "tableau.extensions.1.latest.js"))
    return out


def powerbi_groovy(audit=True):
    groovy_toyview()
    root = os.path.join(HERE, "groovy", "powerbi")
    vend = os.path.join(root, "src", "vendor")
    shutil.rmtree(vend, ignore_errors=True)
    os.makedirs(vend)
    for src, name in GROOVY_SHARED:
        shutil.copy(src, os.path.join(vend, name))
    if not os.path.isdir(os.path.join(root, "node_modules")):
        for nm in (os.path.join(HERE, "powerbi", "node_modules"), os.path.join(HERE, "recipes", "powerbi", "node_modules")):
            if os.path.isdir(nm):
                os.symlink(os.path.relpath(nm, root), os.path.join(root, "node_modules"))
                break
        else:
            subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=root, check=True)
    subprocess.run(["npx", "pbiviz", "package"], cwd=root, check=True)
    if audit:
        subprocess.run(["npx", "pbiviz", "package", "--certification-audit"], cwd=root, check=True)
    return sorted(glob.glob(os.path.join(root, "dist", "*.pbiviz")))[-1]


if __name__ == "__main__":
    a = sys.argv[1:]
    targets = {"tableau": tableau, "powerbi": powerbi, "tableau-hybrids": tableau_hybrids, "powerbi-hybrids": powerbi_hybrids,
               "tableau-groovy": tableau_groovy, "powerbi-groovy": powerbi_groovy}
    if not a or a[0] not in targets:
        sys.exit(__doc__)
    if a[0].startswith("tableau"):
        print(targets[a[0]](a[a.index("--lib") + 1] if "--lib" in a else None))
    else:
        print(targets[a[0]]())
