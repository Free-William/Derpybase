# SPDX-License-Identifier: Apache-2.0
"""Row-grain Hyper extract for tableau_desktop.py: claims, mm, tall and k (approved county spans).

Runs in a Linux container (tableauhyperapi's DLL is blocked on the BEAST host); the round folder is
mounted at /data and the extract lands in /data/stage. Usage: python tableau_desktop_extract.py g20

With --ui it writes the extract for tableau_ui.py (all eight moves) instead, as Tableau's own
single-table extract of a join would store it: `facts` holds each claim with its area (claims LEFT
JOIN the approved county spans, area -1 where none), plus member months counted per month and area
(mms, for I5's swap; the claim rows carry mms 0, the member-month rows paid 0); `spans` holds tall's
attr-0 rows with a sort key (approved, then valid_from, then rowno: I7's latest span per robot).
It writes two files: {n}-ui.hyper (before the late file) and {n}-ui-after.hyper (the late file's
claims appended to facts the same way), for I8.
"""
import shutil, sys
from pathlib import Path
from tableauhyperapi import HyperProcess, Connection, Telemetry, CreateMode
n = sys.argv[1]
ui = '--ui' in sys.argv
src, t = Path(f'/data/{n}/bi'), Path(f'/tmp/{n}.hyper')
K = ('SELECT robot, county, valid_from, valid_to FROM tall '
     'WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0')


def claims_rows(table):
    return (f'SELECT cl.month, cl.service_day, coalesce(k.county, -1) AS area, cl.paid_cents, CAST(0 AS BIGINT) AS mms '
            f'FROM {table} cl LEFT JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to')


with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as h:
    with Connection(h.endpoint, str(t), CreateMode.CREATE_AND_REPLACE) as c:
        if not ui:
            for x in ('claims', 'mm', 'tall'):
                c.execute_command(f"CREATE TABLE \"{x}\" AS SELECT * FROM external('{src / (x + '.parquet')}')")
            c.execute_command(f'CREATE TABLE k AS {K}')
        else:
            for x in ('claims', 'mm', 'tall'):
                c.execute_command(f"CREATE TEMPORARY TABLE \"{x}\" AS SELECT * FROM external('{src / (x + '.parquet')}')")
            c.execute_command(f'CREATE TEMPORARY TABLE k AS {K}')
            c.execute_command(f'CREATE TABLE facts AS {claims_rows("claims")} UNION ALL '
                              'SELECT mm.month, CAST(NULL AS BIGINT), coalesce(k.county, -1), CAST(0 AS BIGINT), count(*) '
                              'FROM mm LEFT JOIN k ON k.robot = mm.robot AND mm.month_day >= k.valid_from '
                              'AND mm.month_day < k.valid_to GROUP BY 1, 3')
            c.execute_command('CREATE TABLE spans AS SELECT robot, county, approved, held, valid_from, valid_to, rowno, '
                              'CAST(approved AS BIGINT) * 100000000000000000 + CAST(valid_from AS BIGINT) * 1000000000000 '
                              '+ CAST(rowno AS BIGINT) AS sortkey FROM tall WHERE attr = 0')
if not ui:
    shutil.copyfile(t, f'/data/stage/{n}-desktop.hyper')
    print('ok', t.stat().st_size)
else:
    shutil.copyfile(t, f'/data/stage/{n}-ui.hyper')
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as h:
        with Connection(h.endpoint, str(t)) as c:
            c.execute_command(f"CREATE TEMPORARY TABLE late AS SELECT * FROM external('/data/{n}/late.parquet')")
            c.execute_command(f"CREATE TEMPORARY TABLE tall AS SELECT * FROM external('{src / 'tall.parquet'}')")
            c.execute_command(f'CREATE TEMPORARY TABLE k AS {K}')
            c.execute_command(f'INSERT INTO facts {claims_rows("late")}')
    shutil.copyfile(t, f'/data/stage/{n}-ui-after.hyper')
    print('ok', t.stat().st_size)
    # the late file's claims alone, in a `facts` table of the same shape, for I8 like for like: Tableau's
    # Data > facts > Extract > Append Data from File adds just these rows to its extract (no full refresh)
    late = Path(f'/tmp/{n}-late.hyper')
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as h:
        with Connection(h.endpoint, str(late), CreateMode.CREATE_AND_REPLACE) as c:
            c.execute_command(f"CREATE TEMPORARY TABLE late AS SELECT * FROM external('/data/{n}/late.parquet')")
            c.execute_command(f"CREATE TEMPORARY TABLE tall AS SELECT * FROM external('{src / 'tall.parquet'}')")
            c.execute_command(f'CREATE TEMPORARY TABLE k AS {K}')
            # Tableau appends from a file laid out as its own single-table extract: "Extract"."Extract", every
            # column BIGINT as in Tableau's extract of facts (otherwise error D8882676, no schema 'Extract')
            c.execute_command('CREATE SCHEMA "Extract"')
            c.execute_command('CREATE TABLE "Extract"."Extract" AS SELECT CAST(month AS BIGINT) AS month, '
                              'CAST(service_day AS BIGINT) AS service_day, CAST(area AS BIGINT) AS area, '
                              f'CAST(paid_cents AS BIGINT) AS paid_cents, CAST(mms AS BIGINT) AS mms FROM ({claims_rows("late")}) x')
            print('late rows', c.execute_scalar_query('SELECT count(*) FROM "Extract"."Extract"'))
    shutil.copyfile(late, f'/data/stage/{n}-ui-late.hyper')
