"""Build the suite's starter datasets as rows: data/<id>.csv beside rows/datasets.csv and rows/fields.csv.

Real sets come from files already in the repository or from a cached download (Gapminder, pass --gapminder DIR).
Synthetic sets are seeded, so the same command always writes the same rows. The data thread's exporter
(data/examples -> suite/rows + suite/data) replaces any of these by writing the same three shapes.

    python make_data.py [--gapminder DIR]
"""
import csv
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
UX = os.path.dirname(HERE)


def write(name, header, rows):
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, name + '.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def energy():
    d = json.load(open(os.path.join(UX, 'flow', 'energy', 'sectors_rows.json'), encoding='utf-8'))
    lab = {n['id']: n['label'] for n in d['nodes']}
    rows = [(r['year'], lab[r['from']], lab[r['to']], round(r['quads'], 4)) for r in d['rows']]
    return write('energy', ['year', 'from', 'to', 'quads'], rows)


def world(src):
    """Gapminder Fast Track (CC BY 4.0): life expectancy, GDP per person, population, every 5 years 1960-2020."""
    if not src:
        return None
    region = {}
    with open(os.path.join(src, 'countries.csv'), newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            region[r['country']] = (r['name'], (r['world_4region'] or '').title())
    vals = {}
    for key in ('lex', 'gdp_pcap', 'pop'):
        with open(os.path.join(src, 'ddf--datapoints--%s--by--country--time.csv' % key), newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                t = int(r['time'])
                if 1960 <= t <= 2020 and t % 5 == 0:
                    vals.setdefault((r['country'], t), {})[key] = float(r[key])
    rows = []
    for (c, t), v in sorted(vals.items()):
        if c in region and region[c][1] and len(v) == 3:
            rows.append((region[c][0], region[c][1], t, round(v['lex'], 1), round(v['gdp_pcap']), int(v['pop'])))
    return write('world', ['country', 'region', 'year', 'life_expectancy', 'gdp_per_person', 'population'], rows)


def school():
    """Synthetic district shaped like Grand Bend (3 schools, six-week periods). Seeded; every value invented."""
    rnd = random.Random(20261216)
    schools = [('Grand Bend High', range(9, 13), 255), ('Grand Bend Middle', range(6, 9), 330), ('Grand Bend Elementary', range(1, 6), 375)]
    subjects = {'English': 0, 'Math': -2.5, 'Science': -1, 'Social Studies': 1, 'Fine Arts': 4}
    rows = []
    for s, grades, n in schools:
        per = n // len(grades)
        for g in grades:
            lift = rnd.uniform(-3, 3)
            for p in range(1, 7):
                dip = -2.2 if p == 3 else (-1.2 if p == 4 else 0)  # the winter dip every district sees
                for sub, off in subjects.items():
                    grade = 82 + off + lift + dip + 0.6 * p + rnd.gauss(0, 1.3)
                    att = 95.5 - (1.6 if p in (3, 4) else 0) - 0.25 * (g - 6 if g > 6 else 0) + rnd.gauss(0, .6)
                    rows.append((s, g, p, sub, round(grade, 1), round(min(att, 99.5), 1), per + rnd.randint(-6, 6)))
    return write('school', ['school', 'grade_level', 'period', 'subject', 'avg_grade', 'attendance_pct', 'students'], rows)


# Approximate described species (Catalogue of Life / IUCN summary tables, rounded hard; labelled approximate).
TREE = [
    ('Animals', 'Arthropods', 'Insects', 1000000), ('Animals', 'Arthropods', 'Arachnids', 110000), ('Animals', 'Arthropods', 'Crustaceans', 67000),
    ('Animals', 'Arthropods', 'Myriapods', 16000), ('Animals', 'Molluscs', 'Snails and slugs', 65000), ('Animals', 'Molluscs', 'Bivalves', 9200),
    ('Animals', 'Molluscs', 'Cephalopods', 800), ('Animals', 'Chordates', 'Bony fishes', 35000), ('Animals', 'Chordates', 'Birds', 11000),
    ('Animals', 'Chordates', 'Reptiles', 12000), ('Animals', 'Chordates', 'Amphibians', 8700), ('Animals', 'Chordates', 'Mammals', 6600),
    ('Animals', 'Chordates', 'Sharks and rays', 1300), ('Animals', 'Worms', 'Roundworms', 25000), ('Animals', 'Worms', 'Flatworms', 29000),
    ('Animals', 'Worms', 'Segmented worms', 22000), ('Animals', 'Cnidarians', 'Corals and jellies', 11000), ('Animals', 'Sponges', 'Sponges', 9500),
    ('Plants', 'Flowering plants', 'Eudicots', 210000), ('Plants', 'Flowering plants', 'Monocots', 70000), ('Plants', 'Ferns', 'Ferns', 11000),
    ('Plants', 'Mosses', 'Mosses', 12700), ('Plants', 'Conifers', 'Conifers', 630), ('Fungi', 'Sac fungi', 'Sac fungi', 90000),
    ('Fungi', 'Club fungi', 'Mushrooms and kin', 50000), ('Fungi', 'Other fungi', 'Other fungi', 8000), ('Protists', 'Chromists', 'Diatoms and kin', 30000),
    ('Protists', 'Protozoa', 'Protozoa', 8000), ('Bacteria', 'Bacteria', 'Bacteria', 20000), ('Archaea', 'Archaea', 'Archaea', 900),
]


def tree():
    return write('tree', ['kingdom', 'group', 'clade', 'species'], TREE)


def music():
    """Synthetic listening log: 360 invented tracks; tempo, energy and plays loosely tied by genre. Seeded."""
    rnd = random.Random(7)
    genres = {'Baroque': (92, .35), 'Jazz': (120, .5), 'Hip hop': (94, .7), 'Electronic': (126, .85), 'Folk': (104, .4), 'Rock': (132, .8)}
    moods = ['Calm', 'Bright', 'Driving', 'Moody']
    rows = []
    for i in range(360):
        g = rnd.choice(list(genres))
        bpm, en = genres[g]
        e = min(.99, max(.05, rnd.gauss(en, .12)))
        rows.append(('Track %03d' % (i + 1), g, rnd.choice(moods) if e < .6 else rnd.choice(moods[1:3]), 2015 + i % 11,
                     round(rnd.gauss(bpm, 11)), round(e, 2), int(abs(rnd.lognormvariate(9 + 2 * e, .9)))))
    return write('music', ['track', 'genre', 'mood', 'year', 'tempo_bpm', 'energy', 'plays'], rows)


if __name__ == '__main__':
    gm = sys.argv[sys.argv.index('--gapminder') + 1] if '--gapminder' in sys.argv else None
    out = {'energy': energy(), 'school': school(), 'tree': tree(), 'music': music()}
    w = world(gm)
    if w is not None:
        out['world'] = w
    print(json.dumps(out))
