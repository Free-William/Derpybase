"""Mount a classic Studio semantic model on the suite, through the kernel (fork/suite-objects, exploratory).

The suite's other datasets come from rows/*.csv. This one comes the way classic Studio's does: make_dictionary.py drafts
the model, studio_bridge.load_into_store() admits it through the kernel's gate (derpybase_mini + semantic_layer), and
studio_bridge.to_studio() generates the model back FROM THE STORE (the round trip must match). The claims themselves are
folded by build_store.py, as for studio.html. rows/kernel_mount.csv says which kernel fields become the suite dataset's
columns; every other kernel table, field, relationship, hierarchy and note comes in as objects, so the Objects tab shows
the whole kernel model, and the one table the suite can draw opens with the same menus as any other dataset.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
UX = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(UX, '..', '..'))
KIND = {'dimension': 'dim', 'measure': 'measure', 'attribute': 'dim', 'filter': 'filter'}


def kernel_model():
    """the semantic model, admitted through the kernel's gate and generated back from the store"""
    sys.path.insert(0, UX)
    import studio_bridge as sb
    subprocess.run([sys.executable, os.path.join(UX, 'make_dictionary.py')], check=True, stdout=subprocess.DEVNULL)
    draft = json.load(open(os.path.join(UX, 'dictionary.json'), encoding='utf-8'))
    conn = sb.load_into_store(draft)
    model = sb.to_studio(conn, draft)
    problems = sb.diff(draft, model)
    if problems:
        raise SystemExit('kernel mount: the model generated from the store differs from the draft: %r' % problems[:3])
    stats = {'store_rows': conn.execute('SELECT COUNT(*) FROM store').fetchone()[0], 'held': conn.execute('SELECT COUNT(*) FROM holds').fetchone()[0],
             'revision': model['generated_from_store']['data_revision']}
    return model, stats


def facts():
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, 'store.json')
        subprocess.run([sys.executable, os.path.join(UX, 'build_store.py'), os.path.join(ROOT, 'data', 'stage-a', 'inputs'), out], check=True, stdout=subprocess.DEVNULL)
        return json.load(open(out, encoding='utf-8'))


