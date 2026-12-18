# SPDX-License-Identifier: Apache-2.0
"""Emit C from lower.Program. Pad fixed-width buffers to a vector, ignore extra output lanes.
Validity and boolean buffers are packed low bit first on x86, uint32 per lane on ARM.
NEON true is all ones. Only test arithmetic in signed 32-bit range.
"""
import ast
import csv
from functools import reduce
from pathlib import Path

# header, value, predicate, storage, stride, active predicate
ABI = {
    'avx512': ('immintrin.h', '__m512i', '__mmask16', 'unsigned short', '16', '0xffff'),
    'neon': ('arm_neon.h', 'int32x4_t', 'uint32x4_t', 'unsigned', '4', 'vdupq_n_u32(~0u)'),
    'sve': ('arm_sve.h', 'svint32_t', 'svbool_t', 'unsigned', 'svcntw()', 'svwhilelt_b32_u64(i,n)'),
}


def source(p, family):
    header, vector, mask, storage, stride, active = ABI[family]
    with Path(__file__).with_name('intrinsics.csv').open() as f:
        ops = {r['primitive']: r[family] for r in csv.DictReader(f)}

    def op(name, *args):
        return ops[name].format(*args)

    names = {s['name']: 's%d' % j for j, s in enumerate(p.steps)}
    params = [f'const int *x{j}, const {storage} *k{j}' for j in range(len(p.inputs))]
    params.append(f'unsigned long n, {storage} *yes, {storage} *known, int *val')
    lines = [f'#include <{header}>', 'void kernel(' + ', '.join(params) + ') {',
             f'  for(unsigned long i=0; i<n; i+={stride}) {{', f'    {mask} pg = {active};']

    def leaf(x, boolean=False):
        if x is None or x[0] == 'all':
            return 'pg' if x else op('invert', 'pg')
        kind, v = x
        if kind == 'const':
            if boolean:
                return 'pg' if v else op('invert', 'pg')
            return op('splat', v)
        if kind == 'input':
            return op('load', f'x{p.inputs.index(v)}+i')
        if kind == 'valid':
            return op('present', f'k{p.inputs.index(v)}')
        if kind == 'list':
            return v
        return names[v] + {'known': 'k', 'yes': 'y', 'lane': 'v'}[kind]

    def expr(node):
        if isinstance(node, ast.Name):
            return 'pg' if node.id == 'all' else leaf(leaves[node.id], node.id.startswith('y'))
        if isinstance(node, ast.BinOp):
            name = {ast.BitAnd: 'and', ast.BitOr: 'or'}[type(node.op)]
            return op(name, expr(node.left), expr(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return op('invert', expr(node.operand))
        if isinstance(node, ast.Call):
            args = [expr(a) for a in node.args]
            if node.func.id == 'member':
                tests = [op('member', args[0], op('splat', v)) for v in args[1]]
                return reduce(lambda a, b: op('or', a, b), tests, op('invert', 'pg'))
            return op(node.func.id, *args)
        raise ValueError(ast.dump(node))

    for step in p.steps:
        name = names[step['name']]
        leaves = step.get('leaves')
        render = leaf if step['word'] == 'field' else expr
        lines.append(f"    {mask} {name}k = {render(step['known'])};")
        bits = step['kind'] == 'bits'
        typ, suffix, key = (mask, 'y', 'yes') if bits else (vector, 'v', 'value')
        lines.append(f'    {typ} {name}{suffix} = {render(step[key])};')
        if step['name'] == p.answer:
            lines.append('    ' + op('mask_store', 'known', name+'k') + ';')
            lines.append('    ' + op('mask_store' if bits else 'store', 'yes' if bits else 'val', name+suffix) + ';')
    return '\n'.join(lines + ['  }', '}', ''])
