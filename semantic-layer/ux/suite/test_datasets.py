"""Run with python3 test_datasets.py from the suite directory."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
import objects_lib as L

sys.path.insert(0, str(Path(build.HERE).parents[2] / 'kernel'))
from derpybase_mini import Refusal


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.catalog = L.Objects(L.read_tall(Path(build.HERE) / 'rows/objects.csv'))
        self.fields = [{'field': 'region', 'label': 'Region', 'kind': 'dim'},
                       {'field': 'gdp_per_person', 'label': 'Income', 'kind': 'measure'}]

    def intake(self, text):
        with tempfile.TemporaryDirectory(dir=build.HERE) as folder:
            path = Path(folder) / 'world.csv'
            path.write_text(text, encoding='utf-8')
            return build.dataset_objects(path, 'world', self.fields, self.catalog)

    def test_round_trip(self):
        obj, attrs = self.intake('gdp_per_person,region\n2.5,"A,B"\n2.5,"A,B"\n,001\n')
        self.assertEqual(obj.container('record:world/3'), 'dataset:world')
        self.assertEqual(obj.one('record:world/1', attrs['region']), 'A,B')
        data, receipt = build.admit_dataset(obj, attrs)
        self.assertEqual(data, {'cols': ['region', 'gdp_per_person'], 'rows': [['A,B', 2.5], ['A,B', 2.5], ['001', '']]})
        self.assertGreater(receipt['objects'], 6)

    def test_bad_shapes(self):
        for text in ['region,region\na,b\n', 'region,gdp_per_person\na\n', 'region,gdp_per_person\na,1,2\n']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.intake(text)

    def test_bad_cell_reaches_kernel(self):
        with self.assertRaises(Refusal):
            build.admit_dataset(*self.intake('region,gdp_per_person\na,NaN\n'))

    def test_dangling_parent(self):
        obj, attrs = self.intake('region,gdp_per_person\na,1\n')
        obj.by['record:world/1'][0][2] = 'dataset:missing'
        with self.assertRaisesRegex(ValueError, 'missing'):
            build.admit_dataset(obj, attrs)

    def test_readback_required(self):
        args = self.intake('region,gdp_per_person\na,1\n')
        with patch.object(L, 'readback', return_value=[]), self.assertRaisesRegex(ValueError, 'incomplete'):
            build.admit_dataset(*args)


if __name__ == '__main__':
    unittest.main()
