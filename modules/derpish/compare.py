"""Run both targets for the programs reported as yes/yes by compile.coverage."""
import csv
import datetime as dt
from html import escape
import json
from pathlib import Path
import sqlite3

import compile as cc

HERE = Path(__file__).resolve().parent


def query(sql, take, value):
    fields = value if isinstance(value, dict) else {take: value}
    names = ', '.join('"' + key.replace('"', '""') + '"' for key in fields)
    db = sqlite3.connect(':memory:')
    try:
        db.execute(f'CREATE TABLE sample ({names})')
        db.execute('INSERT INTO sample VALUES (' + ','.join('?' * len(fields)) + ')',
                   [x.isoformat() if isinstance(x, dt.date) else x for x in fields.values()])
        [(answer,)] = db.execute(sql).fetchall()
        return answer
    finally:
        db.close()


def compare(want, got, sql=False):
    if sql and isinstance(want, dt.date):
        want = want.isoformat()
    if sql and isinstance(want, bool):
        want = int(want)
    return 'match' if type(want) is type(got) and want == got else 'mismatch'


def encode(value):
    return json.dumps(value, default=str, ensure_ascii=False)


def results():
    language = cc.dl.Language()
    examples = json.loads((HERE / 'rows/compare.json').read_text(encoding='utf8'))
    for name, scope, py, sql, _ in cc.coverage(language):
        if (py, sql) != ('yes', 'yes'):
            continue
        take = language.program(name, scope)['takes']
        key = next(k for k in sorted(examples, key=len, reverse=True)
                   if k == scope + '/' + name or (scope + '/').startswith(k + '/'))
        source = cc.to_python(language, name, scope)
        ns = {}
        exec(compile(source, name, 'exec'), ns)
        select = cc.to_sql(language, name, scope, 'sample')
        steps = '\n'.join(cc.dl.render_steps(language, name, scope))
        for raw in examples[key]:
            x = dt.date.fromisoformat(raw) if take == 'day' else raw
            want = cc.dl.run(language, name, scope, {take: x})
            row = dict(program=name, scope=scope, derpish=steps,
                       python=source[source.index('def ' + cc.ident(name) + '('):].strip(),
                       sql=select, inputs=encode({take: x}), interpreter=encode(want))
            for label, run in [('Python', lambda: ns['answer'](x)),
                               ('SQLite', lambda: query(select, take, x))]:
                try:
                    got = run()
                except Exception as error:
                    row[label] = repr(error)
                    row[label + ' check'] = 'error'
                else:
                    row[label] = encode(got)
                    row[label + ' check'] = compare(want, got, label == 'SQLite')
            yield row


def report(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row['program'], row['scope']), []).append(row)

    def flagged(row):
        return any(row[t + ' check'] != 'match' for t in ('Python', 'SQLite'))

    pages = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Derpish compiler comparison</title>
<style>
body{font:16px/1.5 system-ui;color:#172e39;background:#f6f6f1;margin:3vw}
section{padding:1em;background:white;margin:1em 0;border-top:4px solid #22736b}
h2{margin:0} small{font-weight:400} .code{display:grid;gap:1em;grid-template-columns:1fr 1.6fr 1fr}
pre,td{white-space:pre-wrap;overflow-wrap:anywhere}pre,code{font:14px/1.5 monospace}
table{width:100%;table-layout:fixed;border-collapse:collapse}th,td{text-align:left;padding:.5em;border-top:1px solid #cad6d2}
.bad{background:#ffebcb;color:#762e05;font-weight:bold}
@media(max-width:850px){.code{display:block}body{font-size:14px}td,th{padding:.25em;overflow-wrap:anywhere}}
</style><body><h1>Derpish compiler comparison</h1>''',
             f'<p>{len(groups)} programs with scope · {len(rows)} inputs · '
             f'{sum(map(flagged, rows))} inputs with differences or errors, shown first within each program.</p>',
             '<p>Python shows the generated function. SQLite reads one sample row. '
             'Compare dates as ISO text and booleans as 1 or 0 in SQLite. '
             '<a href="compare.csv">Download all rows</a></p>']
    for (name, scope), cases in sorted(groups.items(), key=lambda g: not any(map(flagged, g[1]))):
        pages.append(f'<section><h2>{escape(name)} <small> / {escape(scope)}</small></h2><div class="code">')
        for key in ('derpish', 'python', 'sql'):
            pages.append(f'<div><h3>{key.title() if key != "sql" else "SQL"}</h3>'
                         f'<pre>{escape(cases[0][key])}</pre></div>')
        pages.append('</div><table><thead><tr><th>Input</th><th>Interpreter</th>'
                     '<th>Python</th><th>SQLite</th></tr></thead><tbody>')
        for row in sorted(cases, key=lambda r: not flagged(r)):
            pages.append('<tr>')
            for key in ('inputs', 'interpreter', 'Python', 'SQLite'):
                status = row.get(key + ' check', '')
                style = ' class="bad"' if status and status != 'match' else ''
                pages.append(f'<td{style}><code>{escape(row[key])}</code> {status}</td>')
            pages.append('</tr>')
        pages.append('</tbody></table></section>')
    return '\n'.join(pages + ['</body></html>', ''])


if __name__ == '__main__':
    rows = list(results())
    (HERE / 'views/compare.html').write_text(report(rows), encoding='utf8')
    with (HERE / 'views/compare.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'cases')
    for r in rows:
        if r['Python check'] != 'match' or r['SQLite check'] != 'match':
            print(r['program'], r['inputs'], r['interpreter'], r['Python'], r['SQLite'])
