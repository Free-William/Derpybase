# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the Sankey flex (bi_flex): the Power BI picture measure and the Tableau polygon workbook.

The strongest check here is `DaxRun`: a small interpreter for the subset of DAX the flex measure is written in. It
reads the generated measure as text (not the Python that wrote it), evaluates it against the exported rows the way
the VertiPaq engine would for these constructs (filter context, CALCULATE with REMOVEFILTERS and KEEPFILTERS,
iterators with row context, BLANK arithmetic), and the picture it returns must equal the reference SVG byte for byte.
It's a second reader of the DAX, not Power BI: a native open is still the gate.

Run:  python -m pytest kernel/test_bi_flex.py
"""
import json
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools", "bi-check"))
import bi_demo  # noqa: E402
import bi_flex as f  # noqa: E402
import bi_roundtrip as b  # noqa: E402

BLANK = None


class DaxRun:
    """Tokenize, parse and evaluate the flex measure's DAX against the IR's rows."""
    TOK = re.compile(r"""\s*(?:(?P<num>\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)|(?P<str>"(?:[^"]|"")*")|(?P<col>'(?:[^']|'')*'\[[^\]]*\])|(?P<tbl>'(?:[^']|'')*')|(?P<meas>\[[^\]]*\])|(?P<op>&&|\|\||<>|>=|<=|[-+*/&=<>(),{}])|(?P<id>[A-Za-z_][A-Za-z0-9_.]*))""")

    def __init__(self, ir, sk):
        self.ir, self.sk = ir, sk
        self.claims = b.table(ir, sk.fact)["rows"]
        prov = {r["provider"]: r for r in b.table(ir, "Provider")["rows"]}
        cal = {r["month"]: r for r in b.table(ir, "Calendar")["rows"]}
        self.cal_rows = b.table(ir, "Calendar")["rows"]
        # column (as DAX names it) -> value for a claim row
        self.colmap = {}
        for (t, c), getter in (((sk.tt, sk.tc), lambda r: r["svc_month"]),
                               ((sk.tt, b.column(sk.tt, "maturity")), lambda r: cal[r["svc_month"]]["maturity"]),
                               ((sk.tt, b.column(sk.tt, "year")), lambda r: cal[r["svc_month"]]["year"])):
            self.colmap["%s[%s]" % (b._qt(t["name"]), b.caption(c))] = getter
        for t, c in sk.steps:
            name = "%s[%s]" % (b._qt(t["name"]), b.caption(c))
            if t["name"] == "Provider":
                self.colmap[name] = (lambda cn: lambda r: prov[r["provider"]][cn])(c["name"])
            else:
                self.colmap[name] = (lambda cn: lambda r: r[cn])(c["name"])
        self.cal_col = {"%s[%s]" % (b._qt(sk.tt["name"]), b.caption(sk.tc)): "month",
                        "%s[%s]" % (b._qt(sk.tt["name"]), b.caption(b.column(sk.tt, "maturity"))): "maturity",
                        "%s[%s]" % (b._qt(sk.tt["name"]), b.caption(b.column(sk.tt, "year"))): "year"}
        self.meas = b.caption(sk.m)
        self.state = sk.state_name()

    # ---- parsing
    def tokens(self, s):
        out, pos = [], 0
        while pos < len(s):
            m = self.TOK.match(s, pos)
            if not m or m.end() == pos:
                if s[pos:].strip() == "":
                    break
                raise SyntaxError("can't read DAX at %r" % s[pos:pos + 40])
            pos = m.end()
            kind = m.lastgroup
            out.append((kind, m.group(kind)))
        return out

    def parse(self, src):
        lines = src.split("\n")
        prog, i = [], 0
        while lines[i].startswith("VAR "):
            name, expr = lines[i][4:].split(" = ", 1)
            prog.append((name, self.expr(self.tokens(expr))))
            i += 1
        assert lines[i] == "RETURN"
        return prog, self.expr(self.tokens("\n".join(lines[i + 1:])))

    def expr(self, toks):
        self.t, self.i = toks, 0
        e = self.p_or()
        assert self.i == len(self.t), "trailing tokens: %r" % (self.t[self.i:self.i + 5],)
        return e

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, v=None):
        tok = self.t[self.i]
        if v is not None and tok[1] != v:
            raise SyntaxError("expected %s, got %s" % (v, tok))
        self.i += 1
        return tok

    def binop(self, ops, nxt):
        left = nxt()
        while self.peek()[0] == "op" and self.peek()[1] in ops:
            op = self.take()[1]
            left = ("bin", op, left, nxt())
        return left

    def p_or(self):
        return self.binop(("||",), self.p_and)

    def p_and(self):
        return self.binop(("&&",), self.p_cmp)

    def p_cmp(self):
        return self.binop(("=", "<>", ">", ">=", "<", "<="), self.p_cat)

    def p_cat(self):
        return self.binop(("&",), self.p_add)

    def p_add(self):
        return self.binop(("+", "-"), self.p_mul)

    def p_mul(self):
        return self.binop(("*", "/"), self.p_un)

    def p_un(self):
        if self.peek() == ("op", "-"):
            self.take()
            return ("neg", self.p_un())
        return self.p_atom()

    def p_atom(self):
        kind, v = self.take()
        if kind == "num":
            return ("lit", float(v))
        if kind == "str":
            return ("lit", v[1:-1].replace('""', '"'))
        if kind == "col":
            return ("col", v)
        if kind == "tbl":
            return ("tbl", v)
        if kind == "meas":
            return ("meas", v[1:-1].replace("]]", "]"))
        if (kind, v) == ("op", "("):
            e = self.p_or()
            self.take(")")
            return e
        if (kind, v) == ("op", "{"):
            items = [self.p_or()]
            while self.peek() == ("op", ","):
                self.take()
                items.append(self.p_or())
            self.take("}")
            return ("tablec", items)
        if kind == "id":
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.p_or())
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.p_or())
                self.take(")")
                return ("call", v.upper(), args)
            return ("var", v)
        raise SyntaxError("unexpected %s %s" % (kind, v))

    # ---- evaluation. ctx: {column name: set of allowed values}; row: {column name: value} (row context)
    def run(self, src, ctx):
        prog, ret = self.parse(src)
        env = {}
        for name, e in prog:
            env[name] = self.ev(e, env, ctx, {})
        return self.ev(ret, env, ctx, {})

    def measure(self, name, ctx):
        rows = [r for r in self.claims if all(self.colmap[c](r) in vals for c, vals in ctx.items())]
        if name == self.meas:
            return sum(float(r["paid_v"] or 0) for r in rows) if rows else BLANK
        if name == self.state:   # a mirror of result_state_dax for this measure (tested on its own in test_bi_roundtrip)
            v = sum(float(r["paid_v"] or 0) for r in rows) if rows else BLANK
            month = ctx.get("%s[%s]" % (b._qt(self.sk.tt["name"]), b.caption(self.sk.tc)))
            payer = ctx.get("%s[%s]" % (b._qt(self.sk.steps[0][0]["name"]), b.caption(self.sk.steps[0][1])))
            holds = [h for h in self.ir["holds"] if (month is None or h["keys"].get("month") in month)
                     and (payer is None or h["keys"].get("payer") in payer)]
            unplaced = any(c.startswith(("'Claim'", "'Provider'", "'Member'")) for c in ctx)
            if holds and unplaced:
                return "unknown"
            if holds:
                return "partial"
            if v is BLANK:
                return "no eligible result"
            return "confirmed zero" if v == 0 else "confirmed"
        raise KeyError(name)

    def num(self, v):
        return 0.0 if v is BLANK or v == "" else v

    def cat(self, v):
        if v is BLANK:
            return ""
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, float):
            return str(int(v)) if v.is_integer() else repr(v)
        return v

    def ev(self, e, env, ctx, row):
        k = e[0]
        if k == "lit":
            return e[1]
        if k == "var":
            return env[e[1]]
        if k == "col":
            return row[e[1]]
        if k == "meas":
            if "[%s]" % e[1] in row:   # [Value] of a table constructor's row
                return row["[%s]" % e[1]]
            return self.measure(e[1], ctx)
        if k == "neg":
            return -self.num(self.ev(e[1], env, ctx, row))
        if k == "bin":
            op, a, c = e[1], self.ev(e[2], env, ctx, row), self.ev(e[3], env, ctx, row)
            if op == "&":
                return self.cat(a) + self.cat(c)
            if op in "+-*/":   # DAX blanks: BLANK+BLANK and BLANK*x are BLANK, BLANK+x is x (as Power BI computes them)
                if (op in "+-" and a is BLANK and c is BLANK) or (op == "*" and BLANK in (a, c)) or (op == "/" and a is BLANK):
                    return BLANK
                a, c = self.num(a), self.num(c)
                return a + c if op == "+" else a - c if op == "-" else a * c if op == "*" else a / c
            if op in ("&&", "||"):
                return (bool(a) and bool(c)) if op == "&&" else (bool(a) or bool(c))
            if isinstance(a, str) or isinstance(c, str):
                a, c = "" if a is BLANK else a, "" if c is BLANK else c
            else:
                a, c = self.num(a), self.num(c)
            return {"=": a == c, "<>": a != c, ">": a > c, ">=": a >= c, "<": a < c, "<=": a <= c}[op]
        if k == "tablec":
            return [{"[Value]": self.ev(x, env, ctx, row)} for x in e[1]]
        if k == "call":
            return self.call(e[1], e[2], env, ctx, row)
        raise ValueError(k)

    def call(self, fn, args, env, ctx, row):
        ev = lambda a, c=ctx, r=row: self.ev(a, env, c, r)
        if fn == "IF":
            return ev(args[1]) if ev(args[0]) else (ev(args[2]) if len(args) > 2 else BLANK)
        if fn == "SWITCH":
            v = ev(args[0])
            for j in range(1, len(args) - 1, 2):
                if v == ev(args[j]):
                    return ev(args[j + 1])
            return ev(args[-1]) if len(args) % 2 == 0 else BLANK
        if fn == "BLANK":
            return BLANK
        if fn == "MAX":
            return max(self.num(ev(args[0])), self.num(ev(args[1])))
        if fn == "ROUND":   # Power BI: ROUND(BLANK(), n) is BLANK, which joins into text as "" (Habitat 457)
            x = ev(args[0])
            return BLANK if x is BLANK else float(f.rnd(self.num(x)))
        if fn == "DIVIDE":
            a0 = ev(args[0])
            if a0 is BLANK:   # DAX: DIVIDE(BLANK(), x) is BLANK
                return BLANK
            a, c = self.num(a0), self.num(ev(args[1]))
            return a / c if c else self.num(ev(args[2])) if len(args) > 2 else BLANK
        if fn == "FORMAT":
            x = ev(args[0])
            assert ev(args[1]) == "$#,0" and ev(args[2]) == "en-US"
            return "" if x is BLANK else "$" + format(f.rnd(x), ",")
        if fn == "ISFILTERED":
            t = args[0][1]
            return (t in ctx) if args[0][0] == "col" else any(c.startswith(t + "[") for c in ctx)
        if fn == "COALESCE":
            for a in args:
                v = ev(a)
                if v is not BLANK:
                    return v
            return BLANK
        if fn in ("MAXX",):
            tab = self.table(args[0], env, ctx, row)
            vals = [self.ev(args[1], env, ctx, dict(row, **r)) for r in tab]
            vals = [v for v in vals if v is not BLANK]
            return max(vals) if vals else BLANK
        if fn == "CALCULATE":
            new = dict(ctx)
            for a in args[1:]:
                if a[0] == "call" and a[1] == "REMOVEFILTERS":
                    t = a[2][0][1]
                    new = {c: v for c, v in new.items() if not c.startswith(t + "[")}
                elif a[0] == "call" and a[1] == "KEEPFILTERS":
                    _b, op, colx, val = a[2][0]
                    assert op == "="
                    allowed = {ev(val)}
                    new[colx[1]] = (new[colx[1]] & allowed) if colx[1] in new else allowed
                elif a[0] == "bin" and a[1] == "=" and a[2][0] == "col":
                    new[a[2][1]] = {ev(a[3])}
                else:
                    raise ValueError("CALCULATE filter not understood: %r" % (a,))
            return self.ev(args[0], env, new, row)
        raise ValueError("function %s isn't in the flex subset" % fn)

    def table(self, a, env, ctx, row):
        if a[0] == "tablec":
            return self.ev(a, env, ctx, row)
        fn, args = a[1], a[2]
        if fn == "VALUES" and args[0][0] == "col":
            c = args[0][1]
            vals = sorted({r[self.cal_col[c]] for r in self.cal_rows if self._cal_ok(r, ctx)})
            return [{c: v} for v in vals]
        if fn in ("VALUES", "ALL") and args[0][0] == "tbl":   # the calendar's rows the context leaves (ALL: every row)
            return [{cn: r[col] for cn, col in self.cal_col.items()} for r in self.cal_rows if fn == "ALL" or self._cal_ok(r, ctx)]
        if fn == "FILTER":
            rows = self.table(args[0], env, ctx, row)
            return [r for r in rows if self.ev(args[1], env, ctx, dict(row, **r))]
        raise ValueError(fn)

    def _cal_ok(self, r, ctx):
        return all(r[self.cal_col[c]] in v for c, v in ctx.items() if c in self.cal_col)


