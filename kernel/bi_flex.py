# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Flex exports: Studio's time-layered Sankey with its time ruler, carried into Power BI and Tableau.

Neither tool has a Sankey, a time-layered one, or DERPY's cues (layer rings, held-value stripes, incomplete-month
hatching). This module draws them anyway, natively, with no custom visual or extension:

  Power BI  one DAX measure returns the whole picture as an SVG image (data category ImageUrl), computed live from the
            model: node sizes, ribbons, the two earlier months as faded sheets behind, the time ruler, and each node's
            result state from the same '<measure> state' measure the rest of the export uses. Clicking a month in the
            native column chart beside it moves the Sankey to that month.
  Tableau   the same layout precomputed as polygons (ribbons, nodes, stripes, ruler bars) in one CSV, drawn with
            Polygon marks, with month on the Pages shelf, so Tableau's own play control steps through time.

One layout, written once (`layout`), drives both. It's built on a tiny expression context: `Py` evaluates it on the
exported rows (the reference, the Tableau geometry and the expected-look SVG); `Dax` turns the same steps into DAX
variables. So the Power BI measure and the reference SVG come from the same code, and witness numbers can be
compared one to one.
"""
import csv
import io
import json
import math
import os
import xml.etree.ElementTree as ET
import zipfile

import bi_roundtrip as b

SPEC = {"name": "Cost flow over time", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind", "Provider.specialty"],
        "time": "Calendar.month", "ghosts": 2}
LAYERS = {"fin": ("Finance layer", "#4b3fd1"), "care": ("Care layer", "#e76f51")}
# Studio's layer assignment (PR 8): payer and month are conformed keys both layers share (a ring); paid is Finance;
# bill kind and specialty are Care. A Finance measure flowing through Care steps combines both (stripes).
FIELD_LAYERS = {"payer": ("fin", "care"), "month": ("fin", "care"), "bill_kind": ("care",), "specialty": ("care",),
                "provider": ("care",), "paid": ("fin",), "allowed": ("fin",), "billed": ("fin",), "claim_events": ("care",)}
SRC_COL = {"BB": "#0072B2", "HW": "#009E73", "EC": "#D08C00", "RF": "#CC79A7", "NONE": "#9a9aa3"}
CAT = ["#4b3fd1", "#56B4E9", "#E69F00", "#009E73", "#CC79A7", "#0072B2", "#D55E00", "#8f8f9c", "#F0E442", "#6b4e9b",
       "#2f8f5b", "#b4372b"]

# Canvas, in SVG units (y grows down). Integers keep the DAX free of locale-dependent decimal separators.
W, H = 1800, 1000
SX0, SX1, SY0, SH = 110, 1400, 112, 560       # Sankey box (labels sit to the right of each node column)
NW, GAP = 22, 10                              # node width, gap between nodes
GDX, GDY = -34, 22                            # each earlier sheet sits left and below the one in front
GOP = (1.0, 0.30, 0.16)                       # sheet opacity by age
RX0, RX1, RY1, RH = 40, 1760, 886, 104        # time ruler: bars stand on RY1


def rnd(x):
    """Round half away from zero, as DAX's ROUND does (Python's round() rounds half to even)."""
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def esc(s):
    """Text for an SVG inside a data URI: XML-escaped, '%' as %25 first and then '#' as %23 (a raw '#' ends the URI).
    The order matters: '#' first turned a literal '%23' and an encoded '#' into the same text (NB71e)."""
    return (str(s).replace("%", "%25").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;")
            .replace('"', "&quot;").replace("#", "%23"))


def col(c):
    return c.replace("#", "%23")


# --------------------------------------------------------------------------------------------- the model's side

class Sankey:
    """Everything fixed at export: the steps, node order, flow pairs, months. Values come from a context."""

    def __init__(self, ir, spec=SPEC):
        self.ir, self.spec = ir, spec
        self.mt, self.m = b._find_measure(ir, spec["measure"])
        tree = b.parse_formula(ir, self.m["formula"])
        if tree["op"] != "sum":
            raise ValueError("a Sankey needs an additive measure (a sum); %s is %s" % (spec["measure"], tree["op"]))
        self.fact, self.vcol = tree["table"], tree["column"]
        self.steps = [b._find_col(ir, s) for s in spec["steps"]]
        self.tt, self.tc = b._find_col(ir, spec["time"])
        rows = self.fact_rows()
        tot = [{} for _ in self.steps]
        pairs = [set() for _ in self.steps[1:]]
        for r in rows:
            for i, k in enumerate(r["kv"]):
                tot[i][k] = tot[i].get(k, 0) + max(0, r["v"])
            for i in range(len(self.steps) - 1):
                if r["v"] > 0:
                    pairs[i].add((r["kv"][i], r["kv"][i + 1]))
        self.order = [sorted(t, key=lambda k: (-t[k], k)) for t in tot]
        self.pairs_out = [sorted(p, key=lambda ab: (self.order[i].index(ab[0]), self.order[i + 1].index(ab[1])))
                          for i, p in enumerate(pairs)]
        self.months = sorted(r[self.tc["name"]] for r in self.tt["rows"])
        self.maturity = {r[self.tc["name"]]: r.get("maturity") for r in self.tt["rows"]}
        self.rows = rows

    def path_to(self, target):
        """The active relationship columns from the fact to a table: [(from_table, from_col, to_table, to_col)]."""
        if target == self.fact:
            return []
        todo, seen = [(self.fact, [])], {self.fact}
        while todo:
            n, p = todo.pop(0)
            for r in self.ir["relationships"]:
                if r["from_table"] == n and r.get("active", True) and r["to_table"] not in seen:
                    q = p + [(r["from_table"], r["from_column"], r["to_table"], r["to_column"])]
                    if r["to_table"] == target:
                        return q
                    seen.add(r["to_table"])
                    todo.append((r["to_table"], q))
        raise ValueError("no active path from %s to %s" % (self.fact, target))

    def fact_rows(self):
        ft = b.table(self.ir, self.fact)
        idx = {}
        def look(row, t, c):
            v = row
            for (_ft, fc, tt, tc) in self.path_to(t["name"]):
                key = (tt, tc)
                if key not in idx:
                    idx[key] = {r[tc]: r for r in b.table(self.ir, tt)["rows"]}
                v = idx[key].get(v.get(fc))
                if v is None:
                    return None
            return v.get(c["name"])
        out = []
        for r in ft["rows"]:
            out.append({"kv": [look(r, t, c) for t, c in self.steps], "t": look(r, self.tt, self.tc), "v": float(r.get(self.vcol) or 0)})
        return out

    def label(self, i, k):
        t, c = self.steps[i]
        return (c.get("value_labels") or {}).get(k, k)

    def color(self, i, k):
        if self.steps[i][1]["name"] == "payer":
            return SRC_COL.get(k, "#9a9aa3")
        return CAT[self.order[i].index(k) % len(CAT)]

    def layers(self, i):
        return FIELD_LAYERS.get(self.steps[i][1]["name"], ("fin",))

    def state_name(self):
        st = b.state_measure(self.ir, self.mt, self.m)
        return st["name"] if st else None


class Py:
    """Evaluates the layout on the exported rows: the reference."""
    dax = False

    def __init__(self, sk, month):
        self.sk, self.sel = sk, month
        i = sk.months.index(month)
        self.slots = [sk.months[i - a] if i - a >= 0 else None for a in range(sk.spec["ghosts"] + 1)]
        self.cache = {}
        self._tmax = max([self.total_m(m) for m in sk.months] + [0])

    def total_m(self, m):
        # signed, as the DAX's CALCULATE([measure]) sums it (C97R3-07, Antigravity: a -200 adjustment was clamped to 0,
        # so the reference said 500 where the workbook says 300); the layout's own guards (pos, gap) skip a net <= 0
        return sum(r["v"] for r in self.sk.rows if r["t"] == m)

    def c(self, x):
        return x

    def measure(self, slot, filt):
        m = self.slots[slot]
        if m is None:
            return 0.0
        key = (m, tuple(sorted(filt.items())))
        if key not in self.cache:
            self.cache[key] = sum(r["v"] for r in self.sk.rows if r["t"] == m and all(r["kv"][i] == k for i, k in filt.items()))
        return self.cache[key]

    def month_total(self, j):
        return self.total_m(self.sk.months[j])

    def tmax(self):
        return self._tmax

    def month(self, slot):
        return self.slots[slot] or ""

    def sel_index(self):
        return self.sk.months.index(self.sel)

    def state(self, filt):
        """Mirror of the '<measure> state' DAX for one node at the selected month."""
        ir, sk = self.sk.ir, self.sk
        v = self.measure(0, filt)
        attrs = b.hold_attrs(ir, sk.m)
        keys = {}
        for i, k in filt.items():
            keys[sk.steps[i][1]["name"]] = k
        # the holds the file carries (holds_table: the audience's), not raw ir['holds'] (C97R3-07)
        holds = [h for h in (b.holds_table(ir) or {}).get("rows", []) if h.get("attr") in attrs and (h.get("keys") or {}).get("month") == self.sel]
        unplaced = set(b.unplaced_tables(ir, sk.m))
        node_tables = {sk.steps[i][0]["name"] for i in filt}
        placed_on = {t for t, _c in b.hold_dims(ir).values()}
        h = 0
        for hd in holds:
            hk = hd.get("keys") or {}
            if all(hk.get(n) == k for n, k in keys.items() if n in hk):
                h += 1
        if node_tables & unplaced:
            h_all = len(holds)
            if h_all > 0:
                return "unknown"
        if h > 0:
            return "partial"
        if not v:
            return "no eligible result"
        return "confirmed"

    def add(self, *xs):
        return sum(xs)

    def lin(self, a, k=1.0, c=0.0):
        return a * k + c

    def scale(self, a, k, tot=None):
        """a * k / tot, tot defaulting to the largest month (0 when there's nothing to divide by)."""
        tot = self._tmax if tot is None else tot
        return a * k / tot if tot else 0.0

    def mx(self, a, c):
        return max(a, c)

    def top(self, a, c):
        return max(a, c)

    def more(self, a, c):
        return a > c + 1e-9

    def anyneg(self, xs):
        return any(x is not None and x < -1e-9 for x in xs)

    def either(self, a, c):
        return bool(a or c)

    def gap(self, v, g):
        return g if v > 0 else 0

    def pos(self, a):
        return a > 0

    def is_str(self, a, lit):
        return a == lit

    def num(self, a):
        return str(rnd(a))

    def money(self, a):
        return "$" + format(rnd(a), ",")

    def text(self, pieces):
        return "".join(pieces)


class Dax:
    """Turns the layout into DAX: every value is a VAR, the output one concatenation."""
    dax = True

    def __init__(self, sk):
        self.sk, self.vars, self.n = sk, [], 0
        ir = sk.ir
        self.tq = lambda t: b._qt(t["name"])
        self.meas = b._dax_col(b.caption(sk.m))
        self.tref = self.tq(sk.tt) + b._dax_col(b.caption(sk.tc))
        mat = b._find_col(ir, "%s.maturity" % sk.tt["name"])
        cases = ", ".join('"%s", %d' % (m, j) for j, m in enumerate(sk.months))
        back = ", ".join('%d, "%s"' % (j, m) for j, m in enumerate(sk.months))
        ix = "SWITCH(%s, %s, -1)" % (self.tref, cases)
        # a month picked (a click on the chart): the latest picked. Otherwise the latest complete month the page's
        # filters leave (a year slicer, say), else the latest complete month of all (Power BI review, finding 4)
        if mat[1]:
            ok = lambda tab: 'MAXX(FILTER(%s, %s%s <> "incomplete"), %s)' % (tab, self.tq(sk.tt), b._dax_col(b.caption(mat[1])), ix)
            rest = "COALESCE(%s, %s)" % (ok("VALUES(%s)" % self.tq(sk.tt)), ok("ALL(%s)" % self.tq(sk.tt)))
        else:
            rest = "MAXX(VALUES(%s), %s)" % (self.tref, ix)
        self.var("_sel", "IF(ISFILTERED(%s), MAXX(VALUES(%s), %s), %s)" % (self.tref, self.tref, ix, rest))
        self.slots = []
        for a in range(sk.spec["ghosts"] + 1):
            self.slots.append(self.var("_m%d" % a, 'IF(_sel - %d >= 0, SWITCH(_sel - %d, %s, ""), "")' % (a, a, back)))
        self._totals = [self.var("_t%d" % j, self._calc('"%s"' % m, {})) for j, m in enumerate(sk.months)]
        self._tmax = self.var("_tmax", "MAXX({%s}, [Value])" % ", ".join(self._totals))

    def var(self, name, expr):
        if name is None:
            self.n += 1
            name = "_v%d" % self.n
        self.vars.append((name, expr))
        return name

    def _filters(self, filt):
        out = []
        for i, k in sorted(filt.items()):
            t, c = self.sk.steps[i]
            out.append("KEEPFILTERS(%s%s = %s)" % (self.tq(t), b._dax_col(b.caption(c)), b._dax_str(k)))
        return out

    def _calc(self, month_expr, filt, what=None):
        args = ["REMOVEFILTERS(%s)" % self.tq(self.sk.tt), "%s = %s" % (self.tref, month_expr)] + self._filters(filt)
        return "CALCULATE(%s, %s)" % (what or self.meas, ", ".join(args))

    def c(self, x):
        return repr(float(x)) if not float(x).is_integer() else str(int(x))

    def measure(self, slot, filt):
        return self.var(None, 'IF(%s = "", BLANK(), %s)' % (self.slots[slot], self._calc(self.slots[slot], filt)))

    def month_total(self, j):
        return self._totals[j]

    def tmax(self):
        return self._tmax

    def month(self, slot):
        return self.slots[slot]

    def sel_index(self):
        return "_sel"

    def state(self, filt):
        nm = self.sk.state_name()
        if not nm:
            return '""'
        return self.var(None, self._calc(self.slots[0], filt, b._dax_col(nm)))

    def add(self, *xs):
        return self.var(None, " + ".join("(%s)" % x for x in xs))

    def lin(self, a, k=1.0, c=0.0):
        return self.var(None, "(%s) * %s + %s" % (a, self.c(k), self.c(c)))

    def scale(self, a, k, tot=None):
        return self.var(None, "DIVIDE((%s) * %s, %s, 0)" % (a, self.c(k), self._tmax if tot is None else tot))

    def mx(self, a, c):
        return self.var(None, "MAX(%s, %s)" % (a, self.c(c)))

    def top(self, a, c):
        return self.var(None, "MAX(%s, %s)" % (a, c))

    def more(self, a, c):
        return "(%s > %s + 0.000000001)" % (a, c)

    def anyneg(self, xs):
        """True when a flow is below zero, with Py's tolerance (PR 130 recheck, Codex: an exact TD > T comparison
        showed the note on equal totals)."""
        return self.var(None, " || ".join("(%s < -0.000000001)" % x for x in xs) or "FALSE()")

    def either(self, a, c):
        return self.var(None, "(%s || %s)" % (a, c))

    def gap(self, v, g):
        return self.var(None, "IF(%s > 0, %d, 0)" % (v, g))

    def pos(self, a):
        return "(%s > 0)" % a

    def is_str(self, a, lit):
        return '(%s = "%s")' % (a, lit)

    def num(self, a):
        return "ROUND(%s + 0, 0)" % a   # + 0: a BLANK becomes 0 before it joins the SVG text (Habitat 457)

    def money(self, a):
        return 'FORMAT(%s, "$#,0", "en-US")' % a

    def text(self, pieces):
        return pieces


# --------------------------------------------------------------------------------------------- the one layout

def layout(sk, cx):
    """Primitives for one picture. Coordinates are context values (floats, or DAX variable names). Each primitive
    may carry a condition. The renderers turn the list into an SVG (both contexts) or polygons (Py only)."""
    P = []
    cols = len(sk.steps)
    colx = lambda i: SX0 + i * (SX1 - SX0 - NW) / max(1, cols - 1)
    avail = [SH - GAP * (len(o) - 1) for o in sk.order]
    tmax = cx.tmax()
    P.append(("defs",))
    for age in range(sk.spec["ghosts"], -1, -1):
        dx, dy = GDX * age, GDY * age
        front = age == 0
        T = cx.measure(age, {})   # each sheet on its own scale, so the mix reads in every month; the ruler shows size
        # node values first: the sheet is drawn on its largest column of positive flows (PR 130 review, Codex CB04: an IP
        # +500 beside an OP -200 summed to 300, and scaled by 300 the IP node ran 917 units down a 560-unit sheet). A
        # negative flow isn't drawn (pos), and the sheet says so (note); the title keeps the signed total
        nv = {(i, k): cx.measure(age, {i: k}) for i, order in enumerate(sk.order) for k in order}
        # and the flows: a node is drawn as tall as its positive flows out or in when they're taller than its net
        # (PR130-R2-AG-02, Antigravity: AA IP +500 / OP -200 nets to 300, but its +500 ribbon ran off the sheet)
        fvs = [{ab: cx.measure(age, {i: ab[0], i + 1: ab[1]}) for ab in pairs} for i, pairs in enumerate(sk.pairs_out)]
        dv = {}
        for i, order in enumerate(sk.order):
            for k in order:
                outs = [cx.mx(v, 0) for (a, _b), v in fvs[i].items() if a == k] if i < len(fvs) else []
                ins = [cx.mx(v, 0) for (_a, bb), v in fvs[i - 1].items() if bb == k] if i > 0 else []
                d = cx.mx(nv[(i, k)], 0)
                for side in (outs, ins):
                    if side:
                        d = cx.top(d, cx.add(*side))
                dv[(i, k)] = d
        TD = T
        for i, order in enumerate(sk.order):
            TD = cx.top(TD, cx.add(*[dv[(i, k)] for k in order]) if order else 0)
        # a pair that is never positive isn't drawn, so its negatives aren't in fvs; the sheet then runs past the net
        # total (TD > T), and that says so too (PR130-R3-AG-01, Antigravity)
        negs = list(nv.values()) + [v for f in fvs for v in f.values()]
        P.append(("open", dx, dy, GOP[age], cx.pos(T)))
        P.append(("sheet", SX0 - 18, SY0 - 18, SX1 - SX0 + 300, SH + 36, front))
        # nodes
        ny = {}
        for i, order in enumerate(sk.order):
            y = cx.c(SY0)
            for k in order:
                v = nv[(i, k)]
                h = cx.scale(dv[(i, k)], avail[i], TD)
                ny[(i, k)] = [y, h, y, y, v, dv[(i, k)]]     # y, h, out offset, in offset, value, drawn value
                y = cx.add(y, h, cx.gap(dv[(i, k)], GAP))
        # ribbons, out offsets in target order, in offsets in source order
        for i, pairs in enumerate(sk.pairs_out):
            fv = fvs[i]
            ys, yt = {}, {}
            for a, bb in pairs:
                hs = cx.scale(cx.mx(fv[(a, bb)], 0), avail[i], TD)
                ys[(a, bb)] = (ny[(i, a)][2], hs)
                ny[(i, a)][2] = cx.add(ny[(i, a)][2], hs)
            for a, bb in sorted(pairs, key=lambda ab: (sk.order[i + 1].index(ab[1]), sk.order[i].index(ab[0]))):
                ht = cx.scale(cx.mx(fv[(a, bb)], 0), avail[i + 1], TD)
                yt[(a, bb)] = (ny[(i + 1, bb)][3], ht)
                ny[(i + 1, bb)][3] = cx.add(ny[(i + 1, bb)][3], ht)
            for ab in pairs:
                P.append(("ribbon", colx(i) + NW, ys[ab][0], ys[ab][1], colx(i + 1), yt[ab][0], yt[ab][1],
                          sk.color(i, ab[0]), 0.42 if front else 0.5, cx.pos(fv[ab])))
        for i, order in enumerate(sk.order):
            L = sk.layers(i)
            for k in order:
                y, h, _o, _i, v, d = ny[(i, k)]
                P.append(("node", colx(i), y, NW, h, sk.color(i, k), L if front else None, cx.pos(d)))
                if front:
                    st = cx.state({i: k})
                    P.append(("hatch", colx(i), y, NW, h, "held", cx.is_str(st, "partial")))
                    P.append(("hatch", colx(i), y, NW, h, "unknown", cx.is_str(st, "unknown")))
                    P.append(("label", colx(i) + NW + 8, cx.lin(h, 0.5, 7), y, sk.label(i, k)[:34], cx.money(v), cx.pos(cx.lin(h, 1, -15))))
        if front:
            tot = cx.measure(0, {})
            P.append(("title", cx.month(0), cx.money(tot)))
            P.append(("note", "Includes negative flows; they are not drawn, and the total nets them.", cx.either(cx.anyneg(negs), cx.more(TD, T))))
        P.append(("close",))
    # time ruler: every month's total on the shared scale, the selected one in indigo, incomplete ones hatched
    n = len(sk.months)
    bw = (RX1 - RX0) / n
    for j, m in enumerate(sk.months):
        h = cx.mx(cx.scale(cx.month_total(j), RH), 2)
        inc = sk.maturity.get(m) == "incomplete"
        P.append(("bar", RX0 + j * bw + 2, h, bw - 4, inc, j, m))
    P.append(("marker", bw))
    P.append(("legend",))
    return P


# --------------------------------------------------------------------------------------------- SVG renderer

def _parts(cx, P):
    """The SVG as a list of pieces: literal strings, and (for DAX) expressions."""
    out = []
    lit = lambda s: out.append(("s", s))
    expr = lambda e: out.append(("e", e))
    stack = []

    def num(v):
        if isinstance(v, (int, float)):
            lit(str(rnd(v)))
        else:
            expr(cx.num(v))

    def cond_open(cnd):
        if cnd is None:
            stack.append(None)
        else:
            stack.append(len(out))
            out.append(("if", cnd))

    def cond_close():
        s = stack.pop()
        if s is not None:
            out.append(("fi",))

    fin, care = LAYERS["fin"][1], LAYERS["care"][1]
    for p in P:
        kind = p[0]
        if kind == "defs":
            lit("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' font-family='Segoe UI,Arial,sans-serif'>" % (W, H))
            lit("<defs><pattern id='hp' width='9' height='9' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
                "<rect width='4' height='9' fill='%%23111' opacity='.6'/></pattern>"
                "<pattern id='hu' width='9' height='9' patternUnits='userSpaceOnUse' patternTransform='rotate(-45)'>"
                "<rect width='3' height='9' fill='%%23888' opacity='.75'/></pattern>"
                "<pattern id='hi' width='8' height='8' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
                "<rect width='4' height='8' fill='%%23ffffff' opacity='.7'/></pattern>"
                "<pattern id='lx' width='16' height='16' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
                "<rect width='8' height='16' fill='%s'/><rect x='8' width='8' height='16' fill='%s'/></pattern></defs>" % (col(fin), col(care)))
            lit("<style>g path{opacity:.42}</style><rect width='%d' height='%d' fill='%%23fbfbfe'/>" % (W, H))
        elif kind == "open":
            _k, dx, dy, op, cnd = p
            cond_open(cnd)
            lit("<g transform='translate(%d %d)' opacity='%s'>" % (dx, dy, op))
        elif kind == "close":
            lit("</g>")
            cond_close()
        elif kind == "sheet":
            _k, x, y, w, h, front = p
            lit("<rect x='%d' y='%d' width='%d' height='%d' rx='16' fill='%%23ffffff' stroke='%s' stroke-width='%d'/>"
                % (x, y, w, h, col(fin), 3 if front else 2))
        elif kind == "ribbon":
            _k, x0, ys, hs, x1, yt, ht, color, op, cnd = p
            cond_open(cnd)
            xm = (x0 + x1) / 2
            lit("<path fill='%s' d='M%d " % (col(color), rnd(x0)))   # ribbon opacity comes from the stylesheet (g path)
            num(ys)
            lit(" C%d " % rnd(xm)); num(ys); lit(" %d " % rnd(xm)); num(yt); lit(" %d " % rnd(x1)); num(yt)
            lit(" L%d " % rnd(x1)); num(cx.add(yt, ht) if cx.dax else yt + ht)
            lit(" C%d " % rnd(xm)); num(cx.add(yt, ht) if cx.dax else yt + ht)
            lit(" %d " % rnd(xm)); num(cx.add(ys, hs) if cx.dax else ys + hs)
            lit(" %d " % rnd(x0)); num(cx.add(ys, hs) if cx.dax else ys + hs)
            lit("Z'/>")
            cond_close()
        elif kind == "node":
            _k, x, y, w, h, color, L, cnd = p
            cond_open(cnd)
            lit("<rect x='%d' y='" % rnd(x)); num(y); lit("' width='%d' height='" % w); num(h)
            lit("' fill='%s'/>" % col(color))
            if L:   # the semantic layer: a ring of both colours for a shared key, one colour otherwise
                if len(L) > 1:
                    lit("<rect x='%d' y='" % rnd(x - 4)); num(cx.lin(y, 1, -4) if cx.dax else y - 4)
                    lit("' width='%d' height='" % (w + 8)); num(cx.lin(h, 1, 8) if cx.dax else h + 8)
                    lit("' fill='none' stroke='%s' stroke-width='3'/>" % col(care))
                lit("<rect x='%d' y='" % rnd(x - 1)); num(cx.lin(y, 1, -1) if cx.dax else y - 1)
                lit("' width='%d' height='" % (w + 2)); num(cx.lin(h, 1, 2) if cx.dax else h + 2)
                lit("' fill='none' stroke='%s' stroke-width='3'/>" % col(LAYERS[L[0]][1]))
            cond_close()
        elif kind == "hatch":
            _k, x, y, w, h, what, cnd = p
            cond_open(cnd)
            lit("<rect x='%d' y='" % rnd(x)); num(y); lit("' width='%d' height='" % w); num(h)
            lit("' fill='url(%%23%s)'/>" % ("hp" if what == "held" else "hu"))
            cond_close()
        elif kind == "label":
            _k, x, dy, y, text, money, cnd = p
            cond_open(cnd)
            lit("<text x='%d' y='" % rnd(x)); num(cx.add(y, dy) if cx.dax else y + dy)
            lit("' font-size='22' fill='%%23222'>%s <tspan fill='%%23666'>" % esc(text))
            (expr(money) if cx.dax else lit(esc(money)))
            lit("</tspan></text>")
            cond_close()
        elif kind == "note":
            _k, text, cnd = p
            cond_open(cnd)
            lit("<text x='%d' y='100' font-size='22' fill='%%23a33'>%s</text>" % (SX0, esc(text)))
            cond_close()
        elif kind == "title":
            _k, month, money = p
            lit("<text x='%d' y='64' font-size='40' font-weight='700' fill='%s'>%s | " % (SX0, col(fin), esc(b.caption(P_SK[0].m))))
            (expr(month) if cx.dax else lit(esc(month)))
            lit("</text><text x='%d' y='64' font-size='30' text-anchor='end' fill='%%23444'>" % (SX1 + 240))
            (expr(money) if cx.dax else lit(esc(money)))
            lit("</text>")
        elif kind == "bar":
            _k, x, h, w, inc, j, m = p
            lit("<rect x='%d' y='" % rnd(x)); num(cx.lin(h, -1, RY1) if cx.dax else RY1 - h)
            lit("' width='%d' height='" % rnd(w)); num(h); lit("' fill='")
            if cx.dax:
                expr('IF(_sel = %d, "%s", "%s")' % (j, col(fin), "%23cfcfe6"))
            else:
                lit(col(fin) if j == cx.sel_index() else "%23cfcfe6")
            lit("'/>")
            if inc:
                lit("<rect x='%d' y='" % rnd(x)); num(cx.lin(h, -1, RY1) if cx.dax else RY1 - h)
                lit("' width='%d' height='" % rnd(w)); num(h); lit("' fill='url(%23hi)'/>")
            if j % 3 == 0 or j == len(P_SK[0].months) - 1:
                lit("<text x='%d' y='%d' font-size='18' text-anchor='middle' fill='%%23666'>%s</text>" % (rnd(x + w / 2), RY1 + 24, esc(m[2:])))
        elif kind == "marker":   # a pointer over the month in front
            bw = p[1]
            lit("<path fill='%s' d='M0 0 L22 0 L11 16 Z' transform='translate(" % col(fin))
            if cx.dax:
                expr("ROUND(%s + _sel * %s, 0)" % (repr(RX0 - 11 + bw / 2), repr(bw)) + ' & " ' + '%d' % (RY1 - RH - 30) + '"')
            else:
                lit("%d %d" % (rnd(RX0 - 11 + cx.sel_index() * bw + bw / 2), RY1 - RH - 30))
            lit(")'/>")
        elif kind == "legend":
            sk = P_SK[0]
            lit("<text x='%d' y='%d' font-size='20' fill='%%23555'>%s by %s, one sheet per month, earlier months fade behind; bars: every month on one scale</text>"
                % (RX0, RY1 - RH - 40, esc(b.caption(sk.m)), esc(b.caption(sk.tc).lower())))
            y = 936
            items = [("ring", "key both layers share (Finance + Care)"), ("care", "Care layer"),
                     ("hp", "held value falls here: partial"), ("hu", "holds can't be placed here: unknown"),
                     ("hi", "incomplete month (R-LAG-90)"), ("lx", "Finance measure over Care steps: combines both")]
            x = RX0
            for key, text in items:
                if key == "ring":
                    lit("<rect x='%d' y='%d' width='18' height='18' fill='none' stroke='%s' stroke-width='3'/><rect x='%d' y='%d' width='26' height='26' fill='none' stroke='%s' stroke-width='3'/>"
                        % (x + 4, y - 18, col(fin), x, y - 22, col(care)))
                elif key == "care":
                    lit("<rect x='%d' y='%d' width='22' height='22' fill='none' stroke='%s' stroke-width='3'/>" % (x + 2, y - 20, col(care)))
                elif key == "hi":
                    lit("<rect x='%d' y='%d' width='26' height='26' fill='%%23cfcfe6'/><rect x='%d' y='%d' width='26' height='26' fill='url(%%23hi)'/>" % (x, y - 22, x, y - 22))
                else:
                    lit("<rect x='%d' y='%d' width='26' height='26' fill='url(%%23%s)' stroke='%%23999'/>" % (x, y - 22, key))
                lit("<text x='%d' y='%d' font-size='19' fill='%%23333'>%s</text>" % (x + 34, y - 2, esc(text)))
                x += 34 + int(len(text) * 9.6) + 40
                if key == "care":
                    x, y = RX0 + 640, y
                if key == "hu":
                    x, y = RX0, y + 38
            lit("<rect x='%d' y='30' width='330' height='36' rx='18' fill='url(%%23lx)'/><text x='%d' y='55' font-size='19' font-weight='700' fill='%%23fff' text-anchor='middle'>Finance measure, Care steps</text>"
                % (SX1 - 420, SX1 - 255))
    lit("</svg>")
    return out


P_SK = [None]   # the Sankey being rendered (titles read it); set by svg()/dax_measure()


def svg_worst(sk, month):
    """The picture's length with every conditional part drawn: an upper bound on what the measure can return."""
    P_SK[0] = sk
    cx = Py(sk, month)
    return sum(len(p[1]) for p in _parts(cx, layout(sk, cx)) if p[0] == "s")


def svg(sk, month):
    """The reference picture for one month (what the Power BI measure should return), as a data-URI-safe SVG."""
    P_SK[0] = sk
    cx = Py(sk, month)
    out, live = [], [True]
    for part in _parts(cx, layout(sk, cx)):
        if part[0] == "if":
            live.append(live[-1] and bool(part[1]))
        elif part[0] == "fi":
            live.pop()
        elif live[-1]:
            out.append(part[1])
    return "".join(out)


def dax_measure(sk):
    """The DAX for the Power BI measure: VARs from the layout, then one concatenation, prefixed for a data URI."""
    P_SK[0] = sk
    cx = Dax(sk)
    parts = _parts(cx, layout(sk, cx))
    # merge adjacent literals, then nest IF() for conditional runs
    def build(i):
        seq = []
        while i < len(parts):
            p = parts[i]
            if p[0] == "fi":
                return seq, i
            if p[0] == "if":
                inner, j = build(i + 1)
                seq.append(("e", 'IF(%s, %s, "")' % (p[1], join(inner) if inner else '""')))
                i = j + 1
                continue
            if p[0] == "s" and seq and seq[-1][0] == "s":
                seq[-1] = ("s", seq[-1][1] + p[1])
            else:
                seq.append(p)
            i += 1
        return seq, i

    def join(seq):
        return " & ".join('"%s"' % s.replace('"', '""') if k == "s" else e for k, s in [(x[0], x[1]) for x in seq] for e in [s])

    seq, _ = build(0)
    body = join(seq)
    lines = ["VAR %s = %s" % (n, e) for n, e in cx.vars]
    return "\n".join(lines + ['RETURN', '    "data:image/svg+xml;utf8," & ' + body])


# --------------------------------------------------------------------------------------------- Power BI

FLEX_MEASURE = "Cost flow (Sankey)"


def add_powerbi(ir, spec=SPEC):
    """A copy of the IR with the Sankey measure on the fact table, and the report page that shows it."""
    ir = json.loads(json.dumps(ir))
    sk = Sankey(ir, spec)
    t = b.table(ir, sk.fact)
    t.setdefault("measures", []).append({
        "name": FLEX_MEASURE, "_dax": dax_measure(sk), "data_category": "ImageUrl", "folder": "DERPY flex",
        "description": ("Studio's time-layered Sankey of %s (%s), drawn as an image by this measure. Its values come from the live model and "
                        "follow the page's filters; its months and nodes are the ones present at export. "
                        "Select a month in the chart beside it to move through time; the two earlier months fade behind. "
                        "Rings mark keys both semantic layers share, dark stripes a held value (partial), grey stripes a "
                        "node where holds can't be placed (unknown), hatching an incomplete month. Built by DERPYBase."
                        % (b.caption(sk.m), " → ".join(b.caption(c) for _t, c in sk.steps)))})
    return ir


def powerbi_page(ir, spec=SPEC):
    sk = Sankey(ir, spec)
    return {"name": spec["name"], "visuals": [
        {"type": "table", "title": "%s: %s, month by month" % (b.caption(sk.m), " → ".join(b.caption(c) for _t, c in sk.steps)),
         "values": [FLEX_MEASURE], "x": 20, "y": 20, "w": 900, "h": 680, "image": (840, 466)},
        {"type": "column", "title": "Select a month: %s by %s" % (b.caption(sk.m), b.caption(sk.tc).lower()),
         "category": [spec["time"]], "values": [spec["measure"]], "sort": "category", "x": 940, "y": 20, "w": 320, "h": 330},
        {"type": "table", "title": "Its result state, per payer", "category": [spec["steps"][0]],
         "values": [spec["measure"], spec["measure"] + " state"], "x": 940, "y": 370, "w": 320, "h": 330}]}


# --------------------------------------------------------------------------------------------- Tableau

def _bez(x0, y0, x1, y1, n=10):
    xm = (x0 + x1) / 2
    pts = []
    for s in range(n + 1):
        t = s / n
        x = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * xm + 3 * (1 - t) * t ** 2 * xm + t ** 3 * x1
        y = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t ** 2 * y1 + t ** 3 * y1
        pts.append((x, y))
    return pts


def _clip(poly, x0, y0, x1, y1):
    """Sutherland-Hodgman: a polygon clipped to a rectangle."""
    def cut(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            a, b_ = pts[i - 1], pts[i]
            if inside(b_):
                if not inside(a):
                    out.append(inter(a, b_))
                out.append(b_)
            elif inside(a):
                out.append(inter(a, b_))
        return out
    def ix(xc):
        return lambda a, b_: (xc, a[1] + (b_[1] - a[1]) * (xc - a[0]) / ((b_[0] - a[0]) or 1e-9))
    def iy(yc):
        return lambda a, b_: (a[0] + (b_[0] - a[0]) * (yc - a[1]) / ((b_[1] - a[1]) or 1e-9), yc)
    for inside, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)),
                          (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        poly = cut(poly, inside, inter)
        if not poly:
            break
    return poly


def _stripes(x, y, w, h, step=9, width=4, sign=1):
    out = []
    for k in range(-int(h) - step, int(w) + int(h) + step, step):
        band = [(x + k, y + h), (x + k + width, y + h), (x + k + width + sign * h, y), (x + k + sign * h, y)]
        if sign < 0:
            band = [(x + k, y), (x + k + width, y), (x + k + width + h, y + h), (x + k + h, y + h)]
        c = _clip(band, x, y, x + w, y + h)
        if len(c) >= 3:
            out.append(c)
    return out


GEOM_COLS = ["frame", "shape", "kind", "color", "pt", "x", "y", "label", "value", "mark_state", "sheet"]   # not "state": Tableau gives that name a geographic role (Habitat 457)


def tableau_geometry(sk):
    """Polygons for every month (with its two earlier sheets), in the same layout as the Power BI picture. Tableau's
    y grows up, so y is flipped. One label row per labelled node; label rows carry the text the Text marks show."""
    P_SK[0] = sk
    rows = []
    for fm in sk.months:
        cx = Py(sk, fm)
        n = [0]
        def poly(kind, color, pts, label="", value="", state="", sheet=0, dx=0, dy=0):
            n[0] += 1
            sid = "%s-%02d-%04d" % (fm, _z(kind, sheet), n[0])   # shape ids sort in draw order too
            key = "%02d|%s" % (_z(kind, sheet), color)   # the draw layer leads, so marks stack right however Tableau sorts them
            for i, (x, y) in enumerate(pts):
                rows.append([fm, sid, kind, key, i, round(x + dx, 1), round(H - (y + dy), 1), "", value, state, sheet])
            return sid
        def label(text, x, y, sheet=0):
            n[0] += 1
            rows.append([fm, "%s-%02d-%04d" % (fm, _z("label", 0), n[0]), "label", "%02d|#222222" % _z("label", 0), 0, round(x, 1), round(H - y, 1), text, "", "", sheet])
        live, age, dx, dy = [True], 0, 0, 0
        for p in layout(sk, cx):
            k = p[0]
            if k == "open":
                _k, dx, dy, op, cnd = p
                age = {1.0: 0, GOP[1]: 1, GOP[2]: 2}[op]
                live.append(live[-1] and bool(cnd))
                continue
            if k == "close":
                live.pop()
                dx = dy = 0
                continue
            if not live[-1]:
                continue
            if k == "sheet":
                _k, x, y, w, h, front = p
                poly("sheet", "#ffffff" if front else "#f4f3fb", [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], sheet=age, dx=dx, dy=dy)
                poly("sheet", LAYERS["fin"][1] if front else _fade(LAYERS["fin"][1], age, 0.6), _frame(x, y, w, h, 3), sheet=age, dx=dx, dy=dy)
            elif k == "marker":
                bw = p[1]
                mx_ = RX0 + sk.months.index(fm) * bw + bw / 2
                poly("marker", LAYERS["fin"][1], [(mx_ - 11, RY1 - RH - 30), (mx_ + 11, RY1 - RH - 30), (mx_, RY1 - RH - 14)])
            elif k == "legend":
                fin, care = LAYERS["fin"][1], LAYERS["care"][1]
                y, x = 936, RX0
                label("%s by %s, one sheet per month, earlier months fade behind; bars: every month on one scale"
                      % (b.caption(sk.m), b.caption(sk.tc).lower()), RX0 + 520, RY1 - RH - 46)
                sq = lambda x0, y0, s_: [(x0, y0), (x0 + s_, y0), (x0 + s_, y0 + s_), (x0, y0 + s_)]
                for key, text in (("ring", "key both layers share (Finance + Care)"), ("care", "Care layer"),
                                  ("hp", "held value falls here: partial"), ("hu", "holds can't be placed here: unknown"),
                                  ("hi", "incomplete month (R-LAG-90)"), ("lx", "Finance measure over Care steps: combines both")):
                    if key == "ring":
                        poly("legend", care, _frame(x, y - 22, 26, 26, 3)); poly("legend", fin, _frame(x + 5, y - 17, 16, 16, 3))
                    elif key == "care":
                        poly("legend", care, _frame(x + 2, y - 20, 22, 22, 3))
                    elif key in ("hp", "hu"):
                        poly("legend", "#ffffff", sq(x, y - 22, 26))
                        for st_ in _stripes(x, y - 22, 26, 26, sign=1 if key == "hp" else -1):
                            poly("legend", "#333333" if key == "hp" else "#999999", st_)
                    elif key == "hi":
                        poly("legend", "#cfcfe6", sq(x, y - 22, 26))
                        for st_ in _stripes(x, y - 22, 26, 26, step=8):
                            poly("legend", "#ffffff", st_)
                    else:
                        for j_, st_ in enumerate(_stripes(x, y - 22, 26, 26, step=8, width=8)):
                            poly("legend", fin if j_ % 2 else care, st_)
                    label(text, x + 34 + len(text) * 5.2, y - 6)
                    x += 34 + int(len(text) * 9.6) + 40
                    if key == "care":
                        x = RX0 + 640
                    if key == "hu":
                        x, y = RX0, y + 38
            elif k == "ribbon":
                _k, x0, ys, hs, x1, yt, ht, color, op, cnd = p
                if not cnd:
                    continue
                top = _bez(x0, ys, x1, yt)
                bot = list(reversed(_bez(x0, ys + hs, x1, yt + ht)))
                poly("flow", _fade(color, age, 0.42), top + bot, sheet=age, dx=dx, dy=dy)
            elif k == "node":
                _k, x, y, w, h, color, L, cnd = p
                if not cnd:
                    continue
                if L and len(L) > 1:
                    poly("ring", LAYERS["care"][1], _frame(x - 5, y - 5, w + 10, h + 10, 3), sheet=age, dx=dx, dy=dy)
                if L:
                    poly("ring", LAYERS[L[0]][1], _frame(x - 2, y - 2, w + 4, h + 4, 3), sheet=age, dx=dx, dy=dy)
                poly("node", _fade(color, age, 1.0), [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], sheet=age, dx=dx, dy=dy)
            elif k == "hatch":
                _k, x, y, w, h, what, cnd = p
                if cnd:
                    for s in _stripes(x, y, w, h, sign=1 if what == "held" else -1):
                        poly("held" if what == "held" else "unknown", "#333333" if what == "held" else "#999999", s)
            elif k == "label":
                _k, x, dyl, y, text, money, cnd = p
                if cnd:
                    t = "%s  %s" % (text, money)
                    label(t, x + len(t) * 5.5, y + dyl - 7)
            elif k == "note":
                _k, text, cnd = p
                if cnd:
                    label(text, SX0 + len(text) * 5.5, 84)
            elif k == "title":
                _k, month, money = p
                t = "%s | %s    %s" % (b.caption(sk.m), month, money)
                label(t, SX0 + len(t) * 9, 52)
            elif k == "bar":
                _k, x, h, w, inc, j, m = p
                sel = m == fm
                pts = [(x, RY1 - h), (x + w, RY1 - h), (x + w, RY1), (x, RY1)]
                poly("bar", LAYERS["fin"][1] if sel else "#cfcfe6", pts, value=str(rnd(cx.month_total(j))), state="incomplete" if inc else "")
                if inc:
                    for s in _stripes(x, RY1 - h, w, h, step=8, width=4):
                        poly("incomplete", "#ffffff", s)
                if j % 3 == 0 or j == len(sk.months) - 1:
                    label(m[2:], x + w / 2 - 14, RY1 + 24)
    return rows


_ZK = {"sheet": 0, "flow": 2, "ring": 3, "node": 4}
_ZT = {"held": 40, "unknown": 40, "bar": 50, "incomplete": 51, "marker": 52, "legend": 60, "label": 90}


def _z(kind, sheet):
    """Draw layer: older sheets first, then the front sheet's parts, then stripes, ruler, legend and labels."""
    return _ZT[kind] if kind in _ZT else (2 - sheet) * 10 + _ZK[kind]


def _fade(hexcol, age, op):
    """Pre-blend a colour with white: Tableau has one transparency per sheet, so faded sheets get lighter colours."""
    a = op * GOP[age]
    r, g, bl = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    mix = lambda c: int(round(c * a + 255 * (1 - a)))
    return "#%02x%02x%02x" % (mix(r), mix(g), mix(bl))


def _frame(x, y, w, h, t):
    """A rectangular outline as one polygon (outer ring, then the inner ring backwards)."""
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y), (x + t, y + t), (x + t, y + h - t),
            (x + w - t, y + h - t), (x + w - t, y + t), (x + t, y + t)]


