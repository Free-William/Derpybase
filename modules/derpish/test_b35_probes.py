"""Replay the B35 ticketing and circulation rows without touching a store."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "data-io"), str(HERE.parents[1] / "kernel")]
import compile as compiler
import derpish
import readers
import ticketing


def programs(pack, ask, scope):
    language = derpish.Language(packs=[pack])
    fields = language.program(ask, scope)["takes"].split("|")
    namespace = {}
    exec(compiler.to_python(language, ask, scope), namespace)
    return {
        "interp": (lambda *args: derpish.run(language, ask, scope, dict(zip(fields, args))), derpish.Held),
        "loaded": (compiler.load_python(language, ask, scope), derpish.Held),
        "standalone": (namespace["answer"], namespace["Held"]),
    }


def loans(path, pair, infer=False):
    a, b = pair
    events = [(a, "out"), (a, "back")]
    if a != b:
        events.append((b, "out"))
    rows = [dict(loan=loan, copy="X", kind=kind, day="2024-02-23",
                 due="2024-02-27" if kind == "out" else "") for loan, kind in events]
    with path.open("w", encoding="utf8", newline="") as stream:
        if path.suffix == ".csv":
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        else:
            for row in rows:
                print(json.dumps(row), file=stream)
    _, streams, holds = readers.open_typed(str(path), types=dict.fromkeys(("day", "due") if infer else rows[0], "string"),
                                           keep_empty_text=True)
    if holds or streams[0].rows != rows:
        raise AssertionError(f"loan round trip changed: {streams[0].rows!r}, {holds!r}")
    return streams[0].rows


class Corpus(unittest.TestCase):
    diagnose = False

    def test_rows(self):
        paths = {
            "seats free": programs("ticketing", "seats free", ticketing.SCOPE),
            "queue": {key: (ticketing.make_queue(key == "loaded"), None)
                      for key in ("interp", "loaded")},
            "circulation report": programs("library-circulation", "circulation report",
                                           "business/library circulation"),
        }
        seen = set()
        with (HERE / "rows/b35_probes.csv").open(encoding="utf8", newline="") as source, \
                tempfile.TemporaryDirectory(dir=HERE) as tmp:
            for row in csv.DictReader(source, strict=True):
                key, ask = row["id"], row["ask"]
                self.assertTrue(key and key not in seen)
                seen.add(key)
                formats = row["formats"].split("|")
                engines = row["engines"].split("|")
                self.assertCountEqual(engines, paths[ask].keys())
                self.assertCountEqual(formats, ["csv", "jsonl"] if ask == "circulation report" else ["native"])
                if self.diagnose:
                    if ask == "queue":
                        ask = "seats free"
                        engines = list(paths[ask])
                    elif ask != "circulation report":
                        continue
                for fmt in formats:
                    for engine in engines:
                        with self.subTest(probe=key, engine=engine, format=fmt):
                            fn, held = paths[ask][engine]
                            args = json.loads(row["fixture"])
                            expected = json.loads(row["expected"])
                            if self.diagnose and ask == "seats free":
                                self.assertIsInstance(fn(*args), held)
                                continue
                            if ask == "queue":
                                self.assertEqual(expected, {"reject": "ValueError"})
                                with self.assertRaisesRegex(ValueError, "Expected counts"):
                                    fn(*args, [dict(rank=1, size=1)])
                                continue
                            if ask == "circulation report":
                                args = [loans(Path(tmp) / ("events." + fmt), args, self.diagnose)]
                            else:
                                args = [held(v["hold"][1], v["hold"][0]) if isinstance(v, dict)
                                        else v for v in args]
                            actual = fn(*args)
                            if isinstance(actual, held):
                                actual = {"hold": [actual.kind, actual.note]}
                            self.assertIs(type(actual), type(expected))
                            self.assertEqual(actual, expected)
        self.assertTrue(seen)


if __name__ == "__main__":
    if "--diagnose" in sys.argv:
        sys.argv.remove("--diagnose")
        Corpus.diagnose = True
    unittest.main()
