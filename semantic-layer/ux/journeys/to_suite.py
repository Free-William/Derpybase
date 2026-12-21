# SPDX-License-Identifier: Apache-2.0
"""The patient journeys as a dataset for the Studio suite: one line per step of a patient's path (a stay in one place:
a way in, triage, the waiting room, a ward...), for the week's 1414 SYNTHETIC patients over their 30 days. Time at
home (before first contact and between visits) is not a step of care and is left out; a nursing facility is kept. Names, layers and words are read from the journeys' objects
(rows/objects.csv: zones, bands, values, outcomes, fields); the patients come from journeys.json (make_journeys.py).
Writes the suite's intake files: rows/datasets-journeys.csv, rows/fields-journeys.csv and data/journeys-steps.csv,
which the suite's build takes in through its recipes (recipe:datasets-journeys, recipe:fields-journeys).

    python3 semantic-layer/ux/journeys/to_suite.py && (cd semantic-layer/ux/suite && python3 build.py)

No real patient: every row is invented, and the dataset says so (kind synthetic, every field synthetic).
"""
import csv, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_journeys as B  # noqa: E402

SUITE = os.path.join(HERE, '..', 'suite')


def lin_at(series, t):
    """Linear interpolation, as dotflow.js linAt does."""
    if t <= series[0][0]:
        return series[0][1]
    for (ta, va), (tb, vb) in zip(series, series[1:]):
        if tb >= t:
            return va + (vb - va) * (t - ta) / max(1e-9, tb - ta)
    return series[-1][1]


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("step_at()", "code/fork/semantic-layer/ux/journeys/to_suite")
def step_at(series, t):
    v = series[0][1]
    for ta, va in series:
        if ta <= t:
            v = va
    return v


def end_of(it):
    """The day-30 outcome, as triage.js endOf: one per patient, the most serious first; home is where the patient lives."""
    a, P = it['a'], it['path']
    if a['returns'] > 0:
        return 'back'
    origin, last, after = P[0][0], P[-1][0], [z for z, _ in P[1:]]
    if last != origin or 'xfer' in after or (origin != 'snf' and 'snf' in after):
        return 'lower'
    if 'ward' in after or 'icu' in after:
        return 'adm'
    if a['outcome'].startswith('Left'):
        return 'lwbs'
    return 'erhome' if a['seen_er'] else 'noer'


