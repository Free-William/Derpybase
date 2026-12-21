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
    // los: field
    let s0_k: u32 = (in_valid[0u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s0_v: i32 = in_vals[0u * params.stride + gid];
    // acute value: field
    let s1_k: u32 = (in_valid[1u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s1_v: i32 = in_vals[1u * params.stride + gid];
    // acute number: plus
    let s2_k: u32 = (((((((s1_k) & (ALL))) & (add_ok(s1_v, 0i)))) & (add_ok(s1_v, 0i)))) & 1u;
    let s2_v: i32 = ((s1_v) + (0i));
    // acute zero: is
    let s3_k: u32 = (((((s2_k) & (ALL))) | (((((0u) | (s2_k))) & (((0u) | (ALL))))))) & 1u;
    let s3_y: u32 = (((((((select(0u, 1u, (s2_v) == (0i))) & (s2_k))) & (ALL))) | (((((0u) & (0u))) & (ALL))))) & 1u;
    // acute: not
    let s4_k: u32 = (s3_k) & 1u;
    let s4_y: u32 = (((((((~s3_y) & 1u)) & (s3_k))) & (ALL))) & 1u;
    // charlson: field
    let s5_k: u32 = (in_valid[2u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s5_v: i32 = in_vals[2u * params.stride + gid];
    // ed6: field
    let s6_k: u32 = (in_valid[3u * params.wstride + word_idx] >> bit_idx) & 1u;
    let s6_v: i32 = in_vals[3u * params.stride + gid];
    // test: at least
    let s7_k: u32 = (((s0_k) & (ALL))) & 1u;
    let s7_y: u32 = (((((select(0u, 1u, (s0_v) >= (1i))) & (s0_k))) & (ALL))) & 1u;
    // test 2: not
    let s8_k: u32 = (s7_k) & 1u;
    let s8_y: u32 = (((((((~s7_y) & 1u)) & (s7_k))) & (ALL))) & 1u;
    // test 3: at least
    let s9_k: u32 = (((ALL) & (s0_k))) & 1u;
    let s9_y: u32 = (((((select(0u, 1u, (3i) >= (s0_v))) & (ALL))) & (s0_k))) & 1u;
    // test 4: at least
    let s10_k: u32 = (((ALL) & (s0_k))) & 1u;
    let s10_y: u32 = (((((select(0u, 1u, (6i) >= (s0_v))) & (ALL))) & (s0_k))) & 1u;
    // test 5: at least
    let s11_k: u32 = (((ALL) & (s0_k))) & 1u;
    let s11_y: u32 = (((((select(0u, 1u, (13i) >= (s0_v))) & (ALL))) & (s0_k))) & 1u;
    // v: either
    let s12_k: u32 = (((((s11_y) & (ALL))) | (((((((((~s11_y) & 1u)) & (s11_k))) & (ALL))) & (ALL))))) & 1u;
    let s12_v: i32 = select(7i, 5i, (s11_y) != 0u);
    // v 2: either
    let s13_k: u32 = (((((s10_y) & (ALL))) | (((((((((~s10_y) & 1u)) & (s10_k))) & (ALL))) & (s12_k))))) & 1u;
    let s13_v: i32 = select(s12_v, 4i, (s10_y) != 0u);
    // v 3: either
    let s14_k: u32 = (((((s9_y) & (s0_k))) | (((((((((~s9_y) & 1u)) & (s9_k))) & (ALL))) & (s13_k))))) & 1u;
    let s14_v: i32 = select(s13_v, s0_v, (s9_y) != 0u);
    // l: either
    let s15_k: u32 = (((((s8_y) & (ALL))) | (((((((((~s8_y) & 1u)) & (s8_k))) & (ALL))) & (s14_k))))) & 1u;
    let s15_v: i32 = select(s14_v, 0i, (s8_y) != 0u);
    // test 6: at least
    let s16_k: u32 = (((s5_k) & (ALL))) & 1u;
    let s16_y: u32 = (((((select(0u, 1u, (s5_v) >= (4i))) & (s5_k))) & (ALL))) & 1u;
    // test 7: not
    let s17_k: u32 = (s16_k) & 1u;
    let s17_y: u32 = (((((((~s16_y) & 1u)) & (s16_k))) & (ALL))) & 1u;
    // c: either
    let s18_k: u32 = (((((s17_y) & (s5_k))) | (((((((((~s17_y) & 1u)) & (s17_k))) & (ALL))) & (ALL))))) & 1u;
    let s18_v: i32 = select(5i, s5_v, (s17_y) != 0u);
    // v 4: either
    let s19_k: u32 = (((((s4_y) & (ALL))) | (((((((((~s4_y) & 1u)) & (s4_k))) & (ALL))) & (ALL))))) & 1u;
    let s19_v: i32 = select(0i, 3i, (s4_y) != 0u);
    // v 5: plus
    let s20_k: u32 = (((((((s15_k) & (s19_k))) & (add_ok(s15_v, s19_v)))) & (add_ok(s15_v, s19_v)))) & 1u;
    let s20_v: i32 = ((s15_v) + (s19_v));
    // v 6: plus
    let s21_k: u32 = (((((((s20_k) & (s18_k))) & (add_ok(s20_v, s18_v)))) & (add_ok(s20_v, s18_v)))) & 1u;
    let s21_v: i32 = ((s20_v) + (s18_v));
    // v 7: smaller of
    let s22_k: u32 = (((s6_k) & (ALL))) & 1u;
    let s22_v: i32 = min(s6_v, 4i);
    // v 8: plus
    let s23_k: u32 = (((((((s21_k) & (s22_k))) & (add_ok(s21_v, s22_v)))) & (add_ok(s21_v, s22_v)))) & 1u;
    let s23_v: i32 = ((s21_v) + (s22_v));
    out_known[gid] = s23_k;
    out_val[gid] = s23_v;
}
