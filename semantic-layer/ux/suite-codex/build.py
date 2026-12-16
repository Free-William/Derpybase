"""Compile local CSVs into a portable, network-free HTML file."""
import csv
import json
import math
import re
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    with (root / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        if not rows or any(None in r or None in r.values() for r in rows):
            raise ValueError(f'{name}: empty or malformed records')
        return rows


def compile_page():
    pack = {k: read('rows/' + k) for k in ('datasets', 'fields', 'views', 'themes')}
    seen = set()
    for item in pack['datasets']:
        key = item['dataset']
        if not re.fullmatch(r'[\w-]+', key) or key in seen:
            raise ValueError(key)
        seen.add(key)
        fields = item['fields'] = [f for f in pack['fields'] if f['dataset'] == key]
        data = item['data'] = read('data/' + key)
        kinds = {f['kind'] for f in fields}
        if not ('measure' in kinds and kinds & {'dim', 'time', 'geo', 'parent', 'label'} and kinds <= {'measure','dim','time','geo','parent','label'}):
            raise ValueError(f'{key}: expected a dimension or time and a measure')
        if len({f['field'] for f in fields}) != len(fields):
            raise ValueError(f'{key}: duplicate field')
        for field in fields:
            col = field['field']
            for i, row in enumerate(data, 2):
                if not row.get(col) or (field['kind'] == 'measure' and not math.isfinite(float(row[col]))):
                    raise ValueError(f'{key}:{i}: invalid {col}')
    del pack['fields']
    page = (root / 'shell.html').read_text(encoding='utf8')
    page = page.replace('/*APP*/', (root / 'app.js').read_text(encoding='utf8'))
    page = page.replace('/*PACK*/', json.dumps(pack, ensure_ascii=False).replace('<', r'\u003c'))
    (root / 'index.html').write_text(page, encoding='utf8')


if __name__ == '__main__':
    compile_page()
