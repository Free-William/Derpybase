#!/usr/bin/env python3
"""Deliberate breaks of library.py and creators.py: each must make test_library.py fail. Prints caught/survived and exits
1 if any survives. Each file is restored after every run, even on Ctrl-C."""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'library.py')
CREATORS = [
    ('creator AI no ignored', "if c['ai_ok'] == 'no': return c['ai_evidence']", "if False: return c['ai_evidence']"),
    ('creator reserved ignored', "if c['welcome'] == 'reserved': return", "if False: return"),
    ('unapproved creator featured', "if c['status'] != 'approved': return", "if False: return"),
    ('welcome uncited', "and 'https://' not in c['welcome_evidence']: return", "and False: return"),
    ('count source uncited', "if not o['source'].startswith('https://'): return", "if False: return"),
    ('lift cap ignored', "small = (reach is not None and reach < book.num('lift_reach_max'))", "small = (reach is not None)"),
    ('proposer approves', "row['status'] = 'proposed';", "row['status'] = row['status'] or 'proposed';"),
    ('refused creator stays', "book.creators.remove(row);", "pass;"),
    ('AI concern ignored', "if c['ai_ok'] == 'concerned': return", "if False: return"),
    ('no check needed', "if not k: return 'no neighbour check yet", "if False: return 'no neighbour check yet"),
    ('failed check featured', "if k['result'] == 'fail': return 'fails the Mister Rogers", "if False: return 'fails the Mister Rogers"),
    ('fail needs no lens', "if not k['lens'] or any(x not in lens", "if False and (x not in lens"),
    ('track of unfeatured creator', "if why: return f'{c[\"name\"]} is not featured", "if False: return f'{c[\"name\"]} is not featured"),
    ('track licence unchecked', "if use not in ('derive', 'derive-share'): return", "if False: return"),
    ('welcome pass dropped', "card['pass'] = 'welcome'; welcome.append(card)", "card['pass'] = 'welcome'"),
    ('track dataset unchecked', "not in {d['dataset'] for d in book.lib.t['datasets']}: return", "and False: return"),
]
MUTANTS = [
    ('https gate off', "return '' if r['url'].startswith('https://') else", "return '' if True else"),
    ('refused licences pass', "if use == 'refuse':", "if use == 'never':"),
    ('unlisted licence passes', "if use is None: return", "if False: return"),
    ('topic gate off', "if x['pattern'] in text: return x['why']", "if False: return x['why']"),
    ('place gate off', "return '' if r.get('place', '') in", "return '' if True or r.get('place', '') in"),
    ('credit not required', "for k in ('dataset', 'title', 'url', 'licence', 'credit',", "for k in ('dataset', 'title', 'url', 'licence',"),
    ('recipe gaps allowed', "!= list(range(1, len(steps) + 1)): return", "!= list(range(1, len(steps) + 1)) and False: return"),
    ('rank gaps allowed', "if lv and lv != list(range(1, len(lv) + 1)):", "if False:"),
    ('duplicates allowed', "x is not r and (x['dataset'] == r['dataset'] or x['url'] == r['url'])", "False"),
    ('proposer sets status', "row['status'] = 'proposed';", "row['status'] = row['status'] or 'proposed';"),
    ('header not checked', "if miss: g, why = 'header'", "if False: g, why = 'header'"),
    ('refused row stays', "        lib.t['datasets'].remove(row)\n", "        pass\n"),
    ('range check off', "if hit and t_rng and not range_covers(hit[t_rng], place):", "if False:"),
    ('range sub match loose', "place['sub'] in [x.strip() for x in m.group(1).split(',')]", "place['sub'] in m.group(1)"),
    ('sister not from notes', "and (r[t_name].split(' ')[1] in note(hit) or nm.split(' ')[1] in note(r))]", "]"),
    ('synonyms ignored', "elif nm in by_syn and len(by_syn[nm]) == 1:", "elif False:"),
    ('blank ranks kept', "            if not v: continue\n", ""),
    ('changed source hidden', "state['receipt']['changed'] = True", "pass"),
    ('detect share ignored', "/ len(vals) >= float(k['share'])", "/ len(vals) >= 0"),
    ('point-only licence fetched', "if not g and use == 'point':", "if False:"),
    ('link order not checked', "if orders != sorted(orders) or", "if False and"),
]


def main():
    caught = survived = 0
    for src, muts in ((SRC, MUTANTS), (os.path.join(HERE, 'creators.py'), CREATORS)):
        c, s = run(src, muts); caught += c; survived += s
    print(f'{caught}/{len(MUTANTS) + len(CREATORS)} mutations caught')
    return 1 if survived else 0


def run(SRC, MUTANTS):
    orig = open(SRC, encoding='utf-8').read(); bak = SRC + '.bak'; shutil.copy(SRC, bak)
    caught = survived = 0
    try:
        for name, a, b in MUTANTS:
            if a not in orig: print(f'STALE  {name}: pattern not found'); survived += 1; continue
            open(SRC, 'w', encoding='utf-8').write(orig.replace(a, b, 1))
            r = subprocess.run([sys.executable, os.path.join(HERE, 'test_library.py')], capture_output=True, text=True)
            ok = r.returncode != 0
            caught += ok; survived += not ok
            print(('caught  ' if ok else 'SURVIVED') + ' ' + name)
    finally:
        shutil.copy(bak, SRC); os.remove(bak)
    return caught, survived


if __name__ == '__main__':
    sys.exit(main())
