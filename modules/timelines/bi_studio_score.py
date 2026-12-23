# SPDX-License-Identifier: Apache-2.0
"""Score desktop Studio captures against the pinned answers. Emit only observed attempts."""
import argparse
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

from bi_score import ROWS, score

_SOFTWARE_RENDERER = re.compile(
    r'(?i)(?:\bswiftshader\b|\bllvmpipe\b|\bsoftpipe\b|\blavapipe\b|\bwarp\b|'
    r'microsoft basic render(?: driver)?|software (?:rasterizer|renderer)|mesa offscreen|\bsubzero\b)'
)


def observed(path, references, renderer=None):
    raw = path.read_bytes()
    c = json.loads(raw)
    datetime.datetime.fromisoformat(c['at'].replace('Z', '+00:00'))
    key = c['dataset'], str(c['scale']), c['move']
    ref = references[key]
    answer = ref['answer_json']
    if hashlib.sha256(answer.encode()).hexdigest() != ref['sha256']:
        raise ValueError(f'{path}: reference digest mismatch')
    adapter = c.get('adapter')
    adapter_name = (adapter.get('renderer').strip()
                    if isinstance(adapter, dict) and isinstance(adapter.get('renderer'), str) else '')
    if (c['engine'] not in ('studio-live', 'studio-rolled')
            or not isinstance(adapter, dict)
            or adapter.get('webgl2') is not True
            or adapter.get('software') is not False
            or not adapter_name
            or _SOFTWARE_RENDERER.search(adapter_name)):
        raise ValueError(f'{path}: expected hardware WebGL2')
    if renderer and renderer not in adapter_name:
        raise ValueError(f'{path}: expected hardware WebGL2 renderer matching {renderer!r}, got {adapter_name!r}')
    evidence = f' evidence=captures/{path.name} sha256={hashlib.sha256(raw).hexdigest()}'
    if c.get('errors'):
        return [c['at'], c['machine'], c['scale'], c['move'], c['engine'], *[''] * 6,
                c['dataset'] + ' blocked: ' + c['errors'][0] + evidence]
    if c['move'] == 'I7':
        for run in c['runs']:
            frames = run['frames_ms']
            if (len(frames) != 5 or any(type(t) not in (int, float) or not math.isfinite(t) or t <= 0
                                        for t in frames) or statistics.median(frames) != run['ms']):
                raise ValueError(f'{path}: invalid slider traversal')
    row = score(c, json.loads(answer))
    row[-1] += evidence
    if c['engine'] == 'studio-rolled' and c['move'] in ('I4', 'I7', 'I8'):
        row[-1] += ' fallback=' + ('late-delta' if c['move'] == 'I8' else 'detail')
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    parser.add_argument('--renderer', default=None,
                        help='optional substring required in adapter.renderer (e.g. "RTX 5060")')
    args = parser.parse_args()
    with (ROWS / 'bi_reference.csv').open(newline='', encoding='utf8') as f:
        refs = {(r['dataset'], r['scale'], r['move']): r for r in csv.DictReader(f)}
    rows = [observed(path, refs, renderer=args.renderer) for path in sorted(args.captures.glob('*-studio-*.json'))]
    if not rows or len({(r[-1].split()[0], r[1], str(r[2]), r[3], r[4]) for r in rows}) != len(rows):
        parser.error('empty or duplicate capture set')
    csv.writer(sys.stdout, lineterminator='\n').writerows(rows)


if __name__ == '__main__':
    main()
