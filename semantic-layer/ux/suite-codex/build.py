"""Compile the interchangeable CSV contract into a portable HTML document."""
import csv
import json
import re
from pathlib import Path
from math import isfinite

root = Path(__file__).resolve().parent


def read(name):
    with (root / (name + '.csv')).open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def build():
    pack = {name: read('rows/' + name)
            for name in ('datasets', 'fields', 'views', 'examples', 'themes')}
    for dataset in pack['datasets']:
        key = dataset.get('dataset') or dataset['id']
        if not re.fullmatch(r'[\w-]+', key):
            raise ValueError(key)
        dataset['dataset'] = key
        fields = [f for f in pack['fields'] if f['dataset'] == key]
        rows = read('data/' + key)
        if not fields or not rows:
            raise ValueError('Missing fields or records for ' + key)
        for f in fields:
            col = f['field']
            for i, row in enumerate(rows, 2):
                if col not in row or row[col] is None:
                    raise ValueError(f'{key}:{i} missing {col}')
                if f['kind'] == 'measure' and row[col].strip():
                    if not isfinite(float(row[col])):
                        raise ValueError(f'{key}:{i} invalid {col}')
        dataset['records'] = rows
    html = (root / 'shell.html').read_text(encoding='utf8')
    for marker, content in [('STYLE', (root / 'studio.css').read_text(encoding='utf8')),
                            ('APP', (root / 'studio.js').read_text(encoding='utf8')),
                            ('ROWS', json.dumps(pack, ensure_ascii=False).replace('<', r'\u003c'))]:
        html = html.replace('<!--' + marker + '-->', content)
    (root / 'index.html').write_text(html, encoding='utf8')


if __name__ == '__main__':
    build()
