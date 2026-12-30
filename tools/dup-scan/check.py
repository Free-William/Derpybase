#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Copies, checked: is anyone hand-copying code that one shared, data-driven piece should hold?

DERPYBase aims to be as close to a pure data-driven application as it can: rows, plus one shared runner per job.
When separate tasks each write their own near-identical runner, page filler or helper, this check sees it. Three checks,
driven by the rows beside this file:

  P  patterns.csv   known scaffolding that already has (or should have) one shared home: a file that matches `match`
                    and not `unless` is counted, per pattern and file
  I  identical      byte-identical source files at two or more paths
  F  functions      functions with the same body (whitespace and comments aside, 6 lines or more) in two or more files

skip.csv names folders left out (the kernel, sealed experiment builds) with their reasons. generated.csv names built
pages committed beside the template they are built from: a copy between those two is the build working, not a copy.
Folders named out, dist, downloads and vendor are built output too.

Known copies live in baseline.csv, so the check is a ratchet, like tools/core-line: a new copy, or more of one, fails;
one that went away is reported so its row can go. Every cleanup lowers the baseline and nothing raises it quietly.

  python tools/dup-scan/check.py                   report; exit 1 on a copy that isn't in the baseline
  python tools/dup-scan/check.py --json            the findings as JSON
  python tools/dup-scan/check.py --write-baseline  rewrite baseline.csv from the tree (keeps each row's reason)
  python tools/dup-scan/check.py --root DIR        check another tree (the tests use this)
Standard library only.
"""
import argparse
import ast
import csv
import fnmatch
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = (".py", ".js", ".mjs", ".html", ".css")
BUILT_DIRS = {"out", "dist", "downloads", "vendor", "__pycache__", ".git"}
MIN_LINES = 6
MIN_BYTES = 200
BASE_FIELDS = ("check", "key", "count", "reason")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rows(root, name):
    p = os.path.join(root, "tools", "dup-scan", name)
    return read_csv(p) if os.path.exists(p) else []


def tracked(root):
    """Paths the repository holds: git's list when there is one (including unignored additions), else a walk."""
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "--cached", "--others", "--exclude-standard", "-z"], capture_output=True, check=True).stdout
        if out:
            return sorted(p for p in out.decode("utf-8", "replace").split("\0") if p and os.path.isfile(os.path.join(root, p)))
    except (OSError, subprocess.CalledProcessError):
        pass
    paths = []
    for d, ds, fs in os.walk(root):
        ds[:] = sorted(x for x in ds if x != ".git")
        paths += [os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for f in fs]
    return sorted(paths)


def skipped(path, skips):
    return any(path == s or path.startswith(s if s.endswith("/") else s + "/") for s in skips)


def built(path):
    return any(part in BUILT_DIRS or part == "node_modules" for part in path.split("/")[:-1])


def read(root, path):
    try:
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


# ---- P: known patterns ------------------------------------------------------------------------------------------

def applies(pattern, path):
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(name, g) for g in pattern["applies_to"].split("|"))


TESTISH = re.compile(r"(^|/)(test_[^/]*|[^/]*[._]test\.[a-z]+|mutat(?:e|ions?)(?:[._-][^/]*)?|e2e\.js)$")


def check_patterns(root, paths, patterns, skips, outputs=()):
    found = {}
    vendored = set()
    for p in paths:
        if skipped(p, skips):
            continue
        parts = p.split("/")
        if "node_modules" in parts[:-1]:
            vendored.add("/".join(parts[:parts.index("node_modules") + 1]))
            continue
        if built(p) or not p.endswith(SOURCE) or p in outputs:
            continue
        text = None
        for pat in patterns:
            if pat["id"] == "vendored-deps" or not applies(pat, p):
                continue
            if pat.get("tests", "yes") == "no" and TESTISH.search(p):
                continue
            if any(p == a or p.startswith(a.rstrip("/") + "/") for a in (pat.get("allowed_in") or "").split("|") if a):
                continue
            text = read(root, p) if text is None else text
            n = len(re.findall(pat["match"], text))
            guard = text
            if n and pat["unless"] and p.endswith(".py"):
                try:
                    guard = tokenize.untokenize(t for t in tokenize.generate_tokens(io.StringIO(text).readline)
                                                if t.type != tokenize.COMMENT and
                                                (t.type != tokenize.STRING or pat["id"] == "mutation-runner-py"))
                except (tokenize.TokenError, IndentationError):
                    guard = ""
            elif n and pat["unless"] and p.endswith((".js", ".html")):
                guard = JS_LITERAL.sub(lambda m: " " if m.group("comment") else m.group(), js_source(p, text))
            if n and not (pat["unless"] and re.search(pat["unless"], guard)):
                found[("P", "%s::%s" % (pat["id"], p))] = n
    if any(pat["id"] == "vendored-deps" for pat in patterns):
        for v in vendored:
            found[("P", "vendored-deps::" + v)] = 1
    return found


