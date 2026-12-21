# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Questions in plain words -> a view spec, as rows (EXPERIMENT).

"Top 5 billing providers by paid amount" -> measure measure:fct_claim.paid, by column:dim_provider.provider_name,
top 5. It only ever names fields the layer has, because it picks from them; when no field fits well enough it
refuses, and a refusal is counted as right when the question can't be answered from the layer.

The model: two logistic regressions over (question, field) pairs, one for the measure slot and one for the by slot,
on named features (how much of the field's caption the question covers, whether it sits after 'by' or 'top N', its
kind...), plus a refusal threshold learned on held-back practice questions. Filters come from values: a phrase
that is one of a dimension's values. Cue words and templates are rows (qwords.csv, templates.csv). Weights go to
question_weights.csv.

  python questions/questions.py train CORPUS.jsonl
  python questions/questions.py ask LAYER.json "top 5 billing providers by paid amount"
"""
import argparse
import csv
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import savant  # noqa: E402

QW = {}
for r in csv.DictReader(open(os.path.join(HERE, "qwords.csv"), encoding="utf-8")):
    QW[r["word"]] = r["role"]
TEMPLATES = list(csv.DictReader(open(os.path.join(HERE, "templates.csv"), encoding="utf-8")))


STEMS = list(csv.DictReader(open(os.path.join(HERE, "stems.csv"), encoding="utf-8")))
SYN = {r["word"]: r["means"] for r in csv.DictReader(open(os.path.join(HERE, "synonyms.csv"), encoding="utf-8"))}


def toks(s):
    s = re.sub(r"(\d),(\d{3})\b", r"\1\2", s.lower().replace("'s", ""))       # 1,000 -> 1000
    return [stem(w) for w in re.findall(r"[a-z0-9]+", s)]


def stem(w):
    """Suffix rules are rows (stems.csv); synonyms are rows (synonyms.csv), applied before stemming."""
    w = SYN.get(w, w)
    for r in STEMS:
        suf = r["suffix"]
        if w.endswith(suf) and len(w) - len(suf) >= int(r["min_stem"]):
            if suf == "s" and (w.endswith("ss") or w.endswith("us") or w.endswith("is")):
                continue
            return w[:len(w) - len(suf)] + r["replace"]
    return w


def content(s):
    """A caption's content words: no parenthetical, no stop or cue words."""
    s = re.sub(r"\([^)]*\)", " ", s)
    return [t for t in toks(s) if QW.get(t) not in ("stop", "agg") and not t.isdigit()]


# ------------------------------------------------------------------------------------------------ layers

def layer_from_truth(wh):
    """A practice warehouse's layer: measures and dimensions with captions and a value sample."""
    tm = savant.truth_map(wh)
    vals = {"column:%s.%s" % (t["name"], c["name"]): c["values"] for t in wh["tables"] for c in t["columns"]}
    fields = []
    for s, a in tm.items():
        if not s.startswith("column:") or "caption" not in a:
            continue
        if a.get("role") == "measure":
            fields.append({"subject": s, "kind": "measure", "caption": a["caption"],
                           "description": a.get("description", "")})
        elif a.get("role") in ("dimension", "key") and a.get("hidden") != "true":
            fields.append({"subject": s, "kind": "dimension", "caption": a["caption"],
                           "description": a.get("description", ""), "values": sorted(set(vals.get(s, [])))[:60]})
    return {"fields": fields}


def layer_from_metadata(meta_csv, db):
    """Heronwood's layer as the team holds it: its measure objects and visible dimension columns, with values read
    from the warehouse."""
    import sqlite3
    by = {}
    for r in savant.read_csv(meta_csv):
        by.setdefault(r["subject"], {})[r["attr"]] = r["value"]
    con = sqlite3.connect(db)
    fields = []
    for s, a in by.items():
        if s.startswith("measure:") and a.get("caption"):
            fields.append({"subject": s, "kind": "measure", "caption": a["caption"],
                           "description": a.get("description", "")})
        elif s.startswith("column:") and a.get("caption") and a.get("hidden") != "true" and "summarize" not in a:
            t, c = s.split(":", 1)[1].split(".")
            try:
                v = [str(x[0]) for x in con.execute('select distinct "%s" from "%s" limit 60' % (c, t))]
            except Exception:
                v = []
            fields.append({"subject": s, "kind": "dimension", "caption": a["caption"], "values": v,
                           "description": a.get("description", "")})
    return {"fields": fields}