def geometry_csv(rows):
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(GEOM_COLS)
    w.writerows(rows)
    return s.getvalue()


def geometry_ir(sk, rows):
    cols = [("frame", "string"), ("shape", "string"), ("kind", "string"), ("color", "string"), ("pt", "int64"), ("x", "double"),
            ("y", "double"), ("label", "string"), ("value", "string"), ("mark_state", "string"), ("sheet", "int64")]
    t = {"name": "Sankey geometry", "source": {"kind": "csv", "file": "sankey_geometry.csv"}, "derpy": {},
         "description": "Polygons drawn by DERPYBase: Studio's time-layered Sankey of %s, one frame per %s." % (b.caption(sk.m), b.caption(sk.tc).lower()),
         "columns": [dict({"name": n, "datatype": d, "derpy": {}}, **({"summarize": "sum"} if n in ("x", "y", "pt") else {}))
                     for n, d in cols],
         "measures": [], "hierarchies": [],
         "rows": [dict(zip([n for n, _d in cols], r)) for r in rows]}
    return {"name": "%s (%s)" % (SPEC["name"], sk.ir["name"]), "tables": [t], "relationships": [], "holds": [],
            "audience": sk.ir.get("audience", "internal"), "notes": []}


def to_twb_flex(sk, target=None, flavor="modern"):
    """A workbook with one sheet: the Sankey and its ruler as Polygon marks, labels on a second (dual) axis of Text
    marks, both axes fixed to the canvas, month on the Pages shelf."""
    rows = tableau_geometry(sk)
    gir = geometry_ir(sk, rows)
    target = target or b.TABLEAU_DEFAULT_TARGET
    wb = ET.Element("workbook", {"original-version": "18.1", "source-build": b.TABLEAU_TARGETS.get(target, b.TABLEAU_TARGETS[b.TABLEAU_DEFAULT_TARGET]),
                                 "source-platform": "win", "version": "18.1"})
    wb.set("xmlns:user", "http://www.tableausoftware.com/xml/user")
    b._manifest(wb, b._WB_FEATURES, flavor)
    prefs = ET.SubElement(wb, "preferences")
    ET.SubElement(prefs, "preference", {"name": "ui.encoding.shelf.height", "value": "24"})
    ET.SubElement(prefs, "preference", {"name": "ui.shelf.height", "value": "26"})
    dss = ET.SubElement(wb, "datasources")
    ds = b.tds_element(gir, flavor=flavor)
    ds.attrib.pop("xmlns:user", None)
    ds.set("name", ds.get("formatted-name"))
    del ds.attrib["formatted-name"]
    ds.attrib.pop("source-platform", None)
    # the labels' axis: a copy of y, so the Text marks get their own (dual) axis on the same fixed range
    last_col = max(i for i, c in enumerate(ds) if c.tag == "column")
    yl = ET.Element("column", {"caption": "y (labels)", "datatype": "real", "name": "[Calculation_y_labels]", "role": "measure", "type": "quantitative"})
    ET.SubElement(yl, "calculation", {"class": "tableau", "formula": 'IIF([kind]="label",[y],NULL)'})   # only label rows get a Text mark
    ds.insert(last_col + 1, yl)
    dss.append(ds)
    dn = ds.get("name")
    q = lambda inst: "[%s].%s" % (dn, inst)
    name = SPEC["name"]
    wss = ET.SubElement(wb, "worksheets")
    ws = ET.SubElement(wss, "worksheet", {"name": name})
    tl = ET.SubElement(ws, "table")
    view = ET.SubElement(tl, "view")
    ET.SubElement(ET.SubElement(view, "datasources"), "datasource", {"caption": ds.get("caption"), "name": dn})
    dep = ET.SubElement(view, "datasource-dependencies", {"datasource": dn})
    bycol = {c.get("name"): c for c in ds.findall("column")}
    for nm in ("[color]", "[frame]", "[kind]", "[label]", "[pt]", "[shape]", "[mark_state]", "[value]", "[x]", "[y]", "[Calculation_y_labels]"):
        c = bycol[nm]
        cp = ET.SubElement(dep, "column", {k: v for k, v in c.attrib.items() if not k.startswith("user:") and "}" not in k})
        for ch in c:
            if ch.tag == "calculation":
                cp.append(ch)
    inst = {}
    for nm, der, typ in (("color", "None", "nominal"), ("frame", "None", "nominal"), ("label", "None", "nominal"), ("shape", "None", "nominal"),
                         ("mark_state", "None", "nominal"), ("value", "None", "nominal"), ("pt", "Sum", "quantitative"), ("x", "Sum", "quantitative"),
                         ("y", "Sum", "quantitative"), ("Calculation_y_labels", "Sum", "quantitative")):
        iname = "[%s:%s:%s]" % ("none" if der == "None" else "sum", nm, "nk" if der == "None" else "qk")
        inst[nm] = iname
        ET.SubElement(dep, "column-instance", {"column": "[%s]" % nm, "derivation": der, "name": iname, "pivot": "key", "type": typ})
    ET.SubElement(view, "aggregation", {"value": "false"})
    st = ET.SubElement(tl, "style")
    ax = ET.SubElement(st, "style-rule", {"element": "axis"})
    ET.SubElement(ax, "encoding", {"attr": "space", "class": "0", "field": q(inst["x"]), "field-type": "quantitative", "max": str(W),
                                   "min": "0", "range-type": "fixed", "scope": "cols", "type": "space"})
    ET.SubElement(ax, "encoding", {"attr": "space", "class": "0", "field": q(inst["y"]), "field-type": "quantitative", "max": str(H),
                                   "min": "0", "range-type": "fixed", "scope": "rows", "type": "space"})
    ET.SubElement(ax, "encoding", {"attr": "space", "class": "0", "field": q(inst["Calculation_y_labels"]), "field-type": "quantitative",
                                   "fold": "true", "max": str(H), "min": "0", "range-type": "fixed", "scope": "rows", "synchronized": "true",
                                   "type": "space"})   # one element, as Desktop writes a dual axis with a fixed range
    # the colour map lives in the data source's own <style>, where Desktop saves it (Tableau review, finding 1)
    dstyle = ET.Element("style")
    pal = ET.SubElement(ET.SubElement(dstyle, "style-rule", {"element": "mark"}), "encoding",
                        {"attr": "color", "field": "[none:color:nk]", "type": "palette"})
    for c in sorted({r[3] for r in rows}):
        ET.SubElement(ET.SubElement(pal, "map", {"to": c.split("|", 1)[1]}), "bucket").text = '"%s"' % c
    kids = list(ds)
    lay = next(i for i, c in enumerate(kids) if c.tag == "layout")
    ds.insert(lay + 1, dstyle)
    ci = ET.Element("column-instance", {"column": "[color]", "derivation": "None", "name": "[none:color:nk]", "pivot": "key", "type": "nominal"})
    ds.insert(max(i for i, c in enumerate(list(ds)) if c.tag in ("column", "column-instance")) + 1, ci)
    panes = ET.SubElement(tl, "panes")
    for pid, axis, mark in ((None, None, "Polygon"), ("1", "y", "Polygon"), ("2", "Calculation_y_labels", "Text")):
        a = {"selection-relaxation-option": "selection-relaxation-allow"}
        if pid:
            a = {"id": pid, "selection-relaxation-option": "selection-relaxation-allow", "y-axis-name": q(inst[axis])}
        pane = ET.SubElement(panes, "pane", a)
        ET.SubElement(ET.SubElement(pane, "view"), "breakdown", {"value": "auto"})
        ET.SubElement(pane, "mark", {"class": mark})
        enc = ET.SubElement(pane, "encodings")
        ET.SubElement(enc, "color", {"column": q(inst["color"])})
        ET.SubElement(enc, "lod", {"column": q(inst["shape"])})
        if mark == "Polygon":
            ET.SubElement(enc, "path", {"column": q(inst["pt"])})
            for f in ("value", "mark_state"):
                ET.SubElement(enc, "tooltip", {"column": q(inst[f])})
        else:
            ET.SubElement(enc, "text", {"column": q(inst["label"])})
    ET.SubElement(tl, "rows").text = "(%s + %s)" % (q(inst["y"]), q(inst["Calculation_y_labels"]))
    ET.SubElement(tl, "cols").text = q(inst["x"])
    pg = ET.SubElement(tl, "pages")
    ET.SubElement(pg, "column").text = q(inst["frame"])
    ET.SubElement(ws, "simple-id", {"uuid": "{%s}" % b._uid("ws", gir["name"], name).upper()})
    win = ET.SubElement(wb, "windows", {"source-height": "30"})
    w = ET.SubElement(win, "window", {"class": "worksheet", "maximized": "true", "name": name})
    cards = ET.SubElement(w, "cards")
    left = ET.SubElement(ET.SubElement(cards, "edge", {"name": "left"}), "strip", {"size": "160"})
    for ct in ("pages", "filters", "marks"):
        ET.SubElement(left, "card", {"type": ct})
    top = ET.SubElement(cards, "edge", {"name": "top"})
    for size, ct in (("2147483647", "columns"), ("2147483647", "rows"), ("31", "title")):
        ET.SubElement(ET.SubElement(top, "strip", {"size": size}), "card", {"type": ct})
    right = ET.SubElement(ET.SubElement(cards, "edge", {"name": "right"}), "strip", {"size": "160"})
    ET.SubElement(right, "card", {"type": "currpage"})   # the page player: Desktop's own card type for it (Habitat 457 found it off)
    vp = ET.SubElement(ET.SubElement(w, "viewpoint"), "current-page")   # open on the latest complete month, as Power BI does
    ET.SubElement(ET.SubElement(vp, "multibucket"), "bucket").text = '"%s"' % [m for m in sk.months if sk.maturity.get(m) != "incomplete"][-1]
    ET.SubElement(w, "simple-id", {"uuid": "{%s}" % b._uid("win", gir["name"], name).upper()})
    return b._xml_text(wb), gir


