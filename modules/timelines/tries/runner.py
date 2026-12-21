# SPDX-License-Identifier: Apache-2.0
"""Benchmark adapter for the three single-threaded Codex timelines."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np


def run(prepare):
    _, directory, workload, reps, variant = sys.argv
    start = perf_counter()
    root = Path(directory)
    tables = json.loads((root / 'manifest.json').read_text())['tables']

    def read(table, names):
        spec = tables[table]
        result = []
        for name in names.split():
            if name not in spec['columns']:
                raise ValueError(name)
            kind = 'i64' if name == 'paid_cents' else 'i32'
            x = np.fromfile(root / f'{table}.{name}.{kind}',
                            dtype=np.int64 if kind == 'i64' else np.int32)
            if len(x) != spec['rows']:
                raise ValueError(f'bad length for {table}.{name}')
            result.append(x)
        return result

    query = prepare(read, workload, variant == '2')
    load = (perf_counter() - start) * 1000
    times = []
    for _ in range(int(reps)):
        start = perf_counter()
        answer = query()
        times.append((perf_counter() - start) * 1000)
    for row in answer:
        print(*row, sep=',')
    print(json.dumps(dict(load_ms=load, query_ms=times)), file=sys.stderr)
