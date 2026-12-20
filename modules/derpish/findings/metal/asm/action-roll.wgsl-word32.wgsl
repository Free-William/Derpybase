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
    // die: field
    let s0_k: u32 = in_valid[0u * params.wstride + w] & ALL;
    var s0_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s0_v[i] = in_vals[0u * params.stride + base + i]; }
    // stat: field
    let s1_k: u32 = in_valid[1u * params.wstride + w] & ALL;
    var s1_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s1_v[i] = in_vals[1u * params.stride + base + i]; }
    // adds: field
    let s2_k: u32 = in_valid[2u * params.wstride + w] & ALL;
    var s2_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s2_v[i] = in_vals[2u * params.stride + base + i]; }
    // with stat: plus
    var v1: array<i32, 32>; var ok2: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v1[i] = ((s0_v[i]) + (s1_v[i])); ok2 = ok2 | (add_ok(s0_v[i], s1_v[i]) << i); }
    let s3_k: u32 = (((((s0_k) & (s1_k))) & (ok2))) & ALL;
    let s3_v: array<i32, 32> = v1;
    // total: plus
    var v3: array<i32, 32>; var ok4: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v3[i] = ((s3_v[i]) + (s2_v[i])); ok4 = ok4 | (add_ok(s3_v[i], s2_v[i]) << i); }
    let s4_k: u32 = (((((s3_k) & (s2_k))) & (ok4))) & ALL;
    let s4_v: array<i32, 32> = v3;
    // score: smaller of
    var v5: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v5[i] = min(s4_v[i], 10i); }
    let s5_k: u32 = (((s4_k) & (ALL))) & ALL;
    let s5_v: array<i32, 32> = v5;
    // first: field
    let s6_k: u32 = in_valid[3u * params.wstride + w] & ALL;
    var s6_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s6_v[i] = in_vals[3u * params.stride + base + i]; }
    // second: field
    let s7_k: u32 = in_valid[4u * params.wstride + w] & ALL;
    var s7_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s7_v[i] = in_vals[4u * params.stride + base + i]; }
    // over first: plus
    var v6: array<i32, 32>; var ok7: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v6[i] = ((s6_v[i]) + (1i)); ok7 = ok7 | (add_ok(s6_v[i], 1i) << i); }
    let s8_k: u32 = (((((s6_k) & (ALL))) & (ok7))) & ALL;
    let s8_v: array<i32, 32> = v6;
    // over second: plus
    var v8: array<i32, 32>; var ok9: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v8[i] = ((s7_v[i]) + (1i)); ok9 = ok9 | (add_ok(s7_v[i], 1i) << i); }
    let s9_k: u32 = (((((s7_k) & (ALL))) & (ok9))) & ALL;
    let s9_v: array<i32, 32> = v8;
    // beats first: at least
    var m10: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m10 = m10 | (select(0u, 1u, (s5_v[i]) >= (s8_v[i])) << i); }
    let s10_k: u32 = (((s5_k) & (s8_k))) & ALL;
    let s10_y: u32 = (((((m10) & (s5_k))) & (s8_k))) & ALL;
    // beats second: at least
    var m11: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m11 = m11 | (select(0u, 1u, (s5_v[i]) >= (s9_v[i])) << i); }
    let s11_k: u32 = (((s5_k) & (s9_k))) & ALL;
    let s11_y: u32 = (((((m11) & (s5_k))) & (s9_k))) & ALL;
    // with first: either
    var v12: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v12[i] = select(2i, 1i, (((s11_y) >> i) & 1u) != 0u); }
    let s12_k: u32 = (((((s11_y) & (ALL))) | ((((((((~s11_y)) & (s11_k))) & (ALL))) & (ALL))))) & ALL;
    let s12_v: array<i32, 32> = v12;
    // without first: either
    var v13: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v13[i] = select(3i, 2i, (((s11_y) >> i) & 1u) != 0u); }
    let s13_k: u32 = (((((s11_y) & (ALL))) | ((((((((~s11_y)) & (s11_k))) & (ALL))) & (ALL))))) & ALL;
    let s13_v: array<i32, 32> = v13;
    // answer: either
    var v14: array<i32, 32>; for (var i: u32 = 0u; i < 32u; i = i + 1u) { v14[i] = select(s13_v[i], s12_v[i], (((s10_y) >> i) & 1u) != 0u); }
    let s14_k: u32 = (((((s10_y) & (s12_k))) | ((((((((~s10_y)) & (s10_k))) & (ALL))) & (s13_k))))) & ALL;
    let s14_v: array<i32, 32> = v14;
    out_known[w] = s14_k;
    out_yes[w] = 0u;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { if (base + i < params.n) { out_val[base + i] = s14_v[i]; } }
}
