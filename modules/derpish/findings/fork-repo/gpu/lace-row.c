/* Generated from Derpish rows by findings/metal/to_lang.py (backends.csv, lang c). Change the rows. */
typedef unsigned long long u64;
typedef int i32;
#define LANES 64
static inline int fits_add(i32 a, i32 b) { i32 o; return !__builtin_add_overflow(a, b, &o); }
static inline int fits_sub(i32 a, i32 b) { i32 o; return !__builtin_sub_overflow(a, b, &o); }
static inline int fits_mul(i32 a, i32 b) { i32 o; return !__builtin_mul_overflow(a, b, &o); }
static inline int fits_div(i32 a, i32 b) { return b != 0 && !(a == -2147483647 - 1 && b == -1) && a % b == 0; }
static inline i32 div_whole(i32 a, i32 b) { return fits_div(a, b) ? a / b : 0; }
static inline i32 civil_ym(i32 z) {   /* days since 1970-01-01 -> year * 12 + month - 1 (H. Hinnant's civil_from_days) */
    z = (i32)((unsigned)z + 719468u); i32 era = (z >= 0 ? z : z - 146096) / 146097; i32 doe = z - era * 146097;
    i32 yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; i32 doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    i32 mp = (5 * doy + 2) / 153; i32 m = mp < 10 ? mp + 3 : mp - 9; return (yoe + era * 400 + (m <= 2)) * 12 + m - 1;
}

