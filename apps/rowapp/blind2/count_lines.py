"""Count code size for the round 2 builds the same way for every arm.
Non-blank lines. Tests, notes, probes, outputs, sample-data generators and data rows (rows.csv) are left out.
For a blend: app code = app/ (screens); rules = pack CSVs other than rows.csv; engine change = lines added or
removed against the template engine it started from."""
import os, sys, difflib, json
SRC = (".html", ".js", ".css", ".py")
def nb(p): return sum(1 for l in open(p, encoding="utf-8", errors="replace") if l.strip())
def skip(n): return n in ("test.js", "build.py") or n.startswith("make_sample") or n.startswith("test_")
def plain(d):
    t = 0
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x not in ("_probes", "out", "node_modules", "template")]
        t += sum(nb(os.path.join(r, f)) for f in fs if f.endswith(SRC) and not skip(f))
    return {"app": t}
def blend(d, tpl):
    app = sum(nb(os.path.join(d, "app", f)) for f in os.listdir(os.path.join(d, "app")) if f.endswith(SRC))
    rules = sum(nb(os.path.join(d, "pack", f)) for f in os.listdir(os.path.join(d, "pack")) if f.endswith(".csv") and f != "rows.csv")
    eng = 0
    for f in sorted(set(os.listdir(os.path.join(d, "engine"))) | set(os.listdir(os.path.join(tpl, "engine")))):
        if not f.endswith(SRC): continue
        a = [l for l in open(os.path.join(tpl, "engine", f)).read().splitlines() if l.strip()] if os.path.exists(os.path.join(tpl, "engine", f)) else []
        b = [l for l in open(os.path.join(d, "engine", f)).read().splitlines() if l.strip()] if os.path.exists(os.path.join(d, "engine", f)) else []
        eng += sum(1 for l in difflib.unified_diff(a, b, lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    return {"app": app, "rules_csv": rules, "engine_changed": eng}
if __name__ == "__main__":
    out = {}
    for name in sys.argv[2:]:
        d = os.path.join(sys.argv[1], name)
        out[name] = blend(os.path.join(d, "app"), os.path.join(d, "template", "finance-close")) if name.endswith("blend") else plain(d)
    print(json.dumps(out, indent=1))
