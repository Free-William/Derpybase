"""Read-only routing over a folded link snapshot."""
import csv
import re
from pathlib import Path

HEADER = ['thread', 'owner', 'job', 'branch', 'pr']


def routes(path):
    index, owners = {}, {}
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != HEADER:
            raise ValueError('Expected ' + ','.join(HEADER))
        for row in rows:
            thread, owner = row['thread'], row['owner']
            if (None in row or not all(v is not None and v == v.strip() for v in row.values())
                    or not thread or not owner or not any(row[k] for k in HEADER[2:])
                    or owners.setdefault(thread, owner) != owner):
                raise ValueError('Invalid or conflicting route at line %d' % rows.line_num)
            for kind in HEADER[2:]:
                key = row[kind]
                if not key:
                    continue
                if kind == 'pr' and not re.fullmatch('[1-9][0-9]*', key):
                    raise ValueError('Expected a PR number at line %d' % rows.line_num)
                if index.setdefault((kind, key), thread) != thread:
                    raise ValueError('Conflicting %s route for %s' % (kind, key))
    return index, owners


def matches(body, index):
    hits = set()
    for (kind, key), thread in index.items():
        token = re.escape(key)
        if kind == 'branch':
            found = re.search(r'(?<![\w./-])' + token + r'(?=$|/|[^\w./-]|\.(?!\w))', body)
        elif kind == 'pr':
            pattern = r'(?:(?<![\w/])PR\s*#?\s*|/pull/)' + token + r'(?!\w)'
            found = re.search(pattern, body, re.I)
        else:
            found = re.search(r'(?<![\w./-])' + token + r'(?![\w/-]|\.[\w])', body)
        if found:
            hits.add(thread)
    return hits


def render(path, entities, messages):
    index, owners = routes(path)
    groups = {thread: [] for thread in owners}
    for key, item in sorted(entities.items()):
        if not key.startswith('work:') or item.get('mode') == 'play' or item.get('status') in ('done', 'checked'):
            continue
        thread = index.get(('job', key))
        owner = item.get('owner', '').removeprefix('member:') or 'unclaimed'
        groups.setdefault(thread, []).append('%s [%s, %s] %s' % (
            key, item.get('status', 'open'), owner, ' '.join(item.get('title', '').split())))
    for when, mid, body in messages:
        for thread in matches(body, index) or {None}:
            groups.setdefault(thread, []).append('%s %s %s' % (when, mid, ' '.join(body.split())))
    lines = []
    for thread in sorted(owners) + [None]:
        if thread is None and not groups.get(thread):
            continue
        lines.append('## %s · %s' % (thread, owners[thread]) if thread else '## Unrouted')
        lines.extend('- ' + entry for entry in groups[thread])
    return '\n'.join(lines)


def draft(path, kind, job, brief, result, writer, seq, seen):
    index, owners = routes(path)
    thread = index.get(('job', job))
    if not thread or not brief.strip() or not result.strip():
        raise ValueError('Expected a routed job, brief and result path')
    with Path(__file__).with_name('rows').joinpath('job-kinds.csv').open(encoding='utf-8', newline='') as f:
        steps = {r['kind']: r['seal'] for r in csv.DictReader(f)}
    branches = [key for (k, key), t in index.items() if k == 'branch' and t == thread]
    if kind not in steps or len(branches) != 1:
        raise ValueError('Expected a known job kind and one branch for the thread')
    brief, result = (' '.join(value.split()).replace('|', '¦') for value in (brief, result))
    return (f'Draft (unreserved) {writer}.{seq:06d} seen={seen} | {kind} {job} | {owners[thread]} | '
            f'{brief} | {branches[0]} | {steps[kind]} | result {result} | return {thread}')


def main(link, cfg, home, argv):
    import argparse
    parser = argparse.ArgumentParser(prog='derpy digest')
    parser.add_argument('--routes', type=Path, default=Path(__file__).with_name('rows') / 'routes.csv')
    parser.add_argument('--last', type=int, default=40)
    parser.add_argument('--draft', nargs=4, metavar=('KIND', 'JOB', 'BRIEF', 'RESULT'))
    args = parser.parse_args(argv)
    if args.last < 1:
        parser.error('--last must be positive')
    switch = link.sb()
    bus = link.link_bus(cfg)
    if args.draft:
        writer = cfg['link_writer']
        state = str(home / 'link-state.json')
        entries = list(bus.entries())
        seq = switch.last_of(entries, writer, state)[0] + 1
        seen = 1 + max([switch.seen_of(e['data']) for e in entries] + [switch.own_seen(state, writer)])
        print(draft(args.routes, *args.draft, writer, seq, seen))
    else:
        fold = switch.fold_bus(bus)
        print(render(args.routes, switch.current(fold), link.folded_inbox(switch, fold, args.last)))
    return 0
