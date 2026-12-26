"""Print a proposed CHALLENGES.csv. Never modify the source or write the Monday note.

python refresh.py CHALLENGES.csv finals.csv merges.csv LAST_SWEEP TODAY > proposed.csv
Dates are UTC YYYY-MM-DD. Finals use id,round,final,winner. Merges use
pr,merged,sizeable,title,pri,kind,built_by,bar_set,beat_it_by and optionally mode,judge.
Use the upstream yes/no size decision. An empty merged date means unmerged.
"""
import csv
import re
import sys
from datetime import date, timedelta
from pathlib import Path

FIELDS = 'id pri target kind built_by bar_set beat_it_by mode judge round next_due status taken_by result'.split()


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def pr_ranges(target):
    """Read contiguous lists after PR/PRs, stopping at title prose."""
    for marker in re.finditer(r'\bPRs?\s*(?=#?\d)', target, re.I):
        pos = marker.end()
        while item := re.compile(r'#?(\d+)\b(?:\s*[-–]\s*#?(\d+)\b)?').match(target, pos):
            first, last = item.groups()
            yield range(int(first), int(last or first) + 1)
            separator = re.compile(r'\s*[+,/]\s*|\s+').match(target, item.end())
            if not separator:
                break
            pos = separator.end()


def refresh(rows, finals, merges, since, today):
    start, end = map(date.fromisoformat, (since, today))
    if end < start:
        raise ValueError('sweep runs backwards')
    days = {r['pri']: int(r['days']) for r in read(Path(__file__).parent/'rows/refresh.csv')}
    out = [r.copy() for r in rows]
    index = {r['id']: r for r in out}
    if len(index) != len(out) or any(not re.fullmatch(r'C\d+', k) for k in index):
        raise ValueError('invalid or duplicate challenge')
    events = {}
    for f in finals:
        key = f['id'], int(f['round'])
        if events.setdefault(key, f) != f or not f['winner'].strip():
            raise ValueError(key)
        if f['id'] not in index:
            raise ValueError(f'unknown challenge {key[0]}')
        r = index[f['id']]
        if key[1] < int(r['round']):
            continue
        final = date.fromisoformat(f['final'])
        if key[1] != int(r['round']) or final > end:
            raise ValueError(key)
        due = final + timedelta(days=days.get(r['pri'], days['default']))
        r.update(status='final', next_due=due.isoformat())
    for r in out:
        if r['status'] == 'final' and r['next_due'] and date.fromisoformat(r['next_due']) < end:
            key = r['id'], int(r['round'])
            if key not in events:
                raise ValueError(f'{key} needs a recorded winner')
            r.update(status='open', round=str(key[1]+1), next_due='', taken_by='',
                     result='', bar_set=events[key]['winner'])
    seen = [span for r in out for span in pr_ranges(r['target'])]
    last = max((int(k[1:]) for k in index), default=0)
    new = {}
    for m in merges:
        if not m['merged'] or not start < date.fromisoformat(m['merged']) <= end:
            continue
        n = int(m['pr'])
        if m['sizeable'] not in ('yes', 'no') or new.setdefault(n, m) != m:
            raise ValueError(n)
    for n, m in sorted(new.items()):
        if any(n in span for span in seen) or m['sizeable'] == 'no':
            continue
        last += 1
        r = {k: m[k] for k in ('pri', 'kind', 'built_by', 'bar_set', 'beat_it_by')}
        if not all(v.strip() for v in r.values()) or not m['title'].strip():
            raise ValueError(n)
        r.update(id=f'C{last:02}', target=f"PR {n} {m['title']}",
                 mode=(m.get('mode') or '').strip() or 'blind',
                 judge=(m.get('judge') or '').strip() or 'other family',
                 round='1', next_due='', status='open',
                 taken_by='', result='')
        out.append(r)
    return out


if __name__ == '__main__':
    source, finals, merges, since, today = sys.argv[1:]
    result = refresh(read(source), read(finals), read(merges), since, today)
    writer = csv.DictWriter(sys.stdout, FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows(result)
