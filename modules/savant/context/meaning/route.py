# SPDX-License-Identifier: Apache-2.0
"""A context router that reads meaning, not words (fork, 2026-12-30). Blind set 2 showed that hand-written cues find
the right package for only 6 of 25 fresh one-pack asks, so this tries word vectors instead.

Each context package is described by text it already holds: its title, its cue rows, the meanings of its Derpish
terms, and what its samples and references are about. The router turns each word into a vector (spaCy's
en_core_web_md: 20,000 words, 300 numbers each, MIT licence; an optional install, never needed by the core) and
scores a package by how close the ask's mean word vector comes to the package's (cosine). The detectors still go first: the router
is asked only when they are silent, because they are cheap and rarely route a no-pack ask (3 of 32 on blind sets 1 to 4).

The router only proposes rows (ask, package, score, origin meaning-router, status proposed). Its settings are rows in
../rows/settings.csv (route_*). Picks for each ask file go to ../out/route-<file>.csv.

  python route.py build              package word lists -> pack-words.csv (rows: package, word, weight)
  python route.py score asks.csv     detectors, router alone, detectors then router
  python route.py sweep              settings sweep on blind set 1 and our own asks only -> sweep.csv
"""
import collections
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import context as C  # noqa: E402

_NLP = None


def nlp():
    global _NLP
    if _NLP is None:
        import spacy  # optional: pip install spacy and the en_core_web_md wheel from spaCy's GitHub releases
        _NLP = spacy.load("en_core_web_md", disable=["parser", "ner", "tagger", "lemmatizer", "attribute_ruler"])
    return _NLP


def words(text):
    """Content words that have a vector, lower case, no stop words."""
    return [t.lower_ for t in nlp()(text) if t.is_alpha and not t.is_stop and t.has_vector and len(t) > 2]


def package_text(name):
    """Everything the package already says about itself, except cue rows written from blind set 1's misses."""
    info = C.package(name)
    parts = [info.get("title", "")]
    parts += [r["text"] for r in C.read(os.path.join(C.CONTEXTS, name, "detect.csv"))
              if r["kind"] == "cue" and "blind set 1" not in r.get("origin", "")]
    parts += [r["about"] for r in C.read(os.path.join(C.CONTEXTS, name, "samples.csv")) if r.get("about")]
    parts += [r["why"] for r in C.read(os.path.join(C.CONTEXTS, name, "references.csv")) if r.get("why") != "gap"]
    d = info.get("derpish")
    if d:
        for f in ("terms.csv", "scopes.csv"):
            p = os.path.join(C.PACKS, d, f)
            if os.path.exists(p):
                parts += [" ".join(v for k, v in r.items() if k in ("term", "means", "says")) for r in C.read(p)]
    return " . ".join(parts)


def build():
    """pack-words.csv: each package's words, weighted by how rare the word is across packages (idf)."""
    bags = {p: collections.Counter(words(package_text(p))) for p in sorted(os.listdir(C.CONTEXTS))}
    df = collections.Counter(w for b in bags.values() for w in b)
    n = len(bags)
    rows = [{"package": p, "word": w, "weight": "%.3f" % math.log(n / df[w])} for p, b in bags.items()
            for w in sorted(b) if df[w] < n]
    C.write(os.path.join(HERE, "pack-words.csv"), rows, ["package", "word", "weight"])
    return rows


def load_words():
    out = collections.defaultdict(dict)
    for r in C.read(os.path.join(HERE, "pack-words.csv")):
        out[r["package"]][r["word"]] = float(r["weight"])
    return out


_VEC = {}


def vec(w):
    if w not in _VEC:
        import numpy as np
        v = nlp().vocab[w].vector
        nrm = float(np.linalg.norm(v))
        _VEC[w] = v / nrm if nrm else None
    return _VEC[w]


def pack_matrix(packs):
    import numpy as np
    out = {}
    for p, ws in packs.items():
        keep = [(w, wt) for w, wt in ws.items() if vec(w) is not None]
        if keep:
            out[p] = (np.stack([vec(w) for w, _ in keep]), np.array([wt for _, wt in keep]))
    return out


def centroids(mats):
    """Each package as one direction: the rarity-weighted mean of its words' vectors."""
    import numpy as np
    out = {}
    for p, (M, wt) in mats.items():
        v = (M * wt[:, None]).sum(axis=0)
        out[p] = v / np.linalg.norm(v)
    return out


