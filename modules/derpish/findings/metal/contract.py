# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The determinism contract (contracts.csv) checked on every language that has its rows: the same hash bits and the
same sort order from Python, C, Rust and DuckDB, on edge values (lane edges, days, blank, emoji, right-to-left,
combining marks) and random ones. Writes contract-results.csv; exits 1 on any disagreement."""
import csv
import ctypes
import os
import random
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
PIECES = {(r["lang"], r["piece"]): r["template"] for r in csv.DictReader(open(os.path.join(HERE, "backends.csv"), encoding="utf-8"))}
M = 0xFFFFFFFF


def mix(h):
    h ^= h >> 16; h = h * 0x85EBCA6B & M; h ^= h >> 13; h = h * 0xC2B2AE35 & M; h ^= h >> 16
    return h


def hash_int(x):
    return mix(x & M)


def hash_text(s):
    h = 2166136261
    for c in s:
        h = (h ^ ord(c)) * 16777619 & M
    return mix(h)


def order(vals):
    """The contract's order: values ascending (texts by code point), ties in input order, held (None) last."""
    return sorted(range(len(vals)), key=lambda i: (vals[i] is None, vals[i] if vals[i] is not None else 0, i))


INTS = [0, 1, -1, 2147483647, -2147483648, 46341, -46341, 2147483646, 16777619, 719468, -719468, 7, -7, 20000]
TEXTS = ["", "\x00", "a\x00b", "a\x00c", "a\x00", " ", "\t\n", "\u3000", "\u200b", "café", unicodedata.normalize("NFD", "café"), "Café", "日本語", "🐸",
         "שלום", "x ", "x", "a", "A", "Ω", "ω", "zz", "e\u0301", "\U0010FFFF"]


def data(seed=5):
    rnd = random.Random(seed)
    ints = INTS + [rnd.randint(-2 ** 31, 2 ** 31 - 1) for _ in range(500)]
    texts = TEXTS + ["".join(chr(rnd.choice([rnd.randint(32, 126), rnd.randint(0xA0, 0x2FF), rnd.randint(0x4E00, 0x4E80),
                                             rnd.randint(0x1F300, 0x1F64F)])) for _ in range(rnd.randint(0, 6))) for _ in range(300)]
    sort_ints = [rnd.choice(INTS[:6] + [None]) for _ in range(400)]
    sort_texts = [rnd.choice(TEXTS + [None]) for _ in range(400)]
    return ints, texts, sort_ints, sort_texts


C_SORT = r'''
#include <stdlib.h>
#include <string.h>
/* Each entry carries its own key, so the comparators read no globals and two sorts can run at once (C53 audit
   BACK-7: the arrays were global statics). The row number breaks ties, so the order is stable. */
typedef struct { int v, i; unsigned char k; } ki;
typedef struct { const char *t; long l; int i; unsigned char k; } kt;
static int cmp_i(const void *a, const void *b) { const ki *x = a, *y = b;
    if (x->k != y->k) return x->k ? -1 : 1; if (x->k && x->v != y->v) return x->v < y->v ? -1 : 1; return x->i < y->i ? -1 : x->i > y->i; }
static int cmp_t(const void *a, const void *b) { const kt *x = a, *y = b;
    if (x->k != y->k) return x->k ? -1 : 1; if (x->k) { long m = x->l < y->l ? x->l : y->l; int c = memcmp(x->t, y->t, m);   /* by length: a NUL is a character */
        if (c) return c; if (x->l != y->l) return x->l < y->l ? -1 : 1; } return x->i < y->i ? -1 : x->i > y->i; }
void derpish_sort_int(long n, const int *v, const unsigned char *known, int *perm) {
    ki *e = malloc((n ? n : 1) * sizeof *e); for (long i = 0; i < n; i++) { e[i].v = v[i]; e[i].i = i; e[i].k = known[i]; }
    qsort(e, n, sizeof *e, cmp_i); for (long i = 0; i < n; i++) perm[i] = e[i].i; free(e); }
void derpish_sort_text(long n, const char **v, const long *len, const unsigned char *known, int *perm) {
    kt *e = malloc((n ? n : 1) * sizeof *e); for (long i = 0; i < n; i++) { e[i].t = v[i]; e[i].l = len[i]; e[i].i = i; e[i].k = known[i]; }
    qsort(e, n, sizeof *e, cmp_t); for (long i = 0; i < n; i++) perm[i] = e[i].i; free(e); }
'''
RUST_SORT = r'''
#[no_mangle] pub unsafe extern "C" fn derpish_sort_int(n: std::os::raw::c_long, v: *const i32, known: *const u8, perm: *mut i32) {
    let n = n as usize; let v = std::slice::from_raw_parts(v, n); let k = std::slice::from_raw_parts(known, n);
    let mut p: Vec<usize> = (0..n).collect(); p.sort_by_key(|&i| (k[i] == 0, if k[i] != 0 { v[i] } else { 0 }));
    for (j, i) in p.into_iter().enumerate() { *perm.add(j) = i as i32; }
}
#[no_mangle] pub unsafe extern "C" fn derpish_sort_text(n: std::os::raw::c_long, v: *const *const u8, len: *const std::os::raw::c_long, known: *const u8, perm: *mut i32) {
    let n = n as usize; let v = std::slice::from_raw_parts(v, n); let l = std::slice::from_raw_parts(len, n); let k = std::slice::from_raw_parts(known, n);
    let s: Vec<&[u8]> = (0..n).map(|i| if k[i] != 0 { std::slice::from_raw_parts(v[i], l[i] as usize) } else { &b""[..] }).collect();
    let mut p: Vec<usize> = (0..n).collect(); p.sort_by(|&a, &b| (k[a] == 0).cmp(&(k[b] == 0)).then(s[a].cmp(s[b])));
    for (j, i) in p.into_iter().enumerate() { *perm.add(j) = i as i32; }
}
'''


