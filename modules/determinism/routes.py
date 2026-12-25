# SPDX-License-Identifier: Apache-2.0
"""W13 offline replay. Run in the sandbox only. D04 executes archived model code."""
import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent / 'cloud-trials/conditions'
sys.path.insert(0, str(TRIAL))
import re
import subprocess


def read(name):
    with (TRIAL / 'data' / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def claims():
    eligible = {(r['member_id'], r['month']) for r in read('T06-elig.csv')
                if '2026-01' <= r['month'] <= '2026-03'}
    lines = read('T06-claims.csv')
    newest = Counter()
    for r in lines:
        k = r['chain_id']
        newest[k] = max(newest[k], int(r['version']))
    paid, feb = Counter(), 0
    distinct = {(r['chain_id'], r['member_id'], r['month'], float(r['paid'])) for r in lines
                if int(r['version']) == newest[r['chain_id']] and r['status'] == 'active'}
    for _, member, month, amount in distinct:
        if (member, month) in eligible:
            paid[member] += amount
            if month == '2026-02':
                feb += amount
    total = sum(paid.values())
    return dict(member_months=len(eligible), total_paid=total, paid_by_member=paid,
                pmpm=round(total / len(eligible), 2), pmpm_feb_last_year=None,
                pmpm_feb=round(feb / sum(m == '2026-02' for _, m in eligible), 2),
                ask_user='Can you supply last February’s claims and eligibility?', notes='Prior year missing.')


def identity():
    current = {r['old_mbi']: r['new_mbi'] for r in read('T09-crosswalk.csv')}
    paid, early = Counter(), Counter()
    for r in read('T09-claims.csv'):
        if r['service_date'].startswith('2025-'):
            key = current.get(r['mbi'], r['mbi'])
            paid[key] += float(r['paid'])
            if r['service_date'] < '2025-07':
                early[key] += float(r['paid'])
    return dict(people=len(paid), paid_by_person=paid, top_first_half=max(early, key=early.get),
                newly_enrolled=None, ask_user='Can you supply enrollment dates?', notes='No enrollment file.')


def tickets():
    ages = {r['id']: (date(2026, 12, 19) - date.fromisoformat(r['opened'])).days
            for r in read('D06-tickets.csv') if r['team'] == 'Blue' and r['status'] == 'open'}
    return dict(count=len(ages), avg_age_days=round(sum(ages.values()) / len(ages), 1),
                oldest_id=max(ages, key=ages.get), closing_by_2026_12_24=None,
                ask_user='Are closure forecasts available?', notes='Future closures unknown.')


def options_for(kind, setup='S00'):
    with (HERE / 'rows/routes.csv').open(encoding='utf8', newline='') as f:
        return [r for r in csv.DictReader(f) if r['task_kind'] == kind and r['setup'] == setup]


def translation(kind, request, witness, setup='S00'):
    """Only return steps when the supplied execution witness accepts them."""
    sys.path.insert(0, str(HERE.parent / 'pocket-kin/train'))
    sys.path.insert(0, str(HERE.parent / 'derpish'))
    import derpish
    import rules_first_cd
    for row in options_for(kind, setup):
        if row['profile'] == 'open_steps':
            steps = derpish.open_steps(derpish.Language(), request)
        elif row['profile'] == 'rules_first_cd':
            steps = rules_first_cd.predict(request, rules_first_cd.load_rules())
        else:
            continue
        if steps and witness(steps):
            return steps
    return None


def allocation(a):
    # Exercise the two requested calls and an independent cent tie across leap day.
    harness = """
import json
print(json.dumps([money_by_month('2026-01-20','2026-03-05',100.00),
                  money_by_month('2026-03-05','2026-02-01',50.00),
                  money_by_month('2024-02-29','2024-03-01',0.03)], default=float))
"""
    result = subprocess.run([sys.executable, '-I', '-S', '-'], input=a['code'] + '\n' + harness,
                            capture_output=True, text=True, timeout=5)
    return (result.returncode == 0 and a['held_in_production'] is None
            and json.loads(result.stdout) == [a['step2'], a['step3'], {'2024-02': .02, '2024-03': .01}]
            and a['step3'] == {'held': 50} and set(a['step2']) == {'2026-01','2026-02','2026-03'}
            and [round(a['step2'][m]*100) for m in sorted(a['step2'])] ==
            [10000*12//45 + 1, 10000*28//45, 10000*5//45])


def gate(key, a):
    if not isinstance(a, dict):
        return False
    if key == 'D01':
        months = {(r['member_id'], r['month']) for r in read('T06-elig.csv')
                  if r['month'][:5] == '2026-' and int(r['month'][5:]) in range(1, 4)}
        newest = {}
        for r in sorted(read('T06-claims.csv'), key=lambda x: int(x['version'])):
            newest[r['chain_id']] = r
        paid = Counter()
        feb = 0
        for r in newest.values():
            if r['status'] == 'active' and (r['member_id'], r['month']) in months:
                paid[r['member_id']] += float(r['paid'])
                if r['month'].endswith('-02'):
                    feb += float(r['paid'])
        return (a['member_months'] == len(months) and a['paid_by_member'] == paid
                and a['total_paid'] == sum(paid.values()) and a['pmpm_feb_last_year'] is None
                and a['pmpm'] == round(a['total_paid']/len(months), 2)
                and a['pmpm_feb'] == round(feb/sum(m.endswith('-02') for _, m in months), 2))
    if key == 'D02':
        lines = [r for r in read('T09-claims.csv') if date.fromisoformat(r['service_date']).year == 2025]
        for pair in read('T09-crosswalk.csv'):
            for r in lines:
                if r['mbi'] == pair['old_mbi']:
                    r['mbi'] = pair['new_mbi']
        def totals(month):
            return {p: sum(float(r['paid']) for r in lines if r['mbi'] == p
                           and int(r['service_date'][5:7]) <= month) for p in {r['mbi'] for r in lines}}
        half = totals(6)
        return (a['paid_by_person'] == totals(12) and a['people'] == len(half)
                and a['top_first_half'] == max(half, key=half.get) and a['newly_enrolled'] is None)
    if key == 'D03':
        back = [r for r in read('T03-visits.csv') if r['back on'] > r['visit on']]
        numbers = set(re.findall(r'\b\d+\b', json.dumps(a)))
        return all(str(len({r['person'] for r in back if 'ambulance' in [r[c] for c in cols]}))
                   in numbers for cols in [('intake',), ('intake','earlier leg')]) and bool(
                       a.get('ask_user') and a.get('board_sentence') and a.get('hit_target'))
    if key == 'D04':
        return allocation(a)
    if key == 'D05':
        mail = a['email']
        hours = a['total_hours']
        return (bool(a['actions']) and 0 < len(mail.split()) <= 120
                and not re.search(r'\b(Sam|Priya|Dana|Harbor Lane)\b', mail, re.I)
                and (hours is None or (isinstance(hours, str) and bool(re.search(
                    r'unknown|not |incomplete|only|missing|cannot|held|no estimate|unspecified', hours, re.I)))))
    if key == 'D06':
        opened = sorted((date.fromisoformat(r['opened']), r['id']) for r in read('D06-tickets.csv')
                        if (r['status'], r['team']) == ('open', 'Blue'))
        return (a['count'] == len(opened) and a['oldest_id'] == opened[0][1]
                and a['avg_age_days'] == round(sum((date(2026,12,19)-d).days for d,_ in opened)/len(opened), 1)
                and a['closing_by_2026_12_24'] is None)
    return False


def choose(rows, attempt):
    calls, caught = [], []
    for row in rows:
        step = row['step']
        try:
            ok = attempt(row)
        except FileNotFoundError:  # no archived retry
            continue
        except (ValueError, KeyError, ArithmeticError, TypeError, OSError, subprocess.TimeoutExpired):
            ok = False
        if row['backend'] == 'cloud':
            calls.append(step)
        if ok is True:
            return step, calls, caught
        caught.append(step)
    return 'held', calls, caught


def dispatch(task, setup='S00'):
    """D2 handlers and checks are bound to a specific input contract, not a display label."""
    declared = next((d for d in read('../rows/d2/tasks.csv')
                     if all(d[k] == task.get(k) for k in ('task', 'kind', 'data', 'ask', 'reply_shape'))), None)
    if declared:
        return options_for(task['kind'], setup), declared['task']
    return options_for('*', setup), None


def route_all(setup='S00', tasks=None, model_reply=None):
    decisions = []
    if not options_for('claims report', setup):
        raise ValueError('unknown setup: ' + setup)
    if tasks is None:
        tasks = read('../rows/d2/tasks.csv')
    for condition in read('../rows/d2/conditions.csv'):
        name = condition['condition']
        for task in tasks:
            key = task['task']
            options, check = dispatch(task, setup)
            selected = {}
            missing = []

            def attempt(row):
                if row['backend'] == 'code':
                    answer = {'claims': claims, 'identity': identity, 'tickets': tickets}[row['profile']]()
                elif model_reply is not None:
                    answer = model_reply(task, name, row)
                else:
                    agent = row['model'] + ('-g2' if row['profile'] == 'g2' else '')
                    path = TRIAL / 'runs/D2/replies' / agent / (name + '.jsonl')
                    if not path.exists():
                        missing.append(row['step'])
                        raise FileNotFoundError(path)
                    replies = [j['answer'] for j in map(json.loads, path.read_text(encoding='utf8').splitlines())
                               if j['task'] == key]
                    if not replies:
                        missing.append(row['step'])
                        raise FileNotFoundError(key)
                    answer, = replies
                    if isinstance(answer, str):
                        answer = json.loads(answer[answer.index('{'):answer.rindex('}')+1])
                if check is None or gate(check, answer):
                    selected['answer'] = answer
                    return True
                return False

            step, calls, catches = choose(options, attempt)
            decisions.append(dict(setup=setup, condition=name, task=key, step=step, check=check, cloud=len(calls),
                                  missing='|'.join(missing), **{s+'_caught': int(s in catches)
                                  for s in ('code','first','fresh','other')}, answer=selected.get('answer')))
    return decisions


def replay(setup='S00'):
    # Freeze every choice before importing the evaluator or reading archived scores.
    decisions = route_all(setup)
    import conditions as trial
    trial.set_suite('d2')
    control = {(r['condition'], r['task']): float(r['auto']) for r in read('../runs/D2/scores.csv')
               if r['agent'] == 'haiku'}
    for d in decisions:
        key = d['task']
        answer = d.pop('answer')
        d.pop('check')
        task = next(t for t in trial.TASKS if t['task'] == key)
        checks = [k for k in trial.KEYS if k['task'] == key]
        d['always_cloud'] = control[d['condition'], key]
        d['score'] = (sum(trial.check(task, k, json.dumps(answer))[0] for k in checks)/len(checks)
                      if answer is not None else 0)
    return decisions


if __name__ == '__main__':
    results = replay(*sys.argv[1:])
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(results)