# ------------------------------------------------------------------------------------------------ features

def pair_features(q, f, slot):
    qt = toks(q)
    qs = set(qt)
    ct = content(f["caption"])
    f_ = {"bias": 1.0, "kind=" + f["kind"]: 1.0}
    if not ct:
        return f_
    hit = [t for t in ct if t in qs]
    near = [t for t in ct if t not in qs and len(t) >= 4 and any(len(w) >= 3 and (w[:4] == t[:4] or
            (t.startswith(w) or w.startswith(t))) for w in qs)]
    cov = len(hit) / len(ct)
    f_["cov=1"] = float(cov == 1)
    f_["cov>=.5"] = float(cov >= 0.5)
    f_["cov>0"] = float(cov > 0)
    f_["first_word_hit"] = float(ct[0] in qs)
    f_["near_cov>=.5"] = float((len(hit) + len(near)) / len(ct) >= 0.5)   # pay ~ paid, diagnoses ~ diagnosis
    f_["first_word_near"] = float(ct[0] in near)
    f_["one_word_caption"] = float(len(ct) == 1)
    # contiguous match of the caption's words in the question
    s = " ".join(qt)
    f_["phrase_in_question"] = float(" ".join(ct) in s)
    # where it sits: after a by-cue, or right after 'top N'
    pos = [i for i, t in enumerate(qt) if t in hit or any(len(t) >= 3 and (t[:4] == n[:4]) for n in near)]
    cues = [i for i, t in enumerate(qt) if QW.get(t) == "by_cue" and not (i + 1 < len(qt) and qt[i + 1].isdigit())]
    if pos and cues:
        f_["after_by"] = float(any(p > c for p in pos for c in cues))
        f_["before_by"] = float(all(p < min(cues) for p in pos))
    if pos and any(QW.get(t) == "top_cue" for t in qt):
        tops = [i for i, t in enumerate(qt) if QW.get(t) == "top_cue"]
        f_["right_after_top"] = float(any(0 < p - t <= 3 for p in pos for t in tops))
    f_["hits>=2"] = float(len(hit) >= 2)
    # the field's description: words a person may use instead of the caption ('Day of the week' for weekday)
    dt = [t for t in content(f.get("description", "")) if t not in ct]
    if dt:
        dh = [t for t in dt if t in qs]
        f_["desc_hit"] = float(bool(dh))
        f_["desc_hits>=2"] = float(len(dh) >= 2)
        f_["desc_hit&no_caption_hit"] = float(bool(dh) and not hit)
    f_["slot=" + slot + "&kind=" + f["kind"]] = 1.0
    return f_


def value_filter(q, layer):
    """(field, value) when the question names one of a dimension's values as a phrase, longest first."""
    ql = " " + " ".join(re.findall(r"[a-z0-9]+", q.lower())) + " "
    best = None
    for f in layer["fields"]:
        for v in f.get("values", []):
            vl = " ".join(re.findall(r"[a-z0-9]+", str(v).lower()))
            if len(vl) >= 3 and not vl.isdigit() and " %s " % vl in ql and (best is None or len(vl) > len(best[2])):
                best = (f["subject"], str(v), vl)
    return best


# ------------------------------------------------------------------------------------------------ practice questions

def practice(layer, rnd, foreign):
    ms = [f for f in layer["fields"] if f["kind"] == "measure"]
    ds = [f for f in layer["fields"] if f["kind"] == "dimension"]
    if not ms or not ds:
        return []
    out = []
    for t in TEMPLATES:
        for _ in range(2):
            m, d = rnd.choice(ms), rnd.choice(ds)
            spec = {"measure": m["subject"], "by": d["subject"], "filter": "", "top": ""}
            fill = {"agg": rnd.choice(["total", "", "the total", "sum of"]), "m": say_field(m, rnd),
                    "d": say_field(d, rnd), "n": str(rnd.randint(3, 10)), "x": rnd.choice(foreign)}
            if t["shape"] == "top":
                spec["top"] = fill["n"]
            if t["shape"] == "single":
                spec["by"] = ""
            if t["shape"] == "filter_by":
                others = [f for f in ds if f is not d and f.get("values")]
                if not others:
                    continue
                o = rnd.choice(others)
                v = rnd.choice(o["values"])
                if len(str(v)) < 3 or str(v).isdigit():
                    continue
                fill["v"] = str(v)
                spec["filter"] = "%s=%s" % (o["subject"], v)
            if t["shape"] == "refuse":
                spec = {"measure": "refuse", "by": "", "filter": "", "top": ""}
            q = re.sub(r"\s+", " ", t["template"].format(**{k: fill.get(k, "") for k in
                                                             ("agg", "m", "d", "n", "v", "x")})).strip()
            out.append({"question": q, "spec": spec, "shape": t["shape"]})
    return out


