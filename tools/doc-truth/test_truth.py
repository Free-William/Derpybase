# SPDX-License-Identifier: Apache-2.0
"""Tests for the doc-truth checker: every enforced pattern catches a known-stale line and passes its current
wording, ties and the register are checked, old pull request links turn into plain text, and the live tree is clean.
Run with python3 test_truth.py; exits nonzero on any failure."""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import truth  # noqa: E402

RESULTS = []


def ok(good, what):
    RESULTS.append((bool(good), what))
    print(("ok   " if good else "FAIL ") + what)


# A stale line each enforced pattern must catch, and a current line it must pass.
CASES = {
    "P01": ("with two tiers and Dialect packs", "in three registers with Dialect packs"),
    "P03": ("Fancy Derpish is the top tier", "High Derpish is the butler register"),
    "P05": ("High holds plus every home's own words", "a home's words live in its core"),
    "P06": ("and the engines it currently stands on, is open to being rebuilt", "the database underneath is the host's, DuckDB by default"),
    "P08": ("the mantra (data first, code last) paying off", "the mantra (data first, code last, never code alone)"),
    "P10": ("Core, Mind Palace, Derpish", "Core, Brain Carnival, Derpish"),
    "P11": ("the team lives in five communities", "the team lives in seven homes"),
    "P12": ("a system for people and AIs.", "For People and AI that make mistakes"),
    "P13": ("Not yet run: the healthcare flagship end to end", "The flagship comparison was retired"),
    "P14": ("corrected as found (the C88 audit found three more)", "corrected as they are found."),
    "P02": ("High Derpish adds the words for how things act", "High Derpish is the butler register"),
    "P04": ("every Derpish conversation should look right spoken by tiny kaiju", "the registers set the voice"),
    "P07": ("SQLite is the store engine", "DuckDB is the default host engine"),
    "P08b": ("the mantra taken literally: data first, code last, and the model", "data first, code last, never code alone, and the model"),
    "P09": ("Brain Carnival: like a mind palace, but for us", "together, we are a whole smart person"),
    "P15": ("(compiled; no real hardware run yet)", "(compiled and run on 2 machines)"),
    "P16b": ("[x](https://GitHub.com/Free-William/Derpybase/pull/12)", "x (PR 12)"),
    "P17": ("68 lower today. Fixes are in progress.", "89 lower and all 89 agree."),
    "P19": ("our seven archetypes are Ember to Chorus", "six archetypes, locked 29 December"),
}


def test_patterns():
    pats = {p["id"]: p for p in truth.rows("patterns.csv")}
    for pid, (stale, current) in CASES.items():
        rx = re.compile(pats[pid.rstrip("b")]["pattern"])
        ok(rx.search(stale) and not rx.search(current), "%s catches %r and passes %r" % (pid, stale, current))
    enforced = {p["id"] for p in pats.values() if p["status"] == "enforced" and p["truth"] != "DT14"}
    missing = sorted(enforced - {c.rstrip("b") for c in CASES})
    ok(not missing, "every enforced pattern has a known-bad case here or below: %s" % (missing or "all"))
    ok(not truth.pattern_problems(list(pats.values()), truth.rows("truths.csv")), "pattern rows name real truths")