def main():
    O = B.objects_of()
    sp = B.OL.spinoffs(O)
    T = {n: sp[n].project(O) for n in ('zones', 'bands', 'cats', 'outcomes', 'fields')}
    zone = {z['zone']: z for z in T['zones']}
    band = {b['band']: b['label'] for b in T['bands']}
    cat = {(c['mode'], c['value']): c['label'] for c in T['cats']}
    end = {o['outcome']: o['label'] for o in T['outcomes']}
    returns_at = {z['zone'] for z in T['zones'] if z['return_door'] == '1'}
    F = {f['field']: f for f in T['fields']}
    D = json.load(open(os.path.join(HERE, 'journeys.json'), encoding='utf-8'))
    H, names = D['horizon'], D['week']['names']
    yes = lambda b: 'Yes' if b else 'No'
    out = []
    for it in D['items']:
        if it['lead']:
            continue   # the lead-in week is background on the calendar clock only
        a, P = it['a'], it['path']
        left, visit, d2p_done = False, 0, False
        for k, (z, t) in enumerate(P):
            if k and t >= 0 and z in ('home', 'snf'):
                left = True
            elif left and z in returns_at and (k == 0 or P[k - 1][0] not in returns_at):
                visit += 1; left = False
            if z == 'home' or t < 0 or t >= H:
                continue   # before first contact (home or snf origin), back home between visits, or past day 30
            t1 = min(P[k + 1][1] if k + 1 < len(P) else H, H)
            al = lin_at(it['s']['allowed'], t1) - lin_at(it['s']['allowed'], max(t, 0))
            T0 = it['start'] + t
            d2p = ''
            if z == 'door' and not d2p_done and a['door_to_provider'] is not None:
                d2p = a['door_to_provider']
                d2p_done = True
            out.append({
                'stage': zone[z]['label'], 'allowed': round(al, 2), 'way_in': a['channel'], 'band': band[zone[z]['band']],
                'acuity': cat[('esi', str(a['esi']))].split('  ')[0], 'condition': a['cond'], 'payer': cat[('payer', a['payer'])], 'age_band': a['age_band'],
                'visit': 'First visit' if visit == 0 else 'Return %d' % visit, 'status': cat[('status', step_at(it['s']['status'], t))].split(':')[0].split(' (')[0],
                'came_back': yes(a['returns'] > 0), 'stepped_down_early': yes(a['early']), 'outcome_30': end[end_of(it)],
                'weekday': names[int(T0 // 1440) % 7], 'day': 'Day %02d' % (int(t // 1440) + 1), 'hour': '%02d:00' % int(T0 % 1440 // 60),
                'patient': it['id'], 'step': k, 'minutes': round(t1 - max(t, 0), 1),
                'door_to_provider': d2p, 'steps': 1})
    cols = list(out[0].keys())
    with open(os.path.join(SUITE, 'data', 'journeys-steps.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols, lineterminator='\n'); w.writeheader(); w.writerows(out)
    n = len({r['patient'] for r in out})
    ds = [{'id': 'journeys-steps', 'title': 'Patient journeys: every step, 30 days',
           'blurb': 'SYNTHETIC. Each step of %d invented patients\' 30 days from first contact: the way in, triage, waits, beds, returns and what it cost. Read from the patient-journeys objects and make_journeys.py; no real person' % n,
           'grain': 'one line per step of care in a patient\'s path (patient, step); time at home is left out', 'licence': 'Apache-2.0',
           'credit': 'Team DERPY. Synthetic patients from semantic-layer/ux/journeys/make_journeys.py (seed %d); names and rates borrowed from the Pinwheel stage-A inputs' % D['seed'],
           'source_url': '', 'best_for': 'ranking|part-to-whole|change-over-time|distribution|small-multiples', 'file': 'data/journeys-steps.csv', 'kind': 'synthetic', 'holds': '0'}]
    about = lambda f: F[f]['about'] if f in F else ''
    FL = [  # field, kind, label, unit, about, source_field, agg
        ('stage', 'dim', 'Stage', '', 'The place this step is spent: a way in, a part of the ER, a hospital bed, a nursing facility or another hospital (the map\'s zones, home left out)', 'zones.label', ''),
        ('allowed', 'measure', 'Allowed in this step', 'USD', 'Allowed amount accrued during this step, at store reference rates', 'allowed (series)', 'sum'),
        ('way_in', 'dim', 'Way in', '', about('channel'), 'channel', ''),
        ('band', 'dim', 'Band', '', 'The band of the map the stage is in: community, ways in, the ER, the hospital, lower care', 'bands.label', ''),
        ('acuity', 'dim', 'Acuity (ESI)', '', about('esi'), 'esi', ''),
        ('condition', 'dim', 'Condition', '', about('cond'), 'cond', ''),
        ('payer', 'dim', 'Payer', '', about('payer'), 'payer', ''),
        ('age_band', 'dim', 'Age band', '', about('age_band'), 'age_band', ''),
        ('visit', 'dim', 'Visit', '', 'First visit, or which return to the ER this step belongs to', '(built from the path)', ''),
        ('status', 'dim', 'Status at the step', '', 'On track, delayed, stepped down early or danger, as the step began', 'status (series)', ''),
        ('came_back', 'dim', 'Came back?', '', 'Yes when the patient came back to an ER door within 30 days', 'returns', ''),
        ('stepped_down_early', 'dim', 'Stepped down early', '', about('early'), 'early', ''),
        ('outcome_30', 'dim', 'Day-30 outcome', '', 'One outcome per patient, the most serious first, as on the day-30 card', 'outcomes', ''),
        ('weekday', 'dim', 'Weekday', '', 'The calendar weekday the step began', '(built from start)', ''),
        ('day', 'time', 'Day', '', 'The day since the patient\'s first contact, Day 01 to Day 30 (text, so every view shows all 30 days at once: no day scrubber)', '(built from the path)', ''),
        ('hour', 'time', 'Hour', '', 'The calendar hour the step began, 00:00 to 23:00', '(built from start)', ''),
        ('patient', 'label', 'Patient', '', 'The synthetic patient\'s id (SYN-...)', 'id', ''),
        ('step', 'measure', 'Step number', '', 'Where the step falls in the patient\'s path, from 1', '(built from the path)', 'mean'),
        ('minutes', 'measure', 'Minutes', 'min', 'How long the step lasted, up to day 30', '(built from the path)', 'mean'),
        ('door_to_provider', 'measure', 'Door to provider', 'min', about('door_to_provider') + ' (recorded once on the first ER door step so averages stay per patient)', 'door_to_provider', 'mean'),
        ('steps', 'measure', 'Steps', '', 'One per step: adds up to a count of steps', '(built)', 'sum'),
    ]
    assert [f[0] for f in FL] == cols, 'fields and columns must agree'
    fl = [{'dataset': 'journeys-steps', 'field': f, 'kind': k, 'label': l, 'unit': u, 'about': ab, 'source_field': s, 'synthetic': '1', 'agg': g} for f, k, l, u, ab, s, g in FL]
    for name, rows in (('datasets-journeys.csv', ds), ('fields-journeys.csv', fl)):
        with open(os.path.join(SUITE, 'rows', name), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(rows[0].keys()), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print('journeys-steps: %d steps of %d synthetic patients' % (len(out), n))


if __name__ == '__main__':
    main()
