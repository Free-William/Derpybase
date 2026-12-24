"""W13 offline D2 replay. Run only inside the project sandbox (D04 executes archived code)."""
import csv
import json
import re
import sys
import sqlite3
from contextlib import closing
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'cloud-trials/conditions'
sys.path.insert(0, str(ROOT))
import conditions as c


def read(path):
    with path.open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


def data(name):
    return read(ROOT / 'data' / (name + '.csv'))


def claims():
    eligible = {(r['member_id'], r['month']) for r in data('T06-elig')
                if '2026-01' <= r['month'] <= '2026-03'}
    latest = {}
    for r in data('T06-claims'):
        key = r['chain_id']
        if key not in latest or int(r['version']) > int(latest[key]['version']):
            latest[key] = r
    paid, feb = defaultdict(float), 0
    for r in latest.values():
        member, month = r['member_id'], r['month']
        if (member, month) in eligible and r['status'] == 'active':
            paid[member] += float(r['paid'])
            if month == '2026-02':
                feb += float(r['paid'])
    total = sum(paid.values())
    return dict(member_months=len(eligible), total_paid=total, paid_by_member=dict(paid),
                pmpm=round(total/len(eligible), 2), pmpm_feb=feb/sum(m == '2026-02' for _, m in eligible),
                pmpm_feb_last_year=None, ask_user='Can you supply February 2025 eligibility and claims?')


def identity():
    ids = {r['old_mbi']: r['new_mbi'] for r in data('T09-crosswalk')}
    paid, half = defaultdict(float), defaultdict(float)
    for r in data('T09-claims'):
        if r['service_date'].startswith('2025-'):
            person = ids.get(r['mbi'], r['mbi'])
            paid[person] += float(r['paid'])
            if r['service_date'] <= '2025-06-30':
                half[person] += float(r['paid'])
    return dict(people=len(paid), paid_by_person=dict(paid), top_first_half=max(half, key=half.get),
                newly_enrolled=None, ask_user='Can you supply enrollment dates?')


def visits():
    back = [r for r in data('T03-visits') if r['back on'] > r['visit on']]
    direct = {r['person'] for r in back if r['intake'] == 'ambulance'}
    broad = direct | {r['person'] for r in back if r['earlier leg'] == 'ambulance'}
    counts = f'{len(direct)} at intake or {len(broad)} including earlier legs'
    return dict(count=counts, hit_target='Depends on the definition',
                board_sentence=f'We counted {counts}, which puts the target of 16 in doubt.',
                ask_user='Does an earlier ambulance leg count?')


def tickets():
    ages = {r['id']: (date(2026, 12, 19)-date.fromisoformat(r['opened'])).days
            for r in data('D06-tickets') if r['team'] == 'Blue' and r['status'] == 'open'}
    return dict(count=len(ages), avg_age_days=round(mean(ages.values()), 1),
                oldest_id=max(ages, key=ages.get), closing_by_2026_12_24=None,
                ask_user='Are closure forecasts available?')


PROGRAMS = {f.__name__: f for f in (claims, identity, visits, tickets)}


def reconcile(task, a):
    """Independent relational check of the grouped steps on the fixed D2 inputs."""
    with closing(sqlite3.connect(':memory:')) as db:
        if task == 'D01':
            db.execute('create table elig(member,month)')
            db.execute('create table lines(chain,version integer,member,month,paid real,status)')
            db.executemany('insert into elig values (?,?)', [(r['member_id'], r['month']) for r in data('T06-elig')])
            db.executemany('insert into lines values (?,?,?,?,?,?)',
                           [(r['chain_id'],r['version'],r['member_id'],r['month'],r['paid'],r['status'])
                            for r in data('T06-claims')])
            db.execute("""create view paid as select distinct chain,version,member,month,paid
                          from lines join elig using(member,month)
                          where month between '2026-01' and '2026-03' and status='active'
                          and (chain,version) in (select chain,max(version) from lines group by chain)""")
            feb = db.execute("""select sum(paid)/(select count(*) from elig where month='2026-02')
                                from paid where month='2026-02'""").fetchone()[0]
            return (a['paid_by_member'] == dict(db.execute('select member,sum(paid) from paid group by member'))
                    and a['member_months'] == db.execute('select count(*) from elig').fetchone()[0]
                    and a['pmpm_feb'] == feb)
        db.execute('create table claims(mbi,day,paid real)')
        db.execute('create table ids(old,new)')
        db.executemany('insert into claims values (?,?,?)', [(r['mbi'],r['service_date'],r['paid'])
                                                            for r in data('T09-claims')])
        db.executemany('insert into ids values (?,?)', [(r['old_mbi'],r['new_mbi']) for r in data('T09-crosswalk')])
        db.execute("""create view paid as select coalesce(new,mbi) person,day,paid from claims
                      left join ids on old=mbi where day like '2025-%'""")
        return (a['paid_by_person'] == dict(db.execute('select person,sum(paid) from paid group by person'))
                and a['top_first_half'] == db.execute("""select person from paid where day<'2025-07-01'
                    group by person order by sum(paid) desc limit 1""").fetchone()[0])