def native(lang, d):
    if lang == "c":
        src, so = os.path.join(d, "h.c"), os.path.join(d, "h_c.so")
        open(src, "w").write(PIECES[("c", "f_hash")] + C_SORT)
        subprocess.run(["clang", "-O2", "-shared", "-fPIC", "-o", so, src], check=True, capture_output=True)
    else:
        src, so = os.path.join(d, "h.rs"), os.path.join(d, "h_rs.so")
        open(src, "w").write(PIECES[("rust", "f_hash")] + RUST_SORT)
        subprocess.run(["rustc", "-O", "--crate-type", "cdylib", "-o", so, src], check=True, capture_output=True)
    lib = ctypes.CDLL(so)
    lib.derpish_hash_int.restype = lib.derpish_hash_text.restype = ctypes.c_uint32
    lib.derpish_hash_int.argtypes = [ctypes.c_int32]
    lib.derpish_hash_text.argtypes = [ctypes.c_char_p, ctypes.c_long]

    def sort(vals, text):
        n = len(vals)
        k = (ctypes.c_uint8 * n)(*[v is not None for v in vals])
        perm = (ctypes.c_int32 * n)()
        if text:
            bs = [(v or "").encode() for v in vals]
            arr = (ctypes.c_char_p * n)(*bs)
            lens = (ctypes.c_long * n)(*[len(b) for b in bs])
            lib.derpish_sort_text(ctypes.c_long(n), arr, lens, k, perm)
        else:
            arr = (ctypes.c_int32 * n)(*[v or 0 for v in vals])
            lib.derpish_sort_int(ctypes.c_long(n), arr, k, perm)
        return list(perm)
    return (lambda x: lib.derpish_hash_int(x)), (lambda s: lib.derpish_hash_text(s.encode(), len(s.encode()))), sort


def duck():
    import duckdb
    con = duckdb.connect()
    con.execute(PIECES[("duckdb", "f_hash")])

    def h(vals, fn, typ):
        con.execute("CREATE OR REPLACE TABLE t AS SELECT * FROM (SELECT unnest($v) AS v, generate_subscripts($v, 1) AS i)", {"v": vals})
        return [r[0] for r in con.execute("SELECT %s(CAST(v AS %s)) FROM t ORDER BY i" % (fn, typ)).fetchall()]

    def sort(vals, text):
        con.execute("CREATE OR REPLACE TABLE s AS SELECT unnest($v) AS v, generate_subscripts($v, 1) - 1 AS i", {"v": vals})
        # DuckDB's default string order is binary, which is code point order for UTF-8
        return [r[0] for r in con.execute("SELECT i FROM s ORDER BY v IS NULL, v, i").fetchall()]
    return (lambda xs: h(xs, "derpish_hash_int", "INTEGER")), (lambda xs: h(xs, "derpish_hash_text", "VARCHAR")), sort, h


def main():
    ints, texts, sort_ints, sort_texts = data()
    want = {"hash numbers": [hash_int(x) for x in ints], "hash texts": [hash_text(s) for s in texts],
            "sort numbers": order(sort_ints), "sort texts": order(sort_texts)}
    got, d = {}, tempfile.mkdtemp()
    for lang in ("c", "rust"):
        hi, ht, so = native(lang, d)
        got[lang] = {"hash numbers": [hi(x) for x in ints], "hash texts": [ht(s) for s in texts],
                     "sort numbers": so(sort_ints, False), "sort texts": so(sort_texts, True)}
    try:
        hi, ht, so, raw = duck()
        got["duckdb"] = {"hash numbers": hi(ints), "hash texts": ht(texts), "sort numbers": so(sort_ints, False), "sort texts": so(sort_texts, True)}
        held_ok = raw([None, 5], "derpish_hash_int", "INTEGER")[0] is None and raw([None, "a"], "derpish_hash_text", "VARCHAR")[0] is None
    except ImportError:
        held_ok = None
    out = []
    for lang, g in got.items():
        for check, w in want.items():
            bad = sum(a != b for a, b in zip(g[check], w)) + abs(len(g[check]) - len(w))
            out.append({"language": lang, "check": check, "cases": len(w), "disagree": bad})
    if held_ok is not None:
        out.append({"language": "duckdb", "check": "held has no hash", "cases": 2, "disagree": 0 if held_ok else 2})
    nfc, nfd = "café", unicodedata.normalize("NFD", "café")
    out.append({"language": "python", "check": "café NFC and NFD differ in 'is' and in the hash", "cases": 1,
                "disagree": 0 if (nfc != nfd and hash_text(nfc) != hash_text(nfd)) else 1})
    with open(os.path.join(HERE, "contract-results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    res = main()
    for r in res:
        print(r)
    sys.exit(1 if any(r["disagree"] for r in res) else 0)