def test_unlink():
    url = "https://github.com/Free-William/Derpybase/pull/"
    ok(truth.unlink("[Binary](%s511)" % url) == "Binary (PR 511)", "a link becomes its text and its number")
    ok(truth.unlink("[PR 514](%s514)" % url) == "PR 514", "a link that names its number keeps only its text")
    ok(truth.unlink("see %s518 now" % url) == "see PR 518 now", "a bare link becomes PR N")
    ok(truth.unlink("[x](%s7)" % url, allowed={"7"}) == "[x](%s7)" % url, "a listed number keeps its link")
    ok(truth.unlink("[Y](%s9)" % url.replace("github", "GitHub")) == "Y (PR 9)", "a link's letter case doesn't hide it")
    ok(truth.BLOB.match("https://GitHub.com/Free-William/DERPYBase/blob/master/README.md"), "blob links match in any case")


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def test_ties_and_register():
    tmp = tempfile.mkdtemp()
    try:
        write(os.path.join(tmp, "r.csv"), ["voice", "layer"], [["little", "derpish"], ["butler", "high"]])
        ties = [
            {"id": "A", "rows": "r.csv", "where": "voice=butler", "expect": "layer=high"},
            {"id": "B", "rows": "r.csv", "where": "voice=butler", "expect": "layer=derpish"},
            {"id": "C", "rows": "r.csv", "where": "", "expect": "layer~high"},
            {"id": "D", "rows": "r.csv", "where": "voice=little", "expect": "layer!~der"},
            {"id": "E", "rows": "gone.csv", "where": "", "expect": "layer=x"},
            {"id": "F", "rows": "r.csv", "where": "voice=kaiju", "expect": "layer=high"},
            {"id": "G", "rows": "r.csv", "where": "", "expect": "layer!~high"},
            {"id": "H", "rows": "r.csv", "where": "voice=little", "expect": "layer=https://x/~user"},
            {"id": "I", "rows": "r.csv", "where": "", "expect": "nothing to compare"},
        ]
        bad = {i for i, _ in truth.tie_problems(ties, root=tmp)}
        ok(bad == {"B", "D", "E", "F", "G", "H", "I"}, "ties: a met tie passes, a broken, missing or empty one fails (%s)" % sorted(bad))
        truths = [{"id": "DT01"}]
        reg = [
            {"id": "F1", "file": "r.csv", "line": "1", "claim": "x", "truth": "DT01", "found_by": "a", "status": "fixed", "note": ""},
            {"id": "F1", "file": "r.csv", "line": "1", "claim": "x", "truth": "DT99", "found_by": "", "status": "maybe", "note": ""},
            {"id": "F2", "file": "nope.md", "line": "1", "claim": "x", "truth": "DT01", "found_by": "a", "status": "routed", "note": ""},
        ]
        why = [w for _, w in truth.register_problems(reg, truths, root=tmp)]
        for want in ("duplicate id", "unknown truth DT99", "status must be", "names who found it",
                     "says why or where", "doesn't exist"):
            ok(any(want in w for w in why), "register refuses: %s" % want)
    finally:
        shutil.rmtree(tmp)


def test_scope():
    files = ["README.md", "pages/derpish.md", "evidence/a.md", "modules/x/README.md", "modules/x/findings/y.md",
             "docs/22-the-story-so-far.md", "kernel/x.py"]
    scope = [{"glob": g} for g in ("README.md", "pages/*.md", "docs/*.md", "modules/*/README.md", "**/*.md")]
    frozen = [{"glob": g} for g in ("evidence/**", "**/findings/**", "docs/22-the-story-so-far.md")]
    got = truth.in_scope(files, scope, frozen)
    ok(got == ["README.md", "modules/x/README.md", "pages/derpish.md"], "scope keeps docs and skips frozen records: %s" % got)


def test_anchors_and_quotes():
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "docs"))
        with open(os.path.join(tmp, "docs", "a.md"), "w", encoding="utf-8") as f:
            f.write("# Title\n\n## A second lens: a curation-first perspective\n\n## Same\n\n## Same\n\n```\n# not a heading\n<a id=\"fenced-id\"></a>\n```\n")
        with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8") as f:
            f.write("[ok](docs/a.md#a-second-lens-a-curation-first-perspective) [dup](docs/a.md#same-1)\n"
                    "[old](docs/a.md#a-second-lens-the-timeline-where-curation-won) [fenced](docs/a.md#not-a-heading)"
                    " [fencedid](docs/a.md#fenced-id)\n")
        bad = [t for _, _, t in truth.anchor_problems(["README.md"], root=tmp)]
        ok(bad == ["docs/a.md#a-second-lens-the-timeline-where-curation-won", "docs/a.md#not-a-heading", "docs/a.md#fenced-id"],
           "anchors: real and repeated headings pass, a renamed or fenced one fails (%s)" % bad)
        with open(os.path.join(tmp, "docs", "c.md"), "w", encoding="utf-8") as f:
            f.write("[up](../docs/a.md#same) [root](/docs/a.md#title) [gone](gone.md#x) [rootbad](/docs/a.md#nope)\n"
                    "```\n[example](a.md#made-up)\n```\n")
        bad = [t for _, _, t in truth.anchor_problems(["docs/c.md"], root=tmp)]
        ok(bad == ["docs/gone.md#x (no such file)", "docs/a.md#nope"],
           "anchors: forward slashes everywhere, root paths followed, a missing file fails, fenced examples skipped (%s)" % bad)
        write(os.path.join(tmp, "counts.csv"), ["tests", "checks"], [["88", "402"]])
        with open(os.path.join(tmp, "docs", "b.md"), "w", encoding="utf-8") as f:
            f.write("It runs 42 tests and 1,402 checks.\n")
        q = [{"id": "Q", "file": "docs/b.md", "pattern": "runs ([0-9,]+) tests and ([0-9,]+) checks",
              "source": "counts.csv", "columns": "tests|checks"}]
        why = [w for _, w in truth.quote_problems(q, root=tmp)]
        ok(len(why) == 2 and "tests 42" in why[0], "quotes: a number that drifted from its row fails (%s)" % why)
        write(os.path.join(tmp, "counts.csv"), ["tests", "checks"], [["88", "1402"]])
        ok(truth.sync_quotes(q, root=tmp) == ["docs/b.md"] and not truth.quote_problems(q, root=tmp)
           and "runs 88 tests and 1,402 checks" in open(os.path.join(tmp, "docs", "b.md"), encoding="utf-8").read(),
           "quotes: --sync rewrites a drifted number to its row")
        write(os.path.join(tmp, "counts.csv"), ["tests", "checks"], [["88", "402"]])
        with open(os.path.join(tmp, "docs", "b.md"), "w", encoding="utf-8") as f:
            f.write("It runs 88 tests and 402 checks.\n")
        ok(not truth.quote_problems(q, root=tmp), "quotes: a number equal to its row passes")
        q[0]["columns"] = "tests|checks|mutations"
        why = [w for _, w in truth.quote_problems(q, root=tmp)]
        ok(len(why) == 1 and "columns name 3" in why[0], "quotes: a pattern and columns that don't line up fail (%s)" % why)
    finally:
        shutil.rmtree(tmp)


