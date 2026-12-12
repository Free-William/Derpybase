#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Field Guide: builds index.html from shell.html and the rows in data/examples/pokemon/.

The page is self-contained: the rows are embedded as compact JSON, no network, no images.
  python3 build.py           write index.html
  python3 build.py --check   fail if index.html is stale
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'examples', 'pokemon'))
STATS = ['hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed']


def rows(*p):
    with open(os.path.join(SET, *p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def data():
    P, S = rows('tables', 'pokemon.csv'), rows('tables', 'species.csv')
    E, C, H = rows('tables', 'type_efficacy.csv'), rows('tables', 'coverage.csv'), rows('holds.csv')
    types = []
    for e in E:
        if e['attacker'] not in types:
            types.append(e['attacker'])
    kinds = sorted({p['form_kind'] for p in P}, key=lambda k: (k != 'default', k))
    eggs = sorted({p[c] for p in P for c in ('egg_group_1', 'egg_group_2') if p[c]})
    ti, ki, ei = {t: i for i, t in enumerate(types)}, {k: i for i, k in enumerate(kinds)}, {e: i for i, e in enumerate(eggs)}
    num = lambda v: float(v) if '.' in v else int(v)
    held = {h['key'] for h in H}
    out_p = [[int(p['id']), p['name'], int(p['species_id']), ki[p['form_kind']], ti[p['type_1']],
              ti[p['type_2']] if p['type_2'] else -1, *[int(p[s]) for s in STATS],
              num(p['height_m']), num(p['weight_kg']), int(p['base_experience']) if p['base_experience'] else -1,
              ei[p['egg_group_1']] if p['egg_group_1'] else -1, ei[p['egg_group_2']] if p['egg_group_2'] else -1,
              int(p['generation']) if p['generation'] else 0, int(p['species_generation']), int(p['source_row'])]
             for p in P]
    for p in P:
        assert (p['generation'] == '') == (p['id'] in held), p['name']
    out_s = {s['species_id']: [s['name'], int(s['generation']), int(s['evolves_from'] or 0), int(s['chain_id']),
                               int(s['is_baby']), int(s['is_legendary']), int(s['is_mythical']), int(s['stage'])] for s in S}
    eff = [float(e['factor']) for e in E]
    cov = [[int(c['from_species_id']), c['next_name'], int(c['next_generation'])] for c in C]
    manifest = rows('raw', 'MANIFEST.csv')
    with open(os.path.join(SET, 'raw', 'SHA256SUMS')) as f:
        sums = dict(reversed(l.split()) for l in f if l.strip())
    return {'types': types, 'kinds': kinds, 'eggs': eggs, 'P': out_p, 'S': out_s, 'E': eff, 'C': cov,
            'holds': len(H),
            'manifest': [{k: m[k] for k in ('file', 'source_url', 'pinned_commit', 'fetched', 'licence', 'publisher')} for m in manifest],
            'sums': sums}


def main(argv):
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'pagekit'))
    import pagekit  # noqa: E402
    shell = pagekit.read(os.path.join(HERE, 'shell.html'))
    blob = pagekit.js(data(), separators=(',', ':'), ensure_ascii=False)
    html = pagekit.fill(shell, {'/*UICOREJS*/': pagekit.ui_core(), '/*__DATA__*/null': blob}, 'shell.html')
    import re
    for bad in ('bulbagarden', 'HybridShivam', 'pokeapi.co/media', 'serebii', 'pokemon.com'):
        assert bad.lower() not in html.lower(), f'image source {bad!r} leaked into the page'
    assert not re.search(r'<img\b|\.(png|jpe?g|gif|webp|bmp)\b', html, re.I), 'an image or image link leaked into the page'
    path = os.path.join(HERE, 'index.html')
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    if '--check' in argv:
        if old != html:
            print('index.html is stale: run python3 build.py')
            return 1
        print('index.html is current')
        return 0
    if old != html:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(html)
    print(f'wrote index.html ({len(html) // 1024} KB, {len(json.loads(blob)["P"])} forms)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