def write_twbx_flex(sk, path, target=None, flavor="modern"):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    text, gir = to_twb_flex(sk, target, flavor)
    base = os.path.splitext(os.path.basename(path))[0]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        b._zip_add(z, base + ".twb", text)
        for name, data in sorted(b.tableau_data_files(gir).items()):
            b._zip_add(z, name, data)
    return path, text, gir


# One switch each, so a Desktop run can say which part keeps the sheet blank (Habitat 457 asked for exactly this).
DIAGNOSTIC_VARIANTS = {
    "a-as-exported": (),
    "b-no-label-axis": ("nolabels",),
    "c-no-pages": ("nopages",),
    "d-discrete-path": ("discretepath",),
    "e-free-axes": ("freeaxes",),
    "f-minimal": ("nolabels", "nopages", "discretepath", "freeaxes"),
}


def flex_variant(text, switches):
    """The flex workbook with parts taken away. Each variant is still a whole workbook over the same CSV."""
    root = ET.fromstring(text.encode())
    ws = root.find("worksheets/worksheet")
    tl = ws.find("table")
    win = root.find("windows/window")
    if "nolabels" in switches:
        panes = tl.find("panes")
        for pn in list(panes):
            if pn.get("id") == "2":
                panes.remove(pn)
        rows = tl.find("rows")
        rows.text = rows.text.strip("()").split(" + ")[0]
        ax = tl.find("style/style-rule")
        for e in list(ax):
            if "Calculation_y_labels" in e.get("field", ""):
                ax.remove(e)
    if "nopages" in switches:
        tl.remove(tl.find("pages"))
        for edge in win.find("cards"):
            for strip in edge:
                for c in list(strip):
                    if c.get("type") == "currpage":
                        strip.remove(c)
        vp = win.find("viewpoint")
        if vp is not None:
            win.remove(vp)
    if "discretepath" in switches:
        for el in root.iter():
            for k, v in list(el.attrib.items()):
                if "[sum:pt:qk]" in v:
                    el.set(k, v.replace("[sum:pt:qk]", "[sum:pt:ok]"))
            if el.tag == "column-instance" and el.get("name") == "[sum:pt:ok]":
                el.set("type", "ordinal")
    if "freeaxes" in switches:
        ax = tl.find("style/style-rule")
        for e in ax:
            for k in ("min", "max", "range-type"):
                e.attrib.pop(k, None)
    return b._xml_text(root)


