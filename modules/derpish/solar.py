"""Sandbox adapter for the proposed solar pack. All results use the input unit."""
import csv
from fractions import Fraction
from pathlib import Path

import derpish as d

PROGRAMS = [(name, 'business/solar') for name in
            ('generation over capacity', 'load still short', 'stored energy left')]
with (Path(__file__).parent / 'packs/solar/units.csv').open(encoding='utf-8') as source:
    UNITS = {row['unit']: row for row in csv.DictReader(source)}


def replay(capacity, opening, events, unit, step=None):
    """Replay ordered (generation or load, amount) pairs. Return curtailed, unmet, stored."""
    if unit not in UNITS:
        raise ValueError('expected Wh or kWh')
    row = UNITS[unit]
    factor = int(row['wh_per_unit'])
    stored, generation, load = (int(row[k + '_ticks_per_wh']) for k in ('stored', 'generation', 'load'))

    def wh(value):
        if type(value) not in (int, str):
            raise ValueError('use a whole number or exact text')
        amount = Fraction(value) * factor
        if amount.denominator != 1 or not 0 <= amount <= (2**63-1)//max(stored, generation, load):
            raise ValueError('expected nonnegative whole Wh within tick range')
        return int(amount)

    limit, state = wh(capacity)*stored, wh(opening)*stored
    if state > limit:
        raise ValueError('opening exceeds capacity')
    if step is None:
        lang = d.Language(packs=['solar'])

        def step(line):
            return [d.run(lang, *key, {'line': line}, data='sandbox') for key in PROGRAMS]

    spill = unmet = 0
    for kind, amount in events:
        if kind not in ('generation', 'load'):
            raise ValueError('unknown solar event')
        line = dict(capacity=limit, opening=state, generation=0, load=0)
        line[kind] = wh(amount)
        over, short, state = step(line)
        for result in (over, short, state):
            if isinstance(result, d.Held):
                raise ValueError(result.note)
        spill += over
        unmet += short
    return (Fraction(spill, factor*generation), Fraction(unmet, factor*load),
            Fraction(state, factor*stored))