def scores(ask, cents, _top_words=None):
    """Cosine between the ask's mean word vector and each package's centroid. [(score, package)] best first.
    (First tried: each ask word's best match inside the package, averaged over the best few. It ranked the right
    package first for 7 of 25 one-pack asks on blind set 1, against 15 for this; kept here as data.)"""
    import numpy as np
    aw = [vec(w) for w in dict.fromkeys(words(ask)) if vec(w) is not None]
    if not aw:
        return []
    v = np.mean(aw, axis=0)
    v = v / np.linalg.norm(v)
    return sorted(((float(c @ v), p) for p, c in cents.items()), reverse=True)


def pick(ranked, floor, margin, band):
    if not ranked or ranked[0][0] < floor or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < margin):
        return set()
    return {p for s, p in ranked if s >= ranked[0][0] - band}


def setting(k):
    return float(C.setting(k))


def fresh_detectors():
    """The detectors without the cue rows written from blind set 1's misses, so tuning sees cue coverage as it is on
    fresh wording (on blind set 2 those rows changed nothing)."""
    return {p: [r for r in rows if "blind set 1" not in r.get("origin", "")] for p, rows in C.detectors().items()}


def run(path, mats=None, floor=None, margin=None, band=None, top=None, dets=None):
    mats = mats or centroids(pack_matrix(load_words()))
    floor = setting("route_floor") if floor is None else floor
    margin = setting("route_margin") if margin is None else margin
    band = setting("route_band") if band is None else band
    dets = C.detectors() if dets is None else dets
    rows = []
    for a in C.read(path):
        truth = set() if a["needs"] in ("none", "") else set(a["needs"].replace(",", " ").split())
        det = C.as_derpish(C.detect_pick(a["ask"], a.get("role") or None, dets))
        ranked = scores(a["ask"], mats, top)
        routed = C.as_derpish(pick(ranked, floor, margin, band))
        both = det or routed
        rows.append({"id": a["id"], "needs": " ".join(sorted(truth)) or "none",
                     "detectors": " ".join(sorted(det)) or "none", "router": " ".join(sorted(routed)) or "none",
                     "detectors_then_router": " ".join(sorted(both)) or "none",
                     "top": "%s %.3f" % (ranked[0][1], ranked[0][0]) if ranked else "",
                     "origin": "meaning-router", "status": "proposed"})
    return rows


def tally(rows, arm):
    s = [r for r in rows if r["needs"] != "none" and " " not in r["needs"]]
    pr = [r for r in rows if " " in r["needs"]]
    n = [r for r in rows if r["needs"] == "none"]
    return {"right": sum(r[arm] == r["needs"] for r in rows), "of": len(rows),
            "one": sum(r[arm] == r["needs"] for r in s), "one_of": len(s),
            "two": sum(r[arm] == r["needs"] for r in pr), "two_of": len(pr),
            "none": sum(r[arm] == "none" for r in n), "none_of": len(n)}


TUNE = ("asks-antigravity.csv", "asks.csv")  # blind set 1 and our own: the only sets settings may be chosen on


def sweep():
    mats = centroids(pack_matrix(load_words()))
    dets = fresh_detectors()
    out = []
    for top in (0,):
        for floor in (0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65):
            for margin in (0, 0.01, 0.02, 0.03, 0.05, 0.08):
                for band in (0, 0.02):
                    tot = 0
                    row = {"top_words": top, "floor": floor, "margin": margin, "band": band}
                    for f in TUNE:
                        rows = run(os.path.join(C.HERE, "trials", "dialect", f), mats, floor, margin, band, top, dets)
                        t, solo = tally(rows, "detectors_then_router"), tally(rows, "router")
                        row[f] = t["right"]
                        row[f + " router alone"] = solo["right"]
                        tot += t["right"]
                    row["total"] = tot
                    out.append(row)
    out.sort(key=lambda r: (-r["total"], -r["floor"], r["band"]))
    C.write(os.path.join(HERE, "sweep.csv"), out, ["top_words", "floor", "margin", "band"] + [x for f in TUNE for x in (f, f + " router alone")] + ["total"])
    return out


def main(argv):
    cmd = argv[0] if argv else "build"
    if cmd == "build":
        print("%d package-word rows -> pack-words.csv" % len(build()))
    elif cmd == "sweep":
        for r in sweep()[:8]:
            print(r)
    elif cmd == "score":
        rows = run(argv[1])
        name = os.path.splitext(os.path.basename(argv[1]))[0].replace("asks", "route", 1)
        C.write(os.path.join(C.OUT, name + ".csv"), rows, list(rows[0]))
        for arm in ("detectors", "router", "detectors_then_router"):
            t = tally(rows, arm)
            print("%-22s %d/%d  one-pack %d/%d  two-pack %d/%d  no-pack %d/%d" % (
                arm, t["right"], t["of"], t["one"], t["one_of"], t["two"], t["two_of"], t["none"], t["none_of"]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
