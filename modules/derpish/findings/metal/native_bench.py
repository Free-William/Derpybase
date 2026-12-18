# SPDX-License-Identifier: Apache-2.0
"""Print a standalone C benchmark with interpreter answers baked in."""
import argparse
from pathlib import Path

from check_intrinsics import CASES, bits, intrinsics, lower, pack
from roofline import CONTROL


def generate(target):
    family = 'sve' if target == 'sve2' else target
    packed = family == 'avx512'
    t = lower.dl.Language(packs=bits.PACKS)
    name, scope, arg, make = CASES[0]
    p = lower.Program(t, name, scope, arg)
    rows = make(4096)
    answers = [bits.interpreter(t, name, scope, arg, r) for r in rows]
    src = intrinsics.source(p, family)
    print('#define _POSIX_C_SOURCE 200809L')
    print(src)
    print(src.split('{', 1)[0].replace('void kernel', 'void stream') + '{')
    if family == 'sve':
        # Keep the control tail predicated too, including non-power-of-two widths.
        print("""
    for (unsigned long i=0; i<n; i+=svcntw()) {
        svbool_t pg = svwhilelt_b32_u64(i,n);
        svint32_t ab = sveor_s32_x(pg,svld1_s32(pg,x0+i),svld1_s32(pg,x1+i));
        svbool_t ge = svcmpge_s32(pg,ab,svld1_s32(pg,x2+i));
        svst1_u32(pg,yes+i,svdup_n_u32_z(ge,1));
        svuint32_t kk = sveor_u32_x(pg,svld1_u32(pg,k0+i),svld1_u32(pg,k1+i));
        svst1_u32(pg,known+i,sveor_u32_x(pg,kk,svld1_u32(pg,k2+i)));
    }
}""")
    else:
        print(CONTROL if packed else """
    for (unsigned long i=0; i<n; ++i) {
        yes[i] = (x0[i] ^ x1[i]) >= x2[i];
        known[i] = k0[i] ^ k1[i] ^ k2[i];
    }
}""")
    print(f'typedef {intrinsics.ABI[family][3]} flag;')
    print(f'#define TARGET "{target}"')
    print('#define GROUP', 16 if packed else 1)

    def array(typ, label, values):
        print(f'static const {typ} {label}[] = {{' + ','.join(map(str, values)) + '};')

    def plane(label, flags, true=1):
        array('flag', label, pack(flags) if packed else [true if f else 0 for f in flags])

    columns = list(p.encode(rows).values())
    for j, (values, ok) in enumerate(columns):
        array('int', f'd{j}', values)
        plane(f'm{j}', ok)
    true = '0xffffffffu' if family == 'neon' else 1
    plane('result', [v is True for v in answers], true)
    plane('valid', [v != 'held' for v in answers], true)
    (a, b, c), (ka, kb, kc) = zip(*columns)
    plane('cheap', [(x ^ y) >= z for x, y, z in zip(a, b, c)])
    plane('xor_ok', [bool(x) ^ bool(y) ^ bool(z) for x, y, z in zip(ka, kb, kc)])
    print(Path(__file__).with_suffix('.c.in').read_text())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['avx512', 'neon', 'sve2'])
    generate(parser.parse_args().target)
