# SPDX-License-Identifier: Apache-2.0
"""Climb the BI head-to-head ladder on BEAST: gearwell rungs past 200, every tool on each rung.

Per rung: generate the data (bi_data.py) and its DuckDB answers (bi_reference.py) on the
bench drive, run each tool that is still standing, judge each rung against the unusable
rules, delete the rung and write a P63 receipt. A tool leaves the ladder after two unusable
rungs in a row. Studio keeps climbing until it breaks the same way, so every tool's breaking
rung also has Studio's time.

Unusable (rows/interactions.csv budgets): a move's median over 10x its snappy budget or over
30 s, a crash or hang, out of memory, an extract or refresh that fails or runs past 2 h, or
an answer that disagrees with DuckDB (a silent cap counts here).
Usage: python ladder.py BENCH_DIR LOG_JSONL [--rungs 500,1000,2000,5000]
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TL = HERE.parent
ROWS = TL / 'rows'
PY = sys.executable
C_FLOOR_GB = 100
TOOLS = ('studio-live', 'studio-rolled', 'tableau-hyper-engine', 'tableau-hyper-agg-engine', 'pbi-import-engine')


def budgets():
    with (ROWS / 'interactions.csv').open(newline='', encoding='utf8') as f:
        return {r['id']: int(r['snappy_ms']) for r in csv.DictReader(f)}


def free_gb(path):
    return shutil.disk_usage(path).free / 2**30


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')


def sh(cmd, log, timeout=None, env=None, cwd=None):
    t0 = time.perf_counter()
    with log.open('a', encoding='utf8') as f:
        p = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout, env=env, cwd=cwd)
    return p.returncode, (time.perf_counter() - t0) * 1000


def diff(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is not type(b) or a != b
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) != set(b) or any(diff(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) != len(b) or any(diff(x, y) for x, y in zip(a, b))
    if (isinstance(a, float) and math.isnan(a)) or (isinstance(b, float) and math.isnan(b)):
        return True
    return a != b


def judge(caps, ref, budget):
    """caps: {move: capture dict}. Returns (unusable, reasons, per-move summary)."""
    reasons, summary = [], {}
    for move in budget:
        c = caps.get(move)
        if not c or c.get('errors') or len(c.get('runs', [])) < 5:
            reasons.append(f"{move}: {'; '.join(c.get('errors', [])) if c else 'no capture'}"[:200])
            continue
        med = statistics.median(r['ms'] for r in c['runs'])
        want = json.loads((ref / f'{move}.json').read_text(encoding='utf8'))
        ref_sha256 = hashlib.sha256(json.dumps(want, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        wrong = sum(1 for r in c['runs'] if diff(r['answer'], want))
        summary[move] = dict(median_ms=round(med, 1), wrong_runs=wrong, ref_sha256=ref_sha256)
        if wrong:
            reasons.append(f'{move}: {wrong}/5 answers disagree with DuckDB')
        if med > 30_000:
            reasons.append(f'{move}: median {med:.0f} ms is over 30 s')
        elif med > 10 * budget[move]:
            reasons.append(f'{move}: median {med:.0f} ms is over 10x its {budget[move]} ms budget')
    return bool(reasons), reasons, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('bench', type=Path)
    ap.add_argument('log', type=Path)
    ap.add_argument('--rungs', default='500,1000,2000,5000')
    ap.add_argument('--stage', type=Path, default=Path.home() / 'DERPYBase' / '.sandbox' / 'bi-round' / 'stage')
    ap.add_argument('--threads', default='16')
    ap.add_argument('--memory', default='6GB')
    ap.add_argument('--tools', default=','.join(TOOLS), help='tools still standing when the ladder starts')
    ap.add_argument('--one-fail', default='', help='tools whose last rung was already unusable (resuming a ladder)')
    a = ap.parse_args()
    a.bench.mkdir(parents=True, exist_ok=True)
    out = a.bench / 'out'
    out.mkdir(exist_ok=True)
    text_log = a.bench / 'ladder.log'
    budget = budgets()
    fails = {t: (0 if t in a.tools.split(',') else 2) for t in TOOLS}
    for t in filter(None, a.one_fail.split(',')):
        fails[t] = 1
    env = dict(os.environ, DERPY_BI_THREADS=a.threads, DERPY_BI_MEMORY=a.memory, DERPY_BI_TEMP=str(a.bench / 'tmp'))
    (a.bench / 'tmp').mkdir(exist_ok=True)

    def record(**kw):
        kw.setdefault('at', now())
        with a.log.open('a', encoding='utf8') as f:
            f.write(json.dumps(kw) + '\n')
        print(json.dumps(kw)[:400], flush=True)

    for n in map(int, a.rungs.split(',')):
        standing = [t for t in TOOLS if fails[t] < 2]
        if not standing:
            break
        rung = a.bench / f'g{n}'
        if rung.exists():
            shutil.rmtree(rung)
        rc, ms = sh([PY, str(TL / 'bi_data.py'), str(rung), str(n)], text_log, env=env, cwd=TL)
        record(rung=n, step='generate', rc=rc, ms=round(ms), bytes=sum(p.stat().st_size for p in rung.rglob('*') if p.is_file()))
        if rc:
            break
        rc, ms = sh([PY, str(TL / 'bi_reference.py'), str(rung)], a.bench / f'ref-g{n}.csv', env=env, cwd=TL)
        record(rung=n, step='reference', rc=rc, ms=round(ms))
        if rc:
            break
        ref = rung / 'bi'
        caps_dir = out / f'g{n}'
        caps_dir.mkdir(exist_ok=True)
        for tool in standing:
            t0 = time.perf_counter()
            caps, extra = {}, {}
            try:
                if tool.startswith('studio'):
                    rc, _ = sh([PY, str(HERE / 'drive.py'), str(rung), str(caps_dir), '--scale', str(n),
                                '--dataset', 'gearwell-bonkers', '--engines', tool], text_log, timeout=6 * 3600, cwd=HERE)
                    for p in caps_dir.glob(f'gearwell-bonkers-{n}-{tool}-I*.json'):
                        c = json.loads(p.read_text(encoding='utf8'))
                        caps[c['move']] = c
                elif tool.startswith('tableau-hyper'):
                    agg = ' --rolled' if tool == 'tableau-hyper-agg-engine' else ''
                    need = sum(p.stat().st_size for p in [ref / 'claims.parquet', ref / 'mm.parquet', ref / 'tall.parquet', rung / 'late.parquet']) / 2**30
                    if free_gb('C:\\') - 2.2 * need < C_FLOOR_GB:
                        extra['skipped'] = f'C: would fall under {C_FLOOR_GB} GB staging {need:.1f} GB for the Linux container (Docker sees only C:)'
                    else:
                        stage = a.stage / f'g{n}'
                        (stage / 'bi').mkdir(parents=True, exist_ok=True)
                        for p in ('claims', 'mm', 'tall'):
                            shutil.copyfile(ref / f'{p}.parquet', stage / 'bi' / f'{p}.parquet')
                        shutil.copyfile(rung / 'late.parquet', stage / 'late.parquet')
                        # Docker on BEAST sees only C:, so the container writes into the C: stage and the log is copied out.
                        jl = caps_dir / f'{tool}.jsonl'
                        rc, _ = sh(['docker', 'run', '--rm', '--name', f'bi-{tool}-g{n}', '--memory', '8g',
                                    '-v', f'{a.stage}:/data', '-v', f'{HERE}:/code:ro',
                                    'python:3.11-slim', 'sh', '-c',
                                    f'pip install -q tableauhyperapi >/dev/null 2>&1; python /code/hyper_moves.py /data/g{n} /data/g{n}/{tool}.jsonl{agg}'],
                                   text_log, timeout=8 * 3600)
                        if (stage / f'{tool}.jsonl').exists():
                            shutil.copyfile(stage / f'{tool}.jsonl', jl)
                        else:
                            extra['harness'] = f'no engine log came back (container exit {rc}); not a measurement'
                        shutil.rmtree(stage)
                        extra['rc'] = rc
                        if jl.exists():
                            subprocess.run([PY, str(HERE / 'engine_caps.py'), str(jl), str(caps_dir), tool,
                                            'tableauhyperapi in a Linux container on BEAST: engine time without render'], check=False)
                            for line in jl.read_text(encoding='utf8').splitlines():
                                r = json.loads(line)
                                if r.get('kind') == 'build':
                                    extra['extract_build_ms'] = round(r['build_ms'])
                        for p in caps_dir.glob(f'gearwell-bonkers-{n}-{tool}-I*.json'):
                            c = json.loads(p.read_text(encoding='utf8'))
                            caps[c['move']] = c
                        if rc and not caps:
                            extra['crash'] = f'container exit {rc} (137 = out of memory)'
                elif tool == 'pbi-import-engine':
                    jl = caps_dir / 'pbi.jsonl'
                    rc, _ = sh([PY, str(HERE / 'pbi_engine.py'), str(rung), str(caps_dir / 'pbi-model'), str(jl),
                                '--refresh-reps', '1'], text_log, timeout=4 * 3600, cwd=HERE)
                    extra['rc'] = rc
                    if jl.exists():
                        subprocess.run([PY, str(HERE / 'engine_caps.py'), str(jl), str(caps_dir), tool,
                                        'Power BI Desktop local engine over XMLA: engine time without render'], check=False)
                        for line in jl.read_text(encoding='utf8').splitlines():
                            r = json.loads(line)
                            if r.get('kind') == 'refresh':
                                extra['refresh_ms'] = [round(x) for x in r['runs_ms']]
                                extra['refresh_error'] = r['error']
                    for p in caps_dir.glob(f'gearwell-bonkers-{n}-{tool}-I*.json'):
                        c = json.loads(p.read_text(encoding='utf8'))
                        caps[c['move']] = c
                    shutil.rmtree(caps_dir / 'pbi-model', ignore_errors=True)
            except subprocess.TimeoutExpired:
                extra['crash'] = 'hung past the ladder timeout'
            if extra.get('skipped'):
                record(rung=n, tool=tool, skipped=extra['skipped'])
                continue
            if extra.get('harness'):
                record(rung=n, tool=tool, harness_error=extra['harness'])
                continue
            bad, reasons, summary = judge(caps, ref, budget)
            if extra.get('refresh_error') or extra.get('crash'):
                bad = True
                reasons.insert(0, extra.get('refresh_error') or extra.get('crash'))
            if extra.get('refresh_ms') and max(extra['refresh_ms']) > 2 * 3600_000:
                bad = True
                reasons.insert(0, 'refresh over 2 h')
            fails[tool] = fails[tool] + 1 if bad else 0
            record(rung=n, tool=tool, unusable=bad, reasons=reasons[:8], moves=summary,
                   minutes=round((time.perf_counter() - t0) / 60, 1), **{k: v for k, v in extra.items() if k != 'skipped'})
        size = sum(p.stat().st_size for p in rung.rglob('*') if p.is_file())
        shutil.rmtree(rung)
        restore = f'python modules/timelines/bi_data.py <dir>/g{n} {n} && python modules/timelines/bi_reference.py <dir>/g{n}'
        record(rung=n, step='deleted', path=str(rung), bytes=size, how_to_restore=restore)
        with (TL.parent.parent / 'installer' / 'rows' / 'cleanup-receipts.csv').open('a', newline='', encoding='utf8') as f:
            csv.writer(f, lineterminator='\n').writerow(
                [now(), f'bench/beast/bi-h2h/g{n}', size, 'bench-rung',
                 'BI ladder rung measured; the rows keep the result (P63)', restore])
    record(step='done', fails=fails)


if __name__ == '__main__':
    main()
