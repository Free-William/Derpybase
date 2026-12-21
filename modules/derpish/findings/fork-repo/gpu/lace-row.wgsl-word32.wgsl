// Generated from DERPYBase Derpish rows by findings/metal/to_wgsl.py (wgsl_backends.csv, variant wgsl-word32). Change the rows.
struct Params { n: u32, stride: u32, wstride: u32, _pad: u32 };
@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> in_vals: array<i32>;
@group(0) @binding(2) var<storage, read> in_valid: array<u32>;
@group(0) @binding(3) var<storage, read_write> out_yes: array<u32>;
@group(0) @binding(4) var<storage, read_write> out_known: array<u32>;
@group(0) @binding(5) var<storage, read_write> out_val: array<i32>;
fn add_ok(a: i32, b: i32) -> u32 { let s: i32 = a + b; return select(0u, 1u, ((a ^ s) & (b ^ s)) >= 0i); }
fn sub_ok(a: i32, b: i32) -> u32 { let d: i32 = a - b; return select(0u, 1u, ((a ^ b) & (a ^ d)) >= 0i); }
@compute @workgroup_size(64)
fn main(@builtin(workgroup_id) wg_id: vec3<u32>, @builtin(num_workgroups) num_wg: vec3<u32>, @builtin(local_invocation_index) lid: u32) {
    let w: u32 = (wg_id.y * num_wg.x + wg_id.x) * 64u + lid;
    if (w >= params.wstride) { return; }
    let base: u32 = w * 32u;
    let rem: u32 = params.n - base;
    let ALL: u32 = select((1u << (rem & 31u)) - 1u, 0xffffffffu, rem >= 32u);
    // los: field
    let s0_k: u32 = in_valid[0u * params.wstride + w] & ALL;
    var s0_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s0_v[i] = in_vals[0u * params.stride + base + i]; }
    // acute value: field
    let s1_k: u32 = in_valid[1u * params.wstride + w] & ALL;
    var s1_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s1_v[i] = in_vals[1u * params.stride + base + i]; }
    // acute number: plus
    var m1: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m1 = m1 | (select(0u, 1u, (add_ok(s1_v[i], 0i)) != 0u) << i); }
    var v2: array<i32, 32>; var ok3: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v2[i] = ((s1_v[i]) + (0i)); ok3 = ok3 | (add_ok(s1_v[i], 0i) << i); }
    let s2_k: u32 = (((((((s1_k) & (ALL))) & (m1))) & (ok3))) & ALL;
    let s2_v: array<i32, 32> = v2;
    // acute zero: is
    var m4: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m4 = m4 | (select(0u, 1u, (s2_v[i]) == (0i)) << i); }
    let s3_k: u32 = (((((s2_k) & (ALL))) | (((((0u) | (s2_k))) & (((0u) | (ALL))))))) & ALL;
    let s3_y: u32 = (((((((m4) & (s2_k))) & (ALL))) | (((((0u) & (0u))) & (ALL))))) & ALL;
    // acute: not
    let s4_k: u32 = (s3_k) & ALL;
    let s4_y: u32 = ((((((~s3_y)) & (s3_k))) & (ALL))) & ALL;
    // charlson: field
    let s5_k: u32 = in_valid[2u * params.wstride + w] & ALL;
    var s5_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s5_v[i] = in_vals[2u * params.stride + base + i]; }
    // ed6: field
    let s6_k: u32 = in_valid[3u * params.wstride + w] & ALL;
    var s6_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s6_v[i] = in_vals[3u * params.stride + base + i]; }
    // test: at least
    var m5: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m5 = m5 | (select(0u, 1u, (s0_v[i]) >= (1i)) << i); }
    let s7_k: u32 = (((s0_k) & (ALL))) & ALL;
    let s7_y: u32 = (((((m5) & (s0_k))) & (ALL))) & ALL;
    // test 2: not
    let s8_k: u32 = (s7_k) & ALL;
    let s8_y: u32 = ((((((~s7_y)) & (s7_k))) & (ALL))) & ALL;
    // test 3: at least
    var m6: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m6 = m6 | (select(0u, 1u, (3i) >= (s0_v[i])) << i); }
    let s9_k: u32 = (((ALL) & (s0_k))) & ALL;
    let s9_y: u32 = (((((m6) & (ALL))) & (s0_k))) & ALL;
    // test 4: at least
    var m7: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m7 = m7 | (select(0u, 1u, (6i) >= (s0_v[i])) << i); }
    let s10_k: u32 = (((ALL) & (s0_k))) & ALL;
    let s10_y: u32 = (((((m7) & (ALL))) & (s0_k))) & ALL;
    // test 5: at least
    var m8: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m8 = m8 | (select(0u, 1u, (13i) >= (s0_v[i])) << i); }
    let s11_k: u32 = (((ALL) & (s0_k))) & ALL;
    let s11_y: u32 = (((((m8) & (ALL))) & (s0_k))) & ALL;
    // v: either
    var v9: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v9[i] = select(7i, 5i, (((s11_y) >> i) & 1u) != 0u); }
    let s12_k: u32 = (((((s11_y) & (ALL))) | ((((((((~s11_y)) & (s11_k))) & (ALL))) & (ALL))))) & ALL;
    let s12_v: array<i32, 32> = v9;
    // v 2: either
    var v10: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v10[i] = select(s12_v[i], 4i, (((s10_y) >> i) & 1u) != 0u); }
    let s13_k: u32 = (((((s10_y) & (ALL))) | ((((((((~s10_y)) & (s10_k))) & (ALL))) & (s12_k))))) & ALL;
    let s13_v: array<i32, 32> = v10;
    // v 3: either
    var v11: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v11[i] = select(s13_v[i], s0_v[i], (((s9_y) >> i) & 1u) != 0u); }
    let s14_k: u32 = (((((s9_y) & (s0_k))) | ((((((((~s9_y)) & (s9_k))) & (ALL))) & (s13_k))))) & ALL;
    let s14_v: array<i32, 32> = v11;
    // l: either
    var v12: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v12[i] = select(s14_v[i], 0i, (((s8_y) >> i) & 1u) != 0u); }
    let s15_k: u32 = (((((s8_y) & (ALL))) | ((((((((~s8_y)) & (s8_k))) & (ALL))) & (s14_k))))) & ALL;
    let s15_v: array<i32, 32> = v12;
    // test 6: at least
    var m13: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m13 = m13 | (select(0u, 1u, (s5_v[i]) >= (4i)) << i); }
    let s16_k: u32 = (((s5_k) & (ALL))) & ALL;
    let s16_y: u32 = (((((m13) & (s5_k))) & (ALL))) & ALL;
    // test 7: not
    let s17_k: u32 = (s16_k) & ALL;
    let s17_y: u32 = ((((((~s16_y)) & (s16_k))) & (ALL))) & ALL;
    // c: either
    var v14: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v14[i] = select(5i, s5_v[i], (((s17_y) >> i) & 1u) != 0u); }
    let s18_k: u32 = (((((s17_y) & (s5_k))) | ((((((((~s17_y)) & (s17_k))) & (ALL))) & (ALL))))) & ALL;
    let s18_v: array<i32, 32> = v14;
    // v 4: either
    var v15: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v15[i] = select(0i, 3i, (((s4_y) >> i) & 1u) != 0u); }
    let s19_k: u32 = (((((s4_y) & (ALL))) | ((((((((~s4_y)) & (s4_k))) & (ALL))) & (ALL))))) & ALL;
    let s19_v: array<i32, 32> = v15;
    // v 5: plus
    var m16: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m16 = m16 | (select(0u, 1u, (add_ok(s15_v[i], s19_v[i])) != 0u) << i); }
    var v17: array<i32, 32>; var ok18: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v17[i] = ((s15_v[i]) + (s19_v[i])); ok18 = ok18 | (add_ok(s15_v[i], s19_v[i]) << i); }
    let s20_k: u32 = (((((((s15_k) & (s19_k))) & (m16))) & (ok18))) & ALL;
    let s20_v: array<i32, 32> = v17;
    // v 6: plus
    var m19: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m19 = m19 | (select(0u, 1u, (add_ok(s20_v[i], s18_v[i])) != 0u) << i); }
    var v20: array<i32, 32>; var ok21: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v20[i] = ((s20_v[i]) + (s18_v[i])); ok21 = ok21 | (add_ok(s20_v[i], s18_v[i]) << i); }
    let s21_k: u32 = (((((((s20_k) & (s18_k))) & (m19))) & (ok21))) & ALL;
    let s21_v: array<i32, 32> = v20;
    // v 7: smaller of
    var v22: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v22[i] = min(s6_v[i], 4i); }
    let s22_k: u32 = (((s6_k) & (ALL))) & ALL;
    let s22_v: array<i32, 32> = v22;
    // v 8: plus
    var m23: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m23 = m23 | (select(0u, 1u, (add_ok(s21_v[i], s22_v[i])) != 0u) << i); }
    var v24: array<i32, 32>; var ok25: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v24[i] = ((s21_v[i]) + (s22_v[i])); ok25 = ok25 | (add_ok(s21_v[i], s22_v[i]) << i); }
    let s23_k: u32 = (((((((s21_k) & (s22_k))) & (m23))) & (ok25))) & ALL;
    let s23_v: array<i32, 32> = v24;
    out_known[w] = s23_k;
    out_yes[w] = 0u;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { if (base + i < params.n) { out_val[base + i] = s23_v[i]; } }
}
