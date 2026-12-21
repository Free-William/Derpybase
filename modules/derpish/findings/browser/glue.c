/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The only hand-written code in the browser fork's WebAssembly module. Every Derpish program and the tally
   come from rows (programs.csv, steps.csv, ../metal/backends.csv). These four helpers do what Studio's
   cross-filter needs and Derpish has no word for yet: "the ones where" (a pending High word) would cover
   sel_plane (plane ANDs and ORs are done in the page on 32-bit words), and a dictionary word would cover dense_keys. Each one is a candidate row. */
typedef unsigned long long u64;
typedef int i32;

/* a month lane -> small dense pile numbers: 0..K-1 inside the window, K for a known month outside it,
   K+1 for a held month. (A dictionary step, as column stores do.) */
void dense_keys(long n, const i32 *val, const u64 *known, i32 lo, i32 K, i32 *out) {
    for (long i = 0; i < n; i++) {
        int k = known[i >> 6] >> (i & 63) & 1;
        i32 d = val[i] - lo;
        out[i] = !k ? K + 1 : (d >= 0 && d < K) ? d : K;
    }
}

/* a yes plane from a pile lane and a table of picked piles (1 = picked) */
void sel_plane(long n, const i32 *pile, const unsigned char *picked, u64 *out) {
    long nw = (n + 63) / 64;
    for (long w = 0; w < nw; w++) {
        u64 m = 0;
        long base = w * 64;
        for (int i = 0; i < 64; i++) {
            long r = base + i;
            m |= (u64)(r < n && picked[pile[r < n ? r : 0]]) << i;
        }
        out[w] = m;
    }
}

/* one byte a row for drawing: 0 filtered out, 1 yes, 2 no, 3 held */
void state_bytes(long n, const u64 *yes, const u64 *known, const u64 *shown, unsigned char *out) {
    for (long i = 0; i < n; i++) {
        long w = i >> 6; int b = i & 63;
        int s = shown[w] >> b & 1, k = known[w] >> b & 1, y = yes[w] >> b & 1;
        out[i] = !s ? 0 : !k ? 3 : y ? 1 : 2;
    }
}

/* the same four states as a lane, so one r_tally pass with key = state counts every state of every pile
   (fork option keyed-tally: one pass in place of three plane ANDs and three tallies) */
void state_lane(long n, const u64 *yes, const u64 *known, const u64 *shown, i32 *out) {
    for (long i = 0; i < n; i++) {
        long w = i >> 6; int b = i & 63;
        int s = shown[w] >> b & 1, k = known[w] >> b & 1, y = yes[w] >> b & 1;
        out[i] = !s ? 0 : !k ? 3 : y ? 1 : 2;
    }
}
