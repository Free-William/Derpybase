"""Independent sample-only challenge. Append after the upstream plan."""
import csv
import datetime
import os
import random

import sim
from reality_plant import _covered, _days


def add(w, ids):
    rng = random.Random(int(w.s['seed']) * 17 + 23)
    used = {c['mid'] for c in w.reality}
    pool = sorted((m for m in w.members if m['mid'] in ids), key=lambda m: m['mid'])
    stays = {}
    for stay in w.stays:
        stays.setdefault(stay['mid'], []).append(stay)
    ledger = []
    for i, row in enumerate(sim.rows('blind_derpy.csv'), 1):
        for _ in range(10000):
            m = rng.choice(pool)
            if m['mid'] in used or row['sex'] and row['sex'] != m['sex']:
                continue
            day = datetime.date(2022, 3, 1) + datetime.timedelta(days=rng.randrange(1500))
            end = day + datetime.timedelta(days=int(row['gap']))
            busy = _days(m, stays)
            if all(_covered(m, d) and d not in busy for d in (day, end)):
                break
        else:
            raise ValueError(row)
        used.add(m['mid'])
        claims = []
        for j, (date, dx) in enumerate([(day, row['first']), (end, row['second'])]):
            cid = 'D%09d' % (2*i+j)
            claims.append(cid)
            svc = w.services['OFFICE']
            amt = round(float(svc['allowed']) * rng.uniform(.92, 1.08), 2)
            w.reality.append(dict(cid=cid, mid=m['mid'], type='PB', fac=None, thru=date,
                dx=[dx], lines=[], allowed=amt, paid=round(amt*.8, 2), clin=m['pcp']['clin_id'],
                svc='OFFICE', code=svc['code'], pos=svc['pos'], units=1, ra=True, fac_ref=None,
                reality='CD23', **{'from':date}))
        case = dict(scenario=row['scenario'], buster='CD23', member_id=m['mid'],
                    claims=' '.join(claims), first_day=day.isoformat(), last_day=end.isoformat(),
                    label=row['label'])
        w.reality_cases.append(case)
        ledger.append(dict(**case, robot=m['first']+' '+m['last'], first=row['first'], second=row['second']))
    with open(os.path.join(os.environ['D'], 'ledger.csv'), 'w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=ledger[0], lineterminator='\n')
        out.writeheader()
        out.writerows(ledger)
