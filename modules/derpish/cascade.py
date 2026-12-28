"""Sandbox worked example. Only overflow crosses the pipe."""
import csv
from pathlib import Path

import derpish as d

SCOPE = 'business/rain tank'
ROUTE = ('first tank', SCOPE)
TANK = [(name, SCOPE) for name in ('water over full', 'water still short', 'water left after use')]


def language():
    lang = d.Language(packs=['rain-tank'])
    folder = Path(__file__).with_name('examples') / 'cascade'
    with (folder / 'programs.csv').open(encoding='utf-8', newline='') as f:
        lang.programs[ROUTE], = csv.DictReader(f)
    with (folder / 'steps.csv').open(encoding='utf-8', newline='') as f:
        lang.steps[ROUTE] = list(csv.DictReader(f))
    return lang


def replay(capacity, opening, days, *, lang=None, step=None):
    """Replay (inlet, rain, draw A, draw B) days. Return waste, shortages A/B and levels A/B."""
    if lang is None:
        lang = language()
    if step is None:
        def step(cap, start, rain, draw):
            line = dict(capacity=cap, opening=start, rain=rain, demand=draw)
            return [d.run(lang, *key, {'line': line}, data='sandbox') for key in TANK]

    level = list(opening)
    missed = [0, 0]
    waste = 0
    for inlet, rain, draw_a, draw_b in days:
        first = d.run(lang, *ROUTE, {'line': {'side': inlet}}, data='sandbox')
        if isinstance(first, d.Held):
            return first
        for i in (first, 1-first):
            result = step(capacity[i], level[i], rain, (draw_a, draw_b)[i])
            for value in result:
                if isinstance(value, d.Held):
                    return value
            rain, short, level[i] = result
            missed[i] += short
        waste += rain
    return waste, *missed, *level
