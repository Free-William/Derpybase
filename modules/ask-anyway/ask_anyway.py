"""Ask it anyway: the ideas people keep to themselves, as rows.

  rows/page.csv      the page's own text, by section
  rows/kinds.csv     why ideas go unasked: what each kind costs in a team, what makes it cheap here
  rows/levers.csv    what a Derpied process does about it, and where each lever lives
  rows/asks.csv      the ledger: asks from this project that fit a kind, and what each became
  rows/outcomes.csv  kept, kept as data, held, open
  rows/brief.csv     the parts of a brief that turns a hunch into something a team could act on
  rows/checks.csv    AA1-AA6, run by `check`

  python ask_anyway.py build          draw ASK-ANYWAY.md and README.md from the rows
  python ask_anyway.py check          AA1-AA6; exit 1 on any failure
  python ask_anyway.py brief "words"  print an empty brief with the words filled in

Stdlib only. Change the rows, not the views.
"""
import csv
import datetime
import importlib.util
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HISTORY = os.path.join(REPO, "modules", "history")
PAGE = os.path.join(HERE, "ASK-ANYWAY.md")
README = os.path.join(HERE, "README.md")
STAMP = "<!-- Drawn from modules/ask-anyway/rows by ask_anyway.py build. Change the rows and rerun; don't edit this file. -->"

COLUMNS = {
    "page": ["n", "title", "body"],
    "kinds": ["id", "kind", "sounds_like", "what_it_costs_in_a_team", "what_makes_it_cheap_here", "levers"],
    "levers": ["id", "lever", "what_the_agent_does", "lives_in", "status"],
    "asks": ["id", "date", "kinds", "ask", "became", "refs", "outcome"],
    "outcomes": ["id", "outcome", "means"],
    "brief": ["n", "part", "what_goes_in_it"],
    "checks": ["id", "check", "why"],
}
PUBLIC = ["page", "kinds", "levers", "asks", "brief"]


