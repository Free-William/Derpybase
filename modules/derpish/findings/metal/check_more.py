# SPDX-License-Identifier: Apache-2.0
"""Manual extension to check_roll.py. Run beside verified_roll and sliced_roll."""
from copy import copy
from itertools import product
from random import Random
from statistics import median
from timeit import repeat

from verified_roll import bits, KEY, COLUMNS, verify, scalar
from sliced_roll import at_least, borrow_free, pack


def edits(language):
    data = bits.pack_program(language, KEY)
    rows = [dict(zip(COLUMNS, v)) for v in product([None, -1, 0, 1, 6, 7, 10, 11], repeat=3)]
    accepted = changed = 0
    original = [bits.interpreter(language, *KEY, "roll", row) for row in rows]
    for i in range(len(data)*8):
        blob = bytearray(data)
        blob[i//8] ^= 1 << (i % 8)
        try:
            plan = verify(language, bytes(blob), COLUMNS)
        except ValueError:
            continue
        accepted += 1
        other = copy(language)
        other.steps = dict(language.steps)
        other.steps[KEY] = bits.unpack_program(language, KEY, bytes(blob))
        ref = [bits.interpreter(other, *KEY, "roll", row) for row in rows]
        got = [scalar(plan, row) for row in rows]
        assert got == ref, i
        changed += ref != original
    print(len(data)*8, accepted, changed, len(rows))


def timings(language):
    steps = language.steps[KEY]
    language.steps[KEY] = steps[:2] + [dict(steps[3], step="3", name="answer", args="die|first")]
    rng = Random(73)
    for n in (64, 1024, 4096):
        a, b = [[rng.randint(-32768, 32767) if rng.randrange(10) else None
                 for _ in range(n)] for _ in range(2)]
        ref = [bits.interpreter(language, *KEY, "roll", dict(zip(COLUMNS, v))) for v in zip(a,b)]
        left, right = pack(a), pack(b)
        for fn in (at_least, borrow_free):
            yes, known = fn(left, right)
            assert [bool(yes >> i & 1) if known >> i & 1 else "held" for i in range(n)] == ref
        for label, fn, count in [('pack both',lambda: (pack(a),pack(b)), 5),
                                 ('high',lambda: at_least(left,right), 1000),
                                 ('borrow',lambda: borrow_free(left,right), 1000)]:
            print(n, label, round(median(repeat(fn, number=count, repeat=7))*1e6/count, 3), ref.count('held'))


if __name__ == "__main__":
    T = bits.dl.Language(packs=bits.PACKS)
    edits(T)
    timings(T)
