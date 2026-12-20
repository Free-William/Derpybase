# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Groovy's song as a dataset for the Studio suite: every note the arrangement plays, one line a note, read from the
studio's objects the way the engine schedules them (core.js notesAt: a clip on a track plays its pattern's notes for
that track's channel, looping the pattern). Chance and humanize are left as columns, not rolled, so the rows are the
song as written. Writes the suite's intake files: rows/datasets-groovy.csv, rows/fields-groovy.csv and
data/groovy-song.csv, which the suite's build takes in through its recipes.

    python3 modules/groovy/loft/to_suite.py
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

SUITE = os.path.join(B.UX, 'suite')
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("midi()", "code/fork/modules/groovy/loft/to_suite")
def midi(p):
    if not p or p[0] not in SEMI:
        return ''
    acc = 1 if len(p) > 2 and p[1] == '#' else -1 if len(p) > 2 and p[1] == 'b' else 0
    return 12 * (int(p[1 + (acc != 0):]) + 1) + SEMI[p[0]] + acc


def main():
    T, _ = B.load()
    by = lambda t, k: {r[k]: r for r in T[t]}
    tracks, pats, chans, strips = by('tracks', 'track'), by('patterns', 'pattern'), by('channels', 'channel'), by('strips', 'strip')
    bars = int(float(next(p['value'] for p in T['params'] if p['owner'] == 'song' and p['param'] == 'bars')))
    out = []
    for bar in range(1, bars + 1):
        for cl in T['clips']:
            if cl['mute'] == '1' or not (int(cl['bar']) <= bar < int(cl['bar']) + int(cl['bars'])):
                continue
            tr, pat = tracks.get(cl['track']), pats.get(cl['pattern'])
            c = chans.get(tr['track']) if tr else None
            if not pat or not c:
                continue
            for s16 in range(16):
                abs_ = (bar - 1) * 16 + s16
                step = (abs_ - (int(cl['bar']) - 1) * 16) % int(pat['steps'])
                for n in T['notes']:
                    if n['pattern'] != cl['pattern'] or n['channel'] != c['channel'] or int(n['step']) != step:
                        continue
                    m = midi(n['pitch'])
                    out.append({'bar': bar, 'beat': s16 // 4 + 1, 'step16': s16 + 1, 'section': pat['name'], 'track': c['name'], 'kind': c['kind'],
                                'group': strips.get(tr['group'], {}).get('name', tr['group']), 'pitch': n['pitch'] or c['name'],
                                'octave': (m // 12 - 1) if m != '' else '', 'midi': m, 'hits': max(1, round(float(n['ratchet'] or 1))),
                                'velocity': n['velocity'], 'gate': n['gate'], 'chance': n['chance'], 'clip': cl['clip']})
    cols = list(out[0].keys())
    with open(os.path.join(SUITE, 'data', 'groovy-song.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols, lineterminator='\n'); w.writeheader(); w.writerows(out)
    ds = [{'id': 'groovy-song', 'title': 'Groovy: the first song, note by note', 'blurb': 'Every note the Groovy studio\'s arrangement plays, read from its objects: %d notes over %d bars' % (len(out), bars),
           'grain': 'one line per note played (bar, step, track, pitch)', 'licence': 'Apache-2.0', 'credit': 'Team DERPY. The Groovy studio\'s own song (modules/groovy/loft/rows/objects.csv)',
           'source_url': '', 'best_for': 'change-over-time|part-to-whole|distribution|ranking|small-multiples', 'file': 'data/groovy-song.csv', 'kind': 'synthetic', 'holds': '0'}]
    F = [('bar', 'time', 'Bar', '', 'The bar the note plays in, from 1', 'clips.bar', 'sum'), ('beat', 'dim', 'Beat', '', 'The beat in its bar, 1 to 4', '(built)', ''),
         ('step16', 'dim', 'Step', '', 'The sixteenth in its bar, 1 to 16', 'notes.step', ''), ('section', 'dim', 'Section', '', 'The pattern the clip plays: intro, groove, lift, break, drop', 'patterns.name', ''),
         ('track', 'dim', 'Track', '', 'The channel the track plays', 'channels.name', ''), ('kind', 'dim', 'Kind of part', '', 'Drum, bass, chords or lead', 'channels.kind', ''),
         ('group', 'dim', 'Mixer group', '', 'The mixer strip the track is grouped through', 'tracks.group', ''), ('pitch', 'label', 'Pitch', '', 'The note name, or the drum', 'notes.pitch', ''),
         ('octave', 'dim', 'Octave', '', 'The octave of a pitched note', '(built)', ''), ('midi', 'measure', 'Pitch number', 'MIDI', 'The pitch as a MIDI number (60 is middle C)', '(built)', 'mean'),
         ('hits', 'measure', 'Hits', '', 'How many times the note sounds (a ratchet hits several times)', 'notes.ratchet', 'sum'),
         ('velocity', 'measure', 'Velocity', '', 'How hard the note is hit, 0 to 1', 'notes.velocity', 'mean'), ('gate', 'measure', 'Hold', 'steps', 'How long the note holds, in steps', 'notes.gate', 'mean'),
         ('chance', 'measure', 'Chance', '', 'The chance the note plays, 0 to 1', 'notes.chance', 'mean'), ('clip', 'dim', 'Clip', '', 'The clip that plays it', 'clips.clip', '')]
    fl = [{'dataset': 'groovy-song', 'field': f, 'kind': k, 'label': l, 'unit': u, 'about': a, 'source_field': s, 'synthetic': '0', 'agg': g} for f, k, l, u, a, s, g in F]
    order = ['bar', 'section', 'track', 'kind', 'group', 'beat', 'step16', 'pitch', 'octave', 'clip', 'hits', 'velocity', 'gate', 'chance', 'midi']   # the first view counts hits by section over the bars
    fl.sort(key=lambda f: order.index(f['field']))
    for name, rows in (('datasets-groovy.csv', ds), ('fields-groovy.csv', fl)):
        with open(os.path.join(SUITE, 'rows', name), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(rows[0].keys()), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print('groovy-song: %d notes, %d bars' % (len(out), bars))


if __name__ == '__main__':
    main()
