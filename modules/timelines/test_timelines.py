# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks the timeline rows hang together and the shared bench gives every engine the same answer at scale 1."""
import csv
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


def rows(name, base=os.path.join(HERE, 'rows')):
    return list(csv.DictReader(open(os.path.join(base, name), newline='')))


def test_rows():
    bad = []
    work = {w['id'] for w in rows('workloads.csv')}
    parts = {p['id'] for p in rows('parts.csv', os.path.join(ROOT, 'spec', 'footprint', 'rows'))}
    ground = {g['id'] for g in rows('ground.csv', os.path.join(ROOT, 'spec', 'footprint', 'rows'))}
    depths = {d['depth'] for d in rows('depths.csv', os.path.join(ROOT, 'modules', 'forks', 'rows'))}
    seen = set()
    for t in rows('tries.csv'):
        i = t['id']
        if i in seen:
            bad.append(f'{i}: duplicate id')
        seen.add(i)
        bad += [f'{i}: unknown workload {x}' for x in t['workloads'].split('|') if x not in work]
        bad += [f'{i}: unknown part {x}' for x in t['parts'].split('|') if x not in parts]
        bad += [f'{i}: unknown foundation {x}' for x in t['foundation'].split('|') if x not in ground]
        if t['status'] not in depths:
            bad.append(f'{i}: status {t["status"]} is not a forks depth')
        if t['status'] in ('tried', 'built', 'shipped') and not (t['command'] and t['path'] and os.path.exists(os.path.join(HERE, t['path']))):
            bad.append(f'{i}: {t["status"]} needs a command and a path that exists')
        if t['owner'] not in ('claude', 'antigravity', 'codex', 'any'):
            bad.append(f'{i}: owner {t["owner"]}')
    for w in rows('workloads.csv'):
        bad += [f'{w["id"]}: unknown part {x}' for x in w['parts'].split('|') if x not in parts]
    for e in rows('pipeline.csv'):
        if e['part'] not in parts:
            bad.append(f'{e["id"]}: unknown part {e["part"]}')
    assert not bad, bad


def test_bench_agrees():
    d = tempfile.mkdtemp()
    subprocess.run([sys.executable, 'make.py', '--scale', '1', '--out', d], cwd=HERE, check=True, capture_output=True)
    p = subprocess.run([sys.executable, 'bench.py', '--data', d, '--reps', '1', '--no-save'], cwd=HERE, check=True,
                       capture_output=True, text=True)
    lines = [ln for ln in p.stdout.splitlines() if ln.strip() and not ln.startswith('skipped')]
    assert lines and all('agree yes' in ln for ln in lines), p.stdout
    assert any(' example ' in ln for ln in lines), p.stdout


if __name__ == '__main__':
    test_rows()
    test_bench_agrees()
    print('ok 2/2')
