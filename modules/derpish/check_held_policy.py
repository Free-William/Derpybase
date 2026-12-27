"""Run the same held-input census on all three Python paths. Exit nonzero on gaps."""
import csv
import datetime as dt
import sys
from pathlib import Path

import derpish as dl
from test_all_holds import program
from test_counted_totals import paths


def census():
    with Path(__file__).with_name('rows').joinpath('held-policy.csv').open() as f:
        rule, = csv.DictReader(f)
    t = dl.Language()
    defaults = {'number': 1, 'thing': 1, 'text': 'x', 'name': 'x', 'day': dt.date(2024,1,1),
                'list': [1], 'groups': {'x':[1]}, 'yes or no': True, 'month': '2024-01', 'form':'iso'}
    for word, spec in t.words.items():
        slots = spec['takes'].split('|')
        names = ['always' if slot == 'program' else 'v%d' % i for i,slot in enumerate(slots)]
        values = {n:defaults[s] for n,s in zip(names,slots) if s != 'program'}
        key = program(t, 'probe held input', '|'.join(values), [('answer',word,'|'.join(names))])
        t.programs[key].update(approval='proposed',origin='inferred',approved_by='')
        for engine,fn,H in paths(t,key):
            for name in values:
                inputs = dict(values)
                inputs[name] = H('probe reason','missing')
                try:
                    # Proposed programs run only on sandbox data.
                    result = (dl.run(t,*key,inputs,data='sandbox') if engine=='run' else fn(**inputs))
                    status = ('preserved' if isinstance(result,H) and 'probe reason' in result.note
                              else 'inspect '+type(result).__name__)
                except Exception as exc:
                    status = 'raised '+type(exc).__name__
                yield rule['rule'],word,name,engine,status


if __name__ == '__main__':
    out = csv.writer(sys.stdout)
    out.writerow(['rule','word','input','engine','status'])
    gaps = 0
    for row in census():
        out.writerow(row)
        gaps += row[-1] != 'preserved'
    sys.exit(int(bool(gaps)))
