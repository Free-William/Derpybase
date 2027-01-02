"""Relationships do the work: links between columns and between values, found in the data, proposed as rows.

Reads a folder of delivered files (one subfolder per drop, a MANIFEST.csv naming each file's feed), and runs the
relationship kinds in rows/relations.csv over them. Every result is a *proposal*: a row with origin `inferred` and
approval `proposed`, naming the records it rests on. Nothing is changed, filled or dropped here; a person or a named
policy decides.

The thresholds are rows (rows/settings.csv), and so are the normalizers that say when two spellings are one value
(rows/normalizers.csv: SQL expressions run by SQLite, and character translations). Each relation's count is also
written as SQL over tall cells in rows/checks.csv; `relate.py twin` runs those and test_relate.py holds the two equal.

    python relate.py run --staging /tmp/gw/staging --out /tmp/relate
    python relate.py twin --staging /tmp/gw/staging --out /tmp/relate
"""
import argparse
import collections
import csv
import datetime
import os
import re
import sqlite3
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
csv.field_size_limit(1 << 24)


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


SETTINGS = {r["setting"]: float(r["value"]) for r in rows("settings.csv")}
NORMALIZERS = rows("normalizers.csv")
SQL_NORMS = [r["normalizer"] for r in NORMALIZERS if r["kind"] == "sql"]
USE = {u: [r["normalizer"] for r in NORMALIZERS if r["kind"] == "sql" and u in r["use_for"].split("|")]
       for u in ("link", "alias", "transform")}
RELATIONS = {r["relation"]: r for r in rows("relations.csv")}
PATTERNS = {r["pattern"]: r["regex"] for r in rows("patterns.csv")}
DATE_SHAPES = {r["shape"]: r["format"] for r in rows("date-shapes.csv")}
PROPOSAL_COLUMNS = ["proposal", "relation", "action", "feed", "column", "other_feed", "other_column", "normalizer",
                    "value", "other_value", "support", "rests_on", "count", "evidence", "drop", "origin", "approval"]
MAX_EVIDENCE = 25
# what counts as blank space around a value, here and in every SQL row (trim(x, char(32, 9, 10, 13))): a tab-only
# cell is blank on both sides (cross-family review: Python strip() and SQLite trim() disagreed on tabs)
WS = " \t\n\r"


# ---------------------------------------------------------------- normalizers (the rows are the only copy)

