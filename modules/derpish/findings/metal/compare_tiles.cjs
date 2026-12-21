// SPDX-License-Identifier: Apache-2.0
// Self-contained so the browser and Node regression tests run the same function.
module.exports = function compareTiles(baseN, n, oneRow, ref, actual) {
  if (!ref) return null;
  const bits = ref.values === null;
  for (const [data, size] of [[ref, baseN], [actual, n]]) {
    const units = oneRow ? size : Math.ceil(size / 32);
    if (data.known.length < units || (bits ? data.yes.length < units :
        !data.values || data.values.length < size)) {
      throw new Error('Incomplete output plane');
    }
  }
  function flag(plane, i) {
    return oneRow ? plane[i] & 1 : (plane[i >>> 5] >>> (i & 31)) & 1;
  }
  let mismatches = 0, firstMismatch = null;
  for (let i = 0; i < n; i++) {
    const j = i % baseN;
    const known = flag(ref.known, j);
    if (known !== flag(actual.known, i) || (known && (bits ?
        flag(ref.yes, j) !== flag(actual.yes, i) : ref.values[j] !== actual.values[i]))) {
      if (!mismatches) firstMismatch = i;
      mismatches++;
    }
  }
  return { rowsChecked: n, mismatches, firstMismatch };
};
