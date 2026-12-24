"""Write the offline C05 fixture to stdout."""
import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
ux = here.parents[1] / 'semantic-layer/ux'


def rows(name):
    with (ux / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


data = dict(moves=rows('dash/moves'), keys=rows('dash/move_keys'),
            tunings=rows('dash/move_tunings'), hold_locks=rows('forms/hold_locks'))
print((here / 'fixture.html').read_text(encoding='utf8').replace(
    '/*ROWS*/', json.dumps(data).replace('<', r'\u003c')))
