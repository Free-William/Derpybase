"""Proposed Derpish examples run only on synthetic inputs."""
import csv
import itertools
import unittest
from pathlib import Path

import compile as compiler
import derpish as d

HERE = Path(__file__).parent / "examples" / "clinician-room"


def rows(name):
    with (HERE / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Example(unittest.TestCase):
    def engines(self):
        lang = d.Language(packs=["booking"])
        programs = rows("programs") if (HERE / "programs.csv").exists() else []
        self.assertIn(("staff booking", "calendar/booking"),
                      {(r["program"], r["scope"]) for r in programs})
        for row in programs:
            key = row["program"], row["scope"]
            self.assertNotIn(key, lang.programs)
            self.assertEqual((row["approval"], row["approved_by"]), ("proposed", ""))
            lang.programs[key] = row
            lang.steps[key] = []
        for step in rows("steps"):
            lang.steps[step["program"], step["scope"]].append(step)
        for row in rows("programs"):
            self.assertFalse(d.round_trip(lang, row["program"], row["scope"]))
        key = "staff booking", "calendar/booking"
        namespace = {}
        exec(compiler.to_python(lang, *key, data='sandbox'), namespace)
        return [(lambda **kw: d.run(lang, *key, kw, data="sandbox"), d.Held),
                (compiler.load_python(lang, *key, data='sandbox'), d.Held),
                (namespace["answer"], namespace["Held"])]

    def test_input_errors(self):
        free = [dict(start=0, end=3)]
        bad = [dict(start=2, end=1)]
        room = dict(name="X", diary=free)
        a = dict(name="A", diary=free, rooms=[room])
        b = dict(a, name="B", diary=[dict(start=1, end=3)])
        invalid = "check duration and free intervals"
        for run, held in self.engines():
            for guest, workers, length, reason in [
                (bad, [a], 1, invalid), (free, [], 0, invalid), (free, [a], 1.5, invalid),
                (free, [b, dict(a, diary=bad)], 1, invalid),
                (free, [a, dict(b, rooms=[dict(room, diary=bad)])], 1, invalid),
                (free, [dict(a, rooms=[dict(room, name=" ")])], 1, "room name needs nonblank text"),
                (free, [dict(diary=free, rooms=[room]), b], 1, "worker name needs nonblank text"),
                (free, [dict(a, name=1), b], 1, "worker name needs nonblank text"),
                (free, [dict(a, name=" "), b], 1, "worker name needs nonblank text"),
            ]:
                answer = run(guest=guest, workers=workers, length=length)
                self.assertIsInstance(answer, held)
                self.assertEqual(answer.note, reason)
            for subject, workers in [("room", [b, dict(a, rooms=[room, room])]),
                                     ("worker", [a, a])]:
                self.assertEqual(run(guest=free, workers=workers, length=1),
                                 dict(act="ask", who="requester",
                                      what=f"Which {subject} do you mean? Please give each {subject} a unique name."))

    def test_full_visit(self):
        engines = self.engines()
        errors = []

        def diary(mask):
            return [dict(start=i, end=i+1) for i in (2, 1, 0) if mask & (1 << i)]

        grid = itertools.product((1, 2), range(8), range(8), range(16), (0, 1))
        for length, a, b, policy, reverse in grid:
            order = [1, 0] if reverse else [0, 1]
            rooms = [7, 6] if (a+b) % 2 else [5, 3]
            guest = 7 if a % 2 else 6
            staff = [a, b]
            allowed = {(i, j) for i in order for j in order if policy & (1 << (2*i+j))}
            workers = [dict(name="AB"[i], diary=diary(staff[i]),
                            rooms=[dict(name="XY"[j], diary=diary(rooms[j]))
                                   for j in order if (i, j) in allowed]) for i in order]
            valid, pooled = [], []
            for t in range(4-length):
                for j in order:
                    eligible = []
                    for minute in range(t, t+length):
                        eligible.append({i for i in order if (i, j) in allowed
                                         and guest & rooms[j] & staff[i] & (1 << minute)})
                    if all(eligible):
                        pooled.append(t)
                    for i in set.intersection(*eligible):
                        valid.append((t, "AB"[i], "XY"[j]))
            if valid:
                t, who, room = min(valid)
                expected = dict(start=t, worker=who, visit=dict(start=t, end=t+length, room=room))
            if pooled and (not valid or min(pooled) < t):
                errors.append(dict(zip("length a b permissions reversed pooled start worker room".split(),
                                       map(str, [length, a, b, policy, reverse, min(pooled),
                                                 t if valid else "held", who if valid else "",
                                                 room if valid else ""]))))
            for run, held in engines:
                got = run(guest=diary(guest), workers=workers, length=length)
                if valid:
                    self.assertEqual(got, expected)
                else:
                    self.assertIsInstance(got, held)
                    self.assertEqual(got.note, "no eligible staff and room free for full visit")
        self.assertEqual(len(errors), 70)
        self.assertEqual(sum(e["start"] == "held" for e in errors), 54)
        self.assertEqual(errors, rows("cases"))


if __name__ == "__main__":
    unittest.main()
