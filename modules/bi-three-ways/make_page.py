#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write three_ways.html: page.html with Studio's own engines and this module's data folded in, one file that opens
from disk. Usage: python make_page.py OUT_DIR   (OUT_DIR holds data.json and downloads/ from three_ways.py build)."""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
UX = os.path.join(ROOT, "semantic-layer", "ux")
PLUG = os.path.join(ROOT, "modules", "bi-plugin")
sys.path.insert(0, os.path.join(UX, "pagekit"))
import pagekit  # noqa: E402
sys.path.insert(0, PLUG)
import build as plugin_build                       # the plugins' own list of hybrid cards (pipeline scenes left out)

read = lambda *p: open(os.path.join(*p), encoding="utf-8").read()


def scope_css(css, scope=".hy-scope"):
    """The plugin's hybrids.css styles a whole page; here it lives inside one box. :root becomes the box, html/body
    rules go, and every other selector is prefixed so nothing leaks onto the page around it."""
    css = re.sub(r"^html, body \{[^}]*\}\s*$", "", css, flags=re.M)
    css = re.sub(r"^body \{[^}]*\}\s*$", "", css, flags=re.M)
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        sels, body = m.group(1).strip(), m.group(2)
        if not sels:
            continue
        scoped = ", ".join(scope if s.strip() == ":root" else "%s %s" % (scope, s.strip()) for s in sels.split(","))
        out.append("%s{%s}" % (scoped, body))
    return "\n".join(out)


def make(out_dir):
    data = json.loads(pagekit.read(os.path.join(out_dir, "data.json")))
    with open(os.path.join(HERE, "looks.csv"), encoding="utf-8", newline="") as f:
        looks = list(csv.DictReader(f))
    hyb_js = "\n".join([read(UX, "hybrids", "kit.js"), plugin_build.hybrid_entries(), read(PLUG, "core", "recipe_rows.js"),
                        read(PLUG, "core", "hybrids_view.js")])
    # mutations.js swaps a source for a broken copy through these two variables, to prove the tests notice
    flow_rows = os.environ.get("TW_SRC_FLOWROWS") or os.path.join(PLUG, "core", "flow_rows.js")
    app = os.environ.get("TW_SRC_APP") or os.path.join(HERE, "app.js")
    flow_js = "\n".join([read(UX, "flow", "core.js"), read(UX, "flow", "view.js"), read(flow_rows)])
    page = pagekit.build(os.path.join(HERE, "page.html"), os.path.join(HERE, "slots.csv"), {
        "hybrid_styles": lambda _: scope_css(read(PLUG, "core", "hybrids.css")),
        "data": lambda _: pagekit.js(data, separators=(",", ":")),
        "looks": lambda _: pagekit.js(looks, separators=(",", ":")),
        "hybrids": lambda _: pagekit.script(hyb_js),
        "flow": lambda _: pagekit.script(flow_js),
        "app": lambda _: pagekit.script(read(app)),
    })
    dest = os.environ.get("TW_DEST") or os.path.join(out_dir, "three_ways.html")
    pagekit.write(dest, page)
    return dest


if __name__ == "__main__":
    print(make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
