# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the architecture walk: each rule sorts a known line into its bucket, every word the rows name is a
live Derpish word or marked missing, and changing a row changes the answer (the rows drive it, not the code)."""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import walk  # noqa: E402

PY = '''"""A module docstring."""
import os

COLOURS = {"red": 1, "green": 2, "blue": 3}
SCHEMA = """
CREATE TABLE t (a TEXT);
"""


def kind(x):
    if x == "a":
        return 1
    elif x == "b":
        return 2
    elif x == "c":
        return 3
    return 0


def add(a, b):
    return a + b


def read(p):
    return open(p).read()


def show(x):
    print(x)


def name(n):
    return f"hello {n}"


def follow(path, v):
    for step in path:
        v = v.get(step)
    return v


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
'''
JS = '''const ROWS = [1, 2, 3, 4];
const big = ROWS.filter(x => x > 1);
document.querySelector("#a").textContent = "hi";
const say = `hi ${big.length}`;
'''
HTML = '''<!DOCTYPE html>
<html><body>
<style>
.a { color: red; }
</style>
<div class="a">hi</div>
<script>
const n = [1, 2].map(x => x * 2);
</script>
</body></html>
'''
FAILS = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def mini():
    d = tempfile.mkdtemp(prefix="walk-")
    os.makedirs(os.path.join(d, "modules", "derpish", "rows"))
    shutil.copy(os.path.join(ROOT, "modules", "derpish", "rows", "words.csv"), os.path.join(d, "modules", "derpish", "rows"))
    os.makedirs(os.path.join(d, "kernel"))
    for rel, text in (("kernel/k.py", PY), ("kernel/k.js", JS), ("kernel/k.html", HTML), ("kernel/k.css", ".b { margin: 0; }\n")):
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write(text)
    return d


def lines_of(d):
    """{(file, line text): bucket} for the mini repo."""
    out = {}
    real_show = walk.SHOW
    import contextlib
    import io
    for rel in ("kernel/k.py", "kernel/k.js", "kernel/k.html"):
        walk.SHOW = {"file": rel}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            walk.walk(d, use_cards=False)
        for ln in buf.getvalue().splitlines():
            bucket, rest = ln[:16].strip(), ln[16:]
            text = rest[28:].strip() if len(rest) > 28 else ""
            out[(rel, text)] = bucket
    walk.SHOW = real_show
    return out


def main():
    d = mini()
    try:
        b = lines_of(d)
        want = [
            ("kernel/k.py", '"""A module docstring."""', "prose"),
            ("kernel/k.py", "import os", "wiring"),
            ("kernel/k.py", 'COLOURS = {"red": 1, "green": 2, "blue": 3}', "rows:data"),
            ("kernel/k.py", "CREATE TABLE t (a TEXT);", "card:template"),
            ("kernel/k.py", 'if x == "a":', "rows:data"),
            ("kernel/k.py", "return a + b", "rows:logic"),
            ("kernel/k.py", "return open(p).read()", "host"),
            ("kernel/k.py", 'return f"hello {n}"', "rows:needs-word"),
            ("kernel/k.py", "for step in path:", "rows:needs-word"),
            ("kernel/k.py", 'ap.add_argument("--repo", default=".")', "rows:data"),
            ("kernel/k.js", "const ROWS = [1, 2, 3, 4];", "rows:data"),
            ("kernel/k.js", "const big = ROWS.filter(x => x > 1);", "rows:logic"),
            ("kernel/k.js", 'document.querySelector("#a").textContent = "hi";', "host"),
            ("kernel/k.js", "const say = `hi ${big.length}`;", "rows:needs-word"),
            ("kernel/k.html", ".a { color: red; }", "rows:style"),
            ("kernel/k.html", '<div class="a">hi</div>', "card:markup"),
            ("kernel/k.html", "const n = [1, 2].map(x => x * 2);", "rows:logic"),
        ]
        for rel, text, bucket in want:
            got = b.get((rel, text))
            ok(got == bucket, "%s: %s -> %s (got %s)" % (rel, text, bucket, got))
        book = walk.Book(ROOT)
        ok(not book.unknown_words, "every mapped word is a live Derpish word or marked need: (stale: %s)" % book.unknown_words)
        # the rows drive it: take 'print' out of markers.csv and printing stops being host
        keep = book.markers[("py", "name")]
        saved = walk.Book.__init__

        def without_open(self, root):
            saved(self, root)
            self.markers[("py", "name")] = [m for m in self.markers[("py", "name")] if m[0] != "print"]
        walk.Book.__init__ = without_open
        try:
            b2 = lines_of(d)
        finally:
            walk.Book.__init__ = saved
        ok(b.get(("kernel/k.py", "print(x)")) == "host" and b2.get(("kernel/k.py", "print(x)")) != "host" and keep,
           "mutant: without the 'print' marker row, printing is no longer host")
        ok(walk.word_order({frozenset({"a"}): 5, frozenset({"a", "b"}): 3, frozenset({"c"}): 4})[:2] == [("a", 5), ("c", 4)],
           "word order frees the most lines first")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("%d failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