class SankeyFlex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ir = b.ir_from_studio(bi_demo.studio_model(), cutoff="CUT-FINAL", audience="internal")
        cls.sk = f.Sankey(cls.ir)
        cls.dax = f.dax_measure(cls.sk)

    def test_measure_dax_draws_exactly_the_reference(self):
        run = DaxRun(self.ir, self.sk)
        month_col = "'Calendar'[Month]"
        default = f.witness(self.sk)["default_month"]
        got = run.run(self.dax, {})
        self.assertEqual(got, "data:image/svg+xml;utf8," + f.svg(self.sk, default))   # nothing selected: the latest complete month
        for m in ("2024-01", "2024-09", "2025-05", self.sk.months[-1]):
            got = run.run(self.dax, {month_col: {m}})   # a month clicked in the chart beside it
            self.assertEqual(got, "data:image/svg+xml;utf8," + f.svg(self.sk, m), m)
        got = run.run(self.dax, {month_col: {"2024-03", "2024-04"}})   # several months: the latest of them
        self.assertEqual(got, "data:image/svg+xml;utf8," + f.svg(self.sk, "2024-04"))
        got = run.run(self.dax, {"'Calendar'[Calendar year]": {2025}})   # a year slicer: its latest complete month, not 2025-10
        self.assertEqual(got, "data:image/svg+xml;utf8," + f.svg(self.sk, default))
        got = run.run(self.dax, {"'Calendar'[Calendar year]": {2024}})
        self.assertEqual(got, "data:image/svg+xml;utf8," + f.svg(self.sk, "2024-12"))

    def test_picture_is_a_valid_svg_inside_a_data_uri(self):
        for m in self.sk.months:
            s = f.svg(self.sk, m)
            self.assertLess(len(s), 32000, m)
            self.assertLess(f.svg_worst(self.sk, m), 30000, m)   # even with every part drawn: under a 32,766-character cap, if there is one
            self.assertNotIn("#", s)                   # a raw '#' ends a data URI
            ET.fromstring(f.readable_svg(s))           # well-formed once decoded

    def test_nodes_add_up_and_states_follow_the_holds(self):
        w = f.witness(self.sk, self.sk.months)
        held = {(h["keys"]["payer"], h["keys"]["month"]) for h in self.ir["holds"]}
        for m, fr in w["months"].items():
            for step in w["steps"]:
                self.assertAlmostEqual(sum(n["value"] for n in fr["nodes"] if n["step"] == step), fr["total"], places=1)
            for n in fr["nodes"]:
                if n["step"] == "Payer":
                    self.assertEqual(n["state"], "partial" if (n["node"], m) in held else "confirmed", (m, n))
                else:   # holds sit on payer and month: a bill kind or specialty can't say which hold falls in it
                    self.assertEqual(n["state"], "unknown" if any(hm == m for _p, hm in held) else "confirmed", (m, n))

    def test_measure_rides_in_the_model_as_an_image(self):
        ir = f.add_powerbi(self.ir)
        tm = b.tmdl_files(ir)["tables/Claim.tmdl"]
        self.assertIn("measure '%s' =" % f.FLEX_MEASURE, tm)
        self.assertIn("dataCategory: ImageUrl", tm)
        bim = b.to_bim(ir)
        m = next(m for t in bim["model"]["tables"] for m in t.get("measures", []) if m["name"] == f.FLEX_MEASURE)
        self.assertEqual(m["dataCategory"], "ImageUrl")
        page = b.pbir_files(ir, "R", "S", {"pages": [f.powerbi_page(self.ir)]})
        vis = [v for k, v in page.items() if k.endswith("visual.json")]
        img = next(v for v in vis if v["visual"].get("objects", {}).get("grid"))
        self.assertEqual(img["visual"]["query"]["queryState"]["Values"]["projections"][0]["field"]["Measure"]["Property"], f.FLEX_MEASURE)

    def test_tableau_workbook_shape(self):
        import tableau_shape_check as sc
        text, gir = f.to_twb_flex(self.sk)
        root = ET.fromstring(text.encode())
        self.assertEqual(sc.check_root(root), [])
        ws = root.find("worksheets/worksheet")
        self.assertEqual([m.get("class") for m in ws.iter("mark")], ["Polygon", "Polygon", "Text"])
        self.assertTrue(ws.find("table/pages/column").text.endswith("[none:frame:nk]"))
        self.assertEqual(ws.find("table/view/aggregation").get("value"), "false")
        rows = gir["tables"][0]["rows"]
        self.assertEqual(sorted({r["frame"] for r in rows}), self.sk.months)
        pal = {m.find("bucket").text.strip('"'): m.get("to") for m in root.iter("map") if m.get("to")}
        self.assertEqual(set(pal), {r["color"] for r in rows})            # every colour key is mapped...
        self.assertTrue(all(k.split("|")[1] == v for k, v in pal.items()))  # ...to the hex it carries
        ds = root.find("datasources/datasource")
        self.assertIsNotNone(ds.find("style/style-rule/encoding[@type='palette']"))   # in the data source, where Desktop keeps it
        z = [int(r["color"].split("|")[0]) for r in sorted(rows, key=lambda r: (r["frame"], r["shape"])) if r["frame"] == "2025-05"]
        self.assertEqual(z, sorted(z))   # sorting by colour or by shape gives the same stacking
        shapes = {}
        for r in rows:
            shapes.setdefault(r["shape"], []).append(r)
            self.assertTrue(-5 <= r["y"] <= f.H + 5 and -100 <= r["x"] <= f.W + 5, r)
        for sid, pts in shapes.items():
            self.assertTrue(pts[0]["kind"] == "label" or len(pts) >= 3, sid)
            self.assertEqual([p["pt"] for p in pts], list(range(len(pts))), sid)

    def test_diagnostic_variants_are_whole_workbooks(self):
        import tableau_shape_check as sc
        text, _gir = f.to_twb_flex(self.sk)
        root = ET.fromstring(text.encode())
        self.assertEqual([c.get("type") for c in root.iter("card") if c.get("type") == "currpage"], ["currpage"])
        self.assertNotIn("[state]", text)   # a column called state gets a geographic role in Tableau (Habitat 457)
        for name, switches in f.DIAGNOSTIC_VARIANTS.items():
            v = ET.fromstring(f.flex_variant(text, switches).encode())
            self.assertEqual(sc.check_root(v), [], name)
            tl = v.find("worksheets/worksheet/table")
            self.assertEqual(tl.find("pages") is None, "nopages" in switches, name)
            self.assertEqual(len(tl.find("panes")), 2 if "nolabels" in switches else 3, name)
            self.assertEqual("[sum:pt:ok]" in f.flex_variant(text, switches), "discretepath" in switches, name)

    def test_tableau_geometry_matches_the_reference_nodes(self):
        # every front node polygon's height is its value's share of the column, as in the Power BI picture
        rows = f.tableau_geometry(self.sk)
        m = "2025-05"
        nodes = [r for r in rows if r[0] == m and r[2] == "node"]
        heights = {}
        for r in nodes:
            heights.setdefault(r[1], []).append(r[6])
        hs = sorted((max(v) - min(v)) for v in heights.values())
        w = f.witness(self.sk, [m])["months"][m]
        avail0 = f.SH - f.GAP * (len(self.sk.order[0]) - 1)
        for n in [n for n in w["nodes"] if n["step"] == "Payer"]:
            want = avail0 * n["value"] / w["total"]
            self.assertTrue(any(abs(h - want) < 0.6 for h in hs), (n, want))

    def test_studio_tab_lists_every_cue_for_both_tools(self):
        for c in f.SURVIVAL:
            for k in ("powerbi", "tableau"):
                self.assertIn(c[k][0], ("kept", "changed", "lost"), c)
                self.assertTrue(c[k][1])



