#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write your_layer.html: page.html with Studio's DViz, the writers, the app and this module's data folded in, one file
that opens from disk. Usage: python make_page.py OUT_DIR   (OUT_DIR holds data.json from your_layer.py build)."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
VIZ = os.path.join(ROOT, "semantic-layer", "ux", "viz")
read = lambda *p: open(os.path.join(*p), encoding="utf-8").read()


def safe_json(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def safe_js(src):
    return src.replace("</script", "<\\/script")


def make(out_dir):
    data = json.load(open(os.path.join(out_dir, "data.json"), encoding="utf-8"))
    page = read(HERE, "page.html")
    # mutations swap a source for a broken copy through these variables, to prove the tests notice
    writers = os.environ.get("YL_SRC_WRITERS") or os.path.join(HERE, "writers.js")
    app = os.environ.get("YL_SRC_APP") or os.path.join(HERE, "app.js")
    parts = {"/*VIZCSS*/": read(VIZ, "viz.css"), "/*DATA*/": safe_json(data), "/*VIZJS*/": safe_js(read(VIZ, "viz.js")),
             "/*WRITERSJS*/": safe_js(read(writers)), "/*APPJS*/": safe_js(read(app))}
    for k, v in parts.items():
        assert page.count(k) == 1, "placeholder %s appears %d times" % (k, page.count(k))
        page = page.replace(k, v)
    dest = os.environ.get("YL_DEST") or os.path.join(out_dir, "your_layer.html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(page)
    return dest


if __name__ == "__main__":
    print(make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
