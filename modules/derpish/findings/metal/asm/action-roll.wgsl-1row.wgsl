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
    // stat: field
    let s1_k: u32 = (in_valid[1u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s1_v: i32 = in_vals[1u * params.stride + gid];
    // adds: field
    let s2_k: u32 = (in_valid[2u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s2_v: i32 = in_vals[2u * params.stride + gid];
    // with stat: plus
    let s3_k: u32 = (((((s0_k) & (s1_k))) & (add_ok(s0_v, s1_v)))) & 1u;
    let s3_v: i32 = ((s0_v) + (s1_v));
    // total: plus
    let s4_k: u32 = (((((s3_k) & (s2_k))) & (add_ok(s3_v, s2_v)))) & 1u;
    let s4_v: i32 = ((s3_v) + (s2_v));
    // score: smaller of
    let s5_k: u32 = (((s4_k) & (ALL))) & 1u;
    let s5_v: i32 = min(s4_v, 10i);
    // first: field
    let s6_k: u32 = (in_valid[3u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s6_v: i32 = in_vals[3u * params.stride + gid];
    // second: field
    let s7_k: u32 = (in_valid[4u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s7_v: i32 = in_vals[4u * params.stride + gid];
    // over first: plus
    let s8_k: u32 = (((((s6_k) & (ALL))) & (add_ok(s6_v, 1i)))) & 1u;
    let s8_v: i32 = ((s6_v) + (1i));
    // over second: plus
    let s9_k: u32 = (((((s7_k) & (ALL))) & (add_ok(s7_v, 1i)))) & 1u;
    let s9_v: i32 = ((s7_v) + (1i));
    // beats first: at least
    let s10_k: u32 = (((s5_k) & (s8_k))) & 1u;
    let s10_y: u32 = (((((select(0u, 1u, (s5_v) >= (s8_v))) & (s5_k))) & (s8_k))) & 1u;
    // beats second: at least
    let s11_k: u32 = (((s5_k) & (s9_k))) & 1u;
    let s11_y: u32 = (((((select(0u, 1u, (s5_v) >= (s9_v))) & (s5_k))) & (s9_k))) & 1u;
    // with first: either
    let s12_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & 1u)) & (s11_k))) & (ALL))) & (ALL))))) & 1u;
    let s12_v: i32 = select(2i, 1i, (s11_y) != 0u);
    // without first: either
    let s13_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & 1u)) & (s11_k))) & (ALL))) & (ALL))))) & 1u;
    let s13_v: i32 = select(3i, 2i, (s11_y) != 0u);
    // answer: either
    let s14_k: u32 = (((((s10_y) & (s12_k))) | (((((((((~s10_y) & 1u)) & (s10_k))) & (ALL))) & (s13_k))))) & 1u;
    let s14_v: i32 = select(s13_v, s12_v, (s10_y) != 0u);
    out_known[gid] = s14_k;
    out_val[gid] = s14_v;
}
