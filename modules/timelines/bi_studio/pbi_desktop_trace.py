# SPDX-License-Identifier: Apache-2.0
"""pbi-desktop-trace: Power BI Desktop opening the I1 report, timed from its own diagnostic trace.

Needs Power BI's own "Enable tracing" option (File > Options > Diagnostics), switched on through its
Options dialog for the run and back off afterwards (pbi_tracing.ps1); its settings file is never
edited by hand. Writes the dataset's .pbip with the I1 visuals (pbi_model.write(visuals=True): card,
total by area, trend by month), opens it in Power BI Desktop by file (no clicks), waits until the
report has asked for its data, closes Power BI, and reads that process's trace
(Traces/PBIDesktop.<pid>.*.log): `ImportPBIPFile` (open, including Power BI's own Parquet load) and
`First Semantic Query` (the report page's first visual queries, answered and handed to the visuals).

Usage: python pbi_desktop_trace.py DATASET_DIR WORK_DIR OUT.json [--reps 5]
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import time
from pathlib import Path

import pbi_engine
import pbi_model

TRACES = Path(os.environ['LOCALAPPDATA']) / 'Microsoft' / 'Power BI Desktop' / 'Traces'
STEP = re.compile(r'"Action":"PBI\.Performance\.Step","activity":"([^"]+)".*?"durationInMilliseconds":"([\d.]+)"')


def steps(pid):
    out = {}
    for f in TRACES.glob(f'PBIDesktop.{pid}.*.log'):
        for line in f.read_text(encoding='utf8', errors='replace').splitlines():
            m = STEP.search(line)
            if m:
                out.setdefault(m.group(1), float(m.group(2)))
    return out


def one(pbip, wait_s):
    proc, port = pbi_engine.open_desktop(pbip)
    try:
        time.sleep(wait_s)      # Power BI writes its trace out only when it ends, so wait, then close
    finally:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(proc.pid)], capture_output=True)
        time.sleep(5)
    s = steps(proc.pid)
    return dict(pid=proc.pid, open_ms=s.get('ImportPBIPFile'), first_query_ms=s.get('First Semantic Query'),
                startup_ms=s.get('App Startup'), steps={k: s[k] for k in sorted(s)})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('work', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--reps', type=int, default=5)
    ap.add_argument('--wait', type=float, default=120, help='seconds to leave Power BI open before closing it')
    ap.add_argument('--saved', action='store_true', help='open WORK_DIR as saved (with data) instead of writing it')
    a = ap.parse_args()
    if a.saved:     # a project already refreshed and saved with its data (Save pressed through UI Automation)
        pbip = a.work / f'{pbi_model.NAME}.pbip'
        if not (a.work / f'{pbi_model.NAME}.SemanticModel' / '.pbi' / 'cache.abf').exists():
            raise SystemExit('no saved data cache: refresh and save the project first')
    else:           # a fresh .pbip carries no data, so its report opens on an empty model
        pbip, late_current, _ = pbi_model.write(a.folder, a.work, visuals=True)
        import duckdb
        duckdb.execute(f"COPY (SELECT * FROM '{a.folder / 'late.parquet'}' LIMIT 0) TO '{late_current}' (FORMAT PARQUET)")
    runs = []
    for _ in range(a.reps):
        r = one(pbip, a.wait)
        runs.append(r)
        print(json.dumps({k: r[k] for k in ('pid', 'open_ms', 'first_query_ms', 'startup_ms')}), flush=True)
        if r['first_query_ms'] is None:
            break
    fq = [r['first_query_ms'] for r in runs if r['first_query_ms'] is not None]
    op = [r['open_ms'] for r in runs if r['open_ms'] is not None]
    a.out.write_text(json.dumps(dict(dataset=a.folder.name, engine='pbi-desktop-trace', runs=runs,
                                     first_query_median_ms=statistics.median(fq) if fq else None,
                                     open_median_ms=statistics.median(op) if op else None)), encoding='utf8')


if __name__ == '__main__':
    main()
