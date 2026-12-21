// SPDX-License-Identifier: Apache-2.0
// Run with node test_compare_tiles.cjs. No browser or GPU required.
'use strict';
const assert = require('node:assert/strict');
const compare = require('./compare_tiles.cjs');
const base = 20000;
assert.equal(compare(base, base * 50, true, undefined, {}), null);

for (const variant of ['wgsl-1row', 'wgsl-coop32', 'wgsl-word32']) {
  const single = variant === 'wgsl-1row';
  function output(n, bits) {
    const units = single ? n : n / 32;
    return {
      known: new Uint32Array(units).fill(single ? 1 : 0xffffffff),
      yes: bits ? new Uint32Array(units) : null,
      values: bits ? null : new Int32Array(n).fill(9),
    };
  }
  function flip(plane, row) {
    plane[single ? row : row >>> 5] ^= single ? 1 : 1 << (row & 31);
  }
  for (const copies of [50, 800]) {
    const n = copies * base;
    const ref = output(base, false), actual = output(n, false);
    function check(mismatches, firstMismatch) {
      assert.deepEqual(compare(base, n, single, ref, actual), { rowsChecked: n, mismatches, firstMismatch });
    }
    flip(ref.known, 31);
    for (let i = 31; i < n; i += base) {
      flip(actual.known, i);
      actual.values[i] = -1; // Held payloads don't count.
    }
    check(0, null);
    actual.values[n - 1]++;
    check(1, n - 1);
    const middle = n / 2 + 32;
    flip(actual.known, middle);
    check(2, middle);
    flip(actual.known, middle);
    actual.values.fill(10); // Every tile agrees with every other tile, but all known scores are wrong.
    check(n - copies, 0);
    console.log(variant, n, 'passed');
  }
  const ref = output(base, true), actual = output(base * 2, true);
  flip(actual.yes, base + 31);
  assert.deepEqual(compare(base, base * 2, single, ref, actual),
    { rowsChecked: base * 2, mismatches: 1, firstMismatch: base + 31 });
  actual.known = ref.known;
  assert.throws(() => compare(base, base * 2, single, ref, actual), /Incomplete/);
}
