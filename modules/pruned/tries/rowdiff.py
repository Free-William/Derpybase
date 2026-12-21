"""rowdiff: compare two versions of a CSV by meaning, not by line.

A try from the pruned-fork hunt (row G3 in ../rows/prunings.csv). Unix diff (1974)
compares lines, because memory was tiny and every file was text. Our truth is rows, so a
line diff shows a re-sorted CSV as hundreds of changes and hides which field changed.
This compares rows by key and fields by name.

  python rowdiff.py OLD.csv NEW.csv [--key COL[,COL]] [--md]
  python rowdiff.py --git REV[..REV2] PATH.csv [--key COL] [--md]   (REV2 defaults to the work tree)
  python rowdiff.py --textconv PATH.csv     one "key . field = value" line per field, sorted by key

Level two: let git's own diff, log -p and GitHub-style review read rows by meaning (opt-in, local only):
  git config diff.rows.textconv "python modules/pruned/tries/rowdiff.py --textconv"
  echo "*.csv diff=rows" >> .git/info/attributes

Key: the columns named by --key; otherwise the first column when its values are unique in
both versions; otherwise the whole row (so only adds and removes are reported).
Stdlib only. Exit code 0 when equal by meaning, 1 when they differ, 2 on a usage error.
"""
import csv
import io
import subprocess
import sys


