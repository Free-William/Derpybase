"""Carry the seat balance between Derpish offers. No bookings are changed.

Inputs are counts with 0 <= cancelled <= booked <= capacity and an iterable of
groups with distinct integer ranks and positive integer sizes.
"""
import compile as compiler
import derpish

SCOPE = "business/ticketing"


def make_queue(compiled=False):
    language = derpish.Language(packs=["ticketing"])

    def program(name):
        if compiled:
            return compiler.load_python(language, name, SCOPE)
        fields = language.program(name, SCOPE)["takes"].split("|")
        return lambda *args: derpish.run(language, name, SCOPE, dict(zip(fields, args)))

    available = program("seats free")
    ordered = program("waiting line")
    offer = program("offer seats")

    def accepted(capacity, booked, cancelled, groups):
        if not all(type(x) is int for x in (capacity, booked, cancelled)) or not 0 <= cancelled <= booked <= capacity:
            raise ValueError("Expected counts with 0 <= cancelled <= booked <= capacity")
        if isinstance(groups, (str, bytes, dict)):
            raise ValueError("Expected an iterable of groups")
        try:
            groups = list(groups)
        except TypeError as exc:
            raise ValueError("Expected an iterable of groups") from exc
        if any(not isinstance(g, dict) or type(g.get("rank")) is not int
               or type(g.get("size")) is not int or g["size"] <= 0 for g in groups):
            raise ValueError("Expected integer ranks and positive integer sizes")
        if len({g["rank"] for g in groups}) != len(groups):
            raise ValueError("Waiting ranks must be distinct")
        free = available(capacity, booked, cancelled)
        ranks = []
        for group in ordered(groups):
            result = offer(free, group)
            free = result["left"]
            if result["fits"]:
                ranks.append(result["rank"])
        return ranks

    return accepted


def make_replay(compiled=False, *, data="unstated"):
    """Return (free, None, None) or (None, first 1-based step, hold reason).

    Supply unique events in order, S for a sale and C for a cancellation.
    Each step uses the prior free count. A refund alone is not a cancellation.
    """
    language = derpish.Language(packs=["ticketing"])
    key = "seat change", SCOPE
    if language.gate(language.programs[key], data) is not None:
        raise ValueError("Seat change must pass the program gate before replay")
    if compiled:
        change = compiler.load_python(language, *key)
    else:
        def change(size, free, event):
            return derpish.run(language, *key, dict(size=size, free=free, event=event), data=data)

    def replay(size, events):
        if type(size) is not int or size < 0:
            raise ValueError("Expected a nonnegative integer capacity")
        free = size
        for position, event in enumerate(events, 1):
            free = change(size, free, event)
            if isinstance(free, derpish.Held):
                return None, position, free.note
        return free, None, None

    return replay
