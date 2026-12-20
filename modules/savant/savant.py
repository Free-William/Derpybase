# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The semantic layer savant, v0 (EXPERIMENT): a small model that reads a warehouse (names, declared types and keys,
a value sample) and PROPOSES semantic-layer rows: each column's role, how a measure adds up, a readable caption, a
folder, what to hide, the relationships (declared or not) and the drill paths.

It is deliberately small and see-through. Four pieces, each trained from the known-correct practice warehouses that
make_corpus.py rolls from vocab.csv:

  1. role: multinomial logistic regression over named features (features.py) -> key, fk, measure, date, dimension,
     technical
  2. summarize: logistic regression, sum vs avg, for columns it calls measures
  3. links: logistic regression over (column, other table's unique column) pairs -> relationship or not
  4. drill paths: logistic regression over (parent, child) pairs inside a table -> hierarchy or not
  plus a learned word table (raw token -> caption word, or dropped) for captions.

Every weight is written out as a row (weights.csv: model, feature, label, weight) and the word table as rows
(words.csv: token, word, seen, share), so the whole model can be read, diffed, approved and shipped like any other
DERPYBase data. Every proposal it writes carries origin 'savant', status 'proposed', and a note naming the three
features that pushed hardest. Nothing it says is approved until a person or a named rule approves it.

  python savant.py train CORPUS.jsonl [--out DIR]           weights.csv + words.csv in DIR (default: here)
  python savant.py propose WAREHOUSE.json|DB.sqlite OUT.csv  proposals as rows (blend row shape)
"""
import argparse
import collections
import csv
import datetime as dt
import json
import math
import os
import sqlite3
import urllib.parse
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import features as F  # noqa: E402

ROLES = ["key", "fk", "measure", "date", "dimension", "technical"]
ROW_FIELDS = ["subject", "attr", "value", "origin", "status", "note", "learned_at"]


# ------------------------------------------------------------------------------------------------ a tiny logistic model

class Logit:
    """Multinomial logistic regression on named sparse features, trained full-batch with Adam and L2. Small on
    purpose: a few thousand weights a person can read."""

    def __init__(self, labels, l2=1e-3):
        self.labels, self.l2, self.feat = list(labels), l2, {}
        self.W = None

    def _X(self, rows, grow=False):
        if grow:
            for r in rows:
                for k in r:
                    self.feat.setdefault(k, len(self.feat))
        X = np.zeros((len(rows), len(self.feat)), dtype=np.float32)
        for i, r in enumerate(rows):
            for k, v in r.items():
                j = self.feat.get(k)
                if j is not None:
                    X[i, j] = v
        return X

    def fit(self, rows, ys, epochs=300, lr=0.05):
        X = self._X(rows, grow=True)
        Y = np.zeros((len(rows), len(self.labels)), dtype=np.float32)
        for i, y in enumerate(ys):
            Y[i, self.labels.index(y)] = 1
        W = np.zeros((X.shape[1], len(self.labels)), dtype=np.float32)
        m, v = np.zeros_like(W), np.zeros_like(W)
        for t in range(1, epochs + 1):
            P = softmax(X @ W)
            G = X.T @ (P - Y) / len(rows) + self.l2 * W
            m = 0.9 * m + 0.1 * G
            v = 0.999 * v + 0.001 * G * G
            W -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
        self.W = W
        return self

    def proba(self, row):
        x = self._X([row])
        return softmax(x @ self.W)[0]

    def predict(self, row):
        p = self.proba(row)
        k = int(p.argmax())
        return self.labels[k], float(p[k])

    def why(self, row, label, n=3):
        """The n features that pushed hardest toward `label`, as text."""
        j = self.labels.index(label)
        contrib = []
        for k, v in row.items():
            i = self.feat.get(k)
            if i is not None and k != "bias":
                w = float(self.W[i, j]) - float(self.W[i].mean())
                contrib.append((w * v, k))
        contrib.sort(reverse=True)
        return ", ".join("%s (%+.1f)" % (k, w) for w, k in contrib[:n] if w > 0)

    def rows(self, model, floor=0.05):
        out = []
        inv = {i: k for k, i in self.feat.items()}
        for i in range(self.W.shape[0]):
            for j, lab in enumerate(self.labels):
                w = float(self.W[i, j])
                if abs(w) >= floor:
                    out.append({"model": model, "feature": inv[i], "label": lab, "weight": "%.4f" % w})
        return out

    @classmethod
    def from_rows(cls, rows, model):
        rows = [r for r in rows if r["model"] == model]
        labels = sorted({r["label"] for r in rows}, key=lambda x: (ROLES + ["sum", "avg", "yes", "no"]).index(x)
                        if x in ROLES + ["sum", "avg", "yes", "no"] else 99)
        m = cls(labels)
        for r in rows:
            m.feat.setdefault(r["feature"], len(m.feat))
        m.W = np.zeros((len(m.feat), len(labels)), dtype=np.float32)
        for r in rows:
            m.W[m.feat[r["feature"]], labels.index(r["label"])] = float(r["weight"])
        return m


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


# ------------------------------------------------------------------------------------------------ the word table

DROPPABLE = {t for t, cs in F.CUES.items() if "id_word" in cs} | F.PREFIXES | {"sk", "fk", "pk", "ref"}


def abbreviations():
    """bi-improve's own abbreviation rows (amt -> amount, dx -> diagnosis ...), read as data, lower-cased."""
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "bi-improve"))
        import improve
        return {k: v.lower() for k, v in improve.ABBR.items() if k not in DROPPABLE}
    except Exception:
        return {}


