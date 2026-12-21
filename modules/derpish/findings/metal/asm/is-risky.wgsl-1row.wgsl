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
    // answer: is one of
    let s0_k: u32 = (ALL) & 1u;
    let s0_y: u32 = (((select(0u, 1u, ((in_vals[0u * params.stride + gid]) == (1i)) || ((in_vals[0u * params.stride + gid]) == (2i)))) & (((in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u)))) & 1u;
    out_known[gid] = s0_k;
    out_yes[gid] = s0_y;
}
