# SPDX-License-Identifier: Apache-2.0
"""Blind W13 offline replay. Run in the sandbox only. D04 executes archived model code."""
import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent / 'cloud-trials/conditions'
sys.path.insert(0, str(TRIAL))
import conditions as trial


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


def choose(rows, attempt):
    calls = caught = 0
    for row in rows:
        calls += row['backend'] == 'cloud'
        try:
            if attempt(row) == 1:
                return 1, calls, caught
        except (ValueError, KeyError, ArithmeticError, TypeError, OSError):
            pass
        caught += 1
    return 0, calls, caught


def options_for(kind):
    with (HERE / 'rows/routes.csv').open(encoding='utf8', newline='') as f:
        return [r for r in csv.DictReader(f) if r['task_kind'] == kind]


def translation(kind, request, witness):
    """Only return steps when the supplied execution witness accepts them."""
    sys.path.insert(0, str(HERE.parent / 'pocket-kin/train'))
    import derpish
    import rules_first_cd
    for row in options_for(kind):
        if row['profile'] == 'open_steps':
            steps = derpish.open_steps(derpish.Language(), request)
        elif row['profile'] == 'rules_first_cd':
            steps = rules_first_cd.predict(request, rules_first_cd.load_rules())
        else:
            continue
        if steps and witness(steps):
            return steps
    return None


def replay():
    trial.set_suite('d2')
    report = []
    for task in trial.TASKS:
        key = task['task']
        checks = [k for k in trial.KEYS if k['task'] == key]

        def attempt(row):
            if row['backend'] == 'code':
                answer = {'claims': claims, 'identity': identity, 'tickets': tickets}[row['profile']]()
            else:
                path = TRIAL / 'runs/D2/replies' / row['model'] / (row['profile'] + '.jsonl')
                answer, = [j['answer'] for j in map(json.loads, path.read_text(encoding='utf8').splitlines())
                           if j['task'] == key]
            text = answer if isinstance(answer, str) else json.dumps(answer)
            return sum(trial.check(task, k, text)[0] for k in checks) / len(checks)

        options = options_for(task['kind'])
        baseline = attempt({'backend': 'cloud', 'model': 'haiku', 'profile': 'd00'})
        score, calls, catches = choose(options, attempt)
        report.append(dict(task=key, always_cloud=baseline, score=score, cloud=calls, catches=catches))
    return report


if __name__ == '__main__':
    results = replay()
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(results)
