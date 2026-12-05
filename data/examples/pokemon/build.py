#!/usr/bin/env python3
"""Pokémon base stats as a DERPYBase example set.

Reads raw/ (gzipped files exactly as fetched, pinned in MANIFEST.csv, hashed in SHA256SUMS) and writes:

  tables/pokemon.csv        one row per Pokémon form in the source (949), stats and types as given
  tables/species.csv        one row per species the forms belong to, with its evolution link
  tables/type_efficacy.csv  attacker x defender damage factor for the 18 battle types (324 rows)
  tables/coverage.csv       evolution lines that continue past this dataset's edge
  holds.csv                 values held instead of guessed, with the reason
  semantic/*.csv            dictionary, relationships, measures, hierarchies as rows

Deterministic: same raw/ in, same bytes out. Every check has a known-bad input in test_build.py.
Unofficial and unaffiliated; see README.md. Image URLs and the source's colour columns are dropped here,
so no official artwork link or palette reaches any page built from these tables.

  python3 build.py            build and check
  python3 build.py --check    check only (fails if tables/ is stale)
"""
import csv, gzip, hashlib, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw')
STATS = ['hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed']
TYPES18 = ['normal', 'fighting', 'flying', 'poison', 'ground', 'rock', 'bug', 'ghost', 'steel',
           'fire', 'water', 'grass', 'electric', 'psychic', 'ice', 'dragon', 'dark', 'fairy']
DROPPED = ['url_icon', 'url_image', 'color_1', 'color_2', 'color_f']
FILES = ['pokemon_df.csv.gz', 'pokeapi_pokemon_species.csv.gz', 'pokeapi_type_efficacy.csv.gz', 'pokeapi_types.csv.gz']


class CheckFailed(Exception):
    pass


def read_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def load(raw_dir=RAW):
    sums = {}
    with open(os.path.join(raw_dir, 'SHA256SUMS')) as f:
        for line in f:
            if line.strip():
                digest, name = line.split()
                sums[name] = digest
    with open(os.path.join(raw_dir, 'MANIFEST.csv'), encoding='utf-8', newline='') as f:
        manifest = [m['file'] for m in csv.DictReader(f)]
    return {
        'sums': sums, 'manifest': manifest,
        'actual': {n: sha256(os.path.join(raw_dir, n)) for n in FILES},
        'pokemon': read_gz(os.path.join(raw_dir, FILES[0])),
        'species': read_gz(os.path.join(raw_dir, FILES[1])),
        'efficacy': read_gz(os.path.join(raw_dir, FILES[2])),
        'types': read_gz(os.path.join(raw_dir, FILES[3])),
    }


def na(v):
    return v is None or v.strip() in ('', 'NA')


def form_kind(name, is_default):
    if is_default:
        return 'default'
    parts = name.split('-')
    if name.startswith('pikachu-'):        # caps and costumes first: pikachu-alola-cap is a cap, not a regional form
        return 'costume'
    if 'mega' in parts:
        return 'mega'
    if 'primal' in parts:
        return 'primal'
    if 'totem' in parts:
        return 'totem'
    if 'alola' in parts:
        return 'regional'
    return 'alternate'