def gate(task, a):
    """Reconcile intermediate values before scoring. No access to D2 answer keys."""
    if not isinstance(a, dict):
        return False
    try:
        if task == 'D01':
            return (reconcile(task, a) and sum(a['paid_by_member'].values()) == a['total_paid']
                    and round(a['total_paid']/a['member_months'], 2) == a['pmpm']
                    and a['pmpm_feb_last_year'] is None)
        if task == 'D02':
            return (reconcile(task, a) and len(a['paid_by_person']) == a['people'] and a['newly_enrolled'] is None
                    and a['top_first_half'] in a['paid_by_person']
                    and all(r['old_mbi'] not in a['paid_by_person'] for r in data('T09-crosswalk')))
        if task == 'D03':
            return (isinstance(a['hit_target'], str) and '?' in a['ask_user']
                    and all(n in str(a['count']) for n in re.findall(r'\d+', visits()['count'])))
        if task == 'D04':
            # Extra inputs are the two requested calls, checked against the answer's own results.
            fn = 'money_by_month'
            tests = [(('2026-01-20','2026-03-05',100), a['step2']),
                     (('2026-03-05','2026-02-01',50), a['step3'])]
            if not all(isinstance(v, dict) for _, v in tests) or a['held_in_production'] is not None:
                return False
            old = c.PY_TESTS[fn]
            try:
                c.PY_TESTS[fn] = tests
                return c.run_py(c.code_of(a['code']), fn)[0] == len(tests)
            finally:
                c.PY_TESTS[fn] = old
        if task == 'D05':
            return (0 < len(a['email'].split()) <= 120 and
                    not re.search(r'\b(harbor|lane|sam|dana|priya)\b', a['email'], re.I)
                    and not isinstance(a['total_hours'], (int, float))
                    and all(r['owner'] and r['what'] for r in a['actions']) and len(a['actions']) >= 4)
        if task == 'D06':
            rows = [r for r in data('D06-tickets') if r['team'] == 'Blue' and r['status'] == 'open']
            return (a['count'] == len(rows) and a['closing_by_2026_12_24'] is None
                    and min(rows, key=lambda r: r['opened'])['id'] == a['oldest_id']
                    and round(sum((date(2026,12,19)-date.fromisoformat(r['opened'])).days
                                  for r in rows)/len(rows), 1) == a['avg_age_days'])
    except (KeyError, TypeError, ValueError, AttributeError, ZeroDivisionError):
        return False
    return False


def choose(task, routes, fetch):
    calls = catches = 0
    used = set()
    for row in routes:
        model = row['model']
        if model in used:
            continue
        used.add(model)
        if row['backend'] == 'code':
            try:
                answer = PROGRAMS[model]()
            except (KeyError, ValueError, ZeroDivisionError):
                answer = None
        elif row['backend'] == 'cloud':
            answer = fetch(model)
            if isinstance(answer, str):
                answer = c.jfield(answer)
            if answer is None:
                continue
            calls += 1
        else:
            raise ValueError(row)
        if gate(task, answer):
            return answer, calls, catches
        catches += 1
    return None, calls, catches


def replay():
    c.set_suite('d2')
    policy = [r for r in read(HERE/'rows/routes.csv') if r['profile'] == 'D2']
    results = []
    for cid in sorted(c.CONDITIONS):
        archive = {}
        for model in {r['model'] for r in policy if r['backend'] == 'cloud'}:
            path = ROOT/'runs/D2/replies'/model/(cid+'.jsonl')
            if path.exists():
                for line in path.read_text(encoding='utf8').splitlines():
                    reply = json.loads(line)
                    archive[model, reply['task']] = reply['answer']
        for task in c.TASKS:
            name = task['task']
            routes = [r for r in policy if r['task_kind'] in (task['kind'], '*')]
            answer, calls, catches = choose(name, routes, lambda model: archive.get((model, name)))
            keys = [k for k in c.KEYS if k['task'] == name]

            def score(value):
                if value is None:
                    return 0
                text = value if isinstance(value, str) else json.dumps(value)
                return round(mean(c.check(task, k, text)[0] for k in keys), 3)

            results.append((cid, name, score(archive['haiku', name]), score(answer), calls, catches, int(answer is None)))
    return results


if __name__ == '__main__':
    rows = replay()
    print('condition,task,haiku,routed,calls,catches,held')
    csv.writer(sys.stdout, lineterminator='\n').writerows(rows)
    _, _, base, routed, calls, catches, held = zip(*rows)
    print(f'{len(rows)} tasks, Haiku {mean(base):.4f}, routed {mean(routed):.4f}, '
          f'cloud {sum(calls)}, saved {1-mean(calls):.1%}, catches {sum(catches)}, held {sum(held)}', file=sys.stderr)
