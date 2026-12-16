"""Compiler checks for the suite dictionary. Run with python3 test_objects.py."""
import json
import unittest
from unittest.mock import mock_open, patch

import build


class DictionaryTests(unittest.TestCase):
    def test_invalid_streams(self):
        schema = ['schema', dict(id='schema', key='id', columns=['id','key','columns','links'], links={})]
        field = dict(id='field', key='name', columns=['name'], links={})
        for change, expected in [
            (['schema', schema[1]], 'duplicate object schema'),
            (['field', {'typo': 'x'}], 'typo'),
            (['unknown', {}], 'undeclared kind'),
            (['schema', dict(field, id='bad', key='typo')], 'unknown edit key'),
            (['schema', dict(field, id='bad', links={'x': ['field', 'name', 'missing']})], 'invalid connection'),
            (['schema', dict(field, id='bad', links={'x': ['missing', 'name']})], 'invalid connection'),
        ]:
            stream = '\n'.join(map(json.dumps, [schema, ['schema', field], change]))
            with self.subTest(change=change), patch('build.glob.glob', return_value=[]), \
                    patch('builtins.open', mock_open(read_data=stream)):
                with self.assertRaisesRegex(ValueError, expected):
                    build.objects()


if __name__ == '__main__':
    unittest.main()
