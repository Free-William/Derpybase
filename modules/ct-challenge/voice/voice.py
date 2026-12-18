"""Render a fixed blind trial or diff one independent reader's JSON answer."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
ORDER = 'QF MB HK ST DX NR'.split()


def trial():
    with (ROOT / 'cases.csv').open(newline='', encoding='utf8') as f:
        for ids, row in zip(ORDER, csv.DictReader(f), strict=True):
            args = json.loads(row['args'])
            for key, arm in zip(ids, ('plain', 'critter')):
                yield key, arm, row['question'], row[arm].format(*args), [row['op'], *args]


def score(answers):
    rows = list(trial())
    if set(answers) != {r[0] for r in rows}:
        raise ValueError('Supply all twelve IDs exactly once')
    for arm in ('plain', 'critter'):
        hits = sharp = charm = 0
        for key, variant, _, _, expected in rows:
            if arm != variant:
                continue
            actual, rating, correct = answers[key]
            if type(rating) != int or not 1 <= rating <= 5 or type(correct) != bool:
                raise ValueError(key)
            if json.dumps(expected) == json.dumps(actual):
                hits += 1
            else:
                print(key, 'expected', expected, 'received', actual)
            sharp += correct
            charm += rating
        print(arm, 'exact', hits, '/6  charm', round(charm/6, 2), '/5  sharp', sharp, '/6')


if __name__ == '__main__':
    if len(sys.argv) > 1:
        score(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
    else:
        for key, _, question, reply, _ in sorted(trial()):
            print(f'**{key}** {question}\n\n{reply}\n')