def write_diagnostic_kit(sk, folder, target=None, flavor="modern"):
    """One .twbx per variant, all over the same geometry CSV, for a Desktop run that isolates the blank sheet."""
    os.makedirs(folder, exist_ok=True)
    text, gir = to_twb_flex(sk, target, flavor)
    data = sorted(b.tableau_data_files(gir).items())
    out = []
    for name, switches in DIAGNOSTIC_VARIANTS.items():
        path = os.path.join(folder, "flex-%s.twbx" % name)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            b._zip_add(z, "flex-%s.twb" % name, flex_variant(text, switches))
            for dn, dd in data:
                b._zip_add(z, dn, dd)
        out.append(path)
    return out


def witness(sk, months=None):
    """What a correct export shows, per month: the total, each node's value and its state, and the ruler."""
    if not months:   # the last month, the three latest complete ones, and the biggest
        r0 = Py(sk, sk.months[0])
        months = [sk.months[-1]] + [m for m in sk.months if sk.maturity.get(m) != "incomplete"][-3:] + [max(sk.months, key=r0.total_m)]
    out = {"measure": b.caption(sk.m), "steps": [b.caption(c) for _t, c in sk.steps], "time": b.caption(sk.tc),
           "default_month": [m for m in sk.months if sk.maturity.get(m) != "incomplete"][-1], "months": {}}
    for m in dict.fromkeys(months):
        cx = Py(sk, m)
        nodes = []
        for i, order in enumerate(sk.order):
            for k in order:
                v = cx.measure(0, {i: k})
                if v > 0:
                    nodes.append({"step": b.caption(sk.steps[i][1]), "node": sk.label(i, k), "value": round(v, 2), "state": cx.state({i: k})})
        out["months"][m] = {"total": round(cx.measure(0, {}), 2), "maturity": sk.maturity.get(m), "nodes": nodes,
                            "earlier_sheets": [x for x in cx.slots[1:] if x]}
    out["ruler"] = {m: round(Py(sk, sk.months[0]).total_m(m), 2) for m in sk.months}
    return out


