# SPDX-License-Identifier: Apache-2.0
"""Small hand-counted cases independent of the scale generator."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

DATA = {
    'tall': dict(robot=[0, 0, 0, 0, 1, 2, 3], attr=[0, 0, 0, 0, 0, 1, 0],
                 county=[1, 2, 3, 4, 5, 6, -1], valid_from=[19520]*7,
                 valid_to=[19524, 19525, 19525, 19525, 19525, 19525, 19525],
                 approved=[1, 1, 0, 1, 0, 1, 1], held=[0, 0, 0, 1, 0, 0, 0],
                 rowno=list(range(7))),
    'claims': dict(robot=[0, 0, 1, 2], service_day=[19523, 19524, 19523, 19523],
                   month=[0, 0, 0, 0], paid_cents=[10, -10, 5, -5],
                   category=[0, 0, 1, 1], year=[2022]*4, status=[0, 1, 2, 0]),
    'mm': dict(robot=[0, 0], month_day=[19519, 19520], month=[1, 1]),
    'claims_append': dict(robot=[0, 4], service_day=[19525, 19523], month=[0, 2],
                          paid_cents=[7, 8]),
}
EXPECTED = {
    'W1': [(0,-1,0,0), (0,1,10,0), (0,2,0,0), (1,-1,0,1), (1,1,0,1), (1,2,0,1)],
    'W2': [(-1,1,1), (2,1,1), (5,0,1)],
    'W3': [(0,2022,10,1), (1,2022,0,2)],
}
EXPECTED['W4'] = [(0,-1,7,0)] + EXPECTED['W1'][1:] + [(2,-1,8,0)]


def read(table, names):
    return [np.array(DATA[table][key], np.int64 if key == 'paid_cents' else np.int32)
            for key in names.split()]


def test_plans():
    for name in ('t1962-array', 't1972-bitmaps', 't2011-compiled'):
        path = Path(__file__).parent / 'tries' / name / 'run.py'
        if not path.exists():
            continue
        spec = spec_from_file_location(name, path)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        for work, expected in EXPECTED.items():
            if name == 't1972-bitmaps' and work not in ('W2', 'W3'):
                continue
            for deep in (False, True):
                query = module.prepare(read, work, deep)
                for _ in range(2):
                    actual = sorted(map(tuple, query()))
                    assert actual == expected, (name, work, deep, actual)


if __name__ == '__main__':
    test_plans()
    print('edge cases passed')