def learn_words(corpus):
    """Raw token -> caption word, by co-occurrence across the practice warehouses (IBM Model 1, a few EM rounds, with
    a NULL word so tokens like 'id', 'cd' and 'dim' can learn to say nothing). Returns {token: (word, seen, share)}."""
    pairs = []
    known = set()
    for wh in corpus:
        for t in wh["tables"]:
            for c in t["columns"]:
                known.update(F.tokens(c["name"]))
    for wh in corpus:
        cap = {r["subject"]: r["value"] for r in wh["truth"] if r["attr"] == "caption"}
        for t in wh["tables"]:
            for c in t["columns"]:
                s = "column:%s.%s" % (t["name"], c["name"])
                if s in cap:
                    pairs.append((F.tokens(c["name"], known), [w.lower() for w in cap[s].replace("-", " ").split()]))
    # t(word | token), words generated by a token or by NULL
    tprob = collections.defaultdict(lambda: 1.0)
    for _ in range(8):
        count = collections.defaultdict(float)
        total = collections.defaultdict(float)
        for toks, words in pairs:
            src = toks + [None]
            for w in words:
                z = sum(tprob[(w, s)] for s in src)
                for s in src:
                    c = tprob[(w, s)] / z
                    count[(w, s)] += c
                    total[s] += c
        tprob = collections.defaultdict(float, {k: v / total[k[1]] for k, v in count.items()})
    seen = collections.Counter(t for toks, _ in pairs for t in toks)
    best = {}
    for (w, s), p in tprob.items():
        if s is None:
            continue
        if s not in best or p > best[s][1]:
            best[s] = (w, p)
    out = {}
    for s, n in seen.items():
        w, p = best.get(s, ("", 0.0))
        if s in DROPPABLE or len(s) <= 2 and not w:
            out[s] = ("", n, p)           # id, key, sk, dim, a table alias: says nothing in a caption
        elif p >= 0.6:
            out[s] = (w, n, p)            # a reliable translation: amt -> amount, stu -> student
        else:
            out[s] = (s, n, p)            # not sure: keep the token as written
    for t, w in abbreviations().items():     # a person's abbreviation table wins over what co-occurrence guessed
        out[t] = (w, max(out.get(t, ("", 2, 0))[1], 2), 1.0)
        known.add(t)
    return out, known


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("caption()", "code/fork/modules/savant/savant")
def caption(toks, words, table_entity=()):
    """Sentence-case caption from tokens and the word table; an unseen token stays as itself."""
    out = []
    for i, t in enumerate(toks):
        w, n, p = words.get(t, (None, 0, 0))
        if w is None or n < 2:
            w = t
        if w and w not in out:
            out.append(w)
    if not out:
        out = list(table_entity) or toks[-1:]
    s = " ".join(out)
    return s[:1].upper() + s[1:]


# ------------------------------------------------------------------------------------------------ pair features

