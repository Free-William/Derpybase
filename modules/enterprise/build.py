# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The Enterprise proof ledger: every claim the Enterprise page makes, as a row with its result, the reference it
had to match, the machine, the evidence and its ruling; the pipeline stages it covers; and what now tests each aim of
the retired healthcare flagship (succession.csv), with the flagship's planted-case counts read from its own rows. This
draws those tables into pages/enterprise.md. Change the rows and rerun; `--check` fails if the page is stale or a row breaks a rule."""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PAGE = os.path.join(ROOT, "pages", "enterprise.md")
PLANTED = os.path.join("data", "stage-a", "planted", "planted_cases.csv")
RULINGS = {"stands": "Stands", "softened": "Softened", "on hold": "On hold", "withdrawn": "Withdrawn",
           "not yet run": "Not yet run"}


def read(name, root=HERE):
    with open(os.path.join(root, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def planted_counts(root=ROOT):
    """The flagship's Stage A planted cases, counted from its rows: occurrences, case types, members."""
    with open(os.path.join(root, PLANTED), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    members = {r["member_key"] for r in rows if r["member_key"].startswith("P")}
    return len(rows), len({r["case"] for r in rows}), len(members)


def planted_phrase(root=ROOT):
    return "%d planted occurrences of %d case types on %d members" % planted_counts(root)


def problems(root=ROOT):
    out = []
    claims, stages = read("claims.csv"), read("stages.csv")
    with open(os.path.join(root, "pages", "rows", "things.csv"), newline="", encoding="utf-8") as f:
        thing_rows = list(csv.DictReader(f))
    things = {t["id"] for t in thing_rows}
    phrase = planted_phrase(root)
    for t in thing_rows:
        if t["id"] == "flagship" and phrase not in t["one_line"]:
            out.append("pages/rows/things.csv: the flagship row must say %r, as its rows count" % phrase)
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
        ev = c["evidence"]
        if ev and not ev.startswith(("https://", "job ")) and not os.path.exists(os.path.join(root, ev)):
            out.append("%s: evidence path not found: %s" % (c["id"], ev))
    for s in stages:
        for p in s["parts"].split():
            if p not in things:
                out.append("stage %s names part %s, which pages/rows/things.csv doesn't have" % (s["stage"], p))
        for ref in re.findall(r"E\d\d", " ".join(s.values())):
            if ref not in ids:
                out.append("stage %s cites %s, which claims.csv doesn't have" % (s["stage"], ref))
    for r in read("succession.csv"):
        for col in ("flagship_aim", "now_tested_by", "result", "evidence", "still_open"):
            if not r[col].strip():
                out.append("succession %s has no %s" % (r["id"], col))
        ev = r["evidence"]
        if ev and not ev.startswith("https://") and not os.path.exists(os.path.join(root, ev)):
            out.append("succession %s: evidence path not found: %s" % (r["id"], ev))
        for ref in r["claims"].split():
            if ref not in ids:
                out.append("succession %s cites %s, which claims.csv doesn't have" % (r["id"], ref))
    return out


def _link(ev):
    if ev.startswith("https://github.com/") and "/pull/" in ev:
        return "[PR %s](%s)" % (ev.rsplit("/", 1)[1], ev)
    if ev.startswith("job "):
        return ev
    return "[%s](../%s)" % (os.path.basename(ev), ev)


def ledger_table():
    lines = ["| | Claim | Result | Checked against | Ruling | Evidence |", "|---|---|---|---|---|---|"]
    for c in read("claims.csv"):
        ruling = "**%s**" % RULINGS[c["ruling"]] + ("" if c["ruling"] == "stands" else ": " + c["why"])
        lines.append("| %s | %s | %s | %s (%s) | %s | %s |" % (c["id"], c["claim"], c["result"], c["reference"],
                                                           c["machine"], ruling, _link(c["evidence"])))
    return "\n".join(lines)


def stages_table():
    with open(os.path.join(ROOT, "pages", "rows", "things.csv"), newline="", encoding="utf-8") as f:
        things = {t["id"]: t for t in csv.DictReader(f)}
    lines = ["| Stage | What happens | Parts | Try a what-if | Fail safely | Tested against reality |",
             "|---|---|---|---|---|---|"]
    for s in sorted(read("stages.csv"), key=lambda s: int(s["order"])):
        parts = ", ".join("[%s](../%s)" % (things[p]["title"], things[p]["path"]) for p in s["parts"].split())
        lines.append("| **%s** | %s | %s | %s | %s | %s |" % (s["stage"], s["what_happens"], parts, s["what_if"],
                                                          s["safe_fail"], s["reality_check"]))
    return "\n".join(lines)


def succession_table():
    lines = ["The retired flagship's Stage A holds %s (counted from [its rows](../%s)). What now tests each "
             "thing it was built to test, with the result and what is still open:" % (planted_phrase(), PLANTED), "",
             "| | The flagship was built to test | Now tested by | Result | Still open | Evidence |",
             "|---|---|---|---|---|---|"]
    for r in read("succession.csv"):
        ev = _link(r["evidence"]) + "".join(", " + c for c in r["claims"].split())
        lines.append("| %s | %s | %s | %s | %s | %s |" % (r["id"], r["flagship_aim"], r["now_tested_by"], r["result"],
                                                       r["still_open"], ev))
    return "\n".join(lines)


def render(text):
    note = "<!-- Drawn from modules/enterprise/rows by modules/enterprise/build.py. Change the rows and rerun. -->\n"
    for name, body in (("stages", stages_table()), ("succession", succession_table()), ("ledger", ledger_table())):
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
