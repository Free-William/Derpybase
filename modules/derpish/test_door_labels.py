"""Synthetic Door manifests from the B34 encoding and suffix grids."""
import ast
import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as dl


def test_door_labels():
    lang = dl.Language()
    key = ("folder for", "door")
    fn = compiler.load_python(lang, *key)
    sql = compiler.to_sql(lang, *key, "files")
    with Path(__file__).with_name("door_labels.csv").open(encoding="utf8", newline="") as f:
        cases = [(ast.literal_eval(r["label_repr"]), r["expected"]) for r in csv.DictReader(f)]
    assert len(cases) == 491 + 1260 + 33
    note = "control character in file name"
    for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
        db = sqlite3.connect(":memory:")
        db.execute("PRAGMA encoding='%s'" % enc)
        db.execute("CREATE TABLE files(file TEXT)")
        db.executemany("INSERT INTO files VALUES (?)", [(name,) for name, _ in cases])
        actual = db.execute(sql).fetchall()
        assert len(actual) == len(cases)
        for (name, route), result in zip(cases, actual):
            held = route == "hold"
            expected = dl.Held(note) if held else route
            assert result == ((None, note) if held else (route, None)), (name, result)
            assert fn(name) == expected, name
            assert dl.run(lang, *key, {"file": name}) == expected, name
        db.close()


if __name__ == "__main__":
    test_door_labels()
