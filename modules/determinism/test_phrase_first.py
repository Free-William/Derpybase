import csv
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from phrase_first import Router


class First(unittest.TestCase):
    def test_before_model(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'miss.csv'
            route = Router(path)
            def fallback(text):
                with path.open(newline='') as f:
                    row, = csv.DictReader(f)
                self.assertEqual(row['ask'], text)
                self.assertTrue(row['nearest_phrase'])
                self.assertTrue(0 <= float(row['score']) <= 1)
                return 'called'
            self.assertEqual(route('How many books are overdue?', self.fail)[0], 'hit')
            self.assertEqual(route('How many clinic visits are overdue?', self.fail)[0], 'hold')
            self.assertEqual(route('books, please\ntomorrow', fallback), ('miss', 'called'))
            self.assertEqual(route('books, please\ntomorrow', lambda _: None)[0], 'miss')
            with path.open(newline='') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 2)

    def test_question_without_path_is_not_a_miss(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'miss.csv'
            route = Router(path)
            self.assertEqual(route('Show my Tuesday visit notes', self.fail)[0], 'hold')
            self.assertFalse(path.exists())
