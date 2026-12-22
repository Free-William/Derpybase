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


# ------------------------------------------------------------------ word striping (exact beyond 62 bits)
def word_bits(R, s):
    """Per-column bit width for set s: explicit word_bits when striped, else lane_bits (single word)."""
    st = R.sets[s]
    raw = (st.get("word_bits") or "").strip()
    return int(raw) if raw else int(st["lane_bits"])


def word_count(R, s):
    """Number of storage words per plane for set s (1 for single-word sets, ceil(lane_bits / word_bits) otherwise)."""
    st = R.sets[s]
    raw = (st.get("word_bits") or "").strip()
    if not raw:
        return 1
    wb = int(raw)
    if wb < 1:
        return 1
    return max(1, (int(st["lane_bits"]) + wb - 1) // wb)


def plane_suffix(R, s, plane, word=0):
    """Column suffix for one plane word: '<plane>' for single-word sets, '<plane>_w<word>' when multi-word."""
    return plane if word_count(R, s) == 1 else "%s_w%d" % (plane, word)


def plane_columns(R, s, col=None):
    """[(plane, word_idx, column_name)] for every storage word of every plane in set s."""
    c, nw = col or s, word_count(R, s)
    return [(p["plane"], w, "%s_%s" % (c, plane_suffix(R, s, p["plane"], w)))
            for p in R.planes for w in range(nw)]


def code_chunks(R, s, b, w):
    """Splits logical span [b, b+w) across word_bits boundaries into [(word_idx, local_bit, chunk_width, shift)]."""
    wb = word_bits(R, s)
    if word_count(R, s) == 1:
        return [(0, b, w, 0)]
    chunks, pos, rem, shift = [], b, w, 0
    while rem > 0:
        wi, lb = divmod(pos, wb)
        take = min(rem, wb - lb)
        chunks.append((wi, lb, take, shift))
        pos += take
        rem -= take
        shift += take
    return chunks


def _provenance_version(raw, label):
    if raw is None or isinstance(raw, bool):
        raise ValueError("G8: %s missing provenance version" % label)
    ver = str(raw).strip()
    if not ver:
        raise ValueError("G8: %s missing provenance version" % label)
    return ver


def split_packed(R, s, row, col=None):
    """Splits one packed arbitrary-width member row into BI-safe word columns plus '<col>_v' version provenance."""
    wb, nw = word_bits(R, s), word_count(R, s)
    if wb < 1:
        raise ValueError("invalid word_bits %d for set %s" % (wb, s))
    mask, cap, c = (1 << wb) - 1, 1 << (nw * wb), col or s
    out = {"%s_v" % c: _provenance_version(row.get("v"), c)}
    for p in R.planes:
        pname = p["plane"]
        v = row[pname]
        if isinstance(v, bool) or not isinstance(v, int) or v < 0 or v >= cap:
            raise ValueError("%s_%s value %r outside 0..%d" % (c, pname, v, cap - 1))
        for w in range(nw):
            out["%s_%s" % (c, plane_suffix(R, s, pname, w))] = (v >> (w * wb)) & mask
    return out


def join_packed(R, s, col_row, col=None, version=None):
    """Reassembles BI-safe word columns back into one packed member row, preserving or requiring provenance version."""
    wb, nw = word_bits(R, s), word_count(R, s)
    if wb < 1:
        raise ValueError("invalid word_bits %d for set %s" % (wb, s))
    limit, c = 1 << wb, col or s
    vcol = "%s_v" % c
    row_v = _provenance_version(col_row[vcol], vcol) if vcol in col_row else None
    arg_v = _provenance_version(version, c) if version is not None else None
    if row_v is None and arg_v is None:
        raise ValueError("G8: %s missing provenance version (%s or explicit version required)" % (c, vcol))
    if row_v is not None and arg_v is not None and row_v != arg_v:
        raise ValueError("G8: %s conflicting provenance versions (%s vs %s)" % (c, row_v, arg_v))
    out = {"v": row_v if row_v is not None else arg_v}
    for p in R.planes:
        pname = p["plane"]
        acc = 0
        for w in range(nw):
            cname = "%s_%s" % (c, plane_suffix(R, s, pname, w))
            wv = col_row[cname]
            if isinstance(wv, bool) or not isinstance(wv, int) or wv < 0 or wv >= limit:
                raise ValueError("%s word %r outside 0..%d" % (cname, wv, limit - 1))
            acc |= wv << (w * wb)
        out[pname] = acc
    return out


# ------------------------------------------------------------------ pack / unpack (the transposition)
def state_bits(R):
    return {(r["value"], r["approval"]): r for r in R.states}


def pack(R, s, tall, holds):
    """Member-major planes: {entity: {"yes": int, "known": int, "held": int, "approved": int, "v": version}}."""
    st = R.sets[s]
    pre, plen, ver = st["attr_prefix"], len(st["attr_prefix"]), st["version"]
    fl = R.flags_of(s)
    bit_of = {f["flag"]: int(f["bit"]) for f in fl}
    kinds = {f["flag"]: f["kind"] for f in fl}
    code_of = {(v["flag"], v["value"]): int(v["code"]) for v in R.values if v["set"] == s}
    plane_names = tuple(p["plane"] for p in R.planes)
    sb_planes = {(r["value"], r["approval"]): tuple(p for p in plane_names if r[p] == "1") for r in R.states}
    held_planes = sb_planes[("held", "")]
    zero_template = {p: 0 for p in plane_names}
    zero_template["v"] = ver
    out = {}

    for t in tall:
        flag = t["attr"][plen:]
        b = bit_of[flag]
        e = t["entity"]
        row = out.get(e)
        if row is None:
            row = zero_template.copy()
            out[e] = row
        if kinds[flag] == "code":  # a coded field: index from values.csv in the yes plane, one known/approved bit
            row["yes"] |= code_of[(flag, t["value"])] << b
            m = 1 << b
            row["known"] |= m
            if t["approval"] == "approved":
                row["approved"] |= m
            continue
        m = 1 << b
        for p in sb_planes[(t["value"], t["approval"])]:
            row[p] |= m
    for h in holds:
        flag = h["attr"][plen:]
        m = 1 << bit_of[flag]
        e = h["entity"]
        row = out.get(e)
        if row is None:
            row = zero_template.copy()
            out[e] = row
        for p in held_planes:
            row[p] |= m
    return out


def unpack(R, s, packed, version=None):
    """Planes back to tall answers: {(entity, attr): (value, approval)} with value 'held' for held flags.
    Refuses rows packed under another set version (G8). Driven by rows/states.csv with adaptive pattern memoization
    and plane-decomposed active-bit decoding."""
    st = R.sets[s]
    want = str(version or st["version"])
    pre = st["attr_prefix"]
    lut = [None] * 16
    for r in R.states:
        idx = (int(r["yes"]) << 3) | (int(r["known"]) << 2) | (int(r["held"]) << 1) | int(r["approved"])
        lut[idx] = (r["value"], r["approval"])
    emit_states = [(idx, lut[idx]) for idx in range(16) if lut[idx] is not None and lut[idx][0]]
    skip_states = [idx for idx in range(16) if lut[idx] is not None and not lut[idx][0]]
    std_valid = ({idx for idx in range(16) if lut[idx] is not None} == {0, 2, 4, 5, 12, 13}
                 and not lut[0][0] and all(lut[i][0] for i in (2, 4, 5, 12, 13)))
    codes, lsb_attr, fmask = [], {}, 0
    for f in R.flags_of(s):
        b = int(f["bit"])
        attr = pre + f["flag"]
        if f["kind"] == "code":
            cmap = {int(v["code"]): v["value"] for v in R.values if v["set"] == s and v["flag"] == f["flag"]}
            codes.append((b, (1 << int(f["width"])) - 1, attr, f["flag"], cmap))
        else:
            m = 1 << b
            lsb_attr[m] = attr
            fmask |= m
    out = {}
    cache, use_cache, hits, misses = {}, True, 0, 0
    for e, row in packed.items():
        if str(row["v"]) != want:
            raise ValueError("G8: %s packed with %s version %s, reader has %s" % (e, s, row["v"], want))
        y, k, h, a = row["yes"], row["known"], row["held"], row["approved"]
        if use_cache:
            sig = (y, k, h, a)
            dec = cache.get(sig)
            if dec is not None:
                hits += 1
                for attr, val in dec:
                    out[(e, attr)] = val
                continue
        dec = [] if use_cache else None
        if codes:
            for b, wmask, attr, fname, cmap in codes:
                if (k >> b) & 1:
                    v = cmap.get((y >> b) & wmask)
                    if v is None:
                        raise ValueError("no values.csv row for %s at %s" % (fname, e))
                    val = (v, "approved" if (a >> b) & 1 else "proposed")
                    if use_cache:
                        dec.append((attr, val))
                    else:
                        out[(e, attr)] = val
                elif (h >> b) & 1:
                    if use_cache:
                        dec.append((attr, ("held", "")))
                    else:
                        out[(e, attr)] = ("held", "")
        if fmask:
            fy, fk, fh, fa = y & fmask, k & fmask, h & fmask, a & fmask
            if std_valid:
                bad = (fy & ~fk) | (fa & ~fk) | (fh & fk)
                if bad:
                    b = (bad & -bad).bit_length() - 1
                    key = ((y >> b) & 1, (k >> b) & 1, (h >> b) & 1, (a >> b) & 1)
                    raise ValueError("no states.csv row for planes %s at %s bit %d" % (key, e, b))
                nk_y = fk & ~fy
                masks = (
                    (fy & fa, lut[13]),
                    (fy & ~fa, lut[12]),
                    (nk_y & fa, lut[5]),
                    (nk_y & ~fa, lut[4]),
                    (fh, lut[2]),
                )
            else:
                nf_y, nf_k, nf_h, nf_a = fmask ^ fy, fmask ^ fk, fmask ^ fh, fmask ^ fa
                valid_u, masks = 0, []
                for idx, val in emit_states:
                    m = ((fy if idx & 8 else nf_y) & (fk if idx & 4 else nf_k)
                         & (fh if idx & 2 else nf_h) & (fa if idx & 1 else nf_a))
                    valid_u |= m
                    if m:
                        masks.append((m, val))
                for idx in skip_states:
                    valid_u |= ((fy if idx & 8 else nf_y) & (fk if idx & 4 else nf_k)
                                & (fh if idx & 2 else nf_h) & (fa if idx & 1 else nf_a))
                bad = fmask ^ valid_u
                if bad:
                    b = (bad & -bad).bit_length() - 1
                    key = ((y >> b) & 1, (k >> b) & 1, (h >> b) & 1, (a >> b) & 1)
                    raise ValueError("no states.csv row for planes %s at %s bit %d" % (key, e, b))
            if use_cache:
                for m, val in masks:
                    while m:
                        lsb = m & -m
                        dec.append((lsb_attr[lsb], val))
                        m ^= lsb
            else:
                for m, val in masks:
                    while m:
                        lsb = m & -m
                        out[(e, lsb_attr[lsb])] = val
                        m ^= lsb
        if use_cache:
            dec = tuple(dec)
            misses += 1
            if len(cache) < 4096:
                cache[sig] = dec
            if misses == 512 and hits < 256:
                use_cache = False
            for attr, val in dec:
                out[(e, attr)] = val
    return out


def tall_answers(tall, holds):
    out = {(t["entity"], t["attr"]): (t["value"], t["approval"]) for t in tall}
    for h in holds:
        out[(h["entity"], h["attr"])] = ("held", "")
    return out


def transpose(R, s, packed, plane):
    """Flag-major: {flag: int whose bit i is entity i's bit}, with the entity order. Same bits, other axis.
    Handles arbitrary bit widths (>64 bits) in both numpy and pure-Python O(N) paths."""
    ents = sorted(packed)
    lanes = list(lanes_of(R, s, plane))
    out = {}
    if not ents:
        return {name: 0 for name, _ in lanes}, ents
    try:  # vectorised per 64-bit word so sets wider than 64 bits never overflow uint64
        import numpy as np
        by_word = {}
        for name, b in lanes:
            by_word.setdefault(b >> 6, []).append((name, b & 63))
        mask64 = (1 << 64) - 1
        for w, group in by_word.items():
            shift = w * 64
            if shift == 0 and int(R.sets[s]["lane_bits"]) <= 64:
                lane = np.fromiter((packed[e][plane] for e in ents), dtype=np.uint64, count=len(ents))
            else:
                lane = np.fromiter(((packed[e][plane] >> shift) & mask64 for e in ents),
                                   dtype=np.uint64, count=len(ents))
            for name, lb in group:
                col = ((lane >> np.uint64(lb)) & np.uint64(1)).astype(np.uint8)
                out[name] = int.from_bytes(np.packbits(col, bitorder="little").tobytes(), "little")
        return out, ents
    except ImportError:
        pass
    vals = [packed[e][plane] for e in ents]
    or_all = 0
    for v in vals:
        or_all |= v
    rvals = list(reversed(vals))
    for name, b in lanes:
        m = 1 << b
        if not (or_all & m):
            out[name] = 0
        else:
            out[name] = int("".join("1" if x & m else "0" for x in rvals), 2)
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


def fold(text, leaf, not_, and_, or_, group=lambda v: v):
    """Walks an ops / lowering bit formula (& | ~ ( ) and names) once; the callers say what each piece becomes.
    and_ gets [(name or None, value)] for one AND chain, or_ gets the values of one OR chain."""
    toks, pos = TOK.findall(text), [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def atom():
        t = toks[pos[0]]
        pos[0] += 1
        if t == "~":
            return not_(atom())
        if t == "(":
            v = chain()
            pos[0] += 1
            return group(v)
        return leaf(t)

    def chain():
        ors = []
        while True:
            ands = []
            while True:
                name = peek() if peek() not in ("~", "(") else None
                ands.append((name, atom()))
                if peek() != "&":
                    break
                pos[0] += 1
            ors.append(and_(ands))
            if peek() != "|":
                return or_(ors)
            pos[0] += 1

    return chain()


def formula(text, env):
    """Evaluates an ops.csv bit formula over ints; ~ is masked by env['all']."""
    def all_of(xs, v=-1):
        for _, x in xs:
            v &= x
        return v

    def any_of(xs, v=0):
        for x in xs:
            v |= x
        return v

    return fold(text, env.__getitem__, lambda x: ~x & env["all"], all_of, any_of)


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
    """(yes, known, held) expressions in the target's language, from bi.csv templates and ops.csv formulas.
    Supports both single-word sets and multi-word striped sets (including coded fields crossing word boundaries)."""
    t, col = R.bi[target], col or s

    def bit(fs, plane, b, c=None):
        wb = word_bits(R, fs)
        wi, lb = (0, b) if word_count(R, fs) == 1 else divmod(b, wb)
        psuf = plane_suffix(R, fs, plane, wi)
        return t["bit"].format(col=c or col, plane=psuf, bit=lb, mask=1 << lb, table=table)

    def fx(text, env):
        def and_(pairs):
            # BI values are single 0/1 bits, so 'all' is 1 and drops out, and yN already sits inside kN
            # (planes.csv: yes is inside known), so 'yN & kN' is written as yN alone
            names = [n for n, _ in pairs]
            keep = [v for n, v in pairs if v is not ALL and not (n and n[0] == "k" and "y" + n[1:] in names)]
            v = keep[0] if keep else "1"
            for b in keep[1:]:
                v = t["and_op"].format(a=v, b=b)
            return v

        def or_(xs):
            v = xs[0]
            for b in xs[1:]:
                v = t["or_op"].format(a=v, b=b)
            return v

        return fold(text, env.__getitem__, lambda x: t["not_op"].format(a=x), and_, or_)

    def go(node):
        op, args = node
        if op == "has":
            fs, row = R.find(args[0])
            b, c = int(row["bit"]), fs if col == s else col
            return bit(fs, "yes", b, c), bit(fs, "known", b, c), bit(fs, "held", b, c)
        if op == "is":
            fs, row = R.find(args[0])
            b, w, c = int(row["bit"]), int(row["width"]), fs if col == s else col
            code = R.code(fs, args[0], args[1])
            parts = []
            for wi, lb, cw, shift in code_chunks(R, fs, b, w):
                psuf = plane_suffix(R, fs, "yes", wi)
                sub = (code >> shift) & ((1 << cw) - 1)
                parts.append(t["is_code"].format(
                    col=c, plane=psuf, bit=lb, wmask=(1 << cw) - 1, code=sub,
                    unit=1 << lb, span=1 << cw, table=table))
            eq = parts[0]
            for part in parts[1:]:
                eq = t["and_op"].format(a=eq, b=part)
            kb = bit(fs, "known", b, c)
            return t["and_op"].format(a=eq, b=kb), kb, bit(fs, "held", b, c)
        env = {"all": ALL}
        for i, a in enumerate(args, 1):
            env["y%d" % i], env["k%d" % i], env["h%d" % i] = go(a)
        row = R.ops[op]
        env["known"] = fx(row["known"], env)
        return fx(row["yes"], env), env["known"], fx(row["held"], env)

    return go(tree)


def show(R, target, y, k, h):
    return R.bi[target]["show"].format(y=y, k=k, h=h)


def show_code(R, s, flag, target, table="members", col=None):
    """A coded field decoded to its value labels (values.csv), or held / not recorded.
    Supports multi-word striped sets, including coded fields crossing word boundaries via bi.csv combine_code."""
    t, f = R.bi[target], R.find(flag)[1]
    c = col or s
    b, w = int(f["bit"]), int(f["width"])
    chunks = code_chunks(R, s, b, w)
    x = None
    for wi, lb, cw, shift in chunks:
        psuf = plane_suffix(R, s, "yes", wi)
        piece = t["code"].format(col=c, plane=psuf, bit=lb, wmask=(1 << cw) - 1,
                                 unit=1 << lb, span=1 << cw, table=table)
        x = piece if x is None else t["combine_code"].format(lo=x, hi=piece, shift=shift, mul=1 << shift)
    whens = (", " if target == "powerbi" else " ").join(
        t["when"].format(code=v["code"], label=v["label"].replace("'", "''") if target != "powerbi" else v["label"])
        for v in R.values if v["set"] == s and v["flag"] == flag)
    wb = word_bits(R, s)
    wi0, lb0 = (0, b) if word_count(R, s) == 1 else divmod(b, wb)
    k = t["bit"].format(col=c, plane=plane_suffix(R, s, "known", wi0), bit=lb0, mask=1 << lb0, table=table)
    h = t["bit"].format(col=c, plane=plane_suffix(R, s, "held", wi0), bit=lb0, mask=1 << lb0, table=table)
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
    wtag = ""
    if word_count(R, s) > 1:
        chunks = code_chunks(R, s, b, w)
        if len(chunks) == 1:
            wi, lb, cw, _ = chunks[0]
            wtag = " [word %d, bits %d-%d]" % (wi, lb, lb + cw - 1) if cw > 1 else " [word %d, bit %d]" % (wi, lb)
        else:
            wtag = " [words %d-%d]" % (chunks[0][0], chunks[-1][0])
    lines = ["%s, %s bits %d-%d%s = %s (%s)." % (entity, s, b, b + w - 1, wtag, flag, f["label"]) if w > 1 else
             "%s, %s bit %d%s = %s (%s)." % (entity, s, b, wtag, flag, f["label"]),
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
    yes_def, meta_def, flag_def, spans = 0, 0, 0, []
    bit_to_flag = {}
    for f in fl:
        b, w = int(f["bit"]), int(f.get("width") or 1)
        if b < 0 or w < 1:
            continue  # an invalid span gets a G2 verdict instead of an exception
        yes_def |= ((1 << w) - 1) << b
        meta_def |= 1 << b
        if f["kind"] == "flag":
            flag_def |= 1 << b
        bit_to_flag[1 << b] = (f["flag"], st["attr_prefix"] + f["flag"])
        spans.append((b, w, f))
    code_spans = [(b, (1 << w) - 1, f) for b, w, f in spans if f["kind"] == "code"]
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
            valid_codes = {}
            for flag, vs in per.items():
                codes, vals = [int(v["code"]) for v in vs], [v["value"] for v in vs]
                valid_codes[flag] = set(codes)
                if sorted(codes) != list(range(len(codes))):
                    bad.append("%s codes are not 0..%d without gaps" % (flag, len(codes) - 1))
                if len(set(vals)) != len(vals):
                    bad.append("%s has a value under two codes" % flag)
                if max(codes) >= 1 << int(fields[flag]["width"]):
                    bad.append("%s code past its width" % flag)
            code_checks = [(b, wmask, f["flag"], valid_codes.get(f["flag"], set())) for b, wmask, f in code_spans]
            not_yes_def, not_meta_def = ~yes_def, ~meta_def
            for e, row in packed.items():
                if (row["yes"] & not_yes_def or row["known"] & not_meta_def
                        or row["held"] & not_meta_def or row["approved"] & not_meta_def):
                    bad.append("%s has undefined bits" % e)
                if code_checks:
                    ky, yy = row["known"], row["yes"]
                    for b, wmask, fname, vset in code_checks:
                        if (ky >> b) & 1 and ((yy >> b) & wmask) not in vset:
                            bad.append("%s %s code has no values.csv row" % (e, fname))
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
                yy, kk = r["yes"], r["known"]
                bad_flags = (yy & flag_def) & ~kk
                while bad_flags:
                    lsb = bad_flags & -bad_flags
                    bad.append("%s %s" % (e, bit_to_flag[lsb][0]))
                    bad_flags ^= lsb
                for b, wmask, f in code_spans:
                    if ((yy >> b) & wmask) and not ((kk >> b) & 1):
                        bad.append("%s %s" % (e, f["flag"]))
        elif cid == "G5":
            bad = [e for e, r in packed.items() if r["approved"] & ~r["known"]]
        elif cid == "G6":
            bad = [e for e, r in packed.items() if r["held"] & r["known"]]
            reasons = {(h["entity"], h["attr"]) for h in holds if h.get("reason")}
            for e, r in packed.items():
                hh = r["held"] & meta_def
                while hh:
                    lsb = hh & -hh
                    fname, attr = bit_to_flag[lsb]
                    if (e, attr) not in reasons:
                        bad.append("%s %s held with no reason" % (e, fname))
                    hh ^= lsb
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
            raw_wb = (st.get("word_bits") or "").strip()
            if raw_wb:
                wb = int(raw_wb)
                if wb < 1 or wb > lim:
                    bad.append("word_bits %d outside 1..%d" % (wb, lim))
            elif width > lim:
                bad.append("lane_bits %d > %d" % (width, lim))
            for _, w, f in spans:
                if f["kind"] == "code" and w > lim:
                    bad.append("%s width %d > %d" % (f["flag"], w, lim))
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
            nw, wb = word_count(R, s), word_bits(R, s)
            if nw > 1:
                w.writerow(["set", "bit", "word", "local_bit", "local_mask", "flag", "label", "retired"])
                for x in R.flags_of(s):
                    wi, lb = divmod(int(x["bit"]), wb)
                    w.writerow([s, x["bit"], wi, lb, 1 << lb, x["flag"], x["label"], x["retired"]])
            else:
                w.writerow(["set", "bit", "mask", "flag", "label", "retired"])
                for x in R.flags_of(s):
                    w.writerow([s, x["bit"], 1 << int(x["bit"]), x["flag"], x["label"], x["retired"]])
        with open(os.path.join(views, "powerbi-%s.dax" % s), "w", newline="\n", encoding="utf-8") as f:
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
