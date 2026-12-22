# SPDX-License-Identifier: Apache-2.0
"""Turn engine-only move logs (hyper_moves.py, pbi_engine.ps1) into captures bi_score.py reads.

Usage: python engine_caps.py MOVES_JSONL OUT_DIR ENGINE SOURCE
"""
import datetime
import json
import sys
from pathlib import Path

DATASETS = {'nyc-final': ('nyc-311', '2000000')}


def main():
    src, out, engine, source = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    out.mkdir(parents=True, exist_ok=True)
    at = datetime.datetime.fromtimestamp(src.stat().st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    n = 0
    for line in src.read_text(encoding='utf8').splitlines():
        r = json.loads(line)
        if r.get('kind') != 'move':
            continue
        ds, scale = DATASETS.get(r['dataset'], ('gearwell-bonkers', r['dataset'].lstrip('g')))
        cap = dict(at=at, machine='beast', dataset=ds, scale=scale, move=r['move'], engine=engine,
                   source=source, runs=r['runs'], errors=[r['error']] if r.get('error') else [])
        (out / f"{ds}-{scale}-{engine}-{r['move']}.json").write_text(json.dumps(cap), encoding='utf8')
        n += 1
    print(n, 'captures')


if __name__ == '__main__':
    main()