class Norm:
    """Applies the normalizer rows. SQL normalizers run in SQLite; translations use the character map their row
    gives. Results are cached per value."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.spec = {r["normalizer"]: r for r in NORMALIZERS}
        self.cache = {n: {} for n in self.spec}
        self.tables = {n: str.maketrans(r["from"], r["to"]) for n, r in self.spec.items() if r["kind"] == "translate"}

    def many(self, name, values):
        c = self.cache[name]
        todo = [v for v in set(values) if v not in c]
        if todo:
            r = self.spec[name]
            if r["kind"] == "translate":
                for v in todo:
                    c[v] = v.translate(self.tables[name])
            else:
                self.db.execute("DROP TABLE IF EXISTS t")
                self.db.execute("CREATE TEMP TABLE t (v TEXT)")
                self.db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in todo])
                for v, n in self.db.execute("SELECT v, %s FROM t" % r["sql"]):
                    c[v] = n if n is not None else ""
        return c

    def one(self, name, v):
        return self.many(name, [v])[v]


# ---------------------------------------------------------------- reading the drops

LOADED = {}


def load(staging):
    """Every delivered file as records: {feed: [record]}, a record being {column: value} plus _drop, _file, _line.
    A byte-order mark is read past; a repeated header stays in the values (the echo relation finds it)."""
    feeds = collections.defaultdict(list)
    LOADED.update(missing=[], files=0)
    with open(os.path.join(staging, "MANIFEST.csv"), newline="", encoding="utf-8-sig") as f:
        manifest = list(csv.DictReader(f))
    for m in manifest:
        path = os.path.join(staging, m["delivery_month"], m["file"])
        if not os.path.exists(path):
            LOADED["missing"].append("%s/%s" % (m["delivery_month"], m["file"]))   # said in the receipts, not skipped quietly
            continue
        LOADED["files"] += 1
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if not header:
                continue
            for i, line in enumerate(reader, start=2):
                rec = {c: (line[j] if j < len(line) else "") for j, c in enumerate(header)}
                rec["_drop"], rec["_file"], rec["_line"] = m["delivery_month"], m["file"], i
                if len(line) > len(header) and any(x.strip(WS) for x in line[len(header):]):
                    rec["_extra"] = line[len(header):]      # values past the header: kept, and proposed as a hold
                feeds[m["feed"]].append(rec)
    return dict(feeds)


def columns(recs):
    seen = {}
    for r in recs:
        for c in r:
            if not c.startswith("_"):
                seen.setdefault(c, None)
    return list(seen)


def as_day(v, shape):
    fmt = DATE_SHAPES.get(shape)
    if not fmt:
        return None
    try:
        return datetime.datetime.strptime(v, fmt).strftime("%Y-%m-%d")
    except ValueError:
        return None


def number(v):
    try:
        return float(v)
    except ValueError:
        return None


class Profile:
    """What each column is, read from its values alone: distinct values, fill, shapes and a kind (date, amount,
    code, text). The kind decides which relations a column can take part in."""

    def __init__(self, feeds, norm):
        self.col = {}
        for feed, recs in feeds.items():
            drops = collections.defaultdict(list)
            for r in recs:
                drops[r["_drop"]].append(r)
            for c in columns(recs):
                filled = [r[c] for r in recs if r.get(c, "").strip(WS) != ""]
                sm = norm.many("shape", filled)
                shapes = collections.Counter(sm[v] for v in filled)
                top = shapes.most_common(1)[0][0] if shapes else ""
                n = len(filled)
                k = int(SETTINGS["kind_sample"])
                datey = sum(1 for v in filled[:k] if as_day(v, sm[v])) * n / max(1, min(n, k)) if n else 0
                amounty = sum(n for s, n in shapes.items() if re.fullmatch(PATTERNS["amount_shape"], s))
                n = len(filled)
                kind = ("date" if n and datey >= SETTINGS["kind_share"] * n else
                        "amount" if n and amounty >= SETTINGS["kind_share"] * n else
                        "code" if n and (len(shapes) <= SETTINGS["code_max_shapes"] or shapes[top] >= SETTINGS["code_top_share"] * n) else "text")
                per_drop = [[r[c] for r in d if r.get(c, "")] for d in drops.values()]
                total = sum(len(v) for v in per_drop)
                unique = sum(len(set(v)) for v in per_drop)
                distinct = set(filled)
                keyish = len(distinct) >= SETTINGS["min_distinct_link"] and total > 0 and unique >= SETTINGS["keyish_share"] * total
                self.col[(feed, c)] = {
                    "distinct": distinct, "fill": n / max(1, len(recs)), "shapes": shapes, "kind": kind,
                    "keyish": keyish,
                    # a roster names each thing once a drop and names it again drop after drop
                    # (a short delivery: as many drops as it has, but at least two, or nothing is told apart)
                    "roster": keyish and unique >= min(SETTINGS["roster_drops_per_key"],
                                                       max(2, sum(1 for v in per_drop if v))) * len(distinct)}


# ---------------------------------------------------------------- the relations

class Run:
    def __init__(self, feeds):
        self.t0 = time.time()
        self.feeds, self.norm = feeds, Norm()
        self.prof = Profile(feeds, self.norm)
        self.proposals, self.receipts, self.links = [], [], []
        self.receipt("profile", "%d feeds, %d records" % (len(feeds), sum(len(v) for v in feeds.values())),
                     "%d columns" % len(self.prof.col),
                     "manifest names %d files that are not there: %s" % (len(LOADED["missing"]), " ".join(LOADED["missing"][:20]))
                     if LOADED.get("missing") else "")

    def receipt(self, relation, read, wrote, detail=""):
        self.receipts.append({"step": len(self.receipts) + 1, "relation": relation, "read": read, "wrote": wrote,
                              "detail": detail, "seconds": round(time.time() - self.t0, 1)})

    def propose(self, relation, action, evidence=(), **kw):
        r = dict.fromkeys(PROPOSAL_COLUMNS, "")
        r.update(kw)
        r["proposal"] = "P%06d" % (len(self.proposals) + 1)
        r["relation"], r["action"] = relation, action
        r["origin"], r["approval"] = RELATIONS[relation]["origin"], RELATIONS[relation]["approval"]
        evidence = list(evidence)
        r["count"] = r["count"] or len(evidence)
        r["evidence"] = "|".join(evidence[:MAX_EVIDENCE])
        self.proposals.append(r)
        return r

    @staticmethod
    def ev(rec):
        return "%s:%s" % (rec["_file"], rec["_line"])

    def kind(self, feed, c):
        return self.prof.col[(feed, c)]["kind"]

    # ---- same_as: two columns are one thing, because their values say so
    def same_as(self):
        cand = [k for k, p in self.prof.col.items()
                if len(p["distinct"]) >= SETTINGS["min_distinct_link"] and p["kind"] != "amount"
                and sum(map(len, p["distinct"])) >= SETTINGS["min_link_value_length"] * len(p["distinct"])]
        found = {}
        for n in USE["link"]:
            sets = {}
            for k in cand:
                m = self.norm.many(n, self.prof.col[k]["distinct"])
                sets[k] = frozenset(m[v] for v in self.prof.col[k]["distinct"]) - {""}
            index = collections.defaultdict(list)
            for k, s in sets.items():
                for v in s:
                    index[v].append(k)
            pair = collections.Counter()
            for ks in index.values():
                if len(ks) > 60:       # a value in that many columns (a common date) says nothing about one pair
                    continue
                for i in range(len(ks)):
                    for j in range(i + 1, len(ks)):
                        pair[(ks[i], ks[j])] += 1
            for (a, b), shared in pair.items():
                key = tuple(sorted((a, b)))
                if key in found:
                    continue
                small = min(len(sets[a]), len(sets[b]))
                if small and shared / small >= SETTINGS["min_overlap_link"]:
                    found[key] = (n, shared / small, shared)
        for (a, b), (n, ov, shared) in sorted(found.items()):
            ka, kb = self.kind(*a), self.kind(*b)
            link = {"a": a, "b": b, "normalizer": n, "overlap": round(ov, 3), "shared": shared,
                    "kind": "domain" if "date" in (ka, kb) else "key" if (self.prof.col[a]["keyish"] or
                                                                           self.prof.col[b]["keyish"]) else "same"}
            self.links.append(link)
            if link["kind"] != "domain":
                self.propose("same_as", "link", feed=a[0], column=a[1], other_feed=b[0], other_column=b[1],
                             normalizer=n, support=link["overlap"], rests_on=shared, value=link["kind"])
        self._outside()
        self.receipt("same_as", "%d columns x %d normalizers" % (len(cand), len(SQL_NORMS)),
                     "%d links (%d date domains, not proposed)" % (len(found), sum(l["kind"] == "domain" for l in self.links)))

    def _outside(self):
        """A linked column whose values are almost all in a key column (a roster): the few that aren't are records
        pointing at something nobody has sent."""
        for link in self.links:
            if link["kind"] != "key":
                continue
            for a, b in ((link["a"], link["b"]), (link["b"], link["a"])):
                if not self.prof.col[b]["roster"] or a[0] == b[0]:
                    continue
                n = link["normalizer"]
                mb = self.norm.many(n, self.prof.col[b]["distinct"])
                have = {mb[v] for v in self.prof.col[b]["distinct"]}
                ma = self.norm.many(n, self.prof.col[a]["distinct"])
                missing = sorted(v for v in self.prof.col[a]["distinct"] if ma[v] and ma[v] not in have)
                if not missing or len(missing) > (1 - SETTINGS["min_overlap_link"]) * len(self.prof.col[a]["distinct"]):
                    continue
                for v in missing:
                    recs = [r for r in self.feeds[a[0]] if r.get(a[1], "") == v]
                    self.propose("same_as", "not found", feed=a[0], column=a[1], other_feed=b[0], other_column=b[1],
                                 normalizer=n, value=v, drop=min(r["_drop"] for r in recs),
                                 evidence=[self.ev(r) for r in recs])

    # ---- crosswalk and fill: records joined through a key link
    def _index(self, feed, col, n):
        idx = collections.defaultdict(dict)
        for r in self.feeds[feed]:
            v = r.get(col, "")
            if v:
                idx[self.norm.one(n, v)][r["_drop"]] = r
        return idx

    def crosswalk(self):
        maps = 0
        for link in self.links:
            (fa, ca), (fb, cb) = link["a"], link["b"]
            if fa == fb or link["kind"] != "key" or not (self.prof.col[link["a"]]["keyish"] and
                                                        self.prof.col[link["b"]]["keyish"]):
                continue
            ia, ib = self._index(fa, ca, link["normalizer"]), self._index(fb, cb, link["normalizer"])
            joined = []
            for k in set(ia) & set(ib):
                common = sorted(set(ia[k]) & set(ib[k]))
                if common:
                    # at most three drops per key (first, middle, last): a cost bound; a map that holds in those
                    # holds in the rest often enough, and the holds it proposes still name their own drops
                    picks = sorted({common[0], common[len(common) // 2], common[-1]})
                    joined += [(k, ia[k][d], ib[k][d]) for d in picks]
                else:
                    joined.append((k, ia[k][max(ia[k])], ib[k][max(ib[k])]))
            if len(joined) < SETTINGS["min_pairs_map"]:
                continue
            cols_a = [c for c in columns(self.feeds[fa]) if c != ca and self.kind(fa, c) != "amount"]
            cols_b = [c for c in columns(self.feeds[fb]) if c != cb and self.kind(fb, c) != "amount"]
            for x in cols_a:
                for y in cols_b:
                    maps += self._one_map(link, fa, x, fb, y, joined)
        self.receipt("crosswalk", "key links across feeds", "%d maps or transforms" % maps)

    def _one_map(self, link, fa, x, fb, y, joined):
        both, gaps = [], []
        for k, ra, rb in joined:
            va, vb = ra.get(x, "").strip(WS), rb.get(y, "").strip(WS)
            if va and vb:
                both.append((k, va, vb, ra, rb))
            elif va or vb:
                gaps.append((k, va, vb, ra, rb))
        if len(both) < SETTINGS["min_pairs_map"]:
            return 0
        need = SETTINGS["min_support_map"]
        # a transform: the two sides are one value under a normalizer
        for n in USE["transform"]:
            ma, mb = self.norm.many(n, [p[1] for p in both]), self.norm.many(n, [p[2] for p in both])
            agree = [p for p in both if ma[p[1]] == mb[p[2]] and ma[p[1]] != ""]
            if len(agree) >= need * len(both) and len({p[1] for p in both}) > 1:
                bad = [p for p in both if ma[p[1]] != mb[p[2]]]
                self._found_map(link, "transform", fa, x, fb, y, n, len(agree) / len(both), len(both), bad, gaps,
                                lambda v, n=n: v if n in ("as_is", "trim") else None)
                return 1
        # a code map: each value on one side decides the value on the other
        va_set = {p[1] for p in both}
        if len(va_set) > SETTINGS["max_map_codes"] or len({p[2] for p in both}) < 2 or len(va_set) < 2:
            return 0
        by = collections.defaultdict(collections.Counter)
        for p in both:
            by[p[1]][p[2]] += 1
        if len(both) < SETTINGS["min_pairs_per_group"] * len(by):
            return 0          # groups of one agree with anything: a map needs repeats to mean something
        mapping = {a: c.most_common(1)[0][0] for a, c in by.items()}
        agree = sum(c[mapping[a]] for a, c in by.items())
        # the map must explain the other side's variety, not just its most common value
        base = collections.Counter(p[2] for p in both).most_common(1)[0][1]
        if (agree < need * len(both) or base >= need * len(both)
                or (agree - base) < SETTINGS["min_map_lift"] * (len(both) - base)):
            return 0
        bad = [p for p in both if mapping[p[1]] != p[2]]
        r = self._found_map(link, "map", fa, x, fb, y, "", agree / len(both), len(both), bad, gaps, mapping.get)
        for a, b in sorted(mapping.items()):
            self.propose("crosswalk", "map row", feed=fa, column=x, other_feed=fb, other_column=y, value=a,
                         other_value=b, support=round(by[a][b] / sum(by[a].values()), 4), rests_on=sum(by[a].values()))
        return 1

    def _found_map(self, link, how, fa, x, fb, y, n, support, rests, bad, gaps, predict):
        self.propose("crosswalk", how, feed=fa, column=x, other_feed=fb, other_column=y, normalizer=n,
                     support=round(support, 4), rests_on=rests, value="through %s.%s = %s.%s" % (
                         link["a"][0], link["a"][1], link["b"][0], link["b"][1]))
        for k, va, vb, ra, rb in bad:
            self.propose("crosswalk", "hold", feed=fa, column=x, other_feed=fb, other_column=y, normalizer=n,
                         value=va, other_value=vb, drop=ra["_drop"], evidence=[self.ev(ra), self.ev(rb)])
        for k, va, vb, ra, rb in gaps:
            guess = predict(va) if va else None
            if va and guess:      # feed A knows it, feed B left it blank
                self.propose("fill", "fill", feed=fb, column=y, other_feed=fa, other_column=x, value=guess,
                             drop=rb["_drop"], evidence=[self.ev(rb), self.ev(ra)], normalizer=n)
            elif vb and how == "transform" and n in ("as_is", "trim"):
                self.propose("fill", "fill", feed=fa, column=x, other_feed=fb, other_column=y, value=vb,
                             drop=ra["_drop"], evidence=[self.ev(ra), self.ev(rb)], normalizer=n)

    # ---- depends: within a feed, X decides Y
    def depends(self):
        xs = {l["a"] for l in self.links if l["kind"] == "key"} | {l["b"] for l in self.links if l["kind"] == "key"}
        xs |= {k for k, p in self.prof.col.items() if p["keyish"]}
        found = 0
        for feed, recs in self.feeds.items():
            cols = columns(recs)
            for x in [c for c in cols if (feed, c) in xs and self.kind(feed, c) == "code"]:
                groups = collections.defaultdict(lambda: collections.defaultdict(set))
                for r in recs:
                    v = r.get(x, "")
                    if v:
                        groups[v]["_r"].add(id(r))
                if len(groups) < SETTINGS["min_groups_depends"]:
                    continue
                for y in cols:
                    if y == x or self.kind(feed, y) == "amount":
                        continue
                    found += self._one_dependency(feed, recs, x, y)
        self.receipt("depends", "key and linked columns per feed", "%d dependencies" % found)

    def _one_dependency(self, feed, recs, x, y):
        per = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in recs:
            vx, vy = r.get(x, ""), r.get(y, "").strip(WS)
            if vx and vy:
                per[vx][r["_drop"]].append((vy, r))
        if len(per) < SETTINGS["min_groups_depends"]:
            return 0
        # a group seen once agrees with any rule, so only groups seen at least twice can support one
        seen = [d for d in per.values() if sum(len(rs) for rs in d.values()) >= SETTINGS["min_pairs_per_group"]]
        if len(seen) < SETTINGS["min_groups_depends"]:
            return 0
        single = sum(1 for d in seen if len({v for rs in d.values() for v, _ in rs}) == 1)
        support = single / len(seen)
        ys = {v for d in per.values() for rs in d.values() for v, _ in rs}
        if support < SETTINGS["min_support_depends"] or support == 1 or len(ys) < 2:
            return 0
        self.propose("depends", "rule", feed=feed, column=x, other_column=y, support=round(support, 4),
                     rests_on=len(seen))
        for vx, d in per.items():
            vals = {v for rs in d.values() for v, _ in rs}
            if len(vals) == 1:
                continue
            drops = sorted(d)
            same_drop = any(len({v for v, _ in d[dr]}) > 1 for dr in drops)
            seq = [d[dr][0][0] for dr in drops]
            changes = sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1])
            evidence = [self.ev(r) for dr in drops for v, r in d[dr]]
            if same_drop or changes > 1:
                self.propose("depends", "hold", feed=feed, column=x, other_column=y, value=vx,
                             other_value="|".join(sorted(vals)), drop=drops[0], evidence=evidence)
            else:
                at = next(drops[i] for i in range(1, len(seq)) if seq[i] != seq[i - 1])
                self.propose("depends", "succession", feed=feed, column=x, other_column=y, value=vx,
                             other_value="%s until %s, then %s" % (seq[0], at, seq[-1]), drop=at, evidence=evidence)
        return 1

    # ---- joined: a code on a record and a fact about the thing the record points at
    def joined(self):
        """Through a key link from a record (a claim) to the thing it names (a member, in a roster), learn which codes
        come almost only with one value of a property (a procedure that comes with one sex; a code that comes with one
        birth decade). The rare records that break such a pattern are proposed as holds: contradictions that are
        fine alone and odd together, found without anyone writing the rule."""
        best = {}
        for link in self.links:
            if link["kind"] != "key":
                continue
            for a, b in ((link["a"], link["b"]), (link["b"], link["a"])):
                if a[0] == b[0] or not self.prof.col[b]["roster"] or self.prof.col[a]["keyish"]:
                    continue
                # the thing a record points at: the roster that holds the most of the record's ids, then the biggest
                mb = self.norm.many(link["normalizer"], self.prof.col[b]["distinct"])
                have = {mb[v] for v in self.prof.col[b]["distinct"]}
                ma = self.norm.many(link["normalizer"], self.prof.col[a]["distinct"])
                held = sum(1 for v in self.prof.col[a]["distinct"] if ma[v] in have) / len(self.prof.col[a]["distinct"])
                score = (round(held, 2), len(self.prof.col[b]["distinct"]))
                if a not in best or score > best[a][0]:
                    best[a] = (score, b, link["normalizer"])
        n = 0
        for a, (_, b, nm) in sorted(best.items()):
            dim = {}          # each thing's latest roster row: a code is compared with what the roster says now
            for r in self.feeds[b[0]]:
                k = self.norm.one(nm, r.get(b[1], ""))
                if k and (k not in dim or r["_drop"] > dim[k]["_drop"]):
                    dim[k] = r
            props = []
            for y in columns(self.feeds[b[0]]):
                q = self.prof.col[(b[0], y)]
                if y == b[1] or q["fill"] < SETTINGS["joined_property_fill"] or q["kind"] == "amount":
                    continue
                if q["kind"] == "date":
                    props.append((y, "band"))
                elif 2 <= len(q["distinct"]) <= SETTINGS["max_property_values"]:
                    props.append((y, "as_is"))
            ids = {l["a"] for l in self.links if l["kind"] == "key"} | {l["b"] for l in self.links if l["kind"] == "key"}
            xs = [c for c in columns(self.feeds[a[0]]) if self.prof.col[(a[0], c)]["kind"] == "code"
                  and not self.prof.col[(a[0], c)]["keyish"] and c != a[1] and (a[0], c) not in ids
                  and 2 <= len(self.prof.col[(a[0], c)]["distinct"]) <= SETTINGS["max_joined_codes"]]
            pairs = [(r, dim.get(self.norm.one(nm, r.get(a[1], "")))) for r in self.feeds[a[0]]]
            pairs = [(r, d) for r, d in pairs if d]
            for y, how in props:
                band = self.norm.many(how, [d.get(y, "") for _, d in pairs])
                everyone = collections.Counter(band.get(d.get(y, ""), "") for d in dim.values()) - collections.Counter({"": 10**9})
                total = sum(everyone.values()) or 1
                for x in xs:
                    by = collections.defaultdict(list)
                    for r, d in pairs:
                        vx, vy = r.get(x, "").strip(WS), band.get(d.get(y, ""), "")
                        if vx and vy:
                            by[vx].append((vy, r, d))
                    for vx, obs in by.items():
                        if len(obs) < SETTINGS["min_joined_support"]:
                            continue
                        c = collections.Counter(v for v, _, _ in obs)
                        top, k = c.most_common(1)[0]
                        if k == len(obs) or k < SETTINGS["min_joined_share"] * len(obs):
                            continue
                        # a property rare for this code is a contradiction only if it is common among everyone
                        odd = {v for v, cv in c.items() if v != top and
                               everyone[v] / total * len(obs) >= SETTINGS["joined_surprise"] * cv}
                        if not odd:
                            continue
                        n += 1
                        for v, r, d in obs:
                            if v in odd:
                                self.propose("joined", "hold", feed=a[0], column=x, other_feed=b[0], other_column=y,
                                             normalizer=how, value=vx, other_value="%s (usually %s: %d of %d)" % (
                                                 v, top, k, len(obs)), drop=r["_drop"],
                                             evidence=[self.ev(r), self.ev(d)])
        self.receipt("joined", "%d record-to-thing links" % len(best), "%d codes with a rare exception" % n)

    # ---- unique: a column that names one record, and the records that share a name
    def unique(self):
        n = 0
        for (feed, c), p in self.prof.col.items():
            if p["kind"] != "code" or len(p["distinct"]) < SETTINGS["min_groups_depends"]:
                continue
            recs = collections.defaultdict(list)
            for r in self.feeds[feed]:
                v = r.get(c, "")
                if v:
                    recs[v].append(r)
            once = sum(1 for rs in recs.values() if len(rs) == 1)
            if once < SETTINGS["min_unique_share"] * len(recs) or once == len(recs):
                continue
            n += 1
            self.propose("unique", "rule", feed=feed, column=c, support=round(once / len(recs), 4), rests_on=len(recs))
            for v, rs in recs.items():
                if len(rs) < 2:
                    continue
                same = len({tuple((k, x) for k, x in r.items() if not k.startswith("_")) for r in rs}) == 1
                self.propose("unique", "resend" if same else "version", feed=feed, column=c, value=v,
                             drop=min(r["_drop"] for r in rs), evidence=[self.ev(r) for r in rs])
        self.receipt("unique", "code columns per feed", "%d columns that name one record" % n)

    # ---- order: two dates in one record
    def order(self):
        n = 0
        for feed, recs in self.feeds.items():
            dates = [c for c in columns(recs) if self.kind(feed, c) == "date"]
            if len(dates) < 2:
                continue
            days = []
            for r in recs:
                d = {}
                for c in dates:
                    v = r.get(c, "")
                    if v:
                        d[c] = as_day(v, self.norm.one("shape", v))
                days.append((r, d))
            for a in dates:
                for b in dates:
                    if a == b:
                        continue
                    both = [(r, d[a], d[b]) for r, d in days if d.get(a) and d.get(b)]
                    if len(both) < SETTINGS["min_records_order"]:
                        continue
                    lt = sum(1 for _, x, y in both if x < y)
                    gt = sum(1 for _, x, y in both if x > y)
                    need = SETTINGS["min_support_order"]
                    if len(both) - lt - gt >= need * len(both):
                        # the two are the same day: equality is the rule and both directions are exceptions
                        if a > b or lt + gt == 0:
                            continue
                        bad = [r for r, x, y in both if x != y]
                        say = "%s is the same day as %s" % (a, b)
                    elif gt <= (1 - need) * len(both) and lt > gt:
                        bad = [r for r, x, y in both if x > y]
                        say = "%s is never after %s" % (a, b)
                    else:
                        continue
                    n += 1
                    self.propose("order", "check", feed=feed, column=a, other_column=b, value=say,
                                 support=round(1 - len(bad) / len(both), 5), rests_on=len(both), count=len(bad))
                    for r in bad:
                        self.propose("order", "hold", feed=feed, column=a, other_column=b, value=r[a],
                                     other_value=r[b], drop=r["_drop"], evidence=[self.ev(r)])
        self.receipt("order", "date columns per feed", "%d orders" % n)

    # ---- alias: a rare spelling of a common value
    def alias(self):
        n = 0
        for (feed, c), p in self.prof.col.items():
            if p["kind"] not in ("code", "text") or len(p["distinct"]) < 2:
                continue
            counts = collections.Counter(r[c] for r in self.feeds[feed] if r.get(c, ""))
            done = set()
            for nm in USE["alias"]:
                m = self.norm.many(nm, counts)
                groups = collections.defaultdict(list)
                for v in counts:
                    groups[m[v]].append(v)
                for g in groups.values():
                    if len(g) < 2:
                        continue
                    canon = max(g, key=lambda v: (counts[v], v))
                    for v in g:
                        if v == canon or v in done or counts[canon] < SETTINGS["min_alias_ratio"] * counts[v]:
                            continue
                        done.add(v)
                        n += 1
                        ev = [self.ev(r) for r in self.feeds[feed] if r.get(c, "") == v]
                        self.propose("alias", "alias", feed=feed, column=c, normalizer=nm, value=v,
                                     other_value=canon, rests_on=counts[canon], evidence=ev,
                                     drop=min(r["_drop"] for r in self.feeds[feed] if r.get(c, "") == v))
        self.receipt("alias", "code and text columns", "%d aliases" % n)

    # ---- drift: a drop that breaks from its column's history, and columns that arrive midstream
    def drift(self):
        n = 0
        for feed, recs in self.feeds.items():
            drops = collections.OrderedDict()
            for r in sorted(recs, key=lambda r: r["_drop"]):
                drops.setdefault(r["_drop"], []).append(r)
            order = list(drops)
            for c in columns(recs):
                first = next(d for d in order if any(c in r for r in drops[d]))
                if first != order[0]:
                    n += 1
                    self.propose("drift", "column added", feed=feed, column=c, drop=first,
                                 evidence=sorted({r["_file"] for r in drops[first]}))
                hist, hist_drops, nums = collections.Counter(), 0, []
                kind = self.kind(feed, c)
                prev_top = None
                for d in order:
                    vals = [r[c] for r in drops[d] if r.get(c, "").strip(WS)]
                    sm = self.norm.many("shape", vals)
                    shapes = collections.Counter(sm[v] for v in vals)
                    top, cnt = shapes.most_common(1)[0] if shapes else (None, 0)
                    files = sorted({r["_file"] for r in drops[d]})
                    if (hist_drops >= SETTINGS["min_drops_history"] and len(vals) >= SETTINGS["drift_min_values"] and cnt >= SETTINGS["drift_top_share"] * len(vals)
                            and hist[top] < SETTINGS["drift_shape_share"] * sum(hist.values()) and top != prev_top):
                        n += 1
                        self.propose("drift", "hold", feed=feed, column=c, drop=d, value="shape " + top,
                                     other_value="was " + hist.most_common(1)[0][0], evidence=files)
                    if kind == "amount":
                        here = [abs(x) for x in (number(v) for v in vals) if x]
                        if hist_drops >= SETTINGS["min_drops_history"] and len(here) >= SETTINGS["drift_min_amounts"] and nums:
                            ratio = statistics.median(here) / statistics.median(nums)
                            if ratio >= SETTINGS["drift_size_ratio"] or ratio <= 1 / SETTINGS["drift_size_ratio"]:
                                n += 1
                                self.propose("drift", "hold", feed=feed, column=c, drop=d,
                                             value="median %.2f" % statistics.median(here),
                                             other_value="was %.2f" % statistics.median(nums),
                                             support=round(ratio, 2), evidence=files)
                                continue      # a drop held for size doesn't teach the history what size is
                        nums += here
                    hist.update(shapes)
                    hist_drops += 1 if vals else 0
                    prev_top = top
        self.receipt("drift", "every column, drop by drop", "%d drifts" % n)

    # ---- echo: metadata in the values (and values with no column to belong to)
    def echo(self):
        n = 0
        for feed, recs in self.feeds.items():
            for r in recs:
                if r.get("_extra"):
                    n += 1
                    self.propose("echo", "extra values", feed=feed, drop=r["_drop"], value="|".join(r["_extra"]),
                                 other_value="%d values past the header" % len(r["_extra"]), evidence=[self.ev(r)])
                cols = [c for c in r if not c.startswith("_")]
                if cols and sum(r[c].strip(WS).lower() == c.lower() for c in cols) >= len(cols) / 2:
                    n += 1
                    self.propose("echo", "hold", feed=feed, drop=r["_drop"], value="header row inside the file",
                                 evidence=[self.ev(r)])
        self.receipt("echo", "every record", "%d header echoes" % n)

    # ---- twin: two keys, one set of facts
    def twin(self):
        n = 0
        # ids shared with other feeds are what differs between twins, so they never count as identifying facts
        ids = {l["a"] for l in self.links if l["kind"] == "key"} | {l["b"] for l in self.links if l["kind"] == "key"}
        for (feed, key), p in self.prof.col.items():
            if not p["roster"] or p["kind"] != "code":
                continue          # twins are two ids for one thing a roster names; a claim id's repeats are versions
            latest = {}
            changes = collections.defaultdict(lambda: collections.defaultdict(set))
            for r in self.feeds[feed]:
                k = r.get(key, "")
                if not k:
                    continue
                if k not in latest or r["_drop"] >= latest[k]["_drop"]:
                    latest[k] = r
                for c in r:
                    if not c.startswith("_"):
                        changes[c][k].add(r[c])
            if len(latest) < SETTINGS["min_distinct_link"]:
                continue
            ident = []
            for c in columns(self.feeds[feed]):
                q = self.prof.col[(feed, c)]
                if c == key or q["fill"] < SETTINGS["twin_fill"] or q["kind"] == "amount":
                    continue
                stable = sum(1 for vs in changes[c].values() if len(vs) == 1) / max(1, len(changes[c]))
                spread = len({r.get(c, "") for r in latest.values()}) / len(latest)
                if stable >= SETTINGS["twin_stable"] and spread >= SETTINGS["twin_spread"] and (feed, c) not in ids:
                    ident.append(c)
            if len(ident) < SETTINGS["twin_min_columns"]:
                continue
            groups = collections.defaultdict(list)
            for k, r in latest.items():
                groups[tuple(self.norm.one("no_punct", r.get(c, "")) for c in ident)].append(r)
            for sig, rs in groups.items():
                if len(rs) > 1:
                    n += 1
                    self.propose("twin", "same entity", feed=feed, column=key,
                                 value="|".join(sorted(r[key] for r in rs)), other_value=" + ".join(ident),
                                 evidence=[self.ev(r) for r in rs])
        self.receipt("twin", "key columns with stable identifying columns", "%d twins" % n)

    # ---- inherit: what one column's documentation says, every column linked to it can be proposed to mean
    def inherit(self, described):
        """described: rows of feed, column, meaning, type, source. Columns joined by same_as links form groups; an
        undocumented column in a group with a documented one gets a proposed meaning that names its source and the
        link it came through. Two documented columns in one group that say different types are a conflict."""
        parent = {}

        def find(k):
            while parent.get(k, k) != k:
                k = parent[k]
            return k
        lossless = [l for l in self.links if l["kind"] in ("key", "same") and l["normalizer"] in USE["transform"]]
        for l in lossless:
            if True:
                ra, rb = find(l["a"]), find(l["b"])
                if ra != rb:
                    parent[ra] = rb
        doc = {(d["feed"], d["column"]): d for d in described}
        groups = collections.defaultdict(list)
        for k in self.prof.col:
            groups[find(k)].append(k)
        n = 0
        via = collections.defaultdict(list)
        for l in lossless:
            via[l["a"]].append((l["b"], l["normalizer"]))
            via[l["b"]].append((l["a"], l["normalizer"]))
        for members in groups.values():
            known = [k for k in members if k in doc]
            if not known:
                continue
            types = {doc[k]["type"] for k in known}
            if len(types) > 1:
                self.propose("inherit", "hold", feed=known[0][0], column=known[0][1], other_feed=known[1][0],
                             other_column=known[1][1], value=" vs ".join(sorted(types)))
            for k in members:
                if k in doc:
                    continue
                # the nearest documented column, by links walked
                seen, frontier, hit = {k}, [(k, [])], None
                while frontier and not hit:
                    nxt = []
                    for node, path in frontier:
                        for other, nm in via[node]:
                            if other in seen:
                                continue
                            seen.add(other)
                            if other in doc:
                                hit = (other, path + [nm])
                                break
                            nxt.append((other, path + [nm]))
                        if hit:
                            break
                    frontier = nxt
                if not hit:
                    continue
                d = doc[hit[0]]
                # a roster's key owns its domain (every NPI names a clinician), so its meaning travels any distance;
                # any other column's meaning is a role (principal diagnosis, assigned clinician) and is only offered
                # as a neighbour, one link away
                owner = self.prof.col[hit[0]]["roster"]
                if not owner and len(hit[1]) > 1:
                    continue
                n += 1
                self.propose("inherit", "meaning" if owner else "see also", feed=k[0], column=k[1], other_feed=hit[0][0], other_column=hit[0][1],
                             value=d["meaning"], other_value=d["type"], normalizer=" > ".join(hit[1]),
                             rests_on=len(hit[1]))
        self.receipt("inherit", "%d documented columns" % len(doc), "%d meanings proposed by link" % n)

    def all(self):
        for step in ("same_as", "crosswalk", "joined", "depends", "unique", "order", "alias", "drift", "echo", "twin"):
            getattr(self, step)()
        return self


def write(path, rows_, cols=None):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols or list(rows_[0]))
        w.writeheader()
        w.writerows(rows_)


def gate_checks(proposals):
    """The order and key rules the data showed, written as rows in the shape a load's gate already reads
    (data/examples/gearwell/pipeline/checks.csv: one SQL condition per check). Level `note` until a person
    promotes one to `hold`."""
    out = []
    for p in proposals:
        if p["relation"] == "order" and p["action"] == "check":
            out.append({"check": "R" + p["proposal"][1:], "feed": p["feed"], "level": "note",
                        "test": ("nd(%s) <> nd(%s)" if "same day" in p["value"] else "nd(%s) < nd(%s)") % (
                            p["other_column"], p["column"]), "code": "NOTE-ORDER",
                        "reason": "%s; held in %s of %s records when proposed" % (p["value"], p["support"], p["rests_on"])})
        if p["relation"] == "unique" and p["action"] == "rule":
            out.append({"check": "R" + p["proposal"][1:], "feed": p["feed"], "level": "note",
                        "test": "%s IN (SELECT %s FROM raw_%s WHERE _drop < :drop)" % (p["column"], p["column"], p["feed"]),
                        "code": "NOTE-REPEAT", "reason": "%s names one record (%s of values when proposed)" % (
                            p["column"], p["support"])})
    return out


def summary(proposals):
    c = collections.Counter((p["relation"], p["action"]) for p in proposals)
    return [{"relation": r, "action": a, "proposals": n} for (r, a), n in sorted(c.items())]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["run", "twin"])
    ap.add_argument("--staging", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--described", help="feed,column,meaning,type,source rows for the columns someone documented")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    feeds = load(a.staging)
    if a.cmd == "run":
        run = Run(feeds).all()
        if a.described:
            with open(a.described, newline="", encoding="utf-8") as f:
                run.inherit(list(csv.DictReader(f)))
        write(os.path.join(a.out, "proposals.csv"), run.proposals, PROPOSAL_COLUMNS)
        write(os.path.join(a.out, "receipts.csv"), run.receipts)
        write(os.path.join(a.out, "links.csv"), [{"feed": l["a"][0], "column": l["a"][1], "other_feed": l["b"][0],
                                                   "other_column": l["b"][1], "normalizer": l["normalizer"],
                                                   "overlap": l["overlap"], "shared": l["shared"], "kind": l["kind"]}
                                                  for l in run.links])
        write(os.path.join(a.out, "summary.csv"), summary(run.proposals))
        write(os.path.join(a.out, "checks-proposed.csv"), gate_checks(run.proposals),
              ["check", "feed", "level", "test", "code", "reason"])
        for r in run.receipts:
            print("%(step)2d %(relation)-10s %(wrote)s  (%(seconds)ss)" % r)
    else:
        import twin
        print(twin.check(feeds, os.path.join(a.out, "proposals.csv")))


if __name__ == "__main__":
    sys.exit(main())
