# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The Enterprise proof ledger: every claim the Enterprise page makes, as a row with its result, the reference it
had to match, the machine, the evidence and its ruling; and the pipeline stages it covers. This draws both tables into
pages/enterprise.md. Change the rows and rerun; `--check` fails if the page is stale or a row breaks a rule."""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PAGE = os.path.join(ROOT, "pages", "enterprise.md")
RULINGS = {"stands": "Stands", "softened": "Softened", "on hold": "On hold", "withdrawn": "Withdrawn",
           "not yet run": "Not yet run"}
GITHUB_EV_RE = re.compile(
    r"^https://github\.com/Free-William/Derpybase/(?:pull/[0-9]+|commit/[0-9a-f]{7,40}|blob/[^/\s]+/\S+)$"
)
JOB_EV_RE = re.compile(r"^job [A-Za-z0-9._:/-]+$")


def _cell(value):
    return str(value or "").replace("\r\n", " ").replace("\r", " ").replace("\n", " ").replace("|", r"\|")


def read(name, root=HERE):
    with open(os.path.join(root, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def problems(root=ROOT):
    out = []
    claims, stages = read("claims.csv"), read("stages.csv")
    with open(os.path.join(root, "pages", "rows", "things.csv"), newline="", encoding="utf-8") as f:
        things = {t["id"] for t in csv.DictReader(f)}
    ids = [c["id"] for c in claims]
    if len(set(ids)) != len(ids):
        out.append("a claim id repeats")
    for c in claims:
        if c["ruling"] not in RULINGS:
            out.append("%s: ruling %r isn't one of %s" % (c["id"], c["ruling"], ", ".join(RULINGS)))
        if c["ruling"] in ("stands", "softened") and not (c["reference"] and c["evidence"] and c["machine"]):
            out.append("%s %s without a reference, a machine and evidence" % (c["id"], c["ruling"]))
        if c["ruling"] != "stands" and not c["next"]:
            out.append("%s is %s but names no next step" % (c["id"], c["ruling"]))
        if c["ruling"] != "stands" and not (c.get("why") or "").strip():
            out.append("%s is %s but gives no why" % (c["id"], c["ruling"]))
        ev = c["evidence"]
        if ev:
            if ev.startswith("https://"):
                if not GITHUB_EV_RE.fullmatch(ev):
                    out.append("%s: evidence URL is not a recognized Derpybase PR/commit/blob link: %s" % (c["id"], ev))
            elif ev.startswith("job "):
                if not JOB_EV_RE.fullmatch(ev):
                    out.append("%s: evidence job ref is malformed: %s" % (c["id"], ev))
            else:
                target = os.path.normpath(os.path.join(root, ev))
                root_real = os.path.normpath(root)
                try:
                    inside = not os.path.isabs(ev) and os.path.commonpath([root_real, target]) == root_real
                except ValueError:
                    inside = False
                if not inside or not os.path.isfile(target):
                    out.append("%s: evidence path not found: %s" % (c["id"], ev))
    for s in stages:
        for p in s["parts"].split():
            if p not in things:
                out.append("stage %s names part %s, which pages/rows/things.csv doesn't have" % (s["stage"], p))
        for ref in re.findall(r"\bE\d+\b", " ".join(s.values())):
            if ref not in ids:
                out.append("stage %s cites %s, which claims.csv doesn't have" % (s["stage"], ref))
    return out


def _link(ev):
    if ev.startswith("https://github.com/"):
        if "/pull/" in ev:
            return "[PR %s](%s)" % (ev.rsplit("/", 1)[1], ev)
        if "/commit/" in ev:
            return "[commit %s](%s)" % (ev.rsplit("/", 1)[1][:7], ev)
        return "[%s](%s)" % (ev.rsplit("/", 1)[1] or ev, ev)
    if ev.startswith("https://"):
        return "[%s](%s)" % (ev, ev)
    if ev.startswith("job "):
        return ev
    return "[%s](../%s)" % (os.path.basename(ev), ev)


def ledger_table():
    lines = ["| | Claim | Result | Checked against | Ruling | Evidence |", "|---|---|---|---|---|---|"]
    for c in read("claims.csv"):
        ruling = "**%s**" % RULINGS[c["ruling"]] + ("" if c["ruling"] == "stands" else ": " + _cell(c["why"]))
        lines.append("| %s | %s | %s | %s (%s) | %s | %s |" % (
            _cell(c["id"]), _cell(c["claim"]), _cell(c["result"]), _cell(c["reference"]),
            _cell(c["machine"]), ruling, _cell(_link(c["evidence"]))))
    return "\n".join(lines)


def stages_table():
    with open(os.path.join(ROOT, "pages", "rows", "things.csv"), newline="", encoding="utf-8") as f:
        things = {t["id"]: t for t in csv.DictReader(f)}
    lines = ["| Stage | What happens | Parts | Try a what-if | Fail safely | Tested against reality |",
             "|---|---|---|---|---|---|"]
    for s in sorted(read("stages.csv"), key=lambda s: int(s["order"])):
        parts = ", ".join("[%s](../%s)" % (things[p]["title"], things[p]["path"]) for p in s["parts"].split())
        lines.append("| **%s** | %s | %s | %s | %s | %s |" % (
            _cell(s["stage"]), _cell(s["what_happens"]), _cell(parts), _cell(s["what_if"]),
            _cell(s["safe_fail"]), _cell(s["reality_check"])))
    return "\n".join(lines)


def render(text):
    note = "<!-- Drawn from modules/enterprise/rows by modules/enterprise/build.py. Change the rows and rerun. -->\n"
    for name, body in (("stages", stages_table()), ("ledger", ledger_table())):
        pat = re.compile(r"(<!-- %s:start -->\n)(.*?)(<!-- %s:end -->)" % (name, name), re.S)
        if not pat.search(text):
            raise ValueError("pages/enterprise.md has no %s block" % name)
        text = pat.sub(lambda m: m.group(1) + note + body + "\n" + m.group(3), text, count=1)
    return text


def main(argv):
    bad = problems()
    for b in bad:
        print("ROW:", b)
    if bad:
        return 1
    with open(PAGE, encoding="utf-8") as f:
        old = f.read()
    new = render(old)
    if "--check" in argv:
        if new != old:
            print("pages/enterprise.md is stale: run python modules/enterprise/build.py")
            return 1
        return 0
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
