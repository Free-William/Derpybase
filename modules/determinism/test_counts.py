import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from counts import parse, render


class Counts(unittest.TestCase):
    suite = '25 tests, 193 checks, 0 failed'
    semantic = '50 tests, 900 checks, 0 failed'
    breaks = '66 mutations, 66 killed, 0 problems'

    def test_source(self):
        numbers = parse(self.suite, self.breaks, self.semantic)
        doc = ('python3 test_derpybase_mini.py    # 1 tests, 2 checks\n'
               'python3 mutations.py # 1 deliberate breaks\n'
               'python test_semantic_layer.py # 1 tests, 2 checks\n'
               'Historical 1 tests, 2 checks')
        result = render(doc, numbers)
        self.assertEqual(result, ('python3 test_derpybase_mini.py    # 25 tests, 193 checks\n'
                                  'python3 mutations.py # 66 deliberate breaks\n'
                                  'python test_semantic_layer.py # 50 tests, 900 checks\n'
                                  'Historical 1 tests, 2 checks'))
        self.assertEqual(render(result, numbers), result)
        with self.assertRaises(ValueError):
            render('missing', numbers)

    def test_failed_or_partial_run(self):
        for bad in ['', self.suite + '\n' + self.suite, self.suite.replace('0 failed', '1 failed')]:
            with self.assertRaises(ValueError):
                parse(bad, self.breaks, self.semantic)
        with self.assertRaises(ValueError):
            parse(self.suite, self.breaks.replace('66 killed', '65 killed'), self.semantic)

    def test_mixed_runs_in_either_order(self):
        passing = [self.suite, self.breaks, self.semantic]
        for i, summary in enumerate(passing):
            failed = summary.replace('0 failed', '1 failed').replace('0 problems', '1 problems')
            for lines in [(summary, failed), (failed, summary)]:
                logs = passing.copy()
                logs[i] = '\n'.join(lines)
                with self.subTest(lines=lines), self.assertRaises(ValueError):
                    parse(*logs)
            logs = passing.copy()
            logs[i] = failed
            with self.subTest(failed=failed), self.assertRaises(ValueError):
                parse(*logs)

    def test_current_mutation_breakdown(self):
        summary = '99 mutations (92 in code, 7 in rows), 99 killed, 0 problems'
        numbers = parse(self.suite, summary, self.semantic)
        doc = ('python3 test_derpybase_mini.py # 1 tests, 2 checks\n'
               'python3 mutations.py # 3 deliberate breaks (2 in code, 1 in rows)\n'
               'python test_semantic_layer.py # 1 tests, 2 checks')
        self.assertIn('99 deliberate breaks (92 in code, 7 in rows)', render(doc, numbers))
        with self.assertRaises(ValueError):
            render(doc, parse(self.suite, self.breaks, self.semantic))
        for bad in [summary.replace('92 in', '91 in'), summary.replace('99 killed', '98 killed'),
                    summary + '\n' + self.breaks, self.breaks + '\n' + summary]:
            with self.assertRaises(ValueError):
                parse(self.suite, bad, self.semantic)
