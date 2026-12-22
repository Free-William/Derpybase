# SPDX-License-Identifier: Apache-2.0
"""Time Tableau Hyper extract builds from the same Parquet files the Desktop route uses.

Runs where tableauhyperapi loads (a Linux container on BEAST, since Windows application
control blocks its DLL on the host). Five builds per dataset; prints one JSON line each.
The extract is written to the container's own disk (/tmp): a Windows folder mounted into the
container would time Docker's file sharing instead of Hyper (BEAST's first round did that).
Usage: python hyper_build.py DATASET_DIR OUT_DIR
"""
import json
import statistics
import sys
import time
from pathlib import Path

from tableauhyperapi import HyperProcess, Connection, Telemetry, CreateMode, __version__ as HV


def main():
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    bi = folder / 'bi'
    names = ['requests', 'snapshot', 'dict_agency'] if (bi / 'requests.parquet').exists() else ['claims', 'mm', 'tall']
    out.mkdir(parents=True, exist_ok=True)
    times, rows = [], {}
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        for rep in range(5):
            target = Path('/tmp') / f'{folder.name}.hyper'
            if target.exists():
                target.unlink()
            t0 = time.perf_counter()
            with Connection(hyper.endpoint, str(target), CreateMode.CREATE_AND_REPLACE) as c:
                for n in names:
                    src = str(bi / f'{n}.parquet').replace("'", "''")
                    c.execute_command(f'CREATE TABLE "{n}" AS SELECT * FROM external(\'{src}\')')
            times.append((time.perf_counter() - t0) * 1000)
            if rep == 0:
                with Connection(hyper.endpoint, str(target)) as c:
                    rows = {n: c.execute_scalar_query(f'SELECT count(*) FROM "{n}"') for n in names}
        size = target.stat().st_size
        target.unlink()
    print(json.dumps(dict(dataset=folder.name, hyperapi=HV, tables=rows, runs_ms=[round(t, 1) for t in times],
                          best_ms=round(min(times), 1), median_ms=round(statistics.median(times), 1),
                          hyper_bytes=size)), flush=True)


if __name__ == '__main__':
    main()
