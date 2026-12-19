// Generated from DERPYBase Derpish rows by findings/metal/to_lang.py (backends.csv, lang rust). Change the rows.
#![allow(non_snake_case, unused_parens, clippy::all)]
const LANES: usize = 64;

#[no_mangle]
pub unsafe extern "C" fn derpish(in_0p: *const i32, valid_0p: *const u64, in_1p: *const i32, valid_1p: *const u64, in_2p: *const i32, valid_2p: *const u64, in_3p: *const i32, valid_3p: *const u64, in_4p: *const i32, valid_4p: *const u64, n: i64, out_yes: *mut u64, out_known: *mut u64, out_val: *mut i32) {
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
        let s3_k: u64 = (s0_k & s1_k) & ALL;
        let mut v1 = [0i32; LANES]; for i in 0..LANES { v1[i] = s0_v[i].wrapping_add(s1_v[i]); }
        let s3_v: &[i32] = &v1;
        // total: plus
        let s4_k: u64 = (s3_k & s2_k) & ALL;
        let mut v2 = [0i32; LANES]; for i in 0..LANES { v2[i] = s3_v[i].wrapping_add(s2_v[i]); }
        let s4_v: &[i32] = &v2;
        // score: smaller of
        let s5_k: u64 = (s4_k & ALL) & ALL;
        let mut v3 = [0i32; LANES]; for i in 0..LANES { v3[i] = if s4_v[i] < 10 { s4_v[i] } else { 10 }; }
        let s5_v: &[i32] = &v3;
        // first: field
        let s6_k: u64 = valid_3[w] & ALL; let s6_v: &[i32] = &in_3[base..base + LANES];
        // second: field
        let s7_k: u64 = valid_4[w] & ALL; let s7_v: &[i32] = &in_4[base..base + LANES];
        // over first: plus
        let s8_k: u64 = (s6_k & ALL) & ALL;
        let mut v4 = [0i32; LANES]; for i in 0..LANES { v4[i] = s6_v[i].wrapping_add(1); }
        let s8_v: &[i32] = &v4;
        // over second: plus
        let s9_k: u64 = (s7_k & ALL) & ALL;
        let mut v5 = [0i32; LANES]; for i in 0..LANES { v5[i] = s7_v[i].wrapping_add(1); }
        let s9_v: &[i32] = &v5;
        // beats first: at least
        let s10_k: u64 = (s5_k & s8_k) & ALL;
        let mut m6: u64 = 0; for i in 0..LANES { m6 |= ((s5_v[i] >= s8_v[i]) as u64) << i; }
        let s10_y: u64 = ((m6 & s5_k) & s8_k) & ALL;
        // beats second: at least
        let s11_k: u64 = (s5_k & s9_k) & ALL;
        let mut m7: u64 = 0; for i in 0..LANES { m7 |= ((s5_v[i] >= s9_v[i]) as u64) << i; }
        let s11_y: u64 = ((m7 & s5_k) & s9_k) & ALL;
        // with first: either
        let s12_k: u64 = ((s11_y & ALL) | ((((!s11_y) & s11_k) & ALL) & ALL)) & ALL;
        let mut v8 = [0i32; LANES]; for i in 0..LANES { v8[i] = if (s11_y >> i) & 1 == 1 { 1 } else { 2 }; }
        let s12_v: &[i32] = &v8;
        // without first: either
        let s13_k: u64 = ((s11_y & ALL) | ((((!s11_y) & s11_k) & ALL) & ALL)) & ALL;
        let mut v9 = [0i32; LANES]; for i in 0..LANES { v9[i] = if (s11_y >> i) & 1 == 1 { 2 } else { 3 }; }
        let s13_v: &[i32] = &v9;
        // answer: either
        let s14_k: u64 = ((s10_y & s12_k) | ((((!s10_y) & s10_k) & ALL) & s13_k)) & ALL;
        let mut v10 = [0i32; LANES]; for i in 0..LANES { v10[i] = if (s10_y >> i) & 1 == 1 { s12_v[i] } else { s13_v[i] }; }
        let s14_v: &[i32] = &v10;
        out_known[w] = s14_k;
        for i in 0..LANES { out_val[base + i] = s14_v[i]; }
    }
}
