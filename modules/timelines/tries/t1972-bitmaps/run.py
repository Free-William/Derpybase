# SPDX-License-Identifier: Apache-2.0
"""Packed bit planes as Python integers, low bit first."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runner import run


def pack(mask):
    return int.from_bytes(np.packbits(mask, bitorder='little').tobytes(), 'little')


def indices(bits, size):
    buf = bits.to_bytes((size + 7) // 8, 'little')
    return np.flatnonzero(np.unpackbits(np.frombuffer(buf, np.uint8), bitorder='little'))


def prepare(read, work, deep):
    if work == 'W2':
        r, a, c, lo, hi, ok, held, seq = read(
            'tall', 'robot attr county valid_from valid_to approved held rowno')
        if deep:
            order = np.lexsort((seq, lo, ok, r))
            r, a, c, lo, hi, ok, held = (x[order] for x in (r, a, c, lo, hi, ok, held))
        available = pack(a == 0) & ~pack(held != 0)
        approved = pack(ok == 1)
        counties = {v: pack(c == v) for v in np.unique(c[a == 0])}

        def winners():
            candidates = available & pack(lo <= 19523) & pack(hi > 19523)
            j = indices(candidates, len(r))
            if not j.size:
                return []
            if not deep:
                j = j[np.lexsort((seq[j], lo[j], ok[j], r[j]))]
            mask = np.zeros(len(r), bool)
            mask[j[np.r_[r[j[1:]] != r[j[:-1]], True]]] = True
            chosen = pack(mask)
            return [(v, flag, n) for flag, subset in
                    ((0, chosen & ~approved), (1, chosen & approved))
                    for v, plane in counties.items() if (n := (subset & plane).bit_count())]
        return winners

    cat, year, status, paid = read('claims', 'category year status paid_cents')
    cats = {v: pack(cat == v) for v in np.unique(cat)}
    years = {v: pack(year == v) for v in np.unique(year)}
    active = pack(status != 1)
    if deep:
        # Minimum-offset encoding also covers negative reversals. Unsigned
        # subtraction preserves the full distance between int64 endpoints.
        low = int(paid.min(initial=0))
        offset = paid.view(np.uint64) - np.uint64(low % 2**64)
        planes = [pack((offset >> b) & 1)
                  for b in range(int(offset.max(initial=0)).bit_length())]

    def groups():
        out = []
        for category, plane in cats.items():
            eligible = active & plane
            for year, year_plane in years.items():
                bits = eligible & year_plane
                if bits:
                    n = bits.bit_count()
                    if deep:
                        total = low * n + sum((bits & p).bit_count() << b
                                              for b, p in enumerate(planes))
                    else:
                        total = paid[indices(bits, len(paid))].sum()
                    out.append((category, year, total, n))
        return out
    return groups


if __name__ == '__main__':
    run(prepare)
