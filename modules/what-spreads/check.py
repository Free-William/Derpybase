"""Validate the What Spreads rows: every technique has a reference, every guardrail a why, every job a done-when."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NEED = {
    "techniques.csv": ["id", "technique", "real reference to verify", "status"],
    "guardrails.csv": ["id", "rule", "why", "check"],
    "jobs.csv": ["job", "who", "what", "done when"],
    "scenario.csv": ["param", "meaning", "source or label"],
}


def problems():
    out = []
    for name, cols in NEED.items():
        with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            out.append("%s: no rows" % name)
        for i, r in enumerate(rows, 2):
            for c in cols:
                if not (r.get(c) or "").strip():
                    out.append("%s line %d: empty %s" % (name, i, c))
            if name == "guardrails.csv" and len((r.get("why") or "").split()) < 6:
                out.append("%s line %d: why under 6 words" % (name, i))
    with open(os.path.join(HERE, "rows", "scenario.csv"), newline="", encoding="utf-8") as f:
        params = {r["param"]: r for r in csv.DictReader(f)}
    if "recovery_flow" not in params:
        out.append("scenario.csv: recovery_flow missing (guardrail G01: every host has a road back)")
    return out


if __name__ == "__main__":
    p = problems()
    print("\n".join(p) if p else "what-spreads rows: ok")
    sys.exit(1 if p else 0)
