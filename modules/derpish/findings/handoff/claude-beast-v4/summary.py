# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""python summary.py : writes summary.csv (per model), words.csv (per High word) and landed.csv (each open reply that
counted by running rather than by shape). Scores are model_read.py's own. `lucky` marks a reply that matches on its one
small table but not on 200 random ones: right by chance there. `unlisted` marks one that uses a word the prompt's list
does not have, such as the High word itself. open_sound leaves both out."""
import collections, contextlib, csv, glob, io, os, random, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(H), os.path.dirname(os.path.dirname(os.path.dirname(H)))]
import derpish as dl  # noqa: E402
import model_read as m  # noqa: E402

T = dl.Language()
P = {p["id"]: p for p in m.prompts(T)}
LISTED = {a for a, _ in m._plain_words(T)}
R = [r for f in sorted(glob.glob(os.path.join(H, "replies-*.csv"))) for r in csv.DictReader(open(f, encoding="utf-8"))]


def key(p):
    return [("#%d" % i, x.split("(")[0], [a.strip() for a in x.split("(", 1)[1].rstrip(")").split("; ")]) for i, x in enumerate(p["want"].split(" / "), 1)]


def always(got, exp):
    rnd, data, progs = random.Random(1), dict(m.DATA), dict(m.PROGRAMS)
    try:
        for _ in range(200):
            for n in m.DATA:
                m.DATA[n] = [rnd.randint(1, 9) for _ in range(rnd.randint(1, 8))]
            for n in m.PROGRAMS:
                t = [rnd.randint(0, 1 if isinstance(progs[n](1), bool) else 3) for _ in range(10)]
                m.PROGRAMS[n] = (lambda t, b: lambda x: bool(t[x]) if b else t[x])(t, isinstance(progs[n](1), bool))
            a, b = m._run(T, got), m._run(T, exp)
            if b is not None and a != b:
                return False
        return True
    finally:
        m.DATA.update(data); m.PROGRAMS.update(progs)


def write(name, rows):
    with open(os.path.join(H, name), "w", newline="", encoding="utf-8") as o:
        w = csv.DictWriter(o, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)


def main():
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "all.csv")
        with open(f, "w", newline="", encoding="utf-8") as o:
            w = csv.DictWriter(o, ["model", "id", "form", "reply"], lineterminator="\n"); w.writeheader(); w.writerows(R)
        with contextlib.redirect_stdout(io.StringIO()):
            S = m.score(T, f)
    M, W = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for (a, h), (x, y) in S.items():
        form = "choice" if a.endswith("/choice") else "open"
        for C in (M[a.replace("/choice", "")], W[h]):
            C[form + "_right"] += x; C[form + "_total"] += y
    ran = []
    for r in R:
        p = P[r["id"]]
        if r["form"] != "open" or not p["prompt"]:
            continue
        got, exp = m._parse_reply(r["reply"]), key(p)
        if m._shape(got) == m._shape(exp):
            M[r["model"]]["same_shape"] += 1; M[r["model"]]["open_sound"] += 1; continue
        a = m._run(T, got)
        if a is not None:
            M[r["model"]]["ran"] += 1
            if a == m._run(T, exp):
                ok = always(got, exp); far = [w for _, w, _ in got if w not in LISTED]
                M[r["model"]]["by_running"] += 1; M[r["model"]]["lucky"] += not ok; M[r["model"]]["unlisted"] += bool(far)
                M[r["model"]]["open_sound"] += ok and not far
                ran.append({"model": r["model"], "id": r["id"], "line": p["line"], "key": p["want"], "reply": r["reply"].replace("\n", " / "), "lucky": "" if ok else "yes", "unlisted": "|".join(far)})
    cols = ["open_right", "open_total", "same_shape", "by_running", "lucky", "unlisted", "open_sound", "choice_right", "choice_total"]
    out = [{"model": a, **{c: M[a][c] for c in cols}} for a in sorted(M, key=lambda a: (-M[a]["choice_right"], a))]
    write("summary.csv", out)
    words = [{"word": h, **{c: W[h][c] for c in ("open_right", "open_total", "choice_right", "choice_total")}} for h in sorted(W, key=lambda h: (W[h]["choice_right"], h))]
    write("words.csv", words)
    if ran:
        write("landed.csv", ran)
    for rows in (out, words, ran):
        for r in rows:
            print(*r.values(), sep=" | ")
        print()


main()