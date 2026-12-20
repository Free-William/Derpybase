"""Build the Derpish fork of our repo: every plain function that can be said in Derpish is, and runs as Derpish.

    python make_fork.py plan            translate; write pack/ (the rows) and out/said.csv, out/refusals.csv
    python make_fork.py apply           also put @_dfork.said(...) over each said function, in place (fork branch only)

Which functions are tried: module-level functions (not methods, not decorated) in the repo's product Python, the same
files the architecture walk reads (tools/data-in-code/walk), minus the Derpish interpreter and this fork's own tools.
A function that calls another of the same file's functions is said only if that one is said too.
"""
import argparse
import ast
import csv
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "modules", "derpish"))
import derpish  # noqa: E402
import preview  # noqa: E402
import py2derp  # noqa: E402

NOT_THESE = ("modules/derpish/", "tools/data-in-code/walk/")
TEST = re.compile(r"(^|/)(tests?|testing)(/|$)|(^|/)test_[^/]*$|_test\.|(^|/)conftest\.py$|(^|/)mutat", re.I)


def product_py(root):
    sys.path.insert(0, os.path.join(root, "tools", "code-layer"))
    import layer  # noqa: E402
    skips = layer.skipped(root)
    listed = subprocess.run(["git", "-C", root, "ls-files", "*.py"], capture_output=True, text=True).stdout.split()
    for rel in sorted(listed):
        if TEST.search(rel) or rel.startswith(NOT_THESE) or any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in skips):
            continue
        yield rel


def plan(root, use_preview=True):
    words = set(derpish.Language().words) | ({r["word"] for r in preview.rows()} if use_preview else set())
    said, refused = [], []
    for rel in product_py(root):
        try:
            tree = ast.parse(open(os.path.join(root, rel), encoding="utf-8").read())
        except (SyntaxError, UnicodeDecodeError):
            continue
        fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        consts, seen = {}, Counter()
        for n in tree.body:   # module constants written as plain values: said where they are used
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AnnAssign, ast.AugAssign)) else []):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        seen[x.id] += 1
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                try:
                    ast.literal_eval(n.value)
                    consts[n.targets[0].id] = n.value
                except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                    pass
        consts = {k: v for k, v in consts.items() if seen[k] == 1}
        scope = "code/fork/" + rel[:-3]
        ok = {}
        why = {}
        for name, fn in fns.items():
            if fn.decorator_list:
                why[name] = "decorated (the decorator changes what it means)"
        candidates = set(fns) - set(why)
        while True:   # a function said only if every same-file function it calls is said too
            ok.clear()
            for name in sorted(candidates):
                try:
                    ok[name] = py2derp.translate(fns[name], scope, {c: fns[c] for c in candidates}, words, use_preview, consts)
                except py2derp.NoWord as e:
                    why[name] = str(e)
                except RecursionError:
                    why[name] = "too deeply nested to walk"
            drop = set(candidates) - set(ok)
            if not drop:
                break
            candidates -= drop
            for n in drop:
                if n not in why:
                    why[n] = "calls a function that is not said"
        for name in sorted(ok):
            said.append({"file": rel, "function": name, "line": fns[name].lineno, "scope": scope, "programs": ok[name]})
        for name in sorted(why):
            refused.append({"file": rel, "function": name, "line": fns[name].lineno, "reason": why[name]})
    return said, refused


