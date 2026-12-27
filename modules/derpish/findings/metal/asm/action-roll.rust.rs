// Generated from Derpish rows by findings/metal/to_lang.py (backends.csv, lang rust). Change the rows.
#![allow(non_snake_case, unused_parens, clippy::all)]
const LANES: usize = 64;
#[inline] fn fits_div(a: i32, b: i32) -> bool { b != 0 && a.checked_rem(b) == Some(0) && a.checked_div(b).is_some() }
#[inline] fn div_whole(a: i32, b: i32) -> i32 { if fits_div(a, b) { a / b } else { 0 } }
#[inline] fn civil_ym(z: i32) -> i32 {   // days since 1970-01-01 -> year * 12 + month - 1 (H. Hinnant's civil_from_days)
    // a day lane is a Python date (|z| < 3 million); past 2^30 is a held row's stand-in: clamped first, so no step
    // overflows or panics with overflow checks on (C53 audit BACK-2) and the lanes stay 32-bit
    let z = z.clamp(-(1 << 30), 1 << 30) + 719468; let era = (if z >= 0 { z } else { z - 146096 }) / 146097; let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153; let m = if mp < 10 { mp + 3 } else { mp - 9 }; (yoe + era * 400 + (m <= 2) as i32) * 12 + m - 1
}

#[no_mangle]
pub unsafe extern "C" fn derpish(in_0p: *const i32, valid_0p: *const u64, in_1p: *const i32, valid_1p: *const u64, in_2p: *const i32, valid_2p: *const u64, in_3p: *const i32, valid_3p: *const u64, in_4p: *const i32, valid_4p: *const u64, n: std::os::raw::c_long, out_yes: *mut u64, out_known: *mut u64, out_val: *mut i32) {
    let n = n as usize; let nw = (n + LANES - 1) / LANES;
    let in_0 = std::slice::from_raw_parts(in_0p, nw * LANES); let valid_0 = std::slice::from_raw_parts(valid_0p, nw); let in_1 = std::slice::from_raw_parts(in_1p, nw * LANES); let valid_1 = std::slice::from_raw_parts(valid_1p, nw); let in_2 = std::slice::from_raw_parts(in_2p, nw * LANES); let valid_2 = std::slice::from_raw_parts(valid_2p, nw); let in_3 = std::slice::from_raw_parts(in_3p, nw * LANES); let valid_3 = std::slice::from_raw_parts(valid_3p, nw); let in_4 = std::slice::from_raw_parts(in_4p, nw * LANES); let valid_4 = std::slice::from_raw_parts(valid_4p, nw);
    let out_yes = std::slice::from_raw_parts_mut(out_yes, nw); let out_known = std::slice::from_raw_parts_mut(out_known, nw); let out_val = std::slice::from_raw_parts_mut(out_val, nw * LANES);
    for w in 0..nw {
        let base = w * LANES; let ALL: u64 = if n - base >= LANES { !0u64 } else { (1u64 << (n - base)) - 1 };
        // die: field
        let s0_k: u64 = valid_0[w] & ALL; let s0_v: &[i32] = &in_0[base..base + LANES];
        // stat: field
        let s1_k: u64 = valid_1[w] & ALL; let s1_v: &[i32] = &in_1[base..base + LANES];
        // adds: field
        let s2_k: u64 = valid_2[w] & ALL; let s2_v: &[i32] = &in_2[base..base + LANES];
        // with stat: plus
        let mut m1: u64 = 0; for i in 0..LANES { m1 |= (((s0_v[i]).checked_add(s1_v[i]).is_some()) as u64) << i; }
        let s3_k: u64 = ((s0_k & s1_k) & m1) & ALL;
        let mut v2 = [0i32; LANES]; for i in 0..LANES { v2[i] = s0_v[i].wrapping_add(s1_v[i]); }
        let s3_v: &[i32] = &v2;
        // total: plus
        let mut m3: u64 = 0; for i in 0..LANES { m3 |= (((s3_v[i]).checked_add(s2_v[i]).is_some()) as u64) << i; }
        let s4_k: u64 = ((s3_k & s2_k) & m3) & ALL;
        let mut v4 = [0i32; LANES]; for i in 0..LANES { v4[i] = s3_v[i].wrapping_add(s2_v[i]); }
        let s4_v: &[i32] = &v4;
        // score: smaller of
        let s5_k: u64 = (s4_k & ALL) & ALL;
        let mut v5 = [0i32; LANES]; for i in 0..LANES { v5[i] = if s4_v[i] < (10_i32) { s4_v[i] } else { (10_i32) }; }
        let s5_v: &[i32] = &v5;
        // first: field
        let s6_k: u64 = valid_3[w] & ALL; let s6_v: &[i32] = &in_3[base..base + LANES];
        // second: field
        let s7_k: u64 = valid_4[w] & ALL; let s7_v: &[i32] = &in_4[base..base + LANES];
        // over first: plus
        let mut m6: u64 = 0; for i in 0..LANES { m6 |= (((s6_v[i]).checked_add((1_i32)).is_some()) as u64) << i; }
        let s8_k: u64 = ((s6_k & ALL) & m6) & ALL;
        let mut v7 = [0i32; LANES]; for i in 0..LANES { v7[i] = s6_v[i].wrapping_add((1_i32)); }
        let s8_v: &[i32] = &v7;
        // over second: plus
        let mut m8: u64 = 0; for i in 0..LANES { m8 |= (((s7_v[i]).checked_add((1_i32)).is_some()) as u64) << i; }
        let s9_k: u64 = ((s7_k & ALL) & m8) & ALL;
        let mut v9 = [0i32; LANES]; for i in 0..LANES { v9[i] = s7_v[i].wrapping_add((1_i32)); }
        let s9_v: &[i32] = &v9;
        // beats first: at least
        let s10_k: u64 = (s5_k & s8_k) & ALL;
        let mut m10: u64 = 0; for i in 0..LANES { m10 |= ((s5_v[i] >= s8_v[i]) as u64) << i; }
        let s10_y: u64 = ((m10 & s5_k) & s8_k) & ALL;
        // beats second: at least
        let s11_k: u64 = (s5_k & s9_k) & ALL;
        let mut m11: u64 = 0; for i in 0..LANES { m11 |= ((s5_v[i] >= s9_v[i]) as u64) << i; }
        let s11_y: u64 = ((m11 & s5_k) & s9_k) & ALL;
        // with first: either
        let s12_k: u64 = ((s11_y & ALL) | ((((!s11_y) & s11_k) & ALL) & ALL)) & ALL;
        let mut v12 = [0i32; LANES]; for i in 0..LANES { v12[i] = if (s11_y >> i) & 1 == 1 { (2_i32) } else { (3_i32) }; }
        let s12_v: &[i32] = &v12;
        // without first: either
        let s13_k: u64 = ((s11_y & ALL) | ((((!s11_y) & s11_k) & ALL) & ALL)) & ALL;
        let mut v13 = [0i32; LANES]; for i in 0..LANES { v13[i] = if (s11_y >> i) & 1 == 1 { (3_i32) } else { (4_i32) }; }
        let s13_v: &[i32] = &v13;
        // answer: either
        let s14_k: u64 = ((s10_y & s12_k) | ((((!s10_y) & s10_k) & ALL) & s13_k)) & ALL;
        let mut v14 = [0i32; LANES]; for i in 0..LANES { v14[i] = if (s10_y >> i) & 1 == 1 { s12_v[i] } else { s13_v[i] }; }
        let s14_v: &[i32] = &v14;
        out_known[w] = s14_k;
        for i in 0..LANES { out_val[base + i] = s14_v[i]; }
    }
}
