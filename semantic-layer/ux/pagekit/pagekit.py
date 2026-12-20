# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""One way to build a self-contained page: a template, its slots, and what goes in each.

Every page builder used to escape and fill its template its own way (eleven copies, four marker spellings), and only
some checked that a marker was there. A marker that is missing, or there twice, ships a page with no data or with
data in the wrong place, and nothing says so. Here:

  js(obj)          an object as JSON that is safe inside <script> ("</" is written "<\\/")
  script(text)     JavaScript or JSON text that is safe inside <script> ("</script", any case, is written "<\\/script")
  fill(page, {marker: text, ...}, name)
                   fills each marker in order; a marker that isn't there exactly once stops the build, naming it
  slots(path, base, fns)
                   a page's slots as rows (slots.csv): marker, kind, sources, join, why. Kinds:
                     text    the source files, joined (CSS, HTML)
                     script  the source files, joined, made safe for <script>
                     json    a JSON file's text, made safe for <script>
                     fn      computed by the builder: sources names a function in fns, called with the page so far
                   sources are paths from base, separated by "|"; join is "nl" for a newline between files, else none.
  build(template, slots_csv, fns, name)
                   reads the template and fills every slot row, in row order.

Standard library only.
"""
import csv
import json
import os
import re

KINDS = ("text", "script", "json", "fn")


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("_safe_json()", "code/fork/semantic-layer/ux/pagekit/pagekit")
def _safe_json(text):
    """Make JSON text safe inside <script> (</, <!--, U+2028, U+2029) while staying valid JSON."""
    return (text.replace("</", "<\\/")
                .replace("<!--", "\\u003c!--")
                .replace("\u2028", "\\u2028")
                .replace("\u2029", "\\u2029"))


def js(obj, **kw):
    """obj as JSON that can sit inside <script>: json.dumps(obj, **kw) with </, <!--, U+2028, U+2029 escaped."""
    return _safe_json(json.dumps(obj, **kw))


def script(text):
    """Text that can sit inside <script>: "</script" written "<\\/script"."""
    return re.sub(r"</(script)", r"<\\/\1", text, flags=re.I)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def fill(page, values, name="page"):
    """Fill each marker in values (in order) in page. Each must occur exactly once at the moment it is filled."""
    for marker, text in values.items():
        n = page.count(marker)
        if n != 1:
            raise SystemExit("%s: placeholder %s must appear exactly once (found %d)" % (name, marker, n))
        page = page.replace(marker, text)
    return page


def folder(path):
    """Every rows/*.csv in a folder, by file name without .csv (plain tables, no slot checks)."""
    out = {}
    for f in sorted(os.listdir(path)):
        if f.endswith(".csv"):
            with open(os.path.join(path, f), newline="", encoding="utf-8") as fh:
                out[f[:-4]] = list(csv.DictReader(fh))
    return out


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        out = list(csv.DictReader(f))
    for i, r in enumerate(out, 2):
        if r.get("kind") not in KINDS:
            raise SystemExit("%s line %d: kind %r is not one of %s" % (path, i, r.get("kind"), ", ".join(KINDS)))
        if not r.get("marker") or not r.get("sources"):
            raise SystemExit("%s line %d: marker and sources are required" % (path, i))
    return out


def value(r, base, page, fns):
    """What one slot row puts in the page."""
    if r["kind"] == "fn":
        if r["sources"] not in fns:
            raise SystemExit("slot %s: the builder has no function %r" % (r["marker"], r["sources"]))
        return fns[r["sources"]](page)
    parts = [read(os.path.join(base, p)) for p in r["sources"].split("|")]
    text = ("\n" if r.get("join") == "nl" else "").join(parts)
    if r["kind"] == "script":
        return script(text)
    if r["kind"] == "json":
        return _safe_json(text)
    return text


def write(path, page):
    """Write a built page as UTF-8 with LF line ends on every system, so a build on Windows matches one anywhere."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


def write_data(template, out, data, marker="/*DATA*/null", separators=(",", ":"), **options):
    """Build a single-data-slot page. Validate the template before opening the destination."""
    payload = js(data, separators=separators, **options)
    page = fill(read(template), {marker: payload}, os.path.basename(template))
    write(out, page)
    return page


def build(template, slots_csv, fns=None, name=None, base=None):
    """The template with every slot row of slots_csv filled, in row order. Paths are from base (default: the CSV's folder)."""
    base = base or os.path.dirname(os.path.abspath(slots_csv))
    page, name = read(template), name or os.path.basename(template)
    for r in rows(slots_csv):
        page = fill(page, {r["marker"]: value(r, base, page, fns or {})}, name)
    return page
