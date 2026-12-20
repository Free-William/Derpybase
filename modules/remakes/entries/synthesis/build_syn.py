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


if __name__ == '__main__':
    build_v06()