def mount(rows, data):
    """add the kernel's dataset to rows (datasets, fields, hierarchies, holds) and data, and its whole model as objects (rows['_kobjects'])"""
    plan = [r for r in rows.get('kernel_mount', [])]
    if not plan:
        return None
    did = plan[0]['mount']
    model, stats = kernel_model()
    S = facts()
    cut = 'CUT-FINAL'
    recs = S['facts']['claim_event'][cut]
    held = S['facts']['claim_held'][cut]
    KF = {f['id']: f for f in model['sem_fields']}
    fields, cols = [], []
    for p in plan:
        k = KF[p['kernel_field']]
        cols.append(p['column'])
        fields.append({'dataset': did, 'field': p['column'], 'kind': p['kind'], 'label': k['name'], 'unit': 'cents' if 'cents' in (k['unit'] or '') else k['unit'],
                       'about': p['about'] or k['meaning'], 'source_field': 'kernel field:%s (%s, %s)' % (k['id'], k['origin'], k['approval']),
                       'synthetic': '1', 'agg': 'sum' if p['kind'] == 'measure' else '', 'scale': '', '_src': 'kernel store'})

    def val(r, p):
        if p['derive'] == 'one':
            return 1
        v = r[p['from']]
        return int(v[:4]) if p['derive'] == 'first4' else v
    data[did] = {'cols': cols, 'rows': [[val(r, p) for p in plan] for r in recs]}
    rows['datasets'].append({'id': did, 'title': 'Pinwheel claims (through the kernel)',
                             'blurb': 'Settled claim chains at the final cutoff. The semantic model is admitted through the kernel\'s gate and generated back from its store (studio_bridge.py), the way classic Studio gets it; the claims are folded by build_store.py.',
                             'grain': 'one settled claim chain', 'kind': 'synthetic', 'holds': str(len(held)), 'licence': 'Invented (DERPYBase flagship test data)',
                             'credit': 'Kernel store revision %d, %d store rows; build_store.py %s' % (stats['revision'], stats['store_rows'], cut),
                             'source_url': 'https://github.com/Free-William/derpybase/blob/master/semantic-layer/ux/studio_bridge.py', 'best_for': 'bar|line|heat|treemap',
                             'file': '', 'n': len(recs), '_parent': 'source:kernel.pinwheel', '_src': 'kernel store'})
    rows['fields'].extend(fields)
    mounted = {p['kernel_field']: p['column'] for p in plan}
    for h in model['sem_hierarchies']:   # the kernel's rolls_up_to edges become drill paths where both ends are columns here
        if h['child'] in mounted and h['parent'] in mounted:
            rows['hierarchies'].append({'dataset': did, 'hierarchy': 'k_' + h['parent'], 'label': KF[h['parent']]['name'] + ' > ' + KF[h['child']]['name'],
                                        'levels': mounted[h['parent']] + '|' + mounted[h['child']]})
    means = S.get('hold_code_meanings', {})
    rows.setdefault('holds', []).extend({'dataset': did, 'table': 'claim_held', 'key': r['chain'], 'field': '', 'source_field': 'paid', 'value': str(r['held_source_amount']),
                                         'code': r['hold'], 'reason': means.get(r['hold'], r['hold']), '_src': 'kernel store'} for r in held)
    # the whole kernel model as objects: its tables (kind: rows), fields, relationships and notes
    ko = []
    add = lambda **o: ko.append(dict({'links': [], 'data_ref': '', 'schema_ref': '', 'about': ''}, **o))  # noqa: E731
    add(id='source:kernel.pinwheel', kind='source', parent='model:suite', label='Pinwheel model (kernel store)', src='kernel store',
        about='Admitted through the gate as term:, field:, kind:, edge: and note: rows; generated back from the store, revision %d' % stats['revision'])
    for name, e in model['entities'].items():
        add(id='table:kernel.' + name, kind='table', parent='source:kernel.pinwheel', label=e['name'], schema_ref='%s · %s' % (e['layer'], e['grain']), src='kernel store kind:' + name,
            links=[['drawn as', 'dataset:' + did]] if name == 'claim_event' else [])
    for f in model['sem_fields']:
        fid = 'field:%s.%s' % (did, mounted[f['id']]) if f['id'] in mounted else 'field:kernel.' + f['id']
        add(id=fid, kind='field', parent='dataset:' + did if f['id'] in mounted else 'table:kernel.' + f['entity'], label=f['name'],
            schema_ref='%s · %s · %s' % (f['role'], f['datatype'], f['approval']), src='kernel store field:' + f['id'], about=f['meaning'],
            links=[['in table', 'table:kernel.' + f['entity']]] + ([['formula', f['formula']]] if f['formula'] else []))
    kid = lambda x: 'field:%s.%s' % (did, mounted[x]) if x in mounted else 'field:kernel.' + x  # noqa: E731
    for r in model['sem_relationships']:
        add(id='relation:kernel.' + r['id'], kind='relation', parent='source:kernel.pinwheel', label='%s ↔ %s' % (r['from'], r['to']), schema_ref=r['cardinality'] + ' · ' + r['approval'],
            src='kernel store edge:rel-' + r['id'], links=[['left', 'table:kernel.' + r['from']], ['right', 'table:kernel.' + r['to']]] + [['key', kid(k)] for k in r['keys']])
    for i, h in enumerate(model['sem_hierarchies']):
        add(id='hierarchy:kernel.%d' % i, kind='hierarchy', parent='source:kernel.pinwheel', label='%s > %s' % (KF[h['parent']]['name'], KF[h['child']]['name']), src='kernel store edge:hier-%d' % i,
            links=[['level', kid(h['parent'])], ['level', kid(h['child'])]])
    for i, c in enumerate(model['sem_context']):
        if c['target'] in KF:
            add(id='note:kernel.%03d' % i, kind='note', parent=kid(c['target']), label=c['kind'].replace('_', ' '), src='kernel store note:ctx-%03d' % i, about=c['text'])
    rows['_kobjects'] = ko
    return {'dataset': did, 'rows': len(recs), 'held': len(held), 'kernel_fields': len(model['sem_fields']), 'tables': len(model['entities']),
            'relations': len(model['sem_relationships']), 'store_rows': stats['store_rows'], 'revision': stats['revision']}
