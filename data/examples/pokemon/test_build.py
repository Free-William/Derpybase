#!/usr/bin/env python3
"""Every check in build.py must reject a known-bad input. Run: python3 test_build.py"""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

RAW = build.load()
GOOD_TABLES, GOOD_HOLDS = build.transform(copy.deepcopy(RAW))
passed = failed = 0


def expect(code, mutate, stage='raw'):
    global passed, failed
    if stage == 'raw':
        raw = copy.deepcopy(RAW)
        mutate(raw)
        run = lambda: build.transform(raw)
    else:
        t = copy.deepcopy(GOOD_TABLES)
        mutate(t)
        run = lambda: build.check_tables(t)
    try:
        run()
    except build.CheckFailed as e:
        if str(e).startswith(code):
            passed += 1
            return
        print(f'FAIL {code}: rejected by the wrong check: {e}')
    else:
        print(f'FAIL {code}: known-bad input was accepted')
    failed += 1


def poke(raw, name):
    return next(r for r in raw['pokemon'] if r['pokemon'] == name)


def sp(raw, name):
    return next(r for r in raw['species'] if r['identifier'] == name)


expect('R1', lambda r: r['actual'].__setitem__('pokemon_df.csv.gz', '0' * 64))
expect('R1', lambda r: r['manifest'].remove('pokeapi_types.csv.gz'))
expect('R4', lambda r: poke(r, 'mew').__setitem__('defense', '\u00b2'))
expect('R7', lambda r: (r['efficacy'].append(dict(r['efficacy'][0])), r['efficacy'].pop(1)))
expect('R8', lambda r: poke(r, 'onix').__setitem__('weight', '0'))
expect('R8', lambda r: poke(r, 'onix').__setitem__('height', 'NA'))
expect('R2', lambda r: [x.pop('speed') for x in r['pokemon']])
expect('R3', lambda r: poke(r, 'pikachu').__setitem__('type_1', 'sound'))
expect('R3', lambda r: poke(r, 'bulbasaur').__setitem__('type_2', 'grass'))
expect('R4', lambda r: poke(r, 'mew').__setitem__('attack', '0'))
expect('R4', lambda r: poke(r, 'mew').__setitem__('speed', '256'))
expect('R4', lambda r: poke(r, 'mew').__setitem__('hp', 'NA'))
expect('R5', lambda r: poke(r, 'ivysaur').__setitem__('id', '1'))
expect('R6', lambda r: poke(r, 'eevee').__setitem__('species_id', '99999'))
expect('R7', lambda r: r['efficacy'].pop())
expect('R7', lambda r: r['efficacy'][5].__setitem__('damage_factor', '400'))
expect('S1', lambda r: sp(r, 'ivysaur').__setitem__('evolves_from_species_id', '900'))
def loop(r):
    sp(r, 'bulbasaur')['evolves_from_species_id'] = '3'
expect('S2', loop)
expect('T1', lambda t: t['pokemon'][0].__setitem__('total', 1), stage='tables')
expect('T2', lambda t: t['species'].pop(0), stage='tables')
expect('T3', lambda t: t['species'][0].__setitem__('stage', 4), stage='tables')
expect('T4', lambda t: t['pokemon'][1].__setitem__('form_kind', 'mega'), stage='tables')
expect('T5', lambda t: t['pokemon'][0].__setitem__('egg_group_1', '//archives.example/001.png'), stage='tables')
expect('T5', lambda t: t['coverage'][0].__setitem__('note', 'see art.JPG'), stage='tables')
expect('T5', lambda t: t['species'][0].__setitem__('name', 'https://example.org/x'), stage='tables')

# good-path facts the explorer relies on
facts = [
    (len(GOOD_TABLES['pokemon']) == 949, '949 forms'),
    (len(GOOD_TABLES['type_efficacy']) == 324, '18 x 18 type chart'),
    (len(GOOD_HOLDS) == 147 and all(h['column'] == 'generation' for h in GOOD_HOLDS), '147 form generations held'),
    (next(s for s in GOOD_TABLES['species'] if s['name'] == 'charizard')['stage'] == 3, 'charizard is stage 3'),
    (next(p for p in GOOD_TABLES['pokemon'] if p['name'] == 'venusaur-mega')['generation'] == '', 'mega generation held, not copied'),
    (next(p for p in GOOD_TABLES['pokemon'] if p['name'] == 'pikachu-alola-cap')['form_kind'] == 'costume', 'pikachu caps are costumes'),
    (sum(p['form_kind'] == 'regional' for p in GOOD_TABLES['pokemon']) == 18, '18 regional forms'),
    (next(x for x in GOOD_TABLES['type_efficacy'] if x['attacker'] == 'ground' and x['defender'] == 'flying')['factor'] == 0, 'ground cannot hit flying'),
]
for ok, label in facts:
    if ok:
        passed += 1
    else:
        failed += 1
        print('FAIL fact:', label)

print(f'{passed} passed, {failed} failed')
sys.exit(1 if failed else 0)
