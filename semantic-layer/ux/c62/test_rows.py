"""Run from semantic-layer/ux with python3 -m unittest c62.test_rows."""
import copy
import sqlite3
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
import shutil
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gate import build as gate, extract
from walk import build as walk
try:
    from words import build as words
except ModuleNotFoundError as error:
    if error.name != "numpy":
        raise
    words = None


class Rows(unittest.TestCase):
    def test_walk(self):
        for file, change in [
            ("gem_scores", dict(build="invalid")), ("gem_scores", dict(gem="unknown")),
            ("walks", dict(node="unknown")), ("finds", dict(node="unknown")), ("gems", None),
            ("nodes", None), ("walks", None), ("calls", dict(node="unknown")),
            ("gems", dict(node="", gem=""))
        ]:
            def altered(*path):
                data = read(*path)
                if path[0] == walk.TERRAIN and path[-1] == file + ".csv":
                    if change:
                        data[-1].update(change)
                    else:
                        data.append(data[0])
                return data
            read = walk.rows
            with self.subTest(file=file, change=change), patch.object(walk, "rows", altered):
                self.assertTrue(walk.check(walk.data()))

    def test_gate(self):
        d = gate.data()
        for change in [
            lambda x: x.update(held=[h for h in x["held"] if h["level"] != "note"]),
            lambda x: x["held"].append(dict(x["held"][0], drop="2099-01")),
            lambda x: x["run"].update(staged="123"),
            lambda x: x["witness"][0].update(tolerance=None)
        ]:
            data = copy.deepcopy(d)
            change(data)
            with self.subTest(line=change.__code__.co_firstlineno):
                self.assertTrue(gate.check(data))
        read = gate.rows
        def duplicate(*path):
            data = read(*path)
            return data + [dict(data[0], staged="0", held="0", noted="0")] if path[-1] == "drops.csv" else data
        with patch.object(gate, "rows", duplicate):
            self.assertTrue(gate.check(gate.data()))

    def test_files(self):
        db = sqlite3.connect(":memory:")
        db.executescript("""
            CREATE TABLE raw_A(_drop, _file, _line, _held);
            CREATE TABLE holds(feed, drop_month, file, line, chk, code, reason, level);
            INSERT INTO raw_A VALUES ('m','a',1,'H'), ('m','b',1,'H');
            INSERT INTO holds SELECT 'A',_drop,_file,0,'C','H','','file' FROM raw_A;
        """)
        class Done(Exception):
            pass
        def save(name, head, body):
            if name == "held.csv":
                self.assertEqual([r[2] for r in body], ["a", "b"])
                raise Done
        with patch.object(sys, "argv", ["extract","--work","."]), patch.object(extract.sqlite3, "connect", return_value=db), patch.object(extract,"save",save):
            with self.assertRaises(Done):
                extract.main()
            db.execute("UPDATE holds SET feed='bad name'")
            with self.assertRaises(ValueError):
                extract.main()
        db.close()

    @unittest.skipIf(words is None, "NumPy fixture runs in words.yml")
    def test_numbers(self):
        for v, edge in [(-2147483648,""), (-2147483649,"wide"), (float("inf"),"wide"), (float("nan"),"wide")]:
            def run(*args, trace):
                trace.append((0,"x",v))
                return v
            with self.subTest(v=v), patch.object(words.dl, "run", run):
                self.assertEqual(words.trace(None,None,{},False)["edge"],edge)

    @unittest.skipUnless(words is not None and shutil.which("clang"), "compiled fixture runs in words.yml")
    def test_runs(self):
        d = words.data()
        for change in [
            lambda x: x["cast"][1]["runs"]["paid:0"]["progs"].pop("cost per member"),
            lambda x: x["cast"][1]["runs"].pop("paid:0"),
            lambda x: x["nudges"][0].update(step="0"),
            lambda x: x["nudges"][0].update(lo="6"),
            lambda x: x["programs"][0].update(shows="other"),
            lambda x: x["cast"][1]["runs"]["paid:0"]["progs"]["cost per member"]["steps"].clear()
        ]:
            data = copy.deepcopy(d)
            change(data)
            with self.subTest(line=change.__code__.co_firstlineno):
                self.assertTrue(words.check(data))


if __name__ == "__main__":
    unittest.main()
