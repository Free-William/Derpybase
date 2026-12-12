# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Break tasks.py's gate on purpose, one way at a time, and check test_tasks.py catches every break.
Run: python3 modules/tasks/mutate.py"""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'tasks.py'), encoding='utf-8').read()
MUTANTS = [
    ("why = None if v in START else", "why = None if True else"),
    ("elif cur == v:", "elif False:"),
    ("if rule is None:", "if False:"),
    ("elif not allowed(rule, by, it, human):", "elif False:"),
    ("elif rule['needs'] and not it.get(rule['needs']):", "elif False:"),
    ("if v in ('claimed', 'running') and not it.get('owner'):", "if False:"),
    ("if v == 'running' and cur == 'done':", "if False:"),
    ("if v in ('checked', 'dropped'):", "if v in ('checked',):"),
    ("(w == 'not-owner' and by != item.get('owner'))", "(w == 'not-owner')"),
    ("(w == 'owner' and by == item.get('owner'))", "(w == 'owner')"),
    ("(w == 'human' and by == human)", "(w == 'human')"),
    ("(w == 'poster' and by == item.get('poster'))", "(w == 'poster')"),
    ("if not it.get('needs'):", "if False:"),
    ("elif by != it['needs']:", "elif False:"),
    ("it['answer'], it['needs'], it['answered'] = v, '', r['at']", "it['answer'], it['answered'] = v, r['at']"),
    ("elif a == 'owner' and it.get('owner') and v != it['owner'] and by not in (it['owner'], human):", "elif False:"),
    ("if v.startswith('-'):", "if False:"),
    ("elif v not in it[a]:", "else:"),
    ("m['from'] in (cur, '*')", "m['from'] == cur"),
    ("                if v == 'open':\n", "                if False:\n"),
    ("if t and hours(t, at) >= int(r['max_hours']):", "if t:"),
    ("if k == 'missing': return not it.get(v)", "if k == 'missing': return True"),
    ("if k == 'owner': return it.get('owner') in away", "if k == 'owner': return True"),
    ("return int(it.get(name) or 0) >= int(n)", "return True"),
    ("if a == 'rechecked': it['found'], it['rechecked'] = v, r['at']", "pass"),
    ("if not MATCH.match(c):", "if False:"),
]
caught = 0
for old, new in MUTANTS:
    assert SRC.count(old) == 1, old
    d = tempfile.mkdtemp(); shutil.copytree(HERE, os.path.join(d, 'tasks'), ignore=shutil.ignore_patterns('tasks.html', '__pycache__'))
    open(os.path.join(d, 'tasks', 'tasks.py'), 'w', encoding='utf-8').write(SRC.replace(old, new))
    r = subprocess.run([sys.executable, os.path.join(d, 'tasks', 'test_tasks.py')], capture_output=True, text=True, env=dict(os.environ, TASKS_ROWS=os.path.join(HERE, 'rows')))
    if r.returncode: caught += 1
    else: print('NOT CAUGHT:', old, '->', new)
    shutil.rmtree(d)
print('tasks mutations: %d of %d caught' % (caught, len(MUTANTS)))
sys.exit(0 if caught == len(MUTANTS) else 1)
