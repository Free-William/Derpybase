#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Lay every family's take side by side (P39), each idea as a switch, with a favourite box per option.

Reads rows only: rows/picks.csv, rows/families.csv, rows/seals.csv, entries/<family>/options.csv and ideas.csv, and the
piece folders each family shipped. Writes gallery.html next to this file. Favourites are kept in the browser and export
as rows/favourites.csv (decision-fork rows with credit) for the synthesis.   python3 gallery.py
"""
import csv, html, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PIECES = [('V01', 'v01', 'Patient journeys'), ('V03', 'v03', 'Health and wealth of nations'),
          ('V06', 'v06', 'Cedar Valley population health'), ('PB', 'pb', 'Personal best'), ('WILD', 'wild', 'Wildcard'),
          ('MEAT', 'meat', 'Wild theme: Meat'), ('PASTA', 'pasta', 'Wild theme: Pasta'), ('ORIGAMI', 'origami', 'Wild theme: Origami / papercraft')]


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def key_of(name):
    """Families name their pieces their own way: V01, v01-patient-journeys, best, Best, personal-best, pb."""
    n = name.lower()
    if n.startswith(('best', 'personal', 'pb')):
        return 'pb'
    if n.startswith(('paper', 'fold', 'origami')):
        return 'origami'
    return n.split('-')[0]


def solo(opt):
    """The hash that turns on only this option, from the family's own how_to_toggle words."""
    how = opt.get('how_to_toggle', '')
    if '#opt=' + opt['option_id'] + ':1' in how:
        return '#opt=' + opt['option_id'] + ':1'
    if '#opt=' in how:
        return '#opt=' + opt['option_id']
    return ''


def collect():
    fams = rows(os.path.join(HERE, 'rows', 'families.csv'))
    seals = {r['family']: r for r in rows(os.path.join(HERE, 'rows', 'seals.csv'))}
    out = []
    for fam in fams:
        name = fam['family']
        base = os.path.join(HERE, 'entries', name)
        ideas = {r['idea_id']: r for r in rows(os.path.join(base, 'ideas.csv'))}
        opts = rows(os.path.join(base, 'options.csv'))
        folders = sorted(d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, 'index.html'))) if os.path.isdir(base) else []
        pieces = {}
        for _, key, _ in PIECES:
            folder = next((d for d in folders if key_of(d) == key), None)
            po = []
            for o in opts:
                if key_of(o['piece']) == key:
                    i = ideas.get(o['idea_id'], {})
                    po.append({'id': o['option_id'], 'solo': solo(o), 'label': o['label'], 'what': o['what_it_changes'], 'default': o['default'],
                               'credit': i.get('credit', ''), 'source': i.get('source_url', ''), 'source_title': i.get('source_title', '')})
            # wild themes were only asked of round 2 (Will 07:16Z), so round 1 columns don't owe them
            if key in ('meat', 'pasta', 'origami') and '/r2' not in name and name != 'synthesis':
                continue
            if name == 'synthesis' and not folder:   # syntheses appear as they are built
                continue
            pieces[key] = {'folder': folder and 'entries/%s/%s/index.html' % (name, folder), 'options': po}
        out.append({'family': name, 'who': fam['who_builds'], 'sealed': name in seals, 'pieces': pieces, 'badge': 'from Will\'s picks' if name == 'synthesis' else ''})
    return out


def build():
    data = collect()
    tpl = open(os.path.join(HERE, 'gallery.src.html'), encoding='utf-8').read()
    page = tpl.replace('/*DATA*/null', json.dumps({'families': data, 'pieces': [{'id': a, 'key': b, 'name': c} for a, b, c in PIECES]},
                                                    separators=(',', ':')).replace('</', '<\\/'))
    open(os.path.join(HERE, 'gallery.html'), 'w', encoding='utf-8').write(page)
    shipped = sum(1 for f in data for p in f['pieces'].values() if p['folder'])
    print('gallery.html: %d families, %d pieces shipped' % (len(data), shipped))


if __name__ == '__main__':
    build()
