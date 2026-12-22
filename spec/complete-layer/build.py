"""The complete semantic layer, drawn from rows.

Will (2026-12-22): call our semantic architecture a complete semantic layer, and any layer that can't have a star,
a data mart and our key-set filter together an incomplete one; then make ours complete enough that nobody can call
us on it. The bar, the architectures and the words are rows in spec/complete-layer/rows:

- terms.csv: the words, written once and drawn into the glossary;
- requirements.csv: what "complete" asks for, each with the test that shows it and the gap it still has;
- math.csv: the kinds of question that can be turned into math, each built or a gap, with how it would be rows and its known-bad case;
- architectures.csv: every data architecture we know of, how it fits, how far it is built, and whether a key set
  works with it.

Writes the blocks between <!-- complete-layer:NAME:start --> and <!-- complete-layer:NAME:end --> in README.md here
and in docs/05-glossary.md.

  python spec/complete-layer/build.py           # rewrite the blocks
  python spec/complete-layer/build.py --check   # exit 1 if a block is stale, a status is unknown, or evidence is missing

Standard library only. Change the rows, not the pages.
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "spec", "complete-layer")
STATUS = ("built", "partial", "gap")
NOTE = "<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->"


def read(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def problems(reqs, archs):
    out = []
    for r in reqs + archs:
        name = r.get("id") or r["architecture"]
        if r["status"] not in STATUS:
            out.append("%s: status %r is not one of %s" % (name, r["status"], "|".join(STATUS)))
        if r["status"] in ("built", "partial") and not r["evidence"]:
            out.append("%s: %s with no evidence" % (name, r["status"]))
        if r["status"] != "built" and not r["gap"]:
            out.append("%s: %s rows say what is missing" % (name, r["status"]))
        if r["evidence"]:
            path, _, fn = r["evidence"].partition("::")
            full = os.path.join(ROOT, path)
            if not os.path.exists(full):
                out.append("%s: evidence %s doesn't exist" % (name, path))
            elif fn and not re.search(r"^def %s\(" % re.escape(fn), open(full, encoding="utf-8").read(), re.M):
                out.append("%s: %s has no test %s" % (name, path, fn))
    return out


def link(ev, up):
    if not ev:
        return ""
    path, _, fn = ev.partition("::")
    return "[`%s`](%s%s)" % (fn or os.path.basename(path), up, path)


def blocks():
    reqs, archs, terms = read("requirements.csv"), read("architectures.csv"), read("terms.csv")
    count = lambda rows, s: sum(r["status"] == s for r in rows)
    req = ["| | What a complete layer does | Status | Shown by | Still missing |", "|---|---|---|---|---|"]
    req += ["| %s | %s | %s | %s | %s |" % (r["id"], r["requirement"], r["status"], link(r["evidence"], "../../"), r["gap"]) for r in reqs]
    arc = ["%d architectures: %d built, %d partly built, %d gaps." % (len(archs), count(archs, "built"), count(archs, "partial"),
                                                                       count(archs, "gap")), "",
           "| Architecture | How it fits | Status | Key sets work with it | Shown by | Still missing |", "|---|---|---|---|---|---|"]
    arc += ["| %s | %s | %s | %s | %s | %s |" % (a["architecture"], a["how it fits"], a["status"], a["key_set"], link(a["evidence"], "../../"),
                                               a["gap"]) for a in archs]
    math = read("math.csv")
    mt = ["%d kinds of question: %d built, %d gaps." % (len(math), count(math, "built"), count(math, "gap")), "",
          "| | Question kind | Example | Status | How as rows | Known-bad case | Shown by |", "|---|---|---|---|---|---|---|"]
    mt += ["| %s | %s | %s | %s | %s | %s | %s |" % (m["id"], m["question kind"], m["example"], m["status"], m["how as rows"],
                                                 m["known-bad case"], link(m["evidence"], "../../")) for m in math]
    gl = ["**%s.** %s" % (t["term"], t["definition"]) for t in terms]
    return {("README.md", "requirements"): "\n".join(req), ("README.md", "architectures"): "\n".join(arc), ("README.md", "math"): "\n".join(mt),
            ("docs/05-glossary.md", "terms"): "\n\n".join(gl)}


def render(text, name, body):
    pat = re.compile(r"(<!-- complete-layer:%s:start -->\n).*?(<!-- complete-layer:%s:end -->)" % (name, name), re.S)
    if not pat.search(text):
        raise SystemExit("missing block %s" % name)
    return pat.sub(lambda m: m.group(1) + NOTE + "\n" + body + "\n" + m.group(2), text)


def main(argv):
    check = "--check" in argv
    math = [dict(m, gap=m["how as rows"]) for m in read("math.csv")]
    bad = problems(read("requirements.csv"), read("architectures.csv") + [dict(m, architecture=m["id"]) for m in math])
    files = {}
    for (rel, name), body in blocks().items():
        path = os.path.join(HERE, rel) if rel == "README.md" else os.path.join(ROOT, rel)
        files.setdefault(path, open(path, encoding="utf-8").read())
        files[path] = render(files[path], name, body)
    for path, text in files.items():
        if check and open(path, encoding="utf-8").read() != text:
            bad.append("%s is stale: run python spec/complete-layer/build.py" % os.path.relpath(path, ROOT))
        elif not check:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    for p in bad:
        print("FAIL", p)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
