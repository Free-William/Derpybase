# SPDX-License-Identifier: Apache-2.0
"""Lower a fixed plan vocabulary to a specialized single-threaded C kernel."""
import csv
import ctypes as ct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from runner import run


def prepare(read, work, deep):
    with (here / 'plans.csv').open() as f:
        plan = next(row for row in csv.DictReader(f) if row['work'] == work)
    op = plan['op']
    value = int(plan['filter_value'])
    refresh = int(plan['refresh'])
    with tempfile.TemporaryDirectory() as d:
        lib = Path(d) / 'scan.so'
        subprocess.run(['cc', '-std=c11', '-O3', '-shared', '-fPIC',
                        '-D' + {'join': 'JOIN', 'group': 'GROUP', 'winner': 'WINNER'}[op],
                        f'-DVALUE={value}', f'-DDEEP={int(deep)}', f'-DREFRESH={refresh}',
                        str(here / 'scan.c'), '-o', str(lib)], check=True)
        scan = ct.CDLL(str(lib)).scan

    table = plan['table']
    width = 3 if op == 'winner' else 4
    arrays = []
    if op == 'group':
        arrays = read(table, 'category year status paid_cents')
        cat, year = arrays[:2]
        if np.any((cat < 0) | (cat > 3) | (year < 2022) | (year > 2026)):
            raise ValueError('group key outside scale kit')
    else:
        arrays = read('tall', 'robot attr county valid_from valid_to approved held rowno')
        robot, attr, county, _, _, ok = arrays[:6]
        if np.any((attr == 0) & ((county < -1) | (county > 87) | (ok < 0) | (ok > 1))):
            raise ValueError('invalid county or approval')
        if op == 'join':
            arrays += read(table, f"robot {plan['day']} month paid_cents")
            arrays += read('mm', 'robot month_day month')
            if refresh:
                arrays += read('claims_append', f"robot {plan['day']} month paid_cents")
            for idx in ([8, 12, 15] if refresh else [8, 12]):
                months = arrays[idx + 2]
                if np.any((months < 0) | (months >= 60)):
                    raise ValueError('invalid month')
    robots = [] if op == 'group' else [arrays[i] for i in (0, 8, 12, 15) if i < len(arrays)]
    if any(x.min(initial=0) < 0 for x in robots):
        raise ValueError('negative robot')
    nr = max((int(x.max(initial=0)) for x in robots), default=0) + 1
    ptrs = (ct.c_void_p * len(arrays))(*(x.ctypes.data for x in arrays))
    lengths = (ct.c_size_t * len(arrays))(*map(len, arrays))
    out = np.empty((5340, width), dtype=np.int64)
    scan.argtypes = [ct.c_int, ct.c_size_t, ct.POINTER(ct.c_void_p),
                     ct.POINTER(ct.c_size_t), ct.c_void_p]
    scan.restype = ct.c_int

    def invoke(init):
        # Retain the numpy buffers for the lifetime of the native pointers.
        keepalive = arrays
        n = scan(init, nr, ptrs, lengths, out.ctypes.data)
        if n < 0:
            raise MemoryError('scan allocation failed')
        return out[:n].copy()

    invoke(1)
    return lambda: invoke(0)


if __name__ == '__main__':
    run(prepare)
