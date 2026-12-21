# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Data-quality hunches (EXPERIMENT): a small model, stored as rows, that flags values that look wrong when no rule
covers them yet, and PROPOSES a hold with its evidence. It never edits a value.

Practice data: the savant's practice warehouses, given realistic per-group scales, with defects planted from
defects.csv rows (scale, spike, sign, frozen, future, drift, duplicate). The answers are the planted cells, in the same
row shape the model proposes:

  {"subject": "cell:TABLE.COLUMN#ROW", "attr": "hunch", "value": KIND}      ROW counts from 0 in the sample
  {"subject": "row:TABLE#ROW", "attr": "hunch", "value": "duplicate"}

The model: a logistic regression (detect) and a multinomial one (which kind) over named features of each cell:
how far it sits from its column and from its own group on a log scale, whether that distance is a power of ten,
a sign nobody else has, a run of identical values, a date far past the rest, a category written another way, a row
seen before. Weights go to hunch_weights.csv as rows, like the savant's.

  python hunches/hunches.py train CORPUS.jsonl            writes hunch_weights.csv beside this file
  python hunches/hunches.py propose TABLE.csv OUT.csv     proposals for one CSV table (header row)
"""
import argparse
import collections
import copy
import csv
import datetime as dt
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import savant  # noqa: E402  (the Logit, write_csv and read_csv helpers)

KINDS = ["scale", "spike", "sign", "frozen", "future", "drift", "duplicate"]


# ------------------------------------------------------------------------------------------------ reading values

MISSING = {r["marker"] for r in csv.DictReader(open(os.path.join(HERE, "missing.csv"), newline="",
                                                       encoding="utf-8"))}


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def as_date(x):
    s = str(x)
    try:
        if len(s) == 8 and s.isdigit() and s[:2] in ("19", "20"):
            return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None
    return None


def column_kind(vals):
    """numeric, date, category or other, from the values alone."""
    v = [x for x in vals if x is not None and str(x).strip() not in MISSING]
    if not v:
        return "other"
    nums = [num(x) for x in v]
    share_num = sum(1 for x in nums if x is not None) / len(v)
    uniq = len(set(v)) / len(v)
    if sum(1 for x in v if as_date(x)) / len(v) > 0.9:
        return "date"
    if share_num >= 0.9 and uniq > 0.05 and len(set(v)) > 8:
        return "numeric"
    if len(set(v)) <= 60 and uniq < 0.5:
        return "category"
    return "other"


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("median()", "code/fork/modules/savant/hunches/hunches")
def median(xs):
    s = sorted(xs)
    n = len(s)
    return (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2) if n else 0.0


@_dfork.said("mad()", "code/fork/modules/savant/hunches/hunches")
def mad(xs, m):
    return median([abs(x - m) for x in xs]) or 1e-9


# ------------------------------------------------------------------------------------------------ features

def table_features(table):
    """{(column, row): features} for every candidate cell, plus {('*row*', row): features} for rows."""
    cols = table["columns"]
    n = len(cols[0]["values"]) if cols else 0
    kinds = {c["name"]: column_kind(c["values"]) for c in cols}
    groups = [c for c in cols if kinds[c["name"]] == "category" and 2 <= len(set(c["values"])) <= 40]
    out = {}
    for c in cols:
        name, vals, k = c["name"], c["values"], kinds[c["name"]]
        if k == "numeric":
            xs = [num(x) for x in vals]
            logs = [math.log10(abs(x)) for x in xs if x not in (None, 0)]
            if len(logs) < 10:
                continue
            gm = median(logs)
            gd = mad(logs, gm)
            nonneg = sum(1 for x in xs if x is not None and x >= 0) / max(1, sum(1 for x in xs if x is not None))
            # group stats per grouping column
            gstats = []
            for g in groups:
                by = collections.defaultdict(list)
                for i, x in enumerate(xs):
                    if x not in (None, 0):
                        by[g["values"][i]].append(math.log10(abs(x)))
                st = {}
                for key, ls in by.items():
                    if len(ls) >= 5:
                        m = median(ls)
                        st[key] = (m, mad(ls, m))
                gstats.append((g, st))
            runs = run_lengths(vals)
            uniq = len(set(vals)) / len(vals)
            for i, x in enumerate(xs):
                if x is None:
                    continue
                f = {"bias": 1.0, "fam:numeric": 1.0}
                if x == 0:
                    f["is_zero"] = 1.0
                else:
                    lx = math.log10(abs(x))
                    zg = abs(lx - gm) / gd
                    r = lx - gm
                    f.update(bucket("zglob", zg))
                    if abs(r) >= 1.7 and abs(r - round(r)) < 0.2:
                        f["pow10_glob"] = 1.0
                    best = 0.0
                    bestr = 0.0
                    for g, st in gstats:
                        key = g["values"][i]
                        if key in st:
                            m, d = st[key]
                            z = abs(lx - m) / max(d, 0.02)
                            if z > best:
                                best, bestr = z, lx - m
                    f.update(bucket("zgroup", best))
                    if abs(bestr) >= 1.7 and abs(bestr - round(bestr)) < 0.2:
                        f["pow10_group"] = 1.0
                    # are the neighbours in the same group just as far? (a run of a scaled group)
                    if i > 0 and xs[i - 1] not in (None, 0) and abs(math.log10(abs(xs[i - 1])) - lx) < 0.3 and zg > 3:
                        f["far_like_neighbour"] = 1.0
                if x < 0 and nonneg > 0.97:
                    f["negative_in_nonneg"] = 1.0
                if runs[i] >= 4 and uniq > 0.3:
                    f["frozen_run>=4"] = 1.0
                if runs[i] >= 8 and uniq > 0.3:
                    f["frozen_run>=8"] = 1.0
                f.update(bucket("gd", gd, (0.2, 0.5, 1.0)))
                out[(name, i)] = f
        elif k == "date":
            ds = [as_date(x) for x in vals]
            ords = sorted(d.toordinal() for d in ds if d)
            if len(ords) < 10:
                continue
            q95 = ords[int(0.95 * (len(ords) - 1))]
            span = max(1, q95 - ords[int(0.05 * (len(ords) - 1))])
            for i, d in enumerate(ds):
                if not d:
                    continue
                past = (d.toordinal() - q95) / span
                f = {"bias": 1.0, "fam:date": 1.0}
                f.update(bucket("date_past_q95", past, (0.25, 1.0, 3.0)))
                if d.year > dt.date.today().year:
                    f["date_after_this_year"] = 1.0
                out[(name, i)] = f
        elif k == "category":
            cnt = collections.Counter(vals)
            canon = collections.defaultdict(list)
            for v in cnt:
                canon[str(v).strip().casefold()].append(v)
            for i, v in enumerate(vals):
                f = {"bias": 1.0, "fam:category": 1.0}
                twins = canon[str(v).strip().casefold()]
                if len(twins) > 1:
                    f["has_twin_spelling"] = 1.0
                    if cnt[v] < max(cnt[t] for t in twins):
                        f["rarer_twin"] = 1.0
                if str(v) != str(v).strip():
                    f["edge_space"] = 1.0
                if cnt[v] == 1:
                    f["seen_once"] = 1.0
                out[(name, i)] = f
    seen = {}
    for i in range(n):
        key = tuple(c["values"][i] for c in cols)
        f = {"bias": 1.0, "fam:row": 1.0}
        if key in seen:
            f["row_seen_before"] = 1.0
        else:
            seen[key] = i
        out[("*row*", i)] = f
    # the plain rules are features too: the model learns how far to trust each, and can only add to them
    for r in rules(table):
        sub, i = r["subject"].rsplit("#", 1)
        # a table name may hold dots (EIA's 'T07.06'): strip the known prefix, never split on the first dot
        key = ("*row*", int(i)) if sub.startswith("row:") else (sub[len("cell:%s." % table["name"]):], int(i))
        if key in out:
            out[key]["rule:" + r["value"]] = 1.0
    return out


def run_lengths(vals):
    out = [1] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[i]:
            j += 1
        for k in range(i, j + 1):
            out[k] = j - i + 1
        i = j + 1
    return out


@_dfork.said("bucket()", "code/fork/modules/savant/hunches/hunches")
def bucket(name, x, cuts=(2, 4, 8, 16)):
    f = {}
    for c in cuts:
        if x > c:
            f["%s>%g" % (name, c)] = 1.0
    return f


# ------------------------------------------------------------------------------------------------ practice data

def load_defects():
    return savant.read_csv(os.path.join(HERE, "defects.csv"))


def realistic(table, rnd):
    """Give numeric columns per-group scales (one store sells more than another), as real data has."""
    t = copy.deepcopy(table)
    cats = [c for c in t["columns"] if column_kind(c["values"]) == "category" and 2 <= len(set(c["values"])) <= 40]
    if not cats:
        return t
    g = rnd.choice(cats)
    factor = {k: 10 ** rnd.gauss(0, 0.5) for k in set(g["values"])}
    for c in t["columns"]:
        if column_kind(c["values"]) == "numeric" and any("." in str(v) for v in c["values"]):
            c["values"] = ["%.2f" % (num(v) * factor[g["values"][i]]) if num(v) is not None else v
                           for i, v in enumerate(c["values"])]
    return t


def plant(table, rnd, defects):
    """(table with defects, truth rows). Which cells, which kind and by how much is all rolled from defects.csv."""
    t = copy.deepcopy(table)
    cols = t["columns"]
    n = len(cols[0]["values"])
    kinds = {c["name"]: column_kind(c["values"]) for c in cols}
    truth = {}
    tn = t["name"]
    cats = [c for c in cols if kinds[c["name"]] == "category" and 2 <= len(set(c["values"])) <= 40]
    for d in defects:
        share, params = float(d["share"]), [p for p in d["param"].split("|") if p]
        if d["kind"] == "duplicate":
            k = max(0, int(round(n * share * rnd.uniform(0.5, 1.5))))
            for _ in range(k):
                i = rnd.randrange(n)
                for c in cols:
                    c["values"].append(c["values"][i])
                truth["row:%s#%d" % (tn, len(cols[0]["values"]) - 1)] = "duplicate"
            continue
        for c in cols:
            name, vals = c["name"], c["values"]
            if d["applies_to"] == "measure" and kinds[name] != "numeric":
                continue
            if d["applies_to"] == "date" and kinds[name] != "date":
                continue
            if d["applies_to"] == "dimension" and kinds[name] != "category":
                continue
            if rnd.random() > 0.6:
                continue
            if d["kind"] == "scale" and cats:
                g = rnd.choice(cats)
                key = rnd.choice(g["values"][:n])
                idx = [i for i in range(n) if g["values"][i] == key]
                start = rnd.randrange(len(idx))
                run = idx[start:start + rnd.randint(3, 10)]
                f = float(rnd.choice(params))
                for i in run:
                    v = num(vals[i])
                    if v not in (None, 0) and ("cell:%s.%s#%d" % (tn, name, i)) not in truth:
                        vals[i] = fmt_like(vals[i], v * f)
                        truth["cell:%s.%s#%d" % (tn, name, i)] = "scale"
                continue
            k = int(n * share * rnd.uniform(0.5, 1.5)) or (1 if rnd.random() < n * share else 0)
            for _ in range(k):
                i = rnd.randrange(n)
                s = "cell:%s.%s#%d" % (tn, name, i)
                if s in truth:
                    continue
                v = vals[i]
                if d["kind"] == "spike":
                    x = num(v)
                    if x in (None, 0):
                        continue
                    vals[i] = fmt_like(v, x * float(rnd.choice(params)))
                elif d["kind"] == "sign":
                    x = num(v)
                    if x is None or x <= 0 or any((num(y) or 0) < 0 for y in vals):
                        continue
                    vals[i] = fmt_like(v, -x)
                elif d["kind"] == "frozen":
                    if len(set(vals)) / n < 0.3:
                        continue
                    L = rnd.randint(5, 10)
                    for j in range(i + 1, min(n, i + L)):
                        if vals[j] != v:
                            vals[j] = v
                            truth["cell:%s.%s#%d" % (tn, name, j)] = "frozen"
                    continue
                elif d["kind"] == "future":
                    x = as_date(v)
                    if not x:
                        continue
                    y = x + dt.timedelta(days=int(rnd.choice(params)))
                    vals[i] = y.strftime("%Y%m%d") if len(str(v)) == 8 else y.isoformat()
                elif d["kind"] == "drift":
                    vals[i] = (str(v).upper() if str(v).upper() != str(v) else str(v).lower()) \
                        if rnd.choice(params) == "case" else str(v) + " "
                    if vals[i] == v:
                        continue
                truth[s] = d["kind"]
    return t, [{"subject": s, "attr": "hunch", "value": k} for s, k in truth.items()]


@_dfork.said("fmt_like()", "code/fork/modules/savant/hunches/hunches")
def fmt_like(orig, x):
    s = str(orig)
    if "." in s:
        return "%.*f" % (len(s.split(".")[1]), x)
    return str(int(round(x)))


def practice_tables(corpus, seed=0, min_rows=50):
    rnd = random.Random(seed)
    defects = load_defects()
    for wh in corpus:
        for t in wh["tables"]:
            if len(t["columns"][0]["values"]) < min_rows:
                continue
            base = realistic(t, rnd)
            yield plant(base, rnd, defects)


# ------------------------------------------------------------------------------------------------ model

def label_rows(table, truth):
    tr = {r["subject"]: r["value"] for r in truth}
    X, y, kinds, keys = [], [], [], []
    for (col, i), f in table_features(table).items():
        s = ("row:%s#%d" % (table["name"], i)) if col == "*row*" else ("cell:%s.%s#%d" % (table["name"], col, i))
        X.append(f)
        y.append("yes" if s in tr else "no")
        kinds.append(tr.get(s))
        keys.append(s)
    return X, y, kinds, keys


FAMILIES = ["numeric", "date", "category", "row"]


def family(f):
    for k in FAMILIES:
        if f.get("fam:" + k):
            return k
    return "row"


def train(corpus, out=HERE, seed=0):
    """One small detector per family (numeric, date, category, row), a kind model, and per-family thresholds chosen
    on a held-back fifth of the practice tables (the best F1 there). All of it is rows in hunch_weights.csv."""
    rnd = random.Random(seed)
    pairs = list(practice_tables(corpus, seed))
    rnd.shuffle(pairs)
    cut = len(pairs) // 5
    val, fit = pairs[:cut], pairs[cut:]
    X = {k: [] for k in FAMILIES}
    y = {k: [] for k in FAMILIES}
    KX, Ky = [], []
    for t, truth in fit:
        a, b, k, _ = label_rows(t, truth)
        for f, lab, kind in zip(a, b, k):
            fam = family(f)
            if lab == "yes" or rnd.random() < 0.25:
                X[fam].append(f)
                y[fam].append(lab)
            if lab == "yes":
                KX.append(f)
                Ky.append(kind)
    rows = []
    models = {}
    for fam in FAMILIES:
        if "yes" in y[fam]:
            models[fam] = savant.Logit(["yes", "no"]).fit(X[fam], y[fam], epochs=500)
            rows += models[fam].rows("detect:" + fam)
    kind = savant.Logit(KINDS).fit(KX, Ky)
    rows += kind.rows("kind")
    # thresholds: best F1 per family on the held-back tables
    scored = {k: [] for k in FAMILIES}
    for t, truth in val:
        a, b, _, _ = label_rows(t, truth)
        for f, lab in zip(a, b):
            fam = family(f)
            if fam in models:
                scored[fam].append((float(models[fam].proba(f)[0]), lab == "yes"))
    for fam, sc in scored.items():
        if not sc:
            continue
        best = (0.0, 0.5)
        for th in [x / 100 for x in range(5, 100, 5)]:
            tp = sum(1 for p, t in sc if p >= th and t)
            fp = sum(1 for p, t in sc if p >= th and not t)
            fn = sum(1 for p, t in sc if p < th and t)
            f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
            if f1 > best[0]:
                best = (f1, th)
        rows.append({"model": "threshold", "feature": fam, "label": "yes", "weight": "%.2f" % best[1]})
    savant.write_csv(os.path.join(out, "hunch_weights.csv"), rows, ["model", "feature", "label", "weight"])
    return {"tables": len(fit), "defects": len(KX), "weights": len(rows)}


class Hunches:
    """Loads hunch_weights.csv: one detector per family, a kind model, and the thresholds, all rows."""

    def __init__(self, model_dir=HERE):
        rows = savant.read_csv(os.path.join(model_dir, "hunch_weights.csv"))
        self.det = {}
        for fam in FAMILIES:
            fr = [dict(r, model="d") for r in rows if r["model"] == "detect:" + fam]
            if fr:
                self.det[fam] = savant.Logit.from_rows(fr, "d")
        self.th = {r["feature"]: float(r["weight"]) for r in rows if r["model"] == "threshold"}
        self.kind = savant.Logit.from_rows([r for r in rows if r["model"] == "kind"], "kind")

    def propose(self, table, at=""):
        out = []
        for (col, i), f in table_features(table).items():
            fam = family(f)
            m = self.det.get(fam)
            if m is None:
                continue
            p = float(m.proba(f)[m.labels.index("yes")])
            if p < self.th.get(fam, 0.5):
                continue
            k, kc = self.kind.predict(f)
            s = ("row:%s#%d" % (table["name"], i)) if col == "*row*" else ("cell:%s.%s#%d" % (table["name"], col, i))
            out.append({"subject": s, "attr": "hunch", "value": k, "origin": "hunches", "status": "proposed",
                        "note": "p %.2f; %s" % (p, m.why(f, "yes")), "learned_at": at})
        return out


# ------------------------------------------------------------------------------------------------ rules baseline

def rules(table):
    """What a careful person writes first: z-score over 4, a negative in a positive column, five identical values in
    a row, a date past every other by a year, a category that differs only in case or spaces, an exact repeat row."""
    out = []
    tn = table["name"]
    cols = table["columns"]
    n = len(cols[0]["values"])

    def P(s, k):
        out.append({"subject": s, "attr": "hunch", "value": k, "origin": "rules", "status": "proposed", "note": "",
                    "learned_at": ""})

    for c in cols:
        name, vals, k = c["name"], c["values"], column_kind(c["values"])
        if k == "numeric":
            xs = [num(v) for v in vals]
            good = [x for x in xs if x is not None]
            m = sum(good) / len(good)
            sd = (sum((x - m) ** 2 for x in good) / len(good)) ** 0.5 or 1e-9
            nonneg = sum(1 for x in good if x >= 0) / len(good)
            runs = run_lengths(vals)
            for i, x in enumerate(xs):
                if x is None:
                    continue
                s = "cell:%s.%s#%d" % (tn, name, i)
                if abs(x - m) / sd > 4:
                    P(s, "spike")
                elif x < 0 and nonneg > 0.97:
                    P(s, "sign")
                elif runs[i] >= 5 and len(set(vals)) / n > 0.3:
                    P(s, "frozen")
        elif k == "date":
            ds = [as_date(v) for v in vals]
            ords = sorted(d.toordinal() for d in ds if d)
            for i, d in enumerate(ds):
                if d and (d.year > dt.date.today().year or d.toordinal() > ords[-2] + 365):
                    P("cell:%s.%s#%d" % (tn, name, i), "future")
        elif k == "category":
            cnt = collections.Counter(vals)
            canon = collections.defaultdict(list)
            for v in cnt:
                canon[str(v).strip().casefold()].append(v)
            for i, v in enumerate(vals):
                tw = canon[str(v).strip().casefold()]
                if len(tw) > 1 and cnt[v] < max(cnt[t] for t in tw):
                    P("cell:%s.%s#%d" % (tn, name, i), "drift")
    seen = set()
    for i in range(n):
        key = tuple(c["values"][i] for c in cols)
        if key in seen:
            P("row:%s#%d" % (tn, i), "duplicate")
        seen.add(key)
    return out


# ------------------------------------------------------------------------------------------------ scoring

def score(pairs, propose):
    """Cell-level precision and recall, recall per kind, kind accuracy on hits, and false alarms per 10,000 clean
    cells."""
    tp = fp = fn = clean = 0
    by_kind = collections.defaultdict(lambda: [0, 0])
    kind_ok = kind_n = 0
    for table, truth in pairs:
        tr = {r["subject"]: r["value"] for r in truth}
        pr = {r["subject"]: r["value"] for r in propose(table)}
        ncells = len(table["columns"]) * len(table["columns"][0]["values"])
        clean += ncells - len(tr)
        for s, k in tr.items():
            by_kind[k][1] += 1
            if s in pr:
                tp += 1
                by_kind[k][0] += 1
                kind_n += 1
                kind_ok += pr[s] == k
            else:
                fn += 1
        fp += sum(1 for s in pr if s not in tr)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    out = {"precision": p, "recall": r, "F1": 2 * p * r / (p + r) if p + r else 0.0,
           "false alarms per 10k clean cells": 1e4 * fp / max(1, clean),
           "kind right when found": kind_ok / kind_n if kind_n else 0.0}
    for k, (a, b) in sorted(by_kind.items()):
        out["recall " + k] = a / b
    return out


def read_table_csv(path, name=None, limit=None):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        head = next(rd)
        rows = [r for _, r in zip(range(limit or 10 ** 9), rd)]
    return {"name": name or os.path.splitext(os.path.basename(path))[0],
            "columns": [{"name": h, "values": [r[j] if j < len(r) else "" for r in rows]} for j, h in enumerate(head)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("corpus")
    p = sub.add_parser("propose")
    p.add_argument("table")
    p.add_argument("out")
    x = ap.parse_args(argv)
    if x.cmd == "train":
        corpus = [json.loads(l) for l in open(x.corpus, encoding="utf-8")]
        print(json.dumps(train(corpus)))
    else:
        rows = Hunches().propose(read_table_csv(x.table))
        savant.write_csv(x.out, rows, savant.ROW_FIELDS)
        print("proposed %d hunches to %s" % (len(rows), x.out))


if __name__ == "__main__":
    main()
