# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""One Studio dashboard on Derpish's WebAssembly back end, with a million rows, in a real browser tab (fork
studio-wasm-million; Will 2026-12-18 21:10Z: "there's a lot to explore there").

Builds site/ from rows:
  derpish.wasm   every program in programs.csv + steps.csv, lowered by ../metal (lower.py, to_lang.py with the
                 c rows of backends.csv), the r_tally pile row from backends.csv, and glue.c; clang --target=wasm32
                 -O3 -msimd128, as the metal fork's wasm target.
  bills.bin(.gz) N invented bills (synthetic, with the busters in busters.csv planted on purpose; how we make
                 synthetic data: docs/33-how-we-make-synthetic-data.md), as Derpish lanes: int32 values + known bits.
  bills.wasm     the same bytes as a module's memory (for hosts that serve only known types)
  expect.bin     the Derpish interpreter's answers for the first S rows of every program, so the page checks
                 its own WebAssembly answers against the interpreter in the tab.
  manifest.json  programs with their lowered inputs, columns, busters and dashboard.csv, for the page.
  index.html     page.html with tokens.csv colours and the shared feel engine inlined.

Usage: python build.py [--rows 1000000] [--check 20000] [--out site]
Needs clang with the wasm32 target and wasm-ld, numpy, and the metal fork's Python (../metal)."""
import argparse
import csv
import datetime as dt
import gzip
import json
import os
import shutil
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
METAL = os.path.join(os.path.dirname(HERE), "metal")
sys.path.insert(0, METAL)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import to_lang  # noqa: E402

dl = lower.dl
SCOPE = "metal/browser"
COLUMNS = ["due", "paid", "visits", "cents a visit", "members", "note"]   # data columns, in bills.bin order
SCENARIO = {"raise": 0, "big line": 50000}   # scenario lanes the sliders fill (start values)
FIRST_DAY = dt.date(2023, 1, 1)


def rows_of(name):
    return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))


def language():
    T = dl.Language()
    for r in rows_of("programs.csv"):
        T.programs[(r["program"], r["scope"])] = r
    for r in rows_of("steps.csv"):
        T.steps.setdefault((r["program"], r["scope"]), []).append(r)
    return T


def programs():
    return [r["program"] for r in rows_of("programs.csv")]


def slug(p):
    return "k_" + "".join(c if c.isalnum() else "_" for c in p)


# ---- data -------------------------------------------------------------------------------------------------

def bills(n, seed=18):
    """N bills as Derpish lanes {col: (int32 values, bool known)} plus a buster id per row (0 = plain).
    Each buster in busters.csv takes its share of rows; the page names them."""
    rng = np.random.default_rng(seed)
    busters = rows_of("busters.csv")
    tag = np.zeros(n, np.uint8)
    u = rng.random(n)
    edge = 0.0
    for b in busters:
        share = float(b["share"])
        tag[(u >= edge) & (u < edge + share)] = int(b["id"][1:])
        edge += share
    first = lower.day_number(FIRST_DAY)
    due = first + rng.integers(0, 4 * 365, n)
    lag = np.where(rng.random(n) < 0.74, -np.minimum(rng.geometric(0.18, n) - 1, 40),   # most pay on or a little before the day
                   np.minimum(1 + rng.exponential(18, n).astype(np.int64), 140))       # the late tail thins out
    paid = due + lag
    visits = rng.integers(1, 41, n)
    cents = rng.integers(5, 901, n) * 100
    members = rng.integers(1, 9, n)
    note = rng.choice(np.array([1, 1, 1, 2, 3], np.int32), n)   # 1 = blank (lower.Words.BLANK), 2 late fee, 3 paid in person
    known = {c: np.ones(n, bool) for c in COLUMNS}
    t = lambda i: tag == i
    known["paid"][t(1)] = False                         # B1 never paid (yet)
    known["due"][t(2)] = False                          # B2 no due day
    paid[t(3)] = paid[t(3)] - 99 * 365                  # B3 year typo: paid in the 1920s
    paid[t(4)] = lower.day_number(dt.date(2099, 1, 1)) + rng.integers(0, 300, t(4).sum())   # B4 far future
    paid[t(5)] = due[t(5)] - rng.integers(1, 60, t(5).sum())    # B5 paid before it was due
    members[t(6)] = 0                                   # B6 zero members
    members[t(7)] = -2                                  # B7 negative members (a reversal coded as a count)
    visits[t(8)] = visits[t(8)] * 100000                # B8 visits in the wrong unit: products past 32 bits
    cents[t(9)] = -cents[t(9)]                          # B9 refunds as negative cents
    note[t(10)] = 1                                     # B10 spaces-only note (blank code) ...
    known["note"][t(11)] = False                        # B11 ... and no note at all
    note[t(11)] = 0   # D07: invalid + nonzero means held, not missing. Copy both lanes into B13 below.
    paid[t(12)] = due[t(12)]                            # B12 paid on the due day itself
    cols = {"due": due, "paid": paid, "visits": visits, "cents a visit": cents, "members": members, "note": note}
    dup = np.flatnonzero(t(13))                         # B13 exact duplicate of the row before (no identity key)
    dup = dup[dup > 0]
    for c in COLUMNS:
        cols[c][dup] = cols[c][dup - 1]
        known[c][dup] = known[c][dup - 1]
    return {c: (cols[c].astype(np.int32), known[c]) for c in COLUMNS}, tag


