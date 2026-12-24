"""Run from modules/derpish. Pass extra sealed ask files on the command line."""
import csv
from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
import handoff

dl = handoff.dl
with tempfile.TemporaryDirectory(dir=here) as tmp:
    rows = Path(tmp) / 'rows'
    shutil.copytree(dl.ROWS, rows)
    for name in ('opens.csv', 'phrasings.csv', 'signals.csv'):
        with (rows / name).open('a', encoding='utf8') as out:
            out.writelines((here / name).read_text(encoding='utf8').splitlines(True)[1:])
    language = dl.Language(rows)
    def evaluate(word, args, values):
        steps = dl.open_steps(language, [dict(name='result', word=word, args=args)])
        run = dl.Run(language, '')
        env = dl.Env(run, dict(program='probe', scope=''), '', values)
        for step in steps:
            assert step['word'] not in dl.tiers(language)
            assert len(step['args'].split('|')) == len(language.slots(step['word'], '')[0])
            env.values[step['name']] = run.step(env, step)
        return env.get('result')
    for items, want in [([], False), ([''], True), (['', 'x'], False)]:
        assert evaluate('ready to pass', 'items|is empty', dict(items=items)) == want
    for ok in (False, True):
        value = evaluate('pass along', 'items|ok|reason', dict(items=[1], ok=ok, reason='wait'))
        assert (value == [1] if ok else isinstance(value, dl.Held))
    assert evaluate('line up next', 'items|always|month of',
                    dict(items=[date(2024, 4, 1),date(2024, 1, 1)])) == [date(2024, 1, 1),date(2024, 4, 1)]
    print('Workflow checks passed')
    from unittest.mock import patch
    for mode in ('additions', 'without broad count'):
        if mode == 'without broad count':
            path = rows / 'phrasings.csv'
            lines = path.read_text().splitlines(True)
            path.write_text(''.join(s for s in lines if not s.startswith('count where,how many {1} are {2},')))
        with patch.object(dl, 'Language', return_value=language):
            for path in [*sorted(here.parent.glob('asks-*.csv')), *map(Path, sys.argv[1:])]:
                print(mode, path.name)
                handoff.score(path, Path(tmp) / "scores.csv")
                with (Path(tmp) / "scores.csv").open(encoding="utf8") as f:
                    scored = list(csv.DictReader(f))
                print("High landed", sum(r["expect"] != "none" and r["pathway"] == "landed" for r in scored))
                print("Wrong ids", [r["id"] for r in scored if r["pathway"] == "wrong"])