# ---- I and F: copies ------------------------------------------------------------------------------------------------

def candidates(paths, skips, generated):
    outs = {g["output"] for g in generated}
    return [p for p in paths if p.endswith(SOURCE) and not skipped(p, skips) and not built(p) and p not in outs]


def check_identical(root, paths):
    by = {}
    for p in paths:
        try:
            with open(os.path.join(root, p), "rb") as f:
                data = f.read().replace(b"\r\n", b"\n")
        except OSError:
            continue
        if len(data) >= MIN_BYTES:
            by.setdefault(hashlib.sha256(data).hexdigest(), []).append(p)
    found, groups = {}, []
    for ps in by.values():
        if len(ps) > 1:
            groups.append(sorted(ps))
            for p in ps:
                found[("I", p)] = len(ps)
    return found, groups


def _strip_py(src):
    """Python source with comments and blank lines gone, so a reworded comment doesn't hide a copy."""
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):
                out.append(tok.string)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return re.sub(r"\s+", "", src)
    return " ".join(out)


def py_functions(src):
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    found = []
    # AST columns are UTF-8 byte offsets. Split once per source, not per statement.
    lines = src.encode("utf-8").splitlines(keepends=True)

    def segment(node):
        start, stop = node.lineno - 1, node.end_lineno - 1
        if start == stop:
            raw = lines[start][node.col_offset:node.end_col_offset]
        else:
            raw = lines[start][node.col_offset:] + b"".join(lines[start + 1:stop]) + lines[stop][:node.end_col_offset]
        return raw.decode("utf-8")

    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.end_lineno - n.lineno + 1 >= MIN_LINES:
            body = n.body[1:] if (n.body and isinstance(n.body[0], ast.Expr)
                                  and isinstance(getattr(n.body[0], "value", None), ast.Constant)
                                  and isinstance(n.body[0].value.value, str) and len(n.body) > 1) else n.body
            seg = "\n".join(segment(b) for b in body)
            found.append((n.name, _strip_py(seg)))
    return found


JS_FN = re.compile(r"(?:function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)|(?:const|let|var)\s+([\w$]+)\s*=\s*(?:\([^)]*\)|[\w$]+)\s*=>)\s*\{")
# A slash can start a regexp after an expression introducer, but not after an operand.
JS_LITERAL = re.compile(r"""
    (?P<comment>/\*.*?\*/|//[^\n]*|<!--[^\n]*)
    |"(?:\\.|[^"\\\r\n])*"|'(?:\\.|[^'\\\r\n])*'|`(?:\\.|[^`\\])*`
    |(?:^|(?<=[=(:,!&|?;{\[])|(?<=\breturn)|(?<==>))\s*
        /(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\r\n])+/[a-z]*
    """, re.S | re.X | re.M)
JS_COMMENT = re.compile(r"/\*.*?\*/|(?<![:\\\"'])//[^\n]*", re.S)


def js_source(path, text):
    if path.endswith(".html"):
        return "\n".join(re.findall(r"<script(?![^>]*type=\"application/json\")[^>]*>(.*?)</script>", text, re.S))
    return text


def js_functions(src):
    found = []
    mask = JS_LITERAL.sub(lambda m: " " * len(m.group()), src)
    for m in JS_FN.finditer(mask):
        i, depth = m.end(), 1
        while i < len(src) and depth:
            depth += (mask[i] == "{") - (mask[i] == "}")
            i += 1
        body = src[m.end():i - 1]
        if body.count("\n") + 1 >= MIN_LINES:
            found.append((m.group(1) or m.group(2), re.sub(r"\s+", "", JS_COMMENT.sub("", body))))
    return found


