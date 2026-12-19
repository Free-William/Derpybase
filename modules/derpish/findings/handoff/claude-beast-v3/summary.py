# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""python summary.py > summary.csv : right and total per model and form, scored by model_read.py's own rule, plus a
strict reading of the choice form (the reply starts with its letter), since the rule reads the word "a" as answer A."""
import collections, contextlib, csv, glob, io, os, re, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(H), os.path.dirname(os.path.dirname(os.path.dirname(H)))]
import derpish as dl  # noqa: E402
import model_read as m  # noqa: E402


def main():
    T = dl.Language()
    P = {p["id"]: p for p in m.prompts(T)}
    R = [r for f in sorted(glob.glob(os.path.join(H, "replies-*.csv"))) for r in csv.DictReader(open(f, encoding="utf-8"))]
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "all.csv")
        with open(f, "w", newline="", encoding="utf-8") as o:
            w = csv.DictWriter(o, ["model", "id", "form", "reply"], lineterminator="\n"); w.writeheader(); w.writerows(R)
        with contextlib.redirect_stdout(io.StringIO()):
            S = m.score(T, f)
    t = collections.defaultdict(lambda: [0, 0])
    for (a, _), (x, y) in S.items():
        t[a][0] += x; t[a][1] += y
    strict, letters, empty = collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
    for r in R:
        empty[r["model"], r["form"]] += not r["reply"].strip()
        if r["form"] == "choice":
            g = re.match(r"\W*(?:answer\W+)?([A-D])\b(?!\w)", r["reply"].strip(), re.I)
            strict[r["model"]] += bool(g) and g.group(1).upper() == P[r["id"]]["choice_answer"]
            letters[r["model"]][g.group(1).upper() if g else "-"] += 1
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["model", "open_right", "open_total", "choice_right", "choice_total", "choice_right_strict", "letters_picked", "empty_replies"])
    for a in sorted({r["model"] for r in R}, key=lambda a: -t[a + "/choice"][0]):
        w.writerow([a, *t[a], *t[a + "/choice"], strict[a], " ".join("%s%d" % k for k in sorted(letters[a].items())), empty[a, "open"] + empty[a, "choice"]])


main()