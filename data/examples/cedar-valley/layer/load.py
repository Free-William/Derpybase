#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Cedar Valley's full semantic layer, from rows: load it through the reference kernel's gate, derive, build the
surfaces, witness them, and run every key flag and question.

Everything it does is a row in this folder (README.md says which file holds what). This file only interprets them:
  kinds.csv      entity kinds, the table and key each comes from, the one builder (coverage segments)
  attrs.csv      every column as a dictionary entry: type, unit, allowed values, code set, transform, key_of,
                 approval, level (virtual | loaded | field, PR 409), use (everyday | rare), sensitivity
  fields.csv     measures, calendar and code levels, hierarchies, ratios; every attr at level 'field' also gets a
                 plain field (README: the default rule)
  derived.csv    derived attributes: one SQL rule each over the store, admitted as inferred rows
  flags.csv      key flags: named key sets on the tall side (spec 19.1)
  joins.csv, pairings.csv, notes.csv, dimvals.csv, icd10_chapters.csv, code_lists.csv, surfaces.csv,
  questions.csv, settings.csv

Run:  python load.py [--tables DIR] [--store FILE] [--out DIR] [--quiet]
Writes OUT/flags.csv, OUT/witness.csv, OUT/questions.json and OUT/model.json (default OUT: ./out)."""
import csv
import json
import os
import re
import sqlite3
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402
import semantic_layer as sl  # noqa: E402


def rows(name, base=HERE):
    with open(os.path.join(base, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def args_of(text):
    return dict(p.split("=", 1) for p in (text or "").split(";") if p)


class Layer:
    def __init__(self, tables=None, store=":memory:", quiet=False):
        self.S = {r["name"]: r["value"] for r in rows("settings.csv")}
        self.tables = os.path.abspath(tables or os.path.join(HERE, self.S["tables"]))
        self.quiet = quiet
        self.kinds = {r["kind"]: r for r in rows("kinds.csv")}
        self.attrs = rows("attrs.csv")
        self.derived = rows("derived.csv")
        self.fields = rows("fields.csv")
        if store != ":memory:" and os.path.exists(store):
            os.remove(store)
        self.conn = k.connect(store)
        self.timing = []

    def log(self, *a):
        if not self.quiet:
            print(*a, file=sys.stderr)

    def tick(self, what, t0):
        self.timing.append((what, round(time.time() - t0, 2)))
        self.log("  %-28s %6.1f s" % (what, time.time() - t0))

    def table(self, name):
        with open(os.path.join(self.tables, name + ".csv"), newline="", encoding="utf-8") as f:
            yield from csv.DictReader(f)

    # ------------------------------------------------------------ dictionary
    def allowed(self, spec):
        if not spec.startswith("@"):
            return spec
        t, c = spec[1:].split(".")
        src = rows(os.path.join("..", "spec", "drugs.csv")) if t == "spec_drugs" else self.table(t)
        return "|".join(sorted({r[c] for r in src if r[c]}))

    def dictionary(self):
        t0 = time.time()
        sl.install(self.conn, self.S["data_learned_at"])
        terms, seen = [], {}
        for a in self.attrs + [dict(d, level="field") for d in self.derived]:
            name = a["attr"]
            if name in seen:
                if seen[name] != a["type"]:
                    raise SystemExit("attrs.csv: %s is %s on one kind and %s on another (one meaning per key, C8)" % (name, seen[name], a["type"]))
                continue
            seen[name] = a["type"]
            e = "term:" + name
            terms += [(e, "meaning", a["about"]), (e, "type", a["type"]), (e, "owner", self.S["owner"])]
            if a.get("unit"):
                terms.append((e, "unit", a["unit"]))
            if a.get("allowed"):
                terms.append((e, "allowed", self.allowed(a["allowed"])))
            if a.get("blank_meaning"):
                terms.append((e, "blank_meaning", a["blank_meaning"]))
        for f in self.fields:   # a measure or level that isn't a stored attribute gets its own entry; one that is adds grain and anchor
            e = "term:" + f["field"]
            if f["field"] not in seen:
                terms += [(e, "meaning", f["meaning"]), (e, "type", f["type"]), (e, "owner", self.S["owner"])]
                if f["unit"]:
                    terms.append((e, "unit", f["unit"]))
                seen[f["field"]] = f["type"]
            terms += [(e, kk, f[kk]) for kk in ("grain", "period_anchor") if f[kk]]
        sl.admit_rows(self.conn, "dict-cedar-valley", terms, self.S["data_learned_at"])
        self.tick("dictionary (%d rows)" % len(terms), t0)

    # ------------------------------------------------------------ data
    def segments(self):
        """Member coverage segments: months whose product, county, practice and every status are the same, run together.
        A gap in coverage or any change starts a new segment, so every attribute of a member shares its spans."""
        defaults = {r["attr"]: r["default"] for r in self.table("dim_eligibility_status")}
        eps = defaultdict(list)
        for e in self.table("fact_eligibility_status"):
            eps[e["member_id"]].append(e)
        people = {m["member_id"]: m for m in self.table("dim_member")}
        months = defaultdict(list)
        for r in self.table("fact_eligibility"):
            months[r["member_id"]].append(r)
        status_attrs = sorted(defaults)

        def idx(m):
            return int(m[:4]) * 12 + int(m[5:7])

        for mid in sorted(months):
            cur = None
            for r in sorted(months[mid], key=lambda x: x["month"]):
                st = dict(defaults)
                complex_ = "no"
                for e in eps.get(mid, []):
                    if e["start_month"] <= r["month"] <= e["end_month"]:
                        st[e["attr"]] = e["value"]
                        if e["complex"] == "1":
                            complex_ = "yes"
                state = (r["product"], r["county"], r["pcp_id"]) + tuple(st[a] for a in status_attrs) + (complex_,)
                if cur and cur["state"] == state and idx(r["month"]) == idx(cur["last"]) + 1:
                    cur["last"] = r["month"]
                    cur["months"] += 1
                    continue
                if cur:
                    yield cur
                p = people[mid]
                cur = dict(st, state=state, member_id=mid, product=r["product"], county=r["county"], pcp_id=r["pcp_id"],
                           sex=p["sex"], birth_year=p["birth_year"], complex_eligibility=complex_, first=r["month"],
                           last=r["month"], months=1)
            if cur:
                yield cur

    def load(self):
        holds_by = defaultdict(list)
        for h in rows("holds.csv", self.tables if os.path.exists(os.path.join(self.tables, "holds.csv")) else os.path.join(self.tables, "..")):
            holds_by[h["table"]].append(h)
        import calendar
        for kind, kd in self.kinds.items():
            t0 = time.time()
            cols = [a for a in self.attrs if a["kind"] == kind]
            staged, n, held_rows = [], 0, {}
            held_keys = {h["key"] for h in holds_by.get(kd["table"], [])}
            src = self.segments() if kd["builder"] == "segments" else self.table(kd["table"])
            for r in src:
                if kd["builder"] == "segments":
                    ent = "member:" + r["member_id"]
                    y, m = int(r["last"][:4]), int(r["last"][5:7])
                    span = (r["first"] + "-01", "%s-%02d" % (r["last"], calendar.monthrange(y, m)[1]))
                else:
                    ent = "%s:%s" % (kind, r[kd["key"]])
                    span = ()
                    if r[kd["key"]] in held_keys:
                        held_rows[r[kd["key"]]] = r
                for a in cols:
                    if a["when"]:
                        wc, wv = a["when"].split("=")
                        if r.get(wc) != wv:
                            continue
                    v = a["column"].format(**r) if "{" in a["column"] else r.get(a["column"], "")
                    if v is None or v == "":
                        continue
                    if a["key_of"]:
                        v = "%s:%s" % (a["key_of"], v)
                    staged.append((ent, a["attr"], v) + span)
                n += 1
            engine = []
            for h in holds_by.get(kd["table"], []):
                r = held_rows.get(h["key"], {})
                col = next((a["attr"] for a in cols if a["column"] == h["field"] and (
                    not a["when"] or r.get(a["when"].split("=")[0]) == a["when"].split("=")[1])), None)
                if col:   # a held value: the table keeps a blank, the store keeps the hold and its reason
                    engine.append({"source_row": "hold-%s-%s" % (h["key"], col), "entity": "%s:%s" % (kind, h["key"]), "attr": col,
                                   "value": h["value"], "code": h["code"], "reason": h["reason"]})
            batch = "cv-" + kind
            sl.admit_rows(self.conn, batch, staged, self.S["data_learned_at"], origin="observed", source=kd["table"] + ".csv") if not engine else \
                self._admit_with_holds(batch, staged, engine, kd["table"])
            self.tick("%s: %d entities, %d rows" % (kind, n, len(staged)), t0)

    def _admit_with_holds(self, batch, staged, engine, table):
        st = []
        for i, r in enumerate(staged):
            st.append({"source_row": "%s-%d" % (batch, i), "entity": r[0], "attr": r[1], "value": r[2], "source": table + ".csv",
                       "origin": "observed", "valid_from": r[3] if len(r) > 3 else None, "valid_to": r[4] if len(r) > 4 else None})
        k.stage(self.conn, batch, st)
        for h in engine:
            h.update(source=table + ".csv", origin="observed")
        return k.admit(self.conn, batch, self.S["data_learned_at"], engine_holds=engine)

    # ------------------------------------------------------------ helper tables for the derived rules
    def aux(self):
        c = self.conn

        def put(name, data):
            data = list(data)
            cols = list(data[0])
            c.execute("DROP TABLE IF EXISTS %s" % name)
            c.execute("CREATE TABLE %s (%s)" % (name, ", ".join('"%s"' % x for x in cols)))
            c.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * len(cols))), [tuple(r[x] for x in cols) for r in data])

        for t in self.S["aux_tables"].split("|"):
            put("t_" + t, self.table(t))
        for t in self.S["aux_spec"].split("|"):
            put("t_spec_" + t, rows(os.path.join("..", "spec", t + ".csv")))
        for t in self.S["aux_layer"].split("|"):
            put("t_" + t, rows(t + ".csv"))
        c.execute("DROP VIEW IF EXISTS cur")
        c.execute("CREATE TEMP VIEW cur AS SELECT entity, attr, value, valid_from, valid_to FROM current WHERE approval = 'approved'")

    def wide(self, kind):
        """w_<kind>: the kind's approved rows pivoted, one row per entity (per entity and span for a dated kind)."""
        attrs = sl._kind_attrs(self.conn, kind)
        span = ", valid_from, valid_to" if self.kinds[kind]["dated"] == "yes" else ""
        self.conn.execute("DROP TABLE IF EXISTS w_" + kind)
        self.conn.execute("CREATE TEMP TABLE w_%s AS SELECT entity%s, %s FROM current WHERE entity GLOB '%s' AND approval = 'approved'"
                          " GROUP BY entity%s" % (kind, span, ", ".join("MAX(CASE WHEN attr='%s' THEN value END) AS \"%s\"" % (a, a) for a in attrs),
                                                   sl.kind_glob(kind), span))
        self.conn.execute("CREATE INDEX w_%s_e ON w_%s (entity)" % (kind, kind))
        mk = [a["attr"] for a in self.attrs if a["kind"] == kind and a["key_of"] == "member"]
        if mk:   # the derived rules read every kind's member key as member_key
            self.conn.execute("ALTER TABLE w_%s ADD COLUMN member_key TEXT" % kind)
            self.conn.execute('UPDATE w_%s SET member_key = "%s"' % (kind, mk[0]))
            self.conn.execute("CREATE INDEX w_%s_m ON w_%s (member_key)" % (kind, kind))

    def derive(self):
        self.aux()
        for kind in self.kinds:
            self.wide(kind)
        policy = {"name": self.S["derive_policy"], "auto_approve": ("observed", "supplied", "inferred")}
        self.derived_counts = {}
        for d in self.derived:
            t0 = time.time()
            # A rule can return a third column with a reason to hold the derived value.
            batch = "derive-" + d["attr"]
            source = "derive: %s (derived.csv)" % d["attr"]
            out, holds = [], []
            for e, v, *reason in self.conn.execute(d["sql"]):
                if e and reason and reason[0]:
                    holds.append(dict(source_row=batch + "-" + e, entity=e, attr=d["attr"], value=v,
                                      code="HOLD-DERIVED", reason=reason[0], source=source, origin="inferred"))
                elif e and v is not None:
                    out.append((e, d["attr"], str(v)))
            if out or holds:
                k.stage(self.conn, batch, [dict(source_row="%s-%d" % (batch, i), entity=e, attr=a, value=v,
                                                 source=source, origin="inferred") for i, (e, a, v) in enumerate(out)])
                k.admit(self.conn, batch, self.S["derived_at"], policy=policy, engine_holds=holds)
            self.derived_counts[d["attr"]] = len(out)
            self.wide(d["kind"])
            self.tick("derive %s (%d)" % (d["attr"], len(out)), t0)

    # ------------------------------------------------------------ the semantic model
    def model(self):
        t0 = time.time()
        sem = []
        explicit = {f["field"] for f in self.fields}
        all_attrs = [a for a in self.attrs if a["level"] == "field"] + [dict(d, level="field", key_of="") for d in self.derived]
        count = defaultdict(int)
        for a in all_attrs:
            count[a["attr"]] += 1
        fields = []
        for a in all_attrs:
            name = a["attr"] if count[a["attr"]] == 1 else "%s_%s" % (a["kind"], a["attr"])
            if name in explicit:
                continue
            role = "attribute" if a["key_of"] or a["type"] in ("integer", "decimal") else "dimension"
            fields.append({"field": name, "label": a["attr"].replace("_", " ").capitalize(), "role": role, "kind": a["kind"],
                           "attr": a["attr"], "transform": "none", "sensitivity": a["sensitivity"], "use": a["use"],
                           "folder": self.kinds[a["kind"]]["folder"]})
            if name != a["attr"]:   # its own entry, so the field page has a meaning
                sem += [("term:" + name, "meaning", a["about"]), ("term:" + name, "type", a["type"]),
                        ("term:" + name, "owner", self.S["owner"])]
        fields += [dict(f) for f in self.fields]
        self.field_names = [f["field"] for f in fields]
        for f in fields:
            e = "field:" + f["field"]
            sem += [(e, "label", f["label"]), (e, "role", f["role"]), (e, "entity_kind", f["kind"]), (e, "source_attr", f["attr"]),
                    (e, "transform", f.get("transform") or "none"), (e, "sensitivity", f["sensitivity"]),
                    (e, "source_family", self.S["source_family"])]
            for kk in ("aggregation", "additivity", "role_play", "group_of", "hierarchy_parent", "ratio_of"):
                if f.get(kk):
                    sem.append((e, kk, f[kk]))
            paths = [f["folder"]] + (["Rarely used/" + f["folder"].split("/")[0]] if f.get("use") == "rare" else [])
            for i, p in enumerate(paths):
                edge = "edge:folder-%s-%d" % (f["field"], i)
                sem += [(edge, "from", e), (edge, "kind", sl.P + "in_folder"), (edge, "to", "folder:" + p), (edge, "rule", "display path")]
        for j in rows("joins.csv"):
            edge = "edge:join-" + j["name"]
            sem += [(edge, "from", "kind:" + j["from_kind"]), (edge, "kind", sl.P + "joins"), (edge, "to", "kind:" + j["to_kind"]),
                    (edge, "rule", j["rule"]), (edge, "join_from", j["key"]), (edge, "cardinality", j["cardinality"])]
        for kind, kd in self.kinds.items():
            if kd["series_on"]:
                sem += [("kind:" + kind, "series_on", kd["series_on"]), ("kind:" + kind, "series_window", kd["series_window"])]
        for i, p in enumerate(rows("pairings.csv")):
            edge = "edge:pair-%d" % i
            sem += [(edge, "from", "field:" + p["from_field"]), (edge, "kind", sl.P + p["kind"]), (edge, "to", "field:" + p["to_field"]),
                    (edge, "rule", p["why"])]
        for i, n in enumerate(rows("notes.csv")):
            e = "note:%s-%d" % (n["field"], i)
            subject = "field:" + n["field"] if n["field"] in self.field_names else "field:" + next(
                f["field"] for f in fields if f["attr"] == n["field"])
            sem += [(e, "subject", subject), (e, "note_kind", n["kind"]), (e, "note_text", n["text"]), (e, "note_link", n["link"])]
        chapters = rows("icd10_chapters.csv")
        for dv in rows("dimvals.csv"):
            src = rows(os.path.join("..", "spec", "drugs.csv")) if dv["table"] == "spec_drugs" else list(self.table(dv["table"]))
            col, _, tr = dv["value_col"].partition("|")
            done = set()
            for r in src:
                v = r[col][:3] if tr == "left3" else r[col]
                if not v or v in done:
                    continue
                done.add(v)
                d = "dimval:%s/%s" % (dv["field"], re.sub(r"[^A-Za-z0-9_.-]+", "-", v))
                label = r.get(dv["label_col"]) or v if dv["label_col"] else v
                sem += [(d, "dim_field", dv["field"]), (d, "dim_value", v), (d, "label", label),
                        (d, "value_meaning", (r.get(dv["meaning_col"]) if dv["meaning_col"] else "") or label)]
                if dv["parent_col"] == "@icd10_chapters":
                    ch = next((c["chapter"] for c in chapters if c["first"] <= v <= c["last"]), None)
                    if ch:
                        sem.append((d, "parent_value", ch))
                elif dv["parent_col"] and r.get(dv["parent_col"]):
                    sem.append((d, "parent_value", r[dv["parent_col"]]))
        sl.admit_rows(self.conn, "semantic-model", sem, self.S["model_at"])
        self.tick("semantic model (%d fields, %d rows)" % (len(fields), len(sem)), t0)

    # ------------------------------------------------------------ surfaces, witnesses, flags, questions
    def request(self, q):
        req = {"measures": q["measures"].split("|"), "dimensions": [d for d in q["dimensions"].split("|") if d]}
        if q["filters"]:
            req["filters"] = dict(p.split("=", 1) for p in q["filters"].split(";"))
        if q["keyset_expr"]:
            req["keyset"] = {"kind": q["keyset_kind"], "expr": q["keyset_expr"]}
        if q["audience"]:
            req["audience"] = q["audience"]
        return req

    def surfaces(self):
        at = self.S["surfaces_at"]
        built = []
        for s in rows("surfaces.csv"):
            t0 = time.time()
            a = args_of(s["args"])
            if s["builder"] == "surfaces":
                name, measure, dims = a["rollup"].split(":")
                sl.build_surfaces(self.conn, a["fact"], a["dims"].split("|"), (name, measure, dims.split("|")), at)
                built += ["surface:tall_by_kind", "surface:wide_view", "surface:wide_table", "surface:" + name]
            elif s["builder"] == "star":
                sl.build_star(self.conn, a["fact"], a["dim"], a["anchor"], a["join"], at)
                built.append("surface:star")
            elif s["builder"] == "timeseries":
                sl.build_timeseries(self.conn, a["kind"], at)
                built.append("surface:timeseries_" + a["kind"])
            elif s["builder"] == "graph":
                sl.build_graph(self.conn, at)
            elif s["builder"] == "value_index":
                sl.build_value_index(self.conn, a["kinds"].split("|"), at)
            self.tick("surface %s" % s["builder"], t0)
        t0 = time.time()
        reqs = [self.request(q) for q in rows("questions.csv") if q["purpose"] == "witness"]
        self.witness = {}
        for s in built:
            bad = sl.witness(self.conn, s, reqs, at)
            self.witness[s] = bad
        self.tick("witnesses", t0)
        return self.witness

    def flags(self):
        out = []
        for f in rows("flags.csv"):
            ks = sl.key_filter(self.conn, f["kind"], f["expr"], record=False)
            out.append({"flag": f["flag"], "label": f["label"], "group": f["group"], "use": f["use"], "expr": f["expr"],
                        "status": ks.get("status", "ok") if "count" not in ks else "ok", "count": ks.get("count", ""),
                        "of": ks.get("of", ""), "served_by": ks.get("served_by", ""),
                        "atoms": "; ".join("%s: %d" % (x["atom"], x["count"]) for x in ks.get("atoms", []))})
        return out

    def questions(self):
        out = []
        for q in rows("questions.csv"):
            r = sl.plan(self.conn, self.request(q), record=False)
            sb = r.get("served_by") or {}
            out.append({"id": q["id"], "about": q["about"], "request": self.request(q), "status": r["status"],
                        "served_by": sb.get("surface") if sb.get("form") != "stitch" else "stitched: " + ", ".join(
                            "%s on %s" % kv for kv in sb.get("parts", {}).items()),
                        "keyset": (r.get("keyset") or {}) if isinstance(r.get("keyset"), dict) and "count" in (r.get("keyset") or {}) else r.get("keyset"),
                        "rows": (r.get("rows") or [])[:40], "row_count": len(r.get("rows") or []),
                        "refusal": next((s["detail"] for s in r.get("steps", []) if s["result"] not in ("pass", "skipped")), None)
                        if r["status"] != "answered" else None})
        return out


