# SPDX-License-Identifier: Apache-2.0
"""Manual blind fork checks. Run python3 check_roll.py from this directory."""
from itertools import product
from random import Random

from verified_roll import KEY, COLUMNS, bits, verify, scalar
from sliced_roll import sliced, borrow_free


def check(language, rows):
    plan = verify(language, bits.pack_program(language, KEY), COLUMNS)
    expected = [bits.interpreter(language, *KEY, "roll", r) for r in rows]
    for got in ([scalar(plan, r) for r in rows], sliced(plan, rows),
                sliced(plan, rows, borrow_free)):
        assert len(got) == len(expected)
        for i, (g, e) in enumerate(zip(got, expected)):
            assert type(g) is type(e) and g == e, (i, rows[i], g, e)
    print(len(plan), "steps", len(rows), "rows", expected.count("held"), "held")


def reject(language, data, columns=COLUMNS):
    try:
        verify(language, data, columns)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance")


if __name__ == "__main__":
    T = bits.dl.Language(packs=bits.PACKS)
    blob = bits.pack_program(T, KEY)
    for i in range(len(blob)):
        reject(T, blob[:i])
    reject(T, blob + b'\0')
    reject(T, blob, COLUMNS[:2])
    reject(T, b'\0' * 4097)
    original = T.steps[KEY]
    for index, changes in [
        (0, dict(args="roll|die")), (1, dict(name="die")),
        (3, dict(args="die up|1")), (3, dict(args="answer|1")),
        (3, dict(args="die")), (3, dict(args="die|32768")),
        (3, dict(word="plus")), (3, dict(word=KEY[0])),
        (9, dict(args="die|die up|die down")), (-1, dict(name="other")),
    ]:
        T.steps[KEY] = original.copy()
        T.steps[KEY][index] = dict(original[index], **changes)
        reject(T, bits.pack_program(T, KEY))
    T.steps[KEY] = original + [dict(original[0], name=f"extra {i}") for i in range(51)]
    reject(T, bits.pack_program(T, KEY))
    T.steps[KEY] = original
    print(len(blob), "prefixes and 14 other rejections")
    choices = [None, -32768, -1, 0, 1, 6, 7, 10, 11, 32767]
    rows = [dict(zip(COLUMNS, v)) for v in product(choices, repeat=3)]
    for n in (0, 1, 63, 64, 65):
        check(T, bits.rolls(n))
    check(T, rows + bits.rolls(20000))
    print("M8", [bits.interpreter(T, *KEY, "roll", dict(zip(COLUMNS, v)))
                 for v in [(4, 3, 9), (7, None, 9), (4, None, 9)]])
    # Replace the in-memory program for both interpreter and bytecode producer.
    T.steps[KEY] = original[:2] + [dict(original[3], step="3", name="answer", args="die|first")]
    rng = Random(42)
    pairs = list(product(choices, repeat=2))
    pairs.extend((rng.randrange(-32768, 32768), rng.randrange(-32768, 32768))
                 for _ in range(10000))
    check(T, [dict(zip(COLUMNS, p)) for p in pairs])