# ---------------------------------------------------------------- checks (raw)
def check_raw(raw):
    """R1 hashes (and MANIFEST lists every file), R2 columns, R3 types, R4 stats in range, R5 ids unique, R6 species known,
    R7 efficacy complete with no repeats, R8 height and weight are positive numbers."""
    listed = set(raw.get('manifest', FILES))
    for n in FILES:
        if n not in listed:
            raise CheckFailed(f'R1 {n}: not listed in MANIFEST.csv')
        if raw['sums'].get(n) != raw['actual'].get(n):
            raise CheckFailed(f'R1 {n}: sha256 {raw["actual"].get(n)} does not match SHA256SUMS')
    need = ['id', 'pokemon', 'species_id', 'height', 'weight', 'base_experience', 'type_1', 'type_2',
            *STATS, 'egg_group_1', 'egg_group_2', 'generation_id']
    if not raw['pokemon']:
        raise CheckFailed('R2 pokemon_df is empty')
    missing = [c for c in need if c not in raw['pokemon'][0]]
    if missing:
        raise CheckFailed(f'R2 pokemon_df lacks columns {missing}')
    seen = set()
    species_ids = {r['id'] for r in raw['species']}
    for i, r in enumerate(raw['pokemon'], start=2):
        if r['type_1'] not in TYPES18:
            raise CheckFailed(f'R3 row {i} {r["pokemon"]}: type_1 {r["type_1"]!r} is not one of the 18 types')
        if not na(r['type_2']) and (r['type_2'] not in TYPES18 or r['type_2'] == r['type_1']):
            raise CheckFailed(f'R3 row {i} {r["pokemon"]}: type_2 {r["type_2"]!r} is not a second type')
        for s in STATS:
            v = r[s]
            if not re.fullmatch(r'[0-9]{1,3}', v) or not 1 <= int(v) <= 255:
                raise CheckFailed(f'R4 row {i} {r["pokemon"]}: {s}={v!r} is not a whole number 1-255')
        if r['id'] in seen:
            raise CheckFailed(f'R5 row {i}: id {r["id"]} repeats')
        seen.add(r['id'])
        if r['species_id'] not in species_ids:
            raise CheckFailed(f'R6 row {i} {r["pokemon"]}: species_id {r["species_id"]} not in PokeAPI species')
        for c in ('height', 'weight'):
            if not re.fullmatch(r'[0-9]+(\.[0-9]+)?', r[c]) or float(r[c]) <= 0:
                raise CheckFailed(f'R8 row {i} {r["pokemon"]}: {c}={r[c]!r} is not a positive number')
    tid = {t['id']: t['identifier'] for t in raw['types']}
    pairs = {}
    for e in raw['efficacy']:
        a, d = tid.get(e['damage_type_id']), tid.get(e['target_type_id'])
        if a in TYPES18 and d in TYPES18:
            if e['damage_factor'] not in ('0', '50', '100', '200'):
                raise CheckFailed(f'R7 {a}->{d}: factor {e["damage_factor"]!r} not 0/50/100/200')
            if (a, d) in pairs:
                raise CheckFailed(f'R7 {a}->{d}: listed twice')
            pairs[(a, d)] = int(e['damage_factor'])
    if len(pairs) != 324:
        raise CheckFailed(f'R7 type chart has {len(pairs)} of 324 attacker/defender pairs')
    return pairs


# ---------------------------------------------------------------- transform
def transform(raw):
    pairs = check_raw(raw)
    sp = {r['id']: r for r in raw['species']}
    rows, holds = [], []
    used_species = set()
    for i, r in enumerate(raw['pokemon'], start=2):
        is_default = r['id'] == r['species_id']
        kind = form_kind(r['pokemon'], is_default)
        s = sp[r['species_id']]
        gen = '' if na(r['generation_id']) else r['generation_id']
        if gen == '':
            # A form's generation is not its species' generation (a Mega of a Gen 1 species arrived in Gen 6).
            holds.append({'table': 'pokemon', 'key': r['id'], 'column': 'generation', 'given': r['generation_id'],
                          'reason': f'form "{r["pokemon"]}" has no generation in the source; its species is Gen '
                                    f'{s["generation_id"]}, but forms often arrived later (a Mega of a Gen 1 species '
                                    f'arrived in Gen 6), so the species generation is not copied down',
                          'source': f'raw/pokemon_df.csv row {i}'})
        used_species.add(r['species_id'])
        stats = [int(r[k]) for k in STATS]
        rows.append({
            'id': int(r['id']), 'name': r['pokemon'], 'species_id': int(r['species_id']),
            'form_kind': kind, 'type_1': r['type_1'], 'type_2': '' if na(r['type_2']) else r['type_2'],
            **dict(zip(STATS, stats)), 'total': sum(stats),
            'height_m': r['height'], 'weight_kg': r['weight'],
            'base_experience': '' if na(r['base_experience']) else r['base_experience'],
            'egg_group_1': '' if na(r['egg_group_1']) else r['egg_group_1'],
            'egg_group_2': '' if na(r['egg_group_2']) else r['egg_group_2'],
            'generation': gen, 'species_generation': int(s['generation_id']), 'source_row': i,
        })
    rows.sort(key=lambda x: x['id'])

    # species in the dataset, with evolution links kept only inside it
    species, coverage = [], []
    for sid in sorted(used_species, key=int):
        s = sp[sid]
        frm = s['evolves_from_species_id']
        if frm and frm not in used_species:
            raise CheckFailed(f'S1 species {s["identifier"]} evolves from {frm}, which has no row in pokemon_df')
        species.append({'species_id': int(sid), 'name': s['identifier'], 'generation': int(s['generation_id']),
                        'evolves_from': int(frm) if frm else '', 'chain_id': int(s['evolution_chain_id']),
                        'is_baby': int(s['is_baby']), 'is_legendary': int(s['is_legendary']),
                        'is_mythical': int(s['is_mythical'])})
    # stage = steps from the chain's root
    by_id = {x['species_id']: x for x in species}
    for x in species:
        n, cur = 0, x
        while cur['evolves_from'] != '':
            cur = by_id[cur['evolves_from']]
            n += 1
            if n > 5:
                raise CheckFailed(f'S2 species {x["name"]}: evolution loop')
        x['stage'] = n + 1
    # lines that continue past the dataset (later-generation evolutions)
    for s in raw['species']:
        frm = s['evolves_from_species_id']
        if frm in used_species and s['id'] not in used_species:
            coverage.append({'chain_id': int(s['evolution_chain_id']), 'from_species_id': int(frm),
                             'from_name': sp[frm]['identifier'], 'next_species_id': int(s['id']),
                             'next_name': s['identifier'], 'next_generation': int(s['generation_id']),
                             'note': 'not in pokemon_df (dataset stops at Gen 7); shown as a line that continues'})
    coverage.sort(key=lambda c: (c['chain_id'], c['next_species_id']))

    eff = [{'attacker': a, 'defender': d, 'factor': pairs[(a, d)] / 100} for a in TYPES18 for d in TYPES18]
    tables = {'pokemon': rows, 'species': species, 'type_efficacy': eff, 'coverage': coverage}
    check_tables(tables)
    return tables, holds


