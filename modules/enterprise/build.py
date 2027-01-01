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


def read(name, root=HERE):
    with open(os.path.join(root, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _inside(root, ev):
    base = os.path.realpath(root)
    full = os.path.realpath(os.path.join(base, ev))
    try:
        return os.path.commonpath([base, full]) == base
    except ValueError:   # different drives
        return False


def problems(root=ROOT):
    out = []
    # C86 ENT-04: read the rows under the root we were given, not always this file's folder
    rows = os.path.join(root, "modules", "enterprise")
    claims, stages = read("claims.csv", rows), read("stages.csv", rows)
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
        if c["ruling"] != "stands" and not c["why"].strip():
            out.append("%s is %s but says no why" % (c["id"], c["ruling"]))
        ev = c["evidence"]
        # a link is one of this repo's pull requests, and a job is one plain name (break-it LEDGER-01: any https://
        # address or "job " text passed unchecked)
        if ev.startswith(("https://", "job ")):
            if not (re.fullmatch(r"https://github\.com/Free-William/Derpybase/pull/[0-9]+", ev)
                    or re.fullmatch(r"job [A-Za-z0-9][A-Za-z0-9._-]*", ev)):
                out.append("%s: evidence isn't a pull request of this repo, a job name or a file: %s" % (c["id"], ev))
        elif ev and not re.fullmatch(r"PR [0-9]+", ev):
            # a file inside the repo: not a folder, not absolute, no step out with ..
            # C86 review (antigravity): on Windows Python 3.13 isabs("/etc/passwd") is False, so "/Windows/win.ini"
            # and "\Windows\win.ini" slipped past; any leading slash or backslash, a drive or a UNC share now
            # leaves the repo, and the resolved path (symlinks too) must still sit under the resolved root.
            parts = re.split(r"[\\/]", ev)
            if (ev.startswith(("/", "\\")) or os.path.isabs(ev) or re.match(r"^[A-Za-z]:", ev) or ".." in parts
                    or not _inside(root, ev)):
                out.append("%s: evidence path leaves the repo: %s" % (c["id"], ev))
            elif not os.path.isfile(os.path.join(root, ev)):
                out.append("%s: evidence file not found: %s" % (c["id"], ev))
    for s in stages:
        for p in s["parts"].split():
            if p not in things:
                out.append("stage %s names part %s, which pages/rows/things.csv doesn't have" % (s["stage"], p))
        for ref in re.findall(r"\bE\d+\b", " ".join(s.values())):   # E9 and E105 too (break-it LEDGER-01)
            if ref not in ids:
                out.append("stage %s cites %s, which claims.csv doesn't have" % (s["stage"], ref))
    return out


def _link(ev):
    if not ev:
        return "none yet"   # C86 ENT-04: was [](../), a link to the folder above
    if ev.startswith("https://github.com/") and "/pull/" in ev:
        return "[PR %s](%s)" % (ev.rsplit("/", 1)[1], ev)
    if ev.startswith("job ") or ev.startswith("PR "):
        return ev  # a plain PR number stays plain text (tools/doc-truth DT14)
    return "[%s](../%s)" % (os.path.basename(ev), ev)


def _cell(text):
    """A table cell: a | inside the text would start a new column (break-it LEDGER-01), and a newline splits the row."""
    return re.sub(r"\r\n|\r|\n", " ", text).replace("|", "\\|")


def ledger_table():
    lines = ["| | Claim | Result | Checked against | Ruling | Evidence |", "|---|---|---|---|---|---|"]
    for c in read("claims.csv"):
        ruling = "**%s**" % RULINGS[c["ruling"]] + ("" if c["ruling"] == "stands" else ": " + c["why"])
        lines.append("| %s | %s | %s | %s (%s) | %s | %s |" % tuple(_cell(x) for x in (
            c["id"], c["claim"], c["result"], c["reference"], c["machine"], ruling, _link(c["evidence"]))))
    return "\n".join(lines)


def stages_table():
    with open(os.path.join(ROOT, "pages", "rows", "things.csv"), newline="", encoding="utf-8") as f:
        things = {t["id"]: t for t in csv.DictReader(f)}
    lines = ["| Stage | What happens | Parts | Try a what-if | Fail safely | Tested against reality |",
             "|---|---|---|---|---|---|"]
    for s in sorted(read("stages.csv"), key=lambda s: int(s["order"])):
        parts = ", ".join("[%s](../%s)" % (things[p]["title"], things[p]["path"]) for p in s["parts"].split())
        lines.append("| **%s** | %s | %s | %s | %s | %s |" % tuple(_cell(x) for x in (
            s["stage"], s["what_happens"], parts, s["what_if"], s["safe_fail"], s["reality_check"])))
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
