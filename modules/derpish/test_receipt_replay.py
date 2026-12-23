"""B35 receipt replay. Run with python3 test_receipt_replay.py."""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish


def check_replay():
    language = derpish.Language(packs=['receipt-replay'])
    for check, passed, errors in derpish.check(language):
        assert passed, (check, errors[:5])
    key = 'receipt report', 'tables/replay'
    assert key in language.programs, 'Missing receipt report in the receipt-replay pack'
    emitted = {}
    exec(compiler.to_python(language, *key), emitted)
    engines = [lambda rows: derpish.run(language, *key, {'rows': rows}),
               compiler.load_python(language, *key), emitted['answer']]
    path = Path(__file__).parent / 'packs/receipt-replay/cases.csv'
    with path.open(newline='', encoding='utf8') as source:
        cases = list(csv.DictReader(source))
    assert len(cases) == 71
    for case in cases:
        for engine in engines:
            result = engine(json.loads(case['input']))
            expected = json.loads(case['expected'])
            if expected['A'] == 'hold':
                held = result['A']
                assert held.kind == case['kind'] and held.note.startswith(case['field'] + ' '), case
                result['A'] = 'hold'
            assert json.dumps(result, sort_keys=True) == json.dumps(expected, sort_keys=True), (case, result)


class ReceiptReplay(unittest.TestCase):
    def test_replay(self):
        check_replay()


if __name__ == '__main__':
    unittest.main()
