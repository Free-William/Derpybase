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


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("na()", "code/fork/data/examples/pokemon/build")
def na(v):
    return v is None or v.strip() in ('', 'NA')


@_dfork.said("form_kind()", "code/fork/data/examples/pokemon/build")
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
            holds.append({'table': 'pokemon', 'key': r['id'], 'field': 'generation', 'value': r['generation_id'], 'code': 'HOLD-NO-GENERATION',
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
# The shared shape every real set under data/examples/ uses (exlib.DICT_COLS etc.), so data/examples/check.py and any
# Studio or hybrids reader can treat this set like the others. Columns: table, field, meaning, type, unit, allowed,
# role, blank_meaning, source_field.
TYPE_NAMES = 'normal|fighting|flying|poison|ground|rock|bug|ghost|steel|fire|water|grass|electric|psychic|ice|dragon|dark|fairy'
FORMS = 'default|mega|primal|regional|totem|costume|alternate'
DICTIONARY = [
    ('pokemon', 'id', 'source id of the form; equals species_id for the default form', 'integer', '', '', 'key', '', 'pokemon_df.id'),
    ('pokemon', 'name', 'lower-case form name as in the source', 'text', '', '', 'attribute', '', 'pokemon_df.pokemon'),
    ('pokemon', 'species_id', 'species the form belongs to', 'integer', '', '', 'dimension', '', 'pokemon_df.species_id'),
    ('pokemon', 'form_kind', 'kind of form, read from the name (rule F1 in build.py form_kind())', 'code', '', FORMS, 'dimension', '', '(derived) name'),
    ('pokemon', 'type_1', 'primary battle type', 'code', '', TYPE_NAMES, 'dimension', '', 'pokemon_df.type_1'),
    ('pokemon', 'type_2', 'secondary battle type', 'code', '', TYPE_NAMES, 'dimension', 'single-typed (source NA)', 'pokemon_df.type_2'),
    *[('pokemon', s, f'base {s.replace("_", " ")} stat (1-255)', 'integer', 'points', '', 'measure', '', f'pokemon_df.{s}') for s in STATS],
    ('pokemon', 'total', 'sum of the six base stats', 'integer', 'points', '', 'measure', '', '(derived) hp + attack + defense + special_attack + special_defense + speed'),
    ('pokemon', 'height_m', 'height', 'decimal', 'm', '', 'measure', '', 'pokemon_df.height'),
    ('pokemon', 'weight_kg', 'weight', 'decimal', 'kg', '', 'measure', '', 'pokemon_df.weight'),
    ('pokemon', 'base_experience', 'experience given when defeated', 'integer', 'points', '', 'measure', '', 'pokemon_df.base_experience'),
    ('pokemon', 'egg_group_1', 'primary egg group', 'text', '', '', 'dimension', '', 'pokemon_df.egg_group_1'),
    ('pokemon', 'egg_group_2', 'secondary egg group', 'text', '', '', 'dimension', 'no second egg group', 'pokemon_df.egg_group_2'),
    ('pokemon', 'generation', 'generation the form arrived in', 'integer', '', '', 'dimension', 'held: the source has no generation for this form (see holds.csv)', 'pokemon_df.generation_id'),
    ('pokemon', 'species_generation', 'generation the species arrived in (not the form)', 'integer', '', '', 'dimension', '', 'pokeapi species.generation_id'),
    ('pokemon', 'source_row', 'line in raw/pokemon_df.csv (header = 1)', 'integer', '', '', 'attribute', '', '(row order)'),
    ('species', 'species_id', 'one species', 'integer', '', '', 'key', '', 'pokeapi species.id'),
    ('species', 'name', 'lower-case species name', 'text', '', '', 'attribute', '', 'pokeapi species.identifier'),
    ('species', 'generation', 'generation the species arrived in', 'integer', '', '', 'dimension', '', 'pokeapi species.generation_id'),
    ('species', 'evolves_from', 'species this one evolves from', 'integer', '', '', 'dimension', 'a line root (evolves from nothing)', 'pokeapi species.evolves_from_species_id'),
    ('species', 'chain_id', 'evolution line id', 'integer', '', '', 'dimension', '', 'pokeapi species.evolution_chain_id'),
    ('species', 'is_baby', 'baby species', 'boolean', '', '', 'dimension', '', 'pokeapi species.is_baby'),
    ('species', 'is_legendary', 'legendary species', 'boolean', '', '', 'dimension', '', 'pokeapi species.is_legendary'),
    ('species', 'is_mythical', 'mythical species', 'boolean', '', '', 'dimension', '', 'pokeapi species.is_mythical'),
    ('species', 'stage', '1 = root of its line, 2 = first evolution, 3 = second (rule S2 in build.py)', 'integer', '', '1|2|3', 'dimension', '', '(derived) evolves_from'),
    ('type_efficacy', 'attacker', 'attacking type', 'code', '', TYPE_NAMES, 'dimension', '', 'pokeapi type_efficacy.damage_type_id'),
    ('type_efficacy', 'defender', 'defending type', 'code', '', TYPE_NAMES, 'dimension', '', 'pokeapi type_efficacy.target_type_id'),
    ('type_efficacy', 'factor', 'damage multiplier when attacker type hits defender type', 'decimal', 'x', '0.0|0.5|1.0|2.0', 'measure', '', 'pokeapi type_efficacy.damage_factor / 100'),
    ('coverage', 'chain_id', 'evolution line that continues past the dataset', 'integer', '', '', 'key', '', 'pokeapi species.evolution_chain_id'),
    ('coverage', 'from_species_id', 'last species of the line inside the dataset', 'integer', '', '', 'dimension', '', 'pokeapi species.id'),
    ('coverage', 'from_name', 'its name', 'text', '', '', 'attribute', '', 'pokeapi species.identifier'),
    ('coverage', 'next_species_id', 'the next species, outside the dataset', 'integer', '', '', 'attribute', '', 'pokeapi species.id'),
    ('coverage', 'next_name', 'its name', 'text', '', '', 'attribute', '', 'pokeapi species.identifier'),
    ('coverage', 'next_generation', 'generation the next species arrived in', 'integer', '', '', 'attribute', '', 'pokeapi species.generation_id'),
    ('coverage', 'note', 'why the line is shown as continuing', 'text', '', '', 'attribute', '', '(derived)'),
]
RELATIONSHIPS = [
    ('pokemon', 'species_id', 'species', 'species_id', 'many-to-one', 'every form belongs to one species'),
    ('species', 'evolves_from', 'species', 'species_id', 'many-to-one', 'evolution link (self); a graph, not a tree level'),
    ('pokemon', 'type_1', 'type_efficacy', 'defender', 'many-to-many', 'defence: product over type_1 and type_2'),
    ('pokemon', 'type_2', 'type_efficacy', 'defender', 'many-to-many', 'defence: product over type_1 and type_2'),
    ('pokemon', 'type_1', 'type_efficacy', 'attacker', 'many-to-many', 'offence: best of type_1 and type_2'),
    ('coverage', 'from_species_id', 'species', 'species_id', 'many-to-one', 'lines that continue past the dataset'),
]
MEASURES = [
    ('forms', 'Forms', 'pokemon', 'count(id)', 'forms', 'every form, default or not'),
    ('avg_total', 'Average base stat total', 'pokemon', 'avg(total)', 'points', 'mean of the six-stat sum'),
    ('avg_speed', 'Average speed', 'pokemon', 'avg(speed)', 'points', 'mean base speed'),
    ('species_count', 'Species', 'species', 'count(species_id)', 'species', 'every species in the dataset'),
    ('legendary_share', 'Legendary share', 'species', 'sum(is_legendary) / count(species_id)', 'share', 'of species, how many are legendary'),
]
# Calculations that are not one aggregation over a table (comparisons between rows): kept as rows, outside the
# shared measure shape, so nothing pretends they are simple sums.
FUNCTIONS = [
    ('M1', 'total', 'hp + attack + defense + special_attack + special_defense + speed', 'base stat total (a row-level column)'),
    ('M2', 'percentile(stat, peers)', 'share of peers with a lower value + half the ties', 'where one value sits among a comparison group'),
    ('M3', 'defence(t1, t2, attacker)', 'factor(attacker, t1) x factor(attacker, t2 or 1)', 'damage multiplier a Pokémon takes from one attacking type'),
    ('M4', 'shape_twin(a, b)', 'Pearson correlation of the six stats, each divided by the default-form mean for that stat', 'how alike two stat shapes are, regardless of total'),
    ('M5', 'stage_gain(a -> b)', 'total(b) - total(a), and the stat with the biggest rise', 'what an evolution step adds'),
]
HIERARCHIES = [
    ('evolution', 1, 'species', 'chain_id'), ('evolution', 2, 'species', 'stage'), ('evolution', 3, 'species', 'species_id'), ('evolution', 4, 'pokemon', 'id'),
    ('generation', 1, 'pokemon', 'species_generation'), ('generation', 2, 'pokemon', 'species_id'), ('generation', 3, 'pokemon', 'id'),
    ('type', 1, 'pokemon', 'type_1'), ('type', 2, 'pokemon', 'type_2'), ('type', 3, 'pokemon', 'id'),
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
    out.append(write_csv(os.path.join(HERE, 'holds.csv'), holds, ['table', 'key', 'field', 'value', 'code', 'reason', 'source']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'dictionary.csv'), DICTIONARY,
                         ['table', 'field', 'meaning', 'type', 'unit', 'allowed', 'role', 'blank_meaning', 'source_field']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'relationships.csv'), RELATIONSHIPS,
                         ['from_table', 'from_field', 'to_table', 'to_field', 'cardinality', 'meaning']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'measures.csv'), MEASURES, ['name', 'label', 'table', 'expr', 'unit', 'meaning']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'functions.csv'), FUNCTIONS, ['id', 'name', 'expression', 'meaning']))
    out.append(write_csv(os.path.join(HERE, 'semantic', 'hierarchies.csv'), HIERARCHIES, ['hierarchy', 'level', 'table', 'field']))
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
