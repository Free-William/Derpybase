# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Known-correct practice warehouses for the semantic layer savant (EXPERIMENT, invented data).

Everything the generator knows lives in rows: `vocab.csv` (what each column means in eleven everyday domains: its
role, how it adds up, its caption, folder, hierarchy parent and the other names teams give it) and `styles.csv` (how
teams name and type things). This script only rolls dice over those rows. Each warehouse comes out as

  {"id", "domain", "tables": [{"name", "columns": [{"name", "type", "pk", "fk", "values"}], "rows"}],
   "truth": [{"subject", "attr", "value"}]}

`tables` is exactly what the savant gets to see (names, declared types and keys, a value sample). `truth` is in the
same row shape the savant proposes, so scoring is a row-by-row comparison. Nothing is real: names, places and
amounts are rolled from small invented lists.

  python make_corpus.py OUT.jsonl --domains school,retail --n 200 --seed 1
"""
import argparse
import csv
import datetime as dt
import json
import os
import random
import re

HERE = os.path.dirname(os.path.abspath(__file__))

FIRST = ["Ada", "Bo", "Cy", "Dee", "Eli", "Fern", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lena", "Mo", "Nia", "Oz", "Pia",
         "Quin", "Rae", "Sol", "Tam", "Uma", "Vic", "Wren", "Xia", "Yan", "Zed"]
LAST = ["Arden", "Birch", "Coll", "Dunmore", "Eske", "Fallow", "Garrow", "Hale", "Isley", "Jarr", "Kettle", "Lom",
        "Marsh", "Nettle", "Orr", "Pell", "Quarry", "Rook", "Sedge", "Tarn", "Ullo", "Vane", "Wick", "Yarrow"]
WORDS = ["Amber", "Brook", "Cedar", "Delta", "Echo", "Flint", "Grove", "Harbor", "Iris", "Juniper", "Kestrel",
         "Lark", "Maple", "North", "Oak", "Pine", "Quill", "River", "Stone", "Tide", "Upland", "Vale", "Willow"]
NOUNS = ["Basics", "Studio", "Lab", "Works", "Circle", "Project", "Series", "Club", "Path", "Fund", "Hour", "Kit"]
ORG = ["Center", "House", "Academy", "Hall", "Commons", "Co-op", "Place", "Market", "Point"]
CITIES = {"NY": ["Albany", "Ithaca", "Utica"], "PA": ["Erie", "Reading", "Scranton"], "OH": ["Akron", "Dayton", "Lima"],
          "CA": ["Fresno", "Napa", "Chico"], "TX": ["Waco", "Tyler", "Laredo"], "WA": ["Yakima", "Olympia", "Kent"]}
STATE_REGION = {"NY": "Northeast", "PA": "Northeast", "OH": "Midwest", "CA": "West", "TX": "South", "WA": "West"}


def load(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------------------------------------ naming

import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("split_words()", "code/fork/modules/savant/make_corpus")
def split_words(name):
    """A canonical snake name to words: 'gift_amount' -> ['gift', 'amount']."""
    return [w for w in name.split("_") if w]


def style_name(words, style, rnd):
    """Apply one naming style row to a list of words."""
    case = style["case"]
    if case == "snake":
        s = "_".join(words)
    elif case == "upper_snake":
        s = "_".join(words).upper()
    elif case == "camel":
        s = words[0] + "".join(w.capitalize() for w in words[1:])
    elif case == "pascal":
        s = "".join(w.capitalize() for w in words)
    elif case == "squash":
        s = "".join(words)
    else:
        raise ValueError(case)
    return s


def table_name(table, kind, style, rnd):
    pre = style["dim_prefix"] if kind == "dim" else style["fact_prefix"]
    pre = rnd.choice(pre.split("|")) if pre else ""
    words = ([pre.strip("_").lower()] if pre else []) + split_words(table)
    s = style_name(words, style, rnd)
    return s.replace(pre.strip("_").lower(), pre.strip("_"), 1) if pre and pre[0].isupper() else s


def column_name(row, style, rnd):
    """The canonical name, or one of the names teams also use (abbreviations included), in the warehouse's style."""
    alts = [a for a in (row["alts"] or "").split("|") if a]
    base = row["column"]
    if alts and rnd.random() < float(style["p_alt"]):
        base = rnd.choice(alts)
    return style_name(split_words(base), style, rnd)


# ------------------------------------------------------------------------------------------------ values

