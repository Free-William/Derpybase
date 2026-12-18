/* Generated from DERPYBase Derpish rows by findings/metal/to_lang.py (backends.csv, lang c). Change the rows. */
typedef unsigned long long u64;
typedef int i32;
#define LANES 64

void derpish(const i32 *in_0, const u64 *valid_0, long n, u64 *out_yes, u64 *out_known, i32 *out_val) {
    for (long w = 0; w * LANES < n; w++) {
        long base = w * LANES; u64 ALL = n - base >= LANES ? ~0ULL : (1ULL << (n - base)) - 1;
        /* answer: is one of */
        u64 s0_k = ALL & ALL;
        u64 m1 = 0; for (int i = 0; i < LANES; i++) m1 |= (u64)(((in_0[base + i] == 1) | (in_0[base + i] == 2)) != 0) << i;
        u64 s0_y = (m1 & valid_0[w]) & ALL;
        out_known[w] = s0_k;
        out_yes[w] = s0_y;
    }
}