def check_tables(t):
    """T1 total = sum of six stats, T2 species link resolves, T3 stage 1..3, T4 defaults one per species,
    T5 no link or image path in any table."""
    link = re.compile(r'https?:|//|www\.|\.(png|jpe?g|gif|webp|svg|bmp)\b', re.I)
    for name, rows in t.items():
        for r in rows:
            for v in r.values():
                if isinstance(v, str) and link.search(v):
                    raise CheckFailed(f'T5 {name}: a link or image path reached tables/ ({v[:40]!r})')
    sids = {s['species_id'] for s in t['species']}
    defaults = {}
    for r in t['pokemon']:
        if r['total'] != sum(r[k] for k in STATS):
            raise CheckFailed(f'T1 {r["name"]}: total {r["total"]} is not the sum of its six stats')
        if r['species_id'] not in sids:
            raise CheckFailed(f'T2 {r["name"]}: species {r["species_id"]} missing from species table')
        if r['form_kind'] == 'default':
            defaults[r['species_id']] = defaults.get(r['species_id'], 0) + 1
    for s in t['species']:
        if not 1 <= s['stage'] <= 3:
            raise CheckFailed(f'T3 {s["name"]}: stage {s["stage"]} outside 1-3')
        if defaults.get(s['species_id']) != 1:
            raise CheckFailed(f'T4 species {s["name"]}: {defaults.get(s["species_id"], 0)} default forms, want 1')


