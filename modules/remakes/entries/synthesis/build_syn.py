"""Build the synthesis pages from Claude's round 2 parts plus the synthesis sources and credit rows (data first)."""
import csv, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
R2 = HERE.parent / 'claude' / 'r2'
REPO = HERE.parents[3]
read = lambda p: pathlib.Path(p).read_text(encoding='utf-8')
rows = lambda p: list(csv.DictReader(open(p, newline='', encoding='utf-8')))


def build_v06():
    suite = REPO / 'semantic-layer' / 'ux' / 'suite'
    cv = {'fields': rows(suite / 'rows' / 'fields-examples.csv'), 'measures': rows(suite / 'rows' / 'measures-examples.csv'),
          'notes': rows(suite / 'rows' / 'notes-examples.csv'), 'rates': rows(HERE.parents[0] / 'claude' / 'rows' / 'measures-cv.csv'),
          'data': rows(suite / 'data' / 'cv-pop-health.csv')}
    cv = {k: [r for r in v if r.get('dataset', 'cv-pop-health') == 'cv-pop-health'] for k, v in cv.items()}
    js = '\n'.join(read(R2 / 'src' / n) for n in ('gl.js', 'sound.js')) + '\n' + read(HERE / 'src' / 'v06s.js')
    html = read(HERE / 'src' / 'v06s.html').replace('/*CSS*/', read(R2 / 'src' / 'studio.css') + read(R2 / 'src' / 'bench.css') + read(HERE / 'src' / 'syn.css'))
    html = html.replace('/*ROWS*/', 'const CV=' + json.dumps(cv, separators=(',', ':')) + ';const SYN=' + json.dumps(rows(HERE / 'rows' / 'credits-v06.csv')) + ';').replace('/*JS*/', js)
    out = HERE / 'v06-cedar-bench' / 'index.html'; out.parent.mkdir(exist_ok=True); out.write_text(html, encoding='utf-8')
    print(out.relative_to(HERE), len(html) // 1024, 'KB')


def build_pb():
    import sys, random
    sys.path.insert(0, str(R2)); import build_r2
    people, checks = build_r2.pb_people()
    rnd = random.Random(20261221); out = []
    for q in people:
        out.append([q['year'] - 2024, q['product_label'], q['county_label'], q['rural'], q['deprivation'], q['age_band'], '|'.join(q['s']), ''])
    for h in rows(HERE / 'rows' / 'holds-pb.csv'):   # planted bad records: the gate holds them out (Gemini's P50 idea)
        for _ in range(int(h['count'])):
            b = rnd.choice(people); age = '0-4' if '0-4' in h['reason'] else b['age_band']
            out.append([b['year'] - 2024, b['product_label'], b['county_label'], b['rural'], b['deprivation'], age, h['stages'], h['reason']])
    pb = {'stages': rows(R2 / 'rows' / 'cascade-stages.csv'), 'dims': rows(R2 / 'rows' / 'dims-pb.csv'),
          'busters': rows(R2 / 'rows' / 'busters-pb.csv'), 'checks': checks, 'people': out}
    js = '\n'.join(read(R2 / 'src' / n) for n in ('gl.js', 'sound.js', 'bench.js')) + '\n' + read(HERE / 'src' / 'pbs.js')
    html = read(HERE / 'src' / 'pbs.html').replace('/*CSS*/', read(R2 / 'src' / 'studio.css') + read(R2 / 'src' / 'bench.css') + read(HERE / 'src' / 'syn.css'))
    html = html.replace('/*ROWS*/', 'const PB=' + json.dumps(pb, separators=(',', ':')) + ';const SYN=' + json.dumps(rows(HERE / 'rows' / 'credits-pb.csv')) + ';').replace('/*JS*/', js)
    o = HERE / 'pb-cascade-atlas' / 'index.html'; o.parent.mkdir(exist_ok=True); o.write_text(html, encoding='utf-8')
    print(o.relative_to(HERE), len(html) // 1024, 'KB,', len(out), 'people incl. held')


def rows_for_gallery():
    """ideas.csv and options.csv for the gallery come straight from the credit rows."""
    ideas, opts = [], []
    for piece in ('v06', 'pb', 'v01', 'v03'):
        f = HERE / 'rows' / ('credits-%s.csv' % piece)
        if not f.exists():
            continue
        for i, r in enumerate(rows(f), 1):
            iid = 'S-%s-%02d' % (piece, i)
            ideas.append([iid, r['idea'], '', r['from'], r['idea'], piece, r['here']])
            opts.append(['s-%s-%02d' % (piece, i), piece, r['idea'], r['here'], '1', iid, ''])
    for name, head, body in (('ideas.csv', ['idea_id', 'source_title', 'source_url', 'credit', 'technique', 'used_in', 'how_we_changed_it'], ideas),
                             ('options.csv', ['option_id', 'piece', 'label', 'what_it_changes', 'default', 'idea_id', 'how_to_toggle'], opts)):
        with open(HERE / name, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh); w.writerow(head); w.writerows(body)


if __name__ == '__main__':
    build_v06()
    build_pb()
    rows_for_gallery()
