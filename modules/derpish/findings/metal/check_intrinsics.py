# SPDX-License-Identifier: Apache-2.0
"""Run on AVX-512 Linux with gcc, zig cc and qemu-aarch64-static (ARM correctness only)."""
import subprocess
import sys
import tempfile
from pathlib import Path

import intrinsics
import lower
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bits

CASES = [('is a fair roll', 'games/ironsworn/workshop', 'roll', bits.rolls),
         ('action roll', 'games/ironsworn', 'roll', lambda n: bits.rolls(n, seed=8)),
         ('is risky', 'games/river bank', 'place', bits.places)]


def pack(seq):
    return [sum(int(v) << j for j, v in enumerate(seq[i:i+16])) for i in range(0, len(seq), 16)]


def fixture(p, rows, ref, family):
    x86 = family == 'avx512'
    n = len(rows)
    storage = intrinsics.ABI[family][3]
    kind = next(s['kind'] for s in p.steps if s['name'] == p.answer)
    data, args = [], []

    def array(typ, name, values):
        data.append(f'static {typ} {name}[{n+16}]={{' + ','.join(map(str, values)) + '};')

    for j, (values, ok) in enumerate(p.encode(rows).values()):
        array('int', f'x{j}', values)
        array(storage, f'k{j}', pack(ok) if x86 else map(int, ok))
        args.extend([f'x{j}', f'k{j}'])
    # Decode numeric text codes with the same dictionary as the input encoder.
    def expected(v):
        if v == 'held':
            return 0
        return p.words.code[v] if isinstance(v, str) else int(v)
    array('int', 'present', (int(v != 'held') for v in ref))
    array('int', 'want', map(expected, ref))
    read = lambda a: f'(({a}[j/16]>>(j%16))&1)' if x86 else f'!!{a}[j]'
    answer = read('yes') if kind == 'bits' else 'val[j]'
    data.append(f"""
static {storage} yes[{n+16}],known[{n+16}];
static int val[{n+16}];
int check(void) {{
    kernel({','.join(args)}, {n}, yes, known, val);
    for (int j=0;j<{n};j++) {{
        if ({read('known')} != present[j]) return 1;
        if (present[j] && {answer} != want[j]) return 2;
    }}
    return 0;
}}
""")
    data.append('int main(void){return check();}' if x86 else r'''
void _start(void) {
    register long rc asm("x0") = check();
    asm volatile("mov x8,#93\nsvc #0" :: "r"(rc) : "x8","memory");
    __builtin_unreachable();
}''')
    return '\n'.join(data)


def main():
    t = lower.dl.Language(packs=bits.PACKS)
    print('program,family,rows,held,agree')
    # Exercise subtraction and direct equality absent from the three reference programs.
    key = ('different dice', 'test')
    t.programs[key] = dict(program=key[0], scope=key[1], takes='roll', gives='answer')
    steps = [('a', 'field', 'roll|"action die"'), ('b', 'field', 'roll|"challenge one"'),
             ('delta', 'minus', 'a|b'), ('same', 'is', 'delta|0'), ('answer', 'not', 'same')]
    t.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=n, word=w, args=a)
                    for i, (n, w, a) in enumerate(steps, 1)]
    for name, scope, arg, make in CASES + [(*key, 'roll', bits.rolls)]:
        p = lower.Program(t, name, scope, arg)
        rows = make(4099)
        ref = [bits.interpreter(t, name, scope, arg, r) for r in rows]
        for family in intrinsics.ABI:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                (path/'kernel.c').write_text(intrinsics.source(p, family))
                driver = fixture(p, rows, ref, family)
                proto = intrinsics.source(p, family).splitlines()[1].split('{')[0] + ';'
                (path/'check.c').write_text(proto + '\n' + driver)
                if family == 'avx512':
                    cc, runners = ['gcc', '-mavx512f'], [[]]
                else:
                    cpu = 'generic+sve2' if family == 'sve' else 'generic'
                    cc = ['zig','cc','-target','aarch64-linux-musl','-mcpu='+cpu,
                          '-ffreestanding','-nostdlib','-static']
                    runners = [['qemu-aarch64-static','-cpu',f'max,sve-max-vq={vq}']
                               for vq in ([1, 3, 8] if family == 'sve' else [1])]
                subprocess.run(cc + ['-O3','kernel.c','check.c','-o','check'], cwd=tmp, check=True)
                for runner in runners:
                    subprocess.run(runner + ['./check'], cwd=tmp, check=True)
                print(name, family, len(rows), ref.count('held'), len(rows), sep=',', flush=True)


if __name__ == '__main__':
    main()
