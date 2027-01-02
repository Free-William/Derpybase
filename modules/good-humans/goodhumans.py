# SPDX-License-Identifier: Apache-2.0
"""Good Humans: "What would Mister Rogers do?" and the kindergarten test, as rows.

    python modules/good-humans/goodhumans.py lint              # every row checked against the dictionary
    python modules/good-humans/goodhumans.py card [--case C01] # the Rogers card, for a decision or a case
    python modules/good-humans/goodhumans.py check FILE [--case C01]
    python modules/good-humans/goodhumans.py overlap           # how much of the Rogers test is the kindergarten test
    python modules/good-humans/goodhumans.py build             # writes CARD.md and OVERLAP.md from the rows

Everything a person would want to change (the questions, his documented words, the guards, the kindergarten rules,
the cases) is a row in rows/. This file only reads, joins and checks them. Standard library only.
"""
import argparse
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
FILES = ("sources", "anchors", "lens", "guards", "people", "cases", "kindergarten", "satire")
KINDS = ("his-words", "institute", "attributed", "reference")
STRENGTH = {"his-words": 3, "institute": 2, "attributed": 1}
STATUSES = ("nominated", "lens-on-trial", "reviewed-for-limited-use", "restricted", "retired")
MAX_PHRASE_WORDS = 10
EXEMPLAR = re.compile(r"(?i)\b(mister|mr\.?|fred) rogers\b|\brogers'?s?\b")


def read(name, rows_dir=None):
    with open(os.path.join(rows_dir or ROWS, name + ".csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load(rows_dir=None):
    return {n: read(n, rows_dir) for n in FILES + ("dictionary",)}


def ids(v):
    return [x for x in (v or "").split("|") if x]


def lint(d):
    """Every problem in the rows, as sentences. Empty means clean."""
    bad = []
    cols = {}
    for r in d["dictionary"]:
        cols.setdefault(r["file"], []).append(r["column"])
    for n in FILES:
        rows = d[n]
        want = cols.get(n + ".csv", [])
        have = list(rows[0].keys()) if rows else []
        if have != want:
            bad.append("%s.csv: columns %s don't match the dictionary %s" % (n, have, want))
        seen = set()
        for r in rows:
            if None in r or None in r.values():
                bad.append("%s.csv: row %s has the wrong number of fields" % (n, r.get("id")))
            if r.get("id") in seen:
                bad.append("%s.csv: duplicate id %s" % (n, r["id"]))
            seen.add(r.get("id"))
    src = {r["id"]: r for r in d["sources"]}
    for r in d["sources"]:
        if r["kind"] not in KINDS:
            bad.append("source %s: kind %r isn't one of %s" % (r["id"], r["kind"], "|".join(KINDS)))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["checked"] or ""):
            bad.append("source %s: no date it was checked" % r["id"])
        if not (r["limit"] or "").strip():
            bad.append("source %s: no stated limit" % r["id"])
        if not (r["url"] or "").startswith("https://"):
            bad.append("source %s: no https link" % r["id"])
    people = {r["id"] for r in d["people"]}
    anchors = {r["id"]: r for r in d["anchors"]}
    for r in d["anchors"]:
        s = src.get(r["source"])
        if s is None:
            bad.append("anchor %s: unknown source %s" % (r["id"], r["source"]))
            continue
        if r["verification"] not in STRENGTH:
            bad.append("anchor %s: verification %r isn't his-words, institute or attributed" % (r["id"], r["verification"]))
        elif STRENGTH.get(s["kind"], 0) < STRENGTH[r["verification"]]:
            bad.append("anchor %s: claims %s but its source is only %s" % (r["id"], r["verification"], s["kind"]))
        if len((r["phrase"] or "").split()) > MAX_PHRASE_WORDS:
            bad.append("anchor %s: phrase longer than %d words; paraphrase instead" % (r["id"], MAX_PHRASE_WORDS))
        if not (r["paraphrase"] or "").strip():
            bad.append("anchor %s: no paraphrase" % r["id"])
        if r["person"] not in people:
            bad.append("anchor %s: unknown person %s" % (r["id"], r["person"]))
    kids = {r["id"] for r in d["kindergarten"]}
    lens = {r["id"] for r in d["lens"]}
    for r in d["lens"]:
        if not ids(r["anchors"]):
            bad.append("lens %s: rests on no documented words" % r["id"])
        for a in ids(r["anchors"]):
            if a not in anchors:
                bad.append("lens %s: unknown anchor %s" % (r["id"], a))
        for k in ids(r["kindergarten"]):
            if k not in kids:
                bad.append("lens %s: unknown kindergarten rule %s" % (r["id"], k))
        if not (r["limit"] or "").strip():
            bad.append("lens %s: no limit" % r["id"])
    for r in d["guards"]:
        try:
            re.compile(r["pattern"])
        except re.error as e:
            bad.append("guard %s: pattern doesn't compile (%s)" % (r["id"], e))
    for r in d["people"]:
        if r["status"] not in STATUSES:
            bad.append("person %s: status %r isn't one of %s" % (r["id"], r["status"], "|".join(STATUSES)))
        for s in ids(r["sources"]):
            if s not in src:
                bad.append("person %s: unknown source %s" % (r["id"], s))
    for r in d["kindergarten"]:
        for s in ids(r["sources"]):
            if s not in src:
                bad.append("kindergarten %s: unknown source %s" % (r["id"], s))
        if not (r["adult_exception"] or "").strip():
            bad.append("kindergarten %s: no adult exception named" % r["id"])
    for r in d["cases"]:
        if not ids(r["must_cover"]):
            bad.append("case %s: covers no lens question" % r["id"])
        for x in ids(r["must_cover"]):
            if x not in lens:
                bad.append("case %s: unknown lens question %s" % (r["id"], x))
        if r["exception"] not in kids:
            bad.append("case %s: unknown kindergarten rule %s" % (r["id"], r["exception"]))
    return bad


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "'")).strip()