def link_features(ctx, tn, cn, on, ok, words):
    a = ctx["tables"][tn]["cols"][cn]
    b = ctx["tables"][on]["cols"][ok]
    ta, tb = a["toks"], b["toks"]
    wa = {words.get(t, (t,))[0] or t for t in ta}
    wb = {words.get(t, (t,))[0] or t for t in tb}
    ent = ctx["tables"][on]["entity"]
    went = {words.get(t, (t,))[0] or t for t in ent}
    cont = F.containment(a["prof"]["set"], b["prof"]["set"])
    f = {"bias": 1.0}
    f["cont>=.95"] = float(cont >= 0.95)
    f["cont>=.8"] = float(cont >= 0.8)
    f["cont>=.5"] = float(cont >= 0.5)
    f["cont<.2"] = float(cont < 0.2)
    f["same_name"] = float(a["col"]["name"].lower() == b["col"]["name"].lower())
    f["same_tokens"] = float(ta == tb)
    f["shares_token"] = float(bool(set(ta) & set(tb) - {"id", "cd", "code", "key", "no"}))
    f["shares_word"] = float(bool(wa & wb - {""}))
    f["names_target_entity"] = float(bool((set(ta) | wa) & (set(ent) | went)))
    f["declared_fk"] = float(bool(a["col"].get("fk")) and a["col"]["fk"].split(".")[0] == on)
    f["declared_fk_here"] = float(a["col"].get("fk") == "%s.%s" % (on, ok))
    f["source_unique"] = float(a["prof"]["uniq_ratio"] >= 0.999)
    f["target_pk"] = float(bool(b["col"].get("pk")))
    f["same_type"] = float(F.type_class(a["col"].get("type")) == F.type_class(b["col"].get("type")))
    f["source_num_dot"] = float(a["prof"]["has_dot"])
    f["source_bool"] = float(a["prof"]["is_bool"])
    f["target_small_card"] = float(b["prof"]["small_card"])
    return f


def hier_features(ctx, tn, pn, cn, words):
    tc = ctx["tables"][tn]
    p, c = tc["cols"][pn], tc["cols"][cn]
    vp, vc = p["col"]["values"], c["col"]["values"]
    m = {}
    clash = 0
    pairs = [(a, b) for a, b in zip(vc, vp) if a not in (None, "") and b not in (None, "")]   # same rows only
    for a, b in pairs:
        if a in m and m[a] != b:
            clash += 1
        m.setdefault(a, b)
    fd = 1 - clash / max(1, len(pairs))
    up, uc = p["prof"]["uniq"], c["prof"]["uniq"]
    f = {"bias": 1.0, "fd=1": float(fd >= 0.999), "fd>.95": float(fd > 0.95), "fd<.9": float(fd < 0.9),
         "parent_fewer": float(up < uc), "ratio<.5": float(up / max(1, uc) < 0.5),
         "parent_1": float(up <= 1), "child_unique": float(c["prof"]["uniq_ratio"] >= 0.999),
         "child_mostly_unique": float(c["prof"]["uniq_ratio"] > 0.8),
         "child_prefixed_by_parent": float(bool(pairs) and sum(1 for a, b in pairs if str(a).startswith(str(b)))
                                          > 0.9 * len(pairs)),
         "parent_num": float(p["prof"]["is_num"] and not p["prof"]["has_dot"]),
         "either_bool": float(p["prof"]["is_bool"] or c["prof"]["is_bool"]),
         "either_money": float(p["prof"]["has_dot"] or c["prof"]["has_dot"]),
         "either_date": float(p["prof"]["is_date"] or c["prof"]["is_date"])}
    for t in p["toks"]:
        f["ptok=" + (words.get(t, (t,))[0] or t)] = 1.0
    for t in c["toks"]:
        f["ctok=" + (words.get(t, (t,))[0] or t)] = 1.0
    return f


# ------------------------------------------------------------------------------------------------ training

def truth_map(wh):
    out = collections.defaultdict(dict)
    for r in wh["truth"]:
        out[r["subject"]][r["attr"]] = r["value"]
    return out


