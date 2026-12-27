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
pub unsafe extern "C" fn derpish(in_0p: *const i32, valid_0p: *const u64, in_1p: *const i32, valid_1p: *const u64, in_2p: *const i32, valid_2p: *const u64, n: std::os::raw::c_long, out_yes: *mut u64, out_known: *mut u64, out_val: *mut i32) {
    let n = n as usize; let nw = (n + LANES - 1) / LANES;
    let in_0 = std::slice::from_raw_parts(in_0p, nw * LANES); let valid_0 = std::slice::from_raw_parts(valid_0p, nw); let in_1 = std::slice::from_raw_parts(in_1p, nw * LANES); let valid_1 = std::slice::from_raw_parts(valid_1p, nw); let in_2 = std::slice::from_raw_parts(in_2p, nw * LANES); let valid_2 = std::slice::from_raw_parts(valid_2p, nw);
    let out_yes = std::slice::from_raw_parts_mut(out_yes, nw); let out_known = std::slice::from_raw_parts_mut(out_known, nw); let out_val = std::slice::from_raw_parts_mut(out_val, nw * LANES);
    for w in 0..nw {
        let base = w * LANES; let ALL: u64 = if n - base >= LANES { !0u64 } else { (1u64 << (n - base)) - 1 };
        // die: field
        let s0_k: u64 = valid_0[w] & ALL; let s0_v: &[i32] = &in_0[base..base + LANES];
        // first: field
        let s1_k: u64 = valid_1[w] & ALL; let s1_v: &[i32] = &in_1[base..base + LANES];
        // second: field
        let s2_k: u64 = valid_2[w] & ALL; let s2_v: &[i32] = &in_2[base..base + LANES];
        // die up: at least
        let s3_k: u64 = (s0_k & ALL) & ALL;
        let mut m1: u64 = 0; for i in 0..LANES { m1 |= ((s0_v[i] >= (1_i32)) as u64) << i; }
        let s3_y: u64 = ((m1 & s0_k) & ALL) & ALL;
        // die down: at least
        let s4_k: u64 = (ALL & s0_k) & ALL;
        let mut m2: u64 = 0; for i in 0..LANES { m2 |= (((6_i32) >= s0_v[i]) as u64) << i; }
        let s4_y: u64 = ((m2 & ALL) & s0_k) & ALL;
        // first up: at least
        let s5_k: u64 = (s1_k & ALL) & ALL;
        let mut m3: u64 = 0; for i in 0..LANES { m3 |= ((s1_v[i] >= (1_i32)) as u64) << i; }
        let s5_y: u64 = ((m3 & s1_k) & ALL) & ALL;
        // first down: at least
        let s6_k: u64 = (ALL & s1_k) & ALL;
        let mut m4: u64 = 0; for i in 0..LANES { m4 |= (((10_i32) >= s1_v[i]) as u64) << i; }
        let s6_y: u64 = ((m4 & ALL) & s1_k) & ALL;
        // second up: at least
        let s7_k: u64 = (s2_k & ALL) & ALL;
        let mut m5: u64 = 0; for i in 0..LANES { m5 |= ((s2_v[i] >= (1_i32)) as u64) << i; }
        let s7_y: u64 = ((m5 & s2_k) & ALL) & ALL;
        // second down: at least
        let s8_k: u64 = (ALL & s2_k) & ALL;
        let mut m6: u64 = 0; for i in 0..LANES { m6 |= (((10_i32) >= s2_v[i]) as u64) << i; }
        let s8_y: u64 = ((m6 & ALL) & s2_k) & ALL;
        // die ok: either
        let s9_k: u64 = ((s3_y & s4_k) | ((((!s3_y) & s3_k) & ALL) & s3_k)) & ALL;
        let s9_y: u64 = ((s3_y & s4_y) | ((((!s3_y) & s3_k) & ALL) & s3_y)) & ALL;
        // first ok: either
        let s10_k: u64 = ((s5_y & s6_k) | ((((!s5_y) & s5_k) & ALL) & s5_k)) & ALL;
        let s10_y: u64 = ((s5_y & s6_y) | ((((!s5_y) & s5_k) & ALL) & s5_y)) & ALL;
        // second ok: either
        let s11_k: u64 = ((s7_y & s8_k) | ((((!s7_y) & s7_k) & ALL) & s7_k)) & ALL;
        let s11_y: u64 = ((s7_y & s8_y) | ((((!s7_y) & s7_k) & ALL) & s7_y)) & ALL;
        // dice ok: either
        let s12_k: u64 = ((s10_y & s11_k) | ((((!s10_y) & s10_k) & ALL) & s10_k)) & ALL;
        let s12_y: u64 = ((s10_y & s11_y) | ((((!s10_y) & s10_k) & ALL) & s10_y)) & ALL;
        // answer: either
        let s13_k: u64 = ((s9_y & s12_k) | ((((!s9_y) & s9_k) & ALL) & s9_k)) & ALL;
        let s13_y: u64 = ((s9_y & s12_y) | ((((!s9_y) & s9_k) & ALL) & s9_y)) & ALL;
        out_known[w] = s13_k;
        out_yes[w] = s13_y;
    }
}