def check_functions(root, paths):
    by = {}
    for p in paths:
        if p.endswith(".css"):
            continue
        text = read(root, p)
        fns = py_functions(text) if p.endswith(".py") else js_functions(js_source(p, text))
        for name, body in fns:
            if len(body) >= 80:
                by.setdefault(hashlib.sha256(body.encode()).hexdigest(), []).append((p, name))
    found, groups = {}, []
    for members in by.values():
        files = {p for p, _ in members}
        if len(files) > 1:
            groups.append(sorted(members))
            for p, name in members:
                k = ("F", "%s::%s" % (p, name))
                found[k] = found.get(k, 0) + 1
    return found, groups


# ---- the ratchet ---------------------------------------------------------------------------------------------------

def scan(root):
    paths = tracked(root)
    skips = [r["path"] for r in rows(root, "skip.csv")]
    files = set(paths)
    generated = [g for g in rows(root, "generated.csv")
                 if g["built_from"] in files and g["builder"] in files]
    found = check_patterns(root, paths, rows(root, "patterns.csv"), skips, {g["output"] for g in generated})
    cands = candidates(paths, skips, generated)
    ident, igroups = check_identical(root, cands)
    funcs, fgroups = check_functions(root, cands)
    found.update(ident)
    found.update(funcs)
    return found, {"identical": igroups, "functions": fgroups}


def load_baseline(root):
    records = rows(root, "baseline.csv")
    base = {(r["check"], r["key"]): (int(r["count"]), r["reason"]) for r in records}
    if len(base) != len(records):
        raise ValueError("duplicate baseline key")
    if any(n < 0 for n, _ in base.values()):
        raise ValueError("negative baseline count")
    return base


def compare(found, base):
    new = sorted((k, n, base.get(k, (0, ""))[0]) for k, n in found.items() if n > base.get(k, (0, ""))[0])
    gone = sorted((k, base[k][0], found.get(k, 0)) for k in base if found.get(k, 0) < base[k][0])
    return new, gone


def write_baseline(root, found, base, reasons=None):
    reasons = reasons or {}
    pats = {r["id"]: r["why"] for r in rows(root, "patterns.csv")}
    default = {"I": "Byte-identical copy at another path", "F": "Same function body in another file"}
    with open(os.path.join(root, "tools", "dup-scan", "baseline.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(BASE_FIELDS)
        for (c, k), n in sorted(found.items()):
            why = (base.get((c, k)) or (0, ""))[1] or reasons.get((c, k)) or (
                pats.get(k.split("::", 1)[0], "") if c == "P" else default[c])
            w.writerow((c, k, n, why))


LABEL = {"P": "pattern", "I": "identical file", "F": "same function"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write-baseline", action="store_true")
    a = ap.parse_args(argv)
    found, groups = scan(a.root)
    base = load_baseline(a.root)
    if a.write_baseline:
        write_baseline(a.root, found, base)
        print("baseline.csv: %d known copies" % len(found))
        return 0
    new, gone = compare(found, base)
    if a.json:
        print(json.dumps({"new": [[c, k, n, was] for (c, k), n, was in new],
                          "gone": [[c, k, was, n] for (c, k), was, n in gone], "groups": groups}, indent=1))
    else:
        homes = {r["id"]: r["shared_home"] for r in rows(a.root, "patterns.csv")}
        for (c, k), n, was in new:
            hint = homes.get(k.split("::", 1)[0], "") if c == "P" else "move it to one shared file, or list the pair in generated.csv if one is built from the other"
            print("NEW   %-15s %s (%d, baseline %d)\n      -> %s" % (LABEL[c], k, n, was, hint))
        for (c, k), was, n in gone:
            print("FIXED %-15s %s (%d -> %d): lower its row in baseline.csv" % (LABEL[c], k, was, n))
        print("%d known copies; %d new, %d fewer than the baseline" % (len(found), len(new), len(gone)))
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
