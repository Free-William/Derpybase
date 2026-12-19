// Generated from DERPYBase Derpish rows by findings/metal/to_lang.py (backends.csv, lang rust). Change the rows.
#![allow(non_snake_case, unused_parens, clippy::all)]
const LANES: usize = 64;

#[no_mangle]
pub unsafe extern "C" fn derpish(in_0p: *const i32, valid_0p: *const u64, n: i64, out_yes: *mut u64, out_known: *mut u64, out_val: *mut i32) {
    let n = n as usize; let nw = (n + LANES - 1) / LANES;
    let in_0 = std::slice::from_raw_parts(in_0p, nw * LANES); let valid_0 = std::slice::from_raw_parts(valid_0p, nw);
    let out_yes = std::slice::from_raw_parts_mut(out_yes, nw); let out_known = std::slice::from_raw_parts_mut(out_known, nw); let out_val = std::slice::from_raw_parts_mut(out_val, nw * LANES);
    for w in 0..nw {
        let base = w * LANES; let ALL: u64 = if n - base >= LANES { !0u64 } else { (1u64 << (n - base)) - 1 };
        // answer: is one of
        let s0_k: u64 = ALL & ALL;
        let mut m1: u64 = 0; for i in 0..LANES { m1 |= ((((in_0[base + i] == 1) || (in_0[base + i] == 2)) != false) as u64) << i; }
        let s0_y: u64 = (m1 & valid_0[w]) & ALL;
        out_known[w] = s0_k;
        out_yes[w] = s0_y;
    }
}