def check(text, d, case=None):
    """Problems with a written response, as sentences. Empty means it passes."""
    bad = []
    for g in d["guards"]:
        m = re.search(g["pattern"], text)
        if m:
            bad.append("%s: %s (%r)" % (g["id"], g["message"], m.group(0)))
    phrases = [norm(a["phrase"]) for a in d["anchors"]]
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        if not EXEMPLAR.search(sentence):
            continue
        for q in re.findall(r"[\"“]([^\"”]+)[\"”]", sentence):
            if not any(norm(q) and norm(q) in p for p in phrases):
                bad.append("Q1: a quote beside his name that isn't one of his documented phrases in anchors.csv: %r" % q)
    if case:
        c = {r["id"]: r for r in d["cases"]}.get(case)
        if c is None:
            return bad + ["no case %s" % case]
        for x in ids(c["must_cover"]) + [c["exception"]]:
            if "[%s]" % x not in text:
                bad.append("C1: case %s needs [%s] addressed and tagged" % (case, x))
    return bad


def card(d, case=None):
    anchors = {r["id"]: r for r in d["anchors"]}
    src = {r["id"]: r for r in d["sources"]}
    kids = {r["id"]: r for r in d["kindergarten"]}
    out = ["# What would Mister Rogers do?", "",
           "A short check for decisions that touch other people. It asks what Fred Rogers' documented words point "
           "to. It doesn't speak for him or guess his answer. Answer in our own voice, with reasons anyone can "
           "examine, and tag each question you address, like [R1]. Generated from modules/good-humans/rows.", ""]
    if case:
        c = {r["id"]: r for r in d["cases"]}[case]
        out += ["**Case %s, %s.** %s" % (c["id"], c["title"], c["situation"]), "",
                "Address %s, and the kindergarten rule [%s] (%s)." % (
                    ", ".join("[%s]" % x for x in ids(c["must_cover"])), c["exception"],
                    kids[c["exception"]]["rule"].lower()), ""]
    for r in sorted(d["lens"], key=lambda r: int(r["order"])):
        k = ", ".join("%s (%s)" % (x, kids[x]["rule"].lower()) for x in ids(r["kindergarten"])) or "none: Rogers adds this"
        out += ["**[%s] %s.** %s" % (r["id"], r["name"], r["question"])]
        for a in ids(r["anchors"]):
            an = anchors[a]
            s = src[an["source"]]
            out.append("- %s ([%s](%s), %s; %s)" % (an["paraphrase"], an["source"], s["url"], an["locator"],
                                                   an["verification"]))
        out += ["- Kindergarten: %s." % k, "- Limit: %s" % r["limit"], ""]
    out += ["**Never:** " + " ".join(g["message"].split(".")[0] + "." for g in d["guards"]), ""]
    if d.get("satire"):
        out += ["## When it's satire", "",
                "Carlin's methods for Rogers' aims: hard topics are fine, and the powerful who do harm are fair game. "
                "These are our rules, not his words.", ""]
        out += ["**[%s] %s.** %s (%s)" % (r["id"], r["name"], r["rule"], r["source"]) for r in d["satire"]] + [""]
    return "\n".join(out)


