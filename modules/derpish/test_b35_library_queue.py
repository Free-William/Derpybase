"""Run the ordered queue against both counterexamples and their controls."""
import csv
from pathlib import Path

import compile as compiler
import derpish as d

PACK = "library-circulation"
SCOPE = "business/library circulation"


def items(cell):
    return [] if cell == "-" else cell.split("|")


def test_waiting_readers():
    lang = d.Language(packs=[PACK])
    key = "waiting readers", SCOPE
    assert key in lang.programs
    for name in ("waiting readers", "live ticket", "ticket number", "ticket reader"):
        assert lang.programs[name, SCOPE]["approval"] == "proposed"
        assert not d.round_trip(lang, name, SCOPE)
    problems = [(k, why) for k, ok, why in d.check(lang) if not ok]
    assert not problems, problems
    loaded = compiler.load_python(lang, *key, data="sandbox")
    ns = {}
    exec(compiler.to_python(lang, *key, data="sandbox"), ns)
    count = cancel_errors = priority_errors = 0
    with (Path(d.PACKS) / PACK / "queue-cases.csv").open() as f:
        for case in csv.DictReader(f):
            ids = items(case["tickets"])
            canceled = items(case["canceled"])
            tickets = [dict(ticket=t, reader=x, state="cancel" if str(t) in canceled else "live")
                       for t, x in zip((2, 10, 11), ids)]
            now, free = items(case["borrower"]), int(case["free"])
            snapshot = dict(tickets=tickets[::-1], now=now, free=free)
            expected = items(case["expected"])
            line = []
            for ticket in tickets:
                reader = ticket["reader"]
                if ticket["state"] == "live" and reader not in now and reader not in line:
                    line.append(reader)
            assert line[free:] == expected, case
            assert d.run(lang, *key, {"it": snapshot}, data="sandbox") == expected, case
            assert loaded(snapshot) == ns["answer"](snapshot) == expected, case
            cancel_errors += items(case["cancel_reader"]) != expected
            priority_errors += items(case["keep_old_place"]) != expected
            count += 1
    assert (count, cancel_errors, priority_errors) == (1554, 208, 16)


if __name__ == "__main__":
    test_waiting_readers()
    print("1554 queues passed including 208 cancellation and 16 priority counterexamples")
