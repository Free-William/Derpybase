"""Train and evaluate Codex DERPY phrase rows. Run beside translator.py."""
import collections
import csv
import functools
import json
import re
from pathlib import Path

import translator as tr
import derpish as dl
import pairing

OUT = Path(__file__).parent / 'bench' / 'rules-first-codex-derpy'
PIN = 'beced02303fa9bf4f3ea6354ae09262440250e9cc6f318b92526c58100bee136'


def samples(data, split):
    for e in data[split]:
        _, user, answer = e['messages']
        ask = user['content'].removeprefix(tr.H.PLAN_ASK)
        yield ask, json.loads(answer['content'])['steps']


def clauses(ask):
    parts = ask.removesuffix('.').split('. ')
    if len(parts) < 2 or not parts[0].startswith('Use the '):
        return '', []
    source = parts[0][8:]
    if not source or any(c in source for c in '*|\n'):
        return '', []
    return source, parts[1:]


def learn(train):
    votes = collections.Counter()
    for ask, steps in train:
        prev, phrases = clauses(ask)
        if len(phrases) != len(steps):
            continue
        for text, step in zip(phrases, steps):
            args = step['args']
            if prev in args:
                pattern = text
                slots = []
                for a in args:
                    if a == prev:
                        slots.append('$prev')
                    elif a and a in pattern and pattern != a:
                        key = '$' + str(len(slots))
                        pattern = pattern.replace(a, key, 1)
                        slots.append(key)
                    else:
                        slots.append(a)
                votes[pattern, step['word'], tuple(slots)] += 1
            prev = step['name']
    return sorted(votes.items())


def compile_rows(rows, minimum=2):
    for (pattern, word, slots), count in rows:
        if count < minimum:
            continue
        rx = ''.join('(?P<v%s>[^.|*]+?)' % s[1:] if re.fullmatch(r'\$\d+', s)
                     else re.escape(s) for s in re.split(r'(\$\d+)', pattern))
        yield re.compile(rx), word, slots


def load_rules(minimum=2):
    with (OUT / 'phrases.csv').open(encoding='utf8', newline='') as f:
        rows = [((r['pattern'], r['word'], json.loads(r['args'])), int(r['support']))
                for r in csv.DictReader(f)]
    return list(compile_rows(rows, minimum))


def predict(ask, rules):
    prev, phrases = clauses(ask)
    result = []
    for i, text in enumerate(phrases):
        choices = set()
        for rx, word, slots in rules:
            hit = rx.fullmatch(text)
            if hit:
                vals = {'$prev': prev, **{'$' + k[1:]: v for k, v in hit.groupdict().items()}}
                choices.add((word, tuple(vals.get(a, a) for a in slots)))
        if len(choices) != 1:
            return []
        word, args = choices.pop()
        prev = 'answer' if i == len(phrases)-1 else 'result %d' % (i+1)
        result.append(dict(name=prev, word=word, args=list(args)))
    return result


def save(name, header, records):
    with (OUT / name).open('w', encoding='utf8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(records)


def benchmark(data):
    OUT.mkdir(parents=True, exist_ok=True)
    if (len(data['train']), len(data['test'])) != (1444, 346):
        raise ValueError('Expected full b44f8376 split. Check D1, PP3 and LP files.')
    assert tr.H.words_pin()['derpish_rows_sha256'] == PIN
    train = list(samples(data, 'train'))
    test = list(samples(data, 'test'))
    assert not set(a for a, _ in train).intersection(a for a, _ in test)
    natural = {r['ask'] + (' Inputs: %s.' % r['data'].replace(';', ', ') if r['data'] else '')
               for r in tr.kin.rows(str(Path(tr.H.COND) / 'rows/tasks.csv'))}
    rows = learn(train)
    save('phrases.csv', 'pattern word args support',
         ((p, w, json.dumps(a), n) for (p, w, a), n in rows))
    rules = load_rules()
    _, lang = pairing.language()
    def canonical(steps):
        return tr.steps_key(dl.open_steps(lang, steps))
    details = []
    counts = collections.Counter()
    single = load_rules(1)
    for i, (ask, gold) in enumerate(test):
        group = 'natural' if ask in natural else 'synthetic'
        pred = predict(ask, rules)
        lines = pairing.lines_of(pred) if pred else []
        parsed = tr._steps(lines) if lines else None
        target = [dict(s, args='|'.join(s['args'])) for s in gold]
        ok = bool(parsed) and canonical(parsed) == canonical(target)
        # A sensitivity check admits single observations too.
        alt = predict(ask, single)
        other = parsed if alt == pred else (tr._steps(pairing.lines_of(alt)) if alt else None)
        for arm, output in [('repeat', parsed), ('singleton', other)]:
            counts[arm, group, 'total'] += 1
            if output:
                counts[arm, group, 'covered'] += 1
                counts[arm, group, 'correct'] += canonical(output) == canonical(target)
        details.append((i, group, ask, int(bool(parsed)), int(ok), json.dumps(lines)))
    save('held.csv', 'index origin ask covered correct lines', details)
    pending = collections.defaultdict(list)
    for i, group, ask, covered, _, _ in details:
        if not covered:
            pending[group, ask].append(i)
    save('fallback.csv', 'origin ask held_indices',
         ((group, ask, json.dumps(ids)) for (group, ask), ids in pending.items()))
    save('results.csv', 'profile arm origin total covered correct',
         (('enthusiast-unified', arm, group, *(counts[arm, group, k] for k in ('total', 'covered', 'correct')))
          for arm in ('repeat', 'singleton') for group in ('natural', 'synthetic')))
    for group in ('natural', 'synthetic'):
        d = [r for r in details if r[1] == group]
        print(group, len(d), len(set(r[2] for r in d)), sum(r[3] for r in d), sum(r[4] for r in d))


if __name__ == '__main__':
    dl.pack_index = functools.cache(dl.pack_index)
    pairing.language = functools.cache(pairing.language)
    tr.H.system = functools.cache(tr.H.system)
    benchmark(tr.H.step_examples())
