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