class EscLens(unittest.TestCase):
    def test_nb71e_esc_encodes_percent_before_hash(self):
        from urllib.parse import unquote
        for text in ("100%23 off", "#1", "50% & <b>", "%2523", "a%b#c"):
            enc = f.esc(text)
            self.assertNotIn("#", enc)
            self.assertEqual(unquote(enc).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">"), text, enc)

class C97Round3(unittest.TestCase):
    """C97R3-07 (Antigravity): the reference (Py) clamped a negative adjustment to 0 where the DAX sums it, and read raw
    ir['holds'] where the file carries only the audience's holds."""

    def _ir(self):
        ir = b.new_ir("FlexNeg", audience="internal")
        ir["tables"] = [
            {"name": "Payer", "columns": [{"name": "payer", "datatype": "string"}], "measures": [], "hierarchies": [], "rows": [{"payer": "BB"}]},
            {"name": "Calendar", "columns": [{"name": "month", "datatype": "string"}, {"name": "maturity", "datatype": "string"}],
             "measures": [], "hierarchies": [], "rows": [{"month": "2026-01", "maturity": "complete"}, {"month": "2026-02", "maturity": "complete"}]},
            {"name": "Claim", "columns": [{"name": "payer", "datatype": "string"}, {"name": "month", "datatype": "string"},
                                          {"name": "bill_kind", "datatype": "string"}, {"name": "paid_v", "datatype": "decimal"},
                                          {"name": "secret_attr", "datatype": "string", "derpy": {"sensitivity": "restricted"}}],
             "measures": [{"name": "paid", "caption": "Paid", "formula": "sum(Claim.paid_v)", "derpy": {"holds": 1, "hold_attr": "secret_attr"}}],
             "hierarchies": [],
             "rows": [{"payer": "BB", "month": "2026-01", "bill_kind": "IP", "paid_v": 500.0},
                      {"payer": "BB", "month": "2026-01", "bill_kind": "IP", "paid_v": -200.0},
                      {"payer": "BB", "month": "2026-02", "bill_kind": "IP", "paid_v": 400.0}]}]
        ir["relationships"] = [{"from_table": "Claim", "from_column": "payer", "to_table": "Payer", "to_column": "payer", "active": True},
                               {"from_table": "Claim", "from_column": "month", "to_table": "Calendar", "to_column": "month", "active": True}]
        ir["holds"] = [{"attr": "secret_attr", "code": "H1", "reason": "secret", "keys": {"payer": "BB", "month": "2026-01"}}]
        return ir

    def test_the_reference_sums_as_the_dax_does_and_reads_the_files_holds(self):
        ir = self._ir()
        sk = f.Sankey(ir, {"name": "Test Flow", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind"], "time": "Calendar.month", "ghosts": 1})
        py = f.Py(sk, "2026-01")
        self.assertEqual(py.total_m("2026-01"), b.evaluate(ir, "paid", "Calendar.month")["2026-01"]["value"])
        self.assertEqual(py.measure(0, {0: "BB"}), 300.0)
        self.assertIsNone(b.holds_table(ir))
        self.assertEqual(py.state({0: "BB"}), "confirmed")

    def test_mixed_signs_never_overflow_the_sheet(self):
        """PR 130 review (Codex CB04): January IP +500 and OP -200 total 300; scaled by 300 the IP node ran 916.67 units
        down a 560-unit sheet and OP got a negative height. A same-category cancellation (the control) still draws."""
        for bill_kind, note in (("OP", True), ("IP", False)):
            ir = self._ir()
            ir["tables"][2]["rows"][1]["bill_kind"] = bill_kind
            sk = f.Sankey(ir, {"name": "Test Flow", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind"], "time": "Calendar.month", "ghosts": 1})
            P = f.layout(sk, f.Py(sk, "2026-01"))
            front = P[[i for i, p in enumerate(P) if p[0] == "open"][-1]:]
            for p in front:
                if p[0] == "node" and p[-1]:
                    self.assertLessEqual(p[2] + p[4], f.SY0 + f.SH + 1e-6, (bill_kind, p))
                    self.assertGreaterEqual(p[4], 0)
            notes = [p for p in P if p[0] == "note" and p[-1]]
            self.assertEqual(bool(notes), note, bill_kind)
            self.assertEqual("negative" in f.svg(sk, "2026-01"), note, bill_kind)   # the SVG says why, as the note does
            f.tableau_geometry(sk)
            self.assertEqual("negative" in f.dax_measure(sk), True)   # the DAX carries the note, shown on its condition


    def test_offsetting_mixed_sign_flows_stay_on_the_sheet(self):
        """PR130-R2-AG-02 (Antigravity, e5161959): AA IP +500 / OP -200 and BB IP -200 / OP +500 net to positive nodes
        (TD == T == 600), but the positive ribbons out of each payer ran past its node and off the sheet, with no note."""
        ir = self._ir()
        ir["tables"][0]["rows"] = [{"payer": "AA"}, {"payer": "BB"}]
        ir["tables"][2]["rows"] = [{"payer": "AA", "month": "2026-01", "bill_kind": "IP", "paid_v": 500.0},
                                   {"payer": "AA", "month": "2026-01", "bill_kind": "OP", "paid_v": -200.0},
                                   {"payer": "BB", "month": "2026-01", "bill_kind": "IP", "paid_v": -200.0},
                                   {"payer": "BB", "month": "2026-01", "bill_kind": "OP", "paid_v": 500.0},
                                   {"payer": "BB", "month": "2026-02", "bill_kind": "IP", "paid_v": 400.0}]
        ir["holds"] = []
        sk = f.Sankey(ir, {"name": "Test Flow", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind"], "time": "Calendar.month", "ghosts": 1})
        P = f.layout(sk, f.Py(sk, "2026-01"))
        front = P[[i for i, p in enumerate(P) if p[0] == "open"][-1]:]
        nodes = {(p[1], p[2]): p for p in front if p[0] == "node"}
        for p in front:
            if p[0] == "node" and p[-1]:
                self.assertLessEqual(p[2] + p[4], f.SY0 + f.SH + 1e-6, p)
            if p[0] == "ribbon" and p[-1]:
                self.assertLessEqual(p[2] + p[3], f.SY0 + f.SH + 1e-6, p)
                self.assertLessEqual(p[5] + p[6], f.SY0 + f.SH + 1e-6, p)
        self.assertTrue([p for p in P if p[0] == "note" and p[-1]])
        self.assertIn("negative", f.svg(sk, "2026-01"))
        self.assertNotIn("negative", f.svg(sk, "2026-02"))   # a month with no negative flow says nothing
        for row in f.tableau_geometry(sk):
            if row[0] == "2026-01" and row[2] in ("node", "ribbon"):
                self.assertGreaterEqual(row[6], f.H - (f.SY0 + f.SH) - 1e-6, row)

    def test_a_never_positive_pair_still_shows_the_note(self):
        """PR130-R3-AG-01 (Antigravity, c0308b57): AA IP +500 / OP -200 and BB IP -200 / OP +500 with no positive month
        for AA-OP or BB-IP: those pairs aren't drawn, so their negatives weren't read, and the note was missing though
        the sheet is sized to 1000 for a 600 total. The note shows whenever the drawn total runs past the net total."""
        ir = self._ir()
        ir["tables"][0]["rows"] = [{"payer": "AA"}, {"payer": "BB"}]
        ir["tables"][2]["rows"] = [{"payer": "AA", "month": "2026-01", "bill_kind": "IP", "paid_v": 500.0},
                                   {"payer": "AA", "month": "2026-01", "bill_kind": "OP", "paid_v": -200.0},
                                   {"payer": "BB", "month": "2026-01", "bill_kind": "IP", "paid_v": -200.0},
                                   {"payer": "BB", "month": "2026-01", "bill_kind": "OP", "paid_v": 500.0}]
        ir["holds"] = []
        sk = f.Sankey(ir, {"name": "Test Flow", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind"], "time": "Calendar.month", "ghosts": 1})
        P = f.layout(sk, f.Py(sk, "2026-01"))
        self.assertTrue([p for p in P if p[0] == "note" and p[-1]])
        self.assertIn("negative", f.svg(sk, "2026-01"))
        dax = f.dax_measure(sk)
        cond = re.search(r'IF\(([^,]*?), "<text[^"]*negative', dax)
        self.assertTrue(cond, "note condition not found")
        expr, seen = cond.group(1), set()
        while re.search(r"_v\d+", expr) and len(seen) < 50:   # unfold the VARs the condition reads
            for v in set(re.findall(r"_v\d+", expr)) - seen:
                seen.add(v)
                m = re.search(r"VAR %s = (.*)" % v, dax)
                expr = expr.replace(v, "(%s)" % m.group(1)) if m else expr
            if not set(re.findall(r"_v\d+", expr)) - seen:
                break
        self.assertIn("+ 0.000000001", expr)   # the DAX reads the drawn total against the net, with tolerance

    def test_the_dax_note_needs_a_real_negative(self):
        """PR 130 recheck (Codex): the DAX compared two equal totals exactly and showed the note where Python, with
        its tolerance, did not. The note's DAX condition reads negative flows directly, with the same tolerance."""
        ir = self._ir()
        sk = f.Sankey(ir, {"name": "Test Flow", "measure": "paid", "steps": ["Payer.payer", "Claim.bill_kind"], "time": "Calendar.month", "ghosts": 1})
        dax = f.dax_measure(sk)
        cond = re.search(r'IF\(([^,]*?), "<text[^"]*negative', dax)
        self.assertTrue(cond, "note condition not found")
        self.assertNotRegex(cond.group(1), r"^\(?_v\d+ > _v\d+\)?$")


if __name__ == "__main__":
    unittest.main()
