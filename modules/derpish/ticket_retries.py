"""Replay one ordered stream of (immutable event ID, action) attempts."""
import derpish
from ticketing import make_replay


def make_attempt_replay(compiled=False, *, data="unstated"):
    """Preserve the first failed attempt's original 1-based position, including retries."""
    replay = make_replay(compiled, data=data)

    def attempts(size, stream):
        # Replay stops on the failing yield. Only that source position is needed.
        position = None

        def events():
            nonlocal position
            seen = {}
            for position, item in enumerate(stream, 1):
                if isinstance(item, derpish.Held):
                    yield item
                    return
                if not isinstance(item, tuple) or len(item) != 2:
                    yield derpish.Held("bad attempt")
                    return
                event_id, action = item
                if type(event_id) is not str or not event_id.strip() or action not in ("S", "C"):
                    yield derpish.Held("bad attempt")
                    return
                if event_id in seen:
                    if seen[event_id] == action:
                        continue
                    yield derpish.Held("conflicting retry")
                    return
                seen[event_id] = action
                yield action

        free, failed, note = replay(size, events())
        return free, position if failed is not None else None, note

    return attempts
