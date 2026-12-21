# SPDX-License-Identifier: Apache-2.0
"""Array grade, ragged interval gather and exact dense reductions."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runner import run


def reduce(keys, weights, size):
    # Bincount uses doubles. Only take that path when every partial sum
    # is exactly representable, including in the presence of reversals.
    if len(weights) and max(abs(int(weights.min())), abs(int(weights.max()))) * len(weights) > 2**53:
        out = np.zeros(size, np.int64)
        np.add.at(out, keys, weights)
        return out
    return np.bincount(keys, weights, minlength=size).astype(np.int64)


def prepare(read, work, deep):
    if work == 'W3':
        cat, year, status, paid = read('claims', 'category year status paid_cents')
        def project():
            return np.where(status == 1, 20, cat * 5 + year - 2022)
        if deep:
            codes = project()

        def groups():
            k = codes if deep else project()
            count = np.bincount(k, minlength=21)
            total = reduce(k, paid, 21)
            i = np.flatnonzero(count[:20])
            return np.column_stack((i // 5, i % 5 + 2022, total[i], count[i]))
        return groups

    r, a, c, lo, hi, ok, held, seq = read(
        'tall', 'robot attr county valid_from valid_to approved held rowno')
    valid = (a == 0) & (held == 0)
    if work == 'W2':
        def rank():
            j = np.flatnonzero(valid & (lo <= 19523) & (hi > 19523))
            return j[np.lexsort((seq[j], lo[j], ok[j], r[j]))]
        if deep:
            order = rank()

        def winners():
            j = order if deep else rank()
            i = j[np.flatnonzero(np.r_[r[j[1:]] != r[j[:-1]], True])] if j.size else j
            n = np.bincount((c[i] + 1) * 2 + ok[i])
            b = np.flatnonzero(n)
            return np.column_stack((b // 2 - 1, b % 2, n[b]))
        return winners

    j = np.flatnonzero(valid & (ok == 1) & (c >= 0))
    j = j[np.argsort(r[j], kind='stable')]
    robots = r[j]

    def project(facts):
        # Expand all candidate spans, including overlapping approvals.
        robot, day, month = facts[:3]
        start = robots.searchsorted(robot)
        lengths = robots.searchsorted(robot, side='right') - start
        f = np.repeat(np.arange(robot.size), lengths)
        span = j[np.arange(f.size) + (start + lengths - lengths.cumsum())[f]]
        hit = (lo[span] <= day[f]) & (day[f] < hi[span])
        f = f[hit]
        missing = np.ones(robot.size, bool)
        missing[f] = False
        return (np.r_[month[f] * 89 + c[span[hit]] + 1, month[missing] * 89],
                np.r_[f, np.flatnonzero(missing)])

    def payment(facts):
        k, idx = project(facts)
        return k, facts[3][idx]

    def result(paid, present, members):
        i = np.flatnonzero(present | (members > 0))
        return np.column_stack((i // 89, i % 89 - 1, paid[i], members[i]))

    claims = read('claims', 'robot service_day month paid_cents')
    mm = read('mm', 'robot month_day month')
    size = 60 * 89
    if deep:
        prepared = payment(claims), project(mm)[0]

    def base():
        (k, w), m = prepared if deep else (payment(claims), project(mm)[0])
        return reduce(k, w, size), np.bincount(k, minlength=size) > 0, np.bincount(m, minlength=size)

    if work == 'W1':
        return lambda: result(*base())
    paid, present, members = base()
    batch = read('claims_append', 'robot service_day month paid_cents')

    def refresh():
        k, w = payment(batch)
        return result(paid + reduce(k, w, size),
                      present | (np.bincount(k, minlength=size) > 0), members)
    return refresh


if __name__ == '__main__':
    run(prepare)
