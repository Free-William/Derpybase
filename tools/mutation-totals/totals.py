#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The deliberate-break totals that EVIDENCE.md and docs/22 quote, summed from suites.csv (audit3 CW-P1-6).

suites.csv is one row per suite that counts its deliberate breaks: the latest recorded run's caught and of, the
runner, and where the count comes from. This sums the rows and says which runners a CI workflow names (and so re-run
on the pull requests that touch them); the rest were run by hand. A docs/22 table row "Caveats pay-off, 28 of 28
kernel mutations" is the kernel's earlier set, already inside the kernel's 137, so it isn't a row here.

  python tools/mutation-totals/totals.py           print the totals and each suite's CI status
  python tools/mutation-totals/totals.py --check   exit 1 if EVIDENCE.md or docs/22 quote other numbers (the break
                                                   totals here, and the pull-request counts in pr_counts.csv)
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
WORDS = {30: "thirty", 31: "thirty-one", 32: "thirty-two", 33: "thirty-three", 34: "thirty-four", 35: "thirty-five"}


def rows(path=os.path.join(HERE, "suites.csv")):
    with open(path, newline="", encoding="utf-8") as f:
        out = list(csv.DictReader(f))
    for r in out:
        if int(r["caught"]) > int(r["of"]) or not r["counted"].strip():
            raise ValueError("bad suite row: %r" % r)
    return out


def workflows(folder=os.path.join(REPO, ".github", "workflows")):
    """Every workflow's text, plus the checks tools/unrun-tests/rows/extra.csv adds to the unrun-tests job."""
    text = []
    extra = os.path.join(REPO, "tools", "unrun-tests", "rows", "extra.csv")
    if os.path.exists(extra):
        with open(extra, newline="", encoding="utf-8") as f:
            text += ["run: python %s" % r["path"] for r in csv.DictReader(f)]
    for fn in sorted(os.listdir(folder)):
        if fn.endswith((".yml", ".yaml")):
            with open(os.path.join(folder, fn), encoding="utf-8") as f:
                text.append(f.read())
    return "\n".join(text)


def in_ci(runner, text):
    """A workflow names every one of the suite's runners: by path, as tools/mutate/run.py <folder>, or as a bare
    file name under a working-directory of its folder."""
    parts = [p for p in runner.split(";") if p]
    def named(p):
        if re.search(r"tools/mutate/run\.py %s(\s|$)" % re.escape(p), text):
            return True                    # a folder run through the shared runner
        if not re.search(r"\.(py|js)\b", p):
            return False                   # a bare folder name in a paths: filter is not a run
        if re.search(r"(?<![\w/.-])%s(?![\w/.-])" % re.escape(p), text):
            return True
        d, b = os.path.split(p)
        return bool(d) and re.search(r"working-directory:\s*[\"']?%s[\"']?\s" % re.escape(d), text) is not None and b in text
    return bool(parts) and all(named(p) for p in parts)


def totals(rs):
    caught, of = sum(int(r["caught"]) for r in rs), sum(int(r["of"]) for r in rs)
    return caught, of, len(rs)


def fmt(n):
    return "{:,}".format(n)


def pr_row(path=os.path.join(HERE, "pr_counts.csv")):
    with open(path, newline="", encoding="utf-8") as f:
        return next(csv.DictReader(f))


def claims(c, n, k, pr=None):
    """The sentences the docs must carry, word for word."""
    pr = pr or pr_row()
    return {
        "EVIDENCE.md": ["%s of %s breaks are caught across %d suites" % (fmt(c), fmt(n), k),
                        "| Deliberate breaks caught | %s of %s |" % (fmt(c), fmt(n)),
                        "Of %s merged pull requests, %s came from Codex and Antigravity branches" % (fmt(int(pr["merged"])), fmt(int(pr["merged_from_box"]))),
                        "| Pull requests opened / merged *(GitHub, at `%s`)* | %s / %s |" % (pr["commit"], fmt(int(pr["opened"])), fmt(int(pr["merged"]))),
                        "| Merged from Codex and Antigravity branches *(GitHub, at `%s`)* | %s |" % (pr["commit"], fmt(int(pr["merged_from_box"])))],
        "docs/22-the-story-so-far.md": ["**%s of %s** deliberate breaks caught across the %s suites" % (fmt(c), fmt(n), WORDS.get(k, str(k)))],
    }


def check(repo=REPO, rs=None):
    c, n, k = totals(rs or rows())
    bad = []
    for doc, want in claims(c, n, k).items():
        with open(os.path.join(repo, doc), encoding="utf-8") as f:
            body = f.read()
        bad += ["%s: missing %r" % (doc, w) for w in want if w not in body]
    return bad


def main(argv):
    rs = rows()
    c, n, k = totals(rs)
    if "--check" in argv:
        bad = check(rs=rs)
        for b in bad:
            print(b)
        print("ok: the docs quote %s of %s across %d suites" % (fmt(c), fmt(n), k) if not bad else "the docs drifted from suites.csv")
        return 1 if bad else 0
    text = workflows()
    ci = [r["suite"] for r in rs if in_ci(r["runner"], text)]
    for r in rs:
        print("%-4s %4s/%-4s %s  (%s)" % ("CI" if r["suite"] in ci else "hand", r["caught"], r["of"], r["suite"], r["runner"] or "runner not located"))
    print("%s of %s caught across %d suites; %d of them have every runner named by a CI workflow" % (fmt(c), fmt(n), k, len(ci)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