def make_values(gen, n, rnd, fmt, parent_vals=None, start=None):
    kind, _, arg = gen.partition(":")
    if kind == "id":
        w = rnd.choice([4, 5, 6])
        off = rnd.randint(1, 900)
        return ["%s%0*d" % (arg, w, i + off) for i in range(n)]
    if kind == "code":
        sep = rnd.choice(["-", "", "_"])
        off = rnd.randint(1, 50)
        return ["%s%s%03d" % (arg, sep, i + off) for i in range(n)]
    if kind == "name_person":
        return ["%s %s" % (rnd.choice(FIRST), rnd.choice(LAST)) for _ in range(n)]
    if kind == "name_org":
        return ["%s %s" % (rnd.choice(WORDS), rnd.choice(ORG)) for _ in range(n)]
    if kind == "name_thing":
        if parent_vals:
            pool, out = {}, []
            for p in parent_vals:
                pool.setdefault(p, ["%s %s %d" % (p, rnd.choice(NOUNS), k) for k in range(rnd.randint(2, 4))])
                out.append(rnd.choice(pool[p]))
            return out
        return ["%s %s" % (rnd.choice(WORDS), rnd.choice(NOUNS)) for _ in range(n)]
    if kind == "category":
        opts = arg.split("|")
        if parent_vals:      # a fixed list nested under a parent: each child belongs to one parent
            pv = sorted(set(parent_vals))
            owner = {o: pv[i % len(pv)] for i, o in enumerate(opts)}
            kids = {p: [o for o in opts if owner[o] == p] or [opts[0] + " " + p] for p in pv}
            return [rnd.choice(kids[p]) for p in parent_vals]
        weights = [rnd.random() + 0.2 for _ in opts]
        return rnd.choices(opts, weights, k=n)
    if kind == "city":
        if parent_vals:
            return [rnd.choice(CITIES.get(p, ["Springfield"])) for p in parent_vals]
        return [rnd.choice(sum(CITIES.values(), [])) for _ in range(n)]
    if kind == "subcat":
        return ["%s %s" % (p, rnd.choice(["A", "B", "C", "Plus", "Basic"])) for p in (parent_vals or ["General"] * n)]
    if kind == "money":
        lo, hi = map(float, arg.split(":"))
        return ["%.2f" % (lo + (hi - lo) * rnd.random() ** 2) for _ in range(n)]
    if kind == "num":
        lo, hi, dp = arg.split(":")
        return ["%.*f" % (int(dp), float(lo) + (float(hi) - float(lo)) * rnd.random()) for _ in range(n)]
    if kind == "int":
        lo, hi = map(int, arg.split(":"))
        return [str(rnd.randint(lo, hi)) for _ in range(n)]
    if kind == "ratio":
        return ["%.3f" % rnd.random() for _ in range(n)]
    if kind == "bool":
        t, f = fmt["bool"]
        return [t if rnd.random() < 0.3 else f for _ in range(n)]
    if kind == "date":
        s = start or dt.date(rnd.randint(2015, 2024), rnd.randint(1, 12), 1)
        return [fmt_date(s + dt.timedelta(days=rnd.randint(0, 700)), fmt) for _ in range(n)]
    if kind == "datetime":
        s = dt.datetime(2026, rnd.randint(1, 11), 1)
        return [(s + dt.timedelta(seconds=rnd.randint(0, 2_000_000))).isoformat(sep=" ") for _ in range(n)]
    if kind == "batch":
        b = rnd.randint(100, 900)
        return ["B%d" % (b + rnd.randint(0, 6)) for _ in range(n)]
    if kind == "hash":
        return ["%032x" % rnd.getrandbits(128) for _ in range(n)]
    raise ValueError(gen)


def fmt_date(d, fmt):
    return d.strftime("%Y%m%d") if fmt["date"] == "yyyymmdd" else d.isoformat()


def sql_type(dtype, style, rnd):
    if style["types"] == "text":       # a CSV landing zone: every column is text
        return "text"
    return {"string": rnd.choice(["text", "varchar(64)"]), "int": "integer", "decimal": "numeric(12,2)",
            "date": "date", "datetime": "timestamp", "bool": "boolean"}[dtype]


# ------------------------------------------------------------------------------------------------ one warehouse