def readable_svg(s):
    """The data-URI SVG as a plain .svg file a person can open."""
    return s.replace("%23", "#").replace("%25", "%")


def export_flex(ir, out, tableau_target=None, flavor="modern"):
    """Tableau's flex workbook, the expected pictures and the flex witness into OUT. (The Power BI side rides in the
    main .pbip: add_powerbi() before writing it, and powerbi_page() for its page.)"""
    sk = Sankey(ir)
    os.makedirs(os.path.join(out, "flex"), exist_ok=True)
    tw = os.path.join(out, "tableau", b._safe_file("%s - %s" % (ir["name"], SPEC["name"])) + ".twbx")
    write_twbx_flex(sk, tw, tableau_target, flavor)
    wit = witness(sk)
    b._wjson(os.path.join(out, "flex", "flex-witness.json"), wit)
    for m in wit["months"]:
        with open(os.path.join(out, "flex", "expected-%s.svg" % m), "w", encoding="utf-8") as f:
            f.write(readable_svg(svg(sk, m)))
        with open(os.path.join(out, "flex", "reference-%s.txt" % m), "w", encoding="utf-8") as f:   # what the measure returns
            f.write("data:image/svg+xml;utf8," + svg(sk, m))
    return {"twbx": tw, "witness": wit}


def tableau_look_svg(rows, frame):
    """What Tableau draws from the geometry for one page: polygons in mark order and plain text labels (Tableau
    can't style a single label), for previews. Integer coordinates, '#' kept (a file, not a data URI)."""
    shapes = {}
    for r in rows:
        if r[0] == frame:
            shapes.setdefault(r[1], []).append(r)
    out = ["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' font-family='Arial,sans-serif'><rect width='%d' height='%d' fill='#ffffff'/>" % (W, H, W, H)]
    for sid in sorted(shapes):
        pts = sorted(shapes[sid], key=lambda r: r[4])
        if pts[0][2] == "label":
            r = pts[0]
            out.append("<text x='%d' y='%d' font-size='20' text-anchor='middle' fill='#333'>%s</text>"
                       % (r[5], H - r[6] + 7, str(r[7]).replace("&", "&amp;").replace("<", "&lt;")))
        else:
            out.append("<polygon fill='%s' points='%s'/>" % (pts[0][3].split("|", 1)[-1], " ".join("%d,%d" % (rnd(p[5]), rnd(H - p[6])) for p in pts)))
    out.append("</svg>")
    return "".join(out)


