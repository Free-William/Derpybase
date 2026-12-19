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
    // first: field
    let s1_k: u32 = in_valid[1u * params.wstride + w] & ALL;
    var s1_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s1_v[i] = in_vals[1u * params.stride + base + i]; }
    // second: field
    let s2_k: u32 = in_valid[2u * params.wstride + w] & ALL;
    var s2_v: array<i32, 32>;
    for (var i: u32 = 0u; i < 32u; i = i + 1u) { s2_v[i] = in_vals[2u * params.stride + base + i]; }
    // die up: at least
    var m1: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m1 = m1 | (select(0u, 1u, (s0_v[i]) >= (1i)) << i); }
    let s3_k: u32 = (((s0_k) & (ALL))) & ALL;
    let s3_y: u32 = (((((m1) & (s0_k))) & (ALL))) & ALL;
    // die down: at least
    var m2: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m2 = m2 | (select(0u, 1u, (6i) >= (s0_v[i])) << i); }
    let s4_k: u32 = (((ALL) & (s0_k))) & ALL;
    let s4_y: u32 = (((((m2) & (ALL))) & (s0_k))) & ALL;
    // first up: at least
    var m3: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m3 = m3 | (select(0u, 1u, (s1_v[i]) >= (1i)) << i); }
    let s5_k: u32 = (((s1_k) & (ALL))) & ALL;
    let s5_y: u32 = (((((m3) & (s1_k))) & (ALL))) & ALL;
    // first down: at least
    var m4: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m4 = m4 | (select(0u, 1u, (10i) >= (s1_v[i])) << i); }
    let s6_k: u32 = (((ALL) & (s1_k))) & ALL;
    let s6_y: u32 = (((((m4) & (ALL))) & (s1_k))) & ALL;
    // second up: at least
    var m5: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m5 = m5 | (select(0u, 1u, (s2_v[i]) >= (1i)) << i); }
    let s7_k: u32 = (((s2_k) & (ALL))) & ALL;
    let s7_y: u32 = (((((m5) & (s2_k))) & (ALL))) & ALL;
    // second down: at least
    var m6: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m6 = m6 | (select(0u, 1u, (10i) >= (s2_v[i])) << i); }
    let s8_k: u32 = (((ALL) & (s2_k))) & ALL;
    let s8_y: u32 = (((((m6) & (ALL))) & (s2_k))) & ALL;
    // die ok: either
    let s9_k: u32 = (((((s3_y) & (s4_k))) | ((((((((~s3_y)) & (s3_k))) & (ALL))) & (s3_k))))) & ALL;
    let s9_y: u32 = (((((s3_y) & (s4_y))) | ((((((((~s3_y)) & (s3_k))) & (ALL))) & (s3_y))))) & ALL;
    // first ok: either
    let s10_k: u32 = (((((s5_y) & (s6_k))) | ((((((((~s5_y)) & (s5_k))) & (ALL))) & (s5_k))))) & ALL;
    let s10_y: u32 = (((((s5_y) & (s6_y))) | ((((((((~s5_y)) & (s5_k))) & (ALL))) & (s5_y))))) & ALL;
    // second ok: either
    let s11_k: u32 = (((((s7_y) & (s8_k))) | ((((((((~s7_y)) & (s7_k))) & (ALL))) & (s7_k))))) & ALL;
    let s11_y: u32 = (((((s7_y) & (s8_y))) | ((((((((~s7_y)) & (s7_k))) & (ALL))) & (s7_y))))) & ALL;
    // dice ok: either
    let s12_k: u32 = (((((s10_y) & (s11_k))) | ((((((((~s10_y)) & (s10_k))) & (ALL))) & (s10_k))))) & ALL;
    let s12_y: u32 = (((((s10_y) & (s11_y))) | ((((((((~s10_y)) & (s10_k))) & (ALL))) & (s10_y))))) & ALL;
    // answer: either
    let s13_k: u32 = (((((s9_y) & (s12_k))) | ((((((((~s9_y)) & (s9_k))) & (ALL))) & (s9_k))))) & ALL;
    let s13_y: u32 = (((((s9_y) & (s12_y))) | ((((((((~s9_y)) & (s9_k))) & (ALL))) & (s9_y))))) & ALL;
    out_known[w] = s13_k;
    out_yes[w] = s13_y;
}
