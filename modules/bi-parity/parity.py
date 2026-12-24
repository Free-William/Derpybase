# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""BI parity: one row per Tableau and Power BI capability, each with its receipt.

What we compare, the status words, the areas and their order are rows (rows/*.csv). This file only checks the
rows and draws them: every status that claims something must name a proof, a file in this repository, optionally
with a needle (path::text) that must appear in it, so a claim can't outlive the code it points at.

  python modules/bi-parity/parity.py           # check, then write SCORECARD.md and scorecard.svg
  python modules/bi-parity/parity.py --check   # check, and fail if the written files are stale (CI)
"""
import csv
import os
import sys
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
COLS = ['id', 'area', 'feature', 'tableau', 'powerbi', 'status', 'ours', 'proof', 'src_tableau', 'src_powerbi']


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(rows_dir=os.path.join(HERE, 'rows')):
    feats = read_csv(os.path.join(rows_dir, 'features.csv'))
    stats = OrderedDict((r['status'], r) for r in read_csv(os.path.join(rows_dir, 'statuses.csv')))
    areas = OrderedDict((r['area'], r) for r in sorted(read_csv(os.path.join(rows_dir, 'areas.csv')), key=lambda r: int(r['order'])))
    return feats, stats, areas


def proof_ok(proof, root=ROOT):
    """(ok, why). A proof is path or path::needle, relative to the repository root."""
    path, _, needle = proof.partition('::')
    full = os.path.normpath(os.path.join(root, path))
    base = os.path.normpath(root)
    if os.path.splitdrive(full)[0].lower() != os.path.splitdrive(base)[0].lower() or os.path.commonpath([base, full]) != base:
        return False, f'proof {path} points outside the repository'
    if not os.path.exists(full):
        return False, f'proof {path} does not exist'
    if needle:
        if os.path.isdir(full):
            return False, f'proof {path} is a folder, so it cannot hold the text {needle!r}'
        with open(full, encoding='utf-8', errors='replace') as f:
            if needle not in f.read():
                return False, f'proof {path} no longer contains {needle!r}'
    return True, ''


def check(feats, stats, areas, root=ROOT):
    errs, seen = [], set()
    if feats and list(feats[0].keys()) != COLS:
        errs.append(f'features.csv columns must be {",".join(COLS)}')
    for r in feats:
        i = r.get('id') or '?'
        if i in seen:
            errs.append(f'{i}: duplicate id')
        seen.add(i)
        if r.get('area') not in areas:
            errs.append(f'{i}: unknown area {r.get("area")!r}')
        st = stats.get(r.get('status'))
        if not st:
            errs.append(f'{i}: unknown status {r.get("status")!r}')
            continue
        if not (r.get('feature') or '').strip() or not (r.get('ours') or '').strip():
            errs.append(f'{i}: every row says what the feature is and where we stand, even when open')
        if st['needs_proof'] == 'yes':
            if not (r.get('proof') or '').strip():
                errs.append(f'{i}: status {r["status"]} needs a proof (a file, optionally ::text in it)')
            else:
                ok, why = proof_ok(r['proof'], root)
                if not ok:
                    errs.append(f'{i}: {why}')
        elif (r.get('proof') or '').strip():
            ok, why = proof_ok(r['proof'], root)
            if not ok:
                errs.append(f'{i}: {why}')
        for k in ('src_tableau', 'src_powerbi'):
            if r.get(k) and not r[k].startswith('https://'):
                errs.append(f'{i}: {k} must be an https link to the vendor\'s own page')
    return errs


def counts(feats, stats):
    c = Counter(r['status'] for r in feats)
    par = sum(n for s, n in c.items() if stats.get(s, {}).get('counts_as_parity') == 'yes')
    return c, par


def side_tables(root=ROOT):
    """The two deeper comparisons this one points at, counted from their own rows."""
    out = []
    rp = os.path.join(root, 'modules', 'rights', 'rows', 'parity.csv')
    if os.path.exists(rp):
        c = Counter(r['status'] for r in read_csv(rp))
        out.append(('Security in depth', 'modules/rights/rows/parity.csv', len(read_csv(rp)), ', '.join(f'{n} {s}' for s, n in sorted(c.items()))))
    fp = os.path.join(root, 'testing', 'usability', 'parity_floor.csv')
    if os.path.exists(fp):
        out.append(('Usability floor (no feature deeper than theirs)', 'testing/usability/parity_floor.csv', len(read_csv(fp)), 'click depth per task, checked by probes'))
    return out


def esc(s):
    return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def md_cell(s):
    return (s or '').replace('|', '\\|').replace('\n', ' ')


def render_md(feats, stats, areas, root=ROOT):
    c, par = counts(feats, stats)
    n = len(feats)
    lines = ['# BI parity scorecard', '',
             '_Generated by `python modules/bi-parity/parity.py` from [`rows/features.csv`](rows/features.csv). Change the rows, not this file._', '',
             f'**{n} capabilities** that Tableau and Power BI users reach for, each with what both tools do, what DERPYBase does, '
             f'and a proof in this repository that the checker opens on every run. **{par} of {n}** are at parity or beyond '
             f'({c.get("beyond", 0)} beyond both, {c.get("meets", 0)} meet, {c.get("plugin", 0)} through their own tool); '
             f'{c.get("partial", 0)} are partly built and {c.get("open", 0)} are open.', '',
             '![Scorecard by area](scorecard.svg)', '',
             '| Status | Rows | Means |', '|---|---|---|']
    for s, st in stats.items():
        lines.append(f'| {st["label"]} | {c.get(s, 0)} | {md_cell(st["meaning"])} |')
    lines += ['', '**Deeper comparisons** these rows point at:', '']
    for name, path, k, what in side_tables(root):
        rel = os.path.relpath(os.path.join(root, path), HERE).replace(os.sep, '/')
        lines.append(f'- {name}: [{k} rows]({rel}) ({what})')
    lines += ['', '**How to read a row.** Competitor columns come from the vendors\' own documentation, linked per row; '
              'neither tool was timed or scored by us. "Meets" means the capability exists and works on our invented data; '
              'it does not mean every option of every dialog is matched.', '']
    for a, ar in areas.items():
        rs = [r for r in feats if r['area'] == a]
        if not rs:
            continue
        ac = Counter(r['status'] for r in rs)
        lines += [f'## {ar["label"]}', '', ' · '.join(f'{stats[s]["label"]} {ac[s]}' for s in stats if ac.get(s)), '',
                  '| | Capability | Tableau | Power BI | DERPYBase | Proof |', '|---|---|---|---|---|---|']
        for r in rs:
            pf = r['proof'].partition('::')[0]
            rel = os.path.relpath(os.path.join(root, pf), HERE).replace(os.sep, '/') if pf else ''
            proof = f'[{os.path.basename(pf)}]({rel})' if pf else ''
            t = f'[{md_cell(r["tableau"])}]({r["src_tableau"]})' if r['src_tableau'] else md_cell(r['tableau'])
            p = f'[{md_cell(r["powerbi"])}]({r["src_powerbi"]})' if r['src_powerbi'] else md_cell(r['powerbi'])
            lines.append(f'| {r["id"]} **{stats[r["status"]]["label"]}** | {md_cell(r["feature"])} | {t} | {p} | {md_cell(r["ours"])} | {proof} |')
        lines.append('')
    return '\n'.join(lines)


def render_svg(feats, stats, areas):
    W, rowh, top, left, barw = 760, 26, 54, 210, 470
    rows = [(a, ar, [r for r in feats if r['area'] == a]) for a, ar in areas.items()]
    rows = [x for x in rows if x[2]]
    c, par = counts(feats, stats)
    H = top + rowh * len(rows) + 64
    mx = max(len(x[2]) for x in rows)
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">',
         f'<title id="t">BI parity scorecard</title><desc id="d">{par} of {len(feats)} Tableau and Power BI capabilities at parity or beyond, by area</desc>',
         '<style>text{font:13px Inter,system-ui,sans-serif;fill:#2b2b33}.h{font-size:17px;font-weight:700}.s{font-size:12px;fill:#5a5a66}.n{font-size:11px;fill:#fff;font-weight:600}</style>',
         f'<rect width="{W}" height="{H}" fill="#fbfaf7"/>',
         f'<text x="16" y="26" class="h">BI parity: {par} of {len(feats)} at parity or beyond</text>',
         '<text x="16" y="44" class="s">Each square is one capability with a proof in the repository. Generated from rows.</text>']
    for k, (a, ar, rs) in enumerate(rows):
        y = top + k * rowh
        g.append(f'<text x="16" y="{y + 17}">{esc(ar["label"])}</text>')
        x = left
        w = barw / mx
        for s in stats:
            for r in [r for r in rs if r['status'] == s]:
                g.append(f'<rect x="{x + 1:.1f}" y="{y + 4}" width="{w - 2:.1f}" height="{rowh - 8}" rx="3" fill="{stats[s]["colour"]}"><title>{esc(r["id"] + " " + r["feature"] + ": " + stats[s]["label"])}</title></rect>')
                x += w
    ly = top + rowh * len(rows) + 22
    x = 16
    for s, st in stats.items():
        g.append(f'<rect x="{x}" y="{ly - 11}" width="14" height="14" rx="3" fill="{st["colour"]}"/><text x="{x + 20}" y="{ly}" class="s">{esc(st["label"])} {c.get(s, 0)}</text>')
        x += 30 + 7.2 * len(st['label']) + 22
    g.append('</svg>')
    return '\n'.join(g) + '\n'


def main(argv):
    feats, stats, areas = load()
    errs = check(feats, stats, areas)
    for e in errs:
        print('FAIL', e)
    if errs:
        return 1
    md, svg = render_md(feats, stats, areas) + '\n', render_svg(feats, stats, areas)
    outs = {os.path.join(HERE, 'SCORECARD.md'): md, os.path.join(HERE, 'scorecard.svg'): svg}
    if '--check' in argv:
        stale = [p for p, t in outs.items() if not os.path.exists(p) or open(p, encoding='utf-8').read() != t]
        for p in stale:
            print('STALE', os.path.relpath(p, ROOT), '(run python modules/bi-parity/parity.py)')
        if stale:
            return 1
    else:
        for p, t in outs.items():
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(t)
    c, par = counts(feats, stats)
    print(f'{len(feats)} rows: {par} at parity or beyond; ' + ', '.join(f'{s} {c.get(s, 0)}' for s in stats))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
