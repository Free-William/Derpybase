"""Run from conditions directory. Freeze routes before invoking score."""
import csv
import json
from pathlib import Path
import re
import resource
from statistics import mean
import sys
import time

ROOT = Path(__file__).resolve().parent
MODELS = 'qwen3.5-4b command-r7b gemma4-e2b hermes3-8b llama3.2-3b phi4-mini'.split()
ROUNDS = ('D1', 'D2')
CIDS = 'c00 c02 c04 c06'.split()


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read(d, c, model):
    path = (Path('runs/D1/replies') / model / f'{c}.jsonl' if d == 'D1'
            else Path('runs/D2/pairing') / model / f'p1-{c}.jsonl')
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    by_id = {r['task']: r for r in rows}
    assert len(rows) == len(by_id) == 12
    return by_id


def answer(r):
    a = r.get('answer')
    return a if isinstance(a, str) else json.dumps(a) if a is not None else ''


def valid(r):
    return r['json_ok'] and r['finish'] != 'length' and bool(answer(r).strip())


def pairs(r):
    t = re.findall(r'\w+|[^\w\s]', answer(r).casefold())
    return set(zip(t, t[1:])) if len(t) > 1 else set(zip(t))


def consensus(rows):
    pool = [i for i, r in enumerate(rows) if valid(r)] or list(range(len(rows)))
    tokens = {i: pairs(rows[i]) for i in pool}

    def similarity(i):
        a = tokens[i]
        return mean([len(a & b) / len(a | b) if a or b else 1
                     for j, b in tokens.items() if j != i] or [1])
    return max(pool, key=similarity)


def freeze():
    routes = []
    for d in ROUNDS:
        for c in CIDS:
            data = [read(d, c, m) for m in MODELS]
            for task in sorted(data[0]):
                rows = [x[task] for x in data]
                tried = []
                pick = 0
                for i in (0, 3, 1):
                    tried.append(i)
                    if valid(rows[i]):
                        pick = i
                        break
                for arm, idx, calls in [('qwen', 0, [0]), ('codex-beast', pick, tried),
                                        ('chatgpt-beast', consensus(rows), range(6))]:
                    routes.append(dict(round=d, condition=c, task=task, arm=arm,
                                       model=MODELS[idx], calls=len(calls),
                                       seconds=round(sum(rows[k]['seconds'] for k in calls), 2)))
    write(ROOT / 'routes.csv', routes)


def score():
    sys.path.insert(0, str(ROOT.parents[1]))
    import conditions
    routes = list(csv.DictReader((ROOT / 'routes.csv').read_text().splitlines()))
    summary, detail = [], []
    for d, c, arm in dict.fromkeys((x['round'], x['condition'], x['arm']) for x in routes):
        group = [x for x in routes if (x['round'], x['condition'], x['arm']) == (d, c, arm)]
        rows = [read(d, c, x['model'])[x['task']] for x in group]
        assert {r['task'] for r in rows} == {t['task'] for t in conditions.TASKS}
        scores = conditions.score(map(json.dumps, rows), c)
        detail.extend(dict(round=d, arm=arm, **{k:v for k,v in s.items() if k != 'checks'}) for s in scores)
        keyed = [s['auto'] for s in scores if s['auto'] != '']
        summary.append(dict(round=d, condition=c, arm=arm, keyed=len(keyed),
                            auto=round(mean(keyed), 5), cutoff=sum(r['finish']=='length' for r in rows),
                            not_json=sum(not r['json_ok'] for r in rows),
                            reads=sum(s['pip_reads'] for s in scores),
                            lines=sum(s['derpish_lines'] for s in scores),
                            calls=sum(int(x['calls']) for x in group),
                            seconds=round(sum(float(x['seconds']) for x in group), 2)))
    write(ROOT / 'summary.csv', summary)
    write(ROOT / 'tasks.csv', detail)


if __name__ == '__main__':
    if "--full" in sys.argv:
        ROUNDS = ("D1",)
        CIDS = sorted(p.stem for p in Path("runs/D1/replies/qwen3.5-4b").glob("c??.jsonl"))
        assert len(CIDS) == 16
        sys.path.insert(0, str(ROOT.parents[1]))
        ROOT /= "full"
        ROOT.mkdir(exist_ok=True)
    start = time.monotonic()
    {'freeze': freeze, 'score': score}[sys.argv[1]]()
    print(sys.argv[1], round(time.monotonic()-start, 3), 's',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB peak RSS')
