"""A sandbox offer ledger for one waiting line, with no booking writes."""
from typing import NamedTuple

import compile as compiler
import derpish
import ticketing


class Offer(NamedTuple):
    offer_id: str
    rank: int
    size: int
    state: str


class _Ledger:
    def __init__(self, queue, release, line, capacity, booked, cancelled, groups):
        if type(line) is not str or not line:
            raise ValueError("Supply a unique line name")
        self._line = line
        self._queue = queue
        self._release = release
        self._capacity = capacity
        self._offers = {}
        groups = list(groups)
        first = queue(capacity, booked, cancelled, groups)
        self._waiting = {g["rank"]: dict(g) for g in groups}
        self._free = capacity - booked + cancelled
        self._issue(first)

    @property
    def rows(self):
        return tuple(self._offers.values())

    @property
    def free(self):
        return self._free

    def _issue(self, ranks):
        for rank in ranks:
            size = self._waiting.pop(rank)["size"]
            key = f"{self._line}:{len(self._offers) + 1}"
            self._offers[key] = Offer(key, rank, size, "held")
            self._free -= size

    def expire(self, offer_id):
        if type(offer_id) is not str or offer_id not in self._offers:
            return
        row = self._offers[offer_id]
        if self._release(row._asdict(), offer_id) is not True:
            return
        free = self._free + row.size
        ranks = self._queue(self._capacity, self._capacity - free, 0, self._waiting.values())
        self._offers[offer_id] = row._replace(state="expired")
        self._free = free
        self._issue(ranks)


def make_offers(compiled=False, *, data="unstated"):
    """Build a ledger factory. Use a distinct line name for each queue."""
    language = derpish.Language(packs=["ticketing"])
    key = "cancel offer", ticketing.SCOPE
    if language.gate(language.programs[key], data) is not None:
        raise ValueError("Cancel offer must pass the program gate")
    queue = ticketing.make_queue(compiled)
    if compiled:
        release = compiler.load_python(language, *key, data=data)
    else:
        def release(it, event):
            return derpish.run(language, *key, dict(it=it, event=event), data=data)

    def start(line, capacity, booked, cancelled, groups):
        return _Ledger(queue, release, line, capacity, booked, cancelled, groups)

    return start
