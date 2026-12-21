# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""What the savant looks at (EXPERIMENT). Every feature has a readable name, so every learned weight can be a row
("tok=amt pushes role toward measure by +1.7") and every proposal can say why it was made.

Input is one warehouse as the savant sees it: tables with column names, declared types and keys, and a value sample
(see make_corpus.py). Nothing here reads the truth.
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

DATE_RE = re.compile(r"^(19|20)\d\d-\d\d-\d\d$")
YMD_RE = re.compile(r"^(19|20)\d\d(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$")
TS_RE = re.compile(r"^(19|20)\d\d-\d\d-\d\d[ T]\d\d:\d\d")
MONTH_RE = re.compile(r"^(19|20)\d\d-(0[1-9]|1[0-2])$")
CODE_RE = re.compile(r"^[A-Za-z]{1,4}[-_]?\d{2,}$")
HEX_RE = re.compile(r"^[0-9a-f]{24,}$")
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")
BOOLS = {"true", "false", "y", "n", "0", "1", "t", "f", "yes", "no"}


def prefixes():
    """Table prefixes teams use, read from styles.csv rows (data, not code)."""
    out = set()
    with open(os.path.join(HERE, "styles.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for p in (r["dim_prefix"] + "|" + r["fact_prefix"]).split("|"):
                if p:
                    out.add(p.strip("_").lower())
    return out | {"stg", "vw", "v"}


PREFIXES = prefixes()


def cues():
    """Plain-rule word cues as rows (cues.csv). The model gets them as features and learns how far to trust each,
    so a rule a person wrote can carry over to words the practice warehouses never used."""
    out = {}
    with open(os.path.join(HERE, "cues.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["token"], set()).add(r["cue"])
    return out


CUES = cues()


def tokens(name, known=()):
    """'GiftAmt' / 'gift_amt' / 'GIFT_AMT' / 'giftamt' -> ['gift', 'amt']. Run-together names are split greedily on
    tokens learned in training (`known`), longest first; a piece nobody has seen stays whole."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    parts = [p.lower() for p in re.split(r"[^A-Za-z0-9]+", s) if p]
    out = []
    for p in parts:
        out.extend(segment(p, known) if known and len(p) > 6 and p not in known else [p])
    return out


def segment(word, known):
    """Greedy longest-match split of a run-together word on known tokens; falls back to the whole word."""
    best = {0: []}
    for i in range(len(word)):
        if i not in best:
            continue
        for j in range(len(word), i + 1, -1):
            piece = word[i:j]
            if piece in known and len(piece) > 1:
                cand = best[i] + [piece]
                if j not in best or len(cand) < len(best[j]):
                    best[j] = cand
    if len(word) in best:
        return best[len(word)]
    # an unseen head with a known tail: 'patronid' -> ['patron', 'id'], 'dayslaterate' -> ['dayslate', 'rate']
    for j in range(3, len(word) - 1):
        if j in best or word[j:] in known:
            tail = word[j:]
            if tail in known or len(word) in best:
                return [word[:j]] + (segment(tail, known) if tail not in known else [tail])
    return [word]


def entity(table_name, known=()):
    """dim_student -> ['student'], FactSales -> ['sales'], tblPatron -> ['patron']."""
    t = tokens(table_name, known)
    while len(t) > 1 and t[0] in PREFIXES:
        t = t[1:]
    return t


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("type_class()", "code/fork/modules/savant/features")
def type_class(t):
    t = (t or "").lower()
    if t.startswith(("int", "bigint", "smallint")):
        return "int"
    if t.startswith(("numeric", "decimal", "real", "float", "double", "money")):
        return "num"
    if t.startswith("timestamp") or t == "datetime":
        return "ts"
    if t == "date":
        return "date"
    if t.startswith("bool"):
        return "bool"
    return "text"


def value_profile(vals):
    v = [x for x in vals if x not in (None, "")]
    n = len(v) or 1
    s = [str(x) for x in v]
    uniq = len(set(s))
    nums = [float(x) for x in s if NUM_RE.match(x)]
    p = {
        "n": len(v), "uniq": uniq, "uniq_ratio": uniq / n,
        "is_num": len(nums) == len(s) and bool(s),
        "has_dot": bool(nums) and len(nums) == len(s) and any("." in x for x in s),
        "is_date": all(DATE_RE.match(x) or YMD_RE.match(x) for x in s) and bool(s),
        "is_ts": all(TS_RE.match(x) for x in s) and bool(s),
        "is_month": all(MONTH_RE.match(x) for x in s) and bool(s),
        "is_bool": {x.lower() for x in s} <= BOOLS and uniq <= 2 and bool(s),
        "is_code": sum(1 for x in s if CODE_RE.match(x)) / n > 0.9,
        "is_hex": all(HEX_RE.match(x) for x in s) and bool(s),
        "has_space": sum(1 for x in s if " " in x) / n > 0.5,
        "unit_range": bool(nums) and len(nums) == len(s) and min(nums) >= 0 and max(nums) <= 1 and any("." in x for x in s),
        "small_card": uniq <= 12,
        "avg_len": sum(len(x) for x in s) / n,
        "set": set(s),
    }
    return p


@_dfork.said("uniq_bucket()", "code/fork/modules/savant/features")
def uniq_bucket(r):
    return "1" if r >= 0.999 else ">.9" if r > 0.9 else ">.5" if r > 0.5 else ">.1" if r > 0.1 else "low"


def warehouse_context(wh, known=()):
    """Per-table facts the column features need: entities, profiles, which columns look unique (key candidates)."""
    ctx = {"tables": {}}
    for t in wh["tables"]:
        cols = {}
        for c in t["columns"]:
            cols[c["name"]] = {"toks": tokens(c["name"], known), "prof": value_profile(c["values"]), "col": c}
        ctx["tables"][t["name"]] = {"entity": entity(t["name"], known), "cols": cols, "rows": t.get("rows"),
                                    "has_fk": any(c.get("fk") for c in t["columns"])}
    for tn, tc in ctx["tables"].items():
        tc["unique_cols"] = [cn for cn, ci in tc["cols"].items()
                             if ci["prof"]["uniq_ratio"] >= 0.999 and ci["prof"]["n"] >= 5 and not ci["prof"]["is_num"]
                             or ci["col"].get("pk")]
    return ctx


def containment(a, b):
    return len(a & b) / len(a) if a else 0.0


def best_ref(ctx, tn, cn):
    """The best-contained unique column in another table: (table, column, containment)."""
    a = ctx["tables"][tn]["cols"][cn]["prof"]["set"]
    best = (None, None, 0.0)
    for on, oc in ctx["tables"].items():
        if on == tn:
            continue
        for k in oc["unique_cols"]:
            c = containment(a, oc["cols"][k]["prof"]["set"])
            if c > best[2]:
                best = (on, k, c)
    return best


def column_features(ctx, tn, cn, expand=None):
    """Named features for one column. `expand` maps a raw token to its learned word (or '' to drop)."""
    expand = expand or {}
    tc = ctx["tables"][tn]
    ci = tc["cols"][cn]
    c, p, toks = ci["col"], ci["prof"], ci["toks"]
    f = {}
    for i, tk in enumerate(toks):
        f["tok=" + tk] = 1.0
        w = expand.get(tk)
        if w:
            for ww in w.split():
                f["word=" + ww.lower()] = 1.0
    for tk in toks:
        for cue in CUES.get(tk, ()):
            f["cue:" + cue] = 1.0
        w = expand.get(tk)
        for ww in (w.split() if w else ()):
            for cue in CUES.get(ww.lower(), ()):
                f["cue:" + cue] = 1.0
    if toks and toks[-1] in CUES and "id_word" in CUES[toks[-1]]:
        f["cue:ends_with_id_word"] = 1.0
    if toks:
        f["last=" + toks[-1]] = 1.0
        if expand.get(toks[-1]):
            f["lastword=" + expand[toks[-1]].split()[-1].lower()] = 1.0
    f["type=" + type_class(c.get("type"))] = 1.0
    for k in ("is_num", "has_dot", "is_date", "is_ts", "is_month", "is_bool", "is_code", "is_hex", "has_space",
              "unit_range", "small_card"):
        if p[k]:
            f["val:" + k] = 1.0
    if p["is_num"] and not p["has_dot"]:
        f["val:int_only"] = 1.0
    f["uniq=" + uniq_bucket(p["uniq_ratio"])] = 1.0
    if c.get("pk"):
        f["declared_pk"] = 1.0
    if c.get("fk"):
        f["declared_fk"] = 1.0
    ent = tc["entity"]
    if ent and any(t in ent for t in toks):
        f["names_own_table"] = 1.0
    others = {o: oc["entity"] for o, oc in ctx["tables"].items() if o != tn}
    if any(any(t in e for t in toks) for e in others.values()):
        f["names_other_table"] = 1.0
    on, ok, cont = best_ref(ctx, tn, cn)
    if cont >= 0.8:
        f["contained_in_other_key"] = 1.0
    elif cont >= 0.5:
        f["half_contained_in_other_key"] = 1.0
    if tc["has_fk"]:
        f["table_has_declared_fk"] = 1.0
    first = entity(tn)  # noqa: F841  (kept for symmetry; the prefix itself is a feature below)
    tt = tokens(tn)
    if tt and tt[0] in PREFIXES:
        f["table_prefix=" + tt[0]] = 1.0
    nref = sum(1 for o in tc["cols"] if best_ref(ctx, tn, o)[2] >= 0.8) if "_nref" not in tc else tc["_nref"]
    tc["_nref"] = nref
    if nref >= 2:
        f["table_points_at_2plus"] = 1.0
    if list(tc["cols"]).index(cn) == 0:
        f["first_column"] = 1.0
    f["bias"] = 1.0
    return f
