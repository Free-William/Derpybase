# SPDX-License-Identifier: Apache-2.0
"""M7. Vertical bit slices, one arbitrary-width Python integer per bit position."""
from verified_roll import checked_number


def pack(values):
    planes = [0] * 16
    valid = 0
    for i, value in enumerate(values):
        if checked_number(value) is None:
            continue
        valid |= 1 << i
        # Bias two's complement so unsigned order gives signed order.
        for j in range(16):
            planes[j] |= (((value + 32768) >> j) & 1) << i
    return planes, valid


def broadcast(value, mask):
    return [mask if (value + 32768) & (1 << j) else 0 for j in range(16)], mask


def at_least(left, right):
    a, av = left
    b, bv = right
    equal = known = av & bv
    greater = 0
    for x, y in zip(reversed(a), reversed(b)):
        greater |= equal & x & ~y
        equal &= ~(x ^ y)
        if not equal:
            break
    return greater | equal, known


def borrow_free(left, right):
    """Alternative fork. Subtract from low to high, retaining only borrow bits."""
    a, av = left
    b, bv = right
    borrow = 0
    for x, y in zip(a, b):
        borrow = (~x & y) | (~(x ^ y) & borrow)
    known = av & bv
    return known & ~borrow, known


def sliced(plan, rows, compare=at_least):
    mask = (1 << len(rows)) - 1
    env = {}
    for name, op, args in plan:
        if op == "field":
            env[name] = pack(row.get(args[0]) for row in rows)
        elif op == "at least":
            env[name] = compare(*(broadcast(x, mask) if type(x) is int else env[x]
                                  for x in args))
        else:
            (test, valid), (yes, yk), (no, nk) = map(env.get, args)
            other = valid & ~test
            env[name] = (test & yes | other & no, test & yk | other & nk)
    yes, known = env["answer"]
    return [bool(yes >> i & 1) if known >> i & 1 else "held" for i in range(len(rows))]