def test_headlines():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "E.md"), "w", encoding="utf-8") as f:
            f.write("# E\n\n## Scale\n\nIt admitted 992,506 rows in about nine seconds.\n")
        rules = [{"key": "min_gap", "value": "2"}, {"key": "max_gap", "value": "1000"}]
        base = {"id": "H", "headline": "Admits a million rows in under a minute.", "direction": "lower", "floor": "60",
                "measured": "9", "receipt": "E.md#scale", "measured_text": "992,506 rows in about nine seconds"}
        ok(not truth.headline_problems([base], rules, root=tmp), "headlines: a floor beaten 6x with a live receipt passes")
        for change, want, what in (
                ({"floor": "5"}, "overclaims", "a floor the measured figure doesn't beat fails"),
                ({"floor": "12"}, "min_gap", "a gap under two times isn't an underclaim"),
                ({"floor": "60000"}, "max_gap", "a floor so low it stops describing the work fails"),
                ({"direction": "higher", "floor": "100", "measured": "171", "headline": "Catches 171 breaks."}, "quotes the measured", "a headline that quotes the measured figure fails"),
                ({"measured_text": "a million rows in three seconds"}, "no longer says", "a receipt that stopped saying the figure fails"),
                ({"receipt": "E.md#gone"}, "no heading", "a receipt heading that moved fails")):
            h = dict(base, **change)
            why = [w for _, w in truth.headline_problems([h], rules, root=tmp)]
            ok(any(want in w for w in why), "headlines: %s (%s)" % (what, why))
    finally:
        shutil.rmtree(tmp)


def test_live_tree():
    try:
        subprocess.run(["git", "rev-parse"], cwd=truth.ROOT, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        ok(True, "live tree skipped: not a git checkout")
        return
    ok(truth.check() == 0, "the repository's docs agree with the truth rows")


def test_process_quotes():
    quotes = truth.rows("quotes.csv")
    for qid in ("Q11", "Q12", "Q13"):
        matches = [q for q in quotes if q["id"] == qid]
        ok(len(matches) == 1, qid + " registered")
        if not matches:
            continue
        q = matches[0]
        ok(not truth.quote_problems(matches), qid + " matches the snapshot")
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("source", "file"):
                path = os.path.join(tmp, q[key])
                os.makedirs(os.path.dirname(path), exist_ok=True)
                shutil.copyfile(os.path.join(truth.ROOT, q[key]), path)
            with open(path, encoding="utf-8") as f:
                doc = f.read()
            hit = re.search(q["pattern"], doc)
            for i in range(1, len(hit.groups()) + 1):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(doc[:hit.start(i)] + "99999" + doc[hit.end(i):])
                ok(bool(truth.quote_problems(matches, tmp)), "%s catches group %d drift" % (qid, i))


if __name__ == "__main__":
    for t in (test_patterns, test_unlink, test_ties_and_register, test_scope, test_anchors_and_quotes, test_process_quotes, test_headlines, test_live_tree):
        t()
    failed = sum(1 for good, _ in RESULTS if not good)
    print("%d checks, %d failed" % (len(RESULTS), failed))
    sys.exit(1 if failed else 0)
