"""Bit flags as a view of tall rows: many yes/no facts about one entity packed into a few integers,
still decodable, explainable and checkable from rows.

Everything that decides behaviour is a row in rows/:
  sets.csv        a flag set: which entity, which tall attrs (attr_prefix), lane width, BI targets, version
  flags.csv       the decoding rows: bit -> flag, label, meaning, source (append-only; seal.csv guards it)
  flag_codes.csv  which source codes set a flag, with valid dates and the mapping version that added them
  derive.csv      the policy that turns codes into tall answers (lookback, when 'no' is known, approval)
  planes.csv      the four planes every set carries: yes, known, held, approved
  states.csv      tall answer (value, approval, held) <-> plane bits, both directions
  ops.csv         and / or / not over planes (Kleene logic, held travels); both / any of / not take their
                  yes and known formulas from Derpish's modules/derpish/rows/lowering.csv (column lowering)
  bi.csv          per target (SQL, DuckDB, Power BI, Tableau): bit test, and/or/not and display templates
  questions.csv   human-readable semantic-layer fields built from ops
  checks.csv      the gate (G1-G9)

The tall rows stay the truth. pack() builds planes from them, unpack() gives them back, gate() checks both.
Stdlib only; duckdb is optional (bench.py).
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
LOWERING = os.path.join(HERE, "..", "derpish", "rows", "lowering.csv")


def read(name, rows=ROWS):
    with open(os.path.join(rows, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Rows:
    """Every rows/*.csv table, read once."""

    def __init__(self, rows=ROWS):
        self.dir = rows
        self.sets = {r["set"]: r for r in read("sets.csv", rows)}
        self.flags = read("flags.csv", rows)
        self.codes = read("flag_codes.csv", rows)
        self.derive = {r["rule"]: r["value"] for r in read("derive.csv", rows)}
        self.planes = read("planes.csv", rows)
        self.states = read("states.csv", rows)
        self.ops = {r["op"]: r for r in read("ops.csv", rows)}
        self.lowering_file = LOWERING
        lowered = [r for r in self.ops.values() if r.get("lowering")]
        if lowered:  # one rule for the whole repo: both / any of / not come from Derpish's own lowering rows
            low = {r["word"]: r for r in read(os.path.basename(LOWERING), os.path.dirname(LOWERING))}
            for r in lowered:
                r["yes"], r["known"] = low[r["lowering"]]["yes"], low[r["lowering"]]["known"]
        self.bi = {r["target"]: r for r in read("bi.csv", rows)}
        self.questions = read("questions.csv", rows)
        self.values = read("values.csv", rows)
        self.checks = read("checks.csv", rows)
        seal = os.path.join(rows, "seal.csv")
        self.seal = read("seal.csv", rows) if os.path.exists(seal) else []
        vseal = os.path.join(rows, "seal-values.csv")
        self.vseal = read("seal-values.csv", rows) if os.path.exists(vseal) else []

    def flags_of(self, s, live_only=False):
        return [f for f in self.flags if f["set"] == s and not (live_only and f["retired"])]

    def find(self, flag):
        """(set, flags.csv row) for a flag name; names are unique across sets (G2)."""
        for f in self.flags:
            if f["flag"] == flag:
                return f["set"], f
        raise KeyError("no flags.csv row for %s" % flag)

    def code(self, s, flag, value):
        for v in self.values:
            if v["set"] == s and v["flag"] == flag and v["value"] == value:
                return int(v["code"])
        raise KeyError("no values.csv row for %s/%s = %s" % (s, flag, value))

    def value_of(self, s, flag, code):
        for v in self.values:
            if v["set"] == s and v["flag"] == flag and int(v["code"]) == code:
                return v["value"]
        return None

    def bit(self, s, flag):
        for f in self.flags_of(s):
            if f["flag"] == flag:
                return int(f["bit"])
        raise KeyError("no flags.csv row for %s/%s" % (s, flag))

    def flag_at(self, s, bit):
        for f in self.flags_of(s):
            if int(f["bit"]) == bit:
                return f
        return None


# ------------------------------------------------------------------ derive: source codes -> tall answers
def mapping(R, s, version):
    """{code: [(flag, valid_from, valid_to)]} for rows added at or before this mapping version."""
    out = {}
    for c in R.codes:
        if c["set"] == s and int(c["since"]) <= int(version):
            out.setdefault(c["code"], []).append((c["flag"], c["valid_from"], c["valid_to"]))
    return out


def stems(R, s):
    """Code family per flag: the first three characters of each of its codes (ICD-10 category)."""
    out = {}
    for c in R.codes:
        if c["set"] == s:
            out.setdefault(c["code"][:3], set()).add(c["flag"])
    return out


def months_before(a, b):
    """Whole months from date string a to date string b (YYYY-MM-DD)."""
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def derive(R, s, members, claims, as_of, version):
    """members: {entity: enrolled_from}; claims: [(entity, date, code, claim_id)].
    Returns tall rows [{entity, attr, value, approval, came_from}] and holds [{entity, attr, code, reason}]."""
    st = R.sets[s]
    look = int(R.derive["lookback_months"])
    known_after = int(R.derive["known_no_after_months"])
    approve_n = int(R.derive["approve_after_claims"])
    approve_no = int(R.derive["approve_no_after_months"])
    mp, fam = mapping(R, s, version), stems(R, s)
    hits, held = {}, {}
    for e, day, code, cid in claims:
        if day > as_of or months_before(day, as_of) >= look:
            continue
        matched = False
        for flag, vf, vt in mp.get(code, []):
            if (not vf or day >= vf) and (not vt or day <= vt):
                hits.setdefault((e, flag), []).append(cid)
                matched = True
        if not matched:
            for flag in fam.get(code[:3], ()):
                held.setdefault((e, flag), (code, day))
    tall, holds = [], []
    for e, since in sorted(members.items()):
        enrolled = months_before(since, as_of)
        long_enough = enrolled >= known_after
        for f in R.flags_of(s, live_only=True):
            attr, k = st["attr_prefix"] + f["flag"], (e, f["flag"])
            if k in hits:
                ids = sorted(set(hits[k]))
                tall.append(dict(entity=e, attr=attr, value="yes",
                                 approval="approved" if len(ids) >= approve_n else "proposed",
                                 came_from="|".join(ids)))
            elif k in held:
                code, day = held[k]
                holds.append(dict(entity=e, attr=attr, code="U1",
                                  reason="code %s on %s looks like %s but no flag_codes row (mapping v%s) is valid that day"
                                  % (code, day, f["flag"], version)))
            elif long_enough:
                tall.append(dict(entity=e, attr=attr, value="no",
                                 approval="approved" if enrolled >= approve_no else "proposed",
                                 came_from="no code in %d months, enrolled %d" % (look, enrolled)))
    return tall, holds


# ------------------------------------------------------------------ pack / unpack (the transposition)
def state_bits(R):
    return {(r["value"], r["approval"]): r for r in R.states}


def pack(R, s, tall, holds):
    """Member-major planes: {entity: {"yes": int, "known": int, "held": int, "approved": int, "v": version}}."""
    st, sb = R.sets[s], state_bits(R)
    pre = st["attr_prefix"]
    out = {}

    def slot(e):
        return out.setdefault(e, dict({p["plane"]: 0 for p in R.planes}, v=st["version"]))

    kinds = {f["flag"]: f["kind"] for f in R.flags_of(s)}
    for t in tall:
        flag = t["attr"][len(pre):]
        b, row = R.bit(s, flag), slot(t["entity"])
        if kinds[flag] == "code":  # a coded field: index from values.csv in the yes plane, one known/approved bit
            row["yes"] |= R.code(s, flag, t["value"]) << b
            row["known"] |= 1 << b
            if t["approval"] == "approved":
                row["approved"] |= 1 << b
            continue
        bits = sb[(t["value"], t["approval"])]
        for p in R.planes:
            if bits[p["plane"]] == "1":
                row[p["plane"]] |= 1 << b
    for h in holds:
        b, bits = R.bit(s, h["attr"][len(pre):]), sb[("held", "")]
        row = slot(h["entity"])
        for p in R.planes:
            if bits[p["plane"]] == "1":
                row[p["plane"]] |= 1 << b
    return out


def unpack(R, s, packed, version=None):
    """Planes back to tall answers: {(entity, attr): (value, approval)} with value 'held' for held flags.
    Refuses rows packed under another set version (G8)."""
    st = R.sets[s]
    want = version or st["version"]
    back = {(int(r["yes"]), int(r["known"]), int(r["held"]), int(r["approved"])): (r["value"], r["approval"])
            for r in R.states}
    out = {}
    for e, row in packed.items():
        if str(row["v"]) != str(want):
            raise ValueError("G8: %s packed with %s version %s, reader has %s" % (e, s, row["v"], want))
        for f in R.flags_of(s):
            b = int(f["bit"])
            if f["kind"] == "code":
                k, h, a = (row["known"] >> b) & 1, (row["held"] >> b) & 1, (row["approved"] >> b) & 1
                if k:
                    v = R.value_of(s, f["flag"], (row["yes"] >> b) & ((1 << int(f["width"])) - 1))
                    if v is None:
                        raise ValueError("no values.csv row for %s at %s" % (f["flag"], e))
                    out[(e, st["attr_prefix"] + f["flag"])] = (v, "approved" if a else "proposed")
                elif h:
                    out[(e, st["attr_prefix"] + f["flag"])] = ("held", "")
                continue
            key = tuple((row[p] >> b) & 1 for p in ("yes", "known", "held", "approved"))
            val = back.get(key)
            if val is None:
                raise ValueError("no states.csv row for planes %s at %s bit %d" % (key, e, b))
            if val[0]:
                out[(e, st["attr_prefix"] + f["flag"])] = val
    return out


def tall_answers(tall, holds):
    out = {(t["entity"], t["attr"]): (t["value"], t["approval"]) for t in tall}
    for h in holds:
        out[(h["entity"], h["attr"])] = ("held", "")
    return out


def transpose(R, s, packed, plane):
    """Flag-major: {flag: int whose bit i is entity i's bit}, with the entity order. Same bits, other axis."""
    ents = sorted(packed)
    out = {}
    try:  # same answer, vectorised: one numpy pass per flag instead of a Python loop per entity
        import numpy as np
        lane = np.fromiter((packed[e][plane] for e in ents), dtype=np.uint64, count=len(ents))
        for name, b in lanes_of(R, s, plane):
            col = ((lane >> np.uint64(b)) & np.uint64(1)).astype(np.uint8)
            out[name] = int.from_bytes(np.packbits(col, bitorder="little").tobytes(), "little")
        return out, ents
    except ImportError:
        pass
    for name, b in lanes_of(R, s, plane):
        v = 0
        for i, e in enumerate(ents):
            v |= ((packed[e][plane] >> b) & 1) << i
        out[name] = v
    return out, ents


def lanes_of(R, s, plane):
    """(name, bit) per one-bit lane: a flag is FLAG; a coded field's yes bits are FLAG#0..FLAG#w-1."""
    for f in R.flags_of(s):
        b = int(f["bit"])
        if f["kind"] == "code" and plane == "yes":
            for i in range(int(f["width"])):
                yield "%s#%d" % (f["flag"], i), b + i
        else:
            yield f["flag"], b


# ------------------------------------------------------------------ ops: Kleene logic over planes, from rows
TOK = re.compile(r"\s*([A-Za-z_][A-Za-z_0-9]*|[&|~()])")


def formula(text, env):
    """Evaluates an ops.csv bit formula (& | ~ and names) over ints; ~ is masked by env['all']."""
    toks = TOK.findall(text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def atom():
        t = take()
        if t == "~":
            return ~atom() & env["all"]
        if t == "(":
            v = expr()
            take()
            return v
        return env[t]

    def term():
        v = atom()
        while peek() == "&":
            take()
            v &= atom()
        return v

    def expr():
        v = term()
        while peek() == "|":
            take()
            v |= term()
        return v

    return expr()


def parse(expr):
    """'both(has(CHF), not(has(DM)))' -> ('both', [('has', ['CHF']), ('not', [('has', ['DM'])])])."""
    expr = expr.strip()
    m = re.match(r"^([a-z ]+)\((.*)\)$", expr)
    if not m:
        return expr
    op, inner, args, depth, cur = m.group(1), m.group(2), [], 0, ""
    for ch in inner:
        if ch == "," and depth == 0:
            args.append(cur)
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    args.append(cur)
    return (op, [parse(a) for a in args])


def evaluate(R, s, tree, planes, width):
    """planes: {'yes': {flag: int}, 'known': ..., 'held': ...} flag-major. Returns (yes, known, held) ints."""
    op, args = tree
    allm = (1 << width) - 1
    if op == "has":
        f = args[0]
        return planes["yes"][f], planes["known"][f], planes["held"][f]
    if op == "is":
        f, value = args
        fs, row = R.find(f)
        code, eq = R.code(fs, f, value), planes["known"][f]
        for i in range(int(row["width"])):
            lane = planes["yes"]["%s#%d" % (f, i)]
            eq &= lane if (code >> i) & 1 else ~lane & allm
        return eq, planes["known"][f], planes["held"][f]
    env = {"all": allm}
    for i, a in enumerate(args, 1):
        env["y%d" % i], env["k%d" % i], env["h%d" % i] = evaluate(R, s, a, planes, width)
    row = R.ops[op]
    env["known"] = formula(row["known"], env)
    return formula(row["yes"], env), env["known"], formula(row["held"], env)


def reference(tree, ans):
    """Row-by-row three-valued answer from tall answers {flag: 'yes'|'no'|'held'|None} (None = not recorded)."""
    op, args = tree
    if op == "has":
        return ans.get(args[0])
    if op == "is":
        got = ans.get(args[0])
        return got if got in ("held", None) else ("yes" if got == args[1] else "no")
    v = [reference(a, ans) for a in args]
    unk = lambda x: x in ("held", None)
    held_any = any(x == "held" for x in v)
    if op == "not":
        return {"yes": "no", "no": "yes"}.get(v[0], v[0])
    if op == "both":
        if "no" in v:
            return "no"
        if all(x == "yes" for x in v):
            return "yes"
    if op == "any of":
        if "yes" in v:
            return "yes"
        if all(x == "no" for x in v):
            return "no"
    return "held" if held_any else None


# ------------------------------------------------------------------ BI: human-readable field -> bit test
ALL = object()  # 'all' in a lowering formula: every row; a BI field holds one row's bit, so it drops out of an AND


def compile_bi(R, s, tree, target, col=None, table="members"):
    """(yes, known, held) expressions in the target's language, from bi.csv templates and ops.csv formulas."""
    t, col = R.bi[target], col or s

    def bit(plane, b, c=None):
        return t["bit"].format(col=c or col, plane=plane, bit=b, mask=1 << b, table=table)

    def fx(text, env):
        toks, pos = TOK.findall(text), [0]

        def peek():
            return toks[pos[0]] if pos[0] < len(toks) else None

        def take():
            pos[0] += 1
            return toks[pos[0] - 1]

        def atom():
            k = take()
            if k == "~":
                return t["not_op"].format(a=atom())
            if k == "(":
                v = expr()
                take()
                return v
            return env[k]

        def term():
            # one AND chain; BI values are single 0/1 bits, so 'all' is 1 and drops out, and yN already sits
            # inside kN (planes.csv: yes is inside known), so 'yN & kN' is written as yN alone
            parts, names = [], []
            while True:
                names.append(peek() if peek() not in ("~", "(") else None)
                parts.append(atom())
                if peek() != "&":
                    break
                take()
            keep = []
            for name, v in zip(names, parts):
                if v is ALL or (name and name[0] == "k" and "y" + name[1:] in names):
                    continue
                keep.append(v)
            v = keep[0] if keep else "1"
            for b in keep[1:]:
                v = t["and_op"].format(a=v, b=b)
            return v

        def expr():
            v = term()
            while peek() == "|":
                take()
                v = t["or_op"].format(a=v, b=term())
            return v

        return expr()

    def go(node):
        op, args = node
        if op == "has":
            fs, row = R.find(args[0])
            b, c = int(row["bit"]), fs if col == s else col
            return bit("yes", b, c), bit("known", b, c), bit("held", b, c)
        if op == "is":
            fs, row = R.find(args[0])
            b, w, c = int(row["bit"]), int(row["width"]), fs if col == s else col
            eq = t["is_code"].format(col=c, bit=b, wmask=(1 << w) - 1, code=R.code(fs, args[0], args[1]),
                                     unit=1 << b, span=1 << w, table=table)
            return t["and_op"].format(a=eq, b=bit("known", b, c)), bit("known", b, c), bit("held", b, c)
        env = {"all": ALL}
        for i, a in enumerate(args, 1):
            env["y%d" % i], env["k%d" % i], env["h%d" % i] = go(a)
        row = R.ops[op]
        env["known"] = fx(row["known"], env)
        return fx(row["yes"], env), env["known"], fx(row["held"], env)

    return go(tree)


def show(R, target, y, k, h):
    return R.bi[target]["show"].format(y=y, k=k, h=h)


def show_code(R, s, flag, target, table="members"):
    """A coded field decoded to its value labels (values.csv), or held / not recorded."""
    t, f = R.bi[target], R.find(flag)[1]
    b, w = int(f["bit"]), int(f["width"])
    x = t["code"].format(col=s, bit=b, wmask=(1 << w) - 1, unit=1 << b, span=1 << w, table=table)
    whens = (", " if target == "powerbi" else " ").join(
        t["when"].format(code=v["code"], label=v["label"].replace("'", "''") if target != "powerbi" else v["label"])
        for v in R.values if v["set"] == s and v["flag"] == flag)
    k = t["bit"].format(col=s, plane="known", bit=b, mask=1 << b, table=table)
    h = t["bit"].format(col=s, plane="held", bit=b, mask=1 << b, table=table)
    return t["show_code"].format(k=k, h=h, decoded=t["case"].format(x=x, whens=whens))


# ------------------------------------------------------------------ explain
def explain(R, s, entity, flag, packed, tall, holds):
    """Plain sentences for one bit of one entity: decoding row, planes, the tall answer and its evidence or hold."""
    st, f = R.sets[s], None
    for x in R.flags_of(s):
        if x["flag"] == flag:
            f = x
    b, w = int(f["bit"]), int(f["width"])
    row = packed.get(entity, {p["plane"]: 0 for p in R.planes})
    bits = {p["plane"]: (row[p["plane"]] >> b) & 1 for p in R.planes}
    attr = st["attr_prefix"] + flag
    if f["kind"] == "code":
        code = (row["yes"] >> b) & ((1 << w) - 1)
        reads = ("code %d = %s" % (code, R.value_of(s, flag, code)) if bits["known"]
                 else "held: see the hold's reason" if bits["held"] else "not recorded")
        bits["yes"] = code
        state = {"reads": reads}
    else:
        state = [r for r in R.states if all(int(r[p]) == bits[p] for p in bits)][0]
    lines = ["%s, %s bits %d-%d = %s (%s)." % (entity, s, b, b + w - 1, flag, f["label"]) if w > 1 else
             "%s, %s bit %d = %s (%s)." % (entity, s, b, flag, f["label"]),
             "Meaning: %s Source: %s." % (f["meaning"], f["source"]),
             "Planes: " + ", ".join("%s %d" % (p, v) for p, v in bits.items()) + " -> " + state["reads"] + "."]
    for t in tall:
        if t["entity"] == entity and t["attr"] == attr:
            lines.append("Tall row: (%s, %s) = %s, %s, from %s." % (entity, attr, t["value"], t["approval"], t["came_from"]))
    for h in holds:
        if h["entity"] == entity and h["attr"] == attr:
            lines.append("Hold %s: %s." % (h["code"], h["reason"]))
    if state["reads"] == "not recorded" and s == "chronic":
        lines.append("No tall row: no code for it, and fewer than %s enrolled months, so a no isn't known yet."
                     % R.derive["known_no_after_months"])
    elif state["reads"] == "not recorded":
        lines.append("No tall row for %s." % attr)
    return lines


# ------------------------------------------------------------------ the gate
def gate(R, s, packed, tall, holds):
    """Runs G1-G9 (rows/checks.csv). Returns [(id, ok, detail)]."""
    st, out = R.sets[s], []
    fl_all = R.flags_of(s)
    fl = [f for f in fl_all if int(f["bit"]) >= 0 and int(f["width"]) >= 1]  # entity checks read valid spans only
    width = int(st["lane_bits"])
    yes_def, meta_def, spans = 0, 0, []
    for f in fl:
        b, w = int(f["bit"]), int(f.get("width") or 1)
        if b < 0 or w < 1:
            continue  # an invalid span gets a G2 verdict instead of an exception
        yes_def |= ((1 << w) - 1) << b
        meta_def |= 1 << b
        spans.append((b, w, f))
    for c in R.checks:
        cid, bad = c["id"], []
        if cid == "G1":
            bad = [f["flag"] for f in fl if not (f["label"] and f["meaning"] and f["source"])]
            # values rows checked on their own, before any entity (Codex BEAST S7, Antigravity G11)
            fields = {f["flag"]: f for f in fl}
            per = {}
            for v in R.values:
                if v["set"] != s:
                    continue
                f = fields.get(v["flag"])
                if f is None or f["kind"] != "code":
                    bad.append("values row for %s, which is not a coded field of %s" % (v["flag"], s))
                    continue
                per.setdefault(v["flag"], []).append(v)
            for flag, vs in per.items():
                codes, vals = [int(v["code"]) for v in vs], [v["value"] for v in vs]
                if sorted(codes) != list(range(len(codes))):
                    bad.append("%s codes are not 0..%d without gaps" % (flag, len(codes) - 1))
                if len(set(vals)) != len(vals):
                    bad.append("%s has a value under two codes" % flag)
                if max(codes) >= 1 << int(fields[flag]["width"]):
                    bad.append("%s code past its width" % flag)
            for e, row in packed.items():
                if row["yes"] & ~yes_def or any(row[p] & ~meta_def for p in ("known", "held", "approved")):
                    bad.append("%s has undefined bits" % e)
                for b, w, f in spans:
                    if f["kind"] == "code" and (row["known"] >> b) & 1:
                        if R.value_of(s, f["flag"], (row["yes"] >> b) & ((1 << w) - 1)) is None:
                            bad.append("%s %s code has no values.csv row" % (e, f["flag"]))
        elif cid == "G2":
            for f in fl_all:
                if int(f["bit"]) < 0 or int(f["width"]) < 1 or f["kind"] not in ("flag", "code") \
                        or (f["kind"] == "flag" and f["width"] != "1"):
                    bad.append("%s: bit %s width %s kind %s is not a valid span" % (f["flag"], f["bit"], f["width"], f["kind"]))
            used = 0
            for b, w, f in spans:
                m = ((1 << w) - 1) << b
                if used & m:
                    bad.append("bits of %s overlap another flag" % f["flag"])
                used |= m
                if b + w > width:
                    bad.append("%s ends past lane_bits %d" % (f["flag"], width))
            names = [f["flag"] for f in R.flags]
            if len(set(names)) != len(names):
                bad.append("flag named twice")
        elif cid == "G3":
            now = {(f["set"], f["bit"], f["width"], f["kind"], f["flag"]) for f in R.flags}
            bad = ["%s/%s/%s" % (r["set"], r["bit"], r["flag"]) for r in R.seal
                   if r["set"] == s and (r["set"], r["bit"], r["width"], r["kind"], r["flag"]) not in now]
            vnow = {(v["set"], v["flag"], v["code"], v["value"]) for v in R.values}
            bad += ["%s %s code %s no longer means %s" % (r["set"], r["flag"], r["code"], r["value"]) for r in R.vseal
                    if r["set"] == s and (r["set"], r["flag"], r["code"], r["value"]) not in vnow]
        elif cid == "G4":
            for e, r in packed.items():
                for b, w, f in spans:
                    field = (r["yes"] >> b) & ((1 << w) - 1)
                    if field and not (r["known"] >> b) & 1:
                        bad.append("%s %s" % (e, f["flag"]))
        elif cid == "G5":
            bad = [e for e, r in packed.items() if r["approved"] & ~r["known"]]
        elif cid == "G6":
            bad = [e for e, r in packed.items() if r["held"] & r["known"]]
            reasons = {(h["entity"], h["attr"]) for h in holds if h.get("reason")}
            for e, r in packed.items():
                for f in fl:
                    if (r["held"] >> int(f["bit"])) & 1 and (e, st["attr_prefix"] + f["flag"]) not in reasons:
                        bad.append("%s %s held with no reason" % (e, f["flag"]))
        elif cid == "G7":
            try:
                got = unpack(R, s, packed)
            except (ValueError, KeyError) as x:
                got, bad = {}, [str(x)]
            want = tall_answers(tall, holds)
            if got != want:
                diff = set(got.items()) ^ set(want.items())
                bad.append("%d answers differ, e.g. %s" % (len(diff), sorted(diff)[:2]))
        elif cid == "G8":
            bad = [e for e, r in packed.items() if str(r.get("v")) != str(st["version"])]
        elif cid == "G9":
            lim = min(int(R.bi[t]["max_bits"]) for t in st["targets"].split("|"))
            if width > lim:
                bad.append("lane_bits %d > %d" % (width, lim))
        out.append((cid, not bad, "; ".join(map(str, bad[:3]))))
    return out


def write_seal(R, path=None):
    path = path or os.path.join(R.dir, "seal.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "bit", "width", "kind", "flag"])
        for r in R.flags:
            w.writerow([r["set"], r["bit"], r["width"], r["kind"], r["flag"]])
    with open(os.path.join(os.path.dirname(path), "seal-values.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "flag", "code", "value"])
        for r in R.values:
            w.writerow([r["set"], r["flag"], r["code"], r["value"]])


# ------------------------------------------------------------------ views: the semantic layer's fields per target
def fields(R, s):
    """One field per flag and per question: the label people see, and the bit test each tool runs."""
    out = []
    targets = R.sets[s]["targets"].split("|")
    for f in R.flags_of(s, live_only=True):
        row = dict(set=s, field=f["label"], from_rows="%s bit %s width %s" % (f["kind"], f["bit"], f["width"]),
                   expr="has(%s)" % f["flag"] if f["kind"] == "flag" else "value of(%s)" % f["flag"])
        for target in targets:
            row[target] = (show(R, target, *compile_bi(R, s, parse(row["expr"]), target)) if f["kind"] == "flag"
                           else show_code(R, s, f["flag"], target))
        out.append(row)
    for q in R.questions:  # a question lives with the set of its first leaf
        tree = parse(q["expr"])
        if first_set(R, tree) != s:
            continue
        row = dict(set=s, field=q["label"], from_rows=q["id"], expr=q["expr"])
        for target in targets:
            row[target] = show(R, target, *compile_bi(R, s, tree, target))
        out.append(row)
    return out


def sets_in(R, tree):
    op, args = tree
    if op in ("has", "is"):
        return {R.find(args[0])[0]}
    return set().union(*(sets_in(R, a) for a in args))


def first_set(R, tree):
    op, args = tree
    return R.find(args[0])[0] if op in ("has", "is") else first_set(R, args[0])


def build(R=None, views=None):
    R = R or Rows()
    views = views or os.path.join(HERE, "views")
    os.makedirs(views, exist_ok=True)
    for s in R.sets:
        rows = fields(R, s)
        with open(os.path.join(views, "fields-%s.csv" % s), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        with open(os.path.join(views, "decode-%s.csv" % s), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["set", "bit", "mask", "flag", "label", "retired"])
            for x in R.flags_of(s):
                w.writerow([s, x["bit"], 1 << int(x["bit"]), x["flag"], x["label"], x["retired"]])
        with open(os.path.join(views, "powerbi-%s.dax" % s), "w", encoding="utf-8") as f:
            f.write("// Generated from modules/bitflags/rows. Calculated columns on 'members'; change the rows, not this file.\n")
            for r in rows:
                f.write("%s = %s\n\n" % (r["field"], r["powerbi"]))
        with open(os.path.join(views, "tableau-%s.csv" % s), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["calculated field", "formula"])
            for r in rows:
                w.writerow([r["field"], r["tableau"]])


def main(argv=None):
    import argparse
    import synth
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="write views/ from rows/")
    g = sub.add_parser("gate", help="run G1-G9 on synthetic Gearwell robots")
    g.add_argument("--n", type=int, default=3000)
    g.add_argument("--version", default=None)
    x = sub.add_parser("explain", help="explain one bit of one robot")
    x.add_argument("entity")
    x.add_argument("flag")
    x.add_argument("--n", type=int, default=3000)
    a = ap.parse_args(argv)
    R, s = Rows(), "chronic"
    if a.cmd == "build":
        build(R)
        return 0
    members, claims = synth.build(a.n)
    tall, holds = derive(R, s, members, claims, synth.AS_OF, getattr(a, "version", None) or R.sets[s]["version"])
    packed = pack(R, s, tall, holds)
    if a.cmd == "gate":
        res = gate(R, s, packed, tall, holds)
        for cid, ok, detail in res:
            print(cid, "ok" if ok else "FAIL", detail)
        return 0 if all(ok for _, ok, _ in res) else 1
    print("\n".join(explain(R, s, a.entity, a.flag, packed, tall, holds)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
