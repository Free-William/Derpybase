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
pub unsafe extern "C" fn derpish(in_0p: *const i32, valid_0p: *const u64, in_1p: *const i32, valid_1p: *const u64, n: std::os::raw::c_long, out_yes: *mut u64, out_known: *mut u64, out_val: *mut i32) {
    let n = n as usize; let nw = (n + LANES - 1) / LANES;
    let in_0 = std::slice::from_raw_parts(in_0p, nw * LANES); let valid_0 = std::slice::from_raw_parts(valid_0p, nw); let in_1 = std::slice::from_raw_parts(in_1p, nw * LANES); let valid_1 = std::slice::from_raw_parts(valid_1p, nw);
    let out_yes = std::slice::from_raw_parts_mut(out_yes, nw); let out_known = std::slice::from_raw_parts_mut(out_known, nw); let out_val = std::slice::from_raw_parts_mut(out_val, nw * LANES);
    for w in 0..nw {
        let base = w * LANES; let ALL: u64 = if n - base >= LANES { !0u64 } else { (1u64 << (n - base)) - 1 };
        // due: field
        let s0_k: u64 = valid_0[w] & ALL; let s0_v: &[i32] = &in_0[base..base + LANES];
        // paid: field
        let s1_k: u64 = valid_1[w] & ALL; let s1_v: &[i32] = &in_1[base..base + LANES];
        // last: later of
        let s2_k: u64 = (s0_k & s1_k) & ALL;
        let mut v1 = [0i32; LANES]; for i in 0..LANES { v1[i] = if s0_v[i] > s1_v[i] { s0_v[i] } else { s1_v[i] }; }
        let s2_v: &[i32] = &v1;
        // first: earlier of
        let s3_k: u64 = (s0_k & s2_k) & ALL;
        let mut v2 = [0i32; LANES]; for i in 0..LANES { v2[i] = if s0_v[i] < s2_v[i] { s0_v[i] } else { s2_v[i] }; }
        let s3_v: &[i32] = &v2;
        // grace: day before
        let mut m3: u64 = 0; for i in 0..LANES { m3 |= (((s3_v[i]).checked_sub((1_i32)).is_some()) as u64) << i; }
        let mut m4: u64 = 0; for i in 0..LANES { m4 |= (((-719162_i32) < s3_v[i]) as u64) << i; }
        let s4_k: u64 = ((s3_k & m3) & m4) & ALL;
        let mut v5 = [0i32; LANES]; for i in 0..LANES { v5[i] = s3_v[i].wrapping_sub((1_i32)); }
        let s4_v: &[i32] = &v5;
        out_known[w] = s4_k;
        for i in 0..LANES { out_val[base + i] = s4_v[i]; }
    }
}
