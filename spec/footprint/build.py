"""Draw what a DERPYBase is, and everything it holds, from rows.

Will (2026-12-21): define a DERPYBase so the definition includes all the inputs, outputs, ETL
and semantic layers that get created. The definition and its parts are rows in spec/footprint/rows:

- definition.csv: the sentences (short, long, belongs, small);
- stages.csv: inputs, ETL, store, semantic layers, outputs, trail;
- kinds.csv: the three ways a part belongs (owned rows, generated, described);
- roles.csv: core (tight), module (swappable) or adapter (talks to an outside tool, kept thin);
- ground.csv + sides.csv: what the parts stand on, each a foundation (open to rebuilding from scratch)
  or a plugin slot (an outside tool we speak to through an adapter), with our tries so far;
- parts.csv: every part, its stage, how it belongs, its role, how far it is built, where it lives, its test,
  and how it goes beyond the usual version of it;
- targets.csv: which file shows which form of it.

Writes the text between <!-- footprint:start --> and <!-- footprint:end --> in every target file,
and spec/footprint/footprint.svg (the parts by stage, coloured by how they belong).

  python spec/footprint/build.py           # rewrite the blocks and the picture
  python spec/footprint/build.py --check   # exit 1 if a block is stale or a row is wrong

Standard library only. Change the rows, not the pages.
"""
import csv
import os
import posixpath
import re
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = 'spec/footprint'
SVG = HERE + '/footprint.svg'
TODAY = ('built', 'partial', 'proposed')
NOTE = "<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->"


