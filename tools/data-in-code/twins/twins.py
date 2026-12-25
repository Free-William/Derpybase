"""Twin check: which code and process documents have a rows twin, and which stand alone.

Rule U6 (process log #60): data first, code last, never code alone. Code is the last resort, and when it exists the
same logic also lives as rows, held equal by a check. Complex process documents are fine as long as the same core
information also lives as rows that can reproduce their salient points without loss.

Every decision is a row in rows/: which documents count as process documents (doc_scopes.csv), which header text
shows a file is drawn from rows (markers.csv), and the hand-made twin claims (claims.csv: the unit, the symbol it
covers, the rows twin and the check that holds the two equal). A claim whose twin or check is missing fails.

    python tools/data-in-code/twins/twins.py            # out/units.csv + out/summary.csv + the summary
    python tools/data-in-code/twins/twins.py --check    # also fail on a broken claim (CI)
    python tools/data-in-code/twins/twins.py --alone LAYER   # the biggest code units with no twin in a layer
"""
import argparse, csv, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WALK = os.path.join(ROOT, "tools", "data-in-code", "walk", "out", "files.csv")
STATUSES = ("generated", "twin", "partial", "alone")


def rows(name):
    with open(os.path.join(HERE, "rows", name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def setting(name):
    return next(r["value"] for r in rows("settings.csv") if r["setting"] == name)


def head(path, n):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
            return "".join(f.readline() for _ in range(n))
    except OSError:
        return ""


def line_count(path):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
            return sum(1 for l in f if l.strip())
    except OSError:
        return 0


def code_units(walk_path=WALK):
    """Product code files from the architecture walk (tests are left out), with their lines and layer."""
    out = []
    with open(walk_path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["role"] != "code":
                continue
            lines = sum(int(v or 0) for k, v in r.items() if k.startswith("strict ") and k != "strict prose")
            out.append({"unit": r["file"], "kind": "code", "layer": r["layer"], "lines": lines})
    return out


def tracked(root=ROOT):
    try:
        return subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return []


def glob_re(pattern):
    """A path glob as rows write it: * stays inside one folder, **/ crosses any number of folders."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def doc_units(files, scopes):
    pats = [glob_re(s["pattern"]) for s in scopes]
    out = []
    for p in files:
        if p.endswith(".md") and any(pat.match(p) for pat in pats):
            out.append({"unit": p, "kind": "doc", "layer": p.split("/")[0] if "/" in p else "root", "lines": line_count(p)})
    return out


def classify(units, markers, claims, n_head):
    pats = [re.compile(m["marker"]) for m in markers if m["means"] == "generated"]
    blocks = [re.compile(m["marker"]) for m in markers if m["means"] == "block"]
    by_unit = {}
    for c in claims:
        by_unit.setdefault(c["unit"], []).append(c)
    for u in units:
        cs = by_unit.get(u["unit"], [])
        top = head(u["unit"], n_head)
        if any(p.search(top) for p in pats):
            u["status"], u["twin"] = "generated", "header says it is drawn from rows"
        elif any(c["whole"] == "yes" for c in cs):
            u["status"], u["twin"] = "twin", "; ".join(c["twin"] for c in cs)
        elif cs or any(p.search(top) for p in blocks):
            parts = ["%s -> %s" % (c["symbol"] or c["covers"], c["twin"]) for c in cs]
            if any(p.search(top) for p in blocks):
                parts.append("a block drawn from rows (header)")
            u["status"], u["twin"] = "partial", "; ".join(parts)
        else:
            u["status"], u["twin"] = "alone", ""
    return units


def broken_claims(claims, root=ROOT):
    bad = []
    for c in claims:
        for col in ("unit", "twin"):
            if not os.path.exists(os.path.join(root, c[col])):
                bad.append("%s: %s %s does not exist" % (c["unit"], col, c[col]))
        path, _, fn = c["check"].partition("::")
        full = os.path.join(root, path)
        if not os.path.exists(full):
            bad.append("%s: check %s does not exist" % (c["unit"], path))
        elif fn and not re.search(r"def\s+%s\b" % re.escape(fn), open(full, encoding="utf-8").read()):
            bad.append("%s: check %s has no %s" % (c["unit"], path, fn))
        if c["symbol"] and os.path.exists(os.path.join(root, c["unit"])):
            if c["symbol"] not in open(os.path.join(root, c["unit"]), encoding="utf-8").read():
                bad.append("%s: symbol %s is not in the file" % (c["unit"], c["symbol"]))
        if c["whole"] not in ("yes", "no"):
            bad.append("%s: whole must be yes or no" % c["unit"])
    return bad


def summarize(units):
    groups = {}
    for u in units:
        for key in ((u["kind"], "all"), (u["kind"], u["layer"])):
            g = groups.setdefault(key, {s: [0, 0] for s in STATUSES})
            g[u["status"]][0] += 1
            g[u["status"]][1] += u["lines"]
    out = []
    for (kind, layer), g in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] != "all", kv[0][1])):
        total = sum(v[1] for v in g.values()) or 1
        row = {"kind": kind, "layer": layer, "units": sum(v[0] for v in g.values()), "lines": sum(v[1] for v in g.values())}
        for s in STATUSES:
            row[s + " units"], row[s + " lines"] = g[s]
        row["alone share"] = "%.1f%%" % (100.0 * g["alone"][1] / total)
        out.append(row)
    return out


def write(path, data):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def build():
    claims = rows("claims.csv")
    units = code_units() + doc_units(tracked(), rows("doc_scopes.csv"))
    classify(units, rows("markers.csv"), claims, int(setting("header_lines")))
    units.sort(key=lambda u: (u["kind"], u["layer"], u["unit"]))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    write(os.path.join(HERE, "out", "units.csv"), [{k: u[k] for k in ("unit", "kind", "layer", "lines", "status", "twin")} for u in units])
    summary = summarize(units)
    write(os.path.join(HERE, "out", "summary.csv"), summary)
    return units, summary, broken_claims(claims)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--alone", metavar="LAYER")
    a = ap.parse_args(argv)
    units, summary, bad = build()
    for r in summary:
        if r["layer"] == "all":
            print("%-4s %5d units %7d lines: generated %d, twin %d, partial %d, alone %d units (%s of lines alone)" % (
                r["kind"], r["units"], r["lines"], r["generated units"], r["twin units"], r["partial units"], r["alone units"], r["alone share"]))
    if a.alone:
        top = sorted((u for u in units if u["status"] == "alone" and u["layer"] == a.alone), key=lambda u: -u["lines"])[:20]
        for u in top:
            print("  %6d  %s" % (u["lines"], u["unit"]))
    for b in bad:
        print("BROKEN CLAIM:", b)
    return 1 if (a.check and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
