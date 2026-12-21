# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The try contract, smallest form (W3 only, numpy). Not a timeline: copy it to tries/<your try>/ and replace the middle.
Reads the shared columns, prints the answer as integer CSV on stdout, one JSON line of timings on stderr."""
import argparse
import json
import os
import sys
import time

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--data')
ap.add_argument('--workload')
ap.add_argument('--reps', type=int, default=5)
a = ap.parse_args()
t = time.perf_counter()
col = lambda tb, c, k='i32': np.fromfile(os.path.join(a.data, f'{tb}.{c}.{k}'), dtype=np.int64 if k == 'i64' else np.int32)
cat, year, status, paid = col('claims', 'category'), col('claims', 'year'), col('claims', 'status'), col('claims', 'paid_cents', 'i64')
load = (time.perf_counter() - t) * 1000
qs = []
for _ in range(a.reps):
    t = time.perf_counter()
    keep = status != 1
    key = cat[keep] * 100 + (year[keep] - 2000)
    s = np.bincount(key, weights=paid[keep].astype(np.float64), minlength=400)  # float sums are exact below 2**53 cents
    n = np.bincount(key, minlength=400)
    qs.append((time.perf_counter() - t) * 1000)
for k in np.nonzero(n)[0]:
    print(f'{k // 100},{k % 100 + 2000},{int(s[k])},{n[k]}')
print(json.dumps({'load_ms': load, 'query_ms': qs}), file=sys.stderr)
