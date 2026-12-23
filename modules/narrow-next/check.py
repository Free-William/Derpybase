"""Row checks for narrow-next: every pick rule names a real signal and a real suite viz, every step names a known piece,
both UX takes are present and different. Run: python modules/narrow-next/check.py"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def suite_viz():
    with open(os.path.join(ROOT, "semantic-layer", "ux", "suite", "rows.js"), encoding="utf-8") as f:
        return set(re.findall(r'"viz:([a-z]+)"', f.read()))


def problems():
    out = []
    signals = {r["signal"] for r in rows("signals.csv")}
    pieces = {r["piece"] for r in rows("pieces.csv")}
    viz = suite_viz()
    seen = set()
    for r in rows("pick_rules.csv"):
        if r["rule"] in seen: out.append("pick rule %s twice" % r["rule"])
        seen.add(r["rule"])
        if r["when_signal"] not in signals: out.append("%s: unknown signal %s" % (r["rule"], r["when_signal"]))
        if r["viz"] not in viz: out.append("%s: %s is not a suite viz" % (r["rule"], r["viz"]))
        if "{" not in r["why_template"]: out.append("%s: why has no numbers in it" % r["rule"])
    for s in signals - {r["when_signal"] for r in rows("pick_rules.csv")}:
        out.append("signal %s picks nothing" % s)
    for r in rows("steps.csv"):
        for p in [x.strip() for x in r["existing_piece"].split(";")]:
            if p and p not in pieces: out.append("step %s: unknown piece %s" % (r["n"], p))
        if not r["known_bad"]: out.append("step %s has no known-bad input" % r["n"])
    for r in rows("mart_rules.csv"):
        if r["keeps_or_drops"] not in ("keep", "drop"): out.append("%s: keep or drop" % r["rule"])
    limits = {r["name"] for r in rows("limits.csv")}
    for rel, pat in (("modules/narrow-next/narrow_next.py", r'(?:LIMIT|lim)\["([a-z_]+)"\]'),
                     ("semantic-layer/ux/suite/narrow.js", r"LIM\('([a-z_]+)'")):
        path = os.path.join(ROOT, rel)
        if os.path.exists(path):
            for name in set(re.findall(pat, open(path, encoding="utf-8").read())) - limits:
                out.append("%s reads limit %s that rows/limits.csv lacks" % (rel, name))
    takes = rows("takes.csv")
    if len(takes) < 2: out.append("the paired UX rule needs two takes")
    elif len({t["where"] for t in takes}) < 2 or len({t["shape"] for t in takes}) < 2:
        out.append("the two takes must differ in shape and placement")
    return out


if __name__ == "__main__":
    p = problems()
    print("\n".join(p) if p else "narrow-next rows: ok")
    sys.exit(1 if p else 0)