def warehouse(vocab, styles, domain, rnd, wid):
    style = rnd.choice(styles)
    fmt = {"bool": rnd.choice([("true", "false"), ("Y", "N"), ("1", "0")]),
           "date": rnd.choice(["iso", "iso", "yyyymmdd"])}
    dom = [r for r in vocab if r["domain"] == domain]
    tech = [r for r in vocab if r["kind"] == "tech"]
    cal = [r for r in vocab if r["table"] == "calendar"]
    use_cal = rnd.random() < 0.55
    dims = sorted({r["table"] for r in dom if r["kind"] == "dim"})
    facts = sorted({r["table"] for r in dom if r["kind"] == "fact"})
    # sometimes a team only loaded part of the domain; always keep one fact and what it points at
    if len(facts) > 1 and rnd.random() < 0.3:
        facts = [rnd.choice(facts)]
    need = {r["gen"][4:].split(".")[0] for r in dom if r["table"] in facts and r["gen"].startswith("ref:")}
    dims = [d for d in dims if d in need or rnd.random() < 0.5]
    if use_cal:
        dims = ["calendar"] + dims
    tables, truth, names, keyvals = [], [], {}, {}
    surr = style.get("keys") == "surrogate"
    skw = "key" if style["case"] == "pascal" else rnd.choice(["sk", "sk", "key"])
    start = dt.date(rnd.randint(2016, 2023), 1, 1)

    def T(s, a, v):
        truth.append({"subject": s, "attr": a, "value": v})

    for t in dims + facts:
        kind = "dim" if t in dims else "fact"
        rows_v = cal if t == "calendar" else [r for r in dom if r["table"] == t]
        tname = table_name(t, kind, style, rnd)
        names[t] = tname
        n = (rnd.randint(25, 90) if kind == "dim" else rnd.randint(150, 500))
        if t == "calendar":
            n = rnd.randint(200, 500)
        cols, colvals, used = [], {}, set()
        for r in rows_v:
            if r["gen"].startswith("ref:") and r["gen"].endswith("date_key") and not use_cal:
                gen = "date"
            else:
                gen = r["gen"]
            if r["role"] == "fk" or (gen.startswith("ref:") and r["role"] == "date"):
                rt, rc = gen[4:].split(".")
                key = keyvals[(rt, rc)]
                vals = [rnd.choice(key) for _ in range(n)]
                if rnd.random() < 0.15:            # a few orphans, as real loads have
                    vals[rnd.randrange(n)] = "X" + vals[0]
                if r["role"] == "fk":
                    keyrow = next(x for x in vocab if x["table"] == rt and x["column"] == rc)
                    cname = sk_name(keyrow, style, skw, rnd, role=True) if surr else fk_name(keyrow, style, rnd)
                elif surr:
                    cname = style_name(split_words(r["column"]) + [skw], style, rnd)
                else:
                    cname = column_name(r, style, rnd)
            elif t == "calendar":
                days = [start + dt.timedelta(days=i) for i in range(n)]
                if r["column"] == "date_key" and surr:
                    off = rnd.randint(1, 2400000)
                    vals = [str(off + i) for i in range(n)]
                elif r["column"] == "date_key":
                    vals = [fmt_date(d, fmt) for d in days]
                elif r["column"] == "year_num":
                    vals = [str(d.year) for d in days]
                elif r["column"] == "quarter_name":
                    vals = ["%d-Q%d" % (d.year, (d.month - 1) // 3 + 1) for d in days]
                elif r["column"] == "month_name":
                    vals = ["%d-%02d" % (d.year, d.month) for d in days]
                else:
                    vals = make_values(gen, n, rnd, fmt)
                cname = sk_name(r, style, skw, rnd) if surr and r["role"] == "key" else column_name(r, style, rnd)
            else:
                pv = colvals.get(r["parent"]) if r["parent"] else None
                if r["gen"] == "city" and not pv:
                    pv = None
                if r["column"] == "state" and r["parent"] == "region" and pv:
                    vals = [rnd.choice([s for s, g in STATE_REGION.items() if g == p] or ["NY"]) for p in pv]
                else:
                    vals = make_values(gen, n, rnd, fmt, parent_vals=pv, start=start)
                if r["role"] == "key" and surr and kind == "dim":
                    vals = [str(i + 1) for i in range(n)]
                    cname = sk_name(r, style, skw, rnd)
                elif r["role"] == "key":
                    vals = make_values(gen, n, rnd, fmt)
                    cname = column_name(r, style, rnd)
                else:
                    cname = column_name(r, style, rnd)
            if style.get("col_prefix") == "alias":
                cname = "".join(w[0] for w in split_words(t)) + "_" + cname
            while cname in used:
                cname += "_2"
            used.add(cname)
            colvals[r["column"]] = vals
            if r["role"] == "key":
                keyvals[(t, r["column"])] = vals
            decl_pk = r["role"] == "key" and rnd.random() < 0.7
            fk = None
            if gen.startswith("ref:"):
                rt, rc = gen[4:].split(".")
                target = "%s.%s" % (names[rt], cname_of(tables, names[rt], rc))
                if rnd.random() < 0.5:
                    fk = target
            dtype = r["dtype"]
            if surr and (r["role"] in ("fk",) or (r["role"] == "key" and kind == "dim")
                         or (r["role"] == "date" and gen.startswith("ref:"))):
                dtype = "int"
            cols.append({"name": cname, "type": sql_type(dtype, style, rnd), "pk": decl_pk, "fk": fk,
                         "values": vals, "_row": r})
        if kind == "fact":
            for r in rnd.sample(tech, rnd.randint(0, 2)):
                cname = column_name(r, style, rnd)
                if cname in used:
                    continue
                used.add(cname)
                cols.append({"name": cname, "type": sql_type(r["dtype"], style, rnd), "pk": False, "fk": None,
                             "values": make_values(r["gen"], n, rnd, fmt), "_row": r})
        rnd.shuffle(cols) if rnd.random() < 0.2 else None
        for c in cols:
            r = c.pop("_row")
            subj = "column:%s.%s" % (tname, c["name"])
            c["_canon"] = r["column"]
            T(subj, "role", r["role"])
            if r["summarize"]:
                T(subj, "summarize", r["summarize"])
            T(subj, "caption", r["caption"])
            T(subj, "folder", r["folder"])
            hide = r["role"] in ("technical", "fk") or (r["role"] == "key" and kind == "fact") or \
                (r["role"] == "date" and r["gen"].startswith("ref:") and use_cal)
            T(subj, "hidden", "true" if hide else "false")
            if r["description"]:
                T(subj, "description", r["description"])
        tables.append({"name": tname, "rows": n, "columns": cols, "_canon": t})
    # relationships and hierarchies, now that every name is known
    for tb in tables:
        for c in tb["columns"]:
            r = next((x for x in vocab if x["table"] in (tb["_canon"], "*") and x["column"] == c["_canon"]), None)
            if r is None:
                continue
            g = r["gen"]
            if g.startswith("ref:") and (r["role"] == "fk" or use_cal):
                rt, rc = g[4:].split(".")
                dt_ = next(x for x in tables if x["_canon"] == rt)
                dc = next(x for x in dt_["columns"] if x["_canon"] == rc)
                T("relationship:%s.%s->%s.%s" % (tb["name"], c["name"], dt_["name"], dc["name"]), "active", "true")
            if r["parent"] and tb["_canon"] in dims:
                pc = next((x for x in tb["columns"] if x["_canon"] == r["parent"]), None)
                if pc:
                    T("hierarchy:%s.%s>%s" % (tb["name"], pc["name"], c["name"]), "levels",
                      json.dumps([pc["name"], c["name"]]))
    for tb in tables:
        tb.pop("_canon")
        for c in tb["columns"]:
            c.pop("_canon")
            c["values"] = c["values"][:200]
    return {"id": wid, "domain": domain, "style": style["id"], "tables": tables, "truth": truth}


def cname_of(tables, tname, canon):
    for t in tables:
        if t["name"] == tname:
            for c in t["columns"]:
                if c.get("_canon") == canon:
                    return c["name"]
    return canon


def sk_name(keyrow, style, skw, rnd, role=False):
    """An integer surrogate key's name: the key's words with its last id-word swapped for sk or key
    ('customer_id' -> 'customer_sk', 'CustomerKey'); a fact may put a role in front ('sold_date_sk')."""
    words = split_words(keyrow["column"])
    if words[-1] in ("id", "code", "key", "no", "barcode"):
        words = words[:-1] or words
    if role and rnd.random() < 0.15:
        words = [rnd.choice(["primary", "home", "current", "billing", "sold"])] + words
    return style_name(words + [skw], style, rnd)


def fk_name(keyrow, style, rnd):
    """How a fact names its copy of a dimension key: usually the key's own name or one of its other names; sometimes
    with a role in front or behind, as warehouses do ('home_school_code', 'payer_code_on_svc')."""
    name = column_name(keyrow, style, rnd)
    u = rnd.random()
    if u < 0.12:
        name = style_name(split_words(rnd.choice(["primary", "home", "current", "billing"])) + [name], style, rnd)
    elif u < 0.2:
        name = style_name([name] + split_words(rnd.choice(["on_svc", "at_txn", "ref", "fk"])), style, rnd)
    return name


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--domains", required=True, help="comma-separated domains from vocab.csv")
    ap.add_argument("--n", type=int, default=100, help="warehouses per domain")
    ap.add_argument("--seed", type=int, default=1)
    x = ap.parse_args(argv)
    vocab, styles = load("vocab.csv"), load("styles.csv")
    rnd = random.Random(x.seed)
    with open(x.out, "w", encoding="utf-8") as f:
        k = 0
        for d in x.domains.split(","):
            for _ in range(x.n):
                f.write(json.dumps(warehouse(vocab, styles, d, rnd, "%s-%d-%d" % (d, x.seed, k))) + "\n")
                k += 1
    print("wrote %d warehouses to %s" % (k, x.out))


if __name__ == "__main__":
    main()