void derpish(const i32 *in_0, const u64 *valid_0, const i32 *in_1, const u64 *valid_1, const i32 *in_2, const u64 *valid_2, const i32 *in_3, const u64 *valid_3, long n, u64 *out_yes, u64 *out_known, i32 *out_val) {
    for (long w = 0; w * LANES < n; w++) {
        long base = w * LANES; u64 ALL = n - base >= LANES ? ~0ULL : (1ULL << (n - base)) - 1;
        /* los: field */
        u64 s0_k = valid_0[w] & ALL; const i32 *s0_v = in_0 + base;
        /* acute value: field */
        u64 s1_k = valid_1[w] & ALL; const i32 *s1_v = in_1 + base;
        /* acute number: plus */
        u64 m1 = 0; for (int i = 0; i < LANES; i++) m1 |= (u64)(fits_add(s1_v[i], ((i32)0LL))) << i;
        u64 s2_k = ((s1_k & ALL) & m1) & ALL;
        i32 v2[LANES]; for (int i = 0; i < LANES; i++) v2[i] = (i32)((unsigned)s1_v[i] + (unsigned)((i32)0LL));
        i32 *s2_v = v2;
        /* acute zero: is */
        u64 s3_k = ((s2_k & ALL) | ((0 | s2_k) & (0 | ALL))) & ALL;
        u64 m3 = 0; for (int i = 0; i < LANES; i++) m3 |= (u64)(s2_v[i] == ((i32)0LL)) << i;
        u64 s3_y = (((m3 & s2_k) & ALL) | ((0 & 0) & ALL)) & ALL;
        /* acute: not */
        u64 s4_k = s3_k & ALL;
        u64 s4_y = (((~s3_y) & s3_k) & ALL) & ALL;
        /* charlson: field */
        u64 s5_k = valid_2[w] & ALL; const i32 *s5_v = in_2 + base;
        /* ed6: field */
        u64 s6_k = valid_3[w] & ALL; const i32 *s6_v = in_3 + base;
        /* test: at least */
        u64 s7_k = (s0_k & ALL) & ALL;
        u64 m4 = 0; for (int i = 0; i < LANES; i++) m4 |= (u64)(s0_v[i] >= ((i32)1LL)) << i;
        u64 s7_y = ((m4 & s0_k) & ALL) & ALL;
        /* test 2: not */
        u64 s8_k = s7_k & ALL;
        u64 s8_y = (((~s7_y) & s7_k) & ALL) & ALL;
        /* test 3: at least */
        u64 s9_k = (ALL & s0_k) & ALL;
        u64 m5 = 0; for (int i = 0; i < LANES; i++) m5 |= (u64)(((i32)3LL) >= s0_v[i]) << i;
        u64 s9_y = ((m5 & ALL) & s0_k) & ALL;
        /* test 4: at least */
        u64 s10_k = (ALL & s0_k) & ALL;
        u64 m6 = 0; for (int i = 0; i < LANES; i++) m6 |= (u64)(((i32)6LL) >= s0_v[i]) << i;
        u64 s10_y = ((m6 & ALL) & s0_k) & ALL;
        /* test 5: at least */
        u64 s11_k = (ALL & s0_k) & ALL;
        u64 m7 = 0; for (int i = 0; i < LANES; i++) m7 |= (u64)(((i32)13LL) >= s0_v[i]) << i;
        u64 s11_y = ((m7 & ALL) & s0_k) & ALL;
        /* v: either */
        u64 s12_k = ((s11_y & ALL) | ((((~s11_y) & s11_k) & ALL) & ALL)) & ALL;
        i32 v8[LANES]; for (int i = 0; i < LANES; i++) v8[i] = (s11_y >> i & 1) ? ((i32)5LL) : ((i32)7LL);
        i32 *s12_v = v8;
        /* v 2: either */
        u64 s13_k = ((s10_y & ALL) | ((((~s10_y) & s10_k) & ALL) & s12_k)) & ALL;
        i32 v9[LANES]; for (int i = 0; i < LANES; i++) v9[i] = (s10_y >> i & 1) ? ((i32)4LL) : s12_v[i];
        i32 *s13_v = v9;
        /* v 3: either */
        u64 s14_k = ((s9_y & s0_k) | ((((~s9_y) & s9_k) & ALL) & s13_k)) & ALL;
        i32 v10[LANES]; for (int i = 0; i < LANES; i++) v10[i] = (s9_y >> i & 1) ? s0_v[i] : s13_v[i];
        i32 *s14_v = v10;
        /* l: either */
        u64 s15_k = ((s8_y & ALL) | ((((~s8_y) & s8_k) & ALL) & s14_k)) & ALL;
        i32 v11[LANES]; for (int i = 0; i < LANES; i++) v11[i] = (s8_y >> i & 1) ? ((i32)0LL) : s14_v[i];
        i32 *s15_v = v11;
        /* test 6: at least */
        u64 s16_k = (s5_k & ALL) & ALL;
        u64 m12 = 0; for (int i = 0; i < LANES; i++) m12 |= (u64)(s5_v[i] >= ((i32)4LL)) << i;
        u64 s16_y = ((m12 & s5_k) & ALL) & ALL;
        /* test 7: not */
        u64 s17_k = s16_k & ALL;
        u64 s17_y = (((~s16_y) & s16_k) & ALL) & ALL;
        /* c: either */
        u64 s18_k = ((s17_y & s5_k) | ((((~s17_y) & s17_k) & ALL) & ALL)) & ALL;
        i32 v13[LANES]; for (int i = 0; i < LANES; i++) v13[i] = (s17_y >> i & 1) ? s5_v[i] : ((i32)5LL);
        i32 *s18_v = v13;
        /* v 4: either */
        u64 s19_k = ((s4_y & ALL) | ((((~s4_y) & s4_k) & ALL) & ALL)) & ALL;
        i32 v14[LANES]; for (int i = 0; i < LANES; i++) v14[i] = (s4_y >> i & 1) ? ((i32)3LL) : ((i32)0LL);
        i32 *s19_v = v14;
        /* v 5: plus */
        u64 m15 = 0; for (int i = 0; i < LANES; i++) m15 |= (u64)(fits_add(s15_v[i], s19_v[i])) << i;
        u64 s20_k = ((s15_k & s19_k) & m15) & ALL;
        i32 v16[LANES]; for (int i = 0; i < LANES; i++) v16[i] = (i32)((unsigned)s15_v[i] + (unsigned)s19_v[i]);
        i32 *s20_v = v16;
        /* v 6: plus */
        u64 m17 = 0; for (int i = 0; i < LANES; i++) m17 |= (u64)(fits_add(s20_v[i], s18_v[i])) << i;
        u64 s21_k = ((s20_k & s18_k) & m17) & ALL;
        i32 v18[LANES]; for (int i = 0; i < LANES; i++) v18[i] = (i32)((unsigned)s20_v[i] + (unsigned)s18_v[i]);
        i32 *s21_v = v18;
        /* v 7: smaller of */
        u64 s22_k = (s6_k & ALL) & ALL;
        i32 v19[LANES]; for (int i = 0; i < LANES; i++) v19[i] = s6_v[i] < ((i32)4LL) ? s6_v[i] : ((i32)4LL);
        i32 *s22_v = v19;
        /* v 8: plus */
        u64 m20 = 0; for (int i = 0; i < LANES; i++) m20 |= (u64)(fits_add(s21_v[i], s22_v[i])) << i;
        u64 s23_k = ((s21_k & s22_k) & m20) & ALL;
        i32 v21[LANES]; for (int i = 0; i < LANES; i++) v21[i] = (i32)((unsigned)s21_v[i] + (unsigned)s22_v[i]);
        i32 *s23_v = v21;
        out_known[w] = s23_k;
        for (int i = 0; i < LANES; i++) out_val[base + i] = s23_v[i];
    }
}
