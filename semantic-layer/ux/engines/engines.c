/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The shared WebAssembly engine for Studio and Enterprise. Which engine runs which job, and when, is rows
   (rows/engines.csv); this file holds only the inner loops those rows name. No libc, no emscripten:
   build.py compiles it twice, once with SIMD and once without, so a host that refuses SIMD still gets WebAssembly.

   Exactness rule: every sum runs per group in row order, the same order the JavaScript engine adds in, so both
   give the same doubles to the last bit. SIMD is used only where order can't change an answer (bit planes, counts). */
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned long usize;

extern unsigned char __heap_base;
static usize top = 0;

/* a bump allocator: the page asks for its columns once per dataset and calls reset() to start again */
__attribute__((export_name("reset"))) void reset(void) { top = (usize)&__heap_base; top = (top + 15) & ~(usize)15; }
__attribute__((export_name("alloc"))) usize alloc(usize bytes) {
    if (!top) reset();
    usize p = top, end = p + ((bytes + 15) & ~(usize)15);
    usize have = __builtin_wasm_memory_size(0) * 65536ul;
    if (end > have) {
        usize pages = (end - have + 65535) / 65536;
        if (__builtin_wasm_memory_grow(0, pages) == (usize)-1) return 0;   /* refused: the page falls back */
    }
    top = end;
    return p;
}

/* hands scratch back: everything allocated after `to` (an earlier alloc(0)) is free again */
__attribute__((export_name("release"))) void release(usize to) { if (to >= (usize)&__heap_base) top = to; }

/* Two key lanes -> one: a*cardB + b. The page checks the product fits in 32 bits before it asks. */
__attribute__((export_name("combine"))) void combine(u32 n, const u32 *a, const u32 *b, u32 cardB, u32 *out) {
    for (u32 i = 0; i < n; i++) out[i] = a[i] * cardB + b[i];
}

/* Key lane -> dense group ids in order of first appearance among the selected rows (the order the JavaScript
   engine makes its groups in). map has room for maxKey entries, all 0 on entry. Unselected rows get 0xFFFFFFFF.
   Returns the number of groups; first[g] is the first row of group g. */
__attribute__((export_name("densify"))) u32 densify(u32 n, const u32 *key, const u32 *sel, u32 *map, u32 *gid, u32 *first) {
    u32 G = 0;
    for (u32 i = 0; i < n; i++) {
        if (sel && !((sel[i >> 5] >> (i & 31)) & 1)) { gid[i] = 0xFFFFFFFFu; continue; }
        u32 k = key[i], g = map[k];
        if (!g) { g = ++G; map[k] = g; first[G - 1] = i; }
        gid[i] = g - 1;
    }
    return G;
}

/* Per group: rows, numeric values (not NaN), their sum in row order, min and max. */
__attribute__((export_name("tally"))) void tally(u32 n, const u32 *gid, const double *val, u32 G,
                                                 double *sum, u32 *num, u32 *rows, double *mn, double *mx) {
    for (u32 g = 0; g < G; g++) { sum[g] = 0; num[g] = 0; rows[g] = 0; mn[g] = __builtin_inf(); mx[g] = -__builtin_inf(); }
    for (u32 i = 0; i < n; i++) {
        u32 g = gid[i];
        if (g == 0xFFFFFFFFu) continue;
        rows[g]++;
        double v = val ? val[i] : __builtin_nan("");
        if (v == v) { sum[g] += v; num[g]++; if (v < mn[g]) mn[g] = v; if (v > mx[g]) mx[g] = v; }
    }
}

/* Bit planes (PR 541): out = a AND b, a AND NOT b, a OR b; and how many bits are set. Order-free, so SIMD is safe. */
__attribute__((export_name("plane_and"))) void plane_and(u32 w, const u32 *a, const u32 *b, u32 *out) { for (u32 i = 0; i < w; i++) out[i] = a[i] & b[i]; }
__attribute__((export_name("plane_andnot"))) void plane_andnot(u32 w, const u32 *a, const u32 *b, u32 *out) { for (u32 i = 0; i < w; i++) out[i] = a[i] & ~b[i]; }
__attribute__((export_name("plane_or"))) void plane_or(u32 w, const u32 *a, const u32 *b, u32 *out) { for (u32 i = 0; i < w; i++) out[i] = a[i] | b[i]; }
__attribute__((export_name("popcount"))) u32 popcount(u32 w, const u32 *a) { u32 c = 0; for (u32 i = 0; i < w; i++) c += __builtin_popcount(a[i]); return c; }

/* A plane from a key lane and a table of picked keys (1 = picked): the cross-filter's "the ones where". */
__attribute__((export_name("pick_plane"))) void pick_plane(u32 n, const u32 *key, const unsigned char *picked, u32 *out) {
    u32 w = (n + 31) >> 5;
    for (u32 j = 0; j < w; j++) {
        u32 m = 0, base = j << 5;
        for (u32 b = 0; b < 32; b++) { u32 i = base + b; if (i < n && picked[key[i]]) m |= 1u << b; }
        out[j] = m;
    }
}

/* Count of distinct keys per group (e.g. distinct members per county): one bit per (group, key) in a scratch plane
   of G*card bits, zero on entry. Exact; no sketches. */
__attribute__((export_name("distinct"))) void distinct(u32 n, const u32 *gid, const u32 *key, u32 card, u32 G, u32 *seen, u32 *out) {
    for (u32 g = 0; g < G; g++) out[g] = 0;
    for (u32 i = 0; i < n; i++) {
        u32 g = gid[i];
        if (g == 0xFFFFFFFFu) continue;
        u64 bit = (u64)g * card + key[i];
        u32 w = (u32)(bit >> 5), m = 1u << (bit & 31);
        if (!(seen[w] & m)) { seen[w] |= m; out[g]++; }
    }
}

/* Points to pixels for drawing a million dots on a plain canvas when no GPU path is there: x,y in data units ->
   a count per pixel cell (density), so the canvas paints W*H cells, not n circles. */
__attribute__((export_name("bin2d"))) void bin2d(u32 n, const double *x, const double *y, const u32 *sel, double x0, double x1, double y0, double y1,
                                               u32 W, u32 H, u32 *cells, u32 *rep) {
    double sx = W / ((x1 - x0) ? (x1 - x0) : 1), sy = H / ((y1 - y0) ? (y1 - y0) : 1);
    for (u32 i = 0; i < W * H; i++) { cells[i] = 0; if (rep) rep[i] = 0xFFFFFFFFu; }
    for (u32 i = 0; i < n; i++) {
        if (sel && !((sel[i >> 5] >> (i & 31)) & 1)) continue;
        double a = x[i], b = y[i];
        if (a != a || b != b) continue;
        long cx = (long)((a - x0) * sx), cy = (long)((y1 - b) * sy);
        if (cx == (long)W) cx--;            /* the right and bottom edges belong to the last cell */
        if (cy == (long)H) cy--;
        if (cx < 0 || cy < 0 || cx >= (long)W || cy >= (long)H) continue;
        u32 c = (u32)cy * W + (u32)cx;
        cells[c]++;
        if (rep) rep[c] = i;                /* the last row in each cell: what a hover over that pixel names */
    }
}