def read(name, root=ROOT):
    with open(os.path.join(root, HERE, 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(root=ROOT):
    d = {r['key']: r['text'] for r in read('definition.csv', root)}
    stages = sorted(read('stages.csv', root), key=lambda r: int(r['order']))
    kinds = read('kinds.csv', root)
    parts = sorted(read('parts.csv', root), key=lambda r: int(r['order']))
    targets = read('targets.csv', root)
    d['_roles'] = read('roles.csv', root)
    d['_ground'] = read('ground.csv', root)
    d['_sides'] = read('sides.csv', root)
    return d, stages, kinds, parts, targets


def rel(src, dst):
    return posixpath.relpath(dst, posixpath.dirname(src) or '.')


def problems(d, stages, kinds, parts, targets, root=ROOT):
    out = []
    for k in ('term', 'identity', 'short', 'long', 'belongs', 'modular', 'boundary', 'small'):
        if not d.get(k, '').strip():
            out.append(f'definition.csv has no {k}')
    sids = {s['id'] for s in stages}
    kids = {k['id'] for k in kinds}
    seen = set()
    for p in parts:
        pid = p['id']
        if pid in seen:
            out.append(f'parts.csv repeats {pid}')
        seen.add(pid)
        if p['stage'] not in sids:
            out.append(f'{pid}: unknown stage {p["stage"]}')
        for k in p['kept_as'].split('|'):
            if k not in kids:
                out.append(f'{pid}: unknown kept_as {k}')
        if p['role'] not in {r['id'] for r in d['_roles']}:
            out.append(f'{pid}: unknown role {p["role"]}')
        if not p.get('beyond', '').strip():
            out.append(f'{pid}: say how it goes beyond the usual version (beyond)')
        if p['today'] not in TODAY:
            out.append(f'{pid}: today must be one of {"|".join(TODAY)}')
        if not os.path.exists(os.path.join(root, p['where'])):
            out.append(f'{pid}: where {p["where"]} does not exist')
        if p['today'] == 'built' and not p['check']:
            out.append(f'{pid}: built needs a check (the test that shows it)')
        checks = [c for c in p['check'].split('|') if c]
        for c in checks:
            if not os.path.exists(os.path.join(root, c)):
                out.append(f'{pid}: check {c} does not exist')
        if p['today'] == 'built' and checks and os.path.exists(os.path.join(root, checks[0])):
            # a path that exists isn't evidence; the first test must at least touch the part by name
            if not p['probe']:
                out.append(f'{pid}: built needs a probe (a name its first test must use)')
            elif p['probe'] not in open(os.path.join(root, checks[0]), encoding='utf-8').read():
                out.append(f'{pid}: probe {p["probe"]!r} not found in {checks[0]}')
        if not p.get('reaches', '').strip():
            out.append(f'{pid}: say what its tests actually reach (reaches)')
    sides = {s['id'] for s in d['_sides']}
    for g in d['_ground']:
        if g['side'] not in sides:
            out.append(f'ground {g["id"]}: unknown side {g["side"]}')
        for u in g['used_by'].split('|'):
            if u not in seen:
                out.append(f'ground {g["id"]}: used_by names an unknown part {u}')
        for t in filter(None, g['tries'].split('|')):
            if not os.path.exists(os.path.join(root, t)):
                out.append(f'ground {g["id"]}: tries {t} does not exist')
    for r in d['_roles']:
        if not r.get('from_scratch', '').strip():
            out.append(f'role {r["id"]} must say whether it is open to rebuilding from scratch')
    for s in sids:
        if not any(p['stage'] == s for p in parts):
            out.append(f'stage {s} has no parts')
    for k in kids:
        if not any(k in p['kept_as'].split('|') for p in parts):
            out.append(f'kind {k} has no parts')
    for t in targets:
        if not os.path.isfile(os.path.join(root, t['file'])):
            out.append(f'targets.csv names a missing file {t["file"]}')
    return out


def by_stage(stages, parts):
    return [(s, [p for p in parts if p['stage'] == s['id']]) for s in stages]


def kinds_line(kinds):
    return '; '.join(f"**{k['label']}**: {k['keeps'][0].lower() + k['keeps'][1:]}" for k in kinds)


def stage_lines(stages, parts):
    lines = []
    for s, ps in by_stage(stages, parts):
        names = '; '.join(p['part'] for p in ps)
        lines.append(f"- **{s['label']}:** {names}.")
    return '\n'.join(lines)


def counts(parts):
    c = {t: sum(p['today'] == t for p in parts) for t in TODAY}
    return f"{len(parts)} parts: {c['built']} built, each naming a test that uses it, {c['partial']} partly built, {c['proposed']} proposed"


def role_counts(d, parts):
    return ', '.join(f"{sum(p['role'] == r['id'] for p in parts)} {r['label'].lower()}" for r in d['_roles'])


def picture(src):
    return (f'<p align="center"><img src="{rel(src, SVG)}" width="760" alt="The parts of a DERPYBase in six columns, inputs, '
            'ETL, store, semantic layers, outputs and trail, each part coloured by whether the DERPYBase owns it as rows, '
            'generates it or describes it, with a dashed edge on parts not fully built."></p>')


def table(src, d, stages, kinds, parts):
    roles = {r['id']: r for r in d['_roles']}
    out = [f"**What a DERPYBase is.** {d['identity']} {d['short']}", '', d['long'], '', d['belongs'], '', d['modular'], '', d['small'], '',
           picture(src), '', f'How each part belongs: {kinds_line(kinds)}.', '',
           'Its role: ' + '; '.join(f"**{r['label']}**: {r['means'][0].lower() + r['means'][1:]}" for r in d['_roles']) + f' ({role_counts(d, parts)}).', '',
           d['boundary'], '',
           '| Role | From scratch? |', '|---|---|'] + [f"| {r['label']} | {r['from_scratch']} |" for r in d['_roles']] + ['',
           '| Stage | Part | What it is | Beyond the usual | Belongs as | Role | Today | Where | What the tests reach | Spec |', '|---|---|---|---|---|---|---|---|---|---|']
    labels = {k['id']: k['label'] for k in kinds}
    for s, ps in by_stage(stages, parts):
        for p in ps:
            where = f"[{posixpath.basename(p['where'])}]({rel(src, p['where'])})"
            for c in [c for c in p['check'].split('|') if c]:
                where += f" · [{posixpath.basename(c)}]({rel(src, c)})"
            role = roles.get(p['role'], {'label': p['role']})['label']
            kept = ' + '.join(labels.get(k, k) for k in p['kept_as'].split('|'))
            out.append(f"| {s['label']} | {p['part']} | {p['what']} | {p['beyond']} | {kept} | {role} | {p['today']} | {where} | {p['reaches']} | {p['spec']} |")
    out += ['', counts(parts) + '. Every row is checked in CI: its files exist, a part called built names a test that uses it by name, and every part says what its tests reach. That is a floor, not proof of coverage: read the column.']
    names = {p['id']: p['part'] for p in parts}
    sides = {s['id']: s for s in d['_sides']}
    out += ['', '**What it stands on.** ' + ' '.join(f"**{s['label']}**: {s['means']}." for s in d['_sides']), '',
            '| Stands on | Kind | Side | Used by | Our tries so far | Note |', '|---|---|---|---|---|---|']
    for g in d['_ground']:
        tries = ', '.join(f"[{posixpath.basename(t)}]({rel(src, t)})" for t in g['tries'].split('|') if t) or 'none yet'
        used = ', '.join(names.get(u, u) for u in g['used_by'].split('|'))
        out.append(f"| {g['thing']} | {g['kind']} | {sides.get(g['side'], {'label': g['side']})['label']} | {used} | {tries} | {g['note']} |")
    return '\n'.join(out)


def render_form(form, src, d, stages, kinds, parts):
    more = rel(src, HERE + '/README.md')
    if form == 'table':
        return table(src, d, stages, kinds, parts)
    if form in ('brief', 'spec'):
        return '\n'.join([f"**What a DERPYBase is.** {d['identity']} {d['short']}", '', d['long'], '', picture(src), '', stage_lines(stages, parts), '',
                          d['belongs'], '', d['modular'], '', d['boundary'], '', d['small'], '',
                          f"Every part, how it belongs, its role, how it goes beyond the usual and how far it is built: [the footprint]({more}) ({counts(parts)}; {role_counts(d, parts)})."])
    if form == 'glossary':
        return f"**DERPYBase (a DERPYBase).** {d['identity']} {d['short']} {d['belongs']} {d['modular']} {d['boundary']} See [the footprint]({more}) for every part."
    if form == 'agents':
        return f"**A DERPYBase means the whole footprint, not only the store.** {d['short']} Every part, and how far each is built, is in [the footprint]({more})."
    if form == 'readme':
        return f"**More than a tall table.** {d['identity']} {d['short']} [Every part, how far each is built, and what it stands on]({more})."
    if form == 'llms':
        return f"- [What a DERPYBase holds]({more}): {d['short']} {counts(parts)}."
    raise ValueError(f'unknown form {form}')


def replace_block(text, body):
    pat = re.compile(r'(<!-- footprint:start -->\n)(.*?)(<!-- footprint:end -->)', re.S)
    if not pat.search(text):
        raise ValueError('no footprint block')
    return pat.sub(lambda m: m.group(1) + NOTE + '\n' + body + '\n' + m.group(3), text, count=1)


COLOURS = {'owned': ('#2f6fb3', '#e8f0fa'), 'generated': ('#2e8b57', '#e7f5ec'), 'described': ('#9a5b00', '#fbf0de')}


def svg(stages, kinds, parts):
    cols = by_stage(stages, parts)
    cw, gap, top, rh = 196, 14, 74, 46
    w = len(cols) * cw + (len(cols) + 1) * gap
    rows = max(len(ps) for _, ps in cols)
    h = top + rows * rh + 70
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">',
         '<title id="t">What a DERPYBase holds</title>',
         '<desc id="d">Every part of a DERPYBase by stage, coloured by how it belongs. Drawn from spec/footprint/rows.</desc>',
         '<style>text{font-family:system-ui,Segoe UI,Arial,sans-serif;fill:#1d2733}.h{font-weight:700;font-size:14px}.s{font-size:11px;fill:#4a5665}.p{font-size:12px}</style>',
         f'<rect width="{w}" height="{h}" fill="#ffffff"/>']
    for i, (s, ps) in enumerate(cols):
        x = gap + i * (cw + gap)
        o.append(f'<rect x="{x}" y="14" width="{cw}" height="{h - 70}" rx="10" fill="#f5f7fa"/>')
        o.append(f'<text class="h" x="{x + 10}" y="38">{escape(s["label"])}</text>')
        o.append(f'<text class="s" x="{x + 10}" y="56">{len(ps)} part{"s" if len(ps) != 1 else ""}</text>')
        if i:
            o.append(f'<path d="M{x - gap + 2} 32 l{gap - 4} 0" stroke="#8a96a3" stroke-width="2" marker-end="url(#a)"/>')
        for j, p in enumerate(ps):
            y = top + j * rh
            line, fill = COLOURS.get(p['kept_as'].split('|')[0], ('#4a5665', '#ffffff'))
            dash = '' if p['today'] == 'built' else ' stroke-dasharray="5 4"'
            o.append(f'<rect x="{x + 8}" y="{y}" width="{cw - 16}" height="{rh - 8}" rx="7" fill="{fill}" stroke="{line}" stroke-width="1.6"{dash}/>')
            if p.get('role') == 'adapter':
                o.append(f'<rect x="{x + 8}" y="{y + 6}" width="5" height="{rh - 20}" rx="2" fill="#4a5665"/>')
            words, lines, cur = p['part'].split(), [], ''
            for wd in words:
                if len(cur) + len(wd) + 1 > 26 and cur:
                    lines.append(cur)
                    cur = wd
                else:
                    cur = (cur + ' ' + wd).strip()
            lines.append(cur)
            for k, ln in enumerate(lines[:2]):
                o.append(f'<text class="p" x="{x + 18}" y="{y + (23 if len(lines) == 1 else 16 + k * 14)}">{escape(ln)}</text>')
    o.insert(4, '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8a96a3"/></marker></defs>')
    lx, ly = gap, h - 34
    for k in kinds:
        line, fill = COLOURS[k['id']]
        o.append(f'<rect x="{lx}" y="{ly}" width="16" height="12" rx="3" fill="{fill}" stroke="{line}" stroke-width="1.6"/>')
        o.append(f'<text class="s" x="{lx + 22}" y="{ly + 10}">{escape(k["label"])}</text>')
        lx += 130
    o.append(f'<rect x="{lx}" y="{ly}" width="16" height="12" rx="3" fill="#fff" stroke="#4a5665" stroke-width="1.6" stroke-dasharray="5 4"/>')
    o.append(f'<text class="s" x="{lx + 22}" y="{ly + 10}">dashed: partly built or proposed</text>')
    lx += 220
    o.append(f'<rect x="{lx}" y="{ly}" width="5" height="12" rx="2" fill="#4a5665"/>')
    o.append(f'<text class="s" x="{lx + 12}" y="{ly + 10}">bar: adapter to an outside tool</text>')
    o.append(f'<text class="s" x="{w - gap}" y="{ly + 10}" text-anchor="end">Drawn from spec/footprint/rows by spec/footprint/build.py</text>')
    o.append('</svg>')
    return '\n'.join(o) + '\n'


def render(root=ROOT):
    d, stages, kinds, parts, targets = load(root)
    bad = problems(d, stages, kinds, parts, targets, root)
    files = {}
    for t in targets:
        path = os.path.join(root, t['file'])
        text = files.get(t['file']) or open(path, encoding='utf-8').read()
        files[t['file']] = replace_block(text, render_form(t['form'], t['file'], d, stages, kinds, parts))
    files[SVG] = svg(stages, kinds, parts)
    return files, bad


def main(argv):
    files, bad = render()
    for b in bad:
        print('row problem:', b)
    stale = []
    for name, text in files.items():
        path = os.path.join(ROOT, name)
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
        if old != text:
            stale.append(name)
            if '--check' not in argv:
                with open(path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(text)
    if '--check' in argv:
        for s in stale:
            print('stale:', s, '(run python spec/footprint/build.py)')
        return 1 if (bad or stale) else 0
    print(f'wrote {len(stale)} file(s); {len(bad)} row problem(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