def as_dicts(data, tag, idx, scenario):
    """Rows as the interpreter reads them: days as dates, codes as texts, missing as None."""
    text = {1: "", 2: "late fee", 3: "paid in person"}
    out = []
    for i in idx:
        r = {}
        for c in COLUMNS:
            v, k = data[c]
            v = int(v[i])
            r[c] = None if not k[i] else (lower.EPOCH + dt.timedelta(days=v) if c in ("due", "paid")
                                          else text[v] if c == "note" else v)
        if tag[i] == 10:
            r["note"] = "   "   # B10: spaces-only, which the interpreter must read as blank
        r.update(scenario)
        out.append(r)
    return out


def plane(ok):
    n = len(ok)
    nw = (n + 63) // 64
    b = np.zeros(nw * 64, np.uint8)
    b[:n] = ok
    return np.packbits(b.reshape(nw, 64)[:, ::-1], axis=1).view(">u8").astype("<u8").ravel()


def write_bills(path, data, tag):
    """header: magic DRPB, n, column count; then per column: int32 values (padded to 64) and known bits;
    then one buster byte per row."""
    n = len(tag)
    nw = (n + 63) // 64
    with open(path, "wb") as f:
        f.write(b"DRPB" + struct.pack("<ii", n, len(COLUMNS)))
        for c in COLUMNS:
            v, k = data[c]
            pad = np.zeros(nw * 64, np.int32)
            pad[:n] = v
            f.write(pad.tobytes())
            f.write(plane(k).tobytes())
        f.write(tag.tobytes())


# ---- the program ------------------------------------------------------------------------------------------

def lowered(T):
    return {p: lower.Program(T, p, SCOPE, "bill") for p in programs()}


def wasm_source(progs):
    srcs = [to_lang.Writer(prog, slug(p), "c").source() for p, prog in progs.items()]
    head, first = srcs[0].split("\nvoid ", 1)
    body = ["void " + first] + ["void " + s.split("\nvoid ", 1)[1] for s in srcs[1:]]
    tally = to_lang.templates()["c"]["r_tally"]
    glue = open(os.path.join(HERE, "glue.c"), encoding="utf-8").read()
    glue = glue[glue.index("*/") + 2:].replace("typedef unsigned long long u64;\ntypedef int i32;\n", "")
    alloc = ("extern unsigned char __heap_base;\nstatic unsigned long top;\n"
             "void *grab(unsigned long size) { if (!top) top = ((unsigned long)&__heap_base + 63) & ~63UL;"
             " void *p = (void *)top; top = (top + size + 63) & ~63UL;"
             " unsigned long need = top >> 16, have = __builtin_wasm_memory_size(0);"
             " if (need >= have) __builtin_wasm_memory_grow(0, need - have + 1); return p; }\n")
    return head + "\n" + "\n".join(body) + "\n" + tally + "\n" + glue + "\n" + alloc


def build_wasm(progs, out):
    src = wasm_source(progs)
    c = os.path.join(out, "derpish.c")
    open(c, "w", encoding="utf-8").write(src)
    exports = [slug(p) for p in progs] + ["derpish_tally", "dense_keys", "sel_plane", "state_bytes", "state_lane", "grab"]
    flags = ["--target=wasm32", "-O3", "-msimd128", "-nostdlib", "-ffreestanding"]
    subprocess.run(["clang", *flags, "-Wl,--no-entry", "-Wl,--growable-table", "-Wl,--initial-memory=1048576",
                    "-Wl,--max-memory=4294967296"] + ["-Wl,--export=" + e for e in exports] +
                   ["-o", os.path.join(out, "derpish.wasm"), c], check=True, capture_output=True)
    return exports


# ---- the interpreter's answers ----------------------------------------------------------------------------

def expect(T, progs, data, tag, s):
    """per program: state (0 no, 1 yes, 2 held, 3 a value, 4/5 held by the interpreter but no/yes by the word's own rule) and an int32 value, for rows 0..s-1."""
    dicts = as_dicts(data, tag, range(s), SCENARIO)
    out = {}
    for p, prog in progs.items():
        st = np.zeros(s, np.uint8)
        val = np.zeros(s, np.float64)
        for i, r in enumerate(dicts):
            a = bits.interpreter(T, p, SCOPE, "bill", r)
            if a == "held":
                st[i] = 2
                own = own_rule(T, p, r)
                if own is not None and own != "held":
                    st[i] = 4 + int(own)   # 4 own rule no, 5 own rule yes: the word decides where the interpreter raised
            elif isinstance(a, bool):
                st[i] = int(a)
            else:
                st[i] = 3
                if isinstance(a, str):   # a month "YYYY-MM" back to its lane form
                    y, m = a.split("-")
                    a = int(y) * 12 + int(m) - 1
                val[i] = a
        out[p] = (st, val)
    return out


