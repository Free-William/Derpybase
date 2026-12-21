# SPDX-License-Identifier: Apache-2.0
"""Download only the required fields from both official NYC 311 resources."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode

FIELDS = 'unique_key,created_date,closed_date,agency,borough,status,complaint_type'


def download(directory, dataset, limit):
    endpoint = f'https://data.cityofnewyork.us/resource/{dataset}.csv'
    params = {'$select': FIELDS, '$limit': limit or 50000000}
    if limit:
        params['$order'] = ':id'
    target = directory / (dataset + '.csv')
    temp = target.with_suffix('.part')
    if target.exists():
        raise FileExistsError(target)
    url = endpoint + '?' + urlencode(params, safe='$,:')
    start = time.perf_counter()
    transfer = subprocess.check_output(['curl', '-fsS', '--compressed', '--retry', '2',
                                        '--output', str(temp), '--write-out', '%{size_download}', url], text=True)
    elapsed = time.perf_counter()-start
    with temp.open(encoding='utf-8', newline='') as f:
        reader = csv.reader(f, strict=True)
        if next(reader) != FIELDS.split(','):
            raise ValueError('unexpected schema')
        n = sum(1 for _ in reader)
    if not limit:
        result = subprocess.check_output(['curl', '-fsS', endpoint+'?$select=count(*)'], text=True)
        expected = int(next(csv.DictReader(result.splitlines()))['count'])
        if n != expected:
            raise ValueError(f'{dataset} received {n}, expected {expected}. Check for a changing snapshot.')
    receipt = dict(url=url, seconds=elapsed, wire_bytes=int(transfer), csv_bytes=temp.stat().st_size, rows=n)
    temp.rename(target)
    target.with_suffix('.json').write_text(json.dumps(receipt, indent=2))
    print(receipt, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--limit', type=int, help='rows per resource, ordered by Socrata row ID')
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for resource in ('76ig-c548', 'erm2-nwe9'):
        download(args.directory, resource, args.limit)
