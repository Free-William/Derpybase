/* Generated from DERPYBase Derpish rows by findings/metal/to_lang.py (backends.csv, lang c). Change the rows. */
typedef unsigned long long u64;
typedef int i32;
#define LANES 64

void derpish(const i32 *in_0, const u64 *valid_0, const i32 *in_1, const u64 *valid_1, const i32 *in_2, const u64 *valid_2, const i32 *in_3, const u64 *valid_3, const i32 *in_4, const u64 *valid_4, long n, u64 *out_yes, u64 *out_known, i32 *out_val) {
    for (long w = 0; w * LANES < n; w++) {
        long base = w * LANES; u64 ALL = n - base >= LANES ? ~0ULL : (1ULL << (n - base)) - 1;
        /* die: field */
        u64 s0_k = valid_0[w] & ALL; const i32 *s0_v = in_0 + base;
        /* stat: field */
        u64 s1_k = valid_1[w] & ALL; const i32 *s1_v = in_1 + base;
        /* adds: field */
        u64 s2_k = valid_2[w] & ALL; const i32 *s2_v = in_2 + base;
        /* with stat: plus */
        u64 m1 = 0; for (int i = 0; i < LANES; i++) { i32 o; m1 |= (u64)!__builtin_add_overflow(s0_v[i], s1_v[i], &o) << i; }
        u64 s3_k = ((s0_k & s1_k) & m1) & ALL;
        i32 v2[LANES]; for (int i = 0; i < LANES; i++) v2[i] = s0_v[i] + s1_v[i];
        i32 *s3_v = v2;
        /* total: plus */
        u64 m3 = 0; for (int i = 0; i < LANES; i++) { i32 o; m3 |= (u64)!__builtin_add_overflow(s3_v[i], s2_v[i], &o) << i; }
        u64 s4_k = ((s3_k & s2_k) & m3) & ALL;
        i32 v4[LANES]; for (int i = 0; i < LANES; i++) v4[i] = s3_v[i] + s2_v[i];
        i32 *s4_v = v4;
        /* score: smaller of */
        u64 s5_k = (s4_k & ALL) & ALL;
        i32 v5[LANES]; for (int i = 0; i < LANES; i++) v5[i] = s4_v[i] < 10 ? s4_v[i] : 10;
        i32 *s5_v = v5;
        /* first: field */
        u64 s6_k = valid_3[w] & ALL; const i32 *s6_v = in_3 + base;
        /* second: field */
        u64 s7_k = valid_4[w] & ALL; const i32 *s7_v = in_4 + base;
        /* over first: plus */
        u64 m6 = 0; for (int i = 0; i < LANES; i++) { i32 o; m6 |= (u64)!__builtin_add_overflow(s6_v[i], 1, &o) << i; }
        u64 s8_k = ((s6_k & ALL) & m6) & ALL;
        i32 v7[LANES]; for (int i = 0; i < LANES; i++) v7[i] = s6_v[i] + 1;
        i32 *s8_v = v7;
        /* over second: plus */
        u64 m8 = 0; for (int i = 0; i < LANES; i++) { i32 o; m8 |= (u64)!__builtin_add_overflow(s7_v[i], 1, &o) << i; }
        u64 s9_k = ((s7_k & ALL) & m8) & ALL;
        i32 v9[LANES]; for (int i = 0; i < LANES; i++) v9[i] = s7_v[i] + 1;
        i32 *s9_v = v9;
        /* beats first: at least */
        u64 s10_k = (s5_k & s8_k) & ALL;
        u64 m10 = 0; for (int i = 0; i < LANES; i++) m10 |= (u64)(s5_v[i] >= s8_v[i]) << i;
        u64 s10_y = ((m10 & s5_k) & s8_k) & ALL;
        /* beats second: at least */
        u64 s11_k = (s5_k & s9_k) & ALL;
        u64 m11 = 0; for (int i = 0; i < LANES; i++) m11 |= (u64)(s5_v[i] >= s9_v[i]) << i;
        u64 s11_y = ((m11 & s5_k) & s9_k) & ALL;
        /* with first: either */
        u64 s12_k = ((s11_y & ALL) | ((((~s11_y) & s11_k) & ALL) & ALL)) & ALL;
        i32 v12[LANES]; for (int i = 0; i < LANES; i++) v12[i] = (s11_y >> i & 1) ? 1 : 2;
        i32 *s12_v = v12;
        /* without first: either */
        u64 s13_k = ((s11_y & ALL) | ((((~s11_y) & s11_k) & ALL) & ALL)) & ALL;
        i32 v13[LANES]; for (int i = 0; i < LANES; i++) v13[i] = (s11_y >> i & 1) ? 2 : 3;
        i32 *s13_v = v13;
        /* answer: either */
        u64 s14_k = ((s10_y & s12_k) | ((((~s10_y) & s10_k) & ALL) & s13_k)) & ALL;
        i32 v14[LANES]; for (int i = 0; i < LANES; i++) v14[i] = (s10_y >> i & 1) ? s12_v[i] : s13_v[i];
        i32 *s14_v = v14;
        out_known[w] = s14_k;
        for (int i = 0; i < LANES; i++) out_val[base + i] = s14_v[i];
    }
}