def say_field(f, rnd):
    """A field as people say it: usually its caption, sometimes a few words of its description."""
    d = [w for w in re.findall(r"[A-Za-z]+", f.get("description", "")) if QW.get(stem(w.lower())) not in ("stop", "agg")]
    if d and rnd.random() < 0.15:
        return " ".join(d[:rnd.randint(1, min(3, len(d)))]).lower()
    return say(f["caption"], rnd)


def say(caption, rnd):
    """How people say a caption: as written, lower case, without its parenthetical, often only its first word, and that
    word sometimes plural ('top 3 products' for Product name)."""
    c = re.sub(r"\s*\([^)]*\)", "", caption).strip()
    w = c.split()
    r = rnd.random()
    if r < 0.3 and len(w) > 1:
        return w[0].lower() + ("s" if rnd.random() < 0.5 and not w[0].lower().endswith("s") else "")
    return c.lower() if r < 0.8 else c


# ------------------------------------------------------------------------------------------------ model

class Asker:
    def __init__(self, model_dir=HERE):
        rows = savant.read_csv(os.path.join(model_dir, "question_weights.csv"))
        self.m = savant.Logit.from_rows([dict(r, model="m") for r in rows if r["model"] == "measure"], "m")
        self.d = savant.Logit.from_rows([dict(r, model="d") for r in rows if r["model"] == "by"], "d")
        th = {r["feature"]: float(r["weight"]) for r in rows if r["model"] == "threshold"}
        self.th_m, self.th_d = th.get("measure", 0.5), th.get("by", 0.5)

    def ask(self, layer, q):
        qs = set(toks(q))

        def used(f):        # the question words a field's caption or description accounts for
            return {t for t in content(f["caption"]) + content(f.get("description", "")) if t in qs}

        def best(model, kind, slot, taken=frozenset()):
            cands = []
            for f in layer["fields"]:
                if f["kind"] != kind:
                    continue
                u = used(f)
                if taken and u and u <= taken:      # the same words can't fill two slots ('count of species')
                    continue
                pf = pair_features(q, f, slot)
                cands.append((float(model.proba(pf)[model.labels.index("yes")]), f["subject"], pf))
            cands.sort(key=lambda x: -x[0])
            return cands[0] if cands else (0.0, "", {})
        pm, m, mf = best(self.m, "measure", "measure")
        spec = {"measure": "refuse", "by": "", "filter": "", "top": "", "why": ""}
        if pm < self.th_m:
            spec["why"] = "no measure fits (best %.2f)" % pm
            return spec
        spec["measure"] = m
        spec["why"] = "measure %.2f: %s" % (pm, self.m.why(mf, "yes"))
        flt = value_filter(q, layer)
        mcap = set(content(next(f["caption"] for f in layer["fields"] if f["subject"] == m)))
        if flt and not set(toks(flt[2])) <= mcap:   # 'paid' is a status value and the measure's own word
            spec["filter"] = "%s=%s" % (flt[0], flt[1])
        else:
            flt = None
        mfield = next(f for f in layer["fields"] if f["subject"] == m)
        taken = {t for t in content(mfield["caption"]) if t in qs}
        pd, d, df = best(self.d, "dimension", "by", frozenset(taken))
        if pd >= self.th_d and (not flt or d != flt[0]):
            spec["by"] = d
        mt = re.search(r"\b(?:top|which|the)?\s*(\d+)\b", q.lower())
        if mt and any(QW.get(t) == "top_cue" for t in toks(q)):
            spec["top"] = mt.group(1)
        return spec