def train(corpus, out_dir, seed=0):
    words, known = learn_words(corpus)
    expand = {t: w for t, (w, n, p) in words.items() if n >= 2}
    role_X, role_y, sum_X, sum_y, link_X, link_y, hier_X, hier_y = [], [], [], [], [], [], [], []
    for wh in corpus:
        tm = truth_map(wh)
        ctx = F.warehouse_context(wh, known)
        rels = {s.split(":", 1)[1] for s in tm if s.startswith("relationship:")}
        hiers = {s.split(":", 1)[1] for s in tm if s.startswith("hierarchy:")}
        for t in wh["tables"]:
            tn = t["name"]
            for c in t["columns"]:
                cn = c["name"]
                tr = tm.get("column:%s.%s" % (tn, cn), {})
                if "role" not in tr:
                    continue
                f = F.column_features(ctx, tn, cn, expand)
                role_X.append(f)
                role_y.append(tr["role"])
                if tr["role"] == "measure" and tr.get("summarize") in ("sum", "avg"):
                    sum_X.append(f)
                    sum_y.append(tr["summarize"])
                for on, oc in ctx["tables"].items():
                    if on == tn:
                        continue
                    for ok in oc["unique_cols"]:
                        link_X.append(link_features(ctx, tn, cn, on, ok, words))
                        link_y.append("yes" if "%s.%s->%s.%s" % (tn, cn, on, ok) in rels else "no")
            cols = [c["name"] for c in t["columns"]]
            for pn in cols:
                for cn in cols:
                    if pn == cn:
                        continue
                    hier_X.append(hier_features(ctx, tn, pn, cn, words))
                    hier_y.append("yes" if "%s.%s>%s" % (tn, pn, cn) in hiers else "no")
    rnd = np.random.default_rng(seed)

    def thin(X, y, keep_no=0.25):   # most pairs are 'no'; keep all 'yes' and a sample of 'no'
        idx = [i for i in range(len(y)) if y[i] == "yes" or rnd.random() < keep_no]
        return [X[i] for i in idx], [y[i] for i in idx]

    lX, ly = thin(link_X, link_y)
    hX, hy = thin(hier_X, hier_y, 0.15)
    models = {
        "role": Logit(ROLES).fit(role_X, role_y),
        "summarize": Logit(["sum", "avg"]).fit(sum_X, sum_y),
        "link": Logit(["yes", "no"]).fit(lX, ly),
        "hierarchy": Logit(["yes", "no"]).fit(hX, hy),
    }
    os.makedirs(out_dir, exist_ok=True)
    wrows = []
    for name, m in models.items():
        wrows += m.rows(name)
    write_csv(os.path.join(out_dir, "weights.csv"), wrows, ["model", "feature", "label", "weight"])
    write_csv(os.path.join(out_dir, "words.csv"),
              [{"token": t, "word": w, "seen": n, "share": "%.2f" % p}
               for t, (w, n, p) in sorted(words.items()) if n >= 2],
              ["token", "word", "seen", "share"])
    return {"role": len(role_X), "summarize": len(sum_X), "link": len(lX), "hierarchy": len(hX),
            "weights": len(wrows), "words": sum(1 for w in words.values() if w[1] >= 2)}


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------------------------------------ proposing

