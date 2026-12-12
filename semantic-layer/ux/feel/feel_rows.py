# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The feel layer's rows, as every page that carries it needs them: the tables by name, and each look's variables as
one CSS block. Studio (../embed.py), Groovy and its studio (modules/groovy) all read them here."""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_TABLES = ('themes', 'looks', 'sound_packs', 'motion_sets', 'tricks', 'cues', 'surfaces')


def tables(names=PAGE_TABLES):
    out = {}
    for n in names:
        with open(os.path.join(HERE, n + '.csv'), newline='', encoding='utf-8') as f:
            out[n] = list(csv.DictReader(f))
    return out


def look_css(looks_rows):
    """One [data-feel-look] block per look, its variables in row order."""
    looks = {}
    for r in looks_rows:
        looks.setdefault(r['look'], []).append('--%s:%s' % (r['var'], r['value']))
    return '\n'.join('[data-feel-look="%s"]{%s}' % (k, ';'.join(v)) for k, v in looks.items())
