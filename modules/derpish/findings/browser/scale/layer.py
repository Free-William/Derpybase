# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A cross-source semantic layer as rows (layer/*.csv), compiled to DuckDB SQL.

Each measure is aggregated in its own source, at its own period anchor, to the question's dimensions; then the
pieces meet on those dimensions (drill-across) and the formula combines them. Robot attributes come from the hybrid
Derpy tall table as of each measure's own anchor day, two ways:
  asof      a range join to the tall table inside every query
  snapshot  a member-month attribute table built once from the tall table (the in-memory trick)
  folded    claims folded to robot x service month beside the attributes (answers member-month questions only)
  rolled    every additive measure pre-aggregated once at every dimension its source can reach, attributes as of its
            own anchor; a question then sums small tables. Non-additive measures (additive = no) can't be rolled up,
            so the layer says so and the question falls back to asof for that measure.
All must give the same answer. A dimension a source can't reach is refused with a reason, never faked."""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ATTRS = {"county", "dual", "bits"}
NOSPAN = "no span that day"


def rows(name):
    return list(csv.DictReader(open(os.path.join(HERE, "layer", name), encoding="utf-8")))


class Layer:
    def __init__(self):
        self.sources = {r["source"]: r for r in rows("sources.csv")}
        self.measures = {r["measure"]: r for r in rows("measures.csv")}
        self.dims = {r["dim"]: r for r in rows("dims.csv")}
        self.questions = {r["question"]: r for r in rows("questions.csv")}
        self.rolls = {r["roll"]: [d for d in r["dims"].split("|") if d] for r in rows("rolls.csv")}

    def formula(self, f):
        """measure names in a formula, longest first, and the formula with placeholders"""
        names = sorted(self.measures, key=len, reverse=True)
        used, out = [], f
        for nm in names:
            if nm in out:
                tag = "\x00%d\x00" % len(used)
                out = out.replace(nm, tag)
                used.append(nm)
        return used, out

    def piece(self, m, dims, how, tag):
        """SQL for one measure at the question's dimensions, or raise Refused"""
        M = self.measures[m]
        src = self.sources[M["source"]]
        joins, robot = "", None
        if src["robot_key"]:
            robot = "s." + src["robot_key"]
        elif src["reach"]:
            tgt, on = src["reach"].split(" on ")
            joins += " LEFT JOIN %s r ON s.%s = r.%s" % (tgt, on, on)
            robot = "r.robot"
        anchor = M["anchor"]
        sel, need_attr, need_roster = [], set(), False
        for d in dims:
            D = self.dims[d]
            if D["kind"] == "anchor":
                sel.append("%s AS \"%s\"" % (D["expr"].format(anchor=anchor), d))
            elif D["kind"] == "attr":
                if robot is None:
                    raise Refused("%s comes from %s, which has no robot key and no path to one, so it can't be split by %s" % (m, M["source"], d))
                need_attr.add(d)
                sel.append(None)
            else:   # a source column; rate cell also reaches other robot sources through the roster
                col = D["expr"]
                if col in COLS.get(M["source"], ()):
                    sel.append("s.%s AS \"%s\"" % (col, d))
                elif col == "rate_cell" and robot is not None:
                    need_roster = True
                    sel.append(None)
                else:
                    raise Refused("%s comes from %s, which carries no %s" % (m, M["source"], d))
        mon = "date_trunc('month', %s)" % anchor
        if how == "snapshot" and (need_attr or need_roster):
            joins += " LEFT JOIN snap a ON a.robot = %s AND a.month = %s" % (robot, mon)
            val = lambda c: "COALESCE(a.%s, CASE WHEN %s IS NULL THEN 'held: no robot' ELSE '%s' END)" % (c, robot, NOSPAN if c != "rate_cell" else "not enrolled") if c != "bits" else "a.bits"
        else:
            val = None
            for c in ("county", "dual", "chronic bits"):
                key = c.split()[0] if c != "chronic bits" else "bits"
                if (key in ("county", "dual") and key in need_attr) or (key == "bits" and need_attr & {"heart failure", "chronic bits"}):
                    al = "t_" + key
                    for a2, ok in ((al, "= 'approved'"), (al + "_p", "<> 'approved'")):
                        joins += (" LEFT JOIN tall %s ON %s.entity = %s AND %s.attr = '%s' AND %s.approval %s"
                                  " AND CAST(%s AS DATE) >= %s.valid_from AND CAST(%s AS DATE) < %s.valid_to" % (a2, a2, robot, a2, c, a2, ok, anchor, a2, anchor, a2))
            if need_roster:
                joins += " LEFT JOIN mm ro ON ro.robot = %s AND ro.month = %s" % (robot, mon)

            def val(c):
                if c == "bits":
                    return "TRY_CAST(t_bits.value AS INT)"
                if c == "rate_cell":
                    return "COALESCE(ro.rate_cell, CASE WHEN %s IS NULL THEN 'held: no robot' ELSE 'not enrolled' END)" % robot
                al = "t_" + c
                return ("CASE WHEN %s IS NULL THEN 'held: no robot' WHEN %s.entity IS NULL AND %s_p.entity IS NOT NULL THEN 'not approved yet' "
                        "WHEN %s.entity IS NULL THEN '%s' WHEN %s.hold IS NOT NULL THEN 'held' ELSE %s.value END" % (robot, al, al, al, NOSPAN, al, al))
        for i, d in enumerate(dims):
            if sel[i] is None:
                D = self.dims[d]
                if D["kind"] == "source":
                    sel[i] = "%s AS \"%s\"" % (val("rate_cell"), d)
                elif d == "heart failure":
                    sel[i] = "%s AS \"%s\"" % (D["expr"].replace("bits", "(" + val("bits") + ")"), d)
                else:
                    sel[i] = "%s AS \"%s\"" % (val(D["expr"]), d)
        agg = {"count": "count(*)", "sum": "sum(%s)" % M["value"], "countd": "count(DISTINCT %s)" % M["value"]}[M["agg"]]
        where = " WHERE " + M["filter"] if M["filter"] else ""
        group = " GROUP BY ALL" if dims else ""
        return "%s AS (SELECT %s FROM %s s%s%s%s)" % (tag, ", ".join(sel + ["%s AS v" % agg]), M["source"], joins, where, group)

    def folded(self, q):
        """True when every measure of the question has a column in the folded member-month table and every
        dimension is a month or a robot attribute (the fold has no claim category, account or day)."""
        Q = self.questions[q]
        dims = [d for d in Q["dims"].split("|") if d]
        used = [m for f in Q["formula"].split("|") for m in self.formula(f)[0]]
        return all(self.measures[m]["fold"] for m in used) and all(d in ("month", "year", "county", "dual", "heart failure", "rate cell") for d in dims)

    def fold_sql(self, q):
        Q = self.questions[q]
        dims = [d for d in Q["dims"].split("|") if d]
        sel = []
        for d in dims:
            D = self.dims[d]
            if D["kind"] == "anchor":
                sel.append('%s AS "%s"' % (D["expr"].format(anchor="f.month"), d))
            elif d == "heart failure":
                sel.append('%s AS "%s"' % (D["expr"].replace("bits", "f.bits"), d))
            else:
                sel.append('f.%s AS "%s"' % (D["expr"], d))
        outs, aggs = [], {}
        for fm in Q["formula"].split("|"):
            used, expr = self.formula(fm)
            for i, nm in enumerate(used):
                aggs[nm] = self.measures[nm]["fold"]
                expr = expr.replace("\x00%d\x00" % i, "(%s)" % self.measures[nm]["fold"])
            expr = re.sub(r"(\([^()]*\([^()]*\)\)) / (\([^()]*\([^()]*\)\))", r"\1 / NULLIF(\2, 0)", expr)
            outs.append('%s AS "%s"' % (expr, fm))
        outs += ['%s AS "%s"' % (v, k) for k, v in aggs.items()]
        return "SELECT %s FROM fold f GROUP BY ALL ORDER BY %s" % (", ".join(sel + outs), ", ".join('"%s"' % d for d in dims))

    def reach(self, m, roll):
        """the dimensions of roll that measure m's source can reach (rolled tables keep these; year and heart failure derive)"""
        out = []
        for d in self.rolls[roll]:
            try:
                self.piece(m, [d], "asof", "x")
                out.append(d)
            except Refused:
                pass
        return out

    def roll_sql(self):
        """CREATE TABLE statements, one per additive measure: the asof piece at every reachable base dimension"""
        out = []
        for roll in self.rolls:
            for m, M in self.measures.items():
                if M["additive"] == "yes":
                    body = self.piece(m, self.reach(m, roll), "asof", "x")[len("x AS ("):-1]
                    out.append('CREATE OR REPLACE TABLE "roll %s %s" AS %s' % (roll, m, body))
        return out

    def pick_roll(self, dims):
        """the first roll (rolls.csv order) holding every base dimension the question needs, or None"""
        base = {"year": "month", "heart failure": "chronic bits"}
        need = {base.get(d, d) for d in dims}
        for roll, have in self.rolls.items():
            if need <= set(have):
                return roll
        return None

    def rolled_piece(self, m, dims, tag):
        M = self.measures[m]
        if M["additive"] != "yes":
            return self.piece(m, dims, "asof", tag), "%s is not additive (a distinct count), so it can't be rolled up; asof for it" % m
        roll = self.pick_roll(dims)
        if roll is None:
            return self.piece(m, dims, "asof", tag), "no roll holds all of %s; asof" % ", ".join(dims)
        have = self.reach(m, roll)
        sel = []
        for d in dims:
            D = self.dims[d]
            if D["kind"] == "anchor":
                sel.append('%s AS "%s"' % (D["expr"].format(anchor='r."month"'), d))
            elif d == "heart failure":
                if "chronic bits" not in have:
                    raise Refused("%s comes from %s, which can't reach heart failure" % (m, M["source"]))
                sel.append('%s AS "%s"' % (D["expr"].replace("bits", 'r."chronic bits"'), d))
            elif d not in have:
                return self.piece(m, dims, "asof", tag), None   # piece() raises the reason
            else:
                sel.append('r."%s" AS "%s"' % (d, d))
        group = " GROUP BY ALL" if dims else ""
        return '%s AS (SELECT %s FROM "roll %s %s" r%s)' % (tag, ", ".join(sel + ["sum(r.v) AS v"]), roll, m, group), None

    def best(self, q):
        """the fastest strategy that answers: the rolls when every measure is additive (small pre-summed tables);
        the fold when a distinct count needs robots and the fold holds every measure; else the rolls, whose
        non-additive pieces fall back to asof"""
        Q = self.questions[q]
        used = [m for f in Q["formula"].split("|") for m in self.formula(f)[0]]
        if all(self.measures[m]["additive"] == "yes" for m in used):
            return "rolled"
        return "folded" if self.folded(q) else "rolled"

    def sql(self, q, how="snapshot"):
        if how == "best":
            how = self.best(q)
        if how == "folded":
            if not self.folded(q):
                raise Refused("the folded member-month table carries none of this question's measures or dimensions")
            return self.fold_sql(q)
        Q = self.questions[q]
        dims = [d for d in Q["dims"].split("|") if d]
        outs, ctes, k = [], [], 0
        tags = {}
        for f in Q["formula"].split("|"):
            used, expr = self.formula(f)
            for nm in used:
                if nm not in tags:
                    tags[nm] = "p%d" % k
                    if how == "rolled":
                        ctes.append(self.rolled_piece(nm, dims, tags[nm])[0])
                    else:
                        ctes.append(self.piece(nm, dims, how, tags[nm]))
                    k += 1
            for i, nm in enumerate(used):
                expr = expr.replace("\x00%d\x00" % i, "%s_v" % tags[nm])
            expr = re.sub(r"(\S+) / (\S+)", r"\1 / NULLIF(\2, 0)", expr)
            outs.append("%s AS \"%s\"" % (expr, f))
        first = tags[list(tags)[0]]
        frm = first
        for nm, t in list(tags.items())[1:]:
            frm += (" FULL OUTER JOIN %s USING (%s)" % (t, ", ".join('"%s"' % d for d in dims))) if dims else " CROSS JOIN %s" % t
        cols = ['"%s"' % d for d in dims] + ["%s.v AS %s_v" % (t, t) for t in tags.values()]
        inner = "SELECT %s FROM %s" % (", ".join(cols), frm)
        order = " ORDER BY " + ", ".join('"%s"' % d for d in dims) if dims else ""
        return "WITH %s SELECT %s, %s FROM (%s)%s" % (", ".join(ctes), ", ".join('"%s"' % d for d in dims) or "1 AS one",
                                                    ", ".join(outs + ['%s_v AS "%s"' % (t, nm) for nm, t in tags.items()]), inner, order)