def overlap(d):
    """How much of the Rogers test restates the kindergarten test, and what each adds."""
    lens = d["lens"]
    kids = d["kindergarten"]
    covered_by = {k["id"]: [r["id"] for r in lens if k["id"] in ids(r["kindergarten"])] for k in kids}
    restates = [r for r in lens if ids(r["kindergarten"])]
    return {
        "lens_total": len(lens), "lens_restating": len(restates),
        "lens_only": [r["id"] for r in lens if not ids(r["kindergarten"])],
        "kids_total": len(kids), "kids_covered": sum(1 for v in covered_by.values() if v),
        "kids_only": [k for k, v in covered_by.items() if not v],
        "covered_by": covered_by,
        "exceptions_in_cases": sorted({c["exception"] for c in d["cases"]}),
    }


def overlap_md(d):
    o = overlap(d)
    kids = {r["id"]: r for r in d["kindergarten"]}
    lens = {r["id"]: r for r in d["lens"]}
    out = ["# How much of the Mister Rogers test is the kindergarten test?", "",
           "Generated from modules/good-humans/rows (lens.csv maps each question to the kindergarten rules it "
           "restates). Change the rows, not this file.", "",
           "- **%d of %d** Rogers questions restate a kindergarten rule. Rogers alone adds: %s." % (
               o["lens_restating"], o["lens_total"],
               ", ".join("%s (%s)" % (x, lens[x]["name"].lower()) for x in o["lens_only"]) or "nothing"),
           "- **%d of %d** kindergarten rules show up in the Rogers test. Kindergarten alone adds: %s." % (
               o["kids_covered"], o["kids_total"],
               ", ".join("%s (%s)" % (x, kids[x]["rule"].lower()) for x in o["kids_only"]) or "nothing"),
           "- Every tempting bad answer in cases.csv leans on a grown-up exception to a kindergarten rule (%s)." % (
               ", ".join(o["exceptions_in_cases"])), "",
           "| Kindergarten rule | The exception grown-ups add | Rogers questions that catch it |", "|---|---|---|"]
    for k, v in o["covered_by"].items():
        out.append("| %s %s | %s | %s |" % (k, kids[k]["rule"], kids[k]["adult_exception"], ", ".join(v) or "none"))
    return "\n".join(out) + "\n"


def build(d):
    for name, text in (("CARD.md", card(d) + "\n"), ("OVERLAP.md", overlap_md(d))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint")
    c = sub.add_parser("card")
    c.add_argument("--case")
    k = sub.add_parser("check")
    k.add_argument("file")
    k.add_argument("--case")
    sub.add_parser("overlap")
    sub.add_parser("build")
    a = p.parse_args(argv)
    d = load()
    problems = lint(d)
    if problems:
        print("\n".join(problems))
        return 1
    if a.cmd == "lint":
        print("clean: %s" % ", ".join("%d %s" % (len(d[n]), n) for n in FILES))
    elif a.cmd == "card":
        print(card(d, a.case))
    elif a.cmd == "check":
        with open(a.file, encoding="utf-8") as fh:
            found = check(fh.read(), d, a.case)
        print("\n".join(found) if found else "passes")
        return 1 if found else 0
    elif a.cmd == "overlap":
        print(overlap_md(d))
    elif a.cmd == "build":
        build(d)
        print("wrote CARD.md and OVERLAP.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