def train(corpus, out=HERE, seed=0):
    rnd = random.Random(seed)
    foreign_words = sorted({r["caption"].lower() for r in savant.read_csv(os.path.join(HERE, "..", "vocab.csv"))
                            if r["role"] == "measure"})
    qs = []
    for wh in corpus:
        layer = layer_from_truth(wh)
        mine = {re.sub(r"\s*\([^)]*\)", "", f["caption"]).lower() for f in layer["fields"]}
        foreign = [w for w in foreign_words if w not in mine and not (set(w.split()) & set(" ".join(mine).split()))]
        qs += [(layer, x) for x in practice(layer, rnd, foreign or ["revenue"])]
    rnd.shuffle(qs)
    cut = len(qs) // 5
    val, fit = qs[:cut], qs[cut:]
    MX, My, DX, Dy = [], [], [], []
    for layer, x in fit:
        for f in layer["fields"]:
            if f["kind"] == "measure":
                MX.append(pair_features(x["question"], f, "measure"))
                My.append("yes" if x["spec"]["measure"] == f["subject"] else "no")
            else:
                DX.append(pair_features(x["question"], f, "by"))
                Dy.append("yes" if x["spec"]["by"] == f["subject"] else "no")
    m = savant.Logit(["yes", "no"]).fit(MX, My, epochs=400)
    d = savant.Logit(["yes", "no"]).fit(DX, Dy, epochs=400)
    rows = m.rows("measure") + d.rows("by")
    rows += [{"model": "threshold", "feature": "measure", "label": "yes", "weight": "0.50"},
             {"model": "threshold", "feature": "by", "label": "yes", "weight": "0.50"}]
    savant.write_csv(os.path.join(out, "question_weights.csv"), rows, ["model", "feature", "label", "weight"])
    # choose the refusal threshold on the held-back questions: best exact-spec accuracy
    a = Asker(out)
    best = (0, 0.5)
    for th in [x / 20 for x in range(2, 19)]:
        a.th_m = th
        ok = sum(exact(a.ask(layer, x["question"]), x["spec"]) for layer, x in val[:1500])
        if ok > best[0]:
            best = (ok, th)
    rows[-2]["weight"] = "%.2f" % best[1]
    a.th_m = best[1]
    # and the 'by' threshold the same way (it was fixed at 0.50, which dropped a short caption after 'top N')
    best_d = (0, 0.5)
    for th in [x / 20 for x in range(1, 19)]:
        a.th_d = th
        ok = sum(exact(a.ask(layer, x["question"]), x["spec"]) for layer, x in val[:1500])
        if ok > best_d[0]:
            best_d = (ok, th)
    rows[-1]["weight"] = "%.2f" % best_d[1]
    savant.write_csv(os.path.join(out, "question_weights.csv"), rows, ["model", "feature", "label", "weight"])
    return {"questions": len(fit), "weights": len(rows), "refuse_threshold": best[1], "by_threshold": best_d[1],
            "held_back_exact": best_d[0] / min(1500, len(val))}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("exact()", "code/fork/modules/savant/questions/questions")
def exact(got, want):
    if want["measure"] == "refuse":
        return got["measure"] == "refuse"
    return all(str(got.get(k, "")) == str(want.get(k, "")) for k in ("measure", "by", "filter", "top"))


def rules_ask(layer, q):
    """Baseline: the longest caption found word for word in the question, a dimension caption after 'by', a value
    phrase as a filter, a number after 'top'. Refuse when no measure caption appears."""
    ql = " ".join(toks(q))
    spec = {"measure": "refuse", "by": "", "filter": "", "top": ""}
    ms = sorted([f for f in layer["fields"] if f["kind"] == "measure"], key=lambda f: -len(content(f["caption"])))
    for f in ms:
        c = " ".join(content(f["caption"]))
        if c and c in ql:
            spec["measure"] = f["subject"]
            break
    if spec["measure"] == "refuse":
        return spec
    flt = value_filter(q, layer)
    if flt:
        spec["filter"] = "%s=%s" % (flt[0], flt[1])
    after = ql.split(" by ", 1)[1] if " by " in ql else ql.split(" per ", 1)[1] if " per " in ql else ""
    for f in sorted([f for f in layer["fields"] if f["kind"] == "dimension"], key=lambda f: -len(content(f["caption"]))):
        c = " ".join(content(f["caption"]))
        if c and after and c in after:
            spec["by"] = f["subject"]
            break
    mt = re.search(r"\btop (\d+)", q.lower())
    if mt:
        spec["top"] = mt.group(1)
    return spec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("corpus")
    a = sub.add_parser("ask")
    a.add_argument("layer")
    a.add_argument("question")
    x = ap.parse_args(argv)
    if x.cmd == "train":
        print(json.dumps(train([json.loads(l) for l in open(x.corpus, encoding="utf-8")])))
    else:
        print(json.dumps(Asker().ask(json.load(open(x.layer)), x.question), indent=1))


if __name__ == "__main__":
    main()
