"""Proposed Derpish examples run only on synthetic inputs."""
import csv
import itertools
import unittest
from pathlib import Path

import compile as compiler
import derpish as d

HERE = Path(__file__).parent / "examples" / "crossfade-chain"


def rows(name):
    with (HERE / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Example(unittest.TestCase):
    def engines(self):
        lang = d.Language()
        programs = rows("programs") if (HERE / "programs.csv").exists() else []
        self.assertIn(("deck runtime", "music/groovy"),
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
        key = "deck runtime", "music/groovy"
        namespace = {}
        exec(compiler.to_python(lang, *key, data="sandbox"), namespace)
        return [(lambda **kw: d.run(lang, *key, kw, data="sandbox"), d.Held),
                (compiler.load_python(lang, *key, data="sandbox"), d.Held),
                (namespace["answer"], namespace["Held"])]

    def test_two_decks(self):
        engines = self.engines()
        conflicts = []
        valid = 0

        def verify(lengths, fades, expected):
            tracks = [dict(seconds=n, fade=f) for n, f in zip(lengths, fades)]
            for run, held in engines:
                got = run(tracks=tracks)
                if expected is None:
                    self.assertIsInstance(got, held, tracks)
                else:
                    self.assertEqual(got, expected, tracks)

        for size in range(1, 6):
            for lengths in itertools.product((1, 2), repeat=size):
                for inner in itertools.product(range(3), repeat=size - 1):
                    fades = inner + (0,)
                    # Place each track on its deck and inspect the occupied seconds.
                    decks = [set(), set()]
                    start = 0
                    previous = set()
                    possible = True
                    for i, (n, f) in enumerate(zip(lengths, fades)):
                        playing = set(range(start, start + n))
                        if decks[i % 2] & playing or len(previous & playing) != fades[i - 1]:
                            possible = False
                        decks[i % 2].update(playing)
                        previous = playing
                        start += n - f
                    verify(lengths, fades, start if possible else None)
                    valid += possible
                    if not possible and all(f <= min(lengths[i:i+2]) for i, f in enumerate(inner)):
                        conflicts.append(dict(seconds=" ".join(map(str, lengths)),
                                              fades=" ".join(map(str, fades)), result="held"))
        self.assertEqual(valid, 614)
        self.assertEqual(len(conflicts), 478)
        verify([2], [1], None)
        for index in range(4):
            for field, value in [(0, 0), (0, ""), (1, -1), (1, None), (1, "1")]:
                inputs = [[3] * 4, [0] * 4]
                inputs[field][index] = value
                verify(*inputs, None)
        long = [2] * 100
        verify(long, [1] * 99 + [0], 101)
        long[87] = 1
        verify(long, [1] * 99 + [0], None)
        conflicts.append(dict(seconds=" ".join(map(str, long)),
                              fades=" ".join(map(str, [1] * 99 + [0])), result="held"))
        self.assertEqual(conflicts, rows("cases"))


if __name__ == "__main__":
    unittest.main()
