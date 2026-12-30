"""One validated parcel at a time. Equal-minute scans have no secondary order."""
import csv
from pathlib import Path

import compile as compiler
import derpish as d

PACK = "parcel-returns"
SCOPE = "business/parcel returns"


def engines(lang, name):
    key = name, SCOPE
    assert lang.programs[key]["approval"] == "proposed"
    assert not d.round_trip(lang, *key)
    ns = {}
    exec(compiler.to_python(lang, *key, data="sandbox"), ns)
    return (lambda rows: d.run(lang, *key, {"it": rows}, data="sandbox"),
            compiler.load_python(lang, *key, data="sandbox"), ns["answer"])


def test_parcel_returns():
    lang = d.Language(packs=[PACK])
    outcome = engines(lang, "parcel outcome")
    evidence = engines(lang, "latest scans")
    problems = [(k, why) for k, ok, why in d.check(lang) if not ok]
    assert not problems, problems
    count = conflicts = 0
    with (Path(d.PACKS) / PACK / "return-cases.csv").open() as f:
        for case in csv.DictReader(f):
            rows = [dict(minute=int(t), state=s) for scan in case["history"].split("|")
                    if scan for t, s in [scan.split("-")]]
            peak = max((r["minute"] for r in rows), default=None)
            tied = [r for r in rows if r["minute"] == peak]
            states = sorted({r["state"] for r in tied})
            if len(states) > 1:
                conflicts += 1
                expected = d.Held("conflicting scans: " + ", ".join(states), "disagree")
            elif states:
                expected = states[0]
            else:
                expected = d.Held("no scans", "missing")
            assert case["expected"] == str(expected), case
            for run in outcome:
                assert run(rows) == expected, case
            for run in evidence:
                assert run(rows) == tied, case
            count += 1
    assert (count, conflicts) == (1555, 882)


if __name__ == "__main__":
    test_parcel_returns()
    print("1555 histories passed including 882 latest-scan disagreements")