def main(argv):
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(HERE, "out")
    L = Layer(argv[argv.index("--tables") + 1] if "--tables" in argv else None,
              argv[argv.index("--store") + 1] if "--store" in argv else ":memory:", quiet="--quiet" in argv)
    t = time.time()
    L.dictionary()
    L.load()
    L.model()
    L.derive()
    wit = L.surfaces()
    flags = L.flags()
    qs = L.questions()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "flags.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(flags[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(flags)
    with open(os.path.join(out, "witness.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["surface", "verdict", "mismatches"])
        for s, bad in wit.items():
            w.writerow([s, "passed" if not bad else "failed", len(bad)])
    with open(os.path.join(out, "questions.json"), "w", encoding="utf-8") as f:
        f.write(sl.to_json(qs))
    model = sl.export_model(L.conn, "9999-12-31T23:59:59Z", [])
    model["flags"] = flags
    model["derived"] = [{k2: d[k2] for k2 in ("attr", "kind", "type", "unit", "about", "why", "use")} for d in L.derived]
    with open(os.path.join(out, "model.json"), "w", encoding="utf-8") as f:
        f.write(sl.to_json(model))
    n = L.conn.execute("SELECT COUNT(*) FROM store").fetchone()[0]
    print("store: %d rows; %d fields; witnesses: %s; flags: %d ran, %d refused; questions: %d answered of %d; %.0f s" % (
        n, len(L.field_names), ", ".join("%s %s" % (s.split(":")[1], "passed" if not b else "FAILED") for s, b in wit.items()),
        sum(f["status"] == "ok" for f in flags), sum(f["status"] != "ok" for f in flags),
        sum(q["status"] == "answered" for q in qs), len(qs), time.time() - t))
    return L


if __name__ == "__main__":
    main(sys.argv[1:])
