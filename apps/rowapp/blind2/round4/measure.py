"""Per-ticket change measures for the round 4 maintenance runs, from each build's git history.
For each commit whose message starts with T<n>: files touched and lines added+removed, split into
rules (pack CSVs other than rows.csv), data (rows.csv and other data files), code (html/js/py/css, not tests),
tests (test files), and engine (files under engine/). Usage: python3 measure.py /home/user/maint > out.json"""
import json, os, re, subprocess, sys
def kind(path):
    base = os.path.basename(path)
    if path.startswith("out/") or base in ("LOG.md", "NOTES.md", ".gitignore"): return None
    if ("test" in base.lower() or path.startswith("tests/") or "/tests/" in path) and base.endswith((".js", ".py", ".sh")): return "tests"
    if path.startswith("fixtures/"): return "tests"
    if "/engine/" in "/" + path: return "engine"
    if base.endswith(".csv"): return "data" if base == "rows.csv" or "sample" in base else "rules"
    if base.endswith(".json"): return "data"
    if base.endswith((".html", ".js", ".py", ".css")):
        return "data" if base.startswith(("make_sample", "seed", "make_pack")) else "code"
    return "other"
def measure(repo):
    log = subprocess.run(["git", "log", "--reverse", "--format=%H\t%s"], cwd=repo, capture_output=True, text=True).stdout.splitlines()
    out = {}
    for line in log:
        h, s = line.split("\t", 1)
        m = re.match(r"T(\d+)\b", s)
        if not m: continue
        t = "T" + m.group(1)
        num = subprocess.run(["git", "show", "--numstat", "--format=", h], cwd=repo, capture_output=True, text=True).stdout.splitlines()
        r = out.setdefault(t, {"files": 0, "rules": 0, "data": 0, "code": 0, "tests": 0, "engine": 0, "other": 0})
        for n in num:
            a, d, p = n.split("\t", 2)
            k = kind(p)
            if k is None: continue
            r["files"] += 1
            r[k] += (int(a) if a != "-" else 0) + (int(d) if d != "-" else 0)
    return out
if __name__ == "__main__":
    root = sys.argv[1]
    print(json.dumps({b: measure(os.path.join(root, b, "app")) for b in sorted(os.listdir(root)) if os.path.isdir(os.path.join(root, b, "app", ".git"))}, indent=1))
