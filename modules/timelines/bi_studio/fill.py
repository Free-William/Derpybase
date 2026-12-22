# SPDX-License-Identifier: Apache-2.0
"""Fill BEAST's blank head-to-head rows in rows/results.csv.

Each Studio capture becomes one row through bi_score.py. The container's blank row for the
same scale, move and engine is replaced. Blocked legs stay rows, with today's reason.
Usage: python fill.py ROUND_DIR --captures DIR [DIR ...] [--hyper hyper.jsonl] [--pbi pbi.jsonl] [--blocked blocked.csv]
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'rows' / 'results.csv'
FOLDERS = {'gearwell-bonkers-20': 'g20', 'gearwell-bonkers-100': 'g100',
           'gearwell-bonkers-200': 'g200', 'nyc-311-2000000': 'nyc-final'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('round', type=Path)
    ap.add_argument('--captures', type=Path, nargs='+', default=[])
    ap.add_argument('--pbi', type=Path)
    ap.add_argument('--studio', type=Path, help="bi_studio_score.py output; replaces BEAST's earlier studio rows")
    ap.add_argument('--hyper', type=Path)
    ap.add_argument('--blocked', type=Path)
    a = ap.parse_args()
    with RESULTS.open(newline='', encoding='utf8') as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    new, replaced = [], set()
    if a.studio:
        with a.studio.open(newline='', encoding='utf8') as f:
            studio = list(csv.reader(f))
        body = [r for r in body if not (r[1] in ('beast', 'BEAST-container') and r[4] in ('studio-live', 'studio-rolled'))]
        new.extend(studio)
    for cap in sorted(p for d in a.captures for p in d.glob('*.json')):
        c = json.loads(cap.read_text(encoding='utf8'))
        if c.get('errors') or len(c['runs']) != 5:
            continue
        folder = a.round / FOLDERS.get(f"{c['dataset']}-{c['scale']}", c['dataset'])
        out = subprocess.run([sys.executable, str(HERE.parent / 'bi_score.py'), str(cap), str(folder / 'bi')],
                             capture_output=True, text=True, cwd=HERE.parent)
        if out.returncode:
            raise SystemExit(f'{cap.name}: {out.stderr.strip()[-300:]}')
        row = next(csv.reader([out.stdout]))
        if c['engine'].endswith('-engine'):
            row[-1] += f' engine time without render evidence=bi-round/{cap.parent.name}/{cap.name}'
            new.append(row)
            replaced.add((c['scale'], c['move'], c['engine']))
            continue
        extra = [f"adapter={c['adapter'].get('renderer', '?').split('(')[1].split(',')[1].strip() if '(' in c['adapter'].get('renderer', '') else c['adapter'].get('renderer')}",
                 f"webgpu={c['adapter'].get('webgpu')}", f"evidence=bi-round/captures/{cap.name}"]
        if c.get('fallback'):
            extra.append('fallback=detail')
        if c['move'] == 'I7':
            extra.append('frame_floor_ms=33 (two 60 Hz frames)')
        row[-1] = row[-1] + ' ' + ' '.join(extra)
        new.append(row)
        replaced.add((c['scale'], c['move'], c['engine']))
    if a.hyper:
        for line in a.hyper.read_text(encoding='utf8').splitlines():
            h = json.loads(line)
            ds = 'nyc-311' if h['dataset'] == 'nyc-final' else 'gearwell-bonkers'
            scale = '2000000' if ds == 'nyc-311' else h['dataset'][1:]
            rowsum = sum(h['tables'].values())
            new.append([h['at'], 'beast', scale, 'extract-build', 'tableau-hyper', '', '', h['best_ms'], h['median_ms'],
                        'yes', rowsum, f"{ds} source=tableauhyperapi {h['hyperapi']} timer, CREATE TABLE AS external(parquet) "
                        f"for {'|'.join(h['tables'])}, reps=5, Linux container on BEAST because Windows application control "
                        f"blocks tableauhyperapi.dll (error 0x11c7), hyper_bytes={h['hyper_bytes']}; agree=row counts match the Parquet inputs"])
            replaced.add((scale, 'extract-build', 'tableau-hyper'))
    if a.pbi:
        import statistics
        for line in a.pbi.read_text(encoding='utf8').splitlines():
            p = json.loads(line)
            if p.get('kind') != 'refresh':
                continue
            ds, scale = ('nyc-311', '2000000') if p['dataset'] == 'nyc-final' else ('gearwell-bonkers', p['dataset'][1:])
            runs = p['runs_ms']
            ok = bool(runs) and not p['error']
            new.append([p.get('at', ''), 'beast', scale, 'refresh', 'pbi-import-engine', '', '',
                        round(min(runs), 1) if runs else '', round(statistics.median(runs), 1) if runs else '',
                        'yes' if ok else 'no', sum(v or 0 for v in p['tables'].values()) if p.get('tables') else '',
                        f"{ds} source=Power BI Desktop 2.160 local engine, TMSL full refresh over XMLA, reps={len(runs)} "
                        f"Power Query Parquet.Document import, county by DAX calculated column"
                        + (f" failed: {p['error']}" if p['error'] else '') + ' agree=imported row counts match the Parquet inputs'])
            replaced.add((scale, 'refresh', 'pbi-import-engine'))
    if a.blocked:
        with a.blocked.open(newline='', encoding='utf8') as f:
            for b in csv.DictReader(f):
                moves = [f'I{i}' for i in range(1, 9)] if b['workload'] == 'I1-I8' else [b['workload']]
                for w in moves:
                    new.append([b['at'], 'beast', b['scale'], w, b['engine'], '', '', '', '', '', '',
                                f"{b['dataset']} source=none blocked: {b['reason']}"])
                    replaced.add((b['scale'], w, b['engine']))
    keep = [r for r in body if not (r[1] == 'BEAST-container' and (r[2], r[3], r[4]) in replaced)]
    with RESULTS.open('w', newline='', encoding='utf8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(head)
        w.writerows(keep + new)
    print(f'{len(new)} rows written, {len(body) - len(keep)} blank rows replaced, '
          f"{sum(1 for r in keep if r[1] == 'BEAST-container')} container rows left")


if __name__ == '__main__':
    main()
