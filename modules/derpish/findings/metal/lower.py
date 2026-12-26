# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The shared front end for the metal rungs (Will, 2026-12-18: take Derpish down to the CPU and below).

It reads a program's step rows and each word's row in rows/lowering.csv, and turns them into one small tree per
step: the yes plane, the known plane and the values, written in the primitives of rows/primitives.csv. The
backends (to_c.py for today's CPUs, to_6502.py for a Commodore 64) only walk these trees, so the rows stay the
single source: change a lowering row and every rung below it changes with it."""
import ast
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import derpish as dl  # noqa: E402


class Words:
    """Text values become small whole numbers (a dictionary, as column stores do), so every lane is a number."""

    BLANK = 1   # the empty text; every other blank text (spaces only) counts down from here, every other text up

    def __init__(self):
        self.code, self.text = {"": self.BLANK}, {self.BLANK: ""}
        self.low, self.high = self.BLANK, self.BLANK

    def __call__(self, s):
        """Each text keeps its own code, so ' ' is not '' (break-it D01/D02); blank texts get codes of 1 or less
        and the rest 2 or more, so *is empty* is still one compare (code <= 1)."""
        if s not in self.code:
            if s.strip():
                self.high += 1
                c = self.high
            else:
                self.low -= 1
                c = self.low
            self.code[s], self.text[c] = c, s
        return self.code[s]


EPOCH = dt.date(1970, 1, 1)   # a day is a whole number of days since this one, so days fit any lane


def day_number(d):
    return (d - EPOCH).days


def read_back(unit, v):
    """A lane value back in the interpreter's own form, by the unit its lowering row gives."""
    if unit == "day":
        return EPOCH + dt.timedelta(days=v)
    if unit == "week":
        return EPOCH + dt.timedelta(days=v)  # week of gives the Monday as a day (B35 weekly probe, 2026-12-19)
    if unit == "month":
        return "%04d-%02d" % (v // 12, v % 12 + 1)
    if unit == "quarter":
        return "%04d-Q%d" % (v // 4, v % 4 + 1)
    if unit == "year":
        return "%04d" % v
    return v


def lowering_rows(T):
    return {r["word"]: r for r in csv.DictReader(open(os.path.join(T.rows, "lowering.csv"), encoding="utf-8"))}


class _Fold(ast.NodeTransformer):
    def visit_UnaryOp(self, node):   # -719162 is one constant, so the back ends never see a minus sign
        node = self.generic_visit(node)
        if isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            return ast.Constant(-node.operand.value)
        return node


def parse(formula):
    return _Fold().visit(ast.parse(formula.replace(";", ","), mode="eval").body) if formula else None


def by_need(steps):
    """Steps in an order where each comes after the steps it names (Derpish runs by name, so the step column is
    only how a writer listed them; thread "Test how models order steps in Derpish", 2026-12-22: scrambled step
    rows lowered 0 wrong answers but were refused 68% of the time before this). Stable: a list already in a
    working order comes back unchanged, so every existing program lowers to the same code."""
    names = {s["name"] for s in steps}
    need = {s["name"]: {a for a in (s["args"].split("|") if s["args"] else []) if a in names and a != s["name"]}
            for s in steps}
    out, done = [], set()
    while len(out) < len(steps):
        nxt = next((s for s in steps if s["name"] not in done and need[s["name"]] <= done), None)
        if nxt is None:
            raise ValueError("steps name each other in a circle: %s" % sorted(names - done))
        out.append(nxt)
        done.add(nxt["name"])
    return out


class Program:
    """One program, lowered: .steps is a list of dicts with name, word, kind ('bits' or 'col') and leaves, and
    .inputs lists the columns read. Leaves: ('const', n), ('list', [n...]), ('input', col), ('lane', step),
    ('valid', col), ('known', step), ('yes', step), ('all',)."""

    def __init__(self, T, program, scope, arg):
        self.T, self.scope, self.arg = T, scope, arg
        self.words = Words()
        p = T.program(program, scope)
        if p is None:
            raise KeyError((program, scope))
        key = (p["program"], p["scope"])
        self.answer = p["gives"]
        if "|" in self.answer:
            raise NotImplementedError("metal requires a single answer for %s" % program)
        low = lowering_rows(T)
        self.steps, self.inputs, kinds = [], [], {}
        self.checks = []
        self.units, self.gives, self.field_col = {}, {}, {}
        self.step_args = {}   # each step's own arguments, so 'either' can say what its two branches hold   # unit of each input column (from the data) and each step's 'gives' row
        self.whole_columns = set()
        raw_columns = set()
        for st in by_need(T.steps[key]):
            row = low.get(st["word"])
            if row is None:
                raise NotImplementedError("no lowering row for %r yet" % st["word"])
            args = st["args"].split("|") if st["args"] else []
            leaves = {}
            if st["word"] in ("field", "whole number field"):
                if len(args) != 2 or args[0] != self.arg:
                    raise NotImplementedError("field on %r isn't lowered" % (args[0] if args else ""))
                fk = dl.arg_kind(args[1])
                if fk == "text":
                    col = args[1][1:-1]
                elif fk == "ctx":
                    ctx_row = self.T.ctx(args[1][1:], self.scope)
                    if ctx_row is None:
                        raise NotImplementedError("field context %r is not set at %r" % (args[1], self.scope))
                    col = dl.ctx_value(ctx_row)
                    if not isinstance(col, str):
                        raise NotImplementedError(
                            "field context %r must be text, got %s" % (args[1], type(col).__name__)
                        )
                else:
                    raise NotImplementedError("dynamic field name %r isn't lowered" % args[1])
                (self.whole_columns if st["word"] == "whole number field" else raw_columns).add(col)
                if col in self.whole_columns and col in raw_columns:
                    raise NotImplementedError("cannot share a lane between checked and raw reads")
                if col not in self.inputs:
                    self.inputs.append(col)
                self.gives[st["name"]] = ("input", col)
                self.field_col[st["name"]] = col
                self.steps.append({"name": st["name"], "word": "field", "kind": "col", "col": col,
                                   "yes": None, "known": ("valid", col), "value": ("input", col)})
                kinds[st["name"]] = "col"
                continue
            for i, a in enumerate(args, 1):
                x, k, y = self.leaf(a, kinds)
                leaves.update({"x%d" % i: x, "k%d" % i: k, "y%d" % i: y, "m%d" % i: self.missing(a)})
            self.step_args[st["name"]] = (st["word"], args)
            if st["word"] in ("is", "is one of"):
                self.same_kind(st["word"], args, leaves, kinds)
                self.checks.append((st["word"], args, leaves, dict(kinds)))
            if st["word"] == "either" and kinds.get(args[0]) != "bits":
                raise NotImplementedError("'either' picks with a yes/no; %r isn't one on the chips" % args[0])
            if st["word"] == "either" and (leaves["x2"] is None) != (leaves["x3"] is None):
                raise NotImplementedError("'either' cannot combine a yes/no and a value")
            if st["word"] in self.REQUIRES or self.ORDERS & set(row["lanes"].split("|")):
                self.check_units(st["word"], args, kinds)
                self.checks.append((st["word"], args, leaves, dict(kinds)))
            # the same choice bits.py makes: either picks values when its branches are values
            bits = bool(row["yes"]) and not (row["value"] and leaves.get("x2") is not None)
            kind = "bits" if bits else "col"
            kinds[st["name"]] = kind
            g = row.get("gives") or "x1"
            source = leaves.get(g) if g[0] == "x" else g
            # Packed constants lose their unit (a day becomes an integer).
            # Inputs and lanes must stay live so each batch can supply its unit.
            if source and source[0] == "const":
                source = self.static_unit(args[int(g[1:]) - 1], kinds)
            self.gives[st["name"]] = source
            self.steps.append({"name": st["name"], "word": st["word"], "kind": kind, "leaves": leaves,
                               "yes": parse(row["yes"]) if bits else None, "known": parse(row["known"]),
                               "value": None if bits else parse(row["value"])})
        self.kinds = kinds
        self.one_kind_answer()

    def one_kind_answer(self):
        """A value answer (or group key) must be one kind: a lane that may hold a text code or a month number
        reads back as whichever the decoder guesses (C53 choice/group: text codes came back as months, and two
        equal Januaries landed in two groups)."""
        if self.kinds.get(self.answer) == "col" and self.static_unit(self.answer, self.kinds) == "mixed":
            raise NotImplementedError("the answer may be a text or a number, so it can't be read back")

    def static_unit(self, a, kinds):
        """What an argument holds, when the program alone says so (inputs are only known from the data)."""
        k = dl.arg_kind(a)
        if k == "number":
            return "number"
        if k == "text":
            return "text"
        if k == "ctx":
            v = dl.ctx_value(self.T.ctx(a[1:], self.scope))
            if isinstance(v, bool):
                return "bits"
            if isinstance(v, list):
                return "number" if all(isinstance(e, int) for e in v) else "text"
            return "day" if isinstance(v, dt.date) else "number" if isinstance(v, int) else "text"
        if a == self.arg or a in self.field_col:
            return self.units.get(self.field_col.get(a, a))
        word, sargs = self.step_args.get(a, (None, []))
        if word == "either" and kinds.get(a) == "col":
            # A lane picked from two branches holds whatever either branch holds. Text codes and numbers share
            # the lane, so a text branch and a number branch can't be told apart there (C53: "A" and 2 were the
            # same lane value). Known only once both branches are.
            b = [self.static_unit(x, kinds) for x in sargs[1:3]]
            if "mixed" in b or (None not in b and b[0] != b[1]):
                return "mixed"
            known = [x for x in b if x is not None]
            return known[0] if known else None   # an input with no value yet holds nothing to mix up
        if kinds.get(a) == "bits":
            return "bits"
        return self.unit(a, unknown_input=None, kinds=kinds)

    CAL = {"month": lambda t: int(t[:4]) * 12 + int(t[5:7]) - 1, "quarter": lambda t: int(t[:4]) * 4 + int(t[6]) - 1,
           "year": lambda t: int(t), "week": lambda t: day_number(t if isinstance(t, dt.date) else dt.date.fromisoformat(t)),
           "day": lambda t: day_number(dt.date.fromisoformat(t))}

    def same_kind(self, word, args, leaves, kinds, convert=True):
        """'is' must compare like with like (break-it D04/D05/D10): a month is compared as a month, so a written
        "2024-01" becomes that month's number; a month is never compared with a year, a number or a text code; and
        yes/no answers aren't compared here yet. What can't be lowered faithfully is refused, never guessed.
        convert=False is the check made once the data is known: code may already be written from these leaves, so
        nothing changes then; a written calendar text met by an input that turns out to hold days is refused
        (C53 reuse: a leaf changed by one batch was read with the next batch's codes)."""
        u = [self.static_unit(a, kinds) for a in args[:2]]
        if "mixed" in u:
            raise NotImplementedError("'%s' on a value that may be a text or a number isn't lowered" % word)
        if "bits" in u:
            raise NotImplementedError("'%s' on two yes/no answers isn't lowered yet" % word)
        if None in u or u[0] == u[1]:
            return
        for i, j in ((0, 1), (1, 0)):
            if u[i] in self.CAL and u[j] == "text" and dl.arg_kind(args[j]) == "text":
                t = args[j][1:-1]
                try:
                    v = self.CAL[u[i]](t)
                except (ValueError, IndexError):
                    break
                # Only a text written exactly as the interpreter writes that unit can match it (C53: "2024-13" and
                # "2025-01-31" packed into January 2025 though the interpreter says no). Anything else is refused.
                back = read_back(u[i], v)
                if (back.isoformat() if isinstance(back, dt.date) else back) != t:
                    break
                if leaves["x%d" % (j + 1)] == ("const", v):
                    return
                if not convert:
                    raise NotImplementedError("a written %s met an input whose kind is only known from the data" % u[i])
                leaves["x%d" % (j + 1)] = ("const", v)
                return
        raise NotImplementedError("'%s' between a %s and a %s isn't lowered yet" % (word, u[0], u[1]))

    ORDERS = {"cmp_ge", "cmp_gt", "cmp_le", "cmp_lt", "min", "max"}

    REQUIRES = {
        "is empty": "text",
        **dict.fromkeys(("not", "both", "any of"), "bits"),
        **dict.fromkeys(("plus", "minus", "times", "divided by", "out of"), "number"),
        **dict.fromkeys(("day before", "week of", "month of", "quarter of", "year of"), "day"),
    }

    def check_units(self, word, args, kinds):
        """Check operands before their lanes lose type information. Repeat for each batch.
        Missing inputs constrain nothing. Order requires one shared, ordered representation.
        """
        required = self.REQUIRES.get(word)
        for a in args[:2]:
            unit = self.static_unit(a, kinds)
            # A value column never supplies a yes mask, even for an all-missing batch.
            if unit is None and required != "bits":
                continue
            if required is None:
                if unit not in self.CAL and unit != "number":
                    raise NotImplementedError("'%s' cannot order %s lanes" % (word, unit))
                required = unit
            if unit != required:
                raise NotImplementedError("'%s' requires %s, got %s" % (word, required, unit))

    EITHER_MISSING = "(y1 & m2) | (~y1 & k1 & m3)"

    def missing(self, a):
        """A plain missing value (an input with no value) is not the same as a held answer: 'is' counts missing as
        a value, but lets a hold travel. Raw inputs can be plainly missing, and so can 'either' when the branch it
        picks is (break-it D11)."""
        if a == self.arg:
            return ("missing", a)
        col = self.field_col.get(a)
        if col and col not in self.whole_columns:
            return ("missing", col)
        st = next((s for s in self.steps if s["name"] == a), None)
        if st and st["word"] == "either" and (st["leaves"].get("m2") or st["leaves"].get("m3")):
            L = st["leaves"]
            return ("tree", parse(self.EITHER_MISSING), {n: L.get(n) for n in ("y1", "k1", "m2", "m3")})
        return None

    def leaf(self, a, kinds):
        k = dl.arg_kind(a)
        if k == "number":
            return ("const", self.fits(int(a))), ("all",), None
        if k == "text":
            return ("const", self.words(a[1:-1])), ("all",), None
        if k == "ctx":
            v = dl.ctx_value(self.T.ctx(a[1:], self.scope))
            if isinstance(v, list):   # a list of numbers stays numbers (break-it D03)
                return ("list", [self.fits(s) if isinstance(s, int) else self.words(s) for s in v]), ("all",), None
            if isinstance(v, bool):
                return None, ("all",), ("const", 1 if v else 0)
            if isinstance(v, dt.date):
                return ("const", day_number(v)), ("all",), None
            return ("const", self.fits(v) if isinstance(v, int) else self.words(v)), ("all",), None
        if a == self.arg:   # the argument itself used as a value (a place, not a row of fields)
            if a not in self.inputs:
                self.inputs.append(a)
            return ("input", a), ("valid", a), None
        if kinds[a] == "bits":
            return None, ("known", a), ("yes", a)
        return ("lane", a), ("known", a), None

    @staticmethod
    def fits(n, lo=-2**31, hi=2**31 - 1):
        """A number written in the program must fit the lane, or the program isn't lowered (break-it D08: C wrapped
        it, Rust refused to build, DuckDB overflowed)."""
        if not lo <= n <= hi:
            raise NotImplementedError("the number %d doesn't fit a 32-bit lane" % n)
        return n

    def frame(self, rows):
        """The inputs as a table for SQL back ends: cN holds the lane value (NULL when not valid) and mN says the
        raw value was plainly missing, so a number too big for the lane is held, never missing (break-it D07)."""
        import pandas as pd
        enc = self.encode(rows)
        cols = {}
        for j, col in enumerate(self.inputs):
            vals, ok = enc[col]
            cols["c%d" % j] = pd.array([v if o else None for v, o in zip(vals, ok)], dtype="Int32")
            cols["m%d" % j] = pd.array([not o and v == 0 for v, o in zip(vals, ok)], dtype="boolean")
        return pd.DataFrame(cols, index=range(len(rows)))

    def encode(self, rows, lo=-2**31, hi=2**31 - 1):
        """{col: (values, valid)} for a list of row dicts: texts as codes, missing as 0 with a valid bit of 0.
        A number the lane can't hold (lo..hi, an i32 by default) is held too, never cut down to fit (fork
        tongue-bottom-up: narrowing must say so); it is stored as 1 with a valid bit of 0, so the missing plane
        (valid 0 and value 0) never mistakes it for a missing value (break-it D07)."""
        out = {}
        self.units = {}   # what each input holds is this batch's, not the last one's (C53 reuse)
        for c in self.inputs:
            vals, ok = [], []
            for r in rows:
                v = r.get(c) if isinstance(r, dict) else r
                if c in self.whole_columns and v is not None and type(v) is not int:
                    ok.append(False)
                    vals.append(1)
                    continue
                if v is None:
                    pass
                elif isinstance(v, float) or not isinstance(v, (int, str, dt.date)):
                    # the lanes hold whole numbers; a float is refused, never crashed on or cut (C53 order)
                    raise NotImplementedError("input %r holds a %s, which no lane holds yet" % (c, type(v).__name__))
                else:
                    kind = "day" if isinstance(v, dt.date) else "text" if isinstance(v, str) else "number"
                    if self.units.get(c, kind) != kind:   # one column, one kind (contracts.csv), or codes collide
                        raise NotImplementedError("input %r holds both a %s and a %s" % (c, self.units[c], kind))
                    self.units[c] = kind
                if isinstance(v, dt.date):
                    v = day_number(v)
                if isinstance(v, int) and not isinstance(v, bool) and not lo <= v <= hi:
                    ok.append(False)
                    vals.append(1)
                    continue
                ok.append(v is not None)
                vals.append(0 if v is None else v if isinstance(v, int) else self.words(v))
            out[c] = (vals, ok)
        for word, args, leaves, kinds in self.checks:   # now the data says what each input holds
            if word in ("is", "is one of"):
                self.same_kind(word, args, leaves, kinds, convert=False)
            else:
                self.check_units(word, args, kinds)
        self.one_kind_answer()
        return out

    def decode(self, kind, yes, known, value):
        if not known:
            return "held"
        if kind == "bits":
            return bool(yes)
        # 'either' inherits x2 in gives, but only x3 may have values in this batch.
        unit = self.static_unit(self.answer, self.kinds) or self.unit(self.answer)
        if unit == "text":
            return self.words.text[value]
        return read_back(unit, value)

    def unit(self, name, unknown_input="number", kinds=None):
        """day, week, month, quarter, year or number: what a step's lane holds, followed through 'gives'."""
        g = self.gives.get(name)
        for _ in range(len(self.steps) + 2):
            if g is None or isinstance(g, str):
                return g or "number"
            if g[0] == "input":
                return self.units.get(g[1], unknown_input)
            if g[0] == "lane":
                # Follow ordinary inherited lanes iteratively. At a choice, x3
                # may carry the only known unit, so inspect both branches.
                if kinds is not None and self.step_args.get(g[1], (None,))[0] == "either":
                    return self.static_unit(g[1], kinds)
                g = self.gives.get(g[1])
                continue
            return "number"
        return "number"


def test_operand_units():
    """Run with python lower.py. Check refusal, decoding and batch reuse before code generation."""

    T = dl.Language()
    choice = 'low=plus(f_finish|1);room=at least(60|low);choice=either(room|low|"full");'
    minutes = [{"finish": x} for x in (0, 1, 2, 60)]
    leap = dt.date(2024, 2, 29)
    T.context["review", "cutoff"] = {"kind": "day", "value": leap.isoformat()}
    rows_day = [{"a": None, "c": -1, "d": leap}]
    pred = "p=at least(f_c|0);"
    day = pred + "e=either(p|f_a|f_d);"
    month = pred + "m=month of(f_d);e=either(p|f_a|m);l=larger of(e|m)"
    cases = [
        ("R4 add", "m=day before(@cutoff);s=plus(m|1)", rows_day),
        ("R4 order", "m=earlier of(@cutoff|f_d);s=at least(m|0)", rows_day),
        ("R1 add", day + "m=day before(e);s=plus(m|1)", rows_day),
        ("R1 order", month + ";s=at least(l|f_d)", rows_day),
        ("R1 blank", day + "m=day before(e);s=is empty(m)", rows_day),
        ("R2 not", "s=not(f_a)", [{"a": 1}]),
        ("R2 both", pred + "s=both(p|f_a)", [{"a": 1, "c": 1}]),
        ("R2 any", pred + "s=any of(f_a|p)", [{"a": None, "c": 1}]),
        ("M1A", choice + "p=times(choice|1)", minutes[:2] + minutes[-1:]),
        ("M1B", choice + 'p=times(choice|1);s=is(p|"full")', minutes),
        ("M3A", choice + "s=is empty(choice)", minutes),
        ("M3B", "s=is empty(f_x)", [{"x": x} for x in (-5, 0, 1, 2, None)]),
        ("M4", "p=at least(f_c|0);q=at least(f_c|10);s=either(p|q|99)", [{"c": c} for c in (15, 5, -1)]),
        ("M4 reverse", "p=at least(f_c|0);s=either(p|99|p)", [{"c": 1}]),
        ("M6A", "s=plus(f_a|f_b)", [{"a": "x", "b": "y"}, {"a": "w"}, {"b": "WRONG"}]),
        ("M6B", "p=plus(1|f_finish);s=at least(60|p)", [{"finish": x} for x in ("hello", "world")]),
        ("M6C date", "s=plus(f_d|1)", [{"d": dt.date(2024, 1, 1)}]),
        ("M6C number", "s=month of(f_x)", [{"x": 0}]),
    ]
    for label, left, right, d, e in [
        ("M5A", "month", "year", "1999-12-01", "2000-01-01"),
        ("M5B", "quarter", "year", "1999-10-01", "2000-01-01"),
        ("M5C", "month", "quarter", "2024-01-01", "2024-04-01"),
    ]:
        cases.append((label, f"a={left} of(f_d);b={right} of(f_e);s=at least(a|b)",
                      [{"d": dt.date.fromisoformat(d), "e": dt.date.fromisoformat(e)}]))

    def build(label, steps, rows):
        key = (label, "review")
        program = [{"name": "f_" + c, "word": "field", "args": f'row|"{c}"'}
                   for c in sorted({c for row in rows for c in row})]
        for step in steps.split(";"):
            name, expr = step.split("=")
            word, args = expr[:-1].split("(")
            program.append({"name": name, "word": word, "args": args})
        T.steps[key] = program
        T.programs[key] = {"program": label, "scope": "review", "gives": name}
        return Program(T, label, "review", "row")

    for steps, value, expected in [
        (day + "s=day before(e)", day_number(leap) - 1, leap - dt.timedelta(days=1)),
        (day + "s=earlier of(e|f_d)", day_number(leap), leap),
        ("s=day before(@cutoff)", day_number(leap) - 1, leap - dt.timedelta(days=1)),
        ("s=earlier of(@cutoff|f_d)", day_number(leap), leap),
        ("s=later of(@cutoff|f_d)", day_number(leap), leap),
        ("m=day before(@cutoff);s=month of(m)", 24289, "2024-02"),
        (pred + "m=later of(@cutoff|f_d);e=either(p|f_d|m);s=day before(e)",
         day_number(leap) - 1, leap - dt.timedelta(days=1)),
        (month, 24289, "2024-02"),
    ]:
        prog = build("decode", steps, rows_day)
        prog.encode(rows_day)
        assert prog.decode("col", None, True, value) == expected
    match = build("match", month + ';s=is(l|"2024-02")', rows_day)
    match.encode(rows_day)
    assert match.steps[-1]["leaves"]["x2"] == ("const", 24289)
    build("logic", pred + "q=not(p);r=both(p|q);s=any of(q|r)", rows_day).encode(rows_day)

    accepted = []
    for label, steps, rows in cases:
        try:
            build(label, steps, rows).encode(rows)
        except NotImplementedError:
            continue
        accepted.append(label)
    assert not accepted, accepted

    # A failed numeric batch must not poison a later text batch on the same program.
    blank = Program(T, "M3B", "review", "row")
    blank.encode([{"x": None}])
    try:
        blank.encode([{"x": 1}])
    except NotImplementedError:
        pass
    else:
        raise AssertionError("numeric blank check accepted after missing input")
    blank.encode([{"x": " "}, {"x": "oak"}])
    Program(T, "M6B", "review", "row").encode(minutes)
    Program(T, "M6C number", "review", "row").encode([{"x": EPOCH}])


if __name__ == "__main__":
    test_operand_units()
