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


def prepared(run, *, context, rooms, posted, now, requested=Ellipsis, **data):
    values, errors = read_context(context, rooms)
    errors = grid_errors(posted, requested) + errors
    if type(now) is not int:
        errors.append('check current minute')
    if errors:
        return Held('; '.join(errors))
    units = [dict(r, setup=values['setup', r['name']], cleanup=values['cleanup', r['name']])
             for r in rooms]
    return preview(run, units=units, posted=posted, requested=requested, now=now,
                   notice=values['notice', ''], horizon=values['horizon', ''], **data)
