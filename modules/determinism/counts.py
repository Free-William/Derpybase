# SPDX-License-Identifier: Apache-2.0
"""Refresh live kernel counts from three successful CI logs. Historical evidence stays dated."""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV = HERE / 'rows/counts.csv'
DOC = HERE.parents[1] / 'kernel/README.md'


def parse(suite, mutations, semantic):
    def one(pattern, log):
        matches = re.findall(pattern, log, re.M)
        if len(matches) != 1 or not all(map(int, matches[0])):
            raise ValueError('expected one nonempty passing summary')
        return matches[0]
    tests, checks = one(r'^(\d+) tests, (\d+) checks, 0 failed$', suite)
    total, killed = one(r'^(\d+) mutations, (\d+) killed, 0 problems$', mutations)
    if total != killed:
        raise ValueError('surviving mutation')
    st, sc = one(r'^(\d+) tests, (\d+) checks, 0 failed$', semantic)
    return dict(tests=tests, checks=checks, mutations=total, semantic_tests=st, semantic_checks=sc)


def render(doc, row):
    for command, pattern, text in [
        ('test_derpybase_mini.py', r'\d+ tests, \d+ checks', '{tests} tests, {checks} checks'),
        ('test_semantic_layer.py', r'\d+ tests, \d+ checks', '{semantic_tests} tests, {semantic_checks} checks'),
        ('mutations.py', r'\d+ deliberate breaks', '{mutations} deliberate breaks'),
    ]:
        prefix = r'^(python3? ' + re.escape(command) + r' +# )'
        doc, n = re.subn(prefix + pattern, lambda m: m[1] + text.format(**row), doc, flags=re.M)
        if not n or n != len(re.findall(prefix, doc, re.M)):
            raise ValueError('missing or changed count slot for ' + command)
    return doc


if __name__ == '__main__':
    if len(sys.argv) > 1:
        row = parse(*(Path(p).read_text(encoding='utf8') for p in sys.argv[1:]))
        with CSV.open('w', encoding='utf8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=row, lineterminator='\n')
            writer.writeheader()
            writer.writerow(row)
    with CSV.open(encoding='utf8', newline='') as f:
        row, = csv.DictReader(f)
    DOC.write_text(render(DOC.read_text(encoding='utf8'), row), encoding='utf8', newline='\n')
