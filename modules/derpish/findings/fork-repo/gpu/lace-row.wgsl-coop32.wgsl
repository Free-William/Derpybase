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
    // los: field
    let s0_k: u32 = ((in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s0_v: i32 = in_vals[0u * params.stride + safe_gid];
    // acute value: field
    let s1_k: u32 = ((in_valid[1u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s1_v: i32 = in_vals[1u * params.stride + safe_gid];
    // acute number: plus
    let s2_k: u32 = (((((((s1_k) & (ALL))) & (add_ok(s1_v, 0i)))) & (add_ok(s1_v, 0i)))) & in_bounds;
    let s2_v: i32 = ((s1_v) + (0i));
    // acute zero: is
    let s3_k: u32 = (((((s2_k) & (ALL))) | (((((0u) | (s2_k))) & (((0u) | (ALL))))))) & in_bounds;
    let s3_y: u32 = (((((((select(0u, 1u, (s2_v) == (0i))) & (s2_k))) & (ALL))) | (((((0u) & (0u))) & (ALL))))) & in_bounds;
    // acute: not
    let s4_k: u32 = (s3_k) & in_bounds;
    let s4_y: u32 = (((((((~s3_y) & in_bounds)) & (s3_k))) & (ALL))) & in_bounds;
    // charlson: field
    let s5_k: u32 = ((in_valid[2u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s5_v: i32 = in_vals[2u * params.stride + safe_gid];
    // ed6: field
    let s6_k: u32 = ((in_valid[3u * params.wstride + word_idx] >> bit_idx) & 1u) & in_bounds;
    let s6_v: i32 = in_vals[3u * params.stride + safe_gid];
    // test: at least
    let s7_k: u32 = (((s0_k) & (ALL))) & in_bounds;
    let s7_y: u32 = (((((select(0u, 1u, (s0_v) >= (1i))) & (s0_k))) & (ALL))) & in_bounds;
    // test 2: not
    let s8_k: u32 = (s7_k) & in_bounds;
    let s8_y: u32 = (((((((~s7_y) & in_bounds)) & (s7_k))) & (ALL))) & in_bounds;
    // test 3: at least
    let s9_k: u32 = (((ALL) & (s0_k))) & in_bounds;
    let s9_y: u32 = (((((select(0u, 1u, (3i) >= (s0_v))) & (ALL))) & (s0_k))) & in_bounds;
    // test 4: at least
    let s10_k: u32 = (((ALL) & (s0_k))) & in_bounds;
    let s10_y: u32 = (((((select(0u, 1u, (6i) >= (s0_v))) & (ALL))) & (s0_k))) & in_bounds;
    // test 5: at least
    let s11_k: u32 = (((ALL) & (s0_k))) & in_bounds;
    let s11_y: u32 = (((((select(0u, 1u, (13i) >= (s0_v))) & (ALL))) & (s0_k))) & in_bounds;
    // v: either
    let s12_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & in_bounds)) & (s11_k))) & (ALL))) & (ALL))))) & in_bounds;
    let s12_v: i32 = select(7i, 5i, (s11_y) != 0u);
    // v 2: either
    let s13_k: u32 = (((((s10_y) & (ALL))) | (((((((((~s10_y) & in_bounds)) & (s10_k))) & (ALL))) & (s12_k))))) & in_bounds;
    let s13_v: i32 = select(s12_v, 4i, (s10_y) != 0u);
    // v 3: either
    let s14_k: u32 = (((((s9_y) & (s0_k))) | (((((((((~s9_y) & in_bounds)) & (s9_k))) & (ALL))) & (s13_k))))) & in_bounds;
    let s14_v: i32 = select(s13_v, s0_v, (s9_y) != 0u);
    // l: either
    let s15_k: u32 = (((((s8_y) & (ALL))) | (((((((((~s8_y) & in_bounds)) & (s8_k))) & (ALL))) & (s14_k))))) & in_bounds;
    let s15_v: i32 = select(s14_v, 0i, (s8_y) != 0u);
    // test 6: at least
    let s16_k: u32 = (((s5_k) & (ALL))) & in_bounds;
    let s16_y: u32 = (((((select(0u, 1u, (s5_v) >= (4i))) & (s5_k))) & (ALL))) & in_bounds;
    // test 7: not
    let s17_k: u32 = (s16_k) & in_bounds;
    let s17_y: u32 = (((((((~s16_y) & in_bounds)) & (s16_k))) & (ALL))) & in_bounds;
    // c: either
    let s18_k: u32 = (((((s17_y) & (s5_k))) | (((((((((~s17_y) & in_bounds)) & (s17_k))) & (ALL))) & (ALL))))) & in_bounds;
    let s18_v: i32 = select(5i, s5_v, (s17_y) != 0u);
    // v 4: either
    let s19_k: u32 = (((((s4_y) & (ALL))) | (((((((((~s4_y) & in_bounds)) & (s4_k))) & (ALL))) & (ALL))))) & in_bounds;
    let s19_v: i32 = select(0i, 3i, (s4_y) != 0u);
    // v 5: plus
    let s20_k: u32 = (((((((s15_k) & (s19_k))) & (add_ok(s15_v, s19_v)))) & (add_ok(s15_v, s19_v)))) & in_bounds;
    let s20_v: i32 = ((s15_v) + (s19_v));
    // v 6: plus
    let s21_k: u32 = (((((((s20_k) & (s18_k))) & (add_ok(s20_v, s18_v)))) & (add_ok(s20_v, s18_v)))) & in_bounds;
    let s21_v: i32 = ((s20_v) + (s18_v));
    // v 7: smaller of
    let s22_k: u32 = (((s6_k) & (ALL))) & in_bounds;
    let s22_v: i32 = min(s6_v, 4i);
    // v 8: plus
    let s23_k: u32 = (((((((s21_k) & (s22_k))) & (add_ok(s21_v, s22_v)))) & (add_ok(s21_v, s22_v)))) & in_bounds;
    let s23_v: i32 = ((s21_v) + (s22_v));
    sm_known[lid] = (s23_k & in_bounds) << (lid & 31u);
    sm_yes[lid] = 0u;
    if (gid < params.n) { out_val[gid] = s23_v; }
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