class Savant:
    def __init__(self, model_dir=HERE):
        wrows = read_csv(os.path.join(model_dir, "weights.csv"))
        self.m = {k: Logit.from_rows(wrows, k) for k in ("role", "summarize", "link", "hierarchy")}
        self.words = {r["token"]: (r["word"], int(r["seen"]), float(r["share"]))
                      for r in read_csv(os.path.join(model_dir, "words.csv"))}
        self.known = set(self.words)
        self.expand = {t: w for t, (w, n, p) in self.words.items()}

    def propose(self, wh, learned_at=None):
        """Rows (blend shape), every one origin 'savant', status 'proposed', with a reason in the note."""
        at = learned_at or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ctx = F.warehouse_context(wh, self.known)
        out = []

        def P(s, a, v, conf, why):
            out.append({"subject": s, "attr": a, "value": v, "origin": "savant", "status": "proposed",
                        "note": "confidence %.2f; %s" % (conf, why or "no strong single feature"), "learned_at": at})

        roles, links = {}, {}
        for t in wh["tables"]:
            tn = t["name"]
            for c in t["columns"]:
                f = F.column_features(ctx, tn, c["name"], self.expand)
                lab, conf = self.m["role"].predict(f)
                roles[(tn, c["name"])] = (lab, conf, f)
        # links: best unique column elsewhere, for every column not itself a measure
        for (tn, cn), (lab, conf, f) in roles.items():
            if lab in ("measure", "technical"):
                continue
            best = None
            for on, oc in ctx["tables"].items():
                if on == tn:
                    continue
                for ok in oc["unique_cols"]:
                    lf = link_features(ctx, tn, cn, on, ok, self.words)
                    p = float(self.m["link"].proba(lf)[self.m["link"].labels.index("yes")])
                    if best is None or p > best[0]:
                        best = (p, on, ok, lf)
            if best and best[0] >= 0.5:
                links[(tn, cn)] = best
        # a column that links out is a foreign key (or a date key into a calendar) unless the model is sure otherwise
        fact_tables = {tn for (tn, _cn) in links}
        for (tn, cn), (lab, conf, f) in roles.items():
            s = "column:%s.%s" % (tn, cn)
            if (tn, cn) in links and lab in ("dimension", "key", "fk", "date") and \
                    self._is_calendar(ctx, links[(tn, cn)][1]) and lab != "date":
                lab, why = "date", "links to the calendar %s.%s (%.2f)" % (links[(tn, cn)][1], links[(tn, cn)][2],
                                                                         links[(tn, cn)][0])
            elif (tn, cn) in links and lab in ("dimension", "key") and (conf < 0.9 or links[(tn, cn)][0] >= 0.8):
                lab, why = "fk", "links to %s.%s (%.2f)" % (links[(tn, cn)][1], links[(tn, cn)][2], links[(tn, cn)][0])
            else:
                why = self.m["role"].why(f, lab)
            roles[(tn, cn)] = (lab, conf, f)
            P(s, "role", lab, conf, why)
            if lab == "measure":
                sl, sc = self.m["summarize"].predict(f)
                P(s, "summarize", sl, sc, self.m["summarize"].why(f, sl))
            toks = ctx["tables"][tn]["cols"][cn]["toks"]
            ent = ctx["tables"][tn]["entity"]
            if lab == "fk" and (tn, cn) in links:
                on = links[(tn, cn)][1]
                cap = caption(ctx["tables"][on]["entity"], self.words)
            else:
                cap = caption(toks, self.words, ent)
            P(s, "caption", cap, 1.0, "word table: " + " ".join("%s->%s" % (t, self.words.get(t, (t,))[0] or "·")
                                                                  for t in toks))
            folder = self.folder(ctx, tn, lab, links.get((tn, cn)))
            P(s, "folder", folder, 1.0, "rule: from the table it describes")
            hide = lab in ("fk", "technical") or (lab == "key" and tn in fact_tables) or \
                (lab == "date" and (tn, cn) in links)
            P(s, "hidden", "true" if hide else "false", conf,
              "a fact's copy of a key" if lab == "fk" else "pipeline column" if lab == "technical"
              else "a fact's copy of the calendar key" if lab == "date" and hide
              else "a fact's own row id" if hide else "shown")
        for (tn, cn), (p, on, ok, lf) in links.items():
            P("relationship:%s.%s->%s.%s" % (tn, cn, on, ok), "active", "true", p, self.m["link"].why(lf, "yes"))
        # drill paths inside tables that nothing links from (dimensions), transitive pairs removed
        for t in wh["tables"]:
            tn = t["name"]
            if tn in fact_tables:
                continue
            cand = []
            names = [c["name"] for c in t["columns"] if roles[(tn, c["name"])][0] in ("dimension", "date", "key")]
            for pn in names:
                for cn in names:
                    if pn == cn:
                        continue
                    if ctx["tables"][tn]["cols"][pn]["prof"]["uniq"] >= ctx["tables"][tn]["cols"][cn]["prof"]["uniq"]:
                        continue      # a level above must have fewer members than the one below (no 1:1 pairs)
                    hf = hier_features(ctx, tn, pn, cn, self.words)
                    p = float(self.m["hierarchy"].proba(hf)[self.m["hierarchy"].labels.index("yes")])
                    if p >= 0.5:
                        cand.append((p, pn, cn, hf))
            pairs = {(pn, cn) for _, pn, cn, _ in cand}
            for p, pn, cn, hf in cand:
                uq = {n: ctx["tables"][tn]["cols"][n]["prof"]["uniq"] for n in names}
                if any((pn, m) in pairs and (m, cn) in pairs and uq[m] != uq[cn] and uq[m] != uq[pn] for m in names):
                    continue          # year>month when year>quarter>month: keep the direct steps only
                P("hierarchy:%s.%s>%s" % (tn, pn, cn), "levels", json.dumps([pn, cn]), p,
                  self.m["hierarchy"].why(hf, "yes"))
        return out

    def folder(self, ctx, tn, role, link):
        if role == "technical":
            return "Admin"
        if role == "date" or (link and self._is_calendar(ctx, link[1])):
            return "Time"
        target = link[1] if (role == "fk" and link) else tn
        if self._is_calendar(ctx, target):
            return "Time"
        ent = ctx["tables"][target]["entity"]
        words = [self.words.get(t, (t,))[0] or t for t in ent]
        w = " ".join(x for x in words if x) or target
        w = w[:1].upper() + w[1:]
        return w if w.endswith("s") else w + "s"

    def _is_calendar(self, ctx, tn):
        ent = ctx["tables"][tn]["entity"]
        return bool(set(ent) & {"calendar", "date", "dates", "time", "month", "day"})


