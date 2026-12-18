/* Generated from DERPYBase Derpish rows by findings/metal/to_lang.py (backends.csv, lang c). Change the rows. */
typedef unsigned long long u64;
typedef int i32;
#define LANES 64

void derpish(const i32 *in_0, const u64 *valid_0, const i32 *in_1, const u64 *valid_1, const i32 *in_2, const u64 *valid_2, long n, u64 *out_yes, u64 *out_known, i32 *out_val) {
    for (long w = 0; w * LANES < n; w++) {
        long base = w * LANES; u64 ALL = n - base >= LANES ? ~0ULL : (1ULL << (n - base)) - 1;
        /* die: field */
        u64 s0_k = valid_0[w] & ALL; const i32 *s0_v = in_0 + base;
        /* first: field */
        u64 s1_k = valid_1[w] & ALL; const i32 *s1_v = in_1 + base;
        /* second: field */
        u64 s2_k = valid_2[w] & ALL; const i32 *s2_v = in_2 + base;
        /* die up: at least */
        u64 s3_k = (s0_k & ALL) & ALL;
        u64 m1 = 0; for (int i = 0; i < LANES; i++) m1 |= (u64)(s0_v[i] >= 1) << i;
        u64 s3_y = ((m1 & s0_k) & ALL) & ALL;
        /* die down: at least */
        u64 s4_k = (ALL & s0_k) & ALL;
        u64 m2 = 0; for (int i = 0; i < LANES; i++) m2 |= (u64)(6 >= s0_v[i]) << i;
        u64 s4_y = ((m2 & ALL) & s0_k) & ALL;
        /* first up: at least */
        u64 s5_k = (s1_k & ALL) & ALL;
        u64 m3 = 0; for (int i = 0; i < LANES; i++) m3 |= (u64)(s1_v[i] >= 1) << i;
        u64 s5_y = ((m3 & s1_k) & ALL) & ALL;
        /* first down: at least */
        u64 s6_k = (ALL & s1_k) & ALL;
        u64 m4 = 0; for (int i = 0; i < LANES; i++) m4 |= (u64)(10 >= s1_v[i]) << i;
        u64 s6_y = ((m4 & ALL) & s1_k) & ALL;
        /* second up: at least */
        u64 s7_k = (s2_k & ALL) & ALL;
        u64 m5 = 0; for (int i = 0; i < LANES; i++) m5 |= (u64)(s2_v[i] >= 1) << i;
        u64 s7_y = ((m5 & s2_k) & ALL) & ALL;
        /* second down: at least */
        u64 s8_k = (ALL & s2_k) & ALL;
        u64 m6 = 0; for (int i = 0; i < LANES; i++) m6 |= (u64)(10 >= s2_v[i]) << i;
        u64 s8_y = ((m6 & ALL) & s2_k) & ALL;
        /* die ok: either */
        u64 s9_k = ((s3_y & s4_k) | ((((~s3_y) & s3_k) & ALL) & s3_k)) & ALL;
        u64 s9_y = ((s3_y & s4_y) | ((((~s3_y) & s3_k) & ALL) & s3_y)) & ALL;
        /* first ok: either */
        u64 s10_k = ((s5_y & s6_k) | ((((~s5_y) & s5_k) & ALL) & s5_k)) & ALL;
        u64 s10_y = ((s5_y & s6_y) | ((((~s5_y) & s5_k) & ALL) & s5_y)) & ALL;
        /* second ok: either */
        u64 s11_k = ((s7_y & s8_k) | ((((~s7_y) & s7_k) & ALL) & s7_k)) & ALL;
        u64 s11_y = ((s7_y & s8_y) | ((((~s7_y) & s7_k) & ALL) & s7_y)) & ALL;
        /* dice ok: either */
        u64 s12_k = ((s10_y & s11_k) | ((((~s10_y) & s10_k) & ALL) & s10_k)) & ALL;
        u64 s12_y = ((s10_y & s11_y) | ((((~s10_y) & s10_k) & ALL) & s10_y)) & ALL;
        /* answer: either */
        u64 s13_k = ((s9_y & s12_k) | ((((~s9_y) & s9_k) & ALL) & s9_k)) & ALL;
        u64 s13_y = ((s9_y & s12_y) | ((((~s9_y) & s9_k) & ALL) & s9_y)) & ALL;
        out_known[w] = s13_k;
        out_yes[w] = s13_y;
    }
}