# What each Studio cue becomes in each tool: kept (native), changed (a plainer stand-in, said what), lost.
# Shown on Studio's export tab so people see and read what an export drops (our human, 2026-12-01).
SURVIVAL = [
    {"cue": "Field descriptions", "studio": "Shown on hover, with the owner and approval",
     "powerbi": ("kept", "Description on every field and measure"), "tableau": ("kept", "Description on every field")},
    {"cue": "Caveats, how-to-use, what breaks", "studio": "Live cues on hover and in the field drawer",
     "powerbi": ("changed", "Folded into the description text; a hover shows text, not cues"),
     "tableau": ("changed", "Folded into the description text, with bold headings")},
    {"cue": "Held values (partial)", "studio": "Stripes on the value, and a partial badge",
     "powerbi": ("kept", "A '<measure> state' measure says partial per cell; dark stripes on the front sheet of the Sankey picture"),
     "tableau": ("changed", "Description text only in the main workbook; dark stripes drawn in the flex workbook")},
    {"cue": "Can't place holds here (unknown)", "studio": "Grey stripes and an unknown badge",
     "powerbi": ("kept", "The state measure reads unknown; grey stripes in the Sankey picture"),
     "tableau": ("changed", "Lost in the main workbook; grey stripes drawn in the flex workbook")},
    {"cue": "Semantic layers (rings and stripes)", "studio": "Finance and Care colours, a ring for shared keys, stripes for fields that combine both",
     "powerbi": ("changed", "Lost in the field list; drawn in the Sankey picture"),
     "tableau": ("changed", "Lost in the field list; drawn in the flex workbook")},
    {"cue": "Incomplete months (hatching)", "studio": "Hatched bars and sheets for months still filling in",
     "powerbi": ("changed", "Hatched in the Sankey picture's ruler; native charts show them plain"),
     "tableau": ("changed", "Hatched in the flex workbook's ruler; native sheets show them plain")},
    {"cue": "Time-layered Sankey", "studio": "Sheets you scroll through with the wheel; hover a node for its change",
     "powerbi": ("changed", "Drawn by a DAX measure from live values (months and nodes fixed at export); click a month in the chart beside it to move. No hover inside the picture, no motion"),
     "tableau": ("changed", "Polygons with month on the Pages shelf: Tableau's play control steps through time. Drawn at the export's cutoff: a payer filter doesn't redraw it")},
    {"cue": "Value meanings (code to meaning)", "studio": "Meanings beside each code",
     "powerbi": ("changed", "A '(label)' column carries them, and the report uses it"), "tableau": ("kept", "Aliases")},
    {"cue": "Nested folders", "studio": "Folders at any depth",
     "powerbi": ("kept", "Display folders at any depth"), "tableau": ("changed", "One level: Cost/Paid becomes 'Cost / Paid'")},
    {"cue": "Paid month (role-playing date)", "studio": "Switch the period anchor",
     "powerbi": ("kept", "An inactive relationship"), "tableau": ("lost", "Tableau relationships have no inactive state")},
    {"cue": "Measures across two facts (PMPM)", "studio": "One field",
     "powerbi": ("kept", "A DAX measure"), "tableau": ("lost", "One data source per fact, so a measure reading two can't travel yet")},
    {"cue": "Hover links (field to tile lines)", "studio": "Lines from a field to every tile it feeds",
     "powerbi": ("lost", "No equivalent"), "tableau": ("lost", "No equivalent")},
    {"cue": "Restricted fields", "studio": "Hidden from narrower audiences",
     "powerbi": ("kept", "Left out of the file for a narrower audience (hiding isn't access control)"),
     "tableau": ("kept", "Left out of the file the same way")},
]
