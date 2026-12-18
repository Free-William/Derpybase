// Generated from DERPYBase Derpish rows by findings/metal/to_wgsl.py (wgsl_backends.csv, variant wgsl-coop32). Change the rows.
struct Params { n: u32, stride: u32, wstride: u32, _pad: u32 };
@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> in_vals: array<i32>;
@group(0) @binding(2) var<storage, read> in_valid: array<u32>;
@group(0) @binding(3) var<storage, read_write> out_yes: array<u32>;
@group(0) @binding(4) var<storage, read_write> out_known: array<u32>;
@group(0) @binding(5) var<storage, read_write> out_val: array<i32>;
var<workgroup> sm_yes: array<u32, 64>;
var<workgroup> sm_known: array<u32, 64>;
fn add_ok(a: i32, b: i32) -> u32 { let s: i32 = a + b; return select(0u, 1u, ((a ^ s) & (b ^ s)) >= 0i); }
fn sub_ok(a: i32, b: i32) -> u32 { let d: i32 = a - b; return select(0u, 1u, ((a ^ b) & (a ^ d)) >= 0i); }
@compute @workgroup_size(64)
fn main(@builtin(workgroup_id) wg_id: vec3<u32>, @builtin(num_workgroups) num_wg: vec3<u32>, @builtin(local_invocation_index) lid: u32) {
    let gid: u32 = (wg_id.y * num_wg.x + wg_id.x) * 64u + lid;
    let in_bounds: u32 = select(0u, 1u, gid < params.n);
    let safe_gid: u32 = min(gid, select(0u, params.n - 1u, params.n > 0u));
    let word_idx: u32 = safe_gid >> 5u;
    let bit_idx: u32 = safe_gid & 31u;
    let ALL: u32 = in_bounds;
    // die: field
    let s0_k: u32 = ((in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s0_v: i32 = in_vals[0u * params.stride + safe_gid];
    // stat: field
    let s1_k: u32 = ((in_valid[1u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s1_v: i32 = in_vals[1u * params.stride + safe_gid];
    // adds: field
    let s2_k: u32 = ((in_valid[2u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s2_v: i32 = in_vals[2u * params.stride + safe_gid];
    // with stat: plus
    let s3_k: u32 = (((((s0_k) & (s1_k))) & (add_ok(s0_v, s1_v)))) & in_bounds;
    let s3_v: i32 = ((s0_v) + (s1_v));
    // total: plus
    let s4_k: u32 = (((((s3_k) & (s2_k))) & (add_ok(s3_v, s2_v)))) & in_bounds;
    let s4_v: i32 = ((s3_v) + (s2_v));
    // score: smaller of
    let s5_k: u32 = (((s4_k) & (ALL))) & in_bounds;
    let s5_v: i32 = min(s4_v, 10i);
    // first: field
    let s6_k: u32 = ((in_valid[3u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s6_v: i32 = in_vals[3u * params.stride + safe_gid];
    // second: field
    let s7_k: u32 = ((in_valid[4u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s7_v: i32 = in_vals[4u * params.stride + safe_gid];
    // over first: plus
    let s8_k: u32 = (((((s6_k) & (ALL))) & (add_ok(s6_v, 1i)))) & in_bounds;
    let s8_v: i32 = ((s6_v) + (1i));
    // over second: plus
    let s9_k: u32 = (((((s7_k) & (ALL))) & (add_ok(s7_v, 1i)))) & in_bounds;
    let s9_v: i32 = ((s7_v) + (1i));
    // beats first: at least
    let s10_k: u32 = (((s5_k) & (s8_k))) & in_bounds;
    let s10_y: u32 = (((((select(0u, 1u, (s5_v) >= (s8_v))) & (s5_k))) & (s8_k))) & in_bounds;
    // beats second: at least
    let s11_k: u32 = (((s5_k) & (s9_k))) & in_bounds;
    let s11_y: u32 = (((((select(0u, 1u, (s5_v) >= (s9_v))) & (s5_k))) & (s9_k))) & in_bounds;
    // with first: either
    let s12_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & in_bounds)) & (s11_k))) & (ALL))) & (ALL))))) & in_bounds;
    let s12_v: i32 = select(2i, 1i, (s11_y) != 0u);
    // without first: either
    let s13_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & in_bounds)) & (s11_k))) & (ALL))) & (ALL))))) & in_bounds;
    let s13_v: i32 = select(3i, 2i, (s11_y) != 0u);
    // answer: either
    let s14_k: u32 = (((((s10_y) & (s12_k))) | (((((((((~s10_y) & in_bounds)) & (s10_k))) & (ALL))) & (s13_k))))) & in_bounds;
    let s14_v: i32 = select(s13_v, s12_v, (s10_y) != 0u);
    sm_known[lid] = (s14_k & in_bounds) << (lid & 31u);
    sm_yes[lid] = 0u;
    if (gid < params.n) { out_val[gid] = s14_v; }
    workgroupBarrier();
    let half_base: u32 = lid & 32u;
    let lane: u32 = lid & 31u;
    for (var step: u32 = 16u; step > 0u; step = step >> 1u) {
        if (lane < step) {
            sm_known[lid] = sm_known[lid] | sm_known[lid + step];
            sm_yes[lid] = sm_yes[lid] | sm_yes[lid + step];
        }
        workgroupBarrier();
    }
    if (lane == 0u) {
        let out_w: u32 = (wg_id.y * num_wg.x + wg_id.x) * 2u + (half_base >> 5u);
        if (out_w < params.wstride) {
            out_known[out_w] = sm_known[lid];
            out_yes[out_w] = sm_yes[lid];
        }
    }
}
