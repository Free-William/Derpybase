"""Carry the seat balance between Derpish offers. No bookings are changed.

Inputs are counts with 0 <= cancelled <= booked <= capacity and an iterable of
groups with distinct integer ranks and positive integer sizes.
"""
import compile as compiler
import derpish

SCOPE = "business/ticketing"


def make_queue(compiled=False, *, strict=False):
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
            elif strict:
                break
        return ranks

    return accepted


def replay_releases(queue):
    """Carry occupancy and pending groups between passes of a ticketing queue."""
    def replay(capacity, booked, releases, groups):
        if isinstance(groups, (str, bytes, dict)):
            raise ValueError("Expected an iterable of groups")
        try:
            pending = list(groups)
        except TypeError as exc:
            raise ValueError("Expected an iterable of groups") from exc
        history = []
        for count in releases:
            winners = queue(capacity, booked, count, pending)
            selected = set(winners)
            booked -= count
            booked += sum(g["size"] for g in pending if g["rank"] in selected)
            pending = [g for g in pending if g["rank"] not in selected]
            history.append((winners, sorted(g["rank"] for g in pending), capacity - booked))
        if not history:
            queue(capacity, booked, 0, pending)  # Validate even an empty recording.
        return history

    return replay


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
        change = compiler.load_python(language, *key, data=data)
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


def make_ticket_replay(compiled=False, *, data="unstated"):
    """Return (free, rows, None, None) or (None, rows, first 1-based step, hold reason).

    Supply an ordered iterable of ticket events, each either a dict
    ``{"ticket": ticket_id, "event": "S"|"C"}`` or a 2-tuple ``(ticket_id, "S"|"C")``.
    Retired ticket IDs stay in ``rows`` as ``{"ticket": id, "status": "retired"}`` rows
    so reusing a retired ticket ID or cancelling an inactive ticket is Held.
    """
    language = derpish.Language(packs=["ticketing"])
    key = "ticket change", SCOPE
    for required in (key, ("seat change", SCOPE)):
        if language.gate(language.programs[required], data) is not None:
            raise ValueError("Ticket change must pass the program gate before replay")
    if compiled:
        step = compiler.load_python(language, *key, data=data)
    else:
        def step(size, free, tickets, ticket, event):
            return derpish.run(
                language,
                *key,
                dict(size=size, free=free, tickets=tickets, ticket=ticket, event=event),
                data=data,
            )

    def replay(size, events):
        if type(size) is not int or size < 0:
            raise ValueError("Expected a nonnegative integer capacity")
        if isinstance(events, (str, bytes, dict)):
            raise ValueError("Expected an iterable of ticket events")
        try:
            stream = iter(events)
        except TypeError as exc:
            raise ValueError("Expected an iterable of ticket events") from exc

        free = size
        rows = []
        for position, item in enumerate(stream, 1):
            if isinstance(item, derpish.Held):
                return None, rows, position, item.note
            if isinstance(item, dict):
                ticket = item.get("ticket")
                event = item.get("event")
            elif isinstance(item, tuple) and len(item) == 2:
                ticket, event = item
            else:
                return None, rows, position, "bad ticket event"
            result = step(size, free, rows, ticket, event)
            if isinstance(result, derpish.Held):
                return None, rows, position, result.note
            next_free = result["left"]
            next_rows = result["rows"]
            if isinstance(next_free, derpish.Held):
                return None, rows, position, next_free.note
            if isinstance(next_rows, derpish.Held):
                return None, rows, position, next_rows.note
            free = next_free
            rows = next_rows
        return free, rows, None, None

    return replay
