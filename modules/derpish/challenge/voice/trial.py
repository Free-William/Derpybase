"""Render paired replies, export a reader packet or score returned JSONL."""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import rows, worlds

PATTERNS = {r['op']: r for r in rows(HERE / 'patterns.csv')}
ARMS = ('plain', 'pip')


def cases():
    for world, _, key in worlds():
        desk, any_leg = key['counts']
        op = world['decision']
        if op == 'open':
            op = 'same' if desk == any_leg else 'ask'
        yield dict(op=op, desk=desk, any=any_leg, extra=int(key['witness']))
    for r in rows(HERE / 'fixtures.csv'):
        yield dict(op=r['op'], **dict(s.split('=', 1) for s in r['fields'].split()))
    orders = rows(HERE / 'orders.csv')
    lines = rows(HERE / 'lines.csv')
    amounts = {r['order']: int(r['cents']) for r in orders}
    if len(amounts) != len(orders) or {r['order'] for r in lines} != set(amounts):
        raise ValueError('Expected unique orders and matching keys')
    for order in amounts:
        n = sum(r['order'] == order for r in lines)
        if n > 1:
            yield dict(op='join', order=order, matches=n, total=sum(amounts.values()))


def deck():
    pairs = [(arm, case) for case in cases() for arm in ARMS]
    random.Random(131).shuffle(pairs)
    for i, (arm, case) in enumerate(pairs, 1):
        p = PATTERNS[case['op']]
        yield dict(id=i, question=p['question'], answer=p[arm].format(**case)), arm, case


def index(records, cards):
    out = {}
    valid = {card["id"] for card, _, _ in cards}
    for r in records:
        i = r['id']
        if type(i) is not int or i in out or i not in valid:
            raise ValueError(f'Bad or repeated id {i}')
        out[i] = r
    return out


def score(records, charm=False):
    cards = list(deck())
    replies = index(records, cards)
    for arm in ARMS:
        values, losses = [], {}
        for card, label, expected in cards:
            if label != arm:
                continue
            i = card['id']
            reply = replies.get(i, {})
            if charm:
                rating = reply.get('rating')
                if type(rating) is int and 1 <= rating <= 5:
                    values.append(rating)
                else:
                    losses[i] = 'missing or invalid rating'
                continue
            got = reply.get('row')
            if not isinstance(got, dict):
                losses[i] = 'missing or malformed row'
            else:
                diff = {k: [expected.get(k), got.get(k)] for k in sorted(expected.keys() | got.keys())
                        if k not in expected or k not in got or type(expected[k]) != type(got[k])
                        or expected[k] != got[k]}
                if diff:
                    losses[i] = diff
            values.append(int(i not in losses))
        yield dict(arm=arm, n=len(values), mean=sum(values)/len(values) if values else None,
                   losses=losses)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'cards':
        results = (card for card, _, _ in deck())
    elif mode in ('precision', 'charm'):
        results = score((json.loads(line) for line in sys.stdin), mode == 'charm')
    else:
        raise SystemExit('Use cards, precision or charm')
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
