"""Stream two-visit synthetic episodes and package a Studio Pagekit page."""
import argparse
import csv
import random
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'pagekit'))
import pagekit


def rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def build(out, per_month, raw):
    out.mkdir(exist_ok=True, parents=True)
    names = rows(HERE.parents[2] / 'data/examples/gearwell/spec/names.csv')
    first, last = ([r['word'] for r in names if r['slot'] == k] for k in ('first', 'last'))
    eras = rows(HERE / 'eras.csv')
    paths = rows(HERE / 'paths.csv')
    pool = [tuple(p[k] for k in ('origin','destination','diagnosis','procedure'))
            for p in paths for _ in range(int(p['weight']))]
    rng = random.Random(1966)
    counts = Counter()
    with (out / ('claims.csv' if raw else 'sample.csv')).open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['robot_id','robot_name','date','setting','diagnosis','procedure'])
        i = 0
        for year in range(1966,2026):
            for month in range(1,13):
                day = date(year,month,1)
                era = max(e['start'] for e in eras if e['start'] <= day.isoformat())
                growth = (2 * (year - 1966) - 59) * per_month // 120
                for _ in range(max(1, per_month + growth)):
                    i += 1
                    a,b,d,p = rng.choice(pool)
                    counts[year,era,a,b,d,p] += 1
                    if raw or i <= 100:
                        robot = [i, f'{first[i%len(first)]} {last[i//len(first)%len(last)]}-{i}']
                        w.writerow(robot+[day,a,d,'Examination'])
                        w.writerow(robot+[day+timedelta(days=1),b,d,p])
    rolls = [list(k)+[v] for k,v in sorted(counts.items())]
    with (out/'rolls.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['year','period_start','origin','destination','diagnosis','procedure','transfers'])
        w.writerows(rolls)
    (out/'eras.csv').write_bytes((HERE/'eras.csv').read_bytes())
    pagekit.write_data(HERE/'page.html',out/'index.html',dict(eras=eras,rolls=rolls))
    print(i*2,'claims,',i,'transfers,',len(rolls),'rolls')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--per-month',type=int,default=10000)
    ap.add_argument('--raw',action='store_true')
    args = ap.parse_args()
    if args.per_month < 1:
        ap.error('per-month must be positive')
    build(args.out,args.per_month,args.raw)
