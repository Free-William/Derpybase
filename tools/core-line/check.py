#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The core line, checked: does any code cross it the wrong way?

The rule (spec candidate CM-1 to CM-9, spec/candidate-core-and-modules.md):
  core     needs only the rows, the spec, the Python standard library and a browser
  adapter  a module that needs an outside tool, account, service or heavy runtime
  pack     rows, rules and pages on top of the core; installable, needs nothing outside
  workshop the team's own tools (recorders, validators, benches); never installed

Every file is placed by tools/core-line/parts.csv (longest path prefix wins). Every module
carries modules/<id>/module.csv. The checker reads Python imports (including sys.path inserts
by name) and the scripts and styles an HTML page loads, then applies:

  R1  core never depends on a module or a pack (by import, by a page it loads, or by a module
      path it names in code: a script it runs, a file it reads, a page it serves)
  R2  a module depends on another part only if its manifest declares it
  R3  shipped code (not a test) never depends on workshop tools
  R4  a part sits in a folder of its own side (no adapter code under kernel/, no core under modules/)
  R5  every manifest is complete and true: kind, needs, depends, python options, panel files, no cycles
  R6  a pack depends on no adapter (or it isn't a pack)

Known findings live in baseline.csv with their reason, so the check is a ratchet: a new
crossing fails, and a fixed one is reported so its baseline row can go.

  python tools/core-line/check.py            report; exit 1 on a finding not in the baseline
  python tools/core-line/check.py --json     the parts, edges and findings, for map.html
  python tools/core-line/check.py --root DIR check another tree (the tests use this)
Standard library only.
"""
import ast
import csv
import io
import tokenize
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIDES = ("core", "adapter", "pack", "workshop", "content")
CORE_FOLDERS = ("kernel/", "semantic-layer/ux/", "installer/")
MODULE_FOLDER = "modules/"
REQUIRED = ("id", "version", "kind", "title", "for", "needs", "depends", "core_contract", "licence",
            "tests", "status_design", "status_source", "status_run")
CODE = (".py", ".js", ".html")
TESTISH = re.compile(r"(^|/)(test_[^/]*|[^/]*_test\.[a-z]+|mutat[^/]*|check_page\.js|shots\.js)$")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_parts(root):
    rows = read_csv(os.path.join(root, "tools", "core-line", "parts.csv"))
    for r in rows:
        side = r["side"]
        if side == "module":
            r["side"] = "adapter"
        if r["side"] not in SIDES:
            raise SystemExit("parts.csv: unknown side %r for %s" % (side, r["path"]))
    return sorted(rows, key=lambda r: -len(r["path"]))


def place(parts, rel):
    for r in parts:
        p = r["path"]
        if rel == p or (p.endswith("/") and rel.startswith(p)):
            return r
    return None


def load_manifests(root):
    out = {}
    mdir = os.path.join(root, "modules")
    if not os.path.isdir(mdir):
        return out
    for name in sorted(os.listdir(mdir)):
        path = os.path.join(mdir, name, "module.csv")
        if os.path.isfile(path):
            kv = {}
            for r in read_csv(path):
                kv.setdefault(r["key"], []).append(r["value"] or "")
            out[name] = {k: (v[0] if len(v) == 1 else v) for k, v in kv.items()}
            out[name]["_folder"] = name
    return out


def code_files(root):
    skip = {".git", "node_modules", "vendor", "__pycache__", "out", "dist"}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in skip)
        for f in sorted(files):
            if f.endswith(CODE):
                yield os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")


def py_imports(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module.split(".")[0])
    return names


def py_path_dirs(src, rel):
    """Folders a script adds to sys.path, from the string literals it joins (HERE, '..', 'modules', 'x')."""
    base = os.path.dirname(rel)
    dirs = set()
    for m in re.finditer(r"sys\.path\.(?:insert\(\s*-?\d+\s*,|append\()\s*([^\n]*)\)", src):
        lits = re.findall(r"""["']([^"']+)["']""", m.group(1))
        if not lits:
            continue
        start = "" if re.search(r"\b(ROOT|REPO)\b", m.group(1)) else base
        dirs.add(os.path.normpath(os.path.join(start, *lits)).replace(os.sep, "/"))
    return dirs


PATH_LIT = re.compile(r"""["']modules["']\s*[,/]\s*["']([\w-]+)["']|["'](?:\.\./)*modules/([\w-]+)""")
JS_PATH = re.compile(r"""["'`](?:\.\./)+modules/([\w-]+)|["'`]/?modules/([\w-]+)/""")


def py_module_paths(src):
    """Module folders a script names in code (paths it runs, reads or serves), docstrings and comments left out."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    lines = src.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                    and isinstance(first.value.value, str):
                for i in range(first.lineno - 1, first.end_lineno):
                    lines[i] = ""
    text = "\n".join(lines)
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type != tokenize.COMMENT]
        text = tokenize.untokenize(toks)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return {"modules/%s/" % (m.group(1) or m.group(2)) for m in PATH_LIT.finditer(text)}


def html_refs(src, rel):
    base = os.path.dirname(rel)
    out = set()
    for m in re.finditer(r"""<(?:script|link)[^>]+(?:src|href)=["']([^"'#?]+\.(?:js|css))(?:[?#][^"']*)?["']""", src):
        u = m.group(1)
        if "://" in u or u.startswith("//") or u.startswith("data:"):
            continue
        out.add(os.path.normpath(os.path.join(base, u)).replace(os.sep, "/"))
    return out


def edges(root, files):
    by_name = {}
    for f in files:
        if f.endswith(".py"):
            by_name.setdefault(os.path.basename(f)[:-3], []).append(f)
    out = []
    for f in files:
        try:
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                src = fh.read()
        except OSError:
            continue
        if f.endswith(".py"):
            search = [os.path.dirname(f)] + sorted(py_path_dirs(src, f))
            for name in sorted(py_imports(src)):
                hits = by_name.get(name, [])
                target = next((h for d in search for h in hits if os.path.dirname(h) == d), None)
                if target is None and len(hits) == 1 and os.path.dirname(hits[0]) in search:
                    target = hits[0]
                if target and target != f:
                    out.append((f, target, "import " + name))
            for t in sorted(py_module_paths(src)):
                if os.path.isdir(os.path.join(root, t)):
                    out.append((f, t, "names " + t))
        else:
            if f.endswith(".html"):
                for t in sorted(html_refs(src, f)):
                    if os.path.exists(os.path.join(root, t)):
                        out.append((f, t, "loads " + os.path.basename(t)))
            code = re.sub(r"(?m)^\s*//.*$", "", src)
            for m in JS_PATH.finditer(code):
                t = "modules/%s/" % (m.group(1) or m.group(2))
                if os.path.isdir(os.path.join(root, t)):
                    out.append((f, t, "names " + t))
    return out


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("split()", "code/fork/tools/core-line/check")
def split(v):
    if isinstance(v, list):
        v = " ".join(v)
    return [x for x in (v or "").replace(",", " ").split() if x]


def check_manifests(root, manifests, parts):
    found = []
    opts = set()
    pk = os.path.join(root, "installer", "packages.csv")
    if os.path.isfile(pk):
        opts = {r["option"] for r in read_csv(pk)}
    part_names = {r["part"] for r in parts}
    for mid, m in manifests.items():
        where = "modules/%s/module.csv" % mid
        for k in REQUIRED:
            if k not in m:
                found.append(("R5", where, k, "missing key %r" % k))
        if m.get("id") not in (None, mid):
            found.append(("R5", where, "id", "id %r doesn't match its folder %r" % (m.get("id"), mid)))
        kind = m.get("kind")
        if kind not in ("pack", "adapter"):
            found.append(("R5", where, "kind", "kind must be pack or adapter, not %r" % kind))
        if kind == "adapter" and not split(m.get("needs")):
            found.append(("R5", where, "needs", "an adapter names the outside thing it needs"))
        if kind == "pack" and split(m.get("needs")):
            found.append(("R5", where, "needs", "a pack needs nothing outside; this one is an adapter"))
        for o in split(m.get("python")):
            if o not in opts:
                found.append(("R5", where, "python", "python option %r isn't in installer/packages.csv" % o))
        for d in split(m.get("depends")):
            if d not in manifests and d not in part_names:
                found.append(("R5", where, "depends", "depends on %r, which is neither a module nor a part" % d))
            elif kind == "pack" and manifests.get(d, {}).get("kind") == "adapter":
                found.append(("R6", where, d, "a pack depending on adapter %r is an adapter" % d))
        panels = m.get("panel", [])
        for p in (panels if isinstance(panels, list) else [panels]):
            if p and not os.path.exists(os.path.join(root, "modules", mid, p.split("|")[0])):
                found.append(("R5", where, "panel", "panel file %r doesn't exist" % p.split("|")[0]))
    # cycles in declared depends
    graph = {mid: [d for d in split(m.get("depends")) if d in manifests] for mid, m in manifests.items()}
    state = {}

    def visit(n, stack):
        state[n] = 1
        for d in graph[n]:
            if state.get(d) == 1:
                found.append(("R5", "modules/%s/module.csv" % n, d, "dependency cycle: %s" % " -> ".join(stack + [d])))
            elif not state.get(d):
                visit(d, stack + [d])
        state[n] = 2

    for n in sorted(graph):
        if not state.get(n):
            visit(n, [n])
    return found


def run(root):
    parts = load_parts(root)
    manifests = load_manifests(root)
    files = list(code_files(root))
    placed = {}
    findings = []
    for f in files:
        r = place(parts, f)
        if r is None:
            findings.append(("R0", f, "", "%s is not placed by parts.csv" % f))
            continue
        placed[f] = r
    # R4: a part sits in a folder of its own side
    seen = set()
    for f, r in placed.items():
        key = (r["part"], r["side"])
        in_core = f.startswith(CORE_FOLDERS)
        in_mod = f.startswith(MODULE_FOLDER)
        if r["side"] in ("adapter", "pack") and in_core and (key, "core") not in seen:
            seen.add((key, "core"))
            findings.append(("R4", r["part"], next(c for c in CORE_FOLDERS if f.startswith(c)).split("/")[0] + "/",
                             "%s part %r has files under a core folder (%s)" % (r["side"], r["part"], f)))
        if r["side"] == "core" and in_mod and (key, "mod") not in seen:
            seen.add((key, "mod"))
            findings.append(("R4", r["part"], "modules/",
                             "core part %r has files under modules/ (%s)" % (r["part"], f)))
    # R1-R3, R6 on edges, folded to part level
    by_part = {}
    for a, b, how in edges(root, files):
        pa, pb = placed.get(a), placed.get(b) or place(parts, b)
        if not pa or not pb or pa["part"] == pb["part"]:
            continue
        by_part.setdefault((pa["part"], pb["part"]), []).append((a, b, how))
    part_side = {r["part"]: r["side"] for r in parts}
    folder_of = {r["part"]: r["path"].split("/")[1] for r in parts
                 if r["path"].startswith(MODULE_FOLDER) and r["path"].count("/") >= 2}
    graph = []
    for (A, B), ev in sorted(by_part.items()):
        sa, sb = part_side[A], part_side[B]
        shipped = [e for e in ev if not TESTISH.search(e[0])]
        graph.append({"from": A, "to": B, "from_side": sa, "to_side": sb, "files": len(ev),
                      "example": "%s -> %s (%s)" % ev[0]})
        if sa == "content" or sb == "content":
            continue
        if sa == "core" and sb in ("adapter", "pack") and shipped:
            findings.append(("R1", A, B, "core reaches into %s %r: %s -> %s" % (sb, B, shipped[0][0], shipped[0][1])))
        if sa in ("adapter", "pack") and sb in ("adapter", "pack"):
            m = manifests.get(A) or manifests.get(folder_of.get(A, ""))
            declared = split(m.get("depends")) if m else []
            if B not in declared:
                findings.append(("R2", A, B, "%r uses %r without declaring it: %s -> %s"
                                 % (A, B, ev[0][0], ev[0][1])))
            if sa == "pack" and sb == "adapter":
                findings.append(("R6", A, B, "pack %r depends on adapter %r" % (A, B)))
        if sb == "workshop" and sa in ("core", "adapter", "pack") and shipped:
            findings.append(("R3", A, B, "shipped code uses workshop tool %r: %s -> %s" % (B, shipped[0][0], shipped[0][1])))
    findings += check_manifests(root, manifests, parts)
    return parts, manifests, graph, findings


def load_baseline(root):
    path = os.path.join(root, "tools", "core-line", "baseline.csv")
    return read_csv(path) if os.path.isfile(path) else []


def main(argv):
    root = os.path.normpath(os.path.join(HERE, "..", ".."))
    if "--root" in argv:
        root = argv[argv.index("--root") + 1]
    parts, manifests, graph, findings = run(root)
    base = load_baseline(root)
    known = {(b["rule"], b["from"], b["to"]) for b in base}
    new = [f for f in findings if (f[0], f[1], f[2]) not in known]
    live = {(f[0], f[1], f[2]) for f in findings}
    gone = [b for b in base if (b["rule"], b["from"], b["to"]) not in live]
    if "--json" in argv:
        sides = {}
        for r in parts:
            sides.setdefault(r["part"], {"part": r["part"], "side": r["side"], "needs": r["needs"], "paths": []})
            sides[r["part"]]["paths"].append(r["path"])
        print(json.dumps({"parts": list(sides.values()), "manifests": manifests, "edges": graph,
                          "findings": [dict(zip(("rule", "from", "to", "why"), f)) for f in findings],
                          "baseline": base}, indent=1, sort_keys=True))
        return 0
    print("core line: %d parts, %d module manifests, %d cross-part links" % (
        len({r["part"] for r in parts}), len(manifests), len(graph)))
    for f in findings:
        tag = "known" if (f[0], f[1], f[2]) in known else "NEW"
        print("  %-5s %s  %s" % (tag, f[0], f[3]))
    for b in gone:
        print("  FIXED %s %s -> %s: remove this row from baseline.csv" % (b["rule"], b["from"], b["to"]))
    if new:
        print("FAIL: %d finding(s) not in the baseline" % len(new))
        return 1
    print("ok: every finding is a known one (%d), none new" % len(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
