"""Small charts for the ride's step rows, drawn from the rows themselves.

score: built / partial / held for the round-1 claim, Wick's recount and the
round-2 self-score (rows/chain/features-r1-claimed.csv, wick-r1.csv, features.csv).
breaks: Rivet's round-1 break rows by severity (rows/chain/rivet-r1.csv).
Writes static HTML pages; tools/shoot.js turns them into PNGs.
"""
import csv, collections, html, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent.parent
ROWS = HERE / 'rows'
# reference palette, ordinal blue ramp (dataviz palette.md steps 550/350/250)
INK = {'built': '#1b64be', 'partial': '#519ced', 'held': '#b6d5f8'}
SEV = {'high': '#ec4647', 'med': '#f2a600', 'low': '#84b9f3', 'none': '#d9d9d9'}


def rows(p):
    with open(p, newline='') as f:
        return list(csv.DictReader(f))


def score_sets():
    claimed = rows(ROWS / 'chain/features-r1-claimed.csv')
    fix = {r['feature']: r['should_be'] for r in rows(ROWS / 'chain/wick-r1.csv') if r['column'] == 'ours'}
    wick = [fix.get(r['feature'], r['ours']) for r in claimed]
    missing = rows(ROWS / 'chain/wick-r1-missing.csv')
    wick += ['held'] * len(missing)
    now = rows(ROWS / 'features.csv')
    return [
        ('Round 1, as we claimed it', 'our own count', collections.Counter(r['ours'] for r in claimed)),
        ("Round 1, Wick's recount", 'his corrections, plus features we never listed', collections.Counter(wick)),
        ('Round 2, self-scored', 'waiting for a second audit', collections.Counter(r['ours'] for r in now)),
    ]


PAGE = '''<!DOCTYPE html><meta charset="utf-8"><style>
body{{margin:0;background:#fff;color:#191919;font:15px/1.35 system-ui,sans-serif}}
.c{{width:{w}px;padding:20px 24px;box-sizing:border-box}}
h1{{font-size:18px;margin:0 0 4px}} p{{margin:0 0 14px;color:#666}}
.r{{display:grid;grid-template-columns:230px 1fr;gap:6px 12px;align-items:center;margin:10px 0}}
.l b{{display:block}} .l span{{color:#666;font-size:12px}}
.bar{{display:flex;gap:2px;height:26px}} .bar i{{display:block;height:100%}}
.bar i:first-child{{border-radius:4px 0 0 4px}} .bar i:last-child{{border-radius:0 4px 4px 0}}
.n{{grid-column:2;font-size:13px;color:#666;margin-top:-4px}}
.k{{display:flex;gap:16px;font-size:13px;margin-top:8px}} .k i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
</style><div class="c" id="chart"><h1>{title}</h1><p>{sub}</p>{body}<div class="k">{key}</div></div>'''


def bars(sets, order, ink):
    out = []
    for label, note, c in sets:
        total = sum(c.values())
        segs = ''.join(f'<i style="flex:{c[k]};background:{ink[k]}" title="{k} {c[k]}"></i>' for k in order if c[k])
        nums = ' · '.join(f'{c[k]} {k}' for k in order)
        out.append(f'<div class="r"><div class="l"><b>{html.escape(label)}</b><span>{html.escape(note)}</span></div>'
                   f'<div class="bar">{segs}</div><div class="n">{nums} of {total} ({round(100*c[order[0]]/total)}% {order[0]})</div></div>')
    key = ''.join(f'<span><i style="background:{ink[k]}"></i>{k}</span>' for k in order)
    return ''.join(out), key


def score():
    body, key = bars(score_sets(), ['built', 'partial', 'held'], INK)
    return PAGE.format(w=760, title='How much of Logic Pro and FL Studio the ride can do',
                       sub='Each feature both apps have is a row; the auditor recounts our claims.', body=body, key=key)


def breaks():
    r = rows(ROWS / 'chain/rivet-r1.csv')
    c = collections.Counter(x['severity'] for x in r)
    sets = [("Rivet's 35 break attempts, round 1", 'each one a row: what he did, expected, saw', c)]
    body, key = bars(sets, ['high', 'med', 'low', 'none'], SEV)
    key = key.replace('>none<', '>held up<')
    body = body.replace(' none of', ' held up, of')
    return PAGE.format(w=760, title='Where the first DAW broke',
                       sub='High means wrong sound or lost work. Round 2 fixed every high and medium row; 2,000 notes in one bar now render as fast as the plain song (30 s before).', body=body, key=key)


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/ride/charts')
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in (('score', score), ('breaks', breaks)):
        (out / f'{name}.html').write_text(fn())
        print(out / f'{name}.html')
