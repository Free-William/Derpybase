"""Sandbox adapter for an invented two-tank forecast. No live inputs."""
import csv
from itertools import product
from pathlib import Path

import derpish


def rows(name):
    with Path(__file__).with_name(name + '.csv').open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def within(values, bounds, low=0):
    return (isinstance(values, (tuple, list)) and len(values) == len(bounds)
            and all(type(x) is int and low <= x <= high for x, high in zip(values, bounds)))


def flow(caps, start, day, first):
    """Fill the chosen tank, then the other, before either draw."""
    remaining = day[0]
    balance = list(start)
    for i in (first, 1-first):
        added = min(caps[i]-start[i], remaining)
        remaining -= added
        balance[i] += added - day[i+1]
    return tuple(max(x, 0) for x in balance), sum(max(-x, 0) for x in balance)


class Forecast:
    key = ('day name', 'tables')

    def __init__(self, scope, context=None):
        self.scope = scope
        self.labels = []
        self.error = derpish.Held('unknown forecast scope')
        matches = [r for r in rows('context') if r['scope'] == scope]
        if len(matches) != 1:
            return
        self.context, = matches
        if context is not None and context != self.context:
            self.error = derpish.Held('missing or conflicting forecast context')
            return
        if self.context.get('spill') != 'other tank before loss':
            self.error = derpish.Held('no spill rule stated')
            return
        self.capacity = int(self.context['maxCapacity'])
        self.size = int(self.context['maxDaily']) + 1
        self.bounds = (self.size-1,)*3
        self.lang = derpish.Language()
        self.lang.programs[self.key], = rows('programs')
        self.lang.steps[self.key] = rows('steps')
        self.groups = {}
        self.codes = []
        self.refined = {}
        self.error = derpish.Held('incomplete or unordered forecast table')
        table = [r for r in rows('labels')
                 if r['scope'] == scope and r['maxCapacity'] == self.context['maxCapacity']]
        if len(table) != self.size**3:
            return
        for i, day in enumerate(product(range(self.size), repeat=3)):
            row = table[i]
            if ([row[k] for k in ('id','rain','drawA','drawB')] != list(map(str, (i,*day)))
                    or not row['label'] or row.get('localClass') not in {str(n) for n in range(16)}):
                return
            code = int(row['localClass'])
            self.codes.append(code)
            self.refined.setdefault((scope, row['label'], code), []).append(day)
            self.labels.append(row['label'])
            self.groups.setdefault(row['label'], []).append(day)
        self.error = None

    def send(self, day):
        return self._lookup(day, self.labels)

    def _lookup(self, day, table):
        if self.error is not None:
            return self.error
        if not within(day, self.bounds):
            return derpish.Held('final day outside forecast scope')
        thing = dict(rain=day[0], drawA=day[1], drawB=day[2],
                     size=self.size, spill=self.context['spill'])
        return derpish.run(self.lang, *self.key, {'thing': thing, 'list': table},
                           data='sandbox')

    def reply(self, day):
        """Only the class needs four bits. Scope and label identify the request."""
        label = self.send(day)
        if isinstance(label, derpish.Held):
            return label
        code = self._lookup(day, self.codes)
        return code if isinstance(code, derpish.Held) else (self.scope, label, code)

    def receive(self, caps, start, today, packet, reply=None):
        """Return guaranteed inlets and whether a hidden tie is possible."""
        if self.error is not None:
            return self.error
        if isinstance(caps, (list, tuple)) and len(caps) == 2:
            for n in caps:
                if type(n) is int and not 1 <= n <= self.capacity:
                    return derpish.Held(f'labels not proven for capacity {n}')
        if not (within(caps, (self.capacity,)*2, 1) and within(start, caps)
                and within(today, self.bounds)):
            return derpish.Held('tank or day outside forecast scope')
        if not (isinstance(packet, tuple) and len(packet) == 2 and packet[0] == self.scope
                and isinstance(packet[1], str) and packet[1] in self.groups):
            return derpish.Held('unknown forecast message')
        days = self.groups[packet[1]]
        if reply is not None:
            if not (isinstance(reply, tuple) and len(reply) == 3 and reply[:2] == packet
                    and type(reply[2]) is int and reply in self.refined):
                return derpish.Held('unknown forecast reply')
            days = self.refined[reply]
        options = [flow(caps, start, today, i) for i in (0, 1)]
        strict = {}
        tie = False
        for day in days:
            a, b = [loss + min(flow(caps, level, day, i)[1] for i in (0, 1))
                    for level, loss in options]
            if a == b:
                tie = True
            else:
                strict['A' if a < b else 'B'] = (day, a, b)
            if len(strict) == 2:
                return derpish.Held(f'conflicting days and A/B shortages {strict}')
        if reply is not None and strict and tie:
            return derpish.Held('forecast reply hides a tie')
        return (next(iter(strict)), tie) if strict else ('AB', False)

    def decide(self, caps, start, today, packet, request):
        """Ask the sender only for mixed groups. Never infer a winner from silence."""
        result = self.receive(caps, start, today, packet)
        if isinstance(result, derpish.Held) or not result[1]:
            return result
        reply = request()
        if isinstance(reply, derpish.Held):
            return reply
        return self.receive(caps, start, today, packet, reply)
