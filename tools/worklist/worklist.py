# SPDX-License-Identifier: Apache-2.0
"""Read-only candidate list for a local work session. See README for the three CSV formats."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream, strict=True)


def keyed(rows):
    result = {}
    for row in rows:
        key = row['id'].strip()
        if not key or key in result or None in row or None in row.values():
            raise ValueError(f'missing, duplicate or malformed row for {key!r}')
        result[key] = row
    return result


def sources(folder):
    for row in read(folder / 'CHALLENGES.csv'):
        if not re.fullmatch(r'C\d+', row['id']) or not row['pri'].isdigit():
            raise ValueError('invalid challenge id or priority')
        yield row
    for line in (folder / 'BOUNTIES.md').read_text(encoding='utf-8-sig').splitlines():
        if not re.match(r'^\s*\|\s*B\d+\s*\|', line):
            continue
        parts = re.split(r'(?<!\\)\|', line.strip().strip('|'))
        if len(parts) != 5:
            raise ValueError('expected five columns for ' + parts[0].strip())
        key, goal, proof, source, state = (p.strip().replace(r'\|', '|') for p in parts)
        yield dict(id=key, target=goal, beat_it_by=proof, source=source, status=state,
                   mode='open', pri='3', taken_by='', result='')


def fingerprint(row):
    raw = json.dumps(row, sort_keys=True, ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def brief_hash(row):
    return fingerprint([row['target'], row['beat_it_by'], row.get('source', '')])


def candidates(rows, availability, seen, limit=5):
    """Rank only explicitly reviewed rows. A changed goal requires a fresh assessment."""
    if not 1 <= limit <= 5:
        raise ValueError('limit must be 1 to 5')
    pick, exceptions = [], []
    for key, rule in availability.items():
        r = rows.get(key)
        if not r:
            exceptions.append((key, 'no longer in source'))
            continue
        if rule['decision'] != 'ready':
            if rule['decision'] == 'review':
                exceptions.append((key, rule['reason']))
            elif rule['decision'] != 'defer':
                raise ValueError('unknown decision for '+key)
            continue
        if r['mode'] != 'open' or r['taken_by'].strip() or r['result'].strip():
            continue
        pattern = r'open(?: \(suits: (?:[^()\r\n]|\([^()\r\n]+\))+\))?' if key.startswith('B') else r'open'
        if not re.fullmatch(pattern, r['status']):
            continue
        if not r['target'].strip() or not r['beat_it_by'].strip():
            exceptions.append((key, 'incomplete goal or evidence'))
            continue
        if brief_hash(r) != rule['brief']:
            exceptions.append((key, 'brief changed, reassess'))
            continue
        stamp = fingerprint([r, rule])
        if seen.get(key, {}).get('stamp') == stamp:
            continue
        pick.append((int(r['pri']), int(rule['rank']), key, stamp))
    return sorted(pick)[:limit], sorted(exceptions)


def card(row):
    return ' | '.join([row['id'], row['target'], row['beat_it_by']])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('process', type=Path)
    p.add_argument('--rules', type=Path)
    p.add_argument('--seen', type=Path, help='a previous receipt')
    p.add_argument('--receipt', type=Path, help='write a new, cumulative receipt without replacing a file')
    p.add_argument('--limit', type=int, default=5)
    a = p.parse_args()
    rows = keyed(sources(a.process))
    if not a.rules:
        out = csv.writer(sys.stdout, lineterminator='\n')
        out.writerow(['id', 'decision', 'rank', 'brief', 'reason'])
        for k, r in rows.items():
            out.writerow([k, 'defer', 99, brief_hash(r), 'unassessed'])
        return
    seen = keyed(read(a.seen)) if a.seen else {}
    picks, issues = candidates(rows, keyed(read(a.rules)), seen, a.limit)
    for key, reason in issues:
        print('Review', key, reason, file=sys.stderr)
    for _, _, key, stamp in picks:
        print(card(rows[key]))
        seen[key] = dict(id=key, stamp=stamp)
    if a.receipt:
        with a.receipt.open('x',encoding='utf-8',newline='') as f:
            out = csv.DictWriter(f,fieldnames=['id','stamp'])
            out.writeheader()
            out.writerows(seen.values())


if __name__ == '__main__':
    main()
