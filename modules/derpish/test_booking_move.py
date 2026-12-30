"""Preview a booking move without changing the input schedule."""
import csv
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compile as compiler
import derpish as d


class BookingMove(unittest.TestCase):
    def test_examples(self):
        lang = d.Language(packs=["booking"])
        scope = "calendar/booking"
        with (HERE / "packs/booking/examples.csv").open(encoding="utf-8") as stream:
            examples = list(csv.DictReader(stream))
        self.assertEqual({r["case"] for r in examples}, {"touching", "occupied", "repeat"})
        for name, column in [("safe move", "preview"), ("move reason", "reason")]:
            key = name, scope
            row = lang.programs[key]
            self.assertEqual((row["approval"], row["origin"], row["approved_by"]),
                             ("proposed", "inferred", ""))
            standalone = {}
            exec(compiler.to_python(lang, *key, data="sandbox"), standalone)
            for run in (lambda **kw: d.run(lang, *key, kw, data="sandbox"),
                        compiler.load_python(lang, *key, data="sandbox"), standalone["answer"]):
                for example in examples:
                    inputs = json.loads(example["inputs"])
                    expected = json.loads(example["preview"]) if column == "preview" else example[column]
                    self.assertEqual(run(**inputs), expected, example["case"])
                    self.assertEqual(inputs, json.loads(example["inputs"]))

    def test_outdated_and_ambiguous_tickets(self):
        lang = d.Language(packs=["booking"])
        old = dict(id="01", room="A", start=1, end=3)
        newer = dict(old, end=4)
        for schedule, change, reason in [
                ([], {}, "missing or duplicate"), ([old, old], {}, "missing or duplicate"),
                ([old, newer], {}, "missing or duplicate"), ([newer], {}, "stale"),
                ([old], {"id": "1"}, "invalid proposal"), ([old], {"end": 1}, "invalid proposal"),
                ([old], {"end": 0}, "invalid proposal")]:
            inputs = dict(schedule=schedule, original=old, proposal=dict(old, **change))
            for name, expected in [("safe move", schedule), ("move reason", reason)]:
                self.assertEqual(d.run(lang, name, "calendar/booking", inputs, data="sandbox"), expected)

    def test_invalid_records_never_move(self):
        lang = d.Language(packs=["booking"])
        old = dict(id="01", room="A", start=1, end=3)
        other = dict(id="1", room="B", start=2, end=4)
        proposed = dict(old, room="B", end=5)
        missing = object()
        cases = []
        for field in old:
            values = [missing, None, True, 1.5]
            values += ["", " \t", 7] if field in ("room", "id") else ["1"]
            for value in values:
                def change(record):
                    copy = record.copy()
                    if value is missing:
                        del copy[field]
                    else:
                        copy[field] = value
                    return copy
                # A known mismatch rejects the proposal. An undecidable
                # predicate instead carries its Held reason through every where.
                note = None
                if field in ("start", "end"):
                    note = (f"{field} is blank" if value is missing or value is None
                            else f"{field} {value!r} is not a whole number")
                elif value is missing:
                    note = f"nothing kept under '{field}'"
                elif value is not None and not isinstance(value, str):
                    note = f"{value} is not text"
                for schedule in ([old], [old, other]):
                    cases.append((schedule, change(proposed), "invalid proposal",
                                  None if field == "id" and value is not missing else note))
                cases.append(([old, change(other)], proposed, "invalid schedule", note))
        for start in (2, 4):
            cases.append(([old, dict(other, start=start, end=2)], proposed, "invalid schedule", None))
        cases.append(([old, dict(other, room="C", end=None)], proposed, "invalid schedule", "end is blank"))
        blank = dict(old, id="")
        for name in ("safe move", "move reason"):
            key = name, "calendar/booking"
            standalone = {}
            exec(compiler.to_python(lang, *key, data="sandbox"), standalone)
            for run in (lambda **kw: d.run(lang, *key, kw, data="sandbox"),
                        compiler.load_python(lang, *key, data="sandbox"), standalone["answer"]):
                for schedule, proposal, reason, note in cases + [([blank], blank, "invalid proposal", None)]:
                    inputs = dict(schedule=schedule, original=schedule[0], proposal=proposal)
                    before = json.dumps(inputs)
                    expected = schedule if name == "safe move" else reason
                    result = run(**inputs)
                    if note is None:
                        self.assertEqual(result, expected, before)
                    else:
                        self.assertIsInstance(result, d.Held, before)
                        self.assertEqual(result.note, note, before)
                    self.assertEqual(json.dumps(inputs), before)

    def test_discover_booking(self):
        lang = d.Language()
        for question in ("preview a booking move", "move a booking to another room"):
            self.assertEqual(d.find_packs(lang, d.words_in(question)), {"booking": ["booking"]})
