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
    // answer: is one of
    var m1: u32 = 0u; for (var i: u32 = 0u; i < 32u; i = i + 1u) { m1 = m1 | (select(0u, 1u, ((in_vals[0u * params.stride + base + i]) == (1i)) || ((in_vals[0u * params.stride + base + i]) == (2i))) << i); }
    let s0_k: u32 = (ALL) & ALL;
    let s0_y: u32 = (((m1) & ((in_valid[0u * params.wstride + w] & ALL)))) & ALL;
    out_known[w] = s0_k;
    out_yes[w] = s0_y;
}
