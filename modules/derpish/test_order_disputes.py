"""Replay every distinct ordering of the pack's order, receipt, revision, units tuples."""
import csv
import itertools
import json
from pathlib import Path

import compile as compiler
import derpish as d

PACK = 'order-disputes'
PROGRAM = 'invoice batch'
SCOPE = 'business/order disputes'
HOLDS = {
    "missing revision": d.Held("revision is blank", "missing"),
    "boolean order": d.Held("order True is not a whole number", "cannot judge"),
    "boolean revision": d.Held("revision True is not a whole number", "cannot judge"),
    "boolean units": d.Held("units True is not a whole number", "cannot judge"),
    "missing units": d.Held("units is blank", "missing"),
    "text units": d.Held("units '3' is not a whole number", "cannot judge"),
    "missing order": d.Held("order is blank", "missing"),
    "missing receipt": d.Held("receipt is blank", "missing"),
    "boolean receipt": d.Held("receipt True is not a whole number", "cannot judge"),
    "disagree": d.Held("receipt quantities differ", "disagree"),
}


def decode(value):
    if isinstance(value, dict):
        return {int(k) if k.isdigit() else k: decode(v) for k, v in value.items()}
    return HOLDS.get(value, value)


def test_orders():
    language = d.Language(packs=[PACK])
    assert (PROGRAM, SCOPE) in language.programs, PROGRAM
    compiled = compiler.load_python(language, PROGRAM, SCOPE)
    count = 0
    with (Path(__file__).parent / "packs" / PACK / "cases.csv").open() as source:
        for case in csv.DictReader(source):
            expected = decode(json.loads(case["expected"]))
            events = [tuple(event) for event in json.loads(case["events"])]
            for order in set(itertools.permutations(events)):
                rows = [{k: v for k, v in zip(("order", "receipt", "revision", "units"), event)
                         if v is not None} for event in order]
                result = d.run(language, PROGRAM, SCOPE, {"rows": rows})
                assert result == compiled(rows) == expected, (case["task"], order, result)
                count += 1
    assert count == 331, count
    print(count, "orders passed in both engines")


if __name__ == "__main__":
    test_orders()
