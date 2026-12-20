# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Independent static checks 1-8 of the stage-A validation request, run on inputs r6.

Standard library only (Python 3.13). Reads, never writes, the derpybase repository.
Usage: python3 -I static_checks.py [REPO_ROOT] [--write-report]   (default: the repository this file sits in)
Prints the report. Only --write-report saves it as static_checks_report.md beside this file.

Every bullet is a function returning a Result: the exception rows it found
(file, row key, detail), the exceptions the validation request says to expect
(identified from planted_cases.csv), and notes on interpretation. Every bullet also
has a known-bad control: a small in-memory mutation that the bullet must reject.
"""
from __future__ import annotations

import copy
import csv
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

_ARGS = [a for a in sys.argv[1:] if a != "--write-report"]
REPO = _ARGS[0] if _ARGS else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
STAGE = os.path.join(REPO, "data", "stage-a")
INPUTS = os.path.join(STAGE, "inputs")
QUARTERS = ["2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3"]
D = dt.date
ONE = dt.timedelta(days=1)

OUT: list[str] = []


def out(s: str = "") -> None:
    OUT.append(s)
    print(s)


# ---------------------------------------------------------------- parsing

def parse_iso(s: str):
    try:
        return dt.date.fromisoformat(s.strip())
    except (ValueError, AttributeError):
        return None


def parse_us(s: str, two_digit_ok: bool = False):
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", (s or "").strip())
    if not m:
        return None
    mo, da, yr = int(m[1]), int(m[2]), m[3]
    if len(yr) == 2:
        if not two_digit_ok:
            return None
        yr = "20" + yr  # R-DATEFMT-BB: M/D/YY means 20YY
    try:
        return D(int(yr), mo, da)
    except ValueError:
        return None


def pdate(src: str, s: str):
    """R-DATEFMT-BB (ISO, fallback M/D/YYYY, M/D/YY=20YY); R-DATEFMT-HW (ISO); R-DATEFMT-EC (MM/DD/YYYY)."""
    if s is None or s.strip() == "":
        return None
    if src == "BB":
        return parse_iso(s) or parse_us(s, two_digit_ok=True)
    if src == "HW":
        return parse_iso(s)
    if src == "EC":
        return parse_us(s)
    return parse_iso(s)


def cents(s: str):
    """F-A6: integer cents; East Calder may print $ and thousands separators."""
    if s is None:
        return None
    t = s.strip().replace("$", "").replace(",", "")
    if t == "":
        return None
    try:
        v = Decimal(t)
    except InvalidOperation:
        return None
    if v != v.quantize(Decimal("0.01")):
        return None
    return int(v * 100)


def read_csv(path: str):
    with open(path, newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        rows = []
        for i, r in enumerate(rdr, start=2):  # physical line 1 is the header
            r["_file"] = os.path.basename(path)
            r["_line"] = i
            rows.append(r)
        return rdr.fieldnames, rows


# per-source column names
COLS = {
    "BB": dict(claim="claim_id", ver="version_no", mem="payer_member_id", sfrom="statement_from",
               sto="statement_to", admit="admit_date", disch="discharge_date", proc="processed_date",
               lfrom="service_from", lto="service_to", hpaid="total_paid", hbilled="total_billed"),
    "HW": dict(claim="hw_claim_id", ver="adj_seq", mem="hw_member_id", sfrom="from_dt", sto="thru_dt",
               admit="admit_dt", disch="discharge_dt", proc="proc_dt", lfrom="from_dt", lto="thru_dt",
               hpaid="paid_delta", hbilled="billed_delta"),
    "EC": dict(claim="icn", ver=None, mem="recipient_id", sfrom="svc_from", sto="svc_to", admit="admit",
               disch="discharge", proc="adjudicated", lfrom="svc_from", lto="svc_to", hpaid="paid_amt",
               hbilled="billed"),
}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("hkey()", "code/fork/data/stage-a/checks/static_checks")
def hkey(src, r):
    """Header identity: BB (claim_id, version_no); HW (hw_claim_id, adj_seq); EC (batch_id, source_seq, icn) per F-A3."""
    if src == "BB":
        return (r["claim_id"], r["version_no"])
    if src == "HW":
        return (r["hw_claim_id"], r["adj_seq"])
    return (r["batch_id"], r["source_seq"], r["icn"])


@_dfork.said("lkey()", "code/fork/data/stage-a/checks/static_checks")
def lkey(src, r):
    if src == "BB":
        return (r["claim_id"], r["version_no"])
    if src == "HW":
        return (r["hw_claim_id"], r["adj_seq"])
    return (r["batch_id"], r["source_seq"], r["icn"])


def line_paid(src, r):
    if src == "BB":
        return cents(r.get("paid_amt") if r.get("paid_amt") not in (None, "") else r.get("paid_amount"))
    if src == "HW":
        return cents(r["paid_delta"])
    return cents(r["paid"])


class Data:
    def __init__(self):
        self.tables = {}
        self.fieldnames = {}
        for fn in sorted(os.listdir(INPUTS)):
            if fn.endswith(".csv"):
                self.fieldnames[fn], self.tables[fn] = read_csv(os.path.join(INPUTS, fn))
        _, self.planted = read_csv(os.path.join(STAGE, "planted", "planted_cases.csv"))
        _, self.cast = read_csv(os.path.join(REPO, "cast", "cast-original.csv"))
        self.decisions_path = os.path.join(REPO, "scenario", "freeze-decisions-stage-a.md")
        with open(self.decisions_path, encoding="utf-8") as f:
            self.decisions = f.read()

    def headers(self, src):
        rows = []
        for q in QUARTERS:
            rows += self.tables.get(f"{src.lower()}_claims_header_{q}.csv", [])
        return rows

    def lines(self, src):
        rows = []
        for q in QUARTERS:
            rows += self.tables.get(f"{src.lower()}_claims_lines_{q}.csv", [])
        return rows

    def elig(self, src):
        return self.tables[f"{src.lower()}_eligibility.csv"]

    def lines_by_header(self, src):
        m = defaultdict(list)
        for r in self.lines(src):
            m[lkey(src, r)].append(r)
        return m

    def crosswalk(self):
        """payer_member_id -> member_key, member_key -> [(src, id)]"""
        id2m, m2ids = {}, defaultdict(list)
        for r in self.tables["member_crosswalk.csv"]:
            id2m[r["payer_member_id"]] = r["member_key"]
            m2ids[r["member_key"]].append((r["source"], r["payer_member_id"]))
        return id2m, m2ids

    def spans(self, src):
        """Coverage spans per payer member ID as inclusive (start, end) dates.
        R-ENDDATE-BB inclusive, blank open; R-ENDDATE-HW exclusive, 9999-12-31 open;
        R-ENDDATE-EC inclusive, 12/31/2099 open; R-OPEN-END tokens; EC status S = not covered
        (status_domains: eligibility.status S counts_as 'not covered'). A reversed span confers
        nothing (HOLD-REVERSED-SPAN)."""
        res = defaultdict(list)
        far = D(9999, 12, 31)
        for r in self.elig(src):
            if src == "BB":
                mid, st = r["payer_member_id"], pdate("BB", r["span_start"])
                e = r["span_end"].strip()
                en = far if e in ("", "9999-12-31") else pdate("BB", e)
            elif src == "HW":
                mid, st = r["hw_member_id"], pdate("HW", r["span_start"])
                e = r["span_end_exclusive"].strip()
                en = far if e == "9999-12-31" else (pdate("HW", e) - ONE if pdate("HW", e) else None)
            else:
                mid, st = r["recipient_id"], pdate("EC", r["span_start"])
                e = r["span_end"].strip()
                en = far if e == "12/31/2099" else pdate("EC", e)
                if r["status"].strip() != "A":
                    continue
            if st is None or en is None or en < st:
                continue
            res[mid].append((st, en, r))
        return res


def daterange(a, b):
    while a <= b:
        yield a
        a += ONE


# ---------------------------------------------------------------- results

@dataclass
class Result:
    bullet: str
    title: str
    checked: int = 0
    exceptions: list = field(default_factory=list)   # (file, key, detail)
    expected: dict = field(default_factory=dict)     # key -> how matched (OCC id)
    notes: list = field(default_factory=list)
    undetermined: bool = False
    label: str = ""          # overrides the computed status where a bullet is only partly checkable or observational

    def keys(self):
        return {e[1] for e in self.exceptions}

    def status(self):
        if self.label:
            return self.label
        if self.undetermined:
            return "COULD NOT DETERMINE"
        k = self.keys()
        if not k and not self.expected:
            return "PASS"
        unexpected = k - set(self.expected)
        missing = set(self.expected) - k
        if not unexpected and not missing:
            return "PASS (only the expected planted exceptions)"
        return "FAIL"


def report(res: Result):
    out(f"\n#### {res.bullet}: {res.title}")
    out(f"- Result: **{res.status()}**; rows/items checked: {res.checked}; exceptions: {len(res.exceptions)}")
    for f_, k, d in res.exceptions:
        tag = f" [expected: {res.expected[k]}]" if k in res.expected else " [NOT EXPECTED]"
        out(f"  - EXCEPTION {f_} | {k} | {d}{tag}")
    missing = set(res.expected) - res.keys()
    for k in sorted(missing):
        out(f"  - EXPECTED BUT NOT FOUND: {k} ({res.expected[k]})")
    for n in res.notes:
        out(f"  - note: {n}")


CONTROLS: list = []


def control(res_fn, mutate, label, must_flag=None):
    """Run a bullet on a mutated deep copy. The control passes if the mutated run flags
    `must_flag` (a row key) that the baseline did not, or turns a PASS into a non-PASS."""
    global DATA
    base = res_fn(DATA)
    m = copy.deepcopy(DATA)
    note = mutate(m)
    r = res_fn(m)
    new = r.keys() - base.keys()
    if must_flag is not None:
        ok = must_flag in r.keys() and must_flag not in base.keys()
    else:
        ok = bool(new) or (base.status().startswith("PASS") and not r.status().startswith("PASS"))
    CONTROLS.append((res_fn.__name__, label, note, ok, sorted(new)[:5], r.status()))


def planted_by_id(data):
    return {p["occurrence_id"]: p for p in data.planted}


def occ_find(data, pattern):
    """Return occurrence ids whose 'where' or 'what_breaks' matches pattern (regex)."""
    return [p["occurrence_id"] for p in data.planted
            if re.search(pattern, p["where"] + " " + p["what_breaks"], re.I)]


# ================================================================ CHECK 1

def c1a_bb_versions(data):
    r = Result("1a", "Every Bluebonnet chain has version_no 1..n with no gaps (after F-D5 exact-duplicate removal)")
    chains = defaultdict(list)
    raw = defaultdict(list)
    seen = set()
    dup_rows = []
    for h in data.headers("BB"):
        sig = tuple(h[c] for c in data.fieldnames[h["_file"]])
        raw[h["claim_id"]].append(h)
        if sig in seen:
            dup_rows.append(h)
            continue
        seen.add(sig)
        chains[h["claim_id"]].append(h)
    r.checked = len(chains)
    for cid, hs in sorted(chains.items()):
        try:
            vs = sorted(int(h["version_no"]) for h in hs)
        except ValueError:
            r.exceptions.append((hs[0]["_file"], cid, "non-integer version_no"))
            continue
        if vs != list(range(1, len(vs) + 1)):
            r.exceptions.append((hs[-1]["_file"], cid, f"version_no {vs}"))
    for h in dup_rows:
        r.notes.append(f"exact duplicate header removed before sequencing (F-D5 step 1): {h['_file']} line {h['_line']} "
                       f"{h['claim_id']} v{h['version_no']} source_row_id {h['source_row_id']} "
                       f"(planted {','.join(occ_find(data, h['claim_id']))}); without removal it would be a duplicate version_no")
    multi = sum(1 for v in chains.values() if len(v) > 1)
    r.notes.append(f"{len(chains)} chains, {multi} with more than one version; 0 exceptions are expected (none named in the request)")
    return r


def c1b_hw_rev(data):
    r = Result("1b", "Heronwood REV rows name an adj_seq that exists (same hw_claim_id)")
    hs = data.headers("HW")
    seqs = defaultdict(set)
    for h in hs:
        seqs[h["hw_claim_id"]].add(h["adj_seq"])
    revs = [h for h in hs if h["adj_type"] == "REV"]
    r.checked = len(revs)
    for h in revs:
        if h["prior_adj_seq"] not in seqs[h["hw_claim_id"]]:
            r.exceptions.append((h["_file"], f"{h['hw_claim_id']} adj_seq {h['adj_seq']}",
                                 f"REV names prior_adj_seq {h['prior_adj_seq']}, which does not exist in this hw_claim_id"))
    # expected: the planted orphan (OCC whose where names '-X' and 'orphan')
    for o in occ_find(data, r"orphan reversal"):
        p = planted_by_id(data)[o]
        m = re.search(r"(HW-\d{7}-X)", p["where"])
        if m:
            for h in revs:
                if h["hw_claim_id"] == m[1]:
                    r.expected[f"{h['hw_claim_id']} adj_seq {h['adj_seq']}"] = f"{o} (matched: 'where' names {m[1]}; what_breaks 'An orphan reversal')"
    # the repeated reversal: two REVs naming one target. It names an existing adj_seq, so the
    # existence test cannot flag it; report it separately (F-A4 branch, HOLD-DUP-REVERSAL).
    tgt = Counter((h["hw_claim_id"], h["prior_adj_seq"]) for h in revs)
    for (cid, ps), n in tgt.items():
        if n > 1:
            occ = occ_find(data, re.escape(cid) + r".*two REV")
            r.notes.append(f"repeated reversal detected separately: {cid} has {n} REV rows naming adj_seq {ps} "
                           f"(target exists, so it is not an existence exception); matches planted {occ}")
    # REV of REV and line-by-line negation (F-A2), informational
    byk = {(h["hw_claim_id"], h["adj_seq"]): h for h in hs}
    lines = data.lines_by_header("HW")
    for h in revs:
        t = byk.get((h["hw_claim_id"], h["prior_adj_seq"]))
        if t is None:
            continue
        if t["adj_type"] == "REV":
            r.notes.append(f"REV of REV: {h['hw_claim_id']} adj_seq {h['adj_seq']}")
        a = {l["line_no"]: line_paid("HW", l) for l in lines[(h["hw_claim_id"], h["adj_seq"])]}
        b = {l["line_no"]: line_paid("HW", l) for l in lines[(t["hw_claim_id"], t["adj_seq"])]}
        if set(a) != set(b) or any(a[k] != -b[k] for k in a):
            r.notes.append(f"F-A2 negation mismatch: {h['hw_claim_id']} adj_seq {h['adj_seq']} vs target {t['adj_seq']}")
    r.notes.append("F-A2 line-by-line negation of every REV whose target exists was also checked; mismatches (if any) are listed above")
    return r


def c1c_ec_void(data):
    r = Result("1c", "East Calder VOID rows carry the original's negative amounts (header and every line)")
    hs = data.headers("EC")
    lines = data.lines_by_header("EC")
    origs = defaultdict(list)
    for h in hs:
        if h["icn_type"] == "ORIG":
            origs[h["icn"]].append(h)
    voids = [h for h in hs if h["icn_type"] == "VOID"]
    r.checked = len(voids)
    for v in voids:
        key = f"{v['icn']} VOID (batch {v['batch_id']}, seq {v['source_seq']})"
        os_ = origs.get(v["icn"], [])
        probs = []
        if v["related_icn"] != v["icn"]:
            probs.append(f"related_icn {v['related_icn']} != icn (F-A3)")
        if len(os_) != 1:
            r.exceptions.append((v["_file"], key, f"{len(os_)} ORIG rows with the same icn (F-A3 expects one)"))
            continue
        o = os_[0]
        for c in ("billed", "paid_amt"):
            if cents(v[c]) != -(cents(o[c]) or 0):
                probs.append(f"header {c} {v[c]} vs original {o[c]}")
        if int(v["source_seq"]) <= int(o["source_seq"]):
            probs.append("VOID source_seq not later than ORIG")
        vl = {l["line_no"]: l for l in lines[lkey("EC", v)]}
        ol = {l["line_no"]: l for l in lines[lkey("EC", o)]}
        if set(vl) != set(ol):
            probs.append(f"line_no sets differ {sorted(vl)} vs {sorted(ol)}")
        for ln in set(vl) & set(ol):
            for c in ("billed", "allowed", "paid"):
                if cents(vl[ln][c]) != -(cents(ol[ln][c]) or 0):
                    probs.append(f"line {ln} {c} {vl[ln][c]} vs original {ol[ln][c]}")
        if probs:
            r.exceptions.append((v["_file"], key, "; ".join(probs)))
    r.notes.append(f"{len(voids)} VOID headers found; originals matched on same icn with icn_type ORIG (F-A3); "
                   "compared header billed and paid_amt, and line billed/allowed/paid by line_no. No exceptions are named in the request")
    return r


# ================================================================ CHECK 2

def _claim_dates(src, h, ls):
    c = COLS[src]
    ds = [pdate(src, h[c["sfrom"]]), pdate(src, h[c["sto"]]), pdate(src, h[c["admit"]]), pdate(src, h[c["disch"]])]
    for l in ls:
        ds += [pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])]
    return [d for d in ds if d]


def c2a_order(data):
    r = Result("2a", "Dates physically possible: line/header end not before start; discharge not before admission")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        for h in data.headers(src):
            r.checked += 1
            a, b = pdate(src, h[c["sfrom"]]), pdate(src, h[c["sto"]])
            if a and b and b < a:
                r.exceptions.append((h["_file"], f"{h[c['claim']]} header", f"statement end {b} before start {a}"))
            a, b = pdate(src, h[c["admit"]]), pdate(src, h[c["disch"]])
            if a and b and b < a:
                r.exceptions.append((h["_file"], f"{h[c['claim']]} header", f"discharge {b} before admission {a}"))
        for l in data.lines(src):
            r.checked += 1
            a, b = pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])
            if a is None or b is None:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}", "unparseable service date"))
            elif b < a:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}", f"service_to {b} before service_from {a}"))
    for o in occ_find(data, r"end before start|one day before service_from"):
        m = re.search(r"(BB\d{9}|HW-\d{7}|40\d{11}) line (\d+)", planted_by_id(data)[o]["where"])
        if m:
            r.expected[f"{m[1]} line {m[2]}"] = f"{o} (matched: where '{m[0]}', what_breaks 'Service end before start')"
    return r


def c2b_future(data):
    r = Result("2b", "Dates physically possible: no service date after the claim's processed date")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        hmap = {hkey(src, h): h for h in data.headers(src)}
        for l in data.lines(src):
            r.checked += 1
            h = hmap.get(lkey(src, l))
            if not h:
                continue
            p = pdate(src, h[c["proc"]])
            for col in ("lfrom", "lto"):
                d = pdate(src, l[c[col]])
                if d and p and d > p:
                    r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}", f"{c[col]} {d} after processed {p}"))
                    break
    for o in occ_find(data, r"service date in the future"):
        m = re.search(r"(BB\d{9}|HW-\d{7}|40\d{11}) line (\d+)", planted_by_id(data)[o]["where"])
        if m:
            r.expected[f"{m[1]} line {m[2]}"] = f"{o} (matched: where '{m[0]}', what_breaks 'A service date in the future')"
    r.notes.append("Interpretation: 'future date' = a line service date after its own header's processed date "
                   "(HOLD-FUTURE-DATE in status_domains: 'a service date after the claim's processing date')")
    return r


def c2c_spans(data):
    r = Result("2c", "Dates physically possible: no eligibility span whose start is after its end")
    for src, endc, excl in (("BB", "span_end", False), ("HW", "span_end_exclusive", True), ("EC", "span_end", False)):
        for e in data.elig(src):
            r.checked += 1
            a, b = pdate(src, e["span_start"]), pdate(src, e[endc])
            if a is None:
                r.exceptions.append((e["_file"], e["source_row_id"], f"unparseable span_start {e['span_start']!r}"))
                continue
            if b is None:
                if e[endc].strip() not in ("", "9999-12-31", "12/31/2099"):
                    r.exceptions.append((e["_file"], e["source_row_id"], f"unparseable span end {e[endc]!r}"))
                continue
            if (excl and b <= a) or (not excl and b < a):
                r.exceptions.append((e["_file"], e["source_row_id"], f"span {e['span_start']} .. {e[endc]} reversed"))
    for o in occ_find(data, r"start after its end"):
        p = planted_by_id(data)[o]
        _, m2ids = data.crosswalk()
        ids = {i for s, i in m2ids[p["member_key"]] if s == "EC"}
        for e in data.elig("EC"):
            if e["recipient_id"] in ids and pdate("EC", e["span_end"]) and pdate("EC", e["span_start"]) and \
                    pdate("EC", e["span_end"]) < pdate("EC", e["span_start"]):
                r.expected[e["source_row_id"]] = f"{o} (matched: member {p['member_key']}'s EC span 09/30/2024 to 09/01/2024)"
    return r


def _member_dobs(data):
    """payer member id -> set of dobs; member_key -> set of dobs across sources."""
    id2m, _ = data.crosswalk()
    by_id, by_m = defaultdict(set), defaultdict(set)
    for src, idc in (("BB", "payer_member_id"), ("HW", "hw_member_id"), ("EC", "recipient_id")):
        for e in data.elig(src):
            d = pdate(src, e["dob"])
            if d:
                by_id[e[idc]].add(d)
                if e[idc] in id2m:
                    by_m[id2m[e[idc]]].add(d)
    return by_id, by_m


def c2d_birth(data):
    r = Result("2d", "No claim before the member's birth date")
    by_id, by_m = _member_dobs(data)
    id2m, _ = data.crosswalk()
    nodob = []
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        lm = data.lines_by_header(src)
        for h in data.headers(src):
            r.checked += 1
            mid = h[c["mem"]]
            dobs = by_id.get(mid)
            if not dobs:
                nodob.append(mid)
                continue
            first = min(_claim_dates(src, h, lm[hkey(src, h)]), default=None)
            if first and first < max(dobs):
                r.exceptions.append((h["_file"], f"{h[c['claim']]} ({mid})", f"earliest date {first} before dob {max(dobs)}"))
            mk = id2m.get(mid)
            if first and mk and by_m.get(mk) and first < max(by_m[mk]) and not first < max(dobs):
                r.notes.append(f"{h[c['claim']]}: before {mk}'s latest dob in another source ({max(by_m[mk])}) but not the billing payer's dob")
    if nodob:
        r.notes.append(f"claims whose payer member id has no dob in its eligibility file: {sorted(set(nodob))}")
    r.notes.append("Interpretation: compared every header/line date (statement, admit, discharge, line from/to) with the dob "
                   "on the billing payer's own eligibility row(s) for that payer member id (latest if several)")
    return r


def c2e_death(data):
    r = Result("2e", "No routine claim after a date of death")
    id2m, m2ids = data.crosswalk()
    dod = {}
    for e in data.elig("EC"):
        d = pdate("EC", e["dod"])
        if d:
            mk = id2m.get(e["recipient_id"])
            for _, pid in m2ids.get(mk, [("EC", e["recipient_id"])]):
                dod[pid] = min(d, dod.get(pid, d))
    for src in ("BB", "HW"):
        if "dod" in data.fieldnames[f"{src.lower()}_eligibility.csv"]:
            r.notes.append(f"{src} eligibility has a dod column (unexpected)")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        lm = data.lines_by_header(src)
        for h in data.headers(src):
            mid = h[c["mem"]]
            if mid not in dod:
                continue
            r.checked += 1
            last = max(_claim_dates(src, h, lm[hkey(src, h)]), default=None)
            if last and last > dod[mid]:
                r.exceptions.append((h["_file"], f"{h[c['claim']]} ({mid})", f"latest date {last} after dod {dod[mid]}"))
    r.notes.append(f"dates of death exist only in ec_eligibility.csv: {len(set(dod.values()))} distinct dod(s) "
                   f"covering payer IDs {sorted(dod)}; applied to all of that member's payer IDs via member_crosswalk. "
                   "'Routine' read as every claim (no claim is exempt); a claim ON the date of death is allowed")
    return r


def c2f_nicu(data):
    r = Result("2f", "The NICU stay starts on 31 December 2024 (F-C1)")
    id2m, _ = data.crosswalk()
    nicu_codes = {row["code"] for row in data.tables["codes_charge.csv"] if "neonatal intensive" in row["description"]}
    found = []
    lm = data.lines_by_header("EC")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        lm = data.lines_by_header(src)
        for h in data.headers(src):
            ls = lm[hkey(src, h)]
            if any(l["code"].strip().zfill(5) in nicu_codes and l["code_type"] == "CHG" for l in ls):
                found.append((src, h, ls))
    fair = {c["member_key"] for c in data.cast if c["family_name"] == "Fairweather"}
    others = [(s_, h_) for s_, h_, _ in found if id2m.get(h_[COLS[s_]["mem"]]) not in fair]
    for s_, h_ in others:
        r.notes.append(f"NICU charge code also on {s_} {h_[COLS[s_]['claim']]} (member {id2m.get(h_[COLS[s_]['mem']])}, not a Fairweather; "
                       f"admit {h_[COLS[s_]['admit']]}, discharge {h_[COLS[s_]['disch']]}); outside F-C1, not checked by this bullet")
    found = [f_ for f_ in found if id2m.get(f_[1][COLS[f_[0]]["mem"]]) in fair]
    r.checked = len(found)
    if len(found) != 1:
        r.exceptions.append(("-", "Fairweather NICU claims", f"{len(found)} Fairweather claims carry the NICU charge code {nicu_codes} (expected 1)"))
    r.notes.append("Interpretation: 'the NICU stay' = the claim(s) of a Fairweather member (cast family_name) carrying a charge code whose "
                   "codes_charge description says 'neonatal intensive'; admit, statement_from and first line must be 2024-12-31 (F-C1), "
                   "discharge 2025-01-15, member Twin A")
    for src, h, ls in found:
        c = COLS[src]
        k = h[c["claim"]]
        adm, dis = pdate(src, h[c["admit"]]), pdate(src, h[c["disch"]])
        sf = pdate(src, h[c["sfrom"]])
        l0 = min(pdate(src, l[c["lfrom"]]) for l in ls)
        mk = id2m.get(h[c["mem"]])
        probs = []
        if adm != D(2024, 12, 31) or sf != D(2024, 12, 31) or l0 != D(2024, 12, 31):
            probs.append(f"admit {adm}, statement_from {sf}, first line {l0}")
        if dis != D(2025, 1, 15):
            probs.append(f"discharge {dis} (F-C1 says 2025-01-15)")
        if mk != "P002":
            probs.append(f"billed under member {mk}, F-C1/OCC-013 say Twin A = P002")
        r.notes.append(f"NICU claim {src} {k} member {mk}: admit {adm}, discharge {dis}, first line {l0}")
        if probs:
            r.exceptions.append((h["_file"], k, "; ".join(probs)))
    # Twin B: two-night newborn stay
    nb = {row["code"] for row in data.tables["codes_charge.csv"] if "newborn nursery" in row["description"]}
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        lm = data.lines_by_header(src)
        for h in data.headers(src):
            if id2m.get(h[c["mem"]]) == "P003" and h[c["admit"]]:
                r.notes.append(f"Twin B (P003) stay {h[c['claim']]}: admit {pdate(src, h[c['admit']])} discharge {pdate(src, h[c['disch']])} "
                               f"codes {[l['code'] for l in lm[hkey(src, h)]]} (F-C1: two-night newborn stay)")
    return r


# ================================================================ CHECK 3

def c3a_units(data):
    r = Result("3a", "Every per_day line's units equal the days in its own inclusive range")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        for l in data.lines(src):
            if l["unit_basis"] != "per_day":
                continue
            r.checked += 1
            a, b = pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])
            try:
                u = int(l["units"])
            except ValueError:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}", f"units {l['units']!r} not integer"))
                continue
            days = (b - a).days + 1 if a and b else None
            if days is None or abs(u) != days:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}",
                                     f"{a}..{b} = {days} days, units {u}"))
    _expect_3(data, r, units=True)
    r.notes.append("Interpretation: |units| compared, so a reversal or void line carrying negative units would still match its range (none observed if no note)")
    return r


def _expect_3(data, r, units):
    P = planted_by_id(data)
    for o in ("OCC-028", "OCC-052"):
        m = re.search(r"(BB\d{9})", P[o]["where"])
        r.expected[f"{m[1]} line 1"] = f"{o} (named in the request; where '{P[o]['where'][:60]}...')"


def _discharging(data):
    for src in ("BB", "HW", "EC"):
        lm = data.lines_by_header(src)
        for h in data.headers(src):
            yield src, h, lm[hkey(src, h)]


def c3b_discharge_cover(data):
    r = Result("3b", "Every discharging piece's lines cover [statement_from, discharge) exactly")
    for src, h, ls in _discharging(data):
        if h["frequency_kind"] not in ("ADMIT-DISCHARGE", "INTERIM-LAST"):
            continue
        c = COLS[src]
        r.checked += 1
        k = f"{h[c['claim']]} v{h[c['ver']]}" if c["ver"] else f"{h['icn']} {h['icn_type']} seq {h['source_seq']}"
        sf, st, adm, dis = (pdate(src, h[c[x]]) for x in ("sfrom", "sto", "admit", "disch"))
        probs = []
        if dis is None:
            r.exceptions.append((h["_file"], k, "discharging frequency_kind but no discharge date"))
            continue
        if st != dis:
            probs.append(f"statement_to {st} != discharge {dis} (R-LINE-DATES (2))")
        want = {sf} if adm == dis else set(daterange(sf, dis - ONE))
        got, cnt = set(), Counter()
        for l in ls:
            a, b = pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])
            if a and b and a <= b:
                for d in daterange(a, b):
                    got.add(d)
                    if l["unit_basis"] == "per_day":
                        cnt[d] += 1
        if got != want:
            miss, extra = sorted(want - got), sorted(got - want)
            probs.append(f"lines cover {min(got) if got else None}..{max(got) if got else None}; "
                         f"want {min(want)}..{max(want)}; missing {len(miss)} day(s) {[str(x) for x in miss[:3]]}, extra {[str(x) for x in extra[:3]]}")
        dup = [d for d, n in cnt.items() if n > 1]
        if dup:
            probs.append(f"per_day lines overlap on {len(dup)} day(s)")
        if probs:
            r.exceptions.append((h["_file"], k, "; ".join(probs)))
    P = planted_by_id(data)
    r.expected["BB009100001 v1"] = "OCC-052 (truncated endpoint: line ends 06-13, discharge 06-15)"
    r.notes.append("Interpretation (R-LINE-DATES v2 (2),(3)): discharging = frequency_kind ADMIT-DISCHARGE or INTERIM-LAST; "
                   "union of ALL the version's line ranges must equal [statement_from, discharge-1]; a same-day stay "
                   "(admit = discharge) must equal {admission day}. Also flags statement_to != discharge and overlapping per_day lines. "
                   "OCC-028 is not expected here: its line range 10-07..10-15 is correct and only its units are wrong (bullet 3a)")
    return r


def c3c_interim(data):
    r = Result("3c", "Every still-admitted interim line ends on its statement end")
    for src, h, ls in _discharging(data):
        if h["frequency_kind"] not in ("INTERIM-FIRST", "INTERIM-CONT"):
            continue
        c = COLS[src]
        r.checked += 1
        k = f"{h[c['claim']]} v{h[c['ver']]}" if c["ver"] else f"{h['icn']} {h['icn_type']} seq {h['source_seq']}"
        sf, st = pdate(src, h[c["sfrom"]]), pdate(src, h[c["sto"]])
        ends = [pdate(src, l[c["lto"]]) for l in ls]
        got = set()
        for l in ls:
            a, b = pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])
            if a and b and a <= b:
                got |= set(daterange(a, b))
        probs = []
        if not ls or max(ends) != st:
            probs.append(f"last line ends {max(ends) if ls else None}, statement_to {st}")
        if got != set(daterange(sf, st)):
            probs.append(f"lines do not cover statement {sf}..{st} contiguously")
        if pdate(src, h[c["disch"]]):
            probs.append(f"interim (still admitted) header carries a discharge date {h[c['disch']]}")
        if probs:
            r.exceptions.append((h["_file"], k, "; ".join(probs)))
    r.notes.append("Interpretation: still-admitted = frequency_kind INTERIM-FIRST or INTERIM-CONT; the latest line end must equal "
                   "statement_to (the bullet); also checked (stricter, same rule R-LINE-DATES (1)-(2)) that lines cover "
                   "statement_from..statement_to with no gap and that no discharge date is present")
    return r


def c3d_nursing(data):
    r = Result("3d", "The 80-day and 112-day nursing stays add up: 22+28+30 and 30+31+30+21")
    P = planted_by_id(data)
    hs = data.headers("HW")
    lm = data.lines_by_header("HW")
    # locate by planted list: OCC-018 (80-day, three claims named); OCC-024 (112 nights, P028, four months)
    stays = []
    ids18 = re.findall(r"HW-\d{7}", P["OCC-018"]["where"])
    stays.append(("80-day (OCC-018)", ids18, [22, 28, 30]))
    # OCC-024 names only the member and 'four months'; OCC-023 names its first and last claim.
    first, last = re.findall(r"HW-\d{7}", P["OCC-023"]["where"])
    h0 = next(h for h in hs if h["hw_claim_id"] == first)
    chain = sorted({h["hw_claim_id"] for h in hs if h["hw_member_id"] == h0["hw_member_id"] and h["bill_kind"] == "SNF"
                    and h["admit_dt"] == h0["admit_dt"] and h["billing_npi"] == h0["billing_npi"]},
                   key=lambda cid: next(x["from_dt"] for x in hs if x["hw_claim_id"] == cid))
    stays.append((f"112-day (OCC-024; claims found by OCC-023's {first}..{last}: same member, facility, admit_dt)", chain, [30, 31, 30, 21]))
    for label, ids, want in stays:
        r.checked += 1
        parts, adm, dis = [], None, None
        for cid in sorted(ids, key=lambda cid: next(x["from_dt"] for x in hs if x["hw_claim_id"] == cid)):
            vers = [h for h in hs if h["hw_claim_id"] == cid]
            if len(vers) != 1:
                r.notes.append(f"{cid} has {len(vers)} versions; units summed across deltas")
            u = sum(int(l["units"]) for h in vers for l in lm[hkey("HW", h)] if l["unit_basis"] == "per_day")
            parts.append(u)
            for h in vers:
                adm = adm or pdate("HW", h["admit_dt"])
                dis = dis or pdate("HW", h["discharge_dt"])
        dxs = sorted({(cid, l["line_no"], l["dx1"], l["dx2"], l["line_status"]) for cid in ids for h in hs if h["hw_claim_id"] == cid
                      for l in lm[hkey("HW", h)]})
        if len({(d[2], d[3]) for d in dxs}) > 1:
            r.notes.append(f"OBSERVATION (outside the bullet): diagnosis codes differ between lines of this stay: {dxs}")
        nights = (dis - adm).days if adm and dis else None
        r.notes.append(f"{label}: claims {ids}; per_day units by claim {parts} (sum {sum(parts)}); admit {adm}, discharge {dis}, "
                       f"[admit, discharge) = {nights} nights")
        if parts != want or sum(parts) != nights:
            r.exceptions.append(("hw_claims_*", label.split(" ")[0], f"parts {parts} want {want}; sum {sum(parts)} vs nights {nights}"))
    return r


# ================================================================ CHECK 4

def qtr(d):
    return f"{d.year}Q{(d.month - 1) // 3 + 1}"


def c4a_batch(data):
    r = Result("4a", "Every claim row's batch_id matches its processed date's quarter")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        hmap = {hkey(src, h): h for h in data.headers(src)}
        for h in data.headers(src):
            r.checked += 1
            p = pdate(src, h[c["proc"]])
            fq = re.search(r"(\d{4}Q\d)", h["_file"])[1]
            want = f"CLM-{src}-{qtr(p)}" if p else None
            if h["batch_id"] != want or fq != qtr(p):
                r.exceptions.append((h["_file"], f"{h[c['claim']]} seq {h['source_seq']} header",
                                     f"batch_id {h['batch_id']}, processed {p} ({qtr(p) if p else '?'}), file quarter {fq}"))
        for l in data.lines(src):
            r.checked += 1
            h = hmap.get(lkey(src, l))
            fq = re.search(r"(\d{4}Q\d)", l["_file"])[1]
            if h is None:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}", "no header joins this line"))
                continue
            p = pdate(src, h[c["proc"]])
            if l["batch_id"] != f"CLM-{src}-{qtr(p)}" or fq != qtr(p) or l["source_seq"] != h["source_seq"]:
                r.exceptions.append((l["_file"], f"{l[c['claim']]} line {l['line_no']}",
                                     f"line batch {l['batch_id']} seq {l['source_seq']}, header processed {p}"))
    r.notes.append("Interpretation: processed date = BB processed_date, HW proc_dt, EC adjudicated (header). Lines take the "
                   "processed date of the header they join to; the file-name quarter must agree too. No exceptions are named in the request")
    return r


def c4b_learned(data):
    r = Result("4b", "learned_at_utc is the 5th day after the quarter ends, at 06:00Z (claim loads)")
    qend = {"Q1": (3, 31), "Q2": (6, 30), "Q3": (9, 30), "Q4": (12, 31)}
    for m in data.tables["load_manifest.csv"]:
        mm = re.fullmatch(r"CLM-(BB|HW|EC)-(\d{4})(Q\d)", m["batch_id"])
        if mm:
            r.checked += 1
            e = D(int(mm[2]), *qend[mm[3]]) + dt.timedelta(days=5)
            want = f"{e.isoformat()}T06:00:00Z"
            if m["learned_at_utc"] != want:
                r.exceptions.append(("load_manifest.csv", m["batch_id"], f"learned_at_utc {m['learned_at_utc']}, want {want}"))
            # row counts and file list (extra)
            fs = m["files"].split(";")
            hn = len(data.tables.get(fs[0], [])) if fs else 0
            ln = len(data.tables.get(fs[1], [])) if len(fs) > 1 else 0
            if str(hn) != m["header_rows"] or str(ln) != m["line_rows"]:
                r.exceptions.append(("load_manifest.csv", m["batch_id"], f"declared rows {m['header_rows']}/{m['line_rows']}, actual {hn}/{ln}"))
        elif m["batch_id"].startswith(("REF-A-", "ELIG-A-")):
            if m["learned_at_utc"] != "2024-01-01T00:00:00Z":
                r.exceptions.append(("load_manifest.csv", m["batch_id"], f"F-D1/F-D2 say 2024-01-01T00:00Z, got {m['learned_at_utc']}"))
    want_loads = {f"CLM-{s}-{q}" for s in ("BB", "HW", "EC") for q in QUARTERS}
    have = {m["batch_id"] for m in data.tables["load_manifest.csv"]}
    for b in sorted(want_loads - have):
        r.exceptions.append(("load_manifest.csv", b, "scheduled claim load missing (F-D3)"))
    r.notes.append("'5th day after the quarter ends' read as quarter-end date + 5 days (e.g. 2024-03-31 -> 2024-04-05), as F-D3. "
                   "Also checked: 21 claim loads present, header_rows/line_rows equal the files' row counts, REF/ELIG loads at 2024-01-01T00:00:00Z")
    return r


# ================================================================ CHECK 5

def _covered(spans, mid, d):
    return any(a <= d <= b for a, b, _ in spans.get(mid, []))


def c5a_coverage(data):
    r = Result("5a", "Every routine claim's service dates are inside a coverage span for its payer member ID")
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        sp = data.spans(src)
        hmap = {hkey(src, h): h for h in data.headers(src)}
        bad = defaultdict(list)
        for l in data.lines(src):
            h = hmap.get(lkey(src, l))
            if not h:
                continue
            r.checked += 1
            a, b = pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])
            days = list(daterange(a, b)) if a and b and a <= b and (b - a).days < 400 else [x for x in (a, b) if x]
            unc = [d for d in days if not _covered(sp, h[c["mem"]], d)]
            if unc:
                bad[(h["_file"], h[c["claim"]], h[c["mem"]])].append((l["line_no"], unc))
        for (f_, cid, mid), v in bad.items():
            ds = sorted({d for _, u in v for d in u})
            r.exceptions.append((f_, cid, f"member {mid}: {len(ds)} uncovered day(s) {ds[0]}..{ds[-1]} on line(s) {[x for x, _ in v]}"))
    P = planted_by_id(data)
    for o in [p["occurrence_id"] for p in data.planted if "HOLD-NO-COVERAGE" in p["expected_handling"]]:
        for m in re.findall(r"HW-\d{7}", P[o]["where"]):
            r.expected[m] = f"{o} (matched: expected_handling names HOLD-NO-COVERAGE; where names {m})"
    r.notes.append("Interpretation: every day of every claim line (all versions, voids and reversals included) must fall in a span of the "
                   "SAME payer for the header's member ID, using R-ENDDATE-BB/HW/EC and R-OPEN-END; EC status S (suspended) confers no "
                   "coverage; reversed spans confer none (HOLD-REVERSED-SPAN). 'Routine' read as 'not a planted coverage case': the only "
                   "planted case whose expected handling is HOLD-NO-COVERAGE is treated as expected")
    return r


def _overlap_members(data):
    id2m, m2ids = data.crosswalk()
    pen = [c["member_key"] for c in data.cast if c["family_name"] == "Penhallow"]
    return pen + ["P016"]


def c5b_precedence(data):
    r = Result("5b", "Claims during the Penhallow and P016 overlaps went to the primary payer (F-B1/F-B2)")
    id2m, m2ids = data.crosswalk()
    sp = {s: data.spans(s) for s in ("BB", "HW", "EC")}
    members = _overlap_members(data)
    for mk in members:
        ids = m2ids.get(mk, [])
        def cov(d):
            res = {}
            for s, pid in ids:
                for a, b, row in sp[s].get(pid, []):
                    if a <= d <= b:
                        res[s] = row
            return res
        # overlap days in 2024-2025
        ov = [d for d in daterange(D(2024, 1, 1), D(2025, 12, 31)) if len(cov(d)) >= 2]
        if not ov:
            r.notes.append(f"{mk}: payer IDs {ids}; no day with two or more payers' coverage, nothing to check")
            continue
        r.notes.append(f"{mk}: payer IDs {ids}; multi-payer coverage on {len(ov)} day(s), {ov[0]}..{ov[-1]}; "
                       f"payers {sorted(cov(ov[0]))}, BB active_employment {cov(ov[0]).get('BB', {}).get('active_employment')}")
        ovs = set(ov)
        n_before = r.checked
        for src in ("BB", "HW", "EC"):
            c = COLS[src]
            lm = data.lines_by_header(src)
            for h in data.headers(src):
                if id2m.get(h[c["mem"]]) != mk:
                    continue
                ds = sorted({d for l in lm[hkey(src, h)] for d in
                             (daterange(pdate(src, l[c["lfrom"]]), pdate(src, l[c["lto"]])) if pdate(src, l[c["lfrom"]]) and pdate(src, l[c["lto"]]) else [])
                             if d in ovs})
                if not ds:
                    continue
                r.checked += 1
                cv = cov(ds[0])
                if set(cv) == {"BB", "HW"}:
                    ae = cv["BB"]["active_employment"]
                    prim = {"Y": "BB", "N": "HW"}.get(ae)
                    rule = {"Y": "F-B1", "N": "F-B2"}.get(ae, "F-B8 (flag missing)")
                elif "EC" in cv and len(cv) == 2:
                    prim, rule = [s for s in cv if s != "EC"][0], "F-B3.1"
                elif len(cv) == 3:
                    ae = cv["BB"]["active_employment"]
                    prim, rule = {"Y": "BB", "N": "HW"}.get(ae), "F-B3.2"
                else:
                    prim, rule = None, "?"
                extra = f"; BB other_coverage={h.get('other_coverage')}" if src == "BB" else ""
                line = f"{mk} {src} {h[c['claim']]} v{h.get(c['ver'] or 'icn_type', '')} dated {ds[0]}: primary by {rule} = {prim}{extra}"
                if prim != src:
                    r.exceptions.append((h["_file"], f"{h[c['claim']]} v{h.get(c['ver'] or 'icn_type', '')}", line))
                else:
                    r.notes.append("ok " + line)
                if src == "BB" and h.get("other_coverage") != "Y":
                    r.notes.append(f"{h[c['claim']]}: BB claim in a multi-payer overlap with other_coverage={h.get('other_coverage')} (informational)")
        if r.checked == n_before:
            r.notes.append(f"{mk}: NO claim (any payer) has a service day inside the overlap, so the bullet is vacuous for {mk} "
                           "(nothing to confirm or refute)")
    # informational: BB other_coverage flag vs actual other coverage on statement_from
    mism = []
    lmb = data.lines_by_header("BB")
    for h in data.headers("BB"):
        mk = id2m.get(h["payer_member_id"])
        d0 = pdate("BB", h["statement_from"])
        if not mk or not d0:
            continue
        other = [s for s, pid in m2ids[mk] if s != "BB" and any(a <= d0 <= b for a, b, _ in sp[s].get(pid, []))]
        if (h["other_coverage"] == "Y") != bool(other):
            mism.append(f"{h['claim_id']} v{h['version_no']} ({mk}, {d0}): other_coverage={h['other_coverage']}, other coverage found {other}")
    r.notes.append(f"Informational cross-check of BB other_coverage against the other payers' spans on statement_from: "
                   f"{len(mism)} mismatch(es){': ' + '; '.join(mism) if mism else ''}")
    r.notes.append("Interpretation: Penhallow members = cast family_name 'Penhallow' (P008, P009). For every claim of these members with a "
                   "line day on which two or more payers cover them, the primary is computed from payer_precedence.csv (F-B1/F-B2 by the "
                   "covering BB span's active_employment; F-B3.x if EC too) and the claim must sit in that payer's files. A claim in the "
                   "secondary's files would be an exception; there are no COB fields on HW/EC claims to tell a secondary claim apart")
    return r


# ================================================================ CHECK 6

ID_PATTERNS = [
    ("BBCLM", r"\bBB\d{9}\b"),
    ("HWCLM", r"\bHW-\d{7}(?:-X)?\b"),
    ("ECICN", r"\b40\d{11}\b"),
    ("ELIGROW", r"\b(?:BBE|HWE|ECE)-\d{5}\b"),
    ("MEMBERID", r"\b(?:HWA\d{7}|EC\d{8}|BBM\d{6}-\d{2})\b"),
]


def c6_planted(data):
    r = Result("6", "Every occurrence in planted_cases.csv points to rows that actually exist")
    id2m, m2ids = data.crosswalk()
    idx = defaultdict(list)   # id -> [(file, line, member id)]
    for src in ("BB", "HW", "EC"):
        c = COLS[src]
        for h in data.headers(src):
            idx[h[c["claim"]]].append((h["_file"], h["_line"], h[c["mem"]], src))
        for e in data.elig(src):
            mid = e.get("payer_member_id") or e.get("hw_member_id") or e.get("recipient_id")
            idx[e["source_row_id"]].append((e["_file"], e["_line"], mid, src))
            idx[mid].append((e["_file"], e["_line"], mid, src))
    lm = {s: data.lines_by_header(s) for s in ("BB", "HW", "EC")}
    hdr = {s: data.headers(s) for s in ("BB", "HW", "EC")}
    members = set(id2m.values())
    for p in data.planted:
        o, w = p["occurrence_id"], p["where"]
        r.checked += 1
        probs, found = [], []
        mk = p["member_key"]
        if mk != "-" and mk not in members:
            probs.append(f"member_key {mk} not in member_crosswalk")
        for kind, pat in ID_PATTERNS:
            for tok in re.findall(pat, w):
                hits = idx.get(tok)
                if not hits:
                    probs.append(f"{tok} not found in any input file")
                    continue
                mids = {h[2] for h in hits}
                mks = {id2m.get(x) for x in mids}
                found.append(f"{tok}->{hits[0][0]}:{hits[0][1]}")
                if mk != "-" and mk not in mks:
                    probs.append(f"{tok} belongs to {sorted(m for m in mks if m)}, not {mk}")
        # source mentions with no explicit ID: the member must have rows there
        for fname, src in (("bb_eligibility", "BB"), ("hw_eligibility", "HW"), ("ec_eligibility", "EC")):
            if fname in w and mk != "-":
                pids = {i for s, i in m2ids[mk] if s == src}
                if not any(idx.get(i) for i in pids):
                    probs.append(f"{mk} has no row in {fname}")
        for word, src in (("bb claim", "BB"), ("hw claim", "HW"), ("ec claim", "EC"), ("ec icn", "EC"), ("hw SNF", "HW"), ("bb SNF", "BB"), ("hw:", "HW")):
            if word.lower() in w.lower() and mk != "-":
                pids = {i for s, i in m2ids[mk] if s == src}
                c = COLS[src]
                if not any(h[c["mem"]] in pids for h in hdr[src]):
                    probs.append(f"{mk} has no {src} claim")
        probs += _occ_facts(data, o, p, lm, hdr)
        if probs:
            r.exceptions.append(("planted_cases.csv", o, "; ".join(probs)))
        elif not found:
            r.notes.append(f"{o}: no explicit row ID in 'where'; verified by source/member presence and fact checks only")
    r.notes.append("Method: every BB claim_id, HW claim id, EC icn, eligibility source_row_id and payer member ID quoted in 'where' must exist "
                   "and belong to the occurrence's member_key (via member_crosswalk); a source named without an ID must hold rows for the "
                   "member; plus targeted fact checks of the quoted facts for OCC-002, 011, 013, 016, 027-052, 055-064 (listed in the code, _occ_facts)")
    return r


def _occ_facts(data, o, p, lm, hdr):
    """Targeted checks that the quoted facts are true of the referenced rows. Returns problems."""
    probs = []
    def H(src, cid):
        c = COLS[src]
        return [h for h in hdr[src] if h[c["claim"]] == cid]
    def L(src, h):
        return lm[src][hkey(src, h)]
    try:
        if o in ("OCC-029", "OCC-030"):
            cid = re.search(r"BB\d{9}", p["where"])[0]
            if sorted(h["version_no"] for h in H("BB", cid)) != ["1", "2", "3"]:
                probs.append(f"{cid} versions {[h['version_no'] for h in H('BB', cid)]}")
        if o in ("OCC-031", "OCC-032"):
            cid = re.search(r"HW-\d{7}", p["where"])[0]
            if sorted(h["adj_seq"] for h in H("HW", cid)) != ["1", "2", "3"]:
                probs.append(f"{cid} adj_seq {[h['adj_seq'] for h in H('HW', cid)]}")
        if o == "OCC-033":
            hs = H("HW", "HW-0500954")
            if [(h["adj_type"], h["prior_adj_seq"]) for h in hs] != [("ORIG", ""), ("REV", "1")]:
                probs.append("HW-0500954 is not ORIG then REV of 1")
        if o == "OCC-034":
            if sum(1 for h in H("HW", "HW-0500996") if h["adj_type"] == "REV" and h["prior_adj_seq"] == "1") != 2:
                probs.append("HW-0500996 does not have two REV rows naming adj_seq 1")
        if o == "OCC-035":
            hs = H("HW", "HW-0501006-X")
            if not hs or hs[0]["adj_type"] != "REV" or not H("HW", "HW-0501006"):
                probs.append("orphan REV or the unrelated original missing")
        if o in ("OCC-036", "OCC-037"):
            icn = re.search(r"40\d{11}", p["where"])[0]
            hs = H("EC", icn)
            if not any(h["icn_type"] == "VOID" for h in hs):
                probs.append(f"{icn} has no VOID")
            rb = [h for h in hdr["EC"] if h["icn_type"] == "REBILL" and h["recipient_id"] == hs[0]["recipient_id"]]
            if o == "OCC-036" and not any(h["related_icn"] == "" for h in rb):
                probs.append("no REBILL with blank related_icn for that recipient")
            if o == "OCC-037" and not any(h["related_icn"] == icn for h in rb):
                probs.append(f"no REBILL with related_icn {icn}")
        if o == "OCC-038":
            if not any(h["freq"] == "8" for h in H("BB", "BB002400836")) or not H("BB", "BB002403172"):
                probs.append("void of BB002400836 or resubmission BB002403172 missing")
        if o == "OCC-039":
            hs = H("BB", "BB002400841")
            if len(hs) != 2 or {tuple(v for k, v in h.items() if not k.startswith("_")) for h in hs}.__len__() != 1:
                probs.append(f"BB002400841 header rows {len(hs)}, identical={len(hs) == 2}")
        if o == "OCC-040":
            a, b = H("BB", "BB002400853"), H("BB", "BB002403188")
            if not a or not b or a[0]["billing_name"] == b[0]["billing_name"] or a[0]["billing_name"].strip() != b[0]["billing_name"].strip():
                probs.append("near-duplicate pair does not differ only by billing_name whitespace")
        if o in ("OCC-041", "OCC-042"):
            src = "BB" if o == "OCC-041" else "EC"
            cid = re.search(r"BB\d{9}|40\d{11}", p["where"])[0]
            h = H(src, cid)[0]
            diff = cents(h[COLS[src]["hpaid"]]) - sum(line_paid(src, l) for l in L(src, h))
            if diff != 2500:
                probs.append(f"{cid} header minus lines = {diff} cents, quoted 25.00")
        if o in ("OCC-043", "OCC-044"):
            src = "BB" if o == "OCC-043" else "HW"
            cid = re.search(r"BB\d{9}|HW-\d{7}", p["where"])[0]
            ln = re.search(r"line (\d)", p["where"])[1]
            l = [x for x in L(src, H(src, cid)[0]) if x["line_no"] == ln]
            if not l or l[0]["code"] != "PX-XR" or line_paid(src, l[0]) != 0 or l[0]["line_status"] not in ("DENIED", "D"):
                probs.append(f"{cid} line {ln} not a zero-paid denied PX-XR")
        if o == "OCC-045":
            if not any(l["line_status"] == "SUSP-RVW" for l in L("BB", H("BB", "BB002400885")[0])):
                probs.append("no SUSP-RVW line on BB002400885")
        if o == "OCC-046":
            if not any(l["status"] == "Approved" for h in H("EC", "4024000001243") for l in L("EC", h)):
                probs.append("no 'Approved' line on 4024000001243")
        if o in ("OCC-047", "OCC-048"):
            cid = re.search(r"BB\d{9}", p["where"])[0]
            want = D(2024, 9, 11) if o == "OCC-047" else D(2025, 6, 23)
            ls = L("BB", H("BB", cid)[0])
            if not any(l["dx2"] == "Z99.T9" and pdate("BB", l["service_from"]) == want for l in ls):
                probs.append(f"{cid}: no Z99.T9 dx2 line dated {want}")
            dx = [d for d in data.tables["codes_dx.csv"] if d["code"] == "Z99.T9"]
            if not dx or dx[0]["valid_to"] != "2024-09-30":
                probs.append(f"codes_dx Z99.T9 valid_to {dx[0]['valid_to'] if dx else None}, quoted 2024-09-30")
        if o == "OCC-049":
            l = [x for x in L("BB", H("BB", "BB002400930")[0]) if x["line_no"] == "1"][0]
            if pdate("BB", l["service_to"]) != pdate("BB", l["service_from"]) - ONE:
                probs.append("BB002400930 line 1 is not end = start - 1")
        if o == "OCC-050":
            h = H("HW", "HW-0501027")[0]
            l = [x for x in L("HW", h) if x["line_no"] == "1"][0]
            if not l["from_dt"].startswith("2026") or pdate("HW", l["from_dt"]) <= pdate("HW", h["proc_dt"]):
                probs.append("HW-0501027 line 1 not a 2026 date after processing")
        if o == "OCC-051":
            dx1 = L("BB", H("BB", "BB002400938")[0])[0]["dx1"]
            if dx1 == dx1.strip().upper() or not dx1.endswith(" "):
                probs.append(f"BB002400938 dx1 {dx1!r} not lower-case with trailing space")
        if o in ("OCC-027", "OCC-028", "OCC-052"):
            cid = re.search(r"BB\d{9}", p["where"])[0]
            h = H("BB", cid)[0]
            l = L("BB", h)[0]
            quoted = {"OCC-027": ("2024-03-01", "2024-03-10", None, "9"),
                      "OCC-028": ("2024-10-07", "2024-10-16", "2024-10-15", "10"),
                      "OCC-052": ("2024-06-10", "2024-06-15", "2024-06-13", "5")}[o]
            got = (h["admit_date"], h["discharge_date"], l["service_to"] if quoted[2] else None, l["units"])
            if got != quoted:
                probs.append(f"{cid} quoted {quoted}, rows say {got}")
            if o == "OCC-052" and h["batch_id"] != "CLM-BB-2025Q3":
                probs.append("BB009100001 not in the final runout load")
        if o == "OCC-055":
            e = [x for x in data.elig("HW") if x["hw_member_id"] == "HWA0006468"]
            h = H("HW", "HW-9100001")
            if not e or e[0]["span_end_exclusive"] != "2025-06-01" or not h or h[0]["from_dt"] != "2025-06-01" or cents(h[0]["paid_delta"]) <= 0:
                probs.append("HWA0006468 span end / HW-9100001 date or paid amount not as quoted")
        if o == "OCC-013":
            h = H("EC", "4024000000031")[0]
            if (h["admit"], h["discharge"]) != ("12/31/2024", "01/15/2025") or L("EC", h)[0]["code"].zfill(5) != "00718":
                probs.append("NICU dates/charge not as quoted")
        if o == "OCC-016":
            hs = H("EC", "4024000001064")
            if not any(cents(h["paid_amt"]) == 18200000 for h in hs) or not any(h["icn_type"] == "VOID" and h["adjudicated"] == "01/14/2025" for h in hs):
                probs.append("182,000.00 paid / void on 01/14/2025 not found")
            if not any(h["icn_type"] == "REBILL" and h["related_icn"] == "4024000001064" and cents(h["paid_amt"]) == 14100000 for h in hdr["EC"]):
                probs.append("rebill at 141,000.00 linked to 4024000001064 not found")
        if o == "OCC-011":
            if not any(e["span_start"] == "09/30/2024" and e["span_end"] == "09/01/2024" for e in data.elig("EC")):
                probs.append("EC span 09/30/2024 to 09/01/2024 not found")
        if o == "OCC-002":
            ec = [e["dob"] for e in data.elig("EC") if data.crosswalk()[0].get(e["recipient_id"]) == "P010"]
            bb = [e["dob"] for e in data.elig("BB") if data.crosswalk()[0].get(e["payer_member_id"]) == "P010"]
            if "03/04/1993" not in ec or "1993-04-03" not in bb:
                probs.append(f"P010 dobs EC {ec}, BB {bb}")
        if o in ("OCC-056", "OCC-057", "OCC-058", "OCC-059"):
            rid = re.search(r"BBE-\d{5}", p["where"])[0]
            val = re.search(r"'([^']+)'", p["where"])[1]
            e = [x for x in data.elig("BB") if x["source_row_id"] == rid][0]
            col = "span_end" if o == "OCC-059" else "span_start"
            if e[col] != val:
                probs.append(f"{rid} {col} is {e[col]!r}, quoted {val!r}")
        if o == "OCC-060":
            vals = {e["aid_category"] for e in data.elig("EC")}
            if not {"", "NULL", "N/A", "UNK", " "} <= vals:
                probs.append(f"aid_category blanks present: {sorted(vals & {'', 'NULL', 'N/A', 'UNK', ' '})}")
        if o == "OCC-061":
            if not any(len(e["zip"]) == 4 for e in data.elig("EC")):
                probs.append("no four-digit EC zip")
        if o == "OCC-062":
            for q in QUARTERS:
                fn = data.fieldnames[f"bb_claims_lines_{q}.csv"]
                want = "paid_amount" if q >= "2025Q1" else "paid_amt"
                if want not in fn:
                    probs.append(f"bb_claims_lines_{q} lacks {want}")
        if o == "OCC-063":
            if not any(l["code_type"] == "CHG" and len(l["code"]) < 5 for l in data.lines("EC")):
                probs.append("no short EC charge code")
        if o == "OCC-064":
            if not any("$" in h["paid_amt"] and "," in h["paid_amt"] for h in data.headers("EC")):
                probs.append("no $1,234.50-style EC amount")
    except (IndexError, KeyError, TypeError) as ex:
        probs.append(f"fact check could not resolve rows ({type(ex).__name__}: {ex})")
    return probs


# ================================================================ CHECK 7

def _cast_terms(data):
    full, fam, given = set(), set(), set()
    for c in data.cast:
        full.add(c["display_name"].strip())
        for v in c["name_variants"].split(";"):
            if v.strip():
                full.add(v.strip())
        if c["family_name"].strip():
            fam.add(c["family_name"].strip())
        if c["given_name"].strip():
            given.add(c["given_name"].strip())
    return full, fam, given


GIVEN_ONLY = [False]


def c7a2_given(data):
    GIVEN_ONLY[0] = True
    try:
        r = c7a_names(data)
    finally:
        GIVEN_ONLY[0] = False
    r.bullet, r.title = "7a-ii", "Cast GIVEN names alone (a stricter reading of 'member names'); judged separately"
    r.label = f"OBSERVATIONS, not scored ({len(r.exceptions)} given-name hits)" if r.exceptions else "PASS"
    r.notes = [n for n in r.notes if not n.startswith("Searched")]
    r.notes.append("Interpretation: the bullet's parenthesis says invented provider names in billing_name are expected, and data/stage-a/"
                   "README.md says r5 removed shared SURNAMES only. A given name alone is not a member's name, so these hits are listed "
                   "as observations; they are not counted against 7a. The reader should judge whether a provider sharing a member's given name matters")
    return r


def c7a_names(data):
    r = Result("7a", "No member (cast) names appear in any data file (full names, name variants, family names)")
    full, fam, given = _cast_terms(data)
    terms = [(t, "full name/variant") for t in full] + [(t, "family name") for t in fam] + [(t, "given name") for t in given]
    pats = [(re.compile(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", re.I), t, k) for t, k in terms if len(t) >= 2]
    for fn, rows in data.tables.items():
        for row in rows:
            r.checked += 1
            for col, val in row.items():
                if col.startswith("_") or not val or not re.search(r"[A-Za-z]{2}", val):
                    continue
                for pat, t, k in pats:
                    if (k == "given name") != GIVEN_ONLY[0]:
                        continue
                    if pat.search(val):
                        r.exceptions.append((fn, f"{fn} line {row['_line']} col {col}", f"{k} '{t}' in {val!r}"))
    r.notes.append(f"Searched every cell of all 55 input files, case-insensitive, whole-word, for {len(full)} full names/variants, "
                   f"{len(fam)} family names and {len(given)} given names from cast/cast-original.csv. Any hit is reported, including "
                   "given-name hits inside invented provider names (judge each)")
    return r


def c7b_npi(data):
    r = Result("7b", "No NPI starts with 1 or 2")
    starts = Counter()
    for fn, rows in data.tables.items():
        cols = [c for c in data.fieldnames[fn] if "npi" in c.lower()]
        for row in rows:
            for c in cols:
                v = row[c].strip()
                if not v:
                    continue
                r.checked += 1
                starts[v[0]] += 1
                if v[0] in "12":
                    r.exceptions.append((fn, f"{fn} line {row['_line']} col {c}", v))
                elif not re.fullmatch(r"9\d{9}", v):
                    r.notes.append(f"{fn} line {row['_line']} {c}={v!r}: not a 10-digit NPI starting with 9 (Measures: 'every NPI starts with 9')")
    r.notes.append(f"NPI first digits seen: {dict(starts)}")
    return r


# ================================================================ CHECK 8

def c8a_ec_keys(data):
    r = Result("8a", "East Calder headers unique on (batch_id, source_seq, icn); every line joins to exactly one header")
    cnt = Counter(hkey("EC", h) for h in data.headers("EC"))
    r.checked = len(cnt)
    for k, n in cnt.items():
        if n > 1:
            r.exceptions.append(("ec_claims_header_*", "/".join(k), f"{n} headers share the key"))
    for l in data.lines("EC"):
        r.checked += 1
        n = cnt.get(lkey("EC", l), 0)
        if n != 1:
            r.exceptions.append((l["_file"], f"{l['source_row_id']} ({'/'.join(lkey('EC', l))})", f"joins {n} headers"))
    lk = Counter(lkey("EC", l) + (l["line_no"],) for l in data.lines("EC"))
    for k, n in lk.items():
        if n > 1:
            r.exceptions.append(("ec_claims_lines_*", "/".join(k), f"line_no repeated {n} times within one header"))
    nol = [k for k in cnt if k not in {lkey("EC", l) for l in data.lines("EC")}]
    r.notes.append(f"{len(cnt)} EC header keys; headers with no lines: {nol if nol else 'none'}; line keys (header key + line_no) also unique")
    return r


REF_TABLES = ["rules.csv", "codes_dx.csv", "codes_procedure.csv", "codes_charge.csv", "member_crosswalk.csv",
              "payer_precedence.csv", "providers.csv", "status_domains.csv", "report_cutoffs.csv"]


def c8b_ref_loads(data):
    r = Result("8b", "Every reference table has a REF-A-* row in load_manifest.csv")
    man = data.tables["load_manifest.csv"]
    ref = {}
    for m in man:
        for f_ in m["files"].split(";"):
            ref.setdefault(f_, []).append(m["batch_id"])
    for t in REF_TABLES:
        r.checked += 1
        b = [x for x in ref.get(t, []) if x.startswith("REF-A-")]
        if len(b) != 1:
            r.exceptions.append(("load_manifest.csv", t, f"REF-A rows: {b}"))
    for fn in data.tables:
        if fn != "load_manifest.csv" and fn not in ref:
            r.exceptions.append(("load_manifest.csv", fn, "input file in no load row"))
    for f_ in ref:
        if f_ not in data.tables:
            r.exceptions.append(("load_manifest.csv", f_, "manifest names a file that does not exist"))
    r.notes.append("Reference tables = F-D1's list (rules, codes x3, crosswalk, precedence, providers, status domains) plus "
                   "report_cutoffs.csv (revision 1.1 table: REF-A-REPORT-CUTOFFS). Also checked every input file is in some load row")
    return r


def c8c_cutoffs(data):
    r = Result("8c", "report_cutoffs.csv pairs each cutoff with its service window (as F-D4)")
    want = {}
    m = re.search(r"\| F-D4 \|(.*?)\n", data.decisions)
    txt = m[1] if m else ""
    for cid, kd, kt, ws, we in re.findall(r"`(CUT-[A-Z0-9-]+)`: knowledge (\d{4}-\d\d-\d\d)T(\d\d:\d\d)Z, (?:service )?window (\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d)", txt):
        want[cid] = (f"{kd}T{kt}:00Z", ws, we)
    if len(want) != 3:
        r.undetermined = True
        r.notes.append(f"could not parse three cutoffs from F-D4 text (got {want})")
    rows = {x["cutoff_id"]: x for x in data.tables["report_cutoffs.csv"]}
    for cid in sorted(set(want) | set(rows)):
        r.checked += 1
        x = rows.get(cid)
        if not x:
            r.exceptions.append(("report_cutoffs.csv", cid, "missing"))
            continue
        got = (x["as_of_utc"], x["service_window_start"], x["service_window_end"])
        if cid not in want:
            r.exceptions.append(("report_cutoffs.csv", cid, "not in F-D4"))
        elif got != want[cid]:
            r.exceptions.append(("report_cutoffs.csv", cid, f"file {got} vs F-D4 {want[cid]}"))
        if not (parse_iso(x["service_window_start"]) and parse_iso(x["service_window_end"])):
            r.exceptions.append(("report_cutoffs.csv", cid, "window not a pair of ISO dates"))
    r.notes.append(f"F-D4 parsed from the decisions file: {want}")
    return r


def _sums(path):
    m = {}
    with open(path) as f:
        for ln in f:
            if ln.strip():
                h, p = ln.split(None, 1)
                m[p.strip()] = h
    return m


def c8d_r3_r4(data):
    r = Result("8d", "r3 -> r4 changed only line end dates and added claim BB009100001 (from digests; content not available)")
    s3 = _sums(os.path.join(STAGE, "history", "SHA256SUMS-r3"))
    s4 = _sums(os.path.join(STAGE, "history", "SHA256SUMS-r4"))
    return _r3r4_eval(r, s3, s4, data)


def _r3r4_eval(r, s3, s4, data):
    changed = sorted(p for p in set(s3) | set(s4) if s3.get(p) != s4.get(p))
    r.checked = len(set(s3) | set(s4))
    allowed_claim = re.compile(r"inputs/(bb|hw|ec)_claims_lines_\d{4}Q\d\.csv$")
    bb_new = "inputs/bb_claims_header_2025Q3.csv"   # where BB009100001's header lives in r6
    ref = {f"inputs/{t}" for t in REF_TABLES} | {"inputs/load_manifest.csv", "planted/planted_cases.csv"}
    loc = [h["_file"] for h in data.headers("BB") if h["claim_id"] == "BB009100001"]
    for p in changed:
        if allowed_claim.search(p) or p == bb_new:
            continue
        if p in ref:
            r.notes.append(f"changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): {p}")
            continue
        r.exceptions.append(("SHA256SUMS-r3/r4", p, "changed between r3 and r4 but is neither a claim lines file nor BB009100001's header file"))
    cl = [p for p in changed if allowed_claim.search(p) or p == bb_new]
    r.notes.append(f"{len(changed)} of {r.checked} files differ r3->r4: claim files {cl}")
    r.notes.append(f"unchanged claim header files: {sorted(p for p in s4 if '_claims_header_' in p and p not in changed)}; "
                   f"eligibility files changed: {[p for p in changed if 'eligibility' in p] or 'none'}")
    r.notes.append(f"BB009100001 header is in {loc} (r6); the only header file changed r3->r4 is {[p for p in changed if '_claims_header_' in p]}")
    # git history: is any r3 or r4 file content recoverable?
    if not r.exceptions:
        r.label = "PARTIAL: file-level digests consistent with the claim; column-level content COULD NOT DETERMINE"
    found = _git_blobs_matching(set(s3.values()) | set(s4.values()))
    r.notes.append(f"git history search for r3/r4 file contents: {found}")
    r.notes.append("COULD NOT CHECK: that the changed lines files differ only in service end dates (33 per README), that headers other "
                   "than BB009100001 and all row identities are unchanged, and the column-level contents of the reference changes. "
                   "That needs the r3/r4 file contents, which are not in this checkout (see git note). The digest evidence is only "
                   "consistent with the claim: header files other than bb_claims_header_2025Q3 and all eligibility files are unchanged")
    return r


def _git_blobs_matching(digests):
    try:
        shallow = subprocess.run(["git", "-C", REPO, "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, timeout=30).stdout.strip()
        commits = subprocess.run(["git", "-C", REPO, "rev-list", "--all"], capture_output=True, text=True, timeout=60).stdout.split()
        blobs = set()
        for c in commits:
            t = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", c, "--", "data/stage-a/"], capture_output=True, text=True, timeout=60).stdout
            for ln in t.splitlines():
                parts = ln.split()
                if len(parts) >= 4:
                    blobs.add((parts[2], parts[3]))
        hits, versions = [], Counter(p for _, p in blobs)
        for b, p in blobs:
            content = subprocess.run(["git", "-C", REPO, "cat-file", "blob", b], capture_output=True, timeout=60).stdout
            if hashlib.sha256(content).hexdigest() in digests:
                hits.append(p)
        multi = [p for p, n in versions.items() if n > 1]
        return (f"shallow={shallow}, {len(commits)} commits reachable, {len(blobs)} distinct stage-a blobs, paths with more than one "
                f"version: {multi or 'none'}; blobs matching an r3/r4 digest: {sorted(hits) if hits else 'none'} "
                f"(files whose content is unchanged since r3/r4; no CHANGED file's r3 or r4 content is recoverable)")
    except Exception as ex:  # noqa: BLE001
        return f"git not usable ({type(ex).__name__}: {ex})"


# ================================================================ digests

def verify_digests():
    out("## 0. Digest verification (data/stage-a/SHA256SUMS)")
    s = _sums(os.path.join(STAGE, "SHA256SUMS"))
    ok, bad, missing = 0, [], []
    for p, h in sorted(s.items()):
        fp = os.path.join(STAGE, p)
        if not os.path.exists(fp):
            missing.append(p)
            continue
        with open(fp, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() == h:
                ok += 1
            else:
                bad.append(p)
    listed = {os.path.basename(p) for p in s if p.startswith("inputs/")}
    present = {f for f in os.listdir(INPUTS) if f.endswith(".csv")}
    out(f"- {len(s)} entries; {ok} match; mismatched: {bad or 'none'}; missing: {missing or 'none'}")
    out(f"- input CSVs present: {len(present)}; present but unlisted: {sorted(present - listed) or 'none'}; listed but absent: {sorted(listed - present) or 'none'}")
    out(f"- Result: **{'PASS' if not bad and not missing and present == listed else 'FAIL'}**")
    s5 = _sums(os.path.join(STAGE, "history", "SHA256SUMS-r5"))
    ch = sorted(p for p in set(s) | set(s5) if s.get(p) != s5.get(p))
    out(f"- r5 -> r6 changed files: {ch} (claim: only rules.csv, payer_precedence.csv, status_domains.csv)")
    return not bad and not missing and present == listed


# ================================================================ main

CHECKS = [
    ("1. Settlement shapes", [c1a_bb_versions, c1b_hw_rev, c1c_ec_void]),
    ("2. Dates are physically possible", [c2a_order, c2b_future, c2c_spans, c2d_birth, c2e_death, c2f_nicu]),
    ("3. Stays (R-LINE-DATES)", [c3a_units, c3b_discharge_cover, c3c_interim, c3d_nursing]),
    ("4. Loads", [c4a_batch, c4b_learned]),
    ("5. Coverage", [c5a_coverage, c5b_precedence]),
    ("6. Planted list", [c6_planted]),
    ("7. Leaks", [c7a_names, c7a2_given, c7b_npi]),
    ("8. Keys and minimal change", [c8a_ec_keys, c8b_ref_loads, c8c_cutoffs, c8d_r3_r4]),
]


def _find(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    raise KeyError(kw)


def run_controls():
    T = lambda m, fn: m.tables[fn]
    # 1a: drop version 2 of a three-version chain
    def m1a(m):
        for q in QUARTERS:
            fn = f"bb_claims_header_{q}.csv"
            m.tables[fn] = [h for h in m.tables[fn] if not (h["claim_id"] == "BB002400830" and h["version_no"] == "2")]
        return "removed BB002400830 version_no 2"
    control(c1a_bb_versions, m1a, "drop a Bluebonnet version_no", "BB002400830")

    def m1b(m):
        for h in m.headers("HW"):
            if h["hw_claim_id"] == "HW-0500954" and h["adj_type"] == "REV":
                h["prior_adj_seq"] = "9"
        return "HW-0500954 REV now names adj_seq 9"
    control(c1b_hw_rev, m1b, "point a valid REV at a missing adj_seq", "HW-0500954 adj_seq 2")

    def m1c(m):
        for l in m.lines("EC"):
            if l["icn"] == "4024000001220" and l["paid"].startswith("-"):
                l["paid"] = "-100.00"
        return "VOID line of 4024000001220 paid -108.00 -> -100.00"
    control(c1c_ec_void, m1c, "void amount not the original's negative", "4024000001220 VOID (batch CLM-EC-2024Q3, seq 80)")

    def m2a(m):
        l = _find(m.lines("HW"), hw_claim_id="HW-0502323", line_no="1")
        l["thru_dt"] = "2024-01-04"
        return "HW-0502323 line 1 thru_dt one day before from_dt"
    control(c2a_order, m2a, "end before start", "HW-0502323 line 1")

    def m2b(m):
        l = _find(m.lines("BB"), claim_id="BB002401761", line_no="1")
        l["service_to"] = "2024-03-01"
        return "BB002401761 line 1 service_to after processed 2024-02-02"
    control(c2b_future, m2b, "service date after processing", "BB002401761 line 1")

    def m2c(m):
        e = _find(m.elig("HW"), source_row_id="HWE-00002")
        e["span_end_exclusive"] = "2023-12-01"
        return "HWE-00002 exclusive end before start"
    control(c2c_spans, m2c, "reversed span", "HWE-00002")

    def m2d(m):
        e = _find(m.elig("BB"), payer_member_id="BBM001161-03")
        e["dob"] = "2024-06-01"
        return "BBM001161-03 dob moved after its 2024-01-21 claim"
    control(c2d_birth, m2d, "claim before birth", "BB002401761 (BBM001161-03)")

    def m2e(m):
        e = _find(m.elig("EC"), recipient_id="EC00021462")
        e["dod"] = "06/01/2024"
        return "EC00021462 given dod 06/01/2024"
    control(c2e_death, m2e, "claim after death", None)

    def m2f(m):
        h = _find(m.headers("EC"), icn="4024000000031")
        h["admit"] = "01/01/2025"
        return "NICU admit moved to 2025-01-01"
    control(c2f_nicu, m2f, "NICU starts on 1 January", "4024000000031")

    def m3a(m):
        l = _find(m.lines("HW"), hw_claim_id="HW-0500340", line_no="1")
        l["units"] = "31"
        return "HW-0500340 line 1 units 30 -> 31"
    control(c3a_units, m3a, "units off by one", "HW-0500340 line 1")

    def m3b(m):
        l = _find(m.lines("BB"), claim_id="BB002400219", line_no="1")
        l["service_to"], l["units"] = "2024-03-08", "8"
        return "BB002400219 line truncated to 03-08 (units kept consistent at 8)"
    control(c3b_discharge_cover, m3b, "truncated discharging line", "BB002400219 v1")

    def m3c(m):
        l = _find(m.lines("HW"), hw_claim_id="HW-0500340", line_no="1")
        l["thru_dt"], l["units"] = "2024-09-29", "29"
        return "HW-0500340 (INTERIM-FIRST) line ends 09-29, statement_to 09-30"
    control(c3c_interim, m3c, "interim line ends before statement end", "HW-0500340 v1")

    def m3d(m):
        l = _find(m.lines("HW"), hw_claim_id="HW-0500129", line_no="1")
        l["units"] = "27"
        return "HW-0500129 units 28 -> 27"
    control(c3d_nursing, m3d, "nursing part does not add up", "80-day")

    def m4a(m):
        h = _find(m.headers("BB"), claim_id="BB002401761")
        h["batch_id"] = "CLM-BB-2024Q2"
        return "BB002401761 header batch shifted to 2024Q2"
    control(c4a_batch, m4a, "batch_id quarter shifted", "BB002401761 seq 1 header")

    def m4b(m):
        x = _find(m.tables["load_manifest.csv"], batch_id="CLM-HW-2024Q3")
        x["learned_at_utc"] = "2024-10-06T06:00:00Z"
        return "CLM-HW-2024Q3 learned on the 6th"
    control(c4b_learned, m4b, "learned_at on the wrong day", "CLM-HW-2024Q3")

    def m5a(m):
        e = _find(m.elig("BB"), payer_member_id="BBM001161-03")
        e["span_start"] = "2024-02-01"
        return "BBM001161-03 span now starts 2024-02-01 (claim on 2024-01-21)"
    control(c5a_coverage, m5a, "claim outside coverage", "BB002401761")

    def m5b(m):
        for e in m.elig("BB"):
            if e["payer_member_id"] == "BBM001056-01":
                e["active_employment"] = "N"
        return "P016's BB span active_employment Y -> N (F-B2 makes HW primary, so its BB claims in the overlap are misdirected)"
    control(c5b_precedence, m5b, "precedence flips to the other payer", None)

    def m6(m):
        p = _find(m.planted, occurrence_id="OCC-041")
        p["where"] = p["where"].replace("BB002400867", "BB002499999")
        return "OCC-041 now names BB002499999"
    control(c6_planted, m6, "planted case points to a missing claim", "OCC-041")

    def m7a(m):
        h = _find(m.headers("BB"), claim_id="BB002401761")
        h["billing_name"] = "Dr. Tansy Fairweather"
        return "a billing_name set to a cast member's name"
    control(c7a_names, m7a, "cast name leaked", None)

    def m7b(m):
        h = _find(m.headers("HW"), hw_claim_id="HW-0502323")
        h["rendering_npi"] = "1000104185"
        return "an NPI starting with 1"
    control(c7b_npi, m7b, "NPI starting with 1", None)

    def m8a(m):
        h = _find(m.headers("EC"), icn="4024000000083")
        dup = dict(h)
        m.tables[h["_file"]].append(dup)
        return "duplicated EC header 4024000000083"
    control(c8a_ec_keys, m8a, "duplicate EC header key", "CLM-EC-2024Q1/1/4024000000083")

    def m8b(m):
        m.tables["load_manifest.csv"] = [x for x in m.tables["load_manifest.csv"] if x["batch_id"] != "REF-A-RULES"]
        return "REF-A-RULES row removed"
    control(c8b_ref_loads, m8b, "reference table without a load row", "rules.csv")

    def m8c(m):
        x = _find(m.tables["report_cutoffs.csv"], cutoff_id="CUT-FINAL")
        x["service_window_end"] = "2025-09-30"
        return "CUT-FINAL window end 2025-06-30 -> 2025-09-30"
    control(c8c_cutoffs, m8c, "cutoff paired with the wrong window", "CUT-FINAL")

    def c8d_mut(data):
        r = Result("8d", "control")
        s3 = _sums(os.path.join(STAGE, "history", "SHA256SUMS-r3"))
        s4 = dict(_sums(os.path.join(STAGE, "history", "SHA256SUMS-r4")))
        if getattr(data, "_mut8d", False):
            s4["inputs/hw_claims_header_2024Q2.csv"] = "0" * 64
            s4["inputs/bb_eligibility.csv"] = "1" * 64
        return _r3r4_eval(r, s3, s4, data)
    c8d_mut.__name__ = "c8d_r3_r4"
    global _git_blobs_matching
    real = _git_blobs_matching
    _git_blobs_matching = lambda d: "(skipped in control)"
    try:
        def m8d(m):
            m._mut8d = True
            return "pretend r4 digests also changed hw_claims_header_2024Q2.csv and bb_eligibility.csv"
        control(c8d_mut, m8d, "a header and an eligibility file changed r3->r4", "inputs/bb_eligibility.csv")
    finally:
        _git_blobs_matching = real


DATA = None


def main():
    global DATA
    out("# Stage-A static checks 1-8 on inputs r6 (independent checker)")
    out(f"Generated {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} by static_checks.py, standard library only. "
        "Read-only against the repository. Everything in the data is invented.")
    out("Legend: PASS = no exceptions; PASS (only the expected planted exceptions) = exceptions found are exactly the ones the "
        "request says to expect; FAIL = an unexpected exception, or an expected one not found.\n")
    digests_ok = verify_digests()
    DATA = Data()
    REVNO = re.search(r"revision (\d\.\d)", DATA.decisions)[1]
    with open(DATA.decisions_path, "rb") as f:
        out(f"- decisions file freeze-decisions-stage-a.md SHA-256 {hashlib.sha256(f.read()).hexdigest()} "
            f"(header says revision {REVNO})")
    results = []
    for title, fns in CHECKS:
        out(f"\n## {title}")
        for fn in fns:
            res = fn(DATA)
            results.append(res)
            report(res)
    out("\n## Known-bad controls (each must be rejected)")
    run_controls()
    out("| bullet | control | mutation | rejected? | new exception keys | status under mutation |")
    out("|---|---|---|---|---|---|")
    for name, label, note, ok, new, st in CONTROLS:
        out(f"| {name} | {label} | {note} | {'YES' if ok else '**NO**'} | {', '.join(map(str, new)) or '-'} | {st} |")
    out("\n## Summary")
    for res in results:
        out(f"- {res.bullet} {res.title}: **{res.status()}** ({len(res.exceptions)} exception(s))")
    out(f"- controls rejected: {sum(1 for c in CONTROLS if c[3])} of {len(CONTROLS)}")
    ok = digests_ok and all(res.status() != "FAIL" for res in results) and all(c[3] for c in CONTROLS)
    if "--write-report" in sys.argv[1:]:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "static_checks_report.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(OUT) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