def write_pack(said, refused, out):
    pack = os.path.join(HERE, "pack")
    shutil.rmtree(pack, ignore_errors=True)
    os.makedirs(pack)
    with open(os.path.join(pack, "pack.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["key", "value"])
        w.writerows([["name", "fork-repo"], ["version", "1"], ["scope", "code/fork"], ["needs", ""],
                     ["says", "The Derpish fork of our repo (Will, 2026-12-20): every plain function make_fork.py could say in Derpish."]])
    scopes = sorted({s["scope"] for s in said})
    with open(os.path.join(pack, "scopes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scope", "uses", "says", "source"])
        w.writerow(["code/fork", "", "Our own repo, said in Derpish by make_fork.py.", "modules/derpish/findings/fork-repo"])
        for s in scopes:
            w.writerow([s, "", "Functions of %s.py" % s[len("code/fork/"):], s[len("code/fork/"):] + ".py"])
    with open(os.path.join(pack, "programs.csv"), "w", newline="", encoding="utf-8") as fp, \
            open(os.path.join(pack, "steps.csv"), "w", newline="", encoding="utf-8") as fs:
        wp, ws = csv.writer(fp), csv.writer(fs)
        wp.writerow(["program", "scope", "takes", "gives", "says", "about", "source"])
        ws.writerow(["program", "scope", "step", "name", "word", "args"])
        for s in said:
            for p in s["programs"]:
                wp.writerow([p["program"], p["scope"], p["takes"], p["gives"], p["program"], p["about"],
                             "%s:%d %s" % (s["file"], s["line"], s["function"])])
                for i, st in enumerate(p["steps"], 1):
                    ws.writerow([p["program"], p["scope"], i, st["name"], st["word"], st["args"]])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "said.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "function", "line", "program", "scope", "tier", "steps", "python_lines"])
        for s in said:
            main = s["programs"][-1]
            w.writerow([s["file"], s["function"], s["line"], main["program"], s["scope"], s["tier"],
                        sum(len(p["steps"]) for p in s["programs"]), s.get("lines", "")])
    with open(os.path.join(out, "refusals.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["file", "function", "line", "reason"])
        w.writeheader()
        w.writerows(refused)


def apply(root, said):
    by_file = {}
    for s in said:
        by_file.setdefault(s["file"], []).append(s)
    for rel, items in by_file.items():
        p = os.path.join(root, rel)
        lines = open(p, encoding="utf-8").read().split("\n")
        tree = ast.parse("\n".join(lines))
        first = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        depth = rel.count("/")
        up = ", ".join(['".."'] * depth) if depth else ""
        here = "_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), %s\"modules\", \"derpish\", \"findings\", \"fork-repo\")" % (up + ", " if up else "")
        # The switch is found beside the repo, or through DERPISH_FORK_HOME when the file was copied out of it (a
        # test that copies a folder to a temp dir, breaks.csv row 6). Not found: the file runs as its plain Python,
        # because keeping Python is always allowed (Will 12-20 22:02Z); DERPISH_FORK_STRICT=1 makes it an error.
        header = "\n".join([
            "import os as _os, sys as _sys  # Derpish fork (make_fork.py)",
            "_dhome = [_d for _d in (%s, _os.environ.get(\"DERPISH_FORK_HOME\", \"\")) if _d and _os.path.isfile(_os.path.join(_d, \"dfork.py\"))]" % here,
            "if _dhome or _os.environ.get(\"DERPISH_FORK_STRICT\"):",
            "    _sys.path.insert(0, _dhome[0] if _dhome else \"\")",
            "    import dfork as _dfork",
            "else:",
            "    class _dfork:",
            "        said = staticmethod(lambda program, scope: (lambda f: f))",
        ])
        at = sorted(((first[s["function"]].lineno, s) for s in items), key=lambda x: -x[0])
        for ln, s in at:
            lines.insert(ln - 1, '@_dfork.said("%s", "%s")' % (s["programs"][-1]["program"], s["scope"]))
        top = min(ln for ln, _ in at)
        lines.insert(top - 1, header)
        open(p, "w", encoding="utf-8").write("\n".join(lines))
        ast.parse("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["plan", "apply"])
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    today, _ = plan(a.root, use_preview=False)
    today_keys = {(s["file"], s["function"]) for s in today}
    said, refused = plan(a.root)
    for s in said:
        s["tier"] = "today" if (s["file"], s["function"]) in today_keys else "preview"
        fn = s
        src = open(os.path.join(a.root, s["file"]), encoding="utf-8").read()
        node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == s["function"])
        fn["lines"] = node.end_lineno - node.lineno + 1
    write_pack(said, refused, os.path.join(HERE, "out"))
    T = preview.register(derpish.Language(packs=(os.path.join(HERE, "pack"),)))
    print("today (core words only): %d functions; with preview words: %d" % (len(today), len(said)))
    print("functions said in Derpish: %d (%d programs, %d steps, %d Python lines); refused: %d" % (
        len(said), sum(len(s["programs"]) for s in said), sum(len(p["steps"]) for s in said for p in s["programs"]),
        sum(s["lines"] for s in said), len(refused)))
    print("loaded back: %d programs" % sum(1 for k in T.programs if k[1].startswith("code/fork")))
    for r, n in Counter(r["reason"].split(" (")[0] if not r["reason"].startswith(("the name", "a call to", "the method", "the literal"))
                        else " ".join(r["reason"].split()[:2]) for r in refused).most_common(20):
        print("  %5d  %s" % (n, r))
    if a.what == "apply":
        apply(a.root, said)
        print("applied to %d files" % len({s["file"] for s in said}))


if __name__ == "__main__":
    main()
