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
import unittest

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
        q[0]["columns"] = "tests|checks|checks"
        why = [w for _, w in truth.quote_problems(q, root=tmp)]
        ok(len(why) == 1 and "columns name 3" in why[0], "quotes: a pattern and columns that don't line up fail (%s)" % why)
    finally:
        shutil.rmtree(tmp)


def test_p71_audit():
    """Antigravity's 2026-12-29 audit (DT-01, DT-02): each vector reproduced here first."""
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "docs"))
        write(os.path.join(tmp, "counts.csv"), ["tests", "checks", "mutations"], [["88", "402", "150"]])
        doc = os.path.join(tmp, "docs", "e.md")
        with open(doc, "w", encoding="utf-8") as f:
            f.write("88 tests and 402 checks, 171 of 171 deliberate breaks.\n")
        # DT-01a: a number in the pattern that isn't captured is a row problem, never synced past.
        loose = [{"id": "Q", "file": "docs/e.md", "pattern": "([0-9,]+) tests and ([0-9,]+) checks, ([0-9,]+) of [0-9,]+ deliberate",
                  "source": "counts.csv", "columns": "tests|checks|mutations"}]
        why = [w for _, w in truth.quote_problems(loose, root=tmp)]
        ok(any("not captured" in w for w in why), "DT-01a: a quote pattern with an uncaptured number fails (%s)" % why)
        tight = [dict(loose[0], pattern="([0-9,]+) tests and ([0-9,]+) checks, ([0-9,]+) of ([0-9,]+) deliberate",
                      columns="tests|checks|mutations|mutations")]
        truth.sync_quotes(tight, root=tmp)
        ok("150 of 150 deliberate" in open(doc, encoding="utf-8").read() and not truth.quote_problems(tight, root=tmp),
           "DT-01a: both halves of 'N of M' are synced from the row")
        # DT-01b: a column the source doesn't have fails; sync refuses rather than erase the number.
        typo = [dict(tight[0], columns="tests|chekcs|mutations|mutations")]
        why = [w for _, w in truth.quote_problems(typo, root=tmp)]
        ok(any("chekcs" in w and "no column" in w for w in why), "DT-01b: an unknown quote column fails (%s)" % why)
        before = open(doc, encoding="utf-8").read()
        try:
            truth.sync_quotes(typo, root=tmp)
            refused = False
        except ValueError:
            refused = True
        ok(refused and open(doc, encoding="utf-8").read() == before, "DT-01b: --sync refuses an unknown column and changes nothing")
        # DT-01c: a claim wrapped across two lines is still caught; a DT14 pattern needs its number group.
        with open(os.path.join(tmp, "docs", "w.md"), "w", encoding="utf-8") as f:
            f.write("We said SQLite is the\nstore engine back then.\n\nSQLite is the\n\nstore engine.\n")
        pat = [{"id": "P", "truth": "DT06", "status": "enforced", "pattern": r"SQLite is the store engine"}]
        hits = [(n, txt) for _, _, n, txt in truth.pattern_hits(["docs/w.md"], pat, set(), root=tmp)]
        ok(hits == [(1, "SQLite is the store engine")], "DT-01c: a wrapped claim is caught once, not across a blank line (%s)" % hits)
        nogroup = [{"id": "P", "truth": "DT14", "status": "enforced", "pattern": "pull/[0-9]+"}]
        why = [w for _, w in truth.pattern_problems(nogroup, [{"id": "DT14"}])]
        ok(any("group" in w for w in why), "DT-01c: a DT14 pattern without a number group is a row problem (%s)" % why)
        url = "https://github.com/Free-William/Derpybase/pull/"
        # Codex's recheck (143-CD-1..3): bracketed \\d is a number too; paragraphs, not line pairs; URLs keep prose.
        with open(doc, "w", encoding="utf-8") as f:
            f.write("88 of 22 breaks\n")
        sneaky = [dict(tight[0], pattern=r"([0-9]+) of [\d,]+ breaks", columns="tests")]
        ok(any("not captured" in w for _, w in truth.quote_problems(sneaky, root=tmp)), "143-CD-1: [\\d,]+ outside a group is uncaptured")
        for spelled in ("[0123456789]+", "[1-9][0-8]*", "[,0-9]+"):
            q2 = [dict(sneaky[0], pattern="([0-9]+) of %s breaks" % spelled)]
            ok(any("not captured" in w for _, w in truth.quote_problems(q2, root=tmp)), "143-CD-1: %s outside a group is uncaptured" % spelled)
        ok(truth.uncaptured(r"([0-9,]+) checks[^)]*\(([0-9]+)\)") == 0, "143-CD-1: a negated punctuation class is not a number")
        try:
            truth.sync_quotes(sneaky, root=tmp)
            refused = False
        except ValueError:
            refused = True
        ok(refused and open(doc, encoding="utf-8").read() == "88 of 22 breaks\n", "143-CD-1: --sync refuses it and writes nothing")
        p8 = [p for p in truth.rows("patterns.csv") if p["id"] in ("P07", "P08")]
        with open(os.path.join(tmp, "docs", "w3.md"), "w", encoding="utf-8") as f:
            f.write("SQLite is\nthe store\nengine here.\n\ndata first, code\nlast,\nnever code alone\n\n- SQLite is the\n- store engine\n")
        hits = [(p["id"], n) for p, _, n, _ in truth.pattern_hits(["docs/w3.md"], p8, set(), root=tmp)]
        ok(hits == [("P07", 1)], "143-CD-2: a claim over three lines is caught once; current wording and list items aren't flagged (%s)" % hits)
        got = truth.unlink("See %s511/files. Next. See <%s512#discussion_r9>." % (url, url))
        ok(got == "See PR 511. Next. See <PR 512>.", "143-CD-3: an unlinked URL keeps the prose around it (%s)" % got)
        # DT-02a: ties name real columns, stay inside the repository, and a bad selector is a problem, not a crash.
        write(os.path.join(tmp, "r.csv"), ["voice", "layer"], [["little", "derpish"]])
        write(os.path.join(os.path.dirname(tmp), "outside-%s.csv" % os.path.basename(tmp)), ["voice"], [["x"]])
        ties = [
            {"id": "A", "rows": "r.csv", "where": "", "expect": "layr!~high"},
            {"id": "B", "rows": "../outside-%s.csv" % os.path.basename(tmp), "where": "", "expect": "voice=x"},
            {"id": "C", "rows": "r.csv", "where": "voice", "expect": "layer=derpish"},
            {"id": "D", "rows": "r.csv", "where": "vocie=little", "expect": "layer=derpish"},
        ]
        bad = {i for i, _ in truth.tie_problems(ties, root=tmp)}
        ok(bad == {"A", "B", "C", "D"}, "DT-02a: unknown columns, paths outside the repository and bad selectors fail (%s)" % sorted(bad))
        q = [dict(tight[0], file="../outside-%s.csv" % os.path.basename(tmp))]
        ok(any("outside" in w for _, w in truth.quote_problems(q, root=tmp)), "DT-02a: a quote outside the repository fails")
        # DT-02b: Windows paths are in scope; every old pull link form becomes plain text.
        ok(truth.in_scope(["docs\\a.md", "pages\\b.md"], [{"glob": "docs/*.md"}, {"glob": "pages/*.md"}], []) == ["docs/a.md", "pages/b.md"],
           "DT-02b: backslash paths are matched as forward-slash paths")
        got = truth.unlink("[diff](%s511/files) [c](%s512#issuecomment-1) [h](%s513) %s514/files" % (url, url, url.replace("https", "http"), url))
        ok(got == "diff (PR 511) c (PR 512) h (PR 513) PR 514", "DT-02b: suffixed and http pull links unlink cleanly (%s)" % got)
        # DT-02c: inline code and ~~~ fences are examples; ids are unique; ties name a real truth.
        with open(os.path.join(tmp, "docs", "f.md"), "w", encoding="utf-8") as f:
            f.write("Write `[x](missing.md#y)` like so.\n~~~\n[x](missing2.md#z)\n~~~\n````\n```\n[x](missing3.md#q)\n````\n")
        bad = [t for _, _, t in truth.anchor_problems(["docs/f.md"], root=tmp)]
        ok(bad == [], "DT-02c: inline code, ~~~ fences and longer fences are skipped (%s)" % bad)
        dup = [{"id": "DT01", "topic": "a", "truth": "b", "decided": "c", "source": "d"}] * 2
        ok(any("duplicate" in w for _, w in truth.truth_problems(dup)), "DT-02c: duplicate truth ids fail")
        ok(any("duplicate" in w for _, w in truth.pattern_problems([pat[0], pat[0]], [{"id": "DT06"}])), "DT-02c: duplicate pattern ids fail")
        ties = [{"id": "T", "truth": "DT99", "rows": "r.csv", "where": "", "expect": "voice=little"}] * 2
        why = [w for _, w in truth.tie_problems(ties, root=tmp, truths=[{"id": "DT01"}])]
        ok(any("duplicate" in w for w in why) and any("DT99" in w for w in why), "DT-02c: ties need unique ids and a real truth (%s)" % why)
        ok(any("duplicate" in w for _, w in truth.quote_problems([tight[0], tight[0]], root=tmp)), "DT-02c: duplicate quote ids fail")
    finally:
        shutil.rmtree(tmp)
        try:
            os.remove(os.path.join(os.path.dirname(tmp), "outside-%s.csv" % os.path.basename(tmp)))
        except OSError:
            pass


def test_live_tree():
    try:
        subprocess.run(["git", "rev-parse"], cwd=truth.ROOT, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        ok(True, "live tree skipped: not a git checkout")
        return
    ok(truth.check() == 0, "the repository's docs agree with the truth rows")


ALL = (test_patterns, test_unlink, test_ties_and_register, test_scope, test_anchors_and_quotes, test_p71_audit, test_live_tree)


class TruthSuite(unittest.TestCase):
    """So python -m unittest runs the same checks the script does."""
    def test_all(self):
        RESULTS.clear()
        for t in ALL:
            t()
        self.assertEqual([w for good, w in RESULTS if not good], [])


if __name__ == "__main__":
    for t in ALL:
        t()
    failed = sum(1 for good, _ in RESULTS if not good)
    print("%d checks, %d failed" % (len(RESULTS), failed))
    sys.exit(1 if failed else 0)