# ------------------------------------------------------------------------------------------------ reading a database

def qi(name):
    """A quoted SQLite identifier: a double quote inside the name is doubled."""
    return '"%s"' % str(name).replace('"', '""')


def from_sqlite(path, sample=200):
    """A SQLite warehouse as the savant sees it: names, declared types, primary and foreign keys, a value sample.

    Opened read-only. The sample is whole rows, one query per table, so a column's i-th value and another column's
    i-th value come from the same row (hierarchy checks pair them); a NULL stays None in its place. Profiles skip
    None, and hier_features skips any pair with a None in it."""
    con = sqlite3.connect("file:%s?mode=ro" % urllib.parse.quote(os.path.abspath(path)), uri=True)
    try:
        tables = []
        for (tn,) in con.execute("select name from sqlite_master where type='table' and name not like '\\_%' "
                                 "escape '\\' and name not like 'sqlite%' order by rowid").fetchall():
            info = con.execute("pragma table_info(%s)" % qi(tn)).fetchall()
            fks = {r[3]: "%s.%s" % (r[2], r[4]) for r in con.execute("pragma foreign_key_list(%s)" % qi(tn))}
            npk = sum(1 for r in info if r[5])
            n = con.execute("select count(*) from %s" % qi(tn)).fetchone()[0]
            rows = con.execute("select %s from %s limit %d" % (", ".join(qi(r[1]) for r in info), qi(tn),
                                                                int(sample))).fetchall() if info else []
            cols = []
            for j, (cid, name, typ, notnull, dflt, pk) in enumerate(info):
                cols.append({"name": name, "type": (typ or "").lower(), "pk": bool(pk) and npk == 1,
                             "fk": fks.get(name), "values": [None if r[j] is None else str(r[j]) for r in rows]})
            tables.append({"name": tn, "rows": n, "columns": cols})
        return {"id": os.path.basename(path), "tables": tables}
    finally:
        con.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("corpus")
    t.add_argument("--out", default=HERE)
    p = sub.add_parser("propose")
    p.add_argument("source", help="a warehouse .json (make_corpus shape) or a .sqlite/.db file")
    p.add_argument("out")
    p.add_argument("--model", default=HERE)
    x = ap.parse_args(argv)
    if x.cmd == "train":
        with open(x.corpus, encoding="utf-8") as f:
            corpus = [json.loads(l) for l in f]
        print(json.dumps(train(corpus, x.out)))
    else:
        if x.source.endswith((".sqlite", ".db")):
            wh = from_sqlite(x.source)
        else:
            with open(x.source, encoding="utf-8") as f:
                wh = json.load(f)
        rows = Savant(x.model).propose(wh)
        write_csv(x.out, rows, ROW_FIELDS)
        print("proposed %d rows to %s" % (len(rows), x.out))


if __name__ == "__main__":
    main()
