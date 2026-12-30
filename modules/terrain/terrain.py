# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Terrain: explore a tree of human-like next asks, a few levels ahead, instead of following one script.

Everything is rows (rows/*.csv). nodes.csv is append-only (seals cover its prefix); a walk is a row in walks.csv
naming the seal it ran under. A node is one thing a person might ask next, with how likely it is (p) and what we
expect it to turn up, written down and sealed before it runs. Walking a node means a fresh agent answers the ask
through the target's own gate. What a branch turned up goes in finds.csv, marked late when no ancestor's forecast
saw it coming. Code only does what rows can't: seal, set up a run folder, check, and draw.

  python3 modules/terrain/terrain.py seal TREE "note"   seal nodes.csv as it stands (before any new node runs)
  python3 modules/terrain/terrain.py prepare NODE       make runs/NODE (the parent's accepted steps + an ASK.md)
  python3 modules/terrain/terrain.py build              run the checks, write views/TERRAIN.md and views/terrain.html
Stdlib only. The first target is Groovy's studio (modules/groovy/loft), whose gate is receipt/apply.js.
"""
import csv, datetime, hashlib, html, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, RUNS, VIEWS = (os.path.join(HERE, d) for d in ('rows', 'runs', 'views'))
REPO = os.path.dirname(os.path.dirname(HERE))
RECEIPT = os.path.join(REPO, 'modules', 'groovy', 'loft', 'receipt')


def rd(name):
    with open(os.path.join(ROWS, name + '.csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def prefix_sha(name, n):
    with open(os.path.join(ROWS, name + '.csv'), 'rb') as f:
        lines = f.read().split(b'\n')
    return hashlib.sha256(b'\n'.join(lines[:n + 1]) + b'\n').hexdigest()


def sealed_rows():
    """How many nodes rows are covered by a seal that still matches."""
    best = 0
    for s in rd('seals'):
        if prefix_sha('nodes', int(s['rows'])) == s['sha256']:
            best = max(best, int(s['rows']))
    return best


def seal(tree, note):
    n = len(rd('nodes'))
    with open(os.path.join(ROWS, 'seals.csv'), 'a', newline='', encoding='utf-8') as f:
        csv.writer(f, lineterminator='\n').writerow([tree, n, prefix_sha('nodes', n),
                                                     datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), note])
    print(f'Sealed {n} nodes rows. Commit rows/ now: the commit is the time witness.')


def run_dir(nid):
    return os.path.join(RUNS, re.sub(r'[^A-Za-z0-9_.-]', '-', nid))


def accepted(steps):
    return sorted(f for f in os.listdir(steps) if re.fullmatch(r'\d\d\.json', f)) if os.path.isdir(steps) else []


def prepare(nid):
    nodes = {r['id']: r for r in rd('nodes')}
    node, order = nodes[nid], [r['id'] for r in rd('nodes')]
    if order.index(nid) >= sealed_rows():
        sys.exit(f'{nid} is not sealed yet (T2): run seal first, then commit.')
    d = run_dir(nid)
    steps = os.path.join(d, 'steps')
    os.makedirs(steps, exist_ok=True)
    shutil.copytree(os.path.join(RECEIPT, 'talk', 'empty'), os.path.join(d, 'empty'), dirs_exist_ok=True)
    if node['tree'] == 'studio':
        return prepare_studio(nid, node, d, steps)
    m = re.fullmatch(r'groovy:talk:(\d+)', node['run'])
    if m:  # a trunk node: the talk run's own accepted steps
        for i in range(1, int(m.group(1)) + 1):
            shutil.copy(os.path.join(RECEIPT, 'talk', 'steps', f'{i:02d}.json'), steps)
    else:
        src = os.path.join(run_dir(node['parent']), 'steps')
        for f in accepted(src):
            shutil.copy(os.path.join(src, f), steps)
    rel = os.path.relpath(d, RECEIPT)
    subprocess.run(['node', os.path.join(RECEIPT, 'apply.js')], cwd=REPO, env=dict(os.environ, LOFT_RUN=rel), check=False)
    if m:
        return
    nn = len(accepted(steps)) + 1
    harness = open(os.path.join(RECEIPT, 'talk', 'HARNESS.md'), encoding='utf-8').read()
    harness = harness.replace('modules/groovy/loft/receipt/talk/state', os.path.relpath(os.path.join(d, 'state'), REPO))
    harness = harness.replace('modules/groovy/loft/receipt/talk/steps', os.path.relpath(steps, REPO))
    harness = harness.replace('LOFT_RUN=talk', 'LOFT_RUN=' + rel)
    harness = harness.replace('`talk/state/`', '`' + os.path.relpath(os.path.join(d, 'state'), REPO) + '/`')
    with open(os.path.join(d, 'ASK.md'), 'w', encoding='utf-8') as f:
        f.write(f'# Step {nn:02d}: the ask\n\n> {node["ask"]}\n\nYou are step {nn:02d}. Your try file is '
                f'`{os.path.relpath(steps, REPO)}/{nn:02d}.try.json`. Do not open anything under modules/terrain/ '
                f'except this file and your state folder.\n\n{harness}')
    print(f'Ready: {os.path.relpath(d, REPO)}/ASK.md (step {nn:02d})')


def prepare_studio(nid, node, d, steps):
    """A Studio walk: the parent's action steps (or none for the trunk) and an ASK.md with the Studio harness note."""
    if node['parent']:
        src = os.path.join(run_dir(node['parent']), 'steps')
        for f in accepted(src):
            shutil.copy(os.path.join(src, f), steps)
    if not node['parent']:
        open(os.path.join(steps, '01.json'), 'w').write('[]\n')
        return
    nn = len(accepted(steps)) + 1
    rel = os.path.relpath(d, REPO)
    with open(os.path.join(d, 'ASK.md'), 'w', encoding='utf-8') as f:
        f.write(f'# Step {nn:02d}: the ask\n\n> {node["ask"]}\n\nYour run folder is `{rel}`. Write `{rel}/steps/{nn:02d}.json`. '
                f'Look first with `node modules/terrain/drivers/studio.js {rel} {nn - 1:02d}`. Do not open anything under '
                f'modules/terrain/ except this file, the harness note below and your run folder, and nothing under semantic-layer/.\n\n'
                + open(os.path.join(HERE, 'drivers', 'STUDIO.md'), encoding='utf-8').read())
    print(f'Ready: {rel}/ASK.md (step {nn:02d})')


def step_summary(nid):
    """What the gate recorded for a node's own step: tries, refusals, rows."""
    steps = os.path.join(run_dir(nid), 'steps')
    own = accepted(steps)
    tries = [f for f in os.listdir(steps) if f.endswith('.json')] if os.path.isdir(steps) else []
    if not own:
        return None
    if own[-1].endswith('.json') and json.load(open(os.path.join(steps, own[-1]), encoding='utf-8')).__class__ is list:
        acts = json.load(open(os.path.join(steps, own[-1]), encoding='utf-8'))
        return {'n': len(own), 'tries': 1, 'rows': {'actions': len(acts)}, 'refused': []}
    rec = json.load(open(os.path.join(steps, own[-1]), encoding='utf-8'))
    return {'n': rec.get('n'), 'tries': len(rec.get('tries', [])), 'rows': rec.get('rows', {}),
            'refused': [t['refused'] for t in rec.get('tries', []) if t.get('refused')]}


def checks():
    nodes, finds = rd('nodes'), rd('finds')
    ids, out, sealed = {r['id'] for r in nodes}, [], sealed_rows()
    walked = {w['node']: int(w['seal_rows']) for w in rd('walks')}
    kids = {}
    for r in nodes:
        kids.setdefault(r['parent'], []).append(r)
    for i, r in enumerate(nodes):
        ran = r['id'] in walked
        if kids.get(r['id']) and len(kids[r['id']]) < 2:
            out.append(('T1', r['id'], f'{len(kids[r["id"]])} child named'))
        if ran and (i >= sealed or i >= walked[r['id']]):
            out.append(('T2', r['id'], 'ran but not sealed'))
        if ran and not any(f['node'] == r['id'] for f in finds):
            out.append(('T3', r['id'], 'no finds row'))
    for k, ch in kids.items():
        tot = sum(float(c['p'] or 0) for c in ch)
        if k and tot > 1.0001:
            out.append(('T5', k, f'children add to p {tot:.2f}'))
    for f in finds:
        if f['node'] not in ids:
            out.append(('T4', f['node'], 'unknown node'))
    looks, led = rd('looks'), {b['tree'] for b in rd('briefs')}
    for r in nodes:   # a brief-led tree logs where each walk looked, what it tried and what it threw away
        if r['tree'] in led and r['id'] in walked and not any(x['node'] == r['id'] for x in looks):
            out.append(('T6', r['id'], 'no looks rows'))
    for x in looks:
        if x['node'] not in ids:
            out.append(('T7', x['node'], 'unknown node'))
    return out


def build():
    nodes, finds = rd('nodes'), rd('finds')
    walked = {w['node'] for w in rd('walks')}
    sev = {c['id']: c['severity'] for c in rd('checks')}
    found = checks()
    os.makedirs(VIEWS, exist_ok=True)
    md = ['# Terrain', '', 'Generated by `terrain.py build` from rows/. Change the rows, not this file.', '',
          '| node | depth | who | move | p | ask | ran | finds |', '|---|---|---|---|---|---|---|---|']
    for r in nodes:
        s = step_summary(r['id']) if r['id'] in walked else None
        ran = (f'{s["tries"]} tr' + ('y' if s['tries'] == 1 else 'ies')) if s else ('trunk' if r['run'] else 'named')
        fs = '; '.join(f'{f["kind"]}{" (late)" if f["late"] == "yes" else ""}: {f["said"]}' for f in finds if f['node'] == r['id'])
        md.append(f'| {r["id"]} | {r["depth"]} | {r["persona"]} | {r["move"]} | {r["p"]} | {r["ask"]} | {ran} | {fs} |')
    md += ['', '## Checks', ''] + ([f'- {c} ({sev.get(c, "?")}) {n}: {w}' for c, n, w in found] or ['- all clear'])
    with open(os.path.join(VIEWS, 'TERRAIN.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md) + '\n')
    with open(os.path.join(VIEWS, 'terrain.html'), 'w', encoding='utf-8') as f:
        f.write(draw(nodes, finds, walked))
    for c, n, w in found:
        print(f'{c} {sev.get(c)} {n}: {w}')
    return 1 if any(sev.get(c) == 'error' for c, _, _ in found) else 0


KIND = {'enhancement': '#2f7d4f', 'quirk': '#b7791f', 'failure': '#b42318', 'capability': '#2b59c3', 'none': '#6b7280'}


def draw(nodes, finds, walked):
    """The tree, left to right by depth. Node size is p; a ring per find, coloured by kind; late finds pulse."""
    kids, pos = {}, {}
    for r in nodes:
        kids.setdefault(r['parent'], []).append(r)
    rowy = [0]

    def place(r):
        ch = kids.get(r['id'], [])
        for c in ch:
            place(c)
        if ch:
            pos[r['id']] = sum(pos[c['id']] for c in ch) / len(ch)
        else:
            pos[r['id']] = rowy[0]
            rowy[0] += 1
    for r in kids.get('', []):
        place(r)
    W, H, dx, dy = 1100, max(240, 64 * rowy[0] + 60), 240, 64
    by = {r['id']: r for r in nodes}
    out = []
    for r in nodes:
        if r['parent'] in by:
            p = by[r['parent']]
            x1, y1, x2, y2 = 60 + dx * int(p['depth']), 40 + dy * pos[p['id']], 60 + dx * int(r['depth']), 40 + dy * pos[r['id']]
            dim = '' if r['run'] or r['id'] in walked else ' stroke-dasharray="4 4" opacity=".5"'
            out.append(f'<path d="M{x1},{y1} C{x1 + dx / 2},{y1} {x2 - dx / 2},{y2} {x2},{y2}" class="flow"{dim}/>')
    for r in nodes:
        x, y, p = 60 + dx * int(r['depth']), 40 + dy * pos[r['id']], float(r['p'] or 1)
        rad = 6 + 14 * p
        fs = [f for f in finds if f['node'] == r['id']]
        ring = ''.join(f'<circle cx="{x}" cy="{y}" r="{rad + 4 + 4 * i}" fill="none" stroke="{KIND.get(f["kind"], "#999")}" '
                       f'stroke-width="2.5" class="{"late" if f["late"] == "yes" else ""}"><title>{html.escape(f["kind"] + ": " + f["said"])}</title></circle>'
                       for i, f in enumerate(fs))
        fill = '#1f2937' if r['run'] or r['id'] in walked else '#ffffff'
        label = html.escape(r['ask'][:38] + ('…' if len(r['ask']) > 38 else ''))
        out.append(f'<g class="node" tabindex="0"><title>{html.escape(r["id"] + " (" + r["move"] + ", p " + r["p"] + "): " + r["ask"])}</title>'
                   f'{ring}<circle cx="{x}" cy="{y}" r="{rad}" fill="{fill}" stroke="#1f2937" stroke-width="2"/>'
                   f'<text x="{x + rad + 6}" y="{y - 6}">{html.escape(r["move"])} · p {r["p"]}</text>'
                   f'<text x="{x + rad + 6}" y="{y + 10}" class="ask">{label}</text></g>')
    legend = ' '.join(f'<span style="border-color:{c}">{k}</span>' for k, c in KIND.items())
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Terrain</title><style>
body{{font:14px system-ui,sans-serif;margin:20px;color:#111827;background:#fafaf9}}svg{{background:#fff;border:1px solid #e5e7eb;border-radius:10px}}
text{{font-size:12px;fill:#111827}}.ask{{fill:#4b5563}}.flow{{fill:none;stroke:#9ca3af;stroke-width:2}}
.node:hover circle,.node:focus circle{{stroke-width:4}}.late{{animation:pulse 1.6s ease-in-out infinite}}
@keyframes pulse{{50%{{stroke-opacity:.35}}}}@media (prefers-reduced-motion:reduce){{.late{{animation:none;stroke-dasharray:3 2}}}}
.legend span{{border-left:6px solid;padding:0 8px;margin-right:6px}}</style></head><body>
<h1>Terrain: what a person might ask next</h1><p>Filled circles ran; hollow ones are named and kept. Size is how likely a person
asks it. Rings are what the branch turned up; a pulsing ring is a late find, one no forecast above it saw coming.</p>
<p class="legend">{legend}</p><svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Tree of next asks">{"".join(out)}</svg></body></html>
'''


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['seal']:
        seal(a[1], a[2] if len(a) > 2 else '')
    elif a[:1] == ['prepare']:
        prepare(a[1])
    elif a[:1] == ['build']:
        sys.exit(build())
    else:
        print(__doc__)
