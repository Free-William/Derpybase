"""Boundary for proposed booking examples. No live appointments."""
from derpish import Held


def grid_errors(posted, requested):
    if not isinstance(posted, (list, tuple)):
        return ['posted times need a list or tuple']
    values = [x for x in posted if type(x) is not int]
    if requested is not Ellipsis and (type(requested) is not int or requested not in posted):
        values.append(requested)
    return [f'off the slot grid: {x}' for x in values]


def preview(run, *, posted, requested=Ellipsis, **data):
    errors = grid_errors(posted, requested)
    if errors:
        return Held('; '.join(errors))
    return run(posted=posted if requested is Ellipsis else [requested], **data)


def records(table):
    return isinstance(table, (list, tuple)) and all(isinstance(row, dict) for row in table)


def table_errors(context, rooms):
    return [key + ' needs a list or tuple of records'
            for key, table in (('context', context), ('rooms', rooms)) if not records(table)]


def named_room(room):
    return isinstance(room.get('name'), str) and bool(room['name'].strip())


def read_context(context, rooms):
    """Resolve each required (key, room) once. Never infer a missing offset."""
    errors = table_errors(context, rooms)
    if errors:
        return {}, errors
    if not all(map(named_room, rooms)):
        return {}, ['room name needs nonblank text']
    values = {}
    required = [('notice', ''), ('horizon', '')]
    for key in ('cleanup', 'setup'):
        required.extend((key, r['name']) for r in rooms)
    for key, room in required:
        matches = [r.get('minutes') for r in context
                   if r.get('key') == key and r.get('room') == room]
        label = key + (' time stated for ' + room if room else ' stated')
        if not matches:
            errors.append('no ' + label)
        elif len(matches) > 1:
            errors.append('multiple values for ' + label)
        else:
            value = matches[0]
            if isinstance(value, str) and value.isascii() and value.isdecimal():
                try:
                    value = int(value)
                except ValueError:
                    pass
            if type(value) is not int or value < 0:
                errors.append('invalid ' + label)
            else:
                values[key, room] = value
    return values, errors


def explain(facts):
    import csv
    from pathlib import Path
    path = Path(__file__).parent / 'examples' / 'hold-reasons' / 'rules.csv'
    notes = []
    with path.open(encoding='utf8', newline='') as f:
        for row in csv.DictReader(f):
            value = facts.get(row['rule'])
            if value:
                notes.extend([row['note']] if row['note'] else value)
    return Held('; '.join(dict.fromkeys(notes)))


def prepared(run, *, context, rooms, posted, now, duration, first, second, requested=Ellipsis):
    """Never turn an availability diagnostic into an out-of-window offer."""
    malformed = table_errors(context, rooms)
    valid_rooms = rooms if records(rooms) else []
    named = [r for r in valid_rooms if named_room(r)]
    values, errors = ({}, malformed) if malformed else read_context(context, named)
    diaries = [first, second] + [r.get('diary') for r in valid_rooms]
    invalid = not all(map(records, diaries)) or any(
        type(s.get('start')) is not int or type(s.get('end')) is not int
        or s['start'] >= s['end'] for diary in diaries for s in diary)
    facts = dict(grid=grid_errors(posted, requested), context=errors,
                 name=len(named) != len(valid_rooms),
                 duplicate=len(set(r['name'] for r in named)) != len(named),
                 duration=invalid or type(duration) is not int or duration <= 0,
                 clock=type(now) is not int)
    facts['empty'] = isinstance(posted, (list, tuple)) and not posted
    candidates = posted if requested is Ellipsis else [requested]
    notice = values.get(('notice', ''))
    horizon = values.get(('horizon', ''))
    if notice is not None and horizon is not None:
        facts['closed'] = notice >= horizon
        if not facts['clock'] and not facts['grid']:
            facts['excluded'] = not any(now+notice <= m < now+horizon for m in candidates)
    # Only inputs needed to establish availability block the diagnostic.
    if malformed or any(facts[k] for k in ('grid', 'duration', 'name', 'duplicate')):
        return explain(facts)
    if any((k, r['name']) not in values for r in rooms for k in ('setup', 'cleanup')):
        return explain(facts)
    if facts['empty']:
        facts['unavailable'] = True
        return explain(facts)

    units = [dict(r, setup=values['setup', r['name']], cleanup=values['cleanup', r['name']])
             for r in rooms]
    # If no start qualifies, independently check whether even the posted list
    # could fit. An answer to that diagnostic is never returned as a booking.
    if facts['clock'] or notice is None or horizon is None or facts['excluded']:
        now = min(candidates)
        notice, horizon = 0, max(candidates)-now+1
    result = run(units=units, posted=candidates, now=now, notice=notice, horizon=horizon,
                 first=first, second=second, duration=duration)
    if isinstance(result, Held):
        if result.note == 'no room free for full visit':
            facts['unavailable'] = True
        else:
            facts['other'] = [result.note]
    return explain(facts) if any(facts.values()) else result
