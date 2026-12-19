// Generated from DERPYBase Derpish rows by findings/metal/to_wgsl.py (wgsl_backends.csv, variant wgsl-1row). Change the rows.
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
    let gid: u32 = (wg_id.y * num_wg.x + wg_id.x) * 64u + lid;
    if (gid >= params.n) { return; }
    let word_idx: u32 = gid >> 5u;
    let bit_idx: u32 = gid & 31u;
    let ALL: u32 = 1u;
    // die: field
    let s0_k: u32 = (in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s0_v: i32 = in_vals[0u * params.stride + gid];
    // first: field
    let s1_k: u32 = (in_valid[1u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s1_v: i32 = in_vals[1u * params.stride + gid];
    // second: field
    let s2_k: u32 = (in_valid[2u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s2_v: i32 = in_vals[2u * params.stride + gid];
    // die up: at least
    let s3_k: u32 = (((s0_k) & (ALL))) & 1u;
    let s3_y: u32 = (((((select(0u, 1u, (s0_v) >= (1i))) & (s0_k))) & (ALL))) & 1u;
    // die down: at least
    let s4_k: u32 = (((ALL) & (s0_k))) & 1u;
    let s4_y: u32 = (((((select(0u, 1u, (6i) >= (s0_v))) & (ALL))) & (s0_k))) & 1u;
    // first up: at least
    let s5_k: u32 = (((s1_k) & (ALL))) & 1u;
    let s5_y: u32 = (((((select(0u, 1u, (s1_v) >= (1i))) & (s1_k))) & (ALL))) & 1u;
    // first down: at least
    let s6_k: u32 = (((ALL) & (s1_k))) & 1u;
    let s6_y: u32 = (((((select(0u, 1u, (10i) >= (s1_v))) & (ALL))) & (s1_k))) & 1u;
    // second up: at least
    let s7_k: u32 = (((s2_k) & (ALL))) & 1u;
    let s7_y: u32 = (((((select(0u, 1u, (s2_v) >= (1i))) & (s2_k))) & (ALL))) & 1u;
    // second down: at least
    let s8_k: u32 = (((ALL) & (s2_k))) & 1u;
    let s8_y: u32 = (((((select(0u, 1u, (10i) >= (s2_v))) & (ALL))) & (s2_k))) & 1u;
    // die ok: either
    let s9_k: u32 = (((((s3_y) & (s4_k))) | (((((((((~s3_y) & 1u)) & (s3_k))) & (ALL))) & (s3_k))))) & 1u;
    let s9_y: u32 = (((((s3_y) & (s4_y))) | (((((((((~s3_y) & 1u)) & (s3_k))) & (ALL))) & (s3_y))))) & 1u;
    // first ok: either
    let s10_k: u32 = (((((s5_y) & (s6_k))) | (((((((((~s5_y) & 1u)) & (s5_k))) & (ALL))) & (s5_k))))) & 1u;
    let s10_y: u32 = (((((s5_y) & (s6_y))) | (((((((((~s5_y) & 1u)) & (s5_k))) & (ALL))) & (s5_y))))) & 1u;
    // second ok: either
    let s11_k: u32 = (((((s7_y) & (s8_k))) | (((((((((~s7_y) & 1u)) & (s7_k))) & (ALL))) & (s7_k))))) & 1u;
    let s11_y: u32 = (((((s7_y) & (s8_y))) | (((((((((~s7_y) & 1u)) & (s7_k))) & (ALL))) & (s7_y))))) & 1u;
    // dice ok: either
    let s12_k: u32 = (((((s10_y) & (s11_k))) | (((((((((~s10_y) & 1u)) & (s10_k))) & (ALL))) & (s10_k))))) & 1u;
    let s12_y: u32 = (((((s10_y) & (s11_y))) | (((((((((~s10_y) & 1u)) & (s10_k))) & (ALL))) & (s10_y))))) & 1u;
    // answer: either
    let s13_k: u32 = (((((s9_y) & (s12_k))) | (((((((((~s9_y) & 1u)) & (s9_k))) & (ALL))) & (s9_k))))) & 1u;
    let s13_y: u32 = (((((s9_y) & (s12_y))) | (((((((((~s9_y) & 1u)) & (s9_k))) & (ALL))) & (s9_y))))) & 1u;
    out_known[gid] = s13_k;
    out_yes[gid] = s13_y;
}