def own_rule(T, program, r):
    """'any of' by its own rule (PR 524): a known yes on either side decides even when the other side is held.
    Keep the separate count for older interpreters that raised on a missing day before PR 525."""
    if program != "on time or noted":
        return None
    on_time = bits.interpreter(T, "paid on time", SCOPE, "bill", r)
    noted = bool((r["note"] or "").strip())
    return True if (on_time is True or noted) else (False if on_time is False else "held")


def write_expect(path, exp, order):
    """per program in manifest order: s state bytes, then s float64 values (fractions stay fractions)."""
    with open(path, "wb") as f:
        for p in order:
            st, val = exp[p]
            f.write(st.tobytes())
            f.write(val.astype("<f8").tobytes())


def leb(n):
    out = bytearray()
    while True:
        byte, n = n & 0x7F, n >> 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def as_wasm(data):
    """The bytes as a WebAssembly module whose exported memory starts with them (one data segment). Hosts that
    serve only known file types (claude.ai artifacts) serve .wasm, and instantiating it puts the rows straight
    into memory."""
    pages = (len(data) + 65535) // 65536
    sec = lambda i, body: bytes([i]) + leb(len(body)) + body
    mem = sec(5, b"\x01\x00" + leb(pages))
    exp = sec(7, b"\x01" + leb(6) + b"memory" + b"\x02\x00")
    seg = b"\x00\x41\x00\x0b" + leb(len(data)) + data
    return b"\x00asm\x01\x00\x00\x00" + mem + exp + sec(11, b"\x01" + seg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=1_000_000)
    ap.add_argument("--check", type=int, default=20_000)
    ap.add_argument("--out", default=os.path.join(HERE, "site"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    T = language()
    progs = lowered(T)
    exports = build_wasm(progs, a.out)
    data, tag = bills(a.rows)
    write_bills(os.path.join(a.out, "bills.bin"), data, tag)
    raw = open(os.path.join(a.out, "bills.bin"), "rb").read()
    open(os.path.join(a.out, "bills.bin.gz"), "wb").write(gzip.compress(raw, 6))
    open(os.path.join(a.out, "bills.wasm"), "wb").write(as_wasm(raw))
    s = min(a.check, a.rows)
    write_expect(os.path.join(a.out, "expect.bin"), expect(T, progs, data, tag, s), list(progs))
    open(os.path.join(a.out, "expect.wasm"), "wb").write(as_wasm(open(os.path.join(a.out, "expect.bin"), "rb").read()))
    manifest = {
        "rows": a.rows, "check": s, "columns": COLUMNS, "scenario": SCENARIO,
        "first_month": FIRST_DAY.year * 12 + FIRST_DAY.month - 1, "months": 48,
        "programs": [{"program": p, "export": slug(p), "inputs": prog.inputs, "gives": prog.answer,
                      "kind": [x for x in prog.steps if x["name"] == prog.answer][0]["kind"],
                      "allow_lane_edge": T.programs[(p, SCOPE)]["allow_lane_edge"] == "yes",
                      "says": T.programs[(p, SCOPE)]["says"], "about": T.programs[(p, SCOPE)]["about"],
                      "steps": [{"name": r["name"], "word": r["word"], "args": r["args"]}
                                for r in T.steps[(p, SCOPE)]]}
                     for p, prog in progs.items()],
        "busters": rows_of("busters.csv"), "dashboard": rows_of("dashboard.csv"), "ux": rows_of("ux.csv"), "rounds": rows_of("rounds.csv"),
        "exports": exports, "bytes": {"bills.bin": len(raw),
                                      "bills.bin.gz": os.path.getsize(os.path.join(a.out, "bills.bin.gz")),
                                      "derpish.wasm": os.path.getsize(os.path.join(a.out, "derpish.wasm")),
                                      "bills.wasm": os.path.getsize(os.path.join(a.out, "bills.wasm"))},
    }
    json.dump(manifest, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)
    open(os.path.join(a.out, "index.html"), "w", encoding="utf-8").write(page())
    print(json.dumps(manifest["bytes"]))


def page():
    """page.html with the two takes' colours from tokens.csv and the shared feel engine inlined (an artifact is one
    page, so shared files travel inside it)"""
    html = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()
    css = {}
    for r in rows_of("tokens.csv"):
        css.setdefault(r["take"], []).append("--%s:%s;" % (r["var"], r["value"]))
    tokens = ":root { %s }\nbody.takeB { %s }" % (" ".join(css["A"]), " ".join(css["B"]))
    html = html.replace("/*TOKENS: build.py writes the two takes' colours here from tokens.csv */", tokens)
    feel = os.path.join(HERE, "..", "..", "..", "..", "semantic-layer", "ux", "feel")
    inline = "<style>%s</style>\n<script>%s</script>" % (open(os.path.join(feel, "feel.css"), encoding="utf-8").read(),
                                                          open(os.path.join(feel, "feel.js"), encoding="utf-8").read())
    a = html.index("<!--FEEL:")
    return html[:a] + inline + html[html.index("-->", a) + 3:]


if __name__ == "__main__":
    main()
