# SPDX-License-Identifier: Apache-2.0
"""Turn five recorded renders into one results.csv row on stdout."""
import argparse
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

from bi_reference import ROWS, read

ENGINES = ('studio-live', 'studio-rolled', 'tableau-live', 'tableau-hyper',
           'pbi-import', 'pbi-directquery',
           # engine time without render, for when the desktop clicks can't be driven
           'tableau-hyper-engine', 'tableau-hyper-agg-engine', 'pbi-import-engine',
           # the desktop apps' own logs: drawing included, opened by file without clicks
           'tableau-desktop-log', 'pbi-desktop-trace')


def median_times(runs, key):
    times = [run[key] for run in runs]
    if len(times) != 5 or any(type(t) not in (int, float) or t <= 0 or not math.isfinite(t)
                              for t in times):
        raise ValueError(f'expected five positive finite {key} timings')
    return min(times), statistics.median(times)


def strict_equal(a, b):
    """Deep JSON equality that rejects bool/int collisions (True == 1, False == 0) and NaN."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return False
    if isinstance(b, float) and math.isnan(b):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    return type(a) is type(b) and a == b


def score(capture, expected):
    move = capture['move']
    budget = int(read('interactions.csv')[move]['snappy_ms'])
    runs = capture['runs']
    best, median = median_times(runs, 'ms')
    if capture['engine'] not in ENGINES or not capture['source'].strip():
        raise ValueError('unknown engine or missing timing source')
    if not capture['machine'].strip():
        raise ValueError('missing machine')
    wrong = [i for i, run in enumerate(runs, 1) if not strict_equal(run['answer'], expected)]
    note = [capture['dataset'], 'source=' + capture['source'], 'reps=5',
            f'budget_ms={budget}', f'within_budget={median <= budget}']
    if move == 'I1':
        first = median_times(runs, 'first_ms')[1]
        if any(r['first_ms'] > r['ms'] for r in runs):
            raise ValueError('first tile after settled render')
        note.append(f'first_median_ms={first}')
    if move == 'I7':
        note.append(f'fps={1000/median:.3f}')
    if wrong:
        note.append('mismatch_runs=' + '|'.join(map(str, wrong)))
    return [capture['at'], capture['machine'], capture['scale'], move, capture['engine'],
            '', '', best, median, 'no' if wrong else 'yes', '', ' '.join(note)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('answers', type=Path)
    args = parser.parse_args()
    c = json.loads(args.capture.read_text(encoding='utf8'))
    datetime.datetime.fromisoformat(c['at'].replace('Z', '+00:00'))
    with (ROWS / 'bi_reference.csv').open(newline='') as f:
        receipt, = [r for r in csv.DictReader(f) if r['dataset'] == c['dataset']
                    and r['scale'] == str(c['scale']) and r['move'] == c['move']]
    raw = (args.answers / (receipt['move'] + '.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != receipt['sha256']:
        raise ValueError('reference differs from the recorded input round')
    csv.writer(sys.stdout, lineterminator='\n').writerow(score(c, json.loads(raw)))


if __name__ == '__main__':
    main()
