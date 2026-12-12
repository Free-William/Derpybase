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


def safe_json(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def safe_js(src):
    return src.replace("</script", "<\\/script")


def make(out_dir):
    data = json.load(open(os.path.join(out_dir, "data.json")))
    looks = list(csv.DictReader(open(os.path.join(HERE, "looks.csv"))))
    page = read(HERE, "page.html")
    hyb_js = "\n".join([read(UX, "hybrids", "kit.js"), plugin_build.hybrid_entries(), read(PLUG, "core", "recipe_rows.js"),
                        read(PLUG, "core", "hybrids_view.js")])
    # mutations.js swaps a source for a broken copy through these two variables, to prove the tests notice
    flow_rows = os.environ.get("TW_SRC_FLOWROWS") or os.path.join(PLUG, "core", "flow_rows.js")
    app = os.environ.get("TW_SRC_APP") or os.path.join(HERE, "app.js")
    flow_js = "\n".join([read(UX, "flow", "core.js"), read(UX, "flow", "view.js"), read(flow_rows)])
    parts = {
        "/*VIZCSS*/": read(UX, "viz", "viz.css"),
        "/*HYBCSS*/": scope_css(read(PLUG, "core", "hybrids.css")),
        "/*FLOWCSS*/": read(UX, "flow", "flow.css"),
        "/*DATA*/": safe_json(data),
        "/*LOOKS*/": safe_json(looks),
        "/*UICOREJS*/": pagekit.ui_core(),
        "/*VIZJS*/": safe_js(read(UX, "viz", "viz.js")),
        "/*HYBJS*/": safe_js(hyb_js),
        "/*FLOWJS*/": safe_js(flow_js),
        "/*PLUGINJS*/": safe_js(read(PLUG, "core", "plugin_core.js")),
        "/*APPJS*/": safe_js(read(app)),
    }
    for k, v in parts.items():
        assert page.count(k) == 1, "placeholder %s appears %d times" % (k, page.count(k))
        page = page.replace(k, v)
    dest = os.environ.get("TW_DEST") or os.path.join(out_dir, "three_ways.html")
    open(dest, "w", encoding="utf-8").write(page)
    return dest


if __name__ == "__main__":
    print(make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