def read_text(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    cols = list(csv.reader(io.StringIO(text)))[0] if text.strip() else []
    return cols, rows


def git_show(rev, path):
    if rev == "":
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read()
    top = subprocess.run(["git", "rev-parse", "--show-prefix"], capture_output=True, text=True, check=True).stdout.strip()
    out = subprocess.run(["git", "show", f"{rev}:{top}{path}"], capture_output=True, text=True)
    if out.returncode != 0:
        return ""  # the file didn't exist at that revision
    return out.stdout


def pick_key(cols_a, rows_a, cols_b, rows_b, asked):
    if asked:
        key = [k.strip() for k in asked.split(",") if k.strip()]
        missing = [k for k in key if k not in cols_a and k not in cols_b]
        if missing:
            raise SystemExit(f"rowdiff: no column {', '.join(missing)}")
        return key
    common = [c for c in cols_a if c in cols_b] or cols_a or cols_b
    if common:
        first = common[0]
        if all(len({r.get(first) for r in rows}) == len(rows) for rows in (rows_a, rows_b)):
            return [first]
    return None


def diff(cols_a, rows_a, cols_b, rows_b, key):
    """Return a dict: columns added/removed, rows added/removed, fields changed, reorder flag."""
    res = {"key": key, "cols_added": [c for c in cols_b if c not in cols_a],
           "cols_removed": [c for c in cols_a if c not in cols_b],
           "added": [], "removed": [], "changed": [], "reordered": False}
    if key is None:
        whole = lambda r: tuple(sorted(r.items()))
        ca, cb = {}, {}
        for r in rows_a:
            ca[whole(r)] = ca.get(whole(r), 0) + 1
        for r in rows_b:
            cb[whole(r)] = cb.get(whole(r), 0) + 1
        for k, n in cb.items():
            res["added"] += [dict(k)] * max(0, n - ca.get(k, 0))
        for k, n in ca.items():
            res["removed"] += [dict(k)] * max(0, n - cb.get(k, 0))
        same_a = [whole(r) for r in rows_a if whole(r) in cb]
        same_b = [whole(r) for r in rows_b if whole(r) in ca]
        res["reordered"] = same_a != same_b
        return res
    kf = lambda r: tuple(r.get(k, "") for k in key)
    a = {kf(r): r for r in rows_a}
    b = {kf(r): r for r in rows_b}
    res["added"] = [b[k] for k in b if k not in a]
    res["removed"] = [a[k] for k in a if k not in b]
    shared = [c for c in cols_a if c in cols_b]
    for k in b:
        if k in a:
            for c in shared:
                if a[k].get(c) != b[k].get(c):
                    res["changed"].append((k, c, a[k].get(c), b[k].get(c)))
    order_a = [k for k in a if k in b]
    order_b = [k for k in b if k in a]
    res["reordered"] = order_a != order_b
    return res


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("short()", "code/fork/modules/pruned/tries/rowdiff")
def short(v, n=80):
    v = (v or "").replace("\n", " ")
    return v if len(v) <= n else v[: n - 1] + "…"


def around(old, new, n=80):
    """Show long values from just before where they first differ."""
    old, new = old or "", new or ""
    if len(old) <= n and len(new) <= n:
        return old, new
    i = 0
    while i < min(len(old), len(new)) and old[i] == new[i]:
        i += 1
    start = max(0, i - 20)
    cut = lambda v: ("…" if start else "") + short(v[start:], n)
    return cut(old), cut(new)


def render(res, md=False):
    key = res["key"]
    kname = ",".join(key) if key else "(whole row)"
    out = []
    b = "- " if md else "  "
    ident = lambda r: ",".join(r.get(k, "") for k in key) if key else short(", ".join(f"{k}={v}" for k, v in r.items()), 60)
    total = len(res["added"]) + len(res["removed"]) + len(res["changed"]) + len(res["cols_added"]) + len(res["cols_removed"])
    out.append(("**" if md else "") + f"{len(res['added'])} added, {len(res['removed'])} removed, "
               f"{len(res['changed'])} field{'' if len(res['changed']) == 1 else 's'} changed" + (", rows re-ordered" if res["reordered"] else "")
               + f" (key: {kname})" + ("**" if md else ""))
    for c in res["cols_added"]:
        out.append(f"{b}column added: {c}")
    for c in res["cols_removed"]:
        out.append(f"{b}column removed: {c}")
    for r in res["added"]:
        out.append(f"{b}+ {ident(r)}")
    for r in res["removed"]:
        out.append(f"{b}- {ident(r)}")
    for k, c, old, new in res["changed"]:
        o, nw = around(old, new)
        out.append(f"{b}~ {','.join(k)} . {c}: {o!r} -> {nw!r}")
    if total == 0 and res["reordered"]:
        out.append(f"{b}same rows, same values; only the order moved (a line diff would show every moved line)")
    return "\n".join(out)


def textconv(text):
    cols, rows = read_text(text)
    key = pick_key(cols, rows, cols, rows, None)
    kf = (lambda r: ",".join(r.get(k, "") for k in key)) if key else (lambda r: "")
    out = []
    for r in sorted(rows, key=lambda r: (kf(r), tuple(r.get(c, "") for c in cols))):
        k = kf(r) or "row"
        out += [f"{k} . {c} = {(r.get(c) or '').replace(chr(10), ' ')}" for c in sorted(cols) if c not in (key or [])]
    return "\n".join(out) + ("\n" if out else "")


def main(argv):
    if argv[:1] == ["--textconv"] and len(argv) == 2:
        with open(argv[1], encoding="utf-8", newline="") as fh:
            sys.stdout.write(textconv(fh.read()))
        return 0
    md = "--md" in argv
    argv = [a for a in argv if a != "--md"]
    key = None
    if "--key" in argv:
        i = argv.index("--key")
        key = argv[i + 1]
        del argv[i:i + 2]
    if argv[:1] == ["--git"] and len(argv) == 3:
        revs, path = argv[1], argv[2]
        r1, _, r2 = revs.partition("..")
        ta, tb = git_show(r1, path), git_show(r2, path)
    elif len(argv) == 2:
        with open(argv[0], encoding="utf-8", newline="") as fh:
            ta = fh.read()
        with open(argv[1], encoding="utf-8", newline="") as fh:
            tb = fh.read()
    else:
        print(__doc__)
        return 2
    ca, ra = read_text(ta)
    cb, rb = read_text(tb)
    res = diff(ca, ra, cb, rb, pick_key(ca, ra, cb, rb, key))
    print(render(res, md))
    same = not (res["added"] or res["removed"] or res["changed"] or res["cols_added"] or res["cols_removed"])
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