def rd(name, rows=None):
    with open(os.path.join(rows or ROWS, name + ".csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load(rows=None):
    return {name: rd(name, rows) for name in COLUMNS}


def ids(text):
    return [t for t in re.split(r"[,\s]+", text or "") if t]


def history_screen():
    """The history module's public-safety screen: who-names (names.csv) and S1-S5 (screen.csv)."""
    path = os.path.join(HISTORY, "history.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("derpy_history", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return lambda texts: mod.screen(texts, mod.rd("screen")) + mod.named(texts)


def check(rows=None, screen=None):
    """A list of (check id, message) failures; empty means all pass."""
    d = load(rows)
    bad = []
    for name, cols in COLUMNS.items():
        got = list(d[name][0].keys()) if d[name] else []
        missing = [c for c in cols if c not in got]
        if missing:
            bad.append(("AA1", "%s.csv lacks %s" % (name, ", ".join(missing))))
            continue
        seen = Counter(r[cols[0]] for r in d[name])
        bad += [("AA1", "%s.csv repeats id %s" % (name, k)) for k, n in seen.items() if n > 1]
    if bad:
        return bad
    kinds = {r["id"] for r in d["kinds"]}
    levers = {r["id"] for r in d["levers"]}
    outcomes = {r["id"] for r in d["outcomes"]}
    for r in d["kinds"]:
        bad += [("AA2", "kind %s names lever %s, which doesn't exist" % (r["id"], x)) for x in ids(r["levers"]) if x not in levers]
    for r in d["asks"]:
        ks = ids(r["kinds"])
        if not ks:
            bad.append(("AA2", "ask %s has no kind" % r["id"]))
        bad += [("AA2", "ask %s names kind %s, which doesn't exist" % (r["id"], x)) for x in ks if x not in kinds]
        if r["outcome"] not in outcomes:
            bad.append(("AA2", "ask %s has outcome %r, not one of %s" % (r["id"], r["outcome"], ", ".join(sorted(outcomes)))))
        try:
            datetime.date.fromisoformat(r["date"])
        except ValueError:
            bad.append(("AA3", "ask %s has date %r, not a real day" % (r["id"], r["date"])))
        refs = [x.strip() for x in r["refs"].split(",") if x.strip()]
        bad += [("AA3", "ask %s ref %r is not 'PR n'" % (r["id"], x)) for x in refs if not re.fullmatch(r"PR \d+", x)]
        if r["outcome"] == "kept" and not refs:
            bad.append(("AA4", "ask %s is kept but points at nothing" % r["id"]))
    screen = screen if screen is not None else history_screen()
    if screen is None:
        bad.append(("AA5", "modules/history/history.py is missing, so the public-safety screen can't run"))
    else:
        for name in PUBLIC:
            for r in d[name]:
                hits = screen(list(r.values()))
                if hits:
                    bad.append(("AA5", "%s.csv row %s trips %s" % (name, list(r.values())[0], ", ".join(hits))))
    return bad


def table(head, rows):
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def counts(d):
    by_out = Counter(r["outcome"] for r in d["asks"])
    by_kind = Counter(k for r in d["asks"] for k in ids(r["kinds"]))
    prs = sorted({x for r in d["asks"] for x in re.findall(r"PR (\d+)", r["refs"])}, key=int)
    return by_out, by_kind, prs


def page(d):
    sec = {int(r["n"]): r for r in d["page"]}
    name = {r["id"]: r["kind"] for r in d["kinds"]}
    oname = {r["id"]: r["outcome"] for r in d["outcomes"]}
    by_out, by_kind, prs = counts(d)
    dates = sorted(r["date"] for r in d["asks"])
    lead = "**%d asks** from %s to %s: %s. Together they point at %d pull requests." % (
        len(d["asks"]), dates[0], dates[-1],
        ", ".join("%d %s" % (by_out[o["id"]], o["outcome"].lower()) for o in d["outcomes"] if by_out[o["id"]]),
        len(prs))
    out = [STAMP, "", "# " + sec[0]["title"], "", sec[0]["body"], "", lead, ""]
    out += ["## " + sec[1]["title"], "", sec[1]["body"], "",
            table(["", "Kind", "Sounds like", "What it costs in a team", "What makes it cheap here", "Levers", "In the ledger"],
                  [[r["id"], "**%s**" % r["kind"], "*%s*" % r["sounds_like"], r["what_it_costs_in_a_team"],
                    r["what_makes_it_cheap_here"], r["levers"], by_kind[r["id"]]] for r in d["kinds"]]), ""]
    out += ["## " + sec[2]["title"], "", sec[2]["body"], "",
            table(["", "Lever", "What the agent does", "Lives in", "Status"],
                  [[r["id"], "**%s**" % r["lever"], r["what_the_agent_does"], r["lives_in"], r["status"]] for r in d["levers"]]), ""]
    out += ["## " + sec[3]["title"], "", sec[3]["body"], "",
            table(["Date", "Kind", "The ask", "What it became", "Refs", "Outcome"],
                  [[r["date"], ", ".join(name[k] for k in ids(r["kinds"])), r["ask"], r["became"], r["refs"] or "", oname[r["outcome"]]]
                   for r in sorted(d["asks"], key=lambda r: (r["date"], r["id"]))]), ""]
    out += ["## " + sec[4]["title"], "", sec[4]["body"], "",
            table(["", "Part", "What goes in it"], [[r["n"], "**%s**" % r["part"], r["what_goes_in_it"]] for r in d["brief"]]), ""]
    out += ["## " + sec[5]["title"], "", sec[5]["body"], ""]
    return "\n".join(out)


def readme(d):
    by_out, _, prs = counts(d)
    return "\n".join([
        STAMP, "", "# Ask it anyway (modules/ask-anyway)", "",
        "The ideas people keep to themselves, and how a Derpied process invites them: why each kind goes unasked, "
        "the levers that make it cheap, a brief that turns a hunch into something a team could act on, and a ledger of "
        "what such asks became on this project. The page is [ASK-ANYWAY.md](ASK-ANYWAY.md).", "",
        "Ledger now: %d asks, %d kept, %d pointing at %d pull requests." % (len(d["asks"]), by_out["kept"],
                                                                         sum(1 for r in d["asks"] if r["refs"]), len(prs)), "",
        "## Rows", "",
        table(["File", "Holds"], [["rows/page.csv", "the page's text, by section"],
                                  ["rows/kinds.csv", "why ideas go unasked (K1-K%d)" % len(d["kinds"])],
                                  ["rows/levers.csv", "what the process does about it (L1-L%d), and where each lives" % len(d["levers"])],
                                  ["rows/asks.csv", "the ledger: dated, never naming who asked"],
                                  ["rows/outcomes.csv", "kept, kept as data, held, open"],
                                  ["rows/brief.csv", "the parts of a brief"],
                                  ["rows/checks.csv", "AA1-AA%d" % len(d["checks"])]]), "",
        "## Use", "",
        "```", "python modules/ask-anyway/ask_anyway.py check", "python modules/ask-anyway/ask_anyway.py build",
        "python modules/ask-anyway/ask_anyway.py brief \"what if the dashboard could hum\"",
        "python -m unittest modules/ask-anyway/test_ask_anyway.py", "```", "",
        "To add an ask, add a row to rows/asks.csv (describe the idea as what it is, with its date, never who raised it), "
        "then build. A long shot that didn't land is still a row: kept as data, or held with what would make it worth another look.", "",
        "## Checks", "", table(["", "Check", "Why"], [[r["id"], r["check"], r["why"]] for r in d["checks"]]), ""])


def brief(words, d=None):
    d = d or load()
    out = ["# Brief", ""]
    for r in d["brief"]:
        body = '"%s"' % words if r["n"] == "1" else "_%s_" % r["what_goes_in_it"]
        out += ["**%s. %s**" % (r["n"], r["part"]), "", body, ""]
    return "\n".join(out)


def build(rows=None):
    d = load(rows)
    return {PAGE: page(d), README: readme(d)}


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "build":
        for path, text in build().items():
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print("wrote", os.path.relpath(path, REPO))
        return 0
    if cmd == "check":
        bad = check()
        for path, text in build().items():
            cur = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if cur != text:
                bad.append(("AA6", "%s is stale: run ask_anyway.py build" % os.path.relpath(path, REPO)))
        for cid, msg in bad:
            print("FAIL %s %s" % (cid, msg))
        print("ok: AA1-AA6 pass" if not bad else "%d failure(s)" % len(bad))
        return 1 if bad else 0
    if cmd == "brief":
        print(brief(" ".join(argv[2:]) or "(your words here)"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