# ---------------------------------------------------------------- semantic rows
DICTIONARY = [
    ('pokemon', 'id', 'int', '', 'source id of the form; equals species_id for the default form', 'given', 'pokemon_df.id'),
    ('pokemon', 'name', 'text', '', 'lower-case form name as in the source', 'given', 'pokemon_df.pokemon'),
    ('pokemon', 'species_id', 'int', '', 'species the form belongs to', 'given', 'pokemon_df.species_id'),
    ('pokemon', 'form_kind', 'text', '', 'default / mega / primal / regional / totem / costume / alternate, from the name', 'derived', 'rule F1 in build.py form_kind()'),
    ('pokemon', 'type_1', 'text', '', 'primary battle type', 'given', 'pokemon_df.type_1'),
    ('pokemon', 'type_2', 'text', '', 'secondary battle type; blank when single-typed (source NA)', 'given', 'pokemon_df.type_2'),
    *[('pokemon', s, 'int', 'points', f'base {s.replace("_", " ")} stat (1-255)', 'given', f'pokemon_df.{s}') for s in STATS],
    ('pokemon', 'total', 'int', 'points', 'sum of the six base stats', 'derived', 'measure M1'),
    ('pokemon', 'height_m', 'decimal', 'm', 'height', 'given', 'pokemon_df.height'),
    ('pokemon', 'weight_kg', 'decimal', 'kg', 'weight', 'given', 'pokemon_df.weight'),
    ('pokemon', 'base_experience', 'int', 'points', 'experience given when defeated', 'given', 'pokemon_df.base_experience'),
    ('pokemon', 'egg_group_1', 'text', '', 'primary egg group', 'given', 'pokemon_df.egg_group_1'),
    ('pokemon', 'egg_group_2', 'text', '', 'secondary egg group; blank when none', 'given', 'pokemon_df.egg_group_2'),
    ('pokemon', 'generation', 'int', '', 'generation the form arrived in; blank = held (see holds.csv)', 'given/held', 'pokemon_df.generation_id'),
    ('pokemon', 'species_generation', 'int', '', 'generation the species arrived in (not the form)', 'given', 'pokeapi species.generation_id'),
    ('pokemon', 'source_row', 'int', '', 'line in raw/pokemon_df.csv (header = 1)', 'derived', 'build.py'),
    ('species', 'evolves_from', 'int', '', 'species this one evolves from; blank for a line root', 'given', 'pokeapi species.evolves_from_species_id'),
    ('species', 'chain_id', 'int', '', 'evolution line id', 'given', 'pokeapi species.evolution_chain_id'),
    ('species', 'stage', 'int', '', '1 = root of its line, 2 = first evolution, 3 = second', 'derived', 'rule S2 in build.py'),
    ('species', 'is_legendary', 'flag', '', 'legendary species', 'given', 'pokeapi species.is_legendary'),
    ('species', 'is_mythical', 'flag', '', 'mythical species', 'given', 'pokeapi species.is_mythical'),
    ('species', 'is_baby', 'flag', '', 'baby species', 'given', 'pokeapi species.is_baby'),
    ('type_efficacy', 'factor', 'decimal', 'x', 'damage multiplier when attacker type hits defender type (0, 0.5, 1, 2)', 'given', 'pokeapi type_efficacy.damage_factor / 100'),
]
RELATIONSHIPS = [
    ('pokemon', 'species_id', 'species', 'species_id', 'many-to-one', 'every form belongs to one species'),
    ('species', 'evolves_from', 'species', 'species_id', 'many-to-one (self)', 'evolution link; a graph, not a tree level'),
    ('pokemon', 'type_1', 'type_efficacy', 'defender', 'many-to-many', 'defence: product over type_1 and type_2'),
    ('pokemon', 'type_2', 'type_efficacy', 'defender', 'many-to-many', 'defence: product over type_1 and type_2'),
    ('pokemon', 'type_1', 'type_efficacy', 'attacker', 'many-to-many', 'offence: best of type_1 and type_2'),
    ('coverage', 'from_species_id', 'species', 'species_id', 'many-to-one', 'lines that continue past the dataset'),
]
MEASURES = [
    ('M1', 'total', 'hp + attack + defense + special_attack + special_defense + speed', 'base stat total'),
    ('M2', 'percentile(stat, peers)', 'share of peers with a lower value + half the ties', 'where one value sits among a comparison group'),
    ('M3', 'defence(t1, t2, attacker)', 'factor(attacker, t1) x factor(attacker, t2 or 1)', 'damage multiplier a Pokémon takes from one attacking type'),
    ('M4', 'shape_twin(a, b)', 'Pearson correlation of the six stats, each divided by the default-form mean for that stat', 'how alike two stat shapes are, regardless of total'),
    ('M5', 'stage_gain(a -> b)', 'total(b) - total(a), and the stat with the biggest rise', 'what an evolution step adds'),
]
HIERARCHIES = [
    ('H1', 'evolution', 'chain_id > stage > species_id > id (form)'),
    ('H2', 'generation', 'species_generation > species_id > id (form)'),
    ('H3', 'type', 'type_1 > type_2 > id'),
]


def write_csv(path, rows, cols=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols = cols or (list(rows[0].keys()) if rows else [])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(cols)
    for r in rows:
        w.writerow([r[c] for c in cols] if isinstance(r, dict) else list(r))
    return path, buf.getvalue()


def outputs(tables, holds):
    out = []
    for name, rows in tables.items():
        out.append(write_csv(os.path.join(HERE, 'tables', name + '.csv'), rows))
    out.append(write_csv(os.path.join(HERE, 'holds.csv'), holds, ['table', 'key', 'column', 'given', 'reason', 'source']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'dictionary.csv'), DICTIONARY, ['table', 'column', 'type', 'unit', 'meaning', 'origin', 'source']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'relationships.csv'), RELATIONSHIPS, ['from_table', 'from_column', 'to_table', 'to_column', 'kind', 'meaning']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'measures.csv'), MEASURES, ['id', 'name', 'expression', 'meaning']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'hierarchies.csv'), HIERARCHIES, ['id', 'name', 'levels']))
    return out


def main(argv):
    tables, holds = transform(load())
    stale = []
    for path, text in outputs(tables, holds):
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
        if old != text:
            stale.append(os.path.relpath(path, HERE))
            if '--check' not in argv:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(text)
    p = tables['pokemon']
    print(f'pokemon {len(p)} forms ({sum(r["form_kind"] == "default" for r in p)} default), '
          f'species {len(tables["species"])}, type pairs {len(tables["type_efficacy"])}, '
          f'holds {len(holds)}, lines continuing past the dataset {len(tables["coverage"])}')
    if '--check' in argv and stale:
        print('stale:', ', '.join(stale))
        return 1
    print('checks R1-R8, S1-S2, T1-T5 pass' + ('' if '--check' in argv else f'; wrote {len(stale)} changed file(s)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
