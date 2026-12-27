"""Replay the rain-tank examples using the pack's existing recipes."""
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[1]))
import derpish as d

SCOPE = "business/rain tank"
DAY_FIELDS = ("rain1", "demand1", "rain2", "demand2", "rain3", "demand3")
LIMIT = 2**63 - 1


def measure(call, recipe, **line):
    value = call(recipe, line)
    if isinstance(value, d.Held):
        return value
    if type(value) is not int or value < 0:
        return d.Held(f"{recipe} unavailable")
    return value


def ranges(call, capacity, opening, rain, demand):
    """Return marginal bounds and a compact witness for both minimum losses."""
    if not all(type(x) is int and 0 <= x <= LIMIT for x in (capacity, opening, rain, demand)):
        return d.Held("expected nonnegative whole units within signed 64-bit range")
    if not capacity or opening > capacity:
        return d.Held("need positive capacity and opening within capacity")
    water = dict(capacity=capacity, opening=opening, rain=rain, demand=demand)
    # A draw fills space. Spilled space is unmet water demand.
    space = dict(capacity=capacity, opening=capacity-opening, rain=demand, demand=rain)
    ends = [measure(call, recipe, **line) for line in (water, space)
            for recipe in ("water over full", "water left after use")]
    for value in ends:
        if isinstance(value, d.Held):
            return value
    spill, low, miss, empty = ends
    net = opening + rain - demand
    draws = min(opening, demand)
    pairs = min(rain, demand - draws)
    return dict(spill_min=max(0, net-capacity), spill_max=spill,
                miss_min=max(0, -net), miss_max=miss, left_min=low, left_max=capacity-empty,
                initial_draws=draws, pairs=pairs, final_rain=rain-pairs,
                final_draws=demand-draws-pairs)


def openings(call, capacity, **forecast):
    """Compare three rain-first days with all orders within those same days."""
    if set(forecast) != set(DAY_FIELDS):
        return d.Held("need rain and demand for each of three days")
    seq = tuple(forecast[k] for k in DAY_FIELDS)
    if not all(type(x) is int and 0 <= x <= LIMIT for x in (capacity, *seq)):
        return d.Held("expected nonnegative whole units within signed 64-bit range")
    rain, demand = sum(seq[::2]), sum(seq[1::2])
    if max(rain, demand) > LIMIT:
        return d.Held("synthetic tank exceeds signed 64-bit range")
    swapped = {key: seq[i ^ 1] for i, key in enumerate(DAY_FIELDS)}
    # A full tank sized to total draws never runs short. Its spill measures
    # the largest rise above opening. Swapping flows measures the largest fall.
    room = measure(call, "three day overflow", capacity=demand, opening=demand, **forecast)
    stock = measure(call, "three day overflow", capacity=rain, opening=rain, **swapped)
    # Starting empty with room for all rain isolates the rain-first deficit.
    first = measure(call, "water short over three days", capacity=rain, opening=0, **forecast)
    for value in (room, stock, first):
        if isinstance(value, d.Held):
            return value
    high = capacity - room
    return dict(rain_first_min=first, rain_first_max=high, any_order_min=stock,
                any_order_max=high, capacity_needed=stock+room,
                extra_capacity=max(0, stock-high))


def corrections(call, capacity, opening, rain, demand, spill, miss, closing):
    """Check one report. Suggestions never replace a source reading."""
    fixed = dict(capacity=capacity, opening=opening, rain=rain, demand=demand)
    meters = dict(spill=spill, miss=miss, closing=closing)
    if not all(type(v) is int and 0 <= v <= LIMIT for v in fixed.values()):
        return d.Held("need whole nonnegative tank inputs within signed 64-bit range")
    if not capacity or opening > capacity:
        return d.Held("need positive capacity and opening within capacity")
    if any(v is not None and (type(v) is not int or not 0 <= v <= LIMIT)
           for v in meters.values()):
        return d.Held("need whole nonnegative meter readings within signed 64-bit range")
    blanks = [k for k, v in meters.items() if v is None]
    if len(blanks) > 1:
        return d.Held("need more meter readings")

    def possible(values):
        return call("check tank report", {**fixed, **values}) is True

    if not blanks and possible(meters):
        return True
    # Solve closing = opening + rain - demand - spill + miss for one meter.
    # With a blank only that meter may change. No trial uses a guessed zero.
    net = opening + rain - demand
    solve = {"spill": lambda: net + miss - closing,
             "miss": lambda: closing + spill - net,
             "closing": lambda: net - spill + miss}
    choices = []
    for field in blanks or meters:
        value = solve[field]()
        if value == meters[field] or not 0 <= value <= LIMIT:
            continue
        if possible({**meters, field: value}):
            choices.append(f"{field}={value}")
    if not choices:
        return d.Held("no consistent fix")
    if len(choices) == 1:
        return d.Held("suggest " + choices[0])
    return d.Held("possible fixes: " + ", ".join(choices))


def replay(call):
    for report in (ranges, openings):
        with (HERE / (report.__name__ + ".csv")).open(newline="") as f:
            for row in csv.DictReader(f):
                case = row.pop("case")
                fields = ("opening", "rain", "demand") if report is ranges else DAY_FIELDS
                inputs = {k: int(row.pop(k)) for k in ("capacity", *fields)}
                result = report(call, **inputs)
                if result != {k: int(v) for k, v in row.items()}:
                    raise ValueError(f"{case} expected {row}, got {result}")
                yield case, result


if __name__ == "__main__":
    lang = d.Language(packs=["rain-tank"])
    for case, values in replay(lambda name, line: d.run(lang, name, SCOPE, {"line": line})):
        print(case, values)
