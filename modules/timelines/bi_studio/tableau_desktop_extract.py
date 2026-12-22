# SPDX-License-Identifier: Apache-2.0
"""Row-grain Hyper extract for tableau_desktop.py: claims, mm, tall and k (approved county spans).

Runs in a Linux container (tableauhyperapi's DLL is blocked on the BEAST host); the round folder is
mounted at /data and the extract lands in /data/stage. Usage: python tableau_desktop_extract.py g20
"""
import shutil, sys
from pathlib import Path
from tableauhyperapi import HyperProcess, Connection, Telemetry, CreateMode
n = sys.argv[1]
src, t = Path(f'/data/{n}/bi'), Path(f'/tmp/{n}.hyper')
with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as h:
    with Connection(h.endpoint, str(t), CreateMode.CREATE_AND_REPLACE) as c:
        for x in ('claims', 'mm', 'tall'):
            c.execute_command(f"CREATE TABLE \"{x}\" AS SELECT * FROM external('{src / (x + '.parquet')}')")
        c.execute_command('CREATE TABLE k AS SELECT robot, county, valid_from, valid_to FROM tall '
                          'WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0')
shutil.copyfile(t, f'/data/stage/{n}-desktop.hyper')
print('ok', t.stat().st_size)