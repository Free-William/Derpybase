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
    // answer: is one of
    let s0_k: u32 = (ALL) & in_bounds;
    let s0_y: u32 = (((select(0u, 1u, ((in_vals[0u * params.stride + safe_gid]) == (1i)) || ((in_vals[0u * params.stride + safe_gid]) == (2i)))) & ((((in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds)))) & in_bounds;
    sm_known[lid] = (s0_k & in_bounds) << (lid & 31u);
    sm_yes[lid] = (s0_y & in_bounds) << (lid & 31u);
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
