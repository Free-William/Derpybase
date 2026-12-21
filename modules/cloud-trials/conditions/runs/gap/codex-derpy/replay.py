"""Replay pinned local records only. Run on reviewed archives in a disposable container."""
import csv
import json
import re
import resource
import sys
import time
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import conditions

MODELS = ['qwen3.5-4b', 'command-r7b', 'gemma4-e2b', 'hermes3-8b', 'llama3.2-3b', 'phi4-mini']


def choose(group):
    tokens = {}
    for model, row in group.items():
        answer = row['answer']
        if row['json_ok'] and row['finish'] == 'stop' and answer and str(answer).strip():
            body = answer if isinstance(answer, str) else json.dumps(answer)
            tokens[model] = set(re.findall('[a-z0-9]+', body.lower()))

    def agreement(model):
        a = tokens[model]
        return sum(len(a & b) / max(1, len(a | b)) for other, b in tokens.items() if other != model)

    return max(tokens, key=agreement, default=MODELS[0])


def packet(folder, name):
    groups = {t['task']: {} for t in conditions.TASKS}
    for model in MODELS:
        with (folder / model / name).open() as src:
            for row in map(json.loads, src):
                group = groups[row['task']]
                assert model not in group
                group[model] = row
    assert all(list(g) == MODELS for g in groups.values())
    return groups


def main():
    start = time.perf_counter()
    out = []
    for cohort, subdir in [('D1', 'D1/replies'), ('D2-pairing', 'D2/pairing')]:
        folder = ROOT / 'runs' / subdir
        files = sorted((folder / MODELS[0]).glob('*.jsonl'))
        assert len(files) == (16 if cohort == 'D1' else 12)
        for path in files:
            groups = packet(folder, path.name)
            picks = [choose(g) for g in groups.values()]
            for arm in ['qwen', 'ensemble']:
                selected = picks if arm == 'ensemble' else [MODELS[0]] * len(groups)
                rows = [g[m] for m, g in zip(selected, groups.values())]
                cost = [r for g in groups.values() for r in g.values()] if arm == 'ensemble' else rows
                scores = conditions.score(map(json.dumps, rows), path.stem.split('-')[-1])
                keyed = [r['auto'] for r in scores if r['auto'] != '']
                out.append(dict(cohort=cohort, packet=path.stem, arm=arm, keyed=len(keyed),
                                auto=round(mean(keyed), 6), cut=sum(r['finish']=='length' for r in rows),
                                bad_json=sum(not r['json_ok'] for r in rows),
                                pip_reads=sum(r['pip_reads'] for r in scores),
                                lines=sum(r['derpish_lines'] for r in scores),
                                source_seconds=round(sum(r['seconds'] for r in cost), 1),
                                writers='|'.join(selected)))
    with (HERE / 'scores.csv').open('w', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=out[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)
    print(time.perf_counter()-start, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    main()
