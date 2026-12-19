// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Runs a Derpish kernel compiled to WebAssembly (findings/metal/modern.py), the way a browser would.
// Usage: node run.js kernel.wasm input.bin output.bin repeats
const fs = require("fs");
const [wasmPath, inPath, outPath, reps] = process.argv.slice(2);
const buf = fs.readFileSync(inPath);
const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
const n = Number(dv.getBigInt64(0, true)), k = dv.getInt32(8, true);
const nw = Math.ceil(n / 64);
WebAssembly.instantiate(fs.readFileSync(wasmPath)).then(({ instance }) => {
  const ex = instance.exports, mem = ex.memory;
  let at = (ex.__heap_base.value + 15) & ~15;
  const need = at + k * (nw * 64 * 4 + nw * 8) + nw * 16 + nw * 64 * 4 + 1024;
  if (need > mem.buffer.byteLength) mem.grow(Math.ceil((need - mem.buffer.byteLength) / 65536));
  const u8 = new Uint8Array(mem.buffer);
  const args = [];
  let off = 12;
  for (let j = 0; j < k; j++) {
    for (const size of [nw * 64 * 4, nw * 8]) {
      u8.set(buf.subarray(off, off + size), at);
      args.push(at); at += size; off += size;
    }
  }
  const yes = at, known = at + nw * 8, val = at + nw * 16;
  const t0 = process.hrtime.bigint();
  for (let r = 0; r < Number(reps); r++) ex.derpish(...args, n, yes, known, val);
  const ns = Number(process.hrtime.bigint() - t0) / Number(reps);
  fs.writeFileSync(outPath, Buffer.from(mem.buffer, yes, nw * 16 + nw * 64 * 4));
  console.log(JSON.stringify({ ms: ns / 1e6 }));
});
