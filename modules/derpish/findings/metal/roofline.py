# SPDX-License-Identifier: Apache-2.0
"""One thread. Run taskset -c CPU python3 roofline.py on AVX-512 Linux."""
import ctypes as ct
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from check_intrinsics import CASES, bits, intrinsics, lower, pack

# Same traffic, deliberately cheaper computation. Both outputs are observed.
CONTROL = """
    for (unsigned long i=0; i<n; i+=16) {
        __m512i ab = _mm512_xor_si512(_mm512_loadu_si512(x0+i),_mm512_loadu_si512(x1+i));
        yes[i/16] = _mm512_cmpge_epi32_mask(ab,_mm512_loadu_si512(x2+i));
        known[i/16] = k0[i/16] ^ k1[i/16] ^ k2[i/16];
    }
}
"""


def measure(lib, tile, answers, n):
    def repeat(buf):
        data = bytes(buf) * (n // 4096)
        return ct.create_string_buffer(data, len(data))

    args = [repeat(buf) for buf in tile]
    yes, known = (ct.create_string_buffer(n//8) for _ in range(2))
    args += [ct.c_ulong(n), yes, known, None]
    times = {'kernel': [], 'stream': []}
    loops = max(1, 2**24 // n)
    for trial in range(10):
        for name in (list(times) if trial % 2 else list(reversed(times))):
            fn = getattr(lib, name)
            start = time.perf_counter_ns()
            for _ in range(loops):
                fn(*args)
            elapsed = time.perf_counter_ns() - start
            if trial:
                times[name].append(n * loops / elapsed)
            if name == 'kernel':
                for buf, ref in zip((yes, known), answers):
                    assert buf.raw == bytes(ref) * (n // 4096)
            else:
                # Consume control output outside the timing interval.
                assert any(yes.raw) and any(known.raw)
    for name, rates in times.items():
        median = statistics.median(rates)
        print(n, name, n*12.625/2**20, *(round(x, 4) for x in
              (min(rates), median, max(rates), median*12.625)), sep=',')


def main():
    t = lower.dl.Language(packs=bits.PACKS)
    name, scope, arg, make = CASES[0]
    p = lower.Program(t, name, scope, arg)
    rows = make(4096)
    ref = [bits.interpreter(t, name, scope, arg, row) for row in rows]
    def plane(flags):
        return (ct.c_ushort*256)(*pack(flags))
    answers = [plane([v is True for v in ref]), plane([v != 'held' for v in ref])]
    tile = []
    for values, ok in p.encode(rows).values():
        tile.extend([(ct.c_int*4096)(*values), plane(ok)])
    src = intrinsics.source(p, 'avx512')
    src += src.split('{', 1)[0].replace('void kernel', 'void stream') + '{' + CONTROL
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path/'bench.c').write_text(src)
        subprocess.run(['gcc','-O3','-mavx512f','-shared','-fPIC','bench.c','-o','bench.so'],
                       cwd=tmp, check=True)
        lib = ct.CDLL(str(path/'bench.so'))
        lib.kernel.restype = lib.stream.restype = None
        print('rows,loop,MiB,min_Grows_s,median_Grows_s,max_Grows_s,median_useful_GB_s')
        for n in (2**15, 2**20, 2**24, 2**25):
            measure(lib, tile, answers, n)


if __name__ == '__main__':
    main()