class Refused(Exception):
    pass


COLS = {"claims": ("category",), "ledger": ("account",), "mm": ("rate_cell",)}

SNAP = """CREATE OR REPLACE TABLE snap AS
SELECT m.robot, m.month, m.rate_cell,
  CASE WHEN c.entity IS NULL THEN 'not approved yet' WHEN c.hold IS NOT NULL THEN 'held' ELSE c.value END AS county,
  CASE WHEN d.entity IS NULL THEN 'not approved yet' ELSE d.value END AS dual,
  TRY_CAST(b.value AS INT) AS bits
FROM mm m
LEFT JOIN tall c ON c.entity = m.robot AND c.attr = 'county' AND c.approval = 'approved' AND m.month >= c.valid_from AND m.month < c.valid_to
LEFT JOIN tall d ON d.entity = m.robot AND d.attr = 'dual' AND d.approval = 'approved' AND m.month >= d.valid_from AND m.month < d.valid_to
LEFT JOIN tall b ON b.entity = m.robot AND b.attr = 'chronic bits' AND b.approval = 'approved' AND m.month >= b.valid_from AND m.month < b.valid_to"""

FOLD = """CREATE OR REPLACE TABLE fold AS
WITH c AS (SELECT robot, CAST(date_trunc('month', service_day) AS DATE) AS month, sum(paid) AS paid,
    bool_or(status <> 'void') AS claimed FROM claims GROUP BY ALL),
k AS (SELECT robot, month FROM snap UNION SELECT robot, month FROM c)
SELECT k.robot, k.month, CASE WHEN s.robot IS NULL THEN 0 ELSE 1 END AS enrolled,
  COALESCE(s.rate_cell, 'not enrolled') AS rate_cell, COALESCE(s.county, t.county, 'no span that day') AS county,
  COALESCE(s.dual, t.dual, 'no span that day') AS dual, COALESCE(s.bits, t.bits) AS bits, c.paid AS paid,
  COALESCE(c.claimed, false) AS claimed
FROM k LEFT JOIN snap s USING (robot, month) LEFT JOIN c USING (robot, month)
LEFT JOIN (SELECT robot, month,
    max(CASE WHEN attr = 'county' THEN CASE WHEN hold IS NOT NULL THEN 'held' WHEN approval = 'approved' THEN value ELSE 'not approved yet' END END) AS county,
    max(CASE WHEN attr = 'dual' THEN value END) AS dual, max(CASE WHEN attr = 'chronic bits' THEN TRY_CAST(value AS INT) END) AS bits
  FROM (SELECT DISTINCT robot, month FROM c) x JOIN tall ON entity = robot AND month >= valid_from AND month < valid_to GROUP BY ALL) t USING (robot, month)"""
